# KLens Journey — 3D Topological Journey Map Specification

> **Ethos:** *A living, archival-grade 3D topological landscape where multi-agent and human voices traverse semantic attractor wells as deformable amoeboid organisms—extending pseudopods toward pulling basins, laying peristaltic plasmodial veins, and forming vascular consensus bridges or taut contrarian filaments.*

Live implementation: [`src/klens/ui_assets/journey.css`](../../src/klens/ui_assets/journey.css) + [`src/klens/ui_assets/components/journey_surface.js`](../../src/klens/ui_assets/components/journey_surface.js) (`window.KLensJourney`), peer-wired alongside **Folio** (`window.KLensFolio`) and **Observatory** (`window.KLensStage3D`).

---

## 1. Organic Slime-Mold & Amoeboid Morphology

Each speaker is rendered as a living, deformable plasmodial body (`IcosahedronGeometry(0.24, 4)` + custom GLSL vertex/fragment shaders) with an inner nucleus core and anchoring viscosity ring:

- **Directional Pseudopod Extension:** Each amoeba stretches primary and secondary pseudopods along its instantaneous velocity vector (`uVelDir`, `uVelMag`) and toward its strongest pulling semantic attractor basin(s) (`basin_weights` + `pull`), visibly reaching across the topographic surface before gliding into a well.
- **Data-Humanist Role Encoding (Archival Cotton / Dusk Folio Four Mineral Inks):**
  - **Consensus Core** — Verdigris Sage (`#2e6d56` / `#73ba9f`): smooth harmonic plasmodial lobes.
  - **180° Contrarian** — Burnt Sienna (`#973b1f` / `#eb8567`): sharper 3-fold directional lobes.
  - **90° Orthogonal** — Raw Ochre (`#80540d` / `#e3af54`): radial 5-point star-like exploratory tendrils.
  - **Procedural Chair** — Iron-Gall Indigo (`#2f4562` / `#88a8cf`): steady low-amplitude membrane with concentric compass ring aura.
- **Behavioral Parameters:**
  - **Anchoring `a` (`uAnchoring`):** Tightens core viscosity (dampening peripheral wobble) and strengthens the equatorial nucleus ring.
  - **Uptake `u` (`uUptake`):** Amplifies exploratory pseudopod reach toward velocity and pulling basins.
  - **Silent Carry-Forward (`spoken === false`):** Renders as a translucent ghosted membrane with stippled Fresnel rim and a dashed outer halo ring.

---

## 2. Physarum Vascular Trails, Hyphae & Living Attractor Landscape

- **Surface-Hugging Plasmodial Veins (`Veins`):** Smooth `CatmullRomCurve3` tubular veins hugging the live terrain from `R1 → roundFloat`, driven by a cytoplasmic pulse fragment shader flowing toward the active amoeba head, with radius modulated by live pull tension and tapered on older segments.
- **Attractor Feeding Hyphae & Inter-Agent Bridges (`Hyphae`):**
  - Curved translucent feeding hyphae link active amoebas to pulling semantic basins (`basin_weights >= 0.20`).
  - Allied agents (`ally_id` or shared dominant basin) form anastomosing **Verdigris Sage** vascular bridges.
  - Focused or contrarian/antipode pairs (`antipode_id` or dual-focus) display taut dashed **Burnt Sienna** tension filaments.
- **Dynamic Topographic Potential Landscape (`V(x, z; t)`):**
  - Causal cumulative kernel density $\rho(x, z; t)$ computed strictly over active turns up to `roundFloat` on a `48 × 48` grid (zero future leakage), wrapped with a draped `16 × 16` curved topographic lattice and live 6-level marching-squares bathymetric contours.
  - **Configurable Potential Scaling (`Scale` popover):** Users can switch the mathematical mapping law and vertical exaggeration live via the `Scale` control on the floating playback rail (or programmatically via `window.__KLENS_APP__.setJourneyPotential({ mode, depthScale, alpha })`):
    - **Log (Boltzmann Free Energy — default):** $V(x, z; t) = -\frac{\ln(1 + \alpha\,\rho/\rho_{\max})}{\ln(1 + \alpha)}$ with configurable compression $\alpha \in [1.0, 12.0]$ (default `4.0`). Matches Langevin/Fokker–Planck stationary density $p \propto e^{-V}$ so high-mass wells approach an asymptotic limit while secondary wells and shallow dents stay legible without occlusion.
    - **Linear (Normalized Density):** $V(x, z; t) = -\rho / \rho_{\max}$ (direct proportional relief against the deepest active well).
    - **Absolute (Fixed Reference):** $V(x, z; t) = -\min(1, \rho / 12)$ (fixed turn-density ceiling so cross-round and cross-trace depth growth stays directly comparable).
    - **Relief Depth (`0.4× – 1.8×`):** Scales physical vertical well displacement (`base 1.15` world units) without altering the underlying potential law.
  - Reframing pivots (`is_pivot`) emit an expanding **Raw Ochre** wave ring across the terrain.
- **Graceful 2D Canvas Fallback:** If WebGL context initialization fails (e.g., headless/software environments without GPU), `KLensJourney` seamlessly renders an interactive 2D Canvas organic slime-mold topological map with directional pseudopods, veins, hyphae, and pointer picking—with zero uncaught errors.

---

## 3. Archival Cotton & Dusk Folio Dual-Theme Contract

All chrome and 3D scene elements harmonize across **Daylight Broadsheet** (`#f5f1e8` / `#fbf8f2` / `#ece6d8`) and **Dusk Folio** (`#151412` / `#1c1a17` / `#23201c`) with typography in `'Newsreader'`, `'Inter'`, and `'JetBrains Mono'` (`tabular-nums`).

- **Reduced Motion (`prefers-reduced-motion: reduce`):** Sets `uReducedMotion = 1.0`, freezing ambient membrane wobble, terrain breathing, pivot waves, and cytoplasmic vein peristalsis while preserving crisp scrubbing and selection.
- **Accessibility:** Native `<button type="button">` controls with `aria-pressed` / `aria-expanded`, labeled `<input type="range">` scrubber with `aria-valuetext` and cross-browser `--slider-progress` track styling, `>= 24px` interactive targets (`>= 36px` on coarse pointers), `:focus-visible` outlines with `outline-offset`, semantic landmarks, and `@media (forced-colors: active)` fallbacks.

---

## 4. Three-Way Peer Entry Points & Unified Workbench Integration (`Folio` | `Journey` | `Observatory`)

All three surfaces share one live `KLensState` store (`time.roundFloat`, `focus`, `basinFocus`, `terrainMode`, `isPlaying`, `speedMult`), and **KLens Journey** serves as the primary default surface inside the **Unified Research Workbench** ([WORKBENCH_SPEC.md](WORKBENCH_SPEC.md)):

- **Unified Workbench (`klens ui`):** Clicking **Open 3D Journey** on any `01 · Corpus & Ingest` card opens Journey inline inside **`02 · Inspect & Playback`** alongside **Re-Run w/ Config**, **Counterfactual Steering**, and **Exports ▾**; inside **`03 · Compare`**, **Dual 3D Journey** places two live animated 3D potential-well stages side-by-side for A/B analysis.
- **In-Page Peer Switcher:** Switch seamlessly among `Folio`, `Journey`, and `Observatory` from the masthead or via `window.__KLENS_APP__.setSurface("journey" | "folio" | "observatory")`.
- **HTTP API & Corpus Atlas:** `GET /api/v1/analyses/{analysis_id}/journey` (`journey_url` in `POST /api/v1/analyses`), linked via **Open 3D Journey** on Act 0 Corpus Atlas cards and upload console.
- **Python & CLI Export:**
  - `assemble_journey_html(bundle)` / `export_journey_html(source, output_path)` in `klens.ui_bundle`
  - `klens plot samples/debate_bush_clinton_perot_1992.json --style dynamics --html out/debate_journey.html --surface journey`
  - `klens ui samples/debate_bush_clinton_perot_1992.json --surface journey`
