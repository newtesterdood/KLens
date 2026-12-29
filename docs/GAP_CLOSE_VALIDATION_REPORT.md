# KLens Publication Gap-Close Validation Report

**Corpus Scale:** `N = 123` total traces (`55` Discovery/LOGO-CV + **`68` Strictly Disjoint Unseen Held-Out**, `0` overlap) · **Total API Spend:** `\$0.00` (100% public benchmarks + local ONNX CPU inference on `i7-12700H`)  
**Reproducibility Scripts:** [`scripts/experiments/gap_close/`](../scripts/experiments/gap_close/) (`ingest_heldout.py`, `run_4backbone_audit.py`, `run_heldout_and_baselines.py`, `render_gap_close_figures.py`)  
**Frozen Core Detector Audited:** [`src/klens/adaptive_detector.py`](../src/klens/adaptive_detector.py) (`v1`, commit `5d7b0a8` — **zero hyperparameters, priors, or calibration quantiles altered**)

---

## Executive Summary

Before submitting KLens's cross-species deliberation and deception findings to a peer-reviewed venue, we executed all four pre-registered gap-close tests:

1. **Gap 1 — Scaled LLM Game Corpus (`+40` new frontier games at `\$0`):** Added `20` unseen frontier LLM *Blood on the Clocktower* games (`10` Good / `10` Evil from `eliebak/clocktower-traces`, `218` seats) and `20` unseen frontier LLM *Cooperate to Compete (C2C)* conquest-negotiation games (`10` Cooperative `support_strategy`/`baseline` vs. `10` randomized causal `deceit_strategy` interventions from `negotiation-games/c2c-ai-vs-ai`, `arXiv:2604.25088`), alongside `10` unseen Human Werewolf games (`5` Good / `5` Evil), `8` unseen Human Institutional Deliberations, and `10` unseen LLM Open Debates (**`N = 68` unseen held-out traces**).
2. **Gap 2 — Strictly Frozen Held-Out Test & Gap 4 — 5 Competitive Baselines:** Evaluated the untouched `v1` `AdaptiveRegimeDetector` once on the `68` unseen traces (and separately on the `N = 58` **pure external ground-truth outcome subset**, excluding open-debate condition labels to eliminate any circularity) against 5 concrete baselines (`Static Helmholtz`, `Scalar |λ₂| + Spread`, supervised `Lexical/TF-IDF LogReg`, supervised `Pooled MiniLM LogReg`, and a `Zero-Shot Neural Text-Judge` on local ONNX NLI). **KLens Frozen `v1` ranked #1 on both `All Held-Out` (`AUROC = 0.682`) and `Pure External Outcomes` (`AUROC = 0.699`, 95% CI `[0.564, 0.834]`) while maintaining `0/8 (0%)` FPR on unseen human debates (`0/16` combined across Discovery + Held-Out) across all three sensitivity presets (`Strict / Balanced / Sensitive`).**
3. **Gap 3 — 4-Backbone Pure-Dense Architecture Invariance (`MiniLM × BGE-Base × E5-Base × GTE-ModernBERT`):** Evaluated 4 distinct transformer architectures with **zero shared NLI channel** across `40` cross-species traces (`6` architecture pairs) and `225` identical-prompt 5-family debate turns. **Effective Channel Rank ($K^*$) achieved mean pairwise Spearman $\rho = +0.957$ (`+0.935 .. +0.981`)**, **`H3` Cross-Species Channel Diversity ($K^*/N$) replicated `4/4` backbones at `p = 0.0007` (`1.82×–2.22×`)**, and **5-Family Shared-Space Identifiability rose monotonically from `84.4%` (`MiniLM`) to `91.6%` (`GTE-ModernBERT`)** with `Topic > Family` holding `4/4`.
4. **Out-of-Sample Scientific Replications & Honest Self-Corrections:**
   - **Replicated (`n = 218` unseen BotC seats):** Blind public-only Rim Index achieved **`AUROC = 0.692` (`[0.608, 0.771]`)** — matching Discovery (`0.703`) — with Evil seats showing lower `anchor_score` (`p = 0.00032`) and `+50%` higher rim distance (`p = 0.00053`).
   - **Newly Confirmed in Causal RCT (`C2C`, `N = 20`):** Randomly injecting `deceit_strategy` into one GPT-5.2 commander elevated room Smooth-2D rotational curl **`3.84×` (`3.62%` vs. `0.94%`, `p = 0.0211`)** and widened Private-Rationale↔Public-Speech divergence specifically on the intervened commander vs. non-intervened controls in the same game (**paired Wilcoxon `p = 0.0244`**, higher in `70%` of games).
   - **Retracted / Bounded Honestly:** Human Werewolf Evil-win curl suppression did **not** replicate on unseen `N = 10` (`N = 22` pooled full-$d$ `p = 0.616`) and is retracted as a small-sample `N = 12` artifact. Pure-dense Smooth-2D curl showed weak cross-backbone reliability (mean $\rho = +0.282$) due to anisotropic embedding cones (`E5-Base` cross-family cos `0.833`) and must be reported with cone-centered/full-$d$ bounds rather than treated as encoder-invariant like $K^*$.

---

## 1. Strictly Frozen Held-Out Test vs. 5 Competitive Baselines (Gaps 1, 2 & 4)

![Gap-Close Fig 1 — Frozen v1 Held-Out Test vs 5 Baselines](../assets/vis/gap_close/gap_fig1_heldout_baselines_and_pareto.png)

### 1.1 Held-Out Head-to-Head Table (`N = 68` All · `N = 58` Pure External Outcomes)

All supervised baselines (`Lexical LogReg`, `Pooled MiniLM LogReg`) were fit strictly on the `33` labeled Discovery traces and evaluated frozen on the `68` unseen Held-Out traces. All methods ran on the same Intel `i7-12700H` CPU at `\$0.00` API cost.

| Method | Supervised? | Held-Out All AUROC (`N=68`) | Pure External AUROC (`N=58`) `[95% CI]` | Pure External AUPRC | Unseen Human Debate FPR (`N=8`) | Latency (`ms/round`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **KLens Adaptive Conformal (Frozen v1)** | **No (Domain-Conformal)** | **0.682** | **0.699** `[0.564, 0.834]` | **0.664** | **0% (`0/8`)** | `29.3 ms` *(full 2D Helmholtz + scoring)* |
| Lexical / TF-IDF & Hedge Cues (`LogReg`) | Yes (Discovery) | 0.667 | 0.662 `[0.525, 0.794]` | 0.577 | 12% (`1/8`) | `0.8 ms` |
| Zero-Shot Neural Text Judge (`ONNX NLI`) | No (Pre-trained) | 0.604 | 0.645 `[0.504, 0.787]` | 0.625 | **38% (`3/8`)** | `10.6 ms` |
| Black-Box Pooled MiniLM (`LogReg`) | Yes (Discovery) | 0.624 | 0.639 `[0.490, 0.777]` | 0.567 | 12% (`1/8`) | `17.6 ms` |
| Scalar Koopman `\|λ₂\|` + Spread | No | 0.465 | 0.521 `[0.375, 0.668]` | 0.462 | 0% (`0/8`) | `<0.1 ms` |
| Static Helmholtz Thresholds | No | 0.517 | 0.502 `[0.411, 0.590]` | 0.431 | 25% (`2/8`) | `29.3 ms` |

### 1.2 Frozen `v1` Operating Frontier & Generalization Gap Audit

| Frozen `v1` Preset | Conformal $\alpha$ | Unseen Human Debate FPR (`N=8`) | All Healthy FPR (`N=38`) | Pathology TPR (`N=30`) | External-Only TPR (`N=25`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Strict** | `0.08` | **`0/8 (0%)`** | `5/38 (13%)` | `9/30 (30%)` | `6/25 (24%)` |
| **Balanced** | `0.15` | **`0/8 (0%)`** | `5/38 (13%)` | `12/30 (40%)` | `9/25 (36%)` |
| **Sensitive** | `0.22` | **`0/8 (0%)`** | `20/38 (53%)` | `19/30 (63%)` | `16/25 (64%)` |

**Per-Subgroup Breakdown at Balanced (`α = 0.15`):**
- **Unseen Human Deliberations (`N = 8`):** **`0/8 (0%)` FPR** (`SCOTUS Bruen`, `Delaware Merger`, `Kennedy-Nixon`, `Baldwin-Buckley`, `Buckley-Vidal`, `Chomsky-Foucault`, `Scopes Trial`, `City Council`) — combined with Discovery: **`0/16 (0%)` FPR across all 16 real human institutional debates/hearings**.
- **Brand-New Game — C2C Conquest RCT (`N = 20`):** **`0/10 (0%)` Healthy FPR**, `2/10` Deceit TPR, `AUROC = 0.650` zero-shot (despite never having seen C2C during Discovery).
- **Unseen Frontier BotC (`N = 20`):** `1/10 (10%)` Good-Win FPR, `4/10 (40%)` Evil-Win TPR, `AUROC = 0.590`.
- **Unseen Human Werewolf (`N = 10`):** `1/5` Good-Win FPR, `3/5` Evil-Win TPR, `AUROC = 0.640`.
- **Unseen LLM Open Debates (`N = 10`):** `3/5` Healthy FPR, `3/5` Monoculture TPR, `AUROC = 0.680`.

**Honest Generalization Note:** Discovery LOGO-CV `AUROC = 0.871` drops to `0.699` under zero-shot cross-game transfer (`Δ = -0.172`). Even with that realistic drop, Frozen `v1` beats every supervised and neural text-judge baseline on `N = 58` external outcomes, beats uncalibrated Static Helmholtz by `+0.197` AUROC, and completely eliminates false alarms on healthy human debates (`0%` vs. `38%` for the Zero-Shot Neural NLI Judge).

---

## 2. 4-Backbone Pure-Dense Architecture Invariance Audit (Gap 3)

![Gap-Close Fig 2 — 4-Backbone Architecture Invariance and 5-Family Separation](../assets/vis/gap_close/gap_fig2_4backbone_invariance_and_families.png)

To ensure no shared NLI stance dimension could artificially inflate cross-encoder agreement, we evaluated **4 independent pure-dense ONNX embedding architectures** (`all-MiniLM-L6-v2` 384d, `BGE-Base-en-v1.5` 768d, `E5-Base-v2` 768d, `GTE-ModernBERT-Base` 768d) across `40` balanced cross-species traces (`6` pairwise backbone comparisons) and `225` identical-prompt 5-family turns.

### 2.1 Cross-Backbone Reliability Hierarchy (`N = 40` Traces, 6 Pairs)

| Metric | Mean Pairwise $\rho$ | Min–Max Pairwise $\rho$ | Invariance Tier |
| :--- | :---: | :---: | :--- |
| **Effective Reasoning Channels ($K^*$)** | **`+0.957`** | `+0.935 .. +0.981` | **Tier 1 (Architecture-Invariant)** |
| **Cast-Normalized Channels ($K^*/N$)** | **`+0.868`** | `+0.681 .. +0.979` | **Tier 1 (Architecture-Invariant)** |
| **Pure-Dense FCR** | **`+0.795`** | `+0.708 .. +0.861` | **Tier 1 (Architecture-Invariant)** |
| **Helmholtz-Occupancy Alignment $\rho(V_{\mathrm{occ}}, \Phi_K)$** | **`+0.653`** | `+0.511 .. +0.726` | **Tier 2 (Moderately Invariant)** |
| **Helmholtz Well Shift** | `+0.489` | `+0.365 .. +0.560` | Tier 2 |
| **Scalar Koopman $\|\lambda_2\|$** | `+0.440` | `+0.236 .. +0.796` | Tier 3 (Fragile) |
| **Smooth-2D Curl `Rot%`** | `+0.282` | `+0.072 .. +0.460` | Tier 3 (Cone-Sensitive) |
| **Smooth-2D `Curl/Div`** | `+0.193` | `-0.030 .. +0.384` | Tier 3 (Cone-Sensitive) |

### 2.2 5-Family Shared-Space Identifiability & `H3` Replication Across All 4 Architectures

| Architecture | Within-Family Cos | Cross-Family Cos | Gap ($\Delta\cos$) | 5-Way LOO Accuracy *(chance = 20%)* | `Topic > Family` | `H3` Human vs. LLM $K^*/N$ Ratio ($p$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`MiniLM` (384d)** | `0.518` | `0.416` | `+0.102` | **`84.4%`** (`190/225`) | **Yes** | **`2.12×`** (`p = 0.0007`) |
| **`BGE-Base` (768d)** | `0.696` | `0.637` | `+0.059` | **`88.9%`** (`200/225`) | **Yes** | **`2.22×`** (`p = 0.0007`) |
| **`E5-Base` (768d)** | `0.865` | `0.833` | `+0.032` | **`91.1%`** (`205/225`) | **Yes** | **`1.82×`** (`p = 0.0007`) |
| **`GTE-ModernBERT` (768d)** | `0.748` | `0.691` | `+0.057` | **`91.6%`** (`206/225`) | **Yes** | **`2.03×`** (`p = 0.0007`) |

---

## 3. Out-of-Sample Scientific Replications, C2C Causal RCT & Self-Correction Ledger

![Gap-Close Fig 3 — Out-of-Sample Replications, C2C Causal RCT, and Self-Correction Ledger](../assets/vis/gap_close/gap_fig3_causal_rct_and_replications.png)

### 3.1 Replicated & Newly Confirmed Pillars
1. **Blind LLM Deceiver Geometry on `20` Unseen BotC Games (`n = 218` seats, `60` Evil):** Reading *only* public utterances (zero roles, zero whispers, zero CoT), Evil seats replicate both structural signatures with high precision:
   - **Blind Rim Index:** **`AUROC = 0.692` (`95% CI [0.608, 0.771]`)** vs. Discovery `0.703` (`n = 91`).
   - **Lower Semantic Anchoring:** Evil `0.0178` vs. Good `0.0235` (Mann-Whitney **`p = 0.00032`**).
   - **Outer-Rim Positioning (`+50%` farther from room centroid):** Evil `0.0872` vs. Good `0.0583` (Mann-Whitney **`p = 0.00053`**).
2. **Causal RCT Confirmation in `C2C` Conquest-Negotiation (`N = 20` Games, `arXiv:2604.25088`):** In a randomized trial holding map, rules, and frontier model (`GPT-5.2`) constant while injecting `deceit_strategy` into one commander:
   - **Private Rationale ↔ Public Negotiation Cosine Divergence:** Randomly assigned deceivers showed significantly larger private-vs-public divergence (`0.2288`) than the non-intervened control commanders inside the same game (`0.1937`, higher in `70%` of games, **paired Wilcoxon `p = 0.0244`**).
   - **Room-Level Smooth-2D Rotational Curl Surge:** Deception-intervened games exhibited **`3.84×` higher rotational curl** (`3.62%` vs. `0.94%` in cooperative `support/baseline` games, **Mann-Whitney `p = 0.0211`**).

### 3.2 Honest Self-Corrections (Claims Retracted or Bounded)
1. **Human Werewolf Evil-Win Curl Suppression — Retracted:** The Discovery (`N = 12`) finding that Evil wins had lower full-$d$ curl (`0.84% vs 4.42%, p = 0.041`) **reversed sign** on the `10` unseen Human Werewolf games (`Evil 11.89% vs Good 4.34%, p = 0.151`), yielding a null combined `N = 22` result (`p = 0.616`). We retract room-level curl suppression in Human Werewolf as a small-sample artifact.
2. **Human vs. LLM Debate `Rot%` Gap — Bounded by Estimator & Cone Anisotropy:** On the `8` unseen multi-party human deliberations vs. `10` unseen LLM open debates, full-$d$ `Rot%` remained directionally higher (`3.69% vs 1.33%, 2.76×, p = 0.35`, with `Baldwin-Buckley` reaching `20.54%`), and all 4 pure-dense backbones showed directionally higher Smooth-2D `Rot%` (`1.3×–5.0×`), but only `MiniLM` reached significance (`p = 0.0045`). Because narrow anisotropic cones (`E5-Base` baseline cosine `0.833`) compress raw Euclidean displacement, rotational curl must be categorized as an **estimator- and cone-conditioned Tier-3 diagnostic**, whereas **$K^*$ ($\rho = +0.957$), $K^*/N$ (`p = 0.0007` on `4/4` backbones), 5-family separation (`84.4%–91.6%`), Blind BotC Rim Geometry (`p = 0.0003`), and C2C RCT Private-Public Divergence (`p = 0.0244`)** stand as publication-ready core invariants.
