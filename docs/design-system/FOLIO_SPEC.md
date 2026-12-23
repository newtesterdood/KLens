# KLens Folio — Archival Cotton & Four-Ink Parallel UI Specification

> **Ethos:** *A calm, warm scientific reading room for multi-agent and human deliberation telemetry—where verbatim human dialogue, rational geometry, and spectral certification unfold progressively in place alongside the 3D Observatory Workbench.*

Standalone zero-backend interactive prototype: [folio-mock.html](folio-mock.html)  
Live parallel implementation: [`src/klens/ui_assets/folio.css`](../../src/klens/ui_assets/folio.css) + [`src/klens/ui_assets/components/folio_surface.js`](../../src/klens/ui_assets/components/folio_surface.js) + `folio` / `folio_dusk` themes in [`src/klens/ui_assets/core/svg_dom.js`](../../src/klens/ui_assets/core/svg_dom.js).

---

## 1. Visual Lineage & Editorial Contract

| Lineage | Surface Ownership in KLens Folio | Concrete KLens Artifacts |
| :--- | :--- | :--- |
| **Catalogtree · Felton · Tufte** | Hairline `1px` Swiss broadsheet grid, numbered plates (`01`–`04`), tabular numerals, high data-ink ratio, small multiples | Sticky editorial masthead, hairline control strip, 4-column notation key, 5-family **Analytical Atlas** taxonomy matrix (`21` lenses + `5` Epistemic Bedrock plates) |
| **Giorgia Lupi** *(Data Humanism)* | Multi-attribute minimalist glyphs + warm human prose labels paired directly with exact tabular math | **4-Channel Voice Glyph** (`●` consensus · `▲` 180° contrarian · `✦` 90° orthogonal · `◆` outlier; outer anchoring arc `a`; radial uptake halo `u`; solid spoken vs. hollow dashed silent carry-forward) + italic **Human Marginalia** |
| **Nadieh Bremer · Krzywinski** | Rational spatial geometry (never force-directed hairballs) & translucent curved arcs | **Deliberation Astrolabe (`FIG. 02`)**: `270°` radial map toggling `Rounds` (outer `K*(t)` corona, regime rim nodes, transition chords) and `Voices` (speaker pull corona, ally & antipode Bézier chords) with interactive saliency pruning |
| **Furnas (`DOI`) · Olah · Clinical Tomography** | Progressive emergence, discrete integer slicing, distortion-free `0°` pull-out, client-side contrast gating | **Deliberation Flow Highway (`FIG. 03`)** + **Plate `02 · Round Tomograph`**: Furnas DOI round spine, **McGuffin `0°` Pull-Out Round Sheet** (orthographic `PC1 × PC2` slice), **WW/WL Saliency Window** (`Survey | Tension | Outlier`), **Integer Round Slab Caliper** (`±Δr`), and collapsible **MPR Coronal/Sagittal Scout Strip** |

---

## 2. Archival Cotton & Four-Ink Color Tokens (Dual-Theme, WCAG AA)

All tokens live on `.folio-root` (**Daylight Broadsheet**, default) and `.folio-root[data-folio-theme="dusk"]` (**Dusk Folio**), mirrored in `KLensSvg` (`folio` and `folio_dusk`) so every embedded KLens SVG plate renders in native ink.

### Surfaces & Neutral Ink (`~90%` of visual weight)

| Token | Daylight Broadsheet | Dusk Folio | Role |
| :--- | :--- | :--- | :--- |
| `--f-paper` | `#f5f1e8` | `#151412` | Primary warm archival cotton / hearth ground |
| `--f-plate` | `#fbf8f2` | `#1c1a17` | Elevated reading plate & figure frame |
| `--f-band` | `#ece6d8` | `#23201c` | Recessed baseline band, instrument rail, legend key |
| `--f-hover` | `#e5decb` | `#2d2924` | Tactile hover wash |
| `--f-ink` | `#1e1b18` | `#ebe5d8` | Primary headings & verbatim prose |
| `--f-ink-soft` | `#4e473e` | `#bdb4a5` | Secondary descriptions & UI labels |
| `--f-ink-muted` | `#675f54` | `#938a7c` | Axis ticks, tabular annotations, quiet metadata |
| `--f-rule` | `rgba(30, 27, 24, 0.14)` | `rgba(235, 229, 216, 0.13)` | Structural `1px` hairlines |
| `--f-rule-strong` | `rgba(30, 27, 24, 0.30)` | `rgba(235, 229, 216, 0.28)` | Interactive control & plate borders |

### Four Semantic Mineral Inks (KLens Domain Mapping)

Every state pairs chromatic ink with shape, dash pattern, or explicit label (WCAG 1.4.1 / 1.4.3 / 1.4.11):

| Mineral Ink | Daylight | Dusk | KLens Deliberation Meaning |
| :--- | :--- | :--- | :--- |
| **Iron-Gall Indigo** (`--f-indigo`) | `#2f4562` | `#88a8cf` | Baseline context, Koopman transfer operator frame, conformal calibration envelope, procedural facilitators, passive readouts |
| **Burnt Sienna** (`--f-sienna`) | `#973b1f` | `#eb8567` | Active focal selection, contrarian opposition (`180°`), non-contractive divergence (`\|λ₂\| ≥ 1`), active pull leverage, primary actions |
| **Verdigris Sage** (`--f-sage`) | `#2e6d56` | `#73ba9f` | Contractive equilibrium (`\|λ₂\| < 1`), consensus core, evidence-grounded shifts, ally bonds (dashed curves) |
| **Raw Ochre** (`--f-ochre`) | `#80540d` | `#e3af54` | Structural landmarks: reframing pivots (`★`), orthogonal voices (`90°`, `✦`), effective channel breadth `K*`, ECP / lock-in threshold watch |

---

## 3. Typography, Motion & Accessibility Contract

- **Display / Editorial Titles & Italic Marginalia:** `'Newsreader', Georgia, serif` with `text-wrap: balance`.
- **Body Prose & Controls:** `'Inter', system-ui, sans-serif` with `text-wrap: pretty` and `max-width: 64ch` on dialogue prose. Avoid shouting ALL-CAPS banners; reserve uppercase strictly for 2–4 character technical glyphs (`DOI`, `ECP`, `LOO`, `MPR`, `WF`, `K*`, `R1`).
- **Telemetry & Coordinates:** `'JetBrains Mono', ui-monospace, monospace` with `font-variant-numeric: tabular-nums`.
- **Compositor-Only Motion:** Reveal and hover transitions (`160–240ms cubic-bezier(0.22, 1, 0.36, 1)`) animate `opacity` / `transform` inside `@media (prefers-reduced-motion: no-preference)`.
- **Accessibility:** Native `<button type="button">` with `aria-pressed` / `aria-expanded`, `>= 24px` interactive target minimums (`>= 36px` on `@media (pointer: coarse)`), `:focus-visible` outlines (`2px solid var(--f-sienna); outline-offset: 2px`), `accent-color: var(--f-sienna)` with `@supports not (accent-color: auto)` fallbacks, semantic landmarks (`<header>`, `<nav>`, `<main>`), skip link, `aria-live="polite"` marginalia, and `@media (forced-colors: active)` system color fallbacks.

---

## 4. Parallel Entry Points & Unified Workbench Integration

KLens Folio shares the exact same `KLensState` store (`time.now`, `focus`, `basinFocus`, `activeLens`, `isPlaying`) with **KLens Journey** and the legacy **Observatory**, and mounts inline inside the **Unified Research Workbench** ([WORKBENCH_SPEC.md](WORKBENCH_SPEC.md)):

- **Unified Workbench (`klens ui`):** Click **Open Folio** on any `01 · Corpus & Ingest` card to load Folio inline inside **`02 · Inspect & Playback`** (with live **Re-Run w/ Config**, **Counterfactual Steering**, and **Exports ▾** for SVG/PNG/PDF/HTML/CSV/`.Z.npz`), or toggle **Dual 2D Folio** inside **`03 · Compare`** for side-by-side A/B inspection.
- **In-Page Surface Switch:** Switch instantaneously between `Journey`, `Folio`, and `Observatory` inside standalone exports without losing round, speaker focus, or playback state.
- **HTTP API Route:** `GET /api/v1/analyses/{analysis_id}/folio` (returned as `folio_url` by `POST /api/v1/analyses` and linked via **Open Folio** on the Act 0 Corpus Atlas).
- **Python & CLI Export:**
  - `export_folio_html(source, output_path)` / `assemble_folio_html(bundle)` in `klens.ui_bundle`
  - `klens ui samples/debate_bush_clinton_perot_1992.json --surface folio`
  - `klens plot samples/debate_bush_clinton_perot_1992.json --style dynamics --html out/debate_folio.html --surface folio`
