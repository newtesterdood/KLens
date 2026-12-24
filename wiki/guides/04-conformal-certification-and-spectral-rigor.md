# 04 · Conformal Certificates, Spectrum & Rigor

[← 03 · Geometric Triad, Chairs & Spectral Leverage](03-triad-dissent-and-procedural-chairs.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#04-conformal-certification-and-spectral-rigor) | [05 · Integrity, Belief Engine NLI, Channels & Geometry →](05-integrity-belief-engine-and-nli-stance.md)

**Full Title:** Split Conformal Koopman Certification (2610.28285), Multi-Mode Spectrum & Walk-Forward Rigor  
**Runtime / Dataset:** `tfidf + Split CP (--calibration-dir samples, 31 calibration traces)`  
**Research Basis:** Split Conformal Koopman Certificates (2610.28285) · Multi-Mode Non-Normality (2608.05956, 2506.15589)  
**Recorded Walkthrough Video:** [`walkthrough.mp4`](../media/04-conformal-certification-and-spectral-rigor/walkthrough.mp4) (553 KB, `1440×900` H.264)

## Prerequisites

- KLens Workbench running at `http://127.0.0.1:8765`.
- Local `samples/` directory available for `--calibration-dir samples` exchangeable Split CP.

## Walkthrough Video

<video src="../media/04-conformal-certification-and-spectral-rigor/walkthrough.mp4" controls preload="metadata" width="100%"></video>

*Direct link:* [Open `walkthrough.mp4`](../media/04-conformal-certification-and-spectral-rigor/walkthrough.mp4)

## Original Source Research & References

- **[Conformal Koopman Certificates for Nonlinear Multi-Agent Consensus on Time-Evolving Graphs](https://arxiv.org/abs/2610.28285)** — Indrakshi Dey and Nicola Marchetti (2026) (`arXiv:2610.28285`) · Modules: `spectral.py, vis_conformal.py, evidence.py`
- **[Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis](https://arxiv.org/abs/2608.05956)** — Nuzhat Khan and Indrakshi Dey (2026) (`arXiv:2608.05956 [cs.MA]`) · Modules: `spectral.py, vis_spectrum.py, vis_basins.py`
- **[Multi-Agent, Multi-Scale Systems with the Koopman Operator](https://arxiv.org/abs/2506.15589)** — Craig Bakker (2025) (`arXiv:2506.15589 [math.DS]`) · Modules: `spectral.py, stream.py`
- **Foundational Lineage · Koopman Operator & EDMD/RFF** — Koopman (1931), PNAS 17(5):315–318; Mezić (2005), Nonlinear Dynamics 41:309–325; Rowley, Mezić, Bagheri, Schlatter & Henningson (2009), J. Fluid Mech. 641:115–127 et al. (`8 classical works`) · Modules: `spectral.py, vis_spectrum.py, vis_basins.py`
- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)

## What This Study Tests (Plain-English Intuition)

A raw Koopman eigenvalue `|λ₂| = 0.90` tells you how fast disagreement *might* decay asymptotically, but on finite real-world transcripts an uncalibrated `C = 1` envelope fails 76–100% of the time—and non-normal matrices can even surge *upward* transiently before decaying! This walkthrough enables exchangeable **Split Conformal Prediction** (`--calibration-dir samples`) to certify finite-sample deadline curves `T_CK(ε)`, sweeps RFF dictionary width `D` to guard against spurious modes, and audits causal 1-step walk-forward predictive skill.

## Why the Math Works (Mechanism & Formula Breakdown)

- **Split Conformal Koopman Certificates (`arXiv:2610.28285` Thm 1 & Cor 1):** Calibrates the finite-sample envelope prefactor `q_{1-δ}` from held-out trajectory nonconformity scores `s(ζ)` across `--calibration-dir`, certifying simultaneous deadline curves `T_CK(ε) = ceil(ln(ε / q_{1-δ}) / ln(ρ̂))` across all tolerances `ε` without recalibration.
- **§IV-4 Conditioning Sweep (`κ(W)` vs. `D`):** Sweeps Random Fourier Feature width `D ∈ {10, 25, 50, 100, 150, 200}` and monitors right-eigenvector condition number `κ(W)` so ill-conditioned dictionary-induced near-unit eigenvalues trigger `SPURIOUS_EIGENVALUE_WARNING`.
- **Non-Normal Transient Growth (`spectrum`) & Walk-Forward Rigor (`rigor`):** Overlays exact operator norm `‖K_sub^k‖₂` against `|λ₂|^k` (exposing Henrici non-normality `ν_F` overshoot) and pairs every `T_cert` with causal 1-step out-of-sample `WF Fit Conf` and zero-PCA-distortion `d`-dim alignment shifts `ΔS_{ij}`.

## How to Read the Visual Evidence

- **Conformal Plate (Step 1):** Solid Indigo envelope borders denote exchangeable `SPLIT CP` (vs. dashed Ochre for non-exchangeable single-trace empirical bounds). Check `q_{1-δ}`, `T_CK(0.05)`, and the §IV-4 `κ(W)` curve.
- **Multi-Mode Spectrum (Step 2):** Inspect secondary modes `|λ₃..λ₅|`, complex oscillation periods (limit cycles), and whether `‖K_sub^k‖₂` bulges above `|λ₂|^k`.
- **Spectral Rigor (Step 3):** Verify causal walk-forward EDMD beats persistence (`WF Fit Conf`) and read exact full-`d` pairwise shifts `ΔS_{ij}` directly from the matrix.

## What Would Falsify This Result

> If enabling `--calibration-dir samples` still reports `rolling_empirical`, hides `q_exact = ∞` when `n_cal < 9` at `δ = 0.10`, or certifies a finite deadline when `|λ₂| >= 1.0`, conformal certification is invalid.

## Verified Readings Summary

| Metric | Measured Value |
|---|---|
| `config_pill` | `tfidf · adaptive · Split-CP` |
| `cli_preview` | `klens ui samples/boardroom_deadlock_polarization.jsonl --encoder tfidf --calibration-dir samples` |
| `lambda_2` | `0.9597` |
| `t_cert` | `73` |
| `t_ck` | `94` |
| `k_star` | `3.9592` |

## Step-by-Step Manual Reproduction

### Step 1: Enable Split CP (--calibration-dir samples) and audit Conformal Koopman Certificates (conformal)

1. Open **CLI-First Run Configuration**, select **`tfidf`** (for fast 31-trace Split CP calibration), expand **Advanced Analysis, Certification & Cast Flags**, and enter `samples` in **`--calibration-dir (Split CP)`**.
2. Confirm the masthead Config pill appends **`Split-CP`**, then analyze `samples/debate_bush_clinton_perot_1992_full.json` and open **`Lens Plate (27) → conformal`**.

**Full-Viewport Capture (`step-01.png`):**

![Step 1: Enable Split CP (--calibration-dir samples) and audit Conformal Koopman Certificates (conformal)](../media/04-conformal-certification-and-spectral-rigor/step-01.png)

#### Zoomed Verification Reading (2×): Conformal Koopman Plate — Theorem 1, Corollary 1 & §IV-4 κ(W) Sweep

![Conformal Koopman Plate — Theorem 1, Corollary 1 & §IV-4 κ(W) Sweep](../media/04-conformal-certification-and-spectral-rigor/zoom-01-conformal-plate.png)

> Split CP calibrated (tfidf · adaptive · Split-CP): simultaneous deadline curve T_CK(ε) (T_CK=94), q_{1-δ}, and RFF width conditioning guard.

**How to Verify Your Reading:** Config pill shows `Split-CP`, CLI preview includes `--calibration-dir samples`, and the `conformal` plate renders solid Indigo exchangeable Split CP envelopes, Corollary 1 `T_CK(ε)`, and the §IV-4 `κ(W)` width sweep.

### Step 2: Inspect Multi-Mode Spectral Waterfall (spectrum): |λ₂..λ₅|, Period Radar & Henrici Non-Normality

1. Switch the active lens from `conformal` to **`spectrum`**.
2. Inspect the multi-mode eigenvalue waterfall (`|λ₂..λ₅|`), complex period radar, and exact operator norm `‖K_sub^k‖₂` overlaid against `|λ₂|^k` to check for Henrici non-normal transient overshoot.

**Full-Viewport Capture (`step-02.png`):**

![Step 2: Inspect Multi-Mode Spectral Waterfall (spectrum): |λ₂..λ₅|, Period Radar & Henrici Non-Normality](../media/04-conformal-certification-and-spectral-rigor/step-02.png)

#### Zoomed Verification Reading (2×): Multi-Mode Spectrum & Non-Normal Transient Overshoot

![Multi-Mode Spectrum & Non-Normal Transient Overshoot](../media/04-conformal-certification-and-spectral-rigor/zoom-02-spectrum-plate.png)

> Tracks secondary modes |λ₃..λ₅|, oscillatory complex periods, and exact operator norm ‖K_sub^k‖₂ vs. dashed |λ₂|^k.

**How to Verify Your Reading:** Spectrum plate displays secondary modes, complex periods, and non-normal operator norm curve cleanly.

### Step 3: Inspect Spectral Rigor (rigor): Causal 1-Step Walk-Forward Skill & Exact d-Dim Alignment Shift

1. Switch the active lens to **`rigor`**.
2. Verify causal 1-step walk-forward EDMD error vs. persistence (`WF Fit Conf`) alongside the full-`d` pairwise alignment shift matrix `ΔS_{ij}`.

**Full-Viewport Capture (`step-03.png`):**

![Step 3: Inspect Spectral Rigor (rigor): Causal 1-Step Walk-Forward Skill & Exact d-Dim Alignment Shift](../media/04-conformal-certification-and-spectral-rigor/step-03.png)

#### Zoomed Verification Reading (2×): Spectral Rigor — Walk-Forward OOS Skill & Full-D ΔS_ij

![Spectral Rigor — Walk-Forward OOS Skill & Full-D ΔS_ij](../media/04-conformal-certification-and-spectral-rigor/zoom-03-rigor-plate.png)

> Pairs causal walk-forward prediction error vs. persistence (WF Fit Conf) with zero-PCA-distortion pairwise shifts ΔS_ij.

**How to Verify Your Reading:** Rigor plate displays causal out-of-sample walk-forward error (`WF Fit Conf`) and exact `N × N` zero-PCA-distortion shifts `ΔS_{ij}`.

## Notes & Troubleshooting

- Without `--calibration-dir`, KLens falls back to dashed-Ochre `rolling_empirical` single-trace bounds and explicitly flags non-exchangeability.
- At `δ = 0.10`, formal Split CP requires `n_cal >= 9` traces for a finite `q_{1-δ}`; smaller pools explicitly report `q_exact = ∞` alongside empirical `q_max`.

---

[← 03 · Geometric Triad, Chairs & Spectral Leverage](03-triad-dissent-and-procedural-chairs.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#04-conformal-certification-and-spectral-rigor) | [05 · Integrity, Belief Engine NLI, Channels & Geometry →](05-integrity-belief-engine-and-nli-stance.md)
