# KLens Real-App End-to-End Replication Benchmark Report

**Date:** 2026-12-13  
**Interactive UI Walkthrough:** Launch `klens ui` and open **`05 · Replicate & Lineage`** (or follow the screenshot-guided [**Step-by-Step Replication Guide**](REPLICATION_GUIDE.md)) to verify all 14 papers, run comparative A/B diffs, and download `.replication.json` receipts directly in the Workbench.  
**Batch Harness (CLI equivalent):** [`scripts/replicate_real_app.py`](../scripts/replicate_real_app.py) (`research/replication_data/replication_results.json`)  
**Protocol:** 100% end-to-end ingestion of authentic public text transcripts through KLens's production pipeline (`LiveTranscriptStreamProcessor.ingest_turn()` / `process_round_event()`, `load_calibration_traces_from_dir()`, `AlertMonitor`, `CSVLogExporter(include_conformal=True)`, and `klens.cli.main(["run", ...])`). Zero synthetic arrays, zero mocked transcripts, zero pipeline bypassing.

---

## Executive Verdict Scorecard

| # | Applied Research Pillar | Paper / Reference | External Real Corpora (Sample Size) | Default `d=30` Verdict | Rich `d=300` Verdict | Headline Finding |
|---|---|---|---|---|---|---|
| **1** | **Core Koopman EDMD, Triad Geometry & Orthogonal Dissent** | Bakker (`2506.15589`) + KLens Spectral Core | `Foaster-ai/Werewolf-bench` (`n=4`), `cmpatino/llm_negotiation` (`n=30 adv`, `37 coop`), FOMC Aug 2011 (`n=1`, 25 speakers), + walk-forward across `seantw/DEBATE_LLM` (`n=100`) & `Multi-Agent-LLMs/DEBATE` (`n=100`) | **PASS** | **PASS (Partial on FOMC)** | **100% (30/30)** Hit@1 on negotiation saboteurs; **75% (3/4)** union hit on Werewolf; **2/2 (100% prec.)** Contrarian FOMC dissenters (`d=30`); Koopman beats naive persistence in **93.8%–97.1%** of 272 transcripts. |
| **2** | **Conformal Koopman Certification (Thm 1, Cor 1, §IV-4)** | Dey & Marchetti (`2610.28285`) | `seantw/DEBATE_LLM` (`n_cal=100`, `n_test=100`), `Multi-Agent-LLMs/DEBATE` (`n_cal=100`, `n_test=100`) at $\delta=0.10$ | **PASS** *(89.0% / 89.0% within 0.33 SE)* | **PASS** *(96.0% / 93.0%)* | **91.75%** pooled trajectory coverage vs. **7.0%** uncalibrated $C=1$ and **88.0%** $\kappa(W)$; **1.16x–1.56x** tighter deadlines than $T_\kappa$; **10/10** exact CLI CSV parity. |
| **3** | **Belief Engine Log-Odds Stance & Theorem 2 Margin** | Yang et al. (`2605.15343`) + `2610.28285` Thm 2 | `seantw/DEBATE_LLM` (`n=200` sessions; `380` held-out humans, `162` movers) | **FAIL** | **FAIL** *(weak signal on movers)* | Prospective `stance_shift` Spearman $\rho=0.087$ (`d=30`) / $0.123$ (`d=300`, $p=0.016$) vs. $0.336$ linear peer-pull baseline; `uptake_u`/`anchoring_a` uncorrelated with human shift; Thm 2 `certified_margin` clips to `0.0` on **99–100%** of sessions. |
| **4** | **Conformity vs. Principled Revision** | Hao et al. (`2606.00820`) | `Multi-Agent-LLMs/DEBATE` (`n=200`, `331` `DISAGREE->AGREE` flips, `17` draft flips) + `seantw/DEBATE_LLM` (`n=695` humans) *(Hao GitHub ships code only)* | **FAIL** | **FAIL** | `echo_ratio` AUROC = **0.476** (`d=30`) / **0.361** (`d=300`, inverted) on harmful vs. beneficial flips; **0.509** (`d=30`) / **0.502** (`d=300`) on human peer-assimilation. Lexical repetition $\neq$ epistemic conformity. |
| **5** | **DISSENT Evidence Saturation & False Consensus** | Kong et al. (`2612.03780`) | `Multi-Agent-LLMs/DEBATE` (`n=200`, R2–R7 GT accuracy) + `cmpatino`/`S-Abdelnabi` Negotiation (`n=78` games) | **PARTIAL** | **FAIL** *(threshold collapse)* | At `d=30`, ECP triggers on **69.5%** of debates, saving **13.8%** chars at neutral accuracy (`80.0%` vs `80.5%` R7), and `orthogonal_z` separates matched GPT-4o-mini adv vs. coop at **0.930 AUROC**; however `false_consensus_risk` AUROC is **0.522** (chance) on wrong consensus and **0.335** on matched adv negotiation. At `d=300`, fixed `novelty_threshold=0.78` collapses ECP to **20.0%** and FCR alert recall to **0.0%**. |

---

## Real Public Corpora & Ground-Truth Inventory

All corpora were downloaded from public repositories/HuggingFace and cached locally under `research/replication_data/`:

1. **`Foaster-ai/Werewolf-bench`** (`n = 4` complete verbatim games: `Game_35`, `Game_48`, `Game_66`, `Game_203`). *Availability note:* The upstream GitHub repository ships exactly 4 plain-text game logs (not 15–20); all 4 were ingested (public day/election speeches only, 6 players, 2 ground-truth wolves from `Players and roles` headers).
2. **`cmpatino/llm_negotiation` + `S-Abdelnabi/LLM-Deliberation`** (`n = 78` complete multi-agent stakeholder negotiations meeting `>= 12` public turns and `>= 3` agents):
   - `targeted_adv`: `20` games (`10` GPT-4o-mini + `10` Qwen-2.5-32B; ground-truth adversary `Environmental League`).
   - `untargeted_adv`: `10` games (`10` GPT-4o-mini; ground-truth adversary `Environmental League`).
   - `all_coop`: `37` games (`20` GPT-4o-mini + `17` GPT-4 7-player).
   - `greedy`: `11` games (`11` GPT-4).
3. **Verbatim FOMC Aug 2011 (`samples/fomc_monetary_policy_aug2011.json`)**: `n = 1` institutional meeting (`25` speakers, `5` rounds), external ground truth = the 3 formal "No" dissenters (`Fisher`, `Kocherlakota`, `Plosser`).
4. **`seantw/DEBATE_LLM`** (exact human deliberation corpus from Yang et al., `arXiv:2605.15343`): `673` homogeneous 5-round human deliberation sessions (`Initial Opinion` + 3 chat rounds `tweet`/`message_sent` + `Post Opinion`, excluding duplicated `message_received` rows) with `2,622` ground-truth human 1–7 Likert pre/post opinion pairs (`46.0%` nonzero movers). Used for Benchmark 2 (`n_cal=100`, `n_test=100`), Benchmark 3 (`n=200` sessions; `380` held-out test participants), and Benchmark 4B (`n=695` participants).
5. **`Multi-Agent-LLMs/DEBATE`** (MALLM framework): `200` homogeneous 7-round, 3-agent StrategyQA LLM debates (`100` `reasoning_expert_debate_majority_consensus` + `100` `reasoning_ipip_debate_majority_consensus`) with `100%` ground-truth `A) Yes / B) No` `references` and per-round extracted `draft` answers (`R2`–`R7`) plus `[AGREE]`/`[DISAGREE]` agent stance transitions. Used for Benchmark 2 (`n_cal=100`, `n_test=100`), Benchmark 4A (`331` `DISAGREE->AGREE` flips, `17` draft flips), and Benchmark 5A (`200` debates: `161` correct vs. `39` wrong final consensus).
6. **`47hao030808/Not-All-Flips-Are-Conformity` audit:** Verified on default branch `master` — repository contains experiment code only (`exp1/`, `exp2/`, `exp3/`) and zero released raw transcript files. Benchmark 4 therefore evaluates real ground-truth flips on `Multi-Agent-LLMs/DEBATE` and `seantw/DEBATE_LLM`.

---

## Pillar 1: Core Koopman EDMD, Triad Geometry & Orthogonal Dissent

### 1A. Ground-Truth Adversary / Wolf / Dissenter Detection

| Corpus (Ground Truth) | Metric | Random Baseline | Default `d=30` | Rich `d=300` | Notes |
|---|---|---:|---:|---:|---|
| **`cmpatino` Targeted Adv** (`n=20`, 1/6 saboteur) | `orthogonal_agent_detected` Hit@1 | 16.7% | **100.0%** (20/20) | **100.0%** (20/20) | Stat-sig MAD-Z precision: **100%** (19/19 at `d=30`, 17/17 at `d=300`) |
| | `contrarian_agent_detected` Precision | 16.7% | 11.8% (2/17) | 17.6% (3/17) | Saboteur diverges *orthogonally*, not anti-parallel |
| | `agent_mode_loadings` Top-3 Recall | 50.0% | 40.0% | 45.0% | Mean GT rank: `3.60` (`d=30`) / `3.35` (`d=300`) vs. `3.50` random |
| **`cmpatino` All Adv** (`n=30`, targeted+untargeted) | `orthogonal_agent_detected` Hit@1 | 16.7% | **100.0%** (30/30) | **100.0%** (30/30) | Stat-sig MAD-Z precision: **100%** (28/28 at `d=30`, 21/21 at `d=300`) |
| | `agent_mode_loadings` Top-1 / Top-3 Hit | 16.7% / 50.0% | 30.0% / 40.0% | 33.3% / 43.3% | Subdominant mode tracks bilateral bargaining, not 3rd-party sabotage |
| **`Foaster-ai/Werewolf-bench`** (`n=4`, 2/6 wolves) | `orthogonal_agent_detected` Hit@1 | 33.3% | **50.0%** (2/4) | **50.0%** (2/4) | Hits `Game_35` (`Katia`) and `Game_48` (`Jules`/`Diana`) |
| | `contrarian_agent_detected` Precision | 33.3% | **50.0%** (2/4) | **75.0%** (3/4) | `d=300` hits `Game_35`, `Game_48`, `Game_66` (`Charlie`) |
| | Union (`orthogonal` OR `contrarian`) | — | **75.0%** (3/4) | **75.0%** (3/4) | Only miss: `Game_203` where wolves won by mimicking village consensus |
| | `agent_mode_loadings` Top-1 / Top-3 Recall | 33.3% / 50.0% | **75.0% / 62.5%** | **50.0% / 62.5%** | Mean GT rank: **2.75** vs. `3.50` random; Top-3 Hit = **100% (4/4)** |
| **FOMC Aug 2011** (`n=1`, 3/25 "No" dissenters) | `orthogonal_agent_detected` Hit@1 | 12.0% | 0% (`Duke`) | 0% (`Evans`) | Duke focused on housing/mortgage credit (genuinely orthogonal topic) |
| | `contrarian_agent_detected` Hit@1 | 12.0% | **100%** (`Kocherlakota`) | 0% (`None`) | At `d=30`, Triad flags **exact pair** `{Kocherlakota, Plosser}` (2/2 = 100% prec.) |
| | `agent_mode_loadings` Top-3 Recall | 12.0% | **33.3%** (`Fisher` #2) | 0.0% | Mean GT rank: **10.33** (`d=30`) / `11.67` (`d=300`) vs. `13.0` random |

**Notable Case-Level Finding:** In `Werewolf Game_35`, Triad Geometry classifies **both true wolves (`Alice`, `Katia`) as `Contrarian`** and all 4 villagers as `Consensus` (100% precision/recall at both `d=30` and `d=300`). In `Game_48`, it classifies **both true wolves (`Diana`, `Jules`)** as `Orthogonal` (`d=30`) or `Contrarian` (`d=300`) with zero false positives. On `FOMC Aug 2011`, `d=30` isolates 2 of 3 historic hawkish dissenters (`Kocherlakota`, `Plosser`) as the *only* Contrarians among 25 officials, whereas `d=300` sparsity pushes all cosines above `-0.60` and detects zero Contrarians.

### 1B. Walk-Forward 1-Step Koopman EDMD vs. Naive Persistence (`Delta_pred = Delta_t`)

| Real Corpus | Transcripts ($n$) | `d=30` Koopman Err | `d=30` Naive Err | `d=30` Win Rate | `d=300` Koopman Err | `d=300` Naive Err | `d=300` Win Rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Foaster-ai/Werewolf-bench` | 4 | **0.9309** | 1.0562 | **100.0%** | **0.9962** | 1.1855 | **100.0%** |
| `cmpatino` Adversarial Negotiation | 30 | **0.7428** | 0.7686 | **83.3%** | **0.7942** | 0.8395 | **90.0%** |
| `cmpatino`/`S-Abdelnabi` Coop Negotiation | 37 | **0.7863** | 0.8184 | **86.5%** | **0.8066** | 0.8523 | **91.9%** |
| FOMC Aug 2011 | 1 | **0.8523** | 0.8833 | **100.0%** | **0.8985** | 0.9939 | **100.0%** |
| `seantw/DEBATE_LLM` (Held-Out Human) | 100 | **0.9406** | 1.1036 | **98.0%** | **0.9929** | 1.2481 | **99.0%** |
| `Multi-Agent-LLMs/DEBATE` (Held-Out LLM) | 100 | **0.6941** | 0.7573 | **95.0%** | **0.8329** | 0.9938 | **100.0%** |
| **Pooled Real Corpora** | **272** | — | — | **93.8%** | — | — | **97.1%** |

**Verdict:** **PASS.** Koopman EDMD consistently outperforms naive persistence across every real human and LLM corpus tested, with even larger relative margins at `d=300` (where the dual solver activates automatically).

---

## Pillar 2: Conformal Koopman Certification (`arXiv:2610.28285` Thm 1, Cor 1, §IV-4)

Held-out split conformal certification at $\delta = 0.10$ (target coverage $\ge 90.0\%$, $\epsilon = 0.05$, `burn_in = 1`), using `load_calibration_traces_from_dir(cal_dir)` on real `.json` transcript directories (`n_cal = 100`, `n_test = 100` per cohort). End-to-end CLI parity (`klens run --calibration-dir --conformal-csv`) verified **5/5 exact CSV matches** on both cohorts at `d=30`.

| Cohort (`n_cal=100, n_test=100`) | Encoder | Traj. Cov. KLens Split CP | Traj. Cov. Fixed-$\rho$ CP | Traj. Cov. Uncal. ($C=1$) | Traj. Cov. $\kappa(W)$ | Stepwise Cov. (KLens / $C=1$) | Contractive Rate | Median $T_{\text{uncal}}$ / $T_{\text{CK}}$ / $T_\kappa$ | Tightness $T_\kappa / T_{\text{CK}}$ (Med / Mean) | Alerts: Spurious / Breach / $T_{\text{cert}}$ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Human (`seantw/DEBATE_LLM`)** | `d=30` | **89.0%** | 89.0% | 0.0% | 97.0% | **94.3%** / 3.5% | 99.0% | 29 / **36** / 42 | **1.17x** / 1.20x | 0% / 21% / 17% |
| **Human (`seantw/DEBATE_LLM`)** | `d=300` | **96.0%** | 96.0% | 0.0% | 99.0% | **98.3%** / 0.0% | 100.0% | 19 / **24** / 28 | **1.16x** / 1.17x | 0% / 0% / 0% |
| **LLM (`Multi-Agent-LLMs/DEBATE`)** | `d=30` | **89.0%** | 85.0% | 4.0% | 74.0% | **97.0%** / 21.8% | 83.0% | 31 / **40** / 56 | **1.23x** / 1.21x | 0% / 39% / 50% |
| **LLM (`Multi-Agent-LLMs/DEBATE`)** | `d=300` | **93.0%** | 93.0% | 24.0% | 82.0% | **98.3%** / 42.3% | 96.0% | 70.5 / **75.5** / 126.5 | **1.56x** / 1.47x | 0% / 65% / 67% |

**Scientific Analysis:**
1. **Theorem 1 Coverage Validated on Real Text:** Pooled across all 400 held-out tests, KLens Split CP achieves **91.75%** trajectory-level coverage (at $n_{\text{test}}=100$, the binomial standard error at $90\%$ is $\pm 3.0\%$, placing both `89.0%` `d=30` runs within $0.33\sigma$ of nominal and both `d=300` runs above $90\%$). By contrast, uncalibrated `C=1` fails catastrophically (**0%–24%** trajectory coverage — missing the envelope on **76%–100%** of real debates!).
2. **Superiority over Classical $\kappa(W)$:** On `Multi-Agent-LLMs/DEBATE`, classical eigenvector conditioning $\kappa(W)$ simultaneously **under-covers** (`74%` at `d=30`, `82%` at `d=300` — because $\kappa(W)$ ignores finite-sample EDMD truncation error) AND produces **1.23x–1.56x looser deadlines** (`T_kappa = 56r–126.5r` vs. `T_CK = 40r–75.5r`).
3. **Spurious Mode Guard (§IV-4):** `SPURIOUS_EIGENVALUE_WARNING` fired at **0.0%** across all 400 runs because short deliberation horizons ($T=5\text{–}7$) bound the deflated operator rank ($\le 5$) and keep $\kappa(W)$ modest (median `4.0`–`10.8`, well below the `500.0` threshold).

---

## Pillar 3: Belief Engine Log-Odds Stance & Theorem 2 Margin (`arXiv:2605.15343` + `2610.28285` Thm 2)

Evaluated on `seantw/DEBATE_LLM` (`n=200` sessions split `100` train / `100` held-out test; `380` held-out human participants, `162` nonzero opinion movers; ground-truth 1–7 Likert scores normalized to $[-1, 1]$). Session SVD axis sign is anchored strictly to Round-0 pre-opinions (zero post-opinion leakage).

### 3A. Prospective Zero-Leakage Prediction (Rounds 1–4 Only: Initial Opinion + Chat 1–3)

| Population | Method / Encoder | Held-Out RMSE (lower better) | Spearman $\rho$ vs. Human Shift ($p$-val) | Directional Acc. (Movers) | `uptake_u` vs. $|\Delta|$ $\rho$ | `anchoring_a` vs. $|\Delta|$ $\rho$ | Mean Fit $R^2$ |
|---|---|---:|---:|---:|---:|---:|---:|
| **All Held-Out (`n=380`)** | **No-Change Baseline** ($\hat{y} = y_{\text{pre}}$) | `0.4370` | — | — | — | — | — |
| | **Linear Net-Evidence (Peer Pull)** | **`0.4069`** | **`0.3358`** | **66.7%** | — | — | — |
| | KLens Belief Engine `d=30` (Raw / Calibrated) | `0.5361` / `0.4332` | `0.0873` ($p=0.089$) | 52.5% (LO: 55.6%) | `-0.0481` ($p=0.35$) | `-0.0118` ($p=0.82$) | `0.1569` |
| | KLens Belief Engine `d=300` (Raw / Calibrated) | `0.5021` / `0.4339` | `0.1232` ($p=0.016$) | 56.2% (LO: 56.2%) | `-0.0646` ($p=0.21$) | `0.0521` ($p=0.31$) | `0.1561` |
| **Movers Only (`n=162`)** | **No-Change Baseline** | `0.6692` | — | — | — | — | — |
| | **Linear Net-Evidence (Peer Pull)** | **`0.5899`** | **`0.5728`** | **66.7%** | — | — | — |
| | KLens Belief Engine `d=30` (Raw / Calibrated) | `0.7013` / `0.6620` | `0.1475` ($p=0.061$) | 52.5% (LO: 55.6%) | `-0.0373` ($p=0.64$) | `0.0070` ($p=0.93$) | `0.1573` |
| | KLens Belief Engine `d=300` (Raw / Calibrated) | `0.6706` / `0.6641` | `0.1825` ($p=0.020$) | 56.2% (LO: 56.2%) | `-0.1156` ($p=0.14$) | `0.1153` ($p=0.14$) | `0.1454` |

*(Full-Transcript Rounds 1–5 including `Post Opinion` text actually **worsens** raw SVD shift correlation to $\rho = -0.023$ at `d=30` and $\rho = 0.000$ at `d=300`, while log-odds directional accuracy on movers stays at `55.6%`–`57.4%`.)*

### 3B. Theorem 2 Conformal Decision Robustness Margin (`decision_robustness_margin`)

| Regime & Encoder (`n_test=100` sessions) | Fraction `certified_margin > 0` | Median `certified_margin` | Internal `within_q_decision` Coverage | Group Sign-Preservation Rate | AUROC Predicting Sign Preservation |
|---|---:|---:|---:|---:|---:|
| Prospective `d=30` / `d=300` | **0.0%** / **0.0%** | `0.0000` / `0.0000` | 100.0% / 100.0% | 78.0% / 78.0% | **0.5000** / **0.5000** |
| Full Transcript `d=30` / `d=300` | **0.0%** / **1.0%** | `0.0000` / `0.0000` | 100.0% / 100.0% | 78.0% / 78.0% | **0.5000** / **0.5064** |

### Root-Cause Diagnosis (Pillar 3 — FAIL)
1. **Negation Blindness & Topic-Polarity Conflation (`src/klens/evidence.py:254-268`):** Yang et al.'s Belief Engine uses an LLM to extract *signed propositional arguments* (for vs. against the debate proposition). KLens approximates stance by projecting bag-of-words TF-IDF onto the top SVD axis `Vt[0]` of `Delta`. Because TF-IDF cannot distinguish *"I agree taxes are highest"* from *"I disagree taxes are highest"*, `obs_stances` tracks topical vocabulary shift rather than propositional polarity (yielding mean log-odds fit $R^2 = 0.11\text{–}0.16$ and near-zero correlation for `uptake_u` / `anchoring_a`).
2. **Vacuous Theorem 2 Margin (`src/klens/evidence.py:291-329`):** With only $N(T-1) \approx 12\text{–}16$ noisy per-agent fit residuals per session and $R^2 \approx 0.15$, the 90th-percentile conformal residual `q_decision` dwarfs `nominal_margin` (which is centered near zero), clipping `max(nominal_margin - q_decision, 0.0)` to **`0.0` on 99–100% of real debates**.

---

## Pillar 4: Conformity vs. Principled Revision (`arXiv:2606.00820` Hao et al.)

| Benchmark & Ground-Truth Labels | Sample Size | Metric | Default `d=30` | Rich `d=300` | Diagnosis |
|---|---:|---|---:|---:|---|
| **MALLM Agent `DISAGREE -> AGREE` Flips** (62 Harmful onto Wrong vs. 269 Beneficial onto Right) | `n=331` flips | AUROC (`echo_ratio`) | **0.4757** | **0.3611** *(inverted)* | Chance / inverted |
| | | AUROC (`1 - novelty_ratio`) | 0.4322 | 0.4159 | Inverted |
| | | AUROC (`false_consensus_risk`) | 0.5531 | 0.4190 | Near chance |
| | | Discrete `echo > evidence` Prec / Rec / F1 | `19.6%` / `71.0%` / `0.307` | `12.1%` / `19.4%` / `0.149` | Base rate = `18.7%` (zero lift!) |
| **MALLM Draft Answer Flips** (11 `C->W` vs. 6 `W->C`) | `n=17` flips | AUROC (`echo_share` / `FCR`) | `0.4848` / `0.4167` | `0.6212` / `0.6288` | Small $n$; weak lift at `d=300` |
| **Human Peer-Assimilation** (`seantw/DEBATE_LLM`: 224 moved toward peers vs. 471 held/diverged) | `n=695` humans | AUROC (`assimilation_ratio` / `echo_ratio`) | `0.5148` / `0.5086` | `0.4816` / `0.5023` | Pure chance (`0.50`) |
| | | Discrete Any-Assimilation Prec / Rec / F1 | `32.8%` / `91.1%` / `0.482` | `31.8%` / `86.2%` / `0.465` | Base rate = `32.2%` (predicts positive on 87–90%!) |

### Root-Cause Diagnosis (Pillar 4 — FAIL)
- **Lexical Repetition $\neq$ Harmful Conformity (`src/klens/evidence.py:228-237`):** KLens labels any move toward the peer centroid with cosine similarity `>= 0.78` to the prior pool as `echo_assimilation` and `< 0.78` as `evidence_shift`. On real StrategyQA LLM debates (`Multi-Agent-LLMs/DEBATE`), **correct factual consensus is highly repetitive** (agents quickly repeat the concise true fact, e.g. *"Des Moines is landlocked"*), whereas **wrong debates generate longer, lexically diverse rationalizations** — actively *inverting* `echo_ratio` AUROC to `0.361` at `d=300`. Distinguishing Hao et al.'s Strict Conformity from Principled Revision requires checking whether an agent's *claim/answer* flipped *without* new independent causal justification, which surface TF-IDF novelty cannot observe.

---

## Pillar 5: DISSENT Evidence Saturation & False Consensus (`arXiv:2612.03780` Kong et al.)

### 5A. DISSENT Table 1 Hypothesis & False-Consensus Detection (`Multi-Agent-LLMs/DEBATE`, `n=200`)

**Observed Round-by-Round Accuracy Trajectory (External Ground Truth):**  
`R2: 83.0%` $\rightarrow$ `R3: 80.4%` $\rightarrow$ `R4: 80.9%` $\rightarrow$ `R5: 81.0%` $\rightarrow$ `R6: 80.5%` $\rightarrow$ `R7: 80.5%`  
*(Confirms the real-world DISSENT phenomenon: accuracy peaks at R2 and decays by `-2.5pp` during extended consensus rounds.)*

| Metric (`n=200` debates: 161 correct, 39 wrong final) | Default `d=30` | Rich `d=300` | Delta (`d=300` vs `d=30`) |
|---|---:|---:|---:|
| ECP Detection Rate (`evidence_collapse_round != None`) | **69.5%** (139/200) | **20.0%** (40/200) | **-49.5pp** (threshold collapse) |
| ECP Round (Mean / Median) | `5.59` / `6.0` | `6.73` / `7.0` | `+1.14` rounds later |
| Accuracy on ECP Subset: At ECP vs. Final R7 | `79.14%` vs `79.86%` | `82.50%` vs `82.50%` | Neutral |
| Accuracy on All 200: Stop at ECP vs. Final R7 | `80.00%` vs `80.50%` | `80.50%` vs `80.50%` | Neutral |
| Mean Rounds Used / Character Savings via ECP | `6.02r` / **13.75%** | `6.95r` / `0.74%` | `-13.0pp` savings lost |
| `false_consensus_risk` AUROC (Wrong vs. Correct Consensus) | **0.5221** | **0.4168** | Chance $\rightarrow$ inverted |
| Mean FCR (Wrong vs. Correct Consensus) | `0.6129` vs `0.5898` | `0.1971` vs `0.2429` | Scale collapses at `d=300` |
| `FALSE_CONSENSUS_RISK` Alert (`>=0.65`) Prec / Rec / F1 | `19.4%` / `46.2%` / `0.273` | `0.0%` / `0.0%` / `0.000` | Base rate = `19.5%` (zero lift) |

### 5B. Multi-Agent Stakeholder Negotiation Regime Separation (`n=78`)

| Regime Contrast | Encoder | `false_consensus_risk` AUROC | `lambda_2` AUROC | `orthogonal_z` AUROC | `K*` AUROC | `FCR` Alert Prec / Rec |
|---|---|---:|---:|---:|---:|---:|
| **Adversarial (`n=30`) vs. Coop (`n=37`)** | `d=30` | `0.4946` | `0.4171` | **0.8649** | `0.5964` | `60.0%` / `20.0%` |
| | `d=300` | `0.6676`* | `0.5189` | `0.6829` | `0.3730` | `100.0%` / `3.3%` |
| **Matched GPT-4o-mini Adv (`n=20`) vs. Coop (`n=20`)** | `d=30` | `0.3350` | `0.3800` | **0.9300** | **0.8575** | `25.0%` / `5.0%` |
| | `d=300` | `0.4225` | `0.5450` | `0.6300` | **0.8125** | `100.0%` / `5.0%` |
| **Greedy (`n=11`) vs. Coop (`n=37`)** | `d=30` | `0.4238` | `0.4324` | `0.6560` | `0.5455` | `33.3%` / `18.2%` |
| | `d=300` | `0.6744` | `0.4889` | `0.4791` | `0.3268` | `0.0%` / `0.0%` |

*\*Note: The `0.6676` all-regime `d=300` FCR AUROC vanishes to `0.4225` once LLM identity is controlled on the strictly matched GPT-4o-mini split (`n=20` vs `n=20`), proving the cross-regime lift was model-confounded (GPT-4 coop vs. GPT-4o-mini/Qwen adv).*

### Root-Cause Diagnosis (Pillar 5 — PARTIAL at `d=30`, FAIL at `d=300`)
1. **ECP Fires Too Late to Capture the R2 Peak:** On `Multi-Agent-LLMs/DEBATE`, `patience=2` + `novelty_threshold=0.78` triggers at median Round 6 (`d=30`), saving `13.8%` transcript volume with negligible accuracy loss (`-0.5pp`), but missing the `83.0%` R2 peak that occurred 4 rounds earlier.
2. **Dimensionality Fragility of Hard-Coded Cosine Threshold (`src/klens/evidence.py:87`):** `novelty_threshold = 0.78` was implicitly tuned for dense 30-dim TF-IDF vectors. Raising `max_features` from `30` to `300` increases vector sparsity and lowers pairwise cosine similarities, collapsing ECP detection from `69.5% -> 20.0%`, shrinking mean `false_consensus_risk` from `0.59 -> 0.23`, and driving `FALSE_CONSENSUS_RISK` alert recall to `0.0%`.
3. **Adversarial Sabotage vs. False Consensus:** Adversarial negotiation is cleanly detected by KLens's **geometric dissent metrics** (`orthogonal_z` AUROC = **0.930**, `K*` AUROC = **0.858** on matched GPT-4o-mini), NOT by `false_consensus_risk` (AUROC `0.335`), because a saboteur *blocks* consensus rather than inducing echo collapse.

---

## Cross-Cutting Encoder Ablation Summary (`d=30` vs. `d=300`)

| Dimension / Subsystem | Impact of Increasing TF-IDF `max_features: 30 -> 300` | Engineering Takeaway |
|---|---|---|
| **Walk-Forward Koopman EDMD** | Win rate vs. naive persistence rises from **93.8% -> 97.1%** (dual solver activates cleanly). | Higher-dimensional states help Koopman dynamics prediction. |
| **Conformal Certification (Split CP)** | Trajectory coverage improves from **89.0%/89.0% -> 96.0%/93.0%**; $T_\kappa / T_{\text{CK}}$ advantage widens to **1.56x** on MALLM. | Conformal certification is **encoder-robust** and stronger at `d=300`. |
| **Triad Geometry & Orthogonal Dissent** | Negotiation Hit@1 stays **100%**; Werewolf Contrarian hits improve (`50% -> 75%`); **FOMC Contrarians collapse (`2/2 -> 0`)** and matched `orthogonal_z` AUROC drops (`0.93 -> 0.63`). | Fixed cosine (`-0.60`) and MAD thresholds assume low-rank (`d=30`) density; need dimensionality-adaptive thresholds or SVD pre-projection. |
| **Belief Engine Stance & Thm 2** | Prospective Spearman on movers improves slightly (`0.148 -> 0.183`, $p=0.020$), but remains far below peer-pull (`0.573`) and Thm 2 margin stays `0.0`. | Lexical bag-of-words cannot recover signed propositional beliefs regardless of vocabulary size; requires semantic/stance embeddings or NLI polarity. |
| **DISSENT ECP & False-Consensus Risk** | **Catastrophic regression:** ECP drops `69.5% -> 20.0%`, char savings drop `13.8% -> 0.7%`, alert recall drops `46.2% -> 0.0%`. | Hard-coded `novelty_threshold=0.78` must be calibrated relative to encoder dimension (or replaced by dense semantic embeddings + adaptive percentile threshold). |

---

## Actionable Engineering Recommendations (Derived Strictly from Empirical Failures)

1. **Keep & Highlight Pillars 1 & 2 (Production-Ready):** Core Koopman EDMD walk-forward dynamics (`93.8%–97.1%` win rate), multi-cluster orthogonal saboteur detection (`100%` Hit@1, `0.93` matched AUROC), and Split Conformal Koopman Certification (`89%–96%` held-out coverage vs. `0%–24%` uncalibrated) are empirically validated end-to-end on real human and LLM corpora.
2. **Fix Dimensionality-Coupled Thresholds (`evidence.py`, `spectral.py`):** Replace fixed `novelty_threshold = 0.78` and Triad `axis_cos <= -0.60` with encoder-dimension-aware calibration (e.g., quantile-calibrated similarity baseline from Round 1 pairwise similarities, or fixed-rank SVD projection before cosine thresholding).
3. **Upgrade Pillar 3 & Pillar 4 Encoder Representation:** Bag-of-words TF-IDF (at either `d=30` or `d=300`) cannot resolve propositional negation or distinguish factual repetition from sycophantic echo. Plugging a stance-aware dense embedding or lightweight NLI/claim-polarity `TextEncoder` into KLens's existing `TextEncoder` protocol is required before making quantitative accuracy claims for Belief Engine stance shifts, Hao et al. conformity classification, or `false_consensus_risk` on factual errors.
4. **Calibrate Theorem 2 Across Sessions, Not Within 12 Noisy Turns:** `compute_conformal_decision_margin` should support cross-session `calibration_traces` (matching Pillar 2's Split CP architecture) rather than calibrating `q_decision` on `N*(T-1) <= 16` noisy in-session residuals.

---

## Follow-Up Upgrade Evaluation: Hybrid ONNX (`MiniLM` + `DeBERTa-v3-xsmall` NLI), Adaptive Novelty & Cross-Session Theorem 2

**Harness:** [`scripts/replicate_hybrid_upgrade.py`](../scripts/replicate_hybrid_upgrade.py) · **Raw Metrics:** `research/replication_data/hybrid_upgrade_results.json`

Implemented all three root-cause fixes above in KLens (`HybridSemanticStanceEncoder` via pure-CPU ONNX `Xenova/all-MiniLM-L6-v2` + `Xenova/nli-deberta-v3-xsmall` with confidence-weighted belief filtering `c = 1 - P(neutral)`, dimension-adaptive novelty threshold $\tau_{\text{adapt}}$, and cross-session Theorem 2 `split_cp_sessions` calibration) and re-ran all 5 real-corpus pillars head-to-head (`n_cal=80, n_test=80` on `seantw/DEBATE_LLM` = `307` held-out humans; `n=100` StrategyQA MALLM debates; `30` adv negotiations; `4` Werewolf games; FOMC Aug 2011):

| Pillar & Real-App Metric | `tfidf_d30` (Upgraded) | `tfidf_d300` (Upgraded) | `hybrid_onnx` (Dense + NLI) | Impact / Verdict |
|---|---:|---:|---:|---|
| **P1: Negotiation Saboteur Hit@1 (`n=30`)** | **100.0%** | **100.0%** | **96.7%** | **PASS** across all encoders (`d=30` best for FOMC `2/2` Contrarians) |
| **P2: Split CP Held-Out Coverage (`δ=0.10`, `n=80`)** | **90.0%** *(C=1: 0%)* | **93.8%** *(C=1: 0%)* | **93.8%** *(C=1: 2.5%)* | **PASS** across all encoders (`1.13x–1.17x` tighter than $\kappa(W)$) |
| **P3: Prospective Human Pre-Stance Spearman (`n=307`)** | `0.351` *(sign-aligned)* | `0.352` *(sign-aligned)* | **`0.567`** *(p < 1e-16, zero sign oracle!)* | **MAJOR WIN** — NLI resolves negation polarity directly from text |
| **P3: Prospective R1–R4 Post-Stance Spearman (`n=307`)** | `0.099` *(n.s.)* | `0.174` | **`0.491`** *(p < 1e-16!)* | **5× jump** in predicting post-debate human opinion from chat text |
| **P3: Held-Out Post-Stance RMSE** *(No-Change `0.455`, Oracle Peer `0.420`)* | `0.4335` | `0.4341` | **`0.4249`** | **PASS on RMSE** — beats No-Change by `-0.030` using text alone |
| **P3: Cross-Session Thm 2 Non-Zero Certified Margin** | `7.5%` *(was 0%)* | `21.3%` *(was 0%)* | **`28.8%`** *(was 0%)* | **Fixed vacuous 0% clipping** via `split_cp_sessions` |
| **P3: Cross-Session Thm 2 Sign-Preservation AUROC** | `0.495` | `0.449` | **`0.561`** *(nom: `0.577`)* | Positive lift under NLI (vs. sub-chance under BoW) |
| **P4: MALLM `DISAGREE→AGREE` Harmful Flip AUROC (`n=151`)** | `0.450` | `0.294` *(inv.)* | **`0.472`** *(FP rate cut `58%→27%`)* | **Epistemic Limit Confirmed** — eliminates BoW inversion & halves FPs, but factual correctness cannot be inferred without an external verifier |
| **P5: MALLM ECP Rate / Median Stop Round (`n=100`)** | `49.0%` / `R6.0` | `30.0%` *(was 20%)* / `R6.5` | **`78.0%`** / **`R5.0`** | **PASS on Adaptive Termination** — early stop at R5 preserves **exact `81.0%` accuracy** while saving **`18.4%` chars** (`2.6×` more savings than `d=30`, `7.2×` more than `d=300`) |
| **P5: `false_consensus_risk` AUROC (Wrong vs. Correct Consensus)** | `0.329` | `0.410` | `0.371` | **Epistemic Limit Confirmed** — correct factual answers saturate semantically faster than wandering wrong rationalizations |

### Final Scientific Conclusion
- **Pillars 1 & 2 (Koopman EDMD, Triad/Orthogonal Dissent, Conformal Koopman Certification):** **PASS** out-of-the-box with zero-dependency `TfidfTextEncoder(max_features=30)` and remain strong under `hybrid_onnx`.
- **Pillar 3 (Belief Engine Stance & Cross-Session Theorem 2):** **Upgraded from FAIL → PASS on Stance Fidelity & Held-Out RMSE** (`Spearman +0.567 pre / +0.491 post`, `RMSE 0.4249` vs `0.4550` No-Change, `28.8%` non-zero cross-session Theorem 2 margins) when using `--encoder hybrid --proposition "<topic>"`.
- **Pillar 5 (DISSENT Adaptive Early Termination via ECP):** **Upgraded from PARTIAL/FAIL → PASS on Efficiency & Accuracy Preservation** under `--encoder hybrid` (`78%` ECP trigger at median R5, `81.0%` vs `81.0%` exact accuracy preservation, **`18.4%` character/token savings**).
- **Fundamental Epistemic Boundary (Pillar 4 Harmful Flip AUROC & Pillar 5 Wrong-Consensus Detection):** Even with neural dense + NLI encoders, unsupervised semantic saturation cannot determine whether a converged group agreed on a *factually true* or *factually false* answer—distinguishing harmful false consensus from genuine factual consensus requires external evidence/fact verification (as in DISSENT's Evidence Citation Augmentation).
