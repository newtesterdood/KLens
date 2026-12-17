from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from klens.calibration.descriptors import evaluate_descriptor_pair
from klens.calibration.placebos import (
    CausalTraceRecord,
    analyze_agenda_provenance,
    evaluate_causal_echo_and_placebos,
)
from klens.encoders import (
    HybridSemanticStanceEncoder,
    OnnxDenseTextEncoder,
    OnnxNliStanceScorer,
    TfidfTextEncoder,
)
from klens.geometry import analyze_geometric_relationships
from klens.models import TranscriptTurn
from klens.state import InteractionState, SilencePolicy


def load_transcript_turns(path: str) -> List[TranscriptTurn]:
    if path.endswith(".jsonl"):
        raw = [json.loads(line) for line in open(path, "r", encoding="utf-8") if line.strip()]
    else:
        with open(path, "r", encoding="utf-8") as fh:
            obj = json.load(fh)
        raw = obj if isinstance(obj, list) else obj.get("turns", [])
    return [
        TranscriptTurn(
            round_id=int(t.get("round", t.get("round_id", 1))),
            speaker=str(t.get("speaker", "Unknown")),
            text=str(t.get("text", "")),
        )
        for t in raw
        if isinstance(t, dict)
    ]


def turns_to_grid(
    records: Sequence[TranscriptTurn],
) -> Tuple[List[int], List[str], Dict[Tuple[int, str], str], np.ndarray]:
    rounds = sorted({r.round_id for r in records})
    speakers = sorted({r.speaker for r in records})
    grid: Dict[Tuple[int, str], str] = {(r, s): "" for r in rounds for s in speakers}
    for rec in records:
        grid[(rec.round_id, rec.speaker)] += " " + rec.text
    spoken = np.array(
        [[bool(grid[(r, s)].strip()) for s in speakers] for r in rounds],
        dtype=bool,
    )
    return rounds, speakers, grid, spoken


def run_directory_calibration(
    corpus_dir: str,
    backbones: Sequence[str] = ("minilm",),
    include_hybrid: bool = True,
    precision: str = "int8",
    stance_calibration: str = "per_trace_rms",
    threshold_mode: str = "adaptive",
    include_placebos: bool = True,
    n_null_shuffles: int = 0,
    seed: int = 42,
    max_traces: Optional[int] = None,
) -> Dict[str, Any]:
    """Run KLens's first-class calibration suite over a directory of JSON/JSONL transcripts:
    explicit corpus accounting, dense vs. hybrid consistency with strict 3-way applicability
    separation, optional cross-backbone agreement, LOTO causal placebos, and agenda provenance."""
    if not os.path.isdir(corpus_dir):
        raise FileNotFoundError(f"Calibration directory not found: {corpus_dir}")

    t_start = time.perf_counter()
    files = sorted(
        f for f in os.listdir(corpus_dir) if f.endswith(".json") or f.endswith(".jsonl")
    )
    if max_traces is not None:
        files = files[: int(max_traces)]

    loaded: List[Dict[str, Any]] = []
    excluded: List[Dict[str, str]] = []
    for fname in files:
        fpath = os.path.join(corpus_dir, fname)
        try:
            records = load_transcript_turns(fpath)
            rounds, speakers, grid, spoken = turns_to_grid(records)
        except Exception as exc:
            excluded.append({"file": fname, "reason": f"load_error: {exc}"})
            continue
        if len(rounds) < 2 or len(speakers) < 2:
            excluded.append({"file": fname, "reason": f"insufficient_grid (T={len(rounds)}, N={len(speakers)})"})
            continue
        loaded.append({
            "trace_id": os.path.splitext(fname)[0],
            "file": fname,
            "records": records,
            "rounds": rounds,
            "speakers": speakers,
            "grid": grid,
            "spoken": spoken,
        })

    trace_ids = [item["trace_id"] for item in loaded]
    backbone_reports: Dict[str, Any] = {}
    dense_audits_by_bb: Dict[str, Dict[str, Dict[str, Any]]] = {}
    shared_nli: Optional[OnnxNliStanceScorer] = None

    for bb in backbones:
        t_bb = time.perf_counter()
        if bb == "tfidf":
            dense_enc = TfidfTextEncoder(max_features=300)
        else:
            dense_enc = OnnxDenseTextEncoder(backbone=bb, precision=precision)

        if include_hybrid and bb != "tfidf" and shared_nli is None:
            shared_nli = OnnxNliStanceScorer()

        dense_audits: Dict[str, Dict[str, Any]] = {}
        hybrid_audits: Dict[str, Dict[str, Any]] = {}
        causal_records: List[CausalTraceRecord] = []

        for item in loaded:
            tid = item["trace_id"]
            Z_d, f_names = dense_enc.encode_grid(item["grid"], item["rounds"], item["speakers"])
            st_d = InteractionState.from_raw(
                Z_d,
                spoken_mask=item["spoken"],
                rounds=item["rounds"],
                speakers=item["speakers"],
                feature_names=f_names,
                silence_policy=SilencePolicy.GATED,
                encoder_metadata={"backbone": bb, "precision": precision, "mode": "dense"},
            )
            dense_audits[tid] = analyze_geometric_relationships(
                state=st_d,
                records=item["records"],
                seed=seed,
                threshold_mode=threshold_mode,
                n_null_shuffles=n_null_shuffles,
            )
            if len(item["rounds"]) >= 4:
                causal_records.append(CausalTraceRecord(trace_id=tid, state=st_d, topic=tid))

            if include_hybrid and bb != "tfidf":
                h_enc = HybridSemanticStanceEncoder(
                    proposition=None,
                    dense_encoder=dense_enc,
                    nli_scorer=shared_nli,
                    stance_calibration=stance_calibration,
                )
                Z_h, h_names = h_enc.encode_grid(item["grid"], item["rounds"], item["speakers"])
                st_h = InteractionState.from_raw(
                    Z_h,
                    spoken_mask=item["spoken"],
                    rounds=item["rounds"],
                    speakers=item["speakers"],
                    feature_names=h_names,
                    silence_policy=SilencePolicy.GATED,
                    stance_matrix=h_enc.latest_stance_matrix,
                    stance_confidence=h_enc.latest_stance_confidence,
                    encoder_metadata={
                        "backbone": bb,
                        "precision": precision,
                        "mode": "hybrid_auto",
                        "stance_calibration": stance_calibration,
                        "achieved_stance_ratio": h_enc.latest_achieved_stance_ratio,
                    },
                )
                hybrid_audits[tid] = analyze_geometric_relationships(
                    state=st_h,
                    records=item["records"],
                    seed=seed,
                    threshold_mode=threshold_mode,
                    n_null_shuffles=n_null_shuffles,
                )

        dense_audits_by_bb[bb] = dense_audits
        rep: Dict[str, Any] = {
            "elapsed_s": round(time.perf_counter() - t_bb, 2),
            "n_traces": len(trace_ids),
        }
        if include_hybrid and bb != "tfidf" and trace_ids:
            rep["dense_vs_hybrid_auto"] = evaluate_descriptor_pair(dense_audits, hybrid_audits, trace_ids)
        if include_placebos and causal_records:
            rep["causal_placebos"] = evaluate_causal_echo_and_placebos(
                causal_records,
                n_boot=200,
                seed=seed,
                apply_loto_centering=True,
            )
            rep["agenda_provenance"] = analyze_agenda_provenance(causal_records)
        backbone_reports[bb] = rep

    cross_backbone: Dict[str, Any] = {}
    bb_list = list(backbones)
    for idx_a in range(len(bb_list)):
        for idx_b in range(idx_a + 1, len(bb_list)):
            ba, bb_name = bb_list[idx_a], bb_list[idx_b]
            if trace_ids:
                cross_backbone[f"{ba}_vs_{bb_name}"] = evaluate_descriptor_pair(
                    dense_audits_by_bb[ba], dense_audits_by_bb[bb_name], trace_ids
                )

    return {
        "corpus_dir": os.path.abspath(corpus_dir),
        "elapsed_s": round(time.perf_counter() - t_start, 2),
        "inventory": {
            "attempted": len(files),
            "loaded": len(loaded),
            "excluded": len(excluded),
            "excluded_details": excluded,
        },
        "backbones": backbone_reports,
        "cross_backbone_dense": cross_backbone,
    }
