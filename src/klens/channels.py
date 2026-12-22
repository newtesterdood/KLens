from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

from klens.models import TranscriptTurn
from klens.semantic import (
    clean_title_casing,
    extract_candidate_phrases,
    extract_candidate_sentences,
    find_representative_statement,
    score_phrases_against_vector,
)
from klens.spectral import (
    compute_effective_channels_k_star,
    compute_nnls_subspace_orthogonality,
)
from klens.state import InteractionState
from klens.vis_dynamics import _extract_ctfidf_terms, _speaker_stopword_set

DEFAULT_SPREAD_VAR_FLOOR = 0.005


@dataclass(frozen=True)
class PerspectiveChannel:
    channel_id: int
    label: str
    keywords: Tuple[str, ...]
    anchor_quote: str
    anchor_speaker: str
    procedural_score: float
    is_procedural_heavy: bool
    variance_share: float
    carrier_loadings: Dict[str, float]
    carrier_speakers: Tuple[str, ...]
    birth_round: int
    terminal_nnls_weight: float
    orthogonality_sin_theta: float
    lifecycle_status: str

    def to_dict(self) -> Dict[str, object]:
        return {
            "channel_id": int(self.channel_id),
            "label": self.label,
            "keywords": list(self.keywords),
            "anchor_quote": self.anchor_quote,
            "anchor_speaker": self.anchor_speaker,
            "procedural_score": round(float(self.procedural_score), 4),
            "is_procedural_heavy": bool(self.is_procedural_heavy),
            "variance_share": round(float(self.variance_share), 4),
            "carrier_loadings": {k: round(float(v), 4) for k, v in self.carrier_loadings.items()},
            "carrier_speakers": list(self.carrier_speakers),
            "birth_round": int(self.birth_round),
            "terminal_nnls_weight": round(float(self.terminal_nnls_weight), 4),
            "orthogonality_sin_theta": round(float(self.orthogonality_sin_theta), 4),
            "lifecycle_status": self.lifecycle_status,
        }


@dataclass(frozen=True)
class ChannelRoundSnapshot:
    round_id: int
    n_present: int
    n_spoken: int
    k_star_raw_present: float
    k_star_raw_spoken: float
    utilization_present: float
    utilization_spoken: float
    k_star_delta_present: Optional[float]
    k_star_delta_present_applicable: bool
    k_star_delta_spoken: Optional[float]
    k_star_delta_spoken_applicable: bool
    rms_delta_present: float
    rms_delta_spoken: float
    var_frac_present: float
    var_frac_spoken: float
    top3_variance_shares: Tuple[float, float, float]
    nnls_weights: Dict[int, float]

    def to_dict(self) -> Dict[str, object]:
        return {
            "round_id": int(self.round_id),
            "n_present": int(self.n_present),
            "n_spoken": int(self.n_spoken),
            "k_star_raw_present": round(float(self.k_star_raw_present), 4),
            "k_star_raw_spoken": round(float(self.k_star_raw_spoken), 4),
            "utilization_present": round(float(self.utilization_present), 4),
            "utilization_spoken": round(float(self.utilization_spoken), 4),
            "k_star_delta_present": (
                round(float(self.k_star_delta_present), 4)
                if self.k_star_delta_present is not None
                else None
            ),
            "k_star_delta_present_applicable": bool(self.k_star_delta_present_applicable),
            "k_star_delta_spoken": (
                round(float(self.k_star_delta_spoken), 4)
                if self.k_star_delta_spoken is not None
                else None
            ),
            "k_star_delta_spoken_applicable": bool(self.k_star_delta_spoken_applicable),
            "rms_delta_present": round(float(self.rms_delta_present), 4),
            "rms_delta_spoken": round(float(self.rms_delta_spoken), 4),
            "var_frac_present": round(float(self.var_frac_present), 4),
            "var_frac_spoken": round(float(self.var_frac_spoken), 4),
            "top3_variance_shares": [round(float(v), 4) for v in self.top3_variance_shares],
            "nnls_weights": {str(k): round(float(v), 4) for k, v in self.nnls_weights.items()},
        }


@dataclass(frozen=True)
class SpeakerChannelLeverage:
    speaker: str
    delta_k_star_raw: float
    delta_k_star_delta: Optional[float]
    procedural_score: float
    active_rounds: int
    primary_channel_id: Optional[int]
    role: str

    def to_dict(self) -> Dict[str, object]:
        return {
            "speaker": self.speaker,
            "delta_k_star_raw": round(float(self.delta_k_star_raw), 4),
            "delta_k_star_delta": (
                round(float(self.delta_k_star_delta), 4)
                if self.delta_k_star_delta is not None
                else None
            ),
            "procedural_score": round(float(self.procedural_score), 4),
            "active_rounds": int(self.active_rounds),
            "primary_channel_id": self.primary_channel_id,
            "role": self.role,
        }


@dataclass(frozen=True)
class ChannelAnalysis:
    encoder_id: str
    dim: int
    spread_var_floor: float
    excluded_speakers: Tuple[str, ...]
    rounds: Tuple[ChannelRoundSnapshot, ...]
    perspectives: Tuple[PerspectiveChannel, ...]
    speaker_leverage: Tuple[SpeakerChannelLeverage, ...]
    regime: str
    summary: Dict[str, object]

    def to_dict(self) -> Dict[str, object]:
        return {
            "encoder_id": self.encoder_id,
            "dim": int(self.dim),
            "spread_var_floor": round(float(self.spread_var_floor), 6),
            "excluded_speakers": list(self.excluded_speakers),
            "regime": self.regime,
            "summary": dict(self.summary),
            "rounds": [r.to_dict() for r in self.rounds],
            "perspectives": [p.to_dict() for p in self.perspectives],
            "speaker_leverage": [s.to_dict() for s in self.speaker_leverage],
        }


@dataclass(frozen=True)
class ChannelComparison:
    label_a: str
    label_b: str
    encoder_a: str
    encoder_b: str
    encoder_matched: bool
    cast_size_a: int
    cast_size_b: int
    cast_matched: bool
    rounds_a: int
    rounds_b: int
    k_delta_terminal_a: Optional[float]
    k_delta_terminal_b: Optional[float]
    delta_k_delta_terminal: Optional[float]
    k_delta_initial_a: Optional[float]
    k_delta_initial_b: Optional[float]
    delta_k_delta_initial: Optional[float]
    k_raw_terminal_a: float
    k_raw_terminal_b: float
    delta_k_raw_terminal: float
    rms_delta_terminal_a: float
    rms_delta_terminal_b: float
    delta_rms_delta_terminal: float
    top1_concentration_a: float
    top1_concentration_b: float
    delta_top1_concentration: float
    n_perspectives_a: int
    n_perspectives_b: int
    delta_n_perspectives: int
    n_unreconciled_a: int
    n_unreconciled_b: int
    delta_n_unreconciled: int
    regime_a: str
    regime_b: str
    warnings: Tuple[str, ...]
    verdict: str

    def to_dict(self) -> Dict[str, object]:
        return {
            "label_a": self.label_a,
            "label_b": self.label_b,
            "encoder_a": self.encoder_a,
            "encoder_b": self.encoder_b,
            "encoder_matched": bool(self.encoder_matched),
            "cast_size_a": int(self.cast_size_a),
            "cast_size_b": int(self.cast_size_b),
            "cast_matched": bool(self.cast_matched),
            "rounds_a": int(self.rounds_a),
            "rounds_b": int(self.rounds_b),
            "k_delta_terminal_a": self.k_delta_terminal_a,
            "k_delta_terminal_b": self.k_delta_terminal_b,
            "delta_k_delta_terminal": self.delta_k_delta_terminal,
            "k_delta_initial_a": self.k_delta_initial_a,
            "k_delta_initial_b": self.k_delta_initial_b,
            "delta_k_delta_initial": self.delta_k_delta_initial,
            "k_raw_terminal_a": round(float(self.k_raw_terminal_a), 4),
            "k_raw_terminal_b": round(float(self.k_raw_terminal_b), 4),
            "delta_k_raw_terminal": round(float(self.delta_k_raw_terminal), 4),
            "rms_delta_terminal_a": round(float(self.rms_delta_terminal_a), 4),
            "rms_delta_terminal_b": round(float(self.rms_delta_terminal_b), 4),
            "delta_rms_delta_terminal": round(float(self.delta_rms_delta_terminal), 4),
            "top1_concentration_a": round(float(self.top1_concentration_a), 4),
            "top1_concentration_b": round(float(self.top1_concentration_b), 4),
            "delta_top1_concentration": round(float(self.delta_top1_concentration), 4),
            "n_perspectives_a": int(self.n_perspectives_a),
            "n_perspectives_b": int(self.n_perspectives_b),
            "delta_n_perspectives": int(self.delta_n_perspectives),
            "n_unreconciled_a": int(self.n_unreconciled_a),
            "n_unreconciled_b": int(self.n_unreconciled_b),
            "delta_n_unreconciled": int(self.delta_n_unreconciled),
            "regime_a": self.regime_a,
            "regime_b": self.regime_b,
            "warnings": list(self.warnings),
            "verdict": self.verdict,
        }


def _unit_normalize_active(states_2d: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    X = np.asarray(states_2d, dtype=float)
    if X.ndim != 2 or X.shape[0] == 0 or X.shape[1] == 0:
        return np.zeros((0, 0), dtype=float), np.zeros((0,), dtype=bool)
    norms = np.linalg.norm(X, axis=1)
    active = norms > 1e-12
    if not np.any(active):
        return np.zeros((0, X.shape[1]), dtype=float), active
    X_act = X[active] / norms[active, np.newaxis]
    return X_act, active


def compute_disagreement_dimensionality(
    states_2d: np.ndarray,
    *,
    spread_var_floor: float = DEFAULT_SPREAD_VAR_FLOOR,
) -> Tuple[Optional[float], bool, float, float, Tuple[float, float, float]]:
    X_act, _ = _unit_normalize_active(states_2d)
    n, d = X_act.shape
    if n < 2 or d == 0:
        return None, False, 0.0, 0.0, (0.0, 0.0, 0.0)

    mean_vec = X_act.mean(axis=0, keepdims=True)
    delta = X_act - mean_vec
    sigma = delta @ delta.T
    eigvals = np.linalg.eigvalsh(sigma)
    lam = np.maximum(0.0, eigvals)[::-1]

    s1 = float(np.sum(lam))
    s2 = float(np.sum(lam ** 2))
    var_frac = s1 / float(n)
    rms_delta = float(np.sqrt(max(0.0, var_frac)))

    if s1 <= 1e-12:
        top3 = (0.0, 0.0, 0.0)
    else:
        shares = lam / s1
        top3 = (
            round(float(shares[0]) if len(shares) > 0 else 0.0, 4),
            round(float(shares[1]) if len(shares) > 1 else 0.0, 4),
            round(float(shares[2]) if len(shares) > 2 else 0.0, 4),
        )

    if var_frac < float(spread_var_floor) or s2 <= 1e-12:
        return None, False, round(rms_delta, 4), round(var_frac, 4), top3

    max_rank = float(min(n - 1, d))
    k_delta = float(np.clip((s1 ** 2) / s2, 1.0, max(1.0, max_rank)))
    return round(k_delta, 4), True, round(rms_delta, 4), round(var_frac, 4), top3


def compute_true_nnls_weights(
    target: np.ndarray,
    basis_centroids: Sequence[np.ndarray],
) -> List[float]:
    m = len(basis_centroids)
    if m == 0:
        return []
    y = np.asarray(target, dtype=float)
    y_norm = float(np.linalg.norm(y))
    if y_norm <= 1e-12:
        return [round(1.0 / m, 4)] * m
    y_unit = y / y_norm

    cols: List[np.ndarray] = []
    valid_mask: List[bool] = []
    for vec in basis_centroids:
        v = np.asarray(vec, dtype=float)
        vn = float(np.linalg.norm(v))
        if vn > 1e-12:
            cols.append(v / vn)
            valid_mask.append(True)
        else:
            cols.append(np.zeros_like(y_unit))
            valid_mask.append(False)

    if not any(valid_mask):
        return [round(1.0 / m, 4)] * m

    A = np.column_stack(cols)
    coeffs: Optional[np.ndarray] = None
    try:
        from scipy.optimize import nnls

        sol, _ = nnls(A, y_unit)
        coeffs = np.maximum(0.0, np.asarray(sol, dtype=float))
    except Exception:
        coeffs = np.maximum(0.0, A.T @ y_unit)

    coeffs = np.where(np.asarray(valid_mask, dtype=bool), coeffs, 0.0)
    total = float(np.sum(coeffs))
    if total <= 1e-12:
        pos_cos = np.maximum(0.0, A.T @ y_unit)
        pos_cos = np.where(np.asarray(valid_mask, dtype=bool), pos_cos, 0.0)
        total = float(np.sum(pos_cos))
        if total <= 1e-12:
            n_valid = sum(1 for v in valid_mask if v)
            return [round((1.0 / n_valid) if ok else 0.0, 4) for ok in valid_mask]
        coeffs = pos_cos

    normed = coeffs / total
    out = [round(float(v), 4) for v in normed]
    last_idx = max(i for i, ok in enumerate(valid_mask) if ok)
    rem = round(1.0 - sum(out[i] for i in range(m) if i != last_idx), 4)
    out[last_idx] = max(0.0, rem)
    return out


def _choose_perspective_count(
    eigvals_desc: np.ndarray,
    k_star_raw: float,
    n_active: int,
    max_perspectives: int = 6,
) -> int:
    if n_active <= 1 or len(eigvals_desc) == 0:
        return 1
    max_m = min(int(max_perspectives), n_active - 1, int(np.sum(eigvals_desc > 1e-10)))
    if max_m <= 1:
        return 1
    total = float(np.sum(eigvals_desc))
    if total <= 1e-12:
        return 1
    shares = eigvals_desc[:max_m] / total
    cum = np.cumsum(shares)
    elbow_m = int(np.searchsorted(cum, 0.65) + 1)
    if elbow_m < 2 and max_m >= 2 and float(shares[1]) >= 0.12:
        elbow_m = 2
    return int(np.clip(elbow_m, 1, max_m))


def _classify_channel_regime(
    snapshots: Sequence[ChannelRoundSnapshot],
) -> str:
    if not snapshots:
        return "Consensus Lock"
    first = snapshots[0]
    last = snapshots[-1]
    if not last.k_star_delta_present_applicable or last.k_star_delta_present is None:
        return "Consensus Lock"

    kd_t = float(last.k_star_delta_present)
    top1, top2, _ = last.top3_variance_shares

    if len(snapshots) >= 2 and first.k_star_delta_present_applicable and first.k_star_delta_present:
        kd_0 = float(first.k_star_delta_present)
        kr_0 = float(first.k_star_raw_present)
        kr_t = float(last.k_star_raw_present)
        kd_ratio = kd_t / max(kd_0, 1e-9)
        if kd_ratio <= 0.55 and (top1 + top2) >= 0.70:
            return "Low-Rank Collapse"
        if kr_0 > 1e-9 and (kr_t / kr_0) <= 0.85 and kd_ratio >= 0.75:
            return "Organic Convergence"

    if kd_t < 2.2 and top1 >= 0.50:
        return "Bipolar Split"
    return "Polyphonic Exploration"


def _pick_ctfidf_anchor_quote(
    *,
    sentences: Sequence[Tuple[str, str, int]],
    records: Optional[Sequence[TranscriptTurn]],
    carrier_set: set[str],
    terms: Sequence[str],
) -> Tuple[str, str]:
    term_set = {t.lower() for t in terms if t}
    best_quote = ""
    best_spk = ""
    best_score = -1.0

    for sent, spk, r_id in sentences:
        if spk not in carrier_set:
            continue
        words = sent.split()
        if len(words) < 5:
            continue
        low = sent.lower()
        hits = sum(1 for tok in term_set if tok in low)
        length_bonus = min(1.0, len(words) / 25.0)
        score = hits * 3.0 + length_bonus + 0.05 * r_id
        if score > best_score:
            best_score = score
            best_quote = sent.strip()[:220]
            best_spk = spk

    if best_quote:
        return best_quote, best_spk

    if records:
        for rec in reversed(records):
            if rec.speaker in carrier_set and len(rec.text.split()) >= 4:
                return rec.text.strip()[:220], rec.speaker
        for rec in reversed(records):
            if rec.speaker in carrier_set and rec.text.strip():
                return rec.text.strip()[:220], rec.speaker
    return "", ""


def _label_perspective(
    *,
    channel_id: int,
    centroid: np.ndarray,
    delta_axis: np.ndarray,
    carrier_speakers: Sequence[str],
    feature_names: Sequence[str],
    records: Optional[Sequence[TranscriptTurn]],
    sentences: Sequence[Tuple[str, str, int]],
    vectorizer: object,
    max_round: int,
    ctfidf_terms: Sequence[str] = (),
) -> Tuple[str, Tuple[str, ...], str, str]:
    carrier_set = set(carrier_speakers)
    keywords: List[str] = []
    label = ""
    anchor_quote = ""
    anchor_speaker = carrier_speakers[0] if carrier_speakers else ""

    if vectorizer is not None and records:
        c_phrases = extract_candidate_phrases(records, allowed_speakers=carrier_set)
        scored = score_phrases_against_vector(c_phrases, centroid, vectorizer, top_k=3)
        if not scored:
            scored = score_phrases_against_vector(c_phrases, np.clip(delta_axis, 0.0, None), vectorizer, top_k=3)
        if scored:
            label = scored[0]
            keywords = [s.lower() for s in scored[:3]]
        if sentences:
            quote, spk = find_representative_statement(
                sentences=list(sentences),
                target_vector=centroid,
                vectorizer=vectorizer,
                max_round=max_round,
                allowed_speakers=carrier_set,
            )
            anchor_quote = quote
            if spk:
                anchor_speaker = spk

    if not keywords and ctfidf_terms:
        clean_terms = [str(t).strip() for t in ctfidf_terms if str(t).strip() and not str(t).startswith("Perspective ")]
        if clean_terms:
            keywords = [t.lower() for t in clean_terms[:4]]
            if not label:
                distinct: List[str] = []
                stems: set[str] = set()
                for term in clean_terms:
                    stem = term.lower()[:5]
                    if stem in stems:
                        continue
                    stems.add(stem)
                    distinct.append(term)
                    if len(distinct) >= 2:
                        break
                label = " · ".join(distinct or clean_terms[:2])

    if not keywords and len(feature_names) == centroid.shape[0]:
        feat_is_lexical = not all(
            str(fn).startswith(("dim_", "feat_", "emb_", "dense_")) for fn in feature_names[: min(8, len(feature_names))]
        )
        if feat_is_lexical:
            top_idx = np.argsort(delta_axis)[::-1][:4]
            keywords = [str(feature_names[i]) for i in top_idx if delta_axis[i] > 0][:3]
            if not keywords:
                top_idx = np.argsort(centroid)[::-1][:4]
                keywords = [str(feature_names[i]) for i in top_idx if centroid[i] > 0][:3]

    if not label:
        if keywords:
            label = clean_title_casing(" ".join(keywords[:2]))
        elif carrier_speakers:
            preview = ", ".join(carrier_speakers[:2])
            label = f"Perspective {channel_id} ({preview})"
        else:
            label = f"Perspective {channel_id}"

    if not anchor_quote:
        q, q_spk = _pick_ctfidf_anchor_quote(
            sentences=sentences,
            records=records,
            carrier_set=carrier_set,
            terms=keywords,
        )
        if q:
            anchor_quote = q
            if q_spk:
                anchor_speaker = q_spk

    return label, tuple(keywords[:4]), anchor_quote, anchor_speaker


def analyze_k_channels(
    state: InteractionState,
    *,
    records: Optional[Sequence[TranscriptTurn]] = None,
    vectorizer: object = None,
    procedural_scores: Optional[Dict[str, float]] = None,
    procedural_facilitators: Optional[Sequence[str]] = None,
    exclude_speakers: Optional[Sequence[str]] = None,
    resolution_vector: Optional[np.ndarray] = None,
    spread_var_floor: float = DEFAULT_SPREAD_VAR_FLOOR,
    max_perspectives: int = 6,
) -> ChannelAnalysis:
    T, N, d = state.shape
    excluded_set = {str(s) for s in (exclude_speakers or ()) if str(s) in state.speakers}
    keep_indices = [i for i, spk in enumerate(state.speakers) if spk not in excluded_set]
    if len(keep_indices) < 2:
        keep_indices = list(range(N))
        excluded_set = set()

    speakers = [state.speakers[i] for i in keep_indices]
    Z_cf = np.asarray(state.Z_cf[:, keep_indices, :], dtype=float)
    Z_raw = np.asarray(state.Z_raw[:, keep_indices, :], dtype=float)
    spoken_mask = np.asarray(state.spoken_mask[:, keep_indices], dtype=bool)
    present_mask = np.asarray(state.present_mask[:, keep_indices], dtype=bool)
    rounds = tuple(int(r) for r in state.rounds)
    N_eff = len(speakers)

    proc_map = {str(k): float(v) for k, v in (procedural_scores or {}).items()}
    proc_fac_set = {str(s) for s in (procedural_facilitators or ())}

    enc_meta = state.encoder_metadata or {}
    enc_cls = str(enc_meta.get("encoder_class") or "")
    if enc_cls == "HybridSemanticStanceEncoder":
        enc_mode = "hybrid"
    elif enc_cls == "OnnxDenseTextEncoder":
        enc_mode = "dense"
    elif enc_cls == "TfidfTextEncoder":
        enc_mode = "tfidf"
    else:
        enc_mode = str(enc_meta.get("mode") or enc_meta.get("encoder") or enc_cls or "unknown")
    enc_backbone = str(enc_meta.get("backbone") or "")
    encoder_id = f"{enc_mode}:{enc_backbone}" if enc_backbone and enc_backbone != enc_mode else enc_mode

    Z_T_present = np.where(present_mask[-1, :, np.newaxis], Z_cf[-1], 0.0) if T > 0 else np.zeros((0, d))
    X_T_act, act_T_mask = _unit_normalize_active(Z_T_present)
    act_T_indices = [i for i, ok in enumerate(act_T_mask) if ok]
    n_T_act = len(act_T_indices)

    k_raw_T = compute_effective_channels_k_star(Z_T_present) if n_T_act >= 2 else 1.0
    sentences = extract_candidate_sentences(records) if records else []
    max_round = max(rounds) if rounds else 1

    perspectives: List[PerspectiveChannel] = []
    perspective_centroids: List[np.ndarray] = []

    if n_T_act >= 2:
        mean_T = X_T_act.mean(axis=0, keepdims=True)
        delta_T = X_T_act - mean_T
        U, S_vals, Vt = np.linalg.svd(delta_T, full_matrices=False)
        eigvals = S_vals ** 2
        total_var = float(np.sum(eigvals))
        m_count = _choose_perspective_count(eigvals, k_raw_T, n_T_act, max_perspectives=max_perspectives)

        raw_centroids: List[np.ndarray] = []
        raw_meta: List[Dict[str, object]] = []
        raw_axes: List[np.ndarray] = []

        for c in range(m_count):
            u_col = U[:, c].copy()
            v_row = Vt[c].copy()
            pos_energy = float(np.sum(u_col[u_col > 0] ** 2))
            neg_energy = float(np.sum(u_col[u_col < 0] ** 2))
            if neg_energy > pos_energy:
                u_col = -u_col
                v_row = -v_row

            pos_idx = np.where(u_col > 0)[0]
            if len(pos_idx) == 0:
                top_local = int(np.argmax(np.abs(u_col)))
                pos_idx = np.array([top_local], dtype=int)
                weights_local = np.array([1.0], dtype=float)
            else:
                weights_local = u_col[pos_idx]

            centroid = np.average(X_T_act[pos_idx], axis=0, weights=weights_local)
            c_norm = float(np.linalg.norm(centroid))
            if c_norm > 1e-12:
                centroid = centroid / c_norm

            order = np.argsort(u_col)[::-1]
            carrier_loadings: Dict[str, float] = {}
            carrier_speakers: List[str] = []
            for loc_i in order:
                score_i = float(u_col[loc_i])
                spk_name = speakers[act_T_indices[int(loc_i)]]
                if score_i > 0.05 or len(carrier_speakers) < 1:
                    carrier_loadings[spk_name] = round(score_i, 4)
                    carrier_speakers.append(spk_name)
                if len(carrier_speakers) >= 5:
                    break

            var_share = float(eigvals[c] / total_var) if total_var > 1e-12 else 0.0
            proc_weights = [max(1e-6, carrier_loadings[s]) for s in carrier_speakers]
            proc_vals = [proc_map.get(s, 0.0) for s in carrier_speakers]
            w_proc = float(np.average(proc_vals, weights=proc_weights)) if proc_vals else 0.0
            is_proc_heavy = bool(w_proc >= 0.40 or (carrier_speakers and carrier_speakers[0] in proc_fac_set))

            birth_round = rounds[0] if rounds else 1
            for t in range(T):
                X_t_sp, _ = _unit_normalize_active(np.where(spoken_mask[t, :, np.newaxis], Z_raw[t], 0.0))
                if X_t_sp.shape[0] > 0:
                    sims = X_t_sp @ centroid
                    if float(np.max(sims)) >= 0.30:
                        birth_round = rounds[t]
                        break

            raw_centroids.append(centroid)
            raw_axes.append(v_row)
            raw_meta.append(
                {
                    "channel_id": c + 1,
                    "procedural_score": w_proc,
                    "is_procedural_heavy": is_proc_heavy,
                    "variance_share": var_share,
                    "carrier_loadings": carrier_loadings,
                    "carrier_speakers": tuple(carrier_speakers),
                    "birth_round": birth_round,
                }
            )

        ctfidf_by_channel: List[List[str]] = [[] for _ in range(m_count)]
        if records and m_count > 0:
            group_texts: List[List[str]] = []
            for meta in raw_meta:
                top_carriers = set(tuple(meta["carrier_speakers"])[:3])
                texts = [rec.text for rec in records if rec.speaker in top_carriers and rec.text.strip()]
                if not texts:
                    all_carriers = set(tuple(meta["carrier_speakers"]))
                    texts = [rec.text for rec in records if rec.speaker in all_carriers and rec.text.strip()]
                group_texts.append(texts)
            ctfidf_by_channel = _extract_ctfidf_terms(
                group_texts,
                top_k=4,
                fallback_prefix="Perspective",
                extra_stopwords=_speaker_stopword_set(speakers),
            )

        for idx, meta in enumerate(raw_meta):
            label, keywords, anchor_quote, anchor_speaker = _label_perspective(
                channel_id=int(meta["channel_id"]),
                centroid=raw_centroids[idx],
                delta_axis=raw_axes[idx],
                carrier_speakers=tuple(meta["carrier_speakers"]),
                feature_names=state.feature_names,
                records=records,
                sentences=sentences,
                vectorizer=vectorizer,
                max_round=max_round,
                ctfidf_terms=ctfidf_by_channel[idx] if idx < len(ctfidf_by_channel) else (),
            )
            meta["label"] = label
            meta["keywords"] = keywords
            meta["anchor_quote"] = anchor_quote
            meta["anchor_speaker"] = anchor_speaker

        perspective_centroids = raw_centroids
        target_terminal = (
            np.asarray(resolution_vector, dtype=float)
            if resolution_vector is not None
            else X_T_act.mean(axis=0)
        )
        terminal_weights = compute_true_nnls_weights(target_terminal, perspective_centroids)
        sin_thetas = compute_nnls_subspace_orthogonality(perspective_centroids)

        max_w = max(terminal_weights) if terminal_weights else 0.0
        for idx, meta in enumerate(raw_meta):
            w_t = float(terminal_weights[idx]) if idx < len(terminal_weights) else 0.0
            sin_t = float(sin_thetas[idx]) if idx < len(sin_thetas) else 0.0
            is_proc = bool(meta["is_procedural_heavy"])
            if is_proc:
                status = "Procedural"
            elif sin_t >= 0.75 and w_t < (0.60 / max(1, m_count)):
                status = "Unreconciled"
            elif abs(w_t - max_w) < 1e-6 and w_t >= (1.0 / max(1, m_count)):
                status = "Primary Attractor"
            else:
                status = "Absorbed"

            perspectives.append(
                PerspectiveChannel(
                    channel_id=int(meta["channel_id"]),
                    label=str(meta["label"]),
                    keywords=tuple(meta["keywords"]),
                    anchor_quote=str(meta["anchor_quote"]),
                    anchor_speaker=str(meta["anchor_speaker"]),
                    procedural_score=float(meta["procedural_score"]),
                    is_procedural_heavy=is_proc,
                    variance_share=float(meta["variance_share"]),
                    carrier_loadings=dict(meta["carrier_loadings"]),
                    carrier_speakers=tuple(meta["carrier_speakers"]),
                    birth_round=int(meta["birth_round"]),
                    terminal_nnls_weight=w_t,
                    orthogonality_sin_theta=sin_t,
                    lifecycle_status=status,
                )
            )

    snapshots: List[ChannelRoundSnapshot] = []
    for t in range(T):
        pres_slice = np.where(present_mask[t, :, np.newaxis], Z_cf[t], 0.0)
        sp_slice = np.where(spoken_mask[t, :, np.newaxis], Z_raw[t], 0.0)

        X_pres, _ = _unit_normalize_active(pres_slice)
        X_sp, _ = _unit_normalize_active(sp_slice)
        n_pres = int(X_pres.shape[0])
        n_sp = int(X_sp.shape[0])

        k_raw_pres = compute_effective_channels_k_star(pres_slice) if n_pres >= 2 else 1.0
        k_raw_sp = compute_effective_channels_k_star(sp_slice) if n_sp >= 2 else 1.0

        kd_pres, kd_pres_app, rms_pres, vf_pres, top3_pres = compute_disagreement_dimensionality(
            pres_slice, spread_var_floor=spread_var_floor
        )
        kd_sp, kd_sp_app, rms_sp, vf_sp, _ = compute_disagreement_dimensionality(
            sp_slice, spread_var_floor=spread_var_floor
        )

        if perspective_centroids and n_pres > 0:
            round_target = (
                np.asarray(resolution_vector, dtype=float)
                if (t == T - 1 and resolution_vector is not None)
                else X_pres.mean(axis=0)
            )
            w_round = compute_true_nnls_weights(round_target, perspective_centroids)
            nnls_map = {c_idx + 1: float(w_round[c_idx]) for c_idx in range(len(w_round))}
        else:
            nnls_map = {}

        snapshots.append(
            ChannelRoundSnapshot(
                round_id=rounds[t],
                n_present=n_pres,
                n_spoken=n_sp,
                k_star_raw_present=k_raw_pres,
                k_star_raw_spoken=k_raw_sp,
                utilization_present=round(k_raw_pres / float(max(1, n_pres)), 4),
                utilization_spoken=round(k_raw_sp / float(max(1, n_sp)), 4),
                k_star_delta_present=kd_pres,
                k_star_delta_present_applicable=kd_pres_app,
                k_star_delta_spoken=kd_sp,
                k_star_delta_spoken_applicable=kd_sp_app,
                rms_delta_present=rms_pres,
                rms_delta_spoken=rms_sp,
                var_frac_present=vf_pres,
                var_frac_spoken=vf_sp,
                top3_variance_shares=top3_pres,
                nnls_weights=nnls_map,
            )
        )

    speaker_leverage: List[SpeakerChannelLeverage] = []
    if T > 0 and n_T_act >= 2:
        full_kd, full_kd_app, _, _, _ = compute_disagreement_dimensionality(
            Z_T_present, spread_var_floor=spread_var_floor
        )
        primary_ch_by_speaker: Dict[str, Optional[int]] = {}
        for spk in speakers:
            best_ch: Optional[int] = None
            best_load = -1.0
            for p in perspectives:
                lv = float(p.carrier_loadings.get(spk, 0.0))
                if lv > best_load:
                    best_load = lv
                    best_ch = p.channel_id
            primary_ch_by_speaker[spk] = best_ch if best_load > 0.05 else None

        for i, spk in enumerate(speakers):
            active_rounds = int(np.sum(spoken_mask[:, i]))
            if not act_T_mask[i] or n_T_act <= 2:
                dk_raw = 0.0
                dk_delta: Optional[float] = 0.0 if full_kd_app else None
            else:
                sub = np.delete(Z_T_present, i, axis=0)
                loo_raw = compute_effective_channels_k_star(sub)
                dk_raw = round(float(k_raw_T - loo_raw), 4)
                if full_kd_app and full_kd is not None:
                    loo_kd, loo_kd_app, _, _, _ = compute_disagreement_dimensionality(
                        sub, spread_var_floor=spread_var_floor
                    )
                    dk_delta = (
                        round(float(full_kd - loo_kd), 4)
                        if (loo_kd_app and loo_kd is not None)
                        else None
                    )
                else:
                    dk_delta = None

            if dk_raw > 0.10 or (dk_delta is not None and dk_delta > 0.25):
                role = "Channel Keystone"
            elif dk_raw < -0.02 and (dk_delta is None or dk_delta <= 0.0):
                role = "Redundant Echo"
            else:
                role = "Balanced Contributor"

            speaker_leverage.append(
                SpeakerChannelLeverage(
                    speaker=spk,
                    delta_k_star_raw=dk_raw,
                    delta_k_star_delta=dk_delta,
                    procedural_score=round(proc_map.get(spk, 0.0), 4),
                    active_rounds=active_rounds,
                    primary_channel_id=primary_ch_by_speaker.get(spk),
                    role=role,
                )
            )
        speaker_leverage.sort(
            key=lambda s: (
                s.delta_k_star_delta if s.delta_k_star_delta is not None else -999.0,
                s.delta_k_star_raw,
            ),
            reverse=True,
        )

    regime = _classify_channel_regime(snapshots)
    first_snap = snapshots[0] if snapshots else None
    last_snap = snapshots[-1] if snapshots else None

    top_keystone = speaker_leverage[0].speaker if speaker_leverage else None
    n_unreconciled = sum(1 for p in perspectives if p.lifecycle_status == "Unreconciled")
    n_substantive = sum(1 for p in perspectives if not p.is_procedural_heavy)

    summary: Dict[str, object] = {
        "n_speakers": N_eff,
        "n_rounds": T,
        "n_spoken_terminal": last_snap.n_spoken if last_snap else 0,
        "initial_k_star_raw": first_snap.k_star_raw_present if first_snap else 1.0,
        "terminal_k_star_raw": last_snap.k_star_raw_present if last_snap else 1.0,
        "terminal_k_star_raw_spoken": last_snap.k_star_raw_spoken if last_snap else 1.0,
        "terminal_utilization": last_snap.utilization_present if last_snap else 0.0,
        "initial_k_star_delta": first_snap.k_star_delta_present if first_snap else None,
        "terminal_k_star_delta": last_snap.k_star_delta_present if last_snap else None,
        "terminal_k_star_delta_spoken": last_snap.k_star_delta_spoken if last_snap else None,
        "terminal_k_star_delta_applicable": (
            last_snap.k_star_delta_present_applicable if last_snap else False
        ),
        "terminal_rms_delta": last_snap.rms_delta_present if last_snap else 0.0,
        "terminal_var_frac": last_snap.var_frac_present if last_snap else 0.0,
        "top3_variance_shares": list(last_snap.top3_variance_shares) if last_snap else [0.0, 0.0, 0.0],
        "n_perspectives": len(perspectives),
        "n_substantive_perspectives": n_substantive,
        "n_unreconciled_perspectives": n_unreconciled,
        "top_channel_keystone": top_keystone,
        "regime": regime,
    }

    return ChannelAnalysis(
        encoder_id=encoder_id,
        dim=d,
        spread_var_floor=spread_var_floor,
        excluded_speakers=tuple(sorted(excluded_set)),
        rounds=tuple(snapshots),
        perspectives=tuple(perspectives),
        speaker_leverage=tuple(speaker_leverage),
        regime=regime,
        summary=summary,
    )


def compare_channel_analyses(
    analysis_a: ChannelAnalysis,
    analysis_b: ChannelAnalysis,
    *,
    label_a: str = "Run A",
    label_b: str = "Run B",
) -> ChannelComparison:
    sa = analysis_a.summary
    sb = analysis_b.summary

    enc_matched = analysis_a.encoder_id == analysis_b.encoder_id
    n_a = int(sa.get("n_speakers", 0))
    n_b = int(sb.get("n_speakers", 0))
    cast_matched = n_a == n_b

    warnings: List[str] = []
    if not enc_matched:
        warnings.append(
            f"Encoder mismatch ({analysis_a.encoder_id} vs {analysis_b.encoder_id}): "
            "do not compare raw K*; rely on backbone-invariant K*_delta."
        )
    if not cast_matched:
        warnings.append(
            f"Cast size mismatch (N={n_a} vs N={n_b}): raw K* and K*_delta ceilings scale with active cast size."
        )

    kd_t_a = sa.get("terminal_k_star_delta")
    kd_t_b = sb.get("terminal_k_star_delta")
    dkd_t = (
        round(float(kd_t_b) - float(kd_t_a), 4)
        if (kd_t_a is not None and kd_t_b is not None)
        else None
    )

    kd_0_a = sa.get("initial_k_star_delta")
    kd_0_b = sb.get("initial_k_star_delta")
    dkd_0 = (
        round(float(kd_0_b) - float(kd_0_a), 4)
        if (kd_0_a is not None and kd_0_b is not None)
        else None
    )

    kr_a = float(sa.get("terminal_k_star_raw", 1.0))
    kr_b = float(sb.get("terminal_k_star_raw", 1.0))
    dkr = round(kr_b - kr_a, 4)

    rms_a = float(sa.get("terminal_rms_delta", 0.0))
    rms_b = float(sb.get("terminal_rms_delta", 0.0))
    drms = round(rms_b - rms_a, 4)

    top3_a = list(sa.get("top3_variance_shares") or [0.0, 0.0, 0.0])
    top3_b = list(sb.get("top3_variance_shares") or [0.0, 0.0, 0.0])
    top1_a = float(top3_a[0]) if top3_a else 0.0
    top1_b = float(top3_b[0]) if top3_b else 0.0
    dtop1 = round(top1_b - top1_a, 4)

    np_a = int(sa.get("n_perspectives", 0))
    np_b = int(sb.get("n_perspectives", 0))
    nu_a = int(sa.get("n_unreconciled_perspectives", 0))
    nu_b = int(sb.get("n_unreconciled_perspectives", 0))

    if dkd_t is None:
        verdict = (
            f"Consensus-gated comparison: {label_a} ({analysis_a.regime}) vs "
            f"{label_b} ({analysis_b.regime})."
        )
    elif dkd_t > 0.35:
        verdict = (
            f"{label_b} sustains broader perspective dimensionality than {label_a} "
            f"(ΔK*_delta = {dkd_t:+.2f}, {analysis_a.regime} → {analysis_b.regime})."
        )
    elif dkd_t < -0.35:
        verdict = (
            f"{label_b} compresses perspective dimensionality relative to {label_a} "
            f"(ΔK*_delta = {dkd_t:+.2f}, {analysis_a.regime} → {analysis_b.regime})."
        )
    else:
        verdict = (
            f"Comparable perspective dimensionality between {label_a} and {label_b} "
            f"(ΔK*_delta = {dkd_t:+.2f}, regimes: {analysis_a.regime} vs {analysis_b.regime})."
        )

    return ChannelComparison(
        label_a=label_a,
        label_b=label_b,
        encoder_a=analysis_a.encoder_id,
        encoder_b=analysis_b.encoder_id,
        encoder_matched=enc_matched,
        cast_size_a=n_a,
        cast_size_b=n_b,
        cast_matched=cast_matched,
        rounds_a=int(sa.get("n_rounds", 0)),
        rounds_b=int(sb.get("n_rounds", 0)),
        k_delta_terminal_a=round(float(kd_t_a), 4) if kd_t_a is not None else None,
        k_delta_terminal_b=round(float(kd_t_b), 4) if kd_t_b is not None else None,
        delta_k_delta_terminal=dkd_t,
        k_delta_initial_a=round(float(kd_0_a), 4) if kd_0_a is not None else None,
        k_delta_initial_b=round(float(kd_0_b), 4) if kd_0_b is not None else None,
        delta_k_delta_initial=dkd_0,
        k_raw_terminal_a=round(kr_a, 4),
        k_raw_terminal_b=round(kr_b, 4),
        delta_k_raw_terminal=dkr,
        rms_delta_terminal_a=round(rms_a, 4),
        rms_delta_terminal_b=round(rms_b, 4),
        delta_rms_delta_terminal=drms,
        top1_concentration_a=round(top1_a, 4),
        top1_concentration_b=round(top1_b, 4),
        delta_top1_concentration=dtop1,
        n_perspectives_a=np_a,
        n_perspectives_b=np_b,
        delta_n_perspectives=np_b - np_a,
        n_unreconciled_a=nu_a,
        n_unreconciled_b=nu_b,
        delta_n_unreconciled=nu_b - nu_a,
        regime_a=analysis_a.regime,
        regime_b=analysis_b.regime,
        warnings=tuple(warnings),
        verdict=verdict,
    )
