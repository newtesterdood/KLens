from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from scripts.benchmarks.common import DEFAULT_PHILOSOPHICAL_DIR, REPO_ROOT, resolve_output_dir

ALL_STAGES = ("ingest1", "ingest2", "encode", "analyze")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Run KLens Philosophical Discourse Benchmark (Waves 1 & 2: ingest, ONNX encode, 7-question measurement suite)."
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Gitignored cache and JSON output directory (default: research/replication_data/philosophical_discourse)",
    )
    parser.add_argument(
        "--stages",
        nargs="+",
        choices=list(ALL_STAGES),
        default=list(ALL_STAGES),
        help="Subset of stages to execute in order",
    )
    parser.add_argument("--workers", type=int, default=8, help="Parallel worker processes for analysis")
    parser.add_argument("--nli-workers", type=int, default=4, help="Parallel worker processes for NLI encoding")
    parser.add_argument("--backbones", nargs="+", default=["minilm", "bge_base"])
    parser.add_argument("--precision", choices=["int8", "fp32"], default="int8")
    parser.add_argument("--n-boot", type=int, default=400, help="Bootstrap resamples for LOTO causal echo CIs")
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir, default_dir=DEFAULT_PHILOSOPHICAL_DIR)
    env = os.environ.copy()
    env["PYTHONPATH"] = f"{REPO_ROOT}:{env.get('PYTHONPATH', '')}".rstrip(":")
    env["OPENBLAS_NUM_THREADS"] = "1"
    env["OMP_NUM_THREADS"] = "1"
    env["MKL_NUM_THREADS"] = "1"

    cmds = {
        "ingest1": [sys.executable, "-m", "scripts.benchmarks.philosophical.ingest_wave1", "--output-dir", out_dir],
        "ingest2": [sys.executable, "-m", "scripts.benchmarks.philosophical.ingest_wave2", "--output-dir", out_dir],
        "encode": [
            sys.executable,
            "-m",
            "scripts.benchmarks.philosophical.encode_corpus",
            "--output-dir",
            out_dir,
            "--backbones",
            *args.backbones,
            "--precision",
            args.precision,
            "--workers",
            str(args.nli_workers),
        ],
        "analyze": [
            sys.executable,
            "-m",
            "scripts.benchmarks.philosophical.analyze_corpus",
            "--output-dir",
            out_dir,
            "--workers",
            str(args.workers),
            "--n-boot",
            str(args.n_boot),
        ],
    }

    for st in args.stages:
        print(f"\n=== Running philosophical benchmark stage: {st} ===", flush=True)
        rc = subprocess.call(cmds[st], cwd=str(REPO_ROOT), env=env)
        if rc != 0:
            print(f"Stage {st} exited with code {rc}", file=sys.stderr)
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
