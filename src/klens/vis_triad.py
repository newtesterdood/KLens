from __future__ import annotations

import math
import os
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

from klens.spectral import (
    apply_silent_speaker_carry_forward,
    classify_geometric_triad,
    compute_koopman_metrics,
    compute_multi_cluster_residuals,
    compute_orthogonal_significance,
    compute_subdominant_mode_loadings,
    lift_state,
    sample_rff_weights,
)

if TYPE_CHECKING:
    from klens.stream import LiveTranscriptStreamProcessor


ROLE_ORDER = ("Consensus", "Outlier", "Contrarian", "Orthogonal")

ROLE_COLORS: Dict[str, str] = {
    "Consensus": "#059669",
    "Outlier": "#d97706",
    "Contrarian": "#dc2626",
    "Orthogonal": "#7c3aed",
}

ROLE_CELL_FILLS: Dict[str, str] = {
    "Consensus": "#d1fae5",
    "Outlier": "#f59e0b",
    "Contrarian": "#dc2626",
    "Orthogonal": "#7c3aed",
}

ROLE_MARKERS: Dict[str, str] = {
    "Consensus": "o",
    "Outlier": "D",
    "Contrarian": "^",
    "Orthogonal": "P",
}

CONTRACTION_FRAGMENTS = frozenset({
    "ve", "ll", "re", "nt", "don", "didn", "doesn", "isn", "aren",
    "wasn", "weren", "won", "wouldn", "couldn", "shouldn", "mr", "ms",
})


def _ensure_matplotlib(show: bool = False):
    import matplotlib
    if not show or os.environ.get("DISPLAY") is None:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _short_speaker_labels(speakers: Sequence[str], max_len: int = 14) -> List[str]:
    suffixes = {"jr", "sr", "ii", "iii", "iv"}
    last_tokens: List[str] = []
    cleaned_names: List[str] = []

    for spk in speakers:
        cleaned = " ".join(str(spk).split())
        base_name = cleaned.split("(")[0].strip() if "(" in cleaned else cleaned
        cleaned_names.append(base_name or cleaned)
        tokens = (base_name or cleaned).split()
        if len(tokens) >= 2 and tokens[-1].rstrip(".,").lower() in suffixes:
            tok = tokens[-2].rstrip(".,")
        elif len(tokens) >= 2 and tokens[0].lower() in {"agent", "vice", "senator", "justice", "governor"}:
            tok = " ".join(tokens[:2]).rstrip(".,")
        elif tokens:
            tok = tokens[-1].rstrip(".,")
        else:
            tok = ""
        last_tokens.append(tok)

    token_counts: Dict[str, int] = {}
    for tok in last_tokens:
        token_counts[tok] = token_counts.get(tok, 0) + 1

    candidates: List[str] = []
    for cleaned, tok in zip(cleaned_names, last_tokens):
        if len(cleaned) <= max_len:
            candidates.append(cleaned)
        elif tok and token_counts[tok] == 1 and len(tok) <= max_len:
            candidates.append(tok)
        elif cleaned:
            candidates.append(cleaned[:max_len].rstrip())
        else:
            candidates.append("Agent")

    used: set[str] = set()
    unique_labels: List[str] = []
    for idx, label in enumerate(candidates):
        if label not in used:
            used.add(label)
            unique_labels.append(label)
            continue
        suffix = f"_{idx + 1}"
        base = label[: max(1, max_len - len(suffix))].rstrip()
        dedup = f"{base}{suffix}"
        while dedup in used:
            suffix = f"_{idx + 1}_{len(used)}"
            base = label[: max(1, max_len - len(suffix))].rstrip()
            dedup = f"{base}{suffix}"
        used.add(dedup)
        unique_labels.append(dedup)

    return unique_labels


def _resolve_triad_source(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
) -> Tuple[np.ndarray, List[str], List[int], List[str], Optional[np.ndarray], str]:
    center_of_disagreement = ""
    active_mask: Optional[np.ndarray] = None

    if hasattr(source, "latest_Z"):
        processor = source
        Z = processor.latest_Z
        if Z is None and processor.transcript_buffer:
            max_r = max(t.round_id for t in processor.transcript_buffer)
            processor.process_round_event(max_r)
            Z = processor.latest_Z
        if Z is None:
            raise ValueError("Processor has insufficient history (< 2 rounds) to render triad dashboard.")
        resolved_speakers = list(processor.latest_speakers)
        resolved_rounds = list(processor.latest_rounds)
        feature_names = list(getattr(processor, "latest_feature_names", []))
        active_mask = getattr(processor, "latest_appeared_mask", None)
        if processor.latest_metrics and processor.latest_metrics.center_of_disagreement:
            center_of_disagreement = str(processor.latest_metrics.center_of_disagreement)
    else:
        Z = np.asarray(source, dtype=float)
        if Z.ndim != 3:
            raise ValueError(f"Expected 3D state tensor (T, N, d), got shape {Z.shape}.")
        resolved_speakers = [f"Agent_{i + 1}" for i in range(Z.shape[1])] if speakers is None else list(speakers)
        resolved_rounds = list(range(1, Z.shape[0] + 1)) if rounds is None else list(rounds)
        feature_names = [f"feat_{j}" for j in range(Z.shape[2])]

    T, N, _ = Z.shape
    if T < 2 or N < 2:
        raise ValueError(f"Insufficient dimensions for triad visualization: T={T}, N={N} (need >= 2).")
    if len(resolved_speakers) != N:
        raise ValueError(f"Speaker count ({len(resolved_speakers)}) does not match tensor N={N}.")
    if len(resolved_rounds) != T:
        raise ValueError(f"Round count ({len(resolved_rounds)}) does not match tensor T={T}.")

    return Z, resolved_speakers, resolved_rounds, feature_names, active_mask, center_of_disagreement


def _extract_primal_subdominant_mode(
    Delta: np.ndarray,
    N: int,
    d: int,
    num_rff: int = 100,
    ridge_rho: float = 1e-6,
    unit_filter: float = 0.985,
    seed: int = 42,
    solver: str = "auto",
) -> Tuple[complex, np.ndarray]:
    T, input_dim = Delta.shape
    if T < 2 or input_dim == 0 or float(np.max(np.linalg.norm(Delta, axis=1))) <= 1e-12:
        return 0.0 + 0.0j, np.zeros((N, d), dtype=float)

    if T == 2:
        d0, d1 = Delta[0], Delta[1]
        n0_sq = float(np.dot(d0, d0))
        if n0_sq <= 1e-12:
            eig_val = 1.0 if float(np.dot(d1, d1)) > 1e-12 else 0.0
            return complex(eig_val), d1.reshape(N, d).astype(float)
        eig_val = float(np.dot(d1, d0)) / (n0_sq + ridge_rho)
        return complex(eig_val), d0.reshape(N, d).astype(float)

    W_f, b_f = sample_rff_weights(Delta, num_rff=num_rff, seed=seed)
    Psi = lift_state(Delta[:-1, :], W_f, b_f)
    Psi_plus = lift_state(Delta[1:, :], W_f, b_f)

    S, obs_dim = Psi.shape
    use_dual = (solver == "dual") or (solver == "auto" and S < obs_dim and obs_dim > 200)

    if use_dual:
        G_dual = Psi @ Psi.T + ridge_rho * np.eye(S)
        A_dual = Psi_plus @ Psi.T
        K_dual = np.linalg.solve(G_dual, A_dual)
        eigenvalues, dual_vecs = np.linalg.eig(K_dual)
        eigenvectors = Psi.T @ dual_vecs
    else:
        G = Psi.T @ Psi + ridge_rho * np.eye(obs_dim)
        A = Psi.T @ Psi_plus
        K_hat = np.linalg.solve(G, A)
        eigenvalues, eigenvectors = np.linalg.eig(K_hat)
        if obs_dim > S:
            top_idx = np.argsort(np.abs(eigenvalues))[::-1][:S]
            eigenvalues = eigenvalues[top_idx]
            eigenvectors = eigenvectors[:, top_idx]

    tol = max(1e-6, 1.0 - unit_filter)
    dist_to_one = np.abs(eigenvalues - 1.0)
    closest_idx = int(np.argmin(dist_to_one))
    if dist_to_one[closest_idx] <= tol and len(eigenvalues) > 1:
        valid_indices = [k for k in range(len(eigenvalues)) if k != closest_idx]
    else:
        valid_indices = list(range(len(eigenvalues)))

    sub_dom_idx = max(valid_indices, key=lambda k: float(np.abs(eigenvalues[k])))
    eig_val = complex(eigenvalues[sub_dom_idx])
    u_complex = eigenvectors[1 : 1 + input_dim, sub_dom_idx]

    sq_sum = complex(np.sum(u_complex ** 2))
    phi = 0.5 * float(np.angle(sq_sum)) if abs(sq_sum) > 1e-18 else 0.0
    u_real = np.real(u_complex * np.exp(-1j * phi)).reshape(N, d)
    return eig_val, u_real


def _extract_pole_terms(
    weights: np.ndarray,
    feature_names: Sequence[str],
    positive: bool,
    top_k: int = 5,
) -> List[Tuple[str, float]]:
    if len(feature_names) != len(weights) or len(weights) == 0:
        return []
    if all(str(f).startswith("feat_") for f in feature_names):
        return []

    order = np.argsort(weights)[::-1] if positive else np.argsort(weights)
    preferred: List[Tuple[str, float]] = []
    fallback: List[Tuple[str, float]] = []

    for idx in order:
        val = float(weights[idx])
        if (positive and val <= 0.02) or (not positive and val >= -0.02):
            break
        tok = str(feature_names[idx]).strip()
        if len(tok) <= 1 or tok.startswith("feat_"):
            continue
        item = (tok, round(abs(val), 4))
        if tok.lower() in CONTRACTION_FRAGMENTS:
            fallback.append(item)
        else:
            preferred.append(item)
        if len(preferred) >= top_k:
            break

    return (preferred + fallback)[:top_k]


def extract_triad_compass_data(
    Z: np.ndarray,
    speakers: Sequence[str],
    rounds: Sequence[int],
    feature_names: Sequence[str],
    seed: int = 42,
    active_mask: Optional[np.ndarray] = None,
    num_rff: int = 100,
    solver: str = "auto",
) -> dict:
    """Extracts geometric triad compass coordinates, bipolar Koopman eigenmode loadings, and round evolution."""
    Z_arr = np.asarray(Z, dtype=float)
    if Z_arr.ndim != 3:
        raise ValueError(f"Expected 3D tensor Z of shape (T, N, d), got {Z_arr.shape}.")
    T, N, d = Z_arr.shape
    if T < 2 or N < 2:
        raise ValueError(f"Need T >= 2 and N >= 2 for triad extraction, got T={T}, N={N}.")
    if len(speakers) != N:
        raise ValueError(f"Speaker count ({len(speakers)}) does not match N={N}.")
    if len(rounds) != T:
        raise ValueError(f"Round count ({len(rounds)}) does not match T={T}.")

    spk_list = [str(s) for s in speakers]
    rnd_list = [int(r) for r in rounds]
    feat_list = [str(f) for f in feature_names]
    short_names = _short_speaker_labels(spk_list, max_len=14)

    if active_mask is None:
        Z_cf, appeared_mask = apply_silent_speaker_carry_forward(Z_arr)
    else:
        Z_cf = Z_arr.copy()
        appeared_mask = np.asarray(active_mask, dtype=bool)
        if appeared_mask.shape != (T, N):
            raise ValueError(f"active_mask shape {appeared_mask.shape} does not match (T, N)=({T}, {N}).")

    ever_active = np.any(appeared_mask, axis=0)

    l2_mag, t_cert, Delta_flat, Z_mean_2d = compute_koopman_metrics(
        Z_cf,
        num_rff=num_rff,
        seed=seed,
        solver=solver,
        active_mask=appeared_mask,
    )
    local_res, _, _ = compute_multi_cluster_residuals(
        Z_cf,
        seed=seed,
        active_mask=appeared_mask,
    )
    triad_roles, contrarian_detected = classify_geometric_triad(
        Z_cf,
        spk_list,
        seed=seed,
        active_mask=appeared_mask,
    )
    mode_loadings = compute_subdominant_mode_loadings(
        Z_cf,
        spk_list,
        num_rff=num_rff,
        seed=seed,
        solver=solver,
        active_mask=appeared_mask,
    )
    ortho_speaker, _, ortho_z, ortho_sig = compute_orthogonal_significance(
        Z_cf,
        spk_list,
        seed=seed,
        active_mask=appeared_mask,
    )

    Delta_3d = Delta_flat.reshape(T, N, d)
    d_global = np.zeros(N, dtype=float)
    d_local = np.zeros(N, dtype=float)
    mean_delta = np.zeros((N, d), dtype=float)

    for i in range(N):
        act_t = np.where(appeared_mask[:, i])[0]
        if len(act_t) > 0:
            d_global[i] = float(np.linalg.norm(Delta_3d[act_t, i], axis=1).mean())
            d_local[i] = float(local_res[act_t, i].mean())
            mean_delta[i] = Delta_3d[act_t, i].mean(axis=0)
        else:
            d_global[i] = float(np.linalg.norm(Delta_3d[:, i], axis=1).mean())
            d_local[i] = float(local_res[:, i].mean())
            mean_delta[i] = Delta_3d[:, i].mean(axis=0)

    d_local = np.maximum(0.0, d_local)
    d_global = np.maximum(0.0, d_global)

    transverse = np.zeros(N, dtype=float)
    drift = Z_mean_2d[-1] - Z_mean_2d[0]
    drift_norm = float(np.linalg.norm(drift))
    if drift_norm > 1e-6:
        for i in range(N):
            act_t = np.where(appeared_mask[:, i])[0]
            t_start = int(act_t[0]) if len(act_t) > 0 else 0
            t_end = int(act_t[-1]) if len(act_t) > 0 else T - 1
            vel = Z_cf[t_end, i] - Z_cf[t_start, i]
            vel_norm = float(np.linalg.norm(vel))
            if vel_norm > 1e-6:
                c = float(np.clip(np.dot(vel, drift) / (vel_norm * drift_norm), -1.0, 1.0))
                transverse[i] = 1.0 - abs(c)
            else:
                transverse[i] = 0.5

    ortho_flags = np.array([triad_roles.get(s) == "Orthogonal" for s in spk_list], dtype=bool)
    substantive_idx = np.where(~ortho_flags)[0]
    term_active = np.where(appeared_mask[-1] & (~ortho_flags))[0]
    if len(term_active) >= 2:
        svd_mat = Delta_3d[-1, term_active]
    elif len(substantive_idx) >= 2:
        svd_mat = mean_delta[substantive_idx]
    else:
        svd_mat = mean_delta
    if float(np.linalg.norm(svd_mat)) <= 1e-12:
        svd_mat = mean_delta

    if d > 0 and float(np.linalg.norm(svd_mat)) > 1e-12:
        _, _, Vt = np.linalg.svd(svd_mat, full_matrices=False)
        v1 = Vt[0]
        ref_vec = Z_cf[-1, term_active].mean(axis=0) if len(term_active) > 0 else Z_mean_2d[-1]
        if float(np.linalg.norm(ref_vec)) > 1e-9:
            if float(np.dot(v1, ref_vec)) < 0.0:
                v1 = -v1
        elif float(np.sum(mean_delta @ v1)) < 0.0:
            v1 = -v1
    else:
        v1 = np.zeros(d, dtype=float)

    axis_cos = np.zeros(N, dtype=float)
    v1_norm = float(np.linalg.norm(v1))
    if v1_norm > 1e-12:
        for i in range(N):
            vec = Delta_3d[-1, i] if appeared_mask[-1, i] else mean_delta[i]
            vn = float(np.linalg.norm(vec))
            if vn > 1e-12:
                axis_cos[i] = float(np.clip(np.dot(vec, v1) / (vn * v1_norm), -1.0, 1.0))

    theta_rad = np.arccos(np.clip(axis_cos, -1.0, 1.0))
    theta_deg = np.degrees(theta_rad)

    sub_eig, u_real = _extract_primal_subdominant_mode(
        Delta_flat,
        N=N,
        d=d,
        num_rff=num_rff,
        seed=seed,
        solver=solver,
    )
    if d > 0 and float(np.linalg.norm(u_real)) > 1e-12:
        _, _, Vt_mode = np.linalg.svd(u_real, full_matrices=False)
        w_mode = Vt_mode[0]
        proj = u_real @ w_mode
        align_score = float(np.dot(proj, axis_cos))
        if abs(align_score) > 1e-9:
            if align_score < 0.0:
                w_mode = -w_mode
                proj = -proj
        elif float(np.dot(w_mode, v1)) < 0.0:
            w_mode = -w_mode
            proj = -proj
    else:
        w_mode = np.zeros(d, dtype=float)
        proj = axis_cos.copy()

    signed_mode_loadings: Dict[str, float] = {}
    for i, spk in enumerate(spk_list):
        mag = float(mode_loadings.get(spk, 0.0))
        if abs(proj[i]) > 1e-12:
            sign = 1.0 if proj[i] >= 0.0 else -1.0
        elif abs(axis_cos[i]) > 1e-12:
            sign = 1.0 if axis_cos[i] >= 0.0 else -1.0
        else:
            sign = 1.0
        signed_mode_loadings[spk] = round(sign * mag, 4)

    mode_pos_terms = _extract_pole_terms(w_mode, feat_list, positive=True, top_k=5)
    mode_neg_terms = _extract_pole_terms(w_mode, feat_list, positive=False, top_k=5)

    med_loc = float(np.median(d_local))
    max_loc = float(np.max(d_local)) if N > 0 else 0.0
    isolation_radius = max(1.5 * med_loc, 0.25 * max_loc, 0.05) if max_loc > 1e-9 else 0.25
    contrarian_angle_deg = math.degrees(math.acos(-0.60))

    agents: List[dict] = []
    for i, spk in enumerate(spk_list):
        agents.append({
            "speaker": spk,
            "short_speaker": short_names[i],
            "role": triad_roles.get(spk, "Consensus"),
            "is_active": bool(ever_active[i]),
            "axis_cos": round(float(axis_cos[i]), 6),
            "theta_rad": round(float(theta_rad[i]), 6),
            "theta_deg": round(float(theta_deg[i]), 4),
            "d_local": round(float(d_local[i]), 6),
            "d_global": round(float(d_global[i]), 6),
            "transverse_decoupling": round(float(transverse[i]), 4),
            "mode_loading": round(float(mode_loadings.get(spk, 0.0)), 4),
            "signed_mode_loading": float(signed_mode_loadings[spk]),
        })

    round_evolution: List[dict] = []
    for k in range(2, T + 1):
        Z_sub = Z_cf[:k]
        mask_sub = appeared_mask[:k]
        r_roles, r_contrarian = classify_geometric_triad(
            Z_sub,
            spk_list,
            seed=seed,
            active_mask=mask_sub,
        )
        r_ortho_spk, _, r_ortho_z, r_ortho_sig = compute_orthogonal_significance(
            Z_sub,
            spk_list,
            seed=seed,
            active_mask=mask_sub,
        )
        round_evolution.append({
            "round": rnd_list[k - 1],
            "round_idx": k - 1,
            "roles": dict(r_roles),
            "active_speakers": {spk_list[i]: bool(mask_sub[-1, i]) for i in range(N)},
            "contrarian": r_contrarian,
            "ortho_speaker": r_ortho_spk,
            "ortho_z": float(r_ortho_z),
            "is_significant": bool(r_ortho_sig),
        })

    return {
        "speakers": spk_list,
        "short_speakers": short_names,
        "rounds": rnd_list,
        "lambda_2": round(float(l2_mag), 4),
        "t_cert": int(t_cert),
        "subdominant_eigenvalue_real": round(float(sub_eig.real), 4),
        "subdominant_eigenvalue_imag": round(float(sub_eig.imag), 4),
        "agent_triad_roles": dict(triad_roles),
        "contrarian_agent_detected": contrarian_detected,
        "orthogonal_agent_detected": ortho_speaker,
        "orthogonal_z_score": float(ortho_z),
        "is_statistically_orthogonal": bool(ortho_sig),
        "agent_mode_loadings": dict(mode_loadings),
        "signed_mode_loadings": dict(signed_mode_loadings),
        "mode_pos_terms": mode_pos_terms,
        "mode_neg_terms": mode_neg_terms,
        "med_local_residual": round(med_loc, 4),
        "isolation_radius": round(isolation_radius, 4),
        "contrarian_angle_deg": round(contrarian_angle_deg, 2),
        "agents": agents,
        "round_evolution": round_evolution,
    }


def _place_polar_labels(
    ax,
    active_agents: List[dict],
    r_max: float,
    fontsize: float,
    watermark_boxes: Sequence[Tuple[float, float, float, float]] = (),
) -> None:
    n_act = len(active_agents)
    if n_act == 0:
        return

    sorted_agents = sorted(active_agents, key=lambda a: (a["theta_rad"], a["d_local"]))
    points_xy = [
        (a["d_local"] * math.cos(a["theta_rad"]), a["d_local"] * math.sin(a["theta_rad"]))
        for a in sorted_agents
    ]

    if n_act > 10:
        min_ang = math.radians(6.0)
        max_ang = math.radians(174.0)
        slot_angles = np.linspace(min_ang, max_ang, n_act)
        tier_radii = [r_max * 1.15, r_max * 1.29]

        for idx, agent in enumerate(sorted_agents):
            ang = float(slot_angles[idx])
            r_lbl = tier_radii[idx % 2]
            role = agent["role"]
            is_highlight = role != "Consensus"
            deg = math.degrees(ang)
            if deg < 82.0:
                ha = "left"
            elif deg > 98.0:
                ha = "right"
            else:
                ha = "center"
            va = "bottom" if 32.0 < deg < 148.0 else "center"

            color = ROLE_COLORS.get(role, "#0f172a")
            ax.annotate(
                agent["short_speaker"],
                xy=(agent["theta_rad"], agent["d_local"]),
                xytext=(ang, r_lbl),
                ha=ha,
                va=va,
                fontsize=fontsize if is_highlight else max(6.8, fontsize - 0.5),
                fontweight="bold" if is_highlight else "normal",
                color=color if is_highlight else "#334155",
                clip_on=False,
                zorder=9 if is_highlight else 7,
                bbox=dict(
                    boxstyle="round,pad=0.16",
                    facecolor="#ffffff",
                    edgecolor=color if is_highlight else "#cbd5e1",
                    linewidth=1.05 if is_highlight else 0.55,
                    alpha=0.95,
                ),
                arrowprops=dict(
                    arrowstyle="-",
                    color=color if is_highlight else "#94a3b8",
                    linewidth=1.0 if is_highlight else 0.6,
                    alpha=0.82 if is_highlight else 0.55,
                    shrinkA=2,
                    shrinkB=4,
                ),
            )
        return

    placed_boxes: List[Tuple[float, float, float, float]] = list(watermark_boxes)
    char_w = r_max * 0.046 * (fontsize / 8.5)
    box_h = r_max * 0.125 * (fontsize / 8.5)

    def _box_for(cx: float, cy: float, text: str) -> Tuple[float, float, float, float]:
        half_w = max(r_max * 0.115, 0.54 * len(text) * char_w)
        half_h = 0.56 * box_h
        return (cx - half_w, cy - half_h, cx + half_w, cy + half_h)

    def _overlap_penalty(box: Tuple[float, float, float, float], own_idx: int) -> float:
        x0, y0, x1, y1 = box
        pad = r_max * 0.032
        penalty = 0.0
        for bx0, by0, bx1, by1 in placed_boxes:
            ox = min(x1 + pad, bx1) - max(x0 - pad, bx0)
            oy = min(y1 + pad, by1) - max(y0 - pad, by0)
            if ox > 0.0 and oy > 0.0:
                penalty += ox * oy + r_max * r_max * 0.05
        for p_idx, (px, py) in enumerate(points_xy):
            if p_idx == own_idx:
                continue
            r_pt = r_max * 0.072
            ox = min(x1 + r_pt, px + r_pt) - max(x0 - r_pt, px - r_pt)
            oy = min(y1 + r_pt, py + r_pt) - max(y0 - r_pt, py - r_pt)
            if ox > 0.0 and oy > 0.0:
                penalty += ox * oy + r_max * r_max * 0.04
        return penalty

    order_indices = sorted(
        range(n_act),
        key=lambda k: (sorted_agents[k]["role"] == "Consensus", -sorted_agents[k]["d_local"]),
    )

    for idx in order_indices:
        agent = sorted_agents[idx]
        px, py = points_xy[idx]
        label_txt = agent["short_speaker"]
        role = agent["role"]
        is_highlight = role != "Consensus"
        base_ang = agent["theta_rad"]

        candidates: List[Tuple[float, float, float]] = []
        for dist_mul in (0.19, 0.28, 0.38, 0.50, 0.64, 0.80):
            dist = r_max * dist_mul
            for ang_off_deg in (0, 20, -20, 42, -42, 68, -68, 95, -95, 125, -125, 155, -155, 180):
                ang = base_ang + math.radians(ang_off_deg)
                cx = px + dist * math.cos(ang)
                cy = py + dist * math.sin(ang)
                if cy < r_max * 0.07:
                    continue
                rad = math.hypot(cx, cy)
                if rad > r_max * 1.24:
                    continue
                candidates.append((cx, cy, dist))

        for rim_deg in np.linspace(10.0, 170.0, 33):
            rim_rad = math.radians(float(rim_deg))
            cx = r_max * 1.15 * math.cos(rim_rad)
            cy = r_max * 1.15 * math.sin(rim_rad)
            candidates.append((cx, cy, math.hypot(cx - px, cy - py)))

        best_xy = (
            (agent["d_local"] + r_max * 0.24) * math.cos(base_ang),
            max(r_max * 0.09, (agent["d_local"] + r_max * 0.24) * math.sin(base_ang)),
        )
        best_score = (float("inf"), float("inf"))
        for cx, cy, dist in candidates:
            box = _box_for(cx, cy, label_txt)
            pen = _overlap_penalty(box, idx)
            score = (pen, dist)
            if score < best_score:
                best_score = score
                best_xy = (cx, cy)
                if pen == 0.0 and dist <= r_max * 0.28:
                    break

        chosen_xy = best_xy

        placed_boxes.append(_box_for(chosen_xy[0], chosen_xy[1], label_txt))
        lbl_r = math.hypot(chosen_xy[0], chosen_xy[1])
        lbl_theta = math.atan2(max(1e-6, chosen_xy[1]), chosen_xy[0])
        color = ROLE_COLORS.get(role, "#0f172a")

        ax.annotate(
            label_txt,
            xy=(agent["theta_rad"], agent["d_local"]),
            xytext=(lbl_theta, lbl_r),
            ha="center",
            va="center",
            fontsize=fontsize if is_highlight else max(7.8, fontsize - 0.3),
            fontweight="bold" if is_highlight else "normal",
            color=color if is_highlight else "#1e293b",
            clip_on=False,
            zorder=9 if is_highlight else 7,
            bbox=dict(
                boxstyle="round,pad=0.22",
                facecolor="#ffffff",
                edgecolor=color if is_highlight else "#cbd5e1",
                linewidth=1.15 if is_highlight else 0.75,
                alpha=0.96,
            ),
            arrowprops=dict(
                arrowstyle="-",
                color=color if is_highlight else "#64748b",
                linewidth=1.05 if is_highlight else 0.75,
                alpha=0.82,
                shrinkA=3,
                shrinkB=5,
            ),
        )


def _draw_polar_compass_panel(ax_polar, data: dict, active_agents: List[dict], total_agents: int) -> None:
    from matplotlib.lines import Line2D

    ax_polar.set_facecolor("#fafbfd")
    ax_polar.set_thetamin(0)
    ax_polar.set_thetamax(180)
    ax_polar.set_theta_zero_location("E")
    ax_polar.set_theta_direction(1)

    max_local = max((a["d_local"] for a in active_agents), default=0.5)
    iso_r = data["isolation_radius"]
    r_max = max(max_local * 1.18, iso_r * 1.30, 0.35)
    con_rad = math.radians(data["contrarian_angle_deg"])
    ortho_lo = math.radians(65.0)
    ortho_hi = math.radians(115.0)

    theta_core = np.linspace(0.0, con_rad, 80)
    ax_polar.fill_between(theta_core, 0.0, min(iso_r, r_max), color="#10b981", alpha=0.11, zorder=1)

    theta_con = np.linspace(con_rad, math.pi, 60)
    ax_polar.fill_between(theta_con, 0.0, r_max, color="#ef4444", alpha=0.11, zorder=1)

    if iso_r < r_max:
        theta_ortho = np.linspace(ortho_lo, ortho_hi, 50)
        ax_polar.fill_between(theta_ortho, iso_r, r_max, color="#7c3aed", alpha=0.14, zorder=1)

        theta_out_r = np.linspace(0.0, ortho_lo, 40)
        ax_polar.fill_between(theta_out_r, iso_r, r_max, color="#f59e0b", alpha=0.11, zorder=1)

        theta_out_l = np.linspace(ortho_hi, con_rad, 25)
        ax_polar.fill_between(theta_out_l, iso_r, r_max, color="#f59e0b", alpha=0.11, zorder=1)

        arc_theta = np.linspace(0.0, math.pi, 160)
        ax_polar.plot(
            arc_theta,
            np.full_like(arc_theta, iso_r),
            linestyle="--",
            color="#64748b",
            linewidth=1.1,
            alpha=0.75,
            zorder=2,
        )

    ax_polar.plot([con_rad, con_rad], [0.0, r_max], linestyle="--", color="#dc2626", linewidth=1.25, alpha=0.72, zorder=2)
    ax_polar.plot([ortho_lo, ortho_lo], [min(iso_r, r_max), r_max], linestyle=":", color="#7c3aed", linewidth=1.0, alpha=0.65, zorder=2)
    ax_polar.plot([ortho_hi, ortho_hi], [min(iso_r, r_max), r_max], linestyle=":", color="#7c3aed", linewidth=1.0, alpha=0.65, zorder=2)

    watermarks: List[Tuple[float, float, str, str]] = [
        (math.radians(16.0), min(iso_r * 0.62, r_max * 0.42), "CONSENSUS\nCORE", "#047857"),
        (math.radians(164.0), r_max * 0.74, "180° CONTRARIAN\n(cos θ ≤ -0.60)", "#b91c1c"),
    ]
    if iso_r < r_max * 0.92:
        mid_ring = 0.5 * (iso_r + r_max)
        watermarks.append((math.radians(90.0), mid_ring, "90° ORTHOGONAL", "#6d28d9"))
        watermarks.append((math.radians(24.0), mid_ring, "PERIMETER\nOUTLIER", "#b45309"))

    watermark_boxes: List[Tuple[float, float, float, float]] = []
    for w_ang, w_r, w_txt, w_col in watermarks:
        ax_polar.text(
            w_ang,
            w_r,
            w_txt,
            ha="center",
            va="center",
            fontsize=6.9,
            fontweight="bold",
            color=w_col,
            alpha=0.74,
            zorder=2,
        )
        wx = w_r * math.cos(w_ang)
        wy = w_r * math.sin(w_ang)
        lines = w_txt.split("\n")
        hw = max(len(ln) for ln in lines) * r_max * 0.018
        hh = len(lines) * r_max * 0.055
        watermark_boxes.append((wx - hw, wy - hh, wx + hw, wy + hh))

    for agent in active_agents:
        role = agent["role"]
        color = ROLE_COLORS.get(role, "#475569")
        marker = ROLE_MARKERS.get(role, "o")
        size = 85.0 + 210.0 * float(agent["transverse_decoupling"])
        is_hl = role != "Consensus"
        ax_polar.scatter(
            [agent["theta_rad"]],
            [agent["d_local"]],
            s=size,
            c=color,
            marker=marker,
            edgecolors="#ffffff",
            linewidths=1.5 if is_hl else 1.1,
            alpha=0.96 if is_hl else 0.88,
            zorder=6 if is_hl else 5,
        )

    _place_polar_labels(
        ax_polar,
        active_agents=active_agents,
        r_max=r_max,
        fontsize=8.2 if total_agents <= 10 else 7.2,
        watermark_boxes=watermark_boxes,
    )

    ax_polar.set_ylim(0.0, r_max)
    r_ticks = np.linspace(0.0, r_max, 5)[1:]
    ax_polar.set_yticks(r_ticks)
    ax_polar.set_yticklabels([f"{v:.2f}" for v in r_ticks], fontsize=7.4, color="#64748b")
    ax_polar.set_rlabel_position(6.0)
    ax_polar.set_xticks(np.radians([0, 30, 60, 90, 120, 150, 180]))
    ax_polar.set_xticklabels(["0°", "30°", "60°", "90°", "120°", "150°", "180°"], fontsize=7.8, color="#475569")
    ax_polar.tick_params(axis="x", pad=3 if total_agents <= 10 else 0.5)
    ax_polar.grid(True, linestyle=":", color="#cbd5e1", linewidth=0.8, alpha=0.8)
    ax_polar.spines["polar"].set_color("#94a3b8")
    ax_polar.spines["polar"].set_linewidth(0.9)

    legend_handles = [
        Line2D([0], [0], marker=ROLE_MARKERS[r], color="none", markerfacecolor=ROLE_COLORS[r],
               markeredgecolor="#ffffff", markeredgewidth=1.0, markersize=7.4, label=r)
        for r in ROLE_ORDER
    ]
    legend_handles.append(
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#94a3b8",
               markeredgecolor="#475569", markersize=9.2, label="Size ∝ Vel. Decoupling")
    )
    ax_polar.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.5, -0.09 if total_agents <= 10 else -0.07),
        ncol=3,
        frameon=True,
        facecolor="#f8fafc",
        edgecolor="#e2e8f0",
        fontsize=7.8,
        columnspacing=1.1,
        handletextpad=0.4,
    )


def _draw_eigenmode_tug_panel(ax_mode, data: dict, agents: List[dict]) -> None:
    N = len(agents)
    l2 = data["lambda_2"]
    ax_mode.set_facecolor("#fafbfd")
    ordered_mode = sorted(agents, key=lambda a: (a["signed_mode_loading"], a["speaker"]))
    y_pos = np.arange(len(ordered_mode))
    vals = np.array([a["signed_mode_loading"] for a in ordered_mode], dtype=float)
    y_labels = [a["short_speaker"] for a in ordered_mode]

    bar_colors = []
    edge_colors = []
    for a in ordered_mode:
        v = a["signed_mode_loading"]
        role = a["role"]
        if v < 0.0:
            bar_colors.append("#dc2626" if role == "Contrarian" else "#f87171")
            edge_colors.append("#991b1b" if role == "Contrarian" else "#dc2626")
        else:
            bar_colors.append("#7c3aed" if role == "Orthogonal" else "#0284c7")
            edge_colors.append("#5b21b6" if role == "Orthogonal" else "#0369a1")

    bar_h = 0.68 if N <= 14 else 0.72
    ax_mode.barh(
        y_pos,
        vals,
        height=bar_h,
        color=bar_colors,
        edgecolor=edge_colors,
        linewidth=0.85,
        alpha=0.90,
        zorder=3,
    )
    ax_mode.axvline(0.0, color="#334155", linewidth=1.2, zorder=4)

    max_abs = max(float(np.max(np.abs(vals))) if len(vals) > 0 else 0.1, 0.05)
    x_pad = max_abs * 1.54
    ax_mode.set_xlim(-x_pad, x_pad)

    val_fs = 8.0 if N <= 12 else 7.0
    for idx, (v, a) in enumerate(zip(vals, ordered_mode)):
        role_tag = ""
        if a["role"] == "Contrarian":
            role_tag = " [180°]"
        elif a["role"] == "Orthogonal":
            role_tag = " [90°]"
        elif a["role"] == "Outlier":
            role_tag = " [Out]"
        txt = f"{v:+.3f}{role_tag}" if abs(v) > 1e-6 else f"0.000{role_tag}"
        if v >= 0.0:
            ax_mode.text(
                v + max_abs * 0.035,
                idx,
                txt,
                va="center",
                ha="left",
                fontsize=val_fs,
                fontweight="bold" if role_tag else "normal",
                color=ROLE_COLORS.get(a["role"], "#1e293b") if role_tag else "#334155",
                zorder=5,
            )
        else:
            ax_mode.text(
                v - max_abs * 0.035,
                idx,
                txt,
                va="center",
                ha="right",
                fontsize=val_fs,
                fontweight="bold" if role_tag else "normal",
                color=ROLE_COLORS.get(a["role"], "#1e293b") if role_tag else "#334155",
                zorder=5,
            )

    neg_terms_str = ", ".join(t for t, _ in data["mode_neg_terms"][:4]) or "n/a (numeric tensor)"
    pos_terms_str = ", ".join(t for t, _ in data["mode_pos_terms"][:4]) or "n/a (numeric tensor)"

    extra_top = max(1.15, 0.11 * N)
    ax_mode.set_ylim(-0.75, N - 0.35 + extra_top)
    banner_y = N - 0.35 + extra_top * 0.50

    ax_mode.text(
        -x_pad * 0.96,
        banner_y,
        f"← Opposing Pole Terms:\n{neg_terms_str}",
        ha="left",
        va="center",
        fontsize=7.6,
        fontweight="bold",
        color="#991b1b",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#fef2f2", edgecolor="#fca5a5", linewidth=0.9),
        zorder=6,
    )
    ax_mode.text(
        x_pad * 0.96,
        banner_y,
        f"Majority Pole Terms →\n{pos_terms_str}",
        ha="right",
        va="center",
        fontsize=7.6,
        fontweight="bold",
        color="#075985",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#f0f9ff", edgecolor="#7dd3fc", linewidth=0.9),
        zorder=6,
    )

    ax_mode.set_yticks(y_pos)
    ax_mode.set_yticklabels(y_labels, fontsize=8.4 if N <= 14 else 7.4, color="#0f172a")
    for tick_lbl, a in zip(ax_mode.get_yticklabels(), ordered_mode):
        if a["role"] != "Consensus":
            tick_lbl.set_fontweight("bold")
            tick_lbl.set_color(ROLE_COLORS[a["role"]])

    ax_mode.set_xlabel("Signed Sub-Dominant Koopman Mode Loading (Primal Eigenvector of λ₂)", fontsize=9.0, color="#334155")
    ax_mode.set_title(
        f"B. Bipolar Koopman Eigenmode Tug-of-War (|λ₂| = {l2:.4f})",
        fontsize=10.8,
        fontweight="bold",
        color="#0f172a",
        pad=12,
    )
    ax_mode.grid(axis="x", linestyle=":", color="#cbd5e1", linewidth=0.8, zorder=0)
    ax_mode.spines["top"].set_visible(False)
    ax_mode.spines["right"].set_visible(False)
    ax_mode.spines["left"].set_color("#94a3b8")
    ax_mode.spines["bottom"].set_color("#94a3b8")


def _draw_triad_evolution_strip(ax_strip, agents: List[dict], round_evo: List[dict]) -> None:
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch, Rectangle

    N = len(agents)
    n_cols = len(round_evo)
    ax_strip.set_facecolor("#ffffff")

    def _strip_sort_key(a: dict) -> Tuple[int, int, float, str]:
        non_cons_cnt = sum(
            1 for r in round_evo
            if r["roles"].get(a["speaker"], "Consensus") != "Consensus"
        )
        sig_cnt = sum(
            1 for r in round_evo
            if r["is_significant"] and r["ortho_speaker"] == a["speaker"]
        )
        role_priority = {"Orthogonal": 0, "Contrarian": 1, "Outlier": 2, "Consensus": 3}.get(a["role"], 3)
        return (-non_cons_cnt - sig_cnt, role_priority, -a["d_local"], a["speaker"])

    strip_agents = sorted(agents, key=_strip_sort_key)

    role_short_code = {"Consensus": "·", "Outlier": "OUT", "Contrarian": "CON", "Orthogonal": "ORT"}
    cell_text_color = {
        "Consensus": "#065f46",
        "Outlier": "#ffffff",
        "Contrarian": "#ffffff",
        "Orthogonal": "#ffffff",
    }

    for row_idx, a in enumerate(strip_agents):
        spk = a["speaker"]
        for col_idx, revo in enumerate(round_evo):
            is_act_r = revo["active_speakers"].get(spk, True)
            role_r = revo["roles"].get(spk, "Consensus")
            face = ROLE_CELL_FILLS.get(role_r, "#d1fae5") if is_act_r else "#f1f5f9"
            rect = Rectangle(
                (col_idx - 0.5, row_idx - 0.5),
                1.0,
                1.0,
                facecolor=face,
                edgecolor="#ffffff",
                linewidth=1.6,
                zorder=2,
            )
            ax_strip.add_patch(rect)

            is_sig_ortho_cell = bool(revo["is_significant"] and revo["ortho_speaker"] == spk)
            if not is_act_r:
                cell_txt = "—"
                txt_col = "#94a3b8"
            else:
                cell_txt = role_short_code.get(role_r, "·")
                txt_col = cell_text_color.get(role_r, "#0f172a")

            if is_sig_ortho_cell:
                label_cell = f"{cell_txt} ★" if cell_txt != "·" else "★ Z≥2"
                ax_strip.text(
                    col_idx,
                    row_idx,
                    label_cell,
                    ha="center",
                    va="center",
                    fontsize=8.2 if N <= 14 else 7.0,
                    fontweight="bold",
                    color="#991b1b" if role_r == "Consensus" else "#fef08a",
                    zorder=4,
                )
            elif cell_txt != "·" or N <= 14:
                ax_strip.text(
                    col_idx,
                    row_idx,
                    cell_txt,
                    ha="center",
                    va="center",
                    fontsize=8.2 if N <= 14 else 6.8,
                    fontweight="bold" if role_r != "Consensus" else "normal",
                    color=txt_col,
                    alpha=0.95 if role_r != "Consensus" else 0.55,
                    zorder=3,
                )

    ax_strip.set_xlim(-0.5, n_cols - 0.5)
    ax_strip.set_ylim(N - 0.5, -0.5)
    ax_strip.set_xticks(np.arange(n_cols))

    x_tick_labels = []
    for revo in round_evo:
        star = "*" if revo["is_significant"] else ""
        x_tick_labels.append(f"R{revo['round']}\nZ={revo['ortho_z']:.2f}{star}")
    ax_strip.set_xticklabels(x_tick_labels, fontsize=8.4)
    for tick_lbl, revo in zip(ax_strip.get_xticklabels(), round_evo):
        if revo["is_significant"]:
            tick_lbl.set_fontweight("bold")
            tick_lbl.set_color("#b91c1c")
        else:
            tick_lbl.set_color("#334155")

    ax_strip.set_yticks(np.arange(N))
    ax_strip.set_yticklabels(
        [a["short_speaker"] for a in strip_agents],
        fontsize=8.4 if N <= 14 else 7.3,
        color="#0f172a",
    )
    for tick_lbl, a in zip(ax_strip.get_yticklabels(), strip_agents):
        if a["role"] != "Consensus":
            tick_lbl.set_fontweight("bold")
            tick_lbl.set_color(ROLE_COLORS[a["role"]])

    ax_strip.set_xlabel(
        "Debate Round (t = 2 … T) & Orthogonal Significance (MAD Z; * indicates Z ≥ 2.0)",
        fontsize=9.0,
        color="#334155",
        labelpad=6,
    )
    ax_strip.set_title(
        "C. Round-by-Round Geometric Triad Evolution Strip",
        fontsize=10.8,
        fontweight="bold",
        color="#0f172a",
        pad=10,
        loc="left",
    )

    strip_handles = [
        Patch(facecolor=ROLE_CELL_FILLS["Consensus"], edgecolor="#cbd5e1", label="Consensus (·)"),
        Patch(facecolor=ROLE_CELL_FILLS["Outlier"], edgecolor="#b45309", label="Outlier (OUT)"),
        Patch(facecolor=ROLE_CELL_FILLS["Contrarian"], edgecolor="#991b1b", label="Contrarian (CON)"),
        Patch(facecolor=ROLE_CELL_FILLS["Orthogonal"], edgecolor="#5b21b6", label="Orthogonal (ORT)"),
        Line2D([0], [0], marker="*", color="none", markerfacecolor="#b91c1c", markeredgecolor="#b91c1c",
               markersize=8.5, label="★ Significant MAD Z ≥ 2.0"),
    ]
    ax_strip.legend(
        handles=strip_handles,
        loc="lower right",
        bbox_to_anchor=(1.0, 1.015),
        ncol=5,
        frameon=True,
        facecolor="#f8fafc",
        edgecolor="#e2e8f0",
        fontsize=7.8,
        columnspacing=1.0,
        handlelength=1.2,
    )

    for spine in ax_strip.spines.values():
        spine.set_color("#cbd5e1")
        spine.set_linewidth(0.9)


def render_triad_compass_dashboard(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    output_path: Optional[str] = None,
    show: bool = False,
    title: str = "KLens Geometric Triad Compass & Koopman Eigenmode Tug-of-War",
    dpi: int = 200,
):
    """Renders the 3-panel Geometric Triad Compass & Koopman Eigenmode Tug-of-War dashboard."""
    plt = _ensure_matplotlib(show=show)
    from matplotlib.gridspec import GridSpec

    Z, resolved_speakers, resolved_rounds, feature_names, active_mask, center_of_disagreement = _resolve_triad_source(
        source=source,
        speakers=speakers,
        rounds=rounds,
    )
    data = extract_triad_compass_data(
        Z=Z,
        speakers=resolved_speakers,
        rounds=resolved_rounds,
        feature_names=feature_names,
        seed=42,
        active_mask=active_mask,
    )

    N = len(data["speakers"])
    agents = data["agents"]
    active_agents = [a for a in agents if a["is_active"]]
    round_evo = data["round_evolution"]

    is_dense = N > 10
    fig_w = 19.0 if is_dense else 17.2
    top_row_h = max(7.4, 4.8 + 0.14 * N) if is_dense else 5.4
    bot_row_h = max(3.5, 1.45 + 0.29 * N)
    fig_h = top_row_h + bot_row_h + 1.9

    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#ffffff")
    gs = GridSpec(
        2,
        2,
        figure=fig,
        height_ratios=[top_row_h, bot_row_h],
        width_ratios=[1.12, 1.0] if is_dense else [1.06, 1.0],
        left=0.095 if is_dense else 0.06,
        right=0.96,
        top=0.875 if is_dense else 0.875,
        bottom=0.065,
        hspace=0.28 if is_dense else 0.34,
        wspace=0.28 if is_dense else 0.24,
    )

    ax_polar = fig.add_subplot(gs[0, 0], projection="polar")
    ax_mode = fig.add_subplot(gs[0, 1])
    ax_strip = fig.add_subplot(gs[1, :])

    l2 = data["lambda_2"]
    t_cert = data["t_cert"]
    regime = "Divergent" if l2 >= 1.0 else ("Slow / Stalemate" if l2 >= 0.85 else "Contractive")
    t_cert_str = "∞ (non-contractive)" if t_cert >= 999 else f"{t_cert} rounds"
    contrarian_txt = data["contrarian_agent_detected"] or "None"
    ortho_star = "*" if data["is_statistically_orthogonal"] else ""
    subtitle_parts = [
        f"|λ₂| = {l2:.4f} ({regime})",
        f"T_cert = {t_cert_str}",
        f"Contrarian: {contrarian_txt}",
        f"Orthogonal Peak: {data['orthogonal_agent_detected']} (MAD Z={data['orthogonal_z_score']:.2f}{ortho_star})",
    ]
    if center_of_disagreement:
        subtitle_parts.insert(0, f"Dispute Axis: {center_of_disagreement}")

    fig.suptitle(title, fontsize=15.5, fontweight="bold", color="#0f172a", y=0.968)
    fig.text(
        0.5,
        0.932,
        "   •   ".join(subtitle_parts),
        ha="center",
        va="center",
        fontsize=9.5,
        style="italic",
        color="#475569",
    )

    _draw_polar_compass_panel(ax_polar, data, active_agents, total_agents=N)
    _draw_eigenmode_tug_panel(ax_mode, data, agents)
    _draw_triad_evolution_strip(ax_strip, agents, round_evo)

    polar_box = ax_polar.get_position()
    mode_box = ax_mode.get_position()
    title_y = mode_box.y1 + 0.012
    fig.text(
        0.5 * (polar_box.x0 + polar_box.x1),
        title_y,
        "A. Polar Triad Compass (θ = arccos dispute-axis cos, r = local residual d_local)",
        ha="center",
        va="bottom",
        fontsize=10.8,
        fontweight="bold",
        color="#0f172a",
    )

    if output_path:
        out_dir = os.path.dirname(os.path.abspath(output_path))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        fig.savefig(output_path, dpi=dpi, facecolor=fig.get_facecolor())

    if show:
        plt.show()
    elif output_path:
        plt.close(fig)

    return fig
