from __future__ import annotations

import math
import re
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.optimize import nnls

from klens.models import TranscriptTurn
from klens.spectral import (
    _compute_centered_delta,
    apply_silent_speaker_carry_forward,
    classify_geometric_triad,
    cluster_factions,
    compute_effective_channels_k_star,
)

_PROCEDURAL_PATTERNS = re.compile(
    r"\b("
    r"thank you|counsel|yield|next question|move on|breakout room|time is up|"
    r"we will now|let us proceed|mr\.|mrs\.|justice\s+\w+\?|governor\s+\w+|"
    r"president\s+\w+|moderator|panelist|summarize|final remarks|call the roll|"
    r"vote only|adjourn|floor is yours|two minutes|rebuttal"
    r")\b",
    re.IGNORECASE,
)


def _unit_vec(v: np.ndarray) -> Tuple[np.ndarray, float]:
    n = float(np.linalg.norm(v))
    if n <= 1e-12:
        return np.zeros_like(v, dtype=float), 0.0
    return v / n, n


def _effective_rank_from_rows(X: np.ndarray) -> float:
    if X.ndim != 2 or X.shape[0] <= 1 or X.shape[1] == 0:
        return 1.0
    norms = np.linalg.norm(X, axis=1, keepdims=True)
    valid = norms[:, 0] > 1e-12
    if int(np.sum(valid)) <= 1:
        return 1.0
    U = X[valid] / norms[valid]
    G = U @ U.T
    eigvals = np.maximum(0.0, np.linalg.eigvalsh(G))
    s1 = float(np.sum(eigvals))
    s2 = float(np.sum(eigvals ** 2))
    if s2 <= 1e-12:
        return 1.0
    return float(np.clip((s1 ** 2) / s2, 1.0, float(U.shape[0])))


def _subspace_basis(X: np.ndarray, rank: int = 2) -> Optional[np.ndarray]:
    if X.ndim != 2 or X.shape[0] < 1 or X.shape[1] < 1:
        return None
    if float(np.linalg.norm(X)) <= 1e-12:
        return None
    _, s, Vt = np.linalg.svd(X, full_matrices=False)
    keep = s > max(1e-10, 1e-6 * float(s[0]))
    k = min(rank, int(np.sum(keep)))
    if k <= 0:
        return None
    return Vt[:k].T


def _grassmann_principal_angle_deg(Q1: Optional[np.ndarray], Q2: Optional[np.ndarray]) -> Tuple[float, Optional[np.ndarray]]:
    if Q1 is None or Q2 is None:
        return 0.0, None
    M = Q1.T @ Q2
    svals = np.linalg.svd(M, compute_uv=False)
    if svals.size == 0:
        return 0.0, None
    min_sv = float(np.clip(svals[-1], 0.0, 1.0))
    angle_deg = float(math.degrees(math.acos(min_sv)))

    # Extract the novel direction in Q2 orthogonal to Q1
    perp = Q2 - Q1 @ (Q1.T @ Q2)
    perp_norms = np.linalg.norm(perp, axis=0)
    if perp_norms.size == 0 or float(np.max(perp_norms)) <= 1e-9:
        return angle_deg, None
    best_col = int(np.argmax(perp_norms))
    new_dir = perp[:, best_col] / float(perp_norms[best_col])
    return angle_deg, new_dir


def _compute_procedural_scores(
    Z_cf: np.ndarray,
    appeared_mask: np.ndarray,
    spoken_mask: np.ndarray,
    speakers: Sequence[str],
    records: Optional[Sequence[TranscriptTurn]] = None,
) -> Dict[str, float]:
    T, N, d = Z_cf.shape
    scores: Dict[str, float] = {}

    # Geometric component: low projection onto the top-k substantive subspace across all active turns
    active_vecs = Z_cf[spoken_mask] if np.any(spoken_mask) else Z_cf[appeared_mask]
    Q_sub = _subspace_basis(active_vecs, rank=min(3, max(1, N - 1), d)) if active_vecs.size > 0 else None

    sub_energy = np.zeros(N, dtype=float)
    for i in range(N):
        act_t = np.where(spoken_mask[:, i])[0]
        if len(act_t) == 0:
            act_t = np.where(appeared_mask[:, i])[0]
        if len(act_t) == 0 or Q_sub is None:
            sub_energy[i] = 0.0
            continue
        vecs = Z_cf[act_t, i]
        norms = np.linalg.norm(vecs, axis=1)
        valid = norms > 1e-12
        if not np.any(valid):
            sub_energy[i] = 0.0
            continue
        proj = vecs[valid] @ Q_sub
        ratios = np.linalg.norm(proj, axis=1) / norms[valid]
        sub_energy[i] = float(np.mean(ratios))

    med_energy = float(np.median(sub_energy)) if N > 0 else 0.5

    # Optional text telemetry (short utterances, question/procedural cues, broad round presence)
    text_by_spk: Dict[str, List[str]] = {s: [] for s in speakers}
    if records:
        spk_set = set(speakers)
        for rec in records:
            if rec.speaker in spk_set and str(rec.text).strip():
                text_by_spk[rec.speaker].append(str(rec.text).strip())

    all_word_lens = [
        len(tx.split()) for tx_list in text_by_spk.values() for tx in tx_list
    ]
    med_words = float(np.median(all_word_lens)) if all_word_lens else 0.0

    for i, spk in enumerate(speakers):
        geom_low = float(np.clip((med_energy - sub_energy[i]) / max(med_energy, 0.25), 0.0, 1.0))
        tx_list = text_by_spk[spk]
        if tx_list and med_words > 0.0:
            word_lens = [len(t.split()) for t in tx_list]
            spk_med_w = float(np.median(word_lens))
            shortness = float(np.clip(1.0 - spk_med_w / max(med_words, 1.0), 0.0, 1.0))
            very_short_frac = float(np.mean([w <= 14 for w in word_lens]))
            proc_hits = sum(1 for t in tx_list if _PROCEDURAL_PATTERNS.search(t))
            q_hits = sum(1 for t in tx_list if t.rstrip().endswith("?"))
            cue_rate = float(np.clip((proc_hits + 0.45 * q_hits) / float(len(tx_list)), 0.0, 1.0))
            raw = 0.42 * cue_rate + 0.23 * shortness + 0.15 * very_short_frac + 0.20 * geom_low
        else:
            raw = 0.70 * geom_low if sub_energy[i] < 0.45 * max(med_energy, 1e-6) else 0.25 * geom_low
        scores[spk] = round(float(np.clip(raw, 0.0, 1.0)), 4)

    return scores


def analyze_geometric_relationships(
    Z: np.ndarray,
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    records: Optional[Sequence[TranscriptTurn]] = None,
    active_mask: Optional[np.ndarray] = None,
    spoken_mask: Optional[np.ndarray] = None,
    seed: int = 42,
) -> Dict[str, object]:
    Z_arr = np.asarray(Z, dtype=float)
    if Z_arr.ndim != 3:
        raise ValueError(f"Expected 3D state array (T, N, d), got shape {Z_arr.shape}")
    T, N, d = Z_arr.shape
    if T < 2 or N < 2:
        raise ValueError(f"Insufficient dimensions for geometric analysis: T={T}, N={N} (need >= 2).")

    resolved_speakers = [f"Agent_{i + 1}" for i in range(N)] if speakers is None else list(speakers)
    resolved_rounds = list(range(1, T + 1)) if rounds is None else [int(r) for r in rounds]

    raw_spoken = np.linalg.norm(Z_arr, axis=2) > 1e-12
    resolved_spoken = np.asarray(spoken_mask, dtype=bool) if spoken_mask is not None else raw_spoken

    if active_mask is None:
        Z_cf, appeared_mask = apply_silent_speaker_carry_forward(Z_arr, spoken_mask=resolved_spoken)
    else:
        Z_cf = Z_arr
        appeared_mask = np.asarray(active_mask, dtype=bool)

    Delta_flat, Z_mean = _compute_centered_delta(Z_cf, active_mask=appeared_mask)
    Delta_3d = Delta_flat.reshape(T, N, d)

    triad_roles, contrarian_detected = classify_geometric_triad(
        Z=Z_cf,
        speakers=resolved_speakers,
        seed=seed,
        active_mask=appeared_mask,
    )

    # 1. Procedural Facilitator vs. Substantive Orthogonal
    proc_scores = _compute_procedural_scores(
        Z_cf=Z_cf,
        appeared_mask=appeared_mask,
        spoken_mask=resolved_spoken,
        speakers=resolved_speakers,
        records=records,
    )
    procedural_facilitators = [s for s, sc in proc_scores.items() if sc >= 0.48]

    # 2. Polytope Topology (Simplex Standoff vs. Bipolar Dipole vs. Collapsed Consensus)
    k_star_by_round = [float(compute_effective_channels_k_star(Z_cf[t])) for t in range(T)]
    terminal_k_star = k_star_by_round[-1]

    term_active = np.where(appeared_mask[-1])[0]
    if len(term_active) < 2:
        term_active = np.arange(N)
    term_states = Z_cf[-1, term_active]
    term_spks = [resolved_speakers[i] for i in term_active]
    factions = cluster_factions(term_states, term_spks, similarity_threshold=0.65)

    spk_to_local = {s: idx for idx, s in enumerate(term_spks)}
    faction_centroids: List[np.ndarray] = []
    for fac in factions:
        idxs = [spk_to_local[m] for m in fac.members if m in spk_to_local]
        if idxs:
            faction_centroids.append(term_states[idxs].mean(axis=0))

    pair_angles_deg: List[float] = []
    if len(faction_centroids) >= 2:
        cent_arr = np.vstack(faction_centroids)
        cent_mean = cent_arr.mean(axis=0, keepdims=True)
        rel_c = cent_arr - cent_mean
        for a in range(len(faction_centroids)):
            ua, na = _unit_vec(rel_c[a])
            if na <= 1e-12:
                continue
            for b in range(a + 1, len(faction_centroids)):
                ub, nb = _unit_vec(rel_c[b])
                if nb <= 1e-12:
                    continue
                ang = float(math.degrees(math.acos(float(np.clip(np.dot(ua, ub), -1.0, 1.0)))))
                pair_angles_deg.append(ang)

    mean_poly_angle = float(np.mean(pair_angles_deg)) if pair_angles_deg else 0.0
    max_poly_angle = float(np.max(pair_angles_deg)) if pair_angles_deg else 0.0
    n_factions = len(faction_centroids)

    if terminal_k_star < 1.60 or n_factions <= 1:
        polytope_label = "Collapsed Consensus"
    elif n_factions == 2 or (terminal_k_star < 2.35 and max_poly_angle >= 145.0):
        polytope_label = "Bipolar Dipole"
    elif n_factions >= 3 and terminal_k_star >= 2.35 and 75.0 <= mean_poly_angle <= 145.0:
        polytope_label = "Simplex Standoff"
    else:
        polytope_label = "Diffuse Multi-Pole"

    # 3. Convex Bridge / Mediator (interior of convex hull between opposing poles)
    bridge_scores: Dict[str, float] = {s: 0.0 for s in resolved_speakers}
    bridge_residuals: Dict[str, float] = {s: 1.0 for s in resolved_speakers}

    # Construct pole matrix from distinct multi-agent poles or top-variance extremal speakers
    pole_vecs: List[np.ndarray] = []
    pole_members: List[set[str]] = []
    for fac, c_vec in zip(factions, faction_centroids):
        if float(np.linalg.norm(c_vec)) > 1e-12:
            pole_vecs.append(c_vec)
            pole_members.append(set(fac.members))

    if len(pole_vecs) >= 2:
        for i, spk in enumerate(resolved_speakers):
            z_i = Z_cf[-1, i] if appeared_mask[-1, i] else Z_cf[:, i].mean(axis=0)
            u_i, n_i = _unit_vec(z_i)
            if n_i <= 1e-12:
                continue
            # Exclude poles consisting solely of speaker i so self-reconstruction is forbidden
            peer_poles = [
                pv for pv, pm in zip(pole_vecs, pole_members)
                if pm != {spk}
            ]
            if len(peer_poles) < 2:
                continue
            P_unit = np.column_stack([_unit_vec(pv)[0] for pv in peer_poles])
            w_nnls, res = nnls(P_unit, u_i)
            w_sum = float(np.sum(w_nnls))
            bridge_residuals[spk] = round(float(np.clip(res, 0.0, 1.0)), 4)
            if w_sum > 1e-9:
                w_norm = w_nnls / w_sum
                # Interiority: 0 when all weight sits on 1 pole, 1 when split evenly across poles
                k_p = len(peer_poles)
                top_w = float(np.max(w_norm))
                interiority = float(np.clip((1.0 - top_w) / max(1e-6, 1.0 - 1.0 / k_p), 0.0, 1.0))
                hull_fit = float(np.clip(1.0 - res, 0.0, 1.0))
                bridge_scores[spk] = round(float(np.clip(hull_fit * interiority * 1.35, 0.0, 1.0)), 4)

    # 4. Grassmannian Frame Rotation (Reframer vs. Ignored Orthogonal) & 5. Wedge / Splitter
    round_rotations: List[Dict[str, object]] = []
    reframer_scores: Dict[str, float] = {s: 0.0 for s in resolved_speakers}
    wedge_scores: Dict[str, float] = {s: 0.0 for s in resolved_speakers}
    sub_rank = min(2, max(1, N - 1), d)

    prev_Q = _subspace_basis(Delta_3d[0, appeared_mask[0]] if np.any(appeared_mask[0]) else Delta_3d[0], rank=sub_rank)
    for t in range(1, T):
        curr_slice = Delta_3d[t, appeared_mask[t]] if np.any(appeared_mask[t]) else Delta_3d[t]
        curr_Q = _subspace_basis(curr_slice, rank=sub_rank)
        angle_deg, new_dir = _grassmann_principal_angle_deg(prev_Q, curr_Q)
        delta_k_star = k_star_by_round[t] - k_star_by_round[t - 1]

        round_reframer = None
        best_ref_align = 0.0
        if new_dir is not None and angle_deg >= 12.0:
            rot_factor = float(np.clip(angle_deg / 60.0, 0.0, 1.0))
            for i, spk in enumerate(resolved_speakers):
                if not appeared_mask[t, i]:
                    continue
                # Speaker who pointed along new_dir at t-1 (precursor) or t (catalyst)
                u_prev, n_prev = _unit_vec(Delta_3d[t - 1, i])
                u_curr, n_curr = _unit_vec(Delta_3d[t, i])
                al_prev = abs(float(np.dot(u_prev, new_dir))) if n_prev > 1e-12 else 0.0
                al_curr = abs(float(np.dot(u_curr, new_dir))) if n_curr > 1e-12 else 0.0
                align = 0.45 * al_prev + 0.55 * al_curr
                sc = rot_factor * align
                if sc > reframer_scores[spk]:
                    reframer_scores[spk] = round(float(np.clip(sc, 0.0, 1.0)), 4)
                if align > best_ref_align:
                    best_ref_align = align
                    round_reframer = spk

        # Wedge detection: speaker move vector splits peers onto opposite sides & lifts K*
        round_wedge = None
        best_wedge_val = 0.0
        if delta_k_star > 0.05:
            k_gain = float(np.clip(delta_k_star / 1.0, 0.0, 1.0))
            for i, spk in enumerate(resolved_speakers):
                if not (appeared_mask[t, i] and appeared_mask[t - 1, i]):
                    continue
                move_i = Z_cf[t, i] - Z_cf[t - 1, i]
                u_m, nm = _unit_vec(move_i)
                if nm <= 1e-6:
                    continue
                peers = [j for j in range(N) if j != i and appeared_mask[t, j]]
                if len(peers) < 2:
                    continue
                proj_curr = np.array([float(np.dot(Delta_3d[t, j], u_m)) for j in peers], dtype=float)
                proj_prev = np.array([float(np.dot(Delta_3d[t - 1, j], u_m)) for j in peers], dtype=float)
                std_gain = max(0.0, float(np.std(proj_curr)) - float(np.std(proj_prev)))
                pos_frac = float(np.mean(proj_curr > 1e-4))
                neg_frac = float(np.mean(proj_curr < -1e-4))
                balance = 4.0 * pos_frac * neg_frac  # 1.0 when split 50/50 onto opposite sides
                w_sc = float(np.clip(k_gain * balance * min(1.0, 2.5 * std_gain + 0.35), 0.0, 1.0))
                if w_sc > wedge_scores[spk]:
                    wedge_scores[spk] = round(w_sc, 4)
                if w_sc > best_wedge_val:
                    best_wedge_val = w_sc
                    round_wedge = spk

        round_rotations.append({
            "round": resolved_rounds[t],
            "principal_angle_deg": round(angle_deg, 2),
            "delta_k_star": round(delta_k_star, 4),
            "k_star": round(k_star_by_round[t], 4),
            "reframer": round_reframer if angle_deg >= 12.0 else None,
            "wedge_splitter": round_wedge if best_wedge_val >= 0.25 else None,
        })
        prev_Q = curr_Q

    # 6. Moving the Goalposts, 7. Overton Shadow, 8. Pendulum, 9. Vortex Angular Momentum, 10. Broken Record vs. Umbrella
    goalpost_scores: Dict[str, float] = {}
    shadow_scores: Dict[str, float] = {}
    pendulum_scores: Dict[str, float] = {}
    vel_parallel_mean: Dict[str, float] = {}
    vel_autocorr_mean: Dict[str, float] = {}
    vortex_agent_scores: Dict[str, float] = {}
    effective_ranks: Dict[str, float] = {}
    breadth_ratios: Dict[str, float] = {}

    # Dominant 2D SVD plane for angular momentum (talking in circles)
    flat_delta = Delta_3d.reshape(T * N, d)
    Q_2d = _subspace_basis(flat_delta, rank=2)

    # Precompute median radial offset across all active turns
    all_offsets = np.linalg.norm(Delta_3d, axis=2)
    valid_offsets = all_offsets[appeared_mask]
    med_offset = float(np.median(valid_offsets)) if valid_offsets.size > 0 else 1.0

    for i, spk in enumerate(resolved_speakers):
        act_t = np.where(appeared_mask[:, i])[0]
        spk_spoken_t = np.where(resolved_spoken[:, i])[0]
        rank_t = spk_spoken_t if len(spk_spoken_t) >= 2 else act_t

        # 10. Broken Record vs. Umbrella (internal effective rank PR_i)
        if len(rank_t) >= 2:
            pr_i = _effective_rank_from_rows(Z_cf[rank_t, i])
            br_i = (pr_i - 1.0) / float(max(1, len(rank_t) - 1))
        else:
            pr_i = 1.0
            br_i = 0.0
        effective_ranks[spk] = round(pr_i, 3)
        breadth_ratios[spk] = round(float(np.clip(br_i, 0.0, 1.0)), 4)

        # Velocities for rounds t = 1..T-1
        vels: List[np.ndarray] = []
        vel_rounds: List[int] = []
        v_par_list: List[float] = []
        gp_events: List[float] = []
        gp_opportunities = 0
        offset_series: List[float] = []

        for t in range(1, T):
            if not (appeared_mask[t, i] and appeared_mask[t - 1, i]):
                continue
            v_i = Z_cf[t, i] - Z_cf[t - 1, i]
            v_grp = Z_mean[t] - Z_mean[t - 1]
            u_vi, n_vi = _unit_vec(v_i)
            u_vg, n_vg = _unit_vec(v_grp)

            offset_series.append(float(all_offsets[t, i]))
            if n_vi > 1e-6:
                vels.append(u_vi)
                vel_rounds.append(t)
                if n_vg > 1e-6:
                    v_par_list.append(float(np.clip(np.dot(u_vi, u_vg), -1.0, 1.0)))

            # Moving the Goalposts: peers approach i while i escapes along same vector
            peers = [j for j in range(N) if j != i and appeared_mask[t, j] and appeared_mask[t - 1, j]]
            if peers:
                p_prev = Z_cf[t - 1, peers].mean(axis=0)
                p_curr = Z_cf[t, peers].mean(axis=0)
                sep_prev = Z_cf[t - 1, i] - p_prev
                sep_curr = Z_cf[t, i] - p_curr
                u_sep, d_prev = _unit_vec(sep_prev)
                d_curr = float(np.linalg.norm(sep_curr))
                if d_prev > 1e-6:
                    v_peers = p_curr - p_prev
                    approach = float(np.dot(v_peers, u_sep))
                    escape = float(np.dot(v_i, u_sep))
                    if approach > 0.03 * d_prev:
                        gp_opportunities += 1
                        if escape > 0.03 * d_prev and d_curr >= 0.90 * d_prev:
                            ratio = min(1.0, escape / max(approach, 1e-6))
                            gp_events.append(ratio)

        # 6. Moving the Goalposts score
        if gp_opportunities > 0 and gp_events:
            gp_sc = float(np.clip((len(gp_events) / float(gp_opportunities)) * float(np.mean(gp_events)), 0.0, 1.0))
        else:
            gp_sc = 0.0
        goalpost_scores[spk] = round(gp_sc, 4)

        # 7. Overton Shadow / Parallel Tracker
        mean_par = float(np.mean(v_par_list)) if v_par_list else 0.0
        vel_parallel_mean[spk] = round(mean_par, 4)
        if offset_series and mean_par > 0.35:
            mean_off = float(np.mean(offset_series))
            cv_off = float(np.std(offset_series)) / max(mean_off, 1e-6)
            off_constancy = float(np.clip(1.0 - cv_off, 0.0, 1.0))
            off_present = 1.0 if mean_off >= 0.55 * max(med_offset, 1e-6) else (mean_off / max(0.55 * med_offset, 1e-6))
            sh_sc = float(np.clip(mean_par * off_constancy * off_present, 0.0, 1.0))
        else:
            sh_sc = 0.0
        shadow_scores[spk] = round(sh_sc, 4)

        # 8. Pendulum / Flip-Flopper (true back-and-forth reversal, correcting for -0.5 unit-sphere baseline)
        autocorrs: List[float] = []
        rev_scores: List[float] = []
        for k in range(1, len(vels)):
            ac = float(np.clip(np.dot(vels[k], vels[k - 1]), -1.0, 1.0))
            autocorrs.append(ac)
            t_curr = vel_rounds[k]
            t_prev = vel_rounds[k - 1]
            if t_curr == t_prev + 1 and t_prev >= 1:
                excess_neg = max(0.0, (-ac - 0.50) / 0.50)
                d_ret = float(np.linalg.norm(Z_cf[t_curr, i] - Z_cf[t_prev - 1, i]))
                d_path = (
                    float(np.linalg.norm(Z_cf[t_curr, i] - Z_cf[t_prev, i]))
                    + float(np.linalg.norm(Z_cf[t_prev, i] - Z_cf[t_prev - 1, i]))
                )
                return_closeness = max(0.0, 1.0 - d_ret / max(d_path, 1e-6))
                rev_scores.append(excess_neg * return_closeness)
        mean_ac = float(np.mean(autocorrs)) if autocorrs else 0.0
        vel_autocorr_mean[spk] = round(mean_ac, 4)
        pendulum_scores[spk] = round(float(np.clip(np.mean(rev_scores) if rev_scores else 0.0, 0.0, 1.0)), 4)

        # 9. Vortex / Angular Momentum in dominant 2D plane
        if Q_2d is not None and Q_2d.shape[1] >= 2 and len(act_t) >= 3:
            pts_2d = Delta_3d[act_t, i] @ Q_2d[:, :2]
            signed_swirls: List[float] = []
            for k in range(1, len(pts_2d)):
                r_vec = pts_2d[k - 1]
                v_vec = pts_2d[k] - pts_2d[k - 1]
                rn = float(np.linalg.norm(r_vec))
                vn = float(np.linalg.norm(v_vec))
                if rn > 1e-6 and vn > 1e-6:
                    cross = float(r_vec[0] * v_vec[1] - r_vec[1] * v_vec[0])
                    signed_swirls.append(cross / (rn * vn))
            # Coherent circulation = |mean signed swirl| (cancels out random jitter!)
            vort_i = abs(float(np.mean(signed_swirls))) if signed_swirls else 0.0
        else:
            vort_i = 0.0
        vortex_agent_scores[spk] = round(float(np.clip(vort_i, 0.0, 1.0)), 4)

    group_vortex_index = round(float(np.mean(list(vortex_agent_scores.values()))) if vortex_agent_scores else 0.0, 4)
    max_rot_deg = max((float(r["principal_angle_deg"]) for r in round_rotations), default=0.0)

    # Assemble per-speaker extended primary role & complete profile
    speaker_profiles: List[Dict[str, object]] = []
    extended_roles: Dict[str, str] = {}

    for spk in resolved_speakers:
        base_triad = triad_roles.get(spk, "Consensus")
        p_sc = proc_scores[spk]
        br_sc = bridge_scores[spk]
        wg_sc = wedge_scores[spk]
        rf_sc = reframer_scores[spk]
        gp_sc = goalpost_scores[spk]
        sh_sc = shadow_scores[spk]
        pd_sc = pendulum_scores[spk]
        vt_sc = vortex_agent_scores[spk]
        pr_i = effective_ranks[spk]
        b_rat = breadth_ratios[spk]

        rank_style = (
            "Broken Record"
            if b_rat < 0.25
            else ("Umbrella Synthesizer" if b_rat >= 0.65 else "Balanced Scope")
        )

        # Priority-ordered role assignment separating facilitators & dynamic behaviors cleanly
        if p_sc >= 0.48:
            ext_role = "Procedural Facilitator"
        elif gp_sc >= 0.55:
            ext_role = "Moving Goalposts"
        elif pd_sc >= 0.45:
            ext_role = "Pendulum"
        elif rf_sc >= 0.55:
            ext_role = "Agenda Reframer"
        elif wg_sc >= 0.50:
            ext_role = "Wedge Splitter"
        elif sh_sc >= 0.60:
            ext_role = "Overton Shadow"
        elif br_sc >= 0.55 and base_triad in {"Consensus", "Outlier"}:
            ext_role = "Convex Bridge"
        elif base_triad == "Orthogonal":
            ext_role = "Substantive Orthogonal"
        elif base_triad == "Contrarian":
            ext_role = "Contrarian (180°)"
        elif base_triad == "Outlier":
            ext_role = "Radial Outlier"
        else:
            ext_role = "Consensus Core"

        extended_roles[spk] = ext_role
        speaker_profiles.append({
            "speaker": spk,
            "triad_role": base_triad,
            "extended_role": ext_role,
            "rank_style": rank_style,
            "procedural_score": p_sc,
            "bridge_score": br_sc,
            "bridge_residual": bridge_residuals[spk],
            "wedge_score": wg_sc,
            "reframer_score": rf_sc,
            "goalpost_score": gp_sc,
            "shadow_score": sh_sc,
            "pendulum_score": pd_sc,
            "vortex_score": vt_sc,
            "velocity_parallelism": vel_parallel_mean[spk],
            "velocity_autocorr": vel_autocorr_mean[spk],
            "effective_rank": pr_i,
            "breadth_ratio": b_rat,
        })

    top_reframer = max(reframer_scores.items(), key=lambda kv: kv[1])
    reframer_detected = top_reframer[0] if top_reframer[1] >= 0.45 else None

    top_bridge = max(bridge_scores.items(), key=lambda kv: kv[1])
    convex_bridge_detected = top_bridge[0] if top_bridge[1] >= 0.45 else None

    top_wedge = max(wedge_scores.items(), key=lambda kv: kv[1])
    wedge_detected = top_wedge[0] if top_wedge[1] >= 0.40 else None

    top_goalpost = max(goalpost_scores.items(), key=lambda kv: kv[1])
    goalpost_detected = top_goalpost[0] if top_goalpost[1] >= 0.50 else None

    return {
        "rounds": resolved_rounds,
        "speakers": resolved_speakers,
        "triad_roles": triad_roles,
        "contrarian_detected": contrarian_detected,
        "extended_roles": extended_roles,
        "procedural_facilitators": procedural_facilitators,
        "reframer_detected": reframer_detected,
        "convex_bridge_detected": convex_bridge_detected,
        "wedge_splitter_detected": wedge_detected,
        "moving_goalposts_detected": goalpost_detected,
        "polytope_topology": {
            "label": polytope_label,
            "faction_count": n_factions,
            "terminal_k_star": round(terminal_k_star, 4),
            "mean_pairwise_angle_deg": round(mean_poly_angle, 2),
            "max_pairwise_angle_deg": round(max_poly_angle, 2),
        },
        "vortex_circulation_index": group_vortex_index,
        "max_frame_rotation_deg": round(max_rot_deg, 2),
        "round_rotations": round_rotations,
        "speaker_profiles": speaker_profiles,
    }
