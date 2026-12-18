from __future__ import annotations

import collections
import json
import math
import pickle
import time
from itertools import combinations
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np

from klens.calibration import (
    DEFAULT_MASK_NULL_SEEDS,
    DESCRIPTOR_REGISTRY,
    EditionSensitivityTier,
    compute_mask_immune_trajectory_metrics,
    compute_mask_null_excess,
    compute_participation_telemetry,
    evaluate_congruence_gate,
    generate_mask_null_state,
    perturb_drop_narrator_cues,
    perturb_merge_adjacent_rounds,
    perturb_shift_boundary_one_sentence,
    perturb_split_long_turns,
)
from klens.encoders import OnnxDenseTextEncoder, get_backbone_spec
from klens.geometry import analyze_geometric_relationships
from klens.models import TranscriptTurn
from klens.spectral import (
    apply_silent_speaker_carry_forward,
    compute_effective_channels_k_star,
    compute_koopman_metrics,
)
from klens.state import InteractionState
from scripts.benchmarks.philosophical.analyze_corpus import eval_paired_list

LANGS: Tuple[str, ...] = ("zh", "en", "fr", "de")
DESC_KEYS = tuple(spec.key for spec in DESCRIPTOR_REGISTRY)
DEFAULT_ROSETTA_BACKBONES: Tuple[str, ...] = ("me5-base", "pm-mpnet", "pm-minilm", "minilm")


def build_trace_grid(tr: Dict[str, Any]) -> Dict[str, Any]:
    turns = tr["turns"]
    rounds = sorted({int(t["round"]) for t in turns})
    speakers = sorted({str(t["speaker"]) for t in turns})
    T, N = len(rounds), len(speakers)
    ri = {r: i for i, r in enumerate(rounds)}
    si = {s: i for i, s in enumerate(speakers)}
    grid: Dict[Tuple[int, str], str] = {}
    spoken = np.zeros((T, N), dtype=bool)
    for t in turns:
        r, s = int(t["round"]), str(t["speaker"])
        txt = " ".join(str(t["text"]).split())
        if not txt:
            continue
        k = (r, s)
        grid[k] = (grid[k] + " " + txt) if k in grid else txt
        spoken[ri[r], si[s]] = True
    for r in rounds:
        for s in speakers:
            grid.setdefault((r, s), "")
    return {**tr, "rounds": rounds, "speakers": speakers, "T": T, "N": N, "spoken_mask": spoken, "text_grid": grid}


def encode_traces_cached(cache_dir: Path, backbone_preset: str, traces: Sequence[Dict[str, Any]]) -> Dict[str, InteractionState]:
    spec = get_backbone_spec(backbone_preset)
    cache_dir.mkdir(parents=True, exist_ok=True)
    t2v_path = cache_dir / f"text_vec_{spec.name}.pkl"
    t2v: Dict[str, np.ndarray] = pickle.load(open(t2v_path, "rb")) if t2v_path.exists() else {}

    uniq = sorted({v for tr in traces for v in tr["text_grid"].values() if v}, key=len)
    missing = [u for u in uniq if u not in t2v]
    if missing:
        enc = OnnxDenseTextEncoder(backbone=spec.name, precision="int8", batch_size=32, intra_threads=8)
        enc._ensure_loaded()
        for start in range(0, len(missing), 256):
            enc.encode_texts(missing[start : start + 256])
        for txt in missing:
            t2v[txt] = enc._cache[txt].astype(np.float32)
        pickle.dump(t2v, open(t2v_path, "wb"), protocol=pickle.HIGHEST_PROTOCOL)

    states: Dict[str, InteractionState] = {}
    for tr in traces:
        Z = np.zeros((tr["T"], tr["N"], spec.dim), dtype=np.float32)
        for ti, r in enumerate(tr["rounds"]):
            for si, s in enumerate(tr["speakers"]):
                txt = tr["text_grid"][(r, s)]
                if txt:
                    Z[ti, si] = t2v[txt]
        states[tr["trace_id"]] = InteractionState.from_raw(Z, spoken_mask=tr["spoken_mask"], rounds=tr["rounds"], speakers=tr["speakers"])
    return states


def run_geometry_for_states(traces: Sequence[Dict[str, Any]], states: Dict[str, InteractionState]) -> Dict[str, Dict[str, Any]]:
    audits: Dict[str, Dict[str, Any]] = {}
    for tr in traces:
        tid = tr["trace_id"]
        st = states[tid]
        recs = [TranscriptTurn(int(u["round"]), str(u["speaker"]), str(u["text"])) for u in tr["turns"]]
        res = analyze_geometric_relationships(state=st, records=recs, seed=42, n_null_shuffles=0)
        Z64 = st.Z_raw.astype(np.float64)
        Z_cf, app = apply_silent_speaker_carry_forward(Z64, spoken_mask=st.spoken_mask)
        abs_l2, _, _, _ = compute_koopman_metrics(Z_cf, active_mask=app, seed=42)
        k_star = compute_effective_channels_k_star(Z64[st.spoken_mask]) if int(st.spoken_mask.sum()) >= 2 else 1.0
        profs = [{"speaker": str(p["speaker"]), **{k: float(p.get(k, 0.0)) for k in DESC_KEYS}} for p in res["speaker_profiles"]]
        bridge_app = bool(res.get("bridge_applicable", False))
        assert not ((not bridge_app) and any(abs(p["bridge_score"]) > 1e-12 for p in profs)), f"Bridge leak on {tid}"
        audits[tid] = {
            "speaker_profiles": profs,
            "descriptor_applicability": res.get("descriptor_applicability", {}),
            "bridge_applicable": bridge_app,
            "centroid_path_length": float(res.get("centroid_path_length", 0.0)),
            "max_frame_rotation_deg": float(res.get("max_frame_rotation_deg", 0.0)),
            "abs_l2": float(abs_l2),
            "k_star": float(k_star),
        }
    return audits


def evaluate_congruent_pairs(
    trace_pairs: Sequence[Tuple[Dict[str, Any], Dict[str, Any]]],
    states: Dict[str, InteractionState],
    audits: Dict[str, Dict[str, Any]],
    alignment_rate: float,
    fixed_grid: bool,
    null_seeds: Sequence[int] = DEFAULT_MASK_NULL_SEEDS,
) -> Dict[str, Any]:
    id_pairs = [(a["trace_id"], b["trace_id"]) for a, b in trace_pairs]
    st_pairs = [(states[a["trace_id"]], states[b["trace_id"]]) for a, b in trace_pairs]
    ev = eval_paired_list(id_pairs, audits, audits)
    gate = evaluate_congruence_gate(st_pairs, alignment_rate=alignment_rate)

    uniq_trs = list({t["trace_id"]: t for p in trace_pairs for t in p}.values())
    part = compute_participation_telemetry(
        [states[t["trace_id"]] for t in uniq_trs],
        bridge_applicable_flags=[audits[t["trace_id"]]["bridge_applicable"] for t in uniq_trs],
    )

    sem_rows = [compute_mask_immune_trajectory_metrics(sa, sb, fixed_grid=fixed_grid) for sa, sb in st_pairs]
    def _m(key: str):
        vs = [r[key] for r in sem_rows if r[key] is not None]
        return float(np.mean(vs)) if vs else None

    null_t1, null_eff, null_l2, null_rdm, null_step, null_cell = [], [], [], [], [], []
    for seed in null_seeds:
        n_states = {t["trace_id"]: generate_mask_null_state(states[t["trace_id"]], seed=seed, dim=128) for t in uniq_trs}
        n_auds = run_geometry_for_states(uniq_trs, n_states)
        nev = eval_paired_list(id_pairs, n_auds, n_auds)
        n3 = nev.get("N_ge_3", {})
        ts = nev.get("trace_scalar_agreement", {})
        if n3.get("t1_rho_7") is not None:
            null_t1.append(n3["t1_rho_7"])
        er = n3.get("descriptors", {}).get("effective_rank", {}).get("mean_rho")
        if er is not None:
            null_eff.append(er)
        if ts.get("abs_l2", {}).get("spearman") is not None:
            null_l2.append(ts["abs_l2"]["spearman"])
        nsem = [compute_mask_immune_trajectory_metrics(n_states[a], n_states[b], fixed_grid=fixed_grid) for a, b in id_pairs]
        for k, dst in (("trajectory_rdm_spearman", null_rdm), ("centered_step_cos", null_step), ("aligned_cell_cos", null_cell)):
            vs = [r[k] for r in nsem if r[k] is not None]
            if vs:
                dst.append(float(np.mean(vs)))

    n3_r = ev.get("N_ge_3", {})
    ts_r = ev.get("trace_scalar_agreement", {})
    return {
        "congruence_gate": gate,
        "participation": part,
        "mask_immune_semantic": {
            "aligned_cell_cos": compute_mask_null_excess(_m("aligned_cell_cos"), null_cell),
            "centered_step_cos": compute_mask_null_excess(_m("centered_step_cos"), null_step),
            "trajectory_rdm_spearman": compute_mask_null_excess(_m("trajectory_rdm_spearman"), null_rdm),
            "speaker_mean_cos": round(_m("speaker_mean_cos"), 4) if _m("speaker_mean_cos") is not None else None,
        },
        "descriptors_vs_mask_null": {
            "tier1_mean_7": compute_mask_null_excess(n3_r.get("t1_rho_7"), null_t1),
            "effective_rank": compute_mask_null_excess(n3_r.get("descriptors", {}).get("effective_rank", {}).get("mean_rho"), null_eff),
            "abs_l2": compute_mask_null_excess(ts_r.get("abs_l2", {}).get("spearman"), null_l2),
        },
    }


def run_rosetta_and_congruence_benchmark(
    work_dir: Path,
    backbones: Sequence[str] = DEFAULT_ROSETTA_BACKBONES,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    corpus = json.loads((work_dir / "corpora" / "rosetta_traces.json").read_text(encoding="utf-8"))
    built = [build_trace_grid(t) for t in corpus["traces"]]
    cache_dir = work_dir / "cache"

    menc_fix_g: Dict[str, Dict[str, Dict[str, Any]]] = collections.defaultdict(dict)
    menc_nat_g: Dict[str, Dict[str, Dict[str, Any]]] = collections.defaultdict(dict)
    for tr in built:
        if tr["cohort"] == "rosetta_mencius":
            target = menc_fix_g if tr["alignment_mode"] == "fixed_aligned" else menc_nat_g
            target[tr["parallel_group_id"]][tr["lang"]] = tr
    menc_fix = [g for g in menc_fix_g.values() if all(lg in g for lg in LANGS)]
    menc_nat = [g for g in menc_nat_g.values() if all(lg in g for lg in LANGS)]
    menc_align = corpus["mencius_audit"]["alignment"]["four_way_alignment_rate"]

    out_bb: Dict[str, Any] = {}
    for bname in backbones:
        states = encode_traces_cached(cache_dir, bname, built)
        audits = run_geometry_for_states(built, states)
        fix_pairs = [(g[l1], g[l2]) for g in menc_fix for l1, l2 in combinations(LANGS, 2)]
        nat_pairs = [(g[l1], g[l2]) for g in menc_nat for l1, l2 in combinations(LANGS, 2)]
        fix_res = evaluate_congruent_pairs(fix_pairs, states, audits, alignment_rate=menc_align, fixed_grid=True)
        nat_res = evaluate_congruent_pairs(nat_pairs, states, audits, alignment_rate=menc_align, fixed_grid=False)
        tier = EditionSensitivityTier(
            corpus="Mencius (14 half-books, 4 languages)",
            translators_editors="ZH Wikisource / EN Legge / FR Pauthier 1846 / DE Wilhelm 1916",
            segmentation_mode="fixed_aligned (canonical ===pnum===)",
            attribution_source="independent_per_language_canonicalized",
            alignment_rate=menc_align,
            mask_jaccard_mean=fix_res["congruence_gate"]["mask_jaccard_mean"],
            spoken_fraction_mean=fix_res["participation"]["spoken_fraction_mean"],
            congruence_status=fix_res["congruence_gate"]["congruence_status"],
            mask_null_tier1_baseline=fix_res["descriptors_vs_mask_null"]["tier1_mean_7"]["mask_null"],
        )
        out_bb[bname] = {"edition_sensitivity_tier": tier.to_dict(), "fixed_aligned": fix_res, "native_segmented": nat_res}

    # Run 4 segmentation perturbations on Mencius EN on primary multilingual backbone
    primary_bb = backbones[0]
    menc_en_base = [g["en"] for g in menc_fix]
    pert_map = {}
    for pname, fn, same_grid in [
        ("P1_merge_adjacent", lambda ts: perturb_merge_adjacent_rounds(ts), False),
        ("P2_split_long_turns", lambda ts: perturb_split_long_turns(ts, min_chars=160, is_cjk=False), False),
        ("P3_drop_narrator_cues", lambda ts: perturb_drop_narrator_cues(ts, is_cjk=False), True),
        ("P4_shift_boundary_1sent", lambda ts: perturb_shift_boundary_one_sentence(ts, is_cjk=False), True),
    ]:
        ptrs = []
        for tr in menc_en_base:
            tt = [TranscriptTurn(int(u["round"]), str(u["speaker"]), str(u["text"])) for u in tr["turns"]]
            p_tt = fn(tt)
            ptrs.append(build_trace_grid({**tr, "trace_id": f"{tr['trace_id']}::{pname}", "turns": [{"round": u.round_id, "speaker": u.speaker, "text": u.text} for u in p_tt]}))
        both = menc_en_base + ptrs
        st = encode_traces_cached(cache_dir, primary_bb, both)
        aud = run_geometry_for_states(both, st)
        pert_map[pname] = evaluate_congruent_pairs(list(zip(menc_en_base, ptrs)), st, aud, alignment_rate=1.0, fixed_grid=same_grid)

    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "mencius_audit": corpus["mencius_audit"],
        "zhuangzi_audit": corpus["zhuangzi_audit"],
        "by_backbone": out_bb,
        "segmentation_perturbations_mencius_en": pert_map,
    }
    res_dir = work_dir / "results"
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / "rosetta_congruence_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
