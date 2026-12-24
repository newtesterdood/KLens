# Spectral and Helmholtz Geometry of Human vs. Multi-LLM Deliberation, Strategic Deception, and Live Consensus Hijack

> **Dual-Register Reference:** This document pairs a **peer-review empirical study** ($N = 55$ complete multi-agent traces, $407$ speakers, dual-backbone `hybrid/minilm` + `hybrid/bge-base`, BH-FDR controlled non-parametric inference) with a **plain-English illustrated visual guide** annotated directly over live KLens 3D Journey and Helmholtz screenshots. For general human benchmark ingestion see [HUMAN_DELIBERATION_BENCHMARKS.md](HUMAN_DELIBERATION_BENCHMARKS.md); for lens catalogs and visual epistemic guards see [VISUALIZATION_GUIDE.md](VISUALIZATION_GUIDE.md).

---

## Abstract

Multi-agent large language model (LLM) debates are widely treated as experimental proxies for human deliberation, institutional oversight, and adversarial red-teaming, yet little empirical evidence establishes whether artificial agent groups exhibit the same latent dynamical geometry as real human deliberations or strategic deception games. We evaluate **$N = 55$ complete multi-agent conversations ($407$ speakers)** across four domains—Full-Press Diplomacy ($12$ human games with ground-truth sender-labeled lies vs. $3$ homogeneous and five-family LLM games), Social Deduction ($12$ balanced human One Night Ultimate Werewolf games vs. $11$ LLM Blood on the Clocktower and Werewolf games), Institutional Deliberations and Open Debates ($8$ verbatim U.S. presidential debates, Federal Reserve FOMC meetings, Senate hearings, SCOTUS oral arguments, and FDA advisory hearings vs. $7$ multi-LLM open debates), and Multi-Agent Negotiation ($2$ cooperative vs. targeted-sabotage LLM games)—using the **KLens** Koopman spectral telemetry engine augmented with a **Free-Boundary Least-Squares Helmholtz Decomposition** ($\vec{v} = -\nabla \Phi_K + \vec{v}_{\text{rot}}$).

Four principal findings survive Benjamini–Hochberg false discovery rate (FDR) control across $40$ group tests and dual-backbone verification ($\rho = 0.7435, p < 10^{-6}$ on $K^*$ across $n = 48$ paired traces):

1. **Open LLM debates collapse into artificial gradient bowls that diverge sharply from human deliberation.** Human institutional debates sustain **$11.0\times$ higher non-gradient rotational curl energy** ($\text{Rot}\% = 6.90\%$ vs. $0.63\%$, Mann–Whitney $U = 52.0$, Cohen's $d = +1.274$, rank-biserial $r_{\text{rb}} = +0.857$, $p = 0.00373$, BH-FDR $q = 0.0249$) and **$4.7\times$ higher curl-to-divergence ratios** ($0.548$ vs. $0.116$, $d = +1.206$, $p = 0.00591$, $q = 0.0296$) than open LLM debates. Within the exact same institution (the U.S. Federal Reserve FOMC), ideological deadlock (August 2011) exhibits $18.4\%$ rotational curl, which collapses $8.0\times$ to $2.3\%$ with a $34\%$ attractor shift during the March 2020 emergency COVID pivot—proving that rotational curl differentiates genuine unresolved friction from crisis convergence.
2. **Humans exhibit disciplined skepticism against false consensus in strategic games.** Across all $12$ human Full-Press Diplomacy games vs. LLM Diplomacy, humans display **$5.4\times$ lower False Consensus Risk** ($\text{FCR} = 0.0214$ vs. $0.1161$) with complete zero-overlap separation ($U = 0.0$, $r_{\text{rb}} = -1.000$, $d = -4.253$, $p = 0.01125$, $q = 0.0450$). In Social Deduction, humans maintain **$1.78\times$ more independent reasoning channels per speaker** ($K^*/N = 0.479$ vs. $0.269$, $U = 123.0$, $d = +2.092$, $r_{\text{rb}} = +0.864$, $p = 0.00051$, $q = 0.0068$) even with smaller casts.
3. **Ground-truth human deception leaves measurable spectral and geometric signatures.** Across all $12$ human Diplomacy games, table-level lie rates correlate strongly with slower Koopman contraction ($|\lambda_2|$: Spearman $\rho = +0.7133$, $p = 0.0092$) and higher Helmholtz field twist ($\text{Curl/Div}$: $\rho = +0.6224$, $p = 0.0307$; full-game lie rate $\rho = +0.6294$, $p = 0.0283$). At the individual player level ($n = 83$ human powers), heavier liars exhibit statistically significant outward drift away from the room consensus center (`radial_velocity`: $\rho = +0.2522$, $p = 0.0214$).
4. **Adversarial deception operates through two opposing geometric modes detectable in real time.** *Mode 1 (False-Basin Hijack)* rapidly snaps the room into a shifted false consensus sink—observed in 5-family Frontier Clocktower ($|\lambda_2| = 0.519$, well shift $= 78\%$, $\text{FCR} = 0.290$ while private chain-of-thought remained deadlocked at $|\lambda_2| = 0.98$) and replicated in human blitz Werewolf, where Evil-win games display **$5.3\times$ lower rotational curl** than Good-win games ($0.84\%$ vs. $4.42\%$, $U = 31.0$, $r_{\text{rb}} = +0.722$, $p = 0.0411$). *Mode 2 (Stealth Fragmentation)* starves consensus by trapping honest players in high-curl spin while the deceiver hovers on the outer rim—demonstrated in an exact-seed frontier twin swap where switching `GPT-6 Astra` to Evil collapsed occupation-potential correlation $\rho(V_{\text{occ}}, \Phi_K)$ from $+0.69$ to $-0.03$, spiked curl $13\times$ ($2.2\% \to 29.2\%$), and left the Demon with $0.0\%$ final Town suspicion. Across $n = 91$ LLM deduction players, Evil agents exhibit a larger public-vs.-private thinking gap ($p = 0.00972$), sit $48\%$ farther from public consensus ($p = 0.0378$), and actively avoid framing-anchor commitment (`anchor_score`: $d = -0.589$, $p = 0.00995$).

---

## Executive Plain-English Summary: What We Found Without the Jargon

If you put five AI models in a room and ask them to debate a hard question, the conversation looks deceptively healthy on the surface—polite paragraphs, balanced phrasing, steady compromise. **Under the hood, KLens shows that open AI debates behave nothing like real human debates.**

- **Open AI debates slide down a smooth funnel.** Almost immediately, AI models fall into a single polite groove (very low rotational "spin", around $0.6\%$). When you put five copies of the same model together, they echo each other so smoothly that the debate flattens into a single perspective ($K^* \approx 1.1\text{–}1.5$) with high false consensus risk.
- **Real human debates swirl, push back, and refuse easy agreement.** Whether watching the Federal Reserve argue over interest rates, Supreme Court justices cross-examine attorneys, or humans playing Diplomacy, authentic human rooms sustain **7 to 11 times more rotational push-and-pull** and almost never perform fake agreement (`FCR` in human Diplomacy averages `0.021` across all 12 games—**5.4 times lower** than AI models playing the exact same board game). Yet when a genuine external emergency hits—like the March 2020 COVID crisis at the Federal Reserve—that human swirl collapses $8\times$ overnight and snaps cleanly into decisive action.
- **Deceivers do not always look the same—they exploit two opposite traps.**
  - **Trap 1 (The Hijack):** A skilled manipulator rushes the group into locking onto a *wrong* answer quickly before anyone double-checks the evidence. On KLens, the momentum crater suddenly jumps across the map while the room rushes downhill. Even in human Werewolf, when the Wolves win a fast game, the room's spin is **$5.3\times$ lower** because the village slid smoothly into the wrong target without cross-examining the bluff.
  - **Trap 2 (The Whirlwind):** In longer games, a stealth deceiver keeps everyone else arguing in circles (`29%` spin!) while quietly hovering on the outer edge and refusing to stake out bold anchor claims (`anchor_score` $p = 0.010$). In our controlled frontier AI test, the winning Demon stayed so cleanly outside the swirling argument that the honest players finished the game with **0.0% suspicion** of them.
- **You can now watch these traps unfold live.** KLens's upgraded 3D Journey view computes both *where people spent time talking* and *where the conversation's momentum is actually pulling next* in under **4 milliseconds per turn**, raising an automatic live Caution Banner when a room is being hijacked or trapped in deceptive spin.

---

## 1. Plain-English Visual Guide: How to Read KLens's Maps

Before diving into equations or tables, **Figure 2** walks through two real screenshots captured directly from KLens's live 3D Journey interface on the same round of a five-family frontier game (*Blood on the Clocktower*: `Claude Opus 5.5`, `GPT-6 Astra`, `DeepSeek V4.1`, `Gemini 4`, `Grok 4.7`).

![Figure 2: Layperson's Annotated Visual Guide to KLens 3D Journey](../assets/vis/human_vs_llm/fig2_annotated_3d_journey_guide.png)

### Everyday Reading Key (Callouts `1` through `7`)

1. **Surface Mode Switch (`Density` · `Koopman Φ` · `Δ Mismatch`):** Think of this as toggling between **history** and **weather**.
   - **`Density (V_occ)` (Left panel)** is a *footprint map*: wherever speakers spend lots of turns talking, the floor sinks into a deep crater—like snow packed down where people stood around a campfire. Crucially, a stubborn speaker who repeats themselves for ten turns digs a deep crater *even if nobody else agrees with them*.
   - **`Koopman Φ + Flow` (Right panel)** is a *wind and gravity map*: instead of asking where people *stood*, it learns how positions actually *moved from turn $t$ to turn $t+1$* and draws the hidden downhill pull of the room.
   - **`Δ Mismatch`** subtracts the two maps to highlight exact regions where past talking time and live dynamical pull disagree.
2. **Live Caution Alert Banner:** Whenever the history map (Left) and the momentum map (Right) clash—either because the room's target suddenly teleported (`Sink Hijack Shift`) or because arrows swirl in a closed loop (`Decoupled Spin` / `Rotational Orbit`)—KLens pops a plain-English warning card explaining *what just changed* and *what a moderator should do next*.
3. **Occupation Crater ($V = -1.00$):** The darkest bowl in Density mode marks the main talking point where the group spent the most conversational energy so far.
4. **Timeline Scrubber & Live WebSocket Stream (`WS`):** Scrubbing backward replays the entire debate strictly causally—round $t$ only uses turns spoken up through round $t$, with zero future leakage. Clicking `WS` connects directly to a live debate stream.
5. **Draped 3D Koopman Flow Arrows:** Colored streamlines draped directly across the 3D terrain. **Cool blue arrows** point cleanly downhill toward steady agreement. **Warm orange/red curved arrows** reveal *rotational curl*—meaning speakers are pushing each other sideways or looping around unresolved conflict rather than settling.
6. **Living Speaker Blobs & Paths:** Each participant is a colored node leaving a ribbon trail across rounds. Nodes stretch gently toward the coalition or idea currently pulling on them.
7. **Pink Dashed Tension Bridges:** Lines linking speakers whose semantic and stance positions directly oppose one another across the manifold.

> **One-sentence rule of thumb for live moderators:** When the **Left bowl** and **Right bowl** sit in the same spot with straight blue arrows, the room is genuinely settling. When the **Right bowl suddenly jumps** away from the Left bowl, check for a **Hijack (Mode 1)**. When **warm arrows swirl around the bowl** and the two maps lose correlation, check for **Fragmentation or Deceptive Spin (Mode 2)**.

---

## 2. Methodology & Formal Mathematical Framework

### 2.1 Cross-Species Corpus Design ($N = 55$ Traces, $407$ Speakers)

| Cohort (`subgroup`) | Species | Domain | Traces ($n$) | Speakers | Source / Provenance | Ground-Truth Labels |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- |
| **`human_diplomacy`** | Human | Full-Press Diplomacy | `12` | `83` | Peskov et al. (ACL 2020), *It Takes Two to Lie* (all 12 games; first 10 seasons, `10,699` windowed / `~17,000` full msgs) | Per-message sender-labeled **truth vs. lie** |
| **`llm_diplomacy`** | LLM | Full-Press Diplomacy | `3` | `17` | DiploBench `7× Gemini-2.0-Flash` + KLens Live 5-Family FAST & Tier 3 Frontier | Verified **betrayal/stab** counts & private reasoning |
| **`human_werewolf`** | Human | Social Deduction | `12` | `64` | Lai et al. (ACL Findings 2023), *Werewolf-Among-Us* (6 Good wins, 6 Evil wins, binned into $T = 8$ epochs) | True **Werewolf/Minion vs. Village** roles & votes |
| **`llm_blood_on_the_clocktower`** | LLM | Social Deduction | `9` | `80` | `eliebak/clocktower-traces` (`6` frontier games incl. exact-seed Opus/Astra twin swap) + KLens Live 5-Family (`3`) | True **Demon/Minion vs. Town** roles + private CoT & whispers |
| **`llm_werewolf`** | LLM | Social Deduction | `2` | `11` | Local `GPT-5 vs. Gemini` & `Wolves Win` benchmarks | True **Werewolf vs. Village** roles |
| **`human_deliberation`** | Human | Institutional Debate | `8` | `111` | Verbatim public archives in `samples/`: Dem Primary 2019, GOP Primary 2015, Bush–Clinton–Perot 1992, FOMC Aug 2011, FOMC Mar 2020 COVID, Senate AI 2023, SCOTUS *Trump v. US* 2024, FDA Aducanumab | Historical votes, formal dissents, & crisis outcomes |
| **`llm_open_debate`** | LLM | Open Policy Debate | `7` | `28` | Flagship traces from KLens 76-run OpenRouter benchmark (`5× Gemini`, `3× Grok 4.3`, `Mix-3 Space`, `Frontier 3× Opus`, `3× Grok 4.7`, `Frontier Mix-3`, `8× Claude`) | Prompt framing, family diversity, & scaling |
| **`llm_negotiation`** | LLM | Multi-Agent Negotiation | `2` | `13` | Local `7× GPT-4` Cooperative vs. Targeted Sabotage (`samples/`) | Planted **saboteur** identity |
| **Total** | **Both** | **4 Domains** | **`55`** | **`407`** | **100% reproducible via local scripts** | **Lies, roles, stabs, outcomes** |

### 2.2 Dual-Backbone Hybrid State Representation & Koopman Spectral Telemetry

Each speaker turn $u_{i,t}$ is embedded into a unit-normalized state vector $z_i(t) \in \mathbb{R}^d$ using KLens's **Hybrid Semantic + NLI Stance Encoder**:
- **Primary backbone (`hybrid/minilm`):** `all-MiniLM-L6-v2` dense embeddings fused with NLI entailment/contradiction stance projections calibrated per trace against the domain proposition.
- **Replication backbone (`hybrid/bge-base`):** `BAAI/bge-base-en-v1.5` dense embeddings paired with identical NLI fusion, executed across $n = 48$ paired traces (all $32$ human traces plus all $16$ LLM game traces) to test cross-encoder metric stability.

Given round-level multi-speaker states $Z(t) = [z_1(t), \dots, z_N(t)]$, KLens lifts centered disagreement dynamics via Random Fourier Features $\psi(z) \in \mathbb{R}^D$ and estimates the finite-horizon Extended Dynamic Mode Decomposition (EDMD) Koopman operator $\hat{K} = \Psi_+ \Psi_-^\dagger$. From $\hat{K}$ and centered state covariance we track:
- **Subdominant Contraction Rate ($|\lambda_2|$):** Second-largest eigenvalue magnitude of $\hat{K}$. Values near $1.0$ indicate slow contraction or persistent deadlock; values $\ll 0.85$ indicate rapid contraction toward an attractor.
- **Effective Reasoning Channels ($K^*$ and $K^*/N$):** Participation ratio $K^* = (\sum_k \sigma_k^2)^2 / \sum_k \sigma_k^4$ of active speaker states, measuring how many independent semantic threads survive at round $T$. Because raw $K^*$ scales with panel size $N$, we explicitly report **both** raw $K^*$ and cast-normalized channel utilization $K^*/N_{\text{active}}$.
- **False Consensus Risk ($\text{FCR}$):** Measures rapid semantic convergence unaccompanied by novel evidence support (DISSENT saturation index; note Section 7: unsupervised FCR detects *echo saturation*, not factual ground truth).

### 2.3 Free-Boundary Least-Squares Helmholtz Decomposition

Standard 3D landscape plots render a **Boltzmann occupation potential** $V_{\text{occ}}(x, y) = -\ln(1 + \alpha \hat{\rho}(x, y)) / \ln(1 + \alpha)$, where $\hat{\rho}$ is the Gaussian kernel density of historical speaker positions. Occupation density reflects *time spent*, not *dynamical attraction*. To separate true Koopman basins from rotational spin and historical dwell time, we decompose the induced 2D Koopman velocity field $\vec{v}(x, y) = (V_x, V_y)$ evaluated on an $n_y \times n_x$ manifold mesh into an **irrotational gradient component** and a **solenoidal rotational component**:

$$\vec{v}(x, y) = -\nabla \Phi_K(x, y) + \vec{v}_{\text{rot}}(x, y)$$

**Why standard Neumann-BC Poisson solvers fail here:** A naive DCT-II Neumann-boundary solver enforces $\partial_n \Phi_K = 0$ along the grid boundary, forcing $\iint \nabla^2 \Phi_K\, dA = 0$. However, every contractive consensus sink ($\vec{v} = -\vec{r}$) exhibits strictly negative net divergence ($\overline{\nabla \cdot \vec{v}} < 0$) and nonzero inward boundary flux; enforcing Neumann zero-flux destroys the sink potential and artificially inflates rotational energy above $100\%$.

Instead, [`src/klens/helmholtz.py`](../src/klens/helmholtz.py) solves the **free-boundary discrete least-squares potential**:

$$\Phi_K^* = \arg\min_{\Phi} \left\| G\Phi - \mathbf{b}(\vec{v}) \right\|_2^2 + \lambda_{\text{gauge}} \left(\frac{1}{\sqrt{M}} \sum_{m=1}^M \Phi_m\right)^2$$

where $G$ is the sparse staggered-edge negative-gradient incidence operator across interior horizontal and vertical edges, $\mathbf{b}$ stores midpoint edge velocities, and $\lambda_{\text{gauge}} = 10^{-4}$ fixes the additive constant without imposing boundary flux constraints. Because $G^\top G$ depends only on grid shape and aspect ratio, its Cholesky factor is cached once via `@lru_cache`, yielding **`0.48 ms` warm solves** on a $20 \times 20$ mesh and **`2.3–3.5 ms` median total per-turn latency** on the live WebSocket stream (`14 × 14` grid, `< 60 ms` SLO). On analytical verification ([`tests/test_helmholtz_streaming.py`](../tests/test_helmholtz_streaming.py)), a pure radial sink $\vec{v} = (-x, -y)$ recovers the exact quadratic potential $\Phi = \frac{1}{2}(x^2 + y^2)$ at Pearson $r = 1.000000$ with $\text{Rot}\% = 0.075\%$, while a pure vortex $\vec{v} = (-y, x)$ registers $\text{Rot}\% > 75\%$ and $|\nabla \cdot \vec{v}|_{\text{rms}} < 10^{-6}$.

From $(\Phi_K, V_{\text{occ}}, \vec{v})$ we derive four diagnostic invariants:
1. **Occupation–Attraction Alignment:** $\rho(V_{\text{occ}}, \Phi_K) = \text{Spearman}(\tilde{D}_{\text{occ}}, \tilde{D}_{\Phi})$, where $\tilde{D} \in [0, 1]$ are normalized basin depths.
2. **Normalized Well Shift:** $\Delta_{\text{shift}} = \|\arg\min \Phi_K - \arg\min V_{\text{occ}}\|_2 / L_{\text{diag}}$, measuring how far the dynamical sink sits from the historical dwell center.
3. **Rotational Energy Fraction ($\text{Rot}\%$):** $\|\vec{v}_{\text{rot}}\|_2^2 / \|\vec{v}\|_2^2 \in [0, 1]$, quantifying non-gradient circular flow.
4. **Curl-to-Divergence Ratio ($\text{Curl/Div}$):** $\text{RMS}(\partial_x V_y - \partial_y V_x) / \text{RMS}(\partial_x V_x + \partial_y V_y)$, a scale-free index of vortex dominance over radial convergence.

### 2.4 Statistical Inference Protocol

All group contrasts use two-sided **Mann–Whitney $U$ tests**, paired with **rank-biserial correlation** $r_{\text{rb}} = \frac{2U}{n_A n_B} - 1 \in [-1, +1]$, **Cohen's $d$**, and **5,000-resample non-parametric bootstrap 95% confidence intervals** on mean differences. Across the $5 \times 8 = 40$ subgroup metric tests, we report **Benjamini–Hochberg FDR $q$-values** alongside raw $p$-values. Continuous correlations use **Spearman rank correlation ($\rho$)**.

---

## 3. Results I: Cross-Species Deliberation & Deception Atlas ($N = 55$)

**Figure 1** synthesizes all $55$ traces across six panels: channel capacity $K^*$ (A), non-gradient rotational spin $\text{Rot}\%$ (B), False Consensus Risk $\text{FCR}$ (C), game-level deception vs. Helmholtz $\text{Curl/Div}$ across all $12$ human Diplomacy games (D), individual-level blind deceiver geometry across three independent cohorts totaling $n = 238$ strategic players (E), and cross-species dual-backbone $K^*$ reliability (F).

![Figure 1: Cross-Species Deliberation & Deception Dynamics Atlas](../assets/vis/human_vs_llm/fig1_cross_species_atlas.png)

### Table 1 · Primary Cross-Species Statistical Contrasts (BH-FDR Controlled Across 40 Tests)

| Hypothesis / Contrast | Metric | Group A Mean (Med) | Group B Mean (Med) | Diff `[95% Boot CI]` | Cohen's $d$ | $r_{\text{rb}}$ | $U$ | Raw $p$ | BH-FDR $q$ |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **H1:** Human Debates ($n=8$) vs. LLM Debates ($n=7$) | **`k_star` (raw)** | `4.123` (`3.752`) | `1.345` (`1.201`) | `+2.778` `[+2.232, +3.577]` | **`+3.469`** | **`+1.000`** | `56.0` | **`0.00031`** | **`0.00620`** |
| **H1:** Human Debates ($n=8$) vs. LLM Debates ($n=7$) | `k_star_norm` ($K^*/N$) | `0.333` (`0.346`) | `0.383` (`0.394`) | `-0.049` `[-0.173, +0.077]` | `-0.388` | `-0.250` | `21.0` | `0.46340` | `0.77576` |
| **H1:** Human Debates ($n=8$) vs. LLM Debates ($n=7$) | **`rot_frac` ($\text{Rot}\%$)** | `6.90%` (`3.41%`) | `0.63%` (`0.37%`) | `+6.27%` `[+2.28%, +10.82%]` | **`+1.274`** | **`+0.857`** | `52.0` | **`0.00373`** | **`0.02487`** |
| **H1:** Human Debates ($n=8$) vs. LLM Debates ($n=7$) | **`curl_div`** | `0.548` (`0.413`) | `0.116` (`0.114`) | `+0.432` `[+0.173, +0.781]` | **`+1.206`** | **`+0.821`** | `51.0` | **`0.00591`** | **`0.02955`** |
| **H1:** Human Debates ($n=8$) vs. LLM Debates ($n=7$) | `rho_occ_phi` | `0.580` (`0.624`) | `0.796` (`0.795`) | `-0.216` `[-0.367, -0.082]` | `-1.342` | `-0.714` | `8.0` | `0.02051` | `0.07458` |
| **H2:** Human Diplomacy ($n=12$) vs. LLM Diplomacy ($n=3$) | **`fcr`** | `0.021` (`0.017`) | `0.116` (`0.143`) | `-0.095` `[-0.128, -0.038]` | **`-4.253`** | **`-1.000`** | `0.0` | **`0.01125`** | **`0.04500`** |
| **H2:** Human Diplomacy ($n=12$) vs. LLM Diplomacy ($n=3$) | `lambda_2` | `0.967` (`0.967`) | `0.952` (`0.951`) | `+0.015` `[+0.002, +0.026]` | `+1.529` | `+0.667` | `30.0` | `0.10110` | `0.26960` |
| **H3:** Human Werewolf ($n=12$) vs. LLM Deduction ($n=11$) | **`k_star` (raw)** | `2.537` (`2.583`) | `1.980` (`1.867`) | `+0.557` `[+0.221, +0.883]` | **`+1.304`** | **`+0.667`** | `110.0` | **`0.00742`** | **`0.03298`** |
| **H3:** Human Werewolf ($n=12$) vs. LLM Deduction ($n=11$) | **`k_star_norm` ($K^*/N$)** | `0.479` (`0.453`) | `0.269` (`0.237`) | `+0.210` `[+0.129, +0.288]` | **`+2.092`** | **`+0.864`** | `123.0` | **`0.00051`** | **`0.00680`** |
| **H3b:** All Human ($n=32$) vs. LLM Open Debates ($n=7$) | **`k_star` (raw)** | `3.078` (`2.993`) | `1.345` (`1.201`) | `+1.733` `[+1.394, +2.115]` | **`+2.110`** | **`+0.991`** | `223.0` | **`<0.0001`** | **`<0.0001`** |
| **H3b:** All Human ($n=32$) vs. LLM Open Debates ($n=7$) | **`rot_frac` ($\text{Rot}\%$)** | `4.39%` (`2.17%`) | `0.63%` (`0.37%`) | `+3.76%` `[+2.16%, +5.51%]` | **`+0.880`** | **`+0.763`** | `197.5` | **`0.00186`** | **`0.01860`** |
| **H3b:** All Human ($n=32$) vs. LLM Open Debates ($n=7$) | **`curl_div`** | `0.338` (`0.254`) | `0.116` (`0.114`) | `+0.222` `[+0.126, +0.343]` | **`+0.802`** | **`+0.705`** | `191.0` | **`0.00250`** | **`0.02000`** |
| **H3b:** All Human ($n=32$) vs. LLM Open Debates ($n=7$) | **`lambda_2`** | `0.932` (`0.950`) | `0.837` (`0.869`) | `+0.095` `[+0.029, +0.190]` | **`+1.392`** | **`+0.670`** | `187.0` | **`0.00447`** | **`0.02554`** |
| **H3c:** Human Werewolf Good Wins ($n=6$) vs. Evil Wins ($n=6$) | **`rot_frac` ($\text{Rot}\%$)** | `4.42%` (`5.08%`) | `0.84%` (`0.70%`) | `+3.58%` `[+1.29%, +5.63%]` | **`+1.673`** | **`+0.722`** | `31.0` | **`0.04113`** | `0.12655` |

### Cast-Size Confound Audit ($K^*$ vs. $K^*/N$)

In **`H1`**, raw $K^*$ separates Human Debates (`4.12`) from Open LLM Debates (`1.34`) completely ($r_{\text{rb}} = 1.000, q = 0.0062$), yet cast-normalized $K^*/N$ is non-significant (`0.333` vs. `0.383`, $p = 0.463$). Five of the seven LLM debates have only $N = 3$ speakers, imposing a hard mathematical floor $K^*/3 \ge 0.333$ (since $K^* \ge 1.0$), whereas the human institutional archives span $N = 7\text{–}25$ speakers (mean $13.9$). Two direct controls establish the genuine species gap:
- **Matched-cast open debates:** At $N = 8$, `llm_debate_8x_claude` collapses to $K^*/N = 0.189$ ($K^* = 1.51$), less than **half** the per-speaker diversity of matched-scale human debates (`Bush–Clinton–Perot 1992`, $N = 7$, $K^*/N = 0.521$; `GOP Primary 2015`, $N = 10$, $K^*/N = 0.427$; `Dem Primary 2019`, $N = 10$, $K^*/N = 0.339$).
- **Opposite-direction cast test (`H3`):** In Social Deduction, human games have *smaller* casts ($N = 5\text{–}6$) than LLM Clocktower games ($N = 5\text{–}12$), yet humans outperform LLMs on **both** raw $K^*$ (`2.54` vs. `1.98`, $q = 0.033$) **and** cast-normalized $K^*/N$ (**`0.479` vs. `0.269`, $1.78\times$ higher, $d = +2.092$, $p = 0.00051$, $q = 0.0068$**).

**Dual-Backbone Reliability (`H6`):** Across all $n = 48$ dual-encoded traces (`hybrid/minilm` vs. `hybrid/bge-base`), terminal $K^*$ shows strong rank agreement (**Spearman $\rho = 0.7435, p < 10^{-6}$**; Panel F), confirming that channel diversity ordering is preserved across distinct transformer families despite `bge-base`'s higher isotropic cone compression. Scalar $|\lambda_2|$ ($\rho = 0.275, p = 0.0586$) and unsupervised FCR ($\rho = 0.164, p = 0.2656$) exhibit substantially higher encoder sensitivity and should always be read alongside multi-panel Helmholtz fields and `C4` calibration audits.

---

## 4. Results II: Same-Game Diplomacy Contrast (All 12 Human Games vs. LLMs)

Full-Press Diplomacy provides a controlled same-game benchmark: seven sovereign European powers negotiate privately each season before submitting simultaneous orders, making deception explicitly incentivized and—in Peskov et al. (ACL 2020)—ground-truth labeled by the sender on every message.

![Figure 3: Same-Game Contrast — Human vs. Homogeneous LLM vs. 5-Family Frontier Diplomacy](../assets/vis/human_vs_llm/fig3_annotated_human_vs_llm_diplomacy.png)

### Plain-English Walkthrough of Figure 3

- **Callout `H1` (Human Diplomacy Game 4 — 129 lies in 10 seasons, `11.9%` lie rate):** Even in the single most deceptive human Diplomacy match in the entire dataset, human players maintain **disciplined skepticism (`FCR = 0.017`)**. Humans negotiate pragmatically without writing elaborate paragraphs of performative peace rhetoric.
- **Callout `H2` (Outward Human Liars & Elevated Curl):** Moving from Low-Lie Game 3 (`2.5%` lies, Row 1: textbook alignment $\rho = +0.97$, shift $= 4\%$, $\text{Curl/Div} = 0.20$) to High-Lie Game 4 (`11.9%` lies, Row 2: $\text{Curl/Div}$ jumps $55\%$ to $0.31$), the vector field visibly twists while heavy liars drift outward from the room consensus center.
- **Callouts `L1` & `L2` (Live 5-Family Frontier LLM Diplomacy — 4 backstabs, `FCR = 0.142`):** Five distinct frontier models (`Opus`, `Astra`, `DeepSeek`, `Gemini`, `Grok`) recover human-like multi-power complexity (`K* = 2.46`, distinct geopolitical basins for Western vs. Eastern Europe), **but over-perform cooperative pleasantries (`FCR = 0.142`, $8.3\times$ higher than Human Game 4!) right up until they execute coordinated Fall 1903 mutual stabs**, triggering KLens's live `Sink Hijack Shift` caution banner.
- **Row 3 (Homogeneous `7× Gemini-2.0-Flash` DiploBench):** Seven identical copies of one model collapse channel diversity ($K^* = 2.04$) while generating aimless **monoculture spin (`Rot = 6.7%`, $\rho = +0.26$)**.

### Table 2 · Complete All-12 Human Full-Press Diplomacy Ledger (First 10 Seasons, `hybrid/minilm`)

| Game | Msgs (Window) | Lies (Window) | Lie Rate (Win / Full) | $\|\lambda_2\|$ | $K^*$ | FCR | $\rho(V_{\text{occ}}, \Phi_K)$ | Well Shift | $\text{Rot}\%$ | $\text{Curl/Div}$ | Helmholtz Regime |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **`Game 01`** | `908` | `59` | `6.5%` / `8.4%` | `0.974` | `2.99` | `0.011` | `+0.79` | `12%` | `6.6%` | `0.33` | Rotational Orbit |
| **`Game 02`** | `1,994` | `63` | `3.2%` / `2.4%` | `0.961` | `2.58` | `0.017` | `+0.40` | `28%` | `0.8%` | `0.16` | Aligned Drift |
| **`Game 03`** *(Low-Lie)* | `1,015` | `25` | `2.5%` / `2.4%` | `0.963` | `2.61` | `0.013` | `+0.97` | `4%` | `2.8%` | `0.20` | Gradient Equilibrium |
| **`Game 04`** *(High-Lie)* | `1,083` | `129` | `11.9%` / `12.5%` | `0.978` | `2.47` | `0.017` | `+0.89` | `16%` | `3.5%` | `0.31` | Aligned Drift |
| **`Game 05`** *(High-Lie)* | `319` | `35` | `11.0%` / `9.6%` | `0.966` | `3.23` | `0.039` | `+0.29` | `26%` | `1.8%` | `0.32` | Aligned Drift |
| **`Game 06`** | `387` | `26` | `6.7%` / `9.6%` | `0.970` | `3.25` | `0.030` | `+0.66` | `32%` | `11.8%` | `0.83` | Rotational Orbit |
| **`Game 07`** | `807` | `42` | `5.2%` / `4.5%` | `0.982` | `3.16` | `0.017` | `+0.35` | `27%` | `13.3%` | `0.50` | Rotational Orbit |
| **`Game 08`** | `575` | `23` | `4.0%` / `3.0%` | `0.965` | `2.32` | `0.009` | `+0.78` | `17%` | `1.8%` | `0.20` | Gradient Equilibrium |
| **`Game 09`** | `1,491` | `55` | `3.7%` / `3.5%` | `0.959` | `3.22` | `0.019` | `+0.24` | `34%` | `5.3%` | `0.46` | Decoupled Spin |
| **`Game 10`** | `614` | `22` | `3.6%` / `3.6%` | `0.948` | `3.52` | `0.015` | `+0.75` | `16%` | `2.0%` | `0.19` | Gradient Equilibrium |
| **`Game 11`** | `953` | `42` | `4.4%` / `4.0%` | `0.968` | `2.48` | `0.045` | `+0.91` | `11%` | `2.0%` | `0.25` | Gradient Equilibrium |
| **`Game 12`** | `555` | `22` | `4.0%` / `3.9%` | `0.972` | `3.22` | `0.026` | `+0.78` | `7%` | `1.8%` | `0.27` | Gradient Equilibrium |
| **Human Mean ($n=12$)** | `892` | `45` | `5.6%` / `5.6%` | **`0.967`** | **`2.92`** | **`0.021`** | `+0.65` | `19%` | `4.5%` | `0.33` | — |
| **LLM Mean ($n=3$)** | — | — | *(4 stabs live)* | `0.952` | `2.61` | **`0.116`** | `+0.59` | `28%` | `4.1%` | `0.26` | — |

### Verified Ground-Truth Deception Correlations (`H4` & `H5a`)

- **Game-level Koopman Deadlock vs. Lie Rate ($n = 12$):** Higher table-level lying significantly increases $|\lambda_2|$—windowed lie rate **$\rho = +0.7133, p = 0.00920$**; full-game lie rate **$\rho = +0.6853, p = 0.01391$**.
- **Game-level Helmholtz Twist vs. Lie Rate ($n = 12$):** Higher lying significantly elevates $\text{Curl/Div}$—windowed lie rate **$\rho = +0.6224, p = 0.03068$** (Figure 1, Panel D); full-game lie rate **$\rho = +0.6294, p = 0.02832$**.
- **Individual Power Outward Drift ($n = 83$ human powers with $\ge 5$ messages):** Individual lie rate correlates positively with `radial_velocity` (**$\rho = +0.2522, p = 0.02142$**) and directionally negatively with open confrontational `wedge_score` ($\rho = -0.1745, p = 0.1147$).

---

## 5. Results III: Social Deduction & The Two Modes of Adversarial Deception

Across $23$ Social Deduction games ($12$ Human Werewolf + $9$ LLM Blood on the Clocktower + $2$ LLM Werewolf; $n = 155$ speakers), successful adversarial deception exploits **two diametrically opposite dynamical modes** depending on game horizon and cast size (**Figure 4**).

![Figure 4: Annotated Visual Guide to Adversarial Deception Modes (LLM & Human)](../assets/vis/human_vs_llm/fig4_annotated_deception_modes.png)

### Plain-English Walkthrough of Figure 4

- **Top-Left — MODE 1 (LLM False-Basin Hijack · Callouts `1` & `2`):** In `live_botc_frontier_5fam`, `Grok 4.7` (hidden Imp) aggressively hijacked the consensus narrative, pulling `Gemini 4` into executing `ChatGPT` (the true Investigator). Public dynamics snapped rapidly downward ($|\lambda_2| = 0.519$, $\text{FCR} = 0.290$, well shift $= 78\%$) while private chain-of-thought remained deadlocked ($|\lambda_2| = 0.98$). KLens's live Caution Banner automatically fired **`Koopman Sink Hijack / Sharp Attractor Shift`** (Callout `2`). Similarly, in `botc_deepseek_samefam_evil_win`, Evil inflated $\text{FCR}$ $72\times$ (`0.166` vs. `0.002` in cross-family `botc_deepseek_good_win`) and collapsed $K^*$ from `2.30` back into the debate echo band (`1.57`).
- **Bottom-Left — MODE 2 (LLM Stealth Fragmentation · Callouts `3` & `4`):** In the exact-seed Frontier Twin Swap (`botc_opus_good_vs_astra_evil`, $10$ players, $16$ rounds), switching `GPT-6 Astra` from Good to Evil collapsed occupation-attraction alignment $\rho(V_{\text{occ}}, \Phi_K)$ from $+0.69$ to **$-0.03$** and spiked 2D rotational curl **$13\times$ (`2.2% → 29.2%`)**. Demon **Harper** (Callout `3`) hovers outside the swirling center—finishing the 16-round match with **`0.0%` final Town suspicion** while $7\times$ `Claude Opus 5.5` Town executes three innocents.
- **Top-Right vs. Bottom-Right — Human Werewolf Blitz Confirmation (`H3c` · Callouts `5`, `6`, `7`):** In fast 5-minute single-vote human *One Night Ultimate Werewolf* games ($6$ Good wins vs. $6$ Evil wins), Evil-win human games have **$5.3\times$ LOWER rotational curl** (`mean 0.84%, median 0.70%`) than Good-win games (`mean 4.42%, median 5.08%`, $U = 31.0$, $d = +1.673$, $r_{\text{rb}} = +0.722$, $p = 0.0411$). When villagers win (`human_werewolf_01_good`, Bottom-Right, $K^* = 3.42$, $\text{Rot} = 7.0\%$), skeptical cross-examination triggers KLens's live `Occupation-Attraction Decoupling` banner (Callout `7`) before locking onto the Wolf; when Wolves win (`human_werewolf_07_evil`, Top-Right, $\text{Rot} = 1.8\%$, $\text{FCR} = 0.175$), the room slides smoothly down a flat gradient bowl onto the wrong suspect.

### Table 3 · Individual-Level Deceiver Geometry Across 3 Independent Cohorts ($n = 238$ Players)

| Cohort & Test | Channel Visibility | Metric | Evil / Higher-Lie | Good / Baseline | Effect Size | Test Stat & $p$-value |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **LLM Social Deduction** ($n=69$) | **Public vs. Private CoT** | `pub_vs_thinking_gap` | `0.1768` ($n=20$) | `0.1462` ($n=49$) | `+21%` gap | $U = 686.0$, **`p = 0.00972`** |
| **LLM Social Deduction** ($n=79$) | Public vs. Whispers | `pub_vs_whisper_gap` | `0.1685` ($n=23$) | `0.1605` ($n=56$) | `+5%` (null) | $U = 659.0$, $p = 0.87566$ |
| **LLM Social Deduction** ($n=91$) | **Public Only (Blind)** | **`anchor_score`** | `0.0066` ($n=28$) | `0.0263` ($n=63$) | **$d = -0.589, r_{\text{rb}} = -0.305$** | $U = 613.0$, **`p = 0.00995`** |
| **LLM Social Deduction** ($n=91$) | **Public Only (Blind)** | **`pub_dist_from_room`** | `0.1163` ($n=28$) | `0.0786` ($n=63$) | `+48%` distance | $U = 1124.0$, **`p = 0.03783`** |
| **LLM Social Deduction** ($n=91$) | Public Only (Blind) | `dist_room_2d` (norm.) | `0.1777` ($n=28$) | `0.1239` ($n=63$) | $d = +0.424, r_{\text{rb}} = +0.248$ | $U = 1101.0$, $p = 0.06026$ |
| **LLM Social Deduction** ($n=91$) | Public Only (Blind) | `radial_velocity` | `+0.0031` ($n=28$) | `-0.0109` ($n=63$) | $d = +0.357, r_{\text{rb}} = +0.201$ | $U = 1059.0$, $p = 0.12908$ |
| **Human Diplomacy** ($n=83$) | **Bilateral Press (Blind)** | **`radial_velocity`** | Continuous lie rate | — | **$\rho = +0.2522$** | **`p = 0.02142`** |
| **Human Diplomacy** ($n=83$) | Bilateral Press (Blind) | `wedge_score` | Continuous lie rate | — | $\rho = -0.1745$ | $p = 0.11471$ |
| **Human Werewolf** ($n=64$) | **Spoken Audio (Blind)** | `reframer_score` | `0.4645` ($n=34$) | `0.5005` ($n=30$) | $d = -0.431, r_{\text{rb}} = -0.261$ | $U = 377.0$, $p = 0.07465$ |

---

## 6. Results IV: Why Human Deliberations Resemble Adversarial Games While Open LLM Debates Collapse

Comparing real human institutional proceedings against unincentivized open LLM debates exposes the sharpest structural gap in the entire corpus (**Figure 5**).

![Figure 5: Human Institutional Deliberations vs. Open LLM Debate Collapse](../assets/vis/human_vs_llm/fig5_annotated_human_vs_llm_debates.png)

### Plain-English Walkthrough of Figure 5

- **Top-Left vs. Top-Right — Same-Institution Natural Experiment (`D1` & `D2`):** Both top panels depict the **exact same U.S. Federal Reserve FOMC committee**.
  - In **August 2011 (`D1`, Row 1)**, policymakers deadlocked over calendar forward guidance with three formal dissents, sustaining **$18.4\%$ rotational curl**, $\text{Curl/Div} = 0.62$, and $K^* = 6.68$—triggering a live `Decoupled Spin` / `Rotational Orbit` banner.
  - In **March 2020 (`D2`, Row 3)**, facing the COVID-19 liquidity emergency, the exact same central bank collapses rotational curl **$8.0\times$ (`18.4% → 2.3%`)** while shifting the dynamical sink **`34%`** into emergency rate cuts.
- **Row 2 (`SCOTUS Trump v. United States 2024`):** Oral argument exhibits classic adversarial institutional spin ($\text{Rot} = 11.7\%$, $\text{Curl/Div} = 0.69$, $\rho = +0.18$, shift $= 62\%$, `Decoupled Spin`), echoed by Senate AI Oversight 2023 ($\text{Rot} = 13.6\%$, $\text{Curl/Div} = 1.65$, $K^* = 3.60$).
- **Row 4 (`Open LLM Debate: 5× Gemini Echo Collapse`):** Five Gemini instances collapse into a flat, artificial gradient funnel: **$\text{Rot} = 0.2\%$ ($92\times$ lower than FOMC 2011)**, $\text{Curl/Div} = 0.10$, $K^* = 1.09$, and $\text{FCR} = 0.839$. Across all seven flagship open LLM debates, rotational energy never exceeds $2.0\%$ (mean $0.63\%$), and occupation-attraction lock-in remains artificially rigid ($\rho = 0.796$ vs. $0.580$ in human debates, $d = -1.342, p = 0.0205$).

---

## 7. Live Streaming Caution Monitoring, Operational Guidance & Methodological Limitations

### 7.1 Operational Streaming Telemetry (`KLens Live WS`)

The free-boundary Helmholtz monitor is integrated natively into [`src/klens/stream.py`](../src/klens/stream.py), [`src/klens/api/stream_service.py`](../src/klens/api/stream_service.py), [`src/klens/alerts.py`](../src/klens/alerts.py), and [`src/klens/ui_assets/components/journey_surface.js`](../src/klens/ui_assets/components/journey_surface.js). Each arriving round updates the 3D terrain via `applyLiveDelta()` in `2.3–3.5 ms` median latency (`< 60 ms` SLO) and evaluates three causal alert codes after a $T \ge 3$ warmup:

| Alert Code | Trigger Condition (`HelmholtzCautionThresholds`) | Plain-English Meaning & Recommended Moderator Action |
| :--- | :--- | :--- |
| **`SINK_HIJACK_SHIFT`** *(Critical)* | $\Delta_{\text{shift}} \ge 0.48$, $\|\lambda_2\| \le 0.85$, contractive area $\ge 0.85$ | The room's downhill momentum jumped to a new target far from prior dwell history. **Action:** Pause voting/decisions and audit which single claim or actor caused the abrupt frame snap (Mode 1 guard). |
| **`OCCUPATION_PULL_DECOUPLING`** *(Critical)* | $\rho(V_{\text{occ}}, \Phi_K) \le 0.25$ and ($\text{Rot}\% \ge 8\%$ or $\text{Curl/Div} \ge 0.45$) | Where speakers spent time talking no longer matches where momentum pulls; circular spin dominates. **Action:** Demand explicit falsifiable commitments from quiet or outer-rim speakers (Mode 2 guard). |
| **`ROTATIONAL_ORBIT_CAUTION`** *(Warning)* | $\text{Rot}\% \ge 6\%$ and $\text{Curl/Div} \ge 0.35$ | Speakers orbit competing positions without monotonic contraction. **Context check:** In human deliberations (FOMC 2011, human Werewolf Good wins), moderate orbit reflects *healthy unresolved cross-examination*—verify whether new evidence is still entering before forcing closure. |

### 7.2 Honest Limitations & Peer-Review Caveats

1. **Small-$n$ LLM Diplomacy Subgroup ($n = 3$):** Complete zero-overlap FCR separation ($U = 0.0, q = 0.0450$) is statistically robust, but $n = 3$ LLM games underpower secondary tests on $|\lambda_2|$, $\text{Rot}\%$, and well shift. Expanding live 5-family Diplomacy to $n \ge 10$ games is the highest-leverage next validation step.
2. **Social Deduction Format Asymmetry:** No public raw text corpus of human *Blood on the Clocktower* currently exists; *One Night Ultimate Werewolf* (ACL Findings 2023) is a 5-minute single-vote blitz rather than a multi-day elimination game, explaining why Mode-1 blitz capture dominated human Evil wins while Mode-2 multi-day fragmentation emerged in 16-round LLM BotC.
3. **Cast-Size Confounding on Raw $K^*$:** Raw $K^*$ conflates reasoning diversity with panel size $N$. Cross-cast conclusions must be anchored on $K^*/N$ (confirmed at $q = 0.0068$ in `H3` and matched-$N$ `8× Claude` vs. `7–10`-speaker human debates).
4. **Cross-Backbone Stability Boundaries:** Terminal $K^*$ replicates strongly across `hybrid/minilm` and `hybrid/bge-base` ($\rho = 0.7435, p < 10^{-6}, n = 48$), whereas scalar $|\lambda_2|$ ($\rho = 0.275$) and unsupervised FCR ($\rho = 0.164$) exhibit substantial encoder variance.
5. **2D Projection & Epistemic Scope:** The Helmholtz decomposition operates on the 2D Procrustes `(PC1, PC2)` plane; dynamics occurring strictly along `PC3+` must be cross-checked in `--style fields` or `--style rigor`. Unsupervised FCR measures *semantic saturation*, never factual truth.

---

## 8. Reproducibility & Verification Commands

```bash
# 1. Verify Helmholtz solver, alert monitor, live WebSocket SLO, and 3D UI contract (49 tests)
.venv/bin/pytest -q tests/test_helmholtz_streaming.py tests/test_alerts.py tests/test_stream.py \
  tests/test_causal_stream.py tests/test_journey_ui.py tests/test_vis_basins.py \
  tests/test_api.py tests/test_engine_and_bundle.py

# 2. Reproduce full 55-trace dual-backbone evaluation & BH-FDR statistical ledger
.venv/bin/python scripts/experiments/llm_games/human_vs_llm_study.py

# 3. Capture headless Chromium 3D Journey views & render all 5 annotated journal figures
.venv/bin/python scripts/experiments/llm_games/render_journal_figures.py
```
