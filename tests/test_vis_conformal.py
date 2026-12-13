from __future__ import annotations

import json
import math
import os
import tempfile

import matplotlib.image as mpimg
import numpy as np
import pytest

from klens.cli import main
from klens.spectral import (
    compute_conformal_decision_margin,
    compute_conformal_koopman_certificate,
    compute_conformal_quantile,
)
from klens.stream import LiveTranscriptStreamProcessor
from klens.vis import render_spectral_dashboard
from klens.vis_conformal import (
    extract_conformal_koopman_data,
    render_conformal_koopman_dashboard,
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


def _simulate_nonnormal_consensus_trace(
    rng: np.random.RandomState,
    T: int = 14,
    N: int = 4,
    d: int = 3,
    rho_true: float = 0.80,
    transient_shear: float = 1.6,
) -> np.ndarray:
    A = np.array([[rho_true, transient_shear], [0.0, rho_true]], dtype=float)
    z0 = rng.randn(N, d)
    z0 -= z0.mean(axis=0, keepdims=True)
    v_dir = rng.randn(N, d)
    v_dir -= v_dir.mean(axis=0, keepdims=True)
    v_dir /= max(1e-9, float(np.linalg.norm(v_dir)))

    Z = np.zeros((T, N, d), dtype=float)
    state = np.array([1.0, float(rng.uniform(0.5, 1.5))], dtype=float)
    for t in range(T):
        noise = rng.normal(0.0, 0.015 * (rho_true ** t), size=(N, d))
        Z[t] = state[0] * z0 + state[1] * v_dir + noise
        state = A @ state
    return Z


def test_conformal_quantile_eq4_exactness_and_overflow():
    scores = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0]
    assert compute_conformal_quantile(scores, delta=0.10) == pytest.approx(10.0)
    assert compute_conformal_quantile(scores, delta=0.20) == pytest.approx(9.0)
    assert compute_conformal_quantile(scores, delta=0.50) == pytest.approx(6.0)

    assert math.isinf(compute_conformal_quantile([1.1, 1.4, 1.8], delta=0.10))
    assert math.isinf(compute_conformal_quantile([], delta=0.10))

    with pytest.raises(ValueError):
        compute_conformal_quantile(scores, delta=0.0)
    with pytest.raises(ValueError):
        compute_conformal_quantile(scores, delta=1.0)


def test_split_cp_theorem1_coverage_corollary1_and_remark3_rate_error_absorption():
    rng = np.random.RandomState(2026)
    delta = 0.10
    n_cal = 200
    n_test = 200

    cal_traces = [_simulate_nonnormal_consensus_trace(rng) for _ in range(n_cal)]
    test_traces = [_simulate_nonnormal_consensus_trace(rng) for _ in range(n_test)]

    rho_perturbed = 0.74
    cert = compute_conformal_koopman_certificate(
        test_traces[0],
        calibration_traces=cal_traces,
        delta=delta,
        rho_override=rho_perturbed,
        burn_in=1,
    )
    assert cert["calibration_mode"] == "split_cp"
    assert cert["exchangeable"] is True
    assert cert["n_calibration"] == n_cal
    q_cert = float(cert["q_primary_exact"])
    assert math.isfinite(q_cert) and q_cert > 1.0

    covered_conf = 0
    covered_uncal = 0
    for tr in test_traces:
        mean_tr = tr.mean(axis=1, keepdims=True)
        norms = np.linalg.norm((tr - mean_tr).reshape(tr.shape[0], -1), axis=1)
        ks = np.arange(1, len(norms), dtype=float)
        ratios = norms[1:] / norms[0]
        if np.all(ratios <= q_cert * (rho_perturbed ** ks) + 1e-12):
            covered_conf += 1
        if np.all(ratios <= 1.0 * (rho_perturbed ** ks) + 1e-12):
            covered_uncal += 1

    emp_cov_conf = covered_conf / n_test
    emp_cov_uncal = covered_uncal / n_test
    assert emp_cov_conf >= 0.87
    assert emp_cov_conf > emp_cov_uncal + 0.25

    curves = cert["deadline_curves"]
    t_ck_seq = [int(c["t_conformal_exact"]) for c in curves]
    assert t_ck_seq == sorted(t_ck_seq)
    assert t_ck_seq[-1] > t_ck_seq[0]


def test_theorem2_conformal_decision_robustness_margin():
    true_phi = [0.52, -0.48, 0.31, -0.29, 0.65, -0.60, 0.42, -0.39, 0.18, -0.15]
    pred_phi = [0.50, -0.50, 0.30, -0.30, 0.60, -0.62, 0.40, -0.40, 0.20, -0.16]
    grads = [1.0] * 10

    res = compute_conformal_decision_margin(
        nominal_phi=0.40,
        grad_norm=1.0,
        calibration_true_phi=true_phi,
        calibration_pred_phi=pred_phi,
        calibration_grad_norms=grads,
        delta=0.10,
    )
    assert res["nominal_margin"] == pytest.approx(0.40)
    assert res["q_decision"] == pytest.approx(0.05)
    assert res["certified_margin"] == pytest.approx(0.35)

    res_clipped = compute_conformal_decision_margin(
        nominal_phi=0.02,
        grad_norm=1.0,
        calibration_true_phi=true_phi,
        calibration_pred_phi=pred_phi,
        calibration_grad_norms=grads,
        delta=0.10,
    )
    assert res_clipped["certified_margin"] == 0.0


def test_single_trace_honesty_and_real_corpora_contrast():
    proc_scotus = _load_processor("scotus_trump_v_us_2024.json")
    cert_s = extract_conformal_koopman_data(
        proc_scotus.latest_Z, proc_scotus.latest_speakers, proc_scotus.latest_rounds
    )
    assert cert_s["calibration_mode"] == "rolling_empirical"
    assert cert_s["exchangeable"] is False
    assert cert_s["is_contractive"] is True
    assert cert_s["empirical_coverage_conformal"] >= cert_s["empirical_coverage_uncalibrated"]
    assert len(cert_s["dictionary_sweep"]) >= 6

    d05 = next(d for d in cert_s["deadline_curves"] if abs(float(d["epsilon"]) - 0.05) < 1e-9)
    assert d05["t_uncalibrated"] < d05["t_conformal_plot"] < d05["t_kappa_bound"]

    proc_bush = _load_processor("debate_bush_clinton_perot_1992.json")
    cert_b = extract_conformal_koopman_data(
        proc_bush.latest_Z, proc_bush.latest_speakers, proc_bush.latest_rounds
    )
    assert cert_b["is_contractive"] is False
    assert all(d["t_conformal_plot"] is None for d in cert_b["deadline_curves"])


def test_edge_cases_and_conformal_dashboard_rendering():
    Z_two = np.array([
        [[1.0, 0.0], [0.0, 1.0]],
        [[0.7, 0.3], [0.3, 0.7]],
    ], dtype=float)
    Z_zero = np.ones((4, 3, 3), dtype=float)

    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, Z_case in enumerate([Z_two, Z_zero]):
            out_png = os.path.join(tmpdir, f"edge_{idx}.png")
            fig = render_conformal_koopman_dashboard(Z_case, output_path=out_png, dpi=110)
            assert fig is not None
            assert os.path.exists(out_png) and os.path.getsize(out_png) > 10000

        # Render both contractive (SCOTUS) and non-contractive (Bush 1992) via CLI and API
        scotus_file = os.path.join(SAMPLES_DIR, "scotus_trump_v_us_2024.json")
        out_scotus = os.path.join(tmpdir, "scotus_conformal.png")
        assert main(["plot", scotus_file, "--style", "conformal", "--output", out_scotus]) == 0
        assert os.path.getsize(out_scotus) > 20000
        img_s = mpimg.imread(out_scotus)
        assert float(np.std(img_s[:, :, :3])) > 0.05

        proc_bush = _load_processor("debate_bush_clinton_perot_1992.json")
        out_bush = os.path.join(tmpdir, "bush_conformal.png")
        fig_b = render_spectral_dashboard(proc_bush, style="conformal", output_path=out_bush, dpi=120)
        assert fig_b is not None and len(fig_b.axes) >= 5
        assert os.path.getsize(out_bush) > 20000


def test_phase2_conformal_alerts_and_spurious_mode_warning():
    from klens.alerts import AlertMonitor
    from klens.models import AlertConfig, AlertLevel, SpectralMetrics

    monitor = AlertMonitor(config=AlertConfig(t_cert_limit=80, spurious_kappa_threshold=500.0))

    m_breach = SpectralMetrics(
        round_id=6,
        active_agents_count=6,
        lambda_2_magnitude=0.95,
        certified_deadline_rounds=60,
        conformal_prefactor_q=2.4,
        conformal_deadline_rounds=95,
        conformal_calibration_mode="split_cp",
        eigenvector_condition_number=8.5,
        spurious_mode_warning=False,
    )
    alerts = monitor.evaluate(m_breach)
    codes = [a.code for a in alerts]
    assert "T_CERT_EXCEEDED" not in codes
    assert "CONFORMAL_DEADLINE_BREACH" in codes
    breach_alert = next(a for a in alerts if a.code == "CONFORMAL_DEADLINE_BREACH")
    assert breach_alert.level == AlertLevel.WARNING
    assert "uncalibrated T_cert=60r was within limit" in breach_alert.message

    m_spurious = SpectralMetrics(
        round_id=7,
        active_agents_count=6,
        lambda_2_magnitude=0.992,
        certified_deadline_rounds=370,
        eigenvector_condition_number=1168.0,
        spurious_mode_warning=False,
    )
    alerts_sp = monitor.evaluate(m_spurious)
    assert any(a.code == "SPURIOUS_EIGENVALUE_WARNING" for a in alerts_sp)


def test_phase2_streaming_calibration_dir_and_conformal_csv(capsys):
    import csv
    import shutil
    from klens.exporter import CONFORMAL_COLUMNS
    from klens.stream import load_calibration_traces_from_dir

    with tempfile.TemporaryDirectory() as tmpdir:
        cal_dir = os.path.join(tmpdir, "cal_corpus")
        os.makedirs(cal_dir, exist_ok=True)
        for sample_name in [
            "debate_lincoln_douglas_1858.json",
            "debate_kennedy_nixon_1960.json",
            "debate_baldwin_buckley_1965.json",
            "debate_chomsky_foucault_1971.json",
            "scotus_trump_v_us_2024.json",
        ]:
            shutil.copy(os.path.join(SAMPLES_DIR, sample_name), os.path.join(cal_dir, sample_name))

        target_file = os.path.join(cal_dir, "scotus_trump_v_us_2024.json")
        traces = load_calibration_traces_from_dir(cal_dir, exclude_path=target_file)
        assert len(traces) == 4

        out_csv = os.path.join(tmpdir, "scotus_split_cp.csv")
        out_png = os.path.join(tmpdir, "scotus_split_cp.png")
        rc = main([
            "run",
            target_file,
            "--output",
            out_csv,
            "--calibration-dir",
            cal_dir,
            "--conformal-csv",
            "--style",
            "conformal",
            "--plot",
            out_png,
        ])
        assert rc == 0
        out_text = capsys.readouterr().out
        assert "Conformal Certification (arXiv:2610.28285)" in out_text
        assert "mode=split_cp, n=4" in out_text
        assert os.path.getsize(out_png) > 20000

        with open(out_csv, "r", newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
        assert rows[0] == CONFORMAL_COLUMNS
        assert len(rows) >= 2
        assert rows[-1][11] == "split_cp"
        assert float(rows[-1][9]) > 0.0
        assert float(rows[-1][12]) > 0.0

