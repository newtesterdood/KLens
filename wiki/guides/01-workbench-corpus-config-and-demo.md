# 01 · Corpus Atlas, CLI Config & 6-Agent Demo

[← Home](../Home.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#01-workbench-corpus-config-and-demo) | [02 · 3D Journey, 2D Folio & Artifact Exports →](02-3d-journey-and-2d-folio-surfaces.md)

**Full Title:** Act 0 Corpus Atlas, CLI-First Run Configuration, Dusk Theme & 6-Agent Demo  
**Runtime / Dataset:** `klens ui (hybrid/minilm · adaptive)`  
**Research Basis:** Unified Research Workbench (klens ui) · Shared CLI-First Config · Archival Cotton / Dusk Folio  
**Recorded Walkthrough Video:** [`walkthrough.mp4`](../media/01-workbench-corpus-config-and-demo/walkthrough.mp4) (603 KB, `1440×900` H.264)

## Prerequisites

- Install KLens with pure-CPU ONNX encoders: `pip install -e ".[semantic]"` (or activate `.venv`).
- Launch the Unified Research Workbench: `klens ui` (or `klens serve --port 8765`).

## Walkthrough Video

<video src="../media/01-workbench-corpus-config-and-demo/walkthrough.mp4" controls preload="metadata" width="100%"></video>

*Direct link:* [Open `walkthrough.mp4`](../media/01-workbench-corpus-config-and-demo/walkthrough.mp4)

## Original Source Research & References

- **[Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis](https://arxiv.org/abs/2608.05956)** — Nuzhat Khan and Indrakshi Dey (2026) (`arXiv:2608.05956 [cs.MA]`) · Modules: `spectral.py, vis_spectrum.py, vis_basins.py`
- **[Understanding Agent Scaling in LLM-Based Multi-Agent Systems via Diversity](https://arxiv.org/abs/2602.03794)** — Yingxuan Yang, Chengrui Qu, Muning Wen, Laixi Shi, Ying Wen, Weinan Zhang, Adam Wierman, and Shangding Gu (2026) (`arXiv:2602.03794`) · Modules: `channels.py, spectral.py, vis_leverage.py`
- **Foundational Lineage · Generalized Fisheye Views** — Furnas (1986), CHI '86:16–23 (DOI:10.1145/22339.22342) (`1 classical works`) · Modules: `bundle.py, ui_assets/core/doi.js`
- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)

## What This Study Tests (Plain-English Intuition)

Before analyzing a Supreme Court argument, FOMC meeting, or multi-agent LLM debate, you need a single reproducible workspace where every interactive knob maps 1:1 to a deterministic CLI invocation and where you can verify your local ONNX encoders and visual surfaces in seconds. This walkthrough boots the Unified Research Workbench (`klens ui`), filters the 31-transcript Corpus Atlas, executes the built-in 6-agent reference demo, switches between Archival Cotton Daylight and Dusk Folio, and opens the live Instrumentation & Visual Justification drawer.

## Why the Math Works (Mechanism & Formula Breakdown)

- **CLI-First Parameter Binding:** Every Workbench selector (`--encoder`, `--backbone`, `--threshold-mode`, `--precision`, `--calibration-dir`, `--hierarchical`, `--proposition`) writes straight into `AnalysisRequest` and synthesizes the exact shell command in `#atlas-cli-preview`, eliminating drift between GUI exploration and headless batch runs.
- **Per-Trace RMS Hybrid Semantic + NLI Default (`--encoder hybrid`):** Combines `all-MiniLM-L6-v2` semantic embeddings with pure-CPU ONNX `DeBERTa-v3-xsmall` NLI stance polarity scaled to a target RMS ratio `r = 0.266`, preventing narrow-cone anisotropy from distorting stance leverage.
- **Instrument Justification Contract (`GET /api/v1/catalog`):** Every surface and analytical plate declares its Mathematical Invariant, perceptual rationale, visual channel mapping, known blind spots, and author validation check directly in the UI.

## How to Read the Visual Evidence

- **Config Pill & CLI Bar (Step 1):** Confirm `hybrid/minilm · adaptive` appears in the masthead pill and updates immediately as you expand Advanced Certification Flags.
- **Session Run Tray (Step 2):** After clicking `▶ Run Demo`, each analyzed run persists as a chip displaying encoder tag, `|λ₂|`, `K*`, and 1-click `A` / `B` pins for instant comparison.
- **Dusk Folio & Justification Drawer (Step 3):** Toggling `☾ Dusk` re-themes both the Workbench shell and embedded stage seamlessly while the drawer links straight back to the underlying paper cards.

## What Would Falsify This Result

> If `▶ Run Demo` returns non-finite `|λ₂|` or `K*`, logs HTTP 4xx/5xx errors, or fails to synchronize `#atlas-cli-preview` when configuration controls change, halt before trusting downstream multi-trace studies.

## Verified Readings Summary

| Metric | Measured Value |
|---|---|
| `corpus_filter_result` | `2 / 31 transcripts shown` |
| `config_pill` | `hybrid/minilm · adaptive` |
| `demo_title` | `KLens Reference 6-Agent Debate Demo` |
| `demo_lambda_2` | `0.6293` |
| `demo_t_cert` | `7` |
| `demo_k_star` | `2.4124` |
| `demo_encoder` | `hybrid` |

## Step-by-Step Manual Reproduction

### Step 1: Filter the Act 0 Corpus Atlas, expand CLI-First Advanced Flags, and verify live CLI parity

1. In **`01 · Corpus & Ingest`**, click the **`Political`** domain filter and type `1992` in the corpus search box.
2. Expand **`Advanced Analysis, Certification & Cast Flags`** inside the **CLI-First Run Configuration** bar.
3. Inspect the live synchronized CLI preview at the bottom of the config bar (`klens ui ...`) and confirm `Copy CLI` copies it verbatim.

**Full-Viewport Capture (`step-01.png`):**

![Step 1: Filter the Act 0 Corpus Atlas, expand CLI-First Advanced Flags, and verify live CLI parity](../media/01-workbench-corpus-config-and-demo/step-01.png)

#### Zoomed Verification Reading (2×): CLI-First Run Configuration & Live Command Preview

![CLI-First Run Configuration & Live Command Preview](../media/01-workbench-corpus-config-and-demo/zoom-01-cli-config-plate.png)

> Shared Workbench configuration (hybrid/minilm · adaptive) syncing live to copyable CLI: klens ui samples/boardroom_deadlock_polarization.jsonl

#### Zoomed Verification Reading (2×): Filtered Political Corpus Card (1992 Bush–Clinton–Perot)

![Filtered Political Corpus Card (1992 Bush–Clinton–Perot)](../media/01-workbench-corpus-config-and-demo/zoom-01-filtered-corpus-card.png)

> Domain filter ("Political") + search ("1992") narrows corpus (2 / 31 transcripts shown) with 1-click Open 3D Journey, Open Folio, Pin A, and Pin B.

**How to Verify Your Reading:** Corpus count narrows cleanly to the 1992 Bush–Clinton–Perot transcripts, Config pill reads `hybrid/minilm · adaptive`, and `#atlas-cli-preview` updates instantaneously.

### Step 2: Click ▶ Run Demo to verify environment, launch 3D Journey inline, and populate Session Run Tray

1. Collapse the config plate via **`Config:`** in the masthead if desired, then click **`▶ Run Demo`**.
2. Wait for the 6-agent AI safety consensus demo to finish and open inline inside **`02 · Inspect & Playback`** on **3D Journey**.
3. Inspect the newly revealed **Session Run Tray** chip showing encoder tag, `|λ₂|`, `K*`, and `A` / `B` pin buttons.

**Full-Viewport Capture (`step-02.png`):**

![Step 2: Click ▶ Run Demo to verify environment, launch 3D Journey inline, and populate Session Run Tray](../media/01-workbench-corpus-config-and-demo/step-02.png)

#### Zoomed Verification Reading (2×): Persistent Session Run Tray Telemetry Chip

![Persistent Session Run Tray Telemetry Chip](../media/01-workbench-corpus-config-and-demo/zoom-02-session-run-tray.png)

> Live 6-agent reference demo chip (KLens Reference 6-Agent Debate Demo run · |λ₂| 0.63 · K* 2.41 A B) with 1-click Pin A / Pin B and Compare A ↔ B.

#### Zoomed Verification Reading (2×): 3D Journey Map — 6-Agent Reference Consensus Debate

![3D Journey Map — 6-Agent Reference Consensus Debate](../media/01-workbench-corpus-config-and-demo/zoom-02-demo-3d-stage.png)

> Embedded 3D Journey potential wells rendered at Archival Cotton Daylight for KLens Reference 6-Agent Debate Demo.

**How to Verify Your Reading:** 6-agent demo loads on **3D Journey** with finite `|λ₂|`, `T_cert`, and `K*` displayed in the **Session Run Tray** and zero browser console errors.

### Step 3: Toggle Dusk Folio theme and open the Instrumentation & Visual Justification drawer

1. Click **`☾ Dusk`** in the top-right masthead to switch both the Workbench chrome and embedded 3D Journey to **Dusk Folio**.
2. Expand **`Instrumentation & Visual Justification · 3D Journey Map`** above the stage to audit the view's Mathematical Invariant, Visual Channels, Blind Spots, Author Validation Check, and clickable paper chips.

**Full-Viewport Capture (`step-03.png`):**

![Step 3: Toggle Dusk Folio theme and open the Instrumentation & Visual Justification drawer](../media/01-workbench-corpus-config-and-demo/step-03.png)

#### Zoomed Verification Reading (2×): Dusk Folio · Instrumentation & Visual Justification Drawer

![Dusk Folio · Instrumentation & Visual Justification Drawer](../media/01-workbench-corpus-config-and-demo/zoom-03-dusk-justification-drawer.png)

> Instrumentation & Visual Justification · 3D Journey Map · Causal Potential Wells — exposes Mathematical Invariant, Why This Representation, Visual Channels, Blind Spots, Author Check, and clickable paper jumps.

**How to Verify Your Reading:** Surface tokens switch smoothly to Dusk Folio (`#151412`), and the justification drawer displays all 5 contract cells plus clickable paper jump chips.

## Notes & Troubleshooting

- If `hybrid` falls back to `tfidf` in an offline environment without cached Hugging Face ONNX weights, the encoder tag in the Session Run Tray explicitly shows `tfidf`—never silently claiming ONNX NLI.
- Every configuration parameter in the Workbench maps 1:1 to `klens ui` / `klens run` CLI flags (see Guide 11).

---

[← Home](../Home.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#01-workbench-corpus-config-and-demo) | [02 · 3D Journey, 2D Folio & Artifact Exports →](02-3d-journey-and-2d-folio-surfaces.md)
