from __future__ import annotations

import argparse
import json
import math
import os
import pickle
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from scripts.benchmarks.common import REPO_ROOT, resolve_output_dir
from scripts.benchmarks.wider_hawkes_benchmark import (
    MIN_RESIDUAL_NORM,
    _extract_trace_echoes,
    _fit_decay_models,
    _ols_standardized,
)

BACKBONE_ORDER = ["minilm", "bge_base", "e5_base", "gte_modernbert"]
N_BOOT = 500
N_SIL_LAM_BOOT = 300


def _compute_anisotropy_and_residual_stats(
    encoded_traces: List[Tuple[np.ndarray, np.ndarray, str, str]],
    seed: int = 42,
) -> Dict[str, Any]:
    rng = np.random.RandomState(seed)
    all_vecs: List[np.ndarray] = []
    trace_ids_arr: List[int] = []
    within_cos_means: List[float] = []
    all_r_norms: List[float] = []
    kept_r_norms: List[float] = []

    for tidx, (Z, spoken, _, _) in enumerate(encoded_traces):
        Z64 = Z.astype(np.float64)
        sp = np.asarray(spoken, dtype=bool)
        vecs = Z64[sp]
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        valid = norms[:, 0] > 1e-12
        vecs = vecs[valid] / norms[valid]
        if len(vecs) == 0:
            continue
        all_vecs.append(vecs)
        trace_ids_arr.extend([tidx] * len(vecs))

        if len(vecs) >= 2:
            G = vecs @ vecs.T
            within_cos_means.append(float(np.mean(G[np.triu_indices(len(vecs), k=1)])))

        T, N, _ = Z64.shape
        prior_vecs: List[np.ndarray] = []
        for t in range(T):
            Q_prev = None
            if t > 0 and prior_vecs:
                M = np.vstack(prior_vecs)
                _, s, Vt = np.linalg.svd(M, full_matrices=False)
                keep = s > max(1e-8, 1e-5 * float(s[0]))
                if np.any(keep):
                    Q_prev = Vt[keep].T
            for i in range(N):
                if sp[t, i]:
                    u = Z64[t, i]
                    un = float(np.linalg.norm(u))
                    if un > 1e-12:
                        u = u / un
                        if Q_prev is not None:
                            rn = float(np.linalg.norm(u - Q_prev @ (Q_prev.T @ u)))
                            all_r_norms.append(rn)
                            if rn >= MIN_RESIDUAL_NORM:
                                kept_r_norms.append(rn)
                        prior_vecs.append(u)

    U = np.vstack(all_vecs)
    t_idx = np.asarray(trace_ids_arr, dtype=int)
    n_total, d = U.shape

    n_pairs = 10000
    a_idx = rng.randint(0, n_total, size=n_pairs * 2)
    b_idx = rng.randint(0, n_total, size=n_pairs * 2)
    cross_mask = t_idx[a_idx] != t_idx[b_idx]
    a_sel = a_idx[cross_mask][:n_pairs]
    b_sel = b_idx[cross_mask][:n_pairs]
    cross_cos = np.sum(U[a_sel] * U[b_sel], axis=1)
    q10, q50, q90 = [round(float(q), 4) for q in np.quantile(cross_cos, [0.1, 0.5, 0.9])]

    eig_u = np.maximum(0.0, np.linalg.eigvalsh(U.T @ U))
    sum_u = float(np.sum(eig_u))
    pr_uncentered = (sum_u ** 2) / float(np.sum(eig_u ** 2)) if np.sum(eig_u ** 2) > 1e-12 else 1.0
    top1_frac = float(np.max(eig_u)) / sum_u if sum_u > 1e-12 else 0.0

    U_c = U - U.mean(axis=0, keepdims=True)
    eig_c = np.maximum(0.0, np.linalg.eigvalsh(U_c.T @ U_c))
    sum_c = float(np.sum(eig_c))
    pr_centered = (sum_c ** 2) / float(np.sum(eig_c ** 2)) if np.sum(eig_c ** 2) > 1e-12 else 1.0
    pct_above = (len(kept_r_norms) / float(len(all_r_norms))) if all_r_norms else 0.0

    return {
        "n_spoken_embeddings": int(n_total),
        "dim": int(d),
        "anisotropy_cos": round(float(np.mean(cross_cos)), 4),
        "anisotropy_cos_std": round(float(np.std(cross_cos)), 4),
        "anisotropy_cos_q10_q50_q90": [q10, q50, q90],
        "within_trace_cos": round(float(np.mean(within_cos_means)), 4) if within_cos_means else None,
        "eff_dim_pr": round(float(pr_uncentered), 2),
        "eff_dim_pr_centered": round(float(pr_centered), 2),
        "top1_sv_energy_frac": round(float(top1_frac), 4),
        "n_turns_t_ge_1": int(len(all_r_norms)),
        "mean_r_norm_all": round(float(np.mean(all_r_norms)), 4) if all_r_norms else None,
        "mean_r_norm_kept": round(float(np.mean(kept_r_norms)), 4) if kept_r_norms else None,
        "pct_above_min_residual": round(float(pct_above), 4),
    }


def _loto_center_traces(
    traces: List[Tuple[np.ndarray, np.ndarray, str, str]],
    external_tot_sum: Optional[np.ndarray] = None,
    external_tot_cnt: Optional[int] = None,
) -> Tuple[List[Tuple[np.ndarray, np.ndarray, str, str]], Dict[str, Any]]:
    sums = []
    counts = []
    for Z, sp, _, _ in traces:
        vecs = Z[sp].astype(np.float64)
        sums.append(vecs.sum(axis=0))
        counts.append(len(vecs))

    if external_tot_sum is not None and external_tot_cnt is not None:
        tot_sum = external_tot_sum.astype(np.float64)
        tot_cnt = int(external_tot_cnt)
        ref_mode = "full_corpus_loto"
    else:
        tot_sum = np.sum(sums, axis=0)
        tot_cnt = int(np.sum(counts))
        ref_mode = "cohort_loto"

    mean_mu_norms: List[float] = []
    out: List[Tuple[np.ndarray, np.ndarray, str, str]] = []
    for idx, (Z, sp, tid, topic) in enumerate(traces):
        other_cnt = tot_cnt - counts[idx]
        mu_other = np.zeros(Z.shape[2], dtype=np.float64) if other_cnt <= 0 else (tot_sum - sums[idx]) / float(other_cnt)
        mean_mu_norms.append(float(np.linalg.norm(mu_other)))
        Z_c = np.zeros_like(Z, dtype=np.float64)
        if np.any(sp):
            v = Z[sp].astype(np.float64) - mu_other
            n = np.linalg.norm(v, axis=1, keepdims=True)
            Z_c[sp] = np.where(n > 1e-12, v / np.maximum(n, 1e-12), 0.0)
        out.append((Z_c, sp, tid, topic))

    return out, {
        "reference_mean_mode": ref_mode,
        "reference_pool_embeddings": tot_cnt,
        "mean_reference_mu_norm": round(float(np.mean(mean_mu_norms)), 4) if mean_mu_norms else 0.0,
    }


def _ols_from_sufficient(cnt: float, s_vec: np.ndarray, gram: np.ndarray) -> Optional[np.ndarray]:
    if cnt < 15:
        return None
    mu = s_vec / cnt
    cov = gram / cnt - np.outer(mu, mu)
    var = np.maximum(0.0, np.diag(cov))
    if var[0] <= 1e-24:
        return None
    stds = np.sqrt(var)
    valid_x = stds[1:] > 1e-12
    R_xx = np.zeros((4, 4), dtype=np.float64)
    R_xy = np.zeros(4, dtype=np.float64)
    for j in range(4):
        if not valid_x[j]:
            continue
        R_xy[j] = cov[0, j + 1] / (stds[0] * stds[j + 1])
        for k in range(4):
            if valid_x[k]:
                R_xx[j, k] = cov[j + 1, k + 1] / (stds[j + 1] * stds[k + 1])
    return np.linalg.lstsq(R_xx, R_xy, rcond=None)[0]


def _analyze_cohort_full(
    cohort_name: str,
    encoded_traces: List[Tuple[np.ndarray, np.ndarray, str, str]],
    ref_meta: Dict[str, Any],
    n_boot: int = N_BOOT,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    aniso = _compute_anisotropy_and_residual_stats(encoded_traces, seed=42)

    traces_data: List[Dict[str, Any]] = []
    for Z_raw, spoken, tid, topic in encoded_traces:
        Z = Z_raw.astype(np.float64)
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
    n_same_topic_donors = n_cross_topic_donors = n_no_donor = 0

    for idx, td in enumerate(traces_data):
        Z_a, sp_a = td["Z"], td["spoken"]
        T_a = Z_a.shape[0]
        same_t = [j for j in topic_groups.get(str(td["topic"]), []) if j != idx and traces_data[j]["fwd"]["innov_bank"]]
        if same_t:
            pool_j = same_t
            n_same_topic_donors += 1
        else:
            pool_j = [j for j in range(M) if j != idx and traces_data[j]["fwd"]["innov_bank"]]
            if pool_j:
                n_cross_topic_donors += 1
            else:
                n_no_donor += 1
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

    boot_idx = rng.randint(0, M, size=(n_boot, M))

    def _boot_lag_stats(per_trace_lists: List[List[float]]) -> Dict[str, Any]:
        sums = np.array([sum(sub) for sub in per_trace_lists], dtype=np.float64)
        cnts = np.array([len(sub) for sub in per_trace_lists], dtype=np.float64)
        n_utt = int(cnts.sum())
        n_tr = int(np.sum(cnts > 0))
        if n_utt == 0:
            return {"n_utt": 0, "n_traces": 0, "mean": None, "ci95": None}
        pt_mean = float(sums.sum() / cnts.sum())
        b_cnts = cnts[boot_idx].sum(axis=1)
        valid = b_cnts > 0
        if np.any(valid):
            b_means = sums[boot_idx][valid].sum(axis=1) / b_cnts[valid]
            lo, hi = float(np.quantile(b_means, 0.025)), float(np.quantile(b_means, 0.975))
        else:
            lo, hi = pt_mean, pt_mean
        return {"n_utt": n_utt, "n_traces": n_tr, "mean": round(pt_mean, 4), "ci95": [round(lo, 4), round(hi, 4)]}

    def _boot_diff_stats(lists_a: List[List[float]], lists_b: List[List[float]]) -> Dict[str, Any]:
        sa = np.array([sum(sub) for sub in lists_a], dtype=np.float64)
        ca = np.array([len(sub) for sub in lists_a], dtype=np.float64)
        sb = np.array([sum(sub) for sub in lists_b], dtype=np.float64)
        cb = np.array([len(sub) for sub in lists_b], dtype=np.float64)
        if ca.sum() == 0 or cb.sum() == 0:
            return {"diff": None, "ci95": None, "p_two_sided": None}
        pt_diff = float(sa.sum() / ca.sum() - sb.sum() / cb.sum())
        bca = ca[boot_idx].sum(axis=1)
        bcb = cb[boot_idx].sum(axis=1)
        valid = (bca > 0) & (bcb > 0)
        if not np.any(valid):
            return {"diff": round(pt_diff, 4), "ci95": [round(pt_diff, 4), round(pt_diff, 4)], "p_two_sided": None}
        b_diffs = (sa[boot_idx][valid].sum(axis=1) / bca[valid]) - (sb[boot_idx][valid].sum(axis=1) / bcb[valid])
        lo, hi = float(np.quantile(b_diffs, 0.025)), float(np.quantile(b_diffs, 0.975))
        p_val = float(2.0 * min(np.mean(b_diffs <= 0.0), np.mean(b_diffs >= 0.0)))
        return {"diff": round(pt_diff, 4), "ci95": [round(lo, 4), round(hi, 4)], "p_two_sided": round(min(1.0, p_val), 4)}

    mag_fwd_stats: Dict[str, Any] = {}
    mag_rev_stats: Dict[str, Any] = {}
    fwd_minus_rev_stats: Dict[str, Any] = {}
    cross_placebo_stats: Dict[str, Any] = {}
    fwd_minus_cross_stats: Dict[str, Any] = {}
    unit_fwd_stats: Dict[str, Any] = {}
    unit_rev_stats: Dict[str, Any] = {}
    unit_diff_stats: Dict[str, Any] = {}
    sil_mag_stats: Dict[str, Any] = {}
    sil_rev_stats: Dict[str, Any] = {}
    sil_diff_stats: Dict[str, Any] = {}

    for lag in (1, 2, 3, 4, 5):
        f_lists = [td["fwd"]["mag_by_lag"][lag] for td in traces_data]
        r_lists = [td["rev"]["mag_by_lag"][lag] for td in traces_data]
        uf_lists = [td["fwd"]["unit_by_lag"][lag] for td in traces_data]
        ur_lists = [td["rev"]["unit_by_lag"][lag] for td in traces_data]
        c_lists = placebo_cross_by_lag[lag]
        sf_lists = [td["fwd"]["sil_mag_by_lag"][lag] for td in traces_data]
        sr_lists = [td["rev"]["sil_mag_by_lag"][lag] for td in traces_data]

        mag_fwd_stats[str(lag)] = _boot_lag_stats(f_lists)
        mag_rev_stats[str(lag)] = _boot_lag_stats(r_lists)
        fwd_minus_rev_stats[str(lag)] = _boot_diff_stats(f_lists, r_lists)
        cross_placebo_stats[str(lag)] = _boot_lag_stats(c_lists)
        fwd_minus_cross_stats[str(lag)] = _boot_diff_stats(f_lists, c_lists)
        unit_fwd_stats[str(lag)] = _boot_lag_stats(uf_lists)
        unit_rev_stats[str(lag)] = _boot_lag_stats(ur_lists)
        unit_diff_stats[str(lag)] = _boot_diff_stats(uf_lists, ur_lists)
        sil_mag_stats[str(lag)] = _boot_lag_stats(sf_lists)
        sil_rev_stats[str(lag)] = _boot_lag_stats(sr_lists)
        sil_diff_stats[str(lag)] = _boot_diff_stats(sf_lists, sr_lists)

    all_means = {k: mag_fwd_stats[str(k)]["mean"] for k in (1, 2, 3, 4, 5) if mag_fwd_stats[str(k)]["n_utt"] >= 15}
    sil_means = {k: sil_mag_stats[str(k)]["mean"] for k in (1, 2, 3, 4, 5) if sil_mag_stats[str(k)]["n_utt"] >= 15}
    all_fits = _fit_decay_models(all_means)
    sil_fits = _fit_decay_models(sil_means)

    def _boot_exp_ci(lag_means_dict: Dict[int, float], field_key: str) -> Tuple[Optional[List[float]], Optional[List[float]]]:
        if len(lag_means_dict) < 2:
            return None, None
        valid_lags = sorted(lag_means_dict.keys())
        lag_sums = {k: np.array([sum(td["fwd"][field_key][k]) for td in traces_data], dtype=np.float64) for k in valid_lags}
        lag_cnts = {k: np.array([len(td["fwd"][field_key][k]) for td in traces_data], dtype=np.float64) for k in valid_lags}
        lam_samples: List[float] = []
        hl_samples: List[float] = []
        for b in range(min(N_SIL_LAM_BOOT, n_boot)):
            idxs = boot_idx[b]
            lm = {}
            for k in valid_lags:
                c = float(lag_cnts[k][idxs].sum())
                if c > 0:
                    m = float(lag_sums[k][idxs].sum() / c)
                    if m > 1e-5:
                        lm[k] = m
            if len(lm) >= 2:
                f_b = _fit_decay_models(lm)["exp"]
                if f_b is not None:
                    lv = float(f_b["lambda"])
                    lam_samples.append(lv)
                    if lv > 1e-4:
                        hl_samples.append(math.log(2.0) / lv)
        lam_ci = (
            [round(float(np.quantile(lam_samples, 0.025)), 4), round(float(np.quantile(lam_samples, 0.975)), 4)]
            if len(lam_samples) >= 20
            else None
        )
        hl_ci = (
            [round(float(np.quantile(hl_samples, 0.025)), 2), round(float(np.quantile(hl_samples, 0.975)), 2)]
            if len(hl_samples) >= 20
            else None
        )
        return lam_ci, hl_ci

    all_lam_ci, all_hl_ci = _boot_exp_ci(all_means, "mag_by_lag")
    sil_lam_ci, sil_hl_ci = _boot_exp_ci(sil_means, "sil_mag_by_lag")

    all_basin_rows = [row for td in traces_data for row in td["fwd"]["basin_rows"]]
    pt_beta = _ols_standardized(all_basin_rows)
    basin_reg: Dict[str, Any] = {
        "n_rows": len(all_basin_rows),
        "n_traces_contributing": sum(1 for td in traces_data if td["fwd"]["basin_rows"]),
    }
    if pt_beta is not None:
        tr_cnts = np.zeros(M, dtype=np.float64)
        tr_sums = np.zeros((M, 5), dtype=np.float64)
        tr_grams = np.zeros((M, 5, 5), dtype=np.float64)
        for idx, td in enumerate(traces_data):
            rows_i = td["fwd"]["basin_rows"]
            if rows_i:
                arr = np.asarray(rows_i, dtype=np.float64)
                tr_cnts[idx] = float(len(arr))
                tr_sums[idx] = arr.sum(axis=0)
                tr_grams[idx] = arr.T @ arr

        pt_suff = _ols_from_sufficient(float(tr_cnts.sum()), tr_sums.sum(axis=0), tr_grams.sum(axis=0))
        assert pt_suff is not None and np.allclose(pt_beta, pt_suff, atol=1e-7)

        b_betas = []
        for b in range(n_boot):
            idxs = boot_idx[b]
            bb = _ols_from_sufficient(float(tr_cnts[idxs].sum()), tr_sums[idxs].sum(axis=0), tr_grams[idxs].sum(axis=0))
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

    origin_table: Dict[str, Dict[str, Dict[str, Any]]] = {}
    for t_orig in (1, 2, 3, 4):
        sub_row: Dict[str, Dict[str, Any]] = {}
        for lag in (1, 2, 3, 4):
            vs = [v for td in traces_data for v in td["fwd"]["by_origin_round"].get(t_orig, {}).get(lag, [])]
            if len(vs) >= 10:
                sub_row[f"lag{lag}"] = {"mean": round(float(np.mean(vs)), 4), "n_utt": len(vs)}
        if sub_row:
            origin_table[f"t={t_orig}"] = sub_row

    all_aucs = [a for td in traces_data for a, _ in td["fwd"]["censor_norm_aucs"]]
    auc_q = [round(float(q), 4) for q in np.quantile(all_aucs, [0.1, 0.25, 0.5, 0.75, 0.9])] if all_aucs else []

    return {
        "cohort": cohort_name,
        "analysis_elapsed_s": round(time.perf_counter() - t0, 2),
        "n_traces": M,
        "min_residual_norm": MIN_RESIDUAL_NORM,
        "n_boot": n_boot,
        "centering": ref_meta,
        "donor_audit": {
            "n_unique_topics": len(topic_groups),
            "n_same_topic_donors": n_same_topic_donors,
            "n_cross_topic_donors": n_cross_topic_donors,
            "n_no_donor": n_no_donor,
            "frac_same_topic": round(n_same_topic_donors / float(max(M, 1)), 4),
        },
        "anisotropy": aniso,
        "mag_fwd_by_lag": mag_fwd_stats,
        "mag_rev_placebo_by_lag": mag_rev_stats,
        "fwd_minus_rev_by_lag": fwd_minus_rev_stats,
        "cross_trace_placebo_by_lag": cross_placebo_stats,
        "fwd_minus_cross_placebo_by_lag": fwd_minus_cross_stats,
        "unit_fwd_by_lag": unit_fwd_stats,
        "unit_rev_by_lag": unit_rev_stats,
        "unit_fwd_minus_rev_by_lag": unit_diff_stats,
        "post_silence_mag_by_lag": sil_mag_stats,
        "post_silence_rev_by_lag": sil_rev_stats,
        "post_silence_fwd_minus_rev": sil_diff_stats,
        "all_turn_fits": all_fits,
        "all_turn_lambda_ci95": all_lam_ci,
        "all_turn_half_life_ci95": all_hl_ci,
        "post_silence_fits": sil_fits,
        "post_silence_lambda_ci95": sil_lam_ci,
        "post_silence_half_life_ci95": sil_hl_ci,
        "controlled_basin_regression": basin_reg,
        "origin_round_stratified_mag": origin_table,
        "censor_norm_auc_quantiles": auc_q,
    }


def _backbone_worker(args_pair: Tuple[str, str]) -> Tuple[str, Dict[str, Any]]:
    bname, out_dir = args_pair
    t0 = time.perf_counter()
    with open(os.path.join(out_dir, "corpus_inventory.pkl"), "rb") as fh:
        inv = pickle.load(fh)
    with open(os.path.join(out_dir, f"dense_{bname}.pkl"), "rb") as fh:
        trace_Z = pickle.load(fh)["trace_Z"]

    traces_a = [tr for tr in inv["traces"] if tr["suite_a_eligible"]]
    cohort_order = inv["cohort_order"]

    by_cohort_raw: Dict[str, List[Tuple[np.ndarray, np.ndarray, str, str]]] = {
        cname: [
            (trace_Z[tr["trace_id"]], tr["spoken_mask"], tr["trace_id"], tr["topic"])
            for tr in traces_a
            if tr["cohort"] == cname
        ]
        for cname in cohort_order
    }
    pooled_raw = [(trace_Z[tr["trace_id"]], tr["spoken_mask"], tr["trace_id"], tr["topic"]) for tr in traces_a]

    corp_sum = None
    corp_cnt = 0
    for Z, sp, _, _ in pooled_raw:
        vecs = Z[sp].astype(np.float64)
        s = vecs.sum(axis=0)
        corp_sum = s.copy() if corp_sum is None else (corp_sum + s)
        corp_cnt += len(vecs)

    arms_out: Dict[str, Dict[str, Any]] = {"loto_cohort": {}, "loto_corpus": {}, "raw": {}}

    for cname in cohort_order:
        raw_list = by_cohort_raw[cname]
        c_loto, c_meta = _loto_center_traces(raw_list)
        if len(raw_list) < 3:
            c_meta["small_n_warning"] = f"Cohort N={len(raw_list)}; use loto_corpus reference mean for stable centering."
        arms_out["loto_cohort"][cname] = _analyze_cohort_full(cname, c_loto, c_meta, n_boot=N_BOOT)

        g_loto, g_meta = _loto_center_traces(raw_list, external_tot_sum=corp_sum, external_tot_cnt=corp_cnt)
        arms_out["loto_corpus"][cname] = _analyze_cohort_full(cname, g_loto, g_meta, n_boot=N_BOOT)

        r_meta = {"reference_mean_mode": "raw_uncentered", "reference_pool_embeddings": 0, "mean_reference_mu_norm": 0.0}
        arms_out["raw"][cname] = _analyze_cohort_full(cname, raw_list, r_meta, n_boot=N_BOOT)

    p_loto, p_meta = _loto_center_traces(pooled_raw, external_tot_sum=corp_sum, external_tot_cnt=corp_cnt)
    arms_out["loto_corpus"]["pooled_all_974"] = _analyze_cohort_full("pooled_all_974", p_loto, p_meta, n_boot=N_BOOT)
    arms_out["loto_cohort"]["pooled_all_974"] = arms_out["loto_corpus"]["pooled_all_974"]
    arms_out["raw"]["pooled_all_974"] = _analyze_cohort_full(
        "pooled_all_974",
        pooled_raw,
        {"reference_mean_mode": "raw_uncentered", "reference_pool_embeddings": 0, "mean_reference_mu_norm": 0.0},
        n_boot=N_BOOT,
    )

    dt = round(time.perf_counter() - t0, 2)
    print(f"[Suite A] Completed {bname:<15} in {dt}s", flush=True)
    return bname, {"backbone": bname, "elapsed_s": dt, "arms": arms_out}


def main(argv=None) -> None:
    os.chdir(str(REPO_ROOT))
    parser = argparse.ArgumentParser(description="Stage 4: Full-corpus Suite A causal echo, placebos, decay fits & basin OLS")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir)
    t0 = time.perf_counter()
    results: Dict[str, Any] = {}
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for bname, bres in ex.map(_backbone_worker, [(b, out_dir) for b in BACKBONE_ORDER]):
            results[bname] = bres

    out_path = os.path.join(out_dir, "suite_a_full_results.json")
    payload = {
        "total_elapsed_s": round(time.perf_counter() - t0, 2),
        "n_boot": N_BOOT,
        "n_sil_lam_boot": N_SIL_LAM_BOOT,
        "min_residual_norm": MIN_RESIDUAL_NORM,
        "backbone_order": BACKBONE_ORDER,
        "primary_cohorts": ["institutional_human", "negotiation", "seantw_human", "mallm_llm"],
        "small_n_cohorts": ["werewolf", "synthetic_samples"],
        "backbones": results,
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    print(f"Saved full-corpus Suite A results in {payload['total_elapsed_s']}s -> {out_path}", flush=True)


if __name__ == "__main__":
    main()
