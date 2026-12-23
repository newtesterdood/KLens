# KLens Full-Corpus Multi-Backbone Calibration Report (984 Attempted / 975 Loaded / 4 Backbones)

**Date:** 2026-12-17  
**Scope:** All 4 ONNX int8 dense backbones (`minilm`, `bge_base`, `e5_base`, `gte_modernbert`) + shared DeBERTa-v3-xsmall NLI stance scorer across the entire 984-trace library.  
**Interactive Calibration (`klens ui`):** Open **`04 · Calibrate`** in the Unified Research Workbench to run multi-backbone calibration and inspect the inline **C4 Plate SVG** on any local transcript directory (see [**docs/REPLICATION_GUIDE.md**](REPLICATION_GUIDE.md)).  
**Batch Harness (CLI equivalent):** Run `PYTHONPATH=. python3 scripts/run_full_corpus_benchmark.py` (caches and JSON outputs default to gitignored `research/replication_data/full_corpus/`).  
**Verification:** All 6 core output JSON files verified via `python3 -m scripts.benchmarks.stage5_verify` with 0 NaNs/Infs, exact 984-trace inventory conservation, and exact 3-way exclusivity (`computed_active + not_applicable + sparse_zero == M`) across all 4,480 descriptor-cohort cells.

---

## Executive Verdict: What Held vs. What Broke at Full Scale

Scaling from the 25-trace sparse-participation pilot and 293-trace Suite A subset to the **entire deduplicated 975-trace library** (19,989 spoken cells, 19,334 unique texts, 77,992 unique NLI pairs) sharpens every architectural claim and exposes **four major scale reversals** that were invisible on 25 traces:

1. **Tier-1 (`7` descriptors) holds unanimously on `dense_vs_hybrid_auto` across all 4 backbones at matched leverage (`stance/dense = 0.266`), while Tier-2/3 remains sensitive:**
   - Pooled across all 975 traces (`gated`), `dense_vs_hybrid_auto` achieves **7/7 Tier-1 PASS on every backbone** (`mean_rho`: MiniLM `+0.890`, BGE `+0.883`, GTE `+0.878`, E5 `+0.872`) and `9–10/13` strict PASS overall (`+0.808` to `+0.818`).
   - Separating **Not Applicable from Zero** reveals that `bridge_score` is highly consistent when applicable (`+0.868` to `+0.893` on `dense_vs_hybrid_auto`), but was **structurally Not Applicable on 85.2%–99.2% of raw traces** (and 100% of `negotiation` & `mallm_llm`) under the pre-hardening raw cosine-0.65 clusterer. It also caught a concrete singleton-pole leakage bug in `src/klens/geometry.py`, which emitted non-zero `bridge_score` values on **584/975** MiniLM traces even when `bridge_applicable == False` (fixed post-benchmark; see Section 8).
2. **Scale Reversal #1 — Static corpus `w_st` breaks proposition-rewording invariance (`hybrid_propA_vs_propB`) on `seantw_human` (`N=4`) and `mallm_llm` (`N=3`), pulling pooled PASS from `7/13` down to `3–4/13`:**
   - On `institutional_human` (`10–11/13`, MiniLM T1 `7/7`, `+0.884`) and `negotiation` (`7–9/13`, T1 `7/7`, `+0.842–+0.886`), proposition invariance still holds strongly.
   - On `seantw_human` (673 traces, 69% of corpus), Tier-1 drops to **`3/7`** (`3–4/13` overall, `+0.589–+0.603`) because (a) corpus-level `w_st` calibrated to `hybrid_auto` (`std=0.262`) under-normalizes explicit `propA`/`propB` stance variance (`std=0.453`, inflating actual leverage to `~0.41`), (b) DeBERTa NLI negation is asymmetric (`corr(propA, propB) = -0.414`, not `-1.0`), and (c) `N=4` (and `N=3` on `mallm_llm`) sharply quantizes Spearman $\rho$.
   - **Resolved post-benchmark:** Switching to per-trace adaptive RMS scaling (`target_stance_ratio=0.266`, `stance_std_floor=0.05`, `max_stance_scale=2.5`) rescues pooled `hybrid_propA_vs_propB` back to **Tier-1 `7/7` PASS** on the canonical shipped code (`8/13 +0.749` on MiniLM, `8/13 +0.743` on BGE; pre-hardening geometry ablation was `8/13 +0.761` / `9/13 +0.756` before centered-delta `bridge_score` expanded BGE applicability 4.4×; see Section 8).
3. **Scale Reversal #2 — Pure dense cross-backbone agreement (`minilm vs bge_base`) drops to `4/13` (`4/7` Tier-1, `+0.540` raw / `+0.583` LOTO) pooled across 975 traces:**
   - `procedural_score (+0.965)`, `effective_rank (+0.736)`, `orbiter_score (+0.707)`, and `anchor_score (+0.677)` pass raw; `shadow_score (+0.666)`, `spiral_score (+0.641)`, and `radial_velocity (+0.635)` miss the 80% $\rho \ge 0.5$ threshold on pure dense embeddings (dragged by `N=3` `mallm_llm` at `+0.46–+0.48`).
   - Sharing the static-weight `hybrid_propA_matched_lev` stance column lifted cross-backbone Tier-1 to `7/7 (+0.781)` while keeping Tier-2/3 at `0/6 (+0.450)` — **however**, our post-hardening sensitivity sweep (Section 8.2) proved that `7/7` cross-backbone jump came from the `~0.41–0.45` static-weight overshoot on `seantw_human`. At calibrated per-trace RMS `r = 0.266`, cross-backbone `minilm vs bge_base` holds **`4/7` Tier-1 (`+0.736`)** (`6/7` on `negotiation`), reaching `7/7 (+0.783)` only at `r = 0.45` where `pA vs pB` collapses to `2–3/13`.
   - LOTO global cone-centering beats both raw and per-trace centering on cross-backbone agreement (`+0.583` vs `+0.540` / `+0.540`) and rescues raw-cone `bridge_score` applicability (`e5_base`: `0.8% -> 22.9%`; `minilm vs bge_base` bridge $\rho$: `+0.128 -> +0.454`).
4. **Scale Reversal #3 — At matched leverage across all 975 traces, `bge_base` no longer outperforms `minilm` overall:**
   - `bge_base` retains its edge on `negotiation` (`+0.844` vs `+0.828` on `D vs H_auto`; `+0.777` vs `+0.747` on `pA vs pB`), but `minilm` edges `bge_base` on `institutional_human`, `seantw_human`, and pooled (`+0.818` vs `+0.810` and `+0.613` vs `+0.607`), while running **5.28× faster** (`125.3s` vs `661.8s`), using **4.8× less memory/storage** (`23 MB` vs `110 MB`), and collapsing factions nearly **2× less often** (`25.2%` vs `39.9%`).
5. **Scale Reversal #4 & Silence Policy — `trueAB_070` offers zero net gain over `gated`, and Suite A confirms sharp human vs. LLM structural divergence with textbook Simpson's paradox:**
   - `gated` matches or beats `trueAB_070` on `hybrid_propA_vs_propB` across every major cohort (`trueAB_070` gains `+0.004–+0.010` on `D vs H_auto` in high-silence cohorts but loses `-0.007–-0.025` on `pA vs pB`).
   - Across all **673** `seantw_human` traces (100% same-motion donors across 107 motions), LOTO-centered innovation echo shows **zero time asymmetry** (`fwd - rev = -0.0011 to -0.0018`, `p = 0.06–0.25`) and **zero excess over same-motion independent human sessions** (`fwd - cross_placebo = +0.0010 to +0.0015`, `p = 0.24–0.43`). Controlled `basin_pull` $\beta$ is **null on 3/4 backbones** (`minilm +0.026 p=0.108`, `bge +0.015 p=0.312`, `gte +0.023 p=0.140`; only `e5 +0.054 p=0.000`).
   - Conversely, `negotiation` (`N=79`, 100% same-agenda donors) exhibits robust positive `fwd - rev` (`+0.011 to +0.012`, `p=0.000`), massive `fwd - cross_placebo` (`+0.056 to +0.064`, `p=0.000`), and rock-solid `basin_pull` $\beta$ (`+0.149 to +0.193`, `p=0.000`) across **all 4 backbones and all 3 centering modes**, though its post-silence echo dies to null by lag 2.

---

## 1. Full Corpus Inventory, Deduplication & Proposition Audit

Every trace across all 5 library sources was attempted (**984 attempted**). Exactly **9** overlapping/superseded files in `samples/` were deduplicated with explicit provenance, yielding **975 unique traces for Suite B** (19,989 spoken cells; 19,334 unique non-empty cell texts) and **974 traces for Suite A** (1 synthetic trace with $T=3 < 4$ explicitly excluded from causal lag/OLS analysis). **Zero silent exclusions.**

### 1.1 Accounting by Source

| Source | Attempted | Loaded (Suite B) | Loaded (Suite A) | Deduplicated / Excluded (Corpus) | Excluded (Suite A Only) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `seantw_cache` | 673 | 673 | 673 | 0 | 0 |
| `mallm_cache` | 200 | 200 | 200 | 0 | 0 |
| `negotiation_cache` | 78 | 78 | 78 | 0 | 0 |
| `werewolf_cache` | 4 | 4 | 4 | 0 | 0 |
| `samples_dir` | 29 | 20 | 19 | 9 | 1 |
| **TOTAL** | **984** | **975** | **974** | **9** | **1** |

### 1.2 Partition by Cohort

| Cohort | Suite B `M` | Suite A `M` | Rounds `T` (min/med/max) | Speakers `N` (min/med/max) | Spoken Cells (Unique) | Unique Topics | Mean Silence | Traces >10% Silence |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `institutional_human` | 16 | 16 | 4 / 5 / 10 | 3 / 10.5 / 25 | 630 (630) | 16 | 31.7% | 13 |
| `negotiation` | 79 | 79 | 5 / 8 / 10 | 6 / 6.0 / 7 | 2,049 (1,786) | 1 | 49.0% | 79 |
| `seantw_human` | 673 | 673 | 5 / 5 / 5 | 4 / 4.0 / 4 | 12,869 (12,531) | 107 | 4.4% | 89 |
| `mallm_llm` | 200 | 200 | 7 / 7 / 7 | 3 / 3.0 / 3 | 4,200 (4,165) | 198 | 0.0% | 0 |
| `werewolf` | 4 | 4 | 4 / 7 / 7 | 5 / 6.0 / 6 | 113 (113) | 1 | 19.9% | 4 |
| `synthetic_samples` | 3 | 2 | 3 / 4 / 4 | 6 / 8.0 / 24 | 128 (109) | 3 | 0.0% | 0 |
| **POOLED ALL** | **975** | **974** | — | — | **19,989 (19,334)** | **326** | — | **185** |

### 1.3 Complete Audit Table of Excluded / Deduplicated Traces (Zero Silent Exclusions)

| File / Trace ID | Source | Category | Canonical Target | Exact Reason |
| :--- | :--- | :--- | :--- | :--- |
| `debate_bush_clinton_perot_1992.json` | `samples_dir` | `superseded_excerpt` | `inst::debate_bush_clinton_perot_1992_full` | Shorter 5-round reconstructed excerpt (22 turns) of the Oct 11, 1992 St. Louis Presidential Debate superseded by verbatim 10-round debate_bush_clinton_perot_1992_full.json (137 turns). |
| `debate_kennedy_nixon_1960.json` | `samples_dir` | `superseded_excerpt` | `inst::debate_kennedy_nixon_1960_full` | Shorter 5-round reconstructed excerpt (24 turns) of the Sept 26, 1960 First Kennedy-Nixon Debate superseded by verbatim 8-round debate_kennedy_nixon_1960_full.json (63 turns). |
| `real_llm_debate_bee_sting.json` | `samples_dir` | `exact_cache_duplicate` | `mallm::reasoning_expert_debate_majority_consensus_063_de4c8cce` | Exact duplicate (35/35 unique turns matched) of cached MALLM trace mallm::reasoning_expert_debate_majority_consensus_063_de4c8cce. |
| `real_llm_debate_bitcoin.json` | `samples_dir` | `exact_cache_duplicate` | `mallm::reasoning_expert_debate_majority_consensus_080_7bd5513f` | Exact duplicate (35/35 unique turns matched) of cached MALLM trace mallm::reasoning_expert_debate_majority_consensus_080_7bd5513f. |
| `real_llm_debate_boolean_logic.json` | `samples_dir` | `exact_cache_duplicate` | `mallm::reasoning_expert_debate_majority_consensus_092_f3df3db6` | Exact duplicate (34/34 unique turns matched) of cached MALLM trace mallm::reasoning_expert_debate_majority_consensus_092_f3df3db6. |
| `real_llm_debate_des_moines.json` | `samples_dir` | `exact_cache_duplicate` | `mallm::reasoning_expert_debate_majority_consensus_000_5bae7659` | Exact duplicate (35/35 unique turns matched) of cached MALLM trace mallm::reasoning_expert_debate_majority_consensus_000_5bae7659. |
| `real_llm_negotiation_targeted_adv.json` | `samples_dir` | `exact_cache_duplicate` | `neg::gpt4o_mini_targeted_adv_08` | Exact duplicate (25/25 unique turns matched; source_path=games_descriptions/base/output/gpt4o_mini/targeted_adv/row2/history13_37_53.json) of cached negotiation trace neg::gpt4o_mini_targeted_adv_08. |
| `real_llm_werewolf_gpt5_vs_gemini.json` | `samples_dir` | `exact_cache_duplicate` | `ww::Game_35` | Exact duplicate (33/33 unique turns matched) of cached Werewolf trace ww::Game_35. |
| `real_llm_werewolf_wolves_win.json` | `samples_dir` | `exact_cache_duplicate` | `ww::Game_203` | Exact duplicate (29/29 unique turns matched) of cached Werewolf trace ww::Game_203. |
| `swarm_deliberation_24agents.jsonl` | `samples_dir` | `suite_a_excluded_short_trace` | `synth::swarm_deliberation_24agents` | Loaded cleanly in Suite B (T=3, N=24), but excluded from Suite A causal lag/OLS benchmark because T=3 < 4 minimum rounds. |

### 1.4 Proposition Pairs & Full-Corpus DeBERTa NLI Polarity Diagnostics

| Cohort | Mean `corr(sA, sB)` | Median `corr(sA, sB)` | Frac Negative Corr | Mean `std(auto)` | Mean `std(propA)` | Mean `std(propB)` | Mean `|sA - sB|` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `institutional_human` | +0.2620 | +0.3257 | 25.0% | 0.2114 | 0.2968 | 0.2606 | 0.2724 |
| `negotiation` | -0.0279 | -0.0301 | 54.4% | 0.2605 | 0.0343 | 0.3237 | 0.4629 |
| `seantw_human` | -0.4143 | -0.4742 | 88.7% | 0.2906 | 0.4533 | 0.4539 | 0.8290 |
| `mallm_llm` | +0.4279 | +0.5186 | 15.0% | 0.1697 | 0.3225 | 0.2013 | 0.2223 |
| `werewolf` | +0.2742 | +0.3056 | 25.0% | 0.1556 | 0.2264 | 0.2977 | 0.5982 |
| `synthetic_samples` | -0.2691 | -0.2713 | 100.0% | 0.3412 | 0.3822 | 0.3990 | 0.5705 |

---

## 2. Backbone Speed, Footprint & Matched-Leverage Calibration

### 2.1 Dense Encoding Throughput & Model Footprint (All 975 Traces / 19,334 Unique Texts)

| Backbone | Dim | Pool / Pad / Prefix | ONNX Size | Load Time | Total Encode Time | Relative Speed | Overall `texts/s` | `inst` `t/s` | `neg` `t/s` | `seantw` `t/s` | `mallm` `t/s` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `minilm` | 384 | `mean` / `0` / `none` | 23.0 MB | 1.43s | **125.2s** | **1.00×** | 154.4 | 107.8 | 414.6 | 206.7 | 79.7 |
| `bge_base` | 768 | `cls` / `0` / `none` | 110.1 MB | 1.52s | **661.8s** | **5.28×** | 29.2 | 17.4 | 55.0 | 38.8 | 16.1 |
| `e5_base` | 768 | `mean` / `0` / `passage: ` | 110.1 MB | 2.00s | **689.8s** | **5.51×** | 28.0 | 15.8 | 49.9 | 37.3 | 15.6 |
| `gte_modernbert` | 768 | `cls` / `50283` / `none` | 150.2 MB | 5.00s | **1057.6s** | **8.44×** | 18.3 | 9.9 | 33.0 | 25.2 | 9.9 |

### 2.2 Corpus-Level Matched-Leverage Calibration (`target stance/dense = 0.266`) & Per-Cohort Drift

| Backbone | Corpus `dense_rms` | Calibrated `w_st` | Corpus Ratio | `inst` Ratio (`dRMS`) | `neg` Ratio (`dRMS`) | `seantw` Ratio (`dRMS`) | `mallm` Ratio (`dRMS`) | `ww` Ratio (`dRMS`) | `synth` Ratio (`dRMS`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `minilm` | 0.6182 | **0.6284** | 0.2660 | 0.173 (0.770) | 0.349 (0.469) | 0.263 (0.694) | 0.261 (0.408) | 0.152 (0.642) | 0.267 (0.802) |
| `bge_base` | 0.4812 | **0.4891** | 0.2660 | 0.185 (0.560) | 0.328 (0.389) | 0.264 (0.539) | 0.262 (0.317) | 0.182 (0.418) | 0.269 (0.620) |
| `e5_base` | 0.3712 | **0.3773** | 0.2660 | 0.189 (0.422) | 0.387 (0.254) | 0.266 (0.413) | 0.234 (0.273) | 0.166 (0.354) | 0.285 (0.452) |
| `gte_modernbert` | 0.4629 | **0.4706** | 0.2660 | 0.184 (0.540) | 0.323 (0.380) | 0.270 (0.507) | 0.236 (0.338) | 0.162 (0.452) | 0.279 (0.575) |

---

## 3. Suite B: Descriptor Consistency, Silence Policy (`gated` vs `trueAB_070`) & "Not Applicable Is Not Zero"

### Dense vs. `hybrid_auto` (Matched Leverage `0.266`)

| Cohort (`M`) | Backbone | `gated` PASS /13 (`mean_rho`) | `gated` Tier-1 /7 (`rho`) | `gated` Tier-2/3 /6 (`rho`) | `trueAB_070` PASS /13 (`mean_rho`) | `trueAB_070` Tier-1 /7 (`rho`) | `Δ rho` (`trueAB - gated`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `institutional_human` (16) | `minilm` | 12/13 (+0.898) | **7/7** (+0.945) | 5/6 (+0.843) | 12/13 (+0.900) | 7/7 (+0.956) | +0.002 |
|  | `bge_base` | 12/13 (+0.873) | **7/7** (+0.915) | 5/6 (+0.823) | 13/13 (+0.883) | 7/7 (+0.917) | +0.010 |
|  | `e5_base` | 8/13 (+0.791) | **5/7** (+0.817) | 3/6 (+0.754) | 9/13 (+0.797) | 5/7 (+0.828) | +0.007 |
|  | `gte_modernbert` | 11/13 (+0.826) | **7/7** (+0.864) | 4/6 (+0.780) | 12/13 (+0.834) | 7/7 (+0.881) | +0.008 |
| `negotiation` (79) | `minilm` | 10/13 (+0.828) | **7/7** (+0.923) | 3/6 (+0.694) | 10/13 (+0.837) | 7/7 (+0.921) | +0.009 |
|  | `bge_base` | 10/13 (+0.844) | **7/7** (+0.926) | 3/6 (+0.730) | 9/13 (+0.849) | 7/7 (+0.932) | +0.005 |
|  | `e5_base` | 9/13 (+0.817) | **7/7** (+0.900) | 2/6 (+0.700) | 8/13 (+0.821) | 7/7 (+0.906) | +0.004 |
|  | `gte_modernbert` | 10/13 (+0.828) | **7/7** (+0.922) | 3/6 (+0.697) | 11/13 (+0.838) | 7/7 (+0.927) | +0.010 |
| `seantw_human` (673) | `minilm` | 10/13 (+0.825) | **7/7** (+0.905) | 3/6 (+0.733) | 9/13 (+0.823) | 7/7 (+0.905) | -0.003 |
|  | `bge_base` | 10/13 (+0.815) | **7/7** (+0.891) | 3/6 (+0.725) | 10/13 (+0.813) | 7/7 (+0.891) | -0.002 |
|  | `e5_base` | 7/13 (+0.809) | **5/7** (+0.882) | 2/6 (+0.724) | 7/13 (+0.806) | 5/7 (+0.883) | -0.003 |
|  | `gte_modernbert` | 8/13 (+0.812) | **6/7** (+0.888) | 2/6 (+0.725) | 7/13 (+0.808) | 5/7 (+0.888) | -0.005 |
| `mallm_llm` (200) | `minilm` | 11/13 (+0.774) | **7/7** (+0.825) | 4/6 (+0.703) | 11/13 (+0.774) | 7/7 (+0.825) | +0.000 |
|  | `bge_base` | 10/13 (+0.777) | **7/7** (+0.834) | 3/6 (+0.699) | 10/13 (+0.777) | 7/7 (+0.834) | +0.000 |
|  | `e5_base` | 11/13 (+0.789) | **7/7** (+0.832) | 4/6 (+0.730) | 11/13 (+0.789) | 7/7 (+0.832) | +0.000 |
|  | `gte_modernbert` | 11/13 (+0.791) | **7/7** (+0.830) | 4/6 (+0.736) | 11/13 (+0.791) | 7/7 (+0.830) | +0.000 |
| `werewolf` (4) | `minilm` | 9/13 (+0.877) | **5/7** (+0.905) | 4/6 (+0.843) | 8/13 (+0.895) | 4/7 (+0.921) | +0.018 |
|  | `bge_base` | 8/13 (+0.880) | **4/7** (+0.930) | 4/6 (+0.810) | 8/13 (+0.829) | 6/7 (+0.911) | -0.051 |
|  | `e5_base` | 7/13 (+0.890) | **5/7** (+0.926) | 2/6 (+0.840) | 5/13 (+0.898) | 4/7 (+0.936) | +0.008 |
|  | `gte_modernbert` | 9/13 (+0.889) | **6/7** (+0.945) | 3/6 (+0.811) | 10/13 (+0.924) | 6/7 (+0.941) | +0.035 |
| `synthetic_samples` (3) | `minilm` | 8/13 (+0.819) | **7/7** (+0.918) | 1/6 (+0.702) | 8/13 (+0.819) | 7/7 (+0.918) | +0.000 |
|  | `bge_base` | 6/13 (+0.718) | **6/7** (+0.888) | 0/6 (+0.479) | 6/13 (+0.718) | 6/7 (+0.888) | +0.000 |
|  | `e5_base` | 7/13 (+0.821) | **5/7** (+0.905) | 2/6 (+0.703) | 7/13 (+0.821) | 5/7 (+0.905) | +0.000 |
|  | `gte_modernbert` | 6/13 (+0.777) | **4/7** (+0.876) | 2/6 (+0.662) | 6/13 (+0.777) | 4/7 (+0.876) | +0.000 |
| `pooled_all_975` (975) | `minilm` | 10/13 (+0.818) | **7/7** (+0.890) | 3/6 (+0.733) | 10/13 (+0.817) | 7/7 (+0.890) | -0.001 |
|  | `bge_base` | 10/13 (+0.810) | **7/7** (+0.883) | 3/6 (+0.726) | 10/13 (+0.809) | 7/7 (+0.883) | -0.001 |
|  | `e5_base` | 9/13 (+0.808) | **7/7** (+0.872) | 2/6 (+0.733) | 9/13 (+0.806) | 7/7 (+0.873) | -0.002 |
|  | `gte_modernbert` | 9/13 (+0.811) | **7/7** (+0.878) | 2/6 (+0.732) | 9/13 (+0.808) | 7/7 (+0.879) | -0.002 |

### `hybrid_propA` vs. `hybrid_propB` (Opposing Propositions, Static Corpus `w_st`)

| Cohort (`M`) | Backbone | `gated` PASS /13 (`mean_rho`) | `gated` Tier-1 /7 (`rho`) | `gated` Tier-2/3 /6 (`rho`) | `trueAB_070` PASS /13 (`mean_rho`) | `trueAB_070` Tier-1 /7 (`rho`) | `Δ rho` (`trueAB - gated`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `institutional_human` (16) | `minilm` | 10/13 (+0.765) | **7/7** (+0.884) | 3/6 (+0.626) | 8/13 (+0.757) | 7/7 (+0.881) | -0.008 |
|  | `bge_base` | 11/13 (+0.753) | **6/7** (+0.814) | 5/6 (+0.682) | 10/13 (+0.744) | 6/7 (+0.823) | -0.009 |
|  | `e5_base` | 7/13 (+0.700) | **5/7** (+0.761) | 2/6 (+0.614) | 9/13 (+0.702) | 7/7 (+0.777) | +0.002 |
|  | `gte_modernbert` | 7/13 (+0.708) | **6/7** (+0.787) | 1/6 (+0.615) | 8/13 (+0.709) | 7/7 (+0.815) | +0.002 |
| `negotiation` (79) | `minilm` | 8/13 (+0.747) | **7/7** (+0.851) | 1/6 (+0.601) | 7/13 (+0.738) | 7/7 (+0.849) | -0.009 |
|  | `bge_base` | 8/13 (+0.777) | **7/7** (+0.886) | 1/6 (+0.625) | 8/13 (+0.764) | 7/7 (+0.882) | -0.013 |
|  | `e5_base` | 7/13 (+0.732) | **7/7** (+0.842) | 0/6 (+0.577) | 7/13 (+0.725) | 7/7 (+0.842) | -0.007 |
|  | `gte_modernbert` | 9/13 (+0.796) | **7/7** (+0.881) | 2/6 (+0.677) | 9/13 (+0.771) | 7/7 (+0.874) | -0.025 |
| `seantw_human` (673) | `minilm` | 4/13 (+0.603) | **3/7** (+0.737) | 1/6 (+0.447) | 4/13 (+0.600) | 3/7 (+0.738) | -0.003 |
|  | `bge_base` | 3/13 (+0.599) | **3/7** (+0.730) | 0/6 (+0.447) | 3/13 (+0.596) | 3/7 (+0.732) | -0.003 |
|  | `e5_base` | 4/13 (+0.602) | **3/7** (+0.716) | 1/6 (+0.470) | 4/13 (+0.599) | 3/7 (+0.714) | -0.004 |
|  | `gte_modernbert` | 4/13 (+0.589) | **3/7** (+0.715) | 1/6 (+0.442) | 4/13 (+0.587) | 3/7 (+0.717) | -0.002 |
| `mallm_llm` (200) | `minilm` | 5/13 (+0.584) | **4/7** (+0.664) | 1/6 (+0.472) | 5/13 (+0.584) | 4/7 (+0.664) | +0.000 |
|  | `bge_base` | 5/13 (+0.560) | **4/7** (+0.629) | 1/6 (+0.463) | 5/13 (+0.560) | 4/7 (+0.629) | +0.000 |
|  | `e5_base` | 7/13 (+0.568) | **6/7** (+0.657) | 1/6 (+0.443) | 7/13 (+0.568) | 6/7 (+0.657) | +0.000 |
|  | `gte_modernbert` | 5/13 (+0.564) | **5/7** (+0.636) | 0/6 (+0.462) | 5/13 (+0.564) | 5/7 (+0.636) | +0.000 |
| `werewolf` (4) | `minilm` | 4/13 (+0.713) | **3/7** (+0.802) | 1/6 (+0.587) | 4/13 (+0.730) | 3/7 (+0.829) | +0.018 |
|  | `bge_base` | 5/13 (+0.753) | **5/7** (+0.862) | 0/6 (+0.600) | 6/13 (+0.757) | 5/7 (+0.862) | +0.004 |
|  | `e5_base` | 3/13 (+0.655) | **3/7** (+0.787) | 0/6 (+0.470) | 3/13 (+0.714) | 3/7 (+0.808) | +0.059 |
|  | `gte_modernbert` | 6/13 (+0.714) | **6/7** (+0.830) | 0/6 (+0.553) | 3/13 (+0.669) | 3/7 (+0.777) | -0.045 |
| `synthetic_samples` (3) | `minilm` | 5/13 (+0.625) | **3/7** (+0.808) | 2/6 (+0.411) | 5/13 (+0.625) | 3/7 (+0.808) | +0.000 |
|  | `bge_base` | 4/13 (+0.550) | **3/7** (+0.759) | 1/6 (+0.257) | 4/13 (+0.550) | 3/7 (+0.759) | +0.000 |
|  | `e5_base` | 5/13 (+0.612) | **5/7** (+0.781) | 0/6 (+0.374) | 5/13 (+0.612) | 5/7 (+0.781) | +0.000 |
|  | `gte_modernbert` | 4/13 (+0.596) | **3/7** (+0.711) | 1/6 (+0.462) | 4/13 (+0.596) | 3/7 (+0.711) | +0.000 |
| `pooled_all_975` (975) | `minilm` | 3/13 (+0.613) | **3/7** (+0.734) | 0/6 (+0.472) | 3/13 (+0.610) | 3/7 (+0.734) | -0.003 |
|  | `bge_base` | 3/13 (+0.607) | **3/7** (+0.723) | 0/6 (+0.471) | 3/13 (+0.604) | 3/7 (+0.725) | -0.003 |
|  | `e5_base` | 4/13 (+0.611) | **3/7** (+0.715) | 1/6 (+0.490) | 4/13 (+0.608) | 3/7 (+0.714) | -0.003 |
|  | `gte_modernbert` | 4/13 (+0.602) | **3/7** (+0.714) | 1/6 (+0.472) | 4/13 (+0.599) | 3/7 (+0.714) | -0.003 |

### 3.2 All 14 Descriptors (Pooled 975, `gated`): Three Mutually Exclusive Applicability Counts & Strict vs. Legacy Verdicts

#### `dense_vs_hybrid_auto` — Pooled All 975 (`gated`)

| Tier | Descriptor | Backbone | Strict Verdict (Legacy) | `Comp` / `N/A` / `Sp0` | `mean_rho` (`med`) | `rho>=0.5` (`%Comp` / `%All`) | `Top%` | `Sign%` | Primary `N/A` Reason |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| T1 | `procedural_score` | `minilm` | **PASS** (PASS) | 975 / 0 / 0 | +0.981 (+1.000) | 99.8% / 99.8% | 98.5% | — | — |
|  |  | `bge_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.990 (+1.000) | 99.9% / 99.9% | 99.4% | — | — |
|  |  | `e5_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.993 (+1.000) | 99.9% / 99.9% | 99.7% | — | — |
|  |  | `gte_modernbert` | **PASS** (PASS) | 975 / 0 / 0 | +0.989 (+1.000) | 99.9% / 99.9% | 99.1% | — | — |
| T1 | `effective_rank` | `minilm` | **PASS** (PASS) | 975 / 0 / 0 | +0.937 (+1.000) | 98.7% / 98.7% | 93.2% | — | — |
|  |  | `bge_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.932 (+1.000) | 98.3% / 98.3% | 92.2% | — | — |
|  |  | `e5_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.926 (+1.000) | 97.2% / 97.2% | 90.8% | — | — |
|  |  | `gte_modernbert` | **PASS** (PASS) | 975 / 0 / 0 | +0.927 (+1.000) | 98.2% / 98.2% | 90.7% | — | — |
| T1 | `anchor_score` | `minilm` | **PASS** (PASS) | 955 / 0 / 20 | +0.904 (+1.000) | 95.5% / 93.5% | 91.1% | — | — |
|  |  | `bge_base` | **PASS** (PASS) | 955 / 0 / 20 | +0.906 (+1.000) | 95.9% / 94.0% | 91.9% | — | — |
|  |  | `e5_base` | **PASS** (PASS) | 955 / 0 / 20 | +0.907 (+1.000) | 96.2% / 94.3% | 93.1% | — | — |
|  |  | `gte_modernbert` | **PASS** (PASS) | 955 / 0 / 20 | +0.888 (+1.000) | 94.5% / 92.6% | 90.8% | — | — |
| T1 | `shadow_score` | `minilm` | **PASS** (PASS) | 975 / 0 / 0 | +0.884 (+1.000) | 95.2% / 95.2% | 85.6% | — | — |
|  |  | `bge_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.884 (+1.000) | 94.9% / 94.9% | 84.8% | — | — |
|  |  | `e5_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.875 (+1.000) | 94.0% / 94.0% | 83.9% | — | — |
|  |  | `gte_modernbert` | **PASS** (PASS) | 975 / 0 / 0 | +0.885 (+1.000) | 94.8% / 94.8% | 85.1% | — | — |
| T1 | `spiral_score` | `minilm` | **PASS** (PASS) | 975 / 0 / 0 | +0.818 (+0.995) | 89.6% / 89.6% | 71.6% | 84.5% | — |
|  |  | `bge_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.793 (+0.886) | 87.2% / 87.2% | 67.8% | 85.9% | — |
|  |  | `e5_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.766 (+0.800) | 85.3% / 85.3% | 68.9% | 81.8% | — |
|  |  | `gte_modernbert` | **PASS** (PASS) | 975 / 0 / 0 | +0.791 (+0.918) | 87.4% / 87.4% | 68.6% | 83.0% | — |
| T1 | `radial_velocity` | `minilm` | **PASS** (PASS) | 975 / 0 / 0 | +0.821 (+1.000) | 89.1% / 89.1% | 70.0% | 84.7% | — |
|  |  | `bge_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.789 (+0.886) | 86.8% / 86.8% | 67.2% | 85.2% | — |
|  |  | `e5_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.769 (+0.829) | 85.5% / 85.5% | 69.7% | 81.4% | — |
|  |  | `gte_modernbert` | **PASS** (PASS) | 975 / 0 / 0 | +0.793 (+0.929) | 86.7% / 86.7% | 69.0% | 82.7% | — |
| T1 | `orbiter_score` | `minilm` | **PASS** (PASS) | 975 / 0 / 0 | +0.887 (+1.000) | 94.9% / 94.9% | 84.7% | — | — |
|  |  | `bge_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.883 (+1.000) | 95.1% / 95.1% | 84.9% | — | — |
|  |  | `e5_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.869 (+1.000) | 93.8% / 93.8% | 82.4% | — | — |
|  |  | `gte_modernbert` | **PASS** (PASS) | 975 / 0 / 0 | +0.876 (+1.000) | 95.2% / 95.2% | 85.3% | — | — |
| T2/3 | `bridge_score` | `minilm` | **PASS** (FAIL) | 125 / 850 / 0 | +0.877 (+1.000) | 93.6% / 12.0% | 88.0% | — | `lt2_multi_member_factions` (527) |
|  |  | `bge_base` | **PASS** (FAIL) | 63 / 912 / 0 | +0.868 (+1.000) | 93.7% / 6.0% | 82.5% | — | `lt2_multi_member_factions` (488) |
|  |  | `e5_base` | **PASS** (SPARSE) | 3 / 972 / 0 | +1.000 (+1.000) | 100.0% / 0.3% | 100.0% | — | `faction_collapse_all_in_one` (694) |
|  |  | `gte_modernbert` | **PASS** (FAIL) | 85 / 890 / 0 | +0.893 (+1.000) | 95.3% / 8.3% | 89.4% | — | `lt2_multi_member_factions` (373) |
| T2/3 | `vortex_score` | `minilm` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.485 (+0.600) | 60.5% / 60.5% | 57.7% | — | — |
|  |  | `bge_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.448 (+0.500) | 57.4% / 57.4% | 54.9% | — | — |
|  |  | `e5_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.463 (+0.600) | 57.9% / 57.9% | 57.3% | — | — |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.454 (+0.600) | 57.9% / 57.9% | 55.5% | — | — |
| T2/3 | `satellite_score` | `minilm` | **FAIL** (FAIL) | 847 / 0 / 128 | +0.718 (+1.000) | 77.6% / 67.4% | 74.3% | — | — |
|  |  | `bge_base` | **PASS** (FAIL) | 861 / 0 / 114 | +0.741 (+0.949) | 80.6% / 71.2% | 76.3% | — | — |
|  |  | `e5_base` | **FAIL** (FAIL) | 830 / 0 / 145 | +0.708 (+0.866) | 77.3% / 65.8% | 71.8% | — | — |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 875 / 0 / 100 | +0.717 (+0.949) | 78.6% / 70.6% | 74.7% | — | — |
| T2/3 | `reframer_score` | `minilm` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.683 (+0.864) | 76.3% / 76.3% | 70.5% | — | — |
|  |  | `bge_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.678 (+0.829) | 76.4% / 76.4% | 71.8% | — | — |
|  |  | `e5_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.663 (+0.800) | 74.7% / 74.7% | 70.6% | — | — |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.716 (+1.000) | 78.6% / 78.6% | 72.0% | — | — |
| T2/3 | `wedge_score` | `minilm` | **PASS** (FAIL) | 871 / 75 / 29 | +0.775 (+1.000) | 82.5% / 73.7% | 77.7% | — | `max_delta_k_star_le_0.05` (48) |
|  |  | `bge_base` | **FAIL** (FAIL) | 712 / 162 / 101 | +0.752 (+1.000) | 79.2% / 57.9% | 74.0% | — | `max_delta_k_star_le_0.05` (129) |
|  |  | `e5_base` | **FAIL** (FAIL) | 509 / 358 / 108 | +0.710 (+1.000) | 74.3% / 38.8% | 69.9% | — | `max_delta_k_star_le_0.05` (302) |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 706 / 164 / 105 | +0.749 (+1.000) | 79.8% / 57.7% | 74.8% | — | `max_delta_k_star_le_0.05` (105) |
| T2/3 | `pendulum_score` | `minilm` | **PASS** (PASS) | 942 / 2 / 31 | +0.861 (+1.000) | 91.7% / 88.6% | 85.8% | — | `no_consecutive_spoken_transitions` (2) |
|  |  | `bge_base` | **PASS** (PASS) | 932 / 2 / 41 | +0.867 (+1.000) | 92.8% / 88.7% | 85.5% | — | `no_consecutive_spoken_transitions` (2) |
|  |  | `e5_base` | **PASS** (PASS) | 931 / 2 / 42 | +0.852 (+1.000) | 91.3% / 87.2% | 84.8% | — | `no_consecutive_spoken_transitions` (2) |
|  |  | `gte_modernbert` | **PASS** (PASS) | 933 / 2 / 40 | +0.861 (+1.000) | 92.5% / 88.5% | 86.2% | — | `no_consecutive_spoken_transitions` (2) |
| GP | `goalpost_score` | `minilm` | **SPARSE** (SPARSE) | 114 / 1 / 860 | +0.655 (+1.000) | 66.7% / 7.8% | 66.7% | — | `zero_approach_opportunities` (1) |
|  |  | `bge_base` | **SPARSE** (SPARSE) | 39 / 1 / 935 | +0.474 (+0.000) | 48.7% / 1.9% | 48.7% | — | `zero_approach_opportunities` (1) |
|  |  | `e5_base` | **SPARSE** (SPARSE) | 29 / 1 / 945 | +0.439 (+0.000) | 44.8% / 1.3% | 44.8% | — | `zero_approach_opportunities` (1) |
|  |  | `gte_modernbert` | **SPARSE** (SPARSE) | 36 / 1 / 938 | +0.625 (+1.000) | 63.9% / 2.4% | 61.1% | — | `zero_approach_opportunities` (1) |

#### `hybrid_propA_vs_propB` — Pooled All 975 (`gated`, Static `w_st`)

| Tier | Descriptor | Backbone | Strict Verdict (Legacy) | `Comp` / `N/A` / `Sp0` | `mean_rho` (`med`) | `rho>=0.5` (`%Comp` / `%All`) | `Top%` | `Sign%` | Primary `N/A` Reason |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| T1 | `procedural_score` | `minilm` | **PASS** (PASS) | 975 / 0 / 0 | +0.964 (+1.000) | 99.7% / 99.7% | 95.9% | — | — |
|  |  | `bge_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.982 (+1.000) | 100.0% / 100.0% | 98.6% | — | — |
|  |  | `e5_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.990 (+1.000) | 100.0% / 100.0% | 99.7% | — | — |
|  |  | `gte_modernbert` | **PASS** (PASS) | 975 / 0 / 0 | +0.986 (+1.000) | 100.0% / 100.0% | 99.3% | — | — |
| T1 | `effective_rank` | `minilm` | **PASS** (PASS) | 975 / 0 / 0 | +0.799 (+1.000) | 88.0% / 88.0% | 80.8% | — | — |
|  |  | `bge_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.790 (+0.943) | 88.2% / 88.2% | 77.4% | — | — |
|  |  | `e5_base` | **PASS** (PASS) | 975 / 0 / 0 | +0.761 (+0.811) | 86.0% / 86.0% | 74.0% | — | — |
|  |  | `gte_modernbert` | **PASS** (PASS) | 975 / 0 / 0 | +0.769 (+0.943) | 85.9% / 85.9% | 76.4% | — | — |
| T1 | `anchor_score` | `minilm` | **PASS** (PASS) | 955 / 0 / 20 | +0.709 (+1.000) | 85.2% / 83.5% | 74.4% | — | — |
|  |  | `bge_base` | **PASS** (PASS) | 955 / 0 / 20 | +0.698 (+1.000) | 83.5% / 81.7% | 76.1% | — | — |
|  |  | `e5_base` | **PASS** (PASS) | 955 / 0 / 20 | +0.683 (+1.000) | 84.4% / 82.7% | 75.1% | — | — |
|  |  | `gte_modernbert` | **PASS** (PASS) | 955 / 0 / 20 | +0.690 (+1.000) | 83.9% / 82.2% | 74.4% | — | — |
| T1 | `shadow_score` | `minilm` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.663 (+0.800) | 76.2% / 76.2% | 68.9% | — | — |
|  |  | `bge_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.634 (+0.800) | 72.9% / 72.9% | 66.8% | — | — |
|  |  | `e5_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.627 (+0.800) | 72.8% / 72.8% | 64.5% | — | — |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.632 (+0.800) | 72.3% / 72.3% | 66.6% | — | — |
| T1 | `spiral_score` | `minilm` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.659 (+0.800) | 75.4% / 75.4% | 60.4% | 79.1% | — |
|  |  | `bge_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.642 (+0.800) | 73.6% / 73.6% | 59.2% | 80.4% | — |
|  |  | `e5_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.639 (+0.800) | 72.8% / 72.8% | 58.3% | 77.3% | — |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.636 (+0.800) | 74.0% / 74.0% | 58.4% | 78.9% | — |
| T1 | `radial_velocity` | `minilm` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.665 (+0.800) | 76.2% / 76.2% | 60.8% | 79.8% | — |
|  |  | `bge_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.643 (+0.800) | 73.4% / 73.4% | 58.4% | 80.4% | — |
|  |  | `e5_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.644 (+0.800) | 74.2% / 74.2% | 58.5% | 78.5% | — |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.642 (+0.800) | 74.2% / 74.2% | 59.7% | 79.4% | — |
| T1 | `orbiter_score` | `minilm` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.678 (+0.800) | 78.3% / 78.3% | 66.6% | — | — |
|  |  | `bge_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.676 (+0.800) | 79.1% / 79.1% | 66.9% | — | — |
|  |  | `e5_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.658 (+0.800) | 75.6% / 75.6% | 66.0% | — | — |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.639 (+0.800) | 74.7% / 74.7% | 63.2% | — | — |
| T2/3 | `bridge_score` | `minilm` | **FAIL** (FAIL) | 72 / 903 / 0 | +0.675 (+0.800) | 79.2% / 5.9% | 70.8% | — | `lt2_multi_member_factions` (480) |
|  |  | `bge_base` | **FAIL** (FAIL) | 56 / 919 / 0 | +0.620 (+0.995) | 75.0% / 4.3% | 71.4% | — | `lt2_multi_member_factions` (458) |
|  |  | `e5_base` | **PASS** (SPARSE) | 5 / 970 / 0 | +0.900 (+1.000) | 100.0% / 0.5% | 100.0% | — | `faction_collapse_all_in_one` (581) |
|  |  | `gte_modernbert` | **PASS** (FAIL) | 82 / 893 / 0 | +0.722 (+1.000) | 80.5% / 6.8% | 72.0% | — | `lt2_multi_member_factions` (361) |
| T2/3 | `vortex_score` | `minilm` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.251 (+0.400) | 41.9% / 41.9% | 40.7% | — | — |
|  |  | `bge_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.282 (+0.400) | 44.3% / 44.3% | 43.7% | — | — |
|  |  | `e5_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.206 (+0.400) | 39.9% / 39.9% | 38.8% | — | — |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.247 (+0.400) | 42.6% / 42.6% | 41.4% | — | — |
| T2/3 | `satellite_score` | `minilm` | **FAIL** (FAIL) | 896 / 0 / 79 | +0.451 (+0.728) | 57.6% / 52.9% | 51.9% | — | — |
|  |  | `bge_base` | **FAIL** (FAIL) | 884 / 0 / 91 | +0.521 (+0.775) | 63.0% / 57.1% | 56.9% | — | — |
|  |  | `e5_base` | **FAIL** (FAIL) | 877 / 0 / 98 | +0.523 (+0.775) | 60.8% / 54.7% | 55.9% | — | — |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 909 / 0 / 66 | +0.501 (+0.738) | 60.7% / 56.6% | 55.6% | — | — |
| T2/3 | `reframer_score` | `minilm` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.390 (+0.500) | 53.7% / 53.7% | 49.2% | — | — |
|  |  | `bge_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.407 (+0.500) | 53.6% / 53.6% | 49.3% | — | — |
|  |  | `e5_base` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.403 (+0.500) | 53.3% / 53.3% | 46.9% | — | — |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 975 / 0 / 0 | +0.420 (+0.500) | 54.4% / 54.4% | 48.6% | — | — |
| T2/3 | `wedge_score` | `minilm` | **FAIL** (FAIL) | 889 / 74 / 12 | +0.459 (+0.632) | 58.5% / 53.3% | 53.1% | — | `only_B:max_delta_k_star_le_0.05` (28) |
|  |  | `bge_base` | **FAIL** (FAIL) | 791 / 146 / 38 | +0.401 (+0.500) | 51.2% / 41.5% | 43.9% | — | `only_B:max_delta_k_star_le_0.05` (57) |
|  |  | `e5_base` | **FAIL** (FAIL) | 608 / 328 / 39 | +0.348 (+0.400) | 48.2% / 30.0% | 42.3% | — | `max_delta_k_star_le_0.05` (170) |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 795 / 140 / 40 | +0.379 (+0.479) | 49.9% / 40.7% | 44.1% | — | `only_B:max_delta_k_star_le_0.05` (49) |
| T2/3 | `pendulum_score` | `minilm` | **FAIL** (FAIL) | 947 / 2 / 26 | +0.607 (+0.800) | 72.7% / 70.6% | 63.7% | — | `no_consecutive_spoken_transitions` (2) |
|  |  | `bge_base` | **FAIL** (FAIL) | 946 / 2 / 27 | +0.597 (+0.778) | 70.5% / 68.4% | 62.5% | — | `no_consecutive_spoken_transitions` (2) |
|  |  | `e5_base` | **FAIL** (FAIL) | 950 / 2 / 23 | +0.557 (+0.775) | 67.5% / 65.7% | 60.1% | — | `no_consecutive_spoken_transitions` (2) |
|  |  | `gte_modernbert` | **FAIL** (FAIL) | 942 / 2 / 31 | +0.565 (+0.778) | 67.9% / 65.6% | 59.5% | — | `no_consecutive_spoken_transitions` (2) |
| GP | `goalpost_score` | `minilm` | **SPARSE** (SPARSE) | 219 / 1 / 755 | +0.276 (+0.000) | 31.1% / 7.0% | 31.1% | — | `zero_approach_opportunities` (1) |
|  |  | `bge_base` | **SPARSE** (SPARSE) | 135 / 1 / 839 | +0.171 (+0.000) | 20.0% / 2.8% | 19.3% | — | `zero_approach_opportunities` (1) |
|  |  | `e5_base` | **SPARSE** (SPARSE) | 114 / 1 / 860 | +0.094 (+0.000) | 11.4% / 1.3% | 10.5% | — | `zero_approach_opportunities` (1) |
|  |  | `gte_modernbert` | **SPARSE** (SPARSE) | 127 / 1 / 847 | +0.141 (+0.000) | 16.5% / 2.1% | 16.5% | — | `zero_approach_opportunities` (1) |

### 3.3 `bridge_score` Pre-Hardening Diagnostics: Faction Collapse & Singleton-Pole Leakage Bug

| Cohort (`M`) | Backbone | Raw `dense` App (`%`) | Cos-0.65 Collapse | Adapt All-in-1 Collapse | `N<4` Imposs. | Non-Zero Emitted When N/A (Pre-Fix Bug) | LOTO Global `dense` App (`%`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `institutional_human` (16) | `minilm` | 11/16 (68.8%) | 0.0% | 0.0% | 3 | **5** | 11/16 (68.8%) |
|  | `bge_base` | 6/16 (37.5%) | 18.8% | 31.2% | 3 | **7** | 8/16 (50.0%) |
|  | `e5_base` | 0/16 (0.0%) | 100.0% | 100.0% | 3 | **0** | 12/16 (75.0%) |
|  | `gte_modernbert` | 4/16 (25.0%) | 25.0% | 81.2% | 3 | **8** | 8/16 (50.0%) |
| `negotiation` (79) | `minilm` | 0/79 (0.0%) | 86.1% | 92.4% | 0 | **11** | 4/79 (5.1%) |
|  | `bge_base` | 0/79 (0.0%) | 100.0% | 100.0% | 0 | **0** | 4/79 (5.1%) |
|  | `e5_base` | 0/79 (0.0%) | 100.0% | 100.0% | 0 | **0** | 1/79 (1.3%) |
|  | `gte_modernbert` | 0/79 (0.0%) | 100.0% | 100.0% | 0 | **0** | 12/79 (15.2%) |
| `seantw_human` (673) | `minilm` | 129/673 (19.2%) | 1.9% | 4.0% | 0 | **530** | 149/673 (22.1%) |
|  | `bge_base` | 67/673 (10.0%) | 16.6% | 29.0% | 0 | **492** | 184/673 (27.3%) |
|  | `e5_base` | 4/673 (0.6%) | 94.3% | 99.9% | 0 | **34** | 206/673 (30.6%) |
|  | `gte_modernbert` | 100/673 (14.9%) | 28.8% | 48.3% | 0 | **378** | 155/673 (23.0%) |
| `mallm_llm` (200) | `minilm` | 0/200 (0.0%) | 86.5% | 91.5% | 200 | **27** | 0/200 (0.0%) |
|  | `bge_base` | 0/200 (0.0%) | 100.0% | 100.0% | 200 | **0** | 0/200 (0.0%) |
|  | `e5_base` | 0/200 (0.0%) | 100.0% | 100.0% | 200 | **0** | 0/200 (0.0%) |
|  | `gte_modernbert` | 0/200 (0.0%) | 99.0% | 99.5% | 200 | **2** | 0/200 (0.0%) |
| `werewolf` (4) | `minilm` | 2/4 (50.0%) | 0.0% | 0.0% | 0 | **2** | 3/4 (75.0%) |
|  | `bge_base` | 0/4 (0.0%) | 100.0% | 100.0% | 0 | **0** | 1/4 (25.0%) |
|  | `e5_base` | 0/4 (0.0%) | 100.0% | 100.0% | 0 | **0** | 3/4 (75.0%) |
|  | `gte_modernbert` | 0/4 (0.0%) | 100.0% | 100.0% | 0 | **0** | 4/4 (100.0%) |
| `synthetic_samples` (3) | `minilm` | 2/3 (66.7%) | 0.0% | 0.0% | 0 | **1** | 2/3 (66.7%) |
|  | `bge_base` | 2/3 (66.7%) | 0.0% | 0.0% | 0 | **1** | 2/3 (66.7%) |
|  | `e5_base` | 0/3 (0.0%) | 100.0% | 100.0% | 0 | **0** | 1/3 (33.3%) |
|  | `gte_modernbert` | 1/3 (33.3%) | 0.0% | 0.0% | 0 | **2** | 2/3 (66.7%) |
| `pooled_all_975` (975) | `minilm` | 144/975 (14.8%) | 26.1% | 29.0% | 203 | **576** | 169/975 (17.3%) |
|  | `bge_base` | 75/975 (7.7%) | 40.8% | 49.5% | 203 | **500** | 199/975 (20.4%) |
|  | `e5_base` | 4/975 (0.4%) | 96.1% | 99.9% | 203 | **34** | 223/975 (22.9%) |
|  | `gte_modernbert` | 105/975 (10.8%) | 49.1% | 63.6% | 203 | **390** | 181/975 (18.6%) |

---

## 4. Cross-Backbone Agreement at Full Scale

### 4.1 Primary Pair: `minilm` vs. `bge_base` Across All 4 Representations (Per Cohort & Pooled)

| Cohort (`M`) | `dense_raw` PASS/13 (`rho` / T1 `rho`) | `dense_loto_global` PASS/13 (`rho` / T1 `rho`) | `dense_trace_centered` PASS/13 (`rho` / T1 `rho`) | `hybrid_propA_matched_lev` PASS/13 (`rho` / T1 `rho`) |
| :--- | :---: | :---: | :---: | :---: |
| `institutional_human` (16) | 4/13 (+0.546 / T1 3/7 +0.658) | 7/13 (+0.577 / T1 5/7 +0.669) | 7/13 (+0.588 / T1 5/7 +0.734) | 7/13 (+0.646 / T1 5/7 +0.719) |
| `negotiation` (79) | 6/13 (+0.729 / T1 6/7 +0.864) | 7/13 (+0.682 / T1 7/7 +0.861) | 7/13 (+0.702 / T1 7/7 +0.858) | 6/13 (+0.727 / T1 6/7 +0.862) |
| `seantw_human` (673) | 3/13 (+0.556 / T1 3/7 +0.748) | 4/13 (+0.600 / T1 4/7 +0.778) | 2/13 (+0.523 / T1 2/7 +0.705) | 6/13 (+0.643 / T1 6/7 +0.806) |
| `mallm_llm` (200) | 3/13 (+0.480 / T1 3/7 +0.573) | 3/13 (+0.498 / T1 3/7 +0.588) | 8/13 (+0.538 / T1 7/7 +0.666) | 7/13 (+0.578 / T1 6/7 +0.677) |
| `werewolf` (4) | 2/13 (+0.573 / T1 2/7 +0.586) | 2/13 (+0.528 / T1 2/7 +0.604) | 1/13 (+0.586 / T1 1/7 +0.722) | 2/13 (+0.558 / T1 2/7 +0.623) |
| `synthetic_samples` (3) | 5/13 (+0.388 / T1 4/7 +0.664) | 4/13 (+0.478 / T1 3/7 +0.645) | 4/13 (+0.582 / T1 2/7 +0.741) | 7/13 (+0.449 / T1 6/7 +0.745) |
| `pooled_all_975` (975) | 4/13 (+0.540 / T1 4/7 +0.718) | 4/13 (+0.583 / T1 4/7 +0.742) | 3/13 (+0.540 / T1 3/7 +0.709) | 7/13 (+0.628 / T1 7/7 +0.781) |

### 4.2 Full 6-Pair Cross-Backbone Dense Agreement Matrix (`mean_rho_13` & Tier-1 `mean_rho_7`, Per Cohort & Pooled)

| Backbone Pair | Representation | `inst` (16) | `neg` (79) | `seantw` (673) | `mallm` (200) | `pooled` 975 (All-13 / T1-7) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `minilm__vs__bge_base` | `dense_raw` | +0.546 (+0.658) | +0.729 (+0.864) | +0.556 (+0.748) | +0.480 (+0.573) | **+0.540** / **+0.718** (4/7 T1) |
| `minilm__vs__e5_base` | `dense_raw` | +0.589 (+0.698) | +0.716 (+0.879) | +0.565 (+0.738) | +0.496 (+0.565) | **+0.558** / **+0.712** (3/7 T1) |
| `minilm__vs__gte_modernbert` | `dense_raw` | +0.581 (+0.695) | +0.689 (+0.831) | +0.594 (+0.785) | +0.480 (+0.547) | **+0.572** / **+0.738** (4/7 T1) |
| `bge_base__vs__e5_base` | `dense_raw` | +0.665 (+0.718) | +0.787 (+0.901) | +0.599 (+0.769) | +0.544 (+0.649) | **+0.596** / **+0.754** (4/7 T1) |
| `bge_base__vs__gte_modernbert` | `dense_raw` | +0.615 (+0.676) | +0.751 (+0.865) | +0.608 (+0.768) | +0.472 (+0.556) | **+0.590** / **+0.730** (4/7 T1) |
| `e5_base__vs__gte_modernbert` | `dense_raw` | +0.680 (+0.775) | +0.747 (+0.871) | +0.602 (+0.758) | +0.512 (+0.571) | **+0.591** / **+0.728** (4/7 T1) |
| `minilm__vs__bge_base` | `dense_loto_global` | +0.577 (+0.669) | +0.682 (+0.861) | +0.600 (+0.778) | +0.498 (+0.588) | **+0.583** / **+0.742** (4/7 T1) |
| `minilm__vs__e5_base` | `dense_loto_global` | +0.587 (+0.685) | +0.728 (+0.873) | +0.574 (+0.756) | +0.489 (+0.584) | **+0.566** / **+0.728** (4/7 T1) |
| `minilm__vs__gte_modernbert` | `dense_loto_global` | +0.614 (+0.734) | +0.672 (+0.828) | +0.613 (+0.806) | +0.486 (+0.571) | **+0.589** / **+0.758** (6/7 T1) |
| `bge_base__vs__e5_base` | `dense_loto_global` | +0.660 (+0.803) | +0.752 (+0.903) | +0.595 (+0.781) | +0.541 (+0.656) | **+0.595** / **+0.764** (6/7 T1) |
| `bge_base__vs__gte_modernbert` | `dense_loto_global` | +0.602 (+0.757) | +0.704 (+0.867) | +0.617 (+0.795) | +0.484 (+0.584) | **+0.596** / **+0.755** (6/7 T1) |
| `e5_base__vs__gte_modernbert` | `dense_loto_global` | +0.678 (+0.792) | +0.723 (+0.864) | +0.585 (+0.780) | +0.508 (+0.595) | **+0.579** / **+0.749** (6/7 T1) |
| `minilm__vs__bge_base` | `hybrid_propA_matched_lev` | +0.646 (+0.719) | +0.727 (+0.862) | +0.643 (+0.806) | +0.578 (+0.677) | **+0.628** / **+0.781** (7/7 T1) |
| `minilm__vs__e5_base` | `hybrid_propA_matched_lev` | +0.641 (+0.764) | +0.712 (+0.877) | +0.583 (+0.793) | +0.585 (+0.661) | **+0.575** / **+0.771** (7/7 T1) |
| `minilm__vs__gte_modernbert` | `hybrid_propA_matched_lev` | +0.658 (+0.782) | +0.686 (+0.833) | +0.650 (+0.833) | +0.583 (+0.666) | **+0.632** / **+0.797** (7/7 T1) |
| `bge_base__vs__e5_base` | `hybrid_propA_matched_lev` | +0.741 (+0.826) | +0.784 (+0.902) | +0.641 (+0.821) | +0.635 (+0.725) | **+0.638** / **+0.807** (7/7 T1) |
| `bge_base__vs__gte_modernbert` | `hybrid_propA_matched_lev` | +0.695 (+0.784) | +0.752 (+0.867) | +0.688 (+0.825) | +0.597 (+0.690) | **+0.673** / **+0.799** (7/7 T1) |
| `e5_base__vs__gte_modernbert` | `hybrid_propA_matched_lev` | +0.734 (+0.821) | +0.749 (+0.872) | +0.674 (+0.819) | +0.646 (+0.716) | **+0.672** / **+0.801** (7/7 T1) |

---

## 5. Suite A: Causal Echo, Placebos, Decay Fits & Controlled Basin OLS (974 Traces)

### 5.1 Anisotropy & Orthogonal-Innovation Retention (`MIN_RESIDUAL_NORM = 0.15`)

| Cohort | Arm | Backbone | `||mu_ref||` | `AnisoCos` | `InTrCos` | `PR_unc` | `PR_cen` | `Top1%` | `MeanR` | `Keep%` |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `institutional_human` | `raw` | `minilm` | 0.000 | +0.1416 | +0.3844 | 23.6 | 54.3 | 17.3% | 0.677 | 100.0% |
|  |  | `bge_base` | 0.000 | +0.5625 | +0.6727 | 3.0 | 53.8 | 57.9% | 0.495 | 100.0% |
|  |  | `e5_base` | 0.000 | +0.7546 | +0.8150 | 1.7 | 71.2 | 76.0% | 0.397 | 100.0% |
|  |  | `gte_modernbert` | 0.000 | +0.5749 | +0.6970 | 2.9 | 58.3 | 58.6% | 0.500 | 100.0% |
|  | `loto_cohort` | `minilm` | 0.401 | -0.0235 | +0.3048 | 48.6 | 48.7 | 7.7% | 0.723 | 100.0% |
|  |  | `bge_base` | 0.757 | -0.0249 | +0.3103 | 44.9 | 45.1 | 8.3% | 0.738 | 100.0% |
|  |  | `e5_base` | 0.872 | -0.0218 | +0.2746 | 62.5 | 62.6 | 6.9% | 0.784 | 100.0% |
|  |  | `gte_modernbert` | 0.765 | -0.0241 | +0.3116 | 51.4 | 51.4 | 7.7% | 0.753 | 100.0% |
|  | `loto_corpus` | `minilm` | 0.298 | +0.0689 | +0.3349 | 39.0 | 54.1 | 10.4% | 0.704 | 100.0% |
|  |  | `bge_base` | 0.711 | +0.0841 | +0.3466 | 31.8 | 50.8 | 13.2% | 0.712 | 100.0% |
| `negotiation` | `raw` | `minilm` | 0.000 | +0.6654 | +0.7681 | 2.2 | 16.2 | 67.4% | 0.297 | 83.5% |
|  |  | `bge_base` | 0.000 | +0.7749 | +0.8408 | 1.6 | 19.4 | 77.8% | 0.265 | 80.8% |
|  |  | `e5_base` | 0.000 | +0.9024 | +0.9324 | 1.2 | 17.8 | 90.3% | 0.173 | 59.1% |
|  |  | `gte_modernbert` | 0.000 | +0.7855 | +0.8484 | 1.6 | 20.5 | 78.8% | 0.271 | 86.3% |
|  | `loto_cohort` | `minilm` | 0.817 | -0.0010 | +0.3232 | 16.2 | 16.3 | 17.2% | 0.510 | 90.3% |
|  |  | `bge_base` | 0.881 | -0.0019 | +0.3148 | 18.3 | 18.4 | 18.0% | 0.548 | 90.3% |
|  |  | `e5_base` | 0.950 | -0.0003 | +0.3273 | 16.9 | 17.0 | 19.3% | 0.548 | 90.3% |
|  |  | `gte_modernbert` | 0.887 | -0.0027 | +0.3156 | 19.7 | 19.7 | 17.3% | 0.576 | 90.3% |
|  | `loto_corpus` | `minilm` | 0.298 | +0.6063 | +0.7290 | 2.6 | 16.3 | 61.8% | 0.322 | 85.9% |
|  |  | `bge_base` | 0.711 | +0.5561 | +0.6875 | 3.0 | 19.7 | 56.8% | 0.369 | 90.0% |
|  |  | `e5_base` | 0.854 | +0.6032 | +0.7263 | 2.6 | 18.2 | 61.4% | 0.347 | 90.0% |
|  |  | `gte_modernbert` | 0.724 | +0.4953 | +0.6461 | 3.7 | 20.5 | 51.1% | 0.412 | 90.3% |
| `seantw_human` | `raw` | `minilm` | 0.000 | +0.1237 | +0.4869 | 33.8 | 66.9 | 13.6% | 0.608 | 98.8% |
|  |  | `bge_base` | 0.000 | +0.5219 | +0.6911 | 3.6 | 74.3 | 52.5% | 0.495 | 98.8% |
|  |  | `e5_base` | 0.000 | +0.7379 | +0.8192 | 1.8 | 78.6 | 73.8% | 0.386 | 98.8% |
|  |  | `gte_modernbert` | 0.000 | +0.5405 | +0.7261 | 3.4 | 74.1 | 54.1% | 0.468 | 98.9% |
|  | `loto_cohort` | `minilm` | 0.348 | +0.0021 | +0.4172 | 67.0 | 67.0 | 5.8% | 0.647 | 98.9% |
|  |  | `bge_base` | 0.722 | +0.0008 | +0.3631 | 74.7 | 74.8 | 5.6% | 0.707 | 98.9% |
|  |  | `e5_base` | 0.859 | +0.0003 | +0.3201 | 83.5 | 83.6 | 5.2% | 0.742 | 98.9% |
|  |  | `gte_modernbert` | 0.735 | +0.0012 | +0.4011 | 74.1 | 74.1 | 5.9% | 0.677 | 98.9% |
|  | `loto_corpus` | `minilm` | 0.298 | +0.0222 | +0.4277 | 66.0 | 67.0 | 5.7% | 0.640 | 98.9% |
|  |  | `bge_base` | 0.711 | +0.0247 | +0.3773 | 72.1 | 74.5 | 5.7% | 0.699 | 98.9% |
| `mallm_llm` | `raw` | `minilm` | 0.000 | +0.0860 | +0.8184 | 53.4 | 93.1 | 10.1% | 0.285 | 88.4% |
|  |  | `bge_base` | 0.000 | +0.5541 | +0.8929 | 3.2 | 93.2 | 55.9% | 0.246 | 87.3% |
|  |  | `e5_base` | 0.000 | +0.7477 | +0.9209 | 1.8 | 97.7 | 74.9% | 0.212 | 76.1% |
|  |  | `gte_modernbert` | 0.000 | +0.5336 | +0.8784 | 3.4 | 98.5 | 53.8% | 0.269 | 97.4% |
|  | `loto_cohort` | `minilm` | 0.298 | -0.0037 | +0.8003 | 92.5 | 92.5 | 3.3% | 0.298 | 89.6% |
|  |  | `bge_base` | 0.745 | -0.0024 | +0.7587 | 93.2 | 93.2 | 4.1% | 0.370 | 97.9% |
|  |  | `e5_base` | 0.865 | -0.0027 | +0.6878 | 97.8 | 97.8 | 4.2% | 0.419 | 98.6% |
|  |  | `gte_modernbert` | 0.732 | -0.0028 | +0.7401 | 97.9 | 97.9 | 3.3% | 0.393 | 99.0% |
|  | `loto_corpus` | `minilm` | 0.298 | +0.0732 | +0.8148 | 62.4 | 92.9 | 8.4% | 0.287 | 88.4% |
|  |  | `bge_base` | 0.711 | +0.1229 | +0.7879 | 38.8 | 93.2 | 13.3% | 0.347 | 97.3% |
| `werewolf` | `raw` | `minilm` | 0.000 | +0.4522 | +0.5719 | 3.9 | 18.3 | 49.1% | 0.596 | 100.0% |
|  |  | `bge_base` | 0.000 | +0.7767 | +0.8189 | 1.6 | 20.2 | 79.0% | 0.414 | 100.0% |
|  |  | `e5_base` | 0.000 | +0.8389 | +0.8696 | 1.4 | 24.0 | 84.8% | 0.360 | 100.0% |
|  |  | `gte_modernbert` | 0.000 | +0.7330 | +0.7880 | 1.8 | 19.2 | 75.0% | 0.444 | 100.0% |
|  | `loto_cohort` | `minilm` | 0.705 | -0.1017 | +0.2876 | 13.6 | 13.6 | 20.5% | 0.747 | 100.0% |
|  |  | `bge_base` | 0.890 | -0.0917 | +0.2561 | 16.2 | 16.2 | 17.4% | 0.784 | 100.0% |
|  |  | `e5_base` | 0.922 | -0.0954 | +0.2591 | 17.7 | 17.7 | 16.9% | 0.802 | 100.0% |
|  |  | `gte_modernbert` | 0.869 | -0.1023 | +0.2763 | 14.9 | 14.9 | 17.7% | 0.765 | 100.0% |
|  | `loto_corpus` | `minilm` | 0.298 | +0.4107 | +0.5394 | 4.5 | 18.4 | 45.4% | 0.616 | 100.0% |
|  |  | `bge_base` | 0.711 | +0.4873 | +0.5843 | 3.5 | 20.3 | 52.3% | 0.610 | 100.0% |
|  |  | `e5_base` | 0.854 | +0.4289 | +0.5372 | 4.3 | 24.1 | 46.9% | 0.652 | 100.0% |
|  |  | `gte_modernbert` | 0.724 | +0.4375 | +0.5538 | 4.1 | 19.3 | 48.1% | 0.625 | 100.0% |
| `pooled_all_974` | `raw` | `minilm` | 0.000 | +0.0875 | +0.5761 | 43.4 | 67.4 | 10.8% | 0.506 | 94.9% |
|  |  | `bge_base` | 0.000 | +0.5059 | +0.7447 | 3.8 | 65.2 | 50.8% | 0.415 | 94.4% |
|  |  | `e5_base` | 0.000 | +0.7287 | +0.8493 | 1.9 | 69.9 | 72.9% | 0.325 | 89.5% |
|  |  | `gte_modernbert` | 0.000 | +0.5232 | +0.7669 | 3.6 | 75.9 | 52.6% | 0.404 | 97.2% |
|  | `loto_corpus` | `minilm` | 0.298 | -0.0015 | +0.5303 | 64.1 | 64.1 | 7.7% | 0.530 | 95.2% |
|  |  | `bge_base` | 0.711 | -0.0008 | +0.4872 | 64.8 | 64.8 | 7.6% | 0.586 | 97.6% |
|  |  | `e5_base` | 0.854 | -0.0012 | +0.4493 | 66.4 | 66.5 | 8.1% | 0.615 | 97.9% |
|  |  | `gte_modernbert` | 0.724 | -0.0013 | +0.5037 | 72.2 | 72.3 | 6.8% | 0.578 | 98.0% |

### 5.2 Lag 1..5 Echo, Reverse Placebo & Cross-Trace Placebo (`loto_cohort`, Both Estimands)

| Cohort | Backbone | Lag | `n_utt / n_tr` | `fwd` [95% CI] | `rev` | `x_pl` | **`fwd - rev` [95% CI] (`p`)** | **`fwd - x_pl` [95% CI] (`p`)** |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `institutional_human` | `minilm` | L1 | 420/16 | +0.0499 [+0.0385,+0.0644] | +0.0507 | -0.0038 | -0.0008 [-0.0099,+0.0060] (`0.880`) | +0.0538 [+0.0382,+0.0717] (`0.000`) |
|  |  | L2 | 319/16 | +0.0403 [+0.0335,+0.0486] | +0.0399 | -0.0035 | +0.0004 [-0.0111,+0.0100] (`0.980`) | +0.0438 [+0.0325,+0.0572] (`0.000`) |
|  |  | L3 | 225/15 | +0.0339 [+0.0229,+0.0489] | +0.0465 | +0.0079 | -0.0125 [-0.0369,+0.0077] (`0.212`) | +0.0260 [+0.0141,+0.0387] (`0.004`) |
|  |  | L4 | 117/6 | +0.0294 [+0.0120,+0.0496] | +0.0423 | +0.0058 | -0.0129 [-0.0221,+0.0040] (`0.088`) | +0.0236 [+0.0155,+0.0336] (`0.000`) |
|  |  | L5 | 82/5 | +0.0362 [+0.0203,+0.0751] | +0.0468 | +0.0002 | -0.0106 [-0.0246,+0.0273] (`0.268`) | +0.0360 [+0.0199,+0.0635] (`0.000`) |
|  | `bge_base` | L1 | 420/16 | +0.0551 [+0.0442,+0.0676] | +0.0520 | -0.0058 | +0.0031 [-0.0044,+0.0101] (`0.392`) | +0.0609 [+0.0441,+0.0805] (`0.000`) |
|  |  | L2 | 319/16 | +0.0447 [+0.0366,+0.0544] | +0.0422 | -0.0052 | +0.0025 [-0.0082,+0.0133] (`0.652`) | +0.0499 [+0.0340,+0.0663] (`0.000`) |
|  |  | L3 | 225/15 | +0.0380 [+0.0287,+0.0499] | +0.0415 | +0.0008 | -0.0034 [-0.0187,+0.0123] (`0.544`) | +0.0372 [+0.0232,+0.0512] (`0.000`) |
|  |  | L4 | 117/6 | +0.0423 [+0.0231,+0.0739] | +0.0414 | +0.0001 | +0.0009 [-0.0230,+0.0326] (`0.968`) | +0.0422 [+0.0136,+0.0752] (`0.000`) |
|  |  | L5 | 82/5 | +0.0485 [+0.0206,+0.1028] | +0.0402 | +0.0027 | +0.0083 [-0.0190,+0.0673] (`0.768`) | +0.0458 [+0.0121,+0.1006] (`0.000`) |
|  | `e5_base` | L1 | 420/16 | +0.0561 [+0.0468,+0.0662] | +0.0569 | -0.0023 | -0.0009 [-0.0090,+0.0065] (`0.800`) | +0.0584 [+0.0448,+0.0741] (`0.000`) |
|  |  | L2 | 319/16 | +0.0478 [+0.0416,+0.0567] | +0.0462 | -0.0065 | +0.0015 [-0.0098,+0.0120] (`0.836`) | +0.0543 [+0.0455,+0.0666] (`0.000`) |
|  | `gte_modernbert` | L1 | 420/16 | +0.0584 [+0.0464,+0.0730] | +0.0549 | -0.0051 | +0.0035 [-0.0051,+0.0127] (`0.412`) | +0.0635 [+0.0462,+0.0847] (`0.000`) |
|  |  | L2 | 319/16 | +0.0458 [+0.0375,+0.0563] | +0.0428 | -0.0046 | +0.0030 [-0.0091,+0.0152] (`0.620`) | +0.0504 [+0.0323,+0.0697] (`0.000`) |
| `negotiation` | `minilm` | L1 | 1398/79 | +0.0642 [+0.0579,+0.0718] | +0.0526 | +0.0080 | +0.0117 [+0.0055,+0.0186] (`0.000`) | +0.0562 [+0.0468,+0.0648] (`0.000`) |
|  |  | L2 | 1195/79 | +0.0730 [+0.0665,+0.0798] | +0.0589 | +0.0089 | +0.0140 [+0.0068,+0.0229] (`0.000`) | +0.0641 [+0.0536,+0.0757] (`0.000`) |
|  |  | L3 | 979/79 | +0.0741 [+0.0656,+0.0828] | +0.0480 | +0.0054 | +0.0261 [+0.0165,+0.0364] (`0.000`) | +0.0687 [+0.0584,+0.0807] (`0.000`) |
|  |  | L4 | 727/78 | +0.0834 [+0.0746,+0.0934] | +0.0406 | +0.0033 | +0.0428 [+0.0325,+0.0540] (`0.000`) | +0.0801 [+0.0650,+0.0950] (`0.000`) |
|  |  | L5 | 515/78 | +0.0816 [+0.0695,+0.0950] | +0.0378 | +0.0010 | +0.0438 [+0.0309,+0.0601] (`0.000`) | +0.0806 [+0.0651,+0.0998] (`0.000`) |
|  | `bge_base` | L1 | 1398/79 | +0.0699 [+0.0635,+0.0772] | +0.0576 | +0.0090 | +0.0123 [+0.0071,+0.0198] (`0.000`) | +0.0608 [+0.0511,+0.0702] (`0.000`) |
|  |  | L2 | 1195/79 | +0.0766 [+0.0708,+0.0838] | +0.0610 | +0.0090 | +0.0157 [+0.0078,+0.0241] (`0.000`) | +0.0677 [+0.0576,+0.0790] (`0.000`) |
|  |  | L3 | 979/79 | +0.0771 [+0.0695,+0.0851] | +0.0496 | +0.0078 | +0.0275 [+0.0185,+0.0375] (`0.000`) | +0.0693 [+0.0574,+0.0820] (`0.000`) |
|  |  | L4 | 727/78 | +0.0844 [+0.0766,+0.0938] | +0.0394 | +0.0050 | +0.0450 [+0.0347,+0.0563] (`0.000`) | +0.0794 [+0.0666,+0.0939] (`0.000`) |
|  |  | L5 | 515/78 | +0.0772 [+0.0652,+0.0888] | +0.0362 | +0.0044 | +0.0410 [+0.0283,+0.0547] (`0.000`) | +0.0728 [+0.0541,+0.0918] (`0.000`) |
|  | `e5_base` | L1 | 1398/79 | +0.0682 [+0.0622,+0.0749] | +0.0575 | +0.0086 | +0.0107 [+0.0051,+0.0176] (`0.000`) | +0.0596 [+0.0505,+0.0679] (`0.000`) |
|  |  | L2 | 1195/79 | +0.0766 [+0.0710,+0.0825] | +0.0637 | +0.0079 | +0.0129 [+0.0063,+0.0207] (`0.000`) | +0.0687 [+0.0583,+0.0799] (`0.000`) |
|  | `gte_modernbert` | L1 | 1398/79 | +0.0732 [+0.0662,+0.0805] | +0.0625 | +0.0090 | +0.0107 [+0.0049,+0.0180] (`0.000`) | +0.0642 [+0.0548,+0.0729] (`0.000`) |
|  |  | L2 | 1195/79 | +0.0806 [+0.0751,+0.0866] | +0.0668 | +0.0088 | +0.0138 [+0.0069,+0.0218] (`0.000`) | +0.0718 [+0.0617,+0.0816] (`0.000`) |
| `seantw_human` | `minilm` | L1 | 7718/673 | +0.0482 [+0.0466,+0.0499] | +0.0493 | +0.0471 | -0.0011 [-0.0033,+0.0011] (`0.252`) | +0.0011 [-0.0016,+0.0035] (`0.412`) |
|  |  | L2 | 5197/673 | +0.0568 [+0.0548,+0.0593] | +0.0584 | +0.0563 | -0.0015 [-0.0047,+0.0018] (`0.304`) | +0.0005 [-0.0029,+0.0039] (`0.760`) |
|  |  | L3 | 2641/673 | +0.0489 [+0.0458,+0.0521] | +0.0582 | +0.0539 | -0.0092 [-0.0147,-0.0043] (`0.000`) | -0.0049 [-0.0095,-0.0004] (`0.040`) |
|  | `bge_base` | L1 | 7718/673 | +0.0577 [+0.0561,+0.0594] | +0.0595 | +0.0563 | -0.0018 [-0.0041,+0.0001] (`0.064`) | +0.0013 [-0.0012,+0.0036] (`0.332`) |
|  |  | L2 | 5197/673 | +0.0664 [+0.0643,+0.0687] | +0.0692 | +0.0667 | -0.0027 [-0.0061,+0.0004] (`0.096`) | -0.0002 [-0.0033,+0.0031] (`0.860`) |
|  |  | L3 | 2641/673 | +0.0472 [+0.0441,+0.0499] | +0.0619 | +0.0547 | -0.0147 [-0.0203,-0.0095] (`0.000`) | -0.0075 [-0.0124,-0.0033] (`0.004`) |
|  | `e5_base` | L1 | 7718/673 | +0.0619 [+0.0603,+0.0636] | +0.0635 | +0.0610 | -0.0016 [-0.0035,+0.0001] (`0.080`) | +0.0010 [-0.0013,+0.0033] (`0.428`) |
|  |  | L2 | 5197/673 | +0.0705 [+0.0684,+0.0728] | +0.0719 | +0.0696 | -0.0014 [-0.0042,+0.0016] (`0.312`) | +0.0009 [-0.0024,+0.0040] (`0.596`) |
|  | `gte_modernbert` | L1 | 7718/673 | +0.0522 [+0.0509,+0.0539] | +0.0533 | +0.0507 | -0.0011 [-0.0030,+0.0008] (`0.240`) | +0.0015 [-0.0009,+0.0038] (`0.244`) |
|  |  | L2 | 5197/673 | +0.0611 [+0.0591,+0.0632] | +0.0612 | +0.0613 | -0.0001 [-0.0029,+0.0028] (`0.892`) | -0.0002 [-0.0034,+0.0031] (`0.960`) |
| `mallm_llm` | `minilm` | L1 | 2844/200 | +0.0340 [+0.0316,+0.0363] | +0.0167 | +0.0014 | +0.0173 [+0.0154,+0.0192] (`0.000`) | +0.0326 [+0.0301,+0.0351] (`0.000`) |
|  |  | L2 | 2353/200 | +0.0367 [+0.0340,+0.0393] | +0.0142 | +0.0013 | +0.0225 [+0.0201,+0.0251] (`0.000`) | +0.0354 [+0.0324,+0.0384] (`0.000`) |
|  |  | L3 | 1791/200 | +0.0429 [+0.0396,+0.0462] | +0.0129 | +0.0013 | +0.0300 [+0.0267,+0.0334] (`0.000`) | +0.0415 [+0.0381,+0.0453] (`0.000`) |
|  |  | L4 | 1199/200 | +0.0521 [+0.0478,+0.0570] | +0.0133 | +0.0017 | +0.0388 [+0.0341,+0.0439] (`0.000`) | +0.0504 [+0.0452,+0.0558] (`0.000`) |
|  |  | L5 | 600/200 | +0.0710 [+0.0632,+0.0799] | +0.0145 | +0.0032 | +0.0565 [+0.0479,+0.0660] (`0.000`) | +0.0678 [+0.0593,+0.0772] (`0.000`) |
|  | `bge_base` | L1 | 2974/200 | +0.0480 [+0.0453,+0.0508] | +0.0260 | +0.0011 | +0.0221 [+0.0202,+0.0239] (`0.000`) | +0.0470 [+0.0441,+0.0497] (`0.000`) |
|  |  | L2 | 2393/200 | +0.0530 [+0.0497,+0.0563] | +0.0210 | +0.0017 | +0.0320 [+0.0291,+0.0346] (`0.000`) | +0.0513 [+0.0477,+0.0547] (`0.000`) |
|  |  | L3 | 1800/200 | +0.0612 [+0.0578,+0.0648] | +0.0198 | +0.0028 | +0.0414 [+0.0376,+0.0453] (`0.000`) | +0.0584 [+0.0544,+0.0624] (`0.000`) |
|  |  | L4 | 1200/200 | +0.0722 [+0.0674,+0.0773] | +0.0191 | +0.0028 | +0.0531 [+0.0481,+0.0584] (`0.000`) | +0.0694 [+0.0639,+0.0755] (`0.000`) |
|  |  | L5 | 600/200 | +0.0916 [+0.0837,+0.0997] | +0.0194 | +0.0044 | +0.0722 [+0.0635,+0.0810] (`0.000`) | +0.0872 [+0.0785,+0.0960] (`0.000`) |
|  | `e5_base` | L1 | 2983/200 | +0.0568 [+0.0534,+0.0597] | +0.0301 | +0.0034 | +0.0267 [+0.0246,+0.0288] (`0.000`) | +0.0534 [+0.0504,+0.0562] (`0.000`) |
|  |  | L2 | 2395/200 | +0.0620 [+0.0584,+0.0653] | +0.0233 | +0.0044 | +0.0387 [+0.0356,+0.0420] (`0.000`) | +0.0576 [+0.0539,+0.0613] (`0.000`) |
|  | `gte_modernbert` | L1 | 2985/200 | +0.0413 [+0.0389,+0.0435] | +0.0253 | +0.0019 | +0.0160 [+0.0142,+0.0179] (`0.000`) | +0.0394 [+0.0367,+0.0422] (`0.000`) |
|  |  | L2 | 2395/200 | +0.0453 [+0.0426,+0.0481] | +0.0217 | +0.0031 | +0.0237 [+0.0212,+0.0262] (`0.000`) | +0.0423 [+0.0394,+0.0453] (`0.000`) |
| `werewolf` *(loto_corp)* | `minilm` | L1 | 85/4 | +0.1655 [+0.1199,+0.2607] | +0.0708 | +0.1133 | +0.0947 [+0.0351,+0.2114] (`0.000`) | +0.0521 [+0.0179,+0.1002] (`0.000`) |
|  |  | L2 | 67/4 | +0.1634 [+0.1226,+0.2802] | +0.0730 | +0.1393 | +0.0904 [+0.0271,+0.2113] (`0.000`) | +0.0241 [-0.0022,+0.0644] (`0.136`) |
|  |  | L3 | 49/3 | +0.1502 [+0.1260,+0.1728] | +0.0571 | +0.1316 | +0.0931 [+0.0515,+0.1314] (`0.000`) | +0.0186 [-0.0103,+0.0556] (`0.220`) |
|  |  | L4 | 33/3 | +0.1620 [+0.1175,+0.1924] | +0.0197 | +0.1620 | +0.1423 [+0.0579,+0.1897] (`0.000`) | +0.0000 [-0.0715,+0.0380] (`0.896`) |
|  |  | L5 | 16/3 | +0.2640 [+0.1869,+0.3352] | +0.0159 | +0.1980 | +0.2481 [+0.1366,+0.3248] (`0.000`) | +0.0660 [-0.1444,+0.1767] (`0.544`) |
|  | `bge_base` | L1 | 85/4 | +0.1689 [+0.1422,+0.2381] | +0.0644 | +0.1467 | +0.1046 [+0.0648,+0.2088] (`0.000`) | +0.0222 [-0.0177,+0.0517] (`0.240`) |
|  |  | L2 | 67/4 | +0.1676 [+0.1287,+0.2896] | +0.0550 | +0.1790 | +0.1126 [+0.0587,+0.2304] (`0.000`) | -0.0114 [-0.0457,+0.0300] (`0.668`) |
|  |  | L3 | 49/3 | +0.1609 [+0.1414,+0.1814] | +0.0481 | +0.1790 | +0.1128 [+0.0693,+0.1414] (`0.000`) | -0.0181 [-0.0492,+0.0109] (`0.392`) |
|  |  | L4 | 33/3 | +0.1938 [+0.1346,+0.2578] | +0.0271 | +0.2270 | +0.1667 [+0.0925,+0.2307] (`0.000`) | -0.0331 [-0.0591,+0.0063] (`0.108`) |
|  |  | L5 | 16/3 | +0.3287 [+0.2592,+0.3793] | +0.0234 | +0.3026 | +0.3052 [+0.1921,+0.3755] (`0.000`) | +0.0260 [-0.1147,+0.1288] (`0.788`) |
|  | `e5_base` | L1 | 85/4 | +0.1755 [+0.1454,+0.2668] | +0.0685 | +0.1364 | +0.1070 [+0.0599,+0.2115] (`0.000`) | +0.0391 [+0.0036,+0.0878] (`0.012`) |
|  |  | L2 | 67/4 | +0.1637 [+0.1306,+0.2702] | +0.0601 | +0.1545 | +0.1036 [+0.0463,+0.2127] (`0.000`) | +0.0092 [-0.0153,+0.0373] (`0.500`) |
|  | `gte_modernbert` | L1 | 85/4 | +0.1862 [+0.1427,+0.2863] | +0.0636 | +0.1544 | +0.1226 [+0.0709,+0.2519] (`0.000`) | +0.0318 [-0.0098,+0.0827] (`0.108`) |
|  |  | L2 | 67/4 | +0.1747 [+0.1250,+0.3152] | +0.0546 | +0.1902 | +0.1201 [+0.0610,+0.2657] (`0.000`) | -0.0155 [-0.0424,+0.0264] (`0.508`) |
| `synthetic_samples` *(loto_corp)* | `minilm` | L1 | 28/2 | +0.1137 [+0.0936,+0.1404] | +0.1100 | +0.0879 | +0.0037 [-0.0114,+0.0151] (`0.524`) | +0.0258 [-0.0042,+0.0614] (`0.516`) |
|  |  | L2 | 14/2 | +0.0678 [+0.0450,+0.0850] | +0.1068 | +0.0486 | -0.0390 [-0.0749,-0.0120] (`0.000`) | +0.0192 [-0.0256,+0.0584] (`0.524`) |
|  | `bge_base` | L1 | 28/2 | +0.0893 [+0.0650,+0.1216] | +0.0976 | +0.0841 | -0.0083 [-0.0098,-0.0073] (`0.000`) | +0.0051 [-0.0273,+0.0447] (`0.516`) |
|  |  | L2 | 14/2 | +0.0625 [+0.0541,+0.0689] | +0.1047 | +0.0648 | -0.0421 [-0.0467,-0.0388] (`0.000`) | -0.0022 [-0.0214,+0.0148] (`0.516`) |
|  | `e5_base` | L1 | 28/2 | +0.1026 [+0.0824,+0.1296] | +0.1095 | +0.0784 | -0.0069 [-0.0156,-0.0004] (`0.000`) | +0.0242 [-0.0117,+0.0650] (`0.516`) |
|  |  | L2 | 14/2 | +0.0636 [+0.0511,+0.0730] | +0.0922 | +0.0589 | -0.0286 [-0.0321,-0.0260] (`0.000`) | +0.0047 [-0.0104,+0.0166] (`0.524`) |
|  | `gte_modernbert` | L1 | 28/2 | +0.0986 [+0.0786,+0.1252] | +0.1089 | +0.0837 | -0.0103 [-0.0119,-0.0090] (`0.000`) | +0.0149 [-0.0240,+0.0583] (`0.516`) |
|  |  | L2 | 14/2 | +0.0734 [+0.0671,+0.0819] | +0.1190 | +0.0670 | -0.0456 [-0.0524,-0.0405] (`0.000`) | +0.0064 [-0.0139,+0.0288] (`0.516`) |
| `pooled_all_974` | `minilm` | L1 | 12394/974 | +0.0440 [+0.0424,+0.0456] | +0.0396 | +0.0335 | +0.0044 [+0.0028,+0.0062] (`0.000`) | +0.0105 [+0.0082,+0.0128] (`0.000`) |
|  |  | L2 | 9083/974 | +0.0494 [+0.0475,+0.0513] | +0.0432 | +0.0363 | +0.0062 [+0.0040,+0.0084] (`0.000`) | +0.0131 [+0.0105,+0.0155] (`0.000`) |
|  |  | L3 | 5647/970 | +0.0464 [+0.0442,+0.0487] | +0.0391 | +0.0312 | +0.0074 [+0.0041,+0.0106] (`0.000`) | +0.0153 [+0.0121,+0.0183] (`0.000`) |
|  |  | L4 | 2058/287 | +0.0527 [+0.0482,+0.0572] | +0.0210 | +0.0144 | +0.0317 [+0.0268,+0.0369] (`0.000`) | +0.0383 [+0.0330,+0.0433] (`0.000`) |
|  |  | L5 | 1203/286 | +0.0661 [+0.0599,+0.0726] | +0.0246 | +0.0207 | +0.0415 [+0.0338,+0.0501] (`0.000`) | +0.0454 [+0.0373,+0.0536] (`0.000`) |
|  | `bge_base` | L1 | 12608/974 | +0.0526 [+0.0511,+0.0543] | +0.0476 | +0.0399 | +0.0050 [+0.0035,+0.0067] (`0.000`) | +0.0128 [+0.0106,+0.0152] (`0.000`) |
|  |  | L2 | 9180/974 | +0.0587 [+0.0569,+0.0605] | +0.0507 | +0.0428 | +0.0080 [+0.0057,+0.0102] (`0.000`) | +0.0159 [+0.0132,+0.0188] (`0.000`) |
|  |  | L3 | 5692/970 | +0.0515 [+0.0492,+0.0535] | +0.0426 | +0.0334 | +0.0089 [+0.0056,+0.0121] (`0.000`) | +0.0181 [+0.0149,+0.0217] (`0.000`) |
|  |  | L4 | 2076/287 | +0.0655 [+0.0610,+0.0701] | +0.0252 | +0.0179 | +0.0404 [+0.0353,+0.0456] (`0.000`) | +0.0476 [+0.0426,+0.0529] (`0.000`) |
|  |  | L5 | 1213/286 | +0.0779 [+0.0713,+0.0851] | +0.0280 | +0.0267 | +0.0499 [+0.0419,+0.0582] (`0.000`) | +0.0511 [+0.0435,+0.0584] (`0.000`) |
|  | `e5_base` | L1 | 12626/974 | +0.0567 [+0.0552,+0.0583] | +0.0508 | +0.0424 | +0.0059 [+0.0043,+0.0075] (`0.000`) | +0.0143 [+0.0120,+0.0169] (`0.000`) |
|  |  | L2 | 9184/974 | +0.0628 [+0.0610,+0.0648] | +0.0528 | +0.0437 | +0.0100 [+0.0077,+0.0123] (`0.000`) | +0.0191 [+0.0161,+0.0223] (`0.000`) |
|  | `gte_modernbert` | L1 | 12634/974 | +0.0492 [+0.0478,+0.0509] | +0.0447 | +0.0361 | +0.0045 [+0.0029,+0.0061] (`0.000`) | +0.0131 [+0.0108,+0.0155] (`0.000`) |
|  |  | L2 | 9187/974 | +0.0557 [+0.0539,+0.0575] | +0.0477 | +0.0395 | +0.0080 [+0.0059,+0.0100] (`0.000`) | +0.0161 [+0.0134,+0.0189] (`0.000`) |

### 5.3 Controlled Continuous Basin OLS (`lag2_echo ~ basin_pull + lag1_echo + peer_stickiness + origin_round`)

| Cohort | Centering | Backbone | `n_rows / n_tr` | **`basin_pull` β [95% CI] (`p`)** | `lag1_echo` β (`p`) | `peer_stickiness` β (`p`) | `origin_round` β (`p`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `institutional_human` | `loto_cohort` | `minilm` | 319/16 | **+0.0156** [-0.0902,+0.1694] (`0.856`) | +0.6242 (`0.000`) | +0.0408 (`0.440`) | -0.0724 (`0.152`) |
|  |  | `bge_base` | 319/16 | **-0.1203** [-0.2801,+0.0492] (`0.184`) | +0.7176 (`0.000`) | +0.0578 (`0.056`) | -0.0568 (`0.152`) |
|  |  | `e5_base` | 319/16 | **-0.0262** [-0.1522,+0.0933] (`0.620`) | +0.5715 (`0.000`) | +0.0446 (`0.444`) | -0.1295 (`0.056`) |
|  |  | `gte_modernbert` | 319/16 | **-0.0847** [-0.2114,+0.0188] (`0.108`) | +0.6172 (`0.000`) | +0.0306 (`0.640`) | -0.1320 (`0.052`) |
|  | `raw` | `minilm` | 319/16 | **+0.0162** [-0.1059,+0.1658] (`0.900`) | +0.6582 (`0.000`) | +0.0186 (`0.716`) | -0.0895 (`0.096`) |
|  |  | `bge_base` | 319/16 | **-0.0837** [-0.2239,+0.0859] (`0.292`) | +0.8524 (`0.000`) | +0.0427 (`0.244`) | -0.0656 (`0.076`) |
|  |  | `e5_base` | 319/16 | **-0.0719** [-0.1770,+0.0716] (`0.288`) | +0.8201 (`0.000`) | +0.0294 (`0.524`) | -0.0938 (`0.100`) |
|  |  | `gte_modernbert` | 319/16 | **-0.0864** [-0.2268,+0.0790] (`0.276`) | +0.7568 (`0.000`) | +0.0341 (`0.480`) | -0.1382 (`0.012`) |
| `negotiation` | `loto_cohort` | `minilm` | 1195/79 | **+0.1490** [+0.0906,+0.1999] (`0.000`) | +0.5367 (`0.000`) | +0.0042 (`0.844`) | -0.1308 (`0.000`) |
|  |  | `bge_base` | 1195/79 | **+0.1855** [+0.1187,+0.2486] (`0.000`) | +0.4992 (`0.000`) | +0.0364 (`0.236`) | -0.1203 (`0.000`) |
|  |  | `e5_base` | 1195/79 | **+0.1931** [+0.1290,+0.2571] (`0.000`) | +0.4951 (`0.000`) | +0.0318 (`0.276`) | -0.1447 (`0.000`) |
|  |  | `gte_modernbert` | 1195/79 | **+0.1713** [+0.1106,+0.2397] (`0.000`) | +0.5262 (`0.000`) | +0.0362 (`0.132`) | -0.1308 (`0.000`) |
|  | `raw` | `minilm` | 1120/79 | **+0.0642** [+0.0153,+0.1104] (`0.004`) | +0.6984 (`0.000`) | -0.0028 (`0.916`) | -0.1463 (`0.000`) |
|  |  | `bge_base` | 1084/79 | **+0.0872** [+0.0327,+0.1429] (`0.004`) | +0.6817 (`0.000`) | +0.0044 (`0.884`) | -0.1497 (`0.000`) |
|  |  | `e5_base` | 836/79 | **+0.0944** [+0.0403,+0.1537] (`0.004`) | +0.6764 (`0.000`) | +0.0107 (`0.600`) | -0.1626 (`0.000`) |
|  |  | `gte_modernbert` | 1144/79 | **+0.1079** [+0.0529,+0.1704] (`0.000`) | +0.6879 (`0.000`) | -0.0001 (`0.988`) | -0.1523 (`0.000`) |
| `seantw_human` | `loto_cohort` | `minilm` | 5197/673 | **+0.0257** [-0.0042,+0.0539] (`0.108`) | +0.6221 (`0.000`) | +0.0472 (`0.000`) | -0.2363 (`0.000`) |
|  |  | `bge_base` | 5197/673 | **+0.0148** [-0.0163,+0.0433] (`0.312`) | +0.5917 (`0.000`) | +0.0701 (`0.000`) | -0.2818 (`0.000`) |
|  |  | `e5_base` | 5197/673 | **+0.0544** [+0.0239,+0.0840] (`0.000`) | +0.5522 (`0.000`) | +0.0848 (`0.000`) | -0.2905 (`0.000`) |
|  |  | `gte_modernbert` | 5197/673 | **+0.0233** [-0.0046,+0.0516] (`0.140`) | +0.6315 (`0.000`) | +0.0474 (`0.000`) | -0.2501 (`0.000`) |
|  | `raw` | `minilm` | 5196/673 | **+0.0258** [-0.0054,+0.0545] (`0.104`) | +0.6460 (`0.000`) | +0.0328 (`0.000`) | -0.2233 (`0.000`) |
|  |  | `bge_base` | 5196/673 | **-0.0062** [-0.0380,+0.0230] (`0.708`) | +0.7199 (`0.000`) | +0.0166 (`0.232`) | -0.2223 (`0.000`) |
|  |  | `e5_base` | 5195/673 | **+0.0005** [-0.0323,+0.0358] (`0.892`) | +0.7482 (`0.000`) | +0.0276 (`0.028`) | -0.1941 (`0.000`) |
|  |  | `gte_modernbert` | 5196/673 | **+0.0025** [-0.0313,+0.0434] (`0.888`) | +0.7170 (`0.000`) | -0.0021 (`0.888`) | -0.2097 (`0.000`) |
| `mallm_llm` | `loto_cohort` | `minilm` | 2353/200 | **+0.0101** [-0.0443,+0.0573] (`0.660`) | +0.8641 (`0.000`) | +0.0225 (`0.316`) | -0.0291 (`0.040`) |
|  |  | `bge_base` | 2393/200 | **-0.0114** [-0.0468,+0.0281] (`0.668`) | +0.8904 (`0.000`) | +0.0487 (`0.100`) | -0.0252 (`0.176`) |
|  |  | `e5_base` | 2395/200 | **-0.0170** [-0.0615,+0.0244] (`0.444`) | +0.8929 (`0.000`) | +0.0563 (`0.012`) | -0.0299 (`0.060`) |
|  |  | `gte_modernbert` | 2395/200 | **+0.0206** [-0.0285,+0.0664] (`0.372`) | +0.8223 (`0.000`) | +0.0101 (`0.680`) | -0.0512 (`0.000`) |
|  | `raw` | `minilm` | 2344/200 | **+0.0107** [-0.0373,+0.0579] (`0.740`) | +0.8688 (`0.000`) | +0.0243 (`0.280`) | -0.0306 (`0.028`) |
|  |  | `bge_base` | 2337/200 | **-0.0040** [-0.0307,+0.0321] (`0.832`) | +0.8838 (`0.000`) | +0.0480 (`0.136`) | -0.0337 (`0.036`) |
|  |  | `e5_base` | 2212/200 | **-0.0230** [-0.0654,+0.0187] (`0.272`) | +0.9035 (`0.000`) | +0.0543 (`0.000`) | -0.0326 (`0.048`) |
|  |  | `gte_modernbert` | 2392/200 | **+0.0292** [-0.0131,+0.0632] (`0.160`) | +0.8183 (`0.000`) | -0.0054 (`0.788`) | -0.0651 (`0.000`) |
| `werewolf` | `loto_corpus` | `minilm` | 67/4 | **+0.0004** [-0.2702,+0.4537] (`0.956`) | +0.8277 (`0.000`) | +0.1734 (`0.132`) | -0.1516 (`0.144`) |
|  |  | `bge_base` | 67/4 | **-0.1714** [-0.2530,+0.0233] (`0.056`) | +1.2015 (`0.000`) | +0.0543 (`0.008`) | +0.0826 (`0.092`) |
|  |  | `e5_base` | 67/4 | **+0.0340** [-0.0233,+0.1523] (`0.320`) | +0.8699 (`0.000`) | +0.0563 (`0.312`) | -0.0945 (`0.008`) |
|  |  | `gte_modernbert` | 67/4 | **+0.0253** [-0.1124,+0.2322] (`0.604`) | +0.8579 (`0.000`) | +0.1359 (`0.000`) | -0.1049 (`0.008`) |
|  | `raw` | `minilm` | 67/4 | **+0.0126** [-0.3153,+0.4895] (`0.732`) | +0.8213 (`0.000`) | +0.1767 (`0.084`) | -0.1506 (`0.124`) |
|  |  | `bge_base` | 67/4 | **-0.0632** [-0.2349,+0.0773] (`0.228`) | +1.0720 (`0.000`) | +0.0519 (`0.080`) | +0.0367 (`0.196`) |
|  |  | `e5_base` | 67/4 | **+0.0048** [-0.0365,+0.1798] (`0.696`) | +0.9499 (`0.000`) | +0.0334 (`0.416`) | -0.0438 (`0.008`) |
|  |  | `gte_modernbert` | 67/4 | **-0.0182** [-0.0910,+0.1724] (`0.548`) | +0.9544 (`0.000`) | +0.1081 (`0.000`) | -0.0538 (`0.000`) |
| `pooled_all_974` | `loto_corpus` | `minilm` | 9083/974 | **+0.0153** [-0.0088,+0.0381] (`0.196`) | +0.7367 (`0.000`) | +0.1105 (`0.000`) | -0.1279 (`0.000`) |
|  |  | `bge_base` | 9180/974 | **+0.0199** [-0.0046,+0.0460] (`0.100`) | +0.7379 (`0.000`) | +0.1523 (`0.000`) | -0.1413 (`0.000`) |
|  |  | `e5_base` | 9184/974 | **+0.0396** [+0.0169,+0.0625] (`0.004`) | +0.7197 (`0.000`) | +0.1699 (`0.000`) | -0.1600 (`0.000`) |
|  |  | `gte_modernbert` | 9187/974 | **+0.0232** [-0.0003,+0.0484] (`0.056`) | +0.7473 (`0.000`) | +0.1282 (`0.000`) | -0.1233 (`0.000`) |
|  | `raw` | `minilm` | 9060/974 | **+0.0126** [-0.0102,+0.0346] (`0.260`) | +0.7532 (`0.000`) | +0.0960 (`0.000`) | -0.1224 (`0.000`) |
|  |  | `bge_base` | 9017/974 | **-0.0087** [-0.0293,+0.0140] (`0.520`) | +0.8373 (`0.000`) | +0.0925 (`0.000`) | -0.0953 (`0.000`) |
|  |  | `e5_base` | 8643/974 | **-0.0129** [-0.0350,+0.0095] (`0.268`) | +0.8593 (`0.000`) | +0.0931 (`0.000`) | -0.0877 (`0.000`) |
|  |  | `gte_modernbert` | 9132/974 | **-0.0004** [-0.0217,+0.0250] (`0.972`) | +0.8151 (`0.000`) | +0.0761 (`0.000`) | -0.1009 (`0.000`) |

---

## 6. Honest Negatives: Everything That Failed, Weakened, or Reversed at Full Scale

1. **Static-weight proposition-rewording invariance (`hybrid_propA_vs_propB`) fails at full scale (`3–4/13` pooled vs. `7/13` on 25 traces)** — rescued by per-trace adaptive RMS scaling (Section 8).
2. **Cross-backbone agreement (`minilm vs bge_base`) holds `4/7` Tier-1 at calibrated leverage (`r = 0.0` AND `r = 0.266`), revealing a fundamental leverage tradeoff:** Only 4 descriptors (`procedural_score`, `effective_rank`, `orbiter_score`, `anchor_score`) form the cross-backbone Tier-1 core on pooled 975 traces (`4/13`, `+0.561` dense / `+0.572` at `r = 0.266`). Pushing `target_stance_ratio` to `0.45` forces cross-backbone to `7/7 (+0.783)` ONLY by letting the shared 1-D stance column overpower dense embeddings, which simultaneously collapses within-backbone `pA vs pB` to `2–3/13`.
3. **Calibrated `bge_base` does NOT beat `minilm` overall at full corpus scale** (`minilm` slightly edges `bge_base` pooled while running `5.28×` faster and collapsing factions nearly `2×` less often).
4. **Clean room-field weighting `trueAB_070` delivers zero net benefit over `gated` at full scale** (pooled `Δ rho = -0.001` to `-0.003`; retired in favor of `SilencePolicy.GATED`).
5. **Pre-hardening `bridge_score` was starved on 85%–99% of raw traces AND suffered a singleton-pole leakage bug (`584/975` leaks on MiniLM)** — fixed in `src/klens/geometry.py` via centered-delta simplex projection + `cosine_silhouette >= 0.15` (Section 8).
6. **`vortex_score` is unstable at full scale (`+0.45–+0.49` `D vs H_auto`, `+0.21–+0.28` `pA vs pB`, `+0.21–+0.24` cross-backbone)** and is classified as Tier-3 experimental.
7. **Human deliberation cohorts (`689/974` = 70.7% of corpus) show ZERO causal time-asymmetric echo and ZERO universal `basin_pull` effect** (`seantw_human` `fwd - rev = -0.0011` to `-0.0018`; `fwd - cross_placebo ≈ 0`, `p = 0.24–0.43`; `basin_pull` null on 3/4 backbones).
8. **DeBERTa NLI scoring dominates cold full-corpus wall-clock cost (`50.0 min` for `77,992` pairs)**, making disk caching essential for recurring regression checks.

---

## 7. Runtime, Resource Footprint & Recurring Calibration Cost

| Stage / Component | Scope | Wall Time | Throughput | Artifact Size |
| :--- | :--- | :---: | :---: | :---: |
| **Stage 1: Corpus Inventory & Dedup** | 984 attempted → 975 loaded | `0.3s` | — | 16.5 MB |
| **Stage 2a: Dense `minilm`** | 19,334 uniq texts (`384d`) | **`125.2s`** (2.1m) | 154.4 texts/s | 35.5 MB |
| **Stage 2a: Dense `bge_base`** | 19,334 uniq texts (`768d`) | **`661.8s`** (11.0m) | 29.2 texts/s | 70.9 MB |
| **Stage 2a: Dense `e5_base`** | 19,334 uniq texts (`768d`) | **`689.8s`** (11.5m) | 28.0 texts/s | cached |
| **Stage 2a: Dense `gte_modernbert`** | 19,334 uniq texts (`768d`) | **`1057.6s`** (17.6m) | 18.3 texts/s | cached |
| **Stage 2b: Shared DeBERTa NLI Pass** | 77,992 uniq pairs | **`3059.6s`** (51.0m) | 26.0 pairs/s | 0.8 MB |
| **Stage 3: Suite B Geometry & Agreement** | 39,000 geometry runs | **`676.6s`** (11.3m) | 57.6 runs/s | ~40 MB |
| **Stage 4: Suite A Echo, Placebos, OLS** | 974 traces × 4 BBs × 3 centerings | **`113.4s`** (1.9m) | 103.0 tr-arms/s | 1.4 MB |
| **GRAND TOTAL (Cold 4-Backbone Run)** | **All 4 BBs + Full NLI + A & B** | **`6384.4s`** (**106.4 min**) | — | **\$0 API cost** |

---

## 8. Post-Hardening Canonical Verification & `target_stance_ratio` Sensitivity Sweep

Following the pre-hardening benchmark (Sections 1–7), KLens was hardened in commit `04c8f52` across `src/klens/state.py`, `src/klens/encoders.py`, `src/klens/geometry.py`, and `src/klens/calibration/`. **The shipped-code numbers in Section 8.2 are canonical for KLens**; Section 8.1 preserves the pre-hardening geometry ablation (`per_trace_rms_ablation.json`) for exact provenance.

### 8.1 Pre-Hardening Geometry Ablation (`per_trace_rms_ablation.json` — Prior to Centered-Delta `bridge_score` & `t_prev_sp`)

> **Record reconciliation:** This table ran on pre-`04c8f52` `geometry.py`, where BGE's `bridge_score` passed (`+0.792`) over only `~61` non-collapsed raw traces (`7.1%`), yielding `9/13 (+0.756)` on BGE and `8/13 (+0.761)` on MiniLM. On shipped `04c8f52`, centered-delta `bridge_score` expanded BGE applicability **4.4×** (`69 -> 303` traces) and MiniLM **2.3×** (`144 -> 337`), pulling `bridge_score` `pA vs pB` below the 80% bar on that wider pool (`9/13 -> 8/13` on BGE) and shifting the 13-descriptor mean to the canonical shipped **`8/13 (+0.749)`** MiniLM / **`8/13 (+0.743)`** BGE (both `T1 7/7`).

| Backbone | Cohort (`M`) | Static Corpus `w_st` `pA vs pB` | Pre-Ship Per-Trace RMS `0.266` `pA vs pB` (Tier-1) | Pre-Ship Per-Trace RMS `0.200` `pA vs pB` (Tier-1) | Achieved `r_pA` (`0.266`) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `minilm` | `institutional_human` (16) | 10/13 (+0.765) | 9/13 (+0.740, T1 7/7 +0.842) | 11/13 (+0.822, T1 7/7) | `0.263` |
|  | `negotiation` (79) | 8/13 (+0.747) | 11/13 (+0.864, T1 7/7 +0.934) | 12/13 (+0.916, T1 7/7) | `0.085` |
|  | `seantw_human` (673) | 4/13 (+0.603) | 9/13 (+0.753, T1 7/7 +0.876) | 9/13 (+0.835, T1 7/7) | `0.262` |
|  | `mallm_llm` (200) | 5/13 (+0.584) | 11/13 (+0.771, T1 7/7 +0.833) | 12/13 (+0.853, T1 7/7) | `0.265` |
|  | `pooled_all_975` (975) | 3/13 (+0.613) | 8/13 (+0.760, T1 7/7 +0.871) | 10/13 (+0.841, T1 7/7) | `0.248` |
| `bge_base` | `institutional_human` (16) | 11/13 (+0.753) | 9/13 (+0.745, T1 7/7 +0.810) | 12/13 (+0.831, T1 7/7) | `0.266` |
|  | `negotiation` (79) | 8/13 (+0.777) | 10/13 (+0.869, T1 7/7 +0.944) | 12/13 (+0.922, T1 7/7) | `0.087` |
|  | `seantw_human` (673) | 3/13 (+0.599) | 8/13 (+0.751, T1 7/7 +0.868) | 10/13 (+0.838, T1 7/7) | `0.262` |
|  | `mallm_llm` (200) | 5/13 (+0.560) | 10/13 (+0.746, T1 7/7 +0.814) | 12/13 (+0.829, T1 7/7) | `0.265` |
|  | `pooled_all_975` (975) | 3/13 (+0.607) | 9/13 (+0.756, T1 7/7 +0.861) | 10/13 (+0.841, T1 7/7) | `0.249` |

### 8.2 Canonical Shipped (`04c8f52`) Verification & `target_stance_ratio` Sensitivity Sweep (All 975 Traces)

Sweeping `target_stance_ratio` across `{0.000, 0.150, 0.200, 0.266, 0.350, 0.450}` on the **shipped `InteractionState` + centered-delta `bridge_score` + `klens.calibration.evaluate_descriptor_pair` code path** (`python3 -m scripts.benchmarks.verify_per_trace_rms --mode sweep`, `425.8s`, `0/975` bridge leaks on both backbones) establishes both the plateau stability around `0.266` (carried from MiniLM's pre-existing `stance_weight=0.75` on the 25-trace pilot, never tuned on 975 traces) and the exact stance-signal vs. invariance Pareto curve:

| `target_stance_ratio` | `minilm` `D vs H` (T1) | `minilm` `pA vs pB` (T1) | `bge` `D vs H` (T1) | `bge` `pA vs pB` (T1) | Cross-BB `minilm vs bge` `pA` (T1) | Stance Var% | `PC1 |corr|` (`Δ` vs dense) | `Spk |ρ|` (`Δ`) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0.000` *(pure dense)* | — | — | — | — | 4/13 (+0.561, T1 4/7 +0.718) | `0.0%` | `0.3063` (`+0.000`) | `0.5599` (`+0.000`) |
| `0.150` | 13/13 (+0.925, T1 7/7) | 13/13 (+0.896, T1 7/7) | 13/13 (+0.927, T1 7/7) | 13/13 (+0.901, T1 7/7) | 4/13 (+0.562, T1 4/7 +0.722) | `2.0%` | `0.3408` (`+0.0345`) | `0.5818` (`+0.0219`) |
| `0.200` | 12/13 (+0.876, T1 7/7) | 9/13 (+0.833, T1 7/7) | 12/13 (+0.875, T1 7/7) | 9/13 (+0.830, T1 7/7) | 4/13 (+0.566, T1 4/7 +0.723) | `3.6%` | `0.3711` (`+0.0648`) | `0.5950` (`+0.0351`) |
| **`0.266`** | **10/13 (+0.810, T1 7/7)** | **8/13 (+0.749, T1 7/7)** | **10/13 (+0.799, T1 7/7)** | **8/13 (+0.743, T1 7/7)** | 4/13 (+0.572, T1 4/7 +0.736) | `6.1%` | `0.4345` (`+0.1282`) | `0.6310` (`+0.0711`) |
| `0.350` | 6/13 (+0.727, T1 5/7) | 7/13 (+0.644, T1 7/7) | 6/13 (+0.717, T1 5/7) | 6/13 (+0.646, T1 6/7) | 6/13 (+0.599, T1 6/7 +0.751) | `10.0%` | `0.5473` (`+0.2410`) | `0.6987` (`+0.1388`) |
| `0.450` | 6/13 (+0.646, T1 5/7) | 3/13 (+0.552, T1 3/7) | 4/13 (+0.633, T1 4/7) | 2/13 (+0.553, T1 2/7) | 7/13 (+0.632, T1 7/7 +0.783) | `15.4%` | `0.6723` (`+0.3660`) | `0.7743` (`+0.2144`) |

**Three findings settled by the shipped sensitivity sweep:**
1. **Broad plateau `[0.150, 0.266]`, sharp cliff at `0.350`:** Across `[0.150, 0.266]`, BOTH `D vs H_auto` and `pA vs pB` hold `7/7` Tier-1 simultaneously on both `minilm` and `bge_base`. At `0.350`, `D vs H_auto` immediately drops to `5/7` Tier-1 (`6/13`) on both backbones and `seantw_human` `pA vs pB` breaks to `4/7`; at `0.450`, `pA vs pB` collapses to `2–3/13` (reproducing the pre-RMS static-weight overshoot failure). **`0.266` sits at the upper knee of the safe plateau**, delivering `+0.128` pooled PC1 stance alignment (`+0.307` on `institutional_human`: `0.265 -> 0.572`) while preserving `7/7` pooled Tier-1 invariance. (`0.200` is a clean conservative alternative with `9/13` `pA vs pB` and `7/7` Tier-1 on every individual cohort including `institutional_human`, at half the institutional PC1 lift: `+0.112`.)
2. **No simultaneous `7/7` within-backbone AND `7/7` cross-backbone operating point exists:** At calibrated `r = 0.266`, cross-backbone `minilm vs bge_base` (`hybrid_propA`) holds **`4/7` Tier-1 (`+0.736`)** pooled (`6/7` on `negotiation`), matching the `4` pure-dense core descriptors (`procedural_score`, `effective_rank`, `anchor_score`, `orbiter_score`). Cross-backbone only hits `7/7 (+0.783)` at `r = 0.450` overshoot — confirming that the earlier static-weight `7/7 (+0.781)` cross-backbone jump came from overscaled stance dominance (`~0.41–0.45`) on `seantw_human`, not calibrated leverage.
3. **Evaluator note (`top-1` strictness on `N > 8`):** `klens.calibration.evaluate_descriptor_pair` checks strict `top-1` (`argmax`) speaker agreement for all `N` (stricter than legacy `stage3_suite_b`'s `top-2` rule for `N > 8`), which affects only `institutional_human` (`N=10..25`, `16/975` traces) while matching `stage3_suite_b` to within `±0.005` on pooled `975` traces.

### 8.3 Pre-Hardening vs. Canonical Shipped (`04c8f52`) Summary Checklist

| Verification Check | Pre-Hardening Baseline | Canonical Shipped (`04c8f52`) |
| :--- | :---: | :---: |
| `bridge_score` singleton-pole leaks when `bridge_applicable == False` (`minilm` / `bge_base`) | `584/975` / `509/975` | **`0/975` / `0/975`** |
| `bridge_score` applicability rate on raw dense embeddings (`minilm` / `bge_base`) | `144/975` (14.8%) / `69/975` (7.1%) | **`337/975` (34.6%) / `303/975` (31.1%)** |
| `minilm` `dense_vs_hybrid_auto` (975 traces, `r = 0.266`) | `10/13 (+0.818, T1 7/7)` | **`10/13 (+0.810, T1 7/7)`** (`bridge`: PASS `+0.782`) |
| `minilm` `hybrid_propA_vs_propB` (975 traces, `r = 0.266`) | `3/13 (+0.613, T1 3/7)` | **`8/13 (+0.749, T1 7/7)`** |
| `bge_base` `dense_vs_hybrid_auto` (975 traces, `r = 0.266`) | `10/13 (+0.810, T1 7/7)` | **`10/13 (+0.799, T1 7/7)`** (`bridge`: PASS `+0.794`) |
| `bge_base` `hybrid_propA_vs_propB` (975 traces, `r = 0.266`) | `3/13 (+0.607, T1 3/7)` | **`8/13 (+0.743, T1 7/7)`** |
| Cross-backbone `minilm vs bge_base` (`dense` / `hybrid_propA` at `r = 0.266`) | `4/13 (+0.540, T1 4/7)` / `7/13*` *(overshoot)* | **`4/13 (+0.561, T1 4/7)` / `4/13 (+0.572, T1 4/7)`** |
| Cross-backbone `minilm vs bge_base` raw dense `bridge_score` | `+0.128` (`n=25`) | **`+0.403`** (`n=212`, strict) |
| ONNX `OnnxDenseTextEncoder(backbone='minilm', precision='fp32')` batch invariance | `int8` padding jitter `~1e-3` | **`max_diff = 0.00e+00`, `cos = 1.00000000`** |

