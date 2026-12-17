# Silence Policy Mechanism Ablation & Hawkes/Echo Placebo Audit

**Date:** 2026-12-16  
**Reproducibility:**
- Part 1 (543-trace Hawkes / causal echo / placebos / continuous basin OLS): `PYTHONPATH=. python3 -m scripts.benchmarks.wider_hawkes_benchmark`
- Part 2 (25-trace algebraically pure Mechanism A vs. Mechanism B vs. Clean A+B vs. Z-Mutating A+B ablation): `PYTHONPATH=. python3 -m scripts.benchmarks.silence_policy_ablation`

> **Full-Corpus Scale-Up Note:** Following this MiniLM audit, both suites were scaled across all **975 unique traces and 4 embedding backbones** (see [**FULL_CORPUS_BENCHMARK_REPORT.md**](FULL_CORPUS_BENCHMARK_REPORT.md)). At full corpus scale, `trueAB_070` showed zero net benefit over `gated` (`Δ rho = -0.001` to `-0.003`), confirming **`SilencePolicy.GATED`** with read-only `Z_cf` as KLens's sole default policy (`src/klens/state.py`).

---

## Executive Summary

Controlled placebos and algebraically pure mechanism ablations falsified three of four early hypotheses and isolated the exact `Z_cf` mutation invariant:

1. **Basin-conditional decay is falsified across both benchmarks.** In 543-trace controlled continuous OLS (`lag2_echo ~ basin_pull + lag1_echo + peer_stickiness + origin_round`), `lag1_echo` carries almost all predictive weight (`std_beta = 0.660–0.868`, `p = 0.000`) while `basin_pull` collapses to null in 3 of 4 cohorts (`p = 0.245–0.913`) and `0.066` in negotiations. On the 25-trace ablation, `basinAB` scored strictly worse than simple fixed-clock decay on proposition-rewording invariance (`+0.716` vs. `+0.733`).
2. **The apparent MALLM / negotiation "accumulating kernel" was 100% Simpson's paradox / right-censoring.** Stratified by origin round `t=1..4`, every single row in `mallm_llm_200` and `negotiation_78` is **flat across lags**. Early turns have larger initial orthogonal residuals $\|r_i(t)\|$, and only early turns survive to lags 4–5.
3. **Real placebos expose almost no causal directional echo in human traces under MiniLM:**
   - `institutional_human_15`: all-turn `fwd - rev` (time-reversed trace) is **null at every lag** (`p = 0.15–0.76`). Post-silence `fwd` decays cleanly ($\lambda = 0.353$, 95% CI `[0.200, 0.662]`, $t_{1/2} = 1.97$, $R^2 = 0.996$), **but** post-silence `rev` matches at lag 1 (`p = 0.52`) and is *significantly higher* at lags 3–4 (`-0.0303, p=0.005`; `-0.0545, p=0.000`) — speakers re-entering after silence respond to the room's past more strongly than the room echoes departed speakers.
   - `seantw_human_250` (`107` shared debate topics): **matched-topic cross-trace placebo equals or exceeds real forward echo at all 3 lags** (`0.0498, 0.0614, 0.0693` vs. `fwd = 0.0498, 0.0574, 0.0560`).
   - `negotiation_78` (shared Harbor Sport Park agenda): `fwd - rev` is strongly positive (`p = 0.000`), **but** same-agenda cross-trace placebo reproduces **75%–89%** of the raw MiniLM forward curve (before LOTO centering; see `FULL_CORPUS_BENCHMARK_REPORT.md` §5 for LOTO separation).
   - **Architectural decision:** Do **not** ship a Hawkes decay estimator or a causal `Echo` descriptor as a universal deliberation metric.
4. **Clean Mechanism A vs. B vs. A+B isolation (`n=25` sparse traces) exposed a hidden ego-motion leak in `Z_cf`-mutating decay:**
   - Mutating `Z_cf` directly (`mutZ_AB_030`) produced a mirage PASS jump (`8/13 → 10/13` and `6/13 → 8/13`) that came **100% from leaking faded `t-1` positions into ego-motion `v_i = Z_cf[t,i] - Z_cf[t-1,i]`** (`pendulum_score` & `wedge_score`), while simultaneously breaking faction-pole geometry (`bridge_score` dropped `F12/+0.64 → F9/+0.55`, wrecking `fomc_covid_2020` from `+0.81 → -0.04` and hurting `satellite_score` and `vortex_score`).
   - Keeping `Z_cf` strictly read-only (`InteractionState` invariant) and anchoring `v_i` to `t_prev_sp` permanently prevents this class of silent-speaker contamination.

---

## Part 1 — 543-Trace Hawkes Kernel, Real Placebos & Controlled Basin OLS

**Setup:** `OnnxDenseTextEncoder` (`all-MiniLM-L6-v2`), magnitude-weighted orthogonal innovation $\langle r_i(t), u_j(t+\tau) \rangle$ (`MIN_RESIDUAL_NORM = 0.15`), trace-level cluster bootstrap (`B = 800`, 95% CIs), single-exponential ($a e^{-\lambda(\tau-1)}$) and floor+exponential ($c + a e^{-\lambda(\tau-1)}$) fits. Runtime: `287.5s`.

### 1.1 All-Turn Forward Echo vs. Time-Reversed & Cross-Trace Placebos

| Cohort (`n_traces`) | Lag | `fwd` mean [95% CI] (`n_utt/tr`) | `rev` placebo | `fwd - rev` (`p_boot`) | `cross_pl` (topic match?) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`institutional_human_15`** (`15`) | 1 | `0.0494` `[.0381, .0626]` (`414/15`) | `0.0463` | `+0.0031` (`p=0.350`) | `0.0219` (cross-topic) |
| | 2 | `0.0420` `[.0347, .0509]` (`316/15`) | `0.0368` | `+0.0051` (`p=0.308`) | `0.0219` (cross-topic) |
| | 3 | `0.0393` `[.0296, .0510]` (`225/15`) | `0.0470` | `-0.0077` (`p=0.438`) | `0.0227` (cross-topic) |
| | 4 | `0.0383` `[.0254, .0563]` (`117/6`) | `0.0472` | `-0.0089` (`p=0.153`) | `0.0230` (cross-topic) |
| | 5 | `0.0480` `[.0334, .0825]` (`82/5`) | `0.0499` | `-0.0020` (`p=0.757`) | `0.0297` (cross-topic) |
| **`negotiation_78`** (`78`) | 1 | `0.0300` `[.0267, .0338]` (`1285/78`) | `0.0233` | `+0.0067` (`p=0.000`) | `0.0267` (**same agenda**) |
| | 2 | `0.0359` `[.0323, .0398]` (`1111/78`) | `0.0271` | `+0.0088` (`p=0.000`) | `0.0292` (**same agenda**) |
| | 3 | `0.0405` `[.0358, .0453]` (`915/78`) | `0.0258` | `+0.0147` (`p=0.000`) | `0.0323` (**same agenda**) |
| | 4 | `0.0486` `[.0423, .0555]` (`691/77`) | `0.0262` | `+0.0223` (`p=0.000`) | `0.0390` (**same agenda**) |
| | 5 | `0.0528` `[.0458, .0599]` (`491/77`) | `0.0289` | `+0.0238` (`p=0.000`) | `0.0399` (**same agenda**) |
| **`seantw_human_250`** (`250`) | 1 | `0.0498` `[.0467, .0532]` (`2748/250`) | `0.0468` | `+0.0031` (`p=0.088`) | `0.0498` (**same topic**) |
| | 2 | `0.0574` `[.0534, .0615]` (`1868/250`) | `0.0518` | `+0.0056` (`p=0.025`) | `0.0614` (**same topic**) |
| | 3 | `0.0560` `[.0511, .0616]` (`971/250`) | `0.0579` | `-0.0019` (`p=0.655`) | `0.0693` (**same topic**) |
| **`mallm_llm_200`** (`200`) | 1 | `0.0318` `[.0296, .0340]` (`2810/200`) | `0.0155` | `+0.0163` (`p=0.000`) | `0.0072` (cross-topic) |
| | 2 | `0.0341` `[.0316, .0368]` (`2347/200`) | `0.0132` | `+0.0210` (`p=0.000`) | `0.0076` (cross-topic) |
| | 3 | `0.0402` `[.0372, .0436]` (`1792/200`) | `0.0122` | `+0.0280` (`p=0.000`) | `0.0098` (cross-topic) |
| | 4 | `0.0493` `[.0446, .0537]` (`1199/200`) | `0.0127` | `+0.0366` (`p=0.000`) | `0.0108` (cross-topic) |
| | 5 | `0.0681` `[.0604, .0762]` (`600/200`) | `0.0137` | `+0.0544` (`p=0.000`) | `0.0156` (cross-topic) |

### 1.2 Post-Silence Echo Curves & Decay Fits (Lags with `n_utt >= 15`)

- **`institutional_human_15`:** Lag 1 `fwd = 0.0464` vs `rev = 0.0422` (`p = 0.523`); Lag 2 `fwd = 0.0336` vs `rev = 0.0427` (`p = 0.280`); Lag 3 `fwd = 0.0225` vs `rev = 0.0528` (`fwd - rev = -0.0303, p = 0.005`); Lag 4 (`n=9/4tr`) `fwd = 0.0238` vs `rev = 0.0783` (`p = 0.000`). Single-exp fit (lags 1–3): $\lambda = 0.3525$ (95% CI `[0.1996, 0.6621]`), $t_{1/2} = 1.97$, $R^2 = 0.9964$, **but `fwd <= rev` at lags 2–4**, refuting forward causal interpretation.
- **`negotiation_78`:** Lag 1 `fwd = 0.0276` (`fwd - rev = +0.0051, p = 0.000`); Lag 2 `fwd = 0.0207` (`fwd - rev = -0.0070, p = 0.055`); Lag 3 `fwd = 0.0415` (`p = 0.830`). Fit: $\lambda = 0.0$ (95% CI `[0.0, 0.2366]`), no monotone decay.
- **`seantw_human_250`:** Lag 1 `fwd = 0.0344` (`p = 0.028`); Lag 2 `0.0392`; Lag 3 `0.0194` — noisy ($R^2 = 0.464$) and below the same-topic cross-trace baseline (`0.050–0.069`).
- **`mallm_llm_200`:** `0` silent turns (100% dense participation).

### 1.3 Origin-Round Stratified Lag Table (Exposing Simpson's Paradox)

| Cohort | Origin `t` | Lag 1 | Lag 2 | Lag 3 | Lag 4 | Pattern |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **`mallm_llm_200`** | `t=1` | `0.0702` | `0.0661` | `0.0667` | `0.0674` | **Flat** (no growth) |
| | `t=2` | `0.0337` | `0.0318` | `0.0313` | `0.0311` | **Flat** |
| | `t=3` | `0.0226` | `0.0214` | `0.0223` | — | **Flat** |
| | `t=4` | `0.0154` | `0.0157` | — | — | **Flat** |
| **`negotiation_78`** | `t=1` | `0.0654` | `0.0794` | `0.0798` | `0.0791` | Flat after lag 1 |
| | `t=2` | `0.0306` | `0.0311` | `0.0316` | `0.0333` | **Flat** |
| | `t=3` | `0.0413` | `0.0396` | `0.0409` | `0.0373` | **Flat** |
| | `t=4` | `0.0133` | `0.0170` | `0.0132` | `0.0149` | **Flat** |
| **`institutional_human_15`** | `t=1` | `0.0709` | `0.0579` | `0.0497` | `0.0697` | U-shaped |
| | `t=2` | `0.0599` | `0.0431` | `0.0375` | `0.0372` | Mild decay |
| | `t=3` | `0.0334` | `0.0256` | `0.0314` | `0.0167` | Mild decay |
| | `t=4` | `0.0324` | `0.0189` | `0.0166` | `0.0159` | Mild decay |
| **`seantw_human_250`** | `t=1` | `0.0930` | `0.0897` | `0.0560` | — | Decay at lag 3 |
| | `t=2` | `0.0375` | `0.0224` | — | — | Decay |

### 1.4 Controlled Continuous Basin OLS (Trace-Cluster Bootstrapped `B=800`)

Model: `lag2_echo ~ basin_pull + lag1_echo + peer_stickiness + origin_round` (all standardized):

| Cohort (`n_rows`) | `basin_pull` $\beta$ [95% CI] (`p`) | `lag1_echo` $\beta$ [95% CI] (`p`) | `peer_stickiness` $\beta$ (`p`) | `origin_round` $\beta$ (`p`) |
| :--- | :---: | :---: | :---: | :---: |
| `institutional_human_15` (`316`) | `+0.0156` `[-.105, +.160]` (`0.913`) | **`+0.6598`** `[.517, .799]` (`0.000`) | `+0.0315` (`0.490`) | `-0.0889` (`0.130`) |
| `negotiation_78` (`1111`) | `+0.0656` `[+.023, +.110]` (`0.005`) | **`+0.6928`** `[.597, .776]` (`0.000`) | `+0.0075` (`0.800`) | `-0.1477` (`0.000`) |
| `seantw_human_250` (`1868`) | `+0.0245` `[-.018, +.068]` (`0.245`) | **`+0.6933`** `[.615, .761]` (`0.000`) | `+0.0459` (`0.015`) | `-0.1832` (`0.000`) |
| `mallm_llm_200` (`2347`) | `+0.0145` `[-.034, +.062]` (`0.488`) | **`+0.8682`** `[.826, .907]` (`0.000`) | `+0.0200` (`0.415`) | `-0.0318` (`0.043`) |

---

## Part 2 — 25-Trace Sparse-Participation SilencePolicy Ablation (Clean A vs. B vs. A+B)

**Setup:** `25` sparse-participation traces (`13` institutional/boardroom + `6` `neg_targeted_adv` + `6` `neg_all_coop`) × `4` encoders (`dense`, `hybrid_auto`, `hybrid_propA`, `hybrid_propB`), scaled consistency bar (`rho >= 0.5` on `>= 20/25`, `top` on `>= 15/25`, `sign` on `>= 20/25`).

In the algebraically pure isolation (`scripts/benchmarks/silence_policy_ablation.py`), `Z_cf` remains **100% untouched** for pure policies (zero ego-motion or faction-pole leakage) and only `_compute_centered_delta` is varied:
- **`gated`:** baseline (`Z_mean = c_unw`, `Delta_3d = Z_cf - c_unw`, ego-motion gated).
- **`trueA_030` / `trueA_070` / `trueA_inf`:** Pure Mechanism A (`Z_mean = c_w(t)` with $w_i = e^{-\lambda \Delta t_i}$; `trueA_inf` = spoken-only centroid; unshrunk `Delta_3d = Z_cf - c_w`).
- **`trueB_030`:** Pure Mechanism B (fixed unweighted `c_unw`, silent speakers' `Delta_3d` shrunk by $w_i(t)$, zero `Z_cf` mutation).
- **`trueAB_030` / `trueAB_070`:** Clean A+B (`Z_mean = c_w(t)` + silent `Delta_3d` shrunk by $w_i(t)$, zero `Z_cf` mutation).
- **`mutZ_AB_030`:** Naive `Z_cf`-mutating fade (included side-by-side to prove the ego-motion & faction-pole leak).

### 2.1 Clean 25-Trace Results: `dense_vs_hybrid_auto`

| Descriptor | `gated` | `trueA_030` | `trueA_070` | `trueA_inf` | `trueB_030` | `trueAB_030` | `trueAB_070` | `mutZ_AB_030` *(leaky)* |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `radial_velocity` | `P22(+.83)` | `P23(+.86)` | `P24(+.88)` | `P24(+.89)` | `P22(+.83)` | `P23(+.86)` | `P24(+.88)` | `P23(+.86)` |
| `anchor_score` | `P23(+.85)` | `P23(+.85)` | `P23(+.85)` | `P25(+.91)` | `P23(+.85)` | `P23(+.85)` | `P23(+.85)` | `P23(+.85)` |
| `orbiter_score` | `P24(+.90)` | `P25(+.91)` | `P25(+.93)` | `P25(+.92)` | `P24(+.90)` | `P25(+.91)` | `P25(+.93)` | `P25(+.94)` |
| `spiral_score` | `P22(+.82)` | `P23(+.85)` | `P23(+.86)` | `P24(+.89)` | `P22(+.82)` | `P23(+.85)` | `P23(+.86)` | `P23(+.82)` |
| `satellite_score` | `F14(+.64)` | `F14(+.64)` | `F14(+.64)` | `F14(+.64)` | `F14(+.64)` | `F14(+.64)` | `F14(+.64)` | **`F11(+.52)`** |
| `bridge_score` | `F13(+.73)` | `F13(+.73)` | `F13(+.73)` | `F13(+.73)` | `F13(+.73)` | `F13(+.73)` | `F13(+.73)` | **`F10(+.73)`** |
| `wedge_score` | `F19(+.77)` | `F19(+.77)` | `F18(+.75)` | `F16(+.68)` | `F19(+.78)` | `F19(+.77)` | `F18(+.76)` | `P20(+.86)*` |
| `reframer_score` | `P21(+.76)` | `P20(+.77)` | `P21(+.81)` | **`F18(+.68)`** | `P22(+.83)` | `P22(+.87)` | `P21(+.80)` | `P22(+.87)` |
| `shadow_score` | `P24(+.88)` | `P25(+.90)` | `P25(+.91)` | `P25(+.93)` | `P24(+.88)` | `P25(+.90)` | `P25(+.91)` | `P25(+.93)` |
| `pendulum_score` | `F19(+.95)` | `F19(+.95)` | `F19(+.95)` | `F19(+.95)` | `F19(+.95)` | `F19(+.95)` | `F19(+.95)` | **`P21(+.91)*`** |
| `vortex_score` | `F17(+.61)` | `F13(+.48)` | `F16(+.58)` | `F16(+.55)` | `F18(+.52)` | `F11(+.47)` | `F14(+.55)` | **`F11(+.47)`** |
| `procedural_score` | `P25(+.99)` | `P25(+.99)` | `P25(+.99)` | `P25(+.99)` | `P25(+.99)` | `P25(+.99)` | `P25(+.99)` | `P25(+.99)` |
| `effective_rank` | `P25(+.98)` | `P25(+.98)` | `P25(+.98)` | `P25(+.98)` | `P25(+.98)` | `P25(+.98)` | `P25(+.98)` | `P25(+.98)` |
| **TOTAL PASS /13** | **8/13** | **8/13** | **8/13** | **7/13** | **8/13** | **8/13** | **8/13** | **10/13*** |
| **MEAN RHO** | `+0.823` | `+0.820` | **`+0.834`** | `+0.825` | `+0.821` | `+0.827` | **`+0.832`** | `+0.824` |

### 2.2 Clean 25-Trace Results: `hybrid_propA_vs_propB`

| Descriptor | `gated` | `trueA_030` | `trueA_070` | `trueA_inf` | `trueB_030` | `trueAB_030` | `trueAB_070` | `mutZ_AB_030` *(leaky)* |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `radial_velocity` | `P20(+.68)` | `P21(+.72)` | `P22(+.72)` | **`P23(+.78)`** | `P21(+.69)` | `P21(+.72)` | `P22(+.72)` | `P21(+.72)` |
| `anchor_score` | `P24(+.88)` | `P24(+.88)` | `P24(+.88)` | `P24(+.91)` | `P24(+.88)` | `P24(+.88)` | `P24(+.88)` | `P24(+.88)` |
| `orbiter_score` | `P22(+.79)` | `P22(+.81)` | `P23(+.81)` | **`P24(+.86)`** | `P22(+.79)` | `P22(+.81)` | `P23(+.81)` | `P24(+.86)` |
| `spiral_score` | `F19(+.65)` | **`P21(+.70)`** | **`P21(+.71)`** | **`P23(+.78)`** | `F19(+.65)` | **`P21(+.70)`** | **`P21(+.71)`** | `P21(+.71)` |
| `satellite_score` | `F13(+.65)` | `F13(+.65)` | `F13(+.65)` | `F13(+.65)` | `F13(+.65)` | `F13(+.65)` | `F13(+.65)` | `F13(+.53)` |
| `bridge_score` | `F12(+.64)` | `F12(+.64)` | `F12(+.64)` | `F12(+.64)` | `F12(+.64)` | `F12(+.64)` | `F12(+.64)` | **`F 9(+.55)`** |
| `wedge_score` | `F18(+.73)` | `F17(+.73)` | `F14(+.68)` | `F15(+.69)` | `F18(+.73)` | `F17(+.72)` | `F15(+.69)` | `F16(+.72)` |
| `reframer_score` | `F16(+.54)` | `F16(+.54)` | `F15(+.53)` | `F17(+.55)` | `F18(+.58)` | `F17(+.59)` | `F17(+.58)` | `F17(+.59)` |
| `shadow_score` | `P22(+.81)` | `P22(+.78)` | `P22(+.81)` | `P21(+.82)` | `P22(+.81)` | `P22(+.78)` | `P22(+.81)` | `P22(+.82)` |
| `pendulum_score` | `F19(+.78)` | `F19(+.78)` | `F19(+.78)` | `F19(+.78)` | `F19(+.78)` | `F19(+.78)` | `F19(+.78)` | **`P20(+.81)*`** |
| `vortex_score` | `F13(+.44)` | `F14(+.44)` | `F15(+.47)` | **`F17(+.57)`** | `F15(+.43)` | `F14(+.46)` | `F15(+.53)` | `F14(+.46)` |
| `procedural_score` | `P25(+.97)` | `P25(+.97)` | `P25(+.97)` | `P25(+.97)` | `P25(+.97)` | `P25(+.97)` | `P25(+.97)` | `P25(+.97)` |
| `effective_rank` | `P24(+.92)` | `P24(+.92)` | `P24(+.92)` | `P24(+.92)` | `P24(+.92)` | `P24(+.92)` | `P24(+.92)` | `P24(+.92)` |
| **TOTAL PASS /13** | **6/13** | **7/13** | **7/13** | **7/13** | **6/13** | **7/13** | **7/13** | **8/13*** |
| **MEAN RHO** | `+0.730` | `+0.735` | `+0.736` | **`+0.762`** | `+0.732` | `+0.740` | **`+0.747`** | `+0.733` |

*\*Proof of the ego-motion leak:* `pendulum_score` is **100.0% identical** (`F19(+.95)` / `F19(+.78)`) across `gated`, `trueA_*`, `trueB_030`, and `trueAB_*`. It only jumped under `mutZ_AB_030` because mutating `Z_cf` injected centroid-fade steps into `v_i = Z_cf[t, i] - Z_cf[t-1, i]`, while simultaneously destroying `bridge_score` (`fomc_covid_2020`: `+0.81 -> -0.04`, `scotus_bruen`: `+0.80 -> +0.43`, `bush_1992_full`: `+0.86 -> +0.54`, `senate_ai_2023`: `+0.87 -> +0.57`).

---

## Final Engineering Ruling (Enforced in KLens)

1. **Retired permanently:** Hawkes decay estimator / universal causal `Echo` descriptor, basin-conditional silence decay, any `Z_cf`-mutating silence fade, and `trueAB_070` (retired after the 975-trace follow-up showed zero net gain over `gated`).
2. **Shipped invariants (`src/klens/state.py` & `src/klens/geometry.py`):** Read-only `Z_cf`, strict `spoken_mask <= present_mask`, `SilencePolicy.GATED` default, and ego-motion `v_i` anchored strictly to `t_prev_sp`.
