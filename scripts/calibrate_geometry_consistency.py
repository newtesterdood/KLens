from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.stats import spearmanr

from klens.encoders import (
    HybridSemanticStanceEncoder,
    OnnxDenseTextEncoder,
    OnnxNliStanceScorer,
    TfidfTextEncoder,
)
from klens.geometry import analyze_geometric_relationships
from klens.models import TranscriptTurn
from klens.spectral import apply_silent_speaker_carry_forward

TRACES: List[Dict[str, str]] = [
    {
        "id": "lincoln_douglas",
        "label": "Lincoln-Douglas (1858)",
        "path": "samples/debate_lincoln_douglas_1858.json",
        "prop_a": "Territories may lawfully exclude slavery prior to statehood through local legislation.",
        "prop_b": "The federal government must restrict the spread of slavery across American territories.",
    },
    {
        "id": "fomc_aug2011",
        "label": "FOMC Monetary Policy (Aug 2011)",
        "path": "samples/fomc_monetary_policy_aug2011.json",
        "prop_a": "The Federal Reserve should announce explicit calendar-based forward guidance to keep interest rates exceptionally low.",
        "prop_b": "Additional monetary policy accommodation is warranted despite inflation risks.",
    },
    {
        "id": "scotus_bruen",
        "label": "SCOTUS NYSRPA v. Bruen",
        "path": "samples/scotus_bruen_oral_argument.json",
        "prop_a": "The Second Amendment guarantees a right to carry firearms in public for self-defense without showing special need.",
        "prop_b": "States may restrict public carry of handguns using discretionary proper-cause licensing standards.",
    },
    {
        "id": "baldwin_buckley",
        "label": "Baldwin-Buckley (1965)",
        "path": "samples/debate_baldwin_buckley_1965.json",
        "prop_a": "The American Dream is at the expense of the American Negro.",
        "prop_b": "American institutions provide equal opportunity and progress for Black citizens.",
    },
    {
        "id": "boardroom_deadlock",
        "label": "Boardroom Deadlock",
        "path": "samples/boardroom_deadlock_polarization.jsonl",
        "prop_a": "We should migrate our core workloads to public cloud infrastructure.",
        "prop_b": "Data sovereignty, security compliance, and cost predictability require keeping core infrastructure on-premises.",
    },
]

DESCRIPTORS: List[Tuple[str, bool, str]] = [
    ("radial_velocity", True, "motion"),
    ("anchor_score", False, "motion"),
    ("orbiter_score", False, "motion"),
    ("spiral_score", True, "motion"),
    ("satellite_score", False, "motion"),
    ("bridge_score", False, "relational"),
    ("wedge_score", False, "relational"),
    ("reframer_score", False, "relational"),
    ("goalpost_score", False, "relational"),
    ("shadow_score", False, "relational"),
    ("pendulum_score", False, "relational"),
    ("vortex_score", False, "relational"),
    ("procedural_score", False, "relational"),
    ("effective_rank", False, "relational"),
]


def load_trace(path: str) -> Tuple[List[TranscriptTurn], List[int], List[str], Dict[Tuple[int, str], str], np.ndarray]:
    if path.endswith(".jsonl"):
        with open(path, "r", encoding="utf-8") as fh:
            raw = [json.loads(line) for line in fh if line.strip()]
    else:
        with open(path, "r", encoding="utf-8") as fh:
            obj = json.load(fh)
            raw = obj if isinstance(obj, list) else obj.get("turns", [])

    records: List[TranscriptTurn] = []
    for item in raw:
        records.append(
            TranscriptTurn(
                round_id=int(item.get("round", item.get("round_id", 1))),
                speaker=str(item.get("speaker", "Unknown")),
                text=str(item.get("text", "")),
            )
        )
    rounds = sorted({r.round_id for r in records})
    speakers = sorted({r.speaker for r in records})
    text_grid: Dict[Tuple[int, str], str] = {(r, s): "" for r in rounds for s in speakers}
    for rec in records:
        text_grid[(rec.round_id, rec.speaker)] += " " + rec.text
    spoken_mask = np.array(
        [[bool(text_grid[(r, s)].strip()) for s in speakers] for r in rounds],
        dtype=bool,
    )
    return records, rounds, speakers, text_grid, spoken_mask


def run_geometry_for_encoder(
    encoder,
    records,
    rounds,
    speakers,
    text_grid,
    spoken_mask,
    threshold_mode: str = "adaptive",
) -> Dict[str, object]:
    Z_raw, _ = encoder.encode_grid(text_grid, rounds, speakers)
    Z_cf, appeared_mask = apply_silent_speaker_carry_forward(Z_raw, spoken_mask=spoken_mask)
    return analyze_geometric_relationships(
        Z=Z_cf,
        speakers=speakers,
        rounds=rounds,
        records=records,
        active_mask=appeared_mask,
        spoken_mask=spoken_mask,
        seed=42,
        threshold_mode=threshold_mode,
    )


def _compare_pair(
    res_a: Dict[str, object],
    res_b: Dict[str, object],
    key: str,
    signed: bool,
) -> Dict[str, object]:
    profs_a = {str(p["speaker"]): p for p in res_a["speaker_profiles"]}
    profs_b = {str(p["speaker"]): p for p in res_b["speaker_profiles"]}
    speakers = list(res_a["speakers"])
    N = len(speakers)

    vals_a = np.array([float(profs_a[s][key]) for s in speakers], dtype=float)
    vals_b = np.array([float(profs_b[s][key]) for s in speakers], dtype=float)

    const_a = float(np.max(np.abs(vals_a - vals_a[0]))) <= 1e-12
    const_b = float(np.max(np.abs(vals_b - vals_b[0]))) <= 1e-12
    all_zero_both = bool(np.all(np.abs(vals_a) <= 1e-12) and np.all(np.abs(vals_b) <= 1e-12))

    if all_zero_both:
        rho: Optional[float] = None
        rho_status = "both_zero"
    elif const_a or const_b:
        rho = 0.0
        rho_status = "one_constant"
    else:
        r_val = float(spearmanr(vals_a, vals_b).statistic)
        rho = None if math.isnan(r_val) else round(r_val, 4)
        rho_status = "ok"

    score_a_for_top = np.abs(vals_a) if signed else vals_a
    score_b_for_top = np.abs(vals_b) if signed else vals_b

    if all_zero_both:
        top_agree: Optional[bool] = None
        top_a_list: List[str] = []
        top_b_list: List[str] = []
    elif float(np.max(score_a_for_top)) <= 1e-12 or float(np.max(score_b_for_top)) <= 1e-12:
        top_agree = False
        top_a_list = [speakers[int(np.argmax(score_a_for_top))]] if float(np.max(score_a_for_top)) > 1e-12 else []
        top_b_list = [speakers[int(np.argmax(score_b_for_top))]] if float(np.max(score_b_for_top)) > 1e-12 else []
    else:
        k_top = 2 if N > 8 else 1
        idx_a = np.argsort(-score_a_for_top)[:k_top]
        idx_b = np.argsort(-score_b_for_top)[:k_top]
        top_a_list = [speakers[int(i)] for i in idx_a]
        top_b_list = [speakers[int(i)] for i in idx_b]
        top_agree = bool(len(set(top_a_list) & set(top_b_list)) >= 1)

    sign_agree: Optional[bool] = None
    mean_a = float(np.mean(vals_a))
    mean_b = float(np.mean(vals_b))
    if signed:
        sa = 0 if abs(mean_a) <= 1e-4 else (1 if mean_a > 0 else -1)
        sb = 0 if abs(mean_b) <= 1e-4 else (1 if mean_b > 0 else -1)
        sign_agree = bool(sa == sb)

    return {
        "N": N,
        "rho": rho,
        "rho_status": rho_status,
        "top_agree": top_agree,
        "top_a": top_a_list,
        "top_b": top_b_list,
        "sign_agree": sign_agree,
        "mean_a": round(mean_a, 4),
        "mean_b": round(mean_b, 4),
        "max_abs_diff": round(float(np.max(np.abs(vals_a - vals_b))), 4),
    }


def summarize_comparison(
    pair_name: str,
    per_trace_results: Dict[str, Dict[str, Dict[str, object]]],
) -> Dict[str, Dict[str, object]]:
    summary: Dict[str, Dict[str, object]] = {}
    trace_ids = [t["id"] for t in TRACES]
    for key, signed, family in DESCRIPTORS:
        entries = {tid: per_trace_results[tid][pair_name][key] for tid in trace_ids}
        non_zero_traces = [tid for tid in trace_ids if entries[tid]["rho_status"] != "both_zero"]
        both_zero_traces = [tid for tid in trace_ids if entries[tid]["rho_status"] == "both_zero"]
        rho_passes = sum(
            1 for tid in trace_ids
            if entries[tid]["rho"] is not None and float(entries[tid]["rho"]) >= 0.5
        )
        top_passes = sum(1 for tid in trace_ids if entries[tid]["top_agree"] is True)
        sign_passes = (
            sum(1 for tid in trace_ids if entries[tid]["sign_agree"] is True)
            if signed
            else None
        )
        valid_rhos = [float(entries[tid]["rho"]) for tid in trace_ids if entries[tid]["rho"] is not None]
        mean_rho = round(float(np.mean(valid_rhos)), 4) if valid_rhos else None

        # Strict bar per Mica: rho >= 0.5 on >= 4/5 traces, top-speaker on >= 3/5, plus sign agreement >= 4/5 for signed
        if len(both_zero_traces) >= 3:
            verdict = "SPARSE_INACTIVE"
        else:
            rho_ok = rho_passes >= 4
            top_ok = top_passes >= 3
            sign_ok = True if not signed else (sign_passes is not None and sign_passes >= 4)
            verdict = "PASS" if (rho_ok and top_ok and sign_ok) else "FAIL"

        summary[key] = {
            "family": family,
            "signed": signed,
            "verdict": verdict,
            "rho_passes_of_5": rho_passes,
            "top_passes_of_5": top_passes,
            "sign_passes_of_5": sign_passes,
            "both_zero_count": len(both_zero_traces),
            "active_trace_count": len(non_zero_traces),
            "mean_rho": mean_rho,
            "per_trace": entries,
        }
    return summary


def main() -> int:
    t0 = time.perf_counter()
    shared_dense = OnnxDenseTextEncoder()
    shared_nli = OnnxNliStanceScorer()

    raw_audits: Dict[str, Dict[str, Dict[str, object]]] = {}
    pair_comparisons: Dict[str, Dict[str, Dict[str, Dict[str, object]]]] = {}

    comparisons = [
        ("tfidf_vs_hybrid_auto", "tfidf", "hybrid_auto"),
        ("dense_vs_hybrid_auto", "dense", "hybrid_auto"),
        ("hybrid_auto_vs_propA", "hybrid_auto", "hybrid_propA"),
        ("hybrid_propA_vs_propB", "hybrid_propA", "hybrid_propB"),
    ]

    for spec in TRACES:
        tid = spec["id"]
        records, rounds, speakers, text_grid, spoken_mask = load_trace(spec["path"])
        print(f"[{tid}] T={len(rounds)}, N={len(speakers)}, turns={len(records)} ...", flush=True)

        encoders = {
            "tfidf": TfidfTextEncoder(max_features=30),
            "dense": shared_dense,
            "hybrid_auto": HybridSemanticStanceEncoder(
                proposition=None,
                dense_encoder=shared_dense,
                nli_scorer=shared_nli,
            ),
            "hybrid_propA": HybridSemanticStanceEncoder(
                proposition=spec["prop_a"],
                dense_encoder=shared_dense,
                nli_scorer=shared_nli,
            ),
            "hybrid_propB": HybridSemanticStanceEncoder(
                proposition=spec["prop_b"],
                dense_encoder=shared_dense,
                nli_scorer=shared_nli,
            ),
        }

        raw_audits[tid] = {}
        fixed_audits_tid: Dict[str, Dict[str, object]] = {}
        for ename, enc in encoders.items():
            raw_audits[tid][ename] = run_geometry_for_encoder(
                enc, records, rounds, speakers, text_grid, spoken_mask, threshold_mode="adaptive"
            )
            fixed_audits_tid[ename] = run_geometry_for_encoder(
                enc, records, rounds, speakers, text_grid, spoken_mask, threshold_mode="fixed"
            )
        raw_audits[tid]["__fixed__"] = fixed_audits_tid

        pair_comparisons[tid] = {}
        for pname, ea, eb in comparisons:
            pair_comparisons[tid][pname] = {}
            for key, signed, _ in DESCRIPTORS:
                pair_comparisons[tid][pname][key] = _compare_pair(
                    raw_audits[tid][ea], raw_audits[tid][eb], key, signed
                )

    summaries = {
        pname: summarize_comparison(pname, pair_comparisons)
        for pname, _, _ in comparisons
    }

    # Room-level & display-threshold firing rate summary
    room_level: Dict[str, Dict[str, object]] = {}
    tag_firing_counts: Dict[str, Dict[str, int]] = {
        ename: {} for ename in ("tfidf", "dense", "hybrid_auto", "hybrid_propA", "hybrid_propB")
    }
    tag_firing_counts_fixed: Dict[str, Dict[str, int]] = {
        ename: {} for ename in ("tfidf", "dense", "hybrid_auto", "hybrid_propA", "hybrid_propB")
    }
    total_speaker_slots = 0
    for spec in TRACES:
        tid = spec["id"]
        room_level[tid] = {}
        total_speaker_slots += len(raw_audits[tid]["tfidf"]["speakers"])
        for ename in ("tfidf", "dense", "hybrid_auto", "hybrid_propA", "hybrid_propB"):
            audit = raw_audits[tid][ename]
            audit_f = raw_audits[tid]["__fixed__"][ename]
            room_level[tid][ename] = {
                "polytope": audit["polytope_topology"]["label"],
                "factions": audit["polytope_topology"]["faction_count"],
                "multi_member_factions": audit["polytope_topology"]["multi_member_faction_count"],
                "bridge_status": audit["bridge_status"],
                "shear_detected": audit["shear"]["detected"],
                "shear_score": audit["shear"]["score"],
                "migration_count": audit["shear"]["migration_count"],
                "limit_cycle_detected": audit["limit_cycle"]["detected"],
                "limit_cycle_period": audit["limit_cycle"]["period_rounds"],
                "vortex_index": audit["vortex_circulation_index"],
                "max_rot_deg": audit["max_frame_rotation_deg"],
                "mean_radial_velocity": audit["mean_radial_velocity"],
                "mean_spiral_score": audit["mean_spiral_score"],
                "anchor_detected": audit["anchor_detected"],
                "bridge_detected": audit["convex_bridge_detected"],
                "satellite_detected": audit["satellite_detected"],
                "reframer_detected": audit["reframer_detected"],
                "facilitators": audit["procedural_facilitators"],
            }
            for spk, tags in audit["layer2_tags"].items():
                for tag in tags:
                    tag_firing_counts[ename][tag] = tag_firing_counts[ename].get(tag, 0) + 1
            for spk, tags in audit_f["layer2_tags"].items():
                for tag in tags:
                    tag_firing_counts_fixed[ename][tag] = tag_firing_counts_fixed[ename].get(tag, 0) + 1

    payload = {
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "traces": TRACES,
        "total_speaker_slots": total_speaker_slots,
        "summaries": summaries,
        "room_level": room_level,
        "tag_firing_counts": tag_firing_counts,
        "tag_firing_counts_fixed": tag_firing_counts_fixed,
    }

    out_path = "research/replication_data/geometry_consistency.json"
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)

    print(f"\nCompleted in {payload['elapsed_seconds']}s. Saved -> {out_path}\n")
    for pname, _, _ in comparisons:
        print(f"=== {pname} ===")
        print(f"{'Descriptor':<18} {'Verdict':<16} {'rho>=0.5':>9} {'top_agr':>8} {'sign':>6} {'mean_rho':>9} {'0/0':>4}")
        for key, signed, _ in DESCRIPTORS:
            s = summaries[pname][key]
            sign_s = f"{s['sign_passes_of_5']}/5" if signed else "-"
            mr_s = f"{s['mean_rho']:.3f}" if s["mean_rho"] is not None else "n/a"
            print(
                f"{key:<18} {s['verdict']:<16} {s['rho_passes_of_5']:>7}/5 "
                f"{s['top_passes_of_5']:>6}/5 {sign_s:>6} {mr_s:>9} {s['both_zero_count']:>4}"
            )
        print()

    print("=== Tag firing counts across all 53 speaker slots (ADAPTIVE vs FIXED on hybrid_auto) ===")
    all_tags = sorted(
        {t for counts in tag_firing_counts.values() for t in counts}
        | {t for counts in tag_firing_counts_fixed.values() for t in counts}
    )
    print(f"{'Tag':<24} {'hyb_adapt':>9} {'hyb_fixed':>9} {'tfidf_ad':>9} {'dense_ad':>9} {'hybA_ad':>8} {'hybB_ad':>8}")
    for tag in all_tags:
        print(
            f"{tag:<24} {tag_firing_counts['hybrid_auto'].get(tag, 0):>9} "
            f"{tag_firing_counts_fixed['hybrid_auto'].get(tag, 0):>9} "
            f"{tag_firing_counts['tfidf'].get(tag, 0):>9} "
            f"{tag_firing_counts['dense'].get(tag, 0):>9} "
            f"{tag_firing_counts['hybrid_propA'].get(tag, 0):>8} "
            f"{tag_firing_counts['hybrid_propB'].get(tag, 0):>8}"
        )

    print("\n=== Room-level comparison across encoders ===")
    for spec in TRACES:
        tid = spec["id"]
        print(f"-- {tid} --")
        for ename in ("tfidf", "dense", "hybrid_auto", "hybrid_propA", "hybrid_propB"):
            rl = room_level[tid][ename]
            print(
                f"  {ename:<13}: poly={rl['polytope']:<19} fac={rl['factions']}(mm={rl['multi_member_factions']}) "
                f"shear={str(rl['shear_detected']):<5}({rl['shear_score']:.2f},m={rl['migration_count']}) "
                f"cyc={str(rl['limit_cycle_detected']):<5}({rl['limit_cycle_period']}) "
                f"anc={str(rl['anchor_detected']):<14} br={str(rl['bridge_detected']):<14} sat={str(rl['satellite_detected'])}"
            )

    return 0


if __name__ == "__main__":
    sys.exit(main())
