from __future__ import annotations

from collections import Counter, OrderedDict
from dataclasses import dataclass, field, replace
import hashlib
import json
import os
import shlex
import threading
from typing import Dict, List, Optional, Sequence, Tuple

from klens.bundle import build_klens_bundle
from klens.encoders import (
    HybridSemanticStanceEncoder,
    OnnxDenseTextEncoder,
    TextEncoder,
    TfidfTextEncoder,
    resolve_default_encoder_mode,
)
from klens.models import AlertConfig, ConformalConfig, HierarchicalConfig, TranscriptTurn
from klens.state import InteractionState
from klens.stream import LiveTranscriptStreamProcessor, load_calibration_traces_from_dir

_ENCODER_CACHE_MAX_SIZE = 2
_ENCODER_CACHE_LOCK = threading.RLock()
_ENCODER_CACHE: OrderedDict[Tuple[str, str, str, Optional[str]], TextEncoder] = OrderedDict()
_ENCODER_CACHE_STATS: Dict[str, int] = {"hits": 0, "misses": 0, "evictions": 0}


@dataclass(frozen=True)
class CastFilter:
    max_manifold_speakers: Optional[int] = None
    min_utterances: int = 1


@dataclass(frozen=True)
class AnalysisRequest:
    transcript_path: Optional[str] = None
    turns: Optional[Sequence[Dict[str, object] | TranscriptTurn]] = None
    encoder_mode: str = "hybrid"
    backbone: str = "minilm"
    precision: str = "int8"
    proposition: Optional[str] = None
    threshold_mode: str = "adaptive"
    hierarchical: bool = False
    max_factions: int = 8
    solver: str = "auto"
    t_cert_limit: int = 50
    calibration_dir: Optional[str] = None
    cast_filter: CastFilter = field(default_factory=CastFilter)
    narrator_mode: str = "context_only"
    title: Optional[str] = None
    domain: str = "dialogue"
    style: str = "dynamics"

    def to_cli_argv(self) -> List[str]:
        target = self.transcript_path or "<transcript.json>"
        argv: List[str] = ["klens", "run", target]
        if self.encoder_mode != "hybrid":
            argv.extend(["--encoder", self.encoder_mode])
        if self.encoder_mode in {"dense", "hybrid"}:
            if self.backbone != "minilm":
                argv.extend(["--backbone", self.backbone])
            if self.precision != "int8":
                argv.extend(["--precision", self.precision])
            if self.encoder_mode == "hybrid" and self.proposition:
                argv.extend(["--proposition", self.proposition])
        if self.threshold_mode != "adaptive":
            argv.extend(["--threshold-mode", self.threshold_mode])
        if self.hierarchical:
            argv.append("--hierarchical")
            if self.max_factions != 8:
                argv.extend(["--max-factions", str(self.max_factions)])
        if self.solver != "auto":
            argv.extend(["--solver", self.solver])
        if self.t_cert_limit != 50:
            argv.extend(["--t-cert-limit", str(self.t_cert_limit)])
        if self.calibration_dir:
            argv.extend(["--calibration-dir", self.calibration_dir])
        if self.cast_filter and self.cast_filter.max_manifold_speakers is not None:
            argv.extend(["--max-speakers", str(self.cast_filter.max_manifold_speakers)])
        if self.narrator_mode and self.narrator_mode != "context_only":
            argv.extend(["--narrator-mode", self.narrator_mode])
        if self.style and self.style != "telemetry":
            argv.extend(["--style", self.style])
        return argv

    def to_cli_command(self) -> str:
        return " ".join(shlex.quote(tok) for tok in self.to_cli_argv())


@dataclass
class AnalysisResult:
    analysis_id: str
    source_id: str
    request: AnalysisRequest
    processor: LiveTranscriptStreamProcessor
    state: InteractionState
    bundle: Dict[str, object]
    all_turns: List[TranscriptTurn]


def get_warm_encoder(
    encoder_mode: str,
    *,
    backbone: str = "minilm",
    precision: str = "int8",
    proposition: Optional[str] = None,
) -> TextEncoder:
    if encoder_mode == "tfidf":
        return TfidfTextEncoder(max_features=30)
    if encoder_mode == "tfidf-300":
        return TfidfTextEncoder(max_features=300)
    if encoder_mode not in {"dense", "hybrid"}:
        raise ValueError(
            f"encoder_mode must be one of 'tfidf', 'tfidf-300', 'dense', 'hybrid', got {encoder_mode!r}"
        )

    key = (
        encoder_mode,
        str(backbone),
        str(precision),
        proposition if encoder_mode == "hybrid" else None,
    )
    with _ENCODER_CACHE_LOCK:
        cached = _ENCODER_CACHE.get(key)
        if cached is not None:
            _ENCODER_CACHE.move_to_end(key)
            _ENCODER_CACHE_STATS["hits"] += 1
            return cached

        if encoder_mode == "dense":
            encoder: TextEncoder = OnnxDenseTextEncoder(backbone=backbone, precision=precision)
        else:
            encoder = HybridSemanticStanceEncoder(
                proposition=proposition,
                backbone=backbone,
                precision=precision,
            )

        _ENCODER_CACHE[key] = encoder
        _ENCODER_CACHE_STATS["misses"] += 1
        while len(_ENCODER_CACHE) > _ENCODER_CACHE_MAX_SIZE:
            _ENCODER_CACHE.popitem(last=False)
            _ENCODER_CACHE_STATS["evictions"] += 1
        return encoder


def encoder_cache_stats() -> Dict[str, object]:
    with _ENCODER_CACHE_LOCK:
        return {
            "max_size": _ENCODER_CACHE_MAX_SIZE,
            "size": len(_ENCODER_CACHE),
            "keys": list(_ENCODER_CACHE.keys()),
            "hits": int(_ENCODER_CACHE_STATS["hits"]),
            "misses": int(_ENCODER_CACHE_STATS["misses"]),
            "evictions": int(_ENCODER_CACHE_STATS["evictions"]),
        }


def clear_encoder_cache() -> None:
    with _ENCODER_CACHE_LOCK:
        _ENCODER_CACHE.clear()
        _ENCODER_CACHE_STATS["hits"] = 0
        _ENCODER_CACHE_STATS["misses"] = 0
        _ENCODER_CACHE_STATS["evictions"] = 0


def _coerce_turn(item: Dict[str, object] | TranscriptTurn) -> TranscriptTurn:
    if isinstance(item, TranscriptTurn):
        return item
    if not isinstance(item, dict):
        raise TypeError(f"Expected dict or TranscriptTurn, got {type(item).__name__}")
    ts_raw = item.get("timestamp")
    ts = float(ts_raw) if ts_raw is not None else None
    return TranscriptTurn(
        round_id=int(item.get("round", item.get("round_id", 1))),
        speaker=str(item.get("speaker", "Unknown")),
        text=str(item.get("text", "")),
        timestamp=ts,
    )


def load_turns_from_file(path: str) -> Tuple[List[TranscriptTurn], Dict[str, object]]:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Transcript file not found: {path}")

    meta: Dict[str, object] = {}
    raw_turns: List[Dict[str, object]] = []

    if path.endswith(".jsonl"):
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    parsed = json.loads(line)
                    if isinstance(parsed, dict):
                        raw_turns.append(parsed)
    else:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, list):
            raw_turns = [row for row in data if isinstance(row, dict)]
        elif isinstance(data, dict):
            raw_turns = [row for row in data.get("turns", []) if isinstance(row, dict)]
            for key in ("title", "domain", "context", "metadata", "segments", "scenes", "context_blocks"):
                if key in data and data[key] is not None:
                    meta[key] = data[key]
        else:
            raise ValueError(f"Unsupported transcript JSON root type: {type(data).__name__}")

    turns = [_coerce_turn(row) for row in raw_turns]
    return turns, meta


def _apply_cast_filter(
    all_turns: Sequence[TranscriptTurn],
    cast_filter: CastFilter,
    narrator_mode: str,
) -> List[TranscriptTurn]:
    if not all_turns:
        return []

    counts = Counter(t.speaker for t in all_turns)
    candidates = [
        (spk, cnt)
        for spk, cnt in counts.items()
        if not (narrator_mode == "context_only" and spk == "[Narrator]")
    ]
    if len(candidates) < 2:
        candidates = list(counts.items())

    ranked = sorted(candidates, key=lambda pair: (-pair[1], pair[0]))
    min_utt = max(1, int(cast_filter.min_utterances))
    eligible = [spk for spk, cnt in ranked if cnt >= min_utt]

    if cast_filter.max_manifold_speakers is not None and cast_filter.max_manifold_speakers > 0:
        cap = max(2, int(cast_filter.max_manifold_speakers))
        eligible = eligible[:cap]

    if len(eligible) < 2 and len(ranked) >= 2:
        eligible = [spk for spk, _ in ranked[:2]]

    keep = set(eligible)
    return [t for t in all_turns if t.speaker in keep]


def _sha256_json(payload: object) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def compute_source_id(turns: Sequence[TranscriptTurn]) -> str:
    canonical = [(int(t.round_id), str(t.speaker), str(t.text)) for t in turns]
    return _sha256_json(canonical)


def compute_analysis_id(source_id: str, request: AnalysisRequest) -> str:
    payload = {
        "source_id": source_id,
        "encoder_mode": request.encoder_mode,
        "backbone": request.backbone if request.encoder_mode in {"dense", "hybrid"} else None,
        "precision": request.precision if request.encoder_mode in {"dense", "hybrid"} else None,
        "proposition": request.proposition if request.encoder_mode == "hybrid" else None,
        "threshold_mode": request.threshold_mode,
        "hierarchical": bool(request.hierarchical),
        "max_factions": int(request.max_factions),
        "solver": request.solver,
        "t_cert_limit": int(request.t_cert_limit),
        "calibration_dir": os.path.abspath(request.calibration_dir) if request.calibration_dir else None,
        "cast_filter": {
            "max_manifold_speakers": request.cast_filter.max_manifold_speakers,
            "min_utterances": int(request.cast_filter.min_utterances),
        },
        "narrator_mode": request.narrator_mode,
    }
    return _sha256_json(payload)


def run_analysis(request: AnalysisRequest, *, build_bundle: bool = True) -> AnalysisResult:
    file_meta: Dict[str, object] = {}
    if request.turns is not None:
        all_turns = [_coerce_turn(item) for item in request.turns]
    elif request.transcript_path is not None:
        all_turns, file_meta = load_turns_from_file(request.transcript_path)
    else:
        raise ValueError("AnalysisRequest requires either transcript_path or turns.")

    if not all_turns:
        raise ValueError("Transcript contains no turns to analyze.")

    manifold_turns = _apply_cast_filter(all_turns, request.cast_filter, request.narrator_mode)
    if not manifold_turns:
        raise ValueError("No manifold turns remain after cast filtering.")

    effective_encoder_mode = request.encoder_mode
    if effective_encoder_mode == "hybrid":
        effective_encoder_mode = resolve_default_encoder_mode(
            "hybrid",
            request.backbone,
            precision=request.precision,
        )
    effective_request = (
        replace(request, encoder_mode=effective_encoder_mode)
        if effective_encoder_mode != request.encoder_mode
        else request
    )

    encoder = get_warm_encoder(
        effective_encoder_mode,
        backbone=effective_request.backbone,
        precision=effective_request.precision,
        proposition=effective_request.proposition,
    )

    cal_traces = None
    if effective_request.calibration_dir:
        cal_traces = load_calibration_traces_from_dir(
            effective_request.calibration_dir,
            encoder=encoder if effective_encoder_mode in {"dense", "hybrid"} else None,
            max_features=300 if effective_encoder_mode == "tfidf-300" else 30,
            exclude_path=effective_request.transcript_path,
        )

    processor = LiveTranscriptStreamProcessor(
        auto_init_csv=False,
        encoder=encoder,
        alert_config=AlertConfig(t_cert_limit=effective_request.t_cert_limit),
        hierarchical_config=HierarchicalConfig(
            enabled=effective_request.hierarchical,
            max_factions=effective_request.max_factions,
            solver=effective_request.solver,
        ),
        conformal_config=ConformalConfig(),
        calibration_traces=cal_traces,
        threshold_mode=effective_request.threshold_mode,
    )

    for turn in manifold_turns:
        processor.ingest_turn(
            round_id=turn.round_id,
            speaker=turn.speaker,
            text=turn.text,
            timestamp=turn.timestamp,
        )

    max_round = max(t.round_id for t in manifold_turns)
    processor.process_round_event(current_round=max_round)

    state = processor.latest_state
    if state is None:
        raise ValueError("Insufficient history (< 2 rounds or < 2 speakers) for spectral analysis.")

    source_id = compute_source_id(all_turns)
    analysis_id = compute_analysis_id(source_id, effective_request)

    resolved_title = (
        effective_request.title
        or (str(file_meta["title"]) if file_meta.get("title") else None)
        or (os.path.basename(effective_request.transcript_path) if effective_request.transcript_path else "KLens Deliberation")
    )
    resolved_domain = (
        str(file_meta["domain"])
        if effective_request.domain == "dialogue" and file_meta.get("domain")
        else effective_request.domain
    )
    encoder_meta = {
        "mode": effective_encoder_mode,
        "backbone": effective_request.backbone if effective_encoder_mode in {"dense", "hybrid"} else None,
        "precision": effective_request.precision if effective_encoder_mode in {"dense", "hybrid"} else None,
        "proposition": effective_request.proposition if effective_encoder_mode == "hybrid" else None,
    }
    cast_meta = {
        "max_manifold_speakers": effective_request.cast_filter.max_manifold_speakers,
        "min_utterances": int(effective_request.cast_filter.min_utterances),
    }

    bundle: Dict[str, object] = {}
    if build_bundle:
        bundle = build_klens_bundle(
            processor,
            title=resolved_title,
            domain=resolved_domain,
            cli_command=effective_request.to_cli_command(),
            encoder_meta=encoder_meta,
            threshold_mode=effective_request.threshold_mode,
            cast_filter=cast_meta,
            narrator_mode=effective_request.narrator_mode,
            analysis_id=analysis_id,
            source_id=source_id,
            segments=file_meta.get("segments"),
            scenes=file_meta.get("scenes"),
            context_blocks=file_meta.get("context_blocks"),
            all_turns=all_turns,
        )

    return AnalysisResult(
        analysis_id=analysis_id,
        source_id=source_id,
        request=effective_request,
        processor=processor,
        state=state,
        bundle=bundle,
        all_turns=all_turns,
    )
