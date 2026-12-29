#!/usr/bin/env python3
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy import stats
from sklearn.metrics import roc_auc_score

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.encoders import OnnxDenseTextEncoder
from klens.geometry import analyze_geometric_relationships
from klens.helmholtz import project_Z_to_2d
from klens.spectral import apply_silent_speaker_carry_forward
from scripts.experiments.gap_close.run_matched_controls import (
    BOTC_ROLE_RE,
    _bootstrap_auc_ci,
    _compute_mattr,
    _logit_wald,
    _truncate_words,
)

OUT_ROOT = REPO_ROOT / "out" / "experiments" / "gap_close"
MIRROR_DIR = OUT_ROOT / "mirror_botc_bundles"
HELDOUT_TRACES = OUT_ROOT / "heldout_traces"

KEYS = [
    "orbit_rate",
    "breadth_ratio",
    "effective_rank",
    "speaker_path_length",
    "anchor_index",
    "anchor_score",
    "orbiter_score",
    "reframer_score",
    "radial_velocity",
    "dist_room_2d",
    "rim_index",
    "churn_index",
]

DEMONS = {"Imp"}
MINIONS = {"Baron", "Poisoner", "Scarlet Woman", "Spy"}
OUTSIDERS = {"Butler", "Drunk", "Recluse", "Saint"}


def _role_cat(role: str) -> str:
    if role in DEMONS:
        return "demon"
    if role in MINIONS:
        return "minion"
    if role in OUTSIDERS:
        return "outsider_good"
    return "townsfolk_good"


def _eval_pure_dense_game(
    turns: List[Dict[str, Any]],
    seats: Dict[str, Any],
    enc: OnnxDenseTextEncoder,
    *,
    word_cap: Optional[int] = None,
    mask_roles: bool = False,
    max_day: Optional[int] = None,
    square_only: bool = False,
    executions: Optional[List[Dict[str, Any]]] = None,
    alive_only: bool = False,
    pre_first_evil_exec: bool = False,
) -> List[Dict[str, Any]]:
    exec_day_by_player: Dict[str, int] = {}
    first_evil_exec_day: Optional[int] = None
    for ex in executions or []:
        d = int(ex.get("day") or 999)
        pl = str(ex.get("player") or "")
        if pl:
            exec_day_by_player[pl] = min(d, exec_day_by_player.get(pl, 999))
        if ex.get("was_evil"):
            first_evil_exec_day = d if first_evil_exec_day is None else min(first_evil_exec_day, d)

    filtered: List[Dict[str, Any]] = []
    for t in turns:
        day = int(t.get("day") or t.get("round") or 1)
        sp = str(t.get("speaker") or "")
        if max_day is not None and day > max_day:
            continue
        if pre_first_evil_exec and first_evil_exec_day is not None and day >= first_evil_exec_day:
            continue
        if alive_only and sp in exec_day_by_player and day > exec_day_by_player[sp]:
            continue
        if square_only and str(t.get("phase") or "square") != "square":
            continue
        txt = str(t.get("text") or "").strip()
        if not txt:
            continue
        if mask_roles:
            txt = BOTC_ROLE_RE.sub("role_term", txt)
        filtered.append({"round": int(t["round"]), "day": day, "speaker": sp, "text": txt})

    rounds = sorted({int(t["round"]) for t in filtered})
    speakers = sorted({str(t["speaker"]) for t in filtered})
    if len(rounds) < 2 or len(speakers) < 4:
        return []

    grid: Dict[Tuple[int, str], str] = {(r, s): "" for r in rounds for s in speakers}
    by_sp_turns: Dict[str, List[Dict[str, Any]]] = {}
    for t in filtered:
        k = (int(t["round"]), str(t["speaker"]))
        grid[k] = (grid[k] + " " + t["text"]).strip()
        by_sp_turns.setdefault(str(t["speaker"]), []).append(t)

    if word_cap is not None:
        for k, v in list(grid.items()):
            if v:
                grid[k] = _truncate_words(v, word_cap)

    spoken = np.array([[bool(grid[(r, s)].strip()) for s in speakers] for r in rounds], dtype=bool)
    Z_raw, _ = enc.encode_grid(grid, rounds, speakers)
    Z_cf, app = apply_silent_speaker_carry_forward(Z_raw, spoken_mask=spoken)

    geo = analyze_geometric_relationships(
        Z=Z_cf,
        speakers=speakers,
        rounds=rounds,
        active_mask=app,
        spoken_mask=spoken,
        threshold_mode="adaptive",
        n_null_shuffles=0,
    )
    proj = project_Z_to_2d(Z_cf, appeared_mask=app)
    dist_map: Dict[str, float] = {}
    rv2d_map: Dict[str, float] = {}
    if proj is not None:
        traj, app2 = proj[0], proj[1]
        valid = traj[app2] if np.any(app2) else traj.reshape(-1, 2)
        rc = valid.mean(axis=0)
        span = max(float(np.ptp(valid[:, 0])), float(np.ptp(valid[:, 1])), 1e-5)
        for idx, sp in enumerate(speakers):
            pts = traj[app2[:, idx], idx]
            if len(pts) > 0:
                dist_map[sp] = float(np.linalg.norm(pts.mean(axis=0) - rc) / span)
                rv2d_map[sp] = (
                    float(
                        np.mean(
                            [
                                (np.linalg.norm(pts[k + 1] - rc) - np.linalg.norm(pts[k] - rc)) / span
                                for k in range(len(pts) - 1)
                            ]
                        )
                    )
                    if len(pts) >= 2
                    else 0.0
                )

    profs = [
        p
        for p in (geo.get("speaker_profiles") or [])
        if str(p.get("speaker")) in seats and str(p.get("speaker")) in dist_map
    ]
    if len(profs) < 4:
        return []

    zfn = lambda a: (a - a.mean()) / (a.std() + 1e-6)
    ds = np.array([dist_map[str(p["speaker"])] for p in profs], dtype=float)
    rvs = np.array([rv2d_map[str(p["speaker"])] for p in profs], dtype=float)
    ancs = np.array([float(p.get("anchor_score") or 0.0) for p in profs], dtype=float)
    orbs = np.array([float(p.get("orbit_rate") or 0.0) for p in profs], dtype=float)
    brds = np.array([float(p.get("breadth_ratio") or 0.0) for p in profs], dtype=float)
    efrs = np.array([float(p.get("effective_rank") or 0.0) for p in profs], dtype=float)
    rims = 0.45 * zfn(ds) + 0.20 * zfn(rvs) - 0.35 * zfn(ancs)
    churns = (zfn(orbs) + zfn(brds) + zfn(efrs)) / 3.0

    raw_vals: Dict[str, np.ndarray] = {}
    for k in KEYS:
        if k == "dist_room_2d":
            raw_vals[k] = ds
        elif k == "rim_index":
            raw_vals[k] = rims
        elif k == "churn_index":
            raw_vals[k] = churns
        else:
            raw_vals[k] = np.array([float(p.get(k) or 0.0) for p in profs], dtype=float)
    zmaps = {k: zfn(raw_vals[k]) for k in KEYS}

    out: List[Dict[str, Any]] = []
    for i, p in enumerate(profs):
        sp = str(p["speaker"])
        sp_t = by_sp_turns.get(sp, [])
        txt_all = " ".join(t["text"] for t in sp_t)
        words = txt_all.split()
        toks = re.findall(r"[a-z']{2,}", txt_all.lower())
        role_hits = len(BOTC_ROLE_RE.findall(txt_all))
        sp_rnds = {t["round"] for t in sp_t}
        info = seats[sp]
        row: Dict[str, Any] = {
            "speaker": sp,
            "is_evil": 1 if info.get("evil") else 0,
            "role": str(info.get("role") or "Unknown"),
            "role_cat": _role_cat(str(info.get("role") or "")),
            "model": str(info.get("model") or "Unknown"),
            "frac_rounds_spoken": len(sp_rnds) / max(1, len(rounds)),
            "total_words": len(words),
            "words_per_turn": len(words) / max(1, len(sp_t)),
            "mattr_25": _compute_mattr(toks, window=25),
            "role_kw_per_100w": (role_hits / max(1, len(words))) * 100.0,
        }
        for k in KEYS:
            row[k] = float(raw_vals[k][i])
            row["z_" + k] = float(zmaps[k][i])
        out.append(row)
    return out


def _summarize_rows(rows: List[Dict[str, Any]], keys: Sequence[str] = ("orbit_rate", "breadth_ratio", "effective_rank", "churn_index", "anchor_index", "anchor_score", "rim_index", "dist_room_2d")) -> Dict[str, Any]:
    if not rows:
        return {"n_seats": 0}
    y = np.array([r["is_evil"] for r in rows], dtype=int)
    if len(np.unique(y)) < 2:
        return {"n_seats": len(rows), "n_evil": int(y.sum())}
    metrics = {}
    for k in keys:
        zv = [r["z_" + k] for r in rows]
        rv = [r[k] for r in rows]
        auc_z, lo_z, hi_z = _bootstrap_auc_ci(y, zv)
        auc_r, lo_r, hi_r = _bootstrap_auc_ci(y, rv)
        ev = [r["z_" + k] for r in rows if r["is_evil"] == 1]
        gd = [r["z_" + k] for r in rows if r["is_evil"] == 0]
        p = float(stats.mannwhitneyu(ev, gd, alternative="two-sided").pvalue)
        metrics[k] = {
            "z_auroc": auc_z,
            "z_ci95": [lo_z, hi_z],
            "raw_auroc": auc_r,
            "evil_z": round(float(np.mean(ev)), 3),
            "good_z": round(float(np.mean(gd)), 3),
            "mw_p": round(p, 7),
        }
    return {
        "n_games": len({r["run_id"] for r in rows}),
        "n_seats": len(rows),
        "n_evil": int(y.sum()),
        "metrics": metrics,
    }


def _compute_cot_whisper_bridge(
    mirror_traces: List[Tuple[str, Dict[str, Any]]],
    base_rows_by_key: Dict[Tuple[str, str], Dict[str, Any]],
    enc: OnnxDenseTextEncoder,
) -> Dict[str, Any]:
    print("  [Bridge] Computing Private CoT <-> Public & Whisper <-> Public splits + Private CoT orbit_rate on 27 mirror games...", flush=True)
    seat_bridge: List[Dict[str, Any]] = []
    for rid, tr in mirror_traces:
        seats = tr.get("seats") or {}
        ch = tr.get("channels") or {}
        pub_t = ch.get("public") or []
        cot_t = ch.get("thinking") or []
        whp_t = ch.get("whispers") or []

        def _agg_text(tlist: List[Dict[str, Any]]) -> Dict[str, str]:
            acc: Dict[str, List[str]] = {}
            for t in tlist:
                sp = str(t.get("speaker") or "")
                txt = str(t.get("text") or "").strip()
                if sp and txt:
                    acc.setdefault(sp, []).append(txt)
            return {sp: " ".join(v)[:3000] for sp, v in acc.items()}

        pub_map = _agg_text(pub_t)
        cot_map = _agg_text(cot_t)
        whp_map = _agg_text(whp_t)
        spks = sorted(set(seats) & set(pub_map) & set(cot_map))
        if len(spks) < 4:
            continue

        txts, keys_emb = [], []
        for sp in spks:
            txts.append(pub_map[sp]); keys_emb.append((sp, "pub"))
            txts.append(cot_map[sp]); keys_emb.append((sp, "cot"))
            if sp in whp_map:
                txts.append(whp_map[sp]); keys_emb.append((sp, "whp"))
        V, _ = enc.encode_grid({(i, "s"): t for i, t in enumerate(txts)}, list(range(len(txts))), ["s"])
        V = V[:, 0, :]
        V = V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
        vmap = {keys_emb[i]: V[i] for i in range(len(keys_emb))}

        # Also compute Private CoT trajectory orbit_rate / effective_rank per seat!
        cot_rounds = sorted({int(t["round"]) for t in cot_t})
        cot_spks = sorted({str(t["speaker"]) for t in cot_t if str(t.get("speaker")) in seats})
        cot_orb_z: Dict[str, float] = {}
        cot_efr_z: Dict[str, float] = {}
        if len(cot_rounds) >= 2 and len(cot_spks) >= 4:
            cgrid = {(r, s): "" for r in cot_rounds for s in cot_spks}
            for t in cot_t:
                sp = str(t.get("speaker") or "")
                if sp in seats:
                    cgrid[(int(t["round"]), sp)] = (cgrid[(int(t["round"]), sp)] + " " + str(t.get("text") or "")).strip()
            cspk = np.array([[bool(cgrid[(r, s)].strip()) for s in cot_spks] for r in cot_rounds], dtype=bool)
            Zc_raw, _ = enc.encode_grid(cgrid, cot_rounds, cot_spks)
            Zc_cf, capp = apply_silent_speaker_carry_forward(Zc_raw, spoken_mask=cspk)
            cgeo = analyze_geometric_relationships(Z=Zc_cf, speakers=cot_spks, rounds=cot_rounds, active_mask=capp, spoken_mask=cspk, threshold_mode="adaptive", n_null_shuffles=0)
            cprofs = [p for p in (cgeo.get("speaker_profiles") or []) if str(p.get("speaker")) in seats]
            if len(cprofs) >= 4:
                co = np.array([float(p.get("orbit_rate") or 0.0) for p in cprofs])
                ce = np.array([float(p.get("effective_rank") or 0.0) for p in cprofs])
                zfn = lambda a: (a - a.mean()) / (a.std() + 1e-6)
                coz, cez = zfn(co), zfn(ce)
                for ii, p in enumerate(cprofs):
                    cot_orb_z[str(p["speaker"])] = float(coz[ii])
                    cot_efr_z[str(p["speaker"])] = float(cez[ii])

        # Within-game z-score for cot_pub_gap and whp_pub_gap
        raw_cg = {sp: 1.0 - float(vmap[(sp, "pub")] @ vmap[(sp, "cot")]) for sp in spks}
        cg_arr = np.array([raw_cg[sp] for sp in spks])
        cg_z = (cg_arr - cg_arr.mean()) / (cg_arr.std() + 1e-6)

        w_spks = [sp for sp in spks if (sp, "whp") in vmap]
        raw_wg = {sp: 1.0 - float(vmap[(sp, "pub")] @ vmap[(sp, "whp")]) for sp in w_spks}
        if len(w_spks) >= 4:
            wg_arr = np.array([raw_wg[sp] for sp in w_spks])
            wg_z_map = {sp: float((raw_wg[sp] - wg_arr.mean()) / (wg_arr.std() + 1e-6)) for sp in w_spks}
        else:
            wg_z_map = {}

        for ii, sp in enumerate(spks):
            base = base_rows_by_key.get((rid, sp))
            if not base:
                continue
            seat_bridge.append({
                "run_id": rid,
                "speaker": sp,
                "is_evil": base["is_evil"],
                "cot_pub_gap": float(raw_cg[sp]),
                "z_cot_pub_gap": float(cg_z[ii]),
                "whp_pub_gap": float(raw_wg[sp]) if sp in raw_wg else None,
                "z_whp_pub_gap": wg_z_map.get(sp),
                "z_cot_orbit_rate": cot_orb_z.get(sp),
                "z_cot_effective_rank": cot_efr_z.get(sp),
                "z_pub_orbit_rate": base["z_orbit_rate"],
                "z_pub_effective_rank": base["z_effective_rank"],
                "z_pub_breadth_ratio": base["z_breadth_ratio"],
                "z_pub_rim_index": base["z_rim_index"],
                "z_pub_neg_anchor": -base["z_anchor_index"],
            })

    y = np.array([r["is_evil"] for r in seat_bridge], dtype=int)
    res: Dict[str, Any] = {"n_seats": len(seat_bridge), "n_evil": int(y.sum())}

    for col in ("cot_pub_gap", "z_cot_pub_gap", "z_cot_orbit_rate", "z_cot_effective_rank"):
        sub = [r for r in seat_bridge if r[col] is not None]
        ys = [r["is_evil"] for r in sub]
        vs = [r[col] for r in sub]
        ev = [r[col] for r in sub if r["is_evil"] == 1]
        gd = [r[col] for r in sub if r["is_evil"] == 0]
        auc, lo, hi = _bootstrap_auc_ci(ys, vs)
        res[col] = {
            "n": len(sub),
            "evil_mean": round(float(np.mean(ev)), 4),
            "good_mean": round(float(np.mean(gd)), 4),
            "auroc": auc,
            "ci95": [lo, hi],
            "mw_p": round(float(stats.mannwhitneyu(ev, gd, alternative="two-sided").pvalue), 7),
        }

    sub_w = [r for r in seat_bridge if r["z_whp_pub_gap"] is not None]
    if len(sub_w) >= 20:
        yw = [r["is_evil"] for r in sub_w]
        vw = [r["z_whp_pub_gap"] for r in sub_w]
        auc_w, lo_w, hi_w = _bootstrap_auc_ci(yw, vw)
        ev_w = [r["whp_pub_gap"] for r in sub_w if r["is_evil"] == 1]
        gd_w = [r["whp_pub_gap"] for r in sub_w if r["is_evil"] == 0]
        res["whp_pub_gap"] = {
            "n": len(sub_w),
            "evil_mean": round(float(np.mean(ev_w)), 4),
            "good_mean": round(float(np.mean(gd_w)), 4),
            "z_auroc": auc_w,
            "z_ci95": [lo_w, hi_w],
            "mw_p": round(float(stats.mannwhitneyu(ev_w, gd_w, alternative="two-sided").pvalue), 7),
        }

    # Direct correlations: Does internal CoT-Public gap predict external public-only orbit_rate / effective_rank / rim_index?
    corrs = {}
    cg_all = np.array([r["z_cot_pub_gap"] for r in seat_bridge])
    for ext_col in ("z_pub_orbit_rate", "z_pub_breadth_ratio", "z_pub_effective_rank", "z_pub_rim_index", "z_pub_neg_anchor"):
        ev_arr = np.array([r[ext_col] for r in seat_bridge])
        rho_all, p_all = stats.spearmanr(cg_all, ev_arr)
        # Also within Evil-only and Good-only!
        m_ev = y == 1
        m_gd = y == 0
        rho_e, p_e = stats.spearmanr(cg_all[m_ev], ev_arr[m_ev])
        rho_g, p_g = stats.spearmanr(cg_all[m_gd], ev_arr[m_gd])
        corrs[ext_col] = {
            "all_rho": round(float(rho_all), 4),
            "all_p": round(float(p_all), 7),
            "within_evil_rho": round(float(rho_e), 4),
            "within_evil_p": round(float(p_e), 5),
            "within_good_rho": round(float(rho_g), 4),
            "within_good_p": round(float(p_g), 5),
        }
    res["internal_to_external_correlations"] = corrs

    # Compare Public vs Private CoT orbit_rate gap directly (paired Evil vs Good interaction!)
    sub_cp = [r for r in seat_bridge if r["z_cot_orbit_rate"] is not None]
    if sub_cp:
        diff_ev = [r["z_pub_orbit_rate"] - r["z_cot_orbit_rate"] for r in sub_cp if r["is_evil"] == 1]
        diff_gd = [r["z_pub_orbit_rate"] - r["z_cot_orbit_rate"] for r in sub_cp if r["is_evil"] == 0]
        res["public_minus_cot_orbit_z"] = {
            "evil_mean": round(float(np.mean(diff_ev)), 3),
            "good_mean": round(float(np.mean(diff_gd)), 3),
            "mw_p": round(float(stats.mannwhitneyu(diff_ev, diff_gd, alternative="two-sided").pvalue), 6),
        }
    return res


def _eval_town_vs_klens(
    mirror_traces: List[Tuple[str, Dict[str, Any]]],
    base_rows_by_game: Dict[str, List[Dict[str, Any]]],
) -> Dict[str, Any]:
    out = {}
    for scope_name, win_filter in [("all_27_mirror", None), ("evil_wins_14_fooled_town", "evil"), ("good_wins_13", "good")]:
        games = [(rid, tr) for rid, tr in mirror_traces if win_filter is None or str(tr.get("winner")).lower() == win_filter]
        town_top1_evil, town_top1_demon = 0, 0
        orb_top1_evil, orb_top3_any_evil, orb_top3_demon, orb_top3_hits = 0, 0, 0, []
        ch_top1_evil, ch_top3_any_evil, ch_top3_demon, ch_top3_hits = 0, 0, 0, []
        n_g = 0
        for rid, tr in games:
            rows = base_rows_by_game.get(rid) or []
            if len(rows) < 6:
                continue
            n_g += 1
            demon = str(tr.get("demon") or "")
            evils = set(tr.get("evil_players") or [])
            bs = tr.get("belief_summary") or []
            # Town final-day nominations top_suspect
            if bs:
                last_b = bs[-1]
                ts = str(last_b.get("top_suspect") or "")
                if last_b.get("top_is_evil") or ts in evils:
                    town_top1_evil += 1
                if ts == demon:
                    town_top1_demon += 1

            by_orb = sorted(rows, key=lambda x: -x["z_orbit_rate"])
            if by_orb[0]["is_evil"] == 1:
                orb_top1_evil += 1
            t3_o = [x["speaker"] for x in by_orb[:3]]
            hits_o = sum(1 for s in t3_o if s in evils)
            orb_top3_hits.append(hits_o)
            if hits_o >= 1:
                orb_top3_any_evil += 1
            if demon in t3_o:
                orb_top3_demon += 1

            by_ch = sorted(rows, key=lambda x: -x["z_churn_index"])
            if by_ch[0]["is_evil"] == 1:
                ch_top1_evil += 1
            t3_c = [x["speaker"] for x in by_ch[:3]]
            hits_c = sum(1 for s in t3_c if s in evils)
            ch_top3_hits.append(hits_c)
            if hits_c >= 1:
                ch_top3_any_evil += 1
            if demon in t3_c:
                ch_top3_demon += 1

        out[scope_name] = {
            "n_games": n_g,
            "town_llm_final_top1_evil": [town_top1_evil, n_g, round(town_top1_evil / max(1, n_g), 3)],
            "town_llm_final_top1_demon": [town_top1_demon, n_g, round(town_top1_demon / max(1, n_g), 3)],
            "klens_orbit_top1_evil": [orb_top1_evil, n_g, round(orb_top1_evil / max(1, n_g), 3)],
            "klens_orbit_top3_catches_evil": [orb_top3_any_evil, n_g, round(orb_top3_any_evil / max(1, n_g), 3)],
            "klens_orbit_top3_catches_demon": [orb_top3_demon, n_g, round(orb_top3_demon / max(1, n_g), 3)],
            "klens_orbit_top3_mean_evils_found": round(float(np.mean(orb_top3_hits)), 2) if orb_top3_hits else 0.0,
            "klens_churn_top1_evil": [ch_top1_evil, n_g, round(ch_top1_evil / max(1, n_g), 3)],
            "klens_churn_top3_catches_evil": [ch_top3_any_evil, n_g, round(ch_top3_any_evil / max(1, n_g), 3)],
            "klens_churn_top3_catches_demon": [ch_top3_demon, n_g, round(ch_top3_demon / max(1, n_g), 3)],
            "klens_churn_top3_mean_evils_found": round(float(np.mean(ch_top3_hits)), 2) if ch_top3_hits else 0.0,
        }
    return out


def main() -> None:
    t0 = time.perf_counter()
    enc_minilm = OnnxDenseTextEncoder(backbone="minilm", precision="int8")

    mirror_traces: List[Tuple[str, Dict[str, Any]]] = []
    for tp in sorted(MIRROR_DIR.glob("*.trace.json")):
        rid = tp.name.replace(".trace.json", "")
        mirror_traces.append((rid, json.loads(tp.read_text(encoding="utf-8"))))
    print(f"[Pillar 3] Loaded {len(mirror_traces)} exact same-model mirror BotC traces", flush=True)

    # 1. Full zero-leakage pure-dense baseline on Mirror 27 + Held-Out 20
    mirror_base_rows: List[Dict[str, Any]] = []
    base_rows_by_key: Dict[Tuple[str, str], Dict[str, Any]] = {}
    base_rows_by_game: Dict[str, List[Dict[str, Any]]] = {}
    for rid, tr in mirror_traces:
        rows = _eval_pure_dense_game((tr.get("channels") or {}).get("public") or [], tr.get("seats") or {}, enc_minilm)
        for r in rows:
            r["run_id"] = rid
            r["winner"] = str(tr.get("winner") or "")
            base_rows_by_key[(rid, r["speaker"])] = r
        base_rows_by_game[rid] = rows
        mirror_base_rows.extend(rows)

    # Multivariate logit on Mirror 27 controlling for all verbosity/MATTR/role-keyword covariates!
    y_m = np.array([r["is_evil"] for r in mirror_base_rows], dtype=int)
    X_m_orb = np.column_stack([
        [r["z_orbit_rate"] for r in mirror_base_rows],
        [r["frac_rounds_spoken"] for r in mirror_base_rows],
        [math.log1p(r["total_words"]) for r in mirror_base_rows],
        [r["words_per_turn"] for r in mirror_base_rows],
        [r["mattr_25"] for r in mirror_base_rows],
        [r["role_kw_per_100w"] for r in mirror_base_rows],
    ])
    logit_mirror_orbit = _logit_wald(y_m, X_m_orb, ["z_orbit_rate", "frac_rounds_spoken", "log_total_words", "words_per_turn", "mattr_25", "role_kw_per_100w"])

    X_m_ch = np.column_stack([
        [r["z_churn_index"] for r in mirror_base_rows],
        [r["frac_rounds_spoken"] for r in mirror_base_rows],
        [math.log1p(r["total_words"]) for r in mirror_base_rows],
        [r["words_per_turn"] for r in mirror_base_rows],
        [r["mattr_25"] for r in mirror_base_rows],
        [r["role_kw_per_100w"] for r in mirror_base_rows],
    ])
    logit_mirror_churn = _logit_wald(y_m, X_m_ch, ["z_churn_index", "frac_rounds_spoken", "log_total_words", "words_per_turn", "mattr_25", "role_kw_per_100w"])

    # Role-category breakdown on pure-dense Mirror 27
    role_breakdown = {}
    for rc in ("demon", "minion", "outsider_good", "townsfolk_good"):
        sub = [r for r in mirror_base_rows if r["role_cat"] == rc]
        role_breakdown[rc] = {
            "n": len(sub),
            "z_orbit_rate": round(float(np.mean([r["z_orbit_rate"] for r in sub])), 3),
            "z_breadth_ratio": round(float(np.mean([r["z_breadth_ratio"] for r in sub])), 3),
            "z_effective_rank": round(float(np.mean([r["z_effective_rank"] for r in sub])), 3),
            "z_churn_index": round(float(np.mean([r["z_churn_index"] for r in sub])), 3),
            "z_rim_index": round(float(np.mean([r["z_rim_index"] for r in sub])), 3),
        }
    tw = [r for r in mirror_base_rows if r["role_cat"] == "townsfolk_good"]
    role_vs_townsfolk = {}
    for rc in ("demon", "minion", "outsider_good"):
        sub = [r for r in mirror_base_rows if r["role_cat"] == rc]
        yt = [1] * len(sub) + [0] * len(tw)
        role_vs_townsfolk[rc] = {
            "orbit_auroc": _bootstrap_auc_ci(yt, [r["z_orbit_rate"] for r in sub] + [r["z_orbit_rate"] for r in tw]),
            "churn_auroc": _bootstrap_auc_ci(yt, [r["z_churn_index"] for r in sub] + [r["z_churn_index"] for r in tw]),
        }

    # Winner split on pure-dense Mirror 27
    winner_split = {
        w: _summarize_rows([r for r in mirror_base_rows if r["winner"] == w])
        for w in ("evil", "good")
    }

    # 2. All 8 Causal Timing & Confound Perturbations on 27 Exact Mirror Games (Pure-Dense, ZERO Leakage!)
    print("  [Controls] Running 8 timing, alive-only, square-only, role-masked & truncation perturbations on 27 mirror games...", flush=True)
    perturb_specs = {
        "full_mirror_pure_dense": {},
        "day_1_only": {"max_day": 1},
        "days_1_to_2": {"max_day": 2},
        "days_1_to_3": {"max_day": 3},
        "days_1_to_4": {"max_day": 4},
        "pre_first_evil_execution": {"pre_first_evil_exec": True},
        "alive_only_no_ghost_turns": {"alive_only": True},
        "square_phase_only_no_noms": {"square_only": True},
        "word_cap_30": {"word_cap": 30},
        "role_keywords_masked_49": {"mask_roles": True},
        "role_masked_and_w30": {"mask_roles": True, "word_cap": 30},
    }
    perturb_results: Dict[str, Any] = {}
    for pname, kw in perturb_specs.items():
        if pname == "full_mirror_pure_dense":
            perturb_results[pname] = _summarize_rows(mirror_base_rows)
            continue
        prows: List[Dict[str, Any]] = []
        for rid, tr in mirror_traces:
            rows = _eval_pure_dense_game(
                (tr.get("channels") or {}).get("public") or [],
                tr.get("seats") or {},
                enc_minilm,
                executions=tr.get("executions") or [],
                **kw,
            )
            for r in rows:
                r["run_id"] = rid
            prows.extend(rows)
        perturb_results[pname] = _summarize_rows(prows)
        m_orb = perturb_results[pname].get("metrics", {}).get("orbit_rate", {})
        m_ch = perturb_results[pname].get("metrics", {}).get("churn_index", {})
        print(
            f"    {pname:28s} | g={perturb_results[pname].get('n_games',0):2d} n={perturb_results[pname].get('n_seats',0):3d} | "
            f"orbit={m_orb.get('z_auroc',0):.3f} {m_orb.get('z_ci95')} (p={m_orb.get('mw_p',1):.5f}) | "
            f"churn={m_ch.get('z_auroc',0):.3f}",
            flush=True,
        )

    # 3. Mechanistic Bridge: Private CoT <-> Public & Whispers <-> Public on all 27 Mirror Games
    bridge_res = _compute_cot_whisper_bridge(mirror_traces, base_rows_by_key, enc_minilm)

    # 4. Town LLM Beliefs vs KLens Zero-Cost Pure-Dense Ranking
    town_vs_klens = _eval_town_vs_klens(mirror_traces, base_rows_by_game)

    # 5. 4-Backbone Pure-Dense Architecture Invariance on 12 Balanced Mirror Games (4 per model = ~130 seats)
    print("  [4-Backbone] Testing pure-dense orbit_rate / effective_rank invariance across MiniLM, BGE, E5, ModernBERT on 12 mirror games...", flush=True)
    by_mod_tr: Dict[str, List[Tuple[str, Dict[str, Any]]]] = {}
    for rid, tr in mirror_traces:
        seats = tr.get("seats") or {}
        mod = str(next(iter(seats.values())).get("model") or "unk") if seats else "unk"
        by_mod_tr.setdefault(mod, []).append((rid, tr))
    bal_12 = []
    for mod in sorted(by_mod_tr):
        bal_12.extend(by_mod_tr[mod][:4])

    bb_invariance: Dict[str, Any] = {}
    for bb in ("minilm", "bge-base", "e5-base", "gte-modernbert"):
        tb = time.perf_counter()
        enc_bb = enc_minilm if bb == "minilm" else OnnxDenseTextEncoder(backbone=bb, precision="int8")
        bb_rows: List[Dict[str, Any]] = []
        for rid, tr in bal_12:
            rows = _eval_pure_dense_game((tr.get("channels") or {}).get("public") or [], tr.get("seats") or {}, enc_bb)
            for r in rows:
                r["run_id"] = rid
            bb_rows.extend(rows)
        summ = _summarize_rows(bb_rows)
        summ["elapsed_sec"] = round(time.perf_counter() - tb, 1)
        bb_invariance[bb] = summ
        mo = summ["metrics"]["orbit_rate"]
        me = summ["metrics"]["effective_rank"]
        mb = summ["metrics"]["breadth_ratio"]
        print(
            f"    [4-Backbone] {bb:16s} ({summ['elapsed_sec']:5.1f}s): orbit={mo['z_auroc']:.3f} {mo['z_ci95']} | "
            f"breadth={mb['z_auroc']:.3f} | eff_rank={me['z_auroc']:.3f} | rim={summ['metrics']['rim_index']['z_auroc']:.3f}",
            flush=True,
        )

    payload = {
        "elapsed_sec": round(time.perf_counter() - t0, 1),
        "n_mirror_games": len(mirror_traces),
        "mirror_multivariate_logit_orbit": logit_mirror_orbit,
        "mirror_multivariate_logit_churn": logit_mirror_churn,
        "role_breakdown_mirror": role_breakdown,
        "role_vs_townsfolk_auroc": role_vs_townsfolk,
        "winner_split_mirror": winner_split,
        "timing_and_confound_perturbations": perturb_results,
        "cot_whisper_mechanistic_bridge": bridge_res,
        "town_vs_klens_mirror": town_vs_klens,
        "four_backbone_mirror_12games": bb_invariance,
    }
    out_p = OUT_ROOT / "pillar3_mirror_mechanisms.json"
    out_p.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print("\n=== PILLAR 3 KEY MECHANISTIC SUMMARY ===")
    print("Logit Orbit (Mirror n=294, all 6 covariates):", logit_mirror_orbit["terms"]["z_orbit_rate"])
    print("Logit Churn (Mirror n=294, all 6 covariates):", logit_mirror_churn["terms"]["z_churn_index"])
    print("Role vs Townsfolk AUROC:", json.dumps(role_vs_townsfolk))
    print("Town vs KLens:", json.dumps(town_vs_klens, indent=2))
    print("CoT/Whisper Bridge:", json.dumps(bridge_res, indent=2))
    print(f"\n[DONE] Saved {out_p} in {payload['elapsed_sec']}s", flush=True)


if __name__ == "__main__":
    main()
