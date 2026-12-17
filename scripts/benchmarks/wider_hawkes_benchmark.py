from __future__ import annotations

import argparse
import json
import math
import os
import time
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import least_squares

from klens.encoders import OnnxDenseTextEncoder
from scripts.benchmarks.common import DEFAULT_SILENCE_OUT_DIR, REPO_ROOT, resolve_output_dir
from scripts.replicate_real_app import (
    ensure_mallm_debate_cache,
    ensure_negotiation_cache,
    ensure_seantw_debate_cache,
)

INSTITUTIONAL_FILES = [
    "samples/scotus_trump_v_us_2024.json",
    "samples/scotus_bruen_oral_argument.json",
    "samples/fomc_monetary_policy_aug2011.json",
    "samples/fomc_emergency_covid_mar2020.json",
    "samples/fda_aducanumab_adcom.json",
    "samples/senate_ai_oversight_hearing_2023.json",
    "samples/debate_bush_clinton_perot_1992_full.json",
    "samples/debate_kennedy_nixon_1960_full.json",
    "samples/debate_lincoln_douglas_1858.json",
    "samples/debate_baldwin_buckley_1965.json",
    "samples/debate_darrow_bryan_scopes_1925.json",
    "samples/debate_chomsky_foucault_1971.json",
    "samples/delaware_merger_deliberation.json",
    "samples/puc_infrastructure_hearing.json",
    "samples/city_council_policy_meeting.json",
]

MIN_RESIDUAL_NORM = 0.15


def _load_sample_item(path: str) -> Dict[str, object]:
    if path.endswith(".jsonl"):
        with open(path, encoding="utf-8") as fh:
            raw = [json.loads(line) for line in fh if line.strip()]
    else:
        with open(path, encoding="utf-8") as fh:
            obj = json.load(fh)
        raw = obj if isinstance(obj, list) else obj.get("turns", [])
    return {"id": os.path.basename(path), "topic": os.path.basename(path), "turns": raw}


def _encode_trace(
    item: Dict[str, object],
    enc: OnnxDenseTextEncoder,
) -> Optional[Tuple[np.ndarray, np.ndarray, str, str]]:
    raw = item["turns"]
    rounds = sorted({int(t.get("round", t.get("round_id", 1))) for t in raw})
    speakers = sorted({str(t.get("speaker", "Unknown")) for t in raw})
    T, N = len(rounds), len(speakers)
    if T < 4 or N < 2:
        return None
    grid: Dict[Tuple[int, str], str] = {(r, s): "" for r in rounds for s in speakers}
    for t in raw:
        r = int(t.get("round", t.get("round_id", 1)))
        s = str(t.get("speaker", "Unknown"))
        grid[(r, s)] += " " + str(t.get("text", ""))
    spoken = np.array([[bool(grid[(r, s)].strip()) for s in speakers] for r in rounds], dtype=bool)
    Z, _ = enc.encode_grid(grid, rounds, speakers)
    norms = np.linalg.norm(Z, axis=2, keepdims=True)
    Z_unit = np.where(norms > 1e-12, Z / np.maximum(norms, 1e-12), 0.0)
    return Z_unit, spoken, str(item.get("id", item.get("session_id", "trace"))), str(item.get("topic", ""))


def _extract_trace_echoes(
    Z: np.ndarray,
    spoken: np.ndarray,
    reverse: bool = False,
) -> Dict[str, object]:
    if reverse:
        Z = Z[::-1].copy()
        spoken = spoken[::-1].copy()
    T, N, d = Z.shape

    centroids = np.zeros((T, d), dtype=float)
    for t in range(T):
        act = np.where(spoken[t])[0]
        if len(act) > 0:
            c = Z[t, act].mean(axis=0)
            cn = float(np.linalg.norm(c))
            centroids[t] = c / cn if cn > 1e-12 else c

    prior_bases: List[Optional[np.ndarray]] = [None]
    prior_vecs: List[np.ndarray] = []
    for t in range(T):
        if t > 0:
            if prior_vecs:
                M = np.vstack(prior_vecs)
                _, s, Vt = np.linalg.svd(M, full_matrices=False)
                keep = s > max(1e-8, 1e-5 * float(s[0]))
                prior_bases.append(Vt[keep].T if np.any(keep) else None)
            else:
                prior_bases.append(None)
        for i in range(N):
            if spoken[t, i] and float(np.linalg.norm(Z[t, i])) > 1e-12:
                prior_vecs.append(Z[t, i])

    mag_by_lag: Dict[int, List[float]] = {k: [] for k in (1, 2, 3, 4, 5)}
    unit_by_lag: Dict[int, List[float]] = {k: [] for k in (1, 2, 3, 4, 5)}
    sil_mag_by_lag: Dict[int, List[float]] = {k: [] for k in (1, 2, 3, 4, 5)}
    sil_unit_by_lag: Dict[int, List[float]] = {k: [] for k in (1, 2, 3, 4, 5)}
    by_origin_round: Dict[int, Dict[int, List[float]]] = {}
    innov_bank: List[Tuple[int, np.ndarray]] = []
    censor_norm_aucs: List[Tuple[float, int]] = []
    basin_rows: List[Tuple[float, float, float, float, float]] = []

    for t in range(1, T):
        Q_prev = prior_bases[t]
        if Q_prev is None:
            continue
        for i in range(N):
            if not spoken[t, i]:
                continue
            u_it = Z[t, i]
            if float(np.linalg.norm(u_it)) <= 1e-12:
                continue
            r_it = u_it - Q_prev @ (Q_prev.T @ u_it)
            r_norm = float(np.linalg.norm(r_it))
            if r_norm < MIN_RESIDUAL_NORM:
                continue
            innov_bank.append((t, r_it))

            goes_silent = (t + 1 < T) and (not spoken[t + 1, i])
            avail_vals: List[float] = []
            lag_mag_map: Dict[int, float] = {}

            for lag in (1, 2, 3, 4, 5):
                t2 = t + lag
                if t2 >= T:
                    continue
                peers = [j for j in range(N) if j != i and spoken[t2, j]]
                if not peers:
                    continue
                mag_val = float(np.mean([float(np.dot(r_it, Z[t2, j])) for j in peers]))
                unit_val = mag_val / r_norm
                mag_by_lag[lag].append(mag_val)
                unit_by_lag[lag].append(unit_val)
                lag_mag_map[lag] = mag_val
                avail_vals.append(max(0.0, mag_val))

                by_origin_round.setdefault(t, {}).setdefault(lag, []).append(mag_val)

                if goes_silent and not np.any(spoken[t + 1 : t2 + 1, i]):
                    sil_mag_by_lag[lag].append(mag_val)
                    sil_unit_by_lag[lag].append(unit_val)

            if avail_vals:
                censor_norm_aucs.append((float(np.mean(avail_vals)), len(avail_vals)))

            if 1 in lag_mag_map and 2 in lag_mag_map and t >= 1 and t + 2 < T:
                basin_pull = float(np.dot(u_it, centroids[t + 1]) - np.dot(u_it, centroids[t - 1]))
                shared_peers = [j for j in range(N) if j != i and spoken[t + 1, j] and spoken[t + 2, j]]
                if shared_peers:
                    stick = float(np.mean([float(np.dot(Z[t + 1, j], Z[t + 2, j])) for j in shared_peers]))
                else:
                    stick = float(np.dot(centroids[t + 1], centroids[t + 2]))
                basin_rows.append((lag_mag_map[2], basin_pull, lag_mag_map[1], stick, float(t)))

    return {
        "mag_by_lag": mag_by_lag,
        "unit_by_lag": unit_by_lag,
        "sil_mag_by_lag": sil_mag_by_lag,
        "sil_unit_by_lag": sil_unit_by_lag,
        "by_origin_round": by_origin_round,
        "innov_bank": innov_bank,
        "censor_norm_aucs": censor_norm_aucs,
        "basin_rows": basin_rows,
    }


def _fit_decay_models(lag_means: Dict[int, float]) -> Dict[str, object]:
    lags = sorted(k for k, v in lag_means.items() if v is not None and v > 1e-5)
    if len(lags) < 2:
        return {"exp": None, "floor_exp": None}
    xs = np.array([float(k - 1) for k in lags], dtype=float)
    ys = np.array([float(lag_means[k]) for k in lags], dtype=float)
    ss_tot = float(np.sum((ys - np.mean(ys)) ** 2))

    fit1 = least_squares(
        lambda p: p[0] * np.exp(-p[1] * xs) - ys,
        x0=[max(ys[0], 1e-4), 0.3],
        bounds=([0.0, 0.0], [10.0, 10.0]),
    )
    a1, lam1 = float(fit1.x[0]), float(fit1.x[1])
    pred1 = a1 * np.exp(-lam1 * xs)
    r2_1 = round(1.0 - float(np.sum((ys - pred1) ** 2)) / ss_tot, 4) if ss_tot > 1e-12 else 1.0
    hl1 = round(math.log(2.0) / lam1, 2) if lam1 > 1e-4 else None
    exp_out = {"a": round(a1, 4), "lambda": round(lam1, 4), "half_life": hl1, "r2": r2_1}

    floor_out = None
    if len(lags) >= 3:
        c0 = max(0.0, float(np.min(ys)) * 0.8)
        a0 = max(1e-4, float(ys[0] - c0))
        fit2 = least_squares(
            lambda p: p[0] + p[1] * np.exp(-p[2] * xs) - ys,
            x0=[c0, a0, 0.5],
            bounds=([0.0, 0.0, 0.0], [10.0, 10.0, 10.0]),
        )
        c2, a2, lam2 = float(fit2.x[0]), float(fit2.x[1]), float(fit2.x[2])
        pred2 = c2 + a2 * np.exp(-lam2 * xs)
        r2_2 = round(1.0 - float(np.sum((ys - pred2) ** 2)) / ss_tot, 4) if ss_tot > 1e-12 else 1.0
        hl2 = round(math.log(2.0) / lam2, 2) if lam2 > 1e-4 else None
        floor_out = {
            "floor_c": round(c2, 4),
            "amp_a": round(a2, 4),
            "lambda_early": round(lam2, 4),
            "half_life_early": hl2,
            "r2": r2_2,
        }

    return {"exp": exp_out, "floor_exp": floor_out}


def _ols_standardized(rows: List[Tuple[float, float, float, float, float]]) -> Optional[np.ndarray]:
    if len(rows) < 15:
        return None
    arr = np.asarray(rows, dtype=float)
    y = arr[:, 0]
    X = arr[:, 1:]
    y_std = float(np.std(y))
    x_stds = np.std(X, axis=0)
    if y_std <= 1e-12:
        return None
    yz = (y - float(np.mean(y))) / y_std
    Xz = np.zeros_like(X)
    for j in range(X.shape[1]):
        if x_stds[j] > 1e-12:
            Xz[:, j] = (X[:, j] - float(np.mean(X[:, j]))) / x_stds[j]
    return np.linalg.lstsq(Xz, yz, rcond=None)[0]


def analyze_cohort(name: str, items: List[Dict[str, object]], enc: OnnxDenseTextEncoder, n_boot: int = 800) -> Dict[str, object]:
    t0 = time.perf_counter()
    traces_data: List[Dict[str, object]] = []
    encoded_traces: List[Tuple[np.ndarray, np.ndarray, str, str]] = []

    for it in items:
        res = _encode_trace(it, enc)
        if res is not None:
            encoded_traces.append(res)

    for Z, spoken, tid, topic in encoded_traces:
        traces_data.append(
            {
                "id": tid,
                "topic": topic,
                "Z": Z,
                "spoken": spoken,
                "fwd": _extract_trace_echoes(Z, spoken, reverse=False),
                "rev": _extract_trace_echoes(Z, spoken, reverse=True),
            }
        )

    M = len(traces_data)
    rng = np.random.RandomState(42)

    topic_groups: Dict[str, List[int]] = {}
    for idx, td in enumerate(traces_data):
        topic_groups.setdefault(str(td["topic"]), []).append(idx)

    placebo_cross_by_lag: Dict[int, List[List[float]]] = {k: [[] for _ in range(M)] for k in (1, 2, 3, 4, 5)}
    for idx, td in enumerate(traces_data):
        Z_a, sp_a = td["Z"], td["spoken"]
        T_a = Z_a.shape[0]
        same_t = [j for j in topic_groups.get(str(td["topic"]), []) if j != idx and traces_data[j]["fwd"]["innov_bank"]]
        pool_j = same_t if same_t else [j for j in range(M) if j != idx and traces_data[j]["fwd"]["innov_bank"]]
        if not pool_j:
            continue
        donor_idx = pool_j[int(rng.randint(0, len(pool_j)))]
        donor_bank = traces_data[donor_idx]["fwd"]["innov_bank"]
        chosen = rng.choice(len(donor_bank), size=min(12, len(donor_bank)), replace=False)
        for ci in chosen:
            t_d, r_vec = donor_bank[int(ci)]
            if t_d >= T_a:
                continue
            for lag in (1, 2, 3, 4, 5):
                t2 = t_d + lag
                if t2 >= T_a:
                    continue
                peers = np.where(sp_a[t2])[0]
                if len(peers) > 0:
                    placebo_cross_by_lag[lag][idx].append(float(np.mean(Z_a[t2, peers] @ r_vec)))

    def _boot_lag_stats(per_trace_lists: List[List[float]]) -> Dict[str, object]:
        all_vals = [v for sub in per_trace_lists for v in sub]
        n_utt = len(all_vals)
        n_tr = sum(1 for sub in per_trace_lists if sub)
        if n_utt == 0:
            return {"n_utt": 0, "n_traces": 0, "mean": None, "ci95": None}
        pt_mean = float(np.mean(all_vals))
        b_means = []
        for _ in range(n_boot):
            idxs = rng.randint(0, M, size=M)
            vals = [v for k in idxs for v in per_trace_lists[k]]
            if vals:
                b_means.append(float(np.mean(vals)))
        lo, hi = (float(np.quantile(b_means, 0.025)), float(np.quantile(b_means, 0.975))) if b_means else (pt_mean, pt_mean)
        return {"n_utt": n_utt, "n_traces": n_tr, "mean": round(pt_mean, 4), "ci95": [round(lo, 4), round(hi, 4)]}

    def _boot_diff_stats(lists_a: List[List[float]], lists_b: List[List[float]]) -> Dict[str, object]:
        va = [v for sub in lists_a for v in sub]
        vb = [v for sub in lists_b for v in sub]
        if not va or not vb:
            return {"diff": None, "ci95": None, "p_two_sided": None}
        pt_diff = float(np.mean(va) - np.mean(vb))
        b_diffs = []
        for _ in range(n_boot):
            idxs = rng.randint(0, M, size=M)
            sa = [v for k in idxs for v in lists_a[k]]
            sb = [v for k in idxs for v in lists_b[k]]
            if sa and sb:
                b_diffs.append(float(np.mean(sa) - np.mean(sb)))
        if not b_diffs:
            return {"diff": round(pt_diff, 4), "ci95": [round(pt_diff, 4), round(pt_diff, 4)], "p_two_sided": None}
        arr = np.asarray(b_diffs)
        lo, hi = float(np.quantile(arr, 0.025)), float(np.quantile(arr, 0.975))
        p_val = float(2.0 * min(np.mean(arr <= 0.0), np.mean(arr >= 0.0)))
        return {"diff": round(pt_diff, 4), "ci95": [round(lo, 4), round(hi, 4)], "p_two_sided": round(min(1.0, p_val), 4)}

    mag_fwd_stats, mag_rev_stats, fwd_minus_rev_stats, cross_placebo_stats = {}, {}, {}, {}
    sil_mag_stats, sil_rev_stats, sil_diff_stats = {}, {}, {}

    for lag in (1, 2, 3, 4, 5):
        f_lists = [td["fwd"]["mag_by_lag"][lag] for td in traces_data]
        r_lists = [td["rev"]["mag_by_lag"][lag] for td in traces_data]
        sf_lists = [td["fwd"]["sil_mag_by_lag"][lag] for td in traces_data]
        sr_lists = [td["rev"]["sil_mag_by_lag"][lag] for td in traces_data]
        mag_fwd_stats[str(lag)] = _boot_lag_stats(f_lists)
        mag_rev_stats[str(lag)] = _boot_lag_stats(r_lists)
        fwd_minus_rev_stats[str(lag)] = _boot_diff_stats(f_lists, r_lists)
        cross_placebo_stats[str(lag)] = _boot_lag_stats(placebo_cross_by_lag[lag])
        sil_mag_stats[str(lag)] = _boot_lag_stats(sf_lists)
        sil_rev_stats[str(lag)] = _boot_lag_stats(sr_lists)
        sil_diff_stats[str(lag)] = _boot_diff_stats(sf_lists, sr_lists)

    all_means = {k: mag_fwd_stats[str(k)]["mean"] for k in (1, 2, 3, 4, 5) if mag_fwd_stats[str(k)]["n_utt"] >= 15}
    sil_means = {k: sil_mag_stats[str(k)]["mean"] for k in (1, 2, 3, 4, 5) if sil_mag_stats[str(k)]["n_utt"] >= 15}
    all_fits = _fit_decay_models(all_means)
    sil_fits = _fit_decay_models(sil_means)

    sil_lam_boot: List[float] = []
    if len(sil_means) >= 2:
        valid_sil_lags = sorted(sil_means.keys())
        for _ in range(300):
            idxs = rng.randint(0, M, size=M)
            lm = {}
            for k in valid_sil_lags:
                vs = [v for j in idxs for v in traces_data[j]["fwd"]["sil_mag_by_lag"][k]]
                if vs and float(np.mean(vs)) > 1e-5:
                    lm[k] = float(np.mean(vs))
            if len(lm) >= 2:
                f_b = _fit_decay_models(lm)["exp"]
                if f_b is not None:
                    sil_lam_boot.append(float(f_b["lambda"]))
    sil_lam_ci = (
        [round(float(np.quantile(sil_lam_boot, 0.025)), 4), round(float(np.quantile(sil_lam_boot, 0.975)), 4)]
        if len(sil_lam_boot) >= 20
        else None
    )

    all_basin_rows = [row for td in traces_data for row in td["fwd"]["basin_rows"]]
    pt_beta = _ols_standardized(all_basin_rows)
    basin_reg: Dict[str, object] = {"n_rows": len(all_basin_rows)}
    if pt_beta is not None:
        b_betas = []
        for _ in range(n_boot):
            idxs = rng.randint(0, M, size=M)
            bb = _ols_standardized([row for j in idxs for row in traces_data[j]["fwd"]["basin_rows"]])
            if bb is not None:
                b_betas.append(bb)
        names = ["basin_pull", "lag1_echo", "peer_stickiness", "origin_round"]
        b_arr = np.vstack(b_betas) if b_betas else np.zeros((1, 4))
        for j, bname in enumerate(names):
            col = b_arr[:, j]
            p_two = float(2.0 * min(np.mean(col <= 0.0), np.mean(col >= 0.0)))
            basin_reg[bname] = {
                "std_beta": round(float(pt_beta[j]), 4),
                "ci95": [round(float(np.quantile(col, 0.025)), 4), round(float(np.quantile(col, 0.975)), 4)],
                "p_boot": round(min(1.0, p_two), 4),
            }

    origin_table: Dict[str, Dict[str, float]] = {}
    for t_orig in (1, 2, 3, 4):
        sub_row: Dict[str, float] = {}
        for lag in (1, 2, 3, 4):
            vs = [v for td in traces_data for v in td["fwd"]["by_origin_round"].get(t_orig, {}).get(lag, [])]
            if len(vs) >= 10:
                sub_row[f"lag{lag}"] = round(float(np.mean(vs)), 4)
        if sub_row:
            origin_table[f"t={t_orig}"] = sub_row

    all_aucs = [a for td in traces_data for a, _ in td["fwd"]["censor_norm_aucs"]]
    auc_q = [round(float(q), 4) for q in np.quantile(all_aucs, [0.1, 0.25, 0.5, 0.75, 0.9])] if all_aucs else []

    return {
        "cohort": name,
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "n_traces": M,
        "min_residual_norm": MIN_RESIDUAL_NORM,
        "mag_fwd_by_lag": mag_fwd_stats,
        "mag_rev_placebo_by_lag": mag_rev_stats,
        "fwd_minus_rev_by_lag": fwd_minus_rev_stats,
        "cross_trace_placebo_by_lag": cross_placebo_stats,
        "post_silence_mag_by_lag": sil_mag_stats,
        "post_silence_rev_by_lag": sil_rev_stats,
        "post_silence_fwd_minus_rev": sil_diff_stats,
        "all_turn_fits": all_fits,
        "post_silence_fits": sil_fits,
        "post_silence_lambda_ci95": sil_lam_ci,
        "controlled_basin_regression": basin_reg,
        "origin_round_stratified_mag": origin_table,
        "censor_norm_auc_quantiles": auc_q,
    }


def main(argv=None) -> None:
    os.chdir(str(REPO_ROOT))
    parser = argparse.ArgumentParser(description="543-trace Hawkes / causal echo / placebo benchmark")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--backbone", default="minilm")
    parser.add_argument("--n-boot", type=int, default=800)
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir, default_dir=DEFAULT_SILENCE_OUT_DIR)
    t_start = time.perf_counter()
    enc = OnnxDenseTextEncoder(backbone=args.backbone)

    inst_items = [_load_sample_item(p) for p in INSTITUTIONAL_FILES if os.path.exists(p)]
    neg_items = ensure_negotiation_cache()
    mallm_items = ensure_mallm_debate_cache()
    seantw_all, _ = ensure_seantw_debate_cache()

    seantw_sparse, seantw_dense = [], []
    for it in seantw_all:
        turns = it["turns"]
        rds = sorted({int(t["round"]) for t in turns})
        spks = sorted({str(t["speaker"]) for t in turns})
        grid = {(r, s): "" for r in rds for s in spks}
        for t in turns:
            grid[(int(t["round"]), str(t["speaker"]))] += str(t["text"])
        sp = np.array([[bool(grid[(r, s)].strip()) for s in spks] for r in rds])
        if float(1.0 - sp.mean()) > 0.10:
            seantw_sparse.append(it)
        else:
            seantw_dense.append(it)
    seantw_items = seantw_sparse + seantw_dense[: max(0, 250 - len(seantw_sparse))]

    cohorts = [
        analyze_cohort("institutional_human_15", inst_items, enc, n_boot=args.n_boot),
        analyze_cohort("negotiation_78", neg_items, enc, n_boot=args.n_boot),
        analyze_cohort("seantw_human_250", seantw_items, enc, n_boot=args.n_boot),
        analyze_cohort("mallm_llm_200", mallm_items, enc, n_boot=args.n_boot),
    ]

    out_path = os.path.join(out_dir, "wider_hawkes_results.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump({"total_elapsed_s": round(time.perf_counter() - t_start, 1), "cohorts": cohorts}, fh, indent=2)
    print(f"Completed 543-trace Hawkes benchmark in {time.perf_counter() - t_start:.1f}s -> {out_path}")


if __name__ == "__main__":
    main()
