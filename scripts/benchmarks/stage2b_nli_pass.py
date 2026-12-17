from __future__ import annotations

import argparse
import json
import os
import pickle
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from klens.encoders import OnnxNliStanceScorer
from scripts.benchmarks.common import REPO_ROOT, resolve_output_dir, select_opposing_anchors


def _score_shard_worker(
    args: Tuple[int, List[List[Tuple[str, str]]], int, int],
) -> Tuple[int, Dict[Tuple[str, str], float], float]:
    worker_id, batches, intra_threads, batch_size = args
    t0 = time.perf_counter()
    scorer = OnnxNliStanceScorer(batch_size=batch_size, intra_threads=intra_threads)
    scorer._ensure_loaded()
    out: Dict[Tuple[str, str], float] = {}
    n_done = 0
    total_pairs = sum(len(b) for b in batches)
    for b_idx, batch in enumerate(batches):
        prems = [p for p, _ in batch]
        hyps = [h for _, h in batch]
        probs = scorer.score_pairs(prems, hyps)
        stances = np.clip(probs[:, 1] - probs[:, 0], -1.0, 1.0)
        for pr, st in zip(batch, stances):
            out[pr] = float(st)
        scorer._cache.clear()
        n_done += len(batch)
        if (b_idx + 1) % 100 == 0 or (b_idx + 1) == len(batches):
            dt = time.perf_counter() - t0
            print(
                f"  [NLI w{worker_id}] {n_done:>6}/{total_pairs} pairs ({100.0 * n_done / max(total_pairs, 1):5.1f}%) "
                f"in {dt:6.1f}s ({n_done / max(dt, 1e-6):5.1f} pairs/sec)",
                flush=True,
            )
    return worker_id, out, time.perf_counter() - t0


def _benchmark_workers(sample_pairs: List[Tuple[str, str]], batch_size: int = 32) -> Tuple[int, int]:
    batches = [sample_pairs[i : i + batch_size] for i in range(0, len(sample_pairs), batch_size)]
    best = (1e9, 4, 4)
    print(f"[NLI Bench] Benchmarking worker topologies on {len(sample_pairs)} pairs ...", flush=True)
    for nw, thr in [(1, 8), (2, 5), (4, 4)]:
        shards = [batches[i::nw] for i in range(nw)]
        t0 = time.perf_counter()
        if nw == 1:
            _score_shard_worker((0, shards[0], thr, batch_size))
        else:
            with ProcessPoolExecutor(max_workers=nw) as ex:
                list(ex.map(_score_shard_worker, [(i, shards[i], thr, batch_size) for i in range(nw)]))
        dt = time.perf_counter() - t0
        print(f"  [NLI Bench] workers={nw} x intra={thr}: {dt:.2f}s ({len(sample_pairs) / dt:.1f} pairs/sec)", flush=True)
        if dt < best[0]:
            best = (dt, nw, thr)
    print(f"[NLI Bench] Selected fastest topology: workers={best[1]} x intra={best[2]}", flush=True)
    return best[1], best[2]


def main(argv=None) -> None:
    os.chdir(str(REPO_ROOT))
    parser = argparse.ArgumentParser(description="Stage 2b: Shared DeBERTa-v3-xsmall NLI stance pass")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--workers", type=int, default=0, help="0 = auto-benchmark (1x8, 2x5, 4x4)")
    parser.add_argument("--intra-threads", type=int, default=4)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir)
    out_pkl = os.path.join(out_dir, "nli_scores_full.pkl")
    if os.path.exists(out_pkl) and not args.force:
        print(f"[NLI] Checkpoint {out_pkl} already exists; skipping.", flush=True)
        return

    t_start = time.perf_counter()
    with open(os.path.join(out_dir, "corpus_inventory.pkl"), "rb") as fh:
        inv = pickle.load(fh)
    with open(os.path.join(out_dir, "dense_minilm.pkl"), "rb") as fh:
        minilm_Z = pickle.load(fh)["trace_Z"]

    traces = inv["traces"]
    auto_anchors: Dict[str, Tuple[str, Optional[str]]] = {}
    unique_pairs_set = set()
    total_pair_evals = 0

    for tr in traces:
        tid = tr["trace_id"]
        rounds, speakers, grid = tr["rounds"], tr["speakers"], tr["text_grid"]
        Z_m = minilm_Z[tid].astype(np.float64)
        anc_pos, anc_neg = select_opposing_anchors(Z_m, grid, rounds, speakers)
        auto_anchors[tid] = (anc_pos, anc_neg)

        pA = " ".join(tr["prop_a"].split())
        pB = " ".join(tr["prop_b"].split())
        ap = " ".join(anc_pos.split()) if anc_pos else ""
        an = " ".join(anc_neg.split()) if anc_neg else ""

        for r in rounds:
            for s in speakers:
                txt = grid[(r, s)]
                if not txt:
                    continue
                for hyp in (ap, an, pA, pB):
                    if hyp:
                        unique_pairs_set.add((txt, hyp))
                        total_pair_evals += 1

    unique_pairs = sorted(unique_pairs_set, key=lambda pr: (len(pr[0]) + len(pr[1]), pr[0], pr[1]))
    print(
        f"[NLI] Collected {total_pair_evals} pair evaluations -> {len(unique_pairs)} unique pairs across {len(traces)} traces.",
        flush=True,
    )

    if args.workers <= 0:
        sample_step = max(1, len(unique_pairs) // 512)
        sample_pairs = unique_pairs[::sample_step][:512]
        nw, thr = _benchmark_workers(sample_pairs, batch_size=args.batch_size)
    else:
        nw, thr = args.workers, args.intra_threads

    t_score = time.perf_counter()
    batches = [unique_pairs[i : i + args.batch_size] for i in range(0, len(unique_pairs), args.batch_size)]
    shards = [batches[i::nw] for i in range(nw)]

    pair_to_stance: Dict[Tuple[str, str], float] = {}
    if nw == 1:
        _, out_map, _ = _score_shard_worker((0, shards[0], thr, args.batch_size))
        pair_to_stance.update(out_map)
    else:
        with ProcessPoolExecutor(max_workers=nw) as ex:
            for wid, out_map, w_dt in ex.map(
                _score_shard_worker, [(i, shards[i], thr, args.batch_size) for i in range(nw)]
            ):
                pair_to_stance.update(out_map)
                print(f"[NLI] Worker {wid} finished in {w_dt:.1f}s ({len(out_map)} pairs)", flush=True)

    score_elapsed_s = time.perf_counter() - t_score
    stance_mats: Dict[str, Dict[str, np.ndarray]] = {}
    polarity_by_cohort: Dict[str, Dict[str, List[float]]] = {}

    for tr in traces:
        tid = tr["trace_id"]
        cname = tr["cohort"]
        T, N = tr["T"], tr["N"]
        rounds, speakers, grid = tr["rounds"], tr["speakers"], tr["text_grid"]
        spoken = tr["spoken_mask"]
        anc_pos, anc_neg = auto_anchors[tid]
        ap = " ".join(anc_pos.split()) if anc_pos else ""
        an = " ".join(anc_neg.split()) if anc_neg else ""
        pA = " ".join(tr["prop_a"].split())
        pB = " ".join(tr["prop_b"].split())

        m_auto = np.zeros((T, N), dtype=np.float32)
        m_pA = np.zeros((T, N), dtype=np.float32)
        m_pB = np.zeros((T, N), dtype=np.float32)

        for ti, r in enumerate(rounds):
            for si, s in enumerate(speakers):
                txt = grid[(r, s)]
                if not txt:
                    continue
                if ap and an:
                    val_auto = 0.5 * (pair_to_stance[(txt, ap)] - pair_to_stance[(txt, an)])
                elif ap:
                    val_auto = pair_to_stance[(txt, ap)]
                else:
                    val_auto = 0.0
                m_auto[ti, si] = np.float32(np.clip(val_auto, -1.0, 1.0))
                m_pA[ti, si] = np.float32(np.clip(pair_to_stance[(txt, pA)], -1.0, 1.0))
                m_pB[ti, si] = np.float32(np.clip(pair_to_stance[(txt, pB)], -1.0, 1.0))

        stance_mats[tid] = {
            "hybrid_auto": m_auto,
            "hybrid_propA": m_pA,
            "hybrid_propB": m_pB,
        }

        sA = m_pA[spoken].astype(np.float64)
        sB = m_pB[spoken].astype(np.float64)
        sAu = m_auto[spoken].astype(np.float64)
        pol = polarity_by_cohort.setdefault(
            cname, {"corr_AB": [], "std_auto": [], "std_A": [], "std_B": [], "mean_abs_diff_AB": []}
        )
        if np.std(sA) > 1e-6 and np.std(sB) > 1e-6:
            pol["corr_AB"].append(float(np.corrcoef(sA, sB)[0, 1]))
        pol["std_auto"].append(float(np.std(sAu)))
        pol["std_A"].append(float(np.std(sA)))
        pol["std_B"].append(float(np.std(sB)))
        pol["mean_abs_diff_AB"].append(float(np.mean(np.abs(sA - sB))))

    polarity_summary: Dict[str, Any] = {}
    for cname, d in polarity_by_cohort.items():
        polarity_summary[cname] = {
            "mean_corr_propA_propB": round(float(np.mean(d["corr_AB"])), 4) if d["corr_AB"] else None,
            "median_corr_propA_propB": round(float(np.median(d["corr_AB"])), 4) if d["corr_AB"] else None,
            "frac_negative_corr": round(float(np.mean([c < 0 for c in d["corr_AB"]])), 4) if d["corr_AB"] else None,
            "mean_std_auto": round(float(np.mean(d["std_auto"])), 4),
            "mean_std_propA": round(float(np.mean(d["std_A"])), 4),
            "mean_std_propB": round(float(np.mean(d["std_B"])), 4),
            "mean_abs_diff_AB": round(float(np.mean(d["mean_abs_diff_AB"])), 4),
        }

    telemetry = {
        "model_repo": "Xenova/nli-deberta-v3-xsmall",
        "onnx_file": "onnx/model_quantized.onnx",
        "anchor_source": "fixed_shared_minilm_opposing_anchors",
        "workers": nw,
        "intra_threads_per_worker": thr,
        "batch_size": args.batch_size,
        "total_traces": len(traces),
        "total_pair_evaluations": total_pair_evals,
        "unique_pairs_scored": len(pair_to_stance),
        "dedup_savings_pct": round(100.0 * (1.0 - len(pair_to_stance) / max(total_pair_evals, 1)), 2),
        "scoring_elapsed_s": round(score_elapsed_s, 2),
        "total_elapsed_s": round(time.perf_counter() - t_start, 2),
        "unique_pairs_per_sec": round(len(pair_to_stance) / max(score_elapsed_s, 1e-6), 2),
        "polarity_diagnostics_by_cohort": polarity_summary,
    }

    with open(os.path.join(out_dir, "nli_telemetry.json"), "w", encoding="utf-8") as fh:
        json.dump(telemetry, fh, indent=2)

    with open(out_pkl, "wb") as fh:
        pickle.dump(
            {
                "telemetry": telemetry,
                "auto_anchors": auto_anchors,
                "stance_mats": stance_mats,
            },
            fh,
            protocol=pickle.HIGHEST_PROTOCOL,
        )

    print(f"\nSaved {out_pkl} ({os.path.getsize(out_pkl) / 1e6:.1f} MB) in {telemetry['total_elapsed_s']}s", flush=True)


if __name__ == "__main__":
    main()
