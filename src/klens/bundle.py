from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
import os
import re
from typing import Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
from sklearn.decomposition import PCA
from sklearn.metrics.pairwise import cosine_similarity

from klens.causal_stream import compute_warmup_phase
from klens.channels import analyze_k_channels
from klens.geometry import analyze_geometric_relationships
from klens.models import TranscriptTurn
from klens.spectral import (
    _compute_centered_delta,
    classify_topological_state,
    compute_effective_channels_k_star,
    compute_multi_cluster_residuals,
    compute_nnls_subspace_orthogonality,
    detect_cluster_migrations,
    extract_last_active_states,
)
from klens.state import InteractionState
from klens.stream import LiveTranscriptStreamProcessor
from klens.vis import (
    _extract_cluster_events_and_flow,
    _extract_concept_fields_3d,
    _extract_narrative_dynamics,
    _extract_round_claims,
    _extract_semantic_biplot,
    _extract_spectral_rigor_data,
    _short_speaker_labels,
    simulate_centroid_blending_counterfactual,
)
from klens.vis_conformal import extract_conformal_koopman_data
from klens.vis_dynamics import (
    _SPEAKER_PALETTE,
    _clip_quote,
    _extract_ctfidf_terms,
    _speaker_stopword_set,
    extract_dynamics_manifold_data,
)
from klens.vis_integrity import extract_deliberation_integrity_data
from klens.vis_leverage import extract_spectral_leverage_data
from klens.vis_spectrum import extract_multimode_spectrum_data
from klens.vis_triad import extract_triad_compass_data

BUNDLE_SCHEMA_VERSION = "klens.bundle.v1"
MAX_INLINE_CONTEXT_BYTES = 650_000
MAX_CLIPPED_BLOCK_CHARS = 900


def _sanitize_json(obj: object) -> object:
    if isinstance(obj, dict):
        return {str(k): _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, np.ndarray):
        return _sanitize_json(obj.tolist())
    if isinstance(obj, (list, tuple, set)):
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
    if isinstance(obj, (np.complexfloating, complex)):
        return {"real": _sanitize_json(float(obj.real)), "imag": _sanitize_json(float(obj.imag))}
    return obj


def _round_nested(obj: object, digits: int = 4) -> object:
    if isinstance(obj, dict):
        return {str(k): _round_nested(v, digits) for k, v in obj.items()}
    if isinstance(obj, np.ndarray):
        return _round_nested(obj.tolist(), digits)
    if isinstance(obj, (list, tuple, set)):
        return [_round_nested(v, digits) for v in obj]
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if isinstance(obj, (np.integer, int)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        val = float(obj)
        if not math.isfinite(val):
            return None
        return round(val, digits)
    if isinstance(obj, (np.complexfloating, complex)):
        return {
            "real": _round_nested(float(obj.real), digits),
            "imag": _round_nested(float(obj.imag), digits),
        }
    return obj


def _clean_term_list(raw_terms: object) -> List[str]:
    out: List[str] = []
    if not isinstance(raw_terms, (list, tuple)):
        return out
    for item in raw_terms:
        tok = str(item[0] if isinstance(item, (list, tuple)) and item else item).strip()
        if not tok:
            continue
        low = tok.lower()
        if low.startswith("emb_") or low.startswith("dim_") or low.startswith("feat_"):
            continue
        out.append(tok)
    return out

CANONICAL_PAPERS: List[Dict[str, object]] = [
    {
        "id": "2608.05956",
        "short": "Khan & Dey",
        "title": "Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis",
        "authors": "Nuzhat Khan and Indrakshi Dey",
        "modules": ["spectral.py", "vis_spectrum.py", "vis_basins.py"],
        "paper_scope": "RFF-EDMD Koopman spectral certification (|lambda_2|, T_cert), state centering, and 1D eigenmode sign bipartition; zero outlier/contrarian/orthogonal Triad and zero 15-primitive actor-trajectory descriptors.",
    },
    {
        "id": "2610.28285",
        "short": "Dey & Marchetti",
        "title": "Conformal Koopman Certificates for Nonlinear Multi-Agent Consensus on Time-Evolving Graphs",
        "authors": "Indrakshi Dey and Nicola Marchetti",
        "modules": ["spectral.py", "vis_conformal.py", "evidence.py"],
        "paper_scope": "Split Conformal prefactor q_{1-delta}, Corollary 1 deadline curves, Section IV-4 kappa(W) guard, and Theorem 2 robustness margin.",
    },
    {
        "id": "2506.15589",
        "short": "Bakker",
        "title": "Multi-Agent, Multi-Scale Systems with the Koopman Operator",
        "authors": "Craig Bakker",
        "modules": ["spectral.py", "stream.py"],
        "paper_scope": "Multi-agent, multi-scale Koopman coarse-graining (extended in KLens with Hungarian cross-round cluster migration tracking).",
    },
    {
        "id": "2602.03794",
        "short": "Yang et al.",
        "title": "Understanding Agent Scaling in LLM-Based Multi-Agent Systems via Diversity",
        "authors": "Yingxuan Yang, Chengrui Qu, Muning Wen, Laixi Shi, Ying Wen, Weinan Zhang, Adam Wierman, and Shangding Gu",
        "modules": ["channels.py", "spectral.py", "vis_leverage.py"],
        "paper_scope": "Information-theoretic effective reasoning channel count K* (extended in KLens with LOO Delta K*(-i) and K*/N_active utilization).",
    },
    {
        "id": "2603.20324",
        "short": "Maryanskyy et al.",
        "title": "When Agents Disagree: The Selection Bottleneck in Multi-Agent LLM Pipelines",
        "authors": "Artem Maryanskyy, Dmitry Budnikov, and Alibek T. Kaliyev",
        "modules": ["spectral.py", "vis_triad.py", "geometry.py"],
        "paper_scope": "Single-round generate-then-select LLM pipelines (MoA vs. Self-MoA) and scalar judge selection bottleneck threshold s*; zero Geometric Triad, procedural_score, or bridge_status (all KLens originals).",
    },
    {
        "id": "2612.03780",
        "short": "Kong et al.",
        "title": "DISSENT: Breaking False Consensus in Multi-Agent Debate via Evidence-Grounded Adaptive Control",
        "authors": "Chuyi Kong, Wenya Xie, Yiming Wu, Wei Gao, and Jing Ma",
        "modules": ["evidence.py", "vis_integrity.py", "alerts.py"],
        "paper_scope": "Evidence novelty decay and Evidence Collapse Point (ECP) adaptive termination.",
    },
    {
        "id": "2605.15343",
        "short": "Yang, Flechtner, Dailisan & Bakker",
        "title": "Belief Engine: Configurable and Inspectable Stance Dynamics in Multi-Agent LLM Deliberation",
        "authors": "Joshua C. Yang, Maurice Flechtner, Damian Dailisan, and Michiel A. Bakker",
        "modules": ["encoders.py", "evidence.py", "vis_integrity.py"],
        "paper_scope": "Log-odds Bayesian stance updates (u, a); upgraded in KLens with per-trace RMS-scaled ONNX NLI polarity and low-R^2 ghost guards.",
    },
    {
        "id": "2606.00820",
        "short": "Hao et al.",
        "title": "Not All Flips Are Conformity: Decomposing Stance Convergence in Multi-Agent LLM Debate",
        "authors": "Xiqi Hao, Zengqing Wu, Yu-Xuan Qiu, Chuan Xiao, Ruiqi Xu, Shuyuan Zheng, and Jianbin Qin",
        "modules": ["evidence.py", "vis_integrity.py"],
        "paper_scope": "Stance-flip decomposition (evidence shift vs. echo assimilation vs. 37% self-flip baseline).",
    },
    {
        "id": "2608.02827",
        "short": "Okawa",
        "title": "Emergence of Biased Consensus in Multi-Agent LLM Debates",
        "authors": "Maya Okawa",
        "modules": ["evidence.py", "vis_spectrum.py", "geometry.py"],
        "paper_scope": "Conformity-driven biased consensus phase transitions under agent homogeneity.",
    },
    {
        "id": "2602.12583",
        "short": "He et al.",
        "title": "Opinion Dynamics and Mutual Influence with LLM Agents through Dialog Simulation",
        "authors": "Yulong He, Dutao Zhang, Sergey Kovalchuk, Pengyi Li, and Artem Sedakov",
        "modules": ["geometry.py", "vis_leverage.py", "evidence.py"],
        "paper_scope": "DeGroot and Friedkin-Johnsen scalar LLM dialog opinion dynamics simulation; zero Grassmannian reframing pivots, Path-Length Anchor, or 5-state Topological Phase Machine (all KLens originals).",
    },
    {
        "id": "2410.19685",
        "short": "Aranda et al. (2024)",
        "title": "The Sound of Silence in Social Networks",
        "authors": "Jesús Aranda, Juan Francisco Díaz, David Gaona, and Frank Valencia",
        "modules": ["state.py", "calibration/placebos.py"],
        "paper_scope": "Epistemic SOM-/SOM+ silence modeling (extended in KLens with SilencePolicy.GATED and read-only Z_cf invariant).",
    },
    {
        "id": "1009.2653",
        "short": "Acemoglu et al. (2013)",
        "title": "Opinion Fluctuations and Disagreement in Social Networks",
        "authors": "Daron Acemoglu, Giacomo Como, Fabio Fagnani, and Asuman Ozdaglar",
        "modules": ["geometry.py", "state.py"],
        "paper_scope": "Stubborn agent network opinion fluctuations (operationalized in KLens via speech-gated Path-Length Anchor).",
    },
    {
        "id": "guo2015_echo",
        "short": "Guo et al. (AISTATS 2015)",
        "title": "The Bayesian Echo Chamber: Modeling Social Influence via Linguistic Accommodation",
        "authors": "Fangjian Guo, Charles Blundell, Hanna Wallach, and Katherine Heller",
        "modules": ["calibration/placebos.py"],
        "paper_scope": "Hawkes Bayesian echo-chamber accommodation (audited in KLens via origin-stratified LOTO Q7 two-axis placebos).",
    },
    {
        "id": "1112.3670",
        "short": "Danescu-Niculescu-Mizil et al. (WWW 2012)",
        "title": "Echoes of Power: Language Effects and Power Differences in Social Interaction",
        "authors": "Cristian Danescu-Niculescu-Mizil, Lillian Lee, Bo Pang, and Jon Kleinberg",
        "modules": ["calibration/placebos.py"],
        "paper_scope": "Power-asymmetric linguistic accommodation (extended in KLens with Power Sets Agenda opening provenance).",
    },
]

KLENS_ORIGINAL_CONTRIBUTIONS: List[str] = [
    "Phantom-Center Multi-Cluster Residual Resolution & Full Geometric Disagreement Spectrum (0-deg Aligned / 90-deg Substantive Orthogonal vs. Procedural Chair / 180-deg Antipodal Contrarian / Radial Outlier)",
    "15-Primitive Actor-to-Actor & Trajectory Geometric Taxonomy (radial_velocity, anchor_score, orbiter_score, spiral_score, pendulum_score, satellite_score, bridge_score, wedge_score, reframer_score, shadow_score, vortex_score, goalpost_score, procedural_score, Polytope, Shear, Limit Cycle) & 5-State Topological Phase Machine",
    "Within-Trace Round-Shuffled Null Adaptive Calibration (--threshold-mode adaptive) & 3-Way Applicability Conservation (computed_active / computed_zero / hatched n/a)",
    "11-Point Mask-Immune Congruence Contract (RANDOM_NULL floor), LOTO Global Cone-Centering + Q7 MDE Two-Axis (Cohesion, Directionality) Phase Plane",
    "Per-Trace RMS Hybrid NLI Scaling (r=0.266) & Strictly Causal <1ms Streaming Core + 4-Track Book Diarizer",
]

FOUNDATIONAL_LINEAGES: List[Dict[str, object]] = [
    {
        "id": "koopman_edmd_rff",
        "title": "Koopman Operator & EDMD/RFF",
        "citations": [
            "Koopman (1931), PNAS 17(5):315–318",
            "Mezić (2005), Nonlinear Dynamics 41:309–325",
            "Rowley, Mezić, Bagheri, Schlatter & Henningson (2009), J. Fluid Mech. 641:115–127",
            "Schmid (2010), J. Fluid Mech. 656:5–28",
            "Rahimi & Recht (2007), NeurIPS 20",
            "Williams, Kevrekidis & Rowley (2015), J. Nonlinear Sci. 25(6):1307–1346",
            "Klus, Schuster & Muandet (2020), J. Nonlinear Sci. 30:283–315",
            "Brunton, Budišić, Kaiser & Kutz (2022), SIAM Review 64(2):229–340",
        ],
        "summary": "Linear operator lifting of nonlinear deliberation trajectories via Random Fourier Feature EDMD and modal spectral decomposition.",
        "modules": ["spectral.py", "vis_spectrum.py", "vis_basins.py"],
    },
    {
        "id": "sociophysics_minority_conversion",
        "title": "Sociophysics & Minority Conversion",
        "citations": [
            "DeGroot (1974), JASA 69(345):118–121",
            "Moscovici (1980), Adv. Exp. Soc. Psychol. 13:209–239",
            "Friedkin & Johnsen (1990), J. Math. Sociol. 15(3–4):193–206",
            "Hegselmann & Krause (2002), JASSS 5(3)",
            "Galam (2008), Int. J. Mod. Phys. C 19(3):409–440",
        ],
        "summary": "Iterative consensus averaging, prior anchoring, bounded-confidence factionalization, and persistent minority conversion dynamics.",
        "modules": ["evidence.py", "geometry.py", "spectral.py"],
    },
    {
        "id": "representational_congruence",
        "title": "Representational Congruence",
        "citations": [
            "Mantel (1967), Cancer Research 27(2):209–220",
            "Kriegeskorte, Mur & Bandettini (2008), Front. Syst. Neurosci. 2:4",
            "Kornblith, Norouzi, Lee & Hinton (2019), ICML 2019 (PMLR 97:3519–3529)",
        ],
        "summary": "Mask-immune T×T representational dissimilarity matrix (RDM) Mantel invariance across encoders and languages.",
        "modules": ["calibration/congruence.py", "calibration/descriptors.py"],
    },
    {
        "id": "generalized_fisheye_views",
        "title": "Generalized Fisheye Views",
        "citations": [
            "Furnas (1986), CHI '86:16–23 (DOI:10.1145/22339.22342)",
        ],
        "summary": "Degree-of-Interest (DOI = API − D) focal distortion for navigating multi-scale deliberation timelines and speaker casts.",
        "modules": ["bundle.py", "ui_assets/core/doi.js"],
    },
]

ALERT_PAPER_MAP: Dict[str, str] = {
    "DIVERGENT_DYNAMICS": "2608.05956",
    "CRITICAL_SPECTRAL_RADIUS": "2608.05956",
    "SLOW_CONVERGENCE": "2608.05956",
    "T_CERT_EXCEEDED": "2608.05956",
    "CONFORMAL_DEADLINE_BREACH": "2610.28285",
    "SPURIOUS_EIGENVALUE_WARNING": "2610.28285",
    "FALSE_CONSENSUS_RISK": "2612.03780",
    "ORTHOGONAL_PERSISTENCE": "2603.20324",
    "PERSISTENT_ROGUE": "2603.20324",
    "REFRAMING_PIVOT": "2602.12583",
    "EVIDENCE_COLLAPSE_POINT": "2612.03780",
}

LENS_CATALOG: List[Dict[str, str]] = [
    {"id": "dynamics", "group": "space", "tier": "A", "label": "3D Wells"},
    {"id": "paths", "group": "space", "tier": "A", "label": "2D Paths"},
    {"id": "fields", "group": "space", "tier": "A", "label": "3D Fields"},
    {"id": "evolution", "group": "space", "tier": "A", "label": "Evolution"},
    {"id": "telemetry", "group": "space", "tier": "A", "label": "Telemetry"},
    {"id": "diagnostic", "group": "space", "tier": "A", "label": "Diagnostic"},
    {"id": "footprints", "group": "participants", "tier": "A", "label": "Footprints"},
    {"id": "ribbons", "group": "participants", "tier": "A", "label": "Ribbons"},
    {"id": "envelopes", "group": "participants", "tier": "A", "label": "Envelopes"},
    {"id": "geometry", "group": "participants", "tier": "A", "label": "Geometry"},
    {"id": "narrative", "group": "participants", "tier": "A", "label": "Narrative"},
    {"id": "triad", "group": "tensions", "tier": "A", "label": "Triad Compass"},
    {"id": "flow", "group": "tensions", "tier": "A", "label": "Faction Flow"},
    {"id": "leverage", "group": "tensions", "tier": "A", "label": "Leverage"},
    {"id": "channels", "group": "tensions", "tier": "A", "label": "K-Channels"},
    {"id": "shortcut", "group": "tensions", "tier": "A", "label": "Shortcut"},
    {"id": "conformal", "group": "certify", "tier": "A", "label": "Conformal CP"},
    {"id": "rigor", "group": "certify", "tier": "A", "label": "Spectral Rigor"},
    {"id": "integrity", "group": "certify", "tier": "A", "label": "Integrity"},
    {"id": "basins", "group": "certify", "tier": "A", "label": "Basins"},
    {"id": "spectrum", "group": "certify", "tier": "A", "label": "Spectrum"},
]


def save_z_sidecar(state: InteractionState, path: str) -> str:
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    stance_arr = (
        np.asarray(state.stance_matrix, dtype=np.float32)
        if state.stance_matrix is not None
        else np.zeros((0, 0), dtype=np.float32)
    )
    with open(abs_path, "wb") as fh:
        np.savez_compressed(
            fh,
            Z_raw=np.asarray(state.Z_raw, dtype=np.float32),
            Z_cf=np.asarray(state.Z_cf, dtype=np.float32),
            spoken_mask=np.asarray(state.spoken_mask, dtype=bool),
            present_mask=np.asarray(state.present_mask, dtype=bool),
            stance_matrix=stance_arr,
            rounds=np.asarray(state.rounds, dtype=np.int32),
            speakers=np.asarray(state.speakers, dtype=str),
        )
    return abs_path


def load_z_sidecar(path: str) -> Dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as archive:
        return {key: np.array(archive[key], copy=True) for key in archive.files}


def save_klens_bundle(bundle: Dict[str, object], path: str) -> str:
    abs_path = os.path.abspath(path)
    parent = os.path.dirname(abs_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    sanitized = _sanitize_json(bundle)
    payload = json.dumps(sanitized, separators=(",", ":"), allow_nan=False, ensure_ascii=False)
    with open(abs_path, "w", encoding="utf-8") as fh:
        fh.write(payload)
    return abs_path


def load_klens_bundle(path: str) -> Dict[str, object]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _sha256_canonical(obj: object) -> str:
    encoded = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


def _unit_cosine_matrix(mat: np.ndarray) -> np.ndarray:
    n = mat.shape[0]
    if n == 0:
        return np.zeros((0, 0), dtype=float)
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    valid = norms[:, 0] > 1e-12
    unit = np.zeros_like(mat, dtype=float)
    unit[valid] = mat[valid] / norms[valid]
    sim = np.clip(unit @ unit.T, -1.0, 1.0)
    np.fill_diagonal(sim, 1.0)
    return sim


def _js_similarity_matrix(weights: np.ndarray) -> np.ndarray:
    n, k = weights.shape
    if n == 0:
        return np.zeros((0, 0), dtype=float)
    if k <= 1:
        return np.ones((n, n), dtype=float)
    probs = np.maximum(weights, 0.0)
    row_sums = probs.sum(axis=1, keepdims=True)
    probs = np.where(row_sums > 1e-12, probs / np.maximum(row_sums, 1e-12), 1.0 / float(k))
    ln2 = math.log(2.0)
    out = np.ones((n, n), dtype=float)
    for i in range(n):
        p = probs[i]
        for j in range(i + 1, n):
            q = probs[j]
            m = 0.5 * (p + q)
            kl_pm = float(np.sum(np.where(p > 1e-12, p * np.log(np.maximum(p, 1e-12) / np.maximum(m, 1e-12)), 0.0)))
            kl_qm = float(np.sum(np.where(q > 1e-12, q * np.log(np.maximum(q, 1e-12) / np.maximum(m, 1e-12)), 0.0)))
            jsd = max(0.0, min(1.0, 0.5 * (kl_pm + kl_qm) / ln2))
            sim = 1.0 - jsd
            out[i, j] = sim
            out[j, i] = sim
    return out


def _compute_basin_pc3_stats(
    Z_cf: np.ndarray,
    spoken_mask: np.ndarray,
    basins: Sequence[Dict[str, object]],
    seed: int = 42,
) -> List[Tuple[float, float]]:
    k_basins = len(basins)
    if k_basins == 0:
        return []
    T, N, d = Z_cf.shape
    fit_Z = Z_cf[spoken_mask] if spoken_mask.any() else Z_cf.reshape(-1, d)
    n_comp = min(3, fit_Z.shape[0], d)
    if n_comp <= 0 or fit_Z.shape[0] == 0:
        return [(0.0, 1.0) for _ in range(k_basins)]

    pca = PCA(n_components=n_comp, random_state=seed)
    proj = pca.fit_transform(fit_Z)
    if n_comp < 3:
        proj = np.hstack([proj, np.zeros((proj.shape[0], 3 - n_comp), dtype=float)])

    c_all = Z_cf.mean(axis=1)
    proj_c = pca.transform(c_all)
    if n_comp < 3:
        proj_c = np.hstack([proj_c, np.zeros((proj_c.shape[0], 3 - n_comp), dtype=float)])

    all_xz = np.vstack([proj[:, :2], proj_c[:, :2]])
    center_xz = all_xz.mean(axis=0)
    span_xz = float(np.max(np.abs(all_xz - center_xz)))
    scale_xz = 4.35 / max(span_xz, 1e-6)
    pts_xz = (proj[:, :2] - center_xz[np.newaxis, :]) * scale_xz

    centers_xz = np.array([[float(b["x"]), float(b["z"])] for b in basins], dtype=float)
    d2 = np.sum((pts_xz[:, np.newaxis, :] - centers_xz[np.newaxis, :, :]) ** 2, axis=2)
    assign = np.argmin(d2, axis=1)

    stats: List[Tuple[float, float]] = []
    for b_idx in range(k_basins):
        sel = proj[assign == b_idx]
        if len(sel) == 0:
            stats.append((0.0, 1.0))
            continue
        mean_vec = sel.mean(axis=0)
        pc1, pc2, pc3 = float(mean_vec[0]), float(mean_vec[1]), float(mean_vec[2])
        fidelity = 1.0 - abs(pc3) / (math.hypot(pc1, pc2) + abs(pc3) + 1e-9)
        stats.append((pc3, float(np.clip(fidelity, 0.0, 1.0))))
    return stats


def _compute_basin_weights(
    dyn_rounds: Sequence[Dict[str, object]],
    basins: Sequence[Dict[str, object]],
    present_mask: np.ndarray,
) -> np.ndarray:
    T, N = present_mask.shape
    K = len(basins)
    weights = np.zeros((T, N, K), dtype=float)
    if K == 0:
        return weights

    centers = np.array([[float(b["x"]), float(b["z"])] for b in basins], dtype=float)
    radii = [float(b.get("radius", 1.0)) for b in basins]
    sigma = max(0.85, float(np.median(radii)))
    inv_2s2 = 1.0 / (2.0 * sigma * sigma)

    for t in range(T):
        spks_t = dyn_rounds[t]["speakers"]
        for i in range(N):
            if not present_mask[t, i]:
                continue
            pos = spks_t[i]["pos"]
            dx = centers[:, 0] - float(pos[0])
            dz = centers[:, 1] - float(pos[2])
            raw = np.exp(-(dx * dx + dz * dz) * inv_2s2)
            total = float(raw.sum())
            if total > 1e-12:
                weights[t, i] = raw / total
            else:
                weights[t, i] = 1.0 / float(K)
    return weights


def _build_context_track(
    all_turns: Sequence[TranscriptTurn],
    rounds: Sequence[int],
    speaker_id_map: Dict[str, int],
    scenes: Sequence[Dict[str, object]],
    narrator_mode: str,
    provided_blocks: Optional[Sequence[Dict[str, object]]] = None,
) -> Tuple[Dict[str, object], Dict[Tuple[int, int], List[str]]]:
    round_to_idx = {int(r): idx for idx, r in enumerate(rounds)}

    def _scene_for_round(r_id: int) -> str:
        for sc in scenes:
            if int(sc["round_start"]) <= r_id <= int(sc["round_end"]):
                return str(sc["id"])
        return str(scenes[0]["id"]) if scenes else "sc_1"

    blocks: List[Dict[str, object]] = []
    block_ids_by_round_spk: Dict[Tuple[int, int], List[str]] = {}

    if provided_blocks is not None:
        for idx, raw in enumerate(provided_blocks):
            r_id = int(raw.get("round_id", raw.get("round", rounds[0])))
            spk_name = str(raw.get("speaker_name", raw.get("speaker", "Unknown")))
            spk_id = raw.get("speaker_id", speaker_id_map.get(spk_name))
            blk_id = str(raw.get("id", f"blk_{idx + 1}"))
            blk = {
                "id": blk_id,
                "round_id": r_id,
                "round_index": round_to_idx.get(r_id, 0),
                "scene_id": str(raw.get("scene_id") or _scene_for_round(r_id)),
                "kind": str(raw.get("kind", "utterance")),
                "speaker_id": int(spk_id) if spk_id is not None else None,
                "speaker_name": spk_name,
                "addressee_id": raw.get("addressee_id"),
                "text": " ".join(str(raw.get("text", "")).split()),
                "attribution": raw.get("attribution") or {"method": "explicit_tag", "confidence": 1.0},
            }
            if "char_range" in raw:
                blk["char_range"] = raw["char_range"]
            blocks.append(blk)
            if blk["speaker_id"] is not None:
                block_ids_by_round_spk.setdefault((r_id, int(blk["speaker_id"])), []).append(blk_id)
    else:
        for idx, turn in enumerate(all_turns):
            r_id = int(turn.round_id)
            spk_name = str(turn.speaker)
            spk_id = speaker_id_map.get(spk_name)
            blk_id = f"blk_{idx + 1}"
            kind = "prose" if (spk_name == "[Narrator]" and narrator_mode == "context_only") else "utterance"
            blk = {
                "id": blk_id,
                "round_id": r_id,
                "round_index": round_to_idx.get(r_id, 0),
                "scene_id": _scene_for_round(r_id),
                "kind": kind,
                "speaker_id": int(spk_id) if spk_id is not None else None,
                "speaker_name": spk_name,
                "addressee_id": None,
                "text": " ".join(str(turn.text).split()),
                "attribution": {"method": "explicit_tag", "confidence": 1.0},
            }
            blocks.append(blk)
            if spk_id is not None:
                block_ids_by_round_spk.setdefault((r_id, int(spk_id)), []).append(blk_id)

    total_text_bytes = sum(len(str(b["text"]).encode("utf-8")) for b in blocks)
    if total_text_bytes > MAX_INLINE_CONTEXT_BYTES:
        for blk in blocks:
            txt = str(blk["text"])
            if len(txt) > MAX_CLIPPED_BLOCK_CHARS:
                cut = txt[: MAX_CLIPPED_BLOCK_CHARS - 1].rsplit(" ", 1)[0]
                blk["text"] = (cut if len(cut) > 200 else txt[: MAX_CLIPPED_BLOCK_CHARS - 1]) + "…"
                blk["truncated"] = True

    return (
        {
            "mode": "inline",
            "total_blocks": len(blocks),
            "blocks": blocks,
        },
        block_ids_by_round_spk,
    )


def _compute_mad_z_by_speaker(
    Z_cf: np.ndarray,
    present_mask: np.ndarray,
    seed: int = 42,
    local_res: Optional[np.ndarray] = None,
) -> Tuple[Dict[str, float], np.ndarray]:
    T, N, _ = Z_cf.shape
    if local_res is None:
        local_res, _, _ = compute_multi_cluster_residuals(Z_cf, seed=seed, active_mask=present_mask)
    mean_res = np.zeros(N, dtype=float)
    for i in range(N):
        act = present_mask[:, i]
        mean_res[i] = float(local_res[act, i].mean()) if np.any(act) else float(local_res[:, i].mean())
    med = float(np.median(mean_res)) if N > 0 else 0.0
    mad = float(np.median(np.abs(mean_res - med))) if N > 0 else 0.0
    scale = max(1.4826 * mad, 1e-6)
    z_scores = (mean_res - med) / scale
    return {str(i): round(float(z_scores[i]), 4) for i in range(N)}, mean_res


def _compute_warmup_metadata(num_rounds: int, n_scenes: int = 1) -> Dict[str, object]:
    info = compute_warmup_phase(num_rounds, n_scenes=n_scenes)
    info["num_rounds"] = int(num_rounds)
    return info


def _extract_hybrid_nli_telemetry(
    processor: LiveTranscriptStreamProcessor,
    state: InteractionState,
    spoken_mask: np.ndarray,
) -> Dict[str, object]:
    enc = getattr(processor, "encoder", None)
    raw_prop = getattr(enc, "proposition", None)
    proposition = str(raw_prop).strip() if isinstance(raw_prop, str) and raw_prop.strip() else None
    raw_anchors = getattr(enc, "latest_anchors", None)
    anchors = [str(a) for a in raw_anchors] if raw_anchors else []
    has_nli_stance = bool(
        state.stance_matrix is not None
        or getattr(enc, "latest_stance_matrix", None) is not None
        or anchors
    )
    if has_nli_stance and proposition:
        stance_source = "nli_explicit"
    elif has_nli_stance:
        stance_source = "nli_auto_anchors"
    else:
        stance_source = "svd_fallback"

    raw_conf = getattr(enc, "latest_stance_confidence", None)
    if raw_conf is None:
        raw_conf = state.stance_confidence
    conf_matrix: Optional[List[List[float]]] = None
    mean_confidence: Optional[float] = None
    if raw_conf is not None:
        conf_arr = np.asarray(raw_conf, dtype=float)
        if conf_arr.shape == spoken_mask.shape:
            conf_matrix = conf_arr.tolist()
            if np.any(spoken_mask):
                mean_confidence = float(np.mean(conf_arr[spoken_mask]))
            elif conf_arr.size > 0:
                mean_confidence = float(np.mean(conf_arr))

    def _opt_float(attr: str) -> Optional[float]:
        val = getattr(enc, attr, None)
        return float(val) if val is not None else None

    return {
        "stance_source": stance_source,
        "enabled": bool(has_nli_stance),
        "proposition": proposition,
        "stance_calibration": getattr(enc, "stance_calibration", None),
        "target_stance_ratio": _opt_float("target_stance_ratio"),
        "effective_stance_scale": _opt_float("latest_effective_stance_scale"),
        "dense_rms": _opt_float("latest_dense_rms"),
        "stance_std": _opt_float("latest_stance_std"),
        "achieved_stance_ratio": _opt_float("latest_achieved_stance_ratio"),
        "anchors": anchors,
        "mean_stance_confidence": mean_confidence,
        "stance_confidence": conf_matrix,
    }


def _serialize_faction_stance(
    stance: object,
    spk_to_id: Dict[str, int],
) -> Dict[str, object]:
    members = [str(m) for m in (getattr(stance, "members", None) or [])]
    return {
        "id": int(getattr(stance, "id", 0)),
        "topic": str(getattr(stance, "topic", "")),
        "members": members,
        "speaker_ids": [spk_to_id[m] for m in members if m in spk_to_id],
        "keywords": [str(k) for k in (getattr(stance, "keywords", None) or [])],
        "dynamical_role": str(getattr(stance, "dynamical_role", "")),
        "consensus_weight": float(getattr(stance, "consensus_weight", 0.0)),
        "orthogonality_sin_theta": float(getattr(stance, "orthogonality_sin_theta", 0.0)),
        "contributed_terms": [str(t) for t in (getattr(stance, "contributed_terms", None) or [])],
        "representative_statement": str(getattr(stance, "representative_statement", "")),
        "position_summary": str(getattr(stance, "position_summary", "")),
    }


def _serialize_deliberation_synthesis(
    synth: Optional[object],
    spk_to_id: Dict[str, int],
) -> Optional[Dict[str, object]]:
    if synth is None:
        return None
    poles_raw = getattr(synth, "disagreement_poles", None) or ()
    ortho_raw = getattr(synth, "orthogonal_stance", None) or getattr(synth, "rogue_stance", None)
    return {
        "center_of_disagreement": str(getattr(synth, "center_of_disagreement", "")),
        "center_of_disagreement_statement": str(getattr(synth, "center_of_disagreement_statement", "")),
        "disagreement_poles": [str(p) for p in poles_raw],
        "disagreement_keywords": [str(k) for k in (getattr(synth, "disagreement_keywords", None) or [])],
        "centroid_concept": str(getattr(synth, "centroid_concept", "")),
        "centroid_statement": str(getattr(synth, "centroid_statement", "")),
        "effective_channels_k_star": float(getattr(synth, "effective_channels_k_star", 1.0)),
        "initial_k_star": float(getattr(synth, "initial_k_star", 1.0)),
        "total_channels_identified": int(getattr(synth, "total_channels_identified", 1)),
        "factions": [
            _serialize_faction_stance(f, spk_to_id)
            for f in (getattr(synth, "factions", None) or [])
        ],
        "orthogonal_stance": (
            _serialize_faction_stance(ortho_raw, spk_to_id) if ortho_raw is not None else None
        ),
    }


def _build_spectrum_lens(
    Z_cf: np.ndarray,
    speakers: Sequence[str],
    rounds: Sequence[int],
    feature_names: Sequence[str],
    triad: Dict[str, object],
    rigor_data: Dict[str, object],
    k_star_by_round: Sequence[float],
    seed: int = 42,
) -> Dict[str, object]:
    T, N, _ = Z_cf.shape
    base_l2 = float(triad.get("lambda_2", 0.0))
    base_t_cert = int(triad.get("t_cert", 0))
    mm: Optional[Dict[str, object]] = None
    if T >= 2 and N >= 2:
        try:
            mm = extract_multimode_spectrum_data(
                Z_cf,
                speakers,
                rounds,
                feature_names,
                max_modes=4,
                horizon=12,
                seed=seed,
            )
        except (ValueError, np.linalg.LinAlgError):
            mm = None

    if mm is None:
        return {
            "lambda_2": base_l2,
            "t_cert": base_t_cert,
            "k_star_by_round": list(k_star_by_round),
            "terminal_eigenvalues": list(rigor_data.get("terminal_eigenvalues") or []),
            "prefix_spectra": [],
            "mode_trajectories": [],
            "mode_argument_trajectories": [],
            "bifurcation_warnings": [],
            "transient_growth": {
                "steps": [],
                "operator_norms": [],
                "asymptotic_envelope": [],
                "amplification_ratios": [],
                "peak_operator_norm": 1.0,
                "peak_operator_step": 0,
                "peak_amplification_factor": 1.0,
                "peak_amplification_step": 0,
                "has_transient_overshoot": False,
                "non_normality_index": 0.0,
            },
            "oscillatory_modes": [],
            "terminal_oscillatory_modes": [],
            "terminal_monotonic_modes": [],
            "terminal_lambda_2": round(base_l2, 4),
            "terminal_spectral_gap": None,
            "eval_rounds": [],
            "rounds": [int(r) for r in rounds],
            "max_modes": 4,
            "horizon": 12,
        }

    osc_modes = _round_nested(mm.get("terminal_oscillatory_modes") or [], 4)
    return {
        "lambda_2": base_l2,
        "t_cert": base_t_cert,
        "k_star_by_round": list(k_star_by_round),
        "terminal_eigenvalues": _round_nested(
            mm.get("terminal_eigenvalues") or rigor_data.get("terminal_eigenvalues") or [], 4
        ),
        "prefix_spectra": _round_nested(mm.get("prefix_spectra") or [], 4),
        "mode_trajectories": _round_nested(mm.get("mode_trajectories") or [], 4),
        "mode_argument_trajectories": _round_nested(mm.get("mode_argument_trajectories") or [], 4),
        "bifurcation_warnings": _round_nested(mm.get("bifurcation_warnings") or [], 4),
        "transient_growth": _round_nested(mm.get("transient_growth") or {}, 4),
        "oscillatory_modes": osc_modes,
        "terminal_oscillatory_modes": osc_modes,
        "terminal_monotonic_modes": _round_nested(mm.get("terminal_monotonic_modes") or [], 4),
        "terminal_lambda_2": _round_nested(mm.get("terminal_lambda_2"), 4),
        "terminal_spectral_gap": _round_nested(mm.get("terminal_spectral_gap"), 4),
        "eval_rounds": [int(r) for r in (mm.get("eval_rounds") or [])],
        "rounds": [int(r) for r in (mm.get("rounds") or rounds)],
        "max_modes": int(mm.get("max_modes", 4)),
        "horizon": int(mm.get("horizon", 12)),
    }


def _build_basins_lens(
    Z_raw: np.ndarray,
    speakers: Sequence[str],
    rounds: Sequence[int],
    feature_names: Sequence[str],
    short_speakers: Sequence[str],
    speaker_colors: Sequence[str],
    seed: int = 42,
) -> Dict[str, object]:
    T, N, _ = Z_raw.shape
    raw_basins: Optional[Dict[str, object]] = None
    if T >= 2 and N >= 2:
        try:
            from klens.vis_basins import extract_koopman_basins_data

            raw_basins = extract_koopman_basins_data(
                Z_raw,
                speakers,
                rounds,
                feature_names,
                grid_res=20,
                seed=seed,
            )
            if (
                raw_basins is not None
                and raw_basins.get("Vx") is not None
                and np.asarray(raw_basins["Vx"]).size > 0
            ):
                from klens.helmholtz import decompose_vector_field

                h_full = decompose_vector_field(
                    np.asarray(raw_basins["Vx"], dtype=float),
                    np.asarray(raw_basins["Vy"], dtype=float),
                    np.asarray(raw_basins["grid_x"], dtype=float),
                    np.asarray(raw_basins["grid_y"], dtype=float),
                    np.asarray(raw_basins["trajectories_2d"], dtype=float),
                    appeared_mask=np.asarray(raw_basins["appeared_mask"], dtype=bool),
                    lambda_2=(
                        float(raw_basins["lambda_2"])
                        if raw_basins.get("lambda_2") is not None
                        else None
                    ),
                    n_rounds=T,
                    round_id=int(rounds[-1]) if rounds else T,
                    extract_streamlines=True,
                )
                raw_basins["helmholtz"] = h_full.to_payload(include_grids=True, decimals=4)
        except (ImportError, ValueError, np.linalg.LinAlgError):
            raw_basins = None

    if raw_basins is None:
        return {
            "grid_x": [],
            "grid_y": [],
            "Vx": [],
            "Vy": [],
            "divergence": [],
            "speed": [],
            "radial_velocity_grid": [],
            "explained_variance_ratio": [0.0, 0.0],
            "trajectories_2d": [],
            "centroid_2d": [],
            "terminal_centroid_2d": [0.0, 0.0],
            "appeared_mask": [],
            "speakers": list(speakers),
            "short_speakers": list(short_speakers),
            "rounds": [int(r) for r in rounds],
            "orthogonal_speaker": speakers[0] if speakers else None,
            "orthogonal_idx": 0 if speakers else None,
            "orthogonal_z_score": 0.0,
            "is_statistically_orthogonal": False,
            "lambda_2": 0.0,
            "t_cert": 0,
            "koopman_walk_forward_error": None,
            "koopman_fit_confidence": 0.0,
            "mean_divergence": 0.0,
            "center_divergence": 0.0,
            "contractive_area_fraction": 0.0,
            "radial_profile": {"radii": [], "mean_v_rad": [], "std_v_rad": [], "counts": []},
            "speaker_displacements": [],
            "displacement_fidelity": {"mean_cosine": 0.0, "relative_error": 0.0, "is_causal": False},
            "poles": {
                "pc1_neg": "Pole A",
                "pc1_pos": "Pole B",
                "pc2_neg": "Axis 2 (-)",
                "pc2_pos": "Axis 2 (+)",
            },
            "is_stationary": True,
        }

    displacements: List[Dict[str, object]] = []
    for entry in raw_basins.get("speaker_displacements") or []:
        item = dict(entry)
        s_idx = int(item.get("speaker_idx", 0))
        item["speaker_id"] = s_idx
        item["color"] = speaker_colors[s_idx] if 0 <= s_idx < len(speaker_colors) else "#94a3b8"
        displacements.append(item)

    compact = {
        "grid_x": raw_basins["grid_x"],
        "grid_y": raw_basins["grid_y"],
        "Vx": raw_basins["Vx"],
        "Vy": raw_basins["Vy"],
        "divergence": raw_basins["divergence"],
        "speed": raw_basins["speed"],
        "radial_velocity_grid": raw_basins["radial_velocity_grid"],
        "explained_variance_ratio": raw_basins["explained_variance_ratio"],
        "trajectories_2d": raw_basins["trajectories_2d"],
        "centroid_2d": raw_basins["centroid_2d"],
        "terminal_centroid_2d": raw_basins["terminal_centroid_2d"],
        "appeared_mask": raw_basins["appeared_mask"],
        "speakers": list(raw_basins["speakers"]),
        "short_speakers": list(raw_basins["short_speakers"]),
        "rounds": [int(r) for r in raw_basins["rounds"]],
        "orthogonal_speaker": raw_basins["orthogonal_speaker"],
        "orthogonal_idx": int(raw_basins["orthogonal_idx"]),
        "orthogonal_z_score": raw_basins["orthogonal_z_score"],
        "is_statistically_orthogonal": bool(raw_basins["is_statistically_orthogonal"]),
        "lambda_2": raw_basins["lambda_2"],
        "t_cert": int(raw_basins["t_cert"]),
        "koopman_walk_forward_error": raw_basins["koopman_walk_forward_error"],
        "koopman_fit_confidence": raw_basins["koopman_fit_confidence"],
        "mean_divergence": raw_basins["mean_divergence"],
        "center_divergence": raw_basins["center_divergence"],
        "contractive_area_fraction": raw_basins["contractive_area_fraction"],
        "radial_profile": raw_basins["radial_profile"],
        "speaker_displacements": displacements,
        "displacement_fidelity": raw_basins["displacement_fidelity"],
        "poles": dict(raw_basins["poles"]),
        "is_stationary": bool(raw_basins["is_stationary"]),
        "helmholtz": raw_basins.get("helmholtz"),
    }
    return _round_nested(compact, 4)


def _build_leverage_lens(
    Z_raw: np.ndarray,
    speakers: Sequence[str],
    rounds: Sequence[int],
    feature_names: Sequence[str],
    spoken_mask: np.ndarray,
    short_speakers: Sequence[str],
    speaker_colors: Sequence[str],
    k_star_full: float,
    loo_delta_k_star: Sequence[float],
    mode_loadings: Dict[str, object],
    triad: Dict[str, object],
    seed: int = 42,
) -> Dict[str, object]:
    T, N, _ = Z_raw.shape
    vis_lev: Optional[Dict[str, object]] = None
    if T >= 2 and N >= 2:
        try:
            vis_lev = extract_spectral_leverage_data(
                Z_raw,
                speakers,
                rounds,
                feature_names,
                seed=seed,
                spoken_mask=spoken_mask,
            )
        except (ValueError, np.linalg.LinAlgError):
            vis_lev = None

    base_l2_fallback = float(triad.get("lambda_2", 0.0))
    base_tc_fallback = int(triad.get("t_cert", 0))

    if vis_lev is None:
        return {
            "k_star_full": k_star_full,
            "base_lambda_2": round(base_l2_fallback, 4),
            "base_t_cert": base_tc_fallback,
            "base_k_star": round(float(k_star_full), 4),
            "loo_skipped": True,
            "quadrant_counts": {
                "Principled Holdout": 0,
                "Keystone Stabilizer": 0,
                "Pure Friction": 0,
                "Redundant Echo": N,
            },
            "lead_lag_matrix": [[0.0] * N for _ in range(N)],
            "lead_lag_raw_max": 0.0,
            "edge_terms": [[[] for _ in range(N)] for _ in range(N)],
            "short_names": list(short_speakers),
            "lead_lag_order_indices": list(range(N)),
            "top_transfer_edges": [],
            "speakers": [
                {
                    "speaker_id": i,
                    "speaker": speakers[i],
                    "short_name": short_speakers[i],
                    "color": speaker_colors[i],
                    "delta_k_star": float(loo_delta_k_star[i]),
                    "mode_loading_l2": float(mode_loadings.get(speakers[i], 0.0)),
                    "delta_lambda_2": 0.0,
                    "loo_lambda_2": round(base_l2_fallback, 4),
                    "loo_t_cert": base_tc_fallback,
                    "loo_k_star": round(float(k_star_full), 4),
                    "quadrant": "Redundant Echo",
                    "activity_ratio": round(float(spoken_mask[:, i].sum()) / float(max(1, T)), 4),
                    "active_rounds": int(spoken_mask[:, i].sum()),
                    "impact_score": 0.0,
                    "outgoing_transfer": 0.0,
                    "incoming_transfer": 0.0,
                    "net_framing_lead": 0.0,
                }
                for i in range(N)
            ],
        }

    baseline = dict(vis_lev["baseline"])
    raw_entries = list(vis_lev["speaker_leverage"])
    raw_edge_terms = vis_lev["lead_lag_terms"]
    cleaned_edge_terms = [
        [_clean_term_list(raw_edge_terms[i][j]) for j in range(N)]
        for i in range(N)
    ]
    cleaned_top_edges: List[Dict[str, object]] = []
    for edge in vis_lev.get("top_transfer_edges") or []:
        item = dict(edge)
        item["terms"] = _clean_term_list(item.get("terms"))
        cleaned_top_edges.append(item)

    spk_rows: List[Dict[str, object]] = []
    for i in range(N):
        ev = raw_entries[i]
        spk_rows.append(
            {
                "speaker_id": i,
                "speaker": speakers[i],
                "short_name": short_speakers[i],
                "color": speaker_colors[i],
                "delta_k_star": float(loo_delta_k_star[i]),
                "mode_loading_l2": float(mode_loadings.get(speakers[i], 0.0)),
                "delta_lambda_2": round(float(ev["delta_lambda_2"]), 4),
                "loo_lambda_2": round(float(ev["loo_lambda_2"]), 4),
                "loo_t_cert": int(ev["loo_t_cert"]),
                "loo_k_star": round(float(ev["loo_k_star"]), 4),
                "quadrant": str(ev["quadrant"]),
                "activity_ratio": round(float(ev["activity_ratio"]), 4),
                "active_rounds": int(ev["active_rounds"]),
                "impact_score": round(float(ev["impact_score"]), 4),
                "outgoing_transfer": round(float(ev["outgoing_transfer"]), 4),
                "incoming_transfer": round(float(ev["incoming_transfer"]), 4),
                "net_framing_lead": round(float(ev["net_framing_lead"]), 4),
            }
        )

    return {
        "k_star_full": k_star_full,
        "base_lambda_2": round(float(baseline["lambda_2"]), 4),
        "base_t_cert": int(baseline["t_cert"]),
        "base_k_star": round(float(baseline["k_star"]), 4),
        "loo_skipped": bool(baseline["loo_skipped"]),
        "quadrant_counts": dict(vis_lev["quadrant_counts"]),
        "lead_lag_matrix": _round_nested(vis_lev["lead_lag_matrix"], 4),
        "lead_lag_raw_max": round(float(vis_lev["lead_lag_raw_max"]), 4),
        "edge_terms": cleaned_edge_terms,
        "short_names": list(vis_lev["short_speakers"]),
        "lead_lag_order_indices": [int(idx) for idx in vis_lev["lead_lag_order_indices"]],
        "top_transfer_edges": _round_nested(cleaned_top_edges, 4),
        "speakers": spk_rows,
    }


def _build_narrative_lens(
    processor: LiveTranscriptStreamProcessor,
    Z_raw: np.ndarray,
    spoken_mask: np.ndarray,
    present_mask: np.ndarray,
    speakers: Sequence[str],
    rounds: Sequence[int],
    feature_names: Sequence[str],
    ortho_idx: Optional[int],
    round_clusters: List[List[dict]],
    round_claims: Dict[int, Dict[str, str]],
    spk_to_id: Dict[str, int],
    speaker_colors: Sequence[str],
) -> Dict[str, object]:
    T, N, _ = Z_raw.shape
    raw_active = spoken_mask & (np.linalg.norm(Z_raw, axis=2) > 1e-12)
    nar: Optional[Dict[str, object]] = None
    if T >= 1 and N >= 1:
        try:
            nar = _extract_narrative_dynamics(
                source=processor,
                Z=Z_raw,
                active_mask=raw_active,
                has_spoken_mask=present_mask,
                speakers=speakers,
                rounds=rounds,
                feature_names=feature_names,
                rogue_idx=ortho_idx,
                round_clusters=round_clusters,
                round_claims=round_claims,
            )
        except (ValueError, np.linalg.LinAlgError):
            nar = None

    if nar is None:
        return {
            "speaker_profiles": [],
            "med_concession": 0.0,
            "med_influence": 0.0,
            "concept_transfers": [],
            "phase_rounds": [],
            "mid_k_star": 1.0,
            "mid_velocity": 0.0,
            "catalyst_events": [],
        }

    profiles: List[Dict[str, object]] = []
    for prof in nar.get("speaker_profiles") or []:
        item = dict(prof)
        s_id = spk_to_id.get(str(item.get("speaker", "")))
        item["speaker_id"] = s_id
        item["color"] = speaker_colors[s_id] if s_id is not None else "#94a3b8"
        item["signature_terms"] = _clean_term_list(item.get("signature_terms"))
        profiles.append(item)

    transfers: List[Dict[str, object]] = []
    for tr in nar.get("concept_transfers") or []:
        item = dict(tr)
        item["from_speaker_id"] = spk_to_id.get(str(item.get("from_speaker", "")))
        item["to_speaker_id"] = spk_to_id.get(str(item.get("to_speaker", "")))
        item["terms"] = _clean_term_list(item.get("terms"))
        transfers.append(item)

    phases: List[Dict[str, object]] = []
    for pr in nar.get("phase_rounds") or []:
        item = dict(pr)
        item["dominant_terms"] = _clean_term_list(item.get("dominant_terms"))
        item["surge_terms"] = _clean_term_list(item.get("surge_terms"))
        phases.append(item)

    catalysts: List[Dict[str, object]] = []
    for ce in nar.get("catalyst_events") or []:
        item = dict(ce)
        s_id = spk_to_id.get(str(item.get("speaker", "")))
        item["speaker_id"] = s_id
        item["color"] = speaker_colors[s_id] if s_id is not None else "#94a3b8"
        item["bridge_terms"] = _clean_term_list(item.get("bridge_terms"))
        catalysts.append(item)

    return _round_nested(
        {
            "speaker_profiles": profiles,
            "med_concession": nar.get("med_concession", 0.0),
            "med_influence": nar.get("med_influence", 0.0),
            "concept_transfers": transfers,
            "phase_rounds": phases,
            "mid_k_star": nar.get("mid_k_star", 1.0),
            "mid_velocity": nar.get("mid_velocity", 0.0),
            "catalyst_events": catalysts,
        },
        4,
    )


def _build_fields_and_envelopes_lenses(
    Z_cf: np.ndarray,
    speakers: Sequence[str],
    rounds: Sequence[int],
    feature_names: Sequence[str],
    ortho_idx: Optional[int],
    ortho_name: Optional[str],
    k_star_by_round: Sequence[float],
    speaker_colors: Sequence[str],
    seed: int = 42,
) -> Tuple[Dict[str, object], Dict[str, object]]:
    T, N, d = Z_cf.shape
    short_names = _short_speaker_labels(speakers, max_len=12)
    short_map = dict(zip(speakers, short_names))

    fdata: Optional[Dict[str, object]] = None
    field_vectors: List[np.ndarray] = []
    if T >= 1 and N >= 1:
        try:
            fdata = _extract_concept_fields_3d(
                Z_cf,
                speakers,
                rounds,
                feature_names,
                max_fields=5,
                grid_res=20,
                seed=seed,
                _return_vectors=True,
            )
            field_vectors = list(fdata.pop("_field_vectors", []))
        except (ValueError, np.linalg.LinAlgError):
            fdata = None
            field_vectors = []

    if fdata is None:
        empty_bounds = {
            "min_x": -1.0,
            "max_x": 1.0,
            "min_y": -1.0,
            "max_y": 1.0,
            "min_z": -1.0,
            "max_z": 1.0,
        }
        empty_fields: Dict[str, object] = {
            "explained_variance_ratio": [0.0, 0.0, 0.0],
            "bounds_3d": empty_bounds,
            "grid_x": [],
            "grid_y": [],
            "fields": [],
            "field_grids": [],
            "spatial_overlap_matrix": [],
            "orientation_cosine_matrix": [],
            "orientation_angle_deg_matrix": [],
            "centroid_distance_3d_matrix": [],
            "speaker_3d_rounds": [],
            "centroid_3d": [],
        }
        empty_envelopes: Dict[str, object] = {
            "fields": [],
            "bounds_3d": empty_bounds,
            "explained_variance_ratio": [0.0, 0.0, 0.0],
            "rounds": [int(r) for r in rounds],
            "speakers": list(speakers),
            "short_speakers": short_names,
            "orthogonal_speaker": ortho_name,
            "orthogonal_idx": ortho_idx,
            "speaker_order": list(range(N)),
            "strata_order": [],
            "angular_order": [],
            "speaker_profiles": [],
            "focal_groups": [],
            "final_overlap_matrix": [],
            "ordered_overlap_matrix": [],
            "round_mean_overlap": [],
            "round_k_star": [round(float(v), 3) for v in k_star_by_round],
        }
        return empty_fields, empty_envelopes

    fields = list(fdata["fields"])
    K = len(fields)

    active_mask = np.linalg.norm(Z_cf, axis=2) > 1e-12
    has_spoken_mask = np.maximum.accumulate(active_mask, axis=0)
    Z_carried = np.array(Z_cf, copy=True, dtype=float)
    for i in range(N):
        last_vec = None
        for t in range(T):
            if active_mask[t, i]:
                last_vec = Z_cf[t, i]
            elif last_vec is not None:
                Z_carried[t, i] = last_vec

    A_hat = np.zeros((T, N, K), dtype=float)
    if K > 0 and d > 0 and field_vectors:
        F_mat = np.column_stack(field_vectors)
        A_raw = np.maximum(0.0, Z_carried @ F_mat)
        row_sums = A_raw.sum(axis=2, keepdims=True)
        for t in range(T):
            for i in range(N):
                if has_spoken_mask[t, i]:
                    if row_sums[t, i, 0] > 1e-12:
                        A_hat[t, i] = A_raw[t, i] / row_sums[t, i, 0]
                    else:
                        A_hat[t, i] = np.full(K, 1.0 / K, dtype=float)

    A_init = np.zeros((N, K), dtype=float)
    for i in range(N):
        for t in range(T):
            if has_spoken_mask[t, i]:
                A_init[i] = A_hat[t, i]
                break
    A_final = A_hat[-1] if T > 0 else np.zeros((N, K), dtype=float)

    def _overlap_mat(M: np.ndarray) -> np.ndarray:
        n_m = M.shape[0]
        ov = np.zeros((n_m, n_m), dtype=float)
        for a in range(n_m):
            ov[a, a] = 1.0 if M[a].sum() > 1e-9 else 0.0
            for b in range(a + 1, n_m):
                val = (
                    float(np.sum(np.minimum(M[a], M[b])))
                    if (M[a].sum() > 1e-9 and M[b].sum() > 1e-9)
                    else 0.0
                )
                ov[a, b] = ov[b, a] = float(np.clip(val, 0.0, 1.0))
        return ov

    final_overlap = _overlap_mat(A_final)
    round_mean_overlap: List[float] = []
    for t in range(T):
        ov_t = _overlap_mat(A_hat[t])
        spoken_idx = [i for i in range(N) if has_spoken_mask[t, i]]
        if len(spoken_idx) >= 2:
            vals = [
                ov_t[spoken_idx[a], spoken_idx[b]]
                for a in range(len(spoken_idx))
                for b in range(a + 1, len(spoken_idx))
            ]
            round_mean_overlap.append(round(float(np.mean(vals)), 4))
        else:
            round_mean_overlap.append(1.0)
    round_k_star = [round(float(v), 3) for v in k_star_by_round]

    order: List[int] = []
    if N > 0:
        remaining = list(range(N))
        cur = int(np.argmax(final_overlap.mean(axis=1)))
        order.append(cur)
        remaining.remove(cur)
        while remaining:
            nxt = max(remaining, key=lambda j: final_overlap[order[-1], j])
            order.append(nxt)
            remaining.remove(nxt)

    speaker_profiles: List[Dict[str, object]] = []
    for i, spk in enumerate(speakers):
        p_init = A_init[i]
        p_fin = A_final[i]
        sharpness = float(np.sum(p_fin ** 2)) if p_fin.sum() > 1e-9 else 0.0
        shift_tv = (
            float(0.5 * np.sum(np.abs(p_fin - p_init)))
            if (p_fin.sum() > 1e-9 and p_init.sum() > 1e-9)
            else 0.0
        )
        primary_idx = int(np.argmax(p_fin)) if K > 0 and p_fin.sum() > 1e-9 else 0
        span_layers = int(np.sum(p_fin >= 0.15))
        speaker_profiles.append(
            {
                "speaker": spk,
                "short_speaker": short_map[spk],
                "speaker_idx": i,
                "speaker_id": i,
                "color": speaker_colors[i] if i < len(speaker_colors) else "#94a3b8",
                "is_orthogonal": bool(ortho_idx is not None and i == ortho_idx),
                "initial_profile": np.round(p_init, 4).tolist(),
                "final_profile": np.round(p_fin, 4).tolist(),
                "round_profiles": np.round(A_hat[:, i, :], 4).tolist(),
                "sharpness": round(sharpness, 4),
                "shift_tv": round(shift_tv, 4),
                "primary_field_idx": primary_idx,
                "primary_field_label": fields[primary_idx]["label"] if K > 0 else "None",
                "span_layers": span_layers,
            }
        )

    non_ortho = [i for i in range(N) if i != ortho_idx and has_spoken_mask[-1, i]]
    focal_groups: List[Dict[str, object]] = []
    if non_ortho:
        anchor_i = max(non_ortho, key=lambda i: float(np.mean([final_overlap[i, j] for j in non_ortho])))
        prim_members = [i for i in non_ortho if final_overlap[anchor_i, i] >= 0.65]
        if not prim_members:
            prim_members = [anchor_i]
        prim_prof_rounds = A_hat[:, prim_members, :].mean(axis=1)
        focal_groups.append(
            {
                "group_id": "primary",
                "name": "Primary Coalition",
                "color": "#2563eb",
                "members": [speakers[i] for i in prim_members],
                "short_members": ", ".join(short_map[speakers[i]] for i in prim_members[:4])
                + ("..." if len(prim_members) > 4 else ""),
                "round_profiles": np.round(prim_prof_rounds, 4).tolist(),
                "final_profile": np.round(prim_prof_rounds[-1], 4).tolist(),
            }
        )

        rem_non_ortho = [i for i in non_ortho if i not in prim_members]
        if rem_non_ortho:
            opp_anchor = min(
                rem_non_ortho,
                key=lambda i: float(np.sum(np.minimum(A_final[i], prim_prof_rounds[-1]))),
            )
            opp_members = [i for i in rem_non_ortho if final_overlap[opp_anchor, i] >= 0.62]
            if not opp_members:
                opp_members = [opp_anchor]
            opp_prof_rounds = A_hat[:, opp_members, :].mean(axis=1)
            focal_groups.append(
                {
                    "group_id": "opposing",
                    "name": "Counter Coalition",
                    "color": "#059669",
                    "members": [speakers[i] for i in opp_members],
                    "short_members": ", ".join(short_map[speakers[i]] for i in opp_members[:4])
                    + ("..." if len(opp_members) > 4 else ""),
                    "round_profiles": np.round(opp_prof_rounds, 4).tolist(),
                    "final_profile": np.round(opp_prof_rounds[-1], 4).tolist(),
                }
            )

    if ortho_idx is not None and 0 <= ortho_idx < N and has_spoken_mask[-1, ortho_idx]:
        ortho_prof_rounds = A_hat[:, ortho_idx, :]
        focal_groups.append(
            {
                "group_id": "orthogonal",
                "name": f"Orthogonal ({short_map[speakers[ortho_idx]]})",
                "color": "#dc2626",
                "members": [speakers[ortho_idx]],
                "short_members": short_map[speakers[ortho_idx]],
                "round_profiles": np.round(ortho_prof_rounds, 4).tolist(),
                "final_profile": np.round(ortho_prof_rounds[-1], 4).tolist(),
            }
        )

    strata_order = sorted(range(K), key=lambda m: -fields[m]["center"][2])
    angular_order = sorted(range(K), key=lambda m: math.atan2(fields[m]["center"][1], fields[m]["center"][0]))
    ordered_overlap = final_overlap[np.ix_(order, order)] if N > 0 else final_overlap

    envelopes_data: Dict[str, object] = {
        "fields": fields,
        "bounds_3d": fdata["bounds_3d"],
        "explained_variance_ratio": fdata["explained_variance_ratio"],
        "rounds": [int(r) for r in rounds],
        "speakers": list(speakers),
        "short_speakers": short_names,
        "orthogonal_speaker": ortho_name,
        "orthogonal_idx": ortho_idx,
        "speaker_order": order,
        "strata_order": strata_order,
        "angular_order": angular_order,
        "speaker_profiles": speaker_profiles,
        "focal_groups": focal_groups,
        "final_overlap_matrix": np.round(final_overlap, 4).tolist(),
        "ordered_overlap_matrix": np.round(ordered_overlap, 4).tolist(),
        "round_mean_overlap": round_mean_overlap,
        "round_k_star": round_k_star,
    }
    return _round_nested(fdata, 4), _round_nested(envelopes_data, 4)


def _build_shortcut_lens(
    Z_cf: np.ndarray,
    rounds: Sequence[int],
    present_mask: np.ndarray,
) -> Dict[str, object]:
    T, N, _ = Z_cf.shape
    resolved_rounds = [int(r) for r in rounds]
    if T < 2 or N < 2:
        return {
            "rounds": resolved_rounds,
            "shortcut_idx": 0,
            "shortcut_round": resolved_rounds[0] if resolved_rounds else 1,
            "blend_alpha": 0.35,
            "base_lambda_2": 0.0,
            "short_lambda_2": 0.0,
            "base_t_cert": 0,
            "short_t_cert": 0,
            "base_norms": [],
            "short_norms": [],
            "terminal_reduction_pct": 0.0,
            "sweep": [],
        }

    t0 = min(T - 1, max(1, T // 2))
    shortcut_round = resolved_rounds[t0] if t0 < len(resolved_rounds) else resolved_rounds[-1]
    alphas = (0.15, 0.35, 0.55)
    sweep: List[Dict[str, object]] = []
    primary_sim: Optional[Dict[str, object]] = None
    primary_red_pct = 0.0

    for alpha in alphas:
        try:
            sim = simulate_centroid_blending_counterfactual(
                Z=Z_cf,
                shortcut_round_idx=t0,
                blend_alpha=alpha,
                active_mask=present_mask,
            )
        except (ValueError, np.linalg.LinAlgError):
            continue
        b_norms = [round(float(v), 4) for v in sim["base_norms"]]
        s_norms = [round(float(v), 4) for v in sim["short_norms"]]
        b_term = float(sim["base_norms"][-1]) if sim["base_norms"] else 0.0
        s_term = float(sim["short_norms"][-1]) if sim["short_norms"] else 0.0
        red_pct = round(100.0 * (b_term - s_term) / b_term, 2) if b_term > 1e-12 else 0.0
        sweep.append(
            {
                "alpha": round(float(alpha), 4),
                "short_lambda_2": round(float(sim["short_lambda_2"]), 4),
                "short_t_cert": int(sim["short_t_cert"]),
                "short_norms": s_norms,
                "terminal_reduction_pct": red_pct,
            }
        )
        if abs(alpha - 0.35) < 1e-9:
            primary_sim = sim
            primary_red_pct = red_pct

    if primary_sim is None:
        return {
            "rounds": resolved_rounds,
            "shortcut_idx": t0,
            "shortcut_round": shortcut_round,
            "blend_alpha": 0.35,
            "base_lambda_2": 0.0,
            "short_lambda_2": 0.0,
            "base_t_cert": 0,
            "short_t_cert": 0,
            "base_norms": [],
            "short_norms": [],
            "terminal_reduction_pct": 0.0,
            "sweep": sweep,
        }

    return {
        "rounds": resolved_rounds,
        "shortcut_idx": int(primary_sim["shortcut_idx"]),
        "shortcut_round": shortcut_round,
        "blend_alpha": 0.35,
        "base_lambda_2": round(float(primary_sim["base_lambda_2"]), 4),
        "short_lambda_2": round(float(primary_sim["short_lambda_2"]), 4),
        "base_t_cert": int(primary_sim["base_t_cert"]),
        "short_t_cert": int(primary_sim["short_t_cert"]),
        "base_norms": [round(float(v), 4) for v in primary_sim["base_norms"]],
        "short_norms": [round(float(v), 4) for v in primary_sim["short_norms"]],
        "terminal_reduction_pct": primary_red_pct,
        "sweep": sweep,
    }


def _build_diagnostic_lens(
    Z_cf: np.ndarray,
    Z_last: np.ndarray,
    present_mask: np.ndarray,
    speakers: Sequence[str],
    short_speakers: Sequence[str],
    speaker_colors: Sequence[str],
    rounds: Sequence[int],
    ortho_idx: Optional[int],
    ortho_name: Optional[str],
    triad: Dict[str, object],
    rigor_data: Dict[str, object],
    spectrum_data: Dict[str, object],
    leverage_data: Dict[str, object],
    cos_start: np.ndarray,
    cos_end: np.ndarray,
) -> Dict[str, object]:
    T, N, d = Z_cf.shape
    sin_thetas = compute_nnls_subspace_orthogonality([Z_last[i] for i in range(N)]) if N > 0 else []
    conic_angles: List[Dict[str, object]] = []
    for i in range(N):
        sin_v = float(sin_thetas[i]) if i < len(sin_thetas) else 0.0
        ang_deg = math.degrees(math.asin(float(np.clip(sin_v, 0.0, 1.0))))
        conic_angles.append(
            {
                "speaker_id": i,
                "speaker": speakers[i],
                "short_name": short_speakers[i],
                "color": speaker_colors[i],
                "sin_theta": round(sin_v, 4),
                "angle_deg": round(ang_deg, 2),
                "is_orthogonal": bool(ortho_idx is not None and i == ortho_idx),
            }
        )

    if T > 0 and N > 0 and d > 0:
        Delta_flat, _ = _compute_centered_delta(Z_cf, active_mask=present_mask)
        dis_norms = [round(float(np.linalg.norm(Delta_flat[t])), 4) for t in range(T)]
        Delta_3d = Delta_flat.reshape(T, N, d)
        agent_dist = np.linalg.norm(Delta_3d, axis=2).T
        agent_dis_norms = [[round(float(agent_dist[i, t]), 4) for t in range(T)] for i in range(N)]
        mean_dists = agent_dist.mean(axis=1)
        rogue_threshold = float(np.median(mean_dists) + 1.2 * np.std(mean_dists))
        non_ortho = [i for i in range(N) if i != ortho_idx]
        med_non_ortho = float(np.median(mean_dists[non_ortho])) if non_ortho else 1.0
        outlier_score = (
            float(mean_dists[ortho_idx] / (med_non_ortho if med_non_ortho > 1e-6 else 1.0))
            if (ortho_idx is not None and 0 <= ortho_idx < N)
            else 1.0
        )
        delta_final = Z_last - Z_last.mean(axis=0)
        delta_cos_end = _unit_cosine_matrix(delta_final)
    else:
        dis_norms = []
        agent_dis_norms = [[] for _ in range(N)]
        rogue_threshold = 0.0
        outlier_score = 1.0
        delta_cos_end = np.zeros((N, N), dtype=float)

    l2_val = float(triad.get("lambda_2", 0.0))
    t_cert_val = int(triad.get("t_cert", 0))
    nonzero_norms = [v for v in dis_norms if v > 1e-12]
    d0_norm = (
        float(dis_norms[0])
        if (dis_norms and dis_norms[0] > 1e-12)
        else (float(nonzero_norms[0]) if nonzero_norms else 0.0)
    )
    d_term = float(dis_norms[-1]) if dis_norms else 0.0

    forward_horizon = [
        {
            "k": k,
            "projected": round(float((l2_val ** k) * d0_norm), 4),
            "from_terminal": round(float((l2_val ** k) * d_term), 4),
            "decay_factor": round(float(l2_val ** k), 4),
        }
        for k in range(9)
    ]

    raw_eigs = list(spectrum_data.get("terminal_eigenvalues") or rigor_data.get("terminal_eigenvalues") or [])
    eigen_spectrum = [
        {
            "re": round(float(ev.get("real", ev.get("re", 0.0))), 4),
            "im": round(float(ev.get("imag", ev.get("im", 0.0))), 4),
            "mag": round(float(ev.get("mag", 0.0)), 4),
            "is_bias": bool(ev.get("is_bias", False)),
            "is_subdominant": bool(ev.get("is_subdominant", False)),
        }
        for ev in raw_eigs
    ]

    pruned_l2 = round(l2_val, 4)
    pruned_tc = t_cert_val
    lev_spks = leverage_data.get("speakers") or []
    if ortho_idx is not None and 0 <= ortho_idx < len(lev_spks):
        pruned_l2 = round(float(lev_spks[ortho_idx].get("loo_lambda_2", l2_val)), 4)
        pruned_tc = int(lev_spks[ortho_idx].get("loo_t_cert", t_cert_val))

    return {
        "rounds": [int(r) for r in rounds],
        "lambda_2": round(l2_val, 4),
        "t_cert": t_cert_val,
        "epsilon": 0.05,
        "d0_norm": round(d0_norm, 4),
        "orthogonal_speaker_id": ortho_idx,
        "orthogonal_speaker": ortho_name,
        "orthogonal_threshold": round(rogue_threshold, 4),
        "outlier_score": round(outlier_score, 4),
        "pruned_lambda_2": pruned_l2,
        "pruned_t_cert": pruned_tc,
        "conic_angles": conic_angles,
        "forward_horizon": forward_horizon,
        "disagreement_norms": dis_norms,
        "agent_disagreement_norms": agent_dis_norms,
        "cos_start": np.round(cos_start, 4).tolist(),
        "cos_end": np.round(cos_end, 4).tolist(),
        "delta_cos_end": np.round(delta_cos_end, 4).tolist(),
        "eigen_spectrum": eigen_spectrum,
    }


def build_klens_bundle(
    processor: LiveTranscriptStreamProcessor,
    *,
    title: Optional[str] = None,
    domain: str = "dialogue",
    cli_command: str = "",
    encoder_meta: Optional[Dict[str, object]] = None,
    threshold_mode: Optional[str] = None,
    cast_filter: Optional[Dict[str, object]] = None,
    narrator_mode: str = "context_only",
    analysis_id: Optional[str] = None,
    source_id: Optional[str] = None,
    segments: Optional[Sequence[Dict[str, object]]] = None,
    scenes: Optional[Sequence[Dict[str, object]]] = None,
    context_blocks: Optional[Sequence[Dict[str, object]]] = None,
    all_turns: Optional[Sequence[TranscriptTurn]] = None,
) -> Dict[str, object]:
    if processor.latest_state is None:
        if processor.transcript_buffer:
            max_r = max(t.round_id for t in processor.transcript_buffer)
            processor.process_round_event(max_r)
        if processor.latest_state is None:
            raise ValueError("Processor has insufficient history (< 2 rounds or < 2 speakers) to build bundle.")

    state: InteractionState = processor.latest_state
    Z_raw = state.Z_raw
    Z_cf = state.Z_cf
    spoken_mask = state.spoken_mask
    present_mask = state.present_mask
    rounds = list(state.rounds)
    speakers = list(state.speakers)
    feature_names = list(state.feature_names)
    T, N, d = Z_cf.shape
    seed = int(processor.hierarchical_config.seed)
    solver = str(processor.hierarchical_config.solver)
    resolved_threshold_mode = threshold_mode or processor.threshold_mode
    resolved_title = title or "KLens Deliberation"
    resolved_turns = list(all_turns) if all_turns is not None else list(processor.transcript_buffer)

    if source_id is None:
        source_id = _sha256_canonical([(int(t.round_id), str(t.speaker), str(t.text)) for t in resolved_turns])

    resolved_enc_meta = dict(encoder_meta or {})
    if not resolved_enc_meta:
        enc_obj = getattr(processor, "encoder", None)
        if getattr(enc_obj, "latest_stance_matrix", None) is not None or hasattr(enc_obj, "nli_scorer"):
            inferred_mode = "hybrid"
        elif getattr(enc_obj, "is_dense", False):
            inferred_mode = "dense"
        else:
            inferred_mode = "tfidf"
        resolved_enc_meta = {
            "mode": inferred_mode,
            "backbone": state.encoder_metadata.get("backbone"),
            "precision": state.encoder_metadata.get("precision"),
            "encoder_class": state.encoder_metadata.get("encoder_class", type(processor.encoder).__name__),
        }
    resolved_cast_filter = dict(cast_filter or {"max_manifold_speakers": None, "min_utterances": 1})
    if analysis_id is None:
        analysis_id = _sha256_canonical(
            {
                "source_id": source_id,
                "encoder": resolved_enc_meta,
                "threshold_mode": resolved_threshold_mode,
                "cast_filter": resolved_cast_filter,
                "narrator_mode": narrator_mode,
            }
        )

    dyn = extract_dynamics_manifold_data(
        processor,
        calibration_traces=processor.calibration_traces,
        seed=seed,
    )
    triad = extract_triad_compass_data(
        Z_cf,
        speakers=speakers,
        rounds=rounds,
        feature_names=feature_names,
        seed=seed,
        active_mask=present_mask,
        solver=solver,
    )

    cert = processor.latest_conformal_certificate
    if (
        not cert
        or len(cert.get("deadline_curves") or []) < 7
        or "envelope_rounds" not in cert
        or not cert.get("dictionary_sweep")
    ):
        rho_override = (
            float(processor.latest_metrics.lambda_2_magnitude)
            if processor.latest_metrics is not None
            else None
        )
        conformal_data = extract_conformal_koopman_data(
            Z=Z_cf,
            speakers=speakers,
            rounds=rounds,
            calibration_traces=processor.calibration_traces,
            delta=processor.conformal_config.delta,
            burn_in=processor.conformal_config.burn_in,
            num_rff=processor.conformal_config.num_rff,
            seed=seed,
            dictionary_sweep=processor.conformal_config.dictionary_sweep,
            rho_override=rho_override,
        )
    else:
        conformal_data = dict(cert)

    integrity_data = (
        dict(processor.latest_integrity_audit)
        if processor.latest_integrity_audit is not None
        else extract_deliberation_integrity_data(
            Z=Z_cf,
            speakers=speakers,
            rounds=rounds,
            delta=processor.conformal_config.delta,
            stance_matrix=state.stance_matrix,
            calibration_traces=processor.calibration_traces,
            calibration_stance_matrices=processor.calibration_stance_matrices,
        )
    )

    geometry_audit = (
        dict(processor.latest_geometry_audit)
        if processor.latest_geometry_audit is not None
        else analyze_geometric_relationships(
            state=state,
            records=processor.transcript_buffer,
            seed=seed,
            threshold_mode=resolved_threshold_mode,
        )
    )

    rigor_data = _extract_spectral_rigor_data(Z_cf, speakers, rounds, seed=seed)

    dyn_rounds: List[Dict[str, object]] = list(dyn["rounds"])
    dyn_basins: List[Dict[str, object]] = list(dyn["basins"])
    dyn_speakers: List[Dict[str, object]] = list(dyn["speakers"])
    short_speakers = _short_speaker_labels(speakers, max_len=14)
    speaker_colors = [_SPEAKER_PALETTE[i % len(_SPEAKER_PALETTE)] for i in range(N)]

    Z_display_2d = np.zeros((T, N, 2), dtype=float)
    for t in range(T):
        for i in range(N):
            p = dyn_rounds[t]["speakers"][i]["pos"]
            Z_display_2d[t, i, 0] = float(p[0])
            Z_display_2d[t, i, 1] = float(p[2])

    ortho_name = triad.get("orthogonal_agent_detected")
    ortho_idx = speakers.index(ortho_name) if ortho_name in speakers else None
    round_claims = _extract_round_claims(processor, speakers, rounds)
    round_clusters, flow_inflections = _extract_cluster_events_and_flow(
        source=processor,
        Z=Z_cf,
        Z_display_2d=Z_display_2d,
        active_mask=spoken_mask,
        has_spoken_mask=present_mask,
        speakers=speakers,
        rounds=rounds,
        feature_names=feature_names,
        rogue_idx=ortho_idx,
        round_claims=round_claims,
    )

    spk_to_id = {spk: i for i, spk in enumerate(speakers)}
    speaker_stops = _speaker_stopword_set(speakers)
    utt_by_spk: Dict[int, List[str]] = {i: [] for i in range(N)}
    utt_by_round_spk: Dict[Tuple[int, int], List[str]] = {}
    for turn in processor.transcript_buffer:
        s_idx = spk_to_id.get(str(turn.speaker))
        if s_idx is None:
            continue
        txt = str(turn.text or "").strip()
        if not txt:
            continue
        utt_by_spk[s_idx].append(txt)
        utt_by_round_spk.setdefault((int(turn.round_id), s_idx), []).append(txt)

    flow_columns: List[Dict[str, object]] = []
    for t, c_list in enumerate(round_clusters):
        r_id_t = int(rounds[t])
        raw_cluster_texts: List[List[str]] = []
        for c in c_list:
            m_ids_c = [spk_to_id[m] for m in c["members"] if m in spk_to_id]
            txts_c: List[str] = []
            for mid in m_ids_c:
                txts_c.extend(utt_by_round_spk.get((r_id_t, mid)) or utt_by_spk.get(mid, [])[:3])
            raw_cluster_texts.append(txts_c)
        ctfidf_cluster_terms = (
            _extract_ctfidf_terms(
                raw_cluster_texts,
                top_k=3,
                fallback_prefix="Topic",
                extra_stopwords=speaker_stops,
            )
            if raw_cluster_texts
            else []
        )

        col_clusters: List[Dict[str, object]] = []
        for c_idx, c in enumerate(c_list):
            m_ids = [spk_to_id[m] for m in c["members"] if m in spk_to_id]
            act_ids = [spk_to_id[m] for m in c["active_members"] if m in spk_to_id]
            clean_shared = _clean_term_list(c.get("shared_terms"))
            clean_wedge = _clean_term_list(c.get("wedge_terms"))
            fallback_terms = ctfidf_cluster_terms[c_idx] if c_idx < len(ctfidf_cluster_terms) else []
            if not clean_wedge:
                clean_wedge = list(fallback_terms)
            if not clean_shared:
                clean_shared = list(fallback_terms)
            raw_topic = str(c.get("topic") or "")
            if (
                not raw_topic
                or raw_topic.startswith("Cluster ")
                or raw_topic.lower().startswith("emb_")
                or raw_topic.lower().startswith("feat_")
            ) and clean_wedge:
                resolved_topic = " · ".join(clean_wedge[:2])
            else:
                resolved_topic = raw_topic
            col_clusters.append(
                {
                    "id": c["cluster_id"],
                    "cluster_id": c["cluster_id"],
                    "faction_id": int(c["faction_id"]),
                    "round_id": int(c["round"]),
                    "round_index": int(c["round_idx"]),
                    "members": m_ids,
                    "member_names": list(c["members"]),
                    "speaker_ids": m_ids,
                    "active_speaker_ids": act_ids,
                    "short_members": c["short_members"],
                    "size": len(m_ids),
                    "event_type": c["event_type"],
                    "prev_sources": int(c["prev_sources"]),
                    "is_orthogonal": bool(c["is_orthogonal"]),
                    "topic": resolved_topic,
                    "label": resolved_topic,
                    "shared_terms": clean_shared,
                    "wedge_terms": clean_wedge,
                    "medoid_speaker": c["medoid_speaker"],
                    "medoid_speaker_id": spk_to_id.get(c["medoid_speaker"]),
                    "medoid_claim": c["medoid_claim"],
                    "spread": float(c["spread"]),
                    "badge_id": c["badge_id"],
                }
            )
        flow_columns.append(
            {
                "round_index": t,
                "round_id": int(rounds[t]),
                "clusters": col_clusters,
            }
        )

    flow_transitions: List[Dict[str, object]] = []
    n_merges = 0
    n_splits = 0
    for t in range(T):
        for c in flow_columns[t]["clusters"]:
            if int(c["prev_sources"]) >= 2:
                n_merges += 1
        if t < T - 1:
            outgoing_counts: Dict[str, int] = {}
            for c_src in flow_columns[t]["clusters"]:
                src_set = set(c_src["speaker_ids"])
                for c_dst in flow_columns[t + 1]["clusters"]:
                    shared_ids = sorted(src_set & set(c_dst["speaker_ids"]))
                    if not shared_ids:
                        continue
                    outgoing_counts[c_src["cluster_id"]] = outgoing_counts.get(c_src["cluster_id"], 0) + 1
                    flow_transitions.append(
                        {
                            "from_round_idx": t,
                            "to_round_idx": t + 1,
                            "from_round_index": t,
                            "to_round_index": t + 1,
                            "from_round_id": int(rounds[t]),
                            "to_round_id": int(rounds[t + 1]),
                            "from_cluster": c_src["cluster_id"],
                            "to_cluster": c_dst["cluster_id"],
                            "from_cluster_id": c_src["cluster_id"],
                            "to_cluster_id": c_dst["cluster_id"],
                            "speaker_ids": shared_ids,
                            "speakers": [speakers[idx] for idx in shared_ids],
                            "count": len(shared_ids),
                            "weight": len(shared_ids),
                        }
                    )
            n_splits += sum(1 for cnt in outgoing_counts.values() if cnt >= 2)

    cluster_by_id: Dict[str, Dict[str, object]] = {}
    for col in flow_columns:
        for cl in col["clusters"]:
            cluster_by_id[str(cl["cluster_id"])] = cl

    cleaned_flow_inflections: List[Dict[str, object]] = []
    for ev in flow_inflections:
        item = dict(ev)
        cl = cluster_by_id.get(str(item.get("cluster_id") or ""))
        if cl is not None:
            item["topic"] = cl["topic"]
            item["shared_terms"] = list(cl["shared_terms"])
            item["wedge_terms"] = list(cl["wedge_terms"])
            item["speaker_ids"] = list(cl["speaker_ids"])
        else:
            item["shared_terms"] = _clean_term_list(item.get("shared_terms"))
            item["wedge_terms"] = _clean_term_list(item.get("wedge_terms"))
            item["speaker_ids"] = [spk_to_id[m] for m in item.get("members", []) if m in spk_to_id]
        cleaned_flow_inflections.append(item)

    mean_sim_by_round: List[float] = []
    drift_to_center_by_spk: List[List[Optional[float]]] = [[None] * T for _ in range(N)]
    for t in range(T):
        act_t = np.where(spoken_mask[t])[0]
        if len(act_t) > 0:
            c_t = Z_cf[t, act_t].mean(axis=0)
            for idx_a in act_t:
                drift_to_center_by_spk[int(idx_a)][t] = float(np.linalg.norm(Z_cf[t, idx_a] - c_t))
        if len(act_t) >= 2:
            sim_mat = cosine_similarity(Z_cf[t, act_t])
            triu = sim_mat[np.triu_indices(len(act_t), k=1)]
            mean_sim_by_round.append(float(np.mean(triu)))
        else:
            mean_sim_by_round.append(1.0)

    flow_data = {
        "rounds": rounds,
        "columns": flow_columns,
        "transitions": flow_transitions,
        "inflections": cleaned_flow_inflections,
        "n_merges": int(n_merges),
        "n_splits": int(n_splits),
        "mean_sim_series": mean_sim_by_round,
        "orthogonal_speaker_id": ortho_idx,
    }

    Z_first = np.zeros((N, d), dtype=float)
    Z_last, _ = extract_last_active_states(Z_cf)
    for i in range(N):
        for t in range(T):
            if present_mask[t, i] and float(np.linalg.norm(Z_cf[t, i])) > 1e-12:
                Z_first[i] = Z_cf[t, i]
                break

    cos_start = _unit_cosine_matrix(Z_first)
    cos_end = _unit_cosine_matrix(Z_last)
    angle_end_deg = np.degrees(np.arccos(np.clip(cos_end, -1.0, 1.0)))
    np.fill_diagonal(angle_end_deg, 0.0)

    basin_weights = _compute_basin_weights(dyn_rounds, dyn_basins, present_mask)
    K_basins = len(dyn_basins)
    mean_basin_weights = np.zeros((N, K_basins), dtype=float)
    for i in range(N):
        if K_basins == 0:
            continue
        act = spoken_mask[:, i]
        pres = present_mask[:, i]
        if np.any(act):
            mean_basin_weights[i] = basin_weights[act, i].mean(axis=0)
        elif np.any(pres):
            mean_basin_weights[i] = basin_weights[pres, i].mean(axis=0)
        else:
            mean_basin_weights[i] = 1.0 / float(K_basins)

    basin_overlap_omega = _js_similarity_matrix(mean_basin_weights)
    local_residuals, cluster_assignments, _ = compute_multi_cluster_residuals(
        Z_cf, seed=seed, active_mask=present_mask
    )
    mad_z_isolation, mean_residuals = _compute_mad_z_by_speaker(
        Z_cf, present_mask, seed=seed, local_res=local_residuals
    )

    step_migrations_by_t: List[List[str]] = [[] for _ in range(T)]
    for t_m in range(1, T):
        r_m_id = int(rounds[t_m])
        for mig_str in detect_cluster_migrations(cluster_assignments[t_m - 1 : t_m + 1], speakers):
            step_migrations_by_t[t_m].append(
                re.sub(r"at Round \d+\)$", f"at Round {r_m_id})", mig_str)
            )

    term_present = np.where(present_mask[-1])[0]
    if len(term_present) >= 2:
        k_star_full = float(compute_effective_channels_k_star(Z_cf[-1, term_present]))
    else:
        k_star_full = float(compute_effective_channels_k_star(Z_cf[-1]))

    loo_delta_k_star: List[float] = []
    for i in range(N):
        keep = [j for j in term_present if j != i] if len(term_present) >= 2 else [j for j in range(N) if j != i]
        if len(keep) >= 2:
            k_drop = float(compute_effective_channels_k_star(Z_cf[-1, keep]))
            loo_delta_k_star.append(k_star_full - k_drop)
        else:
            loo_delta_k_star.append(0.0)

    resolved_segments = (
        [dict(s) for s in segments]
        if segments
        else [
            {
                "id": "seg_1",
                "label": resolved_title,
                "round_start": int(rounds[0]),
                "round_end": int(rounds[-1]),
            }
        ]
    )
    resolved_scenes = (
        [dict(sc) for sc in scenes]
        if scenes
        else [
            {
                "id": "sc_1",
                "segment_id": str(resolved_segments[0]["id"]),
                "round_start": int(rounds[0]),
                "round_end": int(rounds[-1]),
                "present_speaker_ids": list(range(N)),
            }
        ]
    )

    all_speaker_names_ordered = list(speakers)
    for t_obj in resolved_turns:
        if t_obj.speaker not in spk_to_id and t_obj.speaker not in all_speaker_names_ordered:
            all_speaker_names_ordered.append(t_obj.speaker)
    full_speaker_id_map = {name: idx for idx, name in enumerate(all_speaker_names_ordered)}

    context_track, block_ids_by_round_spk = _build_context_track(
        all_turns=resolved_turns,
        rounds=rounds,
        speaker_id_map=full_speaker_id_map,
        scenes=resolved_scenes,
        narrator_mode=narrator_mode,
        provided_blocks=context_blocks,
    )

    mode_loadings = dict(triad.get("agent_mode_loadings") or {})
    signed_loadings = dict(triad.get("signed_mode_loadings") or {})
    base_triad_roles = dict(triad.get("agent_triad_roles") or {})
    extended_roles = dict(geometry_audit.get("extended_roles") or {})
    layer2_tags = dict(geometry_audit.get("layer2_tags") or {})

    max_turns = max((int(spoken_mask[:, i].sum()) for i in range(N)), default=1)
    max_tens = max((float(dyn_speakers[i]["mean_tension"]) for i in range(N)), default=1e-6)
    max_ml = max((float(mode_loadings.get(s, 0.0)) for s in speakers), default=1e-6)
    max_loo = max((abs(v) for v in loo_delta_k_star), default=1e-6)

    speaker_entries: List[Dict[str, object]] = []
    for i, spk in enumerate(speakers):
        turns_i = int(spoken_mask[:, i].sum())
        tens_i = float(dyn_speakers[i]["mean_tension"])
        ml_i = float(mode_loadings.get(spk, 0.0))
        signed_ml_i = float(signed_loadings.get(spk, 0.0))
        loo_i = float(loo_delta_k_star[i])

        api_i = (
            0.30 * (turns_i / max(1, max_turns))
            + 0.25 * (tens_i / max(max_tens, 1e-6))
            + 0.25 * (ml_i / max(max_ml, 1e-6))
            + 0.20 * (abs(loo_i) / max(max_loo, 1e-6))
        )
        api_i = float(np.clip(0.10 + 0.90 * api_i, 0.10, 1.0))

        others = [j for j in range(N) if j != i]
        if others:
            ally_id = max(others, key=lambda j: float(cos_end[i, j]))
            antipode_id = min(others, key=lambda j: float(cos_end[i, j]))
            ally_cos = float(cos_end[i, ally_id])
            antipode_deg = float(angle_end_deg[i, antipode_id])
        else:
            ally_id = None
            antipode_id = None
            ally_cos = 1.0
            antipode_deg = 0.0

        sparkline_pull = [float(dyn_rounds[t]["speakers"][i]["tension"]) for t in range(T)]
        spoken_rounds_i = [int(rounds[t]) for t in range(T) if spoken_mask[t, i]]

        speaker_entries.append(
            {
                "id": i,
                "name": spk,
                "short_name": short_speakers[i],
                "aliases": [],
                "color": speaker_colors[i],
                "in_manifold": True,
                "turns_spoken": turns_i,
                "mean_tension": tens_i,
                "api_score": api_i,
                "sparkline_pull": sparkline_pull,
                "spoken_rounds": spoken_rounds_i,
                "mode_loading_l2": ml_i,
                "signed_mode_loading": signed_ml_i,
                "leave_one_out_delta_k_star": loo_i,
                "triad_role": str(extended_roles.get(spk) or base_triad_roles.get(spk, "Consensus")),
                "base_triad_role": str(base_triad_roles.get(spk, "Consensus")),
                "layer2_tags": list(layer2_tags.get(spk, [])),
                "ally_id": ally_id,
                "ally_cos": ally_cos,
                "antipode_id": antipode_id,
                "antipode_angle_deg": antipode_deg,
                "basin_weights_mean": mean_basin_weights[i].tolist() if K_basins > 0 else [],
            }
        )

    for extra_idx, extra_name in enumerate(all_speaker_names_ordered[N:], start=N):
        extra_rounds = sorted({int(t.round_id) for t in resolved_turns if t.speaker == extra_name})
        speaker_entries.append(
            {
                "id": extra_idx,
                "name": extra_name,
                "short_name": extra_name[:14],
                "aliases": [],
                "color": "#94a3b8",
                "in_manifold": False,
                "turns_spoken": sum(1 for t in resolved_turns if t.speaker == extra_name),
                "mean_tension": 0.0,
                "api_score": 0.08,
                "sparkline_pull": [0.0] * T,
                "spoken_rounds": extra_rounds,
                "mode_loading_l2": 0.0,
                "signed_mode_loading": 0.0,
                "leave_one_out_delta_k_star": 0.0,
                "triad_role": "Folded Participant",
                "base_triad_role": "Folded",
                "layer2_tags": [],
                "ally_id": None,
                "ally_cos": 0.0,
                "antipode_id": None,
                "antipode_angle_deg": 0.0,
                "basin_weights_mean": [],
            }
        )

    basin_pc3_stats = _compute_basin_pc3_stats(Z_cf, spoken_mask, dyn_basins, seed=seed)
    total_basin_utt = max(1, sum(int(b["utterance_count"]) for b in dyn_basins))
    basin_entries: List[Dict[str, object]] = []
    for b_idx, b in enumerate(dyn_basins):
        pc3_elev, fidelity = basin_pc3_stats[b_idx]
        mass_share = float(b["utterance_count"]) / float(total_basin_utt)
        b_api = float(np.clip(0.25 + 0.55 * mass_share + 0.20 * fidelity, 0.20, 1.0))
        basin_entries.append(
            {
                "id": int(b["id"]),
                "label": str(b["label"]),
                "terms": list(b["keywords"]),
                "keywords": list(b["keywords"]),
                "color": str(b["color"]),
                "center_3d": [float(b["x"]), float(b["y"]), float(b["z"])],
                "x": float(b["x"]),
                "y": float(b["y"]),
                "z": float(b["z"]),
                "surface_y": float(b["surface_y"]),
                "radius": float(b["radius"]),
                "utterance_count": int(b["utterance_count"]),
                "pc3_elevation": pc3_elev,
                "in_plane_fidelity": fidelity,
                "mass_share": mass_share,
                "api_score": b_api,
            }
        )

    ecp_round = integrity_data.get("ecp_round")
    metrics_by_round: Dict[int, object] = {}
    for hist_src in (
        getattr(processor, "metrics_history", None),
        getattr(getattr(processor, "alert_monitor", None), "history", None),
    ):
        if hist_src:
            for m_hist in hist_src:
                r_m = getattr(m_hist, "round_id", None)
                if r_m is not None:
                    metrics_by_round[int(r_m)] = m_hist
    if processor.latest_metrics is not None:
        metrics_by_round[int(processor.latest_metrics.round_id)] = processor.latest_metrics

    proc_alert_details_by_round: Dict[int, List[Dict[str, object]]] = {}
    seen_proc_alerts: set[Tuple[int, str]] = set()
    for r_m in sorted(metrics_by_round.keys()):
        m_hist = metrics_by_round[r_m]
        for alert in getattr(m_hist, "alerts", None) or []:
            a_r = int(getattr(alert, "round_id", r_m))
            a_code = str(getattr(alert, "code", ""))
            if not a_code or (a_r, a_code) in seen_proc_alerts:
                continue
            seen_proc_alerts.add((a_r, a_code))
            raw_lvl = getattr(alert, "level", "INFO")
            lvl_str = str(raw_lvl.value if hasattr(raw_lvl, "value") else raw_lvl)
            proc_alert_details_by_round.setdefault(a_r, []).append(
                {
                    "round_id": a_r,
                    "code": a_code,
                    "level": lvl_str,
                    "message": str(getattr(alert, "message", "")),
                    "paper_id": ALERT_PAPER_MAP.get(a_code),
                }
            )

    max_curv = max((float(r["curvature_deg"]) for r in dyn_rounds), default=1.0)
    max_abs_rate = max((abs(float(r["rate"])) for r in dyn_rounds), default=1e-4)

    def _scene_for_round_id(r_id: int) -> str:
        for sc in resolved_scenes:
            if int(sc["round_start"]) <= r_id <= int(sc["round_end"]):
                return str(sc["id"])
        return str(resolved_scenes[0]["id"])

    round_entries: List[Dict[str, object]] = []
    k_star_by_round: List[float] = []
    all_alerts: List[Dict[str, object]] = []
    for t in range(T):
        dr = dyn_rounds[t]
        fc = dr["forecast"]
        r_id = int(rounds[t])
        pres_t = present_mask[t]
        if int(pres_t.sum()) >= 2:
            k_star_t = float(compute_effective_channels_k_star(Z_cf[t, pres_t]))
        else:
            k_star_t = float(compute_effective_channels_k_star(Z_cf[t]))
        k_star_by_round.append(k_star_t)

        is_piv = bool(dr["is_pivot"])
        curv_t = float(dr["curvature_deg"])
        rate_t = float(dr["rate"])
        act_share = float(dr["active_count"]) / float(max(1, N))
        r_api = (
            (0.42 if is_piv else 0.0)
            + 0.25 * (curv_t / max(max_curv, 1.0))
            + 0.20 * (abs(rate_t) / max(max_abs_rate, 1e-4))
            + 0.13 * act_share
        )
        r_api = float(np.clip(0.12 + 0.88 * r_api, 0.12, 1.0))

        details_t: List[Dict[str, object]] = [dict(d) for d in proc_alert_details_by_round.get(r_id, [])]
        codes_t: set[str] = {str(d["code"]) for d in details_t}
        if fc.get("spurious_mode_warning") and "SPURIOUS_EIGENVALUE_WARNING" not in codes_t:
            codes_t.add("SPURIOUS_EIGENVALUE_WARNING")
            details_t.append(
                {
                    "round_id": r_id,
                    "code": "SPURIOUS_EIGENVALUE_WARNING",
                    "level": "WARNING",
                    "message": f"Ill-conditioned Koopman eigenbasis flagged at Round {r_id} (arXiv:2610.28285 §IV-4).",
                    "paper_id": ALERT_PAPER_MAP["SPURIOUS_EIGENVALUE_WARNING"],
                }
            )
        if is_piv and "REFRAMING_PIVOT" not in codes_t:
            codes_t.add("REFRAMING_PIVOT")
            details_t.append(
                {
                    "round_id": r_id,
                    "code": "REFRAMING_PIVOT",
                    "level": "INFO",
                    "message": f"Reframing pivot detected at Round {r_id} (trajectory curvature {curv_t:.1f}°).",
                    "paper_id": ALERT_PAPER_MAP["REFRAMING_PIVOT"],
                }
            )
        if ecp_round is not None and int(ecp_round) == r_id and "EVIDENCE_COLLAPSE_POINT" not in codes_t:
            codes_t.add("EVIDENCE_COLLAPSE_POINT")
            details_t.append(
                {
                    "round_id": r_id,
                    "code": "EVIDENCE_COLLAPSE_POINT",
                    "level": "WARNING",
                    "message": f"Evidence Collapse Point (ECP) detected at Round {r_id} (arXiv:2612.03780).",
                    "paper_id": ALERT_PAPER_MAP["EVIDENCE_COLLAPSE_POINT"],
                }
            )
        alerts_t: List[str] = [str(d["code"]) for d in details_t]
        all_alerts.extend(details_t)

        m_t = metrics_by_round.get(r_id)
        if m_t is not None:
            topo_state_t = str(getattr(m_t, "topological_state", "") or "Convergence")
            agent_migrations_t = [str(x) for x in (getattr(m_t, "agent_migrations", None) or [])]
        else:
            pres_res = local_residuals[t, pres_t] if np.any(pres_t) else local_residuals[t]
            max_res_t = float(np.max(pres_res)) if pres_res.size > 0 else 0.0
            med_res_t = float(np.median(pres_res)) if pres_res.size > 0 else 0.0
            l2_for_topo = float(fc["lambda2"]) if fc.get("lambda2") is not None else 0.0
            agent_migrations_t = list(step_migrations_by_t[t])
            topo_state_t = classify_topological_state(
                l2_magnitude=l2_for_topo,
                faction_count=len(flow_columns[t]["clusters"]),
                migrations=agent_migrations_t,
                max_residual=max_res_t,
                median_residual=med_res_t,
            )

        spk_states: List[Dict[str, object]] = []
        for i in range(N):
            se = dr["speakers"][i]
            spk_states.append(
                {
                    "speaker_id": i,
                    "pos_3d": list(se["pos"]),
                    "surface_y": float(se["surface_y"]),
                    "spoken": bool(spoken_mask[t, i]),
                    "present": bool(present_mask[t, i]),
                    "basin_weights": basin_weights[t, i].tolist() if K_basins > 0 else [],
                    "pull": float(se["tension"]),
                    "quote": str(se["quote"]),
                    "context_block_ids": list(block_ids_by_round_spk.get((r_id, i), [])),
                }
            )

        has_fc = bool(fc.get("forecast_centroid_3d"))
        spread_now = float(dr["spread"])
        forecast_cone_3d = (
            {
                "path": [list(dr["centroid_3d"])] + list(fc["forecast_centroid_3d"]),
                "surface_y": [float(dr["centroid_surface_y"])] + list(fc["forecast_surface_y"]),
                "radii": [0.0] + list(fc["forecast_radius_3d"]),
                "steps": [0] + list(fc["forecast_steps"]),
                "spread": [spread_now] + list(fc["forecast_spread"]),
                "lower": [spread_now] + list(fc["forecast_lower"]),
                "upper": [spread_now] + list(fc["forecast_upper"]),
            }
            if has_fc
            else {
                "path": [],
                "surface_y": [],
                "radii": [],
                "steps": [],
                "spread": [],
                "lower": [],
                "upper": [],
            }
        )

        round_entries.append(
            {
                "round_index": t,
                "round_id": r_id,
                "scene_id": _scene_for_round_id(r_id),
                "api_score": r_api,
                "is_pivot": is_piv,
                "pivot_angle_deg": curv_t,
                "spread_D": spread_now,
                "spread_vs_r1_pct": float(dr["spread_vs_r1_pct"]),
                "rate_r": rate_t,
                "active_count": int(dr["active_count"]),
                "k_star": k_star_t,
                "lambda_2": fc["lambda2"],
                "walk_forward_conf": fc["walk_forward_confidence"],
                "regime": str(fc["regime"]),
                "regime_label": str(fc["regime_label"]),
                "regime_color": str(fc["regime_color"]),
                "projected_turns_label": str(fc["projected_turns_label"]),
                "topological_state": topo_state_t,
                "agent_migrations": agent_migrations_t,
                "nearest_basin_id": int(dr["nearest_basin_id"]),
                "nearest_basin_label": str(dr["nearest_basin_label"]),
                "dissenter_idx": dr["dissenter_idx"],
                "driver_idx": dr["driver_idx"],
                "centroid_3d": list(dr["centroid_3d"]),
                "centroid_surface_y": float(dr["centroid_surface_y"]),
                "forecast_cone_3d": forecast_cone_3d,
                "alerts": alerts_t,
                "alert_details": details_t,
                "speaker_states": spk_states,
            }
        )

    round_id_set = {int(r) for r in rounds}
    for r_m, extra_list in sorted(proc_alert_details_by_round.items()):
        if r_m not in round_id_set:
            all_alerts.extend(extra_list)

    paths_inflections: List[Dict[str, object]] = []
    seen_inf_keys: set[Tuple[int, Optional[int]]] = set()
    for t, r_ent in enumerate(round_entries):
        if r_ent["is_pivot"]:
            drv_id = r_ent["driver_idx"]
            quote = ""
            if drv_id is not None:
                quote = str(r_ent["speaker_states"][int(drv_id)]["quote"])
            else:
                spoken_quotes = [s["quote"] for s in r_ent["speaker_states"] if s["spoken"] and s["quote"]]
                quote = str(spoken_quotes[0]) if spoken_quotes else ""
            paths_inflections.append(
                {
                    "round_index": t,
                    "round_id": r_ent["round_id"],
                    "speaker_id": drv_id,
                    "speaker_name": speakers[int(drv_id)] if drv_id is not None else "Room Centroid",
                    "x": float(r_ent["centroid_3d"][0]),
                    "y": float(r_ent["centroid_3d"][2]),
                    "kind": "pivot",
                    "angle_deg": float(r_ent["pivot_angle_deg"]),
                    "quote": _clip_quote(quote, max_chars=160) if quote else "",
                }
            )
            seen_inf_keys.add((t, drv_id))

    high_pull_turns: List[Tuple[float, int, int]] = []
    for t, r_ent in enumerate(round_entries):
        for s_st in r_ent["speaker_states"]:
            if s_st["spoken"] and s_st["quote"]:
                high_pull_turns.append((float(s_st["pull"]), t, int(s_st["speaker_id"])))
    high_pull_turns.sort(reverse=True)
    for pull_val, t, s_id in high_pull_turns:
        if len(paths_inflections) >= 8:
            break
        if (t, s_id) in seen_inf_keys:
            continue
        s_st = round_entries[t]["speaker_states"][s_id]
        paths_inflections.append(
            {
                "round_index": t,
                "round_id": round_entries[t]["round_id"],
                "speaker_id": s_id,
                "speaker_name": speakers[s_id],
                "x": float(s_st["pos_3d"][0]),
                "y": float(s_st["pos_3d"][2]),
                "kind": "dissent",
                "angle_deg": float(round_entries[t]["pivot_angle_deg"]),
                "quote": _clip_quote(str(s_st["quote"]), max_chars=160),
            }
        )
        seen_inf_keys.add((t, s_id))

    flow_data["k_star_series"] = list(k_star_by_round)

    _, concept_pins = _extract_semantic_biplot(
        Z_cf, spoken_mask, Z_display_2d, feature_names, top_k_pins=8
    )
    if not concept_pins:
        _pin_stops = {
            "that", "this", "with", "from", "have", "were", "they", "their", "them",
            "there", "these", "those", "what", "when", "where", "which", "while",
            "will", "would", "could", "should", "about", "after", "before", "being",
            "been", "because", "into", "over", "under", "more", "most", "some",
            "such", "than", "then", "very", "just", "like", "know", "think", "going",
            "want", "make", "said", "says", "also", "here", "well", "right", "good",
            "only", "even", "much", "many", "back", "down", "still", "take", "come",
            "people", "really", "actually", "something", "anything", "everything",
            "don", "doesn", "didn", "can", "cant", "won", "isn", "aren", "wasn",
        } | speaker_stops
        term_pts: Dict[str, List[Tuple[float, float, int]]] = {}
        doc_count = 0
        for (r_id_k, s_idx_k), texts_k in utt_by_round_spk.items():
            t_idx_k = rounds.index(r_id_k) if r_id_k in rounds else -1
            if t_idx_k < 0 or not (0 <= s_idx_k < N):
                continue
            doc_count += 1
            counts_k: Dict[str, int] = {}
            for txt_k in texts_k:
                for tok in re.findall(r"[a-zA-Z]{4,}", txt_k.lower()):
                    if tok in _pin_stops:
                        continue
                    counts_k[tok] = counts_k.get(tok, 0) + 1
            px = float(Z_display_2d[t_idx_k, s_idx_k, 0])
            py = float(Z_display_2d[t_idx_k, s_idx_k, 1])
            for tok, cnt in counts_k.items():
                term_pts.setdefault(tok, []).append((px, py, cnt))
        min_df = 2 if doc_count >= 5 else 1
        scored_terms: List[Tuple[float, str, float, float]] = []
        for tok, pts_list in term_pts.items():
            df_tok = len(pts_list)
            if df_tok < min_df:
                continue
            tf_tot = sum(c for _, _, c in pts_list)
            idf = math.log((doc_count + 1.0) / (df_tok + 1.0)) + 1.0
            cx = sum(x * c for x, _, c in pts_list) / float(tf_tot)
            cy = sum(y * c for _, y, c in pts_list) / float(tf_tot)
            scored_terms.append((tf_tot * idf, tok, cx, cy))
        scored_terms.sort(reverse=True)
        span_x = float(np.ptp(Z_display_2d[:, :, 0])) if Z_display_2d.size else 1.0
        span_y = float(np.ptp(Z_display_2d[:, :, 1])) if Z_display_2d.size else 1.0
        min_sep = max(0.18, 0.14 * max(span_x, span_y, 1.0))
        for _, tok, cx, cy in scored_terms:
            if any(math.hypot(cx - p["x"], cy - p["y"]) < min_sep for p in concept_pins):
                continue
            concept_pins.append({"term": tok, "x": float(cx), "y": float(cy)})
            if len(concept_pins) >= 8:
                break

    paths_data = {
        "rounds": rounds,
        "axis_poles": dict(dyn["axis_poles"]),
        "var_explained": list(dyn["summary"]["pca_variance_explained"]),
        "concept_pins": concept_pins,
        "k_star_series": list(k_star_by_round),
        "mean_sim_series": list(mean_sim_by_round),
        "cluster_inflections": list(cleaned_flow_inflections[:5]),
        "orthogonal_speaker_id": ortho_idx,
        "speaker_paths": [
            {
                "speaker_id": i,
                "name": speakers[i],
                "short_name": short_speakers[i],
                "color": speaker_colors[i],
                "is_orthogonal": bool(ortho_idx is not None and i == ortho_idx),
                "drift_to_center": drift_to_center_by_spk[i],
                "points": [
                    {
                        "round_index": t,
                        "round_id": int(rounds[t]),
                        "x": float(round_entries[t]["speaker_states"][i]["pos_3d"][0]),
                        "y": float(round_entries[t]["speaker_states"][i]["pos_3d"][2]),
                        "spoken": bool(spoken_mask[t, i]),
                        "present": bool(present_mask[t, i]),
                        "pull": float(round_entries[t]["speaker_states"][i]["pull"]),
                    }
                    for t in range(T)
                ],
            }
            for i in range(N)
        ],
        "centroid_path": [
            {
                "round_index": t,
                "round_id": int(rounds[t]),
                "x": float(round_entries[t]["centroid_3d"][0]),
                "y": float(round_entries[t]["centroid_3d"][2]),
                "spread_D": float(round_entries[t]["spread_D"]),
                "rate_r": float(round_entries[t]["rate_r"]),
                "is_pivot": bool(round_entries[t]["is_pivot"]),
            }
            for t in range(T)
        ],
        "inflections": paths_inflections,
    }

    overlap_order: List[int] = []
    if N > 0:
        remaining = list(range(N))
        cur = int(np.argmax(basin_overlap_omega.mean(axis=1)))
        overlap_order.append(cur)
        remaining.remove(cur)
        while remaining:
            nxt = max(remaining, key=lambda j: float(basin_overlap_omega[overlap_order[-1], j]))
            overlap_order.append(nxt)
            remaining.remove(nxt)

    footprint_speakers: List[Dict[str, object]] = []
    drift_l1_vals: List[float] = []
    for i in range(N):
        spoken_idx = [t for t in range(T) if spoken_mask[t, i]]
        t_first = spoken_idx[0] if spoken_idx else 0
        t_last = spoken_idx[-1] if spoken_idx else (T - 1)
        w_start = basin_weights[t_first, i].tolist() if K_basins > 0 else []
        w_end = basin_weights[t_last, i].tolist() if K_basins > 0 else []
        w_mean = mean_basin_weights[i].tolist() if K_basins > 0 else []
        drift_l1 = (
            0.5 * sum(abs(a - b) for a, b in zip(w_end, w_start))
            if K_basins > 0
            else 0.0
        )
        drift_l1_vals.append(drift_l1)
        sharpness_i = float(sum(v * v for v in w_end)) if K_basins > 0 else 0.0
        if K_basins > 1:
            p_arr = np.maximum(mean_basin_weights[i], 1e-12)
            p_arr = p_arr / p_arr.sum()
            ent = float(-np.sum(p_arr * np.log(p_arr)) / math.log(float(K_basins)))
        else:
            ent = 0.0
        footprint_speakers.append(
            {
                "speaker_id": i,
                "name": speakers[i],
                "short_name": short_speakers[i],
                "color": speaker_colors[i],
                "role": str(extended_roles.get(speakers[i]) or base_triad_roles.get(speakers[i], "Consensus")),
                "is_orthogonal": bool(ortho_idx is not None and i == ortho_idx),
                "turns_spoken": int(spoken_mask[:, i].sum()),
                "r1_weights": w_start,
                "final_weights": w_end,
                "mean_weights": w_mean,
                "by_round_weights": [basin_weights[t, i].tolist() for t in range(T)] if K_basins > 0 else [[] for _ in range(T)],
                "dominant_basin_id": int(np.argmax(mean_basin_weights[i])) if K_basins > 0 else 0,
                "entropy": float(np.clip(ent, 0.0, 1.0)),
                "sharpness": float(np.clip(sharpness_i, 0.0, 1.0)),
                "drift_l1": float(drift_l1),
            }
        )

    footprints_data = {
        "rounds": rounds,
        "basins": [
            {
                "id": b["id"],
                "label": b["label"],
                "color": b["color"],
                "terms": b["terms"],
                "pc3_elevation": float(b["pc3_elevation"]),
                "in_plane_fidelity": float(b["in_plane_fidelity"]),
            }
            for b in basin_entries
        ],
        "speakers": footprint_speakers,
        "overlap_order": overlap_order,
        "basin_overlap_omega": basin_overlap_omega.tolist(),
    }

    triad["contrarian_agent"] = triad.get("contrarian_agent_detected")
    triad["orthogonal_agent"] = triad.get("orthogonal_agent_detected")
    for ag in triad.get("agents") or []:
        s_name = str(ag.get("speaker", ""))
        s_id = spk_to_id.get(s_name)
        ag["speaker_id"] = s_id
        ag["color"] = speaker_colors[s_id] if s_id is not None else "#94a3b8"

    pos_clean = _clean_term_list(triad.get("mode_pos_terms"))
    neg_clean = _clean_term_list(triad.get("mode_neg_terms"))
    if not pos_clean or not neg_clean:
        pos_texts: List[str] = []
        neg_texts: List[str] = []
        for ag in triad.get("agents") or []:
            s_id = ag.get("speaker_id")
            if s_id is None:
                continue
            if float(ag.get("signed_mode_loading", 0.0)) >= 0.0:
                pos_texts.extend(utt_by_spk.get(int(s_id), []))
            else:
                neg_texts.extend(utt_by_spk.get(int(s_id), []))
        pole_terms = _extract_ctfidf_terms(
            [pos_texts, neg_texts],
            top_k=4,
            fallback_prefix="Mode Pole",
            extra_stopwords=speaker_stops,
        )
        if not pos_clean and len(pole_terms) >= 1:
            pos_clean = pole_terms[0]
        if not neg_clean and len(pole_terms) >= 2:
            neg_clean = pole_terms[1]
    triad["mode_pos_terms"] = pos_clean
    triad["mode_neg_terms"] = neg_clean

    for prof in integrity_data.get("agent_profiles") or []:
        s_name = str(prof.get("speaker", ""))
        s_id = spk_to_id.get(s_name)
        prof["speaker_id"] = s_id
        prof["color"] = speaker_colors[s_id] if s_id is not None else "#94a3b8"

    rigor_mad_bars = sorted(
        [
            {
                "speaker_id": i,
                "speaker": speakers[i],
                "short_name": short_speakers[i],
                "color": speaker_colors[i],
                "mad_z": float(mad_z_isolation[str(i)]),
                "mean_residual": float(mean_residuals[i]),
                "is_orthogonal": bool(speakers[i] == ortho_name),
            }
            for i in range(N)
        ],
        key=lambda row: -row["mad_z"],
    )
    rigor_data["mad_z_bars"] = rigor_mad_bars
    rigor_data["ordered_speaker_ids"] = [int(idx) for idx in (rigor_data.get("order_indices") or [])]
    for pair_key in ("top_converged_pairs", "top_polarized_pairs"):
        for pair in rigor_data.get(pair_key) or []:
            if isinstance(pair, dict) and "delta_cos" in pair and "delta" not in pair:
                pair["delta"] = float(pair["delta_cos"])

    leverage_data = _build_leverage_lens(
        Z_raw=Z_raw,
        speakers=speakers,
        rounds=rounds,
        feature_names=feature_names,
        spoken_mask=spoken_mask,
        short_speakers=short_speakers,
        speaker_colors=speaker_colors,
        k_star_full=k_star_full,
        loo_delta_k_star=loo_delta_k_star,
        mode_loadings=mode_loadings,
        triad=triad,
        seed=seed,
    )

    proc_scores_map = {
        str(prof["speaker"]): float(prof.get("procedural_score", 0.0))
        for prof in (geometry_audit.get("speaker_profiles") or [])
        if isinstance(prof, dict) and "speaker" in prof
    }
    channels_analysis = analyze_k_channels(
        state,
        records=processor.transcript_buffer,
        vectorizer=getattr(getattr(processor, "encoder", None), "vectorizer", None),
        procedural_scores=proc_scores_map,
        procedural_facilitators=geometry_audit.get("procedural_facilitators") or (),
    )
    channels_data = channels_analysis.to_dict()

    spectrum_data = _build_spectrum_lens(
        Z_cf=Z_cf,
        speakers=speakers,
        rounds=rounds,
        feature_names=feature_names,
        triad=triad,
        rigor_data=rigor_data,
        k_star_by_round=k_star_by_round,
        seed=seed,
    )

    basins_data = _build_basins_lens(
        Z_raw=Z_raw,
        speakers=speakers,
        rounds=rounds,
        feature_names=feature_names,
        short_speakers=short_speakers,
        speaker_colors=speaker_colors,
        seed=seed,
    )

    narrative_data = _build_narrative_lens(
        processor=processor,
        Z_raw=Z_raw,
        spoken_mask=spoken_mask,
        present_mask=present_mask,
        speakers=speakers,
        rounds=rounds,
        feature_names=feature_names,
        ortho_idx=ortho_idx,
        round_clusters=round_clusters,
        round_claims=round_claims,
        spk_to_id=spk_to_id,
        speaker_colors=speaker_colors,
    )

    fields_data, envelopes_data = _build_fields_and_envelopes_lenses(
        Z_cf=Z_cf,
        speakers=speakers,
        rounds=rounds,
        feature_names=feature_names,
        ortho_idx=ortho_idx,
        ortho_name=ortho_name,
        k_star_by_round=k_star_by_round,
        speaker_colors=speaker_colors,
        seed=seed,
    )

    shortcut_data = _build_shortcut_lens(
        Z_cf=Z_cf,
        rounds=rounds,
        present_mask=present_mask,
    )

    diagnostic_data = _build_diagnostic_lens(
        Z_cf=Z_cf,
        Z_last=Z_last,
        present_mask=present_mask,
        speakers=speakers,
        short_speakers=short_speakers,
        speaker_colors=speaker_colors,
        rounds=rounds,
        ortho_idx=ortho_idx,
        ortho_name=ortho_name,
        triad=triad,
        rigor_data=rigor_data,
        spectrum_data=spectrum_data,
        leverage_data=leverage_data,
        cos_start=cos_start,
        cos_end=cos_end,
    )

    terrain_raw = dict(dyn["terrain"])
    terrain_out = {
        "n_grid": int(terrain_raw["n_grid"]),
        "half_extent": float(terrain_raw["half_extent"]),
        "max_height": float(terrain_raw["max_height"]),
        "grid_x": list(terrain_raw["xs"]),
        "grid_z": list(terrain_raw["zs"]),
        "xs": list(terrain_raw["xs"]),
        "zs": list(terrain_raw["zs"]),
        "heights": terrain_raw["heights"],
        "basin_map": terrain_raw["basin_map"],
        "contours": terrain_raw["contours"],
    }

    # Causal per-round 3D-aligned Helmholtz Koopman potential & adaptive conformal regime stream
    helmholtz_timeline: List[Dict[str, object]] = []
    adaptive_timeline: List[Dict[str, object]] = []
    adaptive_summary: Dict[str, object] = {}
    if T >= 2 and N >= 2:
        from klens.adaptive_detector import (
            AdaptiveDetectorConfig,
            AdaptiveRegimeDetector,
            AdaptiveRoundVerdict,
            compute_perimeter_watchlist,
            resolve_domain_hint,
            snapshot_from_helmholtz,
            summarize_adaptive_verdicts,
        )
        from klens.helmholtz import compute_2d_edmd_helmholtz

        he_3d = float(terrain_out["half_extent"])
        traj_3d_xz = np.zeros((T, N, 2), dtype=np.float64)
        for ti, r_ent in enumerate(round_entries):
            for si, sp_st in enumerate(r_ent["speaker_states"]):
                p3 = sp_st["pos_3d"]
                traj_3d_xz[ti, si, 0] = float(p3[0])
                traj_3d_xz[ti, si, 1] = float(p3[2])

        seen_alert_keys = {
            (int(a.get("round_id") or 0), str(a.get("code") or ""))
            for a in all_alerts
            if isinstance(a, dict)
        }
        domain_hint = resolve_domain_hint(domain)
        ad_cfg = (
            AdaptiveDetectorConfig.from_dict(processor.adaptive_detector.cfg.to_dict())
            if hasattr(processor, "adaptive_detector") and processor.adaptive_detector is not None
            else AdaptiveDetectorConfig()
        )
        ad_det = AdaptiveRegimeDetector(config=ad_cfg, domain_hint=domain_hint)
        ad_verdicts: List[AdaptiveRoundVerdict] = []
        nov_rates = list(integrity_data.get("round_novelty_rates") or [])
        norm_dis = list(integrity_data.get("normalized_disagreement") or [])
        final_fcr = float(integrity_data.get("false_consensus_risk") or 0.0)

        for ti, r_ent in enumerate(round_entries):
            r_id_h = int(r_ent["round_id"])
            if ti == 0:
                r_ent["helmholtz"] = None
                r_ent["adaptive_verdict"] = None
                continue
            lam_t = float(r_ent["lambda_2"]) if r_ent.get("lambda_2") is not None else None
            h_t = compute_2d_edmd_helmholtz(
                traj_3d_xz[: ti + 1],
                appeared_mask=present_mask[: ti + 1],
                half_extent=he_3d,
                grid_res=18,
                num_rff=48,
                seed=seed,
                lambda_2=lam_t,
                round_id=r_id_h,
                extract_streamlines=True,
            )
            if h_t is None:
                r_ent["helmholtz"] = None
                r_ent["adaptive_verdict"] = None
                continue
            h_payload = h_t.to_payload(include_grids=True, decimals=4)
            r_ent["helmholtz"] = h_payload
            helmholtz_timeline.append(
                {
                    "round_id": r_id_h,
                    "rho_occ_phi": h_payload["rho_occ_phi"],
                    "well_shift": h_payload["well_shift"],
                    "rotational_energy_fraction": h_payload["rotational_energy_fraction"],
                    "curl_to_div_ratio": h_payload["curl_to_div_ratio"],
                    "regime": h_payload["regime"],
                    "caution_codes": [str(f["code"]) for f in h_payload["caution_flags"]],
                }
            )
            nov_t = float(nov_rates[ti]) if ti < len(nov_rates) and nov_rates[ti] is not None else 0.5
            if len(norm_dis) > ti and norm_dis[0] and norm_dis[ti] is not None:
                drop_frac = max(0.0, 1.0 - float(norm_dis[ti]) / max(float(norm_dis[0]), 1e-6))
                mean_nov = (
                    float(np.mean([float(x) for x in nov_rates[: ti + 1] if x is not None]))
                    if nov_rates
                    else 0.5
                )
                fcr_causal = float(np.clip(drop_frac * (1.0 - mean_nov), 0.0, 1.0))
            else:
                fcr_causal = final_fcr * ((ti + 1) / T)
            if ti == T - 1:
                fcr_causal = final_fcr

            ad_snap = snapshot_from_helmholtz(
                round_id=r_id_h,
                helmholtz=h_t,
                traj_2d=traj_3d_xz[: ti + 1],
                appeared_mask=present_mask[: ti + 1],
                lambda_2=lam_t if lam_t is not None else 0.95,
                k_star=float(r_ent.get("k_star") if r_ent.get("k_star") is not None else 1.5),
                fcr_causal=fcr_causal,
                novelty_rate=nov_t,
                spread_d=float(r_ent.get("spread_D") or 0.0),
            )
            verdict_t = ad_det.step(ad_snap, domain_hint=domain_hint)
            ad_verdicts.append(verdict_t)
            v_dict = verdict_t.to_dict()
            r_ent["adaptive_verdict"] = v_dict
            adaptive_timeline.append(v_dict)

            if verdict_t.severity in ("advisory", "critical"):
                akey_ad = (r_id_h, verdict_t.regime)
                if akey_ad not in seen_alert_keys:
                    seen_alert_keys.add(akey_ad)
                    det_ad = {
                        "round_id": r_id_h,
                        "code": verdict_t.regime,
                        "level": "CRITICAL" if verdict_t.severity == "critical" else "WARNING",
                        "message": f"{verdict_t.reason} [conformal p={verdict_t.conformal_p:.3f}]",
                        "action": verdict_t.action,
                        "paper_id": "2610.28285",
                        "metric_value": verdict_t.conformal_p,
                    }
                    r_ent["alert_details"].append(det_ad)
                    r_ent["alerts"].append(verdict_t.regime)
                    all_alerts.append(det_ad)

            for flag in h_payload["caution_flags"]:
                akey = (r_id_h, str(flag["code"]))
                if akey not in seen_alert_keys:
                    seen_alert_keys.add(akey)
                    det = {
                        "round_id": r_id_h,
                        "code": str(flag["code"]),
                        "level": str(flag.get("severity") or "warning").upper(),
                        "message": str(flag.get("message") or ""),
                        "paper_id": "2608.05956",
                        "metric_value": flag.get("metric_value"),
                    }
                    r_ent["alert_details"].append(det)
                    r_ent["alerts"].append(str(flag["code"]))
                    all_alerts.append(det)

        anchor_map = {
            str(p.get("speaker") or p.get("name")): float(p.get("anchor_score") or 0.0)
            for p in (geometry_audit.get("speaker_profiles") or [])
            if isinstance(p, dict)
        }
        turns_map = {
            str(s.get("name")): int(s.get("turns_spoken") or 0)
            for s in speaker_entries
            if isinstance(s, dict)
        }
        watchlist = compute_perimeter_watchlist(
            traj_3d_xz,
            present_mask,
            speakers,
            ad_cfg,
            anchor_scores=anchor_map,
            turns_spoken=turns_map,
        )
        adaptive_summary = summarize_adaptive_verdicts(
            ad_verdicts,
            config=ad_cfg,
            domain_hint=domain_hint,
            watchlist=watchlist,
        )

    summary = dict(dyn["summary"])
    bas_h = basins_data.get("helmholtz") if isinstance(basins_data, dict) else None
    if isinstance(bas_h, dict):
        summary["helmholtz_rho_occ_phi"] = bas_h.get("rho_occ_phi")
        summary["helmholtz_well_shift"] = bas_h.get("well_shift")
        summary["helmholtz_rotational_fraction"] = bas_h.get("rotational_energy_fraction")
        summary["helmholtz_curl_div_ratio"] = bas_h.get("curl_to_div_ratio")
        summary["helmholtz_regime"] = bas_h.get("regime")
        summary["helmholtz_caution_codes"] = [str(f["code"]) for f in (bas_h.get("caution_flags") or [])]
    if adaptive_summary:
        summary["adaptive_regime"] = adaptive_summary.get("peak_regime")
        summary["adaptive_severity"] = adaptive_summary.get("peak_severity")
        summary["adaptive_min_conformal_p"] = adaptive_summary.get("min_conformal_p")
        summary["adaptive_final_regime"] = adaptive_summary.get("final_regime")
    spread_ratio = float(summary.get("spread_ratio_final_to_init", 1.0))
    summary["spread_ratio"] = spread_ratio
    summary["k_star_delta_terminal"] = channels_analysis.summary.get("terminal_k_star_delta")
    summary["channel_regime"] = channels_analysis.regime
    summary["n_perspectives"] = int(channels_analysis.summary.get("n_perspectives", 0))
    summary["n_unreconciled_perspectives"] = int(
        channels_analysis.summary.get("n_unreconciled_perspectives", 0)
    )
    final_spread = float(summary.get("final_spread", 0.0))
    var_explained = [
        float(v) if (v is not None and math.isfinite(float(v))) else 0.0
        for v in summary.get("pca_variance_explained", [0.0, 0.0, 0.0])
    ]
    pivots = list(summary.get("pivot_rounds", []))
    lam2_val = float(conformal_data.get("rho_hat", summary.get("final_lambda2") or triad.get("lambda_2") or 0.0))
    is_contractive = bool(conformal_data.get("is_contractive", lam2_val < 1.0))
    kappa_w = float(conformal_data.get("kappa_w", 1.0))
    spurious_warn = bool(conformal_data.get("spurious_warning_nominal", False))
    q_plot = float(conformal_data.get("q_primary_plot", 1.0))
    deadlines = list(conformal_data.get("deadline_curves") or [])
    d05 = next((row for row in deadlines if abs(float(row["epsilon"]) - 0.05) < 1e-9), deadlines[0] if deadlines else None)
    t_ck_05 = d05.get("t_conformal_plot") if d05 else None
    wf_conf = float(rigor_data.get("walk_forward_confidence") or 0.0)
    ortho_z = float(triad.get("orthogonal_z_score", 0.0))
    ortho_sig = bool(triad.get("is_statistically_orthogonal", False))
    contrarian = triad.get("contrarian_agent_detected")
    max_antipode_deg = max((float(s["antipode_angle_deg"]) for s in speaker_entries[:N]), default=0.0)
    mean_drift_l1 = float(np.mean(drift_l1_vals)) if drift_l1_vals else 0.0
    false_risk = float(integrity_data.get("false_consensus_risk", 0.0))
    rho_cp = float((integrity_data.get("decision_margin") or {}).get("certified_margin", 0.0))
    max_rot_deg = float(geometry_audit.get("max_frame_rotation_deg", 0.0))
    polytope_label = str((geometry_audit.get("polytope_topology") or {}).get("label", "Polytope"))
    max_abs_loo = max((abs(v) for v in loo_delta_k_star), default=0.0)
    t_cert_disp = f"{int(triad.get('t_cert', 0))}r" if lam2_val < 0.999 else "uncert"

    salience_values: Dict[str, Tuple[float, str]] = {
        "dynamics": (1.0, f"{spread_ratio:.2f}× spread"),
        "paths": (
            float(np.clip(0.55 + 0.12 * len(pivots) + (max_curv / 180.0) * 0.25, 0.2, 0.96)),
            f"{len(pivots)} pivot{'s' if len(pivots) != 1 else ''}" if pivots else f"{max_curv:.0f}° turn",
        ),
        "fields": (
            float(np.clip(0.45 + 0.35 * sum(var_explained[:3]), 0.2, 0.85)),
            f"PCA {sum(var_explained[:3]) * 100:.0f}%",
        ),
        "evolution": (
            float(np.clip(0.42 + abs(1.0 - spread_ratio) * 0.55, 0.2, 0.84)),
            f"{T} rounds",
        ),
        "telemetry": (
            float(np.clip(0.50 + 0.35 * min(1.0, lam2_val), 0.2, 0.88)),
            f"|λ₂|={lam2_val:.3f}",
        ),
        "diagnostic": (
            float(np.clip(0.38 + (0.25 if spurious_warn else 0.0) + (0.15 if ortho_sig else 0.0), 0.2, 0.85)),
            f"κ={kappa_w:.1f}",
        ),
        "footprints": (
            float(np.clip(0.52 + 0.40 * mean_drift_l1, 0.25, 0.92)),
            f"{N} silhouettes",
        ),
        "ribbons": (
            float(np.clip(0.42 + 0.32 * mean_drift_l1, 0.2, 0.80)),
            f"{K_basins} basins",
        ),
        "envelopes": (
            float(np.clip(0.40 + 0.30 * min(1.0, final_spread), 0.2, 0.78)),
            f"D={final_spread:.2f}",
        ),
        "geometry": (
            float(np.clip(0.48 + min(0.42, (max_rot_deg / 90.0) * 0.42), 0.25, 0.90)),
            polytope_label,
        ),
        "narrative": (
            float(np.clip(0.44 + 0.10 * len(pivots), 0.2, 0.82)),
            f"{context_track['total_blocks']} turns",
        ),
        "triad": (
            float(
                np.clip(
                    0.52
                    + (0.30 if contrarian else 0.0)
                    + (0.20 if ortho_sig else 0.0)
                    + (max_antipode_deg / 180.0) * 0.14,
                    0.25,
                    0.98,
                )
            ),
            f"{max_antipode_deg:.0f}° contrarian"
            if contrarian
            else (f"Z={ortho_z:.1f} ortho" if ortho_sig else f"{max_antipode_deg:.0f}° spread"),
        ),
        "flow": (
            float(np.clip(0.48 + 0.07 * (n_merges + n_splits), 0.25, 0.92)),
            f"{n_merges} merges / {n_splits} splits",
        ),
        "leverage": (
            float(np.clip(0.45 + 0.45 * min(1.0, max_abs_loo), 0.2, 0.88)),
            f"ΔK*={max_abs_loo:.2f}",
        ),
        "channels": (
            float(
                np.clip(
                    0.56
                    + (0.20 if channels_analysis.regime == "Low-Rank Collapse" else 0.08)
                    + 0.06 * min(3, int(channels_analysis.summary.get("n_unreconciled_perspectives", 0))),
                    0.30,
                    0.94,
                )
            ),
            (
                f"K*_Δ={channels_analysis.summary['terminal_k_star_delta']:.2f}"
                if channels_analysis.summary.get("terminal_k_star_delta") is not None
                else channels_analysis.regime
            ),
        ),
        "shortcut": (
            float(np.clip(0.40 + (0.38 if lam2_val >= 0.90 else 0.15), 0.2, 0.84)),
            f"T_cert={t_cert_disp}",
        ),
        "conformal": (
            float(
                np.clip(
                    0.55 + (0.32 if not is_contractive else 0.16) + (0.12 if spurious_warn else 0.0),
                    0.25,
                    0.98,
                )
            ),
            f"|λ₂|={lam2_val:.3f} uncert"
            if (not is_contractive or t_ck_05 is None)
            else f"T_CK={t_ck_05}r · q={q_plot:.2f}",
        ),
        "rigor": (
            float(
                np.clip(
                    0.50 + (0.25 if wf_conf < 0.5 else 0.15) + (0.20 if ortho_sig else 0.0),
                    0.25,
                    0.95,
                )
            ),
            f"WF {wf_conf * 100:.0f}% · Z={ortho_z:.1f}",
        ),
        "integrity": (
            float(
                np.clip(
                    0.46 + 0.48 * false_risk + (0.14 if ecp_round is not None else 0.0),
                    0.25,
                    0.98,
                )
            ),
            f"ECP R{ecp_round} / {false_risk:.2f} risk"
            if ecp_round is not None
            else f"{false_risk:.2f} risk · ρ={rho_cp:.2f}",
        ),
        "basins": (
            float(np.clip(0.42 + 0.08 * K_basins, 0.2, 0.84)),
            f"{K_basins} attractors",
        ),
        "spectrum": (
            float(np.clip(0.48 + 0.35 * min(1.0, lam2_val), 0.2, 0.88)),
            f"K*={k_star_full:.2f}",
        ),
    }

    lens_salience: Dict[str, Dict[str, object]] = {}
    for entry in LENS_CATALOG:
        lid = entry["id"]
        api_v, res_v = salience_values[lid]
        lens_salience[lid] = {
            "api": round(float(api_v), 4),
            "residue": res_v,
            "group": entry["group"],
            "tier": entry["tier"],
            "label": entry["label"],
        }

    terminal_topological_state = (
        str(processor.latest_metrics.topological_state)
        if processor.latest_metrics is not None and getattr(processor.latest_metrics, "topological_state", None)
        else (str(round_entries[-1]["topological_state"]) if round_entries else "Convergence")
    )
    warmup_meta = _compute_warmup_metadata(T, n_scenes=len(resolved_scenes))
    hybrid_nli_telemetry = _extract_hybrid_nli_telemetry(processor, state, spoken_mask)
    synthesis_data = _serialize_deliberation_synthesis(
        getattr(processor.latest_metrics, "topic_synthesis", None)
        if processor.latest_metrics is not None
        else None,
        spk_to_id,
    )

    bundle: Dict[str, object] = {
        "schema_version": BUNDLE_SCHEMA_VERSION,
        "analysis_id": analysis_id,
        "source_id": source_id,
        "meta": {
            "title": resolved_title,
            "domain": domain,
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "encoder": resolved_enc_meta,
            "threshold_mode": resolved_threshold_mode,
            "cast_filter": resolved_cast_filter,
            "narrator_mode": narrator_mode,
            "pc_variance_explained": var_explained,
            "cli_command": cli_command,
            "axis_poles": dict(dyn["axis_poles"]),
            "summary": summary,
            "terminal_topological_state": terminal_topological_state,
            "warmup": warmup_meta,
            "center_of_disagreement": (
                str(processor.latest_metrics.center_of_disagreement)
                if processor.latest_metrics is not None
                else ""
            ),
            "centroid_concept": (
                str(processor.latest_metrics.centroid_concept)
                if processor.latest_metrics is not None
                else ""
            ),
        },
        "segments": resolved_segments,
        "scenes": resolved_scenes,
        "speakers": speaker_entries,
        "basins": basin_entries,
        "rounds": round_entries,
        "alerts": all_alerts,
        "helmholtz_timeline": helmholtz_timeline,
        "adaptive_timeline": adaptive_timeline,
        "adaptive_summary": adaptive_summary,
        "terrain": terrain_out,
        "dspace_summaries": {
            "pairwise_cos_start": cos_start.tolist(),
            "pairwise_cos_end": cos_end.tolist(),
            "pairwise_angle_deg": angle_end_deg.tolist(),
            "basin_overlap_omega": basin_overlap_omega.tolist(),
            "mad_z_isolation": mad_z_isolation,
        },
        "lenses": {
            "dynamics": {
                "summary": summary,
                "axis_poles": dict(dyn["axis_poles"]),
                "pivot_rounds": pivots,
            },
            "paths": paths_data,
            "footprints": footprints_data,
            "triad": triad,
            "flow": flow_data,
            "conformal": conformal_data,
            "rigor": rigor_data,
            "integrity": integrity_data,
            "geometry": geometry_audit,
            "leverage": leverage_data,
            "channels": channels_data,
            "spectrum": spectrum_data,
            "basins": basins_data,
            "narrative": narrative_data,
            "fields": fields_data,
            "envelopes": envelopes_data,
            "shortcut": shortcut_data,
            "diagnostic": diagnostic_data,
            "synthesis": synthesis_data,
        },
        "lens_catalog": [dict(item) for item in LENS_CATALOG],
        "lens_salience": lens_salience,
        "context_track": context_track,
        "provenance": {
            "applicable_papers": [dict(p) for p in CANONICAL_PAPERS],
            "foundational_lineages": [dict(lin) for lin in FOUNDATIONAL_LINEAGES],
            "klens_original_contributions": list(KLENS_ORIGINAL_CONTRIBUTIONS),
            "descriptor_applicability": dict(geometry_audit.get("descriptor_applicability") or {}),
            "descriptor_tiers": dict(geometry_audit.get("descriptor_tiers") or {}),
            "hybrid_nli_telemetry": hybrid_nli_telemetry,
        },
    }
    return _sanitize_json(bundle)
