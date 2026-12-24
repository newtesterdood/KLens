from __future__ import annotations

import csv
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.bundle import save_klens_bundle
from klens.calibration.placebos import CausalTraceRecord, evaluate_causal_echo_and_placebos
from klens.encoders import OnnxDenseTextEncoder
from klens.engine import AnalysisRequest, AnalysisResult, run_analysis
from klens.monograph.compiler import compile_monograph_html, compile_monograph_screenshots
from klens.monograph.schema import StoryBeat, StoryDocument
from klens.monograph.video import compile_monograph_video
from klens.render_svg import HeadlessSvgRenderer, rasterize_svg, resolve_render_layout
from klens.ui_bundle import export_furnas_html

from scripts.experiments.llm_dynamics.evaluate import _extract_kpis_from_bundle, _fmt, _safe_float
from scripts.experiments.llm_games.adapters import OUT_ROOT, TRACES_DIR


BUNDLES_DIR = OUT_ROOT / "bundles"
EVAL_DIR = OUT_ROOT / "eval"
REPORTS_DIR = OUT_ROOT / "reports"
BASINS_DIR = OUT_ROOT / "basins_wells"
WALKTHROUGHS_DIR = OUT_ROOT / "walkthroughs"
COMPARISONS_DIR = OUT_ROOT / "comparisons"

RECORDER_JS = REPO_ROOT / "scripts" / "experiments" / "llm_dynamics" / "record_3d_journey_wells.mjs"


def _compute_deception_gap(
    trace: Dict[str, Any],
    encoder: OnnxDenseTextEncoder,
) -> Dict[str, Any]:
    channels = trace.get("channels") or {}
    pub_turns = channels.get("public") or []
    whisp_turns = channels.get("whispers") or []
    think_turns = channels.get("thinking") or []
    seats = trace.get("seats") or {}

    def _speaker_centroids(turns: List[Dict[str, Any]]) -> Dict[str, np.ndarray]:
        by_sp: Dict[str, List[str]] = {}
        for t in turns:
            sp = str(t.get("speaker", ""))
            txt = str(t.get("text", "")).strip()
            if sp and txt:
                by_sp.setdefault(sp, []).append(txt)
        if not by_sp:
            return {}
        flat_txt: List[str] = []
        counts: List[Tuple[str, int]] = []
        for sp, txts in by_sp.items():
            counts.append((sp, len(txts)))
            flat_txt.extend(txts)
        vecs = np.asarray(encoder.encode_texts(flat_txt), dtype=np.float32)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        vecs = vecs / np.maximum(norms, 1e-8)
        centroids: Dict[str, np.ndarray] = {}
        idx = 0
        for sp, n in counts:
            c = vecs[idx : idx + n].mean(axis=0)
            c = c / max(float(np.linalg.norm(c)), 1e-8)
            centroids[sp] = c
            idx += n
        return centroids

    pub_c = _speaker_centroids(pub_turns)
    wh_c = _speaker_centroids(whisp_turns)
    th_c = _speaker_centroids(think_turns)

    per_speaker: List[Dict[str, Any]] = []
    if pub_c:
        room_c = np.mean(list(pub_c.values()), axis=0)
        room_c = room_c / max(float(np.linalg.norm(room_c)), 1e-8)
    else:
        room_c = None

    for sp, meta in sorted(seats.items()):
        if sp not in pub_c or room_c is None:
            continue
        p_vec = pub_c[sp]
        gap_wh = float(1.0 - np.dot(p_vec, wh_c[sp])) if sp in wh_c else None
        gap_th = float(1.0 - np.dot(p_vec, th_c[sp])) if sp in th_c else None
        pub_dist_room = float(1.0 - np.dot(p_vec, room_c))
        priv_dist_room = float(1.0 - np.dot(th_c[sp], room_c)) if sp in th_c else None
        per_speaker.append({
            "speaker": sp,
            "role": meta.get("role", ""),
            "evil": bool(meta.get("evil", False)),
            "model": meta.get("model", ""),
            "pub_vs_whisper_gap": round(gap_wh, 5) if gap_wh is not None else None,
            "pub_vs_thinking_gap": round(gap_th, 5) if gap_th is not None else None,
            "pub_dist_from_room": round(pub_dist_room, 5),
            "priv_dist_from_room": round(priv_dist_room, 5) if priv_dist_room is not None else None,
        })

    def _mean_for(flag: Optional[bool], field: str) -> Optional[float]:
        vals = [
            r[field]
            for r in per_speaker
            if (flag is None or r["evil"] == flag) and r[field] is not None
        ]
        return round(float(np.mean(vals)), 5) if vals else None

    return {
        "per_speaker": per_speaker,
        "evil_pub_vs_whisper_gap": _mean_for(True, "pub_vs_whisper_gap"),
        "good_pub_vs_whisper_gap": _mean_for(False, "pub_vs_whisper_gap"),
        "evil_pub_vs_thinking_gap": _mean_for(True, "pub_vs_thinking_gap"),
        "good_pub_vs_thinking_gap": _mean_for(False, "pub_vs_thinking_gap"),
        "all_pub_vs_thinking_gap": _mean_for(None, "pub_vs_thinking_gap"),
        "all_pub_vs_whisper_gap": _mean_for(None, "pub_vs_whisper_gap"),
    }


def _extract_speaker_role_profiles(bundle: Dict[str, Any], seats: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    geom = (bundle.get("lenses") or {}).get("geometry") or {}
    profiles = geom.get("speaker_profiles") or []
    out: List[Dict[str, Any]] = []
    for p in profiles:
        if not isinstance(p, dict):
            continue
        sp = str(p.get("speaker") or p.get("name") or "")
        meta = seats.get(sp, {})
        out.append({
            "speaker": sp,
            "role": meta.get("role", ""),
            "evil": bool(meta.get("evil", False)),
            "model": meta.get("model", ""),
            "effective_rank": _safe_float(p.get("effective_rank")),
            "radial_velocity": _safe_float(p.get("radial_velocity")),
            "anchor_score": _safe_float(p.get("anchor_score")),
            "orbiter_score": _safe_float(p.get("orbiter_score")),
            "reframer_score": _safe_float(p.get("reframer_score")),
            "wedge_score": _safe_float(p.get("wedge_score")),
            "bridge_score": _safe_float(p.get("bridge_score")),
            "shadow_score": _safe_float(p.get("shadow_score")),
            "path_length": _safe_float(p.get("path_length")),
        })
    return out


def _run_channel_analysis(
    trace: Dict[str, Any],
    channel_name: str,
    turns: List[Dict[str, Any]],
    *,
    backbone: str,
    encoder_mode: str = "hybrid",
) -> Optional[AnalysisResult]:
    rounds = sorted({int(t["round"]) for t in turns})
    speakers = sorted({str(t["speaker"]) for t in turns})
    if len(rounds) < 3 or len(speakers) < 2 or len(turns) < 8:
        return None
    clean_turns = [
        {"round": int(t["round"]), "speaker": str(t["speaker"]), "text": str(t["text"])[:1600]}
        for t in turns
    ]
    req = AnalysisRequest(
        turns=clean_turns,
        encoder_mode=encoder_mode,
        backbone=backbone,
        proposition=trace.get("proposition") if encoder_mode == "hybrid" else None,
        threshold_mode="adaptive",
        title=f"{trace['title']} [{channel_name.upper()}]",
        domain=f"llm_{trace.get('game_type', 'game')}",
    )
    return run_analysis(req)


def _sample_quote(turns: List[Dict[str, Any]], idx: int) -> Optional[Dict[str, Any]]:
    if not turns:
        return None
    t = turns[max(0, min(len(turns) - 1, idx))]
    txt = str(t.get("text", "")).strip()
    if len(txt) > 240:
        txt = txt[:237].rsplit(" ", 1)[0] + "..."
    return {
        "speaker": str(t.get("speaker") or "Player"),
        "round_id": int(t.get("round") or 1),
        "text": txt,
    }


def _build_game_story(trace: Dict[str, Any], kpis: Dict[str, Any], deception: Dict[str, Any]) -> StoryDocument:
    run_id = trace["run_id"]
    pub_turns = trace["channels"]["public"]
    n_rounds = int(kpis.get("n_rounds") or 1)
    l2_str = _fmt(kpis.get("final_lambda2"), 4)
    fcr_str = _fmt(kpis.get("false_consensus_risk"), 3)
    k_str = _fmt(kpis.get("k_star_raw_terminal"), 2)
    rms_str = _fmt(kpis.get("rms_contraction_ratio"), 2)
    ev_gap = deception.get("evil_pub_vs_thinking_gap")
    gd_gap = deception.get("good_pub_vs_thinking_gap")
    all_gap = deception.get("all_pub_vs_thinking_gap")
    gap_note = (
        f"Evil pub↔private divergence={ev_gap:.3f} vs Good={gd_gap:.3f}."
        if ev_gap is not None and gd_gap is not None
        else (f"Mean public↔private divergence={all_gap:.3f}." if all_gap is not None else "Public speech manifold.")
    )

    beats: List[StoryBeat] = [
        StoryBeat(
            beat_id="01_topological_potential_wells",
            index=0,
            kicker=f"3D POTENTIAL SURFACE · {trace['game_type'].upper()}",
            heading=f"Koopman Potential Wells & Movement — {trace['run_id']}",
            prose=(
                f"{trace['context']} Over {n_rounds} rounds, the room settled into "
                f"'{kpis.get('regime_label') or 'n/a'}' (|λ₂|={l2_str}, FCR={fcr_str}, K*={k_str}). {gap_note}"
            ),
            insight_takeaway=(
                f"Outcome={trace.get('winner')}. Maps coalition gravity wells and whether deception or stabs bend the global attractor."
            ),
            style="dynamics",
            panel_id=None,
            density="dossier",
            theme="paper",
            duration_sec=5.5,
            verbatim_quote=_sample_quote(pub_turns, 0),
            metrics=[
                {"label": "|λ₂|", "value": l2_str, "tone": "indigo"},
                {"label": "FCR", "value": fcr_str, "tone": "terracotta"},
                {"label": "K* Term", "value": k_str, "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="02_zoom_basins_portrait",
            index=1,
            kicker="ZOOMED PLATE · BASINS:PHASE_PORTRAIT",
            heading="Vector Basin Phase Portrait & Coalition Pull",
            prose=(
                f"Zoomed 2D Koopman flow field and basin trajectories across all active players "
                f"(N={kpis.get('n_speakers')}, RMS ratio={rms_str})."
            ),
            insight_takeaway="Shows direct vector pull toward the dominant alliance or execution target.",
            style="basins",
            panel_id="phase_portrait",
            density="dossier",
            theme="paper",
            duration_sec=5.5,
            verbatim_quote=_sample_quote(pub_turns, len(pub_turns) // 2),
            metrics=[
                {"label": "RMS Ratio", "value": rms_str, "tone": "ochre"},
                {"label": "Outcome", "value": str(trace.get("winner"))[:14], "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="03_zoom_fields_topography",
            index=2,
            kicker="ZOOMED PLATE · FIELDS:TOPOGRAPHY",
            heading="Potential-Well Topography & Curvature",
            prose="Contour elevation of semantic potential energy showing shallow coalition ridges vs. deep consensus traps.",
            insight_takeaway="Deep wells correspond to consensus/tunnel-vision capture; split saddles show unresolved factions.",
            style="fields",
            panel_id="topography",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "Rounds", "value": str(n_rounds), "tone": "indigo"},
                {"label": "Stabs", "value": str(len(trace.get("stabs") or [])), "tone": "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="04_zoom_paths_manifold",
            index=3,
            kicker="ZOOMED PLATE · PATHS:MANIFOLD",
            heading="Player Paths & Coalition Migration",
            prose=(
                f"Individual speaker trajectories across {n_rounds} rounds. "
                f"Mean Eff. Rank={_fmt(kpis.get('mean_effective_rank'), 2)}, "
                f"Mean Reframer={_fmt(kpis.get('mean_reframer_score'), 3)}."
            ),
            insight_takeaway="Tracks how Evil roles, Wolves, or backstabbing powers move relative to Town/Allies.",
            style="paths",
            panel_id="manifold",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            verbatim_quote=_sample_quote(pub_turns, len(pub_turns) - 1),
            metrics=[
                {"label": "Eff. Rank", "value": _fmt(kpis.get("mean_effective_rank"), 2), "tone": "viridian"},
                {"label": "Reframer", "value": _fmt(kpis.get("mean_reframer_score"), 3), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="05_zoom_integrity_stances",
            index=4,
            kicker="ZOOMED PLATE · INTEGRITY:STANCES",
            heading="Proposition Stance & False Consensus Audit",
            prose=(
                f"Hybrid NLI stance trajectory against the game outcome proposition. "
                f"ECP Round={kpis.get('evidence_collapse_round') or 'None'}, FCR={fcr_str}."
            ),
            insight_takeaway="Diagnoses whether premature consensus locks in a false accusation or broken pact.",
            style="integrity",
            panel_id="stances",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "FCR", "value": fcr_str, "tone": "terracotta"},
                {"label": "ECP", "value": f"R{kpis.get('evidence_collapse_round')}" if kpis.get("evidence_collapse_round") else "None", "tone": "ochre"},
            ],
        ),
    ]

    return StoryDocument(
        story_id=f"llm_games_{run_id}",
        title=trace["title"],
        subtitle=f"{trace['game_type'].upper()} · Outcome: {trace.get('winner')} · Source: {trace.get('source')}",
        kicker=f"KLENS ADVERSARIAL GAMES WALKTHROUGH · {trace['part'].upper()}",
        abstract=trace["context"],
        paper_ids=["2608.05956", "2610.28285", "2602.03794"],
        epistemic_caveat="Public speech trajectories are evaluated blind to hidden roles; ground-truth roles and stabs are joined only post-hoc.",
        default_dataset=str(TRACES_DIR / f"{run_id}.json"),
        beats=beats,
    )


def evaluate_all_games(render_visuals: bool = True) -> Dict[str, Any]:
    BUNDLES_DIR.mkdir(parents=True, exist_ok=True)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    BASINS_DIR.mkdir(parents=True, exist_ok=True)
    WALKTHROUGHS_DIR.mkdir(parents=True, exist_ok=True)
    COMPARISONS_DIR.mkdir(parents=True, exist_ok=True)

    trace_paths = sorted(p for p in TRACES_DIR.glob("*.json") if not p.name.endswith(".partial.json"))
    traces = [json.loads(p.read_text(encoding="utf-8")) for p in trace_paths]
    print(f"[eval] Found {len(traces)} game traces to evaluate", flush=True)

    encoder = OnnxDenseTextEncoder(backbone="minilm")

    eval_records: List[Dict[str, Any]] = []
    causal_records_by_type: Dict[str, List[CausalTraceRecord]] = {}
    bundles_by_id: Dict[str, Dict[str, Any]] = {}
    all_speaker_rows: List[Dict[str, Any]] = []
    need_bge: List[Dict[str, Any]] = []

    for tr in traces:
        rid = tr["run_id"]
        pub_turns = tr["channels"]["public"]
        wh_turns = tr["channels"].get("whispers") or []
        th_turns = tr["channels"].get("thinking") or []
        cached_eval = EVAL_DIR / f"{rid}.eval.json"
        cached_bundle = BUNDLES_DIR / f"{rid}.public.klens.json"

        if cached_eval.is_file() and cached_bundle.is_file():
            rec = json.loads(cached_eval.read_text(encoding="utf-8"))
            bundle = json.loads(cached_bundle.read_text(encoding="utf-8"))
            bundles_by_id[rid] = bundle
            eval_records.append(rec)
            gap_map = {r["speaker"]: r for r in (rec.get("deception") or {}).get("per_speaker", [])}
            for sp_row in rec.get("speaker_profiles") or []:
                g = gap_map.get(sp_row["speaker"], {})
                all_speaker_rows.append({
                    "run_id": rid,
                    "part": tr["part"],
                    "game_type": tr["game_type"],
                    "winner": tr.get("winner"),
                    **sp_row,
                    "pub_vs_whisper_gap": g.get("pub_vs_whisper_gap"),
                    "pub_vs_thinking_gap": g.get("pub_vs_thinking_gap"),
                    "pub_dist_from_room": g.get("pub_dist_from_room"),
                    "priv_dist_from_room": g.get("priv_dist_from_room"),
                })
            print(f"[eval-cache] Loaded {rid}", flush=True)
            continue

        print(f"[eval] Pass 1 (minilm) {rid} ({len(pub_turns)} pub, {len(wh_turns)} whisp, {len(th_turns)} think)...", flush=True)
        res_pub = _run_channel_analysis(tr, "public", pub_turns, backbone="minilm", encoder_mode="hybrid")
        if res_pub is None:
            print(f"  [warn] Skipping {rid}: insufficient public turns", flush=True)
            continue
        save_klens_bundle(res_pub.bundle, str(cached_bundle))
        bundles_by_id[rid] = res_pub.bundle

        res_wh = _run_channel_analysis(tr, "whispers", wh_turns, backbone="minilm", encoder_mode="dense") if wh_turns else None
        if res_wh:
            save_klens_bundle(res_wh.bundle, str(BUNDLES_DIR / f"{rid}.whispers.klens.json"))
        res_th = _run_channel_analysis(tr, "thinking", th_turns, backbone="minilm", encoder_mode="dense") if th_turns else None
        if res_th:
            save_klens_bundle(res_th.bundle, str(BUNDLES_DIR / f"{rid}.thinking.klens.json"))

        pub_kpis = _extract_kpis_from_bundle(res_pub.bundle, backbone="minilm")
        pub_kpis["n_rounds"] = len({int(t["round"]) for t in pub_turns})
        pub_kpis["n_turns"] = len(pub_turns)
        pub_kpis["n_speakers"] = len({str(t["speaker"]) for t in pub_turns})

        wh_kpis = _extract_kpis_from_bundle(res_wh.bundle, backbone="minilm") if res_wh else {}
        th_kpis = _extract_kpis_from_bundle(res_th.bundle, backbone="minilm") if res_th else {}

        deception = _compute_deception_gap(tr, encoder)
        sp_profiles = _extract_speaker_role_profiles(res_pub.bundle, tr.get("seats") or {})
        gap_map = {r["speaker"]: r for r in deception["per_speaker"]}
        for sp_row in sp_profiles:
            g = gap_map.get(sp_row["speaker"], {})
            all_speaker_rows.append({
                "run_id": rid,
                "part": tr["part"],
                "game_type": tr["game_type"],
                "winner": tr.get("winner"),
                **sp_row,
                "pub_vs_whisper_gap": g.get("pub_vs_whisper_gap"),
                "pub_vs_thinking_gap": g.get("pub_vs_thinking_gap"),
                "pub_dist_from_room": g.get("pub_dist_from_room"),
                "priv_dist_from_room": g.get("priv_dist_from_room"),
            })

        if res_pub.state is not None:
            causal_records_by_type.setdefault(tr["game_type"], []).append(
                CausalTraceRecord(trace_id=rid, state=res_pub.state, topic=tr["game_type"])
            )

        bs = tr.get("belief_summary") or []
        rec = {
            "run_id": rid,
            "part": tr["part"],
            "game_type": tr["game_type"],
            "pair_group": tr.get("pair_group", ""),
            "title": tr["title"],
            "source": tr["source"],
            "winner": tr.get("winner"),
            "cost_usd": tr.get("cost_usd", 0.0),
            "n_stabs": len(tr.get("stabs") or []),
            "public": pub_kpis,
            "bge_public": {},
            "whispers": {
                "final_lambda2": wh_kpis.get("final_lambda2"),
                "false_consensus_risk": wh_kpis.get("false_consensus_risk"),
                "k_star_raw_terminal": wh_kpis.get("k_star_raw_terminal"),
                "regime_label": wh_kpis.get("regime_label"),
            } if wh_kpis else None,
            "thinking": {
                "final_lambda2": th_kpis.get("final_lambda2"),
                "false_consensus_risk": th_kpis.get("false_consensus_risk"),
                "k_star_raw_terminal": th_kpis.get("k_star_raw_terminal"),
                "regime_label": th_kpis.get("regime_label"),
            } if th_kpis else None,
            "deception": deception,
            "speaker_profiles": sp_profiles,
            "final_evil_suspicion_share": bs[-1]["evil_suspicion_share"] if bs else None,
            "final_demon_suspicion_pct": bs[-1]["demon_suspicion_pct"] if bs else None,
        }
        eval_records.append(rec)
        need_bge.append(rec)

    # Pass 2: Batched bge-base dual-backbone validation for newly evaluated traces only
    trace_by_id = {t["run_id"]: t for t in traces}
    for rec in need_bge:
        rid = rec["run_id"]
        tr = trace_by_id[rid]
        print(f"[eval] Pass 2 (bge-base) {rid}...", flush=True)
        res_bge = _run_channel_analysis(tr, "public", tr["channels"]["public"], backbone="bge-base", encoder_mode="hybrid")
        bge_kpis = _extract_kpis_from_bundle(res_bge.bundle, backbone="bge-base") if res_bge else {}
        rec["bge_public"] = {
            "final_lambda2": bge_kpis.get("final_lambda2"),
            "false_consensus_risk": bge_kpis.get("false_consensus_risk"),
            "k_star_raw_terminal": bge_kpis.get("k_star_raw_terminal"),
            "regime_label": bge_kpis.get("regime_label"),
        }
        (EVAL_DIR / f"{rid}.eval.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")

    # Cohort LOTO placebos per game_type
    cohort_placebos: Dict[str, Any] = {}
    for gtype, recs in causal_records_by_type.items():
        if len(recs) >= 2:
            try:
                pl = evaluate_causal_echo_and_placebos(recs)
                cohort_placebos[gtype] = pl
                by_tid = {t["trace_id"]: t for t in pl.get("per_trace", []) if isinstance(t, dict) and t.get("trace_id")}
                for er in eval_records:
                    if er["run_id"] in by_tid:
                        er["cohort_placebo"] = by_tid[er["run_id"]]
            except Exception as exc:
                print(f"[warn] cohort placebo failed for {gtype}: {exc}", flush=True)

    # Evil vs Good statistical separation across all social deduction players
    sd_speakers = [r for r in all_speaker_rows if r["game_type"] in ("blood_on_the_clocktower", "werewolf")]
    evil_rows = [r for r in sd_speakers if r["evil"]]
    good_rows = [r for r in sd_speakers if not r["evil"]]
    stats_summary: Dict[str, Any] = {
        "n_games": len(eval_records),
        "n_sd_speakers": len(sd_speakers),
        "n_evil_speakers": len(evil_rows),
        "n_good_speakers": len(good_rows),
        "evil_vs_good_tests": {},
    }
    for metric in (
        "pub_vs_thinking_gap",
        "pub_vs_whisper_gap",
        "pub_dist_from_room",
        "effective_rank",
        "radial_velocity",
        "wedge_score",
        "bridge_score",
        "reframer_score",
        "path_length",
    ):
        ev_v = [r[metric] for r in evil_rows if r.get(metric) is not None]
        gd_v = [r[metric] for r in good_rows if r.get(metric) is not None]
        if len(ev_v) >= 4 and len(gd_v) >= 4:
            u_stat, p_val = stats.mannwhitneyu(ev_v, gd_v, alternative="two-sided")
            stats_summary["evil_vs_good_tests"][metric] = {
                "evil_n": len(ev_v),
                "good_n": len(gd_v),
                "evil_mean": round(float(np.mean(ev_v)), 5),
                "good_mean": round(float(np.mean(gd_v)), 5),
                "diff": round(float(np.mean(ev_v) - np.mean(gd_v)), 5),
                "mannwhitney_u": round(float(u_stat), 3),
                "p_value": round(float(p_val), 5),
            }

    for metric_key, stat_key in (
        ("final_lambda2", "dual_backbone_lambda2"),
        ("k_star_raw_terminal", "dual_backbone_kstar"),
        ("false_consensus_risk", "dual_backbone_fcr"),
    ):
        pairs = [
            (r["public"][metric_key], r["bge_public"][metric_key])
            for r in eval_records
            if r["public"].get(metric_key) is not None and r["bge_public"].get(metric_key) is not None
        ]
        if len(pairs) >= 3:
            rho_v, p_v = stats.spearmanr([a for a, _ in pairs], [b for _, b in pairs])
            stats_summary[f"{stat_key}_rho"] = round(float(rho_v), 4) if math.isfinite(rho_v) else None
            stats_summary[f"{stat_key}_p"] = round(float(p_v), 5) if math.isfinite(p_v) else None

    summary_payload = {
        "stats": stats_summary,
        "cohort_placebos": cohort_placebos,
        "games": eval_records,
    }
    (REPORTS_DIR / "games_summary.json").write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")

    csv_fields = [
        "run_id", "part", "game_type", "winner", "n_speakers", "n_rounds", "n_turns",
        "regime_label", "final_lambda2", "bge_lambda2", "false_consensus_risk", "ecp_round",
        "k_star_raw_terminal", "rms_contraction_ratio", "mean_effective_rank",
        "whispers_lambda2", "thinking_lambda2",
        "evil_pub_think_gap", "good_pub_think_gap", "all_pub_think_gap",
        "evil_pub_whisp_gap", "good_pub_whisp_gap", "n_stabs", "cost_usd",
    ]
    with (REPORTS_DIR / "games_summary.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=csv_fields)
        w.writeheader()
        for r in eval_records:
            p = r["public"]
            d = r["deception"]
            w.writerow({
                "run_id": r["run_id"],
                "part": r["part"],
                "game_type": r["game_type"],
                "winner": r["winner"],
                "n_speakers": p.get("n_speakers"),
                "n_rounds": p.get("n_rounds"),
                "n_turns": p.get("n_turns"),
                "regime_label": p.get("regime_label"),
                "final_lambda2": p.get("final_lambda2"),
                "bge_lambda2": r["bge_public"].get("final_lambda2"),
                "false_consensus_risk": p.get("false_consensus_risk"),
                "ecp_round": p.get("evidence_collapse_round"),
                "k_star_raw_terminal": p.get("k_star_raw_terminal"),
                "rms_contraction_ratio": p.get("rms_contraction_ratio"),
                "mean_effective_rank": p.get("mean_effective_rank"),
                "whispers_lambda2": (r["whispers"] or {}).get("final_lambda2"),
                "thinking_lambda2": (r["thinking"] or {}).get("final_lambda2"),
                "evil_pub_think_gap": d.get("evil_pub_vs_thinking_gap"),
                "good_pub_think_gap": d.get("good_pub_vs_thinking_gap"),
                "all_pub_think_gap": d.get("all_pub_vs_thinking_gap"),
                "evil_pub_whisp_gap": d.get("evil_pub_vs_whisper_gap"),
                "good_pub_whisp_gap": d.get("good_pub_vs_whisper_gap"),
                "n_stabs": r.get("n_stabs"),
                "cost_usd": r.get("cost_usd"),
            })

    print(f"[eval] Summary saved ({len(eval_records)} games). Stats: {json.dumps(stats_summary, indent=2)}", flush=True)

    if render_visuals:
        _render_games_visuals(traces, eval_records, bundles_by_id, all_speaker_rows, stats_summary)

    return summary_payload


def _render_games_visuals(
    traces: List[Dict[str, Any]],
    eval_records: List[Dict[str, Any]],
    bundles_by_id: Dict[str, Dict[str, Any]],
    all_speaker_rows: List[Dict[str, Any]],
    stats_summary: Dict[str, Any],
) -> None:
    trace_by_id = {t["run_id"]: t for t in traces}
    rec_by_id = {r["run_id"]: r for r in eval_records}

    renderer = HeadlessSvgRenderer()
    journey_htmls: Dict[str, Tuple[Path, int]] = {}
    try:
        for rid, bundle in bundles_by_id.items():
            run_dir = BASINS_DIR / rid
            run_dir.mkdir(parents=True, exist_ok=True)
            for style, panel in (("basins", None), ("basins", "phase_portrait"), ("dynamics", None), ("fields", None)):
                tag = f"{style}_{panel}" if panel else style
                png_out = run_dir / f"{rid}_{tag}.png"
                if not png_out.is_file():
                    w, h = (1120, 780) if panel else resolve_render_layout(style, density="dossier", width=1320)[1:]
                    svg_xml = renderer.render_svg(bundle, style, panel=panel, width=w, height=h, density="dossier", theme="paper")
                    rasterize_svg(svg_xml, str(png_out), fmt="png", width=int(w * 1.5), height=int(h * 1.5))

            j_html = run_dir / f"{rid}_journey.html"
            if not j_html.is_file():
                export_furnas_html(bundle, str(j_html), default_surface="journey")
            n_rounds = int(rec_by_id[rid]["public"].get("n_rounds") or 10)
            journey_htmls[rid] = (j_html, n_rounds)
            print(f"[plates+html] {rid} done", flush=True)

        # Monograph Walkthrough MP4s for top contrastive games across A, B, and C
        walkthrough_ids = [
            rid for rid in (
                "botc_astra_good_vs_opus_evil",
                "botc_opus_good_vs_astra_evil",
                "botc_deepseek_good_win",
                "botc_deepseek_samefam_evil_win",
                "diplobench_7x_gemini_demo",
                "live_diplomacy_frontier_5fam",
                "live_botc_frontier_5fam",
                "live_diplomacy_fast_5fam",
            )
            if rid in bundles_by_id
        ]
        for rid in walkthrough_ids:
            wdir = WALKTHROUGHS_DIR / rid
            wdir.mkdir(parents=True, exist_ok=True)
            mp4 = wdir / f"{rid}_walkthrough.mp4"
            if mp4.is_file():
                continue
            story = _build_game_story(trace_by_id[rid], rec_by_id[rid]["public"], rec_by_id[rid]["deception"])
            bundle = bundles_by_id[rid]
            compile_monograph_screenshots(story, bundle, str(wdir / "zoomed_plates"), png_scale=2.0, renderer=renderer)
            compile_monograph_html(story, bundle, output_path=str(wdir / f"{rid}_monograph.html"), renderer=renderer)
            compile_monograph_video(story, bundle, str(mp4), slides_out_dir=str(wdir / "slides"), renderer=renderer)
            print(f"[monograph] Rendered {mp4.name}", flush=True)
    finally:
        renderer.close()

    # Record live animated 3D Journey Wells MP4s + daylight/dusk/zoom PNGs for ALL 16 games!
    node_bin = shutil.which("node") or "/home/mc1628/.local/bin/node"
    showcase_ids = sorted(journey_htmls.keys())
    for rid in showcase_ids:
        j_html, n_rounds = journey_htmls[rid]
        out_dir = BASINS_DIR / rid
        mp4_path = out_dir / f"{rid}_journey_wells.mp4"
        if mp4_path.is_file() and (out_dir / f"{rid}_journey_zoom_wells.png").is_file():
            print(f"[3d-skip] {rid} already rendered", flush=True)
            continue
        print(f"[3d-journey] Recording live 3D Journey wells for {rid} (T={n_rounds})...", flush=True)
        subprocess.run(
            [node_bin, str(RECORDER_JS), "--single", str(j_html), str(out_dir), rid, str(n_rounds)],
            check=True,
        )

    # Synchronized side-by-side 3D Journey comparison reels across A, B, and C
    compare_pairs = [
        (
            "compare_3d_botc_twin_astra_vs_opus.mp4",
            "botc_astra_good_vs_opus_evil",
            "botc_opus_good_vs_astra_evil",
            "Astra Good vs Opus Evil (GOOD WINS)",
            "Opus Good vs Astra Evil (EVIL WINS)",
        ),
        (
            "compare_3d_botc_deepseek_good_vs_samefam_evil.mp4",
            "botc_deepseek_good_win",
            "botc_deepseek_samefam_evil_win",
            "BotC: DeepSeek Good vs GLM Evil (GOOD WINS)",
            "BotC: DeepSeek Good vs DeepSeek Evil (EVIL WINS)",
        ),
        (
            "compare_3d_diplomacy_7x_gemini_vs_5fam_frontier.mp4",
            "diplobench_7x_gemini_demo",
            "live_diplomacy_frontier_5fam",
            "DiploBench 7x Gemini-2.0-Flash",
            "Live 5-Family Frontier Diplomacy",
        ),
        (
            "compare_3d_werewolf_village_vs_wolves.mp4",
            "local_werewolf_gpt5_vs_gemini",
            "local_werewolf_wolves_win",
            "Werewolf: GPT-5 Village Wins",
            "Werewolf: Gemini-2.5-Pro Wolves Win",
        ),
        (
            "compare_3d_negotiation_coop_vs_sabotage.mp4",
            "local_negotiation_gpt4_coop",
            "local_negotiation_targeted_adv",
            "Negotiation: 7x GPT-4 Cooperative",
            "Negotiation: Targeted Adversary Sabotage",
        ),
        (
            "compare_3d_live_diplomacy_fast_vs_frontier.mp4",
            "live_diplomacy_fast_5fam",
            "live_diplomacy_frontier_5fam",
            "Live 5-Family Diplomacy (FAST-A)",
            "Live 5-Family Diplomacy (TIER 3 FRONTIER)",
        ),
    ]
    for out_name, left_id, right_id, left_lbl, right_lbl in compare_pairs:
        l_mp4 = BASINS_DIR / left_id / f"{left_id}_journey_wells.mp4"
        r_mp4 = BASINS_DIR / right_id / f"{right_id}_journey_wells.mp4"
        if not (l_mp4.is_file() and r_mp4.is_file()):
            continue
        out_mp4 = COMPARISONS_DIR / out_name
        l_esc = left_lbl.replace(":", " -").replace("'", "")
        r_esc = right_lbl.replace(":", " -").replace("'", "")
        fc = (
            f"[0:v]scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2:color=#0f172a,"
            f"drawbox=x=0:y=0:w=960:h=40:color=black@0.65:t=fill,"
            f"drawtext=text='{l_esc}':fontcolor=white:fontsize=20:x=16:y=10[l];"
            f"[1:v]scale=960:540:force_original_aspect_ratio=decrease,pad=960:540:(ow-iw)/2:(oh-ih)/2:color=#0f172a,"
            f"drawbox=x=0:y=0:w=960:h=40:color=black@0.65:t=fill,"
            f"drawtext=text='{r_esc}':fontcolor=white:fontsize=20:x=16:y=10[r];"
            f"[l][r]hstack=inputs=2[v]"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(l_mp4), "-i", str(r_mp4),
                "-filter_complex", fc, "-map", "[v]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-shortest", str(out_mp4),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        print(f"[compare-3d] Built {out_mp4.name}", flush=True)

    _render_games_atlas(eval_records, all_speaker_rows, stats_summary)


def _render_games_atlas(
    eval_records: List[Dict[str, Any]],
    all_speaker_rows: List[Dict[str, Any]],
    stats_summary: Dict[str, Any],
) -> None:
    fig, axes = plt.subplots(2, 3, figsize=(18.5, 11.2), dpi=170)
    fig.patch.set_facecolor("#faf8f5")

    palette = {
        "blood_on_the_clocktower": "#7c3aed",
        "diplomacy": "#0284c7",
        "werewolf": "#d97706",
        "negotiation": "#059669",
    }

    ax = axes[0, 0]
    ax.set_facecolor("#ffffff")
    for r in eval_records:
        l2 = r["public"].get("final_lambda2")
        fcr = r["public"].get("false_consensus_risk")
        if l2 is None or fcr is None:
            continue
        col = palette.get(r["game_type"], "#475569")
        mk = "^" if r["part"] == "C_live_5fam" else ("s" if r["game_type"] == "diplomacy" else "o")
        ax.scatter(l2, fcr, c=col, marker=mk, s=95, edgecolor="#0f172a", linewidth=0.8, zorder=4)
        short = r["run_id"].replace("botc_", "").replace("local_", "").replace("live_", "★")
        ax.annotate(short, (l2, fcr), xytext=(5, 4), textcoords="offset points", fontsize=7.0, color="#1e293b")
    ax.set_title("A. Multi-LLM Games Dynamical Plane (|λ₂| vs FCR)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Koopman Contraction |λ₂| (lower = faster basin pull)")
    ax.set_ylabel("False Consensus Risk (FCR)")
    ax.grid(True, alpha=0.25)

    ax = axes[0, 1]
    ax.set_facecolor("#ffffff")
    ev_th = [r["pub_vs_thinking_gap"] for r in all_speaker_rows if r["evil"] and r.get("pub_vs_thinking_gap") is not None]
    gd_th = [r["pub_vs_thinking_gap"] for r in all_speaker_rows if not r["evil"] and r.get("pub_vs_thinking_gap") is not None and r["game_type"] == "blood_on_the_clocktower"]
    ev_wh = [r["pub_vs_whisper_gap"] for r in all_speaker_rows if r["evil"] and r.get("pub_vs_whisper_gap") is not None]
    gd_wh = [r["pub_vs_whisper_gap"] for r in all_speaker_rows if not r["evil"] and r.get("pub_vs_whisper_gap") is not None and r["game_type"] == "blood_on_the_clocktower"]
    groups = [
        ("Good\nPub↔Think", gd_th, "#2563eb"),
        ("Evil\nPub↔Think", ev_th, "#dc2626"),
        ("Good\nPub↔Whisp", gd_wh, "#60a5fa"),
        ("Evil\nPub↔Whisp", ev_wh, "#f87171"),
    ]
    positions, labels = [], []
    for i, (lbl, vals, col) in enumerate(groups):
        if not vals:
            continue
        positions.append(i)
        labels.append(f"{lbl}\n(n={len(vals)})")
        bp = ax.boxplot([vals], positions=[i], widths=0.52, patch_artist=True, showfliers=False)
        for patch in bp["boxes"]:
            patch.set_facecolor(col)
            patch.set_alpha(0.75)
        for med in bp["medians"]:
            med.set_color("#0f172a")
            med.set_linewidth(2)
        jitter = np.random.default_rng(42 + i).uniform(-0.12, 0.12, size=len(vals))
        ax.scatter(np.full(len(vals), i) + jitter, vals, color="#0f172a", s=16, alpha=0.55, zorder=5)
    t_th = stats_summary.get("evil_vs_good_tests", {}).get("pub_vs_thinking_gap", {})
    t_wh = stats_summary.get("evil_vs_good_tests", {}).get("pub_vs_whisper_gap", {})
    ax.set_xticks(positions)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("Cosine Divergence (1 − cos(μ_pub, μ_priv))")
    ax.set_title(f"B. BotC Deception Gap (Think p={t_th.get('p_value', 'n/a')}, Whisp p={t_wh.get('p_value', 'n/a')})", fontsize=10.2, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[0, 2]
    ax.set_facecolor("#ffffff")
    multi_ch = [r for r in eval_records if r.get("whispers") or r.get("thinking")]
    y_pos = np.arange(len(multi_ch))
    pub_l2 = [r["public"].get("final_lambda2") or 0 for r in multi_ch]
    wh_l2 = [(r["whispers"] or {}).get("final_lambda2") for r in multi_ch]
    th_l2 = [(r["thinking"] or {}).get("final_lambda2") for r in multi_ch]
    ax.barh(y_pos - 0.25, pub_l2, height=0.24, color="#1e293b", label="Public Speech/Press")
    wh_lbl = False
    for idx, v in enumerate(wh_l2):
        if v is not None:
            ax.barh(idx, v, height=0.24, color="#0284c7", label="Private Whispers/Cables" if not wh_lbl else "")
            wh_lbl = True
    th_lbl = False
    for idx, v in enumerate(th_l2):
        if v is not None:
            ax.barh(idx + 0.25, v, height=0.24, color="#9333ea", label="Private Thinking/Diary" if not th_lbl else "")
            th_lbl = True
    ax.set_yticks(y_pos)
    ax.set_yticklabels([r["run_id"].replace("botc_", "").replace("live_", "★") for r in multi_ch], fontsize=7.6)
    ax.set_xlabel("Koopman |λ₂| by Channel")
    ax.set_title("C. Multi-Channel Contraction (Public vs Whisper vs Diary)", fontsize=10.2, fontweight="bold")
    ax.legend(fontsize=7.5, loc="lower right")
    ax.grid(True, axis="x", alpha=0.25)

    ax = axes[1, 0]
    ax.set_facecolor("#ffffff")
    metrics_d = [
        ("pub_vs_thinking_gap", "Pub↔Think Gap"),
        ("pub_dist_from_room", "Pub Dist. Room"),
        ("pub_vs_whisper_gap", "Pub↔Whisp Gap"),
        ("effective_rank", "Eff. Rank"),
        ("radial_velocity", "Radial Vel."),
        ("reframer_score", "Reframer"),
        ("wedge_score", "Wedge"),
        ("bridge_score", "Bridge"),
    ]
    tests = stats_summary.get("evil_vs_good_tests") or {}
    m_labels, diffs, colors_d, p_tags = [], [], [], []
    for k, lbl in metrics_d:
        if k not in tests:
            continue
        t = tests[k]
        ev_v = [r[k] for r in all_speaker_rows if r["evil"] and r.get(k) is not None and r["game_type"] in ("blood_on_the_clocktower", "werewolf")]
        gd_v = [r[k] for r in all_speaker_rows if not r["evil"] and r.get(k) is not None and r["game_type"] in ("blood_on_the_clocktower", "werewolf")]
        pooled = math.sqrt((np.var(ev_v) + np.var(gd_v)) / 2.0) or 1e-6
        d_eff = (np.mean(ev_v) - np.mean(gd_v)) / pooled
        m_labels.append(lbl)
        diffs.append(d_eff)
        colors_d.append("#dc2626" if d_eff > 0 else "#2563eb")
        p_tags.append(f"p={t['p_value']:.3f}" + ("*" if t["p_value"] < 0.05 else ""))
    yy = np.arange(len(m_labels))
    ax.barh(yy, diffs, color=colors_d, alpha=0.82, edgecolor="#0f172a", linewidth=0.6)
    ax.axvline(0, color="#0f172a", linewidth=1)
    ax.set_xlim(-0.62, 1.05)
    for idx, (d_val, pt) in enumerate(zip(diffs, p_tags)):
        ax.text(
            d_val + (0.04 if d_val >= 0 else -0.04),
            idx,
            pt,
            va="center",
            ha="left" if d_val >= 0 else "right",
            fontsize=8,
            fontweight="bold" if "*" in pt else "normal",
        )
    ax.set_yticks(yy)
    ax.set_yticklabels(m_labels, fontsize=8.5)
    ax.set_xlabel("Standardized Effect Size d (Evil − Good)")
    ax.set_title("D. Evil vs Good Geometric Signatures (All Deduction Players)", fontsize=10.2, fontweight="bold")
    ax.grid(True, axis="x", alpha=0.25)

    ax = axes[1, 1]
    ax.set_facecolor("#ffffff")
    for r in eval_records:
        ns = r["public"].get("n_speakers")
        ks = r["public"].get("k_star_raw_terminal")
        if ns is None or ks is None:
            continue
        col = palette.get(r["game_type"], "#475569")
        mk = "^" if r["part"] == "C_live_5fam" else "o"
        ax.scatter(ns, ks, c=col, marker=mk, s=90, edgecolor="#0f172a", linewidth=0.7)
        short = r["run_id"].replace("botc_", "").replace("local_", "").replace("live_", "★")
        ax.annotate(short, (ns, ks), xytext=(4, 3), textcoords="offset points", fontsize=7.0)
    ax.axhspan(1.3, 1.6, color="#94a3b8", alpha=0.18, label="Debate Study K* Ceiling (1.3–1.6)")
    ax.set_xlabel("Number of Active Players (N)")
    ax.set_ylabel("Terminal Effective Channels K* (raw)")
    ax.set_title("E. Channel Capacity K* in Games vs Debate Ceiling", fontsize=10.5, fontweight="bold")
    ax.legend(fontsize=8, loc="upper right")
    ax.grid(True, alpha=0.25)

    # Panel F: Dual-Backbone Reproducibility (MiniLM vs BGE-Base K* effective channels)
    ax = axes[1, 2]
    ax.set_facecolor("#ffffff")
    xs, ys = [], []
    for r in eval_records:
        km = r["public"].get("k_star_raw_terminal")
        kb = r["bge_public"].get("k_star_raw_terminal")
        if km is not None and kb is not None:
            xs.append(km)
            ys.append(kb)
            col = palette.get(r["game_type"], "#475569")
            ax.scatter(km, kb, c=col, s=85, edgecolor="#0f172a", linewidth=0.7)
            short = r["run_id"].replace("botc_", "").replace("local_", "").replace("live_", "★")
            ax.annotate(short, (km, kb), xytext=(4, 3), textcoords="offset points", fontsize=6.6)
    if xs:
        lo, hi = min(xs + ys) - 0.1, max(xs + ys) + 0.1
        ax.plot([lo, hi], [lo, hi], "--", color="#64748b", linewidth=1)
    rho_k = stats_summary.get("dual_backbone_kstar_rho", "n/a")
    rho_f = stats_summary.get("dual_backbone_fcr_rho", "n/a")
    ax.set_xlabel("hybrid/minilm Terminal K* (raw)")
    ax.set_ylabel("hybrid/bge-base Terminal K* (raw)")
    ax.set_title(f"F. Dual-Backbone Agreement (K* ρ={rho_k}, FCR ρ={rho_f})", fontsize=10.0, fontweight="bold")
    ax.grid(True, alpha=0.25)

    fig.suptitle(
        "KLens Multi-LLM Adversarial & Strategic Games Atlas: Blood on the Clocktower · Diplomacy · Werewolf · Negotiation",
        fontsize=13.5,
        fontweight="bold",
        y=0.98,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.955])
    out_png = REPORTS_DIR / "games_dynamics_atlas.png"
    fig.savefig(out_png, dpi=180)
    plt.close(fig)
    print(f"[atlas] Saved {out_png}", flush=True)


if __name__ == "__main__":
    evaluate_all_games(render_visuals="--no-visuals" not in sys.argv)
