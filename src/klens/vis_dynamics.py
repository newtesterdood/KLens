from __future__ import annotations

import json
import math
import os
import re
from collections import Counter
from typing import TYPE_CHECKING, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA

from klens.spectral import (
    apply_silent_speaker_carry_forward,
    compute_conformal_koopman_certificate,
    compute_koopman_metrics,
    validate_koopman_walk_forward,
)
from klens.vis import _ensure_matplotlib, _resolve_source_data, _short_speaker_labels

if TYPE_CHECKING:
    from klens.stream import LiveTranscriptStreamProcessor

_STOPWORDS = frozenset(
    {
        "a", "about", "above", "across", "actually", "after", "again", "against", "agree",
        "agreed", "all", "almost", "along", "already", "also", "although", "always", "am",
        "among", "an", "and", "another", "any", "anything", "are", "around", "as", "ask",
        "asked", "at", "back", "be", "because", "become", "been", "before", "being", "believe",
        "below", "best", "better", "between", "big", "both", "bring", "but", "by", "call",
        "came", "can", "cannot", "case", "certain", "certainly", "chair", "chairman", "chief",
        "clear", "clearly", "come", "comes", "coming", "consider", "continue", "could",
        "course", "day", "days", "deal", "did", "different", "disagree", "do", "does", "doing",
        "done", "down", "during", "each", "either", "else", "end", "enough", "even", "ever",
        "every", "everyone", "everything", "example", "fact", "far", "feel", "few", "find",
        "first", "for", "from", "full", "further", "general", "get", "getting", "give", "given",
        "go", "going", "good", "got", "governor", "great", "had", "has", "have", "having", "he",
        "hear", "help", "her", "here", "high", "him", "himself", "his", "honor", "however",
        "i", "idea", "if", "important", "in", "include", "including", "indeed", "into", "is",
        "issue", "issues", "it", "its", "itself", "just", "justice", "keep", "kind", "know",
        "large", "last", "least", "less", "let", "like", "likely", "little", "long", "look",
        "looking", "lot", "made", "make", "making", "many", "may", "maybe", "me", "mean",
        "means", "meeting", "might", "minute", "moment", "more", "morning", "most", "move",
        "mr", "ms", "much", "must", "my", "need", "needs", "neither", "never", "new", "next",
        "no", "not", "note", "nothing", "now", "number", "of", "off", "often", "oh", "okay",
        "old", "on", "once", "one", "only", "open", "or", "order", "other", "others", "our",
        "ours", "out", "over", "own", "part", "particular", "people", "perhaps", "place",
        "please", "point", "points", "possible", "present", "president", "pretty", "probably",
        "problem", "propose", "put", "question", "questions", "quite", "rather", "really",
        "reason", "remember", "response", "right", "round", "said", "same", "say", "saying",
        "says", "second", "see", "seem", "seems", "seen", "senator", "sense", "set", "several",
        "shall", "she", "should", "show", "side", "since", "sir", "situation", "small", "so",
        "some", "someone", "something", "sometimes", "sort", "speak", "speaker", "specific",
        "still", "such", "suggest", "sure", "take", "taken", "taking", "talk", "talking",
        "tell", "term", "terms", "than", "thank", "thanks", "that", "the", "their", "them",
        "themselves", "then", "there", "therefore", "these", "they", "thing", "things", "think",
        "thinking", "this", "those", "though", "thought", "three", "through", "time", "times",
        "to", "today", "together", "told", "too", "toward", "towards", "try", "trying", "turn",
        "two", "under", "understand", "until", "up", "upon", "us", "use", "used", "using",
        "very", "view", "want", "wanted", "wants", "was", "way", "ways", "we", "well", "went",
        "were", "what", "whatever", "when", "where", "whether", "which", "while", "who", "whole",
        "whom", "whose", "why", "will", "with", "within", "without", "word", "words", "work",
        "working", "world", "would", "yeah", "year", "years", "yes", "yet", "you", "your",
        "yours", "mr.", "ms.", "dr.", "don", "doesn", "didn", "won", "can", "couldn", "wouldn",
        "shouldn", "isn", "aren", "wasn", "weren", "ve", "ll", "re", "let's", "that's", "it's",
        "we're", "they're", "i'm", "you're", "there's", "what's", "don't", "can't", "won't",
        "we've", "they've", "you've", "i've", "it's", "he's", "she's", "who's", "let's",
        "minutes", "seconds", "second", "respond", "rebuttal", "statement", "remarks",
        "expert", "specialist", "physicist", "governor", "senator", "president", "mr", "ms",
        "aiming", "proposing", "proposed", "proposal", "proposals", "suggesting", "appreciate",
        "thou", "thee", "thy", "thine", "hath", "doth", "hast", "art", "unto", "thereof",
        "wherein", "whereas", "thus", "hence", "nay", "yea", "truly", "indeed", "answered",
        "replied", "saying", "spoke", "objection", "reply", "article", "contrary", "seem",
        "master", "rabbi", "rav", "rabban", "sage", "said", "says", "man", "men", "person",
    }
)

_SPEAKER_PALETTE = [
    "#38bdf8",
    "#f472b6",
    "#34d399",
    "#fbbf24",
    "#a78bfa",
    "#fb7185",
    "#2dd4bf",
    "#fb923c",
    "#60a5fa",
    "#c084fc",
    "#4ade80",
    "#facc15",
    "#f87171",
    "#22d3ee",
    "#e879f9",
    "#818cf8",
]

_BASIN_PALETTE = [
    "#38bdf8",
    "#a78bfa",
    "#2dd4bf",
    "#fbbf24",
    "#f472b6",
]


def _tokenize(text: str, extra_stopwords: Optional[frozenset[str]] = None) -> List[str]:
    cleaned_text = re.sub(r"['’](?:s|ve|re|ll|d|t|m)\b", "", text.lower())
    tokens = re.findall(r"[a-z][a-z0-9-]{2,}", cleaned_text)
    out: List[str] = []
    for tok in tokens:
        clean = tok.strip("-")
        if len(clean) < 3 or clean in _STOPWORDS:
            continue
        if extra_stopwords and clean in extra_stopwords:
            continue
        if re.fullmatch(r"[a-z]\d+", clean):
            continue
        out.append(clean)
    return out


def _speaker_stopword_set(speakers: Sequence[str]) -> frozenset[str]:
    toks: set[str] = set()
    for spk in speakers:
        for w in re.findall(r"[a-z][a-z0-9]{2,}", str(spk).lower()):
            toks.add(w)
    return frozenset(toks)


def _sanitize_json(obj):
    if isinstance(obj, dict):
        return {str(k): _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_json(v) for v in obj]
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if isinstance(obj, (np.integer, int)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        val = float(obj)
        if not math.isfinite(val):
            return None
        return round(val, 6)
    return obj


def _extract_utterance_grid(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Sequence[str],
    rounds: Sequence[int],
    utterances: Optional[Dict[int, Dict[str, str]]] = None,
) -> List[List[str]]:
    T = len(rounds)
    N = len(speakers)
    grid: List[List[str]] = [["" for _ in range(N)] for _ in range(T)]
    round_to_idx = {int(r): idx for idx, r in enumerate(rounds)}
    spk_to_idx = {str(s): idx for idx, s in enumerate(speakers)}

    if utterances:
        for r_key, spk_map in utterances.items():
            r_idx = round_to_idx.get(int(r_key))
            if r_idx is None:
                continue
            for spk, txt in spk_map.items():
                s_idx = spk_to_idx.get(str(spk))
                if s_idx is not None:
                    grid[r_idx][s_idx] = " ".join(str(txt).split())
        return grid

    buf = getattr(source, "transcript_buffer", None)
    if not buf:
        return grid

    buckets: Dict[Tuple[int, int], List[str]] = {}
    for turn in buf:
        r_idx = round_to_idx.get(int(getattr(turn, "round_id", -1)))
        s_idx = spk_to_idx.get(str(getattr(turn, "speaker", "")))
        if r_idx is None or s_idx is None:
            continue
        txt = " ".join(str(getattr(turn, "text", "")).split())
        if txt:
            buckets.setdefault((r_idx, s_idx), []).append(txt)

    for (r_idx, s_idx), parts in buckets.items():
        grid[r_idx][s_idx] = " ".join(parts)
    return grid


def _clip_quote(text: str, max_chars: int = 180) -> str:
    clean = " ".join(text.split())
    if len(clean) <= max_chars:
        return clean
    cut = clean[: max_chars - 1].rsplit(" ", 1)[0]
    return (cut if len(cut) > 40 else clean[: max_chars - 1]) + "…"


def _extract_ctfidf_terms(
    group_texts: List[List[str]],
    top_k: int = 3,
    fallback_prefix: str = "Concept Basin",
    extra_stopwords: Optional[frozenset[str]] = None,
) -> List[List[str]]:
    n_groups = len(group_texts)
    if n_groups == 0:
        return []

    group_counters: List[Counter] = []
    doc_freq: Counter = Counter()
    total_tokens = 0
    for texts in group_texts:
        c = Counter()
        for t in texts:
            toks = _tokenize(t, extra_stopwords=extra_stopwords)
            c.update(toks)
            total_tokens += len(toks)
        group_counters.append(c)
        for tok in c:
            doc_freq[tok] += 1

    if total_tokens == 0:
        return [[f"{fallback_prefix} {i + 1}"] for i in range(n_groups)]

    results: List[List[str]] = []
    used_globally: set[str] = set()
    for i, c in enumerate(group_counters):
        if not c:
            raw_joined = " ".join(group_texts[i])
            codes = re.findall(r"\b[A-Z]\d+\b", raw_joined)
            if len(codes) >= 3:
                results.append(["Coded Offers"])
            else:
                results.append([f"{fallback_prefix} {i + 1}"])
            continue
        group_total = max(1, sum(c.values()))
        scored: List[Tuple[float, str]] = []
        for tok, cnt in c.items():
            tf = cnt / group_total
            idf = math.log((1.0 + n_groups) / (0.65 + doc_freq[tok])) + 0.35
            freq_bonus = 1.0 + 0.25 * math.log1p(cnt)
            scored.append((tf * idf * freq_bonus, tok))
        scored.sort(reverse=True)
        picked: List[str] = []
        for _, tok in scored:
            if tok in used_globally and len(scored) > top_k * 2:
                continue
            picked.append(tok.title())
            used_globally.add(tok)
            if len(picked) >= top_k:
                break
        if not picked:
            picked = [tok.title() for _, tok in scored[:top_k]]
        results.append(picked or [f"{fallback_prefix} {i + 1}"])
    return results


def _extract_axis_poles_from_texts(
    active_coords_2d: np.ndarray,
    active_texts: List[str],
    feature_names: Sequence[str],
    active_Z: np.ndarray,
    extra_stopwords: Optional[frozenset[str]] = None,
) -> Dict[str, str]:
    default_poles = {
        "x_neg": "Conceptual Pole A",
        "x_pos": "Conceptual Pole B",
        "z_neg": "Secondary Axis (-)",
        "z_pos": "Secondary Axis (+)",
    }
    if len(active_coords_2d) < 4:
        return default_poles

    has_text = any(bool(t.strip()) for t in active_texts)
    if has_text:
        x_vals = active_coords_2d[:, 0]
        z_vals = active_coords_2d[:, 1]
        q_lo_x, q_hi_x = np.quantile(x_vals, [0.30, 0.70])
        q_lo_z, q_hi_z = np.quantile(z_vals, [0.30, 0.70])
        x_neg_texts = [t for v, t in zip(x_vals, active_texts) if v <= q_lo_x and t]
        x_pos_texts = [t for v, t in zip(x_vals, active_texts) if v >= q_hi_x and t]
        z_neg_texts = [t for v, t in zip(z_vals, active_texts) if v <= q_lo_z and t]
        z_pos_texts = [t for v, t in zip(z_vals, active_texts) if v >= q_hi_z and t]

        x_terms = _extract_ctfidf_terms(
            [x_neg_texts, x_pos_texts],
            top_k=2,
            fallback_prefix="Axis 1",
            extra_stopwords=extra_stopwords,
        )
        z_terms = _extract_ctfidf_terms(
            [z_neg_texts, z_pos_texts],
            top_k=2,
            fallback_prefix="Axis 2",
            extra_stopwords=extra_stopwords,
        )
        return {
            "x_neg": " · ".join(x_terms[0]),
            "x_pos": " · ".join(x_terms[1]),
            "z_neg": " · ".join(z_terms[0]),
            "z_pos": " · ".join(z_terms[1]),
        }

    d = active_Z.shape[1]
    if d > 0 and len(feature_names) == d and not all(str(f).startswith("feat_") for f in feature_names):
        pca = PCA(n_components=min(2, d), random_state=42)
        pca.fit(active_Z)
        comps = pca.components_

        def _top(vec: np.ndarray, pos: bool) -> str:
            idx = np.argsort(vec)[::-1] if pos else np.argsort(vec)
            names = [str(feature_names[k]).title() for k in idx[:2]]
            return " · ".join(names) if names else ("+" if pos else "-")

        return {
            "x_neg": _top(comps[0], False),
            "x_pos": _top(comps[0], True),
            "z_neg": _top(comps[1], False) if comps.shape[0] > 1 else "Axis 2 (-)",
            "z_pos": _top(comps[1], True) if comps.shape[0] > 1 else "Axis 2 (+)",
        }

    return default_poles


def _marching_squares_segments(
    xs: np.ndarray,
    zs: np.ndarray,
    heights: np.ndarray,
    level: float,
) -> List[List[float]]:
    nz, nx = heights.shape
    segments: List[List[float]] = []

    def _interp(p1: float, p2: float, v1: float, v2: float) -> float:
        dv = v2 - v1
        if abs(dv) < 1e-12:
            return 0.5 * (p1 + p2)
        t = (level - v1) / dv
        t = max(0.0, min(1.0, t))
        return p1 + t * (p2 - p1)

    for j in range(nz - 1):
        z0, z1 = float(zs[j]), float(zs[j + 1])
        for i in range(nx - 1):
            x0, x1 = float(xs[i]), float(xs[i + 1])
            v00 = float(heights[j, i])
            v10 = float(heights[j, i + 1])
            v11 = float(heights[j + 1, i + 1])
            v01 = float(heights[j + 1, i])

            pts: List[Tuple[float, float]] = []
            if (v00 < level) != (v10 < level):
                pts.append((_interp(x0, x1, v00, v10), z0))
            if (v10 < level) != (v11 < level):
                pts.append((x1, _interp(z0, z1, v10, v11)))
            if (v01 < level) != (v11 < level):
                pts.append((_interp(x0, x1, v01, v11), z1))
            if (v00 < level) != (v01 < level):
                pts.append((x0, _interp(z0, z1, v00, v01)))

            if len(pts) == 2:
                segments.append([pts[0][0], pts[0][1], pts[1][0], pts[1][1]])
            elif len(pts) == 4:
                segments.append([pts[0][0], pts[0][1], pts[1][0], pts[1][1]])
                segments.append([pts[2][0], pts[2][1], pts[3][0], pts[3][1]])

    return segments


def _compute_terrain_surface(
    points_xz: np.ndarray,
    basin_centers_xz: np.ndarray,
    n_grid: int = 44,
    half_extent: float = 5.4,
    max_height: float = 2.05,
) -> Dict[str, object]:
    xs = np.linspace(-half_extent, half_extent, n_grid)
    zs = np.linspace(-half_extent, half_extent, n_grid)
    XX, ZZ = np.meshgrid(xs, zs)

    if len(points_xz) == 0:
        H = np.zeros_like(XX)
        B = np.zeros_like(XX, dtype=int)
    else:
        spread = float(np.std(points_xz))
        bw = max(0.85, min(1.85, 0.52 * max(spread, 1.0)))
        inv_2bw2 = 1.0 / (2.0 * bw * bw)
        H = np.zeros_like(XX)
        for px, pz in points_xz:
            d2 = (XX - px) ** 2 + (ZZ - pz) ** 2
            H += np.exp(-d2 * inv_2bw2)
        h_max = float(H.max())
        if h_max > 1e-12:
            H = (H / h_max) ** 0.82 * max_height

        if len(basin_centers_xz) > 0:
            dists = np.stack(
                [
                    (XX - float(cx)) ** 2 + (ZZ - float(cz)) ** 2
                    for cx, cz in basin_centers_xz
                ],
                axis=0,
            )
            B = np.argmin(dists, axis=0)
        else:
            B = np.zeros_like(XX, dtype=int)

    contour_levels = [0.22 * max_height, 0.44 * max_height, 0.66 * max_height, 0.84 * max_height]
    contours = [
        {
            "level": round(float(lvl), 4),
            "segments": _marching_squares_segments(xs, zs, H, float(lvl)),
        }
        for lvl in contour_levels
    ]

    return {
        "n_grid": int(n_grid),
        "half_extent": float(half_extent),
        "max_height": float(max_height),
        "xs": xs.tolist(),
        "zs": zs.tolist(),
        "heights": H.tolist(),
        "basin_map": B.tolist(),
        "contours": contours,
    }


def _interp_terrain_height(terrain: Dict[str, object], x: float, z: float) -> float:
    half_extent = float(terrain["half_extent"])
    n_grid = int(terrain["n_grid"])
    heights = terrain["heights"]
    u = (x + half_extent) / max(2.0 * half_extent, 1e-9) * (n_grid - 1)
    v = (z + half_extent) / max(2.0 * half_extent, 1e-9) * (n_grid - 1)
    u = max(0.0, min(float(n_grid - 1), u))
    v = max(0.0, min(float(n_grid - 1), v))
    i0 = int(math.floor(u))
    j0 = int(math.floor(v))
    i1 = min(n_grid - 1, i0 + 1)
    j1 = min(n_grid - 1, j0 + 1)
    fu = u - i0
    fv = v - j0
    h00 = float(heights[j0][i0])
    h10 = float(heights[j0][i1])
    h01 = float(heights[j1][i0])
    h11 = float(heights[j1][i1])
    return (1 - fv) * ((1 - fu) * h00 + fu * h10) + fv * ((1 - fu) * h01 + fu * h11)


def _fit_log_spread_rate(spreads: Sequence[float]) -> float:
    n = len(spreads)
    if n < 2:
        return 0.0
    t_arr = np.arange(n, dtype=float)
    y_arr = np.log(np.maximum(np.asarray(spreads, dtype=float), 1e-6))
    t_c = t_arr - t_arr.mean()
    denom = float(np.dot(t_c, t_c))
    if denom < 1e-12:
        return 0.0
    slope = float(np.dot(t_c, y_arr - y_arr.mean()) / denom)
    return -slope


def _classify_and_forecast_prefix(
    Z_prefix: np.ndarray,
    active_prefix: np.ndarray,
    spreads_prefix: Sequence[float],
    centroids_world_prefix: np.ndarray,
    target_spread: float,
    horizon: int,
    calibration_traces: Optional[Sequence[np.ndarray]],
    terrain: Dict[str, object],
    seed: int = 42,
    is_final: bool = True,
) -> Dict[str, object]:
    T_p = Z_prefix.shape[0]
    d0 = max(float(spreads_prefix[0]), 1e-6)
    d_now = max(float(spreads_prefix[-1]), 1e-6)
    spread_ratio = d_now / d0

    if T_p < 2:
        return {
            "round_index": T_p - 1,
            "regime": "WARMUP",
            "regime_label": "Opening Round",
            "regime_color": "#94a3b8",
            "lambda2": None,
            "koopman_rate": None,
            "empirical_rate": 0.0,
            "effective_rate": 0.0,
            "t_cert_koopman": None,
            "t_cert_conformal": None,
            "projected_turns_to_target": None,
            "projected_turns_lo": None,
            "projected_turns_hi": None,
            "projected_turns_label": "Warming up (need ≥ 2 rounds)",
            "conformal_q": None,
            "kappa_w": None,
            "spurious_mode_warning": False,
            "walk_forward_error": None,
            "walk_forward_confidence": None,
            "forecast_steps": [],
            "forecast_spread": [],
            "forecast_lower": [],
            "forecast_upper": [],
            "forecast_centroid_3d": [],
            "forecast_surface_y": [],
            "forecast_radius_3d": [],
        }

    try:
        lam2, t_cert, _, _ = compute_koopman_metrics(
            Z_prefix,
            seed=seed,
            active_mask=active_prefix,
        )
        lam2 = float(lam2)
        t_cert_val: Optional[int] = int(t_cert) if lam2 < 0.999 and t_cert < 9000 else None
    except Exception:
        lam2 = 1.0
        t_cert_val = None

    wf_err: Optional[float] = None
    wf_conf: Optional[float] = None
    if T_p >= 3:
        try:
            wf_err, wf_conf = validate_koopman_walk_forward(
                Z_prefix,
                seed=seed,
                active_mask=active_prefix,
            )
            wf_err = float(wf_err) if wf_err is not None and math.isfinite(wf_err) else None
            wf_conf = float(wf_conf) if wf_conf is not None and math.isfinite(wf_conf) else None
        except Exception:
            wf_err, wf_conf = None, None

    q_plot = 1.35
    q_med = 1.0
    kappa_w = 1.0
    spurious_warn = False
    t_ck_05: Optional[int] = None
    cal_mode = "empirical"
    if T_p >= 3:
        try:
            cert = compute_conformal_koopman_certificate(
                Z_prefix,
                calibration_traces=calibration_traces,
                active_mask=active_prefix,
                seed=seed,
                dictionary_sweep=(10, 25, 50, 100, 150, 200) if is_final else (100,),
            )
            q_plot = float(cert.get("q_primary_plot", 1.35))
            q_med = float(cert.get("q_median", 1.0))
            kappa_w = float(cert.get("kappa_w", 1.0))
            spurious_warn = bool(cert.get("spurious_mode_warning", False))
            cal_mode = str(cert.get("calibration_mode", "empirical"))
            deadlines = cert.get("deadline_curves") or []
            d05 = next((d for d in deadlines if abs(float(d["epsilon"]) - 0.05) < 1e-9), None)
            if d05 and d05.get("t_conformal_plot") is not None:
                t_ck_05 = int(d05["t_conformal_plot"])
        except Exception:
            pass

    emp_rate_all = _fit_log_spread_rate(spreads_prefix)
    recent_window = spreads_prefix[-min(len(spreads_prefix), 5) :]
    emp_rate_recent = _fit_log_spread_rate(recent_window)
    emp_rate = 0.55 * emp_rate_all + 0.45 * emp_rate_recent
    koopman_rate = -math.log(max(min(lam2, 0.999999), 1e-6)) if lam2 < 1.0 else -math.log(max(lam2, 1.0))

    if lam2 >= 0.995 or (spread_ratio > 1.045 and emp_rate < -0.004) or emp_rate < -0.022:
        regime = "DIVERGING"
        regime_label = "Diverging"
        regime_color = "#f43f5e"
        eff_rate = min(emp_rate, -0.008)
        proj_turns = None
        proj_lo = None
        proj_hi = None
        pct_growth = (math.exp(-eff_rate) - 1.0) * 100.0
        proj_label = f"No finite convergence (+{pct_growth:.1f}%/turn)"
    elif lam2 >= 0.972 or (abs(emp_rate) <= 0.0045 and spread_ratio >= 0.955) or (emp_rate <= 0.002 and spread_ratio >= 0.97):
        regime = "DEADLOCK"
        regime_label = "Near-Deadlock"
        regime_color = "#f59e0b"
        eff_rate = max(-0.003, min(0.003, emp_rate))
        proj_turns = None
        proj_lo = None
        proj_hi = None
        if t_cert_val is not None and t_cert_val > 80:
            proj_label = f"Stalled · >{min(t_cert_val, 150)} turns (Deadlock)"
        else:
            proj_label = "Stalled · Deadlock risk (flat spread)"
    else:
        pos_emp = max(emp_rate, 0.006)
        pos_koop = max(koopman_rate, 0.006)
        eff_rate = math.sqrt(pos_emp * pos_koop)
        if d_now <= target_spread:
            proj_turns = 0
            proj_lo = 0
            proj_hi = 1
            regime = "CONVERGING"
            regime_label = "Converged"
            regime_color = "#10b981"
            proj_label = "Target band reached (0 turns left)"
        else:
            raw_turns = math.log(d_now / max(target_spread, 1e-6)) / max(eff_rate, 1e-4)
            q_eff = max(1.12, min(q_plot, 2.35))
            raw_hi = math.log((d_now * q_eff) / max(target_spread, 1e-6)) / max(eff_rate * 0.85, 1e-4)
            raw_lo = math.log(d_now / max(target_spread, 1e-6)) / max(eff_rate * 1.25, 1e-4)
            proj_turns = int(max(1, min(180, round(raw_turns))))
            proj_lo = int(max(1, min(proj_turns, round(raw_lo))))
            proj_hi = int(max(proj_turns + 1, min(220, round(raw_hi))))
            if proj_turns > 45 or lam2 >= 0.94:
                regime = "SLOW_CONVERGENCE"
                regime_label = "Slow Convergence"
                regime_color = "#38bdf8"
                proj_label = f"~{proj_turns} turns left (90% band: {proj_lo}–{proj_hi})"
            else:
                regime = "CONVERGING"
                regime_label = "Converging"
                regime_color = "#10b981"
                proj_label = f"~{proj_turns} turns left (90% band: {proj_lo}–{proj_hi})"

    steps = list(range(1, horizon + 1))
    f_spread: List[float] = []
    f_lower: List[float] = []
    f_upper: List[float] = []
    q_band = max(1.15, min(q_plot, 2.35))

    for k in steps:
        if regime in ("CONVERGING", "SLOW_CONVERGENCE"):
            decay = math.exp(-eff_rate * k)
            mid = d_now * decay
            slow_decay = math.exp(-eff_rate * 0.42 * k)
            up = max(mid * 1.06, min(d_now * (1.03 + 0.015 * k), d_now * slow_decay * (1.0 + min(0.18, (q_band - 1.0) * 0.14))))
            lo = max(0.02 * d0, mid * (1.0 - min(0.42, 0.08 * k)))
        elif regime == "DEADLOCK":
            mid = d_now * (1.0 + 0.008 * math.sin(k * 0.9))
            band = d_now * (0.08 + 0.03 * k)
            up = mid + band
            lo = max(0.05 * d0, mid - band * 0.8)
        else:
            growth = math.exp(min(0.45, -eff_rate * k * 0.85))
            mid = min(d0 * 1.75, d_now * growth)
            band = d_now * (0.07 + 0.035 * k)
            up = min(d0 * 2.1, mid + band)
            lo = max(0.15 * d0, mid - band * 0.75)

        f_spread.append(float(mid))
        f_lower.append(float(lo))
        f_upper.append(float(up))

    c_now = centroids_world_prefix[-1]
    if len(centroids_world_prefix) >= 2:
        vel = c_now - centroids_world_prefix[-2]
        if len(centroids_world_prefix) >= 3:
            vel_prev = centroids_world_prefix[-2] - centroids_world_prefix[-3]
            vel = 0.65 * vel + 0.35 * vel_prev
    else:
        vel = np.array([0.15, 0.0, 0.0])

    vel_xz = np.array([vel[0], vel[2]], dtype=float)
    v_norm = float(np.linalg.norm(vel_xz))
    if v_norm > 0.95:
        vel_xz = vel_xz / v_norm * 0.95
    elif v_norm < 0.12:
        vel_xz = np.array([0.22, 0.08])

    half_lim = float(terrain["half_extent"]) * 0.88
    f_centroid_3d: List[List[float]] = []
    f_surface_y: List[float] = []
    f_radius_3d: List[float] = []
    cur_xz = np.array([c_now[0], c_now[2]], dtype=float)
    d_scale = max(d_now, 1e-4)

    for idx_k, k in enumerate(steps):
        if regime in ("CONVERGING", "SLOW_CONVERGENCE"):
            step_scale = 0.52 * (0.76 ** idx_k)
        elif regime == "DEADLOCK":
            angle = 0.42 * k
            rot = np.array([math.cos(angle) * 0.25, math.sin(angle) * 0.25])
            cur_xz = np.clip(np.array([c_now[0], c_now[2]]) + rot, -half_lim, half_lim)
            step_scale = 0.0
        else:
            step_scale = 0.56 * (0.90 ** idx_k)

        if step_scale > 0.0:
            cur_xz = np.clip(cur_xz + vel_xz * step_scale, -half_lim, half_lim)

        h_surf = _interp_terrain_height(terrain, float(cur_xz[0]), float(cur_xz[1]))
        y_pos = h_surf + 0.42 + (0.06 * k if regime == "DIVERGING" else 0.0)
        f_centroid_3d.append([float(cur_xz[0]), float(y_pos), float(cur_xz[1])])
        f_surface_y.append(float(h_surf))
        rel_r = max(0.16, min(2.4, 0.92 * (f_spread[idx_k] / d_scale)))
        f_radius_3d.append(float(rel_r))

    return {
        "round_index": T_p - 1,
        "regime": regime,
        "regime_label": regime_label,
        "regime_color": regime_color,
        "lambda2": lam2,
        "koopman_rate": koopman_rate,
        "empirical_rate": emp_rate,
        "effective_rate": eff_rate,
        "t_cert_koopman": t_cert_val,
        "t_cert_conformal": t_ck_05,
        "projected_turns_to_target": proj_turns,
        "projected_turns_lo": proj_lo,
        "projected_turns_hi": proj_hi,
        "projected_turns_label": proj_label,
        "conformal_q": q_plot,
        "conformal_q_median": q_med,
        "calibration_mode": cal_mode,
        "kappa_w": kappa_w,
        "spurious_mode_warning": spurious_warn,
        "walk_forward_error": wf_err,
        "walk_forward_confidence": wf_conf,
        "forecast_steps": steps,
        "forecast_spread": f_spread,
        "forecast_lower": f_lower,
        "forecast_upper": f_upper,
        "forecast_centroid_3d": f_centroid_3d,
        "forecast_surface_y": f_surface_y,
        "forecast_radius_3d": f_radius_3d,
    }


def extract_dynamics_manifold_data(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    utterances: Optional[Dict[int, Dict[str, str]]] = None,
    calibration_traces: Optional[Sequence[np.ndarray]] = None,
    target_spread_ratio: float = 0.25,
    forecast_horizon: int = 6,
    n_grid: int = 44,
    seed: int = 42,
) -> Dict[str, object]:
    Z, resolved_speakers, resolved_rounds, feature_names = _resolve_source_data(
        source, speakers=speakers, rounds=rounds
    )
    Z = np.asarray(Z, dtype=float)
    T, N, d = Z.shape
    short_speakers = _short_speaker_labels(resolved_speakers, max_len=14)
    utt_grid = _extract_utterance_grid(source, resolved_speakers, resolved_rounds, utterances)
    resolved_cal = (
        calibration_traces
        if calibration_traces is not None
        else getattr(source, "calibration_traces", None)
    )

    norm_mask = np.linalg.norm(Z, axis=2) > 1e-12
    has_text_source = any(utt_grid[t][i] for t in range(T) for i in range(N))
    if has_text_source:
        spoken_mask = np.array(
            [[bool(utt_grid[t][i]) and bool(norm_mask[t, i]) for i in range(N)] for t in range(T)],
            dtype=bool,
        )
    else:
        spoken_mask = norm_mask

    active_mask = spoken_mask
    Z_cf, has_spoken = apply_silent_speaker_carry_forward(Z, spoken_mask=spoken_mask)
    speaker_stops = _speaker_stopword_set(resolved_speakers)

    active_centroids = np.zeros((T, d), dtype=float)
    spreads = np.zeros(T, dtype=float)
    speaker_tensions = np.zeros((T, N), dtype=float)
    active_counts: List[int] = []

    for t in range(T):
        act = active_mask[t]
        n_act = int(act.sum())
        active_counts.append(n_act)
        if int(has_spoken[t].sum()) >= 2:
            pts = Z_cf[t, has_spoken[t]]
        elif n_act >= 2:
            pts = Z[t, act]
        else:
            pts = Z_cf[t]
        c_t = pts.mean(axis=0)
        active_centroids[t] = c_t
        diffs = pts - c_t[np.newaxis, :]
        spreads[t] = float(np.sqrt(np.mean(np.sum(diffs * diffs, axis=1))))

        for i in range(N):
            if active_mask[t, i]:
                speaker_tensions[t, i] = float(np.linalg.norm(Z[t, i] - c_t))
            elif has_spoken[t, i]:
                speaker_tensions[t, i] = float(np.linalg.norm(Z_cf[t, i] - c_t))

    nonzero_Z = Z[active_mask]
    fit_Z = nonzero_Z if len(nonzero_Z) >= 3 else Z_cf.reshape(-1, d)
    n_comp = min(3, fit_Z.shape[0], d)
    if n_comp <= 0:
        Z_pca = np.zeros((T, N, 3), dtype=float)
        C_pca = np.zeros((T, 3), dtype=float)
        var_explained = [0.0, 0.0, 0.0]
    else:
        pca = PCA(n_components=n_comp, random_state=seed)
        pca.fit(fit_Z)
        proj_cf = pca.transform(Z_cf.reshape(-1, d))
        proj_c = pca.transform(active_centroids)
        var_raw = list(pca.explained_variance_ratio_)
        if n_comp < 3:
            pad_cf = np.zeros((proj_cf.shape[0], 3 - n_comp), dtype=float)
            pad_c = np.zeros((proj_c.shape[0], 3 - n_comp), dtype=float)
            proj_cf = np.hstack([proj_cf, pad_cf])
            proj_c = np.hstack([proj_c, pad_c])
            var_raw.extend([0.0] * (3 - n_comp))
        Z_pca = proj_cf.reshape(T, N, 3)
        C_pca = proj_c
        var_explained = [float(v) for v in var_raw[:3]]

    active_pca = Z_pca[active_mask] if active_mask.any() else Z_pca.reshape(-1, 3)
    all_xz = np.vstack([active_pca[:, :2], C_pca[:, :2]])
    center_xz = all_xz.mean(axis=0)
    span_xz = float(np.max(np.abs(all_xz - center_xz)))
    scale_xz = 4.35 / max(span_xz, 1e-6)

    pc3_all = np.concatenate([active_pca[:, 2], C_pca[:, 2]])
    pc3_span = float(np.max(np.abs(pc3_all - pc3_all.mean())))
    pc3_mean = float(pc3_all.mean())

    def _to_xz(pt_pca: np.ndarray) -> Tuple[float, float]:
        return (
            float((pt_pca[0] - center_xz[0]) * scale_xz),
            float((pt_pca[1] - center_xz[1]) * scale_xz),
        )

    def _pc3_lift(val: float) -> float:
        if pc3_span < 1e-8:
            return 0.0
        return float(np.clip((val - pc3_mean) / pc3_span, -1.0, 1.0) * 0.42)

    active_pts_xz_list: List[List[float]] = []
    active_texts_list: List[str] = []
    active_Z_list: List[np.ndarray] = []
    for t in range(T):
        for i in range(N):
            if active_mask[t, i]:
                x_w, z_w = _to_xz(Z_pca[t, i])
                active_pts_xz_list.append([x_w, z_w])
                active_texts_list.append(utt_grid[t][i])
                active_Z_list.append(Z[t, i])

    active_pts_xz = np.asarray(active_pts_xz_list, dtype=float) if active_pts_xz_list else np.zeros((0, 2))
    active_Z_mat = np.asarray(active_Z_list, dtype=float) if active_Z_list else np.zeros((0, d))

    n_active_total = len(active_pts_xz)
    n_basins = min(4, max(2, n_active_total // 6)) if n_active_total >= 4 else max(1, n_active_total)
    basins: List[Dict[str, object]] = []
    basin_centers_xz = np.zeros((0, 2), dtype=float)

    if n_active_total >= 2 and n_basins >= 2:
        km = KMeans(n_clusters=n_basins, random_state=seed, n_init=10)
        labels = km.fit_predict(active_pts_xz)
        basin_centers_xz = km.cluster_centers_
        grouped_texts = [
            [active_texts_list[k] for k in range(n_active_total) if int(labels[k]) == b]
            for b in range(n_basins)
        ]
        basin_terms = _extract_ctfidf_terms(
            grouped_texts,
            top_k=2,
            fallback_prefix="Concept Basin",
            extra_stopwords=speaker_stops,
        )
    elif n_active_total >= 1:
        labels = np.zeros(n_active_total, dtype=int)
        basin_centers_xz = active_pts_xz.mean(axis=0, keepdims=True)
        basin_terms = _extract_ctfidf_terms(
            [active_texts_list],
            top_k=2,
            fallback_prefix="Concept Basin",
            extra_stopwords=speaker_stops,
        )
        n_basins = 1
    else:
        labels = np.zeros(0, dtype=int)
        basin_terms = []
        n_basins = 0

    terrain = _compute_terrain_surface(
        points_xz=active_pts_xz,
        basin_centers_xz=basin_centers_xz,
        n_grid=n_grid,
    )

    for b in range(n_basins):
        cx, cz = float(basin_centers_xz[b, 0]), float(basin_centers_xz[b, 1])
        h_c = _interp_terrain_height(terrain, cx, cz)
        member_idx = np.where(labels == b)[0]
        if len(member_idx) > 1:
            rad = float(np.sqrt(np.mean(np.sum((active_pts_xz[member_idx] - basin_centers_xz[b]) ** 2, axis=1))))
        else:
            rad = 0.85
        basins.append(
            {
                "id": b,
                "label": " · ".join(basin_terms[b]),
                "keywords": basin_terms[b],
                "color": _BASIN_PALETTE[b % len(_BASIN_PALETTE)],
                "x": cx,
                "y": h_c + 0.65,
                "z": cz,
                "surface_y": h_c,
                "radius": max(0.55, min(2.4, rad)),
                "utterance_count": int(len(member_idx)),
            }
        )

    axis_poles = _extract_axis_poles_from_texts(
        active_pts_xz,
        active_texts_list,
        feature_names,
        active_Z_mat,
        extra_stopwords=speaker_stops,
    )

    centroid_world = np.zeros((T, 3), dtype=float)
    speaker_world = np.zeros((T, N, 3), dtype=float)
    for t in range(T):
        cx, cz = _to_xz(C_pca[t])
        ch = _interp_terrain_height(terrain, cx, cz)
        centroid_world[t] = [cx, ch + 0.42 + _pc3_lift(C_pca[t, 2]) * 0.45, cz]
        for i in range(N):
            sx, sz = _to_xz(Z_pca[t, i])
            sh = _interp_terrain_height(terrain, sx, sz)
            speaker_world[t, i] = [sx, sh + 0.34 + _pc3_lift(Z_pca[t, i, 2]), sz]

    rates = np.zeros(T, dtype=float)
    pct_change_step = np.zeros(T, dtype=float)
    for t in range(1, T):
        r_t = math.log(max(spreads[t - 1], 1e-6) / max(spreads[t], 1e-6))
        rates[t] = r_t
        pct_change_step[t] = (1.0 - math.exp(-r_t)) * 100.0

    speeds = np.zeros(T, dtype=float)
    for t in range(1, T):
        speeds[t] = float(np.linalg.norm(active_centroids[t] - active_centroids[t - 1]))
    med_speed = float(np.median(speeds[1:])) if T > 1 else 1.0

    curvatures_deg = np.zeros(T, dtype=float)
    for t in range(1, T - 1):
        v1 = active_centroids[t] - active_centroids[t - 1]
        v2 = active_centroids[t + 1] - active_centroids[t]
        n1 = float(np.linalg.norm(v1))
        n2 = float(np.linalg.norm(v2))
        if n1 > 1e-9 and n2 > 1e-9:
            cos_a = float(np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0))
            curvatures_deg[t] = float(math.degrees(math.acos(cos_a)))

    pivot_flags = [False] * T
    if T >= 3:
        cand = [t for t in range(1, T - 1) if curvatures_deg[t] >= 42.0 and speeds[t] >= 0.35 * max(med_speed, 1e-9)]
        if not cand:
            best_t = int(1 + np.argmax(curvatures_deg[1 : T - 1]))
            if curvatures_deg[best_t] >= 25.0:
                cand = [best_t]
        cand.sort(key=lambda idx: curvatures_deg[idx], reverse=True)
        for idx in cand[:3]:
            pivot_flags[idx] = True

    d0 = max(float(spreads[0]), 1e-6)
    target_spread = max(0.05, d0 * float(target_spread_ratio))

    round_records: List[Dict[str, object]] = []
    for t in range(T):
        forecast_t = _classify_and_forecast_prefix(
            Z_prefix=Z_cf[: t + 1],
            active_prefix=has_spoken[: t + 1],
            spreads_prefix=spreads[: t + 1],
            centroids_world_prefix=centroid_world[: t + 1],
            target_spread=target_spread,
            horizon=forecast_horizon,
            calibration_traces=resolved_cal,
            terrain=terrain,
            seed=seed,
            is_final=(t == T - 1),
        )

        act_indices = [i for i in range(N) if active_mask[t, i]]
        max_tens_idx = max(act_indices, key=lambda idx: speaker_tensions[t, idx]) if act_indices else None

        driver_idx: Optional[int] = None
        if t > 0 and act_indices:
            dc = active_centroids[t] - active_centroids[t - 1]
            dc_norm = float(np.linalg.norm(dc))
            if dc_norm > 1e-9:
                dc_u = dc / dc_norm
                driver_idx = max(
                    act_indices,
                    key=lambda idx: float(np.dot(Z[t, idx] - active_centroids[t - 1], dc_u)),
                )

        if len(basin_centers_xz) > 0:
            c_xz = np.array([centroid_world[t, 0], centroid_world[t, 2]])
            nearest_basin = int(np.argmin(np.sum((basin_centers_xz - c_xz) ** 2, axis=1)))
            basin_label = str(basins[nearest_basin]["label"])
        else:
            nearest_basin = 0
            basin_label = "Manifold Center"

        speaker_entries: List[Dict[str, object]] = []
        for i in range(N):
            speaker_entries.append(
                {
                    "speaker_idx": i,
                    "name": resolved_speakers[i],
                    "short_name": short_speakers[i],
                    "active": bool(active_mask[t, i]),
                    "has_spoken": bool(has_spoken[t, i]),
                    "pos": [
                        float(speaker_world[t, i, 0]),
                        float(speaker_world[t, i, 1]),
                        float(speaker_world[t, i, 2]),
                    ],
                    "surface_y": _interp_terrain_height(
                        terrain, float(speaker_world[t, i, 0]), float(speaker_world[t, i, 2])
                    ),
                    "tension": float(speaker_tensions[t, i]),
                    "quote": _clip_quote(utt_grid[t][i], max_chars=175) if utt_grid[t][i] else "",
                }
            )

        round_records.append(
            {
                "round_index": t,
                "round_id": int(resolved_rounds[t]),
                "active_count": active_counts[t],
                "spread": float(spreads[t]),
                "spread_vs_r1_pct": float((1.0 - spreads[t] / d0) * 100.0),
                "rate": float(rates[t]),
                "step_narrowing_pct": float(pct_change_step[t]),
                "speed": float(speeds[t]),
                "speed_ratio": float(speeds[t] / max(med_speed, 1e-6)) if t > 0 else 0.0,
                "curvature_deg": float(curvatures_deg[t]),
                "is_pivot": bool(pivot_flags[t]),
                "centroid_3d": [
                    float(centroid_world[t, 0]),
                    float(centroid_world[t, 1]),
                    float(centroid_world[t, 2]),
                ],
                "centroid_surface_y": _interp_terrain_height(
                    terrain, float(centroid_world[t, 0]), float(centroid_world[t, 2])
                ),
                "nearest_basin_id": nearest_basin,
                "nearest_basin_label": basin_label,
                "dissenter_idx": max_tens_idx,
                "dissenter_name": short_speakers[max_tens_idx] if max_tens_idx is not None else None,
                "driver_idx": driver_idx,
                "driver_name": short_speakers[driver_idx] if driver_idx is not None else None,
                "speakers": speaker_entries,
                "forecast": forecast_t,
            }
        )

    speaker_meta: List[Dict[str, object]] = []
    for i in range(N):
        turns_spoken = int(active_mask[:, i].sum())
        mean_tens = float(speaker_tensions[active_mask[:, i], i].mean()) if turns_spoken > 0 else 0.0
        speaker_meta.append(
            {
                "idx": i,
                "name": resolved_speakers[i],
                "short_name": short_speakers[i],
                "color": _SPEAKER_PALETTE[i % len(_SPEAKER_PALETTE)],
                "turns_spoken": turns_spoken,
                "mean_tension": mean_tens,
            }
        )

    final_fc = round_records[-1]["forecast"]
    peak_pivot_rounds = [r["round_id"] for r in round_records if r["is_pivot"]]
    max_rate_r = max(round_records[1:], key=lambda r: r["rate"]) if T > 1 else round_records[0]
    min_rate_r = min(round_records[1:], key=lambda r: r["rate"]) if T > 1 else round_records[0]

    summary = {
        "n_rounds": T,
        "n_speakers": N,
        "initial_spread": float(spreads[0]),
        "final_spread": float(spreads[-1]),
        "spread_ratio_final_to_init": float(spreads[-1] / d0),
        "target_spread": float(target_spread),
        "target_spread_ratio": float(target_spread_ratio),
        "mean_rate": float(np.mean(rates[1:])) if T > 1 else 0.0,
        "peak_convergence_round": int(max_rate_r["round_id"]),
        "peak_convergence_rate": float(max_rate_r["rate"]),
        "peak_divergence_round": int(min_rate_r["round_id"]),
        "peak_divergence_rate": float(min_rate_r["rate"]),
        "pivot_rounds": peak_pivot_rounds,
        "pca_variance_explained": var_explained,
        "final_regime": final_fc["regime"],
        "final_regime_label": final_fc["regime_label"],
        "final_regime_color": final_fc["regime_color"],
        "final_lambda2": final_fc["lambda2"],
        "final_t_cert_koopman": final_fc["t_cert_koopman"],
        "final_t_cert_conformal": final_fc["t_cert_conformal"],
        "final_projected_turns": final_fc["projected_turns_to_target"],
        "final_projected_label": final_fc["projected_turns_label"],
        "final_walk_forward_confidence": final_fc["walk_forward_confidence"],
    }

    return _sanitize_json(
        {
            "summary": summary,
            "axis_poles": axis_poles,
            "basins": basins,
            "terrain": terrain,
            "speakers": speaker_meta,
            "rounds": round_records,
        }
    )


def export_dynamics_threejs_html(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray, Dict[str, object]],
    output_path: str,
    title: str = "KLens 3D Concept Manifold & Deliberation Dynamics Explorer",
    subtitle: Optional[str] = None,
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    utterances: Optional[Dict[int, Dict[str, str]]] = None,
    calibration_traces: Optional[Sequence[np.ndarray]] = None,
    target_spread_ratio: float = 0.25,
    forecast_horizon: int = 6,
    threejs_script_src: Optional[str] = None,
    inline_threejs_path: Optional[str] = None,
    furnas: bool = False,
) -> str:
    if (isinstance(source, dict) and source.get("schema_version") == "klens.bundle.v1") or furnas:
        from klens.ui_bundle import export_furnas_html

        return export_furnas_html(source, output_path=output_path, title=title, default_lens="dynamics")

    if isinstance(source, dict) and "terrain" in source and "rounds" in source:
        payload = _sanitize_json(source)
    else:
        payload = extract_dynamics_manifold_data(
            source=source,
            speakers=speakers,
            rounds=rounds,
            utterances=utterances,
            calibration_traces=calibration_traces,
            target_spread_ratio=target_spread_ratio,
            forecast_horizon=forecast_horizon,
        )

    payload_json = json.dumps(payload, separators=(",", ":"))
    safe_title = (
        str(title)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    meta_sub = subtitle or (
        f"{payload['summary']['n_rounds']} rounds · "
        f"{payload['summary']['n_speakers']} speakers · "
        f"PCA {sum(payload['summary']['pca_variance_explained']) * 100:.0f}% var"
    )
    safe_sub = (
        str(meta_sub)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )

    if inline_threejs_path and os.path.isfile(inline_threejs_path):
        with open(inline_threejs_path, "r", encoding="utf-8") as tfh:
            three_js_code = tfh.read().replace("</script>", "<\\/script>")
        head_three_tag = f"<script>\n{three_js_code}\n</script>"
        app_script_open = "<script>\n(function() {\nconst THREE = window.THREE;"
        app_script_close = "})();\n</script>"
    elif threejs_script_src:
        head_three_tag = f'<script src="{threejs_script_src}"></script>'
        app_script_open = """<script>
(async function() {
const THREE = window.THREE || await import("https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js");"""
        app_script_close = "})();\n</script>"
    else:
        head_three_tag = """<script type="importmap">
{
  "imports": {
    "three": "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js"
  }
}
</script>"""
        app_script_open = '<script type="module">\nimport * as THREE from "three";'
        app_script_close = "</script>"

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta name="color-scheme" content="dark light" />
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%230284c7'/%3E%3Ctext x='16' y='22' text-anchor='middle' font-family='sans-serif' font-weight='800' font-size='18' fill='white'%3EK%3C/text%3E%3C/svg%3E" />
<title>{safe_title}</title>
<style>
:root {{
  color-scheme: dark;
  --bg-canvas: #060a14;
  --bg-panel: #0d1526;
  --bg-panel-elev: #131f36;
  --bg-chip: #16233d;
  --border-subtle: rgba(148, 163, 184, 0.18);
  --border-strong: rgba(148, 163, 184, 0.34);
  --text-primary: #f1f5f9;
  --text-secondary: #94a3b8;
  --text-muted: #64748b;
  --accent-cyan: #38bdf8;
  --accent-emerald: #10b981;
  --accent-amber: #f59e0b;
  --accent-coral: #f43f5e;
  --accent-violet: #a78bfa;
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 14px;
  --font-sans: "Inter", ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
}}

* {{
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}}

html, body {{
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: var(--bg-canvas);
  color: var(--text-primary);
  font-family: var(--font-sans);
  -webkit-font-smoothing: antialiased;
}}

.scroll-thin {{
  scrollbar-width: thin;
  scrollbar-color: rgba(148, 163, 184, 0.32) transparent;
}}

@supports not (scrollbar-color: auto) {{
  .scroll-thin::-webkit-scrollbar {{
    width: 6px;
    height: 6px;
  }}
  .scroll-thin::-webkit-scrollbar-thumb {{
    background: rgba(148, 163, 184, 0.32);
    border-radius: 999px;
  }}
}}

.app-shell {{
  display: grid;
  grid-template-rows: 54px 1fr 58px;
  grid-template-columns: minmax(0, 1.72fr) minmax(380px, 1fr);
  width: 100vw;
  height: 100vh;
  gap: 0;
}}

.topbar {{
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 18px;
  background: linear-gradient(180deg, #0e172a 0%, #0a1120 100%);
  border-bottom: 1px solid var(--border-subtle);
  gap: 14px;
  z-index: 20;
}}

.brand-group {{
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}}

.brand-mark {{
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: radial-gradient(circle at 30% 30%, #38bdf8, #6366f1 70%, #0f172a);
  display: grid;
  place-items: center;
  font-weight: 800;
  font-size: 13px;
  color: #fff;
  flex-shrink: 0;
  box-shadow: 0 0 18px rgba(56, 189, 248, 0.35);
}}

.title-stack {{
  min-width: 0;
}}

.title-main {{
  font-size: 14.5px;
  font-weight: 700;
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

.title-sub {{
  font-size: 11.5px;
  color: var(--text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}

.topbar-metrics {{
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}}

.pill {{
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 600;
  background: var(--bg-chip);
  border: 1px solid var(--border-subtle);
  color: var(--text-primary);
  white-space: nowrap;
}}

.pill-dot {{
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
  box-shadow: 0 0 8px currentColor;
}}

.pill-mono {{
  font-family: var(--font-mono);
  font-size: 11px;
}}

.help-trigger {{
  width: 24px;
  height: 24px;
  border-radius: 999px;
  border: 1px solid var(--border-strong);
  background: var(--bg-chip);
  color: var(--text-secondary);
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
  display: inline-grid;
  place-items: center;
  anchor-name: --help-anchor;
}}

.help-trigger:hover {{
  color: var(--text-primary);
  border-color: var(--accent-cyan);
}}

.help-trigger:focus-visible,
.ctrl-btn:focus-visible,
.toggle-chip:focus-visible {{
  outline: 2px solid var(--accent-cyan);
  outline-offset: 2px;
}}

[popover].info-popover {{
  margin: 0;
  padding: 12px 14px;
  max-width: 340px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-strong);
  background: #0f1b33;
  color: var(--text-primary);
  font-size: 12px;
  line-height: 1.5;
  box-shadow: 0 14px 36px rgba(0, 0, 0, 0.55);
  inset: auto;
  top: 58px;
  right: 18px;
}}

@supports (position-area: block-end span-inline-start) {{
  [popover].info-popover {{
    position-anchor: --help-anchor;
    position-area: block-end span-inline-start;
    margin-block-start: 8px;
    top: auto;
    right: auto;
  }}
}}

.viewport-pane {{
  position: relative;
  overflow: hidden;
  background: radial-gradient(ellipse at 50% 42%, #0e1b33 0%, #060a14 75%);
  border-right: 1px solid var(--border-subtle);
}}

#three-canvas {{
  width: 100%;
  height: 100%;
  display: block;
  touch-action: none;
}}

.overlay-layer {{
  position: absolute;
  inset: 0;
  pointer-events: none;
  overflow: hidden;
}}

.basin-tag {{
  position: absolute;
  transform: translate(-50%, -50%);
  padding: 3px 9px;
  border-radius: 999px;
  background: rgba(8, 14, 28, 0.84);
  border: 1px solid rgba(56, 189, 248, 0.42);
  color: #e2e8f0;
  font-size: 10.5px;
  font-weight: 700;
  letter-spacing: 0.02em;
  text-transform: uppercase;
  white-space: nowrap;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.45);
  backdrop-filter: blur(6px);
}}

.pole-tag {{
  position: absolute;
  transform: translate(-50%, -50%);
  padding: 2px 7px;
  border-radius: 4px;
  background: rgba(15, 23, 42, 0.72);
  border: 1px solid rgba(148, 163, 184, 0.22);
  color: #94a3b8;
  font-size: 10px;
  font-weight: 600;
  white-space: nowrap;
}}

.speaker-tag {{
  position: absolute;
  transform: translate(-50%, -100%);
  padding: 2px 6px;
  border-radius: 5px;
  background: rgba(9, 15, 29, 0.86);
  border: 1px solid rgba(148, 163, 184, 0.35);
  color: #f8fafc;
  font-size: 10px;
  font-weight: 600;
  white-space: nowrap;
  display: flex;
  align-items: center;
  gap: 4px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.45);
}}

.speaker-tag.pinned {{
  border-color: #fbbf24;
  background: rgba(30, 41, 59, 0.96);
}}

.round-badge-3d {{
  position: absolute;
  top: 14px;
  left: 16px;
  padding: 8px 12px;
  border-radius: var(--radius-md);
  background: rgba(11, 18, 34, 0.84);
  border: 1px solid var(--border-subtle);
  backdrop-filter: blur(8px);
  pointer-events: none;
  max-width: 310px;
}}

.round-badge-title {{
  font-size: 12px;
  font-weight: 700;
  color: var(--text-primary);
  display: flex;
  align-items: center;
  gap: 8px;
}}

.round-badge-sub {{
  margin-top: 3px;
  font-size: 11px;
  color: var(--text-secondary);
  line-height: 1.35;
}}

.stage-controls {{
  position: absolute;
  left: 14px;
  bottom: 12px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  z-index: 10;
  pointer-events: auto;
}}

.toggle-chip {{
  padding: 5px 10px;
  border-radius: 7px;
  border: 1px solid var(--border-subtle);
  background: rgba(13, 21, 38, 0.86);
  color: var(--text-secondary);
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
  backdrop-filter: blur(6px);
  transition: border-color 0.15s, color 0.15s, background 0.15s;
}}

.toggle-chip:hover {{
  border-color: var(--border-strong);
  color: var(--text-primary);
}}

.toggle-chip.active {{
  border-color: rgba(56, 189, 248, 0.65);
  background: rgba(14, 116, 144, 0.28);
  color: #e0f2fe;
}}

.stage-legend {{
  position: absolute;
  top: 14px;
  right: 14px;
  padding: 7px 11px;
  border-radius: var(--radius-md);
  background: rgba(11, 18, 34, 0.86);
  border: 1px solid var(--border-subtle);
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  font-size: 10.5px;
  color: var(--text-secondary);
  backdrop-filter: blur(6px);
  pointer-events: none;
  max-width: 440px;
}}

.legend-item {{
  display: inline-flex;
  align-items: center;
  gap: 5px;
}}

.legend-swatch {{
  width: 9px;
  height: 9px;
  border-radius: 50%;
  display: inline-block;
}}

.hover-tooltip {{
  position: absolute;
  z-index: 30;
  pointer-events: none;
  display: none;
  max-width: 280px;
  padding: 9px 11px;
  border-radius: var(--radius-md);
  background: rgba(9, 15, 29, 0.96);
  border: 1px solid rgba(56, 189, 248, 0.45);
  box-shadow: 0 12px 30px rgba(0, 0, 0, 0.6);
  font-size: 11.5px;
  line-height: 1.4;
}}

.hud-pane {{
  display: grid;
  grid-template-rows: auto 138px 158px minmax(0, 1fr);
  gap: 10px;
  padding: 12px 14px;
  background: #09101f;
  overflow: hidden;
}}

.hud-card {{
  background: var(--bg-panel);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  min-height: 0;
}}

.card-hdr {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
  gap: 8px;
}}

.card-title {{
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--text-secondary);
}}

.card-badge {{
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: var(--text-primary);
  padding: 1px 7px;
  border-radius: 999px;
  background: rgba(148, 163, 184, 0.14);
}}

.kpi-grid {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
}}

.kpi-box {{
  background: rgba(6, 11, 22, 0.6);
  border: 1px solid rgba(148, 163, 184, 0.12);
  border-radius: 8px;
  padding: 7px 9px;
}}

.kpi-label {{
  font-size: 10px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.03em;
}}

.kpi-val {{
  margin-top: 2px;
  font-family: var(--font-mono);
  font-size: 14px;
  font-weight: 700;
  color: var(--text-primary);
}}

.kpi-sub {{
  margin-top: 1px;
  font-size: 10px;
  color: var(--text-muted);
}}

.verdict-strip {{
  margin-top: 8px;
  padding: 7px 10px;
  border-radius: 8px;
  background: rgba(16, 185, 129, 0.1);
  border: 1px solid rgba(16, 185, 129, 0.35);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: 11.5px;
}}

.verdict-main {{
  font-weight: 700;
}}

.verdict-meta {{
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: var(--text-secondary);
  white-space: nowrap;
}}

.chart-wrap {{
  flex: 1;
  min-height: 0;
  position: relative;
}}

.chart-wrap svg {{
  width: 100%;
  height: 100%;
  display: block;
}}

.dynamics-split {{
  display: grid;
  grid-template-rows: 66px minmax(0, 1fr);
  gap: 8px;
  flex: 1;
  min-height: 0;
}}

.quote-feed {{
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding-right: 4px;
}}

.quote-item {{
  padding: 6px 8px;
  border-radius: 7px;
  background: rgba(6, 11, 22, 0.62);
  border: 1px solid rgba(148, 163, 184, 0.12);
  border-left: 3px solid var(--accent-cyan);
  font-size: 11px;
  line-height: 1.38;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s;
}}

.quote-item:hover,
.quote-item.pinned {{
  background: rgba(30, 41, 59, 0.72);
  border-color: rgba(56, 189, 248, 0.45);
}}

.quote-hdr {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 2px;
  gap: 6px;
}}

.quote-speaker {{
  font-weight: 700;
  color: var(--text-primary);
}}

.quote-tension {{
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--text-secondary);
}}

.quote-text {{
  color: #cbd5e1;
}}

.transport-bar {{
  grid-column: 1 / -1;
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 0 18px;
  background: linear-gradient(180deg, #0b1325 0%, #070d1a 100%);
  border-top: 1px solid var(--border-subtle);
  z-index: 20;
}}

.transport-btns {{
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}}

.ctrl-btn {{
  padding: 7px 12px;
  border-radius: 8px;
  border: 1px solid var(--border-strong);
  background: var(--bg-chip);
  color: var(--text-primary);
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}}

.ctrl-btn.primary {{
  background: linear-gradient(135deg, #0284c7, #2563eb);
  border-color: rgba(56, 189, 248, 0.7);
  min-width: 84px;
}}

.ctrl-btn:hover {{
  filter: brightness(1.12);
}}

.scrubber-field {{
  flex: 1;
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}}

.scrubber-label {{
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 700;
  color: var(--text-primary);
  white-space: nowrap;
  min-width: 96px;
}}

input[type="range"].round-slider {{
  --control-value: 0;
  --attr-min: 0;
  --attr-max: 1;
  --pct: 0%;
  appearance: none;
  flex: 1;
  height: 28px;
  background: transparent;
  cursor: pointer;
}}

input[type="range"].round-slider:focus-visible {{
  outline: 2px solid var(--accent-cyan);
  outline-offset: 4px;
  border-radius: 6px;
}}

input[type="range"].round-slider::-webkit-slider-runnable-track {{
  height: 6px;
  border-radius: 999px;
  background: linear-gradient(
    to right,
    var(--accent-cyan) 0%,
    var(--accent-cyan) var(--pct),
    rgba(148, 163, 184, 0.25) var(--pct),
    rgba(148, 163, 184, 0.25) 100%
  );
}}

input[type="range"].round-slider::-webkit-slider-thumb {{
  appearance: none;
  width: 18px;
  height: 18px;
  margin-top: -6px;
  border-radius: 50%;
  background: #f8fafc;
  border: 2.5px solid var(--accent-cyan);
  box-shadow: 0 0 12px rgba(56, 189, 248, 0.55);
}}

input[type="range"].round-slider::-moz-range-track {{
  height: 6px;
  border-radius: 999px;
  background: rgba(148, 163, 184, 0.25);
}}

input[type="range"].round-slider::-moz-range-progress {{
  height: 6px;
  border-radius: 999px;
  background: var(--accent-cyan);
}}

input[type="range"].round-slider::-moz-range-thumb {{
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: #f8fafc;
  border: 2.5px solid var(--accent-cyan);
  box-shadow: 0 0 12px rgba(56, 189, 248, 0.55);
}}

.scrubber-ticks {{
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--text-secondary);
  white-space: nowrap;
}}

body.is-fullscreen .topbar,
body.is-fullscreen .hud-pane {{
  display: none !important;
}}

body.is-fullscreen .app-shell {{
  display: grid !important;
  grid-template-columns: 1fr !important;
  grid-template-rows: minmax(0, 1fr) auto !important;
  height: 100dvh !important;
  width: 100vw !important;
  overflow: hidden !important;
}}

body.is-fullscreen .viewport-pane {{
  height: 100% !important;
  min-height: 0 !important;
  border-right: none !important;
  border-bottom: none !important;
}}

body.is-fullscreen .transport-bar {{
  position: static !important;
  order: unset !important;
}}

@media (max-width: 960px) {{
  html, body {{
    height: auto;
    min-height: 100dvh;
    overflow-x: hidden;
    overflow-y: auto;
  }}

  .app-shell {{
    display: flex;
    flex-direction: column;
    width: 100%;
    height: auto;
    min-height: 100dvh;
  }}

  .topbar {{
    padding: 8px 12px;
    min-height: 50px;
    gap: 8px;
  }}

  .title-main {{
    font-size: 13px;
  }}

  .title-sub {{
    font-size: 10.5px;
  }}

  #hdr-turns,
  #hdr-lambda,
  #hdr-wf {{
    display: none;
  }}

  .viewport-pane {{
    width: 100%;
    height: 54dvh;
    min-height: 350px;
    border-right: none;
    border-bottom: 1px solid var(--border-subtle);
    flex-shrink: 0;
  }}

  .stage-legend {{
    display: none;
  }}

  .round-badge-3d {{
    top: 10px;
    left: 10px;
    padding: 6px 9px;
    max-width: calc(100% - 20px);
  }}

  .stage-controls {{
    left: 8px;
    right: 8px;
    bottom: 8px;
    flex-wrap: nowrap;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    padding-bottom: 2px;
  }}

  .toggle-chip {{
    flex-shrink: 0;
    padding: 5px 9px;
    font-size: 11px;
  }}

  .transport-bar {{
    order: 2;
    position: sticky;
    top: 0;
    flex-wrap: wrap;
    padding: 8px 12px;
    gap: 8px 10px;
    z-index: 25;
  }}

  .scrubber-field {{
    order: 3;
    flex-basis: 100%;
    gap: 8px;
  }}

  .scrubber-label {{
    min-width: auto;
    font-size: 11.5px;
  }}

  .scrubber-ticks {{
    font-size: 10.5px;
  }}

  .ctrl-btn {{
    padding: 7px 10px;
    font-size: 12px;
  }}

  .hud-pane {{
    order: 3;
    display: flex;
    flex-direction: column;
    gap: 10px;
    padding: 10px 12px 24px;
    overflow: visible;
  }}

  .hud-card {{
    min-height: auto;
  }}

  #rate-chart {{
    height: 112px;
  }}

  #forecast-chart {{
    height: 130px;
  }}

  .dynamics-split {{
    grid-template-rows: 68px auto;
  }}

  .quote-feed {{
    max-height: 260px;
  }}
}}
</style>
{head_three_tag}
</head>
<body>
<div class="app-shell">
  <header class="topbar">
    <div class="brand-group">
      <div class="brand-mark">K</div>
      <div class="title-stack">
        <div class="title-main">{safe_title}</div>
        <div class="title-sub">{safe_sub}</div>
      </div>
    </div>
    <div class="topbar-metrics">
      <span id="hdr-regime" class="pill"><span class="pill-dot"></span><span id="hdr-regime-text">Analyzing</span></span>
      <span id="hdr-turns" class="pill pill-mono">—</span>
      <span id="hdr-lambda" class="pill pill-mono">|λ₂| = —</span>
      <span id="hdr-wf" class="pill pill-mono">WF Conf = —</span>
      <button type="button" class="help-trigger" popovertarget="metric-help-pop" popovertargetaction="toggle" aria-label="How to read this visualization">?</button>
      <div id="metric-help-pop" popover="hint" class="info-popover">
        <strong>Reading the 3D Concept Manifold</strong><br/>
        • <b>Potential Wells &amp; Contours</b>: sculpted topological dips where speakers settle into named concept basins; high ridges mark conceptual boundaries between ideas (toggle <b>Wells / Peaks</b> anytime).<br/>
        • <b>Glowing Ribbon</b>: room centroid trajectory — <span style="color:#10b981">green</span> = converging step, <span style="color:#f43f5e">red</span> = diverging step, <span style="color:#fbbf24">gold ring</span> = high-curvature reframing pivot.<br/>
        • <b>Translucent 3D Cone</b>: Koopman forward projection (+1..+{forecast_horizon} turns) with 90% conformal uncertainty sheath.<br/>
        • Drag to orbit, scroll to zoom, hover orbs for verbatim quotes, Space to play/pause, W to switch Wells/Peaks.
      </div>
    </div>
  </header>

  <main class="viewport-pane" id="viewport-pane">
    <canvas id="three-canvas"></canvas>
    <div class="overlay-layer" id="overlay-layer"></div>

    <div class="round-badge-3d" id="stage-round-badge">
      <div class="round-badge-title">
        <span id="stage-round-num">Round 1</span>
        <span id="stage-pivot-pill" style="display:none;padding:1px 6px;border-radius:999px;background:rgba(251,191,36,0.2);border:1px solid #fbbf24;color:#fde68a;font-size:10px;">PIVOT</span>
      </div>
      <div class="round-badge-sub" id="stage-round-sub">Loading manifold…</div>
    </div>

    <div class="stage-controls" role="toolbar" aria-label="3D view controls">
      <button type="button" class="toggle-chip" id="btn-fullscreen" aria-label="Toggle full screen">⛶ Full</button>
      <button type="button" class="toggle-chip active" data-cam="iso">3D Orbit</button>
      <button type="button" class="toggle-chip" data-cam="top">2D Top-Down</button>
      <button type="button" class="toggle-chip" data-cam="side">Side Elevation</button>
      <button type="button" class="toggle-chip" id="btn-auto-spin">Auto-Spin</button>
      <button type="button" class="toggle-chip active" id="btn-terrain-mode" title="Toggle Potential Wells (dips) vs Density Peaks">Wells</button>
      <button type="button" class="toggle-chip active" id="btn-terrain">Terrain</button>
      <button type="button" class="toggle-chip active" id="btn-tethers">Tethers</button>
      <button type="button" class="toggle-chip active" id="btn-forecast">Forecast Cone</button>
      <button type="button" class="toggle-chip active" id="btn-trails">Trails</button>
    </div>

    <div class="stage-legend">
      <span class="legend-item"><span class="legend-swatch" style="background:#10b981"></span>Converging</span>
      <span class="legend-item"><span class="legend-swatch" style="background:#f59e0b"></span>Deadlock</span>
      <span class="legend-item"><span class="legend-swatch" style="background:#f43f5e"></span>Diverging</span>
      <span class="legend-item"><span class="legend-swatch" style="background:#fbbf24;border:1px solid #fff"></span>Reframing Pivot</span>
      <span class="legend-item"><span class="legend-swatch" style="background:rgba(56,189,248,0.45);border:1px dashed #38bdf8"></span>Koopman Cone</span>
    </div>

    <div class="hover-tooltip" id="hover-tooltip"></div>
  </main>

  <aside class="hud-pane">
    <section class="hud-card">
      <div class="card-hdr">
        <span class="card-title">Live Deliberation State</span>
        <span class="card-badge" id="hud-basin-badge">Basin: —</span>
      </div>
      <div class="kpi-grid">
        <div class="kpi-box">
          <div class="kpi-label">Active Spread D(t)</div>
          <div class="kpi-val" id="kpi-spread">—</div>
          <div class="kpi-sub" id="kpi-spread-sub">vs Round 1</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">Turn Rate r(t)</div>
          <div class="kpi-val" id="kpi-rate">—</div>
          <div class="kpi-sub" id="kpi-rate-sub">ln(Dₜ₋₁ / Dₜ)</div>
        </div>
        <div class="kpi-box">
          <div class="kpi-label">Speed / Curvature</div>
          <div class="kpi-val" id="kpi-dyn">—</div>
          <div class="kpi-sub" id="kpi-dyn-sub">manifold shift</div>
        </div>
      </div>
      <div class="verdict-strip" id="verdict-strip">
        <span class="verdict-main" id="verdict-main">—</span>
        <span class="verdict-meta" id="verdict-meta">—</span>
      </div>
    </section>

    <section class="hud-card">
      <div class="card-hdr">
        <span class="card-title">Convergence / Divergence Rate r(t)</span>
        <span class="card-badge" id="rate-chart-badge">+Green / -Red</span>
      </div>
      <div class="chart-wrap" id="rate-chart"></div>
    </section>

    <section class="hud-card">
      <div class="card-hdr">
        <span class="card-title">Spread D(t) &amp; Projected Koopman Funnel</span>
        <span class="card-badge" id="forecast-chart-badge">90% Conformal Band</span>
      </div>
      <div class="chart-wrap" id="forecast-chart"></div>
    </section>

    <section class="hud-card">
      <div class="card-hdr">
        <span class="card-title">Navigation Dynamics &amp; Active Speakers</span>
        <span class="card-badge" id="quotes-badge">Click orb to pin</span>
      </div>
      <div class="dynamics-split">
        <div class="chart-wrap" id="dynamics-chart"></div>
        <div class="quote-feed scroll-thin" id="quote-feed"></div>
      </div>
    </section>
  </aside>

  <footer class="transport-bar">
    <div class="transport-btns">
      <button type="button" class="ctrl-btn primary" id="btn-play">▶ Play</button>
      <button type="button" class="ctrl-btn" id="btn-prev" aria-label="Previous round">◀ Prev</button>
      <button type="button" class="ctrl-btn" id="btn-next" aria-label="Next round">Next ▶</button>
    </div>
    <div class="scrubber-field">
      <label class="scrubber-label" for="round-slider" id="scrubber-label">Round 1 / 1</label>
      <input
        id="round-slider"
        class="round-slider"
        type="range"
        min="0"
        max="1"
        step="1"
        value="0"
        aria-label="Deliberation round"
      />
      <span class="scrubber-ticks" id="scrubber-active-info">— active</span>
    </div>
    <button type="button" class="ctrl-btn" id="btn-speed">1.0×</button>
  </footer>
</div>

{app_script_open}

const DATA = {payload_json};
const ROUNDS = DATA.rounds;
const SPEAKERS = DATA.speakers;
const BASINS = DATA.basins;
const TERRAIN = DATA.terrain;
const SUMMARY = DATA.summary;
const T = ROUNDS.length;
const N = SPEAKERS.length;

function escapeHtml(str) {{
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}}

(function ensurePopoverHintFallback() {{
  const pop = document.getElementById("metric-help-pop");
  if (!pop) return;
  if (pop.popover !== "hint") {{
    pop.popover = "auto";
  }}
}})();

const canvas = document.getElementById("three-canvas");
const viewportEl = document.getElementById("viewport-pane");
const overlayEl = document.getElementById("overlay-layer");
const hoverTooltip = document.getElementById("hover-tooltip");

const renderer = new THREE.WebGLRenderer({{
  canvas,
  antialias: true,
  alpha: false,
  preserveDrawingBuffer: true,
}});
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x060b16);
scene.fog = new THREE.FogExp2(0x060b16, 0.022);

const camera = new THREE.PerspectiveCamera(42, 1.6, 0.1, 140);

const orbit = {{
  target: new THREE.Vector3(0, 1.0, 0),
  azimuth: 0.82,
  polar: 0.80,
  distance: 13.8,
  dragging: false,
  panning: false,
  lastX: 0,
  lastY: 0,
}};

function syncCameraFromOrbit() {{
  orbit.polar = Math.max(0.06, Math.min(Math.PI * 0.48, orbit.polar));
  orbit.distance = Math.max(4.5, Math.min(28.0, orbit.distance));
  const aspectBoost = camera.aspect < 0.88 ? Math.min(1.52, 0.92 / Math.max(camera.aspect, 0.42)) : 1.0;
  const effDist = orbit.distance * aspectBoost;
  const sinP = Math.sin(orbit.polar);
  camera.position.set(
    orbit.target.x + effDist * sinP * Math.cos(orbit.azimuth),
    orbit.target.y + effDist * Math.cos(orbit.polar),
    orbit.target.z + effDist * sinP * Math.sin(orbit.azimuth)
  );
  camera.lookAt(orbit.target);
}}

const controls = {{
  target: orbit.target,
  update: syncCameraFromOrbit,
}};

const activePointers = new Map();
let lastPinchDist = null;

canvas.addEventListener("pointerdown", (e) => {{
  activePointers.set(e.pointerId, {{ x: e.clientX, y: e.clientY }});
  orbit.dragging = true;
  orbit.panning = e.button === 2 || e.shiftKey;
  orbit.lastX = e.clientX;
  orbit.lastY = e.clientY;
  lastPinchDist = null;
  try {{ canvas.setPointerCapture(e.pointerId); }} catch (_) {{}}
}});
canvas.addEventListener("pointerup", (e) => {{
  activePointers.delete(e.pointerId);
  if (activePointers.size === 0) orbit.dragging = false;
  lastPinchDist = null;
  try {{ canvas.releasePointerCapture(e.pointerId); }} catch (_) {{}}
}});
canvas.addEventListener("pointercancel", (e) => {{
  activePointers.delete(e.pointerId);
  if (activePointers.size === 0) orbit.dragging = false;
  lastPinchDist = null;
}});
canvas.addEventListener("pointermove", (e) => {{
  if (!activePointers.has(e.pointerId)) return;
  activePointers.set(e.pointerId, {{ x: e.clientX, y: e.clientY }});

  if (activePointers.size === 2) {{
    const pts = Array.from(activePointers.values());
    const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
    if (lastPinchDist !== null && dist > 10) {{
      orbit.distance *= Math.pow(lastPinchDist / dist, 0.9);
      syncCameraFromOrbit();
      renderer.render(scene, camera);
      updateProjectedLabels(state.roundFloat);
    }}
    lastPinchDist = dist;
    return;
  }}

  if (!orbit.dragging) return;
  const dx = e.clientX - orbit.lastX;
  const dy = e.clientY - orbit.lastY;
  orbit.lastX = e.clientX;
  orbit.lastY = e.clientY;
  if (orbit.panning) {{
    const panScale = orbit.distance * 0.0014;
    orbit.target.x -= dx * panScale * Math.sin(orbit.azimuth);
    orbit.target.z += dx * panScale * Math.cos(orbit.azimuth);
    orbit.target.y = Math.max(0.1, Math.min(3.5, orbit.target.y + dy * panScale));
  }} else {{
    orbit.azimuth += dx * 0.0065;
    orbit.polar -= dy * 0.0065;
  }}
  syncCameraFromOrbit();
  renderer.render(scene, camera);
  updateProjectedLabels(state.roundFloat);
}});
canvas.addEventListener("wheel", (e) => {{
  e.preventDefault();
  orbit.distance *= Math.exp(e.deltaY * 0.001);
  syncCameraFromOrbit();
  renderer.render(scene, camera);
  updateProjectedLabels(state.roundFloat);
}}, {{ passive: false }});
canvas.addEventListener("contextmenu", (e) => e.preventDefault());
syncCameraFromOrbit();

const ambient = new THREE.AmbientLight(0xbcd3f5, 0.95);
scene.add(ambient);

const hemi = new THREE.HemisphereLight(0x93c5fd, 0x0f172a, 0.9);
scene.add(hemi);

const dirKey = new THREE.DirectionalLight(0xe0f2fe, 1.55);
dirKey.position.set(10, 16, 9);
scene.add(dirKey);

const dirRim = new THREE.DirectionalLight(0x818cf8, 0.75);
dirRim.position.set(-10, 8, -11);
scene.add(dirRim);

const terrainGroup = new THREE.Group();
scene.add(terrainGroup);

const gridHelper = new THREE.GridHelper(
  TERRAIN.half_extent * 2.0,
  12,
  0x132642,
  0x0a1529
);
gridHelper.position.y = -0.02;
scene.add(gridHelper);

const borderGeo = new THREE.EdgesGeometry(
  new THREE.BoxGeometry(TERRAIN.half_extent * 2.0, 0.02, TERRAIN.half_extent * 2.0)
);
const borderLine = new THREE.LineSegments(
  borderGeo,
  new THREE.LineBasicMaterial({{ color: 0x334155, transparent: true, opacity: 0.72 }})
);
const PLATEAU_Y = Math.max(1.5, TERRAIN.max_height * 0.96);
borderLine.position.y = PLATEAU_Y;
scene.add(borderLine);

const state = {{
  roundFloat: T - 1,
  isPlaying: false,
  speedMult: 1.0,
  autoSpin: false,
  terrainMode: "wells",
  showTerrain: true,
  showTethers: true,
  showForecast: true,
  showTrails: true,
  pinnedSpeaker: null,
  hoveredSpeaker: null,
  cameraPreset: "iso",
}};

function surfaceYFromDensity(h) {{
  if (state.terrainMode === "wells") {{
    return Math.max(0.06, PLATEAU_Y - h * 0.92);
  }}
  return h;
}}

function liftPoint(posArr, surfH) {{
  const offset = posArr[1] - surfH;
  return [posArr[0], surfaceYFromDensity(surfH) + offset, posArr[2]];
}}

function clearGroup(grp) {{
  while (grp.children.length > 0) {{
    const ch = grp.children[0];
    grp.remove(ch);
    if (ch.geometry) ch.geometry.dispose();
    if (ch.material) {{
      if (Array.isArray(ch.material)) ch.material.forEach(m => m.dispose());
      else ch.material.dispose();
    }}
  }}
}}

function buildTerrain() {{
  clearGroup(terrainGroup);
  const isWells = state.terrainMode === "wells";
  borderLine.position.y = isWells ? PLATEAU_Y : -0.01;
  gridHelper.position.y = -0.02;

  const ng = TERRAIN.n_grid;
  const extent = TERRAIN.half_extent * 2.0;
  const geo = new THREE.PlaneGeometry(extent, extent, ng - 1, ng - 1);
  geo.rotateX(-Math.PI / 2);

  const pos = geo.attributes.position;
  const colors = new Float32Array(pos.count * 3);
  const lowColor = new THREE.Color(isWells ? 0x070d1c : 0x0b152a);
  const midColor = new THREE.Color(isWells ? 0x132c52 : 0x163259);
  const basinColors = BASINS.map(b => new THREE.Color(b.color));
  const tmpColor = new THREE.Color();

  for (let j = 0; j < ng; j++) {{
    for (let i = 0; i < ng; i++) {{
      const idx = j * ng + i;
      const h = TERRAIN.heights[j][i];
      pos.setY(idx, surfaceYFromDensity(h));
      const norm = Math.min(1.0, h / Math.max(TERRAIN.max_height, 0.01));
      const bId = TERRAIN.basin_map[j][i] || 0;
      const coreCol = basinColors[bId] || new THREE.Color(0x38bdf8);
      if (norm < 0.38) {{
        tmpColor.copy(lowColor).lerp(midColor, norm / 0.38);
      }} else {{
        tmpColor.copy(midColor).lerp(coreCol, ((norm - 0.38) / 0.62) * (isWells ? 0.84 : 0.72));
      }}
      colors[idx * 3] = tmpColor.r;
      colors[idx * 3 + 1] = tmpColor.g;
      colors[idx * 3 + 2] = tmpColor.b;
    }}
  }}
  geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
  geo.computeVertexNormals();

  const mat = new THREE.MeshStandardMaterial({{
    vertexColors: true,
    roughness: isWells ? 0.56 : 0.62,
    metalness: 0.16,
    transparent: true,
    opacity: isWells ? 0.60 : 0.88,
    depthWrite: !isWells,
    side: THREE.DoubleSide,
  }});
  const terrainMesh = new THREE.Mesh(geo, mat);
  terrainMesh.renderOrder = 1;
  terrainGroup.add(terrainMesh);

  const wireMat = new THREE.MeshBasicMaterial({{
    color: isWells ? 0x38bdf8 : 0x38bdf8,
    wireframe: true,
    transparent: true,
    opacity: isWells ? 0.16 : 0.09,
    depthWrite: false,
  }});
  const wireMesh = new THREE.Mesh(geo, wireMat);
  wireMesh.position.y = 0.008;
  wireMesh.renderOrder = 2;
  terrainGroup.add(wireMesh);

  TERRAIN.contours.forEach((cObj, cIdx) => {{
    if (!cObj.segments || cObj.segments.length === 0) return;
    const verts = [];
    const yLvl = surfaceYFromDensity(cObj.level) + 0.018;
    for (const seg of cObj.segments) {{
      verts.push(seg[0], yLvl, seg[1], seg[2], yLvl, seg[3]);
    }}
    const cGeo = new THREE.BufferGeometry();
    cGeo.setAttribute("position", new THREE.Float32BufferAttribute(verts, 3));
    const cMat = new THREE.LineBasicMaterial({{
      color: cIdx >= 2 ? 0x7dd3fc : 0x38bdf8,
      transparent: true,
      opacity: (isWells ? 0.34 : 0.25) + cIdx * 0.13,
    }});
    terrainGroup.add(new THREE.LineSegments(cGeo, cMat));
  }});

  BASINS.forEach((b) => {{
    const ringGeo = new THREE.RingGeometry(
      Math.max(0.28, b.radius * 0.44),
      Math.max(0.35, b.radius * 0.50),
      40
    );
    ringGeo.rotateX(-Math.PI / 2);
    const ringMat = new THREE.MeshBasicMaterial({{
      color: new THREE.Color(b.color),
      transparent: true,
      opacity: isWells ? 0.68 : 0.55,
      side: THREE.DoubleSide,
    }});
    const ring = new THREE.Mesh(ringGeo, ringMat);
    ring.position.set(b.x, surfaceYFromDensity(b.surface_y) + 0.035, b.z);
    terrainGroup.add(ring);
  }});
}}
buildTerrain();

const dynamicGroup = new THREE.Group();
scene.add(dynamicGroup);

const ribbonGroup = new THREE.Group();
const pivotGroup = new THREE.Group();
const trailsGroup = new THREE.Group();
const tethersGroup = new THREE.Group();
const forecastGroup = new THREE.Group();
const orbsGroup = new THREE.Group();
dynamicGroup.add(ribbonGroup, pivotGroup, trailsGroup, tethersGroup, forecastGroup, orbsGroup);

const speakerMeshes = [];
const speakerHalos = [];
const speakerDropLines = [];

const orbGeo = new THREE.SphereGeometry(0.19, 24, 24);
const haloGeo = new THREE.RingGeometry(0.24, 0.31, 24);
haloGeo.rotateX(-Math.PI / 2);

SPEAKERS.forEach((spk) => {{
  const col = new THREE.Color(spk.color);
  const mat = new THREE.MeshStandardMaterial({{
    color: col,
    emissive: col,
    emissiveIntensity: 0.42,
    roughness: 0.25,
    metalness: 0.2,
    transparent: true,
    opacity: 0.96,
  }});
  const mesh = new THREE.Mesh(orbGeo, mat);
  mesh.userData = {{ speakerIdx: spk.idx }};
  orbsGroup.add(mesh);
  speakerMeshes.push(mesh);

  const hMat = new THREE.MeshBasicMaterial({{
    color: col,
    transparent: true,
    opacity: 0.48,
    side: THREE.DoubleSide,
  }});
  const halo = new THREE.Mesh(haloGeo, hMat);
  orbsGroup.add(halo);
  speakerHalos.push(halo);

  const dGeo = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(0, 0, 0),
    new THREE.Vector3(0, 1, 0),
  ]);
  const dMat = new THREE.LineBasicMaterial({{
    color: col,
    transparent: true,
    opacity: 0.38,
  }});
  const dLine = new THREE.Line(dGeo, dMat);
  orbsGroup.add(dLine);
  speakerDropLines.push(dLine);
}});

const centroidOrb = new THREE.Mesh(
  new THREE.OctahedronGeometry(0.26, 1),
  new THREE.MeshStandardMaterial({{
    color: 0xffffff,
    emissive: 0x38bdf8,
    emissiveIntensity: 0.85,
    roughness: 0.15,
    metalness: 0.3,
  }})
);
orbsGroup.add(centroidOrb);

const centroidAura = new THREE.Mesh(
  new THREE.RingGeometry(0.32, 0.43, 32),
  new THREE.MeshBasicMaterial({{
    color: 0x38bdf8,
    transparent: true,
    opacity: 0.72,
    side: THREE.DoubleSide,
  }})
);
centroidAura.rotation.x = -Math.PI / 2;
orbsGroup.add(centroidAura);

function rateToColor(rate) {{
  if (rate >= 0.015) return new THREE.Color(0x10b981);
  if (rate <= -0.015) return new THREE.Color(0xf43f5e);
  return new THREE.Color(0xf59e0b);
}}

function lerpVec3(a, b, f) {{
  return new THREE.Vector3(
    a[0] + (b[0] - a[0]) * f,
    a[1] + (b[1] - a[1]) * f,
    a[2] + (b[2] - a[2]) * f
  );
}}

function sampleCentroidPoints(tFloat) {{
  const maxIdx = Math.min(T - 1, Math.floor(tFloat));
  const frac = Math.max(0, Math.min(1, tFloat - maxIdx));
  const pts = [];
  for (let i = 0; i <= maxIdx; i++) {{
    const c = liftPoint(ROUNDS[i].centroid_3d, ROUNDS[i].centroid_surface_y);
    pts.push(new THREE.Vector3(c[0], c[1], c[2]));
  }}
  if (frac > 0.001 && maxIdx + 1 < T) {{
    const c0 = liftPoint(ROUNDS[maxIdx].centroid_3d, ROUNDS[maxIdx].centroid_surface_y);
    const c1 = liftPoint(ROUNDS[maxIdx + 1].centroid_3d, ROUNDS[maxIdx + 1].centroid_surface_y);
    pts.push(lerpVec3(c0, c1, frac));
  }}
  return pts;
}}

function rebuildSceneForRound(tFloat) {{
  const clamped = Math.max(0, Math.min(T - 1, tFloat));
  const idx0 = Math.floor(clamped);
  const idx1 = Math.min(T - 1, idx0 + 1);
  const frac = clamped - idx0;
  const rCurr = ROUNDS[Math.round(clamped)];
  const rBase = ROUNDS[idx0];
  const rNext = ROUNDS[idx1];

  terrainGroup.visible = state.showTerrain;
  tethersGroup.visible = state.showTethers;
  forecastGroup.visible = state.showForecast;
  trailsGroup.visible = state.showTrails;

  clearGroup(ribbonGroup);
  clearGroup(pivotGroup);
  clearGroup(trailsGroup);
  clearGroup(tethersGroup);
  clearGroup(forecastGroup);

  const cBaseLifted = liftPoint(rBase.centroid_3d, rBase.centroid_surface_y);
  const cNextLifted = liftPoint(rNext.centroid_3d, rNext.centroid_surface_y);
  const cPos = lerpVec3(cBaseLifted, cNextLifted, frac);
  centroidOrb.position.copy(cPos);
  const surfY =
    surfaceYFromDensity(rBase.centroid_surface_y) +
    (surfaceYFromDensity(rNext.centroid_surface_y) - surfaceYFromDensity(rBase.centroid_surface_y)) * frac;
  centroidAura.position.set(cPos.x, surfY + 0.05, cPos.z);

  const fc = rCurr.forecast;
  const regColor = new THREE.Color(fc.regime_color || "#38bdf8");
  centroidOrb.material.emissive.copy(regColor);
  centroidAura.material.color.copy(regColor);

  const pathPts = sampleCentroidPoints(clamped);
  const longHorizonStride = T > 20 ? Math.max(2, Math.round(T / 14)) : 1;
  const tubeRadius = T > 24 ? 0.052 : 0.075;
  if (pathPts.length >= 2) {{
    for (let s = 0; s < pathPts.length - 1; s++) {{
      const pA = pathPts[s];
      const pB = pathPts[s + 1];
      if (pA.distanceTo(pB) < 1e-4) continue;
      const segRound = Math.min(T - 1, s + 1);
      const segCol = rateToColor(ROUNDS[segRound].rate);
      const segCurve = new THREE.LineCurve3(pA, pB);
      const tubeGeo = new THREE.TubeGeometry(segCurve, 6, tubeRadius, 10, false);
      const tubeMat = new THREE.MeshStandardMaterial({{
        color: segCol,
        emissive: segCol,
        emissiveIntensity: 0.55,
        roughness: 0.3,
        metalness: 0.2,
      }});
      ribbonGroup.add(new THREE.Mesh(tubeGeo, tubeMat));

      const dir = new THREE.Vector3().subVectors(pB, pA);
      const len = dir.length();
      if (len > 0.28 && (s % longHorizonStride === 0 || s === pathPts.length - 2)) {{
        const cone = new THREE.Mesh(
          new THREE.ConeGeometry(T > 24 ? 0.10 : 0.13, T > 24 ? 0.22 : 0.28, 12),
          new THREE.MeshStandardMaterial({{
            color: segCol,
            emissive: segCol,
            emissiveIntensity: 0.65,
          }})
        );
        const mid = new THREE.Vector3().lerpVectors(pA, pB, 0.64);
        cone.position.copy(mid);
        cone.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
        ribbonGroup.add(cone);
      }}
    }}
  }}

  for (let t = 0; t <= idx0; t++) {{
    const rt = ROUNDS[t];
    const cl = liftPoint(rt.centroid_3d, rt.centroid_surface_y);
    const cp = new THREE.Vector3(cl[0], cl[1], cl[2]);
    if (t === 0 || t === idx0 || rt.is_pivot || t % longHorizonStride === 0) {{
      const bead = new THREE.Mesh(
        new THREE.SphereGeometry(t === 0 ? 0.13 : T > 24 ? 0.07 : 0.095, 14, 14),
        new THREE.MeshStandardMaterial({{
          color: t === 0 ? 0x38bdf8 : 0xf8fafc,
          emissive: t === 0 ? 0x0284c7 : 0x64748b,
          emissiveIntensity: 0.5,
        }})
      );
      bead.position.copy(cp);
      ribbonGroup.add(bead);
    }}

    if (rt.is_pivot) {{
      const torus = new THREE.Mesh(
        new THREE.TorusGeometry(0.42, 0.045, 12, 32),
        new THREE.MeshStandardMaterial({{
          color: 0xfbbf24,
          emissive: 0xf59e0b,
          emissiveIntensity: 0.9,
        }})
      );
      torus.rotation.x = Math.PI / 2;
      torus.position.set(cp.x, cp.y, cp.z);
      pivotGroup.add(torus);
    }}
  }}

  for (let i = 0; i < N; i++) {{
    const s0 = rBase.speakers[i];
    const s1 = rNext.speakers[i];
    const visible = s0.has_spoken || (frac > 0.1 && s1.has_spoken);
    const activeNow = frac < 0.5 ? s0.active : s1.active;
    const mesh = speakerMeshes[i];
    const halo = speakerHalos[i];
    const dLine = speakerDropLines[i];

    mesh.visible = visible;
    halo.visible = visible && activeNow;
    dLine.visible = visible;
    if (!visible) continue;

    const p0L = liftPoint(s0.pos, s0.surface_y);
    const p1L = liftPoint(s1.pos, s1.surface_y);
    const pNow = lerpVec3(p0L, p1L, frac);
    const syNow =
      surfaceYFromDensity(s0.surface_y) +
      (surfaceYFromDensity(s1.surface_y) - surfaceYFromDensity(s0.surface_y)) * frac;
    mesh.position.copy(pNow);
    halo.position.set(pNow.x, syNow + 0.035, pNow.z);

    const isFocused = state.pinnedSpeaker === i || state.hoveredSpeaker === i;
    const isDissenter = rCurr.dissenter_idx === i;
    const scale = isFocused ? 1.48 : activeNow ? (isDissenter ? 1.24 : 1.05) : 0.65;
    mesh.scale.setScalar(scale);
    mesh.material.opacity = activeNow ? 0.98 : 0.34;
    mesh.material.emissiveIntensity = isFocused ? 1.05 : activeNow ? 0.48 : 0.12;

    const posAttr = dLine.geometry.attributes.position;
    posAttr.setXYZ(0, pNow.x, syNow + 0.02, pNow.z);
    posAttr.setXYZ(1, pNow.x, pNow.y - 0.16, pNow.z);
    posAttr.needsUpdate = true;
    dLine.material.opacity = activeNow ? 0.42 : 0.15;

    if (state.showTethers && activeNow) {{
      const tGeo = new THREE.BufferGeometry().setFromPoints([cPos, pNow]);
      const tMat = new THREE.LineBasicMaterial({{
        color: isDissenter ? 0xfb7185 : new THREE.Color(SPEAKERS[i].color),
        transparent: true,
        opacity: isFocused ? 0.95 : isDissenter ? 0.72 : 0.32,
      }});
      tethersGroup.add(new THREE.Line(tGeo, tMat));
    }}

    if (state.showTrails && idx0 >= 1) {{
      const trailPts = [];
      for (let t = 0; t <= idx0; t++) {{
        if (ROUNDS[t].speakers[i].has_spoken) {{
          const spT = ROUNDS[t].speakers[i];
          const tp = liftPoint(spT.pos, spT.surface_y);
          trailPts.push(new THREE.Vector3(tp[0], tp[1], tp[2]));
        }}
      }}
      if (frac > 0.01 && s1.has_spoken) {{
        trailPts.push(pNow.clone());
      }}
      if (trailPts.length >= 2) {{
        const trGeo = new THREE.BufferGeometry().setFromPoints(trailPts);
        const trMat = new THREE.LineBasicMaterial({{
          color: new THREE.Color(SPEAKERS[i].color),
          transparent: true,
          opacity: isFocused ? 0.88 : N > 10 ? 0.22 : 0.42,
        }});
        trailsGroup.add(new THREE.Line(trGeo, trMat));
      }}
    }}
  }}

  if (state.showForecast && fc.forecast_centroid_3d && fc.forecast_centroid_3d.length >= 2) {{
    const fPts = [cPos.clone()];
    fc.forecast_centroid_3d.forEach((p, fIdx) => {{
      const fh = fc.forecast_surface_y ? fc.forecast_surface_y[fIdx] : 0;
      const lp = fc.forecast_surface_y ? liftPoint(p, fh) : p;
      fPts.push(new THREE.Vector3(lp[0], lp[1], lp[2]));
    }});

    const spineGeo = new THREE.BufferGeometry().setFromPoints(fPts);
    const spineMat = new THREE.LineDashedMaterial({{
      color: regColor,
      dashSize: 0.24,
      gapSize: 0.14,
      transparent: true,
      opacity: 0.92,
    }});
    const spine = new THREE.Line(spineGeo, spineMat);
    spine.computeLineDistances();
    forecastGroup.add(spine);

    const rStart = Math.max(0.28, Math.min(1.65, 0.92));
    for (let k = 0; k < fPts.length - 1; k++) {{
      const pA = fPts[k];
      const pB = fPts[k + 1];
      const segVec = new THREE.Vector3().subVectors(pB, pA);
      const segLen = segVec.length();
      if (segLen < 0.02) continue;

      const radA = k === 0 ? rStart : fc.forecast_radius_3d[k - 1];
      const radB = fc.forecast_radius_3d[k];
      const cylGeo = new THREE.CylinderGeometry(radB * 0.55, radA * 0.55, segLen, 20, 1, true);
      const cylMat = new THREE.MeshStandardMaterial({{
        color: regColor,
        emissive: regColor,
        emissiveIntensity: 0.35,
        transparent: true,
        opacity: Math.max(0.11, 0.28 - k * 0.03),
        side: THREE.DoubleSide,
        depthWrite: false,
      }});
      const cyl = new THREE.Mesh(cylGeo, cylMat);
      cyl.position.copy(pA).add(pB).multiplyScalar(0.5);
      cyl.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), segVec.clone().normalize());
      forecastGroup.add(cyl);

      const outerGeo = new THREE.CylinderGeometry(radB * 0.78, radA * 0.78, segLen, 16, 1, true);
      const outerMat = new THREE.MeshBasicMaterial({{
        color: regColor,
        wireframe: true,
        transparent: true,
        opacity: Math.max(0.06, 0.16 - k * 0.015),
        depthWrite: false,
      }});
      const outerCyl = new THREE.Mesh(outerGeo, outerMat);
      outerCyl.position.copy(cyl.position);
      outerCyl.quaternion.copy(cyl.quaternion);
      forecastGroup.add(outerCyl);
    }}

    const endPt = fPts[fPts.length - 1];
    const targetMarker = new THREE.Mesh(
      new THREE.TorusGeometry(Math.max(0.20, fc.forecast_radius_3d[fc.forecast_radius_3d.length - 1] * 0.55), 0.03, 10, 28),
      new THREE.MeshBasicMaterial({{ color: regColor, transparent: true, opacity: 0.85 }})
    );
    targetMarker.rotation.x = Math.PI / 2;
    targetMarker.position.copy(endPt);
    forecastGroup.add(targetMarker);
  }}
}}

function projectToScreen(vec3) {{
  const v = vec3.clone().project(camera);
  if (v.z > 1.0) return null;
  const w = viewportEl.clientWidth;
  const h = viewportEl.clientHeight;
  return {{
    x: (v.x * 0.5 + 0.5) * w,
    y: (-v.y * 0.5 + 0.5) * h,
  }};
}}

function updateProjectedLabels(tFloat) {{
  overlayEl.innerHTML = "";
  const w = viewportEl.clientWidth;
  const h = viewportEl.clientHeight;
  const placed = [];

  function tryPlace(x, y, bw, bh) {{
    let cx = Math.max(bw * 0.5 + 8, Math.min(w - bw * 0.5 - 8, x));
    let cy = Math.max(bh * 0.5 + 64, Math.min(h - bh * 0.5 - 56, y));
    for (let attempt = 0; attempt < 6; attempt++) {{
      let clash = false;
      for (const box of placed) {{
        if (Math.abs(cx - box.x) < (bw + box.w) * 0.5 + 4 && Math.abs(cy - box.y) < (bh + box.h) * 0.5 + 3) {{
          clash = true;
          cy -= (bh + 5);
          break;
        }}
      }}
      if (!clash) break;
    }}
    placed.push({{ x: cx, y: cy, w: bw, h: bh }});
    return {{ x: cx, y: cy }};
  }}

  const e = TERRAIN.half_extent + 0.35;
  const poleY = state.terrainMode === "wells" ? PLATEAU_Y + 0.12 : 0.15;
  const poleSpecs = [
    {{ text: `← ${{DATA.axis_poles.x_neg}}`, pos: new THREE.Vector3(-e, poleY, 0) }},
    {{ text: `${{DATA.axis_poles.x_pos}} →`, pos: new THREE.Vector3(e, poleY, 0) }},
    {{ text: `↑ ${{DATA.axis_poles.z_neg}}`, pos: new THREE.Vector3(0, poleY, -e) }},
    {{ text: `↓ ${{DATA.axis_poles.z_pos}}`, pos: new THREE.Vector3(0, poleY, e) }},
  ];
  poleSpecs.forEach((p) => {{
    const sc = projectToScreen(p.pos);
    if (!sc || sc.x < 48 || sc.x > w - 48 || sc.y < 64 || sc.y > h - 56) return;
    const el = document.createElement("div");
    el.className = "pole-tag";
    el.textContent = p.text;
    el.style.left = `${{sc.x}}px`;
    el.style.top = `${{sc.y}}px`;
    overlayEl.appendChild(el);
  }});

  BASINS.forEach((b) => {{
    const bSurf = surfaceYFromDensity(b.surface_y);
    const bLabelY = state.terrainMode === "wells"
      ? Math.max(bSurf + 0.92, PLATEAU_Y * 0.72)
      : bSurf + 0.95;
    const sc = projectToScreen(new THREE.Vector3(b.x, bLabelY, b.z));
    if (!sc) return;
    const estW = Math.min(185, b.label.length * 7.0 + 22);
    const pos = tryPlace(sc.x, sc.y, estW, 22);
    const el = document.createElement("div");
    el.className = "basin-tag";
    el.style.borderColor = b.color;
    el.textContent = b.label;
    el.style.left = `${{pos.x}}px`;
    el.style.top = `${{pos.y}}px`;
    overlayEl.appendChild(el);
  }});

  const rIdx = Math.round(Math.max(0, Math.min(T - 1, tFloat)));
  const rObj = ROUNDS[rIdx];
  const activeSpeakers = rObj.speakers.filter(s => s.active);
  let labeled = activeSpeakers;
  if (activeSpeakers.length > 6) {{
    const ranked = [...activeSpeakers].sort((a, b) => b.tension - a.tension);
    const keepIds = new Set(ranked.slice(0, 5).map(s => s.speaker_idx));
    if (rObj.driver_idx !== null && rObj.driver_idx !== undefined) keepIds.add(rObj.driver_idx);
    if (state.pinnedSpeaker !== null) keepIds.add(state.pinnedSpeaker);
    if (state.hoveredSpeaker !== null) keepIds.add(state.hoveredSpeaker);
    labeled = activeSpeakers.filter(s => keepIds.has(s.speaker_idx));
  }}

  labeled.forEach((s) => {{
    const meshPos = speakerMeshes[s.speaker_idx].position;
    const sc = projectToScreen(new THREE.Vector3(meshPos.x, meshPos.y + 0.34, meshPos.z));
    if (!sc) return;
    const estW = Math.min(130, s.short_name.length * 6.5 + 24);
    const pos = tryPlace(sc.x, sc.y, estW, 19);
    const el = document.createElement("div");
    el.className = "speaker-tag" + (state.pinnedSpeaker === s.speaker_idx ? " pinned" : "");
    const dot = `<span style="width:6px;height:6px;border-radius:50%;background:${{SPEAKERS[s.speaker_idx].color}};display:inline-block"></span>`;
    el.innerHTML = `${{dot}}<span>${{escapeHtml(s.short_name)}}</span>`;
    el.style.left = `${{pos.x}}px`;
    el.style.top = `${{pos.y}}px`;
    overlayEl.appendChild(el);
  }});
}}

function renderRateChart(activeIdx) {{
  const host = document.getElementById("rate-chart");
  const W = Math.max(300, host.clientWidth || 360);
  const H = Math.max(88, host.clientHeight || 96);
  const pad = {{ l: 38, r: 14, t: 12, b: 22 }};
  const pw = W - pad.l - pad.r;
  const ph = H - pad.t - pad.b;

  const vals = ROUNDS.map(r => r.rate);
  const maxAbs = Math.max(0.06, ...vals.map(v => Math.abs(v))) * 1.18;
  const yZero = pad.t + ph * 0.5;
  const yScale = (ph * 0.45) / maxAbs;
  const barW = Math.max(2.2, Math.min(28, (pw / Math.max(T, 1)) * 0.62));
  const tickStep = Math.max(1, Math.ceil(T / 9));

  let bars = "";
  ROUNDS.forEach((r, idx) => {{
    const cx = pad.l + ((idx + 0.5) / T) * pw;
    const v = r.rate;
    const bh = Math.abs(v) * yScale;
    const by = v >= 0 ? yZero - bh : yZero;
    const col = idx === 0 ? "#475569" : v >= 0.008 ? "#10b981" : v <= -0.008 ? "#f43f5e" : "#f59e0b";
    const op = idx <= activeIdx ? 0.92 : 0.24;
    bars += `<rect x="${{(cx - barW * 0.5).toFixed(1)}}" y="${{by.toFixed(1)}}" width="${{barW.toFixed(1)}}" height="${{Math.max(2, bh).toFixed(1)}}" rx="${{barW > 5 ? 2.5 : 1}}" fill="${{col}}" opacity="${{op}}"/>`;
    if (idx === activeIdx) {{
      bars += `<line x1="${{cx.toFixed(1)}}" y1="${{pad.t}}" x2="${{cx.toFixed(1)}}" y2="${{H - pad.b}}" stroke="#38bdf8" stroke-width="1.3" stroke-dasharray="3 2"/>`;
    }}
    const showTick = idx === 0 || idx === T - 1 || (idx % tickStep === 0 && (T - 1 - idx) >= Math.ceil(tickStep * 0.55));
    if (showTick) {{
      bars += `<text x="${{cx.toFixed(1)}}" y="${{H - 6}}" text-anchor="middle" fill="${{idx === activeIdx ? '#f8fafc' : '#64748b'}}" font-size="9.5" font-family="monospace">R${{r.round_id}}</text>`;
    }}
  }});

  const fc = ROUNDS[activeIdx].forecast;
  let koopLine = "";
  if (fc.koopman_rate !== null && fc.koopman_rate !== undefined && Math.abs(fc.koopman_rate) <= maxAbs) {{
    const ky = yZero - fc.koopman_rate * yScale;
    koopLine = `<line x1="${{pad.l}}" y1="${{ky.toFixed(1)}}" x2="${{W - pad.r}}" y2="${{ky.toFixed(1)}}" stroke="#a78bfa" stroke-width="1.2" stroke-dasharray="4 3"/>`;
  }}

  host.innerHTML = `<svg viewBox="0 0 ${{W}} ${{H}}">
    <line x1="${{pad.l}}" y1="${{yZero.toFixed(1)}}" x2="${{W - pad.r}}" y2="${{yZero.toFixed(1)}}" stroke="rgba(148,163,184,0.35)" stroke-width="1"/>
    <text x="${{pad.l - 5}}" y="${{pad.t + 8}}" text-anchor="end" fill="#10b981" font-size="9" font-family="monospace">+${{(maxAbs * 100).toFixed(0)}}%</text>
    <text x="${{pad.l - 5}}" y="${{yZero + 3}}" text-anchor="end" fill="#64748b" font-size="9" font-family="monospace">0</text>
    <text x="${{pad.l - 5}}" y="${{H - pad.b}}" text-anchor="end" fill="#f43f5e" font-size="9" font-family="monospace">-${{(maxAbs * 100).toFixed(0)}}%</text>
    ${{koopLine}}
    ${{bars}}
  </svg>`;
}}

function renderForecastChart(activeIdx) {{
  const host = document.getElementById("forecast-chart");
  const W = Math.max(300, host.clientWidth || 360);
  const H = Math.max(106, host.clientHeight || 116);
  const pad = {{ l: 38, r: 14, t: 12, b: 22 }};
  const pw = W - pad.l - pad.r;
  const ph = H - pad.t - pad.b;

  const fc = ROUNDS[activeIdx].forecast;
  const hSteps = fc.forecast_steps ? fc.forecast_steps.length : 0;
  const totalX = Math.max(T - 1 + hSteps, 2);

  const allVals = ROUNDS.map(r => r.spread).concat(fc.forecast_upper || [], [SUMMARY.target_spread]);
  const yMax = Math.max(0.15, ...allVals) * 1.12;
  const xMap = (x) => pad.l + (x / totalX) * pw;
  const yMap = (y) => pad.t + ph * (1.0 - Math.max(0, Math.min(yMax, y)) / yMax);

  const targetY = yMap(SUMMARY.target_spread);
  const fullObsPts = ROUNDS.map((r, i) => `${{xMap(i).toFixed(1)}},${{yMap(r.spread).toFixed(1)}}`).join(" ");
  const seenObsPts = ROUNDS.slice(0, activeIdx + 1).map((r, i) => `${{xMap(i).toFixed(1)}},${{yMap(r.spread).toFixed(1)}}`).join(" ");

  let fanSvg = "";
  if (hSteps > 0) {{
    const x0 = xMap(activeIdx);
    const y0 = yMap(ROUNDS[activeIdx].spread);
    const upperPts = [`${{x0.toFixed(1)}},${{y0.toFixed(1)}}`];
    const lowerPts = [`${{x0.toFixed(1)}},${{y0.toFixed(1)}}`];
    const midPts = [`${{x0.toFixed(1)}},${{y0.toFixed(1)}}`];
    for (let k = 0; k < hSteps; k++) {{
      const px = xMap(activeIdx + k + 1).toFixed(1);
      upperPts.push(`${{px}},${{yMap(fc.forecast_upper[k]).toFixed(1)}}`);
      lowerPts.push(`${{px}},${{yMap(fc.forecast_lower[k]).toFixed(1)}}`);
      midPts.push(`${{px}},${{yMap(fc.forecast_spread[k]).toFixed(1)}}`);
    }}
    const poly = upperPts.concat(lowerPts.reverse()).join(" ");
    const col = fc.regime_color || "#38bdf8";
    fanSvg = `
      <polygon points="${{poly}}" fill="${{col}}" opacity="0.18"/>
      <polyline points="${{midPts.join(" ")}}" fill="none" stroke="${{col}}" stroke-width="2.2" stroke-dasharray="5 3"/>
    `;
  }}

  const curX = xMap(activeIdx);
  const curY = yMap(ROUNDS[activeIdx].spread);

  host.innerHTML = `<svg viewBox="0 0 ${{W}} ${{H}}">
    <rect x="${{pad.l}}" y="${{targetY.toFixed(1)}}" width="${{pw}}" height="${{(H - pad.b - targetY).toFixed(1)}}" fill="rgba(16,185,129,0.08)"/>
    <line x1="${{pad.l}}" y1="${{targetY.toFixed(1)}}" x2="${{W - pad.r}}" y2="${{targetY.toFixed(1)}}" stroke="#10b981" stroke-width="1" stroke-dasharray="3 3" opacity="0.7"/>
    <text x="${{W - pad.r - 2}}" y="${{(targetY - 3).toFixed(1)}}" text-anchor="end" fill="#34d399" font-size="8.8" font-family="monospace">Consensus Target (${{SUMMARY.target_spread.toFixed(2)}})</text>
    <text x="${{pad.l - 5}}" y="${{pad.t + 8}}" text-anchor="end" fill="#64748b" font-size="9" font-family="monospace">${{yMax.toFixed(2)}}</text>
    <text x="${{pad.l - 5}}" y="${{H - pad.b}}" text-anchor="end" fill="#64748b" font-size="9" font-family="monospace">0.0</text>
    <polyline points="${{fullObsPts}}" fill="none" stroke="rgba(148,163,184,0.28)" stroke-width="1.5"/>
    ${{fanSvg}}
    <polyline points="${{seenObsPts}}" fill="none" stroke="#f8fafc" stroke-width="2.2"/>
    <line x1="${{curX.toFixed(1)}}" y1="${{pad.t}}" x2="${{curX.toFixed(1)}}" y2="${{H - pad.b}}" stroke="#38bdf8" stroke-width="1.2" stroke-dasharray="3 2"/>
    <circle cx="${{curX.toFixed(1)}}" cy="${{curY.toFixed(1)}}" r="4" fill="#38bdf8" stroke="#0f172a" stroke-width="1.5"/>
    <text x="${{pad.l}}" y="${{H - 6}}" fill="#64748b" font-size="9" font-family="monospace">R${{ROUNDS[0].round_id}}</text>
    <text x="${{xMap(T - 1).toFixed(1)}}" y="${{H - 6}}" text-anchor="middle" fill="#94a3b8" font-size="9" font-family="monospace">R${{ROUNDS[T - 1].round_id}}</text>
    <text x="${{W - pad.r}}" y="${{H - 6}}" text-anchor="end" fill="${{fc.regime_color || '#38bdf8'}}" font-size="9" font-family="monospace">+${{hSteps}}t</text>
  </svg>`;
}}

function renderDynamicsChart(activeIdx) {{
  const host = document.getElementById("dynamics-chart");
  const W = Math.max(300, host.clientWidth || 360);
  const H = Math.max(58, host.clientHeight || 64);
  const pad = {{ l: 38, r: 12, t: 10, b: 16 }};
  const pw = W - pad.l - pad.r;
  const ph = H - pad.t - pad.b;

  const maxSpeed = Math.max(0.05, ...ROUNDS.map(r => r.speed)) * 1.15;
  const xMap = (i) => pad.l + (i / Math.max(T - 1, 1)) * pw;
  const ySpd = (v) => pad.t + ph * (1 - v / maxSpeed);
  const yCurv = (deg) => pad.t + ph * (1 - Math.min(180, deg) / 180);

  const spdPts = ROUNDS.map((r, i) => `${{xMap(i).toFixed(1)}},${{ySpd(r.speed).toFixed(1)}}`).join(" ");
  const curvPts = ROUNDS.map((r, i) => `${{xMap(i).toFixed(1)}},${{yCurv(r.curvature_deg).toFixed(1)}}`).join(" ");

  let pivots = "";
  ROUNDS.forEach((r, i) => {{
    if (r.is_pivot) {{
      pivots += `<circle cx="${{xMap(i).toFixed(1)}}" cy="${{yCurv(r.curvature_deg).toFixed(1)}}" r="3.6" fill="#fbbf24" stroke="#0f172a" stroke-width="1"/>`;
    }}
  }});

  const curX = xMap(activeIdx);
  host.innerHTML = `<svg viewBox="0 0 ${{W}} ${{H}}">
    <polyline points="${{spdPts}}" fill="none" stroke="#38bdf8" stroke-width="1.8" opacity="0.85"/>
    <polyline points="${{curvPts}}" fill="none" stroke="#fbbf24" stroke-width="1.5" stroke-dasharray="3 2" opacity="0.88"/>
    ${{pivots}}
    <line x1="${{curX.toFixed(1)}}" y1="${{pad.t}}" x2="${{curX.toFixed(1)}}" y2="${{H - pad.b}}" stroke="#f8fafc" stroke-width="1.1" stroke-dasharray="2 2"/>
    <text x="${{pad.l + 2}}" y="${{pad.t + 8}}" fill="#38bdf8" font-size="8.5" font-family="monospace">Speed</text>
    <text x="${{pad.l + 44}}" y="${{pad.t + 8}}" fill="#fbbf24" font-size="8.5" font-family="monospace">Turning Angle θ</text>
    <text x="${{pad.l - 5}}" y="${{pad.t + 8}}" text-anchor="end" fill="#64748b" font-size="8.5" font-family="monospace">180°</text>
    <text x="${{pad.l - 5}}" y="${{H - pad.b}}" text-anchor="end" fill="#64748b" font-size="8.5" font-family="monospace">0°</text>
  </svg>`;
}}

function renderQuoteFeed(activeIdx) {{
  const feed = document.getElementById("quote-feed");
  const rObj = ROUNDS[activeIdx];
  const activeSpeakers = rObj.speakers
    .filter(s => s.active)
    .sort((a, b) => b.tension - a.tension);

  feed.innerHTML = "";
  if (activeSpeakers.length === 0) {{
    feed.innerHTML = `<div style="color:#64748b;font-size:11px;padding:6px;">No active utterances recorded in Round ${{rObj.round_id}}.</div>`;
    return;
  }}

  activeSpeakers.forEach((s) => {{
    const div = document.createElement("div");
    div.className = "quote-item" + (state.pinnedSpeaker === s.speaker_idx ? " pinned" : "");
    div.style.borderLeftColor = SPEAKERS[s.speaker_idx].color;
    const roleTag = rObj.dissenter_idx === s.speaker_idx
      ? " · max tension"
      : rObj.driver_idx === s.speaker_idx
      ? " · pivot pull"
      : "";
    div.innerHTML = `
      <div class="quote-hdr">
        <span class="quote-speaker">${{escapeHtml(s.name)}}</span>
        <span class="quote-tension">pull ${{s.tension.toFixed(2)}}${{roleTag}}</span>
      </div>
      <div class="quote-text">${{s.quote ? `"${{escapeHtml(s.quote)}}"` : "(embedding state only)"}}</div>
    `;
    div.addEventListener("click", () => {{
      state.pinnedSpeaker = state.pinnedSpeaker === s.speaker_idx ? null : s.speaker_idx;
      applyRound(state.roundFloat);
    }});
    feed.appendChild(div);
  }});
}}

function updateHUD(tFloat) {{
  const idx = Math.round(Math.max(0, Math.min(T - 1, tFloat)));
  const rObj = ROUNDS[idx];
  const fc = rObj.forecast;
  const regCol = fc.regime_color || "#38bdf8";

  const hdrRegime = document.getElementById("hdr-regime");
  hdrRegime.style.color = regCol;
  hdrRegime.style.borderColor = regCol;
  document.getElementById("hdr-regime-text").textContent = fc.regime_label;

  document.getElementById("hdr-turns").textContent = fc.projected_turns_label;
  document.getElementById("hdr-lambda").textContent =
    fc.lambda2 !== null && fc.lambda2 !== undefined ? `|λ₂| = ${{fc.lambda2.toFixed(3)}}` : "|λ₂| = warmup";
  document.getElementById("hdr-wf").textContent =
    fc.walk_forward_confidence !== null && fc.walk_forward_confidence !== undefined
      ? `WF Conf = ${{(fc.walk_forward_confidence * 100).toFixed(0)}}%`
      : "WF Conf = n/a";

  document.getElementById("stage-round-num").textContent = `Round ${{rObj.round_id}} of ${{ROUNDS[T - 1].round_id}}`;
  document.getElementById("stage-pivot-pill").style.display = rObj.is_pivot ? "inline-block" : "none";
  const driverTxt = rObj.driver_name ? ` · Pulled by ${{rObj.driver_name}}` : "";
  document.getElementById("stage-round-sub").textContent =
    `Basin: ${{rObj.nearest_basin_label}}${{driverTxt}} · ${{rObj.active_count}} active`;

  document.getElementById("hud-basin-badge").textContent = rObj.nearest_basin_label;
  document.getElementById("kpi-spread").textContent = rObj.spread.toFixed(3);
  const deltaPct = rObj.spread_vs_r1_pct;
  document.getElementById("kpi-spread-sub").textContent =
    idx === 0 ? "opening baseline" : `${{deltaPct >= 0 ? "-" : "+"}}${{Math.abs(deltaPct).toFixed(1)}}% vs R1`;

  const rateEl = document.getElementById("kpi-rate");
  if (idx === 0) {{
    rateEl.textContent = "—";
    rateEl.style.color = "#94a3b8";
    document.getElementById("kpi-rate-sub").textContent = "opening round";
  }} else {{
    const sign = rObj.rate >= 0 ? "+" : "";
    rateEl.textContent = `${{sign}}${{(rObj.rate * 100).toFixed(1)}}%`;
    rateEl.style.color = rObj.rate >= 0.008 ? "#10b981" : rObj.rate <= -0.008 ? "#f43f5e" : "#f59e0b";
    document.getElementById("kpi-rate-sub").textContent = rObj.rate >= 0 ? "narrowing / turn" : "widening / turn";
  }}

  document.getElementById("kpi-dyn").textContent =
    idx === 0 ? "0.00 / 0°" : `${{rObj.speed.toFixed(2)}} / ${{rObj.curvature_deg.toFixed(0)}}°`;
  document.getElementById("kpi-dyn-sub").textContent =
    rObj.is_pivot ? "reframing pivot!" : rObj.dissenter_name ? `max pull: ${{rObj.dissenter_name}}` : "manifold shift";

  const strip = document.getElementById("verdict-strip");
  strip.style.borderColor = regCol;
  strip.style.background = `${{regCol}}1a`;
  const vMain = document.getElementById("verdict-main");
  vMain.style.color = regCol;
  vMain.textContent = `${{fc.regime_label.toUpperCase()}}: ${{fc.projected_turns_label}}`;
  const tCertTxt = fc.t_cert_conformal ? `T_CK=${{fc.t_cert_conformal}}r` : fc.t_cert_koopman ? `T_K=${{fc.t_cert_koopman}}r` : "uncertified";
  document.getElementById("verdict-meta").textContent = tCertTxt;

  const slider = document.getElementById("round-slider");
  slider.max = String(Math.max(0, T - 1));
  slider.value = String(idx);
  const pct = T > 1 ? (idx / (T - 1)) * 100 : 100;
  slider.style.setProperty("--control-value", String(idx));
  slider.style.setProperty("--attr-max", String(Math.max(1, T - 1)));
  slider.style.setProperty("--pct", `${{pct.toFixed(1)}}%`);
  slider.setAttribute("aria-valuetext", `Round ${{rObj.round_id}} of ${{ROUNDS[T - 1].round_id}}, ${{fc.regime_label}}`);

  document.getElementById("scrubber-label").textContent = `Round ${{rObj.round_id}} / ${{ROUNDS[T - 1].round_id}}`;
  document.getElementById("scrubber-active-info").textContent =
    `${{rObj.active_count}} / ${{N}} active`;

  renderRateChart(idx);
  renderForecastChart(idx);
  renderDynamicsChart(idx);
  renderQuoteFeed(idx);
}}

function applyRound(tFloat) {{
  state.roundFloat = Math.max(0, Math.min(T - 1, tFloat));
  rebuildSceneForRound(state.roundFloat);
  updateHUD(state.roundFloat);
  controls.update();
  renderer.render(scene, camera);
  updateProjectedLabels(state.roundFloat);
}}

function setTerrainMode(mode) {{
  state.terrainMode = mode === "peaks" ? "peaks" : "wells";
  const btn = document.getElementById("btn-terrain-mode");
  if (btn) {{
    btn.textContent = state.terrainMode === "wells" ? "Wells" : "Peaks";
    btn.classList.toggle("active", state.terrainMode === "wells");
  }}
  buildTerrain();
  applyRound(state.roundFloat);
}}

function setCameraPreset(mode) {{
  state.cameraPreset = mode;
  document.querySelectorAll("[data-cam]").forEach((btn) => {{
    btn.classList.toggle("active", btn.dataset.cam === mode);
  }});
  orbit.target.set(0, state.terrainMode === "wells" ? 1.0 : 0.85, 0);
  if (mode === "top") {{
    orbit.azimuth = Math.PI * 0.5;
    orbit.polar = 0.07;
    orbit.distance = 14.8;
  }} else if (mode === "side") {{
    orbit.azimuth = 0.22;
    orbit.polar = 1.24;
    orbit.distance = 13.4;
  }} else {{
    orbit.azimuth = 0.82;
    orbit.polar = state.terrainMode === "wells" ? 0.80 : 0.92;
    orbit.distance = 13.8;
  }}
  syncCameraFromOrbit();
  renderer.render(scene, camera);
  updateProjectedLabels(state.roundFloat);
}}

function setOrbitAngles(azimuthRad, polarRad, distance) {{
  orbit.target.set(0, state.terrainMode === "wells" ? 1.0 : 0.85, 0);
  orbit.azimuth = azimuthRad;
  orbit.polar = Math.max(0.06, Math.min(Math.PI * 0.47, polarRad));
  orbit.distance = distance || 13.8;
  syncCameraFromOrbit();
  renderer.render(scene, camera);
  updateProjectedLabels(state.roundFloat);
}}

function resizeViewport() {{
  const w = Math.max(100, viewportEl.clientWidth);
  const h = Math.max(100, viewportEl.clientHeight);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h, false);
  applyRound(state.roundFloat);
}}

window.addEventListener("resize", resizeViewport);

document.getElementById("round-slider").addEventListener("input", (e) => {{
  state.isPlaying = false;
  document.getElementById("btn-play").textContent = "▶ Play";
  applyRound(parseFloat(e.target.value));
}});

document.getElementById("btn-play").addEventListener("click", () => {{
  state.isPlaying = !state.isPlaying;
  if (state.isPlaying) {{
    if (state.roundFloat >= T - 1.01) {{
      state.roundFloat = 0;
      applyRound(0);
    }}
    lastTs = performance.now();
  }}
  document.getElementById("btn-play").textContent = state.isPlaying ? "❚❚ Pause" : "▶ Play";
}});

document.getElementById("btn-prev").addEventListener("click", () => {{
  state.isPlaying = false;
  document.getElementById("btn-play").textContent = "▶ Play";
  applyRound(Math.max(0, Math.round(state.roundFloat) - 1));
}});

document.getElementById("btn-next").addEventListener("click", () => {{
  state.isPlaying = false;
  document.getElementById("btn-play").textContent = "▶ Play";
  applyRound(Math.min(T - 1, Math.round(state.roundFloat) + 1));
}});

document.getElementById("btn-speed").addEventListener("click", (e) => {{
  const next = state.speedMult === 1.0 ? 2.0 : state.speedMult === 2.0 ? 0.5 : 1.0;
  state.speedMult = next;
  e.target.textContent = `${{next.toFixed(1)}}×`;
}});

document.querySelectorAll("[data-cam]").forEach((btn) => {{
  btn.addEventListener("click", () => setCameraPreset(btn.dataset.cam));
}});

document.getElementById("btn-auto-spin").addEventListener("click", (e) => {{
  state.autoSpin = !state.autoSpin;
  e.target.classList.toggle("active", state.autoSpin);
}});

document.getElementById("btn-terrain-mode").addEventListener("click", () => {{
  setTerrainMode(state.terrainMode === "wells" ? "peaks" : "wells");
}});

document.getElementById("btn-terrain").addEventListener("click", (e) => {{
  state.showTerrain = !state.showTerrain;
  e.target.classList.toggle("active", state.showTerrain);
  applyRound(state.roundFloat);
}});

document.getElementById("btn-tethers").addEventListener("click", (e) => {{
  state.showTethers = !state.showTethers;
  e.target.classList.toggle("active", state.showTethers);
  applyRound(state.roundFloat);
}});

document.getElementById("btn-forecast").addEventListener("click", (e) => {{
  state.showForecast = !state.showForecast;
  e.target.classList.toggle("active", state.showForecast);
  applyRound(state.roundFloat);
}});

document.getElementById("btn-trails").addEventListener("click", (e) => {{
  state.showTrails = !state.showTrails;
  e.target.classList.toggle("active", state.showTrails);
  applyRound(state.roundFloat);
}});

function setFullscreenState(active) {{
  document.body.classList.toggle("is-fullscreen", active);
  const fsBtn = document.getElementById("btn-fullscreen");
  if (fsBtn) {{
    fsBtn.classList.toggle("active", active);
    fsBtn.textContent = active ? "✕ Exit" : "⛶ Full";
  }}
  requestAnimationFrame(resizeViewport);
}}

function toggleFullscreen() {{
  const next = !document.body.classList.contains("is-fullscreen");
  setFullscreenState(next);
  try {{
    if (next && document.documentElement.requestFullscreen && !document.fullscreenElement) {{
      const p = document.documentElement.requestFullscreen();
      if (p && typeof p.catch === "function") p.catch(() => {{}});
    }} else if (!next && document.fullscreenElement && document.exitFullscreen) {{
      const p = document.exitFullscreen();
      if (p && typeof p.catch === "function") p.catch(() => {{}});
    }}
  }} catch (_) {{}}
}}

document.getElementById("btn-fullscreen").addEventListener("click", toggleFullscreen);
document.addEventListener("fullscreenchange", () => {{
  if (!document.fullscreenElement && document.body.classList.contains("is-fullscreen")) {{
    setFullscreenState(false);
  }} else {{
    requestAnimationFrame(resizeViewport);
  }}
}});

window.addEventListener("keydown", (e) => {{
  if (e.target.tagName === "INPUT" || e.target.tagName === "TEXTAREA") return;
  if (e.code === "Space") {{
    e.preventDefault();
    document.getElementById("btn-play").click();
  }} else if (e.code === "ArrowRight") {{
    document.getElementById("btn-next").click();
  }} else if (e.code === "ArrowLeft") {{
    document.getElementById("btn-prev").click();
  }} else if (e.key === "1") {{
    setCameraPreset("iso");
  }} else if (e.key === "2") {{
    setCameraPreset("top");
  }} else if (e.key === "3") {{
    setCameraPreset("side");
  }} else if (e.key === "w" || e.key === "W") {{
    setTerrainMode(state.terrainMode === "wells" ? "peaks" : "wells");
  }} else if (e.key === "f" || e.key === "F") {{
    toggleFullscreen();
  }} else if (e.key === "Escape" && document.body.classList.contains("is-fullscreen")) {{
    setFullscreenState(false);
  }}
}});

const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();

canvas.addEventListener("mousemove", (e) => {{
  const rect = canvas.getBoundingClientRect();
  pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
  pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects(speakerMeshes.filter(m => m.visible));
  if (hits.length > 0) {{
    const spkIdx = hits[0].object.userData.speakerIdx;
    state.hoveredSpeaker = spkIdx;
    const rObj = ROUNDS[Math.round(state.roundFloat)];
    const s = rObj.speakers[spkIdx];
    hoverTooltip.innerHTML = `
      <div style="font-weight:700;color:${{SPEAKERS[spkIdx].color}}">${{escapeHtml(s.name)}}</div>
      <div style="font-size:10.5px;color:#94a3b8;margin-bottom:4px;">Round ${{rObj.round_id}} · Tension ${{s.tension.toFixed(2)}} · ${{s.active ? "Active" : "Silent (carried)"}}</div>
      <div style="color:#e2e8f0;">${{s.quote ? `"${{escapeHtml(s.quote)}}"` : "No utterance this round."}}</div>
    `;
    hoverTooltip.style.left = `${{Math.min(rect.width - 292, Math.max(12, e.clientX - rect.left + 14))}}px`;
    hoverTooltip.style.top = `${{Math.max(12, e.clientY - rect.top - 12)}}px`;
    hoverTooltip.style.display = "block";
    canvas.style.cursor = "pointer";
  }} else {{
    if (state.hoveredSpeaker !== null) {{
      state.hoveredSpeaker = null;
    }}
    hoverTooltip.style.display = "none";
    canvas.style.cursor = "grab";
  }}
}});

canvas.addEventListener("click", () => {{
  if (state.hoveredSpeaker !== null) {{
    state.pinnedSpeaker = state.pinnedSpeaker === state.hoveredSpeaker ? null : state.hoveredSpeaker;
    applyRound(state.roundFloat);
  }}
}});

let lastTs = performance.now();
function animate(now) {{
  requestAnimationFrame(animate);
  const dt = Math.min(0.05, (now - lastTs) / 1000);
  lastTs = now;

  if (state.isPlaying) {{
    const nextR = state.roundFloat + dt * 0.65 * state.speedMult;
    if (nextR >= T - 1) {{
      state.roundFloat = T - 1;
      state.isPlaying = false;
      document.getElementById("btn-play").textContent = "▶ Play";
    }} else {{
      state.roundFloat = nextR;
    }}
    rebuildSceneForRound(state.roundFloat);
    updateHUD(state.roundFloat);
  }}

  if (state.autoSpin) {{
    orbit.azimuth += dt * 0.35;
    syncCameraFromOrbit();
  }}

  controls.update();
  renderer.render(scene, camera);
  updateProjectedLabels(state.roundFloat);
}}

window.KLENS_DYNAMICS = {{
  setRound: (rFloat) => {{
    state.isPlaying = false;
    document.getElementById("btn-play").textContent = "▶ Play";
    applyRound(Number(rFloat));
  }},
  setCameraPreset,
  setOrbitAngles,
  setTerrainMode,
  toggleFullscreen,
  setFullscreen: setFullscreenState,
  setOptions: (opts = {{}}) => {{
    if (typeof opts.terrain === "boolean") state.showTerrain = opts.terrain;
    if (typeof opts.tethers === "boolean") state.showTethers = opts.tethers;
    if (typeof opts.forecast === "boolean") state.showForecast = opts.forecast;
    if (typeof opts.trails === "boolean") state.showTrails = opts.trails;
    if (opts.terrainMode === "wells" || opts.terrainMode === "peaks") {{
      setTerrainMode(opts.terrainMode);
      return;
    }}
    applyRound(state.roundFloat);
  }},
  renderNow: () => applyRound(state.roundFloat),
  getSummary: () => ({{
    ready: true,
    nRounds: T,
    nSpeakers: N,
    currentRound: state.roundFloat,
    terrainMode: state.terrainMode,
    finalRegime: SUMMARY.final_regime,
    finalLabel: SUMMARY.final_projected_label,
    basins: BASINS.map(b => b.label),
  }}),
}};

resizeViewport();
applyRound(T - 1);
requestAnimationFrame(animate);
{app_script_close}
</body>
</html>
"""

    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as fh:
        fh.write(html)
    return os.path.abspath(output_path)


def render_dynamics_dashboard(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    output_path: Optional[str] = None,
    show: bool = False,
    title: str = "KLens Concept Manifold & Deliberation Dynamics",
    dpi: int = 200,
    calibration_traces: Optional[Sequence[np.ndarray]] = None,
    target_spread_ratio: float = 0.25,
    forecast_horizon: int = 6,
):
    plt = _ensure_matplotlib(show=show)
    data = extract_dynamics_manifold_data(
        source=source,
        speakers=speakers,
        rounds=rounds,
        calibration_traces=calibration_traces,
        target_spread_ratio=target_spread_ratio,
        forecast_horizon=forecast_horizon,
    )

    summary = data["summary"]
    terrain = data["terrain"]
    basins = data["basins"]
    r_list = data["rounds"]
    spk_meta = data["speakers"]
    final_fc = r_list[-1]["forecast"]

    fig = plt.figure(figsize=(16.2, 10.6), facecolor="#060b16")
    gs = fig.add_gridspec(
        2,
        2,
        width_ratios=[1.25, 1.0],
        height_ratios=[1.05, 1.0],
        wspace=0.22,
        hspace=0.34,
        left=0.06,
        right=0.96,
        top=0.86,
        bottom=0.08,
    )
    ax_m = fig.add_subplot(gs[:, 0])
    ax_r = fig.add_subplot(gs[0, 1])
    ax_f = fig.add_subplot(gs[1, 1])

    for ax in (ax_m, ax_r, ax_f):
        ax.set_facecolor("#0c1426")
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color("#334155")
        ax.tick_params(colors="#94a3b8", labelsize=9)
        ax.grid(True, linestyle=":", linewidth=0.7, color="#1e293b", alpha=0.85)

    reg_col = str(final_fc["regime_color"] or "#38bdf8")
    lam_str = f"|λ₂|={final_fc['lambda2']:.3f}" if final_fc["lambda2"] is not None else "|λ₂|=n/a"
    wf_str = (
        f"WF Conf={final_fc['walk_forward_confidence'] * 100:.0f}%"
        if final_fc["walk_forward_confidence"] is not None
        else "WF Conf=n/a"
    )
    fig.text(0.06, 0.955, title, fontsize=15.5, fontweight="bold", color="#f8fafc", va="top")
    fig.text(
        0.06,
        0.916,
        f"{summary['n_rounds']} rounds · {summary['n_speakers']} speakers · "
        f"D: {summary['initial_spread']:.3f} → {summary['final_spread']:.3f} · {lam_str} · {wf_str}",
        fontsize=10,
        color="#94a3b8",
        va="top",
    )
    fig.text(
        0.96,
        0.946,
        f"{final_fc['regime_label'].upper()}  |  {final_fc['projected_turns_label']}",
        fontsize=9.5,
        fontweight="bold",
        color="#f8fafc",
        ha="right",
        va="top",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#0f172a", edgecolor=reg_col, linewidth=1.4),
    )

    xs = np.asarray(terrain["xs"], dtype=float)
    zs = np.asarray(terrain["zs"], dtype=float)
    H = np.asarray(terrain["heights"], dtype=float)
    ax_m.contourf(xs, zs, H, levels=14, cmap="Blues_r", alpha=0.42)
    ax_m.contour(xs, zs, H, levels=6, colors="#38bdf8", linewidths=0.8, alpha=0.45)

    for b in basins:
        ax_m.scatter(b["x"], b["z"], s=110, facecolors="none", edgecolors=b["color"], linewidths=1.8, zorder=3)
        ax_m.text(
            b["x"],
            b["z"] + 0.32,
            b["label"],
            color="#f8fafc",
            fontsize=8.8,
            fontweight="bold",
            ha="center",
            va="bottom",
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#09101f", edgecolor=b["color"], alpha=0.88),
            zorder=7,
        )

    for spk in spk_meta:
        idx = spk["idx"]
        pts_x = [r["speakers"][idx]["pos"][0] for r in r_list if r["speakers"][idx]["active"]]
        pts_z = [r["speakers"][idx]["pos"][2] for r in r_list if r["speakers"][idx]["active"]]
        if len(pts_x) >= 2:
            ax_m.plot(pts_x, pts_z, color=spk["color"], alpha=0.35, linewidth=1.2, zorder=3)
        if pts_x:
            ax_m.scatter(pts_x[-1], pts_z[-1], color=spk["color"], s=44, edgecolors="#0f172a", zorder=5)

    cx = [r["centroid_3d"][0] for r in r_list]
    cz = [r["centroid_3d"][2] for r in r_list]
    for i in range(len(r_list) - 1):
        seg_col = "#10b981" if r_list[i + 1]["rate"] >= 0.01 else "#f43f5e" if r_list[i + 1]["rate"] <= -0.01 else "#f59e0b"
        ax_m.annotate(
            "",
            xy=(cx[i + 1], cz[i + 1]),
            xytext=(cx[i], cz[i]),
            arrowprops=dict(arrowstyle="->", color=seg_col, lw=2.4, shrinkA=2, shrinkB=2),
            zorder=6,
        )
    ax_m.scatter(cx, cz, s=56, color="#f8fafc", edgecolors="#0f172a", zorder=6)
    for r in r_list:
        if r["is_pivot"]:
            ax_m.scatter(
                r["centroid_3d"][0],
                r["centroid_3d"][2],
                s=190,
                facecolors="none",
                edgecolors="#fbbf24",
                linewidths=2.2,
                zorder=8,
            )
        ax_m.text(
            r["centroid_3d"][0] + 0.14,
            r["centroid_3d"][2] - 0.14,
            f"R{r['round_id']}",
            color="#cbd5e1",
            fontsize=8,
            fontweight="bold",
            zorder=8,
        )

    if final_fc["forecast_centroid_3d"]:
        fx = [cx[-1]] + [p[0] for p in final_fc["forecast_centroid_3d"]]
        fz = [cz[-1]] + [p[2] for p in final_fc["forecast_centroid_3d"]]
        ax_m.plot(fx, fz, linestyle="--", color=reg_col, linewidth=2.2, label="Koopman Projection", zorder=6)

    ax_m.set_title("A. Concept Manifold Potential Wells, Basins & Reframing Pivots", color="#f8fafc", fontsize=11.5, fontweight="bold", pad=10)
    ax_m.set_xlabel(f"← {data['axis_poles']['x_neg']}   |   {data['axis_poles']['x_pos']} →", color="#94a3b8", fontsize=9)
    ax_m.set_ylabel(f"← {data['axis_poles']['z_neg']}   |   {data['axis_poles']['z_pos']} →", color="#94a3b8", fontsize=9)

    r_ids = [r["round_id"] for r in r_list]
    r_vals = [r["rate"] * 100.0 for r in r_list]
    bar_cols = ["#475569" if i == 0 else "#10b981" if v >= 0.8 else "#f43f5e" if v <= -0.8 else "#f59e0b" for i, v in enumerate(r_vals)]
    ax_r.bar(r_ids, r_vals, color=bar_cols, width=0.58, alpha=0.9, zorder=3)
    ax_r.axhline(0.0, color="#64748b", linewidth=1.0)
    if final_fc["koopman_rate"] is not None:
        ax_r.axhline(
            final_fc["koopman_rate"] * 100.0,
            color="#a78bfa",
            linestyle="--",
            linewidth=1.3,
            label=f"Koopman rate (-ln|λ₂| = {final_fc['koopman_rate'] * 100:.1f}%)",
        )
        ax_r.legend(loc="upper right", facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=8.2)
    ax_r.set_title("B. Instantaneous Convergence (+) vs Divergence (-) Rate r(t)", color="#f8fafc", fontsize=11, fontweight="bold", pad=8)
    ax_r.set_ylabel("Rate (% / turn)", color="#94a3b8", fontsize=9)

    obs_spreads = [r["spread"] for r in r_list]
    ax_f.plot(r_ids, obs_spreads, "o-", color="#f8fafc", linewidth=2.2, label="Observed Active Spread D(t)", zorder=4)
    ax_f.axhline(summary["target_spread"], color="#10b981", linestyle=":", linewidth=1.3, label=f"Consensus Band ({summary['target_spread']:.2f})")
    if final_fc["forecast_steps"]:
        f_x = [r_ids[-1]] + [r_ids[-1] + k for k in final_fc["forecast_steps"]]
        f_mid = [obs_spreads[-1]] + final_fc["forecast_spread"]
        f_lo = [obs_spreads[-1]] + final_fc["forecast_lower"]
        f_hi = [obs_spreads[-1]] + final_fc["forecast_upper"]
        ax_f.fill_between(f_x, f_lo, f_hi, color=reg_col, alpha=0.20, label="90% Conformal Forecast Band")
        ax_f.plot(f_x, f_mid, "--", color=reg_col, linewidth=2.2, label=f"Projected ({final_fc['regime_label']})")
    ax_f.set_ylim(bottom=0.0)
    ax_f.set_title("C. Projected Turns to Convergence vs Deadlock", color="#f8fafc", fontsize=11, fontweight="bold", pad=8)
    ax_f.set_xlabel("Deliberation Round", color="#94a3b8", fontsize=9)
    ax_f.set_ylabel("Active RMS Spread D(t)", color="#94a3b8", fontsize=9)
    ax_f.legend(loc="upper right", facecolor="#0f172a", edgecolor="#334155", labelcolor="#e2e8f0", fontsize=8.0)

    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        fig.savefig(output_path, dpi=dpi, facecolor=fig.get_facecolor())

    if show:
        plt.show()
    else:
        plt.close(fig)

    return fig
