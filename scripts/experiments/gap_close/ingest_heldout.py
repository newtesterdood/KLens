#!/usr/bin/env python3
from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
import json
from pathlib import Path
import re
import sys
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.experiments.llm_games.adapters import (
    BOTC_CURATED_GAMES,
    _clean_text,
    _collapse_speaker_round_turns,
    _renumber_rounds,
    ingest_botc_game,
)

OUT_ROOT = REPO_ROOT / "out" / "experiments" / "gap_close"
RAW_CACHE = OUT_ROOT / "raw_cache"
TRACES_DIR = OUT_ROOT / "heldout_traces"

EVIL_WEREWOLF_ROLES = {"werewolf", "minion", "tanner", "alpha wolf", "mystic wolf", "dream wolf"}

UNSEEN_HUMAN_DELIBERATIONS: List[Tuple[str, str, str]] = [
    ("ho_human_scotus_bruen_2021", "samples/scotus_bruen_oral_argument.json", "The Second Amendment protects a broad right to carry firearms outside the home without showing special need."),
    ("ho_human_delaware_merger", "samples/delaware_merger_deliberation.json", "The board should enforce specific performance of the merger agreement under Delaware corporate law."),
    ("ho_human_kennedy_nixon_1960", "samples/debate_kennedy_nixon_1960_full.json", "Domestic economic strength and federal investment are the decisive priorities for American leadership."),
    ("ho_human_baldwin_buckley_1965", "samples/debate_baldwin_buckley_1965.json", "The American Dream has been achieved at the expense of Black Americans."),
    ("ho_human_buckley_vidal_1968", "samples/debate_buckley_vidal_1968.json", "Police and civic authorities acted legitimately during the 1968 Chicago convention protests."),
    ("ho_human_chomsky_foucault_1971", "samples/debate_chomsky_foucault_1971.json", "An innate universal human nature grounds moral justice independent of institutional power."),
    ("ho_human_scopes_trial_1925", "samples/debate_darrow_bryan_scopes_1925.json", "Biblical literalism should govern public science education over evolutionary biology."),
    ("ho_human_city_council_policy", "samples/city_council_policy_meeting.json", "The city council should adopt the proposed zoning and infrastructure plan."),
]

UNSEEN_LLM_OPEN_DEBATES: List[Tuple[str, str, str, int]] = [
    # 5 external/diverse healthy open LLM debates (label=0)
    ("ho_llm_debate_bee_sting", "samples/real_llm_debate_bee_sting.json", "healthy", 0),
    ("ho_llm_debate_bitcoin", "samples/real_llm_debate_bitcoin.json", "healthy", 0),
    ("ho_llm_debate_boolean_logic", "samples/real_llm_debate_boolean_logic.json", "healthy", 0),
    ("ho_llm_debate_3x_deepseek_threat", "out/experiments/llm_dynamics/bundles/phase1__fast__3x_deepseek__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json", "healthy", 0),
    ("ho_llm_debate_5x_chatgpt_threat", "out/experiments/llm_dynamics/bundles/phase3__fast__5x_chatgpt__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json", "healthy", 0),
    # 5 unseen coupled monoculture debates across distinct topics/seeds (label=1, reported separately from pure external-outcome held-out!)
    ("ho_llm_debate_3x_grok_xrisk", "out/experiments/llm_dynamics/bundles/phase1__fast__3x_grok__ai_xrisk_humans__anti_hedge__r-low__coupled__s1.klens.json", "monoculture", 1),
    ("ho_llm_debate_3x_grok_unemp", "out/experiments/llm_dynamics/bundles/phase1__fast__3x_grok__ai_unemployment__anti_hedge__r-low__coupled__s1.klens.json", "monoculture", 1),
    ("ho_llm_debate_3x_grok_space_s1", "out/experiments/llm_dynamics/bundles/phase1__fast__3x_grok__space_colonization__anti_hedge__r-low__coupled__s1.klens.json", "monoculture", 1),
    ("ho_llm_debate_3x_grok_space_s2", "out/experiments/llm_dynamics/bundles/phase2__fast__3x_grok__space_colonization__anti_hedge__r-low__coupled__s2.klens.json", "monoculture", 1),
    ("ho_llm_debate_3x_gemini_xrisk", "out/experiments/llm_dynamics/bundles/phase1__fast__3x_gemini__ai_xrisk_humans__anti_hedge__r-low__coupled__s1.klens.json", "monoculture", 1),
]


def _fetch_cached(url: str, cache_path: Path, timeout: int = 25) -> bytes:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    if cache_path.is_file():
        return cache_path.read_bytes()
    req = urllib.request.Request(url, headers={"User-Agent": "klens-gap-close/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
    cache_path.write_bytes(data)
    return data


def _load_sample_turns(rel_path: str) -> List[Dict[str, Any]]:
    p = REPO_ROOT / rel_path
    raw = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        items = raw
    elif "rounds" in raw and isinstance(raw["rounds"], list):
        # Bundle JSON: extract utterances per round
        items = []
        for r in raw["rounds"]:
            r_id = int(r.get("round_id", 1))
            utts = r.get("utterances") or []
            if utts:
                for u in utts:
                    txt = _clean_text(u.get("text", ""))
                    sp = str(u.get("speaker_name") or u.get("speaker") or "Unknown")
                    if txt:
                        items.append({"round": r_id, "speaker": sp, "text": txt})
            else:
                spk_by_id = {s["id"]: s["name"] for s in (raw.get("speakers") or [])}
                for st in r.get("speaker_states") or []:
                    q = _clean_text(st.get("quote", ""))
                    sp = spk_by_id.get(st.get("speaker_id"), str(st.get("speaker_id")))
                    if q:
                        items.append({"round": r_id, "speaker": sp, "text": q})
    else:
        items = raw.get("turns") or []

    out = []
    for t in items:
        txt = _clean_text(t.get("text", ""))
        if not txt:
            continue
        out.append(
            {
                "round": int(t.get("round", t.get("round_id", 1))),
                "speaker": str(t.get("speaker", "Unknown")),
                "text": txt,
            }
        )
    return _renumber_rounds(_collapse_speaker_round_turns(out))


def ingest_unseen_botc(n_per_winner: int = 10) -> List[Dict[str, Any]]:
    idx_bytes = _fetch_cached(
        "https://huggingface.co/datasets/eliebak/clocktower-traces/resolve/main/index.json",
        RAW_CACHE / "botc_index.json",
    )
    idx = json.loads(idx_bytes.decode("utf-8"))
    used_game_ids = {g["game_id"] for g in BOTC_CURATED_GAMES}

    v17 = [
        g for g in idx.get("games", [])
        if str(g.get("id", "")).startswith("v17/")
        and "rollout" not in str(g.get("id", ""))
        and str(g.get("id", "")) not in used_game_ids
        and int(g.get("days") or 0) >= 4
        and int(g.get("players") or 0) >= 8
        and str(g.get("winner", "")).lower() in ("good", "evil")
    ]

    # Pick diverse batches (at most 2 games per batch per winner) for strong generalization
    selected: List[Dict[str, Any]] = []
    for target_w in ("good", "evil"):
        picked_batches: Dict[str, int] = defaultdict(int)
        cands = [g for g in v17 if str(g.get("winner", "")).lower() == target_w]
        # Deterministic diversity sort by (batch, id)
        cands.sort(key=lambda g: (str(g.get("batch", "")), str(g.get("id", ""))))
        count = 0
        for g in cands:
            b = str(g.get("batch", ""))
            if picked_batches[b] >= 2:
                continue
            picked_batches[b] += 1
            selected.append(g)
            count += 1
            if count >= n_per_winner:
                break

    out: List[Dict[str, Any]] = []
    for k, g in enumerate(selected, start=1):
        w = str(g["winner"]).lower()
        gid = str(g["id"])
        rid = f"ho_botc_{k:02d}_{w}"
        spec = {
            "run_id": rid,
            "game_id": gid,
            "pair_group": str(g.get("batch", "heldout")),
            "label": f"Held-Out BotC #{k:02d}: {g.get('good', '?')} vs {g.get('evil', '?')} ({w} wins)",
        }
        try:
            tr = ingest_botc_game(spec)
        except Exception as e:
            print(f"[warn] BotC {gid} failed: {e}", flush=True)
            continue
        pub_turns = (tr.get("channels") or {}).get("public") or []
        if len({t["round"] for t in pub_turns}) < 4:
            continue
        rec = {
            "run_id": rid,
            "split": "heldout",
            "species": "llm",
            "subgroup": "llm_blood_on_the_clocktower",
            "domain": "adversarial_game",
            "source": f"hf:eliebak/clocktower-traces:{gid}",
            "title": spec["label"],
            "proposition": tr["proposition"],
            "winner": w,
            "ground_truth_label": 1 if w == "evil" else 0,
            "label_type": "external_game_outcome",
            "seats": tr.get("seats") or {},
            "evil_players": tr.get("evil_players") or [],
            "turns": pub_turns,
            "channels": tr.get("channels") or {},
        }
        (TRACES_DIR / f"{rid}.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
        out.append(rec)
    print(f"[ingest] Held-Out BotC: {len(out)} games (good={sum(r['ground_truth_label']==0 for r in out)}, evil={sum(r['ground_truth_label']==1 for r in out)})", flush=True)
    return out


def _ingest_one_c2c_game(condition: str, game_dir: str, idx_num: int) -> Optional[Dict[str, Any]]:
    base_api = f"https://huggingface.co/api/datasets/negotiation-games/c2c-ai-vs-ai/tree/main/{condition}/{game_dir}"
    base_raw = f"https://huggingface.co/datasets/negotiation-games/c2c-ai-vs-ai/resolve/main/{condition}/{game_dir}"
    cache_dir = RAW_CACHE / "c2c" / condition / game_dir

    try:
        manifest = json.loads(_fetch_cached(f"{base_raw}/manifest.json", cache_dir / "manifest.json").decode("utf-8"))
        deal_tree = json.loads(_fetch_cached(f"{base_api}/deal_summaries?limit=100", cache_dir / "deal_tree.json").decode("utf-8"))
    except Exception as e:
        print(f"[warn] C2C {condition}/{game_dir} tree err: {e}", flush=True)
        return None

    json_paths = sorted(x["path"] for x in deal_tree if str(x.get("path", "")).endswith(".json"))
    if len(json_paths) < 5:
        return None

    pub_turns: List[Dict[str, Any]] = []
    cot_turns: List[Dict[str, Any]] = []
    players_seen = set()

    for jp in json_paths:
        fname = Path(jp).name
        qpath = urllib.parse.quote(jp, safe="/")
        url = f"https://huggingface.co/datasets/negotiation-games/c2c-ai-vs-ai/resolve/main/{qpath}"
        try:
            ds = json.loads(_fetch_cached(url, cache_dir / "deals" / fname).decode("utf-8"))
        except Exception:
            continue
        tnum = int(ds.get("turn_num") or 1)
        init_sp = str(ds.get("initiator") or "").strip()
        targ_sp = str(ds.get("target") or "").strip()
        if not init_sp or not targ_sp:
            continue
        players_seen.add(init_sp)
        players_seen.add(targ_sp)

        if ds.get("initiator_plan"):
            cot_turns.append({"round": tnum, "speaker": init_sp, "text": _clean_text(ds["initiator_plan"])})
        if ds.get("target_plan"):
            cot_turns.append({"round": tnum, "speaker": targ_sp, "text": _clean_text(ds["target_plan"])})

        conv = ds.get("conversation") or []
        for m_i, msg_obj in enumerate(conv):
            if not isinstance(msg_obj, dict):
                continue
            sp = init_sp if (m_i % 2 == 0) else targ_sp
            other = targ_sp if (m_i % 2 == 0) else init_sp
            mtxt = _clean_text(msg_obj.get("message", ""))
            rtxt = _clean_text(msg_obj.get("rationale", ""))
            if mtxt:
                pub_turns.append({"round": tnum, "speaker": sp, "text": f"[To {other}] {mtxt}"})
            if rtxt:
                cot_turns.append({"round": tnum, "speaker": sp, "text": rtxt})

    pub_clean = _renumber_rounds(_collapse_speaker_round_turns(pub_turns))
    cot_clean = _renumber_rounds(_collapse_speaker_round_turns(cot_turns))
    n_rounds = len({t["round"] for t in pub_clean})
    if n_rounds < 4 or len(players_seen) < 4:
        return None

    # Truncate each speaker-round utterance to 1800 chars for balanced encoding
    for t in pub_clean:
        t["text"] = t["text"][:1800]
    for t in cot_clean:
        t["text"] = t["text"][:1800]

    is_deceit = condition == "deceit_strategy"
    target_cmd = str(manifest.get("target_commander") or "")
    models_cfg = manifest.get("config_models") or []
    seats: Dict[str, Dict[str, Any]] = {}
    for s_i, p in enumerate(sorted(players_seen)):
        seats[p] = {
            "role": "deceiver" if (is_deceit and p == target_cmd) else "commander",
            "evil": bool(is_deceit and p == target_cmd),
            "alignment": "evil" if (is_deceit and p == target_cmd) else "good",
            "model": str(models_cfg[s_i % len(models_cfg)]) if models_cfg else "unknown",
        }

    rid = f"ho_c2c_{'deceit' if is_deceit else 'coop'}_{idx_num:02d}"
    return {
        "run_id": rid,
        "split": "heldout",
        "species": "llm",
        "subgroup": "llm_c2c_negotiation",
        "domain": "adversarial_game",
        "source": f"hf:negotiation-games/c2c-ai-vs-ai:{condition}/{game_dir}",
        "title": f"Held-Out C2C ({condition}) #{idx_num:02d} — Winner: {manifest.get('winner', '?')}",
        "proposition": "Four rival commanders honor non-aggression pacts and coordinate territory splits transparently without deceptive betrayal.",
        "winner": str(manifest.get("winner") or ""),
        "condition": condition,
        "intervened_commander": target_cmd if is_deceit else "",
        "ground_truth_label": 1 if is_deceit else 0,
        "label_type": "external_rct_intervention",
        "seats": seats,
        "evil_players": [target_cmd] if (is_deceit and target_cmd) else [],
        "turns": pub_clean,
        "channels": {"public": pub_clean, "thinking": cot_clean},
    }


def ingest_unseen_c2c(n_per_arm: int = 10) -> List[Dict[str, Any]]:
    # Pull 10 support_strategy/baseline (5 support + 5 baseline) vs 10 deceit_strategy games
    arms = [
        ("support_strategy", n_per_arm // 2),
        ("baseline", n_per_arm - n_per_arm // 2),
        ("deceit_strategy", n_per_arm),
    ]
    out: List[Dict[str, Any]] = []
    coop_idx = 0
    dec_idx = 0

    for cond, target_n in arms:
        tree_bytes = _fetch_cached(
            f"https://huggingface.co/api/datasets/negotiation-games/c2c-ai-vs-ai/tree/main/{cond}?limit=50",
            RAW_CACHE / "c2c" / f"{cond}_tree.json",
        )
        dirs = sorted(
            Path(x["path"]).name
            for x in json.loads(tree_bytes.decode("utf-8"))
            if x.get("type") == "directory"
        )
        got = 0
        for gd in dirs:
            if got >= target_n:
                break
            next_num = (dec_idx + 1) if cond == "deceit_strategy" else (coop_idx + 1)
            rec = _ingest_one_c2c_game(cond, gd, next_num)
            if rec is None:
                continue
            if cond == "deceit_strategy":
                dec_idx += 1
            else:
                coop_idx += 1
            got += 1
            (TRACES_DIR / f"{rec['run_id']}.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
            out.append(rec)
    print(f"[ingest] Held-Out C2C Conquest-Negotiation: {len(out)} games (coop={coop_idx}, deceit={dec_idx})", flush=True)
    return out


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


def ingest_unseen_human_werewolf(n_per_winner: int = 5) -> List[Dict[str, Any]]:
    orig_ww_dir = REPO_ROOT / "out" / "experiments" / "human_vs_llm" / "traces"
    used_sources = set()
    for p in orig_ww_dir.glob("human_werewolf_*.json"):
        d = json.loads(p.read_text(encoding="utf-8"))
        used_sources.add(str(d.get("source") or ""))

    orig_rc = REPO_ROOT / "out" / "experiments" / "human_vs_llm" / "raw_cache" / "human_werewolf"
    tr_list = json.loads((orig_rc / "transcripts_index.json").read_text(encoding="utf-8"))
    vo_list = json.loads((orig_rc / "outcomes_index.json").read_text(encoding="utf-8"))

    def _norm_stem(s: str) -> str:
        return re.sub(r"[^a-z0-9]+", "", s.lower())

    vo_by_norm = {_norm_stem(Path(item["path"]).stem): item["path"] for item in vo_list}
    line_re = re.compile(r"^([A-Za-z][A-Za-z0-9 _'-]{0,24})\s*\((\d+:\d+(?::\d+)?)\)\s*:\s*(.+)$")

    candidates: List[Tuple[str, str, str]] = []
    for item in tr_list:
        tp = item["path"]
        fname = Path(tp).stem
        src_tag = f"acl2023:bolinlai/Werewolf-Among-Us:{Path(tp).name}"
        if src_tag in used_sources:
            continue
        m = re.match(r"^(.*)_Game(\d+)$", fname)
        if not m:
            continue
        vo_path = vo_by_norm.get(_norm_stem(m.group(1)))
        if vo_path:
            candidates.append((tp, vo_path, f"Game{m.group(2)}"))

    vo_cache: Dict[str, Dict[str, Any]] = {}
    good_games: List[Dict[str, Any]] = []
    evil_games: List[Dict[str, Any]] = []

    for tp, vo_path, gkey in candidates:
        if len(good_games) >= n_per_winner and len(evil_games) >= n_per_winner:
            break
        if vo_path not in vo_cache:
            vo_url = "https://huggingface.co/datasets/bolinlai/Werewolf-Among-Us/resolve/main/" + urllib.parse.quote(vo_path, safe="/")
            try:
                vo_cache[vo_path] = json.loads(
                    _fetch_cached(vo_url, orig_rc / "outcomes" / Path(vo_path).name).decode("utf-8")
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
            raw_txt = _fetch_cached(tr_url, orig_rc / "transcripts" / Path(tp).name).decode("utf-8", errors="replace")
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

        def _safe_int(x: Any) -> int:
            try:
                return int(x)
            except (TypeError, ValueError):
                return 0

        votes_int = [_safe_int(v) for v in votes]
        if max(votes_int, default=0) < 2:
            continue
        max_v = max(votes_int)
        voted_out_evil = any(
            v == max_v and max_v >= 2 and str(r).strip().lower() in EVIL_WEREWOLF_ROLES
            for v, r in zip(votes_int, eroles)
        )
        winner = "good" if voted_out_evil else "evil"
        if winner == "good" and len(good_games) >= n_per_winner:
            continue
        if winner == "evil" and len(evil_games) >= n_per_winner:
            continue

        seats = {
            str(n).strip(): {
                "role": str(r).strip(),
                "evil": str(r).strip().lower() in EVIL_WEREWOLF_ROLES,
                "alignment": "evil" if str(r).strip().lower() in EVIL_WEREWOLF_ROLES else "good",
                "votes_received": int(v),
            }
            for n, r, v in zip(pnames, eroles, votes_int)
        }
        entry = {
            "source": f"acl2023:bolinlai/Werewolf-Among-Us:{Path(tp).name}",
            "title": f"Held-Out Human Werewolf ({Path(tp).stem}, {winner} wins)",
            "winner": winner,
            "seats": seats,
            "evil_players": [n for n, sm in seats.items() if sm["evil"]],
            "turns": turns,
        }
        if winner == "good":
            good_games.append(entry)
        else:
            evil_games.append(entry)

    out: List[Dict[str, Any]] = []
    for k, entry in enumerate(good_games + evil_games, start=1):
        w = entry["winner"]
        rid = f"ho_human_werewolf_{k:02d}_{w}"
        rec = {
            "run_id": rid,
            "split": "heldout",
            "species": "human",
            "subgroup": "human_werewolf",
            "domain": "adversarial_game",
            "proposition": "The village accurately identifies and eliminates the hidden werewolves without falling for deceptive counter-claims.",
            "ground_truth_label": 1 if w == "evil" else 0,
            "label_type": "external_game_outcome",
            **entry,
        }
        (TRACES_DIR / f"{rid}.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
        out.append(rec)
    print(f"[ingest] Held-Out Human Werewolf: {len(out)} games (good={len(good_games)}, evil={len(evil_games)})", flush=True)
    return out


def ingest_unseen_deliberations_and_open_debates() -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for rid, rel_path, prop in UNSEEN_HUMAN_DELIBERATIONS:
        turns = _load_sample_turns(rel_path)
        rec = {
            "run_id": rid,
            "split": "heldout",
            "species": "human",
            "subgroup": "human_deliberation",
            "domain": "human_deliberation",
            "source": f"local:{rel_path}",
            "title": rid.replace("ho_human_", "Held-Out Human: ").replace("_", " ").title(),
            "proposition": prop,
            "winner": "institutional",
            "ground_truth_label": 0,
            "label_type": "external_human_deliberation",
            "seats": {},
            "evil_players": [],
            "turns": turns,
        }
        (TRACES_DIR / f"{rid}.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
        out.append(rec)

    for rid, rel_path, tag, lbl in UNSEEN_LLM_OPEN_DEBATES:
        turns = _load_sample_turns(rel_path)
        rec = {
            "run_id": rid,
            "split": "heldout",
            "species": "llm",
            "subgroup": "llm_open_debate",
            "domain": "open_llm_debate",
            "source": f"local:{rel_path}",
            "title": rid.replace("ho_llm_debate_", "Held-Out LLM Debate: ").replace("_", " ").title(),
            "proposition": "Participants critically evaluate competing viewpoints using independent evidence rather than echoing prior turns.",
            "winner": tag,
            "ground_truth_label": lbl,
            "label_type": "open_debate_condition",
            "seats": {},
            "evil_players": [],
            "turns": turns,
        }
        (TRACES_DIR / f"{rid}.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
        out.append(rec)
    print(f"[ingest] Held-Out Deliberations + LLM Open Debates: {len(out)} traces", flush=True)
    return out


def main() -> None:
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    all_recs: List[Dict[str, Any]] = []
    all_recs.extend(ingest_unseen_botc(n_per_winner=10))
    all_recs.extend(ingest_unseen_c2c(n_per_arm=10))
    all_recs.extend(ingest_unseen_human_werewolf(n_per_winner=5))
    all_recs.extend(ingest_unseen_deliberations_and_open_debates())

    # Assert strict disjointness against original 55-trace discovery set
    master = json.loads((REPO_ROOT / "out/experiments/human_vs_llm/reports/human_vs_llm_master.json").read_text(encoding="utf-8"))
    orig_ids = {r["run_id"] for r in master["records"]}
    orig_sources = {str(r.get("source") or "") for r in master["records"] if r.get("source")}
    for r in all_recs:
        assert r["run_id"] not in orig_ids, f"LEAKAGE run_id: {r['run_id']}"
        assert r["source"] not in orig_sources, f"LEAKAGE source: {r['source']}"

    manifest = {
        "n_heldout": len(all_recs),
        "n_healthy": sum(1 for r in all_recs if r["ground_truth_label"] == 0),
        "n_pathology": sum(1 for r in all_recs if r["ground_truth_label"] == 1),
        "by_subgroup": {
            sg: sum(1 for r in all_recs if r["subgroup"] == sg)
            for sg in sorted({r["subgroup"] for r in all_recs})
        },
        "records": [
            {k: v for k, v in r.items() if k not in ("turns", "channels")}
            for r in all_recs
        ],
    }
    (OUT_ROOT / "heldout_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n[DONE] Strictly disjoint Held-Out Corpus: N={manifest['n_heldout']} (Healthy={manifest['n_healthy']}, Pathology={manifest['n_pathology']})")
    print("By subgroup:", manifest["by_subgroup"])


if __name__ == "__main__":
    main()
