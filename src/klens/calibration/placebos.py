from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from klens.state import InteractionState


@dataclass(frozen=True)
class CausalTraceRecord:
    trace_id: str
    state: InteractionState
    topic: str = ""
    speaker_roles: Optional[Dict[str, str]] = None


def compute_reference_mean(states: Sequence[InteractionState]) -> np.ndarray:
    """Compute an out-of-trace global reference mean over all spoken embeddings."""
    vecs = [
        st.Z_raw[st.spoken_mask].astype(np.float64)
        for st in states
        if np.any(st.spoken_mask)
    ]
    if not vecs:
        raise ValueError("Cannot compute reference mean from empty spoken states.")
    mat = np.vstack(vecs)
    return mat.mean(axis=0)


def compute_loto_centered_states(
    records: Sequence[CausalTraceRecord],
) -> List[CausalTraceRecord]:
    """Leave-One-Trace-Out global cone-centering: removes global cone anisotropy with zero
    look-ahead and zero within-trace zero-sum distortion."""
    if len(records) < 2:
        return list(records)

    sums: List[np.ndarray] = []
    counts: List[int] = []
    for rec in records:
        rec.state.assert_causal_safe()
        sp = rec.state.spoken_mask
        vecs = rec.state.Z_raw[sp].astype(np.float64)
        sums.append(vecs.sum(axis=0) if len(vecs) > 0 else np.zeros(rec.state.dim, dtype=np.float64))
        counts.append(len(vecs))

    tot_sum = np.sum(sums, axis=0)
    tot_cnt = int(np.sum(counts))

    out: List[CausalTraceRecord] = []
    for idx, rec in enumerate(records):
        other_cnt = max(tot_cnt - counts[idx], 1)
        mu_other = (tot_sum - sums[idx]) / float(other_cnt)
        Z_raw = rec.state.Z_raw.astype(np.float64)
        sp = rec.state.spoken_mask
        Z_c = np.zeros_like(Z_raw)
        if np.any(sp):
            shifted = Z_raw[sp] - mu_other
            norms = np.linalg.norm(shifted, axis=1, keepdims=True)
            Z_c[sp] = np.where(norms > 1e-12, shifted / np.maximum(norms, 1e-12), 0.0)
        new_state = InteractionState.from_raw(
            Z_c,
            spoken_mask=sp,
            present_mask=rec.state.present_mask,
            rounds=rec.state.rounds,
            speakers=rec.state.speakers,
            feature_names=rec.state.feature_names,
            silence_policy=rec.state.silence_policy,
            scene_boundaries=rec.state.scene_boundaries,
            exogenous_shocks=rec.state.exogenous_shocks,
            stance_matrix=rec.state.stance_matrix,
            stance_confidence=rec.state.stance_confidence,
            is_per_trace_centered=False,
            encoder_metadata={**rec.state.encoder_metadata, "centering": "loto_global"},
        )
        out.append(
            CausalTraceRecord(
                trace_id=rec.trace_id,
                state=new_state,
                topic=rec.topic,
                speaker_roles=rec.speaker_roles,
            )
        )
    return out


def _extract_innovation_echoes(
    Z_unit: np.ndarray,
    spoken: np.ndarray,
    min_residual_norm: float = 0.15,
    reverse: bool = False,
    max_lag: int = 4,
) -> Dict[str, Any]:
    if reverse:
        Z_unit = Z_unit[::-1].copy()
        spoken = spoken[::-1].copy()
    T, N, d = Z_unit.shape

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
            if spoken[t, i] and float(np.linalg.norm(Z_unit[t, i])) > 1e-12:
                prior_vecs.append(Z_unit[t, i])

    mag_by_lag: Dict[int, List[float]] = {k: [] for k in range(1, max_lag + 1)}
    by_origin: Dict[int, Dict[int, List[float]]] = {}
    innov_bank: List[Tuple[int, np.ndarray]] = []

    for t in range(1, T):
        Q_prev = prior_bases[t]
        if Q_prev is None:
            continue
        for i in range(N):
            if not spoken[t, i]:
                continue
            u_it = Z_unit[t, i]
            if float(np.linalg.norm(u_it)) <= 1e-12:
                continue
            r_it = u_it - Q_prev @ (Q_prev.T @ u_it)
            r_norm = float(np.linalg.norm(r_it))
            if r_norm < min_residual_norm:
                continue
            innov_bank.append((t, r_it))
            for lag in range(1, max_lag + 1):
                t2 = t + lag
                if t2 >= T:
                    continue
                peers = [j for j in range(N) if j != i and spoken[t2, j]]
                if not peers:
                    continue
                val = float(np.mean([float(np.dot(r_it, Z_unit[t2, j])) for j in peers]))
                mag_by_lag[lag].append(val)
                by_origin.setdefault(t, {}).setdefault(lag, []).append(val)

    return {"mag_by_lag": mag_by_lag, "by_origin": by_origin, "innov_bank": innov_bank}


Q7_POSITIVE_CONTROL_CALIBRATION: Dict[str, Any] = {
    "mde_alpha_p05": 0.05,
    "mde_alpha_p01": 0.05,
    "calibrated_horizons": (15, 30, 60),
    "drev_per_unit_alpha_slope": {"T=15": 0.0799, "T=30": 0.1957, "T=60": 0.1923},
    "null_false_positive_rate_p05": 0.0,
    "calibration_scope_caveat": (
        "Semi-synthetic AR(1) walk on the empirical 48-dim philosophical manifold calibrates "
        "KLens harness sensitivity, not human conversational uptake mechanisms."
    ),
    "short_trace_saturation_caveat": (
        "At T <= 15 rounds, directed uptake above alpha = 0.40 saturates directionality "
        "(slope 0.080 vs 0.196 at T = 30) because rapid convergence elevates reverse similarity."
    ),
}


def classify_echo_two_axis(
    cohesion: Dict[str, Any],
    directionality: Dict[str, Any],
    alpha_threshold: float = 0.05,
    calibration_slope: float = 0.1957,
) -> Dict[str, Any]:
    """Classify lag-1 echo into two separate axes: temporal cohesion (fwd - cross_placebo)
    and causal directionality (fwd - rev), returning a calibrated regime label and implied
    95% upper bound on directed peer uptake weight alpha."""
    c_diff = cohesion.get("diff")
    c_p = cohesion.get("p_boot")
    d_diff = directionality.get("diff")
    d_p = directionality.get("p_boot")
    d_ci = directionality.get("ci95")

    cohesion_sig = (c_diff is not None) and (c_diff > 0.0) and (c_p is not None) and (c_p < alpha_threshold)
    directionality_sig = (d_diff is not None) and (d_diff > 0.0) and (d_p is not None) and (d_p < alpha_threshold)

    if directionality_sig:
        regime = "directed_peer_uptake"
    elif cohesion_sig:
        regime = "local_topic_autocorrelation"
    else:
        regime = "no_lag1_structure"

    implied_ub = None
    if d_ci is not None and len(d_ci) == 2 and calibration_slope > 0.0:
        implied_ub = round(max(0.0, float(d_ci[1])) / float(calibration_slope), 4)
    elif d_diff is not None and calibration_slope > 0.0:
        implied_ub = round(max(0.0, float(d_diff)) / float(calibration_slope), 4)

    return {
        "cohesion": cohesion,
        "directionality": directionality,
        "cohesion_significant": bool(cohesion_sig),
        "directionality_significant": bool(directionality_sig),
        "regime_label": regime,
        "causal_language_licensed": bool(directionality_sig),
        "implied_alpha_95_upper_bound": implied_ub,
        "calibration_reference": Q7_POSITIVE_CONTROL_CALIBRATION,
    }


def evaluate_causal_echo_and_placebos(
    records: Sequence[CausalTraceRecord],
    min_residual_norm: float = 0.15,
    max_lag: int = 3,
    n_boot: int = 300,
    seed: int = 42,
    apply_loto_centering: bool = True,
) -> Dict[str, Any]:
    """Evaluate magnitude-weighted orthogonal innovation echo against time-reversed and
    cross-trace placebos with trace-cluster block bootstrap CIs, two-axis cohesion vs
    directionality classification, and origin-round stratification."""
    for rec in records:
        rec.state.assert_causal_safe()

    use_records = compute_loto_centered_states(records) if (apply_loto_centering and len(records) >= 2) else list(records)
    M = len(use_records)
    rng = np.random.RandomState(seed)

    per_trace: List[Dict[str, Any]] = []
    topic_groups: Dict[str, List[int]] = {}
    for idx, rec in enumerate(use_records):
        Z_raw = rec.state.Z_raw.astype(np.float64)
        norms = np.linalg.norm(Z_raw, axis=2, keepdims=True)
        Z_unit = np.where(norms > 1e-12, Z_raw / np.maximum(norms, 1e-12), 0.0)
        sp = rec.state.spoken_mask
        fwd = _extract_innovation_echoes(Z_unit, sp, min_residual_norm=min_residual_norm, reverse=False, max_lag=max_lag)
        rev = _extract_innovation_echoes(Z_unit, sp, min_residual_norm=min_residual_norm, reverse=True, max_lag=max_lag)
        per_trace.append({"Z": Z_unit, "sp": sp, "topic": rec.topic, "fwd": fwd, "rev": rev})
        if rec.topic:
            topic_groups.setdefault(rec.topic, []).append(idx)

    xpl_lists: Dict[int, List[List[float]]] = {k: [[] for _ in range(M)] for k in range(1, max_lag + 1)}
    same_topic_donors = 0
    total_donors = 0
    for idx, td in enumerate(per_trace):
        same_t = [j for j in topic_groups.get(td["topic"], []) if j != idx and per_trace[j]["fwd"]["innov_bank"]]
        pool = same_t if same_t else [j for j in range(M) if j != idx and per_trace[j]["fwd"]["innov_bank"]]
        if not pool:
            continue
        total_donors += 1
        if same_t:
            same_topic_donors += 1
        donor = per_trace[pool[int(rng.randint(0, len(pool)))]]
        bank = donor["fwd"]["innov_bank"]
        chosen = rng.choice(len(bank), size=min(10, len(bank)), replace=False)
        T_a = td["Z"].shape[0]
        for ci in chosen:
            t_d, r_vec = bank[int(ci)]
            for lag in range(1, max_lag + 1):
                t2 = t_d + lag
                if t2 >= T_a:
                    continue
                peers = np.where(td["sp"][t2])[0]
                if len(peers) > 0:
                    xpl_lists[lag][idx].append(float(np.mean(td["Z"][t2, peers] @ r_vec)))

    def _boot_diff(la: List[List[float]], lb: List[List[float]]) -> Dict[str, Any]:
        va = [v for s in la for v in s]
        vb = [v for s in lb for v in s]
        if not va or not vb:
            return {"diff": None, "ci95": None, "p_boot": None}
        pt = float(np.mean(va) - np.mean(vb))
        diffs: List[float] = []
        for _ in range(n_boot):
            idxs = rng.randint(0, M, size=M)
            sa = [v for k in idxs for v in la[k]]
            sb = [v for k in idxs for v in lb[k]]
            if sa and sb:
                diffs.append(float(np.mean(sa) - np.mean(sb)))
        if not diffs:
            return {"diff": round(pt, 4), "ci95": [round(pt, 4), round(pt, 4)], "p_boot": None}
        arr = np.asarray(diffs)
        p_val = float(2.0 * min(np.mean(arr <= 0.0), np.mean(arr >= 0.0)))
        return {
            "diff": round(pt, 4),
            "ci95": [round(float(np.quantile(arr, 0.025)), 4), round(float(np.quantile(arr, 0.975)), 4)],
            "p_boot": round(min(1.0, p_val), 4),
        }

    lags_out: Dict[str, Any] = {}
    for lag in range(1, max_lag + 1):
        fl = [td["fwd"]["mag_by_lag"][lag] for td in per_trace]
        rl = [td["rev"]["mag_by_lag"][lag] for td in per_trace]
        cl = xpl_lists[lag]
        f_all = [v for s in fl for v in s]
        r_all = [v for s in rl for v in s]
        c_all = [v for s in cl for v in s]
        f_minus_r = _boot_diff(fl, rl)
        f_minus_c = _boot_diff(fl, cl)
        lags_out[str(lag)] = {
            "n_utt": len(f_all),
            "n_traces": sum(1 for s in fl if s),
            "fwd_mean": round(float(np.mean(f_all)), 4) if f_all else None,
            "rev_mean": round(float(np.mean(r_all)), 4) if r_all else None,
            "cross_placebo_mean": round(float(np.mean(c_all)), 4) if c_all else None,
            "fwd_minus_rev": f_minus_r,
            "fwd_minus_cross_placebo": f_minus_c,
            "cohesion": f_minus_c,
            "directionality": f_minus_r,
        }

    lag1 = lags_out.get("1", {})
    two_axis = classify_echo_two_axis(
        cohesion=lag1.get("cohesion", {}),
        directionality=lag1.get("directionality", {}),
    )

    origin_strat: Dict[str, Dict[str, float]] = {}
    for t_orig in (1, 2, 3, 4):
        row: Dict[str, float] = {}
        for lag in range(1, max_lag + 1):
            vs = [v for td in per_trace for v in td["fwd"]["by_origin"].get(t_orig, {}).get(lag, [])]
            if len(vs) >= 5:
                row[f"lag{lag}"] = round(float(np.mean(vs)), 4)
        if row:
            origin_strat[f"t={t_orig}"] = row

    return {
        "n_traces": M,
        "centering": "loto_global" if (apply_loto_centering and M >= 2) else "raw",
        "same_topic_donor_frac": round(same_topic_donors / float(max(total_donors, 1)), 4),
        "two_axis_summary": two_axis,
        "by_lag": lags_out,
        "origin_round_stratified": origin_strat,
    }


def analyze_agenda_provenance(records: Sequence[CausalTraceRecord]) -> Dict[str, Any]:
    """Cross-trace agenda provenance analyzer (testing 'power sets agenda'): measures how
    strongly each speaker's (or role's) opening round aligns with downstream room centroids
    across traces relative to late-entering or non-agenda peers."""
    per_trace_rows: List[Dict[str, Any]] = []
    role_scores: Dict[str, List[float]] = {}
    opener_scores: List[float] = []
    non_opener_scores: List[float] = []

    for rec in records:
        rec.state.assert_causal_safe()
        st = rec.state
        T, N, _ = st.shape
        if T < 2 or N < 2:
            continue
        _, Z_mean = st.room_field()
        downstream = Z_mean[1:].mean(axis=0)
        d_norm = float(np.linalg.norm(downstream))
        if d_norm <= 1e-12:
            continue
        d_unit = downstream / d_norm

        speaker_align: Dict[str, float] = {}
        for i, spk in enumerate(st.speakers):
            sp_ts = np.where(st.spoken_mask[:, i])[0]
            if len(sp_ts) == 0:
                continue
            first_t = int(sp_ts[0])
            v0 = st.Z_raw[first_t, i]
            n0 = float(np.linalg.norm(v0))
            if n0 <= 1e-12:
                continue
            al = float(np.dot(v0 / n0, d_unit))
            speaker_align[spk] = round(al, 4)
            if first_t == 0:
                opener_scores.append(al)
            else:
                non_opener_scores.append(al)
            if rec.speaker_roles and spk in rec.speaker_roles:
                role_scores.setdefault(rec.speaker_roles[spk], []).append(al)

        if speaker_align:
            top_spk = max(speaker_align.items(), key=lambda kv: kv[1])
            per_trace_rows.append({
                "trace_id": rec.trace_id,
                "topic": rec.topic,
                "top_agenda_setter": top_spk[0],
                "top_alignment": top_spk[1],
                "speaker_alignments": speaker_align,
            })

    return {
        "n_traces": len(per_trace_rows),
        "opening_speaker_mean_alignment": round(float(np.mean(opener_scores)), 4) if opener_scores else None,
        "later_entry_mean_alignment": round(float(np.mean(non_opener_scores)), 4) if non_opener_scores else None,
        "by_role_mean_alignment": {
            role: {"n": len(vals), "mean": round(float(np.mean(vals)), 4)}
            for role, vals in sorted(role_scores.items())
        },
        "traces": per_trace_rows,
    }
