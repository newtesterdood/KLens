#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.benchmarks.rosetta.analyze_rosetta import DEFAULT_ROSETTA_BACKBONES, run_rosetta_and_congruence_benchmark
from scripts.benchmarks.rosetta.directionality_positive_control import run_positive_control_sweep
from scripts.benchmarks.rosetta.ingest_rosetta import ingest_rosetta_corpus


def main() -> None:
    parser = argparse.ArgumentParser(
        description="KLens Rosetta Stone 4-Language Zero-OCR Benchmark, Q7 Positive-Control Calibration, and Segmentation Congruence Runner"
    )
    parser.add_argument(
        "--stages",
        default="positive-control,ingest,rosetta",
        help="Comma-separated stages to execute: positive-control, ingest, rosetta",
    )
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=Path("out/rosetta_benchmark"),
        help="Working directory for on-demand public-domain fetches, caches, and JSON results (never committed to git).",
    )
    parser.add_argument(
        "--backbones",
        default=",".join(DEFAULT_ROSETTA_BACKBONES),
        help="Comma-separated KLens backbone presets (e.g., me5-base,pm-mpnet,pm-minilm,minilm).",
    )
    parser.add_argument(
        "--empirical-cache-dir",
        type=Path,
        default=None,
        help="Optional cache directory containing dense_minilm.pkl and prepared_traces.pkl for empirical 48d subspace extraction.",
    )
    args = parser.parse_args()

    stages = [s.strip().lower() for s in args.stages.split(",") if s.strip()]
    backbones = [b.strip() for b in args.backbones.split(",") if b.strip()]
    args.work_dir.mkdir(parents=True, exist_ok=True)

    if "positive-control" in stages:
        out_pc = args.work_dir / "results" / "directionality_positive_control.json"
        res_pc = run_positive_control_sweep(out_path=out_pc, empirical_cache_dir=args.empirical_cache_dir)
        print(f"[positive-control] MDE summary -> {res_pc['mde_summary']}")

    if "ingest" in stages:
        res_ing = ingest_rosetta_corpus(args.work_dir)
        print(f"[ingest] Mencius 4-way align={res_ing['mencius_audit']['alignment']['four_way_alignment_rate']:.4f}, traces={len(res_ing['traces'])}")

    if "rosetta" in stages:
        res_ros = run_rosetta_and_congruence_benchmark(args.work_dir, backbones=backbones)
        print(f"[rosetta] Completed backbones={list(res_ros['by_backbone'].keys())} in {res_ros['elapsed_s']}s")


if __name__ == "__main__":
    main()
