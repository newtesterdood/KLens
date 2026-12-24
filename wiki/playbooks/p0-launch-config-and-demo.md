# P0 · Launch Workbench, Configure & Run Demo

[← Wiki Home](../Home.md) · [Wiki Home](../Home.md) · [Interactive HTML Reader](../index.html#p0-launch-config-and-demo) · [P1 · Browse Corpus, Filter Domains & Diarize Narratives →](p1-corpus-ingest-and-diarizer.md)

**Stage:** Stage 0 · Preflight & Quickstart  
**Surface(s):** Web UI: Masthead · CLI-First Run Configuration · 02 Inspect & Playback  
**Goal:** Boot the zero-CDN KLens Research Workbench (`klens ui`), verify live `<60ms` server status, configure encoder/backbone/threshold/theme with 1:1 CLI parity, run the instant 6-agent `▶ Run Demo`, and toggle Dusk Folio with the Instrumentation Justification drawer.

## Walkthrough Video

<video src="../media/01-workbench-corpus-config-and-demo/walkthrough.mp4" poster="../media/01-workbench-corpus-config-and-demo/step-03.png" controls preload="metadata" width="100%"></video>

*Walkthrough 01 · Workbench Launch, CLI Config & 6-Agent Demo (1440×900 MP4)* · [Open MP4](../media/01-workbench-corpus-config-and-demo/walkthrough.mp4)

---

## 1. Filter the Act 0 Corpus Atlas and inspect shared CLI-First Configuration

1. Launch `klens ui` (default `http://127.0.0.1:8765`) and verify the green **`Live · <60ms StreamDelta`** masthead pill.
2. In the **CLI-First Run Configuration** bar, pick `--encoder` (`hybrid` default = ONNX MiniLM + DeBERTa-v3-xsmall NLI), `--backbone` (`minilm`..`pm-minilm`), `--threshold-mode` (`adaptive` default), and `--ui-theme` (`daylight` / `dusk`).
3. Expand **Advanced Analysis, Certification & Cast Flags** whenever you need `--calibration-dir` (Split CP), `--precision fp32`, `--hierarchical`, `--max-speakers`, or an explicit `--proposition`, and click **Copy CLI** to grab the exact command.

![1. Filter the Act 0 Corpus Atlas and inspect shared CLI-First Configuration](../media/01-workbench-corpus-config-and-demo/step-01.png)

*Act 0 Corpus Atlas filtered to `Political` + `1992` with **Advanced Analysis, Certification & Cast Flags** expanded and the live `klens ui ...` CLI preview synchronized underneath.*

## 2. Click ▶ Run Demo for an instant 6-agent sanity check

1. Click **▶ Run Demo** in the top-right masthead.
2. Confirm KLens switches cleanly to **`02 · Inspect & Playback`** with the 3D Journey potential wells rendered inline and the **Session Run Tray** visible above the stage.

![2. Click ▶ Run Demo for an instant 6-agent sanity check](../media/01-workbench-corpus-config-and-demo/step-02.png)

*Clicking **▶ Run Demo** runs the 6-agent AI safety consensus debate, opens **3D Journey** inline, and pins a live telemetry chip (`|λ₂|`, `K*`, `A`, `B`) into the persistent **Session Run Tray**.*

## 3. Toggle Dusk Folio and read the Instrumentation & Visual Justification drawer

1. Click **☾ Dusk** in the masthead to verify synchronized Archival Cotton Daylight ↔ Dusk Folio theming across both the Workbench shell and embedded stage.
2. Expand **Instrumentation & Visual Justification** above the stage to audit *why* this view exists and click any paper chip to jump straight to **`05 · Replicate & Lineage`**.

![3. Toggle Dusk Folio and read the Instrumentation & Visual Justification drawer](../media/01-workbench-corpus-config-and-demo/step-03.png)

*Dusk Folio theme active with **Instrumentation & Visual Justification · 3D Journey Map** expanded, exposing the mathematical invariant, visual channels, known blind spots, author validation check, and instrumented paper jump chips.*

---

## Verification & Sanity Check

> **Sanity & Falsification Check:** Verify `GET /api/v1/health` returns `status: "ok"`, `styles_count: 27`, `papers_count: 14`, and that clicking **▶ Run Demo** produces zero browser console/API errors and finite `|λ₂|` and `K*` in the Session Run Tray.

## Related Recorded Walkthrough Videos

- [01 · Corpus Atlas, CLI Config & 6-Agent Demo](../guides/01-workbench-corpus-config-and-demo.md)
- [14 · Complete 27-Lens Visual Atlas](../guides/14-complete-27-lens-visual-atlas.md)
- [15 · Automated CLI, Batch Benchmarks & Verification](../guides/15-automated-cli-benchmarks-and-verification.md)

---

[← Wiki Home](../Home.md) · [Wiki Home](../Home.md) · [Interactive HTML Reader](../index.html#p0-launch-config-and-demo) · [P1 · Browse Corpus, Filter Domains & Diarize Narratives →](p1-corpus-ingest-and-diarizer.md)
