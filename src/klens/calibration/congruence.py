from __future__ import annotations

import collections
import math
import re
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.stats import spearmanr

from klens.models import TranscriptTurn
from klens.state import InteractionState

CONGRUENCE_MIN_ALIGNMENT_RATE = 0.95
CONGRUENCE_MIN_MASK_JACCARD = 0.95
DEFAULT_MASK_NULL_SEEDS: Tuple[int, ...] = (101, 202, 303)


@dataclass(frozen=True)
class EditionSensitivityTier:
    """Provenance and congruence reporting tier attached to cross-edition and cross-language tables."""

    corpus: str
    translators_editors: str
    segmentation_mode: str
    attribution_source: str
    alignment_rate: float
    mask_jaccard_mean: float
    spoken_fraction_mean: float
    congruence_status: str
    mask_null_tier1_baseline: Optional[float] = None
    mask_null_seeds: Tuple[int, ...] = DEFAULT_MASK_NULL_SEEDS
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["mask_null_seeds"] = list(self.mask_null_seeds)
        return d


def compute_participation_telemetry(
    states: Sequence[InteractionState],
    bridge_applicable_flags: Optional[Sequence[bool]] = None,
) -> Dict[str, Any]:
    """Summarize N, T, per-speaker spoken fraction, silent carry-forward sparsity,
    singleton speaker rate, and faction/bridge applicability across a cohort."""
    ns: List[int] = []
    ts: List[int] = []
    spk_fracs: List[float] = []
    cf_fracs: List[float] = []
    sing_fracs: List[float] = []

    for st in states:
        sp = np.asarray(st.spoken_mask, dtype=bool)
        T, N = sp.shape
        ns.append(N)
        ts.append(T)
        spk_fracs.extend(sp.mean(axis=0).tolist())
        cf_fracs.append(float(1.0 - sp.mean()))
        sing_fracs.append(float(np.mean(sp.sum(axis=0) <= 1)))

    br_frac = (
        round(float(np.mean([1.0 if f else 0.0 for f in bridge_applicable_flags])), 4)
        if bridge_applicable_flags
        else None
    )
    return {
        "n_traces": len(states),
        "N_range": [int(min(ns)), int(max(ns))] if ns else [0, 0],
        "N_median": round(float(np.median(ns)), 1) if ns else 0.0,
        "T_range": [int(min(ts)), int(max(ts))] if ts else [0, 0],
        "T_median": round(float(np.median(ts)), 1) if ts else 0.0,
        "spoken_fraction_mean": round(float(np.mean(spk_fracs)), 4) if spk_fracs else 0.0,
        "spoken_fraction_p10_p90": [
            round(float(np.percentile(spk_fracs, 10)), 3),
            round(float(np.percentile(spk_fracs, 90)), 3),
        ]
        if spk_fracs
        else [0.0, 0.0],
        "silent_carry_forward_fraction": round(float(np.mean(cf_fracs)), 4) if cf_fracs else 0.0,
        "singleton_speaker_fraction": round(float(np.mean(sing_fracs)), 4) if sing_fracs else 0.0,
        "bridge_applicable_fraction": br_frac,
    }


def compute_mask_jaccard(state_a: InteractionState, state_b: InteractionState) -> float:
    """Compute Jaccard similarity of active (normalized_bin, speaker) masks across two versions."""
    shared_s = set(state_a.speakers) & set(state_b.speakers)
    if not shared_s:
        return 0.0
    sp_a = np.asarray(state_a.spoken_mask, dtype=bool)
    sp_b = np.asarray(state_b.spoken_mask, dtype=bool)
    if sp_a.shape[0] == sp_b.shape[0] and list(state_a.speakers) == list(state_b.speakers):
        inter = int(np.sum(sp_a & sp_b))
        union = int(np.sum(sp_a | sp_b))
        return float(inter / max(1, union))

    K = max(sp_a.shape[0], sp_b.shape[0])
    set_a, set_b = set(), set()
    for ti in range(sp_a.shape[0]):
        b = min(K - 1, int(ti * K / max(1, sp_a.shape[0])))
        for si, s in enumerate(state_a.speakers):
            if sp_a[ti, si]:
                set_a.add((b, s))
    for ti in range(sp_b.shape[0]):
        b = min(K - 1, int(ti * K / max(1, sp_b.shape[0])))
        for si, s in enumerate(state_b.speakers):
            if sp_b[ti, si]:
                set_b.add((b, s))
    return float(len(set_a & set_b) / max(1, len(set_a | set_b)))


def evaluate_congruence_gate(
    state_pairs: Sequence[Tuple[InteractionState, InteractionState]],
    alignment_rate: float,
    turn_length_ratios: Optional[Sequence[float]] = None,
    min_alignment_rate: float = CONGRUENCE_MIN_ALIGNMENT_RATE,
    min_mask_jaccard: float = CONGRUENCE_MIN_MASK_JACCARD,
) -> Dict[str, Any]:
    """Classify cross-version comparison as CONGRUENT or NON_CONGRUENT (mask-immune metrics only)."""
    spk_exact: List[float] = []
    jaccards: List[float] = []
    for st_a, st_b in state_pairs:
        spk_exact.append(1.0 if set(st_a.speakers) == set(st_b.speakers) else 0.0)
        jaccards.append(compute_mask_jaccard(st_a, st_b))

    mean_j = float(np.mean(jaccards)) if jaccards else 0.0
    congruent = (alignment_rate >= min_alignment_rate) and (mean_j >= min_mask_jaccard)
    ratios = [float(r) for r in (turn_length_ratios or ()) if math.isfinite(float(r)) and float(r) > 0.0]
    return {
        "alignment_rate": round(float(alignment_rate), 4),
        "congruence_status": "CONGRUENT" if congruent else "NON_CONGRUENT (mask-immune metrics only)",
        "is_congruent": bool(congruent),
        "speaker_set_exact_match": round(float(np.mean(spk_exact)), 4) if spk_exact else 0.0,
        "mask_jaccard_mean": round(mean_j, 4),
        "turn_length_ratio_p10_p50_p90": [
            round(float(np.percentile(ratios, 10)), 2),
            round(float(np.percentile(ratios, 50)), 2),
            round(float(np.percentile(ratios, 90)), 2),
        ]
        if ratios
        else None,
    }


def compute_mask_immune_trajectory_metrics(
    state_a: InteractionState,
    state_b: InteractionState,
    fixed_grid: bool = True,
) -> Dict[str, Optional[float]]:
    """Compute cross-version semantic trajectory agreement immune to participation-mask determinism:
    aligned turn cosine, speaker-mean cosine, full-D mean-centered step cosine, and T x T RDM Mantel rho."""
    Za = np.asarray(state_a.Z_raw, dtype=np.float64)
    Zb = np.asarray(state_b.Z_raw, dtype=np.float64)
    sp_a = np.asarray(state_a.spoken_mask, dtype=bool)
    sp_b = np.asarray(state_b.spoken_mask, dtype=bool)

    shared_s = sorted(set(state_a.speakers) & set(state_b.speakers))
    cell_cos: List[float] = []
    spk_cos: List[float] = []

    for s in shared_s:
        ia = list(state_a.speakers).index(s)
        ib = list(state_b.speakers).index(s)
        if fixed_grid and Za.shape[0] == Zb.shape[0] and Za.shape[2] == Zb.shape[2]:
            for ti in range(Za.shape[0]):
                if sp_a[ti, ia] and sp_b[ti, ib]:
                    na = float(np.linalg.norm(Za[ti, ia]))
                    nb = float(np.linalg.norm(Zb[ti, ib]))
                    if na > 1e-12 and nb > 1e-12:
                        cell_cos.append(float(np.dot(Za[ti, ia], Zb[ti, ib]) / (na * nb)))
        if Za.shape[2] == Zb.shape[2] and np.any(sp_a[:, ia]) and np.any(sp_b[:, ib]):
            va = Za[sp_a[:, ia], ia].mean(axis=0)
            vb = Zb[sp_b[:, ib], ib].mean(axis=0)
            na, nb = float(np.linalg.norm(va)), float(np.linalg.norm(vb))
            if na > 1e-12 and nb > 1e-12:
                spk_cos.append(float(np.dot(va, vb) / (na * nb)))

    step_cos: Optional[float] = None
    rdm_rho: Optional[float] = None
    if fixed_grid and Za.shape[0] == Zb.shape[0] and Za.shape[0] >= 4:
        T = Za.shape[0]
        ca = np.array([Za[t, np.where(sp_a[t])[0]].mean(axis=0) if np.any(sp_a[t]) else np.zeros(Za.shape[2]) for t in range(T)])
        cb = np.array([Zb[t, np.where(sp_b[t])[0]].mean(axis=0) if np.any(sp_b[t]) else np.zeros(Zb.shape[2]) for t in range(T)])
        if Za.shape[2] == Zb.shape[2]:
            cac = ca - ca.mean(axis=0, keepdims=True)
            cbc = cb - cb.mean(axis=0, keepdims=True)
            can = cac / np.maximum(np.linalg.norm(cac, axis=1, keepdims=True), 1e-12)
            cbn = cbc / np.maximum(np.linalg.norm(cbc, axis=1, keepdims=True), 1e-12)
            step_cos = round(float(np.mean(np.sum(can * cbn, axis=1))), 4)

        ua = ca / np.maximum(np.linalg.norm(ca, axis=1, keepdims=True), 1e-12)
        ub = cb / np.maximum(np.linalg.norm(cb, axis=1, keepdims=True), 1e-12)
        Da = 1.0 - (ua @ ua.T)
        Db = 1.0 - (ub @ ub.T)
        iu = np.triu_indices(T, k=1)
        rho = float(spearmanr(Da[iu], Db[iu]).statistic)
        if math.isfinite(rho):
            rdm_rho = round(rho, 4)

    return {
        "aligned_cell_cos": round(float(np.mean(cell_cos)), 4) if cell_cos else None,
        "speaker_mean_cos": round(float(np.mean(spk_cos)), 4) if spk_cos else None,
        "centered_step_cos": step_cos,
        "trajectory_rdm_spearman": rdm_rho,
    }


def generate_mask_null_state(
    state: InteractionState,
    seed: int,
    dim: int = 128,
) -> InteractionState:
    """Create an isotropic random unit-vector InteractionState preserving exact spoken_mask,
    rounds, and speakers to measure the participation-mask + carry-forward null floor."""
    rng = np.random.RandomState(seed)
    sp = np.asarray(state.spoken_mask, dtype=bool)
    T, N = sp.shape
    Z = rng.randn(T, N, dim).astype(np.float64)
    Z /= np.maximum(np.linalg.norm(Z, axis=-1, keepdims=True), 1e-12)
    Z[~sp] = 0.0
    return InteractionState.from_raw(
        Z,
        spoken_mask=sp.copy(),
        rounds=list(state.rounds),
        speakers=list(state.speakers),
    )


def compute_mask_null_excess(
    raw_value: Optional[float],
    null_values: Sequence[float],
) -> Dict[str, Optional[float]]:
    if raw_value is None or not math.isfinite(float(raw_value)):
        return {"raw": None, "mask_null": None, "excess_over_null": None}
    finite_null = [float(v) for v in null_values if v is not None and math.isfinite(float(v))]
    null_mean = float(np.mean(finite_null)) if finite_null else 0.0
    return {
        "raw": round(float(raw_value), 4),
        "mask_null": round(null_mean, 4),
        "excess_over_null": round(float(raw_value) - null_mean, 4),
    }


def _split_sentences(text: str, is_cjk: bool = False) -> List[str]:
    if is_cjk:
        parts = [p.strip() for p in re.split(r"(?<=[。？！])", text) if p.strip()]
    else:
        parts = [p.strip() for p in re.split(r"(?<=[.?!])\s+", text) if p.strip()]
    return parts if parts else [text]


def perturb_merge_adjacent_rounds(turns: Sequence[TranscriptTurn]) -> List[TranscriptTurn]:
    """P1 segmentation perturbation: merge consecutive round pairs (2x turn coarsening)."""
    by_r: Dict[int, Dict[str, List[str]]] = collections.defaultdict(lambda: collections.defaultdict(list))
    for t in turns:
        txt = " ".join(t.text.split())
        if txt:
            by_r[int(t.round_id)][str(t.speaker)].append(txt)
    rounds = sorted(by_r.keys())
    out: List[TranscriptTurn] = []
    new_r = 0
    for i in range(0, len(rounds), 2):
        new_r += 1
        comb: Dict[str, List[str]] = collections.defaultdict(list)
        for r in rounds[i : i + 2]:
            for s, segs in by_r[r].items():
                comb[s].extend(segs)
        for s in sorted(comb.keys()):
            out.append(TranscriptTurn(round_id=new_r, speaker=s, text=" ".join(comb[s])))
    return out


def perturb_split_long_turns(
    turns: Sequence[TranscriptTurn],
    min_chars: int = 160,
    is_cjk: bool = False,
) -> List[TranscriptTurn]:
    """P2 segmentation perturbation: split turns with >= 2 sentences and >= min_chars at midpoint."""
    by_r: Dict[int, List[Tuple[str, str]]] = collections.defaultdict(list)
    for t in turns:
        txt = " ".join(t.text.split())
        if txt:
            by_r[int(t.round_id)].append((str(t.speaker), txt))
    out: List[TranscriptTurn] = []
    cur_r = 0
    for r in sorted(by_r.keys()):
        first_half: List[Tuple[str, str]] = []
        second_half: List[Tuple[str, str]] = []
        for s, txt in by_r[r]:
            sents = _split_sentences(txt, is_cjk=is_cjk)
            if len(sents) >= 2 and len(txt) >= min_chars:
                mid = len(sents) // 2
                first_half.append((s, " ".join(sents[:mid])))
                second_half.append((s, " ".join(sents[mid:])))
            else:
                first_half.append((s, txt))
        if first_half:
            cur_r += 1
            for s, txt in first_half:
                out.append(TranscriptTurn(round_id=cur_r, speaker=s, text=txt))
        if second_half:
            cur_r += 1
            for s, txt in second_half:
                out.append(TranscriptTurn(round_id=cur_r, speaker=s, text=txt))
    return out


def perturb_drop_narrator_cues(
    turns: Sequence[TranscriptTurn],
    is_cjk: bool = False,
) -> List[TranscriptTurn]:
    """P3 segmentation perturbation: strip narrative attribution prefixes, keeping quoted speech."""
    out: List[TranscriptTurn] = []
    for t in turns:
        raw = " ".join(t.text.split())
        if is_cjk:
            cleaned = re.sub(r"[^\s。？！；：「」『』]{0,12}?(?:對|問|答)?曰[：:]\s*(?=[「『])", "", raw)
            cleaned = cleaned.replace("「", "").replace("」", "").replace("『", "").replace("』", "")
            cleaned = " ".join(cleaned.split())
            txt = cleaned if len(cleaned) >= 4 else raw
        else:
            cleaned = re.sub(
                r"(?:^|(?<=[.?!;:\n'\"])\s+)[A-Z][A-Za-z'\-\s]{1,32}?\s+"
                r"(?:said|replied|asked|answered|inquired|continued|added|observed|exclaimed|pursued)[,:]?\s*",
                " ",
                raw,
            )
            cleaned = " ".join(cleaned.split())
            txt = cleaned if len(cleaned) >= 12 else raw
        out.append(TranscriptTurn(round_id=int(t.round_id), speaker=str(t.speaker), text=txt))
    return out


def perturb_shift_boundary_one_sentence(
    turns: Sequence[TranscriptTurn],
    is_cjk: bool = False,
) -> List[TranscriptTurn]:
    """P4 segmentation perturbation: shift turn boundary by moving last sentence of turn k to k+1."""
    ordered = [(int(t.round_id), str(t.speaker), _split_sentences(" ".join(t.text.split()), is_cjk=is_cjk)) for t in turns if t.text.strip()]
    carry = ""
    out: List[TranscriptTurn] = []
    for i, (r, s, sents) in enumerate(ordered):
        cur = ([carry] if carry else []) + list(sents)
        if i < len(ordered) - 1 and len(cur) >= 2:
            carry = cur.pop()
        else:
            carry = ""
        out.append(TranscriptTurn(round_id=r, speaker=s, text=" ".join(cur)))
    return out
