# 05 · Integrity, Belief Engine NLI, Channels & Geometry

[← 04 · Conformal Certificates, Spectrum & Rigor](04-conformal-certification-and-spectral-rigor.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#05-integrity-belief-engine-and-nli-stance) | [06 · Counterfactual Steering (Z.npz) & Re-Run →](06-counterfactual-steering-and-rerun.md)

**Full Title:** Deliberation Integrity (DISSENT + Belief Engine NLI), Effective Channels K* & 15-Primitive Geometry  
**Runtime / Dataset:** `hybrid/minilm (ONNX MiniLM + DeBERTa-v3-xsmall NLI) · samples/real_llm_debate_bitcoin.json`  
**Research Basis:** DISSENT ECP (2612.03780) · Belief Engine NLI (2605.15343) · Hao 4-Way Flips (2606.00820) · Effective Channels K* (2602.03794)  
**Recorded Walkthrough Video:** [`walkthrough.mp4`](../media/05-integrity-belief-engine-and-nli-stance/walkthrough.mp4) (581 KB, `1440×900` H.264)

## Prerequisites

- KLens Workbench running with `hybrid/minilm` (pure-CPU ONNX `MiniLM` + `DeBERTa-v3-xsmall` NLI).
- Sample dataset `samples/real_llm_debate_bitcoin.json` (`Multi-Agent-LLMs/DEBATE`, 7 rounds).

## Walkthrough Video

<video src="../media/05-integrity-belief-engine-and-nli-stance/walkthrough.mp4" controls preload="metadata" width="100%"></video>

*Direct link:* [Open `walkthrough.mp4`](../media/05-integrity-belief-engine-and-nli-stance/walkthrough.mp4)

## Original Source Research & References

- **[DISSENT: Breaking False Consensus in Multi-Agent Debate via Evidence-Grounded Adaptive Control](https://arxiv.org/abs/2612.03780)** — Chuyi Kong, Wenya Xie, Yiming Wu, Wei Gao, and Jing Ma (2026) (`arXiv:2612.03780`) · Modules: `evidence.py, vis_integrity.py, alerts.py`
- **[Belief Engine: Configurable and Inspectable Stance Dynamics in Multi-Agent LLM Deliberation](https://arxiv.org/abs/2605.15343)** — Joshua C. Yang, Maurice Flechtner, Damian Dailisan, and Michiel A. Bakker (2026) (`NeurIPS 2026 / arXiv:2605.15343`) · Modules: `encoders.py, evidence.py, vis_integrity.py`
- **[Not All Flips Are Conformity: Decomposing Stance Convergence in Multi-Agent LLM Debate](https://arxiv.org/abs/2606.00820)** — Xiqi Hao, Zengqing Wu, Yu-Xuan Qiu, Chuan Xiao, Ruiqi Xu, Shuyuan Zheng, and Jianbin Qin (2026) (`arXiv:2606.00820`) · Modules: `evidence.py, vis_integrity.py`
- **[Emergence of Biased Consensus in Multi-Agent LLM Debates](https://arxiv.org/abs/2608.02827)** — Maya Okawa (2026) (`ICML 2026 / arXiv:2608.02827 [cs.MA]`) · Modules: `evidence.py, vis_spectrum.py, geometry.py`
- **[Understanding Agent Scaling in LLM-Based Multi-Agent Systems via Diversity](https://arxiv.org/abs/2602.03794)** — Yingxuan Yang, Chengrui Qu, Muning Wen, Laixi Shi, Ying Wen, Weinan Zhang, Adam Wierman, and Shangding Gu (2026) (`arXiv:2602.03794`) · Modules: `channels.py, spectral.py, vis_leverage.py`
- **[Opinion Dynamics and Mutual Influence with LLM Agents through Dialog Simulation](https://arxiv.org/abs/2602.12583)** — Yulong He, Dutao Zhang, Sergey Kovalchuk, Pengyi Li, and Artem Sedakov (2026) (`arXiv:2602.12583`) · Modules: `geometry.py, vis_leverage.py, evidence.py`
- **Foundational Lineage · Sociophysics & Minority Conversion** — DeGroot (1974), JASA 69(345):118–121; Moscovici (1980), Adv. Exp. Soc. Psychol. 13:209–239; Friedkin & Johnsen (1990), J. Math. Sociol. 15(3–4):193–206 et al. (`5 classical works`) · Modules: `evidence.py, geometry.py, spectral.py`
- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)

## What This Study Tests (Plain-English Intuition)

Fast consensus is not always good consensus: a room of LLM agents can stop introducing new evidence and echo one another into premature lock-in. Conversely, unsupervised text-novelty saturation cannot by itself tell whether a consensus is factually *true* (correct answers saturate even faster than wrong ones!). This walkthrough runs live ONNX MiniLM + DeBERTa-v3-xsmall NLI on a real multi-LLM Bitcoin debate to inspect DISSENT Evidence Collapse Point (ECP), Hao's 4-way stance-move breakdown, Bayesian Belief Engine `(u, a)` profiles, effective channels `K*`, and all 15 Layer-2 geometric primitives.

## Why the Math Works (Mechanism & Formula Breakdown)

- **DISSENT Evidence Saturation & ECP (`arXiv:2612.03780`):** Measures each turn's dimension-adaptive novelty relative to the cumulative argument pool; consecutive sub-threshold rounds mark the **Evidence Collapse Point (ECP)** for adaptive termination (saving 13.8–18.4% tokens at neutral accuracy).
- **Hybrid NLI Belief Engine (`arXiv:2605.15343`) & Hao 4-Way Moves (`arXiv:2606.00820`):** Replaces negation-blind SVD stance proxies with pure-CPU DeBERTa-v3 NLI log-odds updates parameterized by uptake `u` and prior anchoring `a` (dimming fits with `R² < 0.25` into dashed ghosts), while decomposing flips into Novel-Evidence Shifts, Low-Novelty Convergence, Isolation, and Anchored Holds beside the 37% self-flip baseline.
- **Effective Channels `K*` (`arXiv:2602.03794`) & 15 Layer-2 Primitives (`geometry.py`):** Computes Gram-matrix participation ratio `K*`, `K*/N_active` utilization, causal NNLS perspective survival, and within-trace round-shuffled null calibration (`--threshold-mode adaptive`) across all 15 non-mutually-exclusive trajectory descriptors.

## How to Read the Visual Evidence

- **Integrity Plate (Step 1):** Check the **Stance Source** badge (`NLI Auto Anchors` under `hybrid/minilm`), Panel A's Evidence Saturation & ECP curve, Panel B's 4-way move breakdown with 37% footnote, and Panel C's `(u, a)` map.
- **Channels Plate (Step 2):** Compare nominal speaker count `N` against effective reasoning channels `K*(t)` and read which named perspectives survive via NNLS into the final consensus.
- **Geometry Plate (Step 3):** Inspect multi-label actor scores, `★ Z_null` adaptive significance pips, room-level Polytope/Shear/Limit Cycle badges, and hatched `n/a` cells wherever a descriptor is structurally inapplicable.

## What Would Falsify This Result

> If `hybrid/minilm` silently falls back to negation-blind `SVD` without updating the Stance Source badge, if low-`R²` (`<0.25`) fits render as solid high-confidence dots, or if an undefined descriptor (e.g., `bridge_score` with `<2` factions) prints `0.00` instead of hatched `n/a`, the epistemic guard has failed.

## Verified Readings Summary

| Metric | Measured Value |
|---|---|
| `transcript` | `samples/real_llm_debate_bitcoin.json` |
| `lambda_2` | `0.8072` |
| `t_cert` | `14` |
| `k_star` | `1.3634` |
| `false_consensus_risk` | `0.2563` |
| `regime` | `CONVERGING` |

## Step-by-Step Manual Reproduction

### Step 1: Audit Evidence Saturation, Hao 4-Way Flips & Belief Engine (u, a) under Hybrid NLI (integrity)

1. Open `samples/real_llm_debate_bitcoin.json` under `hybrid/minilm` and switch to **`Lens Plate (27) → integrity`**.
2. Inspect the **Stance Source** badge (`NLI Auto Anchors`), Panel A's Evidence Saturation & ECP audit, Panel B's 4-way move breakdown (with 37% self-flip baseline reference), and Panel C's `(u, a)` Belief Engine map.

**Full-Viewport Capture (`step-01.png`):**

![Step 1: Audit Evidence Saturation, Hao 4-Way Flips & Belief Engine (u, a) under Hybrid NLI (integrity)](../media/05-integrity-belief-engine-and-nli-stance/step-01.png)

#### Zoomed Verification Reading (2×): Deliberation Integrity — DISSENT ECP, 4-Way Move Taxonomy & NLI Belief Engine

![Deliberation Integrity — DISSENT ECP, 4-Way Move Taxonomy & NLI Belief Engine](../media/05-integrity-belief-engine-and-nli-stance/zoom-01-integrity-plate.png)

> Displays NLI Stance Source badge, Evidence Collapse Point (ECP), 37% self-flip baseline guard, and low-R² ghost markers.

**How to Verify Your Reading:** Integrity plate confirms active ONNX NLI stance scoring (not negation-blind SVD fallback), frames Panel A honestly as Evidence Saturation & ECP, and dims any low-`R²` (`<0.25`) fits into dashed ghosts.

### Step 2: Inspect Effective Reasoning Channels K*(t) & Causal NNLS Perspective Survival (channels)

1. Switch the active lens to **`channels`**.
2. Examine effective reasoning channels `K*(t)`, `K*/N_active` utilization, named perspective basis, and causal NNLS survival into final consensus.

**Full-Viewport Capture (`step-02.png`):**

![Step 2: Inspect Effective Reasoning Channels K*(t) & Causal NNLS Perspective Survival (channels)](../media/05-integrity-belief-engine-and-nli-stance/step-02.png)

#### Zoomed Verification Reading (2×): K-Channels — Effective Diversity K*, Utilization K*/N & Perspective Survival

![K-Channels — Effective Diversity K*, Utilization K*/N & Perspective Survival](../media/05-integrity-belief-engine-and-nli-stance/zoom-02-channels-plate.png)

> Tracks non-redundant channel count K*=1.36 and which perspectives survive into final consensus.

**How to Verify Your Reading:** Channels plate displays collapsed LLM channel diversity (`K* ≈ 1.3–2.0`) alongside explicit encoder stamp and NNLS survival.

### Step 3: Inspect 15 Layer-2 Geometric Primitives, Adaptive Null Z-Scores & Room Topology (geometry)

1. Switch the active lens to **`geometry`**.
2. Audit all 15 non-mutually-exclusive Layer-2 motion and subspace primitives, adaptive round-shuffled null `Z`-scores, room-level Polytope/Shear/Limit Cycle badges, and hatched `n/a` cells.

**Full-Viewport Capture (`step-03.png`):**

![Step 3: Inspect 15 Layer-2 Geometric Primitives, Adaptive Null Z-Scores & Room Topology (geometry)](../media/05-integrity-belief-engine-and-nli-stance/step-03.png)

#### Zoomed Verification Reading (2×): Extended Layer-2 Geometry — 15 Primitives, Null Z & Room Topology

![Extended Layer-2 Geometry — 15 Primitives, Null Z & Room Topology](../media/05-integrity-belief-engine-and-nli-stance/zoom-03-geometry-plate.png)

> Shows speech-gated Anchor, Orbiter, Bridge (hatched n/a when undefined), Reframer Grassmannian angle, and room Polytope/Shear/Limit Cycle.

**How to Verify Your Reading:** Geometry plate separates computed active primitives from hatched `n/a` inapplicable descriptors cleanly.

## Notes & Troubleshooting

- Supply an explicit `--proposition "Bitcoin is purely digital"` in Advanced Flags whenever you want Belief Engine NLI scored against a fixed hypothesis instead of auto-selected Round-1 opposing anchors.

---

[← 04 · Conformal Certificates, Spectrum & Rigor](04-conformal-certification-and-spectral-rigor.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#05-integrity-belief-engine-and-nli-stance) | [06 · Counterfactual Steering (Z.npz) & Re-Run →](06-counterfactual-steering-and-rerun.md)
