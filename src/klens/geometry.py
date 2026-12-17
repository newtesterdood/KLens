from __future__ import annotations

import math
import re
from collections import Counter
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.optimize import nnls
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from klens.calibration.descriptors import get_descriptor_tiers
from klens.models import TranscriptTurn
from klens.spectral import (
    _compute_centered_delta,
    apply_silent_speaker_carry_forward,
    classify_geometric_triad,
    cluster_factions,
    compute_effective_channels_k_star,
    compute_multi_cluster_residuals,
    detect_cluster_migrations,
)
from klens.state import InteractionState
from klens.vis_spectrum import _solve_prefix_operator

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


def _smooth_series(values: Sequence[float], window: int = 3) -> List[float]:
    arr = np.asarray(values, dtype=float)
    n = arr.size
    if n == 0 or window <= 1:
        return [float(v) for v in arr]
    half = window // 2
    out: List[float] = []
    for idx in range(n):
        lo = max(0, idx - half)
        hi = min(n, idx + half + 1)
        out.append(float(np.mean(arr[lo:hi])))
    return out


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


def _grassmann_principal_angle_deg(
    Q1: Optional[np.ndarray],
    Q2: Optional[np.ndarray],
) -> Tuple[float, Optional[np.ndarray]]:
    if Q1 is None or Q2 is None:
        return 0.0, None
    M = Q1.T @ Q2
    svals = np.linalg.svd(M, compute_uv=False)
    if svals.size == 0:
        return 0.0, None
    min_sv = float(np.clip(svals[-1], 0.0, 1.0))
    angle_deg = float(math.degrees(math.acos(min_sv)))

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


def _detect_limit_cycle_from_delta(
    Delta_flat: np.ndarray,
    num_rff: int = 100,
    seed: int = 42,
) -> Dict[str, object]:
    T = Delta_flat.shape[0]
    if T < 3:
        return {
            "detected": False,
            "dominant_magnitude": 0.0,
            "period_rounds": None,
            "angle_deg": None,
            "complex_mode_count": 0,
        }

    _, sub_eigs, _ = _solve_prefix_operator(Delta_flat, num_rff=num_rff, seed=seed)
    osc_modes: List[Tuple[float, float, float]] = []
    for ev in sub_eigs:
        im = float(ev.imag)
        if im > 1e-4:
            mag = float(abs(ev))
            arg = abs(float(math.atan2(im, float(ev.real))))
            if arg > 1e-6:
                period = float(2.0 * math.pi / arg)
                osc_modes.append((mag, period, float(math.degrees(arg))))

    if not osc_modes:
        return {
            "detected": False,
            "dominant_magnitude": 0.0,
            "period_rounds": None,
            "angle_deg": None,
            "complex_mode_count": 0,
        }

    osc_modes.sort(key=lambda item: -item[0])
    top_mag, top_period, top_ang = osc_modes[0]
    detected = bool(0.85 <= top_mag <= 1.15 and 2.0 <= top_period <= max(24.0, float(T) * 4.0))
    return {
        "detected": detected,
        "dominant_magnitude": round(top_mag, 4),
        "period_rounds": round(top_period, 2),
        "angle_deg": round(top_ang, 2),
        "complex_mode_count": len(osc_modes),
    }


def _ols_slope(xs: Sequence[float], ys: Sequence[float]) -> float:
    ax = np.asarray(xs, dtype=float)
    ay = np.asarray(ys, dtype=float)
    if ax.size < 2:
        return 0.0
    xm = float(np.mean(ax))
    ym = float(np.mean(ay))
    den = float(np.sum((ax - xm) ** 2))
    if den <= 1e-12:
        return 0.0
    return float(np.sum((ax - xm) * (ay - ym)) / den)


def _within_trace_percentiles(vals: Sequence[float], signed: bool = False) -> List[float]:
    arr = np.abs(np.asarray(vals, dtype=float)) if signed else np.asarray(vals, dtype=float)
    n = arr.size
    if n == 0 or float(np.max(arr)) <= 1e-12:
        return [0.0] * n
    if n == 1:
        return [1.0 if arr[0] > 1e-12 else 0.0]
    if float(np.max(arr) - np.min(arr)) <= 1e-12:
        return [0.0] * n
    out: List[float] = []
    for v in arr:
        less = float(np.sum(arr < v - 1e-12))
        equal = float(np.sum(np.abs(arr - v) <= 1e-12))
        out.append(round(float(np.clip((less + 0.5 * (equal - 1.0)) / float(n - 1), 0.0, 1.0)), 4))
    return out


def _within_trace_mad_z(vals: Sequence[float], signed: bool = False) -> List[float]:
    arr = np.abs(np.asarray(vals, dtype=float)) if signed else np.asarray(vals, dtype=float)
    n = arr.size
    if n < 2:
        return [0.0] * n
    med = float(np.median(arr))
    mad = float(np.median(np.abs(arr - med)))
    if mad > 1e-12:
        scale = mad / 0.6745
    else:
        std = float(np.std(arr))
        if std <= 1e-12:
            return [0.0] * n
        scale = std
    return [round(float((v - med) / scale), 4) for v in arr]


def _compute_round_shuffled_null(
    Z_cf: np.ndarray,
    Delta_3d: np.ndarray,
    all_offsets: np.ndarray,
    resolved_spoken: np.ndarray,
    Q_2d: Optional[np.ndarray],
    norm_denom: float,
    n_shuffles: int = 40,
    seed: int = 42,
) -> Dict[str, object]:
    T, N, _ = Z_cf.shape
    if T < 3 or n_shuffles <= 0:
        return {
            "rv_mean": np.zeros(N, dtype=float),
            "rv_std": np.ones(N, dtype=float),
            "orb_mean": np.zeros(N, dtype=float),
            "orb_std": np.ones(N, dtype=float),
            "vort_mean": np.zeros(N, dtype=float),
            "vort_std": np.ones(N, dtype=float),
            "rot_mean": 0.0,
            "rot_std": 1.0,
            "n_shuffles": 0,
        }

    rng = np.random.RandomState(seed + 1009)
    rv_samples = np.zeros((n_shuffles, N), dtype=float)
    orb_samples = np.zeros((n_shuffles, N), dtype=float)
    vort_samples = np.zeros((n_shuffles, N), dtype=float)
    rot_samples: List[float] = []
    sub_rank = min(2, max(1, N - 1), Z_cf.shape[2])
    rot_limit = min(n_shuffles, 20)

    pts_2d_all = Delta_3d @ Q_2d[:, :2] if (Q_2d is not None and Q_2d.shape[1] >= 2) else None

    for b in range(n_shuffles):
        perm = rng.permutation(T)
        if np.array_equal(perm, np.arange(T)):
            perm = np.roll(perm, 1)

        Z_p = Z_cf[perm]
        D_p = Delta_3d[perm]
        O_p = all_offsets[perm]
        S_p = resolved_spoken[perm]
        P2_p = pts_2d_all[perm] if pts_2d_all is not None else None

        if b < rot_limit:
            prev_Q = _subspace_basis(D_p[0], rank=sub_rank)
            max_ang = 0.0
            for t in range(1, T):
                curr_Q = _subspace_basis(D_p[t], rank=sub_rank)
                ang, _ = _grassmann_principal_angle_deg(prev_Q, curr_Q)
                if ang > max_ang:
                    max_ang = ang
                prev_Q = curr_Q
            rot_samples.append(max_ang)

        for i in range(N):
            sp_ts = np.where(S_p[:, i])[0]
            if len(sp_ts) < 2:
                continue
            dr_steps = [
                float(O_p[sp_ts[k], i] - O_p[sp_ts[k - 1], i]) / float(max(1, sp_ts[k] - sp_ts[k - 1]))
                for k in range(1, len(sp_ts))
            ]
            sm = _smooth_series(dr_steps, window=3)
            rv_samples[b, i] = float(np.mean(sm) / norm_denom) if sm else 0.0

            t_shares: List[float] = []
            t_weights: List[float] = []
            for k in range(1, len(sp_ts)):
                t0, t1 = int(sp_ts[k - 1]), int(sp_ts[k])
                v_i = Z_p[t1, i] - Z_p[t0, i]
                n_vi = float(np.linalg.norm(v_i))
                u_rad, r_prev = _unit_vec(D_p[t0, i])
                if n_vi > 1e-6 and r_prev > 1e-6:
                    vr = float(np.dot(v_i, u_rad))
                    vt = math.sqrt(max(0.0, n_vi * n_vi - vr * vr))
                    t_shares.append(float(np.clip(vt / n_vi, 0.0, 1.0)))
                    t_weights.append(n_vi)
            if t_shares and float(np.sum(t_weights)) > 1e-9:
                orb_samples[b, i] = float(np.average(t_shares, weights=t_weights))

            if P2_p is not None and len(sp_ts) >= 3:
                pts = P2_p[sp_ts, i]
                swirls: List[float] = []
                for k in range(1, len(pts)):
                    r_v = pts[k - 1]
                    v_v = pts[k] - pts[k - 1]
                    rn = float(np.linalg.norm(r_v))
                    vn = float(np.linalg.norm(v_v))
                    if rn > 1e-6 and vn > 1e-6:
                        swirls.append(float(r_v[0] * v_v[1] - r_v[1] * v_v[0]) / (rn * vn))
                vort_samples[b, i] = abs(float(np.mean(swirls))) if swirls else 0.0

    return {
        "rv_mean": np.mean(rv_samples, axis=0),
        "rv_std": np.std(rv_samples, axis=0),
        "orb_mean": np.mean(orb_samples, axis=0),
        "orb_std": np.std(orb_samples, axis=0),
        "vort_mean": np.mean(vort_samples, axis=0),
        "vort_std": np.std(vort_samples, axis=0),
        "rot_mean": float(np.mean(rot_samples)) if rot_samples else 0.0,
        "rot_std": float(np.std(rot_samples)) if rot_samples else 1.0,
        "n_shuffles": n_shuffles,
    }


def _discover_centered_delta_poles(
    Delta_term: np.ndarray,
    term_active: np.ndarray,
    speakers: Sequence[str],
    seed: int = 42,
    min_cosine_silhouette: float = 0.15,
) -> Tuple[List[np.ndarray], List[set[str]], Optional[str]]:
    """Discover multi-member faction poles in centroid-centered Delta space so narrow-cone
    embedding backbones do not collapse opposing factions into a single cosine cluster."""
    n_act = len(term_active)
    if n_act < 4:
        return [], [], "lt_4_speakers"

    td = Delta_term[term_active]
    norms = np.linalg.norm(td, axis=1)
    if float(np.mean(norms)) <= 1e-6:
        return [], [], "faction_collapse"

    U = td / np.maximum(norms[:, np.newaxis], 1e-12)
    best_labels: Optional[np.ndarray] = None
    best_sil = -1.0
    for k in (2, 3):
        if n_act < 2 * k:
            continue
        if len(np.unique(np.round(U, 6), axis=0)) < k:
            continue
        km = KMeans(n_clusters=k, random_state=seed, n_init="auto").fit(U)
        lbls = km.labels_
        if int(np.sum(np.bincount(lbls, minlength=k) >= 2)) < 2:
            continue
        if len(set(lbls)) >= 2 and n_act > len(set(lbls)):
            sil = float(silhouette_score(U, lbls, metric="cosine"))
            if sil > best_sil:
                best_sil = sil
                best_labels = lbls

    if best_labels is None or best_sil < min_cosine_silhouette:
        return [], [], "lt_2_multi_member_factions"

    poles: List[np.ndarray] = []
    pole_members: List[set[str]] = []
    for cid in sorted(set(int(x) for x in best_labels)):
        idxs = [int(term_active[j]) for j, lbl in enumerate(best_labels) if int(lbl) == cid]
        if len(idxs) >= 2:
            poles.append(Delta_term[idxs].mean(axis=0))
            pole_members.append({str(speakers[idx]) for idx in idxs})

    if len(poles) < 2:
        return [], [], "lt_2_multi_member_factions"
    return poles, pole_members, None


def _simplex_convex_bridge_eval(
    peer_delta_poles: Sequence[np.ndarray],
    delta_vec: np.ndarray,
) -> Tuple[float, float]:
    """Affine-invariant simplex projection min_{w>=0, sum(w)=1} ||P_norm w - y_norm||_2."""
    k_p = len(peer_delta_poles)
    if k_p < 2:
        return 0.0, 1.0
    pole_scale = max(float(np.mean([float(np.linalg.norm(p)) for p in peer_delta_poles])), 1e-6)
    P_norm = np.column_stack(peer_delta_poles) / pole_scale
    y_norm = delta_vec / pole_scale
    A = np.vstack([P_norm, np.full((1, k_p), 50.0, dtype=float)])
    b = np.append(y_norm, 50.0)
    w_nnls, _ = nnls(A, b)
    w_sum = float(np.sum(w_nnls))
    if w_sum <= 1e-9:
        return 0.0, 1.0
    w_norm = w_nnls / w_sum
    res = float(np.linalg.norm(P_norm @ w_norm - y_norm))
    interiority = float(np.clip((1.0 - float(np.max(w_norm))) / max(1e-6, 1.0 - 1.0 / k_p), 0.0, 1.0))
    hull_fit = float(np.clip(1.0 - res, 0.0, 1.0))
    score = float(np.clip(hull_fit * interiority * 1.35, 0.0, 1.0))
    return score, float(np.clip(res, 0.0, 1.0))


def analyze_geometric_relationships(
    Z: Optional[np.ndarray] = None,
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    records: Optional[Sequence[TranscriptTurn]] = None,
    active_mask: Optional[np.ndarray] = None,
    spoken_mask: Optional[np.ndarray] = None,
    seed: int = 42,
    threshold_mode: str = "adaptive",
    n_null_shuffles: int = 40,
    state: Optional[InteractionState] = None,
) -> Dict[str, object]:
    if threshold_mode not in {"adaptive", "fixed"}:
        raise ValueError(f"threshold_mode must be 'adaptive' or 'fixed', got {threshold_mode!r}")

    if state is not None:
        Z_cf = state.Z_cf
        T, N, d = Z_cf.shape
        if T < 2 or N < 2:
            raise ValueError(f"Insufficient dimensions for geometric analysis: T={T}, N={N} (need >= 2).")
        resolved_speakers = list(state.speakers) if speakers is None else list(speakers)
        resolved_rounds = list(state.rounds) if rounds is None else [int(r) for r in rounds]
        appeared_mask = np.asarray(state.present_mask, dtype=bool)
        resolved_spoken = np.asarray(state.ego_mask(), dtype=bool)
        Delta_3d, Z_mean = state.room_field()
        Delta_flat = Delta_3d.reshape(T, N * d)
    else:
        if Z is None:
            raise ValueError("Must supply either `Z` or `state`.")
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
        threshold_mode=threshold_mode,
    )

    local_residuals, cluster_assignments, cluster_centroids = compute_multi_cluster_residuals(
        Z=Z_cf,
        seed=seed,
        active_mask=appeared_mask,
    )
    migrations = detect_cluster_migrations(cluster_assignments, resolved_speakers, centroids=cluster_centroids)

    migration_oscillation: Dict[str, float] = {s: 0.0 for s in resolved_speakers}
    for i, spk in enumerate(resolved_speakers):
        seq = [int(cluster_assignments[t, i]) for t in range(T) if appeared_mask[t, i] and cluster_assignments[t, i] >= 0]
        changes = [(a, b) for a, b in zip(seq, seq[1:]) if a != b]
        if len(changes) >= 2:
            osc_hits = sum(1 for (a1, b1), (a2, b2) in zip(changes, changes[1:]) if a2 == b1 and b2 == a1)
            migration_oscillation[spk] = round(float(np.clip(osc_hits / float(max(1, len(changes) - 1)), 0.0, 1.0)), 4)

    proc_scores = _compute_procedural_scores(
        Z_cf=Z_cf,
        appeared_mask=appeared_mask,
        spoken_mask=resolved_spoken,
        speakers=resolved_speakers,
        records=records,
    )
    procedural_facilitators = [s for s, sc in proc_scores.items() if sc >= 0.48]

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

    # Build affine-invariant centered-delta multi-member poles for Convex Bridge so narrow
    # embedding cones do not collapse opposing factions into one cosine cluster.
    cluster_groups: Dict[int, List[int]] = {}
    for i in range(N):
        cid = int(cluster_assignments[-1, i])
        if appeared_mask[-1, i] and cid >= 0:
            cluster_groups.setdefault(cid, []).append(i)

    adaptive_poles: List[Tuple[np.ndarray, set[str]]] = []
    for cid, idxs in sorted(cluster_groups.items()):
        c_vec = Z_cf[-1, idxs].mean(axis=0)
        if float(np.linalg.norm(c_vec)) > 1e-12:
            adaptive_poles.append((c_vec, {resolved_speakers[i] for i in idxs}))

    pole_delta_vecs, pole_members, bridge_na_reason = _discover_centered_delta_poles(
        Delta_3d[-1],
        term_active,
        resolved_speakers,
        seed=seed,
        min_cosine_silhouette=0.15,
    )
    multi_member_count = len(pole_delta_vecs)
    bridge_applicable = multi_member_count >= 2

    bridge_scores: Dict[str, float] = {s: 0.0 for s in resolved_speakers}
    bridge_residuals: Dict[str, float] = {s: 1.0 for s in resolved_speakers}
    bridge_series: Dict[str, List[float]] = {s: [] for s in resolved_speakers}

    if bridge_applicable and len(pole_delta_vecs) >= 2:
        for i, spk in enumerate(resolved_speakers):
            sp_ts_i = np.where(resolved_spoken[:, i])[0]
            peer_poles = [pv for pv, pm in zip(pole_delta_vecs, pole_members) if pm != {spk}]
            if len(peer_poles) < 2 or len(sp_ts_i) < 2:
                bridge_series[spk] = [0.0] * T
                continue
            round_b: List[float] = []
            for t in range(T):
                if not resolved_spoken[t, i]:
                    round_b.append(0.0)
                    continue
                sc_t, _ = _simplex_convex_bridge_eval(peer_poles, Delta_3d[t, i])
                round_b.append(round(sc_t, 4))
            bridge_series[spk] = round_b

            base_b, res = _simplex_convex_bridge_eval(peer_poles, Delta_3d[int(sp_ts_i[-1]), i])
            bridge_residuals[spk] = round(res, 4)
            osc_bonus = 0.15 * migration_oscillation[spk]
            bridge_scores[spk] = round(float(np.clip(base_b + osc_bonus, 0.0, 1.0)), 4)
    else:
        for spk in resolved_speakers:
            bridge_series[spk] = [0.0] * T

    round_rotations: List[Dict[str, object]] = []
    reframer_scores: Dict[str, float] = {s: 0.0 for s in resolved_speakers}
    reframer_series: Dict[str, List[Optional[float]]] = {s: [None] for s in resolved_speakers}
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
                if not resolved_spoken[t, i]:
                    reframer_series[spk].append(None)
                    continue
                u_prev, n_prev = _unit_vec(Delta_3d[t - 1, i])
                u_curr, n_curr = _unit_vec(Delta_3d[t, i])
                al_prev = abs(float(np.dot(u_prev, new_dir))) if n_prev > 1e-12 else 0.0
                al_curr = abs(float(np.dot(u_curr, new_dir))) if n_curr > 1e-12 else 0.0
                align = 0.45 * al_prev + 0.55 * al_curr
                sc = rot_factor * align
                reframer_series[spk].append(round(float(np.clip(sc, 0.0, 1.0)), 4))
                if sc > reframer_scores[spk]:
                    reframer_scores[spk] = round(float(np.clip(sc, 0.0, 1.0)), 4)
                if align > best_ref_align:
                    best_ref_align = align
                    round_reframer = spk
        else:
            for spk in resolved_speakers:
                reframer_series[spk].append(0.0)

        round_wedge = None
        best_wedge_val = 0.0
        if delta_k_star > 0.05:
            k_gain = float(np.clip(delta_k_star / 1.0, 0.0, 1.0))
            for i, spk in enumerate(resolved_speakers):
                if not resolved_spoken[t, i]:
                    continue
                prev_sp_w = np.where(resolved_spoken[:t, i])[0]
                if len(prev_sp_w) == 0:
                    continue
                t_prev_w = int(prev_sp_w[-1])
                move_i = Z_cf[t, i] - Z_cf[t_prev_w, i]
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
                balance = 4.0 * pos_frac * neg_frac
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

    # 6. Centroid path length + per-speaker motion descriptors (Radial Velocity, Path-Length Anchor, Orbiter, Spiral, Satellite, Goalpost, Shadow, Pendulum, Vortex, Rank)
    centroid_steps = [float(np.linalg.norm(Z_mean[t] - Z_mean[t - 1])) for t in range(1, T)]
    centroid_path_length = float(np.sum(centroid_steps))

    all_offsets = np.linalg.norm(Delta_3d, axis=2)
    valid_offsets = all_offsets[appeared_mask]
    mean_disagreement = float(np.mean(valid_offsets)) if valid_offsets.size > 0 else 1.0
    med_offset = float(np.median(valid_offsets)) if valid_offsets.size > 0 else 1.0

    flat_delta = Delta_3d.reshape(T * N, d)
    Q_2d = _subspace_basis(flat_delta, rank=2)

    # Compute per-speaker path length across actual spoken transitions so silent carry-forward
    # speakers cannot artificially register zero path length and masquerade as Anchors.
    speaker_path_lengths: Dict[str, float] = {}
    speaker_spoken_counts: Dict[str, int] = {}
    min_anchor_spoken = max(2, int(math.ceil(0.5 * T)))
    for i, spk in enumerate(resolved_speakers):
        sp_ts = np.where(resolved_spoken[:, i])[0]
        speaker_spoken_counts[spk] = int(len(sp_ts))
        if len(sp_ts) >= 2:
            step_rates = [
                float(np.linalg.norm(Z_cf[sp_ts[k], i] - Z_cf[sp_ts[k - 1], i])) / float(max(1, sp_ts[k] - sp_ts[k - 1]))
                for k in range(1, len(sp_ts))
            ]
            speaker_path_lengths[spk] = float(np.mean(step_rates) * (T - 1))
        else:
            speaker_path_lengths[spk] = 0.0
    active_paths = [
        speaker_path_lengths[s]
        for s in resolved_speakers
        if speaker_spoken_counts[s] >= min_anchor_spoken
    ]
    med_speaker_path = float(np.median(active_paths)) if active_paths else 0.0

    # Precompute faction-level mean residual for Satellite normalization
    faction_res_by_id: Dict[int, List[float]] = {}
    for t in range(T):
        for i in range(N):
            cid = int(cluster_assignments[t, i])
            if appeared_mask[t, i] and cid >= 0:
                faction_res_by_id.setdefault(cid, []).append(float(local_residuals[t, i]))

    speaker_profiles: List[Dict[str, object]] = []
    extended_roles: Dict[str, str] = {}
    layer2_tags_by_speaker: Dict[str, List[str]] = {}
    vortex_vals: List[float] = []
    radial_vel_vals: List[float] = []
    spiral_vals: List[float] = []
    total_gp_opportunities = 0
    pendulum_eligible_speakers = 0
    vortex_eligible_speakers = 0
    motion_eligible_speakers = 0

    for i, spk in enumerate(resolved_speakers):
        act_t = np.where(appeared_mask[:, i])[0]
        spk_spoken_t = np.where(resolved_spoken[:, i])[0]
        rank_t = spk_spoken_t if len(spk_spoken_t) >= 2 else act_t

        # Internal effective rank (Broken Record vs. Umbrella)
        if len(rank_t) >= 2:
            pr_i = _effective_rank_from_rows(Z_cf[rank_t, i])
            br_i = (pr_i - 1.0) / float(max(1, len(rank_t) - 1))
        else:
            pr_i = 1.0
            br_i = 0.0
        pr_i = round(pr_i, 3)
        br_i = round(float(np.clip(br_i, 0.0, 1.0)), 4)

        # Per-round series & motion accumulators
        rad_dist_series = [round(float(all_offsets[t, i]), 4) if appeared_mask[t, i] else None for t in range(T)]
        raw_dr_steps: List[float] = []
        dr_round_map: Dict[int, float] = {}
        tan_shares: List[float] = []
        tan_weights: List[float] = []
        tan_mags: List[float] = []
        tan_series: List[Optional[float]] = [None]
        vels: List[np.ndarray] = []
        vel_rounds: List[int] = []
        v_par_list: List[float] = []
        v_par_series: List[Optional[float]] = [None]
        gp_events: List[float] = []
        gp_series: List[Optional[float]] = [None]
        gp_opportunities = 0
        offset_series: List[float] = []
        vel_prev_rounds: List[int] = []

        for t in range(1, T):
            if not (appeared_mask[t, i] and appeared_mask[t - 1, i]):
                tan_series.append(None)
                v_par_series.append(None)
                gp_series.append(None)
                continue
            if not resolved_spoken[t, i]:
                tan_series.append(None)
                v_par_series.append(None)
                gp_series.append(None)
                continue
            prev_sp = [int(rt) for rt in spk_spoken_t if rt < t]
            if not prev_sp:
                tan_series.append(None)
                v_par_series.append(None)
                gp_series.append(None)
                continue
            t_prev_sp = prev_sp[-1]
            v_i = Z_cf[t, i] - Z_cf[t_prev_sp, i]
            v_grp = Z_mean[t] - Z_mean[t - 1]
            u_vi, n_vi = _unit_vec(v_i)
            u_vg, n_vg = _unit_vec(v_grp)

            dr_t = float(all_offsets[t, i] - all_offsets[t_prev_sp, i]) / float(max(1, t - t_prev_sp))
            raw_dr_steps.append(dr_t)
            dr_round_map[t] = dr_t
            offset_series.append(float(all_offsets[t, i]))

            u_rad, r_prev = _unit_vec(Delta_3d[t_prev_sp, i])
            if n_vi > 1e-6 and r_prev > 1e-6:
                v_rad_comp = float(np.dot(v_i, u_rad))
                v_tan_norm = math.sqrt(max(0.0, n_vi * n_vi - v_rad_comp * v_rad_comp))
                t_share = float(np.clip(v_tan_norm / n_vi, 0.0, 1.0))
                tan_shares.append(t_share)
                tan_weights.append(n_vi)
                tan_mags.append(v_tan_norm)
                tan_series.append(round(t_share, 4))
            else:
                tan_series.append(0.0)

            if n_vi > 1e-6:
                vels.append(u_vi)
                vel_rounds.append(t)
                vel_prev_rounds.append(t_prev_sp)
                if n_vg > 1e-6:
                    vp_t = float(np.clip(np.dot(u_vi, u_vg), -1.0, 1.0))
                    v_par_list.append(vp_t)
                    v_par_series.append(round(vp_t, 4))
                else:
                    v_par_series.append(0.0)
            else:
                v_par_series.append(0.0)

            gp_val_t = 0.0
            peers = [j for j in range(N) if j != i and appeared_mask[t, j] and appeared_mask[t_prev_sp, j]]
            if peers:
                p_prev = Z_cf[t_prev_sp, peers].mean(axis=0)
                p_curr = Z_cf[t, peers].mean(axis=0)
                sep_prev = Z_cf[t_prev_sp, i] - p_prev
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
                            gp_val_t = min(1.0, escape / max(approach, 1e-6))
                            gp_events.append(gp_val_t)
            gp_series.append(round(gp_val_t, 4))

        smoothed_dr = _smooth_series(raw_dr_steps, window=3)
        norm_denom = max(mean_disagreement, 1e-6)
        radial_velocity = float(np.mean(smoothed_dr) / norm_denom) if smoothed_dr else 0.0
        radial_converge_frac = float(np.mean([v < -1e-4 for v in smoothed_dr])) if smoothed_dr else 0.0
        radial_diverge_frac = float(np.mean([v > 1e-4 for v in smoothed_dr])) if smoothed_dr else 0.0
        radial_vel_series: List[Optional[float]] = [None]
        s_idx = 0
        for t in range(1, T):
            if t in dr_round_map:
                radial_vel_series.append(round(smoothed_dr[s_idx] / norm_denom, 4))
                s_idx += 1
            else:
                radial_vel_series.append(None)
        radial_vel_vals.append(radial_velocity)

        spk_path = speaker_path_lengths[spk]
        spk_spoken_cnt = speaker_spoken_counts[spk]
        if centroid_path_length > 1e-5 and spk_spoken_cnt >= min_anchor_spoken:
            anchor_index = float(centroid_path_length / (spk_path + 0.05 * centroid_path_length))
            rel_stillness = float(np.clip(1.0 - spk_path / max(centroid_path_length, med_speaker_path, 1e-6), 0.0, 1.0))
            centroid_motion_gate = float(np.clip(centroid_path_length / max(0.15 * norm_denom, 1e-6), 0.0, 1.0))
            participation_scale = float(np.clip(spk_spoken_cnt / float(T), 0.0, 1.0))
            anchor_score = float(np.clip(rel_stillness * centroid_motion_gate * (0.5 + 0.5 * participation_scale), 0.0, 1.0))
        else:
            anchor_index = 0.0
            anchor_score = 0.0

        if spk_spoken_cnt >= 2 and tan_shares and float(np.sum(tan_weights)) > 1e-9:
            orbiter_raw = float(np.average(tan_shares, weights=tan_weights))
            orbit_rate = float(np.mean(tan_mags) / norm_denom)
            motion_scale = float(np.clip(spk_path / max(0.15 * norm_denom, 1e-6), 0.0, 1.0))
            orbiter_score = float(np.clip(orbiter_raw * motion_scale, 0.0, 1.0))
        else:
            orbiter_score = 0.0
            orbit_rate = 0.0
        spiral_score = float(orbiter_score * radial_velocity)
        spiral_vals.append(spiral_score)

        spk_cids = [int(cluster_assignments[t, i]) for t in spk_spoken_t if cluster_assignments[t, i] >= 0]
        res_series_i = [round(float(local_residuals[t, i]), 4) if resolved_spoken[t, i] else None for t in range(T)]
        if len(spk_cids) >= 2:
            modal_cid, modal_cnt = Counter(spk_cids).most_common(1)[0]
            faction_persistence = modal_cnt / float(len(spk_cids))
            modal_ts = [int(t) for t in spk_spoken_t if int(cluster_assignments[t, i]) == modal_cid]
            modal_res = [float(local_residuals[t, i]) for t in modal_ts]
            fac_pool = faction_res_by_id.get(modal_cid, modal_res)
            fac_mean_res = max(float(np.mean(fac_pool)) if fac_pool else 0.0, 0.05 * norm_denom, 1e-6)
            raw_slope = _ols_slope(modal_ts, modal_res)
            satellite_slope = float(raw_slope / fac_mean_res)
            rel_res_level = float(np.mean(modal_res) / fac_mean_res)
            if faction_persistence >= 0.70 and satellite_slope > 0.0:
                sat_score = float(
                    np.clip(
                        faction_persistence * min(1.0, satellite_slope * 2.5) * min(1.0, max(0.25, rel_res_level)),
                        0.0,
                        1.0,
                    )
                )
            else:
                sat_score = 0.0
        else:
            faction_persistence = 0.0
            satellite_slope = 0.0
            sat_score = 0.0

        if gp_opportunities > 0 and gp_events:
            gp_sc = float(np.clip((len(gp_events) / float(gp_opportunities)) * float(np.mean(gp_events)), 0.0, 1.0))
        else:
            gp_sc = 0.0

        mean_par = float(np.mean(v_par_list)) if v_par_list else 0.0
        if spk_spoken_cnt >= 2 and offset_series and v_par_list and mean_par > 0.35:
            mean_off = float(np.mean(offset_series))
            cv_off = float(np.std(offset_series)) / max(mean_off, 1e-6)
            off_constancy = float(np.clip(1.0 - cv_off, 0.0, 1.0))
            off_present = 1.0 if mean_off >= 0.55 * max(med_offset, 1e-6) else (mean_off / max(0.55 * med_offset, 1e-6))
            sh_sc = float(np.clip(mean_par * off_constancy * off_present, 0.0, 1.0))
        else:
            sh_sc = 0.0

        autocorrs: List[float] = []
        rev_scores: List[float] = []
        for k in range(1, len(vels)):
            ac = float(np.clip(np.dot(vels[k], vels[k - 1]), -1.0, 1.0))
            autocorrs.append(ac)
            t_curr = vel_rounds[k]
            t_prev = vel_rounds[k - 1]
            t_prev_origin = vel_prev_rounds[k - 1]
            if t_curr == t_prev + 1 and t_prev >= 1:
                excess_neg = max(0.0, (-ac - 0.50) / 0.50)
                d_ret = float(np.linalg.norm(Z_cf[t_curr, i] - Z_cf[t_prev_origin, i]))
                d_path = (
                    float(np.linalg.norm(Z_cf[t_curr, i] - Z_cf[t_prev, i]))
                    + float(np.linalg.norm(Z_cf[t_prev, i] - Z_cf[t_prev_origin, i]))
                )
                return_closeness = max(0.0, 1.0 - d_ret / max(d_path, 1e-6))
                rev_scores.append(excess_neg * return_closeness)
        mean_ac = float(np.mean(autocorrs)) if autocorrs else 0.0
        pd_sc = float(np.clip(np.mean(rev_scores) if rev_scores else 0.0, 0.0, 1.0))

        if Q_2d is not None and Q_2d.shape[1] >= 2 and len(spk_spoken_t) >= 3:
            pts_2d = Delta_3d[spk_spoken_t, i] @ Q_2d[:, :2]
            signed_swirls: List[float] = []
            for k in range(1, len(pts_2d)):
                r_vec = pts_2d[k - 1]
                v_vec = pts_2d[k] - pts_2d[k - 1]
                rn = float(np.linalg.norm(r_vec))
                vn = float(np.linalg.norm(v_vec))
                if rn > 1e-6 and vn > 1e-6:
                    cross = float(r_vec[0] * v_vec[1] - r_vec[1] * v_vec[0])
                    signed_swirls.append(cross / (rn * vn))
            vort_i = abs(float(np.mean(signed_swirls))) if signed_swirls else 0.0
        else:
            vort_i = 0.0
        vort_i = float(np.clip(vort_i, 0.0, 1.0))
        vortex_vals.append(vort_i)

        base_triad = triad_roles.get(spk, "Consensus")
        p_sc = proc_scores[spk]
        br_sc = bridge_scores[spk]
        wg_sc = wedge_scores[spk]
        rf_sc = reframer_scores[spk]

        if len(spk_spoken_t) >= 2:
            motion_eligible_speakers += 1
        if len(spk_spoken_t) >= 3 and Q_2d is not None and Q_2d.shape[1] >= 2:
            vortex_eligible_speakers += 1
        total_gp_opportunities += gp_opportunities
        if any(
            vel_rounds[k] == vel_rounds[k - 1] + 1 and vel_rounds[k - 1] >= 1
            for k in range(1, len(vel_rounds))
        ):
            pendulum_eligible_speakers += 1

        rank_style = (
            "Broken Record"
            if br_i < 0.25
            else ("Umbrella Synthesizer" if br_i >= 0.65 else "Balanced Scope")
        )

        speaker_profiles.append({
            "speaker": spk,
            "triad_role": base_triad,
            "extended_role": "Consensus Core",
            "layer2_tags": [],
            "rank_style": rank_style,
            "spoken_rounds": spk_spoken_cnt,
            "procedural_score": round(p_sc, 4),
            "radial_velocity": round(radial_velocity, 4),
            "radial_converge_frac": round(radial_converge_frac, 4),
            "radial_diverge_frac": round(radial_diverge_frac, 4),
            "anchor_index": round(anchor_index, 4),
            "anchor_score": round(anchor_score, 4),
            "speaker_path_length": round(spk_path, 4),
            "orbiter_score": round(orbiter_score, 4),
            "orbit_rate": round(orbit_rate, 4),
            "spiral_score": round(spiral_score, 4),
            "satellite_score": round(sat_score, 4),
            "satellite_slope": round(satellite_slope, 4),
            "faction_persistence": round(faction_persistence, 4),
            "bridge_score": round(br_sc, 4),
            "bridge_residual": bridge_residuals[spk],
            "bridge_applicable": bridge_applicable,
            "bridge_status": "applicable" if bridge_applicable else "not_applicable",
            "migration_oscillation": migration_oscillation[spk],
            "wedge_score": round(wg_sc, 4),
            "reframer_score": round(rf_sc, 4),
            "goalpost_score": round(gp_sc, 4),
            "shadow_score": round(sh_sc, 4),
            "pendulum_score": round(pd_sc, 4),
            "vortex_score": round(vort_i, 4),
            "velocity_parallelism": round(mean_par, 4),
            "velocity_autocorr": round(mean_ac, 4),
            "effective_rank": pr_i,
            "breadth_ratio": br_i,
            "per_round": {
                "rounds": resolved_rounds,
                "radial_distance": rad_dist_series,
                "radial_velocity": radial_vel_series,
                "tangential_share": tan_series,
                "local_residual": res_series_i,
                "bridge_score": bridge_series[spk],
                "velocity_parallelism": v_par_series,
                "goalpost_event": gp_series,
                "reframer_alignment": reframer_series[spk],
            },
        })

    # Pass 2: Within-trace empirical percentiles, MAD Z-scores, round-shuffled null Z-scores, and mode-aware tagging
    max_rot_deg = max((float(r["principal_angle_deg"]) for r in round_rotations), default=0.0)
    norm_denom_global = max(mean_disagreement, 1e-6)
    null_stats = _compute_round_shuffled_null(
        Z_cf=Z_cf,
        Delta_3d=Delta_3d,
        all_offsets=all_offsets,
        resolved_spoken=resolved_spoken,
        Q_2d=Q_2d,
        norm_denom=norm_denom_global,
        n_shuffles=n_null_shuffles,
        seed=seed,
    )
    frame_rot_null_z = (
        round(float((max_rot_deg - float(null_stats["rot_mean"])) / max(float(null_stats["rot_std"]), 1.0)), 4)
        if int(null_stats["n_shuffles"]) > 0
        else 0.0
    )

    metric_specs = [
        ("procedural_score", False),
        ("radial_velocity", True),
        ("anchor_score", False),
        ("orbiter_score", False),
        ("spiral_score", True),
        ("satellite_score", False),
        ("bridge_score", False),
        ("wedge_score", False),
        ("reframer_score", False),
        ("goalpost_score", False),
        ("shadow_score", False),
        ("pendulum_score", False),
        ("vortex_score", False),
    ]
    pct_table: Dict[str, List[float]] = {}
    mad_table: Dict[str, List[float]] = {}
    for mkey, is_signed in metric_specs:
        col_vals = [float(p[mkey]) for p in speaker_profiles]
        pct_table[mkey] = _within_trace_percentiles(col_vals, signed=is_signed)
        mad_table[mkey] = _within_trace_mad_z(col_vals, signed=is_signed)

    adaptive = threshold_mode == "adaptive"
    procedural_facilitators = []

    for i, prof in enumerate(speaker_profiles):
        spk = str(prof["speaker"])
        base_triad = str(prof["triad_role"])
        p_sc = float(prof["procedural_score"])
        rv = float(prof["radial_velocity"])
        rcf = float(prof["radial_converge_frac"])
        rdf = float(prof["radial_diverge_frac"])
        anc_sc = float(prof["anchor_score"])
        orb_sc = float(prof["orbiter_score"])
        sp_sc = float(prof["spiral_score"])
        sat_sc = float(prof["satellite_score"])
        br_sc = float(prof["bridge_score"])
        wg_sc = float(prof["wedge_score"])
        rf_sc = float(prof["reframer_score"])
        gp_sc = float(prof["goalpost_score"])
        sh_sc = float(prof["shadow_score"])
        pd_sc = float(prof["pendulum_score"])
        vort_i = float(prof["vortex_score"])

        pcts = {mkey: pct_table[mkey][i] for mkey, _ in metric_specs}
        mad_zs = {mkey: mad_table[mkey][i] for mkey, _ in metric_specs}
        if int(null_stats["n_shuffles"]) > 0:
            rv_z = round(float((rv - float(null_stats["rv_mean"][i])) / max(float(null_stats["rv_std"][i]), 0.02)), 4)
            orb_z = round(float((orb_sc - float(null_stats["orb_mean"][i])) / max(float(null_stats["orb_std"][i]), 0.02)), 4)
            vort_z = round(float((vort_i - float(null_stats["vort_mean"][i])) / max(float(null_stats["vort_std"][i]), 0.03)), 4)
        else:
            rv_z = 0.0
            orb_z = 0.0
            vort_z = 0.0
        null_zs = {
            "radial_velocity": rv_z,
            "orbiter_score": orb_z,
            "vortex_score": vort_z,
        }
        prof["score_percentiles"] = pcts
        prof["mad_z_scores"] = mad_zs
        prof["null_z_scores"] = null_zs

        def _is_top_struct(mkey: str, val: float, fixed_cut: float, emp_floor: float) -> bool:
            if val >= fixed_cut:
                return True
            if not adaptive:
                return False
            return val >= emp_floor and (pcts[mkey] >= 0.85 or mad_zs[mkey] >= 1.5)

        is_proc = _is_top_struct("procedural_score", p_sc, 0.48, 0.36)
        if is_proc:
            procedural_facilitators.append(spk)

        is_conv = (rv <= -0.08 and rcf >= 0.60) or (
            adaptive and rv <= -0.04 and rcf >= 0.55 and rv_z <= -1.65
        )
        is_div = (rv >= 0.08 and rdf >= 0.60) or (
            adaptive and rv >= 0.04 and rdf >= 0.55 and rv_z >= 1.65
        )
        is_anc = _is_top_struct("anchor_score", anc_sc, 0.55, 0.25)
        is_orb = (orb_sc >= 0.80 and abs(rv) <= 0.12 and vort_i >= 0.35) or (
            adaptive and orb_sc >= 0.65 and abs(rv) <= 0.14 and vort_i >= 0.25 and vort_z >= 1.65
        )
        is_sp_in = orb_sc >= 0.45 and (sp_sc <= -0.06 or (adaptive and sp_sc <= -0.03 and rv_z <= -1.65))
        is_sp_out = orb_sc >= 0.45 and (sp_sc >= 0.06 or (adaptive and sp_sc >= 0.03 and rv_z >= 1.65))
        is_sat = _is_top_struct("satellite_score", sat_sc, 0.45, 0.25)
        is_bridge = bridge_applicable and _is_top_struct("bridge_score", br_sc, 0.50, 0.25)
        is_gp = _is_top_struct("goalpost_score", gp_sc, 0.55, 0.35)
        is_pd = _is_top_struct("pendulum_score", pd_sc, 0.45, 0.30)
        is_rf = (rf_sc >= 0.55) or (
            adaptive and rf_sc >= 0.35 and (pcts["reframer_score"] >= 0.85 or mad_zs["reframer_score"] >= 1.5) and (frame_rot_null_z >= 1.0 or max_rot_deg >= 30.0)
        )
        is_wg = _is_top_struct("wedge_score", wg_sc, 0.50, 0.30)
        is_sh = _is_top_struct("shadow_score", sh_sc, 0.60, 0.40)

        tags: List[str] = []
        if is_proc:
            tags.append("Procedural Facilitator")
        if is_conv:
            tags.append("Converger")
        elif is_div:
            tags.append("Diverger")
        if is_anc:
            tags.append("Anchor")
        if is_orb:
            tags.append("Orbiter")
        if is_sp_in:
            tags.append("Spiral In")
        elif is_sp_out:
            tags.append("Spiral Out")
        if is_sat:
            tags.append("Satellite")
        if is_bridge:
            tags.append("Convex Bridge")
        if is_gp:
            tags.append("Moving Goalposts")
        if is_pd:
            tags.append("Pendulum")
        if is_rf:
            tags.append("Agenda Reframer")
        if is_wg:
            tags.append("Wedge Splitter")
        if is_sh:
            tags.append("Overton Shadow")

        layer2_tags_by_speaker[spk] = tags
        prof["layer2_tags"] = tags

        if is_proc:
            ext_role = "Procedural Facilitator"
        elif is_gp:
            ext_role = "Moving Goalposts"
        elif is_pd:
            ext_role = "Pendulum"
        elif is_anc and base_triad != "Consensus":
            ext_role = "Anchor"
        elif is_rf:
            ext_role = "Agenda Reframer"
        elif is_wg:
            ext_role = "Wedge Splitter"
        elif is_sh:
            ext_role = "Overton Shadow"
        elif is_bridge and base_triad in {"Consensus", "Outlier"}:
            ext_role = "Convex Bridge"
        elif is_sat:
            ext_role = "Satellite"
        elif base_triad == "Orthogonal":
            ext_role = "Substantive Orthogonal"
        elif base_triad == "Contrarian":
            ext_role = "Contrarian (180°)"
        elif base_triad == "Outlier":
            ext_role = "Radial Outlier"
        else:
            ext_role = "Consensus Core"

        extended_roles[spk] = ext_role
        prof["extended_role"] = ext_role

    max_possible_migs = max(1, N * (T - 1))
    migration_rate = len(migrations) / float(max_possible_migs)
    mean_res_by_round = [
        float(np.mean(local_residuals[t, appeared_mask[t]])) if np.any(appeared_mask[t]) else 0.0
        for t in range(T)
    ]
    res_trend = mean_res_by_round[-1] - mean_res_by_round[0]
    within_faction_coherence = float(np.clip(1.0 - mean_res_by_round[-1] / max(mean_disagreement, 1e-6), 0.0, 1.0))
    if n_factions >= 2 or len(adaptive_poles) >= 2:
        mig_stillness = float(np.clip(1.0 - migration_rate * 4.0, 0.0, 1.0))
        contraction_bonus = 0.15 if res_trend <= 1e-4 else 0.0
        shear_score = float(np.clip(mig_stillness * (0.65 * within_faction_coherence + 0.25 + contraction_bonus), 0.0, 1.0))
        shear_detected = bool(len(migrations) == 0 and within_faction_coherence >= 0.45) or bool(shear_score >= 0.72)
    else:
        shear_score = 0.0
        shear_detected = False

    limit_cycle = _detect_limit_cycle_from_delta(Delta_flat, seed=seed)

    group_vortex_index = round(float(np.mean(vortex_vals)) if vortex_vals else 0.0, 4)
    mean_radial_velocity = round(float(np.mean(radial_vel_vals)) if radial_vel_vals else 0.0, 4)
    mean_spiral_score = round(float(np.mean(spiral_vals)) if spiral_vals else 0.0, 4)

    def _pick_detected(tag_name: str, score_key: str, fixed_cut: float) -> Optional[str]:
        if adaptive:
            tagged = [p for p in speaker_profiles if tag_name in p["layer2_tags"]]
            if not tagged:
                return None
            return str(max(tagged, key=lambda p: float(p[score_key]))["speaker"])
        top_p = max(speaker_profiles, key=lambda p: float(p[score_key]))
        if tag_name == "Convex Bridge" and not bridge_applicable:
            return None
        return str(top_p["speaker"]) if float(top_p[score_key]) >= fixed_cut else None

    reframer_detected = _pick_detected("Agenda Reframer", "reframer_score", 0.45)
    convex_bridge_detected = _pick_detected("Convex Bridge", "bridge_score", 0.45)
    wedge_detected = _pick_detected("Wedge Splitter", "wedge_score", 0.40)
    goalpost_detected = _pick_detected("Moving Goalposts", "goalpost_score", 0.50)
    anchor_detected = _pick_detected("Anchor", "anchor_score", 0.55)
    satellite_detected = _pick_detected("Satellite", "satellite_score", 0.45)

    def _app_entry(applicable: bool, reason: Optional[str]) -> Dict[str, object]:
        return {
            "applicable": bool(applicable),
            "status": "applicable" if applicable else "not_applicable",
            "reason": None if applicable else reason,
        }

    max_delta_k = max((float(r["delta_k_star"]) for r in round_rotations), default=0.0)
    motion_ok = motion_eligible_speakers >= 1
    descriptor_applicability: Dict[str, Dict[str, object]] = {
        "procedural_score": _app_entry(True, None),
        "effective_rank": _app_entry(True, None),
        "radial_velocity": _app_entry(motion_ok, "lt_2_spoken_rounds"),
        "anchor_score": _app_entry(centroid_path_length > 1e-5 and motion_ok, "static_centroid_or_lt_2_spoken"),
        "orbiter_score": _app_entry(motion_ok, "lt_2_spoken_rounds"),
        "spiral_score": _app_entry(motion_ok, "lt_2_spoken_rounds"),
        "shadow_score": _app_entry(motion_ok, "lt_2_spoken_rounds"),
        "satellite_score": _app_entry(motion_ok, "lt_2_spoken_rounds"),
        "bridge_score": _app_entry(bridge_applicable, bridge_na_reason),
        "wedge_score": _app_entry(max_delta_k > 0.05, "no_channel_expansion_gt_0.05"),
        "reframer_score": _app_entry(max_rot_deg >= 12.0, "max_frame_rotation_lt_12deg"),
        "pendulum_score": _app_entry(pendulum_eligible_speakers >= 1, "no_consecutive_spoken_velocity_pairs"),
        "vortex_score": _app_entry(vortex_eligible_speakers >= 1, "lt_3_spoken_rounds_or_degenerate_2d_plane"),
        "goalpost_score": _app_entry(total_gp_opportunities > 0, "no_peer_approach_opportunities"),
    }

    return {
        "rounds": resolved_rounds,
        "speakers": resolved_speakers,
        "threshold_mode": threshold_mode,
        "descriptor_applicability": descriptor_applicability,
        "descriptor_tiers": get_descriptor_tiers(),
        "calibration_summary": {
            "threshold_mode": threshold_mode,
            "n_null_shuffles": int(null_stats["n_shuffles"]),
            "null_frame_rotation_mean_deg": round(float(null_stats["rot_mean"]), 2),
            "null_frame_rotation_std_deg": round(float(null_stats["rot_std"]), 2),
            "frame_rotation_null_z": frame_rot_null_z,
        },
        "triad_roles": triad_roles,
        "contrarian_detected": contrarian_detected,
        "extended_roles": extended_roles,
        "layer2_tags": layer2_tags_by_speaker,
        "procedural_facilitators": procedural_facilitators,
        "reframer_detected": reframer_detected,
        "convex_bridge_detected": convex_bridge_detected,
        "bridge_applicable": bridge_applicable,
        "bridge_status": "applicable" if bridge_applicable else "not_applicable",
        "bridge_na_reason": bridge_na_reason,
        "wedge_splitter_detected": wedge_detected,
        "moving_goalposts_detected": goalpost_detected,
        "anchor_detected": anchor_detected,
        "satellite_detected": satellite_detected,
        "centroid_path_length": round(centroid_path_length, 4),
        "mean_radial_velocity": mean_radial_velocity,
        "mean_spiral_score": mean_spiral_score,
        "polytope_topology": {
            "label": polytope_label,
            "faction_count": n_factions,
            "multi_member_faction_count": multi_member_count,
            "terminal_k_star": round(terminal_k_star, 4),
            "mean_pairwise_angle_deg": round(mean_poly_angle, 2),
            "max_pairwise_angle_deg": round(max_poly_angle, 2),
        },
        "shear": {
            "detected": shear_detected,
            "score": round(shear_score, 4),
            "migration_count": len(migrations),
            "migration_rate": round(migration_rate, 4),
            "within_faction_coherence": round(within_faction_coherence, 4),
            "residual_trend": round(res_trend, 4),
        },
        "limit_cycle": limit_cycle,
        "vortex_circulation_index": group_vortex_index,
        "max_frame_rotation_deg": round(max_rot_deg, 2),
        "round_rotations": round_rotations,
        "speaker_profiles": speaker_profiles,
    }
