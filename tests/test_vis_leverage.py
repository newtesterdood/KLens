from __future__ import annotations

import json
import os
import tempfile

import matplotlib.image as mpimg
import numpy as np
import pytest

from klens.spectral import (
    apply_silent_speaker_carry_forward,
    compute_effective_channels_k_star,
    compute_koopman_metrics,
)
from klens.stream import LiveTranscriptStreamProcessor
from klens.vis_leverage import (
    _classify_leverage_quadrant,
    extract_spectral_leverage_data,
    render_spectral_leverage_dashboard,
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
        proc.ingest_turn(
            int(t.get("round", t.get("round_id", 1))),
            str(t["speaker"]),
            str(t["text"]),
        )
    for r in rounds:
        proc.process_round_event(r)
    return proc


def test_loo_clone_vs_orthogonal_dissenter_invariants():
    speakers = ["A1", "A2", "A3", "B1", "B2", "B3", "Dissenter"]
    rounds = [1, 2, 3, 4]
    features = ["camp_a", "camp_b", "dissent", "shared"]

    Z = np.zeros((4, 7, 4), dtype=float)
    for t in range(4):
        decay = 0.85 ** t
        for i in range(3):
            Z[t, i] = [1.0, 0.0, 0.0, 0.2 * (1.0 - decay)]
        for i in range(3, 6):
            Z[t, i] = [0.0, 1.0, 0.0, 0.2 * (1.0 - decay)]
        Z[t, 6] = [0.0, 0.0, 1.0, 0.0]

    data = extract_spectral_leverage_data(Z, speakers, rounds, features, seed=42)
    by_spk = {entry["speaker"]: entry for entry in data["speaker_leverage"]}

    assert data["baseline"]["loo_skipped"] is False
    assert abs(by_spk["A1"]["delta_k_star"]) < 0.03
    assert abs(by_spk["B1"]["delta_k_star"]) < 0.03
    assert by_spk["Dissenter"]["delta_k_star"] > 0.45

    Z_all_clones = np.tile(np.array([[[1.0, 0.2, 0.0]]]), (3, 4, 1))
    clone_data = extract_spectral_leverage_data(
        Z_all_clones,
        ["C1", "C2", "C3", "C4"],
        [1, 2, 3],
        ["t0", "t1", "t2"],
        seed=42,
    )
    for entry in clone_data["speaker_leverage"]:
        assert entry["delta_k_star"] == pytest.approx(0.0, abs=1e-6)
        assert entry["delta_lambda_2"] == pytest.approx(0.0, abs=1e-6)
        assert entry["quadrant"] == "Redundant Echo"


def test_loo_matches_direct_hardened_spectral_functions():
    rng = np.random.RandomState(17)
    Z = np.abs(rng.randn(4, 5, 6))
    speakers = ["S1", "S2", "S3", "S4", "S5"]
    rounds = [1, 2, 3, 4]
    features = [f"term_{j}" for j in range(6)]

    data = extract_spectral_leverage_data(Z, speakers, rounds, features, seed=42)
    Z_cf, mask = apply_silent_speaker_carry_forward(Z)
    base_l2, _, _, _ = compute_koopman_metrics(Z_cf, seed=42, active_mask=mask)
    base_k = compute_effective_channels_k_star(Z_cf)

    assert data["baseline"]["lambda_2"] == pytest.approx(base_l2, abs=1e-4)
    assert data["baseline"]["k_star"] == pytest.approx(base_k, abs=1e-4)

    for idx, entry in enumerate(data["speaker_leverage"]):
        keep = [j for j in range(5) if j != idx]
        Z_sub, m_sub = apply_silent_speaker_carry_forward(Z[:, keep, :])
        l2_sub, _, _, _ = compute_koopman_metrics(Z_sub, seed=42, active_mask=m_sub)
        k_sub = compute_effective_channels_k_star(Z_sub)
        assert entry["delta_lambda_2"] == pytest.approx(base_l2 - l2_sub, abs=1e-4)
        assert entry["delta_k_star"] == pytest.approx(base_k - k_sub, abs=1e-4)


def test_quadrant_classification_rules():
    assert _classify_leverage_quadrant(0.08, 0.30) == "Principled Holdout"
    assert _classify_leverage_quadrant(0.08, -0.10) == "Pure Friction"
    assert _classify_leverage_quadrant(0.08, 0.0) == "Pure Friction"
    assert _classify_leverage_quadrant(-0.05, 0.25) == "Keystone Stabilizer"
    assert _classify_leverage_quadrant(-0.05, -0.12) == "Keystone Stabilizer"
    assert _classify_leverage_quadrant(0.001, -0.005) == "Redundant Echo"
    assert _classify_leverage_quadrant(0.0, 0.0) == "Redundant Echo"


def test_directed_lead_lag_transfer_asymmetry_and_invariants():
    speakers = ["Framer", "Adopter", "Bystander"]
    rounds = [1, 2, 3]
    features = ["safety", "cost", "other", "noise"]

    Z = np.array(
        [
            [
                [0.95, 0.0, 0.0, 0.0],
                [0.0, 0.80, 0.0, 0.0],
                [0.0, 0.0, 0.90, 0.0],
            ],
            [
                [0.95, 0.0, 0.0, 0.0],
                [0.85, 0.40, 0.0, 0.0],
                [0.0, 0.0, 0.90, 0.0],
            ],
            [
                [0.95, 0.0, 0.0, 0.0],
                [0.90, 0.20, 0.0, 0.0],
                [0.0, 0.0, 0.90, 0.10],
            ],
        ],
        dtype=float,
    )

    data = extract_spectral_leverage_data(Z, speakers, rounds, features, seed=42)
    L = np.asarray(data["lead_lag_matrix"], dtype=float)
    terms = data["lead_lag_terms"]

    assert L.shape == (3, 3)
    assert np.allclose(np.diag(L), 0.0)
    assert np.all(L >= 0.0) and np.all(L <= 1.0)
    assert L[0, 1] == pytest.approx(1.0, abs=1e-4)
    assert L[1, 0] == pytest.approx(0.0, abs=1e-6)
    assert "safety" in terms[0][1]

    rng = np.random.RandomState(7)
    Z_signed = rng.randn(4, 5, 8)
    signed_data = extract_spectral_leverage_data(
        Z_signed,
        [f"P{i}" for i in range(5)],
        [1, 2, 3, 4],
        [f"w{k}" for k in range(8)],
        seed=42,
    )
    L_signed = np.asarray(signed_data["lead_lag_matrix"], dtype=float)
    assert np.all(np.isfinite(L_signed))
    assert np.allclose(np.diag(L_signed), 0.0)
    assert np.all(L_signed >= 0.0) and np.all(L_signed <= 1.0)


def test_real_targeted_adv_identifies_holdout_and_bridges():
    proc = _load_processor("real_llm_negotiation_targeted_adv.json")
    data = extract_spectral_leverage_data(
        Z=proc.latest_raw_Z,
        speakers=proc.latest_speakers,
        rounds=proc.latest_rounds,
        feature_names=proc.latest_feature_names,
        seed=42,
        spoken_mask=proc.latest_spoken_mask,
    )
    by_spk = {entry["speaker"]: entry for entry in data["speaker_leverage"]}
    assert by_spk["Environmental League"]["quadrant"] == "Principled Holdout"
    assert by_spk["Environmental League"]["delta_lambda_2"] > 0.0
    assert by_spk["Environmental League"]["delta_k_star"] > 0.0
    assert by_spk["SportCo"]["quadrant"] == "Keystone Stabilizer"
    assert by_spk["SportCo"]["delta_lambda_2"] < 0.0

    L = np.asarray(data["lead_lag_matrix"], dtype=float)
    assert np.allclose(np.diag(L), 0.0)
    assert np.all(L >= 0.0) and np.all(L <= 1.0)


def test_edge_cases_n2_t2_silent_and_degenerate():
    Z_n2 = np.array(
        [
            [[0.9, 0.1, 0.0], [0.0, 0.8, 0.2]],
            [[0.8, 0.3, 0.0], [0.6, 0.5, 0.1]],
            [[0.7, 0.4, 0.1], [0.7, 0.4, 0.1]],
        ],
        dtype=float,
    )
    d_n2 = extract_spectral_leverage_data(Z_n2, ["Alpha", "Beta"], [1, 2, 3], ["tax", "jobs", "debt"])
    assert d_n2["baseline"]["loo_skipped"] is True
    for entry in d_n2["speaker_leverage"]:
        assert entry["delta_lambda_2"] == 0.0
        assert entry["delta_k_star"] == 0.0
    L_n2 = np.asarray(d_n2["lead_lag_matrix"], dtype=float)
    assert L_n2.shape == (2, 2)
    assert np.allclose(np.diag(L_n2), 0.0)
    assert L_n2[0, 1] > 0.0

    Z_t2 = np.array(
        [
            [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
            [[0.9, 0.2, 0.0], [0.5, 0.8, 0.0], [0.0, 0.0, 1.0]],
        ],
        dtype=float,
    )
    d_t2 = extract_spectral_leverage_data(Z_t2, ["A", "B", "C"], [1, 2], ["x", "y", "z"])
    assert d_t2["baseline"]["loo_skipped"] is False
    assert all(np.isfinite(e["delta_lambda_2"]) and np.isfinite(e["delta_k_star"]) for e in d_t2["speaker_leverage"])

    Z_zero = np.zeros((3, 3, 4), dtype=float)
    d_zero = extract_spectral_leverage_data(Z_zero, ["A", "B", "C"], [1, 2, 3], ["a", "b", "c", "d"])
    assert np.allclose(np.asarray(d_zero["lead_lag_matrix"]), 0.0)

    Z_silent = np.array(
        [
            [[0.9, 0.1, 0.0], [0.0, 0.9, 0.1], [0.0, 0.0, 0.0]],
            [[0.0, 0.0, 0.0], [0.5, 0.6, 0.1], [0.0, 0.0, 1.0]],
            [[0.8, 0.3, 0.0], [0.6, 0.5, 0.1], [0.0, 0.0, 0.0]],
        ],
        dtype=float,
    )
    d_silent = extract_spectral_leverage_data(Z_silent, ["A", "B", "Late"], [1, 2, 3], ["p", "q", "r"])
    by_spk = {e["speaker"]: e for e in d_silent["speaker_leverage"]}
    assert by_spk["Late"]["active_rounds"] == 1
    assert by_spk["A"]["active_rounds"] == 2
    assert by_spk["B"]["active_rounds"] == 3

    with tempfile.TemporaryDirectory() as tmpdir:
        for tag, arr, spks in [
            ("n2", Z_n2, ["Alpha", "Beta"]),
            ("t2", Z_t2, ["A", "B", "C"]),
        ]:
            out_png = os.path.join(tmpdir, f"edge_{tag}.png")
            fig = render_spectral_leverage_dashboard(arr, speakers=spks, output_path=out_png, show=False, dpi=120)
            assert fig is not None
            assert os.path.exists(out_png) and os.path.getsize(out_png) > 10000
            img = mpimg.imread(out_png)
            assert img.ndim == 3 and img.shape[0] >= 300 and img.shape[1] >= 400
            assert float(np.std(img[:, :, :3])) > 0.05

    with pytest.raises(ValueError):
        extract_spectral_leverage_data(np.ones((1, 3, 4)), ["A", "B", "C"], [1], ["f0", "f1", "f2", "f3"])
    with pytest.raises(ValueError):
        extract_spectral_leverage_data(np.ones((3, 1, 4)), ["A"], [1, 2, 3], ["f0", "f1", "f2", "f3"])


def test_render_legible_nonblank_png_synthetic_and_bush_1992():
    rng = np.random.RandomState(23)
    Z_syn = np.abs(rng.randn(5, 6, 10))
    speakers_syn = [f"Agent_{i + 1}" for i in range(6)]
    proc_bush = _load_processor("debate_bush_clinton_perot_1992.json")

    with tempfile.TemporaryDirectory() as tmpdir:
        out_syn = os.path.join(tmpdir, "syn_leverage.png")
        fig_syn = render_spectral_leverage_dashboard(
            Z_syn,
            speakers=speakers_syn,
            output_path=out_syn,
            show=False,
            title="Synthetic Leverage Test",
            dpi=120,
        )
        out_bush = os.path.join(tmpdir, "bush_leverage.png")
        fig_bush = render_spectral_leverage_dashboard(
            proc_bush,
            output_path=out_bush,
            show=False,
            title="1992 Debate Leverage Test",
            dpi=120,
        )

        for fig, png_path in [(fig_syn, out_syn), (fig_bush, out_bush)]:
            assert fig is not None
            assert os.path.exists(png_path) and os.path.getsize(png_path) > 15000
            img = mpimg.imread(png_path)
            assert img.ndim == 3 and img.shape[0] >= 300 and img.shape[1] >= 400
            assert float(np.std(img[:, :, :3])) > 0.05
            titled = [ax for ax in fig.axes if ax.get_title().strip() or ax.get_title(loc="left").strip()]
            assert len(titled) >= 3
            for ax in fig.axes:
                xl = ax.get_xlim()
                yl = ax.get_ylim()
                assert all(np.isfinite(v) for v in (*xl, *yl))
