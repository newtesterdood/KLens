# ADR-002: Engine-First API, Dual-Stream `.klens.json`, Book Diarization & 4-Fisheye Furnas UI

**Date:** 2026-12-19  
**Status:** Proposed Architecture Specification (Design Frozen for Review — Implementation Not Started)  
**Builds On:** [`docs/ARCHITECTURE_ADR.md`](ARCHITECTURE_ADR.md) (ADR-001)

---

## 1. Executive Intent & Non-Negotiable Invariants

KLens has grown into a 20-view spectral, geometric, and integrity instrument grounded in 10 primary papers across real deliberations, multi-agent LLM swarms, philosophical corpora, and narrative dialogue. This specification defines how to expose that full breadth and depth through:

1. An **engine-first Python core** (`klens.engine`) shared cleanly by the **CLI**, an optional **HTTP/SSE/WebSocket API (`klens[api]`)**, and **offline single-file HTML exports**.
2. A **dual-stream bundle contract** (`.klens.json` + server-side `Z.npz` sidecar) supporting transcripts, agent swarm tool traces, and locally diarized books with a **Synchronized Context Track**.
3. A **4-Fisheye George Furnas UI** anchored permanently around the **Three.js 3D Potential Wells** explorer, delivering progressive disclosure driven strictly by click-committed Degree of Interest (`DOI`) without hiding any of the 20 KLens views.
4. An **Executable References & Credits registry** (`klens references`, `klens replicate`) linking every metric to its paper, equations, source implementation, and live real-app verification.

### ADR-001 Invariants Preserved Without Exception
- `InteractionState.Z_cf` remains read-only and unmutated; `SilencePolicy.GATED` stays default.
- `spoken_mask <= present_mask` is strictly enforced; `ego_transitions()` never bridges across `scene_boundaries`.
- `assert_causal_safe()` continues blocking per-trace centered states upstream of causal temporal operators.
- `"Not applicable is not zero"` (`descriptor_applicability` 3-way status) propagates verbatim into `.klens.json` and every UI badge.
- Per ADR-001 §3, any new domain adapter (novels/books, agent-swarm tool traces) must pass `klens.calibration` Tier-1 invariance and placebo audits before promotion to default presets.

---

## 2. Architectural Inversion: Engine-First Core (Not CLI-Wrapped-by-API)

Wrapping `klens` CLI subprocesses (`src/klens/cli.py:run_file`) behind an HTTP layer fails under real workloads:
- `run_file()` currently loops `process_round_event(r)` for `1..T` ($O(T^2)$ prefix re-encoding) and cold-loads ONNX weights per process (`1–2s`, `100–400 MB` RAM).
- `cli.py` writes untyped text to `stdout`, unconditionally initializes CSV logs, and forces full recomputation whenever a user switches visualization styles.
- Long-running novel diarization and full-corpus replications cannot survive synchronous HTTP calls without timeouts, orphaned child processes, and missing progress streams.

Instead, **both CLI and API sit as thin adapters over one in-process `klens.engine` layer**:

```mermaid
flowchart TD
    CLI["klens CLI (thin shell formatter)"] --> ENG["klens.engine (stateless service layer)"]
    API["klens[api] FastAPI (REST + SSE + WS)"] --> ENG
    HTML["Standalone HTML Exporter (--html)"] --> ENG

    ENG --> CACHE["Content-Addressed Store (~/.cache/klens/)"]
    ENG --> POOL["Warm ONNX Encoder LRU Pool + Bounded CPU Workers"]
    ENG --> JOBS["Async Job Manager (progress + cancel)"]
    ENG --> STATE["ADR-001 Core (InteractionState, Encoders, Analyzers, Calibration)"]
    ENG --> DIAR["klens.ingest (Transcripts, Swarms, Local Book Diarizer)"]
    ENG --> REFS["klens.references (10-Paper Registry & Real-App Replicators)"]

    CACHE --> BUNDLE[".klens.json (<1.5 MB UI payload)"]
    CACHE --> TENSOR["Z.npz (float32 d-space sidecar)"]
    CACHE --> DIARCACHE["*.diarized.json (editable attribution cache)"]

    API --> UI["Furnas 3D+2D UI (src/klens/ui_assets/)"]
    HTML --> UI
```

### Guaranteed CLI ↔ UI Parity
Every operation accepts a canonical typed dataclass (`AnalysisRequest`, `IngestRequest`, `CounterfactualRequest`, `ReplicateRequest`). Each request implements `.to_cli_argv()`, so **every UI state renders an exact, copyable `klens ...` command** with zero divergence between API and CLI flags.

---

## 3. Domain Model & `.klens.json` v1 Bundle Contract

### 3.1 Three-Level Temporal & Cast Hierarchy (Fixing Book & Swarm Sparsity)

Standard transcripts flatten everything to `(round_id, speaker, text)`. On novels (`N = 35–80` characters, `T = 150–400` scenes, `2–4` speakers per scene), defaulting `present_mask = appeared` turns departed minor characters into permanent phantom orbs that corrupt `Z_mean`, spread $D(t)$, and $|\lambda_2|$.

KLens introduces three explicit structural levels inside the unified ingest & bundle schema:

| Level | Debates / Swarms | Books / Plays / Novels | Effect on `InteractionState` |
| :--- | :--- | :--- | :--- |
| **Segment** | Session / Debate Phase | Act / Chapter | Macro navigation bookmark & Scale 0/1 range grouping |
| **Scene** | Agenda Item / Task Episode | Narrative Scene | Sets explicit `present_mask` (only characters present in scene enter `Z_mean`) and `scene_boundaries` |
| **Exchange (`round_id`)** | Deliberation Round `t` | Multi-turn dialogue beat inside a scene | Contiguous time steps where Koopman EDMD & ego-motion evolve |

**Cast Folding Policy (`cast_filter`):**
- Configurable `max_manifold_speakers` (default `12` for books, `None` for standard deliberations) and `min_utterances` (default `3` for books).
- Characters below threshold remain fully visible in the **Synchronized Context Track** and collapsible `low-DOI` marginalia, without inflating the Koopman state matrix `N`.

**Narrator Policy (`narrator_mode`):**
- `context_only` *(default)*: prose lives in `ContextBlock(kind="prose")` (and optionally as `ExogenousShock` vectors `u_t`), keeping inter-character disagreement uncontaminated.
- `manifold_overlay`: projects `[Narrator]` onto the fitted character subspace as a toggleable analytical voice to reveal free indirect discourse vs. orthogonal narration without altering core character eigenvalues.

### 3.2 Dual-Stream Separation: `.klens.json` vs. `Z.npz`

Raw dense tensors `(T=300, N=30, d=384) float64` occupy `~27.6 MB` binary (`~75 MB` JSON) and OOM mobile browsers. Therefore:
- **`.klens.json` (`< 1.5 MB` typical, `< 2.5 MB` standalone HTML budget):** compact browser-ready projections, precomputed trajectories, $K$-basin footprints, exact $d$-space pairwise summaries, spectral/conformal/integrity/geometry diagnostics, and indexed Context Track metadata.
- **`Z.npz` (server/cache sidecar, `float32`):** full `(Z_raw, Z_cf, spoken_mask, present_mask, stance_matrix)` kept strictly in Python for instant on-demand counterfactuals (`shortcut`), arbitrary range re-slicing, and $d$-space pair inspection without re-encoding.

### 3.3 `.klens.json` v1 Top-Level Schema

```json
{
  "schema_version": "klens.bundle.v1",
  "analysis_id": "sha256:9f82c1...",
  "source_id": "sha256:4a10b7...",
  "meta": {
    "title": "Plato — Gorgias",
    "domain": "dialogue | debate | swarm | book",
    "created_at": "2026-12-19T22:45:00Z",
    "encoder": {"mode": "dense", "backbone": "minilm", "precision": "int8"},
    "threshold_mode": "adaptive",
    "cast_filter": {"max_manifold_speakers": 12, "min_utterances": 1},
    "narrator_mode": "context_only",
    "pc_variance_explained": [0.34, 0.22, 0.14],
    "cli_command": "klens run gorgias.json --encoder dense --backbone minilm --style dynamics"
  },
  "segments": [
    {"id": "seg_1", "label": "Gorgias Exchange", "round_start": 1, "round_end": 22}
  ],
  "scenes": [
    {"id": "sc_1", "segment_id": "seg_1", "round_start": 1, "round_end": 12, "present_speaker_ids": [0, 1, 2]}
  ],
  "speakers": [
    {
      "id": 0,
      "name": "Socrates",
      "aliases": ["Soc."],
      "color": "#58a6ff",
      "in_manifold": true,
      "api_score": 0.94,
      "sparkline_pull": [0.42, 0.51, 0.69],
      "spoken_rounds": [1, 2, 4, 5],
      "mode_loading_l2": 0.31,
      "leave_one_out_delta_k_star": 0.48,
      "triad_role": "Reframing Dissenter",
      "layer2_tags": ["Reframer", "Orbiter", "Shadow"],
      "ally_id": 4,
      "antipode_id": 1,
      "antipode_angle_deg": 164.2
    }
  ],
  "basins": [
    {
      "id": 0,
      "label": "PLATO · RHETORIC",
      "terms": ["rhetoric", "persuasion", "craft", "art"],
      "center_3d": [-0.82, -0.45, 0.31],
      "pc3_elevation": 0.28,
      "in_plane_fidelity": 0.86,
      "mass_share": 0.31,
      "api_score": 0.88
    }
  ],
  "rounds": [
    {
      "round_id": 42,
      "scene_id": "sc_4",
      "api_score": 0.89,
      "is_pivot": true,
      "pivot_angle_deg": 48.5,
      "spread_D": 0.64,
      "rate_r": -0.072,
      "k_star": 3.82,
      "lambda_2": 0.998,
      "walk_forward_conf": 0.48,
      "regime": "DIVERGING",
      "centroid_3d": [0.14, -0.22, -0.08],
      "forecast_cone_3d": {"path": [[0.14, -0.22, -0.08]], "radii": [0.0, 0.09, 0.16]},
      "alerts": ["SPURIOUS_EIGENVALUE_WARNING"],
      "speaker_states": [
        {
          "speaker_id": 0,
          "pos_3d": [-0.61, -0.34, 0.25],
          "spoken": true,
          "present": true,
          "basin_weights": [0.52, 0.28, 0.14, 0.06],
          "pull": 0.69,
          "context_block_ids": ["blk_412"]
        }
      ]
    }
  ],
  "terrain": {
    "grid_x": [],
    "grid_z": [],
    "heights": [],
    "contours": []
  },
  "dspace_summaries": {
    "pairwise_cos_start": [[1.0, 0.41]],
    "pairwise_cos_end": [[1.0, -0.18]],
    "pairwise_angle_deg": [[0.0, 164.2]],
    "basin_overlap_omega": [[1.0, 0.22]],
    "mad_z_isolation": {"0": 1.84, "1": 2.41}
  },
  "lenses": {
    "triad": {},
    "flow": {},
    "conformal": {},
    "rigor": {},
    "integrity": {},
    "geometry": {},
    "spectrum": {},
    "leverage": {}
  },
  "lens_salience": {
    "dynamics": {"api": 1.0, "residue": "1.27x spread", "tier": "A"},
    "triad": {"api": 0.91, "residue": "164° contrarian", "tier": "A"},
    "conformal": {"api": 0.95, "residue": "|λ₂|=1.000 uncert", "tier": "A"},
    "footprints": {"api": 0.72, "residue": "5 silhouettes", "tier": "A"}
  },
  "context_track": {
    "mode": "inline | paginated",
    "total_blocks": 340,
    "blocks": [
      {
        "id": "blk_412",
        "round_id": 42,
        "scene_id": "sc_4",
        "kind": "utterance | prose | tool_call | stage_note | vote | shock",
        "speaker_id": 0,
        "addressee_id": 1,
        "text": "Tell me, Callicles...",
        "char_range": [48120, 48315],
        "attribution": {"method": "explicit_tag", "confidence": 1.0}
      }
    ]
  },
  "provenance": {
    "applicable_papers": ["2608.05956", "2610.28285", "2602.03794", "2603.20324", "2612.03780", "2605.15343", "2606.00820"],
    "descriptor_applicability": {"bridge_score": "computed_active"},
    "descriptor_tiers": {"reframer": "tier_1"}
  }
}
```

---

## 4. The 4-Fisheye George Furnas UI Architecture (`src/klens/ui_assets/`)

### 4.1 Mathematical DOI Engine & Anti-Jitter Law

All visual surfaces compute live multi-focus Degree of Interest in `< 2ms` client-side:

$$\text{DOI}(x \mid F) = \text{API}(x) - \min_{f \in F} D(x, f)$$

- **Shared Cursor State:** `{ corpus, source, focus: Set<Entity>, time: { now, range }, activeLens, cameraMode, contextMode }`
- **Opponent-Close Distance Metric:** For speaker focus $i$, $D(j, i)$ is small when $j$ is $i$'s strongest ally **or** strongest contrarian/orthogonal tension partner (or co-speaks in round `now`), and large only for neutral/silent bystanders.
- **Anti-Jitter Rule:** Hovering never changes box dimensions or row positions (hover previews glow/tethers only). **Clicking** commits focus $F$ and animates layout transitions cleanly (`220ms` ease-out), preserving pointer stability.
- **Muscle-Memory Rule:** The 20-view Lens Strip uses a **fixed left-to-right group order** (`Space | Participants | Tensions | Certify`); `DOI(L | F)` modulates tile expansion, live numeric residue, and emphasis without reshuffling positions.

### 4.2 Strict Responsive Spatial Budget

To prevent viewport starvation across laptop (`1280×800`) and mobile (`390×844`) screens, the UI enforces a strict **max 2 primary panes + 1 slim bottom bar** rule:

- **Desktop L0 / L1 (3D Primary):** `3D Potential Wells Anchor (~72%)` + `Unified Side Rail (320px, switching cleanly between Roster/Follow and Synchronized Context Track)` + `Bottom Strip (≤110px: Fisheye Timeline stacked tightly over compact 4-group Lens Strip)`.
- **Desktop L2 (Promoted 2D Lens):** Promoted lens takes `~72%` main canvas while the **3D Anchor shrinks into a live interactive `280×200px` PiP** (click PiP to swap back to full 3D instantaneously; never unloads WebGL context or loses playhead).
- **Mobile (`≤960px`):** `52dvh` active stage (3D or promoted lens, native+CSS fullscreen supported) + sticky `44px` Fisheye Timeline with `◀ Spoken ▶` skip arrows + 3-detent Bottom Sheet (`Follow & Context | Roster | Lenses`).

### 4.3 The Four Coupled Fisheyes

1. **Fisheye 1 — Persistent 3D Potential Wells Anchor:**
   - Single-click orb `i` → `F = {i}` (Follow Mode: full `R1 → Rt → RT` ribbon, ally/antipode tethers, bystanders dimmed to `20%`, silent rounds rendered as explicit carried ghost rings, optional `Track Camera` vs. `Room Camera`).
   - Shift-click orb `j` → `F = {i, j}` (Dual-Peak Contrast: illuminates semantic geodesic, angle `180°` vs `90°`, shared vs. disjoint wells, wedge terms).
   - Click Basin label `m` → `F = {basin_m}` (highlights all trajectories entering/exiting well `m` and their transition rounds).
2. **Fisheye 2 — Non-Uniform Temporal Fisheye Timeline:**
   $$\text{DOI}(t \mid F) = \text{API}(t) - \alpha |t - t_{\text{now}}| + \beta \cdot \mathbf{1}[F \text{ active at } t]$$
   - Expands rounds around `t_now` to show active-speaker dots and convergence rate $r(t)$, while smoothly compressing distant ordinary rounds.
   - Golden reframing pivots, regime alerts, and **every round spoken by focused participant `F`** resist compression and stay clickable across 70–500 rounds.
   - Dragging `[t0, t1]` brushes a temporal range window (locally scoping footprints, contrasts, and Context Track).
3. **Fisheye 3 — Tufte Marginalia & Virtualized Synchronized Context Track:**
   - **Roster mode:** Focus `F` renders full verbatim turn + `◀ Prev / Next Spoken ▶` + live morphing `R1 vs Rt` mini-footprint + Layer-2 roles + `λ₂` loading; Allies/Antipodes render name + 40px sparkline + 1-datum residue; Low-DOI bystanders fold into `··· N quiet speakers ···`.
   - **Context Track mode (virtualized DOM mounting ~50 blocks):** auto-scrolls in lockstep with playback; highlights `F` quotes in orb color, dims bystander dialogue, displays attribution-confidence badges (`conf < 0.75` flagged for review), and supports bidirectional **click-paragraph-to-seek**.
   - **Two Reading Modes:** `Full Prose` (continuous book/log reader around `t_now`) vs. `Fisheye Thread` (collapses distant non-focus passages to clickable `··· 14 paragraphs ···` summaries while keeping high-`API` pivots + all lines by `F` expanded inline).
4. **Fisheye 4 — Fixed-Order 20-View DOI Lens Strip (Complete 20/20 Coverage):**

| Fixed Group | Click Trigger (`F`) | Tier A — Native Linked JS Lenses (Phase 1) | Tier B — Cached API/SVG Lenses (Phase 2) |
| :--- | :--- | :--- | :--- |
| **1. Space** | 3D Stage / Basin / Timeline | `dynamics` *(L0 Anchor)*, `paths` | `fields`, `evolution`, `telemetry`, `diagnostic` |
| **2. Participants** | Click Speaker / Mini-Footprint | `footprints` *(small multiples)* | `ribbons`, `envelopes`, `geometry`, `narrative` |
| **3. Tensions** | Shift-Click Pair / Tether | `triad`, `flow` | `leverage`, `envelopes`, `shortcut` *(live API counterfactual)* |
| **4. Certify** | Click `|\lambda_2|` / Cone / Regime | `conformal`, `rigor`, `integrity` | `basins`, `spectrum` |

### 4.4 Rendering Engine: Three.js (3D) + Observable Plot / D3 (2D SVG) + Zero-Playwright Headless CLI Export

To retire Matplotlib (7,088-line `vis.py` monolith + thread-unsafety) without pulling a ~350 MB headless Chromium dependency into routine CLI/API rendering, all visualizations share **one single-source-of-truth JS/SVG codebase** under `src/klens/ui_assets/`:

- **3D Interactive Stage (`dynamics`, `fields`, `envelopes`):** **Three.js** WebGL (vendored inline MIT `three.min.js` for 100% offline standalone `--html` and `klens ui`, zero CDN).
- **2D Interactive & Vector Lenses (all 17 2D views):** **Observable Plot + D3** (vendored inline MIT/ISC, `~95 KB` minified), rendering crisp inline SVG at 60 FPS with bidirectional Furnas DOI linked brushing and 1-click client-side SVG/PNG export.
- **Zero-Playwright Headless CLI / API Export (`--plot out.svg|png|pdf`, `/views/{style}.svg|png`):**
  1. A persistent lightweight JS worker (`node` / `bun` / `deno` + lightweight `linkedom`/SVG virtual DOM shim, zero Chromium) executes the **exact same** `ui_assets/lenses/*.js` renderer on `.klens.json` → returns pure `<svg>` in `~15–25ms`.
  2. PNG / PDF rasterization pipes `<svg>` through **Rust `resvg` (`resvg-py`)** or system **`rsvg-convert`** (`~15–20ms`, 100% thread-safe, zero Chromium), pinned to a bundled open-source sans font (`Inter` / `IBM Plex Sans`) for pixel-consistent text metrics across browser and headless output.
  3. Static 3D exports (`--style dynamics --plot out.svg|png`) use a clean **isometric 3D-to-2D painter-sorted D3/SVG projection** (`~30ms`, zero WebGL); Playwright stays strictly opt-in (`--webgl-png` / `--video`) only for lit WebGL screenshots or animated MP4 capture.
  4. **Dual-Density & Publication Themes:** Interactive Furnas L2 views render in `compact` `16:10` mode beside the live Fisheye Timeline, whereas static CLI `--plot` defaults to `dossier` mode (`1200×1080..1120`) on `triad`, `conformal`, `rigor`, and `integrity` (matching or exceeding legacy Matplotlib multi-panel depth), with `--compact` for slide ratio and `--theme dark|paper` for camera-ready white-background PDF/SVG exports (and `Dossier SVG` + `Theme: Dark/Paper` export controls inside the browser UI).
  5. Legacy Matplotlib (`vis*.py`) remains quarantined behind `--legacy-mpl` during migration until all 20 views reach parity.

---

## 5. Multi-Domain Ingestion & Local Book Diarization (`klens.ingest`)

One unified ingestion pipeline (`klens ingest <input> --domain auto|transcript|swarm|book|corpus`) produces a canonical intermediate source artifact (`*.source.json` / `*.diarized.json`) decoupled from spectral encoding:

### 5.1 Supported Input Adapters
- **`transcript`:** existing KLens JSON/JSONL, CSV, and `Speaker:` Markdown/play scripts.
- **`swarm`:** multi-agent orchestration logs (JSONL message boards, tool-call traces, Antigravity/LangGraph/AutoGen transcripts) mapping agent messages to `kind="utterance"` and tool calls/diffs/errors to synchronized `ContextBlock(kind="tool_call")`.
- **`book`:** plain `.txt`, `.md`, and `.epub` (stdlib `zipfile` + HTML stripper) via the 3-tier local diarizer.
- **`corpus`:** directory or manifest JSON indexing multiple traces/books for **Scale 0 Corpus Atlas** navigation.

### 5.2 Three-Tier Local Book Diarization Pipeline (CPU Budget: 20 Threads / 15 GiB RAM)

1. **Deterministic Structural Parser (Always Runs First, `< 1s`):**
   - Detects chapters (`Segment`) and scene breaks (`***`, blank-line transitions, chapter headers).
   - Parses nested and single/double quotes (handling British single quotes vs. English contractions/possessives explicitly) while recording exact `(char_start, char_end)` offsets.
   - Resolves explicit speech tags (`"..." said Darcy`, alternating 2-speaker runs, script prefixes) with `confidence = 1.0` (~65–75% of quotes).
2. **Selectable Local Disambiguator (Ambiguous ~25–35% Quotes + Alias Merging):**
   - `--diarizer rules`: deterministic baseline only (instant, 0 MB extra; optimal for plays & structured dialogues).
   - `--diarizer onnx`: uses existing `onnxruntime` (`~150–250 MB` quantized NER + NLI cross-encoder) to extract scene cast and rank candidate speakers in `< 20s` per novel on 20 CPU threads.
   - `--diarizer local-llm`: calls any OpenAI-compatible local server (`ollama`, `llama-server`, `lmstudio`, default 3B–4B Q4 GGUF, `~2–2.5 GB` RAM) **batched by Scene** (1 structured JSON call resolves all ambiguous quote IDs in a scene against a persistent **Book Cast Alias Table** `{"Lizzy": "Elizabeth Bennet"}`), keeping a 100k-word novel to ~2–4 minutes on CPU.
3. **Human-in-the-Loop Cache & Calibration Gate:**
   - Diarization output saves to `<book>.diarized.json` with per-quote `{speaker, addressee, method, confidence}`. Low-confidence attributions (`< 0.75`) are flagged in the Context Track and can be patched without re-running diarization.
   - Unquoted modernist prose (zero quote markers) fails cleanly with a clear diagnostic warning rather than silently fabricating speakers.
   - Before promoting book presets to core defaults, prototype outputs run through `klens calibrate` (cross-backbone MiniLM vs. BGE Tier-1 agreement + time-reversal/cross-trace placebos per ADR-001 §3).

---

## 6. HTTP / SSE / WebSocket API Specification (`klens[api]` & Stdlib Runtime)

KLens ships a dual-runtime local server (`src/klens/api/server.py`) powered by a zero-dependency stdlib HTTP/SSE/RFC-6455 WebSocket server by default (`klens ui` / `klens serve`), with optional FastAPI ASGI parity via `pip install klens[api]` (`fastapi`, `uvicorn`). Core `klens` dependencies (`numpy`, `scipy`, `scikit-learn`) remain untouched.

### 6.1 Implemented Live Endpoint Surface (`src/klens/api/server.py`)

Both `KLensApiServer` and `create_fastapi_app()` expose the exact same Unified Research Workbench contract (see [**design-system/WORKBENCH_SPEC.md**](design-system/WORKBENCH_SPEC.md)):

| Method & Path | Mode | Purpose |
| :--- | :--- | :--- |
| `GET /` · `GET /api/v1/atlas` · `GET /api/v1/health` | Sync | Render Unified Research Workbench HTML (`workbench.css` + `workbench.js`), fetch unbounded Corpus Atlas JSON, check server health |
| `GET /api/v1/analyses` | Sync | List all session analyses in `LiveAnalysisStore` (metrics, config, CLI command) for the Run Tray & Multi-Run Matrix |
| `POST /api/v1/analyses` · `POST /api/v1/demo` | Sync | Run `klens.engine` (`encoder_mode`, `backbone`, `precision`, `threshold_mode`, `solver`, `hierarchical`, `max_factions`, `t_cert_limit`, `calibration_dir`, `max_speakers`, `narrator_mode`, `proposition`) or 6-agent demo; caches `.klens.json` + `.Z.npz` |
| `POST /api/v1/analyses/{id}/rerun` | Sync | Clone an existing analysis source (path or uploaded turns) with modified CLI config parameters for live A/B comparison |
| `GET /api/v1/analyses/{id}/journey` · `/folio` · `/workbench` | Sync | Render 3D Journey (default), 2D Folio Broadsheet, or legacy Observatory HTML surface |
| `GET /api/v1/analyses/{id}/monograph` · `GET /api/v1/monograph/origin` | Sync | Compile bundle, paper (`?paper_id=&with_receipt=1`), or Origin-to-Observatory monograph HTML |
| `GET /api/v1/analyses/{id}/bundle` · `/csv` · `/z-sidecar` · `/export` | Sync | Download `.klens.json`, round/conformal CSV, compressed float32 `.Z.npz`, or standalone offline HTML |
| `GET /api/v1/analyses/{id}/svg/{style}` · `/plate/{style}` | Sync | Render any of 26 archival lenses as inline SVG or downloadable `svg \| png \| pdf` (`rsvg-convert` / `resvg_py`) |
| `GET /api/v1/analyses/{id}/video` · `/legacy-mpl` | Sync | On-demand monograph MP4 walkthrough (`ffmpeg`) or legacy Matplotlib telemetry PNG |
| `POST /api/v1/analyses/{id}/shortcut` | Sync (`<50ms`) | Live counterfactual centroid-blending simulation (`blend_alpha`, `shortcut_round_idx`) on read-only `Z.npz` |
| `POST /api/v1/compare` | Sync | Controlled K-Channels + metric/round-series A/B comparison across file paths, uploaded turns, pinned `analysis_id_a`/`analysis_id_b`, or same-trace `config_a`/`config_b` |
| `POST /api/v1/ingest` | Sync | 4-track book/script diarizer (`rules \| onnx \| local-llm`, `turns_per_round`, `max_speakers`, `narrator_mode`) |
| `POST /api/v1/calibrate` | Sync | Multi-backbone corpus calibration (`backbones`, `precision`, `no_hybrid`, `no_placebos`, `max_traces`) + inline C4 Archival Plate SVG |
| `GET /api/v1/references` | Sync | List all 14 primary papers & 4 lineages (`format=json\|bibtex\|markdown\|table`, `?module=&lens=`) |
| `POST /api/v1/replicate/{paper_id\|all}` | Sync | Execute single-paper or full 14-paper replication (`mode=fast\|active_source\|full`, custom `transcript_path` or `turns`) returning `.replication.json` |
| `POST /api/v1/streams` · `GET /api/v1/streams/{id}` (`/turns`, `/events`, `WS`) | REST / SSE / WS | Live `<60ms` causal `StreamDelta` streaming across 4 tracks (`character`, `prose`, `event_shock`, `setting_anchor`) with proactive DISSENT Intervention Cards |

### 6.2 Core Request / Response Contracts

```json
// POST /api/v1/analyses
{
  "source_id": "sha256:4a10b7...",
  "encoder": {"mode": "dense", "backbone": "minilm", "precision": "int8"},
  "threshold_mode": "adaptive",
  "hierarchical": {"enabled": false, "max_factions": 8, "solver": "auto"},
  "cast_filter": {"max_manifold_speakers": 12, "min_utterances": 3},
  "narrator_mode": "context_only",
  "calibration_corpus_id": null
}
// 202 Accepted
{
  "job_id": "job_01J...",
  "analysis_id": "sha256:9f82c1...",
  "cache_hit": false,
  "events_url": "/api/v1/jobs/job_01J.../events",
  "cli_command": "klens run source.json --encoder dense --backbone minilm --precision int8"
}
```

```json
// POST /api/v1/analyses/{id}/counterfactual
{
  "kind": "leave_one_out | shortcut_blend | range_slice",
  "drop_speaker_ids": [1],
  "round_range": [10, 55],
  "trigger_round": null
}
// 200 OK
{
  "baseline": {"lambda_2": 1.000, "k_star": 3.82, "spread_ratio": 1.27},
  "counterfactual": {"lambda_2": 0.941, "k_star": 2.95, "spread_ratio": 0.91},
  "delta": {"lambda_2": -0.059, "k_star": -0.87, "spread_ratio": -0.36},
  "cli_command": "klens run source.json --drop-speakers Callicles --range 10:55"
}
```

### 6.3 Runtime Concurrency, Memory & Security Guardrails
- **Warm Encoder Pool:** Bounded LRU holding at most `2` loaded ONNX backbones (`<= 1 GB` RAM ceiling on 15 GiB machines).
- **Bounded CPU Executor:** `ProcessPoolExecutor(max_workers=2)` (configurable via `KLENS_MAX_WORKERS`) keeps asyncio/WebSocket heartbeats responsive and prevents OOM under concurrent requests.
- **Zero-Browser Static Render Isolation:** Default `/views/{style}.{svg|png}` renders execute inside a persistent lightweight JS SVG worker + thread-safe `resvg`/`rsvg-convert` (`<50ms`); legacy `--legacy-mpl` fallback runs exclusively under `MPLBACKEND=Agg` behind a dedicated lock until retired.
- **Security Defaults:** `klens serve` / `klens ui` binds strictly to `127.0.0.1` with an ephemeral local session token; HTTP endpoints never accept arbitrary host paths outside explicitly registered workspace roots (`--workspace-dir`) or uploaded sources.

---

## 7. Executable References & Credits Registry (`src/klens/references/`)

Moves replication logic out of repo-only `scripts/replicate_real_app.py` into an installable package module (`src/klens/references/`) backing both CLI (`klens references`, `klens replicate`) and **Scale 4 UI provenance chips**.

### 7.1 Registered 10-Paper Canon

| Paper ID | Title & Authors | Primary KLens Modules | Fast Fixture Mode (`<15s`) | Active-Source Suite (`<5s`) |
| :--- | :--- | :--- | :--- | :--- |
| `2608.05956` | *Certifying Collective Reasoning via Koopman Spectral Analysis* — Khan & Dey | `spectral.py`, `vis_spectrum.py`, `vis_basins.py` | Bundled negotiation + debate traces | EDMD spectrum, walk-forward OOS, $T_{\text{cert}}$ |
| `2610.28285` | *Conformal Koopman Certificates* — Dey & Marchetti | `spectral.py`, `vis_conformal.py`, `evidence.py` | Split CP on bundled `samples/` | $q_{1-\delta}$, Cor. 1 $\widehat{T}_{\text{CK}}(\varepsilon)$, §IV-4 $\kappa(W)$ sweep, Thm 2 $\hat{\rho}_{\text{CP}}$ |
| `2506.15589` | *Multi-Agent, Multi-Scale Systems with the Koopman Operator* — Bakker | `spectral.py`, `stream.py` | Hierarchical vs. micro coarse-graining fixture | Macro-faction centroid vs. micro residual split |
| `2602.03794` | *Agent Scaling via Diversity* — Yang et al. | `spectral.py`, `vis_leverage.py` | Diversity collapse + leave-one-out fixture | $K^*(t)$ trajectory & $\Delta K^{*(-i)}$ keystones |
| `2603.20324` | *When Agents Disagree: The Selection Bottleneck* — Maryanskyy et al. | `spectral.py`, `vis_triad.py`, `geometry.py` | 1992 debate + targeted-adversary fixture | Contrarian ($180^\circ$) vs. Orthogonal ($90^\circ$) triad |
| `2612.03780` | *DISSENT: Breaking False Consensus* — Kong et al. | `evidence.py`, `vis_integrity.py`, `alerts.py` | False-consensus vs. grounded convergence fixture | Evidence novelty decay, ECP round, false-consensus risk |
| `2605.15343` | *Belief Engine: Auditable Agent Stance* — Yang, Flechtner, Dailisan & Bakker | `encoders.py`, `evidence.py`, `vis_integrity.py` | Stance log-odds uptake–anchoring fixture | Per-speaker `(u, a)` map & NLI stance trajectory |
| `2606.00820` | *Not All Flips Are Conformity* — Hao et al. | `evidence.py`, `vis_integrity.py` | Conformity vs. principled revision fixture | Evidence-grounded shift vs. echo assimilation taxonomy |
| `2608.02827` | *Emergence of Biased Consensus* — Okawa | `evidence.py`, `vis_spectrum.py`, `geometry.py` | Heterogeneity vs. homogeneous collapse fixture | Shear, polytope collapse & diversity damping |
| `2602.12583` | *Opinion Dynamics with LLM Agents* — He et al. | `geometry.py`, `vis_leverage.py`, `evidence.py` | Anchoring & lead-lag transfer fixture | `Path-Length Anchor`, directed vocab lead-lag $L_{ij}$ |

### 7.2 Three Explicit Replication Modes (Honest ETAs & Receipts)
1. **`active_source` (`< 5s`):** runs the selected paper's full diagnostic battery against the user's currently loaded dialogue, novel, or swarm trace using cached `InteractionState`.
2. **`fast` (`< 15s`):** runs end-to-end real-app replication (zero mocked hooks) against small self-contained fixtures packaged inside `klens`.
3. **`full` (async job, minutes):** verifies external benchmark corpora presence/checksum, runs full multi-corpus/multi-backbone replication, streams SSE progress, and writes a verifiable `.replication.json` receipt (`timestamp`, `git_sha`, `encoder`, `pass_count`, `metrics`, `deltas_vs_paper`).

### 7.3 CLI Surface Additions (Backward-Compatible)
- Existing `klens demo`, `klens run`, `klens plot`, `klens calibrate` remain 100% backward-compatible.
- New subcommands:
  - `klens ingest <path> [--domain auto|transcript|swarm|book|corpus] [--diarizer rules|onnx|local-llm] [--out <file>]`
  - `klens ui [path|dir] [--port 8765] [--no-browser]` (starts local `127.0.0.1` API + Furnas UI)
  - `klens serve [--host 127.0.0.1] [--port 8765] [--workspace-dir <dir>]` (headless API server)
  - `klens references [paper_id] [--json]`
  - `klens replicate <paper_id|all> [--mode fast|full|active] [--on <source>] [--out <receipt.json>]`

---

## 8. Phased Delivery Plan & Verification Gates

| Phase | Scope | Exit Verification Gate |
| :--- | :--- | :--- |
| **Phase 1: Engine Core, `.klens.json`, Furnas Standalone HTML & Zero-Playwright SVG Export** | Extract `klens.engine` (eliminating `O(T²)` batch re-encoding), add `.klens.json` v1 + `Z.npz` export, build modular `src/klens/ui_assets/` (vendored Three.js + Observable Plot/D3) with all 4 coupled fisheyes (3D Anchor + Follow Mode + Dual-Focus + Fisheye Timeline + Virtualized Context Track + 8 Tier-A native linked lenses + `Copy CLI`), and add the persistent JS/SVG + `rsvg-convert`/`resvg` static export bridge. | Full pytest green; real-CLI headless `.svg` & `.png` export verified (`<100ms`/chart, zero Playwright); Playwright E2E live browser verification (`0` console/WebGL errors) on desktop `1440×900`, laptop `1280×800`, mobile `390×844` + fullscreen across short (`T=9`), long (`T=70`), and high-`N` (`N=25`) traces; standalone HTML `< 2.5 MB`. |
| **Phase 2: `klens[api]` Server, Remaining 12 Observable Plot/D3 Lenses & Scale 0 Atlas** | Add FastAPI REST/SSE/WS service, bounded worker/ONNX pool, paginated Context Track, live `/counterfactual`, port remaining 12 views to `ui_assets/lenses/` (`20/20` views unified in Plot/D3 + Three.js), Scale 0 Corpus Atlas, and `klens ui` / `klens serve`. | API contract + concurrency/cancellation tests; live WS swarm streaming test; all 20 views verified in both Furnas UI and headless SVG/PNG CLI export + zero path-traversal security tests. |
| **Phase 3: Executable References & Real-App Replication** | Package `src/klens/references/` for all 10 papers, wire `klens references` / `klens replicate`, and connect Scale-4 UI provenance chips + live `.replication.json` receipts. | All 10 `fast` replications execute end-to-end through `klens.engine` (zero synthetic test stubs); `active_source` suite passes on Plato *Gorgias* and FOMC Aug 2011; CLI and API produce byte-identical receipts. |
| **Phase 4: Multi-Domain Ingest & Local Book Diarization** | Implement `klens.ingest` (`transcript`, `swarm`, `book` with `rules \| onnx \| local-llm` scene-batched diarizer + cast folding + editable `*.diarized.json` cache + `Narrator ∈ Manifold` toggle). | Public-domain novel benchmark (e.g., Austen / Dostoevsky chapter suite) verified for quote attribution accuracy, `present_mask` scene isolation, Synchronized Context Track lockstep playback, and ADR-001 `klens.calibration` Tier-1 invariance + placebo audit. |
