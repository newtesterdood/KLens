# P5 · Run Comparative A/B Diffs & Session Matrix

[← P4 · Simulate Counterfactual Steering & Export](p4-counterfactual-steering-and-exports.md) · [Wiki Home](../Home.md) · [Interactive HTML Reader](../index.html#p5-comparative-ab-and-session-matrix) · [P6 · Calibrate Backbones, Validate 14 Papers & Stream Live →](p6-calibrate-replicate-and-stream-live.md)

**Stage:** Stage 5 · Controlled Comparative Analysis  
**Surface(s):** Web UI: 03 · Compare (Delta KPIs · Aligned Overlay · Synced Visual Diff · Multi-Run Matrix)  
**Goal:** Execute controlled A/B comparisons in `03 · Compare` across Two Corpus Traces, Same Trace · Two Configs, or Pinned Session Runs; audit Delta KPIs (`ΔK*_delta`, `Δ|λ₂|`, `ΔT_cert`, `ΔT_CK`, `ΔRMS`, `ΔFCR`) with Epistemic Guards; scrub synced 27-lens visual diffs; and sort/export the Multi-Run Session Matrix.

## Walkthrough Video

<video src="../media/07-comparative-ab-and-multi-run-matrix/walkthrough.mp4" poster="../media/07-comparative-ab-and-multi-run-matrix/step-01.png" controls preload="metadata" width="100%"></video>

*Walkthrough 07 · Comparative A/B, Synced 27-Lens Diff & Multi-Run Matrix (1440×900 MP4)* · [Open MP4](../media/07-comparative-ab-and-multi-run-matrix/walkthrough.mp4)

---

## 1. Compare two deliberations with Delta KPIs & Aligned Trajectory Overlay

1. Open **`03 · Compare`**, keep **Two Corpus Traces (A vs. B)** selected, pick Run A and Run B (optionally excluding moderators via `--exclude-speakers`), and click **Run Comparative Analysis**.
2. Toggle **Aligned Trajectory Overlay** across `Spread D(t)`, `|λ₂(t)|`, and `K*(t)`, and inspect any automatic **Epistemic Guards**.

![1. Compare two deliberations with Delta KPIs & Aligned Trajectory Overlay](../media/07-comparative-ab-and-multi-run-matrix/step-01.png)

*Controlled A/B diff comparing *1992 Bush–Clinton–Perot* (Run A) vs. *1960 Kennedy–Nixon* (Run B) with 6 Delta KPI cards, Epistemic Guards, copyable `klens compare` CLI, and interactive `Spread D(t)` / `|λ₂(t)|` / `K*(t)` overlay SVG.*

## 2. Step through Synced 27-Lens Visual Diffs or Dual 3D Journey / Folio

1. In **Synced Visual Diff**, pick any of the 27 lenses (e.g., `triad`, `paths`, `conformal`, `integrity`), scrub or click **▶ Step** to advance both runs in lockstep, or switch to **Dual 3D Journey** / **Dual 2D Folio**.

![2. Step through Synced 27-Lens Visual Diffs or Dual 3D Journey / Folio](../media/07-comparative-ab-and-multi-run-matrix/step-02.png)

*Lockstep round scrubber advancing Run A and Run B `paths` SVG plates synchronously alongside the expanded **Why Directed Paths for Side-by-Side Diff?** justification drawer.*

## 3. Sweep two configs on one trace & sort the Multi-Run Session Matrix

1. Switch **Comparison Mode** to **Same Trace · Two Configs** to hold the transcript fixed while sweeping encoder, backbone, threshold mode, or NLI proposition.
2. Scroll to **Multi-Run Session Matrix**, click column headers (`|λ₂| ↕`, `K* ↕`, `FCR ↕`) to rank all session runs, and click **Export Matrix CSV**.

![3. Sweep two configs on one trace & sort the Multi-Run Session Matrix](../media/07-comparative-ab-and-multi-run-matrix/step-03.png)

***Same Trace · Two Configs** (`hybrid/minilm` vs. `tfidf`) plus the sortable **Multi-Run Session Matrix** comparing every analyzed run by `|λ₂|`, `T_cert`, `T_CK`, `K*`, `Spread`, and `FCR` with 1-click CSV export.*

---

## Verification & Sanity Check

> **Sanity & Falsification Check:** When comparing traces with different speaker counts (`N_A ≠ N_B`) or encoders, verify the **Epistemic Guards** banner fires and compare backbone-invariant centered `ΔK*_delta` and `K*/N_active` rather than raw uncentered `K*`.

## Related Recorded Walkthrough Videos

- [07 · Comparative A/B, Synced Diff & Session Matrix](../guides/07-comparative-ab-and-multi-run-matrix.md)
- [13 · Archival Monographs, Videos & Dual 3D/2D Compare](../guides/13-archival-monographs-and-dual-surface-compare.md)
- [06 · Counterfactual Steering (Z.npz) & Re-Run](../guides/06-counterfactual-steering-and-rerun.md)

---

[← P4 · Simulate Counterfactual Steering & Export](p4-counterfactual-steering-and-exports.md) · [Wiki Home](../Home.md) · [Interactive HTML Reader](../index.html#p5-comparative-ab-and-session-matrix) · [P6 · Calibrate Backbones, Validate 14 Papers & Stream Live →](p6-calibrate-replicate-and-stream-live.md)
