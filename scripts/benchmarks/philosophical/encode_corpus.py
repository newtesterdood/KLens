from __future__ import annotations

import argparse
import json
import os
import pickle
import time
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from klens.encoders import OnnxDenseTextEncoder, OnnxNliStanceScorer, get_backbone_spec
from scripts.benchmarks.common import (
    BACKBONE_KEY_TO_PRESET,
    DEFAULT_PHILOSOPHICAL_DIR,
    resolve_output_dir,
    select_opposing_anchors,
)


def build_trace_grids(traces: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    prepared: List[Dict[str, Any]] = []
    for tr in traces:
        turns = tr["turns"]
        rounds = sorted({int(t["round"]) for t in turns})
        speakers = sorted({str(t["speaker"]) for t in turns})
        T, N = len(rounds), len(speakers)
        r_idx = {r: i for i, r in enumerate(rounds)}
        s_idx = {s: i for i, s in enumerate(speakers)}
        grid: Dict[Tuple[int, str], str] = {}
        spoken = np.zeros((T, N), dtype=bool)
        for t in turns:
            r, s = int(t["round"]), str(t["speaker"])
            txt = " ".join(str(t["text"]).split())
            if not txt:
                continue
            key = (r, s)
            grid[key] = (grid[key] + " " + txt) if key in grid else txt
            spoken[r_idx[r], s_idx[s]] = True
        for r in rounds:
            for s in speakers:
                grid.setdefault((r, s), "")
        prepared.append({**tr, "rounds": rounds, "speakers": speakers, "T": T, "N": N, "spoken_mask": spoken, "text_grid": grid})
    return prepared


def encode_dense_backbone(
    cache_dir: str,
    bkey: str,
    prepared: List[Dict[str, Any]],
    intra_threads: int = 8,
    batch_size: int = 32,
    precision: str = "int8",
    force: bool = False,
) -> Dict[str, Any]:
    out_pkl = os.path.join(cache_dir, f"dense_{bkey}.pkl")
    if os.path.exists(out_pkl) and not force:
        print(f"[{bkey}] Checkpoint exists -> {out_pkl}; skipping.", flush=True)
        return pickle.load(open(out_pkl, "rb"))["telemetry"]

    preset = BACKBONE_KEY_TO_PRESET.get(bkey, bkey)
    spec = get_backbone_spec(preset)
    t0 = time.perf_counter()
    enc = OnnxDenseTextEncoder(backbone=preset, precision=precision, batch_size=batch_size, intra_threads=intra_threads)
    enc._ensure_loaded()
    load_s = time.perf_counter() - t0

    all_texts = [v for tr in prepared for v in tr["text_grid"].values() if v]
    uniq_texts = sorted(set(all_texts), key=len)
    print(f"[{bkey}] Encoding {len(uniq_texts)} unique spoken cells ({spec.repo_id}, {precision}) ...", flush=True)

    te0 = time.perf_counter()
    for start in range(0, len(uniq_texts), 1024):
        enc.encode_texts(uniq_texts[start : start + 1024])
    enc_s = time.perf_counter() - te0

    trace_Z: Dict[str, np.ndarray] = {}
    for tr in prepared:
        Z = np.zeros((tr["T"], tr["N"], spec.dim), dtype=np.float32)
        grid = tr["text_grid"]
        for ti, r in enumerate(tr["rounds"]):
            for si, s in enumerate(tr["speakers"]):
                txt = grid[(r, s)]
                if txt:
                    Z[ti, si] = enc._cache[txt]
        if not np.all(np.isfinite(Z)):
            raise RuntimeError(f"Non-finite dense vector in {bkey} on {tr['trace_id']}")
        trace_Z[tr["trace_id"]] = Z

    telemetry = {
        "backbone": bkey,
        "preset": preset,
        "repo_id": spec.repo_id,
        "dim": spec.dim,
        "precision": precision,
        "load_s": round(load_s, 2),
        "encode_s": round(enc_s, 2),
        "total_cells": len(all_texts),
        "unique_cells": len(uniq_texts),
        "texts_per_sec": round(len(uniq_texts) / max(enc_s, 1e-6), 2),
    }
    with open(out_pkl, "wb") as fh:
        pickle.dump({"backbone": bkey, "telemetry": telemetry, "trace_Z": trace_Z}, fh, protocol=pickle.HIGHEST_PROTOCOL)
    print(f"[{bkey}] Saved {out_pkl} in {enc_s:.1f}s", flush=True)
    return telemetry


def _nli_worker(args: Tuple[int, List[List[Tuple[str, str]]], int, int]) -> Tuple[int, Dict[Tuple[str, str], float], float]:
    wid, batches, intra_threads, batch_size = args
    t0 = time.perf_counter()
    scorer = OnnxNliStanceScorer(batch_size=batch_size, intra_threads=intra_threads)
    scorer._ensure_loaded()
    out: Dict[Tuple[str, str], float] = {}
    for batch in batches:
        probs = scorer.score_pairs([p for p, _ in batch], [h for _, h in batch])
        stances = np.clip(probs[:, 1] - probs[:, 0], -1.0, 1.0)
        for pr, st in zip(batch, stances):
            out[pr] = float(st)
        scorer._cache.clear()
    return wid, out, time.perf_counter() - t0


def encode_nli_stances(
    cache_dir: str,
    prepared: List[Dict[str, Any]],
    workers: int = 4,
    intra_threads: int = 4,
    batch_size: int = 32,
    force: bool = False,
) -> Dict[str, Any]:
    out_pkl = os.path.join(cache_dir, "nli_stances.pkl")
    if os.path.exists(out_pkl) and not force:
        print(f"[NLI] Checkpoint exists -> {out_pkl}; skipping.", flush=True)
        return pickle.load(open(out_pkl, "rb"))["telemetry"]

    minilm_Z = pickle.load(open(os.path.join(cache_dir, "dense_minilm.pkl"), "rb"))["trace_Z"]
    auto_anchors: Dict[str, Tuple[str, Optional[str]]] = {}
    uniq_pairs_set = set()
    total_evals = 0

    for tr in prepared:
        tid = tr["trace_id"]
        rounds, speakers, grid = tr["rounds"], tr["speakers"], tr["text_grid"]
        anc_pos, anc_neg = select_opposing_anchors(minilm_Z[tid].astype(np.float64), grid, rounds, speakers)
        auto_anchors[tid] = (anc_pos, anc_neg)
        hyps = [
            " ".join(anc_pos.split()) if anc_pos else "",
            " ".join(anc_neg.split()) if anc_neg else "",
            " ".join(tr["prop_a"].split()),
            " ".join(tr["prop_b"].split()),
        ]
        for r in rounds:
            for s in speakers:
                txt = grid[(r, s)]
                if not txt:
                    continue
                for hyp in hyps:
                    if hyp:
                        uniq_pairs_set.add((txt, hyp))
                        total_evals += 1

    uniq_pairs = sorted(uniq_pairs_set, key=lambda pr: (len(pr[0]) + len(pr[1]), pr[0], pr[1]))
    print(f"[NLI] Scoring {len(uniq_pairs)} unique pairs ({total_evals} evals) with {workers}x{intra_threads} ...", flush=True)

    t0 = time.perf_counter()
    batches = [uniq_pairs[i : i + batch_size] for i in range(0, len(uniq_pairs), batch_size)]
    shards = [batches[i::workers] for i in range(workers)]
    pair_to_stance: Dict[Tuple[str, str], float] = {}
    if workers <= 1:
        _, out_map, _ = _nli_worker((0, shards[0], intra_threads, batch_size))
        pair_to_stance.update(out_map)
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            for _, out_map, _ in ex.map(_nli_worker, [(i, shards[i], intra_threads, batch_size) for i in range(workers)]):
                pair_to_stance.update(out_map)
    score_s = time.perf_counter() - t0

    stance_mats: Dict[str, Dict[str, np.ndarray]] = {}
    polarity_by_cohort: Dict[str, Dict[str, List[float]]] = {}
    for tr in prepared:
        tid, cname, T, N = tr["trace_id"], tr["cohort"], tr["T"], tr["N"]
        rounds, speakers, grid, spoken = tr["rounds"], tr["speakers"], tr["text_grid"], tr["spoken_mask"]
        anc_pos, anc_neg = auto_anchors[tid]
        ap = " ".join(anc_pos.split()) if anc_pos else ""
        an = " ".join(anc_neg.split()) if anc_neg else ""
        pA, pB = " ".join(tr["prop_a"].split()), " ".join(tr["prop_b"].split())

        m_auto = np.zeros((T, N), dtype=np.float32)
        m_pA = np.zeros((T, N), dtype=np.float32)
        m_pB = np.zeros((T, N), dtype=np.float32)
        for ti, r in enumerate(rounds):
            for si, s in enumerate(speakers):
                txt = grid[(r, s)]
                if not txt:
                    continue
                if ap and an:
                    va = 0.5 * (pair_to_stance[(txt, ap)] - pair_to_stance[(txt, an)])
                elif ap:
                    va = pair_to_stance[(txt, ap)]
                else:
                    va = 0.0
                m_auto[ti, si] = np.float32(np.clip(va, -1.0, 1.0))
                m_pA[ti, si] = np.float32(np.clip(pair_to_stance[(txt, pA)], -1.0, 1.0))
                m_pB[ti, si] = np.float32(np.clip(pair_to_stance[(txt, pB)], -1.0, 1.0))
        stance_mats[tid] = {"hybrid_auto": m_auto, "hybrid_propA": m_pA, "hybrid_propB": m_pB}
        if tr["variant"] == "primary":
            sA, sB, sAu = m_pA[spoken].astype(np.float64), m_pB[spoken].astype(np.float64), m_auto[spoken].astype(np.float64)
            pol = polarity_by_cohort.setdefault(cname, {"corr_AB": [], "std_auto": [], "std_A": [], "std_B": []})
            if np.std(sA) > 1e-6 and np.std(sB) > 1e-6:
                pol["corr_AB"].append(float(np.corrcoef(sA, sB)[0, 1]))
            pol["std_auto"].append(float(np.std(sAu)))
            pol["std_A"].append(float(np.std(sA)))
            pol["std_B"].append(float(np.std(sB)))

    telemetry = {
        "n_traces": len(prepared),
        "total_pair_evals": total_evals,
        "unique_pairs": len(uniq_pairs),
        "score_s": round(score_s, 2),
        "pairs_per_sec": round(len(uniq_pairs) / max(score_s, 1e-6), 2),
        "polarity_by_cohort": {
            c: {
                "n_traces": len(d["std_A"]),
                "mean_corr_AB": round(float(np.mean(d["corr_AB"])), 4) if d["corr_AB"] else None,
                "mean_std_auto": round(float(np.mean(d["std_auto"])), 4),
                "mean_std_A": round(float(np.mean(d["std_A"])), 4),
                "mean_std_B": round(float(np.mean(d["std_B"])), 4),
            }
            for c, d in sorted(polarity_by_cohort.items())
        },
    }
    with open(out_pkl, "wb") as fh:
        pickle.dump({"telemetry": telemetry, "auto_anchors": auto_anchors, "stance_mats": stance_mats}, fh, protocol=pickle.HIGHEST_PROTOCOL)
    print(f"[NLI] Saved {out_pkl} in {score_s:.1f}s", flush=True)
    return telemetry


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Encode philosophical discourse corpus on dense backbones + DeBERTa-v3-xsmall NLI.")
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--backbones", nargs="+", default=["minilm", "bge_base"])
    parser.add_argument("--precision", choices=["int8", "fp32"], default="int8")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--intra-threads", type=int, default=8)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir, default_dir=DEFAULT_PHILOSOPHICAL_DIR)
    cache_dir = os.path.join(out_dir, "cache")
    os.makedirs(cache_dir, exist_ok=True)
    corpus = json.load(open(os.path.join(out_dir, "corpora", "all_philosophical_traces.json"), "r", encoding="utf-8"))
    prepared = build_trace_grids(corpus["traces"])

    with open(os.path.join(cache_dir, "prepared_traces.pkl"), "wb") as fh:
        pickle.dump(prepared, fh, protocol=pickle.HIGHEST_PROTOCOL)

    t0 = time.perf_counter()
    tel: Dict[str, Any] = {}
    for bkey in args.backbones:
        tel[bkey] = encode_dense_backbone(cache_dir, bkey, prepared, intra_threads=args.intra_threads, batch_size=args.batch_size, precision=args.precision, force=args.force)
    tel["nli"] = encode_nli_stances(cache_dir, prepared, workers=args.workers, intra_threads=max(2, args.intra_threads // 2), batch_size=args.batch_size, force=args.force)
    tel["total_elapsed_s"] = round(time.perf_counter() - t0, 2)
    with open(os.path.join(cache_dir, "encoding_telemetry.json"), "w", encoding="utf-8") as fh:
        json.dump(tel, fh, indent=2)


if __name__ == "__main__":
    main()
