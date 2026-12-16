from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

from klens.spectral import (
    apply_silent_speaker_carry_forward,
    compute_effective_channels_k_star,
    compute_koopman_metrics,
)

if TYPE_CHECKING:
    from klens.stream import LiveTranscriptStreamProcessor


QUADRANT_COLORS: Dict[str, str] = {
    "Principled Holdout": "#ea580c",
    "Keystone Stabilizer": "#059669",
    "Pure Friction": "#dc2626",
    "Redundant Echo": "#64748b",
}

QUADRANT_BADGES: Dict[str, str] = {
    "Principled Holdout": "Holdout",
    "Keystone Stabilizer": "Stabilizer",
    "Pure Friction": "Friction",
    "Redundant Echo": "Echo",
}


def _ensure_matplotlib(show: bool = False):
    try:
        import matplotlib

        if not show or os.environ.get("DISPLAY") is None:
            matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        return plt
    except ImportError as exc:
        raise ImportError(
            "matplotlib is required for KLens visualizations. Install via: pip install 'klens[vis]'"
        ) from exc


def _resolve_leverage_source(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
) -> Tuple[np.ndarray, List[str], List[int], List[str], Optional[np.ndarray]]:
    spoken_mask: Optional[np.ndarray] = None
    if hasattr(source, "latest_Z"):
        processor = source
        Z = processor.latest_Z
        if Z is None and getattr(processor, "transcript_buffer", None):
            max_r = max(t.round_id for t in processor.transcript_buffer)
            processor.process_round_event(max_r)
            Z = processor.latest_Z
        if Z is None:
            raise ValueError("Processor has insufficient history (< 2 rounds) to render visualizations.")
        raw_Z = getattr(processor, "latest_raw_Z", None)
        if raw_Z is not None and np.asarray(raw_Z).shape == np.asarray(Z).shape:
            Z = np.asarray(raw_Z, dtype=float)
        else:
            Z = np.asarray(Z, dtype=float)
        raw_mask = getattr(processor, "latest_spoken_mask", None)
        if raw_mask is not None and np.asarray(raw_mask).shape == Z.shape[:2]:
            spoken_mask = np.asarray(raw_mask, dtype=bool)
        resolved_speakers = list(processor.latest_speakers)
        resolved_rounds = list(processor.latest_rounds)
        feature_names = list(getattr(processor, "latest_feature_names", []))
    else:
        Z = np.asarray(source, dtype=float)
        if Z.ndim != 3:
            raise ValueError(f"Expected 3D state tensor (T, N, d), got shape {Z.shape}.")
        resolved_speakers = [f"Agent_{i + 1}" for i in range(Z.shape[1])] if speakers is None else list(speakers)
        resolved_rounds = list(range(1, Z.shape[0] + 1)) if rounds is None else list(rounds)
        feature_names = [f"feat_{j}" for j in range(Z.shape[2])]

    T, N, _ = Z.shape
    if T < 2 or N < 2:
        raise ValueError(f"Insufficient dimensions for spectral leverage visualization: T={T}, N={N} (need >= 2).")

    return Z, resolved_speakers, resolved_rounds, feature_names, spoken_mask


def _short_speaker_labels(speakers: Sequence[str], max_len: int = 12) -> List[str]:
    suffixes = {"jr", "sr", "ii", "iii", "iv"}
    last_tokens: List[str] = []
    cleaned_names: List[str] = []

    for spk in speakers:
        cleaned = " ".join(str(spk).split())
        base_name = cleaned.split("(")[0].strip() if "(" in cleaned else cleaned
        cleaned_names.append(base_name or cleaned)
        tokens = (base_name or cleaned).split()
        if len(tokens) >= 2 and tokens[-1].rstrip(".,").lower() in suffixes:
            tok = tokens[-2].rstrip(".,")
        elif len(tokens) >= 2 and tokens[0].lower() == "agent":
            tok = " ".join(tokens[:2]).rstrip(".,")
        elif tokens:
            tok = tokens[-1].rstrip(".,")
        else:
            tok = ""
        last_tokens.append(tok)

    token_counts: Dict[str, int] = {}
    for tok in last_tokens:
        token_counts[tok] = token_counts.get(tok, 0) + 1

    candidates: List[str] = []
    for cleaned, tok in zip(cleaned_names, last_tokens):
        if tok and token_counts[tok] == 1 and len(tok) <= max_len:
            candidates.append(tok)
        elif cleaned:
            candidates.append(cleaned[:max_len].rstrip())
        else:
            candidates.append("Agent")

    used: set[str] = set()
    unique_labels: List[str] = []
    for idx, label in enumerate(candidates):
        if label not in used:
            used.add(label)
            unique_labels.append(label)
            continue
        suffix = f"_{idx + 1}"
        base = label[: max(1, max_len - len(suffix))].rstrip()
        dedup = f"{base}{suffix}"
        while dedup in used:
            suffix = f"_{idx + 1}_{len(used)}"
            base = label[: max(1, max_len - len(suffix))].rstrip()
            dedup = f"{base}{suffix}"
        used.add(dedup)
        unique_labels.append(dedup)

    return unique_labels


def _classify_leverage_quadrant(
    delta_l2: float,
    delta_k: float,
    eps_l2: float = 0.005,
    eps_k: float = 0.02,
) -> str:
    if abs(delta_l2) <= eps_l2 and abs(delta_k) <= eps_k:
        return "Redundant Echo"
    if delta_l2 < 0.0:
        return "Keystone Stabilizer"
    if delta_l2 > 0.0:
        return "Principled Holdout" if delta_k > 0.0 else "Pure Friction"
    return "Keystone Stabilizer" if delta_k > 0.0 else "Redundant Echo"


def _has_real_feature_names(feature_names: Sequence[str], d: int) -> bool:
    if d <= 0 or len(feature_names) != d:
        return False
    return not all(str(f).startswith("feat_") for f in feature_names)


def _top_feature_terms(
    weights: np.ndarray,
    feature_names: Sequence[str],
    has_real_terms: bool,
    top_k: int = 3,
) -> List[str]:
    if not has_real_terms or weights.size == 0:
        return []
    order = np.argsort(weights)[::-1]
    terms: List[str] = []
    for idx in order:
        if float(weights[idx]) <= 1e-9:
            break
        tok = str(feature_names[idx]).strip()
        if len(tok) > 1 and not tok.startswith("feat_"):
            terms.append(tok)
        if len(terms) >= top_k:
            break
    return terms


def _compute_lead_lag_transfer(
    Z_cf: np.ndarray,
    appeared_mask: np.ndarray,
    feature_names: Sequence[str],
    top_k_terms: int = 3,
) -> Tuple[np.ndarray, float, List[List[List[str]]]]:
    T, N, d = Z_cf.shape
    raw_matrix = np.zeros((N, N), dtype=float)
    term_weights = np.zeros((N, N, d), dtype=float)
    Z_pos = np.maximum(0.0, Z_cf)

    for t in range(T - 1):
        for i in range(N):
            if not appeared_mask[t, i]:
                continue
            if t == 0:
                elev_i = Z_pos[0, i]
            else:
                prior_i = np.max(Z_pos[:t, i], axis=0)
                elev_i = np.maximum(0.0, Z_pos[t, i] - prior_i)
            if float(np.sum(elev_i)) <= 1e-12:
                continue
            for j in range(N):
                if i == j or not appeared_mask[t + 1, j]:
                    continue
                prior_j = np.max(Z_pos[: t + 1, j], axis=0)
                adopt_j = np.maximum(0.0, Z_pos[t + 1, j] - prior_j)
                w = elev_i * adopt_j
                score = float(np.sum(w))
                if score > 1e-12:
                    raw_matrix[i, j] += score
                    term_weights[i, j] += w

    np.fill_diagonal(raw_matrix, 0.0)
    raw_max = float(np.max(raw_matrix)) if raw_matrix.size > 0 else 0.0
    if raw_max > 1e-12:
        norm_matrix = np.clip(raw_matrix / raw_max, 0.0, 1.0)
    else:
        norm_matrix = np.zeros((N, N), dtype=float)
    np.fill_diagonal(norm_matrix, 0.0)

    has_real = _has_real_feature_names(feature_names, d)
    edge_terms: List[List[List[str]]] = [[[] for _ in range(N)] for _ in range(N)]
    for i in range(N):
        for j in range(N):
            if i == j or norm_matrix[i, j] <= 1e-9:
                continue
            edge_terms[i][j] = _top_feature_terms(
                term_weights[i, j],
                feature_names,
                has_real,
                top_k=top_k_terms,
            )

    return norm_matrix, raw_max, edge_terms


def extract_spectral_leverage_data(
    Z: np.ndarray,
    speakers: Sequence[str],
    rounds: Sequence[int],
    feature_names: Sequence[str],
    seed: int = 42,
    spoken_mask: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
    Z_arr = np.asarray(Z, dtype=float)
    if Z_arr.ndim != 3:
        raise ValueError(f"Expected 3D state tensor (T, N, d), got shape {Z_arr.shape}.")

    T, N, d = Z_arr.shape
    if T < 2 or N < 2:
        raise ValueError(f"Need at least T>=2 and N>=2 for spectral leverage analysis, got T={T}, N={N}.")

    speaker_list = list(speakers)
    round_list = [int(r) for r in rounds]
    feat_list = list(feature_names)
    short_names = _short_speaker_labels(speaker_list, max_len=13)

    spoken_bool: Optional[np.ndarray] = None
    if spoken_mask is not None:
        spoken_bool = np.asarray(spoken_mask, dtype=bool)

    Z_cf, appeared_mask = apply_silent_speaker_carry_forward(Z_arr, spoken_mask=spoken_bool)
    raw_active = (
        (spoken_bool & (np.linalg.norm(Z_arr, axis=2) > 1e-12))
        if spoken_bool is not None
        else (np.linalg.norm(Z_arr, axis=2) > 1e-12)
    )

    base_lambda_2, base_t_cert, _, _ = compute_koopman_metrics(
        Z_cf,
        seed=seed,
        active_mask=appeared_mask,
    )
    base_k_star = compute_effective_channels_k_star(Z_cf)

    lead_lag_mat, lead_lag_raw_max, edge_terms = _compute_lead_lag_transfer(
        Z_cf=Z_cf,
        appeared_mask=appeared_mask,
        feature_names=feat_list,
        top_k_terms=3,
    )

    loo_skipped = N <= 2
    speaker_leverage: List[Dict[str, Any]] = []
    quadrant_counts: Dict[str, int] = {
        "Principled Holdout": 0,
        "Keystone Stabilizer": 0,
        "Pure Friction": 0,
        "Redundant Echo": 0,
    }

    for i, spk in enumerate(speaker_list):
        active_turns = int(np.sum(raw_active[:, i]))
        activity_ratio = float(active_turns / max(1, T))
        if loo_skipped:
            loo_l2 = float(base_lambda_2)
            loo_t_cert = int(base_t_cert)
            loo_k_star = float(base_k_star)
            delta_l2 = 0.0
            delta_k = 0.0
        else:
            keep = [j for j in range(N) if j != i]
            mask_sub = spoken_bool[:, keep] if spoken_bool is not None else None
            Z_sub_cf, appeared_sub = apply_silent_speaker_carry_forward(
                Z_arr[:, keep, :],
                spoken_mask=mask_sub,
            )
            loo_l2, loo_t_cert, _, _ = compute_koopman_metrics(
                Z_sub_cf,
                seed=seed,
                active_mask=appeared_sub,
            )
            loo_k_star = compute_effective_channels_k_star(Z_sub_cf)
            delta_l2 = float(base_lambda_2 - loo_l2)
            delta_k = float(base_k_star - loo_k_star)

        quadrant = _classify_leverage_quadrant(delta_l2, delta_k)
        quadrant_counts[quadrant] += 1

        peers = [j for j in range(N) if j != i]
        out_transfer = float(np.mean(lead_lag_mat[i, peers])) if peers else 0.0
        in_transfer = float(np.mean(lead_lag_mat[peers, i])) if peers else 0.0
        net_lead = out_transfer - in_transfer
        impact_score = float(abs(delta_l2) + 0.35 * abs(delta_k))

        speaker_leverage.append(
            {
                "speaker": spk,
                "short_speaker": short_names[i],
                "speaker_idx": i,
                "active_rounds": active_turns,
                "total_rounds": T,
                "activity_ratio": round(activity_ratio, 4),
                "loo_lambda_2": round(float(loo_l2), 4),
                "loo_t_cert": int(loo_t_cert),
                "loo_k_star": round(float(loo_k_star), 4),
                "delta_lambda_2": round(delta_l2, 4),
                "delta_k_star": round(delta_k, 4),
                "impact_score": round(impact_score, 4),
                "quadrant": quadrant,
                "outgoing_transfer": round(out_transfer, 4),
                "incoming_transfer": round(in_transfer, 4),
                "net_framing_lead": round(net_lead, 4),
            }
        )

    ranked_speakers = sorted(
        speaker_leverage,
        key=lambda item: (-item["impact_score"], -abs(item["delta_lambda_2"]), item["speaker"]),
    )

    order_indices = sorted(
        range(N),
        key=lambda idx: (
            -speaker_leverage[idx]["net_framing_lead"],
            -speaker_leverage[idx]["outgoing_transfer"],
            speaker_list[idx],
        ),
    )

    top_edges: List[Dict[str, Any]] = []
    for i in range(N):
        for j in range(N):
            if i == j or lead_lag_mat[i, j] <= 1e-9:
                continue
            top_edges.append(
                {
                    "from_speaker": speaker_list[i],
                    "to_speaker": speaker_list[j],
                    "from_short": short_names[i],
                    "to_short": short_names[j],
                    "score": round(float(lead_lag_mat[i, j]), 4),
                    "terms": edge_terms[i][j],
                }
            )
    top_edges.sort(key=lambda e: (-e["score"], e["from_speaker"], e["to_speaker"]))

    return {
        "baseline": {
            "lambda_2": round(float(base_lambda_2), 4),
            "t_cert": int(base_t_cert),
            "k_star": round(float(base_k_star), 4),
            "num_speakers": N,
            "num_rounds": T,
            "num_features": d,
            "loo_skipped": loo_skipped,
        },
        "speakers": speaker_list,
        "short_speakers": short_names,
        "rounds": round_list,
        "speaker_leverage": speaker_leverage,
        "ranked_speakers": ranked_speakers,
        "lead_lag_matrix": [[round(float(lead_lag_mat[i, j]), 4) for j in range(N)] for i in range(N)],
        "lead_lag_raw_max": round(float(lead_lag_raw_max), 4),
        "lead_lag_terms": edge_terms,
        "lead_lag_order_indices": order_indices,
        "lead_lag_ordered_speakers": [speaker_list[idx] for idx in order_indices],
        "lead_lag_ordered_short_speakers": [short_names[idx] for idx in order_indices],
        "top_transfer_edges": top_edges[:12],
        "quadrant_counts": quadrant_counts,
    }


def _repel_label_positions(
    points_norm: np.ndarray,
    labels: Sequence[str],
    bubble_radii_norm: np.ndarray,
) -> np.ndarray:
    n = len(labels)
    if n == 0:
        return np.zeros((0, 2), dtype=float)

    box_w = np.array([min(0.32, max(0.145, 0.0135 * len(lbl) + 0.058)) for lbl in labels], dtype=float)
    box_h = np.full(n, 0.084, dtype=float)

    candidate_offsets = [
        (0.0, 1.0),
        (1.0, 0.65),
        (-1.0, 0.65),
        (1.0, -0.65),
        (-1.0, -0.65),
        (0.0, -1.0),
        (1.25, 0.0),
        (-1.25, 0.0),
    ]

    pos = np.zeros((n, 2), dtype=float)
    order = np.argsort(points_norm[:, 1] * 2.0 + points_norm[:, 0])
    for rank, idx in enumerate(order):
        px, py = float(points_norm[idx, 0]), float(points_norm[idx, 1])
        best_pt = None
        best_penalty = float("inf")
        for dx_u, dy_u in candidate_offsets:
            dist_x = bubble_radii_norm[idx] + 0.52 * box_w[idx] + 0.025
            dist_y = bubble_radii_norm[idx] + 0.62 * box_h[idx] + 0.025
            cx = float(np.clip(px + dx_u * dist_x, 0.03 + 0.5 * box_w[idx], 0.97 - 0.5 * box_w[idx]))
            cy = float(np.clip(py + dy_u * dist_y, 0.06 + 0.5 * box_h[idx], 0.94 - 0.5 * box_h[idx]))
            penalty = 0.0
            for prev_rank in range(rank):
                j = int(order[prev_rank])
                ov_x = max(0.0, 0.5 * (box_w[idx] + box_w[j]) + 0.024 - abs(cx - pos[j, 0]))
                ov_y = max(0.0, 0.5 * (box_h[idx] + box_h[j]) + 0.024 - abs(cy - pos[j, 1]))
                if ov_x > 0.0 and ov_y > 0.0:
                    penalty += 25.0 * (ov_x * ov_y + min(ov_x, ov_y))
            for k in range(n):
                ov_x = max(0.0, 0.5 * box_w[idx] + bubble_radii_norm[k] + 0.018 - abs(cx - points_norm[k, 0]))
                ov_y = max(0.0, 0.5 * box_h[idx] + bubble_radii_norm[k] + 0.018 - abs(cy - points_norm[k, 1]))
                if ov_x > 0.0 and ov_y > 0.0:
                    penalty += 12.0 * min(ov_x, ov_y)
            if (cx - 0.5 * box_w[idx] < 0.36 or cx + 0.5 * box_w[idx] > 0.64) and (
                cy + 0.5 * box_h[idx] > 0.85 or cy - 0.5 * box_h[idx] < 0.14
            ):
                penalty += 6.0
            penalty += 0.25 * float(np.hypot(cx - px, cy - py))
            if penalty < best_penalty:
                best_penalty = penalty
                best_pt = (cx, cy)
        pos[idx, 0], pos[idx, 1] = best_pt if best_pt is not None else (px, py)

    reserved_zones = [
        (0.00, 0.38, 0.86, 1.00),
        (0.62, 1.00, 0.86, 1.00),
        (0.00, 0.38, 0.00, 0.13),
        (0.62, 1.00, 0.00, 0.14),
    ]

    for step in range(320):
        step_scale = 0.36 * (1.0 - 0.45 * (step / 320.0))
        forces = np.zeros_like(pos)

        for i in range(n):
            dx_a = points_norm[i, 0] - pos[i, 0]
            dy_a = points_norm[i, 1] - pos[i, 1]
            dist_a = float(np.hypot(dx_a, dy_a))
            target_d = bubble_radii_norm[i] + 0.09
            if dist_a > target_d:
                pull = 0.055 * (dist_a - target_d)
                forces[i, 0] += (dx_a / (dist_a + 1e-9)) * pull
                forces[i, 1] += (dy_a / (dist_a + 1e-9)) * pull

        for i in range(n):
            for j in range(i + 1, n):
                dx = pos[i, 0] - pos[j, 0]
                dy = pos[i, 1] - pos[j, 1]
                req_x = 0.5 * (box_w[i] + box_w[j]) + 0.026
                req_y = 0.5 * (box_h[i] + box_h[j]) + 0.026
                ov_x = req_x - abs(dx)
                ov_y = req_y - abs(dy)
                if ov_x > 0.0 and ov_y > 0.0:
                    if ov_y <= ov_x * 1.15:
                        sgn = 1.0 if dy >= 0.0 else -1.0
                        if abs(dy) < 1e-5:
                            sgn = 1.0 if (i % 2 == 0) else -1.0
                        push = ov_y * 1.25
                        forces[i, 1] += sgn * push
                        forces[j, 1] -= sgn * push
                    else:
                        sgn = 1.0 if dx >= 0.0 else -1.0
                        if abs(dx) < 1e-5:
                            sgn = 1.0 if (i % 2 == 0) else -1.0
                        push = ov_x * 1.25
                        forces[i, 0] += sgn * push
                        forces[j, 0] -= sgn * push

        for i in range(n):
            for k in range(n):
                dx = pos[i, 0] - points_norm[k, 0]
                dy = pos[i, 1] - points_norm[k, 1]
                req_x = 0.5 * box_w[i] + bubble_radii_norm[k] + 0.020
                req_y = 0.5 * box_h[i] + bubble_radii_norm[k] + 0.020
                ov_x = req_x - abs(dx)
                ov_y = req_y - abs(dy)
                if ov_x > 0.0 and ov_y > 0.0:
                    if ov_y <= ov_x:
                        sgn = 1.0 if dy >= 0.0 else -1.0
                        forces[i, 1] += sgn * ov_y * 1.1
                    else:
                        sgn = 1.0 if dx >= 0.0 else -1.0
                        forces[i, 0] += sgn * ov_x * 1.1

        for i in range(n):
            x0, x1 = pos[i, 0] - 0.5 * box_w[i], pos[i, 0] + 0.5 * box_w[i]
            y0, y1 = pos[i, 1] - 0.5 * box_h[i], pos[i, 1] + 0.5 * box_h[i]
            for zx0, zx1, zy0, zy1 in reserved_zones:
                ov_x = min(x1, zx1) - max(x0, zx0)
                ov_y = min(y1, zy1) - max(y0, zy0)
                if ov_x > 0.0 and ov_y > 0.0:
                    if zy0 >= 0.5:
                        forces[i, 1] -= ov_y * 1.15
                    else:
                        forces[i, 1] += ov_y * 1.15

        pos += step_scale * forces
        for i in range(n):
            pos[i, 0] = float(np.clip(pos[i, 0], 0.025 + 0.5 * box_w[i], 0.975 - 0.5 * box_w[i]))
            pos[i, 1] = float(np.clip(pos[i, 1], 0.055 + 0.5 * box_h[i], 0.945 - 0.5 * box_h[i]))

    return pos


def _draw_quadrant_panel(ax, data: Dict[str, Any]) -> None:
    entries = data["speaker_leverage"]
    base = data["baseline"]
    loo_skipped = bool(base["loo_skipped"])

    xs = np.array([e["delta_lambda_2"] for e in entries], dtype=float)
    ys = np.array([e["delta_k_star"] for e in entries], dtype=float)
    acts = np.array([e["activity_ratio"] for e in entries], dtype=float)

    max_abs_x = max(0.08, float(np.max(np.abs(xs))) if xs.size > 0 else 0.08)
    max_abs_y = max(0.25, float(np.max(np.abs(ys))) if ys.size > 0 else 0.25)

    x_lo = min(-max_abs_x * 0.45, float(np.min(xs)) - max_abs_x * 0.34)
    x_hi = max(max_abs_x * 0.45, float(np.max(xs)) + max_abs_x * 0.34)
    y_lo = min(-max_abs_y * 0.48, float(np.min(ys)) - max_abs_y * 0.38)
    y_hi = max(max_abs_y * 0.48, float(np.max(ys)) + max_abs_y * 0.36)

    ax.axvspan(x_lo, 0.0, ymin=0.0, ymax=1.0, facecolor="#ecfdf5", alpha=0.72, zorder=0)
    ax.fill_between([0.0, x_hi], 0.0, y_hi, color="#fff7ed", alpha=0.82, zorder=0)
    ax.fill_between([0.0, x_hi], y_lo, 0.0, color="#fef2f2", alpha=0.78, zorder=0)

    ax.axvline(0.0, color="#334155", linestyle="--", linewidth=1.25, alpha=0.82, zorder=1)
    ax.axhline(0.0, color="#334155", linestyle="--", linewidth=1.25, alpha=0.82, zorder=1)

    ax.text(
        0.02,
        0.97,
        "Keystone Stabilizer\n(Δ|λ₂| < 0 • Stabilizer)",
        transform=ax.transAxes,
        ha="left",
        va="top",
        fontsize=8.2,
        fontweight="bold",
        color="#047857",
        zorder=2,
    )
    ax.text(
        0.98,
        0.97,
        "Principled Holdout\n(Δ|λ₂| > 0, ΔK* > 0)",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=8.2,
        fontweight="bold",
        color="#c2410c",
        zorder=2,
    )
    ax.text(
        0.02,
        0.03,
        "Stabilizer / Redundant",
        transform=ax.transAxes,
        ha="left",
        va="bottom",
        fontsize=7.8,
        color="#0f766e",
        alpha=0.85,
        zorder=2,
    )
    ax.text(
        0.98,
        0.03,
        "Pure Friction\n(Δ|λ₂| > 0, ΔK* ≤ 0)",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=8.2,
        fontweight="bold",
        color="#b91c1c",
        zorder=2,
    )

    bubble_sizes = 115.0 + 340.0 * np.clip(acts, 0.0, 1.0)
    bubble_radii_norm = 0.016 + 0.024 * np.sqrt(np.clip(acts, 0.0, 1.0))

    top_impact_idx = data["ranked_speakers"][0]["speaker_idx"] if (data["ranked_speakers"] and not loo_skipped) else -1

    for idx, entry in enumerate(entries):
        col = QUADRANT_COLORS.get(entry["quadrant"], "#64748b")
        if idx == top_impact_idx:
            ax.scatter(
                [xs[idx]],
                [ys[idx]],
                s=bubble_sizes[idx] * 1.48,
                facecolors="none",
                edgecolors=col,
                linewidths=1.8,
                linestyles="-",
                alpha=0.55,
                zorder=3,
            )
        ax.scatter(
            [xs[idx]],
            [ys[idx]],
            s=bubble_sizes[idx],
            color=col,
            edgecolor="white",
            linewidth=1.5,
            alpha=0.92,
            zorder=4,
        )

    ax.set_xlim(x_lo, x_hi)
    ax.set_ylim(y_lo, y_hi)

    if loo_skipped:
        ax.text(
            0.5,
            0.5,
            "N = 2: Leave-One-Out Counterfactuals Require ≥ 3 Speakers\n(Friction & Diversity Leverage Set to 0.0)",
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=8.8,
            fontweight="bold",
            color="#334155",
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white", edgecolor="#94a3b8", alpha=0.95),
            zorder=6,
        )
    else:
        span_x = max(1e-9, x_hi - x_lo)
        span_y = max(1e-9, y_hi - y_lo)
        pts_norm = np.column_stack([(xs - x_lo) / span_x, (ys - y_lo) / span_y])
        lbl_texts = [f"{e['short_speaker']} ({e['active_rounds']}/{e['total_rounds']})" for e in entries]
        lbl_norm = _repel_label_positions(pts_norm, lbl_texts, bubble_radii_norm)

        for idx, entry in enumerate(entries):
            lx = x_lo + lbl_norm[idx, 0] * span_x
            ly = y_lo + lbl_norm[idx, 1] * span_y
            col = QUADRANT_COLORS.get(entry["quadrant"], "#475569")
            ax.annotate(
                lbl_texts[idx],
                xy=(xs[idx], ys[idx]),
                xytext=(lx, ly),
                ha="center",
                va="center",
                fontsize=7.9,
                fontweight="bold" if idx == top_impact_idx else "normal",
                color="#0f172a",
                arrowprops=dict(arrowstyle="-", color="#64748b", lw=0.85, alpha=0.8, shrinkA=3, shrinkB=5),
                bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor=col, linewidth=1.05, alpha=0.94),
                zorder=5,
            )

    ax.set_title("A. Counterfactual Keystone Quadrant Map (Size ∝ Active Rounds)", fontsize=10.8, fontweight="bold", pad=10, color="#0f172a")
    ax.set_xlabel("Friction Leverage  Δ|λ₂|⁽⁻ⁱ⁾ = |λ₂(all)| − |λ₂⁽⁻ⁱ⁾|  (← Stabilizer | Deadlock Driver →)", fontsize=8.8)
    ax.set_ylabel("Diversity Leverage  ΔK*⁽⁻ⁱ⁾ = K*(all) − K*⁽⁻ⁱ⁾", fontsize=9.0)
    ax.grid(True, linestyle=":", alpha=0.42, zorder=1)


def _draw_lead_lag_panel(fig, ax, data: Dict[str, Any]) -> None:
    order_idx = data["lead_lag_order_indices"]
    ord_short = data["lead_lag_ordered_short_speakers"]
    raw_mat = np.asarray(data["lead_lag_matrix"], dtype=float)
    raw_terms = data["lead_lag_terms"]
    n = len(order_idx)

    ordered_mat = raw_mat[np.ix_(order_idx, order_idx)] if n > 0 else np.zeros((1, 1), dtype=float)
    masked_mat = np.ma.array(ordered_mat, mask=np.eye(n, dtype=bool)) if n > 0 else ordered_mat

    import matplotlib.pyplot as plt

    hm_cmap = plt.get_cmap("YlGnBu").with_extremes(bad="#f1f5f9")

    im = ax.imshow(masked_mat, cmap=hm_cmap, vmin=0.0, vmax=1.0, aspect="equal")
    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cbar.set_label("Normalized Lead-Lag Transfer L_ij (t → t+1)", fontsize=8.4)
    cbar.ax.tick_params(labelsize=8.0)

    if 0 < n <= 10:
        num_fs = 8.1 if n <= 6 else (7.3 if n <= 8 else 6.4)
        term_fs = 6.3 if n <= 6 else (5.7 if n <= 8 else 5.0)
        max_term_chars = 11 if n <= 6 else 9

        for r_i, orig_i in enumerate(order_idx):
            for c_j, orig_j in enumerate(order_idx):
                if r_i == c_j:
                    ax.text(c_j, r_i, "—", ha="center", va="center", fontsize=8.5, color="#94a3b8")
                    continue
                val = float(ordered_mat[r_i, c_j])
                txt_col = "white" if val >= 0.56 else "#0f172a"
                terms = raw_terms[orig_i][orig_j]
                if val >= 0.22 and terms:
                    tok = terms[0]
                    if len(tok) > max_term_chars:
                        tok = tok[: max_term_chars - 1] + "…"
                    ax.text(
                        c_j,
                        r_i - 0.14,
                        f"{val:.2f}",
                        ha="center",
                        va="center",
                        fontsize=num_fs,
                        fontweight="bold",
                        color=txt_col,
                    )
                    ax.text(
                        c_j,
                        r_i + 0.21,
                        tok,
                        ha="center",
                        va="center",
                        fontsize=term_fs,
                        style="italic",
                        color="#e2e8f0" if val >= 0.56 else "#334155",
                    )
                elif val >= 0.01:
                    ax.text(
                        c_j,
                        r_i,
                        f"{val:.2f}",
                        ha="center",
                        va="center",
                        fontsize=num_fs,
                        color=txt_col,
                        alpha=0.88 if val >= 0.10 else 0.58,
                    )

    ax.set_xticks(range(n))
    ax.set_xticklabels(ord_short, rotation=32, ha="right", fontsize=8.4)
    ax.set_yticks(range(n))
    ax.set_yticklabels(ord_short, fontsize=8.4)
    ax.set_xticks(np.arange(-0.5, n, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, n, 1), minor=True)
    ax.grid(which="minor", color="white", linestyle="-", linewidth=1.3)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.set_xlabel("Adopting Peer (Round t + 1)", fontsize=9.0, labelpad=6)
    ax.set_ylabel("Framing Source (Round t)", fontsize=9.0)
    ax.set_title("B. Directed Lead-Lag Vocabulary Transfer L_ij (Top Adopted Term Annotated)", fontsize=11.0, fontweight="bold", pad=10, color="#0f172a")


def _draw_impact_strip_panel(ax, data: Dict[str, Any], max_ranked: int = 8) -> None:
    ranked = data["ranked_speakers"][:max_ranked]
    n = len(ranked)
    if n == 0:
        return

    y_pos = np.arange(n)[::-1].astype(float)
    dl2_vals = np.array([item["delta_lambda_2"] for item in ranked], dtype=float)
    dk_vals = np.array([item["delta_k_star"] for item in ranked], dtype=float)

    lim_l2 = max(0.12, float(np.max(np.abs(dl2_vals))) * 1.34)
    lim_k = max(0.25, float(np.max(np.abs(dk_vals))) * 1.34)

    bar_h = 0.34
    l2_colors = ["#ea580c" if v > 0.005 else ("#059669" if v < -0.005 else "#94a3b8") for v in dl2_vals]
    k_colors = ["#2563eb" if v > 0.02 else ("#64748b" if v < -0.02 else "#cbd5e1") for v in dk_vals]

    ax.axvline(0.0, color="#334155", linewidth=1.15, linestyle="-", zorder=2)

    ax.barh(
        y_pos + bar_h * 0.52,
        dl2_vals,
        height=bar_h,
        color=l2_colors,
        edgecolor="white",
        linewidth=0.7,
        alpha=0.92,
        label="Friction Shift Δ|λ₂|⁽⁻ⁱ⁾ (Orange = Holdout Friction, Green = Keystone Stabilizer)",
        zorder=3,
    )

    ax_top = ax.twiny()
    ax_top.barh(
        y_pos - bar_h * 0.52,
        dk_vals,
        height=bar_h,
        color=k_colors,
        edgecolor="white",
        linewidth=0.7,
        alpha=0.88,
        label="Diversity Shift ΔK*⁽⁻ⁱ⁾ (Blue = Independent Channel, Slate = Redundant)",
        zorder=3,
    )

    ax.set_xlim(-lim_l2, lim_l2)
    ax_top.set_xlim(-lim_k, lim_k)
    ax.set_ylim(-0.65, n - 0.35)

    for idx in range(n):
        v_l2 = dl2_vals[idx]
        v_k = dk_vals[idx]
        off_l2 = lim_l2 * 0.018
        ha_l2 = "left" if v_l2 >= 0.0 else "right"
        tx_l2 = v_l2 + off_l2 if v_l2 >= 0.0 else v_l2 - off_l2
        ax.text(
            tx_l2,
            y_pos[idx] + bar_h * 0.52,
            f"Δ|λ₂| {v_l2:+.3f}",
            ha=ha_l2,
            va="center",
            fontsize=7.6,
            fontweight="bold",
            color="#9a3412" if v_l2 > 0.005 else ("#065f46" if v_l2 < -0.005 else "#475569"),
            zorder=5,
        )

        off_k = lim_k * 0.018
        ha_k = "left" if v_k >= 0.0 else "right"
        tx_k = v_k + off_k if v_k >= 0.0 else v_k - off_k
        ax_top.text(
            tx_k,
            y_pos[idx] - bar_h * 0.52,
            f"ΔK* {v_k:+.2f}",
            ha=ha_k,
            va="center",
            fontsize=7.6,
            fontweight="bold",
            color="#1e40af" if v_k > 0.02 else "#475569",
            zorder=5,
        )

    y_labels = [
        f"{item['short_speaker']}  [{QUADRANT_BADGES.get(item['quadrant'], item['quadrant'])}]"
        for item in ranked
    ]
    ax.set_yticks(y_pos)
    ax.set_yticklabels(y_labels, fontsize=8.6, fontweight="bold")
    for tick_lbl, item in zip(ax.get_yticklabels(), ranked):
        tick_lbl.set_color(QUADRANT_COLORS.get(item["quadrant"], "#0f172a"))

    ax.set_xlabel("Friction Leverage Δ|λ₂|⁽⁻ⁱ⁾  (Orange = Holdout Friction, Green = Keystone Stabilizer)", fontsize=8.8, color="#9a3412", fontweight="bold")
    ax_top.set_xlabel("Diversity Leverage ΔK*⁽⁻ⁱ⁾  (Blue = Independent Channel, Slate = Redundant)", fontsize=8.8, color="#1d4ed8", fontweight="bold", labelpad=5)
    ax.tick_params(axis="x", colors="#9a3412", labelsize=8.2)
    ax_top.tick_params(axis="x", colors="#1d4ed8", labelsize=8.2)
    ax.grid(True, axis="x", linestyle=":", alpha=0.40, zorder=0)

    ax.set_title(
        "C. Ranked Counterfactual Impact Strip (Top Holdouts & Keystone Stabilizers)",
        loc="left",
        fontsize=11.0,
        fontweight="bold",
        pad=38,
        color="#0f172a",
    )

    handles_1, _ = ax.get_legend_handles_labels()
    handles_2, _ = ax_top.get_legend_handles_labels()
    ax.legend(
        handles_1 + handles_2,
        ["Top bar: Δ|λ₂| (bottom axis)", "Bottom bar: ΔK* (top axis)"],
        loc="lower right",
        bbox_to_anchor=(1.0, 1.17),
        ncol=2,
        fontsize=8.0,
        framealpha=0.95,
        edgecolor="#cbd5e1",
    )


def render_spectral_leverage_dashboard(
    source: Union[LiveTranscriptStreamProcessor, np.ndarray],
    speakers: Optional[Sequence[str]] = None,
    rounds: Optional[Sequence[int]] = None,
    output_path: Optional[str] = None,
    show: bool = False,
    title: str = "Spectral Leverage & Counterfactual Keystone Map: LOO Impact & Lead-Lag Framing",
    dpi: int = 200,
    seed: int = 42,
):
    plt = _ensure_matplotlib(show=show)
    Z, resolved_speakers, resolved_rounds, feature_names, spoken_mask = _resolve_leverage_source(
        source,
        speakers=speakers,
        rounds=rounds,
    )
    data = extract_spectral_leverage_data(
        Z=Z,
        speakers=resolved_speakers,
        rounds=resolved_rounds,
        feature_names=feature_names,
        seed=seed,
        spoken_mask=spoken_mask,
    )

    fig = plt.figure(figsize=(17.6, 11.4), facecolor="white")
    gs = fig.add_gridspec(
        2,
        2,
        height_ratios=[1.25, 0.95],
        width_ratios=[1.08, 1.0],
        hspace=0.50,
        wspace=0.25,
        left=0.105,
        right=0.955,
        top=0.875,
        bottom=0.068,
    )

    ax_a = fig.add_subplot(gs[0, 0])
    ax_b = fig.add_subplot(gs[0, 1])
    ax_c = fig.add_subplot(gs[1, :])

    _draw_quadrant_panel(ax_a, data)
    _draw_lead_lag_panel(fig, ax_b, data)
    _draw_impact_strip_panel(ax_c, data)

    base = data["baseline"]
    synth = (
        source.latest_metrics.topic_synthesis
        if (hasattr(source, "latest_metrics") and source.latest_metrics)
        else None
    )
    base_summary = (
        f"Baseline |λ₂|={base['lambda_2']:.3f} (T_cert={base['t_cert']}) • "
        f"K*={base['k_star']:.2f} • {base['num_speakers']} Agents × {base['num_rounds']} Rounds"
    )
    if synth and synth.center_of_disagreement:
        subtitle = f"Center of Disagreement: {synth.center_of_disagreement}  |  {base_summary}"
    else:
        subtitle = f"Exact Leave-One-Out Counterfactuals & Directed Framing Transfer  |  {base_summary}"

    fig.suptitle(title, fontsize=13.8, fontweight="bold", y=0.964, color="#0f172a")
    fig.text(0.5, 0.924, subtitle, ha="center", fontsize=9.8, style="italic", color="#475569")

    if output_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        fig.savefig(output_path, dpi=dpi)
    if show:
        plt.show()
    else:
        plt.close(fig)
    return fig
