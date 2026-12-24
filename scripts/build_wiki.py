#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wiki_explanations import (
    FOUNDATIONAL_LINEAGES,
    GUIDE_EXPLANATIONS,
    GUIDE_SOURCE_IDS,
    KLENS_ORIGINAL_CONTRIBUTIONS,
    RESEARCH_SOURCES,
)
from wiki_playbooks import PLAYBOOKS

ROOT = Path(__file__).resolve().parent.parent
WIKI_DIR = ROOT / "wiki"
GUIDES_DIR = WIKI_DIR / "guides"
PLAYBOOKS_DIR = WIKI_DIR / "playbooks"
MEDIA_DIR = WIKI_DIR / "media"
MANIFEST_PATH = MEDIA_DIR / "walkthroughs_manifest.json"
VISUALS_MANIFEST_PATH = MEDIA_DIR / "visuals_manifest.json"

ATLAS_SLUG = "14-complete-27-lens-visual-atlas"
CLI_SLUG = "15-automated-cli-benchmarks-and-verification"

SOURCES_BY_ID: dict[str, dict[str, Any]] = {s["id"]: s for s in RESEARCH_SOURCES}

BUGS_FIXED: list[dict[str, str]] = [
    {
        "id": "#1",
        "area": "Tab 03 Compare Epistemic Rationale",
        "files": "src/klens/api/atlas.py",
        "symptom": "Panel 03 (Comparative Analysis Workbench) accidentally rendered a duplicate copy of Panel 04's Multi-Backbone Calibration & C4 Plate rationale block above the Comparison Mode selector.",
        "fix": "Replaced the misplaced block in Panel 03 with a dedicated Comparative A/B Diffing & K-Channels epistemic rationale covering centered K*_delta, Epistemic Guards, Same-Trace Config Sweeps, and unequal-cast blind spots while preserving Panel 04's Calibration rationale intact.",
        "verified": "Walkthrough 07 (03 · Compare) and tests/test_api.py.",
    },
    {
        "id": "#2",
        "area": "Workbench Missing Inline Favicon (404)",
        "files": "src/klens/api/atlas.py",
        "symptom": "Opening klens ui in Chromium logged a console.error 404 on /favicon.ico because atlas.py omitted the inline SVG data-URI favicon present in ui_bundle.py and monograph/compiler.py.",
        "fix": "Embedded a zero-network Archival Cotton Four-Ink SVG data-URI <link rel=\"icon\"> in render_atlas_html() so every Workbench session loads with zero HTTP 404 or console errors.",
        "verified": "Zero console, page, or HTTP >=400 errors across all 10 live Playwright Chromium walkthrough recordings.",
    },
    {
        "id": "#3",
        "area": "Aborted Iframe Navigation BrokenPipeError",
        "files": "src/klens/api/server.py",
        "symptom": "Switching rapidly from an embedded 3D Journey iframe to Lens Plate (27) aborted the in-flight HTML response, raising BrokenPipeError inside _send_bytes() and cascading into a secondary BrokenPipeError inside do_GET()'s 500 error handler.",
        "fix": "Caught (BrokenPipeError, ConnectionResetError) cleanly around end_headers()/wfile.write()/flush() in _send_bytes() so normal client-aborted navigations exit silently without polluting server logs.",
        "verified": "Walkthrough 03 rapid Journey → Lens Plate (27) switch with clean server stderr and passing tests/test_api.py.",
    },
    {
        "id": "#4",
        "area": "Replicate All (14) UI Manifest Key Mismatch",
        "files": "src/klens/ui_assets/workbench.js",
        "symptom": "Clicking Replicate All (14) in Tab 05 displayed '0/0 passed' and did not hydrate the 14 paper receipt cards because workbench.js read manifest.results instead of run_all_replications()'s manifest.papers dict and passed_count / total_papers fields.",
        "fix": "Resolved receipt arrays via Array.isArray(manifest.results) ? manifest.results : Object.values(manifest.papers || {}) and read passed_count / total_papers cleanly so the suite banner reports 14/14 passed and hydrates all 14 receipt cards inline.",
        "verified": "Walkthrough 09 Step 2 live recording (zoom-02-replicate-all-banner.png: 14/14 passed).",
    },
    {
        "id": "#5",
        "area": "Workbench API KPI Extraction (t_cert, encoder_mode & speakers/rounds)",
        "files": "src/klens/api/server.py, src/klens/api/stream_service.py",
        "symptom": "_extract_bundle_kpis() and _record_summary() looked up summary.final_t_cert and summary.final_lambda_2 instead of bundle.py's summary.final_t_cert_koopman / lenses.triad.t_cert and summary.final_lambda2, leaving T_cert and Compare encoder badges blank ('—') across Compare Delta KPIs and the Multi-Run Session Matrix.",
        "fix": "Updated both _extract_bundle_kpis() and _record_summary() to read final_t_cert_koopman, lenses.triad.t_cert, lenses.spectrum.t_cert, final_lambda2, final_walk_forward_confidence, and encoder_mode/backbone fallbacks, and exposed rounds_count / speakers_count at top-level of _analysis_summary_response().",
        "verified": "Walkthroughs 01–07 live recordings (Compare Delta KPI T_cert & Multi-Run Session Matrix fully populated) + tests/test_api.py.",
    },
    {
        "id": "#6",
        "area": "Folio & Dusk SVG Plate Background Dark-Navy Wash Overlay",
        "files": "src/klens/ui_assets/core/svg_dom.js",
        "symptom": "svgRoot() checked THEME.name === 'paper' instead of THEME.name === 'dark', inadvertently layering a dark navy (#0b1426) diagonal gradient wash on top of all --theme folio (Archival Cotton Daylight) and --theme folio_dusk Archival SVG/PNG plates.",
        "fix": "Scoped the #0b1426 linearGradient wash strictly to THEME.name === 'dark' in both virtual headless and live DOM svgRoot() builders so folio, folio_dusk, and paper plates render on clean archival ground.",
        "verified": "All 27 full-resolution Archival Observatory PNG plates + live Walkthroughs 11–13.",
    },
]

GUIDE_METADATA: dict[str, dict[str, Any]] = {
    "01-workbench-corpus-config-and-demo": {
        "short_title": "01 · Corpus Atlas, CLI Config & 6-Agent Demo",
        "paper_basis": "Unified Research Workbench (klens ui) · Shared CLI-First Config · Archival Cotton / Dusk Folio",
        "prerequisites": [
            "Install KLens with pure-CPU ONNX encoders: `pip install -e \".[semantic]\"` (or activate `.venv`).",
            "Launch the Unified Research Workbench: `klens ui` (or `klens serve --port 8765`).",
        ],
        "step_instructions": {
            1: [
                "In **`01 · Corpus & Ingest`**, click the **`Political`** domain filter and type `1992` in the corpus search box.",
                "Expand **`Advanced Analysis, Certification & Cast Flags`** inside the **CLI-First Run Configuration** bar.",
                "Inspect the live synchronized CLI preview at the bottom of the config bar (`klens ui ...`) and confirm `Copy CLI` copies it verbatim.",
            ],
            2: [
                "Collapse the config plate via **`Config:`** in the masthead if desired, then click **`▶ Run Demo`**.",
                "Wait for the 6-agent AI safety consensus demo to finish and open inline inside **`02 · Inspect & Playback`** on **3D Journey**.",
                "Inspect the newly revealed **Session Run Tray** chip showing encoder tag, `|λ₂|`, `K*`, and `A` / `B` pin buttons.",
            ],
            3: [
                "Click **`☾ Dusk`** in the top-right masthead to switch both the Workbench chrome and embedded 3D Journey to **Dusk Folio**.",
                "Expand **`Instrumentation & Visual Justification · 3D Journey Map`** above the stage to audit the view's Mathematical Invariant, Visual Channels, Blind Spots, Author Validation Check, and clickable paper chips.",
            ],
        },
        "verify_notes": {
            1: "Corpus count narrows cleanly to the 1992 Bush–Clinton–Perot transcripts, Config pill reads `hybrid/minilm · adaptive`, and `#atlas-cli-preview` updates instantaneously.",
            2: "6-agent demo loads on **3D Journey** with finite `|λ₂|`, `T_cert`, and `K*` displayed in the **Session Run Tray** and zero browser console errors.",
            3: "Surface tokens switch smoothly to Dusk Folio (`#151412`), and the justification drawer displays all 5 contract cells plus clickable paper jump chips.",
        },
        "troubleshooting": [
            "If `hybrid` falls back to `tfidf` in an offline environment without cached Hugging Face ONNX weights, the encoder tag in the Session Run Tray explicitly shows `tfidf`—never silently claiming ONNX NLI.",
            "Every configuration parameter in the Workbench maps 1:1 to `klens ui` / `klens run` CLI flags (see Guide 11).",
        ],
    },
    "02-3d-journey-and-2d-folio-surfaces": {
        "short_title": "02 · 3D Journey, 2D Folio & Artifact Exports",
        "paper_basis": "Boltzmann Potential Wells · Quote-Grounded Round Tomograph · Furnas DOI Observatory",
        "prerequisites": [
            "KLens Workbench running at `http://127.0.0.1:8765` with default `hybrid/minilm · adaptive` config.",
            "Sample dataset `samples/debate_bush_clinton_perot_1992_full.json` (`137` verbatim turns, `10` rounds) indexed in `01 · Corpus & Ingest`.",
        ],
        "step_instructions": {
            1: [
                "Search `1992` in **`01 · Corpus & Ingest`** and click **`Open 3D Journey`** on *1992 Presidential Debate (Full Verbatim)*.",
                "Inspect the causal 3D Boltzmann potential wells, plasmodial veins, and speaker trajectories inline inside **`02 · Inspect & Playback`**.",
            ],
            2: [
                "Click **`2D Folio`** in the `02 · Inspect & Playback` toolbar.",
                "Examine the Archival Cotton Broadsheet, Orrery, Voice Glyphs (solid spoken core vs. hollow dotted `SOM+` silent carry-forward), and quote-grounded Round Tomograph.",
            ],
            3: [
                "Click **`Observatory`** to inspect the Furnas 3D+2D WebGL fisheye workbench.",
                "Click **`Exports ▾`** in the toolbar to open the top-layer export menu covering standalone HTML, 27-style SVG/PNG/PDF plates, Conformal CSV, `.klens.json`, `.Z.npz`, and Walkthrough MP4.",
            ],
        },
        "verify_notes": {
            1: "3D Journey renders all 7 voices across 10 rounds (`137` verbatim turns) with smooth WebGL potential wells and Ross Perot displaced from the Bush–Clinton axis.",
            2: "2D Folio binds every round inflection directly to verbatim transcript text while displaying identical `|λ₂|`, `T_cert`, and `K*` telemetry from the shared `.klens.json` artifact.",
            3: "Observatory mounts cleanly and the **Exports ▾** popover populates valid download links for HTML, CSV, `.klens.json`, `.Z.npz`, SVG/PNG/PDF plates, and MP4.",
        },
        "troubleshooting": [
            "Click **Pop Out ↗** in the toolbar whenever you want full-viewport interaction inside 3D Journey, 2D Folio, or Observatory.",
            "Inside 3D Journey, open the **Scale** popover to switch live between `log` (Boltzmann), `linear`, and `absolute` well relief.",
        ],
    },
    "03-triad-dissent-and-procedural-chairs": {
        "short_title": "03 · Geometric Triad, Chairs & Spectral Leverage",
        "paper_basis": "Multi-Cluster Residuals (Phantom-Center Fix) · Procedural Chair Split · LOO Keystone Quadrants (2603.20324, 2602.03794)",
        "prerequisites": [
            "KLens Workbench running with `hybrid/minilm · adaptive`.",
            "Bundled samples `samples/real_llm_negotiation_targeted_adv.json` and `samples/fda_aducanumab_adcom.json`.",
        ],
        "step_instructions": {
            1: [
                "Open `samples/real_llm_negotiation_targeted_adv.json` from **`01 · Corpus & Ingest`**.",
                "Switch `02 · Inspect & Playback` to **`Lens Plate (27)`**, choose **`triad`**, and expand **`Instrumentation & Visual Justification`**.",
                "Verify that adversarial `Environmental League` is cleanly isolated as a Substantive Orthogonal (`✦`) with elevated `MAD Z`.",
            ],
            2: [
                "Collapse the justification drawer and switch the lens selector from `triad` to **`leverage`**.",
                "Inspect the LOO Keystone Quadrant (`Δ|λ₂|^{(-i)} × ΔK^{*(-i)}`) and directed lexical framing transfer matrix `L_{ij}`.",
            ],
            3: [
                "Return to **`01 · Corpus & Ingest`**, open `samples/fda_aducanumab_adcom.json` (`17` speakers, `335` verbatim turns), and switch to **`Lens Plate (27) → triad`**.",
                "Compare how `procedural_score` separates neutral Acting DFO **Dr. LaToya Bonner** (`✧` Procedural Chair) from substantive `180°` clinical contrarians (`▲`).",
            ],
        },
        "verify_notes": {
            1: "Triad justification drawer cites the strict credit boundary (`2603.20324` as single-round motivation; Geometric Triad & `procedural_score` as KLens originals) while isolating `Environmental League` cleanly.",
            2: "Leverage plate displays unified-sign LOO `ΔK*` (`+` = Diversity Keystone) beside directed framing transfer arrows.",
            3: "FDA AdCom Triad plate separates procedural facilitation (`✧`) from substantive opposition (`▲`) across all 17 clinical voting members and officials.",
        },
        "troubleshooting": [
            "Never call the top `|λ₂|` mode loader a 'rogue': `λ₂` loadings measure bilateral tug-of-war along the slowest eigenmode, whereas local multi-cluster residuals + `MAD Z` + `procedural_score` isolate third-party dissenters.",
        ],
    },
    "04-conformal-certification-and-spectral-rigor": {
        "short_title": "04 · Conformal Certificates, Spectrum & Rigor",
        "paper_basis": "Split Conformal Koopman Certificates (2610.28285) · Multi-Mode Non-Normality (2608.05956, 2506.15589)",
        "prerequisites": [
            "KLens Workbench running at `http://127.0.0.1:8765`.",
            "Local `samples/` directory available for `--calibration-dir samples` exchangeable Split CP.",
        ],
        "step_instructions": {
            1: [
                "Open **CLI-First Run Configuration**, select **`tfidf`** (for fast 31-trace Split CP calibration), expand **Advanced Analysis, Certification & Cast Flags**, and enter `samples` in **`--calibration-dir (Split CP)`**.",
                "Confirm the masthead Config pill appends **`Split-CP`**, then analyze `samples/debate_bush_clinton_perot_1992_full.json` and open **`Lens Plate (27) → conformal`**.",
            ],
            2: [
                "Switch the active lens from `conformal` to **`spectrum`**.",
                "Inspect the multi-mode eigenvalue waterfall (`|λ₂..λ₅|`), complex period radar, and exact operator norm `‖K_sub^k‖₂` overlaid against `|λ₂|^k` to check for Henrici non-normal transient overshoot.",
            ],
            3: [
                "Switch the active lens to **`rigor`**.",
                "Verify causal 1-step walk-forward EDMD error vs. persistence (`WF Fit Conf`) alongside the full-`d` pairwise alignment shift matrix `ΔS_{ij}`.",
            ],
        },
        "verify_notes": {
            1: "Config pill shows `Split-CP`, CLI preview includes `--calibration-dir samples`, and the `conformal` plate renders solid Indigo exchangeable Split CP envelopes, Corollary 1 `T_CK(ε)`, and the §IV-4 `κ(W)` width sweep.",
            2: "Spectrum plate displays secondary modes, complex periods, and non-normal operator norm curve cleanly.",
            3: "Rigor plate displays causal out-of-sample walk-forward error (`WF Fit Conf`) and exact `N × N` zero-PCA-distortion shifts `ΔS_{ij}`.",
        },
        "troubleshooting": [
            "Without `--calibration-dir`, KLens falls back to dashed-Ochre `rolling_empirical` single-trace bounds and explicitly flags non-exchangeability.",
            "At `δ = 0.10`, formal Split CP requires `n_cal >= 9` traces for a finite `q_{1-δ}`; smaller pools explicitly report `q_exact = ∞` alongside empirical `q_max`.",
        ],
    },
    "05-integrity-belief-engine-and-nli-stance": {
        "short_title": "05 · Integrity, Belief Engine NLI, Channels & Geometry",
        "paper_basis": "DISSENT ECP (2612.03780) · Belief Engine NLI (2605.15343) · Hao 4-Way Flips (2606.00820) · Effective Channels K* (2602.03794)",
        "prerequisites": [
            "KLens Workbench running with `hybrid/minilm` (pure-CPU ONNX `MiniLM` + `DeBERTa-v3-xsmall` NLI).",
            "Sample dataset `samples/real_llm_debate_bitcoin.json` (`Multi-Agent-LLMs/DEBATE`, 7 rounds).",
        ],
        "step_instructions": {
            1: [
                "Open `samples/real_llm_debate_bitcoin.json` under `hybrid/minilm` and switch to **`Lens Plate (27) → integrity`**.",
                "Inspect the **Stance Source** badge (`NLI Auto Anchors`), Panel A's Evidence Saturation & ECP audit, Panel B's 4-way move breakdown (with 37% self-flip baseline reference), and Panel C's `(u, a)` Belief Engine map.",
            ],
            2: [
                "Switch the active lens to **`channels`**.",
                "Examine effective reasoning channels `K*(t)`, `K*/N_active` utilization, named perspective basis, and causal NNLS survival into final consensus.",
            ],
            3: [
                "Switch the active lens to **`geometry`**.",
                "Audit all 15 non-mutually-exclusive Layer-2 motion and subspace primitives, adaptive round-shuffled null `Z`-scores, room-level Polytope/Shear/Limit Cycle badges, and hatched `n/a` cells.",
            ],
        },
        "verify_notes": {
            1: "Integrity plate confirms active ONNX NLI stance scoring (not negation-blind SVD fallback), frames Panel A honestly as Evidence Saturation & ECP, and dims any low-`R²` (`<0.25`) fits into dashed ghosts.",
            2: "Channels plate displays collapsed LLM channel diversity (`K* ≈ 1.3–2.0`) alongside explicit encoder stamp and NNLS survival.",
            3: "Geometry plate separates computed active primitives from hatched `n/a` inapplicable descriptors cleanly.",
        },
        "troubleshooting": [
            "Supply an explicit `--proposition \"Bitcoin is purely digital\"` in Advanced Flags whenever you want Belief Engine NLI scored against a fixed hypothesis instead of auto-selected Round-1 opposing anchors.",
        ],
    },
    "06-counterfactual-steering-and-rerun": {
        "short_title": "06 · Counterfactual Steering (Z.npz) & Re-Run",
        "paper_basis": "Read-Only State Counterfactual (shortcut) · Non-Destructive Config Iteration · NNLS Conic Synthesis (narrative)",
        "prerequisites": [
            "KLens Workbench running with `hybrid/minilm · adaptive`.",
            "Sample dataset `samples/debate_bush_clinton_perot_1992.json`.",
        ],
        "step_instructions": {
            1: [
                "Open `samples/debate_bush_clinton_perot_1992.json` inside **`02 · Inspect & Playback`**.",
                "Expand **`Counterfactual Steering Simulator (--style shortcut)`**, set **Blend Strength α** to `0.50` and **Intervention Onset Round** to `R2`, and click **`Simulate Steering`**.",
                "Inspect the baseline (Sienna) vs. steered (Sage) norm overlay SVG and read `Baseline |λ₂| → Steered`, `T_cert`, `Terminal Norm Δ`, and elapsed milliseconds on read-only `Z.npz`.",
            ],
            2: [
                "Open **Config**, switch `--encoder` to `tfidf` and `--threshold-mode` to `fixed`, and click **`Re-Run w/ Config`** in the `02 · Inspect` toolbar.",
                "Confirm the **Session Run Tray** retains the baseline `hybrid/minilm` run pinned as **A** and pins the newly computed `tfidf` run as **B**.",
            ],
            3: [
                "Collapse the shortcut drawer, switch to **`Lens Plate (27)`**, and select **`narrative`**.",
                "Inspect Framing Anchors vs. Co-opted Conceders, catalyst bridge turns, and NNLS conic `sin(θ)` conclusion weights.",
            ],
        },
        "verify_notes": {
            1: "Counterfactual Steering returns in `<60 ms` (`read-only Z.npz`), lowering `|λ₂|`, tightening `T_cert`, and reducing terminal disagreement norm cleanly.",
            2: "**Re-Run w/ Config** creates a distinct run ID and auto-pins **A** (`hybrid/minilm`) vs. **B** (`tfidf`) in the Session Run Tray without overwriting Run A.",
            3: "Narrative plate renders asymmetric framing bars, opening agenda provenance, and NNLS conic synthesis cleanly.",
        },
        "troubleshooting": [
            "`shortcut` is a deterministic state-space sensitivity operator on cached `.Z.npz` embeddings, not an online LLM prompt-injection pass—it isolates geometric contraction sensitivity without LLM stochasticity.",
        ],
    },
    "07-comparative-ab-and-multi-run-matrix": {
        "short_title": "07 · Comparative A/B, Synced Diff & Session Matrix",
        "paper_basis": "Backbone-Invariant Centered K*_delta (2602.03794) · Controlled A/B Diffing · Multi-Run Session Matrix",
        "prerequisites": [
            "KLens Workbench open on tab **`03 · Compare`**.",
            "Bundled samples `debate_bush_clinton_perot_1992.json` and `debate_kennedy_nixon_1960.json`.",
        ],
        "step_instructions": {
            1: [
                "In **`03 · Compare`**, keep **Two Corpus Traces (A vs. B)** selected, pick *1992 Bush–Clinton–Perot* as Run A and *1960 Kennedy–Nixon* as Run B, enter display labels, and click **`Run Comparative Analysis`**.",
                "Inspect the 6 Delta KPI cards (`K*_delta`, `|λ₂|`, `T_cert`, `T_CK`, `RMS Spread`, `FCR`), Verdict banner, automatic **Epistemic Guards**, and toggle the **Aligned Trajectory Overlay** to **`|λ₂(t)|`**.",
            ],
            2: [
                "Scroll to **Synced Visual Diff**, switch the lens selector to **`paths`**, click **`◀ Prev`** to scrub both runs in lockstep, and expand **`Why Directed Paths for Side-by-Side Diff?`**.",
            ],
            3: [
                "Switch **Comparison Mode** to **`Same Trace · Two Configs`**, run `debate_bush_clinton_perot_1992.json` comparing `hybrid/minilm` (Config A) vs. `tfidf` (Config B), then scroll to the **Multi-Run Session Matrix** and click **`|λ₂| ↕`** to sort all session runs.",
            ],
        },
        "verify_notes": {
            1: "Delta KPI cards show signed deltas (`A → B`), Epistemic Guards flag any cast-size difference (`N_A = 7` vs. `N_B = 6`), and the overlay plots both traces on a shared round axis.",
            2: "Synced Visual Diff advances Run A and Run B plates synchronously (`Round 4 / 5`) with the lens's mathematical justification inline.",
            3: "Same-Trace Config Sweep populates both runs cleanly into the sortable Multi-Run Session Matrix with working **Export Matrix CSV** and **Export JSON** buttons.",
        },
        "troubleshooting": [
            "Use `--exclude-speakers` (e.g., `Jim Lehrer, Howard K. Smith`) whenever you want to compare candidate dynamics with moderators stripped identically from both runs.",
        ],
    },
    "08-calibration-and-epistemic-bedrock": {
        "short_title": "08 · Multi-Backbone Calibration & Epistemic Bedrock",
        "paper_basis": "Tier-1/2/3 Invariance (C4) · 3-Way Applicability (C1) · LOTO Causal Placebos (C2, guo2015_echo)",
        "prerequisites": [
            "KLens Workbench running with cached ONNX backbones `minilm` and `bge-base`.",
            "Tab **`04 · Calibrate`** and `samples/scotus_bruen_oral_argument.json`.",
        ],
        "step_instructions": {
            1: [
                "Open **`04 · Calibrate`**, uncheck `tfidf`, check **`minilm`** and **`bge-base`**, set **`--max-traces`** to `3`, expand **Advanced Calibration Options** (inspecting `--precision int8|fp32`, `--no-hybrid`, `--no-placebos`), and click **`Run Calibration & Render C4 Plate`**.",
                "Inspect the loaded-trace telemetry pills, cross-backbone agreement table (`minilm_vs_bge-base`), and inline **Plate C4 · Encoder Trade-Offs & Calibration Diagnostics** SVG.",
            ],
            2: [
                "Open `samples/scotus_bruen_oral_argument.json` from **`01 · Corpus & Ingest`**, switch to **`Lens Plate (27)`**, and select **`applicability` (`C1`)**.",
                "Verify the 3-way applicability conservation layout distinguishing `computed_active`, `sparse_zero`, and hatched Warm-Stone `not_applicable` (`n/a`) cells.",
            ],
            3: [
                "Switch the active lens from `applicability` to **`placebos` (`C2`)**.",
                "Inspect origin-stratified lag-echo rows (`t = 1..4`) alongside the Two-Axis `(Cohesion, Directionality)` Phase Plane and Q7 `α_95%` upper bound.",
            ],
        },
        "verify_notes": {
            1: "Multi-backbone calibration completes cleanly on local ONNX weights, reporting exact cross-backbone Spearman `ρ`, pass counts (`/13`), Tier-1 dense agreement (`/4`), and rendering Plate C4 inline with JSON & SVG downloads.",
            2: "Plate C1 enforces `computed_active + not_applicable + sparse_zero == M` with zero silent `0.00` imputation.",
            3: "Plate C2 renders origin-stratified rows and separates reversible topic Cohesion from causal directional peer uptake.",
        },
        "troubleshooting": [
            "Select `fp32` whenever running cross-backbone calibration so ONNX `int8` `DynamicQuantizeLinear` batch-coupling jitter (`max_diff ≈ 0.025`) is reduced to exact `0.0`.",
            "Raise `--max-traces` (or run `scripts/run_full_corpus_benchmark.py`) for full 975-trace statistical power.",
        ],
    },
    "09-14-paper-replications-and-monographs": {
        "short_title": "09 · 14-Paper Author Receipts & Plate R1 Ledger",
        "paper_basis": "Executable Author Validation Protocol (klens.replication.v1) · Plate R1 Evidence Ledger",
        "prerequisites": [
            "KLens Workbench open on tab **`05 · Replicate & Lineage`**.",
            "All canonical bundled sample transcripts present in `samples/`.",
        ],
        "step_instructions": {
            1: [
                "Locate **`2610.28285` (Dey & Marchetti — Conformal Koopman Certificates)** in **`05 · Replicate & Lineage`** and click **`Validate Receipt`**.",
                "Inspect the expanded live **Author Validation Receipt**: `PASS` badge, cryptographic `dataset_sha256` prefix, Observed-vs.-Expected assertion table, active Epistemic Guard badges, and collapsible Instrumented Metrics.",
            ],
            2: [
                "Scroll to the top of Panel `05`, switch Run Configuration to fast `tfidf` for a rapid full-suite pass (or keep `hybrid/minilm` for neural NLI), and click **`Replicate All (14)`**.",
                "Confirm the suite banner reports **`14/14 passed`**, inspect the **4 Foundational Lineages** rail, and verify **Download Manifest JSON**.",
            ],
            3: [
                "Inside the passing `2610.28285` receipt, click **`Evidence Ledger Plate`** to jump straight into **`02 · Inspect & Playback → Lens Plate (27) → replication_evidence`** with the justification drawer open.",
            ],
        },
        "verify_notes": {
            1: "Single-paper validation for `2610.28285` passes `100%` of checks with SHA-256 hash provenance, active Epistemic Guards, and downloadable `2610.28285.replication.json`.",
            2: "**Replicate All (14)** passes `14/14` primary papers cleanly with every paper card hydrated inline and `klens_replication_manifest.json` ready for download.",
            3: "Plate R1 (`replication_evidence`) displays cohort `PASS / PARTIAL / FAIL` verdicts alongside the explicit Source Paper Scope vs. KLens Original Extension credit boundary.",
        },
        "troubleshooting": [
            "Expand **Replication & Monograph Options** to switch from `fast` to `active_source` (test any paper's equations on your own transcript) or check `--with-receipt` to embed live verification checks inside any **Paper Monograph**.",
        ],
    },
    "10-diarizer-and-live-websocket-stream": {
        "short_title": "10 · 4-Track Diarizer & Live WebSocket Stream",
        "paper_basis": "4-Track Book Diarizer (klens ingest) · Strictly Causal <60ms StreamDelta Core · Proactive DISSENT Cards (2612.03780)",
        "prerequisites": [
            "KLens Workbench running (`klens ui` / `klens serve`) with RFC-6455 WebSocket enabled.",
        ],
        "step_instructions": {
            1: [
                "In **`01 · Corpus & Ingest`**, expand **`Upload Transcript or Diarize Raw Narrative`**, enter a title, paste a raw multi-character narrative/dialogue excerpt, and click **`Diarize (ingest)`** (`--backend rules`).",
                "Verify the diarized 4-track JSON populates the editor alongside exact turn count, speaker count, copyable `klens ingest` CLI, and **Download JSON**.",
            ],
            2: [
                "Open **`06 · Live Stream`**, set a session title, click **`Start & Connect WS Stream`**, and wait for `Connected to /api/v1/streams/...`.",
                "Push 6 diverse turns across `setting_anchor`, `character`, and `event_shock` tracks and watch `<60 ms` latency pills, Warmup phase (`genesis → ignition`), Spread, Novelty, and Basins update live.",
            ],
            3: [
                "Push 3 echoing low-novelty turns repeating an earlier claim across speakers.",
                "Observe rolling novelty drop and confirm a live proactive **`DISSENT Evidence Saturation Detected (2612.03780)`** intervention card appears immediately with its recommended counter-hypothesis prompt.",
            ],
        },
        "verify_notes": {
            1: "4-track diarizer separates narration, events, and character dialogue cleanly into structured KLens JSON with zero errors.",
            2: "Live WebSocket frames return in `<60 ms` (`~0.5–3 ms` typical), updating `Tier`, `Warmup`, `Spread`, `Novelty`, and `Basins` live.",
            3: "Echo turns drive rolling novelty down and immediately fire the proactive **DISSENT Evidence Saturation (`2612.03780`)** intervention card over WebSocket.",
        },
        "troubleshooting": [
            "If running behind a reverse proxy that blocks WebSockets, `workbench.js` automatically falls back to `POST /api/v1/streams/{id}/turns` HTTP streaming with identical `StreamDelta` payloads.",
        ],
    },
    "11-dynamical-basins-flow-and-3d-manifold-lenses": {
        "short_title": "11 · 3D Playback, Basins, Flow & Manifold Lenses",
        "paper_basis": "Boltzmann Potential Scaling · Koopman Basins (2608.05956) · Alluvial Flow, Footprints, Fields, Envelopes & Ribbons",
        "prerequisites": [
            "KLens Workbench running (`klens ui`) with `hybrid/minilm · adaptive`.",
            "Bundled `samples/debate_bush_clinton_perot_1992_full.json` (`137` turns, `10` rounds).",
        ],
        "step_instructions": {
            1: [
                "Open `samples/debate_bush_clinton_perot_1992_full.json` in **`3D Journey`** inside `02 · Inspect & Playback`.",
                "Open the **`Scale: Log`** popover inside the 3D Journey toolbar, toggle **`Linear`** vs. **`Log`** to compare potential depth equations live, and click **`▶ Play`** to animate causal deliberation playback across rounds.",
            ],
            2: [
                "Switch `02 · Inspect & Playback` to **`Lens Plate (27)`** and select **`basins`**.",
                "Inspect the Koopman phase-portrait vector streamlines, radial velocity curve `v_rad(r)`, and causal 1-step predicted vs. actual speaker displacement audit.",
            ],
            3: [
                "Cycle through **`flow`**, **`footprints`**, **`fields`**, **`envelopes`**, and **`ribbons`** to inspect Hungarian-matched alluvial faction streams, small-multiple speaker paths, and 3D concept field depth separation.",
            ],
        },
        "verify_notes": {
            1: "The Scale popover updates the live potential formula between Boltzmann `Log` and `Linear`, and **`▶ Play`** animates all 7 voices smoothly across rounds.",
            2: "`basins` renders converging vector streamlines, contractive area percentage, and causal 1-step displacement bars with zero JS/SVG errors.",
            3: "`flow`, `footprints`, `fields`, `envelopes`, and `ribbons` all render cleanly inline inside `Lens Plate (27)` (see Guide 14 for all 27 full-resolution plates).",
        },
        "troubleshooting": [
            "Inspect `fields` Panel D whenever two speakers appear close in 2D `(PC1, PC2)` shadow to verify their exact full-dimensional cosine separation.",
        ],
    },
    "12-spectral-telemetry-congruence-and-provenance-lenses": {
        "short_title": "12 · 2D Folio, Telemetry, Plate C3 & Plate C5",
        "paper_basis": "2D Folio Broadsheet · Operational Telemetry & Diagnostic · Bedrock C3 Congruence & C5 Provenance",
        "prerequisites": [
            "KLens Workbench running (`klens ui`) with `hybrid/minilm · adaptive`.",
            "Bundled `samples/debate_bush_clinton_perot_1992_full.json`.",
        ],
        "step_instructions": {
            1: [
                "Open `samples/debate_bush_clinton_perot_1992_full.json` directly on **`2D Folio`**.",
                "Inspect the Archival Cotton Broadsheet, Orrery constellation, solid vs. hollow `SOM+` voice glyphs, and chronological Round Tomograph quote ledger.",
            ],
            2: [
                "Switch to **`Lens Plate (27)`** and step through **`evolution`**, **`telemetry`**, and **`diagnostic`**.",
                "Audit the unit-disk spectral eigenvalues in `telemetry` and the executive consensus regime verdict + semantic synthesis in `diagnostic`.",
            ],
            3: [
                "Select **`congruence` (Plate C3)** to inspect Kriegeskorte RDM / Mantel cross-backbone congruence against the `3-seed RANDOM_NULL` ceiling, then switch to **`provenance` (Plate C5)** to inspect bundle schema provenance and applicable papers from the 14-paper canon.",
            ],
        },
        "verify_notes": {
            1: "2D Folio renders all 10 rounds bound to verbatim debate utterances with zero layout clipping or console errors.",
            2: "`evolution`, `telemetry`, and `diagnostic` display matching `|λ₂|`, `T_cert`, `K*`, and regime labels from the shared `.klens.json` bundle.",
            3: "Plates `C3` (`congruence`) and `C5` (`provenance`) render the mask-null ceiling audit and 14-paper research canon cleanly.",
        },
        "troubleshooting": [
            "Run `klens calibrate samples --backbones minilm bge-base --precision fp32` to populate live cross-backbone tables inside Plates `C3` and `C4`.",
        ],
    },
    "13-archival-monographs-and-dual-surface-compare": {
        "short_title": "13 · Archival Monographs, Videos & Dual 3D/2D Compare",
        "paper_basis": "Surface B Archival Monographs (Origin + 2610.28285) · 1080p Monograph MP4 Compiler · Dual 3D/2D Compare",
        "prerequisites": [
            "KLens Workbench running (`klens ui` / `klens serve`).",
            "`ffmpeg` and `rsvg-convert` available on `PATH` for native 1080p MP4 monograph compilation.",
        ],
        "step_instructions": {
            1: [
                "Open the live **KLens Origin & Research Evolution Monograph** via **`Origin Monograph`** in `05 · Replicate & Lineage` (or directly at `/api/v1/monograph/origin`).",
                "Scroll through its multi-beat embedded Archival SVG plates tracing KLens from Koopman/DeGroot foundations through 14 primary papers and Epistemic Bedrock `C1–C5`.",
            ],
            2: [
                "In **`05 · Replicate & Lineage`**, expand **Replication & Monograph Options**, check **`--with-receipt`**, and click **`Monograph`** on `2610.28285` (Dey & Marchetti).",
                "Verify the paper-scoped Surface B Monograph renders inline inside `02 · Inspect & Playback` with its live SHA-256 validation receipt embedded.",
            ],
            3: [
                "Switch to **`03 · Compare`**, run *1992 Bush–Clinton–Perot* vs. *1960 Kennedy–Nixon*, and click **`Dual 3D Journey`** and **`Dual 2D Folio`** in **Synced Visual Diff** to inspect both deliberations side by side in live interactive viewports.",
            ],
        },
        "verify_notes": {
            1: "Origin Monograph loads with all embedded Archival SVG figures and zero network/CDN dependencies.",
            2: "Paper Monograph (`2610.28285`, `--with-receipt`) renders inline inside `02 · Inspect & Playback` with Theorem 1 / Corollary 1 plates and verified receipt provenance.",
            3: "**Dual 3D Journey** and **Dual 2D Folio** mount 2 independent live interactive iframes side by side (`dual_surface_iframes = 2`), plus 3 native 1080p compiled Monograph MP4 videos are playable directly below.",
        },
        "troubleshooting": [
            "Generate standalone 1080p MP4 monograph videos headlessly anytime via `klens monograph origin --video out/origin.mp4` or `klens monograph 2610.28285 --with-receipt --video out/2610.mp4`.",
        ],
    },
}


def fmt_bytes(n: int) -> str:
    if n >= 1024 * 1024:
        return f"{n / (1024 * 1024):.2f} MB"
    return f"{n / 1024:.0f} KB"


def format_measurement_value(v: Any) -> str:
    if isinstance(v, float):
        return f"{v:.4f}"
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "n/a"
    return str(v)


def render_inline_md(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    return escaped


def key_reading_for_guide(wt: dict[str, Any]) -> str:
    slug = wt["slug"]
    m = wt.get("measurements", {})
    if slug == "01-workbench-corpus-config-and-demo":
        return f"`{m.get('config_pill', 'hybrid/minilm')}` · Demo `|λ₂|={format_measurement_value(m.get('demo_lambda_2'))}` · `K*={format_measurement_value(m.get('demo_k_star'))}`"
    if slug == "02-3d-journey-and-2d-folio-surfaces":
        return f"`{m.get('speakers')} voices · {m.get('rounds')}r` · `|λ₂|={format_measurement_value(m.get('lambda_2'))}` · `T_cert={m.get('t_cert')}r`"
    if slug == "03-triad-dissent-and-procedural-chairs":
        return f"Adv `|λ₂|={format_measurement_value(m.get('adv_lambda_2'))}` (`✦`) · FDA `{m.get('fda_speakers')} speakers` (`✧` chair split)"
    if slug == "04-conformal-certification-and-spectral-rigor":
        return f"`{m.get('config_pill', 'Split-CP')}` · `|λ₂|={format_measurement_value(m.get('lambda_2'))}` · `T_CK={format_measurement_value(m.get('t_ck'))}`"
    if slug == "05-integrity-belief-engine-and-nli-stance":
        return f"Hybrid NLI · `|λ₂|={format_measurement_value(m.get('lambda_2'))}` · `K*={format_measurement_value(m.get('k_star'))}` · `FCR={format_measurement_value(m.get('false_consensus_risk'))}`"
    if slug == "06-counterfactual-steering-and-rerun":
        return f"`α={format_measurement_value(m.get('blend_alpha'))}` · `|λ₂| {format_measurement_value(m.get('base_lambda_2'))}→{format_measurement_value(m.get('steered_lambda_2'))}` · `−{format_measurement_value(m.get('terminal_reduction_pct'))}%` (`{format_measurement_value(m.get('shortcut_elapsed_ms'))} ms`)"
    if slug == "07-comparative-ab-and-multi-run-matrix":
        return f"`ΔK*_delta={format_measurement_value(m.get('ab_delta_k_delta'))}` · `{m.get('synced_round_label')}` · Matrix `{m.get('matrix_rows')} runs`"
    if slug == "08-calibration-and-epistemic-bedrock":
        return f"`{m.get('cross_pair')}` · `{m.get('cross_pass_13')}/13` (`ρ={m.get('cross_mean_rho_13')}`, `T1={m.get('cross_tier1_4')}/4`) + Plates `C1/C2/C4`"
    if slug == "09-14-paper-replications-and-monographs":
        return f"`2610.28285` `PASS ({m.get('paper_2610_checks')})` · Full Suite **`{m.get('suite_passed')}`** + Plate `R1`"
    if slug == "10-diarizer-and-live-websocket-stream":
        return f"Diarized `{m.get('diarized_turns')} turns / {m.get('diarized_speakers')} voices` · Live WS `{m.get('intervention_cards_fired')} DISSENT card(s)`"
    if slug == "11-dynamical-basins-flow-and-3d-manifold-lenses":
        return f"`{m.get('scale_control', 'Scale: Log')}` · 3D Playback + `basins, flow, footprints, fields, envelopes, ribbons`"
    if slug == "12-spectral-telemetry-congruence-and-provenance-lenses":
        return f"2D Folio + `evolution, telemetry, diagnostic, congruence (C3), provenance (C5)`"
    if slug == "13-archival-monographs-and-dual-surface-compare":
        return f"Origin Monograph (`{m.get('origin_embedded_svgs')} SVGs`) · `2610.28285` Receipt · `{m.get('dual_surface_iframes')}x` Dual 3D/2D"
    return "Verified live"


def guides_for_source(source_id: str) -> list[str]:
    return [slug for slug, sids in GUIDE_SOURCE_IDS.items() if source_id in sids]


def render_sources_md(slug: str) -> str:
    sids = GUIDE_SOURCE_IDS.get(slug, [])
    if not sids:
        return ""
    lines = ["## Original Source Research & References", ""]
    for sid in sids:
        src = SOURCES_BY_ID.get(sid)
        if not src:
            continue
        if src["url"]:
            lines.append(
                f"- **[{src['title']}]({src['url']})** — {src['authors']} (`{src['venue']}`) · Modules: `{', '.join(src['modules'])}`"
            )
        else:
            lines.append(
                f"- **{src['title']}** — {src['authors']} (`{src['venue']}`) · Modules: `{', '.join(src['modules'])}`"
            )
    lines.append("- Complete 36-reference bibliography & credit boundaries: [`docs/REFERENCES.md`](../../docs/REFERENCES.md) · [`REFERENCES.bib`](../../REFERENCES.bib)")
    lines.append("")
    return "\n".join(lines)


def render_sources_html(slug: str) -> str:
    sids = GUIDE_SOURCE_IDS.get(slug, [])
    if not sids:
        return ""
    items: list[str] = []
    for sid in sids:
        src = SOURCES_BY_ID.get(sid)
        if not src:
            continue
        title_html = (
            f'<a class="source-title" href="{html.escape(src["url"])}" target="_blank" rel="noopener">{html.escape(src["title"])} ↗</a>'
            if src["url"]
            else f'<span class="source-title">{html.escape(src["title"])}</span>'
        )
        mods = ", ".join(src["modules"])
        items.append(
            f'<li class="source-item">{title_html}'
            f'<span class="source-meta">{html.escape(src["authors"])}</span>'
            f'<span class="source-pill">{html.escape(src["venue"])}</span>'
            f'<span class="source-pill local-pill">{html.escape(mods)}</span></li>'
        )
    return f"""
      <section class="sources-box" aria-label="Original source research">
        <div class="sources-head">
          <span class="badge-sources">ORIGINAL SOURCE RESEARCH &amp; LINEAGES</span>
          <a class="mono-link" href="../docs/REFERENCES.md">Full Bibliography (36 works) →</a>
        </div>
        <ul class="sources-list">{"".join(items)}</ul>
      </section>
    """


def guide_title_for_slug(slug: str) -> str:
    if slug in GUIDE_METADATA:
        return GUIDE_METADATA[slug]["short_title"]
    if slug == ATLAS_SLUG:
        return "14 · Complete 27-Lens Visual Atlas"
    return "15 · Automated CLI, Batch Benchmarks & Verification"


def build_home_md(manifest: dict[str, Any], visuals: dict[str, Any]) -> str:
    walkthroughs = manifest["walkthroughs"]
    lenses = visuals.get("lenses", [])
    monograph_videos = visuals.get("monographVideos", [])
    lines: list[str] = [
        "# KLens Koopman Spectral Consensus Observatory — Manual Reproduction Wiki",
        "",
        "Step-by-step manual reproduction guides for the **KLens Unified Research Workbench & Archival Observatory**. Every walkthrough below was executed live in Chromium against the real `klens serve` backend, recorded at `1440×900` (H.264 MP4), captured with full-viewport step screenshots, and verified with **2× Lanczos zoomed crops**—paired with **all 27 full-resolution Archival Observatory lens plates** and **3 native 1080p Archival Monograph MP4 videos**—with **0 console errors, 0 page errors, and 0 HTTP 4xx/5xx errors**.",
        "",
        "> **Interactive Offline Reader:** Open [`wiki/index.html`](index.html) directly in any browser for sidebar navigation, Archival Cotton Daylight / Dusk Folio theming, inline H.264 video playback across all playbooks & guides, the interactive **27-Lens Visual Atlas**, the **1080p Monograph Video Theater**, side-by-side step + 2× zoom cards, and click-to-zoom lightbox inspection.",
        "",
        "## Quickstart (Unified Research Workbench & CLI)",
        "",
        "```bash",
        "# 1. Install KLens + pure-CPU ONNX semantic/NLI encoders (MiniLM + DeBERTa-v3-xsmall)",
        "pip install -e \".[semantic]\"",
        "",
        "# 2. Launch the Unified Research Workbench in your browser (http://127.0.0.1:8765)",
        "klens ui",
        "",
        "# 3. Direct-launch a transcript or run headless CLI equivalents",
        "klens ui samples/debate_bush_clinton_perot_1992_full.json",
        "klens demo",
        "klens run samples/debate_bush_clinton_perot_1992_full.json --calibration-dir samples --conformal-csv",
        "klens compare samples/debate_bush_clinton_perot_1992.json samples/debate_kennedy_nixon_1960.json",
        "klens calibrate samples --backbones minilm bge-base --precision fp32 --plot out/cal_c4.svg",
        "klens replicate all --mode fast --out-dir out/replications",
        "klens monograph origin --html out/origin.html --video out/origin.mp4",
        "```",
        "",
        "Open `http://127.0.0.1:8765` in your browser and follow any playbook (`P0–P6`), recorded walkthrough (`01–13`), **Complete 27-Lens Visual Atlas (`14`)**, or **CLI Reference (`15`)** below.",
        "",
        "## Native 1080p Archival Monograph Video Theater",
        "",
        "Compiled directly by KLens's Surface B video engine (`klens monograph ... --video` via headless SVG + `rsvg-convert` + `ffmpeg`):",
        "",
        "| Monograph Video | Resolution & Duration | Slides | CLI Equivalent | Direct MP4 |",
        "|---|---|---|---|---|",
    ]
    for mv in monograph_videos:
        lines.append(
            f"| **{mv['title']}** | `{mv['width']}×{mv['height']} · {mv['durationSec']}s` | `{mv['slideCount']}` | `{mv['cli']}` | [MP4 ({fmt_bytes(mv['bytes'])})](media/monographs/{mv['video']}) |"
        )

    lines.extend([
        "",
        "## Practical Task Playbooks (Start Here: P0 → P6)",
        "",
        "Task-first how-to workflows—each with an embedded walkthrough video and step-by-step live captures—progressing from preflight launch and the 6-agent reference demo (`P0`) through corpus search & 4-track diarization (`P1`), multi-surface 3D Journey / 2D Folio / 27-lens exploration (`P2`), Geometric Triad / Split CP / Integrity auditing (`P3`), read-only `Z.npz` counterfactual steering & publication exports (`P4`), comparative A/B & Multi-Run Session Matrix (`P5`), and multi-backbone calibration, 14-paper Author Validation Receipts, and live `<60ms` WebSocket streaming (`P6`).",
        "",
        "| Stage | Playbook | Goal | Primary Surface(s) |",
        "|---|---|---|---|",
    ])
    for pb in PLAYBOOKS:
        lines.append(
            f"| `{pb['id']}` | [{pb['short_title']}](playbooks/{pb['slug']}.md) | {pb['goal']} | {pb['surface']} |"
        )

    lines.extend([
        "",
        "## Recorded Research & Feature Walkthroughs (01–15)",
        "",
        "| # | Walkthrough Guide | Runtime / Corpus | Key Verified Reading | Video / Atlas |",
        "|---|---|---|---|---|",
    ])
    for idx, wt in enumerate(walkthroughs, start=1):
        slug = wt["slug"]
        meta = GUIDE_METADATA[slug]
        lines.append(
            f"| {idx:02d} | [{meta['short_title']}](guides/{slug}.md) | `{wt['runtime']}` | {key_reading_for_guide(wt)} | [MP4 ({fmt_bytes(wt['videoBytes'])})](media/{slug}/{wt['video']}) |"
        )
    lines.append(
        f"| 14 | [14 · Complete 27-Lens Visual Atlas](guides/{ATLAS_SLUG}.md) | `ALL_SVG_STYLES ({len(lenses)} plates · 1500px)` | Every Tier-A (`21`), Epistemic Bedrock (`C1–C5`), and Replication Ledger (`R1`) plate rendered live | [{len(lenses)} PNGs](guides/{ATLAS_SLUG}.md) |"
    )
    lines.append(
        f"| 15 | [15 · Automated CLI, Batch Benchmarks & Verification](guides/{CLI_SLUG}.md) | `klens` CLI · 975-trace / 286-phil / Rosetta · `pytest` | Full CLI parity, SHA-256 receipt verification & automated test suites | CLI |"
    )

    lines.extend([
        "",
        "## Original Source Research & Literature Index (14 Primary Papers + 4 Classical Lineages)",
        "",
        "Every walkthrough links directly back to the original peer-reviewed papers, preprints, and classical foundational lineages implemented in KLens while maintaining a strict credit boundary with KLens's original contributions (see [`docs/REFERENCES.md`](../docs/REFERENCES.md) and [`REFERENCES.bib`](../REFERENCES.bib)):",
        "",
        "| Paper / Lineage | Authors | Source / Venue | Modules | Guides |",
        "|---|---|---|---|---|",
    ])
    for src in RESEARCH_SOURCES:
        g_slugs = guides_for_source(src["id"])
        g_links = ", ".join(
            f"[{s.split('-')[0]}](guides/{s}.md)" for s in g_slugs
        ) if g_slugs else "—"
        venue_link = f"[{src['venue']}]({src['url']})" if src["url"] else src["venue"]
        mods = ", ".join(f"`{m}`" for m in src["modules"])
        lines.append(
            f"| **{src['title']}** | {src['authors']} | {venue_link} | {mods} | {g_links} |"
        )

    lines.extend([
        "",
        "### KLens Original Scientific & Systems Contributions",
        "",
    ])
    for contrib in KLENS_ORIGINAL_CONTRIBUTIONS:
        lines.append(f"- {contrib}")

    lines.extend([
        "",
        "## Bugs Found & Fixed During Live Walkthroughs",
        "",
        f"Executing every manual reproduction step end-to-end surfaced **{len(BUGS_FIXED)} real product bugs** in the Workbench HTML surface. Each defect was fixed at the root cause and re-verified on live Chromium recordings.",
        "",
        "| Bug | Area | Files | Root Cause / Symptom | Fix & Verification |",
        "|---|---|---|---|---|",
    ])
    for b in BUGS_FIXED:
        lines.append(
            f"| **{b['id']}** | {b['area']} | `{b['files']}` | {b['symptom']} | {b['fix']} *Verified:* {b['verified']} |"
        )

    total_steps = sum(len(w["steps"]) for w in walkthroughs)
    total_zooms = sum(sum(len(s["zooms"]) for s in w["steps"]) for w in walkthroughs)
    lines.extend([
        "",
        "## Live UI Verification Summary",
        "",
        f"All **{len(walkthroughs)} live walkthroughs** (**{total_steps} full-viewport `1440×900` steps**, **{total_zooms} 2× Lanczos zoom crops**, **{len(walkthroughs)} H.264 MP4 videos**) were executed end-to-end in Chromium against `klens serve` with **0 console errors, 0 page errors, and 0 HTTP 4xx/5xx errors**:",
        "",
        "- **Tabs `01–06` Complete Coverage:** `01 · Corpus & Ingest` (domain/search filter + 4-track diarizer), `02 · Inspect & Playback` (`3D Journey`, `2D Folio`, `Lens Plate (27)`, `Observatory`, Counterfactual Steering on read-only `Z.npz`, Re-Run w/ Config, and `Exports ▾`), `03 · Compare` (Two Traces, Same Trace · Two Configs, Synced 27-Lens Scrubber, Multi-Run Session Matrix), `04 · Calibrate` (live `minilm + bge-base` ONNX + inline Plate `C4`), `05 · Replicate & Lineage` (`14/14` passing Author Validation Receipts + Plate `R1`), and `06 · Live Stream` (`<60ms` RFC-6455 WebSocket + proactive DISSENT intervention cards).",
        "",
        "## Rebuilding Media & Wiki",
        "",
        "```bash",
        "# Re-render all 27 Archival lens plates and 3 native 1080p monograph videos",
        "HF_HUB_OFFLINE=1 .venv/bin/python scripts/generate_wiki_visuals.py",
        "",
        "# Re-record all 13 live Chromium walkthrough videos, step PNGs, and 2x Lanczos zoom crops",
        "NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost node scripts/record_wiki_walkthroughs.mjs",
        "",
        "# Regenerate Home.md, P0-P6 playbooks, 01-15 guides, and interactive wiki/index.html",
        ".venv/bin/python scripts/build_wiki.py",
        "```",
        "",
        f"*Generated from [`wiki/media/walkthroughs_manifest.json`](media/walkthroughs_manifest.json) (KLens v{manifest.get('klensVersion', '0.2.0')} · recorded `{manifest.get('generatedAt', '')}`).*",
    ])
    return "\n".join(lines) + "\n"


def build_playbook_md(p_idx: int) -> str:
    pb = PLAYBOOKS[p_idx]
    prev_link = (
        f"[← {PLAYBOOKS[p_idx - 1]['short_title']}]({PLAYBOOKS[p_idx - 1]['slug']}.md)"
        if p_idx > 0
        else "[← Wiki Home](../Home.md)"
    )
    next_link = (
        f"[{PLAYBOOKS[p_idx + 1]['short_title']} →]({PLAYBOOKS[p_idx + 1]['slug']}.md)"
        if p_idx + 1 < len(PLAYBOOKS)
        else "[01 · Corpus Atlas, CLI Config & 6-Agent Demo →](../guides/01-workbench-corpus-config-and-demo.md)"
    )
    nav = f"{prev_link} · [Wiki Home](../Home.md) · [Interactive HTML Reader](../index.html#{pb['slug']}) · {next_link}"

    lines: list[str] = [
        f"# {pb['short_title']}",
        "",
        nav,
        "",
        f"**Stage:** {pb['tier']}  ",
        f"**Surface(s):** {pb['surface']}  ",
        f"**Goal:** {pb['goal']}",
        "",
    ]
    if pb.get("video"):
        lines.extend([
            "## Walkthrough Video",
            "",
            f'<video src="../{pb["video"]}" poster="../{pb.get("video_poster", pb["thumb"])}" controls preload="metadata" width="100%"></video>',
            "",
            f"*{pb.get('video_label', pb['short_title'])}* · [Open MP4](../{pb['video']})",
            "",
        ])
    lines.extend(["---", ""])
    for beat in pb["beats"]:
        lines.append(f"## {beat['beat']}")
        lines.append("")
        for i, act in enumerate(beat["actions"], start=1):
            lines.append(f"{i}. {act}")
        lines.append("")
        lines.append(f"![{beat['beat']}](../{beat['image']})")
        lines.append("")
        lines.append(f"*{beat['caption']}*")
        lines.append("")

    lines.extend([
        "---",
        "",
        "## Verification & Sanity Check",
        "",
        f"> **Sanity & Falsification Check:** {pb['negative_control']}",
        "",
        "## Related Recorded Walkthrough Videos",
        "",
    ])
    for rel in pb["related_guides"]:
        title = guide_title_for_slug(rel)
        lines.append(f"- [{title}](../guides/{rel}.md)")
    lines.extend(["", "---", "", nav, ""])
    return "\n".join(lines)


def build_walkthrough_md(idx: int, walkthroughs: list[dict[str, Any]], visuals: dict[str, Any]) -> str:
    wt = walkthroughs[idx]
    slug = wt["slug"]
    meta = GUIDE_METADATA[slug]
    expl = GUIDE_EXPLANATIONS[slug]

    prev_link = (
        f"[← {GUIDE_METADATA[walkthroughs[idx - 1]['slug']]['short_title']}]({walkthroughs[idx - 1]['slug']}.md)"
        if idx > 0
        else "[← Home](../Home.md)"
    )
    next_link = (
        f"[{GUIDE_METADATA[walkthroughs[idx + 1]['slug']]['short_title']} →]({walkthroughs[idx + 1]['slug']}.md)"
        if idx + 1 < len(walkthroughs)
        else f"[14 · Complete 27-Lens Visual Atlas →]({ATLAS_SLUG}.md)"
    )
    nav = f"{prev_link} | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#{slug}) | {next_link}"

    lines: list[str] = [
        f"# {meta['short_title']}",
        "",
        nav,
        "",
        f"**Full Title:** {wt['title']}  ",
        f"**Runtime / Dataset:** `{wt['runtime']}`  ",
        f"**Research Basis:** {meta['paper_basis']}  ",
        f"**Recorded Walkthrough Video:** [`{wt['video']}`](../media/{slug}/{wt['video']}) ({fmt_bytes(wt['videoBytes'])}, `1440×900` H.264)",
        "",
        "## Prerequisites",
        "",
    ]
    for p in meta["prerequisites"]:
        lines.append(f"- {p}")

    lines.extend([
        "",
        "## Walkthrough Video",
        "",
        f'<video src="../media/{slug}/{wt["video"]}" controls preload="metadata" width="100%"></video>',
        "",
        f"*Direct link:* [Open `{wt['video']}`](../media/{slug}/{wt['video']})",
        "",
        render_sources_md(slug),
        "## What This Study Tests (Plain-English Intuition)",
        "",
        expl["plain_english"],
        "",
        "## Why the Math Works (Mechanism & Formula Breakdown)",
        "",
    ])
    for item in expl["why_the_math_works"]:
        lines.append(f"- {item}")

    lines.extend(["", "## How to Read the Visual Evidence", ""])
    for item in expl["how_to_read_output"]:
        lines.append(f"- {item}")

    lines.extend([
        "",
        "## What Would Falsify This Result",
        "",
        f"> {expl['falsification']}",
        "",
        "## Verified Readings Summary",
        "",
        "| Metric | Measured Value |",
        "|---|---|",
    ])
    for k, v in wt["measurements"].items():
        lines.append(f"| `{k}` | `{format_measurement_value(v)}` |")

    lines.extend(["", "## Step-by-Step Manual Reproduction", ""])
    for step in wt["steps"]:
        snum = step["step"]
        lines.append(f"### Step {snum}: {step['label']}")
        lines.append("")
        for i, act in enumerate(meta["step_instructions"].get(snum, []), start=1):
            lines.append(f"{i}. {act}")
        lines.append("")
        lines.append(f"**Full-Viewport Capture (`{step['screenshot']}`):**")
        lines.append("")
        lines.append(f"![Step {snum}: {step['label']}](../media/{slug}/{step['screenshot']})")
        lines.append("")
        for z in step["zooms"]:
            lines.append(f"#### Zoomed Verification Reading (2×): {z['title']}")
            lines.append("")
            lines.append(f"![{z['title']}](../media/{slug}/{z['file']})")
            lines.append("")
            lines.append(f"> {z['caption']}")
            lines.append("")
        verify_note = meta["verify_notes"].get(snum, "")
        if verify_note:
            lines.append(f"**How to Verify Your Reading:** {verify_note}")
            lines.append("")

    if slug == "13-archival-monographs-and-dual-surface-compare" and visuals.get("monographVideos"):
        lines.extend(["## Compiled Native 1080p Archival Monograph MP4 Videos", ""])
        for mv in visuals["monographVideos"]:
            lines.extend([
                f"### {mv['title']}",
                "",
                f"{mv['description']} (`{mv['width']}×{mv['height']}` · `{mv['durationSec']}s` · `{mv['slideCount']}` slides · `{fmt_bytes(mv['bytes'])}`)",
                "",
                f'<video src="../media/monographs/{mv["video"]}" poster="../media/monographs/{mv["poster"]}" controls preload="metadata" width="100%"></video>',
                "",
                f"```bash\n{mv['cli']}\n```",
                "",
            ])

    lines.extend(["## Notes & Troubleshooting", ""])
    for n in meta["troubleshooting"]:
        lines.append(f"- {n}")
    lines.extend(["", "---", "", nav, ""])
    return "\n".join(lines)


def build_lens_atlas_md(walkthroughs: list[dict[str, Any]], visuals: dict[str, Any]) -> str:
    last_wt = walkthroughs[-1]
    prev_link = f"[← {GUIDE_METADATA[last_wt['slug']]['short_title']}]({last_wt['slug']}.md)"
    next_link = f"[15 · Automated CLI, Batch Benchmarks & Verification →]({CLI_SLUG}.md)"
    nav = f"{prev_link} | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#{ATLAS_SLUG}) | {next_link}"
    expl = GUIDE_EXPLANATIONS[ATLAS_SLUG]
    lenses = visuals.get("lenses", [])

    lines = [
        "# 14 · Complete 27-Lens Visual Atlas",
        "",
        nav,
        "",
        "**Full Title:** All 27 Archival Observatory Plates Rendered Live (`21` Tier-A + `C1–C5` Epistemic Bedrock + Plate `R1`)  ",
        "**Renderer:** Deterministic Headless SVG (`src/klens/ui_assets/headless_render.mjs`) + `rsvg-convert` (`1500px` wide PNGs)",
        "",
        render_sources_md(ATLAS_SLUG),
        "## Overview",
        "",
        expl["plain_english"],
        "",
        "| # | Style ID | Plate Title | Family | Dataset & Config | Live Walkthrough |",
        "|---|---|---|---|---|---|",
    ]
    for ln in lenses:
        g_slug = ln["guide"]
        lines.append(
            f"| {ln['index']:02d} | `{ln['id']}` | {ln['title']} | {ln['family']} | `{ln['dataset']}` (`{ln['config']}`) | [{g_slug.split('-')[0]}]({g_slug}.md) |"
        )
    lines.append("")

    for ln in lenses:
        papers_str = ", ".join(f"`{p}`" for p in ln.get("papers", [])) or "KLens Core"
        lines.extend([
            f"## {ln['index']:02d} · `{ln['id']}` — {ln['title']}",
            "",
            f"**Family:** {ln['family']} · **Dataset:** `{ln['dataset']}` (`{ln['config']}`) · **Papers:** {papers_str}  ",
            f"**Mathematical Invariant:** {ln['invariant']}  ",
            f"**Visual Channels:** {ln['visual_channels']}  ",
            f"**Known Blind Spots:** {ln['blind_spots']}",
            "",
            f"![{ln['index']:02d} · {ln['title']}](../media/lenses/{ln['file']})",
            "",
            f"```bash\n{ln['cli']}\n```",
            "",
        ])

    lines.extend(["---", "", nav, ""])
    return "\n".join(lines)


def build_cli_guide_md(walkthroughs: list[dict[str, Any]]) -> str:
    prev_link = f"[← 14 · Complete 27-Lens Visual Atlas]({ATLAS_SLUG}.md)"
    nav = f"{prev_link} | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#{CLI_SLUG})"
    expl = GUIDE_EXPLANATIONS[CLI_SLUG]
    lines = [
        "# 15 · Automated CLI, Batch Benchmarks & Verification",
        "",
        nav,
        "",
        "**Full Title:** Headless KLens CLI Equivalents, Batch Corpus Benchmarks, SHA-256 Receipt Audits & Wiki Rebuild  ",
        "**Research Basis:** 1:1 Workbench ↔ CLI Parity · 975-Trace / 286-Philosophical / 4-Language Rosetta Benchmarks · `pytest`",
        "",
        render_sources_md("11-automated-cli-benchmarks-and-verification"),
        "## What This Guide Covers",
        "",
        expl["plain_english"],
        "",
        "## 1. Launch Workbench & Direct Surface Open",
        "",
        "```bash",
        "# Unified Research Workbench (default http://127.0.0.1:8765)",
        "klens ui",
        "",
        "# Open a transcript directly on 3D Journey or 2D Folio (Dusk Folio theme)",
        "klens ui samples/debate_bush_clinton_perot_1992_full.json",
        "klens ui samples/scotus_trump_v_us_2024.json --surface folio --ui-theme dusk",
        "",
        "# Headless REST / SSE / RFC-6455 WebSocket API server",
        "klens serve --host 127.0.0.1 --port 8765 --corpus-dir samples",
        "```",
        "",
        "## 2. Single-Trace Analysis, Split CP & Exports (`klens run` / `klens plot`)",
        "",
        "```bash",
        "# Instant 6-agent reference debate sanity check",
        "klens demo",
        "",
        "# Full Split CP analysis with Conformal CSV, bundle, and read-only Z.npz sidecar",
        "klens run samples/debate_bush_clinton_perot_1992_full.json \\",
        "  --encoder hybrid --backbone minilm --threshold-mode adaptive \\",
        "  --calibration-dir samples --conformal-csv \\",
        "  -o out/debate_1992.csv --bundle out/debate_1992.klens.json --z-sidecar out/debate_1992.Z.npz",
        "",
        "# Export zero-CDN offline 3D Journey / 2D Folio HTML or any of the 27 Archival SVG/PNG/PDF plates",
        "klens plot samples/debate_bush_clinton_perot_1992_full.json --html out/debate_1992_journey.html",
        "klens plot samples/scotus_trump_v_us_2024.json --style triad --theme folio -o out/scotus_triad.svg",
        "klens plot samples/real_llm_debate_bitcoin.json --style integrity --theme folio_dusk -o out/bitcoin_integrity.png",
        "```",
        "",
        "## 3. Comparative A/B, 4-Track Diarizer & Multi-Backbone Calibration",
        "",
        "```bash",
        "# Controlled K-Channels A/B comparison",
        "klens compare samples/debate_bush_clinton_perot_1992.json samples/debate_kennedy_nixon_1960.json \\",
        "  --encoder hybrid --backbone minilm --json out/compare_1992_vs_1960.json",
        "",
        "# 4-track book / screenplay diarizer",
        "klens ingest my_novel.txt --backend rules --turns-per-round 12 --max-speakers 16 -o out/my_novel.json",
        "",
        "# Multi-backbone corpus calibration + inline Plate C4 SVG",
        "klens calibrate samples --backbones minilm bge-base --precision fp32 \\",
        "  -o out/cal_cross_backbone.json --plot out/cal_c4.svg",
        "```",
        "",
        "## 4. 14-Paper Replications, SHA-256 Receipt Audits & Monographs",
        "",
        "```bash",
        "# Run all 14 primary paper replications and emit .replication.json receipts",
        "klens replicate all --mode fast --out-dir out/replications",
        "",
        "# Replicate a single paper on its canonical dataset or a custom transcript",
        "klens replicate 2610.28285 --mode fast --out-dir out/replications",
        "klens replicate 2608.05956 --mode active_source --input samples/debate_bush_clinton_perot_1992.json",
        "",
        "# Export verified 36-reference bibliography & compile Archival Monographs + 1080p MP4",
        "klens references --format bibtex",
        "klens monograph 2610.28285 --with-receipt --html out/monograph_2610_28285.html --video out/monograph_2610_28285.mp4",
        "klens monograph origin --html out/origin.html --video out/origin.mp4",
        "```",
        "",
        "## 5. Automated Test Suites, Batch Benchmarks & Wiki Rebuild",
        "",
        "```bash",
        "# Verify all 14 paper replications, live Workbench API, 3D Journey & 2D Folio suites",
        "pytest -v tests/test_references.py tests/test_api.py tests/test_journey_ui.py tests/test_folio_ui.py",
        "",
        "# Full-corpus multi-backbone, philosophical, and 4-language Rosetta Stone benchmark runners",
        "python scripts/run_full_corpus_benchmark.py",
        "python scripts/run_philosophical_benchmark.py",
        "python scripts/run_rosetta_and_calibration.py",
        "",
        "# Re-render all 27 Archival plates, 3 monograph videos, and 13 live Chromium walkthroughs",
        "HF_HUB_OFFLINE=1 .venv/bin/python scripts/generate_wiki_visuals.py",
        "NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost node scripts/record_wiki_walkthroughs.mjs",
        ".venv/bin/python scripts/build_wiki.py",
        "```",
        "",
        "---",
        "",
        nav,
        "",
    ]
    return "\n".join(lines)


def build_index_html(manifest: dict[str, Any], visuals: dict[str, Any]) -> str:
    walkthroughs = manifest["walkthroughs"]
    lenses = visuals.get("lenses", [])
    monograph_videos = visuals.get("monographVideos", [])
    atlas_slug = ATLAS_SLUG
    cli_slug = CLI_SLUG
    playbook_slugs = [pb["slug"] for pb in PLAYBOOKS]
    wt_slugs = [w["slug"] for w in walkthroughs]
    page_order = ["home", *playbook_slugs, *wt_slugs, atlas_slug, cli_slug]

    total_steps = sum(len(w["steps"]) for w in walkthroughs)
    total_zooms = sum(sum(len(s["zooms"]) for s in w["steps"]) for w in walkthroughs)
    total_videos = len(walkthroughs) + len(monograph_videos)

    sidebar_items: list[str] = [
        '<button type="button" class="nav-item active" data-page="home">'
        '<span class="nav-num">00</span><span class="nav-label">Overview &amp; Video Theater</span>'
        '<span class="nav-badge">HOME</span></button>',
        '<div class="nav-group-label">Practical Playbooks (P0–P6)</div>',
    ]
    for pb in PLAYBOOKS:
        short_label = pb["short_title"].split("·", 1)[1].strip() if "·" in pb["short_title"] else pb["short_title"]
        sidebar_items.append(
            f'<button type="button" class="nav-item" data-page="{html.escape(pb["slug"])}">'
            f'<span class="nav-num">{html.escape(pb["id"])}</span>'
            f'<span class="nav-label">{html.escape(short_label)}</span>'
            f'<span class="nav-badge">{len(pb["beats"])}s</span></button>'
        )
    sidebar_items.append('<div class="nav-group-label">Recorded Walkthroughs (01–15)</div>')
    for idx, wt in enumerate(walkthroughs, start=1):
        slug = wt["slug"]
        meta = GUIDE_METADATA[slug]
        short_label = meta["short_title"].split("·", 1)[1].strip() if "·" in meta["short_title"] else meta["short_title"]
        sidebar_items.append(
            f'<button type="button" class="nav-item" data-page="{html.escape(slug)}">'
            f'<span class="nav-num">{idx:02d}</span>'
            f'<span class="nav-label">{html.escape(short_label)}</span>'
            f'<span class="nav-badge">MP4</span></button>'
        )
    sidebar_items.append(
        f'<button type="button" class="nav-item" data-page="{atlas_slug}">'
        '<span class="nav-num">14</span><span class="nav-label">Complete 27-Lens Visual Atlas</span>'
        f'<span class="nav-badge">{len(lenses)} PNG</span></button>'
    )
    sidebar_items.append(
        f'<button type="button" class="nav-item" data-page="{cli_slug}">'
        '<span class="nav-num">15</span><span class="nav-label">CLI, Benchmarks &amp; Tests</span>'
        '<span class="nav-badge">CLI</span></button>'
    )

    theater_cards: list[str] = []
    for mv in monograph_videos:
        theater_cards.append(f"""
          <article class="theater-card">
            <div class="video-panel-head">
              <span class="badge-video">{mv['width']}×{mv['height']} · {mv['durationSec']}s · {mv['slideCount']} SLIDES</span>
              <a class="mono-link" href="media/monographs/{html.escape(mv['video'])}" download>Download MP4 ({fmt_bytes(mv['bytes'])})</a>
            </div>
            <video controls preload="metadata" playsinline poster="media/monographs/{html.escape(mv['poster'])}" src="media/monographs/{html.escape(mv['video'])}"></video>
            <div class="theater-body">
              <h3>{html.escape(mv['title'])}</h3>
              <p>{html.escape(mv['description'])}</p>
              <div class="theater-foot">
                <code>{html.escape(mv['cli'])}</code>
                <button type="button" class="source-jump" data-jump="{html.escape(mv['guide'])}">Guide {html.escape(mv['guide'].split('-')[0])} →</button>
              </div>
            </div>
          </article>
        """)

    playbook_home_cards: list[str] = []
    for pb in PLAYBOOKS:
        playbook_home_cards.append(f"""
          <article class="overview-card" data-jump="{html.escape(pb['slug'])}" tabindex="0" role="button" aria-label="Open {html.escape(pb['short_title'])}">
            <div class="overview-thumb-wrap">
              <img src="{html.escape(pb['thumb'])}" alt="{html.escape(pb['short_title'])}" loading="lazy" />
              <span class="pill-overlay">{html.escape(pb['id'])} · {len(pb['beats'])} steps</span>
            </div>
            <div class="overview-body">
              <div class="eyebrow">{html.escape(pb['tier'])}</div>
              <h3>{html.escape(pb['short_title'])}</h3>
              <p>{render_inline_md(pb['goal'])}</p>
              <div class="overview-meta">{html.escape(pb['surface'])}</div>
            </div>
          </article>
        """)

    home_cards: list[str] = []
    for idx, wt in enumerate(walkthroughs, start=1):
        slug = wt["slug"]
        meta = GUIDE_METADATA[slug]
        thumb = f"media/{slug}/{wt['steps'][0]['screenshot']}"
        zcount = sum(len(s["zooms"]) for s in wt["steps"])
        home_cards.append(f"""
          <article class="overview-card" data-jump="{html.escape(slug)}" tabindex="0" role="button" aria-label="Open {html.escape(meta['short_title'])}">
            <div class="overview-thumb-wrap">
              <img src="{html.escape(thumb)}" alt="{html.escape(meta['short_title'])}" loading="lazy" />
              <span class="pill-overlay">{fmt_bytes(wt['videoBytes'])} MP4 · {len(wt['steps'])}s / {zcount}z</span>
            </div>
            <div class="overview-body">
              <div class="eyebrow">WALKTHROUGH {idx:02d} · {html.escape(wt['runtime'])}</div>
              <h3>{html.escape(meta['short_title'])}</h3>
              <p>{html.escape(wt['title'])}</p>
              <div class="overview-meta">{render_inline_md(key_reading_for_guide(wt))}</div>
            </div>
          </article>
        """)
    home_cards.append(f"""
      <article class="overview-card" data-jump="{atlas_slug}" tabindex="0" role="button" aria-label="Open Guide 14 Complete 27-Lens Visual Atlas">
        <div class="overview-thumb-wrap">
          <img src="media/lenses/10-basins.png" alt="Complete 27-Lens Visual Atlas" loading="lazy" />
          <span class="pill-overlay">{len(lenses)} PLATES · 1500PX PNG</span>
        </div>
        <div class="overview-body">
          <div class="eyebrow">GUIDE 14 · COMPLETE VISUAL ATLAS · ALL_SVG_STYLES</div>
          <h3>14 · Complete 27-Lens Visual Atlas</h3>
          <p>Browse and zoom all 27 Archival Observatory lenses rendered live (21 Tier-A + Epistemic Bedrock C1–C5 + Plate R1) with family filters, invariants &amp; CLI commands.</p>
          <div class="overview-meta">3D &amp; Manifold · Dynamics &amp; Flow · Spectral Rigor · Integrity · C1–C5 &amp; R1</div>
        </div>
      </article>
    """)
    home_cards.append(f"""
      <article class="overview-card" data-jump="{cli_slug}" tabindex="0" role="button" aria-label="Open Guide 15 CLI">
        <div class="overview-thumb-wrap overview-cli-thumb">
          <pre class="cli-thumb-code">klens ui
klens run --calibration-dir samples
klens calibrate samples --precision fp32
klens replicate all --mode fast
klens monograph origin --video out/origin.mp4</pre>
          <span class="pill-overlay">CLI · 1:1 PARITY</span>
        </div>
        <div class="overview-body">
          <div class="eyebrow">GUIDE 15 · HEADLESS AUTOMATION</div>
          <h3>15 · Automated CLI, Batch Benchmarks &amp; Verification</h3>
          <p>Complete terminal equivalents for every Workbench flow, 975-trace / 286-phil / Rosetta runners, SHA-256 receipt checks, and pytest suites.</p>
          <div class="overview-meta">klens ui · run · plot · compare · ingest · calibrate · replicate · monograph</div>
        </div>
      </article>
    """)

    home_source_rows: list[str] = []
    for src in RESEARCH_SOURCES:
        g_slugs = guides_for_source(src["id"])
        jump_btns = "".join(
            f'<button type="button" class="source-jump" data-jump="{html.escape(gs)}">{html.escape(gs.split("-")[0])}</button>'
            for gs in g_slugs
        )
        source_link = (
            f'<a class="mono-link" href="{html.escape(src["url"])}" target="_blank" rel="noopener">{html.escape(src["venue"])} ↗</a>'
            if src["url"]
            else f'<span class="mono-small">{html.escape(src["venue"])}</span>'
        )
        mods_html = ", ".join(f"<code>{html.escape(m)}</code>" for m in src["modules"])
        home_source_rows.append(f"""
          <tr>
            <th scope="row">
              <strong>{html.escape(src['title'])}</strong>
              <div class="mono-small">{html.escape(src['authors'])}</div>
            </th>
            <td data-label="Primary Source">{source_link}</td>
            <td data-label="KLens Modules">{mods_html}</td>
            <td data-label="Guides"><div class="source-jump-wrap">{jump_btns or '<span class="mono-small">—</span>'}</div></td>
          </tr>
        """)

    bug_rows: list[str] = []
    for b in BUGS_FIXED:
        bug_rows.append(f"""
          <tr>
            <th scope="row"><span class="bug-pill">{html.escape(b['id'])}</span></th>
            <td data-label="Area &amp; Files"><strong>{html.escape(b['area'])}</strong><div class="mono-small">{html.escape(b['files'])}</div></td>
            <td data-label="Symptom / Root Cause">{html.escape(b['symptom'])}</td>
            <td data-label="Fix &amp; Verification">{html.escape(b['fix'])}<div class="verified-tag">Verified: {html.escape(b['verified'])}</div></td>
          </tr>
        """)

    guide_sections: list[str] = []
    for p_idx, pb in enumerate(PLAYBOOKS):
        beat_cards: list[str] = []
        for b_idx, beat in enumerate(pb["beats"], start=1):
            action_lis = "".join(f"<li>{render_inline_md(a)}</li>" for a in beat["actions"])
            beat_cards.append(f"""
              <section class="step-card">
                <div class="step-head">
                  <span class="step-num">BEAT {b_idx:02d}</span>
                  <h3>{html.escape(beat['beat'])}</h3>
                </div>
                <ol class="action-list">{action_lis}</ol>
                <figure class="media-card">
                  <div class="media-card-head">
                    <span class="badge-full">LIVE CAPTURE · 1440×900</span>
                    <span class="media-title">{html.escape(beat['image'])}</span>
                  </div>
                  <img class="zoomable" src="{html.escape(beat['image'])}" alt="{html.escape(beat['beat'])}" data-caption="{html.escape(beat['caption'])}" loading="lazy" />
                  <figcaption>{render_inline_md(beat['caption'])}</figcaption>
                </figure>
              </section>
            """)
        rel_btns = "".join(
            f'<button type="button" class="source-jump" data-jump="{html.escape(rs)}">'
            f'{html.escape(guide_title_for_slug(rs))}</button>'
            for rs in pb["related_guides"]
        )
        pb_video_html = ""
        if pb.get("video"):
            pb_video_html = f"""
              <div class="video-panel">
                <div class="video-panel-head">
                  <span class="badge-video">{html.escape(pb.get('video_label', 'LIVE PLAYBOOK WALKTHROUGH · 1440×900 MP4'))}</span>
                  <a class="mono-link" href="{html.escape(pb['video'])}" download>Download MP4</a>
                </div>
                <video controls preload="metadata" playsinline poster="{html.escape(pb.get('video_poster', pb['thumb']))}" src="{html.escape(pb['video'])}"></video>
              </div>
            """
        prev_slug = PLAYBOOKS[p_idx - 1]["slug"] if p_idx > 0 else "home"
        next_slug = PLAYBOOKS[p_idx + 1]["slug"] if p_idx + 1 < len(PLAYBOOKS) else wt_slugs[0]
        guide_sections.append(f"""
          <section class="wiki-page" id="page-{html.escape(pb['slug'])}" data-page-section="{html.escape(pb['slug'])}">
            <header class="page-header">
              <div class="eyebrow">{html.escape(pb['tier'])} · {html.escape(pb['surface'])}</div>
              <h1>{html.escape(pb['short_title'])}</h1>
              <p class="subtitle">{render_inline_md(pb['goal'])}</p>
            </header>
            {pb_video_html}
            {"".join(beat_cards)}
            <div class="falsify-box" style="margin-bottom: 20px;">
              <span class="badge-falsify">VERIFICATION &amp; SANITY CHECK</span>
              <p>{render_inline_md(pb['negative_control'])}</p>
            </div>
            <div class="info-box">
              <h2>Related Recorded Walkthrough Videos</h2>
              <div class="source-jump-wrap" style="gap: 8px;">{rel_btns}</div>
            </div>
            <nav class="pager" aria-label="Chapter navigation">
              <button type="button" class="pager-btn" data-jump="{html.escape(prev_slug)}">← Previous</button>
              <a class="mono-link" href="playbooks/{html.escape(pb['slug'])}.md">View Markdown Source</a>
              <button type="button" class="pager-btn" data-jump="{html.escape(next_slug)}">Next →</button>
            </nav>
          </section>
        """)

    for wt in walkthroughs:
        slug = wt["slug"]
        meta = GUIDE_METADATA[slug]
        expl = GUIDE_EXPLANATIONS[slug]
        pos = page_order.index(slug)
        prev_slug = page_order[pos - 1]
        next_slug = page_order[pos + 1] if pos + 1 < len(page_order) else "home"

        metrics_html = "".join(
            f'<div class="metric-chip"><span class="metric-k">{html.escape(k)}</span>'
            f'<span class="metric-v">{html.escape(format_measurement_value(v))}</span></div>'
            for k, v in wt["measurements"].items()
        )
        prereqs_html = "".join(f"<li>{render_inline_md(p)}</li>" for p in meta["prerequisites"])
        trouble_html = "".join(f"<li>{render_inline_md(n)}</li>" for n in meta["troubleshooting"])
        math_items = "".join(f"<li>{render_inline_md(item)}</li>" for item in expl["why_the_math_works"])
        read_items = "".join(f"<li>{render_inline_md(item)}</li>" for item in expl["how_to_read_output"])

        steps_html: list[str] = []
        for step in wt["steps"]:
            snum = step["step"]
            actions_html = "".join(
                f"<li>{render_inline_md(a)}</li>" for a in meta["step_instructions"].get(snum, [])
            )
            full_src = f"media/{slug}/{step['screenshot']}"
            zoom_cards: list[str] = []
            for z in step["zooms"]:
                zsrc = f"media/{slug}/{z['file']}"
                zoom_cards.append(f"""
                  <figure class="media-card zoom-card">
                    <div class="media-card-head">
                      <span class="badge-zoom">2× ZOOM READING</span>
                      <span class="media-title">{html.escape(z['title'])}</span>
                    </div>
                    <img
                      src="{html.escape(zsrc)}"
                      alt="{html.escape(z['title'])}"
                      class="zoomable"
                      data-caption="{html.escape(z['title'] + ' — ' + z['caption'])}"
                      loading="lazy"
                    />
                    <figcaption>{html.escape(z['caption'])}</figcaption>
                  </figure>
                """)
            verify_note = meta["verify_notes"].get(snum, "")
            steps_html.append(f"""
              <section class="step-card">
                <div class="step-head">
                  <span class="step-num">STEP {snum:02d}</span>
                  <h3>{html.escape(step['label'])}</h3>
                </div>
                <ol class="action-list">{actions_html}</ol>
                <div class="media-grid">
                  <figure class="media-card full-card">
                    <div class="media-card-head">
                      <span class="badge-full">FULL VIEWPORT · 1440×900</span>
                      <span class="media-title">{html.escape(step['screenshot'])}</span>
                    </div>
                    <img
                      src="{html.escape(full_src)}"
                      alt="Step {snum}: {html.escape(step['label'])}"
                      class="zoomable"
                      data-caption="Step {snum}: {html.escape(step['label'])}"
                      loading="lazy"
                    />
                    <figcaption>Full Workbench state captured live after completing Step {snum}.</figcaption>
                  </figure>
                  <div class="zoom-stack">{"".join(zoom_cards)}</div>
                </div>
                <div class="verify-box">
                  <span class="verify-label">HOW TO VERIFY</span>
                  <p>{render_inline_md(verify_note)}</p>
                </div>
              </section>
            """)

        guide_sections.append(f"""
          <section class="wiki-page" id="page-{html.escape(slug)}" data-page-section="{html.escape(slug)}">
            <header class="page-header">
              <div class="eyebrow">{html.escape(wt['runtime'])} · {html.escape(meta['paper_basis'])}</div>
              <h1>{html.escape(meta['short_title'])}</h1>
              <p class="subtitle">{html.escape(wt['title'])}</p>
              <div class="metrics-strip">{metrics_html}</div>
            </header>

            <div class="video-panel">
              <div class="video-panel-head">
                <span class="badge-video">LIVE RECORDED WALKTHROUGH · 1440×900 MP4</span>
                <a class="mono-link" href="media/{html.escape(slug)}/{html.escape(wt['video'])}" download>Download MP4 ({fmt_bytes(wt['videoBytes'])})</a>
              </div>
              <video controls preload="metadata" playsinline poster="media/{html.escape(slug)}/{html.escape(wt['steps'][-1]['screenshot'])}" src="media/{html.escape(slug)}/{html.escape(wt['video'])}"></video>
            </div>

            {render_sources_html(slug)}

            <section class="explain-section" data-testid="guide-explanation">
              <div class="explain-lead">
                <span class="badge-explain">WHAT THIS STUDY TESTS · PLAIN-ENGLISH INTUITION</span>
                <p>{render_inline_md(expl['plain_english'])}</p>
              </div>
              <div class="explain-grid">
                <div class="explain-card">
                  <div class="explain-card-head">WHY THE MATH WORKS · MECHANISM &amp; FORMULAS</div>
                  <ul>{math_items}</ul>
                </div>
                <div class="explain-card">
                  <div class="explain-card-head">HOW TO READ THE VISUAL EVIDENCE</div>
                  <ul>{read_items}</ul>
                </div>
              </div>
              <div class="falsify-box">
                <span class="badge-falsify">WHAT WOULD FALSIFY THIS RESULT</span>
                <p>{render_inline_md(expl['falsification'])}</p>
              </div>
            </section>

            <div class="info-box">
              <h2>Prerequisites</h2>
              <ul>{prereqs_html}</ul>
            </div>

            {"".join(steps_html)}

            {"".join([f'''
              <div class="info-box">
                <h2>Compiled Native 1080p Archival Monograph MP4 Videos ({len(monograph_videos)})</h2>
                <div class="theater-grid">{"".join(theater_cards)}</div>
              </div>
            ''']) if slug == "13-archival-monographs-and-dual-surface-compare" and monograph_videos else ""}

            <div class="info-box">
              <h2>Notes &amp; Analytical Context</h2>
              <ul>{trouble_html}</ul>
            </div>

            <nav class="pager" aria-label="Chapter navigation">
              <button type="button" class="pager-btn" data-jump="{html.escape(prev_slug)}">← Previous</button>
              <a class="mono-link" href="guides/{html.escape(slug)}.md">View Markdown Source</a>
              <button type="button" class="pager-btn" data-jump="{html.escape(next_slug)}">Next →</button>
            </nav>
          </section>
        """)

    families: list[str] = []
    for ln in lenses:
        if ln["family"] not in families:
            families.append(ln["family"])
    filter_btns = [
        f'<button type="button" class="atlas-filter-btn active" data-lens-family="all">All ({len(lenses)})</button>'
    ]
    for fam in families:
        cnt = sum(1 for ln in lenses if ln["family"] == fam)
        filter_btns.append(
            f'<button type="button" class="atlas-filter-btn" data-lens-family="{html.escape(fam)}">{html.escape(fam)} ({cnt})</button>'
        )
    lens_cards_html: list[str] = []
    for ln in lenses:
        paper_pills = "".join(
            f'<span class="source-pill">{html.escape(p)}</span>' for p in ln.get("papers", [])
        )
        lens_cards_html.append(f"""
          <article class="lens-atlas-card" data-lens-family="{html.escape(ln['family'])}">
            <div class="media-card-head">
              <span class="step-num">#{ln['index']:02d}</span>
              <span class="badge-full">{html.escape(ln['id'])}</span>
              <span class="media-title">{html.escape(ln['family'])}</span>
              <button type="button" class="source-jump" style="margin-left:auto;" data-jump="{html.escape(ln['guide'])}">Guide {html.escape(ln['guide'].split('-')[0])} →</button>
            </div>
            <img
              class="zoomable lens-plate-img"
              src="media/lenses/{html.escape(ln['file'])}"
              alt="{ln['index']:02d} · {html.escape(ln['title'])}"
              data-caption="#{ln['index']:02d} {html.escape(ln['id'])} — {html.escape(ln['title'])} ({html.escape(ln['dataset'])} · {html.escape(ln['config'])})"
              loading="lazy"
            />
            <div class="lens-card-body">
              <h3>{html.escape(ln['title'])}</h3>
              <div class="lens-meta-line">
                <span class="source-pill local-pill">{html.escape(ln['dataset'])}</span>
                <span class="source-pill">{html.escape(ln['config'])}</span>
                {paper_pills}
              </div>
              <p class="lens-detail"><strong>Invariant:</strong> {html.escape(ln['invariant'])}</p>
              <p class="lens-detail"><strong>Channels:</strong> {html.escape(ln['visual_channels'])}</p>
              <p class="lens-detail is-blind"><strong>Blind spots:</strong> {html.escape(ln['blind_spots'])}</p>
              <pre class="code-block lens-cli"><code>{html.escape(ln['cli'])}</code></pre>
            </div>
          </article>
        """)

    atlas_prev = wt_slugs[-1]
    atlas_section = f"""
      <section class="wiki-page" id="page-{atlas_slug}" data-page-section="{atlas_slug}">
        <header class="page-header">
          <div class="eyebrow">ALL_SVG_STYLES · {len(lenses)} ARCHIVAL OBSERVATORY PLATES · 1500PX PUBLICATION RENDERS</div>
          <h1>14 · Complete 27-Lens Visual Atlas</h1>
          <p class="subtitle">Every KLens Archival Observatory plate (21 Tier-A + Epistemic Bedrock C1–C5 + Replication Ledger R1) rendered live from real deliberations, calibration runs, and 14/14 verified author receipts. Click any plate to inspect full-screen.</p>
        </header>
        <div class="atlas-filter-bar" role="toolbar" aria-label="Filter 27 lenses by analytical family">
          {"".join(filter_btns)}
        </div>
        <div class="lens-atlas-grid" id="lens-atlas-grid">
          {"".join(lens_cards_html)}
        </div>
        <nav class="pager" aria-label="Chapter navigation">
          <button type="button" class="pager-btn" data-jump="{html.escape(atlas_prev)}">← Previous</button>
          <a class="mono-link" href="guides/{atlas_slug}.md">View Markdown Source</a>
          <button type="button" class="pager-btn" data-jump="{cli_slug}">Next →</button>
        </nav>
      </section>
    """

    cli_prev = atlas_slug
    cli_section = f"""
      <section class="wiki-page" id="page-{cli_slug}" data-page-section="{cli_slug}">
        <header class="page-header">
          <div class="eyebrow">1:1 CLI PARITY · BATCH BENCHMARKS · CRYPTOGRAPHIC RECEIPTS · PYTEST</div>
          <h1>15 · Automated CLI, Batch Benchmarks &amp; Verification</h1>
          <p class="subtitle">Reproduce every Unified Research Workbench workflow headlessly from the terminal, verify SHA-256 replication receipts, run full-corpus benchmarks, and rebuild this wiki.</p>
        </header>

        <div class="step-card">
          <div class="step-head"><span class="step-num">CMD 01</span><h3>Launch Unified Research Workbench &amp; Direct Surfaces</h3></div>
          <pre class="code-block"><code>klens ui
klens ui samples/debate_bush_clinton_perot_1992_full.json
klens ui samples/scotus_trump_v_us_2024.json --surface folio --ui-theme dusk
klens serve --host 127.0.0.1 --port 8765 --corpus-dir samples</code></pre>
          <p class="cli-desc">Serves the zero-CDN 6-tab Workbench, REST API, SSE, and RFC-6455 WebSocket <code>StreamDelta</code> endpoints.</p>
        </div>

        <div class="step-card">
          <div class="step-head"><span class="step-num">CMD 02</span><h3>Single-Trace Split CP Analysis &amp; 27-Style Archival Plate Exports</h3></div>
          <pre class="code-block"><code>klens demo
klens run samples/debate_bush_clinton_perot_1992_full.json \\
  --encoder hybrid --backbone minilm --threshold-mode adaptive \\
  --calibration-dir samples --conformal-csv \\
  -o out/debate_1992.csv --bundle out/debate_1992.klens.json --z-sidecar out/debate_1992.Z.npz

klens plot samples/debate_bush_clinton_perot_1992_full.json --html out/debate_1992_journey.html
klens plot samples/scotus_trump_v_us_2024.json --style triad --theme folio -o out/scotus_triad.svg</code></pre>
          <p class="cli-desc">Runs exact Split Conformal Koopman certification and exports offline HTML, Conformal CSV, bundles, read-only <code>.Z.npz</code> sidecars, and vector SVG/PNG/PDF plates.</p>
        </div>

        <div class="step-card">
          <div class="step-head"><span class="step-num">CMD 03</span><h3>Controlled A/B Compare, 4-Track Diarizer &amp; Multi-Backbone Calibration</h3></div>
          <pre class="code-block"><code>klens compare samples/debate_bush_clinton_perot_1992.json samples/debate_kennedy_nixon_1960.json \\
  --encoder hybrid --backbone minilm --json out/compare_1992_vs_1960.json

klens ingest my_novel.txt --backend rules --turns-per-round 12 --max-speakers 16 -o out/my_novel.json

klens calibrate samples --backbones minilm bge-base --precision fp32 \\
  -o out/cal_cross_backbone.json --plot out/cal_c4.svg</code></pre>
          <p class="cli-desc">Mirrors Tabs 01 (Diarizer), 03 (Compare), and 04 (Calibrate + Plate C4) headlessly for CI and batch pipelines.</p>
        </div>

        <div class="step-card">
          <div class="step-head"><span class="step-num">CMD 04</span><h3>14-Paper Replications, SHA-256 Receipt Audits &amp; Monographs</h3></div>
          <pre class="code-block"><code>klens replicate all --mode fast --out-dir out/replications
klens replicate 2610.28285 --mode active_source --input samples/debate_bush_clinton_perot_1992.json
klens references --format bibtex
klens monograph 2610.28285 --with-receipt --html out/monograph_2610_28285.html --video out/monograph_2610_28285.mp4
klens monograph origin --html out/origin.html --video out/origin.mp4</code></pre>
          <p class="cli-desc">Executes all 14 primary paper evaluators, writes SHA-256 receipts, exports all 36 references, and compiles Surface B Archival Monographs &amp; 1080p MP4 videos.</p>
        </div>

        <div class="step-card">
          <div class="step-head"><span class="step-num">CMD 05</span><h3>Automated Test Suites, Full-Corpus Benchmarks &amp; Wiki Rebuild</h3></div>
          <pre class="code-block"><code>pytest -v tests/test_references.py tests/test_api.py tests/test_journey_ui.py tests/test_folio_ui.py

# Batch benchmark runners (975-trace, 286-trace philosophical, 4-language Rosetta Stone)
python scripts/run_full_corpus_benchmark.py
python scripts/run_philosophical_benchmark.py
python scripts/run_rosetta_and_calibration.py

# Re-render all 27 Archival plates, 3 monograph videos, and 13 live Chromium walkthroughs
HF_HUB_OFFLINE=1 .venv/bin/python scripts/generate_wiki_visuals.py
NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost node scripts/record_wiki_walkthroughs.mjs
.venv/bin/python scripts/build_wiki.py</code></pre>
          <p class="cli-desc">Validates every contract test, reproduces published multi-corpus benchmarks, and rebuilds live Chromium walkthrough media + Markdown/HTML wiki.</p>
        </div>

        <nav class="pager" aria-label="Chapter navigation">
          <button type="button" class="pager-btn" data-jump="{html.escape(cli_prev)}">← Previous</button>
          <a class="mono-link" href="guides/{cli_slug}.md">View Markdown Source</a>
          <button type="button" class="pager-btn" data-jump="home">Home →</button>
        </nav>
      </section>
    """

    orig_lis = "".join(f"<li>{html.escape(c)}</li>" for c in KLENS_ORIGINAL_CONTRIBUTIONS)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <meta name="color-scheme" content="light dark" />
  <script>
    try {{
      var _s = localStorage.getItem("klens-wiki-color-scheme");
      if (_s === "light" || _s === "dark") {{
        document.querySelector('meta[name="color-scheme"]').content = _s;
      }}
    }} catch (_) {{}}
  </script>
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='6' fill='%23f5f1e8' stroke='%232f4562' stroke-width='2'/%3E%3Ccircle cx='11' cy='11' r='3' fill='%232f4562'/%3E%3Ccircle cx='21' cy='11' r='3' fill='%23973b1f'/%3E%3Ccircle cx='11' cy='21' r='3' fill='%232e6d56'/%3E%3Ccircle cx='21' cy='21' r='3' fill='%2380540d'/%3E%3C/svg%3E" />
  <title>KLens Archival Observatory — Manual Reproduction Wiki</title>
  <style>
    :root {{
      color-scheme: light dark;
      --paper: light-dark(#f5f1e8, #151412);
      --plate: light-dark(#fbf8f2, #1c1a17);
      --band: light-dark(#ece6d8, #23201c);
      --hover: light-dark(#e5decb, #2d2924);
      --code-bg: light-dark(#f0eadc, #110f0d);
      --ink: light-dark(#1e1b18, #ebe5d8);
      --ink-soft: light-dark(#4e473e, #bdb4a5);
      --ink-muted: light-dark(#675f54, #938a7c);
      --rule: light-dark(rgba(30, 27, 24, 0.14), rgba(235, 229, 216, 0.14));
      --rule-strong: light-dark(rgba(30, 27, 24, 0.30), rgba(235, 229, 216, 0.28));
      --indigo: light-dark(#2f4562, #88a8cf);
      --indigo-soft: light-dark(rgba(47, 69, 98, 0.11), rgba(136, 168, 207, 0.16));
      --sienna: light-dark(#973b1f, #eb8567);
      --sienna-soft: light-dark(rgba(151, 59, 31, 0.11), rgba(235, 133, 103, 0.16));
      --sage: light-dark(#2e6d56, #73ba9f);
      --sage-soft: light-dark(rgba(46, 109, 86, 0.11), rgba(115, 186, 159, 0.16));
      --ochre: light-dark(#80540d, #e3af54);
      --ochre-soft: light-dark(rgba(128, 84, 13, 0.13), rgba(227, 175, 84, 0.16));
      --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      --serif: "Newsreader", Georgia, "Times New Roman", serif;
      --sans: "Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    }}
    :root:has(> head > meta[name="color-scheme"][content="dark"]) {{ color-scheme: dark; }}
    :root:has(> head > meta[name="color-scheme"][content="light"]) {{ color-scheme: light; }}

    *, *::before, *::after {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      background: var(--paper);
      color: var(--ink);
      font-family: var(--sans);
      line-height: 1.56;
      -webkit-font-smoothing: antialiased;
    }}
    :where(a, button, [tabindex="0"]):focus-visible {{
      outline: 2px solid var(--sienna);
      outline-offset: 2px;
    }}
    .shell {{
      display: grid;
      grid-template-columns: 300px minmax(0, 1fr);
      min-height: 100dvh;
    }}
    .sidebar {{
      position: sticky;
      top: 0;
      height: 100dvh;
      overflow-y: auto;
      background: var(--plate);
      border-right: 1px solid var(--rule);
      padding: 18px 14px;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}
    .brand {{
      padding: 4px 8px 12px;
      border-bottom: 1px solid var(--rule-strong);
    }}
    .brand-top {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }}
    .reg-mark {{
      display: inline-flex;
      gap: 4px;
      align-items: center;
    }}
    .reg-dot {{
      width: 7px;
      height: 7px;
      border-radius: 50%;
      display: inline-block;
    }}
    .brand-eyebrow {{
      font-family: var(--mono);
      font-size: 10px;
      letter-spacing: 0.09em;
      color: var(--indigo);
      text-transform: uppercase;
      font-weight: 600;
    }}
    .brand-title {{
      font-family: var(--serif);
      font-size: 20px;
      font-weight: 600;
      margin: 5px 0 4px;
      color: var(--ink);
    }}
    .brand-stats {{
      font-family: var(--mono);
      font-size: 10.5px;
      color: var(--ink-muted);
    }}
    .theme-toggle {{
      background: var(--band);
      border: 1px solid var(--rule-strong);
      color: var(--ink);
      font-family: var(--mono);
      font-size: 10.5px;
      padding: 4px 8px;
      border-radius: 4px;
      cursor: pointer;
      min-height: 28px;
      white-space: nowrap;
      flex-shrink: 0;
    }}
    .theme-toggle:hover {{ border-color: var(--indigo); color: var(--indigo); }}
    .theme-label-dark {{ display: none; }}
    .theme-label-light {{ display: inline; }}
    @media (prefers-color-scheme: dark) {{
      :root:not(:has(> head > meta[name="color-scheme"][content="light"])) .theme-label-dark {{ display: inline; }}
      :root:not(:has(> head > meta[name="color-scheme"][content="light"])) .theme-label-light {{ display: none; }}
    }}
    :root:has(> head > meta[name="color-scheme"][content="dark"]) .theme-label-dark {{ display: inline; }}
    :root:has(> head > meta[name="color-scheme"][content="dark"]) .theme-label-light {{ display: none; }}

    .nav-group-label {{
      font-family: var(--mono);
      font-size: 10px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--ink-muted);
      padding: 10px 8px 4px;
    }}
    .nav-list {{
      display: flex;
      flex-direction: column;
      gap: 3px;
    }}
    .nav-item {{
      display: flex;
      align-items: center;
      gap: 8px;
      width: 100%;
      text-align: left;
      background: transparent;
      border: 1px solid transparent;
      color: var(--ink-soft);
      padding: 8px 9px;
      border-radius: 4px;
      cursor: pointer;
      font-size: 12.8px;
    }}
    .nav-item:hover {{
      background: var(--hover);
      color: var(--ink);
    }}
    .nav-item.active {{
      background: var(--indigo-soft);
      border-color: var(--indigo);
      color: var(--ink);
      font-weight: 600;
    }}
    .nav-num {{
      font-family: var(--mono);
      font-size: 10.5px;
      color: var(--sienna);
      font-weight: 600;
      flex-shrink: 0;
    }}
    .nav-label {{
      flex: 1;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }}
    .nav-badge {{
      font-family: var(--mono);
      font-size: 9.5px;
      color: var(--ink-muted);
      background: var(--band);
      border: 1px solid var(--rule);
      padding: 1px 5px;
      border-radius: 3px;
    }}
    .sidebar-foot {{
      margin-top: auto;
      padding-top: 12px;
      border-top: 1px solid var(--rule);
      font-family: var(--mono);
      font-size: 10.5px;
      color: var(--ink-muted);
      display: flex;
      flex-direction: column;
      gap: 5px;
    }}
    .main {{
      padding: 28px 36px 64px;
      max-width: 1320px;
      width: 100%;
      margin: 0 auto;
    }}
    .wiki-page {{ display: none; }}
    .wiki-page.active {{ display: block; }}
    .page-header {{
      margin-bottom: 22px;
      padding-bottom: 18px;
      border-bottom: 2px solid var(--rule-strong);
    }}
    .eyebrow {{
      font-family: var(--mono);
      font-size: 10.5px;
      letter-spacing: 0.06em;
      color: var(--indigo);
      text-transform: uppercase;
      font-weight: 600;
      margin-bottom: 6px;
    }}
    h1 {{
      font-family: var(--serif);
      font-size: 29px;
      margin: 0 0 8px;
      font-weight: 600;
      line-height: 1.22;
    }}
    h2 {{
      font-family: var(--serif);
      font-size: 20px;
      margin: 0 0 12px;
      color: var(--ink);
    }}
    h3 {{
      font-size: 15.5px;
      margin: 0;
      color: var(--ink);
    }}
    .subtitle {{
      color: var(--ink-soft);
      margin: 0 0 14px;
      font-size: 14.5px;
    }}
    .metrics-strip {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .metric-chip {{
      background: var(--plate);
      border: 1px solid var(--rule);
      border-radius: 4px;
      padding: 6px 10px;
      display: flex;
      flex-direction: column;
      gap: 2px;
      max-width: 100%;
    }}
    .metric-k {{
      font-family: var(--mono);
      font-size: 9.5px;
      color: var(--ink-muted);
      text-transform: uppercase;
    }}
    .metric-v {{
      font-family: var(--mono);
      font-size: 11.5px;
      color: var(--sage);
      font-weight: 600;
      word-break: break-word;
    }}
    .video-panel {{
      background: var(--plate);
      border: 1px solid var(--rule);
      border-radius: 6px;
      padding: 14px;
      margin-bottom: 20px;
    }}
    .video-panel-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 10px;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .video-panel video {{
      width: 100%;
      border-radius: 4px;
      border: 1px solid var(--rule);
      background: #0d0c0b;
      display: block;
    }}
    .badge-video, .badge-full, .badge-zoom, .verify-label, .step-num, .bug-pill, .badge-explain, .badge-falsify, .badge-sources {{
      font-family: var(--mono);
      font-size: 10px;
      font-weight: 600;
      letter-spacing: 0.05em;
      padding: 2px 7px;
      border-radius: 3px;
      display: inline-block;
    }}
    .badge-video, .badge-falsify, .bug-pill {{
      background: var(--sienna-soft);
      color: var(--sienna);
      border: 1px solid var(--sienna);
      flex-shrink: 0;
    }}
    .badge-full {{
      background: var(--band);
      color: var(--ink-soft);
      border: 1px solid var(--rule);
    }}
    .badge-zoom, .step-num, .badge-explain {{
      background: var(--ochre-soft);
      color: var(--ochre);
      border: 1px solid var(--ochre);
      flex-shrink: 0;
    }}
    .verify-label, .badge-sources {{
      background: var(--sage-soft);
      color: var(--sage);
      border: 1px solid var(--sage);
      flex-shrink: 0;
    }}
    .info-box, .step-card {{
      background: var(--plate);
      border: 1px solid var(--rule);
      border-radius: 6px;
      padding: 16px 18px;
      margin-bottom: 20px;
    }}
    .info-box ul {{
      margin: 0;
      padding-left: 20px;
      color: var(--ink-soft);
      font-size: 13.5px;
    }}
    .info-box li {{ margin-bottom: 6px; }}
    .step-head {{
      display: flex;
      align-items: center;
      gap: 10px;
      margin-bottom: 12px;
    }}
    .action-list {{
      margin: 0 0 16px;
      padding-left: 22px;
      color: var(--ink);
      font-size: 14px;
    }}
    .action-list li {{ margin-bottom: 5px; }}
    .media-grid {{
      display: grid;
      grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr);
      gap: 14px;
      align-items: start;
      margin-bottom: 14px;
    }}
    .zoom-stack {{
      display: flex;
      flex-direction: column;
      gap: 12px;
    }}
    .media-card {{
      margin: 0;
      background: var(--paper);
      border: 1px solid var(--rule);
      border-radius: 5px;
      overflow: hidden;
    }}
    .zoom-card {{ border-color: var(--ochre); }}
    .media-card-head {{
      padding: 7px 10px;
      background: var(--band);
      border-bottom: 1px solid var(--rule);
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .media-title {{
      font-family: var(--mono);
      font-size: 11px;
      color: var(--ink-soft);
    }}
    .media-card img {{
      width: 100%;
      height: auto;
      display: block;
      cursor: zoom-in;
    }}
    .media-card figcaption {{
      padding: 9px 11px;
      font-size: 12.5px;
      color: var(--ink-soft);
      border-top: 1px solid var(--rule);
    }}
    .verify-box {{
      background: var(--sage-soft);
      border: 1px solid var(--sage);
      border-radius: 5px;
      padding: 11px 14px;
      display: flex;
      align-items: baseline;
      gap: 10px;
    }}
    .verify-box p, .falsify-box p {{
      margin: 0;
      font-size: 13.5px;
      color: var(--ink);
    }}
    .explain-section {{
      background: var(--plate);
      border: 1px solid var(--ochre);
      border-left: 3px solid var(--ochre);
      border-radius: 6px;
      padding: 18px;
      margin-bottom: 20px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}
    .explain-lead p {{
      margin: 8px 0 0;
      font-size: 14.5px;
      color: var(--ink);
      line-height: 1.65;
    }}
    .explain-grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 14px;
    }}
    .explain-card {{
      background: var(--paper);
      border: 1px solid var(--rule);
      border-radius: 5px;
      padding: 13px 15px;
    }}
    .explain-card-head {{
      font-family: var(--mono);
      font-size: 10px;
      letter-spacing: 0.06em;
      color: var(--indigo);
      font-weight: 600;
      margin-bottom: 8px;
    }}
    .explain-card ul {{
      margin: 0;
      padding-left: 18px;
      color: var(--ink-soft);
      font-size: 13px;
      line-height: 1.55;
    }}
    .explain-card li {{ margin-bottom: 7px; }}
    .explain-card li strong {{ color: var(--ink); }}
    .falsify-box {{
      background: var(--sienna-soft);
      border: 1px solid var(--sienna);
      border-radius: 5px;
      padding: 11px 14px;
      display: flex;
      align-items: baseline;
      gap: 10px;
    }}
    .sources-box {{
      background: var(--plate);
      border: 1px solid var(--sage);
      border-radius: 6px;
      padding: 14px 16px;
      margin-bottom: 20px;
    }}
    .sources-head {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      margin-bottom: 10px;
    }}
    .sources-list {{
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .source-item {{
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      gap: 6px 10px;
      padding: 7px 10px;
      border-radius: 4px;
      background: var(--paper);
      border: 1px solid var(--rule);
    }}
    .source-title {{
      color: var(--ink);
      font-weight: 600;
      font-size: 13.5px;
      text-decoration: none;
    }}
    a.source-title:hover {{ color: var(--indigo); text-decoration: underline; }}
    .source-meta {{ font-size: 12px; color: var(--ink-soft); }}
    .source-pill {{
      font-family: var(--mono);
      font-size: 10.5px;
      color: var(--indigo);
      background: var(--indigo-soft);
      border: 1px solid var(--rule);
      border-radius: 3px;
      padding: 1px 6px;
    }}
    .local-pill {{ color: var(--sage); background: var(--sage-soft); }}
    .source-jump-wrap {{
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
    }}
    .source-jump {{
      background: var(--band);
      border: 1px solid var(--rule-strong);
      color: var(--indigo);
      font-family: var(--mono);
      font-size: 10.5px;
      padding: 3px 7px;
      border-radius: 3px;
      cursor: pointer;
    }}
    .source-jump:hover {{ border-color: var(--sienna); color: var(--sienna); }}
    .overview-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(330px, 1fr));
      gap: 16px;
      margin-bottom: 28px;
    }}
    .overview-card {{
      background: var(--plate);
      border: 1px solid var(--rule);
      border-radius: 6px;
      overflow: hidden;
      cursor: pointer;
    }}
    @media (prefers-reduced-motion: no-preference) {{
      .overview-card {{ transition: transform 140ms ease, border-color 140ms ease; }}
      .overview-card:hover {{ transform: translateY(-2px); }}
    }}
    .overview-card:hover {{ border-color: var(--indigo); }}
    .overview-thumb-wrap {{
      position: relative;
      aspect-ratio: 16 / 10;
      background: var(--band);
      overflow: hidden;
      border-bottom: 1px solid var(--rule);
    }}
    .overview-thumb-wrap img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      object-position: top;
      display: block;
    }}
    .overview-cli-thumb {{
      display: flex;
      align-items: center;
      padding: 14px;
      background: var(--code-bg);
    }}
    .cli-thumb-code {{
      margin: 0;
      font-family: var(--mono);
      font-size: 11px;
      color: var(--indigo);
      white-space: pre-wrap;
    }}
    .pill-overlay {{
      position: absolute;
      right: 8px;
      bottom: 8px;
      background: var(--plate);
      border: 1px solid var(--ochre);
      color: var(--ochre);
      font-family: var(--mono);
      font-size: 10px;
      font-weight: 600;
      padding: 2px 7px;
      border-radius: 3px;
    }}
    .overview-body {{ padding: 14px; }}
    .overview-body h3 {{ margin: 4px 0 6px; font-size: 15px; font-family: var(--serif); }}
    .overview-body p {{ margin: 0 0 10px; font-size: 13px; color: var(--ink-soft); }}
    .overview-meta {{ font-family: var(--mono); font-size: 10.5px; color: var(--sage); }}

    .table-wrapper {{
      overflow: auto;
      max-inline-size: 100%;
      border: 1px solid var(--rule);
      border-radius: 6px;
      background: var(--plate);
      container-type: inline-size;
      margin-bottom: 28px;
    }}
    table.data-table {{
      width: 100%;
      border-collapse: separate;
      border-spacing: 0;
      font-size: 13px;
    }}
    table.data-table caption {{
      text-align: left;
      padding: 9px 12px;
      font-family: var(--mono);
      font-size: 10.5px;
      color: var(--ink-muted);
      background: var(--band);
      border-bottom: 1px solid var(--rule);
    }}
    table.data-table thead {{
      position: sticky;
      inset-block-start: 0;
      z-index: 1;
    }}
    table.data-table th, table.data-table td {{
      text-align: left;
      padding: 10px 12px;
      border-bottom: 1px solid var(--rule);
      vertical-align: top;
    }}
    table.data-table thead th {{
      font-family: var(--mono);
      font-size: 10.5px;
      color: var(--indigo);
      text-transform: uppercase;
      background: var(--band);
    }}
    table.data-table tbody th {{
      font-weight: 500;
      background: var(--plate);
    }}
    table.data-table tr:last-child th,
    table.data-table tr:last-child td {{ border-bottom: none; }}
    @container (width < 640px) {{
      table.data-table, table.data-table thead, table.data-table tbody,
      table.data-table tr, table.data-table th, table.data-table td {{ display: block; }}
      table.data-table thead {{ display: none; }}
      table.data-table tr {{ border-bottom: 2px solid var(--rule-strong); padding: 6px 0; }}
      table.data-table td {{ border-bottom: none; padding: 5px 12px; }}
      table.data-table td::before {{
        content: attr(data-label) ": ";
        font-family: var(--mono);
        font-size: 10px;
        color: var(--indigo);
        font-weight: 600;
        text-transform: uppercase;
      }}
    }}
    .mono-small {{
      font-family: var(--mono);
      font-size: 10.5px;
      color: var(--ink-muted);
      margin-top: 3px;
    }}
    .verified-tag {{
      font-family: var(--mono);
      font-size: 10.5px;
      color: var(--sage);
      margin-top: 4px;
    }}
    code {{
      font-family: var(--mono);
      font-size: 0.88em;
      background: var(--code-bg);
      border: 1px solid var(--rule);
      padding: 1px 5px;
      border-radius: 3px;
      color: var(--sienna);
    }}
    pre.code-block {{
      background: var(--code-bg);
      border: 1px solid var(--rule);
      border-radius: 5px;
      padding: 12px 14px;
      overflow-x: auto;
      margin: 10px 0;
    }}
    pre.code-block code {{
      background: transparent;
      border: none;
      padding: 0;
      color: var(--ink);
      font-size: 12.2px;
    }}
    .cli-desc {{ margin: 8px 0 0; color: var(--ink-soft); font-size: 13.5px; }}
    .pager {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-top: 24px;
      padding-top: 16px;
      border-top: 1px solid var(--rule-strong);
      gap: 12px;
    }}
    .pager-btn {{
      background: var(--plate);
      border: 1px solid var(--rule-strong);
      color: var(--ink);
      padding: 8px 14px;
      border-radius: 4px;
      cursor: pointer;
      font-family: var(--mono);
      font-size: 12px;
    }}
    .pager-btn:hover {{ border-color: var(--indigo); color: var(--indigo); }}
    .mono-link {{
      font-family: var(--mono);
      font-size: 11.5px;
      color: var(--indigo);
      text-decoration: none;
    }}
    .mono-link:hover {{ text-decoration: underline; }}

    dialog.lightbox {{
      border: 1px solid var(--ochre);
      border-radius: 6px;
      background: var(--plate);
      color: var(--ink);
      padding: 16px;
      max-width: 94vw;
      max-height: 92dvh;
      box-shadow: 0 24px 70px rgba(0, 0, 0, 0.45);
    }}
    dialog.lightbox::backdrop {{
      background: rgba(12, 11, 10, 0.84);
      backdrop-filter: blur(2px);
    }}
    .lightbox-inner {{
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 10px;
    }}
    .lightbox-bar {{
      width: 100%;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }}
    .lightbox img {{
      max-width: 90vw;
      max-height: 76dvh;
      border: 1px solid var(--rule);
      border-radius: 4px;
      display: block;
    }}
    .lightbox-cap {{
      max-width: 900px;
      text-align: center;
      color: var(--ink-soft);
      font-size: 13px;
    }}
    .lightbox-close {{
      background: var(--band);
      border: 1px solid var(--rule-strong);
      color: var(--ink);
      font-family: var(--mono);
      font-size: 11.5px;
      padding: 5px 11px;
      border-radius: 4px;
      cursor: pointer;
    }}
    .lightbox-close:hover {{ border-color: var(--sienna); color: var(--sienna); }}

    .theater-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(360px, 1fr));
      gap: 16px;
      margin-bottom: 28px;
    }}
    .theater-card {{
      background: var(--plate);
      border: 1px solid var(--rule);
      border-radius: 6px;
      padding: 14px;
      display: flex;
      flex-direction: column;
      gap: 10px;
    }}
    .theater-card video {{
      width: 100%;
      border-radius: 4px;
      border: 1px solid var(--rule);
      background: #0d0c0b;
      display: block;
    }}
    .theater-body h3 {{
      font-family: var(--serif);
      font-size: 16px;
      margin: 0 0 6px;
    }}
    .theater-body p {{
      font-size: 13px;
      color: var(--ink-soft);
      margin: 0 0 10px;
    }}
    .theater-foot {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .theater-foot code {{ font-size: 10.5px; word-break: break-all; }}
    .atlas-filter-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 18px;
    }}
    .atlas-filter-btn {{
      background: var(--plate);
      border: 1px solid var(--rule-strong);
      color: var(--ink-soft);
      font-family: var(--mono);
      font-size: 11px;
      padding: 6px 11px;
      border-radius: 4px;
      cursor: pointer;
    }}
    .atlas-filter-btn:hover {{ border-color: var(--indigo); color: var(--indigo); }}
    .atlas-filter-btn.active {{
      background: var(--indigo-soft);
      border-color: var(--indigo);
      color: var(--ink);
      font-weight: 600;
    }}
    .lens-atlas-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(460px, 1fr));
      gap: 18px;
      margin-bottom: 24px;
    }}
    .lens-atlas-card {{
      background: var(--plate);
      border: 1px solid var(--rule);
      border-radius: 6px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }}
    .lens-atlas-card[hidden] {{ display: none; }}
    .lens-plate-img {{
      width: 100%;
      height: auto;
      display: block;
      cursor: zoom-in;
      border-bottom: 1px solid var(--rule);
      background: var(--paper);
    }}
    .lens-card-body {{
      padding: 13px 15px;
      display: flex;
      flex-direction: column;
      gap: 7px;
    }}
    .lens-card-body h3 {{ font-family: var(--serif); font-size: 16.5px; }}
    .lens-meta-line {{
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
    }}
    .lens-detail {{
      margin: 0;
      font-size: 12.5px;
      color: var(--ink-soft);
      line-height: 1.48;
    }}
    .lens-detail strong {{ color: var(--ink); }}
    .lens-detail.is-blind strong {{ color: var(--sienna); }}
    .lens-cli {{ margin: 4px 0 0; padding: 8px 10px; }}
    .lens-cli code {{ font-size: 11px; }}

    @media (max-width: 1024px) {{
      .shell {{ grid-template-columns: 1fr; }}
      .sidebar {{ position: static; height: auto; }}
      .media-grid, .explain-grid, .lens-atlas-grid, .theater-grid {{ grid-template-columns: 1fr; }}
      .main {{ padding: 20px 18px 48px; }}
    }}
  </style>
</head>
<body>
  <div class="shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-top">
          <div class="brand-eyebrow">
            <span class="reg-mark" aria-hidden="true">
              <span class="reg-dot" style="background:var(--indigo)"></span>
              <span class="reg-dot" style="background:var(--sienna)"></span>
              <span class="reg-dot" style="background:var(--sage)"></span>
              <span class="reg-dot" style="background:var(--ochre)"></span>
            </span>
            KLens Observatory
          </div>
          <button type="button" class="theme-toggle" id="wiki-theme-toggle" aria-label="Toggle Daylight and Dusk Folio color scheme">
            <span class="theme-label-light">☾ Dusk</span>
            <span class="theme-label-dark">☀ Daylight</span>
          </button>
        </div>
        <div class="brand-title">Reproduction Wiki</div>
        <div class="brand-stats">{len(PLAYBOOKS)} playbooks · {total_videos} videos · {len(lenses)} lens plates · {total_steps} steps · {total_zooms} zooms</div>
      </div>
      <nav class="nav-list" aria-label="Wiki chapters">
        {"".join(sidebar_items)}
      </nav>
      <div class="sidebar-foot">
        <span>Viewport: 1440×900 · 2× Lanczos zooms</span>
        <a class="mono-link" href="Home.md">Markdown Home.md</a>
        <span>Keys: ← / → navigate · Esc closes zoom</span>
      </div>
    </aside>

    <main class="main">
      <section class="wiki-page active" id="page-home" data-page-section="home">
        <header class="page-header">
          <div class="eyebrow">MANUAL REPRODUCTION HANDBOOK · LIVE VERIFIED · KLENS v{html.escape(str(manifest.get('klensVersion', '0.2.0')))}</div>
          <h1>KLens Koopman Spectral Consensus Wiki</h1>
          <p class="subtitle">Walk through every Workbench surface, analytical lens, calibration audit, and 14-paper author validation receipt by hand. Every recorded guide pairs a live 1440×900 H.264 Chromium walkthrough video with full-viewport captures and 2× Lanczos zoomed crops.</p>
        </header>

        <div class="info-box">
          <h2>Quickstart Workbench &amp; CLI Launch</h2>
          <pre class="code-block"><code># Install KLens + pure-CPU ONNX MiniLM &amp; DeBERTa-v3-xsmall NLI encoders
pip install -e ".[semantic]"

# Launch the Unified Research Workbench (http://127.0.0.1:8765)
klens ui

# Or jump directly into a deliberation, run 14-paper replications, or build the Origin Monograph
klens ui samples/debate_bush_clinton_perot_1992_full.json
klens replicate all --mode fast --out-dir out/replications
klens monograph origin --html out/origin.html --video out/origin.mp4</code></pre>
        </div>

        <h2>Native 1080p Archival Monograph Video Theater ({len(monograph_videos)} Compiled Videos)</h2>
        <div class="theater-grid">
          {"".join(theater_cards)}
        </div>

        <h2>Practical Task Playbooks (Start Here: P0 → P6 · Video + Steps)</h2>
        <div class="overview-grid">
          {"".join(playbook_home_cards)}
        </div>

        <h2>Recorded Research Walkthroughs &amp; Complete 27-Lens Visual Atlas (01–15)</h2>
        <div class="overview-grid">
          {"".join(home_cards)}
        </div>

        <h2>Original Source Research &amp; Classical Lineages ({len(RESEARCH_SOURCES)} Entries)</h2>
        <div class="table-wrapper" tabindex="0" role="region" aria-labelledby="sources-caption">
          <table class="data-table" data-testid="home-sources-table">
            <caption id="sources-caption">14 Primary Papers + 4 Foundational Lineages (17 Classical Works) implemented &amp; audited in KLens</caption>
            <thead>
              <tr>
                <th>Paper / Lineage &amp; Authors</th>
                <th>Primary Source</th>
                <th>KLens Modules</th>
                <th>Guides</th>
              </tr>
            </thead>
            <tbody>
              {"".join(home_source_rows)}
            </tbody>
          </table>
        </div>

        <div class="info-box">
          <h2>KLens Original Scientific &amp; Systems Contributions (Credit Boundary)</h2>
          <ul>{orig_lis}</ul>
        </div>

        <h2>Bugs Discovered &amp; Fixed During Walkthrough Verification ({len(BUGS_FIXED)})</h2>
        <div class="table-wrapper" tabindex="0" role="region" aria-labelledby="bugs-caption">
          <table class="data-table">
            <caption id="bugs-caption">Real defects surfaced during live 1440×900 Chromium recordings, fixed at root cause and re-verified</caption>
            <thead>
              <tr>
                <th>ID</th>
                <th>Area &amp; Files</th>
                <th>Symptom / Root Cause</th>
                <th>Fix &amp; Verification</th>
              </tr>
            </thead>
            <tbody>
              {"".join(bug_rows)}
            </tbody>
          </table>
        </div>
      </section>

      {"".join(guide_sections)}
      {atlas_section}
      {cli_section}
    </main>
  </div>

  <dialog class="lightbox" id="lightbox" closedby="any" aria-label="Zoomed image viewer">
    <div class="lightbox-inner">
      <div class="lightbox-bar">
        <span class="badge-zoom">CLICK-TO-ZOOM INSPECTOR</span>
        <form method="dialog">
          <button class="lightbox-close" type="submit">Close (Esc)</button>
        </form>
      </div>
      <img id="lightbox-img" src="" alt="" />
      <div class="lightbox-cap" id="lightbox-cap"></div>
    </div>
  </dialog>

  <script>
    const pageOrder = {json.dumps(page_order)};
    const navButtons = Array.from(document.querySelectorAll('.nav-item'));
    const sections = Array.from(document.querySelectorAll('.wiki-page'));
    const lightbox = document.getElementById('lightbox');
    const lightboxImg = document.getElementById('lightbox-img');
    const lightboxCap = document.getElementById('lightbox-cap');

    // System-aware two-state color-scheme toggle (Modern Web Guidance)
    const schemeMeta = document.querySelector('meta[name="color-scheme"]');
    const STORAGE_KEY = 'klens-wiki-color-scheme';
    function systemScheme() {{
      return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }}
    function renderedScheme() {{
      const cur = schemeMeta?.content;
      if (cur === 'dark' || cur === 'light') return cur;
      return systemScheme();
    }}
    function applyStoredScheme(val) {{
      if (schemeMeta) schemeMeta.content = (val === 'light' || val === 'dark') ? val : 'light dark';
    }}
    document.getElementById('wiki-theme-toggle')?.addEventListener('click', () => {{
      const target = renderedScheme() === 'dark' ? 'light' : 'dark';
      if (target === systemScheme()) {{
        try {{ localStorage.removeItem(STORAGE_KEY); }} catch (_) {{}}
        applyStoredScheme(null);
      }} else {{
        try {{ localStorage.setItem(STORAGE_KEY, target); }} catch (_) {{}}
        applyStoredScheme(target);
      }}
    }});
    window.addEventListener('storage', e => {{
      if (e.key === STORAGE_KEY) applyStoredScheme(e.newValue);
    }});

    function showPage(pageId, pushHash = true) {{
      const target = pageOrder.includes(pageId) ? pageId : 'home';
      sections.forEach(s => s.classList.toggle('active', s.dataset.pageSection === target));
      navButtons.forEach(b => b.classList.toggle('active', b.dataset.page === target));
      if (pushHash) {{
        history.replaceState(null, '', '#' + target);
      }}
      window.scrollTo({{ top: 0, behavior: 'instant' }});
    }}

    navButtons.forEach(btn => btn.addEventListener('click', () => showPage(btn.dataset.page)));
    document.querySelectorAll('[data-jump]').forEach(el => {{
      el.addEventListener('click', () => showPage(el.dataset.jump));
      if (el.getAttribute('role') === 'button') {{
        el.addEventListener('keydown', e => {{
          if (e.key === 'Enter' || e.key === ' ') {{
            e.preventDefault();
            showPage(el.dataset.jump);
          }}
        }});
      }}
    }});

    document.querySelectorAll('img.zoomable').forEach(img => {{
      img.addEventListener('click', () => {{
        lightboxImg.src = img.src;
        lightboxImg.alt = img.alt;
        lightboxCap.textContent = img.dataset.caption || img.alt;
        lightbox.showModal();
      }});
    }});

    // Fallback light-dismiss for browsers without HTMLDialogElement closedBy
    if (lightbox && !('closedBy' in HTMLDialogElement.prototype)) {{
      lightbox.addEventListener('click', event => {{
        if (event.target !== lightbox) return;
        const rect = lightbox.getBoundingClientRect();
        const inside = rect.top <= event.clientY && event.clientY <= rect.top + rect.height
          && rect.left <= event.clientX && event.clientX <= rect.left + rect.width;
        if (!inside) lightbox.close();
      }});
    }}

    document.addEventListener('keydown', e => {{
      if (lightbox && lightbox.open) return;
      if (e.target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName)) return;
      const current = sections.find(s => s.classList.contains('active'))?.dataset.pageSection || 'home';
      const idx = pageOrder.indexOf(current);
      if (e.key === 'ArrowRight' && idx < pageOrder.length - 1) showPage(pageOrder[idx + 1]);
      if (e.key === 'ArrowLeft' && idx > 0) showPage(pageOrder[idx - 1]);
    }});

    document.querySelectorAll('.atlas-filter-btn').forEach(btn => {{
      btn.addEventListener('click', () => {{
        const fam = btn.dataset.lensFamily;
        document.querySelectorAll('.atlas-filter-btn').forEach(b => b.classList.toggle('active', b === btn));
        document.querySelectorAll('.lens-atlas-card').forEach(card => {{
          card.hidden = fam !== 'all' && card.dataset.lensFamily !== fam;
        }});
      }});
    }});

    window.addEventListener('hashchange', () => showPage(location.hash.replace(/^#/, ''), false));
    showPage(location.hash.replace(/^#/, '') || 'home', false);
  </script>
</body>
</html>
"""


def main() -> None:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(
            f"Missing manifest: {MANIFEST_PATH}. Run node scripts/record_wiki_walkthroughs.mjs first."
        )

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    visuals = (
        json.loads(VISUALS_MANIFEST_PATH.read_text(encoding="utf-8"))
        if VISUALS_MANIFEST_PATH.exists()
        else {"lenses": [], "monographVideos": []}
    )
    walkthroughs = manifest["walkthroughs"]
    GUIDES_DIR.mkdir(parents=True, exist_ok=True)
    PLAYBOOKS_DIR.mkdir(parents=True, exist_ok=True)

    stale_cli = GUIDES_DIR / "11-automated-cli-benchmarks-and-verification.md"
    if stale_cli.exists():
        stale_cli.unlink()

    (WIKI_DIR / "Home.md").write_text(build_home_md(manifest, visuals), encoding="utf-8")
    for p_idx, pb in enumerate(PLAYBOOKS):
        (PLAYBOOKS_DIR / f"{pb['slug']}.md").write_text(build_playbook_md(p_idx), encoding="utf-8")
    for idx, wt in enumerate(walkthroughs):
        (GUIDES_DIR / f"{wt['slug']}.md").write_text(build_walkthrough_md(idx, walkthroughs, visuals), encoding="utf-8")
    (GUIDES_DIR / f"{ATLAS_SLUG}.md").write_text(build_lens_atlas_md(walkthroughs, visuals), encoding="utf-8")
    (GUIDES_DIR / f"{CLI_SLUG}.md").write_text(build_cli_guide_md(walkthroughs), encoding="utf-8")
    (WIKI_DIR / "index.html").write_text(build_index_html(manifest, visuals), encoding="utf-8")

    print(
        f"Built KLens wiki: {WIKI_DIR / 'Home.md'}, {len(PLAYBOOKS)} playbooks in {PLAYBOOKS_DIR}, "
        f"{len(walkthroughs) + 2} guides in {GUIDES_DIR} ({len(visuals.get('lenses', []))} lens plates, "
        f"{len(walkthroughs) + len(visuals.get('monographVideos', []))} MP4 videos), "
        f"and interactive reader {WIKI_DIR / 'index.html'}"
    )


if __name__ == "__main__":
    main()
