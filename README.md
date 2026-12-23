# KLens: Koopman Spectral Consensus Platform — Unified Research Workbench, 3D Journey, Folio & CLI

**KLens** decodes the latent dynamical geometry of multi-party discussion using **Koopman Operator Theory**—tracking issue emergence, attractor basin gravity, faction crystallization, and consensus vs. deadlock through its **Archival Cotton / Four-Ink Unified Research Workbench** (folding in **Corpus & Ingest**, **3D Journey**, **2D Folio**, **Observatory**, **Comparative A/B & Multi-Run Matrix**, **Calibration**, **14-Paper Replications**, and **Live Streaming**), with copyable **CLI equivalents** for headless automation.

---

## Primary UI: Unified Research Workbench (3D Journey, Folio, Comparative Analysis & Corpus Atlas)

KLens leads with a zero-CDN, dual-theme (**Archival Cotton Daylight** & **Dusk Folio**) **Unified Research Workbench** served locally via `klens ui` (plus standalone offline HTML exports). Built with **progressive exposure**, everyday inspection and comparative analysis stay calm and uncluttered while advanced certification parameters, counterfactual simulation, and publication exports unfold on demand. Every interactive view also displays and copies its exact reproducible `klens` CLI equivalent for scripting and CI.

```bash
# Launch the Unified Research Workbench in your browser (http://127.0.0.1:8765)
klens ui
```

<details>
<summary>Direct-launch & offline HTML CLI equivalents</summary>

```bash
# Jump straight into the 3D Topological Journey Map or 2D Folio Broadsheet
klens ui samples/debate_bush_clinton_perot_1992_full.json
klens ui samples/scotus_trump_v_us_2024.json --surface folio --ui-theme dusk

# Export a standalone zero-CDN offline HTML with custom Boltzmann scaling
klens plot samples/debate_bush_clinton_perot_1992_full.json \
  --html out/debate_1992_journey.html \
  --potential-mode log --potential-alpha 4.0 --potential-depth 1.0
```

</details>

### Workbench Workflow (6 Progressive-Exposure Tabs + Persistent Run Tray)
1. **`01 · Corpus & Ingest`** — Full corpus browser with search & domain filters, 1-click **Open 3D Journey** / **Open Folio** / **Pin A** / **Pin B**, and a collapsible Upload & **4-Track Diarizer** (`klens ingest --backend rules|onnx|local-llm --turns-per-round`).
2. **`02 · Inspect & Playback`** — Embedded stage switching seamlessly across **3D Journey** (default), **2D Folio**, **Observatory**, and **Monograph**, plus **Re-Run w/ Config**, collapsible **Counterfactual Steering Simulator** (live `blend_alpha` & onset-round sliders on read-only `Z.npz`), and an **Exports ▾** popover (HTML, 26-style **SVG / PNG / PDF** plates, CSV, `.klens.json`, `.Z.npz`, legacy Matplotlib PNG, and MP4 walkthrough video).
3. **`03 · Compare`** — Full comparative analysis across **Two Corpus Traces**, **Same Trace · Two Configs** (encoder/backbone/threshold/proposition sweeps), or **Pinned Session Runs**: Delta KPI broadsheet, **Aligned Trajectory Overlay SVG** (`Spread D(t)`, `|λ₂(t)|`, `K*(t)`), **Synced Visual Diff** (all 26 Archival SVG lenses with shared step-through round scrubber or **Dual 3D Journey** / **Dual 2D Folio**), and a sortable **Multi-Run Session Matrix**.
4. **`04 · Calibrate`** — Multi-backbone picker (`minilm`..`pm-minilm`, `tfidf`), advanced `--precision` / `--no-hybrid` / `--no-placebos` controls, inline **C4 Encoder & Calibration Archival Plate SVG**, and JSON/SVG downloads.
5. **`05 · Replicate & Lineage`** — 4 Foundational Lineages + 14 Primary Papers with `--module` / `--lens` filters, **Origin Monograph**, **Replicate All (14)**, `--mode fast|active_source|full`, custom `--input`, `--with-receipt` paper monographs, downloadable `.replication.json` receipts, and BibTeX/Markdown/JSON/Table copy.
6. **`06 · Live Stream`** — Real-time `<60ms` causal `StreamDelta` WebSocket/HTTP console across all 4 tracks with live telemetry pills and proactive DISSENT intervention cards.

### 1. KLens Journey (Primary Default — 3D Slime-Mold Topological Map)
Renders speakers as deformable amoeboid membranes traversing exact causal cumulative density potential wells \(V(x,z;t)\), laying surface-hugging Physarum plasmodial veins, basin-feeding hyphae, and live 6-level marching-squares bathymetric contours. Open **`Scale: Log`** in the masthead to switch live between **Log (Boltzmann free energy)**, **Linear**, and **Absolute** potential laws with **Relief Depth** (`0.4×–1.8×`) and **Log Compression (`α`)** sliders.

![KLens Journey — 1992 Presidential Debate (Daylight Archival Cotton)](assets/vis/klens_journey_primary.png)

![KLens Journey — SCOTUS Trump v. United States 2024 (Dusk Folio)](assets/vis/klens_journey_dusk.png)

### 2. KLens Folio (Peer Surface — 2D Editorial Broadsheet & Round Tomograph)
One click from Journey (`Journey | Folio | Observatory` switcher inside **02 · Inspect & Playback** or standalone), **Folio** pairs a **01 · Broadsheet** (deliberation orrery + voice glyphs), **02 · Round Tomograph** (orthographic round slices with WW/WL contrast windows), **03 · Analytical Atlas** (all 26 archival SVG lenses including K-Channels), and **04 · Specimen Key**—with 1-click `Copy CLI` and `CSV` export.

![KLens Folio — SCOTUS Trump v. United States 2024 Broadsheet](assets/vis/klens_folio_broadsheet.png)

> **Ready-to-open showcase exports** (`6` real traces: `scotus_trump_2024`, `debate_1992_full`, `fomc_covid_2020`, `senate_ai_2023`, `gop_2015_primary`, `dem_2019_primary` — standalone HTMLs, plates, and Boltzmann 3D MP4 videos): browse [`out/showcase/`](out/showcase/).
> Full design & replication docs: [**docs/REPLICATION_GUIDE.md**](docs/REPLICATION_GUIDE.md) · [**docs/design-system/WORKBENCH_SPEC.md**](docs/design-system/WORKBENCH_SPEC.md) · [**docs/design-system/JOURNEY_SPEC.md**](docs/design-system/JOURNEY_SPEC.md) · [**docs/design-system/FOLIO_SPEC.md**](docs/design-system/FOLIO_SPEC.md) · [**docs/REFERENCES.md**](docs/REFERENCES.md).

### Workbench UI & CLI Equivalence Matrix

| Capability | Workbench UI (`klens ui`) | CLI Equivalent | REST / Export Endpoint |
| :--- | :--- | :--- | :--- |
| **3D Journey Map (Default)** | **01 · Corpus** → **Open 3D Journey** / **02 · Inspect & Playback** + **Scale** & **CLI** popovers | `klens ui <file> [--potential-mode log\|linear\|absolute] [--potential-depth 1.0] [--potential-alpha 4.0] [--ui-theme daylight\|dusk]` | `GET /api/v1/analyses/{id}/journey` |
| **2D Folio Broadsheet** | **01 · Corpus** → **Open Folio** / **02 · Inspect** toolbar | `klens ui <file> --surface folio` / `klens plot <file> --html --surface folio` | `GET /api/v1/analyses/{id}/folio` |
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
> 🎨 **Visualization Guide & Fresh Benchmark Walkthroughs**: Explore all **20/20 `--style` modes** rendered via KLens's unified zero-Matplotlib **Archival Observatory SVG** engine (warm `#FBF9F5` paper broadsheets for all 19 2D views + dark WebGL Three.js Potential Wells for `--style dynamics` and the offline **Furnas 3D+2D Observatory** `--html` exposing all 20 live lenses inside `Views (20)`), plus `--theme auto|paper|dark`, `--compact`, `--legacy-mpl` opt-in parity, and 3D MP4 tours in [**docs/VISUALIZATION_GUIDE.md**](docs/VISUALIZATION_GUIDE.md). See [**docs/ARCHITECTURE_ADR.md**](docs/ARCHITECTURE_ADR.md) for the 5-layer domain-neutral state/encoder/analyzer/calibration architecture, [**docs/GEOMETRIC_RELATIONSHIPS.md**](docs/GEOMETRIC_RELATIONSHIPS.md) for the full Layer 1 + Layer 2 geometric taxonomy, [**docs/GEOMETRY_CONSISTENCY_AUDIT.md**](docs/GEOMETRY_CONSISTENCY_AUDIT.md) for the 5-trace and full 975-trace 4-backbone consistency & self-calibration audit, [**docs/FULL_CORPUS_BENCHMARK_REPORT.md**](docs/FULL_CORPUS_BENCHMARK_REPORT.md) for the complete 984-attempted / 975-loaded 4-backbone calibration benchmark, [**docs/PHILOSOPHICAL_DISCOURSE_BENCHMARK_REPORT.md**](docs/PHILOSOPHICAL_DISCOURSE_BENCHMARK_REPORT.md) for the 286-trace long-horizon philosophical discourse, translation-vs.-backbone invariance, and uncensored echo benchmark, [**docs/ROSETTA_AND_CALIBRATION_REPORT.md**](docs/ROSETTA_AND_CALIBRATION_REPORT.md) for the Q7 directionality positive-control MDE calibration, 4-language zero-OCR Rosetta Stone (`ZH/EN/FR/DE`) benchmark, and 11-point Segmentation Congruence Contract, [**docs/MULTI_BACKBONE_BENCHMARK_REPORT.md**](docs/MULTI_BACKBONE_BENCHMARK_REPORT.md) for the multi-backbone anisotropy & leverage pilot, [**docs/SILENCE_POLICY_AND_HAWKES_AUDIT.md**](docs/SILENCE_POLICY_AND_HAWKES_AUDIT.md) for the 543-trace Hawkes/placebo & 25-trace clean Mechanism A/B silence ablation, [**docs/CONFORMAL_KOOPMAN_UPGRADE_PLAN.md**](docs/CONFORMAL_KOOPMAN_UPGRADE_PLAN.md) for the 3-phase research roadmap, and [**docs/REPLICATION_BENCHMARK_REPORT.md**](docs/REPLICATION_BENCHMARK_REPORT.md) for real-corpus replication benchmarks.
>
> 🏛️ **System Architecture Diagram**: Interactive editorial SVG/HTML blueprint in [**docs/klens_architecture.html**](docs/klens_architecture.html) ([SVG](assets/klens_architecture.svg) · [PNG](assets/klens_architecture.png)).

---

## System Architecture

![KLens 4-Layer Koopman Deliberation Telemetry Architecture](assets/klens_architecture.png)

* **How to interpret**: Read top-to-bottom across the four layers. **Layer 01 (Ingress & State Encoding)** turns raw JSON/JSONL turns into a 3D state tensor $Z \in \mathbb{R}^{T \times N \times d}$ with `spoken_mask` / `appeared_mask` silence carry-forward. **Layer 02 (Koopman Lifting & EDMD Core, highlighted in red)** centers disagreement $\Delta(t) = Z(t) - \bar{Z}(t)$, lifts it via consensus-anchored Random Fourier Features, solves primal or snapshot-dual EDMD $\hat{K}$, and feeds a dashed **Walk-Forward Validator** confidence signal downward. **Layer 03 (Spectral & Semantic Analytics)** follows the red spectral spine to extract $|\lambda_2|$, $T_{\text{cert}}$, $K^*$, multi-cluster triad/Layer 2 roles, semantic synthesis, and alerts. **Layer 04 (Views & Exports)** renders all static dashboards, the interactive HTML5 explorer, 3D MP4 tours, and CSV telemetry logs from that shared state.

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


## Visual Telemetry & Spectral Diagnostics

KLens visualizes the dynamical geometry and operator spectra of multi-party deliberation across three complementary diagnostic dashboards:

### 1. Multi-Agent Spectral Analysis: Faction Identification & Orthogonal Detection

The primary diagnostic dashboard isolates orthogonal agents, measures disagreement decay relative to the theoretical isolation threshold, visualizes faction cohesion via cosine similarity, and synthesizes operational spectral certificates:

![Multi-Agent Spectral Analysis](assets/multi_agent_spectral_analysis.png)

* **How to interpret (`samples/llm_safety_consensus.json`, 6 agents × 4 rounds)**:
  * **Top-Left — PCA Opinion Space with Landmark Centroid**: Dashed paths trace each agent from Round 1 to their filled terminal marker; the black star ($\star$) is the consensus centroid $\bar{z}(t)$. Any speaker ringed by the red `ORTHOGONAL DETECTED` ellipse (`Agent_Auditor`) sits furthest off the active cluster manifold.
  * **Top-Right — Disagreement Magnitude $\|z_i(t) - \bar{z}(t)\|$**: Each line tracks distance from the round mean. Lines dropping over time indicate convergence; the thick solid red curve (`Agent_Auditor`) climbing above the dotted horizontal **Orthogonal Isolation Threshold** in Rounds 3–4 pinpoints when persistent dissent emerges.
  * **Bottom-Left — Pairwise Cosine Similarity Heatmap**: Darker blue cells indicate aligned positions (e.g., `Agent_Arch`–`Agent_Ops` at `+0.34`), while pale cells mark opposing or decoupled stances (`Agent_Arch`–`Agent_Finance` at `-0.54`).
  * **Bottom-Right — Spectral Diagnostic & Semantic Summary**: Reports effective reasoning channels ($K^*: 4.98 \to 4.07$), principal contention axis (*Final Sign-off vs. Compromise Architecture*), verbatim faction statements, and the terminal spectral mode ($|\lambda_2| = 0.68$, $T_{\text{cert}} = 8$ rounds, plus the counterfactual shift if the orthogonal agent is removed).

---

### 2. Counterfactual Centroid-Blending Simulation (`--style shortcut`)

To study sensitivity to consensus steering without modifying live transcripts, `--style shortcut` runs a **counterfactual centroid-blending simulation** directly on the observed state tensor $Z$, blending each active speaker's disagreement toward the round centroid $\bar{z}(t)$ after a configurable onset round ($z'_i(t) = \bar{z}(t) + (1 - \alpha)^{t - t_0 + 1}(z_i(t) - \bar{z}(t))$):

![Counterfactual Centroid-Blending Simulation](assets/centroid_shortcut_comparison.png)

* **How to interpret (`samples/debate_bush_clinton_perot_1992_full.json`, 10 rounds)**: Both curves track total room disagreement norm $\|\Delta(t)\|_2$ across rounds and coincide until the vertical dashed onset line at **Round 6**. The **red baseline curve** stays elevated around $\|\Delta(10)\|_2 = 2.008$ ($|\lambda_2| = 0.960$, $T_{\text{cert}} = 73$ rounds), indicating stubborn multi-candidate deadlock. The **green counterfactual curve** ($\alpha = 0.35$ centroid blending from Round 6 onward) bends sharply downward to $\|\Delta'(10)\|_2 = 0.233$ ($-88.4\%$) and lowers the empirical Koopman horizon to $|\lambda_2'| = 0.943$ ($T_{\text{cert}}' = 51$ rounds). *(Note: this is a mathematical counterfactual transform on $Z$, not an online LLM prompt-injection loop.)*

---

### 3. Unit Disk Spectrum & Convergence Envelope

For low-level dynamical systems tracking, KLens plots the Koopman eigenvalues on the complex unit disk and traces the empirical disagreement norm against the theoretical exponential decay envelope:

![KLens Telemetry Dashboard](assets/klens_telemetry_dashboard.png)

* **How to interpret (`samples/llm_safety_consensus.json`, 6 agents × 4 rounds)**:
  * **Panel A — Koopman Spectrum on Complex Unit Disk**: Plots eigenvalues $\{\mu_j\} \subset \mathbb{C}$ against the dashed unit circle ($|z| = 1.0$). Eigenvalues well inside the disk mean fast decay; modes hugging the rim warn of deadlock. Here the red sub-dominant mode sits comfortably inside at $|\lambda_2| = 0.683$ (`0.68+0.00j`), confirming rapid contraction.
  * **Panel B — Certified Convergence Deadline Envelope**: Compares observed disagreement $\|\Delta(t)\|$ (black dots) against the theoretical exponential decay envelope $C|\lambda_2|^t$ (dashed blue). The vertical orange line marks $T_{\text{cert}} = 8$ rounds where the envelope crosses the green $\epsilon = 0.05$ convergence floor.
  * **Panel C — 2D Semantic Manifold & Centroid Drift**: Shows agent trajectories in `(PC 1, PC 2)` around the gold-star **Consensus Centroid** (`R1 → R4`), illustrating the room pulling right toward the shared hybrid architecture while `Agent_Auditor` stays separated in the lower-left quadrant.
  * **Panel D — Forward Trajectory Projection (`0.28×`)**: Projects lifted states forward three rounds via $\hat{\Psi}_{t+k} = \Psi_t \hat{K}^k$ (purple dashed line + uncertainty band), forecasting a steep drop in residual disagreement from `~2.0` to `~0.43`.

### 4. Triad, Leverage, Dynamical Basins, Multi-Mode Spectra, 3D Concept Fields & Positional Shapes

Beyond basic eigenvalue telemetry, all **20/20 `--style` modes** now render via KLens's unified zero-Matplotlib **Archival Observatory SVG** engine—emitting warm `#FBF9F5` paper broadsheets for all 19 2D views and dark WebGL Three.js Potential Wells for `--style dynamics` and Surface A `--html`, with `--theme auto|paper|dark`, `--compact` / dossier density, direct `.svg`/`.png`/`.pdf` output, and `--legacy-mpl` retained opt-in for legacy Matplotlib parity (see [**docs/VISUALIZATION_GUIDE.md**](docs/VISUALIZATION_GUIDE.md) for full panel-by-panel walkthroughs and fresh benchmark runs):

* **Furnas 3D+2D Archival Observatory & Three.js Potential Wells (`--style dynamics`, `--html` + static SVG/PNG/PDF)**: Renders the semantic space as translucent **sculpted topological potential wells** ($V(x,z) = -\rho(x,z)$, with a live `Wells` / `Peaks` toggle), automatic c-TF-IDF concept basin labels, a turn-by-turn **convergence/divergence rate ribbon** ($r(t) = \ln(D_{t-1}/D_t)$), golden **reframing pivot rings** and **Hungarian Migration Arcs**, diegetic **Role Crowns** (`Consensus`, `Contrarian`, `Outlier`, `Orthogonal`, `Procedural`), true `spoken_mask` active orbs vs. silent ghost rings, an **online 3D volumetric Koopman + 90% conformal forecast cone**, a **Spoiler-Free Causal Curtain**, **Living Field Notes**, and live switching into **all 20 Archival Observatory lenses** via `Views (20)` (`⌘K`) with in-browser Paper/Dark SVG and Dossier export.

* **Extended Geometric Relationships Atlas (`--style geometry`)**: Expands the Layer 1 `180° Contrarian` / `90° Orthogonal` triad with unified Layer 2 non-mutually-exclusive multi-label + per-round descriptors—**Converger / Diverger** (smoothed radial velocity), **Path-Length Anchor**, **Stepwise Orbiter & Spiral (In/Out)**, **Satellite** (within-faction residual drift), **Convex Bridge**, **Wedge Splitter**, **Agenda Reframer** (Grassmannian principal angle $\Theta(V_{t-1}, V_t)$), **Moving Goalposts**, **Overton Shadow**, **Vortex** (2D angular momentum), **Pendulum**, **Broken Record vs. Umbrella** ($\text{PR}_i$), **Procedural Facilitator**, and room-level **Polytope Topology**, **Shear**, and Koopman **Limit Cycle** ([docs/GEOMETRIC_RELATIONSHIPS.md](docs/GEOMETRIC_RELATIONSHIPS.md), [docs/GEOMETRY_CONSISTENCY_AUDIT.md](docs/GEOMETRY_CONSISTENCY_AUDIT.md)).

* **Conformal Koopman Certification & Spectral Conditioning Audit (`--style conformal`)**: Calibrates the spectral envelope prefactor $q_{1-\delta}$ (`arXiv:2610.28285`, Eq. 4–7) against uncalibrated $C=1$ and conservative $\kappa(W)$ bounds, plots Corollary 1 simultaneous deadline curves $\widehat{T}_{\text{CK}}(\varepsilon)$ across $\varepsilon \in [10^{-1}, 10^{-4}]$, distinguishes exchangeable Split CP corpora (`--calibration-dir`) from single-trace empirical sub-trajectories, and sweeps RFF dictionary width $D$ to guard against $\kappa(W)$-driven spurious near-unit eigenvalues (§IV-4).
* **Evidence Saturation, Conformity Audit & Belief Engine Integrity (`--style integrity`)**: Tracks DISSENT evidence novelty decay & Evidence Collapse Point (`arXiv:2612.03780`), decomposes agent transitions into Evidence-Grounded Shifts vs. Echo Assimilation vs. Isolation (`arXiv:2606.00820`), maps Belief Engine log-odds Uptake–Anchoring `(u, a)` profiles (`arXiv:2605.15343`), and certifies collective stance robustness via Theorem 2 (`arXiv:2610.28285`).

* **Geometric Triad Compass & Eigenmode Tug-of-War (`--style triad`)**: Semicircular polar compass plotting every speaker by dispute-axis angle $\theta_i$ and local residual $d_i^{\text{local}}$, paired with the exact primal sub-dominant eigenvector loading tug-of-war (`agent_mode_loadings`) and round-by-round triad role strip (`Consensus` / `Outlier` / `Contrarian` / `Orthogonal`).
* **Spectral Leverage & Counterfactual Keystone Map (`--style leverage`)**: Exact leave-one-out counterfactual quadrants comparing Friction Leverage $\Delta|\lambda_2|^{(-i)}$ against Diversity Leverage $\Delta K^{*(-i)}$ (separating *Principled Holdouts*, *Keystone Stabilizers*, *Pure Friction*, and *Redundant Echoes*), paired with a directed Lead-Lag Vocabulary Transfer matrix $L_{ij}$.
* **Koopman Dynamical Phase-Portrait & Basin Streamlines (`--style basins`)**: Evaluates the fitted Koopman operator $\hat{K}$ on a 2D `PC1 × PC2` mesh to render induced velocity streamlines $\vec{v}(x,y)$, local flow divergence $\nabla \cdot \vec{v}$ (contractive sinks vs. expansive repellers), radial contraction profiles, and causal 1-step displacement fidelity modulated by `koopman_fit_confidence`.
* **Multi-Mode Spectral Waterfall & Transient-Growth Seismograph (`--style spectrum`)**: Tracks $|\lambda_2(t)| \dots |\lambda_5(t)|$ across causal prefixes, plots complex oscillatory ping-pong periods $P_k = 2\pi / |\arg(\lambda_k)|$ on the unit disk, and compares exact operator power norms $\|\hat{K}_{\text{sub}}^k\|_2$ against asymptotic $|\lambda_2|^k$ (exposing non-normal transient overshoot).
* **3D Concept Fields (`--style fields`) & Participant-as-Shape Positional Views (`--style envelopes`, `footprints`, `ribbons`)**: Extracts $K$ macro-concept scalar fields onto `PC3` strata and represents each speaker as a commitment simplex $\hat{a}_i(t) \in \Delta^{K-1}$ across strata.
* **Spectral Rigor, Paths, Alluvial Flow & Narrative (`--style rigor`, `paths`, `flow`, `narrative`)**, **Choreographed 3D MP4 Tour (`--video`)**, and **Offline Furnas 3D+2D Observatory (`--style dynamics --html`)** exposing all 20 live lenses inside `Views (20)`.

#### 4A. Extended Geometric Relationships Atlas (`--style geometry`)
![Extended Geometric Relationships Atlas — SCOTUS Trump v. U.S.](assets/vis/scotus_trump_geometry.png)

* **How to interpret (`samples/scotus_trump_v_us_2024.json`, 11 speakers × 10 rounds)**:
  * **Panel A (Multi-Label Signature Matrix)**: Rows rank speakers by peak Layer 2 score with bracketed multi-label tags (e.g., `Jackson [Bridge]` at `0.51`, `Roberts [Reframer]` at `0.63`, `Kavanaugh [Reframer]` at `0.57`); darker cells indicate stronger expression across all 11 motion and relational columns.
  * **Panel B (Velocity Geometry)**: Horizontal axis measures parallelism with group drift $\cos(v_i, v_{\text{group}})$ (right = Overton Shadow); vertical axis measures step-to-step persistence $\cos(v_i(t), v_i(t-1))$, where the dotted orange `-0.50` line marks the unit-sphere random-topic baseline (true back-and-forth Pendulums fall well below `-0.50`).
  * **Panel C (Grassmannian Frame Rotation & Wedge Bifurcations)**: Blue bars show round-to-round debate-subspace rotation angle $\Theta(V_{t-1}, V_t)$ annotated with the attributing Reframer (`Roberts 86°` at `R9→R10`), overlaid with effective channel shift $\Delta K^*(t)$ (teal line) and red-star Wedge Bifurcations.
  * **Panel D (Dimensionality Spectrum & Room Topology)**: Horizontal bars show each speaker's internal effective rank $\text{PR}_i$ (gold = single-issue *Broken Record*, blue = *Balanced Scope*, green = multi-dimensional *Umbrella Synthesizer* like `Thomas`), while the header/box card summarizes room-level topology (`Simplex Standoff`, `Shear: NO`, and a detected Koopman `Cycle T=9.9r`).

#### 4B. Deliberation Integrity & Belief Engine Audit (`--style integrity`)
![Deliberation Integrity & Belief Engine Audit — SCOTUS Trump v. U.S.](assets/vis/scotus_trump_integrity.png)

* **How to interpret (`samples/scotus_trump_v_us_2024.json`)**:
  * **Panel A (Evidence Novelty Decay)**: Green solid line tracks the share of speakers introducing genuinely novel evidence each round (declining from `100%` to `18%` without collapsing to zero—`No ECP`), while the dotted black curve shows normalized disagreement staying elevated (`~1.4×`).
  * **Panel B (Stance-Move Taxonomy)**: Stacked bars classify every speaker transition into green *Evidence Shifts* (`12`), red *Echo Assimilation* (`2`), blue *Isolation/Dissent* (`20`), and gray *Anchored Holds*. Low red share yields `False-Consensus Risk: 0.12` (`ACTIVE DISSENT PRESERVED`).
  * **Panel C (Belief Engine Uptake–Anchoring `(u, a)` Map)**: Upper-left speakers (`Kavanaugh`, `Jackson`) update rapidly in response to peers (high uptake $u$, low anchoring $a$); lower-right speakers (`Sauer`, `Alito`) anchor strongly to their initial stance.
  * **Panel D (Stance Trajectories & Conformal Decision Margin)**: Tracks signed dispute-axis stances $S_i(t) \in [-1, +1]$ and the collective mean $\bar{S}(t)$ (black diamonds) against the `S = 0` decision boundary; the Theorem 2 box flags `UNPROTECTED` ($\rho_{\text{CP}} = 0.00$) because the nominal margin (`0.25`) is smaller than the conformal radius (`0.71`).

#### 4C. Geometric Triad Compass & Eigenmode Tug-of-War (`--style triad`)
![Geometric Triad Compass & Eigenmode Tug-of-War — Werewolf](assets/vis/werewolf_triad.png)

* **How to interpret (`samples/real_llm_werewolf_gpt5_vs_gemini.json`, 6 LLM players × 7 rounds)**:
  * **Panel A (Polar Triad Compass)**: Angle $\theta$ measures alignment with the primary dispute axis (`0°` = majority consensus pole, `90°` purple wedge = transverse *Orthogonal*, `180°` red wedge = direct *Contrarian*); radius is local cluster residual $d_i^{\text{local}}$. Both actual covert wolves (`Alice` and `Katia`) sit squarely inside the red `180° CONTRARIAN` sector.
  * **Panel B (Bipolar Koopman Eigenmode Tug-of-War)**: Signed loadings of the primal sub-dominant eigenvector ($\lambda_2 = 0.9614$) split the room cleanly into opposing camps—`Alice` (`-0.265`) and `Katia` (`-0.118`) pull negative against all four villagers (`Oscar`, `Eve`, `Liam`, `Grace`) on the positive side.
  * **Panel C (Round-by-Round Triad Strip)**: Tracks role persistence from R2 to R7; solid red `CON` tiles across nearly every round show sustained hidden-coalition opposition, with `★ Z≥2` marking statistically significant orthogonal spikes (`Oscar` at R2).

#### 4D. Spectral Leverage & Counterfactual Keystone Map (`--style leverage`)
![Spectral Leverage & Counterfactual Keystone Map — 1992 Debate](assets/vis/bush_1992_leverage.png)

* **How to interpret (`samples/debate_bush_clinton_perot_1992.json`, 7 speakers × 5 rounds)**:
  * **Panel A (Counterfactual Keystone Quadrant Map)**: Each bubble plots the exact leave-one-out change when removing speaker $i$: horizontal axis $\Delta|\lambda_2|^{(-i)}$ (left green = **Keystone Stabilizer** whose removal worsens deadlock, like `Perot` and `Bush`; right orange = friction driver), vertical axis $\Delta K^{*(-i)}$ (top = adds independent reasoning channels; top-right = **Principled Holdout** like `Clinton` and `Compton`). Bubble size scales with active spoken rounds.
  * **Panel B (Directed Lead-Lag Vocabulary Transfer $L_{ij}$)**: Read row → column: how strongly terms introduced by the row speaker in round $t$ are adopted by the column speaker in round $t+1$, annotated with the top adopted term (e.g., `Bush → Perot: spending 1.00`, `Lehrer → Perot: gridlock 0.90`, `Perot → Clinton: deficit 0.67`).
  * **Panel C (Ranked Impact Strip)**: Pairs each speaker's friction shift $\Delta|\lambda_2|$ (orange = holdout friction, green = Keystone Stabilizer) directly above their diversity contribution $\Delta K^*$ (blue = independent channel).

#### 4E. Koopman Dynamical Phase-Portrait & Basin Streamlines (`--style basins`)
![Koopman Dynamical Phase-Portrait & Basin Streamlines — 1992 Debate](assets/vis/bush_1992_basins.png)

* **How to interpret (`samples/debate_bush_clinton_perot_1992.json`)**:
  * **Panel A (Phase-Portrait & Flow Divergence)**: Streamline arrows show where the fitted Koopman operator $\hat{K}$ pushes a belief state next in `(PC1, PC2)`. Teal shading marks **contractive sinks** ($\nabla \cdot \vec{v} < 0$, where trajectories pull together around `Bush`/`Clinton` and the gold centroid star); amber shading marks **expansive repellers** ($\nabla \cdot \vec{v} > 0$, where `Perot` and `Vanocur` sit outside the basin).
  * **Panel B1 (Radial Contraction Profile)**: Plots average radial flow $v_{\text{rad}}(r)$ versus distance $r$ from the centroid; the teal curve staying below `0` shows inward pull across `74%` of the plane, while observed speakers above `0` (including the red `×` for `Perot`) are drifting outward against the basin.
  * **Panel B2 (Empirical vs. 1-Step Predicted Displacements)**: Compares actual `R4 → R5` movement (solid black arrows) against causal Koopman forecasts (dashed teal arrows) to visually audit fit fidelity (`mean cos = +0.23`, `conf = 0.41`).

#### 4F. Multi-Mode Spectral Waterfall & Transient Growth (`--style spectrum`)
![Multi-Mode Spectral Waterfall & Transient Growth — SCOTUS Trump v. U.S.](assets/vis/scotus_trump_spectrum.png)

* **How to interpret (`samples/scotus_trump_v_us_2024.json`, 11 speakers × 10 rounds)**:
  * **Panel A (Causal Prefix Spectral Waterfall)**: Tracks the top four sub-dominant modes $|\lambda_2(t)| \dots |\lambda_5(t)|$ as rounds accumulate across green (*Contractive* `<0.85`), amber (*Marginal* `0.85–1.0`), and red (*Divergent* `≥1.0`) bands. At Round 10, the circled **Bifurcation Warning** shows oscillatory secondary mode $|\lambda_3| = 0.857$ catching up behind $|\lambda_2| = 0.961$.
  * **Panel B (Complex Eigenmode & Period Radar)**: Plots complex conjugate pairs vertically linked by dashed lines; angular position gives the oscillation period ($P = 9.9\text{r}, 3.0\text{r}, 2.3\text{r}$), separating rhythmic rhetorical ping-pong from purely real monotonic decay ($\lambda_2 = 0.96$).
  * **Panel C (Non-Normal Transient Growth Envelope)**: Compares actual operator power norm $\|\hat{K}_{\text{sub}}^k\|_2$ (red) against asymptotic $|\lambda_2|^k$ (dashed blue). The pink shaded gap (`1.88×` peak amplification at $k=8$, $\|\hat{K}^k\|_2 > 1$ even though $|\lambda_2| < 1$) warns that disagreement can temporarily surge before eventually decaying.

#### 4G. Conformal Koopman Certification & Conditioning Audit (`--style conformal`)
![Conformal Koopman Certification & Conditioning Audit — SCOTUS Trump v. U.S.](assets/vis/scotus_trump_conformal.png)

* **How to interpret (`samples/scotus_trump_v_us_2024.json`)**:
  * **Panel A (Disagreement Envelope & Conformal Band)**: Log-scale normalized disagreement $d_k / d_0$ (black curve) compared against the uncalibrated $C = 1$ bound (red dashed, `0%` trace coverage), the calibrated **Conformal Envelope** (`q_90% = 2.00`, blue band, `100%` coverage), and the conservative eigenvector-condition bound $\kappa(W) = 9.89$ (dotted purple).
  * **Panel B (Corollary 1 Simultaneous Deadline Curves)**: Shows how required rounds $T(\varepsilon)$ scale across stricter convergence tolerances $\varepsilon \in [10^{-1}, 10^{-4}]$; at $\varepsilon = 0.05$, Conformal $T_{\text{CK}} = 94\text{r}$ tightens the naive $\kappa(W)$ bound (`135r`) by `1.44×` while correcting the optimistic uncalibrated estimate (`77r`).
  * **Panel C (Nonconformity Scores)**: Horizontal bars display sub-trajectory peak ratios $s(\zeta)$ and leave-one-out agent perturbations (teal diamonds) relative to the vertical blue `q_90% = 2.00` conformal cutoff.
  * **Panel D (Dictionary Conditioning Sweep)**: Sweeps RFF width $D \in [10, 200]$ to verify that $\kappa(W)$ remains flat (`9.4–10.7`, `STABLE`) and $|\lambda_2(D)|$ is not a high-dimensional overfitting artifact.

#### 4H. 3D Concept Fields & Planar Distinction (`--style fields`)
![3D Concept Fields — 1992 Bush-Clinton-Perot Debate](assets/vis/bush_1992_fields.png)

* **How to interpret (`samples/debate_bush_clinton_perot_1992.json`)**:
  * **Panel A (2D Floor Contours & Orientation Rays)**: Renders the 5 macro-concept scalar fields on `(PC1, PC2)`. **Solid contours** sit near the `z = 0` floor (`Deficit/Budget`, `Washington/Gridlock`, `Economic/American`); **dashed contours** live above or below the plane along `PC3` (`Healthcare/War`, `Debt/Spending`). Arrows show each field's principal orientation ray.
  * **Panel B (Side-Elevation `PC1 × PC3`)**: Looks horizontally across the debate to expose vertical **planar separation** hidden in 2D projections—`Healthcare/War` (`z = +0.35`, where `Bush`/`Clinton`/`Vanocur` sit) floats cleanly above `Washington/Gridlock` (`z = -0.22`, where `Perot` sits).
  * **Panel C (Tilted 3D Concept Strata)**: Combines `(PC1, PC2, PC3)` with vertical plumb-line stems anchoring each elevated field back to the floor plane.
  * **Panel D (Exact Overlap $\Omega$ & Angle $\theta^\circ$ Matrix)**: Off-diagonal cells give exact field co-activation overlap $\Omega_{AB} \in [0, 1]$ and pairwise angle $\theta$ (`Deficit/Budget` vs. `Debt/Spending` overlap `0.31` at `75°`, whereas `Economic/American` vs. `Washington/Gridlock` are nearly orthogonal at `118°`, $\Omega = 0.01$); diagonal cells report in-plane energy $\eta$ and elevation $z$.

#### 4I. 3D Positional Envelopes (`--style envelopes`)
![3D Positional Envelopes — 1992 Bush-Clinton-Perot Debate](assets/vis/bush_1992_envelopes.png)

* **How to interpret (`samples/debate_bush_clinton_perot_1992.json`)**:
  * **Panel A (3D Positional Membranes)**: Models each speaker not as a single point, but as a 3D simplex shape stretching across the 5 concept strata—thicker arms mean larger commitment share $\hat{a}_{i,m}$ to that concept (`Clinton` in blue spans `Economic/American` up to `Healthcare/War`, `Compton` in green anchors on `Deficit/Budget`, and `Lehrer` in red bridges the lower floor strata).
  * **Panel B (Positional Shape Overlap Matrix)**: Quantifies exact volumetric silhouette overlap $\sum_m \min(\hat{a}_i, \hat{a}_j) \in [0, 1]$ (`1.0` = identical multi-concept footprint): `Clinton–Bush` share `0.60` of their concept mix, while `Clinton–Perot` share only `0.12`.
  * **Panel C (Stance Sharpness vs. Cross-Round Shift)**: Horizontal axis $H_{\text{conc}} = \sum \hat{a}_m^2$ separates broad multi-issue speakers (left, `Bush 0.35`) from single-issue spears (right, `Mashek 1.00`); vertical axis $\Delta_{\text{TV}}$ measures total positional shift from Round 1 to the terminal round, spotlighting `Lehrer` (`0.55`) as the largest cross-topic pivot.

#### 4J. Furnas 3D+2D Observatory & Three.js Potential Wells (`--style dynamics`)

To expose **convergence/divergence rates**, **projected turns to convergence vs. deadlock**, **Hungarian coalition migrations**, **diegetic Role Crowns**, and **navigation across concept basins** in one zero-CDN WebGL + 2D SVG cockpit, `--style dynamics --html out.html` renders the standalone **Furnas 3D+2D Observatory** with a **Spoiler-Free Causal Curtain**, **Living Field Notes**, verbatim quote inspector, and live access to **all 20 Archival Observatory lenses** inside `Views (20)` (`⌘K`) (all encoded below with `--encoder dense --backbone minilm`):

![3D Concept Manifold — FOMC Aug 2011 Historic 3-Dissent Meeting](assets/vis/dynamics_fomc_aug2011.png)

* **Dual-Well Policy Split (`samples/fomc_monetary_policy_aug2011.json`, 25 Fed policymakers × 5 rounds)**: Contrasts sharply with the converging March 2020 COVID crisis meeting (`0.93×`). Here active spread widens (`0.79 → 0.83`, `+4.6%`, `Diverging`), visibly carving **two separate potential wells** across a conceptual saddle ridge: macroeconomic outlook (`GROWTH · RATE`, `INFLATION · ECONOMIC`, `POLICY · MARKET`) on the left versus a distinct **`PARAGRAPH · DISSENTS`** trough on the right (`Evans`, `Wilcox`, `Tarullo`, `Duke`, `Smith`).

![3D Concept Manifold — FDA Aducanumab Advisory Committee](assets/vis/dynamics_fda_aducanumab.png)

* **Institutional Convergence & Moderator Isolation (`samples/fda_aducanumab_adcom.json`, 17 clinicians × 5 rounds)**: Sixteen voting clinicians and reviewers settle deep inside the **`STUDY · EVIDENCE` / `AMYLOID · FDA`** well as spread contracts `0.82 → 0.72` (`-11.9%`, `|λ₂| = 0.821`, emerald cone projecting `~19 turns left (90% band: 15–36)`), while Acting DFO `Bonner` sits cleanly isolated in the **`VOTING · VOTE`** procedural pocket (*"move voting numbers to the voting breakout room"*).

![3D Concept Manifold — Multi-Party Coalition Negotiation Fracture](assets/vis/dynamics_negotiation_fracture.png)

* **Early Mirage → Well-Trapped Deadlock → Rim Breakout (`samples/real_llm_negotiation_gpt4_coop.json`, 7 stakeholders × 10 rounds)**: After an illusory Round 2 drop (`+44%` narrowing when all parties adopt cooperative prose), concentric gold pivot rings stack inside the **`AGREEMENT · PREFERENCES`** gravity well (`R7–R8: Near-Deadlock, |λ₂| = 0.980, T_CK = 173r`) before **`SportCo`** (`pull 0.74`) climbs out over the rim toward **`SCORE · CONSERVATION`** in Round 10 (`-19.9%` widening, flaring coral-red cone: *"still below our minimum score"*).

![3D Concept Manifold — Plato's Symposium (67 Rounds · 9 Speakers)](assets/vis/dynamics_plato_symposium.png)

* **Long-Horizon Philosophical Dialectic (`plato::perseus::symposium`, 9 Athenian speakers × 67 rounds)**: Across 67 rounds (`WF Conf = 60%`), open Socratic dialectic expands semantic diameter `2.29×` (`0.31 → 0.72`, `|λ₂| = 0.996`) across four emergent wells (`ARISTODEMUS · SPEECH`, `PRIZE · WORTH`, `HONORABLE · LOVER`, `LOVE · BEAUTIFUL`)—demonstrating how KLens separates pluralistic exploration (Plato, Hume, Descartes, Talmud, Confucius: `1.26×–2.29×` expansion) from formal scholastic synthesis (Aquinas *Summa* I Q14: `0.95×` contraction).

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

![SCOTUS Bruen Oral Argument Telemetry](assets/scotus_bruen_telemetry.png)

* **How to interpret**: In the **top-left PCA** and **top-right disagreement trajectory**, `Clarence Thomas` (solid red line) surges above the dotted Orthogonal Isolation Threshold in Round 6 (`1.06`) while most justices cluster tightly around the black consensus star (`Heller` text-and-history framework). In the **bottom-left 12×12 cosine heatmap**, positive off-diagonal blocks (`Kavanaugh–Fletcher` `+0.45`, `Kagan–Barrett` `+0.31`) show cross-questioning alliances around shared legal framing, while **bottom-right** confirms $K^*: 3.25 \to 4.65$ and terminal $|\lambda_2| = 0.8828$ ($T_{\text{cert}} = 25$ rounds).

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

![FOMC Monetary Policy Telemetry](assets/fomc_telemetry.png)

* **How to interpret**: Across 25 Fed policymakers, **top-right disagreement lines** rise sharply after Round 1 opening remarks into a sustained high-dispersion band ($|\lambda_2| = 0.9454$, $T_{\text{cert}} = 54$ rounds, $K^*: 4.56 \to 5.85$), with the red curve (`Reifschneider` / `Duke`) staying continuously above the isolation threshold. The **bottom-left 25×25 similarity matrix** exposes dense multi-bloc clustering around policy alternatives (`Lockhart–Raskin–Williams`, `Bullard–Rosengren–Vice Dudley`, `Evans–Kocherlakota`), while open triangles in **top-left PCA** mark speakers inactive in the final round (`Smith`, `Hoenig`, `Lacker`).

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

![FDA AdCom Telemetry](assets/fda_adcom_telemetry.png)

* **How to interpret**: **Top-left PCA** and **top-right disagreement** isolate Acting Designated Federal Officer `Bonner` (red ellipse and solid red curve crossing the isolation threshold in R4–R5) because procedural voting logistics (*"move voting numbers to the voting breakout room"*) occupy an orthogonal lexical dimension from clinical efficacy debates (`Study 301`). The **bottom-left 17×17 heatmap** separates voting clinicians from agency/sponsor presenters, illustrating the "moderator effect" that Layer 2's `Procedural Facilitator` score explicitly decouples from substantive dissent.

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

![Delaware Merger Deliberation Telemetry](assets/delaware_merger_telemetry.png)

* **How to interpret**: **Top-left PCA** shows 14 board, legal, and advisory participants fanning out across distinct fiduciary channels ($K^*: 4.02 \to 7.02$), with `David Rosenblatt` isolated inside the red ellipse (`MAD Z = 2.53`, significant) on public-market liquidity arguments. The **top-right** lines track rising multi-stakeholder disagreement through Round 5 ($|\lambda_2| = 0.8656$, $T_{\text{cert}} = 21$ rounds), while the **bottom-left cosine matrix** highlights cohesive clusters around Delaware fiduciary governance versus financing/deal-risk objections.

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

![CPUC Hearing Telemetry](assets/puc_hearing_telemetry.png)

* **How to interpret**: **Top-left PCA** and **top-right** isolate presiding Administrative Law Judge `ALJ Kelly Hymes` (`MAD Z = 2.21`, marked as an inactive terminal panelist in the **bottom-right** summary) while substantive stakeholders split into utility cost-shift versus clean-energy/battery-storage blocs ($K^*: 4.09 \to 5.98$, $|\lambda_2| = 0.8720$). Check the **bottom-left 14×14 heatmap** to spot tight dark-blue coalitions among ratepayer/solar advocates contrasting with pale opposing cells across utility witnesses.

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

![City Council Telemetry](assets/city_council_telemetry.png)

* **How to interpret**: **Top-right disagreement magnitude** shows `Vickie Paladino` (solid red line) breaking sharply above the isolation threshold (`MAD Z = 2.86`, significant) as suburban zoning opposition diverges from the pro-housing majority. In the **bottom-left 14×14 cosine matrix**, a dense high-similarity block marks the council members rallying around *"Vote Aye / Housing Opportunity"*, while **bottom-right** summarizes $|\lambda_2| = 0.8928$ ($T_{\text{cert}} = 27$ rounds, $K^*: 4.47 \to 5.25$).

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

![Bush-Clinton-Perot 1992 Debate Telemetry](assets/debate_bush_clinton_perot_telemetry.png)

* **How to interpret**: Unlike the converging institutional hearings above, this 5-round debate diverges ($|\lambda_2| = 1.0258 \ge 1.0$, $T_{\text{cert}} = 999$, $K^*: 3.15 \to 5.58$). In the **top-left PCA** and **top-right disagreement trajectory**, moderator `Jim Lehrer` lands inside the red `ORTHOGONAL DETECTED` ring (a classic example of the "moderator effect" that Layer 2's `Procedural Facilitator` separates from substantive dissent), while third-party challenger `Ross Perot` sits isolated in the lower-left quadrant with `-0.35` cosine similarity against both `Bush` and `Clinton` in the **bottom-left heatmap** (`Simplex Standoff`), and silent Round 5 panelists (`Compton`, `Mashek`, `Vanocur`) are marked inactive in **bottom-right**.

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

![Directed Opinion Paths & Inflection Dossier — LLM Safety Consensus](assets/faction_centroid_drift.png)

* **How to interpret (`samples/llm_safety_consensus.json`, `--style paths`)**:
  * **Panel A (Directed Opinion Paths & Concept Landmarks)**: Diamonds ($\diamond$) mark each agent's Round 1 opening position, arrows trace round-by-round movement to filled terminal circles ($\bullet$), the dashed black line with gold stars tracks the **Consensus Centroid** (`R1 → R4`), and red `#1–#5` badges pin exact divergence inflection points directly onto the PCA plane.
  * **Panel B (Pull Toward vs. Drift From Consensus)**: Tracks distance $\|z_i(t) - \bar{z}(t)\|$ to the active center—`Agent_Finance`, `Agent_Compliance`, and `Agent_Safety` pull inward while `Agent_Auditor` (bold red line) drifts outward to `0.96`.
  * **Panel C (Group Clustering vs. Divergence)**: Blue curve shows effective reasoning channels contracting ($K^*: 4.98 \to 4.07$, net clustering) as dashed green mean pairwise cosine similarity rises from `0.14` to `0.21`.
  * **Panel D (Inflection Dossier)**: Maps each numbered `#1–#5` badge from Panel A to its contrastive wedge keywords, shared terms, and verbatim medoid utterance so every geometric turn is immediately traceable to exact speech.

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

### Multilingual Calibration, Two-Axis Echo & Segmentation Congruence

![Q7 Directionality Positive-Control Calibration](assets/directionality_positive_control_calibration.png)
*Left: Positive-control MDE sensitivity curve across `T = 15, 30, 60` (`MDE ≤ 0.05` at `p < 0.01`, zero false positives at `α = 0`). Right: Two-axis `(Cohesion, Directionality)` phase plane placing all 7 real philosophical cohorts inside the reversible shared-topic regime (`ALL_PRIMARY α₉₅% ≤ 0.5%`).*

![Rosetta Stone 4-Language Heatmap and Variance Decomposition](assets/rosetta_cross_language_heatmap.png)
*Left & center: 4×4 `ZH/EN/FR/DE` aligned turn cosine (`+0.78–+0.83`) and mask-immune trajectory RDM Mantel / centered step cosine on `me5-base`. Right: 5-way variance decomposition with the red dashed fixed-grid `RANDOM_NULL` mask floor (`T1 = 0.83`), separating segmentation/mask effects from genuine cross-lingual trajectory alignment.*

![Segmentation Congruence Audit and 4 Perturbation Tests](assets/segmentation_congruence_and_perturbations.png)
*Left: 3-corpus congruence gate across Mencius (`98.9%` `CONGRUENT`), Plato (`89.3%` `NON_CONGRUENT`), and Zhuangzi (`46.0%` `NON_CONGRUENT`), pairing raw Tier-1 against 3-seed mask-null floors and mask-immune RDM Mantel. Center: Stability under all 4 segmentation perturbations (`P1–P4`). Right: Participation sparsity and mask Jaccard driving the fixed-grid mask-null floor.*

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
# Open the Archival Cotton Unified Research Workbench (6 tabs + Session Run Tray)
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

