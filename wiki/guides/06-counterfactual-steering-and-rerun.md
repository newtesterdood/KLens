# 06 · Counterfactual Steering (Z.npz) & Re-Run

[← 05 · Integrity, Belief Engine NLI, Channels & Geometry](05-integrity-belief-engine-and-nli-stance.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#06-counterfactual-steering-and-rerun) | [07 · Comparative A/B, Synced Diff & Session Matrix →](07-comparative-ab-and-multi-run-matrix.md)

**Full Title:** Counterfactual Steering Simulator (Read-Only Z.npz), Re-Run w/ Config & Narrative Synthesis  
**Runtime / Dataset:** `hybrid/minilm → tfidf/fixed · samples/debate_bush_clinton_perot_1992.json`  
**Research Basis:** Read-Only State Counterfactual (shortcut) · Non-Destructive Config Iteration · NNLS Conic Synthesis (narrative)  
**Recorded Walkthrough Video:** [`walkthrough.mp4`](../media/06-counterfactual-steering-and-rerun/walkthrough.mp4) (837 KB, `1440×900` H.264)

## Prerequisites

- KLens Workbench running with `hybrid/minilm · adaptive`.
- Sample dataset `samples/debate_bush_clinton_perot_1992.json`.

## Walkthrough Video

<video src="../media/06-counterfactual-steering-and-rerun/walkthrough.mp4" controls preload="metadata" width="100%"></video>

*Direct link:* [Open `walkthrough.mp4`](../media/06-counterfactual-steering-and-rerun/walkthrough.mp4)

## Original Source Research & References

- **[Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis](https://arxiv.org/abs/2608.05956)** — Nuzhat Khan and Indrakshi Dey (2026) (`arXiv:2608.05956 [cs.MA]`) · Modules: `spectral.py, vis_spectrum.py, vis_basins.py`
- **[Conformal Koopman Certificates for Nonlinear Multi-Agent Consensus on Time-Evolving Graphs](https://arxiv.org/abs/2610.28285)** — Indrakshi Dey and Nicola Marchetti (2026) (`arXiv:2610.28285`) · Modules: `spectral.py, vis_conformal.py, evidence.py`
- **[Echoes of Power: Language Effects and Power Differences in Social Interaction](https://arxiv.org/abs/1112.3670)** — Cristian Danescu-Niculescu-Mizil, Lillian Lee, Bo Pang, and Jon Kleinberg (2012) (`WWW 2012 · pp. 699–708 · DOI:10.1145/2187836.2187931 · arXiv:1112.3670`) · Modules: `calibration/placebos.py`
- **[Belief Engine: Configurable and Inspectable Stance Dynamics in Multi-Agent LLM Deliberation](https://arxiv.org/abs/2605.15343)** — Joshua C. Yang, Maurice Flechtner, Damian Dailisan, and Michiel A. Bakker (2026) (`NeurIPS 2026 / arXiv:2605.15343`) · Modules: `encoders.py, evidence.py, vis_integrity.py`
- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)

## What This Study Tests (Plain-English Intuition)

Once you see a deliberation stagnating (`|λ₂| ≈ 1.0`), the immediate practical question is: *how much earlier would structured mediation have brought the room together, and how sensitive are our conclusions to encoder or threshold choices?* This walkthrough runs a live `<20 ms` counterfactual centroid-blending intervention directly on the cached read-only `.Z.npz` state tensor, clones the trace under `tfidf/fixed` via **Re-Run w/ Config** (auto-pinning A vs. B), and inspects the `narrative` NNLS conic synthesis plate.

## Why the Math Works (Mechanism & Formula Breakdown)

- **Read-Only Counterfactual Shortcut (`POST /api/v1/analyses/{id}/shortcut`):** Applies the deterministic state-space contraction operator `z'_i(t) = z̄(t) + (1 - α)^(t - t₀ + 1) · (z_i(t) - z̄(t))` directly to the immutable `.Z.npz` tensor from onset round `t₀`, recomputing `|λ₂|'`, `T_cert'`, and terminal norm reduction without mutating the archived session.
- **Non-Destructive Parameter Iteration (`POST /api/v1/analyses/{id}/rerun`):** Clones the exact source transcript (or uploaded turns) under updated Run Configuration flags and automatically pins the baseline as **Run A** and the variant as **Run B** in the Session Run Tray.
- **Asymmetric Framing & NNLS Conic Synthesis (`narrative`):** Solves non-negative least squares (`NNLS`) over faction vectors to separate genuine consensus contribution (`% Conclusion Weight`) from lexical overlap via conic angle `sin(θ_k^+)`.

## How to Read the Visual Evidence

- **Counterfactual Simulator (Step 1):** Compare the solid Sienna baseline norm curve against the dashed Sage steered curve after the Ochre `Onset R2` marker; check `Baseline |λ₂| → Steered |λ₂|'` and `Computed in XX ms (read-only Z.npz)`.
- **Auto-Pinned Session Run Tray (Step 2):** Confirm both `hybrid/minilm` (pinned **A**) and `tfidf` (pinned **B**) appear side by side in the tray with distinct `|λ₂|` and `K*` pills.
- **Narrative Plate (Step 3):** Inspect Framing Anchors vs. Co-opted Conceders, catalyst bridge turns, and NNLS conclusion weights.

## What Would Falsify This Result

> If setting `α = 0` alters `|λ₂|` or terminal norm, if simulating steering mutates the stored baseline run's metrics, or if **Re-Run w/ Config** overwrites Run A instead of pinning a distinct Run B, the read-only state invariant is violated.

## Verified Readings Summary

| Metric | Measured Value |
|---|---|
| `blend_alpha` | `0.5000` |
| `shortcut_round` | `2` |
| `base_lambda_2` | `1.0212` |
| `steered_lambda_2` | `0.9625` |
| `base_t_cert` | `999` |
| `steered_t_cert` | `79` |
| `terminal_reduction_pct` | `93.7500` |
| `shortcut_elapsed_ms` | `53.1600` |
| `rerun_tfidf_lambda_2` | `1.0258` |

## Step-by-Step Manual Reproduction

### Step 1: Run live Counterfactual Steering Simulator (α = 0.50, onset R2) on read-only Z.npz

1. Open `samples/debate_bush_clinton_perot_1992.json` inside **`02 · Inspect & Playback`**.
2. Expand **`Counterfactual Steering Simulator (--style shortcut)`**, set **Blend Strength α** to `0.50` and **Intervention Onset Round** to `R2`, and click **`Simulate Steering`**.
3. Inspect the baseline (Sienna) vs. steered (Sage) norm overlay SVG and read `Baseline |λ₂| → Steered`, `T_cert`, `Terminal Norm Δ`, and elapsed milliseconds on read-only `Z.npz`.

**Full-Viewport Capture (`step-01.png`):**

![Step 1: Run live Counterfactual Steering Simulator (α = 0.50, onset R2) on read-only Z.npz](../media/06-counterfactual-steering-and-rerun/step-01.png)

#### Zoomed Verification Reading (2×): Live Counterfactual Steering Diff on Read-Only Z.npz

![Live Counterfactual Steering Diff on Read-Only Z.npz](../media/06-counterfactual-steering-and-rerun/zoom-01-shortcut-simulator-result.png)

> Computed in 53.2 ms: |λ₂| 1.021 → 0.963, T_cert 999r → 79r, Terminal Norm −93.8%.

**How to Verify Your Reading:** Counterfactual Steering returns in `<60 ms` (`read-only Z.npz`), lowering `|λ₂|`, tightening `T_cert`, and reducing terminal disagreement norm cleanly.

### Step 2: Click Re-Run w/ Config (tfidf + fixed) to clone run and auto-pin Run A vs. Run B in Session Tray

1. Open **Config**, switch `--encoder` to `tfidf` and `--threshold-mode` to `fixed`, and click **`Re-Run w/ Config`** in the `02 · Inspect` toolbar.
2. Confirm the **Session Run Tray** retains the baseline `hybrid/minilm` run pinned as **A** and pins the newly computed `tfidf` run as **B**.

**Full-Viewport Capture (`step-02.png`):**

![Step 2: Click Re-Run w/ Config (tfidf + fixed) to clone run and auto-pin Run A vs. Run B in Session Tray](../media/06-counterfactual-steering-and-rerun/step-02.png)

#### Zoomed Verification Reading (2×): Session Run Tray After Re-Run w/ Config (Auto-Pinned A & B)

![Session Run Tray After Re-Run w/ Config (Auto-Pinned A & B)](../media/06-counterfactual-steering-and-rerun/zoom-02-rerun-pinned-tray.png)

> Previous hybrid/minilm run pinned as A (|λ₂|=1.021), new tfidf/fixed run pinned as B (|λ₂|=1.026).

**How to Verify Your Reading:** **Re-Run w/ Config** creates a distinct run ID and auto-pins **A** (`hybrid/minilm`) vs. **B** (`tfidf`) in the Session Run Tray without overwriting Run A.

### Step 3: Inspect Deliberation Narrative & NNLS Conic Synthesis Plate (narrative)

1. Collapse the shortcut drawer, switch to **`Lens Plate (27)`**, and select **`narrative`**.
2. Inspect Framing Anchors vs. Co-opted Conceders, catalyst bridge turns, and NNLS conic `sin(θ)` conclusion weights.

**Full-Viewport Capture (`step-03.png`):**

![Step 3: Inspect Deliberation Narrative & NNLS Conic Synthesis Plate (narrative)](../media/06-counterfactual-steering-and-rerun/step-03.png)

#### Zoomed Verification Reading (2×): Deliberation Narrative — Framing Anchors, Co-opted Conceders & NNLS Conic sin(θ)

![Deliberation Narrative — Framing Anchors, Co-opted Conceders & NNLS Conic sin(θ)](../media/06-counterfactual-steering-and-rerun/zoom-03-narrative-plate.png)

> Quantifies asymmetric framing pull and catalyst bridge turns alongside NNLS conclusion weights and sin(θ) non-overlap.

**How to Verify Your Reading:** Narrative plate renders asymmetric framing bars, opening agenda provenance, and NNLS conic synthesis cleanly.

## Notes & Troubleshooting

- `shortcut` is a deterministic state-space sensitivity operator on cached `.Z.npz` embeddings, not an online LLM prompt-injection pass—it isolates geometric contraction sensitivity without LLM stochasticity.

---

[← 05 · Integrity, Belief Engine NLI, Channels & Geometry](05-integrity-belief-engine-and-nli-stance.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#06-counterfactual-steering-and-rerun) | [07 · Comparative A/B, Synced Diff & Session Matrix →](07-comparative-ab-and-multi-run-matrix.md)
