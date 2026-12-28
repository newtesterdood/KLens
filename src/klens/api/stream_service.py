from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field as dc_field
import math
import os
from pathlib import Path
import queue
import re
import tempfile
import threading
import time
from typing import Any, Deque, Dict, List, Optional, Sequence, Tuple
import uuid
import zlib

import numpy as np

from klens.adaptive_detector import (
    AdaptiveDetectorConfig,
    AdaptiveRegimeDetector,
    resolve_domain_hint,
    snapshot_from_helmholtz,
)
from klens.bundle import load_klens_bundle, load_z_sidecar, save_klens_bundle, save_z_sidecar
from klens.causal_stream import (
    AdaptiveMacroBeatScheduler,
    AdditivePotentialField,
    CausalStreamLedger,
    ProcrustesOnlineProjector,
    VALID_TRACKS,
    compute_warmup_phase,
)
from klens.engine import AnalysisRequest, AnalysisResult, run_analysis
from klens.helmholtz import compute_2d_edmd_helmholtz
from klens.spectral import compute_effective_channels_k_star, compute_koopman_metrics
from klens.vis import simulate_centroid_blending_counterfactual

STREAM_DELTA_SCHEMA_VERSION = "klens.stream_delta.v1"

_TOKEN_RE = re.compile(r"[a-z0-9']{2,}")
_STOPWORDS = frozenset(
    {
        "about",
        "above",
        "after",
        "again",
        "against",
        "also",
        "among",
        "and",
        "any",
        "are",
        "because",
        "been",
        "before",
        "being",
        "between",
        "both",
        "but",
        "can",
        "could",
        "did",
        "does",
        "doing",
        "each",
        "for",
        "from",
        "further",
        "had",
        "has",
        "have",
        "having",
        "here",
        "how",
        "into",
        "its",
        "just",
        "more",
        "most",
        "not",
        "now",
        "off",
        "once",
        "only",
        "other",
        "our",
        "out",
        "over",
        "own",
        "same",
        "she",
        "should",
        "some",
        "such",
        "than",
        "that",
        "the",
        "their",
        "them",
        "then",
        "there",
        "these",
        "they",
        "this",
        "those",
        "through",
        "too",
        "under",
        "until",
        "very",
        "was",
        "were",
        "what",
        "when",
        "where",
        "which",
        "while",
        "who",
        "will",
        "with",
        "would",
        "you",
        "your",
    }
)

_TRACK_ALIASES: Dict[str, str] = {
    "character": "utterance",
    "utterance": "utterance",
    "narrator": "prose",
    "prose": "prose",
    "tool": "tool_call",
    "tool_call": "tool_call",
    "shock": "event_shock",
    "event_shock": "event_shock",
    "anchor": "setting_anchor",
    "setting_anchor": "setting_anchor",
}

_WARMUP_LABELS: Dict[str, str] = {
    "genesis": "Act I · Genesis (R1-R2)",
    "ignition": "Act II · Ignition (R3-R4)",
    "full_telemetry": "Act III · Full Telemetry (R5-R7)",
    "deep_dynamics": "Act IV · Deep Dynamics (R8+)",
}


def resolve_ledger_track(track: str) -> str:
    norm = str(track or "character").strip().lower()
    if norm in _TRACK_ALIASES:
        return _TRACK_ALIASES[norm]
    if norm in VALID_TRACKS:
        return norm
    raise ValueError(
        f"Unsupported stream track {track!r}; expected one of {sorted(set(_TRACK_ALIASES.keys()) | VALID_TRACKS)}."
    )


def _enrich_warmup_payload(raw_warmup: Dict[str, Any]) -> Dict[str, Any]:
    phase = str(raw_warmup.get("phase") or "genesis")
    active = list(raw_warmup.get("active_instruments") or [])
    veiled = list(raw_warmup.get("veiled_instruments") or [])
    return {
        **raw_warmup,
        "label": _WARMUP_LABELS.get(phase, phase.replace("_", " ").title()),
        "unlocked_instruments": active,
        "active_instruments": active,
        "veiled_instruments": veiled,
    }


class IncrementalHashingVectorizer:
    def __init__(self, dim: int = 64) -> None:
        if dim < 8:
            raise ValueError("dim must be at least 8.")
        self.dim = int(dim)
        self._doc_freq: Dict[str, int] = {}
        self._n_docs: int = 0

    def extract_terms(self, text: str, top_k: int = 4) -> Tuple[str, ...]:
        tokens = [tok for tok in _TOKEN_RE.findall(str(text).lower()) if tok not in _STOPWORDS]
        if not tokens:
            return ()
        counts: Dict[str, int] = {}
        for tok in tokens:
            counts[tok] = counts.get(tok, 0) + 1
        ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        return tuple(tok for tok, _ in ranked[:top_k])

    def encode(self, text: str) -> Tuple[np.ndarray, Tuple[str, ...]]:
        raw_tokens = _TOKEN_RE.findall(str(text).lower())
        filtered = [tok for tok in raw_tokens if tok not in _STOPWORDS]
        unigrams = filtered if filtered else raw_tokens
        bigrams = [f"{unigrams[i]}_{unigrams[i + 1]}" for i in range(len(unigrams) - 1)]
        features = unigrams + bigrams

        self._n_docs += 1
        for tok in set(features):
            self._doc_freq[tok] = self._doc_freq.get(tok, 0) + 1

        vec = np.zeros(self.dim, dtype=float)
        if not features:
            vec[0] = 1.0
            return vec, ()

        tf_counts: Dict[str, int] = {}
        for tok in features:
            tf_counts[tok] = tf_counts.get(tok, 0) + 1

        for tok, tf in tf_counts.items():
            h = zlib.crc32(tok.encode("utf-8"))
            idx = h % self.dim
            sign = 1.0 if ((h >> 16) & 1) == 0 else -1.0
            df = self._doc_freq.get(tok, 1)
            idf = 1.0 + math.log((1.0 + self._n_docs) / (1.0 + df))
            vec[idx] += sign * (1.0 + math.log(tf)) * idf

        norm = float(np.linalg.norm(vec))
        if norm > 1e-12:
            vec /= norm
        else:
            vec[0] = 1.0

        return vec, self.extract_terms(text, top_k=4)


@dataclass
class LiveStreamSession:
    session_id: str
    title: str
    dim: int = 64
    novelty_threshold: float = 0.72
    rolling_window: int = 4
    domain: str = "dialogue"
    adaptive_config: Optional[AdaptiveDetectorConfig] = None
    ledger: CausalStreamLedger = dc_field(init=False)
    projector: ProcrustesOnlineProjector = dc_field(init=False)
    field: AdditivePotentialField = dc_field(init=False)
    vectorizer: IncrementalHashingVectorizer = dc_field(init=False)
    adaptive_detector: AdaptiveRegimeDetector = dc_field(init=False)
    created_at_utc: str = dc_field(
        default_factory=lambda: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    )

    def __post_init__(self) -> None:
        self._lock = threading.RLock()
        self.ledger = CausalStreamLedger(
            scheduler=AdaptiveMacroBeatScheduler(
                quorum_fraction=0.6, min_distinct=2, min_quorum=2, max_quorum=8
            ),
            dim=self.dim,
        )
        self.projector = ProcrustesOnlineProjector(
            min_samples=4, tectonic_threshold_deg=25.0
        )
        self.field = AdditivePotentialField(
            n_grid=25, half_extent=3.5, sigma=0.65, rescale_trigger=0.85
        )
        self.vectorizer = IncrementalHashingVectorizer(dim=self.dim)
        self._domain_hint = resolve_domain_hint(self.domain)
        self.adaptive_detector = AdaptiveRegimeDetector(
            config=self.adaptive_config or AdaptiveDetectorConfig(),
            domain_hint=self._domain_hint,
        )
        self._utterance_vectors: List[np.ndarray] = []
        self._latest_speaker_vectors: Dict[str, np.ndarray] = {}
        self._latest_coords: Optional[np.ndarray] = None
        self._novelty_pool: List[np.ndarray] = []
        self._novelty_history: Deque[bool] = deque(maxlen=self.rolling_window)
        self._no_novel_streak: int = 0
        self._total_novel_turns: int = 0
        self._total_utterance_turns: int = 0
        self._initial_spread: Optional[float] = None
        self._last_beat_id: int = 0
        self._spectral_summary: Optional[Dict[str, Any]] = None
        self._helmholtz_payload: Optional[Dict[str, Any]] = None
        self._adaptive_verdict: Optional[Dict[str, Any]] = None
        self._adaptive_history: List[Dict[str, Any]] = []
        self._last_adaptive_code: str = ""
        self._beat_speaker_xy: Dict[int, Dict[str, Tuple[float, float]]] = {}
        self._last_helmholtz_codes: set[str] = set()
        self._deltas: List[Dict[str, Any]] = []
        self._intervention_history: List[Dict[str, Any]] = []
        self._card_counter: int = 0

    def update_adaptive_config(
        self,
        config: AdaptiveDetectorConfig,
        *,
        domain_hint: Optional[str] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            if domain_hint is not None:
                self._domain_hint = resolve_domain_hint(domain_hint)
            self.adaptive_config = config
            self.adaptive_detector.reconfigure(config, domain_hint=self._domain_hint)
            return {
                "session_id": self.session_id,
                "domain_hint": self._domain_hint,
                "config": config.to_dict(),
                "latest_verdict": self._adaptive_verdict,
            }

    def push_turn(
        self,
        speaker: str,
        text: str,
        track: str = "character",
        round_id: Optional[int] = None,
        *,
        scene_id: Optional[str] = None,
        nli_stance: Optional[float] = None,
        nli_confidence: Optional[float] = None,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        with self._lock:
            ledger_track = resolve_ledger_track(track)
            vec, terms = self.vectorizer.encode(text)

            event = self.ledger.append(
                track=ledger_track,
                speaker=speaker,
                text=text,
                vector=vec,
                round_id=round_id,
                scene_id=scene_id,
                nli_stance=nli_stance,
                nli_confidence=nli_confidence,
                metadata={"client_track": track},
            )

            current_beat = int(event.round_id or 1)
            beat_opened = current_beat > self._last_beat_id and self._last_beat_id > 0
            self._last_beat_id = max(self._last_beat_id, current_beat)

            proj_x = 0.0
            proj_y = 0.0
            proj_z = 0.0
            tectonic_shift = False
            grassmann_deg = 0.0
            step_rate = 0.0
            rescale_triggered = False
            basins_payload: List[Dict[str, Any]] = []
            intervention_cards: List[Dict[str, Any]] = []
            tier = 1

            if ledger_track == "utterance":
                self._total_utterance_turns += 1
                self._utterance_vectors.append(vec)
                self._latest_speaker_vectors[str(event.speaker)] = vec

                if not self._novelty_pool:
                    max_sim = 0.0
                    is_novel = True
                else:
                    pool_mat = np.vstack(self._novelty_pool[-64:])
                    max_sim = float(np.max(pool_mat @ vec))
                    is_novel = max_sim < self.novelty_threshold

                if is_novel:
                    self._novelty_pool.append(vec)
                    self._no_novel_streak = 0
                    self._total_novel_turns += 1
                else:
                    self._no_novel_streak += 1
                self._novelty_history.append(is_novel)

                window_vecs = self._utterance_vectors[-64:]
                proj_update = self.projector.update(np.vstack(window_vecs))
                latest_xyz = proj_update.coords_3d[-1]
                proj_x = round(float(latest_xyz[0]), 5)
                proj_y = round(float(latest_xyz[1]), 5)
                proj_z = round(float(latest_xyz[2]), 5)
                tectonic_shift = bool(proj_update.tectonic_shift)
                grassmann_deg = round(float(proj_update.delta_theta_deg), 4)

                if self._latest_coords is not None:
                    step_rate = round(
                        float(np.linalg.norm(latest_xyz - self._latest_coords)), 5
                    )
                self._latest_coords = np.array(latest_xyz, dtype=float, copy=True)
                self._beat_speaker_xy.setdefault(current_beat, {})[str(event.speaker)] = (proj_x, proj_y)

                rescale_triggered = bool(
                    self.field.add_point(proj_x, proj_y, weight=1.0, label_terms=terms)
                )
                basins = self.field.detect_basins(min_depth=0.35, min_sep_cells=3)
                basins_payload = [
                    {
                        "basin_id": int(b.basin_id),
                        "x": round(float(b.x), 5),
                        "y": round(float(b.z), 5),
                        "depth": round(float(b.depth), 5),
                        "birth_step": int(b.birth_step),
                        "top_terms": list(b.top_terms),
                    }
                    for b in basins
                ]
                tier = 2

            spread = self._compute_speaker_spread()
            if self._initial_spread is None and spread > 1e-6:
                self._initial_spread = spread
            rolling_novelty = (
                sum(1 for flag in self._novelty_history if flag)
                / float(len(self._novelty_history))
                if self._novelty_history
                else 1.0
            )
            novelty_rate = round(float(rolling_novelty), 4)

            if ledger_track == "utterance":
                intervention_cards = self._check_interventions(
                    round_id=current_beat,
                    novelty_rate=novelty_rate,
                    spread=spread,
                )

            n_beats = self.ledger.n_beats()
            n_scenes = self.ledger.n_scenes()
            active_speakers = list(self.ledger.speakers())

            if (
                ledger_track == "utterance"
                and n_beats >= 2
                and len(active_speakers) >= 2
                and (beat_opened or self._total_utterance_turns % 3 == 0)
            ):
                state = self.ledger.to_interaction_state(window_beats=12)
                abs_l2, t_cert, _, _ = compute_koopman_metrics(
                    state.Z_cf,
                    num_rff=48,
                    active_mask=state.present_mask,
                )
                self._spectral_summary = {
                    "lambda_2": round(float(abs_l2), 4),
                    "t_cert": int(t_cert),
                    "n_beats": int(n_beats),
                }
                xs_h, ys_h = self.field.axes
                beat_ids_sorted = sorted(self._beat_speaker_xy.keys())[-12:]
                if len(beat_ids_sorted) >= 2 and len(active_speakers) >= 2:
                    t_win = len(beat_ids_sorted)
                    n_win = len(active_speakers)
                    traj_2d = np.zeros((t_win, n_win, 2), dtype=np.float64)
                    mask_2d = np.zeros((t_win, n_win), dtype=bool)
                    last_known: Dict[int, Tuple[float, float]] = {}
                    for ti, bid in enumerate(beat_ids_sorted):
                        row_xy = self._beat_speaker_xy.get(bid, {})
                        for si, spk_name in enumerate(active_speakers):
                            if spk_name in row_xy:
                                last_known[si] = row_xy[spk_name]
                            if si in last_known:
                                traj_2d[ti, si, 0] = last_known[si][0]
                                traj_2d[ti, si, 1] = last_known[si][1]
                                mask_2d[ti, si] = True
                    h_res = compute_2d_edmd_helmholtz(
                        traj_2d,
                        appeared_mask=mask_2d,
                        half_extent=float(self.field.half_extent),
                        grid_res=14,
                        num_rff=36,
                        lambda_2=float(abs_l2),
                        round_id=current_beat,
                        extract_streamlines=True,
                    )
                    if h_res is not None:
                        self._helmholtz_payload = h_res.to_payload(include_grids=True, decimals=4)
                        active_last = state.Z_cf[-1, state.present_mask[-1]] if np.any(state.present_mask[-1]) else state.Z_cf[-1]
                        k_star_live = float(compute_effective_channels_k_star(active_last)) if len(active_last) >= 2 else 1.0
                        cum_novelty = (
                            float(self._total_novel_turns) / float(max(1, self._total_utterance_turns))
                        )
                        drop_frac = (
                            max(0.0, 1.0 - spread / max(self._initial_spread, 1e-6))
                            if self._initial_spread is not None
                            else 0.0
                        )
                        fcr_live = float(np.clip(drop_frac * (1.0 - cum_novelty), 0.0, 1.0))
                        ad_snap = snapshot_from_helmholtz(
                            round_id=current_beat,
                            helmholtz=h_res,
                            traj_2d=traj_2d,
                            appeared_mask=mask_2d,
                            lambda_2=float(abs_l2),
                            k_star=k_star_live,
                            fcr_causal=fcr_live,
                            novelty_rate=novelty_rate,
                            spread_d=spread,
                        )
                        ad_verdict = self.adaptive_detector.step(ad_snap, domain_hint=self._domain_hint)
                        self._adaptive_verdict = ad_verdict.to_dict()
                        self._adaptive_history.append(self._adaptive_verdict)
                        if ad_verdict.severity in ("advisory", "critical"):
                            if ad_verdict.regime != self._last_adaptive_code:
                                self._card_counter += 1
                                ad_card = {
                                    "card_id": f"{self.session_id}-card-{self._card_counter}",
                                    "code": ad_verdict.regime,
                                    "severity": "critical" if ad_verdict.severity == "critical" else "warning",
                                    "title": f"Adaptive Conformal Alert: {ad_verdict.regime.replace('_', ' ').title()}",
                                    "message": f"{ad_verdict.reason} (conformal p={ad_verdict.conformal_p:.3f})",
                                    "recommended_prompt": ad_verdict.action,
                                    "paper_id": "2610.28285",
                                    "round_id": int(current_beat),
                                    "conformal_p": ad_verdict.conformal_p,
                                }
                                intervention_cards.append(ad_card)
                                self._intervention_history.append(ad_card)
                            self._last_adaptive_code = ad_verdict.regime
                        else:
                            self._last_adaptive_code = ""

                        new_codes = {str(f["code"]) for f in h_res.caution_flags}
                        for flag in h_res.caution_flags:
                            if str(flag["code"]) not in self._last_helmholtz_codes:
                                self._card_counter += 1
                                card = {
                                    "card_id": f"{self.session_id}-card-{self._card_counter}",
                                    "code": str(flag["code"]),
                                    "severity": str(flag.get("severity") or "warning"),
                                    "title": str(flag.get("title") or flag["code"]),
                                    "message": str(flag.get("message") or ""),
                                    "recommended_prompt": str(flag.get("recommended_prompt") or ""),
                                    "paper_id": "2608.05956",
                                    "round_id": int(current_beat),
                                }
                                intervention_cards.append(card)
                                self._intervention_history.append(card)
                        self._last_helmholtz_codes = new_codes
                tier = 3

            warmup = _enrich_warmup_payload(compute_warmup_phase(n_beats, n_scenes))
            xs, ys = self.field.axes
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)

            delta: Dict[str, Any] = {
                "schema_version": STREAM_DELTA_SCHEMA_VERSION,
                "session_id": self.session_id,
                "seq": int(event.seq),
                "round_id": current_beat,
                "tier": tier,
                "elapsed_ms": elapsed_ms,
                "turn": {
                    "seq": int(event.seq),
                    "round_id": current_beat,
                    "speaker": event.speaker,
                    "text": event.text,
                    "track": str(track),
                },
                "warmup": warmup,
                "projection": {
                    "speaker": event.speaker,
                    "x": proj_x,
                    "y": proj_y,
                    "z": proj_z,
                    "tectonic_shift": tectonic_shift,
                    "grassmann_deg": grassmann_deg,
                },
                "field": {
                    "grid_x": [round(float(v), 4) for v in xs.tolist()],
                    "grid_y": [round(float(v), 4) for v in ys.tolist()],
                    "heights": [
                        [round(float(cell), 4) for cell in row]
                        for row in self.field.grid.tolist()
                    ],
                    "basins": basins_payload,
                    "rescale_triggered": rescale_triggered,
                    "helmholtz": self._helmholtz_payload,
                },
                "telemetry": {
                    "spread": round(float(spread), 5),
                    "rate": step_rate,
                    "active_speakers": active_speakers,
                    "total_turns": int(self._total_utterance_turns),
                    "novelty_rate": novelty_rate,
                    "n_beats": int(n_beats),
                    "spectral": self._spectral_summary,
                    "helmholtz": (
                        {
                            k: self._helmholtz_payload[k]
                            for k in (
                                "rho_occ_phi",
                                "well_shift",
                                "rotational_energy_fraction",
                                "curl_to_div_ratio",
                                "regime",
                                "caution_flags",
                            )
                            if k in self._helmholtz_payload
                        }
                        if self._helmholtz_payload
                        else None
                    ),
                    "adaptive": self._adaptive_verdict,
                },
                "intervention_cards": intervention_cards,
            }
            self._deltas.append(delta)
            return delta

    def _compute_speaker_spread(self) -> float:
        if len(self._latest_speaker_vectors) < 2:
            return 0.0
        mat = np.vstack(list(self._latest_speaker_vectors.values()))
        centered = mat - mat.mean(axis=0, keepdims=True)
        return float(np.sqrt(np.mean(np.sum(centered * centered, axis=1))))

    def _check_interventions(
        self,
        *,
        round_id: int,
        novelty_rate: float,
        spread: float,
    ) -> List[Dict[str, Any]]:
        cards: List[Dict[str, Any]] = []
        if self._no_novel_streak >= 2 or (
            self._total_utterance_turns >= 4 and novelty_rate < 0.4
        ):
            self._card_counter += 1
            cards.append(
                {
                    "card_id": f"{self.session_id}-card-{self._card_counter}",
                    "code": "DISSENT_EVIDENCE_COLLAPSE",
                    "severity": "warning" if self._no_novel_streak < 3 else "critical",
                    "title": "DISSENT Evidence Saturation Detected",
                    "message": (
                        f"Rolling novelty dropped to {novelty_rate:.0%} "
                        f"(consecutive redundant turns: {self._no_novel_streak}). "
                        "Agents may be converging via repetition rather than new evidence."
                    ),
                    "recommended_prompt": (
                        "Introduce an unexamined counter-hypothesis or external primary source before finalizing consensus."
                    ),
                    "paper_id": "2612.03780",
                    "round_id": int(round_id),
                }
            )
        if (
            self._total_utterance_turns >= 4
            and spread < 0.35
            and novelty_rate < 0.5
        ):
            self._card_counter += 1
            cards.append(
                {
                    "card_id": f"{self.session_id}-card-{self._card_counter}",
                    "code": "HOMOGENEOUS_LOCK_IN",
                    "severity": "warning",
                    "title": "Homogeneous Lock-In Risk",
                    "message": (
                        f"Speaker spread compressed to {spread:.3f} alongside {novelty_rate:.0%} rolling novelty."
                    ),
                    "recommended_prompt": (
                        "Assign a devil's-advocate role to challenge shared prior assumptions."
                    ),
                    "paper_id": "2608.02827",
                    "round_id": int(round_id),
                }
            )
        if cards:
            self._intervention_history.extend(cards)
        return cards

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            n_beats = self.ledger.n_beats()
            n_scenes = self.ledger.n_scenes()
            warmup = _enrich_warmup_payload(compute_warmup_phase(n_beats, n_scenes))
            latest = self._deltas[-1] if self._deltas else None
            return {
                "session_id": self.session_id,
                "title": self.title,
                "created_at_utc": self.created_at_utc,
                "dim": self.dim,
                "total_events": len(self.ledger),
                "total_turns": int(self._total_utterance_turns),
                "n_beats": int(n_beats),
                "speakers": list(self.ledger.speakers()),
                "warmup": warmup,
                "latest_delta": latest,
                "adaptive": {
                    "domain_hint": self._domain_hint,
                    "config": self.adaptive_detector.cfg.to_dict(),
                    "latest_verdict": self._adaptive_verdict,
                    "history": list(self._adaptive_history[-24:]),
                },
                "intervention_history": list(self._intervention_history),
            }


class StreamSessionManager:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._sessions: Dict[str, LiveStreamSession] = {}
        self._subscribers: Dict[str, List[queue.Queue[Optional[Dict[str, Any]]]]] = {}

    def create_session(
        self,
        title: str = "Live Deliberation",
        *,
        session_id: Optional[str] = None,
        dim: int = 64,
        novelty_threshold: float = 0.72,
        domain: str = "dialogue",
        adaptive_config: Optional[AdaptiveDetectorConfig] = None,
    ) -> LiveStreamSession:
        sid = str(session_id or uuid.uuid4().hex[:12])
        with self._lock:
            if sid in self._sessions:
                return self._sessions[sid]
            session = LiveStreamSession(
                session_id=sid,
                title=str(title or "Live Deliberation"),
                dim=dim,
                novelty_threshold=novelty_threshold,
                domain=str(domain or "dialogue"),
                adaptive_config=adaptive_config,
            )
            self._sessions[sid] = session
            self._subscribers[sid] = []
            return session

    def update_adaptive_config(
        self,
        session_id: str,
        config: AdaptiveDetectorConfig,
        *,
        domain_hint: Optional[str] = None,
    ) -> Dict[str, Any]:
        session = self.get_session(session_id)
        return session.update_adaptive_config(config, domain_hint=domain_hint)

    def get_session(self, session_id: str) -> LiveStreamSession:
        with self._lock:
            if session_id not in self._sessions:
                raise KeyError(f"Unknown stream session: {session_id}")
            return self._sessions[session_id]

    def list_sessions(self) -> List[Dict[str, Any]]:
        with self._lock:
            sessions = list(self._sessions.values())
        return [s.snapshot() for s in sessions]

    def subscribe(self, session_id: str) -> queue.Queue[Optional[Dict[str, Any]]]:
        with self._lock:
            if session_id not in self._sessions:
                raise KeyError(f"Unknown stream session: {session_id}")
            q: queue.Queue[Optional[Dict[str, Any]]] = queue.Queue(maxsize=256)
            self._subscribers[session_id].append(q)
            return q

    def unsubscribe(
        self, session_id: str, q: queue.Queue[Optional[Dict[str, Any]]]
    ) -> None:
        with self._lock:
            subs = self._subscribers.get(session_id)
            if subs and q in subs:
                subs.remove(q)

    def push_turn(
        self,
        session_id: str,
        speaker: str,
        text: str,
        track: str = "character",
        round_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        session = self.get_session(session_id)
        delta = session.push_turn(
            speaker=speaker,
            text=text,
            track=track,
            round_id=round_id,
        )
        with self._lock:
            subs = list(self._subscribers.get(session_id, ()))
        for q in subs:
            try:
                q.put_nowait(delta)
            except queue.Full:
                try:
                    q.get_nowait()
                except queue.Empty:
                    pass
                try:
                    q.put_nowait(delta)
                except queue.Full:
                    pass
        return delta

    def get_snapshot(self, session_id: str) -> Dict[str, Any]:
        return self.get_session(session_id).snapshot()


@dataclass
class _StoredAnalysis:
    analysis_id: str
    bundle: Dict[str, Any]
    bundle_path: Path
    z_path: Path
    created_at: float = 0.0
    result: Optional[AnalysisResult] = None
    request_meta: Dict[str, Any] = dc_field(default_factory=dict)


def _extract_request_meta(request: Optional[AnalysisRequest], bundle: Dict[str, Any]) -> Dict[str, Any]:
    meta = bundle.get("meta") if isinstance(bundle.get("meta"), dict) else {}
    if request is not None:
        return {
            "transcript_path": request.transcript_path,
            "has_turns": request.turns is not None,
            "encoder_mode": request.encoder_mode,
            "backbone": request.backbone,
            "precision": request.precision,
            "proposition": request.proposition,
            "threshold_mode": request.threshold_mode,
            "hierarchical": bool(request.hierarchical),
            "max_factions": int(request.max_factions),
            "solver": request.solver,
            "t_cert_limit": int(request.t_cert_limit),
            "calibration_dir": request.calibration_dir,
            "max_speakers": request.cast_filter.max_manifold_speakers if request.cast_filter else None,
            "narrator_mode": request.narrator_mode,
            "title": request.title or meta.get("title"),
            "domain": request.domain or meta.get("domain") or "dialogue",
        }
    return {
        "transcript_path": None,
        "has_turns": False,
        "encoder_mode": meta.get("encoder_mode") or "hybrid",
        "backbone": meta.get("backbone") or "minilm",
        "precision": meta.get("precision") or "int8",
        "proposition": meta.get("proposition"),
        "threshold_mode": meta.get("threshold_mode") or "adaptive",
        "hierarchical": bool(meta.get("hierarchical", False)),
        "max_factions": int(meta.get("max_factions") or 8),
        "solver": meta.get("solver") or "auto",
        "t_cert_limit": int(meta.get("t_cert_limit") or 50),
        "calibration_dir": meta.get("calibration_dir"),
        "max_speakers": meta.get("max_speakers"),
        "narrator_mode": meta.get("narrator_mode") or "context_only",
        "title": meta.get("title"),
        "domain": meta.get("domain") or "dialogue",
    }


def _record_summary(rec: _StoredAnalysis) -> Dict[str, Any]:
    bundle = rec.bundle
    meta = bundle.get("meta") if isinstance(bundle.get("meta"), dict) else {}
    summary = meta.get("summary") if isinstance(meta.get("summary"), dict) else {}
    rounds = bundle.get("rounds") if isinstance(bundle.get("rounds"), list) else []
    speakers = bundle.get("speakers") if isinstance(bundle.get("speakers"), list) else []
    lenses = bundle.get("lenses") if isinstance(bundle.get("lenses"), dict) else {}
    conformal = lenses.get("conformal") if isinstance(lenses.get("conformal"), dict) else {}
    integrity = lenses.get("integrity") if isinstance(lenses.get("integrity"), dict) else {}
    channels = lenses.get("channels") if isinstance(lenses.get("channels"), dict) else {}
    triad = lenses.get("triad") if isinstance(lenses.get("triad"), dict) else {}
    spectrum = lenses.get("spectrum") if isinstance(lenses.get("spectrum"), dict) else {}
    last_round = rounds[-1] if rounds and isinstance(rounds[-1], dict) else {}

    def _pick(*vals: Any) -> Any:
        for v in vals:
            if v is not None:
                return v
        return None

    return {
        "analysis_id": rec.analysis_id,
        "source_id": bundle.get("source_id"),
        "title": str(meta.get("title") or rec.request_meta.get("title") or rec.analysis_id[:16]),
        "domain": str(meta.get("domain") or rec.request_meta.get("domain") or "dialogue"),
        "created_at": rec.created_at,
        "cli_command": str(meta.get("cli_command") or ""),
        "config": dict(rec.request_meta),
        "rounds_count": len(rounds),
        "speakers_count": len(speakers),
        "metrics": {
            "lambda_2": _pick(summary.get("final_lambda2"), summary.get("final_lambda_2"), last_round.get("lambda_2")),
            "t_cert": _pick(
                summary.get("final_t_cert_koopman"),
                summary.get("final_t_cert"),
                last_round.get("t_cert"),
                triad.get("t_cert"),
                spectrum.get("t_cert"),
            ),
            "t_ck": _pick(
                summary.get("final_t_cert_conformal"),
                conformal.get("t_ck"),
                conformal.get("conformal_deadline_rounds"),
            ),
            "k_star": _pick(summary.get("final_k_star"), last_round.get("k_star")),
            "k_delta": channels.get("k_delta_terminal"),
            "spread_final": _pick(summary.get("final_spread"), last_round.get("spread_D")),
            "false_consensus_risk": _pick(
                summary.get("false_consensus_risk"),
                integrity.get("false_consensus_risk"),
            ),
            "ecp_round": integrity.get("ecp_round"),
            "regime": _pick(summary.get("final_regime"), last_round.get("regime")),
            "topological_state": _pick(
                summary.get("final_topological_state"),
                last_round.get("topological_state"),
            ),
            "wf_conf": _pick(
                summary.get("final_walk_forward_confidence"),
                summary.get("walk_forward_conf"),
                last_round.get("walk_forward_conf"),
            ),
            "encoder_mode": _pick(rec.request_meta.get("encoder_mode"), meta.get("encoder_mode")),
            "backbone": _pick(rec.request_meta.get("backbone"), meta.get("backbone")),
        },
        "summary": summary,
    }


class LiveAnalysisStore:
    def __init__(self, cache_dir: Optional[str | os.PathLike[str]] = None) -> None:
        self._lock = threading.RLock()
        self._owns_temp_dir = cache_dir is None
        if cache_dir is not None:
            self.cache_dir = Path(cache_dir).resolve()
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            self._temp_dir_obj: Optional[tempfile.TemporaryDirectory[str]] = None
        else:
            self._temp_dir_obj = tempfile.TemporaryDirectory(prefix="klens_api_store_")
            self.cache_dir = Path(self._temp_dir_obj.name)
        self._records: Dict[str, _StoredAnalysis] = {}

    def close(self) -> None:
        with self._lock:
            if self._temp_dir_obj is not None:
                self._temp_dir_obj.cleanup()
                self._temp_dir_obj = None

    def _safe_stem(self, analysis_id: str) -> str:
        return re.sub(r"[^A-Za-z0-9._-]+", "_", analysis_id)

    def analyze(self, request: AnalysisRequest) -> Dict[str, Any]:
        result: AnalysisResult = run_analysis(request, build_bundle=True)
        return self.store_result(result)

    def store_result(self, result: AnalysisResult) -> Dict[str, Any]:
        aid = result.analysis_id
        stem = self._safe_stem(aid)
        bundle_path = self.cache_dir / f"{stem}.klens.json"
        z_path = self.cache_dir / f"{stem}.Z.npz"
        save_klens_bundle(result.bundle, str(bundle_path))
        save_z_sidecar(result.state, str(z_path))
        req_meta = _extract_request_meta(result.request, result.bundle)
        with self._lock:
            self._records[aid] = _StoredAnalysis(
                analysis_id=aid,
                bundle=result.bundle,
                bundle_path=bundle_path,
                z_path=z_path,
                created_at=time.time(),
                result=result,
                request_meta=req_meta,
            )
        return result.bundle

    def get_record(self, analysis_id: str) -> _StoredAnalysis:
        with self._lock:
            rec = self._records.get(analysis_id)
            if rec is not None:
                return rec
        bundle = self.get_bundle(analysis_id)
        with self._lock:
            rec = self._records.get(analysis_id)
            if rec is not None:
                return rec
        raise KeyError(f"Unknown analysis_id: {analysis_id}")

    def list_records(self) -> List[Dict[str, Any]]:
        with self._lock:
            items = sorted(self._records.values(), key=lambda r: r.created_at, reverse=True)
            return [_record_summary(rec) for rec in items]

    def get_bundle(self, analysis_id: str) -> Dict[str, Any]:
        with self._lock:
            rec = self._records.get(analysis_id)
            if rec is not None:
                return rec.bundle
        stem = self._safe_stem(analysis_id)
        bundle_path = self.cache_dir / f"{stem}.klens.json"
        z_path = self.cache_dir / f"{stem}.Z.npz"
        if not bundle_path.is_file():
            raise KeyError(f"Unknown analysis_id: {analysis_id}")
        bundle = load_klens_bundle(str(bundle_path))
        req_meta = _extract_request_meta(None, bundle)
        with self._lock:
            self._records[analysis_id] = _StoredAnalysis(
                analysis_id=analysis_id,
                bundle=bundle,
                bundle_path=bundle_path,
                z_path=z_path,
                created_at=bundle_path.stat().st_mtime,
                request_meta=req_meta,
            )
        return bundle

    def get_z_sidecar_path(self, analysis_id: str) -> Path:
        with self._lock:
            rec = self._records.get(analysis_id)
            if rec is not None and rec.z_path.is_file():
                return rec.z_path
        stem = self._safe_stem(analysis_id)
        z_path = self.cache_dir / f"{stem}.Z.npz"
        if not z_path.is_file():
            raise KeyError(f"Z.npz sidecar not found for analysis_id: {analysis_id}")
        return z_path

    def run_live_shortcut(
        self,
        analysis_id: str,
        shortcut_round_idx: Optional[int] = None,
        blend_alpha: float = 0.35,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        z_path = self.get_z_sidecar_path(analysis_id)
        sidecar = load_z_sidecar(str(z_path))
        Z = np.asarray(sidecar["Z_cf"], dtype=float)
        active_mask = (
            np.asarray(sidecar["present_mask"], dtype=bool)
            if "present_mask" in sidecar
            else None
        )
        rounds = (
            sidecar["rounds"].tolist()
            if "rounds" in sidecar
            else list(range(1, Z.shape[0] + 1))
        )

        sim = simulate_centroid_blending_counterfactual(
            Z=Z,
            shortcut_round_idx=shortcut_round_idx,
            blend_alpha=float(blend_alpha),
            active_mask=active_mask,
        )
        base_norms = [round(float(x), 6) for x in sim["base_norms"]]
        short_norms = [round(float(x), 6) for x in sim["short_norms"]]
        obs_term = base_norms[-1] if base_norms else 0.0
        short_term = short_norms[-1] if short_norms else 0.0
        reduction_pct = (
            round((1.0 - short_term / obs_term) * 100.0, 2)
            if obs_term > 1e-12
            else 0.0
        )
        s_idx = int(sim["shortcut_idx"])
        shortcut_round = int(rounds[s_idx]) if 0 <= s_idx < len(rounds) else None
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        return {
            "analysis_id": analysis_id,
            "shortcut_idx": s_idx,
            "shortcut_round": shortcut_round,
            "blend_alpha": float(sim["blend_alpha"]),
            "base_lambda_2": float(sim["base_lambda_2"]),
            "base_t_cert": int(sim["base_t_cert"]),
            "short_lambda_2": float(sim["short_lambda_2"]),
            "short_t_cert": int(sim["short_t_cert"]),
            "base_norms": base_norms,
            "short_norms": short_norms,
            "rounds": [int(r) for r in rounds],
            "terminal_reduction_pct": reduction_pct,
            "z_sidecar_readonly": True,
            "elapsed_ms": elapsed_ms,
        }
