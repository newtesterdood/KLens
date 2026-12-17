from __future__ import annotations

import argparse
import json
import os
import pickle
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Dict, List, Tuple

import numpy as np

from klens.calibration import evaluate_descriptor_pair
from klens.geometry import analyze_geometric_relationships
from klens.models import TranscriptTurn
from klens.state import InteractionState
from scripts.benchmarks.common import REPO_ROOT, resolve_output_dir
from scripts.benchmarks.stage3_suite_b import (
    ACTIVE_13_KEYS,
    _aggregate_pair_over_traces,
    _run_policy_and_extract,
)

_G_TRACES: List[Dict[str, Any]] = []
_G_TRACE_Z: Dict[str, np.ndarray] = {}
_G_STANCE: Dict[str, Dict[str, np.ndarray]] = {}
_G_TARGET_RATIO: float = 0.266
_G_STANCE_FLOOR: float = 0.05
_G_MAX_SCALE: float = 2.5


def _init_worker(traces, trace_z, stance_mats, target_ratio, stance_floor, max_scale):
    global _G_TRACES, _G_TRACE_Z, _G_STANCE, _G_TARGET_RATIO, _G_STANCE_FLOOR, _G_MAX_SCALE
    _G_TRACES = traces
    _G_TRACE_Z = trace_z
    _G_STANCE = stance_mats
    _G_TARGET_RATIO = target_ratio
    _G_STANCE_FLOOR = stance_floor
    _G_MAX_SCALE = max_scale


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


def main(argv=None) -> None:
    os.chdir(str(REPO_ROOT))
    parser = argparse.ArgumentParser(description="Verify per-trace adaptive RMS scaling and shipped KLens geometry across 975 traces")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--mode", choices=["ablation", "shipped", "both"], default="shipped")
    parser.add_argument("--workers", type=int, default=8)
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


if __name__ == "__main__":
    main()
