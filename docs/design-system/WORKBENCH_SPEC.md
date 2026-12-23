# KLens Research Workbench — Unified Interface & Comparative Analysis Specification

> **Ethos:** *One calm, Archival Cotton / Dusk Folio research room that folds corpus curation, 4-track diarization, 3D Journey & 2D Folio playback, live counterfactual steering, comparative A/B analysis, multi-backbone calibration, 14-paper replication, and live WebSocket streaming into a single progressive-exposure workbench—with 1-click copyable CLI equivalents for scripting and reproducibility.*

Live implementation: [`src/klens/ui_assets/workbench.css`](../../src/klens/ui_assets/workbench.css) + [`src/klens/ui_assets/workbench.js`](../../src/klens/ui_assets/workbench.js) + [`src/klens/api/atlas.py`](../../src/klens/api/atlas.py) + [`src/klens/api/server.py`](../../src/klens/api/server.py).  
Peer embedded surfaces: [**JOURNEY_SPEC.md**](JOURNEY_SPEC.md) · [**FOLIO_SPEC.md**](FOLIO_SPEC.md) · [**DESIGN_SYSTEM_ARCHIVAL_OBSERVATORY.md**](../DESIGN_SYSTEM_ARCHIVAL_OBSERVATORY.md).

---

## 1. Unified 6-Tab Information Architecture

Launching `klens ui` serves the Unified Research Workbench at `http://127.0.0.1:8765/` with a compact sticky masthead, an accessible single-row `role="tablist"` (`hidden="until-found"` panels with keyboard `Arrow` / `Home` / `End` navigation), a persistent **Session Run Tray**, and a collapsible **Run Configuration** bar (with live copyable CLI equivalents):

| Tab | Role | Core Capabilities |
| :--- | :--- | :--- |
| **`01 · Corpus & Ingest`** | Discovery & ingestion | Full corpus indexing (unbounded), live search + domain filtering (`All`, `Legal`, `Political`, `Finance`, `Game`, `Negotiation`, `Dialogue`), 1-click **Open 3D Journey** / **Open Folio** / **Pin A** / **Pin B**, and collapsible Upload + **4-Track Diarizer** (`klens ingest --backend rules\|onnx\|local-llm --turns-per-round --max-speakers`, JSON download). |
| **`02 · Inspect & Playback`** | Unified embedded stage | Switches inline across **3D Journey** (animated topological potential wells, default), **2D Folio** (broadsheet + Round Tomograph + 27 SVG lenses), **Lens Plate (27)** (direct inline vector plate for any style in `ALL_SVG_STYLES`), **Observatory** (dark WebGL potential wells), and **Monograph**, paired with a dynamic **Instrumentation & Visual Justification** drawer (Invariant, Why This Representation, Visual Channels, Blind Spots, Author Validation Check), **Pop Out ↗**, **Re-Run w/ Config**, collapsible **Counterfactual Steering Simulator**, and top-layer **Exports ▾** popover. |
| **`03 · Compare`** | Comparative analysis workbench | Three modes: **Two Corpus Traces (A vs. B)**, **Same Trace · Two Configs** (encoder/backbone/threshold/proposition sweep), and **Pinned Session Runs**. Renders Delta KPI cards, **Aligned Trajectory Overlay SVG** (`Spread D(t)`, `\|λ₂(t)\|`, `K*(t)`), **Synced Visual Diff** (all 27 Archival SVG lenses with shared step-through round scrubber + Play/Pause + live lens justification drawer, or **Dual 3D Journey** / **Dual 2D Folio**), and a sortable `@container`-responsive **Multi-Run Session Matrix** with CSV/JSON export. |
| **`04 · Calibrate`** | Multi-backbone epistemic audit | Multi-backbone checkbox picker (`minilm`, `bge-base`, `e5-base`, `gte-modernbert`, `me5-base`, `pm-mpnet`, `pm-minilm`, `tfidf`), corpus dir, `--max-traces`, `<details>` calibration rationale & advanced flags (`--precision`, `--no-hybrid`, `--no-placebos`), inline **C4 Encoder & Calibration Archival Plate SVG**, consistency tables, and JSON/SVG download. |
| **`05 · Replicate & Lineage`** | Author validation & scientific provenance | 4 Foundational Lineages rail + 14 primary paper cards displaying Key Claim, Epistemic Guard, modules, dataset, and clickable **Inspect Lens** chips; live **Author Validation Receipt** inspector (SHA-256 provenance, Observed vs. Expected checks table, Epistemic Guard badges, collapsible Instrumented Metrics, 1-click primary-lens & Evidence Ledger jumps), `--module` / `--lens` filters, **Origin Monograph**, **Replicate All (14)**, downloadable `.replication.json` receipts, and BibTeX/Markdown/JSON/Table copy. |
| **`06 · Live Stream`** | Real-time causal telemetry | `StreamDelta` WebSocket + HTTP fallback console across all 4 tracks (`character`, `prose`, `event_shock`, `setting_anchor`), live telemetry pills, proactive DISSENT intervention cards, and turn feed. |

---

## 2. Progressive Exposure & Design System Contract

- **Dual Theme & Four-Ink Palette:** Inherits the exact Archival Cotton Daylight (`#f5f1e8` / `#fbf8f2` / `#ece6d8`) and Dusk Folio (`#151412` / `#1c1a17` / `#23201c`) surfaces and Four Mineral Inks (**Iron-Gall Indigo** `#2f4562`/`#88a8cf`, **Burnt Sienna** `#973b1f`/`#eb8567`, **Verdigris Sage** `#2e6d56`/`#73ba9f`, **Raw Ochre** `#80540d`/`#e3af54`).
- **Three-Layer Exposure:**
  1. **Immediate Layer:** Only 4 everyday run parameters (`--encoder`, `--backbone`, `--threshold-mode`, `--ui-theme`), domain/search filtering, and primary surface/pin buttons.
  2. **Disclosure Layer (`<details>`):** Advanced analysis & certification flags (`--calibration-dir`, `--t-cert-limit`, `--max-factions`, `--precision`, `--solver`, `--potential-mode`, `--narrator-mode`, `--max-speakers`, `--proposition`, `--hierarchical`), Upload/Diarizer options, Counterfactual Steering simulator, Calibration advanced flags, and Replication mode/receipt controls.
  3. **On-Demand Popover Layer (`popover="auto"`):** Artifact exports (Standalone HTML Journey/Folio/Observatory, 26-style Plate **SVG / PNG / PDF**, Telemetry & Conformal CSV, Bundle `.klens.json`, State Tensor `.Z.npz`, Origin/Paper Monographs, Legacy Matplotlib PNG, and Walkthrough MP4 Video).
- **Accessibility & Motion:** Sharp `1px` Swiss hairline grid, `Newsreader` / `Inter` / `JetBrains Mono` (`tabular-nums`), `>= 30px` (`>= 36px` coarse pointer) targets, `:focus-visible` outlines (`2px solid var(--sienna)`), `border-block-end` active tab indicator for `forced-colors: active`, and transitions gated on `@media (prefers-reduced-motion: no-preference)`.

---

## 3. REST & WebSocket Endpoint Surface

All routes are served identically by the stdlib HTTP/WS server (`KLensApiServer`) and the optional FastAPI ASGI app (`create_fastapi_app`):

| Endpoint | Method | Purpose |
| :--- | :--- | :--- |
| `/` · `/api/v1/atlas` · `/api/v1/catalog` · `/api/v1/health` | `GET` | Unified Workbench HTML, Corpus Atlas JSON, Representation Justification Catalog (5 surfaces + 27 lenses), server health |
| `/api/v1/analyses` | `GET` / `POST` | List session analyses / run new analysis with full CLI flags |
| `/api/v1/analyses/{id}/rerun` | `POST` | Clone source (path or uploaded turns) with updated config flags |
| `/api/v1/analyses/{id}/journey` · `/folio` · `/workbench` | `GET` | Render 3D Journey, 2D Folio, or legacy Observatory surface |
| `/api/v1/analyses/{id}/monograph` · `/api/v1/monograph/origin` | `GET` | Bundle, paper (`?paper_id=&with_receipt=1`), or Origin monograph HTML |
| `/api/v1/analyses/{id}/bundle` · `/csv` · `/z-sidecar` · `/export` | `GET` | Download `.klens.json`, CSV (`?conformal=1`), `.Z.npz`, or standalone HTML |
| `/api/v1/analyses/{id}/svg/{style}` · `/plate/{style}` | `GET` | Render any of 26 lenses as inline SVG or downloadable `svg\|png\|pdf` |
| `/api/v1/analyses/{id}/video` · `/legacy-mpl` | `GET` | Export monograph MP4 walkthrough or legacy Matplotlib telemetry PNG |
| `/api/v1/analyses/{id}/shortcut` | `POST` | Live counterfactual centroid-blending diff on read-only `Z.npz` |
| `/api/v1/compare` | `POST` | K-Channels + metric/round-series A/B diff (paths, turns, pinned IDs, or `config_a`/`config_b`) |
| `/api/v1/ingest` | `POST` | 4-track diarizer (`rules \| onnx \| local-llm`, `turns_per_round`, `max_speakers`) |
| `/api/v1/calibrate` | `POST` | Multi-backbone corpus calibration + inline C4 Archival Plate SVG |
| `/api/v1/replicate/{paper_id\|all}` | `POST` | Execute single-paper or 14-paper replication (`fast \| active_source \| full`) |
| `/api/v1/references` | `GET` | Export 14 papers & 4 lineages (`json\|bibtex\|markdown\|table`, `?module=&lens=`) |
| `/api/v1/streams` · `/api/v1/streams/{id}` (`/turns`, `/events`, `WS`) | `POST` / `GET` / `WS` | Live `<60ms` causal `StreamDelta` WebSocket & SSE streaming |
