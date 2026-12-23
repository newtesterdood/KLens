# KLens Step-by-Step Replication, Configuration & Validation Guide

Reproduce every KLens analysis, comparative study, calibration audit, and 14-paper verification receipt directly inside the **Unified Research Workbench (`klens ui`)**. Every interactive control exposes a copyable **CLI equivalent** for headless scripting and CI automation.

- **Full verified bibliography:** [`docs/REFERENCES.md`](REFERENCES.md) · [`REFERENCES.bib`](../REFERENCES.bib) · [`CITATION.cff`](../CITATION.cff)
- **Workbench UI specification:** [`docs/design-system/WORKBENCH_SPEC.md`](design-system/WORKBENCH_SPEC.md)
- **Published external benchmark reports:** [`REPLICATION_BENCHMARK_REPORT.md`](REPLICATION_BENCHMARK_REPORT.md) · [`FULL_CORPUS_BENCHMARK_REPORT.md`](FULL_CORPUS_BENCHMARK_REPORT.md) · [`PHILOSOPHICAL_DISCOURSE_BENCHMARK_REPORT.md`](PHILOSOPHICAL_DISCOURSE_BENCHMARK_REPORT.md) · [`ROSETTA_AND_CALIBRATION_REPORT.md`](ROSETTA_AND_CALIBRATION_REPORT.md)

---

## Step 0 — Install & Open the Research Workbench

```bash
git clone https://github.com/newtesterdood/KLens.git
cd KLens
python3 -m venv .venv && source .venv/bin/activate

# Core install + pure-CPU ONNX Semantic/NLI encoders (MiniLM + DeBERTa-v3-xsmall)
pip install -e ".[semantic]"

# Launch the Unified Research Workbench (opens http://127.0.0.1:8765)
klens ui
```

> **Optional extras & system tools:** Install `pip install -e ".[api,dev]"` for the FastAPI runtime and `pytest` suite. Having `node` (for SVG plates), `rsvg-convert` (for PNG/PDF plate exports), and `ffmpeg` (for MP4 walkthrough exports) on `PATH` unlocks every format inside the **Exports ▾** menu.

Click **▶ Run Demo** in the top-right masthead for an instant 6-agent sanity check that verifies your environment and opens the live 3D Journey stage.

---

## Step 1 — Configure Your Study in the Workbench

At the top of the Workbench, the **Run Configuration** bar controls the shared settings used across **Corpus**, **Inspect Re-Run**, **Compare**, and **Replicate**. Only the 4 everyday settings show by default; expand **`Advanced Analysis, Certification & Cast Flags`** whenever you need Split Conformal calibration, hierarchical scaling, or custom NLI hypotheses.

![KLens Unified Research Workbench — 01 Corpus & Ingest with Expanded Configuration](../assets/vis/workbench_corpus_config.png)

### Workbench Controls & When to Use Them

| Workbench Control | Options (Default) | Purpose | CLI Equivalent |
| :--- | :--- | :--- | :--- |
| **Encoder** | `hybrid` *(default)*, `dense`, `tfidf`, `tfidf-300` | `hybrid` blends semantic embeddings + NLI stance polarity; `tfidf` runs fast zero-model lexical baselines | `--encoder` |
| **Backbone** | `minilm` *(default)*, `bge-base`, `e5-base`, `gte-modernbert`, `me5-base`, `pm-mpnet`, `pm-minilm` | Select embedding backbone; pair `me5-base` + `pm-mpnet` for multilingual corpora | `--backbone` |
| **Threshold Mode** | `adaptive` *(default)*, `fixed` | `adaptive` uses within-trace round-shuffled null calibration; `fixed` reproduces static thresholds | `--threshold-mode` |
| **Theme** | `daylight` *(Archival Cotton)*, `dusk` *(Dusk Folio)* | Toggle reading surface across Workbench, Journey, Folio, and exported plates | `--ui-theme` |
| **Calibration Dir** *(Advanced)* | Directory path (e.g., `samples`) | Enables exact finite-sample **Split Conformal Prediction** (`arXiv:2610.28285`) | `--calibration-dir` |
| **Proposition** *(Advanced)* | Free-text claim | Explicit NLI hypothesis for Belief Engine stance scoring (`arXiv:2605.15343`); leave blank for Round-1 anchors | `--proposition` |
| **Precision** *(Advanced)* | `int8` *(default)*, `fp32` | Choose `fp32` for strict batch-size invariance during calibration | `--precision` |
| **Solver / Hierarchical** *(Advanced)* | `auto`, `primal`, `dual` · `--hierarchical` · Max Factions (`8`) | Macro-faction coarse-graining for large groups ($N \ge 12$, `arXiv:2506.15589`) | `--solver` · `--hierarchical` · `--max-factions` |
| **T_cert Limit** *(Advanced)* | `50` *(default)* | Round threshold triggering deadline breach alerts | `--t-cert-limit` |
| **Max Speakers / Narrator** *(Advanced)* | Blank (all) · `context_only` *(default)* or `manifold` | Cap manifold cast size and isolate `[Narrator]` prose from active speakers | `--max-speakers` · `--narrator-mode` |

Click **Copy CLI** at the bottom of the configuration plate at any time to grab the exact reproducible command for your current settings.

---

## Step 2 — Inspect, Playback, Counterfactual Steering & Exports

1. In **`01 · Corpus & Ingest`**, search by title/speaker or filter by domain (`Legal`, `Political`, `Finance`, `Game`, `Negotiation`, `Dialogue`), then click **Open 3D Journey** (or **Open Folio**).
   - **Working with raw books, scripts, or your own files?** Expand **`Upload Transcript or Diarize Raw Narrative`**, choose a `.json`/`.jsonl`/`.txt`/`.md` file (or paste text), optionally expand **Diarizer Options** (`rules` / `onnx` / `local-llm`, turns per round, max speakers), and click **Diarize (ingest)** → **Inspect 3D Journey** (or **Pin as Run A / B**).
2. KLens opens the deliberation inline in **`02 · Inspect & Playback`** and adds it to the persistent **Session Run Tray**:
   - **Switch surfaces live:** Toggle **3D Journey** (animated Boltzmann potential wells), **2D Folio** (broadsheet + Round Tomograph + 26 SVG lenses), **Observatory** (dark WebGL potential wells), or **Monograph**, or click **Pop Out ↗** for a dedicated window.
   - **Iterate on parameters:** Adjust any setting in the Configuration bar and click **Re-Run w/ Config** — KLens runs the same trace under the new config and pins the previous run as **A** and the new run as **B**.
   - **Run counterfactual interventions:** Expand **`Counterfactual Steering Simulator`**, drag **Blend Strength $\alpha$** and **Intervention Onset Round**, and click **Simulate Steering**. KLens computes the baseline-vs.-steered contraction curve in milliseconds on the cached read-only `.Z.npz` tensor without mutating state.
   - **Export publication artifacts:** Click **Exports ▾** to download standalone offline HTML (Journey/Folio/Observatory), static **SVG / PNG / PDF** plates for any of the 26 lenses, Telemetry & Conformal CSV, `.klens.json` bundle, `.Z.npz` state tensor, Walkthrough MP4 video, or Legacy Matplotlib PNG.

![KLens Unified Research Workbench — 02 Inspect & Playback with Counterfactual Steering Simulator](../assets/vis/workbench_inspect_shortcut.png)

<details>
<summary>CLI equivalent (headless single-trace run & exports)</summary>

```bash
klens run samples/debate_bush_clinton_perot_1992.json \
  --encoder tfidf \
  --conformal-csv \
  --output out/debate_1992.csv \
  --bundle out/debate_1992.klens.json \
  --z-sidecar out/debate_1992.Z.npz \
  --style shortcut \
  --plot out/debate_1992_shortcut.png
```

</details>

---

## Step 3 — Comparative A/B & Multi-Run Analysis

Open **`03 · Compare`** (or click **Compare A ↔ B** on the right edge of the Session Run Tray):

1. Pick a **Comparison Mode**:
   - **Two Corpus Traces (A vs. B):** Compare two different transcripts under matched settings (e.g., *1992 Bush–Clinton–Perot* vs. *1960 Kennedy–Nixon*).
   - **Same Trace · Two Configs:** Hold one deliberation fixed and compare two encoders, backbones, threshold modes (`adaptive` vs. `fixed`), or NLI propositions side-by-side.
   - **Pinned Session Runs (Run A vs. Run B):** Compare any two runs pinned from the Corpus, Upload/Diarizer, or **Re-Run w/ Config**.
2. Optionally set **Exclude Speakers** (e.g., moderators) and custom display labels, then click **Run Comparative Analysis**.
3. Explore progressively across three layers:
   - **Delta KPI Broadsheet & Verdict:** Compare $\Delta K^*_{\Delta}$ (backbone-invariant), $\Delta|\lambda_2|$, $\Delta T_{\text{cert}}$, $\Delta T_{\text{CK}}$, $\Delta\text{RMS Spread}$, and $\Delta\text{FCR}$, with automatic **Epistemic Guards** (such as cast-size mismatch alerts). Click **Export JSON** to archive the full comparison payload.
   - **Aligned Trajectory Overlay:** Switch between `Spread D(t)`, `|λ₂(t)|`, and `K*(t)` to compare round-by-round evolution directly.
   - **Synced Visual Diff & Round Step-Through:** Choose any of the **26 Archival SVG lenses** (`triad`, `paths`, `conformal`, `integrity`, `geometry`, `leverage`, `channels`, etc.) and scrub or click **▶ Step** to advance Run A and Run B in lockstep — or toggle **Dual 3D Journey** / **Dual 2D Folio** for live side-by-side interactive surfaces.
   - **Multi-Run Session Matrix:** Sort every analyzed run in your session by any KPI column and click **Export Matrix CSV**.

![KLens Unified Research Workbench — 03 Comparative Analysis with Overlay SVG and Synced Triad Visual Diff](../assets/vis/workbench_compare_ab.png)

<details>
<summary>CLI equivalent (headless K-Channels A/B comparison)</summary>

```bash
klens compare \
  samples/debate_bush_clinton_perot_1992.json \
  samples/debate_kennedy_nixon_1960.json \
  --encoder tfidf \
  --json out/compare_1992_vs_1960.json
```

</details>

---

## Step 4 — Multi-Backbone Calibration & C4 Epistemic Audit

Open **`04 · Calibrate`** to audit cross-backbone stability, dense-vs.-hybrid consistency, and LOTO causal placebos across a corpus directory:

1. Enter the **Corpus Directory** (default `samples`) and **Max Traces** cap (`3`–`5` for a quick check; raise for full-corpus sweeps).
2. Check one or more **Backbones** (`minilm`, `bge-base`, `e5-base`, `gte-modernbert`, `me5-base`, `pm-mpnet`, `pm-minilm`, `tfidf` — check 2+ to evaluate cross-backbone dense agreement).
3. Expand **`Advanced Calibration Options`** if you need `fp32` precision or want to toggle `--no-hybrid` / `--no-placebos`.
4. Click **Run Calibration & Render C4 Plate** to view the loaded-trace summary, consistency tables, and the inline **Plate C4 · Encoder Trade-Offs & Calibration Diagnostics** SVG. Use **Export JSON** and **Export C4 SVG** to save artifacts.

![KLens Unified Research Workbench — 04 Multi-Backbone Calibration & Inline C4 Plate](../assets/vis/workbench_calibrate_c4.png)

<details>
<summary>CLI equivalent (headless corpus calibration)</summary>

```bash
# Fast lexical smoke calibration
klens calibrate samples --backbones tfidf --no-hybrid --no-placebos --max-traces 4 \
  -o out/cal_tfidf.json --plot out/cal_c4_tfidf.svg

# Cross-backbone ONNX calibration
klens calibrate samples --backbones minilm bge-base --precision fp32 \
  -o out/cal_cross_backbone.json --plot out/cal_c4_cross.svg
```

</details>

---

## Step 5 — Deterministic 14-Paper Replication & Receipts

Open **`05 · Replicate & Lineage`** to run machine-verified replications for all **14 primary papers** implemented in KLens, browse the **4 Foundational Lineages**, and inspect interactive **Monographs**:

1. **Filter & Cite:** Narrow papers by **Module** or **Lens**, and click **BibTeX**, **Markdown**, **JSON**, or **Table** to copy verified citations.
2. **Choose Replication Mode (Optional):** Expand **`Replication & Monograph Options`** to pick:
   - **`fast`** *(default)* — runs against each paper's canonical bundled dataset.
   - **`active_source`** — runs the paper's evaluator against any custom transcript selected in **`--input`**.
   - **`full`** — multi-dataset cross-trace evaluation.
   - Check **`--with-receipt`** to embed the live verification receipt directly inside any **Paper Monograph**.
3. **Execute & Inspect:**
   - Click **Replication Receipt** on any paper card to verify its assertions live — passing checks render in Verdigris Sage (`4/4 checks`, timing, verdict) with a 1-click **Download `.replication.json`** button.
   - Click **Replicate All (14)** in the section header to run the entire suite at once and download the unified **`klens_replication_manifest.json`**.
   - Click **Monograph** on any card (or **Origin Monograph** in the header) to read the interactive scrollytelling walkthrough inline.

![KLens Unified Research Workbench — 05 14-Paper Replications, Full Citations & Passing Receipts](../assets/vis/workbench_replicate_receipts.png)

### Complete 14-Paper Replication Reference

| # | Paper ID | Verified Citation | Default Bundled Dataset | Key Verified Checks |
| ---: | :--- | :--- | :--- | :--- |
| 1 | `2608.05956` | Khan & Dey (2026), *arXiv:2608.05956* | `samples/real_llm_negotiation_gpt4_coop.json` | Finite $\|\lambda_2\|$, walk-forward error/conf, operator norm overshoot, contractive area |
| 2 | `2610.28285` | Dey & Marchetti (2026), *arXiv:2610.28285* | `samples/debate_bush_clinton_perot_1992_full.json` | Split vs. empirical CP mode, $q_{1-\delta}$, $\kappa(W)$ guard, $T_{\text{CK}}$, Thm 2 margin |
| 3 | `2506.15589` | Bakker (2025), *arXiv:2506.15589* | `samples/fomc_emergency_covid_mar2020.json` | Hierarchical macro-coarse-graining, basin count, Hungarian migrations |
| 4 | `2602.03794` | Yang, Qu, Wen, Shi, Wen, Zhang, Wierman & Gu (2026), *arXiv:2602.03794* | `samples/fomc_monetary_policy_aug2011.json` | Effective channels $K^*$, $K^*/N_{\text{active}}$ utilization, LOO $\Delta K^*$ keystones |
| 5 | `2603.20324` | Maryanskyy, Budnikov & Kaliyev (2026), *arXiv:2603.20324* | `samples/real_llm_negotiation_targeted_adv.json` | Orthogonal MAD $Z$, procedural chair split, Contrarian angle, 3-way applicability |
| 6 | `2612.03780` | Kong, Xie, Wu, Gao & Ma (2026), *arXiv:2612.03780* | `samples/real_llm_debate_des_moines.json` | Dimension-adaptive novelty decay, ECP trigger, FCR epistemic guard |
| 7 | `2605.15343` | Yang, Flechtner, Dailisan & Bakker (NeurIPS 2026), *arXiv:2605.15343* | `samples/real_llm_debate_bitcoin.json` | Log-odds $(u, a)$ fit, stance-source badge, low-$R^2$ ghost guard |
| 8 | `2606.00820` | Hao, Wu, Qiu, Xiao, Xu, Zheng & Qin (2026), *arXiv:2606.00820* | `samples/real_llm_debate_bee_sting.json` | 4-way stance-move taxonomy, echo share, 37% self-flip reference |
| 9 | `2608.02827` | Okawa (ICML 2026), *arXiv:2608.02827* | `samples/llm_safety_consensus.json` | 2D Convergence Guard ($\|\lambda_2\|$ × $K^*/N$), polytope topology, bifurcation warnings |
| 10 | `2602.12583` | He, Zhang, Kovalchuk, Li & Sedakov (2026), *arXiv:2602.12583* | `samples/debate_kennedy_nixon_1960_full.json` | Topological phase sequence, pivot count, frame rotation, lead-lag $L_{ij}$ |
| 11 | `2410.19685` | Aranda, Díaz, Gaona & Valencia (2024), *arXiv:2410.19685* | `samples/senate_ai_oversight_hearing_2023.json` | `SilencePolicy.GATED`, read-only `Z_cf`, `spoken_mask <= present_mask` invariant |
| 12 | `1009.2653` | Acemoglu, Como, Fagnani & Ozdaglar (2013), *Math. Oper. Res.* | `samples/city_council_policy_meeting.json` | Observed-speech Anchor gate ($\ge \lceil 0.5T \rceil$), holdout count, anchoring $a$ |
| 13 | `guo2015_echo` | Guo, Blundell, Wallach & Heller (AISTATS 2015) | `samples/scotus_bruen_oral_argument.json` | Origin-stratified rows, LOTO `(Cohesion, Directionality)`, Q7 $\alpha_{95\%}$ bound |
| 14 | `1112.3670` | Danescu-Niculescu-Mizil, Lee, Pang & Kleinberg (WWW 2012) | `samples/scotus_trump_v_us_2024.json` | *Power Sets Agenda* opener alignment advantage & directed framing lead-lag |

<details>
<summary>CLI equivalents (single paper, custom transcript, full 14-paper suite & monographs)</summary>

```bash
# Replicate all 14 papers and write receipts + manifest.replication.json
klens replicate all --mode fast --encoder tfidf --out-dir out/replications

# Replicate a single paper on its canonical dataset
klens replicate 2610.28285 --mode fast --out-dir out/replications

# Replicate against a custom transcript
klens replicate 2608.05956 --mode active_source \
  --input samples/debate_bush_clinton_perot_1992.json \
  --out-dir out/replications

# Compile a paper monograph with embedded receipt or Origin monograph
klens monograph 2610.28285 --with-receipt --html out/monograph_2610_28285.html --video out/monograph_2610_28285.mp4
klens monograph origin --html out/origin.html --video out/origin.mp4
```

</details>

---

## Step 6 — Validation & Verification

### 6.1 Original-Author Validation Protocol (In-Workbench Audit)

If you are an author of one of the 14 cited papers validating that KLens instruments your equations faithfully and respects your paper's scope boundaries, run this 4-click check entirely inside `klens ui`:

1. **Open `05 · Replicate & Lineage`** and locate your paper card (or filter by `--module` / `--lens`). Every card shows your exact **Key Claim**, **Epistemic Guard** (credit boundary & honest limits), instrumented Python **Modules**, canonical **Dataset**, and clickable **Inspect Lens** chips.
2. **Click `Validate Receipt`** on your card. The card expands into a live **Author Validation Receipt** displaying:
   - **Provenance strip:** `PASS/FAIL`, replication mode, encoder/backbone, canonical dataset path, cryptographic `dataset_sha256` prefix, and runtime.
   - **Observed vs. Expected Assertions table (`checks[]`):** every formal assertion check with its exact observed value and mathematical expectation.
   - **Active Epistemic Guards (`guards[]`):** live status badges (`pass`, `caution`, `guard_active`, `info`) flagging condition-number spikes, non-exchangeable calibration warnings, low-$R^2$ ghosts, or unsupervised saturation limits.
   - **Instrumented Metrics (`<details>`):** every exact scalar/dictionary observable emitted for your paper.
3. **Click `Inspect <primary_lens> Plate`** (or any clickable lens chip on the card) to jump straight into **`02 · Inspect & Playback → Lens Plate (27)`** with the **Instrumentation & Visual Justification** drawer automatically expanded above the vector plate—showing the **Mathematical Invariant**, **Why This Representation?**, **Visual Channels**, **Blind Spots & Epistemic Guard**, and **Author Validation Check** right beside the live SVG.
4. **Click `Evidence Ledger Plate`** (or open **`Monograph`** with `--with-receipt` checked) to inspect the **Credit Boundary** separating your original paper's proven scope from KLens's extensions and any empirical falsifications observed on external corpora.

![KLens Workbench — Author Validation Receipt Expanded in 05 Replicate & Lineage](../assets/vis/workbench_author_receipt.png)

![KLens Workbench — Direct Analytical Lens Plate & Instrumentation Justification Drawer](../assets/vis/workbench_lens_justification.png)

### 6.2 In-Workbench End-to-End Checks

1. **Replication Receipts (`05 · Replicate & Lineage`):** Confirm every card reports **Sage green `PASS`** (`k/k checks`) with zero unexpected `FAIL` badges; click **Download `.replication.json`** (or **Download Manifest JSON** after **Replicate All (14)**) to archive the full `klens.replication.v1` audit trail (`dataset_sha256`, `cli_repro_command`, `checks[]`, `guards[]`, `metrics{}`).
2. **Counterfactual Read-Only Check (`02 · Inspect & Playback`):** Run **Simulate Steering** and confirm the pill confirms `Computed in <XX> ms (read-only Z.npz)` and that terminal norm reduction and $\Delta|\lambda_2|$ move smoothly as you sweep $\alpha$.
3. **Comparative Epistemic Guards (`03 · Compare`):** Confirm **Epistemic Guards** surface whenever cast sizes or encoders differ, open the **Why This Lens for Side-by-Side Diff?** drawer inside **Synced Visual Diff**, and verify round-by-round agreement across `triad`, `paths`, `conformal`, and `integrity`.
4. **Live Causal Streaming (`06 · Live Stream`):** Click **Start & Connect WS Stream** and push turns to verify `<60 ms` `StreamDelta` latency pills, 4-phase instrument warm-up (`genesis` → `ignition`), and proactive DISSENT intervention cards when turns echo without novelty.

### 6.3 Automated Receipt Hash & Test Suite Validation

Verify a downloaded receipt's cryptographic SHA-256 dataset hash and run the automated validation suites:

```bash
# 1. Verify a downloaded .replication.json receipt against its transcript on disk
python -c "
import hashlib, json, pathlib
r = json.loads(pathlib.Path('out/replications/2610.28285.replication.json').read_text())
actual = 'sha256:' + hashlib.sha256(pathlib.Path(r['dataset_path']).read_bytes()).hexdigest()
assert r['passed'] is True, f'Replication failed: {r[\"verdict\"]}'
assert r['dataset_sha256'] == actual, f'SHA mismatch: {actual} != {r[\"dataset_sha256\"]}'
print('VERIFIED:', r['paper_id'], r['verdict'], actual[:20])
"

# 2. Automated validation suites
pytest -v tests/test_references.py                     # All 14 paper replications + BibTeX & bundle sync
pytest -v tests/test_api.py                            # Live Workbench server, Compare, Re-run, Exports, <60ms WS
pytest -v tests/test_journey_ui.py tests/test_folio_ui.py  # 3D Journey, 2D Folio & Archival Cotton tokens
pytest -v tests/test_math_rigor.py tests/test_causal_stream.py  # Koopman & causal streaming invariants
```

<details>
<summary>Large-scale external corpus benchmark harnesses (CLI batch scripts)</summary>

To regenerate the multi-hundred-trace external benchmark reports (downloads public HuggingFace/GitHub corpora into gitignored `research/`):

```bash
python scripts/replicate_real_app.py              # 5-pillar external replication (Werewolf, Negotiation, FOMC, DEBATE_LLM, MALLM)
python scripts/replicate_hybrid_upgrade.py        # Hybrid ONNX MiniLM + DeBERTa-v3 NLI upgrade
python scripts/run_full_corpus_benchmark.py       # 975-trace × 4-backbone calibration & congruence benchmark
python scripts/run_philosophical_benchmark.py     # 286-trace long-horizon philosophical discourse benchmark
python scripts/calibrate_geometry_consistency.py  # Adaptive null self-calibration audit
```

</details>
