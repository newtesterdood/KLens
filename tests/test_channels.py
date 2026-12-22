from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from klens.channels import (
    ChannelAnalysis,
    analyze_k_channels,
    compare_channel_analyses,
    compute_disagreement_dimensionality,
    compute_true_nnls_weights,
)
from klens.cli import main as cli_main
from klens.engine import AnalysisRequest, run_analysis
from klens.render_svg import has_js_runtime, render_lens_svg
from klens.state import InteractionState

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"


def test_disagreement_dimensionality_spread_gate_blocks_consensus_noise() -> None:
    rng = np.random.default_rng(42)
    base = rng.normal(size=(1, 64))
    base = base / np.linalg.norm(base)
    noisy = base + 1e-4 * rng.normal(size=(10, 64))
    noisy = noisy / np.linalg.norm(noisy, axis=1, keepdims=True)

    kd, applicable, rms, var_frac, _ = compute_disagreement_dimensionality(noisy)
    assert applicable is False
    assert kd is None
    assert rms < 0.05
    assert var_frac < 0.005


def test_disagreement_dimensionality_separates_bipolar_vs_orthogonal() -> None:
    d = 32
    e1 = np.zeros(d)
    e1[0] = 1.0
    e2 = np.zeros(d)
    e2[1] = 1.0
    e3 = np.zeros(d)
    e3[2] = 1.0
    e4 = np.zeros(d)
    e4[3] = 1.0

    bipolar = np.vstack([e1, e1, -e1, -e1])
    kd_bi, app_bi, _, _, top3_bi = compute_disagreement_dimensionality(bipolar)
    assert app_bi is True
    assert kd_bi is not None and kd_bi == pytest.approx(1.0, abs=1e-3)
    assert top3_bi[0] == pytest.approx(1.0, abs=1e-3)

    quad = np.vstack([e1, e2, e3, e4])
    kd_q, app_q, _, _, _ = compute_disagreement_dimensionality(quad)
    assert app_q is True
    assert kd_q is not None and kd_q == pytest.approx(3.0, abs=1e-2)


def test_true_nnls_weights_recover_convex_combination() -> None:
    c1 = np.array([1.0, 0.0, 0.0])
    c2 = np.array([0.0, 1.0, 0.0])
    c3 = np.array([0.0, 0.0, 1.0])
    target = 0.7 * c1 + 0.3 * c2
    weights = compute_true_nnls_weights(target, [c1, c2, c3])
    assert sum(weights) == pytest.approx(1.0, abs=1e-3)
    assert weights[0] == pytest.approx(0.7, abs=1e-2)
    assert weights[1] == pytest.approx(0.3, abs=1e-2)
    assert weights[2] == pytest.approx(0.0, abs=1e-2)


def test_analyze_k_channels_detects_swarm_low_rank_collapse_and_bundle_wiring() -> None:
    res = run_analysis(
        AnalysisRequest(
            transcript_path=str(SAMPLES_DIR / "swarm_deliberation_24agents.jsonl"),
            encoder_mode="tfidf",
        )
    )
    ch_bundle = res.bundle["lenses"]["channels"]
    assert ch_bundle["regime"] == "Low-Rank Collapse"
    assert ch_bundle["summary"]["initial_k_star_delta"] > ch_bundle["summary"]["terminal_k_star_delta"] * 2.0
    assert len(ch_bundle["perspectives"]) >= 2
    assert len(ch_bundle["rounds"]) == res.processor.latest_state.num_rounds
    assert "channels" in res.bundle["lens_salience"]
    assert res.bundle["meta"]["summary"]["channel_regime"] == "Low-Rank Collapse"


def test_analyze_k_channels_exclude_speakers_and_comparison_guards() -> None:
    res_a = run_analysis(
        AnalysisRequest(
            transcript_path=str(SAMPLES_DIR / "real_llm_negotiation_gpt4_coop.json"),
            encoder_mode="tfidf",
        )
    )
    res_b = run_analysis(
        AnalysisRequest(
            transcript_path=str(SAMPLES_DIR / "real_llm_negotiation_targeted_adv.json"),
            encoder_mode="tfidf",
        )
    )
    st_a = res_a.processor.latest_state
    ch_full = analyze_k_channels(st_a, records=res_a.processor.transcript_buffer)
    drop_spk = st_a.speakers[0]
    ch_drop = analyze_k_channels(
        st_a,
        records=res_a.processor.transcript_buffer,
        exclude_speakers=[drop_spk],
    )
    assert ch_drop.excluded_speakers == (drop_spk,)
    assert ch_drop.summary["n_speakers"] == ch_full.summary["n_speakers"] - 1

    ch_b = analyze_k_channels(res_b.processor.latest_state, records=res_b.processor.transcript_buffer)
    comp = compare_channel_analyses(ch_full, ch_b, label_a="Coop", label_b="Adv")
    assert comp.encoder_matched is True
    assert comp.cast_matched is False
    assert any("Cast size mismatch" in w for w in comp.warnings)
    assert isinstance(comp.to_dict()["verdict"], str) and comp.verdict

    st_diff_enc = InteractionState.from_raw(
        st_a.Z_raw,
        spoken_mask=st_a.spoken_mask,
        present_mask=st_a.present_mask,
        rounds=st_a.rounds,
        speakers=st_a.speakers,
        feature_names=st_a.feature_names,
        encoder_metadata={"mode": "dense", "backbone": "bge-base"},
    )
    ch_diff_enc = analyze_k_channels(st_diff_enc)
    comp_enc = compare_channel_analyses(ch_full, ch_diff_enc)
    assert comp_enc.encoder_matched is False
    assert any("Encoder mismatch" in w for w in comp_enc.warnings)


def test_dense_mode_uses_ctfidf_perspective_labels() -> None:
    res = run_analysis(
        AnalysisRequest(
            transcript_path=str(SAMPLES_DIR / "fomc_monetary_policy_aug2011.json"),
            encoder_mode="dense",
            backbone="minilm",
        )
    )
    perspectives = res.bundle["lenses"]["channels"]["perspectives"]
    assert len(perspectives) >= 3
    for p in perspectives:
        assert not str(p["label"]).startswith("Perspective ")
        assert len(p["keywords"]) >= 1
        assert len(p["anchor_quote"]) >= 10


@pytest.mark.skipif(not has_js_runtime(), reason="Node/JS runtime required for headless SVG rendering")
def test_channels_svg_broadsheet_and_atomic_panels() -> None:
    res = run_analysis(
        AnalysisRequest(
            transcript_path=str(SAMPLES_DIR / "fomc_monetary_policy_aug2011.json"),
            encoder_mode="tfidf",
        )
    )
    for density, theme in (("dossier", "paper"), ("compact", "dark")):
        svg = render_lens_svg(
            res.bundle,
            "channels",
            width=1200,
            height=1080 if density == "dossier" else 760,
            density=density,
            theme=theme,
        )
        assert svg.lstrip().startswith("<svg")
        assert "NaN" not in svg
        assert "K-Channels Perspective Atlas" in svg

    for panel_id in ("trajectory", "perspectives", "survival", "keystones"):
        panel_svg = render_lens_svg(res.bundle, "channels", panel=panel_id)
        assert panel_svg.lstrip().startswith("<svg")
        assert "NaN" not in panel_svg


def test_cli_compare_and_channels_plot(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    json_out = tmp_path / "compare.json"
    rc = cli_main(
        [
            "compare",
            str(SAMPLES_DIR / "real_llm_negotiation_gpt4_coop.json"),
            str(SAMPLES_DIR / "real_llm_negotiation_targeted_adv.json"),
            "--encoder",
            "tfidf",
            "--json",
            str(json_out),
        ]
    )
    assert rc == 0
    captured = capsys.readouterr().out
    assert "KLens K-Channels A/B Comparison" in captured
    assert "Terminal K*_delta" in captured
    assert json_out.is_file()
    data = json.loads(json_out.read_text(encoding="utf-8"))
    assert "comparison" in data and "run_a" in data and "run_b" in data

    if has_js_runtime():
        svg_out = tmp_path / "fomc_channels.svg"
        rc_plot = cli_main(
            [
                "plot",
                str(SAMPLES_DIR / "fomc_monetary_policy_aug2011.json"),
                "--style",
                "channels",
                "--encoder",
                "tfidf",
                "-o",
                str(svg_out),
            ]
        )
        assert rc_plot == 0
        assert svg_out.is_file()
        assert svg_out.read_text(encoding="utf-8").lstrip().startswith("<svg")
