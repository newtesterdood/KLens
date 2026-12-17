from __future__ import annotations

import argparse
import collections
import itertools
import json
import math
import os
import pickle
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.stats import spearmanr

import klens.geometry as kgeom
from klens.models import TranscriptTurn
from klens.spectral import (
    _compute_centered_delta as _orig_centered_delta,
    apply_silent_speaker_carry_forward,
    cluster_factions,
)
from scripts.benchmarks.common import REPO_ROOT, compute_silence_weights, resolve_output_dir
from scripts.calibrate_geometry_consistency import DESCRIPTORS

BACKBONE_ORDER = ["minilm", "bge_base", "e5_base", "gte_modernbert"]
TARGET_LEVERAGE = 0.266
TIER1_KEYS = [
    "procedural_score",
    "effective_rank",
    "anchor_score",
    "shadow_score",
    "spiral_score",
    "radial_velocity",
    "orbiter_score",
]
TIER23_KEYS = [
    "bridge_score",
    "vortex_score",
    "satellite_score",
    "reframer_score",
    "wedge_score",
    "pendulum_score",
]
ACTIVE_13_KEYS = [k for k, _, _ in DESCRIPTORS if k != "goalpost_score"]
ALL_14_KEYS = [k for k, _, _ in DESCRIPTORS]


def _unit_vec(v: np.ndarray) -> Tuple[np.ndarray, float]:
    n = float(np.linalg.norm(v))
    if n <= 1e-12:
        return np.zeros_like(v, dtype=float), 0.0
    return v / n, n


def _count_gp_opportunities(Z_cf: np.ndarray, appeared: np.ndarray, spoken: np.ndarray) -> int:
    T, N, _ = Z_cf.shape
    opps = 0
    for i in range(N):
        for t in range(1, T):
            if not (appeared[t, i] and appeared[t - 1, i] and spoken[t, i]):
                continue
            peers = [j for j in range(N) if j != i and appeared[t, j] and appeared[t - 1, j]]
            if not peers:
                continue
            p_prev = Z_cf[t - 1, peers].mean(axis=0)
            p_curr = Z_cf[t, peers].mean(axis=0)
            u_sep, d_prev = _unit_vec(Z_cf[t - 1, i] - p_prev)
            if d_prev > 1e-6 and float(np.dot(p_curr - p_prev, u_sep)) > 0.03 * d_prev:
                opps += 1
    return opps


def _count_pendulum_eligible_speakers(Z_cf: np.ndarray, appeared: np.ndarray, spoken: np.ndarray) -> int:
    T, N, _ = Z_cf.shape
    cnt = 0
    for i in range(N):
        vel_rounds: List[int] = []
        for t in range(1, T):
            if appeared[t, i] and appeared[t - 1, i] and spoken[t, i]:
                if float(np.linalg.norm(Z_cf[t, i] - Z_cf[t - 1, i])) > 1e-6:
                    vel_rounds.append(t)
        if any(
            vel_rounds[k] == vel_rounds[k - 1] + 1 and vel_rounds[k - 1] >= 1
            for k in range(1, len(vel_rounds))
        ):
            cnt += 1
    return cnt


def _run_policy_and_extract(
    Z_raw: np.ndarray,
    spoken: np.ndarray,
    speakers: List[str],
    rounds: List[int],
    records: List[TranscriptTurn],
    policy: str,
) -> Dict[str, Any]:
    Z_cf, appeared = apply_silent_speaker_carry_forward(Z_raw, spoken_mask=spoken)
    T, N, d = Z_cf.shape

    if policy == "gated":
        kgeom._compute_centered_delta = _orig_centered_delta
        res = kgeom.analyze_geometric_relationships(
            Z_cf,
            speakers=speakers,
            rounds=rounds,
            records=records,
            active_mask=appeared,
            spoken_mask=spoken,
            seed=42,
            n_null_shuffles=0,
        )
        Delta_flat, _ = _orig_centered_delta(Z_cf, active_mask=appeared)
    elif policy == "trueAB_070":
        weights = compute_silence_weights(spoken, 0.70)

        def _patched_centered_delta(Z_in: np.ndarray, active_mask: Optional[np.ndarray] = None):
            Ti, Ni, di = Z_in.shape
            mask = appeared if active_mask is None else np.asarray(active_mask, dtype=bool)
            Z_mean = np.zeros((Ti, di), dtype=float)
            Delta_3d = np.zeros((Ti, Ni, di), dtype=float)
            for t in range(Ti):
                act = np.where(mask[t])[0]
                if len(act) == 0:
                    c = Z_in[t].mean(axis=0)
                    Z_mean[t] = c
                    Delta_3d[t] = Z_in[t] - c
                    continue
                c_unw = Z_in[t, act].mean(axis=0)
                w_t = weights[t, act]
                ws = float(np.sum(w_t))
                c_w = (w_t[:, None] * Z_in[t, act]).sum(axis=0) / ws if ws > 1e-12 else c_unw
                Z_mean[t] = c_w
                for i in act:
                    scale = 1.0 if spoken[t, i] else weights[t, i]
                    Delta_3d[t, i] = scale * (Z_in[t, i] - c_w)
            return Delta_3d.reshape(Ti, Ni * di), Z_mean

        try:
            kgeom._compute_centered_delta = _patched_centered_delta
            res = kgeom.analyze_geometric_relationships(
                Z_cf,
                speakers=speakers,
                rounds=rounds,
                records=records,
                active_mask=appeared,
                spoken_mask=spoken,
                seed=42,
                n_null_shuffles=0,
            )
            Delta_flat, _ = _patched_centered_delta(Z_cf, active_mask=appeared)
        finally:
            kgeom._compute_centered_delta = _orig_centered_delta
    else:
        raise ValueError(f"Unknown policy: {policy}")

    profs = {str(p["speaker"]): p for p in res["speaker_profiles"]}
    scores = {
        k: np.array([float(profs[s][k]) for s in speakers], dtype=np.float32)
        for k in ALL_14_KEYS
    }

    spoken_counts = spoken.sum(axis=0)
    max_spoken = int(np.max(spoken_counts)) if N > 0 else 0
    min_anchor_spoken = max(2, int(math.ceil(0.5 * T)))
    n_anchor_elig = int(np.sum(spoken_counts >= min_anchor_spoken))
    n_ge3_spoken = int(np.sum(spoken_counts >= 3))

    Q_2d = kgeom._subspace_basis(Delta_flat.reshape(T * N, d), rank=2)
    q2d_rank = int(Q_2d.shape[1]) if Q_2d is not None else 0

    poly = res["polytope_topology"]
    n_factions = int(poly["faction_count"])
    mm_count = int(poly["multi_member_faction_count"])
    bridge_app = bool(res["bridge_applicable"])

    term_active = np.where(appeared[-1])[0]
    if len(term_active) < 2:
        term_active = np.arange(N)
    f060 = cluster_factions(
        Z_cf[-1, term_active], [speakers[i] for i in term_active], similarity_threshold=0.60
    )
    mm060 = [f for f in f060 if len(f.members) >= 2]
    adaptive_collapsed = bool(len(mm060) == 1 and len(mm060[0].members) == len(term_active))

    round_rots = res["round_rotations"]
    max_rot_deg = float(res["max_frame_rotation_deg"])
    max_delta_k = max((float(r["delta_k_star"]) for r in round_rots), default=0.0)
    cent_path = float(res["centroid_path_length"])
    gp_opps = _count_gp_opportunities(Z_cf, appeared, spoken)
    n_pend_elig = _count_pendulum_eligible_speakers(Z_cf, appeared, spoken)

    na_reasons: Dict[str, Optional[str]] = {}
    na_reasons["procedural_score"] = None
    for k in ("effective_rank", "radial_velocity", "orbiter_score", "spiral_score", "satellite_score", "shadow_score"):
        na_reasons[k] = None if max_spoken >= 2 else "max_spoken_lt_2"

    if cent_path <= 1e-5:
        na_reasons["anchor_score"] = "zero_centroid_path"
    elif n_anchor_elig == 0:
        na_reasons["anchor_score"] = "no_speaker_ge_50pct_rounds"
    else:
        na_reasons["anchor_score"] = None

    if bridge_app:
        na_reasons["bridge_score"] = None
    elif N < 4:
        na_reasons["bridge_score"] = "N_lt_4_impossible"
    elif n_factions <= 1 and adaptive_collapsed:
        na_reasons["bridge_score"] = "faction_collapse_all_in_one"
    elif n_factions <= 1:
        na_reasons["bridge_score"] = "cos065_faction_collapse_lt2_mm"
    else:
        na_reasons["bridge_score"] = "lt2_multi_member_factions"

    na_reasons["reframer_score"] = None if max_rot_deg >= 12.0 else "max_rotation_lt_12deg"
    if N < 3:
        na_reasons["wedge_score"] = "N_lt_3_impossible"
    elif max_delta_k <= 0.05:
        na_reasons["wedge_score"] = "max_delta_k_star_le_0.05"
    else:
        na_reasons["wedge_score"] = None

    na_reasons["pendulum_score"] = None if n_pend_elig >= 1 else "no_consecutive_spoken_transitions"
    if q2d_rank < 2:
        na_reasons["vortex_score"] = "subspace_rank_lt_2"
    elif n_ge3_spoken == 0:
        na_reasons["vortex_score"] = "no_speaker_ge_3_spoken_rounds"
    else:
        na_reasons["vortex_score"] = None

    na_reasons["goalpost_score"] = None if gp_opps > 0 else "zero_approach_opportunities"

    return {
        "scores": scores,
        "na_reasons": na_reasons,
        "bridge_meta": {
            "bridge_applicable": bridge_app,
            "N": N,
            "n_factions_cos065": n_factions,
            "multi_member_count": mm_count,
            "adaptive_collapsed_all_in_one": adaptive_collapsed,
            "polytope_label": str(poly["label"]),
            "nonzero_when_not_applicable": bool(
                (not bridge_app) and float(np.max(np.abs(scores["bridge_score"]))) > 1e-12
            ),
        },
    }


def _trace_worker(
    task: Tuple[Dict[str, Any], np.ndarray, np.ndarray, np.ndarray, Dict[str, np.ndarray], float],
) -> Tuple[str, Dict[str, Any]]:
    tr_light, Z_raw, Z_loto, Z_trc, st_dict, w_st = task
    tid = tr_light["trace_id"]
    rounds = tr_light["rounds"]
    speakers = tr_light["speakers"]
    spoken = tr_light["spoken_mask"]
    records = [
        TranscriptTurn(round_id=t["round"], speaker=t["speaker"], text=t["text"])
        for t in tr_light["turns"]
    ]

    Z_raw64 = Z_raw.astype(np.float64)
    modes_raw = {
        "dense": Z_raw64,
        "hybrid_auto": np.concatenate([Z_raw64, (w_st * st_dict["hybrid_auto"].astype(np.float64))[:, :, None]], axis=2),
        "hybrid_propA": np.concatenate([Z_raw64, (w_st * st_dict["hybrid_propA"].astype(np.float64))[:, :, None]], axis=2),
        "hybrid_propB": np.concatenate([Z_raw64, (w_st * st_dict["hybrid_propB"].astype(np.float64))[:, :, None]], axis=2),
    }

    out: Dict[str, Any] = {"gated": {}, "trueAB_070": {}}
    for pol in ("gated", "trueAB_070"):
        for mname, Z_m in modes_raw.items():
            out[pol][mname] = _run_policy_and_extract(Z_m, spoken, speakers, rounds, records, pol)

    out["gated"]["dense_loto_global"] = _run_policy_and_extract(
        Z_loto.astype(np.float64), spoken, speakers, rounds, records, "gated"
    )
    out["gated"]["dense_trace_centered"] = _run_policy_and_extract(
        Z_trc.astype(np.float64), spoken, speakers, rounds, records, "gated"
    )
    return tid, out


def _compute_loto_global_and_trace_centered(
    traces: List[Dict[str, Any]],
    trace_Z: Dict[str, np.ndarray],
) -> Tuple[Dict[str, np.ndarray], Dict[str, np.ndarray]]:
    sums: Dict[str, np.ndarray] = {}
    counts: Dict[str, int] = {}
    tot_sum = None
    tot_cnt = 0
    for tr in traces:
        tid = tr["trace_id"]
        sp = tr["spoken_mask"]
        vecs = trace_Z[tid][sp].astype(np.float64)
        s = vecs.sum(axis=0)
        sums[tid] = s
        counts[tid] = len(vecs)
        tot_sum = s.copy() if tot_sum is None else (tot_sum + s)
        tot_cnt += len(vecs)

    Z_loto_map: Dict[str, np.ndarray] = {}
    Z_trc_map: Dict[str, np.ndarray] = {}
    for tr in traces:
        tid = tr["trace_id"]
        sp = tr["spoken_mask"]
        Z = trace_Z[tid].astype(np.float64)
        other_cnt = max(1, tot_cnt - counts[tid])
        mu_other = (tot_sum - sums[tid]) / float(other_cnt)
        Zc = np.zeros_like(Z, dtype=np.float32)
        if np.any(sp):
            v = Z[sp] - mu_other
            n = np.linalg.norm(v, axis=1, keepdims=True)
            Zc[sp] = np.where(n > 1e-12, v / np.maximum(n, 1e-12), 0.0).astype(np.float32)
        Z_loto_map[tid] = Zc

        Zt = np.zeros_like(Z, dtype=np.float32)
        if np.any(sp):
            vs = Z[sp]
            vt = vs - vs.mean(axis=0)
            nt = np.linalg.norm(vt, axis=1, keepdims=True)
            Zt[sp] = np.where(nt > 1e-12, vt / np.maximum(nt, 1e-12), 0.0).astype(np.float32)
        Z_trc_map[tid] = Zt

    return Z_loto_map, Z_trc_map


def _compare_extracted_pair(
    ext_a: Dict[str, Any],
    ext_b: Dict[str, Any],
    key: str,
    signed: bool,
) -> Dict[str, Any]:
    na_a = ext_a["na_reasons"][key]
    na_b = ext_b["na_reasons"][key]
    vals_a = ext_a["scores"][key].astype(np.float64)
    vals_b = ext_b["scores"][key].astype(np.float64)
    N = len(vals_a)

    const_a = float(np.max(np.abs(vals_a - vals_a[0]))) <= 1e-12
    const_b = float(np.max(np.abs(vals_b - vals_b[0]))) <= 1e-12
    all_zero_both = bool(np.all(np.abs(vals_a) <= 1e-12) and np.all(np.abs(vals_b) <= 1e-12))

    if all_zero_both:
        rho: Optional[float] = None
        rho_status = "both_zero"
    elif const_a or const_b:
        rho = 0.0
        rho_status = "one_constant"
    else:
        r_val = float(spearmanr(vals_a, vals_b).statistic)
        rho = None if math.isnan(r_val) else float(r_val)
        rho_status = "ok"

    sa_top = np.abs(vals_a) if signed else vals_a
    sb_top = np.abs(vals_b) if signed else vals_b
    if all_zero_both:
        top_agree: Optional[bool] = None
    elif float(np.max(sa_top)) <= 1e-12 or float(np.max(sb_top)) <= 1e-12:
        top_agree = False
    else:
        k_top = 2 if N > 8 else 1
        idx_a = set(np.argsort(-sa_top)[:k_top].tolist())
        idx_b = set(np.argsort(-sb_top)[:k_top].tolist())
        top_agree = bool(len(idx_a & idx_b) >= 1)

    sign_agree: Optional[bool] = None
    if signed:
        ma, mb = float(np.mean(vals_a)), float(np.mean(vals_b))
        sgn_a = 0 if abs(ma) <= 1e-4 else (1 if ma > 0 else -1)
        sgn_b = 0 if abs(mb) <= 1e-4 else (1 if mb > 0 else -1)
        sign_agree = bool(sgn_a == sgn_b)

    if na_a is not None or na_b is not None:
        cat = "not_applicable"
        if na_a is not None and na_b is not None:
            na_pair_reason = na_a if na_a == na_b else f"A:{na_a}|B:{na_b}"
            na_side = "both_na"
        elif na_a is not None:
            na_pair_reason = f"only_A:{na_a}"
            na_side = "only_A_na"
        else:
            na_pair_reason = f"only_B:{na_b}"
            na_side = "only_B_na"
    elif all_zero_both:
        cat = "sparse_zero"
        na_pair_reason = None
        na_side = None
    else:
        cat = "computed_active"
        na_pair_reason = None
        na_side = None

    return {
        "category": cat,
        "na_reason": na_pair_reason,
        "na_side": na_side,
        "rho": rho,
        "rho_status": rho_status,
        "top_agree": top_agree,
        "sign_agree": sign_agree,
    }


def _aggregate_pair_over_traces(
    audits_a: Dict[str, Dict[str, Any]],
    audits_b: Dict[str, Dict[str, Any]],
    trace_ids: List[str],
) -> Dict[str, Any]:
    M = len(trace_ids)
    desc_out: Dict[str, Any] = {}

    for key, signed, family in DESCRIPTORS:
        n_computed = n_na = n_sparse = 0
        na_reason_counts: collections.Counter[str] = collections.Counter()
        na_side_counts: collections.Counter[str] = collections.Counter()

        strict_rhos: List[float] = []
        strict_rho_pass = strict_top_pass = strict_sign_pass = 0
        legacy_rhos: List[float] = []
        legacy_rho_pass = legacy_top_pass = legacy_sign_pass = legacy_zeros = 0

        for tid in trace_ids:
            c = _compare_extracted_pair(audits_a[tid], audits_b[tid], key, signed)
            cat = c["category"]
            if cat == "not_applicable":
                n_na += 1
                na_reason_counts[str(c["na_reason"])] += 1
                na_side_counts[str(c["na_side"])] += 1
            elif cat == "sparse_zero":
                n_sparse += 1
            else:
                n_computed += 1
                if c["rho"] is not None:
                    strict_rhos.append(float(c["rho"]))
                    if float(c["rho"]) >= 0.5:
                        strict_rho_pass += 1
                if c["top_agree"] is True:
                    strict_top_pass += 1
                if signed and c["sign_agree"] is True:
                    strict_sign_pass += 1

            if c["rho_status"] == "both_zero":
                legacy_zeros += 1
            if c["rho"] is not None:
                legacy_rhos.append(float(c["rho"]))
                if float(c["rho"]) >= 0.5:
                    legacy_rho_pass += 1
            if c["top_agree"] is True:
                legacy_top_pass += 1
            if signed and c["sign_agree"] is True:
                legacy_sign_pass += 1

        assert n_computed + n_na + n_sparse == M
        n_applicable = n_computed + n_sparse

        if n_applicable == 0:
            strict_verdict = "NOT_APPLICABLE"
        elif n_computed < max(1, int(math.ceil(0.4 * n_applicable))):
            strict_verdict = "SPARSE"
        else:
            rho_ok = (strict_rho_pass / float(n_computed)) >= 0.80
            top_ok = (strict_top_pass / float(n_computed)) >= 0.60
            sign_ok = True if not signed else ((strict_sign_pass / float(n_computed)) >= 0.80)
            strict_verdict = "PASS" if (rho_ok and top_ok and sign_ok) else "FAIL"

        legacy_active = M - legacy_zeros
        if legacy_active < int(0.4 * M):
            legacy_verdict = "SPARSE"
        else:
            l_rho_ok = (legacy_rho_pass / float(M)) >= 0.80
            l_top_ok = (legacy_top_pass / float(M)) >= 0.60
            l_sign_ok = True if not signed else ((legacy_sign_pass / float(M)) >= 0.80)
            legacy_verdict = "PASS" if (l_rho_ok and l_top_ok and l_sign_ok) else "FAIL"

        desc_out[key] = {
            "family": family,
            "signed": signed,
            "M": M,
            "computed_active": n_computed,
            "not_applicable": n_na,
            "sparse_zero": n_sparse,
            "applicable_total": n_applicable,
            "na_reasons": dict(na_reason_counts.most_common()),
            "na_sides": dict(na_side_counts),
            "strict_verdict": strict_verdict,
            "strict_mean_rho": round(float(np.mean(strict_rhos)), 4) if strict_rhos else None,
            "strict_median_rho": round(float(np.median(strict_rhos)), 4) if strict_rhos else None,
            "strict_q25_q75_rho": (
                [round(float(np.quantile(strict_rhos, 0.25)), 4), round(float(np.quantile(strict_rhos, 0.75)), 4)]
                if strict_rhos
                else None
            ),
            "strict_rho_ge_05_count": strict_rho_pass,
            "strict_rho_ge_05_frac_computed": round(strict_rho_pass / float(n_computed), 4) if n_computed > 0 else None,
            "strict_rho_ge_05_frac_applicable": round(strict_rho_pass / float(n_applicable), 4) if n_applicable > 0 else None,
            "strict_rho_ge_05_frac_all": round(strict_rho_pass / float(M), 4) if M > 0 else None,
            "strict_top_agree_count": strict_top_pass,
            "strict_top_agree_frac_computed": round(strict_top_pass / float(n_computed), 4) if n_computed > 0 else None,
            "strict_sign_agree_count": strict_sign_pass if signed else None,
            "strict_sign_agree_frac_computed": (
                round(strict_sign_pass / float(n_computed), 4) if (signed and n_computed > 0) else None
            ),
            "legacy_verdict": legacy_verdict,
            "legacy_mean_rho": round(float(np.mean(legacy_rhos)), 4) if legacy_rhos else None,
            "legacy_rho_ge_05_count": legacy_rho_pass,
            "legacy_rho_ge_05_frac_all": round(legacy_rho_pass / float(M), 4) if M > 0 else None,
            "legacy_both_zero": legacy_zeros,
        }

    strict_pass_13 = sum(1 for k in ACTIVE_13_KEYS if desc_out[k]["strict_verdict"] == "PASS")
    legacy_pass_13 = sum(1 for k in ACTIVE_13_KEYS if desc_out[k]["legacy_verdict"] == "PASS")
    tier1_pass_7 = sum(1 for k in TIER1_KEYS if desc_out[k]["strict_verdict"] == "PASS")
    tier23_pass_6 = sum(1 for k in TIER23_KEYS if desc_out[k]["strict_verdict"] == "PASS")

    s_rhos = [float(desc_out[k]["strict_mean_rho"]) for k in ACTIVE_13_KEYS if desc_out[k]["strict_mean_rho"] is not None]
    t1_rhos = [float(desc_out[k]["strict_mean_rho"]) for k in TIER1_KEYS if desc_out[k]["strict_mean_rho"] is not None]
    t23_rhos = [float(desc_out[k]["strict_mean_rho"]) for k in TIER23_KEYS if desc_out[k]["strict_mean_rho"] is not None]
    l_rhos = [float(desc_out[k]["legacy_mean_rho"]) for k in ACTIVE_13_KEYS if desc_out[k]["legacy_mean_rho"] is not None]

    return {
        "n_traces": M,
        "strict_pass_13": strict_pass_13,
        "strict_mean_rho_13": round(float(np.mean(s_rhos)), 4) if s_rhos else None,
        "tier1_pass_7": tier1_pass_7,
        "tier1_mean_rho_7": round(float(np.mean(t1_rhos)), 4) if t1_rhos else None,
        "tier23_pass_6": tier23_pass_6,
        "tier23_mean_rho_6": round(float(np.mean(t23_rhos)), 4) if t23_rhos else None,
        "legacy_pass_13": legacy_pass_13,
        "legacy_mean_rho_13": round(float(np.mean(l_rhos)), 4) if l_rhos else None,
        "goalpost_strict_verdict": desc_out["goalpost_score"]["strict_verdict"],
        "descriptors": desc_out,
    }


def _bridge_diagnostics(audits: Dict[str, Dict[str, Any]], trace_ids: List[str]) -> Dict[str, Any]:
    M = len(trace_ids)
    n_app = n_lt4 = n_cos065_collapse = n_adapt_collapse = n_lt2_mm_ge4 = n_nonzero_when_na = app_trace_zero = 0
    app_scores: List[float] = []

    for tid in trace_ids:
        bm = audits[tid]["bridge_meta"]
        sc = audits[tid]["scores"]["bridge_score"].astype(np.float64)
        if bm["N"] < 4:
            n_lt4 += 1
        if bm["n_factions_cos065"] <= 1:
            n_cos065_collapse += 1
        if bm["adaptive_collapsed_all_in_one"]:
            n_adapt_collapse += 1
        if bm["bridge_applicable"]:
            n_app += 1
            app_scores.extend(sc.tolist())
            if float(np.max(np.abs(sc))) <= 1e-12:
                app_trace_zero += 1
        else:
            if bm["N"] >= 4:
                n_lt2_mm_ge4 += 1
            if bm["nonzero_when_not_applicable"]:
                n_nonzero_when_na += 1

    dist = None
    if app_scores:
        arr = np.asarray(app_scores, dtype=np.float64)
        qs = np.quantile(arr, [0.10, 0.25, 0.50, 0.75, 0.90])
        dist = {
            "n_speaker_scores": int(len(arr)),
            "mean": round(float(np.mean(arr)), 4),
            "std": round(float(np.std(arr)), 4),
            "p10": round(float(qs[0]), 4),
            "p25": round(float(qs[1]), 4),
            "p50": round(float(qs[2]), 4),
            "p75": round(float(qs[3]), 4),
            "p90": round(float(qs[4]), 4),
            "frac_speaker_zero": round(float(np.mean(arr <= 1e-12)), 4),
        }

    return {
        "n_traces": M,
        "bridge_applicable_count": n_app,
        "bridge_applicable_rate": round(n_app / float(max(M, 1)), 4),
        "n_lt_4_impossible_count": n_lt4,
        "cos065_faction_collapse_count": n_cos065_collapse,
        "cos065_faction_collapse_rate": round(n_cos065_collapse / float(max(M, 1)), 4),
        "adaptive_all_in_one_collapse_count": n_adapt_collapse,
        "adaptive_all_in_one_collapse_rate": round(n_adapt_collapse / float(max(M, 1)), 4),
        "n_ge4_but_lt2_mm_count": n_lt2_mm_ge4,
        "nonzero_score_emitted_when_na_count": n_nonzero_when_na,
        "applicable_trace_all_zero_count": app_trace_zero,
        "score_dist_where_applicable": dist,
    }


def main(argv=None) -> None:
    os.chdir(str(REPO_ROOT))
    parser = argparse.ArgumentParser(description="Stage 3: Full-corpus Suite B geometry & cross-backbone agreement")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir)
    t_start = time.perf_counter()
    with open(os.path.join(out_dir, "corpus_inventory.pkl"), "rb") as fh:
        inv = pickle.load(fh)
    with open(os.path.join(out_dir, "nli_scores_full.pkl"), "rb") as fh:
        nli = pickle.load(fh)
    traces = inv["traces"]
    cohort_order = inv["cohort_order"]
    stance_mats = nli["stance_mats"]

    groups: Dict[str, List[str]] = {
        cname: [tr["trace_id"] for tr in traces if tr["cohort"] == cname]
        for cname in cohort_order
    }
    groups["pooled_all_975"] = [tr["trace_id"] for tr in traces]
    groups["pooled_real_972"] = [tr["trace_id"] for tr in traces if tr["cohort"] != "synthetic_samples"]
    group_order = cohort_order + ["pooled_real_972", "pooled_all_975"]

    raw_stance_stds = {
        tr["trace_id"]: float(np.std(stance_mats[tr["trace_id"]]["hybrid_auto"][tr["spoken_mask"]].astype(np.float64)))
        for tr in traces
    }
    corpus_raw_stance_rms = float(np.mean(list(raw_stance_stds.values())))

    leverage_calibration: Dict[str, Any] = {
        "target_stance_to_dense_ratio": TARGET_LEVERAGE,
        "corpus_mean_raw_stance_auto_std": round(corpus_raw_stance_rms, 5),
        "backbones": {},
    }

    traces_light = [
        {
            "trace_id": tr["trace_id"],
            "cohort": tr["cohort"],
            "rounds": tr["rounds"],
            "speakers": tr["speakers"],
            "turns": tr["turns"],
            "spoken_mask": tr["spoken_mask"],
        }
        for tr in traces
    ]

    compact_by_backbone: Dict[str, Dict[str, Any]] = {}
    per_backbone_runtime: Dict[str, float] = {}

    for bname in BACKBONE_ORDER:
        tb0 = time.perf_counter()
        with open(os.path.join(out_dir, f"dense_{bname}.pkl"), "rb") as fh:
            trace_Z = pickle.load(fh)["trace_Z"]

        dense_rms_by_tid: Dict[str, float] = {}
        within_cos_by_tid: Dict[str, float] = {}
        for tr in traces:
            tid = tr["trace_id"]
            sp = tr["spoken_mask"]
            vecs = trace_Z[tid][sp].astype(np.float64)
            if len(vecs) >= 2:
                dense_rms_by_tid[tid] = float(np.sqrt(np.mean(np.sum((vecs - vecs.mean(axis=0)) ** 2, axis=1))))
                G = vecs @ vecs.T
                within_cos_by_tid[tid] = float(np.mean(G[np.triu_indices(len(vecs), k=1)]))
            else:
                dense_rms_by_tid[tid] = 0.0
                within_cos_by_tid[tid] = 1.0

        corpus_dense_rms = float(np.mean(list(dense_rms_by_tid.values())))
        w_st = TARGET_LEVERAGE * corpus_dense_rms / max(corpus_raw_stance_rms, 1e-9)

        per_cohort_lev: Dict[str, Any] = {}
        for gname in group_order:
            tids = groups[gname]
            d_rms = float(np.mean([dense_rms_by_tid[t] for t in tids]))
            s_rms = float(np.mean([raw_stance_stds[t] for t in tids]))
            w_cos = float(np.mean([within_cos_by_tid[t] for t in tids]))
            per_cohort_lev[gname] = {
                "n_traces": len(tids),
                "mean_within_trace_cos": round(w_cos, 4),
                "mean_dense_rms": round(d_rms, 4),
                "mean_raw_stance_std": round(s_rms, 4),
                "mean_weighted_stance_std": round(w_st * s_rms, 4),
                "achieved_stance_to_dense": round((w_st * s_rms) / max(d_rms, 1e-9), 4),
            }

        leverage_calibration["backbones"][bname] = {
            "corpus_mean_dense_rms": round(corpus_dense_rms, 5),
            "calibrated_w_st": round(w_st, 5),
            "achieved_corpus_ratio": round((w_st * corpus_raw_stance_rms) / max(corpus_dense_rms, 1e-9), 5),
            "by_group": per_cohort_lev,
        }

        ckpt_path = os.path.join(out_dir, f"suite_b_compact_{bname}.pkl")
        if os.path.exists(ckpt_path) and not args.force:
            with open(ckpt_path, "rb") as fh:
                ckpt = pickle.load(fh)
            compact_by_backbone[bname] = ckpt["audits"]
            per_backbone_runtime[bname] = ckpt["elapsed_s"]
            continue

        Z_loto_map, Z_trc_map = _compute_loto_global_and_trace_centered(traces, trace_Z)
        tasks = [
            (
                tl,
                trace_Z[tl["trace_id"]],
                Z_loto_map[tl["trace_id"]],
                Z_trc_map[tl["trace_id"]],
                stance_mats[tl["trace_id"]],
                w_st,
            )
            for tl in traces_light
        ]

        audits_b: Dict[str, Dict[str, Any]] = {}
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            for idx, (tid, res_tid) in enumerate(ex.map(_trace_worker, tasks, chunksize=8), 1):
                audits_b[tid] = res_tid
                if idx % 200 == 0 or idx == len(tasks):
                    print(
                        f"  [Suite B][{bname}] {idx:>3}/{len(tasks)} traces audited in {time.perf_counter() - tb0:.1f}s",
                        flush=True,
                    )

        dt_b = round(time.perf_counter() - tb0, 2)
        per_backbone_runtime[bname] = dt_b
        compact_by_backbone[bname] = audits_b
        with open(ckpt_path, "wb") as fh:
            pickle.dump(
                {"backbone": bname, "w_st": w_st, "elapsed_s": dt_b, "audits": audits_b},
                fh,
                protocol=pickle.HIGHEST_PROTOCOL,
            )

    t_agg = time.perf_counter()
    within_backbone: Dict[str, Any] = {}
    bridge_report: Dict[str, Any] = {}

    for bname in BACKBONE_ORDER:
        within_backbone[bname] = {}
        bridge_report[bname] = {}
        aud_b = compact_by_backbone[bname]

        for pol in ("gated", "trueAB_070"):
            within_backbone[bname][pol] = {}
            bridge_report[bname][pol] = {}
            mode_maps = {
                m: {tid: aud_b[tid][pol][m] for tid in groups["pooled_all_975"]}
                for m in ("dense", "hybrid_auto", "hybrid_propA", "hybrid_propB")
            }
            for pair_name, ma, mb in [
                ("dense_vs_hybrid_auto", "dense", "hybrid_auto"),
                ("hybrid_propA_vs_propB", "hybrid_propA", "hybrid_propB"),
            ]:
                within_backbone[bname][pol][pair_name] = {
                    gname: _aggregate_pair_over_traces(mode_maps[ma], mode_maps[mb], groups[gname])
                    for gname in group_order
                }
            for m_br in ("dense", "hybrid_auto", "hybrid_propA"):
                bridge_report[bname][pol][m_br] = {
                    gname: _bridge_diagnostics(mode_maps[m_br], groups[gname])
                    for gname in group_order
                }

        for m_c in ("dense_loto_global", "dense_trace_centered"):
            mc_map = {tid: aud_b[tid]["gated"][m_c] for tid in groups["pooled_all_975"]}
            bridge_report[bname]["gated"][m_c] = {
                gname: _bridge_diagnostics(mc_map, groups[gname])
                for gname in group_order
            }

    cross_backbone: Dict[str, Any] = {
        "dense_raw": {},
        "dense_loto_global": {},
        "dense_trace_centered": {},
        "hybrid_propA_matched_lev": {},
    }
    mode_key_for_rep = {
        "dense_raw": "dense",
        "dense_loto_global": "dense_loto_global",
        "dense_trace_centered": "dense_trace_centered",
        "hybrid_propA_matched_lev": "hybrid_propA",
    }

    for rep_name, mkey in mode_key_for_rep.items():
        for ba, bb in itertools.combinations(BACKBONE_ORDER, 2):
            pkey = f"{ba}__vs__{bb}"
            map_a = {tid: compact_by_backbone[ba][tid]["gated"][mkey] for tid in groups["pooled_all_975"]}
            map_b = {tid: compact_by_backbone[bb][tid]["gated"][mkey] for tid in groups["pooled_all_975"]}
            cross_backbone[rep_name][pkey] = {
                gname: _aggregate_pair_over_traces(map_a, map_b, groups[gname])
                for gname in group_order
            }

    agg_elapsed_s = round(time.perf_counter() - t_agg, 2)
    total_elapsed_s = round(time.perf_counter() - t_start, 2)

    within_path = os.path.join(out_dir, "suite_b_within_backbone.json")
    with open(within_path, "w", encoding="utf-8") as fh:
        json.dump(
            {
                "total_elapsed_s": total_elapsed_s,
                "aggregation_elapsed_s": agg_elapsed_s,
                "per_backbone_audit_s": per_backbone_runtime,
                "workers": args.workers,
                "group_order": group_order,
                "backbone_order": BACKBONE_ORDER,
                "tier1_keys": TIER1_KEYS,
                "tier23_keys": TIER23_KEYS,
                "leverage_calibration": leverage_calibration,
                "within_backbone": within_backbone,
                "bridge_diagnostics": bridge_report,
            },
            fh,
            indent=2,
        )

    cross_path = os.path.join(out_dir, "suite_b_cross_backbone.json")
    with open(cross_path, "w", encoding="utf-8") as fh:
        json.dump(
            {
                "total_elapsed_s": total_elapsed_s,
                "group_order": group_order,
                "backbone_order": BACKBONE_ORDER,
                "cross_backbone": cross_backbone,
            },
            fh,
            indent=2,
        )

    print(f"\nSuite B complete in {total_elapsed_s}s -> {within_path} & {cross_path}", flush=True)


if __name__ == "__main__":
    main()
