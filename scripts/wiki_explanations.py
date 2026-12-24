from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from klens.references.registry import (  # noqa: E402
    FOUNDATIONAL_LINEAGES,
    KLENS_ORIGINAL_CONTRIBUTIONS,
    PRIMARY_PAPERS,
)

# Authoritative literature list built directly from src/klens/references/registry.py
RESEARCH_SOURCES: list[dict[str, Any]] = [
    {
        "id": p.id,
        "title": p.title,
        "authors": f"{p.authors} ({p.year})",
        "venue": p.venue_or_arxiv,
        "url": p.url,
        "modules": list(p.modules),
        "primary_lenses": list(p.primary_lenses),
        "default_dataset": p.default_dataset,
        "key_claim": p.key_claim,
        "epistemic_guard": p.epistemic_guard,
        "kind": "primary",
    }
    for p in PRIMARY_PAPERS
] + [
    {
        "id": lin.id,
        "title": f"Foundational Lineage · {lin.title}",
        "authors": "; ".join(lin.citations[:3]) + (" et al." if len(lin.citations) > 3 else ""),
        "venue": f"{len(lin.citations)} classical works",
        "url": "",
        "modules": list(lin.modules),
        "primary_lenses": list(lin.primary_lenses),
        "default_dataset": "",
        "key_claim": lin.summary,
        "epistemic_guard": "Classical mathematical and HCI foundation indexed in docs/REFERENCES.md & REFERENCES.bib.",
        "kind": "lineage",
    }
    for lin in FOUNDATIONAL_LINEAGES
]

GUIDE_SOURCE_IDS: dict[str, list[str]] = {
    "01-workbench-corpus-config-and-demo": [
        "2608.05956",
        "2602.03794",
        "generalized_fisheye_views",
    ],
    "02-3d-journey-and-2d-folio-surfaces": [
        "2608.05956",
        "2410.19685",
        "2506.15589",
        "generalized_fisheye_views",
    ],
    "03-triad-dissent-and-procedural-chairs": [
        "2603.20324",
        "2608.05956",
        "2602.03794",
        "1009.2653",
        "1112.3670",
    ],
    "04-conformal-certification-and-spectral-rigor": [
        "2610.28285",
        "2608.05956",
        "2506.15589",
        "koopman_edmd_rff",
    ],
    "05-integrity-belief-engine-and-nli-stance": [
        "2612.03780",
        "2605.15343",
        "2606.00820",
        "2608.02827",
        "2602.03794",
        "2602.12583",
        "sociophysics_minority_conversion",
    ],
    "06-counterfactual-steering-and-rerun": [
        "2608.05956",
        "2610.28285",
        "1112.3670",
        "2605.15343",
    ],
    "07-comparative-ab-and-multi-run-matrix": [
        "2602.03794",
        "2608.05956",
        "2610.28285",
        "representational_congruence",
    ],
    "08-calibration-and-epistemic-bedrock": [
        "guo2015_echo",
        "1112.3670",
        "2410.19685",
        "2605.15343",
        "2603.20324",
        "representational_congruence",
    ],
    "09-14-paper-replications-and-monographs": [
        "2608.05956",
        "2610.28285",
        "2506.15589",
        "2602.03794",
        "2603.20324",
        "2612.03780",
        "2605.15343",
        "2606.00820",
        "2608.02827",
        "2602.12583",
        "2410.19685",
        "1009.2653",
        "guo2015_echo",
        "1112.3670",
    ],
    "10-diarizer-and-live-websocket-stream": [
        "2612.03780",
        "2608.02827",
        "2410.19685",
        "koopman_edmd_rff",
    ],
    "11-dynamical-basins-flow-and-3d-manifold-lenses": [
        "2608.05956",
        "2506.15589",
        "2410.19685",
        "koopman_edmd_rff",
        "opinion_dynamics",
    ],
    "12-spectral-telemetry-congruence-and-provenance-lenses": [
        "2608.05956",
        "2610.28285",
        "guo2015_echo",
        "representational_congruence",
        "furnas_doi",
    ],
    "13-archival-monographs-and-dual-surface-compare": [
        "2610.28285",
        "2602.03794",
        "2608.05956",
        "furnas_doi",
    ],
    "14-complete-27-lens-visual-atlas": [
        "2608.05956",
        "2610.28285",
        "2506.15589",
        "2602.03794",
        "2603.20324",
        "2612.03780",
        "2605.15343",
        "2606.00820",
        "guo2015_echo",
        "representational_congruence",
    ],
    "15-automated-cli-benchmarks-and-verification": [
        "2608.05956",
        "2610.28285",
        "2602.03794",
        "guo2015_echo",
        "representational_congruence",
    ],
}

GUIDE_EXPLANATIONS: dict[str, dict[str, Any]] = {
    "01-workbench-corpus-config-and-demo": {
        "plain_english": (
            "Before analyzing a Supreme Court argument, FOMC meeting, or multi-agent LLM debate, you need a single "
            "reproducible workspace where every interactive knob maps 1:1 to a deterministic CLI invocation and where "
            "you can verify your local ONNX encoders and visual surfaces in seconds. This walkthrough boots the "
            "Unified Research Workbench (`klens ui`), filters the 31-transcript Corpus Atlas, executes the built-in "
            "6-agent reference demo, switches between Archival Cotton Daylight and Dusk Folio, and opens the live "
            "Instrumentation & Visual Justification drawer."
        ),
        "why_the_math_works": [
            "**CLI-First Parameter Binding:** Every Workbench selector (`--encoder`, `--backbone`, `--threshold-mode`, `--precision`, `--calibration-dir`, `--hierarchical`, `--proposition`) writes straight into `AnalysisRequest` and synthesizes the exact shell command in `#atlas-cli-preview`, eliminating drift between GUI exploration and headless batch runs.",
            "**Per-Trace RMS Hybrid Semantic + NLI Default (`--encoder hybrid`):** Combines `all-MiniLM-L6-v2` semantic embeddings with pure-CPU ONNX `DeBERTa-v3-xsmall` NLI stance polarity scaled to a target RMS ratio `r = 0.266`, preventing narrow-cone anisotropy from distorting stance leverage.",
            "**Instrument Justification Contract (`GET /api/v1/catalog`):** Every surface and analytical plate declares its Mathematical Invariant, perceptual rationale, visual channel mapping, known blind spots, and author validation check directly in the UI.",
        ],
        "how_to_read_output": [
            "**Config Pill & CLI Bar (Step 1):** Confirm `hybrid/minilm · adaptive` appears in the masthead pill and updates immediately as you expand Advanced Certification Flags.",
            "**Session Run Tray (Step 2):** After clicking `▶ Run Demo`, each analyzed run persists as a chip displaying encoder tag, `|λ₂|`, `K*`, and 1-click `A` / `B` pins for instant comparison.",
            "**Dusk Folio & Justification Drawer (Step 3):** Toggling `☾ Dusk` re-themes both the Workbench shell and embedded stage seamlessly while the drawer links straight back to the underlying paper cards.",
        ],
        "falsification": (
            "If `▶ Run Demo` returns non-finite `|λ₂|` or `K*`, logs HTTP 4xx/5xx errors, or fails to synchronize `#atlas-cli-preview` when configuration controls change, halt before trusting downstream multi-trace studies."
        ),
    },
    "02-3d-journey-and-2d-folio-surfaces": {
        "plain_english": (
            "No single view can show both continuous coalition gravity and sentence-by-sentence textual accountability at once. "
            "KLens solves this by projecting the same immutable state tensor `Z` onto peer interactive surfaces: **3D Journey** "
            "sculpts continuous Boltzmann potential wells showing where coalitions attract and where plasmodial veins bridge or oppose, "
            "while **2D Folio** binds every spectral spike and Voice Glyph directly to the verbatim quote that triggered it. "
            "This walkthrough inspects the full 1992 Bush–Clinton–Perot verbatim transcript across Journey, Folio, Observatory, and Exports."
        ),
        "why_the_math_works": [
            "**Causal Additive Boltzmann Potential (`V(x, z) = -ln(ρ + ε)`):** Projects speakers onto online Procrustes-aligned `(PC1, PC2)` coordinates and carves continuous density wells without round-to-round cluster ID jitter or future leakage.",
            "**Epistemic Silence Distinction (`spoken_mask <= present_mask`):** Implements `SilencePolicy.GATED` (motivated by Aranda et al., `2410.19685`): speakers who spoke this round render with solid mineral ink cores, while silent carry-forward listeners render as hollow dotted `SOM+` rings without fabricating ego-motion velocity.",
            "**Shared Immutable State & Dual-Stream Export:** Every surface (`journey`, `folio`, `workbench`, `monograph`) and every export in **Exports ▾** reads from the same `.klens.json` + read-only `.Z.npz` analysis artifact.",
        ],
        "how_to_read_output": [
            "**3D Journey Wells (Step 1):** Deep basins indicate dense coalition agreement; elevated rim trajectories and crimson opposition veins isolate **Ross Perot** outside the Bush–Clinton bilateral axis.",
            "**2D Folio Broadsheet & Round Tomograph (Step 2):** Read the Orrery, Voice Glyphs, and chronological Round Tomograph side by side to trace each spectral inflection back to the exact spoken paragraph.",
            "**Exports ▾ Popover (Step 3):** Confirms zero-CDN standalone HTML (Journey/Folio/Observatory), 27-style Archival plates (`SVG`/`PNG`/`PDF`), Conformal CSV, `.klens.json`, `.Z.npz`, and Walkthrough MP4 are all generated from the active run.",
        ],
        "falsification": (
            "If switching between 3D Journey, 2D Folio, and Observatory alters speaker counts, round counts, or terminal `|λ₂|` / `K*`, or if silent rounds render as solid spoken cores, the shared state contract (`ADR-001`) has diverged."
        ),
    },
    "03-triad-dissent-and-procedural-chairs": {
        "plain_english": (
            "In real deliberations, distance from the room average is notoriously misleading: in a 50/50 split, the mathematical "
            "average sits in an empty no-man's-land ('Phantom Center'), and neutral moderators often look just as 'off-axis' as "
            "adversarial saboteurs. KLens solves both problems via multi-cluster local residuals, the full `0° / 90° / 180° / Outlier` "
            "Geometric Triad, and `procedural_score` gating—separating an adversarial LLM saboteur (`Environmental League`, `✦`) "
            "from a neutral FDA presiding officer (`Dr. LaToya Bonner`, `✧`)."
        ),
        "why_the_math_works": [
            "**Multi-Cluster Local Residuals (Phantom-Center Fix):** Instead of measuring every speaker against one global centroid, KLens clusters substantive factions first and computes each actor's local distance `d_i^local` plus polar angle `θ_i` against the principal contention axis (`0°` Aligned, `90°` Orthogonal, `180°` Antipodal Contrarian, Radial Outlier).",
            "**Procedural Chair Split (`procedural_score`):** Combines interrogative turn structure, brief procedural framing, and neutral turn-taking markers to split `90°` off-axis actors into filled Aubergine stars (`✦` Substantive Orthogonal) vs. outlined Slate compass roses (`✧` Procedural Chair).",
            "**LOO Keystone Quadrants (`leverage`, `Δ|λ₂|^{(-i)} × ΔK^{*(-i)}`):** Removes each speaker counterfactually to distinguish *Principled Holdouts* and *Keystone Stabilizers* from *Redundant Echoes*, paired with directed lexical lead-lag transfer `L_{ij}`.",
        ],
        "how_to_read_output": [
            "**Targeted-Adversary Negotiation Triad (Step 1):** `Environmental League` stands clearly isolated on the Polar Astrolabe with significant `MAD Z` and top mode loading while cooperative stakeholders cluster cleanly.",
            "**Spectral Leverage Quadrant (Step 2):** Positive `ΔK*` identifies diversity keystones whose removal collapses effective channels, whereas negative `Δ|λ₂|` identifies actors whose removal accelerates consensus.",
            "**FDA AdCom Chair Contrast (Step 3):** Acting DFO `Dr. LaToya Bonner` is classified as a Procedural Chair (`✧`) rather than conflated with substantive `180°` clinical contrarians.",
        ],
        "falsification": (
            "If a balanced two-faction debate flags every member as an outlier (Phantom Center regression), or if a neutral presiding chair (`Bonner`, `ALJ Hymes`, `Roberts`) is mislabeled as a substantive saboteur without `procedural_score` separation, the Triad pipeline fails."
        ),
    },
    "04-conformal-certification-and-spectral-rigor": {
        "plain_english": (
            "A raw Koopman eigenvalue `|λ₂| = 0.90` tells you how fast disagreement *might* decay asymptotically, but on finite "
            "real-world transcripts an uncalibrated `C = 1` envelope fails 76–100% of the time—and non-normal matrices can even "
            "surge *upward* transiently before decaying! This walkthrough enables exchangeable **Split Conformal Prediction** "
            "(`--calibration-dir samples`) to certify finite-sample deadline curves `T_CK(ε)`, sweeps RFF dictionary width `D` "
            "to guard against spurious modes, and audits causal 1-step walk-forward predictive skill."
        ),
        "why_the_math_works": [
            "**Split Conformal Koopman Certificates (`arXiv:2610.28285` Thm 1 & Cor 1):** Calibrates the finite-sample envelope prefactor `q_{1-δ}` from held-out trajectory nonconformity scores `s(ζ)` across `--calibration-dir`, certifying simultaneous deadline curves `T_CK(ε) = ceil(ln(ε / q_{1-δ}) / ln(ρ̂))` across all tolerances `ε` without recalibration.",
            "**§IV-4 Conditioning Sweep (`κ(W)` vs. `D`):** Sweeps Random Fourier Feature width `D ∈ {10, 25, 50, 100, 150, 200}` and monitors right-eigenvector condition number `κ(W)` so ill-conditioned dictionary-induced near-unit eigenvalues trigger `SPURIOUS_EIGENVALUE_WARNING`.",
            "**Non-Normal Transient Growth (`spectrum`) & Walk-Forward Rigor (`rigor`):** Overlays exact operator norm `‖K_sub^k‖₂` against `|λ₂|^k` (exposing Henrici non-normality `ν_F` overshoot) and pairs every `T_cert` with causal 1-step out-of-sample `WF Fit Conf` and zero-PCA-distortion `d`-dim alignment shifts `ΔS_{ij}`.",
        ],
        "how_to_read_output": [
            "**Conformal Plate (Step 1):** Solid Indigo envelope borders denote exchangeable `SPLIT CP` (vs. dashed Ochre for non-exchangeable single-trace empirical bounds). Check `q_{1-δ}`, `T_CK(0.05)`, and the §IV-4 `κ(W)` curve.",
            "**Multi-Mode Spectrum (Step 2):** Inspect secondary modes `|λ₃..λ₅|`, complex oscillation periods (limit cycles), and whether `‖K_sub^k‖₂` bulges above `|λ₂|^k`.",
            "**Spectral Rigor (Step 3):** Verify causal walk-forward EDMD beats persistence (`WF Fit Conf`) and read exact full-`d` pairwise shifts `ΔS_{ij}` directly from the matrix.",
        ],
        "falsification": (
            "If enabling `--calibration-dir samples` still reports `rolling_empirical`, hides `q_exact = ∞` when `n_cal < 9` at `δ = 0.10`, or certifies a finite deadline when `|λ₂| >= 1.0`, conformal certification is invalid."
        ),
    },
    "05-integrity-belief-engine-and-nli-stance": {
        "plain_english": (
            "Fast consensus is not always good consensus: a room of LLM agents can stop introducing new evidence and echo one "
            "another into premature lock-in. Conversely, unsupervised text-novelty saturation cannot by itself tell whether a "
            "consensus is factually *true* (correct answers saturate even faster than wrong ones!). This walkthrough runs live "
            "ONNX MiniLM + DeBERTa-v3-xsmall NLI on a real multi-LLM Bitcoin debate to inspect DISSENT Evidence Collapse Point "
            "(ECP), Hao's 4-way stance-move breakdown, Bayesian Belief Engine `(u, a)` profiles, effective channels `K*`, and all 15 Layer-2 geometric primitives."
        ),
        "why_the_math_works": [
            "**DISSENT Evidence Saturation & ECP (`arXiv:2612.03780`):** Measures each turn's dimension-adaptive novelty relative to the cumulative argument pool; consecutive sub-threshold rounds mark the **Evidence Collapse Point (ECP)** for adaptive termination (saving 13.8–18.4% tokens at neutral accuracy).",
            "**Hybrid NLI Belief Engine (`arXiv:2605.15343`) & Hao 4-Way Moves (`arXiv:2606.00820`):** Replaces negation-blind SVD stance proxies with pure-CPU DeBERTa-v3 NLI log-odds updates parameterized by uptake `u` and prior anchoring `a` (dimming fits with `R² < 0.25` into dashed ghosts), while decomposing flips into Novel-Evidence Shifts, Low-Novelty Convergence, Isolation, and Anchored Holds beside the 37% self-flip baseline.",
            "**Effective Channels `K*` (`arXiv:2602.03794`) & 15 Layer-2 Primitives (`geometry.py`):** Computes Gram-matrix participation ratio `K*`, `K*/N_active` utilization, causal NNLS perspective survival, and within-trace round-shuffled null calibration (`--threshold-mode adaptive`) across all 15 non-mutually-exclusive trajectory descriptors.",
        ],
        "how_to_read_output": [
            "**Integrity Plate (Step 1):** Check the **Stance Source** badge (`NLI Auto Anchors` under `hybrid/minilm`), Panel A's Evidence Saturation & ECP curve, Panel B's 4-way move breakdown with 37% footnote, and Panel C's `(u, a)` map.",
            "**Channels Plate (Step 2):** Compare nominal speaker count `N` against effective reasoning channels `K*(t)` and read which named perspectives survive via NNLS into the final consensus.",
            "**Geometry Plate (Step 3):** Inspect multi-label actor scores, `★ Z_null` adaptive significance pips, room-level Polytope/Shear/Limit Cycle badges, and hatched `n/a` cells wherever a descriptor is structurally inapplicable.",
        ],
        "falsification": (
            "If `hybrid/minilm` silently falls back to negation-blind `SVD` without updating the Stance Source badge, if low-`R²` (`<0.25`) fits render as solid high-confidence dots, or if an undefined descriptor (e.g., `bridge_score` with `<2` factions) prints `0.00` instead of hatched `n/a`, the epistemic guard has failed."
        ),
    },
    "06-counterfactual-steering-and-rerun": {
        "plain_english": (
            "Once you see a deliberation stagnating (`|λ₂| ≈ 1.0`), the immediate practical question is: *how much earlier would "
            "structured mediation have brought the room together, and how sensitive are our conclusions to encoder or threshold "
            "choices?* This walkthrough runs a live `<20 ms` counterfactual centroid-blending intervention directly on the cached "
            "read-only `.Z.npz` state tensor, clones the trace under `tfidf/fixed` via **Re-Run w/ Config** (auto-pinning A vs. B), "
            "and inspects the `narrative` NNLS conic synthesis plate."
        ),
        "why_the_math_works": [
            "**Read-Only Counterfactual Shortcut (`POST /api/v1/analyses/{id}/shortcut`):** Applies the deterministic state-space contraction operator `z'_i(t) = z̄(t) + (1 - α)^(t - t₀ + 1) · (z_i(t) - z̄(t))` directly to the immutable `.Z.npz` tensor from onset round `t₀`, recomputing `|λ₂|'`, `T_cert'`, and terminal norm reduction without mutating the archived session.",
            "**Non-Destructive Parameter Iteration (`POST /api/v1/analyses/{id}/rerun`):** Clones the exact source transcript (or uploaded turns) under updated Run Configuration flags and automatically pins the baseline as **Run A** and the variant as **Run B** in the Session Run Tray.",
            "**Asymmetric Framing & NNLS Conic Synthesis (`narrative`):** Solves non-negative least squares (`NNLS`) over faction vectors to separate genuine consensus contribution (`% Conclusion Weight`) from lexical overlap via conic angle `sin(θ_k^+)`.",
        ],
        "how_to_read_output": [
            "**Counterfactual Simulator (Step 1):** Compare the solid Sienna baseline norm curve against the dashed Sage steered curve after the Ochre `Onset R2` marker; check `Baseline |λ₂| → Steered |λ₂|'` and `Computed in XX ms (read-only Z.npz)`.",
            "**Auto-Pinned Session Run Tray (Step 2):** Confirm both `hybrid/minilm` (pinned **A**) and `tfidf` (pinned **B**) appear side by side in the tray with distinct `|λ₂|` and `K*` pills.",
            "**Narrative Plate (Step 3):** Inspect Framing Anchors vs. Co-opted Conceders, catalyst bridge turns, and NNLS conclusion weights.",
        ],
        "falsification": (
            "If setting `α = 0` alters `|λ₂|` or terminal norm, if simulating steering mutates the stored baseline run's metrics, or if **Re-Run w/ Config** overwrites Run A instead of pinning a distinct Run B, the read-only state invariant is violated."
        ),
    },
    "07-comparative-ab-and-multi-run-matrix": {
        "plain_english": (
            "Single-transcript dashboards invite confirmation bias: is `K* = 3.7` high or low, and did changing from lexical "
            "TF-IDF to Hybrid ONNX alter the dynamical verdict? **`03 · Compare`** turns KLens into a controlled A/B laboratory "
            "with three modes (**Two Corpus Traces**, **Same Trace · Two Configs**, and **Pinned Session Runs**), aligned trajectory "
            "overlays, lockstep 27-lens round scrubbing, and a sortable Multi-Run Session Matrix."
        ),
        "why_the_math_works": [
            "**Backbone-Invariant Centered Channels (`K*_delta`, `channels.py`):** Raw uncentered `K*` shifts with embedding cone anisotropy across backbones (`AnisoCos` from `+0.088` on MiniLM to `+0.729` on E5). Comparing centered `ΔK*_delta` alongside `Δ|λ₂|`, `ΔT_cert`, `ΔT_CK`, `ΔRMS Spread`, and `ΔFCR` isolates true dynamical differences.",
            "**Automated Epistemic Guards (`POST /api/v1/compare`):** Emits explicit warnings whenever Run A and Run B differ in cast size (`N_A ≠ N_B`), horizon length, or encoder backend so cross-trace deltas are never misread.",
            "**Synchronized Round-Indexed Visual Diff:** Requests round-sliced SVGs (`?round_idx=k`) for both runs in parallel on any of the 27 lenses (or mounts Dual 3D Journey / Dual 2D Folio iframes) with live mathematical rationale.",
        ],
        "how_to_read_output": [
            "**Delta KPIs & Aligned Overlay (Step 1):** Green/red delta sign conventions automatically invert where lower is better (`|λ₂|`, `T_cert`, `T_CK`, `Spread`, `FCR`). Click `Spread D(t)`, `|λ₂(t)|`, or `K*(t)` to compare trajectories directly.",
            "**Synced Visual Diff (Step 2):** Scrub or click `◀ Prev` / `▶ Step` / `Next ▶` to watch both deliberations evolve in lockstep; expand **Why Directed Paths for Side-by-Side Diff?** to audit lens blind spots.",
            "**Same-Trace Sweep & Session Matrix (Step 3):** Hold one debate fixed while sweeping `hybrid/minilm` vs. `tfidf`, then sort all session runs by `|λ₂|` or `K*` and click **Export Matrix CSV**.",
        ],
        "falsification": (
            "Running **Same Trace · Two Configs** with identical configs must yield `Δ = 0.000` across every KPI; comparing traces with mismatched cast sizes must surface an explicit Epistemic Guard rather than silently comparing raw uncentered `K*`."
        ),
    },
    "08-calibration-and-epistemic-bedrock": {
        "plain_english": (
            "Before trusting geometric descriptors across different embedding models or claiming that speakers 'echo' one another "
            "across rounds, you must audit the measurement instrument itself. KLens's own empirical calibration uncovered two "
            "major traps: sparse speaking masks can manufacture fake `+0.83` correlation even on random vectors, and pooled "
            "lag-echo curves create a 100% Simpson's Paradox illusion of Hawkes accommodation. This walkthrough runs live "
            "cross-backbone calibration (`minilm` + `bge-base`, inspecting the `--precision fp32` batch-invariance control) and audits Epistemic Bedrock plates `C1` and `C2`."
        ),
        "why_the_math_works": [
            "**Multi-Backbone Consistency & `fp32` Batch Invariance (`04 · Calibrate`, Plate `C4`):** Evaluates Tier-1 (4 pure-dense + 3 hybrid) vs. Tier-2/3 Spearman invariance across backbones under `--precision fp32` (eliminating ONNX `int8` `DynamicQuantizeLinear` batch-coupling drift `max_diff = 0.025 → 0.0`).",
            "**3-Way Applicability Conservation (`Plate C1 · applicability`):** Enforces the exact partition `computed_active + not_applicable + sparse_zero == M` across all descriptors so structurally undefined metrics (like `bridge_score` with `<2` non-singleton factions) render as hatched `n/a` rather than corrupting averages with `0.00`.",
            "**Origin-Stratified LOTO Causal Placebos (`Plate C2 · placebos`, `guo2015_echo`):** Replaces pooled lag-echo curves with out-of-trace (LOTO) global cone-centering, origin-round rows (`t = 1..4`), time-reversed vs. matched-topic cross-trace placebos, and the Two-Axis `(Cohesion, Directionality)` Phase Plane.",
        ],
        "how_to_read_output": [
            "**Calibration Tables & Plate C4 (Step 1):** Check loaded trace count, precision badge (`int8` default or `fp32` for batch-invariance audits), `minilm_vs_bge-base` Tier-1 pass rate (`T1 = k/4`), and the inline **Plate C4** SVG with 1-click JSON & SVG export.",
            "**Plate C1 · Applicability (Step 2):** Scan for hatched Warm-Stone `n/a` cells and confirm `computed_active + not_applicable + sparse_zero` sums cleanly across the descriptor tiers.",
            "**Plate C2 · Placebos (Step 3):** Check origin-stratified rows (`t = 1..4`) and verify whether a trace sits in Reversible Topic Cohesion (`Cohesion > 0, Directionality ≈ 0`) vs. Causal Peer Uptake (`fwd - rev > 0`).",
        ],
        "falsification": (
            "If `C1` silently imputes `0.00` on a single-faction `bridge_score`, if `C2` plots pooled lag curves without origin stratification, or if cross-backbone `fp32` runs fail to populate Plate C4, the epistemic audit layer is broken."
        ),
    },
    "09-14-paper-replications-and-monographs": {
        "plain_english": (
            "Academic toolkits routinely claim they 'implement' a paper without proving that its equations, edge cases, and "
            "scope boundaries hold on live data. KLens embeds an executable **Author Validation Protocol** directly into "
            "**`05 · Replicate & Lineage`**: every one of the 14 primary papers has a live validator emitting a cryptographic "
            "SHA-256 dataset hash, formal Observed-vs.-Expected assertion table, active Epistemic Guards, downloadable "
            "`.replication.json` receipt, 1-click jump to its justifying SVG plate, and an Archival Monograph."
        ),
        "why_the_math_works": [
            "**Deterministic Machine-Verified Receipts (`klens.replication.v1`):** Executes each paper's evaluator (`src/klens/references/replicate.py`) in `fast` (canonical dataset), `active_source` (any custom transcript), or `full` (multi-dataset) mode, hashing the exact dataset bytes (`sha256:...`) and checking every formal invariant.",
            "**Strict Credit Boundary (`Plate R1 · replication_evidence` & `registry.py`):** Explicitly separates each cited paper's proven scope from KLens's original geometric/calibration extensions and surfaces honest empirical falsifications (e.g., BoW negation blindness, unsupervised FCR AUROC limits, Simpson's Paradox in pooled echoes) right beside confirmed passes.",
            "**Classical Lineage Grounding (`4` Lineages · `17` Classical Works):** Links every modern arXiv paper back to Koopman/Mezić/Brunton/Rahimi–Recht/Williams/Klus, DeGroot/Moscovici/Friedkin–Johnsen/Hegselmann–Krause/Galam, Mantel/Kriegeskorte/Kornblith, and Furnas (1986).",
        ],
        "how_to_read_output": [
            "**Single-Paper Author Validation Receipt (Step 1):** On `2610.28285` (Dey & Marchetti), verify the green `PASS (k/k checks)` pill, `dataset_sha256` prefix, Observed-vs.-Expected check cards, active Epistemic Guard badges, and collapsible Instrumented Metrics.",
            "**Full 14-Paper Suite (Step 2):** Confirm `14/14 passed` in the top banner and verify the 4 Foundational Lineages rail and 1-click **Download Manifest JSON**.",
            "**Plate R1 Evidence Ledger Jump (Step 3):** Clicking **Evidence Ledger Plate** from a passing receipt opens `replication_evidence` inline with its Instrumentation & Visual Justification drawer expanded.",
        ],
        "falsification": (
            "Any failing check in **Replicate All (14)** (`<14/14`), any mismatch between a receipt's `dataset_sha256` and the file on disk, or any missing credit-boundary guard on `2608.05956`, `2603.20324`, `2612.03780`, or `2602.12583` falsifies reproducibility."
        ),
    },
    "10-diarizer-and-live-websocket-stream": {
        "plain_english": (
            "Deliberations do not only arrive as finished JSON archives: books and screenplays mix dialogue with narration and "
            "events, and live multi-agent swarms generate turns in real time where you need warnings *before* consensus collapses. "
            "This walkthrough demonstrates both frontiers live—diarizing raw narrative prose into a 4-track KLens transcript, then "
            "connecting the RFC-6455 WebSocket console (`06 · Live Stream`) to stream multi-track turns at `<60 ms` and trigger a "
            "proactive DISSENT intervention card live upon echo saturation."
        ),
        "why_the_math_works": [
            "**4-Track Narrative Diarization (`src/klens/ingest/diarizer.py`):** Parses raw prose/scripts into `setting`, `character`, `event`, and `narrator` tracks via pluggable `rules`, local `onnx`, or `local-llm` backends, preserving `narrator_mode=\"context_only\"` isolation.",
            "**Strictly Causal `<60 ms` `StreamDelta` Core (`src/klens/causal_stream.py`):** Combines an append-only `CausalStreamLedger`, `AdaptiveMacroBeatScheduler` (preventing `P2` unilateral turn-splitting breaks), `ProcrustesOnlineProjector` (orthogonal sign-lock without future peeking), `AdditivePotentialField`, and **4-Phase Instrument Warm-Up** (`Genesis → Ignition → Full Telemetry → Deep Dynamics`).",
            "**Proactive Live Interventions (`_check_interventions`):** Tracks rolling turn novelty and speaker spread in real time; when consecutive redundant turns (`>= 2`) or low rolling novelty (`< 40%`) occur, emits structured `DISSENT_EVIDENCE_COLLAPSE` (`2612.03780`) and `HOMOGENEOUS_LOCK_IN` (`2608.02827`) cards over the WebSocket stream.",
        ],
        "how_to_read_output": [
            "**4-Track Diarizer (Step 1):** Confirm the status banner reports exact diarized turn count, extracted speaker count, backend (`rules`), and copyable `klens ingest` CLI while populating valid JSON ready for download or 3D Journey.",
            "**Live WebSocket Telemetry (Step 2):** Verify `Connected to /api/v1/streams/...`, sub-60ms `Latency` pill, `Tier`, `Warmup` phase progression, `Spread`, `Novelty`, and `Basins` count updating live with each pushed turn.",
            "**Proactive DISSENT Card (Step 3):** After streaming repeating echo turns, verify rolling novelty drops and the **DISSENT Evidence Saturation Detected (`2612.03780`)** card appears live with its recommended counter-hypothesis prompt.",
        ],
        "falsification": (
            "If WebSocket turn latency exceeds the `<60 ms` budget on standard turns, if warm-up stays stuck on `genesis` after multi-speaker quorum beats, or if repeated identical echo turns fail to trigger a `2612.03780` DISSENT intervention card, the causal stream monitor is miscalibrated."
        ),
    },
    "11-dynamical-basins-flow-and-3d-manifold-lenses": {
        "plain_english": (
            "Walkthroughs 02–09 focused on certification, dissent, integrity, and calibration; this walkthrough completes the "
            "dynamical and 3D-manifold lens family in motion. You animate **3D Journey** playback live while toggling Boltzmann "
            "`log` vs. `linear` potential relief, then inspect the **Koopman Phase-Portrait & Basin Streamlines (`basins`)**, "
            "**Alluvial Faction-Flow (`flow`)**, **Positional Footprints (`footprints`)**, **3D Concept Fields (`fields`)**, "
            "**Positional Envelopes (`envelopes`)**, and **Stacked-Strata Vertical Ribbons (`ribbons`)**."
        ),
        "why_the_math_works": [
            "**Live Boltzmann Scaling (`V(x,z;t) = -ln(1 + α·ρ/ρ_max) / ln(1 + α)`):** Switches cleanly between logarithmic free-energy relief (revealing secondary pockets beside deep majority basins), linear relative density, and cross-trace absolute density.",
            "**Koopman Vector Field & Attractor Basins (`basins.js`, `vis_basins.py`):** Projects the learned EDMD Koopman pushforward `K` onto the `(PC1, PC2)` plane to draw velocity streamlines, convergence sinks, and separatrix boundaries directly beside observed trajectories.",
            "**Hungarian Alluvial Tracking & Exact-`d` Overlaps (`flow`, `fields`, `envelopes`, `ribbons`):** Matches faction clusters across consecutive rounds via Hungarian assignment while `fields` Panel D cross-checks exact full-dimensional cosines against 2D planar overlap.",
        ],
        "how_to_read_output": [
            "**3D Journey Playback & Scale Panel (Step 1):** Watch the live equation inside `#journey-scale-panel` update as you toggle `Linear` vs. `Log`, and verify smooth causal round stepping via `▶ Play`.",
            "**Basins Phase-Portrait (Step 2):** Converging streamlines spiral toward consensus wells; bifurcated saddles show competing ideological attractors.",
            "**Alluvial Flow & Manifold Suite (Step 3):** Follow ribbon widths and speaker crossings in `flow`, small-multiple individual paths in `footprints`, and 3D depth separation in `fields`, `envelopes`, and `ribbons`.",
        ],
        "falsification": (
            "If switching `Log → Linear` leaves the potential equation unchanged, if `basins` fails to render streamlines on a multi-round trace, or if any lens in `basins/flow/footprints/fields/envelopes/ribbons` throws a JS/SVG render error, the manifold lens contract is broken."
        ),
    },
    "12-spectral-telemetry-congruence-and-provenance-lenses": {
        "plain_english": (
            "Every research instrument needs operational summary plates and provenance bedrock alongside deep mathematical views. "
            "This walkthrough tours the full **2D Folio Broadsheet & Round Tomograph**, then cycles through the operational "
            "telemetry family (**`evolution`**, **`telemetry`**, **`diagnostic`**) and the remaining **Epistemic Bedrock** plates "
            "(**`congruence` · Plate C3** and **`provenance` · Plate C5**)."
        ),
        "why_the_math_works": [
            "**Quote-Grounded Broadsheet (`2D Folio`):** Pairs the unoccluded 2D Orrery with per-round Tomograph strips so every spectral inflection and role glyph ties directly to verbatim utterances.",
            "**Operational Synthesis Plates (`evolution`, `telemetry`, `diagnostic`):** Compress unit-disk eigenvalue positions, centroid contraction curves, consensus regime verdicts, and semantic synthesis summaries into single-glance publication dossiers.",
            "**Bedrock C3 (`congruence`) & C5 (`provenance`):** Plate C3 audits Kriegeskorte RDM / Mantel cross-backbone congruence against the 3-seed `RANDOM_NULL` mask ceiling, while Plate C5 stamps bundle schema provenance and applicable works from the 14-paper canon.",
        ],
        "how_to_read_output": [
            "**2D Folio Broadsheet (Step 1):** Check Orrery speaker constellations, solid vs. hollow `SOM+` glyphs, and chronological round strips.",
            "**Evolution, Telemetry & Diagnostic (Step 2):** Inspect the unit-disk spectral plot in `telemetry` and the verdict + semantic summary layout in `diagnostic`.",
            "**Plate C3 & Plate C5 (Step 3):** Audit mask-null ceilings in `congruence` and verify every linked paper and schema version in `provenance`.",
        ],
        "falsification": (
            "If `telemetry` omits the unit-disk stability boundary `|λ| = 1`, if `diagnostic` drops the regime verdict, or if `provenance` fails to list applicable papers from `bundle.provenance`, the operational & bedrock plates have regressed."
        ),
    },
    "13-archival-monographs-and-dual-surface-compare": {
        "plain_english": (
            "Beyond single plates, KLens compiles self-contained **Surface B Archival Monographs** (both interactive HTML and "
            "native 1080p MP4 videos) and renders **Dual 3D Journey / Dual 2D Folio** side-by-side interactive diffs inside "
            "`03 · Compare`. This walkthrough inspects the live **KLens Origin Monograph**, opens the **2610.28285 Paper Monograph "
            "with embedded live SHA-256 receipt**, and drives live Dual 3D Journey & Dual 2D Folio comparison."
        ),
        "why_the_math_works": [
            "**Surface B Monograph Compiler (`src/klens/monograph/compiler.py` & `video.py`):** Compiles structured `StoryDocument` beats directly into zero-CDN interactive Archival HTML and deterministic H.264 MP4 videos (`ffmpeg` + `rsvg-convert`) with title, per-beat plate, and SHA-256 receipt slides.",
            "**Paper-Scoped Receipt Embedding (`--with-receipt`):** Executes the paper's deterministic validator (`run_paper_replication`) at monograph compile time so every Observed-vs.-Expected check and dataset hash lives inside the publication document itself.",
            "**Synchronized Dual Surface Diff (`Dual 3D Journey` / `Dual 2D Folio`):** Mounts two live interactive viewports side by side in `03 · Compare` so multi-party vs. bilateral debates (e.g., 1992 vs. 1960) can be explored spatially in parallel.",
        ],
        "how_to_read_output": [
            "**Live Origin Monograph (Step 1):** Scroll through multi-beat archival plates tracing KLens from Koopman/DeGroot foundations through 14 papers and Epistemic Bedrock C1–C5.",
            "**2610.28285 Paper Monograph w/ Live Receipt (Step 2):** Confirm the inline monograph iframe renders Theorem 1 / Corollary 1 plates alongside the verified SHA-256 receipt.",
            "**Dual 3D Journey & Dual 2D Folio (Step 3):** Verify both side-by-side iframes mount cleanly with independent camera inspection and shared round context.",
        ],
        "falsification": (
            "If `/api/v1/monograph/origin` fails to embed live SVGs, if `--with-receipt` omits the validation receipt block, or if Dual 3D Journey fails to mount both WebGL iframes cleanly, Surface B or Dual Compare is broken."
        ),
    },
    "14-complete-27-lens-visual-atlas": {
        "plain_english": (
            "KLens ships **27 distinct Archival Observatory lenses**—21 Tier-A analytical lenses, 5 Epistemic Bedrock plates "
            "(`C1–C5`), and Plate `R1` (`replication_evidence`). This visual atlas renders **every single one of the 27 lenses** "
            "live from real KLens engine outputs at full publication resolution, paired with its mathematical invariant, visual "
            "channel grammar, known blind spots, source papers, and exact `klens plot` CLI command."
        ),
        "why_the_math_works": [
            "**Zero-Playwright Deterministic Renderer (`src/klens/ui_assets/headless_render.mjs`):** All 27 lenses execute the exact same JavaScript SVG renderer both inside the live browser Workbench and headlessly via Node + `rsvg-convert`.",
            "**Complete Coverage Across 5 Analytical Families:** Spans 3D & Manifold Geometry (`5` lenses), Dynamics, Flow & Narrative (`6` lenses), Certification & Spectral Rigor (`5` lenses), Dissent, Integrity & Channels (`5` lenses), and Epistemic Bedrock `C1–C5` & `R1` (`6` lenses).",
            "**Live Empirical Inputs:** `conformal` uses 31-trace exchangeable Split CP; `triad`/`leverage` use 17-speaker FDA AdCom; `integrity`/`channels`/`geometry` use Hybrid ONNX MiniLM + DeBERTa NLI; `congruence`/`encoder` use live `minilm` vs. `bge-base` calibration; and `provenance`/`replication_evidence` embed all `14/14` passing Author Validation Receipts.",
        ],
        "how_to_read_output": [
            "**Filter by Family:** Use the family pills at the top of the Atlas in `wiki/index.html` to focus on any analytical group or view all 27 plates together.",
            "**Click Any Plate to Zoom:** Every plate opens in the full-screen lightbox inspector for fine-grained reading of axes, confidence bands, and table cells.",
            "**Copy the CLI Command:** Each plate card prints the exact `klens plot` / `klens calibrate` / `klens replicate` command to regenerate it from scratch.",
        ],
        "falsification": (
            "Any missing lens out of `ALL_SVG_STYLES` (`<27` rendered plates), any empty/broken rasterization, or any fallback warning on `C3`, `C4`, `C5`, or `R1` indicates incomplete visual coverage."
        ),
    },
    "15-automated-cli-benchmarks-and-verification": {
        "plain_english": (
            "Every interactive workflow in the Unified Research Workbench (`klens ui`) has a deterministic, headless CLI twin for "
            "shell scripting, CI verification, batch corpus benchmarking (975-trace, 286-trace philosophical, and 4-language Rosetta "
            "Stone suites), SHA-256 receipt verification, and monograph/video compilation. This guide collects every canonical "
            "terminal command in one place."
        ),
        "why_the_math_works": [
            "**Shared Engine Contract (`src/klens/engine.py`):** Both `klens ui` REST routes and every `klens` CLI subcommand (`demo`, `run`, `plot`, `compare`, `ingest`, `calibrate`, `replicate`, `monograph`, `references`, `serve`) invoke the exact same Python core, guaranteeing identical numerical outputs.",
            "**Zero-Playwright Headless SVG Rendering (`src/klens/ui_assets/headless_render.mjs`):** All 27 Archival Observatory lenses render deterministically via Node virtual DOM (`--style <lens>`), rasterized to PNG/PDF via `rsvg-convert` and compiled into 1080p MP4 monographs via `ffmpeg`.",
            "**Cryptographic & Pytest Verification:** Every `.replication.json` receipt embeds `dataset_sha256` and `cli_repro_command`, verified alongside `pytest` suites covering API parity, 14-paper replications, causal streaming, and 3D Journey / 2D Folio tokens.",
        ],
        "how_to_read_output": [
            "**Single-Trace & Export Commands:** Check printed `|λ₂|`, `T_cert`, `K*`, `WF Fit Conf`, and semantic synthesis summary alongside generated `.csv`, `.klens.json`, `.Z.npz`, `.svg`, `.png`, `.pdf`, and `.html` files.",
            "**Calibration & Replication Receipts:** Confirm `passed: true` across all 14 `.replication.json` files and verify `dataset_sha256` matches the transcript bytes on disk.",
            "**Test & Wiki Rebuild Pipeline:** Confirm `pytest` passes cleanly and `scripts/record_wiki_walkthroughs.mjs` + `scripts/build_wiki.py` complete with zero browser console or HTTP errors.",
        ],
        "falsification": (
            "Any discrepancy between a Workbench UI readout and its copied `klens` CLI equivalent under identical flags, or any failing assertion in `pytest tests/test_references.py tests/test_api.py`, indicates a parity regression."
        ),
    },
}

__all__ = [
    "FOUNDATIONAL_LINEAGES",
    "GUIDE_EXPLANATIONS",
    "GUIDE_SOURCE_IDS",
    "KLENS_ORIGINAL_CONTRIBUTIONS",
    "PRIMARY_PAPERS",
    "RESEARCH_SOURCES",
]
