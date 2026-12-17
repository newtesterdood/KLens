from __future__ import annotations

import argparse
import glob
import json
import math
import os
import sys
from typing import Any, List

from scripts.benchmarks.common import resolve_output_dir


def _walk_check_finite(obj: Any, path: str, bad: List[str]) -> None:
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            bad.append(f"{path}={obj}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            _walk_check_finite(v, f"{path}.{k}", bad)
    elif isinstance(obj, list):
        for idx, v in enumerate(obj):
            _walk_check_finite(v, f"{path}[{idx}]", bad)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Stage 5: Verify full-corpus JSON integrity and 3-way exclusivity")
    parser.add_argument("--output-dir", default=None)
    args = parser.parse_args(argv)
    out_dir = resolve_output_dir(args.output_dir)

    json_files = sorted(glob.glob(os.path.join(out_dir, "*.json")))
    print(f"Verifying {len(json_files)} JSON files in {out_dir} ...")
    all_ok = True
    for jf in json_files:
        data = json.load(open(jf, encoding="utf-8"))
        bad: List[str] = []
        _walk_check_finite(data, os.path.basename(jf), bad)
        if bad:
            print(f"  [FAIL] {os.path.basename(jf)}: {len(bad)} non-finite values: {bad[:5]}")
            all_ok = False
        else:
            print(f"  [OK]   {os.path.basename(jf)} ({os.path.getsize(jf) / 1e6:.2f} MB) — 0 NaNs/Infs")

    inv_path = os.path.join(out_dir, "inventory_audit.json")
    if os.path.exists(inv_path):
        inv = json.load(open(inv_path, encoding="utf-8"))
        t = inv["totals"]
        assert t["total_attempted"] == t["total_loaded_suite_b"] + t["total_deduplicated_or_excluded_from_corpus"]
        assert t["total_loaded_suite_b"] == t["total_loaded_suite_a"] + t["total_excluded_suite_a_only"]
        print(
            f"  [OK]   Inventory accounting exact: {t['total_attempted']} attempted = "
            f"{t['total_loaded_suite_b']} Suite B + {t['total_deduplicated_or_excluded_from_corpus']} dedup/excl "
            f"({t['total_loaded_suite_a']} Suite A)"
        )

    n_checks = 0
    sb_w_path = os.path.join(out_dir, "suite_b_within_backbone.json")
    if os.path.exists(sb_w_path):
        sb_w = json.load(open(sb_w_path, encoding="utf-8"))
        for bname, pmap in sb_w["within_backbone"].items():
            for pol, pair_map in pmap.items():
                for pair_name, gmap in pair_map.items():
                    for gname, gres in gmap.items():
                        M = gres["n_traces"]
                        for dkey, dres in gres["descriptors"].items():
                            s = dres["computed_active"] + dres["not_applicable"] + dres["sparse_zero"]
                            if s != M:
                                print(f"  [FAIL] Count mismatch {bname}/{pol}/{pair_name}/{gname}/{dkey}: {s} != {M}")
                                all_ok = False
                            n_checks += 1
    sb_c_path = os.path.join(out_dir, "suite_b_cross_backbone.json")
    if os.path.exists(sb_c_path):
        sb_c = json.load(open(sb_c_path, encoding="utf-8"))
        for rep, pair_map in sb_c["cross_backbone"].items():
            for pkey, gmap in pair_map.items():
                for gname, gres in gmap.items():
                    M = gres["n_traces"]
                    for dkey, dres in gres["descriptors"].items():
                        s = dres["computed_active"] + dres["not_applicable"] + dres["sparse_zero"]
                        if s != M:
                            print(f"  [FAIL] Cross count mismatch {rep}/{pkey}/{gname}/{dkey}: {s} != {M}")
                            all_ok = False
                        n_checks += 1
    if n_checks:
        print(f"  [OK]   Suite B 3-way exclusivity verified across {n_checks} descriptor-cohort cells")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
