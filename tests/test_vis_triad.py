import json
import math
import os
import tempfile

import matplotlib.image as mpimg
import numpy as np
import pytest

from klens.spectral import (
    classify_geometric_triad,
    compute_subdominant_mode_loadings,
)
from klens.stream import LiveTranscriptStreamProcessor
from klens.vis_triad import (
    ROLE_ORDER,
    extract_triad_compass_data,
    render_triad_compass_dashboard,
)

SAMPLES_DIR = os.path.join(os.path.dirname(__file__), "..", "samples")
VALID_ROLES = set(ROLE_ORDER)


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


def _synthetic_triad_tensor():
    speakers = ["CoreA", "CoreB", "CoreC", "CoreD", "ContraA", "ContraB", "OrthogonalY"]
    rounds = [1, 2, 3, 4, 5]
    features = ["growth", "jobs", "deficit", "austerity", "climate", "crypto"]
    T, N, d = len(rounds), len(speakers), len(features)
    Z = np.zeros((T, N, d), dtype=float)
    for t in range(T):
        drift = 0.25 * t
        for i in range(4):
            Z[t, i] = [1.4 + drift, 1.0 + 0.5 * drift, 0.04 * i, 0.0, 0.0, 0.0]
        Z[t, 4] = [0.0, 0.0, 1.5 + 0.12 * t, 1.3 + 0.12 * t, 0.0, 0.0]
        Z[t, 5] = [0.0, 0.0, 1.48 + 0.12 * t, 1.32 + 0.12 * t, 0.0, 0.0]
        Z[t, 6] = [0.0, 0.0, 0.0, 0.0, 1.4, 1.4 + 0.5 * t]
    return Z, speakers, rounds, features


def _assert_legible_nonblank_png(png_path: str) -> None:
    assert os.path.exists(png_path)
    assert os.path.getsize(png_path) > 15000
    img = mpimg.imread(png_path)
    assert img.ndim == 3
    assert img.shape[0] >= 500 and img.shape[1] >= 700
    rgb = img[:, :, :3]
    assert float(np.std(rgb)) > 0.05
    non_white_frac = float(np.mean(np.any(rgb < 0.96, axis=2)))
    assert non_white_frac > 0.12


def test_extract_triad_compass_mathematical_invariants():
    Z, speakers, rounds, features = _synthetic_triad_tensor()
    data = extract_triad_compass_data(Z, speakers, rounds, features, seed=42)

    assert len(data["agents"]) == len(speakers)
    assert len(data["round_evolution"]) == len(rounds) - 1
    assert math.isfinite(data["lambda_2"]) and data["lambda_2"] >= 0.0
    assert data["t_cert"] >= 1

    direct_roles, direct_contrarian = classify_geometric_triad(Z, speakers, seed=42)
    direct_loadings = compute_subdominant_mode_loadings(Z, speakers, seed=42)
    assert data["agent_triad_roles"] == direct_roles
    assert data["contrarian_agent_detected"] == direct_contrarian
    assert data["agent_mode_loadings"] == direct_loadings

    loading_abs_sum = 0.0
    for agent in data["agents"]:
        assert 0.0 <= agent["theta_deg"] <= 180.0
        assert 0.0 <= agent["theta_rad"] <= math.pi + 1e-6
        assert -1.0 <= agent["axis_cos"] <= 1.0
        assert math.cos(agent["theta_rad"]) == pytest.approx(agent["axis_cos"], abs=1e-4)
        assert math.isfinite(agent["d_local"]) and agent["d_local"] >= 0.0
        assert math.isfinite(agent["d_global"]) and agent["d_global"] >= 0.0
        assert 0.0 <= agent["transverse_decoupling"] <= 1.0
        assert math.isfinite(agent["mode_loading"]) and agent["mode_loading"] >= 0.0
        assert math.isfinite(agent["signed_mode_loading"])
        assert abs(agent["signed_mode_loading"]) == pytest.approx(agent["mode_loading"], abs=1e-4)
        assert agent["role"] in VALID_ROLES
        loading_abs_sum += abs(agent["signed_mode_loading"])

    assert loading_abs_sum == pytest.approx(1.0, abs=1e-2)

    for revo in data["round_evolution"]:
        assert set(revo["roles"].keys()) == set(speakers)
        assert all(role in VALID_ROLES for role in revo["roles"].values())
        assert math.isfinite(revo["ortho_z"])

    by_spk = {a["speaker"]: a for a in data["agents"]}
    assert by_spk["ContraA"]["role"] == "Contrarian"
    assert by_spk["ContraA"]["theta_deg"] >= 126.0
    assert by_spk["OrthogonalY"]["role"] == "Orthogonal"
    assert by_spk["OrthogonalY"]["d_local"] > by_spk["CoreA"]["d_local"]
    assert by_spk["CoreA"]["role"] == "Consensus"


def test_render_triad_dashboard_synthetic_multi_faction():
    Z, speakers, rounds, _ = _synthetic_triad_tensor()
    with tempfile.TemporaryDirectory() as tmpdir:
        out_png = os.path.join(tmpdir, "synthetic_triad.png")
        fig = render_triad_compass_dashboard(
            source=Z,
            speakers=speakers,
            rounds=rounds,
            output_path=out_png,
            show=False,
            title="Synthetic Triad Verification",
            dpi=150,
        )
        assert fig is not None
        assert len(fig.axes) == 3
        _assert_legible_nonblank_png(out_png)


def test_render_triad_dashboard_real_werewolf_corpus():
    proc = _load_processor("real_llm_werewolf_gpt5_vs_gemini.json")
    data = extract_triad_compass_data(
        proc.latest_Z,
        proc.latest_speakers,
        proc.latest_rounds,
        proc.latest_feature_names,
        seed=42,
        active_mask=proc.latest_appeared_mask,
    )

    assert data["agent_triad_roles"]["Alice"] == "Contrarian"
    assert data["agent_triad_roles"]["Katia"] == "Contrarian"
    assert data["signed_mode_loadings"]["Alice"] < 0.0
    assert data["signed_mode_loadings"]["Katia"] < 0.0
    assert data["signed_mode_loadings"]["Oscar"] > 0.0
    assert data["signed_mode_loadings"]["Eve"] > 0.0
    assert len(data["mode_pos_terms"]) >= 2
    assert len(data["mode_neg_terms"]) >= 2
    assert data["round_evolution"][0]["is_significant"] is True

    with tempfile.TemporaryDirectory() as tmpdir:
        out_png = os.path.join(tmpdir, "werewolf_triad_test.png")
        fig = render_triad_compass_dashboard(
            source=proc,
            output_path=out_png,
            show=False,
            title="Werewolf Real Corpus Triad",
            dpi=150,
        )
        assert fig is not None
        assert len(fig.axes) == 3
        _assert_legible_nonblank_png(out_png)


def test_edge_case_two_rounds():
    rng = np.random.RandomState(7)
    Z = np.abs(rng.randn(2, 4, 6))
    speakers = ["S1", "S2", "S3", "S4"]
    rounds = [1, 2]
    features = [f"term_{i}" for i in range(6)]

    data = extract_triad_compass_data(Z, speakers, rounds, features, seed=42)
    assert len(data["round_evolution"]) == 1
    assert data["round_evolution"][0]["round"] == 2
    for agent in data["agents"]:
        assert 0.0 <= agent["theta_deg"] <= 180.0
        assert agent["d_local"] >= 0.0
        assert math.isfinite(agent["signed_mode_loading"])

    with tempfile.TemporaryDirectory() as tmpdir:
        out_png = os.path.join(tmpdir, "two_rounds.png")
        fig = render_triad_compass_dashboard(Z, speakers=speakers, rounds=rounds, output_path=out_png, dpi=120)
        assert fig is not None
        _assert_legible_nonblank_png(out_png)


def test_edge_case_two_speakers():
    Z = np.array([
        [[1.0, 0.1, 0.0], [0.0, 0.1, 1.0]],
        [[0.9, 0.2, 0.0], [0.1, 0.2, 0.9]],
        [[0.8, 0.3, 0.1], [0.2, 0.3, 0.8]],
    ], dtype=float)
    speakers = ["DebaterA", "DebaterB"]
    rounds = [1, 2, 3]
    features = ["alpha", "shared", "beta"]

    data = extract_triad_compass_data(Z, speakers, rounds, features, seed=42)
    assert len(data["agents"]) == 2
    assert len(data["round_evolution"]) == 2
    for agent in data["agents"]:
        assert 0.0 <= agent["theta_deg"] <= 180.0
        assert agent["d_local"] >= 0.0
        assert agent["role"] in VALID_ROLES

    with tempfile.TemporaryDirectory() as tmpdir:
        out_png = os.path.join(tmpdir, "two_speakers.png")
        fig = render_triad_compass_dashboard(Z, speakers=speakers, rounds=rounds, output_path=out_png, dpi=120)
        assert fig is not None
        _assert_legible_nonblank_png(out_png)


def test_edge_case_silent_and_late_joining_speakers():
    Z = np.array([
        [[1.0, 0.2, 0.0, 0.0], [0.9, 0.3, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0]],
        [[1.0, 0.2, 0.0, 0.0], [0.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.2], [0.0, 0.0, 0.0, 0.0]],
        [[0.9, 0.3, 0.0, 0.0], [0.8, 0.4, 0.0, 0.0], [0.0, 0.0, 0.9, 0.4], [0.0, 0.0, 0.0, 0.0]],
    ], dtype=float)
    speakers = ["Active", "BriefSilent", "LateJoiner", "NeverSpoke"]
    rounds = [1, 2, 3]
    features = ["topic_a", "topic_b", "topic_c", "topic_d"]

    data = extract_triad_compass_data(Z, speakers, rounds, features, seed=42)
    by_spk = {a["speaker"]: a for a in data["agents"]}
    assert by_spk["Active"]["is_active"] is True
    assert by_spk["BriefSilent"]["is_active"] is True
    assert by_spk["LateJoiner"]["is_active"] is True
    assert by_spk["NeverSpoke"]["is_active"] is False

    for agent in data["agents"]:
        assert math.isfinite(agent["theta_deg"]) and 0.0 <= agent["theta_deg"] <= 180.0
        assert math.isfinite(agent["d_local"]) and agent["d_local"] >= 0.0
        assert math.isfinite(agent["signed_mode_loading"])

    with tempfile.TemporaryDirectory() as tmpdir:
        out_png = os.path.join(tmpdir, "silent_speakers.png")
        fig = render_triad_compass_dashboard(Z, speakers=speakers, rounds=rounds, output_path=out_png, dpi=120)
        assert fig is not None
        _assert_legible_nonblank_png(out_png)


def test_edge_case_degenerate_constant_and_invalid_inputs():
    Z_const = np.ones((3, 3, 4), dtype=float) * 0.5
    data = extract_triad_compass_data(Z_const, ["A", "B", "C"], [1, 2, 3], ["f0", "f1", "f2", "f3"])
    assert data["lambda_2"] == 0.0
    assert all(0.0 <= a["theta_deg"] <= 180.0 for a in data["agents"])
    assert all(a["d_local"] >= 0.0 for a in data["agents"])

    with pytest.raises(ValueError):
        extract_triad_compass_data(np.ones((1, 3, 4)), ["A", "B", "C"], [1], ["f0", "f1", "f2", "f3"])
    with pytest.raises(ValueError):
        extract_triad_compass_data(np.ones((3, 1, 4)), ["A"], [1, 2, 3], ["f0", "f1", "f2", "f3"])
    with pytest.raises(ValueError):
        extract_triad_compass_data(np.ones((3, 4)), ["A", "B", "C"], [1, 2, 3], ["f0", "f1", "f2", "f3"])


@pytest.mark.parametrize(
    "sample_name",
    [
        "real_llm_werewolf_gpt5_vs_gemini.json",
        "debate_bush_clinton_perot_1992.json",
    ],
)
def test_polar_speaker_labels_zero_overlap(sample_name):
    proc = _load_processor(sample_name)
    fig = render_triad_compass_dashboard(source=proc, show=False, dpi=150)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    ax_polar = fig.axes[0]

    speaker_bboxes = []
    for txt in ax_polar.texts:
        patch = txt.get_bbox_patch()
        if patch is not None:
            bbox = patch.get_window_extent(renderer=renderer)
            speaker_bboxes.append((txt.get_text(), bbox))

    assert len(speaker_bboxes) == len(proc.latest_speakers)
    for i in range(len(speaker_bboxes)):
        for j in range(i + 1, len(speaker_bboxes)):
            name_i, box_i = speaker_bboxes[i]
            name_j, box_j = speaker_bboxes[j]
            assert not box_i.overlaps(box_j), f"Overlapping polar labels on {sample_name}: {name_i} vs {name_j}"

