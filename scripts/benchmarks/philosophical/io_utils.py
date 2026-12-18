from __future__ import annotations

import os
import re
import subprocess
import urllib.request
from typing import Any, Dict, List, Tuple

USER_AGENT = "KLensResearchBenchmark/1.0 (https://github.com/newtesterdood/KLens; academic-discourse-benchmark) python-urllib/3"


def fetch_cached(raw_dir: str, url: str, rel_path: str, binary: bool = False, timeout: int = 30) -> str:
    full_path = os.path.join(raw_dir, rel_path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    if not os.path.exists(full_path) or os.path.getsize(full_path) == 0:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
        with open(full_path, "wb") as fh:
            fh.write(data)
    if binary:
        return full_path
    with open(full_path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def pdftotext_raw(pdf_path: str) -> str:
    """Extract PDF content-stream reading order (`-raw`) so 2-column editions do not scramble."""
    txt_path = pdf_path + ".raw.txt"
    if not os.path.exists(txt_path) or os.path.getsize(txt_path) == 0:
        subprocess.run(["pdftotext", "-raw", pdf_path, txt_path], check=True)
    with open(txt_path, "r", encoding="utf-8", errors="replace") as fh:
        raw = fh.read()
    return re.sub(r"([A-Za-z])-\n([a-z])", r"\1\2", raw)


def clean_ws(s: str) -> str:
    return " ".join(s.split())


def pack_exchange_rounds(
    raw_turns: List[Dict[str, Any]],
    min_round_chars: int = 240,
    max_rounds: int = 80,
) -> Tuple[List[Dict[str, Any]], List[int]]:
    if not raw_turns:
        return [], []
    rounds_list: List[Dict[str, Any]] = []
    cur_speakers: Dict[str, List[str]] = {}
    cur_chars = 0
    cur_section = raw_turns[0].get("section", "")
    sec_bounds: List[int] = []

    def flush() -> None:
        nonlocal cur_speakers, cur_chars
        if cur_speakers:
            rounds_list.append({"section": cur_section, "by_speaker": dict(cur_speakers)})
            cur_speakers = {}
            cur_chars = 0

    for t in raw_turns:
        spk = t["speaker"]
        txt = clean_ws(t["text"])
        if not txt:
            continue
        sec = t.get("section", cur_section)
        sec_changed = bool(sec and cur_section and sec != cur_section)
        if sec_changed and cur_chars >= min_round_chars // 2:
            flush()
            cur_section = sec
            sec_bounds.append(len(rounds_list))
        elif spk in cur_speakers and cur_chars >= min_round_chars:
            flush()
            cur_section = sec
        cur_speakers.setdefault(spk, []).append(txt)
        cur_chars += len(txt)
    flush()

    if len(rounds_list) > max_rounds:
        stride = (len(rounds_list) + max_rounds - 1) // max_rounds
        merged: List[Dict[str, Any]] = []
        new_bounds: List[int] = []
        old_bound_set = set(sec_bounds)
        for i in range(0, len(rounds_list), stride):
            chunk = rounds_list[i : i + stride]
            comb: Dict[str, List[str]] = {}
            if any((i + k) in old_bound_set for k in range(len(chunk))) and merged:
                new_bounds.append(len(merged))
            for item in chunk:
                for spk, segs in item["by_speaker"].items():
                    comb.setdefault(spk, []).extend(segs)
            merged.append({"section": chunk[0]["section"], "by_speaker": comb})
        rounds_list = merged
        sec_bounds = sorted(set(new_bounds))

    turns_out: List[Dict[str, Any]] = []
    for r_idx, r_obj in enumerate(rounds_list, 1):
        for spk, segs in r_obj["by_speaker"].items():
            turns_out.append({
                "round": r_idx,
                "speaker": spk,
                "text": " ".join(segs),
                "section": r_obj["section"],
            })
    return turns_out, sec_bounds
