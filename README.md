# KLens: Koopman Spectral Consensus Workbench & Trace Analysis Platform

**KLens** is an experimental research platform and trace analysis workbench developed to investigate whether **Koopman Operator Theory** can decode the latent dynamical geometry of multi-party discussion—enabling real-time tracking of text-based debate, issue emergence, faction crystallization, and consensus resolution.

---

### The Paradigm: Pointing the Lens at the Mirror

Recent foundational research has introduced rigorous mathematical frameworks to certify collective reasoning and model diversity in artificial multi-agent systems:
* **Khan & Dey (2026)** ([arXiv:2608.05956](https://arxiv.org/abs/2608.05956)) introduced Koopman spectral certification, state-centering, and Random Fourier Feature lifting to bound consensus deadlines in multi-agent networks.
* **Yang et al. (2026)** ([arXiv:2602.03794](https://arxiv.org/abs/2602.03794)) proved that massive agent swarms suffer from diminishing returns and collapse into a small number of effective reasoning channels (factions).
* **Maryanskyy et al. (2026)** ([arXiv:2603.20324](https://arxiv.org/abs/2603.20324)) established the selection bottleneck, proving that unresolved contrarian disagreements stall decision pipelines.

**KLens was built to point the lens made possible by their research directly back at the mirror.** Rather than treating discussion as static textual outputs, KLens treats deliberative processes—across synthetic LLMs, human deliberation traces, and hybrid human-AI debates—as continuous-time nonlinear dynamical systems. By projecting non-linear belief trajectories into an observable Hilbert space, KLens investigates whether operator spectra can uncover the universal dynamics of how collectives form factions, isolate contrarians, and converge on key issue resolutions.

> 📖 **Research Perspective (Working Draft)**: Read the cross-disciplinary whitepaper on this emerging area of study: [**[DRAFT] Spectral Telemetry and Operator-Theoretic Foundations for Multi-Agent Deliberation**](docs/RESEARCH_PERSPECTIVE.md).
>
> 🎨 **Visualization Guide & Fresh Benchmark Walkthroughs**: Explore all 19 `--style` CLI dashboard modes (`geometry`, `conformal`, `integrity`, `triad`, `leverage`, `basins`, `spectrum`, `rigor`, `fields`, `envelopes`, `footprints`, `ribbons`, `flow`, `narrative`, `paths`, `diagnostic`, plus `telemetry`, `evolution`, and counterfactual `shortcut`), the 3D MP4 tour renderer, and the 6-tab HTML5 explorer in [**docs/VISUALIZATION_GUIDE.md**](docs/VISUALIZATION_GUIDE.md). See [**docs/GEOMETRIC_RELATIONSHIPS.md**](docs/GEOMETRIC_RELATIONSHIPS.md) for all 12 geometric primitives, [**docs/CONFORMAL_KOOPMAN_UPGRADE_PLAN.md**](docs/CONFORMAL_KOOPMAN_UPGRADE_PLAN.md) for the 3-phase research roadmap, and [**docs/REPLICATION_BENCHMARK_REPORT.md**](docs/REPLICATION_BENCHMARK_REPORT.md) for real-corpus replication benchmarks.
>
> 🏛️ **System Architecture Diagram**: Interactive editorial SVG/HTML blueprint in [**docs/klens_architecture.html**](docs/klens_architecture.html) ([SVG](assets/klens_architecture.svg) · [PNG](assets/klens_architecture.png)).

---

## System Architecture

![KLens 4-Layer Koopman Deliberation Telemetry Architecture](assets/klens_architecture.png)

---

## Core Deliberation Inquiries


The KLens workbench provides experimental tooling to investigate four fundamental facets of multi-party deliberation:

1. **Text-Based Debate Trajectories**: Ingesting turn-by-turn dialogue embeddings to reconstruct centered disagreement manifolds $\Delta(t) = Z(t) - \bar{Z}(t)$ across arbitrary rounds.
2. **Issue Identification & Resolution**: Tracking consensus centroids $\bar{z}(t)$ as they drift through semantic space, isolating the exact coordinates and keywords where compromise solidifies.
3. **Faction Formation & Polarization**: Employing sub-dominant eigenvector mode attribution and cosine clustering to reveal emergent metastable ideological blocs before they openly declare opposition.
4. **Topology of Collective Reasoning & Multi-Cluster Local Residuals**: Resolving the "Phantom Center" problem using local residuals $d_i^{\text{local}}(t) = \min_k \|z_i(t) - C_k(t)\|$, cleanly classifying agents into the geometric triad: Outliers, Contrarians, and Orthogonals.


## Visual Telemetry & Spectral Diagnostics

KLens visualizes the dynamical geometry and operator spectra of multi-party deliberation across three complementary diagnostic dashboards:

### 1. Multi-Agent Spectral Analysis: Faction Identification & Orthogonal Detection

The primary diagnostic dashboard isolates orthogonal agents, measures disagreement decay relative to the theoretical isolation threshold, visualizes faction cohesion via cosine similarity, and synthesizes operational spectral certificates:

![Multi-Agent Spectral Analysis](assets/multi_agent_spectral_analysis.png)

* **Panel 1: PCA Opinion Space with Landmark Centroid**: 2D projection of agent belief states alongside the evolving consensus centroid $\bar{z}(t)$, highlighting isolated orthogonal agents with `ORTHOGONAL DETECTED` callouts.
* **Panel 2: Agent Disagreement Magnitude $\|z_i(t) - \bar{z}(t)\|$**: Turn-by-turn disagreement norm plotted against the Orthogonal Isolation Threshold ($\mu + 1.5\sigma$).
* **Panel 3: Pairwise Cosine Similarity Heatmap**: Cohesion matrix revealing intra-faction alignment and inter-faction antagonism with exact cosine coefficients.
* **Panel 4: Monospace Spectral Diagnostic & Semantic Summary**: Real-time summary detailing the primary Center of Disagreement, Faction Topics & verbatim Positions, Orthogonal Dissent Position, Consensus Centroid statement, subdominant eigenvalue $\lambda_2$, certified deadline $T_{\text{cert}}$, and counterfactual isolation impact.

---

### 2. Counterfactual Centroid-Blending Simulation (`--style shortcut`)

To study sensitivity to consensus steering without modifying live transcripts, `--style shortcut` runs a **counterfactual centroid-blending simulation** directly on the observed state tensor $Z$, blending each active speaker's disagreement toward the round centroid $\bar{z}(t)$ after a configurable onset round ($z'_i(t) = \bar{z}(t) + (1 - \alpha)^{t - t_0 + 1}(z_i(t) - \bar{z}(t))$):

![Counterfactual Centroid-Blending Simulation](assets/centroid_shortcut_comparison.png)

* **Observed Baseline (`samples/debate_bush_clinton_perot_1992_full.json`, 10 rounds)**: Natural verbatim deliberation yields $|\lambda_2| = 0.9597$, empirical contraction timescale $T_{\text{cert}} = 73$ rounds, and terminal disagreement norm $\|\Delta(10)\|_2 = 2.008$.
* **Counterfactual Simulation ($\alpha = 0.35$, onset Round 6)**: Applying simulated centroid blending from Round 6 onward reduces the terminal disagreement norm by $88.4\%$ ($\|\Delta'(10)\|_2 = 0.233$) and shortens the empirical Koopman timescale to $|\lambda_2'| = 0.9427$ ($T_{\text{cert}}' = 51$ rounds). *(Note: this is a mathematical counterfactual transform on $Z$, not an online LLM prompt-injection loop.)*

---

### 3. Unit Disk Spectrum & Convergence Envelope

For low-level dynamical systems tracking, KLens plots the Koopman eigenvalues on the complex unit disk and traces the empirical disagreement norm against the theoretical exponential decay envelope:

![KLens Telemetry Dashboard](assets/klens_telemetry_dashboard.png)

* **Koopman Spectrum on Complex Unit Disk (Panel A)**: Maps all eigenvalues $\{\mu_j\} \subset \mathbb{C}$ of the empirical transfer operator $\hat{K}$ relative to the unit disk ($|\mu| = 1.0$). Modes clustering near the unit circle ($|\lambda_2| \ge 0.985$) visually expose ideological deadlock and slow consensus decay.
* **Certified Convergence Deadline Envelope (Panel B)**: Plots empirical disagreement norm $\|\Delta(t)\|$ across debate rounds against the theoretical decay envelope $C |\lambda_2|^t$, with certified deadline $T_{\text{cert}}$ at $\epsilon = 0.05$.
* **2D Semantic Manifold & Centroid Drift (Panel C)**: Projects lifted state trajectories into principal observable coordinates (PC 1 vs. PC 2) and tracks the drift of the **Consensus Centroid $\bar{z}(t)$** (dashed gold path).
* **Forward Trajectory Projection & Contraction Cone (Panel D)**: Projects agent belief states forward $k$ rounds ($\hat{\Psi}_{t+k} = \Psi_t \hat{K}^k$) to forecast whether subsequent rounds will contract toward consensus or expand into deadlock.

### 4. Triad, Leverage, Dynamical Basins, Multi-Mode Spectra, 3D Concept Fields & Positional Shapes

Beyond basic eigenvalue telemetry, KLens ships **19 `--style` dashboards** spanning geometric relationships, conformal certification, evidence integrity, dynamical flow, counterfactual leverage, triad geometry, and 3D concept strata (see [**docs/VISUALIZATION_GUIDE.md**](docs/VISUALIZATION_GUIDE.md) for full panel-by-panel walkthroughs and fresh benchmark runs):

* **Extended Geometric Relationships Atlas (`--style geometry`)**: Expands the core `180° Contrarian` / `90° Orthogonal` triad with 10 dynamic & subspace geometric primitives—**Convex Bridge**, **Wedge Splitter**, **Agenda Reframer** (Grassmannian principal angle $\Theta(V_{t-1}, V_t)$), **Moving Goalposts**, **Overton Shadow**, **Vortex** (2D angular momentum), **Pendulum**, **Broken Record vs. Umbrella** (internal effective rank $\text{PR}_i$), **Procedural Facilitator**, and global **Polytope Topology** ([docs/GEOMETRIC_RELATIONSHIPS.md](docs/GEOMETRIC_RELATIONSHIPS.md)).

* **Conformal Koopman Certification & Spectral Conditioning Audit (`--style conformal`)**: Calibrates the spectral envelope prefactor $q_{1-\delta}$ (`arXiv:2610.28285`, Eq. 4–7) against uncalibrated $C=1$ and conservative $\kappa(W)$ bounds, plots Corollary 1 simultaneous deadline curves $\widehat{T}_{\text{CK}}(\varepsilon)$ across $\varepsilon \in [10^{-1}, 10^{-4}]$, distinguishes exchangeable Split CP corpora (`--calibration-dir`) from single-trace empirical sub-trajectories, and sweeps RFF dictionary width $D$ to guard against $\kappa(W)$-driven spurious near-unit eigenvalues (§IV-4).
* **Evidence Saturation, Conformity Audit & Belief Engine Integrity (`--style integrity`)**: Tracks DISSENT evidence novelty decay & Evidence Collapse Point (`arXiv:2612.03780`), decomposes agent transitions into Evidence-Grounded Shifts vs. Echo Assimilation vs. Isolation (`arXiv:2606.00820`), maps Belief Engine log-odds Uptake–Anchoring `(u, a)` profiles (`arXiv:2605.15343`), and certifies collective stance robustness via Theorem 2 (`arXiv:2610.28285`).

* **Geometric Triad Compass & Eigenmode Tug-of-War (`--style triad`)**: Semicircular polar compass plotting every speaker by dispute-axis angle $\theta_i$ and local residual $d_i^{\text{local}}$, paired with the exact primal sub-dominant eigenvector loading tug-of-war (`agent_mode_loadings`) and round-by-round triad role strip (`Consensus` / `Outlier` / `Contrarian` / `Orthogonal`).
* **Spectral Leverage & Counterfactual Keystone Map (`--style leverage`)**: Exact leave-one-out counterfactual quadrants comparing Friction Leverage $\Delta|\lambda_2|^{(-i)}$ against Diversity Leverage $\Delta K^{*(-i)}$ (separating *Principled Holdouts*, *Consensus Bridges*, *Pure Friction*, and *Redundant Echoes*), paired with a directed Lead-Lag Vocabulary Transfer matrix $L_{ij}$.
* **Koopman Dynamical Phase-Portrait & Basin Streamlines (`--style basins`)**: Evaluates the fitted Koopman operator $\hat{K}$ on a 2D `PC1 × PC2` mesh to render induced velocity streamlines $\vec{v}(x,y)$, local flow divergence $\nabla \cdot \vec{v}$ (contractive sinks vs. expansive repellers), radial contraction profiles, and causal 1-step displacement fidelity modulated by `koopman_fit_confidence`.
* **Multi-Mode Spectral Waterfall & Transient-Growth Seismograph (`--style spectrum`)**: Tracks $|\lambda_2(t)| \dots |\lambda_5(t)|$ across causal prefixes, plots complex oscillatory ping-pong periods $P_k = 2\pi / |\arg(\lambda_k)|$ on the unit disk, and compares exact operator power norms $\|\hat{K}_{\text{sub}}^k\|_2$ against asymptotic $|\lambda_2|^k$ (exposing non-normal transient overshoot).
* **3D Concept Fields (`--style fields`) & Participant-as-Shape Positional Views (`--style envelopes`, `footprints`, `ribbons`)**: Extracts $K$ macro-concept scalar fields onto `PC3` strata and represents each speaker as a commitment simplex $\hat{a}_i(t) \in \Delta^{K-1}$ across strata.
* **Spectral Rigor, Paths, Alluvial Flow & Narrative (`--style rigor`, `paths`, `flow`, `narrative`)**, plus **Choreographed 3D MP4 Tour (`--video`)** and **6-Tab Offline HTML5 Explorer (`--html`)**.

![Geometric Triad Compass & Eigenmode Tug-of-War — Werewolf](assets/vis/werewolf_triad.png)

![Spectral Leverage & Counterfactual Keystone Map — 1992 Debate](assets/vis/bush_1992_leverage.png)

![Koopman Dynamical Phase-Portrait & Basin Streamlines — 1992 Debate](assets/vis/bush_1992_basins.png)

![Multi-Mode Spectral Waterfall & Transient Growth — SCOTUS Trump v. U.S.](assets/vis/scotus_trump_spectrum.png)

![Conformal Koopman Certification & Conditioning Audit — SCOTUS Trump v. U.S.](assets/vis/scotus_trump_conformal.png)

![3D Concept Fields — 1992 Bush-Clinton-Perot Debate](assets/vis/bush_1992_fields.png)

![3D Positional Envelopes — 1992 Bush-Clinton-Perot Debate](assets/vis/bush_1992_envelopes.png)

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

![Metastable Faction Polarization & Consensus Centroid Contraction](assets/faction_centroid_drift.png)

*Figure: Metastable faction clustering and consensus centroid contraction during a 6-agent deliberation. The consensus centroid $\bar{z}(t)$ acts as a moving semantic attractor pulling factions toward resolution.*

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

### 1. Render Visual Diagnostic Dashboard (One-Liner)

Pass any multi-agent transcript (JSON or JSONL) to `klens plot` or the standalone file loader script:

```bash
# Render 4-panel diagnostic dashboard on a multi-candidate debate
klens plot samples/debate_bush_clinton_perot_1992.json --style diagnostic --output out/bush_perot_telemetry.png

# Render trajectory paths, alluvial concept flow, narrative insights, spectral rigor, and interactive HTML explorer
klens plot samples/debate_bush_clinton_perot_1992.json --style paths --output out/bush_perot_paths.png --html out/bush_perot.html
klens plot samples/real_llm_debate_bitcoin.json --style flow --output out/bitcoin_flow.png
klens plot samples/real_llm_debate_bitcoin.json --style narrative --output out/bitcoin_narrative.png
klens plot samples/real_llm_negotiation_targeted_adv.json --style rigor --output out/adv_rigor.png
klens plot samples/debate_bush_clinton_perot_1992.json --style fields --output out/bush_perot_fields.png
klens plot samples/debate_bush_clinton_perot_1992.json --style envelopes --output out/bush_perot_envelopes.png
klens plot samples/debate_bush_clinton_perot_1992.json --style footprints --output out/bush_perot_footprints.png
klens plot samples/debate_bush_clinton_perot_1992.json --style ribbons --output out/bush_perot_ribbons.png
klens plot samples/real_llm_werewolf_gpt5_vs_gemini.json --style triad --output out/werewolf_triad.png
klens plot samples/debate_bush_clinton_perot_1992.json --style leverage --output out/bush_perot_leverage.png
klens plot samples/debate_bush_clinton_perot_1992.json --style basins --output out/bush_perot_basins.png
klens plot samples/scotus_trump_v_us_2024.json --style spectrum --output out/scotus_trump_spectrum.png
klens plot samples/scotus_trump_v_us_2024.json --style conformal --output out/scotus_trump_conformal.png
klens plot samples/scotus_trump_v_us_2024.json --style integrity --output out/scotus_trump_integrity.png
klens plot samples/scotus_trump_v_us_2024.json --style geometry --output out/scotus_trump_geometry.png

# Pure-CPU ONNX Hybrid encoder (MiniLM dense + DeBERTa NLI polarity) + Split CP calibration
klens run samples/scotus_trump_v_us_2024.json \
  --encoder hybrid \
  --proposition "A former president enjoys absolute criminal immunity for official acts." \
  --calibration-dir samples/ \
  --conformal-csv \
  --style integrity \
  --plot out/scotus_hybrid_integrity.png
klens plot samples/debate_bush_clinton_perot_1992.json --video out/bush_perot_3d_fields.mp4

# Or use the standalone Python file loader
python examples/visualize_transcript.py samples/debate_bush_clinton_perot_1992.json --output out/bush_perot_telemetry.png
```

### 2. Run Built-in 6-Agent Simulation

```bash
klens demo --plot out/demo_telemetry.png --output spectral_debate_log.csv --t-cert-limit 50
```

### 3. Analyze & Plot Transcript Files (JSON or JSONL)

KLens includes realistic deliberation traces in [samples/](samples/) covering diverse multi-agent topologies:

```bash
# 1. Real Multi-Agent LLM Debate (JSON, 7 rounds)
klens run samples/real_llm_debate_bitcoin.json --plot out/bitcoin_narrative.png --style narrative --output out/metrics_bitcoin.csv

# 2. Multi-Agent LLM Safety Consensus Debate (JSON)
klens run samples/llm_safety_consensus.json --plot out/safety_telemetry.png --output out/metrics_safety.csv

# 3. Executive Boardroom Polarization & Deadlock (JSONL)
klens run samples/boardroom_deadlock_polarization.jsonl --plot out/deadlock_telemetry.png --output out/metrics_deadlock.csv

# 4. 24-Agent Swarm with Hierarchical Coarse-Graining (JSONL)
klens run samples/swarm_deliberation_24agents.jsonl --hierarchical --max-factions 4 --plot out/swarm_telemetry.png --output out/metrics_swarm.csv

# 5. Real-World Human Deliberation: SCOTUS Bruen Oral Argument (JSON, 370 turns across 12 Justices & Advocates)
klens run samples/scotus_bruen_oral_argument.json --plot out/scotus_bruen_telemetry.png --output out/metrics_bruen.csv

# 6. Real-World Human Deliberation: Federal Reserve FOMC Monetary Policy Meeting (JSON, 258 turns across 25 Fed Policymakers)
klens run samples/fomc_monetary_policy_aug2011.json --plot out/fomc_telemetry.png --output out/metrics_fomc.csv --t-cert-limit 50
```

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

# --- Option A: One-line transcript visualization (any of the 19 styles) ---
processor, saved_path = plot_from_transcript_file(
    transcript_path="samples/debate_bush_clinton_perot_1992.json",
    output_path="out/bush_triad.png",
    style="triad",  # geometry | conformal | integrity | triad | leverage | basins | spectrum | rigor | fields | envelopes | footprints | ribbons | paths | flow | narrative | diagnostic | telemetry | evolution | shortcut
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

### CLI Scaling Options

```bash
# Go big: full micro-level resolution
klens demo --solver auto

# Scale up: enable hierarchical coarse-graining with 4 macro-centroids
klens demo --hierarchical --max-factions 4
```

---


## Output CSV Schema

Entries are appended to `spectral_debate_log.csv` at each round:

| Column | Type | Description |
| :--- | :--- | :--- |
| `round` | Integer | Debate round index |
| `active_agents_count` | Integer | Number of participating agents |
| `lambda_2_magnitude` | Float | Magnitude of subdominant eigenvalue $|\lambda_2|$ |
| `certified_deadline_rounds`| Integer | Certified deadline $T_{\text{cert}}$ |
| `rogue_agent_detected` | String | Primary orthogonal / outlier agent detected (accessible via `orthogonal_agent_detected`) |
| `faction_count` | Integer | Number of non-rogue agent clusters |
| `factions_summary` | String | Faction membership groupings |
| `centroid_top_keywords` | String | Semicolon-delimited top centroid keywords |
| `effective_channels_k_star` | Float | Participation-ratio effective reasoning channels $K^* \in [1, N]$ |

Example row:
```csv
round,active_agents_count,lambda_2_magnitude,certified_deadline_rounds,rogue_agent_detected,faction_count,factions_summary,centroid_top_keywords,effective_channels_k_star
2,6,0.9312,43,Agent_1,5,F1:(Agent_2) | F2:(Agent_3) | F3:(Agent_4) | F4:(Agent_5) | F5:(Agent_6),judge;models;cost;auditing,2.41
3,6,0.9608,75,Agent_2,5,F1:(Agent_1) | F2:(Agent_3) | F3:(Agent_4) | F5:(Agent_5) | F6:(Agent_6),hybrid;compromise;selective;slm,1.89
```

---

## Automated Alert Rules

`AlertMonitor` detects pathological debate dynamics:

1. **`T_CERT_EXCEEDED`**: Empirical contraction timescale $T_{\text{cert}}$ exceeds `t_cert_limit` rounds.
2. **`DIVERGENT_DYNAMICS`**: $|\lambda_2| \ge 1.0$ (non-contractive / divergent trajectory).
3. **`CRITICAL_SPECTRAL_RADIUS`**: $|\lambda_2| \ge 0.99$ (extreme stagnation).
4. **`SLOW_CONVERGENCE`**: $|\lambda_2| \ge 0.95$.
5. **`ORTHOGONAL_PERSISTENCE` (legacy alias `PERSISTENT_ROGUE`)**: Same agent remains the primary orthogonal candidate for $K$ consecutive rounds. Messages are annotated with `[MAD Z=..., significant|nominal]`; set `AlertConfig(require_statistical_significance=True)` to emit persistence alerts strictly when `is_statistically_orthogonal` (`MAD Z >= 2.0`) holds.

---

## Verification & Tests

Run the full test suite with:

```bash
pytest -v
```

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

The theoretical architecture and algorithmic foundations of KLens are grounded in the following primary papers:


---

### 1. Primary Algorithmic Source
* **Paper:** *"Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis"* — Nuzhat Khan and Indrakshi Dey ([arXiv:2608.05956](https://arxiv.org/abs/2608.05956)).
* **Core Concepts Used in the Code:**
  * **State Centering:** Subtracting the active mean consensus vector ($\Delta(t) = z(t) - \bar{z}(t)$) to isolate disagreement dynamics.
  * **Anchored Random Fourier Feature (RFF) Lifting:** Lifting nonlinear belief trajectories via consensus-anchored Rahimi–Recht features $\Psi(\Delta) = [1, \Delta, \sqrt{2/D}(\cos(\Delta W_f + b_f) - \cos(b_f))]$ with RMS-scaled weights.
  * **Extended Dynamic Mode Decomposition (EDMD):** Solving for the finite-dimensional Koopman matrix estimate $\hat{\mathbf{K}}$ (primal or algebraically identical Snapshot Dual form) via regularized ridge regression for $S \ge 2$, and bias-free 1-step Rayleigh quotient at $S = 1$.
  * **Sub-dominant Eigenvalue Extraction ($\lambda_2$):** Removing at most one trivial bias mode closest to $1 + 0j$ within $|\mu - 1| \le 1 - \text{unit\_filter}$ (default `0.015`) and isolating the slowest-decaying disagreement mode.
  * **Empirical Contraction Timescale ($T_{\text{cert}}$):** Calculating $T_{\text{cert}} = \lceil \ln(1/\epsilon) / (-\ln |\lambda_2|) \rceil$, paired with causal walk-forward validation (`koopman_fit_confidence`) to calibrate finite-horizon predictability.
  * **Sub-Dominant Eigenvector Mode Attribution:** Projecting sub-dominant right eigenvectors (`Psi^T w` in dual mode) back to agent disagreement coordinates via `compute_subdominant_mode_loadings` (`agent_mode_loadings`).

---

### 2. Scaling, Diversity, & Faction Coarse-Graining Source
* **Paper:** *"Understanding Agent Scaling in LLM-Based Multi-Agent Systems via Diversity"* — Yingxuan Yang et al. ([arXiv:2602.03794](https://arxiv.org/abs/2602.03794)).
* **Core Concepts Used in the Code:**
  * **Effective Channel Count ($K^*$):** Quantifying non-redundant reasoning paths rather than raw agent count $N$. *(Note: Yang et al. uses eigenvalue entropy $\exp(H(\gamma))$, i.e. Rényi effective rank of order 1, whereas KLens computes the participation ratio $(\sum \gamma_j)^2 / \sum \gamma_j^2$, Rényi effective rank of order 2; both satisfy $1 \le K^* \le N$ and agree on identical/orthogonal extremes.)*
  * **Diminishing Returns of Scale & Centroid Coarse-Graining:** Exploiting the collapse of large correlated agent populations into $K$ macro-faction centroids (`coarse_grain_faction_centroids`).

---

### 3. Disagreement & Selection Bottleneck Source
* **Paper:** *"When Agents Disagree: The Selection Bottleneck in Multi-Agent LLM Pipelines"* — Artem Maryanskyy et al. ([arXiv:2603.20324](https://arxiv.org/abs/2603.20324)).
* **Core Concepts Used in the Code:**
  * **Judge-Based Selection Bottleneck & Unresolved Dissent:** Motivates KLens's diagnostic separation of consensus coalitions, contrarian opposition, and transverse orthogonal dissenters (`classify_geometric_triad`) to surface unresolved disagreement before judge-based aggregation stalls.

---

## License & Confidentiality Scope

* **Open-Source Software**: The KLens engine, streaming processor, CLI, and test suite are licensed under the permissive [MIT License](LICENSE).
* **Confidential Research Scope**: Proprietary research notes, novel deliberation experiments, conference telemetry designs, and private datasets residing in the `research/` directory are confidential, proprietary, and excluded from version control via `.gitignore`.

