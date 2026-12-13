# KLens Upgrade Plan: Conformal Koopman Certification (`arXiv:2610.28285`)

**Primary Reference**: Indrakshi Dey & Nicola Marchetti, *Conformal Koopman Certificates for Nonlinear Multi-Agent Consensus on Time-Evolving Graphs*, `arXiv:2610.28285v1` (20 Oct 2026), [https://arxiv.org/abs/2610.28285](https://arxiv.org/abs/2610.28285).

---

## 1. Motivation & Root Diagnosis in KLens

KLens currently computes its convergence deadline in `src/klens/spectral.py` (`compute_koopman_metrics`) as:

$$T_{\text{cert}}(\varepsilon) = \left\lceil \frac{\log(1/\varepsilon)}{-\log |\hat{\lambda}_2|} \right\rceil$$

This formula implicitly sets the prefactor constant **$C = 1$** in the spectral decay envelope:

$$d_k := \|\Delta(k)\|_2 \le C \, |\hat{\lambda}_2|^k \, d_0, \qquad d_0 := \|\Delta(0)\|_2$$

As Dey & Marchetti (`arXiv:2610.28285`, §I & §III) prove, both classical choices for $C$ break down on nonlinear, non-normal, or time-evolving multi-agent systems:

1. **Uncalibrated $C = 1$ (current KLens default)**: Under-estimates deadlines whenever non-normal transient growth or EDMD rate estimation error causes $d_k > \hat{\rho}^k d_0$, producing zero finite-sample coverage guarantee.
2. **Condition-number bound $C = \kappa(W) = \|W\|_2 \|W^{-1}\|_2$**: Rigorous in linear theory, but severely over-conservative in practice — inflating predicted deadlines by **1.87–3.24×** in the paper's benchmarks and exploding when the EDMD dictionary admits near-collinear modes.
3. **Spurious near-unit eigenvalues under dictionary enrichment (§IV-4)**: Increasing the lifting dictionary dimension can inject spurious eigenvalues near $\lambda = 1$ (e.g., $|\hat{\lambda}_2| \approx 0.9986$, inflating deadlines 29×), whose primary observable signature is a sharp spike in $\kappa(W)$ (e.g., $168 \to 1168$).

**Core Upgrade Idea**: Keep KLens's RFF-EDMD Koopman operator to estimate the geometric decay rate $\hat{\rho} := |\hat{\lambda}_2| \in (0, 1)$, and apply **Split Conformal Prediction (CP)** to calibrate the single open scalar constant $C \mapsto q_{1-\delta}$ directly from empirical trajectory residuals.

---

## 2. Exact Mathematical Specification (`arXiv:2610.28285v1`)

### 2.1 Finite-Sample Conformal Quantile (Eq. 4 & Lemma 2)

Given $n$ calibration nonconformity scores $s_1, \dots, s_n \in \mathbb{R}_{\ge 0}$ sorted as $s_{(1)} \le \dots \le s_{(n)}$ and target miscoverage level $\delta \in (0, 1)$:

$$q_{1-\delta} := s_{\left(\lceil (1-\delta)(n+1) \rceil\right)}, \qquad s_{(j)} := +\infty \text{ for } j > n$$

Under exchangeability of the calibration trajectories and a new test trajectory $\zeta_{\text{new}}$ (Assumption 1), Lemma 2 guarantees finite-sample marginal coverage:

$$\Pr\!\left\{ s(\zeta_{\text{new}}) \le q_{1-\delta} \right\} \ge 1 - \delta$$

### 2.2 Trajectory Nonconformity Score & Conformal Deadline (Eq. 5–7, Theorem 1, Corollary 1)

For each trajectory $\zeta = \{d_k\}_{k=0}^{K_{\text{cal}}}$ with burn-in $k_0 \in \mathbb{N}$ and calibration horizon $K_{\text{cal}} > k_0$:

$$s(\zeta) := \max_{k_0 \le k \le K_{\text{cal}}} \frac{d_k}{\hat{\rho}^k \, d_0}$$

Physically, $s(\zeta)$ is the tightest scalar prefactor $C$ making $d_k \le C \hat{\rho}^k d_0$ hold simultaneously over every round $k \in [k_0, K_{\text{cal}}]$. Substituting $q_{1-\delta}$ yields the **Conformal Koopman Deadline** (Theorem 1, Eq. 6):

$$\widehat{T}_{\text{CK}}(\varepsilon) := \max\!\left(k_0,\; \left\lceil \frac{\log(\varepsilon / q_{1-\delta})}{\log \hat{\rho}} \right\rceil\right)$$

Two structural properties make this uniquely suited to KLens:
- **Simultaneity in tolerance $\varepsilon$ (Corollary 1, Eq. 7)**: A single calibration of $q_{1-\delta}$ certifies the entire tolerance curve $\varepsilon \mapsto \widehat{T}_{\text{CK}}(\varepsilon)$ jointly for **all** $\varepsilon \in (0, 1)$ simultaneously without recalibration or Bonferroni penalties.
- **Automatic rate-error absorption (Remark 3)**: Estimation error between $\hat{\rho} = |\hat{\lambda}_2|$ and the true spectral radius $\rho^\star$ is absorbed directly into $q_{1-\delta}$ — finite-sample coverage (R1) holds regardless of whether $\hat{\rho}$ is slightly optimistic or pessimistic.

### 2.3 Spurious Near-Unit Eigenvalue Detector via $\kappa(W)$ (§IV-4)

Let $K_{\text{sub}}(D)$ be the bias-deflated Koopman operator built with RFF dictionary size $D$, with right-eigenvector matrix $W(D)$ (columns unit-normalized). Sweeping $D \in \{10, 25, 50, 100, 150, 200\}$ computes:

$$\kappa(W(D)) = \frac{\sigma_{\max}(W(D))}{\sigma_{\min}(W(D))}$$

A sudden jump in $\kappa(W(D))$ (e.g., $\kappa(W) > 5\times$ baseline or $\kappa(W) > 500$) paired with $|\hat{\lambda}_2(D)| \to 1^-$ flags a **spurious dictionary-induced mode** before it corrupts $T_{\text{cert}}$ or $\widehat{T}_{\text{CK}}$.

### 2.4 Conformal Decision Robustness Margin (Eq. 8–9, Theorem 2)

For multi-run deliberation benchmarks where a non-constant near-unit eigenfunction $\hat{\varphi}_1(z_0)$ predicts the terminal consensus outcome $\varphi^\star(z_0) = \mathbb{E}[x_\infty \mid z_0]$, the nominal first-order perturbation margin is:

$$\hat{\rho}_{\text{dec}}(z_0) := \frac{|\hat{\varphi}_1(z_0)|}{\|\nabla_y \hat{\varphi}_1(z_0)\|_2}$$

Calibrating slope-normalized residuals $s_i^{\text{dec}} = |\varphi^\star(z_0^{(i)}) - \hat{\varphi}_1(z_0^{(i)})| / \|\nabla_y \hat{\varphi}_1(z_0^{(i)})\|_2$ yields the certified decision robustness radius:

$$\hat{\rho}_{\text{CP}}(z_0) := \max\!\left\{\hat{\rho}_{\text{dec}}(z_0) - q_{1-\delta}^{\text{dec}},\; 0\right\}$$

---

## 3. Scientific Honesty & Adaptation to KLens Transcripts

KLens operates in two distinct data regimes, and our implementation enforces an explicit distinction between them:

| Calibration Mode | Input | Exchangeability (Assumption 1) | Guarantee Claimed |
| :--- | :--- | :--- | :--- |
| **`split_cp` (Multi-Trace Corpus)** | Current trace $Z$ + $n$ exchangeable calibration traces `{Z_1, ..., Z_n}` (e.g., multi-seed LLM debate runs, committee benchmarks) | **Holds** (exogenous i.i.d. / exchangeable trajectories) | Exact finite-sample $(1-\delta)$ conformal coverage (Theorem 1 & Corollary 1) |
| **`rolling_empirical` (Single Transcript)** | Single deliberation trace $Z \in \mathbb{R}^{T \times N \times d}$ | **Does not hold** (overlapping rolling sub-trajectories $t_j \to t_j+k$ are temporally dependent) | Empirical prefactor envelope $q_{1-\delta}^{\text{emp}}$ calibrated from sub-trajectory residuals; explicitly labeled non-exchangeable in both API output and plots |

Additional caveats enforced in code and UI:
- **Non-contractive regime ($|\hat{\lambda}_2| \ge 1$)**: When $\hat{\rho} \ge 1 - 10^{-6}$, geometric convergence does not hold; $\widehat{T}_{\text{CK}}(\varepsilon)$ is capped as uncertified (`999` / `None`) and Panel A–B explicitly indicate *Non-Contractive / Uncertified* rather than extrapolating a fake deadline.
- **Short horizons ($T < 4$)**: Rolling sub-trajectory sample count $n$ may satisfy $\lceil(1-\delta)(n+1)\rceil > n$, in which case exact Eq. (4) yields $q_{1-\delta} = +\infty$ (reported transparently alongside the finite empirical max score for plotting).

---

## 4. Phased Implementation Roadmap

### Phase 1 — Core Conformal Koopman Math & Visual Dashboard *(Implemented Now)*
1. **`src/klens/spectral.py`**:
   - Add `compute_conformal_quantile(scores, delta)` implementing exact Eq. (4) with explicit finite-sample overflow handling ($j > n \Rightarrow +\infty$).
   - Add `compute_conformal_koopman_certificate(Z, ...)` implementing:
     - Disagreement norm trajectory $d_k = \|\Delta(k)\|_2$ and normalized decay $d_k / d_0$ (silence-aware carry-forward consistent with KLens).
     - Exact Split CP mode (`calibration_traces` supplied) and honest Single-Trace Rolling/LOO Empirical mode (`calibration_traces=None`).
     - Eq. (5) nonconformity scores $s(\zeta)$, Eq. (4) quantiles $q_{1-\delta}$ for configurable $\delta$ (default `0.10` and secondary `0.05`), and Corollary 1 simultaneous deadline curve $\widehat{T}_{\text{CK}}(\varepsilon)$ across $\varepsilon \in [10^{-1}, 10^{-4}]$.
     - Condition-number bound $C = \kappa(W)$ for direct comparison against uncalibrated $C = 1$ and calibrated $q_{1-\delta}$.
     - §IV-4 RFF dictionary sweep $D \in \{10, 25, 50, 100, 150, 200\}$ returning $(\kappa(W(D)), |\hat{\lambda}_2(D)|)$ and spurious-mode warning flags.
   - Add `compute_conformal_decision_margin(...)` implementing Theorem 2 (Eq. 8–9) for multi-trace consensus-outcome robustness auditing.
2. **`src/klens/vis_conformal.py` & `--style conformal`**:
   - 4-panel publication-grade dashboard mirroring Figures 1–3 of `arXiv:2610.28285` adapted to KLens:
     - **Panel A**: Observed normalized disagreement $d_k / d_0$ (log scale) vs. Uncalibrated Koopman ($C=1$), Conformal Koopman Envelope ($q_{1-\delta}\hat{\rho}^k$), and Condition-Number Envelope ($\kappa(W)\hat{\rho}^k$), with tolerance lines ($\varepsilon = 10^{-1}, 10^{-2}$) and deadline markers ($\widehat{T}_K$ vs. $\widehat{T}_{\text{CK}}$).
     - **Panel B**: Simultaneous Deadline-vs.-Tolerance Curve $\widehat{T}(\varepsilon)$ across $\varepsilon \in [10^{-1}, 10^{-4}]$ (Corollary 1) comparing $C=1$, $\widehat{T}_{\text{CK}}$ ($\delta=0.10, 0.05$), and $\kappa(W)$ bound.
     - **Panel C**: Nonconformity Score Distribution $s(\zeta)$ with conformal cut $q_{1-\delta}$, empirical coverage badge, and explicit calibration-regime tag (`Split CP` vs. `Single-Trace Empirical`).
     - **Panel D**: RFF Dictionary Condition-Number Guard (§IV-4) plotting $\kappa(W(D))$ and $|\hat{\lambda}_2(D)|$ across dictionary widths $D$ to expose spurious near-unit eigenvalue onset.
3. **CLI & Public API Wiring**:
   - Register `--style conformal` in `src/klens/cli.py`, `src/klens/vis.py`, `src/klens/__init__.py`, and `tests/test_vis_effectiveness.py`.
   - Unit and statistical coverage tests in `tests/test_vis_conformal.py`.

### Phase 2 — Streaming Integration & Alert Calibration *(Implemented)*
- Extended `SpectralMetrics` (`src/klens/models.py`) and `CSVLogExporter` (`src/klens/exporter.py`, opt-in via `include_conformal=True` / `CONFORMAL_COLUMNS` to preserve backwards-compatible 9-column `DEFAULT_COLUMNS`) with:
  - `conformal_prefactor_q` ($q_{1-\delta}$), `conformal_prefactor_q_exact`, `conformal_deadline_rounds` ($\widehat{T}_{\text{CK}}(\varepsilon)$), `conformal_calibration_mode`, `conformal_n_calibration`, `eigenvector_condition_number` ($\kappa(W)$), `spurious_mode_warning`.
- Added `ConformalConfig` (`src/klens/models.py`) and `load_calibration_traces_from_dir` (`src/klens/stream.py`) so `LiveTranscriptStreamProcessor` computes live conformal certification on every round and forwards attached `calibration_traces` directly into `render_conformal_koopman_dashboard`.
- Extended `AlertConfig` and `AlertMonitor` (`src/klens/alerts.py`) with:
  - `CONFORMAL_DEADLINE_BREACH`: fires when $\widehat{T}_{\text{CK}}(\varepsilon) > T_{\text{limit}}$ even if uncalibrated $T_{\text{cert}} \le T_{\text{limit}}$.
  - `SPURIOUS_EIGENVALUE_WARNING`: fires when $\kappa(W)$ exceeds `spurious_kappa_threshold` while $|\hat{\lambda}_2| \ge 0.98$ (or when the §IV-4 dictionary sweep flags the active RFF width).
- Wired `--calibration-dir` and `--conformal-csv` into `klens run` and `klens plot` (`src/klens/cli.py`).

### Phase 3 — Theorem 2 Decision Robustness & Cross-Paper Synergy *(Implemented)*
Combined `arXiv:2610.28285` (Theorem 2 decision robustness margin) with the companion 2026 papers in `research/papers/` inside `src/klens/evidence.py`, `src/klens/vis_integrity.py` (`--style integrity`), and `AlertMonitor`:
- **DISSENT (`2612.03780`) Evidence Novelty & Collapse Point (ECP)**: Tracks turn-level cosine novelty against the cumulative semantic evidence pool (§3.3.1), patience-based Evidence Collapse Point (§3.3.2), and `Iso` vs. `Ass` stance-move transitions (§3.4 Eq. 1–2), surfacing a `FALSE_CONSENSUS_RISK` alert whenever contractive convergence is driven by ungrounded echo assimilation.
- **Hao et al. (`2606.00820`) & Belief Engine (`2605.15343`)**: Separates *Evidence-Grounded Shifts* from *Echo Assimilation* and fits each participant's deterministic log-odds **Uptake–Anchoring `(u, a)` profile** (Eq. 1) on the uncentered primary dispute axis, attaching Theorem 2's conformal robustness margin $\hat{\rho}_{\text{CP}}$ to the collective stance trajectory $\bar{S}(t)$.
- **He et al. (`2602.12583`) & Bakker (`2506.15589`)**: Provide the multi-scale hierarchical Koopman and dialog-simulation foundation for future multi-run calibration benchmarks using `--calibration-dir`.

---

## 5. Verification Plan

1. **Exactness Tests (`tests/test_vis_conformal.py`)**:
   - Eq. (4) quantile index formula $\lceil (1-\delta)(n+1) \rceil$ and overflow-to-`inf` when $\lceil(1-\delta)(n+1)\rceil > n$.
   - Eq. (6) monotonic deadline scaling in $\varepsilon$ and exact simultaneous coverage across $\varepsilon \in \{10^{-1}, 10^{-2}, 10^{-3}, 10^{-4}\}$ (Corollary 1).
   - **Empirical Coverage Proof (Theorem 1 + Remark 3)**: Generate $n_{\text{cal}} = 60$ calibration trajectories and $n_{\text{test}} = 200$ test trajectories from a noisy nonlinear/non-normal multi-agent consensus system; verify empirical coverage $\ge 1 - \delta$ even under perturbed $\hat{\rho}$ (verifying Remark 3 rate-error absorption) and verify $\widehat{T}_{\text{CK}}$ is strictly tighter than the $\kappa(W)$ bound while fixing $C=1$ under-coverage.
   - §IV-4 $\kappa(W)$ sensitivity test verifying ill-conditioned lifts produce elevated $\kappa(W)$.
   - Theorem 2 conformal decision margin monotonicity and non-negativity.
   - Edge cases ($T=2$, zero disagreement, non-contractive $|\hat{\lambda}_2| \ge 1$, silent speakers).
2. **Real-Corpus Visual Verification**:
   - Render `assets/vis/bush_1992_full_conformal.png` (`debate_bush_clinton_perot_1992.json`) and `assets/vis/scotus_trump_conformal.png` (`scotus_trump_v_us_2024.json`) and inspect both PNGs visually for zero overlapping annotations and crisp legibility.
3. **Full Regression Suite**:
   - Run `.venv/bin/pytest -q` across the entire repository (including `tests/test_vis_effectiveness.py` covering all 17 `--style` modes).
