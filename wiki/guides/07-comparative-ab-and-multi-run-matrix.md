# 07 · Comparative A/B, Synced Diff & Session Matrix

[← 06 · Counterfactual Steering (Z.npz) & Re-Run](06-counterfactual-steering-and-rerun.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#07-comparative-ab-and-multi-run-matrix) | [08 · Multi-Backbone Calibration & Epistemic Bedrock →](08-calibration-and-epistemic-bedrock.md)

**Full Title:** Comparative A/B Workbench, Same-Trace Config Sweeps, Synced 27-Lens Diff & Session Matrix  
**Runtime / Dataset:** `hybrid/minilm + tfidf · 1992 vs. 1960 & Same-Trace Config Sweep`  
**Research Basis:** Backbone-Invariant Centered K*_delta (2602.03794) · Controlled A/B Diffing · Multi-Run Session Matrix  
**Recorded Walkthrough Video:** [`walkthrough.mp4`](../media/07-comparative-ab-and-multi-run-matrix/walkthrough.mp4) (928 KB, `1440×900` H.264)

## Prerequisites

- KLens Workbench open on tab **`03 · Compare`**.
- Bundled samples `debate_bush_clinton_perot_1992.json` and `debate_kennedy_nixon_1960.json`.

## Walkthrough Video

<video src="../media/07-comparative-ab-and-multi-run-matrix/walkthrough.mp4" controls preload="metadata" width="100%"></video>

*Direct link:* [Open `walkthrough.mp4`](../media/07-comparative-ab-and-multi-run-matrix/walkthrough.mp4)

## Original Source Research & References

- **[Understanding Agent Scaling in LLM-Based Multi-Agent Systems via Diversity](https://arxiv.org/abs/2602.03794)** — Yingxuan Yang, Chengrui Qu, Muning Wen, Laixi Shi, Ying Wen, Weinan Zhang, Adam Wierman, and Shangding Gu (2026) (`arXiv:2602.03794`) · Modules: `channels.py, spectral.py, vis_leverage.py`
- **[Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis](https://arxiv.org/abs/2608.05956)** — Nuzhat Khan and Indrakshi Dey (2026) (`arXiv:2608.05956 [cs.MA]`) · Modules: `spectral.py, vis_spectrum.py, vis_basins.py`
- **[Conformal Koopman Certificates for Nonlinear Multi-Agent Consensus on Time-Evolving Graphs](https://arxiv.org/abs/2610.28285)** — Indrakshi Dey and Nicola Marchetti (2026) (`arXiv:2610.28285`) · Modules: `spectral.py, vis_conformal.py, evidence.py`
- **Foundational Lineage · Representational Congruence** — Mantel (1967), Cancer Research 27(2):209–220; Kriegeskorte, Mur & Bandettini (2008), Front. Syst. Neurosci. 2:4; Kornblith, Norouzi, Lee & Hinton (2019), ICML 2019 (PMLR 97:3519–3529) (`3 classical works`) · Modules: `calibration/congruence.py, calibration/descriptors.py`
- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)

## What This Study Tests (Plain-English Intuition)

Single-transcript dashboards invite confirmation bias: is `K* = 3.7` high or low, and did changing from lexical TF-IDF to Hybrid ONNX alter the dynamical verdict? **`03 · Compare`** turns KLens into a controlled A/B laboratory with three modes (**Two Corpus Traces**, **Same Trace · Two Configs**, and **Pinned Session Runs**), aligned trajectory overlays, lockstep 27-lens round scrubbing, and a sortable Multi-Run Session Matrix.

## Why the Math Works (Mechanism & Formula Breakdown)

- **Backbone-Invariant Centered Channels (`K*_delta`, `channels.py`):** Raw uncentered `K*` shifts with embedding cone anisotropy across backbones (`AnisoCos` from `+0.088` on MiniLM to `+0.729` on E5). Comparing centered `ΔK*_delta` alongside `Δ|λ₂|`, `ΔT_cert`, `ΔT_CK`, `ΔRMS Spread`, and `ΔFCR` isolates true dynamical differences.
- **Automated Epistemic Guards (`POST /api/v1/compare`):** Emits explicit warnings whenever Run A and Run B differ in cast size (`N_A ≠ N_B`), horizon length, or encoder backend so cross-trace deltas are never misread.
- **Synchronized Round-Indexed Visual Diff:** Requests round-sliced SVGs (`?round_idx=k`) for both runs in parallel on any of the 27 lenses (or mounts Dual 3D Journey / Dual 2D Folio iframes) with live mathematical rationale.

## How to Read the Visual Evidence

- **Delta KPIs & Aligned Overlay (Step 1):** Green/red delta sign conventions automatically invert where lower is better (`|λ₂|`, `T_cert`, `T_CK`, `Spread`, `FCR`). Click `Spread D(t)`, `|λ₂(t)|`, or `K*(t)` to compare trajectories directly.
- **Synced Visual Diff (Step 2):** Scrub or click `◀ Prev` / `▶ Step` / `Next ▶` to watch both deliberations evolve in lockstep; expand **Why Directed Paths for Side-by-Side Diff?** to audit lens blind spots.
- **Same-Trace Sweep & Session Matrix (Step 3):** Hold one debate fixed while sweeping `hybrid/minilm` vs. `tfidf`, then sort all session runs by `|λ₂|` or `K*` and click **Export Matrix CSV**.

## What Would Falsify This Result

> Running **Same Trace · Two Configs** with identical configs must yield `Δ = 0.000` across every KPI; comparing traces with mismatched cast sizes must surface an explicit Epistemic Guard rather than silently comparing raw uncentered `K*`.

## Verified Readings Summary

| Metric | Measured Value |
|---|---|
| `ab_verdict` | `1960 Kennedy-Nixon compresses perspective dimensionality relative to 1992 Bush-Clinton-Perot (ΔK*_delta = -1.12, Polyphonic Exploration → Polyphonic Exploration).` |
| `ab_delta_k_delta` | `-1.1223` |
| `ab_delta_lambda_2` | `-0.0439` |
| `synced_round_label` | `Round 4 / 5` |
| `config_sweep_verdict` | `Comparable perspective dimensionality between A (hybrid/minilm, adaptive) and B (tfidf/bge-base, adaptive) (ΔK*_delta = -0.33, regimes: Polyphonic Exploration vs Polyphonic Exploration).` |
| `matrix_rows` | `3` |

## Step-by-Step Manual Reproduction

### Step 1: Compare Two Corpus Traces (1992 vs. 1960) with Delta KPIs, Epistemic Guards & Aligned |λ₂(t)| Overlay

1. In **`03 · Compare`**, keep **Two Corpus Traces (A vs. B)** selected, pick *1992 Bush–Clinton–Perot* as Run A and *1960 Kennedy–Nixon* as Run B, enter display labels, and click **`Run Comparative Analysis`**.
2. Inspect the 6 Delta KPI cards (`K*_delta`, `|λ₂|`, `T_cert`, `T_CK`, `RMS Spread`, `FCR`), Verdict banner, automatic **Epistemic Guards**, and toggle the **Aligned Trajectory Overlay** to **`|λ₂(t)|`**.

**Full-Viewport Capture (`step-01.png`):**

![Step 1: Compare Two Corpus Traces (1992 vs. 1960) with Delta KPIs, Epistemic Guards & Aligned |λ₂(t)| Overlay](../media/07-comparative-ab-and-multi-run-matrix/step-01.png)

#### Zoomed Verification Reading (2×): Comparative Delta KPI Strip (K*_delta, |λ₂|, T_cert, T_CK, RMS Spread, FCR)

![Comparative Delta KPI Strip (K*_delta, |λ₂|, T_cert, T_CK, RMS Spread, FCR)](../media/07-comparative-ab-and-multi-run-matrix/zoom-01-compare-kpi-verdict.png)

> Verdict: 1960 Kennedy-Nixon compresses perspective dimensionality relative to 1992 Bush-Clinton-Perot (ΔK*_delta = -1.12, Polyphonic Exploration → Polyphonic Exploration). · ΔK*_delta=-1.122, Δ|λ₂|=-0.044.

#### Zoomed Verification Reading (2×): Aligned Trajectory Overlay SVG — |λ₂(t)| (Run A vs. Run B)

![Aligned Trajectory Overlay SVG — |λ₂(t)| (Run A vs. Run B)](../media/07-comparative-ab-and-multi-run-matrix/zoom-01-compare-overlay-svg.png)

> Overlays round-by-round spectral stability across both deliberations with synchronized vertical round cursor.

**How to Verify Your Reading:** Delta KPI cards show signed deltas (`A → B`), Epistemic Guards flag any cast-size difference (`N_A = 7` vs. `N_B = 6`), and the overlay plots both traces on a shared round axis.

### Step 2: Scrub Synced 27-Lens Visual Diff (paths) in lockstep with Side-by-Side Lens Justification drawer

1. Scroll to **Synced Visual Diff**, switch the lens selector to **`paths`**, click **`◀ Prev`** to scrub both runs in lockstep, and expand **`Why Directed Paths for Side-by-Side Diff?`**.

**Full-Viewport Capture (`step-02.png`):**

![Step 2: Scrub Synced 27-Lens Visual Diff (paths) in lockstep with Side-by-Side Lens Justification drawer](../media/07-comparative-ab-and-multi-run-matrix/step-02.png)

#### Zoomed Verification Reading (2×): Synced Dual-Run SVG Visual Diff (Round 4 / 5 · paths)

![Synced Dual-Run SVG Visual Diff (Round 4 / 5 · paths)](../media/07-comparative-ab-and-multi-run-matrix/zoom-02-synced-visual-diff.png)

> Advances Run A and Run B plates synchronously with inline mathematical justification and 1-click Dual 3D Journey / Dual 2D Folio toggle.

**How to Verify Your Reading:** Synced Visual Diff advances Run A and Run B plates synchronously (`Round 4 / 5`) with the lens's mathematical justification inline.

### Step 3: Run Same Trace · Two Configs sweep (hybrid/minilm vs. tfidf) and sort the Multi-Run Session Matrix

1. Switch **Comparison Mode** to **`Same Trace · Two Configs`**, run `debate_bush_clinton_perot_1992.json` comparing `hybrid/minilm` (Config A) vs. `tfidf` (Config B), then scroll to the **Multi-Run Session Matrix** and click **`|λ₂| ↕`** to sort all session runs.

**Full-Viewport Capture (`step-03.png`):**

![Step 3: Run Same Trace · Two Configs sweep (hybrid/minilm vs. tfidf) and sort the Multi-Run Session Matrix](../media/07-comparative-ab-and-multi-run-matrix/step-03.png)

#### Zoomed Verification Reading (2×): Sortable Multi-Run Session Matrix (3 runs, sorted by |λ₂|)

![Sortable Multi-Run Session Matrix (3 runs, sorted by |λ₂|)](../media/07-comparative-ab-and-multi-run-matrix/zoom-03-multi-run-matrix.png)

> Aggregates every analyzed and compared run in the session with sort controls, Pin A/B buttons, and 1-click Matrix CSV export.

**How to Verify Your Reading:** Same-Trace Config Sweep populates both runs cleanly into the sortable Multi-Run Session Matrix with working **Export Matrix CSV** and **Export JSON** buttons.

## Notes & Troubleshooting

- Use `--exclude-speakers` (e.g., `Jim Lehrer, Howard K. Smith`) whenever you want to compare candidate dynamics with moderators stripped identically from both runs.

---

[← 06 · Counterfactual Steering (Z.npz) & Re-Run](06-counterfactual-steering-and-rerun.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#07-comparative-ab-and-multi-run-matrix) | [08 · Multi-Backbone Calibration & Epistemic Bedrock →](08-calibration-and-epistemic-bedrock.md)
