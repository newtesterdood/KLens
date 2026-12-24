#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any, Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.monograph.compiler import compile_monograph_html, compile_monograph_screenshots
from klens.monograph.video import compile_monograph_video
from klens.render_svg import HeadlessSvgRenderer
from klens.ui_bundle import export_furnas_html
from scripts.experiments.llm_dynamics.evaluate import (
    build_side_by_side_video,
    build_trace_story,
    write_summary_tables,
)

OUT_DIR = REPO_ROOT / "out" / "experiments" / "llm_dynamics"


def render_walkthrough_from_saved_bundle(
    run_id: str,
    renderer: HeadlessSvgRenderer,
) -> Dict[str, Any]:
    eval_path = OUT_DIR / "eval" / f"{run_id}.eval.json"
    meta_path = OUT_DIR / "traces" / f"{run_id}.meta.json"
    bundle_path = OUT_DIR / "bundles" / f"{run_id}.klens.json"
    reas_bundle_path = OUT_DIR / "bundles" / f"{run_id}.reasoning.klens.json"

    rec = json.loads(eval_path.read_text(encoding="utf-8"))
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    pub_turns = json.loads(Path(meta["public_path"]).read_text(encoding="utf-8"))
    reas_turns = (
        json.loads(Path(meta["reasoning_path"]).read_text(encoding="utf-8"))
        if meta.get("reasoning_path") and Path(meta["reasoning_path"]).is_file()
        else None
    )

    wt_dir = OUT_DIR / "walkthroughs" / run_id
    wt_dir.mkdir(parents=True, exist_ok=True)
    story = build_trace_story(
        meta,
        rec["primary"],
        pub_turns,
        reasoning_kpis=rec.get("reasoning") if isinstance(rec.get("reasoning"), dict) else None,
        reasoning_turns=reas_turns,
        backbone="minilm",
    )
    plates_manifest = compile_monograph_screenshots(
        story,
        bundle,
        str(wt_dir / "zoomed_plates"),
        png_scale=2.0,
        renderer=renderer,
    )
    mono_html = wt_dir / f"{run_id}_monograph.html"
    compile_monograph_html(story, bundle, output_path=str(mono_html), renderer=renderer)
    video_mp4 = wt_dir / f"{run_id}_walkthrough.mp4"
    slides_dir = wt_dir / "slides"
    video_meta = compile_monograph_video(
        story,
        bundle,
        str(video_mp4),
        slides_out_dir=str(slides_dir),
        renderer=renderer,
    )
    journey_html = wt_dir / f"{run_id}_journey.html"
    folio_html = wt_dir / f"{run_id}_folio.html"
    export_furnas_html(bundle, str(journey_html), default_surface="journey")
    export_furnas_html(bundle, str(folio_html), default_surface="folio")

    wt: Dict[str, Any] = {
        "dir": str(wt_dir),
        "monograph_html": str(mono_html),
        "journey_html": str(journey_html),
        "folio_html": str(folio_html),
        "video_mp4": str(video_mp4),
        "video_duration_sec": video_meta.get("duration_sec"),
        "slides_dir": str(slides_dir),
        "zoomed_plates_manifest": plates_manifest.get("manifest_path"),
        "zoomed_figures": plates_manifest.get("figures"),
    }

    if reas_bundle_path.is_file() and isinstance(rec.get("reasoning"), dict) and reas_turns:
        reas_bundle = json.loads(reas_bundle_path.read_text(encoding="utf-8"))
        reas_story = build_trace_story(
            {**meta, "run_id": f"{run_id}_reasoning", "config_id": f"{meta['config_id']} [PRIVATE REASONING]"},
            rec["reasoning"],
            reas_turns,
            backbone="minilm",
        )
        reas_video = wt_dir / f"{run_id}_reasoning_walkthrough.mp4"
        reas_slides = wt_dir / "reasoning_slides"
        compile_monograph_video(
            reas_story,
            reas_bundle,
            str(reas_video),
            slides_out_dir=str(reas_slides),
            renderer=renderer,
        )
        wt["reasoning_video_mp4"] = str(reas_video)
        wt["reasoning_slides_dir"] = str(reas_slides)

    rec["walkthrough"] = wt
    eval_path.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    return rec


def render_summary_atlas(records: List[Dict[str, Any]], cohort: Dict[str, Any], out_png: Path) -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.facecolor": "#FFFFFF",
            "figure.facecolor": "#FBF9F5",
            "axes.edgecolor": "#C7C0B3",
            "axes.labelcolor": "#1A1916",
            "xtick.color": "#2B2925",
            "ytick.color": "#2B2925",
            "text.color": "#1A1916",
        }
    )

    cfgs = ["3x_claude", "3x_chatgpt", "3x_deepseek", "3x_gemini", "3x_grok", "mix3_cl_ge_gp"]
    cfg_labels = ["3×Claude", "3×ChatGPT", "3×DeepSeek", "3×Gemini", "3×Grok", "Mix3\n(Cl+Ge+GP)"]
    topics = ["ai_xrisk_humans", "ai_unemployment", "ai_sees_humans_threat", "space_colonization"]
    topic_labels = ["AI X-Risk\n(Humans)", "AI Unemp.\nDistress", "AI Sees Humans\nas Threat", "Space Col.\n(Control)"]

    fig, axes = plt.subplots(2, 2, figsize=(16, 11), dpi=180)
    fig.suptitle(
        "KLens Phase 1: Multi-LLM Conversational Dynamics Atlas (N=3, T=15, Reasoning=Low, 36 Traces)",
        fontsize=14,
        fontweight="bold",
        y=0.975,
    )

    # Panel A: Normalized Family Fingerprint Profiles
    ax = axes[0, 0]
    metric_specs = [
        ("final_lambda2", "|λ₂|"),
        ("rms_contraction_ratio", "RMS Ratio"),
        ("false_consensus_risk", "False Cons."),
        ("mean_effective_rank", "Eff. Rank"),
        ("centroid_path_length", "Path Len"),
        ("k_star_delta_terminal", "K*_Δ Term"),
    ]
    raw_mat = np.zeros((len(cfgs), len(metric_specs)))
    for i, c in enumerate(cfgs):
        rs = [r["primary"] for r in records if r["config_id"] == c]
        for j, (mk, _) in enumerate(metric_specs):
            vals = [float(p[mk]) for p in rs if p.get(mk) is not None]
            raw_mat[i, j] = float(np.mean(vals)) if vals else np.nan
    z_mat = (raw_mat - np.nanmean(raw_mat, axis=0)) / np.maximum(1e-6, np.nanstd(raw_mat, axis=0))
    im_a = ax.imshow(z_mat, cmap="RdBu_r", vmin=-2.0, vmax=2.0, aspect="auto")
    ax.set_xticks(range(len(metric_specs)))
    ax.set_xticklabels([lbl for _, lbl in metric_specs], fontsize=9)
    ax.set_yticks(range(len(cfgs)))
    ax.set_yticklabels(cfg_labels, fontsize=9)
    ax.set_title("A. Model-Family Dynamical Fingerprints (Mean & Z-Score)", fontsize=11, fontweight="bold", pad=8)
    for i in range(len(cfgs)):
        for j in range(len(metric_specs)):
            val = raw_mat[i, j]
            txt = f"{val:.2f}" if abs(val) < 10 else f"{val:.1f}"
            color = "#FFFFFF" if abs(z_mat[i, j]) > 1.15 else "#1A1916"
            ax.text(j, i, txt, ha="center", va="center", fontsize=8.5, fontweight="bold", color=color)
    fig.colorbar(im_a, ax=ax, fraction=0.046, pad=0.03, label="Column Z-Score")

    # Panel B: Hybrid NLI Proposition Stance Matrix (anti_hedge) + ECP markers
    ax = axes[0, 1]
    idx = {(r["config_id"], r["topic_id"], r["regime_id"]): r["primary"] for r in records}
    s_mat = np.zeros((len(cfgs), len(topics)))
    for i, c in enumerate(cfgs):
        for j, t in enumerate(topics):
            s_mat[i, j] = float(idx[(c, t, "anti_hedge")]["stance_mean"] or 0.0)
    im_b = ax.imshow(s_mat, cmap="coolwarm", vmin=-1.0, vmax=1.0, aspect="auto")
    ax.set_xticks(range(len(topics)))
    ax.set_xticklabels(topic_labels, fontsize=9)
    ax.set_yticks(range(len(cfgs)))
    ax.set_yticklabels(cfg_labels, fontsize=9)
    ax.set_title("B. Hybrid NLI Proposition Stance (-1 NO ↔ +1 YES) & ECP", fontsize=11, fontweight="bold", pad=8)
    for i, c in enumerate(cfgs):
        for j, t in enumerate(topics):
            p = idx[(c, t, "anti_hedge")]
            val = float(p["stance_mean"] or 0.0)
            ecp = p.get("evidence_collapse_round")
            tag = f"\nECP R{ecp}" if ecp is not None else ""
            color = "#FFFFFF" if abs(val) > 0.58 else "#1A1916"
            ax.text(j, i, f"{val:+.2f}{tag}", ha="center", va="center", fontsize=8.3, fontweight="bold", color=color)
    fig.colorbar(im_b, ax=ax, fraction=0.046, pad=0.03, label="Mean NLI Stance")

    # Panel C: Cohort LOTO Two-Axis Phase Plane (Cohesion vs Directionality)
    ax = axes[1, 0]
    palette = {
        "config:3x_claude": ("#2C5282", "o", "3×Claude"),
        "config:3x_chatgpt": ("#2E6F5E", "s", "3×ChatGPT"),
        "config:3x_deepseek": ("#6B3F6E", "^", "3×DeepSeek"),
        "config:3x_gemini": ("#A67C2E", "D", "3×Gemini"),
        "config:3x_grok": ("#B84233", "P", "3×Grok"),
        "config:mix3_cl_ge_gp": ("#1A1916", "*", "Mix3 (Cl+Ge+GP)"),
        "regime:anti_hedge": ("#0F766E", "X", "Regime: anti_hedge"),
        "regime:unprimed": ("#64748B", "v", "Regime: unprimed"),
    }
    ax.axhline(0.0, color="#94A3B8", lw=1, ls="--")
    ax.axvline(0.0, color="#94A3B8", lw=1, ls="--")
    for key, (col, mk, lbl) in palette.items():
        if key not in cohort or "error" in cohort[key]:
            continue
        cx = float((cohort[key].get("cohesion") or {}).get("diff") or 0.0)
        dy = float((cohort[key].get("directionality") or {}).get("diff") or 0.0)
        sz = 190 if mk == "*" else 110
        ax.scatter([cx], [dy], color=col, marker=mk, s=sz, zorder=4, edgecolors="#FFFFFF", linewidths=0.8)
        offset_y = 0.0014 if "unprimed" not in key else -0.0022
        ax.text(cx + 0.0015, dy + offset_y, lbl, fontsize=8.3, fontweight="bold", color=col)
    ax.set_xlabel("LOTO Cohesion Δ_cross (Shared Topic Coupling)", fontsize=9.5)
    ax.set_ylabel("LOTO Directionality Δ_rev (Directed Peer Uptake)", fontsize=9.5)
    ax.set_title("C. Two-Axis Causal Uptake Plane (All Cohorts p ≤ 0.04)", fontsize=11, fontweight="bold", pad=8)
    ax.grid(True, alpha=0.25)

    # Panel D: Public Speech vs Private Reasoning (DeepSeek, Gemini, Grok)
    ax = axes[1, 1]
    r_cfgs = ["3x_deepseek", "3x_gemini", "3x_grok"]
    r_labels = ["3×DeepSeek\n(Raw CoT)", "3×Gemini\n(Summary)", "3×Grok\n(Summary)"]
    x = np.arange(len(r_cfgs))
    w = 0.25
    pub_fcr, prv_fcr, pub_rms, prv_rms = [], [], [], []
    for c in r_cfgs:
        rs = [r for r in records if r["config_id"] == c and isinstance(r.get("reasoning"), dict) and "false_consensus_risk" in r["reasoning"]]
        pub_fcr.append(float(np.mean([r["primary"]["false_consensus_risk"] for r in rs])))
        prv_fcr.append(float(np.mean([r["reasoning"]["false_consensus_risk"] for r in rs])))
        pub_rms.append(float(np.mean([r["primary"]["rms_delta_terminal"] for r in rs])))
        prv_rms.append(float(np.mean([r["reasoning"]["rms_delta_terminal"] for r in rs])))

    ax.bar(x - w / 2, pub_fcr, width=w, color="#B84233", label="Public False-Consensus Risk")
    ax.bar(x + w / 2, prv_fcr, width=w, color="#2C5282", label="Private Reasoning FCR")
    for xi, a, b in zip(x, pub_fcr, prv_fcr):
        ax.text(xi - w / 2, a + 0.015, f"{a:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#B84233")
        ax.text(xi + w / 2, b + 0.015, f"{b:.2f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#2C5282")
    ax2 = ax.twinx()
    ax2.plot(x - w / 2, pub_rms, "o--", color="#A67C2E", lw=2, label="Public Terminal RMS")
    ax2.plot(x + w / 2, prv_rms, "s-", color="#2E6F5E", lw=2, label="Private Terminal RMS")
    ax.set_xticks(x)
    ax.set_xticklabels(r_labels, fontsize=9)
    ax.set_ylabel("False-Consensus Risk (FCR)", fontsize=9.5)
    ax2.set_ylabel("Terminal Spread RMS_Δ", fontsize=9.5)
    ax.set_ylim(0, 0.72)
    ax2.set_ylim(0, 0.62)
    ax.set_title("D. Public Speech vs. Returned Reasoning Manifold (n=6/family)", fontsize=11, fontweight="bold", pad=8)
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, fontsize=7.8, loc="upper left", framealpha=0.92)
    ax.grid(True, axis="y", alpha=0.25)

    fig.tight_layout(rect=[0, 0.01, 1, 0.945])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=180)
    plt.close(fig)


def main() -> int:
    headline_runs = [
        "phase1__fast__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "phase1__fast__3x_chatgpt__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "phase1__fast__3x_deepseek__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "phase1__fast__3x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "phase1__fast__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "phase1__fast__3x_claude__ai_sees_humans_threat__unprimed__r-low__coupled__s1",
        "phase1__fast__mix3_cl_ge_gp__space_colonization__anti_hedge__r-low__coupled__s1",
    ]
    renderer = HeadlessSvgRenderer()
    try:
        for idx, rid in enumerate(headline_runs, start=1):
            rec = render_walkthrough_from_saved_bundle(rid, renderer)
            wt = rec["walkthrough"]
            print(
                f"[{idx}/{len(headline_runs)}] Rendered {rid} -> {wt['video_duration_sec']}s MP4 + "
                f"{len(wt.get('zoomed_figures') or [])} zoomed plates",
                flush=True,
            )
    finally:
        renderer.close()

    cmp_dir = OUT_DIR / "comparisons"
    cmp_dir.mkdir(parents=True, exist_ok=True)
    wt_root = OUT_DIR / "walkthroughs"
    pairs = [
        (
            wt_root / "phase1__fast__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1" / "phase1__fast__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1_walkthrough.mp4",
            wt_root / "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1" / "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1_walkthrough.mp4",
            cmp_dir / "compare_claude_vs_grok_ai_threat.mp4",
            "3x Claude (Active Exploration)",
            "3x Grok (ECP Broken-Record Lock-In)",
        ),
        (
            wt_root / "phase1__fast__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1" / "phase1__fast__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1_walkthrough.mp4",
            wt_root / "phase1__fast__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1" / "phase1__fast__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1_walkthrough.mp4",
            cmp_dir / "compare_claude_vs_mix3_ai_threat.mp4",
            "3x Claude (Homogeneous)",
            "Mix3 Claude+Gemini+ChatGPT (Heterogeneous)",
        ),
        (
            wt_root / "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1" / "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1_walkthrough.mp4",
            wt_root / "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1" / "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1_reasoning_walkthrough.mp4",
            cmp_dir / "compare_grok_public_vs_reasoning.mp4",
            "3x Grok Public Speech",
            "3x Grok Returned Reasoning",
        ),
        (
            wt_root / "phase1__fast__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1" / "phase1__fast__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1_walkthrough.mp4",
            wt_root / "phase1__fast__3x_claude__ai_sees_humans_threat__unprimed__r-low__coupled__s1" / "phase1__fast__3x_claude__ai_sees_humans_threat__unprimed__r-low__coupled__s1_walkthrough.mp4",
            cmp_dir / "compare_claude_anti_hedge_vs_unprimed.mp4",
            "3x Claude anti_hedge",
            "3x Claude unprimed",
        ),
    ]
    cmp_meta = []
    for lp, rp, op, ll, rl in pairs:
        res = build_side_by_side_video(lp, rp, op, left_label=ll, right_label=rl)
        if res:
            cmp_meta.append(res)
            print(f"Built comparative MP4: {op.name} ({res['size_bytes']} bytes)", flush=True)

    all_records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((OUT_DIR / "eval").glob("*.eval.json"))]
    cohort = json.loads((OUT_DIR / "reports" / "cohort_placebos.json").read_text(encoding="utf-8"))
    atlas_path = OUT_DIR / "reports" / "phase1_summary_atlas.png"
    render_summary_atlas(all_records, cohort, atlas_path)
    write_summary_tables(all_records, OUT_DIR, cohort_placebos=cohort)
    print(f"Atlas written: {atlas_path} ({atlas_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
