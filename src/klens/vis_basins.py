from __future__ import annotations

import math
import os
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.lines import Line2D
from sklearn.decomposition import PCA

from klens.spectral import (
    _compute_centered_delta,
    apply_silent_speaker_carry_forward,
    compute_koopman_metrics,
    compute_orthogonal_significance,
    lift_state,
    sample_rff_weights,
    validate_koopman_walk_forward,
)
from klens.vis import (
    _ensure_matplotlib,
    _extract_semantic_biplot,
    _resolve_source_data,
    _short_speaker_labels,
)

if TYPE_CHECKING:
    from klens.stream import LiveTranscriptStreamProcessor


SPEAKER_PALETTE: Tuple[str, ...] = (
    "#2563eb",
    "#059669",
    "#d97706",
    "#7c3aed",
    "#db2777",
    "#0891b2",
    "#475569",
    "#ea580c",
    "#4f46e5",
    "#65a30d",
    "#0284c7",
    "#9333ea",
)


def _fit_and_predict_edmd(
    X_tr: np.ndarray,
    Y_tr: np.ndarray,
    probes: np.ndarray,
    num_rff: int = 100,
    ridge_rho: float = 1e-3,
    seed: int = 42,
) -> np.ndarray:
    if X_tr.shape[0] == 0 or X_tr.shape[1] == 0 or probes.shape[0] == 0:
        return np.zeros_like(probes, dtype=float)

    dim = X_tr.shape[1]
    if float(np.max(np.linalg.norm(X_tr, axis=1))) <= 1e-12:
        return np.zeros_like(probes, dtype=float)

    ref_stack = np.vstack([X_tr, Y_tr])
    W_f, b_f = sample_rff_weights(ref_stack, num_rff=num_rff, seed=seed)
    Psi = lift_state(X_tr, W_f, b_f)
    Psi_plus = lift_state(Y_tr, W_f, b_f)
    Psi_probes = lift_state(probes, W_f, b_f)

    S, obs_dim = Psi.shape
    use_dual = S < obs_dim and obs_dim > 200
    if use_dual:
        G_dual = Psi @ Psi.T + ridge_rho * np.eye(S)
        M_dual = np.linalg.solve(G_dual, Psi_plus)
        Psi_next = (Psi_probes @ Psi.T) @ M_dual
    else:
        G = Psi.T @ Psi + ridge_rho * np.eye(obs_dim)
        K_hat = np.linalg.solve(G, Psi.T @ Psi_plus)
        Psi_next = Psi_probes @ K_hat

    return np.asarray(Psi_next[:, 1 : 1 + dim], dtype=float)


def _fit_pca_2d(fit_data: np.ndarray, d: int, seed: int = 42) -> Tuple[np.ndarray, np.ndarray, List[float]]:
    if d == 0 or fit_data.shape[0] == 0:
        return np.zeros(d, dtype=float), np.zeros((2, d), dtype=float), [0.0, 0.0]

    mu = fit_data.mean(axis=0)
    centered = fit_data - mu
    if float(np.max(np.linalg.norm(centered, axis=1))) <= 1e-12:
        W_2 = np.zeros((2, d), dtype=float)
        W_2[0, 0] = 1.0
        if d >= 2:
            W_2[1, 1] = 1.0
        return mu, W_2, [0.0, 0.0]

    n_comp = min(2, fit_data.shape[0], d)
    pca = PCA(n_components=n_comp, random_state=seed)
    pca.fit(fit_data)
    W_2 = np.zeros((2, d), dtype=float)
    W_2[:n_comp] = pca.components_
    evr = [float(v) for v in pca.explained_variance_ratio_]
    while len(evr) < 2:
        evr.append(0.0)
    return pca.mean_.astype(float), W_2, evr[:2]


def _compute_radial_profile(
    XX: np.ndarray,
    YY: np.ndarray,
    radial_vel: np.ndarray,
    center_2d: np.ndarray,
    n_bins: int = 12,
) -> Dict[str, List[float]]:
    radii = np.hypot(XX - center_2d[0], YY - center_2d[1]).ravel()
    v_rad_flat = radial_vel.ravel()
    r_max = float(np.max(radii)) if radii.size > 0 else 1.0
    if r_max <= 1e-12:
        return {"radii": [0.0], "mean_v_rad": [0.0], "std_v_rad": [0.0], "counts": [int(radii.size)]}

    edges = np.linspace(0.0, r_max, n_bins + 1)
    bin_r: List[float] = []
    bin_mean: List[float] = []
    bin_std: List[float] = []
    bin_counts: List[int] = []

    for b_idx in range(n_bins):
        lo, hi = edges[b_idx], edges[b_idx + 1]
        if b_idx == n_bins - 1:
            in_bin = (radii >= lo) & (radii <= hi)
        else:
            in_bin = (radii >= lo) & (radii < hi)
        if not np.any(in_bin):
            continue
        vals = v_rad_flat[in_bin]
        bin_r.append(float(np.mean(radii[in_bin])))
        bin_mean.append(float(np.mean(vals)))
        bin_std.append(float(np.std(vals)))
        bin_counts.append(int(vals.size))

    return {
        "radii": bin_r,
        "mean_v_rad": bin_mean,
        "std_v_rad": bin_std,
        "counts": bin_counts,
    }


def extract_koopman_basins_data(
    Z: np.ndarray,
    speakers: Sequence[str],
    rounds: Sequence[int],
    feature_names: Sequence[str],
    grid_res: int = 24,
    seed: int = 42,
    num_rff: int = 100,
    ridge_rho: float = 1e-3,
) -> Dict[str, object]:
    Z_arr = np.asarray(Z, dtype=float)
    if Z_arr.ndim != 3:
        raise ValueError(f"Expected 3D state tensor (T, N, d), got shape {Z_arr.shape}")
    T, N, d = Z_arr.shape
    if T < 2 or N < 2:
        raise ValueError(f"Need at least T>=2 and N>=2, got T={T}, N={N}")

    resolved_grid_res = max(6, int(grid_res))
    resolved_speakers = list(speakers)
    resolved_rounds = [int(r) for r in rounds]
    short_speakers = _short_speaker_labels(resolved_speakers, max_len=12)

    Z_cf, appeared_mask = apply_silent_speaker_carry_forward(Z_arr)
    Delta_flat, Z_mean = _compute_centered_delta(Z_cf, active_mask=appeared_mask)
    Delta_3d = Delta_flat.reshape(T, N, d)

    l2_mag, t_cert, _, _ = compute_koopman_metrics(
        Z_cf,
        num_rff=num_rff,
        seed=seed,
        active_mask=appeared_mask,
    )
    wf_err, wf_conf = validate_koopman_walk_forward(
        Z_cf,
        num_rff=num_rff,
        seed=seed,
        active_mask=appeared_mask,
    )
    ortho_spk, ortho_idx, ortho_z, is_stat_ortho = compute_orthogonal_significance(
        Z_cf,
        resolved_speakers,
        seed=seed,
        active_mask=appeared_mask,
    )

    active_states = Z_cf[appeared_mask]
    fit_data = active_states if len(active_states) >= 2 else Z_cf.reshape(-1, d)
    mu, W_2, evr = _fit_pca_2d(fit_data, d=d, seed=seed)

    trajectories_2d = ((Z_cf.reshape(-1, d) - mu[None, :]) @ W_2.T).reshape(T, N, 2)
    centroid_2d = (Z_mean - mu[None, :]) @ W_2.T
    terminal_centroid_2d = centroid_2d[-1].copy()

    active_2d = trajectories_2d[appeared_mask]
    if len(active_2d) > 0:
        all_pts_2d = np.vstack([active_2d, centroid_2d])
    else:
        all_pts_2d = np.vstack([trajectories_2d.reshape(-1, 2), centroid_2d])

    x_min_raw, x_max_raw = float(np.min(all_pts_2d[:, 0])), float(np.max(all_pts_2d[:, 0]))
    y_min_raw, y_max_raw = float(np.min(all_pts_2d[:, 1])), float(np.max(all_pts_2d[:, 1]))
    span_x = max(x_max_raw - x_min_raw, 0.4)
    span_y = max(y_max_raw - y_min_raw, 0.4)
    pad_x = max(0.18, 0.24 * span_x)
    pad_y = max(0.18, 0.24 * span_y)

    grid_x = np.linspace(x_min_raw - pad_x, x_max_raw + pad_x, resolved_grid_res)
    grid_y = np.linspace(y_min_raw - pad_y, y_max_raw + pad_y, resolved_grid_res)
    XX, YY = np.meshgrid(grid_x, grid_y)
    grid_pts = np.stack([XX.ravel(), YY.ravel()], axis=1)

    c_T = Z_mean[-1]
    z_probes = mu[None, :] + grid_pts @ W_2
    delta_probes = z_probes - c_T[None, :]

    max_delta_norm = float(np.max(np.linalg.norm(Delta_flat, axis=1)))
    max_step_diff = float(np.max(np.linalg.norm(np.diff(Delta_flat, axis=0), axis=1)))
    is_stationary = (max_delta_norm <= 1e-12) or (max_step_diff <= 1e-12)

    X_list: List[np.ndarray] = []
    Y_list: List[np.ndarray] = []
    for t in range(T - 1):
        for i in range(N):
            if appeared_mask[t, i] and appeared_mask[t + 1, i]:
                X_list.append(Delta_3d[t, i])
                Y_list.append(Delta_3d[t + 1, i])

    if is_stationary or not X_list:
        Vx = np.zeros_like(XX, dtype=float)
        Vy = np.zeros_like(YY, dtype=float)
    else:
        X_tr = np.asarray(X_list, dtype=float)
        Y_tr = np.asarray(Y_list, dtype=float)
        delta_next = _fit_and_predict_edmd(
            X_tr,
            Y_tr,
            delta_probes,
            num_rff=num_rff,
            ridge_rho=ridge_rho,
            seed=seed,
        )
        disp_2d = (delta_next - delta_probes) @ W_2.T
        Vx = disp_2d[:, 0].reshape(XX.shape)
        Vy = disp_2d[:, 1].reshape(YY.shape)

    dvx_dx = np.gradient(Vx, grid_x, axis=1)
    dvy_dy = np.gradient(Vy, grid_y, axis=0)
    divergence = dvx_dx + dvy_dy
    speed = np.hypot(Vx, Vy)

    rx = XX - terminal_centroid_2d[0]
    ry = YY - terminal_centroid_2d[1]
    r_norm = np.hypot(rx, ry)
    radial_vel_grid = np.where(r_norm > 1e-12, (Vx * rx + Vy * ry) / np.maximum(r_norm, 1e-12), 0.0)

    r_max = float(np.max(r_norm)) if r_norm.size > 0 else 1.0
    center_mask = r_norm <= max(1e-6, 0.45 * r_max)
    center_div = float(np.mean(divergence[center_mask])) if np.any(center_mask) else float(np.mean(divergence))
    mean_div = float(np.mean(divergence))
    contractive_frac = float(np.mean(divergence < 0.0))

    radial_profile = _compute_radial_profile(XX, YY, radial_vel_grid, terminal_centroid_2d, n_bins=12)

    is_causal_step = T >= 3
    if is_stationary or not X_list:
        pred_delta_next_term = Delta_3d[-2].copy()
    else:
        if is_causal_step:
            Xc_list: List[np.ndarray] = []
            Yc_list: List[np.ndarray] = []
            for t in range(T - 2):
                for i in range(N):
                    if appeared_mask[t, i] and appeared_mask[t + 1, i]:
                        Xc_list.append(Delta_3d[t, i])
                        Yc_list.append(Delta_3d[t + 1, i])
            if Xc_list:
                pred_delta_next_term = _fit_and_predict_edmd(
                    np.asarray(Xc_list, dtype=float),
                    np.asarray(Yc_list, dtype=float),
                    Delta_3d[-2],
                    num_rff=num_rff,
                    ridge_rho=ridge_rho,
                    seed=seed,
                )
            else:
                pred_delta_next_term = Delta_3d[-2].copy()
        else:
            pred_delta_next_term = _fit_and_predict_edmd(
                np.asarray(X_list, dtype=float),
                np.asarray(Y_list, dtype=float),
                Delta_3d[-2],
                num_rff=num_rff,
                ridge_rho=ridge_rho,
                seed=seed,
            )

    obs_delta_2d_all = (Delta_3d[-1] - Delta_3d[-2]) @ W_2.T
    pred_delta_2d_all = (pred_delta_next_term - Delta_3d[-2]) @ W_2.T

    speaker_displacements: List[Dict[str, object]] = []
    cos_vals: List[float] = []
    obs_vecs_used: List[np.ndarray] = []
    pred_vecs_used: List[np.ndarray] = []

    for i, spk in enumerate(resolved_speakers):
        if not (appeared_mask[-2, i] and appeared_mask[-1, i]):
            continue
        start_pt = trajectories_2d[-2, i]
        end_pt = trajectories_2d[-1, i]
        obs_v = obs_delta_2d_all[i]
        pred_v = pred_delta_2d_all[i]
        rel_r = end_pt - terminal_centroid_2d
        rad = float(np.linalg.norm(rel_r))
        r_hat = rel_r / rad if rad > 1e-12 else np.zeros(2, dtype=float)
        obs_vr = float(np.dot(obs_v, r_hat))
        pred_vr = float(np.dot(pred_v, r_hat))

        no = float(np.linalg.norm(obs_v))
        np_ = float(np.linalg.norm(pred_v))
        cos_align = float(np.clip(np.dot(obs_v, pred_v) / (no * np_), -1.0, 1.0)) if (no > 1e-9 and np_ > 1e-9) else 0.0
        moved = float(np.linalg.norm(Z_cf[-1, i] - Z_cf[-2, i])) > 1e-9

        if no > 1e-9:
            obs_vecs_used.append(obs_v)
            pred_vecs_used.append(pred_v)
            if np_ > 1e-9:
                cos_vals.append(cos_align)

        speaker_displacements.append({
            "speaker": spk,
            "short_speaker": short_speakers[i],
            "speaker_idx": i,
            "is_orthogonal": bool(i == ortho_idx),
            "start_2d": [float(start_pt[0]), float(start_pt[1])],
            "end_2d": [float(end_pt[0]), float(end_pt[1])],
            "obs_delta_2d": [float(obs_v[0]), float(obs_v[1])],
            "pred_delta_2d": [float(pred_v[0]), float(pred_v[1])],
            "radius": rad,
            "obs_v_rad": obs_vr,
            "pred_v_rad": pred_vr,
            "cosine_alignment": cos_align,
            "moved": moved,
            "is_causal": is_causal_step,
            "step_round_from": resolved_rounds[-2],
            "step_round_to": resolved_rounds[-1],
        })

    if obs_vecs_used:
        obs_mat = np.asarray(obs_vecs_used, dtype=float)
        pred_mat = np.asarray(pred_vecs_used, dtype=float)
        obs_norm = float(np.linalg.norm(obs_mat))
        rel_step_err = float(np.linalg.norm(pred_mat - obs_mat) / obs_norm) if obs_norm > 1e-12 else 0.0
    else:
        rel_step_err = 0.0

    displacement_fidelity = {
        "mean_cosine": float(np.mean(cos_vals)) if cos_vals else 0.0,
        "relative_error": rel_step_err,
        "is_causal": is_causal_step,
    }

    raw_active = np.linalg.norm(Z_arr, axis=2) > 1e-12
    biplot_mask = raw_active if np.any(raw_active) else appeared_mask
    has_variance = float(np.max(np.linalg.norm(fit_data - mu, axis=1))) > 1e-12 if fit_data.shape[0] > 0 else False
    if d >= 2 and has_variance and int(np.sum(biplot_mask)) >= 2:
        poles, _ = _extract_semantic_biplot(
            Z_cf,
            biplot_mask,
            trajectories_2d,
            feature_names,
            top_k_pins=0,
        )
    else:
        poles = {
            "pc1_neg": "Pole A",
            "pc1_pos": "Pole B",
            "pc2_neg": "Axis 2 (-)",
            "pc2_pos": "Axis 2 (+)",
        }

    return {
        "grid_x": grid_x,
        "grid_y": grid_y,
        "XX": XX,
        "YY": YY,
        "Vx": Vx,
        "Vy": Vy,
        "divergence": divergence,
        "speed": speed,
        "radial_velocity_grid": radial_vel_grid,
        "pca_mean": mu,
        "pca_components": W_2,
        "explained_variance_ratio": evr,
        "trajectories_2d": trajectories_2d,
        "centroid_2d": centroid_2d,
        "terminal_centroid_2d": terminal_centroid_2d,
        "appeared_mask": appeared_mask,
        "speakers": resolved_speakers,
        "short_speakers": short_speakers,
        "rounds": resolved_rounds,
        "orthogonal_speaker": ortho_spk,
        "orthogonal_idx": int(ortho_idx),
        "orthogonal_z_score": float(ortho_z),
        "is_statistically_orthogonal": bool(is_stat_ortho),
        "lambda_2": float(l2_mag),
        "t_cert": int(t_cert),
        "koopman_walk_forward_error": wf_err,
        "koopman_fit_confidence": float(np.clip(wf_conf, 0.0, 1.0)),
        "mean_divergence": mean_div,
        "center_divergence": center_div,
        "contractive_area_fraction": contractive_frac,
        "radial_profile": radial_profile,
        "speaker_displacements": speaker_displacements,
        "displacement_fidelity": displacement_fidelity,
        "poles": poles,
        "is_stationary": is_stationary,
    }


def _place_non_overlapping_labels(
    anchors: Sequence[Tuple[float, float]],
    xlim: Tuple[float, float],
    ylim: Tuple[float, float],
    avoid_points: Optional[Sequence[Tuple[float, float]]] = None,
    min_dx_frac: float = 0.145,
    min_dy_frac: float = 0.058,
) -> List[Tuple[float, float]]:
    if not anchors:
        return []
    x_span = max(xlim[1] - xlim[0], 1e-6)
    y_span = max(ylim[1] - ylim[0], 1e-6)
    min_dx = min_dx_frac * x_span
    min_dy = min_dy_frac * y_span
    margin_x = 0.07 * x_span
    margin_y = 0.06 * y_span

    positions = [[ax + 0.024 * x_span, ay + 0.022 * y_span] for ax, ay in anchors]
    avoid = list(avoid_points) if avoid_points else []

    for _ in range(36):
        for i in range(len(positions)):
            px, py = positions[i]
            for j in range(len(positions)):
                if i == j:
                    continue
                qx, qy = positions[j]
                dx = px - qx
                dy = py - qy
                if abs(dx) < min_dx and abs(dy) < min_dy:
                    push_y = (min_dy - abs(dy)) * 0.55 * (1.0 if dy >= 0 else -1.0)
                    push_x = (min_dx - abs(dx)) * 0.25 * (1.0 if dx >= 0 else -1.0)
                    py += push_y
                    px += push_x
            for ox, oy in avoid:
                dx = px - ox
                dy = py - oy
                if abs(dx) < 0.08 * x_span and abs(dy) < 0.05 * y_span:
                    py += 0.03 * y_span * (1.0 if dy >= 0 else -1.0)
            ax, ay = anchors[i]
            px = 0.88 * px + 0.12 * (ax + 0.02 * x_span)
            py = 0.88 * py + 0.12 * (ay + 0.02 * y_span)
            px = float(np.clip(px, xlim[0] + margin_x, xlim[1] - margin_x))
            py = float(np.clip(py, ylim[0] + margin_y, ylim[1] - margin_y))
            positions[i] = [px, py]

    return [(p[0], p[1]) for p in positions]


def _pick_quietest_corner(
    points: np.ndarray,
    xlim: Tuple[float, float],
    ylim: Tuple[float, float],
) -> Tuple[float, float, str, str]:
    x_mid = 0.5 * (xlim[0] + xlim[1])
    y_mid = 0.5 * (ylim[0] + ylim[1])
    corners = [
        (0.98, 0.98, "right", "top", lambda p: p[0] >= x_mid and p[1] >= y_mid),
        (0.02, 0.98, "left", "top", lambda p: p[0] < x_mid and p[1] >= y_mid),
        (0.98, 0.02, "right", "bottom", lambda p: p[0] >= x_mid and p[1] < y_mid),
        (0.02, 0.02, "left", "bottom", lambda p: p[0] < x_mid and p[1] < y_mid),
    ]
    best = corners[0]
    best_count = math.inf
    for cand in corners:
        count = sum(1 for pt in points if cand[4](pt))
        if count < best_count:
            best_count = count
            best = cand
    return best[0], best[1], best[2], best[3]


def render_koopman_basins_dashboard(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    output_path: Optional[str] = None,
    show: bool = False,
    title: str = "Koopman Dynamical Phase-Portrait & Basin Streamlines",
    dpi: int = 200,
    grid_res: int = 24,
    seed: int = 42,
):
    plt = _ensure_matplotlib(show=show)
    Z, resolved_speakers, resolved_rounds, feature_names = _resolve_source_data(source, speakers, rounds)
    T, N, d = Z.shape

    data = extract_koopman_basins_data(
        Z,
        speakers=resolved_speakers,
        rounds=resolved_rounds,
        feature_names=feature_names,
        grid_res=grid_res,
        seed=seed,
    )

    grid_x = np.asarray(data["grid_x"], dtype=float)
    grid_y = np.asarray(data["grid_y"], dtype=float)
    Vx = np.asarray(data["Vx"], dtype=float)
    Vy = np.asarray(data["Vy"], dtype=float)
    divergence = np.asarray(data["divergence"], dtype=float)
    speed = np.asarray(data["speed"], dtype=float)
    traj_2d = np.asarray(data["trajectories_2d"], dtype=float)
    centroid_2d = np.asarray(data["centroid_2d"], dtype=float)
    term_c = np.asarray(data["terminal_centroid_2d"], dtype=float)
    appeared = np.asarray(data["appeared_mask"], dtype=bool)
    short_speakers = list(data["short_speakers"])
    ortho_idx = int(data["orthogonal_idx"])
    l2_mag = float(data["lambda_2"])
    t_cert = int(data["t_cert"])
    wf_err = data["koopman_walk_forward_error"]
    fit_conf = float(data["koopman_fit_confidence"])
    evr = list(data["explained_variance_ratio"])
    poles = dict(data["poles"])

    fig = plt.figure(figsize=(16.8, 9.4), facecolor="white")
    gs = fig.add_gridspec(
        2,
        2,
        width_ratios=[1.38, 1.0],
        height_ratios=[0.95, 1.15],
        hspace=0.38,
        wspace=0.25,
        left=0.065,
        right=0.965,
        top=0.86,
        bottom=0.085,
    )

    ax_a = fig.add_subplot(gs[:, 0])
    ax_b1 = fig.add_subplot(gs[0, 1])
    ax_b2 = fig.add_subplot(gs[1, 1])

    div_cmap = LinearSegmentedColormap.from_list(
        "klens_div_basin",
        [
            (0.00, "#0f766e"),
            (0.22, "#2dd4bf"),
            (0.40, "#ccfbf1"),
            (0.50, "#f8fafc"),
            (0.60, "#fef3c7"),
            (0.78, "#f59e0b"),
            (1.00, "#b91c1c"),
        ],
    )

    div_abs = max(0.25, float(np.percentile(np.abs(divergence), 96))) if divergence.size > 0 else 1.0
    norm_div = TwoSlopeNorm(vmin=-div_abs, vcenter=0.0, vmax=div_abs)
    xlim_a = (float(grid_x[0]), float(grid_x[-1]))
    ylim_a = (float(grid_y[0]), float(grid_y[-1]))

    im = ax_a.imshow(
        divergence,
        origin="lower",
        extent=[xlim_a[0], xlim_a[1], ylim_a[0], ylim_a[1]],
        cmap=div_cmap,
        norm=norm_div,
        aspect="auto",
        interpolation="bicubic",
        alpha=0.72,
        zorder=0,
    )
    cbar = fig.colorbar(im, ax=ax_a, fraction=0.042, pad=0.025, extend="both")
    cbar.set_label("← Contractive Sink (∇·v < 0)  |  Flow Divergence ∇·v  |  Repeller (∇·v > 0) →", fontsize=8.4)
    cbar.ax.tick_params(labelsize=8)

    stream_alpha = float(np.clip(0.28 + 0.62 * fit_conf, 0.28, 0.90))
    max_spd = float(np.max(speed)) if speed.size > 0 else 0.0
    if max_spd > 1e-9:
        lw_grid = 0.72 + 1.45 * (speed / max_spd)
        ax_a.streamplot(
            grid_x,
            grid_y,
            Vx,
            Vy,
            color=(0.12, 0.18, 0.28, stream_alpha),
            linewidth=lw_grid,
            density=1.22,
            arrowsize=1.05,
            arrowstyle="-|>",
            zorder=2,
        )
    else:
        ax_a.text(
            0.5,
            0.06,
            "Stationary / Zero-Velocity Field (||v|| = 0)",
            transform=ax_a.transAxes,
            ha="center",
            va="bottom",
            fontsize=8.5,
            color="#475569",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#f8fafc", edgecolor="#cbd5e1", alpha=0.92),
            zorder=6,
        )

    ax_a.plot(
        centroid_2d[:, 0],
        centroid_2d[:, 1],
        color="#0f172a",
        linestyle="--",
        linewidth=2.0,
        alpha=0.85,
        zorder=4,
    )
    ax_a.scatter(
        [centroid_2d[0, 0]],
        [centroid_2d[0, 1]],
        marker="D",
        s=42,
        facecolor="#fef08a",
        edgecolor="#0f172a",
        linewidth=1.1,
        zorder=5,
    )
    ax_a.scatter(
        [term_c[0]],
        [term_c[1]],
        marker="*",
        s=210,
        facecolor="#eab308",
        edgecolor="#0f172a",
        linewidth=1.2,
        zorder=7,
    )

    term_anchors: List[Tuple[float, float]] = []
    term_labels: List[str] = []
    term_colors: List[str] = []

    for i in range(N):
        act_t = np.where(appeared[:, i])[0]
        if len(act_t) == 0:
            continue
        is_ortho = i == ortho_idx
        col = "#dc2626" if is_ortho else SPEAKER_PALETTE[i % len(SPEAKER_PALETTE)]
        pts_i = traj_2d[act_t, i]
        if len(pts_i) >= 2:
            ax_a.plot(
                pts_i[:, 0],
                pts_i[:, 1],
                color=col,
                linewidth=2.3 if is_ortho else 1.75,
                alpha=0.92,
                zorder=5 if is_ortho else 4,
            )
        ax_a.scatter(
            [pts_i[0, 0]],
            [pts_i[0, 1]],
            marker="D",
            s=42,
            facecolor="white",
            edgecolor=col,
            linewidth=1.5,
            zorder=6,
        )
        if is_ortho:
            ax_a.scatter(
                [pts_i[-1, 0]],
                [pts_i[-1, 1]],
                marker="X",
                s=118,
                facecolor="#dc2626",
                edgecolor="white",
                linewidth=1.2,
                zorder=8,
            )
        else:
            ax_a.scatter(
                [pts_i[-1, 0]],
                [pts_i[-1, 1]],
                marker="o",
                s=76,
                facecolor=col,
                edgecolor="white",
                linewidth=1.2,
                zorder=7,
            )
        term_anchors.append((float(pts_i[-1, 0]), float(pts_i[-1, 1])))
        term_labels.append(short_speakers[i])
        term_colors.append("#b91c1c" if is_ortho else "#0f172a")

    label_pts = _place_non_overlapping_labels(
        term_anchors,
        xlim_a,
        ylim_a,
        avoid_points=[(float(term_c[0]), float(term_c[1]))],
    )
    for (ax_pt, ay_pt), (lx, ly), lbl, lcol in zip(term_anchors, label_pts, term_labels, term_colors):
        is_o_lbl = lcol == "#b91c1c"
        ax_a.annotate(
            lbl,
            xy=(ax_pt, ay_pt),
            xytext=(lx, ly),
            fontsize=8.2,
            fontweight="bold" if is_o_lbl else "normal",
            color=lcol,
            ha="center",
            va="center",
            arrowprops=dict(arrowstyle="-", color="#94a3b8", lw=0.75, alpha=0.8),
            bbox=dict(
                boxstyle="round,pad=0.18",
                facecolor="#fef2f2" if is_o_lbl else "white",
                edgecolor="#dc2626" if is_o_lbl else "#cbd5e1",
                linewidth=0.85,
                alpha=0.90,
            ),
            zorder=9,
        )

    occ_pts = np.asarray(term_anchors + [(float(term_c[0]), float(term_c[1]))], dtype=float)
    bx, by, bha, bva = _pick_quietest_corner(occ_pts, xlim_a, ylim_a)
    if fit_conf >= 0.70:
        badge_edge, badge_bg = "#0d9488", "#f0fdfa"
    elif fit_conf >= 0.40:
        badge_edge, badge_bg = "#d97706", "#fffbeb"
    else:
        badge_edge, badge_bg = "#dc2626", "#fef2f2"

    wf_str = f"{wf_err:.3f}" if wf_err is not None else "n/a (T<3)"
    badge_text = (
        f"Walk-Forward Fit Confidence: {fit_conf:.2f}\n"
        f"Rel. Err: {wf_str}  •  |λ₂|={l2_mag:.3f} (T_cert={t_cert})\n"
        f"Mean ∇·v={float(data['mean_divergence']):+.2f}  •  Stream α={stream_alpha:.2f}"
    )
    ax_a.text(
        bx,
        by,
        badge_text,
        transform=ax_a.transAxes,
        ha=bha,
        va=bva,
        fontsize=8.1,
        fontweight="bold",
        color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.38", facecolor=badge_bg, edgecolor=badge_edge, linewidth=1.35, alpha=0.95),
        zorder=10,
    )

    legend_handles = [
        Line2D([0], [0], marker="D", color="none", markerfacecolor="white", markeredgecolor="#334155", markersize=5.5, label="Start"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor="#2563eb", markeredgecolor="white", markersize=6.5, label="End"),
        Line2D([0], [0], marker="X", color="none", markerfacecolor="#dc2626", markeredgecolor="white", markersize=7.0, label="Orthogonal"),
        Line2D([0], [0], marker="*", color="#0f172a", linestyle="--", markerfacecolor="#eab308", markeredgecolor="#0f172a", markersize=8.5, label="Consensus z̄(t)"),
    ]
    leg_loc = "lower left" if (bva == "top" and bha == "right") else ("lower right" if bva == "top" else "upper left")
    ax_a.legend(handles=legend_handles, loc=leg_loc, fontsize=7.8, framealpha=0.92, ncol=2, columnspacing=1.0, handletextpad=0.4)

    has_poles = poles.get("pc1_neg") != "Pole A"
    pc1_pct = f"{evr[0] * 100:.0f}%"
    pc2_pct = f"{evr[1] * 100:.0f}%"
    if has_poles:
        ax_a.set_xlabel(f"← {poles['pc1_neg']}  |  PC1 ({pc1_pct})  |  {poles['pc1_pos']} →", fontsize=8.8)
        ax_a.set_ylabel(f"← {poles['pc2_neg']}  |  PC2 ({pc2_pct})  |  {poles['pc2_pos']} →", fontsize=8.8)
    else:
        ax_a.set_xlabel(f"PC1 ({pc1_pct} var)", fontsize=9.0)
        ax_a.set_ylabel(f"PC2 ({pc2_pct} var)", fontsize=9.0)

    ax_a.set_xlim(xlim_a)
    ax_a.set_ylim(ylim_a)
    ax_a.grid(True, linestyle=":", alpha=0.35, color="#64748b")
    ax_a.set_title(
        "A. Koopman Dynamical Phase-Portrait & Basin Streamlines (∇·v Heatmap + Flow)",
        fontsize=10.8,
        fontweight="bold",
        pad=10,
        color="#0f172a",
    )

    rp = data["radial_profile"]
    rp_r = np.asarray(rp["radii"], dtype=float)
    rp_m = np.asarray(rp["mean_v_rad"], dtype=float)
    rp_s = np.asarray(rp["std_v_rad"], dtype=float)
    disp_list = list(data["speaker_displacements"])

    spk_r = [float(item["radius"]) for item in disp_list]
    spk_vr_obs = [float(item["obs_v_rad"]) for item in disp_list]
    all_y_b1 = list(rp_m + rp_s) + list(rp_m - rp_s) + spk_vr_obs + [-0.15, 0.15]
    y_lo_b1 = min(all_y_b1) * 1.22 - 0.06
    raw_hi_b1 = max(all_y_b1)
    y_hi_b1 = max(raw_hi_b1 * 1.38 + 0.12, 0.30 * abs(y_lo_b1))

    ax_b1.axhspan(y_lo_b1, 0.0, color="#ecfdf5", alpha=0.75, zorder=0)
    ax_b1.axhspan(0.0, y_hi_b1, color="#fffbeb", alpha=0.75, zorder=0)
    ax_b1.axhline(0.0, color="#334155", linestyle="--", linewidth=1.15, zorder=2)

    if len(rp_r) >= 2:
        ax_b1.fill_between(rp_r, rp_m - rp_s, rp_m + rp_s, color="#0d9488", alpha=0.20, zorder=2, label="±1σ Azimuthal Spread")
        ax_b1.plot(rp_r, rp_m, color="#0f766e", linewidth=2.3, marker="o", markersize=4.5, zorder=4, label="Learned Koopman v_rad(r)")
    elif len(rp_r) == 1:
        ax_b1.scatter(rp_r, rp_m, color="#0f766e", s=45, zorder=4, label="Learned Koopman v_rad(r)")

    if disp_list:
        for item in disp_list:
            s_idx = int(item["speaker_idx"])
            is_o = bool(item["is_orthogonal"])
            scol = "#dc2626" if is_o else SPEAKER_PALETTE[s_idx % len(SPEAKER_PALETTE)]
            ax_b1.scatter(
                [float(item["radius"])],
                [float(item["obs_v_rad"])],
                marker="X" if is_o else "o",
                s=68 if is_o else 46,
                facecolor=scol,
                edgecolor="white",
                linewidth=0.9,
                zorder=6,
            )
        ax_b1.scatter([], [], marker="o", s=42, facecolor="#475569", edgecolor="white", label="Observed Speaker v_rad")

    c_frac_pct = float(data["contractive_area_fraction"]) * 100.0
    c_div = float(data["center_divergence"])
    regime_lbl = "Attractor Sink" if c_div < -0.05 else ("Repeller / Saddle" if c_div > 0.05 else "Neutral / Marginal")
    ax_b1.text(
        0.98,
        0.95,
        f"Basin Regime: {regime_lbl}\nContractive Area: {c_frac_pct:.0f}%  •  Center ∇·v={c_div:+.2f}",
        transform=ax_b1.transAxes,
        ha="right",
        va="top",
        fontsize=7.9,
        fontweight="bold",
        color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor="#94a3b8", alpha=0.93),
        zorder=8,
    )
    ax_b1.text(0.02, 0.05, "↓ Inward Basin Pull (Contractive)", transform=ax_b1.transAxes, fontsize=7.8, color="#047857", fontweight="bold")
    ax_b1.text(0.02, 0.93, "↑ Outward Drift (Expansive)", transform=ax_b1.transAxes, va="top", fontsize=7.8, color="#b45309", fontweight="bold")

    ax_b1.set_ylim(y_lo_b1, y_hi_b1)
    if len(rp_r) > 0:
        ax_b1.set_xlim(0.0, max(float(np.max(rp_r)), max(spk_r) if spk_r else 0.5) * 1.06)
    ax_b1.set_xlabel("Distance r from Consensus Centroid z̄(T)", fontsize=8.8)
    ax_b1.set_ylabel("Radial Velocity v_rad = v · r̂", fontsize=8.8)
    ax_b1.legend(loc="lower right", fontsize=7.5, framealpha=0.92)
    ax_b1.grid(True, linestyle=":", alpha=0.4)
    ax_b1.set_title(
        "B1. Radial Contraction Profile & Basin Stability",
        fontsize=10.4,
        fontweight="bold",
        pad=8,
        color="#0f172a",
    )

    b2_pts: List[Tuple[float, float]] = [(float(term_c[0]), float(term_c[1]))]
    for item in disp_list:
        sx, sy = item["start_2d"]
        ox, oy = item["obs_delta_2d"]
        px, py = item["pred_delta_2d"]
        b2_pts.extend([(sx, sy), (sx + ox, sy + oy), (sx + px, sy + py)])
    b2_arr = np.asarray(b2_pts, dtype=float)
    bx_min, bx_max = float(np.min(b2_arr[:, 0])), float(np.max(b2_arr[:, 0]))
    by_min, by_max = float(np.min(b2_arr[:, 1])), float(np.max(b2_arr[:, 1]))
    b_sx = max(bx_max - bx_min, 0.35)
    b_sy = max(by_max - by_min, 0.35)
    xlim_b2 = (bx_min - 0.18 * b_sx, bx_max + 0.18 * b_sx)
    ylim_b2 = (by_min - 0.20 * b_sy, by_max + 0.22 * b_sy)

    ax_b2.axvline(term_c[0], color="#cbd5e1", linestyle=":", linewidth=1.0, zorder=1)
    ax_b2.axhline(term_c[1], color="#cbd5e1", linestyle=":", linewidth=1.0, zorder=1)
    ax_b2.scatter([term_c[0]], [term_c[1]], marker="*", s=135, facecolor="#eab308", edgecolor="#0f172a", linewidth=0.9, zorder=3)

    b2_label_anchors: List[Tuple[float, float]] = []
    b2_label_texts: List[str] = []
    b2_label_cols: List[str] = []

    for item in disp_list:
        sx, sy = float(item["start_2d"][0]), float(item["start_2d"][1])
        ox, oy = float(item["obs_delta_2d"][0]), float(item["obs_delta_2d"][1])
        px, py = float(item["pred_delta_2d"][0]), float(item["pred_delta_2d"][1])
        is_o = bool(item["is_orthogonal"])
        obs_col = "#dc2626" if is_o else "#0f172a"

        ax_b2.scatter([sx], [sy], marker="o", s=34, facecolor="white", edgecolor="#475569", linewidth=1.1, zorder=4)
        if math.hypot(ox, oy) > 1e-6:
            ax_b2.annotate(
                "",
                xy=(sx + ox, sy + oy),
                xytext=(sx, sy),
                arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.30", color=obs_col, lw=2.0, shrinkA=2, shrinkB=1),
                zorder=6,
            )
        if math.hypot(px, py) > 1e-6:
            ax_b2.annotate(
                "",
                xy=(sx + px, sy + py),
                xytext=(sx, sy),
                arrowprops=dict(
                    arrowstyle="-|>,head_length=0.52,head_width=0.28",
                    color="#0d9488",
                    lw=1.75,
                    linestyle="--",
                    alpha=0.92,
                    shrinkA=2,
                    shrinkB=1,
                ),
                zorder=5,
            )

        b2_label_anchors.append((sx, sy))
        b2_label_texts.append(str(item["short_speaker"]))
        b2_label_cols.append("#b91c1c" if is_o else "#334155")

    b2_avoid: List[Tuple[float, float]] = [(float(term_c[0]), float(term_c[1]))]
    for item in disp_list:
        sx, sy = float(item["start_2d"][0]), float(item["start_2d"][1])
        ox, oy = float(item["obs_delta_2d"][0]), float(item["obs_delta_2d"][1])
        b2_avoid.append((sx + ox, sy + oy))

    b2_placed = _place_non_overlapping_labels(
        b2_label_anchors,
        xlim_b2,
        ylim_b2,
        avoid_points=b2_avoid,
        min_dx_frac=0.17,
        min_dy_frac=0.095,
    )
    for (ax_pt, ay_pt), (lx, ly), lbl, lcol in zip(b2_label_anchors, b2_placed, b2_label_texts, b2_label_cols):
        ax_b2.annotate(
            lbl,
            xy=(ax_pt, ay_pt),
            xytext=(lx, ly),
            fontsize=7.3,
            fontweight="bold" if lcol == "#b91c1c" else "normal",
            color=lcol,
            ha="center",
            va="center",
            arrowprops=dict(arrowstyle="-", color="#cbd5e1", lw=0.65),
            bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="#e2e8f0", alpha=0.88),
            zorder=8,
        )

    fid = data["displacement_fidelity"]
    step_tag = f"Causal R{resolved_rounds[-2]}→R{resolved_rounds[-1]}" if fid["is_causal"] else f"In-Sample R{resolved_rounds[-2]}→R{resolved_rounds[-1]}"
    fid_txt = f"{step_tag}\nMean cos(Δz, Δẑ): {float(fid['mean_cosine']):+.2f}"
    ax_b2.text(
        0.98,
        0.96,
        fid_txt,
        transform=ax_b2.transAxes,
        ha="right",
        va="top",
        fontsize=7.8,
        fontweight="bold",
        color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#f8fafc", edgecolor="#0d9488", alpha=0.93),
        zorder=9,
    )

    b2_handles = [
        Line2D([0], [0], color="#0f172a", lw=2.0, label="Observed Δz"),
        Line2D([0], [0], color="#0d9488", lw=1.8, linestyle="--", label="Koopman Predicted Δẑ"),
    ]
    ax_b2.legend(handles=b2_handles, loc="lower left", fontsize=7.6, framealpha=0.92)
    ax_b2.set_xlim(xlim_b2)
    ax_b2.set_ylim(ylim_b2)
    ax_b2.set_xlabel("PC1 Coordinate", fontsize=8.8)
    ax_b2.set_ylabel("PC2 Coordinate", fontsize=8.8)
    ax_b2.grid(True, linestyle=":", alpha=0.4)
    ax_b2.set_title(
        "B2. Empirical vs. 1-Step Koopman Displacements (Δz vs. Δẑ)",
        fontsize=10.4,
        fontweight="bold",
        pad=8,
        color="#0f172a",
    )

    synth = source.latest_metrics.topic_synthesis if (hasattr(source, "latest_metrics") and source.latest_metrics) else None
    subtitle = (
        f"Center of Disagreement: {synth.center_of_disagreement}  •  {N} Speakers across {T} Rounds (2D PCA {(evr[0] + evr[1]) * 100:.1f}% Var)"
        if (synth and synth.center_of_disagreement)
        else f"Koopman EDMD Flow Field in PC1×PC2 ({(evr[0] + evr[1]) * 100:.1f}% Var)  •  {N} Agents across {T} Rounds"
    )
    fig.suptitle(title, fontsize=13.5, fontweight="bold", y=0.955, color="#0f172a")
    fig.text(0.5, 0.912, subtitle, ha="center", fontsize=9.8, style="italic", color="#475569")

    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        fig.savefig(output_path, dpi=dpi)
    if show:
        plt.show()
    else:
        plt.close(fig)
    return fig
