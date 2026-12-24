# 10 · 4-Track Diarizer & Live WebSocket Stream

[← 09 · 14-Paper Author Receipts & Plate R1 Ledger](09-14-paper-replications-and-monographs.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#10-diarizer-and-live-websocket-stream) | [11 · 3D Playback, Basins, Flow & Manifold Lenses →](11-dynamical-basins-flow-and-3d-manifold-lenses.md)

**Full Title:** 4-Track Narrative Diarizer (klens ingest) & Live <60ms WebSocket StreamDelta Console  
**Runtime / Dataset:** `POST /api/v1/ingest + WS /api/v1/streams/{id}`  
**Research Basis:** 4-Track Book Diarizer (klens ingest) · Strictly Causal <60ms StreamDelta Core · Proactive DISSENT Cards (2612.03780)  
**Recorded Walkthrough Video:** [`walkthrough.mp4`](../media/10-diarizer-and-live-websocket-stream/walkthrough.mp4) (603 KB, `1440×900` H.264)

## Prerequisites

- KLens Workbench running (`klens ui` / `klens serve`) with RFC-6455 WebSocket enabled.

## Walkthrough Video

<video src="../media/10-diarizer-and-live-websocket-stream/walkthrough.mp4" controls preload="metadata" width="100%"></video>

*Direct link:* [Open `walkthrough.mp4`](../media/10-diarizer-and-live-websocket-stream/walkthrough.mp4)

## Original Source Research & References

- **[DISSENT: Breaking False Consensus in Multi-Agent Debate via Evidence-Grounded Adaptive Control](https://arxiv.org/abs/2612.03780)** — Chuyi Kong, Wenya Xie, Yiming Wu, Wei Gao, and Jing Ma (2026) (`arXiv:2612.03780`) · Modules: `evidence.py, vis_integrity.py, alerts.py`
- **[Emergence of Biased Consensus in Multi-Agent LLM Debates](https://arxiv.org/abs/2608.02827)** — Maya Okawa (2026) (`ICML 2026 / arXiv:2608.02827 [cs.MA]`) · Modules: `evidence.py, vis_spectrum.py, geometry.py`
- **[The Sound of Silence in Social Networks](https://arxiv.org/abs/2410.19685)** — Jesús Aranda, Juan Francisco Díaz, David Gaona, and Frank Valencia (2024) (`arXiv:2410.19685`) · Modules: `state.py, calibration/placebos.py`
- **Foundational Lineage · Koopman Operator & EDMD/RFF** — Koopman (1931), PNAS 17(5):315–318; Mezić (2005), Nonlinear Dynamics 41:309–325; Rowley, Mezić, Bagheri, Schlatter & Henningson (2009), J. Fluid Mech. 641:115–127 et al. (`8 classical works`) · Modules: `spectral.py, vis_spectrum.py, vis_basins.py`
- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)

## What This Study Tests (Plain-English Intuition)

Deliberations do not only arrive as finished JSON archives: books and screenplays mix dialogue with narration and events, and live multi-agent swarms generate turns in real time where you need warnings *before* consensus collapses. This walkthrough demonstrates both frontiers live—diarizing raw narrative prose into a 4-track KLens transcript, then connecting the RFC-6455 WebSocket console (`06 · Live Stream`) to stream multi-track turns at `<60 ms` and trigger a proactive DISSENT intervention card live upon echo saturation.

## Why the Math Works (Mechanism & Formula Breakdown)

- **4-Track Narrative Diarization (`src/klens/ingest/diarizer.py`):** Parses raw prose/scripts into `setting`, `character`, `event`, and `narrator` tracks via pluggable `rules`, local `onnx`, or `local-llm` backends, preserving `narrator_mode="context_only"` isolation.
- **Strictly Causal `<60 ms` `StreamDelta` Core (`src/klens/causal_stream.py`):** Combines an append-only `CausalStreamLedger`, `AdaptiveMacroBeatScheduler` (preventing `P2` unilateral turn-splitting breaks), `ProcrustesOnlineProjector` (orthogonal sign-lock without future peeking), `AdditivePotentialField`, and **4-Phase Instrument Warm-Up** (`Genesis → Ignition → Full Telemetry → Deep Dynamics`).
- **Proactive Live Interventions (`_check_interventions`):** Tracks rolling turn novelty and speaker spread in real time; when consecutive redundant turns (`>= 2`) or low rolling novelty (`< 40%`) occur, emits structured `DISSENT_EVIDENCE_COLLAPSE` (`2612.03780`) and `HOMOGENEOUS_LOCK_IN` (`2608.02827`) cards over the WebSocket stream.

## How to Read the Visual Evidence

- **4-Track Diarizer (Step 1):** Confirm the status banner reports exact diarized turn count, extracted speaker count, backend (`rules`), and copyable `klens ingest` CLI while populating valid JSON ready for download or 3D Journey.
- **Live WebSocket Telemetry (Step 2):** Verify `Connected to /api/v1/streams/...`, sub-60ms `Latency` pill, `Tier`, `Warmup` phase progression, `Spread`, `Novelty`, and `Basins` count updating live with each pushed turn.
- **Proactive DISSENT Card (Step 3):** After streaming repeating echo turns, verify rolling novelty drops and the **DISSENT Evidence Saturation Detected (`2612.03780`)** card appears live with its recommended counter-hypothesis prompt.

## What Would Falsify This Result

> If WebSocket turn latency exceeds the `<60 ms` budget on standard turns, if warm-up stays stuck on `genesis` after multi-speaker quorum beats, or if repeated identical echo turns fail to trigger a `2612.03780` DISSENT intervention card, the causal stream monitor is miscalibrated.

## Verified Readings Summary

| Metric | Measured Value |
|---|---|
| `diarized_turns` | `10` |
| `diarized_speakers` | `3` |
| `diarizer_backend` | `rules` |
| `ws_telemetry_step2` | `Latency: 0.894 ms | Tier: 2 | Warmup: genesis (R2) | Spread: 0.79774 | Novelty: 100% | Basins: 1` |
| `ws_telemetry_step3` | `Latency: 1.844 ms | Tier: 3 | Warmup: ignition (R4) | Spread: 0.00639 | Novelty: 25% | Basins: 1` |
| `intervention_cards_fired` | `3` |

## Step-by-Step Manual Reproduction

### Step 1: Diarize raw narrative prose into a 4-track KLens JSON transcript via klens ingest

1. In **`01 · Corpus & Ingest`**, expand **`Upload Transcript or Diarize Raw Narrative`**, enter a title, paste a raw multi-character narrative/dialogue excerpt, and click **`Diarize (ingest)`** (`--backend rules`).
2. Verify the diarized 4-track JSON populates the editor alongside exact turn count, speaker count, copyable `klens ingest` CLI, and **Download JSON**.

**Full-Viewport Capture (`step-01.png`):**

![Step 1: Diarize raw narrative prose into a 4-track KLens JSON transcript via klens ingest](../media/10-diarizer-and-live-websocket-stream/step-01.png)

#### Zoomed Verification Reading (2×): 4-Track Narrative Diarizer Output (rules backend)

![4-Track Narrative Diarizer Output (rules backend)](../media/10-diarizer-and-live-websocket-stream/zoom-01-diarizer-output.png)

> Diarized 10 turns across 3 voices (rules) · CLI: klens ingest '<narrative.txt>' --backend rules --narrator-mode context_only --max-speakers 16 --turns-per-round 12 — separates setting, character, event, and narrator tracks cleanly with Download JSON & Inspect 3D Journey.

**How to Verify Your Reading:** 4-track diarizer separates narration, events, and character dialogue cleanly into structured KLens JSON with zero errors.

### Step 2: Connect live WebSocket StreamDelta console and stream multi-track turns at <60ms latency

1. Open **`06 · Live Stream`**, set a session title, click **`Start & Connect WS Stream`**, and wait for `Connected to /api/v1/streams/...`.
2. Push 6 diverse turns across `setting_anchor`, `character`, and `event_shock` tracks and watch `<60 ms` latency pills, Warmup phase (`genesis → ignition`), Spread, Novelty, and Basins update live.

**Full-Viewport Capture (`step-02.png`):**

![Step 2: Connect live WebSocket StreamDelta console and stream multi-track turns at <60ms latency](../media/10-diarizer-and-live-websocket-stream/step-02.png)

#### Zoomed Verification Reading (2×): Live StreamDelta Telemetry Strip & Multi-Track Turn Feed

![Live StreamDelta Telemetry Strip & Multi-Track Turn Feed](../media/10-diarizer-and-live-websocket-stream/zoom-02-ws-live-telemetry.png)

> Real-time causal pills (Latency: 0.894 ms · Tier: 2 · Warmup: genesis (R2) · Spread: 0.79774 · Novelty: 100% · Basins: 1) across character, setting_anchor, and event_shock tracks.

**How to Verify Your Reading:** Live WebSocket frames return in `<60 ms` (`~0.5–3 ms` typical), updating `Tier`, `Warmup`, `Spread`, `Novelty`, and `Basins` live.

### Step 3: Stream echoing turns to trigger live proactive DISSENT Evidence Saturation Intervention Card

1. Push 3 echoing low-novelty turns repeating an earlier claim across speakers.
2. Observe rolling novelty drop and confirm a live proactive **`DISSENT Evidence Saturation Detected (2612.03780)`** intervention card appears immediately with its recommended counter-hypothesis prompt.

**Full-Viewport Capture (`step-03.png`):**

![Step 3: Stream echoing turns to trigger live proactive DISSENT Evidence Saturation Intervention Card](../media/10-diarizer-and-live-websocket-stream/step-03.png)

#### Zoomed Verification Reading (2×): Proactive DISSENT Intervention Card (2612.03780) Fired Live Over WebSocket

![Proactive DISSENT Intervention Card (2612.03780) Fired Live Over WebSocket](../media/10-diarizer-and-live-websocket-stream/zoom-03-ws-dissent-intervention.png)

> Latency: 1.844 ms · Tier: 3 · Warmup: ignition (R4) · Spread: 0.00639 · Novelty: 25% · Basins: 1 — live intervention surfaced immediately upon rolling novelty collapse.

**How to Verify Your Reading:** Echo turns drive rolling novelty down and immediately fire the proactive **DISSENT Evidence Saturation (`2612.03780`)** intervention card over WebSocket.

## Notes & Troubleshooting

- If running behind a reverse proxy that blocks WebSockets, `workbench.js` automatically falls back to `POST /api/v1/streams/{id}/turns` HTTP streaming with identical `StreamDelta` payloads.

---

[← 09 · 14-Paper Author Receipts & Plate R1 Ledger](09-14-paper-replications-and-monographs.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#10-diarizer-and-live-websocket-stream) | [11 · 3D Playback, Basins, Flow & Manifold Lenses →](11-dynamical-basins-flow-and-3d-manifold-lenses.md)
