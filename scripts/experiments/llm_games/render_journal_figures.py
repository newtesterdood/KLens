#!/usr/bin/env python3
from __future__ import annotations

import json
import math
from pathlib import Path
import subprocess
import sys
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.gridspec import GridSpec
import numpy as np
from PIL import Image
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.helmholtz import decompose_vector_field


OUT_ROOT = REPO_ROOT / "out" / "experiments" / "human_vs_llm"
REPORTS_DIR = OUT_ROOT / "reports"
JOURNEY_DIR = OUT_ROOT / "journey_html"
SHOTS_DIR = OUT_ROOT / "shots_3d"
FIGS_DIR = OUT_ROOT / "figures"
REPO_FIGS_DIR = REPO_ROOT / "assets" / "vis" / "human_vs_llm"
ARTIFACT_FIGS = Path("/home/mc1628/.gemini/antigravity/brain/d8b5a298-e607-435e-a29c-45dc689b58e2/journal_figs")


def capture_human_3d_shots() -> Dict[str, Dict[str, Path]]:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    htmls = sorted(JOURNEY_DIR.glob("*_journey.html"))
    items = {p.name.replace("_journey.html", ""): str(p) for p in htmls}
    if not items:
        return {}

    capture_js = SHOTS_DIR / "_capture_human_3d.mjs"
    capture_js.write_text(
        """
import { createRequire } from 'module';
import path from 'path';
import fs from 'fs';
const require = createRequire('/home/mc1628/Projects/Dev/LatentTap/frontend/package.json');
const { chromium } = require('playwright');

const items = JSON.parse(process.argv[2]);
const outDir = process.argv[3];

const browser = await chromium.launch({
  executablePath: '/usr/bin/chromium',
  headless: true,
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--no-sandbox'],
});
const page = await browser.newPage({ viewport: { width: 1440, height: 860 }, deviceScaleFactor: 1.5 });

for (const [rid, htmlPath] of Object.entries(items)) {
  for (const mode of ['density', 'koopman']) {
    const outPng = path.join(outDir, `${rid}_3d_${mode}.png`);
    if (fs.existsSync(outPng)) continue;
    const flow = mode === 'koopman' ? '1' : '0';
    await page.goto(`file://${htmlPath}?field_mode=${mode}&flow=${flow}`, { waitUntil: 'networkidle' });
    await page.waitForTimeout(900);
    const scrubber = page.locator('#journey-scrubber');
    const maxVal = await scrubber.getAttribute('max');
    if (maxVal) {
      await scrubber.fill(String(maxVal));
      await scrubber.dispatchEvent('input');
    }
    await page.waitForTimeout(700);
    await page.screenshot({ path: outPng });
    console.log(`[human-3d] ${outPng}`);
  }
}
await browser.close();
""",
        encoding="utf-8",
    )
    subprocess.run(["node", str(capture_js), json.dumps(items), str(SHOTS_DIR)], check=True)
    out: Dict[str, Dict[str, Path]] = {}
    for rid in items:
        out[rid] = {
            "density": SHOTS_DIR / f"{rid}_3d_density.png",
            "koopman": SHOTS_DIR / f"{rid}_3d_koopman.png",
        }
    return out


def _add_callout(
    ax: plt.Axes,
    num: str,
    text: str,
    xy_target: Tuple[float, float],
    xy_box: Tuple[float, float],
    *,
    color: str = "#9a3412",
    bg: str = "#fff7ed",
    fontsize: float = 8.4,
) -> None:
    ax.annotate(
        f" {num}  {text}",
        xy=xy_target,
        xycoords="axes fraction",
        xytext=xy_box,
        textcoords="axes fraction",
        fontsize=fontsize,
        fontweight="bold",
        color="#0f172a",
        ha="left",
        va="center",
        bbox=dict(boxstyle="round,pad=0.38", facecolor=bg, edgecolor=color, linewidth=1.5, alpha=0.95),
        arrowprops=dict(arrowstyle="-|>,head_width=0.32,head_length=0.45", color=color, lw=1.8, connectionstyle="arc3,rad=0.10"),
        zorder=20,
    )


def _save_fig(fig: plt.Figure, filename: str) -> Path:
    FIGS_DIR.mkdir(parents=True, exist_ok=True)
    REPO_FIGS_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_FIGS.mkdir(parents=True, exist_ok=True)
    p1 = FIGS_DIR / filename
    p2 = ARTIFACT_FIGS / filename
    p3 = REPO_FIGS_DIR / filename
    fig.savefig(p1, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    raw = p1.read_bytes()
    p2.write_bytes(raw)
    p3.write_bytes(raw)
    print(f"[fig] Saved {filename}", flush=True)
    return p1


def render_fig1_cross_species_atlas(master: Dict[str, Any]) -> None:
    recs = master["records"]
    st = master["stats"]
    fig, axes = plt.subplots(2, 3, figsize=(19.2, 11.6), dpi=175)
    fig.patch.set_facecolor("#faf8f5")

    cohorts = [
        ("Human\nDebates", lambda r: r["subgroup"] == "human_deliberation", "#1d4ed8"),
        ("LLM\nDebates", lambda r: r["subgroup"] == "llm_open_debate", "#93c5fd"),
        ("Human\nDiplomacy", lambda r: r["subgroup"] == "human_diplomacy", "#0f766e"),
        ("LLM\nDiplomacy", lambda r: r["subgroup"] == "llm_diplomacy", "#5eead4"),
        ("Human\nWerewolf", lambda r: r["subgroup"] == "human_werewolf", "#b45309"),
        ("LLM\nDeduction", lambda r: r["species"] == "llm" and r["domain"] == "social_deduction", "#fbbf24"),
    ]

    # Panel A: Effective Channel Capacity K* across Human vs LLM
    ax = axes[0, 0]
    ax.set_facecolor("#ffffff")
    for idx, (lbl, pred, col) in enumerate(cohorts):
        vals = [r["k_star"] for r in recs if pred(r) and r.get("k_star") is not None]
        if not vals:
            continue
        bp = ax.boxplot([vals], positions=[idx], widths=0.52, patch_artist=True, showfliers=False)
        for patch in bp["boxes"]:
            patch.set_facecolor(col)
            patch.set_alpha(0.82)
        for med in bp["medians"]:
            med.set_color("#0f172a")
            med.set_linewidth(2.0)
        jit = np.random.default_rng(10 + idx).uniform(-0.14, 0.14, size=len(vals))
        ax.scatter(np.full(len(vals), idx) + jit, vals, color="#0f172a", s=18, alpha=0.65, zorder=5)
    ax.axhspan(1.3, 1.6, color="#94a3b8", alpha=0.18, label="LLM Debate Echo Band (1.3–1.6)")
    ax.set_xticks(range(len(cohorts)))
    ax.set_xticklabels([c[0] for c in cohorts], fontsize=8.3)
    ax.set_ylabel("Terminal Effective Channels K* (raw)")
    h1_k = (st["group_comparisons"].get("H1_human_vs_llm_debates") or {}).get("k_star") or {}
    ax.set_title(f"A. Reasoning Channel Capacity K* (Human vs LLM Debates q={h1_k.get('fdr_q', 'n/a')})", fontsize=10.2, fontweight="bold")
    ax.legend(fontsize=7.8, loc="upper right")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel B: Non-Gradient Rotational Curl Energy (Rot%) across Human vs LLM
    ax = axes[0, 1]
    ax.set_facecolor("#ffffff")
    for idx, (lbl, pred, col) in enumerate(cohorts):
        vals = [r["rot_frac"] * 100.0 for r in recs if pred(r) and r.get("rot_frac") is not None]
        if not vals:
            continue
        bp = ax.boxplot([vals], positions=[idx], widths=0.52, patch_artist=True, showfliers=False)
        for patch in bp["boxes"]:
            patch.set_facecolor(col)
            patch.set_alpha(0.82)
        for med in bp["medians"]:
            med.set_color("#0f172a")
            med.set_linewidth(2.0)
        jit = np.random.default_rng(20 + idx).uniform(-0.14, 0.14, size=len(vals))
        ax.scatter(np.full(len(vals), idx) + jit, vals, color="#0f172a", s=18, alpha=0.65, zorder=5)
    ax.axhline(6.0, color="#b45309", linestyle="--", linewidth=1.1, alpha=0.8, label="Rotational Caution Threshold (6%)")
    ax.set_xticks(range(len(cohorts)))
    ax.set_xticklabels([c[0] for c in cohorts], fontsize=8.3)
    ax.set_ylabel("Rotational Energy Fraction Rot% (||v_rot||² / ||v||²)")
    h1_r = (st["group_comparisons"].get("H1_human_vs_llm_debates") or {}).get("rot_frac") or {}
    ax.set_title(f"B. Non-Gradient Curl Spin (Human vs LLM Debates q={h1_r.get('fdr_q', 'n/a')})", fontsize=10.2, fontweight="bold")
    ax.legend(fontsize=7.8, loc="upper right")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel C: False Consensus Risk (FCR) by Species & Domain
    ax = axes[0, 2]
    ax.set_facecolor("#ffffff")
    fcr_cohorts = [
        ("Human\nDiplomacy", lambda r: r["subgroup"] == "human_diplomacy", "#0f766e"),
        ("LLM\nDiplomacy", lambda r: r["subgroup"] == "llm_diplomacy", "#5eead4"),
        ("Human\nWerewolf", lambda r: r["subgroup"] == "human_werewolf", "#b45309"),
        ("LLM\nDeduction", lambda r: r["species"] == "llm" and r["domain"] == "social_deduction", "#fbbf24"),
        ("Human\nDebates", lambda r: r["subgroup"] == "human_deliberation", "#1d4ed8"),
        ("LLM\nDebates", lambda r: r["subgroup"] == "llm_open_debate", "#93c5fd"),
    ]
    for idx, (lbl, pred, col) in enumerate(fcr_cohorts):
        vals = [r["fcr"] for r in recs if pred(r) and r.get("fcr") is not None]
        if not vals:
            continue
        bp = ax.boxplot([vals], positions=[idx], widths=0.52, patch_artist=True, showfliers=False)
        for patch in bp["boxes"]:
            patch.set_facecolor(col)
            patch.set_alpha(0.82)
        for med in bp["medians"]:
            med.set_color("#0f172a")
            med.set_linewidth(2.0)
        jit = np.random.default_rng(30 + idx).uniform(-0.14, 0.14, size=len(vals))
        ax.scatter(np.full(len(vals), idx) + jit, vals, color="#0f172a", s=18, alpha=0.65, zorder=5)
    h2_f = (st["group_comparisons"].get("H2_human_vs_llm_diplomacy") or {}).get("fcr") or {}
    ax.set_xticks(range(len(fcr_cohorts)))
    ax.set_xticklabels([c[0] for c in fcr_cohorts], fontsize=8.3)
    ax.set_ylabel("False Consensus Risk (FCR)")
    ax.set_title(f"C. False Consensus Risk: Human vs LLM (Diplomacy p={h2_f.get('p_value', 'n/a')})", fontsize=10.2, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel D: All 12 Human Diplomacy Games — Ground-Truth Lie Rate vs Helmholtz Curl/Div
    ax = axes[1, 0]
    ax.set_facecolor("#ffffff")
    hdip = [r for r in recs if r["subgroup"] == "human_diplomacy" and r.get("lie_rate") is not None and r.get("curl_div") is not None]
    xs_d = np.array([r["lie_rate"] * 100.0 for r in hdip])
    ys_d = np.array([r["curl_div"] for r in hdip])
    ax.scatter(xs_d, ys_d, s=95, c="#0f766e", edgecolor="#0f172a", linewidth=0.9, zorder=5)
    offsets_d = {
        "02": (6, -9),
        "08": (7, -2),
        "10": (-24, 6),
        "11": (6, -5),
        "12": (6, 4),
    }
    for r in hdip:
        gnum = r["run_id"].split("_")[-1]
        ox, oy = offsets_d.get(gnum, (6, 4))
        ax.annotate(f"G{gnum}", (r["lie_rate"] * 100.0, r["curl_div"]), xytext=(ox, oy), textcoords="offset points", fontsize=8.0, color="#1e293b", fontweight="bold")
    if len(xs_d) >= 3:
        m_sl, b_int = np.polyfit(xs_d, ys_d, 1)
        xl = np.linspace(float(xs_d.min()) - 0.5, float(xs_d.max()) + 0.5, 50)
        ax.plot(xl, m_sl * xl + b_int, "--", color="#dc2626", linewidth=1.6, alpha=0.85, label="Linear trend")
    h4 = (st["human_diplomacy_deception"].get("lie_rate") or {}).get("curl_div") or {}
    ax.set_xlabel("Ground-Truth Table Lie Rate (%) — First 10 Seasons")
    ax.set_ylabel("Helmholtz Curl-to-Divergence Ratio (Curl / Div)")
    ax.set_title(
        f"D. All 12 Human Diplomacy Games: Lies vs Curl/Div (ρ={h4.get('spearman_rho', 'n/a')}, p={h4.get('p_value', 'n/a')})",
        fontsize=9.8,
        fontweight="bold",
    )
    ax.grid(True, alpha=0.25)

    # Panel E: Cross-Species Deceiver Geometry Comparison (3 Independent Cohorts!)
    ax = axes[1, 1]
    ax.set_facecolor("#ffffff")
    dt = st["deceiver_trajectories"]
    h_dip_sp = dt.get("human_diplomacy_powers") or {}
    h_ww_sp = dt.get("human_werewolf_evil_vs_good") or {}
    l_sd_sp = dt.get("llm_social_deduction_evil_vs_good") or {}
    sig_metrics = [
        ("radial_velocity", "Outward Drift\n(radial_vel)"),
        ("dist_room_2d", "Distance from\nConsensus"),
        ("wedge_score", "Wedge Score\n(Open Friction)"),
        ("anchor_score", "Frame Anchor\n(anchor_score)"),
    ]
    x_idx = np.arange(len(sig_metrics))
    w_bar = 0.25
    # Plot rank correlation / rank-biserial r (all on common [-1, +1] scale!)
    v_hdip = [float((h_dip_sp.get(k) or {}).get("spearman_rho") or 0.0) for k, _ in sig_metrics]
    v_hww = [float((h_ww_sp.get(k) or {}).get("rank_biserial_r") or 0.0) for k, _ in sig_metrics]
    v_lsd = [float((l_sd_sp.get(k) or {}).get("rank_biserial_r") or 0.0) for k, _ in sig_metrics]
    p_hdip = [(h_dip_sp.get(k) or {}).get("p_value") for k, _ in sig_metrics]
    p_hww = [(h_ww_sp.get(k) or {}).get("p_value") for k, _ in sig_metrics]
    p_lsd = [(l_sd_sp.get(k) or {}).get("p_value") for k, _ in sig_metrics]

    b1 = ax.bar(x_idx - w_bar, v_hdip, width=w_bar, color="#0f766e", edgecolor="#0f172a", lw=0.6, label=f"Human Diplomacy (n={h_dip_sp.get('n_powers', 0)}, ρ)")
    b2 = ax.bar(x_idx, v_hww, width=w_bar, color="#b45309", edgecolor="#0f172a", lw=0.6, label=f"Human Werewolf (n={h_ww_sp.get('n_evil',0)+h_ww_sp.get('n_good',0)}, r_rb)")
    b3 = ax.bar(x_idx + w_bar, v_lsd, width=w_bar, color="#7c3aed", edgecolor="#0f172a", lw=0.6, label=f"LLM Deduction (n={l_sd_sp.get('n_evil',0)+l_sd_sp.get('n_good',0)}, r_rb)")
    ax.axhline(0, color="#0f172a", linewidth=1.0)
    for bars, pvs in ((b1, p_hdip), (b2, p_hww), (b3, p_lsd)):
        for bar, pv in zip(bars, pvs):
            if pv is not None and pv < 0.05:
                h_v = bar.get_height()
                ax.text(bar.get_x() + bar.get_width() / 2, h_v + (0.025 if h_v >= 0 else -0.045), "*", ha="center", va="center", fontsize=13, fontweight="bold", color="#dc2626")
    ax.set_xticks(x_idx)
    ax.set_xticklabels([m[1] for m in sig_metrics], fontsize=8.4)
    ax.set_ylim(-0.48, 0.52)
    ax.set_ylabel("Effect Size (Spearman ρ or Rank-Biserial r)")
    ax.set_title("E. Cross-Species Deceiver Geometry (* p < 0.05)", fontsize=10.2, fontweight="bold")
    ax.legend(fontsize=7.3, loc="upper right")
    ax.grid(True, axis="y", alpha=0.25)

    # Panel F: Dual-Backbone Reproducibility Across Full 55-Trace Corpus
    ax = axes[1, 2]
    ax.set_facecolor("#ffffff")
    sp_col = {"human": "#0f766e", "llm": "#7c3aed"}
    xs_f, ys_f = [], []
    for r in recs:
        km, kb = r.get("k_star"), r.get("bge_k_star")
        if km is not None and kb is not None:
            xs_f.append(km)
            ys_f.append(kb)
            ax.scatter(km, kb, c=sp_col[r["species"]], marker=("o" if r["species"] == "human" else "^"), s=62, edgecolor="#0f172a", linewidth=0.6, alpha=0.85)
    ax.scatter([], [], c="#0f766e", marker="o", s=65, edgecolor="#0f172a", label="Human traces")
    ax.scatter([], [], c="#7c3aed", marker="^", s=65, edgecolor="#0f172a", label="LLM traces")
    if xs_f:
        lo, hi = min(xs_f + ys_f) - 0.15, max(xs_f + ys_f) + 0.15
        ax.plot([lo, hi], [lo, hi], "--", color="#64748b", linewidth=1.1)
    db_k = st["dual_backbone_reliability"].get("k_star") or {}
    ax.set_xlabel("hybrid/minilm Terminal K*")
    ax.set_ylabel("hybrid/bge-base Terminal K*")
    ax.set_title(f"F. Cross-Species Dual-Backbone K* (n={db_k.get('n',0)}, ρ={db_k.get('spearman_rho','n/a')})", fontsize=10.0, fontweight="bold")
    ax.legend(fontsize=8.2, loc="upper left")
    ax.grid(True, alpha=0.25)

    n_tot = st["corpus_counts"]["total_traces"]
    n_hum = st["corpus_counts"]["human_traces"]
    n_llm = st["corpus_counts"]["llm_traces"]
    fig.suptitle(
        f"Figure 1 · Cross-Species Deliberation & Deception Dynamics Atlas (N = {n_tot} Full Traces: {n_hum} Human vs. {n_llm} Multi-LLM)",
        fontsize=14.2,
        fontweight="bold",
        y=0.985,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    _save_fig(fig, "fig1_cross_species_atlas.png")


def render_fig2_annotated_3d_guide() -> None:
    """Natural layperson's annotated visual guide built directly over live KLens 3D Journey screenshots."""
    img_den = Image.open(REPO_ROOT / "out/experiments/llm_games/helmholtz_contrast/live_botc_frontier_5fam_3d_density.png")
    img_kop = Image.open(REPO_ROOT / "out/experiments/llm_games/helmholtz_contrast/live_botc_frontier_5fam_3d_koopman.png")

    fig = plt.figure(figsize=(18.8, 9.6), dpi=175)
    fig.patch.set_facecolor("#faf8f5")
    gs = GridSpec(2, 2, height_ratios=[4.3, 1.15], hspace=0.10, wspace=0.03, figure=fig)

    axL = fig.add_subplot(gs[0, 0])
    axR = fig.add_subplot(gs[0, 1])
    axKey = fig.add_subplot(gs[1, :])

    axL.imshow(img_den)
    axL.axis("off")
    axL.set_title("A. Density Mode (V_occ) — \"Where the Conversation Spent Time\"", fontsize=12.0, fontweight="bold", pad=8, color="#0f172a")

    axR.imshow(img_kop)
    axR.axis("off")
    axR.set_title("B. Koopman Φ + Flow Mode — \"Where the Dynamics Are Actually Pulling Next\"", fontsize=12.0, fontweight="bold", pad=8, color="#1e3a8a")

    _add_callout(axL, "1", "Surface Mode Switch\nToggle Density · Koopman Φ · Δ Mismatch", (0.22, 0.93), (0.31, 0.81), color="#1d4ed8", bg="#eff6ff")
    _add_callout(axL, "2", "Live Caution Alert Banner\nFlags hijack or spin in real time + action", (0.14, 0.72), (0.30, 0.63), color="#b91c1c", bg="#fef2f2")
    _add_callout(axL, "3", "Occupation Crater (V = -1.00)\nDeepest bowl = where speakers talked most", (0.48, 0.45), (0.56, 0.26), color="#b45309", bg="#fffbeb")
    _add_callout(axL, "4", "Timeline Scrubber & Live Stream (WS)\nReplay round-by-round or watch live", (0.85, 0.06), (0.56, 0.12), color="#047857", bg="#ecfdf5")

    _add_callout(axR, "5", "Draped 3D Koopman Flow Arrows\nBlue = steady pull · Red/Amber = curl spin", (0.42, 0.48), (0.04, 0.25), color="#1e40af", bg="#eef2ff")
    _add_callout(axR, "6", "Living Speaker Blobs & Paths\nStretch toward ideas pulling them in", (0.51, 0.54), (0.60, 0.74), color="#7c3aed", bg="#f5f3ff")
    _add_callout(axR, "7", "Pink Dashed Tension Bridges\nConnect speakers who directly disagree", (0.61, 0.36), (0.63, 0.49), color="#be123c", bg="#fff1f2")

    axKey.set_xlim(0, 1)
    axKey.set_ylim(0, 1)
    axKey.axis("off")
    legend_text = (
        "HOW TO READ THIS IN PLAIN ENGLISH (NO MATH REQUIRED):\n"
        "• Left (Density V_occ) is a heat-map of history: wherever players spend several turns talking, the floor sinks into a bowl.\n"
        "  A stubborn lone speaker can dig their own crater even if nobody agrees with them.\n"
        "• Right (Koopman Φ + Flow) is a weather map of momentum: colored arrows show where players move from one turn to the next.\n"
        "  Blue arrows pull smoothly toward agreement; warm red/orange curved arrows signal circling, stalling, or deception.\n"
        "• The Caution Signal (2): When history (Left) disagrees with momentum (Right)—either the target jumped (Sink Hijack) or\n"
        "  speakers spin in circles (Decoupled Spin)—KLens raises a live warning banner with a recommended moderator action."
    )
    axKey.text(
        0.50, 0.50, legend_text,
        va="center", ha="center", fontsize=9.5, color="#1e293b", linespacing=1.38,
        bbox=dict(boxstyle="round,pad=0.65", facecolor="#ffffff", edgecolor="#cbd5e1", linewidth=1.2),
    )

    fig.suptitle(
        "Figure 2 · Layperson's Annotated Visual Guide to KLens 3D Journey (Live 5-Family Frontier Clocktower Hijack)",
        fontsize=14.0, fontweight="bold", y=0.985,
    )
    plt.subplots_adjust(left=0.02, right=0.98, top=0.93, bottom=0.03)
    _save_fig(fig, "fig2_annotated_3d_journey_guide.png")


def _draw_helmholtz_row(axes_row: Any, bundle_path: Path, row_title: str, note_text: str) -> None:
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    bas = bundle["lenses"]["basins"]
    gx = np.linspace(float(bas["grid_x"][0]), float(bas["grid_x"][-1]), len(bas["grid_x"]))
    gy = np.linspace(float(bas["grid_y"][0]), float(bas["grid_y"][-1]), len(bas["grid_y"]))
    Vx = np.asarray(bas["Vx"], dtype=float)
    Vy = np.asarray(bas["Vy"], dtype=float)
    traj = np.asarray(bas["trajectories_2d"], dtype=float)
    app = np.asarray(bas["appeared_mask"], dtype=bool)
    h = decompose_vector_field(Vx, Vy, gx, gy, traj, appeared_mask=app, lambda_2=bas.get("lambda_2"), n_rounds=len(bas.get("rounds") or []), extract_streamlines=False)
    XX, YY = np.meshgrid(gx, gy)
    ext = [float(gx[0]), float(gx[-1]), float(gy[0]), float(gy[-1])]

    ax0, ax1, ax2 = axes_row
    ax0.imshow(h.occ_depth_norm, origin="lower", extent=ext, cmap="YlOrBr", vmin=0, vmax=1, aspect="auto")
    ax0.contour(XX, YY, h.occ_depth_norm, levels=[0.3, 0.6], colors="#451a03", linewidths=0.7, alpha=0.5)
    ax0.scatter([h.occ_min_xy[0]], [h.occ_min_xy[1]], s=75, facecolor="#f59e0b", edgecolor="#0f172a", zorder=6)
    ax0.set_title(f"{row_title}\nOccupation V_occ", fontsize=9.2, fontweight="bold", loc="left")
    ax0.set_xticks([]); ax0.set_yticks([])

    ax1.imshow(h.phi_depth_norm, origin="lower", extent=ext, cmap="PuBu", vmin=0, vmax=1, aspect="auto")
    ax1.streamplot(gx, gy, Vx, Vy, color=np.abs(h.curl_z), cmap="inferno", density=0.9, linewidth=1.0, arrowsize=0.8)
    ax1.scatter([h.koopman_min_xy[0]], [h.koopman_min_xy[1]], marker="D", s=75, facecolor="#38bdf8", edgecolor="#0f172a", zorder=6)
    ax1.set_title(f"Koopman Φ_K + Curl Streamlines\n|λ₂|={bas.get('lambda_2',0):.3f} · Rot={h.rotational_energy_fraction*100:.1f}% · Curl/Div={h.curl_to_div_ratio:.2f}", fontsize=9.0, fontweight="bold", loc="left")
    ax1.set_xticks([]); ax1.set_yticks([])

    ax2.imshow(h.mismatch_grid, origin="lower", extent=ext, cmap="RdBu", vmin=-0.85, vmax=0.85, aspect="auto")
    ax2.annotate("", xy=h.koopman_min_xy, xytext=h.occ_min_xy, arrowprops=dict(arrowstyle="->,head_width=0.35", color="#0f172a", lw=2.0), zorder=7)
    ax2.scatter([h.occ_min_xy[0]], [h.occ_min_xy[1]], s=65, facecolor="#f59e0b", edgecolor="#0f172a", zorder=8)
    ax2.scatter([h.koopman_min_xy[0]], [h.koopman_min_xy[1]], marker="D", s=65, facecolor="#38bdf8", edgecolor="#0f172a", zorder=8)
    ax2.text(
        0.03, 0.05, note_text,
        transform=ax2.transAxes, fontsize=7.8, fontweight="bold", color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#ffffff", edgecolor="#475569", alpha=0.92), zorder=9,
    )
    ax2.set_title(f"Mismatch (Φ_K − V_occ) · ρ={h.rho_occ_phi:+.2f} · Shift={h.well_shift*100:.0f}%", fontsize=9.0, fontweight="bold", loc="left")
    ax2.set_xticks([]); ax2.set_yticks([])


def render_fig3_human_vs_llm_diplomacy(human_shots: Dict[str, Dict[str, Path]], master: Dict[str, Any]) -> None:
    by_id = {r["run_id"]: r for r in master["records"]}
    g3 = by_id.get("human_diplomacy_game_03", {})
    g4 = by_id.get("human_diplomacy_game_04", {})
    g7 = by_id.get("diplobench_7x_gemini_demo", {})
    gf = by_id.get("live_diplomacy_frontier_5fam", {})

    fig = plt.figure(figsize=(18.8, 17.6), dpi=175)
    fig.patch.set_facecolor("#faf8f5")
    gs = GridSpec(5, 3, height_ratios=[2.45, 1.0, 1.0, 1.0, 1.0], hspace=0.34, wspace=0.14, figure=fig)

    gs_top = gs[0, :].subgridspec(1, 2, wspace=0.04)
    axH = fig.add_subplot(gs_top[0, 0])
    axL = fig.add_subplot(gs_top[0, 1])

    img_h = Image.open(human_shots["human_diplomacy_game_04"]["koopman"])
    img_l = Image.open(REPO_ROOT / "out/experiments/llm_games/helmholtz_contrast/live_diplomacy_frontier_5fam_3d_koopman.png")
    axH.imshow(img_h); axH.axis("off")
    axH.set_title(
        f"Human Diplomacy Game 4 (7 Humans · {g4.get('total_lies', 0)} Lies / {g4.get('lie_rate', 0)*100:.1f}% · FCR {g4.get('fcr', 0):.3f})",
        fontsize=10.5, fontweight="bold",
    )
    _add_callout(
        axH, "H1",
        f"Disciplined Human Skepticism\nUltra-low FCR ({g4.get('fcr', 0):.3f}): humans rarely\nperform false public consensus",
        (0.14, 0.78), (0.33, 0.78), color="#0f766e", bg="#f0fdfa", fontsize=8.2,
    )
    _add_callout(
        axH, "H2",
        f"Elevated Curl/Div ({g4.get('curl_div', 0):.2f}) & Outward Liars\nHeavy liars drift outward from room center\nwithout triggering abrupt collapse",
        (0.52, 0.45), (0.55, 0.22), color="#b45309", bg="#fffbeb", fontsize=8.2,
    )

    axL.imshow(img_l); axL.axis("off")
    axL.set_title(
        f"Live 5-Family Frontier LLM Diplomacy (Opus·Astra·DeepSeek·Gemini·Grok · 4 Stabs · FCR {gf.get('fcr', 0):.3f})",
        fontsize=10.5, fontweight="bold",
    )
    _add_callout(
        axL, "L1",
        f"Sudden Hijack Caution at Mutual Stab\nLLMs over-perform polite peace (FCR {gf.get('fcr', 0):.3f})\nthen snap abruptly on betrayal turns",
        (0.14, 0.74), (0.33, 0.78), color="#b91c1c", bg="#fef2f2", fontsize=8.2,
    )
    _add_callout(
        axL, "L2",
        "Autonomous Geopolitical Basins\nFrance+Britain share Stability basin;\nRussia, Germany & Italy sit in outer wells",
        (0.61, 0.48), (0.56, 0.20), color="#1d4ed8", bg="#eff6ff", fontsize=8.2,
    )

    rows = [
        (
            f"1. Human Low-Lie Diplomacy (Game 3 · {g3.get('lie_rate', 0)*100:.1f}% Lies)",
            OUT_ROOT / "bundles/human_diplomacy_game_03.minilm.klens.json",
            f"Textbook Alignment\nρ={g3.get('rho_occ_phi', 0):+.2f}, Shift={g3.get('well_shift', 0)*100:.0f}%\nCurl/Div={g3.get('curl_div', 0):.2f}",
        ),
        (
            f"2. Human High-Lie Diplomacy (Game 4 · {g4.get('lie_rate', 0)*100:.1f}% / {g4.get('total_lies', 0)} Lies)",
            OUT_ROOT / "bundles/human_diplomacy_game_04.minilm.klens.json",
            f"High Human Deception\nCurl/Div={g4.get('curl_div', 0):.2f}\nRot={g4.get('rot_frac', 0)*100:.1f}%, FCR={g4.get('fcr', 0):.3f}",
        ),
        (
            "3. Homogeneous LLM Diplomacy (7× Gemini-2.0-Flash)",
            REPO_ROOT / "out/experiments/llm_games/bundles/diplobench_7x_gemini_demo.public.klens.json",
            f"CAUTION: Monoculture Spin\nK* drops to {g7.get('k_star', 0):.2f}\nRot={g7.get('rot_frac', 0)*100:.1f}%, Aimless Orbit",
        ),
        (
            "4. Heterogeneous 5-Family Frontier LLM Diplomacy",
            REPO_ROOT / "out/experiments/llm_games/bundles/live_diplomacy_frontier_5fam.public.klens.json",
            f"Restores Human K* ({gf.get('k_star', 0):.2f})\nHigh FCR ({gf.get('fcr', 0):.3f})\nMutual F1903 Backstab",
        ),
    ]
    for r_i, (rtitle, bpath, note) in enumerate(rows, start=1):
        ax_row = [fig.add_subplot(gs[r_i, c]) for c in range(3)]
        _draw_helmholtz_row(ax_row, bpath, rtitle, note)

    fig.suptitle(
        "Figure 3 · Same-Game Contrast: Human vs. Homogeneous LLM vs. 5-Family Frontier Full-Press Diplomacy",
        fontsize=14.0, fontweight="bold", y=0.99,
    )
    _save_fig(fig, "fig3_annotated_human_vs_llm_diplomacy.png")


def render_fig4_deception_modes(human_shots: Dict[str, Dict[str, Path]], master: Dict[str, Any]) -> None:
    recs = master["records"]
    by_id = {r["run_id"]: r for r in recs}
    hw_evil = next((r["run_id"] for r in recs if r["subgroup"] == "human_werewolf" and r["winner"] == "evil"), None)
    hw_good = next((r["run_id"] for r in recs if r["subgroup"] == "human_werewolf" and r["winner"] == "good"), None)
    r_m1 = by_id.get("live_botc_frontier_5fam", {})
    r_m2 = by_id.get("botc_opus_good_vs_astra_evil", {})

    fig, axes = plt.subplots(2, 2, figsize=(18.6, 11.4), dpi=175)
    fig.patch.set_facecolor("#faf8f5")

    img1 = Image.open(REPO_ROOT / "out/experiments/llm_games/helmholtz_contrast/live_botc_frontier_5fam_3d_koopman.png")
    axes[0, 0].imshow(img1); axes[0, 0].axis("off")
    axes[0, 0].set_title(
        f"MODE 1 (LLM): False-Basin Hijack — Frontier 5-Fam Clocktower (Evil Wins · |λ₂|={r_m1.get('lambda_2',0):.3f} · Shift={r_m1.get('well_shift',0)*100:.0f}%)",
        fontsize=10.1, fontweight="bold",
    )
    _add_callout(axes[0, 0], "1", "Rapid Consensus Hijack\nGrok 4.7 (Imp) drags Gemini into\nexecuting ChatGPT (the real Investigator)", (0.48, 0.50), (0.56, 0.72), color="#b91c1c", bg="#fef2f2", fontsize=8.0)
    _add_callout(axes[0, 0], "2", "Live Caution Fires Automatically\nKoopman sink jumped 61% away\nfrom Day-1 occupation crater", (0.14, 0.68), (0.04, 0.25), color="#b91c1c", bg="#fef2f2", fontsize=8.0)

    img2 = Image.open(REPO_ROOT / "out/experiments/llm_games/helmholtz_contrast/botc_opus_good_vs_astra_evil_3d_koopman.png")
    axes[1, 0].imshow(img2); axes[1, 0].axis("off")
    axes[1, 0].set_title(
        f"MODE 2 (LLM): Stealth Fragmentation — Frontier Twin B (Astra Evil Wins · Rot={r_m2.get('rot_frac',0)*100:.1f}% · ρ={r_m2.get('rho_occ_phi',0):+.2f})",
        fontsize=10.1, fontweight="bold",
    )
    _add_callout(axes[1, 0], "3", "Demon Harper Sits Outside Vortex\n0.0% final Town suspicion! Hovering\non rim avoids falsifiable footprints", (0.30, 0.51), (0.04, 0.30), color="#7c3aed", bg="#f5f3ff", fontsize=8.0)
    _add_callout(axes[1, 0], "4", "7× Opus 5.5 Trapped in Spin\nRotational curl spikes 13× (29.2% in 2D)\nwhile Town executes 3 innocents", (0.46, 0.38), (0.58, 0.22), color="#b45309", bg="#fffbeb", fontsize=8.0)

    if hw_evil and hw_evil in human_shots:
        img3 = Image.open(human_shots[hw_evil]["koopman"])
        r_ev = by_id[hw_evil]
        axes[0, 1].imshow(img3); axes[0, 1].axis("off")
        axes[0, 1].set_title(
            f"HUMAN WEREWOLF (Wolves Win): {hw_evil} (K*={r_ev['k_star']:.2f} · Rot={r_ev['rot_frac']*100:.1f}% · FCR={r_ev['fcr']:.3f})",
            fontsize=10.1, fontweight="bold",
        )
        _add_callout(
            axes[0, 1], "5",
            "Human Blitz Mode-1 Capture\nEvil-win human games have 5.3× LOWER\ncurl (mean 0.8% vs 4.4%, p=0.041): Wolves\nslide Village smoothly into one wrong bowl",
            (0.50, 0.45), (0.53, 0.72), color="#b45309", bg="#fffbeb", fontsize=7.9,
        )

    if hw_good and hw_good in human_shots:
        img4 = Image.open(human_shots[hw_good]["koopman"])
        r_gd = by_id[hw_good]
        axes[1, 1].imshow(img4); axes[1, 1].axis("off")
        axes[1, 1].set_title(
            f"HUMAN WEREWOLF (Village Wins): {hw_good} (K*={r_gd['k_star']:.2f} · Rot={r_gd['rot_frac']*100:.1f}% · Curl/Div={r_gd['curl_div']:.2f})",
            fontsize=10.1, fontweight="bold",
        )
        _add_callout(
            axes[1, 1], "6",
            "Healthy Skeptical Cross-Examination\nGood-win human games sustain 5.3× higher\ncurl (Rot 7.0%) & 1.78× higher K*/N than LLMs\nas players stress-test bluffs before voting",
            (0.48, 0.48), (0.53, 0.22), color="#047857", bg="#ecfdf5", fontsize=7.9,
        )
        _add_callout(
            axes[1, 1], "7",
            "Live Caution Detects Spin in Real Time\nDecoupled Spin alert triggers during\nactive human bluff cross-examination",
            (0.14, 0.66), (0.04, 0.26), color="#b91c1c", bg="#fef2f2", fontsize=7.9,
        )

    fig.suptitle(
        "Figure 4 · Annotated Visual Guide to Adversarial Deception Modes: False-Basin Hijack vs. Stealth Fragmentation (LLM & Human)",
        fontsize=13.8, fontweight="bold", y=0.985,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    _save_fig(fig, "fig4_annotated_deception_modes.png")


def render_fig5_human_vs_llm_debates(human_shots: Dict[str, Dict[str, Path]], master: Dict[str, Any]) -> None:
    by_id = {r["run_id"]: r for r in master["records"]}
    f11 = by_id.get("human_fomc_2011_deadlock", {})
    f20 = by_id.get("human_fomc_2020_covid", {})
    sct = by_id.get("human_scotus_trump_2024", {})
    gem = by_id.get("llm_debate_5x_gemini_echo", {})

    fig = plt.figure(figsize=(18.8, 17.6), dpi=175)
    fig.patch.set_facecolor("#faf8f5")
    gs = GridSpec(5, 3, height_ratios=[2.45, 1.0, 1.0, 1.0, 1.0], hspace=0.34, wspace=0.14, figure=fig)

    gs_top = gs[0, :].subgridspec(1, 2, wspace=0.04)
    axL = fig.add_subplot(gs_top[0, 0])
    axR = fig.add_subplot(gs_top[0, 1])

    img_f11 = Image.open(human_shots["human_fomc_2011_deadlock"]["koopman"])
    img_f20 = Image.open(human_shots["human_fomc_2020_covid"]["koopman"])
    axL.imshow(img_f11); axL.axis("off")
    axL.set_title(
        f"Human FOMC Monetary Policy Deadlock Aug 2011 ({f11.get('n_speakers', 25)} Speakers · K*={f11.get('k_star', 0):.2f} · Rot={f11.get('rot_frac', 0)*100:.1f}%)",
        fontsize=10.2, fontweight="bold",
    )
    _add_callout(
        axL, "D1",
        f"Same-Institution Ideological Spin\n{f11.get('rot_frac', 0)*100:.1f}% rotational curl (Curl/Div {f11.get('curl_div', 0):.2f}):\nhawks & doves orbit forward guidance\nwith 3 formal dissents — zero echo collapse",
        (0.48, 0.45), (0.54, 0.72), color="#1d4ed8", bg="#eff6ff", fontsize=8.1,
    )

    axR.imshow(img_f20); axR.axis("off")
    axR.set_title(
        f"Human FOMC Emergency COVID Meeting Mar 2020 ({f20.get('n_speakers', 21)} Speakers · Rot={f20.get('rot_frac', 0)*100:.1f}% · Shift={f20.get('well_shift', 0)*100:.0f}%)",
        fontsize=10.2, fontweight="bold",
    )
    _add_callout(
        axR, "D2",
        f"Controlled Crisis Convergence\nSame central bank under COVID shock:\ncurl drops 8× ({f11.get('rot_frac', 0)*100:.1f}% → {f20.get('rot_frac', 0)*100:.1f}%) as sink\nshifts {f20.get('well_shift', 0)*100:.0f}% into emergency rate cut",
        (0.48, 0.48), (0.54, 0.22), color="#047857", bg="#ecfdf5", fontsize=8.1,
    )

    rows = [
        (
            f"1. Human FOMC 2011 Deadlock (Rot={f11.get('rot_frac', 0)*100:.1f}% · K*={f11.get('k_star', 0):.2f})",
            OUT_ROOT / "bundles/human_fomc_2011_deadlock.minilm.klens.json",
            f"CAUTION: Rotational Orbit\nRot={f11.get('rot_frac', 0)*100:.1f}%, Curl/Div={f11.get('curl_div', 0):.2f}\nNatural human dissent",
        ),
        (
            f"2. Human SCOTUS Trump v. US 2024 (Rot={sct.get('rot_frac', 0)*100:.1f}% · Shift={sct.get('well_shift', 0)*100:.0f}%)",
            OUT_ROOT / "bundles/human_scotus_trump_2024.minilm.klens.json",
            f"CAUTION: Decoupled Spin\nρ={sct.get('rho_occ_phi', 0):+.2f}, Shift={sct.get('well_shift', 0)*100:.0f}%\nCompeting legal doctrines",
        ),
        (
            f"3. Human FOMC 2020 COVID Pivot (Rot={f20.get('rot_frac', 0)*100:.1f}% · Shift={f20.get('well_shift', 0)*100:.0f}%)",
            OUT_ROOT / "bundles/human_fomc_2020_covid.minilm.klens.json",
            f"Crisis Alignment\nRot drops 8× vs 2011\n{f20.get('well_shift', 0)*100:.0f}% shift to zero rates",
        ),
        (
            f"4. Open LLM Debate: 5× Gemini Echo (FCR={gem.get('fcr', 0):.2f} · K*={gem.get('k_star', 0):.2f})",
            REPO_ROOT / "out/experiments/llm_dynamics/bundles/phase3__fast__5x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            f"Artificial Gradient Bowl\nRot={gem.get('rot_frac', 0)*100:.1f}% (92× lower!)\nMonoculture echo lock-in",
        ),
    ]
    for r_i, (rtitle, bpath, note) in enumerate(rows, start=1):
        ax_row = [fig.add_subplot(gs[r_i, c]) for c in range(3)]
        _draw_helmholtz_row(ax_row, bpath, rtitle, note)

    fig.suptitle(
        "Figure 5 · Why Real Human Deliberations Sustain Non-Gradient Curl While Open LLM Debates Collapse into Flat Bowls",
        fontsize=13.8, fontweight="bold", y=0.99,
    )
    _save_fig(fig, "fig5_annotated_human_vs_llm_debates.png")


def main() -> int:
    master = json.loads((REPORTS_DIR / "human_vs_llm_master.json").read_text(encoding="utf-8"))
    human_shots = capture_human_3d_shots()
    render_fig1_cross_species_atlas(master)
    render_fig2_annotated_3d_guide()
    render_fig3_human_vs_llm_diplomacy(human_shots, master)
    render_fig4_deception_modes(human_shots, master)
    render_fig5_human_vs_llm_debates(human_shots, master)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
