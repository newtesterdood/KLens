from __future__ import annotations

import numpy as np
import pytest

from klens.encoders import (
    BACKBONE_PRESETS,
    HybridSemanticStanceEncoder,
    OnnxDenseTextEncoder,
    get_backbone_spec,
    list_backbone_presets,
)


class _StubDenseEncoder:
    def __init__(self, Z: np.ndarray):
        self._Z = np.asarray(Z, dtype=float)
        self.is_dense = True

    def encode_grid(self, text_grid, rounds, speakers):
        d = self._Z.shape[2]
        return self._Z.copy(), [f"emb_{j}" for j in range(d)]


class _StubNliScorer:
    def __init__(self, scores_by_text: dict[str, float]):
        self._scores = scores_by_text

    def score_stance_with_confidence(self, texts, hypothesis):
        sc = np.array([self._scores.get(t, 0.0) for t in texts], dtype=float)
        cf = np.full(len(texts), 0.9, dtype=float)
        return sc, cf


def test_hybrid_per_trace_rms_equalizes_leverage_across_cone_widths():
    rounds = [1, 2, 3]
    speakers = ["A", "B", "C", "D"]
    text_grid = {(r, s): f"{s}_r{r}" for r in rounds for s in speakers}
    scores = {
        f"{s}_r{r}": (0.8 if s in {"A", "B"} else -0.8) * (1.0 - 0.1 * r)
        for r in rounds
        for s in speakers
    }

    rng = np.random.RandomState(7)
    base_dir = np.zeros(8, dtype=float)
    base_dir[0] = 1.0
    noise = rng.randn(3, 4, 8)
    Z_wide = noise / np.maximum(np.linalg.norm(noise, axis=2, keepdims=True), 1e-9)
    Z_narrow = base_dir[None, None, :] + 0.18 * noise
    Z_narrow = Z_narrow / np.maximum(np.linalg.norm(Z_narrow, axis=2, keepdims=True), 1e-9)

    enc_wide = HybridSemanticStanceEncoder(
        proposition="Test prop",
        dense_encoder=_StubDenseEncoder(Z_wide),
        nli_scorer=_StubNliScorer(scores),
        stance_calibration="per_trace_rms",
        target_stance_ratio=0.266,
    )
    enc_narrow = HybridSemanticStanceEncoder(
        proposition="Test prop",
        dense_encoder=_StubDenseEncoder(Z_narrow),
        nli_scorer=_StubNliScorer(scores),
        stance_calibration="per_trace_rms",
        target_stance_ratio=0.266,
    )

    Z_hw, _ = enc_wide.encode_grid(text_grid, rounds, speakers)
    Z_hn, _ = enc_narrow.encode_grid(text_grid, rounds, speakers)

    assert Z_hw.shape == (3, 4, 9)
    assert Z_hn.shape == (3, 4, 9)
    assert enc_wide.latest_dense_rms > enc_narrow.latest_dense_rms * 1.8
    assert enc_wide.latest_achieved_stance_ratio == pytest.approx(0.266, abs=1e-3)
    assert enc_narrow.latest_achieved_stance_ratio == pytest.approx(0.266, abs=1e-3)
    assert enc_narrow.latest_effective_stance_scale < enc_wide.latest_effective_stance_scale


def test_hybrid_fixed_calibration_preserves_legacy_scale_and_validates_mode():
    rounds = [1, 2]
    speakers = ["A", "B"]
    text_grid = {(r, s): f"{s}_{r}" for r in rounds for s in speakers}
    Z = np.array(
        [[[1.0, 0.0], [0.0, 1.0]], [[0.8, 0.2], [0.2, 0.8]]],
        dtype=float,
    )
    scores = {"A_1": 0.6, "B_1": -0.6, "A_2": 0.4, "B_2": -0.4}

    enc_fixed = HybridSemanticStanceEncoder(
        proposition="Legacy prop",
        stance_weight=0.75,
        dense_encoder=_StubDenseEncoder(Z),
        nli_scorer=_StubNliScorer(scores),
        stance_calibration="fixed",
    )
    Z_h, _ = enc_fixed.encode_grid(text_grid, rounds, speakers)
    assert enc_fixed.latest_effective_stance_scale == pytest.approx(0.75)
    assert Z_h[0, 0, -1] == pytest.approx(0.75 * 0.6)

    with pytest.raises(ValueError):
        HybridSemanticStanceEncoder(stance_calibration="unknown")


def test_hybrid_per_trace_rms_damps_flat_stance_via_floor():
    rounds = [1, 2]
    speakers = ["A", "B", "C"]
    text_grid = {(r, s): f"{s}_{r}" for r in rounds for s in speakers}
    Z = np.array(
        [
            [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
            [[0.9, 0.1, 0.0], [0.1, 0.9, 0.0], [0.0, 0.1, 0.9]],
        ],
        dtype=float,
    )
    flat_scores = {f"{s}_{r}": 0.002 * (idx % 2) for idx, (r, s) in enumerate(text_grid)}
    enc = HybridSemanticStanceEncoder(
        proposition="Flat prop",
        dense_encoder=_StubDenseEncoder(Z),
        nli_scorer=_StubNliScorer(flat_scores),
        stance_calibration="per_trace_rms",
        target_stance_ratio=0.266,
        stance_std_floor=0.05,
        max_stance_scale=2.5,
    )
    enc.encode_grid(text_grid, rounds, speakers)
    assert enc.latest_effective_stance_scale <= 2.5
    assert enc.latest_achieved_stance_ratio < 0.05


def test_backbone_presets_pooling_prefix_fp32_and_reference_mean():
    presets = list_backbone_presets()
    assert presets == ("minilm", "bge-base", "e5-base", "gte-modernbert", "me5-base", "pm-mpnet", "pm-minilm")
    assert get_backbone_spec("bge_base").pooling == "cls"
    assert get_backbone_spec("e5-base").prefix == "passage: "
    assert get_backbone_spec("gte-modernbert").pad_id == 50283

    enc_fp32 = OnnxDenseTextEncoder(backbone="bge-base", precision="fp32")
    assert enc_fp32.onnx_file == "onnx/model.onnx"
    assert enc_fp32.pooling == "cls"

    enc_int8 = OnnxDenseTextEncoder(backbone="e5-base", precision="int8")
    assert enc_int8.onnx_file == "onnx/model_quantized.onnx"
    assert enc_int8.prefix == "passage: "

    # Verify CLS vs. mean pooling behavior
    hidden = np.array([[[10.0, 0.0], [0.0, 2.0], [0.0, 4.0]]], dtype=np.float32)
    mask = np.array([[1, 1, 0]], dtype=np.int64)
    assert np.allclose(enc_fp32._pool_hidden(hidden, mask), [[10.0, 0.0]])
    assert np.allclose(enc_int8._pool_hidden(hidden, mask), [[5.0, 1.0]])

    # Verify out-of-trace reference_mean centering + shape validation
    ref_mu = np.array([0.8, 0.0], dtype=np.float32)
    enc_ref = OnnxDenseTextEncoder(backbone="minilm", reference_mean=ref_mu)
    vecs = np.array([[0.9, 0.1], [0.9, -0.1]], dtype=np.float32)
    centered = enc_ref._postprocess_vectors(vecs)
    assert np.allclose(np.linalg.norm(centered, axis=1), 1.0)
    assert float(np.dot(centered[0], centered[1])) < float(np.dot(vecs[0], vecs[1]) / (np.linalg.norm(vecs[0]) * np.linalg.norm(vecs[1])))

    with pytest.raises(ValueError):
        OnnxDenseTextEncoder(backbone="unknown-model")
    with pytest.raises(ValueError):
        OnnxDenseTextEncoder(precision="fp16")
