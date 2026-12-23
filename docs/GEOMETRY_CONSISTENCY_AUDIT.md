# Layer 2 Geometric Descriptors — Multi-Embedding, Proposition-Sensitivity & Self-Calibration Audit

Interactive Workbench (`klens ui`): Use **`03 · Compare → Same Trace · Two Configs`** (encoder/proposition/threshold diffs) and **`04 · Calibrate`** (multi-backbone C4 calibration) — see [**docs/REPLICATION_GUIDE.md**](REPLICATION_GUIDE.md).  
Batch script (CLI equivalent): [`scripts/calibrate_geometry_consistency.py`](../scripts/calibrate_geometry_consistency.py)  
Raw data artifact: [`research/replication_data/geometry_consistency.json`](../research/replication_data/geometry_consistency.json)

> **Provisional Sample-Size Caveat:** This audit spans **5 traces (`53` speaker slots)**. Several verdicts turn on a single trace; treat pass/fail labels as provisional until the trace count scales to $N \ge 50$ cached corpora, and inspect the per-trace numbers in `geometry_consistency.json` rather than summary verdicts alone.

## 1. Benchmark Design & Calibration Bar

Evaluated all 14 continuous Layer 2 per-speaker descriptors and room-level geometry flags (`polytope_topology`, `shear`, `limit_cycle`) across **5 real multi-agent traces** after auditing all 15 Layer 2 primitives against silent-speaker carry-forward contamination:

| Trace | File | Rounds ($T$) | Speakers ($N$) | Explicit Proposition A | Contested / Reworded Proposition B |
| :--- | :--- | :---: | :---: | :--- | :--- |
| Lincoln-Douglas (1858) | `samples/debate_lincoln_douglas_1858.json` | 5 | 3 | *Territories may lawfully exclude slavery prior to statehood through local legislation.* | *The federal government must restrict the spread of slavery across American territories.* |
| FOMC Aug 2011 | `samples/fomc_monetary_policy_aug2011.json` | 5 | 25 | *The Federal Reserve should announce explicit calendar-based forward guidance to keep interest rates exceptionally low.* | *Additional monetary policy accommodation is warranted despite inflation risks.* |
| SCOTUS *Bruen* | `samples/scotus_bruen_oral_argument.json` | 6 | 12 | *The Second Amendment guarantees a right to carry firearms in public for self-defense without showing special need.* | *States may restrict public carry of handguns using discretionary proper-cause licensing standards.* |
| Baldwin-Buckley (1965) | `samples/debate_baldwin_buckley_1965.json` | 5 | 5 | *The American Dream is at the expense of the American Negro.* | *American institutions provide equal opportunity and progress for Black citizens.* |
| Boardroom Deadlock | `samples/boardroom_deadlock_polarization.jsonl` | 4 | 8 | *We should migrate our core workloads to public cloud infrastructure.* | *Data sovereignty, security compliance, and cost predictability require keeping core infrastructure on-premises.* |

**Calibration criteria (strict bar):**
- **Continuous rank consistency:** Spearman $\rho \ge 0.50$ on at least **4 / 5** traces.
- **Headline call survival:** Exact argmax match ($N \le 8$) or top-2 set overlap ($N > 8$, FOMC and SCOTUS) on at least **3 / 5** traces.
- **Signed trace-level consistency** (`radial_velocity`, `spiral_score`): Sign agreement on trace-level mean on at least **4 / 5** traces.
- All failures are reported individually by name; traces where both encoders yield identically zero vectors across all speakers are flagged explicitly as `0/0` (`SPARSE_INACTIVE`).

---

## 2. Four-Way Consistency Results (Post Carry-Forward Audit)

### 2.1 TF-IDF (`d=30`, Lexical Geometry) vs. Hybrid ONNX (`proposition=None`, Semantic Geometry)

| Descriptor | Family | Verdict | $\rho \ge 0.5$ | Top-Spk Agree | Sign Agree | Mean $\rho$ | `0/0` Traces |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `procedural_score` | relational | **PASS** | 5/5 | 3/5 | — | `0.896` | 0 |
| `anchor_score` | motion | **PASS** | 4/5 | 3/5 | — | `0.639` | 0 |
| `effective_rank` | relational | **PASS** | 4/5 | 3/5 | — | `0.603` | 0 |
| `orbiter_score` | motion | **FAIL** | 2/5 | 3/5 | — | `0.467` | 0 |
| `shadow_score` | relational | **FAIL** | 2/5 | 3/5 | — | `0.406` | 0 |
| `spiral_score` | motion | **FAIL** | 2/5 | 1/5 | 5/5 | `0.383` | 0 |
| `radial_velocity` | motion | **FAIL** | 1/5 | 1/5 | 5/5 | `0.377` | 0 |
| `satellite_score` | motion | **FAIL** | 1/5 | 3/5 | — | `0.348` | 0 |
| `vortex_score` | relational | **FAIL** | 2/5 | 1/5 | — | `0.263` | 0 |
| `pendulum_score` | relational | **FAIL** | 1/5 | 3/5 | — | `0.220` | 0 |
| `bridge_score` | relational | **FAIL** | 2/5 | 1/5 | — | `0.063` | 0 |
| `wedge_score` | relational | **FAIL** | 0/5 | 0/5 | — | `-0.042` | 0 |
| `reframer_score` | relational | **FAIL** | 1/5 | 1/5 | — | `-0.072` | 0 |
| `goalpost_score` | relational | **SPARSE_INACTIVE** | 0/5 | 0/5 | — | `n/a` | 5 |

### 2.2 Dense ONNX (`MiniLM-384`) vs. Hybrid ONNX (`proposition=None`, auto-anchor)

| Descriptor | Family | Verdict | $\rho \ge 0.5$ | Top-Spk Agree | Sign Agree | Mean $\rho$ | `0/0` Traces |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `procedural_score` | relational | **PASS** | 5/5 | 5/5 | — | `0.995` | 0 |
| `effective_rank` | relational | **PASS** | 5/5 | 5/5 | — | `0.994` | 0 |
| `orbiter_score` | motion | **PASS** | 5/5 | 5/5 | — | `0.971` | 0 |
| `bridge_score` | relational | **PASS** | 5/5 | 5/5 | — | `0.948` | 0 |
| `anchor_score` | motion | **PASS** | 5/5 | 5/5 | — | `0.933` | 0 |
| `radial_velocity` | motion | **PASS** | 5/5 | 5/5 | 5/5 | `0.863` | 0 |
| `spiral_score` | motion | **PASS** | 5/5 | 5/5 | 5/5 | `0.863` | 0 |
| `reframer_score` | relational | **PASS** | 4/5 | 4/5 | — | `0.835` | 0 |
| `pendulum_score` | relational | **PASS** | 4/5 | 4/5 | — | `0.822` | 0 |
| `satellite_score` | motion | **PASS** | 4/5 | 4/5 | — | `0.806` | 0 |
| `wedge_score` | relational | **PASS** | 4/5 | 4/5 | — | `0.770` | 0 |
| `shadow_score` | relational | **PASS** | 4/5 | 4/5 | — | `0.542` | 0 |
| `vortex_score` | relational | **FAIL** | 3/5 | 4/5 | — | `0.515` | 0 |
| `goalpost_score` | relational | **SPARSE_INACTIVE** | 0/5 | 0/5 | — | `n/a` | 5 |

**Takeaway 1 (Lexical vs. Semantic Geometry):** **12/13** active descriptors pass cleanly between `OnnxDenseTextEncoder` and `HybridSemanticStanceEncoder(proposition=None)` ($\bar{\rho} = 0.542$ to $0.995$; `vortex_score` sits at `3/5` $\rho$, `4/5` top-speaker after restricting 2D angular momentum strictly to spoken rounds), whereas only **3/13** (`procedural_score`, `anchor_score`, `effective_rank`) survive crossing into 30-dim TF-IDF. Accordingly, KLens labels `--encoder tfidf` / `tfidf-300` geometry output explicitly as **lexical geometry** in docs and CLI help; use `--encoder dense` or `--encoder hybrid` for semantic Layer 2 geometry.

### 2.3 Proposition Sensitivity: `hybrid_auto (None)` vs. `hybrid_propA`, and `hybrid_propA` vs. `hybrid_propB`

| Descriptor | `auto` vs. `propA` Verdict | `auto` vs. `propA` ($\rho\ge 0.5$ / top / $\bar{\rho}$) | `propA` vs. `propB` Verdict | `propA` vs. `propB` ($\rho\ge 0.5$ / top / $\bar{\rho}$) |
| :--- | :--- | :---: | :--- | :---: |
| `procedural_score` | **PASS** | 5/5 · 5/5 · `0.974` | **PASS** | 5/5 · 4/5 · `0.964` |
| `effective_rank` | **PASS** | 5/5 · 4/5 · `0.901` | **PASS** | 4/5 · 3/5 · `0.813` |
| `anchor_score` | **PASS** | 5/5 · 4/5 · `0.792` | **PASS** | 5/5 · 4/5 · `0.775` |
| `bridge_score` | **PASS** | 5/5 · 5/5 · `0.785` | **PASS** | 4/5 · 4/5 · `0.743` |
| `pendulum_score` | **PASS** | 4/5 · 4/5 · `0.554` | **PASS** | 4/5 · 3/5 · `0.680` |
| `radial_velocity` | **PASS** | 4/5 · 3/5 · `0.696` (sign 4/5) | **PASS** | 4/5 · 5/5 · `0.525` (sign 4/5) |
| `orbiter_score` | **PASS** | 4/5 · 5/5 · `0.814` | **FAIL** | 4/5 · **2/5** · `0.562` |
| `spiral_score` | **PASS** | 4/5 · 3/5 · `0.672` (sign 4/5) | **FAIL** | **3/5** · 4/5 · `0.462` (sign 4/5) |
| `wedge_score` | **PASS** | 4/5 · 3/5 · `0.745` | **FAIL** | **3/5** · **2/5** · `0.460` |
| `vortex_score` | **PASS** | 4/5 · 4/5 · `0.594` | **FAIL** | **2/5** · **1/5** · `0.316` |
| `reframer_score` | **FAIL** | **3/5** · 3/5 · `0.482` | **FAIL** | **3/5** · 4/5 · `0.564` |
| `shadow_score` | **FAIL** | **3/5** · 3/5 · `0.401` | **FAIL** | **3/5** · **1/5** · `0.482` |
| `satellite_score` | **FAIL** | **3/5** · 3/5 · `0.588` | **FAIL** | **2/5** · 3/5 · `0.390` |
| `goalpost_score` | **SPARSE_INACTIVE** | 0/0 (all 5 traces) | **SPARSE_INACTIVE** | 0/0 (all 5 traces) |

**Takeaway 2 (Proposition Framing Asymmetry):** Choosing `--proposition` chooses a framing with measurable geometric consequences. Because `HybridSemanticStanceEncoder` appends `0.75 * s_NLI` (~36% of vector energy) and DeBERTa-v3 NLI entailment/contradiction is asymmetric under polarity reversal (`propA` vs. `propB`), **7/13** active descriptors fail under contested rewording (`orbiter_score`, `spiral_score`, `wedge_score`, `vortex_score`, `reframer_score`, `shadow_score`, `satellite_score`), while **6/13** pass cleanly—including `bridge_score` (`4/5` $\rho$, `4/5` top, $\bar{\rho} = 0.743$) once silent 1-turn carry-forward ghosts were removed. Conversely, `proposition=None` (symmetric Round-1 opposing anchors `0.5 * (s_pos - s_neg)`) passes **12/13** against pure MiniLM dense and **10/13** against `propA`, making `proposition=None` the neutral default baseline for emergent/contested debates.

**Takeaway 3 (`goalpost_score` Calibration Caveat):** `goalpost_score` was `0/0` (`SPARSE_INACTIVE`) across all 5 sample traces. Either these five transcripts contain no genuine goalpost-shifting behavior or the detector requires a known positive real-world trace before it can be calibrated beyond synthetic planted unit tests (`test_moving_goalposts_overton_shadow_and_pendulum`).

---

## 3. Silent Carry-Forward Audit & Root-Cause Fixes

All 15 Layer 2 primitives in [`src/klens/geometry.py`](../src/klens/geometry.py) were audited against `apply_silent_speaker_carry_forward` contamination and locked behind regression test `test_silent_carry_forward_speaker_not_anchor`:

1. **Observed-speech gating across all motion & dynamic descriptors:** Silent carry-forward holds frozen round vectors constant while peers move, which previously fabricated `anchor_score=1.0` for 1-turn speakers (`Luecke` on FOMC, `Brian H. Fletcher` on SCOTUS), fake `radial_velocity`, fake `satellite_slope`, stale `reframer_score` credit, and 1-turn `bridge_score` winners. All motion/dynamic transitions (`anchor`, `radial_velocity`, `orbiter`, `spiral`, `satellite`, `bridge`, `reframer`, `shadow`, `vortex`) now gate strictly on observed `spoken_mask` transitions (`>= 2` spoken rounds).
2. **Unit-sphere tangential baseline on `Orbiter`:** Gating display `Orbiter` on sustained angular circulation + stable radius (and round-shuffled null $Z_{\text{null}} \ge 1.65$ in `adaptive` mode) eliminated the 91% (`48/53`) spherical false-positive saturation.
3. **Adaptive multi-cluster poles for `Convex Bridge` / `Shear`:** Sourcing multi-member poles from `compute_multi_cluster_residuals` recovered the 4-vs-4 `boardroom_deadlock` split (`mm=2`), 5 FOMC blocs (`mm=5`), and 3 SCOTUS coalitions (`mm=3`) while returning `bridge_status="not_applicable"` on 3-speaker Lincoln-Douglas (`mm=0`).

---

## 4. Self-Calibrating (`adaptive`) vs. Legacy (`fixed`) Display Thresholds

KLens defaults to `threshold_mode="adaptive"` (retaining `--threshold-mode fixed` for exact static-threshold replication). Every speaker profile reports raw continuous scores alongside within-trace `score_percentiles`, `mad_z_scores`, and `null_z_scores` (40 round-order permutations on the same state tensor $Z$).

### Tag Firing Rates Across All 53 Speaker Slots (5 Traces)

| Layer 2 Display Tag | `hybrid_auto` (`adaptive`) | `hybrid_auto` (`fixed`) | `tfidf` (`adaptive`) | `dense` (`adaptive`) | `propA` (`adaptive`) | `propB` (`adaptive`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `Anchor` | **3** | 0 | 5 | 3 | 2 | 2 |
| `Convex Bridge` | **4** | 0 | 4 | 4 | 3 | 3 |
| `Satellite` | **8** | 4 | 6 | 5 | 5 | 3 |
| `Procedural Facilitator` | **6** | 1 | 5 | 6 | 6 | 6 |
| `Converger` | **4** | 3 | 2 | 3 | 5 | 3 |
| `Diverger` | **8** | 8 | 10 | 9 | 6 | 6 |
| `Orbiter` | **11** | 4 | 9 | 9 | 5 | 11 |
| `Spiral In` | **5** | 4 | 3 | 3 | 5 | 3 |
| `Spiral Out` | **8** | 8 | 10 | 10 | 7 | 6 |
| `Agenda Reframer` | **11** | 1 | 10 | 10 | 10 | 10 |
| `Wedge Splitter` | **6** | 3 | 7 | 6 | 6 | 6 |
| `Overton Shadow` | **10** | 2 | 11 | 12 | 13 | 8 |
| `Pendulum` | **1** | 0 | 4 | 1 | 0 | 1 |

**Why `adaptive` (top-decile/null + empirical floor) works on real transcripts:**
- Pure `fixed` synthetic cutoffs stayed silent (`0/53`) on `Anchor` and `Convex Bridge` across all 5 real transcripts even though continuous rankings agreed at $\bar{\rho} = 0.933$ and $0.948$.
- `adaptive` cleanly recovers historically legible room leaders—`Anchor`: **Abraham Lincoln** (Lincoln-Douglas), **Sonia Sotomayor** (all 4 semantic SCOTUS runs), **Mr. Heycock** (all 5 Baldwin-Buckley runs); `Convex Bridge`: **Williams** (FOMC) and **Stephen G. Breyer** (SCOTUS)—while the empirical floor prevents false positives on flat/high-movement rooms (`boardroom_deadlock` returns `Anchor: None` across all 4 semantic runs).

---

## 5. Full-Corpus Scale Audit (975 Unique Deliberations × 4 ONNX Backbones) & Shipped Hardening

Following the provisional 5-trace audit above, KLens was benchmarked across all **975 unique deliberations** in the library (`673` `seantw_human`, `200` `mallm_llm`, `79` `negotiation`, `16` `institutional_human`, `4` `werewolf`, `3` `synthetic_samples`; `9` overlapping/superseded excerpts deduplicated with zero silent exclusions) across **4 pretrained ONNX backbones** (`all-MiniLM-L6-v2`, `bge-base-en-v1.5`, `e5-base-v2`, `gte-modernbert-base`). See [`docs/FULL_CORPUS_BENCHMARK_REPORT.md`](FULL_CORPUS_BENCHMARK_REPORT.md), [`docs/MULTI_BACKBONE_BENCHMARK_REPORT.md`](MULTI_BACKBONE_BENCHMARK_REPORT.md), [`docs/SILENCE_POLICY_AND_HAWKES_AUDIT.md`](SILENCE_POLICY_AND_HAWKES_AUDIT.md), and [`docs/ARCHITECTURE_ADR.md`](ARCHITECTURE_ADR.md) for the complete benchmark reports, reproducible scripts (`scripts/run_full_corpus_benchmark.py`), and architectural decisions.

### 5.1 Four Empirical Corrections That Shipped Directly Into Code
1. **Per-trace adaptive RMS stance scaling (`src/klens/encoders.py`):** Hardcoded `stance_weight = 0.75` over-weighted narrow-cone encoders (`e5-base`), and even a static corpus-calibrated `w_st` drifted `2.3×` across cohorts (overshooting `seantw` explicit propositions by `1.56×` and collapsing pooled `propA vs propB` to `3/13, +0.613`). Switching `HybridSemanticStanceEncoder` default to **`stance_calibration="per_trace_rms"`** (`target_stance_ratio=0.266`, `stance_std_floor=0.05`, `max_stance_scale=2.5`, carried from MiniLM's 25-trace pilot leverage) rescued canonical shipped pooled 975-trace `propA vs propB` to **`8/13 (+0.749, Tier-1 7/7)`** on MiniLM and **`8/13 (+0.743, Tier-1 7/7)`** on BGE-base (pre-hardening geometry ablation was `8/13 +0.761` / `9/13 +0.756` prior to centered-delta `bridge_score` expanding BGE applicability 4.4×). A 6-point shipped sensitivity sweep (`r ∈ {0.0, 0.15, 0.20, 0.266, 0.35, 0.45}`) confirmed `[0.15, 0.266]` is a stable `7/7` within-backbone Tier-1 plateau with a sharp cliff at `0.35` (`D vs H` drops `7/7 -> 5/7`), while `0.266` maximizes PC1 stance alignment (`+0.128` pooled, `+0.307` institutional) on that plateau (`stance_calibration="fixed"` retained for replication).
2. **Centered-delta simplex `bridge_score` + strict `not_applicable` separation (`src/klens/geometry.py`):** Fixed the line-515 singleton-pole leak (`0/975` leaks verified across MiniLM & BGE, down from `584/975` & `509/975`) and replaced uncentered raw-cone NNLS + fixed `0.60/0.65` cosine clustering with affine-invariant centered-delta simplex projection (`cosine_silhouette >= 0.15` pole discovery). Across all 975 traces, raw applicability equalized across backbones (`minilm` `34.6%`, `bge-base` `31.1%`, `e5-base` `33.2%`, up from `0.4%` on E5), `D-vs-H` passed (`+0.782` MiniLM, `+0.794` BGE), and raw `minilm vs bge` cross-backbone agreement jumped from `+0.128 (n=25)` to `+0.403 (n=212)` strict (`+0.576` on non-degenerate active pairs).
3. **Immutable `InteractionState` & `v_i` anchoring (`src/klens/state.py`, `src/klens/geometry.py`):** `Z_cf` is read-only; ego-motion `v_i` and `wedge_score` anchor strictly to `t_prev_sp`. Clean room-field centroid decay (`trueAB_070`) showed zero net benefit over `gated` at 975-trace scale (`-0.001` to `-0.003`), so `SilencePolicy.GATED` stays default on evidence.
4. **Pluggable ONNX presets & FP32 batch-invariance (`src/klens/encoders.py`):** Default `minilm` (`all-MiniLM-L6-v2`) is justified on accuracy, `5.3×` CPU speed, `23 MB` size, and lower faction collapse; `bge-base`, `e5-base`, and `gte-modernbert` are first-class presets with config-driven `pooling`, `pad_id`, `prefix`, and **`precision="fp32"`** (strictly eliminating int8 `DynamicQuantizeLinear` batch-neighbor coupling).

### 5.2 Empirical Descriptor Tier Registry (`klens.calibration.DESCRIPTOR_REGISTRY`)
- **Pure-Dense Cross-Backbone Tier-1 Core (`4` descriptors):** `procedural_score`, `effective_rank`, `anchor_score`, `orbiter_score` — pass both within-backbone AND cross-backbone (`minilm vs bge-base`) agreement on pure dense embeddings (`r = 0.0`) and at calibrated per-trace RMS (`r = 0.266`, `4/7` cross-backbone pooled, `6/7` on `negotiation`).
- **Within-Backbone Hybrid Tier-1 Core (`3` additional descriptors, forming the `7/7` within-backbone Tier-1 core):** `radial_velocity`, `spiral_score`, `shadow_score` — pass `7/7` within-backbone across `dense_vs_hybrid_auto` (`+0.87–+0.89`) and `hybrid_propA_vs_propB` across the `[0.15, 0.266]` per-trace RMS plateau (`+0.86–+0.87`). Note: cross-backbone `minilm vs bge-base` reaches `7/7 (+0.783)` only at `r = 0.45` stance overshoot (where `pA vs pB` collapses to `2–3/13`), establishing a clean leverage tradeoff rather than a simultaneous `7/7` cross-backbone + `7/7` within-backbone point.
- **Tier-2 / Tier-3 Sensitive (`7` descriptors):** `pendulum_score`, `wedge_score`, `reframer_score`, `satellite_score`, `bridge_score` (applicability-gated; high consistency where `bridge_applicable == True`), `vortex_score` (fragile to 2D PCA plane rotation), and `goalpost_score` (sparse).
- **Causal Echo & Placebos (`klens.calibration.placebos`):** Under LOTO global cone-centering (never per-trace centering, which algebraically forces negative future inner products), human cohorts (`689/974` traces) show null time-asymmetric echo and null excess over same-motion placebos across all 4 backbones; Hawkes/Echo and basin-conditional silence policies remain retired, while `analyze_agenda_provenance()` supports cross-trace agenda-setting analysis.
