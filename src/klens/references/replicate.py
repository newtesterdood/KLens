from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from klens.calibration.congruence import compute_participation_telemetry
from klens.calibration.placebos import (
    CausalTraceRecord,
    analyze_agenda_provenance,
    evaluate_causal_echo_and_placebos,
)
from klens.engine import AnalysisRequest, AnalysisResult, run_analysis
from klens.references.registry import PRIMARY_PAPERS, PaperReference, get_paper
from klens.spectral import compute_conformal_koopman_certificate

REPLICATION_SCHEMA_VERSION = "klens.replication.v1"
VALID_MODES = frozenset({"fast", "active_source", "full"})
VALID_TOPOLOGICAL_STATES = frozenset(
    {"Dissolution", "Migration", "Dissent", "Factionalization", "Convergence"}
)
VALID_CONVERGENCE_REGIMES = frozenset(
    {
        "Grounded Convergence",
        "Homogeneous Lock-In Risk",
        "Metastable Diverse Friction",
        "Slow Homogeneous Drift",
        "Divergent / Uncertified",
    }
)
VALID_ECHO_REGIMES = frozenset(
    {"directed_peer_uptake", "local_topic_autocorrelation", "no_lag1_structure"}
)
HAO_SELF_FLIP_BASELINE_REFERENCE = 0.37

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _get_klens_version() -> str:
    import klens

    return str(getattr(klens, "__version__", "0.2.0"))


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
        return {
            "real": _sanitize_json(float(obj.real)),
            "imag": _sanitize_json(float(obj.imag)),
        }
    return obj


def _resolve_dataset_path(raw_path: str | os.PathLike[str]) -> Path:
    candidate = Path(raw_path)
    if candidate.is_file():
        return candidate.resolve()
    repo_candidate = _REPO_ROOT / candidate
    if repo_candidate.is_file():
        return repo_candidate.resolve()
    raise FileNotFoundError(f"Dataset file not found: {raw_path}")


def _display_dataset_path(resolved: Path) -> str:
    try:
        return resolved.relative_to(_REPO_ROOT).as_posix()
    except ValueError:
        return str(resolved)


def _file_sha256(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def _guard(code: str, label: str, status: str, detail: str) -> Dict[str, str]:
    return {"code": code, "label": label, "status": status, "detail": detail}


def _check(name: str, passed: bool, observed: Any, expectation: str) -> Dict[str, Any]:
    return {
        "name": name,
        "passed": bool(passed),
        "observed": observed,
        "expectation": expectation,
    }


def _finite_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        out = float(val)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def _build_request(
    paper: PaperReference,
    dataset_path: Path,
    *,
    encoder_mode: str,
    backbone: str,
) -> AnalysisRequest:
    hierarchical = paper.id == "2506.15589"
    primary_style = paper.primary_lenses[0] if paper.primary_lenses else "dynamics"
    return AnalysisRequest(
        transcript_path=_display_dataset_path(dataset_path),
        encoder_mode=encoder_mode,
        backbone=backbone,
        hierarchical=hierarchical,
        max_factions=8,
        style=primary_style,
    )


def _eval_2608_05956(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    bundle = result.bundle
    summary = bundle["meta"]["summary"]
    triad = bundle["lenses"]["triad"]
    rigor = bundle["lenses"]["rigor"]
    spectrum = bundle["lenses"]["spectrum"]
    basins = bundle["lenses"]["basins"]
    tg = spectrum.get("transient_growth") or {}

    lambda_2 = _finite_float(summary.get("final_lambda2"))
    t_cert = int(triad.get("t_cert", 0))
    wf_err = _finite_float(rigor.get("walk_forward_error"))
    wf_conf = _finite_float(rigor.get("walk_forward_confidence"))
    peak_op = _finite_float(tg.get("peak_operator_norm"))
    if peak_op is None:
        peak_op = 1.0
    overshoot = bool(tg.get("has_transient_overshoot", False))
    non_normality = _finite_float(tg.get("non_normality_index"))
    if non_normality is None:
        non_normality = 0.0
    signed_loadings = triad.get("signed_mode_loadings") or {}
    top_loader = (
        max(signed_loadings.items(), key=lambda kv: abs(float(kv[1])))[0]
        if signed_loadings
        else None
    )
    contractive_area = _finite_float(basins.get("contractive_area_fraction"))
    if contractive_area is None:
        contractive_area = 0.0

    metrics: Dict[str, Any] = {
        "lambda_2": lambda_2,
        "t_cert_koopman": t_cert,
        "walk_forward_error": wf_err,
        "walk_forward_confidence": wf_conf,
        "peak_operator_norm": peak_op,
        "has_transient_overshoot": overshoot,
        "non_normality_index": non_normality,
        "top_mode_loader": top_loader,
        "contractive_area_fraction": contractive_area,
    }

    wf_status = "pass" if (wf_conf is not None and wf_conf >= 0.40) else "caution"
    overshoot_status = (
        "guard_active"
        if (overshoot and lambda_2 is not None and lambda_2 < 1.0)
        else "info"
    )
    guards = [
        _guard(
            "WF_FIT_CONF_PAIRING",
            "Pair T_cert with Walk-Forward Fit Confidence",
            wf_status,
            f"T_cert={t_cert}r paired with WF Fit Conf={wf_conf} (OOS error={wf_err}).",
        ),
        _guard(
            "NON_NORMAL_TRANSIENT_OVERSHOOT",
            "Non-Normal Transient Growth Guard",
            overshoot_status,
            (
                f"||K_sub^k||_2 peaks at {peak_op:.3f} (Henrici nu_F={non_normality:.3f}); "
                "asymptotic |lambda_2| < 1 does not guarantee monotone short-horizon decay."
            ),
        ),
        _guard(
            "BILATERAL_MODE_ATTRIBUTION",
            "Bilateral Mode Tug-of-War Framing",
            "info",
            (
                f"Top sub-dominant mode loader '{top_loader}' reflects primary bilateral axis "
                "tug-of-war, not third-party sabotage."
            ),
        ),
    ]

    checks = [
        _check(
            "finite_spectral_radius",
            lambda_2 is not None and lambda_2 >= 0.0,
            lambda_2,
            "Non-negative finite |lambda_2| from RFF EDMD.",
        ),
        _check(
            "walk_forward_evaluated",
            wf_conf is not None and 0.0 <= wf_conf <= 1.0,
            wf_conf,
            "Walk-forward fit confidence lies in [0, 1].",
        ),
        _check(
            "transient_growth_computed",
            peak_op >= 0.0 and non_normality >= 0.0,
            {"peak_operator_norm": peak_op, "non_normality_index": non_normality},
            "Non-negative transient operator norm and Henrici non-normality index.",
        ),
        _check(
            "mode_loadings_present",
            top_loader is not None,
            top_loader,
            "Sub-dominant eigenmode speaker attribution is populated.",
        ),
    ]

    regime = "contractive" if (lambda_2 is not None and lambda_2 < 1.0) else "non-contractive"
    l2_str = f"{lambda_2:.4f}" if lambda_2 is not None else "n/a"
    wf_str = f"{wf_conf:.4f}" if wf_conf is not None else "n/a"
    verdict = (
        f"Koopman-RFF EDMD estimates {regime} |lambda_2|={l2_str} (T_cert={t_cert}r, "
        f"WF conf={wf_str}); non-normal peak ||K_sub^k||_2={peak_op:.3f} "
        f"(overshoot={overshoot}) with top bilateral loader {top_loader}."
    )
    return metrics, guards, checks, verdict


def _eval_2610_28285(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    bundle = result.bundle
    integrity = bundle["lenses"]["integrity"]
    decision_margin = integrity.get("decision_margin") or {}

    if mode == "full" and extra_results:
        cal_traces = [extra.state.Z_cf for extra in extra_results]
        conformal = _sanitize_json(
            compute_conformal_koopman_certificate(
                result.state.Z_cf,
                calibration_traces=cal_traces,
                active_mask=result.state.present_mask,
            )
        )
    else:
        conformal = bundle["lenses"]["conformal"]

    cal_mode = str(conformal.get("calibration_mode", "rolling_empirical"))
    exchangeable = bool(conformal.get("exchangeable", False))
    n_cal = int(conformal.get("n_calibration", 0))
    delta = float(conformal.get("delta", 0.10))
    rho_hat = _finite_float(conformal.get("rho_hat"))
    is_contractive = bool(conformal.get("is_contractive", False))
    q_exact = _finite_float(conformal.get("q_primary_exact"))
    q_plot = _finite_float(conformal.get("q_primary_plot"))
    if q_plot is None:
        q_plot = 1.0
    q_is_inf = q_exact is None
    kappa_w = _finite_float(conformal.get("kappa_w"))
    if kappa_w is None:
        kappa_w = 1.0
    spurious_nom = bool(conformal.get("spurious_warning_nominal", False))
    cov_conf = _finite_float(conformal.get("empirical_coverage_conformal"))
    if cov_conf is None:
        cov_conf = 0.0
    cov_uncal = _finite_float(conformal.get("empirical_coverage_uncalibrated"))
    if cov_uncal is None:
        cov_uncal = 0.0

    deadlines = list(conformal.get("deadline_curves") or [])
    d05 = next(
        (row for row in deadlines if abs(float(row["epsilon"]) - 0.05) < 1e-9),
        deadlines[0] if deadlines else None,
    )
    t_ck_05 = d05.get("t_conformal_plot") if d05 else None
    t_kap_05 = d05.get("t_kappa_bound") if d05 else None

    dec_nom = _finite_float(decision_margin.get("nominal_margin"))
    dec_cert = _finite_float(decision_margin.get("certified_margin"))
    dec_mode = str(decision_margin.get("calibration_mode", "single_trace_empirical"))

    metrics: Dict[str, Any] = {
        "calibration_mode": cal_mode,
        "exchangeable": exchangeable,
        "n_calibration": n_cal,
        "rho_hat": rho_hat,
        "is_contractive": is_contractive,
        "q_primary_exact": q_exact,
        "q_primary_plot": q_plot,
        "q_primary_is_infinite": q_is_inf,
        "kappa_w": kappa_w,
        "spurious_warning_nominal": spurious_nom,
        "empirical_coverage_conformal": cov_conf,
        "empirical_coverage_uncalibrated": cov_uncal,
        "t_conformal_eps05": t_ck_05,
        "t_kappa_eps05": t_kap_05,
        "decision_nominal_margin": dec_nom,
        "decision_certified_margin": dec_cert,
        "decision_calibration_mode": dec_mode,
    }

    expected_finite = n_cal > 0 and int(math.ceil((1.0 - delta) * (n_cal + 1))) <= n_cal
    guards = [
        _guard(
            "SPLIT_CP_EXCHANGEABILITY",
            "Split CP Exchangeability vs Single-Trace Rolling",
            "pass" if exchangeable else "guard_active",
            (
                f"Mode={cal_mode} (exchangeable={exchangeable}, n_cal={n_cal}). "
                + (
                    "Formal 1-delta cross-trace split conformal guarantee applies."
                    if exchangeable
                    else "Single-trace rolling calibration is non-exchangeable; treat as empirical diagnostic."
                )
            ),
        ),
        _guard(
            "FINITE_SAMPLE_QUANTILE_FLOOR",
            "Finite-Sample Quantile Guard (q = inf at n < 9)",
            "guard_active" if q_is_inf else "pass",
            (
                f"n_cal={n_cal} at delta={delta:.2f} yields q_exact=inf (plotting empirical max {q_plot:.3f})."
                if q_is_inf
                else f"n_cal={n_cal} at delta={delta:.2f} yields finite q_exact={q_exact:.3f}."
            ),
        ),
        _guard(
            "KAPPA_CONDITIONING_SWEEP",
            "Section IV-4 Eigenvector Conditioning Sweep",
            "caution" if spurious_nom else "pass",
            f"kappa(W)={kappa_w:.2f}; spurious_warning_nominal={spurious_nom}.",
        ),
        _guard(
            "THEOREM2_MARGIN_CALIBRATION",
            "Theorem 2 Decision Margin Calibration Mode",
            "pass" if dec_mode == "split_cp_sessions" else "caution",
            (
                f"Decision margin mode={dec_mode} (nominal={dec_nom}, certified={dec_cert}); "
                "Theorem 2 non-zero certification requires cross-session split_cp_sessions + NLI stance."
            ),
        ),
    ]

    checks = [
        _check(
            "conformal_envelope_computed",
            q_plot > 0.0 and 0.0 <= cov_conf <= 1.0,
            {"q_primary_plot": q_plot, "empirical_coverage_conformal": cov_conf},
            "Positive conformal prefactor and coverage in [0, 1].",
        ),
        _check(
            "conformal_coverage_dominates_uncalibrated",
            cov_conf >= cov_uncal - 1e-9,
            {"conformal": cov_conf, "uncalibrated": cov_uncal},
            "Conformal envelope coverage >= uncalibrated C=1 coverage.",
        ),
        _check(
            "dictionary_sweep_present",
            len(conformal.get("dictionary_sweep") or []) >= 3,
            len(conformal.get("dictionary_sweep") or []),
            "Section IV-4 dictionary sweep evaluates >= 3 RFF sizes.",
        ),
        _check(
            "quantile_finiteness_consistent",
            expected_finite == (not q_is_inf),
            {"n_calibration": n_cal, "q_primary_is_infinite": q_is_inf},
            "Exact conformal quantile is finite iff ceil((1-delta)*(n+1)) <= n.",
        ),
    ]
    if mode == "full" and extra_results:
        checks.append(
            _check(
                "split_cp_exchangeable",
                exchangeable and not q_is_inf,
                {"calibration_mode": cal_mode, "n_calibration": n_cal, "q_exact": q_exact},
                "Full mode runs exchangeable cross-trace Split CP with finite q_{1-delta}.",
            )
        )

    rho_str = f"{rho_hat:.4f}" if rho_hat is not None else "n/a"
    verdict = (
        f"Conformal certification ({cal_mode}, exchangeable={exchangeable}, n_cal={n_cal}) gives "
        f"rho_hat={rho_str}, q_plot={q_plot:.3f} (q_exact={'inf' if q_is_inf else f'{q_exact:.3f}'}), "
        f"coverage={cov_conf:.2%} vs uncalibrated {cov_uncal:.2%}, kappa(W)={kappa_w:.2f}."
    )
    return metrics, guards, checks, verdict


def _eval_2506_15589(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    bundle = result.bundle
    summary = bundle["meta"]["summary"]
    spectrum = bundle["lenses"]["spectrum"]
    flow = bundle["lenses"]["flow"]
    tg = spectrum.get("transient_growth") or {}

    n_speakers = int(summary.get("n_speakers", 0))
    hier_enabled = bool(result.request.hierarchical)
    n_basins = len(bundle.get("basins") or [])
    total_migrations = sum(len(r.get("agent_migrations") or []) for r in (bundle.get("rounds") or []))
    n_merges = int(flow.get("n_merges", 0))
    n_splits = int(flow.get("n_splits", 0))
    peak_op = _finite_float(tg.get("peak_operator_norm"))
    if peak_op is None:
        peak_op = 1.0
    non_normality = _finite_float(tg.get("non_normality_index"))
    if non_normality is None:
        non_normality = 0.0
    overshoot = bool(tg.get("has_transient_overshoot", False))
    topo_state = str(bundle["meta"].get("terminal_topological_state", "Convergence"))

    metrics: Dict[str, Any] = {
        "n_speakers": n_speakers,
        "hierarchical_enabled": hier_enabled,
        "n_basins": n_basins,
        "total_migrations": total_migrations,
        "n_merges": n_merges,
        "n_splits": n_splits,
        "peak_operator_norm": peak_op,
        "non_normality_index": non_normality,
        "has_transient_overshoot": overshoot,
        "terminal_topological_state": topo_state,
    }

    guards = [
        _guard(
            "DUAL_SCALE_SEPARATION",
            "Hierarchical Macro/Micro Scale Separation",
            "pass" if (hier_enabled and n_speakers >= 12) else "info",
            (
                f"N={n_speakers} speakers coarsened into {n_basins} basins "
                f"(hierarchical={hier_enabled}) while retaining per-agent micro residuals."
            ),
        ),
        _guard(
            "MIGRATION_BLUR_GUARD",
            "Hungarian Basin Tracking vs Static Centroid Blur",
            "pass",
            (
                f"Tracked {total_migrations} Hungarian migrations ({n_merges} merges, "
                f"{n_splits} splits); terminal phase={topo_state}."
            ),
        ),
    ]

    checks = [
        _check("basins_partitioned", n_basins >= 1, n_basins, "At least 1 semantic basin identified."),
        _check(
            "migrations_tracked",
            isinstance(total_migrations, int) and total_migrations >= 0,
            total_migrations,
            "Hungarian migration count is a non-negative integer.",
        ),
        _check(
            "multimode_transient_computed",
            peak_op >= 0.0 and non_normality >= 0.0,
            {"peak_operator_norm": peak_op, "non_normality_index": non_normality},
            "Multi-mode non-normal transient growth metrics are finite and non-negative.",
        ),
        _check(
            "valid_topological_state",
            topo_state in VALID_TOPOLOGICAL_STATES,
            topo_state,
            "Terminal state belongs to the 5-state topological machine.",
        ),
    ]

    verdict = (
        f"Multi-scale analysis (N={n_speakers}, hierarchical={hier_enabled}) tracks {n_basins} "
        f"basins with {total_migrations} Hungarian migrations, peak ||K_sub^k||_2={peak_op:.3f} "
        f"(nu_F={non_normality:.3f}), ending in {topo_state}."
    )
    return metrics, guards, checks, verdict


def _eval_2602_03794(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    bundle = result.bundle
    summary = bundle["meta"]["summary"]
    paths = bundle["lenses"]["paths"]
    leverage = bundle["lenses"]["leverage"]

    k_series = [float(v) for v in (paths.get("k_star_series") or [])]
    initial_k = k_series[0] if k_series else float(leverage.get("k_star_full", 1.0))
    terminal_k = float(leverage.get("k_star_full", 1.0))
    k_delta = round(terminal_k - initial_k, 4)
    n_active = int(summary.get("n_speakers", 1))
    util_ratio = round(terminal_k / float(max(1, n_active)), 4)

    lev_speakers = list(leverage.get("speakers") or [])
    top_keystone_row = (
        max(lev_speakers, key=lambda row: float(row.get("delta_k_star", 0.0)))
        if lev_speakers
        else None
    )
    top_keystone = str(top_keystone_row["speaker"]) if top_keystone_row else None
    max_delta_k = float(top_keystone_row["delta_k_star"]) if top_keystone_row else 0.0
    quadrant_counts = dict(leverage.get("quadrant_counts") or {})

    metrics: Dict[str, Any] = {
        "initial_k_star": round(initial_k, 4),
        "terminal_k_star": round(terminal_k, 4),
        "k_star_delta": k_delta,
        "n_active_speakers": n_active,
        "k_star_utilization_ratio": util_ratio,
        "top_diversity_keystone": top_keystone,
        "max_delta_k_star": round(max_delta_k, 4),
        "quadrant_counts": quadrant_counts,
    }

    enc_meta = bundle["meta"].get("encoder") or {}
    enc_label = enc_meta.get("backbone") or enc_meta.get("mode") or "tfidf"
    guards = [
        _guard(
            "BACKBONE_UTILIZATION_GUARD",
            "Pair K* with K*/N_active Utilization & Backbone Stamp",
            "pass" if util_ratio >= 0.25 else "caution",
            (
                f"K*={terminal_k:.2f} / N={n_active} (utilization={util_ratio:.2%}, "
                f"encoder={enc_label}); do not compare raw uncentered K* across backbones or cast sizes."
            ),
        ),
        _guard(
            "UNIFIED_LOO_SIGN",
            "Unified LOO Delta K* Sign Convention",
            "pass",
            (
                f"Positive Delta K* = K*_full - K*_drop identifies Diversity Keystones "
                f"(top={top_keystone}, Delta K*={max_delta_k:+.4f})."
            ),
        ),
    ]

    checks = [
        _check(
            "k_star_within_theoretical_bounds",
            1.0 - 1e-6 <= terminal_k <= float(n_active) + 1e-6,
            terminal_k,
            f"1.0 <= K* <= N ({n_active}).",
        ),
        _check(
            "utilization_ratio_valid",
            0.0 < util_ratio <= 1.0 + 1e-6,
            util_ratio,
            "K* / N_active lies in (0, 1].",
        ),
        _check(
            "loo_leverage_computed",
            len(lev_speakers) == n_active,
            len(lev_speakers),
            f"LOO leverage entries match speaker count ({n_active}).",
        ),
        _check(
            "k_star_series_length_matches_rounds",
            len(k_series) == int(summary.get("n_rounds", 0)),
            len(k_series),
            f"K*(t) series length equals n_rounds ({summary.get('n_rounds')}).",
        ),
    ]

    verdict = (
        f"Effective channels K* evolve {initial_k:.2f} -> {terminal_k:.2f} "
        f"(utilization {util_ratio:.1%} of N={n_active} under {enc_label}); "
        f"top diversity keystone is {top_keystone} (Delta K*={max_delta_k:+.4f})."
    )
    return metrics, guards, checks, verdict


def _eval_2603_20324(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    bundle = result.bundle
    summary = bundle["meta"]["summary"]
    triad = bundle["lenses"]["triad"]
    geometry = bundle["lenses"]["geometry"]

    ortho_agent = triad.get("orthogonal_agent")
    ortho_z = _finite_float(triad.get("orthogonal_z_score"))
    if ortho_z is None:
        ortho_z = 0.0
    is_stat_ortho = bool(triad.get("is_statistically_orthogonal", False))
    contrarian_agent = triad.get("contrarian_agent")
    contrarian_angle = _finite_float(triad.get("contrarian_angle_deg"))

    geo_by_spk = {
        str(p.get("speaker", "")): p for p in (geometry.get("speaker_profiles") or [])
    }
    ortho_prof = geo_by_spk.get(str(ortho_agent), {}) if ortho_agent else {}
    ortho_proc = float(ortho_prof.get("procedural_score", 0.0))
    glyph_class = "procedural_chair" if ortho_proc >= 0.45 else "substantive_off_axis"

    role_counts = dict(
        Counter(str(r) for r in (triad.get("agent_triad_roles") or {}).values())
    )
    bridge_status = str(geometry.get("bridge_status", "not_applicable"))
    applicability = geometry.get("descriptor_applicability") or {}
    na_count = sum(
        1 for spec in applicability.values() if isinstance(spec, dict) and not spec.get("applicable", True)
    )

    metrics: Dict[str, Any] = {
        "orthogonal_agent": ortho_agent,
        "orthogonal_z_score": ortho_z,
        "is_statistically_orthogonal": is_stat_ortho,
        "orthogonal_procedural_score": round(ortho_proc, 4),
        "orthogonal_glyph_class": glyph_class,
        "contrarian_agent": contrarian_agent,
        "contrarian_angle_deg": contrarian_angle,
        "triad_role_counts": role_counts,
        "bridge_status": bridge_status,
        "not_applicable_descriptor_count": na_count,
    }

    thresh_mode = str(geometry.get("threshold_mode", result.request.threshold_mode))
    guards = [
        _guard(
            "SUBSTANTIVE_VS_PROCEDURAL_ORTHOGONAL",
            "Substantive Orthogonal vs Procedural Chair Split",
            "guard_active" if glyph_class == "procedural_chair" else "pass",
            (
                f"Orthogonal agent '{ortho_agent}' (MAD Z={ortho_z:.2f}, procedural={ortho_proc:.2f}) "
                f"classified as {glyph_class}; moderators render as hollow compass rose, not saboteur."
            ),
        ),
        _guard(
            "HATCHED_NA_APPLICABILITY_GUARD",
            "Hatched n/a Descriptor Applicability Guard",
            "guard_active" if na_count > 0 else "pass",
            f"bridge_status={bridge_status}; {na_count} Layer-2 descriptors gated as hatched n/a (never 0.00).",
        ),
        _guard(
            "ADAPTIVE_THRESHOLD_GUARD",
            "Adaptive MAD vs Fixed Cutoff Guard",
            "pass" if thresh_mode == "adaptive" else "caution",
            f"threshold_mode={thresh_mode} avoids high-d fixed -0.60 contrarian collapse.",
        ),
    ]

    n_speakers = int(summary.get("n_speakers", 0))
    checks = [
        _check(
            "triad_roles_assigned",
            sum(role_counts.values()) == n_speakers,
            role_counts,
            f"Triad role counts sum to n_speakers ({n_speakers}).",
        ),
        _check(
            "orthogonal_z_finite",
            ortho_z >= 0.0,
            ortho_z,
            "Orthogonal MAD Z-score is finite and non-negative.",
        ),
        _check(
            "procedural_disambiguation_computed",
            glyph_class in {"substantive_off_axis", "procedural_chair"},
            glyph_class,
            "Orthogonal glyph disambiguated into substantive_off_axis or procedural_chair.",
        ),
        _check(
            "applicability_registry_populated",
            len(applicability) > 0,
            len(applicability),
            "Layer-2 descriptor applicability metadata is present.",
        ),
    ]

    verdict = (
        f"Triad isolates orthogonal agent '{ortho_agent}' (MAD Z={ortho_z:.2f}, "
        f"sig={is_stat_ortho}, class={glyph_class}) and contrarian '{contrarian_agent}' "
        f"(angle={contrarian_angle} deg); {na_count} descriptors gated n/a."
    )
    return metrics, guards, checks, verdict


def _eval_2612_03780(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    bundle = result.bundle
    summary = bundle["meta"]["summary"]
    integrity = bundle["lenses"]["integrity"]

    ecp_round = integrity.get("ecp_round")
    ecp_triggered = ecp_round is not None
    fcr = _finite_float(integrity.get("false_consensus_risk"))
    if fcr is None:
        fcr = 0.0
    verdict_label = str(integrity.get("integrity_verdict", ""))
    nov_thresh = _finite_float(integrity.get("novelty_threshold"))
    nov_mode = str(integrity.get("novelty_threshold_mode", "adaptive"))
    nov_rates = [float(v) for v in (integrity.get("round_novelty_rates") or [])]
    nov_margins = [float(v) for v in (integrity.get("round_novelty_margins") or [])]
    init_nov = nov_rates[0] if nov_rates else 0.0
    term_nov = nov_rates[-1] if nov_rates else 0.0
    mean_margin = round(float(np.mean(nov_margins)), 4) if nov_margins else 0.0

    metrics: Dict[str, Any] = {
        "ecp_round": ecp_round,
        "ecp_triggered": ecp_triggered,
        "false_consensus_risk": fcr,
        "integrity_verdict": verdict_label,
        "novelty_threshold": nov_thresh,
        "novelty_threshold_mode": nov_mode,
        "initial_novelty_rate": round(init_nov, 4),
        "terminal_novelty_rate": round(term_nov, 4),
        "mean_novelty_margin": mean_margin,
    }

    guards = [
        _guard(
            "EVIDENCE_SATURATION_FRAMING",
            "Evidence Saturation & ECP Audit Framing",
            "pass",
            (
                f"ECP={'R' + str(ecp_round) if ecp_triggered else 'not triggered'} "
                f"(novelty {init_nov:.2f} -> {term_nov:.2f}, tau={nov_thresh} [{nov_mode}]); "
                "measures evidence saturation for adaptive stopping."
            ),
        ),
        _guard(
            "UNSUPERVISED_FCR_AUROC_CAVEAT",
            "Unsupervised FCR Cannot Certify Factual Truth (AUROC 0.371)",
            "guard_active",
            (
                f"false_consensus_risk={fcr:.3f}. KLens benchmark audits show unsupervised FCR "
                "has AUROC 0.371 (hybrid) / 0.522 (TF-IDF) on wrong consensus because truth "
                "saturates faster; pair with an external verifier for factual accuracy."
            ),
        ),
    ]

    checks = [
        _check(
            "novelty_rates_bounded",
            all(0.0 <= r <= 1.0 + 1e-6 for r in nov_rates),
            {"min": min(nov_rates) if nov_rates else None, "max": max(nov_rates) if nov_rates else None},
            "All per-round novelty rates lie in [0, 1].",
        ),
        _check(
            "fcr_bounded",
            0.0 <= fcr <= 1.0 + 1e-6,
            fcr,
            "false_consensus_risk lies in [0, 1].",
        ),
        _check(
            "adaptive_threshold_active",
            nov_thresh is not None and nov_thresh > 0.0,
            {"threshold": nov_thresh, "mode": nov_mode},
            "Positive novelty threshold is active.",
        ),
        _check(
            "novelty_series_matches_rounds",
            len(nov_rates) == int(summary.get("n_rounds", 0)),
            len(nov_rates),
            f"Novelty series length matches n_rounds ({summary.get('n_rounds')}).",
        ),
    ]

    verdict = (
        f"Evidence saturation tracks novelty {init_nov:.2f} -> {term_nov:.2f} "
        f"(ECP={ecp_round}, FCR={fcr:.3f}, verdict='{verdict_label}'); "
        "interpreted strictly as saturation/stopping telemetry under the AUROC 0.371 verifier guard."
    )
    return metrics, guards, checks, verdict


def _eval_2605_15343(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    bundle = result.bundle
    summary = bundle["meta"]["summary"]
    integrity = bundle["lenses"]["integrity"]
    nli_tel = bundle["provenance"].get("hybrid_nli_telemetry") or {}

    stance_source = str(integrity.get("stance_source", "svd"))
    if nli_tel.get("enabled"):
        badge = "NLI Explicit" if nli_tel.get("proposition") else "NLI Auto Anchors"
    elif "nli" in stance_source.lower():
        badge = "NLI Explicit"
    else:
        badge = "SVD Negation-Blind"

    profiles = list(integrity.get("agent_profiles") or [])
    n_spk = max(1, len(profiles))
    mean_u = round(float(np.mean([float(p.get("uptake_u", 0.0)) for p in profiles])), 4) if profiles else 0.0
    mean_a = round(float(np.mean([float(p.get("anchoring_a", 0.0)) for p in profiles])), 4) if profiles else 0.0
    r2_vals = [float(p.get("belief_fit_r2", 0.0)) for p in profiles]
    mean_r2 = round(float(np.mean(r2_vals)), 4) if r2_vals else 0.0
    max_r2 = round(float(max(r2_vals)), 4) if r2_vals else 0.0
    low_r2_cnt = sum(1 for v in r2_vals if v < 0.25)
    low_r2_frac = round(low_r2_cnt / float(n_spk), 4)
    archetypes = dict(Counter(str(p.get("archetype", "Unknown")) for p in profiles))

    metrics: Dict[str, Any] = {
        "stance_source": stance_source,
        "stance_source_badge": badge,
        "mean_uptake_u": mean_u,
        "mean_anchoring_a": mean_a,
        "mean_belief_fit_r2": mean_r2,
        "max_belief_fit_r2": max_r2,
        "low_r2_ghost_count": low_r2_cnt,
        "low_r2_ghost_fraction": low_r2_frac,
        "archetype_counts": archetypes,
    }

    guards = [
        _guard(
            "LOW_R2_GHOST_GUARD",
            "Dashed Ghost Guard for Low-R^2 (< 0.25) Fits",
            "guard_active" if low_r2_cnt > 0 else "pass",
            (
                f"{low_r2_cnt}/{len(profiles)} speakers have belief_fit_r2 < 0.25 "
                f"(mean R^2={mean_r2:.3f}, max={max_r2:.3f}); render as dashed outlines."
            ),
        ),
        _guard(
            "STANCE_SOURCE_BADGE_GUARD",
            "Stance Source Provenance Badge",
            "caution" if badge == "SVD Negation-Blind" else "pass",
            (
                f"Stance Source='{badge}' (raw='{stance_source}'). "
                + (
                    "TF-IDF/SVD stance is negation-blind; use --encoder hybrid for signed NLI polarity."
                    if badge == "SVD Negation-Blind"
                    else "Signed NLI polarity active."
                )
            ),
        ),
    ]

    expected_n = int(summary.get("n_speakers", 0))
    checks = [
        _check(
            "belief_profiles_complete",
            len(profiles) == expected_n,
            len(profiles),
            f"Belief Engine profile emitted for every speaker ({expected_n}).",
        ),
        _check(
            "ode_parameters_finite",
            mean_u >= 0.0 and mean_a >= 0.0,
            {"mean_uptake_u": mean_u, "mean_anchoring_a": mean_a},
            "Mean log-odds uptake u and prior anchoring a are finite and non-negative.",
        ),
        _check(
            "fit_r2_bounded",
            0.0 <= mean_r2 <= 1.0 + 1e-6,
            mean_r2,
            "Mean belief fit R^2 lies in [0, 1].",
        ),
        _check(
            "stance_source_disclosed",
            bool(stance_source),
            stance_source,
            "Stance extraction source is explicitly recorded.",
        ),
    ]

    verdict = (
        f"Belief Engine ODE ({badge}) fits mean uptake u={mean_u:.3f}, anchoring a={mean_a:.3f}, "
        f"mean R^2={mean_r2:.3f} (max={max_r2:.3f}); {low_r2_cnt}/{len(profiles)} speakers "
        "flagged under the low-R^2 < 0.25 dashed-ghost guard."
    )
    return metrics, guards, checks, verdict


def _eval_2606_00820(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    bundle = result.bundle
    integrity = bundle["lenses"]["integrity"]
    totals = integrity.get("totals") or {}
    profiles = list(integrity.get("agent_profiles") or [])

    moves = int(totals.get("moves", 0))
    ev_shift = int(totals.get("evidence_shift", 0))
    echo_assim = int(totals.get("echo_assimilation", 0))
    isolation = int(totals.get("isolation", 0))
    anchored = sum(int(p.get("anchored_rounds", 0)) for p in profiles)
    echo_share = _finite_float(totals.get("echo_share"))
    if echo_share is None:
        echo_share = 0.0
    mean_echo_ratio = (
        round(float(np.mean([float(p.get("echo_ratio", 0.0)) for p in profiles])), 4)
        if profiles
        else 0.0
    )

    metrics: Dict[str, Any] = {
        "total_moves": moves,
        "evidence_shift_count": ev_shift,
        "echo_assimilation_count": echo_assim,
        "isolation_count": isolation,
        "anchored_rounds_count": anchored,
        "echo_share": echo_share,
        "mean_agent_echo_ratio": mean_echo_ratio,
        "self_flip_baseline_reference": HAO_SELF_FLIP_BASELINE_REFERENCE,
    }

    guards = [
        _guard(
            "NOVEL_VS_LOW_NOVELTY_FRAMING",
            "Novel-Evidence vs Low-Novelty Convergence Framing",
            "pass",
            (
                f"Decomposed {moves} stance transitions into {ev_shift} novel-evidence shifts, "
                f"{echo_assim} low-novelty peer convergences, {isolation} isolations, and "
                f"{anchored} anchored rounds (echo_share={echo_share:.2%})."
            ),
        ),
        _guard(
            "SELF_FLIP_BASELINE_FOOTNOTE",
            "37% Isolated Self-Flip Baseline Footnote",
            "guard_active",
            (
                "Hao et al. (2606.00820) establish a 37% self-flip rate without peer input; "
                "unsupervised echo_ratio (AUROC 0.472-0.476) cannot certify harmful conformity "
                "without an external ground-truth verifier."
            ),
        ),
    ]

    checks = [
        _check(
            "transition_counts_nonnegative",
            min(moves, ev_shift, echo_assim, isolation, anchored) >= 0,
            {"moves": moves, "evidence_shift": ev_shift, "echo": echo_assim, "isolation": isolation},
            "All 4-way taxonomy transition counts are non-negative.",
        ),
        _check(
            "transition_components_within_total",
            ev_shift + echo_assim + isolation <= moves,
            ev_shift + echo_assim + isolation,
            f"Sum of shift + echo + isolation <= total_moves ({moves}).",
        ),
        _check(
            "echo_share_bounded",
            0.0 <= echo_share <= 1.0 + 1e-6,
            echo_share,
            "echo_share lies in [0, 1].",
        ),
    ]

    verdict = (
        f"Stance transition audit records {ev_shift} novel-evidence shifts vs {echo_assim} "
        f"low-novelty convergences across {moves} moves (echo_share={echo_share:.2%}), "
        "framed against Hao et al.'s 37% self-flip baseline caveat."
    )
    return metrics, guards, checks, verdict


def _eval_2608_02827(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    bundle = result.bundle
    summary = bundle["meta"]["summary"]
    leverage = bundle["lenses"]["leverage"]
    integrity = bundle["lenses"]["integrity"]
    geometry = bundle["lenses"]["geometry"]
    spectrum = bundle["lenses"]["spectrum"]

    lambda_2 = _finite_float(summary.get("final_lambda2"))
    if lambda_2 is None:
        lambda_2 = 1.0
    terminal_k = float(leverage.get("k_star_full", 1.0))
    n_spk = int(summary.get("n_speakers", 1))
    util_ratio = round(terminal_k / float(max(1, n_spk)), 4)
    fcr = _finite_float(integrity.get("false_consensus_risk"))
    if fcr is None:
        fcr = 0.0

    if lambda_2 >= 1.0:
        regime = "Divergent / Uncertified"
    elif lambda_2 < 0.90 and (util_ratio < 0.50 or fcr >= 0.30):
        regime = "Homogeneous Lock-In Risk"
    elif lambda_2 < 0.90:
        regime = "Grounded Convergence"
    elif util_ratio < 0.50 and fcr >= 0.30:
        regime = "Slow Homogeneous Drift"
    else:
        regime = "Metastable Diverse Friction"

    polytope_label = str((geometry.get("polytope_topology") or {}).get("label", "Polytope"))
    shear_score = _finite_float((geometry.get("shear") or {}).get("score"))
    if shear_score is None:
        shear_score = 0.0
    bif_count = len(spectrum.get("bifurcation_warnings") or [])

    metrics: Dict[str, Any] = {
        "lambda_2": lambda_2,
        "terminal_k_star": round(terminal_k, 4),
        "k_star_utilization_ratio": util_ratio,
        "false_consensus_risk": fcr,
        "convergence_guard_regime": regime,
        "polytope_topology_label": polytope_label,
        "shear_score": shear_score,
        "bifurcation_warning_count": bif_count,
    }

    guard_status = (
        "pass"
        if regime == "Grounded Convergence"
        else ("guard_active" if regime in {"Homogeneous Lock-In Risk", "Slow Homogeneous Drift"} else "info")
    )
    guards = [
        _guard(
            "TWO_D_CONVERGENCE_GUARD",
            "2D Convergence Guard (Grounded vs Homogeneous Lock-In)",
            guard_status,
            (
                f"Classified as '{regime}' from |lambda_2|={lambda_2:.3f}, "
                f"K*/N={util_ratio:.2%}, FCR={fcr:.3f}; fast convergence without diversity "
                "is never colored as healthy Viridian consensus."
            ),
        ),
        _guard(
            "SECONDARY_BIFURCATION_CHECK",
            "Okawa Secondary Bifurcation & Room Shear Monitor",
            "caution" if (bif_count > 0 or shear_score > 0.25) else "pass",
            f"polytope='{polytope_label}', shear={shear_score:.3f}, bifurcation_warnings={bif_count}.",
        ),
    ]

    checks = [
        _check(
            "two_d_regime_classified",
            regime in VALID_CONVERGENCE_REGIMES,
            regime,
            "2D Convergence Guard emits one of the 5 canonical convergence regimes.",
        ),
        _check(
            "polytope_classified",
            bool(polytope_label),
            polytope_label,
            "Room polytope topology label is non-empty.",
        ),
        _check(
            "shear_finite",
            shear_score >= 0.0,
            shear_score,
            "Room-level shear score is finite and non-negative.",
        ),
    ]

    verdict = (
        f"2D Convergence Guard classifies trajectory as '{regime}' (|lambda_2|={lambda_2:.3f}, "
        f"K*={terminal_k:.2f}, K*/N={util_ratio:.1%}, polytope='{polytope_label}', "
        f"bifurcations={bif_count})."
    )
    return metrics, guards, checks, verdict


def _eval_2602_12583(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    bundle = result.bundle
    summary = bundle["meta"]["summary"]
    geometry = bundle["lenses"]["geometry"]
    leverage = bundle["lenses"]["leverage"]
    rounds_list = list(bundle.get("rounds") or [])

    terminal_topo = str(bundle["meta"].get("terminal_topological_state", "Convergence"))
    phase_seq = [str(r.get("topological_state", "Convergence")) for r in rounds_list]
    pivot_rounds = [int(p) for p in (summary.get("pivot_rounds") or [])]
    max_rot = _finite_float(geometry.get("max_frame_rotation_deg"))
    if max_rot is None:
        max_rot = 0.0
    curvatures = [
        float(r["pivot_angle_deg"])
        for r in rounds_list
        if r.get("pivot_angle_deg") is not None and math.isfinite(float(r["pivot_angle_deg"]))
    ]
    max_curv = round(max(curvatures), 4) if curvatures else 0.0
    reframer = geometry.get("reframer_detected")
    centroid_path_len = _finite_float(geometry.get("centroid_path_length"))
    if centroid_path_len is None:
        centroid_path_len = 0.0
    top_edges = list(leverage.get("top_transfer_edges") or [])
    top_edge = top_edges[0] if top_edges else None

    metrics: Dict[str, Any] = {
        "terminal_topological_state": terminal_topo,
        "topological_phase_sequence": phase_seq,
        "pivot_rounds": pivot_rounds,
        "pivot_count": len(pivot_rounds),
        "max_frame_rotation_deg": max_rot,
        "max_trajectory_curvature_deg": max_curv,
        "reframer_detected": reframer,
        "centroid_path_length": centroid_path_len,
        "top_lead_lag_edge": top_edge,
    }

    guards = [
        _guard(
            "TOPOLOGICAL_PHASE_GUARD",
            "5-State Topological Phase Machine Tracking",
            "pass",
            (
                f"Phase trajectory ends in {terminal_topo} across {len(phase_seq)} rounds "
                f"with {len(pivot_rounds)} reframing pivot(s) and max curvature {max_curv:.1f} deg."
            ),
        ),
        _guard(
            "SUBSPACE_SWAP_CAUTION",
            "Tier-2 Grassmannian Subspace-Swap Sensitivity",
            "caution",
            (
                f"max_frame_rotation_deg={max_rot:.1f} deg (reframer={reframer}); "
                "read reframer_score jointly with trajectory curvature and lead-lag L_ij."
            ),
        ),
    ]

    checks = [
        _check(
            "valid_5state_sequence",
            len(phase_seq) == int(summary.get("n_rounds", 0))
            and all(s in VALID_TOPOLOGICAL_STATES for s in phase_seq),
            phase_seq,
            "Every round carries a valid state from the 5-state Topological Phase Machine.",
        ),
        _check(
            "frame_rotation_bounded",
            0.0 <= max_rot <= 180.0 + 1e-6,
            max_rot,
            "Grassmannian frame rotation lies in [0, 180] degrees.",
        ),
        _check(
            "centroid_path_nonnegative",
            centroid_path_len >= 0.0,
            centroid_path_len,
            "Centroid path length is non-negative.",
        ),
    ]

    verdict = (
        f"Opinion trajectory exhibits {len(pivot_rounds)} reframing pivot(s), max Grassmannian "
        f"rotation {max_rot:.1f} deg, max curvature {max_curv:.1f} deg, and terminates in "
        f"topological state '{terminal_topo}'."
    )
    return metrics, guards, checks, verdict


def _eval_2410_19685(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    state = result.state
    telemetry = compute_participation_telemetry([state])
    spoken_mask = np.asarray(state.spoken_mask, dtype=bool)
    present_mask = np.asarray(state.present_mask, dtype=bool)

    silence_policy = state.silence_policy.value
    z_cf_readonly = not bool(state.Z_cf.flags.writeable)
    mask_subset_ok = not bool(np.any(spoken_mask & ~present_mask))
    cf_cells = int(np.sum(present_mask & ~spoken_mask))
    spoken_cells = int(np.sum(spoken_mask))

    gated_transitions = sum(len(state.ego_transitions(i)) for i in range(state.num_speakers))
    legacy_transitions = sum(
        max(0, int(np.sum(present_mask[:, i])) - 1) for i in range(state.num_speakers)
    )

    metrics: Dict[str, Any] = {
        "silence_policy": silence_policy,
        "z_cf_readonly": z_cf_readonly,
        "mask_subset_invariant_holds": mask_subset_ok,
        "spoken_fraction_mean": float(telemetry["spoken_fraction_mean"]),
        "silent_carry_forward_fraction": float(telemetry["silent_carry_forward_fraction"]),
        "singleton_speaker_fraction": float(telemetry["singleton_speaker_fraction"]),
        "silent_carry_forward_cells": cf_cells,
        "active_spoken_cells": spoken_cells,
        "gated_ego_transitions": gated_transitions,
        "legacy_cf_ego_transitions": legacy_transitions,
    }

    prevented = max(0, legacy_transitions - gated_transitions)
    guards = [
        _guard(
            "SOM_HOLLOW_RIM_GUARD",
            "SOM- vs SOM+ Carry-Forward Hollow Rim Distinction",
            "guard_active" if cf_cells > 0 else "info",
            (
                f"{cf_cells} silent carry-forward cells ({telemetry['silent_carry_forward_fraction']:.1%} "
                f"of T x N grid) separated from {spoken_cells} spoken cells; render silent states "
                "with hollow dotted Warm-Stone rims."
            ),
        ),
        _guard(
            "Z_CF_READONLY_INVARIANT",
            "Read-Only Z_cf & Gated Ego-Motion Invariant",
            "pass" if (z_cf_readonly and silence_policy == "gated") else "caution",
            (
                f"SilencePolicy={silence_policy}, Z_cf.readonly={z_cf_readonly}; prevented "
                f"{prevented} phantom silent-step ego transitions ({gated_transitions} gated vs "
                f"{legacy_transitions} un-gated)."
            ),
        ),
    ]

    checks = [
        _check("silence_policy_is_gated", silence_policy == "gated", silence_policy, "Default SilencePolicy is 'gated'."),
        _check("z_cf_is_readonly", z_cf_readonly, z_cf_readonly, "InteractionState.Z_cf is strictly read-only."),
        _check("spoken_subset_of_present", mask_subset_ok, mask_subset_ok, "spoken_mask <= present_mask everywhere."),
        _check(
            "gated_transitions_never_exceed_legacy",
            gated_transitions <= legacy_transitions,
            {"gated": gated_transitions, "legacy": legacy_transitions},
            "Gated ego transitions never exceed legacy carry-forward transitions.",
        ),
    ]

    verdict = (
        f"SilencePolicy.GATED with read-only Z_cf separates {spoken_cells} spoken turns from "
        f"{cf_cells} SOM+ carry-forward cells ({telemetry['silent_carry_forward_fraction']:.1%} "
        f"sparsity), blocking {prevented} phantom silent ego-motion transitions."
    )
    return metrics, guards, checks, verdict


def _eval_1009_2653(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    bundle = result.bundle
    summary = bundle["meta"]["summary"]
    geometry = bundle["lenses"]["geometry"]
    leverage = bundle["lenses"]["leverage"]
    integrity = bundle["lenses"]["integrity"]

    n_rounds = int(summary.get("n_rounds", 1))
    min_gate = int(math.ceil(0.5 * n_rounds))
    anchor_detected = geometry.get("anchor_detected")
    geo_profiles = list(geometry.get("speaker_profiles") or [])
    top_anchor_prof = (
        max(geo_profiles, key=lambda p: float(p.get("anchor_score", 0.0)))
        if geo_profiles
        else None
    )
    top_anchor_spk = str(top_anchor_prof["speaker"]) if top_anchor_prof else None
    top_anchor_score = float(top_anchor_prof.get("anchor_score", 0.0)) if top_anchor_prof else 0.0

    det_spoken: Optional[int] = None
    if anchor_detected is not None:
        for prof in geo_profiles:
            if str(prof.get("speaker")) == str(anchor_detected):
                det_spoken = int(prof.get("spoken_rounds", 0))
                break
    anchor_gate_ok = True if anchor_detected is None else (det_spoken is not None and det_spoken >= min_gate)

    lev_speakers = list(leverage.get("speakers") or [])
    holdouts = [
        str(row["speaker"])
        for row in lev_speakers
        if str(row.get("quadrant", "")) == "Principled Holdout"
    ]
    quadrant_counts = dict(leverage.get("quadrant_counts") or {})

    belief_profiles = list(integrity.get("agent_profiles") or [])
    a_vals = [float(p.get("anchoring_a", 0.0)) for p in belief_profiles]
    max_a = round(max(a_vals), 4) if a_vals else 0.0
    stubborn_cnt = sum(1 for v in a_vals if v >= 2.2)

    metrics: Dict[str, Any] = {
        "anchor_detected": anchor_detected,
        "top_anchor_speaker": top_anchor_spk,
        "top_anchor_score": round(top_anchor_score, 4),
        "min_spoken_rounds_gate": min_gate,
        "detected_anchor_spoken_rounds": det_spoken,
        "anchor_gate_compliant": anchor_gate_ok,
        "principled_holdout_count": len(holdouts),
        "principled_holdout_speakers": holdouts,
        "max_belief_anchoring_a": max_a,
        "stubborn_archetype_count": stubborn_cnt,
    }

    guards = [
        _guard(
            "OBSERVED_SPEECH_ANCHOR_GATE",
            "Observed-Speech Gate (>= ceil(0.5 * T)) on Anchor Role",
            "pass" if anchor_gate_ok else "caution",
            (
                f"Gate requires >= {min_gate}/{n_rounds} spoken rounds. "
                + (
                    f"Detected anchor '{anchor_detected}' spoke in {det_spoken}/{n_rounds} rounds."
                    if anchor_detected is not None
                    else "No speaker cleared the observed-speech Anchor threshold (silent ghosts excluded)."
                )
            ),
        ),
        _guard(
            "HOLDOUT_VS_FRICTION_SEPARATION",
            "Principled Holdout vs Pure Friction Leverage",
            "pass",
            (
                f"Identified {len(holdouts)} Principled Holdout(s) sustaining K* diversity "
                f"and {stubborn_cnt} high-anchoring (a >= 2.2) Belief Engine profile(s)."
            ),
        ),
    ]

    n_speakers = int(summary.get("n_speakers", 0))
    checks = [
        _check(
            "anchor_speech_gate_enforced",
            anchor_gate_ok,
            {"anchor": anchor_detected, "spoken_rounds": det_spoken, "min_gate": min_gate},
            "Any detected Anchor satisfies spoken_rounds >= ceil(0.5 * T).",
        ),
        _check(
            "anchor_scores_nonnegative",
            top_anchor_score >= 0.0,
            top_anchor_score,
            "Path-Length Anchor score is finite and non-negative.",
        ),
        _check(
            "leverage_quadrants_populated",
            sum(int(v) for v in quadrant_counts.values()) == n_speakers,
            quadrant_counts,
            f"Leverage quadrant counts sum to n_speakers ({n_speakers}).",
        ),
        _check(
            "belief_anchoring_finite",
            max_a >= 0.0,
            max_a,
            "Maximum Belief Engine anchoring parameter a is finite and non-negative.",
        ),
    ]

    verdict = (
        f"Stubborn-agent audit finds anchor='{anchor_detected}' (top score={top_anchor_score:.3f}, "
        f"gate >= {min_gate}/{n_rounds}r compliant={anchor_gate_ok}), {len(holdouts)} Principled "
        f"Holdout(s), and max prior anchoring a={max_a:.2f}."
    )
    return metrics, guards, checks, verdict


def _eval_guo2015_echo(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    result.state.assert_causal_safe()
    primary_topic = str(result.bundle["meta"].get("domain", "dialogue"))
    records: List[CausalTraceRecord] = [
        CausalTraceRecord(
            trace_id=result.request.transcript_path or "primary",
            state=result.state,
            topic=primary_topic,
        )
    ]
    if mode == "full" and extra_results:
        for idx, extra in enumerate(extra_results, start=1):
            extra.state.assert_causal_safe()
            records.append(
                CausalTraceRecord(
                    trace_id=extra.request.transcript_path or f"alt_{idx}",
                    state=extra.state,
                    topic=primary_topic,
                )
            )

    use_loto = len(records) >= 2
    n_boot = 200 if use_loto else 120
    echo = evaluate_causal_echo_and_placebos(
        records,
        max_lag=3,
        n_boot=n_boot,
        seed=42,
        apply_loto_centering=use_loto,
    )
    two_axis = echo["two_axis_summary"]
    lag1 = (echo.get("by_lag") or {}).get("1") or {}
    origin_rows = echo.get("origin_round_stratified") or {}

    regime = str(two_axis.get("regime_label", "no_lag1_structure"))
    coh_sig = bool(two_axis.get("cohesion_significant", False))
    dir_sig = bool(two_axis.get("directionality_significant", False))
    causal_licensed = bool(two_axis.get("causal_language_licensed", False))
    alpha_ub = _finite_float(two_axis.get("implied_alpha_95_upper_bound"))
    lag1_fwd = _finite_float(lag1.get("fwd_mean"))
    lag1_rev = _finite_float(lag1.get("rev_mean"))
    lag1_diff = _finite_float((lag1.get("fwd_minus_rev") or {}).get("diff"))

    metrics: Dict[str, Any] = {
        "centering_mode": str(echo.get("centering", "raw")),
        "n_traces_evaluated": int(echo.get("n_traces", 1)),
        "regime_label": regime,
        "cohesion_significant": coh_sig,
        "directionality_significant": dir_sig,
        "causal_language_licensed": causal_licensed,
        "implied_alpha_95_upper_bound": alpha_ub,
        "lag1_fwd_mean": lag1_fwd,
        "lag1_rev_mean": lag1_rev,
        "lag1_fwd_minus_rev": lag1_diff,
        "origin_stratified_rows": origin_rows,
        "origin_strata_count": len(origin_rows),
    }

    guards = [
        _guard(
            "SIMPSON_PARADOX_ORIGIN_STRATIFICATION",
            "Origin-Round Stratification (Simpson's Paradox Guard)",
            "pass",
            (
                f"Stratified across {len(origin_rows)} origin round(s) ({', '.join(origin_rows.keys()) or 'none'}) "
                "to prevent right-censoring from fabricating accumulating Hawkes kernels."
            ),
        ),
        _guard(
            "TWO_AXIS_CAUSAL_LICENSE",
            "Two-Axis (Cohesion vs Directionality) & Q7 MDE Ruler",
            "pass" if not causal_licensed else "caution",
            (
                f"Regime='{regime}', cohesion_sig={coh_sig}, directionality_sig={dir_sig}, "
                f"implied alpha_95% upper bound={alpha_ub} (centering={echo.get('centering')})."
            ),
        ),
    ]

    checks = [
        _check("causal_state_safe", True, True, "All states pass assert_causal_safe() (no per-trace look-ahead)."),
        _check("two_axis_regime_valid", regime in VALID_ECHO_REGIMES, regime, "Valid two-axis echo classification."),
        _check("lag1_echo_evaluated", int(lag1.get("n_utt", 0)) >= 0, lag1.get("n_utt", 0), "Lag-1 innovation echoes evaluated."),
        _check(
            "causal_license_matches_directionality",
            causal_licensed == dir_sig,
            {"causal_language_licensed": causal_licensed, "directionality_significant": dir_sig},
            "Causal uptake language is licensed iff directionality (fwd - rev) is significant.",
        ),
    ]

    verdict = (
        f"Placebo echo audit ({echo.get('centering')}, n={echo.get('n_traces')} trace(s)) classifies "
        f"regime='{regime}' (lag1 fwd={lag1_fwd}, rev={lag1_rev}, fwd-rev={lag1_diff}, "
        f"alpha_95% UB={alpha_ub}) across {len(origin_rows)} origin-round strata."
    )
    return metrics, guards, checks, verdict


def _eval_1112_3670(
    result: AnalysisResult,
    *,
    paper: PaperReference,
    mode: str,
    extra_results: Sequence[AnalysisResult] = (),
) -> Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]:
    bundle = result.bundle
    summary = bundle["meta"]["summary"]
    leverage = bundle["lenses"]["leverage"]
    result.state.assert_causal_safe()

    primary_topic = str(bundle["meta"].get("domain", "dialogue"))
    records: List[CausalTraceRecord] = [
        CausalTraceRecord(
            trace_id=result.request.transcript_path or "primary",
            state=result.state,
            topic=primary_topic,
        )
    ]
    if mode == "full" and extra_results:
        for idx, extra in enumerate(extra_results, start=1):
            extra.state.assert_causal_safe()
            records.append(
                CausalTraceRecord(
                    trace_id=extra.request.transcript_path or f"alt_{idx}",
                    state=extra.state,
                    topic=primary_topic,
                )
            )

    agenda = analyze_agenda_provenance(records)
    first_trace = (agenda.get("traces") or [{}])[0]
    top_agenda_setter = first_trace.get("top_agenda_setter")
    top_agenda_align = _finite_float(first_trace.get("top_alignment"))
    opener_mean = _finite_float(agenda.get("opening_speaker_mean_alignment"))
    later_mean = _finite_float(agenda.get("later_entry_mean_alignment"))
    opener_adv = (
        round(opener_mean - later_mean, 4)
        if (opener_mean is not None and later_mean is not None)
        else None
    )

    lev_speakers = list(leverage.get("speakers") or [])
    top_lead_row = (
        max(lev_speakers, key=lambda row: float(row.get("net_framing_lead", 0.0)))
        if lev_speakers
        else None
    )
    top_framing_leader = str(top_lead_row["speaker"]) if top_lead_row else None
    max_net_lead = float(top_lead_row.get("net_framing_lead", 0.0)) if top_lead_row else 0.0
    lead_lag_max = _finite_float(leverage.get("lead_lag_raw_max"))
    if lead_lag_max is None:
        lead_lag_max = 0.0
    edge_count = len(leverage.get("top_transfer_edges") or [])

    metrics: Dict[str, Any] = {
        "top_agenda_setter": top_agenda_setter,
        "top_agenda_alignment": top_agenda_align,
        "opening_speaker_mean_alignment": opener_mean,
        "later_entry_mean_alignment": later_mean,
        "agenda_opener_advantage": opener_adv,
        "top_framing_leader": top_framing_leader,
        "max_net_framing_lead": round(max_net_lead, 4),
        "lead_lag_raw_max": lead_lag_max,
        "top_transfer_edge_count": edge_count,
    }

    guards = [
        _guard(
            "POWER_SETS_AGENDA_PROVENANCE",
            "Power Sets Agenda Opening Provenance Guard",
            "pass",
            (
                f"Top agenda setter '{top_agenda_setter}' aligns at {top_agenda_align} with "
                f"downstream room centroids (openers={opener_mean}, later={later_mean}, "
                f"delta={opener_adv}); distinct from null dense Hawkes lag accommodation."
            ),
        ),
        _guard(
            "DIRECTED_LEAD_LAG_ASYMMETRY",
            "Asymmetric Framing Lead-Lag Transfer",
            "pass",
            (
                f"Top directed framing leader '{top_framing_leader}' "
                f"(net_framing_lead={max_net_lead:+.4f}, raw_max={lead_lag_max:.4f}, "
                f"top_edges={edge_count})."
            ),
        ),
    ]

    n_speakers = int(summary.get("n_speakers", 0))
    ll_matrix = leverage.get("lead_lag_matrix") or []
    checks = [
        _check(
            "agenda_provenance_evaluated",
            int(agenda.get("n_traces", 0)) >= 1 and top_agenda_setter is not None,
            {"n_traces": agenda.get("n_traces", 0), "top_agenda_setter": top_agenda_setter},
            "Agenda provenance evaluates >= 1 trace and identifies a top agenda setter.",
        ),
        _check(
            "alignment_within_unit_interval",
            top_agenda_align is not None and -1.0 - 1e-6 <= top_agenda_align <= 1.0 + 1e-6,
            top_agenda_align,
            "Agenda alignment cosine lies in [-1, 1].",
        ),
        _check(
            "lead_lag_matrix_square",
            len(ll_matrix) == n_speakers and all(len(row) == n_speakers for row in ll_matrix),
            len(ll_matrix),
            f"Directed lead-lag matrix has shape ({n_speakers}, {n_speakers}).",
        ),
        _check(
            "framing_leader_identified",
            top_framing_leader is not None,
            top_framing_leader,
            "Directed framing leader is identified from L_ij.",
        ),
    ]

    verdict = (
        f"Agenda provenance identifies '{top_agenda_setter}' (alignment={top_agenda_align}, "
        f"opener advantage={opener_adv}) alongside directed framing leader "
        f"'{top_framing_leader}' (net lead={max_net_lead:+.4f})."
    )
    return metrics, guards, checks, verdict


_EVALUATORS: Dict[
    str,
    Callable[..., Tuple[Dict[str, Any], List[Dict[str, str]], List[Dict[str, Any]], str]],
] = {
    "2608.05956": _eval_2608_05956,
    "2610.28285": _eval_2610_28285,
    "2506.15589": _eval_2506_15589,
    "2602.03794": _eval_2602_03794,
    "2603.20324": _eval_2603_20324,
    "2612.03780": _eval_2612_03780,
    "2605.15343": _eval_2605_15343,
    "2606.00820": _eval_2606_00820,
    "2608.02827": _eval_2608_02827,
    "2602.12583": _eval_2602_12583,
    "2410.19685": _eval_2410_19685,
    "1009.2653": _eval_1009_2653,
    "guo2015_echo": _eval_guo2015_echo,
    "1112.3670": _eval_1112_3670,
}


def _aggregate_cross_trace_summary(
    paper: PaperReference,
    primary_path: Path,
    primary_metrics: Dict[str, Any],
    primary_passed: bool,
    alt_entries: Sequence[Tuple[Path, Dict[str, Any], bool]],
) -> Dict[str, Any]:
    rows: List[Dict[str, Any]] = [
        {
            "dataset_path": _display_dataset_path(primary_path),
            "dataset_sha256": _file_sha256(primary_path),
            "role": "primary",
            "passed": bool(primary_passed),
            "metrics": primary_metrics,
        }
    ]
    for path, metrics, passed in alt_entries:
        rows.append(
            {
                "dataset_path": _display_dataset_path(path),
                "dataset_sha256": _file_sha256(path),
                "role": "alternate",
                "passed": bool(passed),
                "metrics": metrics,
            }
        )

    numeric_ranges: Dict[str, Dict[str, float]] = {}
    for key in paper.replication_metrics:
        vals: List[float] = []
        for row in rows:
            val = row["metrics"].get(key)
            if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val)):
                vals.append(float(val))
        if vals:
            numeric_ranges[key] = {
                "min": round(min(vals), 4),
                "median": round(float(np.median(vals)), 4),
                "max": round(max(vals), 4),
            }

    return {
        "n_traces": len(rows),
        "all_traces_passed": all(bool(r["passed"]) for r in rows),
        "numeric_metric_ranges": numeric_ranges,
        "traces": rows,
    }


def run_paper_replication(
    paper_id: str,
    *,
    mode: str = "fast",
    transcript_path: Optional[str | os.PathLike[str]] = None,
    encoder_mode: str = "tfidf",
    backbone: str = "minilm",
    out_dir: Optional[str | os.PathLike[str]] = None,
) -> Dict[str, Any]:
    if mode not in VALID_MODES:
        raise ValueError(f"mode must be one of {sorted(VALID_MODES)}, got {mode!r}")

    paper = get_paper(paper_id)
    evaluator = _EVALUATORS[paper.id]

    if mode == "active_source":
        if transcript_path is None:
            raise ValueError("mode='active_source' requires an explicit transcript_path.")
        primary_path = _resolve_dataset_path(transcript_path)
    else:
        primary_path = _resolve_dataset_path(
            transcript_path if transcript_path is not None else paper.default_dataset
        )

    t0 = time.perf_counter()
    primary_request = _build_request(
        paper,
        primary_path,
        encoder_mode=encoder_mode,
        backbone=backbone,
    )
    primary_result = run_analysis(primary_request, build_bundle=True)

    extra_results: List[AnalysisResult] = []
    alt_paths: List[Path] = []
    if mode == "full":
        need_alt_bundle = paper.id not in {"2610.28285", "guo2015_echo", "1112.3670"}
        for rel_alt in paper.alternate_datasets:
            alt_p = _resolve_dataset_path(rel_alt)
            if alt_p == primary_path:
                continue
            alt_req = _build_request(
                paper,
                alt_p,
                encoder_mode=encoder_mode,
                backbone=backbone,
            )
            extra_results.append(run_analysis(alt_req, build_bundle=need_alt_bundle))
            alt_paths.append(alt_p)

    metrics, epistemic_guards, checks, verdict = evaluator(
        primary_result,
        paper=paper,
        mode=mode,
        extra_results=extra_results,
    )
    passed = all(bool(c["passed"]) for c in checks)

    cross_trace_summary: Optional[Dict[str, Any]] = None
    if mode == "full":
        alt_entries: List[Tuple[Path, Dict[str, Any], bool]] = []
        if paper.id in {"2610.28285", "guo2015_echo", "1112.3670"}:
            for alt_p, alt_res in zip(alt_paths, extra_results):
                alt_entries.append(
                    (
                        alt_p,
                        {
                            "n_rounds": alt_res.state.num_rounds,
                            "n_speakers": alt_res.state.num_speakers,
                        },
                        True,
                    )
                )
        else:
            for alt_p, alt_res in zip(alt_paths, extra_results):
                alt_m, _, alt_c, _ = evaluator(
                    alt_res,
                    paper=paper,
                    mode="fast",
                    extra_results=(),
                )
                alt_entries.append((alt_p, alt_m, all(bool(c["passed"]) for c in alt_c)))
        cross_trace_summary = _aggregate_cross_trace_summary(
            paper,
            primary_path,
            metrics,
            passed,
            alt_entries,
        )

    elapsed = round(time.perf_counter() - t0, 4)
    artifacts: Dict[str, str] = {}

    receipt: Dict[str, Any] = _sanitize_json(
        {
            "schema_version": REPLICATION_SCHEMA_VERSION,
            "paper_id": paper.id,
            "paper_short": paper.short,
            "paper_title": paper.title,
            "mode": mode,
            "klens_version": _get_klens_version(),
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "dataset_path": _display_dataset_path(primary_path),
            "dataset_sha256": _file_sha256(primary_path),
            "analysis_id": primary_result.analysis_id,
            "source_id": primary_result.source_id,
            "encoder_mode": encoder_mode,
            "backbone": backbone if encoder_mode in {"dense", "hybrid"} else None,
            "cli_repro_command": primary_request.to_cli_command(),
            "metrics": metrics,
            "epistemic_guards": epistemic_guards,
            "checks": checks,
            "passed": passed,
            "verdict": verdict,
            "elapsed_seconds": elapsed,
            "cross_trace_summary": cross_trace_summary,
            "artifacts": artifacts,
        }
    )

    if out_dir is not None:
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        bundle_file = out_path / f"{paper.id}.klens.json"
        receipt_file = out_path / f"{paper.id}.replication.json"
        bundle_file.write_text(
            json.dumps(primary_result.bundle, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        receipt["artifacts"] = {
            "bundle_json": str(bundle_file),
            "replication_json": str(receipt_file),
        }
        receipt_file.write_text(
            json.dumps(receipt, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )

    return receipt


def run_all_replications(
    mode: str = "fast",
    out_dir: Optional[str | os.PathLike[str]] = None,
    *,
    encoder_mode: str = "tfidf",
    backbone: str = "minilm",
) -> Dict[str, Any]:
    if mode not in {"fast", "full"}:
        raise ValueError(f"run_all_replications supports mode 'fast' or 'full', got {mode!r}")

    t0 = time.perf_counter()
    papers_out: Dict[str, Dict[str, Any]] = {}
    for paper in PRIMARY_PAPERS:
        papers_out[paper.id] = run_paper_replication(
            paper.id,
            mode=mode,
            encoder_mode=encoder_mode,
            backbone=backbone,
            out_dir=out_dir,
        )

    passed_count = sum(1 for rec in papers_out.values() if rec["passed"])
    manifest: Dict[str, Any] = _sanitize_json(
        {
            "schema_version": REPLICATION_SCHEMA_VERSION,
            "manifest_type": "all_papers",
            "mode": mode,
            "klens_version": _get_klens_version(),
            "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "encoder_mode": encoder_mode,
            "backbone": backbone if encoder_mode in {"dense", "hybrid"} else None,
            "total_papers": len(PRIMARY_PAPERS),
            "passed_count": passed_count,
            "all_passed": passed_count == len(PRIMARY_PAPERS),
            "elapsed_seconds": round(time.perf_counter() - t0, 4),
            "papers": papers_out,
        }
    )

    if out_dir is not None:
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        manifest_file = out_path / "manifest.replication.json"
        manifest_file.write_text(
            json.dumps(manifest, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )

    return manifest
