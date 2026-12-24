from __future__ import annotations

from typing import Any

PLAYBOOKS: list[dict[str, Any]] = [
    {
        "id": "P0",
        "slug": "p0-launch-config-and-demo",
        "tier": "Stage 0 · Preflight & Quickstart",
        "short_title": "P0 · Launch Workbench, Configure & Run Demo",
        "title": "Launch the Unified Research Workbench, Set Shared CLI Flags & Run the 6-Agent Demo",
        "goal": "Boot the zero-CDN KLens Research Workbench (`klens ui`), verify live `<60ms` server status, configure encoder/backbone/threshold/theme with 1:1 CLI parity, run the instant 6-agent `▶ Run Demo`, and toggle Dusk Folio with the Instrumentation Justification drawer.",
        "surface": "Web UI: Masthead · CLI-First Run Configuration · 02 Inspect & Playback",
        "thumb": "media/01-workbench-corpus-config-and-demo/step-01.png",
        "video": "media/01-workbench-corpus-config-and-demo/walkthrough.mp4",
        "video_poster": "media/01-workbench-corpus-config-and-demo/step-03.png",
        "video_label": "Walkthrough 01 · Workbench Launch, CLI Config & 6-Agent Demo (1440×900 MP4)",
        "related_guides": [
            "01-workbench-corpus-config-and-demo",
            "14-complete-27-lens-visual-atlas",
            "15-automated-cli-benchmarks-and-verification",
        ],
        "beats": [
            {
                "beat": "1. Filter the Act 0 Corpus Atlas and inspect shared CLI-First Configuration",
                "image": "media/01-workbench-corpus-config-and-demo/step-01.png",
                "caption": "Act 0 Corpus Atlas filtered to `Political` + `1992` with **Advanced Analysis, Certification & Cast Flags** expanded and the live `klens ui ...` CLI preview synchronized underneath.",
                "actions": [
                    "Launch `klens ui` (default `http://127.0.0.1:8765`) and verify the green **`Live · <60ms StreamDelta`** masthead pill.",
                    "In the **CLI-First Run Configuration** bar, pick `--encoder` (`hybrid` default = ONNX MiniLM + DeBERTa-v3-xsmall NLI), `--backbone` (`minilm`..`pm-minilm`), `--threshold-mode` (`adaptive` default), and `--ui-theme` (`daylight` / `dusk`).",
                    "Expand **Advanced Analysis, Certification & Cast Flags** whenever you need `--calibration-dir` (Split CP), `--precision fp32`, `--hierarchical`, `--max-speakers`, or an explicit `--proposition`, and click **Copy CLI** to grab the exact command.",
                ],
            },
            {
                "beat": "2. Click ▶ Run Demo for an instant 6-agent sanity check",
                "image": "media/01-workbench-corpus-config-and-demo/step-02.png",
                "caption": "Clicking **▶ Run Demo** runs the 6-agent AI safety consensus debate, opens **3D Journey** inline, and pins a live telemetry chip (`|λ₂|`, `K*`, `A`, `B`) into the persistent **Session Run Tray**.",
                "actions": [
                    "Click **▶ Run Demo** in the top-right masthead.",
                    "Confirm KLens switches cleanly to **`02 · Inspect & Playback`** with the 3D Journey potential wells rendered inline and the **Session Run Tray** visible above the stage.",
                ],
            },
            {
                "beat": "3. Toggle Dusk Folio and read the Instrumentation & Visual Justification drawer",
                "image": "media/01-workbench-corpus-config-and-demo/step-03.png",
                "caption": "Dusk Folio theme active with **Instrumentation & Visual Justification · 3D Journey Map** expanded, exposing the mathematical invariant, visual channels, known blind spots, author validation check, and instrumented paper jump chips.",
                "actions": [
                    "Click **☾ Dusk** in the masthead to verify synchronized Archival Cotton Daylight ↔ Dusk Folio theming across both the Workbench shell and embedded stage.",
                    "Expand **Instrumentation & Visual Justification** above the stage to audit *why* this view exists and click any paper chip to jump straight to **`05 · Replicate & Lineage`**.",
                ],
            },
        ],
        "negative_control": "Verify `GET /api/v1/health` returns `status: \"ok\"`, `styles_count: 27`, `papers_count: 14`, and that clicking **▶ Run Demo** produces zero browser console/API errors and finite `|λ₂|` and `K*` in the Session Run Tray.",
    },
    {
        "id": "P1",
        "slug": "p1-corpus-ingest-and-diarizer",
        "tier": "Stage 1 · Corpus & Ingestion",
        "short_title": "P1 · Browse Corpus, Filter Domains & Diarize Narratives",
        "title": "Navigate All 31 Indexed Transcripts, Pin Comparison Runs & Diarize Raw Books or Scripts",
        "goal": "Filter the 31-transcript Corpus Atlas across Legal, Political, Finance, Game, Negotiation, and Dialogue domains, upload custom JSON/JSONL/plain transcripts, and run the 4-track local diarizer (`klens ingest`) to separate setting, character, event, and narrator tracks.",
        "surface": "Web UI: 01 · Corpus & Ingest · Upload & 4-Track Diarizer",
        "thumb": "media/10-diarizer-and-live-websocket-stream/step-01.png",
        "video": "media/10-diarizer-and-live-websocket-stream/walkthrough.mp4",
        "video_poster": "media/10-diarizer-and-live-websocket-stream/step-01.png",
        "video_label": "Walkthrough 10 · 4-Track Narrative Diarizer & Live WebSocket Stream (1440×900 MP4)",
        "related_guides": [
            "01-workbench-corpus-config-and-demo",
            "10-diarizer-and-live-websocket-stream",
        ],
        "beats": [
            {
                "beat": "1. Search by speaker/topic and filter by domain",
                "image": "media/01-workbench-corpus-config-and-demo/step-01.png",
                "caption": "Domain buttons (`All`, `Legal`, `Political`, `Finance`, `Game`, `Negotiation`, `Dialogue`) combined with full-text search over titles, speakers, and opening quotes.",
                "actions": [
                    "In **`01 · Corpus & Ingest`**, click a domain pill (e.g., `Legal`, `Political`, `Negotiation`) or type a speaker/topic in the search box.",
                    "Use **Open 3D Journey** or **Open Folio** to inspect immediately, or click **Pin A** / **Pin B** to stage two runs for **`03 · Compare`**.",
                ],
            },
            {
                "beat": "2. Paste or upload raw prose/script and run the 4-track diarizer",
                "image": "media/10-diarizer-and-live-websocket-stream/step-01.png",
                "caption": "4-track diarizer (`POST /api/v1/ingest` · `rules` backend) parsing narrative prose + dialogue into structured KLens JSON with speaker count, turn count, and exact copyable `klens ingest` CLI.",
                "actions": [
                    "Expand **Upload Transcript or Diarize Raw Narrative** at the top of Panel `01`.",
                    "Choose a `.json`/`.jsonl`/`.txt`/`.md` file or paste raw narrative/script text, optionally expand **Diarizer Options** (`--backend rules|onnx|local-llm`, `--turns-per-round`, `--max-speakers`), and click **Diarize (ingest)**.",
                ],
            },
            {
                "beat": "3. Download the diarized JSON or inspect inline",
                "image": "media/02-3d-journey-and-2d-folio-surfaces/step-01.png",
                "caption": "Any uploaded or diarized transcript opens directly in **3D Journey**, **2D Folio**, **Observatory**, or **Monograph**, or pins straight into **Run A / Run B**.",
                "actions": [
                    "Click **Download JSON** to archive the diarized 4-track transcript, or click **Inspect 3D Journey** / **Analyze in Folio** to analyze immediately under your active Run Configuration.",
                    "*(CLI equivalent)* `klens ingest my_book.txt --backend rules --turns-per-round 12 -o my_book.json`.",
                ],
            },
        ],
        "negative_control": "Verify `[Narrator]` prose stays isolated when `--narrator-mode context_only` (default) is active so descriptive exposition never fabricates a phantom speaker inside the Koopman manifold.",
    },
    {
        "id": "P2",
        "slug": "p2-journey-folio-and-27-lenses",
        "tier": "Stage 2 · Multi-Surface Exploration",
        "short_title": "P2 · Explore 3D Journey, 2D Folio & All 27 Lenses",
        "title": "Switch Seamlessly Between 3D Journey Potential Wells, 2D Folio Broadsheets & Direct Vector Lens Plates",
        "goal": "Trace coalition gravity and migrations on the causal 3D Journey Map, audit exact verbatim quotes in 2D Folio's Orrery and Round Tomograph, switch to any of the 27 deterministic SVG Lens Plates with inline mathematical justification, and inspect Furnas Observatory.",
        "surface": "Web UI: 02 · Inspect & Playback (3D Journey · 2D Folio · Lens Plate (27) · Observatory)",
        "thumb": "media/02-3d-journey-and-2d-folio-surfaces/step-01.png",
        "video": "media/11-dynamical-basins-flow-and-3d-manifold-lenses/walkthrough.mp4",
        "video_poster": "media/02-3d-journey-and-2d-folio-surfaces/step-01.png",
        "video_label": "Walkthrough 11 · Interactive 3D Journey Playback, Basins, Flow & 3D Manifold Lenses (1440×900 MP4)",
        "related_guides": [
            "02-3d-journey-and-2d-folio-surfaces",
            "11-dynamical-basins-flow-and-3d-manifold-lenses",
            "12-spectral-telemetry-congruence-and-provenance-lenses",
            "14-complete-27-lens-visual-atlas",
        ],
        "beats": [
            {
                "beat": "1. Open a full verbatim proceeding on the 3D Journey Map",
                "image": "media/02-3d-journey-and-2d-folio-surfaces/step-01.png",
                "caption": "1992 Bush–Clinton–Perot full verbatim debate (`137` turns, `10` rounds) rendered on the causal **3D Journey** Boltzmann potential terrain.",
                "actions": [
                    "Click **Open 3D Journey** on `samples/debate_bush_clinton_perot_1992_full.json`.",
                    "Scrub round-by-round along the timeline, inspect plasmodial bridge/oppose veins, and open the **Scale** popover inside Journey to compare `log` (Boltzmann) vs. `linear` vs. `absolute` potential depth.",
                ],
            },
            {
                "beat": "2. Switch inline to 2D Folio for quote-grounded auditing",
                "image": "media/02-3d-journey-and-2d-folio-surfaces/step-02.png",
                "caption": "**2D Folio** renders the Archival Cotton Broadsheet, Orrery, Voice Glyphs, and Round Tomograph linking every spectral inflection to verbatim spoken text.",
                "actions": [
                    "Click **2D Folio** in the `02 · Inspect & Playback` toolbar.",
                    "Audit Voice Glyphs (solid fill = spoken this round; hollow dotted rim = silent carry-forward `SOM+`) and click flagged turns in the Round Tomograph to read exact quotes.",
                ],
            },
            {
                "beat": "3. Jump directly to any of the 27 Archival Lens Plates",
                "image": "media/03-triad-dissent-and-procedural-chairs/step-01.png",
                "caption": "**Lens Plate (27)** renders crisp vector SVG directly inside the Workbench alongside the dynamic **Instrumentation & Visual Justification** drawer and 1-click Raw SVG / PNG / PDF downloads.",
                "actions": [
                    "Click **Lens Plate (27)** and choose any style (`triad`, `conformal`, `spectrum`, `rigor`, `integrity`, `channels`, `geometry`, `leverage`, `C1–C5`, `replication_evidence`).",
                    "Expand **Instrumentation & Visual Justification** to verify the plate's Mathematical Invariant, Visual Channels, and Known Blind Spots.",
                ],
            },
            {
                "beat": "4. Inspect Furnas 3D+2D Observatory and Pop Out",
                "image": "media/02-3d-journey-and-2d-folio-surfaces/step-03.png",
                "caption": "**Observatory** provides the dark WebGL Furnas DOI fisheye workbench with Spoiler-Free causal curtains, while **Pop Out ↗** opens any surface full-window.",
                "actions": [
                    "Click **Observatory** for the Furnas DOI fisheye layout, or click **Pop Out ↗** to inspect in a dedicated browser tab.",
                ],
            },
        ],
        "negative_control": "Never rely solely on a 2D `(PC1, PC2)` floor projection for overlap claims: cross-check exact full-$d$ angles and pairwise shifts in `triad`, `rigor`, or `fields` (Panel D).",
    },
    {
        "id": "P3",
        "slug": "p3-dissent-conformal-and-integrity-audit",
        "tier": "Stage 3 · Spectral, Geometric & Epistemic Audits",
        "short_title": "P3 · Audit Dissent, Conformal Bounds & Integrity",
        "title": "Separate Substantive Dissent from Procedural Chairs, Certify Split CP Deadlines & Audit Integrity",
        "goal": "Distinguish `90°` Substantive Orthogonals (`✦`), Procedural Chairs (`✧`), and `180°` Contrarians (`▲`) in `triad`; enable exchangeable Split CP (`--calibration-dir samples`) for finite-sample $\\widehat{T}_{\\text{CK}}(\\varepsilon)$ & $\\kappa(W)$ guards; and inspect DISSENT ECP + Hybrid NLI Belief Engine `(u, a)` in `integrity`.",
        "surface": "Web UI: 02 · Inspect → Lens Plate (triad · leverage · conformal · spectrum · rigor · integrity · channels · geometry)",
        "thumb": "media/04-conformal-certification-and-spectral-rigor/step-01.png",
        "video": "media/04-conformal-certification-and-spectral-rigor/walkthrough.mp4",
        "video_poster": "media/04-conformal-certification-and-spectral-rigor/step-01.png",
        "video_label": "Walkthrough 04 · Split Conformal Koopman Certification, Spectrum & Rigor (1440×900 MP4)",
        "related_guides": [
            "03-triad-dissent-and-procedural-chairs",
            "04-conformal-certification-and-spectral-rigor",
            "05-integrity-belief-engine-and-nli-stance",
            "14-complete-27-lens-visual-atlas",
        ],
        "beats": [
            {
                "beat": "1. Separate Substantive Orthogonal dissenters (✦) from Procedural Chairs (✧)",
                "image": "media/03-triad-dissent-and-procedural-chairs/step-03.png",
                "caption": "FDA Aducanumab AdCom (`17` speakers) on **`triad`**: `procedural_score` separates Acting DFO Dr. LaToya Bonner (`✧` Procedural Chair) from substantive `180°` clinical contrarians (`▲`).",
                "actions": [
                    "Inspect `samples/real_llm_negotiation_targeted_adv.json` on **`triad`** to see an adversarial saboteur (`Environmental League`, `✦`) isolated cleanly without Phantom-Center distortion.",
                    "Compare against `samples/fda_aducanumab_adcom.json` on **`triad`** to confirm neutral moderators render as outlined compass roses (`✧`), and inspect **`leverage`** for LOO Keystone Quadrants (`Δ|λ₂| × ΔK*`).",
                ],
            },
            {
                "beat": "2. Enable exchangeable Split CP and audit conformal certificates & conditioning",
                "image": "media/04-conformal-certification-and-spectral-rigor/step-01.png",
                "caption": "Setting `--calibration-dir samples` activates exchangeable **Split CP** (`arXiv:2610.28285`), rendering Theorem 1 $q_{1-\\delta}$, Corollary 1 $\\widehat{T}_{\\text{CK}}(\\varepsilon)$, and the §IV-4 $\\kappa(W)$ RFF width sweep.",
                "actions": [
                    "Expand **Run Configuration → Advanced Flags**, set **`--calibration-dir`** to `samples`, and analyze `samples/debate_bush_clinton_perot_1992_full.json`.",
                    "Inspect **`conformal`**, then switch to **`spectrum`** (checking non-normal transient overshoot `‖K_sub^k‖₂` vs. `|λ₂|^k`) and **`rigor`** (checking causal `WF Fit Conf` vs. persistence).",
                ],
            },
            {
                "beat": "3. Audit Evidence Saturation (ECP), Hao 4-way moves & Hybrid NLI Belief Engine",
                "image": "media/05-integrity-belief-engine-and-nli-stance/step-01.png",
                "caption": "Real LLM Bitcoin debate under `hybrid/minilm` (live ONNX MiniLM + DeBERTa-v3-xsmall NLI) showing **Stance Source** NLI badge, DISSENT ECP audit, 4-way move breakdown, and `(u, a)` Belief Engine map.",
                "actions": [
                    "Open `samples/real_llm_debate_bitcoin.json` under `hybrid/minilm` and inspect **`integrity`**.",
                    "Switch to **`channels`** (tracking $K^*(t)$, $K^*/N_{\\text{active}}$, and NNLS perspective survival) and **`geometry`** (auditing all 15 Layer-2 primitives, adaptive `Z_null` pips, and hatched `n/a` cells).",
                ],
            },
        ],
        "negative_control": "Treat unsupervised `false_consensus_risk` (`AUROC 0.37–0.52`) strictly as **Evidence Saturation**, never factual error detection; confirm single-trace `rolling_empirical` bands are never read as formal exchangeable $1-\\delta$ Split CP guarantees, and check `WF Fit Conf` beside every $T_{\\text{cert}}$.",
    },
    {
        "id": "P4",
        "slug": "p4-counterfactual-steering-and-exports",
        "tier": "Stage 4 · Counterfactuals & Publication Exports",
        "short_title": "P4 · Simulate Counterfactual Steering & Export",
        "title": "Run <60ms Counterfactual Steering on Read-Only Z.npz, Re-Run Configs & Export Publication Artifacts",
        "goal": "Test how earlier or stronger mediation accelerates contraction using the live Counterfactual Steering Simulator (`POST /api/v1/analyses/{id}/shortcut`), clone any trace under updated config flags via **Re-Run w/ Config**, and export offline HTML, SVG/PNG/PDF plates, CSV, `.klens.json`, `.Z.npz`, and Walkthrough MP4.",
        "surface": "Web UI: 02 · Inspect & Playback (Counterfactual Simulator · Re-Run w/ Config · Exports ▾)",
        "thumb": "media/06-counterfactual-steering-and-rerun/step-01.png",
        "video": "media/06-counterfactual-steering-and-rerun/walkthrough.mp4",
        "video_poster": "media/06-counterfactual-steering-and-rerun/step-01.png",
        "video_label": "Walkthrough 06 · Counterfactual Steering on Read-Only Z.npz & Config Re-Run (1440×900 MP4)",
        "related_guides": [
            "06-counterfactual-steering-and-rerun",
            "02-3d-journey-and-2d-folio-surfaces",
            "13-archival-monographs-and-dual-surface-compare",
        ],
        "beats": [
            {
                "beat": "1. Sweep blend strength α and onset round on read-only Z.npz",
                "image": "media/06-counterfactual-steering-and-rerun/step-01.png",
                "caption": "Live Counterfactual Steering (`α = 0.50`, onset `R2`) on `debate_bush_clinton_perot_1992.json` computed in milliseconds on read-only `.Z.npz`, overlaying observed (Sienna) vs. steered (Sage) disagreement norms.",
                "actions": [
                    "In **`02 · Inspect & Playback`**, expand **Counterfactual Steering Simulator (`--style shortcut`)**.",
                    "Drag **Blend Strength α** (`0.05–0.90`) and **Intervention Onset Round** (`R2..R_T`), then click **Simulate Steering**.",
                    "Read the exact telemetry pills (`Baseline |λ₂| → Steered |λ₂|'`, `T_cert → T'`, `Terminal Norm Δ`, and `Computed in XX ms (read-only Z.npz)`).",
                ],
            },
            {
                "beat": "2. Clone & re-run under new flags with automatic A/B pinning",
                "image": "media/06-counterfactual-steering-and-rerun/step-02.png",
                "caption": "**Re-Run w/ Config** re-executes the active trace with updated encoder/threshold flags (`tfidf` + `fixed`) and automatically pins the prior run as **A** and the new run as **B** in the Session Run Tray.",
                "actions": [
                    "Open **Config** in the masthead, change `--encoder` (e.g., `hybrid` → `tfidf`) or `--threshold-mode` (`adaptive` → `fixed`), and click **Re-Run w/ Config**.",
                    "Confirm both runs appear in the **Session Run Tray** pinned as **A** and **B**, ready for 1-click **Compare A ↔ B**.",
                ],
            },
            {
                "beat": "3. Export standalone HTML, SVG/PNG/PDF plates, bundles & MP4",
                "image": "media/02-3d-journey-and-2d-folio-surfaces/step-03.png",
                "caption": "The **Exports ▾** popover bundles zero-CDN HTML (Journey, Folio, Observatory), 27-style Archival plates (`SVG`, `PNG`, `PDF` in `folio`/`folio_dusk`/`paper`/`dark`), Conformal CSV, `.klens.json`, `.Z.npz`, and Walkthrough MP4.",
                "actions": [
                    "Click **Exports ▾** in the `02 · Inspect` toolbar.",
                    "Select any plate style, theme, and density (`dossier` vs. `compact`) to download vector SVG, 300-DPI PNG, or PDF—or grab `.klens.json` + `.Z.npz` for offline archival reproduction.",
                ],
            },
        ],
        "negative_control": "Confirm Counterfactual Steering prints `(read-only Z.npz)` and never mutates the underlying session run metrics; treat `shortcut` strictly as a state-space sensitivity operator, not an online LLM prompt-injection simulator.",
    },
    {
        "id": "P5",
        "slug": "p5-comparative-ab-and-session-matrix",
        "tier": "Stage 5 · Controlled Comparative Analysis",
        "short_title": "P5 · Run Comparative A/B Diffs & Session Matrix",
        "title": "Compare Two Traces, Sweep Two Configs on One Trace & Scrub All 27 Lenses in Lockstep",
        "goal": "Execute controlled A/B comparisons in `03 · Compare` across Two Corpus Traces, Same Trace · Two Configs, or Pinned Session Runs; audit Delta KPIs (`ΔK*_delta`, `Δ|λ₂|`, `ΔT_cert`, `ΔT_CK`, `ΔRMS`, `ΔFCR`) with Epistemic Guards; scrub synced 27-lens visual diffs; and sort/export the Multi-Run Session Matrix.",
        "surface": "Web UI: 03 · Compare (Delta KPIs · Aligned Overlay · Synced Visual Diff · Multi-Run Matrix)",
        "thumb": "media/07-comparative-ab-and-multi-run-matrix/step-01.png",
        "video": "media/07-comparative-ab-and-multi-run-matrix/walkthrough.mp4",
        "video_poster": "media/07-comparative-ab-and-multi-run-matrix/step-01.png",
        "video_label": "Walkthrough 07 · Comparative A/B, Synced 27-Lens Diff & Multi-Run Matrix (1440×900 MP4)",
        "related_guides": [
            "07-comparative-ab-and-multi-run-matrix",
            "13-archival-monographs-and-dual-surface-compare",
            "06-counterfactual-steering-and-rerun",
        ],
        "beats": [
            {
                "beat": "1. Compare two deliberations with Delta KPIs & Aligned Trajectory Overlay",
                "image": "media/07-comparative-ab-and-multi-run-matrix/step-01.png",
                "caption": "Controlled A/B diff comparing *1992 Bush–Clinton–Perot* (Run A) vs. *1960 Kennedy–Nixon* (Run B) with 6 Delta KPI cards, Epistemic Guards, copyable `klens compare` CLI, and interactive `Spread D(t)` / `|λ₂(t)|` / `K*(t)` overlay SVG.",
                "actions": [
                    "Open **`03 · Compare`**, keep **Two Corpus Traces (A vs. B)** selected, pick Run A and Run B (optionally excluding moderators via `--exclude-speakers`), and click **Run Comparative Analysis**.",
                    "Toggle **Aligned Trajectory Overlay** across `Spread D(t)`, `|λ₂(t)|`, and `K*(t)`, and inspect any automatic **Epistemic Guards**.",
                ],
            },
            {
                "beat": "2. Step through Synced 27-Lens Visual Diffs or Dual 3D Journey / Folio",
                "image": "media/07-comparative-ab-and-multi-run-matrix/step-02.png",
                "caption": "Lockstep round scrubber advancing Run A and Run B `paths` SVG plates synchronously alongside the expanded **Why Directed Paths for Side-by-Side Diff?** justification drawer.",
                "actions": [
                    "In **Synced Visual Diff**, pick any of the 27 lenses (e.g., `triad`, `paths`, `conformal`, `integrity`), scrub or click **▶ Step** to advance both runs in lockstep, or switch to **Dual 3D Journey** / **Dual 2D Folio**.",
                ],
            },
            {
                "beat": "3. Sweep two configs on one trace & sort the Multi-Run Session Matrix",
                "image": "media/07-comparative-ab-and-multi-run-matrix/step-03.png",
                "caption": "**Same Trace · Two Configs** (`hybrid/minilm` vs. `tfidf`) plus the sortable **Multi-Run Session Matrix** comparing every analyzed run by `|λ₂|`, `T_cert`, `T_CK`, `K*`, `Spread`, and `FCR` with 1-click CSV export.",
                "actions": [
                    "Switch **Comparison Mode** to **Same Trace · Two Configs** to hold the transcript fixed while sweeping encoder, backbone, threshold mode, or NLI proposition.",
                    "Scroll to **Multi-Run Session Matrix**, click column headers (`|λ₂| ↕`, `K* ↕`, `FCR ↕`) to rank all session runs, and click **Export Matrix CSV**.",
                ],
            },
        ],
        "negative_control": "When comparing traces with different speaker counts (`N_A ≠ N_B`) or encoders, verify the **Epistemic Guards** banner fires and compare backbone-invariant centered `ΔK*_delta` and `K*/N_active` rather than raw uncentered `K*`.",
    },
    {
        "id": "P6",
        "slug": "p6-calibrate-replicate-and-stream-live",
        "tier": "Stage 6 · Calibration, Author Validation & Real-Time Streaming",
        "short_title": "P6 · Calibrate Backbones, Validate 14 Papers & Stream Live",
        "title": "Run Multi-Backbone C4 Calibration, Verify All 14 Paper Receipts & Stream <60ms WebSocket Telemetry",
        "goal": "Audit cross-backbone stability (`minilm` vs. `bge-base`, `fp32`) with inline Plate C4 and Epistemic Bedrock plates (`C1–C5`), validate SHA-256 **Author Validation Receipts** across all 14 primary papers (`05 · Replicate & Lineage`), and stream live turns at `<60 ms` over WebSocket (`06 · Live Stream`) with proactive DISSENT intervention cards.",
        "surface": "Web UI: 04 · Calibrate · 05 · Replicate & Lineage · 06 · Live Stream",
        "thumb": "media/09-14-paper-replications-and-monographs/step-01.png",
        "video": "media/09-14-paper-replications-and-monographs/walkthrough.mp4",
        "video_poster": "media/09-14-paper-replications-and-monographs/step-02.png",
        "video_label": "Walkthrough 09 · 14-Paper Author Validation Receipts & Plate R1 Ledger (1440×900 MP4)",
        "related_guides": [
            "08-calibration-and-epistemic-bedrock",
            "09-14-paper-replications-and-monographs",
            "10-diarizer-and-live-websocket-stream",
            "13-archival-monographs-and-dual-surface-compare",
        ],
        "beats": [
            {
                "beat": "1. Run Multi-Backbone Calibration and inspect inline Plate C4 & Bedrock C1–C2",
                "image": "media/08-calibration-and-epistemic-bedrock/step-01.png",
                "caption": "Live `minilm` + `bge-base` calibration across `samples` rendering cross-backbone agreement tables, Tier-1 pass counts, and inline **Plate C4 · Encoder Trade-Offs & Calibration Diagnostics**.",
                "actions": [
                    "Open **`04 · Calibrate`**, check 2+ backbones (e.g., `minilm` and `bge-base`), select `fp32` in **Advanced Calibration Options** for strict batch-size invariance, and click **Run Calibration & Render C4 Plate**.",
                    "Download the JSON report and C4 SVG, and cross-check **`applicability` (C1)** and **`placebos` (C2)** in `02 · Inspect → Lens Plate (27)`.",
                ],
            },
            {
                "beat": "2. Validate single-paper receipts and execute Replicate All (14)",
                "image": "media/09-14-paper-replications-and-monographs/step-01.png",
                "caption": "Expanded **Author Validation Receipt** on Dey & Marchetti (`2610.28285`) displaying `PASS`, SHA-256 dataset hash, Observed-vs.-Expected checks, live Epistemic Guards, Instrumented Metrics, and 1-click **Inspect Plate** / **Evidence Ledger Plate** jumps.",
                "actions": [
                    "Open **`05 · Replicate & Lineage`**, click **Validate Receipt** on any paper card (e.g., `2610.28285`) to audit its Observed-vs.-Expected checks and cryptographic `dataset_sha256`.",
                    "Click **Replicate All (14)** to run the complete 14-paper suite (`14/14 passed`), download `klens_replication_manifest.json`, and jump straight to **Plate R1 (`replication_evidence`)** or the **Origin Monograph**.",
                ],
            },
            {
                "beat": "3. Connect live WebSocket streaming and verify proactive DISSENT cards",
                "image": "media/10-diarizer-and-live-websocket-stream/step-03.png",
                "caption": "**`06 · Live Stream`** pushing real-time `StreamDelta` frames over RFC-6455 WebSocket at `<60 ms`, advancing warm-up phases (`genesis → ignition`), and firing proactive **DISSENT Evidence Saturation (`2612.03780`)** cards when turns echo without novelty.",
                "actions": [
                    "Open **`06 · Live Stream`**, click **Start & Connect WS Stream**, and push turns across `setting_anchor`, `character`, and `event_shock` tracks while observing `<60 ms` latency pills.",
                    "Push 2–3 echoing low-novelty turns to verify live firing of the **DISSENT Evidence Saturation Detected (`2612.03780`)** intervention card.",
                ],
            },
        ],
        "negative_control": "Verify `14/14` passing receipts in `05 · Replicate & Lineage` with matching SHA-256 dataset hashes, confirm `C1` conservation (`computed_active + not_applicable + sparse_zero == M`), and verify live WebSocket latency stays `<60 ms` while firing DISSENT cards only after rolling novelty drops.",
    },
]
