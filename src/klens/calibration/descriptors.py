from __future__ import annotations

import collections
import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.stats import spearmanr


@dataclass(frozen=True)
class DescriptorSpec:
    key: str
    signed: bool
    family: str
    tier: str
    pure_dense_invariant: bool
    shared_stance_invariant: bool
    notes: str = ""


DESCRIPTOR_REGISTRY: Tuple[DescriptorSpec, ...] = (
    DescriptorSpec(
        key="procedural_score",
        signed=False,
        family="role",
        tier="tier1_dense_core",
        pure_dense_invariant=True,
        shared_stance_invariant=True,
        notes="Lexical/structural facilitator score; invariant across all 4 tested backbones.",
    ),
    DescriptorSpec(
        key="effective_rank",
        signed=False,
        family="breadth",
        tier="tier1_dense_core",
        pure_dense_invariant=True,
        shared_stance_invariant=True,
        notes="Speaker internal participation ratio (Broken Record vs. Umbrella); pure-dense invariant.",
    ),
    DescriptorSpec(
        key="anchor_score",
        signed=False,
        family="motion",
        tier="tier1_dense_core",
        pure_dense_invariant=True,
        shared_stance_invariant=True,
        notes="Path-length stillness in a drifting room; pure-dense invariant across backbones.",
    ),
    DescriptorSpec(
        key="orbiter_score",
        signed=False,
        family="motion",
        tier="tier1_dense_core",
        pure_dense_invariant=True,
        shared_stance_invariant=True,
        notes="Tangential motion share around room centroid; pure-dense invariant across backbones.",
    ),
    DescriptorSpec(
        key="radial_velocity",
        signed=True,
        family="motion",
        tier="tier1_hybrid_core",
        pure_dense_invariant=False,
        shared_stance_invariant=True,
        notes="Signed convergence/divergence velocity; within-backbone Tier-1 invariant across [0.15, 0.266] per-trace RMS.",
    ),
    DescriptorSpec(
        key="spiral_score",
        signed=True,
        family="motion",
        tier="tier1_hybrid_core",
        pure_dense_invariant=False,
        shared_stance_invariant=True,
        notes="Signed orbiter * radial velocity; within-backbone Tier-1 invariant across [0.15, 0.266] per-trace RMS.",
    ),
    DescriptorSpec(
        key="shadow_score",
        signed=False,
        family="motion",
        tier="tier1_hybrid_core",
        pure_dense_invariant=False,
        shared_stance_invariant=True,
        notes="Overton shadow parallel tracking; within-backbone Tier-1 invariant across [0.15, 0.266] per-trace RMS.",
    ),
    DescriptorSpec(
        key="pendulum_score",
        signed=False,
        family="motion",
        tier="tier2_sensitive",
        pure_dense_invariant=False,
        shared_stance_invariant=False,
        notes="Consecutive-turn velocity reversal; sparse on short traces.",
    ),
    DescriptorSpec(
        key="wedge_score",
        signed=False,
        family="subspace",
        tier="tier2_sensitive",
        pure_dense_invariant=False,
        shared_stance_invariant=False,
        notes="Peer variance splitting along speaker motion; sensitive to embedding cone width.",
    ),
    DescriptorSpec(
        key="reframer_score",
        signed=False,
        family="subspace",
        tier="tier2_sensitive",
        pure_dense_invariant=False,
        shared_stance_invariant=False,
        notes="Grassmannian top-2 subspace rotation alignment; sensitive to 2D subspace swaps.",
    ),
    DescriptorSpec(
        key="satellite_score",
        signed=False,
        family="faction",
        tier="tier2_sensitive",
        pure_dense_invariant=False,
        shared_stance_invariant=False,
        notes="Within-faction residual growth; sensitive to discrete k-means cluster boundaries.",
    ),
    DescriptorSpec(
        key="bridge_score",
        signed=False,
        family="faction",
        tier="tier2_applicability_gated",
        pure_dense_invariant=False,
        shared_stance_invariant=False,
        notes="Centered-delta simplex convex-hull bridge; strictly gated on >=2 multi-member factions (N/A is not 0).",
    ),
    DescriptorSpec(
        key="vortex_score",
        signed=False,
        family="plane",
        tier="tier3_sensitive",
        pure_dense_invariant=False,
        shared_stance_invariant=False,
        notes="Signed 2D principal-plane circulation; fragile to 2D PCA plane rotation across encoders.",
    ),
    DescriptorSpec(
        key="goalpost_score",
        signed=False,
        family="motion",
        tier="tier3_sparse",
        pure_dense_invariant=False,
        shared_stance_invariant=False,
        notes="Peer-approach escape detector; rare/sparse across natural deliberation corpora.",
    ),
)

DESCRIPTOR_BY_KEY: Dict[str, DescriptorSpec] = {spec.key: spec for spec in DESCRIPTOR_REGISTRY}
ACTIVE_13_KEYS: Tuple[str, ...] = tuple(spec.key for spec in DESCRIPTOR_REGISTRY if spec.key != "goalpost_score")
TIER1_PURE_DENSE_KEYS: Tuple[str, ...] = tuple(spec.key for spec in DESCRIPTOR_REGISTRY if spec.pure_dense_invariant)
TIER1_SHARED_STANCE_KEYS: Tuple[str, ...] = tuple(spec.key for spec in DESCRIPTOR_REGISTRY if spec.shared_stance_invariant)


def get_descriptor_tiers() -> Dict[str, Dict[str, object]]:
    return {
        spec.key: {
            "tier": spec.tier,
            "family": spec.family,
            "signed": spec.signed,
            "pure_dense_invariant": spec.pure_dense_invariant,
            "shared_stance_invariant": spec.shared_stance_invariant,
        }
        for spec in DESCRIPTOR_REGISTRY
    }


def _extract_descriptor_vector(audit: Dict[str, Any], key: str) -> Tuple[np.ndarray, bool, Optional[str]]:
    profs = list(audit.get("speaker_profiles", []))
    vec = np.array([float(p.get(key, 0.0)) for p in profs], dtype=float)
    app_map = audit.get("descriptor_applicability", {})
    if isinstance(app_map, dict) and key in app_map:
        entry = app_map[key]
        return vec, bool(entry.get("applicable", True)), entry.get("reason")
    if key == "bridge_score":
        app = bool(audit.get("bridge_applicable", True))
        return vec, app, None if app else str(audit.get("bridge_na_reason") or "bridge_not_applicable")
    return vec, True, None


def _compare_single_trace(
    audit_a: Dict[str, Any],
    audit_b: Dict[str, Any],
    spec: DescriptorSpec,
) -> Dict[str, Any]:
    va, app_a, rsn_a = _extract_descriptor_vector(audit_a, spec.key)
    vb, app_b, rsn_b = _extract_descriptor_vector(audit_b, spec.key)

    if not app_a or not app_b:
        reason = rsn_a if not app_a else rsn_b
        side = "both" if (not app_a and not app_b) else ("a_only" if not app_a else "b_only")
        return {
            "category": "not_applicable",
            "na_reason": reason or "not_applicable",
            "na_side": side,
            "rho": None,
            "top_agree": None,
            "sign_agree": None,
        }

    zero_a = va.size == 0 or float(np.max(np.abs(va))) <= 1e-12
    zero_b = vb.size == 0 or float(np.max(np.abs(vb))) <= 1e-12
    if zero_a and zero_b:
        return {
            "category": "sparse_zero",
            "na_reason": None,
            "na_side": None,
            "rho": None,
            "top_agree": None,
            "sign_agree": None,
        }

    if zero_a != zero_b or float(np.std(va)) <= 1e-12 or float(np.std(vb)) <= 1e-12:
        rho: Optional[float] = 0.0
    else:
        r_stat = spearmanr(va, vb).statistic
        rho = float(r_stat) if (r_stat is not None and math.isfinite(float(r_stat))) else 0.0

    mag_a = np.abs(va) if spec.signed else va
    mag_b = np.abs(vb) if spec.signed else vb
    if float(np.max(mag_a)) > 1e-12 and float(np.max(mag_b)) > 1e-12:
        idx_a = int(np.argmax(mag_a))
        idx_b = int(np.argmax(mag_b))
        top_agree = bool(idx_a == idx_b)
        sign_agree = (
            bool(np.sign(va[idx_a]) == np.sign(vb[idx_b])) if spec.signed else None
        )
    else:
        top_agree = False
        sign_agree = False if spec.signed else None

    return {
        "category": "computed_active",
        "na_reason": None,
        "na_side": None,
        "rho": rho,
        "top_agree": top_agree,
        "sign_agree": sign_agree,
    }


def evaluate_descriptor_pair(
    audits_a: Dict[str, Dict[str, Any]],
    audits_b: Dict[str, Dict[str, Any]],
    trace_ids: Sequence[str],
    specs: Sequence[DescriptorSpec] = DESCRIPTOR_REGISTRY,
) -> Dict[str, Any]:
    """Compare two sets of geometry audits with strict 3-way applicability separation
    (`computed_active`, `not_applicable`, `sparse_zero`). Never averages N/A zeros into scores."""
    tids = list(trace_ids)
    M = len(tids)
    desc_out: Dict[str, Any] = {}

    for spec in specs:
        n_computed = 0
        n_na = 0
        n_sparse = 0
        na_reasons: collections.Counter[str] = collections.Counter()
        rhos: List[float] = []
        rho_pass = 0
        top_pass = 0
        sign_pass = 0

        for tid in tids:
            c = _compare_single_trace(audits_a[tid], audits_b[tid], spec)
            cat = c["category"]
            if cat == "not_applicable":
                n_na += 1
                na_reasons[str(c["na_reason"])] += 1
            elif cat == "sparse_zero":
                n_sparse += 1
            else:
                n_computed += 1
                if c["rho"] is not None:
                    rhos.append(float(c["rho"]))
                    if float(c["rho"]) >= 0.5:
                        rho_pass += 1
                if c["top_agree"] is True:
                    top_pass += 1
                if spec.signed and c["sign_agree"] is True:
                    sign_pass += 1

        n_applicable = n_computed + n_sparse
        if n_applicable == 0:
            verdict = "NOT_APPLICABLE"
        elif n_computed < max(1, int(math.ceil(0.4 * n_applicable))):
            verdict = "SPARSE"
        else:
            rho_ok = (rho_pass / float(n_computed)) >= 0.80
            top_ok = (top_pass / float(n_computed)) >= 0.60
            sign_ok = True if not spec.signed else ((sign_pass / float(n_computed)) >= 0.80)
            verdict = "PASS" if (rho_ok and top_ok and sign_ok) else "FAIL"

        desc_out[spec.key] = {
            "tier": spec.tier,
            "family": spec.family,
            "signed": spec.signed,
            "n_traces": M,
            "computed_active": n_computed,
            "not_applicable": n_na,
            "sparse_zero": n_sparse,
            "applicable_total": n_applicable,
            "na_reasons": dict(na_reasons.most_common()),
            "verdict": verdict,
            "mean_rho": round(float(np.mean(rhos)), 4) if rhos else None,
            "median_rho": round(float(np.median(rhos)), 4) if rhos else None,
            "rho_ge_05_count": rho_pass,
            "rho_ge_05_frac_computed": round(rho_pass / float(n_computed), 4) if n_computed > 0 else None,
            "top_agree_frac_computed": round(top_pass / float(n_computed), 4) if n_computed > 0 else None,
            "sign_agree_frac_computed": (
                round(sign_pass / float(n_computed), 4) if (spec.signed and n_computed > 0) else None
            ),
        }

    active_keys = [k for k in ACTIVE_13_KEYS if k in desc_out]
    t1_keys = [k for k in TIER1_SHARED_STANCE_KEYS if k in desc_out]
    t1_dense_keys = [k for k in TIER1_PURE_DENSE_KEYS if k in desc_out]

    active_rhos = [float(desc_out[k]["mean_rho"]) for k in active_keys if desc_out[k]["mean_rho"] is not None]
    t1_rhos = [float(desc_out[k]["mean_rho"]) for k in t1_keys if desc_out[k]["mean_rho"] is not None]
    t1_dense_rhos = [float(desc_out[k]["mean_rho"]) for k in t1_dense_keys if desc_out[k]["mean_rho"] is not None]

    return {
        "n_traces": M,
        "pass_count_13": sum(1 for k in active_keys if desc_out[k]["verdict"] == "PASS"),
        "mean_rho_13": round(float(np.mean(active_rhos)), 4) if active_rhos else None,
        "tier1_pass_7": sum(1 for k in t1_keys if desc_out[k]["verdict"] == "PASS"),
        "tier1_mean_rho_7": round(float(np.mean(t1_rhos)), 4) if t1_rhos else None,
        "tier1_dense_pass_4": sum(1 for k in t1_dense_keys if desc_out[k]["verdict"] == "PASS"),
        "tier1_dense_mean_rho_4": round(float(np.mean(t1_dense_rhos)), 4) if t1_dense_rhos else None,
        "descriptors": desc_out,
    }
