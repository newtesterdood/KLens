# P4 · Simulate Counterfactual Steering & Export

[← P3 · Audit Dissent, Conformal Bounds & Integrity](p3-dissent-conformal-and-integrity-audit.md) · [Wiki Home](../Home.md) · [Interactive HTML Reader](../index.html#p4-counterfactual-steering-and-exports) · [P5 · Run Comparative A/B Diffs & Session Matrix →](p5-comparative-ab-and-session-matrix.md)

**Stage:** Stage 4 · Counterfactuals & Publication Exports  
**Surface(s):** Web UI: 02 · Inspect & Playback (Counterfactual Simulator · Re-Run w/ Config · Exports ▾)  
**Goal:** Test how earlier or stronger mediation accelerates contraction using the live Counterfactual Steering Simulator (`POST /api/v1/analyses/{id}/shortcut`), clone any trace under updated config flags via **Re-Run w/ Config**, and export offline HTML, SVG/PNG/PDF plates, CSV, `.klens.json`, `.Z.npz`, and Walkthrough MP4.

## Walkthrough Video

<video src="../media/06-counterfactual-steering-and-rerun/walkthrough.mp4" poster="../media/06-counterfactual-steering-and-rerun/step-01.png" controls preload="metadata" width="100%"></video>

*Walkthrough 06 · Counterfactual Steering on Read-Only Z.npz & Config Re-Run (1440×900 MP4)* · [Open MP4](../media/06-counterfactual-steering-and-rerun/walkthrough.mp4)

---

## 1. Sweep blend strength α and onset round on read-only Z.npz

1. In **`02 · Inspect & Playback`**, expand **Counterfactual Steering Simulator (`--style shortcut`)**.
2. Drag **Blend Strength α** (`0.05–0.90`) and **Intervention Onset Round** (`R2..R_T`), then click **Simulate Steering**.
3. Read the exact telemetry pills (`Baseline |λ₂| → Steered |λ₂|'`, `T_cert → T'`, `Terminal Norm Δ`, and `Computed in XX ms (read-only Z.npz)`).

![1. Sweep blend strength α and onset round on read-only Z.npz](../media/06-counterfactual-steering-and-rerun/step-01.png)

*Live Counterfactual Steering (`α = 0.50`, onset `R2`) on `debate_bush_clinton_perot_1992.json` computed in milliseconds on read-only `.Z.npz`, overlaying observed (Sienna) vs. steered (Sage) disagreement norms.*

## 2. Clone & re-run under new flags with automatic A/B pinning

1. Open **Config** in the masthead, change `--encoder` (e.g., `hybrid` → `tfidf`) or `--threshold-mode` (`adaptive` → `fixed`), and click **Re-Run w/ Config**.
2. Confirm both runs appear in the **Session Run Tray** pinned as **A** and **B**, ready for 1-click **Compare A ↔ B**.

![2. Clone & re-run under new flags with automatic A/B pinning](../media/06-counterfactual-steering-and-rerun/step-02.png)

***Re-Run w/ Config** re-executes the active trace with updated encoder/threshold flags (`tfidf` + `fixed`) and automatically pins the prior run as **A** and the new run as **B** in the Session Run Tray.*

## 3. Export standalone HTML, SVG/PNG/PDF plates, bundles & MP4

1. Click **Exports ▾** in the `02 · Inspect` toolbar.
2. Select any plate style, theme, and density (`dossier` vs. `compact`) to download vector SVG, 300-DPI PNG, or PDF—or grab `.klens.json` + `.Z.npz` for offline archival reproduction.

![3. Export standalone HTML, SVG/PNG/PDF plates, bundles & MP4](../media/02-3d-journey-and-2d-folio-surfaces/step-03.png)

*The **Exports ▾** popover bundles zero-CDN HTML (Journey, Folio, Observatory), 27-style Archival plates (`SVG`, `PNG`, `PDF` in `folio`/`folio_dusk`/`paper`/`dark`), Conformal CSV, `.klens.json`, `.Z.npz`, and Walkthrough MP4.*

---

## Verification & Sanity Check

> **Sanity & Falsification Check:** Confirm Counterfactual Steering prints `(read-only Z.npz)` and never mutates the underlying session run metrics; treat `shortcut` strictly as a state-space sensitivity operator, not an online LLM prompt-injection simulator.

## Related Recorded Walkthrough Videos

- [06 · Counterfactual Steering (Z.npz) & Re-Run](../guides/06-counterfactual-steering-and-rerun.md)
- [02 · 3D Journey, 2D Folio & Artifact Exports](../guides/02-3d-journey-and-2d-folio-surfaces.md)
- [13 · Archival Monographs, Videos & Dual 3D/2D Compare](../guides/13-archival-monographs-and-dual-surface-compare.md)

---

[← P3 · Audit Dissent, Conformal Bounds & Integrity](p3-dissent-conformal-and-integrity-audit.md) · [Wiki Home](../Home.md) · [Interactive HTML Reader](../index.html#p4-counterfactual-steering-and-exports) · [P5 · Run Comparative A/B Diffs & Session Matrix →](p5-comparative-ab-and-session-matrix.md)
