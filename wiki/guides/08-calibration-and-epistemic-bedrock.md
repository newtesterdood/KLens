# 08 · Multi-Backbone Calibration & Epistemic Bedrock

[← 07 · Comparative A/B, Synced Diff & Session Matrix](07-comparative-ab-and-multi-run-matrix.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#08-calibration-and-epistemic-bedrock) | [09 · 14-Paper Author Receipts & Plate R1 Ledger →](09-14-paper-replications-and-monographs.md)

**Full Title:** Multi-Backbone Calibration (minilm + bge-base), Inline Plate C4 & Epistemic Bedrock (C1–C2)  
**Runtime / Dataset:** `klens calibrate (minilm, bge-base · cached ONNX) + SCOTUS Bruen Bedrock Plates`  
**Research Basis:** Tier-1/2/3 Invariance (C4) · 3-Way Applicability (C1) · LOTO Causal Placebos (C2, guo2015_echo)  
**Recorded Walkthrough Video:** [`walkthrough.mp4`](../media/08-calibration-and-epistemic-bedrock/walkthrough.mp4) (889 KB, `1440×900` H.264)

## Prerequisites

- KLens Workbench running with cached ONNX backbones `minilm` and `bge-base`.
- Tab **`04 · Calibrate`** and `samples/scotus_bruen_oral_argument.json`.

## Walkthrough Video

<video src="../media/08-calibration-and-epistemic-bedrock/walkthrough.mp4" controls preload="metadata" width="100%"></video>

*Direct link:* [Open `walkthrough.mp4`](../media/08-calibration-and-epistemic-bedrock/walkthrough.mp4)

## Original Source Research & References

- **[The Bayesian Echo Chamber: Modeling Social Influence via Linguistic Accommodation](https://proceedings.mlr.press/v38/guo15.html)** — Fangjian Guo, Charles Blundell, Hanna Wallach, and Katherine Heller (2015) (`AISTATS 2015 · PMLR 38:316–324`) · Modules: `calibration/placebos.py`
- **[Echoes of Power: Language Effects and Power Differences in Social Interaction](https://arxiv.org/abs/1112.3670)** — Cristian Danescu-Niculescu-Mizil, Lillian Lee, Bo Pang, and Jon Kleinberg (2012) (`WWW 2012 · pp. 699–708 · DOI:10.1145/2187836.2187931 · arXiv:1112.3670`) · Modules: `calibration/placebos.py`
- **[The Sound of Silence in Social Networks](https://arxiv.org/abs/2410.19685)** — Jesús Aranda, Juan Francisco Díaz, David Gaona, and Frank Valencia (2024) (`arXiv:2410.19685`) · Modules: `state.py, calibration/placebos.py`
- **[Belief Engine: Configurable and Inspectable Stance Dynamics in Multi-Agent LLM Deliberation](https://arxiv.org/abs/2605.15343)** — Joshua C. Yang, Maurice Flechtner, Damian Dailisan, and Michiel A. Bakker (2026) (`NeurIPS 2026 / arXiv:2605.15343`) · Modules: `encoders.py, evidence.py, vis_integrity.py`
- **[When Agents Disagree: The Selection Bottleneck in Multi-Agent LLM Pipelines](https://arxiv.org/abs/2603.20324)** — Artem Maryanskyy, Dmitry Budnikov, and Alibek T. Kaliyev (2026) (`arXiv:2603.20324`) · Modules: `spectral.py, vis_triad.py, geometry.py`
- **Foundational Lineage · Representational Congruence** — Mantel (1967), Cancer Research 27(2):209–220; Kriegeskorte, Mur & Bandettini (2008), Front. Syst. Neurosci. 2:4; Kornblith, Norouzi, Lee & Hinton (2019), ICML 2019 (PMLR 97:3519–3529) (`3 classical works`) · Modules: `calibration/congruence.py, calibration/descriptors.py`
- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)

## What This Study Tests (Plain-English Intuition)

Before trusting geometric descriptors across different embedding models or claiming that speakers 'echo' one another across rounds, you must audit the measurement instrument itself. KLens's own empirical calibration uncovered two major traps: sparse speaking masks can manufacture fake `+0.83` correlation even on random vectors, and pooled lag-echo curves create a 100% Simpson's Paradox illusion of Hawkes accommodation. This walkthrough runs live cross-backbone calibration (`minilm` + `bge-base`, inspecting the `--precision fp32` batch-invariance control) and audits Epistemic Bedrock plates `C1` and `C2`.

## Why the Math Works (Mechanism & Formula Breakdown)

- **Multi-Backbone Consistency & `fp32` Batch Invariance (`04 · Calibrate`, Plate `C4`):** Evaluates Tier-1 (4 pure-dense + 3 hybrid) vs. Tier-2/3 Spearman invariance across backbones under `--precision fp32` (eliminating ONNX `int8` `DynamicQuantizeLinear` batch-coupling drift `max_diff = 0.025 → 0.0`).
- **3-Way Applicability Conservation (`Plate C1 · applicability`):** Enforces the exact partition `computed_active + not_applicable + sparse_zero == M` across all descriptors so structurally undefined metrics (like `bridge_score` with `<2` non-singleton factions) render as hatched `n/a` rather than corrupting averages with `0.00`.
- **Origin-Stratified LOTO Causal Placebos (`Plate C2 · placebos`, `guo2015_echo`):** Replaces pooled lag-echo curves with out-of-trace (LOTO) global cone-centering, origin-round rows (`t = 1..4`), time-reversed vs. matched-topic cross-trace placebos, and the Two-Axis `(Cohesion, Directionality)` Phase Plane.

## How to Read the Visual Evidence

- **Calibration Tables & Plate C4 (Step 1):** Check loaded trace count, precision badge (`int8` default or `fp32` for batch-invariance audits), `minilm_vs_bge-base` Tier-1 pass rate (`T1 = k/4`), and the inline **Plate C4** SVG with 1-click JSON & SVG export.
- **Plate C1 · Applicability (Step 2):** Scan for hatched Warm-Stone `n/a` cells and confirm `computed_active + not_applicable + sparse_zero` sums cleanly across the descriptor tiers.
- **Plate C2 · Placebos (Step 3):** Check origin-stratified rows (`t = 1..4`) and verify whether a trace sits in Reversible Topic Cohesion (`Cohesion > 0, Directionality ≈ 0`) vs. Causal Peer Uptake (`fwd - rev > 0`).

## What Would Falsify This Result

> If `C1` silently imputes `0.00` on a single-faction `bridge_score`, if `C2` plots pooled lag curves without origin stratification, or if cross-backbone `fp32` runs fail to populate Plate C4, the epistemic audit layer is broken.

## Verified Readings Summary

| Metric | Measured Value |
|---|---|
| `traces_loaded` | `3` |
| `calibration_elapsed_s` | `4.4200` |
| `cross_pair` | `minilm_vs_bge-base` |
| `cross_pass_13` | `4` |
| `cross_mean_rho_13` | `0.5412` |
| `cross_tier1_4` | `3` |

## Step-by-Step Manual Reproduction

### Step 1: Run Multi-Backbone Calibration (minilm + bge-base) and inspect inline Plate C4

1. Open **`04 · Calibrate`**, uncheck `tfidf`, check **`minilm`** and **`bge-base`**, set **`--max-traces`** to `3`, expand **Advanced Calibration Options** (inspecting `--precision int8|fp32`, `--no-hybrid`, `--no-placebos`), and click **`Run Calibration & Render C4 Plate`**.
2. Inspect the loaded-trace telemetry pills, cross-backbone agreement table (`minilm_vs_bge-base`), and inline **Plate C4 · Encoder Trade-Offs & Calibration Diagnostics** SVG.

**Full-Viewport Capture (`step-01.png`):**

![Step 1: Run Multi-Backbone Calibration (minilm + bge-base) and inspect inline Plate C4](../media/08-calibration-and-epistemic-bedrock/step-01.png)

#### Zoomed Verification Reading (2×): Multi-Backbone Calibration Telemetry & Cross-Backbone Agreement

![Multi-Backbone Calibration Telemetry & Cross-Backbone Agreement](../media/08-calibration-and-epistemic-bedrock/zoom-01-calibration-summary-tables.png)

> Loaded 3 traces in 4.42s (int8 cached ONNX); minilm_vs_bge-base pass=4/13, ρ=0.5412, T1=3/4.

#### Zoomed Verification Reading (2×): Plate C4 · Encoder Trade-Offs & Calibration Diagnostics (Inline SVG)

![Plate C4 · Encoder Trade-Offs & Calibration Diagnostics (Inline SVG)](../media/08-calibration-and-epistemic-bedrock/zoom-01-calibration-c4-plate.png)

> Pairs cross-backbone invariance tiers with adaptive vs. fixed calibration posture and exportable C4 SVG / JSON report.

**How to Verify Your Reading:** Multi-backbone calibration completes cleanly on local ONNX weights, reporting exact cross-backbone Spearman `ρ`, pass counts (`/13`), Tier-1 dense agreement (`/4`), and rendering Plate C4 inline with JSON & SVG downloads.

### Step 2: Inspect Epistemic Bedrock Plate C1 (applicability) enforcing 3-way hatched n/a conservation

1. Open `samples/scotus_bruen_oral_argument.json` from **`01 · Corpus & Ingest`**, switch to **`Lens Plate (27)`**, and select **`applicability` (`C1`)**.
2. Verify the 3-way applicability conservation layout distinguishing `computed_active`, `sparse_zero`, and hatched Warm-Stone `not_applicable` (`n/a`) cells.

**Full-Viewport Capture (`step-02.png`):**

![Step 2: Inspect Epistemic Bedrock Plate C1 (applicability) enforcing 3-way hatched n/a conservation](../media/08-calibration-and-epistemic-bedrock/step-02.png)

#### Zoomed Verification Reading (2×): Plate C1 · Stability Tiers & 3-Way Applicability Conservation

![Plate C1 · Stability Tiers & 3-Way Applicability Conservation](../media/08-calibration-and-epistemic-bedrock/zoom-02-bedrock-c1-applicability.png)

> Enforces computed_active + not_applicable + sparse_zero == M so structurally undefined descriptors render hatched n/a instead of 0.00.

**How to Verify Your Reading:** Plate C1 enforces `computed_active + not_applicable + sparse_zero == M` with zero silent `0.00` imputation.

### Step 3: Inspect Epistemic Bedrock Plate C2 (placebos): Origin-Stratified Echoes & Two-Axis Phase Plane

1. Switch the active lens from `applicability` to **`placebos` (`C2`)**.
2. Inspect origin-stratified lag-echo rows (`t = 1..4`) alongside the Two-Axis `(Cohesion, Directionality)` Phase Plane and Q7 `α_95%` upper bound.

**Full-Viewport Capture (`step-03.png`):**

![Step 3: Inspect Epistemic Bedrock Plate C2 (placebos): Origin-Stratified Echoes & Two-Axis Phase Plane](../media/08-calibration-and-epistemic-bedrock/step-03.png)

#### Zoomed Verification Reading (2×): Plate C2 · LOTO Causal Echo & Placebo Phase Plane

![Plate C2 · LOTO Causal Echo & Placebo Phase Plane](../media/08-calibration-and-epistemic-bedrock/zoom-03-bedrock-c2-placebos.png)

> Exposes Simpson’s Paradox in pooled lag-echoes and separates reversible topic Cohesion from directional peer uptake.

**How to Verify Your Reading:** Plate C2 renders origin-stratified rows and separates reversible topic Cohesion from causal directional peer uptake.

## Notes & Troubleshooting

- Select `fp32` whenever running cross-backbone calibration so ONNX `int8` `DynamicQuantizeLinear` batch-coupling jitter (`max_diff ≈ 0.025`) is reduced to exact `0.0`.
- Raise `--max-traces` (or run `scripts/run_full_corpus_benchmark.py`) for full 975-trace statistical power.

---

[← 07 · Comparative A/B, Synced Diff & Session Matrix](07-comparative-ab-and-multi-run-matrix.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#08-calibration-and-epistemic-bedrock) | [09 · 14-Paper Author Receipts & Plate R1 Ledger →](09-14-paper-replications-and-monographs.md)
