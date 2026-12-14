from __future__ import annotations

import math
import os
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

from klens.evidence import analyze_deliberation_integrity
from klens.vis import _short_speaker_labels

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
) -> Tuple[np.ndarray, List[str], List[int]]:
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
    else:
        Z = np.asarray(source)
        resolved_speakers = [f"Agent_{i + 1}" for i in range(Z.shape[1])] if speakers is None else list(speakers)
        resolved_rounds = list(range(1, Z.shape[0] + 1)) if rounds is None else list(rounds)

    T, N, _ = Z.shape
    if T < 2 or N < 2:
        raise ValueError(f"Insufficient dimensions for integrity visualization: T={T}, N={N} (need >= 2).")

    return Z, resolved_speakers, resolved_rounds


def extract_deliberation_integrity_data(
    Z: np.ndarray,
    speakers: Sequence[str],
    rounds: Sequence[int],
    novelty_threshold: Optional[float] = None,
    patience: int = 2,
    move_threshold: float = 0.08,
    delta: float = 0.10,
    stance_matrix: Optional[np.ndarray] = None,
    calibration_traces: Optional[Sequence[np.ndarray]] = None,
    calibration_stance_matrices: Optional[Sequence[Optional[np.ndarray]]] = None,
) -> Dict[str, object]:
    return analyze_deliberation_integrity(
        Z=Z,
        speakers=speakers,
        rounds=rounds,
        novelty_threshold=novelty_threshold,
        patience=patience,
        move_threshold=move_threshold,
        delta=delta,
        stance_matrix=stance_matrix,
        calibration_traces=calibration_traces,
        calibration_stance_matrices=calibration_stance_matrices,
    )


def _style_axis(ax) -> None:
    ax.set_facecolor("#ffffff")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#cbd5e1")
    ax.spines["bottom"].set_color("#cbd5e1")
    ax.tick_params(colors="#334155", labelsize=9.1)
    ax.grid(True, linestyle=":", linewidth=0.75, color="#e2e8f0", alpha=0.9)


def render_deliberation_integrity_dashboard(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    output_path: Optional[str] = None,
    show: bool = False,
    title: str = "Evidence Saturation, Conformity Audit & Belief Engine Integrity",
    dpi: int = 200,
    novelty_threshold: Optional[float] = None,
    patience: int = 2,
    delta: float = 0.10,
):
    plt = _ensure_matplotlib(show=show)
    Z, resolved_speakers, resolved_rounds = _resolve_source_data(source, speakers, rounds)
    short_labels = _short_speaker_labels(resolved_speakers, max_len=12)
    short_map = dict(zip(resolved_speakers, short_labels))

    data = extract_deliberation_integrity_data(
        Z=Z,
        speakers=resolved_speakers,
        rounds=resolved_rounds,
        novelty_threshold=novelty_threshold,
        patience=patience,
        delta=delta,
        stance_matrix=getattr(source, "latest_stance_matrix", None),
        calibration_traces=getattr(source, "calibration_traces", None),
        calibration_stance_matrices=getattr(source, "calibration_stance_matrices", None),
    )
    resolved_tau = float(data["novelty_threshold"])

    r_list: List[int] = list(data["rounds"])
    nov_rates = [float(v) * 100.0 for v in data["round_novelty_rates"]]
    nov_margins = [float(v) * 100.0 for v in data["round_novelty_margins"]]
    norm_dis = [float(v) for v in data["normalized_disagreement"]]
    ecp_round = data["ecp_round"]
    transitions = list(data["round_transitions"])
    totals = dict(data["totals"])
    profiles = list(data["agent_profiles"])
    obs_stances = np.asarray(data["obs_stances"], dtype=float)
    pred_stances = np.asarray(data["pred_stances"], dtype=float)
    coll_obs = [float(v) for v in data["collective_obs_stance"]]
    coll_pred = [float(v) for v in data["collective_pred_stance"]]
    margin = dict(data["decision_margin"])
    risk = float(data["false_consensus_risk"])
    verdict = str(data["integrity_verdict"])

    fig = plt.figure(figsize=(16.8, 11.4), facecolor="white")
    gs = fig.add_gridspec(
        2,
        2,
        height_ratios=[1.02, 1.04],
        width_ratios=[1.02, 1.0],
        hspace=0.40,
        wspace=0.28,
        left=0.072,
        right=0.935,
        top=0.855,
        bottom=0.075,
    )

    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, 0])
    ax_d = fig.add_subplot(gs[1, 1])
    for ax in (ax_a, ax_b, ax_c, ax_d):
        _style_axis(ax)

    rho_cp = float(margin["certified_margin"])
    nom_m = float(margin["nominal_margin"])
    ecp_str = f"ECP=R{ecp_round}" if ecp_round is not None else "No ECP (Novelty Active)"

    fig.text(0.072, 0.955, title, fontsize=15.4, fontweight="bold", color="#0f172a", ha="left", va="top")
    fig.text(
        0.072,
        0.922,
        f"DISSENT (2612.03780) + Belief Engine (2605.15343) + Conformal Margin (2610.28285 Thm 2)  |  Risk={risk:.2f}  |  {ecp_str}  |  ρ_CP={rho_cp:.2f}",
        fontsize=10.0,
        color="#475569",
        ha="left",
        va="top",
    )

    if risk >= 0.65:
        v_fc, v_ec, v_tc = "#fef2f2", "#ef4444", "#991b1b"
    elif ecp_round is not None or risk >= 0.35:
        v_fc, v_ec, v_tc = "#fffbeb", "#d97706", "#92400e"
    else:
        v_fc, v_ec, v_tc = "#ecfdf5", "#059669", "#065f46"
    fig.text(
        0.935,
        0.946,
        verdict.upper(),
        fontsize=9.1,
        fontweight="bold",
        color=v_tc,
        ha="right",
        va="top",
        bbox=dict(boxstyle="round,pad=0.38", facecolor=v_fc, edgecolor=v_ec, linewidth=1.1),
    )

    # Panel A: DISSENT Evidence Novelty Decay, Collapse Point & Disagreement Overlay
    ax_a.fill_between(r_list, 0.0, nov_rates, color="#0d9488", alpha=0.14, zorder=2)
    ax_a.plot(
        r_list,
        nov_rates,
        color="#0d9488",
        linestyle="-",
        linewidth=2.5,
        marker="o",
        markersize=6.0,
        markeredgecolor="white",
        markeredgewidth=0.85,
        zorder=4,
        label=f"Novel Evidence Rate (%) [τ={resolved_tau:.2f}]",
    )
    ax_a.plot(
        r_list,
        nov_margins,
        color="#0284c7",
        linestyle="--",
        linewidth=1.8,
        marker="s",
        markersize=4.8,
        zorder=3,
        label="Mean Novelty Margin 1−s_max (%)",
    )
    if ecp_round is not None:
        ax_a.axvline(ecp_round, color="#dc2626", linestyle="-.", linewidth=2.0, zorder=5, label=f"Evidence Collapse Point (ECP R{ecp_round})")

    ax_a.set_ylim(-4.0, 118.0)
    ax_a.set_xticks(r_list)
    ax_a.set_xlabel("Deliberation Round", fontsize=10.0, fontweight="bold", color="#1e293b")
    ax_a.set_ylabel("Novel Evidence / Margin (%)", fontsize=10.0, fontweight="bold", color="#0f766e")
    ax_a.set_title("A. Evidence Novelty Decay & Collapse Point (DISSENT §3.3)", fontsize=11.3, fontweight="bold", color="#0f172a", pad=9)

    ax_a2 = ax_a.twinx()
    ax_a2.spines["top"].set_visible(False)
    ax_a2.spines["right"].set_color("#475569")
    ax_a2.tick_params(axis="y", colors="#334155", labelsize=8.9)
    ax_a2.plot(
        r_list,
        norm_dis,
        color="#334155",
        linestyle=":",
        linewidth=2.2,
        marker="^",
        markersize=5.2,
        zorder=4,
        label="Normalized Disagreement dₖ/d₀",
    )
    ax_a2.set_ylim(0.0, max(max(norm_dis) * 1.28, 1.35))
    ax_a2.set_ylabel("Normalized Disagreement dₖ / d₀", fontsize=9.8, fontweight="bold", color="#334155")

    h1, l1 = ax_a.get_legend_handles_labels()
    h2, l2 = ax_a2.get_legend_handles_labels()
    ax_a.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=7.8, frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.94)

    # Panel B: Stance-Move Taxonomy (Assimilation vs. Isolation vs. Evidence-Grounded Shift)
    if transitions:
        tr_rounds = [int(tr["round"]) for tr in transitions]
        x_b = np.arange(len(tr_rounds))
        ev_arr = np.array([int(tr["evidence_shift"]) for tr in transitions], dtype=float)
        echo_arr = np.array([int(tr["echo_assimilation"]) for tr in transitions], dtype=float)
        iso_arr = np.array([int(tr["isolation"]) for tr in transitions], dtype=float)
        anch_arr = np.array([int(tr["anchored"]) for tr in transitions], dtype=float)

        w_b = 0.58
        ax_b.bar(x_b, ev_arr, width=w_b, color="#10b981", alpha=0.88, edgecolor="white", label=f"Evidence Shift ({totals['evidence_shift']})")
        ax_b.bar(x_b, echo_arr, width=w_b, bottom=ev_arr, color="#ef4444", alpha=0.88, edgecolor="white", label=f"Echo Assimilation ({totals['echo_assimilation']})")
        ax_b.bar(x_b, iso_arr, width=w_b, bottom=ev_arr + echo_arr, color="#3b82f6", alpha=0.86, edgecolor="white", label=f"Isolation / Dissent ({totals['isolation']})")
        ax_b.bar(x_b, anch_arr, width=w_b, bottom=ev_arr + echo_arr + iso_arr, color="#cbd5e1", alpha=0.80, edgecolor="white", label="Anchored Hold")

        max_stack = float(np.max(ev_arr + echo_arr + iso_arr + anch_arr)) if len(x_b) > 0 else 1.0
        ax_b.set_ylim(0.0, max_stack * 1.48 + 1.0)
        ax_b.set_xticks(x_b)
        ax_b.set_xticklabels([f"R{r}" for r in tr_rounds], fontsize=8.8)
        ax_b.legend(loc="upper left", fontsize=7.8, ncol=1, frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.95)
    else:
        ax_b.text(0.5, 0.5, "No multi-round transitions available.", ha="center", va="center", color="#64748b", transform=ax_b.transAxes)

    ax_b.set_xlabel("Transition Round", fontsize=10.0, fontweight="bold", color="#1e293b")
    ax_b.set_ylabel("Active Agent Transitions", fontsize=10.0, fontweight="bold", color="#1e293b")
    ax_b.set_title("B. Stance-Move Taxonomy: Evidence Shift vs. Echo Assimilation", fontsize=11.3, fontweight="bold", color="#0f172a", pad=9)
    ax_b.text(
        0.98,
        0.96,
        f"False-Consensus Risk: {risk:.2f}\nEcho Share of Alignments: {totals['echo_share']*100:.0f}%",
        transform=ax_b.transAxes,
        fontsize=8.3,
        fontweight="bold",
        color=v_tc,
        ha="right",
        va="top",
        bbox=dict(boxstyle="round,pad=0.34", facecolor=v_fc, edgecolor=v_ec, linewidth=0.9),
    )

    # Panel C: Belief Engine Uptake-Anchoring (u, a) Behavioral Map (arXiv:2605.15343)
    arch_colors = {
        "Anchored Holdout": "#7c3aed",
        "High-Uptake Conceder": "#059669",
        "Balanced Deliberator": "#1d4ed8",
        "Unexplained Drifter": "#dc2626",
        "Low-Signal Moderate": "#64748b",
    }
    ax_c.axvline(1.5, color="#94a3b8", linestyle="--", linewidth=1.0, alpha=0.75, zorder=1)
    ax_c.axhline(0.72, color="#94a3b8", linestyle="--", linewidth=1.0, alpha=0.75, zorder=1)

    rng_jitter = np.random.RandomState(42)
    coords_used: List[Tuple[float, float]] = []
    label_boxes: List[Tuple[float, float]] = []
    plotted_arch: set[str] = set()

    for prof in profiles:
        a_v = float(prof["anchoring_a"])
        u_v = float(prof["uptake_u"])
        r2_v = float(prof["belief_fit_r2"])
        arch = str(prof["archetype"])
        col = arch_colors.get(arch, "#475569")

        a_plot, u_plot = a_v, u_v
        for _ in range(12):
            if not any(abs(a_plot - cx) < 0.16 and abs(u_plot - cy) < 0.14 for cx, cy in coords_used):
                break
            a_plot = float(np.clip(a_v + rng_jitter.uniform(-0.26, 0.26), 0.06, 4.75))
            u_plot = float(np.clip(u_v + rng_jitter.uniform(-0.22, 0.22), 0.04, 3.65))
        coords_used.append((a_plot, u_plot))

        sz = 75.0 + 135.0 * r2_v
        lbl = arch if arch not in plotted_arch else None
        plotted_arch.add(arch)
        ax_c.scatter(
            [a_plot],
            [u_plot],
            s=sz,
            color=col,
            alpha=0.86,
            edgecolor="white",
            linewidth=1.1,
            zorder=4,
            label=lbl,
        )

        # Greedy collision-free label placement in data coordinates
        candidates = [
            (0.18, 0.10), (0.18, -0.14), (0.38, 0.24), (0.38, -0.26),
            (-0.62, 0.14), (-0.62, -0.16), (0.65, 0.36), (0.65, -0.36),
            (0.92, 0.50), (0.92, -0.48), (1.15, 0.18), (0.20, 0.42),
            (0.50, 0.56), (0.80, 0.70), (1.15, 0.44), (-0.85, 0.38),
        ]
        best_tx, best_ty = a_plot + 0.18, u_plot + 0.10
        best_score = -1e9
        for dx, dy in candidates:
            tx = float(np.clip(a_plot + dx, 0.02, 4.55))
            ty = float(np.clip(u_plot + dy, -0.10, 3.82))
            if tx > 3.25 and 1.45 < ty < 2.55:
                continue
            min_sep = min(
                (math.hypot((tx - bx) / 0.88, (ty - by) / 0.28) for bx, by in label_boxes),
                default=5.0,
            )
            dist_pen = math.hypot(tx - a_plot, ty - u_plot) * 0.45
            score = min(min_sep, 2.2) * 3.0 - dist_pen
            if score > best_score:
                best_score = score
                best_tx, best_ty = tx, ty
        label_boxes.append((best_tx, best_ty))
        needs_arrow = math.hypot(best_tx - a_plot, best_ty - u_plot) > 0.26
        ax_c.annotate(
            short_map[str(prof["speaker"])],
            xy=(a_plot, u_plot),
            xytext=(best_tx, best_ty),
            textcoords="data",
            fontsize=8.0,
            fontweight="bold",
            color="#1e293b",
            va="center",
            ha="left",
            arrowprops=(
                dict(arrowstyle="-", color="#94a3b8", lw=0.75, shrinkA=1, shrinkB=4)
                if needs_arrow
                else None
            ),
            zorder=5,
        )

    ax_c.set_xlim(-0.25, 5.25)
    ax_c.set_ylim(-0.32, 4.18)
    ax_c.text(2.85, -0.24, "Anchored Holdouts", fontsize=7.9, color="#6d28d9", ha="center", va="bottom", style="italic")
    ax_c.text(5.05, 3.96, "Balanced Deliberators", fontsize=7.9, color="#1d4ed8", ha="right", va="top", style="italic")
    ax_c.text(0.0, 3.96, "High-Uptake / Drifters", fontsize=7.9, color="#047857", ha="left", va="top", style="italic")
    ax_c.set_xlabel("Prior Anchoring  a  (Retains Initial Seed Stance →)", fontsize=10.0, fontweight="bold", color="#1e293b")
    ax_c.set_ylabel("Evidence Uptake  u  (Peer Responsiveness →)", fontsize=10.0, fontweight="bold", color="#1e293b")
    ax_c.set_title("C. Belief Engine Uptake–Anchoring (u, a) Map (2605.15343)", fontsize=11.3, fontweight="bold", color="#0f172a", pad=9)
    ax_c.legend(loc="center right", fontsize=7.6, frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.92)

    # Panel D: Stance Trajectories S(t) & Theorem 2 Conformal Decision Margin (arXiv:2610.28285 Eq. 8-9)
    ax_d.axhline(0.0, color="#475569", linestyle="--", linewidth=1.2, alpha=0.8, zorder=1, label="Decision Boundary S = 0")

    # Show up to 5 highest-movement speakers faintly for context
    move_order = sorted(
        range(len(resolved_speakers)),
        key=lambda idx: abs(float(obs_stances[-1, idx] - obs_stances[0, idx])) + abs(float(obs_stances[-1, idx])),
        reverse=True,
    )
    palette = ["#2563eb", "#ea580c", "#0d9488", "#9333ea", "#ca8a04"]
    for rank_i, spk_idx in enumerate(move_order[:5]):
        c_line = palette[rank_i % len(palette)]
        ax_d.plot(
            r_list,
            obs_stances[:, spk_idx],
            color=c_line,
            linestyle="-",
            linewidth=1.55,
            alpha=0.68,
            marker="o",
            markersize=3.8,
            zorder=3,
            label=short_labels[spk_idx],
        )

    ax_d.plot(
        r_list,
        coll_obs,
        color="#0f172a",
        linestyle="-",
        linewidth=2.7,
        marker="D",
        markersize=5.6,
        markeredgecolor="white",
        markeredgewidth=0.8,
        zorder=5,
        label="Collective Mean Stance S̄(t)",
    )

    if rho_cp > 1e-4:
        lo_band = [max(-1.05, v - rho_cp) for v in coll_obs]
        hi_band = [min(1.05, v + rho_cp) for v in coll_obs]
        ax_d.fill_between(
            r_list,
            lo_band,
            hi_band,
            color="#10b981",
            alpha=0.16,
            zorder=2,
            label=f"Certified Thm 2 Tube (±ρ_CP={rho_cp:.2f})",
        )

    ax_d.set_ylim(-1.12, 1.18)
    ax_d.set_xticks(r_list)
    ax_d.set_xlabel("Deliberation Round", fontsize=10.0, fontweight="bold", color="#1e293b")
    ax_d.set_ylabel("Dispute-Axis Stance  S(t) ∈ [−1, +1]", fontsize=10.0, fontweight="bold", color="#1e293b")
    ax_d.set_title("D. Stance Trajectories & Conformal Decision Margin (Thm 2)", fontsize=11.3, fontweight="bold", color="#0f172a", pad=9)
    ax_d.legend(loc="lower left", fontsize=7.6, ncol=2, frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.92)

    q_dec = float(margin["q_decision"])
    q_dec_str = "+∞" if not math.isfinite(q_dec) else f"{q_dec:.2f}"
    m_status = "CERTIFIED ROBUST" if rho_cp > 0.05 else "UNPROTECTED (Margin ≤ q_dec)"
    m_fc = "#ecfdf5" if rho_cp > 0.05 else "#fffbeb"
    m_ec = "#059669" if rho_cp > 0.05 else "#d97706"
    m_tc = "#065f46" if rho_cp > 0.05 else "#92400e"
    ax_d.text(
        0.98,
        0.96,
        f"Theorem 2 Robustness ({m_status}):\nNominal ρ̂={nom_m:.2f}  |  q_dec={q_dec_str}  |  ρ_CP={rho_cp:.2f}",
        transform=ax_d.transAxes,
        fontsize=8.0,
        fontweight="bold",
        color=m_tc,
        ha="right",
        va="top",
        bbox=dict(boxstyle="round,pad=0.33", facecolor=m_fc, edgecolor=m_ec, linewidth=0.9),
    )

    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        fig.savefig(output_path, dpi=dpi, facecolor="white")

    if show:
        plt.show()
    else:
        plt.close(fig)

    return fig
