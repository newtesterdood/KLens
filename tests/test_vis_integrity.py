from __future__ import annotations

import json
import os
import tempfile

import matplotlib.image as mpimg
import numpy as np

from klens.alerts import AlertMonitor
from klens.cli import main
from klens.evidence import analyze_deliberation_integrity
from klens.models import AlertConfig, AlertLevel, SpectralMetrics
from klens.stream import LiveTranscriptStreamProcessor
from klens.vis import render_spectral_dashboard
from klens.vis_integrity import (
    extract_deliberation_integrity_data,
    render_deliberation_integrity_dashboard,
)

SAMPLES_DIR = os.path.join(os.path.dirname(__file__), "..", "samples")


def _load_processor(sample_filename: str) -> LiveTranscriptStreamProcessor:
    path = os.path.join(SAMPLES_DIR, sample_filename)
    proc = LiveTranscriptStreamProcessor(auto_init_csv=False)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
        turns = data if isinstance(data, list) else data.get("turns", [])
    rounds = sorted({int(t.get("round", t.get("round_id", 1))) for t in turns})
    for t in turns:
        proc.ingest_turn(int(t.get("round", t.get("round_id", 1))), str(t["speaker"]), str(t["text"]))
    for r in rounds:
        proc.process_round_event(r)
    return proc


def test_dissent_echo_collapse_vs_evidence_grounded_deliberation():
    speakers = ["MajorityA", "MajorityB", "MajorityC", "Conformist"]
    rounds = [1, 2, 3, 4, 5]

    # Scenario 1: Premature False Consensus (Conformist copies Majority's exact Round-1 vector without new evidence)
    Z_echo = np.array([
        [[1.0, 0.0, 0.0, 0.0], [0.98, 0.1, 0.0, 0.0], [0.99, 0.05, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]],
        [[1.0, 0.0, 0.0, 0.0], [0.99, 0.05, 0.0, 0.0], [0.99, 0.05, 0.0, 0.0], [0.98, 0.08, 0.0, 0.0]],
        [[1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0]],
        [[1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0]],
        [[1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0]],
    ], dtype=float)

    res_echo = analyze_deliberation_integrity(Z_echo, speakers=speakers, rounds=rounds, patience=2)
    assert res_echo["ecp_round"] is not None
    assert res_echo["totals"]["echo_assimilation"] >= 1
    assert res_echo["false_consensus_risk"] >= 0.65
    assert "False-Consensus" in res_echo["integrity_verdict"]

    # Scenario 2: Evidence-grounded debate introducing orthogonal novel dimensions each round
    Z_novel = np.array([
        [[1.0, 0.0, 0.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0, 0.0, 0.0], [0.5, 0.5, 0.0, 0.0, 0.0, 0.0], [0.8, 0.2, 0.0, 0.0, 0.0, 0.0]],
        [[0.2, 0.1, 1.0, 0.0, 0.0, 0.0], [0.1, 0.2, 0.0, 1.0, 0.0, 0.0], [0.4, 0.4, 0.7, 0.0, 0.0, 0.0], [0.2, 0.2, 0.9, 0.1, 0.0, 0.0]],
        [[0.1, 0.1, 0.2, 0.1, 1.0, 0.0], [0.1, 0.1, 0.1, 0.2, 0.0, 1.0], [0.2, 0.2, 0.3, 0.3, 0.8, 0.2], [0.1, 0.1, 0.2, 0.2, 0.2, 0.9]],
    ], dtype=float)
    res_novel = analyze_deliberation_integrity(Z_novel, speakers=speakers, rounds=[1, 2, 3], patience=2)
    assert res_novel["ecp_round"] is None
    assert res_novel["false_consensus_risk"] < res_echo["false_consensus_risk"] - 0.35


def test_belief_engine_holdout_vs_conceder_and_false_consensus_alert():
    speakers = ["AnchorPos", "PeerPos", "Conceder", "HoldoutNeg"]
    rounds = [1, 2, 3, 4, 5]
    # AnchorPos & PeerPos stay at +e0; HoldoutNeg stays at -e0; Conceder flips smoothly from -e0 -> +e0
    Z = np.array([
        [[1.0, 0.1], [0.9, 0.1], [-0.9, 0.1], [-1.0, 0.1]],
        [[1.0, 0.1], [0.95, 0.1], [-0.2, 0.1], [-1.0, 0.1]],
        [[1.0, 0.1], [0.95, 0.1], [0.3, 0.1], [-1.0, 0.1]],
        [[1.0, 0.1], [0.98, 0.1], [0.7, 0.1], [-1.0, 0.1]],
        [[1.0, 0.1], [0.98, 0.1], [0.9, 0.1], [-1.0, 0.1]],
    ], dtype=float)
    res = analyze_deliberation_integrity(Z, speakers=speakers, rounds=rounds)
    prof = {p["speaker"]: p for p in res["agent_profiles"]}
    assert prof["Conceder"]["uptake_u"] > prof["HoldoutNeg"]["uptake_u"]
    assert abs(prof["Conceder"]["stance_shift"]) > 0.5
    assert abs(prof["HoldoutNeg"]["stance_shift"]) < 0.15

    monitor = AlertMonitor(config=AlertConfig(false_consensus_threshold=0.65))
    m_risk = SpectralMetrics(
        round_id=4,
        active_agents_count=4,
        lambda_2_magnitude=0.72,
        certified_deadline_rounds=10,
        is_converging=True,
        false_consensus_risk=0.78,
        evidence_collapse_round=4,
        integrity_verdict="False-Consensus Risk (Echo Collapse)",
    )
    alerts = monitor.evaluate(m_risk)
    fc_alerts = [a for a in alerts if a.code == "FALSE_CONSENSUS_RISK"]
    assert len(fc_alerts) == 1
    assert fc_alerts[0].level == AlertLevel.WARNING
    assert "ECP at Round 4" in fc_alerts[0].message


def test_real_corpora_integrity_contrast_and_cli_rendering():
    proc_scotus = _load_processor("scotus_trump_v_us_2024.json")
    proc_coop = _load_processor("real_llm_negotiation_gpt4_coop.json")

    int_scotus = extract_deliberation_integrity_data(
        proc_scotus.latest_Z, proc_scotus.latest_speakers, proc_scotus.latest_rounds
    )
    int_coop = extract_deliberation_integrity_data(
        proc_coop.latest_Z, proc_coop.latest_speakers, proc_coop.latest_rounds
    )
    assert int_coop["false_consensus_risk"] > int_scotus["false_consensus_risk"]
    assert int_coop["totals"]["echo_share"] > int_scotus["totals"]["echo_share"]
    assert proc_scotus.latest_metrics.false_consensus_risk is not None
    assert proc_scotus.latest_metrics.integrity_verdict != ""

    with tempfile.TemporaryDirectory() as tmpdir:
        out_cli = os.path.join(tmpdir, "scotus_integrity.png")
        scotus_file = os.path.join(SAMPLES_DIR, "scotus_trump_v_us_2024.json")
        assert main(["plot", scotus_file, "--style", "integrity", "--output", out_cli]) == 0
        assert os.path.getsize(out_cli) > 20000
        img = mpimg.imread(out_cli)
        assert float(np.std(img[:, :, :3])) > 0.05

        out_api = os.path.join(tmpdir, "coop_integrity.png")
        fig = render_spectral_dashboard(proc_coop, style="integrity", output_path=out_api, dpi=120)
        assert fig is not None and len(fig.axes) >= 5
        assert os.path.getsize(out_api) > 20000

        out_direct = os.path.join(tmpdir, "raw_integrity.png")
        Z_raw = np.random.RandomState(7).rand(4, 3, 5)
        fig_r = render_deliberation_integrity_dashboard(Z_raw, output_path=out_direct, dpi=110)
        assert fig_r is not None and os.path.getsize(out_direct) > 10000
