from __future__ import annotations

import argparse
import collections
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional, Tuple

from scripts.benchmarks.common import DEFAULT_PHILOSOPHICAL_DIR, resolve_output_dir
from scripts.benchmarks.philosophical.io_utils import (
    clean_ws,
    fetch_cached,
    pack_exchange_rounds,
    pdftotext_raw,
)

PLATO_META: Dict[str, Dict[str, Any]] = {
    "tlg001": {"work": "Euthyphro", "outcome": "aporia", "jowett_id": 1642, "prop_a": "Piety has an objective essence independent of whether the gods love it.", "prop_b": "Piety is defined purely as whatever is loved and approved by the gods."},
    "tlg003": {"work": "Crito", "outcome": "concession", "jowett_id": 1657, "prop_a": "A citizen must obey the laws of the state even when condemned unjustly, rather than return wrong for wrong.", "prop_b": "Escaping an unjust sentence is morally justified to preserve life and fulfill obligations to family and friends."},
    "tlg005": {"work": "Cratylus", "outcome": "position_refinement", "jowett_id": 1616, "prop_a": "Names possess natural correctness grounded in the true nature of the things they signify.", "prop_b": "Names are purely arbitrary products of social convention and agreement."},
    "tlg006": {"work": "Theaetetus", "outcome": "aporia", "jowett_id": 1726, "prop_a": "Knowledge is reducible to sense perception or true judgment.", "prop_b": "Knowledge cannot be reduced to perception or mere true belief without an adequate account."},
    "tlg007": {"work": "Sophist", "outcome": "synthesis", "jowett_id": 1735, "prop_a": "Non-being and falsehood cannot coherently exist or be spoken of.", "prop_b": "Falsehood and non-being exist coherently as difference within the interweaving of forms."},
    "tlg008": {"work": "Statesman", "outcome": "synthesis", "jowett_id": 1738, "prop_a": "True political rule is an expert art of weaving citizens that transcends rigid written statutes.", "prop_b": "Political governance must be strictly constrained by fixed written laws rather than discretionary expertise."},
    "tlg010": {"work": "Philebus", "outcome": "synthesis", "jowett_id": 1744, "prop_a": "Pleasure is the highest good for all living beings.", "prop_b": "Reason, intellect, and measured harmony constitute a higher good than pure pleasure."},
    "tlg011": {"work": "Symposium", "outcome": "synthesis", "jowett_id": None, "prop_a": "Love is primarily a desire for earthly beauty, honor, and interpersonal fulfillment.", "prop_b": "True love is an ascent from particular physical beauty toward eternal immutable Beauty itself."},
    "tlg012": {"work": "Phaedrus", "outcome": "position_refinement", "jowett_id": 1636, "prop_a": "Rhetoric succeeds through persuasive appearances and calculated non-lover detachment.", "prop_b": "True rhetoric requires philosophical dialectic grounded in knowledge of truth and the soul."},
    "tlg013": {"work": "Alcibiades 1", "outcome": "concession", "jowett_id": 1676, "prop_a": "Natural talent and political ambition suffice to advise and rule the city.", "prop_b": "One must first know oneself and care for the soul's justice before governing others."},
    "tlg014": {"work": "Alcibiades 2", "outcome": "concession", "jowett_id": 1677, "prop_a": "Praying directly for specific goods like power or wealth reliably benefits the petitioner.", "prop_b": "Without knowledge of what is truly best, praying for specific outcomes risks self-harm."},
    "tlg015": {"work": "Hipparchus", "outcome": "aporia", "jowett_id": None, "prop_a": "Love of gain is always shameful and dishonest.", "prop_b": "All rational people desire genuine good and benefit, making profit-seeking inherently praiseworthy."},
    "tlg017": {"work": "Theages", "outcome": "unresolved", "jowett_id": None, "prop_a": "Political wisdom can be reliably taught by conventional sophists and statesmen.", "prop_b": "Philosophical improvement depends on divine guidance and character rather than technical instruction."},
    "tlg019": {"work": "Laches", "outcome": "aporia", "jowett_id": 1584, "prop_a": "Courage is simply steadfast endurance in battle or standing one's ground.", "prop_b": "Courage requires wise knowledge of what is truly to be feared and hoped across all of life."},
    "tlg020": {"work": "Lysis", "outcome": "aporia", "jowett_id": None, "prop_a": "Friendship arises strictly from likeness or utility between individuals.", "prop_b": "Neither mere likeness nor mere opposition explains true friendship, leaving its essence unresolved."},
    "tlg021": {"work": "Euthydemus", "outcome": "unresolved", "jowett_id": None, "prop_a": "Eristic verbal refutation demonstrates supreme philosophical skill and teaches virtue.", "prop_b": "Genuine philosophy seeks truth and care of the soul rather than sophistic verbal traps."},
    "tlg022": {"work": "Protagoras", "outcome": "aporia", "jowett_id": None, "prop_a": "Virtue is a teachable civic art composed of distinct parts imparted by sophists and society.", "prop_b": "All virtues form a single unified knowledge whose teachability remains paradoxical."},
    "tlg023": {"work": "Gorgias", "outcome": "hardening", "jowett_id": 1672, "prop_a": "Rhetoric and unchecked power allow the strong to satisfy their desires and live best.", "prop_b": "Doing injustice is worse than suffering it, and philosophical justice is essential for a good life."},
    "tlg024": {"work": "Meno", "outcome": "aporia", "jowett_id": 1643, "prop_a": "Virtue is a form of knowledge that can be systematically taught.", "prop_b": "Virtue has no reliable teachers and arrives through true opinion by divine dispensation rather than instruction."},
    "tlg025": {"work": "Hippias Major", "outcome": "aporia", "jowett_id": None, "prop_a": "The fine and beautiful can be defined through concrete examples, appropriateness, or pleasant utility.", "prop_b": "Every proposed sensory or utilitarian definition fails to capture the essence of beauty itself."},
    "tlg026": {"work": "Hippias Minor", "outcome": "aporia", "jowett_id": None, "prop_a": "An honest person who errs unintentionally is morally superior to a deliberate deceiver.", "prop_b": "On the craft analogy, one who errs voluntarily demonstrates greater capability than one who errs involuntarily."},
    "tlg027": {"work": "Ion", "outcome": "concession", "jowett_id": 1635, "prop_a": "Rhapsodic interpretation of Homer is a rigorous technical craft and body of knowledge.", "prop_b": "Poetic performance stems from divine inspiration rather than systematic technical expertise."},
    "tlg028": {"work": "Menexenus", "outcome": "none", "jowett_id": None, "prop_a": "Civic funeral oratory truthfully honors Athens' noble history and ideals.", "prop_b": "Patriotic funeral speeches are formulaic rhetorical flattery detached from historical reality."},
    "tlg031": {"work": "Timaeus", "outcome": "synthesis", "jowett_id": 1572, "prop_a": "The cosmos is the product of rational divine craftsmanship ordering matter toward mathematical goodness.", "prop_b": "Natural phenomena arise purely from blind material necessity without teleological order."},
    "tlg032": {"work": "Critias", "outcome": "unresolved", "jowett_id": None, "prop_a": "Ancient Athens embodied harmonious constitutional virtue overcoming imperial hubris.", "prop_b": "Atlantis' material abundance and maritime empire represented superior civilization."},
    "tlg033": {"work": "Minos", "outcome": "position_refinement", "jowett_id": None, "prop_a": "Law is simply whatever decree a city formally enacts.", "prop_b": "True law is the discovery of objective moral reality, not arbitrary legislation."},
    "tlg034": {"work": "Laws", "outcome": "synthesis", "jowett_id": 1750, "prop_a": "Laws should aim primarily at military victory and austere discipline.", "prop_b": "Good legislation must cultivate complete virtue, rational persuasion, and balanced constitutional order."},
    "tlg035": {"work": "Epinomis", "outcome": "synthesis", "jowett_id": None, "prop_a": "Practical arts and conventional civic training suffice for supreme human wisdom.", "prop_b": "Mathematical astronomy and contemplation of cosmic order constitute the highest wisdom."},
}

PLATO_EXCLUDED = {
    "tlg002": ("Apology", "forensic_monologue", "Continuous courtroom defense speech with 0 tagged multi-party dialogue turns in Perseus XML."),
    "tlg004": ("Phaedo", "narrated_frame_untagged", "Narrated dialogue; Perseus XML only tags outer frame (#Echecrates, #Phaedo), leaving inner speakers untagged."),
    "tlg009": ("Parmenides", "narrated_frame_untagged", "Narrated dialogue; Perseus XML only tags frame narrator spelling variants (#Cephalos/#Cephalus)."),
    "tlg016": ("Lovers", "narrated_frame_untagged", "Perseus XML contains 0 <said> speaker tags."),
    "tlg018": ("Charmides", "narrated_frame_untagged", "Narrated dialogue; Perseus XML tags only #Socrates (N=1 unique speaker)."),
    "tlg029": ("Cleitophon", "insufficient_turns", "Fragmentary 7-turn work; insufficient substantive rounds (T < 4)."),
    "tlg030": ("Republic", "narrated_frame_untagged", "Narrated dialogue; Perseus XML tags only #Socrates (N=1), leaving inner speakers untagged."),
    "tlg036": ("Letters", "epistles_not_dialogue", "Collection of 13 one-way letters with 0 dialogue <said> tags."),
}

PLATO_SPK_NORM = {
    "ATHENIAN STRANGER": "Athenian",
    "ATHENIAN": "Athenian",
    "CLEINIAS": "Clinias",
    "CLINIAS": "Clinias",
    "MEGILLUS": "Megillus",
    "YOUNG SOCRATES": "Younger Socrates",
    "YOUNGER SOCRATES": "Younger Socrates",
    "BOY": "Meno's Boy",
    "MENO'S BOY": "Meno's Boy",
    "ELEATIC STRANGER": "Stranger",
    "STRANGER": "Stranger",
    "SOCRATES": "Socrates",
    "EUTHYPHRO": "Euthyphro",
    "CRITO": "Crito",
    "CRATYLUS": "Cratylus",
    "HERMOGENES": "Hermogenes",
    "THEAETETUS": "Theaetetus",
    "THEODORUS": "Theodorus",
    "EUCLID": "Eucleides",
    "EUCLEIDES": "Eucleides",
    "TERPSION": "Terpsion",
    "PHILEBUS": "Philebus",
    "PROTARCHUS": "Protarchus",
    "PHAEDRUS": "Phaedrus",
    "ALCIBIADES": "Alcibiades",
    "LACHES": "Laches",
    "NICIAS": "Nicias",
    "LYSIMACHUS": "Lysimachus",
    "MELESIAS": "Melesias",
    "GORGIAS": "Gorgias",
    "CALLICLES": "Callicles",
    "POLUS": "Polus",
    "CHAEREPHON": "Chaerephon",
    "MENO": "Meno",
    "ANYTUS": "Anytus",
    "ION": "Ion",
    "TIMAEUS": "Timaeus",
    "CRITIAS": "Critias",
    "HERMOCRATES": "Hermocrates",
}


def norm_plato_spk(raw: str) -> str:
    s = raw.strip().lstrip("#")
    if " #" in s:
        s = s.split(" #")[0].strip()
    return PLATO_SPK_NORM.get(s.upper(), s)


def parse_perseus_plato_xml(xml_text: str) -> Tuple[List[Dict[str, Any]], str]:
    root = ET.fromstring(xml_text)
    ns = (root.tag.split("}")[0] + "}") if root.tag.startswith("{") else ""
    trans_el = root.find(f".//{ns}editor[@role='translator']")
    if trans_el is None:
        trans_el = root.find(f".//{ns}editor")
    translator = clean_ws("".join(trans_el.itertext())) if trans_el is not None else "Loeb Classical Library"

    turns: List[Dict[str, Any]] = []
    cur_sec = ""
    buf_spk: Optional[str] = None
    buf_parts: List[str] = []

    def flush_buf() -> None:
        nonlocal buf_parts
        if buf_spk and buf_parts:
            txt = clean_ws("".join(buf_parts))
            if txt:
                turns.append({"speaker": buf_spk, "text": txt, "section": cur_sec})
        buf_parts = []

    def emit_text(spk: Optional[str], text: Optional[str]) -> None:
        nonlocal buf_spk
        if not spk or not text:
            return
        if buf_spk != spk:
            flush_buf()
            buf_spk = spk
        buf_parts.append(text)

    def walk(el: ET.Element, active_who: Optional[str] = None) -> None:
        nonlocal cur_sec
        tag = el.tag.replace(ns, "")
        if tag == "note":
            return
        if tag == "milestone" and el.attrib.get("unit") == "section":
            new_sec = el.attrib.get("n", cur_sec)
            if new_sec != cur_sec:
                flush_buf()
                cur_sec = new_sec
        eff_who = active_who
        if tag == "said" and "who" in el.attrib and el.attrib["who"].strip():
            eff_who = norm_plato_spk(el.attrib["who"])
            if eff_who != buf_spk:
                flush_buf()
        emit_text(eff_who, el.text)
        for child in el:
            walk(child, eff_who)
            emit_text(eff_who, child.tail)
        if tag == "said" and eff_who != active_who:
            flush_buf()

    body = root.find(f".//{ns}body")
    if body is not None:
        walk(body)
    flush_buf()
    return turns, translator


def parse_jowett_gutenberg(txt: str, valid_speakers: set[str]) -> List[Dict[str, Any]]:
    m_end = re.search(r"\*\*\*\s*END OF THE PROJECT GUTENBERG", txt)
    if m_end:
        txt = txt[: m_end.start()]
    pat = re.compile(r"(?m)^([A-Z][A-Z\s'\-]{1,22}):\s*(.*)$")
    matches = list(pat.finditer(txt))
    turns: List[Dict[str, Any]] = []
    valid_norm = {norm_plato_spk(s) for s in valid_speakers}
    skip = {"SCENE", "PERSONS OF THE DIALOGUE", "INTRODUCTION", "NOTE", "TRANSLATOR", "START", "BOOK", "PART", "APPENDIX"}
    for idx, m in enumerate(matches):
        raw_spk = m.group(1).strip()
        if raw_spk in skip:
            continue
        spk = norm_plato_spk(raw_spk)
        if valid_norm and spk not in valid_norm:
            continue
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(txt)
        body = re.sub(r"(?m)^BOOK\s+[IVX]+.*$", "", txt[m.start(2) : end])
        body_clean = clean_ws(body)
        if body_clean:
            turns.append({"speaker": spk, "text": body_clean, "section": ""})
    return turns


def ingest_plato(raw_dir: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    tree = json.loads(fetch_cached(
        raw_dir,
        "https://api.github.com/repos/PerseusDL/canonical-greekLit/git/trees/master?recursive=1",
        "plato/perseus_tree.json",
    ))["tree"]
    eng_paths = {
        t["path"].split("/")[2]: t["path"]
        for t in tree
        if t["path"].startswith("data/tlg0059/") and "eng" in t["path"].split("/")[-1] and t["path"].endswith(".xml")
    }

    traces: List[Dict[str, Any]] = []
    exclusions: List[Dict[str, Any]] = [
        {"cohort": "plato_dialogues", "raw_id": f"perseus::{code}::{work}", "category": cat, "reason": reason}
        for code, (work, cat, reason) in sorted(PLATO_EXCLUDED.items())
    ]

    for code, meta in sorted(PLATO_META.items()):
        p = eng_paths.get(code)
        if not p:
            exclusions.append({"cohort": "plato_dialogues", "raw_id": code, "category": "missing_xml", "reason": "Not found in Perseus tree"})
            continue
        url = f"https://raw.githubusercontent.com/PerseusDL/canonical-greekLit/master/{p}"
        xml = fetch_cached(raw_dir, url, f"plato/perseus_{code}.xml")
        raw_turns, translator = parse_perseus_plato_xml(xml)
        turns, sec_bounds = pack_exchange_rounds(raw_turns, min_round_chars=260, max_rounds=70)
        spks = sorted({t["speaker"] for t in turns})
        rds = sorted({t["round"] for t in turns})
        if len(rds) < 4 or len(spks) < 2:
            exclusions.append({
                "cohort": "plato_dialogues",
                "raw_id": f"perseus::{code}::{meta['work']}",
                "category": "insufficient_dimensions",
                "reason": f"After round packing, T={len(rds)}, N={len(spks)} (need T>=4, N>=2).",
            })
            continue

        slug = re.sub(r"[^a-z0-9]+", "_", meta["work"].lower()).strip("_")
        prim_id = f"plato::perseus::{slug}"
        pair_id = None
        gid = meta.get("jowett_id")
        jow_trace = None
        if gid:
            jurl = f"https://www.gutenberg.org/cache/epub/{gid}/pg{gid}.txt"
            jtxt = fetch_cached(raw_dir, jurl, f"plato/jowett_{gid}_{slug}.txt")
            j_raw = parse_jowett_gutenberg(jtxt, set(spks))
            j_turns, j_bounds = pack_exchange_rounds(j_raw, min_round_chars=260, max_rounds=70)
            j_spks = sorted({t["speaker"] for t in j_turns})
            j_rds = sorted({t["round"] for t in j_turns})
            shared = sorted(set(spks) & set(j_spks))
            if len(shared) >= 2 and len(j_rds) >= 4 and len(j_raw) >= max(20, int(0.35 * len(raw_turns))):
                pair_id = f"plato::jowett::{slug}"
                jow_trace = {
                    "trace_id": pair_id,
                    "cohort": "plato_dialogues",
                    "work": meta["work"],
                    "variant": "alt_translation",
                    "paired_trace_id": prim_id,
                    "authorship": "authored_dialogue",
                    "speaker_types": {s: "authored_character" for s in j_spks},
                    "outcome": meta["outcome"],
                    "outcome_flag": "interpretive",
                    "provenance": {
                        "translator": "Benjamin Jowett (1892)",
                        "edition": f"Project Gutenberg #{gid}",
                        "source_archive": "Project Gutenberg",
                        "source_url": jurl,
                        "license": "Public Domain",
                    },
                    "prop_a": meta["prop_a"],
                    "prop_b": meta["prop_b"],
                    "scene_boundaries": j_bounds,
                    "raw_turn_count": len(j_raw),
                    "T": len(j_rds),
                    "N": len(j_spks),
                    "speakers": j_spks,
                    "turns": j_turns,
                }
            else:
                exclusions.append({
                    "cohort": "plato_dialogues",
                    "raw_id": f"jowett::{gid}::{meta['work']}",
                    "category": "jowett_format_mismatch",
                    "reason": f"Jowett #{gid} yielded raw_turns={len(j_raw)}, T={len(j_rds)}, shared_speakers={len(shared)}/{len(spks)}.",
                })

        traces.append({
            "trace_id": prim_id,
            "cohort": "plato_dialogues",
            "work": meta["work"],
            "variant": "primary",
            "paired_trace_id": pair_id,
            "authorship": "authored_dialogue",
            "speaker_types": {s: "authored_character" for s in spks},
            "outcome": meta["outcome"],
            "outcome_flag": "interpretive",
            "provenance": {
                "translator": translator,
                "edition": "Loeb Classical Library (Perseus TEI XML)",
                "source_archive": "PerseusDL/canonical-greekLit",
                "source_url": url,
                "license": "CC-BY-SA-4.0 (XML) / Public Domain (Loeb pre-1930)",
            },
            "prop_a": meta["prop_a"],
            "prop_b": meta["prop_b"],
            "scene_boundaries": sec_bounds,
            "raw_turn_count": len(raw_turns),
            "T": len(rds),
            "N": len(spks),
            "speakers": spks,
            "turns": turns,
        })
        if jow_trace is not None:
            traces.append(jow_trace)

    return traces, exclusions


def ingest_aquinas(raw_dir: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    exclusions = [{
        "cohort": "aquinas_summa",
        "raw_id": "abelard::sic_et_non",
        "category": "copyright_blocked",
        "reason": "Abelard's Sic et Non complete English translation is copyrighted; only Latin original is PD.",
    }]
    url = "https://www.gutenberg.org/cache/epub/17611/pg17611.txt"
    txt = fetch_cached(raw_dir, url, "aquinas/pg17611_prima_pars.txt")
    m_end = re.search(r"\*\*\*\s*END OF THE PROJECT GUTENBERG", txt)
    if m_end:
        txt = txt[: m_end.start()]

    q_pat = re.compile(r"(?m)^QUESTION\s+(\d+)\s*\n+([^\n]+)")
    q_matches = list(q_pat.finditer(txt))
    traces: List[Dict[str, Any]] = []

    for qi, qm in enumerate(q_matches):
        q_num = int(qm.group(1))
        q_title = clean_ws(qm.group(2))
        q_end = q_matches[qi + 1].start() if qi + 1 < len(q_matches) else len(txt)
        q_body = txt[qm.end() : q_end]

        a_pat = re.compile(
            r"(?m)^(?:FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH|EIGHTH|NINTH|TENTH|ELEVENTH|TWELFTH|THIRTEENTH|FOURTEENTH|FIFTEENTH)"
            r"\s+ARTICLE\s*\[[^\]]+\]\s*\n+([^\n]+)"
        )
        a_matches = list(a_pat.finditer(q_body))
        if len(a_matches) < 4:
            exclusions.append({
                "cohort": "aquinas_summa",
                "raw_id": f"aquinas::I::Q{q_num}",
                "category": "insufficient_articles",
                "reason": f"Question {q_num} ({q_title}) has only {len(a_matches)} articles (< 4 minimum rounds).",
            })
            continue

        turns: List[Dict[str, Any]] = []
        for ai, am in enumerate(a_matches, 1):
            a_end = a_matches[ai].start() if ai < len(a_matches) else len(q_body)
            abody = q_body[am.end() : a_end]
            m_sc = re.search(r"_On the contrary,_", abody)
            m_ans = re.search(r"_I answer that,_", abody)
            m_rep = re.search(r"Reply\s+(?:to\s+)?Obj\.?\s*1:", abody)
            if not (m_sc and m_ans):
                continue

            obj_zone = abody[: m_sc.start()]
            sc_zone = abody[m_sc.end() : m_ans.start()]
            ans_zone = abody[m_ans.end() : m_rep.start()] if m_rep else abody[m_ans.end() :]
            rep_zone = abody[m_rep.start() :] if m_rep else ""

            obj_splits = list(re.finditer(r"(?:Objection|Obj\.)\s*(\d+):", obj_zone))
            for oi, om in enumerate(obj_splits):
                o_num = int(om.group(1))
                o_end = obj_splits[oi + 1].start() if oi + 1 < len(obj_splits) else len(obj_zone)
                o_txt = clean_ws(obj_zone[om.end() : o_end])
                if o_txt:
                    turns.append({"round": ai, "speaker": f"Objector_{min(o_num, 3)}", "text": o_txt, "section": f"Q{q_num}.A{ai}"})
            for role, z in [("Sed_Contra", sc_zone), ("Aquinas_Respondeo", ans_zone), ("Aquinas_Reply", rep_zone)]:
                ct = clean_ws(z)
                if ct:
                    turns.append({"round": ai, "speaker": role, "text": ct, "section": f"Q{q_num}.A{ai}"})

        by_rs: Dict[Tuple[int, str], List[str]] = {}
        sec_map: Dict[int, str] = {}
        for t in turns:
            by_rs.setdefault((t["round"], t["speaker"]), []).append(t["text"])
            sec_map[t["round"]] = t["section"]
        turns_clean = [
            {"round": r, "speaker": s, "text": " ".join(txts), "section": sec_map[r]}
            for (r, s), txts in sorted(by_rs.items())
        ]
        rds = sorted({t["round"] for t in turns_clean})
        spks = sorted({t["speaker"] for t in turns_clean})
        if len(rds) < 4 or len(spks) < 4:
            exclusions.append({
                "cohort": "aquinas_summa",
                "raw_id": f"aquinas::I::Q{q_num}",
                "category": "insufficient_parsed_articles",
                "reason": f"Parsed T={len(rds)}, N={len(spks)} below minimum.",
            })
            continue

        traces.append({
            "trace_id": f"aquinas::I::Q{q_num:02d}",
            "cohort": "aquinas_summa",
            "work": f"Summa Theologica I Q{q_num}: {q_title}",
            "variant": "primary",
            "paired_trace_id": None,
            "authorship": "compiled_dialectic",
            "speaker_types": {
                s: ("school_or_tradition_voice" if s.startswith("Objector") or s == "Sed_Contra" else "historical_person")
                for s in spks
            },
            "outcome": "synthesis",
            "outcome_flag": "interpretive",
            "provenance": {
                "translator": "Fathers of the English Dominican Province (1920)",
                "edition": "Project Gutenberg #17611 (Prima Pars)",
                "source_archive": "Project Gutenberg",
                "source_url": url,
                "license": "Public Domain",
            },
            "prop_a": f"The scholastic objections against Aquinas's thesis on {q_title.lower()} hold true.",
            "prop_b": f"Aquinas's doctrinal synthesis resolves the objections regarding {q_title.lower()}.",
            "scene_boundaries": [],
            "raw_turn_count": len(turns_clean),
            "T": len(rds),
            "N": len(spks),
            "speakers": spks,
            "turns": turns_clean,
        })

    return traces, exclusions


def parse_newton_paper_xml(xml_text: str) -> List[str]:
    root = ET.fromstring(xml_text)
    ns = (root.tag.split("}")[0] + "}") if root.tag.startswith("{") else ""
    body = root.find(f".//{ns}body")
    if body is None:
        return []
    return [clean_ws("".join(p.itertext())) for p in body.findall(f".//{ns}p") if len(clean_ws("".join(p.itertext()))) >= 35]


def ingest_leibniz_clarke(raw_dir: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    paper_pairs = [
        (1, "THEM00226", "THEM00227"),
        (2, "THEM00228", "THEM00229"),
        (3, "THEM00230", "THEM00231"),
        (4, "THEM00232", "THEM00233"),
        (5, "THEM00234", "THEM00235"),
    ]
    turns_1717: List[Dict[str, Any]] = []
    sec_bounds_1717: List[int] = []
    r_idx = 0
    for ex_num, lid, cid in paper_pairs:
        lxml = fetch_cached(raw_dir, f"https://www.newtonproject.ox.ac.uk/view/texts/xml/{lid}", f"leibniz_clarke/{lid}.xml")
        cxml = fetch_cached(raw_dir, f"https://www.newtonproject.ox.ac.uk/view/texts/xml/{cid}", f"leibniz_clarke/{cid}.xml")
        l_paras = parse_newton_paper_xml(lxml)
        c_paras = parse_newton_paper_xml(cxml)
        n_blocks = min(6, max(2, min(len(l_paras), len(c_paras)) // 2))
        if ex_num > 1:
            sec_bounds_1717.append(r_idx)
        for b in range(n_blocks):
            r_idx += 1
            l_slice = l_paras[int(b * len(l_paras) / n_blocks) : int((b + 1) * len(l_paras) / n_blocks)]
            c_slice = c_paras[int(b * len(c_paras) / n_blocks) : int((b + 1) * len(c_paras) / n_blocks)]
            if l_slice:
                turns_1717.append({"round": r_idx, "speaker": "Leibniz", "text": " ".join(l_slice), "section": f"Exchange_{ex_num}"})
            if c_slice:
                turns_1717.append({"round": r_idx, "speaker": "Clarke", "text": " ".join(c_slice), "section": f"Exchange_{ex_num}"})

    emt_pdf = fetch_cached(raw_dir, "https://www.earlymoderntexts.com/assets/pdfs/leibniz1715.pdf", "leibniz_clarke/emt_leibniz1715.pdf", binary=True)
    emt_txt = pdftotext_raw(emt_pdf)
    emt_clean = "\n".join(
        ln for ln in emt_txt.splitlines()
        if not ln.startswith("Leibniz-Clarke papers ") and not re.match(r"^\s*\d{1,3}\s*$", ln)
    )
    hdrs: List[Tuple[int, int, str]] = []
    for word, num in [("first", 1), ("second", 2), ("third", 3), ("fourth", 4), ("fifth", 5)]:
        for spk, kind in [("Leibniz", "paper"), ("Clarke", "reply")]:
            ms = list(re.finditer(rf"(?im)^\s*{spk}['’]s\s+{word}\s+{kind}\b.*$", emt_clean))
            if ms:
                hdrs.append((ms[-1].start(), num, spk))
    hdrs.sort()
    emt_by_ex: Dict[Tuple[int, str], List[str]] = {}
    for i, (pos, num, spk) in enumerate(hdrs):
        end = hdrs[i + 1][0] if i + 1 < len(hdrs) else len(emt_clean)
        body = emt_clean[pos:end]
        first_nl = body.find("\n")
        body = body[first_nl + 1 :] if first_nl != -1 else body
        chunks = re.split(r"(?m)^(?=\s*\d{1,3}(?:\s*[-–,]\s*\d{1,3})*\s+\S)", body)
        emt_by_ex[(num, spk)] = [clean_ws(p) for p in chunks if len(clean_ws(p)) >= 35 and "earlymoderntexts" not in p.lower()]

    turns_emt: List[Dict[str, Any]] = []
    sec_bounds_emt: List[int] = []
    r_idx2 = 0
    for ex_num in range(1, 6):
        lp = emt_by_ex.get((ex_num, "Leibniz"), [])
        cp = emt_by_ex.get((ex_num, "Clarke"), [])
        if not (lp and cp):
            continue
        n_blocks = min(6, max(2, min(len(lp), len(cp)) // 2))
        if ex_num > 1:
            sec_bounds_emt.append(r_idx2)
        for b in range(n_blocks):
            r_idx2 += 1
            ls = lp[int(b * len(lp) / n_blocks) : int((b + 1) * len(lp) / n_blocks)]
            cs = cp[int(b * len(cp) / n_blocks) : int((b + 1) * len(cp) / n_blocks)]
            if ls:
                turns_emt.append({"round": r_idx2, "speaker": "Leibniz", "text": " ".join(ls), "section": f"Exchange_{ex_num}"})
            if cs:
                turns_emt.append({"round": r_idx2, "speaker": "Clarke", "text": " ".join(cs), "section": f"Exchange_{ex_num}"})

    prop_a = "Space and time are purely relational orders governed by the Principle of Sufficient Reason and the Identity of Indiscernibles, without void or divine intervention."
    prop_b = "Space and time are absolute, real attributes of God's immensity and eternity, and God may act freely by mere will without a prior determining reason."
    traces = [{
        "trace_id": "leibniz_clarke::newton1717",
        "cohort": "leibniz_clarke",
        "work": "Leibniz-Clarke Correspondence (1715-1716)",
        "variant": "primary",
        "paired_trace_id": "leibniz_clarke::bennett_emt" if turns_emt else None,
        "authorship": "correspondence",
        "speaker_types": {"Leibniz": "historical_person", "Clarke": "historical_person"},
        "outcome": "hardening",
        "outcome_flag": "interpretive",
        "provenance": {
            "translator": "Samuel Clarke (1717 original English edition)",
            "edition": "The Newton Project TEI XML (THEM00226-THEM00235)",
            "source_archive": "The Newton Project (Oxford/Sussex)",
            "source_url": "https://www.newtonproject.ox.ac.uk/view/texts/xml/THEM00224",
            "license": "CC-BY-NC-ND 3.0 (XML markup) / Public Domain (1717 text)",
        },
        "prop_a": prop_a,
        "prop_b": prop_b,
        "scene_boundaries": sec_bounds_1717,
        "raw_turn_count": len(turns_1717),
        "T": len({t["round"] for t in turns_1717}),
        "N": 2,
        "speakers": ["Clarke", "Leibniz"],
        "turns": turns_1717,
    }]
    if turns_emt:
        traces.append({
            "trace_id": "leibniz_clarke::bennett_emt",
            "cohort": "leibniz_clarke",
            "work": "Leibniz-Clarke Correspondence (1715-1716)",
            "variant": "alt_modernization",
            "paired_trace_id": "leibniz_clarke::newton1717",
            "authorship": "correspondence",
            "speaker_types": {"Leibniz": "historical_person", "Clarke": "historical_person"},
            "outcome": "hardening",
            "outcome_flag": "interpretive",
            "provenance": {
                "translator": "Jonathan Bennett (modernized English)",
                "edition": "Early Modern Texts (leibniz1715.pdf)",
                "source_archive": "earlymoderntexts.com",
                "source_url": "https://www.earlymoderntexts.com/assets/pdfs/leibniz1715.pdf",
                "license": "Non-commercial educational use with attribution (Jonathan Bennett)",
            },
            "prop_a": prop_a,
            "prop_b": prop_b,
            "scene_boundaries": sec_bounds_emt,
            "raw_turn_count": len(turns_emt),
            "T": len({t["round"] for t in turns_emt}),
            "N": 2,
            "speakers": ["Clarke", "Leibniz"],
            "turns": turns_emt,
        })
    return traces, []


def parse_hume_prose(txt: str, is_emt: bool = False) -> Tuple[List[Dict[str, Any]], List[int]]:
    if not is_emt:
        m_start = re.search(r"(?m)^\s*PART\s+(?:1|I)\.?\s*$", txt)
        m_end = re.search(r"\*\*\*\s*END OF THE PROJECT GUTENBERG", txt)
        if m_start:
            txt = txt[m_start.start() : (m_end.start() if m_end else len(txt))]
    else:
        lines = [
            ln for ln in txt.splitlines()
            if not ln.startswith("Dialogues concerning Natural Religion ") and not re.match(r"^\s*\d{1,3}\s*$", ln)
        ]
        txt = "\n".join(lines)
        ms = list(re.finditer(r"(?m)^\s*Part\s+1\s*$", txt))
        if ms:
            txt = txt[ms[-1].start() :]

    part_pat = re.compile(r"(?m)^\s*(?:PART\s+([IVX0-9]+)|Part\s+(\d+))\.?\s*$")
    p_matches = list(part_pat.finditer(txt))
    raw_turns: List[Dict[str, Any]] = []
    speech_re = re.compile(
        r"(?i)(?:said|replied|answered|interposed|cried|added|continued|resumed|observed|asked|exclaimed|interrupted|rejoined|returned)\s+(Philo|Cleanthes|Demea)\b"
        r"|\b(Philo|Cleanthes|Demea)\s+(?:said|replied|answered|interposed|cried|added|continued|resumed|observed|asked|exclaimed|interrupted|rejoined|returned|began|proceeded|spoke)\b"
        r"|^(Philo|Cleanthes|Demea):"
    )

    for pi, pm in enumerate(p_matches):
        p_label = f"Part_{pm.group(1) or pm.group(2)}"
        p_end = p_matches[pi + 1].start() if pi + 1 < len(p_matches) else len(txt)
        body = txt[pm.end() : p_end]
        if not is_emt:
            units = [clean_ws(p) for p in re.split(r"\n\s*\n", body) if len(clean_ws(p)) >= 40]
        else:
            sents = re.split(r"(?<=[.!?])\s+(?=[A-Z‘’'\"•·])", clean_ws(body))
            units, cur_u = [], []
            for s in sents:
                if speech_re.search(s) and cur_u:
                    units.append(" ".join(cur_u))
                    cur_u = [s]
                else:
                    cur_u.append(s)
            if cur_u:
                units.append(" ".join(cur_u))
        cur_spk = "Demea" if pi == 0 else "Cleanthes"
        for para in units:
            if len(para) < 35 or "earlymoderntexts" in para.lower():
                continue
            m = speech_re.search(para)
            if m:
                cur_spk = next(g for g in m.groups() if g).capitalize()
            raw_turns.append({"speaker": cur_spk, "text": para, "section": p_label})

    return pack_exchange_rounds(raw_turns, min_round_chars=350, max_rounds=48)


def ingest_hume(raw_dir: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    gurl = "https://www.gutenberg.org/cache/epub/4583/pg4583.txt"
    turns_g, bounds_g = parse_hume_prose(fetch_cached(raw_dir, gurl, "hume/pg4583.txt"), is_emt=False)
    eurl = "https://www.earlymoderntexts.com/assets/pdfs/hume1779.pdf"
    turns_e, bounds_e = parse_hume_prose(pdftotext_raw(fetch_cached(raw_dir, eurl, "hume/emt_hume1779.pdf", binary=True)), is_emt=True)

    prop_a = "Empirical design and order in nature provide strong probabilistic evidence for an intelligent benevolent Deity resembling human mind."
    prop_b = "Skeptical criticism of analogy and the problem of evil undermine empirical design arguments, leaving the nature of any first cause inscrutable."
    return [
        {
            "trace_id": "hume::gutenberg1779",
            "cohort": "hume_dialogues",
            "work": "Dialogues Concerning Natural Religion (1779)",
            "variant": "primary",
            "paired_trace_id": "hume::bennett_emt",
            "authorship": "authored_dialogue",
            "speaker_types": {"Philo": "authored_character", "Cleanthes": "authored_character", "Demea": "authored_character"},
            "outcome": "unresolved",
            "outcome_flag": "interpretive",
            "provenance": {"translator": "Original English (David Hume, 1779)", "edition": "Project Gutenberg #4583", "source_archive": "Project Gutenberg", "source_url": gurl, "license": "Public Domain"},
            "prop_a": prop_a,
            "prop_b": prop_b,
            "scene_boundaries": bounds_g,
            "raw_turn_count": len(turns_g),
            "T": len({t["round"] for t in turns_g}),
            "N": len({t["speaker"] for t in turns_g}),
            "speakers": sorted({t["speaker"] for t in turns_g}),
            "turns": turns_g,
        },
        {
            "trace_id": "hume::bennett_emt",
            "cohort": "hume_dialogues",
            "work": "Dialogues Concerning Natural Religion (1779)",
            "variant": "alt_modernization",
            "paired_trace_id": "hume::gutenberg1779",
            "authorship": "authored_dialogue",
            "speaker_types": {"Philo": "authored_character", "Cleanthes": "authored_character", "Demea": "authored_character"},
            "outcome": "unresolved",
            "outcome_flag": "interpretive",
            "provenance": {"translator": "Jonathan Bennett (modernized English)", "edition": "Early Modern Texts (hume1779.pdf)", "source_archive": "earlymoderntexts.com", "source_url": eurl, "license": "Non-commercial educational use with attribution (Jonathan Bennett)"},
            "prop_a": prop_a,
            "prop_b": prop_b,
            "scene_boundaries": bounds_e,
            "raw_turn_count": len(turns_e),
            "T": len({t["round"] for t in turns_e}),
            "N": len({t["speaker"] for t in turns_e}),
            "speakers": sorted({t["speaker"] for t in turns_e}),
            "turns": turns_e,
        },
    ], []


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Ingest Wave 1 philosophical discourse cohorts (Plato, Aquinas, Leibniz-Clarke, Hume).")
    parser.add_argument("--output-dir", default=None)
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir, default_dir=DEFAULT_PHILOSOPHICAL_DIR)
    raw_dir = os.path.join(out_dir, "raw")
    corpora_dir = os.path.join(out_dir, "corpora")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(corpora_dir, exist_ok=True)

    t0 = time.perf_counter()
    pl_tr, pl_ex = ingest_plato(raw_dir)
    aq_tr, aq_ex = ingest_aquinas(raw_dir)
    lc_tr, lc_ex = ingest_leibniz_clarke(raw_dir)
    hu_tr, hu_ex = ingest_hume(raw_dir)

    all_traces = pl_tr + aq_tr + lc_tr + hu_tr
    all_excl = pl_ex + aq_ex + lc_ex + hu_ex
    out_path = os.path.join(corpora_dir, "wave1_traces.json")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump({"elapsed_s": round(time.perf_counter() - t0, 2), "traces": all_traces, "exclusions": all_excl}, fh, indent=2)

    by_c = collections.Counter((tr["cohort"], tr["variant"]) for tr in all_traces)
    print(f"Wave 1 ingestion finished in {time.perf_counter() - t0:.1f}s -> {out_path}")
    for (c, v), cnt in sorted(by_c.items()):
        print(f"  {c:<18} [{v:<17}]: {cnt:>3} traces")
    print(f"  Exclusions logged: {len(all_excl)}")


if __name__ == "__main__":
    main()
