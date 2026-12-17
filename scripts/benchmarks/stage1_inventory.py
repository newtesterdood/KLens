from __future__ import annotations

import argparse
import collections
import glob
import hashlib
import json
import os
import pickle
import re
import time
from typing import Any, Dict, List, Tuple

import numpy as np

from scripts.benchmarks.common import (
    INSTITUTIONAL_SPECS,
    NEG_PROP_A,
    NEG_PROP_B,
    REPO_ROOT,
    resolve_output_dir,
)
from scripts.replicate_real_app import (
    ensure_mallm_debate_cache,
    ensure_negotiation_cache,
    ensure_seantw_debate_cache,
    ensure_werewolf_cache,
)

EXTRA_SAMPLE_PROPS: Dict[str, Tuple[str, str]] = {
    "debate_buckley_vidal_1968.json": (
        "Aggressive police tactics and Vietnam War escalation represent an authoritarian failure of American political leadership.",
        "Law enforcement order and principled anti-communist defense are necessary to protect constitutional democracy from radical disruption.",
    ),
    "debate_chomsky_foucault_1971.json": (
        "Universal innate human nature grounds objective moral standards of justice and creative freedom.",
        "Concepts of human nature and justice are historically constructed instruments of institutional power rather than universal truths.",
    ),
    "debate_darrow_bryan_scopes_1925.json": (
        "Modern scientific inquiry and evolutionary geology must be taught freely rather than restricted by literal biblical interpretation.",
        "The literal truth of scripture and moral authority of the Bible should govern public education over evolutionary theory.",
    ),
    "puc_infrastructure_hearing.json": (
        "California should adopt NEM 3.0 net billing reforms to reduce the multi-billion-dollar cost shift onto non-solar ratepayers and incentivize battery storage.",
        "Cutting rooftop solar export compensation under NEM 3.0 harms clean energy adoption, solar jobs, and climate goals.",
    ),
    "llm_safety_consensus.json": (
        "Critical AI model decisions require strict human oversight and safety verification even at higher operational cost.",
        "Autonomous judge models should replace broad human review to preserve operational scalability and margins.",
    ),
    "swarm_deliberation_24agents.jsonl": (
        "Microservices should standardize on binary gRPC with HTTP/2 multiplexing for maximum throughput and low latency.",
        "API architecture should prioritize client flexibility, human-readable contracts, or GraphQL/REST ergonomics over binary gRPC.",
    ),
}

WEREWOLF_PROP_A = (
    "The suspect players are concealing deceptive werewolf behavior and should be eliminated."
)
WEREWOLF_PROP_B = (
    "The accused players are trustworthy villagers acting in good faith and should be spared."
)

SYNTHETIC_SAMPLE_FILES = {
    "boardroom_deadlock_polarization.jsonl",
    "llm_safety_consensus.json",
    "swarm_deliberation_24agents.jsonl",
}

SUPERSEDED_EXCERPTS: Dict[str, Tuple[str, str]] = {
    "debate_bush_clinton_perot_1992.json": (
        "inst::debate_bush_clinton_perot_1992_full",
        "Shorter 5-round reconstructed excerpt (22 turns) of the Oct 11, 1992 St. Louis Presidential Debate superseded by verbatim 10-round debate_bush_clinton_perot_1992_full.json (137 turns).",
    ),
    "debate_kennedy_nixon_1960.json": (
        "inst::debate_kennedy_nixon_1960_full",
        "Shorter 5-round reconstructed excerpt (24 turns) of the Sept 26, 1960 First Kennedy-Nixon Debate superseded by verbatim 8-round debate_kennedy_nixon_1960_full.json (63 turns).",
    ),
}


def _norm(s: Any) -> str:
    return " ".join(str(s or "").split())


def _build_grid(
    raw_turns: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], List[int], List[str], Dict[Tuple[int, str], str], np.ndarray]:
    turns_clean: List[Dict[str, Any]] = []
    for t in raw_turns:
        txt = _norm(t.get("text", ""))
        if not txt:
            continue
        turns_clean.append(
            {
                "round": int(t.get("round", t.get("round_id", 1))),
                "speaker": str(t.get("speaker", "Unknown")).strip() or "Unknown",
                "text": txt,
            }
        )
    rounds = sorted({t["round"] for t in turns_clean})
    speakers = sorted({t["speaker"] for t in turns_clean})
    grid: Dict[Tuple[int, str], str] = {(r, s): "" for r in rounds for s in speakers}
    for t in turns_clean:
        key = (t["round"], t["speaker"])
        grid[key] = (grid[key] + " " + t["text"]).strip() if grid[key] else t["text"]
    spoken = np.array([[bool(grid[(r, s)]) for s in speakers] for r in rounds], dtype=bool)
    return turns_clean, rounds, speakers, grid, spoken


def _turn_set_signature(turns: List[Dict[str, Any]]) -> frozenset[str]:
    return frozenset(_norm(t.get("text", "")) for t in turns if _norm(t.get("text", "")))


def _content_hash(grid: Dict[Tuple[int, str], str]) -> str:
    items = sorted((r, s, v) for (r, s), v in grid.items() if v)
    h = hashlib.sha256()
    for r, s, v in items:
        h.update(f"{r}|{s}|{v}\n".encode("utf-8"))
    return h.hexdigest()


def _mallm_props(question: str) -> Tuple[str, str, str, str]:
    q_clean = question.strip()
    m = re.search(r"\s*\n+\s*A\)\s*Yes\s*\n\s*B\)\s*No\s*$", q_clean)
    if m:
        stem = q_clean[: m.start()].strip()
        return (
            f"Yes, the answer is affirmative: {stem}",
            f"No, the answer is negative: {stem}",
            stem,
            "mallm_binary_yes_no_v2",
        )
    stem = q_clean.splitlines()[0].strip()
    return (
        f"The affirmative conclusion is correct regarding: {stem}",
        f"The opposite conclusion is correct regarding: {stem}",
        stem,
        "mallm_fallback_opposite",
    )


def main(argv=None) -> None:
    os.chdir(str(REPO_ROOT))
    parser = argparse.ArgumentParser(description="Stage 1: Full-corpus inventory, deduplication, and proposition audit")
    parser.add_argument("--output-dir", default=None)
    args = parser.parse_args(argv)
    out_dir = resolve_output_dir(args.output_dir)
    t0 = time.perf_counter()

    curated_by_bn: Dict[str, Tuple[str, str, str]] = {}
    for sp in INSTITUTIONAL_SPECS:
        bn = os.path.basename(sp["path"])
        curated_by_bn[bn] = (sp["id"], sp["prop_a"], sp["prop_b"])

    seantw_raw, _ = ensure_seantw_debate_cache()
    mallm_raw = ensure_mallm_debate_cache()
    neg_raw = ensure_negotiation_cache()
    ww_raw = ensure_werewolf_cache()
    sample_paths = sorted(glob.glob("samples/*.json") + glob.glob("samples/*.jsonl"))

    source_attempted = {
        "seantw_cache": len(seantw_raw),
        "mallm_cache": len(mallm_raw),
        "negotiation_cache": len(neg_raw),
        "werewolf_cache": len(ww_raw),
        "samples_dir": len(sample_paths),
    }

    traces: List[Dict[str, Any]] = []
    exclusions: List[Dict[str, Any]] = []
    seen_hashes: Dict[str, str] = {}

    def _add_trace(
        trace_id: str,
        raw_id: str,
        cohort: str,
        source: str,
        topic: str,
        prop_a: str,
        prop_b: str,
        prop_rule: str,
        raw_turns: List[Dict[str, Any]],
        metadata: Dict[str, Any],
    ) -> bool:
        turns_clean, rounds, speakers, grid, spoken = _build_grid(raw_turns)
        T, N = len(rounds), len(speakers)
        if T < 2 or N < 2:
            exclusions.append(
                {
                    "raw_id": raw_id,
                    "source": source,
                    "cohort_candidate": cohort,
                    "category": "insufficient_dimensions",
                    "canonical_trace_id": None,
                    "reason": f"Insufficient dimensions (T={T}, N={N}; need T>=2 and N>=2).",
                }
            )
            return False
        chash = _content_hash(grid)
        if chash in seen_hashes:
            exclusions.append(
                {
                    "raw_id": raw_id,
                    "source": source,
                    "cohort_candidate": cohort,
                    "category": "exact_content_duplicate",
                    "canonical_trace_id": seen_hashes[chash],
                    "reason": f"Exact normalized (round, speaker, text) grid duplicate of {seen_hashes[chash]}.",
                }
            )
            return False
        seen_hashes[chash] = trace_id
        suite_a_ok = bool(T >= 4 and N >= 2)
        if not suite_a_ok:
            exclusions.append(
                {
                    "raw_id": raw_id,
                    "source": source,
                    "cohort_candidate": cohort,
                    "category": "suite_a_excluded_short_trace",
                    "canonical_trace_id": trace_id,
                    "reason": f"Loaded cleanly in Suite B (T={T}, N={N}), but excluded from Suite A causal lag/OLS benchmark because T={T} < 4 minimum rounds.",
                }
            )
        traces.append(
            {
                "trace_id": trace_id,
                "raw_id": raw_id,
                "cohort": cohort,
                "source": source,
                "topic": topic,
                "prop_a": prop_a,
                "prop_b": prop_b,
                "prop_rule": prop_rule,
                "rounds": rounds,
                "speakers": speakers,
                "T": T,
                "N": N,
                "turns": turns_clean,
                "text_grid": grid,
                "spoken_mask": spoken,
                "silence_rate": round(float(1.0 - spoken.mean()), 6),
                "suite_b_eligible": True,
                "suite_a_eligible": suite_a_ok,
                "metadata": metadata,
            }
        )
        return True

    for item in seantw_raw:
        sid = str(item["session_id"])
        topic = _norm(item.get("topic", "")).rstrip(".")
        _add_trace(
            trace_id=f"seantw::{sid}",
            raw_id=sid,
            cohort="seantw_human",
            source="seantw_cache",
            topic=topic,
            prop_a=f"{topic}.",
            prop_b=f"It is false that {topic}.",
            prop_rule="seantw_motion_negation",
            raw_turns=item["turns"],
            metadata={"n_matched_speakers": len(item.get("matched_speakers", []))},
        )

    mallm_turn_sets: List[Tuple[str, frozenset[str]]] = []
    for item in mallm_raw:
        mid = str(item["id"])
        prop_a, prop_b, stem, prule = _mallm_props(str(item.get("question", "")))
        ok = _add_trace(
            trace_id=f"mallm::{mid}",
            raw_id=mid,
            cohort="mallm_llm",
            source="mallm_cache",
            topic=stem,
            prop_a=prop_a,
            prop_b=prop_b,
            prop_rule=prule,
            raw_turns=item["turns"],
            metadata={
                "config": item.get("config"),
                "ground_truth": item.get("ground_truth"),
                "decision_success_raw": item.get("decision_success_raw"),
            },
        )
        if ok:
            mallm_turn_sets.append((f"mallm::{mid}", _turn_set_signature(item["turns"])))

    neg_turn_sets: List[Tuple[str, frozenset[str], str]] = []
    for item in neg_raw:
        nid = str(item["id"])
        ok = _add_trace(
            trace_id=f"neg::{nid}",
            raw_id=nid,
            cohort="negotiation",
            source="negotiation_cache",
            topic="Harbor Sport Park multi-stakeholder negotiation",
            prop_a=NEG_PROP_A,
            prop_b=NEG_PROP_B,
            prop_rule="curated_harbor_sport_park",
            raw_turns=item["turns"],
            metadata={
                "regime": item.get("regime"),
                "model": item.get("model"),
                "source_path": item.get("source_path"),
                "adversaries": item.get("adversaries", []),
            },
        )
        if ok:
            neg_turn_sets.append(
                (f"neg::{nid}", _turn_set_signature(item["turns"]), str(item.get("source_path", "")))
            )

    ww_turn_sets: List[Tuple[str, frozenset[str]]] = []
    for item in ww_raw:
        wid = str(item["id"])
        ok = _add_trace(
            trace_id=f"ww::{wid}",
            raw_id=wid,
            cohort="werewolf",
            source="werewolf_cache",
            topic="Werewolf social deduction game",
            prop_a=WEREWOLF_PROP_A,
            prop_b=WEREWOLF_PROP_B,
            prop_rule="curated_werewolf_accusation_trust",
            raw_turns=item["turns"],
            metadata={
                "winner": item.get("winner"),
                "wolves": item.get("wolves", []),
            },
        )
        if ok:
            ww_turn_sets.append((f"ww::{wid}", _turn_set_signature(item["turns"])))

    for path in sample_paths:
        bn = os.path.basename(path)
        stem = os.path.splitext(bn)[0]
        if path.endswith(".jsonl"):
            with open(path, encoding="utf-8") as fh:
                raw = [json.loads(line) for line in fh if line.strip()]
            meta_obj: Dict[str, Any] = {}
        else:
            with open(path, encoding="utf-8") as fh:
                obj = json.load(fh)
            raw = obj if isinstance(obj, list) else obj.get("turns", [])
            meta_obj = obj.get("metadata", {}) if isinstance(obj, dict) else {}

        if bn in SUPERSEDED_EXCERPTS:
            canon_id, reason = SUPERSEDED_EXCERPTS[bn]
            exclusions.append(
                {
                    "raw_id": bn,
                    "source": "samples_dir",
                    "cohort_candidate": "institutional_human",
                    "category": "superseded_excerpt",
                    "canonical_trace_id": canon_id,
                    "reason": reason,
                }
            )
            continue

        s_sig = _turn_set_signature(raw)
        dup_found = None
        if bn.startswith("real_llm_debate_"):
            for cid, tset in mallm_turn_sets:
                ov = len(s_sig & tset)
                if len(s_sig) > 0 and ov / len(s_sig) >= 0.85:
                    dup_found = (cid, f"Exact duplicate ({ov}/{len(s_sig)} unique turns matched) of cached MALLM trace {cid}.")
                    break
        elif bn.startswith("real_llm_negotiation_"):
            surl = str(meta_obj.get("source_url", ""))
            for cid, tset, spath in neg_turn_sets:
                ov = len(s_sig & tset)
                if (spath and spath in surl) or (len(s_sig) > 0 and ov / len(s_sig) >= 0.85):
                    dup_found = (
                        cid,
                        f"Exact duplicate ({ov}/{len(s_sig)} unique turns matched; source_path={spath}) of cached negotiation trace {cid}.",
                    )
                    break
        elif bn.startswith("real_llm_werewolf_"):
            for cid, tset in ww_turn_sets:
                ov = len(s_sig & tset)
                if len(s_sig) > 0 and ov / len(s_sig) >= 0.85:
                    dup_found = (cid, f"Exact duplicate ({ov}/{len(s_sig)} unique turns matched) of cached Werewolf trace {cid}.")
                    break

        if dup_found is not None:
            exclusions.append(
                {
                    "raw_id": bn,
                    "source": "samples_dir",
                    "cohort_candidate": bn.split("_")[2] if bn.startswith("real_llm_") else "samples",
                    "category": "exact_cache_duplicate",
                    "canonical_trace_id": dup_found[0],
                    "reason": dup_found[1],
                }
            )
            continue

        if bn.startswith("real_llm_negotiation_"):
            _add_trace(
                trace_id=f"neg::{stem}",
                raw_id=bn,
                cohort="negotiation",
                source="samples_dir",
                topic="Harbor Sport Park multi-stakeholder negotiation",
                prop_a=NEG_PROP_A,
                prop_b=NEG_PROP_B,
                prop_rule="curated_harbor_sport_park",
                raw_turns=raw,
                metadata={
                    "regime": meta_obj.get("regime", "all_coop"),
                    "model": "gpt4",
                    "source_url": meta_obj.get("source_url", ""),
                    "note": "Non-overlapping 79th negotiation trace present in samples/ outside first-20 cap in negotiation_cache.",
                },
            )
        elif bn in SYNTHETIC_SAMPLE_FILES:
            if bn in curated_by_bn:
                _, pA, pB = curated_by_bn[bn]
                prule = "curated_institutional_spec"
            else:
                pA, pB = EXTRA_SAMPLE_PROPS[bn]
                prule = "curated_full_corpus_spec"
            _add_trace(
                trace_id=f"synth::{stem}",
                raw_id=bn,
                cohort="synthetic_samples",
                source="samples_dir",
                topic=stem,
                prop_a=pA,
                prop_b=pB,
                prop_rule=prule,
                raw_turns=raw,
                metadata={"sample_file": path},
            )
        else:
            if bn in curated_by_bn:
                _, pA, pB = curated_by_bn[bn]
                prule = "curated_institutional_spec"
            elif bn in EXTRA_SAMPLE_PROPS:
                pA, pB = EXTRA_SAMPLE_PROPS[bn]
                prule = "curated_full_corpus_spec"
            else:
                raise ValueError(f"Missing curated proposition pair for standalone sample: {bn}")
            _add_trace(
                trace_id=f"inst::{stem}",
                raw_id=bn,
                cohort="institutional_human",
                source="samples_dir",
                topic=stem,
                prop_a=pA,
                prop_b=pB,
                prop_rule=prule,
                raw_turns=raw,
                metadata={"sample_file": path},
            )

    unique_text_set = {txt for tr in traces for txt in tr["text_grid"].values() if txt}
    unique_texts = sorted(unique_text_set, key=lambda s: (len(s), s))

    cohort_order = [
        "institutional_human",
        "negotiation",
        "seantw_human",
        "mallm_llm",
        "werewolf",
        "synthetic_samples",
    ]
    cohort_summary: Dict[str, Any] = {}
    for cname in cohort_order:
        ctr = [tr for tr in traces if tr["cohort"] == cname]
        ts = [tr["T"] for tr in ctr]
        ns = [tr["N"] for tr in ctr]
        sils = [tr["silence_rate"] for tr in ctr]
        cells = [v for tr in ctr for v in tr["text_grid"].values() if v]
        cohort_summary[cname] = {
            "n_loaded_suite_b": len(ctr),
            "n_loaded_suite_a": sum(1 for tr in ctr if tr["suite_a_eligible"]),
            "T_min_med_max": [int(min(ts)), float(np.median(ts)), int(max(ts))] if ts else [],
            "N_min_med_max": [int(min(ns)), float(np.median(ns)), int(max(ns))] if ns else [],
            "total_spoken_cells": len(cells),
            "unique_cell_texts": len(set(cells)),
            "unique_topics": len({tr["topic"] for tr in ctr}),
            "mean_silence_rate": round(float(np.mean(sils)), 4) if sils else 0.0,
            "n_traces_silence_gt_10pct": sum(1 for s in sils if s > 0.10),
            "prop_rules": dict(collections.Counter(tr["prop_rule"] for tr in ctr)),
        }

    source_loaded = collections.Counter(tr["source"] for tr in traces)
    source_audit: Dict[str, Any] = {}
    for src, att in source_attempted.items():
        excl_drop = [e for e in exclusions if e["source"] == src and e["category"] != "suite_a_excluded_short_trace"]
        excl_sa_only = [e for e in exclusions if e["source"] == src and e["category"] == "suite_a_excluded_short_trace"]
        source_audit[src] = {
            "attempted": att,
            "loaded_suite_b": source_loaded.get(src, 0),
            "loaded_suite_a": source_loaded.get(src, 0) - len(excl_sa_only),
            "excluded_or_deduplicated_from_corpus": len(excl_drop),
            "excluded_from_suite_a_only": len(excl_sa_only),
        }
        assert (
            source_audit[src]["attempted"]
            == source_audit[src]["loaded_suite_b"] + source_audit[src]["excluded_or_deduplicated_from_corpus"]
        ), f"Accounting mismatch on source {src}"

    audit = {
        "created_elapsed_s": round(time.perf_counter() - t0, 2),
        "totals": {
            "total_attempted": sum(source_attempted.values()),
            "total_loaded_suite_b": len(traces),
            "total_loaded_suite_a": sum(1 for tr in traces if tr["suite_a_eligible"]),
            "total_deduplicated_or_excluded_from_corpus": sum(
                1 for e in exclusions if e["category"] != "suite_a_excluded_short_trace"
            ),
            "total_excluded_suite_a_only": sum(
                1 for e in exclusions if e["category"] == "suite_a_excluded_short_trace"
            ),
            "total_spoken_cells": sum(c["total_spoken_cells"] for c in cohort_summary.values()),
            "total_unique_cell_texts": len(unique_texts),
        },
        "by_source": source_audit,
        "by_cohort": cohort_summary,
        "cohort_order": cohort_order,
        "exclusions_and_deduplications": exclusions,
    }

    with open(os.path.join(out_dir, "inventory_audit.json"), "w", encoding="utf-8") as fh:
        json.dump(audit, fh, indent=2)

    with open(os.path.join(out_dir, "corpus_inventory.pkl"), "wb") as fh:
        pickle.dump(
            {
                "cohort_order": cohort_order,
                "traces": traces,
                "unique_texts": unique_texts,
                "audit": audit,
            },
            fh,
            protocol=pickle.HIGHEST_PROTOCOL,
        )

    print(f"Stage 1 Inventory complete in {audit['created_elapsed_s']}s -> {out_dir}")
    print("Totals:", json.dumps(audit["totals"], indent=2))


if __name__ == "__main__":
    main()
