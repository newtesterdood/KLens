from __future__ import annotations

import json
import pickle
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from klens.calibration import (
    CausalTraceRecord,
    Q7_POSITIVE_CONTROL_CALIBRATION,
    classify_echo_two_axis,
    evaluate_causal_echo_and_placebos,
)
from klens.state import InteractionState


def build_empirical_subspace(dense_pkl: Path, prepared_pkl: Path, k_dim: int = 48) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    prepared = pickle.load(open(prepared_pkl, "rb"))
    trace_Z = pickle.load(open(dense_pkl, "rb"))["trace_Z"]
    vecs = [
        trace_Z[tr["trace_id"]][tr["spoken_mask"]].astype(np.float64)
        for tr in prepared
        if tr.get("variant") == "primary" and tr.get("cohort") in ("plato_dialogues", "talmud_bavli")
    ]
    U = np.vstack(vecs)
    mu = U.mean(axis=0)
    _, s, Vt = np.linalg.svd(U - mu, full_matrices=False)
    k = min(k_dim, len(s))
    return mu, Vt[:k], s[:k] / np.sqrt(len(U))


def build_synthetic_fallback_subspace(d: int = 384, k_dim: int = 48, seed: int = 42) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    rng = np.random.RandomState(seed)
    mu = rng.randn(d)
    mu /= np.linalg.norm(mu) + 1e-12
    mu *= 0.45
    Q, _ = np.linalg.qr(rng.randn(d, k_dim))
    stds = np.linspace(0.28, 0.04, k_dim)
    return mu, Q.T, stds


def generate_semi_synthetic_cohort(
    mu: np.ndarray,
    basis_V: np.ndarray,
    stds: np.ndarray,
    M: int,
    T: int,
    N: int,
    alpha_uptake: float,
    rho_topic: float = 0.72,
    topic_weight: float = 0.52,
    decay_lam: float = 0.65,
    p_speak: float = 0.65,
    seed: int = 42,
) -> List[CausalTraceRecord]:
    """Generate M semi-synthetic multi-speaker trajectories on an empirical embedding manifold.
    alpha_uptake = 0.0 yields a stationary time-reversible AR(1) topic walk; alpha_uptake > 0
    injects decaying directed peer uptake of novel orthogonal residuals at lags 1..3."""
    rng = np.random.RandomState(seed)
    k, d = basis_V.shape
    k_top = min(12, k // 3)
    V_top, s_top = basis_V[:k_top], stds[:k_top]
    V_inn, s_inn = basis_V[k_top:], stds[k_top:]
    speakers = [f"S{i}" for i in range(N)]
    rounds = list(range(1, T + 1))

    records: List[CausalTraceRecord] = []
    for m in range(M):
        sp = rng.rand(T, N) < p_speak
        for t in range(T):
            if sp[t].sum() < 2:
                sp[t, rng.choice(N, size=2, replace=False)] = True

        z_top = rng.randn(k_top) * s_top
        for _ in range(25):
            z_top = rho_topic * z_top + np.sqrt(1.0 - rho_topic ** 2) * rng.randn(k_top) * s_top
        topic_seq = np.zeros((T, d), dtype=np.float64)
        for t in range(T):
            z_top = rho_topic * z_top + np.sqrt(1.0 - rho_topic ** 2) * rng.randn(k_top) * s_top
            v = z_top @ V_top
            topic_seq[t] = v / (np.linalg.norm(v) + 1e-12)

        persona = np.zeros((N, d), dtype=np.float64)
        for i in range(N):
            vp = (rng.randn(len(s_inn)) * s_inn) @ V_inn
            persona[i] = vp / (np.linalg.norm(vp) + 1e-12)

        Z = np.zeros((T, N, d), dtype=np.float64)
        uptake_buf = np.zeros((T, N, d), dtype=np.float64)
        prior_vecs: List[np.ndarray] = []

        for t in range(T):
            Q_prev = None
            if t > 0 and prior_vecs:
                _, sv, Vt = np.linalg.svd(np.vstack(prior_vecs), full_matrices=False)
                keep = sv > max(1e-8, 1e-5 * float(sv[0]))
                if np.any(keep):
                    Q_prev = Vt[keep].T

            round_new: List[Tuple[int, np.ndarray]] = []
            for i in range(N):
                if not sp[t, i]:
                    continue
                vi = (rng.randn(len(s_inn)) * s_inn) @ V_inn
                vi /= np.linalg.norm(vi) + 1e-12
                raw_dir = topic_weight * topic_seq[t] + 0.15 * persona[i] + np.sqrt(max(0.05, 1.0 - topic_weight ** 2)) * vi
                if alpha_uptake > 0.0:
                    raw_dir = raw_dir + uptake_buf[t, i]
                u_c = raw_dir / (np.linalg.norm(raw_dir) + 1e-12)
                u_cone = mu + 0.85 * u_c
                Z[t, i] = u_cone / (np.linalg.norm(u_cone) + 1e-12)
                round_new.append((i, u_c))

            if alpha_uptake > 0.0 and Q_prev is not None:
                for i, u_c in round_new:
                    r_it = u_c - Q_prev @ (Q_prev.T @ u_c)
                    rn = float(np.linalg.norm(r_it))
                    if rn > 0.15:
                        r_unit = r_it / rn
                        for lag in (1, 2, 3):
                            if t + lag < T:
                                w = alpha_uptake * float(np.exp(-decay_lam * (lag - 1)))
                                for j in range(N):
                                    if j != i:
                                        uptake_buf[t + lag, j] += w * r_unit / max(1, len(round_new))
            for _, u_c in round_new:
                prior_vecs.append(u_c)

        st = InteractionState.from_raw(Z, spoken_mask=sp, rounds=rounds, speakers=speakers)
        records.append(CausalTraceRecord(trace_id=f"syn_T{T}_a{alpha_uptake:.2f}_{m:02d}", state=st, topic=f"syn_T{T}"))
    return records


def run_positive_control_sweep(
    out_path: Path,
    horizons: Sequence[int] = (15, 30, 60),
    alphas: Sequence[float] = (0.00, 0.05, 0.10, 0.15, 0.25, 0.40, 0.60),
    M_traces: int = 30,
    N_speakers: int = 5,
    n_boot: int = 300,
    empirical_cache_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    if empirical_cache_dir and (empirical_cache_dir / "dense_minilm.pkl").exists() and (empirical_cache_dir / "prepared_traces.pkl").exists():
        mu, basis_V, stds = build_empirical_subspace(empirical_cache_dir / "dense_minilm.pkl", empirical_cache_dir / "prepared_traces.pkl", k_dim=48)
        manifold = "empirical_minilm_plato_talmud_48d"
    else:
        mu, basis_V, stds = build_synthetic_fallback_subspace(d=384, k_dim=48, seed=42)
        manifold = "synthetic_isotropic_cone_48d"

    sweep: Dict[str, Any] = {}
    mde_summary: Dict[str, Any] = {}
    for T in horizons:
        t_key = f"T={T}"
        sweep[t_key] = {}
        for alpha in alphas:
            recs = generate_semi_synthetic_cohort(mu, basis_V, stds, M=M_traces, T=T, N=N_speakers, alpha_uptake=alpha, seed=100 + T * 10 + int(alpha * 100))
            res = evaluate_causal_echo_and_placebos(recs, n_boot=n_boot, seed=42)
            l1 = res["by_lag"]["1"]
            coh = l1["cohesion"]
            direc = l1["directionality"]
            det05 = bool(direc["diff"] is not None and direc["diff"] > 0 and direc["p_boot"] is not None and direc["p_boot"] < 0.05)
            det01 = bool(direc["diff"] is not None and direc["diff"] > 0 and direc["p_boot"] is not None and direc["p_boot"] < 0.01)
            sweep[t_key][f"{alpha:.2f}"] = {
                "alpha": alpha,
                "T": T,
                "M": M_traces,
                "cohesion": coh,
                "directionality": direc,
                "two_axis_regime": res["two_axis_summary"]["regime_label"],
                "detected_p05": det05,
                "detected_p01": det01,
            }

        det05_a = [float(a) for a, d in sweep[t_key].items() if d["detected_p05"] and float(a) > 0]
        det01_a = [float(a) for a, d in sweep[t_key].items() if d["detected_p01"] and float(a) > 0]
        sub_a = [a for a in alphas if a <= 0.40]
        slope = float(np.polyfit(sub_a, [sweep[t_key][f"{a:.2f}"]["directionality"]["diff"] for a in sub_a], 1)[0]) if len(sub_a) >= 2 else 0.0
        mde_summary[t_key] = {
            "mde_alpha_p05": min(det05_a) if det05_a else None,
            "mde_alpha_p01": min(det01_a) if det01_a else None,
            "null_false_positive_p05": sweep[t_key]["0.00"]["detected_p05"],
            "dRev_per_unit_alpha_slope": round(slope, 4),
        }

    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "manifold": manifold,
        "calibration_caveats": Q7_POSITIVE_CONTROL_CALIBRATION,
        "mde_summary": mde_summary,
        "sweep": sweep,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
