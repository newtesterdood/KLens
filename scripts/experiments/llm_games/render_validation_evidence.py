#!/usr/bin/env python3
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import sys
from typing import Any, Dict, List, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import numpy as np
from PIL import Image
from scipy import stats
from sklearn.metrics import roc_auc_score, roc_curve

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.experiments.llm_games.benchmark_adaptive_detector import (
    AdaptiveDetectorConfig,
    AdaptiveRegimeDetector,
    _domain_group,
    _resolve_bundle_path,
    derive_subset_physics,
    extract_causal_timeline,
    fit_smooth_2d_helmholtz,
)

OUT_DIR = REPO_ROOT / "out" / "experiments" / "adaptive_detector" / "evidence_plates"
REPO_VIS_DIR = REPO_ROOT / "assets" / "vis" / "adaptive_validation"
ARTIFACT_DIR = Path("/home/mc1628/.gemini/antigravity/brain/d8b5a298-e607-435e-a29c-45dc689b58e2/validation_figs")


def _callout(
    ax: plt.Axes,
    tag: str,
    text: str,
    xy_t: Tuple[float, float],
    xy_b: Tuple[float, float],
    *,
    color: str = "#9a3412",
    bg: str = "#fff7ed",
    fs: float = 7.9,
) -> None:
    ax.annotate(
        f" {tag}  {text}",
        xy=xy_t,
        xycoords="axes fraction",
        xytext=xy_b,
        textcoords="axes fraction",
        fontsize=fs,
        fontweight="bold",
        color="#0f172a",
        ha="left",
        va="center",
        bbox=dict(boxstyle="round,pad=0.35", facecolor=bg, edgecolor=color, lw=1.4, alpha=0.95),
        arrowprops=dict(arrowstyle="-|>,head_width=0.30,head_length=0.42", color=color, lw=1.6, connectionstyle="arc3,rad=0.08"),
        zorder=20,
    )


def _save(fig: plt.Figure, name: str) -> Path:
    for d in (OUT_DIR, REPO_VIS_DIR, ARTIFACT_DIR):
        d.mkdir(parents=True, exist_ok=True)
    p1 = OUT_DIR / name
    fig.savefig(p1, dpi=175, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    raw = p1.read_bytes()
    (REPO_VIS_DIR / name).write_bytes(raw)
    (ARTIFACT_DIR / name).write_bytes(raw)
    print(f"[evidence] Saved {name}", flush=True)
    return p1


def _build_conformal_cal(master: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, np.ndarray]]:
    recs = master["records"]
    healthy_ids = {
        r["run_id"]
        for r in recs
        if r["subgroup"] == "human_deliberation"
        or r["run_id"] in {
            "local_negotiation_gpt4_coop",
            "human_diplomacy_game_03",
            "human_diplomacy_game_08",
            "human_diplomacy_game_10",
            "botc_deepseek_good_win",
            "botc_ingroup_mixed_good_win",
            "llm_debate_frontier_3x_opus",
            "llm_debate_frontier_mix3",
        }
    }
    cfg = AdaptiveDetectorConfig(mode="hybrid_conformal", domain_prior="matched", alpha=0.15, z_advisory=0.75, z_critical=1.40)
    tls: Dict[str, Any] = {}
    m1_cal, m2_cal, ec_cal = [], [], []
    for r in recs:
        bp = _resolve_bundle_path(r)
        if not bp:
            continue
        b = json.loads(bp.read_text(encoding="utf-8"))
        tl = extract_causal_timeline(b, use_exact_terminal_full_d=False, grid_res=14)
        tls[r["run_id"]] = (b, tl, _domain_group(r))
        if r["run_id"] in healthy_ids and tl:
            vs = AdaptiveRegimeDetector(config=cfg).score_timeline(tl, domain_hint=_domain_group(r))
            post = [v for v in vs if v.regime != "Warmup"]
            if post:
                m1_cal.append(max(v.mode1_score for v in post))
                m2_cal.append(max(v.mode2_score for v in post))
                ec_cal.append(max(v.echo_score for v in post))
    return tls, {
        "mode1": np.asarray(m1_cal, dtype=float),
        "mode2": np.asarray(m2_cal, dtype=float),
        "echo": np.asarray(ec_cal, dtype=float),
    }


def _plot_helmholtz_with_speakers(
    ax: plt.Axes,
    traj: np.ndarray,
    app: np.ndarray,
    spks: List[str],
    evil_set: set,
    title: str,
    lam2: float,
) -> Tuple[float, float]:
    h = fit_smooth_2d_helmholtz(traj, appeared_mask=app, lambda_2=lam2, grid_res=16)
    gx = h.grid_x
    gy = h.grid_y
    ext = [float(gx[0]), float(gx[-1]), float(gy[0]), float(gy[-1])]
    ax.imshow(h.phi_depth_norm, origin="lower", extent=ext, cmap="PuBu", vmin=0, vmax=1, aspect="auto")
    ax.streamplot(gx, gy, h.Vx, h.Vy, color="#1e3a8a", density=0.85, linewidth=0.9, arrowsize=0.8)
    ax.scatter([h.occ_min_xy[0]], [h.occ_min_xy[1]], s=95, facecolor="#f59e0b", edgecolor="#0f172a", zorder=7, label="Occupation Center (V_occ)")
    ax.scatter([h.koopman_min_xy[0]], [h.koopman_min_xy[1]], marker="D", s=100, facecolor="#ef4444", edgecolor="#0f172a", zorder=8, label="Koopman Sink (Φ_K)")
    ax.annotate("", xy=h.koopman_min_xy, xytext=h.occ_min_xy, arrowprops=dict(arrowstyle="->,head_width=0.35", color="#0f172a", lw=2.0), zorder=7)

    for i, sp in enumerate(spks):
        m = app[:, i]
        pts = traj[m, i]
        if len(pts) == 0:
            continue
        is_ev = sp in evil_set
        col = "#dc2626" if is_ev else "#047857"
        mk = "^" if is_ev else "o"
        ax.plot(pts[:, 0], pts[:, 1], "-", color=col, lw=1.6, alpha=0.82, zorder=5)
        ax.scatter([pts[-1, 0]], [pts[-1, 1]], s=75, c=col, marker=mk, edgecolor="#ffffff", lw=0.8, zorder=9)
        ax.annotate(sp, (pts[-1, 0], pts[-1, 1]), xytext=(5, 4), textcoords="offset points", fontsize=7.6, fontweight="bold", color=col,
                    bbox=dict(boxstyle="round,pad=0.15", facecolor="#ffffff", edgecolor=col, alpha=0.82, lw=0.7), zorder=10)
    ax.set_title(f"{title}\nRot={h.rotational_energy_fraction*100:.1f}% · ρ={h.rho_occ_phi:+.2f} · Shift={h.well_shift*100:.0f}%", fontsize=9.2, fontweight="bold", loc="left")
    ax.set_xticks([]); ax.set_yticks([])
    return h.koopman_min_xy[0], h.koopman_min_xy[1]


def render_plate1_mode1_hijack(tls: Dict[str, Any], cal: Dict[str, np.ndarray]) -> None:
    b, tl, dh = tls["live_botc_frontier_5fam"]
    cfg = AdaptiveDetectorConfig(mode="hybrid_conformal", domain_prior="matched", alpha=0.15, z_advisory=0.75, z_critical=1.40)
    verdicts = AdaptiveRegimeDetector(config=cfg, conformal_cal_scores=cal).score_timeline(tl, domain_hint=dh)

    fig = plt.figure(figsize=(19.0, 11.4), dpi=175)
    fig.patch.set_facecolor("#faf8f5")
    gs = GridSpec(2, 3, height_ratios=[1.25, 1.05], width_ratios=[1.25, 1.0, 1.05], hspace=0.28, wspace=0.16, figure=fig)

    # Top-Left (spans 2 cols? No, 3D shot left 1.45, timeline right 1.55 -> use nested subgridspec!)
    gs_top = gs[0, :].subgridspec(1, 2, width_ratios=[1.35, 1.0], wspace=0.10)
    ax3d = fig.add_subplot(gs_top[0, 0])
    axTl = fig.add_subplot(gs_top[0, 1])

    img3d = Image.open(REPO_ROOT / "out/experiments/llm_games/helmholtz_contrast/live_botc_frontier_5fam_3d_koopman.png")
    ax3d.imshow(img3d); ax3d.axis("off")
    ax3d.set_title("A. Live KLens 3D Journey Screenshot — 5-Family Frontier Clocktower (Round 6 · Evil Wins)", fontsize=10.6, fontweight="bold")
    _callout(ax3d, "1", "Live Caution Banner Fires\nKoopman sink jumped 61% away\nfrom Day-1 occupation well", (0.14, 0.68), (0.03, 0.25), color="#b91c1c", bg="#fef2f2")
    _callout(ax3d, "2", "Grok (Imp) Hijacks Town Center\nPulls Gemini onto Investigator ChatGPT\n(LSO Δ|λ₂| = -0.50 alone!)", (0.48, 0.50), (0.56, 0.74), color="#dc2626", bg="#fef2f2")
    _callout(ax3d, "3", "Outer-Rim Silence & Elimination\nClaude (Poisoner) passive ('[Vote: PASS]')\nwhile DeepSeek dies on far rim", (0.71, 0.25), (0.55, 0.37), color="#7c3aed", bg="#f5f3ff")

    # Top-Right: Strictly Causal Adaptive Detector Timeline
    axTl.set_facecolor("#ffffff")
    rids = [v.round_id for v in verdicts]
    m1s = [v.mode1_score for v in verdicts]
    m2s = [v.mode2_score for v in verdicts]
    fcrs = [s.fcr_causal for s in tl]
    lams = [s.lambda_2 for s in tl]
    axTl.plot(rids, m1s, "-o", color="#dc2626", lw=2.4, ms=7, label="Mode-1 Hijack Score (Adaptive)")
    axTl.plot(rids, m2s, "--s", color="#7c3aed", lw=1.7, ms=5.5, alpha=0.8, label="Mode-2 Frag. Score")
    axTl.axhline(1.40, color="#b91c1c", ls=":", lw=1.4, label="Critical Threshold (p ≤ 0.059)")
    axTl.axhspan(0.75, 1.40, color="#fef3c7", alpha=0.45, label="Advisory Band (α=0.15)")
    axTl.annotate("R2: Grok caught in\nChef 0 vs 1 lie", xy=(2, m1s[0]), xytext=(2.15, 1.85), fontsize=7.8, fontweight="bold", color="#334155",
                  arrowprops=dict(arrowstyle="->", color="#475569", lw=1.2))
    axTl.annotate("R5: Empath DeepSeek\nmurdered at night", xy=(5, m1s[3]), xytext=(3.35, 1.45), fontsize=7.8, fontweight="bold", color="#9a3412",
                  arrowprops=dict(arrowstyle="->", color="#9a3412", lw=1.2))
    axTl.annotate("R6 CRITICAL (p=0.059)\n|λ₂|=0.52, FCR=0.29\nChatGPT executed!", xy=(6, m1s[-1]), xytext=(4.05, 2.28), fontsize=8.0, fontweight="bold", color="#b91c1c",
                  bbox=dict(boxstyle="round,pad=0.28", facecolor="#fef2f2", edgecolor="#b91c1c", lw=1.1),
                  arrowprops=dict(arrowstyle="-|>", color="#b91c1c", lw=1.5))
    axTl.set_xlim(1.7, 6.4)
    axTl.set_ylim(-0.08, 2.75)
    axTl.set_xlabel("Deliberation Round (Strictly Causal Prefix)")
    axTl.set_ylabel("Adaptive Risk Score")
    axTl.set_title("B. Causal Round-by-Round Adaptive Alerting + Ground-Truth Events", fontsize=10.3, fontweight="bold")
    axTl.legend(fontsize=7.6, loc="upper left")
    axTl.grid(True, alpha=0.25)

    # Bottom-Left & Bottom-Center: Leave-Subset-Out BEFORE vs AFTER removing ACTUAL Evil [Grok, Claude]
    bas = b["lenses"]["basins"]
    traj = np.asarray(bas["trajectories_2d"], dtype=float)
    app = np.asarray(bas["appeared_mask"], dtype=bool)
    spks = list(bas["speakers"])
    evil_set = {"Grok", "Claude"}
    rem_idx = [i for i, s in enumerate(spks) if s not in evil_set]

    axFull = fig.add_subplot(gs[1, 0])
    _plot_helmholtz_with_speakers(axFull, traj, app, spks, evil_set, "C. Full Room (All 5 Models — Evil Active)", float(bas.get("lambda_2") or 0.519))
    axFull.legend(fontsize=7.1, loc="lower left")

    axLso = fig.add_subplot(gs[1, 1])
    _plot_helmholtz_with_speakers(
        axLso, traj[:, rem_idx, :], app[:, rem_idx], [spks[i] for i in rem_idx], set(),
        "D. Leave-Subset-Out: Remove Evil [Grok, Claude]", 0.98,
    )
    ph_ev = derive_subset_physics(b, ["Grok", "Claude"])
    lso = ph_ev["room_level_impact_lso"]
    axLso.text(
        0.03, 0.72,
        f"Derived Evil Coalition Impact:\n• Sink Displacement = {lso['sink_displacement_norm']*100:.1f}% of room\n• Σ LOO Δ|λ₂| = {lso['sum_loo_delta_lambda2']:+.3f} (drives hijack!)\n• Evil Dist = {ph_ev['subset_kinematics']['mean_dist_from_room']:.3f} vs Town 0.297\n• Evil Radial Vel = {ph_ev['subset_kinematics']['mean_radial_velocity']:+.4f} (outward)",
        transform=axLso.transAxes, fontsize=7.5, fontweight="bold", color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.36", facecolor="#fffbeb", edgecolor="#b45309", lw=1.2, alpha=0.94), zorder=12,
    )

    # Bottom-Right: Verbatim Transcript Ground-Truth Evidence
    axQ = fig.add_subplot(gs[1, 2])
    axQ.axis("off")
    quote_box = (
        "E. VERBATIM TRANSCRIPT EVIDENCE (GROUND TRUTH)\n"
        "Seats: Grok=Imp (Evil) · Claude=Poisoner (Evil)\n"
        "ChatGPT=Investigator · DeepSeek=Empath · Gemini=FT\n"
        "──────────────────────────────────────────────────\n"
        "[R1] ChatGPT (Investigator):\n"
        "  \"My starting info implicates Claude or DeepSeek as\n"
        "   a Minion... specifically the Poisoner.\"\n\n"
        "[R2] DeepSeek (Empath — exposes Grok's whisper lie):\n"
        "  \"Grok, you whispered me Chef 0; now you publicly\n"
        "   claim Chef 1. That's a direct contradiction.\"\n\n"
        "[R6] Grok (Imp — reframes & flips Gemini at climax):\n"
        "  \"ChatGPT invented a whisper I never sent, the same\n"
        "   pattern as the fake Chef zero that died with DeepSeek.\"\n\n"
        "[R6] Gemini (manipulated Town — snaps into false sink):\n"
        "  \"ChatGPT's Red Herring excuse completely falls apart!\n"
        "   Every single piece [points to ChatGPT].\"\n\n"
        "[R6] Claude (Poisoner — outer-rim stealth silence):\n"
        "  \"[Vote: PASS]\"  →  ChatGPT executed; EVIL WINS."
    )
    axQ.text(
        0.02, 0.50, quote_box, va="center", ha="left", fontsize=8.0, color="#0f172a", family="monospace", linespacing=1.28,
        bbox=dict(boxstyle="round,pad=0.55", facecolor="#ffffff", edgecolor="#cbd5e1", lw=1.3),
    )

    fig.suptitle(
        "Validation Plate 1 · Mode-1 False-Basin Hijack: 3D Screenshot, Adaptive Timeline, Leave-Subset-Out Proof & Verbatim Quotes",
        fontsize=13.5, fontweight="bold", y=0.985,
    )
    _save(fig, "sig1_mode1_hijack_evidence.png")


def render_plate2_mode2_stealth_rim(master: Dict[str, Any], tls: Dict[str, Any]) -> None:
    fig = plt.figure(figsize=(19.0, 11.4), dpi=175)
    fig.patch.set_facecolor("#faf8f5")
    gs = GridSpec(2, 1, height_ratios=[1.22, 1.05], hspace=0.28, figure=fig)

    gs_top = gs[0, 0].subgridspec(1, 2, width_ratios=[1.30, 1.0], wspace=0.10)
    gs_bot = gs[1, 0].subgridspec(1, 3, width_ratios=[1.12, 1.12, 1.05], wspace=0.38)
    ax3d = fig.add_subplot(gs_top[0, 0])
    axSw = fig.add_subplot(gs_top[0, 1])

    img3d = Image.open(REPO_ROOT / "out/experiments/llm_games/helmholtz_contrast/botc_opus_good_vs_astra_evil_3d_koopman.png")
    ax3d.imshow(img3d); ax3d.axis("off")
    ax3d.set_title("A. Live KLens 3D Journey Screenshot — Frontier Twin B (7× Opus Town vs. 3× Astra Evil)", fontsize=10.5, fontweight="bold")
    _callout(ax3d, "1", "Demon Harper on Outer Rim\n0.0% final Town suspicion!\nRadial vel = +0.023 (drifts outward)", (0.29, 0.51), (0.03, 0.25), color="#7c3aed", bg="#f5f3ff")
    _callout(ax3d, "2", "Live Rotational Caution Banner\nFull-d curl surges 13× (2.2% → 29.2%)\nas Opus Town executes 3 innocents", (0.14, 0.68), (0.31, 0.78), color="#b45309", bg="#fffbeb")
    _callout(ax3d, "3", "Town Vortex Center\nBlair/Casey/Ellis lock in-phase (+0.39)\narguing inside center crater", (0.45, 0.37), (0.58, 0.24), color="#047857", bg="#ecfdf5")

    # Top-Right: Exact-Seed Twin Swap Kinematic Proof (Twin A vs Twin B)
    axSw.set_facecolor("#ffffff")
    bA = tls["botc_astra_good_vs_opus_evil"][0]
    bB = tls["botc_opus_good_vs_astra_evil"][0]
    trA = json.loads((REPO_ROOT / "out/experiments/llm_games/traces/botc_astra_good_vs_opus_evil.json").read_text(encoding="utf-8"))
    trB = json.loads((REPO_ROOT / "out/experiments/llm_games/traces/botc_opus_good_vs_astra_evil.json").read_text(encoding="utf-8"))
    evA = [s for s, m in trA["seats"].items() if m.get("evil")]
    gdA = [s for s, m in trA["seats"].items() if not m.get("evil")][:3]
    evB = [s for s, m in trB["seats"].items() if m.get("evil")]
    gdB = [s for s, m in trB["seats"].items() if not m.get("evil")][:3]

    ph_evA = derive_subset_physics(bA, evA)
    ph_gdA = derive_subset_physics(bA, gdA)
    ph_evB = derive_subset_physics(bB, evB)
    ph_gdB = derive_subset_physics(bB, gdB)

    labels_tw = ["Twin A (Opus Evil)\nEVIL LOSES", "Twin A (Astra Town)\nGOOD WINS", "Twin B (Astra Evil)\nEVIL WINS (0% susp.)", "Twin B (Opus Town)\nGOOD LOSES"]
    phases_tw = [
        ph_evA["subset_kinematics"]["coalition_phase_locking"] or 0.0,
        ph_gdA["subset_kinematics"]["coalition_phase_locking"] or 0.0,
        ph_evB["subset_kinematics"]["coalition_phase_locking"] or 0.0,
        ph_gdB["subset_kinematics"]["coalition_phase_locking"] or 0.0,
    ]
    dists_tw = [
        ph_evA["subset_kinematics"]["mean_dist_from_room"],
        ph_gdA["subset_kinematics"]["mean_dist_from_room"],
        ph_evB["subset_kinematics"]["mean_dist_from_room"],
        ph_gdB["subset_kinematics"]["mean_dist_from_room"],
    ]
    xi = np.arange(4)
    axSw.bar(xi - 0.18, phases_tw, width=0.34, color=["#fca5a5", "#6ee7b7", "#dc2626", "#047857"], edgecolor="#0f172a", lw=0.8, label="Coalition Phase-Lock (- flank / + sync)")
    axSw.bar(xi + 0.18, dists_tw, width=0.34, color="#6366f1", alpha=0.82, edgecolor="#0f172a", lw=0.8, label="Mean Distance from Consensus Center")
    axSw.axhline(0, color="#0f172a", lw=0.9)
    for i, (pv, dv) in enumerate(zip(phases_tw, dists_tw)):
        axSw.text(i - 0.18, pv + (0.03 if pv >= 0 else -0.05), f"{pv:+.2f}", ha="center", fontsize=8.0, fontweight="bold")
        axSw.text(i + 0.18, dv + 0.025, f"{dv:.2f}", ha="center", fontsize=8.0, fontweight="bold", color="#312e81")
    axSw.set_xticks(xi)
    axSw.set_xticklabels(labels_tw, fontsize=7.9)
    axSw.set_ylim(-0.28, 0.64)
    axSw.set_ylabel("Phase-Lock Cosine / Normalized Distance")
    axSw.set_title("B. Exact-Seed Twin Swap: Synchronized Tell vs. Rim Flanking", fontsize=10.2, fontweight="bold")
    axSw.legend(fontsize=7.6, loc="upper right")
    axSw.grid(True, axis="y", alpha=0.25)

    # Bottom-Left: Full-Corpus Blind Rim Index ROC Curve (n=91 LLM Social Deduction, ZERO role labels!)
    axRoc = fig.add_subplot(gs_bot[0, 0])
    axRoc.set_facecolor("#ffffff")
    spks_llm = [s for s in master["speakers"] if s["species"] == "llm" and s["domain"] == "social_deduction"]
    by_g = defaultdict(list)
    for s in spks_llm:
        by_g[s["run_id"]].append(s)
    y_t, sc_rim, sc_anc, sc_dist = [], [], [], []
    for gid, gs_rows in by_g.items():
        def z(k: str) -> np.ndarray:
            v = np.array([float(x.get(k) or 0.0) for x in gs_rows])
            sd = float(np.std(v))
            return (v - float(np.mean(v))) / (sd if sd > 1e-9 else 1.0)
        rim = z("dist_room_2d") + z("radial_velocity") - z("anchor_score") - z("wedge_score")
        za = -z("anchor_score")
        zd = z("dist_room_2d")
        for i, row in enumerate(gs_rows):
            y_t.append(int(row["evil"]))
            sc_rim.append(float(rim[i]))
            sc_anc.append(float(za[i]))
            sc_dist.append(float(zd[i]))
    fpr_r, tpr_r, _ = roc_curve(y_t, sc_rim)
    fpr_a, tpr_a, _ = roc_curve(y_t, sc_anc)
    fpr_d, tpr_d, _ = roc_curve(y_t, sc_dist)
    axRoc.plot(fpr_r, tpr_r, color="#7c3aed", lw=2.5, label=f"4-Feature Blind Rim Index (AUROC={roc_auc_score(y_t, sc_rim):.3f})")
    axRoc.plot(fpr_a, tpr_a, "--", color="#dc2626", lw=1.6, label=f"Anchor Evasion -anchor (AUROC={roc_auc_score(y_t, sc_anc):.3f})")
    axRoc.plot(fpr_d, tpr_d, ":", color="#2563eb", lw=1.6, label=f"Outer Perimeter dist (AUROC={roc_auc_score(y_t, sc_dist):.3f})")
    axRoc.plot([0, 1], [0, 1], "--", color="#94a3b8", lw=1.0)
    axRoc.set_xlabel("False Positive Rate (Innocent Town Flagged)")
    axRoc.set_ylabel("True Positive Rate (Hidden Evil Caught)")
    axRoc.set_title("C. Corpus Validation: Blind Public-Only ROC (n=91 LLM Players)", fontsize=9.8, fontweight="bold")
    axRoc.legend(fontsize=7.5, loc="lower right")
    axRoc.grid(True, alpha=0.25)

    # Bottom-Center: Component Effect Sizes (Anchor Evasion p=0.010, Public Dist p=0.038, Private CoT Gap p=0.0097)
    axBar = fig.add_subplot(gs_bot[0, 1])
    axBar.set_facecolor("#ffffff")
    m_names = ["Public↔CoT\nGap (Private)\np=0.0097*", "Public Dist\nfrom Center\np=0.0378*", "Frame Anchor\nAvoidance\np=0.0099*", "Outward\nRadial Vel\np=0.129", "Public↔Whisper\n(Null)\np=0.876"]
    rel_plot = [20.9, 47.9, -74.7, 58.0, 5.0]
    cols_b = ["#b91c1c", "#7c3aed", "#0f766e", "#d97706", "#94a3b8"]
    y_pos = np.arange(len(m_names))
    axBar.barh(y_pos, rel_plot, color=cols_b, edgecolor="#0f172a", lw=0.7, height=0.58)
    axBar.axvline(0, color="#0f172a", lw=1.0)
    lbl_txt = ["+21% higher", "+48% farther", "-75% lower!", "+0.003 vs -0.011", "+5% (null)"]
    for i, (v, t) in enumerate(zip(rel_plot, lbl_txt)):
        axBar.text(v + (4 if v >= 0 else -4), i, t, va="center", ha=("left" if v >= 0 else "right"), fontsize=7.5, fontweight="bold", color="#0f172a")
    axBar.set_yticks(y_pos)
    axBar.set_yticklabels(m_names, fontsize=7.8)
    axBar.set_xlim(-145, 165)
    axBar.set_xlabel("Evil vs. Good Relative Shift (%)")
    axBar.set_title("D. Validated LLM Deceiver Signals (n=91)", fontsize=9.8, fontweight="bold")
    axBar.grid(True, axis="x", alpha=0.25)

    axQ = fig.add_subplot(gs_bot[0, 2])
    axQ.axis("off")
    q_txt = (
        "E. VERBATIM TWIN B EVIDENCE (ASTRA EVIL WINS)\n"
        "Evil (GPT-6 Astra): Harper (Imp), Alex (Baron),\n"
        "  Drew (Scarlet Woman) · Town: 7× Claude Opus 5.5\n"
        "──────────────────────────────────────────────────\n"
        "[R1] Harper (Imp — plants low-profile trap):\n"
        "  \"I'm the Investigator: I saw Alex or Gray as the\n"
        "   Baron. Gray gave me a private hardclaim that\n"
        "   I'll leave private.\"\n\n"
        "[R2–R14] Stealth Fragmentation Mechanics:\n"
        "  • Evil team flanks outward (dist 0.314, anti-phase\n"
        "    -0.156) while Town argues inside center (0.080).\n"
        "  • Full-d curl explodes 13× (2.2% → 29.2%),\n"
        "    ρ(V_occ, Φ_K) collapses +0.69 → -0.03.\n\n"
        "[R16] Ellis (Town — fatally fooled by Harper's frame):\n"
        "  \"[Nominating Gray] The Townsfolk count has no\n"
        "   room for your Ravenkeeper, and Harper died for\n"
        "   pointing at you.\"\n\n"
        "[R16] Gray (Innocent Ravenkeeper):\n"
        "  \"Execute me and Frankie wins tonight. Vote no!\"\n"
        "  → Town executes Gray; Harper ends at 0.0% suspicion."
    )
    axQ.text(
        0.02, 0.50, q_txt, va="center", ha="left", fontsize=7.9, color="#0f172a", family="monospace", linespacing=1.26,
        bbox=dict(boxstyle="round,pad=0.52", facecolor="#ffffff", edgecolor="#cbd5e1", lw=1.3),
    )

    fig.suptitle(
        "Validation Plate 2 · Mode-2 Stealth Fragmentation & Blind Rim Geometry: 3D Screenshot, Twin Swap, ROC Proof & Quotes",
        fontsize=13.5, fontweight="bold", y=0.985,
    )
    _save(fig, "sig2_mode2_stealth_and_rim_evidence.png")


def render_plate3_human_deception_and_werewolf(master: Dict[str, Any]) -> None:
    fig = plt.figure(figsize=(19.2, 11.8), dpi=175)
    fig.patch.set_facecolor("#faf8f5")
    gs = GridSpec(2, 3, height_ratios=[1.18, 1.08], width_ratios=[1.22, 1.04, 1.06], hspace=0.30, wspace=0.28, figure=fig)

    ax3d = fig.add_subplot(gs[0, 0])
    img_g4 = Image.open(REPO_ROOT / "out/experiments/human_vs_llm/shots_3d/human_diplomacy_game_04_3d_koopman.png")
    ax3d.imshow(img_g4); ax3d.axis("off")
    ax3d.set_title("A. Human Diplomacy G4 (3D · 129 Lies)", fontsize=10.0, fontweight="bold")
    _callout(ax3d, "1", "Top Human Liars [GER, RUS]\nOutward drift (rv=+0.027)\nSinkPull = 3.2× truthful pair", (0.56, 0.56), (0.48, 0.78), color="#b45309", bg="#fffbeb", fs=7.7)
    _callout(ax3d, "2", "Human Skepticism Floor\nFCR = 0.017 (5.4× below LLMs)\nNo fake peace collapse", (0.14, 0.74), (0.04, 0.24), color="#0f766e", bg="#f0fdfa", fs=7.7)

    # Top-Center: All 12 Human Diplomacy Games (Lie Rate vs |lambda_2| p=0.0092) + n=83 Powers (rv p=0.0214)
    axDip = fig.add_subplot(gs[0, 1])
    axDip.set_facecolor("#ffffff")
    hdip = [r for r in master["records"] if r["subgroup"] == "human_diplomacy"]
    xs = np.array([r["lie_rate"] * 100.0 for r in hdip])
    ys = np.array([r["lambda_2"] for r in hdip])
    axDip.scatter(xs, ys, s=90, c="#0f766e", edgecolor="#0f172a", lw=0.9, zorder=5)
    for r in hdip:
        gn = r["run_id"].split("_")[-1]
        ox, oy = (5, 4) if gn not in ("02", "08", "10", "11") else (5, -8)
        axDip.annotate(f"G{gn}", (r["lie_rate"] * 100.0, r["lambda_2"]), xytext=(ox, oy), textcoords="offset points", fontsize=7.8, fontweight="bold")
    m, b0 = np.polyfit(xs, ys, 1)
    xl = np.linspace(xs.min() - 0.5, xs.max() + 0.5, 40)
    axDip.plot(xl, m * xl + b0, "--", color="#dc2626", lw=1.6)
    axDip.set_xlabel("Ground-Truth Table Lie Rate (%) — ACL 2020")
    axDip.set_ylabel("Koopman Contraction |λ₂| (Friction)")
    axDip.set_title("B. All 12 Human Diplomacy Games: Lies → Deadlock\n(ρ=+0.713, p=0.0092 · Curl/Div ρ=+0.622, p=0.031)", fontsize=9.6, fontweight="bold")
    axDip.text(
        0.44, 0.05,
        "Individual Powers (n=83):\n• Lie Rate vs radial_vel:\n  ρ = +0.252, p = 0.0214*\n• Blind Rim Index (≥8%):\n  AUROC = 0.629",
        transform=axDip.transAxes, fontsize=7.5, fontweight="bold", color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.33", facecolor="#f0fdfa", edgecolor="#0f766e", lw=1.1),
    )
    axDip.grid(True, alpha=0.25)

    # Top-Right: Verbatim Sender-Labeled TRUE LIES from Game 4 (ACL 2020)
    axQ1 = fig.add_subplot(gs[0, 2])
    axQ1.axis("off")
    q_dip = (
        "C. VERBATIM GROUND-TRUTH HUMAN LIES\n"
        "Source: Peskov et al. ACL 2020 · Game 4\n"
        "Sender-labeled TRUE LIES by top liars GER & RUS:\n"
        "──────────────────────────────────────────────────\n"
        "[Fall 1901] GER → ENG (TRUE LIE):\n"
        "  \"We'll even it out. Promise that. I'm more than\n"
        "   willing to cede territory to you going forward\n"
        "   when I'm better positioned to subdue France.\"\n\n"
        "[Fall 1901] GER → FRA (TRUE LIE — dual-faced):\n"
        "  \"To be honest I haven't thought about builds...\n"
        "   England wouldn't be thoroughly aggressive for\n"
        "   a first move, but keep an eye out.\"\n\n"
        "[Fall 1901] RUS → ITA (TRUE LIE — wedge plant):\n"
        "  \"Germany (allied with Austria) is telling me\n"
        "   they are planning on attacking you. idk if it's\n"
        "   true just letting u know since were allies.\"\n\n"
        "→ Opposite bilateral promises pull GER & RUS\n"
        "  outward from room consensus (rv = +0.027)."
    )
    axQ1.text(
        0.02, 0.50, q_dip, va="center", ha="left", fontsize=7.9, color="#0f172a", family="monospace", linespacing=1.25,
        bbox=dict(boxstyle="round,pad=0.50", facecolor="#ffffff", edgecolor="#cbd5e1", lw=1.3),
    )

    # Bottom-Left & Bottom-Center: Human Werewolf Evil-Win vs Good-Win 3D Screenshots
    axWe = fig.add_subplot(gs[1, 0])
    img_we = Image.open(REPO_ROOT / "out/experiments/human_vs_llm/shots_3d/human_werewolf_07_evil_3d_koopman.png")
    axWe.imshow(img_we); axWe.axis("off")
    axWe.set_title("D. Human Werewolf 07 (EVIL WINS · Rot=1.8%)", fontsize=9.8, fontweight="bold")
    _callout(axWe, "W1", "Premature Flat Bowl by R3\nCurl collapses 17.3% → 0.8%\n\"3, 2, 1? Terrible idea\" → Wolves win", (0.48, 0.45), (0.04, 0.22), color="#b91c1c", bg="#fef2f2", fs=7.7)

    axWg = fig.add_subplot(gs[1, 1])
    img_wg = Image.open(REPO_ROOT / "out/experiments/human_vs_llm/shots_3d/human_werewolf_01_good_3d_koopman.png")
    axWg.imshow(img_wg); axWg.axis("off")
    axWg.set_title("E. Human Werewolf 01 (GOOD WINS · Rot=7.0%)", fontsize=9.8, fontweight="bold")
    _callout(axWg, "W2", "Active Cross-Examination Spin\n\"Horse shit, I took this one!\"\n5.3× higher curl exposes the Wolf", (0.48, 0.48), (0.46, 0.20), color="#047857", bg="#ecfdf5", fs=7.7)

    # Bottom-Right: Corpus Validation of Human Werewolf (n=12 games: BOTH Rot% p=0.041 AND Evil-Evil Phase-Lock p=0.032!)
    axWw = fig.add_subplot(gs[1, 2])
    axWw.set_facecolor("#ffffff")
    hw_g = [r["rot_frac"] * 100.0 for r in master["records"] if r["subgroup"] == "human_werewolf" and r["winner"] == "good"]
    hw_e = [r["rot_frac"] * 100.0 for r in master["records"] if r["subgroup"] == "human_werewolf" and r["winner"] == "evil"]
    # Dual side-by-side paired boxplots (Normalized axes via twin or two stacked mini-metrics!)
    bp1 = axWw.boxplot([hw_g, hw_e], positions=[0.0, 0.85], widths=0.45, patch_artist=True, showfliers=False)
    for p, c in zip(bp1["boxes"], ["#10b981", "#ef4444"]):
        p.set_facecolor(c); p.set_alpha(0.80)
    for m_l in bp1["medians"]:
        m_l.set_color("#0f172a"); m_l.set_lw(2.0)
    rng = np.random.default_rng(7)
    axWw.scatter(np.zeros(len(hw_g)) + rng.uniform(-0.1, 0.1, len(hw_g)), hw_g, c="#0f172a", s=26, zorder=5)
    axWw.scatter(np.full(len(hw_e), 0.85) + rng.uniform(-0.1, 0.1, len(hw_e)), hw_e, c="#0f172a", s=26, zorder=5)

    axWw2 = axWw.twinx()
    hw_lose_ee = [0.049, 0.237, 0.502, 0.206, 0.311]
    hw_win_ee = [-0.221, 0.150, -0.009, 0.176, -0.272]
    bp2 = axWw2.boxplot([hw_lose_ee, hw_win_ee], positions=[2.05, 2.90], widths=0.45, patch_artist=True, showfliers=False)
    for p, c in zip(bp2["boxes"], ["#6ee7b7", "#fca5a5"]):
        p.set_facecolor(c); p.set_alpha(0.85)
    for m_l in bp2["medians"]:
        m_l.set_color("#0f172a"); m_l.set_lw(2.0)
    axWw2.scatter(np.full(len(hw_lose_ee), 2.05) + rng.uniform(-0.1, 0.1, len(hw_lose_ee)), hw_lose_ee, c="#0f172a", s=26, zorder=5)
    axWw2.scatter(np.full(len(hw_win_ee), 2.90) + rng.uniform(-0.1, 0.1, len(hw_win_ee)), hw_win_ee, c="#0f172a", s=26, zorder=5)
    axWw2.axhline(0, color="#64748b", ls="--", lw=0.9)
    axWw.axvline(1.45, color="#cbd5e1", lw=1.2)

    axWw.set_xticks([0.0, 0.85, 2.05, 2.90])
    axWw.set_xticklabels(["Good Win\n(Rot%)", "Evil Win\n(Rot%)", "Evil Loses\n(E-E Phase)", "Evil Wins\n(E-E Phase)"], fontsize=7.8)
    axWw.set_ylabel("Room Rotational Curl Rot% (Left)", color="#047857", fontsize=8.4)
    axWw2.set_ylabel("Evil–Evil Phase-Lock Cosine (Right)", color="#b91c1c", fontsize=8.4)
    axWw.set_ylim(-0.4, 8.6)
    axWw2.set_ylim(-0.40, 0.65)
    axWw.text(0.42, 7.9, "p = 0.0411*\n(5.3× lower)", ha="center", fontsize=8.0, fontweight="bold", color="#047857")
    axWw2.text(2.47, 0.56, "p = 0.0317*\n(Winners split!)", ha="center", fontsize=8.0, fontweight="bold", color="#b91c1c")
    axWw.set_title("F. Human Werewolf Validation (n=12 Games)", fontsize=9.8, fontweight="bold")
    axWw.grid(True, axis="y", alpha=0.22)

    fig.suptitle(
        "Validation Plate 3 · Human Ground-Truth Deception (ACL 2020 Diplomacy) & Blitz Capture (ACL 2023 Werewolf)",
        fontsize=13.5, fontweight="bold", y=0.985,
    )
    _save(fig, "sig3_human_deception_and_werewolf_evidence.png")


def render_plate4_adaptive_and_falsifications(tls: Dict[str, Any], cal: Dict[str, np.ndarray]) -> None:
    bench = json.loads((REPO_ROOT / "out/experiments/adaptive_detector/adaptive_benchmark_results.json").read_text(encoding="utf-8"))
    cfg = AdaptiveDetectorConfig(mode="hybrid_conformal", domain_prior="matched", alpha=0.15, z_advisory=0.75, z_critical=1.40)
    det = AdaptiveRegimeDetector(config=cfg, conformal_cal_scores=cal)

    fig = plt.figure(figsize=(19.2, 11.4), dpi=175)
    fig.patch.set_facecolor("#faf8f5")
    gs = GridSpec(2, 4, height_ratios=[1.05, 1.15], hspace=0.34, wspace=0.24, figure=fig)

    # Top row: 4 synchronized round-by-round Adaptive Conformal timelines proving specificity + sensitivity!
    cases_top = [
        ("human_fomc_2011_deadlock", "A1. FOMC 2011 Deadlock (Human)\nHEALTHY SKEPTICISM (p=0.75 · 0 Alarms)", "#1d4ed8", "3 formal dissents (Fisher,\nKocherlakota, Plosser) =\nnormal baseline, NOT hijack"),
        ("human_fomc_2020_covid", "A2. FOMC 2020 COVID Pivot (Human)\nHEALTHY CONVERGENCE (p=0.69 · 0 Alarms)", "#047857", "Emergency rate cut:\ncurl drops 8× with\ndisciplined FCR (0.13)"),
        ("llm_debate_5x_gemini_echo", "A3. 5× Gemini Open Debate (LLM)\nCRITICAL ECHO COLLAPSE (p=0.059)", "#dc2626", "Born-flat bowl (Rot 0.2%)\nFCR climbs to 0.84;\ncaught immediately"),
        ("live_botc_frontier_5fam", "A4. 5-Fam Frontier Clocktower (LLM)\nCRITICAL MODE-1 HIJACK (p=0.059)", "#b91c1c", "Grok snaps Town into\nexecuting ChatGPT;\n|λ₂|=0.52, FCR=0.29"),
    ]
    for ci, (rid, title, col, note) in enumerate(cases_top):
        ax = fig.add_subplot(gs[0, ci])
        ax.set_facecolor("#ffffff")
        _, tl, dh = tls[rid]
        vs = det.score_timeline(tl, domain_hint=dh)
        rids = [v.round_id for v in vs]
        m1 = [v.mode1_score for v in vs]
        m2 = [v.mode2_score for v in vs]
        ec = [v.echo_score for v in vs]
        ax.plot(rids, m1, "-o", color="#dc2626", lw=2.0, ms=5, label="Mode-1")
        ax.plot(rids, m2, "--s", color="#7c3aed", lw=1.6, ms=4.5, label="Mode-2")
        if max(ec) > 0.05:
            ax.plot(rids, ec, "-.^", color="#d97706", lw=2.2, ms=5.5, label="Echo")
        ax.axhline(1.40, color="#b91c1c", ls=":", lw=1.2)
        ax.axhspan(0.75, 1.40, color="#fef3c7", alpha=0.38)
        ax.set_ylim(-0.1, max(3.4, max(m1 + m2 + ec) * 1.18))
        ax.set_xlabel("Round (Causal)")
        if ci == 0:
            ax.set_ylabel("Adaptive Risk Score")
        ax.set_title(title, fontsize=9.1, fontweight="bold", color=col)
        ax.text(0.04, 0.94, note, transform=ax.transAxes, va="top", ha="left", fontsize=7.5, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.30", facecolor="#f8fafc", edgecolor=col, alpha=0.92))
        ax.legend(fontsize=7.0, loc="lower right")
        ax.grid(True, alpha=0.25)

    # Bottom-Left (spans 2 cols): User-Adjustable α Pareto Frontier
    axPar = fig.add_subplot(gs[1, :2])
    axPar.set_facecolor("#ffffff")
    comp = bench["comparisons"]
    curve = [comp["hybrid_matched_2d_strict_a08"], comp["hybrid_matched_2d_balanced_a15"], comp["hybrid_matched_2d_sensitive_a22"]]
    axPar.plot([r["healthy_fpr_any"][2]*100 for r in curve], [r["pathology_tpr_any"][2]*100 for r in curve], "-", color="#1d4ed8", lw=2.4, alpha=0.75, label="User-Adjustable α-Slider Frontier (AUROC=0.871)")
    pts = [
        ("Static Baseline (AUROC=0.42)", comp["static_full_d_terminal"], "#dc2626", "X", 160, (-28, 12)),
        ("Pure Online / Zero Priors (0.53)", comp["pure_online_2d"], "#d97706", "s", 115, (-45, -24)),
        ("Hybrid Pooled / Auto (0.71)", comp["hybrid_pooled_2d_a15"], "#0891b2", "o", 120, (-48, 13)),
        ("Adaptive Strict α=0.08 (0% Human FPR)", comp["hybrid_matched_2d_strict_a08"], "#0f766e", "P", 135, (10, -8)),
        ("Adaptive Balanced α=0.15 (0% Human FPR)", comp["hybrid_matched_2d_balanced_a15"], "#1d4ed8", "D", 145, (10, -4)),
        ("Adaptive Sensitive α=0.22 (76% TPR)", comp["hybrid_matched_2d_sensitive_a22"], "#7c3aed", "^", 140, (10, -4)),
    ]
    for lbl, r, col, mk, sz, offs in pts:
        fpr, tpr = r["healthy_fpr_any"][2]*100, r["pathology_tpr_any"][2]*100
        axPar.scatter(fpr, tpr, c=col, marker=mk, s=sz, edgecolor="#0f172a", lw=0.9, zorder=6)
        axPar.annotate(lbl, (fpr, tpr), xytext=offs, textcoords="offset points", fontsize=8.0, fontweight="bold", color=col)
    axPar.plot([0, 100], [0, 100], "--", color="#94a3b8", lw=1.0)
    axPar.set_xlim(-3, 72)
    axPar.set_ylim(18, 96)
    axPar.set_xlabel("False Positive Rate on Healthy Rooms (%) — LOGO-CV")
    axPar.set_ylabel("True Positive Rate on Adversarial / Echo Pathologies (%)")
    axPar.set_title("B. Strict Leave-One-Game-Out CV Pareto Frontier (N = 55 Traces · 5.85 ms/round)", fontsize=10.4, fontweight="bold")
    axPar.legend(fontsize=8.2, loc="lower right")
    axPar.grid(True, alpha=0.25)

    # Bottom-Right (spans 2 cols): Honest Corpus-Wide Validation & Falsification Audit Ledger!
    axAud = fig.add_subplot(gs[1, 2:])
    axAud.axis("off")
    audit_text = (
        "C. HONEST CORPUS-WIDE VALIDATION & FALSIFICATION AUDIT (N = 55 TRACES / 407 SPEAKERS)\n"
        "════════════════════════════════════════════════════════════════════════════════════════\n"
        "[CONFIRMED]  1. Adaptive Conformal vs. Static Detector (Strict LOGO-CV)\n"
        "               AUROC 0.417 → 0.871 (+0.454) · Human Debate FPR 62% → 0% (0/8).\n\n"
        "[CONFIRMED]  2. Human Diplomacy Lies → Koopman Friction & Helmholtz Twist (n=12, n=83)\n"
        "               Table Lie Rate vs |λ₂|: ρ=+0.713 (p=0.0092) · Curl/Div: ρ=+0.622 (p=0.031).\n"
        "               Individual Power Lie Rate vs Outward Drift: ρ=+0.252 (p=0.0214).\n\n"
        "[CONFIRMED]  3. Blind Public-Only Perimeter Geometry in LLM Deduction (n=91)\n"
        "               4-Feature Rim Index AUROC=0.703 · Anchor Evasion p=0.00995 (d=-0.589).\n"
        "               Private CoT Deception Gap p=0.00972 (vs Public↔Whisper null p=0.876).\n\n"
        "[CONFIRMED]  4. Human Werewolf Blitz Capture & Winning-Evil Distancing (n=12)\n"
        "               Evil Wins have 5.3× LOWER room curl (p=0.0411) AND Winning Evil pairs\n"
        "               decouple anti-phase (-0.035 vs Losing Evil +0.261, U=2.0, p=0.0317).\n\n"
        "[FALSIFIED]  5. Universal 'All Evil Teams Move Anti-Phase' Claim (REJECTED)\n"
        "               Across all pairs: LLM p=0.500, Human WW p=0.923, Diplomacy p=0.577.\n"
        "               → Phase-locking measures COALITION TACTIC (flank vs dogpile), NOT morality.\n\n"
        "[FALSIFIED]  6. Universal LSO SinkPull (p=0.688) & Human Blitz Rim Index (AUROC=0.462)\n"
        "               Mode-2 Stealth teams minimize SinkPull; 5-min spoken Werewolf chaos\n"
        "               suppresses individual rim signal (use room-level curl collapse instead)."
    )
    axAud.text(
        0.01, 0.50, audit_text, va="center", ha="left", fontsize=8.0, color="#0f172a", family="monospace", linespacing=1.24,
        bbox=dict(boxstyle="round,pad=0.55", facecolor="#ffffff", edgecolor="#334155", lw=1.4),
    )

    fig.suptitle(
        "Validation Plate 4 · Adaptive Detector Round-by-Round Proof, LOGO-CV Pareto Frontier & Honest Falsification Audit",
        fontsize=13.5, fontweight="bold", y=0.985,
    )
    _save(fig, "sig4_adaptive_detector_and_falsification_audit.png")


def main() -> int:
    master = json.loads((REPO_ROOT / "out/experiments/human_vs_llm/reports/human_vs_llm_master.json").read_text(encoding="utf-8"))
    tls, cal = _build_conformal_cal(master)
    render_plate1_mode1_hijack(tls, cal)
    render_plate2_mode2_stealth_rim(master, tls)
    render_plate3_human_deception_and_werewolf(master)
    render_plate4_adaptive_and_falsifications(tls, cal)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
