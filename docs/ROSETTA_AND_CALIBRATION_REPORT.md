# KLens Unified Reporting Contract: Q7 Directionality Positive Control, 4-Language Zero-OCR Rosetta Stone, and 11-Point Segmentation Congruence

This report documents three linked empirical studies promoted into KLens as one reporting contract:

1. **Q7 Directionality Positive-Control Calibration** (`klens.calibration.placebos.classify_echo_two_axis` + `scripts/benchmarks/rosetta/directionality_positive_control.py`): calibrates the Minimum Detectable Effect Size (MDE) of KLens's LOTO Lag-1 `Directionality (fwd - rev)` detector and converts the Wave 1+2 philosophical negative into explicit 95% upper bounds on directed peer uptake.
2. **Rosetta Stone 4-Language Zero-OCR Multilingual Trajectory Benchmark** (`klens.encoders.BACKBONE_PRESETS` multilingual presets `me5-base`, `pm-mpnet`, `pm-minilm` + `scripts/benchmarks/rosetta/`): tests cross-lingual trajectory invariance across **Chinese (`zh`), English (`en`), French (`fr`), and German (`de`)** using exclusively clean public-domain digital texts (zero OCR, zero copyrighted texts, Analects excluded).
3. **11-Point Segmentation Congruence Contract & `edition_sensitivity` Provenance Tier** (`klens.calibration.congruence`): formalizes fixed-aligned vs. native-segmented congruence gating, mandatory `≥ 3`-seed isotropic `RANDOM_NULL` participation-mask baselines, mask-immune primary semantic metrics, per-trace participation telemetry, and four mandatory segmentation perturbation tests (`P1–P4`) across Mencius, Zhuangzi, and Plato.

No raw corpus texts are redistributed in this repository; all public-domain texts are fetched on demand via `python3 scripts/run_rosetta_and_calibration.py`.

---

## 1. Q7 Directionality Positive-Control Calibration & Two-Axis Reporting

![KLens Q7 Directionality Positive-Control Calibration & Two-Axis Phase Plane](../assets/directionality_positive_control_calibration.png)

*How to read this figure*: **Panel A** sweeps injected directed peer uptake weight $\alpha \in [0.00, 0.60]$ on the empirical 48-dim MiniLM philosophical manifold (`M = 30` traces/cell, `N = 5` speakers, reversible AR(1) topic walk `rho_topic = 0.72`, `decay_lam = 0.65`, `p_speak = 0.65`). **Panel B** plots the two-axis `(Cohesion, Directionality)` phase plane, separating the horizontal *Reversible Shared-Topic Regime* (`Cohesion > 0`, `Δrev ≈ 0`) from the upward *Directed Peer-Uptake Regime* (`α ≥ 5%`), with all 7 Wave 1+2 philosophical cohorts overlaid.

### Calibration Curve & Minimum Detectable Effect Size (MDE)

| Horizon | Null Cohesion ($\alpha=0$) | Null Directionality ($\alpha=0$, 95% CI, $p$) | Null FP (`p<0.05`) | MDE $\alpha_{\min}$ (`p<0.05`) | MDE $\alpha_{\min}$ (`p<0.01`) | Slope ($\Delta_{\mathrm{rev}} / \alpha$, $0\text{–}0.40$) | $\Delta_{\mathrm{rev}}$ at $\alpha=0.25$ | $\Delta_{\mathrm{rev}}$ at $\alpha=0.60$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`T = 15`** | `+0.0798` (`p<0.001`) | `+0.0002` (`[-0.0045, +0.0047]`, `p=0.875`) | **0%** | **`≤ 0.05`** | **`≤ 0.05`** | `0.0799` | `+0.0195` | `+0.0343` |
| **`T = 30`** | `+0.0718` (`p<0.001`) | `+0.0008` (`[-0.0049, +0.0064]`, `p=0.795`) | **0%** | **`≤ 0.05`** | **`≤ 0.05`** | `0.1957` | `+0.0509` | `+0.1112` |
| **`T = 60`** | `+0.0843` (`p<0.001`) | `+0.0041` (`[-0.0030, +0.0121]`, `p=0.265`) | **0%** | **`≤ 0.05`** | **`≤ 0.05`** | `0.1923` | `+0.0587` | `+0.1036` |

### Mandatory Paper Caveats (Encoded in `Q7_POSITIVE_CONTROL_CALIBRATION`)
- **Harness sensitivity, not human mechanism**: The semi-synthetic AR(1) walk on the empirical 48-dim philosophical manifold calibrates the statistical sensitivity of the KLens LOTO harness; it does not model human conversational uptake mechanisms directly.
- **Short-trace saturation (`T ≤ 15`)**: At `T = 15`, uptake weights above `α = 0.40` saturate `Δrev` (`slope = 0.080` vs. `0.196` at `T = 30`) because rapid group convergence elevates reverse similarity `L1_rev` alongside `L1_fwd`. Short traces lose upper-range directionality resolution.

### Implied 95% Upper Bounds on Directed Peer Uptake Across Real Philosophical Cohorts

Using the calibrated `T = 30` slope (`0.1957` per unit `α`), `evaluate_causal_echo_and_placebos()` surfaces two explicit axes (`cohesion` vs. `directionality`) and restricts causal language to traces with statistically significant positive `directionality`:

| Cohort | $M$ | MiniLM Cohesion ($\Delta_{\mathrm{cross}}$) | MiniLM Directionality ($\Delta_{\mathrm{rev}}$, 95% CI, $p$) | MiniLM $\alpha_{95\%}$ UB | BGE-base Directionality ($\Delta_{\mathrm{rev}}$, 95% CI, $p$) | BGE-base $\alpha_{95\%}$ UB | Regime Label |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`ALL_PRIMARY`** | 208 | `+0.0309` | `-0.0020` (`[-0.0044, +0.0009]`, `p=0.145`) | **`≤ 0.5%`** | `-0.0015` (`[-0.0042, +0.0008]`, `p=0.220`) | **`≤ 0.4%`** | `local_topic_autocorrelation` |
| **`LONG_T_GE_15`** | 98 | `+0.0250` | `+0.0001` (`[-0.0020, +0.0022]`, `p=0.910`) | **`≤ 1.1%`** | `+0.0003` (`[-0.0017, +0.0025]`, `p=0.750`) | **`≤ 1.3%`** | `local_topic_autocorrelation` |
| `plato_dialogues` | 28 | `+0.0258` | `+0.0001` (`[-0.0022, +0.0026]`, `p=0.865`) | **`≤ 1.3%`** | `+0.0002` (`[-0.0029, +0.0030]`, `p=0.890`) | **`≤ 1.5%`** | `local_topic_autocorrelation` |
| `chinese_classics` | 54 | `+0.0522` | `+0.0002` (`[-0.0042, +0.0053]`, `p=0.890`) | **`≤ 2.7%`** | `+0.0007` (`[-0.0033, +0.0048]`, `p=0.700`) | **`≤ 2.5%`** | `local_topic_autocorrelation` |
| `aquinas_summa` | 82 | `+0.0667` | `-0.0018` (`[-0.0091, +0.0058]`, `p=0.680`) | **`≤ 3.0%`** | `-0.0026` (`[-0.0091, +0.0043]`, `p=0.450`) | **`≤ 2.2%`** | `local_topic_autocorrelation` |
| `talmud_bavli` | 35 | `+0.0856` | `+0.0000` (`[-0.0067, +0.0086]`, `p=0.905`) | **`≤ 4.4%`** | `-0.0003` (`[-0.0061, +0.0067]`, `p=0.990`) | **`≤ 3.4%`** | `local_topic_autocorrelation` |
| `descartes_objections` | 7 | `+0.0309` | `-0.0034` (`[-0.0160, +0.0054]`, `p=0.545`) | `≤ 2.8%` | `+0.0082` (`[+0.0035, +0.0178]`, `p<0.001`) | `≤ 9.1%` | *small-cohort backbone hypothesis* |
| `leibniz_clarke` | 1 | `+0.0578` | `+0.0014` *(single-trace point est.)* | `0.7%` *(pt)* | `+0.0022` *(single-trace point est.)* | `1.1%` *(pt)* | *single-trace point estimate* |
| `hume_dialogues` | 1 | `+0.0480` | `+0.0043` *(single-trace point est.)* | `2.2%` *(pt)* | `+0.0039` *(single-trace point est.)* | `2.0%` *(pt)* | *single-trace point estimate* |

---

## 2. Rosetta Stone 4-Language Zero-OCR Benchmark (`ZH / EN / FR / DE`)

### Corpus Scope & Provenance (R-Q4 & R-Q5)
- **Strict exclusions**: Zero copyrighted sources (Arabic Averroes/Ghazali English and modern Zhuangzi excluded), zero OCR (Latin Couvreur/Julien dropped), and *Analects* excluded as a trajectory cohort (aphoristic/editorial order).
- **Primary — Mencius (14 half-books, 4 languages)**:
  - `zh`: Chinese Wikisource (`260 / 260` canonical `=== pnum ===` numbered passages).
  - `en`: James Legge (English Wikisource bilingual, matched deterministically via Hanzi anchors to canonical `=== pnum ===`).
  - `fr`: Guillaume Pauthier 1846 (Project Gutenberg `#44958`, `259 / 260`, bracketed Zhu Xi commentary stripped).
  - `de`: Richard Wilhelm 1916 *Mong Dsï* (Zeno.org, `cp1252`, `259 / 260`; `1` omission logged `not_applicable`, never interpolated).
  - **Four-way exact passage alignment rate (R-Q4)**: **`257 / 260` (`98.85%`)**, all `14 / 14` half-books aligned (`11 / 14` with `N ≥ 3`).
  - **Independent Classical Chinese speaker attribution vs. English Legge (R-Q5)**: `359` explicit + `314` alternated cues (`0` fallback defaults) across `259` passages → **`Precision = 88.2%`, `Recall = 86.4%`, `F1 = 87.3%`**, exact passage speaker-set match `67.6%`.
- **Companion — Zhuangzi (4 languages)**: Chinese Wikisource (`zh`), Herbert Giles 1889 Gutenberg `#59709` (`en`, `interpretive_free_translation`), Léon Wieger 1913 French Wikisource (`fr`, `interpretive_free_translation`), Richard Wilhelm 1912 *Dschuang Dsï* Zeno.org (`de`, `Books I–XXVII`, `Ch. 28–33` omitted). `8` four-way dialogue chapters loaded; `25` non-dialogue / omitted chapters logged `not_applicable`.
- **Pipeline invariants**: `576 / 576` trace-backbone runs completed with **`0` bridge leaks**, **`0` non-finite values**, and **`100%` three-way applicability conservation**.

![Rosetta Stone 4-Language Invariance Heatmap and Variance Decomposition](../assets/rosetta_cross_language_heatmap.png)

*How to read this figure*: **Panel A** shows 4×4 aligned passage-turn cosine on `me5-base` (`0.783–0.833` vs. `RANDOM_NULL = 0.000`). **Panel B** shows mask-immune trajectory similarity: upper triangle `T × T` Trajectory RDM Mantel $\rho$ (`+0.54–+0.64`) and lower triangle full-D mean-centered step cosine (`+0.16–+0.34`). **Panel C** decomposes descriptor Spearman across cross-backbone, fixed-grid, native-segmented, within-English Plato, and free-translation Zhuangzi, displaying the red dashed `Fixed-Grid Mask Null (T1 = 0.83)` ceiling.

### Cross-Language Invariance & Paired Backbone Recommendation (R-Q1, R-Q2, R-Q3)

| Backbone / Control (Mencius Fixed-Grid, 14 Half-Books, 6 Language Pairs) | Aligned Cell Cos | Centered Step Cos (`ZH` / Latin) | Trajectory RDM Mantel $\rho$ (`ZH` / Latin) | $K^*$ Spearman (`ZH` / Latin) | Raw Tier-1 $\rho$ (`N≥3`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`me5-base`** (`Xenova/multilingual-e5-base`, 768d) | **`+0.808`** | `+0.237` (`+0.175` / `+0.299`) | **`+0.581`** (**`+0.574`** / **`+0.588`**) | `+0.737` (`+0.644` / `+0.830`) | `+0.710`* |
| **`pm-mpnet`** (`Xenova/paraphrase-multilingual-mpnet-base-v2`, 768d) | `+0.703` | **`+0.420`** (**`+0.345`** / **`+0.496`**) | `+0.374` (`+0.280` / `+0.468`) | **`+0.896`** (**`+0.883`** / `+0.909`) | `+0.667`* |
| **`pm-minilm`** (`Xenova/paraphrase-multilingual-MiniLM-L12-v2`, 384d) | `+0.660` | `+0.380` (`+0.317` / `+0.443`) | `+0.372` (`+0.334` / `+0.410`) | `+0.895` (`+0.843` / `+0.946`) | `+0.666`* |
| **`minilm`** *(English-only negative control)* | `+0.221` *(collapses)* | `+0.079` (`+0.052` / `+0.106`) | `+0.285` (`+0.265` / `+0.305`) | `+0.453` (**`+0.042`** / `+0.865`) | `+0.713`* |
| **`RANDOM_NULL`** *(3-seed random vectors, identical mask)* | **`-0.0002`** | **`+0.0006`** | **`+0.0055`** | `+0.996`* | **`+0.831`**\* |

*\*Raw fixed-grid descriptors carry a high participation-mask floor (`RANDOM_NULL = +0.831`); mask-immune metrics (`Aligned Cell Cos`, `Centered Step Cos`, `Trajectory RDM Mantel`, and `minilm` `ZH` collapse on `K*`) are the primary evidence of cross-lingual semantic preservation.*

![4-Language Semantic Trajectory Overlays of Exact-Aligned Mencius](../assets/rosetta_trajectory_overlay.png)

*How to read this figure*: Raw joint multilingual PCA projections (top row, zero rotation) and 2D orthogonal Procrustes overlays with passage synchrony tethers (bottom row) on `me5-base` for **Mencius Book I.A (*King Hui of Liang*, `T=6`)** and **Book I.B (*King Xuan of Qi*, `T=16, N=4`)**. All four languages preserve both geometric phase arcs and per-speaker `effective_rank` ordering.

![Rosetta Stone R-Q3 Multilingual Backbone x Language Cone Geometry and Mask-Immune Recovery](../assets/rosetta_backbone_language_cone.png)

*How to read this figure*: **Panel A** compares centered effective dimension (`PR`) across backbones and languages (`me5-base` preserves `PR = 55–77`; English-only `minilm` collapses Chinese to `22`). **Panel B** shows cross-lingual aligned passage cosine (`minilm` collapses to `0.11–0.34`). **Panel C** proves mask-immune trajectory recovery separates all three multilingual backbones from both `minilm` and `Random Mask Null (0.00–0.01)`. **Paired backbone recommendation**: use `me5-base` (best RDM Mantel, near-zero CJK penalty) alongside `pm-mpnet` (best centered directional step alignment and `K*` recovery); never use English-only `minilm` cross-lingually.

---

## 3. 11-Point Segmentation Congruence Contract & 4 Perturbation Tests

Implemented in `klens.calibration.congruence` (`EditionSensitivityTier`, `compute_participation_telemetry`, `evaluate_congruence_gate`, `compute_mask_immune_trajectory_metrics`, `generate_mask_null_state`, `compute_mask_null_excess`, and `P1–P4` perturbation operators).

![KLens Segmentation Congruence Audit & 4 Perturbation Tests](../assets/segmentation_congruence_and_perturbations.png)

*How to read this figure*: **Panel A** compares raw Tier-1 speaker $\rho$, 3-seed mask-null floor, and mask-immune Trajectory RDM Mantel $\rho$ across Mencius, Plato, and Zhuangzi (`✓` = `≥ 95%` alignment & mask Jaccard `CONGRUENT`, `✗` = `NON_CONGRUENT`). **Panel B** reports unperturbed vs. perturbed Tier-1 rank stability across all four perturbations (`P1–P4`). **Panel C** shows spoken fraction, silent carry-forward fraction, and cross-version mask Jaccard explaining why sparse fixed grids carry elevated mask-null floors.

### Master 3-Corpus Congruence Table (`Fixed` vs. `Native` + 3-Seed Mask-Null Excess)

| Corpus & Mode | Backbone | Congruence Gate (`align` / `maskJ` / `spkEx`) | Participation (`spkFrac` / `cfSil` / `sing` / `brApp`) | Mask-Immune: Cell Cos (ex) | Mask-Immune: Step Cos (ex) | Mask-Immune: RDM Mantel (ex) | Tier-1 Raw / Null / **Excess** | $|\lambda_2|$ Raw / Null / **Excess** |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Mencius Fixed** (`84` pairs, `===pnum===`) | `me5-base` | **CONGRUENT** (`98.9%` / `1.00` / `1.00`) | `0.40 / 0.56 / 0.39 / 0.09` | **`+0.808`** (`+0.807`) | `+0.237` (`+0.235`) | **`+0.581`** (`+0.560`) | `+0.710 / +0.805` / **`-0.095`** | `+0.836 / +0.744` / **`+0.092`** |
| **Mencius Fixed** (`84` pairs) | `pm-mpnet` | **CONGRUENT** (`98.9%` / `1.00` / `1.00`) | `0.40 / 0.56 / 0.39 / 0.11` | `+0.703` (`+0.701`) | **`+0.420`** (`+0.418`) | `+0.374` (`+0.352`) | `+0.667 / +0.805` / **`-0.138`** | `+0.616 / +0.744` / `-0.128` |
| **Mencius Native** (`84` pairs) | `me5-base` | NON-CONGRUENT (`98.9%` / `0.51` / `0.14`) | `0.34 / 0.63 / 0.25 / 0.32` | `N/A` *(spkCos `+0.868`)* | `N/A` | `N/A` | `+0.347 / +0.351` / `-0.004` | `+0.164 / +0.039` / **`+0.125`** |
| **Plato Fixed** (`15` pairs, Perseus vs Jowett) | `me5-base` | NON-CONGRUENT (`89.3%` / `1.00` / `1.00`) | `0.62 / 0.31 / 0.09 / 0.03` | **`+0.849`** (`+0.851`) | `+0.188` (`+0.190`) | **`+0.496`** (`+0.488`) | `+0.359 / +0.513` / **`-0.154`** | `+0.711 / +0.382` / **`+0.329`** |
| **Plato Fixed** (`15` pairs) | `minilm` | NON-CONGRUENT (`89.3%` / `1.00` / `1.00`) | `0.62 / 0.31 / 0.09 / 0.07` | `+0.438` (`+0.439`) | `+0.230` (`+0.232`) | `+0.267` (`+0.260`) | `+0.253 / +0.513` / **`-0.260`** | `+0.411 / +0.382` / `+0.029` |
| **Plato Native** (`15` pairs, Wave 1+2) | `minilm` | NON-CONGRUENT (`89.3%` / `0.80` / `0.87`) | `0.63 / 0.29 / 0.05 / 0.10` | `N/A` *(spkCos `+0.734`)* | `N/A` | `N/A` | `+0.306 / +0.497` / **`-0.191`** | `+0.446 / +0.370` / `+0.076` |
| **Zhuangzi Fixed** (`24` pairs, free trans.) | `me5-base` | NON-CONGRUENT (`46.0%` / `1.00` / `1.00`) | `0.43 / 0.55 / 0.38 / 0.00` | `+0.790` (`+0.788`) | `+0.080` (`+0.076`) | `+0.114` (`+0.102`) | `+0.508 / +0.529` / `-0.021` | `+0.455 / +0.636` / `-0.181` |
| **Zhuangzi Native** (`48` pairs) | `me5-base` | NON-CONGRUENT (`46.0%` / `0.34` / `0.08`) | `0.37 / 0.60 / 0.26 / 0.16` | `N/A` *(spkCos `+0.861`)* | `N/A` | `N/A` | `+0.399 / +0.342` / `+0.057` | `+0.130 / +0.101` / `+0.029` |

### Four Mandatory Segmentation Perturbation Tests (`P1–P4`)

| Corpus & Backbone | `P1: Merge Adjacent` | `P2: Split Long Turns` | `P3: Drop Narrator Cues` | `P4: Shift Boundary 1-Sent` |
| :--- | :---: | :---: | :---: | :---: |
| **Mencius EN (`me5-base`)** | **STABLE** `T1=+0.758` (`ex +0.076`) | MODERATE `T1=+0.506` (**`orb=+0.137`**) | **STABLE** `T1=+0.882`, `RDM=+0.860` | **STABLE** `T1=+0.909`, `RDM=+0.680` |
| **Mencius ZH (`me5-base`)** | MODERATE `T1=+0.737` (`ex +0.108`) | MODERATE `T1=+0.643` (`orb=+0.696`) | MODERATE `T1=+0.730`, `RDM=+0.811` | MODERATE `T1=+0.695`, `RDM=+0.860` |
| **Mencius EN (`pm-mpnet`)** | MODERATE `T1=+0.661` | **SENSITIVE** `T1=+0.363` (**`orb=+0.006`**) | **STABLE** `T1=+0.966` (`ex +0.084`), `RDM=+0.922` | **STABLE** `T1=+0.801`, `RDM=+0.654` |
| **Plato EN (`minilm`)** | MODERATE `T1=+0.525` (`ex +0.161`) | MODERATE `T1=+0.646` (`ex +0.219`) | **STABLE** `T1=+0.998` (**`ex +0.457`**), `RDM=+0.999` | **STABLE** `T1=+0.753` (`ex +0.244`), `RDM=+0.738` |

**Key perturbation finding**: Stripping narrator attribution framing (`P3`) and shifting turn boundaries by ±1 sentence (`P4`) leave trajectories and rankings intact. Splitting long monologues into consecutive single-speaker rounds (`P2`) is the sharpest descriptor vulnerability: it breaks `orbiter_score` on Mencius (`+0.137` / `+0.006`) by inserting unilateral silent carry-forward rounds, while `effective_rank` (`0.89–0.92`), `centroid_path_length` (`0.97–0.996`), and `K*` (`0.83–0.97`) remain stable.

---

## Reproducing Locally

**In the Workbench (`klens ui`):**
- Use **`03 · Compare`** (Two Traces or Same Trace · Two Configs) to compare translations or multilingual backbones (`me5-base`, `pm-mpnet`, `pm-minilm`, `minilm`) side-by-side with aligned trajectory overlays and synced 26-lens round stepping.
- Use **`04 · Calibrate`** to run multi-backbone calibration and inspect the inline **C4 Calibration Plate SVG** on any local corpus folder (see [**docs/REPLICATION_GUIDE.md**](REPLICATION_GUIDE.md)).

<details>
<summary>CLI equivalent (full Q7 + zero-OCR Rosetta batch fetch & congruence audit)</summary>

```bash
# Run Q7 positive-control calibration, on-demand Rosetta fetch (public domain, zero OCR), and congruence audit
python3 scripts/run_rosetta_and_calibration.py --stages positive-control,ingest,rosetta --work-dir out/rosetta_benchmark
```

</details>
