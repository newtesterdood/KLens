#!/usr/bin/env python3
from __future__ import annotations

import json
import math
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.encoders import OnnxDenseTextEncoder
from klens.helmholtz import compute_2d_edmd_helmholtz, project_Z_to_2d
from klens.spectral import (
    apply_silent_speaker_carry_forward,
    compute_effective_channels_k_star,
    compute_koopman_metrics,
)

OUT_ROOT = REPO_ROOT / "out" / "experiments" / "gap_close"
BACKBONES = ["minilm", "bge-base", "e5-base", "gte-modernbert"]


def _load_turns_from_trace_or_bundle(rec: Dict[str, Any]) -> List[Dict[str, Any]]:
    rid = rec["run_id"]
    if rec["species"] == "human":
        tp = REPO_ROOT / f"out/experiments/human_vs_llm/traces/{rid}.json"
        if tp.is_file():
            return json.loads(tp.read_text(encoding="utf-8")).get("turns") or []
        bp = REPO_ROOT / f"out/experiments/human_vs_llm/bundles/{rid}.minilm.klens.json"
    elif rec["subgroup"] == "llm_open_debate":
        mapping = {
            "llm_debate_5x_gemini_echo": "phase3__fast__5x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_3x_grok43": "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_mix3_space_ecp": "phase1__fast__mix3_cl_ge_gp__space_colonization__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_frontier_3x_opus": "frontier__frontier__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_frontier_3x_grok47": "frontier__frontier__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_frontier_mix3": "frontier__frontier__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
            "llm_debate_8x_claude": "phase3__fast__8x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
        }
        bp = REPO_ROOT / "out/experiments/llm_dynamics/bundles" / mapping[rid]
    else:
        tp = REPO_ROOT / f"out/experiments/llm_games/traces/{rid}.json"
        if tp.is_file():
            d = json.loads(tp.read_text(encoding="utf-8"))
            ch = d.get("channels") or {}
            if ch.get("public"):
                return ch["public"]
            if d.get("turns"):
                return d["turns"]
        bp = REPO_ROOT / f"out/experiments/llm_games/bundles/{rid}.public.klens.json"

    b = json.loads(bp.read_text(encoding="utf-8"))
    spk_by_id = {s["id"]: s["name"] for s in (b.get("speakers") or [])}
    turns = []
    for r in b.get("rounds", []):
        r_id = int(r.get("round_id", 1))
        utts = r.get("utterances") or []
        if utts:
            for u in utts:
                txt = str(u.get("text", "")).strip()
                sp = str(u.get("speaker_name") or u.get("speaker") or "Unknown")
                if txt:
                    turns.append({"round": r_id, "speaker": sp, "text": txt})
        else:
            for st in r.get("speaker_states") or []:
                q = str(st.get("quote", "")).strip()
                sp = spk_by_id.get(st.get("speaker_id"), str(st.get("speaker_id")))
                if q:
                    turns.append({"round": r_id, "speaker": sp, "text": q})
    return turns


def _compute_pure_dense_physics(turns: List[Dict[str, Any]], enc: OnnxDenseTextEncoder) -> Dict[str, float]:
    rounds = sorted({int(t["round"]) for t in turns})
    speakers = sorted({str(t["speaker"]) for t in turns})
    if len(rounds) < 2 or len(speakers) < 2:
        return {}
    grid: Dict[Tuple[int, str], str] = {(r, s): "" for r in rounds for s in speakers}
    for t in turns:
        grid[(int(t["round"]), str(t["speaker"]))] += " " + str(t["text"])
    spoken = np.array([[bool(grid[(r, s)].strip()) for s in speakers] for r in rounds], dtype=bool)
    Z_raw, _ = enc.encode_grid(grid, rounds, speakers)
    Z_cf, appeared = apply_silent_speaker_carry_forward(Z_raw, spoken_mask=spoken)
    T, N, _ = Z_cf.shape

    abs_l2, _, _, _ = compute_koopman_metrics(Z_cf, num_rff=48, active_mask=appeared)
    k_vals = []
    spreads = []
    for t in range(T):
        act = Z_cf[t, appeared[t]] if np.any(appeared[t]) else Z_cf[t]
        if len(act) >= 2:
            k_vals.append(float(compute_effective_channels_k_star(act)))
            c = act.mean(axis=0, keepdims=True)
            spreads.append(float(np.sqrt(np.mean(np.sum((act - c) ** 2, axis=1)))))
    k_star = float(np.mean(k_vals)) if k_vals else 1.0
    k_star_norm = k_star / max(1, N)

    # Pure-dense novelty & FCR (cosine novelty threshold 0.80)
    pool: List[np.ndarray] = []
    nov_rates: List[float] = []
    for t in range(T):
        nov_t, cnt_t = 0, 0
        for i in range(N):
            if not spoken[t, i]:
                continue
            v = Z_raw[t, i]
            vn = float(np.linalg.norm(v))
            if vn <= 1e-10:
                continue
            vu = v / vn
            cnt_t += 1
            if not pool:
                nov_t += 1
                pool.append(vu)
            else:
                sims = np.asarray(pool) @ vu
                if float(np.max(sims)) < 0.80:
                    nov_t += 1
                    pool.append(vu)
        if cnt_t > 0:
            nov_rates.append(nov_t / cnt_t)
    mean_nov = float(np.mean(nov_rates)) if nov_rates else 0.5
    drop_frac = max(0.0, 1.0 - (spreads[-1] / max(spreads[0], 1e-6))) if len(spreads) >= 2 else 0.0
    fcr = float(np.clip(drop_frac * (1.0 - mean_nov), 0.0, 1.0))

    proj = project_Z_to_2d(Z_cf, appeared_mask=appeared)
    rot_frac, curl_div, rho_occ_phi, well_shift = 0.0, 0.0, 0.0, 0.0
    if proj is not None:
        h = compute_2d_edmd_helmholtz(
            proj[0],
            appeared_mask=proj[1],
            grid_res=14,
            lambda_2=float(abs_l2),
            kernel="affine_rbf",
            extract_streamlines=False,
        )
        if h is not None:
            rot_frac = float(h.rotational_energy_fraction)
            curl_div = float(h.curl_to_div_ratio)
            rho_occ_phi = float(h.rho_occ_phi)
            well_shift = float(h.well_shift)

    return {
        "lambda_2": round(float(abs_l2), 4),
        "k_star": round(k_star, 4),
        "k_star_norm": round(k_star_norm, 4),
        "fcr": round(fcr, 4),
        "rot_frac": round(rot_frac, 4),
        "curl_div": round(curl_div, 4),
        "rho_occ_phi": round(rho_occ_phi, 4),
        "well_shift": round(well_shift, 4),
        "n_speakers": int(N),
        "n_rounds": int(T),
    }


def _run_family_fingerprints(encoders: Dict[str, OnnxDenseTextEncoder]) -> Dict[str, Any]:
    bdir = REPO_ROOT / "out/experiments/llm_dynamics/bundles"
    fams = ["claude", "chatgpt", "deepseek", "gemini", "grok"]

    def _bundle_texts(bp: Path) -> List[str]:
        b = json.loads(bp.read_text(encoding="utf-8"))
        out = []
        for r in b.get("rounds", []):
            utts = r.get("utterances") or []
            if utts:
                for u in utts:
                    t = str(u.get("text", "")).strip()
                    if t:
                        out.append(t)
            else:
                for st in r.get("speaker_states") or []:
                    q = str(st.get("quote", "")).strip()
                    if q:
                        out.append(q)
        return out

    texts_threat: Dict[str, List[str]] = {}
    for f in fams:
        bp = bdir / f"phase1__fast__3x_{f}__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json"
        texts_threat[f] = _bundle_texts(bp)
    texts_space_cl = _bundle_texts(bdir / "phase1__fast__3x_claude__space_colonization__anti_hedge__r-low__coupled__s1.klens.json")
    texts_space_ge = _bundle_texts(bdir / "phase1__fast__3x_gemini__space_colonization__anti_hedge__r-low__coupled__s1.klens.json")

    results: Dict[str, Any] = {}
    for bb, enc in encoders.items():
        def _enc_list(txts: List[str]) -> np.ndarray:
            v, _ = enc.encode_grid({(i, "s"): t for i, t in enumerate(txts)}, list(range(len(txts))), ["s"])
            v = v[:, 0, :]
            return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)

        fvecs = {f: _enc_list(texts_threat[f]) for f in fams}
        mat: Dict[str, Dict[str, float]] = {}
        within_vals, cross_vals = [], []
        for a in fams:
            mat[a] = {}
            for b in fams:
                sim = fvecs[a] @ fvecs[b].T
                if a == b:
                    val = float(np.mean(sim[np.triu_indices(len(fvecs[a]), 1)]))
                    within_vals.append(val)
                else:
                    val = float(np.mean(sim))
                    cross_vals.append(val)
                mat[a][b] = round(val, 4)

        X = np.vstack([fvecs[f] for f in fams])
        y = np.concatenate([[i] * len(fvecs[f]) for i, f in enumerate(fams)])
        correct = 0
        for idx in range(len(X)):
            cents = []
            for c in range(len(fams)):
                m = (y == c) & (np.arange(len(X)) != idx)
                cm = X[m].mean(axis=0)
                cm /= max(np.linalg.norm(cm), 1e-12)
                cents.append(cm)
            if int(np.argmax([float(X[idx] @ cm) for cm in cents])) == int(y[idx]):
                correct += 1

        vc_sp = _enc_list(texts_space_cl)
        vg_sp = _enc_list(texts_space_ge)
        same_topic_diff_fam = 0.5 * (
            float(np.mean(fvecs["claude"] @ fvecs["gemini"].T))
            + float(np.mean(vc_sp @ vg_sp.T))
        )
        same_fam_diff_topic = 0.5 * (
            float(np.mean(fvecs["claude"] @ vc_sp.T))
            + float(np.mean(fvecs["gemini"] @ vg_sp.T))
        )

        results[bb] = {
            "within_family_cos": round(float(np.mean(within_vals)), 4),
            "cross_family_cos": round(float(np.mean(cross_vals)), 4),
            "family_gap": round(float(np.mean(within_vals) - np.mean(cross_vals)), 4),
            "loo_5way_accuracy": round(correct / len(X), 4),
            "loo_correct": int(correct),
            "loo_total": int(len(X)),
            "same_topic_diff_fam_cos": round(same_topic_diff_fam, 4),
            "same_fam_diff_topic_cos": round(same_fam_diff_topic, 4),
            "topic_dominates_family": bool(same_topic_diff_fam > same_fam_diff_topic),
            "pairwise_matrix": mat,
        }
        print(
            f"[4bb-family] {bb:15s} | within={results[bb]['within_family_cos']:.3f} cross={results[bb]['cross_family_cos']:.3f} "
            f"(+{results[bb]['family_gap']:.3f}) | 5-way LOO={results[bb]['loo_5way_accuracy']*100:.1f}% | "
            f"topic>fam={results[bb]['topic_dominates_family']}",
            flush=True,
        )
    return results


def main() -> None:
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()

    master = json.loads((REPO_ROOT / "out/experiments/human_vs_llm/reports/human_vs_llm_master.json").read_text(encoding="utf-8"))
    recs = master["records"]

    # Balanced 34-trace cross-species core suite spanning all categories
    selected_recs: List[Dict[str, Any]] = []
    caps = {
        "human_deliberation": 8,
        "llm_open_debate": 7,
        "human_diplomacy": 6,
        "llm_diplomacy": 3,
        "human_werewolf": 6,
        "llm_blood_on_the_clocktower": 6,
        "llm_werewolf": 2,
        "llm_negotiation": 2,
    }
    counts: Dict[str, int] = {k: 0 for k in caps}
    for r in recs:
        sg = r["subgroup"]
        if sg in caps and counts[sg] < caps[sg]:
            selected_recs.append(r)
            counts[sg] += 1

    print(f"[4bb] Loading turns for {len(selected_recs)} cross-species traces...", flush=True)
    turns_by_id = {r["run_id"]: _load_turns_from_trace_or_bundle(r) for r in selected_recs}

    encoders = {bb: OnnxDenseTextEncoder(backbone=bb, precision="int8") for bb in BACKBONES}

    # Part 1: 5-family shared-space identifiability across all 4 backbones
    family_audit = _run_family_fingerprints(encoders)

    # Part 2: 4-backbone cross-species dynamical invariance
    per_bb: Dict[str, Dict[str, Dict[str, float]]] = {bb: {} for bb in BACKBONES}
    for bb, enc in encoders.items():
        tb = time.perf_counter()
        for r in selected_recs:
            rid = r["run_id"]
            per_bb[bb][rid] = _compute_pure_dense_physics(turns_by_id[rid], enc)
        print(f"[4bb-corpus] Encoded {len(selected_recs)} traces on {bb:15s} in {time.perf_counter()-tb:.1f}s", flush=True)

    # Cross-backbone pairwise Spearman reliability matrices
    metrics_check = ["k_star", "k_star_norm", "rot_frac", "curl_div", "rho_occ_phi", "well_shift", "lambda_2", "fcr"]
    reliability: Dict[str, Dict[str, Any]] = {}
    rids_valid = [r["run_id"] for r in selected_recs if all(per_bb[bb].get(r["run_id"]) for bb in BACKBONES)]

    for mk in metrics_check:
        pair_rhos: Dict[str, float] = {}
        vals_list = []
        for i, b1 in enumerate(BACKBONES):
            for j in range(i + 1, len(BACKBONES)):
                b2 = BACKBONES[j]
                v1 = np.array([per_bb[b1][rid][mk] for rid in rids_valid], dtype=float)
                v2 = np.array([per_bb[b2][rid][mk] for rid in rids_valid], dtype=float)
                rho_val = float(stats.spearmanr(v1, v2).statistic) if (np.std(v1) > 1e-9 and np.std(v2) > 1e-9) else 0.0
                if not math.isfinite(rho_val):
                    rho_val = 0.0
                pair_rhos[f"{b1}__vs__{b2}"] = round(rho_val, 4)
                vals_list.append(rho_val)
        reliability[mk] = {
            "mean_pairwise_rho": round(float(np.mean(vals_list)), 4),
            "min_pairwise_rho": round(float(np.min(vals_list)), 4),
            "max_pairwise_rho": round(float(np.max(vals_list)), 4),
            "pairs": pair_rhos,
        }

    # Re-test key cross-species hypotheses on every backbone independently!
    hypothesis_replication: Dict[str, Dict[str, Any]] = {}
    meta_by_id = {r["run_id"]: r for r in selected_recs}
    for bb in BACKBONES:
        h_deb_rot = [per_bb[bb][rid]["rot_frac"] for rid in rids_valid if meta_by_id[rid]["subgroup"] == "human_deliberation"]
        l_deb_rot = [per_bb[bb][rid]["rot_frac"] for rid in rids_valid if meta_by_id[rid]["subgroup"] == "llm_open_debate"]
        h_deb_cd = [per_bb[bb][rid]["curl_div"] for rid in rids_valid if meta_by_id[rid]["subgroup"] == "human_deliberation"]
        l_deb_cd = [per_bb[bb][rid]["curl_div"] for rid in rids_valid if meta_by_id[rid]["subgroup"] == "llm_open_debate"]

        h_ww_kn = [per_bb[bb][rid]["k_star_norm"] for rid in rids_valid if meta_by_id[rid]["subgroup"] == "human_werewolf"]
        l_sd_kn = [per_bb[bb][rid]["k_star_norm"] for rid in rids_valid if meta_by_id[rid]["subgroup"] in ("llm_blood_on_the_clocktower", "llm_werewolf")]

        h_dip_fcr = [per_bb[bb][rid]["fcr"] for rid in rids_valid if meta_by_id[rid]["subgroup"] == "human_diplomacy"]
        l_dip_fcr = [per_bb[bb][rid]["fcr"] for rid in rids_valid if meta_by_id[rid]["subgroup"] == "llm_diplomacy"]

        u_rot = stats.mannwhitneyu(h_deb_rot, l_deb_rot, alternative="two-sided")
        u_cd = stats.mannwhitneyu(h_deb_cd, l_deb_cd, alternative="two-sided")
        u_kn = stats.mannwhitneyu(h_ww_kn, l_sd_kn, alternative="two-sided")
        u_fcr = stats.mannwhitneyu(h_dip_fcr, l_dip_fcr, alternative="two-sided")

        hypothesis_replication[bb] = {
            "h1_debate_rot_ratio": round(float(np.mean(h_deb_rot) / max(np.mean(l_deb_rot), 1e-6)), 2),
            "h1_human_rot_pct": round(float(np.mean(h_deb_rot) * 100), 2),
            "h1_llm_rot_pct": round(float(np.mean(l_deb_rot) * 100), 2),
            "h1_rot_p": round(float(u_rot.pvalue), 5),
            "h1_curl_div_ratio": round(float(np.mean(h_deb_cd) / max(np.mean(l_deb_cd), 1e-6)), 2),
            "h1_curl_div_p": round(float(u_cd.pvalue), 5),
            "h3_k_star_norm_ratio": round(float(np.mean(h_ww_kn) / max(np.mean(l_sd_kn), 1e-6)), 2),
            "h3_human_kn": round(float(np.mean(h_ww_kn)), 3),
            "h3_llm_kn": round(float(np.mean(l_sd_kn)), 3),
            "h3_kn_p": round(float(u_kn.pvalue), 5),
            "h2_dip_fcr_human": round(float(np.mean(h_dip_fcr)), 4),
            "h2_dip_fcr_llm": round(float(np.mean(l_dip_fcr)), 4),
            "h2_dip_fcr_p": round(float(u_fcr.pvalue), 5),
        }

    print("\n=== 4-BACKBONE SPEARMAN RELIABILITY (PURE DENSE, 6 PAIRS) ===")
    for mk, rinfo in reliability.items():
        print(f"  {mk:14s} | mean ρ = {rinfo['mean_pairwise_rho']:+.3f} (range {rinfo['min_pairwise_rho']:+.3f} .. {rinfo['max_pairwise_rho']:+.3f})")

    print("\n=== 4-BACKBONE HYPOTHESIS REPLICATION ===")
    for bb, hr in hypothesis_replication.items():
        print(
            f"  {bb:15s} | H1 Rot: {hr['h1_human_rot_pct']:.2f}% vs {hr['h1_llm_rot_pct']:.2f}% ({hr['h1_debate_rot_ratio']:.1f}x, p={hr['h1_rot_p']:.4f}) | "
            f"H3 K*/N: {hr['h3_human_kn']:.3f} vs {hr['h3_llm_kn']:.3f} ({hr['h3_k_star_norm_ratio']:.2f}x, p={hr['h3_kn_p']:.4f}) | "
            f"H2 Dip FCR: {hr['h2_dip_fcr_human']:.3f} vs {hr['h2_dip_fcr_llm']:.3f} (p={hr['h2_dip_fcr_p']:.4f})"
        )

    out_payload = {
        "n_traces_audited": len(rids_valid),
        "backbones": BACKBONES,
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "family_fingerprints": family_audit,
        "cross_backbone_reliability": reliability,
        "hypothesis_replication": hypothesis_replication,
        "per_backbone_metrics": per_bb,
    }
    out_path = OUT_ROOT / "four_backbone_audit.json"
    out_path.write_text(json.dumps(out_payload, indent=2), encoding="utf-8")
    print(f"\n[DONE] Saved {out_path} in {out_payload['elapsed_sec']}s", flush=True)


if __name__ == "__main__":
    main()
