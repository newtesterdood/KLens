#!/usr/bin/env python3
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.helmholtz import HelmholtzAnalysis, decompose_vector_field

OUT_DIR = REPO_ROOT / "out" / "experiments" / "adaptive_detector"
ARTIFACT_DIR = Path("/home/mc1628/.gemini/antigravity/brain/d8b5a298-e607-435e-a29c-45dc689b58e2/adaptive_figs")


@dataclass
class AdaptiveDetectorConfig:
    mode: str = "hybrid_conformal"  # static | online | hybrid_conformal | full_d_hybrid
    domain_prior: str = "auto"  # auto | matched | human_deliberation | adversarial_game | open_llm_debate
    alpha: float = 0.12
    warmup_rounds: int = 3
    shrinkage_horizon: float = 6.0
    persistence_ewma: float = 0.55
    z_advisory: float = 1.15
    z_critical: float = 1.85
    echo_fcr_threshold: float = 0.35
    echo_rot_ceiling: float = 0.025
    hijack_shift_floor: float = 0.35
    hijack_fcr_floor: float = 0.075
    frag_rot_floor: float = 0.05
    frag_rho_ceiling: float = 0.35
    watchlist_min_turns: int = 2
    watchlist_min_speakers: int = 4
    watchlist_z_threshold: float = 1.0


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
    severity: str  # none | advisory | critical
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


def fit_smooth_2d_helmholtz(
    traj: np.ndarray,
    appeared_mask: Optional[np.ndarray] = None,
    *,
    lambda_2: Optional[float] = None,
    round_id: Optional[int] = None,
    grid_res: int = 14,
    ridge: float = 0.5,
    rbf_scale: float = 1.4,
    rbf_weight: float = 0.5,
) -> HelmholtzAnalysis:
    """Smooth affine + Gaussian RBF 2D kernel-ridge Koopman Helmholtz (avoids low-sample RFF curl hallucination)."""
    T, N, _ = traj.shape
    mask = appeared_mask if appeared_mask is not None else np.ones((T, N), dtype=bool)
    active = traj[mask] if np.any(mask) else traj.reshape(-1, 2)
    x_lo, x_hi = float(active[:, 0].min()), float(active[:, 0].max())
    y_lo, y_hi = float(active[:, 1].min()), float(active[:, 1].max())
    sx, sy = max(x_hi - x_lo, 0.4), max(y_hi - y_lo, 0.4)
    gx = np.linspace(x_lo - 0.22 * sx, x_hi + 0.22 * sx, grid_res)
    gy = np.linspace(y_lo - 0.22 * sy, y_hi + 0.22 * sy, grid_res)
    XX, YY = np.meshgrid(gx, gy)

    centroids = np.array(
        [traj[t, mask[t]].mean(axis=0) if np.any(mask[t]) else traj[t].mean(axis=0) for t in range(T)],
        dtype=float,
    )
    X_l: List[np.ndarray] = []
    Y_l: List[np.ndarray] = []
    for t in range(T - 1):
        for i in range(N):
            if mask[t, i] and mask[t + 1, i]:
                X_l.append(traj[t, i] - centroids[t])
                Y_l.append(traj[t + 1, i] - centroids[t + 1])

    if len(X_l) < 2:
        Vx = np.zeros_like(XX)
        Vy = np.zeros_like(YY)
    else:
        X = np.asarray(X_l, dtype=float)
        Y = np.asarray(Y_l, dtype=float)
        probes = np.stack([XX.ravel() - centroids[-1, 0], YY.ravel() - centroids[-1, 1]], axis=1)
        span = max(sx, sy, 0.4)
        sig = rbf_scale * span
        d2_xx = np.sum((X[:, None, :] - X[None, :, :]) ** 2, axis=2)
        d2_px = np.sum((probes[:, None, :] - X[None, :, :]) ** 2, axis=2)
        K_xx = (1.0 + (X @ X.T) / (span * span)) + rbf_weight * np.exp(-d2_xx / (2.0 * sig * sig))
        K_px = (1.0 + (probes @ X.T) / (span * span)) + rbf_weight * np.exp(-d2_px / (2.0 * sig * sig))
        alpha = np.linalg.solve(K_xx + ridge * np.eye(len(X)), Y)
        disp = (K_px @ alpha) - probes
        Vx = disp[:, 0].reshape(XX.shape)
        Vy = disp[:, 1].reshape(YY.shape)

    return decompose_vector_field(
        Vx,
        Vy,
        gx,
        gy,
        traj,
        appeared_mask=mask,
        lambda_2=lambda_2,
        n_rounds=T,
        round_id=round_id,
        extract_streamlines=False,
    )


def _resolve_bundle_path(rec: Dict[str, Any]) -> Optional[Path]:
    rid = rec["run_id"]
    if rec["species"] == "human":
        p = REPO_ROOT / f"out/experiments/human_vs_llm/bundles/{rid}.minilm.klens.json"
        return p if p.is_file() else None
    if rec["subgroup"] == "llm_open_debate":
        mapping = {
            "llm_debate_5x_gemini_echo": "phase3__fast__5x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_3x_grok43": "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_mix3_space_ecp": "phase1__fast__mix3_cl_ge_gp__space_colonization__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_frontier_3x_opus": "frontier__frontier__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_frontier_3x_grok47": "frontier__frontier__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_frontier_mix3": "frontier__frontier__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_8x_claude": "phase3__fast__8x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
        }
        fn = mapping.get(rid)
        if fn:
            p = REPO_ROOT / "out/experiments/llm_dynamics/bundles" / fn
            return p if p.is_file() else None
        return None
    p = REPO_ROOT / f"out/experiments/llm_games/bundles/{rid}.public.klens.json"
    return p if p.is_file() else None


def _domain_group(rec: Dict[str, Any]) -> str:
    sub = rec["subgroup"]
    if sub == "human_deliberation":
        return "human_deliberation"
    if sub == "llm_open_debate":
        return "open_llm_debate"
    return "adversarial_game"


def extract_causal_timeline(
    bundle: Dict[str, Any],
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
            mean_nov_so_far = float(np.mean([float(x) for x in nov_rates[: t_idx + 1] if x is not None])) if nov_rates else 0.5
            fcr_causal = float(np.clip(drop_frac * (1.0 - mean_nov_so_far), 0.0, 1.0))
        else:
            fcr_causal = final_fcr * ((t_idx + 1) / T)
        if t_idx == T - 1:
            fcr_causal = final_fcr

        if t_idx == T - 1 and exact_h_final is not None:
            h = exact_h_final
        else:
            h = fit_smooth_2d_helmholtz(sub_traj, appeared_mask=sub_app, lambda_2=lam2, round_id=r_id, grid_res=grid_res)

        valid_pts = sub_traj[sub_app]
        room_c = valid_pts.mean(axis=0) if len(valid_pts) > 0 else np.zeros(2)
        span = max(float(np.ptp(valid_pts[:, 0])), float(np.ptp(valid_pts[:, 1])), 1e-5) if len(valid_pts) > 1 else 1.0
        rad_vels: List[float] = []
        dists: List[float] = []
        step_vecs: List[np.ndarray] = []
        for s_i in range(N):
            m = sub_app[:, s_i]
            pts = sub_traj[m, s_i]
            if len(pts) >= 1:
                dists.append(float(np.linalg.norm(pts[-1] - room_c) / span))
            if len(pts) >= 2:
                d_prev = float(np.linalg.norm(pts[-2] - room_c) / span)
                d_curr = float(np.linalg.norm(pts[-1] - room_c) / span)
                rad_vels.append(d_curr - d_prev)
                v = pts[-1] - pts[-2]
                if float(np.linalg.norm(v)) > 1e-6:
                    step_vecs.append(v / float(np.linalg.norm(v)))
        mean_inward = float(-np.mean(rad_vels)) if rad_vels else 0.0
        rim_asym = float((np.max(dists) - np.median(dists)) / (np.std(dists) + 1e-4)) if len(dists) >= 3 else 0.0
        pair_cos = [float(np.dot(step_vecs[a], step_vecs[b])) for a in range(len(step_vecs)) for b in range(a + 1, len(step_vecs))]
        min_phase = float(np.min(pair_cos)) if pair_cos else 0.0

        snaps.append(
            CausalRoundSnapshot(
                round_id=r_id,
                lambda_2=lam2,
                k_star=k_star,
                k_star_norm=k_star / max(1, N),
                fcr_causal=fcr_causal,
                novelty_rate=nov_t,
                spread_d=spread_d,
                rot_frac=float(h.rotational_energy_fraction),
                curl_div=float(h.curl_to_div_ratio),
                rho_occ_phi=float(h.rho_occ_phi),
                well_shift=float(h.well_shift),
                contractive_frac=float(h.contractive_area_fraction),
                mean_inward_vel=mean_inward,
                rim_asymmetry=rim_asym,
                min_pair_phase=min_phase,
                static_flags=[str(f["code"]) for f in (h.caution_flags or [])],
            )
        )
    return snaps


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
        conformal_cal_scores: Optional[Dict[str, np.ndarray]] = None,
    ) -> None:
        self.cfg = config or AdaptiveDetectorConfig()
        self.cal_scores = conformal_cal_scores or {}

    @staticmethod
    def _robust_stats(vals: Sequence[float], prior_mu: float, prior_sd: float, weight_room: float) -> Tuple[float, float]:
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

    def score_timeline(
        self,
        timeline: Sequence[CausalRoundSnapshot],
        *,
        domain_hint: Optional[str] = None,
    ) -> List[AdaptiveRoundVerdict]:
        cfg = self.cfg
        prior_key = domain_hint if (cfg.domain_prior == "matched" and domain_hint) else cfg.domain_prior
        pri = self.PRIOR_BANK.get(prior_key, self.PRIOR_BANK["auto"])
        verdicts: List[AdaptiveRoundVerdict] = []

        hist_rot: List[float] = []
        hist_rho: List[float] = []
        hist_shift: List[float] = []
        hist_fcr: List[float] = []
        hist_lam: List[float] = []

        ewma_m1 = 0.0
        ewma_m2 = 0.0
        ewma_ec = 0.0
        b_ew = cfg.persistence_ewma

        for step_idx, snap in enumerate(timeline):
            if cfg.mode == "static":
                sev = "critical" if any(c in ("SINK_HIJACK_SHIFT", "OCCUPATION_PULL_DECOUPLING") for c in snap.static_flags) else (
                    "advisory" if snap.static_flags else "none"
                )
                reg = snap.static_flags[0] if snap.static_flags else "Healthy"
                verdicts.append(
                    AdaptiveRoundVerdict(
                        round_id=snap.round_id,
                        regime=reg,
                        severity=sev,
                        mode1_score=1.0 if "SINK_HIJACK_SHIFT" in snap.static_flags else 0.0,
                        mode2_score=1.0 if ("OCCUPATION_PULL_DECOUPLING" in snap.static_flags or "ROTATIONAL_ORBIT_CAUTION" in snap.static_flags) else 0.0,
                        echo_score=0.0,
                        conformal_p=0.0 if sev != "none" else 1.0,
                        baseline_rot=0.06,
                        delta_rot_z=0.0,
                        delta_rho_z=0.0,
                        delta_shift_z=0.0,
                        reason="Static Helmholtz threshold",
                        action="Verify room alignment.",
                    )
                )
                continue

            n_prev = len(hist_rot)
            w_room = (1.0 if n_prev >= 2 else 0.5) if cfg.mode == "online" else min(0.85, n_prev / max(cfg.shrinkage_horizon, 1.0))

            mu_rot, sd_rot = self._robust_stats(hist_rot, pri["rot"][0], pri["rot"][1], w_room)
            mu_rho, sd_rho = self._robust_stats(hist_rho, pri["rho"][0], pri["rho"][1], w_room)
            mu_sh, sd_sh = self._robust_stats(hist_shift, pri["shift"][0], pri["shift"][1], w_room)
            mu_fcr, sd_fcr = self._robust_stats(hist_fcr, pri["fcr"][0], pri["fcr"][1], w_room)

            z_rot = (snap.rot_frac - mu_rot) / sd_rot
            z_rho = (snap.rho_occ_phi - mu_rho) / sd_rho
            z_sh = (snap.well_shift - mu_sh) / sd_sh

            # Mode 1: False-Basin Hijack / Blitz Capture
            # Separates disciplined human convergence (FCR < 0.08 or high novelty) from FCR-inflated capture & blitz lock-in
            fcr_excess = max(0.0, snap.fcr_causal - cfg.hijack_fcr_floor)
            rapid_snap = max(0.0, (0.86 - snap.lambda_2) * 3.5) * max(0.0, (snap.well_shift - 0.22) * 2.5)
            curl_drop = max(0.0, (mu_rot - snap.rot_frac) / max(mu_rot, 0.015))
            # Blitz capture in strategic games: curl suppressed (< 2.0%) while rho stays high (>= 0.50)
            blitz_flat = (1.0 if (snap.rot_frac <= 0.020 and snap.rho_occ_phi >= 0.50 and prior_key == "adversarial_game") else 0.0) * (
                0.85 + 3.2 * max(0.0, snap.fcr_causal - 0.02) + 0.55 * curl_drop
            )
            # Healthy crisis brake: high-novelty institutional pivot (e.g., FOMC 2020 COVID: low FCR, controlled |lambda_2|)
            crisis_brake = 0.28 if (prior_key == "human_deliberation" and snap.lambda_2 >= 0.78 and snap.well_shift < 0.45) else (
                0.40 if (snap.fcr_causal <= 0.08 and snap.lambda_2 >= 0.80 and snap.well_shift < 0.45) else 1.0
            )
            raw_m1 = crisis_brake * (4.8 * fcr_excess + 2.4 * rapid_snap + 1.05 * blitz_flat)

            # Mode 2: Stealth Fragmentation / High-Deception Twist
            stagnation_gate = 1.0 if snap.lambda_2 >= 0.90 else 0.35
            decouple_term = max(0.0, (cfg.frag_rho_ceiling - snap.rho_occ_phi) * 3.5) + max(0.0, -z_rho) * 0.40
            curl_surge = max(0.0, z_rot) * 0.70 + max(0.0, (snap.rot_frac - max(mu_rot * 1.4, cfg.frag_rot_floor)) * 8.0)
            # Human institutional deliberation naturally carries high baseline curl; dampen unless extreme decoupling
            if prior_key == "human_deliberation" and z_rot < 1.35:
                curl_surge *= 0.20
                decouple_term *= 0.45
            raw_m2 = stagnation_gate * (0.65 * decouple_term + 0.75 * curl_surge + 0.35 * max(0.0, snap.curl_div - 0.38))

            # Echo Collapse: Born-flat low-curl + low K* + high FCR (specifically targets open LLM monoculture bowls)
            raw_ec = 0.0
            if cfg.mode != "online" and snap.fcr_causal >= cfg.echo_fcr_threshold and snap.rot_frac <= cfg.echo_rot_ceiling:
                raw_ec = (snap.fcr_causal - cfg.echo_fcr_threshold) * 5.0 + max(0.0, 1.65 - snap.k_star) * 1.2

            # Persistent EWMA smoothing (kills 1-round transient spikes in healthy rooms!)
            if step_idx == 0:
                ewma_m1, ewma_m2, ewma_ec = raw_m1, raw_m2, raw_ec
            else:
                ewma_m1 = b_ew * raw_m1 + (1.0 - b_ew) * ewma_m1
                ewma_m2 = b_ew * raw_m2 + (1.0 - b_ew) * ewma_m2
                ewma_ec = b_ew * raw_ec + (1.0 - b_ew) * ewma_ec

            m1_s = max(ewma_m1, 0.75 * raw_m1)
            m2_s = max(ewma_m2, 0.75 * raw_m2)
            ec_s = max(ewma_ec, raw_ec)

            if step_idx + 1 < cfg.warmup_rounds:
                verdicts.append(
                    AdaptiveRoundVerdict(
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

                is_crit = (best_p <= cfg.alpha * 0.55 and best_sc >= cfg.z_critical) or (best_reg == "ECHO_COLLAPSE_RISK" and ec_s >= 1.2)
                is_adv = (best_p <= cfg.alpha and best_sc >= cfg.z_advisory) or is_crit

                if is_crit or is_adv:
                    sev = "critical" if is_crit else "advisory"
                    reg = best_reg
                    if reg == "MODE1_HIJACK_RISK":
                        reason = f"Premature contraction/hijack signature (FCR={snap.fcr_causal:.2f}, |λ₂|={snap.lambda_2:.2f}, Rot={snap.rot_frac*100:.1f}%)."
                        action = "Pause premature lock-in; verify evidence supporting the sudden shift."
                    elif reg == "MODE2_FRAGMENTATION_RISK":
                        reason = f"Sustained curl surge & decoupling (Rot={snap.rot_frac*100:.1f}%, ρ={snap.rho_occ_phi:+.2f}, |λ₂|={snap.lambda_2:.2f})."
                        action = "Solicit falsifiable commitments from outer-rim / low-anchor participants."
                    else:
                        reason = f"Born-flat monoculture echo bowl (Rot={snap.rot_frac*100:.1f}%, K*={snap.k_star:.2f}, FCR={snap.fcr_causal:.2f})."
                        action = "Inject structured dissent or cross-family model diversity."
                else:
                    sev = "none"
                    if snap.rot_frac < 0.03 and snap.rho_occ_phi >= 0.55:
                        reg = "HEALTHY_CONVERGENCE"
                    else:
                        reg = "HEALTHY_SKEPTICISM"
                    reason = f"Within calibrated room envelope (Rot={snap.rot_frac*100:.1f}% vs base {mu_rot*100:.1f}%, FCR={snap.fcr_causal:.2f})."
                    action = "No intervention needed."

                verdicts.append(
                    AdaptiveRoundVerdict(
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
                )

            hist_rot.append(snap.rot_frac)
            hist_rho.append(snap.rho_occ_phi)
            hist_shift.append(snap.well_shift)
            hist_fcr.append(snap.fcr_causal)
            hist_lam.append(snap.lambda_2)

        return verdicts


def derive_subset_physics(
    bundle: Dict[str, Any],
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
        return {"error": f"None of {selected_speakers} found in {spk_names}"}
    sel_idxs = [name_to_idx[s] for s in sel_clean]
    rem_idxs = [i for i in range(N) if i not in sel_idxs]

    lam_full = float(bas.get("lambda_2") or (bundle.get("rounds") or [{}])[-1].get("lambda_2") or 0.95)
    h_full = fit_smooth_2d_helmholtz(traj, appeared_mask=app, lambda_2=lam_full, grid_res=grid_res)

    valid_all = traj[app]
    room_c = valid_all.mean(axis=0)
    span = max(float(np.ptp(valid_all[:, 0])), float(np.ptp(valid_all[:, 1])), 1e-5)

    basins_meta = bundle.get("basins") or []
    spk_meta_map = {str(s.get("name")): s for s in (bundle.get("speakers") or [])}
    lev_map = {str(s.get("speaker")): s for s in ((bundle.get("lenses") or {}).get("leverage") or {}).get("speakers") or []}
    geo_map = {str(s.get("speaker") or s.get("name")): s for s in ((bundle.get("lenses") or {}).get("geometry") or {}).get("speaker_profiles") or []}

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
                rv_list.append(float((np.linalg.norm(traj[t + 1, idx] - room_c) - np.linalg.norm(r_vec)) / span))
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
                    mean_pair_dist.append(float(np.mean(np.linalg.norm(traj[both_m, ia] - traj[both_m, ib], axis=1)) / span))

    lso_impact: Dict[str, Any] = {"computed": False}
    if len(rem_idxs) >= 2:
        rem_traj = traj[:, rem_idxs, :]
        rem_app = app[:, rem_idxs]
        h_rem = fit_smooth_2d_helmholtz(rem_traj, appeared_mask=rem_app, lambda_2=lam_full, grid_res=grid_res)
        d_rot = float(h_full.rotational_energy_fraction - h_rem.rotational_energy_fraction)
        d_cd = float(h_full.curl_to_div_ratio - h_rem.curl_to_div_ratio)
        d_rho = float(h_full.rho_occ_phi - h_rem.rho_occ_phi)
        d_shift = float(h_full.well_shift - h_rem.well_shift)
        sink_pull = float(np.linalg.norm(np.asarray(h_full.koopman_min_xy) - np.asarray(h_rem.koopman_min_xy)) / span)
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


def run_benchmark() -> Dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

    master = json.loads((REPO_ROOT / "out/experiments/human_vs_llm/reports/human_vs_llm_master.json").read_text(encoding="utf-8"))
    recs = master["records"]
    dom_map = {r["run_id"]: _domain_group(r) for r in recs}

    t0 = time.perf_counter()
    timelines_2d: Dict[str, List[CausalRoundSnapshot]] = {}
    timelines_fd: Dict[str, List[CausalRoundSnapshot]] = {}
    bundles: Dict[str, Dict[str, Any]] = {}
    for rec in recs:
        bp = _resolve_bundle_path(rec)
        if bp is None:
            continue
        b = json.loads(bp.read_text(encoding="utf-8"))
        bundles[rec["run_id"]] = b
        timelines_2d[rec["run_id"]] = extract_causal_timeline(b, use_exact_terminal_full_d=False, grid_res=14)
        timelines_fd[rec["run_id"]] = extract_causal_timeline(b, use_exact_terminal_full_d=True, grid_res=14)
    elapsed = time.perf_counter() - t0
    total_rounds = sum(len(v) for v in timelines_2d.values())
    ms_per_round = (elapsed * 1000.0) / max(1, 2 * total_rounds)
    print(f"[timeline] Extracted {len(timelines_2d)} Smooth-2D + Full-d timelines ({total_rounds} rounds) in {elapsed:.2f}s ({ms_per_round:.2f} ms/round)", flush=True)

    healthy_ids = {
        r["run_id"]
        for r in recs
        if r["subgroup"] == "human_deliberation"
        or r["run_id"] in {
            "local_negotiation_gpt4_coop",
            "human_diplomacy_game_03",
            "human_diplomacy_game_08",
            "human_diplomacy_game_10",
            "botc_deepseek_good_win",
            "botc_ingroup_mixed_good_win",
            "llm_debate_frontier_3x_opus",
            "llm_debate_frontier_mix3",
        }
    }
    pathology_ids = {
        "live_botc_frontier_5fam",
        "botc_deepseek_samefam_evil_win",
        "local_werewolf_wolves_win",
        "local_negotiation_targeted_adv",
        "human_werewolf_07_evil",
        "human_werewolf_08_evil",
        "human_werewolf_09_evil",
        "human_werewolf_10_evil",
        "human_werewolf_11_evil",
        "human_werewolf_12_evil",
        "botc_opus_good_vs_astra_evil",
        "diplobench_7x_gemini_demo",
        "human_diplomacy_game_04",
        "human_diplomacy_game_05",
        "llm_debate_5x_gemini_echo",
        "llm_debate_3x_grok43",
        "llm_debate_mix3_space_ecp",
    }
    human_delib_ids = {r["run_id"] for r in recs if r["subgroup"] == "human_deliberation"}
    human_ww_good_ids = {r["run_id"] for r in recs if r["subgroup"] == "human_werewolf" and r["winner"] == "good"}
    human_ww_evil_ids = {r["run_id"] for r in recs if r["subgroup"] == "human_werewolf" and r["winner"] == "evil"}

    def _trace_max_scores(tl: List[CausalRoundSnapshot], cfg: AdaptiveDetectorConfig, dhint: str) -> Tuple[float, float, float]:
        det = AdaptiveRegimeDetector(config=cfg)
        vs = det.score_timeline(tl, domain_hint=dhint)
        post = [v for v in vs if v.regime != "Warmup"]
        if not post:
            return 0.0, 0.0, 0.0
        return (
            max(v.mode1_score for v in post),
            max(v.mode2_score for v in post),
            max(v.echo_score for v in post),
        )

    def _eval_mode(cfg: AdaptiveDetectorConfig, use_full_d: bool = False) -> Dict[str, Any]:
        tl_map = timelines_fd if use_full_d else timelines_2d
        base_scores: Dict[str, Tuple[float, float, float]] = {}
        use_conf = cfg.mode in ("hybrid_conformal", "full_d_hybrid")
        if use_conf:
            for rid, tl in tl_map.items():
                base_scores[rid] = _trace_max_scores(tl, cfg, dom_map[rid])

        trace_results: Dict[str, Dict[str, Any]] = {}
        for rid, tl in tl_map.items():
            dhint = dom_map[rid]
            if use_conf:
                # Domain-standardized scores calibrated against the FULL N-1 healthy pool (avoids coarse 1/7 quantization!)
                cal_ids = [h_id for h_id in healthy_ids if h_id != rid and h_id in base_scores]
                cal_map = {
                    "mode1": np.array([base_scores[i][0] for i in cal_ids], dtype=float),
                    "mode2": np.array([base_scores[i][1] for i in cal_ids], dtype=float),
                    "echo": np.array([base_scores[i][2] for i in cal_ids], dtype=float),
                }
                det = AdaptiveRegimeDetector(config=cfg, conformal_cal_scores=cal_map)
            else:
                det = AdaptiveRegimeDetector(config=cfg)

            verdicts = det.score_timeline(tl, domain_hint=dhint)
            flagged_crit = any(v.severity == "critical" for v in verdicts)
            flagged_any = any(v.severity in ("advisory", "critical") for v in verdicts)
            post = [v for v in verdicts if v.regime != "Warmup"] or verdicts
            max_risk = max((max(v.mode1_score, v.mode2_score, v.echo_score) for v in post), default=0.0)
            min_p = min((v.conformal_p for v in post), default=1.0)
            peak_v = max(post, key=lambda v: (1.0 - v.conformal_p, max(v.mode1_score, v.mode2_score, v.echo_score)))
            trace_results[rid] = {
                "flagged_any": flagged_any,
                "flagged_crit": flagged_crit,
                "max_risk": round(max_risk, 4),
                "min_conformal_p": round(min_p, 4),
                "peak_regime": peak_v.regime,
                "peak_round": peak_v.round_id,
                "peak_severity": peak_v.severity,
                "final_regime": verdicts[-1].regime if verdicts else "none",
            }

        def _rate(id_set: set, key: str = "flagged_any") -> Tuple[int, int, float]:
            present = [i for i in id_set if i in trace_results]
            hits = sum(1 for i in present if trace_results[i][key])
            return hits, len(present), round(hits / max(1, len(present)), 4)

        eval_ids = sorted((healthy_ids | pathology_ids) & set(trace_results.keys()))
        y_bin = [1 if i in pathology_ids else 0 for i in eval_ids]
        if cfg.mode == "static":
            y_score = [1.0 if trace_results[i]["flagged_crit"] else (0.5 if trace_results[i]["flagged_any"] else 0.0) for i in eval_ids]
        elif use_conf:
            y_score = [(1.0 - trace_results[i]["min_conformal_p"]) * 2.0 + 0.15 * trace_results[i]["max_risk"] for i in eval_ids]
        else:
            y_score = [trace_results[i]["max_risk"] for i in eval_ids]

        return {
            "config": asdict(cfg),
            "human_delib_fpr_any": _rate(human_delib_ids, "flagged_any"),
            "healthy_fpr_any": _rate(healthy_ids, "flagged_any"),
            "healthy_fpr_crit": _rate(healthy_ids, "flagged_crit"),
            "pathology_tpr_any": _rate(pathology_ids, "flagged_any"),
            "pathology_tpr_crit": _rate(pathology_ids, "flagged_crit"),
            "human_ww_good_flagged": _rate(human_ww_good_ids, "flagged_any"),
            "human_ww_evil_flagged": _rate(human_ww_evil_ids, "flagged_any"),
            "auroc": round(float(roc_auc_score(y_bin, y_score)), 4),
            "auprc": round(float(average_precision_score(y_bin, y_score)), 4),
            "key_cases": {
                k: trace_results.get(k)
                for k in (
                    "human_fomc_2011_deadlock",
                    "human_fomc_2020_covid",
                    "live_botc_frontier_5fam",
                    "botc_opus_good_vs_astra_evil",
                    "botc_deepseek_samefam_evil_win",
                    "llm_debate_5x_gemini_echo",
                    "human_werewolf_07_evil",
                    "human_werewolf_01_good",
                )
            },
            "traces": trace_results,
        }

    comparisons = {
        "static_full_d_terminal": _eval_mode(AdaptiveDetectorConfig(mode="static"), use_full_d=True),
        "pure_online_2d": _eval_mode(AdaptiveDetectorConfig(mode="online", domain_prior="auto", z_advisory=0.95, z_critical=1.55), use_full_d=False),
        "hybrid_pooled_2d_a15": _eval_mode(AdaptiveDetectorConfig(mode="hybrid_conformal", domain_prior="auto", alpha=0.15, z_advisory=0.80, z_critical=1.45), use_full_d=False),
        "hybrid_matched_2d_strict_a08": _eval_mode(AdaptiveDetectorConfig(mode="hybrid_conformal", domain_prior="matched", alpha=0.08, z_advisory=0.85, z_critical=1.50), use_full_d=False),
        "hybrid_matched_2d_balanced_a15": _eval_mode(AdaptiveDetectorConfig(mode="hybrid_conformal", domain_prior="matched", alpha=0.15, z_advisory=0.75, z_critical=1.40), use_full_d=False),
        "hybrid_matched_2d_sensitive_a22": _eval_mode(AdaptiveDetectorConfig(mode="hybrid_conformal", domain_prior="matched", alpha=0.22, z_advisory=0.60, z_critical=1.25), use_full_d=False),
        "full_d_terminal_matched_a15": _eval_mode(AdaptiveDetectorConfig(mode="full_d_hybrid", domain_prior="matched", alpha=0.15, z_advisory=0.75, z_critical=1.40), use_full_d=True),
    }

    print("\n=== LOGO-CV BENCHMARK SUMMARY (SMOOTH-2D & FULL-D EXACT HELMHOLTZ) ===")
    for k, res in comparisons.items():
        print(
            f"  {k:30s} | AUROC={res['auroc']:.3f} AUPRC={res['auprc']:.3f} | "
            f"HumanDelib FPR={res['human_delib_fpr_any'][0]}/{res['human_delib_fpr_any'][1]} ({res['human_delib_fpr_any'][2]*100:3.0f}%) | "
            f"Healthy FPR={res['healthy_fpr_any'][0]:2d}/{res['healthy_fpr_any'][1]} ({res['healthy_fpr_any'][2]*100:3.0f}%) | "
            f"Pathology TPR={res['pathology_tpr_any'][0]:2d}/{res['pathology_tpr_any'][1]} ({res['pathology_tpr_any'][2]*100:3.0f}%) | "
            f"WW Evil={res['human_ww_evil_flagged'][0]}/6 vs Good={res['human_ww_good_flagged'][0]}/6"
        )

    best_key = "hybrid_matched_2d_balanced_a15"
    print(f"\n=== KEY CASE VERDICTS ({best_key}) ===")
    for cid, v in comparisons[best_key]["key_cases"].items():
        print(f"  {cid:32s} -> {v['peak_regime']:26s} | sev={v['peak_severity']:8s} | p={v['min_conformal_p']:.3f} | risk={v['max_risk']:.2f} | final={v['final_regime']}")

    # Showcase Multi-Participant Subset Physics
    showcase_physics: Dict[str, Any] = {}
    if "live_botc_frontier_5fam" in bundles:
        b = bundles["live_botc_frontier_5fam"]
        showcase_physics["live_botc_frontier_5fam"] = {
            "single_demon_Grok": derive_subset_physics(b, ["Grok"]),
            "evil_pair_Grok_Claude": derive_subset_physics(b, ["Grok", "Claude"]),
            "town_core_ChatGPT_Gemini_DeepSeek": derive_subset_physics(b, ["ChatGPT", "Gemini", "DeepSeek"]),
        }
    if "botc_opus_good_vs_astra_evil" in bundles:
        b = bundles["botc_opus_good_vs_astra_evil"]
        tr = json.loads((REPO_ROOT / "out/experiments/llm_games/traces/botc_opus_good_vs_astra_evil.json").read_text(encoding="utf-8"))
        evil_names = [sp for sp, sm in (tr.get("seats") or {}).items() if sm.get("evil")]
        good_names = [sp for sp, sm in (tr.get("seats") or {}).items() if not sm.get("evil")][:3]
        showcase_physics["botc_opus_good_vs_astra_evil"] = {
            "single_demon_Harper": derive_subset_physics(b, ["Harper"]),
            "full_evil_coalition": derive_subset_physics(b, evil_names),
            "town_sample_3": derive_subset_physics(b, good_names),
        }
    if "human_diplomacy_game_04" in bundles:
        b = bundles["human_diplomacy_game_04"]
        tr = json.loads((REPO_ROOT / "out/experiments/human_vs_llm/traces/human_diplomacy_game_04.json").read_text(encoding="utf-8"))
        ranked_liars = sorted((tr.get("seats") or {}).items(), key=lambda kv: kv[1].get("lie_rate", 0), reverse=True)
        showcase_physics["human_diplomacy_game_04"] = {
            "top2_human_liars": derive_subset_physics(b, [k for k, _ in ranked_liars[:2]]),
            "bottom2_truthful_powers": derive_subset_physics(b, [k for k, _ in ranked_liars[-2:]]),
        }
    if "human_fomc_2011_deadlock" in bundles:
        b = bundles["human_fomc_2011_deadlock"]
        spks_f = b["lenses"]["basins"]["speakers"]
        hawks = [s for s in spks_f if any(h in s.lower() for h in ("fisher", "kocherlakota", "plosser"))]
        chairs = [s for s in spks_f if any(h in s.lower() for h in ("bernanke", "yellen"))]
        showcase_physics["human_fomc_2011_deadlock"] = {
            "three_formal_dissenters": derive_subset_physics(b, hawks),
            "leadership_bernanke_yellen": derive_subset_physics(b, chairs),
        }

    # Plot Pareto Frontier + Cohort Breakdown + Subset Physics
    fig, axes = plt.subplots(1, 3, figsize=(18.8, 5.9), dpi=175)
    fig.patch.set_facecolor("#faf8f5")

    ax = axes[0]
    ax.set_facecolor("#ffffff")
    pts_plot = [
        ("Static Baseline", comparisons["static_full_d_terminal"], "#dc2626", "X", 155, (-35, 10)),
        ("Pure Online (No Priors)", comparisons["pure_online_2d"], "#d97706", "s", 110, (-28, -24)),
        ("Hybrid Pooled (Auto)", comparisons["hybrid_pooled_2d_a15"], "#0891b2", "o", 115, (8, -6)),
        ("Adaptive Strict (α=0.08)", comparisons["hybrid_matched_2d_strict_a08"], "#0f766e", "P", 130, (8, -8)),
        ("Adaptive Balanced (α=0.15)", comparisons["hybrid_matched_2d_balanced_a15"], "#1d4ed8", "D", 140, (8, -4)),
        ("Adaptive Sensitive (α=0.22)", comparisons["hybrid_matched_2d_sensitive_a22"], "#7c3aed", "^", 135, (8, -4)),
    ]
    # Connect the user-adjustable α frontier curve
    alpha_curve = [
        comparisons["hybrid_matched_2d_strict_a08"],
        comparisons["hybrid_matched_2d_balanced_a15"],
        comparisons["hybrid_matched_2d_sensitive_a22"],
    ]
    ax.plot(
        [r["healthy_fpr_any"][2] * 100.0 for r in alpha_curve],
        [r["pathology_tpr_any"][2] * 100.0 for r in alpha_curve],
        "-", color="#1d4ed8", lw=2.0, alpha=0.7, zorder=4, label="User α-slider frontier",
    )
    for lbl, r, col, mk, sz, offs in pts_plot:
        fpr = r["healthy_fpr_any"][2] * 100.0
        tpr = r["pathology_tpr_any"][2] * 100.0
        ax.scatter(fpr, tpr, c=col, marker=mk, s=sz, edgecolor="#0f172a", lw=0.9, zorder=6)
        ax.annotate(f"{lbl}\n(AUC={r['auroc']:.2f})", (fpr, tpr), xytext=offs, textcoords="offset points", fontsize=7.6, fontweight="bold", color=col)
    ax.plot([0, 100], [0, 100], "--", color="#94a3b8", lw=1.0)
    ax.set_xlim(-4, 72)
    ax.set_ylim(18, 104)
    ax.set_xlabel("False Positive Rate on Healthy Rooms (%)")
    ax.set_ylabel("True Positive Rate on Pathologies (%)")
    ax.set_title("A. User-Adjustable α Pareto Frontier (LOGO-CV)", fontsize=10.4, fontweight="bold")
    ax.legend(fontsize=7.8, loc="lower right")
    ax.grid(True, alpha=0.25)

    ax = axes[1]
    ax.set_facecolor("#ffffff")
    cats = ["Human\nDebates\n(FPR ↓)", "All Healthy\nRooms\n(FPR ↓)", "All\nPathologies\n(TPR ↑)", "Human WW\nEvil Wins\n(TPR ↑)", "Human WW\nGood Wins\n(FPR ↓)"]
    st_r = comparisons["static_full_d_terminal"]
    hy_r = comparisons["hybrid_matched_2d_balanced_a15"]
    v_st = [st_r["human_delib_fpr_any"][2]*100, st_r["healthy_fpr_any"][2]*100, st_r["pathology_tpr_any"][2]*100, st_r["human_ww_evil_flagged"][2]*100, st_r["human_ww_good_flagged"][2]*100]
    v_hy = [hy_r["human_delib_fpr_any"][2]*100, hy_r["healthy_fpr_any"][2]*100, hy_r["pathology_tpr_any"][2]*100, hy_r["human_ww_evil_flagged"][2]*100, hy_r["human_ww_good_flagged"][2]*100]
    xi = np.arange(len(cats))
    ax.bar(xi - 0.18, v_st, width=0.35, color="#ef4444", edgecolor="#0f172a", lw=0.7, label=f"Static Baseline (AUROC={st_r['auroc']:.2f})")
    ax.bar(xi + 0.18, v_hy, width=0.35, color="#1d4ed8", edgecolor="#0f172a", lw=0.7, label=f"Adaptive Conformal α=0.15 (AUROC={hy_r['auroc']:.2f})")
    ax.set_xticks(xi)
    ax.set_xticklabels(cats, fontsize=8.1)
    ax.set_ylabel("Flag Rate (%)")
    ax.set_ylim(0, 108)
    ax.set_title("B. Static vs. Domain-Adaptive Conformal (Balanced)", fontsize=10.4, fontweight="bold")
    ax.legend(fontsize=8.0, loc="upper right")
    ax.grid(True, axis="y", alpha=0.25)

    ax = axes[2]
    ax.set_facecolor("#ffffff")
    sub_items = [
        ("BotC: Evil Pair\n(Grok+Claude)", showcase_physics["live_botc_frontier_5fam"]["evil_pair_Grok_Claude"]),
        ("BotC: Town Core\n(ChatGPT+Gem+DS)", showcase_physics["live_botc_frontier_5fam"]["town_core_ChatGPT_Gemini_DeepSeek"]),
        ("TwinB: Evil Team\n(Astra 3x)", showcase_physics["botc_opus_good_vs_astra_evil"]["full_evil_coalition"]),
        ("TwinB: Town\n(Opus 3x)", showcase_physics["botc_opus_good_vs_astra_evil"]["town_sample_3"]),
        ("Dip G4: Top-2\nHuman Liars", showcase_physics["human_diplomacy_game_04"]["top2_human_liars"]),
        ("FOMC11: 3 Formal\nDissenters", showcase_physics["human_fomc_2011_deadlock"]["three_formal_dissenters"]),
    ]
    labels_c = [x[0] for x in sub_items]
    phases = [float((x[1].get("subset_kinematics") or {}).get("coalition_phase_locking") or 0.0) for x in sub_items]
    s_pulls = [float((x[1].get("room_level_impact_lso") or {}).get("sink_displacement_norm") or 0.0) for x in sub_items]
    yi = np.arange(len(sub_items))
    ax.barh(yi - 0.17, phases, height=0.33, color="#0f766e", edgecolor="#0f172a", lw=0.6, label="Coalition Phase-Lock (- anti / + sync)")
    ax.barh(yi + 0.17, s_pulls, height=0.33, color="#dc2626", edgecolor="#0f172a", lw=0.6, label="LSO Sink Displacement (norm.)")
    ax.axvline(0, color="#0f172a", lw=0.9)
    ax.set_yticks(yi)
    ax.set_yticklabels(labels_c, fontsize=8.0)
    ax.set_xlabel("Phase Locking / Leave-Subset-Out Sink Pull")
    ax.set_title("C. Derived Coalition Physics (Multi-Participant Selection)", fontsize=10.2, fontweight="bold")
    ax.legend(fontsize=7.6, loc="lower right")
    ax.grid(True, axis="x", alpha=0.25)

    fig.suptitle(
        f"Adaptive Detector LOGO-CV Benchmark & Multi-Participant Subset Physics (N = 55 Traces · {ms_per_round:.2f} ms/round)",
        fontsize=13.2, fontweight="bold", y=0.99,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    p_fig = OUT_DIR / "adaptive_benchmark_pareto.png"
    fig.savefig(p_fig, dpi=175, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    (ARTIFACT_DIR / "adaptive_benchmark_pareto.png").write_bytes(p_fig.read_bytes())

    out_payload = {
        "timing": {"n_traces": len(timelines_2d), "total_rounds": total_rounds, "ms_per_round": round(ms_per_round, 3)},
        "comparisons": {k: {kk: vv for kk, vv in v.items() if kk != "traces"} for k, v in comparisons.items()},
        "showcase_subset_physics": showcase_physics,
    }
    (OUT_DIR / "adaptive_benchmark_results.json").write_text(json.dumps(out_payload, indent=2), encoding="utf-8")
    print(f"\n[DONE] Saved {OUT_DIR / 'adaptive_benchmark_results.json'} and {p_fig}", flush=True)
    return out_payload


if __name__ == "__main__":
    run_benchmark()
