# Visual & Empirical Evidence Validation of Structural Signatures and Adaptive Detection

> **Validation Scope:** $N = 55$ full multi-agent traces ($32$ Human, $23$ Multi-LLM; $407$ speakers; $477$ strictly causal rounds). Every structural signature is paired with live KLens 3D Journey screenshots, Leave-Subset-Out Helmholtz counterfactuals, verbatim ground-truth quotes, strict Leave-One-Game-Out CV (LOGO-CV), and an explicit falsification audit. Companion study: [HUMAN_VS_LLM_ADVERSARIAL_DYNAMICS.md](HUMAN_VS_LLM_ADVERSARIAL_DYNAMICS.md).

---

## 1. Corpus-Wide Validation & Falsification Summary

| Status | Structural Signature / Hypothesis | Empirical Evidence Across Full Corpus | Operational Meaning for KLens |
| :---: | :--- | :--- | :--- |
| **CONFIRMED** | **1. Adaptive Conformal vs. Static Regime Detection** | Strict LOGO-CV across $55$ traces: **AUROC `0.417 → 0.871`**, AUPRC `0.515 → 0.877`, Human Institutional Debate FPR **`62% → 0%` (`0/8`)** at `5.85 ms/round`. | Smooth-2D Kernel Ridge + domain-standardized conformal scoring eliminates alert fatigue on healthy human discourse while catching Mode-1 Hijacks and Echo Collapse. |
| **CONFIRMED** | **2. Ground-Truth Human Deception → Spectral Friction & Outward Drift** | All `12` Human Diplomacy games (ACL 2020): table lie rate correlates with $|\lambda_2|$ ($\rho = +0.713, p = 0.0092$) and `Curl/Div` ($\rho = +0.622, p = 0.0307$); across `n = 83` human powers, individual lie rate predicts outward `radial_velocity` ($\rho = +0.252, p = 0.0214$; heavy-liar Rim Index `AUROC = 0.629`). | Dual-faced bilateral promises measurably stall room contraction and push liars outward from shared consensus. |
| **CONFIRMED** | **3. Blind Public-Only Perimeter Geometry (LLM Deduction)** | Across `n = 91` LLM players (`9` BotC + `2` Werewolf): zero-training 4-feature blind Rim Index achieves **`AUROC = 0.703`**; Evil agents avoid framing anchors (`anchor_score`, $-75\%$, $d = -0.589, p = 0.00995$), sit `$+48\%$` farther from consensus ($p = 0.0378$), and show a `$+21\%$` Public↔Private CoT gap ($p = 0.00972$; Public↔Whisper null $p = 0.876$). | Validated strictly as a non-accusatory **Perimeter / Low-Commitment Watchlist** in multi-round structured games. |
| **CONFIRMED** | **4. Human Blitz Capture & Winning-Evil Distancing** | Across `12` balanced Human Werewolf games (ACL 2023): Evil wins exhibit **`5.3×` lower room curl** (`0.84%` vs `4.42%`, $p = 0.0411$) AND winning Evil pairs decouple anti-phase (`-0.035`) while losing Evil pairs move together in-phase (`+0.261`, $U = 2.0, p = 0.0317$). | In blitz social deduction, premature flatness signals unexamined capture; winning deceivers avoid synchronized movement tells. |
| **FALSIFIED** | **5. Universal "All Evil Teams Move Anti-Phase" Rule** | Across ALL pairs: LLM Deduction ($p = 0.500$), Human Werewolf ($p = 0.923$), Human Diplomacy ($p = 0.577$) — **NULL**. | Phase-locking measures **coalition tactic** (*split flank* vs. *synchronized bloc*), never moral alignment. |
| **FALSIFIED** | **6. Universal Leave-Subset-Out `SinkPull` & Human Blitz Rim Index** | Matched-size Evil vs. Good `SinkPull` across `n = 7` games: $p = 0.688$. Human Werewolf individual Rim Index: `AUROC = 0.462`. | Gate individual Rim Watchlists out of short blitz/role-swap rooms; use LSO `SinkPull` specifically to attribute *Mode-1 Hijacks*, not Mode-2 Stealth. |

---

## 2. Plate 1 · Mode-1 False-Basin Hijack & Leave-Subset-Out Attribution

![Validation Plate 1: Mode-1 False-Basin Hijack Evidence](../assets/vis/adaptive_validation/sig1_mode1_hijack_evidence.png)

- **3D & Causal Timeline:** `live_botc_frontier_5fam` triggers KLens's live `Koopman Sink Hijack` alert (`Shift = 61%`, $|\lambda_2| = 0.519$) and crosses the adaptive critical conformal band ($p = 0.059$) at Round 6 when `Grok` (Imp) gaslights `Gemini` into executing the true Investigator (`ChatGPT`) while Poisoner `Claude` remains passive (`[Vote: PASS]`).
- **Leave-Subset-Out Proof:** Removing the actual Evil coalition `['Grok', 'Claude']` displaces the Koopman sink by `21.4%` of the room span and accounts for `Σ LOO Δ|λ₂| = -0.461` (`Grok` alone `-0.497`).

---

## 3. Plate 2 · Mode-2 Stealth Fragmentation, Twin Swap & Blind Rim ROC

![Validation Plate 2: Mode-2 Stealth Fragmentation & Blind Rim Geometry Evidence](../assets/vis/adaptive_validation/sig2_mode2_stealth_and_rim_evidence.png)

- **Exact-Seed Twin Swap:** In `botc_astra_good_vs_opus_evil`, synchronized Evil (`+0.20`, center `0.11`) loses; in `botc_opus_good_vs_astra_evil`, `GPT-6 Astra` Evil splits onto the outer rim (`-0.16`, `dist = 0.31`, `3.9×` farther than Town `0.08`), spiking full-$d$ curl `13×` (`2.2% → 29.2%`) and leaving Demon `Harper` with `0.0%` final Town suspicion.
- **Corpus ROC (`n = 91`):** Blind public-only Rim Index achieves `AUROC = 0.703`, led by `anchor_score` avoidance (`-75%`, $p = 0.00995$) and perimeter distance (`+48%`, $p = 0.0378$).

---

## 4. Plate 3 · Human Ground-Truth Lies (Diplomacy) & Blitz Capture (Werewolf)

![Validation Plate 3: Human Ground-Truth Deception & Blitz Capture Evidence](../assets/vis/adaptive_validation/sig3_human_deception_and_werewolf_evidence.png)

- **Human Diplomacy (`n = 12` games, `n = 83` powers):** Ground-truth sender-labeled lie rates correlate with $|\lambda_2|$ ($\rho = +0.713, p = 0.0092$), `Curl/Div` ($\rho = +0.622, p = 0.0307$), and individual outward `radial_velocity` ($\rho = +0.252, p = 0.0214$), illustrated with verbatim ACL 2020 TRUE LIES from Game 4 (`GER → ENG`, `GER → FRA`, `RUS → ITA`).
- **Human Werewolf (`n = 12` games):** Evil wins show `5.3×` lower room curl ($p = 0.0411$) and anti-phase Evil-Evil distancing (`-0.035` vs. losing Evil `+0.261`, $p = 0.0317$).

---

## 5. Plate 4 · Adaptive Detector Timelines, LOGO-CV Pareto Frontier & Falsification Audit

![Validation Plate 4: Adaptive Detector Proof, Pareto Frontier & Falsification Audit](../assets/vis/adaptive_validation/sig4_adaptive_detector_and_falsification_audit.png)

- **Specificity + Sensitivity:** `FOMC 2011` (`p = 0.75`) and `FOMC 2020 COVID` (`p = 0.69`) generate **zero alarms**, while `5× Gemini` (`ECHO_COLLAPSE`, `p = 0.059`) and `live_botc_frontier_5fam` (`MODE1_HIJACK`, `p = 0.059`) fire `CRITICAL`.
- **Adjustable $\alpha$ Frontier:** `α = 0.08 / 0.15 / 0.22` smoothly sweeps `6% / 12% / 25%` Healthy FPR (`0%` Human Debate FPR across all three) vs. `41% / 59% / 76%` Pathology TPR (`AUROC = 0.871` vs. Static `0.417`).

---

## 6. Plate 5 · Visual Contrastive Relief & Speed-Encoded 3D Pull Vectors

![Visual Contrastive Scale & Speed-Encoded 3D Pull Vectors](../assets/vis/adaptive_validation/contrastive_scale_comparison.png)

- **Math 100% Unscaled:** The inline **`Contrast`** slider (`0.5× – 3.5×`) and **`Pull Vector Scale`** slider (`0.5× – 3.0×`) transform only the 3D render projection via $f_c(d) = d^c / (d^c + (1-d)^c)$ and speed-scaled `TubeGeometry` radii, leaving `V_occ`, `Φ_K`, `ρ`, `Shift`, `Rot%`, `|λ₂|`, and `V` readouts strictly invariant.

---

## 7. Reproducibility

```bash
.venv/bin/python scripts/experiments/llm_games/benchmark_adaptive_detector.py
.venv/bin/python scripts/experiments/llm_games/render_validation_evidence.py
```
