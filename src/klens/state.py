from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np


class SilencePolicy(str, Enum):
    GATED = "gated"
    LEGACY_CARRY_FORWARD = "carry_forward"


@dataclass(frozen=True)
class ExogenousShock:
    round_id: int
    label: str
    text: str = ""
    vector: Optional[np.ndarray] = None
    metadata: Dict[str, object] = field(default_factory=dict)


def _carry_forward_with_scenes(
    Z_raw: np.ndarray,
    spoken_mask: np.ndarray,
    scene_boundaries: Sequence[int] = (),
) -> Tuple[np.ndarray, np.ndarray]:
    T, N, d = Z_raw.shape
    boundary_set = {int(b) for b in scene_boundaries if 0 < int(b) < T}
    Z_cf = np.zeros((T, N, d), dtype=float)
    appeared = np.zeros((T, N), dtype=bool)
    last_state = np.zeros((N, d), dtype=float)
    seen = np.zeros(N, dtype=bool)

    for t in range(T):
        if t in boundary_set:
            last_state.fill(0.0)
            seen.fill(False)
        for i in range(N):
            if spoken_mask[t, i]:
                last_state[i] = Z_raw[t, i]
                seen[i] = True
                Z_cf[t, i] = Z_raw[t, i]
                appeared[t, i] = True
            elif seen[i]:
                Z_cf[t, i] = last_state[i]
                appeared[t, i] = True

    return Z_cf, appeared


@dataclass(frozen=True)
class InteractionState:
    """Domain-neutral multi-agent interaction state enforcing KLens's structural invariants:

    - `Z_cf` is read-only and unmutated (room-field cannot contaminate speaker ego-motion).
    - `spoken_mask` (spoke on beat t) is strictly separated from `present_mask` (present in room/scene).
    - `exogenous_shocks` (u_t: moderator prompts, narrator/event beats) live outside speaker turns.
    - `is_per_trace_centered` guards causal operators against algebraic zero-sum bias.
    """

    Z_raw: np.ndarray
    Z_cf: np.ndarray
    spoken_mask: np.ndarray
    present_mask: np.ndarray
    rounds: Tuple[int, ...]
    speakers: Tuple[str, ...]
    feature_names: Tuple[str, ...]
    silence_policy: SilencePolicy = SilencePolicy.GATED
    scene_boundaries: Tuple[int, ...] = ()
    exogenous_shocks: Tuple[ExogenousShock, ...] = ()
    stance_matrix: Optional[np.ndarray] = None
    stance_confidence: Optional[np.ndarray] = None
    is_per_trace_centered: bool = False
    encoder_metadata: Dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.Z_raw.ndim != 3 or self.Z_cf.shape != self.Z_raw.shape:
            raise ValueError(
                f"Z_raw {self.Z_raw.shape} and Z_cf {self.Z_cf.shape} must share 3D shape (T, N, d)."
            )
        T, N, d = self.Z_raw.shape
        if self.spoken_mask.shape != (T, N) or self.present_mask.shape != (T, N):
            raise ValueError(
                f"Masks must have shape ({T}, {N}), got spoken={self.spoken_mask.shape}, present={self.present_mask.shape}."
            )
        if np.any(self.spoken_mask & ~self.present_mask):
            raise ValueError(
                "Invariant violation: spoken_mask cannot be True where present_mask is False."
            )
        if len(self.rounds) != T or len(self.speakers) != N:
            raise ValueError(
                f"rounds ({len(self.rounds)}) and speakers ({len(self.speakers)}) must match (T={T}, N={N})."
            )
        if len(self.feature_names) != d:
            raise ValueError(
                f"feature_names ({len(self.feature_names)}) must match d={d}."
            )
        for arr in (self.Z_raw, self.Z_cf, self.spoken_mask, self.present_mask):
            arr.setflags(write=False)

    @property
    def shape(self) -> Tuple[int, int, int]:
        return self.Z_cf.shape  # type: ignore[return-value]

    @property
    def num_rounds(self) -> int:
        return int(self.Z_cf.shape[0])

    @property
    def num_speakers(self) -> int:
        return int(self.Z_cf.shape[1])

    @property
    def dim(self) -> int:
        return int(self.Z_cf.shape[2])

    @classmethod
    def from_raw(
        cls,
        Z_raw: np.ndarray,
        spoken_mask: Optional[np.ndarray] = None,
        present_mask: Optional[np.ndarray] = None,
        rounds: Optional[Sequence[int]] = None,
        speakers: Optional[Sequence[str]] = None,
        feature_names: Optional[Sequence[str]] = None,
        silence_policy: SilencePolicy | str = SilencePolicy.GATED,
        scene_boundaries: Sequence[int] = (),
        exogenous_shocks: Sequence[ExogenousShock] = (),
        stance_matrix: Optional[np.ndarray] = None,
        stance_confidence: Optional[np.ndarray] = None,
        is_per_trace_centered: bool = False,
        encoder_metadata: Optional[Dict[str, object]] = None,
    ) -> "InteractionState":
        Z_arr = np.array(Z_raw, dtype=float, copy=True)
        if Z_arr.ndim != 3:
            raise ValueError(f"Expected 3D state array (T, N, d), got shape {Z_arr.shape}")
        T, N, d = Z_arr.shape

        policy = SilencePolicy(silence_policy) if isinstance(silence_policy, str) else silence_policy
        sp = (
            np.array(spoken_mask, dtype=bool, copy=True)
            if spoken_mask is not None
            else (np.linalg.norm(Z_arr, axis=2) > 1e-12)
        )
        Z_cf, appeared = _carry_forward_with_scenes(Z_arr, sp, scene_boundaries=scene_boundaries)

        if present_mask is not None:
            pres = np.array(present_mask, dtype=bool, copy=True)
            if np.any(sp & ~pres):
                raise ValueError("spoken_mask cannot be True where present_mask is False.")
            Z_cf = np.where(pres[:, :, np.newaxis], Z_cf, 0.0)
        else:
            pres = appeared

        resolved_rounds = tuple(range(1, T + 1)) if rounds is None else tuple(int(r) for r in rounds)
        resolved_speakers = (
            tuple(f"Agent_{i + 1}" for i in range(N)) if speakers is None else tuple(str(s) for s in speakers)
        )
        resolved_features = (
            tuple(f"dim_{j}" for j in range(d)) if feature_names is None else tuple(str(f) for f in feature_names)
        )

        st_mat = np.array(stance_matrix, dtype=float, copy=True) if stance_matrix is not None else None
        st_conf = np.array(stance_confidence, dtype=float, copy=True) if stance_confidence is not None else None
        if st_mat is not None:
            st_mat.setflags(write=False)
        if st_conf is not None:
            st_conf.setflags(write=False)

        return cls(
            Z_raw=Z_arr,
            Z_cf=Z_cf,
            spoken_mask=sp,
            present_mask=pres,
            rounds=resolved_rounds,
            speakers=resolved_speakers,
            feature_names=resolved_features,
            silence_policy=policy,
            scene_boundaries=tuple(sorted({int(b) for b in scene_boundaries if 0 < int(b) < T})),
            exogenous_shocks=tuple(exogenous_shocks),
            stance_matrix=st_mat,
            stance_confidence=st_conf,
            is_per_trace_centered=bool(is_per_trace_centered),
            encoder_metadata=dict(encoder_metadata or {}),
        )

    def ego_mask(self) -> np.ndarray:
        if self.silence_policy == SilencePolicy.LEGACY_CARRY_FORWARD:
            return self.present_mask
        return self.spoken_mask

    def room_field(self) -> Tuple[np.ndarray, np.ndarray]:
        """Compute unweighted room-field centroid `Z_mean` (T, d) and offsets `Delta_3d` (T, N, d)
        strictly over `present_mask` without mutating `Z_cf`."""
        T, N, d = self.Z_cf.shape
        Z_mean = np.zeros((T, d), dtype=float)
        Delta_3d = np.zeros((T, N, d), dtype=float)
        for t in range(T):
            m_t = self.present_mask[t]
            if np.any(m_t):
                c_t = self.Z_cf[t, m_t].mean(axis=0)
                Z_mean[t] = c_t
                Delta_3d[t, m_t] = self.Z_cf[t, m_t] - c_t
            else:
                c_t = self.Z_cf[t].mean(axis=0)
                Z_mean[t] = c_t
                Delta_3d[t] = self.Z_cf[t] - c_t
        return Delta_3d, Z_mean

    def ego_transitions(self, speaker_idx: int) -> List[Tuple[int, int, np.ndarray]]:
        """Return exact (t_prev, t_curr, velocity_vec) tuples anchored strictly to observed
        ego-motion turns (respecting `scene_boundaries` so velocity never bridges across a scene cut)."""
        mask = self.ego_mask()
        active_ts = [int(t) for t in np.where(mask[:, speaker_idx])[0]]
        boundary_set = set(self.scene_boundaries)
        out: List[Tuple[int, int, np.ndarray]] = []
        for k in range(1, len(active_ts)):
            t_prev = active_ts[k - 1]
            t_curr = active_ts[k]
            if any(b in boundary_set for b in range(t_prev + 1, t_curr + 1)):
                continue
            out.append((t_prev, t_curr, self.Z_cf[t_curr, speaker_idx] - self.Z_cf[t_prev, speaker_idx]))
        return out

    def shocks_at_round(self, round_id: int) -> List[ExogenousShock]:
        return [sh for sh in self.exogenous_shocks if sh.round_id == round_id]

    def assert_causal_safe(self) -> None:
        if self.is_per_trace_centered:
            raise ValueError(
                "Per-trace mean-centered states are invalid upstream of causal temporal operators "
                "(imposes algebraic zero-sum look-ahead). Use raw or out-of-trace reference-mean centering."
            )


DeliberationState = InteractionState
