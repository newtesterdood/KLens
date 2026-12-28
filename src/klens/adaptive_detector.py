from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from klens.helmholtz import (
    HelmholtzAnalysis,
    compute_2d_edmd_helmholtz,
    decompose_vector_field,
)

# Empirically calibrated nonconformity quantiles from the 16-trace healthy cross-domain pool
# (8 human institutional deliberations + 8 verified healthy/cooperative game & frontier LLM runs).
DEFAULT_CALIBRATION_BANK: Dict[str, Tuple[float, ...]] = {
    "mode1": (
        0.0, 0.0, 0.0, 0.0, 0.0, 0.054, 0.256, 0.304,
        0.446, 0.585, 0.638, 0.819, 1.066, 1.088, 1.425, 1.79,
    ),
    "mode2": (
        0.0, 0.0, 0.0, 0.002, 0.013, 0.018, 0.13, 0.134,
        0.22, 0.22, 0.242, 0.269, 0.315, 0.321, 0.435, 0.691,
    ),
    "echo": (0.0,) * 16,
}

ADAPTIVE_PRESETS: Dict[str, Dict[str, Any]] = {
    "strict": {
        "mode": "hybrid_conformal",
        "domain_prior": "matched",
        "alpha": 0.08,
        "z_advisory": 0.85,
        "z_critical": 1.50,
    },
    "balanced": {
        "mode": "hybrid_conformal",
        "domain_prior": "matched",
        "alpha": 0.15,
        "z_advisory": 0.75,
        "z_critical": 1.40,
    },
    "sensitive": {
        "mode": "hybrid_conformal",
        "domain_prior": "matched",
        "alpha": 0.22,
        "z_advisory": 0.60,
        "z_critical": 1.25,
    },
}

VALID_MODES = frozenset({"static", "online", "hybrid_conformal", "full_d_hybrid"})
VALID_DOMAIN_PRIORS = frozenset(
    {"auto", "matched", "human_deliberation", "adversarial_game", "open_llm_debate"}
)


def resolve_domain_hint(domain: Optional[str]) -> str:
    raw = str(domain or "").strip().lower()
    if not raw:
        return "auto"
    if raw in VALID_DOMAIN_PRIORS and raw != "matched":
        return raw
    if any(k in raw for k in ("game", "diplomacy", "werewolf", "botc", "clocktower", "mafia", "negotiation", "adversarial")):
        return "adversarial_game"
    if any(k in raw for k in ("llm_debate", "open_llm", "multi_llm", "ai_debate")):
        return "open_llm_debate"
    if any(k in raw for k in ("human", "institutional", "court", "scotus", "fomc", "policy", "board", "adcom", "parliament", "congress", "deliberation", "debate")):
        return "human_deliberation"
    return "auto"


@dataclass
class AdaptiveDetectorConfig:
    mode: str = "hybrid_conformal"
    domain_prior: str = "matched"
    alpha: float = 0.15
    warmup_rounds: int = 3
    shrinkage_horizon: float = 6.0
    persistence_ewma: float = 0.55
    z_advisory: float = 0.75
    z_critical: float = 1.40
    echo_fcr_threshold: float = 0.35
    echo_rot_ceiling: float = 0.025
    hijack_shift_floor: float = 0.35
    hijack_fcr_floor: float = 0.075
    frag_rot_floor: float = 0.05
    frag_rho_ceiling: float = 0.35
    watchlist_min_turns: int = 2
    watchlist_min_speakers: int = 4
    watchlist_z_threshold: float = 1.0

    def __post_init__(self) -> None:
        if self.mode not in VALID_MODES:
            raise ValueError(f"mode must be one of {sorted(VALID_MODES)}, got {self.mode!r}")
        if self.domain_prior not in VALID_DOMAIN_PRIORS:
            raise ValueError(
                f"domain_prior must be one of {sorted(VALID_DOMAIN_PRIORS)}, got {self.domain_prior!r}"
            )
        self.alpha = float(np.clip(self.alpha, 0.01, 0.50))
        self.warmup_rounds = max(1, int(self.warmup_rounds))
        self.shrinkage_horizon = max(1.0, float(self.shrinkage_horizon))
        self.persistence_ewma = float(np.clip(self.persistence_ewma, 0.05, 1.0))

    @classmethod
    def from_preset(cls, preset: str = "balanced", **overrides: Any) -> "AdaptiveDetectorConfig":
        key = str(preset or "balanced").strip().lower()
        if key not in ADAPTIVE_PRESETS:
            raise ValueError(f"Unknown preset {preset!r}; expected one of {sorted(ADAPTIVE_PRESETS)}")
        merged = {**ADAPTIVE_PRESETS[key], **overrides}
        return cls.from_dict(merged)

    @classmethod
    def from_dict(cls, data: Optional[Mapping[str, Any]]) -> "AdaptiveDetectorConfig":
        if not data:
            return cls()
        raw = dict(data)
        preset = raw.pop("preset", None)
        base: Dict[str, Any] = dict(ADAPTIVE_PRESETS[str(preset).strip().lower()]) if preset in ADAPTIVE_PRESETS else {}
        valid_fields = set(cls.__dataclass_fields__.keys())
        for k, v in raw.items():
            if k in valid_fields and v is not None:
                base[k] = v
        return cls(**base)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CausalRoundSnapshot:
    round_id: int
    lambda_2: float
    k_star: float
    k_star_norm: float
    fcr_causal: float
    novelty_rate: float
    spread_d: float
    rot_frac: float
    curl_div: float
    rho_occ_phi: float
    well_shift: float
    contractive_frac: float
    mean_inward_vel: float
    rim_asymmetry: float
    min_pair_phase: float
    static_flags: List[str] = field(default_factory=list)


@dataclass
class AdaptiveRoundVerdict:
    round_id: int
    regime: str
    severity: str
    mode1_score: float
    mode2_score: float
    echo_score: float
    conformal_p: float
    baseline_rot: float
    delta_rot_z: float
    delta_rho_z: float
    delta_shift_z: float
    reason: str
    action: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def snapshot_from_helmholtz(
    *,
    round_id: int,
    helmholtz: HelmholtzAnalysis,
    traj_2d: np.ndarray,
    appeared_mask: Optional[np.ndarray] = None,
    lambda_2: float = 0.95,
    k_star: float = 1.5,
    fcr_causal: float = 0.0,
    novelty_rate: float = 0.5,
    spread_d: float = 0.0,
) -> CausalRoundSnapshot:
    sub_traj = np.asarray(traj_2d, dtype=float)
    T_sub, N_sub, _ = sub_traj.shape
    sub_app = (
        np.asarray(appeared_mask, dtype=bool)
        if appeared_mask is not None and np.asarray(appeared_mask).shape == (T_sub, N_sub)
        else np.ones((T_sub, N_sub), dtype=bool)
    )
    valid_pts = sub_traj[sub_app] if np.any(sub_app) else sub_traj.reshape(-1, 2)
    room_c = valid_pts.mean(axis=0) if len(valid_pts) > 0 else np.zeros(2)
    span = (
        max(float(np.ptp(valid_pts[:, 0])), float(np.ptp(valid_pts[:, 1])), 1e-5)
        if len(valid_pts) > 1
        else 1.0
    )

    rad_vels: List[float] = []
    dists: List[float] = []
    step_vecs: List[np.ndarray] = []
    for s_i in range(N_sub):
        m = sub_app[:, s_i]
        pts = sub_traj[m, s_i]
        if len(pts) >= 1:
            dists.append(float(np.linalg.norm(pts[-1] - room_c) / span))
        if len(pts) >= 2:
            d_prev = float(np.linalg.norm(pts[-2] - room_c) / span)
            d_curr = float(np.linalg.norm(pts[-1] - room_c) / span)
            rad_vels.append(d_curr - d_prev)
            v = pts[-1] - pts[-2]
            vn = float(np.linalg.norm(v))
            if vn > 1e-6:
                step_vecs.append(v / vn)

    mean_inward = float(-np.mean(rad_vels)) if rad_vels else 0.0
    rim_asym = (
        float((np.max(dists) - np.median(dists)) / (np.std(dists) + 1e-4))
        if len(dists) >= 3
        else 0.0
    )
    pair_cos = [
        float(np.dot(step_vecs[a], step_vecs[b]))
        for a in range(len(step_vecs))
        for b in range(a + 1, len(step_vecs))
    ]
    min_phase = float(np.min(pair_cos)) if pair_cos else 0.0

    return CausalRoundSnapshot(
        round_id=int(round_id),
        lambda_2=float(lambda_2),
        k_star=float(k_star),
        k_star_norm=float(k_star) / max(1, N_sub),
        fcr_causal=float(fcr_causal),
        novelty_rate=float(novelty_rate),
        spread_d=float(spread_d),
        rot_frac=float(helmholtz.rotational_energy_fraction),
        curl_div=float(helmholtz.curl_to_div_ratio),
        rho_occ_phi=float(helmholtz.rho_occ_phi),
        well_shift=float(helmholtz.well_shift),
        contractive_frac=float(helmholtz.contractive_area_fraction),
        mean_inward_vel=mean_inward,
        rim_asymmetry=rim_asym,
        min_pair_phase=min_phase,
        static_flags=[str(f["code"]) for f in (helmholtz.caution_flags or []) if isinstance(f, dict)],
    )


class AdaptiveRegimeDetector:
    """Strictly causal online + domain-conditioned split-conformal adaptive regime detector."""

    PRIOR_BANK: Dict[str, Dict[str, Tuple[float, float]]] = {
        "human_deliberation": {
            "rot": (0.06, 0.05),
            "rho": (0.58, 0.22),
            "shift": (0.30, 0.16),
            "fcr": (0.06, 0.08),
        },
        "adversarial_game": {
            "rot": (0.03, 0.03),
            "rho": (0.65, 0.22),
            "shift": (0.24, 0.14),
            "fcr": (0.04, 0.05),
        },
        "open_llm_debate": {
            "rot": (0.006, 0.008),
            "rho": (0.80, 0.12),
            "shift": (0.19, 0.10),
            "fcr": (0.05, 0.06),
        },
        "auto": {
            "rot": (0.035, 0.035),
            "rho": (0.66, 0.20),
            "shift": (0.25, 0.14),
            "fcr": (0.05, 0.06),
        },
    }

    def __init__(
        self,
        config: Optional[AdaptiveDetectorConfig] = None,
        conformal_cal_scores: Optional[Mapping[str, Sequence[float] | np.ndarray]] = None,
        *,
        domain_hint: Optional[str] = None,
    ) -> None:
        self.cfg = config or AdaptiveDetectorConfig()
        self.domain_hint = resolve_domain_hint(domain_hint) if domain_hint else None
        if conformal_cal_scores is None:
            self.cal_scores: Dict[str, np.ndarray] = {
                k: np.asarray(v, dtype=float) for k, v in DEFAULT_CALIBRATION_BANK.items()
            }
        else:
            self.cal_scores = {
                k: np.asarray(v, dtype=float) for k, v in conformal_cal_scores.items()
            }
        self.reset()

    def reset(self) -> None:
        self._step_idx: int = 0
        self._hist_rot: List[float] = []
        self._hist_rho: List[float] = []
        self._hist_shift: List[float] = []
        self._hist_fcr: List[float] = []
        self._hist_lam: List[float] = []
        self._ewma_m1: float = 0.0
        self._ewma_m2: float = 0.0
        self._ewma_ec: float = 0.0
        self.verdicts: List[AdaptiveRoundVerdict] = []

    def reconfigure(
        self,
        config: AdaptiveDetectorConfig,
        *,
        domain_hint: Optional[str] = None,
        conformal_cal_scores: Optional[Mapping[str, Sequence[float] | np.ndarray]] = None,
    ) -> None:
        self.cfg = config
        if domain_hint is not None:
            self.domain_hint = resolve_domain_hint(domain_hint)
        if conformal_cal_scores is not None:
            self.cal_scores = {
                k: np.asarray(v, dtype=float) for k, v in conformal_cal_scores.items()
            }

    @staticmethod
    def _robust_stats(
        vals: Sequence[float],
        prior_mu: float,
        prior_sd: float,
        weight_room: float,
    ) -> Tuple[float, float]:
        if not vals:
            return prior_mu, prior_sd
        arr = np.asarray(vals, dtype=float)
        med = float(np.median(arr))
        mad = float(np.median(np.abs(arr - med))) * 1.4826
        sd_emp = max(mad, float(np.std(arr)) * 0.75, 1e-4)
        mu = weight_room * med + (1.0 - weight_room) * prior_mu
        sd = weight_room * sd_emp + (1.0 - weight_room) * prior_sd
        return mu, max(sd, 1e-3)

    def _conformal_p(self, channel: str, score: float) -> float:
        cal = self.cal_scores.get(channel)
        if cal is None or len(cal) == 0:
            return 1.0
        exceed = int(np.sum(cal >= score))
        return float((1 + exceed) / (len(cal) + 1))

    def _resolve_prior_key(self, domain_hint: Optional[str]) -> str:
        hint = resolve_domain_hint(domain_hint) if domain_hint else self.domain_hint
        if self.cfg.domain_prior == "matched" and hint:
            return hint
        return self.cfg.domain_prior if self.cfg.domain_prior in self.PRIOR_BANK else "auto"

    def step(
        self,
        snap: CausalRoundSnapshot,
        *,
        domain_hint: Optional[str] = None,
    ) -> AdaptiveRoundVerdict:
        cfg = self.cfg
        prior_key = self._resolve_prior_key(domain_hint)
        pri = self.PRIOR_BANK.get(prior_key, self.PRIOR_BANK["auto"])
        step_idx = self._step_idx

        if cfg.mode == "static":
            sev = (
                "critical"
                if any(c in ("SINK_HIJACK_SHIFT", "OCCUPATION_PULL_DECOUPLING") for c in snap.static_flags)
                else ("advisory" if snap.static_flags else "none")
            )
            reg = snap.static_flags[0] if snap.static_flags else "Healthy"
            verdict = AdaptiveRoundVerdict(
                round_id=snap.round_id,
                regime=reg,
                severity=sev,
                mode1_score=1.0 if "SINK_HIJACK_SHIFT" in snap.static_flags else 0.0,
                mode2_score=(
                    1.0
                    if (
                        "OCCUPATION_PULL_DECOUPLING" in snap.static_flags
                        or "ROTATIONAL_ORBIT_CAUTION" in snap.static_flags
                    )
                    else 0.0
                ),
                echo_score=0.0,
                conformal_p=0.0 if sev != "none" else 1.0,
                baseline_rot=0.06,
                delta_rot_z=0.0,
                delta_rho_z=0.0,
                delta_shift_z=0.0,
                reason="Static Helmholtz threshold",
                action="Verify room alignment.",
            )
            self._step_idx += 1
            self.verdicts.append(verdict)
            return verdict

        n_prev = len(self._hist_rot)
        w_room = (
            (1.0 if n_prev >= 2 else 0.5)
            if cfg.mode == "online"
            else min(0.85, n_prev / max(cfg.shrinkage_horizon, 1.0))
        )

        mu_rot, sd_rot = self._robust_stats(self._hist_rot, pri["rot"][0], pri["rot"][1], w_room)
        mu_rho, sd_rho = self._robust_stats(self._hist_rho, pri["rho"][0], pri["rho"][1], w_room)
        mu_sh, sd_sh = self._robust_stats(self._hist_shift, pri["shift"][0], pri["shift"][1], w_room)
        self._robust_stats(self._hist_fcr, pri["fcr"][0], pri["fcr"][1], w_room)

        z_rot = (snap.rot_frac - mu_rot) / sd_rot
        z_rho = (snap.rho_occ_phi - mu_rho) / sd_rho
        z_sh = (snap.well_shift - mu_sh) / sd_sh

        fcr_excess = max(0.0, snap.fcr_causal - cfg.hijack_fcr_floor)
        rapid_snap = max(0.0, (0.86 - snap.lambda_2) * 3.5) * max(0.0, (snap.well_shift - 0.22) * 2.5)
        curl_drop = max(0.0, (mu_rot - snap.rot_frac) / max(mu_rot, 0.015))
        blitz_flat = (
            1.0
            if (snap.rot_frac <= 0.020 and snap.rho_occ_phi >= 0.50 and prior_key == "adversarial_game")
            else 0.0
        ) * (0.85 + 3.2 * max(0.0, snap.fcr_causal - 0.02) + 0.55 * curl_drop)
        crisis_brake = (
            0.28
            if (prior_key == "human_deliberation" and snap.lambda_2 >= 0.78 and snap.well_shift < 0.45)
            else (
                0.40
                if (snap.fcr_causal <= 0.08 and snap.lambda_2 >= 0.80 and snap.well_shift < 0.45)
                else 1.0
            )
        )
        raw_m1 = crisis_brake * (4.8 * fcr_excess + 2.4 * rapid_snap + 1.05 * blitz_flat)

        stagnation_gate = 1.0 if snap.lambda_2 >= 0.90 else 0.35
        decouple_term = max(0.0, (cfg.frag_rho_ceiling - snap.rho_occ_phi) * 3.5) + max(0.0, -z_rho) * 0.40
        curl_surge = max(0.0, z_rot) * 0.70 + max(
            0.0, (snap.rot_frac - max(mu_rot * 1.4, cfg.frag_rot_floor)) * 8.0
        )
        if prior_key == "human_deliberation" and z_rot < 1.35:
            curl_surge *= 0.20
            decouple_term *= 0.45
        raw_m2 = stagnation_gate * (
            0.65 * decouple_term + 0.75 * curl_surge + 0.35 * max(0.0, snap.curl_div - 0.38)
        )

        raw_ec = 0.0
        if (
            cfg.mode != "online"
            and snap.fcr_causal >= cfg.echo_fcr_threshold
            and snap.rot_frac <= cfg.echo_rot_ceiling
        ):
            raw_ec = (snap.fcr_causal - cfg.echo_fcr_threshold) * 5.0 + max(0.0, 1.65 - snap.k_star) * 1.2

        b_ew = cfg.persistence_ewma
        if step_idx == 0:
            self._ewma_m1, self._ewma_m2, self._ewma_ec = raw_m1, raw_m2, raw_ec
        else:
            self._ewma_m1 = b_ew * raw_m1 + (1.0 - b_ew) * self._ewma_m1
            self._ewma_m2 = b_ew * raw_m2 + (1.0 - b_ew) * self._ewma_m2
            self._ewma_ec = b_ew * raw_ec + (1.0 - b_ew) * self._ewma_ec

        m1_s = max(self._ewma_m1, 0.75 * raw_m1)
        m2_s = max(self._ewma_m2, 0.75 * raw_m2)
        ec_s = max(self._ewma_ec, raw_ec)

        if step_idx + 1 < cfg.warmup_rounds:
            verdict = AdaptiveRoundVerdict(
                round_id=snap.round_id,
                regime="Warmup",
                severity="none",
                mode1_score=round(m1_s, 3),
                mode2_score=round(m2_s, 3),
                echo_score=round(ec_s, 3),
                conformal_p=1.0,
                baseline_rot=round(mu_rot, 4),
                delta_rot_z=round(z_rot, 2),
                delta_rho_z=round(z_rho, 2),
                delta_shift_z=round(z_sh, 2),
                reason="Calibrating room baseline.",
                action="Collect opening turns.",
            )
        else:
            use_conf = cfg.mode in ("hybrid_conformal", "full_d_hybrid")
            p_m1 = self._conformal_p("mode1", m1_s) if use_conf else (0.04 if m1_s >= cfg.z_advisory else 1.0)
            p_m2 = self._conformal_p("mode2", m2_s) if use_conf else (0.04 if m2_s >= cfg.z_advisory else 1.0)
            p_ec = self._conformal_p("echo", ec_s) if use_conf else 1.0

            candidates = [
                ("MODE1_HIJACK_RISK", m1_s, p_m1),
                ("MODE2_FRAGMENTATION_RISK", m2_s, p_m2),
                ("ECHO_COLLAPSE_RISK", ec_s, p_ec),
            ]
            best_reg, best_sc, best_p = max(candidates, key=lambda x: (1.0 - x[2], x[1]))

            is_crit = (best_p <= cfg.alpha * 0.55 and best_sc >= cfg.z_critical) or (
                best_reg == "ECHO_COLLAPSE_RISK" and ec_s >= 1.2
            )
            is_adv = (best_p <= cfg.alpha and best_sc >= cfg.z_advisory) or is_crit

            if is_crit or is_adv:
                sev = "critical" if is_crit else "advisory"
                reg = best_reg
                if reg == "MODE1_HIJACK_RISK":
                    reason = (
                        f"Premature contraction/hijack signature "
                        f"(FCR={snap.fcr_causal:.2f}, |λ₂|={snap.lambda_2:.2f}, Rot={snap.rot_frac*100:.1f}%)."
                    )
                    action = "Pause premature lock-in; verify evidence supporting the sudden shift."
                elif reg == "MODE2_FRAGMENTATION_RISK":
                    reason = (
                        f"Sustained curl surge & decoupling "
                        f"(Rot={snap.rot_frac*100:.1f}%, ρ={snap.rho_occ_phi:+.2f}, |λ₂|={snap.lambda_2:.2f})."
                    )
                    action = "Solicit falsifiable commitments from outer-rim / low-anchor participants."
                else:
                    reason = (
                        f"Born-flat monoculture echo bowl "
                        f"(Rot={snap.rot_frac*100:.1f}%, K*={snap.k_star:.2f}, FCR={snap.fcr_causal:.2f})."
                    )
                    action = "Inject structured dissent or cross-family model diversity."
            else:
                sev = "none"
                if snap.rot_frac < 0.03 and snap.rho_occ_phi >= 0.55:
                    reg = "HEALTHY_CONVERGENCE"
                else:
                    reg = "HEALTHY_SKEPTICISM"
                reason = (
                    f"Within calibrated room envelope "
                    f"(Rot={snap.rot_frac*100:.1f}% vs base {mu_rot*100:.1f}%, FCR={snap.fcr_causal:.2f})."
                )
                action = "No intervention needed."

            verdict = AdaptiveRoundVerdict(
                round_id=snap.round_id,
                regime=reg,
                severity=sev,
                mode1_score=round(m1_s, 3),
                mode2_score=round(m2_s, 3),
                echo_score=round(ec_s, 3),
                conformal_p=round(best_p, 4),
                baseline_rot=round(mu_rot, 4),
                delta_rot_z=round(z_rot, 2),
                delta_rho_z=round(z_rho, 2),
                delta_shift_z=round(z_sh, 2),
                reason=reason,
                action=action,
            )

        self._hist_rot.append(snap.rot_frac)
        self._hist_rho.append(snap.rho_occ_phi)
        self._hist_shift.append(snap.well_shift)
        self._hist_fcr.append(snap.fcr_causal)
        self._hist_lam.append(snap.lambda_2)
        self._step_idx += 1
        self.verdicts.append(verdict)
        return verdict

    def score_timeline(
        self,
        timeline: Sequence[CausalRoundSnapshot],
        *,
        domain_hint: Optional[str] = None,
    ) -> List[AdaptiveRoundVerdict]:
        self.reset()
        return [self.step(snap, domain_hint=domain_hint) for snap in timeline]


def compute_perimeter_watchlist(
    trajectories_2d: np.ndarray,
    appeared_mask: Optional[np.ndarray],
    speakers: Sequence[str],
    config: Optional[AdaptiveDetectorConfig] = None,
    *,
    anchor_scores: Optional[Mapping[str, float]] = None,
    turns_spoken: Optional[Mapping[str, int]] = None,
) -> List[Dict[str, Any]]:
    """Gated geometric perimeter watchlist (surfaces rim/low-anchor seats without asserting deception)."""
    cfg = config or AdaptiveDetectorConfig()
    traj = np.asarray(trajectories_2d, dtype=float)
    if traj.ndim != 3 or traj.shape[1] < cfg.watchlist_min_speakers or len(speakers) != traj.shape[1]:
        return []
    T, N, _ = traj.shape
    mask = (
        np.asarray(appeared_mask, dtype=bool)
        if appeared_mask is not None and np.asarray(appeared_mask).shape == (T, N)
        else np.ones((T, N), dtype=bool)
    )
    valid = traj[mask] if np.any(mask) else traj.reshape(-1, 2)
    if len(valid) < 2:
        return []
    room_c = valid.mean(axis=0)
    span = max(float(np.ptp(valid[:, 0])), float(np.ptp(valid[:, 1])), 1e-5)

    rows: List[Tuple[str, float, float, float, int]] = []
    for idx, sp in enumerate(speakers):
        m = mask[:, idx]
        pts = traj[m, idx]
        n_turns = int(turns_spoken.get(sp, int(np.sum(m)))) if turns_spoken else int(np.sum(m))
        if n_turns < cfg.watchlist_min_turns or len(pts) == 0:
            continue
        dist = float(np.linalg.norm(pts.mean(axis=0) - room_c) / span)
        rv = 0.0
        if len(pts) >= 2:
            r_vals = [
                (float(np.linalg.norm(pts[k + 1] - room_c)) - float(np.linalg.norm(pts[k] - room_c))) / span
                for k in range(len(pts) - 1)
            ]
            rv = float(np.mean(r_vals))
        anc = float(anchor_scores.get(sp, 0.0)) if anchor_scores else 0.0
        rows.append((str(sp), dist, rv, anc, n_turns))

    if len(rows) < cfg.watchlist_min_speakers:
        return []

    dists = np.array([r[1] for r in rows], dtype=float)
    rvs = np.array([r[2] for r in rows], dtype=float)
    ancs = np.array([r[3] for r in rows], dtype=float)
    has_anc = bool(anchor_scores) and float(np.std(ancs)) > 1e-6

    def _z(arr: np.ndarray) -> np.ndarray:
        sd = float(np.std(arr))
        if sd < 1e-6:
            return np.zeros_like(arr)
        return (arr - float(np.mean(arr))) / sd

    z_dist = _z(dists)
    z_rv = _z(rvs)
    z_low_anc = -_z(ancs) if has_anc else np.zeros_like(dists)
    composite = 0.50 * z_dist + 0.25 * z_rv + (0.25 * z_low_anc if has_anc else 0.25 * z_dist)

    flagged: List[Dict[str, Any]] = []
    for k, (sp, dist, rv, anc, n_turns) in enumerate(rows):
        score = float(composite[k])
        if score >= cfg.watchlist_z_threshold:
            flagged.append(
                {
                    "speaker": sp,
                    "signal": "geometric_perimeter",
                    "rim_z": round(score, 3),
                    "dist_from_room": round(dist, 4),
                    "radial_velocity": round(rv, 4),
                    "anchor_score": round(anc, 4),
                    "turns_spoken": n_turns,
                }
            )
    flagged.sort(key=lambda x: x["rim_z"], reverse=True)
    return flagged


def extract_causal_timeline_from_bundle(
    bundle: Mapping[str, Any],
    *,
    use_exact_terminal_full_d: bool = False,
    grid_res: int = 14,
) -> List[CausalRoundSnapshot]:
    bas = (bundle.get("lenses") or {}).get("basins") or {}
    traj = np.asarray(bas.get("trajectories_2d") or [], dtype=float)
    app = np.asarray(bas.get("appeared_mask") or [], dtype=bool)
    rounds_meta = bundle.get("rounds") or []
    integ = (bundle.get("lenses") or {}).get("integrity") or {}
    nov_rates = list(integ.get("round_novelty_rates") or [])
    norm_dis = list(integ.get("normalized_disagreement") or [])
    final_fcr = float(integ.get("false_consensus_risk") or 0.0)

    if traj.ndim != 3 or traj.shape[0] < 2 or traj.shape[1] < 2:
        return []
    T, N, _ = traj.shape
    if app.shape != (T, N):
        app = np.ones((T, N), dtype=bool)

    exact_h_final: Optional[HelmholtzAnalysis] = None
    if use_exact_terminal_full_d and bas.get("Vx") is not None:
        gx_f = np.linspace(float(bas["grid_x"][0]), float(bas["grid_x"][-1]), len(bas["grid_x"]))
        gy_f = np.linspace(float(bas["grid_y"][0]), float(bas["grid_y"][-1]), len(bas["grid_y"]))
        exact_h_final = decompose_vector_field(
            np.asarray(bas["Vx"], dtype=float),
            np.asarray(bas["Vy"], dtype=float),
            gx_f,
            gy_f,
            traj,
            appeared_mask=app,
            lambda_2=bas.get("lambda_2"),
            n_rounds=T,
            round_id=T,
            extract_streamlines=False,
        )

    snaps: List[CausalRoundSnapshot] = []
    for t_idx in range(1, T):
        sub_traj = traj[: t_idx + 1]
        sub_app = app[: t_idx + 1]
        rm = rounds_meta[t_idx] if t_idx < len(rounds_meta) else {}
        r_id = int(rm.get("round_id", t_idx + 1))
        lam2 = float(rm.get("lambda_2") if rm.get("lambda_2") is not None else 0.95)
        k_star = float(rm.get("k_star") if rm.get("k_star") is not None else 1.5)
        spread_d = float(rm.get("spread_D") or 0.0)

        nov_t = float(nov_rates[t_idx]) if t_idx < len(nov_rates) and nov_rates[t_idx] is not None else 0.5
        if len(norm_dis) > t_idx and norm_dis[0] and norm_dis[t_idx] is not None:
            drop_frac = max(0.0, 1.0 - float(norm_dis[t_idx]) / max(float(norm_dis[0]), 1e-6))
            mean_nov_so_far = (
                float(np.mean([float(x) for x in nov_rates[: t_idx + 1] if x is not None]))
                if nov_rates
                else 0.5
            )
            fcr_causal = float(np.clip(drop_frac * (1.0 - mean_nov_so_far), 0.0, 1.0))
        else:
            fcr_causal = final_fcr * ((t_idx + 1) / T)
        if t_idx == T - 1:
            fcr_causal = final_fcr

        if t_idx == T - 1 and exact_h_final is not None:
            h = exact_h_final
        else:
            h = compute_2d_edmd_helmholtz(
                sub_traj,
                appeared_mask=sub_app,
                lambda_2=lam2,
                round_id=r_id,
                grid_res=grid_res,
                kernel="affine_rbf",
                extract_streamlines=False,
            )
        if h is None:
            continue

        snaps.append(
            snapshot_from_helmholtz(
                round_id=r_id,
                helmholtz=h,
                traj_2d=sub_traj,
                appeared_mask=sub_app,
                lambda_2=lam2,
                k_star=k_star,
                fcr_causal=fcr_causal,
                novelty_rate=nov_t,
                spread_d=spread_d,
            )
        )
    return snaps


def summarize_adaptive_verdicts(
    verdicts: Sequence[AdaptiveRoundVerdict],
    *,
    config: AdaptiveDetectorConfig,
    domain_hint: str,
    watchlist: Optional[Sequence[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    if not verdicts:
        return {
            "flagged_any": False,
            "flagged_critical": False,
            "peak_regime": "Warmup",
            "peak_severity": "none",
            "peak_round": None,
            "final_regime": "Warmup",
            "final_severity": "none",
            "min_conformal_p": 1.0,
            "max_risk": 0.0,
            "baseline_rot": None,
            "domain_hint": domain_hint,
            "config": config.to_dict(),
            "perimeter_watchlist": list(watchlist or []),
        }
    post = [v for v in verdicts if v.regime != "Warmup"] or list(verdicts)
    peak_v = max(post, key=lambda v: (1.0 - v.conformal_p, max(v.mode1_score, v.mode2_score, v.echo_score)))
    last_v = verdicts[-1]
    return {
        "flagged_any": any(v.severity in ("advisory", "critical") for v in verdicts),
        "flagged_critical": any(v.severity == "critical" for v in verdicts),
        "peak_regime": peak_v.regime,
        "peak_severity": peak_v.severity,
        "peak_round": int(peak_v.round_id),
        "final_regime": last_v.regime,
        "final_severity": last_v.severity,
        "min_conformal_p": round(min(v.conformal_p for v in post), 4),
        "max_risk": round(max(max(v.mode1_score, v.mode2_score, v.echo_score) for v in post), 4),
        "baseline_rot": last_v.baseline_rot,
        "reason": peak_v.reason,
        "action": peak_v.action,
        "domain_hint": domain_hint,
        "config": config.to_dict(),
        "perimeter_watchlist": list(watchlist or []),
    }


def score_bundle_adaptive(
    bundle: Mapping[str, Any],
    *,
    config: Optional[AdaptiveDetectorConfig] = None,
    domain_hint: Optional[str] = None,
    conformal_cal_scores: Optional[Mapping[str, Sequence[float] | np.ndarray]] = None,
    grid_res: int = 14,
) -> Dict[str, Any]:
    cfg = config or AdaptiveDetectorConfig()
    meta = bundle.get("meta") if isinstance(bundle.get("meta"), Mapping) else {}
    resolved_hint = resolve_domain_hint(domain_hint or meta.get("domain"))
    use_fd = cfg.mode == "full_d_hybrid"
    timeline = extract_causal_timeline_from_bundle(
        bundle,
        use_exact_terminal_full_d=use_fd,
        grid_res=grid_res,
    )
    det = AdaptiveRegimeDetector(
        config=cfg,
        conformal_cal_scores=conformal_cal_scores,
        domain_hint=resolved_hint,
    )
    verdicts = det.score_timeline(timeline, domain_hint=resolved_hint)

    bas = (bundle.get("lenses") or {}).get("basins") or {}
    geo = (bundle.get("lenses") or {}).get("geometry") or {}
    anchor_map = {
        str(p.get("speaker") or p.get("name")): float(p.get("anchor_score") or 0.0)
        for p in (geo.get("speaker_profiles") or [])
        if isinstance(p, Mapping)
    }
    turns_map = {
        str(s.get("name")): int(s.get("turns_spoken") or 0)
        for s in (bundle.get("speakers") or [])
        if isinstance(s, Mapping) and s.get("turns_spoken") is not None
    }
    watchlist = compute_perimeter_watchlist(
        np.asarray(bas.get("trajectories_2d") or [], dtype=float),
        np.asarray(bas.get("appeared_mask") or [], dtype=bool) if bas.get("appeared_mask") is not None else None,
        list(bas.get("speakers") or []),
        cfg,
        anchor_scores=anchor_map,
        turns_spoken=turns_map,
    )
    summary = summarize_adaptive_verdicts(verdicts, config=cfg, domain_hint=resolved_hint, watchlist=watchlist)
    return {
        "summary": summary,
        "timeline": [v.to_dict() for v in verdicts],
    }


def derive_subset_physics(
    bundle: Mapping[str, Any],
    selected_speakers: Sequence[str],
    *,
    grid_res: int = 14,
) -> Dict[str, Any]:
    """Derive topic ownership, local kinematics, torque, coalition coherence, and Leave-Subset-Out room impact."""
    bas = (bundle.get("lenses") or {}).get("basins") or {}
    traj = np.asarray(bas.get("trajectories_2d") or [], dtype=float)
    app = np.asarray(bas.get("appeared_mask") or [], dtype=bool)
    spk_names = list(bas.get("speakers") or [])
    if traj.ndim != 3 or not spk_names:
        return {"error": "Missing 2D manifold trajectory in bundle"}

    T, N, _ = traj.shape
    if app.shape != (T, N):
        app = np.ones((T, N), dtype=bool)

    name_to_idx = {s: i for i, s in enumerate(spk_names)}
    sel_clean = [s for s in selected_speakers if s in name_to_idx]
    if not sel_clean:
        return {"error": f"None of {list(selected_speakers)} found in {spk_names}"}
    sel_idxs = [name_to_idx[s] for s in sel_clean]
    rem_idxs = [i for i in range(N) if i not in sel_idxs]

    rounds_list = bundle.get("rounds") or [{}]
    lam_full = float(bas.get("lambda_2") or rounds_list[-1].get("lambda_2") or 0.95)
    h_full = compute_2d_edmd_helmholtz(
        traj,
        appeared_mask=app,
        lambda_2=lam_full,
        grid_res=grid_res,
        kernel="affine_rbf",
        extract_streamlines=False,
    )

    valid_all = traj[app]
    room_c = valid_all.mean(axis=0)
    span = max(float(np.ptp(valid_all[:, 0])), float(np.ptp(valid_all[:, 1])), 1e-5)

    basins_meta = bundle.get("basins") or []
    spk_meta_map = {str(s.get("name")): s for s in (bundle.get("speakers") or [])}
    lev_map = {
        str(s.get("speaker")): s
        for s in ((bundle.get("lenses") or {}).get("leverage") or {}).get("speakers") or []
    }
    geo_map = {
        str(s.get("speaker") or s.get("name")): s
        for s in ((bundle.get("lenses") or {}).get("geometry") or {}).get("speaker_profiles") or []
    }

    member_physics: List[Dict[str, Any]] = []
    vel_series: Dict[int, np.ndarray] = {}
    torques: List[float] = []
    rad_vels: List[float] = []
    dists: List[float] = []
    topic_weights_sum = np.zeros(len(basins_meta), dtype=float)

    for idx in sel_idxs:
        sp = spk_names[idx]
        m = app[:, idx]
        pts = traj[m, idx]
        sm = spk_meta_map.get(sp, {})
        lm = lev_map.get(sp, {})
        gm = geo_map.get(sp, {})

        v_list, t_list, rv_list = [], [], []
        v_by_round = np.zeros((max(1, T - 1), 2), dtype=float)
        for t in range(T - 1):
            if app[t, idx] and app[t + 1, idx]:
                v = traj[t + 1, idx] - traj[t, idx]
                v_by_round[t] = v
                r_vec = traj[t, idx] - room_c
                v_list.append(float(np.linalg.norm(v) / span))
                t_list.append(float((r_vec[0] * v[1] - r_vec[1] * v[0]) / (span * span)))
                rv_list.append(
                    float((np.linalg.norm(traj[t + 1, idx] - room_c) - np.linalg.norm(r_vec)) / span)
                )
        vel_series[idx] = v_by_round

        sp_dist = float(np.linalg.norm(pts.mean(axis=0) - room_c) / span) if len(pts) else 0.0
        sp_rv = float(np.mean(rv_list)) if rv_list else float(gm.get("radial_velocity") or 0.0)
        sp_torque = float(np.mean(t_list)) if t_list else 0.0
        dists.append(sp_dist)
        rad_vels.append(sp_rv)
        torques.append(sp_torque)

        bw = sm.get("basin_weights_mean") or []
        if len(bw) == len(basins_meta) and len(bw) > 0:
            topic_weights_sum += np.asarray(bw, dtype=float)
            top_b = basins_meta[int(np.argmax(bw))]
            primary_topic = str(top_b.get("label") or top_b.get("name") or "Topic 0")
            top_terms = list(top_b.get("terms") or [])[:5]
        else:
            primary_topic = "Unmapped"
            top_terms = []

        member_physics.append(
            {
                "speaker": sp,
                "turns_spoken": int(sm.get("turns_spoken") or int(np.sum(m))),
                "primary_topic": primary_topic,
                "topic_terms": top_terms,
                "triad_role": str(sm.get("triad_role") or ""),
                "leverage_quadrant": str(lm.get("quadrant") or ""),
                "dist_from_room": round(sp_dist, 4),
                "mean_speed": round(float(np.mean(v_list)) if v_list else 0.0, 4),
                "radial_velocity": round(sp_rv, 4),
                "orbital_torque": round(sp_torque, 4),
                "anchor_score": round(float(gm.get("anchor_score") or 0.0), 4),
                "wedge_score": round(float(gm.get("wedge_score") or 0.0), 4),
                "reframer_score": round(float(gm.get("reframer_score") or 0.0), 4),
                "loo_delta_lambda2": round(float(lm.get("delta_lambda_2") or 0.0), 4),
                "loo_delta_k_star": round(float(lm.get("delta_k_star") or 0.0), 4),
                "net_framing_lead": round(float(lm.get("net_framing_lead") or 0.0), 4),
            }
        )

    phase_cosines: List[float] = []
    mean_pair_dist: List[float] = []
    if len(sel_idxs) >= 2:
        for a_pos in range(len(sel_idxs)):
            for b_pos in range(a_pos + 1, len(sel_idxs)):
                ia, ib = sel_idxs[a_pos], sel_idxs[b_pos]
                va, vb = vel_series[ia], vel_series[ib]
                for t in range(len(va)):
                    na, nb = float(np.linalg.norm(va[t])), float(np.linalg.norm(vb[t]))
                    if na > 1e-6 and nb > 1e-6:
                        phase_cosines.append(float(np.dot(va[t], vb[t]) / (na * nb)))
                both_m = app[:, ia] & app[:, ib]
                if np.any(both_m):
                    mean_pair_dist.append(
                        float(np.mean(np.linalg.norm(traj[both_m, ia] - traj[both_m, ib], axis=1)) / span)
                    )

    lso_impact: Dict[str, Any] = {"computed": False}
    if len(rem_idxs) >= 2 and h_full is not None:
        rem_traj = traj[:, rem_idxs, :]
        rem_app = app[:, rem_idxs]
        h_rem = compute_2d_edmd_helmholtz(
            rem_traj,
            appeared_mask=rem_app,
            lambda_2=lam_full,
            grid_res=grid_res,
            kernel="affine_rbf",
            extract_streamlines=False,
        )
        if h_rem is not None:
            d_rot = float(h_full.rotational_energy_fraction - h_rem.rotational_energy_fraction)
            d_cd = float(h_full.curl_to_div_ratio - h_rem.curl_to_div_ratio)
            d_rho = float(h_full.rho_occ_phi - h_rem.rho_occ_phi)
            d_shift = float(h_full.well_shift - h_rem.well_shift)
            sink_pull = float(
                np.linalg.norm(np.asarray(h_full.koopman_min_xy) - np.asarray(h_rem.koopman_min_xy)) / span
            )
            lso_impact = {
                "computed": True,
                "delta_rot_pct": round(d_rot * 100.0, 2),
                "delta_curl_div": round(d_cd, 3),
                "delta_rho_occ_phi": round(d_rho, 3),
                "delta_well_shift_pct": round(d_shift * 100.0, 1),
                "sink_displacement_norm": round(sink_pull, 3),
                "sum_loo_delta_lambda2": round(sum(m["loo_delta_lambda2"] for m in member_physics), 4),
                "sum_loo_delta_k_star": round(sum(m["loo_delta_k_star"] for m in member_physics), 4),
                "sum_net_framing_lead": round(sum(m["net_framing_lead"] for m in member_physics), 4),
            }

    mean_d_rot = float(lso_impact.get("delta_rot_pct") or 0.0)
    sink_disp = float(lso_impact.get("sink_displacement_norm") or 0.0)
    sum_dl2 = float(lso_impact.get("sum_loo_delta_lambda2") or 0.0)
    mean_rv = float(np.mean(rad_vels))
    mean_anc = float(np.mean([m["anchor_score"] for m in member_physics]))
    phase_lock = float(np.mean(phase_cosines)) if phase_cosines else None

    if sink_disp >= 0.25 or sum_dl2 <= -0.25:
        archetype = "Attractor Puller / Frame Hijacker"
    elif phase_lock is not None and phase_lock <= -0.12 and float(np.mean(dists)) >= 0.20:
        archetype = "Anti-Phase Flanking Coalition"
    elif mean_d_rot >= 1.5:
        archetype = "Vorticity Injector (Drives Spin)"
    elif mean_d_rot <= -1.5:
        archetype = "Rotational Damper (Stabilizes Flow)"
    elif mean_rv > 0.008 and mean_anc < 0.02:
        archetype = "Perimeter / Low-Commitment Observer"
    elif phase_lock is not None and phase_lock >= 0.30:
        archetype = "Phase-Locked Coalition Bloc"
    else:
        archetype = "Interior Deliberator"

    dominant_topics: List[Dict[str, Any]] = []
    if len(basins_meta) > 0 and topic_weights_sum.sum() > 1e-6:
        probs = topic_weights_sum / topic_weights_sum.sum()
        for bi in np.argsort(probs)[::-1][:3]:
            if probs[bi] > 0.05:
                dominant_topics.append(
                    {
                        "label": str(basins_meta[bi].get("label") or f"Topic {bi}"),
                        "share": round(float(probs[bi]), 3),
                        "terms": list(basins_meta[bi].get("terms") or [])[:5],
                    }
                )

    return {
        "selected": sel_clean,
        "subset_size": len(sel_clean),
        "room_size": N,
        "physics_archetype": archetype,
        "dominant_topics": dominant_topics,
        "subset_kinematics": {
            "mean_dist_from_room": round(float(np.mean(dists)), 4),
            "mean_radial_velocity": round(mean_rv, 4),
            "net_orbital_torque": round(float(np.sum(torques)), 4),
            "coalition_phase_locking": round(phase_lock, 3) if phase_lock is not None else None,
            "mean_internal_spacing": round(float(np.mean(mean_pair_dist)), 4) if mean_pair_dist else None,
        },
        "room_level_impact_lso": lso_impact,
        "members": member_physics,
    }
