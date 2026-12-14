from __future__ import annotations

import math
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

from klens.spectral import (
    _compute_centered_delta,
    apply_silent_speaker_carry_forward,
    compute_conformal_decision_margin,
)


def _normalize_rows(X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    norms = np.linalg.norm(X, axis=-1, keepdims=True)
    valid = norms[..., 0] > 1e-12
    safe = np.where(norms > 1e-12, norms, 1.0)
    return X / safe, valid


def _logistic_stance(log_odds: np.ndarray) -> np.ndarray:
    clipped = np.clip(log_odds, -30.0, 30.0)
    return 2.0 / (1.0 + np.exp(-clipped)) - 1.0


def _carry_forward_stance(
    stance_matrix: np.ndarray,
    raw_active: np.ndarray,
    stance_confidence: Optional[np.ndarray] = None,
) -> np.ndarray:
    T, N = stance_matrix.shape
    has_conf = stance_confidence is not None and stance_confidence.shape == (T, N)
    out = np.zeros((T, N), dtype=float)
    for i in range(N):
        last_val = 0.0
        seen = False
        for t in range(T):
            val = float(np.clip(stance_matrix[t, i], -1.0, 1.0))
            if raw_active[t, i] or abs(val) > 1e-9:
                if has_conf and seen:
                    c = float(np.clip(stance_confidence[t, i], 0.0, 1.0))
                    last_val = (1.0 - c) * last_val + c * val
                else:
                    last_val = val
                seen = True
                out[t, i] = last_val
            elif seen:
                out[t, i] = last_val
            else:
                out[t, i] = 0.0
    return out


def _estimate_adaptive_novelty_threshold(
    unit_raw: np.ndarray,
    raw_active: np.ndarray,
    appeared_mask: np.ndarray,
    unit_cf: np.ndarray,
) -> float:
    T, N, _ = unit_raw.shape
    pair_sims: List[float] = []
    for t in range(min(2, T)):
        vecs: List[np.ndarray] = []
        for i in range(N):
            if raw_active[t, i]:
                vecs.append(unit_raw[t, i])
            elif appeared_mask[t, i] and np.linalg.norm(unit_cf[t, i]) > 1e-12:
                vecs.append(unit_cf[t, i])
        for a in range(len(vecs)):
            for b in range(a + 1, len(vecs)):
                sim = float(np.dot(vecs[a], vecs[b]))
                if math.isfinite(sim):
                    pair_sims.append(max(0.0, min(1.0, sim)))

    if not pair_sims:
        return 0.78

    med_sim = float(np.median(pair_sims))
    tau = med_sim + 0.58 * (1.0 - med_sim)
    return float(np.clip(tau, 0.50, 0.88))


def _extract_svd_stances(
    Z_cf: np.ndarray,
    appeared_mask: np.ndarray,
    Delta_flat: np.ndarray,
) -> np.ndarray:
    T, N, d = Z_cf.shape
    Delta_3d = Delta_flat.reshape(T, N, d)
    flat_obs = Delta_3d.reshape(T * N, d)
    if d > 0 and float(np.linalg.norm(flat_obs)) > 1e-12:
        _, _, Vt = np.linalg.svd(flat_obs, full_matrices=False)
        dispute_axis = Vt[0].copy()
        lead_idx = int(np.argmax(np.abs(dispute_axis)))
        if dispute_axis[lead_idx] < 0.0:
            dispute_axis = -dispute_axis
        r0_active = Z_cf[0, appeared_mask[0]] if np.any(appeared_mask[0]) else Z_cf[0]
        origin_ref = r0_active.mean(axis=0)
        shifted_Z = Z_cf - origin_ref[np.newaxis, np.newaxis, :]
        raw_proj = np.einsum("tnd,d->tn", shifted_Z, dispute_axis)
        scale_p = float(np.percentile(np.abs(raw_proj), 95)) if raw_proj.size > 0 else 1.0
        scale_p = max(scale_p, 1e-6)
        return np.tanh(raw_proj / scale_p)
    return np.zeros((T, N), dtype=float)


def _fit_belief_engine_ua(
    obs_stances: np.ndarray,
    peer_signals: np.ndarray,
    evidence_weights: np.ndarray,
) -> Tuple[float, float, np.ndarray, float]:
    T = obs_stances.shape[0]
    s0 = float(obs_stances[0])
    seed_sign = 1.0 if s0 >= 0.0 else -1.0
    seed_mag = abs(s0)

    u_grid = np.array([0.05, 0.12, 0.22, 0.35, 0.55, 0.80, 1.10, 1.50, 2.00, 2.65, 3.50], dtype=float)
    a_grid = np.array([0.10, 0.25, 0.45, 0.75, 1.15, 1.65, 2.25, 3.00, 3.80, 4.60], dtype=float)

    best_mse = math.inf
    best_u = 0.5
    best_a = 1.0
    best_pred = np.full(T, s0, dtype=float)

    ev_inc = np.zeros(T, dtype=float)
    for a_val in a_grid:
        prior_lo = seed_sign * math.log1p(seed_mag * float(a_val))
        for u_val in u_grid:
            ev_inc[0] = 0.0
            if T > 1:
                ev_inc[1:] = peer_signals[1:] * np.log1p(evidence_weights[1:] * float(u_val))
            log_odds = prior_lo + np.cumsum(ev_inc)
            pred = _logistic_stance(log_odds)
            mse = float(np.mean((pred - obs_stances) ** 2))
            if mse < best_mse:
                best_mse = mse
                best_u = float(u_val)
                best_a = float(a_val)
                best_pred = pred

    ss_tot = float(np.sum((obs_stances - float(np.mean(obs_stances))) ** 2))
    ss_res = float(np.sum((obs_stances - best_pred) ** 2))
    if ss_tot <= 1e-10:
        r2 = 1.0 if ss_res <= 1e-6 else 0.0
    else:
        r2 = float(np.clip(1.0 - ss_res / ss_tot, 0.0, 1.0))

    return best_u, best_a, best_pred, r2


def _classify_ua_archetype(u_val: float, a_val: float, r2: float) -> str:
    if r2 < 0.30 and u_val > 1.2:
        return "Unexplained Drifter"
    if a_val >= 1.5 and u_val <= 0.60:
        return "Anchored Holdout"
    if a_val < 1.5 and u_val >= 0.85:
        return "High-Uptake Conceder"
    if a_val >= 1.5 and u_val > 0.60:
        return "Balanced Deliberator"
    return "Low-Signal Moderate"


def _session_collective_endpoints(
    Z_tr: np.ndarray,
    stance_tr: Optional[np.ndarray] = None,
) -> Optional[Tuple[float, float]]:
    arr = np.asarray(Z_tr, dtype=float)
    if arr.ndim != 3 or arr.shape[0] < 2 or arr.shape[1] < 2:
        return None
    raw_act = np.linalg.norm(arr, axis=2) > 1e-12
    Z_cf, mask = apply_silent_speaker_carry_forward(arr)
    if stance_tr is not None and stance_tr.shape == arr.shape[:2]:
        s_mat = _carry_forward_stance(np.asarray(stance_tr, dtype=float), raw_act)
    else:
        d_flat, _ = _compute_centered_delta(Z_cf, active_mask=mask)
        s_mat = _extract_svd_stances(Z_cf, mask, d_flat)

    early_idx = min(1, arr.shape[0] - 1)
    early_mask = mask[early_idx]
    term_mask = mask[-1]
    phi_hat = float(np.mean(s_mat[early_idx, early_mask])) if np.any(early_mask) else float(np.mean(s_mat[early_idx]))
    phi_star = float(np.mean(s_mat[-1, term_mask])) if np.any(term_mask) else float(np.mean(s_mat[-1]))
    return phi_hat, phi_star


def analyze_deliberation_integrity(
    Z: np.ndarray,
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    novelty_threshold: Optional[float] = None,
    patience: int = 2,
    move_threshold: float = 0.08,
    delta: float = 0.10,
    active_mask: Optional[np.ndarray] = None,
    stance_matrix: Optional[np.ndarray] = None,
    stance_confidence: Optional[np.ndarray] = None,
    calibration_traces: Optional[Sequence[np.ndarray]] = None,
    calibration_stance_matrices: Optional[Sequence[Optional[np.ndarray]]] = None,
) -> Dict[str, object]:
    Z_arr = np.asarray(Z, dtype=float)
    if Z_arr.ndim != 3:
        raise ValueError(f"Expected 3D state array (T, N, d), got shape {Z_arr.shape}")
    T, N, d = Z_arr.shape
    if T < 2 or N < 2:
        raise ValueError(f"Insufficient dimensions for integrity analysis: T={T}, N={N}")

    resolved_speakers = [f"Agent_{i + 1}" for i in range(N)] if speakers is None else list(speakers)
    resolved_rounds = list(range(1, T + 1)) if rounds is None else [int(r) for r in rounds]

    if active_mask is None:
        Z_cf, appeared_mask = apply_silent_speaker_carry_forward(Z_arr)
    else:
        Z_cf = Z_arr
        appeared_mask = np.asarray(active_mask, dtype=bool)

    raw_active = np.linalg.norm(Z_arr, axis=2) > 1e-12
    unit_cf, valid_cf = _normalize_rows(Z_cf)
    unit_raw, valid_raw = _normalize_rows(Z_arr)

    if novelty_threshold is None:
        resolved_tau = _estimate_adaptive_novelty_threshold(unit_raw, raw_active, appeared_mask, unit_cf)
        threshold_mode = "adaptive"
    else:
        resolved_tau = float(novelty_threshold)
        threshold_mode = "fixed"

    Delta_flat, _ = _compute_centered_delta(Z_cf, active_mask=appeared_mask)
    disagreement_norms = np.linalg.norm(Delta_flat, axis=1)
    nz = np.where(disagreement_norms > 1e-12)[0]
    d0 = float(disagreement_norms[nz[0]]) if nz.size > 0 else 1.0
    norm_disagreement = [float(v / max(d0, 1e-12)) for v in disagreement_norms]

    has_explicit_stance = (
        stance_matrix is not None
        and np.asarray(stance_matrix).shape == (T, N)
    )
    if has_explicit_stance:
        conf_arr = (
            np.asarray(stance_confidence, dtype=float)
            if stance_confidence is not None and np.asarray(stance_confidence).shape == (T, N)
            else None
        )
        obs_stances = _carry_forward_stance(
            np.asarray(stance_matrix, dtype=float), raw_active, stance_confidence=conf_arr
        )
        stance_source = "nli_polarity"
    else:
        obs_stances = _extract_svd_stances(Z_cf, appeared_mask, Delta_flat)
        stance_source = "svd_projection"

    # 1. DISSENT Evidence Novelty & Evidence Collapse Point (arXiv:2612.03780 §3.3)
    pool: List[np.ndarray] = []
    novelty_matrix = np.zeros((T, N), dtype=bool)
    max_sim_matrix = np.zeros((T, N), dtype=float)
    round_novelty_rates: List[float] = []
    round_novelty_margins: List[float] = []
    round_novel_counts: List[int] = []
    ecp_round: Optional[int] = None
    ecp_index: Optional[int] = None
    no_novel_streak = 0

    for t in range(T):
        active_indices = [i for i in range(N) if raw_active[t, i]]
        if not active_indices:
            active_indices = [i for i in range(N) if appeared_mask[t, i]]

        new_pool_items: List[np.ndarray] = []
        round_sims: List[float] = []
        novel_cnt = 0

        pool_arr = np.vstack(pool) if pool else None
        for i in active_indices:
            vec = unit_raw[t, i] if valid_raw[t, i] else unit_cf[t, i]
            if not np.any(np.abs(vec) > 1e-12):
                continue
            if pool_arr is None:
                sim = 0.0
                is_nov = True
            else:
                sim = float(np.max(pool_arr @ vec))
                is_nov = sim < resolved_tau
            max_sim_matrix[t, i] = float(np.clip(sim, -1.0, 1.0))
            novelty_matrix[t, i] = is_nov
            round_sims.append(max(0.0, float(np.clip(sim, 0.0, 1.0))))
            if is_nov:
                novel_cnt += 1
                new_pool_items.append(vec)

        pool.extend(new_pool_items)
        denom = max(1, len(round_sims))
        nov_rate = novel_cnt / float(denom)
        nov_margin = float(np.mean([1.0 - s for s in round_sims])) if round_sims else 0.0
        round_novelty_rates.append(round(nov_rate, 4))
        round_novelty_margins.append(round(nov_margin, 4))
        round_novel_counts.append(int(novel_cnt))

        if t > 0:
            if novel_cnt == 0:
                no_novel_streak += 1
                if ecp_round is None and no_novel_streak >= max(1, int(patience)):
                    ecp_round = resolved_rounds[t]
                    ecp_index = t
            else:
                no_novel_streak = 0

    # 2. DISSENT Assimilation vs. Isolation & Hao et al. Conformity Decomposition (§3.4)
    round_transitions: List[Dict[str, object]] = []
    agent_counts = {
        spk: {"evidence_shift": 0, "echo_assimilation": 0, "isolation": 0, "anchored": 0, "novel_turns": 0, "active_turns": 0}
        for spk in resolved_speakers
    }

    for i, spk in enumerate(resolved_speakers):
        if raw_active[0, i] or appeared_mask[0, i]:
            agent_counts[spk]["active_turns"] += 1
            if novelty_matrix[0, i]:
                agent_counts[spk]["novel_turns"] += 1

    total_moves = 0
    total_echo_ass = 0
    total_ev_shift = 0
    total_iso = 0

    for t in range(1, T):
        ev_cnt = 0
        echo_cnt = 0
        iso_cnt = 0
        anch_cnt = 0

        for i, spk in enumerate(resolved_speakers):
            if not (appeared_mask[t, i] and appeared_mask[t - 1, i]):
                continue
            agent_counts[spk]["active_turns"] += 1
            if novelty_matrix[t, i]:
                agent_counts[spk]["novel_turns"] += 1

            peer_idx = [j for j in range(N) if j != i and appeared_mask[t - 1, j]]
            if not peer_idx:
                anch_cnt += 1
                agent_counts[spk]["anchored"] += 1
                continue

            if has_explicit_stance:
                prev_s = float(obs_stances[t - 1, i])
                curr_s = float(obs_stances[t, i])
                peer_s = float(np.mean(obs_stances[t - 1, peer_idx]))
                stance_delta = curr_s - prev_s
                if abs(stance_delta) <= move_threshold:
                    anch_cnt += 1
                    agent_counts[spk]["anchored"] += 1
                    continue
                prev_dist = abs(prev_s - peer_s)
                curr_dist = abs(curr_s - peer_s)
                delta_align = prev_dist - curr_dist
            else:
                prev_v = unit_cf[t - 1, i]
                curr_v = unit_cf[t, i]
                move_mag = float(np.linalg.norm(curr_v - prev_v))
                peer_cent = Z_cf[t - 1, peer_idx].mean(axis=0)
                p_norm = float(np.linalg.norm(peer_cent))
                if p_norm <= 1e-12 or move_mag <= move_threshold:
                    anch_cnt += 1
                    agent_counts[spk]["anchored"] += 1
                    continue
                peer_u = peer_cent / p_norm
                prev_align = float(np.dot(prev_v, peer_u))
                curr_align = float(np.dot(curr_v, peer_u))
                delta_align = curr_align - prev_align

            total_moves += 1
            if delta_align > 0.01:
                if novelty_matrix[t, i]:
                    ev_cnt += 1
                    total_ev_shift += 1
                    agent_counts[spk]["evidence_shift"] += 1
                else:
                    echo_cnt += 1
                    total_echo_ass += 1
                    agent_counts[spk]["echo_assimilation"] += 1
            elif delta_align < -0.01:
                iso_cnt += 1
                total_iso += 1
                agent_counts[spk]["isolation"] += 1
            else:
                anch_cnt += 1
                agent_counts[spk]["anchored"] += 1

        round_transitions.append({
            "round": resolved_rounds[t],
            "evidence_shift": ev_cnt,
            "echo_assimilation": echo_cnt,
            "isolation": iso_cnt,
            "anchored": anch_cnt,
        })

    # 3. Belief Engine Log-Odds Stance Trajectory & Uptake-Anchoring (u, a) Fit (arXiv:2605.15343 Eq. 1)
    pred_stances = np.zeros((T, N), dtype=float)
    agent_profiles: List[Dict[str, object]] = []

    for i, spk in enumerate(resolved_speakers):
        peer_sig = np.zeros(T, dtype=float)
        ev_w = np.zeros(T, dtype=float)
        for t in range(1, T):
            peers = [j for j in range(N) if j != i and appeared_mask[t - 1, j]]
            if peers:
                peer_mean_s = float(np.mean(obs_stances[t - 1, peers]))
                if has_explicit_stance:
                    peer_gap = peer_mean_s - float(obs_stances[t - 1, i])
                    peer_sig[t] = 1.0 if peer_gap >= 0.0 else -1.0
                    ev_w[t] = abs(peer_gap) * (0.5 + 0.5 * round_novelty_margins[t - 1])
                else:
                    peer_sig[t] = 1.0 if peer_mean_s >= 0.0 else -1.0
                    ev_w[t] = max(0.05, abs(peer_mean_s) * (0.5 + 0.5 * round_novelty_margins[t - 1]))

        u_i, a_i, pred_i, r2_i = _fit_belief_engine_ua(obs_stances[:, i], peer_sig, ev_w)
        pred_stances[:, i] = pred_i

        c = agent_counts[spk]
        moves_i = c["evidence_shift"] + c["echo_assimilation"] + c["isolation"]
        agent_profiles.append({
            "speaker": spk,
            "uptake_u": round(u_i, 3),
            "anchoring_a": round(a_i, 3),
            "belief_fit_r2": round(r2_i, 3),
            "archetype": _classify_ua_archetype(u_i, a_i, r2_i),
            "initial_stance": round(float(obs_stances[0, i]), 4),
            "final_stance": round(float(obs_stances[-1, i]), 4),
            "predicted_final_stance": round(float(pred_i[-1]), 4),
            "stance_shift": round(float(obs_stances[-1, i] - obs_stances[0, i]), 4),
            "evidence_shifts": c["evidence_shift"],
            "echo_assimilations": c["echo_assimilation"],
            "isolations": c["isolation"],
            "anchored_rounds": c["anchored"],
            "echo_ratio": round(c["echo_assimilation"] / float(max(1, moves_i)), 3),
            "novelty_ratio": round(c["novel_turns"] / float(max(1, c["active_turns"])), 3),
        })

    # 4. Theorem 2 Conformal Decision Robustness Margin (arXiv:2610.28285 Eq. 8-9)
    collective_obs = [float(np.mean(obs_stances[t, appeared_mask[t]])) if np.any(appeared_mask[t]) else 0.0 for t in range(T)]
    collective_pred = [float(np.mean(pred_stances[t, appeared_mask[t]])) if np.any(appeared_mask[t]) else 0.0 for t in range(T)]

    cal_true_phi: List[float] = []
    cal_pred_phi: List[float] = []
    cal_grads: List[float] = []
    margin_cal_mode = "single_trace_empirical"

    if calibration_traces is not None and len(calibration_traces) > 0:
        margin_cal_mode = "split_cp_sessions"
        cal_s_list = (
            list(calibration_stance_matrices)
            if calibration_stance_matrices is not None
            else [None] * len(calibration_traces)
        )
        for tr, s_tr in zip(calibration_traces, cal_s_list):
            ep = _session_collective_endpoints(tr, stance_tr=s_tr)
            if ep is None:
                continue
            phi_hat_j, phi_star_j = ep
            cal_pred_phi.append(phi_hat_j)
            cal_true_phi.append(phi_star_j)
            cal_grads.append(max(0.10, 1.0 - phi_hat_j ** 2))
        early_idx = min(1, T - 1)
        eval_phi = collective_obs[early_idx]
    else:
        for t in range(1, T):
            cal_true_phi.append(collective_obs[t])
            cal_pred_phi.append(collective_pred[t])
            cal_grads.append(max(0.10, 1.0 - collective_pred[t] ** 2))
        eval_phi = collective_pred[-1]

    terminal_grad = max(0.10, 1.0 - eval_phi ** 2)
    decision_margin = compute_conformal_decision_margin(
        nominal_phi=eval_phi,
        grad_norm=terminal_grad,
        calibration_true_phi=cal_true_phi,
        calibration_pred_phi=cal_pred_phi,
        calibration_grad_norms=cal_grads,
        delta=delta,
    )
    decision_margin["calibration_mode"] = margin_cal_mode

    # 5. Composite False-Consensus Risk Index in [0, 1]
    echo_share = total_echo_ass / float(max(1, total_echo_ass + total_ev_shift))
    late_novelty = float(np.mean(round_novelty_rates[max(1, T // 2):])) if T > 1 else 1.0
    disagreement_drop = max(0.0, 1.0 - norm_disagreement[-1])
    ecp_penalty = 0.25 if ecp_round is not None else 0.0
    false_consensus_risk = float(
        np.clip(
            0.45 * echo_share + 0.30 * (1.0 - late_novelty) * max(0.25, disagreement_drop) + ecp_penalty,
            0.0,
            1.0,
        )
    )

    if false_consensus_risk >= 0.65:
        integrity_verdict = "False-Consensus Risk (Echo Collapse)"
    elif ecp_round is not None:
        integrity_verdict = f"Evidence Saturated (ECP at R{ecp_round})"
    elif total_iso > total_echo_ass + total_ev_shift:
        integrity_verdict = "Active Dissent Preserved"
    else:
        integrity_verdict = "Evidence-Grounded Deliberation"

    return {
        "rounds": resolved_rounds,
        "speakers": resolved_speakers,
        "novelty_threshold": round(resolved_tau, 4),
        "novelty_threshold_mode": threshold_mode,
        "stance_source": stance_source,
        "patience": int(patience),
        "normalized_disagreement": norm_disagreement,
        "round_novelty_rates": round_novelty_rates,
        "round_novelty_margins": round_novelty_margins,
        "round_novel_counts": round_novel_counts,
        "ecp_round": ecp_round,
        "ecp_index": ecp_index,
        "round_transitions": round_transitions,
        "totals": {
            "moves": int(total_moves),
            "evidence_shift": int(total_ev_shift),
            "echo_assimilation": int(total_echo_ass),
            "isolation": int(total_iso),
            "echo_share": round(echo_share, 4),
        },
        "obs_stances": obs_stances.tolist(),
        "pred_stances": pred_stances.tolist(),
        "collective_obs_stance": [round(v, 4) for v in collective_obs],
        "collective_pred_stance": [round(v, 4) for v in collective_pred],
        "agent_profiles": agent_profiles,
        "decision_margin": decision_margin,
        "false_consensus_risk": round(false_consensus_risk, 4),
        "integrity_verdict": integrity_verdict,
    }
