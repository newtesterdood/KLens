# P6 · Calibrate Backbones, Validate 14 Papers & Stream Live

[← P5 · Run Comparative A/B Diffs & Session Matrix](p5-comparative-ab-and-session-matrix.md) · [Wiki Home](../Home.md) · [Interactive HTML Reader](../index.html#p6-calibrate-replicate-and-stream-live) · [01 · Corpus Atlas, CLI Config & 6-Agent Demo →](../guides/01-workbench-corpus-config-and-demo.md)

**Stage:** Stage 6 · Calibration, Author Validation & Real-Time Streaming  
**Surface(s):** Web UI: 04 · Calibrate · 05 · Replicate & Lineage · 06 · Live Stream  
**Goal:** Audit cross-backbone stability (`minilm` vs. `bge-base`, `fp32`) with inline Plate C4 and Epistemic Bedrock plates (`C1–C5`), validate SHA-256 **Author Validation Receipts** across all 14 primary papers (`05 · Replicate & Lineage`), and stream live turns at `<60 ms` over WebSocket (`06 · Live Stream`) with proactive DISSENT intervention cards.

## Walkthrough Video

<video src="../media/09-14-paper-replications-and-monographs/walkthrough.mp4" poster="../media/09-14-paper-replications-and-monographs/step-02.png" controls preload="metadata" width="100%"></video>

*Walkthrough 09 · 14-Paper Author Validation Receipts & Plate R1 Ledger (1440×900 MP4)* · [Open MP4](../media/09-14-paper-replications-and-monographs/walkthrough.mp4)

---

## 1. Run Multi-Backbone Calibration and inspect inline Plate C4 & Bedrock C1–C2

1. Open **`04 · Calibrate`**, check 2+ backbones (e.g., `minilm` and `bge-base`), select `fp32` in **Advanced Calibration Options** for strict batch-size invariance, and click **Run Calibration & Render C4 Plate**.
2. Download the JSON report and C4 SVG, and cross-check **`applicability` (C1)** and **`placebos` (C2)** in `02 · Inspect → Lens Plate (27)`.

![1. Run Multi-Backbone Calibration and inspect inline Plate C4 & Bedrock C1–C2](../media/08-calibration-and-epistemic-bedrock/step-01.png)

*Live `minilm` + `bge-base` calibration across `samples` rendering cross-backbone agreement tables, Tier-1 pass counts, and inline **Plate C4 · Encoder Trade-Offs & Calibration Diagnostics**.*

## 2. Validate single-paper receipts and execute Replicate All (14)

1. Open **`05 · Replicate & Lineage`**, click **Validate Receipt** on any paper card (e.g., `2610.28285`) to audit its Observed-vs.-Expected checks and cryptographic `dataset_sha256`.
2. Click **Replicate All (14)** to run the complete 14-paper suite (`14/14 passed`), download `klens_replication_manifest.json`, and jump straight to **Plate R1 (`replication_evidence`)** or the **Origin Monograph**.

![2. Validate single-paper receipts and execute Replicate All (14)](../media/09-14-paper-replications-and-monographs/step-01.png)

*Expanded **Author Validation Receipt** on Dey & Marchetti (`2610.28285`) displaying `PASS`, SHA-256 dataset hash, Observed-vs.-Expected checks, live Epistemic Guards, Instrumented Metrics, and 1-click **Inspect Plate** / **Evidence Ledger Plate** jumps.*

## 3. Connect live WebSocket streaming and verify proactive DISSENT cards

1. Open **`06 · Live Stream`**, click **Start & Connect WS Stream**, and push turns across `setting_anchor`, `character`, and `event_shock` tracks while observing `<60 ms` latency pills.
2. Push 2–3 echoing low-novelty turns to verify live firing of the **DISSENT Evidence Saturation Detected (`2612.03780`)** intervention card.

![3. Connect live WebSocket streaming and verify proactive DISSENT cards](../media/10-diarizer-and-live-websocket-stream/step-03.png)

***`06 · Live Stream`** pushing real-time `StreamDelta` frames over RFC-6455 WebSocket at `<60 ms`, advancing warm-up phases (`genesis → ignition`), and firing proactive **DISSENT Evidence Saturation (`2612.03780`)** cards when turns echo without novelty.*

---

## Verification & Sanity Check

> **Sanity & Falsification Check:** Verify `14/14` passing receipts in `05 · Replicate & Lineage` with matching SHA-256 dataset hashes, confirm `C1` conservation (`computed_active + not_applicable + sparse_zero == M`), and verify live WebSocket latency stays `<60 ms` while firing DISSENT cards only after rolling novelty drops.

## Related Recorded Walkthrough Videos

- [08 · Multi-Backbone Calibration & Epistemic Bedrock](../guides/08-calibration-and-epistemic-bedrock.md)
- [09 · 14-Paper Author Receipts & Plate R1 Ledger](../guides/09-14-paper-replications-and-monographs.md)
- [10 · 4-Track Diarizer & Live WebSocket Stream](../guides/10-diarizer-and-live-websocket-stream.md)
- [13 · Archival Monographs, Videos & Dual 3D/2D Compare](../guides/13-archival-monographs-and-dual-surface-compare.md)

---

[← P5 · Run Comparative A/B Diffs & Session Matrix](p5-comparative-ab-and-session-matrix.md) · [Wiki Home](../Home.md) · [Interactive HTML Reader](../index.html#p6-calibrate-replicate-and-stream-live) · [01 · Corpus Atlas, CLI Config & 6-Agent Demo →](../guides/01-workbench-corpus-config-and-demo.md)
