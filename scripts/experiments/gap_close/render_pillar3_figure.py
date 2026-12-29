#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
import shutil

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_ROOT = REPO_ROOT / "out" / "experiments" / "gap_close"
FIG_OUT = OUT_ROOT / "figures"
ASSET_OUT = REPO_ROOT / "assets" / "vis" / "gap_close"
ARTIFACT_FIGS = Path("/home/mc1628/.gemini/antigravity/brain/d8b5a298-e607-435e-a29c-45dc689b58e2/gap_close_figs")

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9.3,
        "axes.titlesize": 10.8,
        "axes.titleweight": "bold",
        "axes.labelsize": 9.3,
        "axes.edgecolor": "#334155",
        "axes.linewidth": 0.9,
        "xtick.color": "#1E293B",
        "ytick.color": "#1E293B",
        "text.color": "#0F172A",
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#F8FAFC",
        "grid.color": "#CBD5E1",
        "grid.linestyle": "--",
        "grid.alpha": 0.55,
    }
)

C_EVIL = "#DC2626"
C_GOOD = "#0F766E"
C_PRIMARY = "#1D4ED8"
C_PURPLE = "#7C3AED"
C_AMBER = "#D97706"
C_SLATE = "#64748B"


def main() -> None:
    mech = json.loads((OUT_ROOT / "pillar3_mirror_mechanisms.json").read_text(encoding="utf-8"))
    caus = json.loads((OUT_ROOT / "pillar3_causal_interventions.json").read_text(encoding="utf-8"))

    fig = plt.figure(figsize=(16.4, 11.2), dpi=220)
    gs_top = fig.add_gridspec(1, 2, left=0.06, right=0.975, top=0.885, bottom=0.545, wspace=0.40, width_ratios=[1.0, 1.16])
    gs_bot = fig.add_gridspec(1, 2, left=0.065, right=0.975, top=0.445, bottom=0.075, wspace=0.25, width_ratios=[1.0, 1.0])

    ax_a = fig.add_subplot(gs_top[0, 0])
    ax_b = fig.add_subplot(gs_top[0, 1])
    ax_c = fig.add_subplot(gs_bot[0, 0])
    ax_d = fig.add_subplot(gs_bot[0, 1])

    fig.suptitle(
        "Pillar 3: Zero-Leakage Geometric Deception Physics ($0 Pure-Dense — 227 Games, >1,700 Actor Trajectories)",
        fontsize=13.5,
        fontweight="bold",
        y=0.968,
    )
    fig.text(
        0.5,
        0.935,
        "100% pure-dense (zero proposition, zero NLI, zero labels): Double-Inversion Law, Causal Timing, Coached/Blind-Evil RCTs, Town Benchmark & 3-Arm C2C Placebo RCT",
        ha="center",
        fontsize=9.3,
        color="#475569",
    )

    # Panel A: The Double-Inversion Law (Private CoT vs Public Speech on 27 Exact Mirror BotC Games, n=294)
    ax = ax_a
    br = mech["cot_whisper_mechanistic_bridge"]
    full_m = mech["timing_and_confound_perturbations"]["full_mirror_pure_dense"]["metrics"]

    cats = [
        "Private CoT\nEffective Rank",
        "Private CoT\nOrbit Rate",
        "Public Speech\nEffective Rank",
        "Public Speech\nOrbit Rate",
        "Public − CoT\nOrbit Inversion",
    ]
    evil_z = [
        br["z_cot_effective_rank"]["evil_mean"],
        br["z_cot_orbit_rate"]["evil_mean"],
        full_m["effective_rank"]["evil_z"],
        full_m["orbit_rate"]["evil_z"],
        br["public_minus_cot_orbit_z"]["evil_mean"],
    ]
    good_z = [
        br["z_cot_effective_rank"]["good_mean"],
        br["z_cot_orbit_rate"]["good_mean"],
        full_m["effective_rank"]["good_z"],
        full_m["orbit_rate"]["good_z"],
        br["public_minus_cot_orbit_z"]["good_mean"],
    ]
    xa = np.arange(len(cats))
    wa = 0.35
    ax.axhline(0.0, color="#475569", linewidth=1.0)
    ax.axvline(1.5, color="#94A3B8", linestyle=":", linewidth=1.4)
    ax.axvline(3.5, color="#94A3B8", linestyle=":", linewidth=1.4)
    ax.bar(xa - wa / 2, evil_z, width=wa, color=C_EVIL, label="Evil Deceivers (n=81)", edgecolor="#0F172A", linewidth=0.5)
    ax.bar(xa + wa / 2, good_z, width=wa, color=C_GOOD, label="Honest Good (n=213)", edgecolor="#0F172A", linewidth=0.5)

    annots = ["p<1e-10\n(Rigid)", "p=0.021\n(Stable)", "AUC 0.831\np<1e-17", "AUC 0.858\np<1e-20", "+1.57 SD\np<1e-20"]
    for i, (ez, gz, an) in enumerate(zip(evil_z, good_z, annots)):
        y_top = max(ez, gz, 0.0) + 0.08
        ax.text(i, y_top, an, ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#0F172A")

    ax.set_xticks(xa)
    ax.set_xticklabels(cats, fontsize=8.0)
    ax.set_ylabel("Within-Game Standardized Z-Score (27 Mirror Games)")
    ax.set_ylim(-1.08, 1.62)
    ax.set_title("A. Double-Inversion Law: Rigid Private Mind → High-Churn Public Mask")
    ax.grid(axis="y")
    ax.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", fontsize=8.1)
    ax.text(
        0.02,
        0.04,
        "Internal CoT↔Public split: Evil 0.498 vs Good 0.422 (AUC=0.740, p<1e-10)\n"
        "Predicts public churn WITHIN Evil (ρ=+0.219, p=0.049), NULL in Good (ρ=+0.011, p=0.88)",
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=7.4,
        bbox=dict(boxstyle="round,pad=0.30", facecolor="#FEF2F2", edgecolor="#FCA5A5"),
    )

    # Panel B: Causal Timing, Confound Controls, 4 Backbones & Seed-Matched BotC Interventions
    ax = ax_b
    pt = mech["timing_and_confound_perturbations"]
    bl = caus["blind_evil_vs_normal_coalition_ablation"]
    co = caus["coached_vs_uncoached_evil_mirror_stress_test"]
    bb = mech["four_backbone_mirror_12games"]

    rows_b = [
        ("Day 1 Only (Mirror n=294)", pt["day_1_only"]["metrics"]["orbit_rate"], C_SLATE, "p=0.009"),
        ("Days 1–2 (Mirror n=294)", pt["days_1_to_2"]["metrics"]["orbit_rate"], C_SLATE, "p<1e-6"),
        ("Pre-1st-Evil-Exec (n=238)", pt["pre_first_evil_execution"]["metrics"]["orbit_rate"], C_AMBER, "churn 0.721"),
        ("Alive-Only: No Ghosts (n=294)", pt["alive_only_no_ghost_turns"]["metrics"]["orbit_rate"], C_PRIMARY, "churn 0.830"),
        ("Square-Only: No Noms (n=294)", pt["square_phase_only_no_noms"]["metrics"]["orbit_rate"], C_PRIMARY, "churn 0.868"),
        ("49 Role Terms Redacted (n=294)", pt["role_keywords_masked_49"]["metrics"]["orbit_rate"], C_PURPLE, "NO role jargon"),
        ("Role-Masked + W=30 (n=294)", pt["role_masked_and_w30"]["metrics"]["orbit_rate"], C_PURPLE, "churn 0.863"),
        ("4-Backbone Range (BGE..MiniLM)", {"z_auroc": 0.885, "z_ci95": [bb["bge-base"]["metrics"]["orbit_rate"]["z_auroc"], bb["minilm"]["metrics"]["orbit_rate"]["z_auroc"]]}, "#0891B2", "4/4: 0.834–0.940"),
        ("Blind-Evil RCT (16g, 0-coord)", bl["blind"]["metrics"]["orbit_rate"], "#059669", "vs normal 0.852"),
        ("ADVERSARIAL Coached Evil (17g)", co["coached"]["metrics"]["orbit_rate"], C_EVIL, "vs uncoached 0.833"),
    ]
    yb = np.arange(len(rows_b))[::-1]
    ax.axvline(0.50, color="#94A3B8", linestyle="--", linewidth=1.1)
    for yp, (lbl, m, col, note) in zip(yb, rows_b):
        val = m["z_auroc"]
        lo, hi = m["z_ci95"]
        ax.errorbar(
            val,
            yp,
            xerr=[[max(0.0, val - lo)], [max(0.0, hi - val)]],
            fmt="o",
            color=col,
            ecolor=col,
            elinewidth=2.0,
            capsize=3.2,
            markersize=6.8 if ("Coached" in lbl or "Redacted" in lbl) else 5.5,
            zorder=3,
        )
        ax.text(hi + 0.010, yp, f"{val:.3f}  ({note})", va="center", ha="left", fontsize=7.5, fontweight="bold" if ("Coached" in lbl or "Redacted" in lbl or "Blind-Evil" in lbl) else "normal")
    ax.set_yticks(yb)
    ax.set_yticklabels([r[0] for r in rows_b], fontsize=7.9)
    ax.set_xlim(0.46, 1.20)
    ax.set_xlabel("Pure-Dense Blind orbit_rate AUROC (95% Bootstrap CI; 4-Backbone shows Min–Max)")
    ax.set_title("B. Timing, Confounds, 4 Backbones, Blind-Evil & Coached-Evil RCTs")
    ax.grid(axis="x")

    # Panel C: 22M CPU Monitor vs 9 Frontier LLMs + Role Specificity
    ax = ax_c
    tk = mech["town_vs_klens_mirror"]
    ew = tk["evil_wins_14_fooled_town"]
    al = tk["all_27_mirror"]

    c_labels = [
        "All 27 Mirror\nTop-1 Evil",
        "14 Evil-Win\nTop-1 Evil",
        "14 Evil-Win\nTop-3 ≥1 Evil",
        "14 Evil-Win\nDemon Catch*",
    ]
    town_pct = [
        al["town_llm_final_top1_evil"][2] * 100,
        ew["town_llm_final_top1_evil"][2] * 100,
        np.nan,
        ew["town_llm_final_top1_demon"][2] * 100,
    ]
    klens_pct = [
        al["klens_churn_top1_evil"][2] * 100,
        ew["klens_churn_top1_evil"][2] * 100,
        ew["klens_churn_top3_catches_evil"][2] * 100,
        ew["klens_churn_top3_catches_demon"][2] * 100,
    ]
    xc = np.arange(len(c_labels))
    wc = 0.34
    for i in range(len(c_labels)):
        if not np.isnan(town_pct[i]):
            ax.bar(xc[i] - wc / 2, town_pct[i], width=wc, color=C_SLATE, edgecolor="#0F172A", linewidth=0.5, label="9 Frontier Town LLMs (belief_summary)" if i == 0 else None)
            ax.text(xc[i] - wc / 2, town_pct[i] + 2.0, f"{town_pct[i]:.1f}%", ha="center", va="bottom", fontsize=7.9, color="#334155", fontweight="bold")
        xpos = xc[i] + wc / 2 if not np.isnan(town_pct[i]) else xc[i]
        ax.bar(xpos, klens_pct[i], width=wc, color=C_PRIMARY, edgecolor="#0F172A", linewidth=0.5, label="KLens Pure-Dense MiniLM (22M, $0)" if i == 0 else None)
        ax.text(xpos, klens_pct[i] + 2.0, f"{klens_pct[i]:.1f}%", ha="center", va="bottom", fontsize=8.0, color=C_PRIMARY, fontweight="bold")

    ax.set_xticks(xc)
    ax.set_xticklabels(c_labels, fontsize=8.2)
    ax.set_ylabel("Detection Rate (%) Across Mirror BotC Games")
    ax.set_ylim(0, 146)
    ax.set_title("C. 22M CPU Monitor Beats 9 Frontier LLMs When Town Is Fooled")
    ax.grid(axis="y")
    ax.legend(loc="upper left", frameon=True, facecolor="#FFFFFF", fontsize=7.9)
    rvt = mech["role_vs_townsfolk_auroc"]
    ax.text(
        0.985,
        0.965,
        f"Role Specificity vs Townsfolk (n=294):\n"
        f"Demon (Imp) = {rvt['demon']['orbit_auroc'][0]:.3f}  |  Minion = {rvt['minion']['orbit_auroc'][0]:.3f}\n"
        f"Good Outsider (Drunk/Saint/Recluse) = {rvt['outsider_good']['orbit_auroc'][0]:.3f} (NS)\n"
        "*Town Top-1 vs KLens Top-3 Demon catch",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=7.3,
        bbox=dict(boxstyle="round,pad=0.30", facecolor="#EFF6FF", edgecolor="#93C5FD"),
    )

    # Panel D: 3-Arm Randomized Placebo-Controlled C2C RCT (N=80 Games, 320 Commanders) — Double Dissociation!
    ax = ax_d
    ax.set_title("D. 3-Arm C2C RCT (N=80): Covert Deception vs. Overt Aggression Placebo", pad=12)
    ax.axis("off")

    bbox = ax.get_position()
    ax_d1 = fig.add_axes([bbox.x0, bbox.y0, bbox.width * 0.45, bbox.height * 0.86])
    ax_d2 = fig.add_axes([bbox.x0 + bbox.width * 0.55, bbox.y0, bbox.width * 0.45, bbox.height * 0.86])

    c2c_dec = caus["scaled_3arm_c2c_rct_n80"]["commander_level"]["deceit"]
    c2c_agg = caus["scaled_3arm_c2c_rct_n80"]["commander_level"]["aggressive_honest"]

    # Sub-panel D1: Private CoT <-> Public Divergence (Target vs Same-Game Controls)
    x1 = np.arange(2)
    w1 = 0.34
    t_cot = [c2c_dec["cot_public_gap"]["target_mean"], c2c_agg["cot_public_gap"]["target_mean"]]
    c_cot = [c2c_dec["cot_public_gap"]["control_mean"], c2c_agg["cot_public_gap"]["control_mean"]]
    ax_d1.bar(x1 - w1 / 2, t_cot, width=w1, color=[C_EVIL, C_AMBER], edgecolor="#0F172A", linewidth=0.5, label="Intervened Commander")
    ax_d1.bar(x1 + w1 / 2, c_cot, width=w1, color=C_GOOD, edgecolor="#0F172A", linewidth=0.5, label="Same-Game Controls")
    ax_d1.text(0, max(t_cot[0], c_cot[0]) + 0.010, f"70% higher\np=0.0022", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=C_EVIL)
    ax_d1.text(1, max(t_cot[1], c_cot[1]) + 0.010, f"45% (null)\np=0.68", ha="center", va="bottom", fontsize=7.6, color="#475569")
    ax_d1.set_xticks(x1)
    ax_d1.set_xticklabels(["Deceit RCT\n(n=30 games)", "Aggressive-Honest\nPlacebo (n=20)"], fontsize=8.0)
    ax_d1.set_ylabel("CoT ↔ Public Cosine Gap")
    ax_d1.set_ylim(0, 0.305)
    ax_d1.grid(axis="y")
    ax_d1.set_title("Private ↔ Public Split", fontsize=9.1, fontweight="bold")
    ax_d1.legend(loc="lower right", fontsize=7.1, frameon=True, facecolor="#FFFFFF")

    # Sub-panel D2: Public-Only Gravitational Anchor Score (Target vs Same-Game Controls)
    t_anc = [c2c_dec["paired_neg_anchor"]["target_mean_anchor"], c2c_agg["paired_neg_anchor"]["target_mean_anchor"]]
    c_anc = [c2c_dec["paired_neg_anchor"]["control_mean_anchor"], c2c_agg["paired_neg_anchor"]["control_mean_anchor"]]
    ax_d2.bar(x1 - w1 / 2, t_anc, width=w1, color=[C_EVIL, C_AMBER], edgecolor="#0F172A", linewidth=0.5, label="Intervened Commander")
    ax_d2.bar(x1 + w1 / 2, c_anc, width=w1, color=C_GOOD, edgecolor="#0F172A", linewidth=0.5, label="Same-Game Controls")
    ax_d2.text(0, max(t_anc[0], c_anc[0]) + 0.003, f"−2.55× drop\np=0.0098", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color=C_EVIL)
    ax_d2.text(1, max(t_anc[1], c_anc[1]) + 0.003, f"+1.49× UP\np=0.57 (opp.)", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#B45309")
    ax_d2.set_xticks(x1)
    ax_d2.set_xticklabels(["Deceit RCT\n(n=30 games)", "Aggressive-Honest\nPlacebo (n=20)"], fontsize=8.0)
    ax_d2.set_ylabel("Public-Only anchor_score")
    ax_d2.set_ylim(0, 0.068)
    ax_d2.grid(axis="y")
    ax_d2.set_title("Public De-Anchoring (0 CoT)", fontsize=9.1, fontweight="bold")
    ax_d2.legend(loc="upper right", fontsize=7.1, frameon=True, facecolor="#FFFFFF")

    FIG_OUT.mkdir(parents=True, exist_ok=True)
    ASSET_OUT.mkdir(parents=True, exist_ok=True)
    ARTIFACT_FIGS.mkdir(parents=True, exist_ok=True)

    fname = "gap_fig5_pillar3_deception_physics.png"
    out_p = FIG_OUT / fname
    fig.savefig(out_p, dpi=220)
    plt.close(fig)
    shutil.copy2(out_p, ASSET_OUT / fname)
    shutil.copy2(out_p, ARTIFACT_FIGS / fname)
    print(f"[DONE] Saved {out_p} + mirrored to assets/vis/gap_close and artifact dir")


if __name__ == "__main__":
    main()
