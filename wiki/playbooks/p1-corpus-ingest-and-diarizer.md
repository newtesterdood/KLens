# P1 · Browse Corpus, Filter Domains & Diarize Narratives

[← P0 · Launch Workbench, Configure & Run Demo](p0-launch-config-and-demo.md) · [Wiki Home](../Home.md) · [Interactive HTML Reader](../index.html#p1-corpus-ingest-and-diarizer) · [P2 · Explore 3D Journey, 2D Folio & All 27 Lenses →](p2-journey-folio-and-27-lenses.md)

**Stage:** Stage 1 · Corpus & Ingestion  
**Surface(s):** Web UI: 01 · Corpus & Ingest · Upload & 4-Track Diarizer  
**Goal:** Filter the 31-transcript Corpus Atlas across Legal, Political, Finance, Game, Negotiation, and Dialogue domains, upload custom JSON/JSONL/plain transcripts, and run the 4-track local diarizer (`klens ingest`) to separate setting, character, event, and narrator tracks.

## Walkthrough Video

<video src="../media/10-diarizer-and-live-websocket-stream/walkthrough.mp4" poster="../media/10-diarizer-and-live-websocket-stream/step-01.png" controls preload="metadata" width="100%"></video>

*Walkthrough 10 · 4-Track Narrative Diarizer & Live WebSocket Stream (1440×900 MP4)* · [Open MP4](../media/10-diarizer-and-live-websocket-stream/walkthrough.mp4)

---

## 1. Search by speaker/topic and filter by domain

1. In **`01 · Corpus & Ingest`**, click a domain pill (e.g., `Legal`, `Political`, `Negotiation`) or type a speaker/topic in the search box.
2. Use **Open 3D Journey** or **Open Folio** to inspect immediately, or click **Pin A** / **Pin B** to stage two runs for **`03 · Compare`**.

![1. Search by speaker/topic and filter by domain](../media/01-workbench-corpus-config-and-demo/step-01.png)

*Domain buttons (`All`, `Legal`, `Political`, `Finance`, `Game`, `Negotiation`, `Dialogue`) combined with full-text search over titles, speakers, and opening quotes.*

## 2. Paste or upload raw prose/script and run the 4-track diarizer

1. Expand **Upload Transcript or Diarize Raw Narrative** at the top of Panel `01`.
2. Choose a `.json`/`.jsonl`/`.txt`/`.md` file or paste raw narrative/script text, optionally expand **Diarizer Options** (`--backend rules|onnx|local-llm`, `--turns-per-round`, `--max-speakers`), and click **Diarize (ingest)**.

![2. Paste or upload raw prose/script and run the 4-track diarizer](../media/10-diarizer-and-live-websocket-stream/step-01.png)

*4-track diarizer (`POST /api/v1/ingest` · `rules` backend) parsing narrative prose + dialogue into structured KLens JSON with speaker count, turn count, and exact copyable `klens ingest` CLI.*

## 3. Download the diarized JSON or inspect inline

1. Click **Download JSON** to archive the diarized 4-track transcript, or click **Inspect 3D Journey** / **Analyze in Folio** to analyze immediately under your active Run Configuration.
2. *(CLI equivalent)* `klens ingest my_book.txt --backend rules --turns-per-round 12 -o my_book.json`.

![3. Download the diarized JSON or inspect inline](../media/02-3d-journey-and-2d-folio-surfaces/step-01.png)

*Any uploaded or diarized transcript opens directly in **3D Journey**, **2D Folio**, **Observatory**, or **Monograph**, or pins straight into **Run A / Run B**.*

---

## Verification & Sanity Check

> **Sanity & Falsification Check:** Verify `[Narrator]` prose stays isolated when `--narrator-mode context_only` (default) is active so descriptive exposition never fabricates a phantom speaker inside the Koopman manifold.

## Related Recorded Walkthrough Videos

- [01 · Corpus Atlas, CLI Config & 6-Agent Demo](../guides/01-workbench-corpus-config-and-demo.md)
- [10 · 4-Track Diarizer & Live WebSocket Stream](../guides/10-diarizer-and-live-websocket-stream.md)

---

[← P0 · Launch Workbench, Configure & Run Demo](p0-launch-config-and-demo.md) · [Wiki Home](../Home.md) · [Interactive HTML Reader](../index.html#p1-corpus-ingest-and-diarizer) · [P2 · Explore 3D Journey, 2D Folio & All 27 Lenses →](p2-journey-folio-and-27-lenses.md)
