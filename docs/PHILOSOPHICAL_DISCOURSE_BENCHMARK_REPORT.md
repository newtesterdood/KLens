# KLens Philosophical Discourse Benchmark Report (Waves 1 & 2)

**Baseline Evaluated:** Shipped KLens (`InteractionState.from_raw`, `SilencePolicy.GATED`, per-trace RMS `target_stance_ratio = 0.266`, centered-delta `bridge_score`, `klens.calibration.evaluate_descriptor_pair`, LOTO global cone-centered echoes)  
**Corpus Scope:** **286 traces** (**208 primary** + **78 paired translation, modernization, and Steinsaltz bold-core ablation variants**) across **7 historical philosophical discourse cohorts** (`plato_dialogues`, `aquinas_summa`, `talmud_bavli`, `chinese_classics`, `descartes_objections`, `leibniz_clarke`, `hume_dialogues`), spanning `T = 4..70` rounds and `N = 2..10` speakers (`12,677` unique spoken cells encoded on both `all-MiniLM-L6-v2` and `bge-base-en-v1.5` int8 ONNX, plus `47,677` DeBERTa-v3-xsmall NLI pairs).  
**Interactive Exploration (`klens ui`):** Inspect individual philosophical dialogues via **`01 · Corpus & Ingest → Upload & 4-Track Diarizer`**, compare translations or backbones side-by-side in **`03 · Compare`**, and run multi-backbone corpus calibration in **`04 · Calibrate`** (see [**docs/REPLICATION_GUIDE.md**](REPLICATION_GUIDE.md)).  
**Full 286-Trace Batch Harness (CLI equivalent):** Raw texts are **not redistributed** in this repository (respecting `CC-BY-NC` / `CC-BY-NC-ND` and non-commercial attribution terms); the full batch pipeline reproduces on demand into the gitignored cache directory via:

<details>
<summary>CLI batch command</summary>

```bash
python3 scripts/run_philosophical_benchmark.py
```

</details>

---

## Executive Summary & Unvarnished Findings

This benchmark stress-tests KLens far outside short-horizon modern debates (`T = 4..10`) across **2,400 years of long-form philosophical dialogues, scholastic disputations, rabbinic dialectics, and early modern correspondence** (`T = 4..70`), answering **7 empirical measurement questions (Q1–Q7)** with zero silent exclusions (`65` exclusions explicitly logged), **0 NaN/Inf**, **0 / 2,288** `bridge_score` singleton-pole leaks, and **100%** 3-way applicability conservation (`computed_active + not_applicable + sparse_zero == M`).

### Key Confirmations & Two Headline Honest Negatives

1. **Q1 — Long-Trace Tier-1 Invariance (CONFIRMED on $N \ge 3$):** On multi-speaker primary traces (`ALL_PRIMARY_N_GE_3`, `M=176`, `T=4..70`), within-backbone `hybrid_propA vs. hybrid_propB` replicates the 975-trace short-corpus benchmark verbatim: **`7/7` Tier-1 PASS on both MiniLM (`+0.89`) and BGE-base (`+0.88`)**, `8/13 (+0.769 / +0.759)`. On long multi-speaker traces (`T >= 15, N >= 3`, `M=76`), MiniLM climbs to **`10/13 (+0.802)`** (with `pendulum_score` graduating to PASS on longer horizons), and `chinese_N_ge_3` (`M=40`) reaches **`7/7 (+0.86)` / `10/13` cross-backbone**. Separating `N = 2` dyads (`M=32`) is mandatory: `plato_N_eq_2` drops to `3/7 (+0.39)` cross-backbone dense vs. `4/7 (+0.74)` on `plato_N_ge_3`.
2. **Q4 — Translation vs. Embedding Invariance (HEADLINE HONEST NEGATIVE):** **Changing the human translator perturbs KLens speaker-level rankings substantially more than changing the embedding backbone.** Across all **26 aligned multi-speaker ($N_{\text{shared}} \ge 3$) translation/modernization pairs** (9 Plato Perseus↔Jowett, 15 Analects Legge↔Lyall, 2 Early Modern Hume + Descartes Sets 1–5):
   - **Same translation, different backbone (`minilm` vs. `bge-base`)**: **`7/7 (+0.853)` Tier-1 (`4/4` pure-dense `+0.905`), `10/13 (+0.731)`** on T1 (`5/7 (+0.818)` on T2).
   - **Same backbone, different translation (`T1` vs. `T2`)**: **`1/7 (+0.388)` MiniLM / `0/7 (+0.380)` BGE-base** (only `effective_rank` passes on MiniLM at `+0.742`).
   - **Matched-binning root-cause verification:** Speaker turn-count correlation between T1 and T2 is `+0.991` on Plato and `+0.993` on Early Modern. Re-binning Perseus vs. Jowett onto an identical `K = 20` progress grid (aligned cell cosine `0.601 MiniLM / 0.831 BGE`; speaker-mean cosine `0.731 / 0.899`) and Analects onto `K = 10` leaves cross-translation at **`0/7 (+0.339 / +0.388)` on Plato** and **`2/7 (+0.517)` / `1/7 (+0.482)` on Analects**, confirming genuine translator lexical/phrasing sensitivity rather than round-packing drift. Macro trajectory scalars (`centroid_path_length r = +0.93`, `K* r = +0.81–+0.95`) survive translation strongly, whereas `anchor_score` (`-0.019 / +0.064`) and signed `radial_velocity`/`spiral_score` (`+0.19–+0.26`) collapse.
3. **Q7 & Q3 — Uncensored Echo, Decay (`Lags 1..8`), & Talmud Generations (SECOND HONEST NEGATIVE):** Removing right-censoring (`LONG_T_GE_15`, `M=98`, `6,424` total L1 utterances) shows **clean monotonic decay (`L1 +0.044 → L6 +0.020`, `exp R² = 0.72–0.74`) beating cross-trace placebos at `p < 0.001`** on every multi-trace cohort—holding even at fixed origin round `t = 16` (`L1 +0.049 → L6 +0.009` MiniLM; `L1 +0.053 → L6 +0.015` BGE). **Yet `fwd - rev ≈ 0.000` (`p > 0.14` everywhere) across both backbones**—on Plato, Aquinas, Chinese Classics, and all three Talmud ablations (full Davidson, `historical_sage`-only, literal `<b>` bold-core, and `Tanna → Amora` cross-generation `-0.0031 / -0.0046`), and controlled `basin_pull` OLS is null (`beta = -0.004, p=0.80` MiniLM; `-0.000, p=0.975` BGE). **Interpretation:** In extended philosophical texts, LOTO residual echo captures **reversible local topic autocorrelation (a stationary Markov topic walk)** rather than unidirectional causal Hawkes excitation. Only genuine point-by-point correspondence (`Descartes` BGE cohort-LOTO `dRev = +0.0082, p=0.0`; `Leibniz-Clarke` lag-2 `dRev = +0.027` + periodic `L6 = +0.113` letter-stride rebound) exhibits directional asymmetry.
4. **Q2 — Socrates Geometry (`n = 26` Dialogues):** Cross-backbone consistent profile: Socrates is **lowest in `procedural_score`** (`rank_pct = 0.00` across all 9 aporetic dialogues, all 4 concession dialogues, and *Gorgias* on both backbones—interlocutors emit brief assent backchannels while Socrates drives conceptual content), **high in `orbiter_score`** (`> peers` in `75.0%` MiniLM / `87.5%` BGE of $N \ge 3$ dialogues), **high in `reframer_score` and `wedge_score`** in aporia and *Gorgias* (`1.00` reframer on both backbones), with **near-zero `radial_velocity` in aporia (`+0.003`) vs. positive convergence in late `synthesis` dialogues (`+0.013 / +0.026`)** where Socrates recedes to peer. Honest cross-backbone divergence: `effective_rank` (`0.854` MiniLM vs. `0.581` BGE) and `anchor_score` (`0.365` MiniLM vs. `0.594` BGE) shift under BGE's tighter embedding cone (`K* = 2.4` vs. `6.5`).
5. **Q5 — Authorship Regimes:** `authored_dialogue` (Plato/Hume: `K* = 6.57, |λ2| = 1.006, path = 25.3, proc = 0.153`), `correspondence` (Descartes/Leibniz-Clarke: highest `orbiter = 0.896`, `shadow = 0.698`, lowest `proc = 0.066`, `|λ2| = 0.980`), and `compiled_dialectic` bifurcating cleanly between template-canalized scholastic Aquinas (`K* = 3.77, |λ2| = 0.861, anchor = 0.036`) and polyphonic Talmud Bavli (`K* = 8.04, |λ2| = 0.952, anchor = 0.000`).
6. **Q6 — Long-Trace `bridge_score` Applicability:** On $N \ge 4$ cohorts (`M = 159`), `bridge_applicable` climbs to **`44.0%` MiniLM / `41.5%` BGE** (`57.1% / 51.4%` Talmud, `53.7% / 41.5%` Aquinas, `46.1%` BGE Plato $N\ge 4$) vs. the short-trace 975-trace baseline (`34.6% / 31.1%`), with **0 / 2,288** leaks—while still failing invariance (`pA vs pB = +0.410 / +0.386`, `XBB = +0.112 / +0.220`), confirming its `tier2_applicability_gated` classification.

---

## 1. Corpus Inventory, Provenance & Zero-Silent-Exclusion Audit

| Cohort | Authorship | Primary Traces | Paired / Ablation Variants | Rounds `T` (med) | Speakers `N` | Source Archive & License |
|---|---|---:|---:|---|---|---|
| `plato_dialogues` | `authored_dialogue` | **28** (`17` $N\ge 3$) | **15** Jowett (`9` $N\ge 3$) | `38..70` (`62`) | `2..9` | Perseus TEI XML (`CC-BY-SA-4.0` / Loeb PD) + Project Gutenberg Jowett (`PD`) |
| `aquinas_summa` | `compiled_dialectic` | **82** (all $N\ge 5$) | 0 | `4..15` (`5`) | `5..6` | Project Gutenberg `#17611` Prima Pars (`PD`) |
| `talmud_bavli` | `compiled_dialectic` | **35** (all $N\ge 4$) | **35** literal `<b>` bold-core | `14..45` (`32`) | `4..9` | Sefaria API v3, William Davidson Edition (`CC-BY-NC`) |
| `chinese_classics` | `compiled_dialectic` | **54** (`19` Analects, `14` Mencius, `21` Zhuangzi) | **19** Analects Lyall (`15` shared $N\ge 3$) | `4..34` (`17`) | `2..10` | Project Gutenberg `#3330`, `#24055`, `#59709` + Wikisource Legge (`PD`) |
| `descartes_objections` | `correspondence` | **7** (`6` pairwise Sets + `1` sequential `N=7` vol.) | **6** Haldane & Ross 1911 + `1` `pair_ref_only` | `7..40` (`13`) | `2..7` | Early Modern Texts (`non-comm. attr.`) + Internet Archive Haldane & Ross Vol. II (`PD`) |
| `leibniz_clarke` | `correspondence` | **1** (`1717` Newton XML) | **1** Bennett EMT modernization | `26` (`21` EMT) | `2` | The Newton Project TEI XML (`CC-BY-NC-ND 3.0` markup / `PD` text) + EMT |
| `hume_dialogues` | `authored_dialogue` | **1** (`1779` Gutenberg `#4583`) | **1** Bennett EMT modernization | `45` (`27` EMT) | `3` | Project Gutenberg `#4583` (`PD`) + Bennett EMT |
| **Total (Waves 1+2)** | — | **208** (`176` $N\ge 3$) | **78** | `4..70` | `2..10` | **286 traces, 65 explicit exclusions, 0 silent drops** |

**Explicitly Logged Exclusions (65 total):**
- **Wave 3 (`2`)**: `buddhist_debate`, `modern_exchanges` (`skipped_by_user_ruling`—out of scope for Waves 1–2).
- **Plato (`9`)**: 8 Perseus works (`Apology` forensic monologue; `Phaedo`, `Parmenides`, `Lovers`, `Charmides`, `Republic` narrated-frame untagged inner speakers; `Cleitophon` `<4` rounds; `Letters` epistles) + `Jowett #1572 Timaeus` prose formatting mismatch. Recursive XML `<said>` walking cleanly preserved *Lysis* (`N=5, T=52`), *Symposium* (`N=9, T=67`), *Euthydemus* (`N=6, T=68`), and *Protagoras* (`N=9, T=63`).
- **Aquinas (`37`)**: 36 Prima Pars Questions with `<4` Articles + `Abelard Sic et Non` (modern English translation copyrighted).
- **Descartes (`2`)**: Set 7 (Bourdin, omitted from Bennett EMT) + Haldane & Ross Set 6 Reply (pages 241–258 absent from IA DjVu OCR scan).
- **Chinese Classics (`15`)**: 1 Analects Book (`<4` rounds), 12 monologue/insufficient-dialogue Zhuangzi chapters, IA Legge Taoism SBE 39–40 (`ocr_corrupted`), `Mozi` (`no_clean_pd_etext`).

**Parsing & NLI Methodological Audits:**
- **2-column PDF reading order:** All three Early Modern Texts PDFs (`leibniz1715.pdf`, `hume1779.pdf`, `descartes1642.pdf`) use 2-column layouts; `pdftotext -raw` with line-wrap de-hyphenation preserved linear column reading order (verified identical opening sentences against 1717 Newton XML and 1779 Gutenberg).
- **Talmud attribution audit (`2,095` utterances across 35 sugyot):** Explicit attribution rate **`62.8%`** (`34.4%` named historical sage, `28.4%` `Stam_Gemara`/`Mishna_Voice` commentator layer), `37.2%` inherited within continuous clauses. All Talmud evaluations report full-voice, `historical_sage`-only, and literal `<b>` bold-core ablations separately.
- **NLI polarity audit (`DeBERTa-v3-xsmall`):** `mean_corr(pA, pB)` across primary cohorts spans `+0.330` (Hume) and `+0.338` (Plato) to `+0.661` (Aquinas), reflecting lexical topic-overlap bias on dense scholastic prose while preserving substantial per-trace stance variance (`std_A = 0.176–0.357`, `std_B = 0.291–0.385`).

---

## 2. Q1 — Long-Trace Tier-1 Invariance (Simpson-Disciplined, $N \ge 3$ vs. $N = 2$)

| Slice | `M` | `T` Range | MiniLM `D vs H_auto` (T1) | MiniLM `pA vs pB` (T1 / 13) | BGE `D vs H_auto` (T1) | BGE `pA vs pB` (T1 / 13) | XBB `Dense` (T1 / 13) | XBB `propA` (T1 / 13) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| **`ALL_PRIMARY_N_GE_3`** | **176** | `4..70` | `5/7 (+0.88)` | **`7/7 (+0.89)` / `8/13 (+0.769)`** | **`7/7 (+0.89)`** | **`7/7 (+0.88)` / `8/13 (+0.759)`** | `4/7 (+0.77)` / `4/13 (+0.618)` | **`5/7 (+0.80)` / `6/13 (+0.653)`** |
| **`LONG_T_GE_15_N_GE_3`** | **76** | `15..70` | `4/7 (+0.88)` | `6/7 (+0.89)` / **`10/13 (+0.802)`** | `6/7 (+0.87)` | `6/7 (+0.90)` / `8/13 (+0.795)` | `4/7 (+0.79)` / `6/13 (+0.669)` | `4/7 (+0.80)` / `7/13 (+0.696)` |
| `ALL_PRIMARY_N_EQ_2` (dyads) | 32 | `5..66` | `5/7 (+0.80)` | `5/7 (+0.80)` | `5/7 (+0.76)` | `6/7 (+0.85)` | `2/7 (+0.59)` | `3/7 (+0.60)` |
| `plato_N_ge_3` | 17 | `41..70` | `5/7 (+0.78)` | **`7/7 (+0.87)` / `10/13 (+0.805)`** | `5/7 (+0.74)` | **`7/7 (+0.88)` / `8/13 (+0.748)`** | `4/7 (+0.74)` / `6/13 (+0.619)` | `4/7 (+0.72)` / `4/13 (+0.633)` |
| `plato_N_eq_2` (dyads) | 11 | `38..66` | `5/7 (+0.87)` | `6/7 (+0.92)` | `3/7 (+0.75)` | `7/7 (+0.95)` | `3/7 (+0.39)` | `4/7 (+0.46)` |
| `aquinas_summa` | 82 | `4..15` | `6/7 (+0.87)` | `5/7 (+0.87)` / `6/13 (+0.720)` | `5/7 (+0.89)` | **`7/7 (+0.86)` / `9/13 (+0.716)`** | `3/7 (+0.73)` / `3/13 (+0.548)` | `4/7 (+0.78)` / `4/13 (+0.585)` |
| `talmud_bavli` | 35 | `14..45` | `4/7 (+0.93)` | `6/7 (+0.92)` / `9/13 (+0.811)` | `6/7 (+0.92)` | `6/7 (+0.93)` / `9/13 (+0.818)` | `4/7 (+0.81)` / `6/13 (+0.682)` | `4/7 (+0.83)` / `5/13 (+0.713)` |
| `chinese_N_ge_3` | 40 | `4..34` | **`7/7 (+0.91)`** | **`7/7 (+0.93)` / `10/13 (+0.838)`** | **`7/7 (+0.93)`** | **`7/7 (+0.92)` / `10/13 (+0.841)`** | `6/7 (+0.84)` / `8/13 (+0.712)` | **`7/7 (+0.86)` / `10/13 (+0.767)`** |
| `descartes_all` | 7 | `7..40` | `4/7 (+0.64)` | `3/7 (+0.73)` | `5/7 (+0.70)` | `5/7 (+0.76)` | `3/7 (+0.66)` | `5/7 (+0.75)` |
| `hume_dialogues` (`N=3`) | 1 | `45` | `5/7 (+0.79)` | `4/7 (+0.50)` | `5/7 (+0.57)` | `5/7 (+0.57)` | `5/7 (+0.71)` | `6/7 (+0.86)` |
| `leibniz_clarke` (`N=2`) | 1 | `26` | `4/7 (+0.29)` | `6/7 (+0.86)` | `5/7 (+0.57)` | `5/7 (+0.71)` | `5/7 (+0.57)` | `3/7 (+0.14)` |

**Per-Descriptor Highlights (`ALL_PRIMARY_N_GE_3`, `M=176`):**
- Within-backbone `pA vs pB`: all 7 Tier-1 descriptors pass on both backbones (`procedural +0.967/+0.987`, `effective_rank +0.958/+0.964`, `orbiter +0.899/+0.881`, `shadow +0.889/+0.879`, `anchor +0.871/+0.860`, `spiral +0.824/+0.810`, `radial_velocity +0.821/+0.808`), plus `pendulum_score` (`+0.842/+0.800`).
- Cross-backbone (`minilm vs bge-base`): pure-dense passes `4/7` (`procedural +0.954`, `effective_rank +0.814`, `shadow +0.812`, `orbiter +0.792`), while `anchor_score` (`+0.675` dense) recovers to PASS (`+0.743`) under `hybrid_propA` (`5/7` Tier-1, `6/13` with `pendulum +0.747`).

---

## 3. Q2 — Socrates Geometry (`plato_dialogues`, `n = 26` Socrates Dialogues)

| Descriptor | MiniLM Dense (`N>=3`, n=16) `soc / peer / rank_pct` | BGE Dense (`N>=3`, n=16) `soc / peer / rank_pct` | MiniLM Dense (`N=2`, n=10) `rank_pct` | Cross-Backbone Summary |
|---|---|---|---|---|
| `procedural_score` | `0.083 / 0.163 / 0.216` (`gt 18.8%`) | `0.079 / 0.155 / 0.195` (`gt 25.0%`) | `0.000` (`gt 0%`) | **Invariant LOW** (`0.00` in all aporia, concession, and *Gorgias*) |
| `orbiter_score` | `0.801 / 0.736 / 0.584` (`gt 75.0%`) | `0.808 / 0.732 / 0.631` (`gt 87.5%`) | `0.700` (BGE `0.900`) | **Invariant HIGH** (tangential dialectical circling) |
| `reframer_score` | `0.546 / 0.483 / 0.693` (`gt 75.0%`) | `0.558 / 0.488 / 0.628` (`gt 68.8%`) | `0.500` (dyad tie) | **Consistent HIGH** in multi-speaker dialogues (`1.00` in *Gorgias*) |
| `wedge_score` | `0.125 / 0.081 / 0.636` (`gt 62.5%`) | `0.040 / 0.042 / 0.558` (`gt 43.8%`) | `0.500` (0 in dyads) | **High in aporia & *Gorgias*** (`0.74` mLM / `0.63` BGE; *Gorgias* `0.75/1.00`) |
| `radial_velocity` | `+0.007 / +0.016 / 0.548` | `+0.016 / +0.020 / 0.600` | `0.200` (BGE `0.400`) | **Outcome-sensitive**: near-zero in aporia (`+0.003`), positive in synthesis (`+0.013/+0.026`) |
| `shadow_score` | `0.630 / 0.552 / 0.692` (`gt 81.2%`) | `0.600 / 0.560 / 0.485` (`gt 68.8%`) | `0.900` (BGE `0.600`) | **Above peer mean on both**, stronger rank on MiniLM |
| `effective_rank` | `4.18 / 3.21 / 0.763` (`gt 68.8%`) | `1.84 / 1.80 / 0.581` (`gt 62.5%`) | `1.000` (BGE `0.500`) | **Cone-attenuated**: dominant on MiniLM, compressed by BGE cone (`K* = 2.4`) |
| `anchor_score` | `0.005 / 0.008 / 0.500` (`gt 18.8%`) | `0.016 / 0.004 / 0.594` (`gt 31.2%`) | `0.150` (BGE `0.750`) | **Backbone-divergent** (near-zero absolute magnitude flips rank in dyads) |

**Outcome Stratification (MiniLM / BGE Dense):**
- **Aporetic (`n = 9`):** `proc_pct = 0.00 / 0.00`, `orb_pct = 0.70 / 0.84`, `rad = +0.003 / +0.003`, `refr_pct = 0.70 / 0.58`, `wdg_pct = 0.74 / 0.63`, `|λ2| = 1.006 / 1.007`.
- **Hardening (`n = 1`, *Gorgias*):** `effR_pct = 1.00 / 1.00`, `refr_pct = 1.00 / 1.00`, `shad_pct = 1.00 / 1.00`, `orb_pct = 0.75 / 1.00`, `wdg_pct = 0.75 / 1.00`, `rad = 0.000 / 0.000`, `proc_pct = 0.00 / 0.00`.
- **Late Synthesis (`n = 5`, *Sophist*, *Statesman*, *Philebus*, *Symposium*, *Timaeus*):** Socrates recedes to peer (`effR_pct` drops to `0.58 / 0.38`, `orb_pct` drops to `0.47 / 0.42`, `proc_pct` rises to `0.39 / 0.39`) as `radial_velocity` turns positive (`+0.013 / +0.026`).

---

## 4. Q4 — Translation vs. Embedding Invariance

| Paired Family (`dense`) | `N>=3` Pairs | MiniLM `(T1, T2)` | BGE `(T1, T2)` | XBB `(T1 only)` | XBB `(T2 only)` | `mLM(T1) vs BGE(T2)` | Macro `path_r` / `K*_r` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plato (Perseus vs. Jowett) | 9 (+6 dyads) | `0/7 (+0.287)` | `0/7 (+0.282)` | **`5/7 (+0.763)`** | **`5/7 (+0.812)`** | `0/7 (+0.140)` | `+0.93` / `+0.31` |
| Plato matched `K = 20` rebin | 9 | `0/7 (+0.339)` | `0/7 (+0.388)` | `2/7 (+0.596)` | — | — | *(aligned cell cos `0.601 / 0.831`)* |
| Analects (Legge vs. Lyall) | 15 (+4 dyads) | `2/7 (+0.557)` | `1/7 (+0.467)` | **`6/7 (+0.909)`** | `4/7 (+0.794)` | `1/7 (+0.482)` | `+0.55` / `+0.81` |
| Analects matched `K = 10` rebin | 15 | `2/7 (+0.517)` | `1/7 (+0.482)` | **`6/7 (+0.880)`** | — | — | *(aligned cell cos `0.611 / 0.762`)* |
| Early Modern (Hume + Desc. 1–5) | 2 (+6 dyads) | `1/7 (+0.132)` | `0/7 (+0.066)` | **`5/7 (+0.745)`** | `2/7 (+0.816)` | `0/7 (+0.051)` | `+0.98` / `+0.95` |
| **POOLED Translations + Mod.** | **26** (+16 dyads) | **`1/7 (+0.388)`** | **`0/7 (+0.380)`** | **`7/7 (+0.853)`** | **`5/7 (+0.818)`** | **`0/7 (+0.360)`** | **`+0.93` / `+0.55`** |
| Talmud Full vs. Literal `<b>` Core | 35 | `1/7 (+0.289)` | `0/7 (+0.240)` | `4/7 (+0.806)` | `4/7 (+0.821)` | `1/7 (+0.281)` | `+0.78` / `+0.67` |

**Per-Descriptor Cross-Translation Breakdown (`ALL_TRANSLATION_AND_MOD_POOLED`, `N >= 3`, MiniLM / BGE):**
- **Resilient / partial:** `effective_rank` (`+0.742 PASS / +0.557`), `wedge` (`+0.628 / +0.596`), `pendulum` (`+0.616 / +0.600`), `shadow` (`+0.592 / +0.470`), `procedural` (`+0.505 / +0.526`; `+0.678/+0.722` on Plato), `orbiter` (`+0.510 / +0.502`; `+0.764` on rebinned Plato BGE).
- **Collapse across translations:** `anchor_score` (**`-0.019 / +0.064`**), `radial_velocity` (`+0.192 / +0.258`), `spiral_score` (`+0.196 / +0.204`), `satellite_score` (`+0.193 / +0.261`).
- **Dyads (`N = 2`):** Cross-translation Tier-1 winner agreement = `0.476/0.595` (Plato), `0.736/0.736` (Analects), `0.691/0.643` (Early Modern), vs. cross-backbone `0.643–0.881`.

---

## 5. Q5 — Authorship Regimes & Macro Geometry

| Regime / Cohort | `M` | med `T` | med `N` | MiniLM `K*` | `|λ2|` | `path` | `effR` | `anchor` | `orbiter` | `shadow` | `procedural` | BGE `K*` / `effR` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`authored_dialogue`** | 29 | 61 | 3 | **6.57** | **1.006** | **25.29** | 3.77 | 0.0131 | 0.811 | 0.606 | **0.153** | `2.37 / 1.92` |
| **`correspondence`** | 8 | 14 | 2 | 4.64 | 0.980 | 12.88 | **3.94** | 0.0146 | **0.896** | **0.698** | 0.066 | `1.80 / 1.73` |
| **`compiled_dialectic`** | 171 | 10 | 6 | 5.10 | **0.872** | 5.60 | 2.62 | 0.0198 | 0.734 | 0.530 | 0.068 | `2.21 / 1.67` |
| — `plato_dialogues` | 28 | 61 | 3 | 6.59 | 1.006 | 25.44 | 3.73 | 0.0127 | 0.810 | 0.605 | 0.155 | `2.38 / 1.92` |
| — `hume_dialogues` | 1 | 45 | 3 | 5.83 | 0.980 | 20.97 | 4.99 | 0.0258 | 0.829 | 0.631 | 0.104 | `1.91 / 1.86` |
| — `descartes_objections` | 7 | 13 | 2 | 4.67 | 0.976 | 11.81 | 3.92 | 0.0167 | 0.897 | 0.700 | 0.072 | `1.80 / 1.73` |
| — `leibniz_clarke` | 1 | 26 | 2 | 4.40 | 1.006 | 20.38 | 4.12 | 0.0002 | 0.893 | 0.680 | 0.021 | `1.80 / 1.77` |
| — `aquinas_summa` | 82 | 4 | 6 | **3.77** | **0.861** | 2.81 | 2.54 | **0.0360** | 0.836 | 0.530 | 0.050 | `1.90 / 1.62` |
| — `talmud_bavli` | 35 | 32 | 9 | **8.04** | 0.952 | 8.37 | 2.71 | 0.0000 | 0.678 | 0.596 | 0.078 | `2.40 / 1.59` |
| — `chinese_classics` | 54 | 16 | 4 | 5.20 | **0.838** | 8.03 | 2.70 | 0.0082 | 0.614 | 0.487 | 0.089 | `2.57 / 1.77` |

---

## 6. Q6 — Long-Trace `bridge_score` Applicability & Zero-Leak Audit

- **Zero-leak invariant:** **`0 / 2,288`** singleton-pole leaks across all 286 traces × 2 backbones × 4 modes.

| Cohort | `M` | MiniLM `Dense` | MiniLM `propA` | BGE `Dense` | BGE `propA` |
|---|---:|---:|---:|---:|---:|
| `ALL_PRIMARY` (includes $N=2,3$) | 208 | `70 (33.6%)` | `69 (33.2%)` | `66 (31.7%)` | `61 (29.3%)` |
| **`ALL_PRIMARY_N_GE_4`** | **159** | **`70 (44.0%)`** | **`69 (43.4%)`** | **`66 (41.5%)`** | **`61 (38.4%)`** |
| `talmud_bavli` ($N \ge 4$) | 35 | **`20 (57.1%)`** | **`20 (57.1%)`** | **`18 (51.4%)`** | `17 (48.6%)` |
| `aquinas_summa` ($N \ge 5$) | 82 | **`44 (53.7%)`** | `43 (52.4%)` | `34 (41.5%)` | `32 (39.0%)` |
| `plato_dialogues` ($N \ge 4$) | 13 | `2 (15.4%)` | `2 (15.4%)` | **`6 (46.1%)`** | **`6 (46.1%)`** |
| `chinese_classics` ($N \ge 4$) | 28 | `4 (14.3%)` | `4 (14.3%)` | `7 (25.0%)` | `5 (17.9%)` |
| `descartes_all_sets` ($N=7$) | 1 | `0 (0.0%)` | `0 (0.0%)` | `1 (100.0%)` | `1 (100.0%)` |

---

## 7. Q3 & Q7 — Uncensored Echo, Decay (`Lags 1..8`), & Talmud Generations

### 7.1 Full-Corpus LOTO Centered Echoes & Basin Regression (`Lags 1..5`)

| Cohort / Ablation | `M` | `n(L1)` | MiniLM `L1 fwd` | MiniLM `dRev (p)` | MiniLM `dCross (p)` | BGE `L1 fwd` | BGE `dRev (p)` | BGE `dCross (p)` | Basin `β` (mLM / BGE) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`ALL_PRIMARY`** | 208 | 6,424 | `+0.0523` | `-0.002 (0.145)` | **`+0.031 (0.000)`** | `+0.0530` | `-0.002 (0.220)` | **`+0.027 (0.000)`** | `-0.004 / -0.000` |
| **`LONG_T_GE_15`** | 98 | 4,375 | `+0.0439` | `+0.000 (0.910)` | **`+0.025 (0.000)`** | `+0.0448` | `+0.000 (0.750)` | **`+0.021 (0.000)`** | `-0.010 / -0.004` |
| `plato_dialogues` | 28 | 2,531 | `+0.0223` | `-0.000 (1.000)` | **`+0.021 (0.000)`** | `+0.0237` | `+0.000 (0.895)` | **`+0.018 (0.000)`** | `+0.002 / +0.029` |
| `aquinas_summa` | 82 | 1,848 | `+0.0664` | `-0.006 (0.165)` | **`+0.051 (0.000)`** | `+0.0663` | `-0.006 (0.100)` | **`+0.043 (0.000)`** | `-0.012 / -0.004` |
| `chinese_classics` | 54 | 795 | `+0.0723` | `-0.001 (0.755)` | **`+0.027 (0.000)`** | `+0.0734` | `-0.001 (0.870)` | **`+0.025 (0.000)`** | `+0.039 / +0.093*` |
| `talmud_bavli` (full) | 35 | 919 | `+0.0870` | `+0.001 (0.810)` | **`+0.065 (0.000)`** | `+0.0854` | `+0.000 (0.820)` | **`+0.050 (0.000)`** | `+0.036 / +0.009` |
| `talmud` (`historical_sage` only) | 34 | 443 | `+0.1008` | `+0.000 (1.000)` | **`+0.070 (0.000)`** | `+0.0969` | `-0.003 (0.490)` | **`+0.051 (0.000)`** | `+0.074 / +0.045` |
| `talmud` (`<b>` bold-core only) | 35 | 477 | `+0.0957` | `-0.009 (0.030)` | **`+0.076 (0.000)`** | `+0.0990` | `-0.009 (0.045)` | **`+0.071 (0.000)`** | `+0.050 / +0.023` |
| `descartes_objections` | 7 | 216 | `+0.0650` | `-0.009 (0.110)` | `-0.012 (0.605)` | `+0.0748` | `+0.001 (0.880)` | `-0.003 (0.910)` | `+0.112 / +0.026` |
| `hume_dialogues` (`M=1`) | 1 | 67 | `+0.0456` | `+0.004` | `+0.048` | `+0.0446` | `+0.004` | `+0.044` | `-0.065 / +0.016` |
| `leibniz_clarke` (`M=1`) | 1 | 48 | `+0.0469` | `+0.001` | `+0.058` | `+0.0465` | `+0.002` | `+0.051` | `+0.069 / -0.022` |

### 7.2 Uncensored Extended Decay (`Lags 1..8`, `LONG_T_GE_15`, `M=98`) & Cross-Generation Talmud

- **MiniLM (`L1..L8`):** `+0.044 → +0.031 → +0.024 → +0.024 → +0.021 → +0.020 → +0.021 → +0.022` (`exp λ = 0.116, R² = 0.721`; `dRev = 0.000..+0.002`).
- **BGE-base (`L1..L8`):** `+0.045 → +0.033 → +0.027 → +0.025 → +0.024 → +0.023 → +0.024 → +0.024` (`exp λ = 0.099, R² = 0.736`; `dRev = -0.002..+0.001`).
- **Fixed origin round `t = 16` (`n ≈ 100` utterances/lag, zero burn-in & zero right-censoring):**
  - MiniLM: `L1 +0.049 → L2 +0.034 → L3 +0.027 → L4 +0.023 → L6 +0.009 → L8 +0.014`
  - BGE-base: `L1 +0.053 → L2 +0.041 → L3 +0.023 → L4 +0.019 → L6 +0.015 → L8 +0.014`
- **Talmud cross-generation (`Tanna → Amora`, lags 1–3):** MiniLM `fwd = +0.0481` vs. `rev = +0.0512` (`diff = -0.0031`, `n=363/386`); BGE `fwd = +0.0515` vs. `rev = +0.0560` (`diff = -0.0046`), confirming redactional weaving creates a time-symmetric thematic web rather than a unidirectional real-time causal cascade.

---

## 8. Benchmark Implementation Map

- CLI entrypoint: [`scripts/run_philosophical_benchmark.py`](../scripts/run_philosophical_benchmark.py)
- Modular pipeline: [`scripts/benchmarks/philosophical/`](../scripts/benchmarks/philosophical/) (`io_utils.py`, `ingest_wave1.py`, `ingest_wave2.py`, `encode_corpus.py`, `analyze_corpus.py`)
- Unit tests: [`tests/test_philosophical_benchmark.py`](../tests/test_philosophical_benchmark.py)
