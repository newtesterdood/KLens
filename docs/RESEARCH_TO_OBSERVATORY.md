# From Research Foundations to Archival Observatory: How KLens Evolved

KLens began as a curiosity-driven effort to understand and reproduce recent papers on Koopman spectral consensus and multi-agent disagreement firsthand. Exploring those ideas across **975+ real and synthetic deliberations** raised deeper questions about the dynamics inside conversations—leading us to build instruments to *see* those mechanics up close, and gradually elaborate the work into a domain-neutral dynamical telemetry platform and dual-surface **Archival Observatory** spanning live multi-agent streams, institutional debates, Supreme Court arguments, historical transcripts, and diarized books.

```mermaid
flowchart LR
    L["4 Classical Lineages\n(Koopman 1931 · DeGroot 1974\nKriegeskorte 2008 · Furnas 1986)"] --> P
    P["14 Contemporary Papers\n(4 Complementary Threads)"] --> F
    F["Curiosity-Driven Questions &\n7 Empirical Discoveries\n(975-Trace · 286-Phil · Rosetta)"] --> C
    C["Causal Streaming & 4-Track Core\n(InteractionState · Procrustes\nAdditive Wells · Book Diarizer)"] --> O
    O["Dual-Surface Archival Observatory\n(Act 0 Atlas · Surface A 3D+2D\nSurface B Monographs & 1080p MP4)"]
```

---

## Stage 1 — Learning From the Research: 14 Papers Across 4 Complementary Threads

KLens first implemented the exact mathematical primitives of **14 primary papers** anchored in **4 classical lineages** (`klens references`, `src/klens/references/registry.py`):

| Research Thread | Papers Implemented | Exact Starting Contribution (Strict Scope) |
| :--- | :--- | :--- |
| **1. Koopman Spectral Certification & Multi-Scale Modes** | Khan & Dey (`2608.05956`), Dey & Marchetti (`2610.28285`), Bakker (`2506.15589`) | Centered disagreement $\Delta(t)$, RFF-EDMD operator $\hat{K}$, $|\lambda_2|$ & $T_{\text{cert}}$, and 1D eigenmode sign bipartition (`2608.05956` — **zero** Triad or 15-primitive taxonomy); Conformal Koopman certificates $\widehat{T}_{\text{CK}}(\varepsilon)$, §IV-4 $\kappa(W)$ conditioning, and Theorem 2 decision margin (`2610.28285`); multi-scale hierarchical Koopman formulation (`2506.15589`) |
| **2. Effective Diversity, Selection Bottlenecks & Opinion Simulation** | Yang et al. (`2602.03794`), Maryanskyy, Budnikov & Kaliyev (`2603.20324`), He et al. (`2602.12583`) | Effective reasoning channels $K^*$ via eigenvalue entropy (`2602.03794`); single-round generate-then-select LLM pipelines (MoA vs. Self-MoA) and scalar judge selection bottleneck threshold $s^*$ (`2603.20324` — **zero** Geometric Triad, `procedural_score`, or `bridge_status`); DeGroot / Friedkin–Johnsen scalar LLM dialog simulation (`2602.12583` — **zero** Grassmannian reframing pivots, `Path-Length Anchor`, or 5-state Phase Machine) |
| **3. Deliberative Integrity, Conformity & Biased Consensus** | Kong et al. (`2612.03780`), Yang et al. (`2605.15343`), Hao et al. (`2606.00820`), Okawa (`2608.02827`) | DISSENT novelty decay & ECP, Bayesian Belief Engine `(a, u)` log-odds updates, conformity vs. evidence-shift transition taxonomy (`37%` self-flip baseline), and conformity-driven biased consensus phase transitions |
| **4. Silence, Stubbornness, Echo & Power Asymmetry** | Aranda et al. (`2410.19685`), Acemoglu et al. (`1009.2653`), Guo et al. (`guo2015_echo`), Danescu-Niculescu-Mizil et al. (`1112.3670`) | `SOM−` vs. `SOM+` silence carry-forward logic, stubborn agent networks, Hawkes Bayesian echo chamber model, and power-asymmetric lexical accommodation |

Every one of these 14 papers remains directly reproducible with SHA-256 receipts via `klens replicate <paper_id> --mode fast|active_source|full` and explorable via `klens monograph <paper_id>`.

### KLens Original Scientific & Systems Contributions Built Beyond Prior Art

- **Phantom-Center Multi-Cluster Residual Resolution & Full Geometric Disagreement Spectrum:** `0°` Aligned ↔ `90°` Substantive Orthogonal (`✦`) vs. Procedural Chair (`✧`, via `procedural_score`) ↔ `180°` Antipodal Contrarian (`▲`) ↔ Radial Outlier (`◆`).
- **15-Primitive Actor-to-Actor & Trajectory Geometric Taxonomy & 5-State Topological Phase Machine:** `radial_velocity`, `anchor_score`, `orbiter_score`, `spiral_score`, `pendulum_score`, `satellite_score`, `bridge_score`, `wedge_score`, `reframer_score` (Grassmannian principal angle), `shadow_score`, `vortex_score`, `goalpost_score`, `procedural_score`, room-level `Polytope` / `Shear` / `Limit Cycle`, Hungarian cross-round cluster migration tracking, and `WF Fit Conf` pairing.
- **Null Calibration, Applicability Conservation & Measurement-Theory Laws:** Within-trace round-shuffled null adaptive calibration (`--threshold-mode adaptive`), strict 3-way applicability conservation (`computed_active` / `computed_zero` / `hatched n/a`), the 11-point mask-immune congruence contract (`RANDOM_NULL` floor), LOTO global cone-centering + Q7 MDE `(Cohesion, Directionality)` phase plane, per-trace RMS hybrid NLI scaling ($r = 0.266$), and the strictly causal `<1 ms` streaming core + 4-track book diarizer.

---

## Stage 2 — What Curiosity Uncovered: 7 Empirical Discoveries & Elaborations

Bringing those 14 perspectives together on institutional deliberations (FOMC, SCOTUS, FDA AdCom, Senate hearings), historical debates, multi-LLM negotiations, 975 multi-backbone traces, 286 philosophical dialogues, and 4-language Rosetta Stone corpora sparked a series of deeper questions. Each empirical surprise motivated a cleaner mathematical formulation and a more expressive visual instrument:

| # | Empirical Discovery / Falsification | Evidence | What KLens Built Beyond the Papers |
| :-: | :--- | :--- | :--- |
| **1** | **Sparse Mask-Null Floor** | Random unit vectors (`RANDOM_NULL`) on real speaking masks scored raw Tier-1 `+0.831` and $K^*$ `+0.996` purely from sparse turn structure | Built the **11-Point Congruence Contract** (`klens.calibration.congruence`) leading with mask-immune metrics (`Cell Cos`, `Step Cos`, `RDM Mantel`) and enforcing a mandatory crimson dashed `RANDOM_NULL` ceiling on **Plate C3 (`congruence`)** |
| **2** | **Pooled Echo = 100% Simpson's Paradox** | Pooled lag-echo curves confounded speaker entry timing; origin-stratified primary philosophy showed $\alpha_{95\%} \le 0.5\%$ via Q7 MDE | Replaced pooled echo plots with **origin-stratified rows (`t = 1..4`)**, the **`(Cohesion, Directionality)` phase plane**, and **Agenda Provenance (*"Power Sets Agenda"*)** on **Plate C2 (`placebos`)** |
| **3** | **Honest Absence (`ADR-001`)** | `bridge_score` is structurally inapplicable on `56–69%` of traces (fewer than 2 multi-member factions); averaging it as `0.00` corrupts summaries | Introduced strict 3-way applicability separation (`computed_active` / `computed_zero` / `not_applicable`), Tier 1–3 calibration budgets, and **hatched Warm-Stone `n/a` cells** across **Plate X (`geometry`)** and **Plate C1 (`applicability`)** |
| **4** | **Procedural Chair vs. Substantive Dissent** | `90° Orthogonal` isolated `30/30` adversarial saboteurs *and* neutral procedural chairs (Chief Justice Roberts, Gov. Duke, Moderator Bonner) | Built `procedural_score` gating and split the 4-channel **Voice Glyph** into filled Aubergine `✦` (Substantive Orthogonal) vs. outlined Slate `✧` (Procedural Chair) across all 20 lenses and 3D Role Crowns |
| **5** | **Unsupervised Novelty $\neq$ Factual Truth** | Unsupervised `false_consensus_risk` achieved `AUROC 0.371` and `echo_ratio` `0.472` (truth saturates faster; Hao `37%` self-flip baseline) | Reframed `integrity` from naive red false-consensus alarms to **Warm Ochre `Evidence Saturation & ECP Audit`**, added **low-$R^2$ (`<0.25`) dashed ghost Voice Glyphs**, explicit **Stance Source provenance** (`NLI Explicit` / `Auto R1` / `SVD Fallback · Negation-Blind`), and paired **`WF Fit Conf`** beside every $T_{\text{cert}}$ |
| **6** | **Exchangeability & Finite-Sample Cliffs** | Single-trace rolling CP is non-exchangeable, and formal finite-sample $q_{1-\delta} = \infty$ whenever $n_{\text{cal}} < 9$ ($\delta = 0.10$) | Encoded exchangeability directly into stroke texture (**Solid Indigo Split CP** vs. **Dashed Warm Ochre Single-Trace Empirical**), surfaced `q_emp max (formal q = ∞)` explicitly, and added counterfactual contraction sensitivity curves for non-contractive $|\lambda_2| \ge 1$ |
| **7** | **Brittle Fixed Thresholds Across Domains** | Static thresholds failed across `d=30` vs. `d=768`, `N=3` vs. `N=25`, and short vs. long horizons | Built **`--threshold-mode adaptive`** (within-trace round-shuffled null $Z_{\text{null}}$ + top-decile/MAD with empirical floor) as the default while preserving **`--threshold-mode fixed`** for exact paper replication, audited on **Plate C4 (`encoder`)** |

---

## Stage 3 — First-Principles Architectural Expansion

To move KLens beyond offline post-hoc multi-LLM scripts into a general-purpose observatory for **any human dialogue, agent swarm, book, or live stream**, we built four original infrastructure layers:

1. **Domain-Neutral Immutable Core (`ADR-001`)**: Decoupled `InteractionState` (`spoken_mask <= present_mask`, `SilencePolicy.GATED`, `ExogenousShock` forcing) and dual-stream storage (`.klens.json` + read-only `Z.npz` sidecars for `<20ms` counterfactual simulations without mutating state).
2. **Strict Causal Streaming Core (`src/klens/causal_stream.py`)**: Append-only 4-track `CausalStreamLedger` (`assert_causal_safe()`), `AdaptiveMacroBeatScheduler` (prevents `P2` same-speaker turn-splitting artifacts), `ProcrustesOnlineProjector` (orthogonal sign-lock + Grassmannian `tectonic_shift > 25°` detection), `AdditivePotentialField` (`<1ms` vectorized Gaussian-mixture topography + golden-ratio hysteretic rescale + Hungarian persistent basin IDs), and **4-Phase Instrument Warm-Up** (`Genesis → Ignition → Full → Deep Dynamics`).
3. **4-Track Local Narrative & Book Diarizer (`src/klens/ingest/`)**: Generalizes KLens to novels, plays, and long-form narrative prose by separating `setting`, `character`, `event`, and `narrator` tracks (`narrator_mode="context_only"` vs. `"manifold"`) via pluggable `rules`, local `onnx`, and `local-llm` backends.
4. **Live `<60ms` WebSocket Observatory API (`src/klens/api/`)**: Dual-runtime REST/SSE/RFC-6455 WebSocket server (`klens serve` / `klens ui`, measured **0.96 ms median** 3-tier `StreamDelta` latency) with proactive **DISSENT Intervention Cards**, live `Z.npz` counterfactual `shortcut`, and the **Act 0 Corpus Atlas**.

---

## Stage 4 — The Unified Dual-Surface Archival Observatory (`ADR-003`)

Rather than scattering insights across 20 disconnected Matplotlib PNGs, KLens replaced **all 20/20 deliberation views** and added **5 Epistemic Bedrock plates (`C1–C5`)** on one shared zero-Matplotlib **Archival Observatory SVG** engine (`#FBF9F5` archival linen, 6-ink mineral palette, 3-voice editorial typography, Lupi 4-channel Voice Glyphs, Bremer polar geometry, Catalogtree hairline tables, Olah mechanistic guards, and Furnas 4-Fisheye DOI) powering two synchronized surfaces:

- **Surface A — The Observatory Workbench (`klens ui` / `--html`)**: Dark WebGL Three.js 3D Potential Wells (Hungarian Migration Arcs, diegetic Role Crowns, ECP desaturation, Limit-Cycle cone, full restored L0 right-rail telemetry) morphing seamlessly into all 20 warm Archival Paper L2 plates, Spoiler-Free Causal Curtain, Dual-Head Time-Slip, and Living Field Notes.
- **Surface B — The Interactive Narrative Monograph (`klens monograph`)**: Declarative `klens.story.v1` scrollytelling essays compiling deterministically into offline interactive HTML, retina SVG/PNG screenshots, and `1920×1080` H.264 walkthrough videos—covering all **14 canonical papers**, this **Origin-to-Observatory synthesis (`klens monograph origin`)**, and **any new user transcript or live stream**.
