from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Protocol, Sequence, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


@dataclass(frozen=True)
class DenseBackboneSpec:
    name: str
    repo_id: str
    dim: int
    pooling: str
    pad_id: int = 0
    pad_token: str = "[PAD]"
    prefix: str = ""
    int8_file: str = "onnx/model_quantized.onnx"
    fp32_file: str = "onnx/model.onnx"
    multilingual: bool = False
    description: str = ""


BACKBONE_PRESETS: Dict[str, DenseBackboneSpec] = {
    "minilm": DenseBackboneSpec(
        name="minilm",
        repo_id="Xenova/all-MiniLM-L6-v2",
        dim=384,
        pooling="mean",
        pad_id=0,
        pad_token="[PAD]",
        prefix="",
        multilingual=False,
        description="Default fast CPU English backbone (384d, mean pooling, most isotropic raw cone)",
    ),
    "bge-base": DenseBackboneSpec(
        name="bge-base",
        repo_id="Xenova/bge-base-en-v1.5",
        dim=768,
        pooling="cls",
        pad_id=0,
        pad_token="[PAD]",
        prefix="",
        multilingual=False,
        description="High-accuracy English preset for negotiation & cross-backbone verification (768d, CLS pooling)",
    ),
    "e5-base": DenseBackboneSpec(
        name="e5-base",
        repo_id="Xenova/e5-base-v2",
        dim=768,
        pooling="mean",
        pad_id=0,
        pad_token="[PAD]",
        prefix="passage: ",
        multilingual=False,
        description="Asymmetric English passage backbone (768d, mean pooling, 'passage: ' prefix; narrow raw cone)",
    ),
    "gte-modernbert": DenseBackboneSpec(
        name="gte-modernbert",
        repo_id="Alibaba-NLP/gte-modernbert-base",
        dim=768,
        pooling="cls",
        pad_id=50283,
        pad_token="[PAD]",
        prefix="",
        multilingual=False,
        description="Long-context English ModernBERT backbone (768d, CLS pooling, pad_id=50283)",
    ),
    "me5-base": DenseBackboneSpec(
        name="me5-base",
        repo_id="Xenova/multilingual-e5-base",
        dim=768,
        pooling="mean",
        pad_id=1,
        pad_token="<pad>",
        prefix="passage: ",
        int8_file="onnx/model_int8.onnx",
        multilingual=True,
        description="Multilingual XLM-R backbone (768d); top cross-lingual RDM Mantel invariance and near-zero CJK penalty",
    ),
    "pm-mpnet": DenseBackboneSpec(
        name="pm-mpnet",
        repo_id="Xenova/paraphrase-multilingual-mpnet-base-v2",
        dim=768,
        pooling="mean",
        pad_id=1,
        pad_token="<pad>",
        prefix="",
        int8_file="onnx/model_int8.onnx",
        multilingual=True,
        description="Multilingual paraphrase MPNet backbone (768d); top centered directional step alignment and K* recovery",
    ),
    "pm-minilm": DenseBackboneSpec(
        name="pm-minilm",
        repo_id="Xenova/paraphrase-multilingual-MiniLM-L12-v2",
        dim=384,
        pooling="mean",
        pad_id=1,
        pad_token="<pad>",
        prefix="",
        int8_file="onnx/model_int8.onnx",
        multilingual=True,
        description="Fast multilingual MiniLM-L12 backbone (384d, mean pooling)",
    ),
}


def get_backbone_spec(name: str) -> DenseBackboneSpec:
    key = name.strip().lower().replace("_", "-")
    if key not in BACKBONE_PRESETS:
        raise ValueError(
            f"Unknown dense backbone preset {name!r}. Available: {sorted(BACKBONE_PRESETS.keys())}"
        )
    return BACKBONE_PRESETS[key]


def list_backbone_presets() -> Tuple[str, ...]:
    return tuple(BACKBONE_PRESETS.keys())


class TextEncoder(Protocol):
    def encode_grid(
        self,
        text_grid: Dict[Tuple[int, str], str],
        rounds: Sequence[int],
        speakers: Sequence[str],
    ) -> Tuple[np.ndarray, List[str]]:
        ...


class TfidfTextEncoder:
    def __init__(self, max_features: int = 30, stop_words: str = "english"):
        self.max_features = max_features
        self.stop_words = stop_words
        self.vectorizer: TfidfVectorizer | None = None

    def encode_grid(
        self,
        text_grid: Dict[Tuple[int, str], str],
        rounds: Sequence[int],
        speakers: Sequence[str],
    ) -> Tuple[np.ndarray, List[str]]:
        T = len(rounds)
        N = len(speakers)

        all_texts = [text_grid.get((r, s), "").strip() for r in rounds for s in speakers]
        non_empty = [t for t in all_texts if t]
        if not non_empty:
            return np.zeros((T, N, 1)), ["none"]

        self.vectorizer = TfidfVectorizer(
            max_features=self.max_features,
            stop_words=self.stop_words,
        )
        self.vectorizer.fit(non_empty)
        feature_names = list(self.vectorizer.get_feature_names_out())
        d = len(feature_names)
        if d == 0:
            return np.zeros((T, N, 1)), ["empty"]

        Z = np.zeros((T, N, d))
        for t_idx, r in enumerate(rounds):
            for s_idx, s in enumerate(speakers):
                txt = text_grid.get((r, s), "").strip()
                if txt:
                    Z[t_idx, s_idx, :] = self.vectorizer.transform([txt]).toarray()

        return Z, feature_names


def _require_semantic_deps():
    try:
        import onnxruntime as ort
        from tokenizers import Tokenizer
        from huggingface_hub import hf_hub_download
        return ort, Tokenizer, hf_hub_download
    except ImportError as e:
        raise ImportError(
            "Semantic ONNX encoders require optional dependencies. "
            "Install via: pip install 'klens[semantic]'"
        ) from e


def _has_local_onnx_artifacts(
    hf_hub_download,
    repo_id: str,
    onnx_file: str,
    *,
    need_config: bool = False,
) -> bool:
    try:
        hf_hub_download(repo_id=repo_id, filename="tokenizer.json", local_files_only=True)
        if need_config:
            hf_hub_download(repo_id=repo_id, filename="config.json", local_files_only=True)
        try:
            hf_hub_download(repo_id=repo_id, filename=onnx_file, local_files_only=True)
        except Exception:
            hf_hub_download(repo_id=repo_id, filename="onnx/model.onnx", local_files_only=True)
        return True
    except Exception:
        return False


def resolve_default_encoder_mode(
    preferred: str = "hybrid",
    backbone: str = "minilm",
    precision: str = "int8",
) -> str:
    if preferred not in {"hybrid", "dense"}:
        return preferred
    try:
        _, _, hf_hub_download = _require_semantic_deps()
        spec = get_backbone_spec(backbone)
    except (ImportError, ValueError):
        return "tfidf"

    dense_file = spec.fp32_file if precision == "fp32" else spec.int8_file
    if not _has_local_onnx_artifacts(hf_hub_download, spec.repo_id, dense_file):
        return "tfidf"
    if preferred == "dense":
        return "dense"
    if _has_local_onnx_artifacts(
        hf_hub_download,
        "Xenova/nli-deberta-v3-xsmall",
        "onnx/model_quantized.onnx",
        need_config=True,
    ):
        return "hybrid"
    return "dense"


def _configure_tokenizer(tok, *, max_length: int, pad_id: int, pad_token: str):
    if hasattr(tok, "enable_truncation"):
        tok.enable_truncation(max_length=max_length)
        tok.enable_padding(pad_id=pad_id, pad_token=pad_token)
        return tok
    from tokenizers import Padding, Truncation

    tok.truncation = Truncation(max_length=max_length)
    tok.padding = Padding(pad_id=pad_id, pad_token=pad_token)
    return tok.compile() if hasattr(tok, "compile") else tok


def _create_onnx_session(ort, model_path: str, intra_threads: Optional[int] = None):
    opts = ort.SessionOptions()
    opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    if intra_threads is not None:
        opts.intra_op_num_threads = int(intra_threads)
    else:
        cpu_cnt = os.cpu_count() or 4
        opts.intra_op_num_threads = min(8, max(2, cpu_cnt // 2))
    opts.inter_op_num_threads = 1
    return ort.InferenceSession(model_path, sess_options=opts, providers=["CPUExecutionProvider"])


class OnnxDenseTextEncoder:
    def __init__(
        self,
        repo_id: Optional[str] = None,
        onnx_file: Optional[str] = None,
        max_length: int = 256,
        batch_size: int = 32,
        intra_threads: Optional[int] = None,
        backbone: Optional[str] = None,
        precision: str = "int8",
        pooling: Optional[str] = None,
        pad_id: Optional[int] = None,
        pad_token: Optional[str] = None,
        prefix: Optional[str] = None,
        reference_mean: Optional[np.ndarray] = None,
    ):
        if precision not in {"int8", "fp32"}:
            raise ValueError(f"precision must be 'int8' or 'fp32', got {precision!r}")
        spec = get_backbone_spec(backbone) if backbone is not None else (
            BACKBONE_PRESETS["minilm"] if repo_id is None else None
        )
        self.backbone_name = spec.name if spec is not None else (backbone or "custom")
        self.repo_id = repo_id if repo_id is not None else (spec.repo_id if spec is not None else "Xenova/all-MiniLM-L6-v2")
        self.precision = precision
        if onnx_file is not None:
            self.onnx_file = onnx_file
        elif spec is not None:
            self.onnx_file = spec.fp32_file if precision == "fp32" else spec.int8_file
        else:
            self.onnx_file = "onnx/model.onnx" if precision == "fp32" else "onnx/model_quantized.onnx"

        resolved_pooling = pooling if pooling is not None else (spec.pooling if spec is not None else None)
        if resolved_pooling is not None and resolved_pooling not in {"mean", "cls"}:
            raise ValueError(f"pooling must be 'mean' or 'cls', got {resolved_pooling!r}")
        self.pooling = resolved_pooling
        self.pad_id = pad_id if pad_id is not None else (spec.pad_id if spec is not None else None)
        self.pad_token = pad_token if pad_token is not None else (spec.pad_token if spec is not None else "[PAD]")
        self.prefix = prefix if prefix is not None else (spec.prefix if spec is not None else "")
        self.expected_dim = spec.dim if spec is not None else 384
        self.reference_mean = (
            np.asarray(reference_mean, dtype=np.float32) if reference_mean is not None else None
        )
        self.max_length = max_length
        self.batch_size = batch_size
        self.intra_threads = intra_threads
        self.is_dense = True
        self.vectorizer = None
        self._session = None
        self._tokenizer = None
        self._input_names: List[str] = []
        self._cache: Dict[str, np.ndarray] = {}

    def _detect_config_defaults(self, hf_hub_download) -> None:
        if self.pad_id is None:
            try:
                cfg_path = hf_hub_download(repo_id=self.repo_id, filename="config.json")
                with open(cfg_path, "r", encoding="utf-8") as fh:
                    cfg = json.load(fh)
                self.pad_id = int(cfg.get("pad_token_id", 0))
            except Exception:
                self.pad_id = 0
        if self.pooling is None:
            try:
                pool_path = hf_hub_download(repo_id=self.repo_id, filename="1_Pooling/config.json")
                with open(pool_path, "r", encoding="utf-8") as fh:
                    pcfg = json.load(fh)
                self.pooling = "cls" if bool(pcfg.get("pooling_mode_cls_token", False)) else "mean"
            except Exception:
                self.pooling = "mean"

    def _ensure_loaded(self) -> None:
        if self._session is not None:
            return
        ort, Tokenizer, hf_hub_download = _require_semantic_deps()
        self._detect_config_defaults(hf_hub_download)
        tok_path = hf_hub_download(repo_id=self.repo_id, filename="tokenizer.json")
        try:
            model_path = hf_hub_download(repo_id=self.repo_id, filename=self.onnx_file)
        except Exception:
            model_path = hf_hub_download(repo_id=self.repo_id, filename="onnx/model.onnx")

        tok = _configure_tokenizer(
            Tokenizer.from_file(tok_path),
            max_length=self.max_length,
            pad_id=int(self.pad_id or 0),
            pad_token=self.pad_token,
        )
        self._tokenizer = tok
        self._session = _create_onnx_session(ort, model_path, intra_threads=self.intra_threads)
        self._input_names = [inp.name for inp in self._session.get_inputs()]

    def _pool_hidden(self, hidden: np.ndarray, mask: np.ndarray) -> np.ndarray:
        if self.pooling == "cls":
            return hidden[:, 0, :]
        mask_f = mask[:, :, np.newaxis].astype(np.float32)
        return (hidden * mask_f).sum(axis=1) / np.maximum(mask_f.sum(axis=1), 1e-9)

    def _postprocess_vectors(self, pooled: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        unit = pooled / np.maximum(norms, 1e-9)
        if self.reference_mean is not None:
            if self.reference_mean.shape != (unit.shape[1],):
                raise ValueError(
                    f"reference_mean shape {self.reference_mean.shape} does not match embedding dim {unit.shape[1]}."
                )
            shifted = unit - self.reference_mean[np.newaxis, :]
            s_norms = np.linalg.norm(shifted, axis=1, keepdims=True)
            unit = shifted / np.maximum(s_norms, 1e-9)
        return unit

    def encode_texts(self, texts: Sequence[str]) -> np.ndarray:
        self._ensure_loaded()
        cleaned = [" ".join(str(t).split()) for t in texts]
        missing = [t for t in dict.fromkeys(cleaned) if t and t not in self._cache]

        for start in range(0, len(missing), self.batch_size):
            batch = missing[start : start + self.batch_size]
            prefixed = [f"{self.prefix}{t}" for t in batch] if self.prefix else batch
            encs = self._tokenizer.encode_batch(prefixed)
            ids = np.array([e.ids for e in encs], dtype=np.int64)
            mask = np.array([e.attention_mask for e in encs], dtype=np.int64)
            feed: Dict[str, np.ndarray] = {
                "input_ids": ids,
                "attention_mask": mask,
            }
            if "token_type_ids" in self._input_names:
                feed["token_type_ids"] = np.array([e.type_ids for e in encs], dtype=np.int64)

            outputs = self._session.run(None, feed)
            hidden = outputs[0].astype(np.float32)
            pooled = self._pool_hidden(hidden, mask)
            unit = self._postprocess_vectors(pooled)
            for txt, vec in zip(batch, unit):
                self._cache[txt] = vec

        dim = len(next(iter(self._cache.values()))) if self._cache else self.expected_dim
        out = np.zeros((len(cleaned), dim), dtype=float)
        for idx, txt in enumerate(cleaned):
            if txt and txt in self._cache:
                out[idx] = self._cache[txt]
        return out

    def encode_grid(
        self,
        text_grid: Dict[Tuple[int, str], str],
        rounds: Sequence[int],
        speakers: Sequence[str],
    ) -> Tuple[np.ndarray, List[str]]:
        T = len(rounds)
        N = len(speakers)
        flat_texts = [text_grid.get((r, s), "").strip() for r in rounds for s in speakers]
        if not any(flat_texts):
            return np.zeros((T, N, 1), dtype=float), ["none"]

        mat = self.encode_texts(flat_texts)
        d = mat.shape[1]
        Z = mat.reshape(T, N, d)
        feature_names = [f"emb_{j}" for j in range(d)]
        return Z, feature_names


class OnnxNliStanceScorer:
    def __init__(
        self,
        repo_id: str = "Xenova/nli-deberta-v3-xsmall",
        onnx_file: str = "onnx/model_quantized.onnx",
        max_length: int = 256,
        batch_size: int = 32,
        intra_threads: Optional[int] = None,
    ):
        self.repo_id = repo_id
        self.onnx_file = onnx_file
        self.max_length = max_length
        self.batch_size = batch_size
        self.intra_threads = intra_threads
        self._session = None
        self._tokenizer = None
        self._input_names: List[str] = []
        self._entail_idx: int = 1
        self._contra_idx: int = 0
        self._neutral_idx: int = 2
        self._cache: Dict[Tuple[str, str], np.ndarray] = {}

    def _ensure_loaded(self) -> None:
        if self._session is not None:
            return
        ort, Tokenizer, hf_hub_download = _require_semantic_deps()
        tok_path = hf_hub_download(repo_id=self.repo_id, filename="tokenizer.json")
        cfg_path = hf_hub_download(repo_id=self.repo_id, filename="config.json")
        try:
            model_path = hf_hub_download(repo_id=self.repo_id, filename=self.onnx_file)
        except Exception:
            model_path = hf_hub_download(repo_id=self.repo_id, filename="onnx/model.onnx")

        with open(cfg_path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        id2label = cfg.get("id2label", {"0": "contradiction", "1": "entailment", "2": "neutral"})
        for k_str, lbl in id2label.items():
            lbl_l = str(lbl).lower()
            idx = int(k_str)
            if "entail" in lbl_l:
                self._entail_idx = idx
            elif "contra" in lbl_l:
                self._contra_idx = idx
            elif "neutr" in lbl_l:
                self._neutral_idx = idx

        tok = _configure_tokenizer(
            Tokenizer.from_file(tok_path),
            max_length=self.max_length,
            pad_id=0,
            pad_token="[PAD]",
        )
        self._tokenizer = tok
        self._session = _create_onnx_session(ort, model_path, intra_threads=self.intra_threads)
        self._input_names = [inp.name for inp in self._session.get_inputs()]

    def score_pairs(self, premises: Sequence[str], hypotheses: Sequence[str]) -> np.ndarray:
        self._ensure_loaded()
        pairs = [(" ".join(str(p).split()), " ".join(str(h).split())) for p, h in zip(premises, hypotheses)]
        missing = [pr for pr in dict.fromkeys(pairs) if pr[0] and pr[1] and pr not in self._cache]

        for start in range(0, len(missing), self.batch_size):
            batch = missing[start : start + self.batch_size]
            encs = self._tokenizer.encode_batch(batch)
            ids = np.array([e.ids for e in encs], dtype=np.int64)
            mask = np.array([e.attention_mask for e in encs], dtype=np.int64)
            feed: Dict[str, np.ndarray] = {
                "input_ids": ids,
                "attention_mask": mask,
            }
            if "token_type_ids" in self._input_names:
                feed["token_type_ids"] = np.array([e.type_ids for e in encs], dtype=np.int64)

            logits = self._session.run(None, feed)[0].astype(np.float64)
            shifted = logits - np.max(logits, axis=1, keepdims=True)
            probs = np.exp(shifted)
            probs /= np.maximum(np.sum(probs, axis=1, keepdims=True), 1e-12)
            for pr, vec in zip(batch, probs):
                self._cache[pr] = np.array(
                    [vec[self._contra_idx], vec[self._entail_idx], vec[self._neutral_idx]],
                    dtype=float,
                )

        out = np.zeros((len(pairs), 3), dtype=float)
        out[:, 2] = 1.0
        for idx, pr in enumerate(pairs):
            if pr in self._cache:
                out[idx] = self._cache[pr]
        return out

    def score_stance_with_confidence(
        self, texts: Sequence[str], hypothesis: str
    ) -> Tuple[np.ndarray, np.ndarray]:
        probs = self.score_pairs(texts, [hypothesis] * len(texts))
        stance = np.clip(probs[:, 1] - probs[:, 0], -1.0, 1.0)
        conf = np.clip(probs[:, 1] + probs[:, 0], 0.0, 1.0)
        return stance, conf

    def score_stance(self, texts: Sequence[str], hypothesis: str) -> np.ndarray:
        stance, _ = self.score_stance_with_confidence(texts, hypothesis)
        return stance


class HybridSemanticStanceEncoder:
    def __init__(
        self,
        proposition: Optional[str] = None,
        stance_weight: float = 0.75,
        dense_encoder: Optional[OnnxDenseTextEncoder] = None,
        nli_scorer: Optional[OnnxNliStanceScorer] = None,
        intra_threads: Optional[int] = None,
        stance_calibration: str = "per_trace_rms",
        target_stance_ratio: float = 0.266,
        stance_std_floor: float = 0.05,
        max_stance_scale: float = 2.5,
        backbone: Optional[str] = None,
        precision: str = "int8",
        reference_mean: Optional[np.ndarray] = None,
    ):
        if stance_calibration not in {"per_trace_rms", "fixed"}:
            raise ValueError(
                f"stance_calibration must be 'per_trace_rms' or 'fixed', got {stance_calibration!r}"
            )
        self.proposition = proposition
        self.stance_weight = float(stance_weight)
        self.stance_calibration = stance_calibration
        self.target_stance_ratio = float(target_stance_ratio)
        self.stance_std_floor = float(stance_std_floor)
        self.max_stance_scale = float(max_stance_scale)
        self.dense_encoder = dense_encoder or OnnxDenseTextEncoder(
            backbone=backbone,
            precision=precision,
            reference_mean=reference_mean,
            intra_threads=intra_threads,
        )
        self.nli_scorer = nli_scorer or OnnxNliStanceScorer(intra_threads=intra_threads)
        self.is_dense = True
        self.vectorizer = None
        self.latest_stance_matrix: Optional[np.ndarray] = None
        self.latest_stance_confidence: Optional[np.ndarray] = None
        self.latest_dense_Z: Optional[np.ndarray] = None
        self.latest_anchors: Optional[Tuple[str, ...]] = None
        self.latest_effective_stance_scale: float = float(stance_weight)
        self.latest_dense_rms: float = 0.0
        self.latest_stance_std: float = 0.0
        self.latest_achieved_stance_ratio: float = 0.0

    def _select_opposing_anchors(
        self,
        Z_dense: np.ndarray,
        text_grid: Dict[Tuple[int, str], str],
        rounds: Sequence[int],
        speakers: Sequence[str],
    ) -> Tuple[str, Optional[str]]:
        r0 = rounds[0]
        r0_texts: List[Tuple[int, str]] = []
        for s_idx, spk in enumerate(speakers):
            txt = " ".join(text_grid.get((r0, spk), "").split())
            if txt:
                r0_texts.append((s_idx, txt[:320]))

        if len(r0_texts) == 0:
            for r in rounds:
                for s_idx, spk in enumerate(speakers):
                    txt = " ".join(text_grid.get((r, spk), "").split())
                    if txt:
                        r0_texts.append((s_idx, txt[:320]))
                if r0_texts:
                    break

        if not r0_texts:
            return "", None
        if len(r0_texts) == 1:
            return r0_texts[0][1], None

        vecs = np.array([Z_dense[0, idx] for idx, _ in r0_texts], dtype=float)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        unit = vecs / np.maximum(norms, 1e-9)
        sim = unit @ unit.T
        np.fill_diagonal(sim, 2.0)
        flat_min = int(np.argmin(sim))
        i_min, j_min = divmod(flat_min, len(r0_texts))
        if i_min > j_min:
            i_min, j_min = j_min, i_min
        return r0_texts[i_min][1], r0_texts[j_min][1]

    def encode_grid(
        self,
        text_grid: Dict[Tuple[int, str], str],
        rounds: Sequence[int],
        speakers: Sequence[str],
    ) -> Tuple[np.ndarray, List[str]]:
        Z_dense, dense_names = self.dense_encoder.encode_grid(text_grid, rounds, speakers)
        T, N, _ = Z_dense.shape
        if dense_names == ["none"]:
            self.latest_stance_matrix = np.zeros((T, N), dtype=float)
            self.latest_stance_confidence = np.zeros((T, N), dtype=float)
            self.latest_dense_Z = Z_dense
            return Z_dense, dense_names

        flat_texts = [" ".join(text_grid.get((r, s), "").split()) for r in rounds for s in speakers]
        active_indices = [idx for idx, txt in enumerate(flat_texts) if txt]
        active_texts = [flat_texts[idx] for idx in active_indices]

        stance_flat = np.zeros(T * N, dtype=float)
        conf_flat = np.zeros(T * N, dtype=float)
        if active_texts:
            if self.proposition and self.proposition.strip():
                hyp = self.proposition.strip()
                self.latest_anchors = (hyp,)
                scores, confs = self.nli_scorer.score_stance_with_confidence(active_texts, hyp)
            else:
                anc_pos, anc_neg = self._select_opposing_anchors(Z_dense, text_grid, rounds, speakers)
                if anc_pos and anc_neg:
                    self.latest_anchors = (anc_pos, anc_neg)
                    s_pos, c_pos = self.nli_scorer.score_stance_with_confidence(active_texts, anc_pos)
                    s_neg, c_neg = self.nli_scorer.score_stance_with_confidence(active_texts, anc_neg)
                    scores = 0.5 * (s_pos - s_neg)
                    confs = np.maximum(c_pos, c_neg)
                elif anc_pos:
                    self.latest_anchors = (anc_pos,)
                    scores, confs = self.nli_scorer.score_stance_with_confidence(active_texts, anc_pos)
                else:
                    self.latest_anchors = None
                    scores = np.zeros(len(active_texts), dtype=float)
                    confs = np.zeros(len(active_texts), dtype=float)

            for idx, sc, cf in zip(active_indices, scores, confs):
                stance_flat[idx] = float(np.clip(sc, -1.0, 1.0))
                conf_flat[idx] = float(np.clip(cf, 0.0, 1.0))

        stance_mat = stance_flat.reshape(T, N)
        conf_mat = conf_flat.reshape(T, N)
        self.latest_stance_matrix = stance_mat
        self.latest_stance_confidence = conf_mat
        self.latest_dense_Z = Z_dense

        spoken_mask = np.array(
            [[bool(text_grid.get((r, s), "").strip()) for s in speakers] for r in rounds],
            dtype=bool,
        )
        vecs_sp = Z_dense[spoken_mask]
        if len(vecs_sp) >= 2:
            c_sp = vecs_sp.mean(axis=0, keepdims=True)
            dense_rms = float(np.sqrt(np.mean(np.sum((vecs_sp - c_sp) ** 2, axis=1))))
            stance_std = float(np.std(stance_mat[spoken_mask]))
        else:
            dense_rms = 0.0
            stance_std = 0.0

        if self.stance_calibration == "per_trace_rms" and dense_rms > 1e-9:
            weight_mult = self.stance_weight / 0.75
            if stance_std > 1e-6 and weight_mult > 0.0:
                raw_scale = (self.target_stance_ratio * weight_mult * dense_rms) / max(
                    stance_std, self.stance_std_floor
                )
                eff_scale = float(min(self.max_stance_scale, raw_scale))
            else:
                eff_scale = 0.0
        else:
            eff_scale = self.stance_weight

        self.latest_dense_rms = dense_rms
        self.latest_stance_std = stance_std
        self.latest_effective_stance_scale = eff_scale
        self.latest_achieved_stance_ratio = (
            float(eff_scale * stance_std / dense_rms) if dense_rms > 1e-9 else 0.0
        )

        stance_col = np.where(spoken_mask, eff_scale * stance_mat, 0.0)[:, :, np.newaxis]
        Z_hybrid = np.concatenate([Z_dense, stance_col], axis=2)
        feature_names = list(dense_names) + ["__stance_polarity__"]
        return Z_hybrid, feature_names
