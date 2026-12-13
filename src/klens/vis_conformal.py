from __future__ import annotations

import math
import os
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

from klens.spectral import (
    _conformal_deadline_for_constant,
    compute_conformal_koopman_certificate,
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
        raise ValueError(f"Insufficient dimensions for conformal visualization: T={T}, N={N} (need >= 2).")

    return Z, resolved_speakers, resolved_rounds, feature_names


def extract_conformal_koopman_data(
    Z: np.ndarray,
    speakers: Sequence[str],
    rounds: Sequence[int],
    calibration_traces: Optional[Sequence[np.ndarray]] = None,
    delta: float = 0.10,
    secondary_delta: float = 0.05,
    epsilons: Sequence[float] = (1e-1, 5e-2, 2e-2, 1e-2, 5e-3, 1e-3, 1e-4),
    burn_in: int = 1,
    num_rff: int = 100,
    ridge_rho: float = 1e-6,
    unit_filter: float = 0.985,
    seed: int = 42,
    dictionary_sweep: Sequence[int] = (10, 25, 50, 100, 150, 200),
    rho_override: Optional[float] = None,
) -> Dict[str, object]:
    Z_arr = np.asarray(Z, dtype=float)
    T, N, _ = Z_arr.shape
    resolved_rounds = [int(r) for r in rounds] if len(rounds) == T else list(range(1, T + 1))

    cert = compute_conformal_koopman_certificate(
        Z=Z_arr,
        calibration_traces=calibration_traces,
        delta=delta,
        secondary_delta=secondary_delta,
        epsilons=epsilons,
        burn_in=burn_in,
        num_rff=num_rff,
        ridge_rho=ridge_rho,
        unit_filter=unit_filter,
        seed=seed,
        dictionary_sweep=dictionary_sweep,
        rho_override=rho_override,
    )

    anchor = int(cert["anchor_index"])
    cert["rounds"] = resolved_rounds
    cert["envelope_rounds"] = resolved_rounds[anchor:]
    cert["speakers"] = list(speakers)
    cert["n_rounds"] = T
    cert["n_agents"] = N
    return cert


def _style_axis(ax) -> None:
    ax.set_facecolor("#ffffff")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#cbd5e1")
    ax.spines["bottom"].set_color("#cbd5e1")
    ax.tick_params(colors="#334155", labelsize=9.2)
    ax.grid(True, linestyle=":", linewidth=0.75, color="#e2e8f0", alpha=0.9)


def render_conformal_koopman_dashboard(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    output_path: Optional[str] = None,
    show: bool = False,
    title: str = "Conformal Koopman Certification & Spectral Conditioning Audit",
    dpi: int = 200,
    calibration_traces: Optional[Sequence[np.ndarray]] = None,
    delta: float = 0.10,
    secondary_delta: float = 0.05,
    burn_in: int = 1,
    num_rff: int = 100,
    seed: int = 42,
):
    plt = _ensure_matplotlib(show=show)
    Z, resolved_speakers, resolved_rounds, _ = _resolve_source_data(source, speakers, rounds)
    resolved_cal_traces = (
        calibration_traces
        if calibration_traces is not None
        else getattr(source, "calibration_traces", None)
    )

    data = extract_conformal_koopman_data(
        Z=Z,
        speakers=resolved_speakers,
        rounds=resolved_rounds,
        calibration_traces=resolved_cal_traces,
        delta=delta,
        secondary_delta=secondary_delta,
        burn_in=burn_in,
        num_rff=num_rff,
        seed=seed,
    )

    rho_hat = float(data["rho_hat"])
    is_contractive = bool(data["is_contractive"])
    kappa_w = float(data["kappa_w"])
    q_exact = float(data["q_primary_exact"])
    q_plot = float(data["q_primary_plot"])
    q_is_emp_max = bool(data["q_primary_is_empirical_max"])
    q_med = float(data["q_median"])
    n_cal = int(data["n_calibration"])
    cal_mode = str(data["calibration_mode"])
    exchangeable = bool(data["exchangeable"])
    target_cov_pct = int(round((1.0 - delta) * 100))

    env_rounds: List[int] = list(data["envelope_rounds"])
    anchor = int(data["anchor_index"])
    norm_dis = [float(v) for v in data["normalized_disagreement"]][anchor:]
    uncal_env = [float(v) for v in data["uncalibrated_envelope"]]
    conf_env = [float(v) for v in data["conformal_envelope"]]
    med_env = [float(v) for v in data["median_envelope"]]
    kap_env = [float(v) for v in data["kappa_envelope"]]

    cov_uncal = float(data["empirical_coverage_uncalibrated"])
    cov_conf = float(data["empirical_coverage_conformal"])
    cov_kap = float(data["empirical_coverage_kappa"])

    deadlines = list(data["deadline_curves"])
    d05 = next((d for d in deadlines if abs(float(d["epsilon"]) - 0.05) < 1e-9), deadlines[0] if deadlines else None)

    fig = plt.figure(figsize=(16.8, 11.4), facecolor="white")
    gs = fig.add_gridspec(
        2,
        2,
        height_ratios=[1.05, 1.02],
        width_ratios=[1.04, 1.0],
        hspace=0.40,
        wspace=0.28,
        left=0.086,
        right=0.935,
        top=0.855,
        bottom=0.075,
    )

    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, 0])
    ax_d = fig.add_subplot(gs[1, 1])

    _style_axis(ax_a)
    _style_axis(ax_b)
    _style_axis(ax_c)
    _style_axis(ax_d)

    q_label_short = f"q_emp={q_plot:.2f} (max, n={n_cal})" if q_is_emp_max else f"q_{target_cov_pct}%={q_exact:.2f}"
    mode_tag = (
        f"SPLIT CP (Exchangeable, n={n_cal})"
        if exchangeable
        else f"SINGLE-TRACE EMPIRICAL (Rolling Sub-Traj, n={n_cal})"
    )
    if is_contractive and d05 and d05["t_conformal_plot"] is not None:
        t05_str = f"T_CK(0.05)={d05['t_conformal_plot']}r vs T_K={d05['t_uncalibrated']}r vs T_κ={d05['t_kappa_bound']}r"
    else:
        t05_str = "T_CK: Uncertified (|λ₂| ≥ 1.0)"

    fig.text(
        0.086,
        0.955,
        title,
        fontsize=15.5,
        fontweight="bold",
        color="#0f172a",
        ha="left",
        va="top",
    )
    fig.text(
        0.086,
        0.922,
        f"Dey & Marchetti (arXiv:2610.28285)  |  |λ₂| = {rho_hat:.4f}  |  {q_label_short}  |  κ(W) = {kappa_w:.2f}  |  {t05_str}",
        fontsize=10.2,
        color="#475569",
        ha="left",
        va="top",
    )

    badge_fc = "#ecfdf5" if exchangeable else "#fffbeb"
    badge_ec = "#059669" if exchangeable else "#d97706"
    badge_tc = "#065f46" if exchangeable else "#92400e"
    fig.text(
        0.935,
        0.946,
        mode_tag,
        fontsize=9.2,
        fontweight="bold",
        color=badge_tc,
        ha="right",
        va="top",
        bbox=dict(boxstyle="round,pad=0.38", facecolor=badge_fc, edgecolor=badge_ec, linewidth=1.1),
    )

    # Panel A: Observed Disagreement vs Conformal & Condition-Number Envelopes
    eps_floor = 1e-3
    obs_safe = [max(v, eps_floor) for v in norm_dis]
    uncal_safe = [max(v, eps_floor) for v in uncal_env]
    conf_safe = [max(v, eps_floor) for v in conf_env]
    med_safe = [max(v, eps_floor) for v in med_env]
    kap_safe = [max(v, eps_floor) for v in kap_env]

    ax_a.fill_between(
        env_rounds,
        uncal_safe,
        conf_safe,
        color="#3b82f6",
        alpha=0.14,
        zorder=2,
        label="Conformal Calibration Band",
    )
    ax_a.plot(
        env_rounds,
        kap_safe,
        color="#7c3aed",
        linestyle=":",
        linewidth=1.9,
        zorder=3,
        label=f"Condition Bound κ(W)·ρᵏ (κ={kappa_w:.2f})",
    )
    ax_a.plot(
        env_rounds,
        conf_safe,
        color="#1d4ed8",
        linestyle="-",
        linewidth=2.5,
        zorder=4,
        label=f"Conformal Envelope ({q_label_short})",
    )
    ax_a.plot(
        env_rounds,
        med_safe,
        color="#0ea5e9",
        linestyle="-.",
        linewidth=1.35,
        alpha=0.85,
        zorder=3,
        label=f"Median Envelope (q₅₀={q_med:.2f})",
    )
    ax_a.plot(
        env_rounds,
        uncal_safe,
        color="#dc2626",
        linestyle="--",
        linewidth=2.0,
        zorder=4,
        label="Uncalibrated Koopman (C=1·ρᵏ)",
    )
    ax_a.plot(
        env_rounds,
        obs_safe,
        color="#0f172a",
        linestyle="-",
        linewidth=2.6,
        marker="o",
        markersize=6.2,
        markerfacecolor="#0f172a",
        markeredgecolor="white",
        markeredgewidth=0.9,
        zorder=6,
        label="Observed dₖ / d₀",
    )

    ax_a.set_yscale("log")
    all_a_vals = obs_safe + uncal_safe + conf_safe + [min(v, max(conf_safe) * 4.0) for v in kap_safe]
    y_min_a = max(eps_floor, min(all_a_vals) * 0.65)
    y_max_a = max(all_a_vals) * 1.95
    ax_a.set_ylim(y_min_a, y_max_a)
    ax_a.set_xticks(env_rounds)
    ax_a.set_xlabel("Deliberation Round", fontsize=10.2, fontweight="bold", color="#1e293b")
    ax_a.set_ylabel("Normalized Disagreement  dₖ / d₀  (log)", fontsize=10.2, fontweight="bold", color="#1e293b")
    ax_a.set_title("A. Disagreement Envelope & Conformal Calibration Bound", fontsize=11.4, fontweight="bold", color="#0f172a", pad=9)

    for eps_ref, eps_lbl in [(0.10, "ε=0.10"), (0.05, "ε=0.05")]:
        if y_min_a < eps_ref < y_max_a:
            ax_a.axhline(eps_ref, color="#64748b", linestyle=":", linewidth=0.9, alpha=0.65, zorder=1)
            ax_a.text(
                env_rounds[-1],
                eps_ref * 1.06,
                eps_lbl,
                fontsize=8.0,
                color="#64748b",
                ha="right",
                va="bottom",
            )

    ax_a.legend(loc="upper left", fontsize=8.0, frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.92)
    ax_a.text(
        0.985,
        0.04,
        f"Trace Coverage (k≥{burn_in}):\nC=1: {cov_uncal*100:.0f}%  |  Conformal: {cov_conf*100:.0f}%  |  κ(W): {cov_kap*100:.0f}%",
        transform=ax_a.transAxes,
        fontsize=8.3,
        fontweight="bold",
        color="#1e293b",
        ha="right",
        va="bottom",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#f8fafc", edgecolor="#cbd5e1", linewidth=0.9),
    )

    # Panel B: Simultaneous Deadline-vs.-Tolerance Curve (Corollary 1) or Contraction Sensitivity
    if is_contractive and deadlines:
        eps_vals = [float(d["epsilon"]) for d in deadlines]
        t_uncal_vals = [int(d["t_uncalibrated"]) for d in deadlines if d["t_uncalibrated"] is not None]
        t_conf_vals = [int(d["t_conformal_plot"]) for d in deadlines if d["t_conformal_plot"] is not None]
        t_kap_vals = [int(d["t_kappa_bound"]) for d in deadlines if d["t_kappa_bound"] is not None]

        if len(t_conf_vals) == len(eps_vals) and len(t_kap_vals) == len(eps_vals) and q_plot < kappa_w:
            ax_b.fill_between(
                eps_vals,
                t_conf_vals,
                t_kap_vals,
                color="#10b981",
                alpha=0.13,
                zorder=2,
                label="Tightness Gain vs. κ(W) Bound",
            )

        if len(t_kap_vals) == len(eps_vals):
            ax_b.plot(
                eps_vals,
                t_kap_vals,
                color="#7c3aed",
                linestyle=":",
                linewidth=2.0,
                marker="^",
                markersize=5.6,
                zorder=3,
                label=f"Condition-Number Bound (κ={kappa_w:.2f})",
            )
        if len(t_conf_vals) == len(eps_vals):
            ax_b.plot(
                eps_vals,
                t_conf_vals,
                color="#1d4ed8",
                linestyle="-",
                linewidth=2.6,
                marker="o",
                markersize=6.2,
                markeredgecolor="white",
                markeredgewidth=0.8,
                zorder=5,
                label=f"Conformal Koopman T_CK ({q_label_short})",
            )
        if len(t_uncal_vals) == len(eps_vals):
            ax_b.plot(
                eps_vals,
                t_uncal_vals,
                color="#dc2626",
                linestyle="--",
                linewidth=2.1,
                marker="s",
                markersize=5.4,
                zorder=4,
                label="Uncalibrated Koopman T_K (C=1)",
            )

        ax_b.set_xscale("log")
        ax_b.invert_xaxis()
        ax_b.axvline(0.05, color="#475569", linestyle="-.", linewidth=1.0, alpha=0.55, zorder=1)

        all_t = t_uncal_vals + t_conf_vals + t_kap_vals
        y_top_b = max(all_t) * 1.24 if all_t else 100.0
        ax_b.set_ylim(0, y_top_b)

        if d05 and d05["t_conformal_plot"] is not None:
            t_u05 = int(d05["t_uncalibrated"])
            t_c05 = int(d05["t_conformal_plot"])
            t_k05 = int(d05["t_kappa_bound"])
            summary_lines = [
                "At KLens Default ε = 0.05:",
                f"• Uncalibrated T_K : {t_u05} rounds",
                f"• Conformal T_CK  : {t_c05} rounds",
                f"• κ(W) Bound      : {t_k05} rounds",
            ]
            if t_k05 > t_c05 and t_c05 > 0:
                ratio_k = t_k05 / float(t_c05)
                summary_lines.append(f"→ κ(W) inflates T_CK by {ratio_k:.2f}×")
            ax_b.text(
                0.03,
                0.96,
                "\n".join(summary_lines),
                transform=ax_b.transAxes,
                fontsize=8.4,
                color="#0f172a",
                ha="left",
                va="top",
                bbox=dict(boxstyle="round,pad=0.4", facecolor="#f8fafc", edgecolor="#cbd5e1", linewidth=0.95),
            )

        ax_b.set_xlabel("Convergence Tolerance ε  (log scale, tighter →)", fontsize=10.2, fontweight="bold", color="#1e293b")
        ax_b.set_ylabel("Certified Deadline T(ε)  [Rounds]", fontsize=10.2, fontweight="bold", color="#1e293b")
        ax_b.set_title("B. Simultaneous Deadline Curve T(ε)  (Corollary 1 Reuse)", fontsize=11.4, fontweight="bold", color="#0f172a", pad=9)
        ax_b.legend(loc="lower right", fontsize=8.0, frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.94)
    else:
        rho_grid = np.linspace(0.72, 0.97, 36)
        t_u_grid = [_conformal_deadline_for_constant(1.0, float(r), 0.05, burn_in=burn_in) or 0 for r in rho_grid]
        t_c_grid = [_conformal_deadline_for_constant(q_plot, float(r), 0.05, burn_in=burn_in) or 0 for r in rho_grid]
        t_k_grid = [_conformal_deadline_for_constant(kappa_w, float(r), 0.05, burn_in=burn_in) or 0 for r in rho_grid]

        ax_b.axvspan(1.0, max(1.06, rho_hat + 0.03), color="#fef2f2", alpha=0.9, zorder=0)
        ax_b.axvline(1.0, color="#dc2626", linestyle="--", linewidth=1.35, zorder=2, label="Stability Boundary |λ₂| = 1.0")
        ax_b.axvline(rho_hat, color="#991b1b", linestyle="-", linewidth=2.2, zorder=3, label=f"Observed |λ₂| = {rho_hat:.4f} (Divergent)")

        ax_b.plot(rho_grid, t_k_grid, color="#7c3aed", linestyle=":", linewidth=2.0, zorder=4, label=f"Hypothetical T_κ(0.05) (κ={kappa_w:.2f})")
        ax_b.plot(rho_grid, t_c_grid, color="#1d4ed8", linestyle="-", linewidth=2.5, zorder=5, label=f"Hypothetical T_CK(0.05) ({q_label_short})")
        ax_b.plot(rho_grid, t_u_grid, color="#dc2626", linestyle="--", linewidth=1.9, zorder=4, label="Hypothetical T_K(0.05) (C=1)")

        ax_b.set_xlim(0.70, max(1.06, rho_hat + 0.03))
        ax_b.set_ylim(0, max(t_k_grid + t_c_grid + [100]) * 1.18)
        ax_b.set_xlabel("Spectral Contraction Rate ρ = |λ₂|", fontsize=10.2, fontweight="bold", color="#1e293b")
        ax_b.set_ylabel("Hypothetical Deadline at ε = 0.05  [Rounds]", fontsize=10.2, fontweight="bold", color="#1e293b")
        ax_b.set_title("B. Non-Contractive Regime: Deadline Uncertified (|λ₂| ≥ 1)", fontsize=11.4, fontweight="bold", color="#991b1b", pad=9)
        ax_b.text(
            0.03,
            0.95,
            f"UNCERTIFIED REGIME\nObserved |λ₂| = {rho_hat:.4f} ≥ 1.0\nGeometric decay envelope does not close.\nCurves show counterfactual T(0.05) if ρ < 1.",
            transform=ax_b.transAxes,
            fontsize=8.3,
            fontweight="bold",
            color="#991b1b",
            ha="left",
            va="top",
            bbox=dict(boxstyle="round,pad=0.4", facecolor="#fef2f2", edgecolor="#ef4444", linewidth=1.0),
        )
        ax_b.legend(loc="lower left", fontsize=7.8, frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.94)

    # Panel C: Calibration Nonconformity Score Distribution s(ζ) & Quantile Cut q_{1-δ}
    cal_scores = [float(s) for s in data["calibration_scores"]]
    cal_labels = list(data["calibration_labels"])
    loo_scores = [float(s) for s in data["loo_scores"]]

    if cal_scores:
        if len(cal_scores) <= 14:
            order = np.argsort(cal_scores)
            sorted_scores = [cal_scores[i] for i in order]
            sorted_labels = [
                cal_labels[i].replace("Sub-traj ", "").replace("..", "→")
                for i in order
            ]
            ys = np.arange(len(sorted_scores), dtype=float)
            colors_c = ["#1d4ed8" if s <= q_plot + 1e-12 else "#ef4444" for s in sorted_scores]
            ax_c.barh(ys, sorted_scores, height=0.58, color=colors_c, alpha=0.82, edgecolor="white", linewidth=0.8, zorder=3)
            for y_i, s_val in zip(ys, sorted_scores):
                ax_c.text(s_val + max(sorted_scores) * 0.018, y_i, f"{s_val:.2f}", va="center", ha="left", fontsize=8.3, color="#1e293b", fontweight="bold")
            if loo_scores:
                y_loo_row = np.full(len(loo_scores), float(len(sorted_scores)), dtype=float)
                ax_c.scatter(
                    loo_scores,
                    y_loo_row,
                    marker="D",
                    s=38,
                    color="#0d9488",
                    edgecolor="white",
                    linewidth=0.7,
                    alpha=0.9,
                    zorder=5,
                    label=f"LOO Agent Perturbations (n={len(loo_scores)})",
                )
                ax_c.set_yticks(list(ys) + [float(len(sorted_scores))])
                ax_c.set_yticklabels(sorted_labels + ["LOO"], fontsize=8.4)
                ax_c.set_ylim(-0.65, len(sorted_scores) + 1.35)
            else:
                ax_c.set_yticks(ys)
                ax_c.set_yticklabels(sorted_labels, fontsize=8.4)
                ax_c.set_ylim(-0.65, len(sorted_scores) + 0.85)
            ax_c.set_ylabel("Calibration Sub-Trajectory", fontsize=10.0, fontweight="bold", color="#1e293b")
        else:
            bins = min(22, max(8, int(math.sqrt(len(cal_scores)))))
            counts_h, _, _ = ax_c.hist(cal_scores, bins=bins, color="#3b82f6", alpha=0.62, edgecolor="white", linewidth=0.8, zorder=3, label=f"Calibration Scores (n={len(cal_scores)})")
            ax_c.set_ylim(0.0, max(float(np.max(counts_h)) * 1.28, 2.0))
            ax_c.set_ylabel("Calibration Trace Count", fontsize=10.0, fontweight="bold", color="#1e293b")

        ax_c.axvline(1.0, color="#dc2626", linestyle="--", linewidth=1.6, zorder=4, label="Uncalibrated C = 1.0")
        ax_c.axvline(q_plot, color="#1d4ed8", linestyle="-", linewidth=2.3, zorder=5, label=f"Conformal Cut {q_label_short}")
        x_max_c = max(max(cal_scores + loo_scores + [q_plot, 1.0]) * 1.25, 1.5)
        if kappa_w <= x_max_c * 1.8:
            ax_c.axvline(kappa_w, color="#7c3aed", linestyle=":", linewidth=1.9, zorder=4, label=f"Condition Bound κ(W) = {kappa_w:.2f}")
            x_max_c = max(x_max_c, kappa_w * 1.15)
        ax_c.set_xlim(0.0, x_max_c)
        ax_c.legend(loc="lower right", fontsize=7.9, frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.94)
    else:
        ax_c.text(0.5, 0.5, "Insufficient non-zero disagreement\nfor nonconformity scoring.", ha="center", va="center", fontsize=10.5, color="#64748b", transform=ax_c.transAxes)

    ax_c.set_xlabel("Trajectory Nonconformity Score  s(ζ) = maxₖ dₖ / (ρ̂ᵏ d₀)", fontsize=10.0, fontweight="bold", color="#1e293b")
    ax_c.set_title("C. Nonconformity Score Distribution & Conformal Quantile (Eq. 4–5)", fontsize=11.4, fontweight="bold", color="#0f172a", pad=9)

    honesty_note = (
        f"Exact Split CP: Pr[s(ζ_new) ≤ q] ≥ {target_cov_pct}% (Exchangeable)"
        if exchangeable and not q_is_emp_max
        else (
            f"Exact Split CP: n={n_cal} < ⌈1/δ⌉-1 ⇒ q_exact = +∞ (plotting max)"
            if exchangeable
            else f"Single-Trace Empirical (Non-Exchangeable): q_exact={'+∞' if not math.isfinite(q_exact) else f'{q_exact:.2f}'}"
        )
    )
    ax_c.text(
        0.02,
        0.96,
        honesty_note,
        transform=ax_c.transAxes,
        fontsize=8.0,
        color=badge_tc,
        ha="left",
        va="top",
        bbox=dict(boxstyle="round,pad=0.3", facecolor=badge_fc, edgecolor=badge_ec, linewidth=0.85),
    )

    # Panel D: RFF Dictionary Conditioning κ(W) & Spurious Near-Unit Mode Guard (§IV-4)
    sweep = list(data["dictionary_sweep"])
    dims = [int(e["num_rff"]) for e in sweep]
    kappas = [float(e["kappa_w"]) for e in sweep]
    l2s = [float(e["lambda_2"]) for e in sweep]
    warns = [bool(e["spurious_warning"]) for e in sweep]

    x_pos = np.arange(len(dims))
    bar_colors = ["#ef4444" if w else ("#6d28d9" if d_m == int(num_rff) else "#a78bfa") for d_m, w in zip(dims, warns)]
    ax_d.bar(x_pos, kappas, width=0.52, color=bar_colors, alpha=0.78, edgecolor="white", linewidth=0.9, zorder=3, label="Condition Number κ(W)")

    if max(kappas, default=1.0) / max(min(kappas, default=1.0), 1e-3) > 25.0:
        ax_d.set_yscale("log")
        ax_d.set_ylim(max(0.8, min(kappas) * 0.6), max(kappas) * 3.6)
    else:
        ax_d.set_ylim(0.0, max(max(kappas, default=1.0) * 1.72, 3.6))

    for xi, kv in zip(x_pos, kappas):
        label_y = kv * 0.50 if ax_d.get_yscale() == "linear" else math.sqrt(max(0.8, min(kappas) * 0.6) * kv)
        ax_d.text(xi, label_y, f"{kv:.1f}", ha="center", va="center", fontsize=8.5, color="white", fontweight="bold", zorder=4)

    ax_d.set_xticks(x_pos)
    ax_d.set_xticklabels([f"D={m}" + ("\n(active)" if m == int(num_rff) else "") for m in dims], fontsize=8.6)
    ax_d.set_xlabel("RFF Lifting Dictionary Dimension D", fontsize=10.0, fontweight="bold", color="#1e293b")
    ax_d.set_ylabel("Eigenvector Condition Number κ(W)", fontsize=10.0, fontweight="bold", color="#6d28d9")
    ax_d.set_title("D. Dictionary Conditioning κ(W) & Spurious-Mode Guard (§IV-4)", fontsize=11.4, fontweight="bold", color="#0f172a", pad=9)

    ax_d2 = ax_d.twinx()
    ax_d2.spines["top"].set_visible(False)
    ax_d2.spines["right"].set_color("#0d9488")
    ax_d2.tick_params(axis="y", colors="#0f766e", labelsize=9.0)
    ax_d2.plot(
        x_pos,
        l2s,
        color="#0d9488",
        linestyle="-",
        linewidth=2.4,
        marker="o",
        markersize=6.2,
        markerfacecolor="#0d9488",
        markeredgecolor="white",
        markeredgewidth=0.9,
        zorder=6,
        label="Sub-Dominant |λ₂(D)|",
    )
    ax_d2.axhline(1.0, color="#dc2626", linestyle="--", linewidth=1.15, alpha=0.75, zorder=2)

    warn_idx = [xi for xi, w in zip(x_pos, warns) if w]
    if warn_idx:
        ax_d2.scatter(
            warn_idx,
            [l2s[i] for i in warn_idx],
            marker="*",
            s=190,
            color="#dc2626",
            edgecolor="white",
            linewidth=0.8,
            zorder=8,
            label="Spurious Near-Unit Risk",
        )

    l2_min = min(l2s + [0.85])
    l2_max = max(l2s + [1.02])
    span_l2 = max(0.18, l2_max - l2_min)
    ax_d2.set_ylim(max(0.0, l2_min - span_l2 * 2.1), l2_max + span_l2 * 0.95)
    ax_d2.set_ylabel("Estimated Decay Rate |λ₂(D)|", fontsize=10.0, fontweight="bold", color="#0f766e")

    h1, lb1 = ax_d.get_legend_handles_labels()
    h2, lb2 = ax_d2.get_legend_handles_labels()
    ax_d.legend(h1 + h2, lb1 + lb2, loc="upper left", fontsize=7.9, frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.94)

    any_warn = bool(data["spurious_warning_any"])
    guard_txt = "WARNING: κ(W) Spurious-Mode Risk" if any_warn else f"Conditioning: STABLE (max κ={max(kappas):.1f})"
    guard_fc = "#fef2f2" if any_warn else "#ecfdf5"
    guard_ec = "#ef4444" if any_warn else "#10b981"
    guard_tc = "#991b1b" if any_warn else "#065f46"
    ax_d.text(
        0.985,
        0.96,
        guard_txt,
        transform=ax_d.transAxes,
        fontsize=8.2,
        fontweight="bold",
        color=guard_tc,
        ha="right",
        va="top",
        bbox=dict(boxstyle="round,pad=0.32", facecolor=guard_fc, edgecolor=guard_ec, linewidth=0.9),
    )

    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        fig.savefig(output_path, dpi=dpi, facecolor="white")

    if show:
        plt.show()
    else:
        plt.close(fig)

    return fig
