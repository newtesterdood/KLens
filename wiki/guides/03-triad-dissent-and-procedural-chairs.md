# 03 · Geometric Triad, Chairs & Spectral Leverage

[← 02 · 3D Journey, 2D Folio & Artifact Exports](02-3d-journey-and-2d-folio-surfaces.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#03-triad-dissent-and-procedural-chairs) | [04 · Conformal Certificates, Spectrum & Rigor →](04-conformal-certification-and-spectral-rigor.md)

**Full Title:** Geometric Triad Disagreement Spectrum, Procedural Chair Split & Spectral Leverage  
**Runtime / Dataset:** `hybrid/minilm · Targeted-Adversary LLM Negotiation + FDA Aducanumab AdCom`  
**Research Basis:** Multi-Cluster Residuals (Phantom-Center Fix) · Procedural Chair Split · LOO Keystone Quadrants (2603.20324, 2602.03794)  
**Recorded Walkthrough Video:** [`walkthrough.mp4`](../media/03-triad-dissent-and-procedural-chairs/walkthrough.mp4) (1.24 MB, `1440×900` H.264)

## Prerequisites

- KLens Workbench running with `hybrid/minilm · adaptive`.
- Bundled samples `samples/real_llm_negotiation_targeted_adv.json` and `samples/fda_aducanumab_adcom.json`.

## Walkthrough Video

<video src="../media/03-triad-dissent-and-procedural-chairs/walkthrough.mp4" controls preload="metadata" width="100%"></video>

*Direct link:* [Open `walkthrough.mp4`](../media/03-triad-dissent-and-procedural-chairs/walkthrough.mp4)

## Original Source Research & References

- **[When Agents Disagree: The Selection Bottleneck in Multi-Agent LLM Pipelines](https://arxiv.org/abs/2603.20324)** — Artem Maryanskyy, Dmitry Budnikov, and Alibek T. Kaliyev (2026) (`arXiv:2603.20324`) · Modules: `spectral.py, vis_triad.py, geometry.py`
- **[Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis](https://arxiv.org/abs/2608.05956)** — Nuzhat Khan and Indrakshi Dey (2026) (`arXiv:2608.05956 [cs.MA]`) · Modules: `spectral.py, vis_spectrum.py, vis_basins.py`
- **[Understanding Agent Scaling in LLM-Based Multi-Agent Systems via Diversity](https://arxiv.org/abs/2602.03794)** — Yingxuan Yang, Chengrui Qu, Muning Wen, Laixi Shi, Ying Wen, Weinan Zhang, Adam Wierman, and Shangding Gu (2026) (`arXiv:2602.03794`) · Modules: `channels.py, spectral.py, vis_leverage.py`
- **[Opinion Fluctuations and Disagreement in Social Networks](https://arxiv.org/abs/1009.2653)** — Daron Acemoglu, Giacomo Como, Fabio Fagnani, and Asuman Ozdaglar (2013) (`Mathematics of Operations Research 38(1):1–27 · DOI:10.1287/moor.1120.0570 · arXiv:1009.2653`) · Modules: `geometry.py, state.py`
- **[Echoes of Power: Language Effects and Power Differences in Social Interaction](https://arxiv.org/abs/1112.3670)** — Cristian Danescu-Niculescu-Mizil, Lillian Lee, Bo Pang, and Jon Kleinberg (2012) (`WWW 2012 · pp. 699–708 · DOI:10.1145/2187836.2187931 · arXiv:1112.3670`) · Modules: `calibration/placebos.py`
- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)

## What This Study Tests (Plain-English Intuition)

In real deliberations, distance from the room average is notoriously misleading: in a 50/50 split, the mathematical average sits in an empty no-man's-land ('Phantom Center'), and neutral moderators often look just as 'off-axis' as adversarial saboteurs. KLens solves both problems via multi-cluster local residuals, the full `0° / 90° / 180° / Outlier` Geometric Triad, and `procedural_score` gating—separating an adversarial LLM saboteur (`Environmental League`, `✦`) from a neutral FDA presiding officer (`Dr. LaToya Bonner`, `✧`).

## Why the Math Works (Mechanism & Formula Breakdown)

- **Multi-Cluster Local Residuals (Phantom-Center Fix):** Instead of measuring every speaker against one global centroid, KLens clusters substantive factions first and computes each actor's local distance `d_i^local` plus polar angle `θ_i` against the principal contention axis (`0°` Aligned, `90°` Orthogonal, `180°` Antipodal Contrarian, Radial Outlier).
- **Procedural Chair Split (`procedural_score`):** Combines interrogative turn structure, brief procedural framing, and neutral turn-taking markers to split `90°` off-axis actors into filled Aubergine stars (`✦` Substantive Orthogonal) vs. outlined Slate compass roses (`✧` Procedural Chair).
- **LOO Keystone Quadrants (`leverage`, `Δ|λ₂|^{(-i)} × ΔK^{*(-i)}`):** Removes each speaker counterfactually to distinguish *Principled Holdouts* and *Keystone Stabilizers* from *Redundant Echoes*, paired with directed lexical lead-lag transfer `L_{ij}`.

## How to Read the Visual Evidence

- **Targeted-Adversary Negotiation Triad (Step 1):** `Environmental League` stands clearly isolated on the Polar Astrolabe with significant `MAD Z` and top mode loading while cooperative stakeholders cluster cleanly.
- **Spectral Leverage Quadrant (Step 2):** Positive `ΔK*` identifies diversity keystones whose removal collapses effective channels, whereas negative `Δ|λ₂|` identifies actors whose removal accelerates consensus.
- **FDA AdCom Chair Contrast (Step 3):** Acting DFO `Dr. LaToya Bonner` is classified as a Procedural Chair (`✧`) rather than conflated with substantive `180°` clinical contrarians.

## What Would Falsify This Result

> If a balanced two-faction debate flags every member as an outlier (Phantom Center regression), or if a neutral presiding chair (`Bonner`, `ALJ Hymes`, `Roberts`) is mislabeled as a substantive saboteur without `procedural_score` separation, the Triad pipeline fails.

## Verified Readings Summary

| Metric | Measured Value |
|---|---|
| `adv_lambda_2` | `0.9658` |
| `adv_k_star` | `1.4537` |
| `adv_t_cert` | `87` |
| `fda_speakers` | `17` |
| `fda_lambda_2` | `0.8000` |
| `fda_k_star` | `3.4774` |

## Step-by-Step Manual Reproduction

### Step 1: Inspect Lens Plate (27) → triad on Targeted-Adversary Negotiation (Substantive Orthogonal ✦)

1. Open `samples/real_llm_negotiation_targeted_adv.json` from **`01 · Corpus & Ingest`**.
2. Switch `02 · Inspect & Playback` to **`Lens Plate (27)`**, choose **`triad`**, and expand **`Instrumentation & Visual Justification`**.
3. Verify that adversarial `Environmental League` is cleanly isolated as a Substantive Orthogonal (`✦`) with elevated `MAD Z`.

**Full-Viewport Capture (`step-01.png`):**

![Step 1: Inspect Lens Plate (27) → triad on Targeted-Adversary Negotiation (Substantive Orthogonal ✦)](../media/03-triad-dissent-and-procedural-chairs/step-01.png)

#### Zoomed Verification Reading (2×): Triad Mathematical Invariant & Credit Boundary Drawer

![Triad Mathematical Invariant & Credit Boundary Drawer](../media/03-triad-dissent-and-procedural-chairs/zoom-01-triad-justification.png)

> Separates 0° Aligned, 90° Substantive Orthogonal (✦) vs. Procedural Chair (✧), 180° Contrarian (▲), and Radial Outlier (◆).

#### Zoomed Verification Reading (2×): Triad Polar Astrolabe — Environmental League Saboteur Isolated

![Triad Polar Astrolabe — Environmental League Saboteur Isolated](../media/03-triad-dissent-and-procedural-chairs/zoom-01-triad-adv-plate.png)

> Unsupervised MAD-Z & local multi-cluster residual cleanly isolate adversarial Environmental League without Phantom-Center distortion.

**How to Verify Your Reading:** Triad justification drawer cites the strict credit boundary (`2603.20324` as single-round motivation; Geometric Triad & `procedural_score` as KLens originals) while isolating `Environmental League` cleanly.

### Step 2: Switch to leverage lens to inspect LOO Keystone Quadrants (Δ|λ₂| × ΔK*) and framing transfer L_ij

1. Collapse the justification drawer and switch the lens selector from `triad` to **`leverage`**.
2. Inspect the LOO Keystone Quadrant (`Δ|λ₂|^{(-i)} × ΔK^{*(-i)}`) and directed lexical framing transfer matrix `L_{ij}`.

**Full-Viewport Capture (`step-02.png`):**

![Step 2: Switch to leverage lens to inspect LOO Keystone Quadrants (Δ|λ₂| × ΔK*) and framing transfer L_ij](../media/03-triad-dissent-and-procedural-chairs/step-02.png)

#### Zoomed Verification Reading (2×): Spectral Leverage & LOO Keystone Quadrant Plate

![Spectral Leverage & LOO Keystone Quadrant Plate](../media/03-triad-dissent-and-procedural-chairs/zoom-02-leverage-quadrant-plate.png)

> Distinguishes Principled Holdouts and Keystone Stabilizers from Redundant Echoes alongside directed lexical lead-lag L_ij.

**How to Verify Your Reading:** Leverage plate displays unified-sign LOO `ΔK*` (`+` = Diversity Keystone) beside directed framing transfer arrows.

### Step 3: Contrast with FDA Aducanumab AdCom on triad: Procedural Chair (✧) vs. Substantive Contrarian (▲)

1. Return to **`01 · Corpus & Ingest`**, open `samples/fda_aducanumab_adcom.json` (`17` speakers, `335` verbatim turns), and switch to **`Lens Plate (27) → triad`**.
2. Compare how `procedural_score` separates neutral Acting DFO **Dr. LaToya Bonner** (`✧` Procedural Chair) from substantive `180°` clinical contrarians (`▲`).

**Full-Viewport Capture (`step-03.png`):**

![Step 3: Contrast with FDA Aducanumab AdCom on triad: Procedural Chair (✧) vs. Substantive Contrarian (▲)](../media/03-triad-dissent-and-procedural-chairs/step-03.png)

#### Zoomed Verification Reading (2×): FDA AdCom Triad — Procedural Chair Split via procedural_score

![FDA AdCom Triad — Procedural Chair Split via procedural_score](../media/03-triad-dissent-and-procedural-chairs/zoom-03-triad-fda-chair-split.png)

> Separates neutral Acting DFO Dr. LaToya Bonner (Procedural Chair ✧) from substantive clinical dissenters on 17-speaker panel.

**How to Verify Your Reading:** FDA AdCom Triad plate separates procedural facilitation (`✧`) from substantive opposition (`▲`) across all 17 clinical voting members and officials.

## Notes & Troubleshooting

- Never call the top `|λ₂|` mode loader a 'rogue': `λ₂` loadings measure bilateral tug-of-war along the slowest eigenmode, whereas local multi-cluster residuals + `MAD Z` + `procedural_score` isolate third-party dissenters.

---

[← 02 · 3D Journey, 2D Folio & Artifact Exports](02-3d-journey-and-2d-folio-surfaces.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#03-triad-dissent-and-procedural-chairs) | [04 · Conformal Certificates, Spectrum & Rigor →](04-conformal-certification-and-spectral-rigor.md)
