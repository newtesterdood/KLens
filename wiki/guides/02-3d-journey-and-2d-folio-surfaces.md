# 02 · 3D Journey, 2D Folio & Artifact Exports

[← 01 · Corpus Atlas, CLI Config & 6-Agent Demo](01-workbench-corpus-config-and-demo.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#02-3d-journey-and-2d-folio-surfaces) | [03 · Geometric Triad, Chairs & Spectral Leverage →](03-triad-dissent-and-procedural-chairs.md)

**Full Title:** 3D Journey Potential Wells, 2D Folio Broadsheet, Furnas Observatory & Artifact Exports  
**Runtime / Dataset:** `hybrid/minilm · samples/debate_bush_clinton_perot_1992_full.json`  
**Research Basis:** Boltzmann Potential Wells · Quote-Grounded Round Tomograph · Furnas DOI Observatory  
**Recorded Walkthrough Video:** [`walkthrough.mp4`](../media/02-3d-journey-and-2d-folio-surfaces/walkthrough.mp4) (880 KB, `1440×900` H.264)

## Prerequisites

- KLens Workbench running at `http://127.0.0.1:8765` with default `hybrid/minilm · adaptive` config.
- Sample dataset `samples/debate_bush_clinton_perot_1992_full.json` (`137` verbatim turns, `10` rounds) indexed in `01 · Corpus & Ingest`.

## Walkthrough Video

<video src="../media/02-3d-journey-and-2d-folio-surfaces/walkthrough.mp4" controls preload="metadata" width="100%"></video>

*Direct link:* [Open `walkthrough.mp4`](../media/02-3d-journey-and-2d-folio-surfaces/walkthrough.mp4)

## Original Source Research & References

- **[Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis](https://arxiv.org/abs/2608.05956)** — Nuzhat Khan and Indrakshi Dey (2026) (`arXiv:2608.05956 [cs.MA]`) · Modules: `spectral.py, vis_spectrum.py, vis_basins.py`
- **[The Sound of Silence in Social Networks](https://arxiv.org/abs/2410.19685)** — Jesús Aranda, Juan Francisco Díaz, David Gaona, and Frank Valencia (2024) (`arXiv:2410.19685`) · Modules: `state.py, calibration/placebos.py`
- **[Multi-Agent, Multi-Scale Systems with the Koopman Operator](https://arxiv.org/abs/2506.15589)** — Craig Bakker (2025) (`arXiv:2506.15589 [math.DS]`) · Modules: `spectral.py, stream.py`
- **Foundational Lineage · Generalized Fisheye Views** — Furnas (1986), CHI '86:16–23 (DOI:10.1145/22339.22342) (`1 classical works`) · Modules: `bundle.py, ui_assets/core/doi.js`
- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)

## What This Study Tests (Plain-English Intuition)

No single view can show both continuous coalition gravity and sentence-by-sentence textual accountability at once. KLens solves this by projecting the same immutable state tensor `Z` onto peer interactive surfaces: **3D Journey** sculpts continuous Boltzmann potential wells showing where coalitions attract and where plasmodial veins bridge or oppose, while **2D Folio** binds every spectral spike and Voice Glyph directly to the verbatim quote that triggered it. This walkthrough inspects the full 1992 Bush–Clinton–Perot verbatim transcript across Journey, Folio, Observatory, and Exports.

## Why the Math Works (Mechanism & Formula Breakdown)

- **Causal Additive Boltzmann Potential (`V(x, z) = -ln(ρ + ε)`):** Projects speakers onto online Procrustes-aligned `(PC1, PC2)` coordinates and carves continuous density wells without round-to-round cluster ID jitter or future leakage.
- **Epistemic Silence Distinction (`spoken_mask <= present_mask`):** Implements `SilencePolicy.GATED` (motivated by Aranda et al., `2410.19685`): speakers who spoke this round render with solid mineral ink cores, while silent carry-forward listeners render as hollow dotted `SOM+` rings without fabricating ego-motion velocity.
- **Shared Immutable State & Dual-Stream Export:** Every surface (`journey`, `folio`, `workbench`, `monograph`) and every export in **Exports ▾** reads from the same `.klens.json` + read-only `.Z.npz` analysis artifact.

## How to Read the Visual Evidence

- **3D Journey Wells (Step 1):** Deep basins indicate dense coalition agreement; elevated rim trajectories and crimson opposition veins isolate **Ross Perot** outside the Bush–Clinton bilateral axis.
- **2D Folio Broadsheet & Round Tomograph (Step 2):** Read the Orrery, Voice Glyphs, and chronological Round Tomograph side by side to trace each spectral inflection back to the exact spoken paragraph.
- **Exports ▾ Popover (Step 3):** Confirms zero-CDN standalone HTML (Journey/Folio/Observatory), 27-style Archival plates (`SVG`/`PNG`/`PDF`), Conformal CSV, `.klens.json`, `.Z.npz`, and Walkthrough MP4 are all generated from the active run.

## What Would Falsify This Result

> If switching between 3D Journey, 2D Folio, and Observatory alters speaker counts, round counts, or terminal `|λ₂|` / `K*`, or if silent rounds render as solid spoken cores, the shared state contract (`ADR-001`) has diverged.

## Verified Readings Summary

| Metric | Measured Value |
|---|---|
| `transcript` | `samples/debate_bush_clinton_perot_1992_full.json` |
| `speakers` | `7` |
| `rounds` | `10` |
| `lambda_2` | `0.9573` |
| `t_cert` | `69` |
| `k_star` | `3.8361` |
| `spread_final` | `0.7588` |
| `regime` | `SLOW_CONVERGENCE` |

## Step-by-Step Manual Reproduction

### Step 1: Open 1992 Bush–Clinton–Perot (Full Verbatim) inline on the 3D Journey Map

1. Search `1992` in **`01 · Corpus & Ingest`** and click **`Open 3D Journey`** on *1992 Presidential Debate (Full Verbatim)*.
2. Inspect the causal 3D Boltzmann potential wells, plasmodial veins, and speaker trajectories inline inside **`02 · Inspect & Playback`**.

**Full-Viewport Capture (`step-01.png`):**

![Step 1: Open 1992 Bush–Clinton–Perot (Full Verbatim) inline on the 3D Journey Map](../media/02-3d-journey-and-2d-folio-surfaces/step-01.png)

#### Zoomed Verification Reading (2×): Inspect Stage Surface Switcher & Run Telemetry

![Inspect Stage Surface Switcher & Run Telemetry](../media/02-3d-journey-and-2d-folio-surfaces/zoom-01-journey-toolbar-tray.png)

> Active run: 1992 St. Louis Presidential Debate: Bush, Clinton & Perot (Full Verbatim Transcript) (|λ₂|=0.957, T_cert=69r, K*=3.84).

#### Zoomed Verification Reading (2×): 3D Journey Boltzmann Topological Potential Wells

![3D Journey Boltzmann Topological Potential Wells](../media/02-3d-journey-and-2d-folio-surfaces/zoom-01-journey-3d-wells.png)

> Causal Procrustes-locked 3D potential relief with plasmodial bridge/oppose veins and interactive timeline playback.

**How to Verify Your Reading:** 3D Journey renders all 7 voices across 10 rounds (`137` verbatim turns) with smooth WebGL potential wells and Ross Perot displaced from the Bush–Clinton axis.

### Step 2: Switch inline to 2D Folio Broadsheet & Round Tomograph for quote-grounded auditing

1. Click **`2D Folio`** in the `02 · Inspect & Playback` toolbar.
2. Examine the Archival Cotton Broadsheet, Orrery, Voice Glyphs (solid spoken core vs. hollow dotted `SOM+` silent carry-forward), and quote-grounded Round Tomograph.

**Full-Viewport Capture (`step-02.png`):**

![Step 2: Switch inline to 2D Folio Broadsheet & Round Tomograph for quote-grounded auditing](../media/02-3d-journey-and-2d-folio-surfaces/step-02.png)

#### Zoomed Verification Reading (2×): 2D Folio Archival Cotton Broadsheet & Orrery

![2D Folio Archival Cotton Broadsheet & Orrery](../media/02-3d-journey-and-2d-folio-surfaces/zoom-02-folio-broadsheet-top.png)

> Pairs Voice Glyphs, Orrery, and quote-grounded Round Tomograph directly with verbatim 1992 debate utterances.

**How to Verify Your Reading:** 2D Folio binds every round inflection directly to verbatim transcript text while displaying identical `|λ₂|`, `T_cert`, and `K*` telemetry from the shared `.klens.json` artifact.

### Step 3: Inspect Furnas 3D+2D Observatory and open the Exports popover (HTML, SVG/PNG/PDF, CSV, Z.npz, MP4)

1. Click **`Observatory`** to inspect the Furnas 3D+2D WebGL fisheye workbench.
2. Click **`Exports ▾`** in the toolbar to open the top-layer export menu covering standalone HTML, 27-style SVG/PNG/PDF plates, Conformal CSV, `.klens.json`, `.Z.npz`, and Walkthrough MP4.

**Full-Viewport Capture (`step-03.png`):**

![Step 3: Inspect Furnas 3D+2D Observatory and open the Exports popover (HTML, SVG/PNG/PDF, CSV, Z.npz, MP4)](../media/02-3d-journey-and-2d-folio-surfaces/step-03.png)

#### Zoomed Verification Reading (2×): Top-Layer Exports Popover (Zero-CDN HTML, 27 Plates, Bundles & MP4)

![Top-Layer Exports Popover (Zero-CDN HTML, 27 Plates, Bundles & MP4)](../media/02-3d-journey-and-2d-folio-surfaces/zoom-03-exports-popover.png)

> Exposes 1-click downloads for standalone Journey/Folio/Observatory HTML, Conformal CSV, .klens.json, .Z.npz, SVG/PNG/PDF plates, and MP4.

**How to Verify Your Reading:** Observatory mounts cleanly and the **Exports ▾** popover populates valid download links for HTML, CSV, `.klens.json`, `.Z.npz`, SVG/PNG/PDF plates, and MP4.

## Notes & Troubleshooting

- Click **Pop Out ↗** in the toolbar whenever you want full-viewport interaction inside 3D Journey, 2D Folio, or Observatory.
- Inside 3D Journey, open the **Scale** popover to switch live between `log` (Boltzmann), `linear`, and `absolute` well relief.

---

[← 01 · Corpus Atlas, CLI Config & 6-Agent Demo](01-workbench-corpus-config-and-demo.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#02-3d-journey-and-2d-folio-surfaces) | [03 · Geometric Triad, Chairs & Spectral Leverage →](03-triad-dissent-and-procedural-chairs.md)
