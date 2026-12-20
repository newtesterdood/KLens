from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.linalg import orthogonal_procrustes, subspace_angles
from scipy.ndimage import minimum_filter
from scipy.optimize import linear_sum_assignment

from klens.state import ExogenousShock, InteractionState, SilencePolicy

GOLDEN_RATIO = (1.0 + math.sqrt(5.0)) / 2.0

VALID_TRACKS = frozenset(
    {"utterance", "prose", "tool_call", "event_shock", "setting_anchor"}
)


class WarmupPhase(str, Enum):
    GENESIS = "genesis"
    IGNITION = "ignition"
    FULL_TELEMETRY = "full_telemetry"
    DEEP_DYNAMICS = "deep_dynamics"


_PHASE_TIERS: Tuple[Tuple[WarmupPhase, Tuple[str, ...]], ...] = (
    (
        WarmupPhase.GENESIS,
        ("context_track", "orbs", "spread", "r1_anchors"),
    ),
    (
        WarmupPhase.IGNITION,
        ("koopman", "forecast_cone", "terrain_wells", "triad", "dissent_novelty"),
    ),
    (
        WarmupPhase.FULL_TELEMETRY,
        ("conformal", "walk_forward", "hao_moves", "belief_engine", "geometry_layer2"),
    ),
    (
        WarmupPhase.DEEP_DYNAMICS,
        (
            "multimode_spectrum",
            "limit_cycles",
            "henrici_transient",
            "cross_scene_handoffs",
        ),
    ),
)


def compute_warmup_phase(n_beats: int, n_scenes: int = 1) -> Dict[str, Any]:
    """Classify causal instrument readiness across the 4-phase Observatory warm-up ladder."""
    beats = max(0, int(n_beats))
    scenes = max(1, int(n_scenes))

    if beats >= 8 or (scenes >= 2 and beats >= 5):
        phase_index = 4
        next_phase: Optional[str] = None
        rounds_to_next = 0
    elif beats >= 5:
        phase_index = 3
        next_phase = WarmupPhase.DEEP_DYNAMICS.value
        rounds_to_next = 8 - beats
    elif beats >= 3:
        phase_index = 2
        next_phase = (
            WarmupPhase.DEEP_DYNAMICS.value
            if scenes >= 2
            else WarmupPhase.FULL_TELEMETRY.value
        )
        rounds_to_next = 5 - beats
    else:
        phase_index = 1
        next_phase = WarmupPhase.IGNITION.value
        rounds_to_next = 3 - beats

    phase = _PHASE_TIERS[phase_index - 1][0]
    active: List[str] = []
    veiled: List[str] = []
    for idx, (_, instruments) in enumerate(_PHASE_TIERS, start=1):
        if idx <= phase_index:
            active.extend(instruments)
        else:
            veiled.extend(instruments)

    return {
        "phase": phase.value,
        "phase_index": phase_index,
        "n_beats": beats,
        "next_phase": next_phase,
        "rounds_to_next": rounds_to_next,
        "active_instruments": active,
        "veiled_instruments": veiled,
    }


@dataclass(frozen=True)
class StreamEvent:
    """Immutable append-only event record across the 4 narrative tracks plus tool calls."""

    seq: int
    track: str
    speaker: Optional[str]
    text: str
    vector: Optional[np.ndarray]
    round_id: Optional[int] = None
    scene_id: Optional[str] = None
    nli_stance: Optional[float] = None
    nli_confidence: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.track not in VALID_TRACKS:
            raise ValueError(
                f"Invalid stream track {self.track!r}; expected one of {sorted(VALID_TRACKS)}."
            )
        if self.seq < 0:
            raise ValueError(f"Event seq must be non-negative, got {self.seq}.")
        if self.vector is not None:
            vec = np.array(self.vector, dtype=float, copy=True)
            if vec.ndim != 1:
                raise ValueError(
                    f"Event vector must be 1D, got shape {vec.shape}."
                )
            vec.setflags(write=False)
            object.__setattr__(self, "vector", vec)
        object.__setattr__(self, "metadata", dict(self.metadata))


@dataclass(frozen=True)
class BeatAssignment:
    beat_id: int
    opened_new_beat: bool
    is_scene_boundary: bool
    reason: str


class AdaptiveMacroBeatScheduler:
    """Dual-clock scheduler mapping micro-turns onto spectral macro-beats without P2 split artifacts."""

    def __init__(
        self,
        *,
        quorum_fraction: float = 0.6,
        min_distinct: int = 2,
        min_quorum: int = 2,
        max_quorum: int = 8,
    ) -> None:
        if not (0.0 < quorum_fraction <= 1.0):
            raise ValueError("quorum_fraction must lie in (0, 1].")
        if min_distinct < 1 or min_quorum < 1 or max_quorum < min_quorum:
            raise ValueError("Invalid quorum/distinct bounds.")
        self.quorum_fraction = float(quorum_fraction)
        self.min_distinct = int(min_distinct)
        self.min_quorum = int(min_quorum)
        self.max_quorum = int(max_quorum)

        self._current_beat: int = 0
        self._current_scene: Optional[str] = None
        self._has_utterances: bool = False
        self._current_beat_speakers: set[str] = set()
        self._scene_speakers: set[str] = set()
        self._known_speakers: set[str] = set()
        self._last_speaker: Optional[str] = None

    @property
    def current_beat(self) -> int:
        return self._current_beat

    @property
    def current_scene(self) -> Optional[str]:
        return self._current_scene

    def active_quorum(self, active_cast: int) -> int:
        return min(
            self.max_quorum,
            max(self.min_quorum, math.ceil(self.quorum_fraction * max(1, active_cast))),
        )

    def assign(
        self,
        track: str,
        speaker: Optional[str] = None,
        round_id: Optional[int] = None,
        scene_id: Optional[str] = None,
    ) -> BeatAssignment:
        if track not in VALID_TRACKS:
            raise ValueError(f"Invalid track {track!r}.")

        scene_changed = False
        if scene_id is not None:
            if self._current_scene is not None and scene_id != self._current_scene:
                scene_changed = self._has_utterances or self._current_beat > 0
            elif self._current_scene is None and self._has_utterances:
                scene_changed = True
            self._current_scene = scene_id

        if round_id is not None:
            rid = int(round_id)
            opened_new = rid != self._current_beat
            if opened_new:
                self._current_beat = rid
                self._current_beat_speakers = set()
                self._last_speaker = None
            if scene_changed:
                self._scene_speakers = set()
            if track == "utterance" and speaker is not None:
                self._register_utterance(speaker)
            return BeatAssignment(rid, opened_new, scene_changed and self._has_utterances, "explicit_round")

        if scene_changed:
            self._current_beat = max(1, self._current_beat + 1)
            self._current_beat_speakers = set()
            self._scene_speakers = set()
            self._last_speaker = None
            if track == "utterance" and speaker is not None:
                self._register_utterance(speaker)
            return BeatAssignment(self._current_beat, True, True, "scene_change")

        if track != "utterance":
            if self._current_beat == 0:
                self._current_beat = 1
                return BeatAssignment(1, True, False, "non_utterance_initial")
            return BeatAssignment(self._current_beat, False, False, "non_utterance")

        if not speaker:
            raise ValueError("Utterance events must provide a non-empty speaker.")

        if self._current_beat == 0:
            self._current_beat = 1
            self._register_utterance(speaker)
            return BeatAssignment(1, True, False, "initial")

        if not self._current_beat_speakers:
            self._register_utterance(speaker)
            return BeatAssignment(self._current_beat, False, False, "first_utterance_in_beat")

        if speaker == self._last_speaker:
            self._register_utterance(speaker)
            return BeatAssignment(self._current_beat, False, False, "same_speaker_merge")

        active_cast = len(self._scene_speakers | {speaker})
        effective_min_distinct = self.min_distinct if active_cast >= 2 else 1
        quorum = self.active_quorum(active_cast)
        n_curr = len(self._current_beat_speakers)

        if speaker in self._current_beat_speakers and n_curr >= effective_min_distinct:
            reason = "speaker_repeat"
        elif n_curr >= quorum:
            reason = "quorum"
        else:
            self._register_utterance(speaker)
            return BeatAssignment(self._current_beat, False, False, "continue")

        self._current_beat += 1
        self._current_beat_speakers = set()
        self._register_utterance(speaker)
        return BeatAssignment(self._current_beat, True, False, reason)

    def _register_utterance(self, speaker: str) -> None:
        self._has_utterances = True
        self._known_speakers.add(speaker)
        self._scene_speakers.add(speaker)
        self._current_beat_speakers.add(speaker)
        self._last_speaker = speaker


@dataclass(frozen=True)
class _LedgerEntry:
    event: StreamEvent
    beat_id: int
    is_scene_boundary: bool
    speaker_uid: Optional[int]


class CausalStreamLedger:
    """Append-only multi-track causal event ledger producing read-only InteractionState slices."""

    def __init__(
        self,
        *,
        scheduler: Optional[AdaptiveMacroBeatScheduler] = None,
        dim: Optional[int] = None,
        feature_names: Optional[Sequence[str]] = None,
    ) -> None:
        if dim is not None and dim <= 0:
            raise ValueError("dim must be positive.")
        if dim is not None and feature_names is not None and len(feature_names) != dim:
            raise ValueError("feature_names length must match dim.")
        self.scheduler = scheduler or AdaptiveMacroBeatScheduler()
        self._dim: Optional[int] = int(dim) if dim is not None else (
            len(feature_names) if feature_names is not None else None
        )
        self._feature_names: Optional[Tuple[str, ...]] = (
            tuple(str(f) for f in feature_names) if feature_names is not None else None
        )
        self._entries: List[_LedgerEntry] = []
        self._speaker_to_uid: Dict[str, int] = {}
        self._uid_to_speaker: List[str] = []

    def __len__(self) -> int:
        return len(self._entries)

    @property
    def dim(self) -> Optional[int]:
        return self._dim

    @property
    def speaker_uids(self) -> Dict[str, int]:
        return dict(self._speaker_to_uid)

    def speaker_uid(self, speaker: str) -> int:
        return self._speaker_to_uid[speaker]

    def append(
        self,
        track: str,
        speaker: Optional[str] = None,
        text: str = "",
        vector: Optional[np.ndarray] = None,
        round_id: Optional[int] = None,
        scene_id: Optional[str] = None,
        nli_stance: Optional[float] = None,
        nli_confidence: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> StreamEvent:
        if track not in VALID_TRACKS:
            raise ValueError(
                f"Invalid stream track {track!r}; expected one of {sorted(VALID_TRACKS)}."
            )

        uid: Optional[int] = None
        if track == "utterance":
            if not speaker or not str(speaker).strip():
                raise ValueError("Utterance events require a non-empty speaker.")
            if vector is None:
                raise ValueError("Utterance events require a 1D embedding vector.")
            vec_arr = np.asarray(vector, dtype=float)
            if vec_arr.ndim != 1 or vec_arr.shape[0] == 0:
                raise ValueError(
                    f"Utterance vector must be non-empty 1D, got shape {vec_arr.shape}."
                )
            if self._dim is None:
                self._dim = int(vec_arr.shape[0])
            elif int(vec_arr.shape[0]) != self._dim:
                raise ValueError(
                    f"Utterance vector dimension {vec_arr.shape[0]} does not match ledger dim {self._dim}."
                )

            spk_key = str(speaker)
            if spk_key not in self._speaker_to_uid:
                uid = len(self._uid_to_speaker)
                self._speaker_to_uid[spk_key] = uid
                self._uid_to_speaker.append(spk_key)
            else:
                uid = self._speaker_to_uid[spk_key]
            speaker_val: Optional[str] = spk_key
        else:
            speaker_val = str(speaker) if speaker is not None else None

        assignment = self.scheduler.assign(
            track=track,
            speaker=speaker_val,
            round_id=round_id,
            scene_id=scene_id,
        )
        seq = len(self._entries)
        event = StreamEvent(
            seq=seq,
            track=track,
            speaker=speaker_val,
            text=str(text),
            vector=vector,
            round_id=assignment.beat_id,
            scene_id=scene_id,
            nli_stance=float(nli_stance) if nli_stance is not None else None,
            nli_confidence=(
                float(nli_confidence) if nli_confidence is not None else None
            ),
            metadata=dict(metadata) if metadata is not None else {},
        )
        self._entries.append(
            _LedgerEntry(
                event=event,
                beat_id=assignment.beat_id,
                is_scene_boundary=assignment.is_scene_boundary,
                speaker_uid=uid,
            )
        )
        return event

    def _slice_entries(self, up_to_seq: Optional[int] = None) -> List[_LedgerEntry]:
        if up_to_seq is None:
            return list(self._entries)
        cutoff = int(up_to_seq)
        if cutoff < 0:
            raise ValueError("up_to_seq must be non-negative.")
        return self._entries[: min(cutoff + 1, len(self._entries))]

    def events(
        self,
        up_to_seq: Optional[int] = None,
        *,
        tracks: Optional[Sequence[str]] = None,
    ) -> Tuple[StreamEvent, ...]:
        entries = self._slice_entries(up_to_seq)
        if tracks is None:
            return tuple(e.event for e in entries)
        allowed = set(tracks)
        return tuple(e.event for e in entries if e.event.track in allowed)

    def speakers(self, up_to_seq: Optional[int] = None) -> Tuple[str, ...]:
        entries = self._slice_entries(up_to_seq)
        max_uid = -1
        for entry in entries:
            if entry.speaker_uid is not None and entry.speaker_uid > max_uid:
                max_uid = entry.speaker_uid
        if max_uid < 0:
            return ()
        return tuple(self._uid_to_speaker[: max_uid + 1])

    def setting_anchors(
        self, up_to_seq: Optional[int] = None
    ) -> Tuple[Dict[str, Any], ...]:
        out: List[Dict[str, Any]] = []
        for entry in self._slice_entries(up_to_seq):
            ev = entry.event
            if ev.track != "setting_anchor":
                continue
            label = str(ev.metadata.get("label") or ev.speaker or ev.text)
            out.append(
                {
                    "seq": ev.seq,
                    "label": label,
                    "text": ev.text,
                    "vector": ev.vector,
                    "round_id": entry.beat_id,
                    "scene_id": ev.scene_id,
                    "metadata": dict(ev.metadata),
                }
            )
        return tuple(out)

    def exogenous_shocks(
        self, up_to_seq: Optional[int] = None
    ) -> Tuple[ExogenousShock, ...]:
        out: List[ExogenousShock] = []
        for entry in self._slice_entries(up_to_seq):
            ev = entry.event
            if ev.track != "event_shock":
                continue
            label = str(ev.metadata.get("label") or ev.speaker or "event_shock")
            out.append(
                ExogenousShock(
                    round_id=entry.beat_id,
                    label=label,
                    text=ev.text,
                    vector=ev.vector,
                    metadata=dict(ev.metadata),
                )
            )
        return tuple(out)

    def n_beats(self, up_to_seq: Optional[int] = None) -> int:
        beats = {
            e.beat_id
            for e in self._slice_entries(up_to_seq)
            if e.event.track == "utterance"
        }
        return len(beats)

    def n_scenes(self, up_to_seq: Optional[int] = None) -> int:
        entries = self._slice_entries(up_to_seq)
        return 1 + sum(1 for e in entries if e.is_scene_boundary)

    def warmup_status(self, up_to_seq: Optional[int] = None) -> Dict[str, Any]:
        return compute_warmup_phase(
            self.n_beats(up_to_seq), self.n_scenes(up_to_seq)
        )

    def to_interaction_state(
        self,
        up_to_seq: Optional[int] = None,
        *,
        window_beats: Optional[int] = None,
    ) -> InteractionState:
        """Materialize a strictly causal, read-only InteractionState over events <= up_to_seq."""
        if window_beats is not None and int(window_beats) <= 0:
            raise ValueError("window_beats must be a positive integer.")

        entries = self._slice_entries(up_to_seq)
        utterance_entries = [e for e in entries if e.event.track == "utterance"]
        if not utterance_entries:
            raise ValueError(
                "No utterance events available up to the requested sequence."
            )

        assert self._dim is not None
        d = self._dim
        max_uid = max(
            e.speaker_uid for e in utterance_entries if e.speaker_uid is not None
        )
        speakers = tuple(self._uid_to_speaker[: max_uid + 1])
        N = len(speakers)

        all_rounds = sorted({e.beat_id for e in utterance_entries})
        if window_beats is not None and len(all_rounds) > int(window_beats):
            rounds = tuple(all_rounds[-int(window_beats) :])
        else:
            rounds = tuple(all_rounds)
        T = len(rounds)
        round_to_idx = {r: idx for idx, r in enumerate(rounds)}

        Z_sum = np.zeros((T, N, d), dtype=float)
        counts = np.zeros((T, N), dtype=int)
        spoken_mask = np.zeros((T, N), dtype=bool)

        stance_sum = np.zeros((T, N), dtype=float)
        stance_cnt = np.zeros((T, N), dtype=int)
        conf_sum = np.zeros((T, N), dtype=float)
        conf_cnt = np.zeros((T, N), dtype=int)
        has_stance = False
        has_conf = False

        for entry in utterance_entries:
            t_idx = round_to_idx.get(entry.beat_id)
            if t_idx is None or entry.speaker_uid is None:
                continue
            uid = entry.speaker_uid
            ev = entry.event
            assert ev.vector is not None
            Z_sum[t_idx, uid] += ev.vector
            counts[t_idx, uid] += 1
            spoken_mask[t_idx, uid] = True
            if ev.nli_stance is not None:
                stance_sum[t_idx, uid] += ev.nli_stance
                stance_cnt[t_idx, uid] += 1
                has_stance = True
            if ev.nli_confidence is not None:
                conf_sum[t_idx, uid] += ev.nli_confidence
                conf_cnt[t_idx, uid] += 1
                has_conf = True

        Z_raw = np.zeros((T, N, d), dtype=float)
        nz = counts > 0
        Z_raw[nz] = Z_sum[nz] / counts[nz, np.newaxis]

        stance_matrix: Optional[np.ndarray] = None
        if has_stance:
            stance_matrix = np.zeros((T, N), dtype=float)
            s_nz = stance_cnt > 0
            stance_matrix[s_nz] = stance_sum[s_nz] / stance_cnt[s_nz]

        stance_confidence: Optional[np.ndarray] = None
        if has_conf:
            stance_confidence = np.zeros((T, N), dtype=float)
            c_nz = conf_cnt > 0
            stance_confidence[c_nz] = conf_sum[c_nz] / conf_cnt[c_nz]

        boundary_beats = [e.beat_id for e in entries if e.is_scene_boundary]
        scene_boundaries: List[int] = []
        for t_idx in range(1, T):
            b_prev = rounds[t_idx - 1]
            b_curr = rounds[t_idx]
            if any(b_prev < b <= b_curr for b in boundary_beats):
                scene_boundaries.append(t_idx)

        min_round, max_round = rounds[0], rounds[-1]
        shocks = [
            sh
            for sh in self.exogenous_shocks(up_to_seq)
            if window_beats is None or (min_round <= sh.round_id <= max_round)
        ]

        feature_names = (
            self._feature_names
            if self._feature_names is not None
            else tuple(f"dim_{j}" for j in range(d))
        )
        effective_seq = entries[-1].event.seq
        n_anchors = sum(1 for e in entries if e.event.track == "setting_anchor")

        state = InteractionState.from_raw(
            Z_raw,
            spoken_mask=spoken_mask,
            rounds=rounds,
            speakers=speakers,
            feature_names=feature_names,
            silence_policy=SilencePolicy.GATED,
            scene_boundaries=scene_boundaries,
            exogenous_shocks=shocks,
            stance_matrix=stance_matrix,
            stance_confidence=stance_confidence,
            is_per_trace_centered=False,
            encoder_metadata={
                "source": "causal_stream_ledger",
                "up_to_seq": effective_seq,
                "window_beats": window_beats,
                "n_setting_anchors": n_anchors,
                "n_scenes": 1 + len(boundary_beats),
            },
        )
        state.assert_causal_safe()
        return state


def _canonicalize_basis_signs(basis: np.ndarray) -> np.ndarray:
    out = np.array(basis, dtype=float, copy=True)
    for j in range(out.shape[1]):
        col = out[:, j]
        pivot = int(np.argmax(np.abs(col)))
        if col[pivot] < 0.0:
            out[:, j] = -col
    return out


def _complete_orthonormal_basis(
    active: np.ndarray,
    d: int,
    k: int,
    reference: Optional[np.ndarray] = None,
) -> np.ndarray:
    cols: List[np.ndarray] = [active[:, j].copy() for j in range(active.shape[1])]

    candidates: List[np.ndarray] = []
    if reference is not None and reference.shape[0] == d:
        for j in range(reference.shape[1]):
            candidates.append(reference[:, j])
    for i in range(d):
        e = np.zeros(d, dtype=float)
        e[i] = 1.0
        candidates.append(e)

    for cand in candidates:
        if len(cols) >= k:
            break
        v = cand.copy()
        for existing in cols:
            v -= float(np.dot(v, existing)) * existing
        norm = float(np.linalg.norm(v))
        if norm > 1e-10:
            cols.append(v / norm)

    return np.column_stack(cols) if cols else np.zeros((d, 0), dtype=float)


def _pad_to_3d(coords: np.ndarray) -> np.ndarray:
    m, k = coords.shape
    if k >= 3:
        return np.array(coords[:, :3], dtype=float, copy=True)
    out = np.zeros((m, 3), dtype=float)
    if k > 0:
        out[:, :k] = coords
    return out


@dataclass(frozen=True)
class ProjectionUpdate:
    """Result of a causal Procrustes-locked 3D projection step."""

    coords_3d: np.ndarray
    basis: np.ndarray
    delta_theta_deg: float
    tectonic_shift: bool
    var_explained: Tuple[float, float, float]

    def __post_init__(self) -> None:
        coords = np.array(self.coords_3d, dtype=float, copy=True)
        basis = np.array(self.basis, dtype=float, copy=True)
        coords.setflags(write=False)
        basis.setflags(write=False)
        object.__setattr__(self, "coords_3d", coords)
        object.__setattr__(self, "basis", basis)


class ProcrustesOnlineProjector:
    """Causal incremental 3D PCA projector with Orthogonal Procrustes sign/rotation locking."""

    def __init__(
        self,
        *,
        min_samples: int = 4,
        tectonic_threshold_deg: float = 25.0,
    ) -> None:
        if min_samples < 2:
            raise ValueError("min_samples must be at least 2.")
        if tectonic_threshold_deg <= 0.0:
            raise ValueError("tectonic_threshold_deg must be positive.")
        self.min_samples = int(min_samples)
        self.tectonic_threshold_deg = float(tectonic_threshold_deg)
        self._prev_basis: Optional[np.ndarray] = None
        self._latest_basis: Optional[np.ndarray] = None
        self._latest_mean: Optional[np.ndarray] = None

    @property
    def is_initialized(self) -> bool:
        return self._prev_basis is not None

    @property
    def basis(self) -> Optional[np.ndarray]:
        if self._latest_basis is None:
            return None
        b = self._latest_basis.copy()
        b.setflags(write=False)
        return b

    def project(self, X: np.ndarray) -> np.ndarray:
        if self._latest_basis is None or self._latest_mean is None:
            raise RuntimeError("Projector has not been updated yet.")
        arr = np.asarray(X, dtype=float)
        was_1d = arr.ndim == 1
        if was_1d:
            arr = arr[np.newaxis, :]
        if arr.ndim != 2 or arr.shape[1] != self._latest_basis.shape[0]:
            raise ValueError(
                f"Expected shape (M, {self._latest_basis.shape[0]}), got {arr.shape}."
            )
        coords_3d = _pad_to_3d((arr - self._latest_mean) @ self._latest_basis)
        return coords_3d[0] if was_1d else coords_3d

    def update(self, X_causal: np.ndarray) -> ProjectionUpdate:
        arr = np.asarray(X_causal, dtype=float)
        if arr.ndim != 2:
            raise ValueError(f"X_causal must be 2D (M, d), got shape {arr.shape}.")
        M, d = arr.shape
        if d == 0:
            raise ValueError("X_causal must have at least one feature dimension.")
        if self._prev_basis is not None and self._prev_basis.shape[0] != d:
            raise ValueError(
                f"Dimension mismatch: expected d={self._prev_basis.shape[0]}, got d={d}."
            )

        k = min(3, M, d)
        if M == 0:
            empty_basis = np.zeros((d, 0), dtype=float)
            self._latest_basis = empty_basis
            self._latest_mean = np.zeros(d, dtype=float)
            return ProjectionUpdate(
                coords_3d=np.zeros((0, 3), dtype=float),
                basis=empty_basis,
                delta_theta_deg=0.0,
                tectonic_shift=False,
                var_explained=(0.0, 0.0, 0.0),
            )

        mu = arr.mean(axis=0)
        centered = arr - mu
        _, s, Vt = np.linalg.svd(centered, full_matrices=False)
        total_var = float(np.sum(s * s))
        tol = max(1e-12, 1e-10 * float(s[0])) if s.size > 0 and s[0] > 0.0 else 1e-12
        r_eff = min(k, int(np.sum(s > tol)))

        active_raw = Vt[:r_eff].T if r_eff > 0 else np.zeros((d, 0), dtype=float)

        if self._prev_basis is None:
            target_k = min(3, d) if M < self.min_samples else k
            basis_init = _complete_orthonormal_basis(
                _canonicalize_basis_signs(active_raw), d, target_k
            )
            coords_k = centered @ basis_init
            if M >= self.min_samples:
                self._prev_basis = basis_init
            self._latest_basis = basis_init
            self._latest_mean = mu
            return ProjectionUpdate(
                coords_3d=_pad_to_3d(coords_k),
                basis=basis_init,
                delta_theta_deg=0.0,
                tectonic_shift=False,
                var_explained=self._axis_var_explained(coords_k, total_var),
            )

        prev = self._prev_basis
        k_prev = prev.shape[1]
        basis_t = _complete_orthonormal_basis(active_raw, d, k_prev, reference=prev)

        R_t, _ = orthogonal_procrustes(basis_t, prev)
        basis_aligned = basis_t @ R_t

        angles = subspace_angles(basis_t, prev)
        delta_theta_deg = float(np.degrees(float(np.max(angles)))) if angles.size > 0 else 0.0
        tectonic_shift = delta_theta_deg > self.tectonic_threshold_deg

        coords_k = centered @ basis_aligned
        coords_3d = _pad_to_3d(coords_k)
        var_exp = self._axis_var_explained(coords_k, total_var)

        self._prev_basis = basis_aligned
        self._latest_basis = basis_aligned
        self._latest_mean = mu

        return ProjectionUpdate(
            coords_3d=coords_3d,
            basis=basis_aligned,
            delta_theta_deg=delta_theta_deg,
            tectonic_shift=tectonic_shift,
            var_explained=var_exp,
        )

    @staticmethod
    def _axis_var_explained(
        coords_k: np.ndarray, total_var: float
    ) -> Tuple[float, float, float]:
        if total_var <= 1e-12:
            return (0.0, 0.0, 0.0)
        axis_vars = [
            float(np.sum(coords_k[:, j] ** 2)) / total_var
            for j in range(min(3, coords_k.shape[1]))
        ]
        while len(axis_vars) < 3:
            axis_vars.append(0.0)
        return (axis_vars[0], axis_vars[1], axis_vars[2])


@dataclass(frozen=True)
class _FieldPoint:
    x: float
    z: float
    weight: float
    terms: Tuple[str, ...]


@dataclass
class _TrackedBasin:
    basin_id: int
    x: float
    z: float
    birth_step: int
    active: bool = True


@dataclass(frozen=True)
class PotentialBasin:
    """Persistent topological well in the additive 2D potential field."""

    basin_id: int
    x: float
    z: float
    depth: float
    birth_step: int
    top_terms: Tuple[str, ...] = ()


class AdditivePotentialField:
    """Incremental 2D Gaussian-mixture potential field with hysteretic scaling and persistent basin IDs."""

    def __init__(
        self,
        *,
        n_grid: int = 41,
        half_extent: float = 3.5,
        sigma: float = 0.65,
        rescale_trigger: float = 0.85,
        match_radius: Optional[float] = None,
    ) -> None:
        if n_grid < 5:
            raise ValueError("n_grid must be at least 5.")
        if half_extent <= 0.0 or sigma <= 0.0:
            raise ValueError("half_extent and sigma must be positive.")
        if not (0.0 < rescale_trigger < 1.0):
            raise ValueError("rescale_trigger must lie in (0, 1).")

        self.n_grid = int(n_grid)
        self.half_extent = float(half_extent)
        self.sigma = float(sigma)
        self.rescale_trigger = float(rescale_trigger)
        self.match_radius = (
            float(match_radius) if match_radius is not None else float(1.5 * self.sigma)
        )
        self._inv_2s2 = 0.5 / (self.sigma * self.sigma)

        self._xs = np.linspace(-self.half_extent, self.half_extent, self.n_grid, dtype=float)
        self._zs = self._xs.copy()
        self._grid = np.zeros((self.n_grid, self.n_grid), dtype=float)
        self._points: List[_FieldPoint] = []
        self._tracked: Dict[int, _TrackedBasin] = {}
        self._next_basin_id: int = 0
        self._step: int = 0

    @property
    def grid(self) -> np.ndarray:
        view = self._grid.view()
        view.setflags(write=False)
        return view

    @property
    def axes(self) -> Tuple[np.ndarray, np.ndarray]:
        xs = self._xs.view()
        zs = self._zs.view()
        xs.setflags(write=False)
        zs.setflags(write=False)
        return xs, zs

    @property
    def n_points(self) -> int:
        return len(self._points)

    def evaluate(self, x: float, z: float) -> float:
        if not self._points:
            return 0.0
        px = np.fromiter((p.x for p in self._points), dtype=float, count=len(self._points))
        pz = np.fromiter((p.z for p in self._points), dtype=float, count=len(self._points))
        pw = np.fromiter((p.weight for p in self._points), dtype=float, count=len(self._points))
        d2 = (x - px) ** 2 + (z - pz) ** 2
        return float(-np.sum(pw * np.exp(-d2 * self._inv_2s2)))

    def add_point(
        self,
        x: float,
        z: float,
        weight: float = 1.0,
        label_terms: Optional[Sequence[str]] = None,
    ) -> bool:
        """Incrementally add a weighted Gaussian well; returns True if the grid rescaled."""
        w = float(weight)
        if w < 0.0:
            raise ValueError("weight must be non-negative.")
        xf = float(x)
        zf = float(z)
        terms = tuple(str(t) for t in label_terms) if label_terms else ()
        self._points.append(_FieldPoint(x=xf, z=zf, weight=w, terms=terms))
        self._step += 1

        max_coord = max(abs(xf), abs(zf))
        if max_coord > self.rescale_trigger * self.half_extent:
            while max_coord > self.rescale_trigger * self.half_extent:
                self.half_extent *= GOLDEN_RATIO
            self._rebuild_grid()
            return True

        if w > 0.0:
            gx = np.exp(-((self._xs - xf) ** 2) * self._inv_2s2)
            gz = np.exp(-((self._zs - zf) ** 2) * self._inv_2s2)
            self._grid -= w * np.outer(gx, gz)
        return False

    def _rebuild_grid(self) -> None:
        self._xs = np.linspace(-self.half_extent, self.half_extent, self.n_grid, dtype=float)
        self._zs = self._xs.copy()
        if not self._points:
            self._grid = np.zeros((self.n_grid, self.n_grid), dtype=float)
            return
        n = len(self._points)
        px = np.fromiter((p.x for p in self._points), dtype=float, count=n)
        pz = np.fromiter((p.z for p in self._points), dtype=float, count=n)
        pw = np.fromiter((p.weight for p in self._points), dtype=float, count=n)
        gx = np.exp(-((self._xs[:, None] - px[None, :]) ** 2) * self._inv_2s2)
        gz = np.exp(-((self._zs[:, None] - pz[None, :]) ** 2) * self._inv_2s2)
        self._grid = -((gx * pw[None, :]) @ gz.T)

    def detect_basins(
        self,
        min_depth: float = 0.35,
        min_sep_cells: int = 4,
        *,
        match_radius: Optional[float] = None,
        top_k_terms: int = 4,
    ) -> List[PotentialBasin]:
        """Detect local potential minima and match them to persistent basin IDs."""
        if not self._points:
            for tracked in self._tracked.values():
                tracked.active = False
            return []
        radius = self.match_radius if match_radius is None else float(match_radius)
        depth_grid = -self._grid
        local_min = minimum_filter(self._grid, size=3, mode="constant", cval=np.inf)
        is_min = (self._grid == local_min) & (depth_grid >= float(min_depth))

        raw_coords = np.argwhere(is_min)
        if raw_coords.size == 0:
            for tracked in self._tracked.values():
                tracked.active = False
            return []

        raw_candidates = sorted(
            (
                (float(depth_grid[ix, iz]), int(ix), int(iz))
                for ix, iz in raw_coords
            ),
            key=lambda item: (-item[0], item[1], item[2]),
        )

        selected: List[Tuple[float, float, float]] = []
        selected_cells: List[Tuple[int, int]] = []
        step_x = float(self._xs[1] - self._xs[0])
        step_z = float(self._zs[1] - self._zs[0])
        min_sep_sq = float(min_sep_cells * min_sep_cells)

        for depth, ix, iz in raw_candidates:
            if any(
                (ix - sx) ** 2 + (iz - sz) ** 2 < min_sep_sq
                for sx, sz in selected_cells
            ):
                continue
            selected_cells.append((ix, iz))
            rx = self._refine_axis(self._grid[:, iz], ix, self._xs[ix], step_x)
            rz = self._refine_axis(self._grid[ix, :], iz, self._zs[iz], step_z)
            selected.append((rx, rz, depth))

        matched_ids: Dict[int, int] = {}
        active_prior = [b for b in self._tracked.values() if b.active]
        dormant_prior = [b for b in self._tracked.values() if not b.active]

        unmatched_cand = list(range(len(selected)))
        for pool in (active_prior, dormant_prior):
            if not pool or not unmatched_cand:
                continue
            cost = np.full((len(pool), len(unmatched_cand)), 1e9, dtype=float)
            for r_i, basin in enumerate(pool):
                for c_i, cand_idx in enumerate(unmatched_cand):
                    cx, cz, _ = selected[cand_idx]
                    dist = math.hypot(cx - basin.x, cz - basin.z)
                    if dist <= radius:
                        cost[r_i, c_i] = dist
            row_ind, col_ind = linear_sum_assignment(cost)
            newly_matched: set[int] = set()
            for r_i, c_i in zip(row_ind, col_ind):
                if cost[r_i, c_i] <= radius:
                    cand_idx = unmatched_cand[c_i]
                    matched_ids[cand_idx] = pool[r_i].basin_id
                    newly_matched.add(cand_idx)
            unmatched_cand = [c for c in unmatched_cand if c not in newly_matched]

        for tracked in self._tracked.values():
            tracked.active = False

        for cand_idx, basin_id in matched_ids.items():
            cx, cz, _ = selected[cand_idx]
            tracked = self._tracked[basin_id]
            tracked.x = cx
            tracked.z = cz
            tracked.active = True

        unmatched_sorted = sorted(
            unmatched_cand,
            key=lambda idx: (
                -selected[idx][2],
                round(selected[idx][0], 6),
                round(selected[idx][1], 6),
            ),
        )
        for cand_idx in unmatched_sorted:
            cx, cz, _ = selected[cand_idx]
            bid = self._next_basin_id
            self._next_basin_id += 1
            self._tracked[bid] = _TrackedBasin(
                basin_id=bid, x=cx, z=cz, birth_step=self._step, active=True
            )
            matched_ids[cand_idx] = bid

        basins: List[PotentialBasin] = []
        for cand_idx, (cx, cz, depth) in enumerate(selected):
            bid = matched_ids[cand_idx]
            tracked = self._tracked[bid]
            terms = self._basin_top_terms(cx, cz, top_k=top_k_terms)
            basins.append(
                PotentialBasin(
                    basin_id=bid,
                    x=cx,
                    z=cz,
                    depth=depth,
                    birth_step=tracked.birth_step,
                    top_terms=terms,
                )
            )
        basins.sort(key=lambda b: b.basin_id)
        return basins

    @staticmethod
    def _refine_axis(
        line: np.ndarray, idx: int, center: float, spacing: float
    ) -> float:
        if idx <= 0 or idx >= line.shape[0] - 1:
            return float(center)
        v_prev = float(line[idx - 1])
        v_curr = float(line[idx])
        v_next = float(line[idx + 1])
        denom = v_prev - 2.0 * v_curr + v_next
        if denom <= 1e-12:
            return float(center)
        offset = float(np.clip(0.5 * (v_prev - v_next) / denom, -0.5, 0.5))
        return float(center + offset * spacing)

    def _basin_top_terms(self, x: float, z: float, *, top_k: int) -> Tuple[str, ...]:
        if top_k <= 0 or not self._points:
            return ()
        cutoff_sq = (2.0 * self.sigma) ** 2
        scores: Dict[str, float] = {}
        for pt in self._points:
            if not pt.terms:
                continue
            d2 = (pt.x - x) ** 2 + (pt.z - z) ** 2
            if d2 > cutoff_sq:
                continue
            w = pt.weight * math.exp(-d2 * self._inv_2s2)
            for term in pt.terms:
                scores[term] = scores.get(term, 0.0) + w
        ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
        return tuple(term for term, _ in ranked[:top_k])
