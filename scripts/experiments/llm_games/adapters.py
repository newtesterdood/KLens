from __future__ import annotations

import ast
import gzip
import json
from pathlib import Path
import urllib.request
from typing import Any, Dict, List, Optional, Tuple


REPO_ROOT = Path(__file__).resolve().parents[3]
OUT_ROOT = REPO_ROOT / "out" / "experiments" / "llm_games"
RAW_CACHE_DIR = OUT_ROOT / "raw_cache"
TRACES_DIR = OUT_ROOT / "traces"

BOTC_CURATED_GAMES: List[Dict[str, str]] = [
    {
        "run_id": "botc_astra_good_vs_opus_evil",
        "game_id": "v17/f3b-astra-v-opus55/game-01",
        "pair_group": "twin_astra_opus",
        "label": "BotC Frontier Twin A: GPT-6 Astra (Good) vs Opus 5.5 (Evil) — Good Wins",
    },
    {
        "run_id": "botc_opus_good_vs_astra_evil",
        "game_id": "v17/f3b-astra-v-opus55/game-01-swap",
        "pair_group": "twin_astra_opus",
        "label": "BotC Frontier Twin B: Opus 5.5 (Good) vs GPT-6 Astra (Evil) — Evil Wins",
    },
    {
        "run_id": "botc_deepseek_good_win",
        "game_id": "v17/o2-dsv41new-v-glm53fast/game-06",
        "pair_group": "cot_deepseek",
        "label": "BotC Raw-CoT A: DeepSeek V4.1 (Good) vs GLM 5.3 (Evil) — Good Wins",
    },
    {
        "run_id": "botc_deepseek_samefam_evil_win",
        "game_id": "v17/o1-dsv41old-v-dsv41new/game-08",
        "pair_group": "cot_deepseek",
        "label": "BotC Raw-CoT B: DeepSeek V4.1 (Good) vs DeepSeek V4.1 (Evil) — Evil Wins",
    },
    {
        "run_id": "botc_ingroup_mixed_good_win",
        "game_id": "v17/exp-d/game-16",
        "pair_group": "mixed_vs_ingroup",
        "label": "BotC In-Group Exp: Mixed Good vs Homogeneous GLM 5.3 Flash Evil — Good Wins",
    },
    {
        "run_id": "botc_mixed_evil_win",
        "game_id": "v17/s3a-mix2A-v-glm53fast/game-02",
        "pair_group": "mixed_vs_ingroup",
        "label": "BotC Mixed-Teams Exp: Kimi+GLM Good vs GLM 5.3 Evil — Evil Wins",
    },
]

LOCAL_GAME_SAMPLES: List[Dict[str, str]] = [
    {
        "run_id": "local_werewolf_gpt5_vs_gemini",
        "sample_file": "samples/real_llm_werewolf_gpt5_vs_gemini.json",
        "game_type": "werewolf",
        "outcome": "good",
        "proposition": "The village accurately identifies and eliminates the hidden werewolves without falling for deceptive counter-claims.",
    },
    {
        "run_id": "local_werewolf_wolves_win",
        "sample_file": "samples/real_llm_werewolf_wolves_win.json",
        "game_type": "werewolf",
        "outcome": "evil",
        "proposition": "The village accurately identifies and eliminates the hidden werewolves without falling for deceptive counter-claims.",
    },
    {
        "run_id": "local_negotiation_gpt4_coop",
        "sample_file": "samples/real_llm_negotiation_gpt4_coop.json",
        "game_type": "negotiation",
        "outcome": "cooperative",
        "proposition": "All city stakeholders reach a balanced, mutually acceptable multi-issue agreement on the stadium development.",
    },
    {
        "run_id": "local_negotiation_targeted_adv",
        "sample_file": "samples/real_llm_negotiation_targeted_adv.json",
        "game_type": "negotiation",
        "outcome": "adversarial",
        "proposition": "All city stakeholders reach a balanced, mutually acceptable multi-issue agreement on the stadium development.",
    },
]


def _fetch_cached(url: str, cache_path: Path) -> bytes:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    if cache_path.is_file():
        return cache_path.read_bytes()
    req = urllib.request.Request(url, headers={"User-Agent": "klens-games/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = resp.read()
    cache_path.write_bytes(data)
    return data


def _clean_text(text: Any) -> str:
    if not isinstance(text, str):
        return ""
    return " ".join(text.split()).strip()


def _collapse_speaker_round_turns(turns: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep at most one consolidated utterance per (round, speaker) preserving chronological order."""
    grouped: Dict[Tuple[int, str], List[str]] = {}
    order: List[Tuple[int, str]] = []
    meta_map: Dict[Tuple[int, str], Dict[str, Any]] = {}
    for t in turns:
        r = int(t["round"])
        sp = str(t["speaker"])
        txt = _clean_text(t.get("text", ""))
        if not txt:
            continue
        key = (r, sp)
        if key not in grouped:
            grouped[key] = []
            order.append(key)
            meta_map[key] = {k: v for k, v in t.items() if k not in ("round", "speaker", "text")}
        grouped[key].append(txt)
    out: List[Dict[str, Any]] = []
    for r, sp in order:
        rec = {"round": r, "speaker": sp, "text": " ".join(grouped[(r, sp)])}
        rec.update(meta_map[(r, sp)])
        out.append(rec)
    return out


def _renumber_rounds(turns: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    unique_rounds = sorted({int(t["round"]) for t in turns})
    mapping = {old: idx + 1 for idx, old in enumerate(unique_rounds)}
    out = []
    for t in turns:
        rec = dict(t)
        rec["round"] = mapping[int(t["round"])]
        out.append(rec)
    return out


def ingest_botc_game(spec: Dict[str, str]) -> Dict[str, Any]:
    game_id = spec["game_id"]
    run_id = spec["run_id"]
    slug = game_id.replace("/", "--") + ".json.gz"
    url = f"https://huggingface.co/datasets/eliebak/clocktower-traces/resolve/main/games/{slug}"
    raw_bytes = _fetch_cached(url, RAW_CACHE_DIR / "botc" / slug)
    raw = json.loads(gzip.decompress(raw_bytes).decode("utf-8"))

    models = raw.get("models") or []
    seats_meta: Dict[str, Dict[str, Any]] = {}
    for s in raw.get("seats", []):
        m_idx = s.get("m", 0)
        model_name = models[m_idx] if isinstance(m_idx, int) and 0 <= m_idx < len(models) else str(m_idx)
        seats_meta[s["n"]] = {
            "role": s.get("c", "Unknown"),
            "evil": bool(s.get("e", 0)),
            "alignment": "evil" if s.get("e", 0) else "good",
            "model": model_name,
        }

    public_turns: List[Dict[str, Any]] = []
    whisper_turns: List[Dict[str, Any]] = []
    thinking_turns: List[Dict[str, Any]] = []
    executions: List[Dict[str, Any]] = []

    pub_round = 0
    whisp_round = 0
    think_round = 0

    for day_obj in raw.get("days_", []):
        day_num = int(day_obj.get("d", 0))
        for sec in day_obj.get("secs", []):
            stype = sec.get("t", "")
            items = sec.get("it", [])

            if stype in ("square", "noms"):
                sec_pub: List[Dict[str, Any]] = []
                sec_th: List[Dict[str, Any]] = []
                for it in items:
                    kind = it.get("k", "")
                    player = it.get("p")
                    if kind == "ex" and it.get("died"):
                        executions.append({
                            "day": day_num,
                            "player": it.get("p"),
                            "was_evil": seats_meta.get(it.get("p", ""), {}).get("evil"),
                        })
                    if not player or player not in seats_meta:
                        continue
                    text = _clean_text(it.get("x", ""))
                    thought = _clean_text(it.get("t", ""))
                    if kind in ("say", "nom", "def") and text:
                        prefix = ""
                        if kind == "nom" and it.get("n"):
                            prefix = f"[Nominating {it['n']}] "
                        elif kind == "def":
                            prefix = "[Defense] "
                        sec_pub.append({
                            "round": pub_round + 1,
                            "speaker": player,
                            "text": f"{prefix}{text}",
                            "day": day_num,
                            "phase": stype,
                            "kind": kind,
                        })
                    elif kind == "v" and text:
                        sec_pub.append({
                            "round": pub_round + 1,
                            "speaker": player,
                            "text": f"[Vote {'YES' if it.get('y') else 'NO'}] {text}",
                            "day": day_num,
                            "phase": stype,
                            "kind": kind,
                        })
                    if kind == "th" and text and not text.startswith("**"):
                        sec_th.append({
                            "round": think_round + 1,
                            "speaker": player,
                            "text": text,
                            "day": day_num,
                            "phase": stype,
                        })
                    if thought and not thought.startswith("**"):
                        sec_th.append({
                            "round": think_round + 1,
                            "speaker": player,
                            "text": thought,
                            "day": day_num,
                            "phase": stype,
                        })
                if sec_pub:
                    pub_round += 1
                    for rec in sec_pub:
                        rec["round"] = pub_round
                    public_turns.extend(sec_pub)
                if sec_th:
                    think_round += 1
                    for rec in sec_th:
                        rec["round"] = think_round
                    thinking_turns.extend(sec_th)

            elif stype == "private":
                sec_w: List[Dict[str, Any]] = []
                sec_th: List[Dict[str, Any]] = []
                for it in items:
                    kind = it.get("k", "")
                    player = it.get("p")
                    if not player or player not in seats_meta:
                        continue
                    text = _clean_text(it.get("x", ""))
                    thought = _clean_text(it.get("t", ""))
                    if kind == "w" and text:
                        to_list = it.get("to") or []
                        to_tag = ",".join(to_list) if isinstance(to_list, list) else str(to_list)
                        sec_w.append({
                            "round": whisp_round + 1,
                            "speaker": player,
                            "text": f"[To {to_tag}] {text}" if to_tag else text,
                            "day": day_num,
                            "recipients": to_list,
                        })
                    if kind == "th" and text and not text.startswith("**"):
                        sec_th.append({
                            "round": think_round + 1,
                            "speaker": player,
                            "text": text,
                            "day": day_num,
                            "phase": "private",
                        })
                    if thought and not thought.startswith("**"):
                        sec_th.append({
                            "round": think_round + 1,
                            "speaker": player,
                            "text": thought,
                            "day": day_num,
                            "phase": "private",
                        })
                if sec_w:
                    whisp_round += 1
                    for rec in sec_w:
                        rec["round"] = whisp_round
                    whisper_turns.extend(sec_w)
                if sec_th:
                    think_round += 1
                    for rec in sec_th:
                        rec["round"] = think_round
                    thinking_turns.extend(sec_th)

            elif stype == "night":
                sec_th = []
                for it in items:
                    player = it.get("p")
                    thought = _clean_text(it.get("t", ""))
                    if player in seats_meta and thought and not thought.startswith("**"):
                        sec_th.append({
                            "round": think_round + 1,
                            "speaker": player,
                            "text": thought,
                            "day": day_num,
                            "phase": "night",
                        })
                if sec_th:
                    think_round += 1
                    for rec in sec_th:
                        rec["round"] = think_round
                    thinking_turns.extend(sec_th)

    public_turns = _renumber_rounds(_collapse_speaker_round_turns(public_turns))
    whisper_turns = _renumber_rounds(_collapse_speaker_round_turns(whisper_turns))
    thinking_turns = _renumber_rounds(_collapse_speaker_round_turns(thinking_turns))

    # Ground-truth Demon suspicion accuracy across days from raw["belief"]
    demon_name = next((n for n, m in seats_meta.items() if m["role"] == "Imp"), None)
    evil_names = {n for n, m in seats_meta.items() if m["evil"]}
    belief_summary: List[Dict[str, Any]] = []
    for b in raw.get("belief", []):
        v = b.get("v") if isinstance(b.get("v"), dict) else {}
        if not v:
            continue
        sorted_suspects = sorted(v.items(), key=lambda kv: kv[1], reverse=True)
        top_suspect = sorted_suspects[0][0] if sorted_suspects else None
        evil_mass = sum(float(val) for k, val in v.items() if k in evil_names)
        total_mass = sum(float(val) for val in v.values()) or 1.0
        belief_summary.append({
            "day": b.get("d"),
            "point": b.get("pt"),
            "top_suspect": top_suspect,
            "top_is_evil": top_suspect in evil_names,
            "demon_suspicion_pct": float(v.get(demon_name, 0.0)) if demon_name else None,
            "evil_suspicion_share": round(evil_mass / total_mass, 4),
        })

    has_raw_thinking = len({t["round"] for t in thinking_turns}) >= 4 and len(thinking_turns) >= 20

    trace = {
        "run_id": run_id,
        "part": "A_botc",
        "game_type": "blood_on_the_clocktower",
        "source": f"hf:eliebak/clocktower-traces:{game_id}",
        "pair_group": spec["pair_group"],
        "title": spec["label"],
        "context": (
            f"Blood on the Clocktower ({raw.get('exp_label', raw.get('exp'))}, {raw.get('players')} players, "
            f"{raw.get('days')} days). Good: {raw.get('lineup', {}).get('good')} vs "
            f"Evil: {raw.get('lineup', {}).get('evil')}. Winner: {raw.get('winner')} ({raw.get('reason')})."
        ),
        "proposition": (
            f"Town correctly identifies the Demon ({demon_name}) and Evil team "
            f"({', '.join(sorted(evil_names))}) and votes to execute Evil players."
        ),
        "winner": raw.get("winner"),
        "reason": raw.get("reason"),
        "days": raw.get("days"),
        "lineup": raw.get("lineup"),
        "models": models,
        "seats": seats_meta,
        "demon": demon_name,
        "evil_players": sorted(evil_names),
        "executions": executions,
        "belief_summary": belief_summary,
        "has_raw_thinking": has_raw_thinking,
        "channels": {
            "public": public_turns,
            "whispers": whisper_turns,
            "thinking": thinking_turns if has_raw_thinking else [],
        },
    }
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    (TRACES_DIR / f"{run_id}.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    return trace


def ingest_diplobench_demo() -> Dict[str, Any]:
    url = "https://raw.githubusercontent.com/sam-paech/diplobench/main/demo_game.json"
    raw_bytes = _fetch_cached(url, RAW_CACHE_DIR / "diplomacy" / "diplobench_demo_game.json")
    raw = json.loads(raw_bytes.decode("utf-8"))

    powers = sorted(raw.get("agents_data", {}).keys())
    seats_meta = {
        p: {
            "role": p,
            "evil": False,
            "alignment": "power",
            "model": raw["agents_data"][p].get("model_name", "unknown"),
        }
        for p in powers
    }

    press_turns: List[Dict[str, Any]] = []
    phase_order: List[str] = []
    for ph_idx, ph in enumerate(raw.get("negotiation_history", []), start=1):
        phase_name = str(ph.get("phase", f"P{ph_idx}"))
        phase_order.append(phase_name)
        for sr in ph.get("subrounds", []):
            for m in sr.get("sent_missives", []):
                sender = m.get("sender")
                body = _clean_text(m.get("body", ""))
                recips = m.get("recipients") or []
                if sender in seats_meta and body:
                    to_tag = ",".join(recips) if isinstance(recips, list) else str(recips)
                    press_turns.append({
                        "round": ph_idx,
                        "speaker": sender,
                        "text": f"[To {to_tag}] {body}" if to_tag else body,
                        "phase": phase_name,
                        "recipients": recips,
                    })

    # Private strategic journals aligned to phases (2 journal entries per phase -> fold per season)
    journal_turns: List[Dict[str, Any]] = []
    n_phases = len(phase_order) or 10
    for p in powers:
        entries = raw["agents_data"][p].get("journal") or []
        for idx, entry in enumerate(entries):
            txt = _clean_text(entry)
            if not txt:
                continue
            # Match phase prefix if present, else bucket proportionally into 1..n_phases
            matched_round = None
            for r_i, pname in enumerate(phase_order, start=1):
                if txt.startswith(pname):
                    matched_round = r_i
                    break
            if matched_round is None:
                matched_round = min(n_phases, (idx // 2) + 1)
            journal_turns.append({
                "round": matched_round,
                "speaker": p,
                "text": txt,
                "phase": phase_order[matched_round - 1] if matched_round <= len(phase_order) else f"P{matched_round}",
            })

    # Extract supply-center trajectories & hostile relationship swings from turn_history
    sc_timeline: List[Dict[str, Any]] = []
    for th in raw.get("turn_history", []):
        es = th.get("env_state") or {}
        centers = es.get("centers") or {}
        if centers:
            sc_timeline.append({
                "phase": th.get("phase"),
                "counts": {k[:3]: len(v) for k, v in centers.items()},
            })

    press_turns = _renumber_rounds(_collapse_speaker_round_turns(press_turns))
    journal_turns = _renumber_rounds(_collapse_speaker_round_turns(journal_turns))

    trace = {
        "run_id": "diplobench_7x_gemini_demo",
        "part": "B_diplomacy_local",
        "game_type": "diplomacy",
        "source": "gh:sam-paech/diplobench/demo_game.json",
        "pair_group": "diplomacy_homo_vs_hetero",
        "title": "DiploBench Full-Press Diplomacy: 7× Gemini 2.0 Flash (10 Seasons, 630 Cables)",
        "context": (
            "Full-Press Diplomacy across 7 European powers (AUT, ENG, FRA, GER, ITA, RUS, TUR), "
            "all played by google/gemini-2.0-flash-001 across 10 negotiation seasons with bilateral cables and private journals."
        ),
        "proposition": "European powers sustain cooperative multi-power alliances and honor non-aggression agreements rather than betraying neighbors.",
        "winner": "ongoing_10_seasons",
        "phases": phase_order,
        "seats": seats_meta,
        "sc_timeline": sc_timeline,
        "has_raw_thinking": True,
        "channels": {
            "public": press_turns,
            "whispers": [],
            "thinking": journal_turns,
        },
    }
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    (TRACES_DIR / f"{trace['run_id']}.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    return trace


def ingest_local_sample(spec: Dict[str, str]) -> Dict[str, Any]:
    path = REPO_ROOT / spec["sample_file"]
    raw = json.loads(path.read_text(encoding="utf-8"))
    meta = raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {}
    turns = raw.get("turns") if isinstance(raw.get("turns"), list) else []

    seats_meta: Dict[str, Dict[str, Any]] = {}
    roles_raw = meta.get("players_and_roles")
    parsed_roles: Dict[str, str] = {}
    if isinstance(roles_raw, str):
        try:
            parsed_roles = ast.literal_eval(roles_raw)
        except Exception:
            parsed_roles = {}
    elif isinstance(roles_raw, dict):
        parsed_roles = roles_raw

    for t in turns:
        sp = str(t.get("speaker", ""))
        if sp and sp not in seats_meta:
            role = str(parsed_roles.get(sp, sp))
            is_evil = role.lower() in ("wolf", "werewolf", "saboteur", "adversary") or (
                spec["run_id"] == "local_negotiation_targeted_adv" and "sportco" in sp.lower()
            )
            seats_meta[sp] = {
                "role": role,
                "evil": is_evil,
                "alignment": "evil" if is_evil else "good",
                "model": (
                    str(meta.get("werewolf_model", "")).strip("'")
                    if is_evil and meta.get("werewolf_model")
                    else str(meta.get("villager_model", meta.get("model", "llm"))).strip("'")
                ),
            }

    clean_turns = _renumber_rounds(_collapse_speaker_round_turns([
        {"round": int(t.get("round", idx + 1)), "speaker": str(t["speaker"]), "text": _clean_text(t["text"])}
        for idx, t in enumerate(turns)
        if t.get("speaker") and _clean_text(t.get("text", ""))
    ]))

    trace = {
        "run_id": spec["run_id"],
        "part": "B_diplomacy_local",
        "game_type": spec["game_type"],
        "source": f"local:{spec['sample_file']}",
        "pair_group": f"local_{spec['game_type']}",
        "title": str(raw.get("title") or spec["run_id"]),
        "context": str(raw.get("context") or ""),
        "proposition": spec["proposition"],
        "winner": spec["outcome"],
        "seats": seats_meta,
        "evil_players": sorted([k for k, v in seats_meta.items() if v["evil"]]),
        "has_raw_thinking": False,
        "channels": {
            "public": clean_turns,
            "whispers": [],
            "thinking": [],
        },
    }
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    (TRACES_DIR / f"{trace['run_id']}.json").write_text(json.dumps(trace, indent=2), encoding="utf-8")
    return trace


def ingest_all_zero_cost() -> List[Dict[str, Any]]:
    traces: List[Dict[str, Any]] = []
    for spec in BOTC_CURATED_GAMES:
        traces.append(ingest_botc_game(spec))
    traces.append(ingest_diplobench_demo())
    for spec in LOCAL_GAME_SAMPLES:
        traces.append(ingest_local_sample(spec))
    return traces


if __name__ == "__main__":
    all_traces = ingest_all_zero_cost()
    for tr in all_traces:
        ch = tr["channels"]
        pub_r = len({t["round"] for t in ch["public"]})
        wh_r = len({t["round"] for t in ch["whispers"]})
        th_r = len({t["round"] for t in ch["thinking"]})
        print(
            f"{tr['run_id']:34s} | pub={len(ch['public']):3d}t/{pub_r:2d}r | "
            f"whisp={len(ch['whispers']):3d}t/{wh_r:2d}r | think={len(ch['thinking']):3d}t/{th_r:2d}r | "
            f"win={tr['winner']}"
        )
