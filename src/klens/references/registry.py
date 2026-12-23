from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class PaperReference:
    id: str
    short: str
    title: str
    authors: str
    year: int
    venue_or_arxiv: str
    url: str
    bibtex: str
    modules: Tuple[str, ...]
    primary_lenses: Tuple[str, ...]
    primary_panels: Tuple[str, ...]
    default_dataset: str
    alternate_datasets: Tuple[str, ...]
    key_claim: str
    epistemic_guard: str
    replication_metrics: Tuple[str, ...]

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        for key in (
            "modules",
            "primary_lenses",
            "primary_panels",
            "alternate_datasets",
            "replication_metrics",
        ):
            raw[key] = list(raw[key])
        return raw


@dataclass(frozen=True)
class LineageReference:
    id: str
    title: str
    citations: Tuple[str, ...]
    summary: str
    modules: Tuple[str, ...]
    primary_lenses: Tuple[str, ...]

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        for key in ("citations", "modules", "primary_lenses"):
            raw[key] = list(raw[key])
        return raw


PRIMARY_PAPERS: Tuple[PaperReference, ...] = (
    PaperReference(
        id="2608.05956",
        short="Khan & Dey",
        title="Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis",
        authors="Nuzhat Khan and Indrakshi Dey",
        year=2026,
        venue_or_arxiv="arXiv:2608.05956 [cs.MA]",
        url="https://arxiv.org/abs/2608.05956",
        bibtex=(
            "@article{khan2026certifying,\n"
            "  title={Certifying Collective Reasoning in Multi-Agent Systems via Koopman Spectral Analysis},\n"
            "  author={Khan, Nuzhat and Dey, Indrakshi},\n"
            "  journal={arXiv preprint arXiv:2608.05956},\n"
            "  year={2026},\n"
            "  eprint={2608.05956},\n"
            "  archivePrefix={arXiv},\n"
            "  primaryClass={cs.MA},\n"
            "  url={https://arxiv.org/abs/2608.05956}\n"
            "}"
        ),
        modules=("spectral.py", "vis_spectrum.py", "vis_basins.py"),
        primary_lenses=("spectrum", "rigor", "basins", "telemetry"),
        primary_panels=("spectrum", "rigor", "basins", "dynamics"),
        default_dataset="samples/real_llm_negotiation_gpt4_coop.json",
        alternate_datasets=(
            "samples/real_llm_werewolf_gpt5_vs_gemini.json",
            "samples/llm_safety_consensus.json",
            "samples/fomc_monetary_policy_aug2011.json",
        ),
        key_claim=(
            "Centered RFF-EDMD Koopman spectral certification (|lambda_2|, T_cert), state "
            "centering, and 1D slow-mode eigenmode sign bipartition (clustering), outperforming "
            "persistence in walk-forward prediction across 93.8-97.1% of real transcripts. "
            "Contains zero outlier/contrarian/orthogonal Triad and zero 15-primitive actor-trajectory descriptors."
        ),
        epistemic_guard=(
            "Scope 2608.05956 strictly to RFF-EDMD |lambda_2|, T_cert, state centering, and 1D "
            "eigenmode bipartition; lambda_2 loadings track bilateral tug-of-war rather than "
            "third-party sabotage. Multi-Cluster Local Residuals (Phantom Center), Geometric "
            "Triad, WF Fit Conf pairing, Limit Cycle, and 5-state Phase Machine are KLens originals."
        ),
        replication_metrics=(
            "lambda_2",
            "t_cert_koopman",
            "walk_forward_error",
            "walk_forward_confidence",
            "peak_operator_norm",
            "has_transient_overshoot",
            "non_normality_index",
            "top_mode_loader",
            "contractive_area_fraction",
        ),
    ),
    PaperReference(
        id="2610.28285",
        short="Dey & Marchetti",
        title="Conformal Koopman Certificates for Nonlinear Multi-Agent Consensus on Time-Evolving Graphs",
        authors="Indrakshi Dey and Nicola Marchetti",
        year=2026,
        venue_or_arxiv="arXiv:2610.28285",
        url="https://arxiv.org/abs/2610.28285",
        bibtex=(
            "@article{dey2026conformal,\n"
            "  title={Conformal Koopman Certificates for Nonlinear Multi-Agent Consensus on Time-Evolving Graphs},\n"
            "  author={Dey, Indrakshi and Marchetti, Nicola},\n"
            "  journal={arXiv preprint arXiv:2610.28285},\n"
            "  year={2026},\n"
            "  eprint={2610.28285},\n"
            "  archivePrefix={arXiv},\n"
            "  url={https://arxiv.org/abs/2610.28285}\n"
            "}"
        ),
        modules=("spectral.py", "vis_conformal.py", "evidence.py"),
        primary_lenses=("conformal", "integrity", "rigor"),
        primary_panels=("conformal", "integrity", "C5"),
        default_dataset="samples/debate_bush_clinton_perot_1992_full.json",
        alternate_datasets=(
            "samples/real_llm_debate_des_moines.json",
            "samples/real_llm_debate_bitcoin.json",
            "samples/real_llm_debate_bee_sting.json",
            "samples/real_llm_debate_boolean_logic.json",
            "samples/real_llm_negotiation_gpt4_coop.json",
            "samples/real_llm_negotiation_targeted_adv.json",
            "samples/real_llm_werewolf_gpt5_vs_gemini.json",
            "samples/real_llm_werewolf_wolves_win.json",
            "samples/debate_kennedy_nixon_1960_full.json",
        ),
        key_claim=(
            "Split conformal calibration turns EDMD decay rates into simultaneous finite-sample "
            "deadline certificates T_CK(epsilon) (91.75% pooled coverage vs 7.0% for C=1), "
            "guarded by Section IV-4 kappa(W) sweeps and Theorem 2 decision margins."
        ),
        epistemic_guard=(
            "Distinguish exchangeable cross-trace Split CP from non-exchangeable single-trace "
            "rolling diagnostics; explicitly flag q_{1-delta} = inf when n_calibration < 9 at "
            "delta = 0.10, and badge Theorem 2 calibration mode."
        ),
        replication_metrics=(
            "calibration_mode",
            "exchangeable",
            "n_calibration",
            "rho_hat",
            "is_contractive",
            "q_primary_exact",
            "q_primary_plot",
            "q_primary_is_infinite",
            "kappa_w",
            "spurious_warning_nominal",
            "empirical_coverage_conformal",
            "empirical_coverage_uncalibrated",
            "t_conformal_eps05",
            "t_kappa_eps05",
            "decision_nominal_margin",
            "decision_certified_margin",
            "decision_calibration_mode",
        ),
    ),
    PaperReference(
        id="2506.15589",
        short="Bakker",
        title="Multi-Agent, Multi-Scale Systems with the Koopman Operator",
        authors="Craig Bakker",
        year=2025,
        venue_or_arxiv="arXiv:2506.15589 [math.DS]",
        url="https://arxiv.org/abs/2506.15589",
        bibtex=(
            "@article{bakker2025multiagent,\n"
            "  title={Multi-Agent, Multi-Scale Systems with the Koopman Operator},\n"
            "  author={Bakker, Craig},\n"
            "  journal={arXiv preprint arXiv:2506.15589},\n"
            "  year={2025},\n"
            "  eprint={2506.15589},\n"
            "  archivePrefix={arXiv},\n"
            "  primaryClass={math.DS},\n"
            "  url={https://arxiv.org/abs/2506.15589}\n"
            "}"
        ),
        modules=("spectral.py", "stream.py"),
        primary_lenses=("spectrum", "flow", "basins", "dynamics"),
        primary_panels=("spectrum", "flow", "dynamics"),
        default_dataset="samples/fomc_emergency_covid_mar2020.json",
        alternate_datasets=(
            "samples/swarm_deliberation_24agents.jsonl",
            "samples/fomc_monetary_policy_aug2011.json",
        ),
        key_claim=(
            "Structured multi-agent, multi-scale Koopman formulations separate slow macro-faction "
            "dynamics from fast intra-faction residuals while exposing coupled non-normal transient "
            "growth and Hungarian basin migrations."
        ),
        epistemic_guard=(
            "Pair hierarchical macro-faction coarse-graining (N >= 12) with per-agent micro "
            "residuals and Hungarian migration tracking so rapid mid-debate defections are "
            "never blurred inside static macro-centroid averages."
        ),
        replication_metrics=(
            "n_speakers",
            "hierarchical_enabled",
            "n_basins",
            "total_migrations",
            "n_merges",
            "n_splits",
            "peak_operator_norm",
            "non_normality_index",
            "has_transient_overshoot",
            "terminal_topological_state",
        ),
    ),
    PaperReference(
        id="2602.03794",
        short="Yang et al.",
        title="Understanding Agent Scaling in LLM-Based Multi-Agent Systems via Diversity",
        authors="Yingxuan Yang, Chengrui Qu, Muning Wen, Laixi Shi, Ying Wen, Weinan Zhang, Adam Wierman, and Shangding Gu",
        year=2026,
        venue_or_arxiv="arXiv:2602.03794",
        url="https://arxiv.org/abs/2602.03794",
        bibtex=(
            "@article{yang2026scaling,\n"
            "  title={Understanding Agent Scaling in LLM-Based Multi-Agent Systems via Diversity},\n"
            "  author={Yang, Yingxuan and Qu, Chengrui and Wen, Muning and Shi, Laixi and Wen, Ying and Zhang, Weinan and Wierman, Adam and Gu, Shangding},\n"
            "  journal={arXiv preprint arXiv:2602.03794},\n"
            "  year={2026},\n"
            "  eprint={2602.03794},\n"
            "  archivePrefix={arXiv},\n"
            "  url={https://arxiv.org/abs/2602.03794}\n"
            "}"
        ),
        modules=("channels.py", "spectral.py", "vis_leverage.py"),
        primary_lenses=("channels", "leverage", "spectrum", "paths", "flow"),
        primary_panels=("channels", "leverage", "spectrum", "C3"),
        default_dataset="samples/fomc_monetary_policy_aug2011.json",
        alternate_datasets=(
            "samples/delaware_merger_deliberation.json",
            "samples/real_llm_debate_bitcoin.json",
            "samples/swarm_deliberation_24agents.jsonl",
        ),
        key_claim=(
            "Collective scaling saturates at the effective reasoning channel count K* <= N, "
            "separating diverse human deliberations (K* = 3.58-5.85) from collapsed LLM swarms "
            "(K* = 1.28-3.16) and surfacing diversity keystones via leave-one-out Delta K*."
        ),
        epistemic_guard=(
            "Never compare raw uncentered K* across different embedding backbones or cast sizes; "
            "pair K* with the K* / N_active utilization ratio, encoder stamp, and unified-sign "
            "LOO Delta K* (+ = Diversity Keystone)."
        ),
        replication_metrics=(
            "initial_k_star",
            "terminal_k_star",
            "k_star_delta",
            "n_active_speakers",
            "k_star_utilization_ratio",
            "top_diversity_keystone",
            "max_delta_k_star",
            "quadrant_counts",
        ),
    ),
    PaperReference(
        id="2603.20324",
        short="Maryanskyy et al.",
        title="When Agents Disagree: The Selection Bottleneck in Multi-Agent LLM Pipelines",
        authors="Artem Maryanskyy, Dmitry Budnikov, and Alibek T. Kaliyev",
        year=2026,
        venue_or_arxiv="arXiv:2603.20324",
        url="https://arxiv.org/abs/2603.20324",
        bibtex=(
            "@article{maryanskyy2026disagree,\n"
            "  title={When Agents Disagree: The Selection Bottleneck in Multi-Agent LLM Pipelines},\n"
            "  author={Maryanskyy, Artem and Budnikov, Dmitry and Kaliyev, Alibek T.},\n"
            "  journal={arXiv preprint arXiv:2603.20324},\n"
            "  year={2026},\n"
            "  eprint={2603.20324},\n"
            "  archivePrefix={arXiv},\n"
            "  url={https://arxiv.org/abs/2603.20324}\n"
            "}"
        ),
        modules=("spectral.py", "vis_triad.py", "geometry.py"),
        primary_lenses=("triad", "geometry", "rigor"),
        primary_panels=("triad", "geometry", "C1"),
        default_dataset="samples/real_llm_negotiation_targeted_adv.json",
        alternate_datasets=(
            "samples/fda_aducanumab_adcom.json",
            "samples/puc_infrastructure_hearing.json",
            "samples/debate_bush_clinton_perot_1992.json",
            "samples/real_llm_werewolf_wolves_win.json",
        ),
        key_claim=(
            "Analyzes single-round generate-then-select LLM pipelines (MoA vs. Self-MoA) and "
            "derives the scalar judge selection bottleneck threshold s* under disagreement. "
            "Contains zero embedding geometry, zero multi-turn trajectories, and zero Geometric "
            "Triad, procedural_score, or bridge_status (all 100% KLens original inventions)."
        ),
        epistemic_guard=(
            "Credit 2603.20324 strictly as motivation (single-round scalar judge selection "
            "bottleneck s*). The Geometric Triad (0/90/180/Outlier), Procedural Chair vs. "
            "Substantive Orthogonal split (procedural_score), bridge_status, 15 Layer-2 "
            "primitives, and hatched n/a 3-way applicability conservation are KLens originals."
        ),
        replication_metrics=(
            "orthogonal_agent",
            "orthogonal_z_score",
            "is_statistically_orthogonal",
            "orthogonal_procedural_score",
            "orthogonal_glyph_class",
            "contrarian_agent",
            "contrarian_angle_deg",
            "triad_role_counts",
            "bridge_status",
            "not_applicable_descriptor_count",
        ),
    ),
    PaperReference(
        id="2612.03780",
        short="Kong et al.",
        title="DISSENT: Breaking False Consensus in Multi-Agent Debate via Evidence-Grounded Adaptive Control",
        authors="Chuyi Kong, Wenya Xie, Yiming Wu, Wei Gao, and Jing Ma",
        year=2026,
        venue_or_arxiv="arXiv:2612.03780",
        url="https://arxiv.org/abs/2612.03780",
        bibtex=(
            "@article{kong2026dissent,\n"
            "  title={DISSENT: Breaking False Consensus in Multi-Agent Debate via Evidence-Grounded Adaptive Control},\n"
            "  author={Kong, Chuyi and Xie, Wenya and Wu, Yiming and Gao, Wei and Ma, Jing},\n"
            "  journal={arXiv preprint arXiv:2612.03780},\n"
            "  year={2026},\n"
            "  eprint={2612.03780},\n"
            "  archivePrefix={arXiv},\n"
            "  url={https://arxiv.org/abs/2612.03780}\n"
            "}"
        ),
        modules=("evidence.py", "vis_integrity.py", "alerts.py"),
        primary_lenses=("integrity", "narrative", "dynamics"),
        primary_panels=("integrity", "C5"),
        default_dataset="samples/real_llm_debate_des_moines.json",
        alternate_datasets=(
            "samples/real_llm_debate_bitcoin.json",
            "samples/real_llm_debate_bee_sting.json",
            "samples/real_llm_debate_boolean_logic.json",
        ),
        key_claim=(
            "Tracking evidence novelty decay detects the Evidence Collapse Point (ECP) for "
            "adaptive debate termination, preserving accuracy while saving 13.8-18.4% of tokens "
            "once rounds saturate without new claims."
        ),
        epistemic_guard=(
            "Frame Panel A as Evidence Saturation & ECP Audit rather than factual-error detection: "
            "unsupervised false_consensus_risk achieves AUROC 0.371 (hybrid) / 0.522 (TF-IDF) "
            "because correct consensuses saturate faster; an external verifier is required for truth."
        ),
        replication_metrics=(
            "ecp_round",
            "ecp_triggered",
            "false_consensus_risk",
            "integrity_verdict",
            "novelty_threshold",
            "novelty_threshold_mode",
            "initial_novelty_rate",
            "terminal_novelty_rate",
            "mean_novelty_margin",
        ),
    ),
    PaperReference(
        id="2605.15343",
        short="Yang, Flechtner, Dailisan & Bakker",
        title="Belief Engine: Configurable and Inspectable Stance Dynamics in Multi-Agent LLM Deliberation",
        authors="Joshua C. Yang, Maurice Flechtner, Damian Dailisan, and Michiel A. Bakker",
        year=2026,
        venue_or_arxiv="NeurIPS 2026 / arXiv:2605.15343",
        url="https://arxiv.org/abs/2605.15343",
        bibtex=(
            "@inproceedings{yang2026belief,\n"
            "  title={Belief Engine: Configurable and Inspectable Stance Dynamics in Multi-Agent LLM Deliberation},\n"
            "  author={Yang, Joshua C. and Flechtner, Maurice and Dailisan, Damian and Bakker, Michiel A.},\n"
            "  booktitle={Advances in Neural Information Processing Systems (NeurIPS)},\n"
            "  year={2026},\n"
            "  eprint={2605.15343},\n"
            "  archivePrefix={arXiv},\n"
            "  url={https://arxiv.org/abs/2605.15343}\n"
            "}"
        ),
        modules=("encoders.py", "evidence.py", "vis_integrity.py"),
        primary_lenses=("integrity", "narrative"),
        primary_panels=("integrity", "C4"),
        default_dataset="samples/real_llm_debate_bitcoin.json",
        alternate_datasets=(
            "samples/real_llm_debate_des_moines.json",
            "samples/debate_kennedy_nixon_1960_full.json",
            "samples/senate_ai_oversight_hearing_2023.json",
        ),
        key_claim=(
            "Log-odds Bayesian stance updates parameterized by evidence uptake u and prior "
            "anchoring a audit agent opinion trajectories against explicit propositional polarity."
        ),
        epistemic_guard=(
            "Badge Stance Source (NLI Explicit | NLI Auto Anchors | SVD Negation-Blind) and "
            "render speakers with belief_fit_r2 < 0.25 as dashed low-R^2 ghosts so negation-blind "
            "SVD projections or noisy fits are never over-interpreted."
        ),
        replication_metrics=(
            "stance_source",
            "stance_source_badge",
            "mean_uptake_u",
            "mean_anchoring_a",
            "mean_belief_fit_r2",
            "max_belief_fit_r2",
            "low_r2_ghost_count",
            "low_r2_ghost_fraction",
            "archetype_counts",
        ),
    ),
    PaperReference(
        id="2606.00820",
        short="Hao et al.",
        title="Not All Flips Are Conformity: Decomposing Stance Convergence in Multi-Agent LLM Debate",
        authors="Xiqi Hao, Zengqing Wu, Yu-Xuan Qiu, Chuan Xiao, Ruiqi Xu, Shuyuan Zheng, and Jianbin Qin",
        year=2026,
        venue_or_arxiv="arXiv:2606.00820",
        url="https://arxiv.org/abs/2606.00820",
        bibtex=(
            "@article{hao2026flips,\n"
            "  title={Not All Flips Are Conformity: Decomposing Stance Convergence in Multi-Agent LLM Debate},\n"
            "  author={Hao, Xiqi and Wu, Zengqing and Qiu, Yu-Xuan and Xiao, Chuan and Xu, Ruiqi and Zheng, Shuyuan and Qin, Jianbin},\n"
            "  journal={arXiv preprint arXiv:2606.00820},\n"
            "  year={2026},\n"
            "  eprint={2606.00820},\n"
            "  archivePrefix={arXiv},\n"
            "  url={https://arxiv.org/abs/2606.00820}\n"
            "}"
        ),
        modules=("evidence.py", "vis_integrity.py"),
        primary_lenses=("integrity", "triad"),
        primary_panels=("integrity", "C5"),
        default_dataset="samples/real_llm_debate_bee_sting.json",
        alternate_datasets=(
            "samples/real_llm_debate_bitcoin.json",
            "samples/senate_ai_oversight_hearing_2023.json",
            "samples/fomc_monetary_policy_aug2011.json",
        ),
        key_claim=(
            "Stance flips decompose into evidence-grounded revisions, low-novelty peer adoption, "
            "isolation, and anchored holds; convergence alone is an ambiguous signal of epistemic "
            "gain because 37% of agent-question pairs flip even under isolated self-reflection."
        ),
        epistemic_guard=(
            "Label Panel B as Novel-Evidence vs Low-Novelty Convergence with an explicit 37% "
            "self-flip baseline footnote; unsupervised echo_ratio (AUROC 0.472-0.476) cannot "
            "separate beneficial correction from harmful conformity without an external verifier."
        ),
        replication_metrics=(
            "total_moves",
            "evidence_shift_count",
            "echo_assimilation_count",
            "isolation_count",
            "anchored_rounds_count",
            "echo_share",
            "mean_agent_echo_ratio",
            "self_flip_baseline_reference",
        ),
    ),
    PaperReference(
        id="2608.02827",
        short="Okawa",
        title="Emergence of Biased Consensus in Multi-Agent LLM Debates",
        authors="Maya Okawa",
        year=2026,
        venue_or_arxiv="ICML 2026 / arXiv:2608.02827 [cs.MA]",
        url="https://arxiv.org/abs/2608.02827",
        bibtex=(
            "@inproceedings{okawa2026biased,\n"
            "  title={Emergence of Biased Consensus in Multi-Agent LLM Debates},\n"
            "  author={Okawa, Maya},\n"
            "  booktitle={Proceedings of the 43rd International Conference on Machine Learning (ICML)},\n"
            "  year={2026},\n"
            "  eprint={2608.02827},\n"
            "  archivePrefix={arXiv},\n"
            "  primaryClass={cs.MA},\n"
            "  url={https://arxiv.org/abs/2608.02827}\n"
            "}"
        ),
        modules=("evidence.py", "vis_spectrum.py", "geometry.py"),
        primary_lenses=("spectrum", "geometry", "integrity", "dynamics"),
        primary_panels=("spectrum", "geometry", "integrity"),
        default_dataset="samples/llm_safety_consensus.json",
        alternate_datasets=(
            "samples/real_llm_debate_bitcoin.json",
            "samples/real_llm_debate_des_moines.json",
            "samples/fomc_monetary_policy_aug2011.json",
        ),
        key_claim=(
            "Homogeneous low-noise LLM swarms undergo conformity-driven phase transitions into "
            "collective bias, whereas agent heterogeneity rounds off premature collapse."
        ),
        epistemic_guard=(
            "Enforce a 2D Convergence Guard combining contraction speed |lambda_2| with channel "
            "utilization K*/N and novelty risk so fast homogeneous lock-in is flagged as "
            "Homogeneous Lock-In Risk rather than Grounded Convergence."
        ),
        replication_metrics=(
            "lambda_2",
            "terminal_k_star",
            "k_star_utilization_ratio",
            "false_consensus_risk",
            "convergence_guard_regime",
            "polytope_topology_label",
            "shear_score",
            "bifurcation_warning_count",
        ),
    ),
    PaperReference(
        id="2602.12583",
        short="He et al.",
        title="Opinion Dynamics and Mutual Influence with LLM Agents through Dialog Simulation",
        authors="Yulong He, Dutao Zhang, Sergey Kovalchuk, Pengyi Li, and Artem Sedakov",
        year=2026,
        venue_or_arxiv="arXiv:2602.12583",
        url="https://arxiv.org/abs/2602.12583",
        bibtex=(
            "@article{he2026opinion,\n"
            "  title={Opinion Dynamics and Mutual Influence with LLM Agents through Dialog Simulation},\n"
            "  author={He, Yulong and Zhang, Dutao and Kovalchuk, Sergey and Li, Pengyi and Sedakov, Artem},\n"
            "  journal={arXiv preprint arXiv:2602.12583},\n"
            "  year={2026},\n"
            "  eprint={2602.12583},\n"
            "  archivePrefix={arXiv},\n"
            "  url={https://arxiv.org/abs/2602.12583}\n"
            "}"
        ),
        modules=("geometry.py", "vis_leverage.py", "evidence.py"),
        primary_lenses=("geometry", "paths", "leverage", "dynamics"),
        primary_panels=("geometry", "paths", "leverage", "dynamics"),
        default_dataset="samples/debate_kennedy_nixon_1960_full.json",
        alternate_datasets=(
            "samples/debate_bush_clinton_perot_1992.json",
            "samples/debate_darrow_bryan_scopes_1925.json",
            "samples/debate_baldwin_buckley_1965.json",
        ),
        key_claim=(
            "Simulates DeGroot mutual-influence and Friedkin-Johnsen scalar LLM opinion dynamics "
            "in multi-round dialog via a self-trust index. Contains zero Grassmannian math, "
            "Path-Length Anchor, Agenda Reframer, or 5-state Topological Phase Machine (all KLens originals)."
        ),
        epistemic_guard=(
            "Scope 2602.12583 strictly to DeGroot / Friedkin-Johnsen scalar LLM dialog "
            "simulation; credit Grassmannian principal-angle Agenda Reframer, Path-Length Anchor, "
            "directed lead-lag L_ij, and the 5-state Topological Phase Machine to KLens "
            "(noting reframer_score is Tier-2 sensitive to 2D subspace swaps)."
        ),
        replication_metrics=(
            "terminal_topological_state",
            "topological_phase_sequence",
            "pivot_rounds",
            "pivot_count",
            "max_frame_rotation_deg",
            "max_trajectory_curvature_deg",
            "reframer_detected",
            "centroid_path_length",
            "top_lead_lag_edge",
        ),
    ),
    PaperReference(
        id="2410.19685",
        short="Aranda et al. (2024)",
        title="The Sound of Silence in Social Networks",
        authors="Jesús Aranda, Juan Francisco Díaz, David Gaona, and Frank Valencia",
        year=2024,
        venue_or_arxiv="arXiv:2410.19685",
        url="https://arxiv.org/abs/2410.19685",
        bibtex=(
            "@article{aranda2024silence,\n"
            "  title={The Sound of Silence in Social Networks},\n"
            "  author={Aranda, Jes{\\'u}s and D{\\'i}az, Juan Francisco and Gaona, David and Valencia, Frank},\n"
            "  journal={arXiv preprint arXiv:2410.19685},\n"
            "  year={2024},\n"
            "  eprint={2410.19685},\n"
            "  archivePrefix={arXiv},\n"
            "  url={https://arxiv.org/abs/2410.19685}\n"
            "}"
        ),
        modules=("state.py", "calibration/placebos.py"),
        primary_lenses=("dynamics", "geometry", "footprints"),
        primary_panels=("dynamics", "C4", "C1"),
        default_dataset="samples/senate_ai_oversight_hearing_2023.json",
        alternate_datasets=(
            "samples/fomc_emergency_covid_mar2020.json",
            "samples/scotus_trump_v_us_2024.json",
            "samples/puc_infrastructure_hearing.json",
        ),
        key_claim=(
            "Explicit SOM-/SOM+ silence modeling distinguishes absent speakers from silent "
            "carry-forward listeners; KLens enforces SilencePolicy.GATED with read-only Z_cf "
            "to prevent ego-motion contamination across silent gaps."
        ),
        epistemic_guard=(
            "Separate spoken_mask (solid core) from silent carry-forward present_mask (hollow "
            "dotted SOM+ rim), keep Z_cf strictly read-only, and anchor ego-motion velocity "
            "exclusively to observed speech turns."
        ),
        replication_metrics=(
            "silence_policy",
            "z_cf_readonly",
            "mask_subset_invariant_holds",
            "spoken_fraction_mean",
            "silent_carry_forward_fraction",
            "singleton_speaker_fraction",
            "silent_carry_forward_cells",
            "active_spoken_cells",
            "gated_ego_transitions",
            "legacy_cf_ego_transitions",
        ),
    ),
    PaperReference(
        id="1009.2653",
        short="Acemoglu et al. (2013)",
        title="Opinion Fluctuations and Disagreement in Social Networks",
        authors="Daron Acemoglu, Giacomo Como, Fabio Fagnani, and Asuman Ozdaglar",
        year=2013,
        venue_or_arxiv="Mathematics of Operations Research 38(1):1–27 · DOI:10.1287/moor.1120.0570 · arXiv:1009.2653",
        url="https://arxiv.org/abs/1009.2653",
        bibtex=(
            "@article{acemoglu2013opinion,\n"
            "  title={Opinion Fluctuations and Disagreement in Social Networks},\n"
            "  author={Acemoglu, Daron and Como, Giacomo and Fagnani, Fabio and Ozdaglar, Asuman},\n"
            "  journal={Mathematics of Operations Research},\n"
            "  volume={38},\n"
            "  number={1},\n"
            "  pages={1--27},\n"
            "  year={2013},\n"
            "  doi={10.1287/moor.1120.0570},\n"
            "  eprint={1009.2653},\n"
            "  archivePrefix={arXiv},\n"
            "  url={https://arxiv.org/abs/1009.2653}\n"
            "}"
        ),
        modules=("geometry.py", "state.py"),
        primary_lenses=("geometry", "leverage", "integrity"),
        primary_panels=("geometry", "leverage", "integrity"),
        default_dataset="samples/city_council_policy_meeting.json",
        alternate_datasets=(
            "samples/boardroom_deadlock_polarization.jsonl",
            "samples/fda_aducanumab_adcom.json",
            "samples/scotus_bruen_oral_argument.json",
        ),
        key_claim=(
            "Stubborn agents prevent trivial consensus collapse and sustain ergodic opinion "
            "fluctuations, operationalized in KLens via Path-Length Anchor scores, Principled "
            "Holdout LOO leverage, and Belief Engine prior anchoring a."
        ),
        epistemic_guard=(
            "Enforce the strict observed-speech gate (>= ceil(0.5 * T) spoken rounds) before "
            "awarding an Anchor role so one-turn silent carry-forward ghosts never fabricate "
            "Anchor = 1.0."
        ),
        replication_metrics=(
            "anchor_detected",
            "top_anchor_speaker",
            "top_anchor_score",
            "min_spoken_rounds_gate",
            "detected_anchor_spoken_rounds",
            "anchor_gate_compliant",
            "principled_holdout_count",
            "principled_holdout_speakers",
            "max_belief_anchoring_a",
            "stubborn_archetype_count",
        ),
    ),
    PaperReference(
        id="guo2015_echo",
        short="Guo et al. (AISTATS 2015)",
        title="The Bayesian Echo Chamber: Modeling Social Influence via Linguistic Accommodation",
        authors="Fangjian Guo, Charles Blundell, Hanna Wallach, and Katherine Heller",
        year=2015,
        venue_or_arxiv="AISTATS 2015 · PMLR 38:316–324",
        url="https://proceedings.mlr.press/v38/guo15.html",
        bibtex=(
            "@inproceedings{guo2015bayesian,\n"
            "  title={The Bayesian Echo Chamber: Modeling Social Influence via Linguistic Accommodation},\n"
            "  author={Guo, Fangjian and Blundell, Charles and Wallach, Hanna and Heller, Katherine},\n"
            "  booktitle={Proceedings of the Eighteenth International Conference on Artificial Intelligence and Statistics (AISTATS)},\n"
            "  series={Proceedings of Machine Learning Research},\n"
            "  volume={38},\n"
            "  pages={316--324},\n"
            "  year={2015},\n"
            "  url={https://proceedings.mlr.press/v38/guo15.html}\n"
            "}"
        ),
        modules=("calibration/placebos.py",),
        primary_lenses=("rigor", "leverage", "narrative"),
        primary_panels=("C2", "rigor", "narrative"),
        default_dataset="samples/scotus_bruen_oral_argument.json",
        alternate_datasets=(
            "samples/scotus_trump_v_us_2024.json",
            "samples/fomc_monetary_policy_aug2011.json",
            "samples/senate_ai_oversight_hearing_2023.json",
        ),
        key_claim=(
            "Motivated testing Hawkes-style linguistic accommodation in SCOTUS and FOMC debates; "
            "KLens's placebo audit falsifies universal dense Hawkes decay via origin-round "
            "stratification and LOTO two-axis (Cohesion, Directionality) testing."
        ),
        epistemic_guard=(
            "Never plot pooled lag-echo curves without origin-round stratification (t=1..4) "
            "exposing right-censoring Simpson's Paradox, and gate causal peer-uptake claims "
            "strictly on fwd-minus-rev directionality paired with the Q7 alpha_95% upper bound."
        ),
        replication_metrics=(
            "centering_mode",
            "n_traces_evaluated",
            "regime_label",
            "cohesion_significant",
            "directionality_significant",
            "causal_language_licensed",
            "implied_alpha_95_upper_bound",
            "lag1_fwd_mean",
            "lag1_rev_mean",
            "lag1_fwd_minus_rev",
            "origin_stratified_rows",
            "origin_strata_count",
        ),
    ),
    PaperReference(
        id="1112.3670",
        short="Danescu-Niculescu-Mizil et al. (WWW 2012)",
        title="Echoes of Power: Language Effects and Power Differences in Social Interaction",
        authors="Cristian Danescu-Niculescu-Mizil, Lillian Lee, Bo Pang, and Jon Kleinberg",
        year=2012,
        venue_or_arxiv="WWW 2012 · pp. 699–708 · DOI:10.1145/2187836.2187931 · arXiv:1112.3670",
        url="https://arxiv.org/abs/1112.3670",
        bibtex=(
            "@inproceedings{danescu2012echoes,\n"
            "  title={Echoes of Power: Language Effects and Power Differences in Social Interaction},\n"
            "  author={Danescu-Niculescu-Mizil, Cristian and Lee, Lillian and Pang, Bo and Kleinberg, Jon},\n"
            "  booktitle={Proceedings of the 21st International Conference on World Wide Web (WWW)},\n"
            "  pages={699--708},\n"
            "  year={2012},\n"
            "  doi={10.1145/2187836.2187931},\n"
            "  eprint={1112.3670},\n"
            "  archivePrefix={arXiv},\n"
            "  url={https://arxiv.org/abs/1112.3670}\n"
            "}"
        ),
        modules=("calibration/placebos.py",),
        primary_lenses=("leverage", "narrative", "rigor"),
        primary_panels=("C2", "leverage", "narrative"),
        default_dataset="samples/scotus_trump_v_us_2024.json",
        alternate_datasets=(
            "samples/scotus_bruen_oral_argument.json",
            "samples/fomc_emergency_covid_mar2020.json",
            "samples/senate_ai_oversight_hearing_2023.json",
        ),
        key_claim=(
            "Institutional authority manifests asymmetrically in discourse alignment; KLens "
            "operationalizes Power Sets Agenda provenance (opening alignment with downstream room "
            "centroids) alongside asymmetric framing lead-lag transfer L_ij."
        ),
        epistemic_guard=(
            "Do not equate null lag-by-lag dense accommodation with absent institutional power: "
            "evaluate Power Sets Agenda opening provenance (analyze_agenda_provenance) jointly "
            "with directed net framing lead-lag."
        ),
        replication_metrics=(
            "top_agenda_setter",
            "top_agenda_alignment",
            "opening_speaker_mean_alignment",
            "later_entry_mean_alignment",
            "agenda_opener_advantage",
            "top_framing_leader",
            "max_net_framing_lead",
            "lead_lag_raw_max",
            "top_transfer_edge_count",
        ),
    ),
)

FOUNDATIONAL_LINEAGES: Tuple[LineageReference, ...] = (
    LineageReference(
        id="koopman_edmd_rff",
        title="Koopman Operator & EDMD/RFF",
        citations=(
            "Koopman (1931), PNAS 17(5):315–318",
            "Mezić (2005), Nonlinear Dynamics 41:309–325",
            "Rowley, Mezić, Bagheri, Schlatter & Henningson (2009), J. Fluid Mech. 641:115–127",
            "Schmid (2010), J. Fluid Mech. 656:5–28",
            "Rahimi & Recht (2007), NeurIPS 20",
            "Williams, Kevrekidis & Rowley (2015), J. Nonlinear Sci. 25(6):1307–1346",
            "Klus, Schuster & Muandet (2020), J. Nonlinear Sci. 30:283–315",
            "Brunton, Budišić, Kaiser & Kutz (2022), SIAM Review 64(2):229–340",
        ),
        summary=(
            "Linear operator lifting of nonlinear deliberation trajectories via Random Fourier "
            "Feature EDMD and modal spectral decomposition."
        ),
        modules=("spectral.py", "vis_spectrum.py", "vis_basins.py"),
        primary_lenses=("spectrum", "basins", "rigor", "conformal"),
    ),
    LineageReference(
        id="sociophysics_minority_conversion",
        title="Sociophysics & Minority Conversion",
        citations=(
            "DeGroot (1974), JASA 69(345):118–121",
            "Moscovici (1980), Adv. Exp. Soc. Psychol. 13:209–239",
            "Friedkin & Johnsen (1990), J. Math. Sociol. 15(3–4):193–206",
            "Hegselmann & Krause (2002), JASSS 5(3)",
            "Galam (2008), Int. J. Mod. Phys. C 19(3):409–440",
        ),
        summary=(
            "Iterative consensus averaging, prior anchoring, bounded-confidence factionalization, "
            "and persistent minority conversion dynamics."
        ),
        modules=("evidence.py", "geometry.py", "spectral.py"),
        primary_lenses=("integrity", "geometry", "leverage", "triad"),
    ),
    LineageReference(
        id="representational_congruence",
        title="Representational Congruence",
        citations=(
            "Mantel (1967), Cancer Research 27(2):209–220",
            "Kriegeskorte, Mur & Bandettini (2008), Front. Syst. Neurosci. 2:4",
            "Kornblith, Norouzi, Lee & Hinton (2019), ICML 2019 (PMLR 97:3519–3529)",
        ),
        summary=(
            "Mask-immune T×T representational dissimilarity matrix (RDM) Mantel invariance across "
            "encoders and languages."
        ),
        modules=("calibration/congruence.py", "calibration/descriptors.py"),
        primary_lenses=("rigor", "geometry"),
    ),
    LineageReference(
        id="generalized_fisheye_views",
        title="Generalized Fisheye Views",
        citations=(
            "Furnas (1986), CHI '86:16–23 (DOI:10.1145/22339.22342)",
        ),
        summary=(
            "Degree-of-Interest (DOI = API − D) focal distortion for navigating multi-scale "
            "deliberation timelines and speaker casts."
        ),
        modules=("bundle.py", "ui_assets/core/doi.js"),
        primary_lenses=("dynamics", "paths", "flow", "narrative"),
    ),
)

KLENS_ORIGINAL_CONTRIBUTIONS: Tuple[str, ...] = (
    "Phantom-Center Multi-Cluster Residual Resolution & Full Geometric Disagreement Spectrum (0-deg Aligned / 90-deg Substantive Orthogonal vs. Procedural Chair / 180-deg Antipodal Contrarian / Radial Outlier)",
    "15-Primitive Actor-to-Actor & Trajectory Geometric Taxonomy (radial_velocity, anchor_score, orbiter_score, spiral_score, pendulum_score, satellite_score, bridge_score, wedge_score, reframer_score, shadow_score, vortex_score, goalpost_score, procedural_score, Polytope, Shear, Limit Cycle) + 5-State Topological Phase Machine",
    "Within-Trace Round-Shuffled Null Adaptive Calibration (--threshold-mode adaptive) & 3-Way Applicability Conservation (computed_active / computed_zero / hatched n/a)",
    "11-Point Mask-Immune Congruence Contract (RANDOM_NULL floor), LOTO Global Cone-Centering + Q7 MDE Two-Axis (Cohesion, Directionality) Phase Plane",
    "Per-Trace RMS Hybrid NLI Scaling (r=0.266) & Strictly Causal <1ms Streaming Core (ProcrustesOnlineProjector, AdaptiveMacroBeatScheduler, AdditivePotentialField) + 4-Track Book Diarizer",
)

PAPERS_BY_ID: Dict[str, PaperReference] = {p.id: p for p in PRIMARY_PAPERS}
LINEAGES_BY_ID: Dict[str, LineageReference] = {lin.id: lin for lin in FOUNDATIONAL_LINEAGES}


def _normalize_paper_id(paper_id: str) -> str:
    cleaned = str(paper_id).strip()
    low = cleaned.lower()
    if low.startswith("arxiv:"):
        cleaned = cleaned[6:].strip()
    return cleaned


def get_paper(paper_id: str) -> PaperReference:
    key = _normalize_paper_id(paper_id)
    if key in PAPERS_BY_ID:
        return PAPERS_BY_ID[key]
    for candidate_id, paper in PAPERS_BY_ID.items():
        if candidate_id.lower() == key.lower():
            return paper
    known = ", ".join(p.id for p in PRIMARY_PAPERS)
    raise KeyError(f"Unknown KLens paper_id {paper_id!r}. Valid IDs: {known}")


def get_lineage(lineage_id: str) -> LineageReference:
    key = str(lineage_id).strip()
    if key in LINEAGES_BY_ID:
        return LINEAGES_BY_ID[key]
    known = ", ".join(lin.id for lin in FOUNDATIONAL_LINEAGES)
    raise KeyError(f"Unknown KLens lineage_id {lineage_id!r}. Valid IDs: {known}")


def _module_matches(paper: PaperReference, module: str) -> bool:
    needle = str(module).strip().lower()
    for mod in paper.modules:
        low = mod.lower()
        if low == needle or low.endswith("/" + needle) or low.removesuffix(".py") == needle:
            return True
    return False


def list_papers(
    module: Optional[str] = None,
    lens: Optional[str] = None,
) -> Tuple[PaperReference, ...]:
    results: List[PaperReference] = []
    lens_norm = str(lens).strip().lower() if lens is not None else None
    for paper in PRIMARY_PAPERS:
        if module is not None and not _module_matches(paper, module):
            continue
        if lens_norm is not None and lens_norm not in {l.lower() for l in paper.primary_lenses}:
            continue
        results.append(paper)
    return tuple(results)


def format_references_markdown() -> str:
    lines: List[str] = [
        "# KLens Authoritative References & Foundational Lineages",
        "",
        f"## Primary Papers ({len(PRIMARY_PAPERS)})",
        "",
    ]
    for idx, paper in enumerate(PRIMARY_PAPERS, start=1):
        lines.extend(
            [
                f"### {idx}. `{paper.id}` — {paper.title}",
                f"- **Citation:** {paper.authors} ({paper.year}) · [{paper.venue_or_arxiv}]({paper.url})",
                f"- **Modules:** {', '.join(f'`{m}`' for m in paper.modules)}",
                f"- **Lenses / Panels:** {', '.join(f'`{l}`' for l in paper.primary_lenses)} · Panels: {', '.join(f'`{p}`' for p in paper.primary_panels)}",
                f"- **Default Dataset:** `{paper.default_dataset}`",
                f"- **Key Claim:** {paper.key_claim}",
                f"- **Epistemic Guard:** {paper.epistemic_guard}",
                "",
            ]
        )

    lines.extend([f"## Foundational Lineages ({len(FOUNDATIONAL_LINEAGES)})", ""])
    for idx, lineage in enumerate(FOUNDATIONAL_LINEAGES, start=1):
        lines.extend(
            [
                f"### {idx}. `{lineage.id}` — {lineage.title}",
                f"- **Citations:** {'; '.join(lineage.citations)}",
                f"- **Summary:** {lineage.summary}",
                f"- **Modules:** {', '.join(f'`{m}`' for m in lineage.modules)}",
                "",
            ]
        )

    lines.extend(["## KLens Original Scientific & Systems Contributions", ""])
    for contrib in KLENS_ORIGINAL_CONTRIBUTIONS:
        lines.append(f"- {contrib}")
    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def format_references_table() -> str:
    lines: List[str] = [
        "| # | Paper ID | Authors | Year | Venue / arXiv | Primary Lenses | Default Dataset |",
        "| ---: | :--- | :--- | :---: | :--- | :--- | :--- |",
    ]
    for idx, paper in enumerate(PRIMARY_PAPERS, start=1):
        lenses_str = ", ".join(paper.primary_lenses)
        lines.append(
            f"| {idx} | `{paper.id}` | {paper.short} | {paper.year} | "
            f"{paper.venue_or_arxiv} | {lenses_str} | `{paper.default_dataset}` |"
        )
    lines.extend(
        [
            "",
            "| # | Lineage ID | Foundational Lineage | Key Citations | Modules |",
            "| ---: | :--- | :--- | :--- | :--- |",
        ]
    )
    for idx, lineage in enumerate(FOUNDATIONAL_LINEAGES, start=1):
        cites = "; ".join(lineage.citations)
        mods = ", ".join(lineage.modules)
        lines.append(f"| {idx} | `{lineage.id}` | {lineage.title} | {cites} | {mods} |")
    return "\n".join(lines) + "\n"


def export_bibtex(paper_ids: Optional[Sequence[str]] = None) -> str:
    selected = PRIMARY_PAPERS if paper_ids is None else tuple(get_paper(pid) for pid in paper_ids)
    return "\n\n".join(paper.bibtex.strip() for paper in selected) + "\n"
