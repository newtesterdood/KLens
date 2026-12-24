# 14 · Complete 27-Lens Visual Atlas

[← 13 · Archival Monographs, Videos & Dual 3D/2D Compare](13-archival-monographs-and-dual-surface-compare.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#14-complete-27-lens-visual-atlas) | [15 · Automated CLI, Batch Benchmarks & Verification →](15-automated-cli-benchmarks-and-verification.md)

**Full Title:** All 27 Archival Observatory Plates Rendered Live (`21` Tier-A + `C1–C5` Epistemic Bedrock + Plate `R1`)  
**Renderer:** Deterministic Headless SVG (`src/klens/ui_assets/headless_render.mjs`) + `rsvg-convert` (`1500px` wide PNGs)

## Original Source Research & References

- **[Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis](https://arxiv.org/abs/2608.05956)** — Nuzhat Khan and Indrakshi Dey (2026) (`arXiv:2608.05956 [cs.MA]`) · Modules: `spectral.py, vis_spectrum.py, vis_basins.py`
- **[Conformal Koopman Certificates for Nonlinear Multi-Agent Consensus on Time-Evolving Graphs](https://arxiv.org/abs/2610.28285)** — Indrakshi Dey and Nicola Marchetti (2026) (`arXiv:2610.28285`) · Modules: `spectral.py, vis_conformal.py, evidence.py`
- **[Multi-Agent, Multi-Scale Systems with the Koopman Operator](https://arxiv.org/abs/2506.15589)** — Craig Bakker (2025) (`arXiv:2506.15589 [math.DS]`) · Modules: `spectral.py, stream.py`
- **[Understanding Agent Scaling in LLM-Based Multi-Agent Systems via Diversity](https://arxiv.org/abs/2602.03794)** — Yingxuan Yang, Chengrui Qu, Muning Wen, Laixi Shi, Ying Wen, Weinan Zhang, Adam Wierman, and Shangding Gu (2026) (`arXiv:2602.03794`) · Modules: `channels.py, spectral.py, vis_leverage.py`
- **[When Agents Disagree: The Selection Bottleneck in Multi-Agent LLM Pipelines](https://arxiv.org/abs/2603.20324)** — Artem Maryanskyy, Dmitry Budnikov, and Alibek T. Kaliyev (2026) (`arXiv:2603.20324`) · Modules: `spectral.py, vis_triad.py, geometry.py`
- **[DISSENT: Breaking False Consensus in Multi-Agent Debate via Evidence-Grounded Adaptive Control](https://arxiv.org/abs/2612.03780)** — Chuyi Kong, Wenya Xie, Yiming Wu, Wei Gao, and Jing Ma (2026) (`arXiv:2612.03780`) · Modules: `evidence.py, vis_integrity.py, alerts.py`
- **[Belief Engine: Configurable and Inspectable Stance Dynamics in Multi-Agent LLM Deliberation](https://arxiv.org/abs/2605.15343)** — Joshua C. Yang, Maurice Flechtner, Damian Dailisan, and Michiel A. Bakker (2026) (`NeurIPS 2026 / arXiv:2605.15343`) · Modules: `encoders.py, evidence.py, vis_integrity.py`
- **[Not All Flips Are Conformity: Decomposing Stance Convergence in Multi-Agent LLM Debate](https://arxiv.org/abs/2606.00820)** — Xiqi Hao, Zengqing Wu, Yu-Xuan Qiu, Chuan Xiao, Ruiqi Xu, Shuyuan Zheng, and Jianbin Qin (2026) (`arXiv:2606.00820`) · Modules: `evidence.py, vis_integrity.py`
- **[The Bayesian Echo Chamber: Modeling Social Influence via Linguistic Accommodation](https://proceedings.mlr.press/v38/guo15.html)** — Fangjian Guo, Charles Blundell, Hanna Wallach, and Katherine Heller (2015) (`AISTATS 2015 · PMLR 38:316–324`) · Modules: `calibration/placebos.py`
- **Foundational Lineage · Representational Congruence** — Mantel (1967), Cancer Research 27(2):209–220; Kriegeskorte, Mur & Bandettini (2008), Front. Syst. Neurosci. 2:4; Kornblith, Norouzi, Lee & Hinton (2019), ICML 2019 (PMLR 97:3519–3529) (`3 classical works`) · Modules: `calibration/congruence.py, calibration/descriptors.py`
- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)

## Overview

KLens ships **27 distinct Archival Observatory lenses**—21 Tier-A analytical lenses, 5 Epistemic Bedrock plates (`C1–C5`), and Plate `R1` (`replication_evidence`). This visual atlas renders **every single one of the 27 lenses** live from real KLens engine outputs at full publication resolution, paired with its mathematical invariant, visual channel grammar, known blind spots, source papers, and exact `klens plot` CLI command.

| # | Style ID | Plate Title | Family | Dataset & Config | Live Walkthrough |
|---|---|---|---|---|---|
| 01 | `dynamics` | 3D Concept Manifold & Dynamics | 3D & Manifold Geometry | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [11](11-dynamical-basins-flow-and-3d-manifold-lenses.md) |
| 02 | `paths` | Directed Semantic Paths | Dynamics, Flow & Narrative | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [07](07-comparative-ab-and-multi-run-matrix.md) |
| 03 | `footprints` | Small-Multiples Positional Footprints | 3D & Manifold Geometry | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [11](11-dynamical-basins-flow-and-3d-manifold-lenses.md) |
| 04 | `triad` | Geometric Triad Compass & Eigenmode Tug-of-War | Dissent, Integrity & Channels | `samples/fda_aducanumab_adcom.json` (`hybrid/minilm`) | [03](03-triad-dissent-and-procedural-chairs.md) |
| 05 | `flow` | Alluvial Faction-Flow & Wedge Terms | Dynamics, Flow & Narrative | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [11](11-dynamical-basins-flow-and-3d-manifold-lenses.md) |
| 06 | `conformal` | Conformal Koopman Certification & Conditioning Audit | Certification & Spectral Rigor | `samples/debate_bush_clinton_perot_1992_full.json` (`tfidf · Split-CP (31 traces)`) | [04](04-conformal-certification-and-spectral-rigor.md) |
| 07 | `rigor` | Spectral Rigor & Out-of-Sample Walk-Forward Audit | Certification & Spectral Rigor | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [04](04-conformal-certification-and-spectral-rigor.md) |
| 08 | `integrity` | Deliberation Integrity, Conformity & Belief Engine Audit | Dissent, Integrity & Channels | `samples/real_llm_debate_bitcoin.json` (`hybrid/minilm + DeBERTa NLI`) | [05](05-integrity-belief-engine-and-nli-stance.md) |
| 09 | `spectrum` | Multi-Mode Spectral Waterfall & Transient-Growth Seismograph | Certification & Spectral Rigor | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [04](04-conformal-certification-and-spectral-rigor.md) |
| 10 | `basins` | Koopman Dynamical Phase-Portrait & Basin Streamlines | Dynamics, Flow & Narrative | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [11](11-dynamical-basins-flow-and-3d-manifold-lenses.md) |
| 11 | `geometry` | Extended Geometric Relationships Atlas (Layer 2) | Dissent, Integrity & Channels | `samples/real_llm_debate_bitcoin.json` (`hybrid/minilm`) | [05](05-integrity-belief-engine-and-nli-stance.md) |
| 12 | `leverage` | Spectral Leverage & Counterfactual Keystone Map | Dissent, Integrity & Channels | `samples/fda_aducanumab_adcom.json` (`hybrid/minilm`) | [03](03-triad-dissent-and-procedural-chairs.md) |
| 13 | `channels` | K-Channels Perspective Atlas | Dissent, Integrity & Channels | `samples/real_llm_debate_bitcoin.json` (`hybrid/minilm`) | [05](05-integrity-belief-engine-and-nli-stance.md) |
| 14 | `narrative` | Deliberation Narrative & Framing Asymmetry | Dynamics, Flow & Narrative | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [06](06-counterfactual-steering-and-rerun.md) |
| 15 | `shortcut` | Counterfactual Centroid-Blending Shortcut | Dynamics, Flow & Narrative | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [06](06-counterfactual-steering-and-rerun.md) |
| 16 | `fields` | 3D Concept Fields & Planar Distinction | 3D & Manifold Geometry | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [11](11-dynamical-basins-flow-and-3d-manifold-lenses.md) |
| 17 | `envelopes` | 3D Positional Envelopes & Silhouette Overlap | 3D & Manifold Geometry | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [11](11-dynamical-basins-flow-and-3d-manifold-lenses.md) |
| 18 | `ribbons` | Stacked-Strata Vertical Ribbons | 3D & Manifold Geometry | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [11](11-dynamical-basins-flow-and-3d-manifold-lenses.md) |
| 19 | `evolution` | Compact Spectral & Centroid Evolution | Dynamics, Flow & Narrative | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [12](12-spectral-telemetry-congruence-and-provenance-lenses.md) |
| 20 | `telemetry` | Spectral Telemetry Dashboard (Unit Disk & Envelope) | Certification & Spectral Rigor | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [12](12-spectral-telemetry-congruence-and-provenance-lenses.md) |
| 21 | `diagnostic` | Operational Diagnostic & Semantic Synthesis | Certification & Spectral Rigor | `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) | [12](12-spectral-telemetry-congruence-and-provenance-lenses.md) |
| 22 | `applicability` | C1 · 3-Way Descriptor Applicability & Conservation Bedrock | Epistemic Bedrock (C1–C5 & R1) | `samples/scotus_bruen_oral_argument.json` (`hybrid/minilm`) | [08](08-calibration-and-epistemic-bedrock.md) |
| 23 | `placebos` | C2 · Two-Axis Echo & Causal Placebo Bedrock | Epistemic Bedrock (C1–C5 & R1) | `samples/scotus_bruen_oral_argument.json` (`hybrid/minilm`) | [08](08-calibration-and-epistemic-bedrock.md) |
| 24 | `congruence` | C3 · Multi-Backbone Congruence & Mask-Null Ceiling Bedrock | Epistemic Bedrock (C1–C5 & R1) | `samples/ (minilm vs. bge-base calibration)` (`cached ONNX int8`) | [12](12-spectral-telemetry-congruence-and-provenance-lenses.md) |
| 25 | `encoder` | C4 · Encoder Trade-Offs & Calibration Diagnostics Bedrock | Epistemic Bedrock (C1–C5 & R1) | `samples/ (minilm vs. bge-base calibration)` (`cached ONNX int8`) | [08](08-calibration-and-epistemic-bedrock.md) |
| 26 | `provenance` | C5 · Research Provenance & 14-Paper Canon Bedrock | Epistemic Bedrock (C1–C5 & R1) | `14-Paper Canon + 1992 Debate Split-CP` (`14/14 verified receipts`) | [12](12-spectral-telemetry-congruence-and-provenance-lenses.md) |
| 27 | `replication_evidence` | Replication Evidence & Credit Boundary Plate | Epistemic Bedrock (C1–C5 & R1) | `14-Paper Author Validation Suite` (`14/14 PASS receipts`) | [09](09-14-paper-replications-and-monographs.md) |

## 01 · `dynamics` — 3D Concept Manifold & Dynamics

**Family:** 3D & Manifold Geometry · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2608.05956`, `2506.15589`, `2410.19685`  
**Mathematical Invariant:** Potential surface V(x,z), turn-by-turn contraction rate r(t) = ln(D_{t-1}/D_t), reframing pivots, and Hungarian migrations  
**Visual Channels:** Isometric contour surface = concept basin density; ribbon height/ink = convergence rate r(t) (Sage contraction vs. Sienna expansion); Ochre rings = reframing pivots.  
**Known Blind Spots:** Isometric 2D projection of 3D relief introduces perspective foreshortening; use 3D Journey for interactive orbit or Paths/Fields for exact orthogonal coordinates.

![01 · 3D Concept Manifold & Dynamics](../media/lenses/01-dynamics.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style dynamics --theme dark -o out/dynamics.png
```

## 02 · `paths` — Directed Semantic Paths

**Family:** Dynamics, Flow & Narrative · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2602.12583`, `2602.03794`  
**Mathematical Invariant:** Speaker trajectories z_i(1) -> z_i(T) projected on (PC1, PC2) with centroid drift z_bar(t) and maximum-curvature inflection turns  
**Visual Channels:** Hollow diamond = opening stance R1; filled disk = final stance R_T; directed polyline = round-to-round motion; dashed line = consensus centroid drift; callouts = peak inflection utterances.  
**Known Blind Spots:** 2D PCA captures only the top two variance axes; speakers moving purely along PC3+ appear stationary. Inspect explained-variance ratios and cross-check Fields/Rigor.

![02 · Directed Semantic Paths](../media/lenses/02-paths.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style paths --theme folio -o out/paths.png
```

## 03 · `footprints` — Small-Multiples Positional Footprints

**Family:** 3D & Manifold Geometry · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2410.19685`  
**Mathematical Invariant:** Per-speaker normalized concept commitment simplex a_hat_i(t) in Delta^{K-1} comparing Round 1 vs. Final Round  
**Visual Channels:** Radial spokes = K extracted macro-concepts; dashed contour = Round 1 silhouette; filled polygon = terminal silhouette; small-multiple grid = zero inter-speaker occlusion.  
**Known Blind Spots:** Polar area scales quadratically with radius and hides intermediate round reversals between R1 and R_T; use Ribbons or Flow to track intermediate round transitions.

![03 · Small-Multiples Positional Footprints](../media/lenses/03-footprints.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style footprints --theme folio -o out/footprints.png
```

## 04 · `triad` — Geometric Triad Compass & Eigenmode Tug-of-War

**Family:** Dissent, Integrity & Channels · **Dataset:** `samples/fda_aducanumab_adcom.json` (`hybrid/minilm`) · **Papers:** `2603.20324`, `2608.05956`, `2606.00820`  
**Mathematical Invariant:** Multi-cluster local residual d_i^local, dispute-axis angle theta_i (0/90/180 deg), MAD-Z significance, and primal lambda_2 eigenvector loadings  
**Visual Channels:** Polar angle theta = 0 deg Consensus / 90 deg Orthogonal wedge (Ochre/Indigo) / 180 deg Contrarian wedge (Sienna); radius = local residual d_i^local; star badge = MAD Z >= 2.0 significance; Panel B signed bars = lambda_2 eigenvector tug-of-war.  
**Known Blind Spots:** Triad Geometry and procedural_score are KLens originals (not in 2608.05956 or 2603.20324). Sub-dominant lambda_2 loadings track primary bilateral tug-of-war rather than 3rd-party sabotage; at d=300 TF-IDF sparsity, cosines shrink toward 0.

![04 · Geometric Triad Compass & Eigenmode Tug-of-War](../media/lenses/04-triad.png)

```bash
klens plot samples/fda_aducanumab_adcom.json --style triad --theme folio -o out/triad.png
```

## 05 · `flow` — Alluvial Faction-Flow & Wedge Terms

**Family:** Dynamics, Flow & Narrative · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2506.15589`, `2602.03794`  
**Mathematical Invariant:** Round-by-round coalition partitions aligned via Hungarian optimal matching, merge/split events, and inter-faction wedge terms  
**Visual Channels:** Vertical bands = round-t coalitions sized by membership; curved ribbons = individual speaker flows; band labels = salient faction/wedge vocabulary.  
**Known Blind Spots:** Discrete cluster boundaries can discretize smooth ideological gradients; always compare against continuous pairwise cosines in Rigor or soft commitments in Envelopes.

![05 · Alluvial Faction-Flow & Wedge Terms](../media/lenses/05-flow.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style flow --theme folio -o out/flow.png
```

## 06 · `conformal` — Conformal Koopman Certification & Conditioning Audit

**Family:** Certification & Spectral Rigor · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`tfidf · Split-CP (31 traces)`) · **Papers:** `2610.28285`  
**Mathematical Invariant:** Split CP prefactor q_{1-delta} on s(zeta) = max_k d_k/(rho_hat^k d_0), Corollary 1 deadlines T_CK(eps), and Section IV-4 kappa(W) vs. RFF width D sweep  
**Visual Channels:** Log-scale Panel A = observed d_k/d_0 (ink) vs. C=1 (Sienna dashed), Split CP q_{1-delta} band (Indigo), and kappa(W) bound (Ochre dotted); Panel B = T(eps) curves; Panel C = nonconformity score cutoff; Panel D = RFF width D vs. kappa(W) stability.  
**Known Blind Spots:** Single-trace 'rolling_empirical' mode is NOT exchangeable and is explicitly badged as diagnostic; finite-sample Split CP requires '--calibration-dir' with n_cal >= 9 at delta=0.10 (otherwise q = inf).

![06 · Conformal Koopman Certification & Conditioning Audit](../media/lenses/06-conformal.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style conformal --theme folio -o out/conformal.png
```

## 07 · `rigor` — Spectral Rigor & Out-of-Sample Walk-Forward Audit

**Family:** Certification & Spectral Rigor · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2608.05956`, `2610.28285`, `2603.20324`, `guo2015_echo`, `1112.3670`  
**Mathematical Invariant:** Causal 1-step walk-forward Koopman error vs. naive persistence, WF fit confidence in [0,1], and exact d-dimensional pairwise cosine shifts (zero PCA distortion)  
**Visual Channels:** Error bars/lines = Koopman 1-step OOS error vs. naive persistence; confidence gauge = WF Fit Conf; pairwise matrix/dumbbell = exact d-dim R1 vs. R_T cosine shifts.  
**Known Blind Spots:** Very short traces (T <= 3) yield few causal holdout steps and noisy WF confidence; interpret T_cert cautiously whenever WF Fit Conf < 0.40.

![07 · Spectral Rigor & Out-of-Sample Walk-Forward Audit](../media/lenses/07-rigor.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style rigor --theme folio -o out/rigor.png
```

## 08 · `integrity` — Deliberation Integrity, Conformity & Belief Engine Audit

**Family:** Dissent, Integrity & Channels · **Dataset:** `samples/real_llm_debate_bitcoin.json` (`hybrid/minilm + DeBERTa NLI`) · **Papers:** `2612.03780`, `2605.15343`, `2606.00820`, `2610.28285`, `2608.02827`, `1009.2653`  
**Mathematical Invariant:** Evidence novelty decay & ECP (2612.03780), transition taxonomy (2606.00820), log-odds Belief Engine (u, a) with R^2 gating (2605.15343), and Theorem 2 conformal margin (2610.28285)  
**Visual Channels:** Panel A = Sage novelty rate vs. dotted disagreement norm + ECP marker; Panel B = stacked Evidence Shift (Sage) / Echo Assimilation (Sienna) / Isolation (Indigo); Panel C = (u, a) map with dashed low-R^2 ghosts (<0.25); Panel D = signed stance S_i(t) vs. Theorem 2 margin band.  
**Known Blind Spots:** HONEST EPISTEMIC LIMIT: Unsupervised novelty/echo metrics measure semantic saturation, NOT factual truth (FCR AUROC = 0.37–0.52 without an external verifier; 37% self-flip baseline in 2606.00820). Check the Stance Source badge: TF-IDF/SVD is negation-blind; use Hybrid NLI for signed polarity.

![08 · Deliberation Integrity, Conformity & Belief Engine Audit](../media/lenses/08-integrity.png)

```bash
klens plot samples/real_llm_debate_bitcoin.json --style integrity --theme folio -o out/integrity.png
```

## 09 · `spectrum` — Multi-Mode Spectral Waterfall & Transient-Growth Seismograph

**Family:** Certification & Spectral Rigor · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2608.05956`, `2506.15589`, `2602.03794`, `2608.02827`  
**Mathematical Invariant:** Causal prefix sub-dominant modes |lambda_2(t)|..|lambda_5(t)|, complex oscillation periods P_k = 2*pi/|arg(lambda_k)|, and exact operator power norms ||K_sub^k||_2 vs. |lambda_2|^k  
**Visual Channels:** Panel A = causal prefix curves across Sage (<0.85), Ochre (0.85-1.0), and Sienna (>=1.0) bands; Panel B = complex unit disk with conjugate period arcs; Panel C = Sienna ||K_sub^k||_2 vs. Indigo dashed |lambda_2|^k gap.  
**Known Blind Spots:** Short horizons (T <= 5) cap deflated operator rank and can under-sample slow oscillation periods; always check Henrici non-normality nu_F alongside |lambda_2|.

![09 · Multi-Mode Spectral Waterfall & Transient-Growth Seismograph](../media/lenses/09-spectrum.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style spectrum --theme folio -o out/spectrum.png
```

## 10 · `basins` — Koopman Dynamical Phase-Portrait & Basin Streamlines

**Family:** Dynamics, Flow & Narrative · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2608.05956`, `2506.15589`  
**Mathematical Invariant:** Induced Koopman velocity field v(x,y) = E[z_{t+1}-z_t | x,y], flow divergence div(v), radial contraction v_rad(r), and empirical vs. 1-step predicted vectors  
**Visual Channels:** Streamline arrows = induced Koopman flow direction; Sage shading = contractive sink (div v < 0); Ochre shading = expansive repeller (div v > 0); Panel B2 solid ink vs. dashed Indigo arrows = actual vs. predicted step.  
**Known Blind Spots:** Mesh flow extrapolates outside the convex hull of observed speaker points; KLens modulates streamline opacity by walk-forward confidence so low-confidence fields are never misread as exact physics.

![10 · Koopman Dynamical Phase-Portrait & Basin Streamlines](../media/lenses/10-basins.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style basins --theme folio -o out/basins.png
```

## 11 · `geometry` — Extended Geometric Relationships Atlas (Layer 2)

**Family:** Dissent, Integrity & Channels · **Dataset:** `samples/real_llm_debate_bitcoin.json` (`hybrid/minilm`) · **Papers:** `2603.20324`, `2608.02827`, `2602.12583`, `2410.19685`, `1009.2653`  
**Mathematical Invariant:** 15 non-mutually-exclusive Layer-2 speaker/room descriptors (Anchor, Bridge, Wedge, Reframer, Orbiter, Spiral, Pendulum, Overton Shadow, Procedural, PR_i, Polytope, Shear, Limit Cycle) with adaptive null-Z calibration  
**Visual Channels:** Panel A = heatmap matrix of continuous [0,1] Layer-2 scores + adaptive tags; Panel B = cos(v_i, v_group) vs. persistence cos(v_i(t), v_i(t-1)) with -0.50 Pendulum floor; Panel C = Grassmannian rotation Theta(V_{t-1}, V_t) + Delta K*; Panel D = internal effective rank PR_i.  
**Known Blind Spots:** Only Tier-1 descriptors (procedural, effective_rank, orbiter, anchor + within-backbone radial_velocity, spiral, shadow) are invariant across perturbations; Tier-2 descriptors (bridge, reframer, wedge) are subspace/applicability-sensitive (verify in C1 Applicability & C4 Encoder).

![11 · Extended Geometric Relationships Atlas (Layer 2)](../media/lenses/11-geometry.png)

```bash
klens plot samples/real_llm_debate_bitcoin.json --style geometry --theme folio -o out/geometry.png
```

## 12 · `leverage` — Spectral Leverage & Counterfactual Keystone Map

**Family:** Dissent, Integrity & Channels · **Dataset:** `samples/fda_aducanumab_adcom.json` (`hybrid/minilm`) · **Papers:** `2602.03794`, `2602.12583`, `1009.2653`, `guo2015_echo`, `1112.3670`  
**Mathematical Invariant:** Leave-one-out counterfactual shifts Delta|lambda_2|^{(-i)} and Delta K*^{(-i)} plus directed lead-lag vocabulary transfer L_{ij}  
**Visual Channels:** X-axis = friction leverage Delta|lambda_2|^{(-i)} (Sage left = Keystone Stabilizer, Sienna right = friction); Y-axis = diversity leverage Delta K*^{(-i)} (+ = Diversity Keystone); bubble area = active spoken rounds; Panel B = directed row -> column lexical adoption matrix L_{ij}.  
**Known Blind Spots:** LOO counterfactuals remove speaker i from the state matrix without re-generating counterfactual replies from remaining speakers; directed L_{ij} measures lexical adoption, not causal persuasion without C2 placebo gating.

![12 · Spectral Leverage & Counterfactual Keystone Map](../media/lenses/12-leverage.png)

```bash
klens plot samples/fda_aducanumab_adcom.json --style leverage --theme folio -o out/leverage.png
```

## 13 · `channels` — K-Channels Perspective Atlas

**Family:** Dissent, Integrity & Channels · **Dataset:** `samples/real_llm_debate_bitcoin.json` (`hybrid/minilm`) · **Papers:** `2602.03794`  
**Mathematical Invariant:** Participation-ratio effective reasoning channels K*(t) = (sum s_k^2)^2 / sum s_k^4, K*/N utilization, named perspective basis, and causal NNLS conclusion survival  
**Visual Channels:** Panel A = K*(t) trajectory vs. N ceiling and Spread gate; Panel B = named orthogonal perspective bars; Panel C = causal NNLS survival weights; Panel D = LOO Delta K* diversity keystones.  
**Known Blind Spots:** Raw uncentered K* depends on embedding anisotropy and cast size N; never compare raw K* across different backbones without pairing K*/N_active and encoder stamp (epistemic guard for 2602.03794).

![13 · K-Channels Perspective Atlas](../media/lenses/13-channels.png)

```bash
klens plot samples/real_llm_debate_bitcoin.json --style channels --theme folio -o out/channels.png
```

## 14 · `narrative` — Deliberation Narrative & Framing Asymmetry

**Family:** Dynamics, Flow & Narrative · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2612.03780`, `2605.15343`, `guo2015_echo`, `1112.3670`  
**Mathematical Invariant:** Framing Anchor vs. Co-opted Conceder asymmetry, opening agenda provenance alignment, and catalyst bridge turns  
**Visual Channels:** Directional bars/arcs = net framing pull (Indigo anchor vs. Sienna concession); timeline callouts = verbatim bridge turns rotating the group axis.  
**Known Blind Spots:** Opening agenda alignment (Power Sets Agenda) can arise from formal meeting structure (e.g., Chief Justice or Fed Chair introducing the docket) rather than informal persuasion; verify with C2 Placebos.

![14 · Deliberation Narrative & Framing Asymmetry](../media/lenses/14-narrative.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style narrative --theme folio -o out/narrative.png
```

## 15 · `shortcut` — Counterfactual Centroid-Blending Shortcut

**Family:** Dynamics, Flow & Narrative · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2608.05956`, `2610.28285`  
**Mathematical Invariant:** Exact state-space transform z'_i(t) = z_bar(t) + (1 - alpha)^{t - t_0 + 1}(z_i(t) - z_bar(t)) on read-only Z.npz comparing baseline vs. steered ||Delta(t)||_2 and |lambda_2|  
**Visual Channels:** Sienna solid curve = observed baseline ||Delta(t)||_2; Sage dashed curve = steered counterfactual; Ochre vertical dashed rule = intervention onset round t_0.  
**Known Blind Spots:** Mathematical state-space sensitivity counterfactual on Z.npz, NOT an online LLM prompt-injection loop; it assumes linear damping toward z_bar(t) without modeling counter-reactions.

![15 · Counterfactual Centroid-Blending Shortcut](../media/lenses/15-shortcut.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style shortcut --theme folio -o out/shortcut.png
```

## 16 · `fields` — 3D Concept Fields & Planar Distinction

**Family:** 3D & Manifold Geometry · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2608.05956`, `2602.03794`  
**Mathematical Invariant:** K macro-concept scalar fields f_m in R^d with in-plane energy eta_m = ||P_12 f_m||_2, vertical PC3 elevation z_m, and exact d-dim co-activation overlap Omega_AB & angle theta_AB  
**Visual Channels:** Solid floor contours = high in-plane energy (near z=0); dashed contours = out-of-plane PC3 strata; Panel B = PC1 x PC3 vertical separation; Panel D = exact d-dim Omega_AB & angle theta (zero PCA loss).  
**Known Blind Spots:** Panels A–C visualize the top 3 principal components (PC1–PC3); residual energy res_fid_m = sqrt(1 - eta^2 - pc3^2) lives in PC4+ and is only exact in Panel D's d-dimensional matrix.

![16 · 3D Concept Fields & Planar Distinction](../media/lenses/16-fields.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style fields --theme folio -o out/fields.png
```

## 17 · `envelopes` — 3D Positional Envelopes & Silhouette Overlap

**Family:** 3D & Manifold Geometry · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2602.03794`  
**Mathematical Invariant:** Speaker commitment simplex a_hat_i in Delta^{K-1}, volumetric overlap O_ij = sum min(a_im, a_jm), Herfindahl sharpness H_conc = sum a_im^2, and shift Delta_TV = 0.5||a(T)-a(1)||_1  
**Visual Channels:** Panel A arm thickness = commitment share a_hat_im across PC3 strata; Panel B = exact O_ij heatmap; Panel C = Herfindahl sharpness H_conc (x) vs. total-variation positional shift Delta_TV (y).  
**Known Blind Spots:** 3D membrane overlays saturate visually above 3–4 focal actors; use Footprints or Ribbons for unoccluded all-speaker inspection when N >= 8.

![17 · 3D Positional Envelopes & Silhouette Overlap](../media/lenses/17-envelopes.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style envelopes --theme folio -o out/envelopes.png
```

## 18 · `ribbons` — Stacked-Strata Vertical Ribbons

**Family:** 3D & Manifold Geometry · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2602.03794`  
**Mathematical Invariant:** Per-speaker vertical commitment spine across PC3-ordered strata synchronized with mean pairwise silhouette overlap O_bar(t) vs. K*(t)  
**Visual Channels:** Panel A vertical ribbon width = commitment share per PC3-ordered stratum; Panel B dual series = mean positional overlap O_bar(t) vs. effective channels K*(t).  
**Known Blind Spots:** Vertical stratum ordering follows PC3 sign (arbitrary up to reflection); compare magnitudes and separation rather than absolute top-vs.-bottom polarity.

![18 · Stacked-Strata Vertical Ribbons](../media/lenses/18-ribbons.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style ribbons --theme folio -o out/ribbons.png
```

## 19 · `evolution` — Compact Spectral & Centroid Evolution

**Family:** Dynamics, Flow & Narrative · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2608.05956`  
**Mathematical Invariant:** Multi-round trajectory overview combining centroid drift, disagreement norm D(t), and sub-dominant spectral trajectory |lambda_2(t)|  
**Visual Channels:** Synchronized round axis aligning centroid trajectory, spread norm, and |lambda_2(t)| stability zone.  
**Known Blind Spots:** Omits non-normal transient growth, conformal prefactors, and per-speaker Triad roles; drill into Spectrum, Conformal, or Triad before citing operational verdicts.

![19 · Compact Spectral & Centroid Evolution](../media/lenses/19-evolution.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style evolution --theme folio -o out/evolution.png
```

## 20 · `telemetry` — Spectral Telemetry Dashboard (Unit Disk & Envelope)

**Family:** Certification & Spectral Rigor · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2608.05956`, `2610.28285`  
**Mathematical Invariant:** Complex Koopman eigenvalues {mu_j} on unit disk, disagreement norm ||Delta(t)|| vs. C|lambda_2|^t, 2D manifold drift, and k-step lifted forecast  
**Visual Channels:** Panel A = complex unit disk (Sienna sub-dominant lambda_2); Panel B = ink observed ||Delta(t)|| vs. Indigo dashed envelope and Ochre T_cert deadline; Panel C = (PC1, PC2) drift; Panel D = forward forecast.  
**Known Blind Spots:** Panel B's uncalibrated C=1 envelope under-covers real transcripts (0-24%); always audit calibrated finite-sample bounds in the Conformal plate (2610.28285).

![20 · Spectral Telemetry Dashboard (Unit Disk & Envelope)](../media/lenses/20-telemetry.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style telemetry --theme folio -o out/telemetry.png
```

## 21 · `diagnostic` — Operational Diagnostic & Semantic Synthesis

**Family:** Certification & Spectral Rigor · **Dataset:** `samples/debate_bush_clinton_perot_1992_full.json` (`hybrid/minilm`) · **Papers:** `2608.05956`, `2603.20324`  
**Mathematical Invariant:** PCA landmark centroid map, per-agent disagreement ||z_i(t) - z_bar(t)|| vs. orthogonal threshold, pairwise cosine matrix, and semantic topic synthesis  
**Visual Channels:** Panel A = landmark paths + Sienna orthogonal ellipse; Panel B = per-speaker norm curves vs. dotted isolation threshold; Panel C = pairwise cosine heatmap; Panel D = verbatim synthesis & spectral summary.  
**Known Blind Spots:** Panel B measures distance from the global centroid (susceptible to Phantom Center on bipolar splits); confirm orthogonal vs. contrarian classification in Triad.

![21 · Operational Diagnostic & Semantic Synthesis](../media/lenses/21-diagnostic.png)

```bash
klens plot samples/debate_bush_clinton_perot_1992_full.json --style diagnostic --theme folio -o out/diagnostic.png
```

## 22 · `applicability` — C1 · 3-Way Descriptor Applicability & Conservation Bedrock

**Family:** Epistemic Bedrock (C1–C5 & R1) · **Dataset:** `samples/scotus_bruen_oral_argument.json` (`hybrid/minilm`) · **Papers:** `2603.20324`, `2410.19685`  
**Mathematical Invariant:** Strict 3-way partition computed_active + not_applicable + sparse_zero == M with zero singleton-pole leakage  
**Visual Channels:** Solid filled cells = computed_active; muted zero cells = genuine sparse_zero; diagonal-hatched cells = structurally not_applicable (excluded from correlation denominators).  
**Known Blind Spots:** Single-trace view inspects one deliberation's applicability gates; run Tab 04 Calibrate for corpus-wide applicability rates across backbones.

![22 · C1 · 3-Way Descriptor Applicability & Conservation Bedrock](../media/lenses/22-applicability.png)

```bash
klens plot samples/scotus_bruen_oral_argument.json --style applicability --theme folio -o out/applicability.png
```

## 23 · `placebos` — C2 · Two-Axis Echo & Causal Placebo Bedrock

**Family:** Epistemic Bedrock (C1–C5 & R1) · **Dataset:** `samples/scotus_bruen_oral_argument.json` (`hybrid/minilm`) · **Papers:** `guo2015_echo`, `1112.3670`, `2410.19685`  
**Mathematical Invariant:** LOTO global cone-centered innovation echo: Cohesion (fwd - cross_placebo) vs. Directionality (fwd - rev), origin-round stratification (t=1..4), and Q7 MDE alpha_95% bound  
**Visual Channels:** X-axis = Cohesion (fwd - cross_placebo); Y-axis = Directionality (fwd - rev); shaded quadrant = licensed causal uptake regime vs. reversible Markov topic walk; stratified curves = fixed origin round t.  
**Known Blind Spots:** Single-trace placebo tests have limited cross-trace donor pools; high-power MDE bounds (alpha_95% <= 0.5%) require multi-trace corpus evaluation via Tab 04 Calibrate.

![23 · C2 · Two-Axis Echo & Causal Placebo Bedrock](../media/lenses/23-placebos.png)

```bash
klens plot samples/scotus_bruen_oral_argument.json --style placebos --theme folio -o out/placebos.png
```

## 24 · `congruence` — C3 · Multi-Backbone Congruence & Mask-Null Ceiling Bedrock

**Family:** Epistemic Bedrock (C1–C5 & R1) · **Dataset:** `samples/ (minilm vs. bge-base calibration)` (`cached ONNX int8`) · **Papers:** `2602.03794`  
**Mathematical Invariant:** 11-point Segmentation Congruence Contract: mask-immune RDM Mantel, centered step cosine, 3-seed RANDOM_NULL mask floor, and P1–P4 perturbation resilience  
**Visual Channels:** Matrix cells = cross-backbone / cross-version mask-immune RDM Mantel & step cosine; Sienna dashed ceiling = 3-seed RANDOM_NULL floor; perturbation bars = P1–P4 stability.  
**Known Blind Spots:** High raw Tier-1 score with zero or negative excess over RANDOM_NULL does NOT prove semantic agreement; always read mask-immune RDM Mantel first.

![24 · C3 · Multi-Backbone Congruence & Mask-Null Ceiling Bedrock](../media/lenses/24-congruence.png)

```bash
klens calibrate samples --backbones minilm bge-base --precision fp32 --plot out/congruence.svg
```

## 25 · `encoder` — C4 · Encoder Trade-Offs & Calibration Diagnostics Bedrock

**Family:** Epistemic Bedrock (C1–C5 & R1) · **Dataset:** `samples/ (minilm vs. bge-base calibration)` (`cached ONNX int8`) · **Papers:** `2605.15343`, `2410.19685`  
**Mathematical Invariant:** Tier-1 (4 pure-dense + 3 hybrid) vs. Tier-2/3 invariance, per-trace RMS NLI scaling (r=0.266), adaptive vs. fixed threshold strip, and warmup phases I–IV  
**Visual Channels:** Top strip = adaptive (null-Z) vs. fixed cutoff alignment; bottom panels = active encoder/precision/RMS ratio stamp, warmup phases I–IV, and backbone trade-off comparison.  
**Known Blind Spots:** Lexical TF-IDF measures surface vocabulary overlap only (negation-blind); dense/hybrid ONNX int8 vs. fp32 precision trade-offs are explicit in Tab 04 Calibrate.

![25 · C4 · Encoder Trade-Offs & Calibration Diagnostics Bedrock](../media/lenses/25-encoder.png)

```bash
klens calibrate samples --backbones minilm bge-base --precision fp32 --plot out/encoder.svg
```

## 26 · `provenance` — C5 · Research Provenance & 14-Paper Canon Bedrock

**Family:** Epistemic Bedrock (C1–C5 & R1) · **Dataset:** `14-Paper Canon + 1992 Debate Split-CP` (`14/14 verified receipts`) · **Papers:** `2610.28285`, `2612.03780`, `2606.00820`  
**Mathematical Invariant:** Complete 14-paper + 4-lineage attribution map bound to active session dataset SHA-256, encoder stamp, and module-to-lens coverage  
**Visual Channels:** Structured canon ledger = 14 primary papers mapped to lenses/modules; lineage footer = 4 classical traditions; provenance receipt box = active session SHA-256 & configuration.  
**Known Blind Spots:** Attribution map summarizes scope boundaries; click individual paper cards in Tab 05 to execute live per-paper assertion receipts.

![26 · C5 · Research Provenance & 14-Paper Canon Bedrock](../media/lenses/26-provenance.png)

```bash
klens replicate all --mode fast && klens plot samples/debate_bush_clinton_perot_1992_full.json --style provenance -o out/provenance.png
```

## 27 · `replication_evidence` — Replication Evidence & Credit Boundary Plate

**Family:** Epistemic Bedrock (C1–C5 & R1) · **Dataset:** `14-Paper Author Validation Suite` (`14/14 PASS receipts`) · **Papers:** `2608.05956`, `2610.28285`, `2603.20324`, `2612.03780`, `2605.15343`, `2606.00820`  
**Mathematical Invariant:** Per-cohort empirical replication ledger (PASS / PARTIAL / FAIL) paired with explicit Source Paper Scope vs. KLens Extension credit boundary  
**Visual Channels:** Scorecard badges = Sage PASS / Ochre PARTIAL / Sienna FAIL; ledger table = real-corpus sample sizes and headline deltas; split column = Source Paper Scope vs. KLens Original Extension.  
**Known Blind Spots:** Summarizes canonical benchmark cohorts; run Tab 05 'active_source' mode to test any paper's checks against a newly uploaded custom transcript.

![27 · Replication Evidence & Credit Boundary Plate](../media/lenses/27-replication_evidence.png)

```bash
klens replicate all --mode fast && klens plot samples/debate_bush_clinton_perot_1992_full.json --style replication_evidence -o out/replication_evidence.png
```

---

[← 13 · Archival Monographs, Videos & Dual 3D/2D Compare](13-archival-monographs-and-dual-surface-compare.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#14-complete-27-lens-visual-atlas) | [15 · Automated CLI, Batch Benchmarks & Verification →](15-automated-cli-benchmarks-and-verification.md)
