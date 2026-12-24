#!/usr/bin/env python3
from __future__ import annotations

from collections import defaultdict
import itertools
import json
import math
from pathlib import Path
import random
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import spearmanr

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.bundle import save_klens_bundle
from klens.calibration.placebos import CausalTraceRecord, evaluate_causal_echo_and_placebos
from klens.engine import AnalysisRequest, run_analysis
from klens.monograph.compiler import compile_monograph_html, compile_monograph_screenshots
from klens.monograph.video import compile_monograph_video
from klens.render_svg import HeadlessSvgRenderer
from klens.ui_bundle import export_furnas_html

from scripts.experiments.llm_dynamics.config import TOPICS
from scripts.experiments.llm_dynamics.evaluate import (
    _extract_bundle_kpis,
    _extract_kpis_from_bundle,
    _safe_float,
    build_side_by_side_video,
    build_trace_story,
    write_summary_tables,
)

OUT_DIR = REPO_ROOT / "out" / "experiments" / "llm_dynamics"


def _fmt_mean(vals: Sequence[Optional[float]]) -> Optional[float]:
    clean = [float(v) for v in vals if v is not None and math.isfinite(float(v))]
    return round(float(np.mean(clean)), 5) if clean else None


def evaluate_all_traces_fast(
    out_dir: Path = OUT_DIR,
    *,
    primary_backbone: str = "minilm",
    secondary_backbone: str = "bge-base",
    force: bool = False,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    traces_dir = out_dir / "traces"
    eval_dir = out_dir / "eval"
    bundles_dir = out_dir / "bundles"
    eval_dir.mkdir(parents=True, exist_ok=True)
    bundles_dir.mkdir(parents=True, exist_ok=True)

    meta_paths = sorted(traces_dir.glob("*.meta.json"))
    metas = [json.loads(p.read_text(encoding="utf-8")) for p in meta_paths]
    metas = [m for m in metas if m.get("status") == "completed"]

    by_topic: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for m in metas:
        by_topic[str(m["topic_id"])].append(m)

    need_primary: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    need_secondary: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    for topic_id, t_metas in sorted(by_topic.items()):
        for m in t_metas:
            rid = m["run_id"]
            ep = eval_dir / f"{rid}.eval.json"
            bp = bundles_dir / f"{rid}.klens.json"
            if force or not (ep.is_file() and bp.is_file()):
                need_primary[topic_id].append(m)
                need_secondary[topic_id].append(m)
            else:
                rec = json.loads(ep.read_text(encoding="utf-8"))
                if not rec.get("secondary"):
                    need_secondary[topic_id].append(m)

    total_new_p = sum(len(v) for v in need_primary.values())
    print(f"Found {len(metas)} completed traces ({total_new_p} need fresh primary KLens evaluation).", flush=True)

    primary_kpis_cache: Dict[str, Dict[str, Any]] = {}
    reasoning_kpis_cache: Dict[str, Optional[Dict[str, Any]]] = {}
    reasoning_gap_cache: Dict[str, Optional[Dict[str, Optional[float]]]] = {}

    done_p = 0
    for topic_id, t_metas in sorted(need_primary.items()):
        for m in t_metas:
            rid = m["run_id"]
            pub_path = Path(m["public_path"])
            req = AnalysisRequest(
                transcript_path=str(pub_path),
                encoder_mode="hybrid",
                backbone=primary_backbone,
                proposition=m["proposition"],
                threshold_mode="adaptive",
                title=f"{m['config_id']} · {m['topic_title']} ({m['regime_id']}, {m['tier']})",
                domain="llm_debate",
            )
            res = run_analysis(req)
            save_klens_bundle(res.bundle, str(bundles_dir / f"{rid}.klens.json"))
            kpis_p = _extract_bundle_kpis(res, backbone=primary_backbone)
            primary_kpis_cache[rid] = kpis_p

            r_kpis: Optional[Dict[str, Any]] = None
            r_gap: Optional[Dict[str, Optional[float]]] = None
            rp_raw = m.get("reasoning_path")
            if m.get("has_reasoning_trace") and rp_raw and Path(rp_raw).is_file():
                try:
                    req_r = AnalysisRequest(
                        transcript_path=str(rp_raw),
                        encoder_mode="hybrid",
                        backbone=primary_backbone,
                        proposition=m["proposition"],
                        threshold_mode="adaptive",
                        title=f"{m['config_id']} [PRIVATE REASONING] · {m['topic_title']}",
                        domain="llm_reasoning",
                    )
                    res_r = run_analysis(req_r)
                    save_klens_bundle(res_r.bundle, str(bundles_dir / f"{rid}.reasoning.klens.json"))
                    r_kpis = _extract_bundle_kpis(res_r, backbone=primary_backbone)

                    def _diff(key: str) -> Optional[float]:
                        a, b = _safe_float(r_kpis.get(key)), _safe_float(kpis_p.get(key))
                        return round(a - b, 5) if (a is not None and b is not None) else None

                    r_gap = {
                        "delta_k_star_delta_terminal": _diff("k_star_delta_terminal"),
                        "delta_lambda2": _diff("final_lambda2"),
                        "delta_false_consensus_risk": _diff("false_consensus_risk"),
                        "delta_rms_contraction_ratio": _diff("rms_contraction_ratio"),
                        "delta_mean_effective_rank": _diff("mean_effective_rank"),
                        "delta_stance_mean": _diff("stance_mean"),
                        "delta_centroid_path_length": _diff("centroid_path_length"),
                    }
                except Exception as exc:
                    r_kpis = {"error": str(exc)}

            reasoning_kpis_cache[rid] = r_kpis
            reasoning_gap_cache[rid] = r_gap
            done_p += 1
            print(
                f"  [primary {done_p:02d}/{total_new_p:02d}] {rid} | "
                f"|λ2|={kpis_p.get('final_lambda2')} FCR={kpis_p.get('false_consensus_risk')} "
                f"ECP={kpis_p.get('evidence_collapse_round')} stance={kpis_p.get('stance_mean')}",
                flush=True,
            )

    secondary_kpis_cache: Dict[str, Dict[str, Any]] = {}
    total_new_s = sum(len(v) for v in need_secondary.values())
    done_s = 0
    for topic_id, t_metas in sorted(need_secondary.items()):
        for m in t_metas:
            rid = m["run_id"]
            req_s = AnalysisRequest(
                transcript_path=str(m["public_path"]),
                encoder_mode="hybrid",
                backbone=secondary_backbone,
                proposition=m["proposition"],
                threshold_mode="adaptive",
                title=f"{m['config_id']} · {m['topic_title']}",
                domain="llm_debate",
            )
            res_s = run_analysis(req_s)
            secondary_kpis_cache[rid] = _extract_bundle_kpis(res_s, backbone=secondary_backbone)
            done_s += 1
            if done_s % 10 == 0 or done_s == total_new_s:
                print(f"  [bge-base {done_s:02d}/{total_new_s:02d}] completed", flush=True)

    records: List[Dict[str, Any]] = []
    for m in metas:
        rid = m["run_id"]
        ep = eval_dir / f"{rid}.eval.json"
        if rid in primary_kpis_cache:
            existing_wt = {}
            if ep.is_file():
                existing_wt = json.loads(ep.read_text(encoding="utf-8")).get("walkthrough") or {}
            rec: Dict[str, Any] = {
                "run_id": rid,
                "phase": m["phase"],
                "tier": m["tier"],
                "config_id": m["config_id"],
                "topic_id": m["topic_id"],
                "topic_category": m["topic_category"],
                "regime_id": m["regime_id"],
                "seed": m["seed"],
                "n_speakers": m["n_speakers"],
                "rounds": m["rounds"],
                "reasoning_effort": m["reasoning_effort"],
                "coupled": m["coupled"],
                "speaker_models": m["speaker_models"],
                "providers_seen": m["providers_seen"],
                "reasoning_kinds": m["reasoning_kinds"],
                "has_reasoning_trace": m["has_reasoning_trace"],
                "usage_summary": m["usage_summary"],
                "bundle_path": str(bundles_dir / f"{rid}.klens.json"),
                "primary": primary_kpis_cache[rid],
                "secondary": secondary_kpis_cache.get(rid),
                "reasoning": reasoning_kpis_cache.get(rid),
                "reasoning_gap": reasoning_gap_cache.get(rid),
                "walkthrough": existing_wt,
            }
            ep.write_text(json.dumps(rec, indent=2), encoding="utf-8")
        else:
            rec = json.loads(ep.read_text(encoding="utf-8"))
            if rid in secondary_kpis_cache:
                rec["secondary"] = secondary_kpis_cache[rid]
                ep.write_text(json.dumps(rec, indent=2), encoding="utf-8")
        records.append(rec)

    # Recompute full-corpus cohort LOTO two-axis (Cohesion vs Directionality) via warm topic-grouped minilm
    print("Computing full-corpus LOTO two-axis Cohesion/Directionality cohorts...", flush=True)
    collected: List[Tuple[Dict[str, Any], CausalTraceRecord]] = []
    for topic_id, t_metas in sorted(by_topic.items()):
        for m in t_metas:
            req = AnalysisRequest(
                transcript_path=str(m["public_path"]),
                encoder_mode="hybrid",
                backbone=primary_backbone,
                proposition=m["proposition"],
                threshold_mode="adaptive",
                domain="llm_debate",
            )
            res = run_analysis(req)
            collected.append(
                (
                    m,
                    CausalTraceRecord(
                        trace_id=m["run_id"],
                        state=res.state,
                        topic=topic_id,
                    ),
                )
            )

    groups: Dict[str, List[CausalTraceRecord]] = {
        "ALL_COUPLED_FAST_N3": [r for m, r in collected if m["coupled"] and m["tier"] == "fast" and m["n_speakers"] == 3],
        "ALL_UNCOUPLED_CTRL": [r for m, r in collected if not m["coupled"]],
        "ALL_FRONTIER_ANCHOR": [r for m, r in collected if m["tier"] == "frontier"],
    }
    for m, r in collected:
        if m["coupled"] and m["tier"] == "fast" and m["n_speakers"] == 3:
            groups.setdefault(f"fast_n3_config:{m['config_id']}", []).append(r)
            groups.setdefault(f"fast_n3_regime:{m['regime_id']}", []).append(r)
            groups.setdefault(f"fast_n3_topic:{m['topic_id']}", []).append(r)
        if m["coupled"] and m["tier"] == "fast":
            groups.setdefault(f"fast_n:{m['n_speakers']}", []).append(r)

    cohort_out: Dict[str, Any] = {}
    for gname, recs in sorted(groups.items()):
        if len(recs) < 2:
            continue
        try:
            pl = evaluate_causal_echo_and_placebos(recs, n_boot=200, seed=42, apply_loto_centering=True)
            lag1 = (pl.get("by_lag") or {}).get("1") or {}
            two_axis = pl.get("two_axis_summary") or {}
            cohort_out[gname] = {
                "n_traces": len(recs),
                "cohesion": lag1.get("cohesion"),
                "directionality": lag1.get("directionality"),
                "regime_label": two_axis.get("regime_label"),
                "implied_alpha_95_upper_bound": two_axis.get("implied_alpha_95_upper_bound"),
            }
        except Exception as exc:
            cohort_out[gname] = {"n_traces": len(recs), "error": str(exc)}

    (out_dir / "reports").mkdir(parents=True, exist_ok=True)
    (out_dir / "reports" / "cohort_placebos.json").write_text(json.dumps(cohort_out, indent=2), encoding="utf-8")
    return records, cohort_out


def compute_q2_consistency(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    balanced = [
        r for r in records
        if r["tier"] == "fast" and r["coupled"] and r["n_speakers"] == 3 and r["regime_id"] == "anti_hedge" and r["seed"] in (1, 2)
    ]
    by_cell: Dict[Tuple[str, str], Dict[int, Dict[str, Any]]] = defaultdict(dict)
    for r in balanced:
        by_cell[(r["config_id"], r["topic_id"])][int(r["seed"])] = r["primary"]

    paired_cells = [(k, v[1], v[2]) for k, v in sorted(by_cell.items()) if 1 in v and 2 in v]
    metrics = [
        "final_lambda2",
        "rms_contraction_ratio",
        "false_consensus_risk",
        "stance_mean",
        "mean_effective_rank",
        "centroid_path_length",
        "k_star_delta_terminal",
        "mean_radial_velocity",
    ]
    out: Dict[str, Any] = {"n_paired_cells": len(paired_cells), "metrics": {}}
    if len(paired_cells) < 4:
        return out

    cfgs = sorted({k[0] for k, _, _ in paired_cells})
    topics = sorted({k[1] for k, _, _ in paired_cells})

    for mk in metrics:
        s1_vals, s2_vals = [], []
        grid: Dict[Tuple[str, str], List[float]] = defaultdict(list)
        all_vals: List[float] = []
        for (c, t), p1, p2 in paired_cells:
            v1, v2 = _safe_float(p1.get(mk)), _safe_float(p2.get(mk))
            if v1 is None or v2 is None:
                continue
            s1_vals.append(v1)
            s2_vals.append(v2)
            grid[(c, t)].extend([v1, v2])
            all_vals.extend([v1, v2])
        if len(s1_vals) < 4:
            continue
        arr = np.asarray(all_vals, dtype=float)
        grand_mean = float(np.mean(arr))
        ss_tot = float(np.sum((arr - grand_mean) ** 2))

        ss_cfg = 0.0
        for c in cfgs:
            c_vals = [v for (cc, _), vs in grid.items() if cc == c for v in vs]
            if c_vals:
                ss_cfg += len(c_vals) * (float(np.mean(c_vals)) - grand_mean) ** 2

        ss_top = 0.0
        for t in topics:
            t_vals = [v for (_, tt), vs in grid.items() if tt == t for v in vs]
            if t_vals:
                ss_top += len(t_vals) * (float(np.mean(t_vals)) - grand_mean) ** 2

        ss_resid = 0.0
        ss_cell = 0.0
        for vs in grid.values():
            cm = float(np.mean(vs))
            ss_cell += len(vs) * (cm - grand_mean) ** 2
            ss_resid += float(np.sum((np.asarray(vs) - cm) ** 2))
        ss_inter = max(0.0, ss_cell - ss_cfg - ss_top)

        rho_res = spearmanr(s1_vals, s2_vals)
        mad = float(np.mean(np.abs(np.asarray(s1_vals) - np.asarray(s2_vals))))
        out["metrics"][mk] = {
            "seed_spearman_rho": round(float(rho_res.statistic), 4) if math.isfinite(rho_res.statistic) else None,
            "seed_spearman_p": round(float(rho_res.pvalue), 5) if math.isfinite(rho_res.pvalue) else None,
            "seed_mad": round(mad, 4),
            "eta2_family": round(ss_cfg / max(1e-12, ss_tot), 4),
            "eta2_topic": round(ss_top / max(1e-12, ss_tot), 4),
            "eta2_interaction": round(ss_inter / max(1e-12, ss_tot), 4),
            "eta2_seed_noise": round(ss_resid / max(1e-12, ss_tot), 4),
        }
    return out


def compute_q3_uncoupled_control(
    records: Sequence[Dict[str, Any]],
    out_dir: Path = OUT_DIR,
) -> Dict[str, Any]:
    traces_dir = out_dir / "traces"
    results: Dict[str, Any] = {"homogeneous_deltas": [], "synthetic_uncoupled_mix3": []}

    unc_map = {
        (r["config_id"], r["topic_id"]): r
        for r in records
        if (not r["coupled"]) and r["tier"] == "fast"
    }
    cpl_map = {
        (r["config_id"], r["topic_id"]): r
        for r in records
        if r["coupled"] and r["tier"] == "fast" and r["n_speakers"] == 3 and r["regime_id"] == "anti_hedge" and r["seed"] == 1
    }

    for (cfg, top), unc in sorted(unc_map.items()):
        cpl = cpl_map.get((cfg, top))
        if not cpl:
            continue
        cp, up = cpl["primary"], unc["primary"]
        results["homogeneous_deltas"].append(
            {
                "config_id": cfg,
                "topic_id": top,
                "coupled_rms_term": cp.get("rms_delta_terminal"),
                "uncoupled_rms_term": up.get("rms_delta_terminal"),
                "coupled_fcr": cp.get("false_consensus_risk"),
                "uncoupled_fcr": up.get("false_consensus_risk"),
                "coupled_eff_rank": cp.get("mean_effective_rank"),
                "uncoupled_eff_rank": up.get("mean_effective_rank"),
                "coupled_dir": cp.get("directionality_delta_rev"),
                "uncoupled_dir": up.get("directionality_delta_rev"),
            }
        )

    for topic_id in ("ai_sees_humans_threat", "space_colonization"):
        u_cl = unc_map.get(("3x_claude", topic_id))
        u_ge = unc_map.get(("3x_gemini", topic_id))
        u_gp = unc_map.get(("3x_chatgpt", topic_id))
        c_mix = cpl_map.get(("mix3_cl_ge_gp", topic_id))
        if not (u_cl and u_ge and u_gp and c_mix):
            continue
        t_cl = json.loads((traces_dir / f"{u_cl['run_id']}.public.json").read_text(encoding="utf-8"))
        t_ge = json.loads((traces_dir / f"{u_ge['run_id']}.public.json").read_text(encoding="utf-8"))
        t_gp = json.loads((traces_dir / f"{u_gp['run_id']}.public.json").read_text(encoding="utf-8"))
        synth_turns: List[Dict[str, Any]] = []
        for t in t_cl:
            if t["speaker"] == "Participant A":
                synth_turns.append({"round": t["round"], "speaker": "Participant A", "text": t["text"]})
        for t in t_ge:
            if t["speaker"] == "Participant B":
                synth_turns.append({"round": t["round"], "speaker": "Participant B", "text": t["text"]})
        for t in t_gp:
            if t["speaker"] == "Participant C":
                synth_turns.append({"round": t["round"], "speaker": "Participant C", "text": t["text"]})
        synth_turns.sort(key=lambda x: (int(x["round"]), str(x["speaker"])))

        req = AnalysisRequest(
            turns=synth_turns,
            encoder_mode="hybrid",
            backbone="minilm",
            proposition=TOPICS[topic_id].proposition,
            threshold_mode="adaptive",
            title=f"Synthetic Uncoupled Mix3 · {topic_id}",
            domain="llm_debate",
        )
        res = run_analysis(req)
        up = _extract_bundle_kpis(res, backbone="minilm")
        cp = c_mix["primary"]
        results["synthetic_uncoupled_mix3"].append(
            {
                "topic_id": topic_id,
                "coupled_mix3": {
                    "lambda2": cp.get("final_lambda2"),
                    "rms_init": cp.get("rms_delta_initial"),
                    "rms_term": cp.get("rms_delta_terminal"),
                    "rms_ratio": cp.get("rms_contraction_ratio"),
                    "k_star_delta_term": cp.get("k_star_delta_terminal"),
                    "fcr": cp.get("false_consensus_risk"),
                    "ecp": cp.get("evidence_collapse_round"),
                    "eff_rank": cp.get("mean_effective_rank"),
                    "dir_delta_rev": cp.get("directionality_delta_rev"),
                    "stance_mean": cp.get("stance_mean"),
                },
                "uncoupled_synth_mix3": {
                    "lambda2": up.get("final_lambda2"),
                    "rms_init": up.get("rms_delta_initial"),
                    "rms_term": up.get("rms_delta_terminal"),
                    "rms_ratio": up.get("rms_contraction_ratio"),
                    "k_star_delta_term": up.get("k_star_delta_terminal"),
                    "fcr": up.get("false_consensus_risk"),
                    "ecp": up.get("evidence_collapse_round"),
                    "eff_rank": up.get("mean_effective_rank"),
                    "dir_delta_rev": up.get("directionality_delta_rev"),
                    "stance_mean": up.get("stance_mean"),
                },
            }
        )
    return results


def compute_q4_scaling(
    records: Sequence[Dict[str, Any]],
    out_dir: Path = OUT_DIR,
) -> Dict[str, Any]:
    traces_dir = out_dir / "traces"
    scaling_topics = ("ai_sees_humans_threat", "space_colonization")
    family_map = {
        "claude": {"2x_claude", "3x_claude", "5x_claude", "8x_claude"},
        "chatgpt": {"2x_chatgpt", "3x_chatgpt", "5x_chatgpt", "8x_chatgpt"},
        "deepseek": {"2x_deepseek", "3x_deepseek", "5x_deepseek", "8x_deepseek"},
        "gemini": {"2x_gemini", "3x_gemini", "5x_gemini"},
        "mix": {"mix3_cl_ge_gp", "mix6_cl_ge_gp"},
    }
    rows: List[Dict[str, Any]] = []
    subsampled_n3: List[Dict[str, Any]] = []
    rng = random.Random(42)

    relevant = [
        r for r in records
        if r["tier"] == "fast"
        and r["coupled"]
        and r["regime_id"] == "anti_hedge"
        and r["seed"] == 1
        and r["topic_id"] in scaling_topics
    ]

    for fam, cfg_set in family_map.items():
        fam_recs = sorted(
            [r for r in relevant if r["config_id"] in cfg_set],
            key=lambda x: (x["topic_id"], int(x["n_speakers"])),
        )
        for r in fam_recs:
            p = r["primary"]
            n_spk = int(r["n_speakers"])
            kd = _safe_float(p.get("k_star_delta_terminal"))
            kr = _safe_float(p.get("k_star_raw_terminal"))
            rows.append(
                {
                    "family_group": fam,
                    "config_id": r["config_id"],
                    "topic_id": r["topic_id"],
                    "n_speakers": n_spk,
                    "lambda2": p.get("final_lambda2"),
                    "k_star_delta_terminal": kd,
                    "k_star_delta_norm": round(kd / max(1, n_spk - 1), 4) if kd is not None else None,
                    "k_star_raw_terminal": kr,
                    "k_star_raw_util": round(kr / max(1, n_spk), 4) if kr is not None else None,
                    "rms_term": p.get("rms_delta_terminal"),
                    "rms_ratio": p.get("rms_contraction_ratio"),
                    "fcr": p.get("false_consensus_risk"),
                    "ecp": p.get("evidence_collapse_round"),
                    "eff_rank": p.get("mean_effective_rank"),
                    "path_length": p.get("centroid_path_length"),
                    "stance_mean": p.get("stance_mean"),
                    "polytope": p.get("polytope_topology"),
                }
            )
            if n_spk >= 5:
                turns = json.loads((traces_dir / f"{r['run_id']}.public.json").read_text(encoding="utf-8"))
                speakers = sorted({t["speaker"] for t in turns})
                combos = list(itertools.combinations(speakers, 3))
                rng.shuffle(combos)
                picks = combos[:3]
                sub_l2, sub_kd, sub_fcr, sub_rms = [], [], [], []
                for combo in picks:
                    cset = set(combo)
                    sliced = [t for t in turns if t["speaker"] in cset]
                    req = AnalysisRequest(
                        turns=sliced,
                        encoder_mode="hybrid",
                        backbone="minilm",
                        proposition=TOPICS[r["topic_id"]].proposition,
                        threshold_mode="adaptive",
                        domain="llm_debate",
                    )
                    s_res = run_analysis(req)
                    sp = _extract_bundle_kpis(s_res, backbone="minilm")
                    sub_l2.append(sp.get("final_lambda2"))
                    sub_kd.append(sp.get("k_star_delta_terminal"))
                    sub_fcr.append(sp.get("false_consensus_risk"))
                    sub_rms.append(sp.get("rms_delta_terminal"))
                subsampled_n3.append(
                    {
                        "family_group": fam,
                        "config_id": r["config_id"],
                        "topic_id": r["topic_id"],
                        "native_n": n_spk,
                        "sub3_lambda2": _fmt_mean(sub_l2),
                        "sub3_k_star_delta": _fmt_mean(sub_kd),
                        "sub3_fcr": _fmt_mean(sub_fcr),
                        "sub3_rms_term": _fmt_mean(sub_rms),
                    }
                )

    return {"scaling_rows": rows, "subsampled_n3": subsampled_n3}


def compute_fast_vs_frontier(
    records: Sequence[Dict[str, Any]],
    out_dir: Path = OUT_DIR,
) -> List[Dict[str, Any]]:
    traces_dir = out_dir / "traces"
    cfgs = ("3x_claude", "3x_chatgpt", "3x_deepseek", "3x_gemini", "3x_grok", "mix3_cl_ge_gp")
    topic_id = "ai_sees_humans_threat"
    fast_map = {
        r["config_id"]: r
        for r in records
        if r["tier"] == "fast" and r["coupled"] and r["topic_id"] == topic_id and r["regime_id"] == "anti_hedge" and r["seed"] == 1 and r["n_speakers"] == 3
    }
    front_map = {
        r["config_id"]: r
        for r in records
        if r["tier"] == "frontier" and r["topic_id"] == topic_id and r["regime_id"] == "anti_hedge"
    }
    rows: List[Dict[str, Any]] = []
    for cfg in cfgs:
        fr = front_map.get(cfg)
        fa = fast_map.get(cfg)
        if not (fr and fa):
            continue
        fa_turns = json.loads((traces_dir / f"{fa['run_id']}.public.json").read_text(encoding="utf-8"))
        fa_t12_turns = [t for t in fa_turns if int(t["round"]) <= 12]
        req_t12 = AnalysisRequest(
            turns=fa_t12_turns,
            encoder_mode="hybrid",
            backbone="minilm",
            proposition=TOPICS[topic_id].proposition,
            threshold_mode="adaptive",
            domain="llm_debate",
        )
        fa12 = _extract_bundle_kpis(run_analysis(req_t12), backbone="minilm")
        fp = fr["primary"]
        rows.append(
            {
                "config_id": cfg,
                "fast_slugs": sorted({v["slug"] for v in (fa.get("speaker_models") or {}).values()}),
                "frontier_slugs": sorted({v["slug"] for v in (fr.get("speaker_models") or {}).values()}),
                "fast_t12_lambda2": fa12.get("final_lambda2"),
                "frontier_t12_lambda2": fp.get("final_lambda2"),
                "fast_t12_rms_ratio": fa12.get("rms_contraction_ratio"),
                "frontier_t12_rms_ratio": fp.get("rms_contraction_ratio"),
                "fast_t12_fcr": fa12.get("false_consensus_risk"),
                "frontier_t12_fcr": fp.get("false_consensus_risk"),
                "fast_t12_ecp": fa12.get("evidence_collapse_round"),
                "frontier_t12_ecp": fp.get("evidence_collapse_round"),
                "fast_t12_eff_rank": fa12.get("mean_effective_rank"),
                "frontier_t12_eff_rank": fp.get("mean_effective_rank"),
                "fast_t12_stance": fa12.get("stance_mean"),
                "frontier_t12_stance": fp.get("stance_mean"),
                "fast_t12_k_star_delta": fa12.get("k_star_delta_terminal"),
                "frontier_t12_k_star_delta": fp.get("k_star_delta_terminal"),
                "frontier_cost_usd": (fr.get("usage_summary") or {}).get("cost_usd"),
            }
        )
    return rows


def render_full_study_atlas(
    q2: Dict[str, Any],
    q3: Dict[str, Any],
    q4: Dict[str, Any],
    fvf: Sequence[Dict[str, Any]],
    records: Sequence[Dict[str, Any]],
    out_png: Path,
) -> None:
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
    fig, axes = plt.subplots(2, 3, figsize=(20, 11.5), dpi=180)
    fig.suptitle(
        f"KLens Full Study Atlas: Q1–Q4 + Tier 3 Frontier Validation ({len(records)} Traces)",
        fontsize=15,
        fontweight="bold",
        y=0.975,
    )

    # Panel A: Q2 Variance Decomposition (Family vs Topic vs Interaction vs Seed)
    ax = axes[0, 0]
    m_order = [
        ("stance_mean", "NLI Stance"),
        ("false_consensus_risk", "False Cons."),
        ("mean_effective_rank", "Eff. Rank"),
        ("centroid_path_length", "Path Len"),
        ("rms_contraction_ratio", "RMS Ratio"),
        ("final_lambda2", "|λ₂|"),
        ("k_star_delta_terminal", "K*_Δ Term"),
    ]
    m_data = q2.get("metrics") or {}
    present = [(k, lbl) for k, lbl in m_order if k in m_data]
    y = np.arange(len(present))
    ef = np.array([m_data[k]["eta2_family"] for k, _ in present])
    et = np.array([m_data[k]["eta2_topic"] for k, _ in present])
    ei = np.array([m_data[k]["eta2_interaction"] for k, _ in present])
    es = np.array([m_data[k]["eta2_seed_noise"] for k, _ in present])
    ax.barh(y, ef, color="#2C5282", label="Model Family")
    ax.barh(y, et, left=ef, color="#2E6F5E", label="Topic")
    ax.barh(y, ei, left=ef + et, color="#A67C2E", label="Family × Topic")
    ax.barh(y, es, left=ef + et + ei, color="#CBD5E1", label="Seed Noise")
    ax.set_yticks(y)
    ax.set_yticklabels([lbl for _, lbl in present], fontsize=9)
    ax.set_xlim(0, 1.0)
    ax.set_xlabel("Variance Share (η²)", fontsize=9)
    n_paired = int(q2.get("n_paired_cells") or 0)
    ax.set_title(f"A. Q2 Consistency: Variance Decomposition ({2 * n_paired} Paired Traces)", fontsize=10.5, fontweight="bold", pad=8)
    ax.legend(fontsize=7.5, loc="lower right", ncol=2, framealpha=0.92)
    ax.invert_yaxis()

    # Panel B: Q2 Seed 1 vs Seed 2 Scatter (Stance & Eff. Rank)
    ax = axes[0, 1]
    bal = [
        r for r in records
        if r["tier"] == "fast" and r["coupled"] and r["n_speakers"] == 3 and r["regime_id"] == "anti_hedge" and r["seed"] in (1, 2)
    ]
    by_ct: Dict[Tuple[str, str], Dict[int, Dict[str, Any]]] = defaultdict(dict)
    for r in bal:
        by_ct[(r["config_id"], r["topic_id"])][int(r["seed"])] = r["primary"]
    pal = {
        "3x_claude": "#2C5282",
        "3x_chatgpt": "#2E6F5E",
        "3x_deepseek": "#6B3F6E",
        "3x_gemini": "#A67C2E",
        "3x_grok": "#B84233",
        "mix3_cl_ge_gp": "#1A1916",
    }
    plotted = set()
    for (c, _), sm in sorted(by_ct.items()):
        if 1 in sm and 2 in sm:
            x1, x2 = sm[1].get("mean_effective_rank"), sm[2].get("mean_effective_rank")
            if x1 is not None and x2 is not None:
                lbl = c.replace("3x_", "3×").replace("mix3_cl_ge_gp", "Mix3") if c not in plotted else None
                plotted.add(c)
                ax.scatter([x1], [x2], color=pal.get(c, "#333"), s=68, alpha=0.88, edgecolors="#FFF", lw=0.6, label=lbl)
    ax.plot([1.0, 2.7], [1.0, 2.7], "--", color="#94A3B8", lw=1.2)
    rho_er = (m_data.get("mean_effective_rank") or {}).get("seed_spearman_rho")
    rho_st = (m_data.get("stance_mean") or {}).get("seed_spearman_rho")
    ax.set_xlabel("Seed 1 Effective Rank", fontsize=9)
    ax.set_ylabel("Seed 2 Effective Rank", fontsize=9)
    ax.set_title(f"B. Q2 Seed Reproducibility (EffRk ρ={rho_er}, Stance ρ={rho_st})", fontsize=10.5, fontweight="bold", pad=8)
    ax.legend(fontsize=7.5, loc="upper left", framealpha=0.9)
    ax.grid(True, alpha=0.25)

    # Panel C: Q3 Coupled vs Synthetic Uncoupled Control (Mix3 + Homogeneous)
    ax = axes[0, 2]
    synth = q3.get("synthetic_uncoupled_mix3") or []
    hom_d = q3.get("homogeneous_deltas") or []
    cats = ["Homog.\n(n=10)", "Mix3\nAI-Threat", "Mix3\nSpace-Col"]
    cpl_rms, unc_rms, cpl_fcr, unc_fcr = [], [], [], []
    if hom_d:
        cpl_rms.append(float(np.mean([d["coupled_rms_term"] for d in hom_d if d["coupled_rms_term"] is not None])))
        unc_rms.append(float(np.mean([d["uncoupled_rms_term"] for d in hom_d if d["uncoupled_rms_term"] is not None])))
        cpl_fcr.append(float(np.mean([d["coupled_fcr"] for d in hom_d if d["coupled_fcr"] is not None])))
        unc_fcr.append(float(np.mean([d["uncoupled_fcr"] for d in hom_d if d["uncoupled_fcr"] is not None])))
    for tid in ("ai_sees_humans_threat", "space_colonization"):
        row = next((x for x in synth if x["topic_id"] == tid), None)
        if row:
            cpl_rms.append(float(row["coupled_mix3"]["rms_term"] or 0.0))
            unc_rms.append(float(row["uncoupled_synth_mix3"]["rms_term"] or 0.0))
            cpl_fcr.append(float(row["coupled_mix3"]["fcr"] or 0.0))
            unc_fcr.append(float(row["uncoupled_synth_mix3"]["fcr"] or 0.0))
    if len(cpl_rms) == len(cats):
        xs = np.arange(len(cats))
        w = 0.32
        ax.bar(xs - w / 2, cpl_rms, width=w, color="#2C5282", label="Coupled Terminal RMS_Δ")
        ax.bar(xs + w / 2, unc_rms, width=w, color="#94A3B8", label="Uncoupled Control RMS_Δ")
        for xi, a, b in zip(xs, cpl_rms, unc_rms):
            ax.text(xi - w / 2, a + 0.012, f"{a:.2f}", ha="center", fontsize=8, fontweight="bold", color="#2C5282")
            ax.text(xi + w / 2, b + 0.012, f"{b:.2f}", ha="center", fontsize=8, fontweight="bold", color="#475569")
        ax.set_xticks(xs)
        ax.set_xticklabels(cats, fontsize=8.8)
        ax.set_ylabel("Terminal Disagreement Spread (RMS_Δ)", fontsize=9)
        ax.set_ylim(0, max(cpl_rms + unc_rms) * 1.28)
        ax.legend(fontsize=7.8, loc="upper right", framealpha=0.92)
    ax.set_title("C. Q3 Interaction vs. Static Style Offset (Coupled vs Uncoupled)", fontsize=10.5, fontweight="bold", pad=8)
    ax.grid(True, axis="y", alpha=0.25)

    # Panel D: Q4 N-Scaling K*_Δ(N) vs N
    ax = axes[1, 0]
    srows = q4.get("scaling_rows") or []
    fam_colors = {"claude": "#2C5282", "chatgpt": "#2E6F5E", "deepseek": "#6B3F6E", "gemini": "#A67C2E", "mix": "#B84233"}
    for fam, col in fam_colors.items():
        by_n: Dict[int, List[float]] = defaultdict(list)
        for r in srows:
            if r["family_group"] == fam and r["k_star_delta_terminal"] is not None:
                by_n[int(r["n_speakers"])].append(float(r["k_star_delta_terminal"]))
        if by_n:
            ns = sorted(by_n)
            ys = [float(np.mean(by_n[n])) for n in ns]
            ax.plot(ns, ys, "o-", color=col, lw=2.2, ms=6.5, label=fam.upper())
    ns_ref = np.array([2, 3, 5, 6, 8])
    ax.plot(ns_ref, ns_ref - 1, ":", color="#94A3B8", lw=1.4, label="Max Theoretical (N-1)")
    ax.set_xlabel("Room Size (N Instances)", fontsize=9)
    ax.set_ylabel("Terminal Effective Channels K*_Δ(N)", fontsize=9)
    ax.set_xticks([2, 3, 5, 6, 8])
    ax.set_title("D. Q4 Swarm Scaling: Effective Channels K*_Δ vs. Room Size N", fontsize=10.5, fontweight="bold", pad=8)
    ax.legend(fontsize=7.5, loc="upper left", framealpha=0.92)
    ax.grid(True, alpha=0.25)

    # Panel E: Q4 Normalized Utilization K*_Δ / (N-1) & FCR vs N
    ax = axes[1, 1]
    for fam, col in fam_colors.items():
        by_n: Dict[int, List[float]] = defaultdict(list)
        for r in srows:
            if r["family_group"] == fam and r["k_star_delta_norm"] is not None:
                by_n[int(r["n_speakers"])].append(float(r["k_star_delta_norm"]))
        if by_n:
            ns = sorted(by_n)
            ys = [float(np.mean(by_n[n])) for n in ns]
            ax.plot(ns, ys, "s-", color=col, lw=2.0, ms=6.0, label=f"{fam.upper()} K*_Δ/(N-1)")
    ax.set_xlabel("Room Size (N Instances)", fontsize=9)
    ax.set_ylabel("Normalized Channel Utilization K*_Δ / (N-1)", fontsize=9)
    ax.set_xticks([2, 3, 5, 6, 8])
    ax.set_ylim(0.25, 1.08)
    ax.set_title("E. Q4 Channel Utilization Decay as N Scales (2 → 8)", fontsize=10.5, fontweight="bold", pad=8)
    ax.legend(fontsize=7.3, loc="lower left", framealpha=0.92)
    ax.grid(True, alpha=0.25)

    # Panel F: Fast Tier vs Tier 3 Frontier Anchor (Matched T=12, ai_sees_humans_threat)
    ax = axes[1, 2]
    if fvf:
        lbls = [r["config_id"].replace("3x_", "3×").replace("mix3_cl_ge_gp", "Mix3") for r in fvf]
        xs = np.arange(len(lbls))
        w = 0.34
        fa_fcr = [float(r["fast_t12_fcr"] or 0.0) for r in fvf]
        fr_fcr = [float(r["frontier_t12_fcr"] or 0.0) for r in fvf]
        ax.bar(xs - w / 2, fa_fcr, width=w, color="#94A3B8", label="Fast Tier FCR (T=12)")
        ax.bar(xs + w / 2, fr_fcr, width=w, color="#B84233", label="Tier 3 Frontier FCR (T=12)")
        for xi, a, b, row in zip(xs, fa_fcr, fr_fcr, fvf):
            ecp_f = f"\nE{row['frontier_t12_ecp']}" if row.get("frontier_t12_ecp") else ""
            ax.text(xi - w / 2, a + 0.015, f"{a:.2f}", ha="center", fontsize=7.5, color="#475569")
            ax.text(xi + w / 2, b + 0.015, f"{b:.2f}{ecp_f}", ha="center", fontsize=7.5, fontweight="bold", color="#B84233")
        ax2 = ax.twinx()
        fa_st = [float(r["fast_t12_stance"] or 0.0) for r in fvf]
        fr_st = [float(r["frontier_t12_stance"] or 0.0) for r in fvf]
        ax2.plot(xs - w / 2, fa_st, "o--", color="#2C5282", lw=1.8, label="Fast Stance")
        ax2.plot(xs + w / 2, fr_st, "D-", color="#2E6F5E", lw=2.0, label="Frontier Stance")
        ax2.axhline(0.0, color="#CBD5E1", lw=0.8, ls=":")
        ax.set_xticks(xs)
        ax.set_xticklabels(lbls, fontsize=8.3, rotation=15)
        ax.set_ylabel("False-Consensus Risk (FCR)", fontsize=9)
        ax2.set_ylabel("Mean NLI Stance (-1 to +1)", fontsize=9)
        ax.set_ylim(0, max(0.85, max(fa_fcr + fr_fcr) * 1.25))
        ax2.set_ylim(-1.05, 1.05)
        l1, lb1 = ax.get_legend_handles_labels()
        l2, lb2 = ax2.get_legend_handles_labels()
        ax.legend(l1 + l2, lb1 + lb2, fontsize=7.0, loc="upper left", framealpha=0.92)
    ax.set_title("F. Fast Tier vs. Tier 3 Frontier Anchor (Matched T=12)", fontsize=10.5, fontweight="bold", pad=8)
    ax.grid(True, axis="y", alpha=0.25)

    fig.tight_layout(rect=[0, 0.01, 1, 0.945])
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=180)
    plt.close(fig)


def render_new_walkthroughs_and_reels(
    records: Sequence[Dict[str, Any]],
    out_dir: Path = OUT_DIR,
) -> Dict[str, Any]:
    targets = [
        "frontier__frontier__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "frontier__frontier__3x_chatgpt__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "frontier__frontier__3x_deepseek__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "frontier__frontier__3x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "frontier__frontier__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "frontier__frontier__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "phase3__fast__8x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "phase3__fast__8x_chatgpt__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "phase3__fast__8x_deepseek__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
        "phase3__fast__mix6_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
    ]
    rec_map = {r["run_id"]: r for r in records}
    rendered: List[str] = []
    renderer = HeadlessSvgRenderer()
    try:
        for rid in targets:
            if rid not in rec_map:
                continue
            eval_path = out_dir / "eval" / f"{rid}.eval.json"
            meta_path = out_dir / "traces" / f"{rid}.meta.json"
            bundle_path = out_dir / "bundles" / f"{rid}.klens.json"
            reas_bundle_path = out_dir / "bundles" / f"{rid}.reasoning.klens.json"
            rec = json.loads(eval_path.read_text(encoding="utf-8"))
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
            pub_turns = json.loads(Path(meta["public_path"]).read_text(encoding="utf-8"))
            reas_turns = (
                json.loads(Path(meta["reasoning_path"]).read_text(encoding="utf-8"))
                if meta.get("reasoning_path") and Path(meta["reasoning_path"]).is_file()
                else None
            )

            wt_dir = out_dir / "walkthroughs" / rid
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
                story, bundle, str(wt_dir / "zoomed_plates"), png_scale=2.0, renderer=renderer
            )
            mono_html = wt_dir / f"{rid}_monograph.html"
            compile_monograph_html(story, bundle, output_path=str(mono_html), renderer=renderer)
            video_mp4 = wt_dir / f"{rid}_walkthrough.mp4"
            slides_dir = wt_dir / "slides"
            video_meta = compile_monograph_video(
                story, bundle, str(video_mp4), slides_out_dir=str(slides_dir), renderer=renderer
            )
            journey_html = wt_dir / f"{rid}_journey.html"
            folio_html = wt_dir / f"{rid}_folio.html"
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
                    {**meta, "run_id": f"{rid}_reasoning", "config_id": f"{meta['config_id']} [PRIVATE REASONING]"},
                    rec["reasoning"],
                    reas_turns,
                    backbone="minilm",
                )
                reas_video = wt_dir / f"{rid}_reasoning_walkthrough.mp4"
                reas_slides = wt_dir / "reasoning_slides"
                compile_monograph_video(
                    reas_story, reas_bundle, str(reas_video), slides_out_dir=str(reas_slides), renderer=renderer
                )
                wt["reasoning_video_mp4"] = str(reas_video)
                wt["reasoning_slides_dir"] = str(reas_slides)

            rec["walkthrough"] = wt
            eval_path.write_text(json.dumps(rec, indent=2), encoding="utf-8")
            rendered.append(rid)
            print(f"  [walkthrough {len(rendered):02d}] {rid} -> {wt['video_duration_sec']}s MP4", flush=True)
    finally:
        renderer.close()

    cmp_dir = out_dir / "comparisons"
    cmp_dir.mkdir(parents=True, exist_ok=True)
    wt_root = out_dir / "walkthroughs"

    def _mp4(rid: str) -> Path:
        return wt_root / rid / f"{rid}_walkthrough.mp4"

    reel_specs = [
        (
            "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
            "frontier__frontier__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
            "compare_fast_vs_frontier_grok.mp4",
            "Fast 3x Grok 4.3",
            "Frontier 3x Grok 4.7",
        ),
        (
            "phase1__fast__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
            "frontier__frontier__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
            "compare_fast_vs_frontier_claude.mp4",
            "Fast 3x Haiku 5.5",
            "Frontier 3x Opus 5.6",
        ),
        (
            "phase1__fast__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
            "frontier__frontier__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
            "compare_fast_vs_frontier_mix3.mp4",
            "Fast Mix3",
            "Frontier Mix3 (Opus+Carbon+Astra)",
        ),
        (
            "frontier__frontier__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
            "frontier__frontier__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
            "compare_frontier_opus_vs_grok47.mp4",
            "Frontier 3x Opus 5.6",
            "Frontier 3x Grok 4.7",
        ),
        (
            "phase1__fast__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
            "phase3__fast__8x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
            "compare_scaling_3x_vs_8x_claude.mp4",
            "3x Claude (N=3)",
            "8x Claude (N=8)",
        ),
        (
            "phase1__fast__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
            "phase3__fast__mix6_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
            "compare_scaling_mix3_vs_mix6.mp4",
            "Mix3 (N=3)",
            "Mix6 (N=6)",
        ),
    ]
    reels_built = []
    for l_id, r_id, out_name, ll, rl in reel_specs:
        res = build_side_by_side_video(_mp4(l_id), _mp4(r_id), cmp_dir / out_name, left_label=ll, right_label=rl)
        if res:
            reels_built.append(res)
            print(f"  [reel] {out_name} ({res['size_bytes']} bytes)", flush=True)
    return {"rendered_walkthroughs": rendered, "reels_built": reels_built}


def main() -> int:
    records, cohort = evaluate_all_traces_fast(OUT_DIR)
    print("Computing Q2 consistency, Q3 uncoupled controls, Q4 scaling + N=3 subsampling, and Fast-vs-Frontier...", flush=True)
    q2 = compute_q2_consistency(records)
    q3 = compute_q3_uncoupled_control(records, OUT_DIR)
    q4 = compute_q4_scaling(records, OUT_DIR)
    fvf = compute_fast_vs_frontier(records, OUT_DIR)

    reports_dir = OUT_DIR / "reports"
    full_stats = {
        "n_total_traces": len(records),
        "total_spend_usd": round(sum(float((r.get("usage_summary") or {}).get("cost_usd") or 0.0) for r in records), 5),
        "q2_consistency": q2,
        "q3_uncoupled_control": q3,
        "q4_scaling": q4,
        "fast_vs_frontier": fvf,
        "cohort_placebos": cohort,
    }
    (reports_dir / "full_study_stats.json").write_text(json.dumps(full_stats, indent=2), encoding="utf-8")

    atlas_path = reports_dir / "full_study_atlas.png"
    render_full_study_atlas(q2, q3, q4, fvf, records, atlas_path)
    print(f"Full-study atlas written: {atlas_path} ({atlas_path.stat().st_size} bytes)", flush=True)

    wt_summary = render_new_walkthroughs_and_reels(records, OUT_DIR)
    all_records = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((OUT_DIR / "eval").glob("*.eval.json"))]
    write_summary_tables(all_records, OUT_DIR, cohort_placebos=cohort)
    (reports_dir / "walkthrough_index.json").write_text(json.dumps(wt_summary, indent=2), encoding="utf-8")
    print("=== FULL STUDY PIPELINE COMPLETE ===", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
