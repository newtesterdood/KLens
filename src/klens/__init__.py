from __future__ import annotations

from klens.alerts import AlertMonitor
from klens.encoders import (
    HybridSemanticStanceEncoder,
    OnnxDenseTextEncoder,
    OnnxNliStanceScorer,
    TextEncoder,
    TfidfTextEncoder,
)
from klens.evidence import analyze_deliberation_integrity
from klens.exporter import CONFORMAL_COLUMNS, CSVLogExporter, DEFAULT_COLUMNS
from klens.geometry import analyze_geometric_relationships
from klens.models import (
    Alert,
    AlertConfig,
    AlertLevel,
    ConformalConfig,
    DeliberationTopicSynthesis,
    Faction,
    FactionStance,
    HierarchicalConfig,
    SpectralMetrics,
    TranscriptTurn,
)
from klens.semantic import synthesize_deliberation_topics
from klens.spectral import (
    apply_silent_speaker_carry_forward,
    classify_geometric_triad,
    cluster_factions,
    coarse_grain_faction_centroids,
    compute_conformal_decision_margin,
    compute_conformal_koopman_certificate,
    compute_conformal_quantile,
    compute_effective_channels_k_star,
    compute_koopman_metrics,
    compute_nnls_subspace_orthogonality,
    compute_orthogonal_significance,
    compute_subdominant_mode_loadings,
    detect_rogue_agent,
    detect_rogue_from_states,
    extract_centroid_keywords,
    extract_last_active_states,
    lift_state,
    predict_agent_trajectories,
    sample_rff_weights,
    validate_koopman_walk_forward,
)

from klens.stream import LiveTranscriptStreamProcessor, load_calibration_traces_from_dir
from klens.vis import (
    export_interactive_timeline_html,
    plot_from_transcript_file,
    render_concept_fields_dashboard,
    render_concept_fields_video,
    render_concept_flow_dashboard,
    render_narrative_dashboard,
    render_positional_envelopes_dashboard,
    render_positional_footprints_dashboard,
    render_positional_ribbons_dashboard,
    render_spectral_dashboard,
    render_spectral_rigor_dashboard,
    render_trajectory_paths_dashboard,
)
from klens.vis_basins import extract_koopman_basins_data, render_koopman_basins_dashboard
from klens.vis_conformal import extract_conformal_koopman_data, render_conformal_koopman_dashboard
from klens.vis_geometry import extract_geometric_relationships_data, render_geometric_relationships_dashboard
from klens.vis_integrity import extract_deliberation_integrity_data, render_deliberation_integrity_dashboard
from klens.vis_leverage import extract_spectral_leverage_data, render_spectral_leverage_dashboard
from klens.vis_spectrum import extract_multimode_spectrum_data, render_multimode_spectrum_dashboard
from klens.vis_triad import extract_triad_compass_data, render_triad_compass_dashboard

__version__ = "0.2.0"

__all__ = [
    "Alert",
    "AlertConfig",
    "AlertLevel",
    "AlertMonitor",
    "CONFORMAL_COLUMNS",
    "CSVLogExporter",
    "ConformalConfig",
    "DEFAULT_COLUMNS",
    "DeliberationTopicSynthesis",
    "Faction",
    "FactionStance",
    "HierarchicalConfig",
    "HybridSemanticStanceEncoder",
    "LiveTranscriptStreamProcessor",
    "OnnxDenseTextEncoder",
    "OnnxNliStanceScorer",
    "SpectralMetrics",
    "TextEncoder",
    "TfidfTextEncoder",
    "TranscriptTurn",
    "analyze_deliberation_integrity",
    "analyze_geometric_relationships",
    "apply_silent_speaker_carry_forward",
    "classify_geometric_triad",
    "cluster_factions",
    "coarse_grain_faction_centroids",
    "compute_conformal_decision_margin",
    "compute_conformal_koopman_certificate",
    "compute_conformal_quantile",
    "compute_effective_channels_k_star",
    "compute_koopman_metrics",
    "compute_nnls_subspace_orthogonality",
    "compute_orthogonal_significance",
    "compute_subdominant_mode_loadings",
    "detect_rogue_agent",
    "detect_rogue_from_states",
    "extract_centroid_keywords",
    "extract_conformal_koopman_data",
    "extract_deliberation_integrity_data",
    "extract_geometric_relationships_data",
    "extract_koopman_basins_data",
    "extract_last_active_states",
    "extract_multimode_spectrum_data",
    "extract_spectral_leverage_data",
    "extract_triad_compass_data",
    "export_interactive_timeline_html",
    "lift_state",
    "load_calibration_traces_from_dir",
    "plot_from_transcript_file",
    "predict_agent_trajectories",
    "sample_rff_weights",
    "render_concept_fields_dashboard",
    "render_concept_fields_video",
    "render_concept_flow_dashboard",
    "render_conformal_koopman_dashboard",
    "render_deliberation_integrity_dashboard",
    "render_geometric_relationships_dashboard",
    "render_koopman_basins_dashboard",
    "render_multimode_spectrum_dashboard",
    "render_narrative_dashboard",
    "render_positional_envelopes_dashboard",
    "render_positional_footprints_dashboard",
    "render_positional_ribbons_dashboard",
    "render_spectral_dashboard",
    "render_spectral_leverage_dashboard",
    "render_spectral_rigor_dashboard",
    "render_trajectory_paths_dashboard",
    "render_triad_compass_dashboard",
    "synthesize_deliberation_topics",
    "validate_koopman_walk_forward",
]

