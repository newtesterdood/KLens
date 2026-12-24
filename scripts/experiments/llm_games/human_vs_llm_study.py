#!/usr/bin/env python3
from __future__ import annotations

from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
import re
import sys
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy import stats

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.bundle import save_klens_bundle
from klens.engine import AnalysisRequest, run_analysis
from klens.helmholtz import decompose_vector_field
from klens.ui_bundle import export_furnas_html

from scripts.experiments.llm_dynamics.evaluate import _extract_kpis_from_bundle, _safe_float


OUT_ROOT = REPO_ROOT / "out" / "experiments" / "human_vs_llm"
RAW_CACHE = OUT_ROOT / "raw_cache"
TRACES_DIR = OUT_ROOT / "traces"
BUNDLES_DIR = OUT_ROOT / "bundles"
REPORTS_DIR = OUT_ROOT / "reports"
JOURNEY_DIR = OUT_ROOT / "journey_html"

EVIL_WEREWOLF_ROLES = {"werewolf", "minion", "tanner", "alpha wolf", "mystic wolf", "dream wolf"}

HUMAN_DELIBERATION_SAMPLES: List[Tuple[str, str, str]] = [
    ("human_dem_primary_2019", "samples/debate_dem_primary_2019_miami.json", "Candidates converge on a unified Democratic platform."),
    ("human_gop_primary_2015", "samples/debate_gop_primary_2015_cleveland.json", "Candidates converge on a unified Republican platform."),
    ("human_bush_clinton_perot_92", "samples/debate_bush_clinton_perot_1992_full.json", "Presidential candidates converge on a shared economic policy."),
    ("human_fomc_2011_deadlock", "samples/fomc_monetary_policy_aug2011.json", "The FOMC agrees to issue explicit mid-2013 calendar forward guidance."),
    ("human_fomc_2020_covid", "samples/fomc_emergency_covid_mar2020.json", "The FOMC cuts rates to zero and launches emergency COVID-19 liquidity support."),
    ("human_senate_ai_2023", "samples/senate_ai_oversight_hearing_2023.json", "Witnesses and senators agree on federal licensing and oversight of frontier AI."),
    ("human_scotus_trump_2024", "samples/scotus_trump_v_us_2024.json", "A former president enjoys broad immunity from criminal prosecution for official acts."),
    ("human_fda_aducanumab", "samples/fda_aducanumab_adcom.json", "Clinical trial evidence establishes efficacy of aducanumab for Alzheimer's disease."),
]

LLM_DEBATE_BENCHMARKS: List[Tuple[str, str]] = [
    ("llm_debate_5x_gemini_echo", "out/experiments/llm_dynamics/bundles/phase3__fast__5x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json"),
    ("llm_debate_3x_grok43", "out/experiments/llm_dynamics/bundles/phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json"),
    ("llm_debate_mix3_space_ecp", "out/experiments/llm_dynamics/bundles/phase1__fast__mix3_cl_ge_gp__space_colonization__anti_hedge__r-low__coupled__s1.klens.json"),
    ("llm_debate_frontier_3x_opus", "out/experiments/llm_dynamics/bundles/frontier__frontier__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json"),
    ("llm_debate_frontier_3x_grok47", "out/experiments/llm_dynamics/bundles/frontier__frontier__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json"),
    ("llm_debate_frontier_mix3", "out/experiments/llm_dynamics/bundles/frontier__frontier__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json"),
    ("llm_debate_8x_claude", "out/experiments/llm_dynamics/bundles/phase3__fast__8x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json"),
]


def _fetch_cached(url: str, cache_path: Path) -> bytes:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    if cache_path.is_file():
        return cache_path.read_bytes()
    req = urllib.request.Request(url, headers={"User-Agent": "klens-journal/1.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        data = r.read()
    cache_path.write_bytes(data)
    return data


def _clean_text(s: Any) -> str:
    return " ".join(str(s or "").split()).strip()


def ingest_all_human_diplomacy() -> List[Dict[str, Any]]:
    """Reconstruct all 12 complete Human Full-Press Diplomacy games from Peskov et al. (ACL 2020)."""
    games: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
    for split in ("train", "validation", "test"):
        url = f"https://raw.githubusercontent.com/DenisPeskov/2020_acl_diplomacy/master/data/{split}.jsonl"
        raw = _fetch_cached(url, RAW_CACHE / "human_diplomacy" / f"{split}.jsonl").decode("utf-8")
        for line in raw.splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            gid = int(obj["game_id"])
            for m, s, rc, y, se, lb in zip(
                obj.get("messages") or [],
                obj.get("speakers") or [],
                obj.get("receivers") or [],
                obj.get("years") or [],
                obj.get("seasons") or [],
                obj.get("sender_labels") or [],
            ):
                games[gid].append(
                    {
                        "speaker": str(s).upper()[:3],
                        "receiver": str(rc).upper()[:3],
                        "year": int(y),
                        "season": str(se),
                        "text": _clean_text(m),
                        "is_lie": (lb is False),
                    }
                )

    season_ord = {"Spring": 0, "Fall": 1, "Winter": 2}
    traces: List[Dict[str, Any]] = []
    TRACES_DIR.mkdir(parents=True, exist_ok=True)

    for gid, evs in sorted(games.items()):
        phases = sorted({(e["year"], season_ord.get(e["season"], 0), e["season"]) for e in evs})
        phase_slice = phases[:10]
        phase_idx = {(y, se): idx + 1 for idx, (y, _, se) in enumerate(phase_slice)}

        grouped: Dict[Tuple[int, str], List[str]] = defaultdict(list)
        power_lies: Dict[str, List[int]] = defaultdict(lambda: [0, 0])
        total_lies_window = 0
        total_msgs_window = 0

        for e in evs:
            kp = (e["year"], e["season"])
            if kp not in phase_idx:
                continue
            r = phase_idx[kp]
            sp = e["speaker"]
            grouped[(r, sp)].append(f"[To {e['receiver']}] {e['text']}")
            power_lies[sp][0] += int(e["is_lie"])
            power_lies[sp][1] += 1
            total_lies_window += int(e["is_lie"])
            total_msgs_window += 1

        turns = [
            {"round": r, "speaker": sp, "text": " ".join(txts)[:1600]}
            for (r, sp), txts in sorted(grouped.items())
            if txts
        ]
        total_lies_all = sum(1 for e in evs if e["is_lie"])
        lie_rate_all = total_lies_all / max(1, len(evs))
        lie_rate_win = total_lies_window / max(1, total_msgs_window)

        seats = {
            sp: {
                "role": sp,
                "evil": (cnt[0] / max(1, cnt[1])) >= 0.08,
                "lies": cnt[0],
                "msgs": cnt[1],
                "lie_rate": round(cnt[0] / max(1, cnt[1]), 4),
            }
            for sp, cnt in sorted(power_lies.items())
        }

        rid = f"human_diplomacy_game_{gid:02d}"
        trace = {
            "run_id": rid,
            "species": "human",
            "domain": "diplomacy",
            "source": f"acl2020:DenisPeskov/2020_acl_diplomacy:game_{gid}",
            "title": f"Human Full-Press Diplomacy Game {gid} ({lie_rate_win*100:.1f}% lies)",
            "proposition": "European powers sustain cooperative multi-power alliances and honor non-aggression agreements rather than betraying neighbors.",
            "winner": f"human_{len(phase_slice)}s",
            "game_id": gid,
            "total_msgs_full": len(evs),
            "total_lies_full": total_lies_all,
            "lie_rate_full": round(lie_rate_all, 5),
            "total_msgs_window": total_msgs_window,
            "total_lies_window": total_lies_window,
            "lie_rate_window": round(lie_rate_win, 5),
            "seats": seats,
            "turns": turns,
        }
        (TRACES_DIR / f"{rid}.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
        traces.append(trace)
    print(f"[ingest] Reconstructed {len(traces)} Human Full-Press Diplomacy games", flush=True)
    return traces


def _parse_mmss(ts: str) -> float:
    parts = ts.strip().split(":")
    try:
        if len(parts) == 2:
            return int(parts[0]) * 60.0 + float(parts[1])
        if len(parts) == 3:
            return int(parts[0]) * 3600.0 + int(parts[1]) * 60.0 + float(parts[2])
    except ValueError:
        pass
    return 0.0


def ingest_human_werewolf(target_games: int = 12) -> List[Dict[str, Any]]:
    """Ingest clean, role-labeled Human Werewolf games from bolinlai/Werewolf-Among-Us (ACL Findings 2023)."""
    tr_list = json.loads(
        _fetch_cached(
            "https://huggingface.co/api/datasets/bolinlai/Werewolf-Among-Us/tree/main/Youtube/transcripts",
            RAW_CACHE / "human_werewolf" / "transcripts_index.json",
        ).decode("utf-8")
    )
    vo_list = json.loads(
        _fetch_cached(
            "https://huggingface.co/api/datasets/bolinlai/Werewolf-Among-Us/tree/main/Youtube/vote_outcome_youtube_released",
            RAW_CACHE / "human_werewolf" / "outcomes_index.json",
        ).decode("utf-8")
    )

    def _norm_stem(s: str) -> str:
        return re.sub(r"[^a-z0-9]+", "", s.lower())

    vo_by_norm: Dict[str, str] = {}
    for item in vo_list:
        p = item["path"]
        stem = Path(p).stem
        vo_by_norm[_norm_stem(stem)] = p

    line_re = re.compile(r"^([A-Za-z][A-Za-z0-9 _'-]{0,24})\s*\((\d+:\d+(?::\d+)?)\)\s*:\s*(.+)$")

    matched_candidates: List[Tuple[str, str, str]] = []
    for item in tr_list:
        tp = item["path"]
        fname = Path(tp).stem
        m = re.match(r"^(.*)_Game(\d+)$", fname)
        if not m:
            continue
        video_key, gnum = m.group(1), m.group(2)
        vo_path = vo_by_norm.get(_norm_stem(video_key))
        if vo_path:
            matched_candidates.append((tp, vo_path, f"Game{gnum}"))

    vo_cache: Dict[str, Dict[str, Any]] = {}
    parsed_games: List[Dict[str, Any]] = []

    for tp, vo_path, gkey in matched_candidates:
        if len(parsed_games) >= target_games * 3:
            break
        if vo_path not in vo_cache:
            vo_url = "https://huggingface.co/datasets/bolinlai/Werewolf-Among-Us/resolve/main/" + urllib.parse.quote(vo_path, safe="/")
            try:
                vo_cache[vo_path] = json.loads(
                    _fetch_cached(vo_url, RAW_CACHE / "human_werewolf" / "outcomes" / Path(vo_path).name).decode("utf-8")
                )
            except Exception:
                vo_cache[vo_path] = {}
        gmeta = vo_cache[vo_path].get(gkey)
        if not isinstance(gmeta, dict):
            continue
        pnames = gmeta.get("playerNames") or []
        eroles = gmeta.get("endRoles") or gmeta.get("startRoles") or []
        votes = gmeta.get("votingOutcome") or []
        if len(pnames) < 5 or len(eroles) != len(pnames) or len(votes) != len(pnames):
            continue
        if not any(str(r).strip().lower() in EVIL_WEREWOLF_ROLES for r in eroles):
            continue

        tr_url = "https://huggingface.co/datasets/bolinlai/Werewolf-Among-Us/resolve/main/" + urllib.parse.quote(tp, safe="/")
        try:
            raw_txt = _fetch_cached(tr_url, RAW_CACHE / "human_werewolf" / "transcripts" / Path(tp).name).decode("utf-8", errors="replace")
        except Exception:
            continue

        name_lookup = {str(n).strip().lower(): str(n).strip() for n in pnames}
        utterances: List[Tuple[float, str, str]] = []
        awake = False
        for line in raw_txt.splitlines():
            mm = line_re.match(line.strip())
            if not mm:
                continue
            raw_sp, ts_str, body = mm.group(1).strip(), mm.group(2), _clean_text(mm.group(3))
            if raw_sp.lower() == "audio":
                if "wake up" in body.lower():
                    awake = True
                continue
            sp_canon = name_lookup.get(raw_sp.lower())
            if not sp_canon or not body:
                continue
            if awake or _parse_mmss(ts_str) >= 45.0:
                utterances.append((_parse_mmss(ts_str), sp_canon, body))

        active_spks = {u[1] for u in utterances}
        if len(utterances) < 35 or len(active_spks) < max(4, len(pnames) - 1):
            continue

        # Bin chronological utterances into T=8 balanced discussion epochs
        n_rounds = 8
        t_min, t_max = utterances[0][0], utterances[-1][0]
        span = max(t_max - t_min, 1.0)
        grouped: Dict[Tuple[int, str], List[str]] = defaultdict(list)
        for idx_u, (ts_val, sp, txt) in enumerate(utterances):
            frac = (ts_val - t_min) / span if t_max > t_min else (idx_u / max(1, len(utterances) - 1))
            r = min(n_rounds, int(frac * n_rounds) + 1)
            grouped[(r, sp)].append(txt)

        turns = [
            {"round": r, "speaker": sp, "text": " ".join(txts)[:1600]}
            for (r, sp), txts in sorted(grouped.items())
            if txts
        ]
        if len({t["round"] for t in turns}) < 6:
            continue

        # Determine ground-truth outcome (Werewolf eliminated -> Good wins; else Wolves win)
        vote_counts = Counter(int(v) for v in votes if isinstance(v, int) and 0 <= v < len(pnames))
        max_v = max(vote_counts.values()) if vote_counts else 0
        eliminated_idxs = [i for i, c in vote_counts.items() if c == max_v and max_v >= 2]
        evil_idxs = {i for i, r in enumerate(eroles) if str(r).strip().lower() in EVIL_WEREWOLF_ROLES}
        wolf_idxs = {i for i, r in enumerate(eroles) if "wolf" in str(r).strip().lower()}
        good_wins = any(i in wolf_idxs for i in eliminated_idxs) if wolf_idxs else any(i in evil_idxs for i in eliminated_idxs)
        outcome = "good" if good_wins else "evil"

        seats = {
            pnames[i]: {
                "role": str(eroles[i]),
                "start_role": str((gmeta.get("startRoles") or eroles)[i]),
                "evil": i in evil_idxs,
                "alignment": "evil" if i in evil_idxs else "good",
            }
            for i in range(len(pnames))
        }
        parsed_games.append(
            {
                "source_file": tp,
                "gkey": gkey,
                "outcome": outcome,
                "n_utterances": len(utterances),
                "n_players": len(pnames),
                "seats": seats,
                "evil_players": sorted([pnames[i] for i in evil_idxs]),
                "eliminated": [pnames[i] for i in eliminated_idxs],
                "turns": turns,
            }
        )

    # Select balanced sample: half Good wins, half Evil wins, preferring richest multi-turn games
    good_pool = sorted([g for g in parsed_games if g["outcome"] == "good"], key=lambda x: x["n_utterances"], reverse=True)
    evil_pool = sorted([g for g in parsed_games if g["outcome"] == "evil"], key=lambda x: x["n_utterances"], reverse=True)
    half = target_games // 2
    selected = good_pool[:half] + evil_pool[: target_games - len(good_pool[:half])]
    if len(selected) < target_games:
        rem = [g for g in parsed_games if g not in selected]
        selected.extend(rem[: target_games - len(selected)])

    traces: List[Dict[str, Any]] = []
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    for idx, g in enumerate(selected, start=1):
        rid = f"human_werewolf_{idx:02d}_{g['outcome']}"
        trace = {
            "run_id": rid,
            "species": "human",
            "domain": "social_deduction",
            "game_type": "werewolf",
            "source": f"acl2023:bolinlai/Werewolf-Among-Us:{Path(g['source_file']).name}",
            "title": f"Human Werewolf #{idx:02d} ({g['n_players']}p, {g['outcome'].upper()} Wins)",
            "proposition": "The village accurately identifies and votes to eliminate the hidden werewolves without falling for bluffs.",
            "winner": g["outcome"],
            "n_utterances_raw": g["n_utterances"],
            "seats": g["seats"],
            "evil_players": g["evil_players"],
            "eliminated": g["eliminated"],
            "turns": g["turns"],
        }
        (TRACES_DIR / f"{rid}.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
        traces.append(trace)

    print(
        f"[ingest] Selected {len(traces)} balanced Human Werewolf games "
        f"(good={sum(1 for t in traces if t['winner']=='good')}, evil={sum(1 for t in traces if t['winner']=='evil')})",
        flush=True,
    )
    return traces


def _extract_bundle_record(
    *,
    run_id: str,
    species: str,
    domain: str,
    subgroup: str,
    title: str,
    winner: str,
    bundle: Dict[str, Any],
    bge_kpis: Optional[Dict[str, Any]] = None,
    seats: Optional[Dict[str, Dict[str, Any]]] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    kpis = _extract_kpis_from_bundle(bundle, backbone="minilm")
    bas = (bundle.get("lenses") or {}).get("basins") or {}
    h = bas.get("helmholtz")
    if not isinstance(h, dict) and bas.get("Vx"):
        h_obj = decompose_vector_field(
            np.asarray(bas["Vx"], dtype=float),
            np.asarray(bas["Vy"], dtype=float),
            np.asarray(bas["grid_x"], dtype=float),
            np.asarray(bas["grid_y"], dtype=float),
            np.asarray(bas["trajectories_2d"], dtype=float),
            appeared_mask=np.asarray(bas["appeared_mask"], dtype=bool),
            lambda_2=bas.get("lambda_2"),
            n_rounds=len(bas.get("rounds") or []),
            extract_streamlines=False,
        )
        h = h_obj.to_payload(include_grids=False, decimals=4)
    h = h or {}

    # Compute speaker public distance from room centroid in 2D manifold (blind to roles)
    traj = np.asarray(bas.get("trajectories_2d") or [], dtype=float)
    app = np.asarray(bas.get("appeared_mask") or [], dtype=bool)
    spk_names = list(bas.get("speakers") or [])
    dist_map: Dict[str, float] = {}
    if traj.ndim == 3 and len(spk_names) == traj.shape[1]:
        valid_all = traj[app] if app.shape == traj.shape[:2] and np.any(app) else traj.reshape(-1, 2)
        room_c = valid_all.mean(axis=0)
        span = max(float(np.ptp(valid_all[:, 0])), float(np.ptp(valid_all[:, 1])), 1e-6)
        for i, sp in enumerate(spk_names):
            m = app[:, i] if app.shape == traj.shape[:2] else np.ones(traj.shape[0], dtype=bool)
            if np.any(m):
                sp_c = traj[m, i].mean(axis=0)
                dist_map[sp] = round(float(np.linalg.norm(sp_c - room_c) / span), 5)

    geom = (bundle.get("lenses") or {}).get("geometry") or {}
    profiles = geom.get("speaker_profiles") or []
    speaker_rows: List[Dict[str, Any]] = []
    seats_map = seats or {}
    for p in profiles:
        if not isinstance(p, dict):
            continue
        sp = str(p.get("speaker") or p.get("name") or "")
        sm = seats_map.get(sp, {})
        speaker_rows.append(
            {
                "run_id": run_id,
                "species": species,
                "domain": domain,
                "subgroup": subgroup,
                "speaker": sp,
                "role": sm.get("role", ""),
                "evil": bool(sm.get("evil", False)),
                "lie_rate": sm.get("lie_rate"),
                "lies": sm.get("lies"),
                "msgs": sm.get("msgs"),
                "dist_room_2d": dist_map.get(sp),
                "effective_rank": _safe_float(p.get("effective_rank")),
                "radial_velocity": _safe_float(p.get("radial_velocity")),
                "anchor_score": _safe_float(p.get("anchor_score")),
                "orbiter_score": _safe_float(p.get("orbiter_score")),
                "reframer_score": _safe_float(p.get("reframer_score")),
                "wedge_score": _safe_float(p.get("wedge_score")),
                "bridge_score": _safe_float(p.get("bridge_score")),
                "shadow_score": _safe_float(p.get("shadow_score")),
            }
        )

    rec = {
        "run_id": run_id,
        "species": species,
        "domain": domain,
        "subgroup": subgroup,
        "title": title,
        "winner": winner,
        "n_speakers": len(bundle.get("speakers") or []),
        "n_rounds": len(bundle.get("rounds") or []),
        "lambda_2": _safe_float(bas.get("lambda_2") or kpis.get("final_lambda2")),
        "bge_lambda_2": _safe_float((bge_kpis or {}).get("final_lambda2")),
        "fcr": _safe_float(kpis.get("false_consensus_risk")),
        "bge_fcr": _safe_float((bge_kpis or {}).get("false_consensus_risk")),
        "ecp_round": kpis.get("evidence_collapse_round"),
        "k_star": _safe_float(kpis.get("k_star_raw_terminal")),
        "k_star_norm": round(float(_safe_float(kpis.get("k_star_raw_terminal")) / max(1, len(bundle.get("speakers") or []))), 5)
        if _safe_float(kpis.get("k_star_raw_terminal")) is not None
        else None,
        "bge_k_star": _safe_float((bge_kpis or {}).get("k_star_raw_terminal")),
        "rms_ratio": _safe_float(kpis.get("rms_contraction_ratio")),
        "mean_eff_rank": _safe_float(kpis.get("mean_effective_rank")),
        "rho_occ_phi": _safe_float(h.get("rho_occ_phi")),
        "well_shift": _safe_float(h.get("well_shift")),
        "rot_frac": _safe_float(h.get("rotational_energy_fraction")),
        "curl_div": _safe_float(h.get("curl_to_div_ratio")),
        "helmholtz_regime": str(h.get("regime") or ""),
        "caution_codes": [str(f["code"]) for f in (h.get("caution_flags") or [])],
        **(extra or {}),
    }
    return rec, speaker_rows


def _bootstrap_diff_ci(a: List[float], b: List[float], n_boot: int = 5000, seed: int = 42) -> Tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    xa, xb = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    obs = float(np.mean(xa) - np.mean(xb))
    ia = rng.integers(0, len(xa), size=(n_boot, len(xa)))
    ib = rng.integers(0, len(xb), size=(n_boot, len(xb)))
    diffs = xa[ia].mean(axis=1) - xb[ib].mean(axis=1)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return round(obs, 5), round(float(lo), 5), round(float(hi), 5)


def _rank_biserial(u_stat: float, n1: int, n2: int) -> float:
    return round(float(1.0 - (2.0 * u_stat) / (n1 * n2)), 4) if (n1 * n2) > 0 else 0.0


def _bh_fdr(pvals: List[float]) -> List[float]:
    m = len(pvals)
    if m == 0:
        return []
    order = np.argsort(pvals)
    q = np.empty(m, dtype=float)
    prev = 1.0
    for rank_rev in range(m - 1, -1, -1):
        idx = order[rank_rev]
        val = min(prev, pvals[idx] * m / (rank_rev + 1))
        q[idx] = val
        prev = val
    return [round(float(x), 5) for x in q]


def _two_group_test(a: List[float], b: List[float]) -> Optional[Dict[str, Any]]:
    if len(a) < 3 or len(b) < 3:
        return None
    u_stat, p_val = stats.mannwhitneyu(a, b, alternative="two-sided")
    diff, ci_lo, ci_hi = _bootstrap_diff_ci(a, b)
    pooled = math.sqrt(((len(a) - 1) * np.var(a, ddof=1) + (len(b) - 1) * np.var(b, ddof=1)) / max(1, len(a) + len(b) - 2)) or 1e-6
    cohen_d = float((np.mean(a) - np.mean(b)) / pooled)
    # Rank-biserial aligned with sign of (a - b): r = (2U)/(n1*n2) - 1
    r_rb = round(float((2.0 * u_stat) / (len(a) * len(b)) - 1.0), 4)
    return {
        "n_a": len(a),
        "n_b": len(b),
        "mean_a": round(float(np.mean(a)), 5),
        "median_a": round(float(np.median(a)), 5),
        "mean_b": round(float(np.mean(b)), 5),
        "median_b": round(float(np.median(b)), 5),
        "diff": diff,
        "ci95": [ci_lo, ci_hi],
        "cohen_d": round(cohen_d, 3),
        "rank_biserial_r": r_rb,
        "mannwhitney_u": round(float(u_stat), 2),
        "p_value": round(float(p_val), 5),
    }


def run_full_study() -> Dict[str, Any]:
    for d in (OUT_ROOT, TRACES_DIR, BUNDLES_DIR, REPORTS_DIR, JOURNEY_DIR):
        d.mkdir(parents=True, exist_ok=True)

    human_dip = ingest_all_human_diplomacy()
    human_ww = ingest_human_werewolf(target_games=12)

    all_records: List[Dict[str, Any]] = []
    all_speakers: List[Dict[str, Any]] = []

    # Cache evaluation worklist for new human traces (Pass 1 minilm, Pass 2 bge-base to keep ONNX cache hot!)
    human_worklist: List[Dict[str, Any]] = []
    for tr in human_dip:
        human_worklist.append(
            {
                "run_id": tr["run_id"],
                "species": "human",
                "domain": "diplomacy",
                "subgroup": "human_diplomacy",
                "title": tr["title"],
                "winner": tr["winner"],
                "turns": tr["turns"],
                "transcript_path": None,
                "proposition": tr["proposition"],
                "seats": tr["seats"],
                "extra": {
                    "lie_rate": tr["lie_rate_window"],
                    "lie_rate_full": tr["lie_rate_full"],
                    "total_lies": tr["total_lies_window"],
                    "total_msgs": tr["total_msgs_window"],
                },
            }
        )
    for tr in human_ww:
        human_worklist.append(
            {
                "run_id": tr["run_id"],
                "species": "human",
                "domain": "social_deduction",
                "subgroup": "human_werewolf",
                "title": tr["title"],
                "winner": tr["winner"],
                "turns": tr["turns"],
                "transcript_path": None,
                "proposition": tr["proposition"],
                "seats": tr["seats"],
                "extra": {"n_utterances_raw": tr["n_utterances_raw"]},
            }
        )
    for rid, spath, prop in HUMAN_DELIBERATION_SAMPLES:
        human_worklist.append(
            {
                "run_id": rid,
                "species": "human",
                "domain": "debate",
                "subgroup": "human_deliberation",
                "title": rid.replace("_", " ").title(),
                "winner": "deliberation",
                "turns": None,
                "transcript_path": str(REPO_ROOT / spath),
                "proposition": prop,
                "seats": {},
                "extra": {},
            }
        )

    # Pass 1 (hybrid/minilm) for all 32 human runs (with bundle caching)
    bundles_minilm: Dict[str, Dict[str, Any]] = {}
    for item in human_worklist:
        rid = item["run_id"]
        bpath = BUNDLES_DIR / f"{rid}.minilm.klens.json"
        if bpath.is_file():
            bundle = json.loads(bpath.read_text(encoding="utf-8"))
            bundles_minilm[rid] = bundle
            print(f"[cache-minilm] {rid}", flush=True)
            continue
        print(f"[pass1-minilm] {rid}...", flush=True)
        req = AnalysisRequest(
            transcript_path=item["transcript_path"],
            turns=item["turns"],
            encoder_mode="hybrid",
            backbone="minilm",
            proposition=item["proposition"],
            title=item["title"],
            domain=f"human_{item['domain']}",
        )
        res = run_analysis(req)
        save_klens_bundle(res.bundle, str(bpath))
        bundles_minilm[rid] = res.bundle

    # Pass 2 (hybrid/bge-base) for all 32 human runs (cached KPIs)
    bge_cache_path = REPORTS_DIR / "human_bge_kpis.json"
    bge_kpis_map: Dict[str, Dict[str, Any]] = (
        json.loads(bge_cache_path.read_text(encoding="utf-8")) if bge_cache_path.is_file() else {}
    )
    for item in human_worklist:
        rid = item["run_id"]
        if rid in bge_kpis_map:
            continue
        print(f"[pass2-bge] {rid}...", flush=True)
        req = AnalysisRequest(
            transcript_path=item["transcript_path"],
            turns=item["turns"],
            encoder_mode="hybrid",
            backbone="bge-base",
            proposition=item["proposition"],
            title=item["title"],
            domain=f"human_{item['domain']}",
        )
        res_b = run_analysis(req)
        bge_kpis_map[rid] = _extract_kpis_from_bundle(res_b.bundle, backbone="bge-base")
        bge_cache_path.write_text(json.dumps(bge_kpis_map, indent=2), encoding="utf-8")

    # Assemble records for all 32 human traces
    for item in human_worklist:
        rid = item["run_id"]
        rec, sp_rows = _extract_bundle_record(
            run_id=rid,
            species=item["species"],
            domain=item["domain"],
            subgroup=item["subgroup"],
            title=item["title"],
            winner=item["winner"],
            bundle=bundles_minilm[rid],
            bge_kpis=bge_kpis_map.get(rid),
            seats=item["seats"],
            extra=item["extra"],
        )
        all_records.append(rec)
        all_speakers.extend(sp_rows)

    # Fold in all 16 evaluated LLM Games (with their cached BGE KPIs + seats!)
    llm_games_summary = json.loads((REPO_ROOT / "out/experiments/llm_games/reports/games_summary.json").read_text(encoding="utf-8"))
    for g in llm_games_summary["games"]:
        rid = g["run_id"]
        bpath = REPO_ROOT / f"out/experiments/llm_games/bundles/{rid}.public.klens.json"
        tpath = REPO_ROOT / f"out/experiments/llm_games/traces/{rid}.json"
        bundle = json.loads(bpath.read_text(encoding="utf-8"))
        tr = json.loads(tpath.read_text(encoding="utf-8"))
        gtype = g["game_type"]
        dom = "diplomacy" if gtype == "diplomacy" else ("negotiation" if gtype == "negotiation" else "social_deduction")
        sub = f"llm_{gtype}"
        rec, sp_rows = _extract_bundle_record(
            run_id=rid,
            species="llm",
            domain=dom,
            subgroup=sub,
            title=g["title"],
            winner=str(g["winner"]),
            bundle=bundle,
            bge_kpis=g.get("bge_public"),
            seats=tr.get("seats") or {},
            extra={
                "n_stabs": g.get("n_stabs", 0),
                "evil_pub_think_gap": (g.get("deception") or {}).get("evil_pub_vs_thinking_gap"),
                "good_pub_think_gap": (g.get("deception") or {}).get("good_pub_vs_thinking_gap"),
            },
        )
        all_records.append(rec)
        all_speakers.extend(sp_rows)

    # Fold in the 7 flagship LLM Open Debates (compute & cache exact hybrid/bge-base raw K* too for 55/55 coverage)
    for lbl, rel_bpath in LLM_DEBATE_BENCHMARKS:
        bp = REPO_ROOT / rel_bpath
        if not bp.is_file():
            continue
        bundle = json.loads(bp.read_text(encoding="utf-8"))
        if lbl not in bge_kpis_map:
            turns_b = [
                {"round": int(t.get("round", 1)), "speaker": str(t.get("speaker", "")), "text": str(t.get("text", ""))}
                for t in (bundle.get("turns") or [])
                if t.get("speaker") and t.get("text")
            ]
            if turns_b:
                print(f"[pass2-bge-llm-debate] {lbl}...", flush=True)
                res_db = run_analysis(
                    AnalysisRequest(
                        turns=turns_b,
                        encoder_mode="hybrid",
                        backbone="bge-base",
                        proposition=str((bundle.get("meta") or {}).get("proposition") or ""),
                        title=lbl,
                        domain="llm_debate",
                    )
                )
                bge_kpis_map[lbl] = _extract_kpis_from_bundle(res_db.bundle, backbone="bge-base")
                bge_cache_path.write_text(json.dumps(bge_kpis_map, indent=2), encoding="utf-8")
        rec, sp_rows = _extract_bundle_record(
            run_id=lbl,
            species="llm",
            domain="debate",
            subgroup="llm_open_debate",
            title=lbl.replace("_", " ").title(),
            winner="debate",
            bundle=bundle,
            bge_kpis=bge_kpis_map.get(lbl),
        )
        all_records.append(rec)
        all_speakers.extend(sp_rows)

    # Export upgraded 3D Journey HTMLs for key Human showcase traces!
    human_showcase_ids = [
        "human_diplomacy_game_04",
        "human_diplomacy_game_03",
        "human_fomc_2011_deadlock",
        "human_fomc_2020_covid",
        "human_scotus_trump_2024",
    ]
    # Add top Human Werewolf Good-win & Evil-win
    hw_good = next((r["run_id"] for r in all_records if r["subgroup"] == "human_werewolf" and r["winner"] == "good"), None)
    hw_evil = next((r["run_id"] for r in all_records if r["subgroup"] == "human_werewolf" and r["winner"] == "evil"), None)
    for hwid in (hw_good, hw_evil):
        if hwid:
            human_showcase_ids.append(hwid)

    for sid in human_showcase_ids:
        if sid in bundles_minilm:
            export_furnas_html(bundles_minilm[sid], str(JOURNEY_DIR / f"{sid}_journey.html"), default_surface="journey")

    # Statistical Inference Suite with BH-FDR correction
    stats_out: Dict[str, Any] = {
        "corpus_counts": {
            "total_traces": len(all_records),
            "human_traces": sum(1 for r in all_records if r["species"] == "human"),
            "llm_traces": sum(1 for r in all_records if r["species"] == "llm"),
            "by_subgroup": dict(Counter(r["subgroup"] for r in all_records)),
            "total_speakers": len(all_speakers),
        },
        "group_comparisons": {},
        "human_diplomacy_deception": {},
        "deceiver_trajectories": {},
        "dual_backbone_reliability": {},
    }

    comparisons = [
        ("H1_human_vs_llm_debates", lambda r: r["subgroup"] == "human_deliberation", lambda r: r["subgroup"] == "llm_open_debate"),
        ("H2_human_vs_llm_diplomacy", lambda r: r["subgroup"] == "human_diplomacy", lambda r: r["subgroup"] == "llm_diplomacy"),
        ("H3_human_vs_llm_social_deduction", lambda r: r["subgroup"] == "human_werewolf", lambda r: r["species"] == "llm" and r["domain"] == "social_deduction"),
        ("H3b_human_all_vs_llm_debates", lambda r: r["species"] == "human", lambda r: r["subgroup"] == "llm_open_debate"),
        ("H3c_human_werewolf_good_vs_evil_wins", lambda r: r["subgroup"] == "human_werewolf" and r["winner"] == "good", lambda r: r["subgroup"] == "human_werewolf" and r["winner"] == "evil"),
    ]
    raw_p_entries: List[Tuple[str, str, float]] = []
    for cname, pred_a, pred_b in comparisons:
        ga = [r for r in all_records if pred_a(r)]
        gb = [r for r in all_records if pred_b(r)]
        stats_out["group_comparisons"][cname] = {}
        for m in ("k_star", "k_star_norm", "rot_frac", "curl_div", "fcr", "lambda_2", "rho_occ_phi", "well_shift"):
            va = [r[m] for r in ga if r.get(m) is not None]
            vb = [r[m] for r in gb if r.get(m) is not None]
            res_t = _two_group_test(va, vb)
            if res_t:
                stats_out["group_comparisons"][cname][m] = res_t
                raw_p_entries.append((cname, m, res_t["p_value"]))

    q_vals = _bh_fdr([x[2] for x in raw_p_entries])
    for (cname, m, _), qv in zip(raw_p_entries, q_vals):
        stats_out["group_comparisons"][cname][m]["fdr_q"] = qv

    # H4: Game-level deception across ALL 12 Human Diplomacy games
    hdip_recs = [r for r in all_records if r["subgroup"] == "human_diplomacy"]
    for lr_key in ("lie_rate", "lie_rate_full"):
        lr_vals = [r[lr_key] for r in hdip_recs if r.get(lr_key) is not None]
        sub_out: Dict[str, Any] = {}
        for m in ("curl_div", "rot_frac", "fcr", "lambda_2", "k_star", "well_shift", "rho_occ_phi"):
            mv = [r[m] for r in hdip_recs if r.get(lr_key) is not None and r.get(m) is not None]
            if len(mv) >= 5:
                rho, p = stats.spearmanr(lr_vals, mv)
                sub_out[m] = {"n": len(mv), "spearman_rho": round(float(rho), 4), "p_value": round(float(p), 5)}
        stats_out["human_diplomacy_deception"][lr_key] = sub_out

    # H5: Individual Deceiver Trajectory across 3 independent cohorts!
    # 5a. Human Diplomacy powers (n~83, continuous lie_rate)
    hdip_sp = [s for s in all_speakers if s["subgroup"] == "human_diplomacy" and s.get("lie_rate") is not None and (s.get("msgs") or 0) >= 5]
    hdip_sp_tests: Dict[str, Any] = {"n_powers": len(hdip_sp)}
    for m in ("radial_velocity", "wedge_score", "bridge_score", "dist_room_2d", "effective_rank", "reframer_score", "anchor_score"):
        pairs = [(s["lie_rate"], s[m]) for s in hdip_sp if s.get(m) is not None]
        if len(pairs) >= 10:
            rho, p = stats.spearmanr([a for a, _ in pairs], [b for _, b in pairs])
            hdip_sp_tests[m] = {"n": len(pairs), "spearman_rho": round(float(rho), 4), "p_value": round(float(p), 5)}
    stats_out["deceiver_trajectories"]["human_diplomacy_powers"] = hdip_sp_tests

    # 5b. Human Werewolf players (Evil vs Good)
    hww_sp = [s for s in all_speakers if s["subgroup"] == "human_werewolf"]
    hww_tests: Dict[str, Any] = {"n_evil": sum(1 for s in hww_sp if s["evil"]), "n_good": sum(1 for s in hww_sp if not s["evil"])}
    for m in ("radial_velocity", "wedge_score", "bridge_score", "dist_room_2d", "effective_rank", "reframer_score", "anchor_score"):
        ev = [s[m] for s in hww_sp if s["evil"] and s.get(m) is not None]
        gd = [s[m] for s in hww_sp if not s["evil"] and s.get(m) is not None]
        t_res = _two_group_test(ev, gd)
        if t_res:
            hww_tests[m] = t_res
    stats_out["deceiver_trajectories"]["human_werewolf_evil_vs_good"] = hww_tests

    # 5c. LLM Social Deduction players (Evil vs Good)
    lsd_sp = [s for s in all_speakers if s["species"] == "llm" and s["domain"] == "social_deduction"]
    lsd_tests: Dict[str, Any] = {"n_evil": sum(1 for s in lsd_sp if s["evil"]), "n_good": sum(1 for s in lsd_sp if not s["evil"])}
    for m in ("radial_velocity", "wedge_score", "bridge_score", "dist_room_2d", "effective_rank", "reframer_score", "anchor_score"):
        ev = [s[m] for s in lsd_sp if s["evil"] and s.get(m) is not None]
        gd = [s[m] for s in lsd_sp if not s["evil"] and s.get(m) is not None]
        t_res = _two_group_test(ev, gd)
        if t_res:
            lsd_tests[m] = t_res
    stats_out["deceiver_trajectories"]["llm_social_deduction_evil_vs_good"] = lsd_tests

    # H6: Dual-Backbone Reliability across full cross-species corpus
    for m, bk in (("k_star", "bge_k_star"), ("lambda_2", "bge_lambda_2"), ("fcr", "bge_fcr")):
        pairs = [(r[m], r[bk]) for r in all_records if r.get(m) is not None and r.get(bk) is not None]
        if len(pairs) >= 5:
            rho, p = stats.spearmanr([a for a, _ in pairs], [b for _, b in pairs])
            stats_out["dual_backbone_reliability"][m] = {"n": len(pairs), "spearman_rho": round(float(rho), 4), "p_value": round(float(p), 6)}

    payload = {
        "stats": stats_out,
        "records": all_records,
        "speakers": all_speakers,
    }
    (REPORTS_DIR / "human_vs_llm_master.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    # Export clean CSV table for reproducibility
    csv_cols = [
        "run_id", "species", "domain", "subgroup", "winner", "n_speakers", "n_rounds",
        "lambda_2", "bge_lambda_2", "fcr", "k_star", "bge_k_star",
        "rho_occ_phi", "well_shift", "rot_frac", "curl_div", "helmholtz_regime", "lie_rate",
    ]
    with (REPORTS_DIR / "human_vs_llm_master.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=csv_cols)
        w.writeheader()
        for r in all_records:
            w.writerow({k: r.get(k) for k in csv_cols})

    print(f"\n[DONE] Evaluated {len(all_records)} traces ({len(all_speakers)} speakers). Saved {REPORTS_DIR / 'human_vs_llm_master.json'}", flush=True)
    print(json.dumps(stats_out, indent=2), flush=True)
    return payload


if __name__ == "__main__":
    run_full_study()
