# 13 · Archival Monographs, Videos & Dual 3D/2D Compare

[← 12 · 2D Folio, Telemetry, Plate C3 & Plate C5](12-spectral-telemetry-congruence-and-provenance-lenses.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#13-archival-monographs-and-dual-surface-compare) | [14 · Complete 27-Lens Visual Atlas →](14-complete-27-lens-visual-atlas.md)

**Full Title:** Live Archival Monographs (Origin + 2610.28285 Receipt) & Dual 3D/2D Surface Compare  
**Runtime / Dataset:** `Surface B Monographs (/api/v1/monograph/origin, --with-receipt) + Dual 3D Journey / 2D Folio Compare`  
**Research Basis:** Surface B Archival Monographs (Origin + 2610.28285) · 1080p Monograph MP4 Compiler · Dual 3D/2D Compare  
**Recorded Walkthrough Video:** [`walkthrough.mp4`](../media/13-archival-monographs-and-dual-surface-compare/walkthrough.mp4) (2.04 MB, `1440×900` H.264)

## Prerequisites

- KLens Workbench running (`klens ui` / `klens serve`).
- `ffmpeg` and `rsvg-convert` available on `PATH` for native 1080p MP4 monograph compilation.

## Walkthrough Video

<video src="../media/13-archival-monographs-and-dual-surface-compare/walkthrough.mp4" controls preload="metadata" width="100%"></video>

*Direct link:* [Open `walkthrough.mp4`](../media/13-archival-monographs-and-dual-surface-compare/walkthrough.mp4)

## Original Source Research & References

- **[Conformal Koopman Certificates for Nonlinear Multi-Agent Consensus on Time-Evolving Graphs](https://arxiv.org/abs/2610.28285)** — Indrakshi Dey and Nicola Marchetti (2026) (`arXiv:2610.28285`) · Modules: `spectral.py, vis_conformal.py, evidence.py`
- **[Understanding Agent Scaling in LLM-Based Multi-Agent Systems via Diversity](https://arxiv.org/abs/2602.03794)** — Yingxuan Yang, Chengrui Qu, Muning Wen, Laixi Shi, Ying Wen, Weinan Zhang, Adam Wierman, and Shangding Gu (2026) (`arXiv:2602.03794`) · Modules: `channels.py, spectral.py, vis_leverage.py`
- **[Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis](https://arxiv.org/abs/2608.05956)** — Nuzhat Khan and Indrakshi Dey (2026) (`arXiv:2608.05956 [cs.MA]`) · Modules: `spectral.py, vis_spectrum.py, vis_basins.py`
- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)

## What This Study Tests (Plain-English Intuition)

Beyond single plates, KLens compiles self-contained **Surface B Archival Monographs** (both interactive HTML and native 1080p MP4 videos) and renders **Dual 3D Journey / Dual 2D Folio** side-by-side interactive diffs inside `03 · Compare`. This walkthrough inspects the live **KLens Origin Monograph**, opens the **2610.28285 Paper Monograph with embedded live SHA-256 receipt**, and drives live Dual 3D Journey & Dual 2D Folio comparison.

## Why the Math Works (Mechanism & Formula Breakdown)

- **Surface B Monograph Compiler (`src/klens/monograph/compiler.py` & `video.py`):** Compiles structured `StoryDocument` beats directly into zero-CDN interactive Archival HTML and deterministic H.264 MP4 videos (`ffmpeg` + `rsvg-convert`) with title, per-beat plate, and SHA-256 receipt slides.
- **Paper-Scoped Receipt Embedding (`--with-receipt`):** Executes the paper's deterministic validator (`run_paper_replication`) at monograph compile time so every Observed-vs.-Expected check and dataset hash lives inside the publication document itself.
- **Synchronized Dual Surface Diff (`Dual 3D Journey` / `Dual 2D Folio`):** Mounts two live interactive viewports side by side in `03 · Compare` so multi-party vs. bilateral debates (e.g., 1992 vs. 1960) can be explored spatially in parallel.

## How to Read the Visual Evidence

- **Live Origin Monograph (Step 1):** Scroll through multi-beat archival plates tracing KLens from Koopman/DeGroot foundations through 14 papers and Epistemic Bedrock C1–C5.
- **2610.28285 Paper Monograph w/ Live Receipt (Step 2):** Confirm the inline monograph iframe renders Theorem 1 / Corollary 1 plates alongside the verified SHA-256 receipt.
- **Dual 3D Journey & Dual 2D Folio (Step 3):** Verify both side-by-side iframes mount cleanly with independent camera inspection and shared round context.

## What Would Falsify This Result

> If `/api/v1/monograph/origin` fails to embed live SVGs, if `--with-receipt` omits the validation receipt block, or if Dual 3D Journey fails to mount both WebGL iframes cleanly, Surface B or Dual Compare is broken.

## Verified Readings Summary

| Metric | Measured Value |
|---|---|
| `origin_title` | `From Narrow Spectral Clustering to a Validated Geometry of Collective Reasoning` |
| `origin_embedded_svgs` | `8` |
| `paper_monograph` | `2610.28285 (--with-receipt)` |
| `dual_surface_iframes` | `2` |

## Step-by-Step Manual Reproduction

### Step 1: Inspect live Surface B Archival Origin Monograph (/api/v1/monograph/origin)

1. Open the live **KLens Origin & Research Evolution Monograph** via **`Origin Monograph`** in `05 · Replicate & Lineage` (or directly at `/api/v1/monograph/origin`).
2. Scroll through its multi-beat embedded Archival SVG plates tracing KLens from Koopman/DeGroot foundations through 14 primary papers and Epistemic Bedrock `C1–C5`.

**Full-Viewport Capture (`step-01.png`):**

![Step 1: Inspect live Surface B Archival Origin Monograph (/api/v1/monograph/origin)](../media/13-archival-monographs-and-dual-surface-compare/step-01.png)

#### Zoomed Verification Reading (2×): KLens Origin & Research Evolution Monograph — Live Surface B Document

![KLens Origin & Research Evolution Monograph — Live Surface B Document](../media/13-archival-monographs-and-dual-surface-compare/zoom-01-origin-monograph-header.png)

> From Narrow Spectral Clustering to a Validated Geometry of Collective Reasoning rendered live with 8 embedded archival SVG figures.

**How to Verify Your Reading:** Origin Monograph loads with all embedded Archival SVG figures and zero network/CDN dependencies.

### Step 2: Open Paper Monograph for 2610.28285 with --with-receipt checked inside 02 · Inspect & Playback

1. In **`05 · Replicate & Lineage`**, expand **Replication & Monograph Options**, check **`--with-receipt`**, and click **`Monograph`** on `2610.28285` (Dey & Marchetti).
2. Verify the paper-scoped Surface B Monograph renders inline inside `02 · Inspect & Playback` with its live SHA-256 validation receipt embedded.

**Full-Viewport Capture (`step-02.png`):**

![Step 2: Open Paper Monograph for 2610.28285 with --with-receipt checked inside 02 · Inspect & Playback](../media/13-archival-monographs-and-dual-surface-compare/step-02.png)

#### Zoomed Verification Reading (2×): Paper Monograph (2610.28285) with Embedded Live SHA-256 Receipt

![Paper Monograph (2610.28285) with Embedded Live SHA-256 Receipt](../media/13-archival-monographs-and-dual-surface-compare/zoom-02-paper-2610-monograph-inline.png)

> Weaves live computed conformal plates, Theorem 1 / Corollary 1 scope, and verified receipt inside Surface B.

**How to Verify Your Reading:** Paper Monograph (`2610.28285`, `--with-receipt`) renders inline inside `02 · Inspect & Playback` with Theorem 1 / Corollary 1 plates and verified receipt provenance.

### Step 3: Switch 03 · Compare Synced Visual Diff to live Dual 3D Journey & Dual 2D Folio surfaces

1. Switch to **`03 · Compare`**, run *1992 Bush–Clinton–Perot* vs. *1960 Kennedy–Nixon*, and click **`Dual 3D Journey`** and **`Dual 2D Folio`** in **Synced Visual Diff** to inspect both deliberations side by side in live interactive viewports.

**Full-Viewport Capture (`step-03.png`):**

![Step 3: Switch 03 · Compare Synced Visual Diff to live Dual 3D Journey & Dual 2D Folio surfaces](../media/13-archival-monographs-and-dual-surface-compare/step-03.png)

#### Zoomed Verification Reading (2×): Dual 3D Journey Side-by-Side WebGL Diff (1992 vs. 1960)

![Dual 3D Journey Side-by-Side WebGL Diff (1992 vs. 1960)](../media/13-archival-monographs-and-dual-surface-compare/zoom-03-dual-3d-journey-compare.png)

> 2 synchronized interactive 3D Journey WebGL viewports comparing multi-party 1992 vs. bilateral 1960 basins.

**How to Verify Your Reading:** **Dual 3D Journey** and **Dual 2D Folio** mount 2 independent live interactive iframes side by side (`dual_surface_iframes = 2`), plus 3 native 1080p compiled Monograph MP4 videos are playable directly below.

## Compiled Native 1080p Archival Monograph MP4 Videos

### KLens Origin & Research Evolution Monograph (1080p)

KLens's native multi-beat archival monograph tracing the Koopman spectral framework from DeGroot/Mezić foundations through 14 primary arXiv papers, Epistemic Bedrock C1–C5, and Plate R1 credit boundaries. (`1920×1080` · `46.35s` · `10` slides · `2.66 MB`)

<video src="../media/monographs/klens_origin_monograph.mp4" poster="../media/monographs/klens_origin_monograph_poster.png" controls preload="metadata" width="100%"></video>

```bash
klens monograph origin --html out/origin.html --video out/origin.mp4
```

### Paper Monograph · Conformal Koopman Certificates (2610.28285 + Live Receipt)

Paper-scoped archival monograph for Dey & Marchetti (arXiv:2610.28285) with embedded SHA-256 Author Validation Receipt, Split CP calibration horizon, and Theorem 1 / Corollary 1 plates. (`1920×1080` · `32.95s` · `8` slides · `1.40 MB`)

<video src="../media/monographs/paper_2610_28285_monograph.mp4" poster="../media/monographs/paper_2610_28285_monograph_poster.png" controls preload="metadata" width="100%"></video>

```bash
klens monograph 2610.28285 --with-receipt --html out/monograph_2610_28285.html --video out/monograph_2610_28285.mp4
```

### Deliberation Monograph · 1992 Bush–Clinton–Perot Presidential Debate

Auto-authored deliberation monograph generated directly from samples/debate_bush_clinton_perot_1992_full.json (137 verbatim turns, 7 voices, 10 rounds) cycling through Triad, Spectrum, Flow, Basins, and Narrative plates. (`1920×1080` · `27.8s` · `7` slides · `1.33 MB`)

<video src="../media/monographs/debate_1992_monograph.mp4" poster="../media/monographs/debate_1992_monograph_poster.png" controls preload="metadata" width="100%"></video>

```bash
klens monograph --input samples/debate_bush_clinton_perot_1992_full.json --video out/debate_1992.mp4
```

## Notes & Troubleshooting

- Generate standalone 1080p MP4 monograph videos headlessly anytime via `klens monograph origin --video out/origin.mp4` or `klens monograph 2610.28285 --with-receipt --video out/2610.mp4`.

---

[← 12 · 2D Folio, Telemetry, Plate C3 & Plate C5](12-spectral-telemetry-congruence-and-provenance-lenses.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#13-archival-monographs-and-dual-surface-compare) | [14 · Complete 27-Lens Visual Atlas →](14-complete-27-lens-visual-atlas.md)
