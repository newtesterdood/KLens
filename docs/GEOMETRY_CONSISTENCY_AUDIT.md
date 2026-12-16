# Layer 2 Geometric Descriptors — Multi-Embedding & Proposition-Sensitivity Audit

Reproducible script: [`scripts/calibrate_geometry_consistency.py`](../scripts/calibrate_geometry_consistency.py)
Raw data artifact: [`research/replication_data/geometry_consistency.json`](../research/replication_data/geometry_consistency.json)

## 1. Benchmark Design & Calibration Bar

Evaluated all 14 continuous Layer 2 per-speaker descriptors (5 new motion/room primitives + 9 existing relational/topology primitives) and room-level geometry flags (`polytope_topology`, `shear`, `limit_cycle`) across **5 real multi-agent traces** (`53` total speaker slots):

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

## 2. Four-Way Consistency Results

### 2.1 TF-IDF (`d=30`) vs. Hybrid ONNX (`proposition=None`, auto-anchor)

| Descriptor | Family | Verdict | $\rho \ge 0.5$ | Top-Spk Agree | Sign Agree | Mean $\rho$ | `0/0` Traces |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `procedural_score` | relational | **PASS** | 5/5 | 3/5 | — | `0.896` | 0 |
| `anchor_score` | motion | **PASS** | 4/5 | 3/5 | — | `0.639` | 0 |
| `effective_rank` | relational | **PASS** | 4/5 | 3/5 | — | `0.603` | 0 |
| `radial_velocity` | motion | **FAIL** | 2/5 | 3/5 | 5/5 | `0.370` | 0 |
| `orbiter_score` | motion | **FAIL** | 2/5 | 3/5 | — | `0.467` | 0 |
| `spiral_score` | motion | **FAIL** | 2/5 | 2/5 | 5/5 | `0.310` | 0 |
| `shadow_score` | relational | **FAIL** | 2/5 | 3/5 | — | `0.444` | 0 |
| `satellite_score` | motion | **FAIL** | 1/5 | 2/5 | — | `0.256` | 0 |
| `pendulum_score` | relational | **FAIL** | 1/5 | 3/5 | — | `0.220` | 0 |
| `bridge_score` | relational | **FAIL** | 2/5 | 1/5 | — | `-0.013` | 0 |
| `reframer_score` | relational | **FAIL** | 0/5 | 2/5 | — | `-0.008` | 0 |
| `wedge_score` | relational | **FAIL** | 0/5 | 0/5 | — | `-0.042` | 0 |
| `vortex_score` | relational | **FAIL** | 0/5 | 1/5 | — | `-0.160` | 0 |
| `goalpost_score` | relational | **SPARSE_INACTIVE** | 0/5 | 0/5 | — | `n/a` | 5 |

### 2.2 Dense ONNX (`MiniLM-384`) vs. Hybrid ONNX (`proposition=None`, auto-anchor)

| Descriptor | Family | Verdict | $\rho \ge 0.5$ | Top-Spk Agree | Sign Agree | Mean $\rho$ | `0/0` Traces |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `procedural_score` | relational | **PASS** | 5/5 | 5/5 | — | `0.995` | 0 |
| `effective_rank` | relational | **PASS** | 5/5 | 5/5 | — | `0.994` | 0 |
| `orbiter_score` | motion | **PASS** | 5/5 | 5/5 | — | `0.971` | 0 |
| `bridge_score` | relational | **PASS** | 5/5 | 5/5 | — | `0.945` | 0 |
| `anchor_score` | motion | **PASS** | 5/5 | 5/5 | — | `0.933` | 0 |
| `radial_velocity` | motion | **PASS** | 5/5 | 4/5 | 5/5 | `0.834` | 0 |
| `spiral_score` | motion | **PASS** | 5/5 | 4/5 | 5/5 | `0.834` | 0 |
| `pendulum_score` | relational | **PASS** | 4/5 | 4/5 | — | `0.822` | 0 |
| `satellite_score` | motion | **PASS** | 4/5 | 4/5 | — | `0.806` | 0 |
| `wedge_score` | relational | **PASS** | 4/5 | 4/5 | — | `0.770` | 0 |
| `reframer_score` | relational | **PASS** | 4/5 | 3/5 | — | `0.742` | 0 |
| `vortex_score` | relational | **PASS** | 4/5 | 5/5 | — | `0.724` | 0 |
| `shadow_score` | relational | **PASS** | 4/5 | 4/5 | — | `0.662` | 0 |
| `goalpost_score` | relational | **SPARSE_INACTIVE** | 0/5 | 0/5 | — | `n/a` | 5 |

**Takeaway 1 (TF-IDF is the limiting factor):** Every single one of the **13 active descriptors** passes the strict bar between `OnnxDenseTextEncoder` and `HybridSemanticStanceEncoder(proposition=None)` ($\bar{\rho} = 0.662$ to $0.995$), whereas only **3/13** (`procedural_score`, `anchor_score`, `effective_rank`) survive crossing into 30-dim bag-of-words TF-IDF. Subspace rotations, convex-hull interiority, within-faction residuals, and tangential/vortex motion are semantic/stance properties that sparse 30-term lexical vectors cannot preserve.

### 2.3 Proposition Sensitivity: `hybrid_auto (None)` vs. `hybrid_propA`, and `hybrid_propA` vs. `hybrid_propB`

| Descriptor | `auto` vs. `propA` Verdict | `auto` vs. `propA` ($\rho\ge 0.5$ / top / $\bar{\rho}$) | `propA` vs. `propB` Verdict | `propA` vs. `propB` ($\rho\ge 0.5$ / top / $\bar{\rho}$) |
| :--- | :--- | :---: | :--- | :---: |
| `procedural_score` | **PASS** | 5/5 · 5/5 · `0.974` | **PASS** | 5/5 · 4/5 · `0.964` |
| `effective_rank` | **PASS** | 5/5 · 4/5 · `0.901` | **PASS** | 4/5 · 3/5 · `0.813` |
| `anchor_score` | **PASS** | 5/5 · 4/5 · `0.792` | **PASS** | 5/5 · 4/5 · `0.775` |
| `radial_velocity` | **PASS** | 4/5 · 3/5 · `0.679` (sign 4/5) | **PASS** | 5/5 · 3/5 · `0.713` (sign 4/5) |
| `spiral_score` | **PASS** | 4/5 · 3/5 · `0.646` (sign 4/5) | **PASS** | 4/5 · 3/5 · `0.667` (sign 4/5) |
| `pendulum_score` | **PASS** | 4/5 · 4/5 · `0.554` | **PASS** | 4/5 · 3/5 · `0.680` |
| `vortex_score` | **PASS** | 4/5 · 3/5 · `0.527` | **PASS** | 4/5 · 4/5 · `0.624` |
| `orbiter_score` | **PASS** | 4/5 · 5/5 · `0.814` | **FAIL** | 4/5 · **2/5** · `0.562` |
| `bridge_score` | **PASS** | 4/5 · 5/5 · `0.754` | **FAIL** | **3/5** · 4/5 · `0.689` |
| `wedge_score` | **PASS** | 4/5 · 3/5 · `0.745` | **FAIL** | **3/5** · **2/5** · `0.460` |
| `shadow_score` | **FAIL** | **3/5** · 4/5 · `0.425` | **FAIL** | **3/5** · **2/5** · `0.487` |
| `reframer_score` | **FAIL** | **3/5** · 3/5 · `0.424` | **FAIL** | **3/5** · **2/5** · `0.452` |
| `satellite_score` | **FAIL** | **3/5** · 3/5 · `0.459` | **FAIL** | **2/5** · **2/5** · `0.281` |
| `goalpost_score` | **SPARSE_INACTIVE** | 0/0 (all 5 traces) | **SPARSE_INACTIVE** | 0/0 (all 5 traces) |

**Takeaway 2 (Proposition sensitivity answer):** A fixed-proposition calibration assumption is **not safe** for cluster- and subspace-sensitive descriptors when the proposition is contested or polarity-flipped. Because `HybridSemanticStanceEncoder` appends `0.75 * s_NLI` (~36% of total vector energy) and DeBERTa-v3 NLI entailment/contradiction is asymmetric under polarity reversal (`propA` vs. `propB`), **6/13** active descriptors fail under contested rewording (`orbiter_score`, `bridge_score`, `wedge_score`, `shadow_score`, `reframer_score`, `satellite_score`), while **7/13** survive cleanly (`procedural_score`, `effective_rank`, `anchor_score`, `radial_velocity`, `spiral_score`, `pendulum_score`, `vortex_score`). Conversely, `proposition=None` (automatic opposing Round-1 anchors `(anc_pos, anc_neg)` using symmetric difference `0.5 * (s_pos - s_neg)`) passes **13/13** against pure MiniLM dense embeddings and **10/13** against explicit `propA`, making `proposition=None` the recommended baseline for emergent or contested debates—with explicit proposition rewording retained as a permanent perturbation check.

---

## 3. Root-Cause Defects Caught & Fixed During Calibration

Running the first calibration sweep exposed three concrete defects that were fixed at the root in [`src/klens/geometry.py`](../src/klens/geometry.py) before generating the final tables above:

1. **Silent-speaker carry-forward Anchor false positives:** `apply_silent_speaker_carry_forward` holds a silent speaker's last embedding constant, producing `speaker_path_length = 0.0` and awarding `anchor_score = 1.0` to one-turn speakers (`Luecke`, `Reifschneider`, `Smith` on FOMC; `Brian H. Fletcher` on SCOTUS; `Cambridge Union President` on Baldwin-Buckley). Fixed by measuring per-step path length across observed `spoken_mask` transitions and gating `anchor_score` on `spoken_rounds >= max(2, ceil(0.5 * T))` (verified by `test_silent_carry_forward_speaker_not_anchor`).
2. **Unit-sphere tangential saturation on `Orbiter`:** In $d \in [30, 385]$, nearly any step between near-unit vectors has `tangential_share ~ 0.72–0.87`, causing the initial `orbiter_score >= 0.60` display tag to fire on **48/53** speaker slots (91%). Fixed by keeping continuous `orbiter_score` untouched while gating the display `Orbiter` tag on sustained circulation at stable radius (`orbiter_score >= 0.80`, `|radial_velocity| <= 0.12`, `vortex_score >= 0.35`), reducing tag firings to **3/53** (`hybrid_auto`).
3. **High-dimensional cosine fragmentation on `Convex Bridge` / `Shear`:** Fixed `similarity_threshold=0.65` in `cluster_factions` shattered the 2-faction 8-speaker `boardroom_deadlock` trace into 7–8 singletons (`mm=0/1`). Fixed by sourcing multi-member poles from `compute_multi_cluster_residuals` (silhouette-selected clustering), which cleanly recovers the 4-vs-4 boardroom factions (`mm=2`), 5 FOMC blocs (`mm=5`), 3 SCOTUS coalitions (`mm=3`), and 2 Baldwin-Buckley sides (`mm=2`), while correctly returning `bridge_status="not_applicable"` on 3-speaker Lincoln-Douglas (`mm=0`).

---

## 4. Tag Firing Rates (53 Total Speaker Slots Across 5 Traces)

| Layer 2 Display Tag | `tfidf` | `dense` | `hybrid_auto` | `hybrid_propA` | `hybrid_propB` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `Procedural Facilitator` | 1 | 1 | 1 | 1 | 1 |
| `Agenda Reframer` | 3 | 2 | 1 | 3 | 1 |
| `Wedge Splitter` | 1 | 3 | 3 | 2 | 3 |
| `Converger` | 0 | 1 | 2 | 3 | 1 |
| `Diverger` | 6 | 6 | 5 | 4 | 4 |
| `Orbiter` | 7 | 3 | 3 | 1 | 5 |
| `Spiral In` | 0 | 1 | 3 | 3 | 1 |
| `Spiral Out` | 7 | 7 | 5 | 5 | 4 |
| `Satellite` | 1 | 2 | 3 | 1 | 1 |
| `Overton Shadow` | 5 | 1 | 1 | 3 | 2 |
| `Convex Bridge` | 1 | 0 | 0 | 0 | 0 |
| `Pendulum` | 1 | 0 | 0 | 0 | 0 |
| `Anchor` *(active $\ge 50\%$ rounds)* | 0 | 0 | 0 | 0 | 0 |

*(Note on `Anchor` and `Convex Bridge` display rates: continuous `anchor_score` and `bridge_score` rank speakers reliably across semantic encoders—$\bar{\rho}=0.933$ and $0.945$—while their conservative display thresholds `0.55` / `0.50` did not fire false positives on natural transcripts where active speakers paraphrase across rounds and room centroids average out individual lexical variance.)*
