from __future__ import annotations

import copy
from typing import Any, Dict

PAPER_BENCHMARK_EVIDENCE: Dict[str, Dict[str, Any]] = {
    "2608.05956": {
        "paper_id": "2608.05956",
        "paper_citation": "Khan & Dey (arXiv:2608.05956, 2026)",
        "title": "Certifying Collective Reasoning via Koopman Spectral Analysis",
        "verdict": "PASS",
        "verdict_summary": (
            "Causal walk-forward RFF-EDMD beats naive persistence in 93.8%–97.1% of 272 public "
            "deliberations, while exposing bilateral mode tug-of-war (mean rank 3.53) rather than sabotage."
        ),
        "corpora_summary": (
            "272 public traces (seantw/DEBATE_LLM n=100, Multi-Agent-LLMs/DEBATE n=100, "
            "cmpatino/S-Abdelnabi negotiation n=78, Werewolf n=4, FOMC Aug 2011, SCOTUS 2024)"
        ),
        "paper_scope": (
            "Khan & Dey (2608.05956) introduced centered disagreement δ(t) = z(t) − z̄(t), RFF-EDMD "
            "operator K̂, sub-dominant contraction |λ₂|, horizon T_cert, signed 1D slow-mode loading "
            "bipartition (vs. k-means/Fiedler), and spectral compression. Zero Triad or trajectory taxonomy."
        ),
        "klens_beyond": (
            "KLens invented multi-cluster local residuals resolving the multi-polar Phantom Center, "
            "the full 2D Koopman velocity field (Vx, Vy) & divergence ∇·v, dual-snapshot EDMD (d=384..768), "
            "permanent WF Fit Conf pairing beside T_cert, Koopman Limit-Cycle detection, and 3D forecast cones."
        ),
        "kpis": [
            {"label": "BEATS PERSISTENCE", "value": "93.8–97.1%", "tone": "viridian"},
            {"label": "PUBLIC TRACES", "value": "272", "tone": "indigo"},
            {"label": "λ₂ LOADING RANK", "value": "3.53", "tone": "ochre"},
            {"label": "SCOTUS |λ₂| PEAK", "value": "0.967", "tone": "aubergine"},
        ],
        "comparisons": [
            {
                "label": "Walk-Forward 1-Step Beat Rate (Upper)",
                "baseline_label": "Naive Persistence",
                "baseline_val": 0.500,
                "klens_label": "KLens RFF-EDMD",
                "klens_val": 0.971,
                "target_val": 0.750,
                "target_label": "Majority threshold",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "PASS",
                "note": "Causal walk-forward EDMD beats persistence on up to 97.1% of traces.",
            },
            {
                "label": "Walk-Forward 1-Step Beat Rate (Lower)",
                "baseline_label": "Naive Persistence",
                "baseline_val": 0.500,
                "klens_label": "KLens RFF-EDMD",
                "klens_val": 0.938,
                "target_val": 0.750,
                "target_label": "Majority threshold",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "PASS",
                "note": "Even on noisier human debate transcripts, causal EDMD wins in >= 93.8% of sessions.",
            },
            {
                "label": "SCOTUS Trump v. US WF Fit Conf Guard",
                "baseline_label": "Uncalibrated T_cert",
                "baseline_val": 0.290,
                "klens_label": "WF Fit Conf",
                "klens_val": 0.460,
                "target_val": 0.500,
                "target_label": "High-confidence gate",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "PARTIAL",
                "note": "T_cert = 77r at |λ₂|=0.961 is explicitly badged with WF Fit Conf = 46%.",
            },
        ],
        "cohorts": [
            {"cohort": "seantw/DEBATE_LLM", "n": "100", "metric": "WF Beat Rate", "delta": "93.8–97.1%", "status": "PASS", "bar_frac": 0.95},
            {"cohort": "Multi-Agent-LLMs/DEBATE", "n": "100", "metric": "WF Beat Rate", "delta": "93.8–97.1%", "status": "PASS", "bar_frac": 0.97},
            {"cohort": "cmpatino Negotiation", "n": "78", "metric": "λ₂ Rank", "delta": "mean 3.53", "status": "PASS", "bar_frac": 0.94},
            {"cohort": "SCOTUS Trump v. US (2024)", "n": "11×10", "metric": "|λ₂| / WF Conf", "delta": "0.961 / 46%", "status": "GUARDED", "bar_frac": 0.46},
            {"cohort": "Bush–Clinton–Perot 1992", "n": "7×8", "metric": "|λ₂| Divergence", "delta": "1.026 (∞)", "status": "UNBOUNDED", "bar_frac": 1.0},
        ],
        "epistemic_note": (
            "Asymptotic |λ₂| < 1 never guarantees monotone contraction when non-normal ||K_sub^k||₂ > 1. "
            "Read T_cert jointly with WF Fit Conf, and read λ₂ loadings as bilateral mode poles."
        ),
    },
    "2610.28285": {
        "paper_id": "2610.28285",
        "paper_citation": "Dey & Marchetti (arXiv:2610.28285, 2026)",
        "title": "Conformal Koopman Certificates",
        "verdict": "PASS",
        "verdict_summary": (
            "Split Conformal Prediction achieves 91.75% pooled empirical coverage (target 90%, vs. 7.0% "
            "uncalibrated C=1) and 1.16×–1.56× tighter Corollary 1 deadlines than κ(W) bounds on 200 test traces."
        ),
        "corpora_summary": (
            "seantw/DEBATE_LLM (n_cal=100, n_test=100) + Multi-Agent-LLMs/DEBATE (n_cal=100, n_test=100) "
            "at δ=0.10 across d=30 and d=300; verified on SCOTUS 2024 & Bush-Clinton-Perot 1992"
        ),
        "paper_scope": (
            "Dey & Marchetti (2610.28285) derived Split Conformal prefactor q_{1−δ} for Koopman "
            "decay envelopes, Corollary 1 simultaneous stopping deadlines T̂_CK(ε), §IV-4 κ(W) "
            "conditioning guards, and Theorem 2 decision margins on time-evolving graphs."
        ),
        "klens_beyond": (
            "KLens enforced the exchangeable Split CP (solid Indigo) vs. non-exchangeable single-trace "
            "rolling (dashed Ochre) stroke contract, explicit q_{1−δ}=∞ guard when n_cal < 9 (δ=0.10), "
            "counterfactual ρ-sensitivity curves when |λ₂|≥1, and cross-session NLI Theorem 2 rescue (0%→28.8%)."
        ),
        "kpis": [
            {"label": "SPLIT CP COV", "value": "91.75%", "tone": "viridian"},
            {"label": "C=1 COVERAGE", "value": "7.0%", "tone": "terracotta"},
            {"label": "VS κ(W) GAIN", "value": "1.16–1.56×", "tone": "indigo"},
            {"label": "THM 2 RESCUE", "value": "28.8%", "tone": "ochre"},
        ],
        "comparisons": [
            {
                "label": "Pooled Conformal Coverage (n_test=200, δ=0.10)",
                "baseline_label": "Uncalibrated C=1",
                "baseline_val": 0.070,
                "klens_label": "Split CP",
                "klens_val": 0.9175,
                "target_val": 0.900,
                "target_label": "Nominal 1−δ=90%",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "PASS",
                "note": "Uncalibrated C=1 collapses to 7.0%; Split CP hits 91.75% right on 90% target.",
            },
            {
                "label": "Coverage at d=30 (seantw / MALLM)",
                "baseline_label": "Uncalibrated C=1",
                "baseline_val": 0.070,
                "klens_label": "Split CP (d=30)",
                "klens_val": 0.890,
                "target_val": 0.900,
                "target_label": "Nominal 90%",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "PASS",
                "note": "89.0% on both seantw (n=100) and MALLM (n=100) at d=30.",
            },
            {
                "label": "Corollary 1 Tightness vs. κ(W) Bound",
                "baseline_label": "κ(W) Bound",
                "baseline_val": 1.000,
                "klens_label": "Split CP Gain",
                "klens_val": 1.360,
                "target_val": 1.160,
                "target_label": "Min 1.16× gain",
                "min_val": 0.0,
                "max_val": 1.7,
                "fmt": "ratio",
                "verdict": "PASS",
                "note": "Corollary 1 deadlines are 1.16×–1.56× tighter than κ(W) with 10/10 CLI CSV parity.",
            },
            {
                "label": "Theorem 2 Non-Zero Certified Margin Rate",
                "baseline_label": "Single-Session SVD",
                "baseline_val": 0.005,
                "klens_label": "Cross-Session NLI",
                "klens_val": 0.288,
                "target_val": None,
                "target_label": "",
                "min_val": 0.0,
                "max_val": 0.5,
                "fmt": "pct",
                "verdict": "PARTIAL",
                "note": "Single-session SVD clips to 0.000 on 99–100% of traces; cross-session NLI yields 28.8%.",
            },
        ],
        "cohorts": [
            {"cohort": "seantw/DEBATE_LLM (d=30)", "n": "100/100", "metric": "Split CP Cov", "delta": "89.0%", "status": "PASS", "bar_frac": 0.89},
            {"cohort": "MALLM/DEBATE (d=30)", "n": "100/100", "metric": "Split CP Cov", "delta": "89.0%", "status": "PASS", "bar_frac": 0.89},
            {"cohort": "seantw/DEBATE_LLM (d=300)", "n": "100/100", "metric": "Split CP Cov", "delta": "96.0%", "status": "PASS", "bar_frac": 0.96},
            {"cohort": "MALLM/DEBATE (d=300)", "n": "100/100", "metric": "Split CP Cov", "delta": "93.0%", "status": "PASS", "bar_frac": 0.93},
            {"cohort": "Pooled Test Corpus", "n": "200", "metric": "vs. C=1 (7.0%)", "delta": "91.75%", "status": "PASS", "bar_frac": 0.9175},
        ],
        "epistemic_note": (
            "Single-trace rolling calibration is non-exchangeable and prints dashed Ochre borders; "
            "formal finite-sample quantiles equal ∞ whenever n_cal < 9 at δ=0.10."
        ),
    },
    "2506.15589": {
        "paper_id": "2506.15589",
        "paper_citation": "Bakker (arXiv:2506.15589, 2025)",
        "title": "Multi-Agent, Multi-Scale Systems with the Koopman Operator",
        "verdict": "PASS",
        "verdict_summary": (
            "Multi-mode EDMD exposes secondary oscillatory modes and severe non-normal transient "
            "amplification (||K^k||₂ = 1.52–1.80, ν_F = 0.58–0.65) invisible to scalar |λ₂|."
        ),
        "corpora_summary": (
            "Foaster-ai/Werewolf-bench (75% union wolf hit), cmpatino/llm_negotiation (30/30 adv hit), "
            "FOMC COVID Mar 2020 (N=21, 46 migrations), FOMC Aug 2011 (N=25)"
        ),
        "paper_scope": (
            "Bakker (2506.15589) formulated multi-agent, multi-scale Koopman control separating slow "
            "macro-coalition dynamics from fast intra-faction residuals across coupled eigenmodes."
        ),
        "klens_beyond": (
            "KLens added Hungarian (linear_sum_assignment) persistent cross-round basin IDs (◆ ⇄N pips), "
            "verbatim-medoid alluvial ribbons, 3D parabolic Migration Arcs in AdditivePotentialField, "
            "golden-ratio hysteretic wells, and the 5-state Topological Phase Machine."
        ),
        "kpis": [
            {"label": "PEAK ||K^k||₂", "value": "1.52–1.80", "tone": "aubergine"},
            {"label": "HENRICI ν_F", "value": "0.58–0.65", "tone": "ochre"},
            {"label": "ADVERSARY HIT", "value": "30 / 30", "tone": "viridian"},
            {"label": "FOMC COVID MIGS", "value": "46", "tone": "indigo"},
        ],
        "comparisons": [
            {
                "label": "Non-Normal Transient Norm ||K^k||₂ Peak",
                "baseline_label": "Normal Limit",
                "baseline_val": 1.000,
                "klens_label": "Observed ||K^k||₂",
                "klens_val": 1.800,
                "target_val": 1.000,
                "target_label": "Unit normal ceiling",
                "min_val": 0.0,
                "max_val": 2.0,
                "fmt": "dec2",
                "verdict": "PASS",
                "note": "Asymmetric multi-agent coupling drives transient overshoot up to 1.80×.",
            },
            {
                "label": "Werewolf-bench Union Wolf Detection",
                "baseline_label": "Chance Floor",
                "baseline_val": 0.250,
                "klens_label": "Multi-Scale EDMD",
                "klens_val": 0.750,
                "target_val": 0.700,
                "target_label": "Detection benchmark",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "PASS",
                "note": "75% union wolf hit on Foaster-ai/Werewolf-bench via coupled mode residuals.",
            },
            {
                "label": "Targeted Negotiation Saboteur Hit",
                "baseline_label": "Random Baseline",
                "baseline_val": 0.167,
                "klens_label": "Multi-Scale Triad",
                "klens_val": 1.000,
                "target_val": 0.900,
                "target_label": "Adversarial bar",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "PASS",
                "note": "30/30 adversary hit across cmpatino/llm_negotiation sessions.",
            },
        ],
        "cohorts": [
            {"cohort": "cmpatino/llm_negotiation", "n": "30", "metric": "Adversary Hit", "delta": "30 / 30 (100%)", "status": "PASS", "bar_frac": 1.0},
            {"cohort": "Foaster-ai/Werewolf-bench", "n": "4", "metric": "Union Wolf Hit", "delta": "75.0%", "status": "PASS", "bar_frac": 0.75},
            {"cohort": "FOMC COVID Mar 2020", "n": "21", "metric": "Hungarian Migs", "delta": "46 transitions", "status": "MIGRATION", "bar_frac": 0.85},
            {"cohort": "FOMC Monetary Aug 2011", "n": "25", "metric": "Henrici ν_F", "delta": "0.58–0.65", "status": "ACTIVE", "bar_frac": 0.65},
        ],
        "epistemic_note": (
            "Naive per-round clustering suffers label-switching across rounds; Hungarian centroid assignment "
            "and micro-residual tracking prevent rapid defections from vanishing in macro averages."
        ),
    },
    "2602.03794": {
        "paper_id": "2602.03794",
        "paper_citation": "Yang et al. (arXiv:2602.03794, 2026)",
        "title": "Agent Scaling via Diversity (K* Effective Channels)",
        "verdict": "PASS",
        "verdict_summary": (
            "Effective rank K* passes Tier-1 invariance (+0.994 dense-vs-hybrid, +0.736 cross-backbone "
            "across 975 traces), separating human breadth (K*=3.58–5.85) from LLM compression (1.28–3.16)."
        ),
        "corpora_summary": (
            "975 modern traces × 4 ONNX backbones + 286 philosophical dialogues (T=4..70) + "
            "FOMC (N=25) & cmpatino negotiation (N=6, AUROC 0.858)"
        ),
        "paper_scope": (
            "Yang et al. (2602.03794) formulated information-theoretic agent scaling bounds and "
            "effective channel count K* = exp(H(γ)) showing correlated agents saturate below N."
        ),
        "klens_beyond": (
            "KLens invented per-voice counterfactual leave-one-out ΔK* = K*_full − K*_−i (Diversity "
            "Keystones), mandatory K*/N_active utilization, LOTO global cone-centering exposing raw K* "
            "anisotropy collapse (BGE 2.9–3.7, E5 1.7–1.9), and the +0.996 RANDOM_NULL mask floor guard."
        ),
        "kpis": [
            {"label": "DENSE-HYBRID ρ", "value": "+0.994", "tone": "viridian"},
            {"label": "CROSS-BACKBONE", "value": "+0.736", "tone": "indigo"},
            {"label": "NEGOT. AUROC", "value": "0.858", "tone": "viridian"},
            {"label": "RANDOM_NULL K*", "value": "+0.996", "tone": "terracotta"},
        ],
        "comparisons": [
            {
                "label": "Effective Rank Within-Backbone Invariance (975 traces)",
                "baseline_label": "Cross-Backbone",
                "baseline_val": 0.736,
                "klens_label": "Dense vs Hybrid",
                "klens_val": 0.994,
                "target_val": 0.700,
                "target_label": "Tier-1 bar",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "dec3",
                "verdict": "PASS",
                "note": "Passes Tier-1 invariance cleanly (+0.994 dense-vs-hybrid, +0.736 cross-backbone).",
            },
            {
                "label": "Matched Negotiation Diversity Separation",
                "baseline_label": "Chance",
                "baseline_val": 0.500,
                "klens_label": "K* Utilization",
                "klens_val": 0.858,
                "target_val": 0.750,
                "target_label": "Strong discriminator",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "auroc",
                "verdict": "PASS",
                "note": "Cleanly separates cooperative vs. adversarial negotiation compression (AUROC 0.858).",
            },
            {
                "label": "Mask-Confound Warning: RANDOM_NULL Raw K* ρ",
                "baseline_label": "Mask-Immune RDM",
                "baseline_val": 0.0055,
                "klens_label": "RANDOM_NULL K*",
                "klens_val": 0.996,
                "target_val": 0.100,
                "target_label": "Null ceiling",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "dec3",
                "verdict": "FAIL",
                "note": "Raw uncentered K* hits +0.996 from sparsity alone; always pair with K*/N and LOTO centering.",
            },
        ],
        "cohorts": [
            {"cohort": "FOMC Governors (N=25)", "n": "25", "metric": "K* / N_active", "delta": "4.56→5.65 (23%)", "status": "SATURATED", "bar_frac": 0.23},
            {"cohort": "Targeted-Adv Negot. (N=6)", "n": "30", "metric": "K* Contraction", "delta": "2.58→1.91 (32%)", "status": "COLLAPSED", "bar_frac": 0.32},
            {"cohort": "Aquinas Summa (Scholastic)", "n": "82", "metric": "Mean K*", "delta": "3.77 channels", "status": "CANALIZED", "bar_frac": 0.47},
            {"cohort": "Plato / Hume Dialogues", "n": "29", "metric": "Mean K*", "delta": "6.57 channels", "status": "POLYPHONIC", "bar_frac": 0.82},
            {"cohort": "Talmud Bavli (Rabbinic)", "n": "35", "metric": "Mean K*", "delta": "8.04 channels", "status": "HIGH RANK", "bar_frac": 0.96},
        ],
        "epistemic_note": (
            "Raw uncentered K* is crushed by narrow-cone retrieval encoders (BGE PR=2.9–3.7, E5 PR=1.7–1.9) "
            "and inflated by sparse masks (+0.996). Always read K* with K*/N_active and encoder provenance."
        ),
    },
    "2603.20324": {
        "paper_id": "2603.20324",
        "paper_citation": "Maryanskyy et al. (2603.20324) + KLens Geometric Triad Invention",
        "title": "From Selection Bottlenecks to KLens's Geometric Triad & 15-Primitive Taxonomy",
        "verdict": "ORIGINAL KLENS INVENTION",
        "verdict_summary": (
            "2603.20324 motivated why disagreement selection matters (single-round MoA threshold s*). "
            "KLens invented the entire Geometric Triad & 15-primitive taxonomy, hitting 30/30 (100%) Hit@1."
        ),
        "corpora_summary": (
            "20 targeted_adv (GPT-4o-mini + Qwen-2.5-32B) + 10 untargeted_adv negotiations + "
            "FOMC Aug 2011 + SCOTUS 2024 + 26 Plato dialogues + 975 multi-backbone traces"
        ),
        "paper_scope": (
            "Maryanskyy, Budnikov & Kaliyev (2603.20324) ONLY studied single-round generate-then-select "
            "LLM pipelines (MoA vs. Self-MoA on 42 tasks) and derived scalar selector crossover s*. "
            "Contains ZERO embedding geometry, ZERO Contrarian/Orthogonal/Outlier roles, and ZERO trajectories."
        ),
        "klens_beyond": (
            "100% KLens invention: Multi-Cluster Local Residuals resolving the Phantom Center, Layer-1 "
            "Geometric Triad (0°/90°/180°/Outlier), ✦ Substantive vs. ✧ Procedural Chair split "
            "(procedural_score +0.995/+0.965), 15 Layer-2 primitives, adaptive nulls, and ADR-001 hatched n/a."
        ),
        "kpis": [
            {"label": "SABOTEUR HIT@1", "value": "30 / 30 (100%)", "tone": "viridian"},
            {"label": "MATCHED AUROC", "value": "0.930", "tone": "indigo"},
            {"label": "FOMC CONTRARIAN", "value": "2 / 2 (100%)", "tone": "viridian"},
            {"label": "BRIDGE LEAKS", "value": "0 / 2,288", "tone": "ochre"},
        ],
        "comparisons": [
            {
                "label": "Adversarial Saboteur Hit@1 (Adaptive vs. Fixed d=300)",
                "baseline_label": "Fixed -0.60 Cutoff",
                "baseline_val": 0.000,
                "klens_label": "KLens Triad (30/30)",
                "klens_val": 1.000,
                "target_val": 0.900,
                "target_label": "Adversarial bar",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "NOVEL",
                "note": "Fixed -0.60 cosine suffers a 0/25 cliff at d=300; KLens adaptive Triad hits 30/30.",
            },
            {
                "label": "Matched Adversarial vs. Cooperative Negotiation AUROC",
                "baseline_label": "Chance",
                "baseline_val": 0.500,
                "klens_label": "orthogonal_z",
                "klens_val": 0.930,
                "target_val": 0.800,
                "target_label": "Strong discrimination",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "auroc",
                "verdict": "NOVEL",
                "note": "KLens orthogonal_z cleanly separates adversarial Environmental League (MAD Z=7.47).",
            },
            {
                "label": "Procedural Chair Disambiguation (procedural_score ρ)",
                "baseline_label": "Cross-Backbone",
                "baseline_val": 0.965,
                "klens_label": "Within-Backbone",
                "klens_val": 0.995,
                "target_val": 0.700,
                "target_label": "Tier-1 bar",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "dec3",
                "verdict": "NOVEL",
                "note": "Separates neutral chairs (Roberts, Duke, Bonner) ✧ from hostile saboteurs ✦.",
            },
            {
                "label": "ADR-001 Bridge Leak Elimination (584/975 → 0/2,288)",
                "baseline_label": "Ungated (584/975)",
                "baseline_val": 0.599,
                "klens_label": "Gated (0/2,288)",
                "klens_val": 0.000,
                "target_val": 0.000,
                "target_label": "Zero leak target",
                "min_val": 0.0,
                "max_val": 0.7,
                "fmt": "pct",
                "verdict": "NOVEL",
                "note": "Bridge gated n/a on 56–69% of traces with zero singleton-pole leaks.",
            },
        ],
        "cohorts": [
            {"cohort": "targeted_adv (GPT-4o / Qwen)", "n": "20", "metric": "Saboteur Hit@1", "delta": "20 / 20 (100%)", "status": "NOVEL", "bar_frac": 1.0},
            {"cohort": "untargeted_adv Negotiation", "n": "10", "metric": "Saboteur Hit@1", "delta": "10 / 10 (100%)", "status": "NOVEL", "bar_frac": 1.0},
            {"cohort": "FOMC Aug 2011 (d=30)", "n": "25", "metric": "Contrarian Prec.", "delta": "2 / 2 (100%)", "status": "PASS", "bar_frac": 1.0},
            {"cohort": "Plato Dialogues (Socrates)", "n": "26", "metric": "Proc / Reframer", "delta": "0.00 / 1.00", "status": "INVARIANT", "bar_frac": 0.95},
        ],
        "epistemic_note": (
            "Strict credit boundary: 2603.20324 analyzed single-round generate-then-select pipelines. "
            "The Geometric Triad (0°/90°/180°/Outlier), ✦/✧ chair split, and 15 descriptors are KLens inventions."
        ),
    },
    "2612.03780": {
        "paper_id": "2612.03780",
        "paper_citation": "Kong et al. (arXiv:2612.03780 / COLING 2026)",
        "title": "DISSENT: Breaking False Consensus (ECP & Saturation Audit)",
        "verdict": "PARTIAL",
        "verdict_summary": (
            "ECP replicates strongly (69.5% triggers saving 13.8% chars at 80.0% vs 80.5% accuracy), "
            "YET unsupervised false_consensus_risk fails on truth vs. error (AUROC 0.522 / 0.335)."
        ),
        "corpora_summary": (
            "Multi-Agent-LLMs/DEBATE (n=200, R2–R7 accuracy) + matched adversarial/cooperative "
            "negotiation (n=78) + live RFC-6455 WebSocket streams (0.96 ms)"
        ),
        "paper_scope": (
            "Kong et al. (2612.03780) proposed tracking per-round evidence novelty collapse to identify "
            "an Evidence Collapse Point (ECP) for adaptive early stopping and dissent injection."
        ),
        "klens_beyond": (
            "KLens exposed the static τ=0.78 collapse at d=300 (69.5%→20.0%), proved truth saturates "
            "faster than falsehood (AUROC 0.522/0.335), replaced crimson false-consensus alarms with Warm "
            "Ochre Evidence Saturation & ECP Audit, and wired <1ms WS DISSENT Intervention Cards."
        ),
        "kpis": [
            {"label": "ECP TRIGGER RATE", "value": "69.5%", "tone": "viridian"},
            {"label": "CHAR SAVINGS", "value": "13.8%", "tone": "indigo"},
            {"label": "ACCURACY (ECP/R7)", "value": "80.0% / 80.5%", "tone": "viridian"},
            {"label": "FCR AUROC (NEG)", "value": "0.522 / 0.335", "tone": "terracotta"},
        ],
        "comparisons": [
            {
                "label": "Early Stopping Accuracy Preservation (n=200)",
                "baseline_label": "Full R7 Debate",
                "baseline_val": 0.805,
                "klens_label": "ECP Early Stop",
                "klens_val": 0.800,
                "target_val": 0.800,
                "target_label": "Neutral parity",
                "min_val": 0.5,
                "max_val": 0.9,
                "fmt": "pct",
                "verdict": "PASS",
                "note": "Triggers on 69.5% of debates, saving 13.8% chars at neutral accuracy (80.0% vs 80.5%).",
            },
            {
                "label": "Static τ=0.78 ECP Collapse at d=300",
                "baseline_label": "d=300 Static τ=0.78",
                "baseline_val": 0.200,
                "klens_label": "d=30 Adaptive ECP",
                "klens_val": 0.695,
                "target_val": 0.600,
                "target_label": "Stable trigger rate",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "PARTIAL",
                "note": "Fixed τ=0.78 collapses 69.5%→20.0% (0.0% recall) at d=300 until made dimension-adaptive.",
            },
            {
                "label": "Honest Negative: FCR AUROC on Wrong vs. Right Consensus",
                "baseline_label": "Negot. FCR AUROC",
                "baseline_val": 0.335,
                "klens_label": "Debate FCR AUROC",
                "klens_val": 0.522,
                "target_val": 0.700,
                "target_label": "Oracle bar (unmet)",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "auroc",
                "verdict": "FAIL",
                "note": "Truthful consensus saturates novel arguments faster than falsehood; FCR is not a truth oracle.",
            },
        ],
        "cohorts": [
            {"cohort": "Multi-Agent-LLMs/DEBATE", "n": "200", "metric": "ECP / Savings", "delta": "69.5% / -13.8%", "status": "PASS", "bar_frac": 0.80},
            {"cohort": "MALLM Accuracy Parity", "n": "200", "metric": "ECP vs R7 Acc", "delta": "80.0% vs 80.5%", "status": "PASS", "bar_frac": 0.80},
            {"cohort": "Wrong vs Right Consensus", "n": "200", "metric": "FCR AUROC", "delta": "0.522 (chance)", "status": "FALSIFIED", "bar_frac": 0.52},
            {"cohort": "Matched Negotiation", "n": "78", "metric": "FCR / Ortho Z", "delta": "0.335 / 0.930", "status": "SPLIT", "bar_frac": 0.34},
        ],
        "epistemic_note": (
            "Unsupervised novelty collapse signals compute-saving saturation, not factual falsehood. "
            "KLens desaturates 3D wells toward stone at ECP and triggers external verification."
        ),
    },
    "2605.15343": {
        "paper_id": "2605.15343",
        "paper_citation": "Yang, Flechtner, Dailisan & Bakker (NeurIPS 2026 / arXiv:2605.15343)",
        "title": "Belief Engine: Auditable Agent Stance (a, u)",
        "verdict": "PARTIAL",
        "verdict_summary": (
            "Lexical SVD stance fails prospective shift (ρ=0.087/0.123), rescued by KLens CPU "
            "DeBERTa NLI + per-trace RMS r=0.266 calibration (post ρ=+0.491, 7/7 Tier-1 PASS)."
        ),
        "corpora_summary": (
            "seantw/DEBATE_LLM (n=200 sessions, 380 humans, 162 movers) + 975 modern traces × 4 "
            "backbones + 47,677 NLI pairs across 286 philosophical dialogues"
        ),
        "paper_scope": (
            "Yang et al. (2605.15343) modeled each agent's stance trajectory s_i(t) via a Bayesian "
            "log-odds ODE parameterized by Prior Anchoring a_i and Evidence Uptake u_i."
        ),
        "klens_beyond": (
            "KLens encoded (a_i, u_i) into the 4-Channel Lupi Voice Glyph across all 25 plates, "
            "integrated CPU DeBERTa-v3-xsmall NLI with per-trace RMS calibration (r=0.266) rescuing E5 "
            "(4/13→9/13) and 7/7 Tier-1, stamped Stance Source badges, and added R²<0.25 Ghost Guards."
        ),
        "kpis": [
            {"label": "SVD PROSPECTIVE ρ", "value": "0.087 / 0.123", "tone": "terracotta"},
            {"label": "NLI POST-STANCE ρ", "value": "+0.491", "tone": "viridian"},
            {"label": "RMS TARGET RATIO", "value": "r = 0.266", "tone": "indigo"},
            {"label": "TIER-1 INVARIANCE", "value": "7 / 7 PASS", "tone": "viridian"},
        ],
        "comparisons": [
            {
                "label": "Human Post-Debate Stance Correlation (380 held-out)",
                "baseline_label": "BoW / SVD Fallback",
                "baseline_val": 0.099,
                "klens_label": "Hybrid DeBERTa NLI",
                "klens_val": 0.491,
                "target_val": 0.350,
                "target_label": "Empirical floor",
                "min_val": 0.0,
                "max_val": 0.7,
                "fmt": "dec3",
                "verdict": "PASS",
                "note": "Lexical SVD/BoW fails (0.087–0.123 / 0.099); DeBERTa NLI lifts post ρ to +0.491 (+0.567 pre).",
            },
            {
                "label": "E5-Base Contested-Proposition Invariance (out of 13)",
                "baseline_label": "Fixed w_st=0.75",
                "baseline_val": 0.308,
                "klens_label": "RMS r=0.266",
                "klens_val": 0.692,
                "target_val": 0.538,
                "target_label": "7/7 Tier-1 core",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "PASS",
                "note": "Per-trace adaptive RMS scaling r=0.266 eliminates cone-leverage crash (4/13 → 9/13).",
            },
            {
                "label": "Cross-Proposition Hybrid Tier-1 Correlation (MiniLM)",
                "baseline_label": "Uncalibrated SVD",
                "baseline_val": 0.123,
                "klens_label": "Hybrid NLI r=0.266",
                "klens_val": 0.749,
                "target_val": 0.700,
                "target_label": "Tier-1 bar",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "dec3",
                "verdict": "PASS",
                "note": "Restores 7/7 Tier-1 PASS on MiniLM (+0.749) and BGE (+0.743) across 975 traces.",
            },
        ],
        "cohorts": [
            {"cohort": "seantw/DEBATE_LLM SVD", "n": "200 / 380", "metric": "Shift ρ (d30/300)", "delta": "0.087 / 0.123", "status": "FALSIFIED", "bar_frac": 0.12},
            {"cohort": "seantw Hybrid NLI", "n": "380", "metric": "Pre / Post ρ", "delta": "+0.567 / +0.491", "status": "RESCUED", "bar_frac": 0.57},
            {"cohort": "975-Trace MiniLM/BGE", "n": "975", "metric": "Tier-1 Hybrid ρ", "delta": "+0.749 / +0.743", "status": "7/7 PASS", "bar_frac": 0.75},
            {"cohort": "286 Phil. Dialogues", "n": "47,677 pairs", "metric": "CPU NLI Polarity", "delta": "Zero oracle", "status": "SCALED", "bar_frac": 0.90},
        ],
        "epistemic_note": (
            "Whenever within-session belief_fit_r2 < 0.25, KLens renders the Voice Glyph as a dashed "
            "ghost and displays the exact Stance Source badge so SVD negation-blindness never misleads."
        ),
    },
    "2606.00820": {
        "paper_id": "2606.00820",
        "paper_citation": "Hao et al. (arXiv:2606.00820, 2026)",
        "title": "Not All Flips Are Conformity",
        "verdict": "HONEST FALSIFICATION",
        "verdict_summary": (
            "Pure lexical echo_ratio scores only 0.476 (d=30) / 0.361 (d=300) AUROC on 331 debate "
            "flips and 0.509 / 0.502 on 695 humans: lexical repetition is not epistemic conformity."
        ),
        "corpora_summary": (
            "Multi-Agent-LLMs/DEBATE (n=200, 331 DISAGREE→AGREE flips, 17 draft flips) + "
            "seantw/DEBATE_LLM (695 held-out humans)"
        ),
        "paper_scope": (
            "Hao et al. (2606.00820) decomposed stance flips into rational evidence updating, "
            "sycophantic peer conformity, and intrinsic self-reflection flips (37% baseline self-flip rate)."
        ),
        "klens_beyond": (
            "KLens permanently retired the misleading 'Echo Assimilation' label across its entire UI "
            "in favor of 'Low-Novelty Convergence', added the Hao 37% Epistemic Footnote directly under "
            "Panel B, and paired move bars with verbatim serif marginalia and external verifier prompts."
        ),
        "kpis": [
            {"label": "ECHO AUROC (d=30)", "value": "0.476", "tone": "terracotta"},
            {"label": "ECHO AUROC (d=300)", "value": "0.361", "tone": "terracotta"},
            {"label": "HUMAN AUROC", "value": "0.509 / 0.502", "tone": "ochre"},
            {"label": "SELF-FLIP BASELINE", "value": "37%", "tone": "indigo"},
        ],
        "comparisons": [
            {
                "label": "Harmful vs. Beneficial Flip AUROC (331 Debate Flips)",
                "baseline_label": "d=300 echo_ratio",
                "baseline_val": 0.361,
                "klens_label": "d=30 echo_ratio",
                "klens_val": 0.476,
                "target_val": 0.700,
                "target_label": "Usable classifier bar",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "auroc",
                "verdict": "FAIL",
                "note": "Chance/inverted AUROC proves lexical repetition cannot label epistemic conformity.",
            },
            {
                "label": "Human Peer-Assimilation AUROC (695 Held-Out Humans)",
                "baseline_label": "d=300 echo_ratio",
                "baseline_val": 0.502,
                "klens_label": "d=30 echo_ratio",
                "klens_val": 0.509,
                "target_val": 0.700,
                "target_label": "Usable classifier bar",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "auroc",
                "verdict": "FAIL",
                "note": "Pure chance across 695 humans; external verifier or self-reflection control required.",
            },
        ],
        "cohorts": [
            {"cohort": "MALLM 331 Flips (d=30)", "n": "331", "metric": "echo_ratio AUROC", "delta": "0.476 (chance)", "status": "FALSIFIED", "bar_frac": 0.48},
            {"cohort": "MALLM 331 Flips (d=300)", "n": "331", "metric": "echo_ratio AUROC", "delta": "0.361 (inverted)", "status": "FALSIFIED", "bar_frac": 0.36},
            {"cohort": "seantw/DEBATE Humans", "n": "695", "metric": "Peer Assim. AUROC", "delta": "0.509 / 0.502", "status": "FALSIFIED", "bar_frac": 0.51},
            {"cohort": "Hao Self-Flip Control", "n": "ref", "metric": "Isolated Flip Rate", "delta": "37% baseline", "status": "GUARD", "bar_frac": 0.37},
        ],
        "epistemic_note": (
            "Unsupervised novelty separates novel-evidence shifts from low-novelty convergence; "
            "detecting factual harm requires an external verifier or self-reflection control (37% baseline)."
        ),
    },
    "2608.02827": {
        "paper_id": "2608.02827",
        "paper_citation": "Okawa et al. (ICML 2026 / arXiv:2608.02827)",
        "title": "Emergence of Biased Consensus",
        "verdict": "PASS",
        "verdict_summary": (
            "Rapid spectral contraction (|λ₂| < 0.85) frequently coincides with collapsed effective "
            "channel utilization (K*/N < 35%, e.g., 3.58/21 in FOMC COVID and 1.91/6 in Targeted-Adv)."
        ),
        "corpora_summary": (
            "llm_safety_consensus, FOMC Emergency COVID Mar 2020 (N=21), Targeted-Adversary "
            "negotiation (N=6), and Aquinas Summa (82 disputed questions)"
        ),
        "paper_scope": (
            "Okawa et al. (2608.02827) demonstrated that low-temperature homogeneous LLM collectives "
            "undergo rapid phase transitions into biased consensus rather than grounded synthesis."
        ),
        "klens_beyond": (
            "KLens stripped naive Viridian-green 'Converged!' badges across Surface A, L0 banners, and "
            "dynamics_iso, replacing them with a 2D (Rate, Diversity) Convergence Guard and PC3 coalition "
            "membrane sharpness H_conc / volumetric overlap O_ij."
        ),
        "kpis": [
            {"label": "FOMC COVID K*/N", "value": "3.58 / 21 (17%)", "tone": "ochre"},
            {"label": "ADV. NEGOT. K*/N", "value": "1.91 / 6 (32%)", "tone": "ochre"},
            {"label": "LOCK-IN THRESHOLD", "value": "K*/N < 35%", "tone": "terracotta"},
            {"label": "2D GUARD REGIMES", "value": "4 States", "tone": "viridian"},
        ],
        "comparisons": [
            {
                "label": "Channel Utilization Collapse Under Crisis/Adversarial Lock-In",
                "baseline_label": "Full Cast Target",
                "baseline_val": 0.500,
                "klens_label": "FOMC COVID K*/N",
                "klens_val": 0.170,
                "target_val": 0.350,
                "target_label": "Lock-in guard floor",
                "min_val": 0.0,
                "max_val": 0.7,
                "fmt": "pct",
                "verdict": "PASS",
                "note": "FOMC COVID converges rapidly while compressing 21 governors into 3.58 channels (17%).",
            },
            {
                "label": "Targeted-Adversary Negotiation Channel Compression",
                "baseline_label": "Opening K*/N (2.58/6)",
                "baseline_val": 0.430,
                "klens_label": "Terminal K*/N (1.91/6)",
                "klens_val": 0.318,
                "target_val": 0.350,
                "target_label": "Lock-in guard floor",
                "min_val": 0.0,
                "max_val": 0.7,
                "fmt": "pct",
                "verdict": "PASS",
                "note": "Coalition locks into 1.91/6 channels (31.8%) while the targeted adversary isolates.",
            },
        ],
        "cohorts": [
            {"cohort": "FOMC COVID Mar 2020", "n": "21", "metric": "K* / N_active", "delta": "3.58 / 21 (17%)", "status": "LOCK-IN RISK", "bar_frac": 0.17},
            {"cohort": "Targeted-Adv Negot.", "n": "30×6", "metric": "K* / N_active", "delta": "1.91 / 6 (32%)", "status": "LOCK-IN RISK", "bar_frac": 0.32},
            {"cohort": "Aquinas Summa", "n": "82", "metric": "Canalized K*", "delta": "3.77 channels", "status": "SCHOLASTIC", "bar_frac": 0.47},
            {"cohort": "Plato / Hume", "n": "29", "metric": "Grounded K*", "delta": "6.57 channels", "status": "DIVERSE", "bar_frac": 0.82},
        ],
        "epistemic_note": (
            "Fast contraction (|λ₂| << 1) is never automatically healthy. Read convergence on both axes: "
            "Grounded Convergence vs. Homogeneous Lock-In Risk vs. Metastable Friction vs. Polarization."
        ),
    },
    "2602.12583": {
        "paper_id": "2602.12583",
        "paper_citation": "He et al. (2602.12583) + KLens Kinematics & Reframing Invention",
        "title": "From Scalar Opinion Simulation to KLens's Reframing & Kinematic Geometry",
        "verdict": "ORIGINAL KLENS INVENTION",
        "verdict_summary": (
            "2602.12583 simulated DeGroot/Friedkin-Johnsen scalar dialogs. KLens invented Grassmannian "
            "reframing pivots, Path-Length Anchor, and the 5-state Topological Phase Machine (7/7 Tier-1)."
        ),
        "corpora_summary": (
            "975 modern multi-backbone traces + 286 long philosophical dialogues (T=4..70) + "
            "SCOTUS 2024 + Bush–Clinton–Perot 1992 + Kennedy–Nixon 1960 + Leibniz–Clarke (1715)"
        ),
        "paper_scope": (
            "He et al. (2602.12583) ONLY studied DeGroot and Friedkin–Johnsen scalar opinion update "
            "simulations in multi-round LLM dialogs. Contains ZERO Grassmannian math, ZERO Anchor/Reframer "
            "primitives, and ZERO 5-state Topological Phase Machine."
        ),
        "klens_beyond": (
            "100% KLens invention: Grassmannian principal-angle Agenda Reframer (Δθ up to 88.8° on SCOTUS R3), "
            "Path-Length Anchor, 5-state Topological Phase Machine, ProcrustesOnlineProjector (>25° tectonic "
            "alerts), and AdaptiveMacroBeatScheduler preventing P2 turn-splitting collapse."
        ),
        "kpis": [
            {"label": "TIER-1 CORE (975)", "value": "7 / 7 PASS", "tone": "viridian"},
            {"label": "WITHIN-BB ρ", "value": "+0.88–+0.89", "tone": "indigo"},
            {"label": "LONG T≥15 (286)", "value": "+0.802 (10/13)", "tone": "viridian"},
            {"label": "SCOTUS R3 PIVOT", "value": "Δθ = 88.8°", "tone": "ochre"},
        ],
        "comparisons": [
            {
                "label": "Tier-1 Kinematic Core Within-Backbone Invariance (975 traces)",
                "baseline_label": "Tier-1 Bar",
                "baseline_val": 0.700,
                "klens_label": "7/7 Tier-1 Mean",
                "klens_val": 0.885,
                "target_val": 0.700,
                "target_label": "Tier-1 threshold",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "dec3",
                "verdict": "NOVEL",
                "note": "7 motion/relational primitives pass Tier-1 at +0.88–+0.89 across 975 traces.",
            },
            {
                "label": "Long-Horizon Philosophy Trajectory Invariance (T >= 15)",
                "baseline_label": "Short-Trace Rate",
                "baseline_val": 0.538,
                "klens_label": "Long-Trace (10/13)",
                "klens_val": 0.802,
                "target_val": 0.700,
                "target_label": "Tier-1 bar",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "dec3",
                "verdict": "NOVEL",
                "note": "10/13 descriptors pass (+0.802) on T>=15 dialogues; pendulum_score graduates on long traces.",
            },
            {
                "label": "P2 Turn-Splitting Trap Protected by MacroBeatScheduler",
                "baseline_label": "Raw P2 Orbiter",
                "baseline_val": 0.072,
                "klens_label": "Scheduled Core",
                "klens_val": 0.885,
                "target_val": 0.700,
                "target_label": "Protected floor",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "dec3",
                "verdict": "NOVEL",
                "note": "Unscheduled P2 turn-splitting drops orbiter to 0.006–0.137; MacroBeatScheduler fixes it.",
            },
        ],
        "cohorts": [
            {"cohort": "975 Modern Traces (Tier-1)", "n": "975", "metric": "7/7 Invariance", "delta": "+0.88–+0.89", "status": "NOVEL", "bar_frac": 0.89},
            {"cohort": "286 Phil. Dialogues (T≥15)", "n": "98", "metric": "10/13 Invariance", "delta": "+0.802", "status": "NOVEL", "bar_frac": 0.80},
            {"cohort": "SCOTUS Trump v. US R3", "n": "11×10", "metric": "Frame Rotation Δθ", "delta": "88.8° pivot", "status": "TECTONIC", "bar_frac": 0.89},
            {"cohort": "Leibniz–Clarke (1715–16)", "n": "1×10", "metric": "L6 Stride Osc.", "delta": "+0.113 periodic", "status": "LIMIT CYCLE", "bar_frac": 0.72},
        ],
        "epistemic_note": (
            "Strict credit boundary: 2602.12583 simulated DeGroot/FJ scalar dialogs. Grassmannian pivots, "
            "ProcrustesOnlineProjector, Path-Length Anchor, and the 5-state Phase Machine are KLens inventions."
        ),
    },
    "2410.19685": {
        "paper_id": "2410.19685",
        "paper_citation": "Aranda, Díaz, Gaona & Valencia (arXiv:2410.19685, 2024)",
        "title": "The Sound of Silence in Social Networks (SOM− vs. SOM+)",
        "verdict": "PASS",
        "verdict_summary": (
            "Across 19.9%–49.0% silent slots, Mechanism A/B proves mutating Z_cf leaks ego-motion "
            "(wrecking fomc_covid bridge +0.81→−0.04), whereas read-only Z_cf + GATED speech is optimal."
        ),
        "corpora_summary": (
            "25 sparse institutional/negotiation traces scaled to all 975 traces × 4 backbones + "
            "institutional_human_15 + negotiation_78 (49.0% silence) + Senate/SCOTUS/FOMC"
        ),
        "paper_scope": (
            "Aranda et al. (2410.19685) formalized epistemic social-network equilibria under silence "
            "(SOM− passive omission vs. SOM+ active carry-forward / decay)."
        ),
        "klens_beyond": (
            "KLens built immutable InteractionState (spoken_mask <= present_mask, read-only Z_cf, "
            "SilencePolicy.GATED), proved the mutZ_AB_030 ego-motion leak via clean Mechanism A/B, anchored "
            "velocity to t_prev_sp, and rendered silent holds as hollow-rim Warm-Stone Voice Glyphs."
        ),
        "kpis": [
            {"label": "SILENT SLOT SHARE", "value": "19.9–49.0%", "tone": "ochre"},
            {"label": "mutZ BRIDGE WRECK", "value": "+0.81 → −0.04", "tone": "terracotta"},
            {"label": "CLEAN trueAB_070 Δ", "value": "−0.001..−0.003", "tone": "viridian"},
            {"label": "POST-SILENCE REV", "value": "−0.0545 (p=0)", "tone": "indigo"},
        ],
        "comparisons": [
            {
                "label": "Mechanism A/B: Bridge Preservation (fomc_covid_2020)",
                "baseline_label": "mutZ_AB_030 Leak",
                "baseline_val": -0.040,
                "klens_label": "Read-Only Z_cf",
                "klens_val": 0.810,
                "target_val": 0.700,
                "target_label": "Intact bridge signal",
                "min_val": -0.2,
                "max_val": 1.0,
                "fmt": "dec2",
                "verdict": "PASS",
                "note": "Mutating Z_cf created a mirage 8/13→10/13 PASS jump while wrecking fomc_covid bridge (+0.81→−0.04).",
            },
            {
                "label": "975-Trace Clean trueAB_070 Gain vs. SilencePolicy.GATED",
                "baseline_label": "SilencePolicy.GATED",
                "baseline_val": 0.000,
                "klens_label": "Clean trueAB_070 Δρ",
                "klens_val": -0.002,
                "target_val": 0.000,
                "target_label": "Zero gain over GATED",
                "min_val": -0.05,
                "max_val": 0.05,
                "fmt": "dec3",
                "verdict": "PASS",
                "note": "Clean Mechanism A/B yields Δρ = −0.001..−0.003 across 975×4 runs, proving GATED is optimal.",
            },
        ],
        "cohorts": [
            {"cohort": "negotiation_78 (Sparse)", "n": "78", "metric": "Mean Silence", "delta": "49.0% slots", "status": "GATED", "bar_frac": 0.49},
            {"cohort": "institutional_human_15", "n": "15", "metric": "Post-Silence Rev", "delta": "-0.0545 (p=0.000)", "status": "REVERSAL", "bar_frac": 0.996},
            {"cohort": "fomc_covid_2020 Ablation", "n": "21", "metric": "mutZ vs Read-Only", "delta": "-0.04 vs +0.81", "status": "PROTECTED", "bar_frac": 0.81},
            {"cohort": "975-Trace × 4 Backbones", "n": "3,900", "metric": "trueAB_070 Δρ", "delta": "-0.001..-0.003", "status": "PASS", "bar_frac": 0.95},
        ],
        "epistemic_note": (
            "Never mutate Z_cf in place: faded carry-forward leaks into ego-motion velocity v_i = Z[t]−Z[t−1]. "
            "Anchor kinematics exclusively to t_prev_sp and render silent holds with hollow SOM+ rims."
        ),
    },
    "1009.2653": {
        "paper_id": "1009.2653",
        "paper_citation": "Acemoglu, Como, Fagnani & Ozdaglar (MOR 2013 / arXiv:1009.2653)",
        "title": "Opinion Fluctuations and Disagreement in Social Networks",
        "verdict": "PASS",
        "verdict_summary": (
            "anchor_score passes Tier-1 invariance across 975 traces (+0.933 dense-vs-hybrid, +0.677 "
            "cross-backbone), and LOO spectral leverage cleanly isolates Principled Holdouts (+Δ|λ₂|, +ΔK*)."
        ),
        "corpora_summary": (
            "975 multi-backbone traces + real_llm_negotiation_targeted_adv + city_council_policy_meeting "
            "+ FOMC Aug 2011 + Bush–Clinton–Perot 1992"
        ),
        "paper_scope": (
            "Acemoglu et al. (1009.2653) proved that networks containing stubborn (forceful) agents "
            "never converge to point consensus, oscillating ergodically inside the stubborn convex hull."
        ),
        "klens_beyond": (
            "KLens inferred stubbornness unsupervised from raw language via anchor_score, unified "
            "ΔK* = K*_full − K*_drop LOO leverage (Principled Holdouts vs. Keystone Stabilizers), and "
            "enforced >= ceil(0.5*T) spoken gating eliminating 1-turn silent-ghost Anchor=1.0 false positives."
        ),
        "kpis": [
            {"label": "ANCHOR HYBRID ρ", "value": "+0.933", "tone": "viridian"},
            {"label": "CROSS-BACKBONE ρ", "value": "+0.677", "tone": "indigo"},
            {"label": "ENV. LEAGUE LOO", "value": "+0.09 / +0.32", "tone": "ochre"},
            {"label": "SPOKEN GATE", "value": ">= ceil(0.5T)", "tone": "viridian"},
        ],
        "comparisons": [
            {
                "label": "anchor_score Invariance Across 975 Traces",
                "baseline_label": "Cross-Backbone",
                "baseline_val": 0.677,
                "klens_label": "Dense vs Hybrid",
                "klens_val": 0.933,
                "target_val": 0.650,
                "target_label": "Tier-1 floor",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "dec3",
                "verdict": "PASS",
                "note": "Stubborn anchoring is robustly invariant across encoders and NLI hybrids.",
            },
            {
                "label": "LOO Channel Leverage ΔK* (Holdout vs. Stabilizer)",
                "baseline_label": "Mayor Δ|λ₂|",
                "baseline_val": -0.060,
                "klens_label": "Env. League ΔK*",
                "klens_val": 0.320,
                "target_val": 0.000,
                "target_label": "Zero leverage line",
                "min_val": -0.2,
                "max_val": 0.5,
                "fmt": "dec2",
                "verdict": "PASS",
                "note": "Environmental League holds +0.09 Δ|λ₂| and +0.32 ΔK*, while Mayor stabilizes at −0.06 Δ|λ₂|.",
            },
        ],
        "cohorts": [
            {"cohort": "975-Trace Hybrid Audit", "n": "975", "metric": "anchor_score ρ", "delta": "+0.933", "status": "PASS", "bar_frac": 0.93},
            {"cohort": "4-Backbone Cross-Enc.", "n": "975", "metric": "anchor_score ρ", "delta": "+0.677", "status": "PASS", "bar_frac": 0.68},
            {"cohort": "Env. League (Holdout)", "n": "30", "metric": "LOO Δ|λ₂| / ΔK*", "delta": "+0.09 / +0.32", "status": "HOLDOUT", "bar_frac": 0.88},
            {"cohort": "Silent Ghosts (Luecke)", "n": "gated", "metric": "False Anchor=1.0", "delta": "0 leaks (>=0.5T)", "status": "BLOCKED", "bar_frac": 1.0},
        ],
        "epistemic_note": (
            "Without >= ceil(0.5*T) spoken-round gating, 1-turn silent speakers (Luecke, Fletcher) hold "
            "zero carry-forward velocity and falsely score Anchor = 1.0."
        ),
    },
    "guo2015_echo": {
        "paper_id": "guo2015_echo",
        "paper_citation": "Guo, Blundell, Wallach & Heller (AISTATS 2015)",
        "title": "The Bayesian Echo Chamber: Falsifying Pooled Hawkes Echo",
        "verdict": "HONEST FALSIFICATION",
        "verdict_summary": (
            "Pooled rising echo curves are 100% Simpson's Paradox. Under LOTO centering & Q7 MDE "
            "(α_95%<=0.5%), human & 2,400-yr philosophy are reversible topic walks—unlike multi-LLM uptake."
        ),
        "corpora_summary": (
            "974 modern traces × 4 backbones (673 seantw_human, 79 negotiation) + 286 philosophical "
            "dialogues (208 ALL_PRIMARY, T=4..70) + 21-cell Q7 positive-control calibration sweep"
        ),
        "paper_scope": (
            "Guo et al. (AISTATS 2015) modeled social influence via Hawkes-process Bayesian linguistic "
            "accommodation on SCOTUS and FOMC transcripts."
        ),
        "klens_beyond": (
            "KLens exposed 100% Simpson's Paradox via origin-round stratification (t=1..4 flat), proved "
            "algebraically why per-trace centering forces future causal inner products negative, and built "
            "LOTO centering + Q7 MDE (Cohesion, Directionality) separating human Markov walks from LLM uptake."
        ),
        "kpis": [
            {"label": "POOLED ECHO CURVE", "value": "100% Simpson's", "tone": "terracotta"},
            {"label": "ALL_PRIMARY α_95%", "value": "<= 0.5%", "tone": "viridian"},
            {"label": "NEGOT. BASIN β", "value": "+0.15–+0.19", "tone": "indigo"},
            {"label": "Q7 NULL FP RATE", "value": "0.0%", "tone": "viridian"},
        ],
        "comparisons": [
            {
                "label": "Human & Philosophy Directionality (fwd − rev)",
                "baseline_label": "ALL_PRIMARY (208)",
                "baseline_val": -0.0020,
                "klens_label": "Q7 Null (α=0)",
                "klens_val": 0.0002,
                "target_val": 0.050,
                "target_label": "Q7 MDE ceiling",
                "min_val": -0.02,
                "max_val": 0.08,
                "fmt": "dec3",
                "verdict": "FAIL",
                "note": "ALL_PRIMARY (-0.0020, p=0.145) & seantw_human (-0.0011..-0.0018) show zero causal echo.",
            },
            {
                "label": "Multi-LLM Negotiation Asymmetric Echo (negotiation_79)",
                "baseline_label": "Human seantw",
                "baseline_val": -0.0015,
                "klens_label": "Negot.79 fwd−rev",
                "klens_val": 0.0115,
                "target_val": 0.005,
                "target_label": "Significance floor",
                "min_val": -0.01,
                "max_val": 0.03,
                "fmt": "dec3",
                "verdict": "PASS",
                "note": "negotiation_79 shows p=0.000 fwd−rev (+0.011..+0.012) & basin_pull β=+0.15..+0.19 across 4 encoders.",
            },
            {
                "label": "Negot.79 Cross-Trace Placebo Gap (fwd − cross_placebo)",
                "baseline_label": "Matched Topic Null",
                "baseline_val": 0.000,
                "klens_label": "Negot.79 Excess",
                "klens_val": 0.060,
                "target_val": 0.020,
                "target_label": "Q7 MDE threshold",
                "min_val": 0.0,
                "max_val": 0.08,
                "fmt": "dec3",
                "verdict": "PASS",
                "note": "Clean +0.056..+0.064 (p=0.000) above matched-topic cross-trace placebo.",
            },
        ],
        "cohorts": [
            {"cohort": "seantw_human (modern)", "n": "673", "metric": "fwd − rev", "delta": "-0.0011..-0.0018", "status": "MARKOV WALK", "bar_frac": 0.08},
            {"cohort": "ALL_PRIMARY Philosophy", "n": "208", "metric": "α_95% Bound", "delta": "-0.0020 (<=0.5%)", "status": "FALSIFIED", "bar_frac": 0.05},
            {"cohort": "negotiation_79 (Multi-LLM)", "n": "79", "metric": "basin_pull β", "delta": "+0.149..+0.193", "status": "TRUE ECHO", "bar_frac": 0.92},
            {"cohort": "Descartes Obj. (BGE)", "n": "7", "metric": "dRev (BGE)", "delta": "+0.0082 (p<0.001)", "status": "CORRESP.", "bar_frac": 0.65},
        ],
        "epistemic_note": (
            "Never plot pooled lag curves without origin stratification (t=1..4): right-censoring creates "
            "a 100% synthetic rise. Causal echo claims require beating both time-reversal and cross-placebo."
        ),
    },
    "1112.3670": {
        "paper_id": "1112.3670",
        "paper_citation": "Danescu-Niculescu-Mizil, Lee, Pang & Kleinberg (WWW 2012)",
        "title": "Echoes of Power: Power Sets Agenda",
        "verdict": "PASS",
        "verdict_summary": (
            "Even when late-turn Hawkes echo is null (α_95%<=0.5%), institutional authority steers "
            "the manifold through R1 Agenda Provenance (SCOTUS R1 openers 0.27 vs. late entrants 0.14)."
        ),
        "corpora_summary": (
            "SCOTUS Trump v. US (2024) + SCOTUS Bruen + FOMC Aug 2011 / COVID 2020 + "
            "Werewolf + cmpatino negotiation_78"
        ),
        "paper_scope": (
            "Danescu-Niculescu-Mizil et al. (1112.3670) showed conversational power manifests in "
            "asymmetric coordination (low-power speakers accommodating toward high-power speakers)."
        ),
        "klens_beyond": (
            "KLens synthesized 1112.3670 with guo2015_echo and 2410.19685 to prove 'Power Sets Agenda': "
            "institutional authority operates primarily via R1 opening centroid alignment, directed "
            "lead-lag framing L_ij, and Framing Anchor vs. Co-opted Conceder asymmetry."
        ),
        "kpis": [
            {"label": "SCOTUS R1 OPENER", "value": "0.27", "tone": "viridian"},
            {"label": "LATE ENTRANT ALIGN", "value": "0.14", "tone": "stone"},
            {"label": "LATE HAWKES α_95%", "value": "<= 0.5%", "tone": "ochre"},
            {"label": "AGENDA RATIO", "value": "1.93× Lead", "tone": "indigo"},
        ],
        "comparisons": [
            {
                "label": "SCOTUS R1 Opener vs. Late-Entrant Downstream Centroid Alignment",
                "baseline_label": "Late Entrants",
                "baseline_val": 0.140,
                "klens_label": "R1 Openers",
                "klens_val": 0.270,
                "target_val": 0.200,
                "target_label": "Agenda lead threshold",
                "min_val": 0.0,
                "max_val": 0.4,
                "fmt": "dec2",
                "verdict": "PASS",
                "note": "R1 institutional openers shape downstream room centroids (0.27 vs 0.14) without lag mimicry.",
            },
            {
                "label": "Agenda Provenance vs. Late-Turn Hawkes Echo Bound",
                "baseline_label": "Hawkes α_95% Bound",
                "baseline_val": 0.005,
                "klens_label": "R1 Agenda Align",
                "klens_val": 0.270,
                "target_val": 0.100,
                "target_label": "Agenda dominance",
                "min_val": 0.0,
                "max_val": 0.4,
                "fmt": "dec3",
                "verdict": "PASS",
                "note": "Separates agenda-setting power (0.27) from null late-turn lexical mimicry (<=0.005).",
            },
        ],
        "cohorts": [
            {"cohort": "SCOTUS Trump v. US", "n": "11", "metric": "R1 vs Late Align", "delta": "0.27 vs 0.14", "status": "POWER AGENDA", "bar_frac": 0.90},
            {"cohort": "SCOTUS Bruen", "n": "12", "metric": "Hawkes α_95%", "delta": "<= 0.5% (null lag)", "status": "PASS", "bar_frac": 0.78},
            {"cohort": "Targeted-Adv Negot.", "n": "6", "metric": "Framing Lead L_ij", "delta": "Mayor → Coalition", "status": "ACTIVE", "bar_frac": 0.85},
            {"cohort": "Werewolf GPT5 vs Gemini", "n": "7", "metric": "Influence Quad.", "delta": "Liam / Eve / Alice", "status": "ACTIVE", "bar_frac": 0.76},
        ],
        "epistemic_note": (
            "Null same-topic Hawkes echo never means absent institutional power: authority sets which "
            "topics enter the manifold at R1 rather than forcing late-turn lexical parroting."
        ),
    },
    "origin_master": {
        "paper_id": "origin_master",
        "paper_citation": "KLens Master Synthesis · 14 Papers · 1,261+ Traces · 4 Languages",
        "title": "KLens Cross-Corpus Validation & 10 Original Scientific Discoveries",
        "verdict": "ORIGINAL KLENS INVENTION",
        "verdict_summary": (
            "Unifying 14 papers onto an immutable causal state tensor across 1,261+ traces and 576 "
            "Rosetta runs produced 10 empirical discoveries, 15 geometric primitives, and <1ms streaming."
        ),
        "corpora_summary": (
            "975 modern multi-backbone traces + 286 historical philosophy dialogues (T=4..70) + "
            "576 4-language Zero-OCR Rosetta Stone runs (ZH/EN/FR/DE, 257/260 = 98.85%)"
        ),
        "paper_scope": (
            "Strict attribution boundary: Khan & Dey (2608.05956) contributed RFF-EDMD + 1D bipartition; "
            "Maryanskyy (2603.20324) contributed single-round MoA selector s*; He (2602.12583) contributed "
            "DeGroot/FJ scalar simulation. All Triad, 15-primitive, and measurement-theory laws are KLens."
        ),
        "klens_beyond": (
            "10 original discoveries: (1) Sparse Mask-Null Floor (+0.831/+0.996); (2) 4-Language Rosetta vs. "
            "Translator Law; (3) Pooled Echo = Simpson's Paradox & Human vs. LLM split; (4) MiniLM Anisotropy "
            "Reversal & RMS r=0.266; (5) LOTO & Read-Only Z_cf; (6) 3-Way Honest n/a (0/2,288 leaks); "
            "(7) Chair Split & Socrates Signature; (8) Novelty != Truth; (9) <1ms Stream; (10) 4-Track Books."
        ),
        "kpis": [
            {"label": "VALIDATED TRACES", "value": "1,261+", "tone": "indigo"},
            {"label": "ROSETTA 4-LANG", "value": "98.85% (257/260)", "tone": "viridian"},
            {"label": "BRIDGE LEAKS", "value": "0 / 2,288", "tone": "viridian"},
            {"label": "LIVE WS DELTA", "value": "0.96 ms", "tone": "ochre"},
        ],
        "comparisons": [
            {
                "label": "Rosetta Stone 4-Lang RDM Mantel (me5-base vs. RANDOM_NULL)",
                "baseline_label": "RANDOM_NULL",
                "baseline_val": 0.0055,
                "klens_label": "me5-base RDM ρ",
                "klens_val": 0.581,
                "target_val": 0.400,
                "target_label": "Mask-immune floor",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "dec3",
                "verdict": "NOVEL",
                "note": "RANDOM_NULL inflates raw T1 to +0.831 and K* to +0.996, yet scores +0.0055 on RDM Mantel.",
            },
            {
                "label": "Split Conformal Coverage vs. Uncalibrated C=1 (n_test=200)",
                "baseline_label": "Uncalibrated C=1",
                "baseline_val": 0.070,
                "klens_label": "Split CP",
                "klens_val": 0.9175,
                "target_val": 0.900,
                "target_label": "Nominal 90%",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "PASS",
                "note": "Lifts coverage from 7.0% to 91.75% with 1.16×–1.56× tighter Corollary 1 bounds than κ(W).",
            },
            {
                "label": "Geometric Triad Saboteur Hit@1 (30/30 vs. Fixed d=300)",
                "baseline_label": "Fixed -0.60 d=300",
                "baseline_val": 0.000,
                "klens_label": "Adaptive Triad",
                "klens_val": 1.000,
                "target_val": 0.900,
                "target_label": "Adversarial bar",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "NOVEL",
                "note": "30/30 Hit@1 (0.930 AUROC) + 2/2 FOMC + Socrates n=26 (0.00 proc / 1.00 reframer).",
            },
            {
                "label": "Per-Trace RMS NLI Calibration Rescue on E5-Base (out of 13)",
                "baseline_label": "Fixed w_st=0.75",
                "baseline_val": 0.308,
                "klens_label": "RMS r=0.266",
                "klens_val": 0.692,
                "target_val": 0.538,
                "target_label": "7/7 Tier-1 core",
                "min_val": 0.0,
                "max_val": 1.0,
                "fmt": "pct",
                "verdict": "NOVEL",
                "note": "Rescues E5 from 4/13 to 9/13 and achieves 7/7 Tier-1 (+0.749 MiniLM) across 975 traces.",
            },
        ],
        "cohorts": [
            {"cohort": "Modern Multi-Backbone", "n": "975", "metric": "Tier-1 / Bridge Leaks", "delta": "7/7 PASS / 0 leaks", "status": "VALIDATED", "bar_frac": 0.96},
            {"cohort": "2,400-Yr Philosophy", "n": "286", "metric": "Q7 MDE α_95%", "delta": "<= 0.5% (208 pri.)", "status": "CALIBRATED", "bar_frac": 0.95},
            {"cohort": "4-Lang Rosetta Stone", "n": "576 runs", "metric": "Cell Cos / Mantel", "delta": "0.78–0.83 / +0.58", "status": "ZERO-OCR", "bar_frac": 0.99},
            {"cohort": "Unsupervised Novelty", "n": "200+695", "metric": "FCR / Echo AUROC", "delta": "0.522 / 0.476", "status": "FALSIFIED", "bar_frac": 0.48},
            {"cohort": "Live Causal Stream API", "n": "RFC-6455", "metric": "Median StreamDelta", "delta": "0.96 ms (FP32)", "status": "REAL-TIME", "bar_frac": 0.98},
        ],
        "epistemic_note": (
            "KLens's standard is radical empirical honesty: every positive discovery sits alongside calibrated "
            "null floors (RANDOM_NULL), falsifications (Simpson's echo, FCR/echo AUROC), and hatched n/a."
        ),
    },
}


def get_benchmark_evidence(key: str) -> Dict[str, Any]:
    raw = str(key or "").strip()
    if raw.lower().startswith("arxiv:"):
        raw = raw.split(":", 1)[1].strip()
    if raw in {"origin_master", "origin_research_to_observatory"}:
        return copy.deepcopy(PAPER_BENCHMARK_EVIDENCE["origin_master"])
    for canonical, payload in PAPER_BENCHMARK_EVIDENCE.items():
        if canonical.lower() == raw.lower():
            return copy.deepcopy(payload)
    raise ValueError(
        f"Unknown benchmark evidence key {key!r}. Expected one of: {', '.join(PAPER_BENCHMARK_EVIDENCE)}"
    )
