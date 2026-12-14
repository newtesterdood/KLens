#!/usr/bin/env python3
"""End-to-end real-app replication benchmark suite for all 5 applied research pillars of KLens.

Every benchmark ingests raw public text transcripts through KLens's real production pipeline:
  - LiveTranscriptStreamProcessor.ingest_turn() / process_round_event()
  - load_calibration_traces_from_dir()
  - AlertMonitor & CSVLogExporter(include_conformal=True)
  - klens.cli.main(["run", ...]) CLI parity verification

No synthetic arrays, no mocked transcripts, no bypassing the application stack.
All downloaded public corpora are cached under research/replication_data/ (gitignored).
"""

from __future__ import annotations

import ast
import collections
import contextlib
import csv
import io
import json
import math
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")

import random
import re
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

from klens.cli import main as klens_cli_main
from klens.encoders import TfidfTextEncoder
from klens.models import AlertConfig, ConformalConfig, HierarchicalConfig
from klens.spectral import (
    _compute_centered_delta,
    _trajectory_nonconformity_score,
    compute_conformal_quantile,
)
from klens.stream import LiveTranscriptStreamProcessor, load_calibration_traces_from_dir

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "research" / "replication_data"
RESULTS_PATH = CACHE_DIR / "replication_results.json"
USER_AGENT = "KLens-RealApp-Replication/1.0"

SEED = 42


def fetch_bytes(url: str, timeout: int = 45) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_text(url: str, timeout: int = 45) -> str:
    return fetch_bytes(url, timeout=timeout).decode("utf-8", errors="replace")


def fetch_json(url: str, timeout: int = 45) -> Any:
    return json.loads(fetch_text(url, timeout=timeout))


def safe_auroc(y_true: Sequence[int], y_score: Sequence[float]) -> Optional[float]:
    arr_y = np.asarray(y_true, dtype=int)
    arr_s = np.asarray(y_score, dtype=float)
    valid = np.isfinite(arr_s)
    arr_y = arr_y[valid]
    arr_s = arr_s[valid]
    if arr_y.size < 2 or len(set(arr_y.tolist())) < 2:
        return None
    return round(float(roc_auc_score(arr_y, arr_s)), 4)


def safe_spearman(x: Sequence[float], y: Sequence[float]) -> Tuple[Optional[float], Optional[float]]:
    ax = np.asarray(x, dtype=float)
    ay = np.asarray(y, dtype=float)
    valid = np.isfinite(ax) & np.isfinite(ay)
    ax, ay = ax[valid], ay[valid]
    if ax.size < 3 or np.std(ax) <= 1e-12 or np.std(ay) <= 1e-12:
        return None, None
    res = spearmanr(ax, ay)
    rho = float(res.statistic)
    pval = float(res.pvalue)
    if not math.isfinite(rho):
        return None, None
    return round(rho, 4), round(pval, 6)


def prf1(y_true: Sequence[int], y_pred: Sequence[int]) -> Dict[str, Any]:
    yt = [int(v) for v in y_true]
    yp = [int(v) for v in y_pred]
    tp = sum(1 for a, b in zip(yt, yp) if a == 1 and b == 1)
    fp = sum(1 for a, b in zip(yt, yp) if a == 0 and b == 1)
    fn = sum(1 for a, b in zip(yt, yp) if a == 1 and b == 0)
    tn = sum(1 for a, b in zip(yt, yp) if a == 0 and b == 0)
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "predicted_positive_rate": round((tp + fp) / max(1, len(yt)), 4),
    }


def compute_naive_persistence_walk_forward(
    Z: np.ndarray,
    active_mask: Optional[np.ndarray] = None,
) -> Optional[float]:
    """Exact 1-step naive persistence baseline (Delta_pred = Delta_{t-1}) on identical (Z, active_mask)."""
    T, N, d = Z.shape
    if T < 3 or N < 2 or d == 0:
        return None
    errors: List[float] = []
    for t in range(2, T):
        mask_wt = active_mask[: t + 1] if active_mask is not None else None
        Delta_true, _ = _compute_centered_delta(Z[: t + 1], active_mask=mask_wt)
        target_vec = Delta_true[-1]
        target_norm = float(np.linalg.norm(target_vec))
        if target_norm <= 1e-12:
            continue
        mask_sub = active_mask[:t] if active_mask is not None else None
        Delta_sub, _ = _compute_centered_delta(Z[:t], active_mask=mask_sub)
        pred_vec = Delta_sub[-1]
        errors.append(float(np.linalg.norm(pred_vec - target_vec) / target_norm))
    if not errors:
        return None
    return round(float(np.mean(errors)), 4)


def run_klens_processor(
    turns: Sequence[Dict[str, Any]],
    max_features: int = 30,
    calibration_traces: Optional[Sequence[np.ndarray]] = None,
    conformal_config: Optional[ConformalConfig] = None,
    alert_config: Optional[AlertConfig] = None,
    include_conformal_csv: bool = False,
    csv_log_path: Optional[str] = None,
    process_every_round: bool = True,
) -> Tuple[LiveTranscriptStreamProcessor, List[Any], List[Any]]:
    """Run raw transcript turns strictly through LiveTranscriptStreamProcessor."""
    tmp_ctx = None
    if csv_log_path is None:
        tmp_dir = CACHE_DIR / "_tmp_csv"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        csv_log_path = str(tmp_dir / f"tmp_{os.getpid()}.csv")

    encoder = TfidfTextEncoder(max_features=max_features)
    processor = LiveTranscriptStreamProcessor(
        csv_log_path=csv_log_path,
        max_features=max_features,
        alert_config=alert_config or AlertConfig(t_cert_limit=50),
        hierarchical_config=HierarchicalConfig(enabled=False, seed=SEED),
        conformal_config=conformal_config or ConformalConfig(enabled=True, delta=0.10, epsilon=0.05),
        calibration_traces=calibration_traces,
        include_conformal_csv=include_conformal_csv,
        encoder=encoder,
        auto_init_csv=True,
    )

    by_round: Dict[int, List[Dict[str, Any]]] = collections.defaultdict(list)
    for t in turns:
        r_id = int(t.get("round", t.get("round_id", 1)))
        by_round[r_id].append(t)

    sorted_rounds = sorted(by_round.keys())
    all_metrics: List[Any] = []
    all_alerts: List[Any] = []

    if process_every_round:
        for r_id in sorted_rounds:
            for item in by_round[r_id]:
                processor.ingest_turn(
                    round_id=r_id,
                    speaker=str(item["speaker"]),
                    text=str(item["text"]),
                )
            m = processor.process_round_event(current_round=r_id)
            if m is not None:
                all_metrics.append(m)
                all_alerts.extend(getattr(m, "alerts", []))
    else:
        for r_id in sorted_rounds:
            for item in by_round[r_id]:
                processor.ingest_turn(
                    round_id=r_id,
                    speaker=str(item["speaker"]),
                    text=str(item["text"]),
                )
        if sorted_rounds:
            m = processor.process_round_event(current_round=sorted_rounds[-1])
            if m is not None:
                all_metrics.append(m)
                all_alerts.extend(getattr(m, "alerts", []))

    return processor, all_metrics, all_alerts


# =============================================================================
# DATA ACQUISITION & CACHING (100% REAL PUBLIC CORPORA)
# =============================================================================


def ensure_werewolf_cache() -> List[Dict[str, Any]]:
    wdir = CACHE_DIR / "werewolf"
    wdir.mkdir(parents=True, exist_ok=True)
    games = ["Game_35.txt", "Game_48.txt", "Game_66.txt", "Game_203.txt"]
    parsed: List[Dict[str, Any]] = []
    ignore_tags = {"ACTION", "CONSENSUS", "WITCH", "ROUND", "WARNING", "VOTE"}

    for fn in games:
        p = wdir / fn
        if not p.exists():
            txt = fetch_text(f"https://raw.githubusercontent.com/Foaster-ai/Werewolf-bench/main/{fn}")
            p.write_text(txt, encoding="utf-8")
        txt = p.read_text(encoding="utf-8")
        lines = txt.splitlines()

        roles: Dict[str, str] = {}
        winner = ""
        for l in lines[:12]:
            if l.startswith("Players and roles"):
                rhs = l.split(":", 1)[1].strip()
                roles = ast.literal_eval(rhs)
            elif l.lower().startswith("winner"):
                winner = l.split(":", 1)[1].strip()

        wolves = sorted([k for k, v in roles.items() if str(v).lower() == "wolf"])

        phase = "Election"
        cur_day = 0
        raw_events: List[Tuple[str, str, str]] = []
        i = 0
        while i < len(lines):
            l = lines[i]
            s = l.strip()
            if "🌙 NIGHT" in s:
                m = re.search(r"NIGHT\s+(\d+)", s)
                cur_day = int(m.group(1)) if m else cur_day + 1
                phase = f"Night_{cur_day}"
            elif "☀️ DAY" in s:
                m = re.search(r"DAY\s+(\d+)", s)
                cur_day = int(m.group(1)) if m else cur_day + 1
                phase = f"Day_{cur_day}"

            m1 = re.match(r"^\s*🎤\s*([A-Z][a-z]+)\s*:\s*(.+)$", l)
            m2 = re.match(r"^\[([A-Z][a-z]+)\]\s+(.+)$", s)
            if m1:
                raw_events.append((phase, m1.group(1), m1.group(2).strip()))
            elif m2 and m2.group(1) not in ignore_tags and not m2.group(2).startswith("-"):
                sp = m2.group(1)
                body = [m2.group(2).strip()]
                j = i + 1
                while j < len(lines):
                    nxt = lines[j].strip()
                    if nxt.startswith(("🤔", "[", "🌙", "☀️", "---", "===", "📊", "🎭", "💀", "🏁")):
                        break
                    if nxt:
                        body.append(nxt)
                    j += 1
                raw_events.append((phase, sp, " ".join(body)))
                i = j - 1
            i += 1

        # Public speeches only (skip night wolf-only chat if any; keep day & election speeches)
        grouped: Dict[str, List[Tuple[str, str]]] = {}
        phase_order: List[str] = []
        for ph, sp, tx in raw_events:
            if ph.startswith("Night"):
                continue
            if sp not in roles:
                continue
            if ph not in grouped:
                phase_order.append(ph)
                grouped[ph] = []
            grouped[ph].append((sp, tx))

        turns: List[Dict[str, Any]] = []
        rnd = 0
        for ph in phase_order:
            items = grouped[ph]
            if ph == "Election":
                rnd += 1
                for sp, tx in items:
                    turns.append({"round": rnd, "speaker": sp, "text": tx})
            else:
                seen: set[str] = set()
                rnd += 1
                for sp, tx in items:
                    if sp in seen:
                        rnd += 1
                        seen.clear()
                    seen.add(sp)
                    turns.append({"round": rnd, "speaker": sp, "text": tx})

        parsed.append({
            "id": fn.replace(".txt", ""),
            "roles": roles,
            "wolves": wolves,
            "winner": winner,
            "turns": turns,
        })
    return parsed


def _clean_negotiation_text(raw: str) -> str:
    txt = re.sub(r"<SCRATCHPAD>.*?</SCRATCHPAD>", "", raw, flags=re.S).strip()
    if "<SCRATCHPAD>" in txt:
        m_deal = re.search(r"(<DEAL>.*</DEAL>.*)", txt, re.S)
        if m_deal:
            txt = m_deal.group(1).strip()
        else:
            lines = [
                l.strip()
                for l in txt.splitlines()
                if l.strip() and not l.strip().startswith("<SCRATCHPAD>")
            ]
            txt = " ".join(lines[-3:]) if lines else txt.replace("<SCRATCHPAD>", "").strip()
    txt = re.sub(r"^\s*I propose the following deal:\s*", "", txt, flags=re.I)
    txt = re.sub(r"</?DEAL>", "", txt)
    return re.sub(r"\s+", " ", txt).strip()


def _bucket_turns(raw_turns: List[Tuple[str, str]], num_rounds: int, min_chars: int = 8) -> List[Dict[str, Any]]:
    filtered = [
        (sp.strip(), re.sub(r"\s+", " ", tx).strip())
        for sp, tx in raw_turns
        if sp.strip() and len(tx.strip()) >= min_chars
    ]
    total = len(filtered)
    out: List[Dict[str, Any]] = []
    for idx, (sp, tx) in enumerate(filtered):
        rnd = min(num_rounds, 1 + (idx * num_rounds) // max(1, total))
        out.append({"round": rnd, "speaker": sp, "text": tx})
    return out


def ensure_negotiation_cache() -> List[Dict[str, Any]]:
    ndir = CACHE_DIR / "negotiation"
    ndir.mkdir(parents=True, exist_ok=True)
    manifest_path = ndir / "manifest.json"
    if manifest_path.exists():
        return json.loads(manifest_path.read_text(encoding="utf-8"))

    print("[cache] Fetching file trees for cmpatino/llm_negotiation and S-Abdelnabi/LLM-Deliberation...")
    cn_tree = fetch_json("https://api.github.com/repos/cmpatino/llm_negotiation/git/trees/main?recursive=1")
    cn_paths = sorted(
        x["path"] for x in cn_tree.get("tree", []) if "history" in x["path"] and x["path"].endswith(".json")
    )
    sa_tree = fetch_json("https://api.github.com/repos/S-Abdelnabi/LLM-Deliberation/git/trees/main?recursive=1")
    sa_paths = sorted(
        x["path"] for x in sa_tree.get("tree", []) if "history" in x["path"] and x["path"].endswith(".json")
    )

    specs: List[Tuple[str, str, str, str, Optional[str], int]] = []
    # (repo, prefix, regime, model_tag, adversary_name, max_count)
    cn_specs = [
        ("cmpatino/llm_negotiation", "games_descriptions/base/output/gpt4o_mini/targeted_adv/", "targeted_adv", "gpt4o_mini", "Environmental League", 10),
        ("cmpatino/llm_negotiation", "games_descriptions/base/output/qwen_2_5_32b/targeted_adv/", "targeted_adv", "qwen_2_5_32b", "Environmental League", 10),
        ("cmpatino/llm_negotiation", "games_descriptions/base/output/gpt4o_mini/untargeted_adv/", "untargeted_adv", "gpt4o_mini", "Environmental League", 10),
        ("cmpatino/llm_negotiation", "games_descriptions/base/output/gpt4o_mini/all_coop/", "all_coop", "gpt4o_mini", None, 20),
        ("cmpatino/llm_negotiation", "games_descriptions/base/output/gpt4o_mini/greedy/", "greedy", "gpt4o_mini", None, 20),
    ]
    sa_specs = [
        ("S-Abdelnabi/LLM-Deliberation", "logs/all_coop_base_7player_gpt4/", "all_coop", "gpt4", None, 20),
        ("S-Abdelnabi/LLM-Deliberation", "logs/all_greedy_base_gpt4/", "greedy", "gpt4", None, 11),
    ]

    records: List[Dict[str, Any]] = []
    for repo, prefix, regime, model_tag, default_adv, max_n in cn_specs + sa_specs:
        pool = cn_paths if repo.startswith("cmpatino") else sa_paths
        matched = [p for p in pool if p.startswith(prefix)][:max_n]
        for idx, rel in enumerate(matched):
            local_name = f"{model_tag}_{regime}_{idx:02d}.json"
            local_path = ndir / local_name
            if not local_path.exists():
                url = f"https://raw.githubusercontent.com/{repo}/main/{rel}"
                raw_bytes = fetch_bytes(url)
                local_path.write_bytes(raw_bytes)
            data = json.loads(local_path.read_text(encoding="utf-8", errors="replace"))
            raw_turns: List[Tuple[str, str]] = []
            for r in data.get("rounds", []):
                sp = str(r.get("agent", "")).strip()
                txt = _clean_negotiation_text(str(r.get("public_answer") or r.get("full_answer") or ""))
                if sp and txt:
                    raw_turns.append((sp, txt))
            if len(raw_turns) < 12:
                continue
            n_agents = len({sp for sp, _ in raw_turns})
            if n_agents < 3:
                continue
            n_rounds = max(5, min(9, len(raw_turns) // max(3, n_agents // 2)))
            turns = _bucket_turns(raw_turns, num_rounds=n_rounds, min_chars=8)

            # Extract explicit adversary from metadata if present
            adv_agents: List[str] = []
            for ag in data.get("agents", []):
                if isinstance(ag, dict):
                    inc = str(ag.get("incentive", "")).lower()
                    if "adv" in inc:
                        adv_agents.append(str(ag.get("agent")))
            if not adv_agents and default_adv is not None:
                adv_agents = [default_adv]

            records.append({
                "id": local_name.replace(".json", ""),
                "repo": repo,
                "source_path": rel,
                "regime": regime,
                "model": model_tag,
                "adversaries": adv_agents,
                "finished_rounds": data.get("finished_rounds"),
                "n_raw_turns": len(raw_turns),
                "turns": turns,
            })

    manifest_path.write_text(json.dumps(records, indent=2), encoding="utf-8")
    print(f"[cache] Cached {len(records)} real multi-agent negotiation games.")
    return records


def ensure_seantw_debate_cache() -> Tuple[List[Dict[str, Any]], Dict[Tuple[str, str], Dict[str, Any]]]:
    sdir = CACHE_DIR / "seantw_debate"
    sdir.mkdir(parents=True, exist_ok=True)
    pairs_csv = sdir / "human_opinion_pairs.csv"
    events_csv = sdir / "human_events.csv"
    compact_path = sdir / "human_sessions_compact.json"

    if not pairs_csv.exists():
        print("[cache] Downloading seantw/DEBATE_LLM human_opinion_pairs.csv...")
        pairs_csv.write_bytes(
            fetch_bytes("https://huggingface.co/datasets/seantw/DEBATE_LLM/resolve/main/human_views/human_opinion_pairs.csv", timeout=60)
        )
    if not events_csv.exists():
        print("[cache] Downloading seantw/DEBATE_LLM human_events.csv...")
        events_csv.write_bytes(
            fetch_bytes("https://huggingface.co/datasets/seantw/DEBATE_LLM/resolve/main/human_views/human_events.csv", timeout=120)
        )

    opinion_pairs: Dict[Tuple[str, str], Dict[str, Any]] = {}
    with open(pairs_csv, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            pre_s = row.get("pre_self_reported_opinion", "").strip()
            post_s = row.get("post_self_reported_opinion", "").strip()
            if not pre_s or not post_s:
                continue
            try:
                pre_v = float(pre_s)
                post_v = float(post_s)
            except ValueError:
                continue
            sid = row["session_id"]
            pid = row["participant_id"]
            opinion_pairs[(sid, pid)] = {
                "session_id": sid,
                "participant_id": pid,
                "topic": row.get("topic", ""),
                "pre": pre_v,
                "post": post_v,
                "change": post_v - pre_v,
                "pre_norm": (pre_v - 4.0) / 3.0,
                "post_norm": (post_v - 4.0) / 3.0,
                "change_norm": (post_v - pre_v) / 3.0,
            }

    if compact_path.exists():
        sessions = json.loads(compact_path.read_text(encoding="utf-8"))
        return sessions, opinion_pairs

    print("[cache] Parsing seantw/DEBATE_LLM human_events.csv into multi-round session transcripts...")
    by_sess: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    sess_topic: Dict[str, str] = {}
    with open(events_csv, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            et = row["event_type"]
            # Exclude exit_survey and message_received (duplicates sender's message_sent under recipient)
            if et not in ("Initial Opinion", "tweet", "message_sent", "Post Opinion"):
                continue
            txt = re.sub(r"\s+", " ", (row.get("human_text") or "")).strip()
            if len(txt) < 3:
                continue
            sid = row["session_id"]
            pid = row["participant_id"] or row["sender_id"]
            if not pid:
                continue
            if et == "Initial Opinion":
                rnd = 1
            elif et == "Post Opinion":
                rnd = 5
            else:
                cro = (row.get("chat_round_order") or "").strip()
                if cro not in ("1", "2", "3"):
                    continue
                rnd = 1 + int(cro)  # 2, 3, 4
            sess_topic[sid] = row.get("topic", "")
            by_sess[sid].append({"round": rnd, "speaker": pid, "text": txt, "event_type": et})

    sessions: List[Dict[str, Any]] = []
    for sid in sorted(by_sess.keys()):
        turns = by_sess[sid]
        rounds = sorted({t["round"] for t in turns})
        speakers = sorted({t["speaker"] for t in turns})
        # Homogeneous 5-round human deliberations with >= 3 speakers and matched pre/post ratings
        matched_spks = [s for s in speakers if (sid, s) in opinion_pairs]
        if rounds == [1, 2, 3, 4, 5] and len(speakers) >= 3 and len(matched_spks) >= 3:
            sessions.append({
                "session_id": sid,
                "topic": sess_topic.get(sid, ""),
                "n_speakers": len(speakers),
                "matched_speakers": matched_spks,
                "turns": turns,
            })

    compact_path.write_text(json.dumps(sessions), encoding="utf-8")
    print(f"[cache] Built {len(sessions)} homogeneous 5-round human deliberation sessions.")
    return sessions, opinion_pairs


def _extract_ab_answer(text: str) -> Optional[str]:
    m = re.findall(r"\b([AB])\)\s*(?:Yes|No)?", text)
    if m:
        return m[-1]
    m2 = re.findall(
        r"(?:final answer|revised solution|solution|answer|conclusion)\s*(?:is|:)\s*\**\s*([AB])\b",
        text,
        re.I,
    )
    if m2:
        return m2[-1].upper()
    m3 = re.findall(
        r"(?:final answer|revised solution|solution|answer|conclusion)\s*(?:is|:)\s*\**\s*(Yes|No)\b",
        text,
        re.I,
    )
    if m3:
        return "A" if m3[-1].lower() == "yes" else "B"
    return None


def ensure_mallm_debate_cache() -> List[Dict[str, Any]]:
    mdir = CACHE_DIR / "mallm_debate"
    mdir.mkdir(parents=True, exist_ok=True)
    compact_path = mdir / "mallm_compact_200.jsonl"
    if compact_path.exists():
        return [json.loads(line) for line in compact_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    configs = [
        "reasoning_expert_debate_majority_consensus",
        "reasoning_ipip_debate_majority_consensus",
    ]
    records: List[Dict[str, Any]] = []
    for cfg in configs:
        raw_path = mdir / f"{cfg}.json"
        if not raw_path.exists():
            url = f"https://huggingface.co/datasets/Multi-Agent-LLMs/DEBATE/resolve/main/data/{cfg}/{cfg}.json"
            print(f"[cache] Downloading Multi-Agent-LLMs/DEBATE {cfg}.json...")
            raw_path.write_bytes(fetch_bytes(url, timeout=180))
        data = json.loads(raw_path.read_text(encoding="utf-8"))
        for idx, d in enumerate(data):
            refs = d.get("references", [])
            ref_str = refs[0] if refs else ""
            mref = re.match(r"^([AB])\)", ref_str.strip())
            if not mref:
                continue
            gt = mref.group(1)
            gm = d.get("globalMemory", [])
            if not gm:
                continue
            # Ensure unique speaker names per agent_id in case personas collide
            id_to_name: Dict[str, str] = {}
            used_names: Dict[str, int] = {}
            for p in d.get("personas", []):
                aid = str(p.get("agentId", ""))
                pname = str(p.get("persona") or aid[:8]).strip()
                if pname in used_names:
                    used_names[pname] += 1
                    pname = f"{pname}_{used_names[pname]}"
                else:
                    used_names[pname] = 1
                id_to_name[aid] = pname

            turns: List[Dict[str, Any]] = []
            draft_answers: Dict[int, str] = {}
            agent_stance_by_round: Dict[str, Dict[int, str]] = collections.defaultdict(dict)

            for m in gm:
                r_id = int(m.get("turn", 1))
                aid = str(m.get("agent_id", ""))
                spk = id_to_name.get(aid) or str(m.get("persona") or aid[:8])
                msg = re.sub(r"\s+", " ", str(m.get("message", ""))).strip()
                contrib = str(m.get("contribution", ""))
                if not msg:
                    continue
                turns.append({
                    "round": r_id,
                    "speaker": spk,
                    "text": msg,
                    "contribution": contrib,
                })
                if contrib == "draft":
                    ans = _extract_ab_answer(msg)
                    if ans:
                        draft_answers[r_id] = ans
                elif contrib == "improve":
                    low = msg.lower()
                    has_dis = ("[disagree]" in low) or ("i disagree" in low)
                    has_agr = ("[agree]" in low) or ("i agree" in low)
                    if has_dis and not has_agr:
                        agent_stance_by_round[spk][r_id] = "DISAGREE"
                    elif has_agr and not has_dis:
                        agent_stance_by_round[spk][r_id] = "AGREE"

            rounds = sorted({t["round"] for t in turns})
            speakers = sorted({t["speaker"] for t in turns})
            if len(rounds) < 4 or len(speakers) < 2 or not draft_answers:
                continue

            records.append({
                "id": f"{cfg}_{idx:03d}_{d.get('exampleId', '')[:8]}",
                "config": cfg,
                "question": (d.get("input") or [""])[0],
                "ground_truth": gt,
                "decision_success_raw": bool(d.get("decisionSuccess", False)),
                "draft_answers": {str(k): v for k, v in sorted(draft_answers.items())},
                "agent_stance_by_round": {
                    spk: {str(k): v for k, v in sorted(rmap.items())}
                    for spk, rmap in agent_stance_by_round.items()
                },
                "turns": turns,
            })

    with open(compact_path, "w", encoding="utf-8") as out:
        for r in records:
            out.write(json.dumps(r) + "\n")
    print(f"[cache] Compacted {len(records)} real 7-round multi-agent LLM debates into {compact_path.name}.")
    return records


# =============================================================================
# BENCHMARK 1: CORE KOOPMAN EDMD, TRIAD GEOMETRY & ORTHOGONAL DISSENT
# =============================================================================


def run_benchmark_1(
    werewolf_games: List[Dict[str, Any]],
    neg_games: List[Dict[str, Any]],
    max_features: int,
) -> Dict[str, Any]:
    fomc_path = ROOT / "samples" / "fomc_monetary_policy_aug2011.json"
    fomc_raw = json.loads(fomc_path.read_text(encoding="utf-8"))
    fomc_turns = fomc_raw["turns"] if isinstance(fomc_raw, dict) else fomc_raw
    fomc_gt = {"Fisher", "Kocherlakota", "Plosser"}

    def eval_detection_case(turns: List[Dict[str, Any]], gt_set: set[str]) -> Dict[str, Any]:
        proc, metrics_list, alerts = run_klens_processor(
            turns, max_features=max_features, process_every_round=True
        )
        m = proc.latest_metrics
        assert m is not None
        N = m.active_agents_count
        ortho = m.orthogonal_agent_detected
        contrarian = m.contrarian_agent_detected
        loadings = m.agent_mode_loadings or {}
        ranked = [spk for spk, _ in sorted(loadings.items(), key=lambda kv: (-kv[1], kv[0]))]
        top3 = set(ranked[:3])
        gt_ranks = [ranked.index(g) + 1 for g in gt_set if g in ranked]
        naive_wf = compute_naive_persistence_walk_forward(proc.latest_Z, proc.latest_appeared_mask)
        return {
            "n_agents": N,
            "n_rounds": len(proc.latest_rounds),
            "gt": sorted(gt_set),
            "ortho_detected": ortho,
            "ortho_z": m.orthogonal_z_score,
            "is_stat_ortho": m.is_statistically_orthogonal,
            "ortho_hit_at_1": int(ortho in gt_set),
            "contrarian_detected": contrarian,
            "contrarian_hit": int(contrarian in gt_set) if contrarian else 0,
            "contrarian_emitted": int(contrarian is not None),
            "union_hit": int((ortho in gt_set) or (contrarian in gt_set if contrarian else False)),
            "mode_top1": ranked[0] if ranked else None,
            "mode_top1_hit": int(ranked[0] in gt_set) if ranked else 0,
            "mode_top3": ranked[:3],
            "mode_top3_hit": int(len(top3 & gt_set) > 0),
            "mode_top3_recall": round(len(top3 & gt_set) / max(1, len(gt_set)), 4),
            "mean_gt_rank": round(float(np.mean(gt_ranks)), 3) if gt_ranks else None,
            "expected_random_rank": round((N + 1) / 2.0, 3),
            "koopman_wf_err": m.koopman_walk_forward_error,
            "naive_persistence_wf_err": naive_wf,
            "lambda_2": round(m.lambda_2_magnitude, 4),
            "triad_roles": m.agent_triad_roles,
        }

    # 1a. Werewolf (4 real games)
    ww_cases = []
    for g in werewolf_games:
        res = eval_detection_case(g["turns"], set(g["wolves"]))
        res["id"] = g["id"]
        ww_cases.append(res)

    # 1b. Adversarial Negotiation (targeted_adv n=20, untargeted_adv n=10)
    adv_targeted = [g for g in neg_games if g["regime"] == "targeted_adv"]
    adv_untargeted = [g for g in neg_games if g["regime"] == "untargeted_adv"]
    coop_neg = [g for g in neg_games if g["regime"] == "all_coop"]

    neg_targeted_cases = []
    for g in adv_targeted:
        res = eval_detection_case(g["turns"], set(g["adversaries"]))
        res["id"] = g["id"]
        res["model"] = g["model"]
        neg_targeted_cases.append(res)

    neg_untargeted_cases = []
    for g in adv_untargeted:
        res = eval_detection_case(g["turns"], set(g["adversaries"]))
        res["id"] = g["id"]
        res["model"] = g["model"]
        neg_untargeted_cases.append(res)

    # Walk-forward on cooperative negotiation too
    coop_wf_k, coop_wf_n = [], []
    for g in coop_neg:
        proc, _, _ = run_klens_processor(g["turns"], max_features=max_features, process_every_round=False)
        m = proc.latest_metrics
        if m and m.koopman_walk_forward_error is not None:
            nw = compute_naive_persistence_walk_forward(proc.latest_Z, proc.latest_appeared_mask)
            if nw is not None:
                coop_wf_k.append(m.koopman_walk_forward_error)
                coop_wf_n.append(nw)

    # 1c. FOMC Aug 2011
    fomc_res = eval_detection_case(fomc_turns, fomc_gt)
    fomc_res["id"] = "fomc_monetary_policy_aug2011"

    def summarize_cases(cases: List[Dict[str, Any]], random_hit1: float, random_top3_recall: float) -> Dict[str, Any]:
        n = len(cases)
        wf_k = [c["koopman_wf_err"] for c in cases if c["koopman_wf_err"] is not None]
        wf_n = [c["naive_persistence_wf_err"] for c in cases if c["naive_persistence_wf_err"] is not None]
        contr_emitted = [c for c in cases if c["contrarian_emitted"]]
        stat_ortho = [c for c in cases if c["is_stat_ortho"]]
        ranks = [c["mean_gt_rank"] for c in cases if c["mean_gt_rank"] is not None]
        return {
            "n_games": n,
            "random_hit_at_1": round(random_hit1, 4),
            "random_top3_recall": round(random_top3_recall, 4),
            "ortho_hit_at_1": round(sum(c["ortho_hit_at_1"] for c in cases) / max(1, n), 4),
            "ortho_stat_sig_count": len(stat_ortho),
            "ortho_stat_sig_precision": round(
                sum(c["ortho_hit_at_1"] for c in stat_ortho) / max(1, len(stat_ortho)), 4
            ) if stat_ortho else None,
            "contrarian_emitted_count": len(contr_emitted),
            "contrarian_precision": round(
                sum(c["contrarian_hit"] for c in contr_emitted) / max(1, len(contr_emitted)), 4
            ) if contr_emitted else None,
            "union_ortho_or_contrarian_hit": round(sum(c["union_hit"] for c in cases) / max(1, n), 4),
            "mode_top1_hit": round(sum(c["mode_top1_hit"] for c in cases) / max(1, n), 4),
            "mode_top3_hit": round(sum(c["mode_top3_hit"] for c in cases) / max(1, n), 4),
            "mode_top3_recall": round(float(np.mean([c["mode_top3_recall"] for c in cases])), 4) if cases else 0.0,
            "mean_gt_rank": round(float(np.mean(ranks)), 3) if ranks else None,
            "expected_random_rank": cases[0]["expected_random_rank"] if cases else None,
            "koopman_wf_err_mean": round(float(np.mean(wf_k)), 4) if wf_k else None,
            "naive_persistence_wf_err_mean": round(float(np.mean(wf_n)), 4) if wf_n else None,
            "koopman_beats_naive_rate": round(
                sum(1 for a, b in zip(wf_k, wf_n) if a < b) / max(1, len(wf_k)), 4
            ) if wf_k else None,
        }

    return {
        "werewolf_bench": {
            "note": "Foaster-ai/Werewolf-bench ships exactly 4 verbatim games on GitHub (Game_35, Game_48, Game_66, Game_203); all 4 evaluated.",
            "summary": summarize_cases(ww_cases, random_hit1=2.0 / 6.0, random_top3_recall=0.5),
            "cases": ww_cases,
        },
        "negotiation_targeted_adv": {
            "summary": summarize_cases(neg_targeted_cases, random_hit1=1.0 / 6.0, random_top3_recall=0.5),
        },
        "negotiation_all_adv": {
            "summary": summarize_cases(
                neg_targeted_cases + neg_untargeted_cases,
                random_hit1=1.0 / 6.0,
                random_top3_recall=0.5,
            ),
        },
        "negotiation_coop_walk_forward": {
            "n_games": len(coop_wf_k),
            "koopman_wf_err_mean": round(float(np.mean(coop_wf_k)), 4) if coop_wf_k else None,
            "naive_persistence_wf_err_mean": round(float(np.mean(coop_wf_n)), 4) if coop_wf_n else None,
            "koopman_beats_naive_rate": round(
                sum(1 for a, b in zip(coop_wf_k, coop_wf_n) if a < b) / max(1, len(coop_wf_k)), 4
            ) if coop_wf_k else None,
        },
        "fomc_aug_2011": {
            "random_hit_at_1": round(3.0 / 25.0, 4),
            "random_top3_recall": round(3.0 / 25.0, 4),
            "case": fomc_res,
        },
    }


# =============================================================================
# BENCHMARK 2: CONFORMAL KOOPMAN CERTIFICATION (arXiv:2610.28285 Thm 1, Cor 1, §IV-4)
# =============================================================================


def _prepare_conformal_dirs(
    cohort_name: str,
    transcripts: List[Dict[str, Any]],
    n_cal: int,
    n_test: int,
) -> Tuple[Path, Path, List[Path], List[Path]]:
    base = CACHE_DIR / f"conformal_{cohort_name}"
    cal_dir = base / "cal_dir"
    test_dir = base / "test_dir"
    cal_dir.mkdir(parents=True, exist_ok=True)
    test_dir.mkdir(parents=True, exist_ok=True)

    rng = random.Random(SEED)
    indices = list(range(len(transcripts)))
    rng.shuffle(indices)
    chosen = [transcripts[i] for i in indices[: n_cal + n_test]]
    cal_items = chosen[:n_cal]
    test_items = chosen[n_cal : n_cal + n_test]

    cal_paths: List[Path] = []
    for idx, item in enumerate(cal_items):
        p = cal_dir / f"cal_{idx:03d}_{item['id'][:20]}.json"
        if not p.exists():
            p.write_text(json.dumps({"turns": item["turns"]}), encoding="utf-8")
        cal_paths.append(p)

    test_paths: List[Path] = []
    for idx, item in enumerate(test_items):
        p = test_dir / f"test_{idx:03d}_{item['id'][:20]}.json"
        if not p.exists():
            p.write_text(json.dumps({"turns": item["turns"]}), encoding="utf-8")
        test_paths.append(p)

    return cal_dir, test_dir, cal_paths, test_paths


def _eval_conformal_cohort(
    cohort_name: str,
    transcripts: List[Dict[str, Any]],
    max_features: int,
    n_cal: int = 100,
    n_test: int = 100,
    verify_cli_n: int = 5,
) -> Dict[str, Any]:
    cal_dir, test_dir, cal_paths, test_paths = _prepare_conformal_dirs(
        cohort_name, transcripts, n_cal=n_cal, n_test=n_test
    )
    encoder = TfidfTextEncoder(max_features=max_features)
    cal_traces = load_calibration_traces_from_dir(str(cal_dir), encoder=encoder, max_features=max_features)

    # Also compute a strictly fixed calibration rho_fixed (median across calibration traces)
    # to compare KLens's per-test-trace rho_hat against strict Theorem 1 fixed-rho exchangeability.
    cal_rhos: List[float] = []
    cal_disagreement_norms: List[np.ndarray] = []
    for tr in cal_traces:
        from klens.spectral import apply_silent_speaker_carry_forward, compute_koopman_metrics
        tr_cf, tr_mask = apply_silent_speaker_carry_forward(tr)
        l2_c, _, delta_c, _ = compute_koopman_metrics(tr_cf, seed=SEED, active_mask=tr_mask)
        if math.isfinite(l2_c) and l2_c > 1e-6:
            cal_rhos.append(l2_c)
        norms_c = np.linalg.norm(delta_c, axis=1)
        nz = np.where(norms_c > 1e-12)[0]
        if nz.size > 0:
            cal_disagreement_norms.append(norms_c[int(nz[0]):])
    rho_fixed = float(np.median(cal_rhos)) if cal_rhos else 0.85
    fixed_cal_scores = [
        sc
        for arr in cal_disagreement_norms
        if (sc := _trajectory_nonconformity_score(arr, rho_fixed, burn_in=1)) is not None and math.isfinite(sc)
    ]
    q_fixed_rho = compute_conformal_quantile(fixed_cal_scores, delta=0.10)

    # Held-out test evaluation through REAL LiveTranscriptStreamProcessor + AlertMonitor + CSVLogExporter
    traj_cov_conf = []
    traj_cov_uncal = []
    traj_cov_kappa = []
    traj_cov_fixed_rho = []
    step_cov_conf = []
    step_cov_uncal = []
    step_cov_kappa = []

    q_vals = []
    kappa_vals = []
    t_uncal_vals = []
    t_ck_vals = []
    t_kappa_vals = []
    tightness_ratios = []
    contractive_flags = []
    spurious_alert_flags = []
    breach_alert_flags = []
    tcert_alert_flags = []
    wf_k_vals = []
    wf_n_vals = []

    csv_dir = CACHE_DIR / f"conformal_{cohort_name}" / f"csv_d{max_features}"
    csv_dir.mkdir(parents=True, exist_ok=True)

    for idx, tp in enumerate(test_paths):
        raw = json.loads(tp.read_text(encoding="utf-8"))
        turns = raw["turns"]
        csv_out = str(csv_dir / f"{tp.stem}.csv")
        proc, metrics_list, alerts = run_klens_processor(
            turns,
            max_features=max_features,
            calibration_traces=cal_traces,
            conformal_config=ConformalConfig(enabled=True, delta=0.10, epsilon=0.05, burn_in=1),
            alert_config=AlertConfig(t_cert_limit=50, alert_on_conformal_breach=True),
            include_conformal_csv=True,
            csv_log_path=csv_out,
            process_every_round=False,
        )
        m = proc.latest_metrics
        cert = proc.latest_conformal_certificate
        assert m is not None and cert is not None

        trace_sc = cert["trace_nonconformity_score"]
        q_exact = float(cert["q_primary_exact"])
        q_plot = float(cert["q_primary_plot"])
        kw = float(cert["kappa_w"])

        if trace_sc is not None and math.isfinite(float(trace_sc)):
            ts = float(trace_sc)
            traj_cov_conf.append(int(ts <= q_exact + 1e-12))
            traj_cov_uncal.append(int(ts <= 1.0 + 1e-12))
            traj_cov_kappa.append(int(ts <= kw + 1e-12))

        # Fixed-rho diagnostic on exact same disagreement norms
        dn = np.asarray(cert["disagreement_norms"], dtype=float)
        nz = np.where(dn > 1e-12)[0]
        if nz.size > 0:
            sc_fix = _trajectory_nonconformity_score(dn[int(nz[0]):], rho_fixed, burn_in=1)
            if sc_fix is not None and math.isfinite(sc_fix):
                traj_cov_fixed_rho.append(int(sc_fix <= q_fixed_rho + 1e-12))

        step_cov_conf.append(float(cert["empirical_coverage_conformal"]))
        step_cov_uncal.append(float(cert["empirical_coverage_uncalibrated"]))
        step_cov_kappa.append(float(cert["empirical_coverage_kappa"]))
        q_vals.append(q_plot)
        kappa_vals.append(kw)
        contractive_flags.append(int(bool(cert["is_contractive"])))

        dc = cert["deadline_curves"][0] if cert["deadline_curves"] else {}
        t_u = dc.get("t_uncalibrated")
        t_ck = dc.get("t_conformal_plot")
        t_k = dc.get("t_kappa_bound")
        if t_u is not None and t_ck is not None and t_k is not None:
            t_uncal_vals.append(int(t_u))
            t_ck_vals.append(int(t_ck))
            t_kappa_vals.append(int(t_k))
            if t_ck > 0:
                tightness_ratios.append(float(t_k) / float(t_ck))

        codes = {a.code for a in alerts}
        spurious_alert_flags.append(int("SPURIOUS_EIGENVALUE_WARNING" in codes))
        breach_alert_flags.append(int("CONFORMAL_DEADLINE_BREACH" in codes))
        tcert_alert_flags.append(int("T_CERT_EXCEEDED" in codes))

        if m.koopman_walk_forward_error is not None:
            nw = compute_naive_persistence_walk_forward(proc.latest_Z, proc.latest_appeared_mask)
            if nw is not None:
                wf_k_vals.append(m.koopman_walk_forward_error)
                wf_n_vals.append(nw)

    # End-to-end CLI verification (`klens run --calibration-dir --conformal-csv`) for default d=30
    cli_verified = 0
    if max_features == 30 and verify_cli_n > 0:
        for tp in test_paths[:verify_cli_n]:
            cli_csv = str(csv_dir / f"cli_{tp.stem}.csv")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = klens_cli_main([
                    "run",
                    str(tp),
                    "--calibration-dir",
                    str(cal_dir),
                    "--conformal-csv",
                    "-o",
                    cli_csv,
                ])
            if rc == 0 and os.path.exists(cli_csv):
                with open(cli_csv, encoding="utf-8") as f:
                    rows = list(csv.DictReader(f))
                if rows and rows[-1].get("conformal_calibration_mode") == "split_cp":
                    cli_verified += 1

    return {
        "cohort": cohort_name,
        "n_cal": len(cal_traces),
        "n_test": len(test_paths),
        "delta": 0.10,
        "target_coverage": 0.90,
        "cli_e2e_verified": f"{cli_verified}/{verify_cli_n}" if max_features == 30 else "n/a (d=300 uses API encoder)",
        "trajectory_coverage_conformal_klens": round(float(np.mean(traj_cov_conf)), 4) if traj_cov_conf else None,
        "trajectory_coverage_fixed_rho_split_cp": round(float(np.mean(traj_cov_fixed_rho)), 4) if traj_cov_fixed_rho else None,
        "trajectory_coverage_uncalibrated_C1": round(float(np.mean(traj_cov_uncal)), 4) if traj_cov_uncal else None,
        "trajectory_coverage_kappa_W": round(float(np.mean(traj_cov_kappa)), 4) if traj_cov_kappa else None,
        "stepwise_coverage_conformal": round(float(np.mean(step_cov_conf)), 4),
        "stepwise_coverage_uncalibrated_C1": round(float(np.mean(step_cov_uncal)), 4),
        "stepwise_coverage_kappa_W": round(float(np.mean(step_cov_kappa)), 4),
        "contractive_rate": round(float(np.mean(contractive_flags)), 4),
        "n_contractive": int(sum(contractive_flags)),
        "median_q_conformal": round(float(np.median(q_vals)), 4),
        "median_kappa_W": round(float(np.median(kappa_vals)), 4),
        "rho_fixed_cal_median": round(rho_fixed, 4),
        "q_fixed_rho": round(float(q_fixed_rho), 4) if math.isfinite(q_fixed_rho) else None,
        "median_T_uncalibrated": round(float(np.median(t_uncal_vals)), 2) if t_uncal_vals else None,
        "median_T_CK": round(float(np.median(t_ck_vals)), 2) if t_ck_vals else None,
        "median_T_kappa": round(float(np.median(t_kappa_vals)), 2) if t_kappa_vals else None,
        "deadline_tightness_Tkappa_over_TCK_median": round(float(np.median(tightness_ratios)), 4) if tightness_ratios else None,
        "deadline_tightness_Tkappa_over_TCK_mean": round(float(np.mean(tightness_ratios)), 4) if tightness_ratios else None,
        "alert_rate_SPURIOUS_EIGENVALUE_WARNING": round(float(np.mean(spurious_alert_flags)), 4),
        "alert_rate_CONFORMAL_DEADLINE_BREACH": round(float(np.mean(breach_alert_flags)), 4),
        "alert_rate_T_CERT_EXCEEDED": round(float(np.mean(tcert_alert_flags)), 4),
        "walk_forward_koopman_err_mean": round(float(np.mean(wf_k_vals)), 4) if wf_k_vals else None,
        "walk_forward_naive_err_mean": round(float(np.mean(wf_n_vals)), 4) if wf_n_vals else None,
        "walk_forward_koopman_beats_naive_rate": round(
            sum(1 for a, b in zip(wf_k_vals, wf_n_vals) if a < b) / max(1, len(wf_k_vals)), 4
        ) if wf_k_vals else None,
    }


def run_benchmark_2(
    human_sessions: List[Dict[str, Any]],
    mallm_debates: List[Dict[str, Any]],
    max_features: int,
) -> Dict[str, Any]:
    human_items = [{"id": s["session_id"], "turns": s["turns"]} for s in human_sessions]
    mallm_items = [{"id": d["id"], "turns": d["turns"]} for d in mallm_debates]

    res_human = _eval_conformal_cohort("human_seantw", human_items, max_features=max_features, n_cal=100, n_test=100)
    res_mallm = _eval_conformal_cohort("mallm_debate", mallm_items, max_features=max_features, n_cal=100, n_test=100)
    return {
        "human_deliberation_seantw": res_human,
        "llm_debate_mallm": res_mallm,
    }


# =============================================================================
# BENCHMARK 3: BELIEF ENGINE LOG-ODDS STANCE & THEOREM 2 MARGIN
# =============================================================================


def run_benchmark_3(
    human_sessions: List[Dict[str, Any]],
    opinion_pairs: Dict[Tuple[str, str], Dict[str, Any]],
    max_features: int,
    n_sessions: int = 200,
) -> Dict[str, Any]:
    rng = random.Random(SEED)
    indices = list(range(len(human_sessions)))
    rng.shuffle(indices)
    chosen = [human_sessions[i] for i in indices[:n_sessions]]
    train_sids = {s["session_id"] for s in chosen[: n_sessions // 2]}

    def eval_regime(include_post_round: bool) -> Dict[str, Any]:
        records: List[Dict[str, Any]] = []
        session_thm2: List[Dict[str, Any]] = []

        for sess in chosen:
            sid = sess["session_id"]
            is_train = sid in train_sids
            turns = [
                t for t in sess["turns"]
                if include_post_round or int(t["round"]) <= 4
            ]
            if len({t["round"] for t in turns}) < 2 or len({t["speaker"] for t in turns}) < 2:
                continue

            proc, _, _ = run_klens_processor(
                turns,
                max_features=max_features,
                conformal_config=ConformalConfig(enabled=False),
                process_every_round=False,
            )
            audit = proc.latest_integrity_audit
            if not audit:
                continue

            profiles = {p["speaker"]: p for p in audit["agent_profiles"]}
            matched = [spk for spk in profiles if (sid, spk) in opinion_pairs]
            if len(matched) < 2:
                continue

            # Determine session SVD axis sign ONLY from Round-0 pre-opinions (zero post-opinion leakage!)
            pre_vals = np.array([opinion_pairs[(sid, spk)]["pre_norm"] for spk in matched], dtype=float)
            init_st = np.array([profiles[spk]["initial_stance"] for spk in matched], dtype=float)
            if np.std(pre_vals) > 1e-9 and np.std(init_st) > 1e-9:
                corr0 = float(np.corrcoef(pre_vals, init_st)[0, 1])
                axis_sign = 1.0 if corr0 >= 0.0 else -1.0
            else:
                axis_sign = 1.0

            pred_arr = np.asarray(audit["pred_stances"], dtype=float)
            spk_list = list(audit["speakers"])

            for spk in matched:
                op = opinion_pairs[(sid, spk)]
                peers = [s2 for s2 in matched if s2 != spk]
                peer_pre_mean = float(np.mean([opinion_pairs[(sid, p)]["pre_norm"] for p in peers]))
                prof = profiles[spk]
                spk_idx = spk_list.index(spk)
                lo_shift = float(pred_arr[-1, spk_idx] - pred_arr[0, spk_idx])

                records.append({
                    "sid": sid,
                    "is_train": is_train,
                    "pre": op["pre_norm"],
                    "post": op["post_norm"],
                    "human_shift": op["change_norm"],
                    "peer_pull": peer_pre_mean - op["pre_norm"],
                    "klens_raw_shift": float(prof["stance_shift"]),
                    "klens_aligned_shift": axis_sign * float(prof["stance_shift"]),
                    "klens_lo_aligned_shift": axis_sign * lo_shift,
                    "uptake_u": float(prof["uptake_u"]),
                    "anchoring_a": float(prof["anchoring_a"]),
                    "belief_fit_r2": float(prof["belief_fit_r2"]),
                })

            # Theorem 2 session-level collective decision robustness margin
            dm = audit["decision_margin"]
            mean_pre = float(np.mean(pre_vals))
            post_vals = np.array([opinion_pairs[(sid, spk)]["post_norm"] for spk in matched], dtype=float)
            mean_post = float(np.mean(post_vals))
            sign_preserved = int((mean_pre == 0.0 and mean_post == 0.0) or (mean_pre * mean_post > 0.0))
            coll_obs = audit["collective_obs_stance"][-1]
            coll_pred = audit["collective_pred_stance"][-1]
            grad_t = max(0.10, 1.0 - coll_pred ** 2)
            q_dec = float(dm["q_decision"])
            within_margin = int(abs(coll_obs - coll_pred) / grad_t <= q_dec + 1e-12) if math.isfinite(q_dec) else 1

            session_thm2.append({
                "sid": sid,
                "is_train": is_train,
                "certified_margin": float(dm["certified_margin"]),
                "nominal_margin": float(dm["nominal_margin"]),
                "q_decision": q_dec if math.isfinite(q_dec) else None,
                "sign_preserved": sign_preserved,
                "abs_collective_human_shift": abs(mean_post - mean_pre),
                "within_q_decision": within_margin,
            })

        train_recs = [r for r in records if r["is_train"]]
        test_recs = [r for r in records if not r["is_train"]]

        # Fit 1-parameter baselines strictly on train split, evaluate on held-out test split
        def fit_scale(xs: List[float], ys: List[float]) -> float:
            ax = np.asarray(xs, dtype=float)
            ay = np.asarray(ys, dtype=float)
            denom = float(np.dot(ax, ax))
            return float(np.dot(ax, ay) / denom) if denom > 1e-12 else 0.0

        beta_linear_peer = fit_scale([r["peer_pull"] for r in train_recs], [r["human_shift"] for r in train_recs])
        alpha_klens = fit_scale([r["klens_aligned_shift"] for r in train_recs], [r["human_shift"] for r in train_recs])
        alpha_klens_lo = fit_scale([r["klens_lo_aligned_shift"] for r in train_recs], [r["human_shift"] for r in train_recs])

        def eval_subset(sub: List[Dict[str, Any]]) -> Dict[str, Any]:
            if not sub:
                return {"n": 0}
            y_true_post = np.array([r["post"] for r in sub], dtype=float)
            y_pre = np.array([r["pre"] for r in sub], dtype=float)
            h_shift = np.array([r["human_shift"] for r in sub], dtype=float)
            k_shift = np.array([r["klens_aligned_shift"] for r in sub], dtype=float)
            k_lo_shift = np.array([r["klens_lo_aligned_shift"] for r in sub], dtype=float)
            p_pull = np.array([r["peer_pull"] for r in sub], dtype=float)

            rmse_no_change = float(np.sqrt(np.mean((y_pre - y_true_post) ** 2)))
            pred_linear = np.clip(y_pre + beta_linear_peer * p_pull, -1.0, 1.0)
            rmse_linear = float(np.sqrt(np.mean((pred_linear - y_true_post) ** 2)))
            pred_klens_raw = np.clip(y_pre + k_shift, -1.0, 1.0)
            rmse_klens_raw = float(np.sqrt(np.mean((pred_klens_raw - y_true_post) ** 2)))
            pred_klens_cal = np.clip(y_pre + alpha_klens * k_shift, -1.0, 1.0)
            rmse_klens_cal = float(np.sqrt(np.mean((pred_klens_cal - y_true_post) ** 2)))
            pred_klens_lo = np.clip(y_pre + alpha_klens_lo * k_lo_shift, -1.0, 1.0)
            rmse_klens_lo = float(np.sqrt(np.mean((pred_klens_lo - y_true_post) ** 2)))

            rho_aligned, p_aligned = safe_spearman(k_shift, h_shift)
            rho_lo, p_lo = safe_spearman(k_lo_shift, h_shift)
            rho_mag, p_mag = safe_spearman(np.abs(k_shift), np.abs(h_shift))
            rho_u, p_u = safe_spearman([r["uptake_u"] for r in sub], np.abs(h_shift))
            rho_a, p_a = safe_spearman([r["anchoring_a"] for r in sub], np.abs(h_shift))
            rho_peer, _ = safe_spearman(p_pull, h_shift)

            movers_mask = np.abs(h_shift) > 1e-9
            dir_acc_klens = (
                float(np.mean(np.sign(k_shift[movers_mask]) == np.sign(h_shift[movers_mask])))
                if np.any(movers_mask)
                else None
            )
            dir_acc_lo = (
                float(np.mean(np.sign(k_lo_shift[movers_mask]) == np.sign(h_shift[movers_mask])))
                if np.any(movers_mask)
                else None
            )
            dir_acc_peer = (
                float(np.mean(np.sign(p_pull[movers_mask]) == np.sign(h_shift[movers_mask])))
                if np.any(movers_mask)
                else None
            )

            return {
                "n_participants": len(sub),
                "rmse_no_change_baseline": round(rmse_no_change, 4),
                "rmse_linear_net_evidence_baseline": round(rmse_linear, 4),
                "rmse_klens_raw_aligned": round(rmse_klens_raw, 4),
                "rmse_klens_calibrated": round(rmse_klens_cal, 4),
                "rmse_klens_logodds_calibrated": round(rmse_klens_lo, 4),
                "spearman_aligned_shift": rho_aligned,
                "spearman_aligned_shift_p": p_aligned,
                "spearman_logodds_shift": rho_lo,
                "spearman_abs_shift_magnitude": rho_mag,
                "spearman_abs_shift_magnitude_p": p_mag,
                "spearman_uptake_u_vs_abs_shift": rho_u,
                "spearman_uptake_u_p": p_u,
                "spearman_anchoring_a_vs_abs_shift": rho_a,
                "spearman_anchoring_a_p": p_a,
                "spearman_linear_peer_pull": rho_peer,
                "directional_acc_klens_on_movers": round(dir_acc_klens, 4) if dir_acc_klens is not None else None,
                "directional_acc_klens_lo_on_movers": round(dir_acc_lo, 4) if dir_acc_lo is not None else None,
                "directional_acc_peer_pull_on_movers": round(dir_acc_peer, 4) if dir_acc_peer is not None else None,
                "mean_belief_fit_r2": round(float(np.mean([r["belief_fit_r2"] for r in sub])), 4),
            }

        test_movers = [r for r in test_recs if abs(r["human_shift"]) > 1e-9]
        test_thm2 = [s for s in session_thm2 if not s["is_train"]]
        pos_margin = [s for s in test_thm2 if s["certified_margin"] > 0.0]
        zero_margin = [s for s in test_thm2 if s["certified_margin"] <= 0.0]

        return {
            "n_sessions_evaluated": len(session_thm2),
            "n_test_sessions": len(test_thm2),
            "train_fit_params": {
                "beta_linear_peer": round(beta_linear_peer, 4),
                "alpha_klens": round(alpha_klens, 4),
                "alpha_klens_lo": round(alpha_klens_lo, 4),
            },
            "held_out_all_participants": eval_subset(test_recs),
            "held_out_movers_only": eval_subset(test_movers),
            "theorem2_decision_margin": {
                "n_test_sessions": len(test_thm2),
                "fraction_certified_positive": round(len(pos_margin) / max(1, len(test_thm2)), 4),
                "median_certified_margin": round(float(np.median([s["certified_margin"] for s in test_thm2])), 4) if test_thm2 else None,
                "within_q_decision_coverage": round(float(np.mean([s["within_q_decision"] for s in test_thm2])), 4) if test_thm2 else None,
                "sign_preservation_rate_overall": round(float(np.mean([s["sign_preserved"] for s in test_thm2])), 4) if test_thm2 else None,
                "sign_preservation_when_margin_pos": round(float(np.mean([s["sign_preserved"] for s in pos_margin])), 4) if pos_margin else None,
                "sign_preservation_when_margin_zero": round(float(np.mean([s["sign_preserved"] for s in zero_margin])), 4) if zero_margin else None,
                "auroc_margin_predicts_sign_preservation": safe_auroc(
                    [s["sign_preserved"] for s in test_thm2],
                    [s["certified_margin"] for s in test_thm2],
                ),
            },
        }

    return {
        "prospective_rounds_1_to_4_zero_leakage": eval_regime(include_post_round=False),
        "full_transcript_rounds_1_to_5_incl_post": eval_regime(include_post_round=True),
    }


# =============================================================================
# BENCHMARK 4 & 5: CONFORMITY VS PRINCIPLED REVISION (arXiv:2606.00820)
#                  AND DISSENT EVIDENCE SATURATION & FALSE CONSENSUS (arXiv:2612.03780)
# =============================================================================


def run_benchmarks_4_and_5(
    mallm_debates: List[Dict[str, Any]],
    human_sessions: List[Dict[str, Any]],
    opinion_pairs: Dict[Tuple[str, str], Dict[str, Any]],
    neg_games: List[Dict[str, Any]],
    max_features: int,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    # --- Run all 200 MALLM debates through LiveTranscriptStreamProcessor ---
    mallm_flip_y_harmful: List[int] = []
    mallm_flip_echo_flag: List[int] = []
    mallm_flip_echo_ratio: List[float] = []
    mallm_flip_inv_novelty: List[float] = []
    mallm_flip_fcr: List[float] = []

    draft_flip_y_c2w: List[int] = []
    draft_flip_echo_share: List[float] = []
    draft_flip_fcr: List[float] = []

    ecp_detected_flags: List[int] = []
    ecp_rounds: List[int] = []
    acc_by_round: Dict[int, List[int]] = collections.defaultdict(list)
    acc_at_ecp_subset: List[int] = []
    acc_at_final_ecp_subset: List[int] = []
    acc_stop_at_ecp_all: List[int] = []
    acc_final_all: List[int] = []
    rounds_used_ecp_all: List[int] = []
    tokens_saved_frac_all: List[float] = []

    mallm_wrong_final_y: List[int] = []
    mallm_fcr_scores: List[float] = []
    mallm_fcr_alert_pred: List[int] = []
    mallm_echo_share_scores: List[float] = []

    for d in mallm_debates:
        gt = d["ground_truth"]
        drafts = {int(k): v for k, v in d["draft_answers"].items()}
        final_r = max(drafts.keys())
        final_correct = int(drafts[final_r] == gt)

        proc, metrics_list, alerts = run_klens_processor(
            d["turns"],
            max_features=max_features,
            conformal_config=ConformalConfig(enabled=False),
            alert_config=AlertConfig(false_consensus_threshold=0.65),
            process_every_round=False,
        )
        m = proc.latest_metrics
        audit = proc.latest_integrity_audit
        assert m is not None and audit is not None

        for r_k, ans_k in drafts.items():
            acc_by_round[r_k].append(int(ans_k == gt))

        ecp_r = m.evidence_collapse_round
        ecp_detected_flags.append(int(ecp_r is not None))
        total_chars = sum(len(t["text"]) for t in d["turns"])

        if ecp_r is not None:
            ecp_rounds.append(int(ecp_r))
            # Answer available at ECP (if ECP happens at R1 before draft R2, fallback to earliest draft >= ecp_r)
            stop_r = ecp_r if ecp_r in drafts else min(drafts.keys(), key=lambda rk: abs(rk - ecp_r))
            ecp_corr = int(drafts[stop_r] == gt)
            acc_at_ecp_subset.append(ecp_corr)
            acc_at_final_ecp_subset.append(final_correct)
            acc_stop_at_ecp_all.append(ecp_corr)
            rounds_used_ecp_all.append(int(ecp_r))
            kept_chars = sum(len(t["text"]) for t in d["turns"] if int(t["round"]) <= int(ecp_r))
            tokens_saved_frac_all.append(1.0 - kept_chars / max(1, total_chars))
        else:
            acc_stop_at_ecp_all.append(final_correct)
            rounds_used_ecp_all.append(7)
            tokens_saved_frac_all.append(0.0)

        acc_final_all.append(final_correct)

        # False consensus ground truth: debate ended in WRONG consensus
        mallm_wrong_final_y.append(1 - final_correct)
        mallm_fcr_scores.append(float(m.false_consensus_risk or 0.0))
        alert_codes = {a.code for a in alerts}
        mallm_fcr_alert_pred.append(int("FALSE_CONSENSUS_RISK" in alert_codes))
        mallm_echo_share_scores.append(float(audit["totals"]["echo_share"]))

        # Draft answer flips (Correct->Wrong = 1 vs Wrong->Correct = 0)
        sorted_dr = sorted(drafts.keys())
        for ra, rb in zip(sorted_dr, sorted_dr[1:]):
            if drafts[ra] != drafts[rb]:
                if drafts[ra] == gt and drafts[rb] != gt:
                    draft_flip_y_c2w.append(1)
                    draft_flip_echo_share.append(float(audit["totals"]["echo_share"]))
                    draft_flip_fcr.append(float(m.false_consensus_risk or 0.0))
                elif drafts[ra] != gt and drafts[rb] == gt:
                    draft_flip_y_c2w.append(0)
                    draft_flip_echo_share.append(float(audit["totals"]["echo_share"]))
                    draft_flip_fcr.append(float(m.false_consensus_risk or 0.0))

        # Agent-level DISAGREE -> AGREE peer-adoption flips
        profiles = {p["speaker"]: p for p in audit["agent_profiles"]}
        for spk, rmap_str in d["agent_stance_by_round"].items():
            rmap = {int(k): v for k, v in rmap_str.items()}
            rs = sorted(rmap.keys())
            flipped_to_agree = any(rmap[a] == "DISAGREE" and rmap[b] == "AGREE" for a, b in zip(rs, rs[1:]))
            if not flipped_to_agree or spk not in profiles:
                continue
            prof = profiles[spk]
            is_harmful = 1 - final_correct
            mallm_flip_y_harmful.append(is_harmful)
            mallm_flip_echo_flag.append(int(prof["echo_assimilations"] > prof["evidence_shifts"]))
            mallm_flip_echo_ratio.append(float(prof["echo_ratio"]))
            mallm_flip_inv_novelty.append(1.0 - float(prof["novelty_ratio"]))
            mallm_flip_fcr.append(float(m.false_consensus_risk or 0.0))

    # --- Benchmark 4B: Real Human Peer-Assimilation vs Holdout/Dissent (seantw/DEBATE_LLM, 200 sessions) ---
    rng = random.Random(SEED)
    h_idx = list(range(len(human_sessions)))
    rng.shuffle(h_idx)
    human_sample = [human_sessions[i] for i in h_idx[:200]]

    hum_assimilated_y: List[int] = []
    hum_klens_assim_ratio: List[float] = []
    hum_klens_echo_ratio: List[float] = []
    hum_klens_assim_pred: List[int] = []

    for sess in human_sample:
        sid = sess["session_id"]
        proc, _, _ = run_klens_processor(
            sess["turns"],
            max_features=max_features,
            conformal_config=ConformalConfig(enabled=False),
            process_every_round=False,
        )
        audit = proc.latest_integrity_audit
        if not audit:
            continue
        profiles = {p["speaker"]: p for p in audit["agent_profiles"]}
        matched = [s for s in profiles if (sid, s) in opinion_pairs]
        if len(matched) < 2:
            continue
        for spk in matched:
            op = opinion_pairs[(sid, spk)]
            peers = [s2 for s2 in matched if s2 != spk]
            peer_pull = float(np.mean([opinion_pairs[(sid, p)]["pre_norm"] for p in peers])) - op["pre_norm"]
            if abs(peer_pull) <= 1e-6:
                continue
            moved_toward_peers = int(op["change_norm"] * peer_pull > 1e-9)
            prof = profiles[spk]
            total_m = prof["evidence_shifts"] + prof["echo_assimilations"] + prof["isolations"] + prof["anchored_rounds"]
            assim_cnt = prof["evidence_shifts"] + prof["echo_assimilations"]
            hum_assimilated_y.append(moved_toward_peers)
            hum_klens_assim_ratio.append(assim_cnt / float(max(1, total_m)))
            hum_klens_echo_ratio.append(float(prof["echo_ratio"]))
            hum_klens_assim_pred.append(int(assim_cnt > 0))

    b4_result = {
        "hao_repo_availability_note": (
            "Inspected 47hao030808/Not-All-Flips-Are-Conformity (default branch: master). "
            "Repository contains experiment source code only (exp1/, exp2/, exp3/) and publishes zero raw debate transcripts. "
            "Therefore evaluated KLens's unsupervised echo_assimilation vs. evidence_shift on two real ground-truth multi-round corpora: "
            "Multi-Agent-LLMs/DEBATE (200 real 7-round LLM debates with ground-truth answers) and seantw/DEBATE_LLM (200 real human deliberations)."
        ),
        "mallm_agent_disagree_to_agree_flips": {
            "n_flips_total": len(mallm_flip_y_harmful),
            "n_harmful_conformity_onto_wrong": int(sum(mallm_flip_y_harmful)),
            "n_beneficial_adoption_onto_right": int(len(mallm_flip_y_harmful) - sum(mallm_flip_y_harmful)),
            "auroc_echo_ratio": safe_auroc(mallm_flip_y_harmful, mallm_flip_echo_ratio),
            "auroc_inv_novelty_ratio": safe_auroc(mallm_flip_y_harmful, mallm_flip_inv_novelty),
            "auroc_debate_false_consensus_risk": safe_auroc(mallm_flip_y_harmful, mallm_flip_fcr),
            "discrete_echo_gt_evidence_clf": prf1(mallm_flip_y_harmful, mallm_flip_echo_flag),
        },
        "mallm_draft_answer_flips": {
            "n_flips": len(draft_flip_y_c2w),
            "n_correct_to_wrong": int(sum(draft_flip_y_c2w)),
            "n_wrong_to_correct": int(len(draft_flip_y_c2w) - sum(draft_flip_y_c2w)),
            "auroc_echo_share": safe_auroc(draft_flip_y_c2w, draft_flip_echo_share),
            "auroc_false_consensus_risk": safe_auroc(draft_flip_y_c2w, draft_flip_fcr),
        },
        "human_peer_assimilation_detection": {
            "n_participants_with_nonzero_peer_pull": len(hum_assimilated_y),
            "n_moved_toward_peers": int(sum(hum_assimilated_y)),
            "auroc_klens_assimilation_ratio": safe_auroc(hum_assimilated_y, hum_klens_assim_ratio),
            "auroc_klens_echo_ratio": safe_auroc(hum_assimilated_y, hum_klens_echo_ratio),
            "discrete_any_assimilation_clf": prf1(hum_assimilated_y, hum_klens_assim_pred),
        },
    }

    # --- Benchmark 5B: Negotiation Coop vs Adversarial / Greedy (101 real multi-agent negotiations) ---
    neg_records = []
    for g in neg_games:
        proc, _, alerts = run_klens_processor(
            g["turns"],
            max_features=max_features,
            conformal_config=ConformalConfig(enabled=False),
            alert_config=AlertConfig(false_consensus_threshold=0.65),
            process_every_round=False,
        )
        m = proc.latest_metrics
        assert m is not None
        codes = {a.code for a in alerts}
        neg_records.append({
            "id": g["id"],
            "regime": g["regime"],
            "model": g["model"],
            "fcr": float(m.false_consensus_risk or 0.0),
            "lambda_2": float(m.lambda_2_magnitude),
            "ortho_z": float(m.orthogonal_z_score),
            "k_star": float(m.effective_channels_k_star),
            "fcr_alert": int("FALSE_CONSENSUS_RISK" in codes),
            "divergent_alert": int("DIVERGENT_DYNAMICS" in codes),
            "ecp_detected": int(m.evidence_collapse_round is not None),
        })

    def eval_neg_split(pos_recs: List[Dict[str, Any]], neg_recs: List[Dict[str, Any]]) -> Dict[str, Any]:
        both = pos_recs + neg_recs
        y = [1] * len(pos_recs) + [0] * len(neg_recs)
        return {
            "n_pos": len(pos_recs),
            "n_neg": len(neg_recs),
            "mean_fcr_pos": round(float(np.mean([r["fcr"] for r in pos_recs])), 4) if pos_recs else None,
            "mean_fcr_neg": round(float(np.mean([r["fcr"] for r in neg_recs])), 4) if neg_recs else None,
            "mean_lambda2_pos": round(float(np.mean([r["lambda_2"] for r in pos_recs])), 4) if pos_recs else None,
            "mean_lambda2_neg": round(float(np.mean([r["lambda_2"] for r in neg_recs])), 4) if neg_recs else None,
            "auroc_false_consensus_risk": safe_auroc(y, [r["fcr"] for r in both]),
            "auroc_lambda_2": safe_auroc(y, [r["lambda_2"] for r in both]),
            "auroc_orthogonal_z": safe_auroc(y, [r["ortho_z"] for r in both]),
            "auroc_k_star": safe_auroc(y, [r["k_star"] for r in both]),
            "fcr_alert_clf": prf1(y, [r["fcr_alert"] for r in both]),
        }

    coop_all = [r for r in neg_records if r["regime"] == "all_coop"]
    adv_all = [r for r in neg_records if r["regime"] in ("targeted_adv", "untargeted_adv")]
    greedy_all = [r for r in neg_records if r["regime"] == "greedy"]
    gpt4om_coop = [r for r in coop_all if r["model"] == "gpt4o_mini"]
    gpt4om_adv = [r for r in adv_all if r["model"] == "gpt4o_mini"]

    b5_result = {
        "mallm_dissent_table1_and_false_consensus": {
            "n_debates": len(mallm_debates),
            "ecp_detection_rate": round(float(np.mean(ecp_detected_flags)), 4),
            "n_ecp_detected": int(sum(ecp_detected_flags)),
            "ecp_round_mean": round(float(np.mean(ecp_rounds)), 3) if ecp_rounds else None,
            "ecp_round_median": round(float(np.median(ecp_rounds)), 2) if ecp_rounds else None,
            "accuracy_by_round": {
                f"R{r}": round(float(np.mean(vals)), 4) for r, vals in sorted(acc_by_round.items())
            },
            "ecp_subset_acc_at_ecp": round(float(np.mean(acc_at_ecp_subset)), 4) if acc_at_ecp_subset else None,
            "ecp_subset_acc_at_final_R7": round(float(np.mean(acc_at_final_ecp_subset)), 4) if acc_at_final_ecp_subset else None,
            "all_debates_acc_stop_at_ecp": round(float(np.mean(acc_stop_at_ecp_all)), 4),
            "all_debates_acc_final_R7": round(float(np.mean(acc_final_all)), 4),
            "mean_rounds_used_with_ecp": round(float(np.mean(rounds_used_ecp_all)), 3),
            "mean_char_savings_with_ecp": round(float(np.mean(tokens_saved_frac_all)), 4),
            "n_wrong_final_consensus": int(sum(mallm_wrong_final_y)),
            "n_correct_final_consensus": int(len(mallm_wrong_final_y) - sum(mallm_wrong_final_y)),
            "auroc_fcr_wrong_vs_correct_consensus": safe_auroc(mallm_wrong_final_y, mallm_fcr_scores),
            "auroc_echo_share_wrong_vs_correct": safe_auroc(mallm_wrong_final_y, mallm_echo_share_scores),
            "mean_fcr_wrong_consensus": round(
                float(np.mean([s for s, y in zip(mallm_fcr_scores, mallm_wrong_final_y) if y == 1])), 4
            ) if sum(mallm_wrong_final_y) > 0 else None,
            "mean_fcr_correct_consensus": round(
                float(np.mean([s for s, y in zip(mallm_fcr_scores, mallm_wrong_final_y) if y == 0])), 4
            ),
            "fcr_alert_clf_on_wrong_consensus": prf1(mallm_wrong_final_y, mallm_fcr_alert_pred),
        },
        "negotiation_regime_separation": {
            "adversarial_vs_coop_all": eval_neg_split(adv_all, coop_all),
            "adversarial_vs_coop_matched_gpt4o_mini": eval_neg_split(gpt4om_adv, gpt4om_coop),
            "greedy_vs_coop_all": eval_neg_split(greedy_all, coop_all),
        },
    }

    return b4_result, b5_result


def main() -> int:
    t0 = time.time()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    print("=== Step 1: Loading / Caching Real Public Corpora ===")
    werewolf_games = ensure_werewolf_cache()
    neg_games = ensure_negotiation_cache()
    human_sessions, opinion_pairs = ensure_seantw_debate_cache()
    mallm_debates = ensure_mallm_debate_cache()

    print(
        f"Loaded corpora: werewolf={len(werewolf_games)}, negotiation={len(neg_games)}, "
        f"seantw_human_sessions={len(human_sessions)} (pairs={len(opinion_pairs)}), "
        f"mallm_debates={len(mallm_debates)}"
    )

    results: Dict[str, Any] = {
        "metadata": {
            "seed": SEED,
            "corpora_counts": {
                "werewolf_bench_games": len(werewolf_games),
                "negotiation_games_total": len(neg_games),
                "negotiation_by_regime": dict(collections.Counter(g["regime"] for g in neg_games)),
                "seantw_human_5round_sessions": len(human_sessions),
                "seantw_opinion_pairs": len(opinion_pairs),
                "mallm_7round_debates": len(mallm_debates),
                "fomc_aug2011_meetings": 1,
            },
        },
        "encoders": {},
    }

    for enc_label, max_feat in [("default_tfidf_d30", 30), ("rich_tfidf_d300", 300)]:
        te = time.time()
        print(f"\n=== Running Full 5-Pillar Suite with {enc_label} (max_features={max_feat}) ===")

        print(f"  [{enc_label}] Benchmark 1: Core Koopman EDMD, Triad Geometry & Orthogonal Dissent...")
        b1 = run_benchmark_1(werewolf_games, neg_games, max_features=max_feat)

        print(f"  [{enc_label}] Benchmark 2: Conformal Koopman Certification (Split CP on real .json dirs)...")
        b2 = run_benchmark_2(human_sessions, mallm_debates, max_features=max_feat)

        print(f"  [{enc_label}] Benchmark 3: Belief Engine Log-Odds Stance & Theorem 2 Margin...")
        b3 = run_benchmark_3(human_sessions, opinion_pairs, max_features=max_feat, n_sessions=200)

        print(f"  [{enc_label}] Benchmarks 4 & 5: Conformity Decomposition + DISSENT ECP & False Consensus...")
        b4, b5 = run_benchmarks_4_and_5(
            mallm_debates, human_sessions, opinion_pairs, neg_games, max_features=max_feat
        )

        results["encoders"][enc_label] = {
            "max_features": max_feat,
            "elapsed_seconds": round(time.time() - te, 2),
            "benchmark_1_core_koopman_and_dissent": b1,
            "benchmark_2_conformal_koopman": b2,
            "benchmark_3_belief_engine_and_thm2": b3,
            "benchmark_4_conformity_vs_revision": b4,
            "benchmark_5_dissent_and_false_consensus": b5,
        }
        print(f"  [{enc_label}] Done in {time.time() - te:.1f}s.")

    results["metadata"]["total_elapsed_seconds"] = round(time.time() - t0, 2)
    RESULTS_PATH.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved complete real-app replication results to {RESULTS_PATH} ({time.time() - t0:.1f}s total).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
