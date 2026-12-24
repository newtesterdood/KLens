# 11 · 3D Playback, Basins, Flow & Manifold Lenses

[← 10 · 4-Track Diarizer & Live WebSocket Stream](10-diarizer-and-live-websocket-stream.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#11-dynamical-basins-flow-and-3d-manifold-lenses) | [12 · 2D Folio, Telemetry, Plate C3 & Plate C5 →](12-spectral-telemetry-congruence-and-provenance-lenses.md)

**Full Title:** Interactive 3D Journey Playback + Dynamical Basins, Alluvial Flow & 3D Manifold Lenses  
**Runtime / Dataset:** `hybrid/minilm · 3D Journey + Lens Plate (basins, flow, footprints, fields, envelopes, ribbons)`  
**Research Basis:** Boltzmann Potential Scaling · Koopman Basins (2608.05956) · Alluvial Flow, Footprints, Fields, Envelopes & Ribbons  
**Recorded Walkthrough Video:** [`walkthrough.mp4`](../media/11-dynamical-basins-flow-and-3d-manifold-lenses/walkthrough.mp4) (1.80 MB, `1440×900` H.264)

## Prerequisites

- KLens Workbench running (`klens ui`) with `hybrid/minilm · adaptive`.
- Bundled `samples/debate_bush_clinton_perot_1992_full.json` (`137` turns, `10` rounds).

## Walkthrough Video

<video src="../media/11-dynamical-basins-flow-and-3d-manifold-lenses/walkthrough.mp4" controls preload="metadata" width="100%"></video>

*Direct link:* [Open `walkthrough.mp4`](../media/11-dynamical-basins-flow-and-3d-manifold-lenses/walkthrough.mp4)

## Original Source Research & References

- **[Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis](https://arxiv.org/abs/2608.05956)** — Nuzhat Khan and Indrakshi Dey (2026) (`arXiv:2608.05956 [cs.MA]`) · Modules: `spectral.py, vis_spectrum.py, vis_basins.py`
- **[Multi-Agent, Multi-Scale Systems with the Koopman Operator](https://arxiv.org/abs/2506.15589)** — Craig Bakker (2025) (`arXiv:2506.15589 [math.DS]`) · Modules: `spectral.py, stream.py`
- **[The Sound of Silence in Social Networks](https://arxiv.org/abs/2410.19685)** — Jesús Aranda, Juan Francisco Díaz, David Gaona, and Frank Valencia (2024) (`arXiv:2410.19685`) · Modules: `state.py, calibration/placebos.py`
- **Foundational Lineage · Koopman Operator & EDMD/RFF** — Koopman (1931), PNAS 17(5):315–318; Mezić (2005), Nonlinear Dynamics 41:309–325; Rowley, Mezić, Bagheri, Schlatter & Henningson (2009), J. Fluid Mech. 641:115–127 et al. (`8 classical works`) · Modules: `spectral.py, vis_spectrum.py, vis_basins.py`
- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)

## What This Study Tests (Plain-English Intuition)

Walkthroughs 02–09 focused on certification, dissent, integrity, and calibration; this walkthrough completes the dynamical and 3D-manifold lens family in motion. You animate **3D Journey** playback live while toggling Boltzmann `log` vs. `linear` potential relief, then inspect the **Koopman Phase-Portrait & Basin Streamlines (`basins`)**, **Alluvial Faction-Flow (`flow`)**, **Positional Footprints (`footprints`)**, **3D Concept Fields (`fields`)**, **Positional Envelopes (`envelopes`)**, and **Stacked-Strata Vertical Ribbons (`ribbons`)**.

## Why the Math Works (Mechanism & Formula Breakdown)

- **Live Boltzmann Scaling (`V(x,z;t) = -ln(1 + α·ρ/ρ_max) / ln(1 + α)`):** Switches cleanly between logarithmic free-energy relief (revealing secondary pockets beside deep majority basins), linear relative density, and cross-trace absolute density.
- **Koopman Vector Field & Attractor Basins (`basins.js`, `vis_basins.py`):** Projects the learned EDMD Koopman pushforward `K` onto the `(PC1, PC2)` plane to draw velocity streamlines, convergence sinks, and separatrix boundaries directly beside observed trajectories.
- **Hungarian Alluvial Tracking & Exact-`d` Overlaps (`flow`, `fields`, `envelopes`, `ribbons`):** Matches faction clusters across consecutive rounds via Hungarian assignment while `fields` Panel D cross-checks exact full-dimensional cosines against 2D planar overlap.

## How to Read the Visual Evidence

- **3D Journey Playback & Scale Panel (Step 1):** Watch the live equation inside `#journey-scale-panel` update as you toggle `Linear` vs. `Log`, and verify smooth causal round stepping via `▶ Play`.
- **Basins Phase-Portrait (Step 2):** Converging streamlines spiral toward consensus wells; bifurcated saddles show competing ideological attractors.
- **Alluvial Flow & Manifold Suite (Step 3):** Follow ribbon widths and speaker crossings in `flow`, small-multiple individual paths in `footprints`, and 3D depth separation in `fields`, `envelopes`, and `ribbons`.

## What Would Falsify This Result

> If switching `Log → Linear` leaves the potential equation unchanged, if `basins` fails to render streamlines on a multi-round trace, or if any lens in `basins/flow/footprints/fields/envelopes/ribbons` throws a JS/SVG render error, the manifold lens contract is broken.

## Verified Readings Summary

| Metric | Measured Value |
|---|---|
| `transcript` | `samples/debate_bush_clinton_perot_1992_full.json` |
| `scale_control` | `Scale: Log` |
| `lenses_recorded` | `basins, flow, footprints, fields, envelopes, ribbons` |
| `lambda_2` | `0.9573` |
| `k_star` | `3.8361` |

## Step-by-Step Manual Reproduction

### Step 1: Animate 3D Journey playback and inspect Boltzmann vs. Linear potential well scaling live

1. Open `samples/debate_bush_clinton_perot_1992_full.json` in **`3D Journey`** inside `02 · Inspect & Playback`.
2. Open the **`Scale: Log`** popover inside the 3D Journey toolbar, toggle **`Linear`** vs. **`Log`** to compare potential depth equations live, and click **`▶ Play`** to animate causal deliberation playback across rounds.

**Full-Viewport Capture (`step-01.png`):**

![Step 1: Animate 3D Journey playback and inspect Boltzmann vs. Linear potential well scaling live](../media/11-dynamical-basins-flow-and-3d-manifold-lenses/step-01.png)

#### Zoomed Verification Reading (2×): Interactive 3D Journey — Live Playback & Boltzmann Scaling Panel

![Interactive 3D Journey — Live Playback & Boltzmann Scaling Panel](../media/11-dynamical-basins-flow-and-3d-manifold-lenses/zoom-01-journey-scale-playback.png)

> Scale: Log active with causal playback stepping across 10 rounds of the 1992 Bush–Clinton–Perot debate.

**How to Verify Your Reading:** The Scale popover updates the live potential formula between Boltzmann `Log` and `Linear`, and **`▶ Play`** animates all 7 voices smoothly across rounds.

### Step 2: Inspect Koopman Phase-Portrait & Basin Streamlines (basins) and Alluvial Faction Flow (flow)

1. Switch `02 · Inspect & Playback` to **`Lens Plate (27)`** and select **`basins`**.
2. Inspect the Koopman phase-portrait vector streamlines, radial velocity curve `v_rad(r)`, and causal 1-step predicted vs. actual speaker displacement audit.

**Full-Viewport Capture (`step-02.png`):**

![Step 2: Inspect Koopman Phase-Portrait & Basin Streamlines (basins) and Alluvial Faction Flow (flow)](../media/11-dynamical-basins-flow-and-3d-manifold-lenses/step-02.png)

#### Zoomed Verification Reading (2×): Koopman Dynamical Phase-Portrait & Basin Streamlines (basins)

![Koopman Dynamical Phase-Portrait & Basin Streamlines (basins)](../media/11-dynamical-basins-flow-and-3d-manifold-lenses/zoom-02-basins-phase-portrait.png)

> Vector streamlines, attractor basins, and saddle boundaries learned from the EDMD Koopman operator.

**How to Verify Your Reading:** `basins` renders converging vector streamlines, contractive area percentage, and causal 1-step displacement bars with zero JS/SVG errors.

### Step 3: Cycle through Alluvial Faction-Flow (flow), Footprints, 3D Concept Fields, Envelopes & Ribbons

1. Cycle through **`flow`**, **`footprints`**, **`fields`**, **`envelopes`**, and **`ribbons`** to inspect Hungarian-matched alluvial faction streams, small-multiple speaker paths, and 3D concept field depth separation.

**Full-Viewport Capture (`step-03.png`):**

![Step 3: Cycle through Alluvial Faction-Flow (flow), Footprints, 3D Concept Fields, Envelopes & Ribbons](../media/11-dynamical-basins-flow-and-3d-manifold-lenses/step-03.png)

#### Zoomed Verification Reading (2×): Alluvial Faction-Flow & Wedge Terms (flow)

![Alluvial Faction-Flow & Wedge Terms (flow)](../media/11-dynamical-basins-flow-and-3d-manifold-lenses/zoom-03-flow-alluvial-plate.png)

> Tracks Hungarian-matched coalition streams, speaker migrations across rounds, and distinguishing wedge vocabulary.

**How to Verify Your Reading:** `flow`, `footprints`, `fields`, `envelopes`, and `ribbons` all render cleanly inline inside `Lens Plate (27)` (see Guide 14 for all 27 full-resolution plates).

## Notes & Troubleshooting

- Inspect `fields` Panel D whenever two speakers appear close in 2D `(PC1, PC2)` shadow to verify their exact full-dimensional cosine separation.

---

[← 10 · 4-Track Diarizer & Live WebSocket Stream](10-diarizer-and-live-websocket-stream.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#11-dynamical-basins-flow-and-3d-manifold-lenses) | [12 · 2D Folio, Telemetry, Plate C3 & Plate C5 →](12-spectral-telemetry-congruence-and-provenance-lenses.md)
