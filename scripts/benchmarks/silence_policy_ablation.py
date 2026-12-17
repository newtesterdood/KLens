from __future__ import annotations

import argparse
import json
import os
import pickle
import time
from typing import Dict, List, Optional

import numpy as np

import klens.geometry as kgeom
from klens.encoders import HybridSemanticStanceEncoder, OnnxDenseTextEncoder, OnnxNliStanceScorer
from klens.models import TranscriptTurn
from klens.spectral import _compute_centered_delta as _orig_centered_delta
from klens.spectral import apply_silent_speaker_carry_forward
from scripts.benchmarks.common import (
    DEFAULT_SILENCE_OUT_DIR,
    INSTITUTIONAL_SPECS,
    NEG_PROP_A,
    NEG_PROP_B,
    REPO_ROOT,
    compute_silence_weights,
    resolve_output_dir,
    turns_to_grid,
)
from scripts.calibrate_geometry_consistency import DESCRIPTORS, _compare_pair
from scripts.replicate_real_app import ensure_negotiation_cache


def _run_clean_policy(
    Z_cf: np.ndarray,
    appeared: np.ndarray,
    spoken: np.ndarray,
    spks: List[str],
    rds: List[int],
    recs: List[TranscriptTurn],
    mode: str,
    lam: Optional[float],
) -> Dict[str, object]:
    if mode == "gated":
        kgeom._compute_centered_delta = _orig_centered_delta
        return kgeom.analyze_geometric_relationships(
            Z_cf,
            speakers=spks,
            rounds=rds,
            records=recs,
            active_mask=appeared,
            spoken_mask=spoken,
            seed=42,
            n_null_shuffles=0,
        )

    weights = compute_silence_weights(spoken, lam)

    if mode == "naive_AB_mutateZ":
        T, _, _ = Z_cf.shape
        Z_mut = Z_cf.copy()
        for t in range(T):
            act = np.where(appeared[t])[0]
            if len(act) == 0:
                continue
            w_t = weights[t, act]
            ws = float(np.sum(w_t))
            c_w = (w_t[:, None] * Z_cf[t, act]).sum(axis=0) / ws if ws > 1e-12 else Z_cf[t, act].mean(axis=0)
            for i in act:
                if not spoken[t, i]:
                    Z_mut[t, i] = weights[t, i] * Z_cf[t, i] + (1.0 - weights[t, i]) * c_w
        kgeom._compute_centered_delta = _orig_centered_delta
        return kgeom.analyze_geometric_relationships(
            Z_mut,
            speakers=spks,
            rounds=rds,
            records=recs,
            active_mask=appeared,
            spoken_mask=spoken,
            seed=42,
            n_null_shuffles=0,
        )

    def _patched_centered_delta(Z_in: np.ndarray, active_mask: Optional[np.ndarray] = None):
        T, N, d = Z_in.shape
        mask = appeared if active_mask is None else np.asarray(active_mask, dtype=bool)
        Z_mean = np.zeros((T, d), dtype=float)
        Delta_3d = np.zeros((T, N, d), dtype=float)
        for t in range(T):
            act = np.where(mask[t])[0]
            if len(act) == 0:
                c = Z_in[t].mean(axis=0)
                Z_mean[t] = c
                Delta_3d[t] = Z_in[t] - c
                continue
            c_unw = Z_in[t, act].mean(axis=0)
            w_t = weights[t, act]
            ws = float(np.sum(w_t))
            c_w = (w_t[:, None] * Z_in[t, act]).sum(axis=0) / ws if ws > 1e-12 else c_unw

            if mode == "true_mechA":
                Z_mean[t] = c_w
                Delta_3d[t, act] = Z_in[t, act] - c_w
            elif mode == "true_mechB_clean":
                Z_mean[t] = c_unw
                for i in act:
                    scale = 1.0 if spoken[t, i] else weights[t, i]
                    Delta_3d[t, i] = scale * (Z_in[t, i] - c_unw)
            elif mode == "true_AB_clean":
                Z_mean[t] = c_w
                for i in act:
                    scale = 1.0 if spoken[t, i] else weights[t, i]
                    Delta_3d[t, i] = scale * (Z_in[t, i] - c_w)
            else:
                raise ValueError(mode)
        return Delta_3d.reshape(T, N * d), Z_mean

    try:
        kgeom._compute_centered_delta = _patched_centered_delta
        return kgeom.analyze_geometric_relationships(
            Z_cf,
            speakers=spks,
            rounds=rds,
            records=recs,
            active_mask=appeared,
            spoken_mask=spoken,
            seed=42,
            n_null_shuffles=0,
        )
    finally:
        kgeom._compute_centered_delta = _orig_centered_delta


def main(argv=None) -> None:
    os.chdir(str(REPO_ROOT))
    parser = argparse.ArgumentParser(description="25-trace clean Mechanism A vs B vs Clean A+B vs Z-mutating silence policy ablation")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--backbone", default="minilm")
    parser.add_argument("--force-encode", action="store_true")
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir, default_dir=DEFAULT_SILENCE_OUT_DIR)
    cache_path = os.path.join(out_dir, f"encoded_25_traces_{args.backbone}.pkl")
    out_path = os.path.join(out_dir, "true_mechAB_results.json")

    t0 = time.perf_counter()
    if os.path.exists(cache_path) and not args.force_encode:
        with open(cache_path, "rb") as fh:
            trace_specs, encoded = pickle.load(fh)
        print(f"Loaded cached 25 encoded traces in {time.perf_counter() - t0:.1f}s", flush=True)
    else:
        shared_dense = OnnxDenseTextEncoder(backbone=args.backbone)
        shared_nli = OnnxNliStanceScorer()
        trace_specs: List[Dict[str, object]] = []
        for sp in INSTITUTIONAL_SPECS:
            if not os.path.exists(sp["path"]):
                continue
            if sp["path"].endswith(".jsonl"):
                with open(sp["path"], encoding="utf-8") as fh:
                    raw = [json.loads(line) for line in fh if line.strip()]
            else:
                with open(sp["path"], encoding="utf-8") as fh:
                    obj = json.load(fh)
                raw = obj if isinstance(obj, list) else obj.get("turns", [])
            trace_specs.append(
                {
                    "id": sp["id"],
                    "group": "institutional",
                    "prop_a": sp["prop_a"],
                    "prop_b": sp["prop_b"],
                    "turns": raw,
                }
            )
        neg_all = ensure_negotiation_cache()
        for item in [x for x in neg_all if x.get("regime") == "targeted_adv"][:6] + [
            x for x in neg_all if x.get("regime") == "all_coop"
        ][:6]:
            trace_specs.append(
                {
                    "id": str(item["id"]),
                    "group": f"neg_{item.get('regime', 'unk')}",
                    "prop_a": NEG_PROP_A,
                    "prop_b": NEG_PROP_B,
                    "turns": item["turns"],
                }
            )

        encoded: Dict[str, Dict[str, tuple]] = {}
        for spec in trace_specs:
            tid = str(spec["id"])
            records, rounds, speakers, grid, spoken = turns_to_grid(spec["turns"])
            encoded[tid] = {}
            encs = {
                "dense": shared_dense,
                "hybrid_auto": HybridSemanticStanceEncoder(None, dense_encoder=shared_dense, nli_scorer=shared_nli),
                "hybrid_propA": HybridSemanticStanceEncoder(str(spec["prop_a"]), dense_encoder=shared_dense, nli_scorer=shared_nli),
                "hybrid_propB": HybridSemanticStanceEncoder(str(spec["prop_b"]), dense_encoder=shared_dense, nli_scorer=shared_nli),
            }
            for ename, enc in encs.items():
                Z_raw, _ = enc.encode_grid(grid, rounds, speakers)
                Z_cf, appeared = apply_silent_speaker_carry_forward(Z_raw, spoken_mask=spoken)
                encoded[tid][ename] = (Z_cf, appeared, spoken, records, rounds, speakers)
        with open(cache_path, "wb") as fh:
            pickle.dump((trace_specs, encoded), fh)
        print(f"Encoded & cached 25 traces in {time.perf_counter() - t0:.1f}s -> {cache_path}", flush=True)

    policies = [
        ("gated", "gated", 0.0),
        ("trueA_030", "true_mechA", 0.30),
        ("trueA_070", "true_mechA", 0.70),
        ("trueA_inf", "true_mechA", None),
        ("trueB_030", "true_mechB_clean", 0.30),
        ("trueAB_030", "true_AB_clean", 0.30),
        ("trueAB_070", "true_AB_clean", 0.70),
        ("mutZ_AB_030", "naive_AB_mutateZ", 0.30),
    ]

    M = len(trace_specs)
    audits: Dict[str, Dict[str, Dict[str, Dict[str, object]]]] = {}
    for pname, pmode, lam in policies:
        audits[pname] = {}
        for spec in trace_specs:
            tid = str(spec["id"])
            audits[pname][tid] = {}
            for ename in ("dense", "hybrid_auto", "hybrid_propA", "hybrid_propB"):
                Z_cf, app, spk, recs, rds, spks = encoded[tid][ename]
                audits[pname][tid][ename] = _run_clean_policy(Z_cf, app, spk, spks, rds, recs, pmode, lam)

    summary: Dict[str, Dict[str, Dict[str, object]]] = {}
    per_trace_dump: Dict[str, Dict[str, Dict[str, Dict[str, object]]]] = {}
    for pname, _, _ in policies:
        summary[pname] = {}
        per_trace_dump[pname] = {}
        for pair_name, ea, eb in [
            ("dense_vs_hybrid_auto", "dense", "hybrid_auto"),
            ("hybrid_propA_vs_propB", "hybrid_propA", "hybrid_propB"),
        ]:
            summary[pname][pair_name] = {}
            per_trace_dump[pname][pair_name] = {}
            for key, signed, _ in DESCRIPTORS:
                rhos: List[float] = []
                rho_pass = top_pass = sign_pass = zeros = 0
                pt_map: Dict[str, object] = {}
                for spec in trace_specs:
                    tid = str(spec["id"])
                    c = _compare_pair(audits[pname][tid][ea], audits[pname][tid][eb], key, signed)
                    pt_map[tid] = {"rho": c["rho"], "top": c["top_agree"], "sign": c["sign_agree"]}
                    if c["rho_status"] == "both_zero":
                        zeros += 1
                    if c["rho"] is not None:
                        rhos.append(float(c["rho"]))
                        if float(c["rho"]) >= 0.5:
                            rho_pass += 1
                    if c["top_agree"] is True:
                        top_pass += 1
                    if signed and c["sign_agree"] is True:
                        sign_pass += 1
                active_n = M - zeros
                if active_n < int(0.4 * M):
                    verdict = "SPARSE"
                else:
                    rho_ok = (rho_pass / float(M)) >= 0.80
                    top_ok = (top_pass / float(M)) >= 0.60
                    sign_ok = True if not signed else ((sign_pass / float(M)) >= 0.80)
                    verdict = "PASS" if (rho_ok and top_ok and sign_ok) else "FAIL"
                summary[pname][pair_name][key] = {
                    "verdict": verdict,
                    "rho_pass": rho_pass,
                    "top_pass": top_pass,
                    "sign_pass": sign_pass if signed else None,
                    "mean_rho": round(float(np.mean(rhos)), 3) if rhos else None,
                    "zeros": zeros,
                }
                per_trace_dump[pname][pair_name][key] = pt_map

    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(
            {
                "elapsed_s": round(time.perf_counter() - t0, 1),
                "n_traces": M,
                "trace_ids": [str(s["id"]) for s in trace_specs],
                "summary": summary,
                "per_trace": per_trace_dump,
            },
            fh,
            indent=2,
        )
    print(f"Completed clean Mechanism A vs B silence ablation in {time.perf_counter() - t0:.1f}s -> {out_path}")


if __name__ == "__main__":
    main()
