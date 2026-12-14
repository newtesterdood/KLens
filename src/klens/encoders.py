from __future__ import annotations

import json
import os
from typing import Dict, List, Optional, Protocol, Sequence, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer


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
        repo_id: str = "Xenova/all-MiniLM-L6-v2",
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
        self.is_dense = True
        self.vectorizer = None
        self._session = None
        self._tokenizer = None
        self._input_names: List[str] = []
        self._cache: Dict[str, np.ndarray] = {}

    def _ensure_loaded(self) -> None:
        if self._session is not None:
            return
        ort, Tokenizer, hf_hub_download = _require_semantic_deps()
        tok_path = hf_hub_download(repo_id=self.repo_id, filename="tokenizer.json")
        try:
            model_path = hf_hub_download(repo_id=self.repo_id, filename=self.onnx_file)
        except Exception:
            model_path = hf_hub_download(repo_id=self.repo_id, filename="onnx/model.onnx")

        tok = Tokenizer.from_file(tok_path)
        tok.enable_truncation(max_length=self.max_length)
        tok.enable_padding(pad_id=0, pad_token="[PAD]")
        self._tokenizer = tok
        self._session = _create_onnx_session(ort, model_path, intra_threads=self.intra_threads)
        self._input_names = [inp.name for inp in self._session.get_inputs()]

    def encode_texts(self, texts: Sequence[str]) -> np.ndarray:
        self._ensure_loaded()
        cleaned = [" ".join(str(t).split()) for t in texts]
        missing = [t for t in dict.fromkeys(cleaned) if t and t not in self._cache]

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

            outputs = self._session.run(None, feed)
            hidden = outputs[0].astype(np.float32)
            mask_f = mask[:, :, np.newaxis].astype(np.float32)
            pooled = (hidden * mask_f).sum(axis=1) / np.maximum(mask_f.sum(axis=1), 1e-9)
            norms = np.linalg.norm(pooled, axis=1, keepdims=True)
            unit = pooled / np.maximum(norms, 1e-9)
            for txt, vec in zip(batch, unit):
                self._cache[txt] = vec

        dim = len(next(iter(self._cache.values()))) if self._cache else 384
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

        tok = Tokenizer.from_file(tok_path)
        tok.enable_truncation(max_length=self.max_length)
        tok.enable_padding(pad_id=0, pad_token="[PAD]")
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
    ):
        self.proposition = proposition
        self.stance_weight = float(stance_weight)
        self.dense_encoder = dense_encoder or OnnxDenseTextEncoder(intra_threads=intra_threads)
        self.nli_scorer = nli_scorer or OnnxNliStanceScorer(intra_threads=intra_threads)
        self.is_dense = True
        self.vectorizer = None
        self.latest_stance_matrix: Optional[np.ndarray] = None
        self.latest_stance_confidence: Optional[np.ndarray] = None
        self.latest_dense_Z: Optional[np.ndarray] = None
        self.latest_anchors: Optional[Tuple[str, ...]] = None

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

        stance_col = (self.stance_weight * stance_mat)[:, :, np.newaxis]
        Z_hybrid = np.concatenate([Z_dense, stance_col], axis=2)
        feature_names = list(dense_names) + ["__stance_polarity__"]
        return Z_hybrid, feature_names
