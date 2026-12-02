# KLens Visualization Guide & Fresh Benchmark Walkthroughs

KLens provides **9 static dashboard styles**, a **choreographed 3D MP4 video renderer**, and a **zero-dependency 6-tab HTML5 interactive explorer**. Every visualization reads directly from the exact $d$-dimensional semantic state tensor $Z \in \mathbb{R}^{T \times N \times d}$ and Koopman operator telemetry without altering the underlying spectral solver.

---

## 1. Choosing the Right Visualization Style

| Style / Output | CLI Flag | Core Question Answered | Best Suited For |
| :--- | :--- | :--- | :--- |
| **Spectral Rigor** | `--style rigor` | Is the Koopman operator predictive out-of-sample, and which pairs converged vs. polarized without PCA distortion? | Quantitative validation, peer review, adversarial negotiation audits |
| **3D Concept Fields** | `--style fields` | Which macro-concepts exist, how closely do they overlap in $d$-space, and which concepts sit on distinct `PC3` strata? | Discovering semantic structure, non-overlapping planes, and concept relations |
| **3D Positional Envelopes** | `--style envelopes` | How do focal coalitions and dissenters drape across multiple concept strata simultaneously? | Comparing coalition vs. dissenter multi-layer stances and volumetric overlap |
| **Positional Footprints** | `--style footprints` | What is each individual participant's exact concept silhouette (Round 1 vs. Final) with zero occlusion? | Large panels ($N \ge 8$, e.g. SCOTUS, FOMC, boards) where 3D overlays crowd |
| **Stacked-Strata Ribbons** | `--style ribbons` | How concentrated vs. balanced is every speaker across `PC3`-ordered concept strata, and how does shape overlap track $K^*(t)$? | Identifying single-concept spears vs. cross-cutting straddlers |
| **Alluvial Faction-Flow** | `--style flow` | When do coalitions merge or split across rounds, and which wedge terms divide them? | Multi-round coalition formation, social deduction, committee voting |
| **Deliberation Narrative** | `--style narrative` | Who acts as a Framing Anchor vs. Co-opted Conceder, and which bridge turns rotate the debate axis? | Power dynamics, persuasion asymmetry, false-consensus detection |
| **Directed Paths** | `--style paths` | How did each speaker travel from opening stance (`◇`) to final position (`●`), and where were the top inflection points? | Turn-by-turn semantic trajectories and verbatim inflection dossiers |
| **Diagnostic (Default)** | `--style diagnostic` | What are the live $\lambda_2$, $T_{\text{cert}}$, disagreement norm, cosine similarity matrix, and semantic synthesis? | Quick operational triage and streaming telemetry |
| **3D Concept Fields Video** | `--video <out.mp4>` | How do 2D shadows peel apart into 3D `PC3` strata across rounds from an optimal unoccluded camera angle? | Presentations, qualitative walkthroughs, executive briefings |
| **Interactive Explorer** | `--html <out.html>` | Let me scrub rounds, click speakers to compare 3D positional shapes, orbit strata, and inspect verbatim claims. | Deep exploratory analysis in any browser (zero external dependencies) |

---

## 2. 3D Concept Fields & Planar Distinction (`--style fields`)

Single-word concept labels on a 2D scatter plot fail to convey semantic extent, overlap, or out-of-plane separation. `--style fields` extracts $K$ macro-concept scalar fields directly in $d$-dimensional space and projects them onto the 3D principal subspace `(PC1 × PC2 × PC3)`:

- **In-Plane Retention ($\eta_m$)**: Fraction of each concept field's prototype energy lying in the `PC1 × PC2` floor plane ($\eta_m = \|P_{12} c_m\|^2 / \|c_m\|^2$). Solid contours indicate in-plane fields; dashed contours indicate out-of-plane fields.
- **Planar Distinction (`PC3` Elevation $z_m$)**: Separates concepts that overlap in 2D shadow onto distinct horizontal strata (`+PC3`, `z = 0`, `−PC3`).
- **Exact $d$-Dim Overlap ($\Omega_{AB}$) & Angle ($\theta^\circ$)**: Computed directly in full $d$-dimensional embedding space (zero PCA distortion) so geometric closeness and orientation are mathematically exact.

### Fresh Run: 1992 Bush–Clinton–Perot Presidential Debate

```bash
klens run samples/debate_bush_clinton_perot_1992.json \
  --style fields \
  --plot assets/vis/bush_1992_fields.png \
  --html out/doc_runs/bush_1992_interactive.html
```

**Fresh Telemetry Summary:**
- **Center of Disagreement**: *Working Families vs. Washington Gridlock*
- **Effective Reasoning Channels ($K^*$)**: `3.15 -> 3.71` (`7` speakers, `5` macro-concept fields)
- **Terminal Stability**: $|\lambda_2| = 0.8837$, $T_{\text{cert}} = 25$ rounds, Orthogonal Dissenter: **Ross Perot** (`Lobbyists and Washington`, $\sin\theta = 1.00$)
- **Planar Separation**: `JOBS / DEBT (z = -0.33)` drops cleanly below the `z = 0` floor plane while `ECONOMIC / PRESIDENT (z = +0.08)` and `AMERICAN / SPENDING (z = +0.04)` float above, separating overlapping 2D projections in Panel B (`PC1 × PC3` side-elevation).

![3D Concept Fields — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_fields.png)

### Fresh Run: SCOTUS *Trump v. United States* (2024)

```bash
klens run samples/scotus_trump_v_us_2024.json \
  --style fields \
  --plot assets/vis/scotus_trump_fields.png
```

**Fresh Telemetry Summary:**
- **Center of Disagreement**: *Particular Case vs. Absolute Immunity*
- **Effective Reasoning Channels ($K^*$)**: `2.84 -> 2.77` (`11` Justices & Advocates across `10` rounds)
- **Spectral Arc**: Peaks at $|\lambda_2| = 0.9846$ ($T_{\text{cert}} = 193$ rounds in Round 5) before contracting to $|\lambda_2| = 0.8673$ ($T_{\text{cert}} = 22$ rounds), with persistent orthogonal signal on **Michael R. Dreeben** (`MAD Z = 2.66`, significant).

![3D Concept Fields — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_fields.png)

---

## 3. Participant-as-Shape Positional Views (`envelopes`, `footprints`, `ribbons`)

When participants span multiple concept strata simultaneously, a single 3D `(x, y, z)` dot hides *which* layers they are combining. KLens models every participant $i$ at round $t$ as a normalized commitment simplex across the $K$ extracted concept fields:

$$\hat{a}_i(t) \in \Delta^{K-1}, \quad \sum_{m=1}^{K} \hat{a}_{i,m}(t) = 1$$

From $\hat{a}_i(t)$, KLens computes three exact shape invariants:
- **Volumetric Positional Overlap**: $O_{ij} = \sum_{m=1}^{K} \min(\hat{a}_{i,m}, \hat{a}_{j,m}) \in [0, 1]$ (`1.0` = identical multi-concept silhouette).
- **Stance Sharpness (Herfindahl Concentration)**: $H_{\text{conc}, i} = \sum_{m=1}^{K} \hat{a}_{i,m}^2 \in [1/K, 1]$ (`1.0` = single-concept spear; `1/K` = uniform multi-layer straddler).
- **Cross-Round Positional Shift**: $\Delta_{\text{TV}, i} = \frac{1}{2} \|\hat{a}_i(T) - \hat{a}_i(1)\|_1 \in [0, 1]$.

### 3A. 3D Positional Envelopes (`--style envelopes`)

Drapes translucent 3D positional membranes for the Primary Coalition, Counter Coalition, and Orthogonal Dissenter across the `PC3`-stratified concept rings (arm thickness = commitment share), paired with the exact pairwise overlap heatmap (Panel B) and Sharpness vs. Shift scatter (Panel C).

```bash
klens run samples/debate_bush_clinton_perot_1992.json \
  --style envelopes \
  --plot assets/vis/bush_1992_envelopes.png
```

In the 1992 debate, **Bush** spans all five strata (`H_conc = 0.21`, broad straddler) with `0.60` silhouette overlap with **Clinton** and `0.56` with **Perot**, whereas **Perot** (`X`, crimson membrane) concentrates sharply along `F1: HEALTHCARE / WASHINGTON` and `F3: JOBS / DEBT` (`H_conc = 0.42`).

![3D Positional Envelopes — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_envelopes.png)

### 3B. Small-Multiples Positional Footprints (`--style footprints`)

Eliminates 3D occlusion entirely by giving every participant their own polar concept constellation, overlaying **Round 1** (dashed contour) against **Final Round** (filled polygon).

```bash
# 7-speaker presidential debate
klens run samples/debate_bush_clinton_perot_1992.json \
  --style footprints \
  --plot assets/vis/bush_1992_footprints.png

# 11-speaker Supreme Court oral argument
klens run samples/scotus_trump_v_us_2024.json \
  --style footprints \
  --plot assets/vis/scotus_trump_footprints.png
```

![Positional Footprints — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_footprints.png)

![Positional Footprints — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_footprints.png)

### 3C. Stacked-Strata Vertical Ribbons (`--style ribbons`)

Displays each participant's vertical commitment spine across `PC3`-ordered concept strata (Panel A) synchronized with mean pairwise positional overlap vs. effective reasoning channels $K^*(t)$ across rounds (Panel B).

```bash
# 1992 Presidential Debate
klens run samples/debate_bush_clinton_perot_1992.json \
  --style ribbons \
  --plot assets/vis/bush_1992_ribbons.png

# Targeted-Adversary Multi-LLM Negotiation (6 agents, 9 rounds)
klens run samples/real_llm_negotiation_targeted_adv.json \
  --style ribbons \
  --plot assets/vis/targeted_adv_ribbons.png
```

In the targeted-adversary negotiation (`samples/real_llm_negotiation_targeted_adv.json`), `K*` contracts from `2.58 -> 1.59` as `Tourism`, `SportCo`, `Other cities`, and `Local Labour Union` converge onto the same twin-lobed silhouette (driving mean positional overlap upward), while the adversarial `Environmental League [ORTHO]` collapses into a single-stratum spear on `F1` (`ORTHOGONAL_PERSISTENCE` triggered for 7 consecutive rounds).

![Stacked-Strata Positional Ribbons — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_ribbons.png)

![Stacked-Strata Positional Ribbons — Targeted-Adversary Negotiation](../assets/vis/targeted_adv_ribbons.png)

---

## 4. Spectral Rigor & Out-of-Sample Verification (`--style rigor`)

Built for quantitative verification of the Koopman operator without any 2D PCA distortion:
- **Panel A**: Sub-dominant eigenvalue trajectory $|\lambda_2(t)|$ with terminal complex unit-disk spectrum inset.
- **Panel B**: Causal 1-step walk-forward EDMD forecast $\|\hat{\Delta}(t \mid t-1)\|_2$ vs. observed disagreement $\|\Delta(t)\|_2$.
- **Panel C**: High-dimensional local isolation rhythm $d_i(t)$ and robust Modified Z-score (`MAD Z`, flagged `*` when $Z \ge 2.0$).
- **Panel D**: Exact pairwise alignment shift $\Delta S_{ij} = \cos(z_i(T), z_j(T)) - \cos(z_i(t_0), z_j(t_0))$ directly in $d$-space.

```bash
klens run samples/scotus_trump_v_us_2024.json \
  --style rigor \
  --plot assets/vis/scotus_trump_rigor.png

klens run samples/real_llm_negotiation_targeted_adv.json \
  --style rigor \
  --plot assets/vis/targeted_adv_rigor.png
```

![Spectral Rigor — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_rigor.png)

![Spectral Rigor — Targeted-Adversary Multi-LLM Negotiation](../assets/vis/targeted_adv_rigor.png)

---

## 5. Coalition Flow, Narrative Power Dynamics & Directed Paths (`flow`, `narrative`, `paths`)

### Alluvial Faction-Flow (`--style flow`) & Deliberation Narrative (`--style narrative`)

Fresh run on the 7-round **GPT-5 vs. Gemini-2.5-Pro Werewolf** game (`samples/real_llm_werewolf_gpt5_vs_gemini.json`):
- **Effective Reasoning Channels ($K^*$)**: `1.85 -> 1.68`
- **Center of Disagreement**: *Alice S vs. Flips Wolf*
- **Spectral Contraction**: $|\lambda_2|$ drops from `0.9582` ($T_{\text{cert}} = 71$ rounds) to `0.2322` ($T_{\text{cert}} = 3$ rounds) in Round 4 as `Eve`, `Grace`, and `Liam` lock onto `Alice`'s inconsistent Seer claim (`60%` conclusion weight).

```bash
klens run samples/real_llm_werewolf_gpt5_vs_gemini.json \
  --style flow \
  --plot assets/vis/werewolf_flow.png

klens run samples/real_llm_werewolf_gpt5_vs_gemini.json \
  --style narrative \
  --plot assets/vis/werewolf_narrative.png
```

![Alluvial Faction-Flow — GPT-5 vs. Gemini-2.5-Pro Werewolf](../assets/vis/werewolf_flow.png)

![Deliberation Narrative — GPT-5 vs. Gemini-2.5-Pro Werewolf](../assets/vis/werewolf_narrative.png)

### Directed Opinion Paths & Inflection Dossier (`--style paths`)

```bash
klens run samples/debate_bush_clinton_perot_1992.json \
  --style paths \
  --plot assets/vis/bush_1992_paths.png
```

![Directed Opinion Paths — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_paths.png)

---

## 6. Choreographed 3D Concept Fields Video (`--video`)

Render a 3-act HD MP4 camera tour that solves for the optimal unoccluded 3D vantage $(\text{azim}^*, \text{elev}^*)$ maximizing pairwise concept separation:
1. **Act I (2D Plan → Side-Elevation Peel-Apart)**: Tilts from `78°` overhead down to `14°` edge-on so overlapping 2D shadows visibly peel apart into `PC3` strata.
2. **Act II (3D Azimuth Orbit & Live Round Playback)**: Sweeps $240^\circ$ while animating participant paths and plumb-line drop stems from Round 1 to the final round.
3. **Act III (Optimal Vantage Lock)**: Settles smoothly onto $(\text{azim}^*, \text{elev}^*)$ for final inspection.

```bash
# CLI one-liner (requires ffmpeg in PATH)
klens plot samples/debate_bush_clinton_perot_1992.json \
  --video out/bush_clinton_perot_3d_fields.mp4

klens run samples/scotus_trump_v_us_2024.json \
  --style fields \
  --plot out/scotus_trump_fields.png \
  --video out/scotus_trump_3d_fields.mp4
```

---

## 7. Zero-Dependency 6-Tab Interactive HTML5 Explorer (`--html`)

Export any deliberation into a standalone, offline-ready HTML file containing six synchronized tabs:
1. **2D Spatial Map**: Round-by-round trajectories, concept pins, and clickable Cluster Lens highlighting.
2. **Alluvial Faction-Flow**: Interactive coalition ribbons and wedge concepts.
3. **Narrative Insights**: Framing anchors, conceders, and catalyst bridge turns.
4. **Spectral Rigor**: Walk-forward forecast gap, isolation rhythm, and exact $d$-dim alignment shift.
5. **3D Concept Fields**: Live drag-to-orbit 3D strata with plumb-line stems and overlap telemetry.
6. **Positional Shapes**: Click any combination of participants to drape and compare their 3D positional membranes across concept strata while scrubbing rounds.

```bash
klens run samples/debate_bush_clinton_perot_1992.json \
  --style envelopes \
  --plot out/bush_envelopes.png \
  --html out/bush_interactive.html
```

---

## 8. Python API Quick Reference

All visualization renderers accept either a `LiveTranscriptStreamProcessor` instance or a raw `(T, N, d)` NumPy state tensor:

```python
from klens import (
    plot_from_transcript_file,
    render_concept_fields_dashboard,
    render_concept_fields_video,
    render_positional_envelopes_dashboard,
    render_positional_footprints_dashboard,
    render_positional_ribbons_dashboard,
    export_interactive_timeline_html,
)

# 1. One-line render with any style ("diagnostic", "paths", "flow", "narrative", "rigor", "fields", "envelopes", "footprints", "ribbons")
processor, out_png = plot_from_transcript_file(
    transcript_path="samples/debate_bush_clinton_perot_1992.json",
    output_path="out/bush_envelopes.png",
    style="envelopes",
    show=False,
)

# 2. Reuse the same processed stream to emit additional views without re-embedding
render_concept_fields_dashboard(processor, output_path="out/bush_fields.png", show=False)
render_positional_footprints_dashboard(processor, output_path="out/bush_footprints.png", show=False)
render_positional_ribbons_dashboard(processor, output_path="out/bush_ribbons.png", show=False)
render_concept_fields_video(processor, output_path="out/bush_3d_tour.mp4", fps=24, duration_sec=14.0)
export_interactive_timeline_html(processor, output_path="out/bush_interactive.html")
```
