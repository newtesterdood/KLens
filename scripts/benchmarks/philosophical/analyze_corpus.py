from __future__ import annotations

import argparse
import collections
import json
import math
import os
import pickle
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.stats import spearmanr

from klens.calibration import (
    DESCRIPTOR_REGISTRY,
    TIER1_SHARED_STANCE_KEYS,
    evaluate_descriptor_pair,
)
from klens.geometry import analyze_geometric_relationships
from klens.models import TranscriptTurn
from klens.spectral import (
    apply_silent_speaker_carry_forward,
    compute_effective_channels_k_star,
    compute_koopman_metrics,
)
from klens.state import InteractionState
from scripts.benchmarks.common import DEFAULT_PHILOSOPHICAL_DIR, resolve_output_dir
from scripts.benchmarks.stage4_suite_a import _analyze_cohort_full, _loto_center_traces
from scripts.benchmarks.wider_hawkes_benchmark import (
    MIN_RESIDUAL_NORM,
    _extract_trace_echoes,
    _fit_decay_models,
    _ols_standardized,
)

TARGET_STANCE_RATIO = 0.266
STANCE_FLOOR = 0.05
MAX_SCALE = 2.5
DESC_KEYS = tuple(spec.key for spec in DESCRIPTOR_REGISTRY)
BACKBONES = ("minilm", "bge_base")
MODES = ("dense", "hybrid_auto", "hybrid_propA", "hybrid_propB")

_W_TRACES: List[Dict[str, Any]] = []
_W_Z: Dict[str, np.ndarray] = {}
_W_STANCE: Dict[str, Dict[str, np.ndarray]] = {}


def _init_geom_worker(traces, trace_z, stance_mats):
    global _W_TRACES, _W_Z, _W_STANCE
    _W_TRACES = traces
    _W_Z = trace_z
    _W_STANCE = stance_mats


def _compact_geometry(res: Dict[str, Any], abs_l2: float, k_star: float) -> Dict[str, Any]:
    profs = [
        {"speaker": str(p.get("speaker")), **{k: float(p.get(k, 0.0)) for k in DESC_KEYS}}
        for p in res.get("speaker_profiles", [])
    ]
    bridge_app = bool(res.get("bridge_applicable", False))
    leak = (not bridge_app) and any(abs(p["bridge_score"]) > 1e-12 for p in profs)
    poly = res.get("polytope_topology", {})
    return {
        "speaker_profiles": profs,
        "descriptor_applicability": res.get("descriptor_applicability", {}),
        "bridge_applicable": bridge_app,
        "bridge_na_reason": res.get("bridge_na_reason"),
        "bridge_leak": leak,
        "faction_count": int(poly.get("faction_count", 0)),
        "multi_member_faction_count": int(poly.get("multi_member_faction_count", 0)),
        "centroid_path_length": float(res.get("centroid_path_length", 0.0)),
        "max_frame_rotation_deg": float(res.get("max_frame_rotation_deg", 0.0)),
        "abs_l2": float(abs_l2),
        "k_star": float(k_star),
    }


def _worker_geom_batch(indices: List[int]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for idx in indices:
        tr = _W_TRACES[idx]
        tid, sp, spks, rds = tr["trace_id"], tr["spoken_mask"], tr["speakers"], tr["rounds"]
        recs = [TranscriptTurn(round_id=int(t.get("round", 1)), speaker=str(t.get("speaker", "Unknown")), text=str(t.get("text", ""))) for t in tr["turns"]]
        Z_d = _W_Z[tid].astype(np.float64)
        vecs = Z_d[sp]
        d_rms = float(np.sqrt(np.mean(np.sum((vecs - vecs.mean(axis=0, keepdims=True)) ** 2, axis=1)))) if len(vecs) >= 2 else 0.0

        tr_modes: Dict[str, Any] = {}
        st_d = InteractionState.from_raw(Z_d, spoken_mask=sp, rounds=rds, speakers=spks)
        res_d = analyze_geometric_relationships(state=st_d, records=recs, seed=42, n_null_shuffles=0)
        Z_cf_d, app_d = apply_silent_speaker_carry_forward(Z_d, spoken_mask=sp)
        l2_d, _, _, _ = compute_koopman_metrics(Z_cf_d, active_mask=app_d, seed=42)
        ks_d = compute_effective_channels_k_star(Z_d[sp]) if len(vecs) >= 2 else 1.0
        tr_modes["dense"] = _compact_geometry(res_d, l2_d, ks_d)

        for mname in ("hybrid_auto", "hybrid_propA", "hybrid_propB"):
            raw_st = _W_STANCE[tid][mname].astype(np.float64)
            st_std = float(np.std(raw_st[sp])) if len(vecs) >= 2 else 0.0
            sc = min(MAX_SCALE, (TARGET_STANCE_RATIO * d_rms) / max(st_std, STANCE_FLOOR)) if (d_rms > 1e-9 and st_std > 1e-6) else 0.0
            Z_m = np.concatenate([Z_d, np.where(sp, raw_st * sc, 0.0)[:, :, None]], axis=2)
            st_m = InteractionState.from_raw(Z_m, spoken_mask=sp, rounds=rds, speakers=spks)
            res_m = analyze_geometric_relationships(state=st_m, records=recs, seed=42, n_null_shuffles=0)
            Z_cf_m, app_m = apply_silent_speaker_carry_forward(Z_m, spoken_mask=sp)
            l2_m, _, _, _ = compute_koopman_metrics(Z_cf_m, active_mask=app_m, seed=42)
            ks_m = compute_effective_channels_k_star(Z_m[sp]) if len(vecs) >= 2 else 1.0
            comp = _compact_geometry(res_m, l2_m, ks_m)
            comp["achieved_ratio"] = round((sc * st_std / d_rms) if d_rms > 1e-9 else 0.0, 4)
            tr_modes[mname] = comp
        out[tid] = tr_modes
    return out


def align_audit_pair(audit_a: Dict[str, Any], audit_b: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any], List[str]]:
    map_a = {p["speaker"]: p for p in audit_a["speaker_profiles"]}
    map_b = {p["speaker"]: p for p in audit_b["speaker_profiles"]}
    shared = sorted(set(map_a.keys()) & set(map_b.keys()))
    return (
        {**audit_a, "speaker_profiles": [map_a[s] for s in shared]},
        {**audit_b, "speaker_profiles": [map_b[s] for s in shared]},
        shared,
    )


def summarize_eval(ev: Dict[str, Any], include_per_desc: bool = True) -> Dict[str, Any]:
    M = ev["n_traces"]
    for k, d in ev["descriptors"].items():
        if d["computed_active"] + d["not_applicable"] + d["sparse_zero"] != M:
            raise AssertionError(f"3-way applicability conservation failed on {k}: {d}")
    out = {
        "n_traces": M,
        "pass_13": ev["pass_count_13"],
        "mean_rho_13": ev["mean_rho_13"],
        "t1_pass_7": ev["tier1_pass_7"],
        "t1_rho_7": ev["tier1_mean_rho_7"],
        "t1_dense_pass_4": ev["tier1_dense_pass_4"],
        "t1_dense_rho_4": ev["tier1_dense_mean_rho_4"],
    }
    if include_per_desc:
        out["descriptors"] = {
            k: {
                "verdict": d["verdict"],
                "mean_rho": d["mean_rho"],
                "computed": d["computed_active"],
                "na": d["not_applicable"],
                "sparse": d["sparse_zero"],
                "rho_ge_05_frac": d["rho_ge_05_frac_computed"],
                "top_agree_frac": d["top_agree_frac_computed"],
                "sign_agree_frac": d["sign_agree_frac_computed"],
            }
            for k, d in ev["descriptors"].items()
        }
    return out


def eval_paired_list(
    pairs: List[Tuple[str, str]],
    audits_a: Dict[str, Dict[str, Any]],
    audits_b: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    ge3_a, ge3_b, ge3_ids = {}, {}, []
    eq2_a, eq2_b, eq2_ids = {}, {}, []
    scalar_pairs = []
    for idx, (tid1, tid2) in enumerate(pairs):
        a1, a2, shared = align_audit_pair(audits_a[tid1], audits_b[tid2])
        pid = f"pair_{idx:03d}::{tid1}__VS__{tid2}"
        scalar_pairs.append((a1, a2, len(shared), tid1, tid2))
        if len(shared) >= 3:
            ge3_a[pid], ge3_b[pid] = a1, a2
            ge3_ids.append(pid)
        elif len(shared) == 2:
            eq2_a[pid], eq2_b[pid] = a1, a2
            eq2_ids.append(pid)

    res: Dict[str, Any] = {"n_total_pairs": len(pairs), "n_ge3_pairs": len(ge3_ids), "n_eq2_dyads": len(eq2_ids)}
    if ge3_ids:
        res["N_ge_3"] = summarize_eval(evaluate_descriptor_pair(ge3_a, ge3_b, ge3_ids))
    if eq2_ids:
        ev2 = evaluate_descriptor_pair(eq2_a, eq2_b, eq2_ids)
        dyad_desc = {
            k: {
                "computed": d["computed_active"],
                "na": d["not_applicable"],
                "sparse": d["sparse_zero"],
                "winner_agree_frac": d["top_agree_frac_computed"],
                "rank_agree_frac": d["rho_ge_05_frac_computed"],
                "sign_agree_frac": d["sign_agree_frac_computed"],
            }
            for k, d in ev2["descriptors"].items()
        }
        t1_w = [dyad_desc[k]["winner_agree_frac"] for k in TIER1_SHARED_STANCE_KEYS if dyad_desc[k]["winner_agree_frac"] is not None]
        res["N_eq_2_dyads"] = {"n_dyads": len(eq2_ids), "tier1_mean_winner_agree": round(float(np.mean(t1_w)), 4) if t1_w else None, "descriptors": dyad_desc}

    if len(scalar_pairs) >= 4:
        sc_out = {}
        for fld in ("centroid_path_length", "max_frame_rotation_deg", "abs_l2", "k_star"):
            v1 = np.array([p[0][fld] for p in scalar_pairs], dtype=float)
            v2 = np.array([p[1][fld] for p in scalar_pairs], dtype=float)
            if np.std(v1) > 1e-12 and np.std(v2) > 1e-12:
                sc_out[fld] = {"spearman": round(float(spearmanr(v1, v2).statistic), 4), "pearson": round(float(np.corrcoef(v1, v2)[0, 1]), 4)}
        res["trace_scalar_agreement"] = sc_out
    return res


def _run_matched_bin_ablation(
    pairs: List[Tuple[str, str]],
    by_id: Dict[str, Dict[str, Any]],
    dense_Z: Dict[str, Dict[str, np.ndarray]],
    K: int,
) -> Dict[str, Any]:
    def _rebin(tr: Dict[str, Any], Z: np.ndarray) -> Tuple[Dict[str, Any], np.ndarray, np.ndarray]:
        T, N, d = Z.shape
        sp = tr["spoken_mask"]
        Z_new = np.zeros((K, N, d), dtype=np.float64)
        sp_new = np.zeros((K, N), dtype=bool)
        cnt = np.zeros((K, N), dtype=int)
        for t in range(T):
            b = min(K - 1, int(t * K / T))
            for i in range(N):
                if sp[t, i]:
                    Z_new[b, i] += Z[t, i]
                    cnt[b, i] += 1
                    sp_new[b, i] = True
        for b in range(K):
            for i in range(N):
                if cnt[b, i] > 0:
                    v = Z_new[b, i] / cnt[b, i]
                    n = float(np.linalg.norm(v))
                    Z_new[b, i] = v / n if n > 1e-12 else 0.0
        recs = [TranscriptTurn(min(K, int((u["round"] - 1) * K / T) + 1), u["speaker"], u["text"]) for u in tr["turns"]]
        st = InteractionState.from_raw(Z_new, spoken_mask=sp_new, rounds=list(range(1, K + 1)), speakers=tr["speakers"])
        return analyze_geometric_relationships(state=st, records=recs, seed=42, n_null_shuffles=0), Z_new, sp_new

    aa_m, ab_m, aa_b, ab_b, pids = {}, {}, {}, {}, []
    cell_cos = {"minilm": [], "bge_base": []}
    spk_cos = {"minilm": [], "bge_base": []}
    for idx, (id1, id2) in enumerate(pairs):
        t1, t2 = by_id[id1], by_id[id2]
        shared = sorted(set(t1["speakers"]) & set(t2["speakers"]))
        if len(shared) < 3:
            continue
        r1m, Z1m, sp1m = _rebin(t1, dense_Z["minilm"][id1])
        r2m, Z2m, sp2m = _rebin(t2, dense_Z["minilm"][id2])
        r1b, Z1b, sp1b = _rebin(t1, dense_Z["bge_base"][id1])
        r2b, Z2b, sp2b = _rebin(t2, dense_Z["bge_base"][id2])
        pid = f"rebin_{idx:03d}"
        pids.append(pid)
        aa_m[pid], ab_m[pid], _ = align_audit_pair(r1m, r2m)
        aa_b[pid], ab_b[pid], _ = align_audit_pair(r1b, r2b)
        for s in shared:
            i1, i2 = t1["speakers"].index(s), t2["speakers"].index(s)
            for bb_k, Z1, sp1, Z2, sp2 in [("minilm", Z1m, sp1m, Z2m, sp2m), ("bge_base", Z1b, sp1b, Z2b, sp2b)]:
                for b in range(K):
                    if sp1[b, i1] and sp2[b, i2]:
                        cell_cos[bb_k].append(float(np.dot(Z1[b, i1], Z2[b, i2])))
                v1, v2 = Z1[sp1[:, i1], i1].mean(axis=0), Z2[sp2[:, i2], i2].mean(axis=0)
                spk_cos[bb_k].append(float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-12)))
    if not pids:
        return {}
    return {
        "K_bins": K,
        "n_pairs": len(pids),
        "aligned_cell_cos": {k: round(float(np.mean(v)), 4) for k, v in cell_cos.items()},
        "speaker_mean_cos": {k: round(float(np.mean(v)), 4) for k, v in spk_cos.items()},
        "minilm_T1_vs_T2": summarize_eval(evaluate_descriptor_pair(aa_m, ab_m, pids)),
        "bge_T1_vs_T2": summarize_eval(evaluate_descriptor_pair(aa_b, ab_b, pids)),
        "xbb_T1_only": summarize_eval(evaluate_descriptor_pair(aa_m, aa_b, pids)),
    }


def _analyze_single_trace_cohort(
    cohort_name: str,
    trace_tuple: Tuple[np.ndarray, np.ndarray, str, str],
    donor_pool: List[Tuple[np.ndarray, np.ndarray, str, str]],
    ref_meta: Dict[str, Any],
) -> Dict[str, Any]:
    Z, sp, tid, _ = trace_tuple
    Z64 = Z.astype(np.float64)
    fwd = _extract_trace_echoes(Z64, sp, reverse=False)
    rev = _extract_trace_echoes(Z64, sp, reverse=True)

    rng = np.random.RandomState(42)
    other = [x for x in donor_pool if x[2] != tid]
    chosen_donors = [other[i] for i in rng.choice(len(other), size=min(20, len(other)), replace=False)]
    cross_by_lag: Dict[int, List[float]] = {k: [] for k in (1, 2, 3, 4, 5)}
    T_a = Z64.shape[0]
    for dZ, dsp, _, _ in chosen_donors:
        bank = _extract_trace_echoes(dZ.astype(np.float64), dsp, reverse=False)["innov_bank"]
        if not bank:
            continue
        for ci in rng.choice(len(bank), size=min(6, len(bank)), replace=False):
            t_d, r_vec = bank[int(ci)]
            if t_d >= T_a:
                continue
            for lag in (1, 2, 3, 4, 5):
                t2 = t_d + lag
                if t2 < T_a:
                    peers = np.where(sp[t2])[0]
                    if len(peers) > 0:
                        cross_by_lag[lag].append(float(np.mean(Z64[t2, peers] @ r_vec)))

    mag_fwd, mag_rev, fwd_rev, cross_st, fwd_cross, fwd_means = {}, {}, {}, {}, {}, {}
    for lag in (1, 2, 3, 4, 5):
        fl, rl, cl = fwd["mag_by_lag"][lag], rev["mag_by_lag"][lag], cross_by_lag[lag]
        fm = round(float(np.mean(fl)), 4) if fl else None
        rm = round(float(np.mean(rl)), 4) if rl else None
        cm = round(float(np.mean(cl)), 4) if cl else None
        mag_fwd[str(lag)] = {"n_utt": len(fl), "n_traces": 1 if fl else 0, "mean": fm, "ci95": None}
        mag_rev[str(lag)] = {"n_utt": len(rl), "n_traces": 1 if rl else 0, "mean": rm, "ci95": None}
        cross_st[str(lag)] = {"n_utt": len(cl), "n_traces": 1 if cl else 0, "mean": cm, "ci95": None}
        fwd_rev[str(lag)] = {"diff": round(fm - rm, 4) if (fm is not None and rm is not None) else None, "ci95": None, "p_two_sided": None}
        fwd_cross[str(lag)] = {"diff": round(fm - cm, 4) if (fm is not None and cm is not None) else None, "ci95": None, "p_two_sided": None}
        if len(fl) >= 10 and fm is not None:
            fwd_means[lag] = fm

    pt_beta = _ols_standardized(fwd["basin_rows"])
    basin_reg: Dict[str, Any] = {"n_rows": len(fwd["basin_rows"]), "n_traces_contributing": 1 if fwd["basin_rows"] else 0}
    if pt_beta is not None:
        for j, bname in enumerate(["basin_pull", "lag1_echo", "peer_stickiness", "origin_round"]):
            basin_reg[bname] = {"std_beta": round(float(pt_beta[j]), 4), "ci95": None, "p_boot": None}

    return {
        "cohort": cohort_name,
        "n_traces": 1,
        "centering": ref_meta,
        "mag_fwd_by_lag": mag_fwd,
        "mag_rev_placebo_by_lag": mag_rev,
        "fwd_minus_rev_by_lag": fwd_rev,
        "cross_trace_placebo_by_lag": cross_st,
        "fwd_minus_cross_placebo_by_lag": fwd_cross,
        "all_turn_fits": _fit_decay_models(fwd_means) if len(fwd_means) >= 2 else {},
        "controlled_basin_regression": basin_reg,
    }


def extract_long_lags(
    traces_loto: List[Tuple[np.ndarray, np.ndarray, str, str]],
    max_lag: int = 8,
    n_boot: int = 400,
    seed: int = 42,
) -> Dict[str, Any]:
    lags = tuple(range(1, max_lag + 1))

    def _one_trace(Z: np.ndarray, sp: np.ndarray, reverse: bool):
        if reverse:
            Z, sp = Z[::-1].copy(), sp[::-1].copy()
        T, N, _ = Z.shape
        prior_bases: List[Optional[np.ndarray]] = [None]
        prior_vecs: List[np.ndarray] = []
        for t in range(T):
            if t > 0:
                if prior_vecs:
                    _, s, Vt = np.linalg.svd(np.vstack(prior_vecs), full_matrices=False)
                    keep = s > max(1e-8, 1e-5 * float(s[0]))
                    prior_bases.append(Vt[keep].T if np.any(keep) else None)
                else:
                    prior_bases.append(None)
            for i in range(N):
                if sp[t, i] and float(np.linalg.norm(Z[t, i])) > 1e-12:
                    prior_vecs.append(Z[t, i])
        mag = {k: [] for k in lags}
        by_t: Dict[int, Dict[int, List[float]]] = {}
        bank: List[Tuple[int, np.ndarray]] = []
        for t in range(1, T):
            Q = prior_bases[t]
            if Q is None:
                continue
            for i in range(N):
                if not sp[t, i] or float(np.linalg.norm(Z[t, i])) <= 1e-12:
                    continue
                r = Z[t, i] - Q @ (Q.T @ Z[t, i])
                if float(np.linalg.norm(r)) < MIN_RESIDUAL_NORM:
                    continue
                bank.append((t, r))
                for lag in lags:
                    t2 = t + lag
                    if t2 >= T:
                        continue
                    peers = [j for j in range(N) if j != i and sp[t2, j]]
                    if peers:
                        val = float(np.mean([float(np.dot(r, Z[t2, j])) for j in peers]))
                        mag[lag].append(val)
                        by_t.setdefault(t, {}).setdefault(lag, []).append(val)
        return mag, by_t, bank

    M = len(traces_loto)
    fwd_all, rev_all, banks = [], [], []
    by_t_agg: Dict[int, Dict[int, List[float]]] = collections.defaultdict(lambda: collections.defaultdict(list))
    for Z, sp, _, _ in traces_loto:
        fm, fbt, fb = _one_trace(Z, sp, False)
        rm, _, _ = _one_trace(Z, sp, True)
        fwd_all.append(fm)
        rev_all.append(rm)
        banks.append(fb)
        for t_o, lmap in fbt.items():
            for lag, vs in lmap.items():
                by_t_agg[t_o][lag].extend(vs)

    rng = np.random.RandomState(seed)
    cross_all = [{k: [] for k in lags} for _ in range(M)]
    for idx, (Z_a, sp_a, _, _) in enumerate(traces_loto):
        donors = [j for j in range(M) if j != idx and banks[j]]
        if not donors:
            continue
        dbank = banks[donors[int(rng.randint(0, len(donors)))]]
        for ci in rng.choice(len(dbank), size=min(16, len(dbank)), replace=False):
            t_d, r_vec = dbank[int(ci)]
            if t_d >= Z_a.shape[0]:
                continue
            for lag in lags:
                t2 = t_d + lag
                if t2 < Z_a.shape[0]:
                    peers = np.where(sp_a[t2])[0]
                    if len(peers) > 0:
                        cross_all[idx][lag].append(float(np.mean(Z_a[t2, peers] @ r_vec)))

    boot_idx = rng.randint(0, M, size=(n_boot, M)) if M > 1 else None

    def _stats(lists_a, lists_b=None):
        sa = np.array([sum(x) for x in lists_a], dtype=float)
        ca = np.array([len(x) for x in lists_a], dtype=float)
        if lists_b is None:
            if ca.sum() == 0:
                return {"n_utt": 0, "mean": None, "ci95": None}
            pt = float(sa.sum() / ca.sum())
            if boot_idx is None:
                return {"n_utt": int(ca.sum()), "mean": round(pt, 4), "ci95": None}
            bc = ca[boot_idx].sum(axis=1)
            ok = bc > 0
            bm = sa[boot_idx][ok].sum(axis=1) / bc[ok]
            return {"n_utt": int(ca.sum()), "mean": round(pt, 4), "ci95": [round(float(np.quantile(bm, 0.025)), 4), round(float(np.quantile(bm, 0.975)), 4)]}
        sb = np.array([sum(x) for x in lists_b], dtype=float)
        cb = np.array([len(x) for x in lists_b], dtype=float)
        if ca.sum() == 0 or cb.sum() == 0:
            return {"diff": None, "ci95": None, "p_boot": None}
        pt = float(sa.sum() / ca.sum() - sb.sum() / cb.sum())
        if boot_idx is None:
            return {"diff": round(pt, 4), "ci95": None, "p_boot": None}
        bca, bcb = ca[boot_idx].sum(axis=1), cb[boot_idx].sum(axis=1)
        ok = (bca > 0) & (bcb > 0)
        bd = (sa[boot_idx][ok].sum(axis=1) / bca[ok]) - (sb[boot_idx][ok].sum(axis=1) / bcb[ok])
        p2 = float(2.0 * min(np.mean(bd <= 0.0), np.mean(bd >= 0.0)))
        return {"diff": round(pt, 4), "ci95": [round(float(np.quantile(bd, 0.025)), 4), round(float(np.quantile(bd, 0.975)), 4)], "p_boot": round(min(1.0, p2), 4)}

    by_lag, fwd_means_for_fit = {}, {}
    for lag in lags:
        fl, rl, cl = [x[lag] for x in fwd_all], [x[lag] for x in rev_all], [x[lag] for x in cross_all]
        fs = _stats(fl)
        by_lag[str(lag)] = {"fwd": fs, "rev": _stats(rl), "cross": _stats(cl), "fwd_minus_rev": _stats(fl, rl), "fwd_minus_cross": _stats(fl, cl)}
        if fs["n_utt"] >= 15 and fs["mean"] is not None:
            fwd_means_for_fit[lag] = fs["mean"]

    origin_strat = {}
    for t_o in (1, 2, 3, 4, 8, 12, 16):
        row = {f"lag{lag}": {"mean": round(float(np.mean(vs)), 4), "n": len(vs)} for lag in (1, 2, 3, 4, 6, 8) if len(vs := by_t_agg.get(t_o, {}).get(lag, [])) >= 10}
        if row:
            origin_strat[f"t={t_o}"] = row

    return {
        "n_traces": M,
        "by_lag": by_lag,
        "decay_fits_1_8": _fit_decay_models(fwd_means_for_fit) if len(fwd_means_for_fit) >= 3 else {},
        "origin_round_stratified": origin_strat,
    }


def compute_talmud_cross_gen_echo(talmud_traces: List[Dict[str, Any]], loto_map: Dict[str, np.ndarray]) -> Dict[str, Any]:
    fwd_ta, rev_ta, fwd_aa, rev_aa = [], [], [], []
    for tr in talmud_traces:
        Z, sp = loto_map[tr["trace_id"]], tr["spoken_mask"]
        eras = [tr.get("sage_eras", {}).get(s, "Amora_or_Other") for s in tr["speakers"]]
        for reverse, out_ta, out_aa in [(False, fwd_ta, fwd_aa), (True, rev_ta, rev_aa)]:
            Zr, spr = (Z[::-1].copy(), sp[::-1].copy()) if reverse else (Z, sp)
            T, N, _ = Zr.shape
            prior_vecs = []
            for t in range(T):
                Q = None
                if t > 0 and prior_vecs:
                    _, s, Vt = np.linalg.svd(np.vstack(prior_vecs), full_matrices=False)
                    keep = s > max(1e-8, 1e-5 * float(s[0]))
                    if np.any(keep):
                        Q = Vt[keep].T
                if Q is not None:
                    for i in range(N):
                        if not spr[t, i] or eras[i] == "Commentator" or float(np.linalg.norm(Zr[t, i])) <= 1e-12:
                            continue
                        r = Zr[t, i] - Q @ (Q.T @ Zr[t, i])
                        if float(np.linalg.norm(r)) < MIN_RESIDUAL_NORM:
                            continue
                        for lag in (1, 2, 3):
                            if t + lag >= T:
                                continue
                            for j in range(N):
                                if j == i or not spr[t + lag, j] or eras[j] == "Commentator":
                                    continue
                                dot = float(np.dot(r, Zr[t + lag, j]))
                                if eras[i] == "Tanna" and eras[j] == "Amora_or_Other":
                                    out_ta.append(dot)
                                elif eras[i] == "Amora_or_Other" and eras[j] == "Amora_or_Other":
                                    out_aa.append(dot)
                for i in range(N):
                    if spr[t, i] and float(np.linalg.norm(Zr[t, i])) > 1e-12:
                        prior_vecs.append(Zr[t, i])
    return {
        "tanna_to_amora_fwd": {"n": len(fwd_ta), "mean": round(float(np.mean(fwd_ta)), 4) if fwd_ta else None},
        "tanna_to_amora_rev": {"n": len(rev_ta), "mean": round(float(np.mean(rev_ta)), 4) if rev_ta else None},
        "tanna_to_amora_diff": round(float(np.mean(fwd_ta) - np.mean(rev_ta)), 4) if (fwd_ta and rev_ta) else None,
        "amora_to_amora_fwd": {"n": len(fwd_aa), "mean": round(float(np.mean(fwd_aa)), 4) if fwd_aa else None},
        "amora_to_amora_rev": {"n": len(rev_aa), "mean": round(float(np.mean(rev_aa)), 4) if rev_aa else None},
        "amora_to_amora_diff": round(float(np.mean(fwd_aa) - np.mean(rev_aa)), 4) if (fwd_aa and rev_aa) else None,
    }


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Run 7-question KLens measurement suite on philosophical discourse corpus.")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--n-boot", type=int, default=400)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir, default_dir=DEFAULT_PHILOSOPHICAL_DIR)
    cache_dir = os.path.join(out_dir, "cache")
    res_dir = os.path.join(out_dir, "results")
    os.makedirs(res_dir, exist_ok=True)

    t0 = time.perf_counter()
    prepared: List[Dict[str, Any]] = pickle.load(open(os.path.join(cache_dir, "prepared_traces.pkl"), "rb"))
    stance_mats: Dict[str, Dict[str, np.ndarray]] = pickle.load(open(os.path.join(cache_dir, "nli_stances.pkl"), "rb"))["stance_mats"]
    dense_Z: Dict[str, Dict[str, np.ndarray]] = {bb: pickle.load(open(os.path.join(cache_dir, f"dense_{bb}.pkl"), "rb"))["trace_Z"] for bb in BACKBONES}
    by_id = {tr["trace_id"]: tr for tr in prepared}
    primaries = [tr for tr in prepared if tr["variant"] == "primary"]

    geom_cache = os.path.join(cache_dir, "all_geometry_audits.pkl")
    if os.path.exists(geom_cache) and not args.force:
        audits = pickle.load(open(geom_cache, "rb"))
    else:
        audits = {}
        chunks = [list(range(i, min(len(prepared), i + 20))) for i in range(0, len(prepared), 20)]
        for bb in BACKBONES:
            bb_out: Dict[str, Dict[str, Any]] = {}
            with ProcessPoolExecutor(max_workers=args.workers, initializer=_init_geom_worker, initargs=(prepared, dense_Z[bb], stance_mats)) as ex:
                for part in ex.map(_worker_geom_batch, chunks):
                    bb_out.update(part)
            audits[bb] = bb_out
        with open(geom_cache, "wb") as fh:
            pickle.dump(audits, fh, protocol=pickle.HIGHEST_PROTOCOL)

    total_audits = total_leaks = 0
    for bb in BACKBONES:
        for tid, mdict in audits[bb].items():
            for mname in MODES:
                total_audits += 1
                a = mdict[mname]
                if a["bridge_leak"]:
                    total_leaks += 1
                for p in a["speaker_profiles"]:
                    for k in DESC_KEYS:
                        if not math.isfinite(p[k]):
                            raise AssertionError(f"Non-finite {k} in {bb}/{tid}/{mname}")
                for sf in ("centroid_path_length", "max_frame_rotation_deg", "abs_l2", "k_star"):
                    if not math.isfinite(a[sf]):
                        raise AssertionError(f"Non-finite {sf} in {bb}/{tid}/{mname}")
    assert total_leaks == 0, f"Detected {total_leaks} bridge singleton-pole leaks!"

    def get_mode_map(bb: str, mode: str) -> Dict[str, Dict[str, Any]]:
        return {tid: audits[bb][tid][mode] for tid in audits[bb]}

    q1_groups = {
        "ALL_PRIMARY": [tr["trace_id"] for tr in primaries],
        "ALL_PRIMARY_N_GE_3": [tr["trace_id"] for tr in primaries if tr["N"] >= 3],
        "ALL_PRIMARY_N_EQ_2": [tr["trace_id"] for tr in primaries if tr["N"] == 2],
        "LONG_PRIMARY_T_GE_15_N_GE_3": [tr["trace_id"] for tr in primaries if tr["T"] >= 15 and tr["N"] >= 3],
        "plato_all": [tr["trace_id"] for tr in primaries if tr["cohort"] == "plato_dialogues"],
        "plato_N_ge_3": [tr["trace_id"] for tr in primaries if tr["cohort"] == "plato_dialogues" and tr["N"] >= 3],
        "plato_N_eq_2": [tr["trace_id"] for tr in primaries if tr["cohort"] == "plato_dialogues" and tr["N"] == 2],
        "aquinas_summa": [tr["trace_id"] for tr in primaries if tr["cohort"] == "aquinas_summa"],
        "talmud_bavli": [tr["trace_id"] for tr in primaries if tr["cohort"] == "talmud_bavli"],
        "chinese_all": [tr["trace_id"] for tr in primaries if tr["cohort"] == "chinese_classics"],
        "chinese_N_ge_3": [tr["trace_id"] for tr in primaries if tr["cohort"] == "chinese_classics" and tr["N"] >= 3],
        "descartes_all": [tr["trace_id"] for tr in primaries if tr["cohort"] == "descartes_objections"],
        "hume_dialogues": [tr["trace_id"] for tr in primaries if tr["cohort"] == "hume_dialogues"],
        "leibniz_clarke": [tr["trace_id"] for tr in primaries if tr["cohort"] == "leibniz_clarke"],
    }
    detailed_q1 = {"ALL_PRIMARY_N_GE_3", "LONG_PRIMARY_T_GE_15_N_GE_3", "plato_N_ge_3", "talmud_bavli", "aquinas_summa", "chinese_N_ge_3"}
    q1_res: Dict[str, Any] = {}
    for gname, tids in q1_groups.items():
        if not tids:
            continue
        g_entry: Dict[str, Any] = {"n_traces": len(tids), "min_T": min(by_id[t]["T"] for t in tids), "max_T": max(by_id[t]["T"] for t in tids)}
        for bb in BACKBONES:
            g_entry[f"{bb}__D_vs_Hauto"] = summarize_eval(evaluate_descriptor_pair(get_mode_map(bb, "dense"), get_mode_map(bb, "hybrid_auto"), tids), include_per_desc=(gname in detailed_q1))
            g_entry[f"{bb}__pA_vs_pB"] = summarize_eval(evaluate_descriptor_pair(get_mode_map(bb, "hybrid_propA"), get_mode_map(bb, "hybrid_propB"), tids), include_per_desc=(gname in detailed_q1))
        g_entry["xbb__dense"] = summarize_eval(evaluate_descriptor_pair(get_mode_map("minilm", "dense"), get_mode_map("bge_base", "dense"), tids), include_per_desc=(gname in detailed_q1))
        g_entry["xbb__hybrid_propA"] = summarize_eval(evaluate_descriptor_pair(get_mode_map("minilm", "hybrid_propA"), get_mode_map("bge_base", "hybrid_propA"), tids), include_per_desc=(gname in detailed_q1))
        q1_res[gname] = g_entry

    q2_keys = ["anchor_score", "orbiter_score", "radial_velocity", "spiral_score", "shadow_score", "reframer_score", "effective_rank", "procedural_score", "wedge_score", "pendulum_score"]
    q2_res: Dict[str, Any] = {}
    plato_prim = [tr for tr in primaries if tr["cohort"] == "plato_dialogues"]
    for bb in BACKBONES:
        for mode in ("dense", "hybrid_propA"):
            rows = []
            for tr in plato_prim:
                if "Socrates" not in tr["speakers"]:
                    continue
                a = audits[bb][tr["trace_id"]][mode]
                profs = {p["speaker"]: p for p in a["speaker_profiles"]}
                soc, peers = profs["Socrates"], [p for s, p in profs.items() if s != "Socrates"]
                rec: Dict[str, Any] = {"trace_id": tr["trace_id"], "work": tr["work"], "outcome": tr["outcome"], "T": tr["T"], "N": tr["N"], "abs_l2": round(a["abs_l2"], 4), "k_star": round(a["k_star"], 3), "centroid_path_length": round(a["centroid_path_length"], 4), "max_frame_rotation_deg": round(a["max_frame_rotation_deg"], 2)}
                for k in q2_keys:
                    sv, all_v = soc[k], [p[k] for p in a["speaker_profiles"]]
                    pm = float(np.mean([p[k] for p in peers]))
                    pct = (sum(1 for v in all_v if v < sv - 1e-12) + 0.5 * (sum(1 for v in all_v if abs(v - sv) <= 1e-12) - 1)) / max(1, len(all_v) - 1)
                    rec[k] = {"socrates": round(sv, 4), "peer_mean": round(pm, 4), "diff": round(sv - pm, 4), "rank_pct": round(pct, 4)}
                rows.append(rec)

            def _agg_soc(sub_rows):
                if not sub_rows:
                    return {}
                return {
                    "n_dialogues": len(sub_rows),
                    "mean_k_star": round(float(np.mean([r["k_star"] for r in sub_rows])), 3),
                    "mean_abs_l2": round(float(np.mean([r["abs_l2"] for r in sub_rows])), 4),
                    "mean_centroid_path": round(float(np.mean([r["centroid_path_length"] for r in sub_rows])), 4),
                    "descriptors": {
                        k: {
                            "soc_mean": round(float(np.mean([r[k]["socrates"] for r in sub_rows])), 4),
                            "peer_mean": round(float(np.mean([r[k]["peer_mean"] for r in sub_rows])), 4),
                            "mean_diff": round(float(np.mean([r[k]["diff"] for r in sub_rows])), 4),
                            "mean_rank_pct": round(float(np.mean([r[k]["rank_pct"] for r in sub_rows])), 4),
                            "frac_soc_gt_peers": round(float(np.mean([r[k]["diff"] > 1e-9 for r in sub_rows])), 4),
                        }
                        for k in q2_keys
                    },
                }

            q2_res[f"{bb}__{mode}"] = {
                "all_socrates_dialogues": _agg_soc(rows),
                "multi_speaker_N_ge_3": _agg_soc([r for r in rows if r["N"] >= 3]),
                "dyads_N_eq_2": _agg_soc([r for r in rows if r["N"] == 2]),
                "by_outcome": {oc: _agg_soc([r for r in rows if r["outcome"] == oc]) for oc in sorted({r["outcome"] for r in rows})},
                "per_dialogue": rows if (bb == "minilm" and mode == "dense") else [],
            }

    plato_pairs = [(tr["trace_id"], tr["paired_trace_id"]) for tr in primaries if tr["cohort"] == "plato_dialogues" and tr.get("paired_trace_id")]
    analects_pairs = [(tr["trace_id"], tr["paired_trace_id"]) for tr in primaries if tr.get("subcorpus") == "analects" and tr.get("paired_trace_id")]
    em_pairs = [(tr["trace_id"], tr["paired_trace_id"]) for tr in prepared if tr["cohort"] in ("hume_dialogues", "leibniz_clarke", "descartes_objections") and tr["variant"] in ("primary", "pair_ref_only") and tr.get("paired_trace_id")]
    talmud_bold_pairs = [(tr["trace_id"], tr["paired_trace_id"]) for tr in primaries if tr["cohort"] == "talmud_bavli" and tr.get("paired_trace_id")]

    q4_res: Dict[str, Any] = {}
    for fname, plist in [
        ("plato_perseus_vs_jowett", plato_pairs),
        ("analects_legge_vs_lyall", analects_pairs),
        ("early_modern_modernization", em_pairs),
        ("ALL_TRANSLATION_AND_MOD_POOLED", plato_pairs + analects_pairs + em_pairs),
        ("talmud_full_vs_bold_core_steinsaltz_ablation", talmud_bold_pairs),
    ]:
        t1_self, t2_self = [(a, a) for a, _ in plist], [(b, b) for _, b in plist]
        q4_res[fname] = {
            mode: {
                "same_bb_minilm__T1_vs_T2": eval_paired_list(plist, get_mode_map("minilm", mode), get_mode_map("minilm", mode)),
                "same_bb_bge__T1_vs_T2": eval_paired_list(plist, get_mode_map("bge_base", mode), get_mode_map("bge_base", mode)),
                "same_T1__minilm_vs_bge": eval_paired_list(t1_self, get_mode_map("minilm", mode), get_mode_map("bge_base", mode)),
                "same_T2__minilm_vs_bge": eval_paired_list(t2_self, get_mode_map("minilm", mode), get_mode_map("bge_base", mode)),
                "both_varied__minilm_T1_vs_bge_T2": eval_paired_list(plist, get_mode_map("minilm", mode), get_mode_map("bge_base", mode)),
            }
            for mode in ("dense", "hybrid_propA")
        }
    q4_res["matched_bin_root_cause_ablation"] = {
        "plato_N_ge_3_K20": _run_matched_bin_ablation(plato_pairs, by_id, dense_Z, K=20),
        "analects_N_ge_3_K10": _run_matched_bin_ablation(analects_pairs, by_id, dense_Z, K=10),
    }

    q6_res: Dict[str, Any] = {"total_audits_checked": total_audits, "total_singleton_pole_leaks": total_leaks, "by_cohort": {}}
    for cname, clist in [
        ("ALL_PRIMARY", primaries),
        ("ALL_PRIMARY_N_GE_4", [t for t in primaries if t["N"] >= 4]),
        ("plato_N_ge_4", [t for t in primaries if t["cohort"] == "plato_dialogues" and t["N"] >= 4]),
        ("aquinas_summa_N_ge_4", [t for t in primaries if t["cohort"] == "aquinas_summa" and t["N"] >= 4]),
        ("talmud_bavli_N_ge_4", [t for t in primaries if t["cohort"] == "talmud_bavli" and t["N"] >= 4]),
        ("chinese_classics_N_ge_4", [t for t in primaries if t["cohort"] == "chinese_classics" and t["N"] >= 4]),
        ("descartes_N_eq_7", [t for t in primaries if t["cohort"] == "descartes_objections" and t["N"] >= 4]),
    ]:
        c_out: Dict[str, Any] = {"n_traces": len(clist)}
        for bb in BACKBONES:
            for mode in MODES:
                app_cnt = sum(1 for t in clist if audits[bb][t["trace_id"]][mode]["bridge_applicable"])
                reasons = collections.Counter(audits[bb][t["trace_id"]][mode]["bridge_na_reason"] for t in clist if not audits[bb][t["trace_id"]][mode]["bridge_applicable"])
                c_out[f"{bb}__{mode}"] = {
                    "applicable_count": app_cnt,
                    "applicable_pct": round(100.0 * app_cnt / max(1, len(clist)), 2),
                    "mean_multi_member_factions": round(float(np.mean([audits[bb][t["trace_id"]][mode]["multi_member_faction_count"] for t in clist])), 3) if clist else 0.0,
                    "top_na_reasons": dict(reasons.most_common(3)),
                }
        q6_res["by_cohort"][cname] = c_out

    q5_res: Dict[str, Any] = {}
    for gname, glist in [
        ("regime::authored_dialogue", [t for t in primaries if t["authorship"] == "authored_dialogue"]),
        ("regime::correspondence", [t for t in primaries if t["authorship"] == "correspondence"]),
        ("regime::compiled_dialectic", [t for t in primaries if t["authorship"] == "compiled_dialectic"]),
        ("cohort::plato_dialogues", [t for t in primaries if t["cohort"] == "plato_dialogues"]),
        ("cohort::hume_dialogues", [t for t in primaries if t["cohort"] == "hume_dialogues"]),
        ("cohort::descartes_objections", [t for t in primaries if t["cohort"] == "descartes_objections"]),
        ("cohort::leibniz_clarke", [t for t in primaries if t["cohort"] == "leibniz_clarke"]),
        ("cohort::aquinas_summa", [t for t in primaries if t["cohort"] == "aquinas_summa"]),
        ("cohort::talmud_bavli", [t for t in primaries if t["cohort"] == "talmud_bavli"]),
        ("cohort::chinese_classics", [t for t in primaries if t["cohort"] == "chinese_classics"]),
    ]:
        if not glist:
            continue
        g_out: Dict[str, Any] = {"n_traces": len(glist), "median_T": int(np.median([t["T"] for t in glist])), "mean_T": round(float(np.mean([t["T"] for t in glist])), 1), "median_N": int(np.median([t["N"] for t in glist]))}
        for bb in BACKBONES:
            as_d = [audits[bb][t["trace_id"]]["dense"] for t in glist]
            g_out[bb] = {
                "mean_k_star": round(float(np.mean([a["k_star"] for a in as_d])), 3),
                "mean_abs_l2": round(float(np.mean([a["abs_l2"] for a in as_d])), 4),
                "mean_centroid_path": round(float(np.mean([a["centroid_path_length"] for a in as_d])), 4),
                "mean_max_rot_deg": round(float(np.mean([a["max_frame_rotation_deg"] for a in as_d])), 2),
                "mean_factions": round(float(np.mean([a["faction_count"] for a in as_d])), 2),
                "mean_effective_rank": round(float(np.mean([np.mean([p["effective_rank"] for p in a["speaker_profiles"]]) for a in as_d])), 3),
                "mean_anchor": round(float(np.mean([np.mean([p["anchor_score"] for p in a["speaker_profiles"]]) for a in as_d])), 4),
                "mean_orbiter": round(float(np.mean([np.mean([p["orbiter_score"] for p in a["speaker_profiles"]]) for a in as_d])), 4),
                "mean_shadow": round(float(np.mean([np.mean([p["shadow_score"] for p in a["speaker_profiles"]]) for a in as_d])), 4),
                "mean_procedural": round(float(np.mean([np.mean([p["procedural_score"] for p in a["speaker_profiles"]]) for a in as_d])), 4),
                "mean_reframer": round(float(np.mean([np.mean([p["reframer_score"] for p in a["speaker_profiles"]]) for a in as_d])), 4),
            }
        q5_res[gname] = g_out

    q7_res: Dict[str, Any] = {}
    q3_res: Dict[str, Any] = {}
    for bb in BACKBONES:
        all_prim_tuples = [(dense_Z[bb][tr["trace_id"]], tr["spoken_mask"], tr["trace_id"], tr["cohort"]) for tr in primaries]
        tot_sum = sum(Z[sp].astype(np.float64).sum(axis=0) for Z, sp, _, _ in all_prim_tuples)
        tot_cnt = sum(int(sp.sum()) for _, sp, _, _ in all_prim_tuples)
        all_loto_list, full_ref_meta = _loto_center_traces(all_prim_tuples, external_tot_sum=tot_sum, external_tot_cnt=tot_cnt)
        loto_by_tid = {tid: Z_c for Z_c, _, tid, _ in all_loto_list}

        bb_q7: Dict[str, Any] = {"full_corpus_loto_cohorts": {}, "cohort_loto_cohorts": {}, "extended_lags_1_8": {}}
        for bname, blist in [
            ("ALL_PRIMARY", primaries),
            ("LONG_T_GE_15", [t for t in primaries if t["T"] >= 15]),
            ("regime::authored_dialogue", [t for t in primaries if t["authorship"] == "authored_dialogue"]),
            ("regime::correspondence", [t for t in primaries if t["authorship"] == "correspondence"]),
            ("regime::compiled_dialectic", [t for t in primaries if t["authorship"] == "compiled_dialectic"]),
            ("plato_dialogues", [t for t in primaries if t["cohort"] == "plato_dialogues"]),
            ("aquinas_summa", [t for t in primaries if t["cohort"] == "aquinas_summa"]),
            ("talmud_bavli", [t for t in primaries if t["cohort"] == "talmud_bavli"]),
            ("chinese_classics", [t for t in primaries if t["cohort"] == "chinese_classics"]),
            ("descartes_objections", [t for t in primaries if t["cohort"] == "descartes_objections"]),
            ("hume_dialogues", [t for t in primaries if t["cohort"] == "hume_dialogues"]),
            ("leibniz_clarke", [t for t in primaries if t["cohort"] == "leibniz_clarke"]),
        ]:
            sub_loto = [(loto_by_tid[t["trace_id"]], t["spoken_mask"], t["trace_id"], t["cohort"]) for t in blist]
            bb_q7["full_corpus_loto_cohorts"][bname] = (
                _analyze_cohort_full(bname, sub_loto, full_ref_meta, n_boot=args.n_boot)
                if len(sub_loto) >= 2
                else _analyze_single_trace_cohort(bname, sub_loto[0], all_loto_list, full_ref_meta)
            )
            if len(blist) >= 5 and bname in ("plato_dialogues", "aquinas_summa", "talmud_bavli", "chinese_classics", "descartes_objections"):
                c_loto, c_meta = _loto_center_traces([(dense_Z[bb][t["trace_id"]], t["spoken_mask"], t["trace_id"], t["cohort"]) for t in blist])
                bb_q7["cohort_loto_cohorts"][bname] = _analyze_cohort_full(f"{bname}::cohort_loto", c_loto, c_meta, n_boot=args.n_boot)
            long_sub = [x for x in sub_loto if x[0].shape[0] >= 12]
            if long_sub and bname in ("LONG_T_GE_15", "plato_dialogues", "talmud_bavli", "chinese_classics", "descartes_objections", "hume_dialogues", "leibniz_clarke", "regime::authored_dialogue", "regime::correspondence", "regime::compiled_dialectic"):
                bb_q7["extended_lags_1_8"][bname] = extract_long_lags(long_sub, max_lag=8, n_boot=args.n_boot)
        q7_res[bb] = bb_q7

        talmud_prim = [t for t in primaries if t["cohort"] == "talmud_bavli"]
        talmud_bold = [t for t in prepared if t["cohort"] == "talmud_bavli" and t["variant"] == "alt_bold_core"]
        sage_only_tuples = []
        for t in talmud_prim:
            keep_cols = [i for i, s in enumerate(t["speakers"]) if t["speaker_types"].get(s) == "historical_sage"]
            if len(keep_cols) >= 2 and int(t["spoken_mask"][:, keep_cols].sum()) >= 6:
                sage_only_tuples.append((loto_by_tid[t["trace_id"]][:, keep_cols, :], t["spoken_mask"][:, keep_cols], t["trace_id"], "talmud_sages_only"))
        bold_loto, bold_meta = _loto_center_traces([(dense_Z[bb][t["trace_id"]], t["spoken_mask"], t["trace_id"], "talmud_bold_core") for t in talmud_bold], external_tot_sum=tot_sum, external_tot_cnt=tot_cnt)
        q3_res[bb] = {
            "full_davidson_all_voices": bb_q7["full_corpus_loto_cohorts"]["talmud_bavli"],
            "historical_sages_only": _analyze_cohort_full("talmud_sages_only", sage_only_tuples, full_ref_meta, n_boot=args.n_boot),
            "literal_bold_core_only": _analyze_cohort_full("talmud_bold_core", bold_loto, bold_meta, n_boot=args.n_boot),
            "cross_generation_tanna_to_amora": compute_talmud_cross_gen_echo(talmud_prim, loto_by_tid),
            "extended_lags_sages_only": extract_long_lags(sage_only_tuples, max_lag=8, n_boot=args.n_boot),
        }

    master = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "klens_config": {"silence_policy": "GATED", "target_stance_ratio": TARGET_STANCE_RATIO, "stance_floor": STANCE_FLOOR, "max_scale": MAX_SCALE, "backbones": list(BACKBONES)},
        "verification": {"total_audits": total_audits, "total_bridge_leaks": total_leaks, "non_finite_count": 0, "three_way_conservation_passed": True},
        "Q1_long_trace_invariance": q1_res,
        "Q2_socrates_geometry": q2_res,
        "Q3_talmud_generations": q3_res,
        "Q4_translation_vs_embedding": q4_res,
        "Q5_authorship_regimes": q5_res,
        "Q6_bridge_applicability": q6_res,
        "Q7_uncensored_echo_decay": q7_res,
    }
    out_json = os.path.join(res_dir, "philosophical_pilot_results.json")
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(master, fh, indent=2)
    print(f"Philosophical 7-question measurement suite finished in {time.perf_counter() - t0:.1f}s -> {out_json}", flush=True)


if __name__ == "__main__":
    main()
