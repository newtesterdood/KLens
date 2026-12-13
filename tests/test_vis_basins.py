import json
import os
import tempfile

import numpy as np
import pytest

from klens.stream import LiveTranscriptStreamProcessor
from klens.vis_basins import (
    extract_koopman_basins_data,
    render_koopman_basins_dashboard,
)

SAMPLES_DIR = os.path.join(os.path.dirname(__file__), "..", "samples")


def _load_processor(sample_name: str) -> LiveTranscriptStreamProcessor:
    sample_path = os.path.join(SAMPLES_DIR, sample_name)
    with open(sample_path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    turns = raw if isinstance(raw, list) else raw.get("turns", [])
    proc = LiveTranscriptStreamProcessor(auto_init_csv=False)
    rounds_seen = set()
    for turn in turns:
        r_id = int(turn.get("round", turn.get("round_id", 1)))
        proc.ingest_turn(round_id=r_id, speaker=str(turn["speaker"]), text=str(turn["text"]))
        rounds_seen.add(r_id)
    for r_id in sorted(rounds_seen):
        proc.process_round_event(current_round=r_id)
    return proc


def test_strictly_contractive_basin_invariants():
    rng = np.random.RandomState(42)
    N, d, T = 5, 6, 6
    base = rng.randn(N, d)
    base -= base.mean(axis=0, keepdims=True)
    z_bar = rng.randn(d)
    Z = np.array([z_bar + (0.5 ** t) * base for t in range(T)], dtype=float)
    speakers = [f"Agent_{i}" for i in range(N)]
    rounds = list(range(1, T + 1))
    features = [f"feat_{j}" for j in range(d)]

    grid_res = 20
    data = extract_koopman_basins_data(
        Z,
        speakers=speakers,
        rounds=rounds,
        feature_names=features,
        grid_res=grid_res,
        seed=42,
    )

    assert data["grid_x"].shape == (grid_res,)
    assert data["grid_y"].shape == (grid_res,)
    assert data["XX"].shape == (grid_res, grid_res)
    assert data["YY"].shape == (grid_res, grid_res)
    assert data["Vx"].shape == (grid_res, grid_res)
    assert data["Vy"].shape == (grid_res, grid_res)
    assert data["divergence"].shape == (grid_res, grid_res)
    assert data["speed"].shape == (grid_res, grid_res)

    assert np.all(np.isfinite(data["Vx"]))
    assert np.all(np.isfinite(data["Vy"]))
    assert np.all(np.isfinite(data["divergence"]))
    assert np.all(np.isfinite(data["speed"]))
    assert np.all(data["speed"] >= 0.0)

    assert data["center_divergence"] < -0.5
    assert data["mean_divergence"] < -0.5
    assert data["contractive_area_fraction"] > 0.90
    assert 0.0 <= data["koopman_fit_confidence"] <= 1.0
    assert data["koopman_fit_confidence"] > 0.85
    assert data["koopman_walk_forward_error"] is not None
    assert data["koopman_walk_forward_error"] < 0.15
    assert data["displacement_fidelity"]["mean_cosine"] > 0.95


def test_divergent_repeller_positive_divergence():
    rng = np.random.RandomState(7)
    N, d, T = 5, 6, 6
    base = rng.randn(N, d)
    base -= base.mean(axis=0, keepdims=True)
    z_bar = rng.randn(d)
    Z = np.array([z_bar + (1.25 ** t) * base for t in range(T)], dtype=float)
    speakers = [f"Agent_{i}" for i in range(N)]
    rounds = list(range(1, T + 1))
    features = [f"feat_{j}" for j in range(d)]

    data = extract_koopman_basins_data(
        Z,
        speakers=speakers,
        rounds=rounds,
        feature_names=features,
        grid_res=16,
        seed=42,
    )

    assert np.all(np.isfinite(data["divergence"]))
    assert data["center_divergence"] > 0.25
    assert data["mean_divergence"] > 0.25
    assert 0.0 <= data["koopman_fit_confidence"] <= 1.0


def test_render_basins_synthetic_and_bush_1992_pngs():
    rng = np.random.RandomState(11)
    base = rng.randn(5, 6)
    base -= base.mean(axis=0, keepdims=True)
    Z_syn = np.array([(0.65 ** t) * base for t in range(5)], dtype=float)
    speakers = [f"Node_{i}" for i in range(5)]

    proc = _load_processor("debate_bush_clinton_perot_1992.json")

    with tempfile.TemporaryDirectory() as tmpdir:
        syn_png = os.path.join(tmpdir, "synthetic_basins.png")
        fig_syn = render_koopman_basins_dashboard(
            source=Z_syn,
            speakers=speakers,
            output_path=syn_png,
            show=False,
            dpi=120,
        )
        assert fig_syn is not None
        assert os.path.exists(syn_png)
        assert os.path.getsize(syn_png) > 15000

        bush_png = os.path.join(tmpdir, "bush_basins.png")
        fig_bush = render_koopman_basins_dashboard(
            source=proc,
            output_path=bush_png,
            show=False,
            dpi=120,
        )
        assert fig_bush is not None
        assert os.path.exists(bush_png)
        assert os.path.getsize(bush_png) > 25000


def test_edge_case_two_rounds():
    rng = np.random.RandomState(19)
    Z = rng.randn(2, 4, 5)
    speakers = ["A", "B", "C", "D"]
    rounds = [1, 2]
    features = [f"f{j}" for j in range(5)]

    data = extract_koopman_basins_data(Z, speakers, rounds, features, grid_res=12, seed=42)
    assert data["Vx"].shape == (12, 12)
    assert np.all(np.isfinite(data["Vx"]))
    assert np.all(np.isfinite(data["Vy"]))
    assert np.all(np.isfinite(data["divergence"]))
    assert data["koopman_walk_forward_error"] is None
    assert 0.0 <= data["koopman_fit_confidence"] <= 1.0
    assert data["displacement_fidelity"]["is_causal"] is False

    with tempfile.TemporaryDirectory() as tmpdir:
        out_png = os.path.join(tmpdir, "t2_basins.png")
        fig = render_koopman_basins_dashboard(Z, speakers=speakers, rounds=rounds, output_path=out_png, show=False, dpi=100)
        assert fig is not None
        assert os.path.exists(out_png)
        assert os.path.getsize(out_png) > 10000


def test_edge_case_constant_and_zero_variance_states():
    Z_zero = np.zeros((4, 3, 5), dtype=float)
    Z_const = np.ones((4, 3, 5), dtype=float) * 2.5
    Z_static_spread = np.repeat(np.array([[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [-1.0, 0.0, 0.5]]]), 4, axis=0)
    speakers = ["S1", "S2", "S3"]
    rounds = [1, 2, 3, 4]

    for idx, Z_case in enumerate([Z_zero, Z_const, Z_static_spread]):
        features = [f"f{j}" for j in range(Z_case.shape[2])]
        data = extract_koopman_basins_data(Z_case, speakers, rounds, features, grid_res=10, seed=42)
        assert data["Vx"].shape == (10, 10)
        assert np.all(np.isfinite(data["Vx"]))
        assert np.all(np.isfinite(data["Vy"]))
        assert np.all(np.isfinite(data["divergence"]))
        assert np.allclose(data["Vx"], 0.0)
        assert np.allclose(data["Vy"], 0.0)
        assert 0.0 <= data["koopman_fit_confidence"] <= 1.0

        with tempfile.TemporaryDirectory() as tmpdir:
            out_png = os.path.join(tmpdir, f"const_{idx}.png")
            fig = render_koopman_basins_dashboard(Z_case, speakers=speakers, rounds=rounds, output_path=out_png, show=False, dpi=100)
            assert fig is not None
            assert os.path.exists(out_png)
            assert os.path.getsize(out_png) > 8000


def test_edge_case_one_dimensional_and_silent_speakers():
    Z_1d = np.array([
        [[1.0], [-1.0], [0.0]],
        [[0.5], [-0.5], [0.2]],
        [[0.25], [-0.25], [0.1]],
    ], dtype=float)
    speakers = ["Alpha", "Beta", "LateJoin"]
    rounds = [1, 2, 3]
    data = extract_koopman_basins_data(Z_1d, speakers, rounds, ["axis"], grid_res=10, seed=42)
    assert data["pca_components"].shape == (2, 1)
    assert np.all(np.isfinite(data["divergence"]))
    assert 0.0 <= data["koopman_fit_confidence"] <= 1.0

    with tempfile.TemporaryDirectory() as tmpdir:
        out_png = os.path.join(tmpdir, "one_d.png")
        fig = render_koopman_basins_dashboard(Z_1d, speakers=speakers, rounds=rounds, output_path=out_png, show=False, dpi=100)
        assert fig is not None
        assert os.path.exists(out_png)
        assert os.path.getsize(out_png) > 8000
