# KLens Complete Bibliography & Attribution Guide

KLens builds on **14 primary research papers**, **4 classical foundational lineages (17 works)**, and **5 adjacent prior-art works**—36 verified references in total—while maintaining an explicit credit boundary between prior research and KLens's original geometric, calibration, and streaming contributions.

- **Machine-readable BibTeX (all 36 works):** [`REFERENCES.bib`](../REFERENCES.bib)
- **Software citation metadata (CFF 1.2.0):** [`CITATION.cff`](../CITATION.cff)
- **CLI & Workbench export:** `klens references --format bibtex|markdown|json|table` or **05 · Replicate & Lineage** inside `klens ui`

---

## I. Primary Papers (14 Works Implemented & Replicated in KLens)

### 1. Koopman Spectral Certification (`2608.05956`)
- **Full Citation:** Khan, Nuzhat, and Indrakshi Dey (2026). *"Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis."* arXiv preprint [arXiv:2608.05956](https://arxiv.org/abs/2608.05956) `[cs.MA]`.
- **KLens Modules & Lenses:** `spectral.py`, `vis_spectrum.py`, `vis_basins.py` · `spectrum`, `rigor`, `basins`, `telemetry`.
- **Scope & Credit Boundary:** Implements state centering ($\Delta(t) = z(t) - \bar{z}(t)$), RFF-EDMD sub-dominant eigenvalue $|\lambda_2|$, empirical contraction deadline $T_{\text{cert}}$, and 1D slow-mode eigenmode sign bipartition. Multi-Cluster Local Residuals (*Phantom Center*), Geometric Triad, `WF Fit Conf` pairing, Koopman `Limit Cycle`, and the 5-state Topological Phase Machine are KLens originals.

### 2. Conformal Koopman Certificates (`2610.28285`)
- **Full Citation:** Dey, Indrakshi, and Nicola Marchetti (2026). *"Conformal Koopman Certificates for Nonlinear Multi-Agent Consensus on Time-Evolving Graphs."* arXiv preprint [arXiv:2610.28285](https://arxiv.org/abs/2610.28285).
- **KLens Modules & Lenses:** `spectral.py`, `vis_conformal.py`, `evidence.py`, `alerts.py` · `conformal`, `integrity`, `rigor`.
- **Scope:** Theorem 1 / Eq. (4–6) Split Conformal prefactor $q_{1-\delta}$, Corollary 1 simultaneous deadline curves $\widehat{T}_{\text{CK}}(\varepsilon)$, §IV-4 RFF width sweep & $\kappa(W)$ spurious-mode guard, and Theorem 2 conformal decision robustness margin $\hat{\rho}_{\text{CP}}$.

### 3. Multi-Agent, Multi-Scale Koopman Systems (`2506.15589`)
- **Full Citation:** Bakker, Craig (2025). *"Multi-Agent, Multi-Scale Systems with the Koopman Operator."* arXiv preprint [arXiv:2506.15589](https://arxiv.org/abs/2506.15589) `[math.DS]`.
- **KLens Modules & Lenses:** `spectral.py`, `stream.py` · `spectrum`, `flow`, `basins`, `dynamics`.
- **Scope:** Motivates separating fast intra-faction residuals from slow inter-faction macro-centroid dynamics (`--hierarchical --max-factions`), paired in KLens with Hungarian cross-round cluster migration tracking.

### 4. Agent Scaling via Effective Diversity (`2602.03794`)
- **Full Citation:** Yang, Yingxuan, Chengrui Qu, Muning Wen, Laixi Shi, Ying Wen, Weinan Zhang, Adam Wierman, and Shangding Gu (2026). *"Understanding Agent Scaling in LLM-Based Multi-Agent Systems via Diversity."* arXiv preprint [arXiv:2602.03794](https://arxiv.org/abs/2602.03794).
- **KLens Modules & Lenses:** `channels.py`, `spectral.py`, `vis_leverage.py` · `channels`, `leverage`, `spectrum`, `paths`, `flow`.
- **Scope:** Effective reasoning channel count $K^* \in [1, N]$ (implemented via Gram-matrix participation ratio / order-2 Rényi effective rank vs. Yang et al.'s order-1 eigenvalue entropy $\exp(H(\gamma))$; extended in KLens with LOO $\Delta K^{*(-i)}$ and $K^*/N_{\text{active}}$ utilization).

### 5. Selection Bottleneck Under Disagreement (`2603.20324`)
- **Full Citation:** Maryanskyy, Artem, Dmitry Budnikov, and Alibek T. Kaliyev (2026). *"When Agents Disagree: The Selection Bottleneck in Multi-Agent LLM Pipelines."* arXiv preprint [arXiv:2603.20324](https://arxiv.org/abs/2603.20324).
- **KLens Modules & Lenses:** `spectral.py`, `vis_triad.py`, `geometry.py` · `triad`, `geometry`, `rigor`.
- **Scope & Credit Boundary:** Motivating analysis of single-round generate-then-select LLM pipelines (MoA vs. Self-MoA) and scalar selector threshold $s^*$. The multi-turn Geometric Triad (`0°`/`90°`/`180°`/Outlier), `procedural_score` chair split, `bridge_status`, 15 Layer-2 primitives, and 3-way applicability conservation are KLens originals.

### 6. Evidence Saturation & False Consensus (`2612.03780`)
- **Full Citation:** Kong, Chuyi, Wenya Xie, Yiming Wu, Wei Gao, and Jing Ma (2026). *"DISSENT: Breaking False Consensus in Multi-Agent Debate via Evidence-Grounded Adaptive Control."* arXiv preprint [arXiv:2612.03780](https://arxiv.org/abs/2612.03780).
- **KLens Modules & Lenses:** `evidence.py`, `vis_integrity.py`, `alerts.py` · `integrity`, `narrative`, `dynamics`.
- **Scope:** Dimension-adaptive evidence novelty decay, Evidence Collapse Point (ECP) early termination, and proactive `StreamDelta` intervention cards (explicitly guarded against treating unsupervised novelty saturation as factual error detection).

### 7. Auditable Log-Odds Belief Updates (`2605.15343`)
- **Full Citation:** Yang, Joshua C., Maurice Flechtner, Damian Dailisan, and Michiel A. Bakker (2026). *"Belief Engine: Configurable and Inspectable Stance Dynamics in Multi-Agent LLM Deliberation."* In *Advances in Neural Information Processing Systems (NeurIPS)*. [arXiv:2605.15343](https://arxiv.org/abs/2605.15343).
- **KLens Modules & Lenses:** `encoders.py`, `evidence.py`, `vis_integrity.py` · `integrity`, `narrative`.
- **Scope:** Log-odds uptake–anchoring `(u, a)` trajectory profiles, extended in KLens with per-trace RMS-calibrated ONNX DeBERTa-v3 NLI polarity and low-$R^2$ (`<0.25`) ghost guards.

### 8. Decomposing Stance Convergence vs. Conformity (`2606.00820`)
- **Full Citation:** Hao, Xiqi, Zengqing Wu, Yu-Xuan Qiu, Chuan Xiao, Ruiqi Xu, Shuyuan Zheng, and Jianbin Qin (2026). *"Not All Flips Are Conformity: Decomposing Stance Convergence in Multi-Agent LLM Debate."* arXiv preprint [arXiv:2606.00820](https://arxiv.org/abs/2606.00820).
- **KLens Modules & Lenses:** `evidence.py`, `vis_integrity.py` · `integrity`, `triad`.
- **Scope:** 4-way stance-move taxonomy (*Evidence Shifts*, *Echo Assimilation*, *Isolation/Dissent*, *Anchored Holds*) with explicit 37% self-reflection flip baseline reference.

### 9. Biased Consensus Phase Transitions (`2608.02827`)
- **Full Citation:** Okawa, Maya (2026). *"Emergence of Biased Consensus in Multi-Agent LLM Debates."* In *Proceedings of the 43rd International Conference on Machine Learning (ICML)*. [arXiv:2608.02827](https://arxiv.org/abs/2608.02827) `[cs.MA]`.
- **KLens Modules & Lenses:** `evidence.py`, `vis_spectrum.py`, `geometry.py` · `spectrum`, `geometry`, `integrity`, `dynamics`.
- **Scope:** Motivates KLens's 2D Convergence Guard pairing contraction speed $|\lambda_2|$ with channel utilization $K^*/N$ and novelty risk to flag *Homogeneous Lock-In Risk*.

### 10. Scalar LLM Opinion Dynamics Simulation (`2602.12583`)
- **Full Citation:** He, Yulong, Dutao Zhang, Sergey Kovalchuk, Pengyi Li, and Artem Sedakov (2026). *"Opinion Dynamics and Mutual Influence with LLM Agents through Dialog Simulation."* arXiv preprint [arXiv:2602.12583](https://arxiv.org/abs/2602.12583).
- **KLens Modules & Lenses:** `geometry.py`, `vis_leverage.py`, `evidence.py` · `geometry`, `paths`, `leverage`, `dynamics`.
- **Scope & Credit Boundary:** DeGroot / Friedkin–Johnsen scalar LLM dialog opinion dynamics simulation via self-trust index. Grassmannian `Agenda Reframer`, `Path-Length Anchor`, directed lead-lag $L_{ij}$, and the 5-state Topological Phase Machine are KLens originals.

### 11. Epistemic Silence in Social Networks (`2410.19685`)
- **Full Citation:** Aranda, Jesús, Juan Francisco Díaz, David Gaona, and Frank Valencia (2024). *"The Sound of Silence in Social Networks."* arXiv preprint [arXiv:2410.19685](https://arxiv.org/abs/2410.19685).
- **KLens Modules & Lenses:** `state.py`, `calibration/placebos.py` · `dynamics`, `geometry`, `footprints`.
- **Scope:** Formalizes SOM−/SOM+ silence equilibria; drives KLens's `SilencePolicy.GATED`, `spoken_mask <= present_mask`, read-only `Z_cf`, and hollow-rim ghost Voice Glyphs.

### 12. Stubborn Agents & Ergodic Opinion Fluctuations (`1009.2653`)
- **Full Citation:** Acemoglu, Daron, Giacomo Como, Fabio Fagnani, and Asuman Ozdaglar (2013). *"Opinion Fluctuations and Disagreement in Social Networks."* *Mathematics of Operations Research*, 38(1), 1–27. DOI: [10.1287/moor.1120.0570](https://doi.org/10.1287/moor.1120.0570) · [arXiv:1009.2653](https://arxiv.org/abs/1009.2653).
- **KLens Modules & Lenses:** `geometry.py`, `state.py` · `geometry`, `leverage`, `integrity`.
- **Scope:** Operationalized via speech-gated (`>= ceil(0.5*T)` spoken rounds) `Path-Length Anchor` scores, Principled Holdout LOO leverage, and Belief Engine prior anchoring.

### 13. Bayesian Echo Chamber & Hawkes Accommodation (`guo2015_echo`)
- **Full Citation:** Guo, Fangjian, Charles Blundell, Hanna Wallach, and Katherine Heller (2015). *"The Bayesian Echo Chamber: Modeling Social Influence via Linguistic Accommodation."* In *Proceedings of the 18th International Conference on Artificial Intelligence and Statistics (AISTATS)*, PMLR 38, 316–324. [proceedings.mlr.press/v38/guo15.html](https://proceedings.mlr.press/v38/guo15.html).
- **KLens Modules & Lenses:** `calibration/placebos.py` · `placebos`, `rigor`, `leverage`, `narrative`.
- **Scope:** Motivated testing Hawkes linguistic accommodation on SCOTUS/FOMC transcripts; KLens's origin-stratified LOTO Q7 placebo audit falsifies universal dense Hawkes decay and exposes right-censoring Simpson's Paradox.

### 14. Power-Asymmetric Linguistic Accommodation (`1112.3670`)
- **Full Citation:** Danescu-Niculescu-Mizil, Cristian, Lillian Lee, Bo Pang, and Jon Kleinberg (2012). *"Echoes of Power: Language Effects and Power Differences in Social Interaction."* In *Proceedings of the 21st International Conference on World Wide Web (WWW)*, 699–708. DOI: [10.1145/2187836.2187931](https://doi.org/10.1145/2187836.2187931) · [arXiv:1112.3670](https://arxiv.org/abs/1112.3670).
- **KLens Modules & Lenses:** `calibration/placebos.py` · `placebos`, `leverage`, `narrative`, `rigor`.
- **Scope:** Extended in KLens with *Power Sets Agenda* opening provenance (`analyze_agenda_provenance`) paired with asymmetric framing lead-lag $L_{ij}$.

---

## II. Foundational Lineages (17 Classical Works)

### Lineage 1 — Koopman Operator, DMD, EDMD & Random Fourier Features
1. Koopman, Bernard O. (1931). *"Hamiltonian Systems and Transformation in Hilbert Space."* *Proceedings of the National Academy of Sciences*, 17(5), 315–318. DOI: [10.1073/pnas.17.5.315](https://doi.org/10.1073/pnas.17.5.315).
2. Mezić, Igor (2005). *"Spectral Properties of Dynamical Systems, Model Reduction and Decompositions."* *Nonlinear Dynamics*, 41(1–3), 309–325. DOI: [10.1007/s11071-005-2824-x](https://doi.org/10.1007/s11071-005-2824-x).
3. Rahimi, Ali, and Benjamin Recht (2007). *"Random Features for Large-Scale Kernel Machines."* In *Advances in Neural Information Processing Systems (NeurIPS)*, Vol. 20.
4. Rowley, Clarence W., Igor Mezić, Shervin Bagheri, Philipp Schlatter, and Dan S. Henningson (2009). *"Spectral Analysis of Nonlinear Flows."* *Journal of Fluid Mechanics*, 641, 115–127. DOI: [10.1017/S0022112009992059](https://doi.org/10.1017/S0022112009992059).
5. Schmid, Peter J. (2010). *"Dynamic Mode Decomposition of Numerical and Experimental Data."* *Journal of Fluid Mechanics*, 656, 5–28. DOI: [10.1017/S0022112010001217](https://doi.org/10.1017/S0022112010001217).
6. Williams, Matthew O., Ioannis G. Kevrekidis, and Clarence W. Rowley (2015). *"A Data-Driven Approximation of the Koopman Operator: Extending Dynamic Mode Decomposition."* *Journal of Nonlinear Science*, 25(6), 1307–1346. DOI: [10.1007/s00332-015-9258-5](https://doi.org/10.1007/s00332-015-9258-5).
7. Klus, Stefan, Ingmar Schuster, and Krikamol Muandet (2020). *"Eigendecompositions of Transfer Operators in Reproducing Kernel Hilbert Spaces."* *Journal of Nonlinear Science*, 30(1), 283–315. DOI: [10.1007/s00332-019-09574-z](https://doi.org/10.1007/s00332-019-09574-z).
8. Brunton, Steven L., Marko Budišić, Eurika Kaiser, and J. Nathan Kutz (2022). *"Modern Koopman Theory for Dynamical Systems."* *SIAM Review*, 64(2), 229–340. DOI: [10.1137/21M1401243](https://doi.org/10.1137/21M1401243).

### Lineage 2 — Sociophysics, Opinion Dynamics & Minority Conversion
9. DeGroot, Morris H. (1974). *"Reaching a Consensus."* *Journal of the American Statistical Association*, 69(345), 118–121. DOI: [10.1080/01621459.1974.10480137](https://doi.org/10.1080/01621459.1974.10480137).
10. Moscovici, Serge (1980). *"Toward a Theory of Conversion Behavior."* In L. Berkowitz (Ed.), *Advances in Experimental Social Psychology*, Vol. 13, pp. 209–239. Academic Press. DOI: [10.1016/S0065-2601(08)60133-1](https://doi.org/10.1016/S0065-2601(08)60133-1).
11. Friedkin, Noah E., and Eugene C. Johnsen (1990). *"Social Influence and Opinions."* *The Journal of Mathematical Sociology*, 15(3–4), 193–206. DOI: [10.1080/0022250X.1990.9990069](https://doi.org/10.1080/0022250X.1990.9990069).
12. Hegselmann, Rainer, and Ulrich Krause (2002). *"Opinion Dynamics and Bounded Confidence: Models, Analysis and Simulation."* *Journal of Artificial Societies and Social Simulation (JASSS)*, 5(3). [jasss.org/5/3/2.html](https://www.jasss.org/5/3/2.html).
13. Galam, Serge (2008). *"Sociophysics: A Review of Galam Models."* *International Journal of Modern Physics C*, 19(3), 409–440. DOI: [10.1142/S0129183108012297](https://doi.org/10.1142/S0129183108012297) · [arXiv:0803.1800](https://arxiv.org/abs/0803.1800).

### Lineage 3 — Representational Congruence (RSA, Mantel, CKA)
14. Mantel, Nathan (1967). *"The Detection of Disease Clustering and a Generalized Regression Approach."* *Cancer Research*, 27(2), 209–220.
15. Kriegeskorte, Nikolaus, Marieke Mur, and Peter A. Bandettini (2008). *"Representational Similarity Analysis — Connecting the Branches of Systems Neuroscience."* *Frontiers in Systems Neuroscience*, 2, 4. DOI: [10.3389/neuro.06.004.2008](https://doi.org/10.3389/neuro.06.004.2008).
16. Kornblith, Simon, Mohammad Norouzi, Honglak Lee, and Geoffrey E. Hinton (2019). *"Similarity of Neural Network Representations Revisited."* In *Proceedings of the 36th International Conference on Machine Learning (ICML)*, PMLR 97, 3519–3529. [arXiv:1905.00414](https://arxiv.org/abs/1905.00414).

### Lineage 4 — Generalized Fisheye Views & Interactive Information Visualization
17. Furnas, George W. (1986). *"Generalized Fisheye Views."* In *Proceedings of the SIGCHI Conference on Human Factors in Computing Systems (CHI '86)*, 16–23. DOI: [10.1145/22339.22342](https://doi.org/10.1145/22339.22342).

---

## III. Adjacent Prior Art (Narrative Geometry & Embedding Anisotropy)

1. Toubia, Olivier, Jonah Berger, and Jehoshua Eliashberg (2021). *"How Quantifying the Shape of Stories Predicts Their Success."* *Proceedings of the National Academy of Sciences*, 118(26), e2011695118. DOI: [10.1073/pnas.2011695118](https://doi.org/10.1073/pnas.2011695118).
2. Gooding, Sian, and Edward Grefenstette (2025). *"Interaction Dynamics as a Reward Signal for LLMs."* arXiv preprint [arXiv:2511.08394](https://arxiv.org/abs/2511.08394) `[cs.CL]` (TRACE conversational geometry).
3. Mu, Jiaqi, Suma Bhat, and Pramod Viswanath (2018). *"All-but-the-Top: Simple and Effective Postprocessing for Word Representations."* In *International Conference on Learning Representations (ICLR)*. [arXiv:1702.01417](https://arxiv.org/abs/1702.01417).
4. Ethayarajh, Kawin (2019). *"How Contextual are Contextualized Word Representations? Comparing the Geometry of BERT, ELMo, and GPT-2 Embeddings."* In *Proceedings of EMNLP-IJCNLP 2019*, 55–65. DOI: [10.18653/v1/D19-1006](https://doi.org/10.18653/v1/D19-1006).
5. Timkey, William, and Marten van Schijndel (2021). *"All Bark and No Bite: Rogue Dimensions in Transformer Language Models Obscure Representational Quality."* In *Proceedings of EMNLP 2021*, 4527–4546. DOI: [10.18653/v1/2021.emnlp-main.372](https://doi.org/10.18653/v1/2021.emnlp-main.372) · [arXiv:2109.04404](https://arxiv.org/abs/2109.04404).

---

## IV. KLens Original Scientific & Systems Contributions

The following formulations and systems are original to KLens and should not be misattributed to prior papers:
- **Phantom-Center Multi-Cluster Residual Resolution & Full Geometric Disagreement Spectrum** (`0°` Aligned ↔ `90°` Substantive Orthogonal `✦` vs. Procedural Chair `✧` via `procedural_score` ↔ `180°` Antipodal Contrarian `▲` ↔ Radial Outlier `◆`).
- **15-Primitive Actor-to-Actor & Trajectory Geometric Taxonomy** (`radial_velocity`, `anchor_score`, `orbiter_score`, `spiral_score`, `pendulum_score`, `satellite_score`, `bridge_score`, `wedge_score`, `reframer_score`, `shadow_score`, `vortex_score`, `goalpost_score`, `procedural_score`, room-level `Polytope`, `Shear`, `Limit Cycle`) & **5-State Topological Phase Machine**.
- **Within-Trace Round-Shuffled Null Adaptive Calibration** (`--threshold-mode adaptive`) & **3-Way Applicability Conservation** (`computed_active` / `computed_zero` / `hatched n/a`).
- **11-Point Mask-Immune Congruence Contract** (`RANDOM_NULL` ceiling), **LOTO Global Cone-Centering + Q7 MDE Two-Axis `(Cohesion, Directionality)` Phase Plane**, and **Per-Trace RMS Hybrid NLI Scaling** ($r = 0.266$).
- **Strictly Causal `<1 ms` Streaming Core** (`ProcrustesOnlineProjector`, `AdaptiveMacroBeatScheduler`, `AdditivePotentialField`), **4-Track Narrative Diarizer**, and **Archival Cotton / Dusk Folio Unified Research Workbench**.
