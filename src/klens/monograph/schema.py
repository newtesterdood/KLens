from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Union

from klens.render_svg import ALL_SVG_STYLES

STORY_SCHEMA_VERSION = "klens.story.v1"

VALID_STYLES: FrozenSet[str] = frozenset(ALL_SVG_STYLES)
VALID_DENSITIES: FrozenSet[str] = frozenset(("compact", "dossier"))
VALID_THEMES: FrozenSet[str] = frozenset(("paper", "dark"))

VALID_PANEL_IDS: Dict[str, FrozenSet[str]] = {
    "basins": frozenset(("phase_portrait", "radial_profile", "displacement_audit")),
    "conformal": frozenset(("envelope", "corollary1", "nonconformity", "conditioning")),
    "diagnostic": frozenset(("conic_orthogonality", "cosine_heatmap", "disagreement_triage")),
    "dynamics": frozenset(("iso",)),
    "envelopes": frozenset(("membranes", "overlap_matrix", "sharpness_shift")),
    "evolution": frozenset(("round_small_multiples", "trajectory_summary")),
    "fields": frozenset(("topography", "elevation", "coactivation")),
    "flow": frozenset(("alluvial", "contraction")),
    "footprints": frozenset(("grid",)),
    "geometry": frozenset(("role_matrix", "kinematics", "topology")),
    "integrity": frozenset(("novelty", "moves", "belief_atlas", "stances", "margin")),
    "leverage": frozenset(("keystone_quadrant", "lead_lag_matrix", "impact_bars")),
    "narrative": frozenset(("influence_quadrant", "concept_transfers", "catalysts")),
    "paths": frozenset(("manifold", "drift", "clustering", "marginalia")),
    "ribbons": frozenset(("spines", "overlap_kstar")),
    "rigor": frozenset(("stability", "oos", "isolation", "delta_matrix")),
    "shortcut": frozenset(("trajectories", "alpha_sensitivity")),
    "spectrum": frozenset(("waterfall", "seismograph", "unit_disk")),
    "telemetry": frozenset(("unit_disk", "decay_envelope", "pca_snapshot", "forward_forecast")),
    "triad": frozenset(("astrolabe", "tug_of_war", "evolution")),
    "applicability": frozenset(("matrix", "tier_budget")),
    "placebos": frozenset(("simpson_audit", "phase_plane", "agenda_provenance")),
    "congruence": frozenset(("mask_immune_bars", "mask_null_ceiling")),
    "encoder": frozenset(("calibration_thresholds", "encoder_profile")),
    "provenance": frozenset(("paper_canon", "receipt_card")),
    "replication_evidence": frozenset(("scorecard", "cohort_bars", "credit_boundary")),
}


def _normalize_quote(raw: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise ValueError(f"verbatim_quote must be a dict or None, got {type(raw).__name__}")
    speaker = str(raw.get("speaker") or "").strip()
    text = str(raw.get("text") or "").strip()
    round_raw = raw.get("round_id")
    round_id: Optional[int] = None
    if round_raw is not None and str(round_raw).strip() != "":
        round_id = int(round_raw)
    if not speaker or not text:
        raise ValueError("verbatim_quote must include non-empty 'speaker' and 'text'")
    out: Dict[str, Any] = {"speaker": speaker, "text": text}
    if round_id is not None:
        out["round_id"] = round_id
    return out


def _normalize_focus_speakers(
    raw: Optional[Sequence[Union[int, str]]],
) -> Optional[List[Union[int, str]]]:
    if raw is None:
        return None
    out: List[Union[int, str]] = []
    for item in raw:
        if isinstance(item, bool):
            raise ValueError("focus_speakers entries cannot be booleans")
        if isinstance(item, int):
            out.append(item)
        else:
            s = str(item).strip()
            if not s:
                continue
            try:
                out.append(int(s))
            except ValueError:
                out.append(s)
    return out


def _normalize_metrics(raw: Optional[Sequence[Dict[str, Any]]]) -> List[Dict[str, str]]:
    if not raw:
        return []
    out: List[Dict[str, str]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        label = str(item.get("label") or "").strip()
        value = str(item.get("value") or "").strip()
        tone = str(item.get("tone") or "indigo").strip().lower()
        if label and value:
            out.append({"label": label, "value": value, "tone": tone})
    return out


@dataclass
class StoryBeat:
    beat_id: str
    index: int
    kicker: str
    heading: str
    prose: str
    insight_takeaway: str
    style: str
    verbatim_quote: Optional[Dict[str, Any]] = None
    panel_id: Optional[str] = None
    density: str = "dossier"
    theme: str = "paper"
    round_idx: Optional[int] = None
    focus_speakers: Optional[List[Union[int, str]]] = None
    duration_sec: float = 4.5
    metrics: List[Dict[str, str]] = field(default_factory=list)

    def validate(self) -> None:
        if not isinstance(self.beat_id, str) or not self.beat_id.strip():
            raise ValueError("StoryBeat.beat_id must be a non-empty string")
        if not isinstance(self.index, int) or isinstance(self.index, bool) or self.index < 0:
            raise ValueError(f"StoryBeat.index must be a non-negative integer, got {self.index!r}")
        for attr in ("kicker", "heading", "prose", "insight_takeaway"):
            val = getattr(self, attr)
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f"StoryBeat.{attr} must be a non-empty string for beat {self.beat_id!r}")
        norm_style = str(self.style or "").strip().lower()
        if norm_style not in VALID_STYLES:
            raise ValueError(
                f"StoryBeat.style {self.style!r} is not a valid KLens style. "
                f"Expected one of: {', '.join(sorted(VALID_STYLES))}"
            )
        if self.panel_id is not None:
            norm_panel = str(self.panel_id).strip().lower()
            allowed_panels = VALID_PANEL_IDS.get(norm_style, frozenset())
            if norm_panel not in allowed_panels:
                raise ValueError(
                    f"StoryBeat.panel_id {self.panel_id!r} is not valid for style {norm_style!r}. "
                    f"Allowed: {', '.join(sorted(allowed_panels))}"
                )
        norm_density = str(self.density or "").strip().lower()
        if norm_density not in VALID_DENSITIES:
            raise ValueError(
                f"StoryBeat.density must be 'compact' or 'dossier', got {self.density!r}"
            )
        norm_theme = str(self.theme or "").strip().lower()
        if norm_theme not in VALID_THEMES:
            raise ValueError(f"StoryBeat.theme must be 'paper' or 'dark', got {self.theme!r}")
        if self.round_idx is not None:
            if not isinstance(self.round_idx, int) or isinstance(self.round_idx, bool) or self.round_idx < 0:
                raise ValueError(
                    f"StoryBeat.round_idx must be a non-negative integer or None, got {self.round_idx!r}"
                )
        if self.focus_speakers is not None:
            _normalize_focus_speakers(self.focus_speakers)
        if self.verbatim_quote is not None:
            _normalize_quote(self.verbatim_quote)
        if (
            not isinstance(self.duration_sec, (int, float))
            or isinstance(self.duration_sec, bool)
            or not math.isfinite(float(self.duration_sec))
            or float(self.duration_sec) <= 0.0
        ):
            raise ValueError(
                f"StoryBeat.duration_sec must be a positive finite number, got {self.duration_sec!r}"
            )

    def to_dict(self) -> Dict[str, Any]:
        self.validate()
        out: Dict[str, Any] = {
            "beat_id": self.beat_id.strip(),
            "index": int(self.index),
            "kicker": self.kicker.strip(),
            "heading": self.heading.strip(),
            "prose": self.prose.strip(),
            "insight_takeaway": self.insight_takeaway.strip(),
            "verbatim_quote": _normalize_quote(self.verbatim_quote),
            "style": str(self.style).strip().lower(),
            "panel_id": str(self.panel_id).strip().lower() if self.panel_id is not None else None,
            "density": str(self.density).strip().lower(),
            "theme": str(self.theme).strip().lower(),
            "round_idx": int(self.round_idx) if self.round_idx is not None else None,
            "focus_speakers": _normalize_focus_speakers(self.focus_speakers),
            "duration_sec": round(float(self.duration_sec), 3),
        }
        norm_metrics = _normalize_metrics(self.metrics)
        if norm_metrics:
            out["metrics"] = norm_metrics
        return out

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StoryBeat":
        if not isinstance(data, dict):
            raise ValueError(f"StoryBeat.from_dict expects a dict, got {type(data).__name__}")
        raw_panel = data.get("panel_id")
        panel_id = str(raw_panel).strip().lower() if raw_panel is not None and str(raw_panel).strip() else None
        raw_round = data.get("round_idx")
        round_idx = int(raw_round) if raw_round is not None else None
        beat = cls(
            beat_id=str(data.get("beat_id") or "").strip(),
            index=int(data.get("index", 0)),
            kicker=str(data.get("kicker") or "").strip(),
            heading=str(data.get("heading") or "").strip(),
            prose=str(data.get("prose") or "").strip(),
            insight_takeaway=str(data.get("insight_takeaway") or "").strip(),
            style=str(data.get("style") or "").strip().lower(),
            verbatim_quote=_normalize_quote(data.get("verbatim_quote")),
            panel_id=panel_id,
            density=str(data.get("density") or "dossier").strip().lower(),
            theme=str(data.get("theme") or "paper").strip().lower(),
            round_idx=round_idx,
            focus_speakers=_normalize_focus_speakers(data.get("focus_speakers")),
            duration_sec=float(data.get("duration_sec", 4.5)),
            metrics=_normalize_metrics(data.get("metrics")),
        )
        beat.validate()
        return beat


@dataclass
class StoryDocument:
    story_id: str
    title: str
    subtitle: str
    kicker: str
    abstract: str
    paper_ids: List[str]
    epistemic_caveat: str
    default_dataset: str
    beats: List[StoryBeat]
    schema_version: str = STORY_SCHEMA_VERSION
    supports_streaming: bool = True

    def validate(self) -> None:
        if self.schema_version != STORY_SCHEMA_VERSION:
            raise ValueError(
                f"Unsupported story schema_version {self.schema_version!r}; expected {STORY_SCHEMA_VERSION!r}"
            )
        for attr in ("story_id", "title", "subtitle", "kicker", "abstract", "epistemic_caveat"):
            val = getattr(self, attr)
            if not isinstance(val, str) or not val.strip():
                raise ValueError(f"StoryDocument.{attr} must be a non-empty string")
        if not isinstance(self.paper_ids, list) or not all(
            isinstance(pid, str) and pid.strip() for pid in self.paper_ids
        ):
            raise ValueError("StoryDocument.paper_ids must be a list of non-empty strings")
        if not isinstance(self.default_dataset, str):
            raise ValueError("StoryDocument.default_dataset must be a string")
        if not isinstance(self.supports_streaming, bool):
            raise ValueError("StoryDocument.supports_streaming must be a boolean")
        if not isinstance(self.beats, list) or not self.beats:
            raise ValueError("StoryDocument.beats must contain at least one StoryBeat")
        seen_ids: set[str] = set()
        for beat in self.beats:
            if not isinstance(beat, StoryBeat):
                raise ValueError(f"StoryDocument.beats entries must be StoryBeat, got {type(beat).__name__}")
            beat.validate()
            if beat.beat_id in seen_ids:
                raise ValueError(f"Duplicate StoryBeat.beat_id detected: {beat.beat_id!r}")
            seen_ids.add(beat.beat_id)

    def to_dict(self) -> Dict[str, Any]:
        self.validate()
        return {
            "schema_version": self.schema_version,
            "story_id": self.story_id.strip(),
            "title": self.title.strip(),
            "subtitle": self.subtitle.strip(),
            "kicker": self.kicker.strip(),
            "abstract": self.abstract.strip(),
            "paper_ids": [pid.strip() for pid in self.paper_ids],
            "epistemic_caveat": self.epistemic_caveat.strip(),
            "default_dataset": self.default_dataset.strip(),
            "beats": [beat.to_dict() for beat in self.beats],
            "supports_streaming": bool(self.supports_streaming),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StoryDocument":
        if not isinstance(data, dict):
            raise ValueError(f"StoryDocument.from_dict expects a dict, got {type(data).__name__}")
        raw_beats = data.get("beats")
        if not isinstance(raw_beats, list):
            raise ValueError("StoryDocument.beats must be a list")
        doc = cls(
            schema_version=str(data.get("schema_version") or ""),
            story_id=str(data.get("story_id") or "").strip(),
            title=str(data.get("title") or "").strip(),
            subtitle=str(data.get("subtitle") or "").strip(),
            kicker=str(data.get("kicker") or "").strip(),
            abstract=str(data.get("abstract") or "").strip(),
            paper_ids=[str(pid).strip() for pid in (data.get("paper_ids") or [])],
            epistemic_caveat=str(data.get("epistemic_caveat") or "").strip(),
            default_dataset=str(data.get("default_dataset") or "").strip(),
            beats=[StoryBeat.from_dict(item) for item in raw_beats],
            supports_streaming=bool(data.get("supports_streaming", True)),
        )
        doc.validate()
        return doc
