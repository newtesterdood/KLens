# KLens Geometric Relationship Taxonomy

Beyond static embedding coordinates, KLens models multi-agent deliberations through **12 exact geometric relationships** spanning angles, convex hulls, velocity alignment, angular momentum, Grassmannian subspace rotations, and polytope topology.

- **Core Triad (`180° Contrarian`, `90° Orthogonal`, `Radial Outlier`, `Consensus`)**: Implemented in [`src/klens/spectral.py`](../src/klens/spectral.py) (`classify_geometric_triad`).
- **10 Extended Geometric Primitives**: Implemented in [`src/klens/geometry.py`](../src/klens/geometry.py) (`analyze_geometric_relationships`), computed live on every round in `LiveTranscriptStreamProcessor`, and surfaced via `--style geometry` ([`src/klens/vis_geometry.py`](../src/klens/vis_geometry.py)).

---

## Complete Geometric Primitive Reference

| # | Geometric Relationship | Everyday Speech Equivalent | Exact Mathematical Definition | Key Output Fields |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **Contrarian (`180°`)** | Direct opposition on the main debate axis | $\cos(\Delta_i, v_1) \le -0.60$ with above-baseline global disagreement ($\|\Delta_i\| \ge 0.85 \bar{d}$), where $v_1$ is the principal dispute singular vector. | `triad_role="Contrarian"`, `contrarian_detected` |
| **2** | **Substantive Orthogonal (`90°`)** | Arguing on a different dimension / talking past the main fight | Locally isolated from all multi-member clusters ($d_i^{\text{local}} > 1.5\tilde{d}$, MAD $Z \ge 1.5$), moving transverse to group centroid drift ($1 - |\cos(v_i, \Delta\bar{z})| \ge 0.45$), and not a Procedural Facilitator. | `extended_role="Substantive Orthogonal"` |
| **3** | **Procedural Facilitator** | Moderator / floor manager *(not a substantive dissenter)* | Low energy projection onto the top-$k$ substantive SVD subspace paired with short median utterances and procedural/interrogative floor-management cues. | `procedural_score`, `procedural_facilitators` |
| **4** | **Convex Bridge / Mediator** | Synthesizing common ground between opposing camps | Non-negative least-squares reconstruction $z_i \approx \sum_c w_c \mu_c$ ($w_c \ge 0$) over $\ge 2$ peer faction poles with low conic residual ($1 - \sin\theta^+$) and balanced interior weight distribution ($1 - \max \hat{w}_c$). | `bridge_score`, `bridge_residual`, `convex_bridge_detected` |
| **5** | **Wedge / Hyperplane Splitter** | Driving a wedge / dividing a previously unified room | Round-level channel bifurcation ($\Delta K^*(t) > 0$) where speaker $i$'s move vector $u_{i,t} = \Delta z_i(t) / \|\Delta z_i(t)\|$ splits peers cleanly onto opposite sides ($4 p_+ p_-$) and widens peer projection spread. | `wedge_score`, `wedge_splitter_detected`, `round_rotations[*].wedge_splitter` |
| **6** | **Agenda Reframer** | Changing the subject—and pulling the room with you | Large **Grassmannian principal angle** $\Theta_t = \arccos(\sigma_{\min}(Q_{t-1}^T Q_t)) \ge 12^\circ$ between consecutive debate subspaces, attributed to the speaker aligned with the newly entered orthogonal direction $P_\perp Q_t$. | `reframer_score`, `reframer_detected`, `max_frame_rotation_deg` |
| **7** | **Moving the Goalposts** | Shifting away whenever peers close the gap | Peers' approach velocity along the separation axis is positive ($\langle v_{\text{peers}}, \hat{u}_{\text{sep}} \rangle > 0$), while speaker $i$ simultaneously escapes along the same axis ($\langle v_i, \hat{u}_{\text{sep}} \rangle > 0$) without closing distance ($d_t \ge 0.90 d_{t-1}$). | `goalpost_score`, `moving_goalposts_detected` |
| **8** | **Overton Shadow** | Shifting in parallel with the group while staying one step apart | High velocity parallelism $\cos(v_i(t), v_{\text{group}}(t)) > 0.35$ paired with low coefficient of variation in radial offset $\|z_i(t) - \bar{z}(t)\|$ at non-trivial offset distance. | `shadow_score`, `velocity_parallelism` |
| **9** | **Vortex (Talking in Circles)** | Non-convergent looping around the same topic | Coherent normalized 2D angular momentum $| \text{mean}_t \frac{r_{i,x} v_{i,y} - r_{i,y} v_{i,x}}{\|r_i\|\|v_i\|} |$ in the dominant 2D SVD plane (cancels random jitter; spikes on sustained orbital circulation). | `vortex_score`, `vortex_circulation_index` |
| **10** | **Pendulum / Flip-Flopper** | Reversing oneself back and forth across rounds | True return-reversal correcting for the $-0.50$ unit-sphere sequential baseline: $\max(0, \frac{-\cos(v_t, v_{t-1}) - 0.5}{0.5}) \cdot (1 - \frac{\|z_t - z_{t-2}\|}{\|z_t - z_{t-1}\| + \|z_{t-1} - z_{t-2}\|})$. | `pendulum_score`, `velocity_autocorr` |
| **11** | **Broken Record vs. Umbrella** | Single-issue repetition vs. multi-dimensional synthesis | Speaker's internal multi-round effective rank (participation ratio of their own utterance Gram matrix): $\text{PR}_i = (\sum \gamma_k)^2 / \sum \gamma_k^2 \in [1, T_i]$, normalized to `breadth_ratio`. | `effective_rank`, `breadth_ratio`, `rank_style` |
| **12** | **Polytope Topology** | Collapsed Consensus vs. Bipolar Dipole vs. 3+ Corner Simplex Standoff | Global geometry of terminal faction centroids $\{\mu_1,\dots,\mu_K\}$ via $K^*$ and pairwise centroid angles $\theta_{ab} = \arccos(\cos(\mu_a - \bar{\mu}, \mu_b - \bar{\mu}))$. | `polytope_topology` (`label`, `faction_count`, `mean_pairwise_angle_deg`) |

---

## CLI & Python Usage

```bash
# Render the 4-panel Extended Geometric Relationships Atlas
klens plot samples/debate_bush_clinton_perot_1992.json \
  --style geometry \
  --output assets/vis/bush_1992_geometry.png

klens plot samples/scotus_trump_v_us_2024.json \
  --style geometry \
  --output assets/vis/scotus_trump_geometry.png
```

```python
from klens import (
    LiveTranscriptStreamProcessor,
    analyze_geometric_relationships,
    render_geometric_relationships_dashboard,
)

# Available automatically on processor.latest_metrics and processor.latest_geometry_audit
audit = processor.latest_geometry_audit
print(audit["polytope_topology"])
print(audit["extended_roles"])
print("Reframer:", audit["reframer_detected"], "| Bridge:", audit["convex_bridge_detected"])
print("Procedural Facilitators:", audit["procedural_facilitators"])

render_geometric_relationships_dashboard(processor, output_path="out/geometry_atlas.png")
```

### Showcase Examples

![Extended Geometric Relationships — 1992 Bush-Clinton-Perot Debate](../assets/vis/bush_1992_geometry.png)

![Extended Geometric Relationships — SCOTUS Trump v. United States (2024)](../assets/vis/scotus_trump_geometry.png)
