from __future__ import annotations

import argparse
import collections
import html
import json
import os
import re
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional, Tuple

from scripts.benchmarks.common import DEFAULT_PHILOSOPHICAL_DIR, resolve_output_dir
from scripts.benchmarks.philosophical.io_utils import (
    clean_ws,
    fetch_cached,
    pack_exchange_rounds,
    pdftotext_raw,
)

DESCARTES_SETS = [
    (
        1, "set1_caterus", "Caterus", "First Objections (Caterus)",
        r"(?m)^First Objections \(Caterus\) and Descartes’s replies\s*$",
        "Objective reality of ideas is a mere extrinsic label requiring no actual cause, and existence cannot be inferred purely from an essence.",
        "The objective reality of our clear and distinct idea of an infinite being demands an actual infinite cause, and necessary existence belongs to God's essence.",
    ),
    (
        2, "set2_mersenne2", "Mersenne_2nd", "Second Objections (Mersenne)",
        r"(?m)^Second Objections \(mainly Mersenne\) and Descartes’s Replies\s*$",
        "Certainty of clear and distinct perceptions presupposes God's veracity circularly, and matter might possess the power of thought.",
        "Immediate intuitions like the cogito require no prior proof of God, and real distinction proves the thinking mind is wholly incorporeal.",
    ),
    (
        3, "set3_hobbes", "Hobbes", "Third Objections (Hobbes)",
        r"(?m)^Third Objections \(Hobbes\), and Descartes’s Replies\s*$",
        "Thinking is merely a corporeal activity of a material body, and we possess no genuine idea of God or an immaterial soul.",
        "Thinking acts cannot be reduced to material motion; an idea is whatever is directly conceived by the intellect, including the infinite essence of God.",
    ),
    (
        4, "set4_arnauld", "Arnauld", "Fourth Objections (Arnauld)",
        r"(?m)^Fourth Objections \(Arnauld\) and Descartes’s Replies\s*$",
        "Excluding body from mind may reflect incomplete abstraction rather than real distinction, and relying on God for clear perceptions risks a Cartesian circle.",
        "Complete understanding of mind without body suffices to establish real distinction, and God guarantees only remembered demonstrations rather than present intuitions.",
    ),
    (
        5, "set5_gassendi", "Gassendi", "Fifth Objections (Gassendi)",
        r"(?m)^Fifth Objections \(Gassendi\) and Descartes’s Replies\s*$",
        "Sense experience grounds all human knowledge; radical doubt is artificial, existence is not a predicate, and an immaterial mind cannot move a physical body.",
        "Pure intellect surpasses sensory imagination; existence is a perfection in God's unique case, and mind-body union is known directly without confusing their distinct essences.",
    ),
    (
        6, "set6_mersenne6", "Mersenne_6th", "Sixth Objections (Mersenne & Others)",
        r"(?m)^Sixth Objections \(Mersenne and others\) and Descartes’s replies\s*$",
        "An atheist geometer attains certainty without knowing God, eternal truths cannot depend on arbitrary divine will, and sensory error undercuts real distinction.",
        "Only knowledge of a non-deceiving God secures true science, eternal truths depend entirely on God's free creation, and intellectual judgment corrects sensory appearances.",
    ),
]


def split_into_subblocks(text: str, target_blocks: int) -> List[str]:
    sents = re.split(r"(?<=[.!?])\s+(?=[A-Z‘’'\"(\[•·])", clean_ws(text))
    if len(sents) <= target_blocks:
        return [s for s in sents if len(s) >= 20] or [clean_ws(text)]
    return [
        " ".join(sents[int(i * len(sents) / target_blocks) : int((i + 1) * len(sents) / target_blocks)]).strip()
        for i in range(target_blocks)
        if " ".join(sents[int(i * len(sents) / target_blocks) : int((i + 1) * len(sents) / target_blocks)]).strip()
    ]


def parse_descartes_emt(raw_txt: str) -> Dict[int, List[Dict[str, Any]]]:
    clean = "\n".join(
        ln for ln in raw_txt.splitlines()
        if not ln.startswith("Objections and Replies René Descartes") and not re.match(r"^\s*\d{1,3}\s*$", ln)
    )
    positions: List[Tuple[int, int, str]] = []
    for num, _, spk, _, pat, _, _ in DESCARTES_SETS:
        ms = list(re.finditer(pat, clean))
        if ms:
            positions.append((ms[-1].start(), num, spk))
    positions.sort()

    out_by_set: Dict[int, List[Dict[str, Any]]] = {}
    for idx, (start, num, spk) in enumerate(positions):
        end = positions[idx + 1][0] if idx + 1 < len(positions) else len(clean)
        body = clean[start:end]
        markers = list(re.finditer(r"(?m)^(Objection|Reply)\s*$", body))
        pairs: List[Tuple[str, str]] = []
        for mi, m in enumerate(markers):
            role = spk if m.group(1) == "Objection" else "Descartes"
            b_end = markers[mi + 1].start() if mi + 1 < len(markers) else len(body)
            seg = clean_ws(body[m.end() : b_end])
            if len(seg) >= 35:
                pairs.append((role, seg))

        exchanges: List[Tuple[str, str]] = []
        i = 0
        while i < len(pairs):
            if pairs[i][0] == spk:
                o_txt = pairs[i][1]
                r_txt = pairs[i + 1][1] if (i + 1 < len(pairs) and pairs[i + 1][0] == "Descartes") else ""
                i += 2 if r_txt else 1
                exchanges.append((o_txt, r_txt))
            else:
                if exchanges and not exchanges[-1][1]:
                    exchanges[-1] = (exchanges[-1][0], pairs[i][1])
                else:
                    exchanges.append(("", pairs[i][1]))
                i += 1

        if 0 < len(exchanges) < 8:
            expanded: List[Tuple[str, str]] = []
            sub_k = max(2, (8 + len(exchanges) - 1) // len(exchanges))
            for o_t, r_t in exchanges:
                if o_t and r_t and len(o_t) > 900 and len(r_t) > 900:
                    osubs = split_into_subblocks(o_t, sub_k)
                    rsubs = split_into_subblocks(r_t, sub_k)
                    for k in range(max(len(osubs), len(rsubs))):
                        expanded.append((osubs[k] if k < len(osubs) else "", rsubs[k] if k < len(rsubs) else ""))
                else:
                    expanded.append((o_t, r_t))
            exchanges = expanded

        if len(exchanges) > 36:
            stride = (len(exchanges) + 35) // 36
            exchanges = [
                (" ".join(x[0] for x in exchanges[j : j + stride] if x[0]), " ".join(x[1] for x in exchanges[j : j + stride] if x[1]))
                for j in range(0, len(exchanges), stride)
            ]

        turns: List[Dict[str, Any]] = []
        for r_i, (o_t, r_t) in enumerate(exchanges, 1):
            if o_t:
                turns.append({"round": r_i, "speaker": spk, "text": o_t, "section": f"Set_{num}"})
            if r_t:
                turns.append({"round": r_i, "speaker": "Descartes", "text": r_t, "section": f"Set_{num}"})
        out_by_set[num] = turns
    return out_by_set


def clean_hr_ocr(txt: str) -> str:
    lines = []
    for ln in txt.splitlines():
        s = ln.strip()
        if not s:
            lines.append("")
            continue
        if re.match(r"^(?:\d{1,3}\s+)?(?:First|Second|Third|Fourth|Fifth|Sixth|Reply\s+to|Objections|AUTHOR'S\s+REPLY).{0,45}(?:\s+\d{1,3})?$", s, re.I) and len(s) < 55:
            continue
        if re.match(r"^\d{1,3}$", s):
            continue
        lines.append(s)
    return re.sub(r"([A-Za-z])-\n([a-z])", r"\1\2", "\n".join(lines))


def parse_descartes_haldane_ross(hr_txt: str, target_rounds: Dict[int, int]) -> Tuple[Dict[int, List[Dict[str, Any]]], List[Dict[str, Any]]]:
    exclusions: List[Dict[str, Any]] = []

    def find_pos(pat: str, start: int = 20000, end: Optional[int] = None) -> int:
        m = re.search(pat, hr_txt[start : end or len(hr_txt)], re.I | re.M)
        return (start + m.start()) if m else -1

    s1_obj = find_pos(r"FIRST\s+SET\s+OF\s+OBJECTIONS")
    s1_rep = find_pos(r"Gentlemen|AUTHOR.?S\s+REPLY|REPLY\s+TO\s+THE\s+FIRST", 36000, 44000)
    if s1_rep < 0:
        s1_rep = find_pos(r"Reply\s+to\s+Objections\s+I\b", 36000, 44000)
    s2_obj = find_pos(r"THE\s+SECOND\s+SET\s+OF\s+OBJECTIONS", 70000)
    s2_rep = find_pos(r"[ER]EPLY\s+TO\s+THE\s+SECOND\s+SET", 85000)
    s3_all = find_pos(r"THE\s+THIRD\s+SET\s+OF\s+OBJECTIONS", 170000)
    s4_obj = find_pos(r"FOURTH\s+SET\s+OF\s+OBJECTIONS", 225000)
    s4_rep = find_pos(r"REPLY\s+TO\s+THE\s+FOURTH\s+SET", 275000)
    s5_obj = find_pos(r"THE\s+FIFTH\s+SET\s+OF\s+OBJECTIONS", 390000)
    s5_rep = find_pos(r"THE\s+AUTHOR'S\s+REPLY\s+TO\s+THE\s+FIFTH", 600000)
    s6_obj = find_pos(r"THE\s+SIXTH\s+SET\s+OF\s+OBJECTIONS", 695000)

    out_by_set: Dict[int, List[Dict[str, Any]]] = {}
    for num, spk, a, b, c in [
        (1, "Caterus", s1_obj, s1_rep, s2_obj),
        (2, "Mersenne_2nd", s2_obj, s2_rep, s3_all),
        (4, "Arnauld", s4_obj, s4_rep, s5_obj - 35000),
        (5, "Gassendi", s5_obj, s5_rep, s6_obj),
    ]:
        if a < 0 or b < 0 or c < 0 or not (a < b < c):
            exclusions.append({"cohort": "descartes_objections", "raw_id": f"haldane_ross::set{num}", "category": "ocr_heading_missing", "reason": f"Missing Objection/Reply bounds for Set {num}."})
            continue
        n_r = max(6, target_rounds.get(num, 10))
        o_blocks = split_into_subblocks(clean_hr_ocr(hr_txt[a:b]), n_r)
        r_blocks = split_into_subblocks(clean_hr_ocr(hr_txt[b:c]), n_r)
        turns = []
        for r_i in range(max(len(o_blocks), len(r_blocks))):
            if r_i < len(o_blocks):
                turns.append({"round": r_i + 1, "speaker": spk, "text": o_blocks[r_i], "section": f"Set_{num}"})
            if r_i < len(r_blocks):
                turns.append({"round": r_i + 1, "speaker": "Descartes", "text": r_blocks[r_i], "section": f"Set_{num}"})
        out_by_set[num] = turns

    if s3_all > 0 and s4_obj > s3_all:
        s3_body = clean_hr_ocr(hr_txt[s3_all:s4_obj])
        markers = list(re.finditer(r"(?im)^\s*(OBJECTION\s+[IVX0-9]+|REPLY)\b.*$", s3_body))
        raw_pairs = []
        for mi, m in enumerate(markers):
            role = "Hobbes" if m.group(1).upper().startswith("OBJECTION") else "Descartes"
            mend = markers[mi + 1].start() if mi + 1 < len(markers) else len(s3_body)
            seg = clean_ws(s3_body[m.end() : mend])
            if len(seg) >= 30:
                raw_pairs.append((role, seg))
        turns3, r_i, i = [], 0, 0
        while i < len(raw_pairs):
            r_i += 1
            if raw_pairs[i][0] == "Hobbes":
                turns3.append({"round": r_i, "speaker": "Hobbes", "text": raw_pairs[i][1], "section": "Set_3"})
                if i + 1 < len(raw_pairs) and raw_pairs[i + 1][0] == "Descartes":
                    turns3.append({"round": r_i, "speaker": "Descartes", "text": raw_pairs[i + 1][1], "section": "Set_3"})
                    i += 2
                else:
                    i += 1
            else:
                turns3.append({"round": r_i, "speaker": "Descartes", "text": raw_pairs[i][1], "section": "Set_3"})
                i += 1
        if len({t["round"] for t in turns3}) >= 4:
            out_by_set[3] = turns3

    exclusions.append({
        "cohort": "descartes_objections",
        "raw_id": "haldane_ross::set6_mersenne6",
        "category": "incomplete_ocr_scan",
        "reason": "IA DjVu OCR scan philosophicalwor02descuoft omits Reply to Sixth Objections (pp. 241-258); retained in Bennett EMT primary.",
    })
    return out_by_set, exclusions


def ingest_descartes(raw_dir: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    emt_pdf = fetch_cached(raw_dir, "https://www.earlymoderntexts.com/assets/pdfs/descartes1642.pdf", "descartes/descartes1642.pdf", binary=True)
    emt_sets = parse_descartes_emt(pdftotext_raw(emt_pdf))
    hr_txt = fetch_cached(raw_dir, "https://archive.org/download/philosophicalwor02descuoft/philosophicalwor02descuoft_djvu.txt", "descartes/haldane_ross_vol2.txt")
    target_r = {num: len({t["round"] for t in turns}) for num, turns in emt_sets.items()}
    hr_sets, exclusions = parse_descartes_haldane_ross(hr_txt, target_r)

    traces: List[Dict[str, Any]] = []
    for num, slug, spk, label, _, prop_a, prop_b in DESCARTES_SETS:
        t_emt = emt_sets.get(num, [])
        if not t_emt:
            continue
        has_hr = num in hr_sets and len({t["round"] for t in hr_sets[num]}) >= 4
        prim_id = f"descartes::emt::{slug}"
        alt_id = f"descartes::haldane_ross::{slug}" if has_hr else None
        traces.append({
            "trace_id": prim_id,
            "cohort": "descartes_objections",
            "work": f"Objections & Replies — {label}",
            "variant": "primary",
            "paired_trace_id": alt_id,
            "authorship": "correspondence",
            "speaker_types": {spk: "historical_person", "Descartes": "historical_person"},
            "outcome": "hardening" if num in (3, 5) else "position_refinement",
            "outcome_flag": "interpretive",
            "provenance": {"translator": "Jonathan Bennett (modernized English)", "edition": "Early Modern Texts (descartes1642.pdf)", "source_archive": "earlymoderntexts.com", "source_url": "https://www.earlymoderntexts.com/assets/pdfs/descartes1642.pdf", "license": "Non-commercial educational use with attribution (Jonathan Bennett)"},
            "prop_a": prop_a,
            "prop_b": prop_b,
            "scene_boundaries": [],
            "raw_turn_count": len(t_emt),
            "T": len({t["round"] for t in t_emt}),
            "N": 2,
            "speakers": sorted({t["speaker"] for t in t_emt}),
            "turns": t_emt,
        })
        if has_hr:
            t_hr = hr_sets[num]
            traces.append({
                "trace_id": alt_id,
                "cohort": "descartes_objections",
                "work": f"Objections & Replies — {label}",
                "variant": "alt_modernization",
                "paired_trace_id": prim_id,
                "authorship": "correspondence",
                "speaker_types": {spk: "historical_person", "Descartes": "historical_person"},
                "outcome": "hardening" if num in (3, 5) else "position_refinement",
                "outcome_flag": "interpretive",
                "provenance": {"translator": "Elizabeth S. Haldane & G. R. T. Ross (1911)", "edition": "Cambridge University Press Vol. II (IA DjVu OCR)", "source_archive": "Internet Archive", "source_url": "https://archive.org/download/philosophicalwor02descuoft/philosophicalwor02descuoft_djvu.txt", "license": "Public Domain"},
                "prop_a": prop_a,
                "prop_b": prop_b,
                "scene_boundaries": [],
                "raw_turn_count": len(t_hr),
                "T": len({t["round"] for t in t_hr}),
                "N": 2,
                "speakers": sorted({t["speaker"] for t in t_hr}),
                "turns": t_hr,
            })

    def build_sequential_volume(sets_dict: Dict[int, List[Dict[str, Any]]], set_nums: List[int]) -> Tuple[List[Dict[str, Any]], List[int]]:
        ct, cb, ro = [], [], 0
        for num in set_nums:
            ts = sets_dict.get(num, [])
            if not ts:
                continue
            if ro > 0:
                cb.append(ro)
            stride = max(1, (max(t["round"] for t in ts) + 7) // 8)
            by_r: Dict[int, Dict[str, List[str]]] = collections.defaultdict(lambda: collections.defaultdict(list))
            for t in ts:
                by_r[(t["round"] - 1) // stride + 1][t["speaker"]].append(t["text"])
            for nr in sorted(by_r):
                ro += 1
                for spk, segs in by_r[nr].items():
                    ct.append({"round": ro, "speaker": spk, "text": " ".join(segs), "section": f"Set_{num}"})
        return ct, cb

    comb_turns, comb_bounds = build_sequential_volume(emt_sets, [1, 2, 3, 4, 5, 6])
    c15_emt, b15_emt = build_sequential_volume(emt_sets, [1, 2, 3, 4, 5])
    c15_hr, b15_hr = build_sequential_volume(hr_sets, [1, 2, 3, 4, 5])

    prop_all_a = "Materialist, empiricist, and scholastic critics challenge Descartes's real distinction of mind from body, proofs of God, and circle of clear and distinct ideas."
    prop_all_b = "Descartes defends the immateriality of the thinking substance, the causal and ontological proofs of God, and the epistemic certainty of clear and distinct intellectual perception."
    all_spks = sorted({t["speaker"] for t in comb_turns})
    spks15 = sorted({t["speaker"] for t in c15_emt})
    traces.extend([
        {
            "trace_id": "descartes::emt::all_sets_volume",
            "cohort": "descartes_objections",
            "work": "Objections & Replies — Complete Volume (Sets 1-6 Sequential)",
            "variant": "primary",
            "paired_trace_id": None,
            "authorship": "correspondence",
            "trace_mode": "multi_correspondent_sequential_volume",
            "speaker_types": {s: "historical_person" for s in all_spks},
            "outcome": "position_refinement",
            "outcome_flag": "interpretive",
            "provenance": {"translator": "Jonathan Bennett", "edition": "Early Modern Texts (descartes1642.pdf)", "license": "Non-commercial educational use with attribution"},
            "prop_a": prop_all_a,
            "prop_b": prop_all_b,
            "scene_boundaries": comb_bounds,
            "raw_turn_count": len(comb_turns),
            "T": len({t["round"] for t in comb_turns}),
            "N": len(all_spks),
            "speakers": all_spks,
            "turns": comb_turns,
        },
        {
            "trace_id": "descartes::emt::sets1_5_pairref",
            "cohort": "descartes_objections",
            "work": "Objections & Replies — Sets 1-5 (Paired Multi-Speaker Ref)",
            "variant": "pair_ref_only",
            "paired_trace_id": "descartes::haldane_ross::sets1_5_pair",
            "authorship": "correspondence",
            "speaker_types": {s: "historical_person" for s in spks15},
            "outcome": "position_refinement",
            "outcome_flag": "interpretive",
            "provenance": {"edition": "EMT Sets 1-5"},
            "prop_a": prop_all_a,
            "prop_b": prop_all_b,
            "scene_boundaries": b15_emt,
            "raw_turn_count": len(c15_emt),
            "T": len({t["round"] for t in c15_emt}),
            "N": len(spks15),
            "speakers": spks15,
            "turns": c15_emt,
        },
        {
            "trace_id": "descartes::haldane_ross::sets1_5_pair",
            "cohort": "descartes_objections",
            "work": "Objections & Replies — Sets 1-5 (Haldane & Ross 1911)",
            "variant": "alt_modernization",
            "paired_trace_id": "descartes::emt::sets1_5_pairref",
            "authorship": "correspondence",
            "speaker_types": {s: "historical_person" for s in sorted({t["speaker"] for t in c15_hr})},
            "outcome": "position_refinement",
            "outcome_flag": "interpretive",
            "provenance": {"edition": "Haldane & Ross 1911 Vol. II Sets 1-5 (IA DjVu OCR)"},
            "prop_a": prop_all_a,
            "prop_b": prop_all_b,
            "scene_boundaries": b15_hr,
            "raw_turn_count": len(c15_hr),
            "T": len({t["round"] for t in c15_hr}),
            "N": len({t["speaker"] for t in c15_hr}),
            "speakers": sorted({t["speaker"] for t in c15_hr}),
            "turns": c15_hr,
        },
    ])
    exclusions.append({
        "cohort": "descartes_objections",
        "raw_id": "descartes::set7_bourdin",
        "category": "omitted_in_primary_edition",
        "reason": "Seventh Objections (Pierre Bourdin) are omitted from Bennett Early Modern Texts primary edition.",
    })
    return traces, exclusions


TALMUD_SUGYOT = [
    ("Bava_Metzia.59a-59b", "Oven of Akhnai (Torah is not in heaven)", "concession", "Halakhic rulings must follow majority rabbinic consensus grounded in human legal reasoning rather than miraculous signs or heavenly voices.", "Direct divine confirmation and unyielding personal tradition can override majority rabbinic rulings."),
    ("Berakhot.2a-3a", "Time of Evening Shema", "position_refinement", "Evening Shema recitation is bounded strictly by priestly twilight or the end of the first watch.", "Evening Shema may be recited until midnight or dawn to protect people from transgression."),
    ("Berakhot.27b-28a", "Deposing Rabban Gamliel (Evening Prayer)", "concession", "The evening prayer is compulsory and institutional authority requires strict uniform discipline.", "The evening prayer is optional and open scholarly inclusion outweighs rigid centralized authority."),
    ("Berakhot.61b", "Martyrdom of Rabbi Akiva & Love of God", "synthesis", "Torah study and love of God persist even at the cost of one's life under persecution.", "Preservation of life and prudence should govern conduct under hostile decrees."),
    ("Shabbat.30b-31a", "Hillel & Shammai on Patience and Converts", "concession", "Strict standards and immediate rejection should guard the Torah from frivolous or incomplete demands.", "Patient, welcoming pedagogy and the golden rule draw seekers toward full Torah observance."),
    ("Eruvin.13b", "Beit Hillel vs Beit Shammai (Eilu v'Eilu)", "synthesis", "Both conflicting rabbinic schools articulate living words of God, yet the halakha follows Beit Hillel due to their humility.", "Sharp dialectical rigor and uncompromising legal precision should establish the binding ruling."),
    ("Pesachim.66a", "Hillel and Bnei Beteira on Passover & Shabbat", "concession", "Legal rulings require established ancestral tradition rather than novel hermeneutic derivations.", "Systematic hermeneutic inference validly resolves novel halakhic conflicts."),
    ("Yoma.85a-85b", "Pikuach Nefesh (Saving Life Overrides Shabbat)", "synthesis", "Saving even an uncertain human life immediately supersedes Sabbath prohibitions.", "Sabbath sanctity requires strict verification before suspending biblical prohibitions."),
    ("Sukkah.2a-3b", "Dimensions & Validity of a Sukkah", "position_refinement", "A sukkah must remain a temporary dwelling below twenty cubits so the shade is consciously experienced.", "Structural stability and permanence up to twenty cubits or higher still fulfill the commandment."),
    ("Rosh_Hashanah.25a-25b", "Rabban Gamliel vs Rabbi Yehoshua on Calendar", "concession", "The appointed court's calendar declaration binds all Israel even when individual sages suspect error.", "Astronomical accuracy and independent scholarly judgment take precedence over court decrees."),
    ("Taanit.7a", "Torah Study: Companionship and Humility", "synthesis", "Genuine wisdom develops through collaborative peer sharpening and humble receptivity.", "Solitary intellect suffices to attain complete mastery of Torah."),
    ("Megillah.14a", "Prophecy and the Scroll of Esther", "position_refinement", "Only prophecies needed for future generations were canonized in Scripture.", "Every prophetic utterance carried universal relevance independent of canonical selection."),
    ("Chagigah.14b-15b", "Four Entered Pardes & Elisha ben Avuya", "unresolved", "Mystical speculation poses grave spiritual peril and must be tightly restricted.", "Deep esoteric inquiry can be pursued safely by sages of sufficient moral maturity, and even a fallen sage's Torah remains valuable."),
    ("Yevamot.13b-14b", "Halakhic Pluralism (Lo Titgodedu)", "synthesis", "Multiple communities may follow divergent rulings without fracturing communal unity or marriageability.", "Uniform legal practice is mandatory to prevent Israel from splitting into separate factions."),
    ("Ketubot.16b-17a", "Praising the Bride (Truth vs Kindness)", "unresolved", "One must speak strictly factual truth and never utter falsehood even in social praise (Beit Shammai).", "Social harmony and generosity justify praising every bride as beautiful and graceful (Beit Hillel)."),
    ("Nedarim.80b-81a", "Shared Water Rights and Priorities", "position_refinement", "A town's own residents hold primary priority over neighbors for essential survival needs.", "Essential drinking needs of neighbors outweigh non-essential comforts of the upstream town."),
    ("Nazir.23a-23b", "Transgression for the Sake of Heaven", "synthesis", "A transgression performed with purely righteous intent can outweigh a commandment performed with ulterior motives.", "Objective legal compliance always outranks subjective motivation."),
    ("Sotah.20a-21b", "Protective Power of Torah Study vs Commandments", "position_refinement", "Torah study offers enduring protection and moral formation beyond individual acts.", "Discrete righteous deeds protect only while being performed and cannot erase every transgression."),
    ("Gittin.90a-90b", "Grounds for Divorce (Beit Shammai vs Beit Hillel)", "unresolved", "Divorce is morally restricted strictly to grave unchastity or infidelity (Beit Shammai).", "Divorce is legally permissible for lesser domestic grievances or loss of favor (Beit Hillel / Rabbi Akiva)."),
    ("Kiddushin.2a-3a", "Modes of Betrothal Acquisition", "position_refinement", "Betrothal transfers status through money, document, or cohabitation with distinct biblical sources.", "Betrothal is fundamentally analogous to property acquisition and governed by monetary minimum thresholds."),
    ("Kiddushin.40b", "Is Study Greater or Action Greater?", "concession", "Practical ethical action is greater than theoretical study because deeds directly transform the world.", "Study is greater because study leads to and informs right action."),
    ("Bava_Kamma.2a-3b", "Four Primary Categories of Torts", "position_refinement", "Tort liability divides into distinct scriptural archetypes with separate rules for intent and foreseeability.", "All tort categories reduce to a single common principle of foreseeable damage under one's responsibility."),
    ("Bava_Kamma.83b-84a", "Eye for an Eye -> Monetary Compensation", "concession", "Biblical 'eye for an eye' requires literal physical talion.", "Biblical 'eye for an eye' mandates financial compensation assessed for injury, pain, healing, loss of livelihood, and indignity."),
    ("Bava_Metzia.21a-22b", "Lost Property and Owner Despair (Ye'ush)", "position_refinement", "Unconscious despair legally transfers ownership of unmarked lost items immediately (Abaye vs Rava).", "Only actual conscious despair by the owner permits a finder to keep a lost object."),
    ("Bava_Metzia.62a", "Two Travelers in the Desert (Lifeboat Ethics)", "unresolved", "Both travelers should share the water and risk dying together rather than witness the other's death (Ben Petora).", "The owner's own life takes precedence over his companion's life when only one can survive (Rabbi Akiva)."),
    ("Bava_Metzia.84a", "Rabbi Yochanan and Reish Lakish (Dialectical Sparring)", "hardening", "True scholarship thrives on fierce adversarial objection that refines every argument.", "Deferential agreement and corroboration honor a teacher more than relentless challenge."),
    ("Bava_Batra.2a-4a", "Visual Intrusion in Shared Courtyards", "position_refinement", "Visual lack of privacy constitutes actionable legal damage compelling partners to build a dividing wall.", "Visual observation without physical trespass does not constitute legally actionable damage."),
    ("Bava_Batra.12a-12b", "A Sage Is Preferable to a Prophet", "synthesis", "Prophetic revelation holds higher epistemic authority than human scholarly deduction.", "After the destruction of the Temple, rabbinic analytical wisdom surpasses prophecy."),
    ("Sanhedrin.37a-38a", "Capital Cases and Value of a Single Human Life", "synthesis", "Saving a single human life is equivalent to saving an entire world, demanding extreme caution in capital trials.", "Strict deterrence in capital jurisprudence requires rigorous enforcement once testimony is verified."),
    ("Sanhedrin.74a-74b", "Three Cardinal Sins (Martyrdom Threshold)", "position_refinement", "Preservation of life overrides almost all commandments except idolatry, forbidden sexual relations, and bloodshed.", "Under public persecution or decree, even minor customs demand willingness to suffer martyrdom."),
    ("Sanhedrin.97a-98b", "Conditions for Messianic Redemption", "unresolved", "Redemption depends strictly upon Israel's moral repentance (Rabbi Eliezer).", "Redemption will arrive at a fixed appointed time regardless of merit (Rabbi Yehoshua)."),
    ("Makkot.7a", "Frequency of Capital Punishment", "unresolved", "A court that executes even once in seventy years is destructive; capital punishment should be virtually abolished.", "Abolishing capital punishment removes vital deterrence and multiplies bloodshed."),
    ("Avodah_Zarah.2a-3b", "Nations of the World at Final Judgment", "unresolved", "Material civilization, infrastructure, and commerce deserve equal spiritual reward before God.", "Material achievements pursued solely for self-interest lack the intrinsic merit of Torah observance."),
    ("Menachot.29b", "Moses in Rabbi Akiva's Study Hall", "synthesis", "Rabbinic legal innovations represent authentic living continuity with Sinai even when Moses himself cannot recognize their phrasing.", "Only verbatim original wording transmitted at Sinai carries authentic scriptural authority."),
    ("Beitzah.2a-3a", "Egg Laid on a Festival (Beit Shammai vs Beit Hillel)", "unresolved", "An egg laid on a festival is permitted because it was fully formed the day before (Beit Shammai).", "An egg laid on a festival is forbidden as muktzeh or due to Sabbath-festival preparation rules (Beit Hillel)."),
]

TANNAIM = {
    "Hillel", "Shammai", "Beit Hillel", "Beit Shammai", "Rabban Gamliel", "Rabban Yochanan ben Zakkai",
    "Rabbi Eliezer", "Rabbi Yehoshua", "Rabbi Akiva", "Rabbi Tarfon", "Rabbi Yishmael", "Rabbi Meir",
    "Rabbi Yehuda", "Rabbi Yose", "Rabbi Shimon", "Rabbi Elazar", "Rabbi Natan", "Rabbi Yehuda HaNasi",
    "Rabbi", "Ben Azzai", "Ben Zoma", "Ben Petora", "Rabban Shimon ben Gamliel", "Rabbi Dostai",
    "Rabbi Nechemya", "Rabbi Chanina", "Rabbi Yochanan ben Nuri", "Sages", "Tanna Kamma",
}

SPEAKER_PAT_TALMUD = re.compile(
    r"(?:^|(?<=[.?!:;,\s]))"
    r"(?P<who>"
    r"The\s+Gemara|the\s+Gemara|The\s+Mishna|the\s+Mishna|The\s+Sages|the\s+Sages|The\s+Rabbis|the\s+Rabbis|A\s+Divine\s+Voice|The\s+tanna"
    r"|Beit\s+Hillel|Beit\s+Shammai|Ben\s+Petora|Ben\s+Azzai|Ben\s+Zoma"
    r"|Reish\s+Lakish|Rabban\s+(?:Gamliel|Shimon(?:\s+ben\s+Gamliel)?|Yochanan(?:\s+ben\s+Zakkai)?)"
    r"|Rabbi\s+[A-Z][a-z']+(?:\s+(?:ben|bar)\s+[A-Z][a-z']+)?"
    r"|Rav\s+[A-Z][a-z']+(?:\s+(?:bar|ben)\s+[A-Z][a-z']+)?"
    r"|Rava|Abaye|Shmuel|Ulla|Rabba(?:\s+bar\s+[A-Z][a-z']+)?|Hillel|Shammai|Mar\s+[A-Z][a-z']+"
    r")\s+"
    r"(?:then\s+|also\s+|further\s+|indeed\s+|however\s+)?"
    r"(?:say|said|says|ask|asks|asked|answer|answers|answered|replied|replies|reply|taught|teaches|teach|hold|holds|held|object|objects|objected|raise|raises|raised|challenged|challenges|stated|states|state|explained|explains|explain|ruled|rules|rule|argued|argues|argue|stood|responded|responds|emerged|inquired|wondered|countered|added|noted|notes|commented|exclaimed|told|retorted|interpreted|interprets|maintains|maintained|asserts|asserted|derives|derived|cites|cited|disagrees|disagreed|proved|proves|concludes|concluded|rejects|rejected|permits|permitted|forbids|forbade|deems|deemed|renders|rendered)\b"
)


def norm_talmud_spk(who: str) -> str:
    w = clean_ws(who)
    low = w.lower()
    if low == "the gemara":
        return "Stam_Gemara"
    if low in ("the mishna", "the tanna"):
        return "Mishna_Voice"
    if low in ("the sages", "the rabbis"):
        return "Sages"
    if low == "a divine voice":
        return "Bat_Kol"
    return w


def strip_html(s: str) -> str:
    return clean_ws(html.unescape(re.sub(r"<[^>]+>", "", s)))


def extract_bold_only(s: str) -> str:
    bolds = re.findall(r"<b>(.*?)</b>", s, flags=re.S)
    return clean_ws(html.unescape(re.sub(r"<[^>]+>", "", " ".join(bolds))))


def parse_talmud_segments(segments: List[str], bold_only: bool = False) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    raw_turns: List[Dict[str, Any]] = []
    stats = {"named_sage": 0, "commentator_layer": 0, "inherited": 0}
    cur_spk = "Stam_Gemara"

    for seg_i, seg in enumerate(segments):
        if not isinstance(seg, str):
            continue
        full_txt = strip_html(seg)
        if len(full_txt) < 15:
            continue
        matches = list(SPEAKER_PAT_TALMUD.finditer(full_txt))
        if not matches:
            txt_use = extract_bold_only(seg) if bold_only else full_txt
            if len(txt_use) >= 20:
                raw_turns.append({"speaker": cur_spk, "text": txt_use, "section": f"seg_{seg_i}"})
                stats["inherited"] += 1
            continue

        if bold_only:
            first_spk = norm_talmud_spk(matches[0].group("who"))
            cur_spk = first_spk
            btxt = extract_bold_only(seg)
            if len(btxt) >= 20:
                raw_turns.append({"speaker": first_spk, "text": btxt, "section": f"seg_{seg_i}"})
                stats["commentator_layer" if first_spk in ("Stam_Gemara", "Mishna_Voice") else "named_sage"] += 1
            continue

        if matches[0].start() > 25:
            prefix = clean_ws(full_txt[: matches[0].start()])
            if len(prefix) >= 20:
                raw_turns.append({"speaker": cur_spk, "text": prefix, "section": f"seg_{seg_i}"})
                stats["inherited"] += 1
        for mi, m in enumerate(matches):
            spk = norm_talmud_spk(m.group("who"))
            cur_spk = spk
            end = matches[mi + 1].start() if mi + 1 < len(matches) else len(full_txt)
            chunk = clean_ws(full_txt[m.start() : end])
            if len(chunk) >= 20:
                raw_turns.append({"speaker": spk, "text": chunk, "section": f"seg_{seg_i}"})
                stats["commentator_layer" if spk in ("Stam_Gemara", "Mishna_Voice") else "named_sage"] += 1
    return raw_turns, stats


def fetch_sefaria_sugya(raw_dir: str, ref: str) -> List[str]:
    safe_name = ref.replace(" ", "_").replace(":", "_")
    url = f"https://www.sefaria.org/api/v3/texts/{urllib.parse.quote(ref)}?version=english"
    data = json.loads(fetch_cached(raw_dir, url, f"talmud/{safe_name}.json", timeout=30))
    versions = data.get("versions", [])
    if not versions:
        return []
    flat: List[str] = []

    def flatten(x: Any) -> None:
        if isinstance(x, str):
            flat.append(x)
        elif isinstance(x, list):
            for el in x:
                flatten(el)

    flatten(versions[0].get("text", []))
    return flat


def ingest_talmud(raw_dir: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    traces: List[Dict[str, Any]] = []
    exclusions: List[Dict[str, Any]] = []
    total_stats: collections.Counter[str] = collections.Counter()

    def worker(item: Tuple[str, str, str, str, str]) -> Tuple[str, List[str], Optional[str]]:
        ref = item[0]
        try:
            return ref, fetch_sefaria_sugya(raw_dir, ref), None
        except Exception as exc:
            return ref, [], str(exc)

    fetched: Dict[str, Tuple[List[str], Optional[str]]] = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        for ref, segs, err in ex.map(worker, TALMUD_SUGYOT):
            fetched[ref] = (segs, err)

    for ref, title, outcome, prop_a, prop_b in TALMUD_SUGYOT:
        segs, err = fetched[ref]
        if err or not segs:
            exclusions.append({"cohort": "talmud_bavli", "raw_id": ref, "category": "fetch_or_empty", "reason": err or "Empty Sefaria response."})
            continue
        raw_turns, st = parse_talmud_segments(segs, bold_only=False)
        for k, v in st.items():
            total_stats[k] += v

        spk_counts = collections.Counter(t["speaker"] for t in raw_turns)
        if len(spk_counts) > 9:
            keep = {s for s, _ in spk_counts.most_common(8)}
            for t in raw_turns:
                if t["speaker"] not in keep:
                    t["speaker"] = "Other_Sage"

        packed, bounds = pack_exchange_rounds(raw_turns, min_round_chars=200, max_rounds=45)
        n_rounds = len({t["round"] for t in packed})
        spks = sorted({t["speaker"] for t in packed})
        if n_rounds < 4 or len(spks) < 2:
            exclusions.append({"cohort": "talmud_bavli", "raw_id": ref, "category": "insufficient_rounds_or_speakers", "reason": f"Yielded T={n_rounds}, N={len(spks)}."})
            continue

        spk_types = {s: ("commentator_layer" if s in ("Stam_Gemara", "Mishna_Voice") else "historical_sage") for s in spks}
        raw_bold, _ = parse_talmud_segments(segs, bold_only=True)
        if len(spk_counts) > 9:
            keep = {s for s, _ in spk_counts.most_common(8)}
            for t in raw_bold:
                if t["speaker"] not in keep:
                    t["speaker"] = "Other_Sage"
        packed_bold, bounds_bold = pack_exchange_rounds(raw_bold, min_round_chars=120, max_rounds=45)
        has_bold = len({t["round"] for t in packed_bold}) >= 4 and len({t["speaker"] for t in packed_bold}) >= 2

        slug = ref.lower().replace(".", "_").replace("-", "_")
        prim_id = f"talmud::{slug}"
        bold_id = f"talmud::{slug}::bold_core" if has_bold else None
        traces.append({
            "trace_id": prim_id,
            "cohort": "talmud_bavli",
            "work": f"{ref.replace('_', ' ')} — {title}",
            "variant": "primary",
            "paired_trace_id": bold_id,
            "authorship": "compiled_dialectic",
            "speaker_types": spk_types,
            "sage_eras": {s: ("Tanna" if s in TANNAIM else ("Commentator" if spk_types[s] == "commentator_layer" else "Amora_or_Other")) for s in spks},
            "outcome": outcome,
            "outcome_flag": "interpretive",
            "provenance": {"translator": "William Davidson Edition (Rabbi Adin Steinsaltz)", "edition": f"Sefaria API v3 ({ref})", "source_archive": "Sefaria", "source_url": f"https://www.sefaria.org/{ref}", "license": "CC-BY-NC", "attribution_counts": st},
            "prop_a": prop_a,
            "prop_b": prop_b,
            "scene_boundaries": bounds,
            "raw_turn_count": len(raw_turns),
            "T": n_rounds,
            "N": len(spks),
            "speakers": spks,
            "turns": packed,
        })
        if has_bold:
            bspks = sorted({t["speaker"] for t in packed_bold})
            traces.append({
                "trace_id": bold_id,
                "cohort": "talmud_bavli",
                "work": f"{ref.replace('_', ' ')} — {title} (Literal Bold Core)",
                "variant": "alt_bold_core",
                "paired_trace_id": prim_id,
                "authorship": "compiled_dialectic",
                "speaker_types": {s: ("commentator_layer" if s in ("Stam_Gemara", "Mishna_Voice") else "historical_sage") for s in bspks},
                "outcome": outcome,
                "outcome_flag": "interpretive",
                "provenance": {"edition": f"Sefaria v3 <b> literal core only ({ref})"},
                "prop_a": prop_a,
                "prop_b": prop_b,
                "scene_boundaries": bounds_bold,
                "raw_turn_count": len(raw_bold),
                "T": len({t["round"] for t in packed_bold}),
                "N": len(bspks),
                "speakers": bspks,
                "turns": packed_bold,
            })

    total_u = max(1, sum(total_stats.values()))
    audit_info = {
        "total_raw_utterances": sum(total_stats.values()),
        "breakdown": dict(total_stats),
        "explicit_attribution_rate": round((total_stats["named_sage"] + total_stats["commentator_layer"]) / total_u, 4),
        "named_sage_share": round(total_stats["named_sage"] / total_u, 4),
    }
    return traces, exclusions, audit_info


ANALECTS_SPK_MAP = [
    (r"\b(?:The\s+Master|Master|Confucius|K'ung|Kung)\b", "Confucius"),
    (r"\b(?:Tsze-lu|Tzu-lu|Chung\s+Yu|Yu\s+asked|Chi-lu)\b", "Zilu"),
    (r"\b(?:Tsze-kung|Tzu-kung|Sze|Tz'u)\b", "Zigong"),
    (r"\b(?:Yen\s+Y[uü]an|Yen\s+Hui|Hui)\b", "Yan Hui"),
    (r"\b(?:philosopher\s+Tsang|Tsang|Tseng-tzu|Tseng)\b", "Zengzi"),
    (r"\b(?:Tsze-hsia|Tzu-hsia)\b", "Zixia"),
    (r"\b(?:Tsze-chang|Tzu-chang)\b", "Zizhang"),
    (r"\b(?:philosopher\s+Yu|Yu-tzu)\b", "Youzi"),
    (r"\b(?:Tsai\s+Wo|Tsai\s+Yu|Tsai-wo)\b", "Zai Wo"),
    (r"\b(?:Jan\s+Yu|Jan\s+Ch'iu|Ch'iu|Jan\s+Chiu)\b", "Ran You"),
    (r"\b(?:Fan\s+Ch'ih|Fan\s+Chih)\b", "Fan Chi"),
    (r"\b(?:Chi\s+K'ang|Chi\s+Kang|K'ang-tzu)\b", "Ji Kangzi"),
    (r"\b(?:Duke\s+Ai)\b", "Duke Ai"),
    (r"\b(?:Duke\s+Ting)\b", "Duke Ding"),
    (r"\b(?:Duke\s+Ching)\b", "Duke Jing"),
    (r"\b(?:Duke\s+Ling)\b", "Duke Ling"),
    (r"\b(?:Chung-kung|Jan\s+Yung)\b", "Zhonggong"),
    (r"\b(?:Min\s+Tsze-ch'ien|Min\s+Tzu-ch'ien)\b", "Min Ziqian"),
    (r"\b(?:Tsze-yu|Tzu-yu)\b", "Ziyou"),
    (r"\b(?:Tsze-ch'in|Tzu-ch'in)\b", "Ziqin"),
    (r"\b(?:Mang\s+I|Meng\s+I|Mang\s+Wu|Meng\s+Wu)\b", "Meng Family"),
]

ANALECTS_PROPS = (
    "Moral cultivation through ritual propriety (li), filial piety, and humaneness (ren) forms the true foundation of personal and political order.",
    "External rank, expediency, material gain, or rigid legal enforcement outweighs inward virtue and traditional ritual.",
)


def norm_analects_spk(clause: str) -> str:
    for pat, canon in ANALECTS_SPK_MAP:
        if re.search(pat, clause, re.I):
            return canon
    return "Interlocutor"


def parse_analects_book_text(body: str, book_label: str) -> List[Dict[str, Any]]:
    body = re.sub(r"\[Footnote[^\]]*\]", "", body)
    body = re.sub(r"\[\d+\]", "", body)
    parts = re.split(r"(?m)(?=^\s*(?:CHAP(?:TER)?\.?\s+[IVXLC]+\.?|\d{1,2}\.\s+))", body)
    cue_re = re.compile(
        r"(?:^|(?<=[.?!;:\n])\s*)([A-Z][A-Za-z'\-\s]{1,32}?)\s+(?:said|asked|replied|answered|inquired|observed|remarked|exclaimed)\b"
    )
    raw_turns: List[Dict[str, Any]] = []
    for part in parts:
        p = clean_ws(part)
        if len(p) < 25:
            continue
        p_clean = re.sub(r"^(?:CHAP(?:TER)?\.?\s+[IVXLC]+\.?\s*(?:\d+\.?\s*)?|\d{1,2}\.\s*)", "", p)
        matches = list(cue_re.finditer(p_clean))
        for mi, m in enumerate(matches):
            end = matches[mi + 1].start() if mi + 1 < len(matches) else len(p_clean)
            seg = clean_ws(p_clean[m.start() : end])
            if len(seg) >= 18:
                raw_turns.append({"speaker": norm_analects_spk(m.group(1)), "text": seg, "section": book_label})
    return raw_turns


def split_analects_books(txt: str) -> Dict[int, str]:
    m_end = re.search(r"\*\*\*\s*END OF THE PROJECT GUTENBERG", txt)
    if m_end:
        txt = txt[: m_end.start()]
    romans = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV", "XVI", "XVII", "XVIII", "XIX", "XX"]
    pat = re.compile(r"(?m)^\s*BOOK\s+(" + "|".join(reversed(romans)) + r")\b.*$")
    all_m = list(pat.finditer(txt))
    b1_indices = [i for i, m in enumerate(all_m) if m.group(1) == "I"]
    book_matches = all_m[b1_indices[-1] :] if b1_indices else all_m
    roman_to_int = {r: i + 1 for i, r in enumerate(romans)}
    books: Dict[int, str] = {}
    for i, m in enumerate(book_matches):
        bnum = roman_to_int[m.group(1)]
        if bnum in books:
            continue
        end = book_matches[i + 1].start() if i + 1 < len(book_matches) else len(txt)
        books[bnum] = txt[m.end() : end]
    return books


def ingest_analects(raw_dir: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    legge_books = split_analects_books(fetch_cached(raw_dir, "https://www.gutenberg.org/cache/epub/3330/pg3330.txt", "chinese/analects_legge_3330.txt"))
    lyall_books = split_analects_books(fetch_cached(raw_dir, "https://www.gutenberg.org/cache/epub/24055/pg24055.txt", "chinese/analects_lyall_24055.txt"))
    traces, exclusions = [], []

    for bnum in range(1, 21):
        b_label = f"Book_{bnum}"
        raw_leg = parse_analects_book_text(legge_books.get(bnum, ""), b_label)
        raw_lya = parse_analects_book_text(lyall_books.get(bnum, ""), b_label)
        p_leg, b_leg = pack_exchange_rounds(raw_leg, min_round_chars=120, max_rounds=30)
        p_lya, b_lya = pack_exchange_rounds(raw_lya, min_round_chars=120, max_rounds=30)
        t_leg, s_leg = len({t["round"] for t in p_leg}), sorted({t["speaker"] for t in p_leg})
        if t_leg < 4 or len(s_leg) < 2:
            exclusions.append({"cohort": "chinese_classics", "raw_id": f"analects::legge::book{bnum}", "category": "insufficient_rounds_or_speakers", "reason": f"Analects Book {bnum} yielded T={t_leg}, N={len(s_leg)}."})
            continue

        t_lya, s_lya = len({t["round"] for t in p_lya}), sorted({t["speaker"] for t in p_lya})
        has_pair = t_lya >= 4 and len(set(s_leg) & set(s_lya)) >= 2
        prim_id = f"chinese::analects_book{bnum:02d}::legge"
        alt_id = f"chinese::analects_book{bnum:02d}::lyall" if has_pair else None
        traces.append({
            "trace_id": prim_id, "cohort": "chinese_classics", "subcorpus": "analects", "work": f"Analects Book {bnum}",
            "variant": "primary", "paired_trace_id": alt_id, "authorship": "compiled_dialectic",
            "speaker_types": {s: "historical_sage" for s in s_leg}, "outcome": "position_refinement", "outcome_flag": "interpretive",
            "provenance": {"translator": "James Legge (1861)", "edition": "Project Gutenberg #3330", "source_archive": "Project Gutenberg", "source_url": "https://www.gutenberg.org/cache/epub/3330/pg3330.txt", "license": "Public Domain"},
            "prop_a": ANALECTS_PROPS[0], "prop_b": ANALECTS_PROPS[1], "scene_boundaries": b_leg,
            "raw_turn_count": len(raw_leg), "T": t_leg, "N": len(s_leg), "speakers": s_leg, "turns": p_leg,
        })
        if has_pair:
            traces.append({
                "trace_id": alt_id, "cohort": "chinese_classics", "subcorpus": "analects", "work": f"Analects Book {bnum}",
                "variant": "alt_translation", "paired_trace_id": prim_id, "authorship": "compiled_dialectic",
                "speaker_types": {s: "historical_sage" for s in s_lya}, "outcome": "position_refinement", "outcome_flag": "interpretive",
                "provenance": {"translator": "Leonard A. Lyall (1909)", "edition": "Project Gutenberg #24055", "source_archive": "Project Gutenberg", "source_url": "https://www.gutenberg.org/cache/epub/24055/pg24055.txt", "license": "Public Domain"},
                "prop_a": ANALECTS_PROPS[0], "prop_b": ANALECTS_PROPS[1], "scene_boundaries": b_lya,
                "raw_turn_count": len(raw_lya), "T": t_lya, "N": len(s_lya), "speakers": s_lya, "turns": p_lya,
            })
    return traces, exclusions


MENCIUS_SPK_MAP = [
    (r"\bMencius\b", "Mencius"),
    (r"\b(?:king\s+H[uü]i|The\s+king)\b", "King"),
    (r"\b(?:king\s+Hs[uü]an)\b", "King Xuan"),
    (r"\b(?:Kung-sun\s+Ch'ow|Kung-sun\s+Chou)\b", "Gongsun Chou"),
    (r"\b(?:Wan\s+Chang)\b", "Wan Zhang"),
    (r"\b(?:Kaou-tsze|Kao-tzu|Gaozi)\b", "Gaozi"),
    (r"\b(?:Kung-too|Kung-tu)\b", "Gongduzi"),
    (r"\b(?:Duke\s+Wan|Duke\s+Wen|The\s+duke)\b", "Duke Wen"),
    (r"\b(?:Ch'in\s+Seang|Ch'in\s+Tsin|Ch'in\s+Tae)\b", "Chen"),
    (r"\b(?:Yoh-ching|Yo-cheng)\b", "Yuezheng"),
    (r"\b(?:P'ang\s+Kang|P'eng\s+Keng)\b", "Peng Geng"),
    (r"\b(?:Tae\s+Puh-shing|Tai\s+Pu-sheng)\b", "Dai Busheng"),
    (r"\b(?:Ch'un-yu\s+K'wan)\b", "Chunyu Kun"),
]
MENCIUS_PROPS = (
    "Human nature is innately oriented toward benevolence and righteousness (ren, yi), and humane governance wins the people's hearts.",
    "Self-interest, material profit, military compulsion, or morally neutral human nature governs practical politics and conduct.",
)


def ingest_mencius(raw_dir: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    titles = "|".join(f"The_Chinese_Classics/Volume_2/The_Works_of_Mencius/chapter{i:02d}" for i in range(1, 15))
    batch_url = "https://en.wikisource.org/w/api.php?action=query&prop=revisions&rvprop=content&rvslots=main&format=json&formatversion=2&titles=" + urllib.parse.quote(titles, safe="|")
    pages = json.loads(fetch_cached(raw_dir, batch_url, "chinese/mencius_all14_batch.json", timeout=30))["query"]["pages"]

    chapters: Dict[int, str] = {}
    for p in pages:
        m_num = re.search(r"chapter(\d{2})$", p.get("title", ""))
        if m_num and p.get("revisions"):
            rev = p["revisions"][0]
            chapters[int(m_num.group(1))] = rev.get("slots", {}).get("main", {}).get("content", "") or rev.get("content", "")

    cue_re = re.compile(r"(?:^|(?<=[.?!;:])\s+)([A-Z][A-Za-z'\-\s]{1,34}?)\s+(?:said|replied|asked|answered|inquired|continued|added|observed|exclaimed)\b")
    traces, exclusions = [], []
    for ch_num in range(1, 15):
        wt = chapters.get(ch_num, "")
        wt = re.sub(r"\{\{header.*?\}\}", "", wt, flags=re.S)
        wt = re.sub(r"\{\{lang\|zh\|[^}]*\}\}", "", wt)
        wt = re.sub(r"\{\{[^}]*\}\}", "", wt)
        wt = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", wt)
        wt = re.sub(r"<[^>]+>", " ", wt)
        paras = [clean_ws(p) for p in re.split(r"\n\s*\n", wt) if len(clean_ws(p)) >= 35]

        raw_turns: List[Dict[str, Any]] = []
        cur_spk = "Mencius"
        for para in paras:
            if len(para) < 40 and not re.search(r"said|replied|asked", para, re.I):
                continue
            ms = list(cue_re.finditer(para))
            if not ms:
                raw_turns.append({"speaker": cur_spk, "text": para, "section": f"Ch_{ch_num}"})
                continue
            for mi, m in enumerate(ms):
                spk = next((canon for pat, canon in MENCIUS_SPK_MAP if re.search(pat, m.group(1), re.I)), "Interlocutor")
                cur_spk = spk
                end = ms[mi + 1].start() if mi + 1 < len(ms) else len(para)
                seg = clean_ws(para[m.start() : end])
                if len(seg) >= 25:
                    raw_turns.append({"speaker": spk, "text": seg, "section": f"Ch_{ch_num}"})

        packed, bounds = pack_exchange_rounds(raw_turns, min_round_chars=180, max_rounds=35)
        n_r, spks = len({t["round"] for t in packed}), sorted({t["speaker"] for t in packed})
        if n_r < 4 or len(spks) < 2:
            exclusions.append({"cohort": "chinese_classics", "raw_id": f"mencius::chapter{ch_num:02d}", "category": "insufficient_rounds_or_speakers", "reason": f"Mencius chapter {ch_num:02d} yielded T={n_r}, N={len(spks)}."})
            continue
        traces.append({
            "trace_id": f"chinese::mencius_ch{ch_num:02d}::legge", "cohort": "chinese_classics", "subcorpus": "mencius",
            "work": f"Mencius Chapter {ch_num}", "variant": "primary", "paired_trace_id": None, "authorship": "compiled_dialectic",
            "speaker_types": {s: "historical_sage" for s in spks}, "outcome": "concession" if ch_num in (1, 2, 11) else "position_refinement", "outcome_flag": "interpretive",
            "provenance": {"translator": "James Legge (1861)", "edition": f"Wikisource The Chinese Classics Vol. 2 (chapter{ch_num:02d})", "source_archive": "Wikisource", "source_url": f"https://en.wikisource.org/wiki/The_Chinese_Classics/Volume_2/The_Works_of_Mencius/chapter{ch_num:02d}", "license": "Public Domain"},
            "prop_a": MENCIUS_PROPS[0], "prop_b": MENCIUS_PROPS[1], "scene_boundaries": bounds,
            "raw_turn_count": len(raw_turns), "T": n_r, "N": len(spks), "speakers": spks, "turns": packed,
        })
    return traces, exclusions


ZHUANGZI_SPK_MAP = [
    (r"\bChuang\s+Tz[uŭ]\b", "Zhuangzi"), (r"\bHui\s+Tz[uŭ]\b", "Huizi"), (r"\bConfucius\b", "Confucius"),
    (r"\bLao\s+Tz[uŭ]\b", "Laozi"), (r"\bYen\s+Hui\b", "Yan Hui"), (r"\bLieh\s+Tz[uŭ]\b", "Liezi"),
    (r"\bTz[uŭ]\s+Kung\b", "Zigong"), (r"\bTz[uŭ]\s+Lu\b", "Zilu"), (r"\bTz[uŭ]\s+Ch'i\b", "Ziqi"),
    (r"\bTz[uŭ]\s+Yu\b", "Ziyu"), (r"\bDuke\s+[A-Z][a-z]+\b", "Duke"), (r"\b(?:King|Prince|Emperor)\b", "Ruler"),
]
ZHUANGZI_PROPS = (
    "True freedom and harmony arise from spontaneous alignment with the Dao, dissolving rigid conventional distinctions and utility.",
    "Structured moral conventions, artificial naming, and utilitarian striving define human excellence and social order.",
)


def ingest_zhuangzi(raw_dir: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    giles_txt = fetch_cached(raw_dir, "https://www.gutenberg.org/cache/epub/59709/pg59709.txt", "chinese/zhuangzi_giles.txt")
    m_end = re.search(r"\*\*\*\s*END OF THE PROJECT GUTENBERG", giles_txt)
    if m_end:
        giles_txt = giles_txt[: m_end.start()]
    ch_matches = list(re.finditer(r"(?m)^\s*CHAPTER\s+([IVXLC]+)\.\s*$", giles_txt))
    cue_re = re.compile(
        r"(?:(?:said|replied|answered|asked|exclaimed|cried|observed|inquired|retorted|continued)\s+([A-Z][A-Za-z'ŭü\-\s]{1,28}?)(?=[,.:;?!\"])"
        r"|(?:^|(?<=[.?!;:\n])\s*)([A-Z][A-Za-z'ŭü\-\s]{1,28}?)\s+(?:said|replied|answered|asked|exclaimed|cried|observed|inquired|retorted|continued)\b)"
    )
    traces, exclusions = [], []
    for ci, m in enumerate(ch_matches):
        roman = m.group(1)
        end = ch_matches[ci + 1].start() if ci + 1 < len(ch_matches) else len(giles_txt)
        paras = [clean_ws(p) for p in re.split(r"\n\s*\n", giles_txt[m.end() : end]) if len(clean_ws(p)) >= 40]
        raw_turns = []
        for para in paras:
            if para.startswith("_Argument_") or para.startswith("["):
                continue
            ms = list(cue_re.finditer(para))
            if not ms:
                continue
            who_raw = (ms[0].group(1) or ms[0].group(2) or "").strip()
            spk = next((canon for pat, canon in ZHUANGZI_SPK_MAP if re.search(pat, who_raw, re.I)), "Interlocutor")
            raw_turns.append({"speaker": spk, "text": para, "section": f"Ch_{roman}"})

        packed, bounds = pack_exchange_rounds(raw_turns, min_round_chars=180, max_rounds=30)
        n_r, spks = len({t["round"] for t in packed}), sorted({t["speaker"] for t in packed})
        if n_r < 4 or len(spks) < 2:
            exclusions.append({"cohort": "chinese_classics", "raw_id": f"zhuangzi::giles::ch_{roman}", "category": "monologue_or_insufficient_dialogue", "reason": f"Zhuangzi Chapter {roman} yielded T={n_r}, N={len(spks)}."})
            continue
        traces.append({
            "trace_id": f"chinese::zhuangzi_ch{ci+1:02d}::giles", "cohort": "chinese_classics", "subcorpus": "zhuangzi",
            "work": f"Zhuangzi Chapter {roman}", "variant": "primary", "paired_trace_id": None, "authorship": "compiled_dialectic",
            "speaker_types": {s: "authored_character" for s in spks}, "outcome": "unresolved", "outcome_flag": "interpretive",
            "provenance": {"translator": "Herbert A. Giles (1889)", "edition": "Project Gutenberg #59709", "source_archive": "Project Gutenberg", "source_url": "https://www.gutenberg.org/cache/epub/59709/pg59709.txt", "license": "Public Domain"},
            "prop_a": ZHUANGZI_PROPS[0], "prop_b": ZHUANGZI_PROPS[1], "scene_boundaries": bounds,
            "raw_turn_count": len(raw_turns), "T": n_r, "N": len(spks), "speakers": spks, "turns": packed,
        })

    exclusions.extend([
        {"cohort": "chinese_classics", "raw_id": "zhuangzi::legge_ia_sbe39_40", "category": "ocr_corrupted", "reason": "IA DjVu OCR of Legge SBE Vols. 39-40 shows heavy corruption; excluded from 2-translation pairing."},
        {"cohort": "chinese_classics", "raw_id": "mozi::all", "category": "no_clean_pd_etext", "reason": "No clean public-domain English e-text of Mozi available."},
    ])
    return traces, exclusions


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Ingest Wave 2 philosophical cohorts (Descartes, Talmud Bavli, Chinese Classics) and merge with Wave 1.")
    parser.add_argument("--output-dir", default=None)
    args = parser.parse_args(argv)

    out_dir = resolve_output_dir(args.output_dir, default_dir=DEFAULT_PHILOSOPHICAL_DIR)
    raw_dir = os.path.join(out_dir, "raw")
    corpora_dir = os.path.join(out_dir, "corpora")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(corpora_dir, exist_ok=True)

    t0 = time.perf_counter()
    d_tr, d_ex = ingest_descartes(raw_dir)
    t_tr, t_ex, t_audit = ingest_talmud(raw_dir)
    a_tr, a_ex = ingest_analects(raw_dir)
    m_tr, m_ex = ingest_mencius(raw_dir)
    z_tr, z_ex = ingest_zhuangzi(raw_dir)

    wave2_traces = d_tr + t_tr + a_tr + m_tr + z_tr
    wave2_excl = d_ex + t_ex + a_ex + m_ex + z_ex
    wave3_skips = [
        {"cohort": "buddhist_debate", "raw_id": "buddhist_debate::all", "category": "skipped_by_user_ruling", "reason": "Wave 3 skipped in Wave 1+2 benchmark scope."},
        {"cohort": "modern_exchanges", "raw_id": "modern_exchanges::all", "category": "skipped_by_user_ruling", "reason": "Wave 3 skipped in Wave 1+2 benchmark scope."},
    ]

    with open(os.path.join(corpora_dir, "wave2_traces.json"), "w", encoding="utf-8") as fh:
        json.dump({"elapsed_s": round(time.perf_counter() - t0, 2), "talmud_attribution_audit": t_audit, "traces": wave2_traces, "exclusions": wave2_excl}, fh, indent=2)

    w1 = json.load(open(os.path.join(corpora_dir, "wave1_traces.json"), "r", encoding="utf-8"))
    all_traces = w1["traces"] + wave2_traces
    all_excl = w1["exclusions"] + wave2_excl + wave3_skips
    tids = [tr["trace_id"] for tr in all_traces]
    assert len(tids) == len(set(tids)), "Duplicate trace_id detected."
    tid_set = set(tids)
    for tr in all_traces:
        pid = tr.get("paired_trace_id")
        if pid is not None and pid not in tid_set:
            raise AssertionError(f"Broken paired_trace_id: {tr['trace_id']} -> {pid}")

    merged_path = os.path.join(corpora_dir, "all_philosophical_traces.json")
    with open(merged_path, "w", encoding="utf-8") as fh:
        json.dump({
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "waves_included": ["wave1", "wave2"],
            "waves_skipped": ["wave3"],
            "talmud_attribution_audit": t_audit,
            "traces": all_traces,
            "exclusions": all_excl,
        }, fh, indent=2)

    prim_cnt = sum(1 for tr in all_traces if tr["variant"] == "primary")
    print(f"Wave 2 ingestion + merge finished in {time.perf_counter() - t0:.1f}s -> {merged_path}")
    print(f"TOTAL: {len(all_traces)} traces ({prim_cnt} primary + {len(all_traces) - prim_cnt} paired/ablation), {len(all_excl)} exclusions.")


if __name__ == "__main__":
    main()
