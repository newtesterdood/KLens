from __future__ import annotations

import json
import os
from typing import Callable, Dict, List, Optional, Sequence
import numpy as np

from klens.adaptive_detector import (
    AdaptiveDetectorConfig,
    AdaptiveRegimeDetector,
    AdaptiveRoundVerdict,
    snapshot_from_helmholtz,
)
from klens.alerts import AlertMonitor
from klens.encoders import TextEncoder, TfidfTextEncoder
from klens.evidence import analyze_deliberation_integrity
from klens.exporter import CSVLogExporter
from klens.geometry import analyze_geometric_relationships
from klens.helmholtz import HelmholtzCautionThresholds, compute_2d_edmd_helmholtz, project_Z_to_2d
from klens.models import (
    Alert,
    AlertConfig,
    ConformalConfig,
    HierarchicalConfig,
    SpectralMetrics,
    TranscriptTurn,
)
from klens.spectral import (
    apply_silent_speaker_carry_forward,
    classify_geometric_triad,
    classify_topological_state,
    cluster_factions,
    coarse_grain_faction_centroids,
    compute_conformal_koopman_certificate,
    compute_effective_channels_k_star,
    compute_koopman_metrics,
    compute_multi_cluster_residuals,
    compute_orthogonal_significance,
    compute_subdominant_mode_loadings,
    detect_cluster_migrations,
    detect_orthogonal_agent,
    detect_orthogonal_from_states,
    detect_rogue_agent,
    detect_rogue_from_states,
    extract_centroid_keywords,
    predict_agent_trajectories,
    validate_koopman_walk_forward,
)
from klens.semantic import synthesize_deliberation_topics
from klens.state import ExogenousShock, InteractionState, SilencePolicy


def load_calibration_traces_from_dir(
    calibration_dir: str,
    encoder: Optional[TextEncoder] = None,
    max_features: int = 30,
    exclude_path: Optional[str] = None,
) -> List[np.ndarray]:
    if not os.path.isdir(calibration_dir):
        raise FileNotFoundError(f"Calibration directory not found: {calibration_dir}")

    excluded_abs = os.path.abspath(exclude_path) if exclude_path else None
    traces: List[np.ndarray] = []
    for name in sorted(os.listdir(calibration_dir)):
        if not (name.endswith(".json") or name.endswith(".jsonl")):
            continue
        full_path = os.path.abspath(os.path.join(calibration_dir, name))
        if excluded_abs and full_path == excluded_abs:
            continue

        turns: List[dict] = []
        try:
            if name.endswith(".jsonl"):
                with open(full_path, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            turns.append(json.loads(line))
            else:
                with open(full_path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                    turns = raw if isinstance(raw, list) else raw.get("turns", [])
        except (OSError, ValueError, TypeError):
            continue

        rounds = sorted({int(t.get("round", t.get("round_id", 1))) for t in turns if isinstance(t, dict)})
        speakers = sorted({str(t.get("speaker", "Unknown")) for t in turns if isinstance(t, dict)})
        if len(rounds) < 2 or len(speakers) < 2:
            continue

        text_grid: Dict[tuple[int, str], str] = {(r, s): "" for r in rounds for s in speakers}
        for t in turns:
            if not isinstance(t, dict):
                continue
            r_id = int(t.get("round", t.get("round_id", 1)))
            spk = str(t.get("speaker", "Unknown"))
            text_grid[(r_id, spk)] += " " + str(t.get("text", ""))

        spoken_mask = np.array(
            [[bool(text_grid[(r, s)].strip()) for s in speakers] for r in rounds],
            dtype=bool,
        )
        enc = encoder if encoder is not None else TfidfTextEncoder(max_features=max_features)
        Z_raw, _ = enc.encode_grid(text_grid, rounds, speakers)
        Z_cf, _ = apply_silent_speaker_carry_forward(Z_raw, spoken_mask=spoken_mask)
        traces.append(Z_cf)

    return traces


class LiveTranscriptStreamProcessor:
    def __init__(
        self,
        csv_log_path: str = "spectral_debate_log.csv",
        max_features: int = 30,
        alert_config: Optional[AlertConfig] = None,
        hierarchical_config: Optional[HierarchicalConfig] = None,
        conformal_config: Optional[ConformalConfig] = None,
        calibration_traces: Optional[Sequence[np.ndarray]] = None,
        calibration_stance_matrices: Optional[Sequence[Optional[np.ndarray]]] = None,
        include_conformal_csv: bool = False,
        encoder: Optional[TextEncoder] = None,
        sliding_window_rounds: Optional[int] = None,
        auto_init_csv: bool = True,
        threshold_mode: str = "adaptive",
        adaptive_config: Optional[AdaptiveDetectorConfig] = None,
        domain_hint: Optional[str] = None,
    ):
        if threshold_mode not in {"adaptive", "fixed"}:
            raise ValueError(f"threshold_mode must be 'adaptive' or 'fixed', got {threshold_mode!r}")
        self.csv_log_path = csv_log_path
        self.max_features = max_features
        self.sliding_window_rounds = sliding_window_rounds
        self.threshold_mode = threshold_mode
        self.transcript_buffer: List[TranscriptTurn] = []
        self.encoder: TextEncoder = encoder or TfidfTextEncoder(max_features=max_features)
        self.alert_monitor = AlertMonitor(config=alert_config)
        acfg_init = self.alert_monitor.config
        self.adaptive_detector = AdaptiveRegimeDetector(
            config=adaptive_config
            or AdaptiveDetectorConfig(
                alpha=acfg_init.adaptive_alpha,
                domain_prior=acfg_init.adaptive_domain_prior,
            ),
            domain_hint=domain_hint,
        )
        self.latest_adaptive_verdict: Optional[AdaptiveRoundVerdict] = None
        self.hierarchical_config = hierarchical_config or HierarchicalConfig()
        self.conformal_config = conformal_config or ConformalConfig()
        self.calibration_traces: Optional[List[np.ndarray]] = (
            [np.asarray(t, dtype=float) for t in calibration_traces]
            if calibration_traces is not None
            else None
        )
        self.calibration_stance_matrices: Optional[List[Optional[np.ndarray]]] = (
            [np.asarray(s, dtype=float) if s is not None else None for s in calibration_stance_matrices]
            if calibration_stance_matrices is not None
            else None
        )
        self.exporter = CSVLogExporter(file_path=csv_log_path, include_conformal=include_conformal_csv)
        self.round_callbacks: List[Callable[[SpectralMetrics], None]] = []
        self.alert_callbacks: List[Callable[[Alert], None]] = []

        self.latest_Z: Optional[np.ndarray] = None
        self.latest_raw_Z: Optional[np.ndarray] = None
        self.latest_state: Optional[InteractionState] = None
        self.latest_stance_matrix: Optional[np.ndarray] = None
        self.latest_spoken_mask: Optional[np.ndarray] = None
        self.latest_appeared_mask: Optional[np.ndarray] = None
        self.latest_rounds: List[int] = []
        self.latest_speakers: List[str] = []
        self.latest_feature_names: List[str] = []
        self.latest_metrics: Optional[SpectralMetrics] = None
        self.latest_conformal_certificate: Optional[dict[str, object]] = None
        self.latest_integrity_audit: Optional[dict[str, object]] = None
        self.latest_geometry_audit: Optional[dict[str, object]] = None

        if auto_init_csv:
            self.init_csv_log()

    def init_csv_log(self) -> None:
        self.exporter.init_file()

    def add_round_callback(self, cb: Callable[[SpectralMetrics], None]) -> None:
        self.round_callbacks.append(cb)

    def add_alert_callback(self, cb: Callable[[Alert], None]) -> None:
        self.alert_callbacks.append(cb)

    def ingest_turn(
        self,
        round_id: int,
        speaker: str,
        text: str,
        timestamp: Optional[float] = None,
    ) -> None:
        self.transcript_buffer.append(
            TranscriptTurn(
                round_id=round_id,
                speaker=speaker,
                text=text,
                timestamp=timestamp,
            )
        )

    def process_round_event(self, current_round: int) -> Optional[SpectralMetrics]:
        if self.sliding_window_rounds and self.sliding_window_rounds > 0:
            min_round = max(1, current_round - self.sliding_window_rounds + 1)
            records = [
                r for r in self.transcript_buffer
                if min_round <= r.round_id <= current_round
            ]
        else:
            records = [r for r in self.transcript_buffer if r.round_id <= current_round]

        if not records:
            return None

        rounds = sorted(list(set(r.round_id for r in records)))
        speakers = sorted(list(set(r.speaker for r in records)))
        T, N = len(rounds), len(speakers)
        if T < 2 or N < 2:
            return None

        text_grid: Dict[tuple[int, str], str] = {(r, s): "" for r in rounds for s in speakers}
        for r in records:
            text_grid[(r.round_id, r.speaker)] += " " + r.text

        spoken_mask = np.array(
            [[bool(text_grid[(r, s)].strip()) for s in speakers] for r in rounds],
            dtype=bool,
        )
        Z_raw, feature_names = self.encoder.encode_grid(text_grid, rounds, speakers)
        raw_stance_enc = getattr(self.encoder, "latest_stance_matrix", None)
        raw_conf_enc = getattr(self.encoder, "latest_stance_confidence", None)
        interaction_state = InteractionState.from_raw(
            Z_raw,
            spoken_mask=spoken_mask,
            rounds=rounds,
            speakers=speakers,
            feature_names=feature_names,
            silence_policy=SilencePolicy.GATED,
            stance_matrix=(
                np.asarray(raw_stance_enc, dtype=float)
                if raw_stance_enc is not None and np.asarray(raw_stance_enc).shape == (T, N)
                else None
            ),
            stance_confidence=(
                np.asarray(raw_conf_enc, dtype=float)
                if raw_conf_enc is not None and np.asarray(raw_conf_enc).shape == (T, N)
                else None
            ),
            encoder_metadata={
                "encoder_class": type(self.encoder).__name__,
                "backbone": getattr(self.encoder, "backbone_name", getattr(getattr(self.encoder, "dense_encoder", None), "backbone_name", None)),
                "precision": getattr(self.encoder, "precision", getattr(getattr(self.encoder, "dense_encoder", None), "precision", None)),
            },
        )
        Z = interaction_state.Z_cf
        appeared_mask = interaction_state.present_mask
        d = len(feature_names)

        local_residuals, cluster_assignments, _ = compute_multi_cluster_residuals(
            Z=Z,
            seed=self.hierarchical_config.seed,
            active_mask=appeared_mask,
        )
        migrations = detect_cluster_migrations(cluster_assignments, speakers)
        agent_cluster_map = {speakers[i]: int(cluster_assignments[-1, i]) for i in range(N)}
        agent_residual_map = {speakers[i]: float(local_residuals[-1, i]) for i in range(N)}

        is_hierarchical = False
        if self.hierarchical_config.enabled and N > self.hierarchical_config.max_factions:
            Z_macro, factions = coarse_grain_faction_centroids(
                Z=Z,
                speakers=speakers,
                max_factions=self.hierarchical_config.max_factions,
                seed=self.hierarchical_config.seed,
            )
            l2_mag, t_cert, _, Z_mean = compute_koopman_metrics(
                Z_macro,
                solver=self.hierarchical_config.solver,
                seed=self.hierarchical_config.seed,
            )
            orthogonal_speaker, orthogonal_idx, ortho_z, is_stat_ortho = compute_orthogonal_significance(
                Z, speakers, seed=self.hierarchical_config.seed, active_mask=appeared_mask
            )
            wf_err, wf_conf = validate_koopman_walk_forward(
                Z_macro,
                seed=self.hierarchical_config.seed,
                solver=self.hierarchical_config.solver,
            )
            is_hierarchical = True
        else:
            l2_mag, t_cert, Delta, Z_mean = compute_koopman_metrics(
                Z,
                solver=self.hierarchical_config.solver,
                seed=self.hierarchical_config.seed,
                active_mask=appeared_mask,
            )

            orthogonal_speaker, orthogonal_idx, ortho_z, is_stat_ortho = compute_orthogonal_significance(
                Z, speakers, seed=self.hierarchical_config.seed, active_mask=appeared_mask
            )
            wf_err, wf_conf = validate_koopman_walk_forward(
                Z,
                seed=self.hierarchical_config.seed,
                solver=self.hierarchical_config.solver,
                active_mask=appeared_mask,
            )
            final_states = Z[-1]
            factions = cluster_factions(
                final_states=final_states,
                speakers=speakers,
                orthogonal_idx=orthogonal_idx,
                similarity_threshold=0.65,
            )

        final_centroid = Z_mean[-1]
        centroid_keywords = extract_centroid_keywords(final_centroid, feature_names, top_k=4)

        factions_str = " | ".join([f.format_summary() for f in factions])
        centroid_str = ";".join(centroid_keywords)

        pred_agent, pred_contraction, _ = predict_agent_trajectories(
            Z=Z,
            speakers=speakers,
            steps_ahead=1,
            seed=self.hierarchical_config.seed,
            solver=self.hierarchical_config.solver,
            active_mask=appeared_mask,
        )

        vectorizer = getattr(self.encoder, "vectorizer", None)
        topic_synth = synthesize_deliberation_topics(
            records=records,
            Z=Z,
            feature_names=feature_names,
            speakers=speakers,
            rounds=rounds,
            factions=factions,
            rogue_speaker=orthogonal_speaker,
            vectorizer=vectorizer,
            terminal_active_mask=spoken_mask[-1],
        )

        max_res = float(np.max(local_residuals[-1])) if len(local_residuals[-1]) > 0 else 0.0
        med_res = float(np.median(local_residuals[-1])) if len(local_residuals[-1]) > 0 else 0.0
        topo_state = classify_topological_state(
            l2_magnitude=l2_mag,
            faction_count=len(factions),
            migrations=migrations,
            max_residual=max_res,
            median_residual=med_res,
            predicted_contraction=pred_contraction,
        )

        k_star = compute_effective_channels_k_star(Z[-1])
        mode_loadings = compute_subdominant_mode_loadings(
            Z=Z,
            speakers=speakers,
            seed=self.hierarchical_config.seed,
            solver=self.hierarchical_config.solver,
            active_mask=appeared_mask,
        )
        triad_roles, contrarian_speaker = classify_geometric_triad(
            Z=Z,
            speakers=speakers,
            seed=self.hierarchical_config.seed,
            active_mask=appeared_mask,
            threshold_mode=self.threshold_mode,
        )

        conf_q: Optional[float] = None
        conf_q_exact: Optional[float] = None
        conf_t_ck: Optional[int] = None
        conf_mode = ""
        conf_n_cal = 0
        conf_kappa_w: Optional[float] = None
        conf_spurious = False
        if self.conformal_config.enabled:
            z_for_conf = Z_macro if is_hierarchical else Z
            mask_for_conf = None if is_hierarchical else appeared_mask
            cert = compute_conformal_koopman_certificate(
                Z=z_for_conf,
                calibration_traces=self.calibration_traces,
                delta=self.conformal_config.delta,
                epsilons=(self.conformal_config.epsilon,),
                burn_in=self.conformal_config.burn_in,
                num_rff=self.conformal_config.num_rff,
                seed=self.hierarchical_config.seed,
                dictionary_sweep=self.conformal_config.dictionary_sweep,
                active_mask=mask_for_conf,
                rho_override=l2_mag,
            )
            self.latest_conformal_certificate = cert
            conf_q = float(cert["q_primary_plot"])
            conf_q_exact = float(cert["q_primary_exact"])
            curves = list(cert["deadline_curves"])
            conf_t_ck = curves[0]["t_conformal_plot"] if curves else None
            conf_mode = str(cert["calibration_mode"])
            conf_n_cal = int(cert["n_calibration"])
            conf_kappa_w = float(cert["kappa_w"])
            conf_spurious = bool(cert["spurious_warning_nominal"])
        else:
            self.latest_conformal_certificate = None

        raw_stance = getattr(self.encoder, "latest_stance_matrix", None)
        stance_mat = (
            np.asarray(raw_stance, dtype=float)
            if raw_stance is not None and np.asarray(raw_stance).shape == (T, N)
            else None
        )
        raw_conf = getattr(self.encoder, "latest_stance_confidence", None)
        stance_conf = (
            np.asarray(raw_conf, dtype=float)
            if raw_conf is not None and np.asarray(raw_conf).shape == (T, N)
            else None
        )
        integrity = analyze_deliberation_integrity(
            Z=Z,
            speakers=speakers,
            rounds=rounds,
            delta=self.conformal_config.delta,
            active_mask=appeared_mask,
            stance_matrix=stance_mat,
            stance_confidence=stance_conf,
            calibration_traces=self.calibration_traces,
            calibration_stance_matrices=self.calibration_stance_matrices,
        )
        self.latest_integrity_audit = integrity
        self.latest_stance_matrix = stance_mat

        geometry_audit = analyze_geometric_relationships(
            state=interaction_state,
            records=records,
            seed=self.hierarchical_config.seed,
            threshold_mode=self.threshold_mode,
        )
        self.latest_geometry_audit = geometry_audit

        acfg = self.alert_monitor.config
        h_thresholds = HelmholtzCautionThresholds(
            decoupling_corr_limit=acfg.helmholtz_decoupling_corr_limit,
            decoupling_rot_min=acfg.helmholtz_rotational_warning,
            hijack_shift_limit=acfg.helmholtz_well_shift_warning,
        )
        proj_2d = project_Z_to_2d(Z, appeared_mask=appeared_mask) if T >= 2 and N >= 2 else None
        helmholtz_res = (
            compute_2d_edmd_helmholtz(
                proj_2d[0],
                appeared_mask=proj_2d[1],
                grid_res=16,
                num_rff=48,
                seed=self.hierarchical_config.seed,
                lambda_2=l2_mag,
                round_id=current_round,
                thresholds=h_thresholds,
                extract_streamlines=False,
            )
            if proj_2d is not None and T >= 3 and N >= 2
            else None
        )
        self.latest_helmholtz = helmholtz_res

        adaptive_verdict: Optional[AdaptiveRoundVerdict] = None
        if helmholtz_res is not None and proj_2d is not None:
            nov_list = list(integrity.get("round_novelty_rates") or [])
            nov_curr = float(nov_list[-1]) if nov_list and nov_list[-1] is not None else 0.5
            active_last = Z[-1, appeared_mask[-1]] if np.any(appeared_mask[-1]) else Z[-1]
            spread_now = (
                float(np.sqrt(np.mean(np.sum((active_last - active_last.mean(axis=0)) ** 2, axis=1))))
                if len(active_last) >= 2
                else 0.0
            )
            snap = snapshot_from_helmholtz(
                round_id=current_round,
                helmholtz=helmholtz_res,
                traj_2d=proj_2d[0],
                appeared_mask=proj_2d[1],
                lambda_2=l2_mag,
                k_star=k_star,
                fcr_causal=float(integrity["false_consensus_risk"]),
                novelty_rate=nov_curr,
                spread_d=spread_now,
            )
            adaptive_verdict = self.adaptive_detector.step(snap)
        self.latest_adaptive_verdict = adaptive_verdict

        metrics = SpectralMetrics(
            round_id=current_round,
            active_agents_count=N,
            lambda_2_magnitude=l2_mag,
            certified_deadline_rounds=t_cert,
            orthogonal_agent_detected=orthogonal_speaker,
            rogue_agent_detected=orthogonal_speaker,
            faction_count=len(factions),
            factions_summary=factions_str,
            centroid_top_keywords=centroid_str,
            factions=factions,
            centroid_keywords_list=centroid_keywords,
            is_converging=(l2_mag < 1.0),
            is_hierarchical=is_hierarchical,
            predicted_next_orthogonal=pred_agent,
            predicted_next_rogue=pred_agent,
            predicted_contraction_ratio=pred_contraction,
            topic_synthesis=topic_synth,
            center_of_disagreement=topic_synth.center_of_disagreement if topic_synth else "",
            centroid_concept=topic_synth.centroid_concept if topic_synth else "",
            centroid_statement=topic_synth.centroid_statement if topic_synth else "",
            topological_state=topo_state,
            agent_cluster_assignments=agent_cluster_map,
            agent_local_residuals=agent_residual_map,
            agent_migrations=migrations,
            effective_channels_k_star=k_star,
            orthogonal_z_score=ortho_z,
            is_statistically_orthogonal=is_stat_ortho,
            koopman_walk_forward_error=wf_err,
            koopman_fit_confidence=wf_conf,
            agent_mode_loadings=mode_loadings,
            agent_triad_roles=triad_roles,
            contrarian_agent_detected=contrarian_speaker,
            conformal_prefactor_q=conf_q,
            conformal_prefactor_q_exact=conf_q_exact,
            conformal_deadline_rounds=conf_t_ck,
            conformal_calibration_mode=conf_mode,
            conformal_n_calibration=conf_n_cal,
            eigenvector_condition_number=conf_kappa_w,
            spurious_mode_warning=conf_spurious,
            false_consensus_risk=float(integrity["false_consensus_risk"]),
            evidence_collapse_round=integrity["ecp_round"],
            integrity_verdict=str(integrity["integrity_verdict"]),
            decision_robustness_margin=float(integrity["decision_margin"]["certified_margin"]),
            geometric_roles=dict(geometry_audit["extended_roles"]),
            layer2_tags=dict(geometry_audit["layer2_tags"]),
            polytope_topology=str(geometry_audit["polytope_topology"]["label"]),
            vortex_circulation_index=float(geometry_audit["vortex_circulation_index"]),
            max_frame_rotation_deg=float(geometry_audit["max_frame_rotation_deg"]),
            procedural_facilitators=list(geometry_audit["procedural_facilitators"]),
            reframer_detected=geometry_audit["reframer_detected"],
            convex_bridge_detected=geometry_audit["convex_bridge_detected"],
            anchor_detected=geometry_audit["anchor_detected"],
            satellite_detected=geometry_audit["satellite_detected"],
            shear_detected=bool(geometry_audit["shear"]["detected"]),
            limit_cycle_detected=bool(geometry_audit["limit_cycle"]["detected"]),
            limit_cycle_period=geometry_audit["limit_cycle"]["period_rounds"],
            occupation_koopman_corr=(
                round(float(helmholtz_res.rho_occ_phi), 4) if helmholtz_res is not None else None
            ),
            helmholtz_well_shift=(
                round(float(helmholtz_res.well_shift), 4) if helmholtz_res is not None else None
            ),
            helmholtz_rotational_fraction=(
                round(float(helmholtz_res.rotational_energy_fraction), 4) if helmholtz_res is not None else None
            ),
            helmholtz_curl_div_ratio=(
                round(float(helmholtz_res.curl_to_div_ratio), 4) if helmholtz_res is not None else None
            ),
            helmholtz_regime=helmholtz_res.regime if helmholtz_res is not None else "",
            helmholtz_caution_flags=list(helmholtz_res.caution_flags) if helmholtz_res is not None else [],
            adaptive_regime=adaptive_verdict.regime if adaptive_verdict is not None else "",
            adaptive_severity=adaptive_verdict.severity if adaptive_verdict is not None else "none",
            adaptive_conformal_p=(
                adaptive_verdict.conformal_p if adaptive_verdict is not None else None
            ),
            adaptive_mode1_score=(
                adaptive_verdict.mode1_score if adaptive_verdict is not None else None
            ),
            adaptive_mode2_score=(
                adaptive_verdict.mode2_score if adaptive_verdict is not None else None
            ),
            adaptive_echo_score=(
                adaptive_verdict.echo_score if adaptive_verdict is not None else None
            ),
            adaptive_reason=adaptive_verdict.reason if adaptive_verdict is not None else "",
            adaptive_action=adaptive_verdict.action if adaptive_verdict is not None else "",
        )

        new_alerts = self.alert_monitor.evaluate(metrics)
        metrics.alerts = new_alerts

        self.latest_Z = Z
        self.latest_raw_Z = Z_raw
        self.latest_state = interaction_state
        self.latest_spoken_mask = spoken_mask
        self.latest_appeared_mask = appeared_mask
        self.latest_rounds = rounds
        self.latest_speakers = speakers
        self.latest_feature_names = feature_names
        self.latest_metrics = metrics

        self.exporter.log_metrics(metrics)

        for cb in self.round_callbacks:
            cb(metrics)

        for alert in new_alerts:
            for acb in self.alert_callbacks:
                acb(alert)

        return metrics
