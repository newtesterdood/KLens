# KLens Visualization Guide & Interactive UI Surfaces

KLens leads with its dual-theme (**Archival Cotton Daylight** & **Dusk Folio**) zero-CDN interactive UI—opening by default in **KLens Journey** (3D Slime-Mold Topological Journey Map with causal Boltzmann potential wells & live scaling sliders) with 1-click peer switching to **KLens Folio** (2D Editorial Broadsheet, Round Tomograph & 25-lens Analytical Atlas) and the legacy **Observatory** workbench (`--surface journey|folio|observatory`). Every static analytical plate supports `.svg`, `.png`, and `.pdf` output across all **20+ `--style` lenses** (including `channels` and C1–C5 epistemic bedrock plates) with `--theme auto|paper|dark|folio|folio_dusk` and `--compact` / dossier density (`--legacy-mpl` retained opt-in). See [**design-system/JOURNEY_SPEC.md**](design-system/JOURNEY_SPEC.md) and [**design-system/FOLIO_SPEC.md**](design-system/FOLIO_SPEC.md) for the complete interactive UI specifications.

![KLens Journey Primary UI — 1992 Presidential Debate](../assets/vis/klens_journey_primary.png)

![KLens 4-Layer System Architecture](../assets/klens_architecture.png)

---

## 1. Choosing the Right Visualization Style

| Style / Output | CLI Flag | Core Question Answered | Best Suited For |
| :--- | :--- | :--- | :--- |
| **3D Journey Map (Primary Default)** | `klens ui <file>` / `--html [--surface journey] [--potential-mode log\|linear\|absolute]` | How do speakers traverse causal attractor wells over time, where do plasmodial veins & hyphae bridge vs. oppose, and how does relief behave under Boltzmann vs. Linear vs. Absolute scaling? | Primary live & offline 3D interactive exploration (`klens ui`, zero-CDN HTML, live WS stream, 1-click switch to Folio & Observatory, CLI & CSV/Bundle export) |
| **2D Folio Broadsheet & Tomograph** | `klens ui <file> --surface folio` / `--html --surface folio` | How does the whole deliberation read as a structured archival plate (Orrery, voice glyphs, Round Tomograph, and all 25+ analytical lenses)? | Editorial inspection, quote-grounded round auditing, and Folio-themed SVG/PNG export |
| **3D Concept Manifold & Dynamics** | `--style dynamics` | How fast is the group converging/diverging per turn, how many turns remain (vs. deadlock), where are reframing pivots & migrations, and how does the room traverse concept basins? | Isometric SVG/PNG/PDF plate or legacy Observatory workbench (`--surface observatory`) |
| **Triad Compass & Tug-of-War** | `--style triad` | Why is someone dissenting (180° Contrarian vs. 90° Orthogonal vs. Outlier), and who pulls the slowest eigenmode $\lambda_2$? | Separating substantive opposition from lateral framing and procedural outliers |
| **Spectral Leverage & Keystones** | `--style leverage` | Who is a Principled Holdout vs. Keystone Stabilizer vs. Redundant Echo, and who drives vocabulary adoption? | Actionable facilitator triage and leave-one-out counterfactual impact |
| **Koopman Basin Streamlines** | `--style basins` | Where is the learned Koopman operator pulling the debate next (contractive sink vs. expansive saddle/repeller)? | Visual phase-portrait dynamics with transparent walk-forward confidence |
| **Multi-Mode Spectral Waterfall** | `--style spectrum` | Is the debate monotonically decaying, stuck in an oscillatory ping-pong cycle, or experiencing non-normal transient growth? | Detecting hidden secondary deadlock modes ($\lambda_3..\lambda_5$) and overshoot |
| **Conformal Koopman Certification** | `--style conformal` | How tight is the calibrated disagreement envelope $q_{1-\delta}\hat{\rho}^k$ vs. uncalibrated $C=1$ and conservative $\kappa(W)$, and is the RFF dictionary well-conditioned? | Finite-sample Split CP deadline curves $\widehat{T}_{\text{CK}}(\varepsilon)$ (Corollary 1) and §IV-4 spurious-mode audits (`arXiv:2610.28285`) |
| **Deliberation Integrity & Conformity** | `--style integrity` | Is convergence evidence-grounded or echo-driven false consensus, what is each agent's Belief Engine `(u, a)` profile, and how robust is the collective decision? | Detecting premature false consensus (DISSENT `2612.03780`), uptake–anchoring profiles (Belief Engine `2605.15343`), and Theorem 2 robustness margins |
| **Extended Geometric Relationships** | `--style geometry` | Who is a Converger/Diverger, Anchor, Orbiter/Spiral, Satellite, Convex Bridge, Wedge Splitter, Agenda Reframer, Overton Shadow, Pendulum, Moving Goalposts, or Procedural Facilitator? | Mapping all Layer 2 multi-label motion & subspace geometric primitives plus room-level Polytope Topology, Shear, and Limit Cycle ([GEOMETRIC_RELATIONSHIPS.md](GEOMETRIC_RELATIONSHIPS.md), [GEOMETRY_CONSISTENCY_AUDIT.md](GEOMETRY_CONSISTENCY_AUDIT.md)) |
| **Spectral Rigor** | `--style rigor` | Is the Koopman operator predictive out-of-sample, and which pairs converged vs. polarized without PCA distortion? | Quantitative validation, peer review, adversarial negotiation audits |
| **3D Concept Fields** | `--style fields` | Which macro-concepts exist, how closely do they overlap in $d$-space, and which concepts sit on distinct `PC3` strata? | Discovering semantic structure, non-overlapping planes, and concept relations |
| **3D Positional Envelopes** | `--style envelopes` | How do focal coalitions and dissenters drape across multiple concept strata simultaneously? | Comparing coalition vs. dissenter multi-layer stances and volumetric overlap |
| **Positional Footprints** | `--style footprints` | What is each individual participant's exact concept silhouette (Round 1 vs. Final) with zero occlusion? | Large panels ($N \ge 8$, e.g. SCOTUS, FOMC, boards) where 3D overlays crowd |
| **Stacked-Strata Ribbons** | `--style ribbons` | How concentrated vs. balanced is every speaker across `PC3`-ordered concept strata, and how does shape overlap track $K^*(t)$? | Identifying single-concept spears vs. cross-cutting straddlers |
| **Alluvial Faction-Flow** | `--style flow` | When do coalitions merge or split across rounds, and which wedge terms divide them? | Multi-round coalition formation, social deduction, committee voting |
| **Deliberation Narrative** | `--style narrative` | Who acts as a Framing Anchor vs. Co-opted Conceder, and which bridge turns rotate the debate axis? | Power dynamics, persuasion asymmetry, false-consensus detection |
| **Directed Paths** | `--style paths` | How did each speaker travel from opening stance (`◇`) to final position (`●`), and where were the top inflection points? | Turn-by-turn semantic trajectories and verbatim inflection dossiers |
| **Diagnostic** | `--style diagnostic` | What are the live $\lambda_2$, $T_{\text{cert}}$, disagreement norm, cosine similarity matrix, and semantic synthesis? | Quick operational triage and streaming telemetry |
| **Telemetry (Default Alias)** | `--style telemetry` | Default CLI alias for the primary multi-panel spectral telemetry dashboard. | Default `klens run --plot` / `klens plot` workflow |
| **Evolution** | `--style evolution` | Compact multi-round trajectory, centroid drift, and spectral evolution overview. | Lightweight longitudinal snapshots |
| **Counterfactual Shortcut** | `--style shortcut` | Counterfactual centroid-blending simulation comparing observed disagreement against simulated blending after a trigger round. | Counterfactual what-if sensitivity checks |
| **3D Concept Fields Video** | `--video <out.mp4>` | How do 2D shadows peel apart into 3D `PC3` strata across rounds from an optimal unoccluded camera angle? | Presentations, qualitative walkthroughs, executive briefings |
| **Furnas 3D+2D Observatory** | `--style dynamics --html <out.html>` | Let me scrub rounds, toggle Spoiler-Free mode, inspect Hungarian Migration Arcs & Role Crowns, follow Living Field Notes, and switch live across all 20 Archival Observatory lenses. | Deep offline exploratory analysis in any browser (zero CDN dependencies, live Paper/Dark SVG & Dossier export) |
| **Theme / Density / Legacy Flags** | `--theme auto\|paper\|dark\|folio\|folio_dusk`, `--ui-theme daylight\|dusk`, `--compact`, `--legacy-mpl` | Control Archival Cotton / Dusk Folio or paper/dark themes, full dossier vs. 16:10 compact slide layout, or opt-in legacy Matplotlib parity. | Publications, slide decks, and legacy reproducibility audits |

---

## 2. 3D Concept Fields & Planar Distinction (`--style fields`)

Single-word concept labels on a 2D scatter plot fail to convey semantic extent, overlap, or out-of-plane separation. `--style fields` extracts $K$ macro-concept scalar fields directly in $d$-dimensional space and projects them onto the 3D principal subspace `(PC1 × PC2 × PC3)`:

- **In-Plane Fidelity ($\eta_m$)**: Projection norm of each unit concept-field prototype vector $f_m$ onto the `PC1 × PC2` floor plane ($\eta_m = \|P_{12} f_m\|_2$, with squared in-plane energy fraction $\eta_m^2 = \|P_{12} f_m\|_2^2$ satisfying $\eta_m^2 + \text{pc3\_fid}_m^2 + \text{res\_fid}_m^2 = 1$). Solid contours indicate in-plane fields; dashed contours indicate out-of-plane fields.
- **Planar Distinction (`PC3` Elevation $z_m$)**: Separates concepts that overlap in 2D shadow onto distinct horizontal strata (`+PC3`, `z = 0`, `−PC3`).
- **Co-Activation Overlap ($\Omega_{AB}$) & Turn-Activation Angle ($\theta^\circ$)**: Because term-cluster prototypes $f_A, f_B$ partition salient vocabulary disjointly ($f_A \cdot f_B = 0$), KLens computes $\Omega_{AB}$ as the cosine similarity of **above-52nd-percentile excess turn activations** across active speaker-round turns, and $\theta^\circ = \arccos\!\left(\text{PearsonCorr}(\text{act}_A, \text{act}_B)\right)$ from centered turn-activation profiles directly in full $d$-dimensional embedding space (zero PCA distortion).

### Fresh Run: 1992 Bush–Clinton–Perot Presidential Debate

```bash
klens run samples/debate_bush_clinton_perot_1992.json \
  --style fields \
  --plot assets/vis/bush_1992_fields.png \
  --html out/doc_runs/bush_1992_interactive.html
```

**Fresh Telemetry Summary:**
- **Center of Disagreement**: *Economic Growth vs. Washington Gridlock*
- **Effective Reasoning Channels ($K^*$)**: `3.15 -> 5.58` (`7` speakers across `5` rounds)
- **Terminal Stability**: $|\lambda_2| = 1.0258$ ($T_{\text{cert}} = 999$ rounds, walk-forward `conf = 0.41`), Orthogonal Dissenter: **Ross Perot** (`Lobbyists and Washington`, $\sin\theta = 1.00$, `#1` sub-dominant mode loading `0.209`)
- **Planar Separation**: Distinct macro-concept fields separate onto `PC3` strata (`+PC3`, `z = 0`, `−PC3`) in Panel B (`PC1 × PC3` side-elevation) even when their 2D shadows overlap.

![3D Concept Fields — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_fields.png)

### Fresh Run: SCOTUS *Trump v. United States* (2024)

```bash
klens run samples/scotus_trump_v_us_2024.json \
  --style fields \
  --plot assets/vis/scotus_trump_fields.png
```

**Fresh Telemetry Summary:**
- **Center of Disagreement**: *Particular Case vs. Absolute Immunity*
- **Effective Reasoning Channels ($K^*$)**: `2.84 -> 3.99` (`11` Justices & Advocates across `10` rounds)
- **Spectral Arc**: Peaks at $|\lambda_2| = 0.9671$ ($T_{\text{cert}} = 90$ rounds in Round 7) and settles at $|\lambda_2| = 0.9614$ ($T_{\text{cert}} = 77$ rounds, walk-forward `conf = 0.46`), isolating **John G. Roberts, Jr.** (`Unreconciled Dissent`, $\sin\theta = 0.97$) with **Neil Gorsuch** carrying the largest sub-dominant mode loading (`0.144`).

![3D Concept Fields — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_fields.png)

---

## 3. Participant-as-Shape Positional Views (`envelopes`, `footprints`, `ribbons`)

When participants span multiple concept strata simultaneously, a single 3D `(x, y, z)` dot hides *which* layers they are combining. KLens models every participant $i$ at round $t$ as a normalized commitment simplex across the $K$ extracted concept fields:

$$\hat{a}_i(t) \in \Delta^{K-1}, \quad \sum_{m=1}^{K} \hat{a}_{i,m}(t) = 1$$

From $\hat{a}_i(t)$, KLens computes three exact shape invariants:
- **Volumetric Positional Overlap**: $O_{ij} = \sum_{m=1}^{K} \min(\hat{a}_{i,m}, \hat{a}_{j,m}) \in [0, 1]$ (`1.0` = identical multi-concept silhouette).
- **Stance Sharpness (Herfindahl Concentration)**: $H_{\text{conc}, i} = \sum_{m=1}^{K} \hat{a}_{i,m}^2 \in [1/K, 1]$ (`1.0` = single-concept spear; `1/K` = uniform multi-layer straddler).
- **Cross-Round Positional Shift**: $\Delta_{\text{TV}, i} = \frac{1}{2} \|\hat{a}_i(T) - \hat{a}_i(1)\|_1 \in [0, 1]$.

### 3A. 3D Positional Envelopes (`--style envelopes`)

Drapes translucent 3D positional membranes for the Primary Coalition, Counter Coalition, and Orthogonal Dissenter across the `PC3`-stratified concept rings (arm thickness = commitment share), paired with the exact pairwise overlap heatmap (Panel B) and Sharpness vs. Shift scatter (Panel C).

```bash
klens run samples/debate_bush_clinton_perot_1992.json \
  --style envelopes \
  --plot assets/vis/bush_1992_envelopes.png
```

In the 1992 debate, **Bush** spans all five strata (`H_conc = 0.21`, broad straddler) with `0.60` silhouette overlap with **Clinton** and `0.56` with **Perot**, whereas **Perot** (`X`, crimson membrane) concentrates sharply along `F1: HEALTHCARE / WASHINGTON` and `F3: JOBS / DEBT` (`H_conc = 0.42`).

![3D Positional Envelopes — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_envelopes.png)

### 3B. Small-Multiples Positional Footprints (`--style footprints`)

Eliminates 3D occlusion entirely by giving every participant their own polar concept constellation, overlaying **Round 1** (dashed contour) against **Final Round** (filled polygon).

```bash
# 7-speaker presidential debate
klens run samples/debate_bush_clinton_perot_1992.json \
  --style footprints \
  --plot assets/vis/bush_1992_footprints.png

# 11-speaker Supreme Court oral argument
klens run samples/scotus_trump_v_us_2024.json \
  --style footprints \
  --plot assets/vis/scotus_trump_footprints.png
```

![Positional Footprints — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_footprints.png)

![Positional Footprints — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_footprints.png)

### 3C. Stacked-Strata Vertical Ribbons (`--style ribbons`)

Displays each participant's vertical commitment spine across `PC3`-ordered concept strata (Panel A) synchronized with mean pairwise positional overlap vs. effective reasoning channels $K^*(t)$ across rounds (Panel B).

```bash
# 1992 Presidential Debate
klens run samples/debate_bush_clinton_perot_1992.json \
  --style ribbons \
  --plot assets/vis/bush_1992_ribbons.png

# Targeted-Adversary Multi-LLM Negotiation (6 agents, 9 rounds)
klens run samples/real_llm_negotiation_targeted_adv.json \
  --style ribbons \
  --plot assets/vis/targeted_adv_ribbons.png
```

In the targeted-adversary negotiation (`samples/real_llm_negotiation_targeted_adv.json`), `K*` contracts from `2.58 -> 1.91` as `Tourism`, `SportCo`, `Other cities`, and `Local Labour Union` converge onto the same coalition silhouette (driving mean positional overlap upward), while the adversarial `Environmental League [ORTHO]` separates cleanly (`MAD Z = 7.47` significant, `ORTHOGONAL_PERSISTENCE` triggered across Rounds 4–9, `#1` mode loading `0.310`).

![Stacked-Strata Positional Ribbons — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_ribbons.png)

![Stacked-Strata Positional Ribbons — Targeted-Adversary Negotiation](../assets/vis/targeted_adv_ribbons.png)

---

## 4. Spectral Rigor & Out-of-Sample Verification (`--style rigor`)

Built for quantitative verification of the Koopman operator without any 2D PCA distortion:
- **Panel A**: Sub-dominant eigenvalue trajectory $|\lambda_2(t)|$ with terminal complex unit-disk spectrum inset.
- **Panel B**: Causal 1-step walk-forward EDMD forecast $\|\hat{\Delta}(t \mid t-1)\|_2$ vs. observed disagreement $\|\Delta(t)\|_2$.
- **Panel C**: High-dimensional local isolation rhythm $d_i(t)$ and robust Modified Z-score (`MAD Z`, flagged `*` when $Z \ge 2.0$).
- **Panel D**: Exact pairwise alignment shift $\Delta S_{ij} = \cos(z_i(T), z_j(T)) - \cos(z_i(t_0), z_j(t_0))$ directly in $d$-space.

```bash
klens run samples/scotus_trump_v_us_2024.json \
  --style rigor \
  --plot assets/vis/scotus_trump_rigor.png

klens run samples/real_llm_negotiation_targeted_adv.json \
  --style rigor \
  --plot assets/vis/targeted_adv_rigor.png
```

![Spectral Rigor — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_rigor.png)

![Spectral Rigor — Targeted-Adversary Multi-LLM Negotiation](../assets/vis/targeted_adv_rigor.png)

---

## 5. Coalition Flow, Narrative Power Dynamics & Directed Paths (`flow`, `narrative`, `paths`)

### Alluvial Faction-Flow (`--style flow`) & Deliberation Narrative (`--style narrative`)

Fresh run on the 7-round **GPT-5 vs. Gemini-2.5-Pro Werewolf** game (`samples/real_llm_werewolf_gpt5_vs_gemini.json`):
- **Effective Reasoning Channels ($K^*$)**: `1.85 -> 2.38`
- **Center of Disagreement**: *Alice S vs. Vote on Liam*
- **Spectral Arc**: Opens contractive on the bias-free Round-2 quotient (`|λ2| = 0.0417`, `T_cert = 1`) and climbs to `|λ2| = 0.9664` (`T_cert = 88`, R5) and `0.9614` (`T_cert = 77`, R7, `conf = 0.44`) as villagers lock onto `Alice`'s inconsistent Seer claim while isolating both wolves (`Katia` and `Alice`) as Triad `Contrarian`s.

```bash
klens run samples/real_llm_werewolf_gpt5_vs_gemini.json \
  --style flow \
  --plot assets/vis/werewolf_flow.png

klens run samples/real_llm_werewolf_gpt5_vs_gemini.json \
  --style narrative \
  --plot assets/vis/werewolf_narrative.png
```

![Alluvial Faction-Flow — GPT-5 vs. Gemini-2.5-Pro Werewolf](../assets/vis/werewolf_flow.png)

![Deliberation Narrative — GPT-5 vs. Gemini-2.5-Pro Werewolf](../assets/vis/werewolf_narrative.png)

### Directed Opinion Paths & Inflection Dossier (`--style paths`)

```bash
klens run samples/debate_bush_clinton_perot_1992.json \
  --style paths \
  --plot assets/vis/bush_1992_paths.png
```

![Directed Opinion Paths — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_paths.png)

---

## 6. Triad Compass, Spectral Leverage, Dynamical Basins & Multi-Mode Spectra (`triad`, `leverage`, `basins`, `spectrum`)

### 6A. Geometric Triad Compass & Koopman Eigenmode Tug-of-War (`--style triad`)

Combines three views of exact geometric dissent and slow-mode ownership:
- **Panel A (Polar Triad Compass)**: Plots active speakers at dispute-axis angle $\theta_i = \arccos(\cos\angle(z_i - \bar{z}, v_1)) \in [0^\circ, 180^\circ]$ and local residual radius $r_i = d_i^{\text{local}}$, separating `Consensus`, `Outlier`, `Contrarian` ($180^\circ$), and `Orthogonal` ($90^\circ$).
- **Panel B (Bipolar Koopman Eigenmode Tug-of-War)**: Diverging bar chart of exact primal sub-dominant eigenvector loadings (`agent_mode_loadings`) with the opposing slow-mode vocabulary terms.
- **Panel C (Round-by-Round Triad Strip)**: Causal role evolution across rounds $t = 2 \dots T$ with `MAD Z ≥ 2.0` significance markers.

```bash
klens run samples/real_llm_werewolf_gpt5_vs_gemini.json --style triad --plot assets/vis/werewolf_triad.png
klens run samples/fomc_monetary_policy_aug2011.json --style triad --plot assets/vis/fomc_2011_triad.png
klens run samples/debate_bush_clinton_perot_1992.json --style triad --plot assets/vis/bush_1992_triad.png
```

![Geometric Triad Compass — GPT-5 vs. Gemini Werewolf](../assets/vis/werewolf_triad.png)

![Geometric Triad Compass — FOMC August 2011](../assets/vis/fomc_2011_triad.png)

![Geometric Triad Compass — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_triad.png)

### 6B. Spectral Leverage & Counterfactual Keystone Map (`--style leverage`)

Runs exact leave-one-out counterfactuals $Z^{(-i)}$ for every speaker to measure **Friction Leverage** $\Delta|\lambda_2|^{(-i)} = |\lambda_2| - |\lambda_2^{(-i)}|$ vs. **Diversity Leverage** $\Delta K^{*(-i)} = K^* - K^{*(-i)}$, paired with an asymmetric **Lead-Lag Vocabulary Transfer** matrix $L_{ij} \in [0, 1]$ ($t \to t+1$):

```bash
klens run samples/debate_bush_clinton_perot_1992.json --style leverage --plot assets/vis/bush_1992_leverage.png
klens run samples/real_llm_negotiation_targeted_adv.json --style leverage --plot assets/vis/targeted_adv_leverage.png
```

![Spectral Leverage — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_leverage.png)

![Spectral Leverage — Targeted-Adversary Negotiation](../assets/vis/targeted_adv_leverage.png)

### 6C. Koopman Dynamical Phase-Portrait & Basin Streamlines (`--style basins`)

Evaluates the fitted RFF-EDMD operator $\hat{K}$ across a 2D `PC1 × PC2` mesh to map induced velocity streamlines $\vec{v}(x,y)$, local divergence $\nabla \cdot \vec{v}$ (contractive sinks vs. expansive repellers), radial contraction profiles $v_{\text{rad}}(r)$, and observed vs. 1-step predicted displacements ($\Delta z$ vs. $\Delta\hat{z}$) with streamline opacity modulated by `koopman_fit_confidence`:

```bash
klens run samples/debate_bush_clinton_perot_1992.json --style basins --plot assets/vis/bush_1992_basins.png
klens run samples/scotus_trump_v_us_2024.json --style basins --plot assets/vis/scotus_trump_basins.png
```

![Koopman Basin Streamlines — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_basins.png)

![Koopman Basin Streamlines — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_basins.png)

### 6D. Multi-Mode Spectral Waterfall & Transient-Growth Seismograph (`--style spectrum`)

Tracks causal-prefix magnitudes $|\lambda_2(t)| \dots |\lambda_5(t)|$, maps complex oscillatory conjugate pairs and round periods $P_k = 2\pi / |\arg(\lambda_k)|$ on the unit disk, and compares exact deflated operator power norms $\|\hat{K}_{\text{sub}}^k\|_2$ against asymptotic $|\lambda_2|^k$ (with Henrici non-normality $\nu_F$) to expose non-normal transient overshoot:

```bash
klens run samples/scotus_trump_v_us_2024.json --style spectrum --plot assets/vis/scotus_trump_spectrum.png
klens run samples/debate_bush_clinton_perot_1992_full.json --style spectrum --plot assets/vis/bush_1992_full_spectrum.png
```

![Multi-Mode Spectral Waterfall — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_spectrum.png)

![Multi-Mode Spectral Waterfall — 1992 Bush-Clinton-Perot Full Debate](../assets/vis/bush_1992_full_spectrum.png)

### 6E. Conformal Koopman Certification & Spectral Conditioning Audit (`--style conformal`)

Implements the finite-sample conformal Koopman framework of Dey & Marchetti (`arXiv:2610.28285`; full roadmap in [CONFORMAL_KOOPMAN_UPGRADE_PLAN.md](CONFORMAL_KOOPMAN_UPGRADE_PLAN.md)):

- **Panel A (Disagreement Envelope)**: Compares observed normalized disagreement $d_k / d_0$ against the uncalibrated Koopman envelope ($C = 1$), the calibrated Conformal Koopman envelope ($q_{1-\delta}\hat{\rho}^k$), and the eigenvector condition-number bound ($\kappa(W)\hat{\rho}^k$).
- **Panel B (Simultaneous Deadline Curve $\widehat{T}(\varepsilon)$ — Corollary 1)**: Evaluates $\widehat{T}_{\text{CK}}(\varepsilon) = \lceil \log(\varepsilon / q_{1-\delta}) / \log \hat{\rho} \rceil$ across $\varepsilon \in [10^{-1}, 10^{-4}]$ from a single calibration; when $|\hat{\lambda}_2| \ge 1.0$, explicitly refuses to certify a convergence deadline and displays a non-contractive sensitivity curve instead.
- **Panel C (Nonconformity Score Distribution — Eq. 4–5)**: Plots trajectory nonconformity scores $s(\zeta) = \max_k d_k / (\hat{\rho}^k d_0)$, LOO agent perturbations, and conformal quantile cut $q_{1-\delta}$ with an explicit regime badge distinguishing *Exact Split CP* (exchangeable multi-trace corpus) from *Single-Trace Empirical* (rolling sub-trajectories, non-exchangeable).
- **Panel D (Dictionary Conditioning & Spurious-Mode Guard — §IV-4)**: Sweeps RFF dictionary sizes $D \in \{10, 25, 50, 100, 150, 200\}$ to expose eigenvector condition-number spikes $\kappa(W(D))$ that signal spurious near-unit eigenvalues.

```bash
klens plot samples/scotus_trump_v_us_2024.json --style conformal --output assets/vis/scotus_trump_conformal.png
klens plot samples/debate_bush_clinton_perot_1992.json --style conformal --output assets/vis/bush_1992_full_conformal.png
```

On *Trump v. United States* (`|\hat{\lambda}_2| = 0.9614`), uncalibrated $C=1$ (`T_K = 77` rounds) achieves `0%` empirical trace coverage, whereas conformal calibration ($q_{90\%} = 2.00$, `T_CK = 94` rounds) achieves `100%` trace coverage while remaining `1.44×` tighter than the $\kappa(W) = 9.89$ bound (`135` rounds). On the divergent 1992 Bush–Clinton–Perot excerpt (`|\hat{\lambda}_2| = 1.0258`), Panel B transparently flags the uncertified non-contractive regime.

![Conformal Koopman Certification — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_conformal.png)

![Conformal Koopman Certification — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_full_conformal.png)

### 6F. Evidence Saturation, Conformity Audit & Belief Engine Integrity (`--style integrity`)

Unifies DISSENT (`arXiv:2612.03780`), Hao et al. (`arXiv:2606.00820`), Belief Engine (`arXiv:2605.15343`), and Dey & Marchetti Theorem 2 (`arXiv:2610.28285`) to audit *whether* convergence is backed by novel evidence rather than sycophantic echo assimilation:

- **Panel A**: Round-by-round evidence novelty rate, novelty margin $1 - s_{\max}$, and Evidence Collapse Point (ECP) overlaid with normalized disagreement $d_k / d_0$.
- **Panel B**: Stance-move taxonomy contrasting *Evidence-Grounded Shifts*, *Echo Assimilation (Conformity Risk)*, *Independent Isolation / Dissent*, and *Anchored Holds*.
- **Panel C**: Belief Engine log-odds **Uptake–Anchoring `(u, a)`** behavioral map classifying participants into *Anchored Holdouts*, *Balanced Deliberators*, *High-Uptake Conceders*, and *Unexplained Drifters*.
- **Panel D**: Dispute-axis stance trajectories $S_i(t) \in [-1, +1]$ and collective mean $\bar{S}(t)$ with Theorem 2 conformal decision robustness margin $\hat{\rho}_{\text{CP}}$.

```bash
klens plot samples/scotus_trump_v_us_2024.json --style integrity --output assets/vis/scotus_trump_integrity.png
klens plot samples/real_llm_negotiation_gpt4_coop.json --style integrity --output assets/vis/gpt4_coop_integrity.png
```

![Deliberation Integrity — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_integrity.png)

![Deliberation Integrity — GPT-4 Cooperative Multi-Agent Negotiation](../assets/vis/gpt4_coop_integrity.png)

### 6G. Extended Geometric Relationships & Deliberation Dynamics Atlas (`--style geometry`)

Extends the Layer 1 `180° Contrarian` / `90° Orthogonal` triad with unified **Layer 2 non-mutually-exclusive multi-label motion, interiority, and room-topology descriptors** (full mathematical specification in [GEOMETRIC_RELATIONSHIPS.md](GEOMETRIC_RELATIONSHIPS.md); 5-trace cross-encoder, proposition-sensitivity, and `adaptive` vs. `fixed` calibration audit in [GEOMETRY_CONSISTENCY_AUDIT.md](GEOMETRY_CONSISTENCY_AUDIT.md)). Defaults to self-calibrating `--threshold-mode adaptive` (within-trace round-shuffled null $Z_{\text{null}}$ + top-decile/MAD with empirical floor and per-speaker `score_percentiles`), with `--threshold-mode fixed` retained for exact replication. Note: `--encoder tfidf` measures fast *lexical geometry*; pass `--encoder dense` or `--encoder hybrid` (omit `--proposition` for neutral opposing Round-1 anchors) for semantic Layer 2 geometry:

- **Panel A (Relationship Matrix)**: Per-speaker continuous `[0, 1]` scores across *Convex Bridge*, *Wedge Splitter*, *Agenda Reframer*, *Moving Goalposts*, *Overton Shadow*, *Pendulum*, *Vortex*, and *Procedural Facilitator* (separating floor managers from substantive orthogonal dissenters).
- **Panel B (Velocity Geometry)**: Velocity Parallelism $\cos(v_i, v_{\text{group}})$ vs. Velocity Persistence $\cos(v_i(t), v_i(t-1))$ exposing Overton Shadows, true return-reversal Pendulums, and group Vortex angular momentum.
- **Panel C (Grassmannian Frame Rotation & Wedge Splits)**: Round-by-round subspace principal angle $\Theta(V_{t-1}, V_t)$ paired with $\Delta K^*(t)$ attributing Agenda Reframers and Wedge Bifurcations.
- **Panel D (Dimensionality Spectrum & Polytope Topology)**: Speaker internal effective rank $\text{PR}_i$ (*Broken Record* $\leftrightarrow$ *Umbrella Synthesizer*), Convex Bridge markers, and global polytope classification (*Collapsed Consensus* / *Bipolar Dipole* / *Simplex Standoff* / *Diffuse Multi-Pole*).

```bash
klens plot samples/debate_bush_clinton_perot_1992.json --style geometry --output assets/vis/bush_1992_geometry.png
klens plot samples/scotus_trump_v_us_2024.json --style geometry --output assets/vis/scotus_trump_geometry.png
```

![Extended Geometric Relationships — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_geometry.png)

![Extended Geometric Relationships — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_geometry.png)

---

## 7. Choreographed 3D Concept Fields Video (`--video`)

Render a 3-act HD MP4 camera tour that solves for the optimal unoccluded 3D vantage $(\text{azim}^*, \text{elev}^*)$ maximizing pairwise concept separation:
1. **Act I (2D Plan → Side-Elevation Peel-Apart)**: Tilts from `78°` overhead down to `14°` edge-on so overlapping 2D shadows visibly peel apart into `PC3` strata.
2. **Act II (3D Azimuth Orbit & Live Round Playback)**: Sweeps $240^\circ$ while animating participant paths and plumb-line drop stems from Round 1 to the final round.
3. **Act III (Optimal Vantage Lock)**: Settles smoothly onto $(\text{azim}^*, \text{elev}^*)$ for final inspection.

```bash
# CLI one-liner (requires ffmpeg in PATH)
klens plot samples/debate_bush_clinton_perot_1992.json \
  --video out/bush_clinton_perot_3d_fields.mp4

klens run samples/scotus_trump_v_us_2024.json \
  --style fields \
  --plot out/scotus_trump_fields.png \
  --video out/scotus_trump_3d_fields.mp4
```

---

## 8. Zero-Dependency 6-Tab Interactive HTML5 Explorer (`--html`)

Export any deliberation into a standalone, offline-ready HTML file containing six synchronized tabs:
1. **2D Spatial Map**: Round-by-round trajectories, concept pins, and clickable Cluster Lens highlighting.
2. **Alluvial Faction-Flow**: Interactive coalition ribbons and wedge concepts.
3. **Narrative Insights**: Framing anchors, conceders, and catalyst bridge turns.
4. **Spectral Rigor**: Walk-forward forecast gap, isolation rhythm, and exact $d$-dim alignment shift.
5. **3D Concept Fields**: Live drag-to-orbit 3D strata with plumb-line stems and overlap telemetry.
6. **Positional Shapes**: Click any combination of participants to drape and compare their 3D positional membranes across concept strata while scrubbing rounds.

```bash
klens run samples/debate_bush_clinton_perot_1992.json \
  --style envelopes \
  --plot out/bush_envelopes.png \
  --html out/bush_interactive.html
```

---

## 8B. Furnas 3D+2D Archival Observatory & Three.js Potential Wells (`--style dynamics`)

`--style dynamics --html <out.html>` exports a zero-CDN standalone **Furnas 3D+2D Observatory** combining Three.js WebGL **topological potential wells** $V(x,z) = -\rho(x,z)$ (with a live `Wells` / `Peaks` toggle and `W` hotkey) with live in-browser rendering of **all 20 Archival Observatory lenses** inside **`Views (20)`** (`⌘K`). Key Stage A observatory instruments include:
- **Hungarian Migration Arcs**: Luminous parabolic arcs tracing cross-coalition realignments between consecutive rounds.
- **Diegetic Role Crowns**: Geometric orbital rings around speaker spheres encoding `Consensus`, `Contrarian`, `Outlier`, `Orthogonal`, and `Procedural` roles alongside true `spoken_mask` active orbs vs. carried-forward silent ghosts.
- **Spoiler-Free Causal Curtain**: Scrubs deliberations causally so future alerts and Field Notes unlock only as the timeline reaches them.
- **Living Field Notes**: Guided narrative beats jumping straight to reframing pivots, orthogonal peaks, coalition migrations, Evidence Collapse Points, and terminal audits.
- **20/20 Live L2 Lens Stage**: Click any of the 20 lenses in `Views (20)` to render its interactive SVG broadsheet in-place (with live Paper/Dark toggle, `Export SVG`, and full-height `Dossier SVG`), while the 3D viewport docks cleanly into picture-in-picture.

```bash
klens plot samples/fomc_monetary_policy_aug2011.json \
  --encoder dense --backbone minilm \
  --style dynamics \
  --html out/fomc_aug2011_dynamics_3d.html \
  --output out/fomc_aug2011_dynamics_static.png
```

![3D Concept Manifold — FOMC Aug 2011 Historic 3-Dissent](../assets/vis/dynamics_fomc_aug2011.png)

![3D Concept Manifold — Plato Symposium (67 Rounds)](../assets/vis/dynamics_plato_symposium.png)

---

## 9. Python API Quick Reference

All 20 Archival Observatory styles can be rendered directly from a `klens.bundle.v1` payload (zero Matplotlib required) via `render_lens_svg`, `render_lens_file`, and `export_furnas_html`; legacy Matplotlib helpers remain available opt-in:

```python
from klens.engine import AnalysisRequest, run_analysis
from klens.render_svg import ALL_SVG_STYLES, render_lens_file, render_lens_svg
from klens.ui_bundle import export_furnas_html

# 1. Single-pass analysis -> Archival Observatory SVG/PNG/PDF across all 20 styles
res = run_analysis(AnalysisRequest(transcript_path="samples/debate_bush_clinton_perot_1992.json"))
render_lens_file(res.bundle, "triad", "out/bush_triad.png", theme="paper", density="dossier", png_scale=2.0)
render_lens_file(res.bundle, "geometry", "out/bush_geometry.svg", theme="paper", density="dossier")
render_lens_file(res.bundle, "spectrum", "out/bush_spectrum.pdf", theme="paper", density="dossier")

# 2. Render a single atomic panel (e.g. spectrum::waterfall or basins::phase_portrait)
panel_svg = render_lens_svg(res.bundle, "spectrum", panel="waterfall", width=720, height=480, theme="paper")

# 3. Export offline Furnas 3D+2D Observatory HTML (Three.js + all 20 live lenses in Views (20))
export_furnas_html(res, output_path="out/bush_observatory.html")

# 4. Legacy Matplotlib helpers & 3D Concept Fields MP4 tour
from klens import (
    export_dynamics_threejs_html,
    export_interactive_timeline_html,
    plot_from_transcript_file,
    render_concept_fields_video,
)

processor, out_png = plot_from_transcript_file(
    transcript_path="samples/debate_bush_clinton_perot_1992.json",
    output_path="out/bush_triad_legacy.png",
    style="triad",
    show=False,
)
render_concept_fields_video(processor, output_path="out/bush_3d_tour.mp4", fps=24, duration_sec=14.0)
```
