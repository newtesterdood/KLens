# KLens Visualization Guide & Unified Research Workbench

KLens leads with its dual-theme (**Archival Cotton Daylight** & **Dusk Folio**) zero-CDN **Unified Research Workbench** (`klens ui`), folding corpus discovery & 4-track diarization (`01 · Corpus & Ingest`), inline surface playback (`02 · Inspect & Playback` — **3D Journey** default, **2D Folio**, **Observatory**, and **Monograph**, plus a live **Counterfactual Steering Simulator** and **Exports ▾** popover), **Comparative Analysis** (`03 · Compare` — Two Traces, Same Trace · Two Configs, Pinned Runs, Aligned Trajectory Overlay, Synced 26-Lens Round Scrubber, Dual 3D Journey / Dual 2D Folio, and Multi-Run Session Matrix), **Multi-Backbone Calibration & C4 Plate** (`04 · Calibrate`), **14-Paper Replications & Lineages** (`05 · Replicate & Lineage`), and **Live StreamDelta WebSocket Telemetry** (`06 · Live Stream`) into one progressive-exposure interface.

Every static analytical plate supports `.svg`, `.png`, and `.pdf` output across all **26 `--style` lenses** (including `channels` and C1–C5 epistemic bedrock plates) with `--theme auto|paper|dark|folio|folio_dusk` and `--compact` / dossier density (`--legacy-mpl` retained opt-in). See [**design-system/WORKBENCH_SPEC.md**](design-system/WORKBENCH_SPEC.md), [**design-system/JOURNEY_SPEC.md**](design-system/JOURNEY_SPEC.md), and [**design-system/FOLIO_SPEC.md**](design-system/FOLIO_SPEC.md) for the complete interactive UI specifications.

![KLens Journey Primary UI — 1992 Presidential Debate](../assets/vis/klens_journey_primary.png)

![KLens 4-Layer System Architecture](../assets/klens_architecture.png)

---

## 1. Choosing the Right Visualization Style

> **UI-first workflow:** Launch `klens ui` to inspect every lens interactively inside **`02 · Inspect & Playback`** (**3D Journey**, **2D Folio → 03 · Analytical Atlas**, **Observatory**), step through synced plates across two runs in **`03 · Compare`**, or export any lens as `.svg`, `.png`, `.pdf`, `.html`, or `.mp4` from **`02 · Inspect → Exports ▾`**. The **CLI Equivalent** column below provides the matching headless flags for scripting and CI.

| Style / Output | Workbench UI (`klens ui`) | CLI Equivalent | Core Question Answered |
| :--- | :--- | :--- | :--- |
| **Unified Research Workbench** | `klens ui` (6 tabs + Session Run Tray) | `klens ui` / `klens serve` | End-to-end interactive research, comparative A/B diffing, synced lens step-through, counterfactual steering, calibration, 14-paper receipts, and exports |
| **3D Journey Map (Primary Default)** | **01 · Corpus** → **Open 3D Journey** / **02 · Inspect** + **Scale** popover / **03 · Compare → Dual 3D Journey** | `klens ui <file> [--potential-mode log\|linear\|absolute]` / `--html [--surface journey]` | How speakers traverse causal attractor wells over time, where plasmodial veins bridge vs. oppose, and how Boltzmann vs. Linear vs. Absolute relief behaves |
| **2D Folio Broadsheet & Tomograph** | **01 · Corpus** → **Open Folio** / **02 · Inspect** toolbar / **03 · Compare → Dual 2D Folio** | `klens ui <file> --surface folio` / `--html --surface folio` | Structured archival broadsheet (Orrery, voice glyphs, Round Tomograph, quote-grounded auditing, and all 26 analytical lenses) |
| **3D Concept Manifold & Dynamics** | **02 · Inspect → Observatory** or **Exports ▾ → `dynamics` SVG/PNG/PDF** | `--style dynamics` (`--surface observatory`) | Convergence/divergence rate per turn, projected turns remaining vs. deadlock, reframing pivots, migrations, and concept basin traversal |
| **Triad Compass & Tug-of-War** | **Folio → 03 · Analytical Atlas → `triad`** / **02 · Inspect → Exports ▾** / **03 · Compare → Lens Scrubber** | `--style triad` | Why someone dissents (`180°` Contrarian vs. `90°` Orthogonal vs. Outlier) and who pulls the slowest eigenmode $\lambda_2$ |
| **Spectral Leverage & Keystones** | **Folio → Analytical Atlas → `leverage`** / **Exports ▾** / **03 · Compare** | `--style leverage` | Who is a Principled Holdout vs. Keystone Stabilizer vs. Redundant Echo, and who drives vocabulary adoption |
| **Koopman Basin Streamlines** | **Folio → Analytical Atlas → `basins`** / **Exports ▾** / **03 · Compare** | `--style basins` | Where the learned Koopman operator pulls the debate next (contractive sink vs. expansive saddle/repeller) |
| **Multi-Mode Spectral Waterfall** | **Folio → Analytical Atlas → `spectrum`** / **Exports ▾** / **03 · Compare** | `--style spectrum` | Monotonic decay vs. oscillatory ping-pong cycles vs. non-normal transient growth across secondary modes ($\lambda_3..\lambda_5$) |
| **Conformal Koopman Certification** | **Folio → Analytical Atlas → `conformal`** / **Exports ▾** / **03 · Compare** | `--style conformal` | Tightness of calibrated disagreement envelope $q_{1-\delta}\hat{\rho}^k$ vs. $C=1$ and $\kappa(W)$, Corollary 1 deadlines, and §IV-4 conditioning (`arXiv:2610.28285`) |
| **Deliberation Integrity & Conformity** | **Folio → Analytical Atlas → `integrity`** / **Exports ▾** / **03 · Compare** | `--style integrity` | Evidence-grounded convergence vs. echo-driven false consensus (DISSENT `2612.03780`), Belief Engine `(u, a)` (`2605.15343`), and Theorem 2 margins |
| **Extended Geometric Relationships** | **Folio → Analytical Atlas → `geometry`** / **Exports ▾** / **03 · Compare** | `--style geometry` | All Layer 2 multi-label motion & subspace primitives plus room-level Polytope Topology, Shear, and Limit Cycle ([GEOMETRIC_RELATIONSHIPS.md](GEOMETRIC_RELATIONSHIPS.md)) |
| **Spectral Rigor** | **Folio → Analytical Atlas → `rigor`** / **Exports ▾** / **03 · Compare** | `--style rigor` | Out-of-sample Koopman predictive rigor and zero-PCA-distortion pairwise convergence vs. polarization |
| **3D Concept Fields** | **Folio → Analytical Atlas → `fields`** / **Exports ▾** / **03 · Compare** | `--style fields` | Macro-concepts, overlap in $d$-space, and vertical `PC3` strata separation |
| **3D Positional Envelopes** | **Folio → Analytical Atlas → `envelopes`** / **Exports ▾** / **03 · Compare** | `--style envelopes` | How focal coalitions and dissenters drape across multiple concept strata simultaneously |
| **Positional Footprints** | **Folio → Analytical Atlas → `footprints`** / **Exports ▾** / **03 · Compare** | `--style footprints` | Unoccluded per-speaker concept silhouette (Round 1 vs. Final) for large panels ($N \ge 8$) |
| **Stacked-Strata Ribbons** | **Folio → Analytical Atlas → `ribbons`** / **Exports ▾** / **03 · Compare** | `--style ribbons` | Concentration vs. balance across `PC3`-ordered strata alongside shape overlap and $K^*(t)$ |
| **Alluvial Faction-Flow** | **Folio → Analytical Atlas → `flow`** / **Exports ▾** / **03 · Compare** | `--style flow` | When coalitions merge or split across rounds and which wedge terms divide them |
| **Deliberation Narrative** | **Folio → Analytical Atlas → `narrative`** / **Exports ▾** / **03 · Compare** | `--style narrative` | Framing Anchors vs. Co-opted Conceders and catalyst bridge turns rotating the debate axis |
| **Directed Paths** | **Folio → Analytical Atlas → `paths`** / **Exports ▾** / **03 · Compare** | `--style paths` | Turn-by-turn semantic trajectories from opening stance (`◇`) to final position (`●`) with verbatim inflection dossiers |
| **Diagnostic & Telemetry** | **Folio → Analytical Atlas → `diagnostic` / `telemetry`** / **Exports ▾** | `--style diagnostic` / `--style telemetry` | Live $\lambda_2$, $T_{\text{cert}}$, disagreement norm, cosine similarity matrix, and semantic synthesis |
| **Evolution** | **Folio → Analytical Atlas → `evolution`** / **Exports ▾** | `--style evolution` | Compact multi-round trajectory, centroid drift, and spectral evolution overview |
| **Counterfactual Shortcut** | **02 · Inspect → Counterfactual Steering Simulator** (`blend_alpha` & onset sliders) | `--style shortcut` | Live interactive counterfactual centroid-blending simulation comparing observed vs. steered disagreement |
| **3D Concept Fields Video** | **02 · Inspect → Exports ▾ → Walkthrough MP4** | `--video <out.mp4>` | 3-act HD MP4 camera tour peeling 2D shadows apart into 3D `PC3` strata |
| **Furnas 3D+2D Observatory** | **02 · Inspect → Observatory** & **Exports ▾ → Export Observatory HTML** | `--style dynamics --html <out.html>` | Offline zero-CDN 3D WebGL + 2D Observatory with Spoiler-Free curtain, Hungarian Migration Arcs, and live lens switcher |
| **Theme / Density / Legacy** | Workbench **Daylight / Dusk** toggle & **Exports ▾ → Legacy MPL** | `--theme auto\|paper\|dark\|folio\|folio_dusk`, `--ui-theme daylight\|dusk`, `--compact`, `--legacy-mpl` | Archival Cotton / Dusk Folio or paper/dark plates, compact 16:10 slide density, or opt-in legacy Matplotlib parity |

---

## 1B. Visual Representation & Epistemic Justification Matrix (Why Every View Exists)

> **Instrument Justification Principle:** Every interactive surface and analytical plate in KLens must earn its existence by revealing a mathematical invariant or dynamical structure that simpler tables or 2D scatters obscure—while explicitly declaring its visual channels, distortion blind spots, and author validation check.
>
> This exact catalog is live inside **`klens ui`** (`02 · Inspect & Playback` → **Instrumentation & Visual Justification**, `03 · Compare` → **Why This Lens for Side-by-Side Diff?**, and `04 · Calibrate` → **Why Multi-Backbone Calibration & the C4 Plate?**) and served programmatically at `GET /api/v1/catalog` ([`src/klens/representation_catalog.py`](../src/klens/representation_catalog.py)).

### Primary Interactive Surfaces (`5` Inline Modes in `02 · Inspect & Playback`)

| Surface | Mathematical Invariant | Why This Representation? (Information & Insight) | Blind Spots & Distortion Guards | Author Validation Check |
| :--- | :--- | :--- | :--- | :--- |
| **3D Journey Map (`journey`)** | $V(x,z) = -\ln(\rho + \varepsilon)$ (Boltzmann/Linear/Absolute) over online Procrustes `(PC1, PC2)` with `spoken_mask` vs. `present_mask` | A 2D scatter hides basin depth and attraction vs. diffuse plateaus; 3D sculpted wells + plasmodial bridge/oppose veins + causal playback show coalition gravity, migrations, and silent carry-forward simultaneously without future leakage. | Floor projects $d$-dim states onto 2 principal axes; cross-check exact $d$-dim angles/overlaps in `triad`, `rigor`, or `fields`. | Toggle **Scale** (`log` / `linear` / `absolute`), scrub causally `R1 → R_T`, and confirm silent speakers render as hollow SOM+ rings (never fabricating ego-motion). |
| **2D Folio Broadsheet (`folio`)** | Quote-grounded turn trajectory paired with Orrery, Round Tomograph, and all 27 Archival SVG lenses | 3D views cannot be read linearly or audited sentence-by-sentence; Folio binds every spectral spike and role glyph directly to the exact verbatim utterance that triggered it. | Prioritizes quote auditability over 3D basin relief; use `3D Journey` for well depth or `03 · Compare` for config sweeps. | Click any flagged inflection round in the Round Tomograph and verify the displayed quote matches speaker, round index, and directional shift. |
| **Lens Plate (`lens`, 27 SVGs)** | Deterministic vector plate for any style in `ALL_SVG_STYLES` rendered inline with its justification card | Original paper authors validating a specific theorem (Split CP envelope, $K^*$ survival, LOTO placebo directionality) need direct, distraction-free inspection of that exact multi-panel plate paired with its invariant and blind-spot contract. | Isolates one analytical lens at a time; cross-check complementary Epistemic Bedrock plates (`C1–C5`) before causal or cross-backbone claims. | Click any primary lens chip on a paper card in **`05 · Replicate & Lineage`** and verify plotted numbers match the **Validation Receipt** table. |
| **Furnas 3D+2D Observatory (`workbench`)** | Degree-of-Interest ($\text{DOI} = \text{API} - D$) fisheye coupling WebGL wells, Hungarian migration arcs, conformal cones, and 2D plates | Long deliberations ($T \ge 15, N \ge 10$) overwhelm uniform-detail displays; fisheye focus docks 3D PiP while elevating focal Field Notes, Spoiler-Free causal curtains, and active lenses offline. | Higher chrome density than 3D Journey or 2D Folio; intended for forensic audits and zero-CDN offline HTML sharing. | Enable the **Spoiler-Free Causal Curtain** and step round-by-round to confirm alerts and Field Notes never leak future-round information. |
| **Archival Monograph (`monograph`)** | Paper-scoped narrative binding bibliography provenance, canonical telemetry, inline plates, and optional SHA-256 receipt | Metric tables sever equations from epistemic guards and credit boundaries; Monograph compiles computed plates, source-paper claims, KLens extensions, and falsification notes into one peer-review document. | Static narrative reading layout; enable `--with-receipt` in `05 · Replicate & Lineage` to embed live assertions. | Open a paper's Monograph with `--with-receipt` checked and confirm embedded checks, SHA-256 hash, and Credit Boundary match the paper's scope. |

### All 27 Analytical Lens Plates (`ALL_SVG_STYLES`)

| Lens (`--style`) | Mathematical Invariant | Why This Representation? | Known Blind Spots & Epistemic Guard | Instrumented Papers |
| :--- | :--- | :--- | :--- | :--- |
| **`dynamics`** | $V(x,z)$, contraction rate $r(t) = \ln(D_{t-1}/D_t)$, reframing pivots, migrations | Couples spatial basin geometry with temporal contraction velocity to separate steady convergence from stalled oscillation or reframing jumps. | Isometric foreshortening; cross-check `3D Journey` or `fields`/`paths`. | `2608.05956`, `2506.15589`, `2410.19685` |
| **`paths`** | Directed `(PC1, PC2)` trajectories $z_i(1)\to z_i(T)$, centroid drift, peak-curvature turns | Static endpoints hide path tortuosity and reversals; directed `◇ → ●` paths attach verbatim quotes to peak inflections. | Captures top 2 PCs only; cross-check `fields`/`rigor` for `PC3+` movement. | `2602.12583`, `2602.03794` |
| **`footprints`** | Simplex $\hat{a}_i(t) \in \Delta^{K-1}$ small-multiples (Round 1 dashed vs. Final filled) | Overlaid 2D/3D plots collapse into spaghetti at $N \ge 8$; small-multiples polar polygons give every speaker an unoccluded fingerprint. | Polar area scales quadratically with radius and omits mid-debate reversals (use `ribbons`/`flow`). | `2410.19685` |
| **`triad`** | Multi-cluster local residual $d_i^{\text{local}}$, angle $\theta_i$ (`0°/90°/180°`), MAD-$Z$, $\lambda_2$ loadings | Global-mean distance suffers from the **Phantom Center** bug on 50/50 splits; polar angle + local cluster residual separates Contrarians, Substantive Orthogonals, Procedural Chairs, and Outliers alongside the $\lambda_2$ tug-of-war. | Triad & `procedural_score` are KLens originals; $\lambda_2$ tracks bilateral tug-of-war, not 3rd-party sabotage. | `2603.20324`, `2608.05956`, `2606.00820` |
| **`flow`** | Hungarian-matched round-by-round coalition partitions, merges, splits, wedge terms | Unaligned clustering arbitrarily permutes IDs; Hungarian alluvial ribbons distinguish true migrations from label swaps. | Discretizes smooth ideological gradients; pair with continuous `rigor`/`envelopes`. | `2506.15589`, `2602.03794` |
| **`conformal`** | Split CP $q_{1-\delta}$, Corollary 1 $\widehat{T}_{\text{CK}}(\varepsilon)$, §IV-4 $\kappa(W)$ vs. $D$ sweep | A single scalar $T_{\text{cert}}$ hides uncalibrated under-coverage ($C=1$ fails 76–100% of debates), conservative $\kappa(W)$ inflation, and spurious RFF modes. | Single-trace `rolling_empirical` is NOT exchangeable; Split CP requires `--calibration-dir` with $n_{\text{cal}} \ge 9$ at $\delta=0.10$. | `2610.28285` |
| **`rigor`** | Causal 1-step walk-forward error vs. persistence, WF confidence, exact $d$-dim cosine shifts | Low-D projections can fabricate convergence and EDMD can overfit short traces; OOS walk-forward error + exact $d$-dim shifts make model skill falsifiable. | Short traces ($T \le 3$) yield noisy WF confidence; treat $T_{\text{cert}}$ cautiously when WF conf $< 0.40$. | `2608.05956`, `2610.28285`, `2603.20324`, `guo2015_echo`, `1112.3670` |
| **`integrity`** | Evidence novelty & ECP, 4-way move taxonomy, Belief Engine `(u, a)` ($R^2$ gated), Thm 2 margin | Fast convergence looks identical for evidence-grounded consensus and echo collapse; juxtaposing all four layers separates epistemic progress from premature saturation. | **Honest limit:** Unsupervised FCR measures semantic saturation, NOT factual truth (AUROC `0.37–0.52`; 37% self-flip baseline); check Stance Source badge (`SVD` is negation-blind). | `2612.03780`, `2605.15343`, `2606.00820`, `2610.28285`, `2608.02827`, `1009.2653` |
| **`spectrum`** | Prefix $\|\lambda_2(t)\|\dots\|\lambda_5(t)\|$, complex periods $P_k$, operator norm $\|\hat{K}_{\text{sub}}^k\|_2$ vs. $\|\lambda_2\|^k$ | Terminal $\|\lambda_2\|$ hides secondary deadlock modes, oscillatory ping-pong cycles, and non-normal transient overshoot ($\|\hat{K}^k\|_2 > 1$ despite $\|\lambda_2\| < 1$). | Short horizons ($T \le 5$) cap deflated operator rank; inspect Henrici $\nu_F$ alongside $\|\lambda_2\|$. | `2608.05956`, `2506.15589`, `2602.03794`, `2608.02827` |
| **`basins`** | Induced Koopman velocity $\vec{v}(x,y)$, divergence $\nabla\cdot\vec{v}$, radial profile, empirical vs. 1-step arrows | Eigenvalues give global rates but not *where* attraction vs. repulsion acts; streamlines expose sinks/repellers while Panel B2 directly audits 1-step vector accuracy. | Mesh extrapolates outside observed convex hull; opacity is modulated by WF confidence. | `2608.05956`, `2506.15589` |
| **`geometry`** | 15 non-mutually-exclusive Layer-2 motion/subspace descriptors + room Polytope/Shear/Limit Cycle | Speakers occupy overlapping roles (e.g., Bridge + Reframer); multi-label score matrices + velocity scatter + Grassmannian rotation separate them cleanly. | Only Tier-1 descriptors are cross-perturbation invariant; Tier-2 (`bridge`, `reframer`, `wedge`) are applicability/subspace-sensitive (audit in `C1`/`C4`). | `2603.20324`, `2608.02827`, `2602.12583`, `2410.19685`, `1009.2653` |
| **`leverage`** | LOO counterfactual $\Delta\|\lambda_2\|^{(-i)}$, $\Delta K^{*(-i)}$, and directed lexical transfer $L_{ij}$ | Distance alone does not show if removing a speaker speeds consensus or destroys diversity; quadrants separate Principled Holdouts from Keystone Stabilizers & Redundant Echoes. | LOO omits counterfactual re-generation of replies; $L_{ij}$ is lexical adoption, not causal persuasion without `C2`. | `2602.03794`, `2602.12583`, `1009.2653`, `guo2015_echo`, `1112.3670` |
| **`channels`** | Participation ratio $K^*(t)$, $K^*/N_{\text{active}}$, named perspective basis, causal NNLS survival, LOO $\Delta K^*$ | Nominal speaker count $N$ hides redundant talking points; coupling $K^*(t)$ with NNLS survival reveals *which* independent channels survive into consensus. | Never compare raw uncentered $K^*$ across different backbones or cast sizes without $K^*/N_{\text{active}}$ and encoder stamp. | `2602.03794` |
| **`narrative`** | Framing Anchor vs. Co-opted Conceder asymmetry, opening agenda provenance, catalyst bridge turns | Symmetric distance matrices erase *who* moved toward *whom*; directional framing bars + verbatim bridge turns expose asymmetric concession and agenda setting. | Opening alignment can reflect institutional chairing rather than informal persuasion; verify with `C2`. | `2612.03780`, `2605.15343`, `guo2015_echo`, `1112.3670` |
| **`shortcut`** | Read-only state transform $z'_i(t) = \bar{z}(t) + (1-\alpha)^{t-t_0+1}(z_i(t)-\bar{z}(t))$ on `Z.npz` | Mutating live transcripts confounds steering with LLM stochasticity; deterministic counterfactual overlay isolates contraction sensitivity to $(\alpha, t_0)$. | Mathematical state-space counterfactual on `Z.npz`, NOT online LLM prompt injection; ignores counter-reactions. | `2608.05956`, `2610.28285` |
| **`fields`** | Macro-concept fields $f_m$, in-plane energy $\eta_m$, `PC3` elevation $z_m$, exact $d$-dim $\Omega_{AB}, \theta_{AB}$ | Overlapping 2D shadows often sit on distinct `PC3` strata; floor contours + side elevation + exact $d$-dim matrix prevent false overlap claims. | Panels A–C show `PC1–PC3`; residual energy lives in `PC4+` and is exact only in Panel D. | `2608.05956`, `2602.03794` |
| **`envelopes`** | Simplex $\hat{a}_i$, volumetric overlap $O_{ij}$, sharpness $H_{\text{conc}}$, total-variation shift $\Delta_{\text{TV}}$ | Point coordinates cannot distinguish broad multi-issue straddlers from single-issue spears; 3D membranes + $O_{ij}$ + $(H_{\text{conc}}, \Delta_{\text{TV}})$ expose shape commitment. | 3D overlays crowd above 3–4 focal actors; use `footprints` or `ribbons` at $N \ge 8$. | `2602.03794` |
| **`ribbons`** | Vertical `PC3`-ordered commitment spines synchronized with $\bar{O}(t)$ vs. $K^*(t)$ | Eliminates 3D membrane occlusion while displaying the inverse coupling between rising silhouette overlap $\bar{O}(t)$ and collapsing channels $K^*(t)$. | `PC3` sign is arbitrary up to reflection; compare stratum separation, not top-vs.-bottom polarity. | `2602.03794` |
| **`evolution`** | Longitudinal centroid drift, spread $D(t)$, and $\|\lambda_2(t)\|$ overview | Compact slide-ready summary when full 4-panel spectral/conformal breakdowns are unneeded. | Omits transient overshoot, conformal bounds, and Triad roles; drill into `spectrum`/`conformal`/`triad` for audits. | `2608.05956` |
| **`telemetry`** | Complex unit disk $\{\mu_j\}$, $\|\Delta(t)\|$ vs. $C\|\lambda_2\|^t$, 2D drift, $k$-step forecast | Maps operator eigenvalues directly onto physical contraction intuition (distance inside unit disk = decay rate). | Panel B's $C=1$ envelope under-covers real transcripts (0–24%); audit finite-sample bounds in `conformal`. | `2608.05956`, `2610.28285` |
| **`diagnostic`** | Landmark PCA, per-agent $\|\Delta_i(t)\|$ vs. isolation threshold, cosine matrix, topic synthesis | Answers *who diverged, when, and about what* in one operational triage sheet linking geometry to synthesized topics. | Global centroid distance suffers from Phantom Center on bipolar splits; confirm role in `triad`. | `2608.05956`, `2603.20324` |
| **`applicability` (`C1`)** | 3-way partition `computed_active + not_applicable + sparse_zero == M` | Plotting undefined metrics (e.g., `bridge_score` with 1 faction) as `0.0` corrupts correlations; explicit hatched `n/a` cells enforce conservation. | Single-trace view checks one run; use `04 · Calibrate` for corpus-wide applicability rates. | `2603.20324`, `2410.19685` |
| **`placebos` (`C2`)** | LOTO global-centered Cohesion (`fwd - cross`) vs. Directionality (`fwd - rev`), origin stratification, Q7 $\alpha_{95\%}$ | Pooled lag-echo curves trigger Simpson's Paradox and conflate reversible Markov topic walks with causal peer uptake; 2D phase plane makes directionality falsifiable. | High-power MDE bounds require multi-trace donor pools via `04 · Calibrate`. | `guo2015_echo`, `1112.3670`, `2410.19685` |
| **`congruence` (`C3`)** | Mask-immune RDM Mantel, centered step cosine, 3-seed `RANDOM_NULL` ceiling, `P1–P4` perturbations | Sparse participation grids create fake raw agreement (`RANDOM_NULL` up to `+0.83`); plotting mask-immune RDM beside the red null ceiling prevents participation-mask illusions. | Raw Tier-1 without positive excess over `RANDOM_NULL` does NOT prove semantic invariance. | `2602.03794` |
| **`encoder` (`C4`)** | Tier-1 vs. Tier-2/3 invariance, per-trace RMS NLI scaling ($r=0.266$), adaptive vs. fixed strip, warmup I–IV | Embedding choice alters cone anisotropy, faction collapse, and NLI leverage; C4 exposes calibration posture and backbone trade-offs explicitly. | Lexical TF-IDF is negation-blind; check `int8` vs. `fp32` precision in `04 · Calibrate`. | `2605.15343`, `2410.19685` |
| **`provenance` (`C5`)** | 14-paper + 4-lineage attribution map bound to active SHA-256 dataset hash & config stamp | Keeps inherited theory strictly separated from novel KLens instrumentation inside a single auditable receipt ledger. | Summarizes scope boundaries; run **`05 · Replicate & Lineage → Validate Receipt`** for live per-paper assertions. | `2610.28285`, `2612.03780`, `2606.00820` |
| **`replication_evidence`** | Per-cohort `PASS / PARTIAL / FAIL` ledger paired with Source Paper Scope vs. KLens Extension | Putting honest falsifications (BoW negation blindness, FCR AUROC, translator variance) beside confirmed replications ensures transparent peer audit. | Summarizes canonical cohorts; use `active_source` mode in Tab 05 to test custom transcripts. | `2608.05956`, `2610.28285`, `2603.20324`, `2612.03780`, `2605.15343`, `2606.00820` |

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

## 7. Choreographed 3D Concept Fields Video

Render a 3-act HD MP4 camera tour that solves for the optimal unoccluded 3D vantage $(\text{azim}^*, \text{elev}^*)$ maximizing pairwise concept separation:
1. **Act I (2D Plan → Side-Elevation Peel-Apart)**: Tilts from `78°` overhead down to `14°` edge-on so overlapping 2D shadows visibly peel apart into `PC3` strata.
2. **Act II (3D Azimuth Orbit & Live Round Playback)**: Sweeps $240^\circ$ while animating participant paths and plumb-line drop stems from Round 1 to the final round.
3. **Act III (Optimal Vantage Lock)**: Settles smoothly onto $(\text{azim}^*, \text{elev}^*)$ for final inspection.

**In the Workbench (`klens ui`):** Open any transcript into **`02 · Inspect & Playback`**, open **`Exports ▾`**, and click **Walkthrough MP4** (requires `ffmpeg` on `PATH`).

<details>
<summary>CLI equivalent</summary>

```bash
klens plot samples/debate_bush_clinton_perot_1992.json \
  --video out/bush_clinton_perot_3d_fields.mp4

klens run samples/scotus_trump_v_us_2024.json \
  --style fields \
  --plot out/scotus_trump_fields.png \
  --video out/scotus_trump_3d_fields.mp4
```

</details>

---

## 8. Standalone Offline Interactive HTML Exports

From **`02 · Inspect & Playback → Exports ▾`** in `klens ui`, export any deliberation into a zero-CDN standalone HTML file — **Journey HTML** (3D interactive wells), **Folio HTML** (2D broadsheet + 26-lens atlas), or **Observatory HTML** (classic 3D+2D cockpit with 6 synchronized tabs: 2D Spatial Map, Alluvial Faction-Flow, Narrative Insights, Spectral Rigor, 3D Concept Fields, and Positional Shapes).

<details>
<summary>CLI equivalent</summary>

```bash
klens run samples/debate_bush_clinton_perot_1992.json \
  --style envelopes \
  --plot out/bush_envelopes.png \
  --html out/bush_interactive.html
```

</details>

---

## 8B. Furnas 3D+2D Archival Observatory & Three.js Potential Wells

Switch to **Observatory** inside **`02 · Inspect & Playback`** (or click **Exports ▾ → Export Observatory HTML**) to open the zero-CDN **Furnas 3D+2D Observatory** combining Three.js WebGL **topological potential wells** $V(x,z) = -\rho(x,z)$ (with a live `Wells` / `Peaks` toggle and `W` hotkey) with live in-browser rendering of **all Archival Observatory lenses** inside **`Views`** (`⌘K`). Key Stage A observatory instruments include:
- **Hungarian Migration Arcs**: Luminous parabolic arcs tracing cross-coalition realignments between consecutive rounds.
- **Diegetic Role Crowns**: Geometric orbital rings around speaker spheres encoding `Consensus`, `Contrarian`, `Outlier`, `Orthogonal`, and `Procedural` roles alongside true `spoken_mask` active orbs vs. carried-forward silent ghosts.
- **Spoiler-Free Causal Curtain**: Scrubs deliberations causally so future alerts and Field Notes unlock only as the timeline reaches them.
- **Living Field Notes**: Guided narrative beats jumping straight to reframing pivots, orthogonal peaks, coalition migrations, Evidence Collapse Points, and terminal audits.
- **Live L2 Lens Stage**: Click any lens in `Views` to render its interactive SVG broadsheet in-place (with live Paper/Dark toggle, `Export SVG`, and full-height `Dossier SVG`), while the 3D viewport docks cleanly into picture-in-picture.

<details>
<summary>CLI equivalent</summary>

```bash
klens plot samples/fomc_monetary_policy_aug2011.json \
  --encoder dense --backbone minilm \
  --style dynamics \
  --html out/fomc_aug2011_dynamics_3d.html \
  --output out/fomc_aug2011_dynamics_static.png
```

</details>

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
