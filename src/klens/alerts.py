from __future__ import annotations

from typing import List, Optional

from klens.models import Alert, AlertConfig, AlertLevel, SpectralMetrics


class AlertMonitor:
    def __init__(self, config: Optional[AlertConfig] = None):
        self.config = config or AlertConfig()
        self.history: List[SpectralMetrics] = []

    def evaluate(self, metrics: SpectralMetrics) -> List[Alert]:
        if not self.config.enabled:
            return []

        alerts: List[Alert] = []
        r_id = metrics.round_id

        # 1. Divergence / Non-contractive dynamics
        if metrics.lambda_2_magnitude >= 1.0:
            alerts.append(
                Alert(
                    level=AlertLevel.CRITICAL,
                    code="DIVERGENT_DYNAMICS",
                    message=f"Debate dynamics are non-contractive (|lambda_2| = {metrics.lambda_2_magnitude:.4f} >= 1.0). Consensus is not guaranteed.",
                    round_id=r_id,
                    metric_value=metrics.lambda_2_magnitude,
                )
            )
        elif metrics.lambda_2_magnitude >= self.config.lambda_2_critical_limit:
            alerts.append(
                Alert(
                    level=AlertLevel.WARNING,
                    code="CRITICAL_SPECTRAL_RADIUS",
                    message=f"Near-unit spectral radius (|lambda_2| = {metrics.lambda_2_magnitude:.4f} >= {self.config.lambda_2_critical_limit}). Severe resistance to consensus.",
                    round_id=r_id,
                    metric_value=metrics.lambda_2_magnitude,
                )
            )
        elif metrics.lambda_2_magnitude >= self.config.lambda_2_warning_limit:
            alerts.append(
                Alert(
                    level=AlertLevel.INFO,
                    code="SLOW_CONVERGENCE",
                    message=f"Slow consensus convergence mode (|lambda_2| = {metrics.lambda_2_magnitude:.4f} >= {self.config.lambda_2_warning_limit}).",
                    round_id=r_id,
                    metric_value=metrics.lambda_2_magnitude,
                )
            )

        if (
            self.config.t_cert_limit is not None
            and metrics.certified_deadline_rounds > self.config.t_cert_limit
        ):
            alerts.append(
                Alert(
                    level=AlertLevel.WARNING,
                    code="T_CERT_EXCEEDED",
                    message=(
                        f"Empirical contraction timescale T_cert ({metrics.certified_deadline_rounds} rounds) "
                        f"exceeds threshold of {self.config.t_cert_limit} rounds."
                    ),
                    round_id=r_id,
                    metric_value=float(metrics.certified_deadline_rounds),
                )
            )

        ck_limit = (
            self.config.conformal_deadline_limit
            if self.config.conformal_deadline_limit is not None
            else self.config.t_cert_limit
        )
        if (
            self.config.alert_on_conformal_breach
            and ck_limit is not None
            and metrics.conformal_deadline_rounds is not None
            and metrics.conformal_deadline_rounds > ck_limit
        ):
            mode_tag = metrics.conformal_calibration_mode or "empirical"
            q_tag = f"q={metrics.conformal_prefactor_q:.2f}, " if metrics.conformal_prefactor_q is not None else ""
            uncal_note = (
                f" (uncalibrated T_cert={metrics.certified_deadline_rounds}r was within limit)"
                if metrics.certified_deadline_rounds <= ck_limit
                else ""
            )
            alerts.append(
                Alert(
                    level=AlertLevel.WARNING,
                    code="CONFORMAL_DEADLINE_BREACH",
                    message=(
                        f"Conformal Koopman deadline T_CK ({metrics.conformal_deadline_rounds} rounds; "
                        f"{q_tag}mode={mode_tag}) exceeds threshold of {ck_limit} rounds{uncal_note}."
                    ),
                    round_id=r_id,
                    metric_value=float(metrics.conformal_deadline_rounds),
                )
            )

        kw = metrics.eigenvector_condition_number
        if metrics.spurious_mode_warning or (
            kw is not None
            and kw >= self.config.spurious_kappa_threshold
            and metrics.lambda_2_magnitude >= self.config.spurious_lambda_2_threshold
        ):
            kw_str = f"{kw:.1f}" if kw is not None else "n/a"
            alerts.append(
                Alert(
                    level=AlertLevel.WARNING,
                    code="SPURIOUS_EIGENVALUE_WARNING",
                    message=(
                        f"Ill-conditioned Koopman eigenbasis (kappa(W)={kw_str}, |lambda_2|={metrics.lambda_2_magnitude:.4f}). "
                        f"Potential dictionary-induced spurious near-unit eigenvalue (arXiv:2610.28285 §IV-4)."
                    ),
                    round_id=r_id,
                    metric_value=float(kw) if kw is not None else metrics.lambda_2_magnitude,
                )
            )

        if (
            metrics.is_converging
            and metrics.false_consensus_risk is not None
            and metrics.false_consensus_risk >= self.config.false_consensus_threshold
        ):
            ecp_note = (
                f", ECP at Round {metrics.evidence_collapse_round}"
                if metrics.evidence_collapse_round is not None
                else ""
            )
            alerts.append(
                Alert(
                    level=AlertLevel.WARNING,
                    code="FALSE_CONSENSUS_RISK",
                    message=(
                        f"Elevated false-consensus risk ({metrics.false_consensus_risk:.2f} >= "
                        f"{self.config.false_consensus_threshold:.2f}{ecp_note}): contractive convergence "
                        f"driven by ungrounded echo assimilation (arXiv:2612.03780)."
                    ),
                    round_id=r_id,
                    metric_value=float(metrics.false_consensus_risk),
                )
            )

        limit = min(self.config.orthogonal_persistence_rounds, self.config.rogue_persistence_rounds)
        sig_ok = (not self.config.require_statistical_significance) or metrics.is_statistically_orthogonal
        if self.history and limit > 1 and sig_ok:
            streak = 1
            current_ortho = metrics.orthogonal_agent_detected or metrics.rogue_agent_detected
            for past in reversed(self.history):
                past_ortho = past.orthogonal_agent_detected or past.rogue_agent_detected
                if past_ortho == current_ortho:
                    streak += 1
                else:
                    break
            if streak >= limit:
                sig_tag = ""
                if metrics.orthogonal_z_score > 0.0:
                    sig_label = "significant" if metrics.is_statistically_orthogonal else "nominal"
                    sig_tag = f" [MAD Z={metrics.orthogonal_z_score:.2f}, {sig_label}]"
                alerts.append(
                    Alert(
                        level=AlertLevel.WARNING,
                        code="ORTHOGONAL_PERSISTENCE",
                        message=(
                            f"Agent '{current_ortho}' flagged as orthogonal for {streak} "
                            f"consecutive rounds{sig_tag}. Sustained transverse divergence detected."
                        ),
                        round_id=r_id,
                    )
                )
                alerts.append(
                    Alert(
                        level=AlertLevel.WARNING,
                        code="PERSISTENT_ROGUE",
                        message=(
                            f"Agent '{current_ortho}' flagged as rogue for {streak} "
                            f"consecutive rounds{sig_tag}. Sustained divergence detected."
                        ),
                        round_id=r_id,
                    )
                )

        if self.config.alert_on_helmholtz_caution and metrics.helmholtz_caution_flags:
            sev_map = {
                "critical": AlertLevel.CRITICAL,
                "warning": AlertLevel.WARNING,
                "info": AlertLevel.INFO,
            }
            for flag in metrics.helmholtz_caution_flags:
                if not isinstance(flag, dict):
                    continue
                code = str(flag.get("code") or "HELMHOLTZ_CAUTION")
                lvl = sev_map.get(str(flag.get("severity") or "warning").lower(), AlertLevel.WARNING)
                msg = str(flag.get("message") or flag.get("title") or code)
                val = flag.get("metric_value")
                alerts.append(
                    Alert(
                        level=lvl,
                        code=code,
                        message=msg,
                        round_id=r_id,
                        metric_value=float(val) if val is not None else None,
                    )
                )

        if self.config.alert_on_adaptive_regime and metrics.adaptive_severity in ("advisory", "critical"):
            lvl = AlertLevel.CRITICAL if metrics.adaptive_severity == "critical" else AlertLevel.WARNING
            code = metrics.adaptive_regime or "ADAPTIVE_REGIME_RISK"
            p_tag = (
                f" [conformal p={metrics.adaptive_conformal_p:.3f}]"
                if metrics.adaptive_conformal_p is not None
                else ""
            )
            msg = f"{metrics.adaptive_reason or code}{p_tag}"
            alerts.append(
                Alert(
                    level=lvl,
                    code=code,
                    message=msg,
                    round_id=r_id,
                    metric_value=metrics.adaptive_conformal_p,
                )
            )

        self.history.append(metrics)
        return alerts
