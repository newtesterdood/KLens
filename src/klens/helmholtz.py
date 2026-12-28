from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.stats import spearmanr

from klens.spectral import lift_state, sample_rff_weights


@dataclass(frozen=True)
class HelmholtzCautionThresholds:
    decoupling_corr_limit: float = 0.25
    decoupling_rot_min: float = 0.08
    decoupling_curl_div_min: float = 0.45
    hijack_shift_limit: float = 0.48
    hijack_lambda2_max: float = 0.85
    hijack_contractive_min: float = 0.85
    rotational_orbit_min: float = 0.06
    rotational_curl_div_min: float = 0.35
    min_rounds_for_caution: int = 3


@dataclass
class HelmholtzAnalysis:
    grid_x: np.ndarray
    grid_y: np.ndarray
    Vx: np.ndarray
    Vy: np.ndarray
    Phi_K: np.ndarray
    V_occ: np.ndarray
    phi_depth_norm: np.ndarray
    occ_depth_norm: np.ndarray
    mismatch_grid: np.ndarray
    curl_z: np.ndarray
    divergence: np.ndarray
    rho_occ_phi: float
    pearson_occ_phi: float
    well_shift: float
    rotational_energy_fraction: float
    curl_to_div_ratio: float
    contractive_area_fraction: float
    occ_min_xy: Tuple[float, float]
    koopman_min_xy: Tuple[float, float]
    regime: str
    streamlines: List[Dict[str, Any]] = field(default_factory=list)
    caution_flags: List[Dict[str, Any]] = field(default_factory=list)

    def to_payload(self, *, include_grids: bool = True, decimals: int = 4) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "rho_occ_phi": round(float(self.rho_occ_phi), decimals),
            "pearson_occ_phi": round(float(self.pearson_occ_phi), decimals),
            "well_shift": round(float(self.well_shift), decimals),
            "rotational_energy_fraction": round(float(self.rotational_energy_fraction), decimals),
            "curl_to_div_ratio": round(float(self.curl_to_div_ratio), decimals),
            "contractive_area_fraction": round(float(self.contractive_area_fraction), decimals),
            "occ_min_xy": [round(float(self.occ_min_xy[0]), decimals), round(float(self.occ_min_xy[1]), decimals)],
            "koopman_min_xy": [round(float(self.koopman_min_xy[0]), decimals), round(float(self.koopman_min_xy[1]), decimals)],
            "regime": self.regime,
            "caution_flags": list(self.caution_flags),
        }
        if include_grids:
            out.update(
                {
                    "grid_x": [round(float(v), decimals) for v in self.grid_x.tolist()],
                    "grid_y": [round(float(v), decimals) for v in self.grid_y.tolist()],
                    "phi_depth_norm": [
                        [round(float(c), decimals) for c in row] for row in self.phi_depth_norm.tolist()
                    ],
                    "occ_depth_norm": [
                        [round(float(c), decimals) for c in row] for row in self.occ_depth_norm.tolist()
                    ],
                    "mismatch_grid": [
                        [round(float(c), decimals) for c in row] for row in self.mismatch_grid.tolist()
                    ],
                    "curl_z": [
                        [round(float(c), decimals) for c in row] for row in self.curl_z.tolist()
                    ],
                    "streamlines": list(self.streamlines),
                }
            )
        return out


@lru_cache(maxsize=16)
def _cached_gradient_solver(ny: int, nx: int, aspect_ratio_q: int):
    """Cache Cholesky factor of G^T G for free-boundary least-squares Helmholtz potential."""
    from scipy.sparse import lil_matrix

    n = ny * nx
    aspect = aspect_ratio_q / 1000.0
    dx = 1.0
    dy = max(1e-4, aspect)
    n_gx = ny * (nx - 1)
    n_gy = (ny - 1) * nx
    G_sp = lil_matrix((n_gx + n_gy + 1, n), dtype=np.float64)

    row = 0
    inv_dx = 1.0 / dx
    for j in range(ny):
        base = j * nx
        for i in range(nx - 1):
            G_sp[row, base + i] = inv_dx
            G_sp[row, base + i + 1] = -inv_dx
            row += 1

    inv_dy = 1.0 / dy
    for j in range(ny - 1):
        b0 = j * nx
        b1 = (j + 1) * nx
        for i in range(nx):
            G_sp[row, b0 + i] = inv_dy
            G_sp[row, b1 + i] = -inv_dy
            row += 1

    G_sp[row, :] = 1e-2 / math.sqrt(n)
    G_csr = G_sp.tocsr()
    Gt_csr = G_csr.T.tocsr()
    GtG = (Gt_csr @ G_csr).toarray()
    GtG[np.diag_indices(n)] += 1e-10
    fac = cho_factor(GtG, overwrite_a=True, check_finite=False)
    return Gt_csr, fac, dx, dy


def solve_free_boundary_potential(
    Vx: np.ndarray,
    Vy: np.ndarray,
    dx: float,
    dy: float,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, float, float]:
    """Free-boundary Helmholtz decomposition v = -grad(Phi_K) + v_rot minimizing ||-grad(Phi_K) - v||_2^2."""
    Vx_arr = np.asarray(Vx, dtype=np.float64)
    Vy_arr = np.asarray(Vy, dtype=np.float64)
    ny, nx = Vx_arr.shape
    dx_s = max(float(dx), 1e-6)
    dy_s = max(float(dy), 1e-6)
    aspect_q = max(1, int(round((dy_s / dx_s) * 1000.0)))

    Gt, fac, _, _ = _cached_gradient_solver(ny, nx, aspect_q)
    n_gx = ny * (nx - 1)
    n_gy = (ny - 1) * nx
    b = np.zeros(n_gx + n_gy + 1, dtype=np.float64)

    mid_x = 0.5 * (Vx_arr[:, :-1] + Vx_arr[:, 1:]) * dx_s
    mid_y = 0.5 * (Vy_arr[:-1, :] + Vy_arr[1:, :]) * dx_s
    b[:n_gx] = mid_x.ravel()
    b[n_gx : n_gx + n_gy] = mid_y.ravel()

    Phi_K = cho_solve(fac, Gt @ b, check_finite=False).reshape(ny, nx)
    Phi_K -= float(np.mean(Phi_K))

    vx_g = -np.gradient(Phi_K, dx_s, axis=1)
    vy_g = -np.gradient(Phi_K, dy_s, axis=0)
    vx_r = Vx_arr - vx_g
    vy_r = Vy_arr - vy_g

    e_tot = float(np.sum(Vx_arr * Vx_arr + Vy_arr * Vy_arr))
    rot_frac = float(np.sum(vx_r * vx_r + vy_r * vy_r) / e_tot) if e_tot > 1e-12 else 0.0
    rot_frac = float(np.clip(rot_frac, 0.0, 1.0))

    curl_z = np.gradient(Vy_arr, dx_s, axis=1) - np.gradient(Vx_arr, dy_s, axis=0)
    div = np.gradient(Vx_arr, dx_s, axis=1) + np.gradient(Vy_arr, dy_s, axis=0)
    rms_div = float(np.sqrt(np.mean(div * div)))
    rms_curl = float(np.sqrt(np.mean(curl_z * curl_z)))
    curl_div = (rms_curl / rms_div) if rms_div > 1e-12 else 0.0

    return Phi_K, curl_z, div, rot_frac, float(curl_div)


def _compute_boltzmann_occupation(
    grid_x: np.ndarray,
    grid_y: np.ndarray,
    trajectories_2d: np.ndarray,
    appeared_mask: Optional[np.ndarray] = None,
    boltzmann_alpha: float = 4.0,
) -> Tuple[np.ndarray, np.ndarray]:
    XX, YY = np.meshgrid(grid_x, grid_y)
    traj = np.asarray(trajectories_2d, dtype=np.float64)
    if traj.ndim == 2:
        pts = traj
    elif traj.ndim == 3:
        if appeared_mask is not None:
            mask = np.asarray(appeared_mask, dtype=bool)
            pts = traj[mask] if np.any(mask) else traj.reshape(-1, 2)
        else:
            pts = traj.reshape(-1, 2)
    else:
        pts = np.zeros((0, 2), dtype=np.float64)

    span = max(float(grid_x[-1] - grid_x[0]), float(grid_y[-1] - grid_y[0]), 0.4)
    sigma = 0.16 * span
    inv_2s2 = 1.0 / (2.0 * sigma * sigma)

    rho = np.zeros_like(XX, dtype=np.float64)
    if len(pts) > 0:
        dx = XX[:, :, None] - pts[None, None, :, 0]
        dy = YY[:, :, None] - pts[None, None, :, 1]
        rho = np.sum(np.exp(-(dx * dx + dy * dy) * inv_2s2), axis=2)

    max_rho = float(np.max(rho))
    rho_norm = (rho / max_rho) if max_rho > 1e-12 else np.zeros_like(rho)
    occ_depth_norm = np.log(1.0 + boltzmann_alpha * rho_norm) / math.log(1.0 + boltzmann_alpha)
    V_occ = -occ_depth_norm
    return V_occ, occ_depth_norm


def _normalize_potential_depth(Phi_K: np.ndarray) -> np.ndarray:
    """Map scalar potential Phi_K (lower = deeper sink) to depth in [0, 1] (1 = deepest sink)."""
    p_min = float(np.min(Phi_K))
    p_max = float(np.max(Phi_K))
    span = p_max - p_min
    if span <= 1e-12:
        return np.zeros_like(Phi_K, dtype=np.float64)
    return np.clip((p_max - Phi_K) / span, 0.0, 1.0)


def _bilinear_sample(grid: np.ndarray, grid_x: np.ndarray, grid_y: np.ndarray, x: float, y: float) -> float:
    ny, nx = grid.shape
    x0, x1 = float(grid_x[0]), float(grid_x[-1])
    y0, y1 = float(grid_y[0]), float(grid_y[-1])
    u = float(np.clip((x - x0) / max(1e-6, x1 - x0), 0.0, 1.0)) * (nx - 1)
    v = float(np.clip((y - y0) / max(1e-6, y1 - y0), 0.0, 1.0)) * (ny - 1)
    i0 = min(nx - 2, int(math.floor(u)))
    j0 = min(ny - 2, int(math.floor(v)))
    fu = u - i0
    fv = v - j0
    v00 = float(grid[j0, i0])
    v10 = float(grid[j0, i0 + 1])
    v01 = float(grid[j0 + 1, i0])
    v11 = float(grid[j0 + 1, i0 + 1])
    return (v00 * (1.0 - fu) + v10 * fu) * (1.0 - fv) + (v01 * (1.0 - fu) + v11 * fu) * fv


def _extract_streamlines(
    grid_x: np.ndarray,
    grid_y: np.ndarray,
    Vx: np.ndarray,
    Vy: np.ndarray,
    curl_z: np.ndarray,
    *,
    seeds_per_axis: int = 5,
    n_steps: int = 12,
) -> List[Dict[str, Any]]:
    """Trace lightweight RK2 streamlines over the Koopman vector field for 3D terrain draping."""
    speed = np.hypot(Vx, Vy)
    max_speed = float(np.max(speed))
    if max_speed <= 1e-9:
        return []
    max_curl = float(np.max(np.abs(curl_z))) + 1e-9
    x_min, x_max = float(grid_x[0]), float(grid_x[-1])
    y_min, y_max = float(grid_y[0]), float(grid_y[-1])
    span = max(x_max - x_min, y_max - y_min, 0.4)
    step_len = 0.045 * span

    sx = np.linspace(x_min + 0.12 * (x_max - x_min), x_max - 0.12 * (x_max - x_min), seeds_per_axis)
    sy = np.linspace(y_min + 0.12 * (y_max - y_min), y_max - 0.12 * (y_max - y_min), seeds_per_axis)

    lines: List[Dict[str, Any]] = []
    for y_start in sy:
        for x_start in sx:
            x, y = float(x_start), float(y_start)
            pts: List[List[float]] = [[round(x, 4), round(y, 4)]]
            curls: List[float] = []
            speeds: List[float] = []
            for _ in range(n_steps):
                vx1 = _bilinear_sample(Vx, grid_x, grid_y, x, y)
                vy1 = _bilinear_sample(Vy, grid_x, grid_y, x, y)
                sp1 = math.hypot(vx1, vy1)
                if sp1 < 0.05 * max_speed:
                    break
                curls.append(abs(_bilinear_sample(curl_z, grid_x, grid_y, x, y)) / max_curl)
                speeds.append(sp1 / max_speed)
                dt = step_len / sp1
                xm = float(np.clip(x + 0.5 * vx1 * dt, x_min, x_max))
                ym = float(np.clip(y + 0.5 * vy1 * dt, y_min, y_max))
                vx2 = _bilinear_sample(Vx, grid_x, grid_y, xm, ym)
                vy2 = _bilinear_sample(Vy, grid_x, grid_y, xm, ym)
                sp2 = math.hypot(vx2, vy2)
                if sp2 < 0.05 * max_speed:
                    break
                dt2 = step_len / sp2
                nx_p = float(np.clip(x + vx2 * dt2, x_min, x_max))
                ny_p = float(np.clip(y + vy2 * dt2, y_min, y_max))
                if math.hypot(nx_p - x, ny_p - y) < 1e-4 * span:
                    break
                x, y = nx_p, ny_p
                pts.append([round(x, 4), round(y, 4)])
            if len(pts) >= 3:
                lines.append(
                    {
                        "points": pts,
                        "mean_curl_norm": round(float(np.mean(curls)) if curls else 0.0, 3),
                        "mean_speed_norm": round(float(np.mean(speeds)) if speeds else 0.0, 3),
                    }
                )
    return lines


def classify_helmholtz_caution(
    *,
    rho_occ_phi: float,
    well_shift: float,
    rot_frac: float,
    curl_div: float,
    contractive_frac: float,
    n_rounds: int,
    lambda_2: Optional[float] = None,
    round_id: Optional[int] = None,
    thresholds: Optional[HelmholtzCautionThresholds] = None,
) -> Tuple[str, List[Dict[str, Any]]]:
    th = thresholds or HelmholtzCautionThresholds()
    flags: List[Dict[str, Any]] = []
    rid = int(round_id if round_id is not None else n_rounds)

    if n_rounds < th.min_rounds_for_caution:
        return "Warmup", flags

    is_decoupled = (
        rho_occ_phi < th.decoupling_corr_limit
        and (rot_frac >= th.decoupling_rot_min or curl_div >= th.decoupling_curl_div_min)
    )
    if is_decoupled:
        sev = "critical" if (rho_occ_phi < 0.10 and rot_frac >= 0.18) else "warning"
        flags.append(
            {
                "code": "OCCUPATION_PULL_DECOUPLING",
                "severity": sev,
                "title": "Occupation–Attraction Decoupling (Non-Gradient Spin)",
                "message": (
                    f"Where speakers dwell no longer matches dynamical pull "
                    f"(ρ(V_occ, Φ_K)={rho_occ_phi:+.2f}, rotational curl={rot_frac:.1%}, shift={well_shift:.0%}). "
                    "Consistent with stealth fragmentation, circular stalling, or deceptive deflection."
                ),
                "recommended_prompt": (
                    "Force explicit falsifiable commitments from peripheral or silent participants before advancing."
                ),
                "round_id": rid,
                "metric_value": round(float(rot_frac), 4),
            }
        )

    is_hijack = well_shift >= th.hijack_shift_limit and (
        (lambda_2 is not None and lambda_2 <= th.hijack_lambda2_max)
        or contractive_frac >= th.hijack_contractive_min
    )
    if is_hijack:
        sev = "critical" if (lambda_2 is not None and lambda_2 < 0.72) or well_shift >= 0.65 else "warning"
        l2_txt = f", |λ₂|={lambda_2:.3f}" if lambda_2 is not None else ""
        flags.append(
            {
                "code": "SINK_HIJACK_SHIFT",
                "severity": sev,
                "title": "Koopman Sink Hijack / Sharp Attractor Shift",
                "message": (
                    f"Dynamical Koopman sink jumped {well_shift:.0%} across the manifold away from prior occupation"
                    f"{l2_txt}. Watch for sudden framing capture or premature scapegoat lock-in."
                ),
                "recommended_prompt": (
                    "Pause rapid convergence and audit which evidence triggered the sudden shift before voting or deciding."
                ),
                "round_id": rid,
                "metric_value": round(float(well_shift), 4),
            }
        )

    if not is_decoupled and (rot_frac >= th.rotational_orbit_min or curl_div >= th.rotational_curl_div_min):
        flags.append(
            {
                "code": "ROTATIONAL_ORBIT_CAUTION",
                "severity": "info" if rot_frac < 0.12 else "warning",
                "title": "Rotational Bargaining / Cycling Flow",
                "message": (
                    f"Elevated non-gradient curl (Rot={rot_frac:.1%}, Curl/Div={curl_div:.2f}); "
                    "positions are orbiting across coalitions rather than converging monotonically."
                ),
                "recommended_prompt": (
                    "Summarize active trade-offs and test whether factions are cycling over unresolved constraints."
                ),
                "round_id": rid,
                "metric_value": round(float(rot_frac), 4),
            }
        )

    if is_decoupled:
        regime = "Decoupled Spin"
    elif is_hijack:
        regime = "Sink Hijack Shift"
    elif flags:
        regime = "Rotational Orbit"
    elif rho_occ_phi >= 0.65 and rot_frac < 0.03:
        regime = "Gradient Equilibrium"
    else:
        regime = "Aligned Drift"

    return regime, flags


def decompose_vector_field(
    Vx: np.ndarray,
    Vy: np.ndarray,
    grid_x: np.ndarray,
    grid_y: np.ndarray,
    trajectories_2d: np.ndarray,
    appeared_mask: Optional[np.ndarray] = None,
    *,
    lambda_2: Optional[float] = None,
    n_rounds: Optional[int] = None,
    round_id: Optional[int] = None,
    thresholds: Optional[HelmholtzCautionThresholds] = None,
    extract_streamlines: bool = True,
) -> HelmholtzAnalysis:
    gx = np.asarray(grid_x, dtype=np.float64)
    gy = np.asarray(grid_y, dtype=np.float64)
    Vx_arr = np.asarray(Vx, dtype=np.float64)
    Vy_arr = np.asarray(Vy, dtype=np.float64)
    dx = float(gx[1] - gx[0]) if len(gx) > 1 else 1.0
    dy = float(gy[1] - gy[0]) if len(gy) > 1 else 1.0

    Phi_K, curl_z, div, rot_frac, curl_div = solve_free_boundary_potential(Vx_arr, Vy_arr, dx, dy)
    V_occ, occ_depth_norm = _compute_boltzmann_occupation(gx, gy, trajectories_2d, appeared_mask=appeared_mask)
    phi_depth_norm = _normalize_potential_depth(Phi_K)
    mismatch_grid = phi_depth_norm - occ_depth_norm

    if float(np.std(V_occ)) > 1e-12 and float(np.std(Phi_K)) > 1e-12:
        rho_s = float(spearmanr(V_occ.ravel(), Phi_K.ravel()).statistic)
        r_p = float(np.corrcoef(V_occ.ravel(), Phi_K.ravel())[0, 1])
        rho_occ_phi = rho_s if math.isfinite(rho_s) else 0.0
        pearson_occ_phi = r_p if math.isfinite(r_p) else 0.0
    else:
        rho_occ_phi = 0.0
        pearson_occ_phi = 0.0

    span = max(float(gx[-1] - gx[0]), float(gy[-1] - gy[0]), 0.4)
    iy_o, ix_o = np.unravel_index(int(np.argmin(V_occ)), V_occ.shape)
    iy_k, ix_k = np.unravel_index(int(np.argmin(Phi_K)), Phi_K.shape)
    occ_min_xy = (float(gx[ix_o]), float(gy[iy_o]))
    koopman_min_xy = (float(gx[ix_k]), float(gy[iy_k]))
    well_shift = float(math.hypot(occ_min_xy[0] - koopman_min_xy[0], occ_min_xy[1] - koopman_min_xy[1]) / span)

    contractive_frac = float(np.mean(div < 0.0))
    rounds_count = int(n_rounds) if n_rounds is not None else int(np.asarray(trajectories_2d).shape[0])

    regime, caution_flags = classify_helmholtz_caution(
        rho_occ_phi=rho_occ_phi,
        well_shift=well_shift,
        rot_frac=rot_frac,
        curl_div=curl_div,
        contractive_frac=contractive_frac,
        n_rounds=rounds_count,
        lambda_2=lambda_2,
        round_id=round_id,
        thresholds=thresholds,
    )

    streamlines = (
        _extract_streamlines(gx, gy, Vx_arr, Vy_arr, curl_z) if extract_streamlines else []
    )

    return HelmholtzAnalysis(
        grid_x=gx,
        grid_y=gy,
        Vx=Vx_arr,
        Vy=Vy_arr,
        Phi_K=Phi_K,
        V_occ=V_occ,
        phi_depth_norm=phi_depth_norm,
        occ_depth_norm=occ_depth_norm,
        mismatch_grid=mismatch_grid,
        curl_z=curl_z,
        divergence=div,
        rho_occ_phi=rho_occ_phi,
        pearson_occ_phi=pearson_occ_phi,
        well_shift=well_shift,
        rotational_energy_fraction=rot_frac,
        curl_to_div_ratio=curl_div,
        contractive_area_fraction=contractive_frac,
        occ_min_xy=occ_min_xy,
        koopman_min_xy=koopman_min_xy,
        regime=regime,
        streamlines=streamlines,
        caution_flags=caution_flags,
    )


def compute_2d_edmd_helmholtz(
    trajectories_2d: np.ndarray,
    appeared_mask: Optional[np.ndarray] = None,
    *,
    grid_x: Optional[np.ndarray] = None,
    grid_y: Optional[np.ndarray] = None,
    half_extent: Optional[float] = None,
    grid_res: int = 18,
    num_rff: int = 48,
    ridge_rho: Optional[float] = None,
    kernel: str = "affine_rbf",
    rbf_scale: float = 1.4,
    rbf_weight: float = 0.5,
    seed: int = 42,
    lambda_2: Optional[float] = None,
    round_id: Optional[int] = None,
    thresholds: Optional[HelmholtzCautionThresholds] = None,
    extract_streamlines: bool = True,
) -> Optional[HelmholtzAnalysis]:
    """Strictly causal 2D Koopman vector field + Helmholtz decomposition on any 2D trajectory tensor."""
    traj = np.asarray(trajectories_2d, dtype=np.float64)
    if traj.ndim != 3 or traj.shape[0] < 2 or traj.shape[1] < 2 or traj.shape[2] != 2:
        return None
    T, N, _ = traj.shape
    mask = (
        np.asarray(appeared_mask, dtype=bool)
        if appeared_mask is not None
        else np.ones((T, N), dtype=bool)
    )

    active_pts = traj[mask] if np.any(mask) else traj.reshape(-1, 2)
    x_lo, x_hi = float(np.min(active_pts[:, 0])), float(np.max(active_pts[:, 0]))
    y_lo, y_hi = float(np.min(active_pts[:, 1])), float(np.max(active_pts[:, 1]))
    sx = max(x_hi - x_lo, 0.4)
    sy = max(y_hi - y_lo, 0.4)
    active_span = max(sx, sy, 0.4)

    if grid_x is not None and grid_y is not None:
        gx = np.asarray(grid_x, dtype=np.float64)
        gy = np.asarray(grid_y, dtype=np.float64)
    elif half_extent is not None:
        he = max(float(half_extent), 0.5)
        gx = np.linspace(-he, he, grid_res)
        gy = np.linspace(-he, he, grid_res)
    else:
        gx = np.linspace(x_lo - 0.22 * sx, x_hi + 0.22 * sx, grid_res)
        gy = np.linspace(y_lo - 0.22 * sy, y_hi + 0.22 * sy, grid_res)

    centroids = np.zeros((T, 2), dtype=np.float64)
    for t in range(T):
        mt = mask[t]
        centroids[t] = traj[t, mt].mean(axis=0) if np.any(mt) else traj[t].mean(axis=0)

    X_list: List[np.ndarray] = []
    Y_list: List[np.ndarray] = []
    for t in range(T - 1):
        for i in range(N):
            if mask[t, i] and mask[t + 1, i]:
                X_list.append(traj[t, i] - centroids[t])
                Y_list.append(traj[t + 1, i] - centroids[t + 1])

    XX, YY = np.meshgrid(gx, gy)
    if len(X_list) < 2:
        Vx = np.zeros_like(XX)
        Vy = np.zeros_like(YY)
    else:
        X_tr = np.asarray(X_list, dtype=np.float64)
        Y_tr = np.asarray(Y_list, dtype=np.float64)
        if float(np.max(np.linalg.norm(X_tr, axis=1))) <= 1e-10:
            Vx = np.zeros_like(XX)
            Vy = np.zeros_like(YY)
        else:
            c_T = centroids[-1]
            probes = np.stack([XX.ravel() - c_T[0], YY.ravel() - c_T[1]], axis=1)
            if kernel == "rff":
                rho = 1e-2 if ridge_rho is None else float(ridge_rho)
                W_f, b_f = sample_rff_weights(X_tr, num_rff=num_rff, seed=seed)
                Psi_X = lift_state(X_tr, W_f, b_f)
                Psi_P = lift_state(probes, W_f, b_f)
                n_obs = Psi_X.shape[1]
                if Psi_X.shape[0] < n_obs:
                    K_mat = Psi_X @ Psi_X.T + rho * np.eye(Psi_X.shape[0])
                    alpha = np.linalg.solve(K_mat, Y_tr)
                    Y_pred = (Psi_P @ Psi_X.T) @ alpha
                else:
                    G_mat = Psi_X.T @ Psi_X + rho * np.eye(n_obs)
                    W_out = np.linalg.solve(G_mat, Psi_X.T @ Y_tr)
                    Y_pred = Psi_P @ W_out
            else:
                rho = 0.5 if ridge_rho is None else float(ridge_rho)
                sig = max(float(rbf_scale) * active_span, 1e-3)
                inv_2sig2 = 1.0 / (2.0 * sig * sig)
                inv_span2 = 1.0 / (active_span * active_span)
                d2_xx = np.sum((X_tr[:, None, :] - X_tr[None, :, :]) ** 2, axis=2)
                d2_px = np.sum((probes[:, None, :] - X_tr[None, :, :]) ** 2, axis=2)
                K_xx = (1.0 + (X_tr @ X_tr.T) * inv_span2) + float(rbf_weight) * np.exp(-d2_xx * inv_2sig2)
                K_px = (1.0 + (probes @ X_tr.T) * inv_span2) + float(rbf_weight) * np.exp(-d2_px * inv_2sig2)
                alpha = np.linalg.solve(K_xx + rho * np.eye(len(X_tr)), Y_tr)
                Y_pred = K_px @ alpha
            disp = Y_pred - probes
            Vx = disp[:, 0].reshape(XX.shape)
            Vy = disp[:, 1].reshape(YY.shape)

    return decompose_vector_field(
        Vx,
        Vy,
        gx,
        gy,
        traj,
        appeared_mask=mask,
        lambda_2=lambda_2,
        n_rounds=T,
        round_id=round_id,
        thresholds=thresholds,
        extract_streamlines=extract_streamlines,
    )


def project_Z_to_2d(
    Z: np.ndarray,
    appeared_mask: Optional[np.ndarray] = None,
) -> Optional[Tuple[np.ndarray, np.ndarray]]:
    Z_arr = np.asarray(Z, dtype=np.float64)
    if Z_arr.ndim != 3 or Z_arr.shape[0] < 2 or Z_arr.shape[1] < 2:
        return None
    T, N, d = Z_arr.shape
    mask = (
        np.asarray(appeared_mask, dtype=bool)
        if appeared_mask is not None
        else (np.linalg.norm(Z_arr, axis=2) > 1e-12)
    )
    active_vecs = Z_arr[mask] if np.any(mask) else Z_arr.reshape(-1, d)
    if len(active_vecs) < 2:
        return None
    mu = active_vecs.mean(axis=0)
    centered = active_vecs - mu[None, :]
    if float(np.max(np.linalg.norm(centered, axis=1))) <= 1e-12:
        return None
    _, _, vt = np.linalg.svd(centered, full_matrices=False)
    if vt.shape[0] >= 2:
        W_2 = vt[:2]
    else:
        W_2 = np.zeros((2, d), dtype=np.float64)
        W_2[0] = vt[0]
    traj_2d = ((Z_arr.reshape(-1, d) - mu[None, :]) @ W_2.T).reshape(T, N, 2)
    return traj_2d, mask


def compute_streaming_helmholtz_from_Z(
    Z: np.ndarray,
    appeared_mask: Optional[np.ndarray] = None,
    *,
    grid_res: int = 16,
    num_rff: int = 48,
    seed: int = 42,
    lambda_2: Optional[float] = None,
    round_id: Optional[int] = None,
    thresholds: Optional[HelmholtzCautionThresholds] = None,
    extract_streamlines: bool = False,
) -> Optional[HelmholtzAnalysis]:
    """Fast strictly-causal Helmholtz analysis directly from high-D Z (T, N, d) for LiveTranscriptStreamProcessor."""
    proj = project_Z_to_2d(Z, appeared_mask=appeared_mask)
    if proj is None:
        return None
    traj_2d, mask = proj
    return compute_2d_edmd_helmholtz(
        traj_2d,
        appeared_mask=mask,
        grid_res=grid_res,
        num_rff=num_rff,
        seed=seed,
        lambda_2=lambda_2,
        round_id=round_id,
        thresholds=thresholds,
        extract_streamlines=extract_streamlines,
    )
