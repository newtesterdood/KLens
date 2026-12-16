# KLens Geometric Relationship Taxonomy

Beyond static embedding coordinates, KLens models multi-agent deliberations through a **two-layer geometric stack**:

- **Layer 1 — Static Position Triad (`180° Contrarian`, `90° Orthogonal`, `Radial Outlier`, `Consensus`)**: Implemented in [`src/klens/spectral.py`](../src/klens/spectral.py) (`classify_geometric_triad`), supporting `threshold_mode="adaptive"` (default: MAD-calibrated Contrarian cosine floor clamped to `[-0.60, -0.35]`) and `threshold_mode="fixed"` (`-0.60` static cutoff for exact replication).
- **Layer 2 — Unified Motion, Interiority & Room-Topology Descriptors (15 Primitives)**: Implemented in [`src/klens/geometry.py`](../src/klens/geometry.py) (`analyze_geometric_relationships`), exposing **non-mutually-exclusive `layer2_tags`**, **continuous scores**, **within-trace `score_percentiles` / `mad_z_scores` / round-shuffled `null_z_scores`**, and **per-round series** (`per_round`) for every speaker, plus room-level topology (`polytope_topology`, `shear`, `limit_cycle`). All 15 primitives gate on observed `spoken_mask` transitions to prevent silent-speaker carry-forward contamination. Surfaced live on every round in `LiveTranscriptStreamProcessor` and rendered via `--style geometry` ([`src/klens/vis_geometry.py`](../src/klens/vis_geometry.py)).
- **Self-Calibrating vs. Fixed Thresholds (`--threshold-mode adaptive|fixed`)**: Every deliberation shifts the underlying null geometry (encoder dimension $d$, group size $N$, horizon $T$, spherical curvature). `adaptive` (default) combines **within-trace round-shuffled null $Z$-scores** ($B=40$ permutations) for temporal/motion descriptors with **top-decile / MAD $Z$ + empirical floor** for structural descriptors (`Anchor`, `Convex Bridge`, `Satellite`, `Procedural Facilitator`). Pass `--threshold-mode fixed` (or `threshold_mode="fixed"`) to retain static cutoffs for exact replication.
- **Lexical vs. Semantic Geometry & Proposition Framing**: `--encoder tfidf` / `tfidf-300` runs fast **lexical geometry** (only `procedural_score`, `anchor_score`, and `effective_rank` survive crossing from TF-IDF to semantic space); use `--encoder dense` or `--encoder hybrid` for full semantic Layer 2 geometry (`12/13` active descriptors pass cross-encoder consistency). Choosing an explicit `--proposition` chooses an asymmetric NLI frame (7/13 descriptors move under contested rewording); omitting `--proposition` uses symmetric Round-1 opposing anchors as the neutral default.
- **Terminology separation**: Counterfactual spectral leverage in [`src/klens/vis_leverage.py`](../src/klens/vis_leverage.py) uses **`Keystone Stabilizer`** (leave-one-out $\Delta|\lambda_2| < 0$), keeping **`Convex Bridge`** strictly reserved for positional hull interiority in `geometry.py`.
- **Empirical Calibration & Proposition-Sensitivity Audit**: See [`docs/GEOMETRY_CONSISTENCY_AUDIT.md`](GEOMETRY_CONSISTENCY_AUDIT.md) for the full 5-trace cross-encoder, proposition-rewording, carry-forward, and `adaptive` vs. `fixed` calibration report.

---

## Complete Geometric Primitive Reference

### Layer 1: Static Position Triad (`src/klens/spectral.py`)

| # | Geometric Relationship | Everyday Speech Equivalent | Exact Mathematical Definition | Key Output Fields |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **Contrarian (`180°`)** | Direct opposition on the main debate axis | $\cos(\Delta_i, v_1) \le -0.60$ with above-baseline global disagreement ($\|\Delta_i\| \ge 0.85 \bar{d}$), where $v_1$ is the principal dispute singular vector. | `triad_role="Contrarian"`, `contrarian_detected` |
| **2** | **Substantive Orthogonal (`90°`)** | Arguing on a different dimension / talking past the main fight | Locally isolated from all multi-member clusters ($d_i^{\text{local}} > 1.5\tilde{d}$, MAD $Z \ge 1.5$), moving transverse to group centroid drift ($1 - |\cos(v_i, \Delta\bar{z})| \ge 0.45$), and not a Procedural Facilitator. | `extended_role="Substantive Orthogonal"` |

### Layer 2: Speaker Motion, Relational & Room Primitives (`src/klens/geometry.py`)

| # | Geometric Relationship | Everyday Speech Equivalent | Exact Mathematical Definition | Key Output Fields |
| :---: | :--- | :--- | :--- | :--- |
| **3** | **Procedural Facilitator** | Moderator / floor manager *(not a substantive dissenter)* | Low energy projection onto the top-$k$ substantive SVD subspace paired with short median utterances and procedural/interrogative floor-management cues. | `procedural_score`, `procedural_facilitators` |
| **4** | **Converger / Diverger** *(Radial Velocity)* | Moving toward or pulling away from the room consensus | 3-round moving-average smoothed signed radial derivative $v_r(t) = \Delta \|z_i(t) - \bar{z}(t)\|$ normalized by mean room disagreement, paired with directional persistence (`radial_converge_frac`, `radial_diverge_frac`). | `radial_velocity`, `per_round.radial_velocity`, `Converger` / `Diverger` tags |
| **5** | **Path-Length Anchor** | Standing firm while the room shifts around you | Cumulative centroid path length relative to active spoken speaker path length (normalized across observed `spoken_mask` transitions; requires $\ge \lceil 0.5 T \rceil$ spoken rounds so silent carry-forward speakers score `0.0`). | `anchor_score`, `anchor_index`, `anchor_detected` |
| **6** | **Stepwise Orbiter & Spiral (In/Out)** | Circling at constant radius, or orbiting while converging/diverging | Step-length-weighted tangential share $\sum \|v_{\perp}\| / \sum \|v\|$; derived `spiral_score = orbiter_score * radial_velocity`. Display `Orbiter` tag gates on sustained circulation (`orbiter_score >= 0.80`, `|radial_velocity| <= 0.12`, `vortex_score >= 0.35`) to avoid high-$d$ unit-sphere saturation. | `orbiter_score`, `orbit_rate`, `spiral_score`, `per_round.tangential_share`, `Orbiter` / `Spiral In` / `Spiral Out` tags |
| **7** | **Satellite** | Staying inside one faction while drifting toward its periphery | High faction persistence ($\ge 0.70$ in modal cluster from `compute_multi_cluster_residuals`) combined with positive normalized OLS slope of `local_residuals` over rounds. | `satellite_score`, `satellite_slope`, `faction_persistence`, `satellite_detected` |
| **8** | **Convex Bridge / Mediator** | Synthesizing common ground between $\ge 2$ multi-member camps | Non-negative least-squares reconstruction $z_i \approx \sum_c w_c \mu_c$ ($w_c \ge 0$) over adaptive multi-cluster poles with low conic residual ($1 - r$) and balanced interior weights, reinforced by 2-faction `migration_oscillation`. Returns `bridge_status="not_applicable"` below two multi-member factions. | `bridge_score`, `bridge_applicable`, `bridge_status`, `migration_oscillation`, `convex_bridge_detected` |
| **9** | **Wedge / Hyperplane Splitter** | Driving a wedge / dividing a previously unified room | Round-level channel bifurcation ($\Delta K^*(t) > 0$) where speaker $i$'s move vector $u_{i,t} = \Delta z_i(t) / \|\Delta z_i(t)\|$ splits peers cleanly onto opposite sides ($4 p_+ p_-$) and widens peer projection spread. | `wedge_score`, `wedge_splitter_detected`, `round_rotations[*].wedge_splitter` |
| **10** | **Agenda Reframer** | Changing the subject—and pulling the room with you | Large **Grassmannian principal angle** $\Theta_t = \arccos(\sigma_{\min}(Q_{t-1}^T Q_t)) \ge 12^\circ$ between consecutive debate subspaces, attributed to the speaker aligned with the newly entered orthogonal direction $P_\perp Q_t$. | `reframer_score`, `reframer_detected`, `max_frame_rotation_deg`, `per_round.reframer_alignment` |
| **11** | **Moving the Goalposts** | Shifting away whenever peers close the gap | Peers' approach velocity along the separation axis is positive ($\langle v_{\text{peers}}, \hat{u}_{\text{sep}} \rangle > 0$), while speaker $i$ simultaneously escapes along the same axis ($\langle v_i, \hat{u}_{\text{sep}} \rangle > 0$) without closing distance ($d_t \ge 0.90 d_{t-1}$). | `goalpost_score`, `moving_goalposts_detected`, `per_round.goalpost_event` |
| **12** | **Overton Shadow** | Shifting in parallel with the group while staying one step apart | High velocity parallelism $\cos(v_i(t), v_{\text{group}}(t)) > 0.35$ paired with low coefficient of variation in radial offset $\|z_i(t) - \bar{z}(t)\|$ at non-trivial offset distance. | `shadow_score`, `velocity_parallelism`, `per_round.velocity_parallelism` |
| **13** | **Vortex (Talking in Circles)** | Non-convergent looping around the same topic | Coherent normalized 2D angular momentum $| \text{mean}_t \frac{r_{i,x} v_{i,y} - r_{i,y} v_{i,x}}{\|r_i\|\|v_i\|} |$ in the dominant 2D SVD plane (cancels random jitter; spikes on sustained orbital circulation). | `vortex_score`, `vortex_circulation_index` |
| **14** | **Pendulum / Flip-Flopper** | Reversing oneself back and forth across rounds | True return-reversal correcting for the $-0.50$ unit-sphere sequential baseline: $\max(0, \frac{-\cos(v_t, v_{t-1}) - 0.5}{0.5}) \cdot (1 - \frac{\|z_t - z_{t-2}\|}{\|z_t - z_{t-1}\| + \|z_{t-1} - z_{t-2}\|})$. | `pendulum_score`, `velocity_autocorr` |
| **15** | **Broken Record vs. Umbrella** | Single-issue repetition vs. multi-dimensional synthesis | Speaker's internal multi-round effective rank (participation ratio of their own utterance Gram matrix): $\text{PR}_i = (\sum \gamma_k)^2 / \sum \gamma_k^2 \in [1, T_i]$, normalized to `breadth_ratio`. | `effective_rank`, `breadth_ratio`, `rank_style` |
| **16** | **Room Polytope, Shear & Limit Cycle** | Consensus vs. Dipole vs. Simplex; Locked-in Faction Shear; Periodic Koopman Cycle | Global faction geometry via $K^*$ and pairwise centroid angles; **Shear** (`migration_count == 0` with tight within-faction coherence); **Limit Cycle** (complex conjugate Koopman eigenvalue pair near $|\lambda| \in [0.85, 1.15]$ with period $2\pi / |\arg(\lambda)|$). | `polytope_topology`, `shear`, `limit_cycle` |

---

## CLI & Python Usage

```bash
# Render the 4-panel Extended Geometric Relationships Atlas (default self-calibrating adaptive mode)
klens plot samples/debate_bush_clinton_perot_1992.json \
  --style geometry \
  --output assets/vis/bush_1992_geometry.png

# Semantic geometry with neutral auto-anchors (--encoder hybrid) or legacy fixed replication thresholds
klens plot samples/scotus_trump_v_us_2024.json \
  --style geometry \
  --encoder hybrid \
  --threshold-mode adaptive \
  --output assets/vis/scotus_trump_geometry.png

klens plot samples/scotus_trump_v_us_2024.json \
  --style geometry \
  --threshold-mode fixed \
  --output out/scotus_trump_geometry_fixed.png
```

```python
from klens import (
    LiveTranscriptStreamProcessor,
    analyze_geometric_relationships,
    render_geometric_relationships_dashboard,
)

# Available automatically on processor.latest_metrics and processor.latest_geometry_audit
audit = processor.latest_geometry_audit
print("Threshold mode:", audit["threshold_mode"], audit["calibration_summary"])
print(audit["polytope_topology"])
print(audit["shear"], audit["limit_cycle"])
print(audit["layer2_tags"])  # Non-mutually-exclusive multi-label tags per speaker
# Inspect raw score + within-trace percentile + round-shuffled null Z-score
for p in audit["speaker_profiles"][:3]:
    print(p["speaker"], p["anchor_score"], p["score_percentiles"]["anchor_score"], p["null_z_scores"])

render_geometric_relationships_dashboard(processor, output_path="out/geometry_atlas.png")
```

### Showcase Examples

![Extended Geometric Relationships — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_geometry.png)

![Extended Geometric Relationships — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_geometry.png)
