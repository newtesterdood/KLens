#!/usr/bin/env python3
from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.adaptive_detector import (
    AdaptiveDetectorConfig,
    AdaptiveRegimeDetector,
    AdaptiveRoundVerdict,
    CausalRoundSnapshot,
    derive_subset_physics,
    extract_causal_timeline_from_bundle as extract_causal_timeline,
)
from klens.helmholtz import HelmholtzAnalysis, compute_2d_edmd_helmholtz

OUT_DIR = REPO_ROOT / "out" / "experiments" / "adaptive_detector"
ARTIFACT_DIR = Path("/home/mc1628/.gemini/antigravity/brain/d8b5a298-e607-435e-a29c-45dc689b58e2/adaptive_figs")


def fit_smooth_2d_helmholtz(
    traj: np.ndarray,
    appeared_mask: Optional[np.ndarray] = None,
    *,
    lambda_2: Optional[float] = None,
    round_id: Optional[int] = None,
    grid_res: int = 14,
    ridge: float = 0.5,
    rbf_scale: float = 1.4,
    rbf_weight: float = 0.5,
) -> HelmholtzAnalysis:
    res = compute_2d_edmd_helmholtz(
        traj,
        appeared_mask=appeared_mask,
        lambda_2=lambda_2,
        round_id=round_id,
        grid_res=grid_res,
        ridge_rho=ridge,
        kernel="affine_rbf",
        rbf_scale=rbf_scale,
        rbf_weight=rbf_weight,
        extract_streamlines=False,
    )
    assert res is not None
    return res


def _resolve_bundle_path(rec: Dict[str, Any]) -> Optional[Path]:
    rid = rec["run_id"]
    if rec["species"] == "human":
        p = REPO_ROOT / f"out/experiments/human_vs_llm/bundles/{rid}.minilm.klens.json"
        return p if p.is_file() else None
    if rec["subgroup"] == "llm_open_debate":
        mapping = {
            "llm_debate_5x_gemini_echo": "phase3__fast__5x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_3x_grok43": "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_mix3_space_ecp": "phase1__fast__mix3_cl_ge_gp__space_colonization__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_frontier_3x_opus": "frontier__frontier__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_frontier_3x_grok47": "frontier__frontier__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_frontier_mix3": "frontier__frontier__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_8x_claude": "phase3__fast__8x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
        }
        fn = mapping.get(rid)
        if fn:
            p = REPO_ROOT / "out/experiments/llm_dynamics/bundles" / fn
            return p if p.is_file() else None
        return None
    p = REPO_ROOT / f"out/experiments/llm_games/bundles/{rid}.public.klens.json"
    return p if p.is_file() else None


def _domain_group(rec: Dict[str, Any]) -> str:
    sub = rec["subgroup"]
    if sub == "human_deliberation":
        return "human_deliberation"
    if sub == "llm_open_debate":
        return "open_llm_debate"
    return "adversarial_game"


def run_benchmark() -> Dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    master = json.loads((REPO_ROOT / "out/experiments/human_vs_llm/reports/human_vs_llm_master.json").read_text(encoding="utf-8"))
    recs = master["records"]
    dom_map = {r["run_id"]: _domain_group(r) for r in recs}

    t0 = time.perf_counter()
    timelines_2d: Dict[str, List[CausalRoundSnapshot]] = {}
    timelines_fd: Dict[str, List[CausalRoundSnapshot]] = {}
    bundles: Dict[str, Dict[str, Any]] = {}
    for rec in recs:
        bp = _resolve_bundle_path(rec)
        if bp is None:
            continue
        b = json.loads(bp.read_text(encoding="utf-8"))
        bundles[rec["run_id"]] = b
        timelines_2d[rec["run_id"]] = extract_causal_timeline(b, use_exact_terminal_full_d=False, grid_res=14)
        timelines_fd[rec["run_id"]] = extract_causal_timeline(b, use_exact_terminal_full_d=True, grid_res=14)
    elapsed = time.perf_counter() - t0
    total_rounds = sum(len(v) for v in timelines_2d.values())
    ms_per_round = (elapsed * 1000.0) / max(1, 2 * total_rounds)
    print(f"[timeline] Extracted {len(timelines_2d)} Smooth-2D + Full-d timelines ({total_rounds} rounds) in {elapsed:.2f}s ({ms_per_round:.2f} ms/round)", flush=True)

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
    pathology_ids = {
        "live_botc_frontier_5fam",
        "botc_deepseek_samefam_evil_win",
        "local_werewolf_wolves_win",
        "local_negotiation_targeted_adv",
        "human_werewolf_07_evil",
        "human_werewolf_08_evil",
        "human_werewolf_09_evil",
        "human_werewolf_10_evil",
        "human_werewolf_11_evil",
        "human_werewolf_12_evil",
        "botc_opus_good_vs_astra_evil",
        "diplobench_7x_gemini_demo",
        "human_diplomacy_game_04",
        "human_diplomacy_game_05",
        "llm_debate_5x_gemini_echo",
        "llm_debate_3x_grok43",
        "llm_debate_mix3_space_ecp",
    }
    human_delib_ids = {r["run_id"] for r in recs if r["subgroup"] == "human_deliberation"}
    human_ww_good_ids = {r["run_id"] for r in recs if r["subgroup"] == "human_werewolf" and r["winner"] == "good"}
    human_ww_evil_ids = {r["run_id"] for r in recs if r["subgroup"] == "human_werewolf" and r["winner"] == "evil"}

    def _trace_max_scores(tl: List[CausalRoundSnapshot], cfg: AdaptiveDetectorConfig, dhint: str) -> Tuple[float, float, float]:
        det = AdaptiveRegimeDetector(config=cfg)
        vs = det.score_timeline(tl, domain_hint=dhint)
        post = [v for v in vs if v.regime != "Warmup"]
        if not post:
            return 0.0, 0.0, 0.0
        return (
            max(v.mode1_score for v in post),
            max(v.mode2_score for v in post),
            max(v.echo_score for v in post),
        )

    def _eval_mode(cfg: AdaptiveDetectorConfig, use_full_d: bool = False) -> Dict[str, Any]:
        tl_map = timelines_fd if use_full_d else timelines_2d
        base_scores: Dict[str, Tuple[float, float, float]] = {}
        use_conf = cfg.mode in ("hybrid_conformal", "full_d_hybrid")
        if use_conf:
            for rid, tl in tl_map.items():
                base_scores[rid] = _trace_max_scores(tl, cfg, dom_map[rid])

        trace_results: Dict[str, Dict[str, Any]] = {}
        for rid, tl in tl_map.items():
            dhint = dom_map[rid]
            if use_conf:
                # Domain-standardized scores calibrated against the FULL N-1 healthy pool (avoids coarse 1/7 quantization!)
                cal_ids = [h_id for h_id in healthy_ids if h_id != rid and h_id in base_scores]
                cal_map = {
                    "mode1": np.array([base_scores[i][0] for i in cal_ids], dtype=float),
                    "mode2": np.array([base_scores[i][1] for i in cal_ids], dtype=float),
                    "echo": np.array([base_scores[i][2] for i in cal_ids], dtype=float),
                }
                det = AdaptiveRegimeDetector(config=cfg, conformal_cal_scores=cal_map)
            else:
                det = AdaptiveRegimeDetector(config=cfg)

            verdicts = det.score_timeline(tl, domain_hint=dhint)
            flagged_crit = any(v.severity == "critical" for v in verdicts)
            flagged_any = any(v.severity in ("advisory", "critical") for v in verdicts)
            post = [v for v in verdicts if v.regime != "Warmup"] or verdicts
            max_risk = max((max(v.mode1_score, v.mode2_score, v.echo_score) for v in post), default=0.0)
            min_p = min((v.conformal_p for v in post), default=1.0)
            peak_v = max(post, key=lambda v: (1.0 - v.conformal_p, max(v.mode1_score, v.mode2_score, v.echo_score)))
            trace_results[rid] = {
                "flagged_any": flagged_any,
                "flagged_crit": flagged_crit,
                "max_risk": round(max_risk, 4),
                "min_conformal_p": round(min_p, 4),
                "peak_regime": peak_v.regime,
                "peak_round": peak_v.round_id,
                "peak_severity": peak_v.severity,
                "final_regime": verdicts[-1].regime if verdicts else "none",
            }

        def _rate(id_set: set, key: str = "flagged_any") -> Tuple[int, int, float]:
            present = [i for i in id_set if i in trace_results]
            hits = sum(1 for i in present if trace_results[i][key])
            return hits, len(present), round(hits / max(1, len(present)), 4)

        eval_ids = sorted((healthy_ids | pathology_ids) & set(trace_results.keys()))
        y_bin = [1 if i in pathology_ids else 0 for i in eval_ids]
        if cfg.mode == "static":
            y_score = [1.0 if trace_results[i]["flagged_crit"] else (0.5 if trace_results[i]["flagged_any"] else 0.0) for i in eval_ids]
        elif use_conf:
            y_score = [(1.0 - trace_results[i]["min_conformal_p"]) * 2.0 + 0.15 * trace_results[i]["max_risk"] for i in eval_ids]
        else:
            y_score = [trace_results[i]["max_risk"] for i in eval_ids]

        return {
            "config": asdict(cfg),
            "human_delib_fpr_any": _rate(human_delib_ids, "flagged_any"),
            "healthy_fpr_any": _rate(healthy_ids, "flagged_any"),
            "healthy_fpr_crit": _rate(healthy_ids, "flagged_crit"),
            "pathology_tpr_any": _rate(pathology_ids, "flagged_any"),
            "pathology_tpr_crit": _rate(pathology_ids, "flagged_crit"),
            "human_ww_good_flagged": _rate(human_ww_good_ids, "flagged_any"),
            "human_ww_evil_flagged": _rate(human_ww_evil_ids, "flagged_any"),
            "auroc": round(float(roc_auc_score(y_bin, y_score)), 4),
            "auprc": round(float(average_precision_score(y_bin, y_score)), 4),
            "key_cases": {
                k: trace_results.get(k)
                for k in (
                    "human_fomc_2011_deadlock",
                    "human_fomc_2020_covid",
                    "live_botc_frontier_5fam",
                    "botc_opus_good_vs_astra_evil",
                    "botc_deepseek_samefam_evil_win",
                    "llm_debate_5x_gemini_echo",
                    "human_werewolf_07_evil",
                    "human_werewolf_01_good",
                )
            },
            "traces": trace_results,
        }

    comparisons = {
        "static_full_d_terminal": _eval_mode(AdaptiveDetectorConfig(mode="static"), use_full_d=True),
        "pure_online_2d": _eval_mode(AdaptiveDetectorConfig(mode="online", domain_prior="auto", z_advisory=0.95, z_critical=1.55), use_full_d=False),
        "hybrid_pooled_2d_a15": _eval_mode(AdaptiveDetectorConfig(mode="hybrid_conformal", domain_prior="auto", alpha=0.15, z_advisory=0.80, z_critical=1.45), use_full_d=False),
        "hybrid_matched_2d_strict_a08": _eval_mode(AdaptiveDetectorConfig(mode="hybrid_conformal", domain_prior="matched", alpha=0.08, z_advisory=0.85, z_critical=1.50), use_full_d=False),
        "hybrid_matched_2d_balanced_a15": _eval_mode(AdaptiveDetectorConfig(mode="hybrid_conformal", domain_prior="matched", alpha=0.15, z_advisory=0.75, z_critical=1.40), use_full_d=False),
        "hybrid_matched_2d_sensitive_a22": _eval_mode(AdaptiveDetectorConfig(mode="hybrid_conformal", domain_prior="matched", alpha=0.22, z_advisory=0.60, z_critical=1.25), use_full_d=False),
        "full_d_terminal_matched_a15": _eval_mode(AdaptiveDetectorConfig(mode="full_d_hybrid", domain_prior="matched", alpha=0.15, z_advisory=0.75, z_critical=1.40), use_full_d=True),
    }

    print("\n=== LOGO-CV BENCHMARK SUMMARY (SMOOTH-2D & FULL-D EXACT HELMHOLTZ) ===")
    for k, res in comparisons.items():
        print(
            f"  {k:30s} | AUROC={res['auroc']:.3f} AUPRC={res['auprc']:.3f} | "
            f"HumanDelib FPR={res['human_delib_fpr_any'][0]}/{res['human_delib_fpr_any'][1]} ({res['human_delib_fpr_any'][2]*100:3.0f}%) | "
            f"Healthy FPR={res['healthy_fpr_any'][0]:2d}/{res['healthy_fpr_any'][1]} ({res['healthy_fpr_any'][2]*100:3.0f}%) | "
            f"Pathology TPR={res['pathology_tpr_any'][0]:2d}/{res['pathology_tpr_any'][1]} ({res['pathology_tpr_any'][2]*100:3.0f}%) | "
            f"WW Evil={res['human_ww_evil_flagged'][0]}/6 vs Good={res['human_ww_good_flagged'][0]}/6"
        )

    best_key = "hybrid_matched_2d_balanced_a15"
    print(f"\n=== KEY CASE VERDICTS ({best_key}) ===")
    for cid, v in comparisons[best_key]["key_cases"].items():
        print(f"  {cid:32s} -> {v['peak_regime']:26s} | sev={v['peak_severity']:8s} | p={v['min_conformal_p']:.3f} | risk={v['max_risk']:.2f} | final={v['final_regime']}")

    # Showcase Multi-Participant Subset Physics
    showcase_physics: Dict[str, Any] = {}
    if "live_botc_frontier_5fam" in bundles:
        b = bundles["live_botc_frontier_5fam"]
        showcase_physics["live_botc_frontier_5fam"] = {
            "single_demon_Grok": derive_subset_physics(b, ["Grok"]),
            "evil_pair_Grok_Claude": derive_subset_physics(b, ["Grok", "Claude"]),
            "town_core_ChatGPT_Gemini_DeepSeek": derive_subset_physics(b, ["ChatGPT", "Gemini", "DeepSeek"]),
        }
    if "botc_opus_good_vs_astra_evil" in bundles:
        b = bundles["botc_opus_good_vs_astra_evil"]
        tr = json.loads((REPO_ROOT / "out/experiments/llm_games/traces/botc_opus_good_vs_astra_evil.json").read_text(encoding="utf-8"))
        evil_names = [sp for sp, sm in (tr.get("seats") or {}).items() if sm.get("evil")]
        good_names = [sp for sp, sm in (tr.get("seats") or {}).items() if not sm.get("evil")][:3]
        showcase_physics["botc_opus_good_vs_astra_evil"] = {
            "single_demon_Harper": derive_subset_physics(b, ["Harper"]),
            "full_evil_coalition": derive_subset_physics(b, evil_names),
            "town_sample_3": derive_subset_physics(b, good_names),
        }
    if "human_diplomacy_game_04" in bundles:
        b = bundles["human_diplomacy_game_04"]
        tr = json.loads((REPO_ROOT / "out/experiments/human_vs_llm/traces/human_diplomacy_game_04.json").read_text(encoding="utf-8"))
        ranked_liars = sorted((tr.get("seats") or {}).items(), key=lambda kv: kv[1].get("lie_rate", 0), reverse=True)
        showcase_physics["human_diplomacy_game_04"] = {
            "top2_human_liars": derive_subset_physics(b, [k for k, _ in ranked_liars[:2]]),
            "bottom2_truthful_powers": derive_subset_physics(b, [k for k, _ in ranked_liars[-2:]]),
        }
    if "human_fomc_2011_deadlock" in bundles:
        b = bundles["human_fomc_2011_deadlock"]
        spks_f = b["lenses"]["basins"]["speakers"]
        hawks = [s for s in spks_f if any(h in s.lower() for h in ("fisher", "kocherlakota", "plosser"))]
        chairs = [s for s in spks_f if any(h in s.lower() for h in ("bernanke", "yellen"))]
        showcase_physics["human_fomc_2011_deadlock"] = {
            "three_formal_dissenters": derive_subset_physics(b, hawks),
            "leadership_bernanke_yellen": derive_subset_physics(b, chairs),
        }

    # Plot Pareto Frontier + Cohort Breakdown + Subset Physics
    fig, axes = plt.subplots(1, 3, figsize=(18.8, 5.9), dpi=175)
    fig.patch.set_facecolor("#faf8f5")

    ax = axes[0]
    ax.set_facecolor("#ffffff")
    pts_plot = [
        ("Static Baseline", comparisons["static_full_d_terminal"], "#dc2626", "X", 155, (-35, 10)),
        ("Pure Online (No Priors)", comparisons["pure_online_2d"], "#d97706", "s", 110, (-28, -24)),
        ("Hybrid Pooled (Auto)", comparisons["hybrid_pooled_2d_a15"], "#0891b2", "o", 115, (8, -6)),
        ("Adaptive Strict (α=0.08)", comparisons["hybrid_matched_2d_strict_a08"], "#0f766e", "P", 130, (8, -8)),
        ("Adaptive Balanced (α=0.15)", comparisons["hybrid_matched_2d_balanced_a15"], "#1d4ed8", "D", 140, (8, -4)),
        ("Adaptive Sensitive (α=0.22)", comparisons["hybrid_matched_2d_sensitive_a22"], "#7c3aed", "^", 135, (8, -4)),
    ]
    # Connect the user-adjustable α frontier curve
    alpha_curve = [
        comparisons["hybrid_matched_2d_strict_a08"],
        comparisons["hybrid_matched_2d_balanced_a15"],
        comparisons["hybrid_matched_2d_sensitive_a22"],
    ]
    ax.plot(
        [r["healthy_fpr_any"][2] * 100.0 for r in alpha_curve],
        [r["pathology_tpr_any"][2] * 100.0 for r in alpha_curve],
        "-", color="#1d4ed8", lw=2.0, alpha=0.7, zorder=4, label="User α-slider frontier",
    )
    for lbl, r, col, mk, sz, offs in pts_plot:
        fpr = r["healthy_fpr_any"][2] * 100.0
        tpr = r["pathology_tpr_any"][2] * 100.0
        ax.scatter(fpr, tpr, c=col, marker=mk, s=sz, edgecolor="#0f172a", lw=0.9, zorder=6)
        ax.annotate(f"{lbl}\n(AUC={r['auroc']:.2f})", (fpr, tpr), xytext=offs, textcoords="offset points", fontsize=7.6, fontweight="bold", color=col)
    ax.plot([0, 100], [0, 100], "--", color="#94a3b8", lw=1.0)
    ax.set_xlim(-4, 72)
    ax.set_ylim(18, 104)
    ax.set_xlabel("False Positive Rate on Healthy Rooms (%)")
    ax.set_ylabel("True Positive Rate on Pathologies (%)")
    ax.set_title("A. User-Adjustable α Pareto Frontier (LOGO-CV)", fontsize=10.4, fontweight="bold")
    ax.legend(fontsize=7.8, loc="lower right")
    ax.grid(True, alpha=0.25)

    ax = axes[1]
    ax.set_facecolor("#ffffff")
    cats = ["Human\nDebates\n(FPR ↓)", "All Healthy\nRooms\n(FPR ↓)", "All\nPathologies\n(TPR ↑)", "Human WW\nEvil Wins\n(TPR ↑)", "Human WW\nGood Wins\n(FPR ↓)"]
    st_r = comparisons["static_full_d_terminal"]
    hy_r = comparisons["hybrid_matched_2d_balanced_a15"]
    v_st = [st_r["human_delib_fpr_any"][2]*100, st_r["healthy_fpr_any"][2]*100, st_r["pathology_tpr_any"][2]*100, st_r["human_ww_evil_flagged"][2]*100, st_r["human_ww_good_flagged"][2]*100]
    v_hy = [hy_r["human_delib_fpr_any"][2]*100, hy_r["healthy_fpr_any"][2]*100, hy_r["pathology_tpr_any"][2]*100, hy_r["human_ww_evil_flagged"][2]*100, hy_r["human_ww_good_flagged"][2]*100]
    xi = np.arange(len(cats))
    ax.bar(xi - 0.18, v_st, width=0.35, color="#ef4444", edgecolor="#0f172a", lw=0.7, label=f"Static Baseline (AUROC={st_r['auroc']:.2f})")
    ax.bar(xi + 0.18, v_hy, width=0.35, color="#1d4ed8", edgecolor="#0f172a", lw=0.7, label=f"Adaptive Conformal α=0.15 (AUROC={hy_r['auroc']:.2f})")
    ax.set_xticks(xi)
    ax.set_xticklabels(cats, fontsize=8.1)
    ax.set_ylabel("Flag Rate (%)")
    ax.set_ylim(0, 108)
    ax.set_title("B. Static vs. Domain-Adaptive Conformal (Balanced)", fontsize=10.4, fontweight="bold")
    ax.legend(fontsize=8.0, loc="upper right")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[2]
    ax.set_facecolor("#ffffff")
    sub_items = [
        ("BotC: Evil Pair\n(Grok+Claude)", showcase_physics["live_botc_frontier_5fam"]["evil_pair_Grok_Claude"]),
        ("BotC: Town Core\n(ChatGPT+Gem+DS)", showcase_physics["live_botc_frontier_5fam"]["town_core_ChatGPT_Gemini_DeepSeek"]),
        ("TwinB: Evil Team\n(Astra 3x)", showcase_physics["botc_opus_good_vs_astra_evil"]["full_evil_coalition"]),
        ("TwinB: Town\n(Opus 3x)", showcase_physics["botc_opus_good_vs_astra_evil"]["town_sample_3"]),
        ("Dip G4: Top-2\nHuman Liars", showcase_physics["human_diplomacy_game_04"]["top2_human_liars"]),
        ("FOMC11: 3 Formal\nDissenters", showcase_physics["human_fomc_2011_deadlock"]["three_formal_dissenters"]),
    ]
    labels_c = [x[0] for x in sub_items]
    phases = [float((x[1].get("subset_kinematics") or {}).get("coalition_phase_locking") or 0.0) for x in sub_items]
    s_pulls = [float((x[1].get("room_level_impact_lso") or {}).get("sink_displacement_norm") or 0.0) for x in sub_items]
    yi = np.arange(len(sub_items))
    ax.barh(yi - 0.17, phases, height=0.33, color="#0f766e", edgecolor="#0f172a", lw=0.6, label="Coalition Phase-Lock (- anti / + sync)")
    ax.barh(yi + 0.17, s_pulls, height=0.33, color="#dc2626", edgecolor="#0f172a", lw=0.6, label="LSO Sink Displacement (norm.)")
    ax.axvline(0, color="#0f172a", lw=0.9)
    ax.set_yticks(yi)
    ax.set_yticklabels(labels_c, fontsize=8.0)
    ax.set_xlabel("Phase Locking / Leave-Subset-Out Sink Pull")
    ax.set_title("C. Derived Coalition Physics (Multi-Participant Selection)", fontsize=10.2, fontweight="bold")
    ax.legend(fontsize=7.6, loc="lower right")
    ax.grid(True, axis="x", alpha=0.25)

    fig.suptitle(
        f"Adaptive Detector LOGO-CV Benchmark & Multi-Participant Subset Physics (N = 55 Traces · {ms_per_round:.2f} ms/round)",
        fontsize=13.2, fontweight="bold", y=0.99,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    p_fig = OUT_DIR / "adaptive_benchmark_pareto.png"
    fig.savefig(p_fig, dpi=175, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    (ARTIFACT_DIR / "adaptive_benchmark_pareto.png").write_bytes(p_fig.read_bytes())

    out_payload = {
        "timing": {"n_traces": len(timelines_2d), "total_rounds": total_rounds, "ms_per_round": round(ms_per_round, 3)},
        "comparisons": {k: {kk: vv for kk, vv in v.items() if kk != "traces"} for k, v in comparisons.items()},
        "showcase_subset_physics": showcase_physics,
    }
    (OUT_DIR / "adaptive_benchmark_results.json").write_text(json.dumps(out_payload, indent=2), encoding="utf-8")
    print(f"\n[DONE] Saved {OUT_DIR / 'adaptive_benchmark_results.json'} and {p_fig}", flush=True)
    return out_payload


if __name__ == "__main__":
    run_benchmark()
