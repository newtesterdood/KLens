# Multi-Backbone Embedding Benchmark Report for KLens (293-Trace Suite A + 25-Trace Suite B Pilot)

**Scope:** Empirical isolation of `all-MiniLM-L6-v2` representation effects (cone anisotropy, residual norm shrinkage, stance-weight leverage, and descriptor invariance) across **Suite A** (293 traces, 4 cohorts, Hawkes directional echo + placebos + basin OLS, `B=500` trace-cluster bootstrap) and **Suite B** (25 sparse-participation traces, Layer 2 geometric descriptor consistency & cross-backbone agreement, `gated` policy, `n_null_shuffles=0`).

> **Full-Corpus Scale-Up & Hardening Follow-Up:** Every finding in this 293/25-trace diagnostic pilot was subsequently scaled to the **entire 975-trace library** across all 4 backbones (`scripts/run_full_corpus_benchmark.py`) and documented in [**FULL_CORPUS_BENCHMARK_REPORT.md**](FULL_CORPUS_BENCHMARK_REPORT.md), after which all Layer-1/Layer-2 recommendations in Section 6 were implemented and re-verified (`docs/ARCHITECTURE_ADR.md`).

---

## 1. Executive Summary

1. **Premise overturned on anisotropy:** `all-MiniLM-L6-v2` is **by far the *least* anisotropic** of all four tested pretrained backbones (`anisotropy_cos = +0.080` to `+0.142` on multi-topic corpora, uncentered participation ratio `PR_unc = 23.2–46.6`). Modern contrastive retrieval backbones live in **far narrower cones**: `bge_base` (`+0.509–0.561`, `PR_unc = 2.9–3.7`), `gte_modernbert` (`+0.526–0.574`, `PR_unc = 2.9–3.5`), and `e5_base` (`+0.730–0.754`, `PR_unc = 1.7–1.9`; `+0.903` on single-topic `negotiation_78`, collapsing 40.5% of turns below `MIN_RESIDUAL_NORM = 0.15`).
2. **Suite A — what is backbone-invariant vs. MiniLM-specific:**
   - **Robust across all 4 backbones:** Forward-vs-reverse lag-1 asymmetry (`fwd - rev > 0`, `p = 0.000`) on `negotiation_78` and `mallm_llm_100`; `negotiation_78` continuous `basin_pull` (`+0.071` to `+0.109` raw, strengthening to **`+0.159` to `+0.201`, all `p = 0.000`** under LOTO global cone-centering); monotonic post-silence exponential decay on `institutional_human_15` (`R² = 0.95–1.00` raw; converging to **`λ = 0.36–0.44`, half-life `1.56–1.91` rounds** across all 4 backbones under LOTO centering while `rev` stays flat/rising); and null all-turn `fwd - rev` on `institutional_human_15` (`p = 0.20–0.80` raw, `p = 0.38–0.88` LOTO).
   - **MiniLM-only artifact exposed:** `mallm_llm_100`'s significant `basin_pull` (`+0.080, p = 0.004` raw; `+0.083, p = 0.004` LOTO) **vanishes completely** on `bge_base` (`+0.008, p = 0.656`), `e5_base` (`-0.002, p = 0.968`), and `gte_modernbert` (`+0.023, p = 0.312`), even after LOTO global cone-centering (`p = 0.248–0.740`).
   - **Per-trace centering breaks causal Gram-Schmidt algebraically:** Subtracting per-trace mean $\mu_{\text{trace}}$ imposes $\sum_{s,j} z_{j,s} \approx 0$. Since $r_{i,t} \perp Q_{<t}$ zeros out all past inner products, the sum of future inner products is algebraically forced negative ($\sum_{s>t,j} \langle r_{i,t}, z_{j,s}\rangle \approx -\|r_{i,t}\|^2 - \sum_{j\neq i}\langle r_{i,t}, z_{j,t}\rangle < 0$), driving `fwd`, `rev`, `fwd - rev`, and `basin_pull` negative across all 4 backbones. Replacing per-trace centering with **out-of-trace (LOTO) global mean-centering** fixes cone anisotropy cleanly with zero look-ahead and zero algebraic bias.
3. **Suite B — stance-weight calibration bug + 7/13 backbone-invariant geometry core:**
   - Dropping `bge_base`, `e5_base`, or `gte_modernbert` into `HybridSemanticStanceEncoder` with a hardcoded `stance_weight = 0.75` **degrades** within-backbone consistency (`minilm` `8/13` -> `bge_base` `8/13` -> `gte_modernbert` `6/13` -> `e5_base` **`4/13`**, `propA vs propB` **`2/13`**). Controlled scaling proves this is a **leverage bug**: narrow cones shrink within-trace dense RMS spread (`minilm 0.624`, `bge 0.473`, `gte 0.463`, `e5 0.340`), inflating the fixed `0.75` stance column's relative leverage (`stance/dense` ratio `0.266 -> 0.489`). Scaling `stance_weight` proportionally to `dense_rms` (`w_st = 0.409`) immediately rescues `e5_base` from **`4/13` -> `9/13`**; conversely, matching leverage on `minilm_centered` (`w_st = 1.195`) pulls its apparent `11/13` jump back to `7/13 (+0.789)`.
   - **Direct cross-backbone dense agreement** (zero stance channel) passes **`5–7/13`** descriptors across raw pretrained pairs (`mean_rho = +0.614` to `+0.676`), rising to **`7–8/13` (`mean_rho = +0.672` to `+0.739`)** when both backbones are trace-centered. Seven descriptors form a **backbone-invariant core** (`procedural`, `effective_rank`, `anchor`, `shadow`, `spiral`, `radial_velocity`, `orbiter`: `mean_rho = +0.67–0.98` raw, `+0.85–0.98` centered on BGE vs E5). Five are threshold/clustering/plane-sensitive (`pendulum`, `wedge`, `satellite`, `reframer`, `vortex`), and **`bridge_score` was broken (`0/6` PASS, `mean_rho = +0.00–0.34`, `SPARSE 0/25` on `e5_base`)** due to uncentered cone NNLS and fixed-cosine faction collapse.
4. **Speed/cost reality:** On CPU ONNX int8 (`intra_threads=8`, i7-12700H 20T), `minilm` (23 MB, 384d) is **5.9× faster than `bge_base`**, **6.2× faster than `e5_base`**, and **9.5× faster than `gte_modernbert`**.
5. **Layer-1 quantization finding:** `onnx/model_quantized.onnx` uses per-tensor `DynamicQuantizeLinear`, coupling embeddings across batch neighbors (`cos = 0.9867`, `max_diff = 0.025` for the same sentence in two different batches), whereas FP32 `onnx/model.onnx` is strictly batch-invariant (`max_diff = 0.0`).

---

## 2. Models, Implementation Verification & Latency

Environment: Python 3.14, `onnxruntime 1.32.0` (`CPUExecutionProvider`, `intra_op_num_threads=8`), `tokenizers 0.23.3`, `huggingface_hub 2.7.0`, Intel i7-12700H (20 logical CPUs, AVX2/AVX-VNNI). All 4 pretrained backbones ran via official ONNX int8 quantized graphs (`max_length=256`, `batch_size=32`, length-sorted unique batching).

Pooling and tokenizer configs were verified directly against each model's HuggingFace `1_Pooling/config.json` and `config.json` (which motivated replacing hardcoded mean-pooling/`pad_id=0` in `OnnxDenseTextEncoder` with `BACKBONE_PRESETS`):

| Backbone | Repo (`onnx/model_quantized.onnx`) | Dim | Pooling | Prefix | Pad ID | Size (MB) | Load (s) | `inst_15` (s) | `neg_78` (s) | `seantw_100` (s) | `mallm_100` (s) | Total Suite A (s) | Suite B 25tr (s) | Rel. Speed |
| :--- | :--- | ---: | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `minilm` | `Xenova/all-MiniLM-L6-v2` | 384 | mean | *(none)* | 0 | 23.0 | 0.43 | 5.33 | 3.99 | 4.94 | 29.18 | **43.44** | **7.83** | **1.00×** |
| `bge_base` | `Xenova/bge-base-en-v1.5` | 768 | **CLS** | *(none)* | 0 | 110.1 | 0.47 | 38.43 | 31.87 | 42.24 | 142.78 | **255.31** | **42.07** | **0.17× (5.9× slower)** |
| `e5_base` | `Xenova/e5-base-v2` | 768 | mean | `"passage: "` | 0 | 110.1 | 0.48 | 45.07 | 34.68 | 42.92 | 144.57 | **267.24** | **41.33** | **0.16× (6.2× slower)** |
| `gte_modernbert` | `Alibaba-NLP/gte-modernbert-base` | 768 | **CLS** | *(none)* | **50283** | 150.2 | 0.77 | 66.93 | 55.59 | 62.15 | 227.14 | **411.82** | **64.75** | **0.11× (9.5× slower)** |

**Quantization & Parity Audit:**
- Identical-batch parity between standalone `minilm` and `klens.encoders.OnnxDenseTextEncoder`: `max_abs_diff = 0.00e+00`, `min_cos = 0.99999995`.
- BGE quantized vs. FP32 (`BAAI/bge-base-en-v1.5/onnx/model.onnx`) on 16 full-length turns: `mean_self_cos = 0.9922`, `min = 0.9911`, 2.5× faster.
- **Batch-coupling finding:** Direct 2-sentence ablation confirmed `OnnxDenseTextEncoder` (`model_quantized.onnx`) shifts an identical utterance by `cos = 0.9867` (`max_diff = 0.0249`) when paired with a different neighbor in the same batch (per-tensor `DynamicQuantizeLinear`), whereas `onnx/model.onnx` (`precision="fp32"`) gives `max_diff = 0.0` (`cos = 0.99999994`). In Suite B, this int8 batch jitter shifted `minilm` descriptor `mean_rho` by `≤ 0.04` with zero change to PASS/FAIL verdicts (`8/13`, `7/13`).

---

## 3. Suite A — Hawkes Directional Echo, Anisotropy & Placebos

Cohorts (`MIN_RESIDUAL_NORM = 0.15`, `B = 500` trace-cluster bootstrap):
- `institutional_human_15`: 15 traces, 618 spoken cells (SCOTUS, FOMC, FDA, Senate AI, presidential/historic debates, boards).
- `negotiation_78`: 78 traces, 2,020 spoken cells (single shared Harbor Sport Park scenario).
- `seantw_human_100`: 100 traces (all 89 sparse `>10%` silence + first 11 regular), 1,655 spoken cells.
- `mallm_llm_100`: first 100 MALLM LLM debate sessions, 2,100 spoken cells.

### 3.1 Anisotropy & Effective Dimensionality Diagnostics

`AnisoCos` = mean cosine over 10,000 random cross-trace pairs; `InTrCos` = mean within-trace pairwise cosine; `PR_unc` = uncentered participation ratio of $U^\top U$ (sensitive to cone collapse); `PR_cen` = globally centered covariance PR; `Top1%` = top singular energy share; `MeanR` = mean orthogonal residual norm $\|r_{i,t}\|$ at $t \ge 1$; `Keep%` = fraction with $\|r_{i,t}\| \ge 0.15$.

| Cohort | Variant | `AnisoCos` | `InTrCos` | `PR_unc` | `PR_cen` | `Top1%` | `MeanR` | `Keep%` |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `institutional_human_15` | `minilm` | +0.1417 | +0.3844 | 23.21 | 53.65 | 17.5% | 0.6755 | 100.0% |
| | `minilm_centered` | -0.0004 | -0.0322 | 99.16 | 99.23 | 3.9% | 0.7966 | 100.0% |
| | `bge_base` | +0.5612 | +0.6772 | 2.93 | 52.96 | 58.1% | 0.4920 | 100.0% |
| | `e5_base` | +0.7538 | +0.8155 | 1.73 | 69.95 | 76.0% | 0.3954 | 100.0% |
| | `gte_modernbert` | +0.5744 | +0.6978 | 2.87 | 57.42 | 58.8% | 0.4975 | 100.0% |
| `negotiation_78` | `minilm` | +0.6652 | +0.7686 | 2.17 | 16.32 | 67.5% | 0.2955 | 83.2% |
| | `minilm_centered` | +0.0047 | -0.0226 | 23.77 | 24.12 | 12.7% | 0.5497 | 89.5% |
| | `bge_base` | +0.7751 | +0.8412 | 1.64 | 19.46 | 77.9% | 0.2636 | 80.9% |
| | `e5_base` | +0.9028 | +0.9327 | 1.22 | 17.98 | 90.4% | 0.1723 | **59.5%** |
| | `gte_modernbert` | +0.7860 | +0.8486 | 1.60 | 20.73 | 78.9% | 0.2703 | 85.7% |
| `seantw_human_100` | `minilm` | +0.1005 | +0.4714 | 30.66 | 40.24 | 11.7% | 0.6066 | 97.1% |
| | `minilm_centered` | +0.0026 | -0.0538 | 84.02 | 85.35 | 7.0% | 0.7765 | 97.0% |
| | `bge_base` | +0.5088 | +0.6843 | 3.73 | 45.77 | 51.3% | 0.4988 | 97.2% |
| | `e5_base` | +0.7299 | +0.8127 | 1.86 | 45.22 | 73.1% | 0.3910 | 97.1% |
| | `gte_modernbert` | +0.5289 | +0.7178 | 3.47 | 47.52 | 53.2% | 0.4769 | 97.2% |
| `mallm_llm_100` | `minilm` | +0.0804 | +0.8471 | 46.58 | 67.11 | 9.7% | 0.2633 | 86.6% |
| | `minilm_centered` | +0.0001 | -0.0433 | 78.63 | 78.73 | 7.1% | 0.6042 | 98.8% |
| | `bge_base` | +0.5464 | +0.9020 | 3.24 | 69.44 | 55.3% | 0.2389 | 87.6% |
| | `e5_base` | +0.7486 | +0.9258 | 1.77 | 74.29 | 75.0% | 0.2060 | **73.7%** |
| | `gte_modernbert` | +0.5261 | +0.8850 | 3.51 | 74.57 | 53.1% | 0.2618 | 96.5% |

**Takeaway:** `bge_base`, `gte_modernbert`, and `e5_base` all have **higher intrinsic centered rank (`PR_cen`)** than `minilm`, yet far worse raw uncentered cone collapse (`Top1%` = 51–76% on multi-topic cohorts vs. MiniLM's 9.7–17.5%). Because `e5_base`'s cone shrinks residual norms (`MeanR = 0.172` on `negotiation_78`, `0.206` on `mallm_llm_100`), a fixed `MIN_RESIDUAL_NORM = 0.15` discards 40.5% of negotiation turns and 26.3% of MALLM turns on raw E5.

### 3.2 Magnitude-Weighted Innovation Echo (`fwd`, `rev`, `fwd - rev`, `cross_pl`) — Raw vs. Trace-Centered

| Cohort | Variant | Lag-1 `fwd` [CI95] | `n_utt/tr` | Lag-1 `rev` | Lag-1 `fwd - rev` (p) | Lag-1 `cross_pl` | Lag-2 `fwd` | Lag-2 `fwd - rev` (p) | Unit L1 `fwd - rev` (p) |
| :--- | :--- | :--- | ---: | ---: | :--- | ---: | ---: | :--- | :--- |
| `institutional_human_15` | `minilm` | +0.0493 [0.0383, 0.0622] | 414/15 | +0.0467 | +0.0026 (0.508) | +0.0216 | +0.0427 | +0.0053 (0.264) | +0.0028 (0.512) |
| | `minilm_centered` | -0.0398 [-0.0568, -0.0282] | 414/15 | -0.0413 | +0.0015 (0.676) | +0.0045 | -0.0538 | +0.0011 (0.748) | +0.0026 (0.496) |
| | `bge_base` | +0.0306 [0.0238, 0.0399] | 414/15 | +0.0280 | +0.0026 (0.236) | **+0.0312** | +0.0286 | +0.0039 (0.256) | +0.0039 (0.212) |
| | `e5_base` | +0.0196 [0.0161, 0.0246] | 414/15 | +0.0192 | +0.0004 (0.804) | **+0.0193** | +0.0194 | +0.0013 (0.540) | +0.0009 (0.752) |
| | `gte_modernbert` | +0.0330 [0.0271, 0.0412] | 414/15 | +0.0296 | +0.0034 (0.204) | +0.0267 | +0.0300 | +0.0036 (0.264) | +0.0060 (0.168) |
| `negotiation_78` | `minilm` | +0.0303 [0.0269, 0.0340] | 1276/78 | +0.0232 | **+0.0071 (0.000)** | +0.0234 | +0.0363 | **+0.0090 (0.000)** | **+0.0133 (0.000)** |
| | `minilm_centered` | -0.0284 [-0.0330, -0.0226] | 1375/78 | -0.0091 | -0.0193 (0.000) | -0.0036 | -0.0472 | -0.0249 (0.000) | -0.0301 (0.000) |
| | `bge_base` | +0.0234 [0.0209, 0.0264] | 1239/78 | +0.0192 | **+0.0043 (0.000)** | +0.0185 | +0.0278 | **+0.0055 (0.000)** | **+0.0090 (0.000)** |
| | `e5_base` | +0.0125 [0.0112, 0.0141] | 926/78 | +0.0105 | **+0.0020 (0.000)** | +0.0107 | +0.0147 | **+0.0024 (0.000)** | **+0.0057 (0.004)** |
| | `gte_modernbert` | +0.0224 [0.0202, 0.0247] | 1308/78 | +0.0196 | **+0.0028 (0.000)** | +0.0173 | +0.0272 | **+0.0042 (0.000)** | **+0.0068 (0.000)** |
| `seantw_human_100` | `minilm` | +0.0534 [0.0481, 0.0593] | 992/100 | +0.0468 | **+0.0066 (0.012)** | +0.0456 | +0.0615 | **+0.0090 (0.048)** | **+0.0102 (0.000)** |
| | `minilm_centered` | -0.1129 [-0.1192, -0.1073] | 992/100 | -0.0991 | -0.0138 (0.000) | -0.0009 | -0.1163 | -0.0162 (0.000) | -0.0151 (0.000) |
| | `bge_base` | +0.0471 [0.0425, 0.0525] | 992/100 | +0.0419 | **+0.0052 (0.028)** | **+0.0481** | +0.0575 | **+0.0073 (0.040)** | **+0.0069 (0.028)** |
| | `e5_base` | +0.0298 [0.0266, 0.0336] | 991/100 | +0.0287 | +0.0011 (0.476) | **+0.0313** | +0.0356 | +0.0028 (0.244) | +0.0013 (0.616) |
| | `gte_modernbert` | +0.0388 [0.0343, 0.0441] | 992/100 | +0.0343 | **+0.0045 (0.036)** | **+0.0401** | +0.0468 | **+0.0085 (0.004)** | **+0.0070 (0.020)** |
| `mallm_llm_100` | `minilm` | +0.0287 [0.0259, 0.0317] | 1388/100 | +0.0135 | **+0.0152 (0.000)** | +0.0074 | +0.0319 | **+0.0198 (0.000)** | **+0.0316 (0.000)** |
| | `minilm_centered` | -0.0620 [-0.0681, -0.0567] | 1491/100 | -0.0403 | -0.0217 (0.000) | +0.0014 | -0.1013 | -0.0410 (0.000) | -0.0360 (0.000) |
| | `bge_base` | +0.0226 [0.0208, 0.0245] | 1397/100 | +0.0121 | **+0.0105 (0.000)** | +0.0085 | +0.0249 | **+0.0146 (0.000)** | **+0.0262 (0.000)** |
| | `e5_base` | +0.0176 [0.0164, 0.0188] | 1234/100 | +0.0099 | **+0.0077 (0.000)** | +0.0129 | +0.0183 | **+0.0097 (0.000)** | **+0.0217 (0.000)** |
| | `gte_modernbert` | +0.0195 [0.0180, 0.0208] | 1478/100 | +0.0115 | **+0.0080 (0.000)** | +0.0119 | +0.0218 | **+0.0116 (0.000)** | **+0.0192 (0.000)** |

### 3.3 Why Per-Trace Centering Fails vs. Leave-One-Trace-Out (LOTO) Global Cone-Centering

**Exact algebraic proof:** When per-trace mean $\mu_{\text{trace}}$ is subtracted, $\sum_{s=0}^{T-1}\sum_{j} z_{j,s} \approx 0$. Projecting $r_{i,t} = (I - Q_{<t}Q_{<t}^\top)z_{i,t}$ enforces $\langle r_{i,t}, z_{j,s}\rangle \equiv 0$ for all $s < t$, forcing the sum over all future turns negative:

$$\sum_{s > t, j} \langle r_{i,t}, z_{j,s} \rangle \approx -\left(\|r_{i,t}\|^2 + \sum_{j \neq i} \langle r_{i,t}, z_{j,t} \rangle\right) < 0.$$

Because conversations converge over time (changing $\|r_{i,t}\|^2$ asymmetry between forward and reverse trajectories), per-trace centering even flips `fwd - rev` significantly negative (`-0.014` to `-0.030`, `p = 0.000`).

**Resolution via LOTO Global Cone-Centering** (subtracting out-of-trace cohort mean $\mu_{-m}$ before unit-normalizing — zero look-ahead, zero within-trace zero-sum constraint):

| Cohort (LOTO) | Backbone | `AnisoCos` | `InTrCos` | `PR_unc` | `Keep%` | Lag-1 `fwd` | Lag-1 `rev` | Lag-1 `fwd - rev` (p) | Lag-1 `cross_pl` | `basin_pull` $\beta$ (p) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- | ---: | :--- |
| `institutional_human_15` | `minilm` | -0.0236 | +0.3040 | 47.9 | 100.0% | +0.0501 | +0.0506 | -0.0006 (0.828) | +0.0077 | +0.0239 (0.784) |
| | `bge_base` | -0.0261 | +0.3128 | 44.2 | 100.0% | +0.0550 | +0.0513 | +0.0036 (0.384) | +0.0081 | -0.1083 (0.136) |
| | `e5_base` | -0.0237 | +0.2755 | 61.1 | 100.0% | +0.0556 | +0.0559 | -0.0002 (0.880) | +0.0064 | -0.0370 (0.432) |
| | `gte_modernbert` | -0.0255 | +0.3106 | 50.3 | 100.0% | +0.0581 | +0.0544 | +0.0037 (0.480) | +0.0048 | -0.0606 (0.260) |
| `negotiation_78` | `minilm` | -0.0013 | +0.3221 | 16.4 | 90.2% | +0.0639 | +0.0514 | **+0.0124 (0.000)** | +0.0072 | **+0.1589 (0.000)** |
| | `bge_base` | -0.0025 | +0.3137 | 18.5 | 90.2% | +0.0698 | +0.0572 | **+0.0126 (0.000)** | +0.0084 | **+0.1867 (0.000)** |
| | `e5_base` | -0.0005 | +0.3259 | 17.2 | 90.2% | +0.0683 | +0.0572 | **+0.0111 (0.000)** | +0.0086 | **+0.2007 (0.000)** |
| | `gte_modernbert` | -0.0019 | +0.3138 | 20.0 | 90.2% | +0.0737 | +0.0626 | **+0.0111 (0.000)** | +0.0093 | **+0.1688 (0.000)** |
| `seantw_human_100` | `minilm` | -0.0033 | +0.4178 | 40.6 | 97.1% | +0.0543 | +0.0482 | **+0.0060 (0.028)** | +0.0419 | +0.0277 (0.212) |
| | `bge_base` | -0.0031 | +0.3674 | 45.2 | 97.2% | +0.0654 | +0.0586 | **+0.0068 (0.016)** | +0.0512 | +0.0243 (0.456) |
| | `e5_base` | -0.0046 | +0.3202 | 49.1 | 97.2% | +0.0690 | +0.0665 | +0.0025 (0.408) | +0.0550 | +0.0339 (0.300) |
| | `gte_modernbert` | -0.0043 | +0.3939 | 45.6 | 97.2% | +0.0578 | +0.0530 | +0.0048 (0.136) | +0.0467 | +0.0196 (0.604) |
| `mallm_llm_100` | `minilm` | -0.0079 | +0.8342 | 66.7 | 88.9% | +0.0302 | +0.0145 | **+0.0157 (0.000)** | +0.0009 | **+0.0827 (0.004)** |
| | `bge_base` | -0.0070 | +0.7869 | 69.5 | 97.8% | +0.0464 | +0.0242 | **+0.0223 (0.000)** | +0.0031 | +0.0098 (0.676) |
| | `e5_base` | -0.0054 | +0.7099 | 74.3 | 98.6% | +0.0554 | +0.0297 | **+0.0257 (0.000)** | +0.0032 | +0.0073 (0.740) |
| | `gte_modernbert` | -0.0053 | +0.7620 | 74.0 | 98.9% | +0.0391 | +0.0238 | **+0.0153 (0.000)** | +0.0015 | +0.0266 (0.248) |

### 3.4 Post-Silence Echo & Exponential Decay

| Cohort | Variant | Sil L1 `fwd` (n) | Sil L2 `fwd` | Sil L3 `fwd` | Sil L1 `fwd-rev` (p) | Sil L3 `fwd-rev` (p) | Exp $\lambda$ | Half-Life | $R^2$ | $\lambda$ CI95 |
| :--- | :--- | ---: | ---: | ---: | :--- | :--- | ---: | ---: | ---: | :--- |
| `institutional_human_15` (Raw) | `minilm` | +0.0459 (154) | +0.0340 | +0.0220 | +0.0038 (0.576) | -0.0291 (0.012) | 0.3521 | 1.97 | 0.99 | [0.178, 0.714] |
| | `bge_base` | +0.0292 (154) | +0.0212 | +0.0179 | +0.0034 (0.216) | -0.0074 (0.184) | 0.2564 | 2.70 | 0.97 | [0.142, 0.495] |
| | `e5_base` | +0.0191 (154) | +0.0154 | +0.0123 | +0.0001 (0.984) | -0.0059 (0.148) | 0.2191 | 3.16 | 1.00 | [0.072, 0.372] |
| | `gte_modernbert` | +0.0313 (154) | +0.0278 | +0.0212 | +0.0045 (0.108) | -0.0016 (0.720) | 0.1849 | 3.75 | 0.95 | [0.048, 0.348] |
| `institutional_human_15` (LOTO) | `minilm` | +0.0488 (154) | +0.0349 | +0.0182 | +0.0013 (0.928) | **-0.0361 (0.012)** | **0.4432** | **1.56** | 0.97 | [0.255, 0.791] |
| | `bge_base` | +0.0535 (154) | +0.0375 | +0.0216 | +0.0028 (0.748) | **-0.0323 (0.000)** | **0.4245** | **1.63** | 0.99 | [0.194, 0.728] |
| | `e5_base` | +0.0550 (154) | +0.0423 | +0.0191 | -0.0025 (0.748) | **-0.0364 (0.004)** | **0.4407** | **1.57** | 0.92 | [0.132, 0.699] |
| | `gte_modernbert` | +0.0560 (154) | +0.0470 | +0.0236 | +0.0038 (0.620) | **-0.0222 (0.016)** | **0.3621** | **1.91** | 0.88 | [0.239, 0.635] |
| `negotiation_78` (Raw) | `minilm` | +0.0281 (876) | +0.0212 | +0.0424 | +0.0057 (0.004) | — | 0.0000 | None | 0.00 | [0.000, 0.244] |
| | `bge_base` | +0.0218 (848) | +0.0168 | +0.0267 | +0.0029 (0.036) | — | 0.0000 | None | 0.00 | [0.000, 0.184] |
| | `e5_base` | +0.0118 (630) | +0.0092 | +0.0135 | +0.0011 (0.152) | — | 0.2491* | 2.78* | 1.00* | [0.110, 0.411] |
| | `gte_modernbert` | +0.0212 (901) | +0.0167 | +0.0209 | +0.0018 (0.124) | — | 0.0083 | 83.73 | 0.00 | [0.000, 0.300] |
| `seantw_human_100` (Raw) | `minilm` | +0.0340 (101) | +0.0417 | +0.0181 | +0.0138 (0.184) | — | 0.2173 | 3.19 | 0.37 | [0.059, 0.390] |
| | `bge_base` | +0.0593 (101) | +0.0688 | +0.0647 | +0.0303 (0.000) | — | 0.0000 | None | 0.00 | [0.000, 0.086] |
| | `e5_base` | +0.0363 (101) | +0.0396 | +0.0490 | +0.0121 (0.044) | — | 0.0000 | None | 0.00 | [0.000, 0.000] |
| | `gte_modernbert` | +0.0440 (101) | +0.0485 | +0.0705 | +0.0095 (0.172) | — | 0.0000 | None | 0.00 | [0.000, 0.000] |

*\*On `negotiation_78` raw `e5_base`, `n_utt` at lag 3 dropped below 15 due to E5's 59.5% residual retention, so the exponential fit used only 2 points.*

### 3.5 Controlled Continuous Basin OLS (Raw Backbones + `minilm_centered`)

| Cohort | Variant | `n_rows` | `basin_pull` $\beta$ (p) | `lag1_echo` $\beta$ (p) | `peer_stickiness` $\beta$ (p) | `origin_round` $\beta$ (p) |
| :--- | :--- | ---: | :--- | :--- | :--- | :--- |
| `institutional_human_15` | `minilm` | 316 | +0.0201 (0.852) | +0.6647 (0.000) | +0.0142 (0.768) | -0.0862 (0.124) |
| | `bge_base` | 316 | -0.0708 (0.404) | +0.8386 (0.000) | +0.0314 (0.368) | -0.0666 (0.028) |
| | `e5_base` | 316 | -0.0870 (0.180) | +0.8196 (0.000) | +0.0325 (0.392) | -0.1025 (0.096) |
| | `gte_modernbert` | 316 | -0.0712 (0.368) | +0.7191 (0.000) | +0.0388 (0.452) | -0.1614 (0.008) |
| `negotiation_78` | `minilm` | 1102 | **+0.0712 (0.000)** | +0.6922 (0.000) | +0.0036 (0.948) | -0.1506 (0.000) |
| | `bge_base` | 1068 | **+0.0868 (0.000)** | +0.6829 (0.000) | +0.0044 (0.880) | -0.1500 (0.000) |
| | `e5_base` | 828 | **+0.0972 (0.000)** | +0.6736 (0.000) | +0.0196 (0.328) | -0.1669 (0.000) |
| | `gte_modernbert` | 1122 | **+0.1086 (0.000)** | +0.6898 (0.000) | -0.0017 (0.856) | -0.1541 (0.000) |
| `seantw_human_100` | `minilm` | 692 | +0.0274 (0.208) | +0.7544 (0.000) | +0.0588 (0.044) | -0.1325 (0.000) |
| | `bge_base` | 692 | -0.0176 (0.780) | +0.8332 (0.000) | +0.0209 (0.532) | -0.1199 (0.000) |
| | `e5_base` | 692 | -0.0287 (0.756) | +0.8423 (0.000) | +0.0176 (0.612) | -0.1424 (0.000) |
| | `gte_modernbert` | 692 | -0.0174 (0.800) | +0.8496 (0.000) | +0.0132 (0.768) | -0.1316 (0.000) |
| `mallm_llm_100` | `minilm` | 1168 | **+0.0799 (0.004)** | +0.8329 (0.000) | -0.0110 (0.620) | -0.0211 (0.328) |
| | `bge_base` | 1159 | +0.0078 (0.656) | +0.9046 (0.000) | +0.0033 (0.908) | -0.0181 (0.384) |
| | `e5_base` | 1084 | -0.0023 (0.968) | +0.9034 (0.000) | +0.0494 (0.020) | -0.0260 (0.188) |
| | `gte_modernbert` | 1195 | +0.0227 (0.312) | +0.8575 (0.000) | +0.0170 (0.468) | -0.0542 (0.008) |

---

## 4. Suite B — 25-Trace Layer 2 Geometry Consistency & Cross-Backbone Agreement

Exact 25 sparse-participation traces (`13` institutional + `6` `targeted_adv` + `6` `all_coop`), `gated` policy, `seed=42`, `n_null_shuffles=0`.

### 4.1 Within-Backbone Consistency & the Stance-Weight Leverage Confound

| Variant | `InTrCos` | `Dense RMS` | `Stance/Dense` | Native Anchor Match vs MiniLM | `dense_vs_hybrid_auto` (fixed NLI) | `dense_vs_hybrid_auto` (native anchors) | `hybrid_propA_vs_propB` |
| :--- | ---: | ---: | ---: | ---: | :--- | :--- | :--- |
| `minilm` | +0.570 | 0.624 | 0.266 | 25/25 | **8/13 (+0.826)** | 8/13 (+0.826) | **7/13 (+0.699)** |
| `bge_base` | +0.759 | 0.473 | 0.351 | 16/25 (9 diff) | **8/13 (+0.756)** | 8/13 (+0.746) | **5/13 (+0.653)** |
| `gte_modernbert` | +0.770 | 0.463 | 0.359 | 13/25 (12 diff) | **6/13 (+0.730)** | 5/13 (+0.721) | **4/13 (+0.635)** |
| `e5_base` | +0.873 | 0.340 | **0.489** | 17/25 (8 diff) | **4/13 (+0.607)** | 5/13 (+0.618) | **2/13 (+0.511)** |
| `minilm_centered` | -0.024 | 0.994 | **0.167** | 12/25 (13 diff) | 11/13 (+0.887) | 11/13 (+0.882) | 10/13 (+0.816) |
| `bge_base_centered` | -0.024 | 0.994 | **0.167** | 10/25 (15 diff) | 12/13 (+0.876) | 11/13 (+0.879) | 9/13 (+0.809) |
| `e5_base_centered` | -0.024 | 0.995 | **0.167** | 10/25 (15 diff) | 11/13 (+0.873) | 12/13 (+0.883) | 8/13 (+0.798) |
| `gte_modernbert_centered` | -0.026 | 0.995 | **0.167** | 5/25 (20 diff) | 11/13 (+0.883) | 11/13 (+0.882) | 8/13 (+0.805) |

**Controlled Stance-Leverage Proof** (matching `stance/dense = 0.266` across variants):
- `e5_base` raw with `w_st = 0.409` (scaled by `0.340/0.624`): `dense_vs_hybrid_auto` jumps from **`4/13 (+0.607)` -> `9/13 (+0.748)`**, and `propA vs propB` from **`2/13 (+0.511)` -> `5/13 (+0.632)`**.
- `minilm_centered` with `w_st = 1.195` (scaled by `0.994/0.624`): `dense_vs_hybrid_auto` drops from `11/13 (+0.887)` -> **`7/13 (+0.789)`**, and `propA vs propB` drops from `10/13 (+0.816)` -> **`7/13 (+0.697)`**.

### 4.2 Direct Cross-Backbone Agreement Matrix (25-Trace Pilot)

| Pair | Dense PASS /13 | Dense `mean_rho` | Centered-vs-Centered PASS /13 | Centered `mean_rho` | Hybrid `propA` PASS /13 | Hybrid `propA` `mean_rho` |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `minilm` vs `bge_base` | 6/13 | +0.6178 | **8/13** | **+0.6718** | 7/13 | +0.6526 |
| `minilm` vs `e5_base` | 7/13 | +0.6167 | 7/13 | **+0.6790** | 7/13 | +0.6197 |
| `minilm` vs `gte_modernbert` | 5/13 | +0.6138 | — | — | 6/13 | +0.6566 |
| `bge_base` vs `e5_base` | 7/13 | +0.6419 | 7/13 | **+0.7390** | 6/13 | +0.6939 |
| `bge_base` vs `gte_modernbert` | 6/13 | +0.6762 | 6/13 | +0.6667 | 7/13 | **+0.7198** |
| `e5_base` vs `gte_modernbert` | 7/13 | +0.6366 | — | — | 7/13 | +0.6850 |
| `minilm` vs `minilm_centered` | **4/13** | **+0.5994** | — | — | — | — |
| `bge_base` vs `bge_base_centered` | **4/13** | **+0.5244** | — | — | — | — |

---

## 5. Honest Negative Findings & Architecture Implications (Implemented Post-Benchmark)

1. **`mallm_llm_100` `basin_pull` does not replicate beyond MiniLM** (`p = 0.312–0.968` raw, `p = 0.248–0.740` LOTO on BGE/E5/GTE).
2. **Switching default dense backbone from MiniLM to BGE/E5/GTE blindly degrades both speed (6–9.5× slower) and raw cone geometry** (`AnisoCos = +0.51–0.90`, `bridge_score` starved).
3. **Per-trace mean-centering is algebraically unsafe for causal temporal operators** (guarded by `InteractionState.assert_causal_safe()`).
4. **Shipped architectural fixes driven directly by this report** (see [**ARCHITECTURE_ADR.md**](ARCHITECTURE_ADR.md) and [**FULL_CORPUS_BENCHMARK_REPORT.md**](FULL_CORPUS_BENCHMARK_REPORT.md) §8):
   - Keep `all-MiniLM-L6-v2` as default fast isotropic backbone while exposing config-driven `BACKBONE_PRESETS` (`bge-base`, `e5-base`, `gte-modernbert`) and `--precision fp32` batch-invariance option in `src/klens/encoders.py`.
   - Switch `HybridSemanticStanceEncoder` default to **per-trace adaptive RMS scaling** (`stance_calibration="per_trace_rms"`, `target_stance_ratio=0.266`).
   - Refactor `bridge_score` in `src/klens/geometry.py` onto centered-delta simplex projection + `cosine_silhouette >= 0.15` pole discovery, eliminating singleton-pole leakage (`0/975` leaks).
