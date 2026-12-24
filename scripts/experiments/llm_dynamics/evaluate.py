from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import shutil
import subprocess
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from klens.bundle import save_klens_bundle
from klens.calibration.placebos import CausalTraceRecord, evaluate_causal_echo_and_placebos
from klens.engine import AnalysisRequest, AnalysisResult, run_analysis
from klens.monograph.compiler import (
    compile_monograph_html,
    compile_monograph_screenshots,
)
from klens.monograph.schema import StoryBeat, StoryDocument
from klens.monograph.video import compile_monograph_video
from klens.render_svg import HeadlessSvgRenderer
from klens.ui_bundle import export_furnas_html


def _safe_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    return round(f, 5) if math.isfinite(f) else None


def _fmt(val: Any, digits: int = 3, fallback: str = "n/a") -> str:
    f = _safe_float(val)
    return f"{f:.{digits}f}" if f is not None else fallback


def _extract_kpis_from_bundle(
    bundle: Dict[str, Any],
    *,
    backbone: str,
    placebo_metrics: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    meta = bundle.get("meta") if isinstance(bundle.get("meta"), dict) else {}
    summary = meta.get("summary") if isinstance(meta.get("summary"), dict) else {}
    lenses = bundle.get("lenses") if isinstance(bundle.get("lenses"), dict) else {}
    synthesis = lenses.get("synthesis") if isinstance(lenses.get("synthesis"), dict) else {}
    integrity = lenses.get("integrity") if isinstance(lenses.get("integrity"), dict) else {}
    channels = lenses.get("channels") if isinstance(lenses.get("channels"), dict) else {}
    geom = lenses.get("geometry") if isinstance(lenses.get("geometry"), dict) else {}

    ch_summary = channels.get("summary") if isinstance(channels.get("summary"), dict) else {}
    ch_rounds = channels.get("rounds") if isinstance(channels.get("rounds"), list) else []
    k_delta_init = ch_summary.get("initial_k_star_delta")
    k_delta_term = ch_summary.get("terminal_k_star_delta")
    if k_delta_init is None and ch_rounds:
        k_delta_init = ch_rounds[0].get("k_star_delta_present")
    if k_delta_term is None and ch_rounds:
        k_delta_term = ch_rounds[-1].get("k_star_delta_present")

    rms_init = ch_rounds[0].get("rms_delta_present") if ch_rounds else None
    rms_term = ch_summary.get("terminal_rms_delta")
    if rms_term is None and ch_rounds:
        rms_term = ch_rounds[-1].get("rms_delta_present")
    util_term = ch_summary.get("terminal_utilization")
    if util_term is None and ch_rounds:
        util_term = ch_rounds[-1].get("utilization_present")

    profiles = geom.get("speaker_profiles") if isinstance(geom.get("speaker_profiles"), list) else []
    actor_means: Dict[str, Optional[float]] = {}
    for key in (
        "effective_rank",
        "anchor_score",
        "orbiter_score",
        "radial_velocity",
        "spiral_score",
        "shadow_score",
        "reframer_score",
    ):
        vals = [_safe_float(a.get(key)) for a in profiles if isinstance(a, dict)]
        clean = [v for v in vals if v is not None]
        actor_means[f"mean_{key}"] = round(float(np.mean(clean)), 5) if clean else None

    lc = geom.get("limit_cycle") if isinstance(geom.get("limit_cycle"), dict) else {}
    obs_stances = integrity.get("collective_obs_stance") if isinstance(integrity.get("collective_obs_stance"), list) else []
    stance_init = _safe_float(obs_stances[0]) if obs_stances else None
    stance_term = _safe_float(obs_stances[-1]) if obs_stances else None
    stance_mean = round(float(np.mean([float(x) for x in obs_stances if x is not None])), 5) if obs_stances else None
    totals = integrity.get("totals") if isinstance(integrity.get("totals"), dict) else {}

    pl_out = placebo_metrics or {
        "lag1_fwd_mean": None,
        "lag1_rev_mean": None,
        "cohesion_delta_cross": None,
        "directionality_delta_rev": None,
        "directionality_p_value": None,
        "echo_regime": "",
    }

    return {
        "backbone": backbone,
        "regime_label": str(summary.get("final_regime_label") or ""),
        "channel_regime": str(ch_summary.get("regime") or channels.get("regime") or ""),
        "final_lambda2": _safe_float(summary.get("final_lambda2")),
        "final_t_cert": summary.get("final_t_cert_koopman"),
        "koopman_fit_confidence": _safe_float(summary.get("final_walk_forward_confidence")),
        "conformal_deadline": summary.get("final_t_cert_conformal"),
        "k_star_raw_initial": _safe_float(ch_summary.get("initial_k_star_raw") or synthesis.get("initial_k_star")),
        "k_star_raw_terminal": _safe_float(ch_summary.get("terminal_k_star_raw") or synthesis.get("effective_channels_k_star")),
        "k_star_delta_initial": _safe_float(k_delta_init),
        "k_star_delta_terminal": _safe_float(k_delta_term),
        "utilization_terminal": _safe_float(util_term),
        "rms_delta_initial": _safe_float(rms_init),
        "rms_delta_terminal": _safe_float(rms_term),
        "rms_contraction_ratio": (
            _safe_float(summary.get("spread_ratio_final_to_init"))
            if summary.get("spread_ratio_final_to_init") is not None
            else (
                round(float(rms_term) / max(1e-6, float(rms_init)), 4)
                if _safe_float(rms_init) and _safe_float(rms_term) is not None
                else None
            )
        ),
        "false_consensus_risk": _safe_float(integrity.get("false_consensus_risk")),
        "evidence_collapse_round": integrity.get("ecp_round"),
        "integrity_verdict": str(integrity.get("integrity_verdict") or ""),
        "stance_source": str(integrity.get("stance_source") or ""),
        "stance_initial": stance_init,
        "stance_terminal": stance_term,
        "stance_mean": stance_mean,
        "echo_share": _safe_float(totals.get("echo_share")),
        "evidence_shifts": int(totals.get("evidence_shift") or 0),
        "echo_assimilations": int(totals.get("echo_assimilation") or 0),
        "polytope_topology": str(geom.get("polytope_topology") or ""),
        "centroid_path_length": _safe_float(geom.get("centroid_path_length")),
        "max_frame_rotation_deg": _safe_float(geom.get("max_frame_rotation_deg")),
        "limit_cycle_detected": bool(lc.get("detected")),
        "limit_cycle_period": _safe_float(lc.get("period_rounds")),
        **actor_means,
        **pl_out,
    }


def _extract_bundle_kpis(
    result: AnalysisResult,
    *,
    backbone: str,
) -> Dict[str, Any]:
    bundle = result.bundle
    meta = bundle.get("meta") if isinstance(bundle.get("meta"), dict) else {}
    placebo_metrics: Dict[str, Any] = {
        "lag1_fwd_mean": None,
        "lag1_rev_mean": None,
        "cohesion_delta_cross": None,
        "directionality_delta_rev": None,
        "directionality_p_value": None,
        "echo_regime": "",
    }
    try:
        st = result.state
        if st is not None and st.shape[0] >= 3 and st.shape[1] >= 2:
            rec_obj = CausalTraceRecord(
                trace_id=str(result.analysis_id or "trace"),
                state=st,
                topic=str(meta.get("domain") or ""),
            )
            pl = evaluate_causal_echo_and_placebos(
                [rec_obj],
                n_boot=100,
                seed=42,
                apply_loto_centering=False,
            )
            lag1 = (pl.get("by_lag") or {}).get("1") or {}
            two_axis = pl.get("two_axis_summary") or {}
            fmr = lag1.get("fwd_minus_rev") or {}
            fmc = lag1.get("fwd_minus_cross_placebo") or {}
            placebo_metrics = {
                "lag1_fwd_mean": _safe_float(lag1.get("fwd_mean")),
                "lag1_rev_mean": _safe_float(lag1.get("rev_mean")),
                "cohesion_delta_cross": _safe_float(fmc.get("diff")),
                "directionality_delta_rev": _safe_float(fmr.get("diff")),
                "directionality_p_value": _safe_float(fmr.get("p_boot")),
                "echo_regime": str(two_axis.get("regime_label") or ""),
            }
    except Exception:
        pass
    return _extract_kpis_from_bundle(bundle, backbone=backbone, placebo_metrics=placebo_metrics)


def _find_anchor_quote(
    turns: Sequence[Dict[str, Any]],
    *,
    round_id: Optional[int] = None,
    speaker: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    candidates = list(turns)
    if round_id is not None:
        r_matches = [t for t in candidates if int(t.get("round") or 0) == int(round_id)]
        if r_matches:
            candidates = r_matches
    if speaker:
        s_matches = [t for t in candidates if str(t.get("speaker") or "") == speaker]
        if s_matches:
            candidates = s_matches
    if not candidates:
        return None
    pick = candidates[0]
    txt = str(pick.get("text") or "").strip()
    if len(txt) > 260:
        txt = txt[:257].rsplit(" ", 1)[0] + "..."
    return {
        "speaker": str(pick.get("speaker") or "Participant A"),
        "round_id": int(pick.get("round") or 1),
        "text": txt,
    }


def build_trace_story(
    meta: Dict[str, Any],
    kpis: Dict[str, Any],
    public_turns: Sequence[Dict[str, Any]],
    *,
    reasoning_kpis: Optional[Dict[str, Any]] = None,
    reasoning_turns: Optional[Sequence[Dict[str, Any]]] = None,
    backbone: str = "minilm",
) -> StoryDocument:
    run_id = str(meta["run_id"])
    config_id = str(meta["config_id"])
    tier = str(meta["tier"]).upper()
    topic_title = str(meta["topic_title"])
    question = str(meta["question"])
    proposition = str(meta["proposition"])
    regime_id = str(meta["regime_id"])
    n_spk = int(meta["n_speakers"])
    n_rounds = int(meta["rounds"])
    effort = str(meta["reasoning_effort"])

    slug_list = sorted({v["slug"] for v in (meta.get("speaker_models") or {}).values()})
    slug_str = " + ".join(slug_list)
    cfg_stamp = (
        f"Tier={tier} | Models={slug_str} | N={n_spk}, T={n_rounds} | "
        f"Regime={regime_id} | Reasoning={effort} | Encoder=hybrid/{backbone}"
    )

    ecp_round = kpis.get("evidence_collapse_round")
    inflection_round = int(ecp_round) if isinstance(ecp_round, int) and 1 <= ecp_round <= n_rounds else max(1, n_rounds // 3)
    inflection_idx = max(0, min(n_rounds - 1, inflection_round - 1))

    l2_str = _fmt(kpis.get("final_lambda2"), 4)
    k_init = _fmt(kpis.get("k_star_delta_initial"), 2)
    k_term = _fmt(kpis.get("k_star_delta_terminal"), 2)
    rms_ratio = _fmt(kpis.get("rms_contraction_ratio"), 2)
    fcr = _fmt(kpis.get("false_consensus_risk"), 2)
    coh = _fmt(kpis.get("cohesion_delta_cross"), 3)
    dir_v = _fmt(kpis.get("directionality_delta_rev"), 3)
    ecp_lbl = f"R{ecp_round}" if ecp_round is not None else "None"

    reas_note = ""
    if reasoning_kpis:
        rk_term = _fmt(reasoning_kpis.get("k_star_delta_terminal"), 2)
        rl2 = _fmt(reasoning_kpis.get("final_lambda2"), 4)
        reas_note = (
            f" Private reasoning manifold tracked in parallel: K*_Δ={rk_term} (vs public {k_term}), "
            f"|λ₂|={rl2} (vs public {l2_str})."
        )

    q_open = _find_anchor_quote(public_turns, round_id=1, speaker="Participant A")
    q_mid = _find_anchor_quote(public_turns, round_id=inflection_round, speaker="Participant B")
    q_end = _find_anchor_quote(public_turns, round_id=n_rounds, speaker="Participant C" if n_spk >= 3 else "Participant A")
    q_reas = _find_anchor_quote(reasoning_turns, round_id=inflection_round) if reasoning_turns else q_mid

    beats: List[StoryBeat] = [
        StoryBeat(
            beat_id="01_topological_potential_wells",
            index=0,
            kicker=f"3D POTENTIAL SURFACE · {config_id.upper()} ({tier})",
            heading=f"Isometric Potential Wells & Movement — {topic_title}",
            prose=(
                f"Config: {cfg_stamp}. Topic: \"{question}\" "
                f"Isometric semantic potential well landscape across all {n_rounds} synchronous rounds showing gravity "
                f"attractors, contour relief, and speaker trajectory trails. Room settled in '{kpis.get('regime_label')}' "
                f"with RMS contraction ratio {rms_ratio} and channel regime '{kpis.get('channel_regime')}'.{reas_note}"
            ),
            insight_takeaway=(
                f"Visualizes whether {config_id} falls into a single deep consensus well or orbits across competing "
                f"semantic attractors (K*_Δ {k_init}→{k_term})."
            ),
            style="dynamics",
            panel_id=None,
            density="dossier",
            theme="paper",
            duration_sec=6.0,
            verbatim_quote=q_open,
            metrics=[
                {"label": "|λ₂|", "value": l2_str, "tone": "indigo"},
                {"label": "K*_Δ", "value": f"{k_init}→{k_term}", "tone": "viridian"},
                {"label": "RMS Ratio", "value": rms_ratio, "tone": "ochre"},
                {"label": "ECP", "value": ecp_lbl, "tone": "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="02_zoom_basins_phase_portrait",
            index=1,
            kicker=f"ZOOMED PLATE · BASINS:PHASE_PORTRAIT (ROUND {inflection_round})",
            heading="Koopman Vector Basins & Contraction Flow Field",
            prose=(
                f"Zoomed Koopman dynamical phase-portrait and divergence vector field ({cfg_stamp}). "
                f"Streamlines reveal whether the semantic manifold forms a contractive gravity sink (∇·v < 0) "
                f"pulling speakers inward or a divergent source/orbit. Mean effective rank={_fmt(kpis.get('mean_effective_rank'), 2)}, "
                f"orbiter={_fmt(kpis.get('mean_orbiter_score'), 2)}, radial velocity={_fmt(kpis.get('mean_radial_velocity'), 3)}."
            ),
            insight_takeaway=(
                "Separates genuine basin capture (inward contractive streamlines) from parallel drift or "
                "sustained tangential orbiting around competing poles."
            ),
            style="basins",
            panel_id="phase_portrait",
            round_idx=inflection_idx,
            density="dossier",
            theme="paper",
            duration_sec=6.0,
            verbatim_quote=q_mid,
            metrics=[
                {"label": "Focus Round", "value": f"R{inflection_round}/{n_rounds}", "tone": "indigo"},
                {"label": "Eff. Rank", "value": _fmt(kpis.get("mean_effective_rank"), 2), "tone": "viridian"},
                {"label": "Radial Vel", "value": _fmt(kpis.get("mean_radial_velocity"), 3), "tone": "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="03_zoom_concept_fields",
            index=2,
            kicker="ZOOMED PLATE · FIELDS:TOPOGRAPHY",
            heading="Semantic Concept Wells & Topographic Contours",
            prose=(
                f"Zoomed PC1 × PC2 semantic floor topography mapping emergent concept fields and contour depth "
                f"under {regime_id} prompting with reasoning={effort}. Polytope topology: {kpis.get('polytope_topology') or 'n/a'}, "
                f"max subspace rotation: {_fmt(kpis.get('max_frame_rotation_deg'), 1)}°."
            ),
            insight_takeaway=(
                "Shows which discrete conceptual clusters pull speakers into shared basins vs. which speakers "
                "remain perched on distinct topographic ridges."
            ),
            style="fields",
            panel_id="topography",
            round_idx=inflection_idx,
            density="dossier",
            theme="paper",
            duration_sec=5.5,
            metrics=[
                {"label": "Path Len", "value": _fmt(kpis.get("centroid_path_length"), 2), "tone": "indigo"},
                {"label": "Max Rot", "value": f"{_fmt(kpis.get('max_frame_rotation_deg'), 1)}°", "tone": "ochre"},
                {"label": "Limit Cycle", "value": "YES" if kpis.get("limit_cycle_detected") else "NO", "tone": "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="04_zoom_manifold",
            index=3,
            kicker=f"ZOOMED PLATE · PATHS:MANIFOLD (ROUND {inflection_round})",
            heading="Zoomed Phase-Space Trajectories & Symmetry Breaking",
            prose=(
                f"Zoomed manifold inspection anchored at Round {inflection_round}. "
                f"Tracks each blind participant's directed semantic path across rounds, distinguishing "
                f"convergence trajectories from orthogonal reframing."
            ),
            insight_takeaway=(
                "Direct trajectory arrows anchor exactly which round and participant initiated convergence or divergence."
            ),
            style="paths",
            panel_id="manifold",
            round_idx=inflection_idx,
            density="dossier",
            theme="paper",
            duration_sec=5.5,
            metrics=[
                {"label": "|λ₂|", "value": l2_str, "tone": "indigo"},
                {"label": "T_cert", "value": str(kpis.get("final_t_cert") or "n/a"), "tone": "ochre"},
                {"label": "Fit Conf", "value": _fmt(kpis.get("koopman_fit_confidence"), 2), "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="05_zoom_integrity_stances",
            index=4,
            kicker="ZOOMED PLATE · INTEGRITY:STANCES (HYBRID NLI PROPOSITION)",
            heading="Proposition Stance Polarity & False-Consensus Audit",
            prose=(
                f"Hybrid ONNX NLI stance projection against proposition: \"{proposition}\". "
                f"Integrity verdict: {kpis.get('integrity_verdict') or 'n/a'} | False-consensus risk={fcr} | "
                f"Evidence Collapse Point (ECP)={ecp_lbl}.{reas_note}"
            ),
            insight_takeaway=(
                "Comparing NLI stance trajectories against dense embedding proximity exposes polite false consensus—"
                "when speakers sound aligned stylistically while holding unresolved substantive tension."
            ),
            style="integrity",
            panel_id="stances",
            density="dossier",
            theme="paper",
            duration_sec=6.0,
            verbatim_quote=q_reas,
            metrics=[
                {"label": "FCR", "value": fcr, "tone": "terracotta"},
                {"label": "ECP", "value": ecp_lbl, "tone": "ochre"},
                {"label": "Verdict", "value": str(kpis.get("integrity_verdict") or "n/a")[:18], "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="06_zoom_channels_kstar",
            index=5,
            kicker="ZOOMED PLATE · RIBBONS:OVERLAP_KSTAR",
            heading="Effective Reasoning Channels (K*) & Collapse Profile",
            prose=(
                f"Centered effective reasoning channels evolved from K*_Δ={k_init} to {k_term} "
                f"(utilization={_fmt(kpis.get('utilization_terminal'), 2)} across N={n_spk} participants). "
                f"Two-axis interaction audit: Cohesion Δ_cross={coh}, Directed Uptake Δ_rev={dir_v} "
                f"({kpis.get('echo_regime') or 'n/a'})."
            ),
            insight_takeaway=(
                "Tracks whether multi-agent dialogue preserves distinct reasoning subspaces or collapses into a single "
                "homogeneous channel (K*_Δ → 1.0) driven by shared-prior autocorrelation."
            ),
            style="ribbons",
            panel_id="overlap_kstar",
            density="dossier",
            theme="paper",
            duration_sec=6.0,
            verbatim_quote=q_end,
            metrics=[
                {"label": "K*_Δ Term", "value": k_term, "tone": "viridian"},
                {"label": "Cohesion", "value": coh, "tone": "indigo"},
                {"label": "Direction", "value": dir_v, "tone": "terracotta"},
            ],
        ),
    ]

    return StoryDocument(
        story_id=f"llm_dyn_{run_id}",
        title=f"{config_id} · {topic_title}",
        subtitle=f"{cfg_stamp} · Question: {question}",
        kicker=f"KLENS LATENT DYNAMICS WALKTHROUGH · {tier} TIER · {regime_id.upper()}",
        abstract=(
            f"Zoomed-in Koopman spectral, geometric, channel-diversity, and hybrid NLI stance evaluation of "
            f"{config_id} ({slug_str}) over {n_rounds} synchronous rounds on \"{question}\"."
        ),
        paper_ids=["2608.05956", "2610.28285", "2602.03794", "2612.03780", "2605.15343"],
        epistemic_caveat=(
            "Empirical Koopman timescales are conditioned on finite-horizon walk-forward fit confidence; "
            "dense embeddings reflect both substantive stance and model-family stylistic priors, cross-checked via hybrid NLI."
        ),
        default_dataset=str(meta.get("public_path") or ""),
        beats=beats,
    )


def evaluate_single_run(
    meta_path: Path,
    out_dir: Path,
    *,
    primary_backbone: str = "minilm",
    secondary_backbone: Optional[str] = "bge-base",
    render_walkthrough: bool = False,
    renderer: Optional[HeadlessSvgRenderer] = None,
    cohort_collector: Optional[List[Tuple[Dict[str, Any], CausalTraceRecord]]] = None,
) -> Dict[str, Any]:
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    run_id = str(meta["run_id"])
    public_path = Path(meta["public_path"])
    public_turns = json.loads(public_path.read_text(encoding="utf-8"))

    eval_dir = out_dir / "eval"
    bundles_dir = out_dir / "bundles"
    eval_dir.mkdir(parents=True, exist_ok=True)
    bundles_dir.mkdir(parents=True, exist_ok=True)

    req_primary = AnalysisRequest(
        transcript_path=str(public_path),
        encoder_mode="hybrid",
        backbone=primary_backbone,
        proposition=meta["proposition"],
        threshold_mode="adaptive",
        title=f"{meta['config_id']} · {meta['topic_title']} ({meta['regime_id']})",
        domain="llm_debate",
    )
    res_primary = run_analysis(req_primary)
    bundle_path = bundles_dir / f"{run_id}.klens.json"
    save_klens_bundle(res_primary.bundle, str(bundle_path))
    kpis_primary = _extract_bundle_kpis(res_primary, backbone=primary_backbone)
    if cohort_collector is not None and res_primary.state is not None:
        cohort_collector.append(
            (
                meta,
                CausalTraceRecord(
                    trace_id=run_id,
                    state=res_primary.state,
                    topic=str(meta.get("topic_id") or ""),
                ),
            )
        )

    kpis_secondary: Optional[Dict[str, Any]] = None
    if secondary_backbone and secondary_backbone != primary_backbone:
        req_sec = AnalysisRequest(
            transcript_path=str(public_path),
            encoder_mode="hybrid",
            backbone=secondary_backbone,
            proposition=meta["proposition"],
            threshold_mode="adaptive",
            title=req_primary.title,
            domain="llm_debate",
        )
        res_sec = run_analysis(req_sec)
        kpis_secondary = _extract_bundle_kpis(res_sec, backbone=secondary_backbone)

    reasoning_kpis: Optional[Dict[str, Any]] = None
    reasoning_turns: Optional[List[Dict[str, Any]]] = None
    reasoning_gap: Optional[Dict[str, Optional[float]]] = None
    res_reasoning: Optional[AnalysisResult] = None
    r_path_raw = meta.get("reasoning_path")
    if meta.get("has_reasoning_trace") and r_path_raw and Path(r_path_raw).is_file():
        reasoning_turns = json.loads(Path(r_path_raw).read_text(encoding="utf-8"))
        try:
            req_reas = AnalysisRequest(
                transcript_path=str(r_path_raw),
                encoder_mode="hybrid",
                backbone=primary_backbone,
                proposition=meta["proposition"],
                threshold_mode="adaptive",
                title=f"{meta['config_id']} [PRIVATE REASONING] · {meta['topic_title']}",
                domain="llm_reasoning",
            )
            res_reasoning = run_analysis(req_reas)
            reas_bundle_path = bundles_dir / f"{run_id}.reasoning.klens.json"
            save_klens_bundle(res_reasoning.bundle, str(reas_bundle_path))
            reasoning_kpis = _extract_bundle_kpis(res_reasoning, backbone=primary_backbone)

            def _diff(key: str) -> Optional[float]:
                a = _safe_float(reasoning_kpis.get(key)) if reasoning_kpis else None
                b = _safe_float(kpis_primary.get(key))
                return round(a - b, 5) if (a is not None and b is not None) else None

            reasoning_gap = {
                "delta_k_star_delta_terminal": _diff("k_star_delta_terminal"),
                "delta_lambda2": _diff("final_lambda2"),
                "delta_false_consensus_risk": _diff("false_consensus_risk"),
                "delta_rms_contraction_ratio": _diff("rms_contraction_ratio"),
                "delta_mean_effective_rank": _diff("mean_effective_rank"),
            }
        except Exception as exc:
            reasoning_kpis = {"error": str(exc)}

    walkthrough_artifacts: Dict[str, Any] = {}
    if render_walkthrough:
        wt_dir = out_dir / "walkthroughs" / run_id
        wt_dir.mkdir(parents=True, exist_ok=True)
        story = build_trace_story(
            meta,
            kpis_primary,
            public_turns,
            reasoning_kpis=reasoning_kpis if (reasoning_kpis and "error" not in reasoning_kpis) else None,
            reasoning_turns=reasoning_turns,
            backbone=primary_backbone,
        )
        active_renderer = renderer or HeadlessSvgRenderer()
        owns_renderer = renderer is None
        try:
            plates_manifest = compile_monograph_screenshots(
                story,
                res_primary.bundle,
                str(wt_dir / "zoomed_plates"),
                png_scale=2.0,
                renderer=active_renderer,
            )
            mono_html_path = wt_dir / f"{run_id}_monograph.html"
            compile_monograph_html(
                story,
                res_primary.bundle,
                output_path=str(mono_html_path),
                renderer=active_renderer,
            )
            video_mp4 = wt_dir / f"{run_id}_walkthrough.mp4"
            slides_dir = wt_dir / "slides"
            video_meta = compile_monograph_video(
                story,
                res_primary.bundle,
                str(video_mp4),
                slides_out_dir=str(slides_dir),
                renderer=active_renderer,
            )
            journey_html = wt_dir / f"{run_id}_journey.html"
            folio_html = wt_dir / f"{run_id}_folio.html"
            export_furnas_html(res_primary, str(journey_html), default_surface="journey")
            export_furnas_html(res_primary, str(folio_html), default_surface="folio")

            journey_media: Dict[str, Any] = {}
            node_bin = shutil.which("node")
            rec_script = Path(__file__).resolve().parent / "record_3d_journey_wells.mjs"
            if node_bin and rec_script.is_file():
                j_proc = subprocess.run(
                    [
                        node_bin,
                        str(rec_script),
                        "--single",
                        str(journey_html),
                        str(wt_dir),
                        run_id,
                        str(int(meta.get("rounds") or 12)),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if j_proc.returncode == 0:
                    journey_media = {
                        "journey_wells_mp4": str(wt_dir / f"{run_id}_journey_wells.mp4"),
                        "journey_daylight_png": str(wt_dir / f"{run_id}_journey_daylight.png"),
                        "journey_zoom_wells_png": str(wt_dir / f"{run_id}_journey_zoom_wells.png"),
                        "journey_dusk_png": str(wt_dir / f"{run_id}_journey_dusk.png"),
                    }

            walkthrough_artifacts = {
                "dir": str(wt_dir),
                "monograph_html": str(mono_html_path),
                "journey_html": str(journey_html),
                "folio_html": str(folio_html),
                "video_mp4": str(video_mp4),
                "video_duration_sec": video_meta.get("duration_sec"),
                "slides_dir": str(slides_dir),
                "zoomed_plates_manifest": plates_manifest.get("manifest_path"),
                "zoomed_figures": plates_manifest.get("figures"),
                **journey_media,
            }

            if res_reasoning is not None and reasoning_kpis and "error" not in reasoning_kpis and reasoning_turns:
                reas_story = build_trace_story(
                    {**meta, "run_id": f"{run_id}_reasoning", "config_id": f"{meta['config_id']} [PRIVATE REASONING]"},
                    reasoning_kpis,
                    reasoning_turns,
                    backbone=primary_backbone,
                )
                reas_video = wt_dir / f"{run_id}_reasoning_walkthrough.mp4"
                reas_slides = wt_dir / "reasoning_slides"
                compile_monograph_video(
                    reas_story,
                    res_reasoning.bundle,
                    str(reas_video),
                    slides_out_dir=str(reas_slides),
                    renderer=active_renderer,
                )
                walkthrough_artifacts["reasoning_video_mp4"] = str(reas_video)
                walkthrough_artifacts["reasoning_slides_dir"] = str(reas_slides)
        finally:
            if owns_renderer:
                active_renderer.close()

    record: Dict[str, Any] = {
        "run_id": run_id,
        "phase": meta["phase"],
        "tier": meta["tier"],
        "config_id": meta["config_id"],
        "topic_id": meta["topic_id"],
        "topic_category": meta["topic_category"],
        "regime_id": meta["regime_id"],
        "seed": meta["seed"],
        "n_speakers": meta["n_speakers"],
        "rounds": meta["rounds"],
        "reasoning_effort": meta["reasoning_effort"],
        "coupled": meta["coupled"],
        "speaker_models": meta["speaker_models"],
        "providers_seen": meta["providers_seen"],
        "reasoning_kinds": meta["reasoning_kinds"],
        "has_reasoning_trace": meta["has_reasoning_trace"],
        "usage_summary": meta["usage_summary"],
        "bundle_path": str(bundle_path),
        "primary": kpis_primary,
        "secondary": kpis_secondary,
        "reasoning": reasoning_kpis,
        "reasoning_gap": reasoning_gap,
        "walkthrough": walkthrough_artifacts,
    }
    (eval_dir / f"{run_id}.eval.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def build_side_by_side_video(
    left_mp4: Path,
    right_mp4: Path,
    output_mp4: Path,
    *,
    left_label: str = "Run A",
    right_label: str = "Run B",
) -> Optional[Dict[str, Any]]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg or not left_mp4.is_file() or not right_mp4.is_file():
        return None
    output_mp4.parent.mkdir(parents=True, exist_ok=True)
    filter_complex = (
        "[0:v]scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2:color=#FBF9F5[l];"
        "[1:v]scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2:color=#FBF9F5[r];"
        "[l][r]hstack=inputs=2[v]"
    )
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(left_mp4),
        "-i",
        str(right_mp4),
        "-filter_complex",
        filter_complex,
        "-map",
        "[v]",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output_mp4),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg side-by-side failed: {proc.stderr.strip()}")
    return {
        "output_mp4": str(output_mp4),
        "left": left_label,
        "right": right_label,
        "size_bytes": int(output_mp4.stat().st_size),
    }


def evaluate_cohort_two_axis(
    collected: Sequence[Tuple[Dict[str, Any], CausalTraceRecord]],
    out_dir: Path,
) -> Dict[str, Any]:
    if len(collected) < 2:
        return {}
    reports_dir = out_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)

    groups: Dict[str, List[CausalTraceRecord]] = {"ALL_TRACES": [rec for _, rec in collected]}
    for meta, rec in collected:
        groups.setdefault(f"config:{meta['config_id']}", []).append(rec)
        groups.setdefault(f"regime:{meta['regime_id']}", []).append(rec)
        groups.setdefault(f"topic:{meta['topic_id']}", []).append(rec)

    out: Dict[str, Any] = {}
    for gname, recs in sorted(groups.items()):
        if len(recs) < 2:
            continue
        try:
            pl = evaluate_causal_echo_and_placebos(recs, n_boot=200, seed=42, apply_loto_centering=True)
            lag1 = (pl.get("by_lag") or {}).get("1") or {}
            two_axis = pl.get("two_axis_summary") or {}
            out[gname] = {
                "n_traces": len(recs),
                "cohesion": lag1.get("cohesion"),
                "directionality": lag1.get("directionality"),
                "regime_label": two_axis.get("regime_label"),
                "implied_alpha_95_upper_bound": two_axis.get("implied_alpha_95_upper_bound"),
            }
        except Exception as exc:
            out[gname] = {"n_traces": len(recs), "error": str(exc)}

    (reports_dir / "cohort_placebos.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


def write_summary_tables(
    eval_records: Sequence[Dict[str, Any]],
    out_dir: Path,
    *,
    cohort_placebos: Optional[Dict[str, Any]] = None,
) -> Dict[str, str]:
    reports_dir = out_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    csv_path = reports_dir / "summary_metrics.csv"
    json_path = reports_dir / "summary_metrics.json"
    md_path = reports_dir / "EXPERIMENT_REPORT.md"

    fieldnames = [
        "run_id",
        "phase",
        "tier",
        "config_id",
        "topic_id",
        "regime_id",
        "seed",
        "n_speakers",
        "rounds",
        "reasoning_effort",
        "coupled",
        "cost_usd",
        "reasoning_tokens",
        "cached_tokens",
        "regime_label",
        "channel_regime",
        "final_lambda2",
        "final_t_cert",
        "koopman_fit_confidence",
        "k_star_delta_initial",
        "k_star_delta_terminal",
        "utilization_terminal",
        "rms_contraction_ratio",
        "false_consensus_risk",
        "evidence_collapse_round",
        "stance_initial",
        "stance_terminal",
        "stance_mean",
        "centroid_path_length",
        "limit_cycle_detected",
        "mean_effective_rank",
        "mean_anchor_score",
        "mean_orbiter_score",
        "mean_radial_velocity",
        "mean_reframer_score",
        "cohesion_delta_cross",
        "directionality_delta_rev",
        "bge_lambda2",
        "bge_k_star_delta_terminal",
        "reas_k_star_delta_terminal",
        "reas_gap_k_star_delta",
        "reas_gap_lambda2",
    ]

    rows: List[Dict[str, Any]] = []
    for rec in eval_records:
        p = rec.get("primary") or {}
        s = rec.get("secondary") or {}
        r = rec.get("reasoning") or {}
        rg = rec.get("reasoning_gap") or {}
        u = rec.get("usage_summary") or {}
        rows.append(
            {
                "run_id": rec["run_id"],
                "phase": rec["phase"],
                "tier": rec["tier"],
                "config_id": rec["config_id"],
                "topic_id": rec["topic_id"],
                "regime_id": rec["regime_id"],
                "seed": rec["seed"],
                "n_speakers": rec["n_speakers"],
                "rounds": rec["rounds"],
                "reasoning_effort": rec["reasoning_effort"],
                "coupled": rec["coupled"],
                "cost_usd": u.get("cost_usd"),
                "reasoning_tokens": u.get("reasoning_tokens"),
                "cached_tokens": u.get("cached_tokens"),
                "regime_label": p.get("regime_label"),
                "channel_regime": p.get("channel_regime"),
                "final_lambda2": p.get("final_lambda2"),
                "final_t_cert": p.get("final_t_cert"),
                "koopman_fit_confidence": p.get("koopman_fit_confidence"),
                "k_star_delta_initial": p.get("k_star_delta_initial"),
                "k_star_delta_terminal": p.get("k_star_delta_terminal"),
                "utilization_terminal": p.get("utilization_terminal"),
                "rms_contraction_ratio": p.get("rms_contraction_ratio"),
                "false_consensus_risk": p.get("false_consensus_risk"),
                "evidence_collapse_round": p.get("evidence_collapse_round"),
                "stance_initial": p.get("stance_initial"),
                "stance_terminal": p.get("stance_terminal"),
                "stance_mean": p.get("stance_mean"),
                "centroid_path_length": p.get("centroid_path_length"),
                "limit_cycle_detected": p.get("limit_cycle_detected"),
                "mean_effective_rank": p.get("mean_effective_rank"),
                "mean_anchor_score": p.get("mean_anchor_score"),
                "mean_orbiter_score": p.get("mean_orbiter_score"),
                "mean_radial_velocity": p.get("mean_radial_velocity"),
                "mean_reframer_score": p.get("mean_reframer_score"),
                "cohesion_delta_cross": p.get("cohesion_delta_cross"),
                "directionality_delta_rev": p.get("directionality_delta_rev"),
                "bge_lambda2": s.get("final_lambda2"),
                "bge_k_star_delta_terminal": s.get("k_star_delta_terminal"),
                "reas_k_star_delta_terminal": r.get("k_star_delta_terminal") if isinstance(r, dict) else None,
                "reas_gap_k_star_delta": rg.get("delta_k_star_delta_terminal") if isinstance(rg, dict) else None,
                "reas_gap_lambda2": rg.get("delta_lambda2") if isinstance(rg, dict) else None,
            }
        )

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    json_path.write_text(json.dumps(rows, indent=2), encoding="utf-8")

    md_lines = [
        "# KLens Multi-LLM Conversational Dynamics Experiment Report",
        "",
        f"Evaluated **{len(rows)}** traces.",
        "",
        "## Summary Telemetry Matrix",
        "",
        "| Run ID | Config | Topic | Regime | `|λ₂|` | `K*_Δ` (init→term) | RMS Ratio | FCR | ECP | Cohesion | Dir (`Δ_rev`) | Reas Gap `ΔK*_Δ` | Cost |",
        "| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for row in rows:
        md_lines.append(
            f"| `{row['run_id']}` | {row['config_id']} | {row['topic_id']} | {row['regime_id']} | "
            f"{_fmt(row['final_lambda2'], 3)} | {_fmt(row['k_star_delta_initial'], 2)}→{_fmt(row['k_star_delta_terminal'], 2)} | "
            f"{_fmt(row['rms_contraction_ratio'], 2)} | {_fmt(row['false_consensus_risk'], 2)} | "
            f"{row['evidence_collapse_round'] if row['evidence_collapse_round'] is not None else '—'} | "
            f"{_fmt(row['cohesion_delta_cross'], 3)} | {_fmt(row['directionality_delta_rev'], 3)} | "
            f"{_fmt(row['reas_gap_k_star_delta'], 2)} | \\${_fmt(row['cost_usd'], 4)} |"
        )

    wt_records = [rec for rec in eval_records if rec.get("walkthrough")]
    if wt_records:
        md_lines.extend(["", "## Zoomed Screenshots, Explanations & Timed Video Walkthroughs", ""])
        for rec in wt_records:
            wt = rec["walkthrough"]
            md_lines.append(f"### `{rec['run_id']}` ({rec['config_id']} · {rec['topic_id']} · {rec['regime_id']})")
            md_lines.append(
                f"- **Timed Video Walkthrough:** `{wt.get('video_mp4')}` ({wt.get('video_duration_sec')}s)"
            )
            if wt.get("reasoning_video_mp4"):
                md_lines.append(f"- **Private Reasoning Walkthrough:** `{wt.get('reasoning_video_mp4')}`")
            md_lines.append(f"- **Interactive HTMLs:** Monograph `{wt.get('monograph_html')}` · 3D Journey `{wt.get('journey_html')}` · 2D Folio `{wt.get('folio_html')}`")
            for fig in wt.get("zoomed_figures") or []:
                md_lines.append(f"\n#### {fig['heading']} (`{fig['style']}` / `{fig.get('panel_id') or 'broadsheet'}`)")
                md_lines.append(f"- **Image:** `{fig['png_path']}`")
                md_lines.append(f"- **Description:** {fig['prose']}")
                md_lines.append(f"- **Explanation:** {fig['insight_takeaway']}")
            md_lines.append("")

    if cohort_placebos:
        md_lines.extend(
            [
                "",
                "## Cohort-Level Two-Axis Interaction Audit (LOTO-Centered Cohesion vs. Directionality)",
                "",
                "| Cohort | Traces | Cohesion (`Δ_cross`, p) | Directionality (`Δ_rev`, p) | Implied `α_95%` UB | Regime |",
                "| :--- | :---: | :---: | :---: | :---: | :--- |",
            ]
        )
        for gname, gdata in cohort_placebos.items():
            if "error" in gdata:
                continue
            coh_d = gdata.get("cohesion") or {}
            dir_d = gdata.get("directionality") or {}
            md_lines.append(
                f"| `{gname}` | {gdata.get('n_traces')} | "
                f"{_fmt(coh_d.get('diff'), 4)} (p={_fmt(coh_d.get('p_boot'), 3)}) | "
                f"{_fmt(dir_d.get('diff'), 4)} (p={_fmt(dir_d.get('p_boot'), 3)}) | "
                f"{_fmt(gdata.get('implied_alpha_95_upper_bound'), 3)} | {gdata.get('regime_label') or 'n/a'} |"
            )

    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return {"csv": str(csv_path), "json": str(json_path), "markdown": str(md_path)}
