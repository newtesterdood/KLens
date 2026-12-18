from __future__ import annotations

import argparse
import json
import math
import os
import pickle
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
from scipy.stats import spearmanr

from klens.calibration import DESCRIPTOR_REGISTRY, evaluate_descriptor_pair
from klens.geometry import analyze_geometric_relationships
from klens.models import TranscriptTurn
from klens.state import InteractionState
from scripts.benchmarks.common import REPO_ROOT, resolve_output_dir
from scripts.benchmarks.stage3_suite_b import (
    ACTIVE_13_KEYS,
    _aggregate_pair_over_traces,
    _run_policy_and_extract,
)

DESC_KEYS = tuple(spec.key for spec in DESCRIPTOR_REGISTRY)

_G_TRACES: List[Dict[str, Any]] = []
_G_TRACE_Z: Dict[str, np.ndarray] = {}
_G_STANCE: Dict[str, Dict[str, np.ndarray]] = {}
_G_TARGET_RATIO: float = 0.266
_G_STANCE_FLOOR: float = 0.05
_G_MAX_SCALE: float = 2.5
_G_RATIOS: Tuple[float, ...] = (0.15, 0.20, 0.266, 0.35, 0.45)


def _init_worker(traces, trace_z, stance_mats, target_ratio, stance_floor, max_scale, ratios=()):
    global _G_TRACES, _G_TRACE_Z, _G_STANCE, _G_TARGET_RATIO, _G_STANCE_FLOOR, _G_MAX_SCALE, _G_RATIOS
    _G_TRACES = traces
    _G_TRACE_Z = trace_z
    _G_STANCE = stance_mats
    _G_TARGET_RATIO = target_ratio
    _G_STANCE_FLOOR = stance_floor
    _G_MAX_SCALE = max_scale
    _G_RATIOS = tuple(float(r) for r in ratios)


def _compact_audit(res: Dict[str, Any]) -> Dict[str, Any]:
    profs = [
        {"speaker": p.get("speaker"), **{k: float(p.get(k, 0.0)) for k in DESC_KEYS}}
        for p in res.get("speaker_profiles", [])
    ]
    return {
        "speaker_profiles": profs,
        "descriptor_applicability": res.get("descriptor_applicability", {}),
        "bridge_applicable": bool(res.get("bridge_applicable", False)),
    }


def _stance_pc1_signal(Z: np.ndarray, sp: np.ndarray, raw_st: np.ndarray) -> Dict[str, float]:
    """Measure how strongly KLens's leading centered disagreement axis (PC1 of Delta_3d)
    aligns with the raw NLI stance coordinate across spoken cells and speaker means."""
    T, N, d = Z.shape
    Delta_cells: List[np.ndarray] = []
    st_cells: List[float] = []
    spk_idx_cells: List[int] = []
    for t in range(T):
        act = np.where(sp[t])[0]
        if len(act) < 2:
            continue
        c_t = Z[t, act].mean(axis=0)
        for i in act:
            Delta_cells.append(Z[t, i] - c_t)
            st_cells.append(float(raw_st[t, i]))
            spk_idx_cells.append(int(i))
    if len(Delta_cells) < 3:
        return {"cell_abs_corr": math.nan, "spk_abs_rho": math.nan}
    D_mat = np.vstack(Delta_cells)
    s_arr = np.asarray(st_cells, dtype=np.float64)
    if float(np.std(s_arr)) <= 1e-6:
        return {"cell_abs_corr": math.nan, "spk_abs_rho": math.nan}
    # Top singular vector of centered room disagreement (use small Gram matrix when n_cells < d)
    if D_mat.shape[0] <= D_mat.shape[1]:
        _, svals, _ = np.linalg.svd(D_mat @ D_mat.T, full_matrices=False)
        # Left singular vector u1 scaled by sigma1 gives PC1 projection D_mat @ v1 directly
        U, _, _ = np.linalg.svd(D_mat, full_matrices=False)
        pc1 = U[:, 0]
        top_sv = float(np.sqrt(max(0.0, svals[0])))
    else:
        U, svals, _ = np.linalg.svd(D_mat, full_matrices=False)
        pc1 = U[:, 0]
        top_sv = float(svals[0])
    if top_sv <= 1e-12 or float(np.std(pc1)) <= 1e-12:
        return {"cell_abs_corr": math.nan, "spk_abs_rho": math.nan}
    c_val = abs(float(np.corrcoef(pc1, s_arr)[0, 1]))

    # Speaker-level mean PC1 loading vs speaker-level mean raw NLI stance
    spk_pc1: List[float] = []
    spk_st: List[float] = []
    spk_arr = np.asarray(spk_idx_cells, dtype=int)
    for i in range(N):
        m = spk_arr == i
        if np.any(m):
            spk_pc1.append(float(np.mean(pc1[m])))
            spk_st.append(float(np.mean(s_arr[m])))
    if len(spk_pc1) >= 3 and float(np.std(spk_pc1)) > 1e-12 and float(np.std(spk_st)) > 1e-12:
        rho_s = spearmanr(spk_pc1, spk_st).statistic
        spk_rho = abs(float(rho_s)) if (rho_s is not None and math.isfinite(float(rho_s))) else math.nan
    else:
        spk_rho = math.nan
    return {"cell_abs_corr": c_val, "spk_abs_rho": spk_rho}


def _worker_batch_ablation(indices: List[int]) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    for idx in indices:
        tr = _G_TRACES[idx]
        tid = tr["trace_id"]
        sp = tr["spoken_mask"]
        spks = tr["speakers"]
        rds = tr["rounds"]
        recs = [
            TranscriptTurn(
                round_id=int(t.get("round", t.get("round_id", 1))),
                speaker=str(t.get("speaker", "Unknown")),
                text=str(t.get("text", "")),
            )
            for t in tr["turns"]
        ]
        Z_d = _G_TRACE_Z[tid].astype(np.float64)
        vecs = Z_d[sp]
        if len(vecs) >= 2:
            c = vecs.mean(axis=0, keepdims=True)
            dense_rms = float(np.sqrt(np.mean(np.sum((vecs - c) ** 2, axis=1))))
        else:
            dense_rms = 0.62

        per_mode: Dict[str, Any] = {"dense": _run_policy_and_extract(Z_d, sp, spks, rds, recs, "gated")}
        for mname in ("hybrid_auto", "hybrid_propA", "hybrid_propB"):
            raw_st = _G_STANCE[tid][mname].astype(np.float64)
            st_vals = raw_st[sp]
            st_std = float(np.std(st_vals)) if len(st_vals) >= 2 else 0.0
            scale = min(_G_MAX_SCALE, (_G_TARGET_RATIO * dense_rms) / max(st_std, _G_STANCE_FLOOR)) if st_std > 1e-6 else 0.0
            st_scaled = np.where(sp, raw_st * scale, 0.0)
            Z_m = np.concatenate([Z_d, st_scaled[:, :, None]], axis=2)
            per_mode[mname] = _run_policy_and_extract(Z_m, sp, spks, rds, recs, "gated")
            per_mode[f"{mname}_scale"] = scale
            per_mode[f"{mname}_achieved_ratio"] = (scale * st_std / max(dense_rms, 1e-9)) if dense_rms > 1e-9 else 0.0
        out[tid] = per_mode
    return out


def _worker_batch_sweep(indices: List[int]) -> Dict[str, Dict[str, Any]]:
    """Run shipped InteractionState + analyze_geometric_relationships across dense (r=0) and all sweep ratios."""
    out: Dict[str, Dict[str, Any]] = {}
    for idx in indices:
        tr = _G_TRACES[idx]
        tid = tr["trace_id"]
        sp = tr["spoken_mask"]
        spks = tr["speakers"]
        rds = tr["rounds"]
        recs = [
            TranscriptTurn(
                round_id=int(t.get("round", t.get("round_id", 1))),
                speaker=str(t.get("speaker", "Unknown")),
                text=str(t.get("text", "")),
            )
            for t in tr["turns"]
        ]
        Z_d = _G_TRACE_Z[tid].astype(np.float64)
        vecs = Z_d[sp]
        d_rms = (
            float(np.sqrt(np.mean(np.sum((vecs - vecs.mean(axis=0, keepdims=True)) ** 2, axis=1))))
            if len(vecs) >= 2
            else 0.0
        )

        st_d = InteractionState.from_raw(Z_d, spoken_mask=sp, rounds=rds, speakers=spks)
        res_d = analyze_geometric_relationships(state=st_d, records=recs, seed=42, n_null_shuffles=0)
        leak_d = (not res_d["bridge_applicable"]) and any(
            float(p.get("bridge_score", 0.0)) != 0.0 for p in res_d["speaker_profiles"]
        )
        raw_pA = _G_STANCE[tid]["hybrid_propA"].astype(np.float64)
        sig_d = _stance_pc1_signal(Z_d, sp, raw_pA)

        tr_out: Dict[str, Any] = {
            "dense": _compact_audit(res_d),
            "dense_leak": leak_d,
            "dense_sig": sig_d,
            "ratios": {},
        }

        for r in _G_RATIOS:
            r_key = f"{r:.3f}"
            r_entry: Dict[str, Any] = {}
            for mname in ("hybrid_auto", "hybrid_propA", "hybrid_propB"):
                raw_st = _G_STANCE[tid][mname].astype(np.float64)
                st_std = float(np.std(raw_st[sp])) if len(vecs) >= 2 else 0.0
                sc = min(_G_MAX_SCALE, (r * d_rms) / max(st_std, _G_STANCE_FLOOR)) if (d_rms > 1e-9 and st_std > 1e-6) else 0.0
                Z_m = np.concatenate([Z_d, np.where(sp, raw_st * sc, 0.0)[:, :, None]], axis=2)
                st_m = InteractionState.from_raw(Z_m, spoken_mask=sp, rounds=rds, speakers=spks)
                res_m = analyze_geometric_relationships(state=st_m, records=recs, seed=42, n_null_shuffles=0)
                r_entry[mname] = _compact_audit(res_m)
                if mname == "hybrid_propA":
                    ach = (sc * st_std / d_rms) if d_rms > 1e-9 else 0.0
                    r_entry["achieved_ratio_pA"] = ach
                    r_entry["stance_var_share_pA"] = (ach * ach) / (1.0 + ach * ach)
                    r_entry["sig_pA"] = _stance_pc1_signal(Z_m, sp, raw_st)
                elif mname == "hybrid_auto":
                    r_entry["achieved_ratio_auto"] = (sc * st_std / d_rms) if d_rms > 1e-9 else 0.0
            tr_out["ratios"][r_key] = r_entry

        out[tid] = tr_out
    return out


def _run_shipped_one(args):
    tr, Z_d, st_dict = args
    tid, sp, spks, rds = tr["trace_id"], tr["spoken_mask"], tr["speakers"], tr["rounds"]
    recs = [
        TranscriptTurn(
            int(t.get("round", t.get("round_id", 1))),
            str(t.get("speaker", "Unknown")),
            str(t.get("text", "")),
        )
        for t in tr["turns"]
    ]
    Z_d = Z_d.astype(np.float64)
    vecs = Z_d[sp]
    d_rms = float(np.sqrt(np.mean(np.sum((vecs - vecs.mean(axis=0, keepdims=True)) ** 2, axis=1)))) if len(vecs) >= 2 else 0.0
    out = {}
    st_d = InteractionState.from_raw(Z_d, spoken_mask=sp, rounds=rds, speakers=spks)
    out["dense"] = analyze_geometric_relationships(state=st_d, records=recs, seed=42, n_null_shuffles=0)
    for mname in ("hybrid_auto", "hybrid_propA", "hybrid_propB"):
        raw_st = st_dict[mname].astype(np.float64)
        st_std = float(np.std(raw_st[sp])) if len(vecs) >= 2 else 0.0
        sc = min(2.5, (0.266 * d_rms) / max(st_std, 0.05)) if (d_rms > 1e-9 and st_std > 1e-6) else 0.0
        Z_m = np.concatenate([Z_d, np.where(sp, raw_st * sc, 0.0)[:, :, None]], axis=2)
        st_m = InteractionState.from_raw(Z_m, spoken_mask=sp, rounds=rds, speakers=spks)
        out[mname] = analyze_geometric_relationships(state=st_m, records=recs, seed=42, n_null_shuffles=0)
    return tid, out


def _nanmean_round(vals: List[float], dec: int = 4) -> float | None:
    clean = [v for v in vals if v is not None and math.isfinite(v)]
    return round(float(np.mean(clean)), dec) if clean else None


def run_ablation(
    out_dir: str,
    traces_light: List[Dict[str, Any]],
    stance_mats: Dict[str, Dict[str, np.ndarray]],
    groups: Dict[str, List[str]],
    workers: int,
) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    modes_0266: Dict[str, Dict[str, Any]] = {}
    for target_r in (0.266, 0.200):
        out[f"ratio_{target_r:.3f}"] = {}
        for bb in ("minilm", "bge_base"):
            t0 = time.perf_counter()
            with open(os.path.join(out_dir, f"dense_{bb}.pkl"), "rb") as fh:
                trace_Z = pickle.load(fh)["trace_Z"]
            n = len(traces_light)
            chunks = [list(range(i, min(n, i + 40))) for i in range(0, n, 40)]
            all_audits: Dict[str, Dict[str, Any]] = {}
            with ProcessPoolExecutor(
                max_workers=workers,
                initializer=_init_worker,
                initargs=(traces_light, trace_Z, stance_mats, target_r, 0.05, 2.5),
            ) as ex:
                for part in ex.map(_worker_batch_ablation, chunks):
                    all_audits.update(part)

            by_mode = {m: {tid: all_audits[tid][m] for tid in all_audits} for m in ("dense", "hybrid_auto", "hybrid_propA", "hybrid_propB")}
            summary: Dict[str, Any] = {"elapsed_s": round(time.perf_counter() - t0, 1), "cohorts": {}}
            for gname, tids in groups.items():
                da = _aggregate_pair_over_traces(by_mode["dense"], by_mode["hybrid_auto"], tids)
                ab = _aggregate_pair_over_traces(by_mode["hybrid_propA"], by_mode["hybrid_propB"], tids)
                summary["cohorts"][gname] = {
                    "n": len(tids),
                    "achieved_ratio_auto_mean": round(float(np.mean([all_audits[t]["hybrid_auto_achieved_ratio"] for t in tids])), 4),
                    "achieved_ratio_pA_mean": round(float(np.mean([all_audits[t]["hybrid_propA_achieved_ratio"] for t in tids])), 4),
                    "D_vs_H_auto": {
                        "pass_13": da["strict_pass_13"],
                        "mean_rho_13": da["strict_mean_rho_13"],
                        "t1_pass_7": da["tier1_pass_7"],
                        "t1_rho_7": da["tier1_mean_rho_7"],
                    },
                    "H_pA_vs_H_pB": {
                        "pass_13": ab["strict_pass_13"],
                        "mean_rho_13": ab["strict_mean_rho_13"],
                        "t1_pass_7": ab["tier1_pass_7"],
                        "t1_rho_7": ab["tier1_mean_rho_7"],
                        "per_desc": {
                            k: (
                                ab["descriptors"][k]["strict_verdict"][0],
                                ab["descriptors"][k]["strict_mean_rho"],
                                ab["descriptors"][k]["strict_rho_ge_05_frac_computed"],
                            )
                            for k in ACTIVE_13_KEYS
                        },
                    },
                }
            out[f"ratio_{target_r:.3f}"][bb] = summary
            if abs(target_r - 0.266) < 1e-6:
                modes_0266[bb] = by_mode

    xb_pA = {}
    for gname, tids in groups.items():
        ev = _aggregate_pair_over_traces(modes_0266["minilm"]["hybrid_propA"], modes_0266["bge_base"]["hybrid_propA"], tids)
        xb_pA[gname] = {
            "pass_13": ev["strict_pass_13"],
            "mean_rho_13": ev["strict_mean_rho_13"],
            "t1_pass_7": ev["tier1_pass_7"],
            "t1_rho_7": ev["tier1_mean_rho_7"],
        }
    out["cross_backbone_minilm_vs_bge_propA_0266"] = xb_pA

    out_path = os.path.join(out_dir, "per_trace_rms_ablation.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    print(f"Saved per-trace RMS ablation -> {out_path}", flush=True)
    return out


def run_shipped_verification(
    out_dir: str,
    traces: List[Dict[str, Any]],
    stance_mats: Dict[str, Dict[str, np.ndarray]],
    workers: int,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    tids = [tr["trace_id"] for tr in traces]
    res_bb: Dict[str, Dict[str, Dict[str, Any]]] = {}
    summary: Dict[str, Any] = {"backbones": {}}

    for bb in ("minilm", "bge_base"):
        with open(os.path.join(out_dir, f"dense_{bb}.pkl"), "rb") as fh:
            tz = pickle.load(fh)["trace_Z"]
        tasks = [(tr, tz[tr["trace_id"]], stance_mats[tr["trace_id"]]) for tr in traces]
        by_m: Dict[str, Dict[str, Any]] = {m: {} for m in ("dense", "hybrid_auto", "hybrid_propA", "hybrid_propB")}
        leaks = 0
        app_cnt = 0
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for tid, d_out in ex.map(_run_shipped_one, tasks, chunksize=16):
                for m in by_m:
                    by_m[m][tid] = d_out[m]
                if d_out["dense"]["bridge_applicable"]:
                    app_cnt += 1
                elif any(p["bridge_score"] != 0.0 for p in d_out["dense"]["speaker_profiles"]):
                    leaks += 1
        res_bb[bb] = by_m
        da = evaluate_descriptor_pair(by_m["dense"], by_m["hybrid_auto"], tids)
        ab = evaluate_descriptor_pair(by_m["hybrid_propA"], by_m["hybrid_propB"], tids)
        summary["backbones"][bb] = {
            "bridge_applicable": app_cnt,
            "bridge_leaks_when_na": leaks,
            "dense_vs_hybrid_auto": da,
            "hybrid_propA_vs_propB": ab,
        }
        print(
            f"[{bb}] bridge_app={app_cnt}/{len(tids)} leaks={leaks} | "
            f"D-vs-H={da['pass_count_13']}/13 ({da['mean_rho_13']:+.3f}, T1={da['tier1_pass_7']}/7) | "
            f"pA-vs-pB={ab['pass_count_13']}/13 ({ab['mean_rho_13']:+.3f}, T1={ab['tier1_pass_7']}/7)",
            flush=True,
        )

    xb_d = evaluate_descriptor_pair(res_bb["minilm"]["dense"], res_bb["bge_base"]["dense"], tids)
    xb_h = evaluate_descriptor_pair(res_bb["minilm"]["hybrid_propA"], res_bb["bge_base"]["hybrid_propA"], tids)
    summary["cross_backbone_dense"] = xb_d
    summary["cross_backbone_hybrid_propA"] = xb_h
    summary["elapsed_s"] = round(time.perf_counter() - t0, 1)

    out_path = os.path.join(out_dir, "shipped_975_verification.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"Saved shipped 975-trace verification in {summary['elapsed_s']}s -> {out_path}", flush=True)
    return summary


def run_shipped_sensitivity_sweep(
    out_dir: str,
    traces_light: List[Dict[str, Any]],
    stance_mats: Dict[str, Dict[str, np.ndarray]],
    groups: Dict[str, List[str]],
    ratios: Sequence[float],
    workers: int,
) -> Dict[str, Any]:
    """Evaluate shipped KLens geometry across target_stance_ratio values on all 975 traces,
    jointly measuring within-backbone invariance, cross-backbone agreement, and PC1 stance-signal retention."""
    t0 = time.perf_counter()
    ratios_tup = tuple(float(r) for r in ratios)
    raw_results: Dict[str, Dict[str, Any]] = {}

    for bb in ("minilm", "bge_base"):
        tb0 = time.perf_counter()
        with open(os.path.join(out_dir, f"dense_{bb}.pkl"), "rb") as fh:
            trace_Z = pickle.load(fh)["trace_Z"]
        n = len(traces_light)
        chunks = [list(range(i, min(n, i + 25))) for i in range(0, n, 25)]
        bb_out: Dict[str, Dict[str, Any]] = {}
        with ProcessPoolExecutor(
            max_workers=workers,
            initializer=_init_worker,
            initargs=(traces_light, trace_Z, stance_mats, 0.266, 0.05, 2.5, ratios_tup),
        ) as ex:
            for part in ex.map(_worker_batch_sweep, chunks):
                bb_out.update(part)
        raw_results[bb] = bb_out
        print(f"[sweep] Completed {bb} across {len(ratios_tup)} ratios x {n} traces in {time.perf_counter() - tb0:.1f}s", flush=True)

    def _pack_eval(ev: Dict[str, Any]) -> Dict[str, Any]:
        br = ev["descriptors"]["bridge_score"]
        return {
            "pass_13": ev["pass_count_13"],
            "mean_rho_13": ev["mean_rho_13"],
            "t1_pass_7": ev["tier1_pass_7"],
            "t1_rho_7": ev["tier1_mean_rho_7"],
            "t1_dense_pass_4": ev["tier1_dense_pass_4"],
            "bridge_verdict": br["verdict"],
            "bridge_rho": br["mean_rho"],
            "bridge_comp": br["computed_active"],
            "bridge_na": br["not_applicable"],
        }

    report: Dict[str, Any] = {
        "ratios": list(ratios_tup),
        "stance_std_floor": 0.05,
        "max_stance_scale": 2.5,
        "n_traces": len(traces_light),
        "dense_baseline": {},
        "by_ratio": {},
    }

    # Dense r=0.0 baseline
    dense_maps = {bb: {tid: raw_results[bb][tid]["dense"] for tid in raw_results[bb]} for bb in ("minilm", "bge_base")}
    for bb in ("minilm", "bge_base"):
        bb_base: Dict[str, Any] = {}
        for gname, tids in groups.items():
            app = sum(1 for t in tids if dense_maps[bb][t]["bridge_applicable"])
            leaks = sum(1 for t in tids if raw_results[bb][t]["dense_leak"])
            bb_base[gname] = {
                "n": len(tids),
                "bridge_applicable": app,
                "bridge_leaks_when_na": leaks,
                "pc1_stance_cell_abs_corr": _nanmean_round([raw_results[bb][t]["dense_sig"]["cell_abs_corr"] for t in tids]),
                "pc1_stance_spk_abs_rho": _nanmean_round([raw_results[bb][t]["dense_sig"]["spk_abs_rho"] for t in tids]),
            }
        report["dense_baseline"][bb] = bb_base
    report["dense_baseline"]["cross_backbone_minilm_vs_bge"] = {
        gname: _pack_eval(evaluate_descriptor_pair(dense_maps["minilm"], dense_maps["bge_base"], tids))
        for gname, tids in groups.items()
    }

    # Each ratio in sweep
    for r in ratios_tup:
        r_key = f"{r:.3f}"
        r_block: Dict[str, Any] = {"backbones": {}, "cross_backbone_minilm_vs_bge_propA": {}}
        pA_maps: Dict[str, Dict[str, Any]] = {}
        for bb in ("minilm", "bge_base"):
            m_auto = {tid: raw_results[bb][tid]["ratios"][r_key]["hybrid_auto"] for tid in raw_results[bb]}
            m_pA = {tid: raw_results[bb][tid]["ratios"][r_key]["hybrid_propA"] for tid in raw_results[bb]}
            m_pB = {tid: raw_results[bb][tid]["ratios"][r_key]["hybrid_propB"] for tid in raw_results[bb]}
            pA_maps[bb] = m_pA

            cohorts_out: Dict[str, Any] = {}
            for gname, tids in groups.items():
                da = evaluate_descriptor_pair(dense_maps[bb], m_auto, tids)
                ab = evaluate_descriptor_pair(m_pA, m_pB, tids)
                base_c = report["dense_baseline"][bb][gname]["pc1_stance_cell_abs_corr"]
                base_s = report["dense_baseline"][bb][gname]["pc1_stance_spk_abs_rho"]
                cur_c = _nanmean_round([raw_results[bb][t]["ratios"][r_key]["sig_pA"]["cell_abs_corr"] for t in tids])
                cur_s = _nanmean_round([raw_results[bb][t]["ratios"][r_key]["sig_pA"]["spk_abs_rho"] for t in tids])
                cohorts_out[gname] = {
                    "n": len(tids),
                    "achieved_ratio_auto": _nanmean_round([raw_results[bb][t]["ratios"][r_key]["achieved_ratio_auto"] for t in tids]),
                    "achieved_ratio_pA": _nanmean_round([raw_results[bb][t]["ratios"][r_key]["achieved_ratio_pA"] for t in tids]),
                    "stance_var_share_pA": _nanmean_round([raw_results[bb][t]["ratios"][r_key]["stance_var_share_pA"] for t in tids]),
                    "pc1_stance_cell_abs_corr": cur_c,
                    "delta_pc1_cell_abs_corr": round(cur_c - base_c, 4) if (cur_c is not None and base_c is not None) else None,
                    "pc1_stance_spk_abs_rho": cur_s,
                    "delta_pc1_spk_abs_rho": round(cur_s - base_s, 4) if (cur_s is not None and base_s is not None) else None,
                    "D_vs_H_auto": _pack_eval(da),
                    "H_pA_vs_H_pB": _pack_eval(ab),
                }
            r_block["backbones"][bb] = cohorts_out

        for gname, tids in groups.items():
            r_block["cross_backbone_minilm_vs_bge_propA"][gname] = _pack_eval(
                evaluate_descriptor_pair(pA_maps["minilm"], pA_maps["bge_base"], tids)
            )
        report["by_ratio"][r_key] = r_block

    report["elapsed_s"] = round(time.perf_counter() - t0, 1)
    out_path = os.path.join(out_dir, "shipped_rms_sensitivity_sweep.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)

    print(f"\n=== SHIPPED 975-TRACE TARGET_STANCE_RATIO SENSITIVITY SWEEP ({report['elapsed_s']}s) ===")
    print(f"Saved -> {out_path}\n")
    xb0 = report["dense_baseline"]["cross_backbone_minilm_vs_bge"]["pooled_all_975"]
    b_m = report["dense_baseline"]["minilm"]["pooled_all_975"]
    b_b = report["dense_baseline"]["bge_base"]["pooled_all_975"]
    print(
        f"r=0.000 (pure dense) | xBB: {xb0['pass_13']}/13 ({xb0['mean_rho_13']:+.3f}, T1={xb0['t1_pass_7']}/7 {xb0['t1_rho_7']:+.3f}) | "
        f"PC1|corr| m={b_m['pc1_stance_cell_abs_corr']:.4f} b={b_b['pc1_stance_cell_abs_corr']:.4f} | "
        f"bridge leaks m={b_m['bridge_leaks_when_na']} b={b_b['bridge_leaks_when_na']}"
    )
    print(
        f"{'Ratio':<7} | {'m D-H':<18} {'m pA-pB':<18} | {'b D-H':<18} {'b pA-pB':<18} | "
        f"{'xBB m-b pA':<20} | {'Var%':>5} {'PC1|c| (Δ)':>15} {'Spk|ρ| (Δ)':>15}"
    )
    for r in ratios_tup:
        rk = f"{r:.3f}"
        rb = report["by_ratio"][rk]
        pm = rb["backbones"]["minilm"]["pooled_all_975"]
        pb = rb["backbones"]["bge_base"]["pooled_all_975"]
        px = rb["cross_backbone_minilm_vs_bge_propA"]["pooled_all_975"]
        fmt = lambda x: f"{x['pass_13']:>2}/13({x['mean_rho_13']:+.3f} T{x['t1_pass_7']})"
        print(
            f"{rk:<7} | {fmt(pm['D_vs_H_auto']):<18} {fmt(pm['H_pA_vs_H_pB']):<18} | "
            f"{fmt(pb['D_vs_H_auto']):<18} {fmt(pb['H_pA_vs_H_pB']):<18} | "
            f"{px['pass_13']:>2}/13({px['mean_rho_13']:+.3f} T{px['t1_pass_7']}/7) | "
            f"{100.0 * pm['stance_var_share_pA']:4.1f}% "
            f"{pm['pc1_stance_cell_abs_corr']:.4f}({pm['delta_pc1_cell_abs_corr']:+.4f}) "
            f"{pm['pc1_stance_spk_abs_rho']:.4f}({pm['delta_pc1_spk_abs_rho']:+.4f})"
        )
    return report


def main(argv=None) -> None:
    os.chdir(str(REPO_ROOT))
    parser = argparse.ArgumentParser(description="Verify per-trace adaptive RMS scaling and shipped KLens geometry across 975 traces")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--mode", choices=["ablation", "shipped", "sweep", "both"], default="shipped")
    parser.add_argument("--ratios", nargs="+", type=float, default=[0.15, 0.20, 0.266, 0.35, 0.45])
    parser.add_argument("--workers", type=int, default=12)
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir)
    with open(os.path.join(out_dir, "corpus_inventory.pkl"), "rb") as fh:
        inv = pickle.load(fh)
    with open(os.path.join(out_dir, "nli_scores_full.pkl"), "rb") as fh:
        nli = pickle.load(fh)

    traces = inv["traces"]
    traces_light = [
        {
            "trace_id": tr["trace_id"],
            "cohort": tr["cohort"],
            "rounds": tr["rounds"],
            "speakers": tr["speakers"],
            "turns": tr["turns"],
            "spoken_mask": tr["spoken_mask"],
        }
        for tr in traces
    ]
    groups = {c: [tr["trace_id"] for tr in traces if tr["cohort"] == c] for c in inv["cohort_order"]}
    groups["pooled_all_975"] = [tr["trace_id"] for tr in traces]

    if args.mode in ("ablation", "both"):
        run_ablation(out_dir, traces_light, nli["stance_mats"], groups, workers=args.workers)
    if args.mode in ("shipped", "both"):
        run_shipped_verification(out_dir, traces, nli["stance_mats"], workers=args.workers)
    if args.mode == "sweep":
        run_shipped_sensitivity_sweep(
            out_dir, traces_light, nli["stance_mats"], groups, ratios=args.ratios, workers=args.workers
        )


if __name__ == "__main__":
    main()
