from __future__ import annotations

import argparse
import os
import subprocess
import sys

from scripts.benchmarks.common import REPO_ROOT, resolve_output_dir

ALL_STAGES = ("1", "2a", "2b", "3", "4", "rms", "5", "report")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Run KLens full-corpus multi-backbone benchmark pipeline (Stages 1-5 + per-trace RMS + report)."
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Cache and JSON output directory (default: research/replication_data/full_corpus)",
    )
    parser.add_argument(
        "--stages",
        nargs="+",
        choices=list(ALL_STAGES),
        default=list(ALL_STAGES),
        help="Subset of stages to execute in order",
    )
    parser.add_argument("--workers", type=int, default=8, help="Parallel worker processes for Suite A/B")
    parser.add_argument("--nli-workers", type=int, default=4, help="Parallel worker processes for Stage 2b NLI")
    parser.add_argument("--backbones", nargs="+", default=["minilm", "bge_base", "e5_base", "gte_modernbert"])
    parser.add_argument("--precision", choices=["int8", "fp32"], default="int8")
    parser.add_argument("--report-out", default="docs/FULL_CORPUS_BENCHMARK_REPORT.md")
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir)
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{REPO_ROOT}:{env.get('PYTHONPATH', '')}".rstrip(":")
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["KLENS_BENCHMARK_DIR"] = out_dir

    cmds = {
        "1": [sys.executable, "-m", "scripts.benchmarks.stage1_inventory", "--output-dir", out_dir],
        "2a": [
            sys.executable,
            "-m",
            "scripts.benchmarks.stage2a_encode_dense",
            "--output-dir",
            out_dir,
            "--precision",
            args.precision,
            "--backbones",
            *args.backbones,
        ],
        "2b": [
            sys.executable,
            "-m",
            "scripts.benchmarks.stage2b_nli_pass",
            "--output-dir",
            out_dir,
            "--workers",
            str(args.nli_workers),
        ],
        "3": [
            sys.executable,
            "-m",
            "scripts.benchmarks.stage3_suite_b",
            "--output-dir",
            out_dir,
            "--workers",
            str(args.workers),
        ],
        "4": [
            sys.executable,
            "-m",
            "scripts.benchmarks.stage4_suite_a",
            "--output-dir",
            out_dir,
            "--workers",
            str(args.workers),
        ],
        "rms": [
            sys.executable,
            "-m",
            "scripts.benchmarks.verify_per_trace_rms",
            "--output-dir",
            out_dir,
            "--mode",
            "both",
            "--workers",
            str(args.workers),
        ],
        "5": [sys.executable, "-m", "scripts.benchmarks.stage5_verify", "--output-dir", out_dir],
        "report": [
            sys.executable,
            "-m",
            "scripts.benchmarks.build_full_report",
            "--input-dir",
            out_dir,
            "--output",
            args.report_out,
        ],
    }

    for st in args.stages:
        print(f"\n=== Running full-corpus benchmark stage: {st} ===", flush=True)
        rc = subprocess.call(cmds[st], cwd=str(REPO_ROOT), env=env)
        if rc != 0:
            print(f"Stage {st} exited with code {rc}", file=sys.stderr)
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
