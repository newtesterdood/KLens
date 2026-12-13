from __future__ import annotations

import math
import os
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

from klens.spectral import (
    _compute_centered_delta,
    apply_silent_speaker_carry_forward,
    lift_state,
    sample_rff_weights,
)

if TYPE_CHECKING:
    from klens.stream import LiveTranscriptStreamProcessor


def _ensure_matplotlib(show: bool = False):
    try:
        import matplotlib

        if not show or os.environ.get("DISPLAY") is None:
            matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        return plt
    except ImportError as e:
        raise ImportError(
            "matplotlib is required for KLens visualizations. Install via: pip install 'klens[vis]'"
        ) from e


def _resolve_source_data(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
) -> Tuple[np.ndarray, List[str], List[int], List[str]]:
    if hasattr(source, "latest_Z"):
        processor = source
        Z = processor.latest_Z
        if Z is None and getattr(processor, "transcript_buffer", None):
            max_r = max(t.round_id for t in processor.transcript_buffer)
            processor.process_round_event(max_r)
            Z = processor.latest_Z
        if Z is None:
            raise ValueError("Processor has insufficient history (< 2 rounds) to render visualizations.")
        resolved_speakers = list(processor.latest_speakers)
        resolved_rounds = list(processor.latest_rounds)
        feature_names = list(getattr(processor, "latest_feature_names", []))
    else:
        Z = np.asarray(source)
        resolved_speakers = [f"Agent_{i + 1}" for i in range(Z.shape[1])] if speakers is None else list(speakers)
        resolved_rounds = list(range(1, Z.shape[0] + 1)) if rounds is None else list(rounds)
        feature_names = [f"feat_{j}" for j in range(Z.shape[2])]

    T, N, _ = Z.shape
    if T < 2 or N < 2:
        raise ValueError(f"Insufficient dimensions for spectral visualization: T={T}, N={N} (need >= 2).")

    return Z, resolved_speakers, resolved_rounds, feature_names


_OSC_IMAG_TOL = 1e-4
_MARGINAL_THRESHOLD = 0.85
_DIVERGENT_THRESHOLD = 1.0


def _solve_prefix_operator(
    Delta: np.ndarray,
    num_rff: int = 100,
    ridge_rho: float = 1e-6,
    unit_filter: float = 0.985,
    seed: int = 42,
) -> Tuple[np.ndarray, np.ndarray, Optional[complex]]:
    T = Delta.shape[0]
    max_delta_norm = float(np.max(np.linalg.norm(Delta, axis=1)))
    if max_delta_norm <= 1e-12:
        zero_op = np.zeros((1, 1), dtype=float)
        return zero_op, np.array([0.0 + 0.0j], dtype=complex), None

    max_step_diff = float(np.max(np.linalg.norm(np.diff(Delta, axis=0), axis=1)))
    if max_step_diff <= 1e-12:
        unit_op = np.array([[1.0]], dtype=float)
        bias_ev = (1.0 + 0.0j) if T >= 3 else None
        return unit_op, np.array([1.0 + 0.0j], dtype=complex), bias_ev

    if T == 2:
        d0, d1 = Delta[0], Delta[1]
        n0_sq = float(np.dot(d0, d0))
        if n0_sq <= 1e-12:
            ev_val = 1.0 if float(np.dot(d1, d1)) > 1e-12 else 0.0
        else:
            ev_val = float(np.dot(d1, d0)) / (n0_sq + ridge_rho)
        op = np.array([[ev_val]], dtype=float)
        return op, np.array([complex(ev_val, 0.0)], dtype=complex), None

    W_f, b_f = sample_rff_weights(Delta, num_rff=num_rff, seed=seed)
    Psi = lift_state(Delta[:-1, :], W_f, b_f)
    Psi_plus = lift_state(Delta[1:, :], W_f, b_f)

    U, s, Vt = np.linalg.svd(Psi, full_matrices=False)
    if s.size == 0 or float(s[0]) <= 1e-12:
        zero_op = np.zeros((1, 1), dtype=float)
        return zero_op, np.array([0.0 + 0.0j], dtype=complex), None

    keep = s > max(1e-12, 1e-12 * float(s[0]))
    U_k = U[:, keep]
    s_k = s[keep]
    V_k = Vt[keep, :].T

    scale = s_k / (s_k ** 2 + ridge_rho)
    K_ortho = (scale[:, None] * (U_k.T @ Psi_plus)) @ V_k

    eigs, vecs = np.linalg.eig(K_ortho)
    tol = max(1e-6, 1.0 - unit_filter)
    dist_one = np.abs(eigs - 1.0)
    closest_idx = int(np.argmin(dist_one))

    if len(eigs) > 1 and float(dist_one[closest_idx]) <= tol:
        bias_ev = complex(eigs[closest_idx])
        v_bias = vecs[:, closest_idx]
        if abs(bias_ev.imag) <= 1e-10:
            lead = int(np.argmax(np.abs(v_bias)))
            if abs(v_bias[lead]) > 1e-12:
                v_bias = v_bias * np.exp(-1j * np.angle(v_bias[lead]))
            v_bias = np.real(v_bias)
        v_norm = float(np.linalg.norm(v_bias))
        if v_norm > 1e-12:
            v_bias = v_bias / v_norm
            U_def, _, _ = np.linalg.svd(v_bias[:, None], full_matrices=True)
            Q_perp = U_def[:, 1:]
            K_sub = Q_perp.conj().T @ K_ortho @ Q_perp
            sub_eigs = np.linalg.eigvals(K_sub)
        else:
            K_sub = K_ortho
            sub_eigs = np.delete(eigs, closest_idx)
    else:
        bias_ev = None
        K_sub = K_ortho
        sub_eigs = eigs

    sorted_indices = sorted(
        range(len(sub_eigs)),
        key=lambda idx: (-float(abs(sub_eigs[idx])), -float(sub_eigs[idx].imag), -float(sub_eigs[idx].real)),
    )
    sub_eigs_sorted = np.array([complex(sub_eigs[idx]) for idx in sorted_indices], dtype=complex)
    return K_sub, sub_eigs_sorted, bias_ev


def _build_mode_record(
    ev: complex,
    is_bias: bool,
    is_subdominant: bool,
    mode_rank: Optional[int],
) -> Dict[str, object]:
    real_v = float(ev.real)
    imag_v = float(ev.imag)
    mag_v = float(abs(ev))
    arg_v = float(math.atan2(imag_v, real_v)) if mag_v > 1e-12 else 0.0
    angle_deg = float(math.degrees(arg_v))
    is_osc = bool((not is_bias) and abs(imag_v) > _OSC_IMAG_TOL)
    period: Optional[float] = None
    if is_osc and abs(arg_v) > 1e-9:
        period = float(2.0 * math.pi / abs(arg_v))

    mode_type = "bias" if is_bias else ("oscillatory" if is_osc else "monotonic")
    return {
        "real": real_v,
        "imag": imag_v,
        "mag": mag_v,
        "arg": arg_v,
        "angle_deg": angle_deg,
        "is_bias": is_bias,
        "is_subdominant": is_subdominant,
        "mode_rank": mode_rank,
        "is_oscillatory": is_osc,
        "period": period,
        "mode_type": mode_type,
    }


def _compute_transient_growth(
    K_sub: np.ndarray,
    lambda_2: float,
    sub_eigs: np.ndarray,
    horizon: int,
) -> Dict[str, object]:
    steps = list(range(horizon + 1))
    dim = K_sub.shape[0]
    operator_norms: List[float] = [1.0]
    asymptotic_envelope: List[float] = [1.0]
    amplification_ratios: List[float] = [1.0]

    K_pow = np.eye(dim, dtype=complex if np.iscomplexobj(K_sub) else float)
    for k in range(1, horizon + 1):
        K_pow = K_pow @ K_sub
        svals = np.linalg.svd(K_pow, compute_uv=False)
        norm_k = float(svals[0]) if svals.size > 0 else 0.0
        asymp_k = float(lambda_2 ** k)
        if asymp_k <= 1e-12 and norm_k <= 1e-12:
            ratio_k = 1.0
        else:
            ratio_k = float(norm_k / max(asymp_k, 1e-12))
        operator_norms.append(norm_k)
        asymptotic_envelope.append(asymp_k)
        amplification_ratios.append(ratio_k)

    peak_op_idx = int(np.argmax(operator_norms))
    peak_amp_idx = int(np.argmax(amplification_ratios))

    frob_sq = float(np.sum(np.abs(K_sub) ** 2))
    eig_sq = float(np.sum(np.abs(sub_eigs) ** 2))
    if frob_sq > 1e-24:
        non_normality = float(math.sqrt(max(0.0, frob_sq - eig_sq)) / math.sqrt(frob_sq))
    else:
        non_normality = 0.0

    has_overshoot = bool(
        lambda_2 < 1.0 and any(val > 1.0 + 1e-6 for val in operator_norms[1:])
    )

    return {
        "steps": steps,
        "operator_norms": operator_norms,
        "asymptotic_envelope": asymptotic_envelope,
        "amplification_ratios": amplification_ratios,
        "peak_operator_norm": float(operator_norms[peak_op_idx]),
        "peak_operator_step": int(steps[peak_op_idx]),
        "peak_amplification_factor": float(amplification_ratios[peak_amp_idx]),
        "peak_amplification_step": int(steps[peak_amp_idx]),
        "has_transient_overshoot": has_overshoot,
        "non_normality_index": float(np.clip(non_normality, 0.0, 1.0)),
    }


def extract_multimode_spectrum_data(
    Z: np.ndarray,
    speakers: Sequence[str],
    rounds: Sequence[int],
    feature_names: Sequence[str],
    max_modes: int = 4,
    horizon: int = 12,
    seed: int = 42,
    num_rff: int = 100,
    ridge_rho: float = 1e-6,
    unit_filter: float = 0.985,
) -> Dict[str, object]:
    Z_arr = np.asarray(Z, dtype=float)
    if Z_arr.ndim != 3:
        raise ValueError(f"Expected 3D state array (T, N, d), got shape {Z_arr.shape}")

    T, N, d = Z_arr.shape
    if T < 2 or N < 2:
        raise ValueError(f"Insufficient dimensions for multi-mode spectrum: T={T}, N={N} (need >= 2).")

    max_modes = max(1, int(max_modes))
    horizon = max(0, int(horizon))
    resolved_rounds = [int(r) for r in rounds] if len(rounds) == T else list(range(1, T + 1))

    Z_cf, appeared_mask = apply_silent_speaker_carry_forward(Z_arr)

    prefix_spectra: List[Dict[str, object]] = []
    bifurcation_warnings: List[Dict[str, object]] = []
    mode_trajectories: List[List[Optional[float]]] = [[] for _ in range(max_modes)]
    mode_argument_trajectories: List[List[Optional[float]]] = [[] for _ in range(max_modes)]

    terminal_K_sub = np.zeros((1, 1), dtype=float)
    terminal_sub_eigs = np.array([0.0 + 0.0j], dtype=complex)
    terminal_bias_ev: Optional[complex] = None

    for p in range(2, T + 1):
        round_id = resolved_rounds[p - 1]
        if d == 0:
            K_sub = np.zeros((1, 1), dtype=float)
            sub_eigs = np.array([0.0 + 0.0j], dtype=complex)
            bias_ev = None
        else:
            Delta_p, _ = _compute_centered_delta(Z_cf[:p], active_mask=appeared_mask[:p])
            K_sub, sub_eigs, bias_ev = _solve_prefix_operator(
                Delta_p,
                num_rff=num_rff,
                ridge_rho=ridge_rho,
                unit_filter=unit_filter,
                seed=seed,
            )

        if p == T:
            terminal_K_sub = K_sub
            terminal_sub_eigs = sub_eigs
            terminal_bias_ev = bias_ev

        mags: List[Optional[float]] = []
        args: List[Optional[float]] = []
        osc_flags: List[Optional[bool]] = []
        periods: List[Optional[float]] = []
        eig_records: List[Dict[str, object]] = []

        for idx, ev in enumerate(sub_eigs):
            rec = _build_mode_record(
                ev=complex(ev),
                is_bias=False,
                is_subdominant=(idx == 0),
                mode_rank=idx + 2,
            )
            eig_records.append(rec)

        for m in range(max_modes):
            if m < len(eig_records):
                rec = eig_records[m]
                m_val = float(rec["mag"])
                a_val = float(rec["arg"])
                mags.append(m_val)
                args.append(a_val)
                osc_flags.append(bool(rec["is_oscillatory"]))
                periods.append(rec["period"])
                mode_trajectories[m].append(m_val)
                mode_argument_trajectories[m].append(a_val)
            else:
                mags.append(None)
                args.append(None)
                osc_flags.append(None)
                periods.append(None)
                mode_trajectories[m].append(None)
                mode_argument_trajectories[m].append(None)

        l2_val = float(mags[0]) if mags[0] is not None else 0.0
        l3_val = mags[1] if len(mags) > 1 else None
        spectral_gap = float(l2_val - l3_val) if l3_val is not None else None

        secondary_warning = False
        if l3_val is not None and (
            l3_val >= _MARGINAL_THRESHOLD or (l3_val >= 0.75 and (l2_val - l3_val) <= 0.10)
        ):
            secondary_warning = True
            bifurcation_warnings.append({
                "round": round_id,
                "mode_rank": 3,
                "magnitude": float(l3_val),
                "lambda_2": l2_val,
                "spectral_gap": float(l2_val - l3_val),
                "is_oscillatory": bool(osc_flags[1]),
                "period": periods[1],
            })

        prefix_spectra.append({
            "round": round_id,
            "prefix_len": p,
            "num_modes": len(eig_records),
            "magnitudes": mags,
            "arguments": args,
            "is_oscillatory": osc_flags,
            "periods": periods,
            "eigenvalues": eig_records,
            "spectral_gap": spectral_gap,
            "secondary_warning": secondary_warning,
        })

    terminal_eigenvalues: List[Dict[str, object]] = []
    if terminal_bias_ev is not None:
        terminal_eigenvalues.append(
            _build_mode_record(
                ev=terminal_bias_ev,
                is_bias=True,
                is_subdominant=False,
                mode_rank=1,
            )
        )

    for idx, ev in enumerate(terminal_sub_eigs):
        terminal_eigenvalues.append(
            _build_mode_record(
                ev=complex(ev),
                is_bias=False,
                is_subdominant=(idx == 0),
                mode_rank=idx + 2,
            )
        )

    terminal_oscillatory_modes: List[Dict[str, object]] = []
    terminal_monotonic_modes: List[Dict[str, object]] = []
    non_bias_records = [e for e in terminal_eigenvalues if not e["is_bias"]]

    for rec in non_bias_records:
        if rec["is_oscillatory"]:
            if float(rec["imag"]) > _OSC_IMAG_TOL:
                rank_a = int(rec["mode_rank"])
                partner_ranks = [
                    int(other["mode_rank"])
                    for other in non_bias_records
                    if other["is_oscillatory"]
                    and float(other["imag"]) < -_OSC_IMAG_TOL
                    and abs(float(other["real"]) - float(rec["real"])) < 1e-3
                    and abs(abs(float(other["imag"])) - abs(float(rec["imag"]))) < 1e-3
                ]
                pair_ranks = sorted([rank_a] + partner_ranks[:1])
                osc_entry = dict(rec)
                osc_entry["pair_ranks"] = pair_ranks
                terminal_oscillatory_modes.append(osc_entry)
        else:
            terminal_monotonic_modes.append(dict(rec))

    terminal_lambda_2 = float(abs(terminal_sub_eigs[0])) if len(terminal_sub_eigs) > 0 else 0.0
    terminal_spectral_gap = (
        float(abs(terminal_sub_eigs[0]) - abs(terminal_sub_eigs[1]))
        if len(terminal_sub_eigs) >= 2
        else None
    )

    transient_growth = _compute_transient_growth(
        K_sub=terminal_K_sub,
        lambda_2=terminal_lambda_2,
        sub_eigs=terminal_sub_eigs,
        horizon=horizon,
    )

    return {
        "rounds": resolved_rounds,
        "eval_rounds": [int(item["round"]) for item in prefix_spectra],
        "speakers": list(speakers),
        "feature_count": len(feature_names),
        "max_modes": max_modes,
        "horizon": horizon,
        "prefix_spectra": prefix_spectra,
        "mode_trajectories": mode_trajectories,
        "mode_argument_trajectories": mode_argument_trajectories,
        "terminal_eigenvalues": terminal_eigenvalues,
        "terminal_oscillatory_modes": terminal_oscillatory_modes,
        "terminal_monotonic_modes": terminal_monotonic_modes,
        "terminal_lambda_2": terminal_lambda_2,
        "terminal_spectral_gap": terminal_spectral_gap,
        "bifurcation_warnings": bifurcation_warnings,
        "transient_growth": transient_growth,
    }


_SUBSCRIPT_MAP = str.maketrans("0123456789,", "₀₁₂₃₄₅₆₇₈₉,")


def _to_subscript(text: str) -> str:
    return text.translate(_SUBSCRIPT_MAP)


def _place_radar_annotations(
    targets: List[Tuple[float, float, str, str]],
    radar_lim: float,
) -> List[Tuple[float, float, float, float, str, str]]:
    if not targets:
        return []

    placed: List[Tuple[float, float, float, float, str, str]] = []
    used_boxes: List[Tuple[float, float]] = []
    x_bound = radar_lim - 0.46
    y_bound = radar_lim - 0.24
    box_radius = radar_lim * 0.80

    upper_slots = [math.radians(a) for a in (152, 126, 98, 72, 46, 22)]
    lower_right_slots = [math.radians(a) for a in (-12, -18, 12, -36)]

    for x, y, text, color in targets:
        is_real_axis = abs(y) <= 1e-4
        if is_real_axis and x >= 0:
            base_ang = math.radians(-12)
            pool = lower_right_slots + upper_slots
        elif is_real_axis and x < 0:
            base_ang = math.radians(156)
            pool = upper_slots
        else:
            base_ang = math.atan2(y, x)
            pool = [base_ang] + upper_slots

        best_pos = (
            float(np.clip(box_radius * math.cos(base_ang), -x_bound, x_bound)),
            float(np.clip(box_radius * math.sin(base_ang), -y_bound, y_bound)),
        )
        best_score = -1e9

        for ang in pool:
            tx = float(np.clip(box_radius * math.cos(ang), -x_bound, x_bound))
            ty = float(np.clip(box_radius * math.sin(ang), -y_bound, y_bound))
            if not is_real_axis and ty < 0.22:
                continue
            ang_diff = abs(math.atan2(math.sin(ang - base_ang), math.cos(ang - base_ang)))
            overlap_pen = 0.0
            for ux, uy in used_boxes:
                if abs(tx - ux) < 0.72 and abs(ty - uy) < 0.34:
                    overlap_pen += 10.0
            min_sep = min(
                (math.hypot(tx - ux, ty - uy) for ux, uy in used_boxes),
                default=radar_lim * 2.0,
            )
            score = min(min_sep, 0.90) * 2.5 - ang_diff * 0.65 - overlap_pen
            if score > best_score:
                best_score = score
                best_pos = (tx, ty)

        used_boxes.append(best_pos)
        placed.append((x, y, best_pos[0], best_pos[1], text, color))

    return placed


def render_multimode_spectrum_dashboard(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    output_path: Optional[str] = None,
    show: bool = False,
    title: str = "Multi-Mode Spectral Waterfall & Non-Normal Transient-Growth Seismograph",
    dpi: int = 200,
    max_modes: int = 4,
    horizon: int = 12,
    seed: int = 42,
):
    plt = _ensure_matplotlib(show=show)
    Z, resolved_speakers, resolved_rounds, feature_names = _resolve_source_data(source, speakers, rounds)
    T, N, d = Z.shape

    data = extract_multimode_spectrum_data(
        Z=Z,
        speakers=resolved_speakers,
        rounds=resolved_rounds,
        feature_names=feature_names,
        max_modes=max_modes,
        horizon=horizon,
        seed=seed,
    )

    eval_rounds: List[int] = data["eval_rounds"]
    trajs: List[List[Optional[float]]] = data["mode_trajectories"]
    term_eigs: List[Dict[str, object]] = data["terminal_eigenvalues"]
    osc_modes: List[Dict[str, object]] = data["terminal_oscillatory_modes"]
    mono_modes: List[Dict[str, object]] = data["terminal_monotonic_modes"]
    warnings: List[Dict[str, object]] = data["bifurcation_warnings"]
    tg: Dict[str, object] = data["transient_growth"]
    term_l2: float = float(data["terminal_lambda_2"])

    fig = plt.figure(figsize=(16.8, 11.2), facecolor="white")
    gs = fig.add_gridspec(
        2,
        2,
        height_ratios=[1.02, 1.08],
        width_ratios=[1.0, 1.08],
        hspace=0.34,
        wspace=0.26,
        left=0.068,
        right=0.962,
        top=0.875,
        bottom=0.072,
    )

    ax_a = fig.add_subplot(gs[0, :])
    all_valid_mags = [v for row in trajs for v in row if v is not None]
    y_top_a = max(1.22, (max(all_valid_mags) * 1.18) if all_valid_mags else 1.22)

    ax_a.axhspan(0.0, _MARGINAL_THRESHOLD, color="#ecfdf5", alpha=0.82, zorder=0)
    ax_a.axhspan(_MARGINAL_THRESHOLD, _DIVERGENT_THRESHOLD, color="#fffbeb", alpha=0.88, zorder=0)
    ax_a.axhspan(_DIVERGENT_THRESHOLD, y_top_a, color="#fef2f2", alpha=0.86, zorder=0)
    ax_a.axhline(_MARGINAL_THRESHOLD, color="#d97706", linestyle="--", linewidth=1.15, alpha=0.85, zorder=1)
    ax_a.axhline(_DIVERGENT_THRESHOLD, color="#dc2626", linestyle="--", linewidth=1.35, alpha=0.92, zorder=1)

    mode_styles = [
        ("#1d4ed8", "-", "o", 2.7, 7.0, 5.4, r"$|\lambda_2(t)|$ Dominant Slow Mode"),
        ("#ea580c", "-", "s", 2.4, 6.4, 4.9, r"$|\lambda_3(t)|$ Secondary Mode"),
        ("#0d9488", "--", "D", 1.85, 4.8, 5.2, r"$|\lambda_4(t)|$ Tertiary / Conjugate"),
        ("#7c3aed", "-.", "^", 1.65, 5.0, 4.4, r"$|\lambda_5(t)|$ Quaternary Mode"),
    ]

    if len(trajs) >= 2 and eval_rounds:
        gap_x: List[int] = []
        gap_hi: List[float] = []
        gap_lo: List[float] = []
        for idx, rx in enumerate(eval_rounds):
            v2 = trajs[0][idx]
            v3 = trajs[1][idx]
            if v2 is not None and v3 is not None:
                gap_x.append(rx)
                gap_hi.append(v2)
                gap_lo.append(v3)
        if len(gap_x) >= 2:
            ax_a.fill_between(
                gap_x,
                gap_lo,
                gap_hi,
                color="#3b82f6",
                alpha=0.10,
                zorder=2,
                label=r"Spectral Gap ($|\lambda_2| - |\lambda_3|$)",
            )

    for m_idx, traj in enumerate(trajs[:4]):
        color, ls, marker, lw, ms, z_ord, label = mode_styles[m_idx]
        xs = [rx for rx, val in zip(eval_rounds, traj) if val is not None]
        ys = [float(val) for val in traj if val is not None]
        if not xs:
            continue
        ax_a.plot(
            xs,
            ys,
            color=color,
            linestyle=ls,
            linewidth=lw,
            marker=marker,
            markersize=ms,
            markeredgecolor="white",
            markeredgewidth=0.85,
            alpha=0.96 if m_idx < 3 else 0.88,
            zorder=z_ord,
            label=label,
        )

    if warnings:
        peak_warn = max(warnings, key=lambda w: float(w["magnitude"]))
        wx = int(peak_warn["round"])
        wy = float(peak_warn["magnitude"])
        ax_a.scatter(
            [wx],
            [wy],
            s=195,
            facecolors="none",
            edgecolors="#b91c1c",
            linewidths=2.0,
            zorder=7,
        )
        p_txt = f", P={float(peak_warn['period']):.1f}r" if peak_warn["period"] is not None else " (monotonic)"
        warn_label = (
            f"Bifurcation Warning (R{wx})\n"
            f"|λ₃|={wy:.3f}{p_txt} behind |λ₂|={float(peak_warn['lambda_2']):.3f}"
        )
        x_span = max(1, (eval_rounds[-1] - eval_rounds[0]) if len(eval_rounds) > 1 else 1)
        rel_x = (wx - eval_rounds[0]) / x_span if len(eval_rounds) > 1 else 0.5
        dx_pts = -92 if rel_x > 0.72 else (92 if rel_x < 0.28 else 0)
        dy_pts = -42 if wy > 0.78 else 32
        ax_a.annotate(
            warn_label,
            xy=(wx, wy),
            xytext=(dx_pts, dy_pts),
            textcoords="offset points",
            ha="center",
            va="center",
            fontsize=8.2,
            fontweight="bold",
            color="#7f1d1d",
            arrowprops=dict(arrowstyle="->", color="#b91c1c", lw=1.2, connectionstyle="arc3,rad=0.12"),
            bbox=dict(boxstyle="round,pad=0.30", facecolor="#fff7ed", edgecolor="#ea580c", alpha=0.96),
            zorder=8,
        )
    elif eval_rounds and trajs and trajs[0][-1] is not None:
        end_x = eval_rounds[-1]
        end_y = float(trajs[0][-1])
        ax_a.annotate(
            f"Terminal |λ₂|={end_y:.3f}",
            xy=(end_x, end_y),
            xytext=(-58, -28 if end_y > 0.72 else 22),
            textcoords="offset points",
            ha="center",
            fontsize=8.2,
            fontweight="bold",
            color="#1e3a8a",
            arrowprops=dict(arrowstyle="->", color="#1d4ed8", lw=1.0),
            bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#93c5fd", alpha=0.95),
            zorder=8,
        )

    ax_a.text(
        0.012,
        0.06,
        "Contractive (< 0.85)",
        transform=ax_a.transAxes,
        fontsize=8.3,
        fontweight="bold",
        color="#047857",
    )
    ax_a.text(
        0.012,
        min(0.95, (_MARGINAL_THRESHOLD + 0.04) / y_top_a),
        "Marginal (0.85–1.0)",
        transform=ax_a.transAxes,
        fontsize=8.1,
        fontweight="bold",
        color="#b45309",
    )
    ax_a.text(
        0.988,
        0.93,
        "Divergent / Stalemate (≥ 1.0)",
        transform=ax_a.transAxes,
        ha="right",
        fontsize=8.3,
        fontweight="bold",
        color="#b91c1c",
    )

    ax_a.set_title(
        r"A. Multi-Mode Spectral Waterfall $|\lambda_2(t)| \ldots |\lambda_5(t)|$ (Causal Prefix EDMD)",
        fontsize=11.4,
        fontweight="bold",
        pad=26,
        color="#0f172a",
    )
    ax_a.set_xlabel("Debate Round", fontsize=9.5, color="#1e293b")
    ax_a.set_ylabel(r"Eigenmode Magnitude $|\lambda_k(t)|$", fontsize=9.5, color="#1e293b")
    ax_a.set_ylim(0.0, y_top_a)
    if eval_rounds:
        if len(eval_rounds) == 1:
            ax_a.set_xlim(eval_rounds[0] - 0.5, eval_rounds[0] + 0.5)
        else:
            pad_x = max(0.35, (eval_rounds[-1] - eval_rounds[0]) * 0.04)
            ax_a.set_xlim(eval_rounds[0] - pad_x, eval_rounds[-1] + pad_x)
        ax_a.set_xticks(eval_rounds)
    ax_a.grid(True, linestyle=":", alpha=0.45)
    ax_a.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=5,
        fontsize=8.1,
        frameon=True,
        facecolor="#f8fafc",
        edgecolor="#cbd5e1",
        handlelength=2.0,
        columnspacing=1.1,
    )

    ax_b = fig.add_subplot(gs[1, 0])
    max_eig_mag = max((float(e["mag"]) for e in term_eigs), default=1.0)
    radar_lim = max(1.58, max_eig_mag * 1.52)

    theta_ring = np.linspace(0.0, 2.0 * np.pi, 240)
    ax_b.fill(
        np.cos(theta_ring),
        np.sin(theta_ring),
        color="#fffbeb",
        alpha=0.65,
        zorder=0,
    )
    ax_b.fill(
        _MARGINAL_THRESHOLD * np.cos(theta_ring),
        _MARGINAL_THRESHOLD * np.sin(theta_ring),
        color="#ecfdf5",
        alpha=0.88,
        zorder=0,
    )
    ax_b.plot(
        0.5 * np.cos(theta_ring),
        0.5 * np.sin(theta_ring),
        color="#94a3b8",
        linestyle=":",
        linewidth=0.85,
        zorder=1,
    )
    ax_b.plot(
        _MARGINAL_THRESHOLD * np.cos(theta_ring),
        _MARGINAL_THRESHOLD * np.sin(theta_ring),
        color="#d97706",
        linestyle="--",
        linewidth=1.1,
        alpha=0.85,
        zorder=1,
    )
    ax_b.plot(
        np.cos(theta_ring),
        np.sin(theta_ring),
        color="#dc2626",
        linestyle="-",
        linewidth=1.35,
        alpha=0.9,
        zorder=1,
    )
    ax_b.axhline(0.0, color="#94a3b8", linewidth=0.9, alpha=0.75, zorder=1)
    ax_b.axvline(0.0, color="#cbd5e1", linewidth=0.8, alpha=0.75, zorder=1)

    spoke_specs = [
        (30.0, "P=12r"),
        (60.0, "P=6r"),
        (90.0, "P=4r"),
        (120.0, "P=3r"),
        (180.0, "P=2r"),
    ]
    spoke_r = 1.0
    label_r = 1.12
    for deg, lbl in spoke_specs:
        signs = [1.0] if deg == 180.0 else [1.0, -1.0]
        for sign in signs:
            rad = math.radians(sign * deg)
            ax_b.plot(
                [0.0, spoke_r * math.cos(rad)],
                [0.0, spoke_r * math.sin(rad)],
                color="#cbd5e1",
                linestyle=":",
                linewidth=0.85,
                zorder=1,
            )
            if deg == 180.0:
                ax_b.text(
                    -1.08,
                    -0.06,
                    lbl,
                    fontsize=7.6,
                    color="#64748b",
                    fontweight="bold",
                    ha="right",
                    va="top",
                    zorder=2,
                )
            elif sign < 0:
                lx = label_r * math.cos(rad)
                ly = label_r * math.sin(rad)
                ha = "right" if lx < -0.15 else ("left" if lx > 0.15 else "center")
                ax_b.text(
                    lx,
                    ly,
                    lbl,
                    fontsize=7.6,
                    color="#64748b",
                    fontweight="bold",
                    ha=ha,
                    va="top",
                    zorder=2,
                )

    osc_colors = ["#ea580c", "#0d9488", "#7c3aed", "#db2777"]
    drawn_osc_idx = 0
    for rec in osc_modes:
        col = osc_colors[drawn_osc_idx % len(osc_colors)]
        rx_v = float(rec["real"])
        iy_v = float(rec["imag"])
        ax_b.plot(
            [rx_v, rx_v],
            [-iy_v, iy_v],
            color=col,
            linestyle="--",
            linewidth=1.1,
            alpha=0.55,
            zorder=3,
        )
        ax_b.scatter(
            [rx_v, rx_v],
            [iy_v, -iy_v],
            s=82,
            color=col,
            edgecolor="white",
            linewidth=1.1,
            zorder=5,
            label="Oscillatory Pair" if drawn_osc_idx == 0 else None,
        )
        drawn_osc_idx += 1

    bias_plotted = False
    mono_plotted = False
    sub_plotted = False
    for rec in term_eigs:
        rx_v = float(rec["real"])
        iy_v = float(rec["imag"])
        if rec["is_bias"]:
            ax_b.scatter(
                [rx_v],
                [iy_v],
                marker="x",
                s=64,
                color="#64748b",
                linewidths=1.8,
                zorder=4,
                label="Bias Mode (λ₁≈1)" if not bias_plotted else None,
            )
            bias_plotted = True
        elif rec["is_subdominant"]:
            ax_b.scatter(
                [rx_v],
                [iy_v],
                marker="*",
                s=210,
                color="#dc2626",
                edgecolor="white",
                linewidth=0.9,
                zorder=7,
                label="Leading λ₂" if not sub_plotted else None,
            )
            sub_plotted = True
        elif not rec["is_oscillatory"]:
            ax_b.scatter(
                [rx_v],
                [iy_v],
                marker="D",
                s=58,
                color="#2563eb",
                edgecolor="white",
                linewidth=0.9,
                zorder=5,
                label="Monotonic (Im≈0)" if not mono_plotted else None,
            )
            mono_plotted = True

    annot_targets: List[Tuple[float, float, str, str]] = []
    lead_rec = next((e for e in term_eigs if e["is_subdominant"]), None)
    if lead_rec is not None:
        if lead_rec["is_oscillatory"] and lead_rec["period"] is not None:
            l2_lbl = f"λ₂: |λ|={float(lead_rec['mag']):.2f}\nP={float(lead_rec['period']):.1f}r"
        else:
            l2_lbl = f"λ₂={float(lead_rec['real']):.2f}\n(monotonic)"
        annot_targets.append((float(lead_rec["real"]), float(lead_rec["imag"]), l2_lbl, "#b91c1c"))

    for idx_o, rec in enumerate(osc_modes[:3]):
        if rec["is_subdominant"]:
            continue
        col = osc_colors[idx_o % len(osc_colors)]
        ranks = rec.get("pair_ranks", [rec["mode_rank"]])
        r_str = _to_subscript(",".join(str(r) for r in ranks))
        p_val = float(rec["period"]) if rec["period"] is not None else 0.0
        lbl = f"λ{r_str}: |λ|={float(rec['mag']):.2f}\nP={p_val:.1f}r"
        annot_targets.append((float(rec["real"]), float(rec["imag"]), lbl, col))

    placed_annots = _place_radar_annotations(annot_targets, radar_lim=radar_lim)
    for px, py, tx, ty, lbl, col in placed_annots:
        ax_b.annotate(
            lbl,
            xy=(px, py),
            xytext=(tx, ty),
            ha="center",
            va="center",
            fontsize=7.6,
            fontweight="bold",
            color="#0f172a",
            arrowprops=dict(arrowstyle="->", color=col, lw=1.05, shrinkA=4, shrinkB=5),
            bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=col, alpha=0.95),
            zorder=8,
        )

    ax_b.set_xlim(-radar_lim, radar_lim)
    ax_b.set_ylim(-radar_lim, radar_lim)
    ax_b.set_aspect("equal", adjustable="box")
    ax_b.set_title(
        "B. Complex Eigenmode & Oscillation Period Radar",
        fontsize=11.0,
        fontweight="bold",
        pad=10,
        color="#0f172a",
    )
    ax_b.set_xlabel("Re(λ)  [Monotonic Decay / Flip-Flop Axis]", fontsize=9.2, color="#1e293b")
    ax_b.set_ylabel("Im(λ)  [Cyclical Ping-Pong Frequency]", fontsize=9.2, color="#1e293b")
    ax_b.legend(
        loc="lower left",
        fontsize=7.5,
        frameon=True,
        facecolor="white",
        edgecolor="#cbd5e1",
        framealpha=0.93,
    )
    ax_b.grid(True, linestyle=":", alpha=0.35)

    ax_c = fig.add_subplot(gs[1, 1])
    steps: List[int] = tg["steps"]
    op_norms: List[float] = tg["operator_norms"]
    asymp_env: List[float] = tg["asymptotic_envelope"]
    peak_amp: float = float(tg["peak_amplification_factor"])
    peak_amp_k: int = int(tg["peak_amplification_step"])
    peak_norm: float = float(tg["peak_operator_norm"])
    peak_norm_k: int = int(tg["peak_operator_step"])
    non_norm_idx: float = float(tg["non_normality_index"])
    has_overshoot: bool = bool(tg["has_transient_overshoot"])

    max_curve = max(op_norms + asymp_env + [1.15])
    use_log = max_curve > 6.5
    y_top_c = (max_curve * 2.4) if use_log else max(1.55, max_curve * 1.48)

    ax_c.axhline(
        1.0,
        color="#dc2626",
        linestyle=":",
        linewidth=1.2,
        alpha=0.85,
        zorder=1,
        label="Unit Amplification (1.0×)",
    )
    ax_c.plot(
        steps,
        op_norms,
        color="#e11d48",
        linewidth=2.6,
        marker="o",
        markersize=6.2,
        markeredgecolor="white",
        markeredgewidth=0.9,
        zorder=5,
        label=r"Actual Power Norm $\|\hat{K}_{\mathrm{sub}}^k\|_2$",
    )
    ax_c.plot(
        steps,
        asymp_env,
        color="#1d4ed8",
        linewidth=2.2,
        linestyle="--",
        marker="s",
        markersize=5.2,
        markeredgecolor="white",
        markeredgewidth=0.8,
        zorder=4,
        label=rf"Asymptotic Envelope $|\lambda_2|^k$ ($|\lambda_2|={term_l2:.3f}$)",
    )
    ax_c.fill_between(
        steps,
        asymp_env,
        op_norms,
        where=[n >= a - 1e-9 for n, a in zip(op_norms, asymp_env)],
        interpolate=True,
        color="#fb7185",
        alpha=0.22,
        zorder=2,
        label="Non-Normal Transient Amplification Gap",
    )

    if peak_amp > 1.03 and peak_amp_k < len(steps):
        pk_x = steps[peak_amp_k]
        pk_hi = op_norms[peak_amp_k]
        pk_lo = asymp_env[peak_amp_k]
        ax_c.plot([pk_x, pk_x], [pk_lo, pk_hi], color="#9f1239", linestyle="-", linewidth=1.6, zorder=6)
        ax_c.scatter([pk_x], [pk_hi], s=95, color="#9f1239", edgecolor="white", linewidth=1.1, zorder=7)
        x_max = max(1, steps[-1]) if steps else 12
        tx_c = min(x_max * 0.36, max(1.6, pk_x - 2.6)) if pk_x >= 3 else min(x_max * 0.42, pk_x + 2.4)
        ty_c = (pk_hi * 1.45) if use_log else min(y_top_c * 0.91, pk_hi + y_top_c * 0.17)
        ax_c.annotate(
            f"Peak Gap: {peak_amp:.2f}× (k={pk_x})\n"
            + rf"$\|\hat{{K}}^k\|_2$={pk_hi:.2f} vs $|\lambda_2|^k$={pk_lo:.2f}",
            xy=(pk_x, pk_hi),
            xytext=(tx_c, ty_c),
            ha="center",
            va="center",
            fontsize=8.0,
            fontweight="bold",
            color="#881337",
            arrowprops=dict(arrowstyle="->", color="#9f1239", lw=1.15, connectionstyle="arc3,rad=-0.12"),
            bbox=dict(boxstyle="round,pad=0.28", facecolor="#fff1f2", edgecolor="#e11d48", alpha=0.96),
            zorder=8,
        )

    regime_str = (
        r"Transient Overshoot ($|\lambda_2|<1$, $\|\hat{K}^k\|_2>1$)"
        if has_overshoot
        else (r"Divergent ($|\lambda_2|\geq 1$)" if term_l2 >= 1.0 else "Monotone Contractive")
    )
    badge_text = (
        f"Peak Norm: {peak_norm:.2f}× (k={peak_norm_k})\n"
        f"Max Amplification: {peak_amp:.2f}× (k={peak_amp_k})\n"
        + rf"Non-Normality $\nu_F$: {non_norm_idx:.2f}"
        + "\n"
        + regime_str
    )
    ax_c.text(
        0.978,
        0.965,
        badge_text,
        transform=ax_c.transAxes,
        ha="right",
        va="top",
        fontsize=7.8,
        fontweight="bold",
        color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.34", facecolor="#f8fafc", edgecolor="#64748b", alpha=0.95),
        zorder=9,
    )

    if use_log:
        ax_c.set_yscale("log")
        min_pos = min((v for v in op_norms + asymp_env if v > 1e-4), default=1e-2)
        ax_c.set_ylim(max(1e-3, min_pos * 0.6), y_top_c)
    else:
        ax_c.set_ylim(0.0, y_top_c)

    ax_c.set_title(
        r"C. Non-Normal Transient Growth Envelope $\|\hat{K}_{\mathrm{sub}}^k\|_2$ vs. $|\lambda_2|^k$",
        fontsize=11.0,
        fontweight="bold",
        pad=10,
        color="#0f172a",
    )
    ax_c.set_xlabel("Forward Horizon Step k (Rounds)", fontsize=9.2, color="#1e293b")
    ax_c.set_ylabel("Operator Spectral 2-Norm / Amplification", fontsize=9.2, color="#1e293b")
    if steps:
        ax_c.set_xticks(steps)
    ax_c.legend(
        loc="lower left",
        fontsize=7.8,
        frameon=True,
        facecolor="white",
        edgecolor="#cbd5e1",
        framealpha=0.93,
    )
    ax_c.grid(True, linestyle=":", alpha=0.45)

    synth = (
        source.latest_metrics.topic_synthesis
        if (hasattr(source, "latest_metrics") and source.latest_metrics)
        else None
    )
    n_osc = len(osc_modes)
    n_mono = len(mono_modes)
    if synth and synth.center_of_disagreement:
        subtitle = (
            f"Center of Disagreement: {synth.center_of_disagreement}  •  "
            f"Terminal |λ₂|={term_l2:.3f} ({n_osc} oscillatory pairs, {n_mono} monotonic)  •  "
            f"Peak Transient Amplification={peak_amp:.2f}×"
        )
    else:
        subtitle = (
            f"{d}D Lifted Koopman Spectrum ({N} Agents × {T} Rounds)  •  "
            f"Terminal |λ₂|={term_l2:.3f} ({n_osc} oscillatory pairs, {n_mono} monotonic)  •  "
            f"Peak Transient Amplification={peak_amp:.2f}×"
        )

    fig.suptitle(title, fontsize=13.8, fontweight="bold", y=0.968, color="#0f172a")
    fig.text(0.5, 0.932, subtitle, ha="center", fontsize=9.8, style="italic", color="#475569")

    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        fig.savefig(output_path, dpi=dpi)
    if show:
        plt.show()
    else:
        plt.close(fig)
    return fig
