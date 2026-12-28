from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class AlertLevel(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


@dataclass(frozen=True)
class Alert:
    level: AlertLevel
    code: str
    message: str
    round_id: int
    metric_value: Optional[float] = None


@dataclass
class AlertConfig:
    t_cert_limit: Optional[int] = 50
    lambda_2_warning_limit: float = 0.95
    lambda_2_critical_limit: float = 0.99
    rogue_persistence_rounds: int = 3
    orthogonal_persistence_rounds: int = 3
    require_statistical_significance: bool = False
    conformal_deadline_limit: Optional[int] = None
    alert_on_conformal_breach: bool = True
    spurious_kappa_threshold: float = 500.0
    spurious_lambda_2_threshold: float = 0.98
    false_consensus_threshold: float = 0.65
    alert_on_helmholtz_caution: bool = True
    helmholtz_decoupling_corr_limit: float = 0.25
    helmholtz_rotational_warning: float = 0.08
    helmholtz_well_shift_warning: float = 0.48
    alert_on_adaptive_regime: bool = True
    adaptive_alpha: float = 0.15
    adaptive_domain_prior: str = "matched"
    enabled: bool = True

    def __post_init__(self):
        if self.orthogonal_persistence_rounds != 3 and self.rogue_persistence_rounds == 3:
            self.rogue_persistence_rounds = self.orthogonal_persistence_rounds
        elif self.rogue_persistence_rounds != 3 and self.orthogonal_persistence_rounds == 3:
            self.orthogonal_persistence_rounds = self.rogue_persistence_rounds


@dataclass
class ConformalConfig:
    enabled: bool = True
    delta: float = 0.10
    epsilon: float = 0.05
    burn_in: int = 1
    num_rff: int = 100
    dictionary_sweep: tuple[int, ...] = (10, 25, 50, 100, 150, 200)


@dataclass
class HierarchicalConfig:
    enabled: bool = False
    max_factions: int = 8
    solver: str = "auto"
    seed: int = 42


@dataclass(frozen=True)
class TranscriptTurn:
    round_id: int
    speaker: str
    text: str
    timestamp: Optional[float] = None


@dataclass(frozen=True)
class FactionStance:
    id: int
    members: List[str]
    topic: str
    keywords: List[str]
    representative_statement: str
    position_summary: str
    consensus_weight: float = 0.0
    dynamical_role: str = "Synthesizing Compromiser"
    contributed_terms: List[str] = field(default_factory=list)
    orthogonality_sin_theta: float = 0.0


@dataclass(frozen=True)
class DeliberationTopicSynthesis:
    center_of_disagreement: str
    center_of_disagreement_statement: str
    centroid_concept: str
    centroid_statement: str
    disagreement_poles: tuple[str, str]
    disagreement_keywords: List[str]
    factions: List[FactionStance]
    rogue_stance: Optional[FactionStance] = None
    orthogonal_stance: Optional[FactionStance] = None
    effective_channels_k_star: float = 1.0
    initial_k_star: float = 1.0
    total_channels_identified: int = 1

    def __post_init__(self):
        if self.orthogonal_stance and not self.rogue_stance:
            object.__setattr__(self, "rogue_stance", self.orthogonal_stance)
        elif self.rogue_stance and not self.orthogonal_stance:
            object.__setattr__(self, "orthogonal_stance", self.rogue_stance)


@dataclass(frozen=True)
class Faction:
    id: int
    members: List[str]
    topic: str = ""
    representative_statement: str = ""

    def format_summary(self) -> str:
        return f"F{self.id}:({','.join(self.members)})"


@dataclass
class SpectralMetrics:
    round_id: int
    active_agents_count: int
    lambda_2_magnitude: float
    certified_deadline_rounds: int
    rogue_agent_detected: str = ""
    faction_count: int = 0
    factions_summary: str = ""
    centroid_top_keywords: str = ""
    factions: List[Faction] = field(default_factory=list)
    centroid_keywords_list: List[str] = field(default_factory=list)
    is_converging: bool = True
    is_hierarchical: bool = False
    predicted_next_rogue: Optional[str] = None
    predicted_contraction_ratio: Optional[float] = None
    topic_synthesis: Optional[DeliberationTopicSynthesis] = None
    center_of_disagreement: str = ""
    centroid_concept: str = ""
    centroid_statement: str = ""
    orthogonal_agent_detected: str = ""
    predicted_next_orthogonal: Optional[str] = None
    topological_state: str = "Convergence"
    agent_cluster_assignments: dict[str, int] = field(default_factory=dict)
    agent_local_residuals: dict[str, float] = field(default_factory=dict)
    agent_migrations: List[str] = field(default_factory=list)
    effective_channels_k_star: float = 1.0
    orthogonal_z_score: float = 0.0
    is_statistically_orthogonal: bool = False
    koopman_walk_forward_error: Optional[float] = None
    koopman_fit_confidence: float = 0.0
    agent_mode_loadings: dict[str, float] = field(default_factory=dict)
    agent_triad_roles: dict[str, str] = field(default_factory=dict)
    contrarian_agent_detected: Optional[str] = None
    conformal_prefactor_q: Optional[float] = None
    conformal_prefactor_q_exact: Optional[float] = None
    conformal_deadline_rounds: Optional[int] = None
    conformal_calibration_mode: str = ""
    conformal_n_calibration: int = 0
    eigenvector_condition_number: Optional[float] = None
    spurious_mode_warning: bool = False
    false_consensus_risk: Optional[float] = None
    evidence_collapse_round: Optional[int] = None
    integrity_verdict: str = ""
    decision_robustness_margin: Optional[float] = None
    geometric_roles: dict[str, str] = field(default_factory=dict)
    layer2_tags: dict[str, List[str]] = field(default_factory=dict)
    polytope_topology: str = ""
    vortex_circulation_index: float = 0.0
    max_frame_rotation_deg: float = 0.0
    procedural_facilitators: List[str] = field(default_factory=list)
    reframer_detected: Optional[str] = None
    convex_bridge_detected: Optional[str] = None
    anchor_detected: Optional[str] = None
    satellite_detected: Optional[str] = None
    shear_detected: bool = False
    limit_cycle_detected: bool = False
    limit_cycle_period: Optional[float] = None
    occupation_koopman_corr: Optional[float] = None
    helmholtz_well_shift: Optional[float] = None
    helmholtz_rotational_fraction: Optional[float] = None
    helmholtz_curl_div_ratio: Optional[float] = None
    helmholtz_regime: str = ""
    helmholtz_caution_flags: List[dict] = field(default_factory=list)
    adaptive_regime: str = ""
    adaptive_severity: str = "none"
    adaptive_conformal_p: Optional[float] = None
    adaptive_mode1_score: Optional[float] = None
    adaptive_mode2_score: Optional[float] = None
    adaptive_echo_score: Optional[float] = None
    adaptive_reason: str = ""
    adaptive_action: str = ""

    def __post_init__(self):
        if self.orthogonal_agent_detected and not self.rogue_agent_detected:
            self.rogue_agent_detected = self.orthogonal_agent_detected
        elif self.rogue_agent_detected and not self.orthogonal_agent_detected:
            self.orthogonal_agent_detected = self.rogue_agent_detected
        if self.predicted_next_orthogonal and not self.predicted_next_rogue:
            self.predicted_next_rogue = self.predicted_next_orthogonal
        elif self.predicted_next_rogue and not self.predicted_next_orthogonal:
            self.predicted_next_orthogonal = self.predicted_next_rogue

    def to_csv_row(self, include_conformal: bool = False) -> List[object]:
        row: List[object] = [
            self.round_id,
            self.active_agents_count,
            round(self.lambda_2_magnitude, 4),
            self.certified_deadline_rounds,
            self.orthogonal_agent_detected or self.rogue_agent_detected,
            self.faction_count,
            self.factions_summary,
            self.centroid_top_keywords,
            round(self.effective_channels_k_star, 4),
        ]
        if include_conformal:
            q_val = round(self.conformal_prefactor_q, 4) if self.conformal_prefactor_q is not None else ""
            t_ck = self.conformal_deadline_rounds if self.conformal_deadline_rounds is not None else ""
            kw_val = (
                round(self.eigenvector_condition_number, 4)
                if self.eigenvector_condition_number is not None
                else ""
            )
            row.extend([
                q_val,
                t_ck,
                self.conformal_calibration_mode,
                kw_val,
                self.spurious_mode_warning,
            ])
        return row

    def __getitem__(self, item: int) -> object:
        return self.to_csv_row()[item]

    def __len__(self) -> int:
        return len(self.to_csv_row())

    def __iter__(self):
        return iter(self.to_csv_row())
