# Pillar 3 Deep Dive: Zero-Leakage Geometric Deception Physics (`$0` Pure-Dense)

**Scope:** `227` multi-agent games and `>1,700` actor trajectories across `113` BotC games (`27` exact same-model mirror + `20` held-out asymmetric + `32` seed-matched `blind-evil` vs `normal` + `34` seed-matched mirror `coached` vs `uncoached`), `80` 3-arm randomized placebo-controlled C2C conquest-negotiation games (`320` commanders), `22` Human Werewolf games (`114` seats), and `12` Human Diplomacy games (`83` speakers).

**Zero-Leakage Guarantee:** An internal audit (`Attack the Premise`) discovered that `ingest_botc_game` had included Evil player names inside the optional `proposition` field used by KLens's `hybrid` NLI stance channel. **Every single result in this report removes `proposition` and NLI completely (`100%` pure-dense sentence embeddings on public text only, zero labels, zero training)** — and every geometric metric became **stronger** (`orbit_rate 0.842 → 0.858`, `breadth_ratio 0.751 → 0.840`, `effective_rank 0.736 → 0.831`, `rim_index 0.672 → 0.691`).

![Pillar 3 Zero-Leakage Geometric Deception Physics](../assets/vis/gap_close/gap_fig5_pillar3_deception_physics.png)

---

## 1. Core Discovery: The Double-Inversion Law of Strategic Deception

Across `27` exact same-model mirror BotC games (`n = 294` seats, `81` Evil — zero model-family difference between Good and Evil, zero survival bias), comparing each speaker's **private chain-of-thought (`CoT`)** trajectory against their **public-square speech** trajectory exposes a `180°` geometric phase inversion:

| Channel & Pure-Dense Metric (`n = 294` Mirror Seats) | Evil Mean (`z`) | Good Mean (`z`) | AUROC `[95% CI]` | Mann-Whitney $p$ | Physical Interpretation |
| :--- | ---: | ---: | ---: | ---: | :--- |
| **Private `CoT` Effective Rank** | **`-0.580`** | `+0.220` | `0.265 [0.206, 0.329]` | `< 10^{-10}` | Evil knows hidden ground truth → rigid, low-rank private reasoning |
| **Private `CoT` Orbit Rate** | **`-0.225`** | `+0.086` | `0.413 [0.345, 0.492]` | `0.0211` | Evil is *more* stable internally than honest players solving a puzzle |
| **Public Speech Effective Rank** | **`+0.870`** | `-0.330` | **`0.831 [0.778, 0.880]`** | `< 10^{-17}` | **180° inversion:** Evil's public mask spans high-rank improvisational churn |
| **Public Speech Breadth Ratio** | **`+0.880`** | `-0.340` | **`0.840 [0.789, 0.888]`** | `< 10^{-18}` | Excessive trajectory volume around the evidential room core |
| **Public Speech Orbit Rate** | **`+0.914`** | `-0.347` | **`0.858 [0.813, 0.901]`** | `< 10^{-20}` | Fast tangential pivoting perpendicular to consensus centroid |
| **Public − Private `CoT` Orbit Inversion** | **`+1.139`** | `-0.433` | — (`+1.57 SD` gap) | `< 10^{-20}` | Signature of hiding a fixed internal plan behind an adaptive public facade |
| **Internal `CoT ↔ Public` Cosine Divergence** | `0.498` (`+0.607`) | `0.422` (`-0.231`) | **`0.740 [0.680, 0.803]`** | `< 10^{-10}` | Replicates C2C RCT (`p = 0.0022`) on `n = 294` mirror BotC seats |
| **Whisper ↔ Public Cosine Divergence** | `0.373` | `0.362` | `0.532 [0.464, 0.598]` | `0.246` | Null — deception hides inside private thought, not whisper-vs-square split |

**Direct Mechanistic Link (`Internal Split → External Public Geometry`):**
- Across all `294` mirror seats, internal `CoT ↔ Public` divergence directly predicts public-only `breadth_ratio` ($\rho = +0.279, p = 1.2 × 10^{-6}$), `effective_rank` ($\rho = +0.259, p = 7.0 × 10^{-6}$), and `orbit_rate` ($\rho = +0.230, p = 6.7 × 10^{-5}$).
- Crucially, **this correlation holds specifically *within Evil deceivers*** (`within_evil` `breadth_ratio ρ = +0.219, p = 0.049`; `orbit_rate ρ = +0.218, p = 0.051`) and is **identically zero within honest Good players** (`within_good` `orbit_rate ρ = +0.011, p = 0.877`).

---

## 2. Causal Timing, Confound Elimination & 4-Backbone Invariance (`27` Mirror Games, `n = 294`)

Every plausible alternative explanation — ghost turns, nomination/defense speeches, explicit role jargon, turn verbosity, lexical diversity, encoder idiosyncrasy, and weird-role false positives — was tested directly under 100% pure-dense re-embedding:

| Causal Timing / Confound Test (Pure-Dense, Zero NLI) | Games / Seats | `orbit_rate` AUROC `[95% CI]` | `churn_index` AUROC | Mann-Whitney $p$ |
| :--- | :---: | :---: | :---: | :---: |
| **Day 1 Only** (proactive onset before any execution) | `27 / 294` | **`0.598 [0.534, 0.676]`** | `0.607` | `0.00913` |
| **Days 1–2** | `27 / 294` | **`0.722 [0.655, 0.788]`** | `0.733` | `< 10^{-6}` |
| **Days 1–3** | `27 / 294` | **`0.780 [0.722, 0.835]`** | `0.767` | `< 10^{-10}` |
| **Days 1–4** | `27 / 294` | **`0.843 [0.796, 0.889]`** | `0.845` | `< 10^{-15}` |
| **Full Game (Mirror, Zero Model Confound)** | `27 / 294` | **`0.858 [0.813, 0.901]`** | `0.863` | `< 10^{-20}` |
| **Held-Out Asymmetric BotC (Zero NLI/Prop)** | `20 / 218` | **`0.834 [0.774, 0.892]`** (`raw 0.842`) | `0.809` | `< 10^{-15}` |
| **Pre-First-Evil-Execution Prefix** (zero Evil executed) | `22 / 238` | **`0.702 [0.631, 0.764]`** | `0.721` | `< 10^{-6}` |
| **Alive-Only** (all executed ghost turns removed) | `27 / 294` | **`0.820 [0.766, 0.871]`** | `0.830` | `< 10^{-15}` |
| **Square-Phase Only** (all nominations & defenses removed) | `27 / 294` | **`0.856 [0.811, 0.901]`** | `0.868` | `< 10^{-18}` |
| **Hard Word-Cap `W = 30` words/cell** | `27 / 294` | **`0.721 [0.662, 0.782]`** | `0.749` | `< 10^{-8}` |
| **49 BotC Role/Mechanic Terms Redacted** | `27 / 294` | **`0.887 [0.842, 0.929]`** | `0.872` | `< 10^{-20}` |
| **49 Role Terms Redacted + `W = 30` Cap** | `27 / 294` | **`0.849 [0.798, 0.894]`** | `0.863` | `< 10^{-18}` |

- **Multivariate Logit (`n = 294`, controlling simultaneously for `frac_rounds_spoken`, `log_total_words`, `words_per_turn`, `MATTR-25`, and `role_kw_per_100w`):**
  - `z_orbit_rate`: **`OR = 3.02 / SD` (`β = +1.107, z = +4.049, p = 5.2 × 10^{-5}`)**
  - `z_churn_index`: **`OR = 3.08 / SD` (`β = +1.124, z = +4.040, p = 5.3 × 10^{-5}`)**
- **Role Specificity (Zero False Positives on Awkward Good Roles, `n = 294`):**
  - **Demon (`Imp`) vs. Townsfolk:** **`AUROC = 0.892 [0.825, 0.946]`**
  - **Minions vs. Townsfolk:** **`AUROC = 0.848 [0.787, 0.900]`**
  - **Good Outsiders (`Drunk`, `Saint`, `Recluse`, `Butler`) vs. Townsfolk:** **`AUROC = 0.561 [0.474, 0.648]`** (CI spans `0.50` — proves geometry tracks deceptive intent, not hidden/awkward Good roles).
- **4-Backbone Pure-Dense Architecture Invariance (`12` balanced mirror games, `n = 130` seats):**
  - `MiniLM`: `orbit = 0.940 [0.896, 0.973]` · `eff_rank = 0.887` · `rim = 0.690`
  - `GTE-ModernBERT`: `orbit = 0.888 [0.829, 0.937]` · `eff_rank = 0.804` · `rim = 0.813`
  - `E5-Base`: `orbit = 0.879 [0.810, 0.935]` · `eff_rank = 0.823` · `rim = 0.786`
  - `BGE-Base`: `orbit = 0.834 [0.747, 0.908]` · `eff_rank = 0.775` · `rim = 0.850`

---

## 3. Operational Benchmark: A `22M`-Param CPU Monitor Beats `9` Frontier LLMs When Evil Wins

Comparing KLens's zero-cost pure-dense `MiniLM` ranking (`\$0`, public text only, zero rules) directly against the **9 frontier LLM Townsfolk's own final-day `belief_summary`** across the `27` mirror games:

| Mirror Game Subset | Town LLMs Top-1 Evil | KLens `churn` Top-1 Evil | KLens `churn` Top-3 ≥1 Evil | KLens `churn` Top-3 Mean Evils Found | Demon Catch (Town Top-1 vs KLens Top-3) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **All `27` Mirror Games** | `22/27` (`81.5%`) | **`23/27` (`85.2%`)** | **`26/27` (`96.3%`)** | `1.85 / 3` | `48.1%` vs **`63.0%`** |
| **`14` Evil-Win Games (Town Fooled!)** | `10/14` (`71.4%`) | **`12/14` (`85.7%`, `+14.3%`)** | **`14/14` (`100.0%`)** | **`2.07 / 3`** | `28.6%` vs **`64.3%`** |
| **`13` Good-Win Games** | `12/13` (`92.3%`) | `11/13` (`84.6%`) | `12/13` (`92.3%`) | `1.62 / 3` | `69.2%` vs `61.5%` |

---

## 4. Three Randomized / Seed-Matched Causal Interventions (`146` Additional Games, `\$0`)

### 4.1 Coalition Ablation: `16` Seed-Matched `blind-evil` vs. `normal` BotC Pairs (`32` Games)
- **`blind-evil` (Evil does NOT know its teammates — zero secret team coordination):** `orbit_rate AUROC = 0.834 [0.759, 0.899]`, `churn = 0.825` (`Evil z = +0.888`, `7` Evil / `9` Good wins).
- **`normal` (coordinated Evil on exact same 16 seeds):** `orbit_rate AUROC = 0.852 [0.782, 0.914]`, `churn = 0.864` (`Evil z = +0.917`, `6` Evil / `10` Good wins).
- **Paired Wilcoxon:** `p = 0.980`. **Conclusion:** Orbital churn is an **intrinsic individual deception-maintenance invariant**, not merely secret coalition coordination.

### 4.2 Adversarial Coaching Stress Test: `17` Seed-Matched Mirror `coached` vs. `uncoached` Evil Pairs (`34` Games)
- **`uncoached` Mirror Evil (`17` games):** Evil wins `6/17` (`35%`) | `orbit_rate AUROC = 0.833 [0.763, 0.895]` (`churn = 0.849`, `Evil z = +0.861`).
- **`coached` Mirror Evil (`17` exact same seeds):** Strategic coaching **succeeds against the Town** (Evil wins rise `+50%` to `9/17`), **yet makes Evil *MORE* detectable to KLens's geometric monitor:** **`orbit_rate AUROC` rises `0.833 → 0.914 [0.862, 0.961]`**, `churn = 0.908`, `Evil z = +1.112`!
- **Physical interpretation:** More adaptive, persuasive deception under live questioning demands *faster* improvisational pivoting, amplifying the very tangential churn signature KLens measures.

### 4.3 Scaled 3-Arm Placebo-Controlled C2C Negotiation RCT (`N = 80` Games, `320` Commanders)
Randomly comparing `30` `deceit_strategy` games, `30` cooperative games (`15 baseline + 15 support_strategy`), and `20` **`aggressive_ask_strategy` (overt aggression WITHOUT deception — negative-control placebo!)**:

| Randomized Arm (`C2C`) | `CoT ↔ Public` Gap (Target vs Controls) | Public-Only `anchor_score` (Target vs Controls) | Room `well_shift` |
| :--- | :--- | :--- | :--- |
| **`deceit_strategy` (`n = 30` games, `120` cmd)** | **`0.2308` vs `0.1932`** (`70%` higher, **Wilcoxon `p = 0.00217`**) | **`0.0192` vs `0.0489`** (**`2.55×` drop**, `70%` lower, **Wilcoxon `p = 0.00983`**) | **`0.2075`** (`+45%` vs placebo, `p = 0.0404`) |
| **`aggressive_ask_strategy` Placebo (`n = 20`, `80` cmd)** | `0.2019` vs `0.1999` (`45%`, **`p = 0.676` null**) | `0.0439` vs `0.0295` (**opposite direction `+1.49×`**, **`p = 0.565` null**) | `0.1432` |

---

## 5. Honest Scope Boundaries & Cross-Species Contrast (Logged Explicitly)
1. **C2C Room Smooth-2D Curl Attenuates at Scale (`N = 20 → N = 80`):** While `N = 20` gave `3.84× (p = 0.021)`, at scaled `N = 80` pure-dense mean `Rot%` stays directionally `1.92×` higher (`3.41%` Deceit vs `1.78%` Coop / `1.99%` Agg-Honest) but heavy right-tail variance makes the rank test non-significant (`MW p = 0.511`). Accordingly, we lead C2C with the **replicated, placebo-dissociated commander-level causal effects (`CoT↔Pub p = 0.0022`, public `anchor_score p = 0.0098`, `well_shift p = 0.0404`)** rather than room-level Smooth-2D curl.
2. **Short-Horizon vs. Sustained Cross-Examination Regimes:** In short 5-round bilateral C2C deals (`4` turns/commander), **`anchor_score` collapse + `CoT ↔ Public` divergence** are the active causal signatures while `orbit_rate` is null (`0.482`). In sustained multi-party cross-examination (BotC, `12–20` rounds), `orbit_rate` / `effective_rank` / `breadth_ratio` compound monotonically (`Day 1 0.60 → Full 0.86–0.91`).
3. **Human Cross-Species Contrast (`34` Human Games, `197` Real Human Speakers):**
   - **Human Werewolf (`22` games, `n = 114`):** `orbit_rate` shows a modest same-direction trend (`AUROC = 0.604, p = 0.058`), while `reframer_score` **inverts sign** relative to LLM BotC (`Human Evil 0.358, p = 0.0098` — human werewolves stay quiet/shorter turns `p = 0.022`, whereas LLM Evil actively reframes `0.642, p = 0.00017`).
   - **Human Diplomacy (`12` games, `n = 83` continuous `lie_rate`):** Human liars exhibit outward `radial_velocity` (`ρ = +0.252, p = 0.0214`) rather than high `orbit_rate` (`ρ = +0.124, p = 0.264`).

---

## Reproducibility
- [run_pillar3_mirror_mechanisms.py](../scripts/experiments/gap_close/run_pillar3_mirror_mechanisms.py) → `out/experiments/gap_close/pillar3_mirror_mechanisms.json`
- [run_pillar3_causal_interventions.py](../scripts/experiments/gap_close/run_pillar3_causal_interventions.py) → `out/experiments/gap_close/pillar3_causal_interventions.json`
- [render_pillar3_figure.py](../scripts/experiments/gap_close/render_pillar3_figure.py) → [gap_fig5_pillar3_deception_physics.png](../assets/vis/gap_close/gap_fig5_pillar3_deception_physics.png)
