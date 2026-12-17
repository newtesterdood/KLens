from __future__ import annotations

import math
import os
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

from klens.geometry import analyze_geometric_relationships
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
):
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
        records = list(getattr(processor, "transcript_buffer", []))
        appeared_mask = getattr(processor, "latest_appeared_mask", None)
        spoken_mask = getattr(processor, "latest_spoken_mask", None)
    else:
        Z = np.asarray(source)
        resolved_speakers = [f"Agent_{i + 1}" for i in range(Z.shape[1])] if speakers is None else list(speakers)
        resolved_rounds = list(range(1, Z.shape[0] + 1)) if rounds is None else list(rounds)
        records = None
        appeared_mask = None
        spoken_mask = None

    T, N, _ = Z.shape
    if T < 2 or N < 2:
        raise ValueError(f"Insufficient dimensions for geometry visualization: T={T}, N={N} (need >= 2).")

    return Z, resolved_speakers, resolved_rounds, records, appeared_mask, spoken_mask


def extract_geometric_relationships_data(
    Z: np.ndarray,
    speakers: Sequence[str],
    rounds: Sequence[int],
    records=None,
    active_mask: Optional[np.ndarray] = None,
    spoken_mask: Optional[np.ndarray] = None,
    seed: int = 42,
    threshold_mode: str = "adaptive",
) -> Dict[str, object]:
    return analyze_geometric_relationships(
        Z=Z,
        speakers=speakers,
        rounds=rounds,
        records=records,
        active_mask=active_mask,
        spoken_mask=spoken_mask,
        seed=seed,
        threshold_mode=threshold_mode,
    )


def _style_axis(ax) -> None:
    ax.set_facecolor("#ffffff")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#cbd5e1")
    ax.spines["bottom"].set_color("#cbd5e1")
    ax.tick_params(colors="#334155", labelsize=9.0)
    ax.grid(True, linestyle=":", linewidth=0.75, color="#e2e8f0", alpha=0.9)


def render_geometric_relationships_dashboard(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    output_path: Optional[str] = None,
    show: bool = False,
    title: str = "Extended Geometric Relationships & Deliberation Dynamics Atlas",
    dpi: int = 200,
    seed: int = 42,
    threshold_mode: Optional[str] = None,
):
    plt = _ensure_matplotlib(show=show)
    Z, resolved_speakers, resolved_rounds, records, appeared_mask, spoken_mask = _resolve_source_data(
        source, speakers, rounds
    )
    resolved_mode = threshold_mode or getattr(source, "threshold_mode", "adaptive")
    short_labels = _short_speaker_labels(resolved_speakers, max_len=12)
    short_map = dict(zip(resolved_speakers, short_labels))

    data = extract_geometric_relationships_data(
        Z=Z,
        speakers=resolved_speakers,
        rounds=resolved_rounds,
        records=records,
        active_mask=appeared_mask,
        spoken_mask=spoken_mask,
        seed=seed,
        threshold_mode=resolved_mode,
    )

    profiles: List[Dict[str, object]] = list(data["speaker_profiles"])
    poly = dict(data["polytope_topology"])
    shear = dict(data["shear"])
    limit_cycle = dict(data["limit_cycle"])
    rotations: List[Dict[str, object]] = list(data["round_rotations"])
    vortex_idx = float(data["vortex_circulation_index"])
    max_rot = float(data["max_frame_rotation_deg"])
    reframer = data["reframer_detected"]
    bridge = data["convex_bridge_detected"]
    bridge_applicable = bool(data.get("bridge_applicable", True))
    anchor = data.get("anchor_detected")
    satellite = data.get("satellite_detected")
    facilitators = list(data["procedural_facilitators"])

    fig = plt.figure(figsize=(18.2, 12.0), facecolor="white")
    gs = fig.add_gridspec(
        2,
        2,
        height_ratios=[1.10, 1.0],
        width_ratios=[1.26, 1.0],
        hspace=0.40,
        wspace=0.28,
        left=0.165,
        right=0.940,
        top=0.855,
        bottom=0.075,
    )

    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, 0])
    ax_d = fig.add_subplot(gs[1, 1])
    for ax in (ax_b, ax_c, ax_d):
        _style_axis(ax)

    fig.text(0.045, 0.956, title, fontsize=15.4, fontweight="bold", color="#0f172a", ha="left", va="top")
    ref_s = short_map[reframer] if reframer in short_map else "None"
    br_s = short_map[bridge] if bridge in short_map else ("n/a (<2 multi-member)" if not bridge_applicable else "None")
    anc_s = short_map[anchor] if anchor in short_map else "None"
    sat_s = short_map[satellite] if satellite in short_map else "None"
    fac_s = ", ".join(short_map.get(f, f) for f in facilitators[:3]) if facilitators else "None"
    fig.text(
        0.045,
        0.922,
        f"Polytope: {poly['label']} (K*={poly['terminal_k_star']:.2f}, θ̄={poly['mean_pairwise_angle_deg']:.0f}°)  |  "
        f"Max Rot={max_rot:.1f}° ({ref_s})  |  Anchor: {anc_s}  |  Bridge: {br_s}  |  Satellite: {sat_s}  |  Fac: {fac_s}",
        fontsize=9.3,
        color="#475569",
        ha="left",
        va="top",
    )

    poly_colors = {
        "Collapsed Consensus": ("#ecfdf5", "#059669", "#065f46"),
        "Bipolar Dipole": ("#fef2f2", "#ef4444", "#991b1b"),
        "Simplex Standoff": ("#fffbeb", "#d97706", "#92400e"),
        "Diffuse Multi-Pole": ("#eff6ff", "#2563eb", "#1e3a8a"),
    }
    p_fc, p_ec, p_tc = poly_colors.get(str(poly["label"]), ("#f8fafc", "#64748b", "#334155"))
    shear_badge = "SHEAR" if shear.get("detected") else f"MIGS={shear.get('migration_count', 0)}"
    cyc_badge = f"CYCLE {limit_cycle['period_rounds']:.1f}r" if limit_cycle.get("detected") and limit_cycle.get("period_rounds") else f"VORTEX {vortex_idx:.2f}"
    mode_tag = f"MODE={str(data.get('threshold_mode', 'adaptive')).upper()}"
    fig.text(
        0.940,
        0.948,
        f"{str(poly['label']).upper()}  |  {shear_badge}  |  {cyc_badge}  |  {mode_tag}",
        fontsize=8.3,
        fontweight="bold",
        color=p_tc,
        ha="right",
        va="top",
        bbox=dict(boxstyle="round,pad=0.38", facecolor=p_fc, edgecolor=p_ec, linewidth=1.1),
    )

    cols = [
        ("anchor_score", "Anchor"),
        ("orbiter_score", "Orbiter"),
        ("satellite_score", "Satellite"),
        ("bridge_score", "Bridge"),
        ("wedge_score", "Wedge"),
        ("reframer_score", "Reframer"),
        ("goalpost_score", "Goalpost"),
        ("shadow_score", "Shadow"),
        ("pendulum_score", "Pendulum"),
        ("vortex_score", "Vortex"),
        ("procedural_score", "Facilitator"),
    ]
    sorted_profs = sorted(
        profiles,
        key=lambda p: max(float(p[k]) for k, _ in cols),
        reverse=True,
    )[:14]

    mat = np.array([[float(p[k]) for k, _ in cols] for p in sorted_profs], dtype=float)
    ax_a.imshow(mat, cmap="YlGnBu", vmin=0.0, vmax=1.0, aspect="auto", zorder=2)
    ax_a.set_xticks(np.arange(len(cols)))
    ax_a.set_xticklabels([lbl for _, lbl in cols], fontsize=8.0, fontweight="bold", rotation=28, ha="right")
    ax_a.set_yticks(np.arange(len(sorted_profs)))

    short_role_tag = {
        "Procedural Facilitator": "Fac",
        "Moving Goalposts": "Goalpost",
        "Pendulum": "Pendulum",
        "Agenda Reframer": "Reframer",
        "Wedge Splitter": "Wedge",
        "Overton Shadow": "Shadow",
        "Convex Bridge": "Bridge",
        "Anchor": "Anchor",
        "Orbiter": "Orbiter",
        "Converger": "Conv",
        "Diverger": "Div",
        "Spiral In": "SpIn",
        "Spiral Out": "SpOut",
        "Satellite": "Sat",
        "Substantive Orthogonal": "Ortho",
        "Contrarian (180°)": "Contra",
        "Radial Outlier": "Outlier",
        "Consensus Core": "Core",
    }

    row_labels: List[str] = []
    for p in sorted_profs:
        tags = [short_role_tag.get(str(t), str(t)) for t in p.get("layer2_tags", [])]
        if tags:
            badge = "+".join(tags[:2])
        else:
            badge = short_role_tag.get(str(p["extended_role"]), str(p["extended_role"]))
        rv = float(p.get("radial_velocity", 0.0))
        rv_arrow = " ↓" if rv <= -0.08 else (" ↑" if rv >= 0.08 else "")
        row_labels.append(f"{short_map[str(p['speaker'])]} [{badge}]{rv_arrow}")

    ax_a.set_yticklabels(row_labels, fontsize=7.9, color="#1e293b")
    for r_i in range(mat.shape[0]):
        for c_i in range(mat.shape[1]):
            col_key = cols[c_i][0]
            if col_key == "bridge_score" and not bridge_applicable:
                ax_a.text(c_i, r_i, "n/a", ha="center", va="center", fontsize=7.0, color="#64748b", style="italic")
                continue
            val = float(mat[r_i, c_i])
            txt_col = "white" if val >= 0.56 else "#1e293b"
            ax_a.text(c_i, r_i, f"{val:.2f}", ha="center", va="center", fontsize=7.2, color=txt_col, fontweight="bold" if val >= 0.45 else "normal")
    for spine in ax_a.spines.values():
        spine.set_color("#cbd5e1")
    ax_a.set_title("A. Speaker Layer 2 Motion & Relational Signature Matrix (Multi-Label)", fontsize=11.1, fontweight="bold", color="#0f172a", pad=9)

    role_palette = {
        "Procedural Facilitator": "#64748b",
        "Moving Goalposts": "#dc2626",
        "Pendulum": "#ea580c",
        "Anchor": "#0f766e",
        "Agenda Reframer": "#2563eb",
        "Wedge Splitter": "#9333ea",
        "Overton Shadow": "#0d9488",
        "Convex Bridge": "#059669",
        "Satellite": "#db2777",
        "Substantive Orthogonal": "#ca8a04",
        "Contrarian (180°)": "#b91c1c",
        "Radial Outlier": "#7c3aed",
        "Consensus Core": "#3b82f6",
    }

    ax_b.axvline(0.0, color="#94a3b8", linestyle="--", linewidth=1.0, alpha=0.75, zorder=1)
    ax_b.axhline(0.0, color="#94a3b8", linestyle="--", linewidth=1.0, alpha=0.75, zorder=1)
    ax_b.axhline(-0.50, color="#f59e0b", linestyle=":", linewidth=1.0, alpha=0.75, zorder=1)

    placed_pts: List[Tuple[float, float]] = []
    label_boxes: List[Tuple[float, float]] = []
    seen_roles: set[str] = set()
    rng_j = np.random.RandomState(seed)

    for p in sorted_profs:
        vx = float(p["velocity_parallelism"])
        vy = float(p["velocity_autocorr"])
        role = str(p["extended_role"])
        col = role_palette.get(role, "#3b82f6")
        sz = 55.0 + 36.0 * float(p["effective_rank"])

        px, py = vx, vy
        for _ in range(10):
            if not any(abs(px - ox) < 0.06 and abs(py - oy) < 0.06 for ox, oy in placed_pts):
                break
            px = float(np.clip(vx + rng_j.uniform(-0.07, 0.07), -0.96, 0.96))
            py = float(np.clip(vy + rng_j.uniform(-0.07, 0.07), -0.96, 0.96))
        placed_pts.append((px, py))

        lbl = short_role_tag.get(role, role) if role not in seen_roles else None
        seen_roles.add(role)
        ax_b.scatter([px], [py], s=sz, color=col, alpha=0.86, edgecolor="white", linewidth=1.0, zorder=4, label=lbl)

        cands = [
            (0.08, 0.08), (0.08, -0.09), (-0.34, 0.08), (-0.34, -0.09),
            (0.18, 0.16), (0.18, -0.18), (-0.42, 0.16), (-0.42, -0.16),
            (0.26, 0.0), (-0.48, 0.0), (0.0, 0.22), (0.0, -0.22),
        ]
        best_tx, best_ty = float(np.clip(px + 0.08, -0.95, 0.72)), float(np.clip(py + 0.08, -0.95, 0.92))
        best_sc = -1e9
        for dx, dy in cands:
            tx = float(np.clip(px + dx, -0.96, 0.68))
            ty = float(np.clip(py + dy, -0.94, 0.88))
            if tx < -0.15 and ty > 0.45:
                continue
            min_sep = min((math.hypot((tx - bx) / 0.34, (ty - by) / 0.16) for bx, by in label_boxes), default=4.0)
            sc = min(min_sep, 2.0) * 3.0 - math.hypot(tx - px, ty - py) * 0.9
            if sc > best_sc:
                best_sc = sc
                best_tx, best_ty = tx, ty
        label_boxes.append((best_tx, best_ty))
        needs_arr = math.hypot(best_tx - px, best_ty - py) > 0.14
        ax_b.annotate(
            short_map[str(p["speaker"])],
            xy=(px, py),
            xytext=(best_tx, best_ty),
            textcoords="data",
            fontsize=7.9,
            fontweight="bold",
            color="#1e293b",
            va="center",
            ha="left",
            arrowprops=(dict(arrowstyle="-", color="#94a3b8", lw=0.7, shrinkA=1, shrinkB=4) if needs_arr else None),
            zorder=5,
        )

    ax_b.set_xlim(-1.08, 1.08)
    ax_b.set_ylim(-1.08, 1.08)
    ax_b.text(1.02, 0.98, "Parallel Momentum\n(Overton Shadow)", fontsize=7.6, color="#0f766e", ha="right", va="top", style="italic")
    ax_b.text(-1.02, -0.98, "Back-and-Forth\n(Pendulum Zone)", fontsize=7.6, color="#c2410c", ha="left", va="bottom", style="italic")
    ax_b.set_xlabel("Velocity Parallelism  cos(vᵢ, v_group)", fontsize=9.8, fontweight="bold", color="#1e293b")
    ax_b.set_ylabel("Velocity Persistence  cos(vᵢ(t), vᵢ(t−1))", fontsize=9.8, fontweight="bold", color="#1e293b")
    ax_b.set_title("B. Velocity Geometry: Shadows, Pendulums & Vortex Curl", fontsize=11.3, fontweight="bold", color="#0f172a", pad=9)
    ax_b.legend(loc="upper left", fontsize=7.5, ncol=2, frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.94)

    # Panel C: Grassmannian Frame Rotation & Wedge Bifurcations
    if rotations:
        r_xs = np.arange(len(rotations))
        r_lbls = [f"R{int(r['round'])-1}→R{int(r['round'])}" for r in rotations]
        angs = [float(r["principal_angle_deg"]) for r in rotations]
        dk_stars = [float(r["delta_k_star"]) for r in rotations]

        bar_cols = ["#2563eb" if a >= 35.0 else "#93c5fd" for a in angs]
        ax_c.bar(r_xs, angs, width=0.52, color=bar_cols, alpha=0.82, edgecolor="white", linewidth=0.9, zorder=3, label="Frame Rotation Θ(Vₜ₋₁, Vₜ) [°]")
        ax_c.set_ylim(0.0, max(125.0, max(angs) * 1.48))

        for xi, ang, rot in zip(r_xs, angs, rotations):
            rf_spk = rot["reframer"]
            lbl_top = f"{ang:.0f}°" + (f"\n{short_map.get(rf_spk, rf_spk)}" if rf_spk and ang >= 25.0 else "")
            ax_c.text(xi, ang + 2.0, lbl_top, ha="center", va="bottom", fontsize=7.6, color="#1e3a8a", fontweight="bold")

        ax_c.set_xticks(r_xs)
        ax_c.set_xticklabels(r_lbls, fontsize=8.4)
        ax_c.set_xlabel("Round Transition", fontsize=9.8, fontweight="bold", color="#1e293b")
        ax_c.set_ylabel("Grassmannian Principal Angle Θ [deg]", fontsize=9.8, fontweight="bold", color="#1d4ed8")

        ax_c2 = ax_c.twinx()
        ax_c2.spines["top"].set_visible(False)
        ax_c2.spines["right"].set_color("#0d9488")
        ax_c2.tick_params(axis="y", colors="#0f766e", labelsize=8.8)
        ax_c2.axhline(0.0, color="#94a3b8", linestyle="--", linewidth=0.9, alpha=0.6, zorder=1)
        ax_c2.plot(
            r_xs,
            dk_stars,
            color="#0d9488",
            linestyle="-",
            linewidth=2.2,
            marker="o",
            markersize=5.6,
            markeredgecolor="white",
            markeredgewidth=0.8,
            zorder=5,
            label="Channel Split ΔK*(t)",
        )
        wedge_xs = [xi for xi, rot in zip(r_xs, rotations) if rot["wedge_splitter"] is not None]
        if wedge_xs:
            ax_c2.scatter(
                wedge_xs,
                [dk_stars[i] for i in wedge_xs],
                marker="*",
                s=165,
                color="#dc2626",
                edgecolor="white",
                linewidth=0.7,
                zorder=7,
                label="Wedge Bifurcation Event",
            )
        dk_lim = max(0.8, max(abs(v) for v in dk_stars) * 1.45)
        ax_c2.set_ylim(-dk_lim, dk_lim)
        ax_c2.set_ylabel("Effective Channel Shift ΔK*(t)", fontsize=9.6, fontweight="bold", color="#0f766e")

        h1, l1 = ax_c.get_legend_handles_labels()
        h2, l2 = ax_c2.get_legend_handles_labels()
        ax_c.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=7.6, frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.94)
    else:
        ax_c.text(0.5, 0.5, "Insufficient rounds for rotation analysis.", ha="center", va="center", color="#64748b", transform=ax_c.transAxes)
    ax_c.set_title("C. Grassmannian Frame Rotation & Wedge Bifurcations", fontsize=11.3, fontweight="bold", color="#0f172a", pad=9)

    # Panel D: Internal Effective Rank (Broken Record vs. Umbrella) & Convex Bridge Markers
    rank_profs = sorted(sorted_profs, key=lambda p: float(p["effective_rank"]))
    ys_d = np.arange(len(rank_profs))
    prs = [float(p["effective_rank"]) for p in rank_profs]
    style_colors = {
        "Broken Record": "#f59e0b",
        "Balanced Scope": "#3b82f6",
        "Umbrella Synthesizer": "#10b981",
    }
    d_cols = [style_colors.get(str(p["rank_style"]), "#3b82f6") for p in rank_profs]
    ax_d.barh(ys_d, prs, height=0.60, color=d_cols, alpha=0.84, edgecolor="white", linewidth=0.8, zorder=3)
    for yi, p in zip(ys_d, rank_profs):
        pr_v = float(p["effective_rank"])
        br_v = float(p["bridge_score"])
        tag = f" {pr_v:.2f}" + (f"  [Bridge {br_v:.2f}]" if br_v >= 0.35 else "")
        ax_d.text(pr_v + 0.05, yi, tag, va="center", ha="left", fontsize=7.9, color="#1e293b", fontweight="bold")

    ax_d.set_yticks(ys_d)
    ax_d.set_yticklabels([short_map[str(p["speaker"])] for p in rank_profs], fontsize=8.3)
    ax_d.set_xlim(0.0, max(prs + [2.0]) * 1.48)
    ax_d.set_ylim(-0.7, len(rank_profs) + 1.85)
    ax_d.set_xlabel("Internal Effective Rank PRᵢ  (Broken Record ← → Umbrella Synthesizer)", fontsize=9.6, fontweight="bold", color="#1e293b")
    ax_d.set_title("D. Speaker Dimensionality Spectrum & Polytope Topology", fontsize=11.3, fontweight="bold", color="#0f172a", pad=9)

    from matplotlib.patches import Patch
    legend_handles = [
        Patch(facecolor="#f59e0b", label="Broken Record"),
        Patch(facecolor="#3b82f6", label="Balanced Scope"),
        Patch(facecolor="#10b981", label="Umbrella Synthesizer"),
    ]
    ax_d.legend(handles=legend_handles, loc="lower right", fontsize=7.8, frameon=True, facecolor="white", edgecolor="#e2e8f0", framealpha=0.94)
    cyc_info = f"Cycle T={limit_cycle['period_rounds']:.1f}r" if limit_cycle.get("detected") and limit_cycle.get("period_rounds") else "Cycle: None"
    sh_info = f"Shear: {'YES' if shear.get('detected') else 'NO'} (migs={shear.get('migration_count', 0)})"
    ax_d.text(
        0.985,
        0.96,
        f"Polytope: {poly['label']}\nFactions={poly['faction_count']} | K*={poly['terminal_k_star']:.2f} | θ̄={poly['mean_pairwise_angle_deg']:.0f}°\n{sh_info} | {cyc_info}",
        transform=ax_d.transAxes,
        fontsize=7.7,
        fontweight="bold",
        color=p_tc,
        ha="right",
        va="top",
        bbox=dict(boxstyle="round,pad=0.33", facecolor=p_fc, edgecolor=p_ec, linewidth=0.9),
    )

    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        fig.savefig(output_path, dpi=dpi, facecolor="white")

    if show:
        plt.show()
    else:
        plt.close(fig)

    return fig
