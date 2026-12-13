from __future__ import annotations

import json
import math
import os
import tempfile
from typing import List, Tuple

import matplotlib.image as mpimg
import numpy as np
import pytest

from klens.spectral import apply_silent_speaker_carry_forward, compute_koopman_metrics
from klens.stream import LiveTranscriptStreamProcessor
from klens.vis_spectrum import (
    extract_multimode_spectrum_data,
    render_multimode_spectrum_dashboard,
)

SAMPLES_DIR = os.path.join(os.path.dirname(__file__), "..", "samples")


def _load_sample_processor(filename: str) -> LiveTranscriptStreamProcessor:
    path = os.path.join(SAMPLES_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    turns = data if isinstance(data, list) else data.get("turns", [])
    proc = LiveTranscriptStreamProcessor(auto_init_csv=False)
    rounds_seen = set()
    for t in turns:
        r = int(t.get("round", t.get("round_id", 1)))
        proc.ingest_turn(round_id=r, speaker=str(t["speaker"]), text=str(t["text"]))
        rounds_seen.add(r)
    for r in sorted(rounds_seen):
        proc.process_round_event(current_round=r)
    return proc


def _make_rotational_oscillator(
    theta_deg: float,
    damping: float = 0.94,
    T: int = 12,
    N: int = 3,
    d: int = 4,
) -> Tuple[np.ndarray, List[str], List[int], List[str]]:
    theta = math.radians(theta_deg)
    Z = np.zeros((T, N, d), dtype=float)
    mu = np.array([1.0, 0.8, 0.5, 0.2] + [0.0] * max(0, d - 4), dtype=float)[:d]
    for t in range(T):
        amp = damping ** t
        vec = np.zeros(d, dtype=float)
        vec[0] = amp * math.cos(t * theta)
        vec[1] = amp * math.sin(t * theta)
        Z[t, 0] = mu + vec
        for i in range(1, N):
            Z[t, i] = mu - vec / float(N - 1)
    speakers = [f"Agent_{i + 1}" for i in range(N)]
    rounds = list(range(1, T + 1))
    features = [f"dim_{j}" for j in range(d)]
    return Z, speakers, rounds, features


def _make_nonnormal_shear_system(
    T: int = 10,
    rho: float = 0.85,
    shear: float = 2.5,
) -> Tuple[np.ndarray, List[str], List[int], List[str]]:
    A = np.array([[rho, shear], [0.0, rho]], dtype=float)
    x = np.array([0.05, 1.0], dtype=float)
    Z = np.zeros((T, 3, 2), dtype=float)
    base = np.array([1.0, 1.0], dtype=float)
    for t in range(T):
        Z[t, 0] = base + x
        Z[t, 1] = base - 0.5 * x
        Z[t, 2] = base - 0.5 * x
        x = A @ x
    return Z, ["Alpha", "Beta", "Gamma"], list(range(1, T + 1)), ["x", "y"]


def _assert_nonblank_png(path: str) -> None:
    assert os.path.exists(path)
    assert os.path.getsize(path) > 15_000
    img = mpimg.imread(path)
    assert img.ndim == 3
    assert img.shape[0] >= 400
    assert img.shape[1] >= 600
    rgb = img[:, :, :3]
    assert float(np.std(rgb)) > 0.04
    non_white_frac = float(np.mean(np.any(rgb < 0.96, axis=2)))
    assert non_white_frac > 0.08


def test_sorted_mode_magnitudes_and_spectral_parity():
    proc = _load_sample_processor("scotus_trump_v_us_2024.json")
    Z = proc.latest_Z
    assert Z is not None

    data = extract_multimode_spectrum_data(
        Z=Z,
        speakers=proc.latest_speakers,
        rounds=proc.latest_rounds,
        feature_names=proc.latest_feature_names,
        max_modes=4,
        horizon=12,
        seed=42,
    )

    assert len(data["prefix_spectra"]) == Z.shape[0] - 1
    assert len(data["mode_trajectories"]) == 4

    for prefix in data["prefix_spectra"]:
        valid_mags = [m for m in prefix["magnitudes"] if m is not None]
        assert len(valid_mags) >= 1
        for a, b in zip(valid_mags, valid_mags[1:]):
            assert a >= b - 1e-12
        for m in valid_mags:
            assert math.isfinite(m) and m >= 0.0

    Z_cf, appeared_mask = apply_silent_speaker_carry_forward(Z)
    ref_l2, _, _, _ = compute_koopman_metrics(Z_cf, seed=42, active_mask=appeared_mask)
    assert abs(float(data["terminal_lambda_2"]) - ref_l2) < 1e-8


@pytest.mark.parametrize("theta_deg,damping", [(45.0, 0.95), (60.0, 0.92), (90.0, 0.90)])
def test_exact_oscillation_period_detection(theta_deg: float, damping: float):
    Z, speakers, rounds, features = _make_rotational_oscillator(
        theta_deg=theta_deg,
        damping=damping,
        T=12,
    )
    expected_period = 360.0 / theta_deg

    data = extract_multimode_spectrum_data(
        Z=Z,
        speakers=speakers,
        rounds=rounds,
        feature_names=features,
        max_modes=4,
        horizon=12,
        seed=42,
    )

    osc_modes = data["terminal_oscillatory_modes"]
    assert len(osc_modes) >= 1
    lead_osc = osc_modes[0]
    assert lead_osc["is_oscillatory"] is True
    assert lead_osc["period"] is not None
    assert abs(float(lead_osc["period"]) - expected_period) < 0.05
    assert abs(float(lead_osc["mag"]) - damping) < 0.02

    for rec in data["terminal_monotonic_modes"]:
        assert rec["is_oscillatory"] is False
        assert rec["period"] is None


def test_spectral_radius_transient_growth_inequality():
    proc = _load_sample_processor("scotus_trump_v_us_2024.json")
    Z_scotus = proc.latest_Z
    assert Z_scotus is not None

    Z_shear, spk_s, rnd_s, feat_s = _make_nonnormal_shear_system(T=10, rho=0.85, shear=2.5)
    Z_osc, spk_o, rnd_o, feat_o = _make_rotational_oscillator(theta_deg=60.0, damping=0.92, T=10)

    datasets = [
        (Z_scotus, proc.latest_speakers, proc.latest_rounds, proc.latest_feature_names),
        (Z_shear, spk_s, rnd_s, feat_s),
        (Z_osc, spk_o, rnd_o, feat_o),
    ]

    for Z_cur, spk_cur, rnd_cur, feat_cur in datasets:
        data = extract_multimode_spectrum_data(
            Z=Z_cur,
            speakers=spk_cur,
            rounds=rnd_cur,
            feature_names=feat_cur,
            max_modes=4,
            horizon=12,
            seed=42,
        )
        tg = data["transient_growth"]
        l2 = float(data["terminal_lambda_2"])
        norms = tg["operator_norms"]
        asymp = tg["asymptotic_envelope"]
        assert len(norms) == 13
        assert len(asymp) == 13
        assert abs(norms[0] - 1.0) < 1e-12
        assert abs(asymp[0] - 1.0) < 1e-12

        for k, (n_k, a_k) in enumerate(zip(norms, asymp)):
            assert math.isfinite(n_k)
            assert abs(a_k - (l2 ** k)) < 1e-12
            assert n_k >= a_k - 1e-6

        assert float(tg["peak_amplification_factor"]) >= 1.0 - 1e-6
        assert 0.0 <= float(tg["non_normality_index"]) <= 1.0

    shear_data = extract_multimode_spectrum_data(Z_shear, spk_s, rnd_s, feat_s, horizon=12, seed=42)
    assert float(shear_data["transient_growth"]["peak_amplification_factor"]) > 1.15
    assert float(shear_data["transient_growth"]["non_normality_index"]) > 0.1


def test_render_png_synthetic_and_scotus():
    Z_osc, speakers, rounds, _ = _make_rotational_oscillator(theta_deg=60.0, damping=0.93, T=10)
    proc = _load_sample_processor("scotus_trump_v_us_2024.json")

    with tempfile.TemporaryDirectory() as tmpdir:
        synth_png = os.path.join(tmpdir, "synth_spectrum.png")
        fig_s = render_multimode_spectrum_dashboard(
            source=Z_osc,
            speakers=speakers,
            rounds=rounds,
            output_path=synth_png,
            show=False,
            title="Synthetic Oscillator Spectrum",
        )
        assert fig_s is not None
        _assert_nonblank_png(synth_png)

        scotus_png = os.path.join(tmpdir, "scotus_spectrum.png")
        fig_r = render_multimode_spectrum_dashboard(
            source=proc,
            output_path=scotus_png,
            show=False,
            title="SCOTUS Multi-Mode Spectrum",
        )
        assert fig_r is not None
        _assert_nonblank_png(scotus_png)


def test_edge_cases_two_rounds_and_constant_states():
    Z_two = np.array(
        [
            [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.2, 0.2, 0.8]],
            [[0.7, 0.3, 0.0], [0.3, 0.7, 0.0], [0.3, 0.3, 0.6]],
        ],
        dtype=float,
    )
    data_two = extract_multimode_spectrum_data(
        Z=Z_two,
        speakers=["A", "B", "C"],
        rounds=[1, 2],
        feature_names=["f1", "f2", "f3"],
        max_modes=4,
        horizon=8,
    )
    assert len(data_two["prefix_spectra"]) == 1
    assert data_two["eval_rounds"] == [2]
    assert data_two["prefix_spectra"][0]["magnitudes"][0] is not None
    assert data_two["prefix_spectra"][0]["magnitudes"][1] is None
    tg_two = data_two["transient_growth"]
    for n_k, a_k in zip(tg_two["operator_norms"], tg_two["asymptotic_envelope"]):
        assert n_k >= a_k - 1e-6

    Z_const_same = np.ones((5, 3, 4), dtype=float) * 0.5
    data_same = extract_multimode_spectrum_data(
        Z=Z_const_same,
        speakers=["A", "B", "C"],
        rounds=[1, 2, 3, 4, 5],
        feature_names=["f1", "f2", "f3", "f4"],
    )
    assert float(data_same["terminal_lambda_2"]) == 0.0
    assert data_same["transient_growth"]["operator_norms"][0] == 1.0
    assert all(v == 0.0 for v in data_same["transient_growth"]["operator_norms"][1:])

    Z_const_diff = np.repeat(
        np.array([[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]], dtype=float),
        repeats=5,
        axis=0,
    )
    data_diff = extract_multimode_spectrum_data(
        Z=Z_const_diff,
        speakers=["A", "B", "C"],
        rounds=[1, 2, 3, 4, 5],
        feature_names=["f1", "f2", "f3"],
    )
    assert abs(float(data_diff["terminal_lambda_2"]) - 1.0) < 1e-9
    for n_k, a_k in zip(
        data_diff["transient_growth"]["operator_norms"],
        data_diff["transient_growth"]["asymptotic_envelope"],
    ):
        assert n_k >= a_k - 1e-6

    with tempfile.TemporaryDirectory() as tmpdir:
        for name, Z_edge in [("two", Z_two), ("same", Z_const_same), ("diff", Z_const_diff)]:
            out_path = os.path.join(tmpdir, f"edge_{name}.png")
            render_multimode_spectrum_dashboard(
                source=Z_edge,
                speakers=["A", "B", "C"],
                output_path=out_path,
                show=False,
            )
            _assert_nonblank_png(out_path)

    with pytest.raises(ValueError):
        extract_multimode_spectrum_data(
            Z=np.zeros((1, 3, 4)),
            speakers=["A", "B", "C"],
            rounds=[1],
            feature_names=["f1", "f2", "f3", "f4"],
        )


def test_silent_speaker_carry_forward_and_bias_deflation():
    Z_osc, speakers, rounds, features = _make_rotational_oscillator(
        theta_deg=60.0,
        damping=0.92,
        T=10,
        N=3,
        d=4,
    )
    Z_silent = Z_osc.copy()
    Z_silent[4, 2, :] = 0.0
    Z_silent[7, 1, :] = 0.0

    data = extract_multimode_spectrum_data(
        Z=Z_silent,
        speakers=speakers,
        rounds=rounds,
        feature_names=features,
        max_modes=4,
        horizon=10,
        seed=42,
    )
    assert len(data["prefix_spectra"]) == 9
    assert math.isfinite(float(data["terminal_lambda_2"]))
    bias_eigs = [e for e in data["terminal_eigenvalues"] if e["is_bias"]]
    assert len(bias_eigs) <= 1
    tg = data["transient_growth"]
    for n_k, a_k in zip(tg["operator_norms"], tg["asymptotic_envelope"]):
        assert n_k >= a_k - 1e-6

