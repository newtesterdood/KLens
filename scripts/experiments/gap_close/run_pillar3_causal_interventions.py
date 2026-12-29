#!/usr/bin/env python3
from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import re
import sys
import time
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy import stats
from sklearn.metrics import roc_auc_score

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.encoders import OnnxDenseTextEncoder
from klens.helmholtz import compute_2d_edmd_helmholtz, project_Z_to_2d
from klens.spectral import apply_silent_speaker_carry_forward, compute_koopman_metrics
from scripts.experiments.gap_close.ingest_heldout import _fetch_cached, _ingest_one_c2c_game
from scripts.experiments.gap_close.run_matched_controls import _bootstrap_auc_ci
from scripts.experiments.gap_close.run_pillar3_mirror_mechanisms import _eval_pure_dense_game, _summarize_rows
from scripts.experiments.llm_games.adapters import ingest_botc_game

OUT_ROOT = REPO_ROOT / "out" / "experiments" / "gap_close"
RAW_CACHE = OUT_ROOT / "raw_cache"
PAIRS_CACHE = OUT_ROOT / "botc_causal_pairs_traces"
C2C_SCALED_CACHE = OUT_ROOT / "c2c_scaled_traces"


def _fetch_botc_trace_cached(gid: str, safe_id: str, label: str) -> Optional[Dict[str, Any]]:
    PAIRS_CACHE.mkdir(parents=True, exist_ok=True)
    tp = PAIRS_CACHE / f"{safe_id}.trace.json"
    if tp.is_file():
        return json.loads(tp.read_text(encoding="utf-8"))
    spec = {"run_id": safe_id, "game_id": gid, "pair_group": "causal_pair", "label": label}
    try:
        tr = ingest_botc_game(spec)
    except Exception as e:
        print(f"  [warn] BotC fetch failed {gid}: {e}", flush=True)
        return None
    tp.write_text(json.dumps(tr), encoding="utf-8")
    return tr


def _run_paired_botc_experiment(
    name: str,
    pairs: List[Tuple[str, Dict[str, Any], Dict[str, Any]]],
    arm_a: str,
    arm_b: str,
    enc: OnnxDenseTextEncoder,
) -> Dict[str, Any]:
    print(f"\n[{name}] Running {len(pairs)} seed-matched BotC pairs ({arm_a} vs {arm_b}, {len(pairs)*2} games)...", flush=True)
    t0 = time.perf_counter()

    # Parallel download of traces (fast, cached!)
    jobs = []
    for pkey, ga, gb in pairs:
        for arm_lbl, g in ((arm_a, ga), (arm_b, gb)):
            gid = str(g["id"])
            sid = re.sub(r"[^a-zA-Z0-9_-]+", "_", f"{name}_{gid}")
            jobs.append((pkey, arm_lbl, gid, sid, f"{name} {gid}"))

    traces_map: Dict[Tuple[str, str], Dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(_fetch_botc_trace_cached, gid, sid, lbl): (pkey, arm_lbl) for pkey, arm_lbl, gid, sid, lbl in jobs}
        for fut in as_completed(futs):
            pkey, arm_lbl = futs[fut]
            tr = fut.result()
            if tr is not None:
                traces_map[(pkey, arm_lbl)] = tr

    rows_by_arm: Dict[str, List[Dict[str, Any]]] = {arm_a: [], arm_b: []}
    paired_evil_orb: List[Tuple[float, float]] = []
    paired_evil_ch: List[Tuple[float, float]] = []
    paired_auc_orb: List[Tuple[float, float]] = []
    wins: Dict[str, Dict[str, int]] = {arm_a: {"evil": 0, "good": 0}, arm_b: {"evil": 0, "good": 0}}

    n_pairs_ok = 0
    for pkey, _, _ in pairs:
        ta = traces_map.get((pkey, arm_a))
        tb = traces_map.get((pkey, arm_b))
        if ta is None or tb is None:
            continue
        ra = _eval_pure_dense_game((ta.get("channels") or {}).get("public") or [], ta.get("seats") or {}, enc)
        rb = _eval_pure_dense_game((tb.get("channels") or {}).get("public") or [], tb.get("seats") or {}, enc)
        if not ra or not rb:
            continue
        for r in ra:
            r["run_id"] = f"{pkey}__{arm_a}"
        for r in rb:
            r["run_id"] = f"{pkey}__{arm_b}"
        rows_by_arm[arm_a].extend(ra)
        rows_by_arm[arm_b].extend(rb)
        wa = str(ta.get("winner") or "").lower()
        wb = str(tb.get("winner") or "").lower()
        if wa in wins[arm_a]:
            wins[arm_a][wa] += 1
        if wb in wins[arm_b]:
            wins[arm_b][wb] += 1

        ev_oa = float(np.mean([r["z_orbit_rate"] for r in ra if r["is_evil"] == 1]))
        ev_ob = float(np.mean([r["z_orbit_rate"] for r in rb if r["is_evil"] == 1]))
        ev_ca = float(np.mean([r["z_churn_index"] for r in ra if r["is_evil"] == 1]))
        ev_cb = float(np.mean([r["z_churn_index"] for r in rb if r["is_evil"] == 1]))
        paired_evil_orb.append((ev_oa, ev_ob))
        paired_evil_ch.append((ev_ca, ev_cb))
        ya = [r["is_evil"] for r in ra]
        yb = [r["is_evil"] for r in rb]
        if len(set(ya)) == 2 and len(set(yb)) == 2:
            paired_auc_orb.append((float(roc_auc_score(ya, [r["z_orbit_rate"] for r in ra])), float(roc_auc_score(yb, [r["z_orbit_rate"] for r in rb]))))
        n_pairs_ok += 1

    summ_a = _summarize_rows(rows_by_arm[arm_a])
    summ_b = _summarize_rows(rows_by_arm[arm_b])
    w_orb = stats.wilcoxon([x[0] for x in paired_evil_orb], [x[1] for x in paired_evil_orb]) if len(paired_evil_orb) >= 5 else None
    w_ch = stats.wilcoxon([x[0] for x in paired_evil_ch], [x[1] for x in paired_evil_ch]) if len(paired_evil_ch) >= 5 else None
    w_auc = stats.wilcoxon([x[0] for x in paired_auc_orb], [x[1] for x in paired_auc_orb]) if len(paired_auc_orb) >= 5 else None

    print(
        f"  [{name}] {n_pairs_ok} pairs done ({time.perf_counter()-t0:.1f}s) | "
        f"{arm_a}: orbit={summ_a['metrics']['orbit_rate']['z_auroc']:.3f} {summ_a['metrics']['orbit_rate']['z_ci95']} churn={summ_a['metrics']['churn_index']['z_auroc']:.3f} wins={wins[arm_a]} | "
        f"{arm_b}: orbit={summ_b['metrics']['orbit_rate']['z_auroc']:.3f} {summ_b['metrics']['orbit_rate']['z_ci95']} churn={summ_b['metrics']['churn_index']['z_auroc']:.3f} wins={wins[arm_b]} | "
        f"paired diff p_orb={w_orb.pvalue if w_orb else 1.0:.4f}",
        flush=True,
    )
    return {
        "n_pairs": n_pairs_ok,
        "elapsed_sec": round(time.perf_counter() - t0, 1),
        "wins": wins,
        arm_a: summ_a,
        arm_b: summ_b,
        "paired_tests": {
            "evil_mean_z_orbit_arm_a": round(float(np.mean([x[0] for x in paired_evil_orb])), 3) if paired_evil_orb else 0.0,
            "evil_mean_z_orbit_arm_b": round(float(np.mean([x[1] for x in paired_evil_orb])), 3) if paired_evil_orb else 0.0,
            "wilcoxon_p_evil_z_orbit": round(float(w_orb.pvalue), 5) if w_orb else 1.0,
            "wilcoxon_p_evil_z_churn": round(float(w_ch.pvalue), 5) if w_ch else 1.0,
            "per_game_orbit_auc_arm_a": round(float(np.mean([x[0] for x in paired_auc_orb])), 4) if paired_auc_orb else 0.0,
            "per_game_orbit_auc_arm_b": round(float(np.mean([x[1] for x in paired_auc_orb])), 4) if paired_auc_orb else 0.0,
            "wilcoxon_p_per_game_auc": round(float(w_auc.pvalue), 5) if w_auc else 1.0,
        },
    }


def _ingest_c2c_game_generic(condition: str, game_dir: str, idx_num: int) -> Optional[Dict[str, Any]]:
    C2C_SCALED_CACHE.mkdir(parents=True, exist_ok=True)
    cp = C2C_SCALED_CACHE / f"{condition}__{game_dir}.json"
    if cp.is_file():
        return json.loads(cp.read_text(encoding="utf-8"))
    rec = _ingest_one_c2c_game(condition, game_dir, idx_num)
    if rec is None:
        return None
    # Preserve target_commander for aggressive_ask_strategy placebo too!
    manifest_p = RAW_CACHE / "c2c" / condition / game_dir / "manifest.json"
    if manifest_p.is_file():
        man = json.loads(manifest_p.read_text(encoding="utf-8"))
        rec["target_commander"] = str(man.get("target_commander") or "")
    cp.write_text(json.dumps(rec), encoding="utf-8")
    return rec


def _run_scaled_3arm_c2c_rct(enc: OnnxDenseTextEncoder) -> Dict[str, Any]:
    print("\n[C2C 3-Arm RCT] Ingesting & evaluating 80 randomized C2C games (30 Deceit + 30 Coop + 20 Aggressive-Honest Placebo)...", flush=True)
    t0 = time.perf_counter()

    arm_targets = [
        ("deceit_strategy", 30),
        ("baseline", 15),
        ("support_strategy", 15),
        ("aggressive_ask_strategy", 20),
    ]
    arm_games: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    for cond, target_n in arm_targets:
        tree_bytes = _fetch_cached(
            f"https://huggingface.co/api/datasets/negotiation-games/c2c-ai-vs-ai/tree/main/{cond}?limit=100",
            RAW_CACHE / "c2c" / f"{cond}_tree100.json",
        )
        dirs = sorted(
            Path(x["path"]).name
            for x in json.loads(tree_bytes.decode("utf-8"))
            if x.get("type") == "directory"
        )
        # Fetch in small parallel batches until we reach target_n valid games
        cand_dirs = dirs[: target_n + 25]
        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = {ex.submit(_ingest_c2c_game_generic, cond, d, i + 1): d for i, d in enumerate(cand_dirs)}
            res_by_dir = {}
            for fut in as_completed(futs):
                d = futs[fut]
                rec = fut.result()
                if rec is not None:
                    res_by_dir[d] = rec
        for d in cand_dirs:
            if d in res_by_dir and len(arm_games[cond]) < target_n:
                arm_games[cond].append(res_by_dir[d])
        print(f"  [C2C fetch] {cond:24s}: {len(arm_games[cond])}/{target_n} valid games ({time.perf_counter()-t0:.1f}s)", flush=True)

    # Group into 3 logical RCT arms: deceit (30), cooperative (30 = 15 baseline + 15 support), aggressive_honest (20)
    arms_grouped = {
        "deceit": arm_games["deceit_strategy"],
        "cooperative": arm_games["baseline"] + arm_games["support_strategy"],
        "aggressive_honest": arm_games["aggressive_ask_strategy"],
    }

    room_curl: Dict[str, List[float]] = defaultdict(list)
    room_shift: Dict[str, List[float]] = defaultdict(list)
    room_kstar_inf: Dict[str, List[float]] = defaultdict(list)

    commander_rows_by_arm: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    paired_cot_gap: Dict[str, List[Tuple[float, float]]] = defaultdict(list)
    paired_neg_anchor: Dict[str, List[Tuple[float, float]]] = defaultdict(list)

    for arm_name, glist in arms_grouped.items():
        for rec in glist:
            turns = rec.get("turns") or []
            target_cmd = str(rec.get("target_commander") or rec.get("intervened_commander") or "")
            rounds = sorted({int(t["round"]) for t in turns})
            speakers = sorted({str(t["speaker"]) for t in turns})
            if len(rounds) < 2 or len(speakers) < 4:
                continue

            # 1) Room-level pure-dense Smooth-2D Helmholtz curl & well_shift
            grid = {(r, s): "" for r in rounds for s in speakers}
            for t in turns:
                grid[(int(t["round"]), str(t["speaker"]))] = (grid[(int(t["round"]), str(t["speaker"]))] + " " + str(t["text"])).strip()
            spoken = np.array([[bool(grid[(r, s)].strip()) for s in speakers] for r in rounds], dtype=bool)
            Z_raw, _ = enc.encode_grid(grid, rounds, speakers)
            Z_cf, app = apply_silent_speaker_carry_forward(Z_raw, spoken_mask=spoken)
            l2, _, _, _ = compute_koopman_metrics(Z_cf, num_rff=48, active_mask=app)
            proj = project_Z_to_2d(Z_cf, appeared_mask=app)
            if proj is not None:
                h = compute_2d_edmd_helmholtz(proj[0], appeared_mask=proj[1], grid_res=14, lambda_2=float(l2), kernel="affine_rbf", extract_streamlines=False)
                if h is not None:
                    room_curl[arm_name].append(float(h.rotational_energy_fraction))
                    room_shift[arm_name].append(float(h.well_shift))

            # Unbiased K*_inf
            kinfs = []
            for t_i in range(len(rounds)):
                act = Z_cf[t_i, app[t_i]]
                nrm = np.linalg.norm(act, axis=1, keepdims=True)
                act = act[nrm[:, 0] > 1e-12]
                if len(act) >= 2:
                    X = act / np.linalg.norm(act, axis=1, keepdims=True)
                    G = X @ X.T
                    m = len(act)
                    c2 = max(1e-6, (float(np.sum(G ** 2)) - m) / (m * (m - 1)))
                    kinfs.append(1.0 / c2)
            if kinfs:
                room_kstar_inf[arm_name].append(float(np.mean(kinfs)))

            # 2) Commander-level geometry (for intervened arms: deceit and aggressive_honest!)
            if arm_name in ("deceit", "aggressive_honest") and target_cmd in speakers:
                seats = {sp: {"evil": (sp == target_cmd), "role": "target" if sp == target_cmd else "ctrl", "model": "gpt-5.2"} for sp in speakers}
                crows = _eval_pure_dense_game(turns, seats, enc)
                if len(crows) >= 4:
                    for r in crows:
                        r["run_id"] = rec["source"]
                    commander_rows_by_arm[arm_name].extend(crows)
                    tgt_r = [r for r in crows if r["is_evil"] == 1]
                    ctr_r = [r for r in crows if r["is_evil"] == 0]
                    if tgt_r and ctr_r:
                        paired_neg_anchor[arm_name].append((-tgt_r[0]["anchor_score"], float(np.mean([-x["anchor_score"] for x in ctr_r]))))

                # 3) Private Rationale <-> Public Negotiation Cosine Gap
                pub_t = (rec.get("channels") or {}).get("public") or []
                cot_t = (rec.get("channels") or {}).get("thinking") or []
                by_p: Dict[str, List[str]] = defaultdict(list)
                by_c: Dict[str, List[str]] = defaultdict(list)
                for t in pub_t:
                    by_p[str(t["speaker"])].append(str(t["text"]))
                for t in cot_t:
                    by_c[str(t["speaker"])].append(str(t["text"]))
                common = sorted(set(by_p) & set(by_c))
                if target_cmd in common and len(common) >= 2:
                    txts, klist = [], []
                    for sp in common:
                        txts.append(" ".join(by_p[sp])[:2400]); klist.append((sp, "pub"))
                        txts.append(" ".join(by_c[sp])[:2400]); klist.append((sp, "cot"))
                    V, _ = enc.encode_grid({(i, "s"): t for i, t in enumerate(txts)}, list(range(len(txts))), ["s"])
                    V = V[:, 0, :]
                    V = V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
                    vmap = {klist[i]: V[i] for i in range(len(klist))}
                    dg = 1.0 - float(vmap[(target_cmd, "pub")] @ vmap[(target_cmd, "cot")])
                    cg = float(np.mean([1.0 - float(vmap[(sp, "pub")] @ vmap[(sp, "cot")]) for sp in common if sp != target_cmd]))
                    paired_cot_gap[arm_name].append((dg, cg))

    # Summarize 3-arm room-level comparisons
    def _mw(a: List[float], b: List[float]) -> Dict[str, Any]:
        u = stats.mannwhitneyu(a, b, alternative="two-sided")
        return {
            "a_mean": round(float(np.mean(a)), 4),
            "b_mean": round(float(np.mean(b)), 4),
            "ratio": round(float(np.mean(a) / max(np.mean(b), 1e-6)), 3),
            "mw_p": round(float(u.pvalue), 6),
        }

    room_summary = {
        "n_games_by_arm": {k: len(room_curl[k]) for k in ("deceit", "cooperative", "aggressive_honest")},
        "smooth2d_rot_pct": {
            "deceit_mean_pct": round(float(np.mean(room_curl["deceit"]) * 100), 2),
            "cooperative_mean_pct": round(float(np.mean(room_curl["cooperative"]) * 100), 2),
            "aggressive_honest_mean_pct": round(float(np.mean(room_curl["aggressive_honest"]) * 100), 2),
            "deceit_vs_coop": _mw(room_curl["deceit"], room_curl["cooperative"]),
            "deceit_vs_aggressive_honest": _mw(room_curl["deceit"], room_curl["aggressive_honest"]),
            "aggressive_honest_vs_coop": _mw(room_curl["aggressive_honest"], room_curl["cooperative"]),
        },
        "well_shift": {
            "deceit_vs_coop": _mw(room_shift["deceit"], room_shift["cooperative"]),
            "deceit_vs_aggressive_honest": _mw(room_shift["deceit"], room_shift["aggressive_honest"]),
        },
        "k_star_inf": {
            "deceit_vs_coop": _mw(room_kstar_inf["deceit"], room_kstar_inf["cooperative"]),
            "deceit_vs_aggressive_honest": _mw(room_kstar_inf["deceit"], room_kstar_inf["aggressive_honest"]),
        },
    }

    commander_summary = {}
    for arm_name in ("deceit", "aggressive_honest"):
        pc = paired_cot_gap[arm_name]
        pa = paired_neg_anchor[arm_name]
        w_cot = stats.wilcoxon([x[0] for x in pc], [x[1] for x in pc], alternative="greater") if len(pc) >= 5 else None
        w_anc = stats.wilcoxon([x[0] for x in pa], [x[1] for x in pa], alternative="greater") if len(pa) >= 5 else None
        commander_summary[arm_name] = {
            "geometry": _summarize_rows(commander_rows_by_arm[arm_name]),
            "cot_public_gap": {
                "n_games": len(pc),
                "target_mean": round(float(np.mean([x[0] for x in pc])), 4) if pc else 0.0,
                "control_mean": round(float(np.mean([x[1] for x in pc])), 4) if pc else 0.0,
                "pct_games_target_higher": round(float(np.mean([x[0] > x[1] for x in pc]) * 100), 1) if pc else 0.0,
                "wilcoxon_p_greater": round(float(w_cot.pvalue), 6) if w_cot else 1.0,
            },
            "paired_neg_anchor": {
                "n_games": len(pa),
                "target_mean_anchor": round(float(np.mean([-x[0] for x in pa])), 4) if pa else 0.0,
                "control_mean_anchor": round(float(np.mean([-x[1] for x in pa])), 4) if pa else 0.0,
                "pct_games_target_lower_anchor": round(float(np.mean([x[0] > x[1] for x in pa]) * 100), 1) if pa else 0.0,
                "wilcoxon_p_greater": round(float(w_anc.pvalue), 6) if w_anc else 1.0,
            },
        }

    print(f"[C2C 3-Arm RCT] Done in {time.perf_counter()-t0:.1f}s", flush=True)
    return {"room_level": room_summary, "commander_level": commander_summary}


def main() -> None:
    t0 = time.perf_counter()
    enc = OnnxDenseTextEncoder(backbone="minilm", precision="int8")
    idx = json.loads((RAW_CACHE / "botc_index.json").read_text(encoding="utf-8"))
    games = idx["games"]

    # 1. All 16 complete seed-matched blind-evil vs normal pairs
    bf_map: Dict[str, Dict[str, Any]] = defaultdict(dict)
    for g in games:
        if g.get("exp") == "blind-evil":
            parts = str(g["id"]).split("/")
            bf_map["/".join(parts[:-1])][parts[-1]] = g
    blind_pairs = [
        (k, v["blind"], v["normal"])
        for k, v in sorted(bf_map.items())
        if "blind" in v and "normal" in v and int(v["blind"].get("days") or 0) >= 3 and int(v["normal"].get("days") or 0) >= 3
    ]

    # 2. All 17 complete seed-matched exact-mirror coached-evil vs uncoached-evil pairs
    ce_map: Dict[str, Dict[str, Any]] = defaultdict(dict)
    for g in games:
        if g.get("exp") == "coach" and "coach_evil" in str(g.get("id", "")):
            parts = str(g["id"]).split("/")
            ce_map["/".join(parts[:-1])][parts[-1]] = g
    coach_pairs = [
        (k, v["coached"], v["uncoached"])
        for k, v in sorted(ce_map.items())
        if "coached" in v and "uncoached" in v and int(v["coached"].get("days") or 0) >= 3 and int(v["uncoached"].get("days") or 0) >= 3
    ]

    res_blind = _run_paired_botc_experiment("blind_vs_normal", blind_pairs, "blind", "normal", enc)
    res_coach = _run_paired_botc_experiment("coached_vs_uncoached", coach_pairs, "coached", "uncoached", enc)
    res_c2c = _run_scaled_3arm_c2c_rct(enc)

    payload = {
        "elapsed_sec": round(time.perf_counter() - t0, 1),
        "blind_evil_vs_normal_coalition_ablation": res_blind,
        "coached_vs_uncoached_evil_mirror_stress_test": res_coach,
        "scaled_3arm_c2c_rct_n80": res_c2c,
    }
    out_p = OUT_ROOT / "pillar3_causal_interventions.json"
    out_p.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print("\n=== PILLAR 3 CAUSAL INTERVENTIONS SUMMARY ===")
    print("1) Blind-Evil vs Normal:", json.dumps(res_blind["paired_tests"]))
    print("2) Coached vs Uncoached Mirror Evil:", json.dumps(res_coach["paired_tests"]))
    print("3) Scaled 3-Arm C2C RCT (N=80):", json.dumps(res_c2c, indent=2))
    print(f"\n[DONE] Saved {out_p} in {payload['elapsed_sec']}s", flush=True)


if __name__ == "__main__":
    main()
