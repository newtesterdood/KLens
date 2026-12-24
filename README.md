# KLens: Koopman Spectral Consensus Platform — Unified Research Workbench, 3D Journey, Folio & CLI

**KLens** decodes the latent dynamical geometry of multi-party discussion using **Koopman Operator Theory**—tracking issue emergence, attractor basins, faction crystallization, and consensus vs. deadlock through its **Unified Research Workbench** (`klens ui`, covering **Corpus & Ingest**, **3D Journey**, **2D Folio**, **Lens Plate (27)**, **Observatory**, **Comparative A/B & Multi-Run Matrix**, **Calibration**, **14-Paper Author Validation Receipts**, and **Live Streaming**), with copyable **CLI equivalents** for headless automation.

---

## Primary UI: Unified Research Workbench

KLens leads with a zero-CDN **Unified Research Workbench** served locally via `klens ui` (plus standalone offline HTML exports). Everyday inspection and comparative analysis stay focused while advanced certification parameters, counterfactual simulation, and publication exports unfold on demand. Every interactive view also displays and copies its exact reproducible `klens` CLI equivalent for scripting and CI.

```bash
# Launch the Unified Research Workbench in your browser (http://127.0.0.1:8765)
klens ui
```

<details>
<summary>Direct-launch & offline HTML CLI equivalents</summary>

```bash
# Jump straight into 3D Journey or 2D Folio
klens ui samples/debate_bush_clinton_perot_1992_full.json
klens ui samples/scotus_trump_v_us_2024.json --surface folio --ui-theme dusk

# Export a standalone zero-CDN offline HTML
klens plot samples/debate_bush_clinton_perot_1992_full.json \
  --html out/debate_1992_journey.html \
  --potential-mode log --potential-alpha 4.0 --potential-depth 1.0
```

</details>

### Workbench Workflow (6 Tabs + Persistent Run Tray)
1. **`01 · Corpus & Ingest`** — Full corpus browser with search & domain filters, 1-click **Open 3D Journey** / **Open Folio** / **Pin A** / **Pin B**, and a collapsible Upload & **4-Track Diarizer** (`klens ingest --backend rules|onnx|local-llm --turns-per-round`).
2. **`02 · Inspect & Playback`** — Embedded stage switching across **3D Journey** (default), **2D Folio**, **Lens Plate (27)** (with live **Instrumentation & Visual Justification** drawers), **Observatory**, and **Monograph**, plus **Re-Run w/ Config**, collapsible **Counterfactual Steering Simulator** (on read-only `Z.npz`), and an **Exports ▾** menu (HTML, 27-style **SVG / PNG / PDF** plates, CSV, `.klens.json`, `.Z.npz`, legacy Matplotlib PNG, and MP4 walkthrough video).
3. **`03 · Compare`** — Comparative analysis across **Two Corpus Traces**, **Same Trace · Two Configs** (encoder/backbone/threshold/proposition sweeps), or **Pinned Session Runs**: Delta KPIs with Epistemic Guards, aligned trajectory overlay, synced 27-lens round scrubber (or Dual 3D Journey / Dual 2D Folio), and a sortable **Multi-Run Session Matrix**.
4. **`04 · Calibrate`** — Multi-backbone picker (`minilm`..`pm-minilm`, `tfidf`), advanced `--precision` / `--no-hybrid` / `--no-placebos` controls, inline **C4 Calibration Plate**, and JSON/SVG downloads.
5. **`05 · Replicate & Lineage`** — 4 Foundational Lineages + 14 Primary Papers with `--module` / `--lens` filters, **Validate Receipt** (Observed-vs-Expected assertions, Epistemic Guards, Instrumented Metrics), clickable **Inspect Lens** jumps, **Origin Monograph**, **Replicate All (14)**, downloadable `.replication.json` receipts, and BibTeX/Markdown/JSON/Table copy.
6. **`06 · Live Stream`** — Real-time `<60ms` causal `StreamDelta` WebSocket/HTTP console across all 4 tracks with live telemetry and proactive DISSENT interventions.

> **Visualizations, Design System, Wiki & Showcase Exports:**
> - **Hands-On Manual Reproduction Wiki (Playbooks `P0–P6` · `16` Videos · Complete `27`-Lens Visual Atlas · Guides `01–15`):** [**wiki/Home.md**](wiki/Home.md) · Offline interactive reader with Video Theater, inline H.264 walkthroughs & 2× Lanczos zoom crops: [**`wiki/index.html`**](wiki/index.html).
> - All 5 interactive surfaces, all 27 analytical lenses, visual channel justifications, and benchmark figure walkthroughs: [**docs/VISUALIZATION_GUIDE.md**](docs/VISUALIZATION_GUIDE.md).
> - Design system & UI specifications: [**docs/design-system/WORKBENCH_SPEC.md**](docs/design-system/WORKBENCH_SPEC.md) · [**docs/design-system/JOURNEY_SPEC.md**](docs/design-system/JOURNEY_SPEC.md) · [**docs/design-system/FOLIO_SPEC.md**](docs/design-system/FOLIO_SPEC.md) · [**docs/DESIGN_SYSTEM_ARCHIVAL_OBSERVATORY.md**](docs/DESIGN_SYSTEM_ARCHIVAL_OBSERVATORY.md).
> - Step-by-step replication & author validation guide: [**docs/REPLICATION_GUIDE.md**](docs/REPLICATION_GUIDE.md) · Verified citations: [**docs/REFERENCES.md**](docs/REFERENCES.md).
> - Ready-to-open showcase exports (`6` real traces in standalone HTML, static plates, and MP4): [`out/showcase/`](out/showcase/).

### Manual Reproduction Wiki (`P0–P6` Playbooks · `16` MP4 Videos · `27`-Lens Visual Atlas · `01–15` Guides)

New to KLens? Work through the step-by-step playbooks in the **[Manual Reproduction Wiki](wiki/Home.md)** (or open **[`wiki/index.html`](wiki/index.html)** locally for the 1080p Archival Monograph Video Theater, inline `1440×900` H.264 walkthrough videos on every playbook and guide, interactive 27-lens plate gallery, Daylight/Dusk Archival Cotton theming, and 2× Lanczos zoom crops):

| Stage | Playbook | What You Do |
| :--- | :--- | :--- |
| **`P0`** | [Launch Workbench, Configure & Run Demo](wiki/playbooks/p0-launch-config-and-demo.md) | Boot `klens ui`, set CLI-synced flags, run `▶ Run Demo`, and toggle Dusk Folio + Justification drawer. |
| **`P1`** | [Browse Corpus, Filter Domains & Diarize](wiki/playbooks/p1-corpus-ingest-and-diarizer.md) | Search all 31 indexed transcripts, pin runs, and diarize raw prose/scripts into 4-track JSON (`klens ingest`). |
| **`P2`** | [Explore 3D Journey, 2D Folio & 27 Lenses](wiki/playbooks/p2-journey-folio-and-27-lenses.md) | Switch inline across 3D Boltzmann wells, quote-grounded 2D Folio Tomograph, direct SVG plates, and Observatory. |
| **`P3`** | [Audit Dissent, Conformal Bounds & Integrity](wiki/playbooks/p3-dissent-conformal-and-integrity-audit.md) | Separate Substantive Orthogonals (`✦`) vs. Procedural Chairs (`✧`), enable Split CP, and audit NLI Belief Engine. |
| **`P4`** | [Counterfactual Steering & Publication Exports](wiki/playbooks/p4-counterfactual-steering-and-exports.md) | Sweep read-only `Z.npz` steering (`α`, onset `R_t`), clone runs with **Re-Run w/ Config**, and export HTML/SVG/PNG/PDF/MP4. |
| **`P5`** | [Comparative A/B Diffs & Session Matrix](wiki/playbooks/p5-comparative-ab-and-session-matrix.md) | Compare Two Traces, Same Trace · Two Configs, or Pinned Runs with synced 27-lens scrubbing and sortable Matrix CSV. |
| **`P6`** | [Calibrate, Validate 14 Papers & Stream Live](wiki/playbooks/p6-calibrate-replicate-and-stream-live.md) | Run multi-backbone `C4` calibration, verify `14/14` SHA-256 receipts, and stream `<60ms` WebSocket turns + DISSENT cards. |

**Recorded Walkthrough Guides (`13` Live H.264 Videos + `3` Native 1080p Monograph MP4s + `27`-Lens Atlas + CLI):**
- **Workbench & Surfaces:** [01 · Corpus, Config & Demo](wiki/guides/01-workbench-corpus-config-and-demo.md) · [02 · 3D Journey, 2D Folio & Exports](wiki/guides/02-3d-journey-and-2d-folio-surfaces.md) · [06 · Counterfactual Steering & Re-Run](wiki/guides/06-counterfactual-steering-and-rerun.md) · [13 · Archival Monographs, 1080p Videos & Dual 3D/2D Compare](wiki/guides/13-archival-monographs-and-dual-surface-compare.md)
- **All 27 Archival Lenses (Live + Full-Resolution Atlas):** [03 · Triad, Chairs & Leverage](wiki/guides/03-triad-dissent-and-procedural-chairs.md) · [04 · Conformal, Spectrum & Rigor](wiki/guides/04-conformal-certification-and-spectral-rigor.md) · [05 · Integrity, NLI, Channels & Geometry](wiki/guides/05-integrity-belief-engine-and-nli-stance.md) · [11 · 3D Playback, Basins, Flow & Manifold Lenses](wiki/guides/11-dynamical-basins-flow-and-3d-manifold-lenses.md) · [12 · 2D Folio, Telemetry, Plate C3 & Plate C5](wiki/guides/12-spectral-telemetry-congruence-and-provenance-lenses.md) · [14 · Complete 27-Lens Visual Atlas](wiki/guides/14-complete-27-lens-visual-atlas.md)
- **Comparative, Calibration, Replications, Streaming & CLI:** [07 · Comparative A/B & Matrix](wiki/guides/07-comparative-ab-and-multi-run-matrix.md) · [08 · Multi-Backbone Calibration & C1–C4](wiki/guides/08-calibration-and-epistemic-bedrock.md) · [09 · 14-Paper Receipts & Plate R1](wiki/guides/09-14-paper-replications-and-monographs.md) · [10 · Diarizer & Live WebSocket Stream](wiki/guides/10-diarizer-and-live-websocket-stream.md) · [15 · Automated CLI, Benchmarks & Tests](wiki/guides/15-automated-cli-benchmarks-and-verification.md)

### Workbench UI & CLI Equivalence Matrix

| Capability | Workbench UI (`klens ui`) | CLI Equivalent | REST / Export Endpoint |
| :--- | :--- | :--- | :--- |
| **3D Journey Map (Default)** | **01 · Corpus** → **Open 3D Journey** / **02 · Inspect & Playback** + **Scale** & **CLI** popovers | `klens ui <file> [--potential-mode log\|linear\|absolute] [--potential-depth 1.0] [--potential-alpha 4.0] [--ui-theme daylight\|dusk]` | `GET /api/v1/analyses/{id}/journey` |
| **2D Folio** | **01 · Corpus** → **Open Folio** / **02 · Inspect** toolbar | `klens ui <file> --surface folio` / `klens plot <file> --html --surface folio` | `GET /api/v1/analyses/{id}/folio` |
| **Legacy Observatory** | **02 · Inspect** → **Observatory** / Corpus card **More** | `klens ui <file> --surface observatory` | `GET /api/v1/analyses/{id}/workbench` |
| **Run Analysis & All Flags** | **Run Configuration** bar (4 quick controls + `<details>` Advanced Certification Flags) + **Re-Run w/ Config** + **Session Run Tray** | `klens run <file> --encoder --backbone --precision --threshold-mode --solver --max-speakers --narrator-mode --hierarchical --max-factions --t-cert-limit --calibration-dir --proposition` | `GET / POST /api/v1/analyses` · `POST /api/v1/analyses/{id}/rerun` |
| **Reference 6-Agent Demo** | Workbench masthead **▶ Run Demo** | `klens demo` | `POST /api/v1/demo` |
| **Counterfactual Steering** | **02 · Inspect** → **Counterfactual Steering Simulator** (`blend_alpha` & onset sliders) | `klens plot <file> --style shortcut` | `POST /api/v1/analyses/{id}/shortcut` |
| **Static SVG/PNG/PDF Plates** | **02 · Inspect → Exports ▾** (SVG / PNG / PDF + Legacy MPL) & Folio **03 · Analytical Atlas** | `klens plot <file> --style <lens> --theme auto\|paper\|dark\|folio\|folio_dusk [--compact] [--legacy-mpl]` | `GET /api/v1/analyses/{id}/svg/{style}` · `/plate/{style}?format=svg\|png\|pdf` · `/legacy-mpl` |
| **CSV, Bundle, Z.npz & HTML** | **02 · Inspect → Exports ▾** (HTML Journey/Folio/Observatory, CSV, `.klens.json`, `.Z.npz`) | `klens run <file> -o out.csv --conformal-csv --bundle out.klens.json --z-sidecar out.Z.npz` | `GET /api/v1/analyses/{id}/csv` · `/bundle` · `/z-sidecar` · `/export` |
| **Comparative A/B & Matrix** | **03 · Compare** (Two Traces, Same Trace · Two Configs, Pinned Runs, Overlay SVG, Synced 26-Lens Scrubber, Dual 3D/Folio, Multi-Run Matrix + JSON/CSV export) | `klens compare <trace_a> <trace_b> [--label-a ...] [--label-b ...] [--exclude-speakers ...] [--json ...]` | `POST /api/v1/compare` |
| **4-Track Book Diarizer** | **01 · Corpus → Upload & 4-Track Diarizer** (`<details>` backend & round options + JSON download) | `klens ingest <source> [--backend rules\|onnx\|local-llm] [--turns-per-round 12] [--max-speakers 16] [--narrator-mode ...]` | `POST /api/v1/ingest` |
| **Corpus Calibration & C4** | **04 · Calibrate** (multi-backbone picker, advanced flags, inline **C4 Plate SVG**, JSON/SVG download) | `klens calibrate <dir> --backbones ... [--precision ...] [--no-hybrid] [--no-placebos] [--max-traces ...] [-o ...] [--plot ...]` | `POST /api/v1/calibrate` |
| **14-Paper Replications & Author Validation** | **05 · Replicate & Lineage** (**Validate Receipt** w/ Observed-vs-Expected assertions, Epistemic Guards, Metrics, clickable **Inspect Lens** chips, **Replicate All (14)**, `.replication.json` download) | `klens replicate <paper_id\|all> [--mode fast\|active_source\|full] [--input ...]` | `POST /api/v1/replicate/{paper_id\|all}` |
| **Visual Representation Justification** | **02 · Inspect → Instrumentation & Visual Justification** (`Lens Plate (27)` inline), **03 · Compare** & **04 · Calibrate** rationale drawers | — | `GET /api/v1/catalog` |
| **BibTeX / References** | **05 · Replicate & Lineage** (Module/Lens filters + BibTeX / Markdown / JSON / Table copy) | `klens references --format bibtex\|markdown\|json\|table [--module ...] [--lens ...]` | `GET /api/v1/references?format=...&module=...&lens=...` |
| **Archival Monograph & MP4** | **05 · Replicate** (**Origin Monograph**, `--with-receipt` Paper Monographs) & **02 · Inspect → Exports ▾ → Walkthrough MP4** | `klens monograph <paper_id\|origin\|--input file> --html --video [--with-receipt]` | `GET /api/v1/analyses/{id}/monograph` · `/video` · `GET /api/v1/monograph/origin` |
| **Live WebSocket Stream** | **06 · Live Stream** (`StreamDelta` console) + Journey **WS** popover | `klens serve` + `WS /api/v1/streams/{id}` | `POST /api/v1/streams` · `WS /api/v1/streams/{id}` |

---

### The Paradigm: Pointing the Lens at the Mirror

Recent foundational research has introduced operator-theoretic, statistical-certification, and deliberation-integrity frameworks to audit collective reasoning in multi-agent systems:
* **Khan & Dey (2026)** ([arXiv:2608.05956](https://arxiv.org/abs/2608.05956)) & **Bakker (2025)** ([arXiv:2506.15589](https://arxiv.org/abs/2506.15589)) introduced RFF-EDMD Koopman spectral certification ($|\lambda_2|$, $T_{\text{cert}}$), state centering, 1D slow-mode eigenmode sign bipartition (clustering), and multi-scale hierarchical Koopman formulations for multi-agent networks (with zero outlier/contrarian/orthogonal Triad or actor-trajectory descriptors in `2608.05956`).
* **Dey & Marchetti (2026)** ([arXiv:2610.28285](https://arxiv.org/abs/2610.28285)) proved finite-sample **Conformal Koopman Certificates** ($\widehat{T}_{\text{CK}}(\varepsilon)$, Corollary 1 simultaneous tolerance curves, §IV-4 $\kappa(W)$ spurious-mode detection, and Theorem 2 decision robustness margins).
* **Yang, Qu, Wen, Shi, Wen, Zhang, Wierman & Gu (2026)** ([arXiv:2602.03794](https://arxiv.org/abs/2602.03794)) & **Maryanskyy, Budnikov & Kaliyev (2026)** ([arXiv:2603.20324](https://arxiv.org/abs/2603.20324)) proved that large agent swarms collapse into a small number of effective reasoning channels ($K^*$) and analyzed single-round generate-then-select LLM pipelines (MoA vs. Self-MoA), deriving the scalar judge selection bottleneck threshold $s^*$.
* **Kong et al. (2026)** ([arXiv:2612.03780](https://arxiv.org/abs/2612.03780)), **Yang et al. (2026, NeurIPS)** ([arXiv:2605.15343](https://arxiv.org/abs/2605.15343)), **Hao et al. (2026)** ([arXiv:2606.00820](https://arxiv.org/abs/2606.00820)), **Okawa (2026, ICML)** ([arXiv:2608.02827](https://arxiv.org/abs/2608.02827)), and **He et al. (2026)** ([arXiv:2602.12583](https://arxiv.org/abs/2602.12583)) studied evidence-novelty collapse (ECP), auditable log-odds stance updates `(u, a)`, conformity-vs.-evidence flip decomposition, biased consensus phase transitions, and DeGroot / Friedkin–Johnsen scalar LLM opinion dynamics simulation.

**KLens was built to point the lens made possible by this body of research directly back at the mirror.** Rather than treating discussion as static textual outputs, KLens models multi-party deliberations as continuous-time dynamical manifolds, contributing original geometric, statistical-calibration, and causal-streaming inventions on top of those foundations:
* **Phantom-Center Multi-Cluster Residual Resolution & Full Geometric Disagreement Spectrum**: `0°` Aligned ↔ `90°` Substantive Orthogonal (`✦`) vs. Procedural Chair (`✧`) ↔ `180°` Antipodal Contrarian (`▲`) ↔ Radial Outlier (`◆`).
* **15-Primitive Actor-to-Actor & Trajectory Geometric Taxonomy**: `radial_velocity`, `anchor_score`, `orbiter_score`, `spiral_score`, `pendulum_score`, `satellite_score`, `bridge_score`, `wedge_score`, `reframer_score`, `shadow_score`, `vortex_score`, `goalpost_score`, `procedural_score`, room-level `Polytope` / `Shear` / `Limit Cycle`, and the **5-state Topological Phase Machine**.
* **Calibration, Measurement-Theory & Causal Streaming Core**: Within-trace round-shuffled null adaptive calibration (`--threshold-mode adaptive`), 3-way applicability conservation (`hatched n/a`), the 11-point mask-immune congruence contract (`RANDOM_NULL` ceiling), LOTO global cone-centering + Q7 MDE `(Cohesion, Directionality)` phase plane, per-trace RMS hybrid NLI scaling ($r = 0.266$), and a strictly causal `<1 ms` streaming engine + 4-track book diarizer.

> 🧭 **Origin & Evolution — From 14 Papers to Unified Observatory**: Read [**docs/RESEARCH_TO_OBSERVATORY.md**](docs/RESEARCH_TO_OBSERVATORY.md) or open **`05 · Replicate & Lineage → Origin Monograph`** inside `klens ui` (CLI equivalent: `klens monograph origin --html out/origin.html --video out/origin.mp4`) for the complete arc from our 4 classical lineages and 14 starting papers through the 7 empirical falsifications that shaped KLens's causal streaming core, 4-track diarizer, and 26-lens Archival Workbench.
>
> 📖 **Research Perspective (Working Draft)**: Read the cross-disciplinary whitepaper on this emerging area of study: [**[DRAFT] Spectral Telemetry and Operator-Theoretic Foundations for Multi-Agent Deliberation**](docs/RESEARCH_PERSPECTIVE.md).
>
> 🎨 **Visualization Guide & Technical Reports**: Explore all 5 interactive surfaces, all **27 analytical lenses**, visual channel justifications, and benchmark figure walkthroughs in [**docs/VISUALIZATION_GUIDE.md**](docs/VISUALIZATION_GUIDE.md). Technical architecture and empirical reports: [**docs/ARCHITECTURE_ADR.md**](docs/ARCHITECTURE_ADR.md), [**docs/GEOMETRIC_RELATIONSHIPS.md**](docs/GEOMETRIC_RELATIONSHIPS.md), [**docs/GEOMETRY_CONSISTENCY_AUDIT.md**](docs/GEOMETRY_CONSISTENCY_AUDIT.md), [**docs/FULL_CORPUS_BENCHMARK_REPORT.md**](docs/FULL_CORPUS_BENCHMARK_REPORT.md), [**docs/PHILOSOPHICAL_DISCOURSE_BENCHMARK_REPORT.md**](docs/PHILOSOPHICAL_DISCOURSE_BENCHMARK_REPORT.md), [**docs/ROSETTA_AND_CALIBRATION_REPORT.md**](docs/ROSETTA_AND_CALIBRATION_REPORT.md), [**docs/MULTI_BACKBONE_BENCHMARK_REPORT.md**](docs/MULTI_BACKBONE_BENCHMARK_REPORT.md), [**docs/SILENCE_POLICY_AND_HAWKES_AUDIT.md**](docs/SILENCE_POLICY_AND_HAWKES_AUDIT.md), [**docs/CONFORMAL_KOOPMAN_UPGRADE_PLAN.md**](docs/CONFORMAL_KOOPMAN_UPGRADE_PLAN.md), and [**docs/REPLICATION_BENCHMARK_REPORT.md**](docs/REPLICATION_BENCHMARK_REPORT.md).
>
> 🏛️ **System Architecture Diagram**: Interactive editorial SVG/HTML blueprint in [**docs/klens_architecture.html**](docs/klens_architecture.html) ([SVG](assets/klens_architecture.svg) · [PNG](assets/klens_architecture.png)).

---

## System Architecture

KLens processes deliberations through four decoupled layers ([interactive blueprint](docs/klens_architecture.html) · [ADR-001](docs/ARCHITECTURE_ADR.md) · [ADR-002](docs/ARCHITECTURE_FURNAS_API.md)):

1. **Layer 01 — Ingress & State Encoding:** Ingests JSON/JSONL transcripts, live streams, or 4-track diarized narratives into an immutable state tensor $Z \in \mathbb{R}^{T \times N \times d}$ with `spoken_mask <= present_mask` carry-forward (`SilencePolicy.GATED`).
2. **Layer 02 — Koopman Lifting & EDMD Core:** Centers disagreement $\Delta(t) = Z(t) - \bar{Z}(t)$, lifts via consensus-anchored Random Fourier Features, solves primal or snapshot-dual EDMD $\hat{K}$, and pairs deadlines with causal walk-forward validation (`koopman_fit_confidence`).
3. **Layer 03 — Spectral, Geometric & Integrity Analytics:** Computes $|\lambda_2|$, $T_{\text{cert}}$, Split CP $\widehat{T}_{\text{CK}}(\varepsilon)$, effective reasoning channels $K^*$, multi-cluster Triad and 15 Layer-2 geometric descriptors, semantic topic synthesis, and operational alerts.
4. **Layer 04 — Workbench, Views & Exports:** Serves all interactive surfaces, 27 analytical SVG lenses, standalone HTML/MP4 exports, CSV logs, and `.klens.json` / `.Z.npz` bundles from that shared state (see [**docs/VISUALIZATION_GUIDE.md**](docs/VISUALIZATION_GUIDE.md) and [**docs/design-system/WORKBENCH_SPEC.md**](docs/design-system/WORKBENCH_SPEC.md)).

---

## Core Deliberation Inquiries


The KLens workbench provides experimental tooling across seven core capabilities:

1. **Text-Based Debate Trajectories, Immutable State & Pluggable Encoders**: Ingests turn-by-turn JSON/JSONL streams into a domain-neutral, read-only `InteractionState` (`spoken_mask` vs. `present_mask`, `SilencePolicy.GATED`, `scene_boundaries`, and explicit `ExogenousShock` forcing terms). Defaults to **Per-Trace RMS-Calibrated Hybrid Semantic + NLI Stance Encoding** (`--encoder hybrid`: pure-CPU ONNX `MiniLM` + `DeBERTa-v3-xsmall` NLI with $r = 0.266$, automatically falling back to `dense` or `tfidf` when ONNX packages or local HF cache weights are unavailable), with pluggable dense backbones (`minilm`, `bge-base`, `e5-base`, `gte-modernbert`, `me5-base`, `pm-mpnet`, `pm-minilm`, `--precision fp32`) and fast lexical `TfidfTextEncoder` (`--encoder tfidf` / `tfidf-300`).
2. **Issue Identification & Semantic Synthesis**: Tracks consensus centroids $\bar{z}(t)$ as they drift through semantic space, extracting the Center of Disagreement, faction topics, verbatim representative positions, and NNLS conclusion weights.
3. **Faction Formation, Effective Channels ($K^*$) & Spectral Leverage**: Measures non-redundant reasoning channels $K^*$, sub-dominant eigenmode loadings, directed lead-lag vocabulary transfer $L_{ij}$, and leave-one-out counterfactual quadrants (*Principled Holdouts* vs. *Keystone Stabilizers*).
4. **Two-Layer Geometric Relationships & Self-Calibrating Thresholds (Layer 1 Triad + Layer 2 Motion & Room Topology)**: Resolves the "Phantom Center" problem via multi-cluster local residuals (`Outlier`, `Contrarian 180°`, `Orthogonal 90°`, `Consensus`), then layers 15 non-mutually-exclusive Layer 2 descriptors (`Converger/Diverger`, `Path-Length Anchor`, `Orbiter`/`Spiral`, `Satellite`, `Convex Bridge`, `Wedge Splitter`, `Agenda Reframer`, `Moving Goalposts`, `Overton Shadow`, `Vortex`, `Pendulum`, `Broken Record`/`Umbrella`, `Procedural Facilitator`, plus room-level `Polytope`, `Shear`, and Koopman `Limit Cycle`). Defaults to **`--threshold-mode adaptive`** (within-trace round-shuffled null $Z_{\text{null}}$ + top-decile/MAD with empirical floor and per-speaker `score_percentiles`) so thresholds adapt to each deliberation's encoder dimension, group size $N$, and horizon $T$, while retaining **`--threshold-mode fixed`** for exact static-threshold replication. All 15 primitives gate on observed speech to prevent silent-speaker carry-forward contamination.
5. **Finite-Sample Conformal Koopman Certification (`arXiv:2610.28285`)**: Calibrates the empirical envelope prefactor $q_{1-\delta}$ via Split CP (`--calibration-dir`) or explicitly labeled single-trace empirical sub-trajectories, certifying simultaneous deadline curves $\widehat{T}_{\text{CK}}(\varepsilon)$ (Corollary 1) and sweeping RFF width $D$ to guard against $\kappa(W)$-driven spurious modes (§IV-4).
6. **Deliberation Integrity & Evidence Saturation (`arXiv:2612.03780`, `2605.15343`, `2606.00820`)**: Tracks dimension-adaptive evidence novelty decay & Evidence Collapse Point (ECP), separates Evidence Shifts from Echo Assimilation, fits Belief Engine log-odds Uptake–Anchoring `(u, a)` profiles, and computes cross-session Theorem 2 conformal decision robustness margins.
7. **First-Class Calibration & Real-Corpus Replication (`04 · Calibrate`, `05 · Replicate & Lineage`, & `klens.calibration`)**: Run multi-backbone corpus calibration with inline **C4 Plate SVG** inspection directly in **`04 · Calibrate`** and single-paper or full 14-paper `.replication.json` receipts in **`05 · Replicate & Lineage`** (with `klens calibrate <dir> --backbones minilm bge-base` and `klens replicate all` as CLI equivalents). Powered by the native `klens.calibration` package for strict 3-way applicability separation (`computed_active` / `not_applicable` / `sparse_zero`), Tier-1 vs. Tier-2/3 descriptor invariance tracking, LOTO global-centered causal placebos, and cross-trace agenda provenance—alongside reproducible batch benchmark harnesses ([`scripts/run_full_corpus_benchmark.py`](scripts/run_full_corpus_benchmark.py), [`scripts/run_philosophical_benchmark.py`](scripts/run_philosophical_benchmark.py), [`scripts/benchmarks/`](scripts/benchmarks/), [`scripts/replicate_real_app.py`](scripts/replicate_real_app.py), [`scripts/replicate_hybrid_upgrade.py`](scripts/replicate_hybrid_upgrade.py), [`scripts/calibrate_geometry_consistency.py`](scripts/calibrate_geometry_consistency.py)).


## Visualizations & Representation Catalog

All 5 interactive Workbench surfaces (`3D Journey`, `2D Folio`, `Lens Plate (27)`, `Observatory`, `Monograph`) and all 27 analytical lenses—along with their mathematical invariants, perceptual justifications, visual channel mappings, blind spots, and figure walkthroughs—are documented in [**docs/VISUALIZATION_GUIDE.md**](docs/VISUALIZATION_GUIDE.md) and served live inside `klens ui` (`GET /api/v1/catalog`). Design-system specifications live in [**docs/design-system/**](docs/design-system/WORKBENCH_SPEC.md) and [**docs/DESIGN_SYSTEM_ARCHIVAL_OBSERVATORY.md**](docs/DESIGN_SYSTEM_ARCHIVAL_OBSERVATORY.md).

---

## Human-Understandable Semantic Topic Synthesis

While Koopman operators track the continuous-time geometry of belief vectors in observable space, human facilitators and decision-makers require plain-English semantic clarity. KLens automatically decodes abstract state manifolds into four interpretable semantic layers:

1. **Center of Disagreement (Principal Contention Axis)**: Identifies the core ideological trade-off dividing the debate (via SVD on the centered disagreement matrix $\Delta(T) = U \Sigma V^T$).
2. **Faction Topics & Content of Positions**: Formulates the human-understandable concept each faction represents, accompanied by the verbatim representative statement spoken by its members.
3. **Consensus Centroid Concept & Statement**: Translates the moving consensus landmark $\bar{z}(t)$ into an authentic, readable resolution statement extracted from the discussion.
4. **Rogue Dissent Stance & Objection**: Identifies the exact contrarian stance and verbatim dissent statement anchoring consensus progress.

### Live Benchmark Outputs

#### 1. Real Multi-Agent LLM Debate Benchmark (`samples/real_llm_debate_bitcoin.json`)
Three expert LLM personas debate over 7 rounds whether Bitcoin is strictly digital vs. grounded in physical hardware wallets (`Multi-Agent-LLMs/DEBATE`):

```
=== Deliberation Semantic Synthesis ===
• Effective Reasoning Channels (K*): 1.29 -> 1.28 (2 channels identified)
• Operator Validation: Walk-Forward err=0.749, conf=0.47 | Orthogonal MAD Z=3.13 (significant)
• Peak / Terminal Spectrum: R7 |λ2|=0.9582, T_cert=71 rounds | Triad Contrarian: Digital Wallet Specialist
• Center of Disagreement: Hardware Wallets vs. Bitcoin S Digital
  "The primary debate axis centers on the trade-off between hardware wallets and bitcoin s digital."
• Consensus Centroid Concept: Access Bitcoin & Cryptocurrency Expert
  "**Interpretation of the Question**: The Cryptocurrency Expert's point that the question's meaning hinges on whether it refers to the physicality of bitcoin itself or includes the means to access it, is crucial, but it should not override the fundamental nature of bitcoin as digital."

--- Faction Topics & Positions ---
• Faction 1 [Synthesizing Compromiser | 51% Conclusion Weight | sin(θ)=0.56] (2 members): Nature of Bitcoin
  Position: "The Digital Wallet Specialist's emphasis on physical devices for access is noted, but I believe the fundamental nature of bitcoin as digital, as emphasized by the Cryptocurrency Expert and myself, takes precedence."

--- Orthogonal / Dissent Position (Digital Wallet Specialist) [Conceding Coalition | 49% Conclusion Weight | sin(θ)=0.56] ---
• Stance: Hardware Wallets
  Position: "The Cryptocurrency Expert's point about indirect representation via physical devices like hardware wallets is crucial."
```

#### 2. Executive Boardroom Infrastructure Fixture (`samples/boardroom_deadlock_polarization.jsonl`) *(Synthetic Fixture)*
Eight C-suite leaders debate public cloud migration vs. on-prem hardware (`|λ2| = 0.7872`, `T_cert = 13`, `K* = 5.79 -> 5.72`, `MAD Z = 8.63` significant on `Head_DevOps`):

```
=== Deliberation Semantic Synthesis ===
• Center of Disagreement: Cloud Services vs. Hybrid Implementation
  "The primary debate axis centers on the trade-off between cloud services and hybrid implementation."
• Consensus Centroid Concept: Hybrid Implementation & Hybrid Cloud
  "Security boundary approved for hybrid implementation."
• Orthogonal / Dissent Position (Head_DevOps) [Unreconciled Dissent | 11% Conclusion Weight | sin(θ)=0.95]: Unify Deployment
  Position: "Infrastructure automation scripts staged for hybrid deployment."
```

#### 3. US Supreme Court Oral Argument (`samples/scotus_bruen_oral_argument.json`) *(Primary Verbatim Proceeding)*
370 verbatim human turns across 12 speakers (9 Supreme Court Justices and 3 Advocates in *NYSRA v. Bruen*). With silent-speaker carry-forward and anchored RFF lifting, spectral friction rises smoothly from Round 2 (`|λ2| = 0.1872`) across advocate questioning (`R4: 0.8502`, `R5: 0.8519`) to terminal `|λ2| = 0.8828` (`T_cert = 25` rounds, `K* = 3.25 -> 4.65`, `conf = 0.40`):

```
=== Deliberation Semantic Synthesis ===
• Effective Reasoning Channels (K*): 3.25 -> 4.65 (10 channels identified)
• Operator Validation: Walk-Forward err=0.923, conf=0.40 | Orthogonal MAD Z=0.95 (nominal)
• Top Sub-Dominant Mode Loadings: Clarence Thomas (0.163), John G. Roberts, Jr. (0.145), Stephen G. Breyer (0.140)
• Center of Disagreement: Second Amendment vs. Other States
  "The primary debate axis centers on the trade-off between second amendment and other states."
• Consensus Centroid Statement:
  "As to the general question about Heller, we agree completely that the Court ought to apply the method from Heller, which we, like I think all the parties, take to be look to the text, history, and tradition of the Second Amendment right..."
• Orthogonal / Dissent Position (Clarence Thomas) [Unreconciled Dissent | 5% Conclusion Weight | sin(θ)=0.96 | Triad: Contrarian]: Which States
  Position: "How do we determine which states we should look to?"
```

#### 4. Federal Reserve FOMC Monetary Policy Meeting (`samples/fomc_monetary_policy_aug2011.json`) *(Primary Verbatim Proceeding)*
258 verbatim turns across 25 Federal Reserve policymakers debating explicit calendar-date forward guidance ("mid-2013"). Spectral friction escalates to `|λ2| = 0.9454` (`T_cert = 54` rounds, `K* = 4.56 -> 5.85`, `conf = 0.43`), isolating Governor `Duke` (`MAD Z = 3.96`, significant) on the orthogonal residual metric while the 3-way Geometric Triad directly classifies **Narayana Kocherlakota** and **Charles Plosser** (two of the three historic "No" dissenters) as `Contrarian`, and ranks **Richard Fisher** (the third historic dissenter) #2 in sub-dominant eigenmode loading (`0.0745`):

```
=== Deliberation Semantic Synthesis ===
• Effective Reasoning Channels (K*): 4.56 -> 5.85 (17 channels identified)
• Operator Validation: Walk-Forward err=0.852, conf=0.43 | Orthogonal MAD Z=3.96 (significant)
• Top Sub-Dominant Mode Loadings: Bullard (0.076), Fisher (0.075), Sack (0.075)
• Triad Roles: Orthogonal=[Luecke, Reifschneider] | Contrarian=[Kocherlakota, Plosser]
• Center of Disagreement: Language From Alternative vs. I Think
• Consensus Centroid Statement:
  "If you’re going to take three dissents, then I think we should go to the language of alternative A and take out paragraph 4..."
• Orthogonal Position (Duke) [Conceding Coalition | 8% Conclusion Weight | sin(θ)=0.74]: Take More Time
```

#### 5. FDA Advisory Committee Risk Deliberation (`samples/fda_aducanumab_adcom.json`) *(Primary Verbatim Proceeding)*
335 verbatim turns across 17 clinical voting members, biostatisticians, and agency leadership evaluating conflicting Phase 3 trials for Aducanumab. Spectral radius climbs across rounds (`R2: 0.4529 -> R3: 0.6774 -> R4: 0.8613 -> R5: 0.8933`, `T_cert = 27` rounds, `K* = 4.89 -> 4.59`), persistently isolating Acting Designated Federal Officer **Dr. LaToya Bonner** (`ORTHOGONAL_PERSISTENCE` R4–R5, `Unreconciled Dissent | 4%`, `sin(θ)=0.96`, #1 sub-dominant mode loading `0.109`):

```
=== Deliberation Semantic Synthesis ===
• Effective Reasoning Channels (K*): 4.89 -> 4.59 (10 channels identified)
• Operator Validation: Walk-Forward err=0.872, conf=0.42 | Orthogonal MAD Z=1.79 (nominal)
• Triad Roles: Orthogonal=[Bonner, Smirnakis] | Contrarian=[Dunn] | Outlier=[Haeberlein, Kryscio]
• Center of Disagreement: I Voted vs. I Just Want
• Consensus Centroid Concept: Study 301 & I Think
• Orthogonal Position (Bonner) [Unreconciled Dissent | 4% Conclusion Weight | sin(θ)=0.96]: Vote Results
  Position: "We will now move voting numbers to the voting breakout room to vote only." [Procedural facilitator]
```

#### 6. Delaware Court of Chancery M&A Deliberation Case Study (`samples/delaware_merger_deliberation.json`) *(Curated / Reconstructed)*
56 structured turns across 14 directors, executives, legal counsel, and financial advisors (`|λ2| = 0.8656`, `T_cert = 21` rounds, `K* = 4.02 -> 7.02`, `MAD Z = 2.53` significant on `David Rosenblatt`, `Triad Outlier: Vijaya Gadde`):

```
=== Deliberation Semantic Synthesis ===
• Effective Reasoning Channels (K*): 4.02 -> 7.02 (10 channels identified)
• Operator Validation: Walk-Forward err=0.944, conf=0.39 | Orthogonal MAD Z=2.53 (significant)
• Center of Disagreement: Delaware Law vs. Twitter for 54
• Consensus Centroid Concept: Delaware Law & Law and Delaware
  "This resolution represents an extraordinary vindication of independent corporate governance and fiduciary duty under Delaware law."
• Orthogonal Position (David Rosenblatt) [Unreconciled Dissent | 9% Conclusion Weight | sin(θ)=0.90]: Public Markets
  Position: "The transaction secures full liquidity for our shareholders at a premium that cannot be replicated in public markets..."
```

#### 7. California Public Utilities Commission Rate Proceeding Case Study (`samples/puc_infrastructure_hearing.json`) *(Curated / Reconstructed)*
45 structured turns across 14 commissioners, judges, ratepayer advocates, utilities, and solar coalitions evaluating NEM 3.0 (`|λ2| = 0.8720`, `T_cert = 22` rounds, `K* = 4.09 -> 5.98`, `MAD Z = 2.21` significant on presiding Administrative Law Judge `ALJ Kelly Hymes`, `Triad Contrarian: Brad Heavner`):

```
=== Deliberation Semantic Synthesis ===
• Effective Reasoning Channels (K*): 4.09 -> 5.98 (13 channels identified)
• Operator Validation: Walk-Forward err=0.844, conf=0.43 | Orthogonal MAD Z=2.21 (significant)
• Center of Disagreement: Clean Energy vs. Battery Storage
• Consensus Centroid Concept: Clean Energy & Battery Storage
• Orthogonal Position (ALJ Kelly Hymes) [Inactive Panelist | 0% Conclusion Weight | sin(θ)=0.00]: Nine Years
```

#### 8. New York City Council Stated Meeting Case Study (`samples/city_council_policy_meeting.json`) *(Curated / Reconstructed)*
48 structured turns across 14 council leaders and borough delegates debating the "City of Yes for Housing Opportunity" zoning amendment (`|λ2| = 0.8928`, `T_cert = 27` rounds, `K* = 4.47 -> 5.25`, `MAD Z = 2.86` significant on `Vickie Paladino`, `Top Mode Loading: Speaker Adrienne Adams 0.135`):

```
=== Deliberation Semantic Synthesis ===
• Effective Reasoning Channels (K*): 4.47 -> 5.25 (10 channels identified)
• Operator Validation: Walk-Forward err=0.898, conf=0.41 | Orthogonal MAD Z=2.86 (significant)
• Triad Roles: Orthogonal=[Vickie Paladino] | Contrarian=[Dan Garodnick, Justin Brannan, Speaker Adrienne Adams] | Outlier=[Alexa Avilés, Tiffany Cabán]
• Center of Disagreement: Vote Aye vs. Housing Infrastructure
• Consensus Centroid Concept: Vote Aye & I Vote ("I vote aye.")
• Orthogonal Position (Vickie Paladino) [Unreconciled Dissent | 8% Conclusion Weight | sin(θ)=0.89]: Queens Community
  Position: "This plan destroys our suburban neighborhoods and ignores the unanimous rejection of our Queens community boards..."
```

#### 9. Historic Public Debate Case Studies (1858–1992) *(Curated / Reconstructed Short Excerpts)*
Seven curated historical debate case studies (`samples/debate_*.json`; for full-length verbatim transcripts see Section 10 below) evaluate multi-party persuasion, constitutional framing, ideological deadlock, and orthogonal dissent across 134 years of public discourse:

| Historical Debate | Sample File | Agents / Rounds | Peak Friction ($\lambda_2, T_{\text{cert}}$) | Final ($\lambda_2, T_{\text{cert}}$) | $K^*$ ($K^*_0 \to K^*_T$) | Orthogonal Agent & Synthesis Highlight |
| :--- | :--- | :---: | :--- | :--- | :---: | :--- |
| **Lincoln–Douglas (Freeport, 1858)** | [`debate_lincoln_douglas_1858.json`](samples/debate_lincoln_douglas_1858.json) | 3 / 5 | R3: `0.9179`, `35` | `0.8861`, `25` | `2.51 -> 2.35` | `Thomas J. Turner` (`MAD Z=2.58` sig, `ORTHOGONAL_PERSISTENCE` R4–R5); Triad Contrarian: `Stephen A. Douglas` |
| **Kennedy–Nixon I (Chicago, 1960)** | [`debate_kennedy_nixon_1960.json`](samples/debate_kennedy_nixon_1960.json) | 6 / 5 | R5: `0.9344`, `45` | `0.9344`, `45` | `2.14 -> 3.67` | `Stuart Novins` (`MAD Z=1.50` nominal, `Inactive Panelist` in R5); `Howard K. Smith` `Primary Attractor (38%)` |
| **Scopes / Darrow–Bryan (1925)** | [`debate_darrow_bryan_scopes_1925.json`](samples/debate_darrow_bryan_scopes_1925.json) | 5 / 5 | R5: `0.8366`, `17` | `0.8366`, `17` | `3.04 -> 4.61` | `Judge John T. Raulston` (`Primary Attractor | 23%`); Triad Contrarian: `Clarence Darrow`; *Earth Believes Literal vs. Scientific Witnesses* |
| **Baldwin–Buckley (Cambridge, 1965)** | [`debate_baldwin_buckley_1965.json`](samples/debate_baldwin_buckley_1965.json) | 5 / 5 | R2: `1.0000`, `999` | `0.7796`, `13` | `1.95 -> 3.96` | `Mr. Burford` (`Primary Attractor | 21%`, `ORTHOGONAL_PERSISTENCE` R5); Triad Contrarian: `William F. Buckley Jr.` |
| **Buckley–Vidal (ABC / Chicago, 1968)** | [`debate_buckley_vidal_1968.json`](samples/debate_buckley_vidal_1968.json) | 3 / 4 | R4: `0.8087`, `15` | `0.8087`, `15` | `2.59 -> 2.78` | `William F. Buckley Jr.` (`Unreconciled Dissent | 34%`, `ORTHOGONAL_PERSISTENCE` R4); Triad Contrarian: `Gore Vidal` |
| **Chomsky–Foucault (Eindhoven, 1971)** | [`debate_chomsky_foucault_1971.json`](samples/debate_chomsky_foucault_1971.json) | 3 / 5 | R4: `0.9369`, `46` | `0.8673`, `22` | `1.84 -> 2.55` | Alternating orthogonals (`Chomsky`/`Foucault`); Triad Contrarian: `Noam Chomsky` (`#1 mode loading 0.374`) |
| **Bush–Clinton–Perot (St. Louis, 1992)** | [`debate_bush_clinton_perot_1992.json`](samples/debate_bush_clinton_perot_1992.json) | 7 / 5 | R5: `1.0258`, `999` | `1.0258`, `999` | `3.15 -> 5.58` | **`Ross Perot`** (`Unreconciled Dissent | 21%`, `sin(θ)=1.00`, `#1 mode loading 0.209`, Triad Contrarian); 3 silent R5 panelists `Inactive Panelist` |

> **Detailed Guide**: For turn-by-turn logs, all telemetry dashboards, provenance labels, and methodology, see [docs/HUMAN_DELIBERATION_BENCHMARKS.md](docs/HUMAN_DELIBERATION_BENCHMARKS.md).

#### 10. Extended Primary Verbatim Proceedings & Long Multi-LLM Deliberations
To evaluate longer Koopman trajectories ($R = 7\text{–}10$ rounds) on **Primary Verbatim Proceedings** and real multi-LLM games/negotiations, `scripts/ingest_real_corpora.py` curates 9 full-length datasets:

| Category | Sample File | Agents / Rounds / Turns | Final ($\lambda_2, T_{\text{cert}}$) | $K^*$ ($K^*_0 \to K^*_T$) | Spectral & Behavioral Highlight |
| :--- | :--- | :---: | :--- | :---: | :--- |
| **Primary Verbatim** | [`scotus_trump_v_us_2024.json`](samples/scotus_trump_v_us_2024.json) | 11 / 10 / 517 | `0.9614`, `77` | `2.84 -> 3.99` | Oyez *Trump v. United States* (2024); `conf=0.46`, isolates `John G. Roberts, Jr.` (`Unreconciled Dissent`, `sin(θ)=0.97`) on *Particular Case vs. Absolute Immunity*; `#1 mode loading: Neil Gorsuch` |
| **Primary Verbatim** | [`fomc_emergency_covid_mar2020.json`](samples/fomc_emergency_covid_mar2020.json) | 21 / 8 / 139 | `0.9728`, `109` | `4.04 -> 3.58` | March 15, 2020 emergency zero-rate FOMC transcript (`--hierarchical K=8`); `conf=0.53`, `MAD Z=2.51` (sig), isolates `Chair Powell` across R2–R8 |
| **Primary Verbatim** | [`senate_ai_oversight_hearing_2023.json`](samples/senate_ai_oversight_hearing_2023.json) | 10 / 8 / 107 | `0.9795`, `145` | `1.46 -> 4.16` | GovInfo *AI Risks & Opportunities* hearing (`CHRG-118shrg52483`); `conf=0.46`, isolates `Senator Johnson` (`#1 mode loading 0.346`, Triad Outlier) |
| **Primary Verbatim** | [`debate_kennedy_nixon_1960_full.json`](samples/debate_kennedy_nixon_1960_full.json) | 7 / 8 / 63 | `0.8337`, `17` | `2.90 -> 4.99` | Full American Presidency Project verbatim First Debate (Chicago, 1960); `Peak R7: 0.9714/104 -> Final 0.8337/17`, `Stuart Novins` persistent outlier |
| **Primary Verbatim** | [`debate_bush_clinton_perot_1992_full.json`](samples/debate_bush_clinton_perot_1992_full.json) | 7 / 10 / 137 | `0.9597`, `73` | `2.84 -> 3.96` | Full 1992 St. Louis Debate verbatim transcript; isolates **`Ross Perot`** (`sin(θ)=0.77`, `#2 mode loading 0.204`), `conf=0.41` |
| **Multi-LLM (Long)** | [`real_llm_werewolf_gpt5_vs_gemini.json`](samples/real_llm_werewolf_gpt5_vs_gemini.json) | 6 / 7 / 33 | `0.9614`, `77` | `1.85 -> 2.38` | `gpt-5` villagers vs. `gemini-2.5-pro` wolves; isolates Wolf #1 (`Katia`), Triad Contrarians: `Alice` & `Katia` (both actual wolves!) |
| **Multi-LLM (Long)** | [`real_llm_werewolf_wolves_win.json`](samples/real_llm_werewolf_wolves_win.json) | 5 / 7 / 29 | `0.9536`, `64` | `1.96 -> 3.16` | `gemini-2.5-flash` villagers vs. `gemini-2.5-pro` wolves; isolates Wolf `Oscar` (also Triad Contrarian) as deceptive wolf coalition wins |
| **Multi-LLM (Long)** | [`real_llm_negotiation_gpt4_coop.json`](samples/real_llm_negotiation_gpt4_coop.json) | 7 / 10 / 30 | `0.9740`, `114` | `1.18 -> 2.47` | Cooperative 7-agent GPT-4 Harbour Sport Park negotiation across 10 chronological windows (`conf=0.46`) |
| **Multi-LLM (Long)** | [`real_llm_negotiation_targeted_adv.json`](samples/real_llm_negotiation_targeted_adv.json) | 6 / 9 / 26 | `0.7990`, `14` | `2.58 -> 1.91` | Targeted-adversary GPT-4o-mini negotiation; isolates adversarial **`Environmental League`** across all 8 spectral rounds (R2–R9, `MAD Z=7.47` sig, `#1 mode loading 0.310`, Triad Orthogonal) |

---

### Empirical Findings: Human vs. Multi-Agent Deliberation Dynamics

By applying Koopman operator spectral analysis, silent-speaker carry-forward, and SVD disagreement decomposition across **Primary Verbatim Proceedings**, real-world multi-agent LLM debates ([`Multi-Agent-LLMs/DEBATE`](https://huggingface.co/datasets/Multi-Agent-LLMs/DEBATE)), and synthetic scenario fixtures, KLens exposes four empirical distinctions:

| Deliberation Dimension | Real Multi-Agent LLM Swarms | Primary Verbatim Human Proceedings | Synthetic Fixtures |
| :--- | :--- | :--- | :--- |
| **Faction Topologies** | **Micro-Coalition (1–4 Factions)**<br>Collapses into 1–3 consensus blocs with isolated holdout; low $K^*$ (`1.28–3.16`). | **High-Dimensional Dispersion (6–17 Factions)**<br>Sustains $K^* \approx 3.58\text{–}5.85$ across multi-stakeholder institutional panels. | **Isotropic / Single-Node**<br>Scripted single-member clusters until synchronous collapse. |
| **Spectral Dynamics** | **Gradual Crystallization & Moderate Walk-Forward Fit**<br>Opens contractive on bias-free R2 quotient (`0.04–0.70`), rising to `0.80–0.97` (`conf = 0.38–0.47`). | **Sustained High-Horizon Friction**<br>Opens low on R2 1-step quotient (`0.01–0.89`), climbing to `0.83–0.98` over multi-round cross-examination (`conf = 0.40–0.53`). | **Step-Function Transition**<br>Sharp contraction (`0.79`) once scripted compromise round arrives. |
| **Outlier Mechanics** | **Persistent Substantive Holdouts**<br>Isolates adversarial or contrarian personas (`Environmental League` `MAD Z=7.47`, `Digital Wallet Specialist` `Z=3.13`, Werewolf wolves). | **Procedural Facilitators + Triad Contrarians**<br>Isolates procedural chairs (`Bonner`, `Chair Powell`, `Roberts`) while Triad Contrarian flags substantive dissenters (`Kocherlakota`, `Plosser`, `Thomas`). | **Scripted Rule Repetition**<br>Flags explicitly prompted contrarian agents (`Head_DevOps` `Z=8.63`). |
| **Linguistic Geometry** | **Expository & Explicit Alignment**<br>65%–75% explicit tags (`[AGREE]`/`[DISAGREE]`); cohesive length (CV 0.50–0.87); 0%–17% questions. | **Heavy-Tailed & Inquisitive**<br>0% explicit tags; heavy-tailed turns (`CV = 1.07–2.22`); 30%–40% questions; 24%–56% empty round slots (handled via carry-forward). | **Uniform & Round-Robin**<br>Strict uniform sentences (`CV < 0.30`); 0% questions; 1 turn per agent per round. |

### Detailed Observations

#### 1. Faction Topologies & Clustering Dynamics: Hyper-Fragmentation vs. Micro-Coalition
* Real LLM swarms display a strong normative pull toward shared vocabulary and framing, compressing $K^*$ to `1.28–2.47` within 2–4 rounds.
* Verbatim human institutions maintain higher-dimensional ideological dispersion: in FOMC 2011, active factions expand from 10 to 16 (`K* = 4.56 -> 5.85`) as policymakers introduce distinct economic forecasts and statutory caveats.

#### 2. Spectral Contraction & Walk-Forward Calibration
* Because Round 2 ($S = 1$) uses the bias-free 1-step Rayleigh quotient $|\langle \Delta_1, \Delta_0 \rangle| / (\|\Delta_0\|^2 + \rho)$ rather than a rank-1 bias-contaminated matrix, neither random noise nor genuine debates suffer spurious Round-2 deadlock alarms.
* Across $R = 5\text{–}10$ rounds, both human and LLM natural-language traces exhibit moderate 1-step linear predictability (`koopman_fit_confidence = 0.38–0.53`), underscoring why $T_{\text{cert}}$ should always be read as an empirical contraction timescale conditioned on `koopman_fit_confidence`.

#### 3. Outlier Mechanics: Substantive Holdouts vs. The "Moderator Effect"
* In real LLM traces, the `PERSISTENT_ROGUE` detector cleanly isolates the genuine holdout (e.g., `Entomologist`, `Cryptocurrency Expert`, `Computer Science Theorist`, `Local Resident`) across 5+ consecutive rounds.
* In human proceedings, procedural turn-taking (*"Justice Thomas?"*, *"Thank you, counsel"*) produces short, low-TF-IDF vectors that distance moderators (Chief Justice Roberts, Chairman Bernanke) from substantive centroids, creating the "moderator effect".

#### 4. Linguistic Geometry & Stance Markers
* Real LLMs rely heavily on overt stance declarations (`[AGREE]`/`[DISAGREE]` in 65%–75% of turns) and consistent paragraph-length arguments (CV = 0.50–0.87).
* Humans communicate through rhetorical implication, heavy questioning (30%–40%), extreme turn-length disparity (CV = 1.65–2.21), and selective entry (30%–42% empty speaker slots per round).

---

## Mathematical Foundations

### 1. State Formulation & Centering
For $N$ agents across rounds $t \in \{1, \dots, T\}$, each agent $i$ emits state $z_i(t) \in \mathbb{R}^d$ (via TF-IDF or dense embeddings).
- **Consensus Centroid**: $\bar{z}(t) = \frac{1}{N} \sum_{i=1}^N z_i(t) \in \mathbb{R}^d$
- **Disagreement State**: $\Delta_i(t) = z_i(t) - \bar{z}(t)$
- **Flattened Disagreement Vector**: $\Delta(t) = [\Delta_1(t), \dots, \Delta_N(t)] \in \mathbb{R}^{Nd}$

### 2. Koopman Operator & Anchored Random Fourier Features
The Koopman operator $\mathcal{K}$ advances observables linearly: $\mathcal{K} g(\Delta(t)) = g(\Delta(t+1))$.
To capture non-linear dynamics without constant-bias domination, states are lifted via consensus-anchored Rahimi–Recht Random Fourier Features:
$$\Psi(\Delta) = \begin{bmatrix} 1 & \Delta & \sqrt{\frac{2}{D}}\!\left(\cos(\Delta W_f + b_f) - \cos(b_f)\right) \end{bmatrix}$$
where $W_f \sim \mathcal{N}\!\left(0, (\gamma / \sigma_\Delta)^2\right)$ with $\gamma = 0.5$, data-driven RMS scale $\sigma_\Delta = \max\!\left(10^{-6}, \sqrt{\frac{1}{T}\sum_t \|\Delta(t)\|_2^2}\right)$, and $b_f \sim \mathcal{U}(0, 2\pi)$. Anchoring by $-\cos(b_f)$ guarantees $\Psi(0) = [1, \mathbf{0}, \mathbf{0}]$ so the static bias lives purely in column 0.

### 3. Finite-Dimensional Approximation via Ridge Regression ($S \ge 2$) & 1-Step Quotient ($S = 1$)
For $T = 2$ ($S = 1$ transition), a 1-snapshot lifted matrix has rank 1 and cannot separate a constant bias mode from a sub-dominant contraction mode; KLens therefore computes the bias-free 1-step Rayleigh quotient on the centered disagreement state:
$$|\lambda_2^{(S=1)}| = \frac{|\langle \Delta(1), \Delta(0) \rangle|}{\|\Delta(0)\|_2^2 + \rho}$$
For $T \ge 3$ ($S \ge 2$ transitions), given snapshot pairs $\Psi_t = \Psi(\Delta(t))$ and $\Psi_t^+ = \Psi(\Delta(t+1))$:
$$G = \Psi^T \Psi + \rho I, \quad A = \Psi^T \Psi^+, \quad \hat{K} = G^{-1} A$$
(or its algebraically identical Snapshot Dual form $G_{\text{dual}} = \Psi \Psi^T + \rho I$, $K_{\text{dual}} = G_{\text{dual}}^{-1} (\Psi^+ \Psi^T)$ when $S < P$).

### 4. Sub-Dominant Eigenvalue & Empirical Contraction Timescale ($T_{\text{cert}}$)
From the $S$ non-zero eigenvalues of $\hat{K}$, KLens removes at most one trivial bias mode closest to $1 + 0j$ within tolerance $|\mu - 1| \le 1 - \text{unit\_filter}$ (default $0.015$, i.e. `unit_filter = 0.985`) when $S \ge 2$, and extracts the largest-magnitude remaining eigenvalue $\lambda_2$.
For convergence tolerance $\epsilon > 0$ (default $\epsilon = 0.05$), KLens computes the **empirical Koopman contraction timescale**:
$$T_{\text{cert}} = \left\lceil \frac{\ln(1/\epsilon)}{-\ln|\lambda_2|} \right\rceil$$
> **Calibration Caveat**: Under exact linear contraction $\|\Delta(t)\| \le C |\lambda_2|^t$, $T_{\text{cert}}$ tracks the exponential decay horizon. In finite-horizon natural-language debates ($S \ll P$ with non-normal eigenmodes), $T_{\text{cert}}$ is an **empirical contraction timescale conditioned on walk-forward fit confidence** (`koopman_fit_confidence = exp(-mean_rel_err)`), not an unconditional formal upper bound. Always interpret $T_{\text{cert}}$ alongside `koopman_walk_forward_error` and `koopman_fit_confidence`.

### 5. Multi-Cluster Local Residuals & Orthogonal Agent Detection
To eliminate the **Phantom Center Problem** where a single global mean $\bar{z}$ mischaracterizes multi-faction debates, KLens evaluates local residuals against emergent cluster centroids $C_k(t)$:
$$d_i^{\text{local}}(t) = \min_k \|\mathbf{z}_i(t) - \mathbf{C}_k(t)\|$$

KLens classifies participants into the **Geometric Triad**:
- **Outlier**: Raw Euclidean distance from the aggregate center $d_i = \|z_i - \bar{z}\|$.
- **Contrarian**: 180° collinear opposition along the primary dispute axis $\cos \angle(z_i - \bar{z}, v_{\text{dispute}}) \approx -1$.
- **Orthogonal**: Transverse 90° decoupled trajectory with high multi-cluster residual $d_i^{\text{local}} > \tau$ and decoupled velocity $\langle \dot{z}_i, v_{\text{drift}} \rangle \approx 0$.

Collective reasoning is classified across the **5 Topological States**:
1. **Convergence (Contraction)**: $|\lambda_2| < 0.85$, clusters collapse toward consensus attractor.
2. **Factionalization (Bifurcation)**: Multiple cohesive, distinct cluster basins emerge ($K \ge 2$).
3. **Dissent (Persistent Isolation)**: Orthogonal or contrarian agents remaining outside dominant clusters.
4. **Migration (Ideological Defection)**: Agents actively shifting cluster assignment across rounds ($c_i(t) \ne c_i(t-1)$).
5. **Dissolution (Entropy / Fracture)**: $|\lambda_2| \ge 1.0$, clusters disperse across the manifold.

### 6. Forward Agent Trajectory Prediction
Because the finite-dimensional Koopman operator $\hat{K}$ acts as a linear forward transition generator in the lifted observable space ($\Psi_{t+1} \approx \Psi_t \hat{K}$), KLens projects agent positions $k$ rounds ahead:
$$\hat{\Psi}(t+k) = \Psi(t) \hat{K}^k$$
Extracting the unlifted state indices $\hat{\Delta}(t+k) = \hat{\Psi}(t+k)[:, 1 : 1 + Nd]$ yields forward forecasting:
* **Projected Orthogonal Agent**: $\arg\max_i \|\hat{\Delta}_i(t+k)\|_2$, forecasting which participant will drift furthest into transverse disagreement in future rounds.
* **Projected Contraction Rate**: $\frac{\|\hat{\Delta}(t+k)\|}{\|\Delta(t)\|}$, predicting whether upcoming debate rounds will contract toward consensus ($< 1.0$) or expand into deadlock ($> 1.0$).

### 7. Semantic Topic Synthesis & Position Content Extraction
To bridge geometric dynamics with human reasoning, KLens extracts human-interpretable concepts, the principal center of disagreement, faction positions, and the consensus centroid:
* **Center of Disagreement (Principal Contention Axis)**: Singular Value Decomposition of the centered disagreement matrix $\Delta(T) = U \Sigma V^T$ yields the dominant singular vector $v_1 \in \mathbb{R}^d$. The positive and negative loadings isolate the opposing ideological poles:
  $$\text{Pole}_+ = \text{TopKeywords}(v_1^+), \quad \text{Pole}_- = \text{TopKeywords}(v_1^-)$$
  Synthesizing the primary conflict: e.g. *"Zero AI vs. Selective Judge Auditing"*.
* **Faction Topics & Positions**: For each cluster $F_k$, distinctive weighting $\delta_{F_k} = z_{F_k} - \bar{z}$ isolates characteristic themes. Verbatim position statements are extracted via recency-weighted projection:
  $$s^*_{F_k} = \arg\max_{s \in \text{Turns}(F_k)} \cos(v_s, z_{F_k}) \cdot \left(1 + 0.35 \frac{r_s}{T}\right)$$
* **Consensus Centroid Concept & Statement**: Verbatim consensus compromise representing the moving landmark $\bar{z}$:
  $$s^*_{\text{centroid}} = \arg\max_{s} \cos(v_s, \bar{z}) \cdot \left(1 + 0.35 \frac{r_s}{T}\right)$$

```
=== Deliberation Semantic Synthesis ===
• Center of Disagreement: Working Families vs. Washington Gridlock
  "The primary debate axis centers on the trade-off between working families and washington gridlock."
• Consensus Centroid Concept: Working Families & Economic Growth
  "Governor Clinton, President Bush, and Ross Perot will each summarize their vision for the nation's economy, debt, and future."

--- Faction Topics & Positions ---
• Faction 3 (George H.W. Bush): Post-cold War
  Position: "With lower interest rates, trade expansion, lower taxes, and spending discipline, America will lead the global economy and protect working families without big-government programs."

--- Orthogonal / Dissent Position (Ross Perot) ---
• Stance: Lobbyists and Washington
  Position: "If we do not confront the four-trillion-dollar debt, special-interest lobbyists, and Washington gridlock head-on, we leave our children a bankrupt nation instead of the American Dream."
```

### 8. Conformal Koopman Certification & §IV-4 Conditioning Guard (`arXiv:2610.28285`)
Because uncalibrated $C = 1$ envelopes under-cover real transcripts (`0%–24%` coverage) while worst-case eigenvector bounds $C = \kappa(W)$ over-inflate deadlines, `compute_conformal_koopman_certificate` (`src/klens/spectral.py`) calibrates the scalar prefactor via finite-sample Split Conformal Prediction:
$$s(\zeta) := \max_{k_0 \le k \le K_{\text{cal}}} \frac{d_k}{\hat{\rho}^k \, d_0}, \qquad q_{1-\delta} := s_{\left(\lceil(1-\delta)(n+1)\rceil\right)}, \qquad \widehat{T}_{\text{CK}}(\varepsilon) := \max\!\left(k_0,\; \left\lceil \frac{\log(\varepsilon / q_{1-\delta})}{\log \hat{\rho}} \right\rceil\right)$$
KLens explicitly separates exchangeable multi-trace **`split_cp`** (`--calibration-dir`) from single-trace non-exchangeable **`rolling_empirical`** calibration, sweeps RFF dictionary widths $D \in \{10, 25, 50, 100, 150, 200\}$ to flag $\kappa(W)$-driven spurious near-unit modes (§IV-4), and implements cross-session **Theorem 2** conformal decision robustness margins $\hat{\rho}_{\text{CP}}(z_0) = \max(\hat{\rho}_{\text{dec}}(z_0) - q_{1-\delta}^{\text{dec}}, 0)$.

### 9. Hybrid Semantic-Stance Encoding, Proposition Framing & Evidence-Integrity Auditing (`encoders.py`, `evidence.py`)
`HybridSemanticStanceEncoder` (`--encoder hybrid`, the **default** when ONNX dependencies and local weights are cached, falling back cleanly to `dense` or `tfidf` otherwise) pairs pure-CPU quantized ONNX `Xenova/all-MiniLM-L6-v2` (384-dim unit semantic embeddings) with `Xenova/nli-deberta-v3-xsmall` NLI stance scoring ($s_{\text{NLI}} = P(\text{entail}) - P(\text{contra}) \in [-1, 1]$, confidence $c = 1 - P(\text{neutral})$) scaled via per-trace RMS calibration ($r = 0.266$). Bag-of-words TF-IDF (`--encoder tfidf` / `tfidf-300`) provides a fast **lexical geometry** baseline (only `procedural_score`, `anchor_score`, and `effective_rank` survive crossing from 30-dim TF-IDF to semantic space), and cannot resolve propositional negation (*"I agree taxes are high"* vs. *"I disagree taxes are high"*). **Proposition-framing caveat:** passing an explicit `--proposition` chooses an asymmetric NLI frame (7/13 Layer 2 descriptors shift under contested polarity reversal); omitting `--proposition` defaults to symmetric Round-1 opposing anchors `(anc_pos, anc_neg)` (`0.5 * (s_pos - s_neg)`), which passes `12/13` against pure MiniLM dense embeddings and `10/13` against explicit `propA`. On top of these states, `analyze_deliberation_integrity` (`src/klens/evidence.py`) computes:
* **Dimension-Adaptive Evidence Novelty & ECP (`arXiv:2612.03780`)**: Tracks turn-level novelty relative to the cumulative evidence pool with an encoder-calibrated threshold $\tau_{\text{adapt}}$ to detect the Evidence Collapse Point (ECP).
* **Stance-Move Decomposition (`arXiv:2606.00820`)**: Partitions agent transitions into *Evidence Shifts*, *Echo Assimilation*, *Isolation/Dissent*, and *Anchored Holds*.
* **Belief Engine Log-Odds Profiling (`arXiv:2605.15343`)**: Fits each participant's Bayesian-inspired uptake and anchoring controls `(u, a)` in log-odds space.

### 10. Real-Corpus Replication & Layer 2 Calibration Scorecard
End-to-end benchmarks across authentic public human and LLM transcripts (full methodology and unvarnished failure analyses in [**docs/REPLICATION_BENCHMARK_REPORT.md**](docs/REPLICATION_BENCHMARK_REPORT.md) and [**docs/GEOMETRY_CONSISTENCY_AUDIT.md**](docs/GEOMETRY_CONSISTENCY_AUDIT.md)):

| Research Pillar / Benchmark | External Real Corpora | Headline Result (Real App End-to-End) |
| :--- | :--- | :--- |
| **P1. Koopman EDMD & Triad Dissent** | 272 transcripts (`Werewolf-bench`, `cmpatino` Negotiations, FOMC 2011, `DEBATE_LLM`, `MALLM`) | **100%** (30/30) negotiation saboteur Hit@1; **93.8%–97.1%** walk-forward win rate vs. naive persistence; **2/2** exact FOMC Contrarian dissenters (`d=30`). |
| **P2. Conformal Koopman Split CP** | `seantw/DEBATE_LLM` & `MALLM` (`n_cal=100, n_test=100` each, $\delta=0.10$) | **91.75%** pooled trajectory coverage vs. **7.0%** uncalibrated $C=1$, with **1.16×–1.56×** tighter deadlines than $\kappa(W)$. |
| **P3. Belief Engine Stance & Thm 2** | `seantw/DEBATE_LLM` (`n=307` held-out humans, 1–7 Likert GT) | With `--encoder hybrid`: **+0.567** pre / **+0.491** post Spearman ($p < 10^{-16}$, 5× over BoW), **RMSE 0.4249** beating No-Change (`0.4550`), **28.8%** non-zero cross-session Thm 2 margins. |
| **P4 & P5. DISSENT ECP & Conformity** | `Multi-Agent-LLMs/DEBATE` (`n=100–200` StrategyQA debates) | Under `--encoder hybrid`, adaptive ECP triggers on **78%** of debates (median R5), saving **18.4%** transcript volume at exact **81.0%** accuracy. *Epistemic limit documented*: unsupervised semantic saturation cannot tell *factually right* from *factually wrong* consensus without an external verifier. |
| **Layer 2 Geometry Calibration** | 5 real traces (`Lincoln-Douglas`, `FOMC`, `SCOTUS Bruen`, `Baldwin-Buckley`, `Boardroom`) | **12/13** active descriptors pass cross-encoder calibration between `MiniLM` dense and `hybrid(proposition=None)` ($\bar{\rho} = 0.542\text{–}0.995$), **10/13** pass `auto` vs. `propA` (`bridge_score` 5/5), **6/13** pass polarity-flipped `propA` vs. `propB` (`bridge_score` 4/5), and **3/13** survive lexical 30-dim TF-IDF (`procedural_score`, `anchor_score`, `effective_rank`). Self-calibrating `threshold_mode="adaptive"` recovers historically legible `Anchor` (`3/53`: Lincoln, Sotomayor, Heycock) and `Convex Bridge` (`4/53`: Williams, Breyer) tags where static `fixed` cutoffs stayed at `0/53`. |
| **Philosophical Discourse Stress Test** ([report](docs/PHILOSOPHICAL_DISCOURSE_BENCHMARK_REPORT.md)) | 286 traces (`208` primary + `78` paired variants across Plato, Aquinas, Talmud Bavli, Chinese Classics, Descartes, Leibniz-Clarke, Hume; `T=4..70`) | Multi-speaker `pA vs pB` confirms **`7/7`** Tier-1 PASS on both MiniLM (`+0.89`) and BGE-base (`+0.88`), `10/13` on long traces (`T>=15`), and **0/2,288** `bridge_score` leaks (`44.0%` applicability on $N \ge 4$). *Honest negatives documented*: (1) changing human translator perturbs speaker rankings (`1/7`, `+0.388`) far more than changing embedding backbone (`7/7`, `+0.853`), even under matched `K`-bin alignment, though macro trajectory scalars (`centroid_path_length r=+0.93`) hold; (2) uncensored `L1..L8` LOTO echoes decay cleanly and beat cross-trace placebos (`p < 0.001`) yet are strictly time-symmetric (`fwd - rev ≈ 0.000`), identifying reversible local topic autocorrelation rather than unidirectional Hawkes excitation. |
| **Q7 Directionality Positive Control & Two-Axis Contract** ([report](docs/ROSETTA_AND_CALIBRATION_REPORT.md)) | 21-cell semi-synthetic sweep (`M=30/cell`, `N=5`, `T∈{15,30,60}`, `α∈[0,0.60]`) on 48-dim philosophical manifold | `0%` false positives on reversible AR(1) walks (`α=0`); **`MDE ≤ 0.05` (`p < 0.01`)** across all three horizons (`slope = 0.196` at `T=30`, `0.192` at `T=60`, saturating above `α=0.40` at `T=15`). Converts Wave 1+2 `ALL_PRIMARY` (`M=208`) into a calibrated verdict ruling out directed peer uptake above **`0.5%`** (MiniLM) / **`0.4%`** (BGE-base). Two-axis reporting (`cohesion` vs. `directionality`) shipped in `klens.calibration.placebos`. |
| **Rosetta Stone 4-Language Zero-OCR & 11-Point Congruence Contract** ([report](docs/ROSETTA_AND_CALIBRATION_REPORT.md)) | Mencius (`257/260 = 98.85%` exact 4-way aligned `ZH/EN/FR/DE`), Zhuangzi (`8` 4-way chapters), Plato (`15` Perseus vs. Jowett) across `me5-base`, `pm-mpnet`, `pm-minilm`, `minilm` control + 3-seed `RANDOM_NULL` + `P1–P4` perturbations | *Mask-null discovery*: locked sparse grids yield `RANDOM_NULL Tier-1 = +0.831`, so raw cross-version Tier-1 shows non-positive excess over null (`-0.095` Mencius, `-0.154` Plato). On **mask-immune semantic metrics** (`RANDOM_NULL ≈ 0.00`), trajectories hold strongly (`me5-base` aligned cosine `+0.808`, RDM Mantel `+0.581` with near-zero CJK penalty; `pm-mpnet` centered step `+0.420`, `K* ZH +0.883` vs. `minilm +0.042`), while free translation (Zhuangzi) drops RDM to `+0.114`. Perturbations confirm `P3`/`P4` stability (`RDM = 0.65–0.999`) and pinpoint `P2` long-turn splitting breaking `orbiter_score` (`+0.137 / +0.006`). Congruence API & multilingual presets shipped in `klens.calibration.congruence` and `klens.encoders`. |

---


## Installation

```bash
git clone https://github.com/newtesterdood/KLens.git
cd KLens
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Optional pure-CPU ONNX Dense + NLI stance encoder (MiniLM + DeBERTa-v3-xsmall)
pip install -e ".[semantic]"
```

---

## Quickstart

### 1. Launch the Unified Research Workbench

```bash
# Open the Unified Research Workbench (6 tabs + Session Run Tray)
klens ui
```

From the browser UI (`http://127.0.0.1:8765`), click **Open 3D Journey** or **Open Folio** on any transcript, pin two runs for **03 · Compare**, run **04 · Calibrate**, or verify all 14 papers in **05 · Replicate & Lineage** (see [**docs/REPLICATION_GUIDE.md**](docs/REPLICATION_GUIDE.md) for screenshot walkthroughs).

<details>
<summary>CLI equivalents for direct surface launch, offline HTML & A/B compare</summary>

```bash
# Analyze any transcript and open directly in 3D Journey or 2D Folio
klens ui samples/scotus_trump_v_us_2024.json --encoder hybrid --potential-mode log --potential-alpha 4.0
klens ui samples/debate_bush_clinton_perot_1992_full.json --surface folio --ui-theme dusk

# Export standalone zero-CDN offline HTML
klens plot samples/debate_bush_clinton_perot_1992_full.json --html out/debate_1992_journey.html
klens plot samples/debate_bush_clinton_perot_1992_full.json --html out/debate_1992_folio.html --surface folio

# Compare K-Channels A/B across two deliberations
klens compare samples/debate_gop_primary_2015_cleveland.json samples/debate_dem_primary_2019_miami.json
```

</details>

### 2. Inspect, Export Plates & Run the Built-In Demo in the Workbench

Everything in the KLens sample library (`samples/`) is immediately interactive inside `klens ui`:
- **Built-in 6-Agent Demo:** Click **▶ Run Demo** in the masthead to launch the reference consensus simulation and inspect its 3D Journey, 2D Folio, and spectral alerts live.
- **Static Plates (26 Lenses) & Artifacts:** Open any transcript in **`01 · Corpus & Ingest`**, adjust encoder/backbone/calibration parameters in **Run Configuration**, and download **SVG / PNG / PDF** plates, **Journey / Folio / Observatory HTML**, **CSV** (including conformal columns), **`.klens.json`**, **`.Z.npz`**, or a **3D Walkthrough MP4** from **`02 · Inspect & Playback → Exports ▾`**.
- **Compare, Calibrate & Replicate:** Pin any two runs to diff in **`03 · Compare`**, run multi-backbone C4 calibration in **`04 · Calibrate`**, or verify all 14 papers in **`05 · Replicate & Lineage`**.

<details>
<summary>CLI equivalents for headless batch plotting, demo & transcript runs</summary>

```bash
# Built-in 6-agent simulation
klens demo --plot out/demo_telemetry.png --output spectral_debate_log.csv --t-cert-limit 50

# Static Archival SVG / PNG / PDF plates (supports --theme auto|paper|dark|folio|folio_dusk, --compact, --legacy-mpl)
klens plot samples/scotus_trump_v_us_2024.json --style paths --theme folio --output out/scotus_paths_folio.png
klens plot samples/scotus_trump_v_us_2024.json --style triad --theme folio_dusk --output out/scotus_triad_dusk.png
klens plot samples/debate_bush_clinton_perot_1992.json --style fields --output out/bush_perot_fields.png
klens plot samples/debate_bush_clinton_perot_1992.json --style leverage --output out/bush_perot_leverage.png
klens plot samples/debate_bush_clinton_perot_1992.json --style channels --output out/bush_perot_channels.png
klens plot samples/scotus_trump_v_us_2024.json --style conformal --output out/scotus_trump_conformal.png
klens plot samples/scotus_trump_v_us_2024.json --style integrity --output out/scotus_trump_integrity.png
klens plot samples/scotus_trump_v_us_2024.json --style geometry --output out/scotus_trump_geometry.png
klens plot samples/debate_bush_clinton_perot_1992.json --video out/bush_perot_3d_fields.mp4

# Pure-CPU ONNX Hybrid encoder (MiniLM dense + DeBERTa NLI polarity) + Split CP calibration
klens run samples/scotus_trump_v_us_2024.json \
  --encoder hybrid \
  --proposition "A former president enjoys absolute criminal immunity for official acts." \
  --calibration-dir samples/ \
  --conformal-csv \
  --style integrity \
  --plot out/scotus_hybrid_integrity.png

# Analyze transcript files (JSON or JSONL) with CSV + static plot export
klens run samples/real_llm_debate_bitcoin.json --plot out/bitcoin_narrative.png --style narrative --output out/metrics_bitcoin.csv
klens run samples/swarm_deliberation_24agents.jsonl --hierarchical --max-factions 4 --plot out/swarm_telemetry.png --output out/metrics_swarm.csv
klens run samples/scotus_bruen_oral_argument.json --plot out/scotus_bruen_telemetry.png --output out/metrics_bruen.csv
klens run samples/fomc_monetary_policy_aug2011.json --plot out/fomc_telemetry.png --output out/metrics_fomc.csv --t-cert-limit 50
```

</details>

---

## Python API Usage

```python
from klens import (
    LiveTranscriptStreamProcessor,
    AlertConfig,
    HierarchicalConfig,
    plot_from_transcript_file,
    render_concept_fields_dashboard,
    render_concept_fields_video,
    render_koopman_basins_dashboard,
    render_conformal_koopman_dashboard,
    render_deliberation_integrity_dashboard,
    render_geometric_relationships_dashboard,
    render_multimode_spectrum_dashboard,
    render_positional_envelopes_dashboard,
    render_positional_footprints_dashboard,
    render_positional_ribbons_dashboard,
    render_spectral_leverage_dashboard,
    render_triad_compass_dashboard,
    export_interactive_timeline_html,
)

# --- Option A: One-line Archival Observatory visualization (any of the 20 styles) ---
from klens.engine import AnalysisRequest, run_analysis
from klens.render_svg import render_lens_file
from klens.ui_bundle import export_furnas_html

res = run_analysis(AnalysisRequest(transcript_path="samples/debate_bush_clinton_perot_1992.json"))
render_lens_file(res.bundle, "triad", "out/bush_triad.png", theme="paper", density="dossier", png_scale=2.0)
render_lens_file(res.bundle, "geometry", "out/bush_geometry.svg", theme="paper", density="dossier")
export_furnas_html(res, "out/bush_observatory.html")

# Or use the legacy Matplotlib helper directly when needed:
processor, saved_path = plot_from_transcript_file(
    transcript_path="samples/debate_bush_clinton_perot_1992.json",
    output_path="out/bush_triad_legacy.png",
    style="triad",  # all 20 styles supported in Archival Observatory SVG & CLI
    show=False,
)
# Emit additional views from the same processed stream without re-embedding
render_conformal_koopman_dashboard(processor, output_path="out/bush_conformal.png", show=False)
render_spectral_leverage_dashboard(processor, output_path="out/bush_leverage.png", show=False)
render_koopman_basins_dashboard(processor, output_path="out/bush_basins.png", show=False)
render_multimode_spectrum_dashboard(processor, output_path="out/bush_spectrum.png", show=False)
render_concept_fields_dashboard(processor, output_path="out/bush_fields.png", show=False)
render_positional_footprints_dashboard(processor, output_path="out/bush_footprints.png", show=False)
render_positional_ribbons_dashboard(processor, output_path="out/bush_ribbons.png", show=False)
render_concept_fields_video(processor, output_path="out/bush_3d_fields.mp4", fps=24, duration_sec=14.0)
export_interactive_timeline_html(processor, output_path="out/bush_interactive.html")

# --- Option B: Streaming ingestion & real-time monitoring ---
# 1. Configure processor, alert thresholds, and scaling
config = AlertConfig(
    t_cert_limit=50,             # Alert if certified deadline > 50 rounds
    lambda_2_warning_limit=0.95, # Warning if spectral radius is sluggish
    lambda_2_critical_limit=0.99 # Critical alert if near divergence
)

# Configure scaling: toggle hierarchical coarse-graining on or off
hier_config = HierarchicalConfig(
    enabled=False,        # Set False to "go big" (full compute on all agents), or True for macro-faction coarse-graining
    max_factions=8,       # Max macro-faction centroids when hierarchical mode is enabled
    solver="auto",        # "auto" dynamically selects Snapshot Dual EDMD when S < P to prevent O(P^3) memory blowup
)

processor = LiveTranscriptStreamProcessor(
    csv_log_path="spectral_debate_log.csv",
    alert_config=config,
    hierarchical_config=hier_config,
)

# 2. Register callbacks (optional)
processor.add_alert_callback(lambda a: print(f"[{a.level.value}] {a.code}: {a.message}"))

# 3. Stream turns in real-time
processor.ingest_turn(round_id=1, speaker="Agent_1", text="Judge models must handle all tasks.")
processor.ingest_turn(round_id=1, speaker="Agent_2", text="Human review is strictly mandatory.")

# 4. Trigger round evaluation event
metrics = processor.process_round_event(current_round=2)
if metrics:
    print(f"Sub-dominant eigenvalue: {metrics.lambda_2_magnitude:.4f}")
    print(f"Certified deadline:     {metrics.certified_deadline_rounds} rounds")
    print(f"Rogue agent:            {metrics.rogue_agent_detected}")
    print(f"Factions:               {metrics.factions_summary}")
    print(f"Hierarchical mode active: {metrics.is_hierarchical}")

    # 5. Access human-readable semantic concepts and verbatim positions
    if metrics.topic_synthesis:
        synth = metrics.topic_synthesis
        print(f"Center of Disagreement: {synth.center_of_disagreement}")
        print(f"Consensus Centroid:     {synth.centroid_concept}")
        print(f"Consensus Statement:   \"{synth.centroid_statement}\"")
        for f in synth.factions:
            print(f"[{f.topic}] {f.members} -> \"{f.representative_statement}\"")
```

---

## Scaling to Massive Agent Populations

KLens supports scaling across two operational regimes:

1. **Micro-Level Resolution ("Go Big" / Default `enabled=False`)**:
   - Models every individual agent directly in the lifted observable space.
   - Ideal for small to medium groups ($N \le 50$) where full computational resolution across every agent is desired.
   - When $S < P$, the built-in **Dual (Snapshot) Solver** automates eigendecomposition via the snapshot Gram matrix $G_{\text{snap}} = \Psi \Psi^T \in \mathbb{R}^{S \times S}$, eliminating the $\mathcal{O}(P^3)$ memory/compute crash.

2. **Hierarchical Multi-Scale Decomposition & Macro-Faction Coarse-Graining (`enabled=True`)**:
   - Coarse-grains $N$ agent trajectories into $K = \min(N, \text{max\_factions})$ macro-faction centroids based on time-scale separation (fast intra-faction decay vs. slow inter-faction consensus drift).
   - Runs Koopman EDMD on the macro-centroid dynamics to certified convergence ($T_{\text{cert}}$).
   - **Zero Loss in Rogue Detection**: Computes individual agent deviations in an $\mathcal{O}(Nd)$ streaming residual pass against the consensus centroid, guaranteeing that outlier rogue agents are accurately detected across all $N$ agents.

### Workbench & CLI Scaling Controls

In **`klens ui` → `01 · Corpus & Ingest` → `Run Configuration` → `Advanced Certification Flags`**, set **Solver** (`auto | primal | dual`), toggle **Hierarchical**, and choose **Max Factions** (e.g., `4`) before opening or re-running any transcript (try `swarm_deliberation_24agents.jsonl`).

<details>
<summary>CLI equivalent for scaling options</summary>

```bash
# Go big: full micro-level resolution
klens demo --solver auto

# Scale up: enable hierarchical coarse-graining with 4 macro-centroids
klens demo --hierarchical --max-factions 4
```

</details>

---


## Output CSV Schema & Telemetry Fields

Entries are appended to `spectral_debate_log.csv` at each round (9 default columns, plus 5 opt-in conformal columns when `--conformal-csv` / `CSVLogExporter(include_conformal=True)` is enabled):

| Column | Type | Mode | Description |
| :--- | :--- | :---: | :--- |
| `round` | Integer | Default | Debate round index |
| `active_agents_count` | Integer | Default | Number of participating agents |
| `lambda_2_magnitude` | Float | Default | Magnitude of subdominant eigenvalue $|\lambda_2|$ |
| `certified_deadline_rounds`| Integer | Default | Empirical contraction timescale $T_{\text{cert}}$ |
| `rogue_agent_detected` | String | Default | Primary orthogonal / outlier agent detected (accessible via `orthogonal_agent_detected`) |
| `faction_count` | Integer | Default | Number of non-rogue agent clusters |
| `factions_summary` | String | Default | Faction membership groupings |
| `centroid_top_keywords` | String | Default | Semicolon-delimited top centroid keywords |
| `effective_channels_k_star` | Float | Default | Participation-ratio effective reasoning channels $K^* \in [1, N]$ |
| `conformal_prefactor_q` | Float | `--conformal-csv` | Calibrated conformal envelope prefactor $q_{1-\delta}$ (`arXiv:2610.28285`) |
| `conformal_deadline_rounds` | Integer | `--conformal-csv` | Certified conformal deadline $\widehat{T}_{\text{CK}}(\varepsilon)$ |
| `conformal_calibration_mode` | String | `--conformal-csv` | `split_cp` (exchangeable corpus) vs. `rolling_empirical` (single trace) |
| `eigenvector_condition_number` | Float | `--conformal-csv` | Right-eigenvector condition number $\kappa(W)$ (§IV-4 guard) |
| `spurious_mode_warning` | Bool | `--conformal-csv` | True if dictionary sweep flags a $\kappa(W)$-driven spurious near-unit eigenvalue |

In Python, `SpectralMetrics` additionally exposes live deliberation-integrity and Layer 2 geometry fields on every round: `false_consensus_risk`, `evidence_collapse_round`, `integrity_verdict`, `decision_robustness_margin`, `layer2_tags`, `polytope_topology`, `vortex_circulation_index`, `max_frame_rotation_deg`, `procedural_facilitators`, `reframer_detected`, `convex_bridge_detected`, `anchor_detected`, `satellite_detected`, `shear_detected`, `limit_cycle_detected`, and `limit_cycle_period`.

Example row (default 9 columns):
```csv
round,active_agents_count,lambda_2_magnitude,certified_deadline_rounds,rogue_agent_detected,faction_count,factions_summary,centroid_top_keywords,effective_channels_k_star
2,6,0.9312,43,Agent_1,5,F1:(Agent_2) | F2:(Agent_3) | F3:(Agent_4) | F4:(Agent_5) | F5:(Agent_6),judge;models;cost;auditing,2.41
3,6,0.9608,75,Agent_2,5,F1:(Agent_1) | F2:(Agent_3) | F3:(Agent_4) | F5:(Agent_5) | F6:(Agent_6),hybrid;compromise;selective;slm,1.89
```

---

## Automated Alert Rules

`AlertMonitor` detects pathological debate, conditioning, and conformity dynamics across eight rules:

1. **`T_CERT_EXCEEDED`**: Empirical contraction timescale $T_{\text{cert}}$ exceeds `t_cert_limit` rounds.
2. **`DIVERGENT_DYNAMICS`**: $|\lambda_2| \ge 1.0$ (non-contractive / divergent trajectory).
3. **`CRITICAL_SPECTRAL_RADIUS`**: $|\lambda_2| \ge 0.99$ (extreme stagnation).
4. **`SLOW_CONVERGENCE`**: $|\lambda_2| \ge 0.95$.
5. **`ORTHOGONAL_PERSISTENCE` (legacy alias `PERSISTENT_ROGUE`)**: Same agent remains the primary orthogonal candidate for $K$ consecutive rounds. Messages are annotated with `[MAD Z=..., significant|nominal]`; set `AlertConfig(require_statistical_significance=True)` to emit persistence alerts strictly when `is_statistically_orthogonal` (`MAD Z >= 2.0`) holds.
6. **`CONFORMAL_DEADLINE_BREACH`**: Certified conformal deadline $\widehat{T}_{\text{CK}}(\varepsilon)$ exceeds `conformal_deadline_limit` (or `t_cert_limit`), even when uncalibrated $T_{\text{cert}}$ appears safe (`arXiv:2610.28285`).
7. **`SPURIOUS_EIGENVALUE_WARNING`**: RFF dictionary sweep detects a sharp $\kappa(W)$ conditioning spike alongside $|\lambda_2| \ge 0.98$, warning of a dictionary-induced spurious near-unit mode (`arXiv:2610.28285` §IV-4).
8. **`FALSE_CONSENSUS_RISK`**: `false_consensus_risk` exceeds `false_consensus_threshold` (default `0.65`), flagging convergence driven by ungrounded echo assimilation after evidence saturation (`arXiv:2612.03780`).

---

## Verification, Replication & Tests

Launch `klens ui` and open **`05 · Replicate & Lineage`** to run single-paper or full 14-paper verification receipts visually with downloadable `.replication.json` provenance — see the screenshot-guided [**docs/REPLICATION_GUIDE.md**](docs/REPLICATION_GUIDE.md).

<details>
<summary>CLI & automated test suite equivalents</summary>

```bash
klens replicate all --mode fast --out-dir out/replications
pytest -v
```

</details>

---

## Future Research Horizons

For active engineering epics, streaming ingestion protocols, and task tracking, see [BACKLOG.md](BACKLOG.md).

### 1. Live Telemetry & Real-Time Deliberation Visualization
The next phase of the KLens workbench integrates a live graphical cockpit for ongoing meetings and deliberations:
* **Streaming Inputs to Dynamic Dashboard**: Ingesting real-time WebSocket / SSE turns into an interactive web dashboard.
* **Complex Unit Disk Telemetry**: Real-time streaming plot of the operator eigenvalues $\{\mu_j\} \subset \mathbb{C}$. Clustering near the unit circle visually flags ideological deadlock.
* **Dynamic Manifold Animation**: 2D/3D low-dimensional projections tracking participant attraction, faction clustering, and consensus trajectory drift in real time.
* **$T_{\text{cert}}$ Early-Warning Gauges**: Live countdown cones alerting facilitators when debate dynamics turn non-contractive ($|\lambda_2| \ge 1.0$).


### 2. Multimodal Discussion Telemetry: Audio, Visual, and Verbal Signals
While text embeddings capture literal propositions, human and embodied multi-agent deliberations are deeply multimodal. A primary research inquiry for KLens is:

> *Do acoustic and visual signals help or hinder the predictive accuracy of Koopman spectral consensus certificates?*

* **Acoustic Channels ($z^{\text{audio}}$)**: Prosodic dynamics, pitch variance ($F_0$), vocal intensity, speech cadence, and conversational turn-taking latency.
* **Visual Channels ($z^{\text{visual}}$)**: Facial action unit activations (FACS), head pose kinematics, gaze direction, and visual attention synchrony.
* **The Cross-Modal Congruence Factor ($\Gamma_i(t)$)**:
  Measuring the alignment between verbal semantics, vocal prosody, and facial affect:
  $$\Gamma_i(t) = \frac{1}{3} \left[ \cos(z_i^v, z_i^a) + \cos(z_i^v, z_i^{vis}) + \cos(z_i^a, z_i^{vis}) \right]$$
* **The Congruence Experiment**: Investigating whether high multimodal congruence stabilizes the Koopman transfer operator, and whether cross-modal dissonance (e.g. verbal concession masked by acoustic tension or averted gaze) injects non-conservative perturbation energy into $\hat{K}$, exposing latent disagreement long before it appears in text.

---

## Research References & Attribution

KLens builds on **14 primary papers**, **4 classical foundational lineages (17 works)**, and **5 adjacent prior-art works** (36 verified references) while introducing original multi-polar trajectory geometry, adaptive null calibration, measurement-theory laws, and strictly causal streaming infrastructure. We maintain a strict credit boundary between prior work and KLens's original contributions.

> **Complete Bibliography & Machine-Readable Citations:** Full academic entries with DOIs and arXiv links live in [**docs/REFERENCES.md**](docs/REFERENCES.md), complete 36-entry BibTeX in [**REFERENCES.bib**](REFERENCES.bib), and GitHub CFF 1.2.0 metadata in [**CITATION.cff**](CITATION.cff) (also exportable via `klens references --format bibtex|markdown|json|table` or Workbench **05 · Replicate & Lineage**).

---

### 1. Core Koopman Spectral Certification
* **Citation:** Khan, Nuzhat, and Indrakshi Dey (2026). *"Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis."* arXiv preprint [arXiv:2608.05956](https://arxiv.org/abs/2608.05956) `[cs.MA]`.
* **Scope of `2608.05956` (`src/klens/spectral.py`, `vis_spectrum.py`, `vis_basins.py`):**
  * **State Centering:** Subtracting the active consensus mean ($\Delta(t) = z(t) - \bar{z}(t)$) to isolate disagreement dynamics.
  * **Random Fourier Feature (RFF) EDMD, $|\lambda_2|$, $T_{\text{cert}}$, and 1D Slow-Mode Bipartition:** Estimates the sub-dominant Koopman contraction rate $|\lambda_2|$, empirical deadline $T_{\text{cert}}$, and 1D eigenmode sign bipartition (clustering) vs. k-means / Fiedler clustering.
  * **Credit Boundary:** `2608.05956` contains **zero** outlier/contrarian/orthogonal Triad and **zero** 15-primitive actor-trajectory descriptors. Multi-Cluster Local Residuals (resolving the *Phantom Center*), Layer-1 Geometric Triad, `WF Fit Conf` pairing, Koopman `Limit Cycle` detection, and the 5-state Topological Phase Machine are **KLens original contributions**.

---

### 2. Conformal Koopman Certificates & Conditioning Guards
* **Citation:** Dey, Indrakshi, and Nicola Marchetti (2026). *"Conformal Koopman Certificates for Nonlinear Multi-Agent Consensus on Time-Evolving Graphs."* arXiv preprint [arXiv:2610.28285](https://arxiv.org/abs/2610.28285).
* **Implemented in KLens (`src/klens/spectral.py`, `src/klens/vis_conformal.py`, `src/klens/evidence.py`, `src/klens/alerts.py`):**
  * **Theorem 1 & Eq. (4–6) Split Conformal Prefactor ($q_{1-\delta}$):** Calibrates the open scalar constant $C \mapsto q_{1-\delta}$ from trajectory nonconformity scores $s(\zeta)$ (`compute_conformal_koopman_certificate`, `--calibration-dir`).
  * **Corollary 1 Simultaneous Deadline Curves:** Certifies $\widehat{T}_{\text{CK}}(\varepsilon)$ jointly across all $\varepsilon \in [10^{-1}, 10^{-4}]$ without recalibration (`--style conformal`, `CONFORMAL_DEADLINE_BREACH`).
  * **§IV-4 Spurious Near-Unit Eigenvalue Guard:** Sweeps RFF dictionary size $D \in \{10, 25, 50, 100, 150, 200\}$ to monitor eigenvector condition number $\kappa(W(D))$ (`SPURIOUS_EIGENVALUE_WARNING`).
  * **Theorem 2 Conformal Decision Robustness Margin:** Cross-session conformal margin $\hat{\rho}_{\text{CP}}(z_0)$ certifying collective stance robustness (`compute_conformal_decision_margin`).

---

### 3. Multi-Scale Hierarchical Koopman Dynamics
* **Citation:** Bakker, Craig (2025). *"Multi-Agent, Multi-Scale Systems with the Koopman Operator."* arXiv preprint [arXiv:2506.15589](https://arxiv.org/abs/2506.15589) `[math.DS]`.
* **Implemented in KLens (`src/klens/spectral.py`, `src/klens/stream.py`):**
  * **Hierarchical Multi-Agent Coarse-Graining:** Motivates separating fast intra-faction consensus dynamics from slow inter-faction macro-centroid evolution (`coarse_grain_faction_centroids`, `--hierarchical --max-factions`) while preserving per-agent residual tracking.

---

### 4. Agent Scaling, Effective Channels & Diversity Collapse
* **Citation:** Yang, Yingxuan, Chengrui Qu, Muning Wen, Laixi Shi, Ying Wen, Weinan Zhang, Adam Wierman, and Shangding Gu (2026). *"Understanding Agent Scaling in LLM-Based Multi-Agent Systems via Diversity."* arXiv preprint [arXiv:2602.03794](https://arxiv.org/abs/2602.03794).
* **Implemented in KLens (`src/klens/channels.py`, `src/klens/spectral.py`, `src/klens/geometry.py`, `src/klens/vis_leverage.py`):**
  * **Effective Reasoning Channel Count ($K^*$):** Quantifies non-redundant reasoning paths ($1 \le K^* \le N$) via Gram-matrix participation ratio (`compute_effective_channels_k_star`, Rényi effective rank of order 2 vs. Yang et al.'s order-1 eigenvalue entropy $\exp(H(\gamma))$; both agree on identical and orthogonal extremes).
  * **Diversity Leverage ($\Delta K^{*(-i)}$):** Leave-one-out channel impact distinguishing *Principled Holdouts* and *Keystone Stabilizers* from redundant echoes.

---

### 5. Single-Round Selection Bottleneck Motivation (and KLens Geometric Triad)
* **Citation:** Maryanskyy, Artem, Dmitry Budnikov, and Alibek T. Kaliyev (2026). *"When Agents Disagree: The Selection Bottleneck in Multi-Agent LLM Pipelines."* arXiv preprint [arXiv:2603.20324](https://arxiv.org/abs/2603.20324).
* **Scope of `2603.20324`:** Analyzes **single-round generate-then-select LLM pipelines** (MoA vs. Self-MoA) and derives the scalar judge selection bottleneck threshold $s^*$. `2603.20324` contains **zero** embedding geometry, **zero** multi-turn trajectories, and **zero** Geometric Triad, `procedural_score`, or `bridge_status`.
* **KLens Original Contributions Built Beyond `2603.20324` (`src/klens/spectral.py`, `src/klens/vis_triad.py`, `src/klens/geometry.py`):**
  * **Phantom-Center Multi-Cluster Residual Resolution & Full Geometric Disagreement Spectrum (`classify_geometric_triad`, `--style triad`):** Decomposes multi-party disagreement into `0° Aligned ↔ 90° Substantive Orthogonal (✦) vs. Procedural Chair (✧, via procedural_score) ↔ 180° Antipodal Contrarian (▲) ↔ Radial Outlier (◆)`, plus all 15 Layer-2 actor-trajectory primitives (`bridge_status`, etc.) and strict 3-way applicability conservation (`hatched n/a`).

---

### 6. Evidence Saturation, False Consensus & Adaptive Termination (DISSENT)
* **Citation:** Kong, Chuyi, Wenya Xie, Yiming Wu, Wei Gao, and Jing Ma (2026). *"DISSENT: Breaking False Consensus in Multi-Agent Debate via Evidence-Grounded Adaptive Control."* arXiv preprint [arXiv:2612.03780](https://arxiv.org/abs/2612.03780).
* **Implemented in KLens (`src/klens/evidence.py`, `src/klens/vis_integrity.py`, `src/klens/alerts.py`):**
  * **Evidence Novelty Decay & Evidence Collapse Point (ECP):** Dimension-adaptive novelty tracking against the cumulative evidence pool (§3.3) with patience-based early termination detection (`evidence_collapse_round`).
  * **False-Consensus Risk & Isolation vs. Assimilation:** Tracks ungrounded echo convergence (`false_consensus_risk`, `FALSE_CONSENSUS_RISK`, `--style integrity`).

---

### 7. Auditable Log-Odds Belief Updates (Belief Engine)
* **Citation:** Yang, Joshua C., Maurice Flechtner, Damian Dailisan, and Michiel A. Bakker (2026). *"Belief Engine: Configurable and Inspectable Stance Dynamics in Multi-Agent LLM Deliberation."* In *Advances in Neural Information Processing Systems (NeurIPS)*. [arXiv:2605.15343](https://arxiv.org/abs/2605.15343).
* **Implemented in KLens (`src/klens/encoders.py`, `src/klens/evidence.py`, `src/klens/vis_integrity.py`):**
  * **Log-Odds Uptake–Anchoring `(u, a)` Map:** Fits each participant's evidence responsiveness $u$ and prior anchoring $a$ in log-odds stance space, upgraded with pure-CPU ONNX DeBERTa-v3 NLI polarity scoring (`HybridSemanticStanceEncoder`) and validated directly against Yang et al.'s `seantw/DEBATE_LLM` human Likert benchmark.

---

### 8. Decomposing Stance Convergence vs. Harmful Conformity
* **Citation:** Hao, Xiqi, Zengqing Wu, Yu-Xuan Qiu, Chuan Xiao, Ruiqi Xu, Shuyuan Zheng, and Jianbin Qin (2026). *"Not All Flips Are Conformity: Decomposing Stance Convergence in Multi-Agent LLM Debate."* arXiv preprint [arXiv:2606.00820](https://arxiv.org/abs/2606.00820).
* **Implemented in KLens (`src/klens/evidence.py`, `src/klens/vis_integrity.py`):**
  * **Stance-Move Taxonomy:** Separates *Evidence-Grounded Shifts* from *Echo Assimilation*, *Isolation/Dissent*, and *Anchored Holds* (`--style integrity` Panel B), while documenting in [`docs/REPLICATION_BENCHMARK_REPORT.md`](docs/REPLICATION_BENCHMARK_REPORT.md) the empirical boundary where factual correctness still requires an external verifier.

---

### 9. Biased Consensus Phase Transitions & Agent Heterogeneity
* **Citation:** Okawa, Maya (2026). *"Emergence of Biased Consensus in Multi-Agent LLM Debates."* In *Proceedings of the 43rd International Conference on Machine Learning (ICML)*. [arXiv:2608.02827](https://arxiv.org/abs/2608.02827) `[cs.MA]`.
* **Relevance to KLens (`src/klens/evidence.py`, `src/klens/vis_spectrum.py`, `src/klens/geometry.py`):**
  * Motivates monitoring conformity-driven phase transitions toward biased collective norms alongside effective channel diversity ($K^*$) and room-level `Shear` / `Polytope Topology`, since agent heterogeneity rounds off premature collapse.

---

### 10. DeGroot / Friedkin–Johnsen Scalar LLM Dialog Opinion Dynamics
* **Citation:** He, Yulong, Dutao Zhang, Sergey Kovalchuk, Pengyi Li, and Artem Sedakov (2026). *"Opinion Dynamics and Mutual Influence with LLM Agents through Dialog Simulation."* arXiv preprint [arXiv:2602.12583](https://arxiv.org/abs/2602.12583).
* **Scope of `2602.12583`:** Simulates **DeGroot mutual-influence and Friedkin–Johnsen scalar opinion dynamics** in multi-round LLM dialogs via a self-trust index. `2602.12583` contains **zero** Grassmannian math, **zero** `Path-Length Anchor` or `Agenda Reframer` geometry, and **zero** 5-state Topological Phase Machine—all of which are **KLens original contributions** (`src/klens/geometry.py`, `src/klens/vis_leverage.py`, `src/klens/spectral.py`).

---

### 11. Epistemic Silence in Social Networks
* **Citation:** Aranda, Jesús, Juan Francisco Díaz, David Gaona, and Frank Valencia (2024). *"The Sound of Silence in Social Networks."* arXiv preprint [arXiv:2410.19685](https://arxiv.org/abs/2410.19685).
* **Implemented in KLens (`src/klens/state.py`, `src/klens/calibration/placebos.py`):** Formalizes SOM−/SOM+ epistemic silence equilibria, motivating KLens's `SilencePolicy.GATED`, `spoken_mask <= present_mask`, read-only `Z_cf`, and hollow-rim ghost Voice Glyphs.

---

### 12. Stubborn Agents & Ergodic Opinion Fluctuations
* **Citation:** Acemoglu, Daron, Giacomo Como, Fabio Fagnani, and Asuman Ozdaglar (2013). *"Opinion Fluctuations and Disagreement in Social Networks."* *Mathematics of Operations Research*, 38(1), 1–27. DOI: [10.1287/moor.1120.0570](https://doi.org/10.1287/moor.1120.0570) · [arXiv:1009.2653](https://arxiv.org/abs/1009.2653).
* **Implemented in KLens (`src/klens/geometry.py`, `src/klens/state.py`):** Operationalized via speech-gated (`>= ceil(0.5*T)` spoken rounds) `Path-Length Anchor` scores, Principled Holdout LOO leverage, and Belief Engine prior anchoring.

---

### 13. Bayesian Echo Chamber & Hawkes Linguistic Accommodation
* **Citation:** Guo, Fangjian, Charles Blundell, Hanna Wallach, and Katherine Heller (2015). *"The Bayesian Echo Chamber: Modeling Social Influence via Linguistic Accommodation."* In *Proceedings of the 18th International Conference on Artificial Intelligence and Statistics (AISTATS)*, PMLR 38, 316–324. [proceedings.mlr.press/v38/guo15.html](https://proceedings.mlr.press/v38/guo15.html).
* **Audited in KLens (`src/klens/calibration/placebos.py`):** Motivated SCOTUS/FOMC Hawkes accommodation testing; KLens's origin-stratified LOTO Q7 placebo audit falsifies universal dense Hawkes decay and exposes right-censoring Simpson's Paradox.

---

### 14. Power-Asymmetric Linguistic Accommodation
* **Citation:** Danescu-Niculescu-Mizil, Cristian, Lillian Lee, Bo Pang, and Jon Kleinberg (2012). *"Echoes of Power: Language Effects and Power Differences in Social Interaction."* In *Proceedings of the 21st International Conference on World Wide Web (WWW)*, 699–708. DOI: [10.1145/2187836.2187931](https://doi.org/10.1145/2187836.2187931) · [arXiv:1112.3670](https://arxiv.org/abs/1112.3670).
* **Extended in KLens (`src/klens/calibration/placebos.py`):** Operationalized via *Power Sets Agenda* opening provenance (`analyze_agenda_provenance`) jointly with asymmetric framing lead-lag $L_{ij}$.

---

### 15. KLens Original Contributions, Foundational Lineages & Adjacent Prior Art
* **KLens Original Scientific & Systems Inventions:**
  * **Phantom-Center Multi-Cluster Residual Resolution & Full Geometric Disagreement Spectrum** (`0° Aligned ↔ 90° Substantive Orthogonal ✦ vs. Procedural Chair ✧ ↔ 180° Antipodal Contrarian ▲ ↔ Radial Outlier ◆`).
  * **15-Primitive Actor-to-Actor & Trajectory Geometric Taxonomy** (`radial_velocity`, `anchor_score`, `orbiter_score`, `spiral_score`, `pendulum_score`, `satellite_score`, `bridge_score`, `wedge_score`, `reframer_score`, `shadow_score`, `vortex_score`, `goalpost_score`, `procedural_score`, room-level `Polytope`, `Shear`, `Limit Cycle`) + **5-State Topological Phase Machine**.
  * **Within-Trace Round-Shuffled Null Adaptive Calibration (`--threshold-mode adaptive`)** & **3-Way Applicability Conservation (`computed_active` / `computed_zero` / `hatched n/a`)**.
  * **11-Point Mask-Immune Congruence Contract (`RANDOM_NULL` ceiling)**, **LOTO Global Cone-Centering + Q7 MDE Two-Axis `(Cohesion, Directionality)` Phase Plane**, **Per-Trace RMS Hybrid NLI Scaling (`r = 0.266`)**, and **Strictly Causal `<1 ms` Streaming Core + 4-Track Book Diarizer**.
* **4 Foundational Lineages & Adjacent Prior Art (Full Entries in [`docs/REFERENCES.md`](docs/REFERENCES.md) & [`REFERENCES.bib`](REFERENCES.bib)):**
  * *Koopman / EDMD / RFF:* Koopman (1931, *PNAS*), Mezić (2005, *Nonlinear Dyn.*), Rahimi & Recht (2007, *NeurIPS*), Rowley et al. (2009, *JFM*), Schmid (2010, *JFM*), Williams, Kevrekidis & Rowley (2015, *J. Nonlinear Sci.*), Klus, Schuster & Muandet (2020, *J. Nonlinear Sci.*), Brunton, Budišić, Kaiser & Kutz (2022, *SIAM Review*).
  * *Sociophysics & Minority Conversion:* DeGroot (1974, *JASA*), Moscovici (1980, *Adv. Exp. Soc. Psychol.*), Friedkin & Johnsen (1990, *J. Math. Sociol.*), Hegselmann & Krause (2002, *JASSS*), Galam (2008, *IJMPC*).
  * *Representational Congruence & Fisheye HCI:* Mantel (1967, *Cancer Res.*), Kriegeskorte, Mur & Bandettini (2008, *Front. Syst. Neurosci.*), Kornblith, Norouzi, Lee & Hinton (2019, *ICML*), Furnas (1986, *CHI '86*).
  * *Narrative Geometry & Embedding Anisotropy:* Toubia, Berger & Eliashberg (2021, *PNAS*), Gooding & Grefenstette (2025, `arXiv:2511.08394`), Mu, Bhat & Viswanath (2018, *ICLR*), Ethayarajh (2019, *EMNLP*), Timkey & van Schijndel (2021, *EMNLP*).

---

## License & Confidentiality Scope

* **Open-Source Software**: The KLens engine, streaming processor, CLI, and test suite are licensed under the permissive [MIT License](LICENSE).
* **Confidential Research Scope**: Proprietary research notes, novel deliberation experiments, conference telemetry designs, and private datasets residing in the `research/` directory are confidential, proprietary, and excluded from version control via `.gitignore`.

