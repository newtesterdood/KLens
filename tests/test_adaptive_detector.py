from __future__ import annotations

import json
import urllib.request

import numpy as np

from klens.adaptive_detector import (
    AdaptiveDetectorConfig,
    AdaptiveRegimeDetector,
    CausalRoundSnapshot,
    compute_perimeter_watchlist,
    derive_subset_physics,
    resolve_domain_hint,
    score_bundle_adaptive,
)
from klens.alerts import AlertMonitor
from klens.api import start_server
from klens.api.stream_service import StreamSessionManager
from klens.engine import AnalysisRequest, run_analysis
from klens.helmholtz import compute_2d_edmd_helmholtz
from klens.models import AlertConfig, AlertLevel, SpectralMetrics
from klens.stream import LiveTranscriptStreamProcessor

_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _post_json(url: str, payload: dict) -> tuple[int, dict]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with _NO_PROXY_OPENER.open(req, timeout=30) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def _make_snap(round_id: int, **kwargs) -> CausalRoundSnapshot:
    defaults = dict(
        round_id=round_id,
        lambda_2=0.92,
        k_star=2.1,
        k_star_norm=0.42,
        fcr_causal=0.04,
        novelty_rate=0.65,
        spread_d=0.45,
        rot_frac=0.05,
        curl_div=0.22,
        rho_occ_phi=0.68,
        well_shift=0.18,
        contractive_frac=0.80,
        mean_inward_vel=0.02,
        rim_asymmetry=0.4,
        min_pair_phase=0.1,
    )
    defaults.update(kwargs)
    return CausalRoundSnapshot(**defaults)


def test_smooth_affine_rbf_helmholtz_avoids_low_sample_curl_hallucination():
    angles = np.linspace(0.0, 2.0 * np.pi, 5, endpoint=False)
    traj = np.zeros((5, 5, 2), dtype=float)
    for t in range(5):
        r = 1.6 * (0.72 ** t)
        traj[t, :, 0] = r * np.cos(angles)
        traj[t, :, 1] = r * np.sin(angles)

    h = compute_2d_edmd_helmholtz(traj, grid_res=14, kernel="affine_rbf", extract_streamlines=False)
    assert h is not None
    assert h.rotational_energy_fraction < 0.02
    assert h.rho_occ_phi > 0.70


def test_adaptive_detector_step_matches_score_timeline_and_presets():
    strict = AdaptiveDetectorConfig.from_preset("strict")
    balanced = AdaptiveDetectorConfig.from_preset("balanced")
    sensitive = AdaptiveDetectorConfig.from_preset("sensitive")
    assert strict.alpha < balanced.alpha < sensitive.alpha
    assert resolve_domain_hint("FOMC policy deliberation") == "human_deliberation"
    assert resolve_domain_hint("diplomacy_game") == "adversarial_game"
    assert resolve_domain_hint("llm_debate") == "open_llm_debate"

    timeline = [
        _make_snap(2, rot_frac=0.07, rho_occ_phi=0.62),
        _make_snap(3, rot_frac=0.08, rho_occ_phi=0.58),
        _make_snap(4, rot_frac=0.08, rho_occ_phi=0.60),
        _make_snap(5, rot_frac=0.07, rho_occ_phi=0.61),
    ]
    det_batch = AdaptiveRegimeDetector(config=balanced, domain_hint="human_deliberation")
    v_batch = det_batch.score_timeline(timeline, domain_hint="human_deliberation")

    det_step = AdaptiveRegimeDetector(config=balanced, domain_hint="human_deliberation")
    v_step = [det_step.step(s, domain_hint="human_deliberation") for s in timeline]

    assert [v.to_dict() for v in v_batch] == [v.to_dict() for v in v_step]
    assert all(v.severity == "none" for v in v_step)


def test_adaptive_detector_distinguishes_hijack_fragmentation_and_echo():
    cfg = AdaptiveDetectorConfig.from_preset("balanced")

    # Mode 1: Hijack / premature contraction with high FCR and sink shift
    tl_m1 = [
        _make_snap(2, lambda_2=0.92, fcr_causal=0.04, well_shift=0.18, rot_frac=0.03),
        _make_snap(3, lambda_2=0.88, fcr_causal=0.10, well_shift=0.25, rot_frac=0.02),
        _make_snap(4, lambda_2=0.72, fcr_causal=0.38, well_shift=0.48, rot_frac=0.015),
        _make_snap(5, lambda_2=0.68, fcr_causal=0.42, well_shift=0.52, rot_frac=0.012),
    ]
    vs_m1 = AdaptiveRegimeDetector(config=cfg).score_timeline(tl_m1, domain_hint="adversarial_game")
    assert vs_m1[-1].regime == "MODE1_HIJACK_RISK"
    assert vs_m1[-1].severity in ("advisory", "critical")
    assert vs_m1[-1].conformal_p <= cfg.alpha

    # Mode 2: Sustained rotational surge & occupation-pull decoupling under stagnation
    tl_m2 = [
        _make_snap(2, lambda_2=0.94, rot_frac=0.02, rho_occ_phi=0.70, curl_div=0.15),
        _make_snap(3, lambda_2=0.95, rot_frac=0.03, rho_occ_phi=0.65, curl_div=0.20),
        _make_snap(4, lambda_2=0.96, rot_frac=0.20, rho_occ_phi=0.05, curl_div=0.85),
        _make_snap(5, lambda_2=0.97, rot_frac=0.22, rho_occ_phi=0.02, curl_div=0.92),
    ]
    vs_m2 = AdaptiveRegimeDetector(config=cfg).score_timeline(tl_m2, domain_hint="adversarial_game")
    assert vs_m2[-1].regime == "MODE2_FRAGMENTATION_RISK"
    assert vs_m2[-1].severity in ("advisory", "critical")

    # Echo Collapse: born-flat monoculture LLM debate bowl (high FCR, flat curl, collapsed K*)
    tl_ec = [
        _make_snap(2, lambda_2=0.86, k_star=1.15, fcr_causal=0.38, rot_frac=0.004, rho_occ_phi=0.85, well_shift=0.10),
        _make_snap(3, lambda_2=0.84, k_star=1.10, fcr_causal=0.41, rot_frac=0.003, rho_occ_phi=0.88, well_shift=0.10),
        _make_snap(4, lambda_2=0.82, k_star=1.08, fcr_causal=0.43, rot_frac=0.003, rho_occ_phi=0.90, well_shift=0.10),
    ]
    vs_ec = AdaptiveRegimeDetector(config=cfg).score_timeline(tl_ec, domain_hint="open_llm_debate")
    assert vs_ec[-1].regime == "ECHO_COLLAPSE_RISK"
    assert vs_ec[-1].severity in ("advisory", "critical")


def test_alert_monitor_emits_adaptive_regime_alert():
    monitor = AlertMonitor(AlertConfig(alert_on_adaptive_regime=True))
    m = SpectralMetrics(
        round_id=5,
        active_agents_count=5,
        lambda_2_magnitude=0.70,
        certified_deadline_rounds=9,
        adaptive_regime="MODE1_HIJACK_RISK",
        adaptive_severity="critical",
        adaptive_conformal_p=0.0588,
        adaptive_mode1_score=2.14,
        adaptive_reason="Premature contraction/hijack signature.",
        adaptive_action="Pause premature lock-in.",
    )
    alerts = monitor.evaluate(m)
    hit = [a for a in alerts if a.code == "MODE1_HIJACK_RISK"]
    assert len(hit) == 1
    assert hit[0].level == AlertLevel.CRITICAL
    assert "0.059" in hit[0].message


def test_gated_perimeter_watchlist_and_subset_physics_on_bundle():
    turns = [
        {"round": 1, "speaker": "Alice", "text": "Safety audits must precede frontier releases."},
        {"round": 1, "speaker": "Bob", "text": "Open weights accelerate defensive security."},
        {"round": 1, "speaker": "Carol", "text": "Focus on verifiable evals and compute caps."},
        {"round": 1, "speaker": "Dave", "text": "Independent licensing boards should govern deployment."},
        {"round": 2, "speaker": "Alice", "text": "Compute caps help enforce third-party red-teaming."},
        {"round": 2, "speaker": "Bob", "text": "Red-teaming works if benchmarks stay public."},
        {"round": 2, "speaker": "Carol", "text": "Public benchmarks plus threshold audits bridge both views."},
        {"round": 2, "speaker": "Dave", "text": "Licensing authorities still need mandatory pre-release signoff."},
        {"round": 3, "speaker": "Alice", "text": "Public red-team benchmarks with threshold triggers look viable."},
        {"round": 3, "speaker": "Bob", "text": "Agreed, threshold triggers preserve open research below the frontier."},
        {"round": 3, "speaker": "Carol", "text": "We have converged on tiered public red-team thresholds."},
        {"round": 3, "speaker": "Dave", "text": "Even with thresholds I want statutory licensing oversight."},
        {"round": 4, "speaker": "Alice", "text": "Tiered compute thresholds with external audits satisfy safety goals."},
        {"round": 4, "speaker": "Bob", "text": "External audits paired with open benchmarks are workable."},
        {"round": 4, "speaker": "Carol", "text": "Consensus holds around tiered thresholds and public red-teaming."},
        {"round": 4, "speaker": "Dave", "text": "Statutory licensing remains completely separate from market evals."},
    ]
    res = run_analysis(
        AnalysisRequest(
            turns=turns,
            encoder_mode="tfidf",
            title="Adaptive Integration Test",
            domain="human_deliberation",
        )
    )
    bundle = res.bundle
    assert "adaptive_timeline" in bundle and len(bundle["adaptive_timeline"]) == 3
    assert "adaptive_summary" in bundle
    assert bundle["rounds"][-1]["adaptive_verdict"] is not None
    assert bundle["meta"]["summary"]["adaptive_regime"] != ""

    rescored = score_bundle_adaptive(bundle, config=AdaptiveDetectorConfig.from_preset("strict"))
    assert rescored["summary"]["config"]["alpha"] == 0.08
    assert len(rescored["timeline"]) == 3

    phys = derive_subset_physics(bundle, ["Alice", "Bob"])
    assert phys["subset_size"] == 2
    assert phys["room_size"] == 4
    assert phys["room_level_impact_lso"]["computed"] is True
    assert phys["physics_archetype"] != ""

    # Gated watchlist requires >= min_speakers
    small_traj = np.zeros((3, 2, 2), dtype=float)
    assert compute_perimeter_watchlist(small_traj, None, ["A", "B"]) == []


def test_stream_processor_session_manager_and_api_adaptive_routes(tmp_path):
    turns = [
        ("Alice", 1, "Safety audits must precede frontier releases."),
        ("Bob", 1, "Open weights accelerate defensive security."),
        ("Carol", 1, "Focus on verifiable evals and compute caps."),
        ("Dave", 1, "Licensing boards should hold statutory veto power."),
        ("Alice", 2, "Compute caps enforce external red-teaming."),
        ("Bob", 2, "Red-teaming works when benchmarks stay public."),
        ("Carol", 2, "Public benchmarks plus threshold audits bridge both views."),
        ("Dave", 2, "Statutory licensing remains essential for frontier systems."),
        ("Alice", 3, "Threshold triggers with red-teams satisfy safety."),
        ("Bob", 3, "Threshold triggers keep open research unblocked."),
        ("Carol", 3, "We converge on tiered public red-team thresholds."),
        ("Dave", 3, "Licensing boards must still sign off independently."),
        ("Alice", 4, "Tiered red-team thresholds are our shared baseline."),
        ("Bob", 4, "Agreed on tiered red-team thresholds."),
        ("Carol", 4, "Consensus reached on tiered thresholds."),
        ("Dave", 4, "I maintain my dissent for statutory licensing."),
    ]
    proc = LiveTranscriptStreamProcessor(domain_hint="human_deliberation")
    for r_id in (1, 2, 3, 4):
        for spk, tr, txt in turns:
            if tr == r_id:
                proc.ingest_turn(round_id=tr, speaker=spk, text=txt)
        proc.process_round_event(r_id)
    assert proc.latest_metrics is not None
    assert proc.latest_adaptive_verdict is not None
    assert proc.latest_metrics.adaptive_regime == proc.latest_adaptive_verdict.regime

    mgr = StreamSessionManager()
    sess = mgr.create_session(
        title="Adaptive Live Stream",
        session_id="ad-stream-1",
        domain="adversarial_game",
        adaptive_config=AdaptiveDetectorConfig.from_preset("balanced"),
    )
    deltas = [mgr.push_turn(sess.session_id, speaker=spk, text=txt, round_id=r_id) for spk, r_id, txt in turns]
    ad_deltas = [d for d in deltas if d["telemetry"].get("adaptive") is not None]
    assert len(ad_deltas) >= 1
    assert "conformal_p" in ad_deltas[-1]["telemetry"]["adaptive"]

    upd = mgr.update_adaptive_config(sess.session_id, AdaptiveDetectorConfig.from_preset("strict"))
    assert upd["config"]["alpha"] == 0.08
    assert sess.snapshot()["adaptive"]["config"]["alpha"] == 0.08

    # End-to-end REST API checks
    server = start_server(
        host="127.0.0.1",
        port=0,
        corpus_dir="samples",
        background=True,
        cache_dir=tmp_path / "cache",
    )
    try:
        base = server.base_url
        st, created = _post_json(
            f"{base}/api/v1/analyses",
            {
                "turns": [{"round": r, "speaker": s, "text": t} for s, r, t in turns],
                "encoder_mode": "tfidf",
                "title": "API Adaptive Check",
                "domain": "human_deliberation",
            },
        )
        assert st in (200, 201)
        aid = created["analysis_id"]
        assert created["adaptive_url"].endswith("/adaptive")
        assert created["subset_physics_url"].endswith("/subset-physics")

        st_ad, res_ad = _post_json(f"{base}/api/v1/analyses/{aid}/adaptive", {"preset": "sensitive"})
        assert st_ad == 200
        assert res_ad["summary"]["config"]["alpha"] == 0.22
        assert len(res_ad["timeline"]) == 3

        st_sub, res_sub = _post_json(
            f"{base}/api/v1/analyses/{aid}/subset-physics",
            {"speakers": ["Alice", "Bob"]},
        )
        assert st_sub == 200
        assert res_sub["subset_size"] == 2
        assert res_sub["room_level_impact_lso"]["computed"] is True

        st_s, s_created = _post_json(
            f"{base}/api/v1/streams",
            {"title": "REST Adaptive Stream", "domain": "adversarial_game", "preset": "strict"},
        )
        assert st_s == 201
        sid = s_created["session_id"]
        st_u, s_upd = _post_json(f"{base}/api/v1/streams/{sid}/adaptive", {"preset": "sensitive"})
        assert st_u == 200
        assert s_upd["config"]["alpha"] == 0.22
    finally:
        server.close()
