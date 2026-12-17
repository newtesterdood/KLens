from __future__ import annotations

import argparse
import json
import os
import pickle
import time
from typing import Any, Dict

import numpy as np

from klens.encoders import OnnxDenseTextEncoder, get_backbone_spec
from scripts.benchmarks.common import BACKBONE_KEY_TO_PRESET, REPO_ROOT, resolve_output_dir

BACKBONE_ORDER = ["minilm", "bge_base", "e5_base", "gte_modernbert"]


def encode_backbone(
    bname: str,
    inv: Dict[str, Any],
    out_dir: str,
    intra_threads: int = 8,
    batch_size: int = 32,
    precision: str = "int8",
) -> Dict[str, Any]:
    out_pkl = os.path.join(out_dir, f"dense_{bname}.pkl")
    preset = BACKBONE_KEY_TO_PRESET.get(bname, bname)
    spec = get_backbone_spec(preset)
    print(f"\n[{bname}] Starting full-corpus dense encoding ({spec.repo_id}, {precision}) ...", flush=True)

    t_load = time.perf_counter()
    enc = OnnxDenseTextEncoder(
        backbone=preset,
        precision=precision,
        batch_size=batch_size,
        intra_threads=intra_threads,
    )
    enc._ensure_loaded()
    load_time_s = time.perf_counter() - t_load

    traces = inv["traces"]
    cohort_order = inv["cohort_order"]
    trace_Z: Dict[str, np.ndarray] = {}
    cohort_telemetry: Dict[str, Any] = {}

    t_all = time.perf_counter()
    total_unique_encoded = 0

    for cname in cohort_order:
        ctr = [tr for tr in traces if tr["cohort"] == cname]
        cohort_texts = [v for tr in ctr for v in tr["text_grid"].values() if v]
        cohort_unique = list(dict.fromkeys(cohort_texts))
        new_unique = [t for t in cohort_unique if t not in enc._cache]
        new_sorted = sorted(new_unique, key=len)

        tc0 = time.perf_counter()
        if new_sorted:
            enc.encode_texts(new_sorted)
        dt_enc = time.perf_counter() - tc0
        total_unique_encoded += len(new_unique)

        for tr in ctr:
            T, N = tr["T"], tr["N"]
            Z = np.zeros((T, N, spec.dim), dtype=np.float32)
            grid = tr["text_grid"]
            rounds = tr["rounds"]
            speakers = tr["speakers"]
            for ti, r in enumerate(rounds):
                for si, s in enumerate(speakers):
                    txt = grid[(r, s)]
                    if txt:
                        Z[ti, si] = enc._cache[" ".join(str(txt).split())]
            if not np.all(np.isfinite(Z)):
                raise RuntimeError(f"Non-finite embedding produced for {bname} on {tr['trace_id']}")
            trace_Z[tr["trace_id"]] = Z

        n_new = len(new_unique)
        tps = n_new / max(dt_enc, 1e-6)
        cohort_telemetry[cname] = {
            "n_traces": len(ctr),
            "n_spoken_cells": len(cohort_texts),
            "n_unique_cohort_texts": len(cohort_unique),
            "n_new_unique_encoded": n_new,
            "encode_s": round(dt_enc, 3),
            "texts_per_sec": round(tps, 2),
            "ms_per_unique_text": round(1000.0 * dt_enc / max(n_new, 1), 3),
        }
        print(
            f"  [{bname}] {cname:<20}: {len(ctr):>3} traces | {n_new:>5} uniq texts in {dt_enc:6.2f}s ({tps:6.1f} texts/sec)",
            flush=True,
        )

    total_encode_s = time.perf_counter() - t_all
    telemetry = {
        "backbone": bname,
        "spec": {
            "name": spec.name,
            "repo_id": spec.repo_id,
            "onnx_file": enc.onnx_file,
            "pooling": enc.pooling,
            "prefix": enc.prefix,
            "max_length": enc.max_length,
            "dim": spec.dim,
            "pad_id": enc.pad_id,
            "precision": precision,
        },
        "load_time_s": round(load_time_s, 3),
        "intra_threads": intra_threads,
        "batch_size": batch_size,
        "total_traces": len(traces),
        "total_unique_encoded": total_unique_encoded,
        "total_encode_s": round(total_encode_s, 2),
        "overall_texts_per_sec": round(total_unique_encoded / max(total_encode_s, 1e-6), 2),
        "cohorts": cohort_telemetry,
    }

    with open(out_pkl, "wb") as fh:
        pickle.dump(
            {"backbone": bname, "telemetry": telemetry, "trace_Z": trace_Z},
            fh,
            protocol=pickle.HIGHEST_PROTOCOL,
        )
    print(f"[{bname}] Saved {out_pkl} ({os.path.getsize(out_pkl) / 1e6:.1f} MB) in {total_encode_s:.1f}s", flush=True)
    return telemetry


def main(argv=None) -> None:
    os.chdir(str(REPO_ROOT))
    parser = argparse.ArgumentParser(description="Stage 2a: Multi-backbone ONNX dense encoding")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--backbones", nargs="+", default=BACKBONE_ORDER)
    parser.add_argument("--precision", choices=["int8", "fp32"], default="int8")
    parser.add_argument("--intra-threads", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir)
    inv = pickle.load(open(os.path.join(out_dir, "corpus_inventory.pkl"), "rb"))
    summary_path = os.path.join(out_dir, "dense_encoding_telemetry.json")
    summary = json.load(open(summary_path, encoding="utf-8")) if os.path.exists(summary_path) else {"backbones": {}}

    for bname in args.backbones:
        out_pkl = os.path.join(out_dir, f"dense_{bname}.pkl")
        if os.path.exists(out_pkl) and not args.force:
            print(f"[{bname}] Checkpoint {out_pkl} exists; skipping (use --force to re-run).", flush=True)
            if bname not in summary["backbones"]:
                summary["backbones"][bname] = pickle.load(open(out_pkl, "rb"))["telemetry"]
            continue
        tel = encode_backbone(
            bname,
            inv,
            out_dir=out_dir,
            intra_threads=args.intra_threads,
            batch_size=args.batch_size,
            precision=args.precision,
        )
        summary["backbones"][bname] = tel
        with open(summary_path, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)

    with open(summary_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)
    print(f"\nUpdated dense telemetry -> {summary_path}", flush=True)


if __name__ == "__main__":
    main()
