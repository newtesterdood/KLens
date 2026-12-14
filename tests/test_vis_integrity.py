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


def test_adaptive_novelty_threshold_and_cross_session_thm2_and_nli_stance():
    rng = np.random.RandomState(11)
    # High-dimensional sparse matrix mimicking d=300 TF-IDF: adaptive threshold should drop below 0.78
    Z_sparse = np.zeros((4, 5, 300), dtype=float)
    for t in range(4):
        for i in range(5):
            active_cols = rng.choice(300, size=10, replace=False)
            Z_sparse[t, i, active_cols] = rng.uniform(0.2, 1.0, size=10)
    res_adapt = analyze_deliberation_integrity(Z_sparse, novelty_threshold=None)
    assert res_adapt["novelty_threshold_mode"] == "adaptive"
    assert 0.50 <= res_adapt["novelty_threshold"] < 0.75

    # Explicit NLI stance matrix with neutral-turn confidence filter + cross-session Theorem 2 calibration
    Z_dense = rng.randn(4, 3, 8)
    stance_mat = np.array([
        [0.9, 0.85, -0.8],
        [0.0, 0.85, -0.2],  # Agent 0 speaks neutral chat turn (conf=0.05) -> should retain ~0.86, not drop to 0.0
        [0.88, 0.82, 0.5],
        [0.9, 0.85, 0.8],
    ], dtype=float)
    stance_conf = np.array([
        [0.95, 0.90, 0.90],
        [0.05, 0.90, 0.85],
        [0.90, 0.90, 0.90],
        [0.90, 0.90, 0.90],
    ], dtype=float)

    cal_traces = [rng.randn(4, 3, 8) for _ in range(15)]
    cal_stances = [
        np.full((4, 3), 0.75, dtype=float) + rng.normal(0.0, 0.04, size=(4, 3))
        for _ in range(15)
    ]
    res_nli = analyze_deliberation_integrity(
        Z_dense,
        stance_matrix=stance_mat,
        stance_confidence=stance_conf,
        calibration_traces=cal_traces,
        calibration_stance_matrices=cal_stances,
        delta=0.10,
    )
    assert res_nli["stance_source"] == "nli_polarity"
    assert res_nli["obs_stances"][1][0] > 0.75
    dm = res_nli["decision_margin"]
    assert dm["calibration_mode"] == "split_cp_sessions"
    assert dm["n_calibration"] == 15
    assert dm["certified_margin"] > 0.0


def test_hybrid_encoder_with_mocked_backends_and_cli_builder():
    from klens.cli import _build_encoder
    from klens.encoders import HybridSemanticStanceEncoder, TfidfTextEncoder

    assert isinstance(_build_encoder("tfidf"), TfidfTextEncoder)
    assert _build_encoder("tfidf-300").max_features == 300

    class _StubDense:
        def encode_grid(self, text_grid, rounds, speakers):
            T, N = len(rounds), len(speakers)
            rng = np.random.RandomState(0)
            Z = rng.randn(T, N, 6)
            return Z, [f"emb_{i}" for i in range(6)]

    class _StubNli:
        def score_stance_with_confidence(self, texts, hypothesis):
            st = np.array([-0.9 if "not" in t.lower() else 0.9 for t in texts], dtype=float)
            cf = np.full(len(texts), 0.95, dtype=float)
            return st, cf

    enc = HybridSemanticStanceEncoder(
        proposition="Cut taxes.",
        dense_encoder=_StubDense(),
        nli_scorer=_StubNli(),
    )
    proc = LiveTranscriptStreamProcessor(auto_init_csv=False, encoder=enc)
    proc.ingest_turn(1, "Pro", "We should cut taxes now.")
    proc.ingest_turn(1, "Con", "We should not cut taxes.")
    proc.ingest_turn(2, "Pro", "Cutting taxes boosts growth.")
    proc.ingest_turn(2, "Con", "We must not cut taxes.")
    m = proc.process_round_event(2)
    assert m is not None
    assert proc.latest_Z.shape == (2, 2, 7)
    assert proc.latest_feature_names[-1] == "__stance_polarity__"
    assert proc.latest_integrity_audit["stance_source"] == "nli_polarity"
    profs = {p["speaker"]: p for p in proc.latest_integrity_audit["agent_profiles"]}
    assert profs["Pro"]["initial_stance"] > 0.8
    assert profs["Con"]["initial_stance"] < -0.8

