from __future__ import annotations

import argparse
import json
import os
import shlex
import sys
from typing import List, Optional

from klens import __version__
from klens.alerts import AlertMonitor
from klens.bundle import build_klens_bundle, save_klens_bundle, save_z_sidecar
from klens.calibration import run_directory_calibration
from klens.encoders import (
    HybridSemanticStanceEncoder,
    OnnxDenseTextEncoder,
    TfidfTextEncoder,
    list_backbone_presets,
)
from klens.engine import (
    AnalysisRequest,
    CastFilter,
    _apply_cast_filter,
    compute_analysis_id,
    compute_source_id,
    load_turns_from_file,
    run_analysis,
)
from klens.exporter import CSVLogExporter
from klens.models import AlertConfig, ConformalConfig, HierarchicalConfig, SpectralMetrics
from klens.spectral import (
    cluster_factions,
    coarse_grain_faction_centroids,
    compute_effective_channels_k_star,
    compute_koopman_metrics,
    compute_orthogonal_significance,
    extract_centroid_keywords,
    predict_agent_trajectories,
)
from klens.stream import LiveTranscriptStreamProcessor, load_calibration_traces_from_dir
from klens.ui_bundle import export_furnas_html, has_ui_assets


def _build_encoder(
    encoder_mode: str,
    proposition: Optional[str] = None,
    backbone: str = "minilm",
    precision: str = "int8",
):
    if encoder_mode == "tfidf-300":
        return TfidfTextEncoder(max_features=300)
    if encoder_mode == "dense":
        return OnnxDenseTextEncoder(backbone=backbone, precision=precision)
    if encoder_mode == "hybrid":
        return HybridSemanticStanceEncoder(
            proposition=proposition,
            backbone=backbone,
            precision=precision,
        )
    return TfidfTextEncoder(max_features=30)

SAMPLE_DEBATE_TURNS = [
    # Round 1
    (1, "Agent_1", "We need autonomous LLM judge models with zero human auditing to minimize cost."),
    (1, "Agent_2", "Zero human auditing is unacceptable. We must have strict human verification layers."),
    (1, "Agent_3", "A hybrid tier could work: judge models for low risk, human auditing for high risk."),
    (1, "Agent_4", "Cost is the limiting factor. Specialized small language models (SLM) can handle the audit."),
    (1, "Agent_5", "I agree with Agent_3. Selective human auditing balances safety and operational cost."),
    (1, "Agent_6", "A compromise between automated judge models and SLM auditing gives optimal safety."),
    # Round 2
    (2, "Agent_1", "Autonomous judge models should decide everything. Cost reduction is paramount."),
    (2, "Agent_2", "Without auditing, safety guarantees fail. We require mandatory human review checkpoints."),
    (2, "Agent_3", "Selective auditing with judge models reduces cost while maintaining compliance."),
    (2, "Agent_4", "SLM auditing alongside judge models is viable if we enforce sample review rates."),
    (2, "Agent_5", "A hybrid compromise where SLM models filter low risk and humans review edge cases works."),
    (2, "Agent_6", "Selective SLM auditing combined with judge models achieves consensus on cost and safety."),
    # Round 3
    (3, "Agent_1", "I can accept hybrid SLM auditing if benchmark cost targets are strictly satisfied."),
    (3, "Agent_2", "I accept the hybrid compromise if selective human escalation remains for edge cases."),
    (3, "Agent_3", "Consensus: hybrid selective auditing combining judge models and SLM verification."),
    (3, "Agent_4", "Agreed on hybrid compromise: selective SLM verification with escalation."),
    (3, "Agent_5", "Agreed on hybrid compromise architecture with selective auditing."),
    (3, "Agent_6", "Full agreement reached on hybrid compromise selective SLM model architecture."),
]


def format_metrics_table_row(m: SpectralMetrics) -> str:
    status_indicator = "✓ Converging" if m.is_converging else "✗ Diverging"
    mode_str = f" [Hierarchical K={m.faction_count}]" if m.is_hierarchical else ""
    detected_agent = m.orthogonal_agent_detected or m.rogue_agent_detected
    return (
        f"Round {m.round_id:2d} | Agents: {m.active_agents_count} | "
        f"λ2: {m.lambda_2_magnitude:.4f} | T_cert: {m.certified_deadline_rounds:3d} rounds | "
        f"Orthogonal: {detected_agent:<8} | Factions: {m.faction_count} | K*: {m.effective_channels_k_star:.2f} | [{status_indicator}]{mode_str}"
    )


def format_semantic_synthesis_summary(m: SpectralMetrics) -> str:
    synth = m.topic_synthesis
    if not synth:
        return ""
    wf_str = (
        f"err={m.koopman_walk_forward_error:.3f}, conf={m.koopman_fit_confidence:.2f}"
        if m.koopman_walk_forward_error is not None
        else "n/a (<3 rounds)"
    )
    ortho_sig = "significant" if m.is_statistically_orthogonal else "nominal"
    conformal_line = None
    if m.conformal_prefactor_q is not None:
        t_ck_str = (
            f"{m.conformal_deadline_rounds}r"
            if m.conformal_deadline_rounds is not None
            else "Uncertified (|λ2|>=1)"
        )
        kw_str = f"{m.eigenvector_condition_number:.2f}" if m.eigenvector_condition_number is not None else "n/a"
        guard_str = "WARNING" if m.spurious_mode_warning else "STABLE"
        conformal_line = (
            f"• Conformal Certification (arXiv:2610.28285): T_CK(0.05)={t_ck_str} "
            f"(q={m.conformal_prefactor_q:.2f}, mode={m.conformal_calibration_mode}, n={m.conformal_n_calibration}) "
            f"| κ(W)={kw_str} [{guard_str}]"
        )
    lines = [
        "\n=== Deliberation Semantic Synthesis ===",
        f"• Effective Reasoning Channels (K*): {synth.initial_k_star:.2f} -> {synth.effective_channels_k_star:.2f} ({synth.total_channels_identified} channels identified)",
        f"• Operator Validation: Walk-Forward {wf_str} | Orthogonal MAD Z={m.orthogonal_z_score:.2f} ({ortho_sig})",
    ]
    if conformal_line:
        lines.append(conformal_line)
    if m.false_consensus_risk is not None:
        ecp_s = f"ECP=R{m.evidence_collapse_round}" if m.evidence_collapse_round is not None else "No ECP"
        rho_cp_s = f"{m.decision_robustness_margin:.2f}" if m.decision_robustness_margin is not None else "n/a"
        lines.append(
            f"• Deliberation Integrity (DISSENT + Belief Engine): {m.integrity_verdict} "
            f"| False-Consensus Risk={m.false_consensus_risk:.2f} | {ecp_s} | Thm 2 ρ_CP={rho_cp_s}"
        )
    if m.polytope_topology:
        fac_str = ", ".join(m.procedural_facilitators) if m.procedural_facilitators else "None"
        ref_str = m.reframer_detected or "None"
        br_str = m.convex_bridge_detected or "None"
        anc_str = m.anchor_detected or "None"
        sat_str = m.satellite_detected or "None"
        sh_str = "YES" if m.shear_detected else "NO"
        cyc_str = f"T={m.limit_cycle_period:.1f}r" if m.limit_cycle_detected and m.limit_cycle_period else "None"
        lines.append(
            f"• Geometric Relationships: Polytope={m.polytope_topology} | Max Frame Rotation={m.max_frame_rotation_deg:.1f}° "
            f"| Vortex={m.vortex_circulation_index:.2f} | Shear={sh_str} | LimitCycle={cyc_str} "
            f"| Reframer={ref_str} | Bridge={br_str} | Anchor={anc_str} | Satellite={sat_str} | Facilitators=[{fac_str}]"
        )
    lines.extend([
        f"• Center of Disagreement: {synth.center_of_disagreement}",
        f"  \"{synth.center_of_disagreement_statement}\"",
        f"• Consensus Centroid Concept: {synth.centroid_concept}",
        f"  \"{synth.centroid_statement}\"",
        "\n--- Faction Topics & Positions ---",
    ])
    for f in synth.factions:
        pct = max(0.0, f.consensus_weight * 100)
        lines.append(
            f"• Faction {f.id} [{f.dynamical_role} | {pct:.0f}% Conclusion Weight | sin(θ)={f.orthogonality_sin_theta:.2f}] ({len(f.members)} members): {f.topic}"
        )
        lines.append(f"  Position: \"{f.representative_statement}\"")
        lines.append(f"  Contributed to Conclusion: {', '.join(f.contributed_terms)}")
    if synth.orthogonal_stance or synth.rogue_stance:
        r = synth.orthogonal_stance or synth.rogue_stance
        r_pct = max(0.0, r.consensus_weight * 100)
        lines.append(
            f"\n--- Orthogonal / Dissent Position ({r.members[0]}) [{r.dynamical_role} | {r_pct:.0f}% Conclusion Weight | sin(θ)={r.orthogonality_sin_theta:.2f}] ---"
        )
        lines.append(f"• Stance: {r.topic}")
        lines.append(f"  Position: \"{r.representative_statement}\"")
        lines.append(f"  Contributed to Conclusion: {', '.join(r.contributed_terms)}")
    return "\n".join(lines)


def run_demo(
    output_csv: str,
    t_cert_limit: int,
    hierarchical_enabled: bool,
    max_factions: int,
    solver: str,
    plot_path: Optional[str] = None,
    show_plot: bool = False,
) -> int:
    mode_descr = f"Hierarchical Coarse-Graining (max_factions={max_factions})" if hierarchical_enabled else "Micro-Level (full compute)"
    print(f"KLens v{__version__} - Spectral Multi-Agent Consensus Monitor")
    print(f"Simulating 6-Agent Debate across 3 rounds | Mode: {mode_descr} | Solver: {solver} | Log -> {output_csv}\n")

    alert_cfg = AlertConfig(t_cert_limit=t_cert_limit)
    hier_cfg = HierarchicalConfig(
        enabled=hierarchical_enabled,
        max_factions=max_factions,
        solver=solver,
    )
    processor = LiveTranscriptStreamProcessor(
        csv_log_path=output_csv,
        alert_config=alert_cfg,
        hierarchical_config=hier_cfg,
    )

    processor.add_alert_callback(
        lambda a: print(f"  [ALERT {a.level.value}] {a.code}: {a.message}")
    )

    rounds = sorted(list(set(t[0] for t in SAMPLE_DEBATE_TURNS)))
    for r in rounds:
        round_turns = [t for t in SAMPLE_DEBATE_TURNS if t[0] == r]
        for _, speaker, text in round_turns:
            processor.ingest_turn(round_id=r, speaker=speaker, text=text)

        metrics = processor.process_round_event(current_round=r)
        if metrics:
            print(format_metrics_table_row(metrics))
            print(f"  Centroid keywords: {metrics.centroid_top_keywords}")
            print(f"  Factions: {metrics.factions_summary}")
            pred_agent = metrics.predicted_next_orthogonal or metrics.predicted_next_rogue
            if pred_agent:
                pred_str = f"  Forecast (Round {r+1}): Projected Orthogonal -> {pred_agent}"
                if metrics.predicted_contraction_ratio is not None:
                    pred_str += f" | Contraction Rate -> {metrics.predicted_contraction_ratio:.2f}x"
                print(pred_str)
        else:
            print(f"Round {r:2d} | Buffered {len(round_turns)} turns (need >= 2 rounds to compute transfer operator)")
        print("-" * 80)

    if processor.latest_metrics and processor.latest_metrics.topic_synthesis:
        print(format_semantic_synthesis_summary(processor.latest_metrics))

    print(f"\nCompleted debate simulation. Log written to: {os.path.abspath(output_csv)}")

    if plot_path is not None or show_plot:
        from klens.vis import render_spectral_dashboard
        resolved_plot = plot_path if (plot_path and len(plot_path) > 0) else "out/demo_telemetry.png"
        render_spectral_dashboard(
            processor,
            output_path=resolved_plot if (plot_path is not None or not show_plot) else None,
            show=show_plot,
            title="KLens Reference Demo Deliberation",
        )
        if resolved_plot and (plot_path is not None or not show_plot):
            print(f"Spectral telemetry dashboard saved to: {os.path.abspath(resolved_plot)}")

    return 0


def _print_round_metrics(r: int, metrics: Optional[SpectralMetrics]) -> None:
    if metrics:
        print(format_metrics_table_row(metrics))
        print(f"  Keywords: {metrics.centroid_top_keywords}")
        print(f"  Factions: {metrics.factions_summary}")
        pred_agent = metrics.predicted_next_orthogonal or metrics.predicted_next_rogue
        if pred_agent:
            pred_str = f"  Forecast (Round {r+1}): Projected Orthogonal -> {pred_agent}"
            if metrics.predicted_contraction_ratio is not None:
                pred_str += f" | Contraction Rate -> {metrics.predicted_contraction_ratio:.2f}x"
            print(pred_str)
    else:
        print(f"Round {r:2d} | Insufficient history for spectral decomposition (< 2 rounds)")


def _emit_single_pass_round_rows(
    processor: LiveTranscriptStreamProcessor,
    output_csv: str,
    include_conformal_csv: bool,
    alert_cfg: AlertConfig,
) -> None:
    exporter = CSVLogExporter(file_path=output_csv, include_conformal=include_conformal_csv)
    exporter.init_file()
    processor.exporter = exporter

    state = processor.latest_state
    if state is None:
        return

    Z = state.Z_cf
    mask = state.present_mask
    rounds = list(state.rounds)
    speakers = list(state.speakers)
    feature_names = list(state.feature_names)
    T, N, _ = Z.shape
    hcfg = processor.hierarchical_config
    monitor = AlertMonitor(config=alert_cfg)

    for k, r in enumerate(rounds):
        if k == 0:
            _print_round_metrics(r, None)
            continue

        if k == T - 1 and processor.latest_metrics is not None:
            metrics = processor.latest_metrics
        else:
            Z_sub = Z[: k + 1]
            mask_sub = mask[: k + 1]
            is_hier = False
            if hcfg.enabled and N > hcfg.max_factions:
                Z_macro, factions = coarse_grain_faction_centroids(
                    Z=Z_sub,
                    speakers=speakers,
                    max_factions=hcfg.max_factions,
                    seed=hcfg.seed,
                )
                l2_mag, t_cert, _, Z_mean = compute_koopman_metrics(
                    Z_macro,
                    solver=hcfg.solver,
                    seed=hcfg.seed,
                )
                ortho_spk, _, ortho_z, is_stat_ortho = compute_orthogonal_significance(
                    Z_sub, speakers, seed=hcfg.seed, active_mask=mask_sub
                )
                is_hier = True
            else:
                l2_mag, t_cert, _, Z_mean = compute_koopman_metrics(
                    Z_sub,
                    solver=hcfg.solver,
                    seed=hcfg.seed,
                    active_mask=mask_sub,
                )
                ortho_spk, ortho_idx, ortho_z, is_stat_ortho = compute_orthogonal_significance(
                    Z_sub, speakers, seed=hcfg.seed, active_mask=mask_sub
                )
                factions = cluster_factions(
                    final_states=Z_sub[-1],
                    speakers=speakers,
                    orthogonal_idx=ortho_idx,
                    similarity_threshold=0.65,
                )
            keywords = extract_centroid_keywords(Z_mean[-1], feature_names, top_k=4)
            pred_agent, pred_contraction, _ = predict_agent_trajectories(
                Z=Z_sub,
                speakers=speakers,
                steps_ahead=1,
                seed=hcfg.seed,
                solver=hcfg.solver,
                active_mask=mask_sub,
            )
            metrics = SpectralMetrics(
                round_id=r,
                active_agents_count=N,
                lambda_2_magnitude=l2_mag,
                certified_deadline_rounds=t_cert,
                orthogonal_agent_detected=ortho_spk,
                rogue_agent_detected=ortho_spk,
                faction_count=len(factions),
                factions_summary=" | ".join(f.format_summary() for f in factions),
                centroid_top_keywords=";".join(keywords),
                factions=factions,
                centroid_keywords_list=keywords,
                is_converging=(l2_mag < 1.0),
                is_hierarchical=is_hier,
                predicted_next_orthogonal=pred_agent,
                predicted_next_rogue=pred_agent,
                predicted_contraction_ratio=pred_contraction,
                effective_channels_k_star=compute_effective_channels_k_star(Z_sub[-1]),
                orthogonal_z_score=ortho_z,
                is_statistically_orthogonal=is_stat_ortho,
            )

        for alert in monitor.evaluate(metrics):
            print(f"  [ALERT {alert.level.value}] {alert.code}: {alert.message}")
        exporter.log_metrics(metrics)
        _print_round_metrics(r, metrics)


def run_file(
    transcript_file: str,
    output_csv: str,
    t_cert_limit: int,
    hierarchical_enabled: bool,
    max_factions: int,
    solver: str,
    plot_path: Optional[str] = None,
    show_plot: bool = False,
    plot_style: str = "telemetry",
    html_path: Optional[str] = None,
    video_path: Optional[str] = None,
    calibration_dir: Optional[str] = None,
    include_conformal_csv: bool = False,
    encoder_mode: str = "hybrid",
    proposition: Optional[str] = None,
    threshold_mode: str = "adaptive",
    backbone: str = "minilm",
    precision: str = "int8",
    bundle_path: Optional[str] = None,
    z_sidecar_path: Optional[str] = None,
    legacy_mpl: bool = False,
    compact_plot: bool = False,
    plot_theme: str = "auto",
    max_speakers: Optional[int] = None,
    narrator_mode: str = "context_only",
    default_surface: str = "journey",
    potential_mode: str = "log",
    potential_depth: float = 1.0,
    potential_alpha: float = 4.0,
    ui_theme: str = "daylight",
) -> int:
    if not os.path.exists(transcript_file):
        print(f"Error: file not found: {transcript_file}", file=sys.stderr)
        return 1

    if calibration_dir and not os.path.isdir(calibration_dir):
        print(f"Error: calibration directory not found: {calibration_dir}", file=sys.stderr)
        return 1

    cast_filter = CastFilter(max_manifold_speakers=max_speakers)
    req = AnalysisRequest(
        transcript_path=transcript_file,
        encoder_mode=encoder_mode,
        backbone=backbone,
        precision=precision,
        proposition=proposition,
        threshold_mode=threshold_mode,
        hierarchical=hierarchical_enabled,
        max_factions=max_factions,
        solver=solver,
        t_cert_limit=t_cert_limit,
        calibration_dir=calibration_dir,
        cast_filter=cast_filter,
        narrator_mode=narrator_mode,
        style=plot_style,
    )

    alert_cfg = AlertConfig(t_cert_limit=t_cert_limit)
    all_turns, file_meta = load_turns_from_file(transcript_file)

    effective_req = req
    effective_encoder_mode = encoder_mode
    if encoder_mode in {"dense", "hybrid"}:
        analysis_res = run_analysis(req, build_bundle=False)
        processor = analysis_res.processor
        source_id = analysis_res.source_id
        analysis_id = analysis_res.analysis_id
        effective_req = analysis_res.request
        effective_encoder_mode = effective_req.encoder_mode
        _emit_single_pass_round_rows(
            processor=processor,
            output_csv=output_csv,
            include_conformal_csv=include_conformal_csv,
            alert_cfg=alert_cfg,
        )
    else:
        encoder = _build_encoder(
            encoder_mode,
            proposition=proposition,
            backbone=backbone,
            precision=precision,
        )
        calibration_traces = None
        if calibration_dir:
            calibration_traces = load_calibration_traces_from_dir(
                calibration_dir,
                encoder=None,
                max_features=300 if encoder_mode == "tfidf-300" else 30,
                exclude_path=transcript_file,
            )

        hier_cfg = HierarchicalConfig(
            enabled=hierarchical_enabled,
            max_factions=max_factions,
            solver=solver,
        )
        processor = LiveTranscriptStreamProcessor(
            csv_log_path=output_csv,
            alert_config=alert_cfg,
            hierarchical_config=hier_cfg,
            conformal_config=ConformalConfig(),
            calibration_traces=calibration_traces,
            include_conformal_csv=include_conformal_csv,
            encoder=encoder,
            threshold_mode=threshold_mode,
        )

        processor.add_alert_callback(
            lambda a: print(f"  [ALERT {a.level.value}] {a.code}: {a.message}")
        )

        manifold_turns = _apply_cast_filter(all_turns, req.cast_filter, req.narrator_mode)
        rounds_seen = set()
        for t in manifold_turns:
            processor.ingest_turn(round_id=t.round_id, speaker=t.speaker, text=t.text, timestamp=t.timestamp)
            rounds_seen.add(t.round_id)

        for r in sorted(rounds_seen):
            metrics = processor.process_round_event(current_round=r)
            _print_round_metrics(r, metrics)

        source_id = compute_source_id(all_turns)
        analysis_id = compute_analysis_id(source_id, req)

    if processor.latest_metrics and processor.latest_metrics.topic_synthesis:
        print(format_semantic_synthesis_summary(processor.latest_metrics))

    print(f"\nProcessing complete. Output saved to: {os.path.abspath(output_csv)}")

    resolved_plot: Optional[str] = None
    if plot_path is not None or show_plot:
        if plot_path is not None and len(plot_path) > 0:
            resolved_plot = plot_path
        elif plot_path is not None:
            base = os.path.splitext(os.path.basename(transcript_file))[0]
            suffix = (
                "_evolution.png"
                if plot_style == "evolution"
                else ("_channels.png" if plot_style == "channels" else "_telemetry.png")
            )
            resolved_plot = os.path.join("out", f"{base}{suffix}")

    try:
        from klens.render_svg import ALL_SVG_STYLES, has_js_runtime, render_lens_file
    except ImportError:
        ALL_SVG_STYLES = frozenset()
        has_js_runtime = None
        render_lens_file = None

    can_svg_plot = bool(
        resolved_plot
        and not show_plot
        and not legacy_mpl
        and plot_style in ALL_SVG_STYLES
        and has_js_runtime is not None
        and render_lens_file is not None
        and os.path.splitext(resolved_plot)[1].lower() in {".svg", ".png", ".pdf"}
        and has_js_runtime()
    )
    want_furnas_html = bool(html_path is not None and not legacy_mpl and has_ui_assets())
    need_bundle = bool(bundle_path or can_svg_plot or want_furnas_html)

    bundle: Optional[dict] = None
    if need_bundle and processor.latest_state is not None:
        resolved_title = (
            str(file_meta["title"])
            if file_meta.get("title")
            else os.path.basename(transcript_file)
        )
        resolved_domain = str(file_meta.get("domain") or "dialogue")
        cli_cmd_tokens = effective_req.to_cli_argv()
        if default_surface and default_surface != "journey":
            cli_cmd_tokens.extend(["--surface", default_surface])
        if potential_mode != "log":
            cli_cmd_tokens.extend(["--potential-mode", potential_mode])
        if abs(float(potential_depth) - 1.0) > 1e-6:
            cli_cmd_tokens.extend(["--potential-depth", f"{float(potential_depth):.2f}"])
        if abs(float(potential_alpha) - 4.0) > 1e-6:
            cli_cmd_tokens.extend(["--potential-alpha", f"{float(potential_alpha):.1f}"])
        if ui_theme != "daylight":
            cli_cmd_tokens.extend(["--ui-theme", ui_theme])
        cli_cmd_str = " ".join(shlex.quote(tok) for tok in cli_cmd_tokens)
        bundle = build_klens_bundle(
            processor,
            title=resolved_title,
            domain=resolved_domain,
            cli_command=cli_cmd_str,
            encoder_meta={
                "mode": effective_encoder_mode,
                "backbone": backbone if effective_encoder_mode in {"dense", "hybrid"} else None,
                "precision": precision if effective_encoder_mode in {"dense", "hybrid"} else None,
                "proposition": proposition if effective_encoder_mode == "hybrid" else None,
            },
            threshold_mode=threshold_mode,
            cast_filter={
                "max_manifold_speakers": max_speakers,
                "min_utterances": int(cast_filter.min_utterances),
            },
            narrator_mode=narrator_mode,
            analysis_id=analysis_id,
            source_id=source_id,
            segments=file_meta.get("segments"),
            scenes=file_meta.get("scenes"),
            context_blocks=file_meta.get("context_blocks"),
            all_turns=all_turns,
        )

    if bundle_path and bundle is not None:
        saved_bundle = save_klens_bundle(bundle, bundle_path)
        print(f"KLens bundle saved to: {saved_bundle}")

    if z_sidecar_path and processor.latest_state is not None:
        saved_sidecar = save_z_sidecar(processor.latest_state, z_sidecar_path)
        print(f"Z sidecar saved to: {saved_sidecar}")

    if plot_path is not None or show_plot:
        rendered_via_svg = False
        if can_svg_plot and bundle is not None and render_lens_file is not None and resolved_plot:
            try:
                render_lens_file(
                    bundle,
                    plot_style,
                    resolved_plot,
                    density="compact" if compact_plot else "auto",
                    theme=plot_theme,
                )
                rendered_via_svg = True
            except Exception:
                rendered_via_svg = False

        if not rendered_via_svg:
            from klens.vis import render_spectral_dashboard

            render_spectral_dashboard(
                processor,
                output_path=resolved_plot,
                show=show_plot,
                title=f"KLens Telemetry: {os.path.basename(transcript_file)}",
                style=plot_style,
            )
        if resolved_plot:
            print(f"Spectral telemetry dashboard saved to: {os.path.abspath(resolved_plot)}")

    if html_path is not None:
        journey_opts = {
            "potentialMode": potential_mode,
            "depthScale": float(potential_depth),
            "alpha": float(potential_alpha),
            "theme": ui_theme,
        }
        if want_furnas_html and bundle is not None:
            stem = os.path.splitext(os.path.basename(transcript_file))[0]
            default_suffix = f"_{default_surface}.html" if default_surface in {"journey", "folio"} else "_dynamics_3d.html"
            resolved_html = html_path if len(html_path) > 0 else os.path.join("out", f"{stem}{default_suffix}")
            out_html = export_furnas_html(
                bundle,
                output_path=resolved_html,
                title=f"KLens {default_surface.title()}: {os.path.basename(transcript_file)}",
                default_lens=plot_style if plot_style != "telemetry" else "dynamics",
                default_surface=default_surface,
                journey_options=journey_opts,
            )
            print(f"Interactive KLens {default_surface.title()} HTML exported to: {out_html}")
        elif plot_style == "dynamics":
            from klens.vis_dynamics import export_dynamics_threejs_html

            resolved_html = html_path if len(html_path) > 0 else os.path.join(
                "out", f"{os.path.splitext(os.path.basename(transcript_file))[0]}_dynamics_3d.html"
            )
            out_html = export_dynamics_threejs_html(
                processor,
                output_path=resolved_html,
                title=f"KLens 3D Dynamics: {os.path.basename(transcript_file)}",
            )
            print(f"Interactive 3D Dynamics HTML exported to: {out_html}")
        else:
            from klens.vis import export_interactive_timeline_html

            resolved_html = html_path if len(html_path) > 0 else os.path.join(
                "out", f"{os.path.splitext(os.path.basename(transcript_file))[0]}_interactive.html"
            )
            out_html = export_interactive_timeline_html(
                processor,
                output_path=resolved_html,
                title=f"KLens Interactive Evolution: {os.path.basename(transcript_file)}",
            )
            print(f"Interactive timeline HTML exported to: {out_html}")

    if video_path is not None:
        from klens.vis import render_concept_fields_video
        resolved_vid = video_path if len(video_path) > 0 else os.path.join(
            "out", f"{os.path.splitext(os.path.basename(transcript_file))[0]}_3d_fields.mp4"
        )
        out_vid = render_concept_fields_video(
            processor,
            output_path=resolved_vid,
            title=f"KLens 3D Concept Fields: {os.path.basename(transcript_file)}",
        )
        print(f"3D Concept Fields video saved to: {out_vid}")

    return 0


_ENCODER_HELP = (
    "Text encoder backend (default: hybrid (MiniLM + DeBERTa NLI, falls back to tfidf if ONNX cache unavailable)): "
    "hybrid (ONNX dense + per-trace RMS-calibrated DeBERTa NLI stance), dense (ONNX semantic geometry), "
    "or tfidf/tfidf-300 (fast lexical geometry baseline; see docs/GEOMETRY_CONSISTENCY_AUDIT.md)"
)

_BACKBONE_HELP = (
    "Dense ONNX backbone preset for --encoder dense/hybrid: "
    "minilm (default fast English), bge-base (high-accuracy English), e5-base (asymmetric English), "
    "gte-modernbert (long-context English), me5-base (multilingual XLM-R), "
    "pm-mpnet (multilingual paraphrase MPNet), or pm-minilm (fast multilingual MiniLM)"
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="klens",
        description="Koopman EDMD Spectral Analysis for Multi-Agent Consensus",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command")

    demo_parser = subparsers.add_parser("demo", help="Run reference multi-agent debate simulation")
    demo_parser.add_argument(
        "--output",
        "-o",
        default="spectral_debate_log.csv",
        help="Path for CSV output log (default: spectral_debate_log.csv)",
    )
    demo_parser.add_argument(
        "--t-cert-limit",
        type=int,
        default=50,
        help="Certified deadline alert threshold (default: 50 rounds)",
    )
    demo_parser.add_argument(
        "--hierarchical",
        action="store_true",
        default=False,
        help="Enable hierarchical macro-faction coarse-graining for high-agent scaling",
    )
    demo_parser.add_argument(
        "--max-factions",
        type=int,
        default=8,
        help="Max faction centroids when hierarchical mode is enabled (default: 8)",
    )
    demo_parser.add_argument(
        "--solver",
        choices=["auto", "primal", "dual"],
        default="auto",
        help="Koopman solver mode: auto, primal, or dual (default: auto)",
    )
    demo_parser.add_argument(
        "--plot",
        nargs="?",
        const="out/demo_telemetry.png",
        default=None,
        help="Generate visual telemetry dashboard PNG (default: out/demo_telemetry.png)",
    )
    demo_parser.add_argument(
        "--show",
        action="store_true",
        default=False,
        help="Display the plot in an interactive window",
    )

    run_parser = subparsers.add_parser("run", help="Process transcript JSON or JSONL file")
    run_parser.add_argument("transcript", help="Path to transcript JSON or JSONL file")
    run_parser.add_argument(
        "--output",
        "-o",
        default="spectral_debate_log.csv",
        help="Path for CSV output log (default: spectral_debate_log.csv)",
    )
    run_parser.add_argument(
        "--t-cert-limit",
        type=int,
        default=50,
        help="Certified deadline alert threshold (default: 50 rounds)",
    )
    run_parser.add_argument(
        "--hierarchical",
        action="store_true",
        default=False,
        help="Enable hierarchical macro-faction coarse-graining for high-agent scaling",
    )
    run_parser.add_argument(
        "--max-factions",
        type=int,
        default=8,
        help="Max faction centroids when hierarchical mode is enabled (default: 8)",
    )
    run_parser.add_argument(
        "--solver",
        choices=["auto", "primal", "dual"],
        default="auto",
        help="Koopman solver mode: auto, primal, or dual (default: auto)",
    )
    run_parser.add_argument(
        "--plot",
        nargs="?",
        const="",
        default=None,
        help="Generate visual telemetry dashboard PNG (default: out/<basename>_telemetry.png)",
    )
    run_parser.add_argument(
        "--style",
        choices=["telemetry", "diagnostic", "evolution", "shortcut", "paths", "flow", "narrative", "rigor", "fields", "envelopes", "footprints", "ribbons", "triad", "leverage", "channels", "basins", "spectrum", "conformal", "integrity", "geometry", "dynamics", "applicability", "placebos", "congruence", "encoder", "provenance"],
        default="telemetry",
        help="Plot style: 20 deliberation lenses plus C1-C5 epistemic bedrock plates (applicability, placebos, congruence, encoder, provenance) (default: telemetry)",
    )
    run_parser.add_argument(
        "--html",
        nargs="?",
        const="",
        default=None,
        help="Export standalone interactive HTML5 evolution timeline (default: out/<basename>_interactive.html)",
    )
    run_parser.add_argument(
        "--surface",
        choices=["journey", "folio", "observatory"],
        default="journey",
        help="Default interactive HTML surface when exporting --html: journey (default 3D), folio (2D broadsheet), or observatory (legacy workbench)",
    )
    run_parser.add_argument(
        "--potential-mode",
        choices=["log", "linear", "absolute"],
        default="log",
        help="3D Journey potential well scaling law: log (Boltzmann free energy, default), linear, or absolute",
    )
    run_parser.add_argument(
        "--potential-depth",
        type=float,
        default=1.0,
        help="3D Journey relief depth multiplier in [0.4, 1.8] (default: 1.0)",
    )
    run_parser.add_argument(
        "--potential-alpha",
        type=float,
        default=4.0,
        help="3D Journey Boltzmann log compression alpha in [1.0, 12.0] (default: 4.0)",
    )
    run_parser.add_argument(
        "--ui-theme",
        choices=["daylight", "dusk"],
        default="daylight",
        help="Initial theme for interactive Journey/Folio HTML exports: daylight (Archival Cotton, default) or dusk (Dusk Folio)",
    )
    run_parser.add_argument(
        "--video",
        nargs="?",
        const="",
        default=None,
        help="Record 3D Concept Fields & Planar Distinction MP4 tour (default: out/<basename>_3d_fields.mp4)",
    )
    run_parser.add_argument(
        "--calibration-dir",
        default=None,
        help="Optional directory of calibration .json/.jsonl transcripts for exact Split CP (arXiv:2610.28285)",
    )
    run_parser.add_argument(
        "--conformal-csv",
        action="store_true",
        default=False,
        help="Append conformal certification columns (q, T_CK, mode, kappa_W, spurious_warning) to CSV log",
    )
    run_parser.add_argument(
        "--encoder",
        choices=["tfidf", "tfidf-300", "dense", "hybrid"],
        default="hybrid",
        help=_ENCODER_HELP,
    )
    run_parser.add_argument(
        "--backbone",
        choices=list(list_backbone_presets()),
        default="minilm",
        help=_BACKBONE_HELP,
    )
    run_parser.add_argument(
        "--precision",
        choices=["int8", "fp32"],
        default="int8",
        help="ONNX dense graph precision: int8 (fast quantized default) or fp32 (strictly batch-invariant)",
    )
    run_parser.add_argument(
        "--proposition",
        default=None,
        help="Optional debate proposition / claim hypothesis for NLI stance scoring (--encoder hybrid; omit for neutral symmetric Round-1 opposing anchors)",
    )
    run_parser.add_argument(
        "--threshold-mode",
        choices=["adaptive", "fixed"],
        default="adaptive",
        help="Thresholding regime for Layer 1 Contrarian & Layer 2 tags: adaptive (within-trace round-shuffled null + top-decile/MAD with empirical floor, default) or fixed (legacy static cutoffs for exact replication)",
    )
    run_parser.add_argument(
        "--max-speakers",
        type=int,
        default=None,
        help="Optional cap on top speakers included in the spectral manifold (mapped to CastFilter; remaining turns preserved in context_track)",
    )
    run_parser.add_argument(
        "--narrator-mode",
        choices=["context_only", "manifold"],
        default="context_only",
        help="Handling of [Narrator] turns: context_only (prose context track only, default) or manifold (include in spectral manifold)",
    )
    run_parser.add_argument(
        "--bundle",
        default=None,
        help="Optional path to write compact klens.bundle.v1 JSON payload (<path.klens.json>)",
    )
    run_parser.add_argument(
        "--z-sidecar",
        default=None,
        help="Optional path to write compressed float32 Z tensor sidecar (<path.npz>)",
    )
    run_parser.add_argument(
        "--legacy-mpl",
        action="store_true",
        default=False,
        help="Use legacy Matplotlib static plotting and legacy 3D HTML export instead of Furnas JS/SVG renderers",
    )
    run_parser.add_argument(
        "--compact",
        action="store_true",
        default=False,
        help="Render static Tier-A plots in compact 16:10 slide layout instead of full multi-panel dossier",
    )
    run_parser.add_argument(
        "--theme",
        choices=["auto", "paper", "dark", "folio", "folio_dusk"],
        default="auto",
        help="Color theme for static Tier-A SVG/PNG/PDF exports: auto, paper, dark, folio, or folio_dusk (default: auto)",
    )
    run_parser.add_argument(
        "--show",
        action="store_true",
        default=False,
        help="Display the plot in an interactive window",
    )

    plot_parser = subparsers.add_parser("plot", help="Load transcript file and generate visual dashboard")
    plot_parser.add_argument("transcript", help="Path to transcript JSON or JSONL file")
    plot_parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Path for output PNG (default: out/<basename>_telemetry.png)",
    )
    plot_parser.add_argument(
        "--style",
        choices=["telemetry", "diagnostic", "evolution", "shortcut", "paths", "flow", "narrative", "rigor", "fields", "envelopes", "footprints", "ribbons", "triad", "leverage", "channels", "basins", "spectrum", "conformal", "integrity", "geometry", "dynamics", "applicability", "placebos", "congruence", "encoder", "provenance"],
        default="telemetry",
        help="Plot style: 20 deliberation lenses plus C1-C5 epistemic bedrock plates (applicability, placebos, congruence, encoder, provenance) (default: telemetry)",
    )
    plot_parser.add_argument(
        "--html",
        nargs="?",
        const="",
        default=None,
        help="Export standalone interactive HTML5 evolution timeline (default: out/<basename>_interactive.html)",
    )
    plot_parser.add_argument(
        "--surface",
        choices=["journey", "folio", "observatory"],
        default="journey",
        help="Default interactive HTML surface when exporting --html: journey (default 3D), folio (2D broadsheet), or observatory (legacy workbench)",
    )
    plot_parser.add_argument(
        "--potential-mode",
        choices=["log", "linear", "absolute"],
        default="log",
        help="3D Journey potential well scaling law: log (Boltzmann free energy, default), linear, or absolute",
    )
    plot_parser.add_argument(
        "--potential-depth",
        type=float,
        default=1.0,
        help="3D Journey relief depth multiplier in [0.4, 1.8] (default: 1.0)",
    )
    plot_parser.add_argument(
        "--potential-alpha",
        type=float,
        default=4.0,
        help="3D Journey Boltzmann log compression alpha in [1.0, 12.0] (default: 4.0)",
    )
    plot_parser.add_argument(
        "--ui-theme",
        choices=["daylight", "dusk"],
        default="daylight",
        help="Initial theme for interactive Journey/Folio HTML exports: daylight (Archival Cotton, default) or dusk (Dusk Folio)",
    )
    plot_parser.add_argument(
        "--video",
        nargs="?",
        const="",
        default=None,
        help="Record 3D Concept Fields & Planar Distinction MP4 tour (default: out/<basename>_3d_fields.mp4)",
    )
    plot_parser.add_argument(
        "--show",
        action="store_true",
        default=False,
        help="Display the plot in an interactive window",
    )
    plot_parser.add_argument(
        "--csv",
        default=None,
        help="Optional path to also export CSV log",
    )
    plot_parser.add_argument(
        "--t-cert-limit",
        type=int,
        default=50,
        help="Certified deadline alert threshold (default: 50 rounds)",
    )
    plot_parser.add_argument(
        "--hierarchical",
        action="store_true",
        default=False,
        help="Enable hierarchical macro-faction coarse-graining for high-agent scaling",
    )
    plot_parser.add_argument(
        "--max-factions",
        type=int,
        default=8,
        help="Max faction centroids when hierarchical mode is enabled (default: 8)",
    )
    plot_parser.add_argument(
        "--calibration-dir",
        default=None,
        help="Optional directory of calibration .json/.jsonl transcripts for exact Split CP (arXiv:2610.28285)",
    )
    plot_parser.add_argument(
        "--conformal-csv",
        action="store_true",
        default=False,
        help="Append conformal certification columns when exporting CSV log",
    )
    plot_parser.add_argument(
        "--encoder",
        choices=["tfidf", "tfidf-300", "dense", "hybrid"],
        default="hybrid",
        help=_ENCODER_HELP,
    )
    plot_parser.add_argument(
        "--backbone",
        choices=list(list_backbone_presets()),
        default="minilm",
        help=_BACKBONE_HELP,
    )
    plot_parser.add_argument(
        "--precision",
        choices=["int8", "fp32"],
        default="int8",
        help="ONNX dense graph precision: int8 (fast quantized default) or fp32 (strictly batch-invariant)",
    )
    plot_parser.add_argument(
        "--proposition",
        default=None,
        help="Optional debate proposition / claim hypothesis for NLI stance scoring (--encoder hybrid; omit for neutral symmetric Round-1 opposing anchors)",
    )
    plot_parser.add_argument(
        "--threshold-mode",
        choices=["adaptive", "fixed"],
        default="adaptive",
        help="Thresholding regime for Layer 1 Contrarian & Layer 2 tags: adaptive (within-trace round-shuffled null + top-decile/MAD with empirical floor, default) or fixed (legacy static cutoffs for exact replication)",
    )
    plot_parser.add_argument(
        "--max-speakers",
        type=int,
        default=None,
        help="Optional cap on top speakers included in the spectral manifold (mapped to CastFilter; remaining turns preserved in context_track)",
    )
    plot_parser.add_argument(
        "--narrator-mode",
        choices=["context_only", "manifold"],
        default="context_only",
        help="Handling of [Narrator] turns: context_only (prose context track only, default) or manifold (include in spectral manifold)",
    )
    plot_parser.add_argument(
        "--bundle",
        default=None,
        help="Optional path to write compact klens.bundle.v1 JSON payload (<path.klens.json>)",
    )
    plot_parser.add_argument(
        "--z-sidecar",
        default=None,
        help="Optional path to write compressed float32 Z tensor sidecar (<path.npz>)",
    )
    plot_parser.add_argument(
        "--legacy-mpl",
        action="store_true",
        default=False,
        help="Use legacy Matplotlib static plotting and legacy 3D HTML export instead of Furnas JS/SVG renderers",
    )
    plot_parser.add_argument(
        "--compact",
        action="store_true",
        default=False,
        help="Render static Tier-A plots in compact 16:10 slide layout instead of full multi-panel dossier",
    )
    plot_parser.add_argument(
        "--theme",
        choices=["auto", "paper", "dark", "folio", "folio_dusk"],
        default="auto",
        help="Color theme for static Tier-A SVG/PNG/PDF exports: auto, paper, dark, folio, or folio_dusk (default: auto)",
    )
    plot_parser.add_argument(
        "--solver",
        choices=["auto", "primal", "dual"],
        default="auto",
        help="Koopman solver mode: auto, primal, or dual (default: auto)",
    )

    cal_parser = subparsers.add_parser(
        "calibrate",
        help="Run first-class multi-backbone consistency, applicability, and LOTO placebo calibration over a transcript directory",
    )
    cal_parser.add_argument("corpus_dir", help="Directory containing .json/.jsonl transcripts")
    cal_parser.add_argument(
        "--backbones",
        nargs="+",
        choices=list(list_backbone_presets()) + ["tfidf"],
        default=["minilm"],
        help="One or more backbones to evaluate (minilm, bge-base, e5-base, gte-modernbert, me5-base, pm-mpnet, pm-minilm, or tfidf; pass 2+ for cross-backbone dense agreement)",
    )
    cal_parser.add_argument(
        "--precision",
        choices=["int8", "fp32"],
        default="int8",
        help="ONNX dense graph precision (default: int8; use fp32 for strict batch invariance)",
    )
    cal_parser.add_argument(
        "--no-hybrid",
        action="store_true",
        default=False,
        help="Skip dense-vs-hybrid_auto NLI stance consistency pass",
    )
    cal_parser.add_argument(
        "--no-placebos",
        action="store_true",
        default=False,
        help="Skip LOTO causal echo/placebo & agenda provenance pass",
    )
    cal_parser.add_argument(
        "--max-traces",
        type=int,
        default=None,
        help="Optional cap on number of transcript files loaded",
    )
    cal_parser.add_argument(
        "--output",
        "-o",
        default=None,
        help="Optional path to write full JSON calibration report",
    )
    cal_parser.add_argument(
        "--plot",
        default=None,
        help="Optional path (.svg/.png/.pdf) to render C4 Encoder & Calibration Archival Observatory plate",
    )

    ref_parser = subparsers.add_parser(
        "references",
        help="List all 14 primary papers and 4 foundational lineages implemented in KLens",
    )
    ref_parser.add_argument(
        "--format",
        choices=["table", "markdown", "bibtex", "json"],
        default="table",
        help="Output format: table, markdown, bibtex, or json (default: table)",
    )
    ref_parser.add_argument("--module", default=None, help="Filter papers by KLens module name")
    ref_parser.add_argument("--lens", default=None, help="Filter papers by KLens lens ID")

    rep_parser = subparsers.add_parser(
        "replicate",
        help="Run deterministic replication for a paper ID (or 'all') and emit .replication.json receipt(s)",
    )
    rep_parser.add_argument(
        "paper_id",
        help="Primary paper ID (e.g. 2610.28285, 2608.05956, guo2015_echo) or 'all' for all 14 papers",
    )
    rep_parser.add_argument(
        "--mode",
        choices=["fast", "active_source", "full"],
        default="fast",
        help="Replication mode: fast (canonical dataset), active_source (custom transcript), or full (multi-dataset)",
    )
    rep_parser.add_argument(
        "--input",
        dest="transcript",
        default=None,
        help="Transcript path (required for --mode active_source)",
    )
    rep_parser.add_argument(
        "--encoder",
        choices=["tfidf", "dense", "hybrid"],
        default="hybrid",
        help="Text encoder backend (default: hybrid (MiniLM + DeBERTa NLI, falls back to tfidf if ONNX cache unavailable))",
    )
    rep_parser.add_argument("--backbone", choices=list(list_backbone_presets()), default="minilm")
    rep_parser.add_argument("--out-dir", default=None, help="Optional directory to write .replication.json and .klens.json")

    mono_parser = subparsers.add_parser(
        "monograph",
        help="Compile Surface B (klens.story.v1) Archival Narrative Monograph HTML, screenshots, and/or walkthrough video",
    )
    mono_parser.add_argument(
        "paper_id",
        nargs="?",
        default=None,
        help="Optional primary paper ID (14-paper catalog); omit with --input to auto-author a monograph for any transcript",
    )
    mono_parser.add_argument(
        "--input",
        dest="transcript",
        default=None,
        help="Custom transcript JSON/JSONL/text path (overrides paper default dataset or creates custom monograph)",
    )
    mono_parser.add_argument("--html", default=None, help="Output path for offline interactive Surface B Monograph HTML")
    mono_parser.add_argument("--screenshots", default=None, help="Output directory for per-beat Archival SVG + retina PNG figures")
    mono_parser.add_argument("--video", default=None, help="Output path (.mp4 or .webm) for deterministic walkthrough video")
    mono_parser.add_argument("--title", default=None, help="Optional title override for custom transcripts")
    mono_parser.add_argument(
        "--encoder",
        choices=["tfidf", "dense", "hybrid"],
        default="hybrid",
        help="Text encoder backend (default: hybrid (MiniLM + DeBERTa NLI, falls back to tfidf if ONNX cache unavailable))",
    )
    mono_parser.add_argument("--backbone", choices=list(list_backbone_presets()), default="minilm")
    mono_parser.add_argument("--with-receipt", action="store_true", default=False, help="Run paper replication receipt and embed in monograph")

    ingest_parser = subparsers.add_parser(
        "ingest",
        help="Diarize a book, screenplay, or raw narrative into a 4-track KLens transcript JSON",
    )
    ingest_parser.add_argument("source", help="Path to .txt, .md, .json, or .jsonl narrative source")
    ingest_parser.add_argument("--out", "-o", default=None, help="Output path for diarized KLens transcript JSON")
    ingest_parser.add_argument("--title", default=None, help="Optional narrative title")
    ingest_parser.add_argument("--backend", choices=["rules", "onnx", "local-llm"], default="rules")
    ingest_parser.add_argument("--narrator-mode", choices=["context_only", "manifold"], default="context_only")
    ingest_parser.add_argument("--max-speakers", type=int, default=16)
    ingest_parser.add_argument("--turns-per-round", type=int, default=12)

    compare_parser = subparsers.add_parser(
        "compare",
        help="Run a controlled K-Channels A/B comparison across two transcripts at matched encoder settings",
    )
    compare_parser.add_argument("trace_a", help="Path to baseline transcript JSON or JSONL file (Run A)")
    compare_parser.add_argument("trace_b", help="Path to comparison transcript JSON or JSONL file (Run B)")
    compare_parser.add_argument("--label-a", default=None, help="Optional display label for Run A")
    compare_parser.add_argument("--label-b", default=None, help="Optional display label for Run B")
    compare_parser.add_argument(
        "--encoder",
        choices=["tfidf", "tfidf-300", "dense", "hybrid"],
        default="hybrid",
        help=_ENCODER_HELP,
    )
    compare_parser.add_argument(
        "--backbone",
        choices=list(list_backbone_presets()),
        default="minilm",
        help=_BACKBONE_HELP,
    )
    compare_parser.add_argument(
        "--precision",
        choices=["int8", "fp32"],
        default="int8",
        help="ONNX dense graph precision: int8 or fp32",
    )
    compare_parser.add_argument(
        "--exclude-speakers",
        default=None,
        help="Optional comma-separated speaker names to exclude from channel calculations",
    )
    compare_parser.add_argument(
        "--json",
        dest="json_out",
        default=None,
        help="Optional path to save structured JSON comparison report",
    )

    serve_parser = subparsers.add_parser(
        "serve",
        help="Start the KLens Archival Observatory REST/SSE/WebSocket server and Act 0 Corpus Atlas",
    )
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", type=int, default=8765)
    serve_parser.add_argument("--corpus-dir", default="samples")

    ui_parser = subparsers.add_parser(
        "ui",
        help="Launch the primary KLens interactive UI (Corpus Atlas or a specific transcript in 3D Journey / Folio)",
    )
    ui_parser.add_argument("transcript", nargs="?", default=None, help="Optional transcript to analyze and open immediately")
    ui_parser.add_argument("--host", default="127.0.0.1")
    ui_parser.add_argument("--port", type=int, default=8765)
    ui_parser.add_argument("--corpus-dir", default="samples")
    ui_parser.add_argument(
        "--surface",
        choices=["journey", "folio", "observatory"],
        default="journey",
        help="Initial UI surface when launching a transcript directly: journey (default 3D), folio (2D), or observatory (legacy)",
    )
    ui_parser.add_argument("--encoder", choices=["tfidf", "tfidf-300", "dense", "hybrid"], default="hybrid", help=_ENCODER_HELP)
    ui_parser.add_argument("--backbone", choices=list(list_backbone_presets()), default="minilm", help=_BACKBONE_HELP)
    ui_parser.add_argument("--precision", choices=["int8", "fp32"], default="int8")
    ui_parser.add_argument("--proposition", default=None)
    ui_parser.add_argument("--threshold-mode", choices=["adaptive", "fixed"], default="adaptive")
    ui_parser.add_argument("--solver", choices=["auto", "primal", "dual"], default="auto")
    ui_parser.add_argument("--hierarchical", action="store_true", default=False)
    ui_parser.add_argument("--max-factions", type=int, default=8)
    ui_parser.add_argument("--t-cert-limit", type=int, default=50)
    ui_parser.add_argument("--max-speakers", type=int, default=None)
    ui_parser.add_argument("--narrator-mode", choices=["context_only", "manifold"], default="context_only")
    ui_parser.add_argument("--calibration-dir", default=None)
    ui_parser.add_argument("--potential-mode", choices=["log", "linear", "absolute"], default="log")
    ui_parser.add_argument("--potential-depth", type=float, default=1.0)
    ui_parser.add_argument("--potential-alpha", type=float, default=4.0)
    ui_parser.add_argument("--ui-theme", choices=["daylight", "dusk"], default="daylight")
    ui_parser.add_argument("--no-browser", action="store_true", default=False)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "demo":
        return run_demo(
            args.output,
            args.t_cert_limit,
            args.hierarchical,
            args.max_factions,
            args.solver,
            plot_path=args.plot,
            show_plot=args.show,
        )
    elif args.command == "run":
        return run_file(
            args.transcript,
            args.output,
            args.t_cert_limit,
            args.hierarchical,
            args.max_factions,
            args.solver,
            plot_path=args.plot,
            show_plot=args.show,
            plot_style=args.style,
            html_path=args.html,
            video_path=args.video,
            calibration_dir=args.calibration_dir,
            include_conformal_csv=args.conformal_csv,
            encoder_mode=args.encoder,
            proposition=args.proposition,
            threshold_mode=args.threshold_mode,
            backbone=args.backbone,
            precision=args.precision,
            bundle_path=args.bundle,
            z_sidecar_path=args.z_sidecar,
            legacy_mpl=args.legacy_mpl,
            compact_plot=args.compact,
            plot_theme=args.theme,
            max_speakers=args.max_speakers,
            narrator_mode=args.narrator_mode,
            default_surface=args.surface,
            potential_mode=args.potential_mode,
            potential_depth=args.potential_depth,
            potential_alpha=args.potential_alpha,
            ui_theme=args.ui_theme,
        )
    elif args.command == "plot":
        temp_csv = args.csv or os.path.join("out", f"_tmp_{os.path.basename(args.transcript)}.csv")
        plot_target = args.output
        if not plot_target and not args.show and args.html is None and args.video is None:
            base = os.path.splitext(os.path.basename(args.transcript))[0]
            if args.style == "evolution":
                suffix = "_evolution.png"
            elif args.style == "paths":
                suffix = "_paths.png"
            elif args.style == "flow":
                suffix = "_flow.png"
            elif args.style == "narrative":
                suffix = "_narrative.png"
            elif args.style == "rigor":
                suffix = "_rigor.png"
            elif args.style == "fields":
                suffix = "_fields.png"
            elif args.style == "envelopes":
                suffix = "_envelopes.png"
            elif args.style == "footprints":
                suffix = "_footprints.png"
            elif args.style == "ribbons":
                suffix = "_ribbons.png"
            elif args.style == "triad":
                suffix = "_triad.png"
            elif args.style == "leverage":
                suffix = "_leverage.png"
            elif args.style == "channels":
                suffix = "_channels.png"
            elif args.style == "basins":
                suffix = "_basins.png"
            elif args.style == "spectrum":
                suffix = "_spectrum.png"
            elif args.style == "conformal":
                suffix = "_conformal.png"
            elif args.style == "integrity":
                suffix = "_integrity.png"
            elif args.style == "geometry":
                suffix = "_geometry.png"
            elif args.style == "dynamics":
                suffix = "_dynamics.png"
            else:
                suffix = "_telemetry.png"
            plot_target = os.path.join("out", f"{base}{suffix}")
        ret = run_file(
            args.transcript,
            temp_csv,
            args.t_cert_limit,
            args.hierarchical,
            args.max_factions,
            args.solver,
            plot_path=plot_target,
            show_plot=args.show,
            plot_style=args.style,
            html_path=args.html,
            video_path=args.video,
            calibration_dir=args.calibration_dir,
            include_conformal_csv=args.conformal_csv,
            encoder_mode=args.encoder,
            proposition=args.proposition,
            threshold_mode=args.threshold_mode,
            backbone=args.backbone,
            precision=args.precision,
            bundle_path=args.bundle,
            z_sidecar_path=args.z_sidecar,
            legacy_mpl=args.legacy_mpl,
            compact_plot=args.compact,
            plot_theme=args.theme,
            max_speakers=args.max_speakers,
            narrator_mode=args.narrator_mode,
            default_surface=args.surface,
            potential_mode=args.potential_mode,
            potential_depth=args.potential_depth,
            potential_alpha=args.potential_alpha,
            ui_theme=args.ui_theme,
        )
        if args.csv is None and os.path.exists(temp_csv):
            try:
                os.remove(temp_csv)
            except OSError:
                pass
        return ret
    elif args.command == "calibrate":
        report = run_directory_calibration(
            corpus_dir=args.corpus_dir,
            backbones=args.backbones,
            include_hybrid=not args.no_hybrid,
            precision=args.precision,
            include_placebos=not args.no_placebos,
            max_traces=args.max_traces,
        )
        inv = report["inventory"]
        print(
            f"KLens Calibration ({report['elapsed_s']}s) | "
            f"attempted={inv['attempted']} loaded={inv['loaded']} excluded={inv['excluded']}"
        )
        for bb, rep in report["backbones"].items():
            dh = rep.get("dense_vs_hybrid_auto")
            dh_str = (
                f"D-vs-H={dh['pass_count_13']}/13 (mean_rho={dh['mean_rho_13']}, T1={dh['tier1_pass_7']}/7)"
                if dh
                else "dense-only"
            )
            print(f"  [{bb}] {rep['elapsed_s']}s | {dh_str}")
        for pair_k, ev in report["cross_backbone_dense"].items():
            print(
                f"  [cross:{pair_k}] {ev['pass_count_13']}/13 "
                f"(mean_rho={ev['mean_rho_13']}, T1_dense={ev['tier1_dense_pass_4']}/4)"
            )
        if args.output:
            out_dir = os.path.dirname(os.path.abspath(args.output))
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            with open(args.output, "w", encoding="utf-8") as fh:
                json.dump(report, fh, indent=2)
            print(f"Calibration report saved to: {os.path.abspath(args.output)}")
        if args.plot:
            from klens.render_svg import render_lens_file

            cal_bundle = {
                "schema_version": "klens.bundle.v1",
                "meta": {
                    "title": f"KLens Calibration · {os.path.basename(os.path.abspath(args.corpus_dir))}",
                    "domain": "calibration",
                    "encoder_mode": "dense" if any(b != "tfidf" for b in args.backbones) else "tfidf",
                    "backbone": args.backbones[0] if args.backbones else "minilm",
                    "threshold_mode": "adaptive",
                },
                "calibration_report": report,
                "lenses": {},
                "rounds": [],
                "speakers": [],
                "provenance": {},
            }
            render_lens_file(cal_bundle, "encoder", args.plot, theme="paper", density="dossier")
            print(f"Calibration C4 plate saved to: {os.path.abspath(args.plot)}")
        return 0
    elif args.command == "references":
        from klens.references import (
            FOUNDATIONAL_LINEAGES,
            export_bibtex,
            format_references_markdown,
            format_references_table,
            list_papers,
        )

        papers = list_papers(module=args.module, lens=args.lens)
        if args.format == "bibtex":
            print(export_bibtex([p.id for p in papers]))
        elif args.format == "markdown":
            print(format_references_markdown())
        elif args.format == "json":
            payload = {
                "primary_papers": [p.to_dict() for p in papers],
                "foundational_lineages": [lin.to_dict() for lin in FOUNDATIONAL_LINEAGES],
            }
            print(json.dumps(payload, indent=2))
        else:
            print(format_references_table())
        return 0
    elif args.command == "replicate":
        from klens.references import run_all_replications, run_paper_replication

        if args.paper_id.strip().lower() == "all":
            manifest = run_all_replications(
                mode=args.mode,
                encoder_mode=args.encoder,
                backbone=args.backbone,
                out_dir=args.out_dir,
            )
            passed_cnt = sum(1 for r in manifest["results"] if r.get("passed"))
            print(
                f"KLens Replication Suite ({args.mode}): {passed_cnt}/{len(manifest['results'])} passed"
            )
            for r in manifest["results"]:
                status = "PASS" if r.get("passed") else "FAIL"
                print(f"  [{status}] {r['paper_id']} · {r.get('verdict', '')}")
            return 0 if passed_cnt == len(manifest["results"]) else 1

        receipt = run_paper_replication(
            args.paper_id,
            mode=args.mode,
            transcript_path=args.transcript,
            encoder_mode=args.encoder,
            backbone=args.backbone,
            out_dir=args.out_dir,
        )
        status = "PASS" if receipt.get("passed") else "FAIL"
        print(f"[{status}] {receipt['paper_id']} ({receipt['mode']}) · SHA256={receipt['dataset_sha256'][:12]}")
        print(f"  Verdict: {receipt['verdict']}")
        if receipt.get("receipt_path"):
            print(f"  Receipt: {receipt['receipt_path']}")
        return 0 if receipt.get("passed") else 1
    elif args.command == "monograph":
        from klens.engine import AnalysisRequest, run_analysis
        from klens.monograph import (
            build_origin_evolution_story,
            build_paper_story,
            build_story_from_bundle,
            compile_monograph_html,
            compile_monograph_screenshots,
            compile_monograph_video,
        )
        from klens.references import get_paper, run_paper_replication

        receipt = None
        if args.paper_id and args.paper_id.strip().lower() == "origin":
            src_path = args.transcript or "samples/scotus_trump_v_us_2024.json"
            res = run_analysis(
                AnalysisRequest(
                    transcript_path=src_path,
                    encoder_mode=args.encoder,
                    backbone=args.backbone,
                    title=args.title or "SCOTUS Trump v. United States (2024)",
                )
            )
            bundle = res.bundle
            story = build_origin_evolution_story(bundle)
        elif args.paper_id:
            ref = get_paper(args.paper_id)
            src_path = args.transcript or ref.default_dataset
            if args.with_receipt:
                receipt = run_paper_replication(
                    ref.id,
                    mode="active_source" if args.transcript else "fast",
                    transcript_path=src_path if args.transcript else None,
                    encoder_mode=args.encoder,
                    backbone=args.backbone,
                )
            res = run_analysis(
                AnalysisRequest(
                    transcript_path=src_path,
                    encoder_mode=args.encoder,
                    backbone=args.backbone,
                    title=args.title or ref.title,
                )
            )
            bundle = res.bundle
            story = build_paper_story(ref.id, bundle, receipt=receipt)
        else:
            if not args.transcript:
                print("Error: Provide either <paper_id> or --input <transcript>.", file=sys.stderr)
                return 2
            res = run_analysis(
                AnalysisRequest(
                    transcript_path=args.transcript,
                    encoder_mode=args.encoder,
                    backbone=args.backbone,
                    title=args.title,
                )
            )
            bundle = res.bundle
            story = build_story_from_bundle(bundle, title=args.title)

        html_out = args.html
        if not html_out and not args.screenshots and not args.video:
            slug = story.story_id.replace(".", "_")
            html_out = os.path.join("out", f"{slug}_monograph.html")
        if html_out:
            compile_monograph_html(story, bundle, receipt=receipt, output_path=html_out)
            print(f"Monograph HTML saved to: {os.path.abspath(html_out)}")
        if args.screenshots:
            man = compile_monograph_screenshots(story, bundle, args.screenshots)
            print(f"Monograph screenshots ({len(man['figures'])} beats) saved to: {os.path.abspath(args.screenshots)}")
        if args.video:
            vmeta = compile_monograph_video(story, bundle, args.video, receipt=receipt)
            print(
                f"Monograph video saved to: {os.path.abspath(args.video)} "
                f"({vmeta['width']}x{vmeta['height']}, {vmeta['duration_sec']}s, {vmeta['size_bytes']} B)"
            )
        return 0
    elif args.command == "compare":
        from klens.channels import analyze_k_channels, compare_channel_analyses
        from klens.engine import AnalysisRequest, run_analysis

        label_a = args.label_a or os.path.splitext(os.path.basename(args.trace_a))[0]
        label_b = args.label_b or os.path.splitext(os.path.basename(args.trace_b))[0]
        excl = (
            [s.strip() for s in str(args.exclude_speakers).split(",") if s.strip()]
            if args.exclude_speakers
            else ()
        )

        res_a = run_analysis(
            AnalysisRequest(
                transcript_path=args.trace_a,
                encoder_mode=args.encoder,
                backbone=args.backbone,
                precision=args.precision,
            )
        )
        res_b = run_analysis(
            AnalysisRequest(
                transcript_path=args.trace_b,
                encoder_mode=args.encoder,
                backbone=args.backbone,
                precision=args.precision,
            )
        )

        def _extract_proc_scores(res) -> dict[str, float]:
            geom = (res.bundle.get("lenses") or {}).get("geometry") or {}
            return {
                str(p["speaker"]): float(p.get("procedural_score", 0.0))
                for p in (geom.get("speaker_profiles") or [])
                if isinstance(p, dict) and "speaker" in p
            }

        def _extract_proc_facs(res) -> list[str]:
            geom = (res.bundle.get("lenses") or {}).get("geometry") or {}
            return list(geom.get("procedural_facilitators") or [])

        ch_a = analyze_k_channels(
            res_a.processor.latest_state,
            records=res_a.processor.transcript_buffer,
            vectorizer=getattr(getattr(res_a.processor, "encoder", None), "vectorizer", None),
            procedural_scores=_extract_proc_scores(res_a),
            procedural_facilitators=_extract_proc_facs(res_a),
            exclude_speakers=excl,
        )
        ch_b = analyze_k_channels(
            res_b.processor.latest_state,
            records=res_b.processor.transcript_buffer,
            vectorizer=getattr(getattr(res_b.processor, "encoder", None), "vectorizer", None),
            procedural_scores=_extract_proc_scores(res_b),
            procedural_facilitators=_extract_proc_facs(res_b),
            exclude_speakers=excl,
        )
        comp = compare_channel_analyses(ch_a, ch_b, label_a=label_a, label_b=label_b)

        def _fmt_opt(val: Optional[float], signed: bool = False) -> str:
            if val is None:
                return "n/a"
            return f"{val:+.3f}" if signed else f"{val:.3f}"

        print(f"=== KLens K-Channels A/B Comparison ({comp.encoder_a}) ===")
        print(f"• Run A: {comp.label_a} (N={comp.cast_size_a}, T={comp.rounds_a}, Regime={comp.regime_a})")
        print(f"• Run B: {comp.label_b} (N={comp.cast_size_b}, T={comp.rounds_b}, Regime={comp.regime_b})")
        print(
            f"• Terminal K*_delta (backbone-invariant): {_fmt_opt(comp.k_delta_terminal_a)} -> "
            f"{_fmt_opt(comp.k_delta_terminal_b)} (Δ={_fmt_opt(comp.delta_k_delta_terminal, signed=True)})"
        )
        print(
            f"• Terminal K*_raw:                        {comp.k_raw_terminal_a:.3f} -> "
            f"{comp.k_raw_terminal_b:.3f} (Δ={comp.delta_k_raw_terminal:+.3f})"
        )
        print(
            f"• Terminal RMS Spread:                    {comp.rms_delta_terminal_a:.3f} -> "
            f"{comp.rms_delta_terminal_b:.3f} (Δ={comp.delta_rms_delta_terminal:+.3f})"
        )
        print(
            f"• Top-1 Variance Concentration:           {comp.top1_concentration_a:.1%} -> "
            f"{comp.top1_concentration_b:.1%} (Δ={comp.delta_top1_concentration:+.1%})"
        )
        print(
            f"• Named Perspectives / Unreconciled:      {comp.n_perspectives_a}/{comp.n_unreconciled_a} -> "
            f"{comp.n_perspectives_b}/{comp.n_unreconciled_b}"
        )
        for warn in comp.warnings:
            print(f"  [GUARD] {warn}")
        print(f"• Verdict: {comp.verdict}")

        if args.json_out:
            out_dir = os.path.dirname(os.path.abspath(args.json_out))
            if out_dir:
                os.makedirs(out_dir, exist_ok=True)
            payload = {
                "comparison": comp.to_dict(),
                "run_a": ch_a.to_dict(),
                "run_b": ch_b.to_dict(),
            }
            with open(args.json_out, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2)
            print(f"Saved comparison JSON to: {os.path.abspath(args.json_out)}")
        return 0
    elif args.command == "ingest":
        from klens.ingest import diarize_file

        res = diarize_file(
            args.source,
            title=args.title,
            backend=args.backend,
            narrator_mode=args.narrator_mode,
            max_speakers=args.max_speakers,
            turns_per_round=args.turns_per_round,
        )
        out_path = args.out
        if not out_path:
            stem = os.path.splitext(os.path.basename(args.source))[0]
            out_path = os.path.join("out", f"{stem}_diarized.json")
        saved = res.save_json(out_path)
        print(
            f"Diarized '{res.title}' ({res.backend}) | speakers={len(res.speakers)} "
            f"turns={len(res.turns)} tracks={res.track_counts}"
        )
        print(f"Saved 4-track KLens transcript to: {saved}")
        return 0
    elif args.command in {"serve", "ui"}:
        import threading
        import webbrowser
        from klens.api import start_server
        from klens.engine import AnalysisRequest

        srv = start_server(
            host=args.host,
            port=args.port,
            corpus_dir=args.corpus_dir,
            background=True,
        )
        url = srv.base_url
        if args.command == "ui" and args.transcript:
            import urllib.parse

            rec = srv.analysis_store.analyze(
                AnalysisRequest(
                    transcript_path=args.transcript,
                    encoder_mode=args.encoder,
                    backbone=args.backbone,
                    precision=args.precision,
                    proposition=args.proposition,
                    threshold_mode=args.threshold_mode,
                    hierarchical=args.hierarchical,
                    max_factions=args.max_factions,
                    solver=args.solver,
                    t_cert_limit=args.t_cert_limit,
                    calibration_dir=args.calibration_dir,
                    cast_filter=CastFilter(max_manifold_speakers=args.max_speakers),
                    narrator_mode=args.narrator_mode,
                )
            )
            surf = getattr(args, "surface", "journey")
            endpoint = "journey" if surf == "journey" else ("folio" if surf == "folio" else "workbench")
            qs = urllib.parse.urlencode(
                {
                    "potential_mode": args.potential_mode,
                    "potential_depth": f"{float(args.potential_depth):.2f}",
                    "potential_alpha": f"{float(args.potential_alpha):.1f}",
                    "theme": args.ui_theme,
                }
            )
            url = f"{srv.base_url}/api/v1/analyses/{rec['analysis_id']}/{endpoint}?{qs}"
        print(f"KLens UI listening at {url}")
        if args.command == "ui" and not args.no_browser:
            try:
                webbrowser.open(url)
            except Exception:
                pass
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            pass
        finally:
            srv.close()
        return 0
    else:
        parser.print_help()
        return 0


if __name__ == "__main__":
    sys.exit(main())
