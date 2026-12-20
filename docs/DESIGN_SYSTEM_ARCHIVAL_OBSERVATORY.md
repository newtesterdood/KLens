# ADR-003: The Archival Observatory — Unified Design System & Narrative Elaboration Specification

**Status:** Approved & Active Implementation Specification (Builds on ADR-001 and ADR-002)  
**Builds On:** [`docs/ARCHITECTURE_ADR.md`](ARCHITECTURE_ADR.md) (ADR-001), [`docs/ARCHITECTURE_FURNAS_API.md`](ARCHITECTURE_FURNAS_API.md) (ADR-002)  
**Visual Lineage:** Giorgia Lupi (*Data Humanism*) × Nadieh Bremer (*Celestial Custom SVG/Canvas*) × Catalogtree (*Swiss Statistical Broadsheets*) × Chris Olah / Anthropic (*Mechanistic Explorable Explanations*) × George Furnas (*Generalized Fisheye DOI*)

---

## 1. The Core Problem & Design Philosophy

An exhaustive audit of `src/klens/` reveals that **KLens already computes far more rigorous science than any conventional dashboard can legibly show**:

- **20 visualization styles** (8 Tier-A SVG/WebGL + 12 Tier-B Matplotlib),
- **15 Layer-2 higher-order geometric descriptors** + room topology (`polytope_topology`, `shear`, `limit_cycle`, Grassmannian frame rotation, round-shuffled permutation `null_z_scores`),
- **Full Koopman spectral physics** (`|λ₂..λ₅|`, Okawa secondary bifurcations, complex period radar, Henrici non-normality $\nu_F$, transient growth $\|K_{\text{sub}}^k\|_2$, learned 2D velocity field $\vec{v}(x,y)$ & divergence $\nabla\cdot\vec{v}$, walk-forward OOS error),
- **Conformal Koopman Certification** (Theorem 1, Corollary 1, Eq. 4–5 nonconformity, LOO perturbations, §IV-4 $\kappa(W)$ conditioning sweep, Theorem 2 decision margin $\hat{\rho}_{\text{CP}}$),
- **Deliberative Integrity** (DISSENT evidence novelty + margin + ECP, Hao et al. 4-way flip taxonomy, Belief Engine Bayesian `(u, a, R²)` & 5 archetypes),
- **Semantic Synthesis & Conic Orthogonality** (c-TF-IDF, NNLS $\sin(\theta_k^+)$ vs. lexical overlap, 5 dynamical faction roles, consensus weights),
- **And 5 completely unvisualized subsystems** currently trapped in Python objects, raw JSON, or CLI text:
  1. The **5-State Topological Phase Machine** (`Dissolution | Migration | Dissent | Factionalization | Convergence`) + Hungarian cluster migrations (`spectral.py`),
  2. The entire **`klens.calibration` Epistemic Audit suite** (Tier-1/2/3 descriptor invariance, 3-way applicability, LOTO `(Cohesion, Directionality)` placebo phase plane, Q7 $\alpha_{95\%}$ upper bound, 11-point Segmentation Congruence Gate, `T×T` RDM Mantel $\rho$, 3-seed `RANDOM_NULL` mask-null excess, `P1–P4` perturbations, Rosetta Stone),
  3. **Hybrid NLI Stance self-calibration telemetry** (`per_trace_rms`, achieved stance ratio, auto-selected Round-1 opposing anchor quotes, per-turn NLI confidence),
  4. **9 Real-Time `AlertMonitor` codes** + `REFRAMING_PIVOT` / `EVIDENCE_COLLAPSE_POINT` event provenance,
  5. **Multi-scene carry-forward resets & `ExogenousShock` markers** (`state.py`) + `CastFilter` / `narrator_mode` (`engine.py`).

### Progressive Narrative Elaboration (The Game-Design Principle)
Complex interactive worlds (*Outer Wilds*, *Return of the Obra Dinn*, *Homeworld*, *Hollow Knight*) expose deep interrelated mechanics without cockpit overload via four laws:
1. **Diegetic Seeds (Not Menu Buttons):** Every deeper mathematical phenomenon announces itself first as a physical, clickable cue inside the active 3D Observatory, Timeline, or Voice Glyph.
2. **Object Permanence Across Scales:** Transitions morph continuously (`280–420ms` FLIP + camera slerp) so 3D orbs become 2D Voice Glyphs at their exact screen coordinates and forecast cones unfold into conformal decay plates without breaking spatial orientation.
3. **Opt-In Guided Story Thread ("Field Notes"):** KLens automatically synthesizes **3–5 mathematically ranked Discovery Beats** for any loaded trace, book, or swarm, letting readers step through a playable documentary or break off freely at any click.
4. **Honest Epistemic Bedrock:** Every metric, verdict, and `Not Applicable` badge links directly down to its equation, null calibration, copyable CLI command, and live replication receipt.

---

## 2. The Unified Visual System: Archival Observatory

### 2.1 Four-Mind Synthesis & Mutual Veto Contract

| Design Voice | Primary Contribution | Non-Negotiable Veto |
| :--- | :--- | :--- |
| **Catalogtree** | Unboxed Swiss hairline grids (`0.75px` dividers, `1.8px` masthead), flush-left section kickers, tabular aligned KPI strips, multi-panel broadsheet density | Vetoes rounded SaaS card borders (`rx=10`), rainbow pill bloat, and misaligned axes across stacked panels |
| **Giorgia Lupi** | Universal **4-Channel Voice Glyph**, bespoke inline **"How to Read"** glyph primer keys, serif verbatim human marginalia, dignity for silence & hesitation | Vetoes anonymous uniform scatter dots that erase who spoke, how stubbornly they held, or what they actually said |
| **Nadieh Bremer** | Celestial polar astrolabes (`15°` ticks, concentric orbits), tapered starlight trajectory trails, curved Bezier leader lines & alluvial strands, radial density contours | Vetoes boxy rectilinear approximations of naturally angular, orbital, or flowing relational spaces |
| **Chris Olah / Anthropic** | Warm archival paper ground, 6-ink semantic mineral palette, mechanistic left→right causal diagrams, inline spark-glyphs embedded inside prose, cross-panel spotlighting | Vetoes decorative flourishes that obscure the causal chain `utterance → operator → spectrum → verdict` |

### 2.2 Dual-Surface Token Contract (`core/svg_dom.js` + `styles.css`)

- **Observatory Surface (3D WebGL Stage Only):** Deep astronomical slate `#0A0E17` canvas, subtle blueprint grid `#19243A`, luminous mineral emissives — reserved strictly for the 3D Potential Wells stage and its collapsible Corner Observatory PiP.
- **Archival Broadsheet Surface (All 2D Plates, Static CLI `--plot`, Printed PDF/SVG):**
  - Paper ground: `#FBF9F5` (warm archival paper; pure `#FFFFFF` active plot strata)
  - Inks: `#1C1B19` (charcoal primary), `#3B3833` (body), `#736D63` (secondary), `#9E978C` (ghost/faint)
  - Hairlines: `#1C1B19` (`1.8px` masthead), `#D9D2C5` (`0.75px` structural rules), `#ECE6DA` (`0.6px` internal grid)

### 2.3 Three-Voice Typographic Contract

| Epistemic Layer | Font Family | Role Across All 25 Views |
| :--- | :--- | :--- |
| **Human Voice** *(Lupi)* | `Noto Serif` (Regular & Italic) | Plate headlines, italic Dispute Axis subtitles, verbatim dialogue quotes, Context Track prose, NLI anchor excerpts |
| **Editorial Structure** *(Catalogtree)* | `Adwaita Sans` / `Inter` | Tracked uppercase section kickers (`A · SPECTRAL STABILITY`), speaker names, role labels, concise panel annotations |
| **Mathematical Telemetry** *(Olah)* | `JetBrainsMono NF` / `iA Writer Mono S` | Tabular numerals (`|λ₂|`, `q_{1-δ}`, `κ(W)`, `ΔS_ij`), round indices (`R1..RT`), equations, CLI commands, provenance citations |

### 2.4 One Invariant 6-Ink Mineral Semantic Grammar

| Mineral Ink | Paper Hex | Observatory Hex | Universal Meaning Across All 25 Plates |
| :--- | :--- | :--- | :--- |
| **Deep Viridian** | `#246B5A` | `#34D399` | Convergence, Consensus, Evidence-Grounded Shift, Cohesion, Certified Robust Margin, Tier-1 Pass |
| **Terracotta Vermilion** | `#BE3F32` | `#F87171` | Contrarian Opposition ($180^\circ$), Divergence, Echo Assimilation, Polarization ($-\Delta S_{ij}$), ECP / Breach Alert |
| **Warm Ochre** | `#B5761A` | `#FBBF24` | Reframing Pivot, Outlier, Isolation, Metastable Friction ($0.85 \le |\lambda_2| < 1$), $\kappa(W)$ Condition Bound, Limit Cycle |
| **Prussian Indigo** | `#2A5482` | `#60A5FA` | Koopman Operator, Conformal Calibration Envelope, Effective Channels $K^*$, Primary Majority Pole ($+\lambda_2$), Causal Physics |
| **Deep Aubergine** | `#6B427D` | `#C084FC` | **Orthogonal Dimension ($90^\circ$)**, Anchored Holdout ($a \ge 2.2$), Non-Normal Transient Growth, Off-Axis Novel Framing |
| **Warm Stone** | `#9E978B` | `#64748B` | Silence, Carry-Forward Ghost, Anchored Hold, Bystander Dimming (`15%` DOI), `Not Applicable` / `Sparse Zero` |

### 2.5 The Universal 4-Channel Voice Glyph (`core/glyphs.js`)

1. **Core Silhouette (Geometric Triad Role):** `●` Consensus, `▲` Contrarian ($180^\circ$), `◆` Outlier, `✦` 4-point Bremer Astrolabe Star for Orthogonal ($90^\circ$).
2. **Outer Concentric Arc (Prior Anchoring $a$ / Persistence):** Spans $42^\circ \to 350^\circ$ along a faint dotted track ring (open crescent = fluid updater; closed lock-ring = steadfast holdout).
3. **Luminous Radial Aura & Core Scale (Evidence Uptake $u$ / Velocity Decoupling):** Soft `8–16%` mineral halo + radius proportional to responsiveness/decoupling.
4. **Core Fill vs. Dashed Rim (Speech State at $t_{\text{now}}$):** Solid ink fill = active this round; hollow paper core + dashed rim = silent carry-forward (`SilencePolicy.GATED`).

---

## 3. The 5-Act Narrative Zoom Ladder

```mermaid
flowchart TD
    ACT0["ACT 0 · THE WORLD ATLAS\nMulti-Trace / Corpus Star-Chart\n(|λ₂| × K* × Integrity Risk)\n+ Cross-Corpus Calibration Summary"]
    ACT1["ACT I · THE 3D OBSERVATORY (Home Anchor)\nThree.js Potential Wells + Restored L0 Telemetry\n+ 5-State Topological Banner + Diegetic Anomaly Seeds\n+ Synchronized Context Track (Inline Voice Glyphs)"]
    ACT2["ACT II · HUMAN VOICES & COALITIONS\nVoice Dossier · Footprints · Ribbons · Envelopes\nDirected Paths + Marginalia · Alluvial Flow + Migrations\nTriad Astrolabe · Narrative (NNLS Conic) · 15-Dim Geometry · Leverage/Shortcut"]
    ACT3["ACT III · OPERATOR PHYSICS & CERTIFICATION\nConformal (Thm 1 / Cor 1 / §IV-4) · Spectral Rigor\nMulti-Mode Spectrum & Henrici ν_F · Koopman Vector Field Basins\nIntegrity & Belief Engine Atlas · Fields · Evolution · Telemetry · Diagnostic"]
    ACT4["ACT IV · EPISTEMIC BEDROCK & EXECUTABLE SCIENCE\nC1: Stability Tiers & 3-Way Applicability\nC2: LOTO Causal Echo & Placebo Phase Plane\nC3: Segmentation Congruence & Mask-Null Audit\nC4: Hybrid NLI Stance & Self-Calibration Inspector\nC5: 10-Paper Executable Provenance, Alerts & Replication"]

    ACT0 -->|"Dive into star (camera plunge)"| ACT1
    ACT1 -->|"Click Orb / Pair / Basin / Migration Arc"| ACT2
    ACT1 -->|"Click Forecast Cone / |λ₂| / Alert Pulse / ECP Crack"| ACT3
    ACT2 -->|"Click Operator Metric / Cross-Lens Trigger"| ACT3
    ACT1 -->|"Click Citation / NLI / Adaptive / Tier Tag"| ACT4
    ACT2 -->|"Click 'Not Applicable' / Null Z / Paper Stamp"| ACT4
    ACT3 -->|"Click Conditioning Flag / Split-CP Mode / Paper Stamp"| ACT4
```

---

## 4. Diegetic Seeds & Physical Morph Choreography

### 4.1 Diegetic Seed Grammar

| Underlying KLens Research Phenomenon | Diegetic Visual Cue in Act I (3D Observatory / Timeline / Glyph) | Natural Emergence Target (On Click) |
| :--- | :--- | :--- |
| **Topological Phase (`Migration` / `Dissolution` / `Factionalization`)** | Animated hairline phase band + glowing **dashed Hungarian migration arc** leaping between basin wells | **Alluvial Flow (`flow`)** spotlighting that round & speaker's lineage strand |
| **Contrarian ($180^\circ$) or Orthogonal ($90^\circ$, MAD $Z \ge 1.5$)** | Speaker orb carries a **Terracotta chevron crown** (`▲`) or **Aubergine 4-point star halo** (`✦`) + plumb beam | **Polar Triad Astrolabe (`triad`)** with SVD dispute axis rotating horizontal |
| **Grassmannian Frame Rotation (`Reframer`)** | Subtle **horizon grid tilt pulse** + ochre compass-arc flash at rotation round $\theta(t)$ | **Higher-Order Geometry Folio (`geometry`)** scrolled to Grassmannian $\theta(t)$ |
| **Higher-Order `Bridge` / `Wedge` / `Orbiter` / `Pendulum`** | `Bridge`: catenary tether across $\ge 2$ non-singleton wells. `Wedge`: crimson fault crack between split peers. `Orbiter`/`Pendulum`: orbital/oscillation wake ring | **Higher-Order Geometry Folio (`geometry`)** highlighting 15-primitive signature + `Z_null` |
| **Limit Cycle ($\text{Im}(\lambda) \neq 0$) or Henrici Non-Normality ($\nu_F$)** | 3D forecast cone twists into an **ochre helical ribbon** (`T = 9.9r`) or **bulges transiently outward** | **Multi-Mode Spectrum Plate (`spectrum`)** unfolding $|\lambda_2..\lambda_5|$, period radar, $\|K_{\text{sub}}^k\|_2$ |
| **Koopman Velocity Field & Repellers** | Subtle toggleable floor streamlines around active basin rims | **Koopman Vector Basins (`basins`)** tilting flat into $\vec{v}(x,y)$, $\nabla\cdot\vec{v}$, and $v_{\text{rad}}(r)$ |
| **Conformal Non-Contractive / §IV-4 Spurious Conditioning** | 3D forecast cone shifts to **shattered crimson envelope** + amber `κ(W)` pulse on masthead `|λ₂|` | **Conformal Certification (`conformal`)** unfolding Corollary 1, counterfactual $\rho$, and $D$-sweep |
| **DISSENT Evidence Collapse Point (`ECP`) / False Consensus Risk** | Basin saturation **drains toward pale warm stone** as orbs converge + crimson timeline fracture tick | **Deliberative Integrity & Belief Engine Atlas (`integrity`)** centered on ECP & Echo bars |
| **NNLS Conic False-Consensus ($\sin\theta_k^+$ high despite lexical overlap)** | Overlapping orbs display an **internal opposing dipole bar** inside their shared basin | **Narrative & Conic Synthesis (`narrative`)** spotlighting $\sin(\theta_k^+)$ vs. lexical overlap |
| **Keystone Diversity Leverage ($\Delta K^{*(-i)}$ / Lead-Lag $L_{ij}$)** | Directional influence chevrons (`i → j`) on ally tethers + `"What if removed?"` ghost toggle on Voice Card | **Keystone Leverage & Counterfactual Shortcut (`leverage` + `shortcut`)** |
| **Exogenous Shock / Scene Boundary (`state.py`)** | Vertical **curtain seam** on Fisheye Timeline (`Scene 2`) or radial ripple across 3D terrain (`Shock`) | **Synchronized Context Track** scrolled to prose/tool-call block + scene cast delta |
| **Hybrid NLI Stance Calibration / Low Diarization Confidence** | `NLI` calibration dial in masthead; dotted underline on low-confidence Context Track quotes | **Epistemic Bedrock (`C4` Encoder Inspector)** showing Round-1 anchors, `per_trace_rms`, or patch UI |
| **Citation Stamp (`2610.28285`) or `"Not applicable"` Badge** | Mono superscript paper stamp on any panel kicker or warm-stone `N/A` badge | **Epistemic Bedrock (`C1–C5`)** opening equation, null proof, and live replication |

### 4.2 Five Physical Morph Choreographies (`280–420ms`, `prefers-reduced-motion` compliant)

1. **Camera Tilt-to-Flat (`dynamics` ↔ `paths`, `basins`, `fields`, `evolution`)**: Camera slerps `Iso → Top`, dark terrain contours cross-veil into archival paper, 3D orbs FLIP into SVG Voice Glyphs at identical `(x, y)`, and live 3D docks into collapsible Corner Observatory PiP.
2. **Axis-Lock & Radial Bloom (`dynamics` ↔ `triad`, `footprints`, `envelopes`)**: SVD Dispute Axis `v₁` illuminates and rotates horizontal; astrolabe orbits expand from centroid while orbs glide along Bezier arcs onto `(θ, d_local)`.
3. **Horizontal Time Unroll (`dynamics` ↔ `flow`, `ribbons`, `narrative`)**: 3D basin columns flatten and expand across `R1..RT`; orbs stretch into colored Bremer alluvial strands locked directly above the `K*(t)` rail.
4. **Spectral Unfold (`dynamics` ↔ `conformal`, `rigor`, `spectrum`, `integrity`, `geometry`, `leverage`, `shortcut`)**: The clicked L0 rail spark-chart or forecast cone expands via shared-element FLIP into Panel A of the Archival plate while supporting panels cascade along hairline dividers.
5. **Guided Story Thread ("Field Notes")**: Auto-synthesizes **3–5 mathematically ranked Discovery Beats** per trace (`Beat 1/5 · Next Discovery →`), chaining the exact spatial morphs, playhead seeks, Voice Glyph spotlights, and serif marginalia notes while permitting instant free-form exploration at any moment.

---

## 5. Streaming Dialogue & Unfolding Narrative Architecture

Live streaming dialogue (multi-agent swarms, real-time meetings, WebSocket feeds) and unfolding narrative (reading a novel, play, or transcript scene-by-scene without spoilers) require causal, non-retrospective mechanics built directly into the design system:

### 5.1 Procrustes-Locked Causal Manifold & Tectonic Reframing
- **Sign & Orientation Stability:** Once `n_spoken >= 4`, KLens fixes a causal basis $P_{t_0}$ and aligns every subsequent basis update via **Orthogonal Procrustes** ($R_t = \arg\min_{R^T R=I} \|P_t R - P_{t-1}\|_F$), preventing axis sign-flips or orb teleportation while preserving `ADR-001 assert_causal_safe()` (zero future peeking).
- **Tectonic Shift Waves:** When a true Grassmannian reframing pivot occurs ($\Delta\theta > 25^\circ$), the terrain performs a `600ms` tectonic wave with an ochre compass ripple (`NEW AXIS EMERGING · Δθ = 38°`), making basis rotation an expressive physical event.
- **Causal vs. Retrospective Toggle:** Live sessions display `● LIVE · CAUSAL (t = k)`; once sealed into an immutable `.klens.json` + `Z.npz` archive, users can toggle between **Causal Stream History** and **Retrospective Hindsight**.

### 5.2 Four-Phase Instrument Warm-Up (*Fog of War — Not Yet Computable Is Not Zero*)
- **Phase I — Genesis (`t = 1..2`):** Context Track prose, initial orbs, raw spread $D(t)$, and R1 NLI auto-anchors active; higher operators veiled in dotted Warm Stone (`Calibrating · 2/4 rounds`).
- **Phase II — Ignition (`t = 3..4`):** Koopman $|\lambda_2|$ locks on, 3D Forecast Cone unfurls from centroid, terrain wells carve downward, Polar Triad and DISSENT novelty ignite.
- **Phase III — Full Telemetry (`t >= 5`):** Walk-forward OOS, rolling Conformal $q_{1-\delta}$, Hao move taxonomy, Belief Engine Voice-Glyph anchoring arcs (solidifying with $R^2$), and Layer-2 geometry activate.
- **Phase IV — Deep Dynamics (`t >= 8` or Multi-Scene):** Multi-mode $|\lambda_3..\lambda_5|$, complex period radar (limit cycles), Henrici transient growth $\nu_F$, and cross-scene cast handoffs unlock.

### 5.3 Dual-Head Temporal Cursor ("Time-Slip" DVR)
- **Live Edge (`t_now == t_live`, `● LIVE`):** Smooth `450ms` critically damped spring orb updates, incremental well deepening, live serif Context Track streaming.
- **Detached Investigation (`t_now < t_live`, `INSPECTING R7 · +3 LIVE`):** Clicking any past turn or 2D Archival Plate anchors the view at `t_now` while the Fisheye Timeline's right-hand frontier continues accumulating live pips for pivots, migrations, and alerts; 1-click `Jump to Live ●` glides smoothly across the intervening trajectory.

### 5.4 Live Agent Swarm vs. Spoiler-Free Unfolding Narrative
- **Live Dialogue / Agent Swarm (`WS /api/v1/streams/{session_id}`):** Agents pulse an ochre thinking/tool-call orbit while executing (`kind="tool_call"`), shoot an ink filament into their target basin on commit, and surface proactive **Live Intervention Cards** whenever `FALSE_CONSENSUS_RISK`, `CONFORMAL_DEADLINE_BREACH`, or `DIVERGENT_DYNAMICS` fires (linking DISSENT adaptive control directly to live `shortcut` counterfactuals).
- **Unfolding Narrative (`Spoiler-Free Stream Mode` & 4-Track Narrative Model):**
  1. **Four Parallel Video-Style Embedding Tracks:** Separates **(a) Setting & World Landmarks** (stable geographic/world anchors on the terrain floor), **(b) Character Voice Tracks** (moving relative to both peers and setting/event anchors), **(c) Event / Shock Track** (discrete plot/ruling impulses embedded separately so *where an event lands* is measurable apart from *how characters narrate it*), and **(d) Narrator Track** (`context_only` prose vs. toggleable `Narrator Overlay` revealing free indirect discourse when converging on a character vs. ironic/unreliable narration when remaining orthogonal).
  2. **Spoiler-Free Causal Curtain** veils all rounds $> t_{\text{now}}$ on the Fisheye Timeline (chapter/act ticks only; zero leaked future verdicts or terminal cluster names).
  3. **Scene-Curtain Cast Handoffs (`scene_boundaries`):** Departing characters fold cleanly into marginalia (`Offstage · Last seen Sc. 2`) while entering characters materialize on the linen terrain — zero phantom orbs.
  4. **Living Field Notes (*"Ship Log Updated"*):** Discovery Beats emerge at the exact turn they crystallize rather than spoiling the ending upfront.

### 5.5 Three-Tier Incremental `StreamDelta` Protocol (`< 60ms` Turn Latency)
1. **Tier 1 · Turn Fast Path (`< 60ms`):** Encode only the new turn (`1` ONNX + optional `1` NLI pass), Procrustes project, update $D(t)$, $r(t)$, $K^*(t)$, and DISSENT novelty → emit `< 4 KB` `StreamDelta` WS frame.
2. **Tier 2 · Round Commit Path (`< 150ms`):** Update causal RFF EDMD, rolling conformal quantile, Hungarian migrations, topological state, `AlertMonitor`, and Living Field Note check → emit `RoundTelemetryDelta`.
3. **Tier 3 · Async Deep Audit:** Background 40-shuffle `geometry` null calibration, §IV-4 6-size RFF sweep, and LOO `leverage` transfer matrix without blocking live frames.

---

## 6. Paper-by-Paper Interpretive Semantics & Epistemic Visual Guards

Grounded in KLens's real-app replications (272+400 benchmark debates, 975-trace × 4-backbone congruence, 286-trace philosophy corpus, 4-language Rosetta Stone, and controlled placebo audits), every paper and empirical discovery enforces a concrete **Visual Interpretive Guard** in the Archival Observatory grammar:

| Paper / Discovery | Empirical Truth from KLens Replications | Naive Reading Trap | Harmonized Visual Idiom |
| :--- | :--- | :--- | :--- |
| **1. Khan & Dey (`2608.05956`)** | Walk-forward EDMD wins **93.8–97.1%** of 272 traces; non-normal $\|K_{\text{sub}}^k\|_2$ can bulge `>1.0` despite $\|\lambda_2\|<1$; `λ₂` loadings track bilateral bargaining (`mean GT rank 3.53`), not 3rd-party saboteurs. | Assuming monotone decay when $\|\lambda_2\|<1$, or calling top `λ₂` loader "rogue." | Overlay exact **Aubergine $\|K_{\text{sub}}^k\|_2$** over dashed Indigo $\|\lambda_2\|^k$ with Ochre **Transient Overshoot Dome**; pair $T_{\text{cert}}$ with `WF Fit Conf`; label Panel B *"Bilateral Mode Tug-of-War."* |
| **2. Dey & Marchetti (`2610.28285`)** | Split CP gets **91.75%** pooled coverage vs **7.0%** for $C=1$, `1.16–1.56×` tighter than $\kappa(W)$ (which under-covers `74–82%` on MALLM). Thm 2 rises `0% → 28.8%` only under cross-session `split_cp_sessions` + NLI. | Treating single-trace non-exchangeable bands as formal $1-\delta$ guarantees, or hiding `q_exact = ∞` at $n<9$. | **Solid Indigo (`SPLIT CP`) vs Dashed Ochre (`SINGLE-TRACE EMPIRICAL`)** envelope borders; flag `q_exact = ∞`; show **Counterfactual $\rho$-Sensitivity** when $\|\lambda_2\|\ge 1$; badge Thm 2 calibration mode. |
| **3. Bakker (`2506.15589`)** | Multi-agent coupling amplifies transient growth; static mean-trajectory clustering blurs mid-debate side-switchers. | Masking fast defections inside blurred macro-centroid averages. | **Dual-Scale Split Rail** (`N≥12` / `--hierarchical`): Macro Faction Spectrum above aligned Micro Residuals + **Hungarian Migration Arcs**. |
| **4. Yang et al. (`2602.03794`)** | Human $K^*=3.58\text{–}5.85$ vs LLM `1.28–3.16`; matched neg AUROC **`0.858`**. Narrow-cone BGE crushes Plato $K^*$ `6.59→2.38`; `RANDOM_NULL` gets $K^*$ $\rho=+0.996$ from headcount. | Comparing raw uncentered $K^*$ across different backbones or cast sizes. | Pair $K^*$ with **`K* / N_active` Utilization Gauge**, backbone stamp, and backbone-matched reference band; unify LOO $\Delta K^*$ (`+` = Diversity Keystone). |
| **5. Maryanskyy et al. (`2603.20324`)** | `orthogonal_z` hits **100% (30/30)** adv saboteurs (`AUROC 0.930`); `d=30` Contrarian hits FOMC `{Kocherlakota, Plosser}` (`2/2`), but fixed `-0.60` drops to `0/25` at `d=300`. Human `90°` often flags chairs (`Bonner`, `Hymes`). | Moralizing `90° Orthogonal` as "saboteur," or missing consensus-mimicking wolves (`Game_203`). | **Split Orthogonal Glyph by `procedural_score`:** Filled Aubergine star **`✦`** (*Substantive Off-Axis*) vs Outlined Slate compass rose **`✧`** (*Procedural Chair*); show adaptive MAD vs fixed cutoff on rim. |
| **6. Kong (`2612.03780`) & 8. Hao (`2606.00820`)** | **ECP PASS:** `hybrid_onnx` + adaptive $\tau$ triggers ECP on **78%** of MALLM (med R5), keeping `81.0%` acc & saving **`18.4%`** tokens. **EPISTEMIC LIMIT:** Unsupervised `FCR` (`0.371`) and `echo_ratio` (`0.472`) **cannot detect factual error** (truth saturates faster; 37% self-flip baseline). | Reading red `"False-Consensus Risk"` / `"Echo Assimilation"` as factual error or harmful conformity. | Reframe Panel A as **`Evidence Saturation & ECP Audit`** (Warm Ochre); label Panel B **`Novel-Evidence vs. Low-Novelty Convergence`** with explicit hairline verifier/self-reflection footnote. |
| **7. Yang et al. (`2605.15343`)** | BoW **FAIL** (`post r=0.099`) → `hybrid_onnx` NLI **PASS** (`pre +0.567`, `post +0.491`, `RMSE 0.425`, zero oracle); within-session mean $R^2=0.11\text{–}0.16$; DeBERTa polarity asymmetry on rewording. | Over-reading low-$R^2$ `(u, a)` points or negation-blind SVD fallback stances. | Badge **Stance Source** (`NLI Explicit | Auto Anchors | SVD Negation-Blind`); **dim low-$R^2$ (`<0.25`) glyphs into dashed outlines**; overlay predicted $\hat{s}_i(t)$ on click. |
| **9. Okawa (`2608.02827`) & 10. He (`2602.12583`)** | Homogeneous low-$T$ swarms converge fastest when locking into bias; ungated silent carry-forward fabricated `Anchor=1.0`. | Coloring fast low-diversity lock-in Viridian green, or crediting silent speakers as Anchors. | **2D Convergence Verdict:** Fast + diverse = **Viridian** (`Grounded`); Fast + collapsed $K^*$/novelty = **Warm Ochre** (`Lock-In Risk`); **tapered Bremer chords** for asymmetric $L_{ij}$; $\ge\lceil 0.5T\rceil$ gate for `Anchor`. |
| **11. Aranda et al. (`2410.19685`)** & **12. Acemoglu et al. (`1009.2653`)** | Formalized `SOM−`/`SOM+` silence equilibria and stubborn-agent ergodic fluctuations; drove `SilencePolicy.GATED` + read-only `Z_cf` and observed-speech gating on `Anchor`. | Treating silence as invisible preprocessing or letting 1-turn silent ghosts impersonate stubborn anchors. | Solid Voice Glyph core (`spoken`) vs **hollow dotted Warm-Stone rim (`SOM+` silent carry-forward)**; strict $\ge\lceil 0.5T\rceil$ spoken gate for closed `Anchor` lock-rings. |
| **13. Guo et al. (AISTATS 2015)** & **14. Danescu-Niculescu-Mizil et al. (`1112.3670`)** | Motivated SCOTUS/FOMC Hawkes accommodation & power/agenda testing; KLens falsified universal dense Hawkes decay (Simpson's Paradox, `α_95%≤0.5%`) while surfacing *"Power Sets Agenda"* (`analyze_agenda_provenance`). | Plotting pooled lag echoes without origin stratification or equating null same-topic echo with absent agenda power. | Plate `C2` pairs **Origin-Stratified Rows (`t=1..4`)** + **Two-Axis `(Cohesion, Directionality)` Plane** + **Q7 `α_95%` ruler** + **Agenda Provenance** panel. |
| **Foundational Lineages** *(Koopman/Mezić/Brunton/Rahimi–Recht/Williams/Klus; DeGroot/FJ/HK/Moscovici; Kriegeskorte RDM/Mantel; Furnas 1986)* | Core mathematical, minority-conversion, mask-immune RSA/RDM, and fisheye DOI foundations of KLens. | Disconnecting modern arXiv diagnostics from classical dynamical-systems and HCI ancestry. | Indexed in **`C5 · Provenance`** under a dedicated **Foundational Lineage Rail** linking every plate to its classical origin. |
| **A–D. KLens Empirical Calibration Suite** | `per_trace_rms 0.266` rescues `8/13` (`T1 7/7`) before `0.35` cliff; `bridge` applicable on only `31–44%` (`584/975` leaks cured); unit-sphere `Orbiter` needed `Z_null≥1.65`; pooled echo was **100% Simpson's Paradox** (`α_95%≤0.5%`); `RANDOM_NULL` hits Tier-1 **`+0.831`** on sparse grids; `P2` breaks `orbiter`. | Showing `0.00` for `n/a`, pooled lag echoes, or raw cross-lingual Tier-1 without mask-null ceiling. | `C4` **Pareto Leverage Ruler** + R1 anchors; hatched Warm-Stone **`n/a`** cells + `★ Z_null` pips; `C2` **Origin-Stratified Rows + `(Cohesion, Directionality)` Plane + Q7 MDE ruler**; `C3` **crimson dashed `RANDOM_NULL` floor** + mask-immune primary triad (`Cell Cos`, `Step Cos`, `RDM Mantel`) + `P1–P4` radar. |

### 5.6 First-Principles Root Redesigns (Two Parallel Surfaces & Unbounded Streams)
Supporting **two parallel surfaces** — **Surface A (The Observatory Workbench)** and **Surface B (Interactive Paper/Narrative Monograph & Video Compiler via `klens.story.v1`)** — alongside genuine **emergent real-time streams** establishes five foundational contracts:
1. **Composable Atomic Panels (`core/panel_engine.js`):** Every lens exposes individual atomic panel renderers (`renderPanel(id, data, rect)`) plus a full broadsheet compositor, powering Surface A, Surface B scrollytelling essays, static `--plot` figures, and choreographed MP4/WebM walkthrough videos from one codebase.
2. **Append-Only Causal Event Ledger (`causal_stream.py`):** Open cast $N(t)$ and 4 narrative tracks append monotonically by `(seq, speaker_uid)` while exposing read-only `InteractionState` causal slices preserving ADR-001 invariants.
3. **Continuous Additive Potential Field:** Replaces turn-by-turn K-Means refitting with an additive kernel density potential $V(x, z; t) = -\sum w_k \exp(-\|p - \mu_k\|^2 / 2\sigma^2)$ (`< 1ms` per turn) plus topological watershed birth/persistence so basins physically crater out of the terrain without jumping cluster IDs.
4. **Keyed 3-Layer Stateful Scene Graph (`FrameLayer` / `InkTrailLayer` / `EntityLayer`):** Eliminates stateless `innerHTML` teardown; `FrameLayer` rescales hysteretically (`1.0 → 1.5 → 2.25`), `InkTrailLayer` appends strictly forward, and `EntityLayer` springs keyed entities (`spk:<uid>`) smoothly in place (60 FPS live DOM + single-shot virtual DOM SVG export).
5. **Dual-Clock Time (`Micro-Turns` vs. `Adaptive Macro-Beats`) + Sliding Spectral Windows:** Decouples `<60ms` turn arrival from speaker-return quorum macro-beats (preventing `P2` unilateral turn-splitting artifacts) and supports sliding causal Koopman windows (`W = 15..30` beats) alongside cumulative EDMD.

---

## 7. Complete 25-Plate Coverage Matrix (Zero Orphaned Science)

### 7.1 The 20 Analytical Plates
1. `dynamics` *(Act I · Space)* — 3D Potential Wells + restored L0 telemetry + **Topological State Banner & Hungarian Migrations** + Diegetic Seeds + Context Track with inline Voice Glyphs.
2. `paths` *(Act II · Space)* — 4-panel Archival broadsheet (basin contours, concept stars, tapered paths + Voice Glyphs, drift, `K*(t)` + similarity, serif marginalia).
3. `footprints` *(Act II · Voices)* — Overlap-ordered polar silhouettes (`H`/`Δ`, orthogonal ring, inline concept + PC3 `z` labels).
4. `triad` *(Act II · Tensions)* — Celestial Polar Astrolabe + Lupi Voice Glyphs + $\lambda_2$ Tug-of-War + Round Evolution Matrix.
5. `flow` *(Act II · Tensions)* — Per-speaker mineral alluvial strands + inline rich faction boxes + Hungarian migration markers + aligned `K*(t)`.
6. `conformal` *(Act III · Certify)* — Theorem 1 decay + Median `q₅₀` + Corollary 1 $\widehat{T}_{\text{CK}}(\varepsilon)$ + counterfactual $\rho$ + Eq. 4–5/LOO + §IV-4 $\kappa(W)$ sweep.
7. `rigor` *(Act III · Certify)* — Causal $|\lambda_2(t)|$ + Unit Disk + Walk-Forward OOS + Full-D isolation heatmap + full `N×N` numeric $\Delta S_{ij}$.
8. `integrity` *(Act III · Certify)* — Dual-axis DISSENT novelty/margin + ECP + Hao taxonomy + **Belief Engine Voice-Glyph Atlas `(a, u)`** + stance trajectories + Theorem 2 $\hat{\rho}_{\text{CP}}$.
9. `geometry` *(Act II · Voices — Tier-B → Tier-A)* — Complete 14-column Layer-2 matrix (including `radial_velocity`, `spiral`, `effective_rank`, `N/A` gating, `★ Z_null`), velocity plane, Grassmannian $\theta(t)$ + per-round sparklines, `polytope_topology`, `shear`, `limit_cycle`.
10. `spectrum` *(Act III · Certify — Tier-B → Tier-A)* — $|\lambda_2..\lambda_5|$ waterfall + Okawa bifurcation warnings + complex period radar + Henrici $\nu_F$ & transient growth $\|K_{\text{sub}}^k\|_2$.
11. `basins` *(Act III · Space — Tier-B → Tier-A)* — Learned 2D Koopman velocity field streamlines $\vec{v}(x,y)$ + divergence $\nabla\cdot\vec{v}$ + $v_{\text{rad}}(r)$ + 1-step quiver.
12. `leverage` *(Act II · Tensions — Tier-B → Tier-A)* — Unified-sign LOO Keystone Quadrant ($\Delta|\lambda_2| \times \Delta K^*$) + directed lead-lag transfer $L_{ij}$.
13. `narrative` *(Act II · Tensions — Tier-B → Tier-A)* — Asymmetric influence/concession + phase portrait + **NNLS conic $\sin(\theta_k^+)$ vs. lexical overlap** + full `DeliberationTopicSynthesis` faction roles.
14. `shortcut` *(Act II · Tensions — Tier-B → Tier-A + API)* — Counterfactual centroid-blending shortcut + live `Z.npz` speaker-drop & range-slice ghost trajectories.
15. `fields` *(Act III · Space — Tier-B → Tier-A)* — PC1×PC2 topographic fields + PC1×PC3 orthographic elevation + exact full-$d$ overlap $\Omega$ & angle $\theta^\circ$.
16. `envelopes` *(Act II · Voices — Tier-B → Tier-A)* — 3D translucent positional commitment membranes + overlap $\Omega$ + sharpness-vs-shift scatter.
17. `ribbons` *(Act II · Voices — Tier-B → Tier-A)* — PC3-ordered vertical commitment spines + volumetric overlap vs $K^*(t)$.
18. `evolution` *(Act III · Space — Tier-B → Tier-A)* — Chronological spatial filmstrip (`R1..RT`) with faction hulls & topological phase stamps.
19. `telemetry` *(Act III · Certify — Tier-B → Tier-A)* — 4-quadrant executive Koopman summary featuring 3-step forward trajectory projection.
20. `diagnostic` *(Act III · Space — Tier-B → Tier-A)* — Terminal cosine similarity heatmap + full formatted semantic faction synthesis dossier.

### 7.2 The 5 Epistemic Bedrock & Calibration Plates (Act IV)
21. **`C1 · applicability`**: All 14 descriptors grouped by stability tier (`tier1_dense_core`..`tier3_sparse`), 3-way applicability (`computed_active | not_applicable | sparse_zero`), percentiles, `MAD Z`, and round-shuffled `null_z_scores`.
22. **`C2 · placebos`**: LOTO innovation echoes (`fwd` vs `time-reversed` vs `matched-topic cross-trace`), bootstrap 95% CIs, origin-round stratification (`t=1..4`), two-axis `(Cohesion, Directionality)` phase plane, Q7 `implied_alpha_95_upper_bound`, and Agenda Provenance.
23. **`C3 · congruence`**: 11-point Segmentation Congruence Gate, `EditionSensitivityTier`, `mask_jaccard`, `T×T` RDM Mantel $\rho$, 3-seed `RANDOM_NULL` mask-null excess, `P1–P4` perturbation curves, and Multilingual Rosetta Stone congruence.
24. **`C4 · encoder`**: All 7 backbones (4 English + 3 multilingual), `int8` vs `fp32` batch-invariance note, `per_trace_rms` self-calibration telemetry, Round-1 auto-selected anchor excerpts, per-turn NLI confidence matrix, `SilencePolicy.GATED` / `scene_boundaries` / `CastFilter` / `narrator_mode`.
25. **`C5 · provenance`**: All **14 primary papers** (`10` core + `2410.19685`, `1009.2653`, Guo et al. 2015, `1112.3670`) + **4 classical lineages** with equation & module links, live 9-code `AlertMonitor` feed, validated `Copy CLI`, and 1-click `active_source | fast | full` replication with `.replication.json` receipts.

---

## 8. Prerequisite Hygiene Fixes & Phased Rollout

### Prerequisite Audit Hygiene Fixes
1. Unify LOO $\Delta K^*$ sign between `bundle.py:821` and `vis_leverage.py` (`k_star_full - k_star_drop`).
2. Fix `[object Object]` rendering in `lens_strip.js:290-303` (`descriptor_applicability` & `descriptor_tiers`).
3. Remove ghost `--speaker`/`--range` flags from `state.js:buildCliCommand()` (or wire real CLI parity).
4. Expose all 7 backbones in `cli.py:751` help text and unify package version (`0.2.0`).
5. Wire `topological_state`, `agent_migrations`, structured `alerts`, `hybrid_nli_telemetry`, `deliberation_synthesis`, `CastFilter`, and `narrator_mode` into `bundle.py` & `cli.py`.

### Rollout Waves (5-Wave Sequence)
- **Wave 1 (Root Primitives, Hygiene & Keyed Atomic Foundation):** `CausalStreamLedger` + Dual-Clock Adaptive Macro-Beats + `ProcrustesOnlineProjector` + `AdditivePotentialField` + 4-phase warm-up (`causal_stream.py`); `ARCHIVAL_THEME` in `core/svg_dom.js`, shared `core/glyphs.js`, Keyed 3-Layer Atomic Panel Engine (`core/panel_engine.js`); fix all 5 audit bugs; expand canon to 14 primary papers + 4 lineages; wire `topological_state`, `agent_migrations`, structured `alerts`, `hybrid_nli_telemetry`, `deliberation_synthesis`, and `--max-speakers`/`--narrator-mode`.
- **Wave 2 (Surface A — Tier-A Archival Workbench, Diegetic Seeds & Unfolding Narrative UX):** Upgrade all 8 Tier-A lenses into atomic keyed Archival Observatory plates with Section 6 epistemic visual guards; add inline Voice Glyphs in Context Track, Topological Banner, Hungarian Migration Arcs, Diegetic Anomaly Seeds, 4-Phase Instrument Warm-Up, Spoiler-Free 4-Track Narrative Curtain + Living Field Notes, Dual-Head Time-Slip cursor, and FLIP/camera morph choreography.
- **Wave 3 (Complete 20/20 Matplotlib-Free Migration):** Port all 12 Tier-B styles to atomic keyed Archival Observatory SVG and refresh all `31/31` `assets/vis/` figures cleanly.
- **Wave 4 (Surface B — Interactive Narrative Monograph, 14-Paper Replication Showcase & Video Compiler):** Ship `klens.story.v1` scrollytelling essay surface (both self-contained offline HTML and live API-backed), deterministic Archival storyboard-to-video (`ffmpeg`) & screenshot compiler, `C1–C5` Epistemic Bedrock plates, and 14 living paper-replication walkthroughs (using original datasets + accepting any new user transcript/stream).
- **Wave 5 (Live `StreamDelta` WebSocket Server, Act 0 Corpus Atlas & 4-Track Book Diarizer):** Ship 3-tier `<60ms` `StreamDelta` over `WS /api/v1/streams/{session_id}`, live `Z.npz` counterfactual `shortcut`, proactive DISSENT Intervention Cards, Scale-0 Act 0 Corpus Atlas, and `klens.ingest` 4-track local book diarizer.
