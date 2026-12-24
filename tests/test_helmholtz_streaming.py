from __future__ import annotations

import numpy as np

from klens.alerts import AlertMonitor
from klens.api.stream_service import StreamSessionManager
from klens.engine import AnalysisRequest, run_analysis
from klens.helmholtz import (
    compute_2d_edmd_helmholtz,
    decompose_vector_field,
    solve_free_boundary_potential,
)
from klens.models import AlertConfig, SpectralMetrics, TranscriptTurn
from klens.stream import LiveTranscriptStreamProcessor
from klens.ui_bundle import export_furnas_html


def test_free_boundary_helmholtz_pure_sink_and_vortex():
    gx = np.linspace(-2.0, 2.0, 20)
    dx = float(gx[1] - gx[0])
    XX, YY = np.meshgrid(gx, gx)

    # Pure radial sink v = (-x, -y) -> Phi = +0.5*(x^2 + y^2), zero curl
    Phi_s, curl_s, div_s, rot_s, cd_s = solve_free_boundary_potential(-XX, -YY, dx, dx)
    exact = 0.5 * (XX * XX + YY * YY)
    corr = float(np.corrcoef(Phi_s.ravel(), exact.ravel())[0, 1])
    assert corr > 0.9999
    assert rot_s < 0.01
    assert cd_s < 0.01
    assert float(np.mean(div_s)) < -1.5

    # Pure vortex v = (-y, x) -> zero divergence, dominant rotational energy
    _, curl_v, div_v, rot_v, _ = solve_free_boundary_potential(-YY, XX, dx, dx)
    assert rot_v > 0.75
    assert float(np.sqrt(np.mean(curl_v * curl_v))) > 1.8
    assert float(np.sqrt(np.mean(div_v * div_v))) < 1e-6


def test_helmholtz_caution_flags_decoupling_and_hijack():
    gx = np.linspace(-3.0, 3.0, 18)
    XX, YY = np.meshgrid(gx, gx)

    # 1. Pure vortex around origin while speakers occupy left cluster -> decoupling + spin caution
    traj = np.zeros((6, 4, 2), dtype=float)
    for t in range(6):
        ang = t * 0.6 + np.linspace(0, 1.5, 4)
        traj[t, :, 0] = -1.2 + 0.5 * np.cos(ang)
        traj[t, :, 1] = 0.5 * np.sin(ang)
    h_spin = decompose_vector_field(-YY, XX, gx, gx, traj, n_rounds=6, round_id=6)
    codes_spin = {f["code"] for f in h_spin.caution_flags}
    assert h_spin.rotational_energy_fraction > 0.75
    assert "OCCUPATION_PULL_DECOUPLING" in codes_spin

    # 2. Sink violently shifted to (+2.4, +2.4) while speakers previously dwelled near (-2.0, -2.0)
    Vx_shift = -(XX - 2.4)
    Vy_shift = -(YY - 2.4)
    traj_left = np.full((6, 4, 2), -2.0, dtype=float) + np.random.default_rng(7).normal(0, 0.25, size=(6, 4, 2))
    h_hijack = decompose_vector_field(
        Vx_shift, Vy_shift, gx, gx, traj_left, lambda_2=0.55, n_rounds=6, round_id=6
    )
    codes_hijack = {f["code"] for f in h_hijack.caution_flags}
    assert h_hijack.well_shift > 0.55
    assert "SINK_HIJACK_SHIFT" in codes_hijack


def test_alert_monitor_emits_helmholtz_caution_alerts():
    monitor = AlertMonitor(AlertConfig(alert_on_helmholtz_caution=True))
    m = SpectralMetrics(
        round_id=4,
        active_agents_count=5,
        lambda_2_magnitude=0.62,
        certified_deadline_rounds=8,
        occupation_koopman_corr=0.05,
        helmholtz_well_shift=0.62,
        helmholtz_rotational_fraction=0.24,
        helmholtz_regime="Decoupled Spin",
        helmholtz_caution_flags=[
            {
                "code": "OCCUPATION_PULL_DECOUPLING",
                "severity": "critical",
                "title": "Occupation-Attraction Decoupling",
                "message": "Decoupled non-gradient spin detected.",
                "metric_value": 0.24,
            }
        ],
    )
    alerts = monitor.evaluate(m)
    assert any(a.code == "OCCUPATION_PULL_DECOUPLING" for a in alerts)


def test_live_stream_processor_and_session_manager_emit_helmholtz():
    turns = [
        ("Alice", 1, "We need strict safety oversight and independent audits before deployment."),
        ("Bob", 1, "Rapid deployment creates productivity gains; slow regulation stifles innovation."),
        ("Carol", 1, "Focus on compute monitoring and incident liability rather than bans."),
        ("Alice", 2, "Independent audits must verify alignment and prevent runaway risk."),
        ("Bob", 2, "Open competition accelerates defensive tools faster than bureaucracy."),
        ("Carol", 2, "Liability frameworks reconcile safety incentives with market speed."),
        ("Alice", 3, "Liability alone fails against catastrophic tail risks without pre-release gates."),
        ("Bob", 3, "Pre-release gates entrench incumbents; transparency beats licensing."),
        ("Carol", 3, "Tiered compute thresholds combine transparency with targeted pre-release testing."),
        ("Alice", 4, "Agreed on tiered compute thresholds if external red-teams hold veto power."),
        ("Bob", 4, "External red-teams are workable if evaluation SLAs stay fast and objective."),
        ("Carol", 4, "Then tiered compute gates with time-boxed independent red-teaming is our middle path."),
    ]

    # 1. LiveTranscriptStreamProcessor populates Helmholtz metrics round-by-round
    proc = LiveTranscriptStreamProcessor()
    for spk, r_id, txt in turns:
        proc.ingest_turn(round_id=r_id, speaker=spk, text=txt)
    proc.process_round_event(4)
    assert proc.latest_metrics is not None
    assert proc.latest_metrics.occupation_koopman_corr is not None
    assert proc.latest_metrics.helmholtz_rotational_fraction is not None
    assert proc.latest_metrics.helmholtz_regime != ""

    # 2. Live WebSocket StreamSessionManager streams field.helmholtz & telemetry.helmholtz
    mgr = StreamSessionManager()
    sess = mgr.create_session(title="Live Helmholtz Debate Test", session_id="helm-test-1")
    deltas = [
        mgr.push_turn(sess.session_id, speaker=spk, text=txt, round_id=r_id)
        for spk, r_id, txt in turns
    ]
    helm_deltas = [d for d in deltas if d["field"].get("helmholtz") is not None]
    assert len(helm_deltas) >= 1
    last_h = helm_deltas[-1]["field"]["helmholtz"]
    assert "phi_depth_norm" in last_h
    assert "mismatch_grid" in last_h
    assert "rho_occ_phi" in last_h
    assert "streamlines" in last_h
    assert helm_deltas[-1]["telemetry"]["helmholtz"] is not None


def test_bundle_and_journey_html_include_helmholtz_and_flow_controls(tmp_path):
    turns = [
        {"round": 1, "speaker": "Alice", "text": "Safety audits must precede frontier releases."},
        {"round": 1, "speaker": "Bob", "text": "Open weights accelerate defensive security."},
        {"round": 1, "speaker": "Carol", "text": "Focus on verifiable evals and compute caps."},
        {"round": 2, "speaker": "Alice", "text": "Compute caps help enforce third-party red-teaming."},
        {"round": 2, "speaker": "Bob", "text": "Red-teaming works if benchmarks stay public."},
        {"round": 2, "speaker": "Carol", "text": "Public benchmarks plus threshold audits bridge both views."},
        {"round": 3, "speaker": "Alice", "text": "Public red-team benchmarks with threshold triggers look viable."},
        {"round": 3, "speaker": "Bob", "text": "Agreed, threshold triggers preserve open research below the frontier."},
        {"round": 3, "speaker": "Carol", "text": "We have converged on tiered public red-team thresholds."},
    ]
    res = run_analysis(
        AnalysisRequest(
            turns=turns,
            encoder_mode="tfidf",
            title="Helmholtz Journey UI Check",
        )
    )
    bundle = res.bundle
    assert "helmholtz_timeline" in bundle
    assert len(bundle["helmholtz_timeline"]) >= 2
    assert bundle["rounds"][-1]["helmholtz"] is not None
    assert "phi_depth_norm" in bundle["rounds"][-1]["helmholtz"]
    assert bundle["lenses"]["basins"].get("helmholtz") is not None

    html_out = tmp_path / "journey_helmholtz.html"
    export_furnas_html(res, str(html_out), default_surface="journey")
    html_txt = html_out.read_text(encoding="utf-8")
    assert 'data-jfield="koopman"' in html_txt
    assert 'data-jfield="mismatch"' in html_txt
    assert 'id="journey-opt-flow"' in html_txt
    assert 'id="journey-caution-banner"' in html_txt
