from __future__ import annotations

import collections
import html
import json
import os
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

UA = "KLensResearchBenchmark/1.0 (https://github.com/newtesterdood/KLens) python-urllib/3"
LANGS: Tuple[str, ...] = ("zh", "en", "fr", "de")

ZH_MENCIUS_TITLES = [
    "孟子/梁惠王上", "孟子/梁惠王下",
    "孟子/公孫丑上", "孟子/公孫丑下",
    "孟子/滕文公上", "孟子/滕文公下",
    "孟子/離婁上", "孟子/離婁下",
    "孟子/萬章上", "孟子/萬章下",
    "孟子/告子上", "孟子/告子下",
    "孟子/盡心上", "孟子/盡心下",
]

MENCIUS_EN_MAP = [
    (r"\bMencius\b", "Mencius"),
    (r"\b(?:king\s+(?:Hs[uü]an|Xuan)|king\s+of\s+(?:Ch'i|Qi))\b", "King_Xuan"),
    (r"\b(?:king\s+(?:H[uü]i|Hsiang|Xiang)|The\s+king)\b", "King"),
    (r"\b(?:Kung-sun\s+Ch'ow|Kung-sun\s+Chou|Gong\s*Sun\s*Chou|Sun\s+Chou|Chou)\b", "Gongsun_Chou"),
    (r"\b(?:Wan\s+Chang|Wan\s+Zhang|Kuang\s+Zhang|\bZhang\b)", "Wan_Zhang"),
    (r"\b(?:Kaou-tsze|Kao-tzu|Gao\s*Zi|Gaozi|\bGao\b)", "Gaozi"),
    (r"\b(?:Kung-too|Kung-tu|Gong\s*Du(?:\s*Zi)?)\b", "Gongduzi"),
    (r"\b(?:Duke\s+(?:Wan|Wen)|The\s+duke)\b", "Duke_Wen"),
    (r"\b(?:Ch'in\s+(?:Seang|Tsin|Tae|Kea)|Chen\s+(?:Xiang|Zhen|Dai|Jia)|\bXiang\b)\b", "Chen"),
    (r"\b(?:Yoh-ching|Yo-cheng|Yo-chAng|Yue\s*Zheng)\b", "Yuezheng"),
    (r"\b(?:P'ang\s+Kang|P'eng\s+Keng|Peng\s+Geng|\bGeng\b|\bKeng\b)\b", "Peng_Geng"),
    (r"\b(?:Tae\s+Puh-shing|Tai\s+Pu-sheng|Dai\s+Bu\s*Sheng)\b", "Dai_Busheng"),
    (r"\b(?:Ch'un-yu\s+K'wan|Chun\s*Yu\s*Kun|\bKun\b)\b", "Chunyu_Kun"),
    (r"\bConfucius\b", "Confucius"),
]

MENCIUS_ZH_MAP = [
    (r"孟子", "Mencius"),
    (r"齊宣王|宣王|齊王", "King_Xuan"),
    (r"梁惠王|惠王|梁襄王|王", "King"),
    (r"公孫丑", "Gongsun_Chou"),
    (r"萬章", "Wan_Zhang"),
    (r"告子", "Gaozi"),
    (r"公都子", "Gongduzi"),
    (r"滕文公|文公|公", "Duke_Wen"),
    (r"陳相|陳臻|陳代|陳賈", "Chen"),
    (r"樂正子", "Yuezheng"),
    (r"彭更", "Peng_Geng"),
    (r"戴不勝", "Dai_Busheng"),
    (r"淳于髡", "Chunyu_Kun"),
    (r"孔子", "Confucius"),
]

MENCIUS_FR_MAP = [
    (r"\bMENG-TSEU\b", "Mencius"),
    (r"\b(?:Siouan-wang|roi\s+de\s+Thsi)\b", "King_Xuan"),
    (r"\b(?:Hoe[ïi]-wang|Siang-wang|Le\s+roi|roi)\b", "King"),
    (r"\bK(?:ou|o)ng-sun-tcheou\b", "Gongsun_Chou"),
    (r"\bW(?:an|en)-tchang\b", "Wan_Zhang"),
    (r"\bKao-tseu\b", "Gaozi"),
    (r"\bK(?:ou|o)ng-tou(?:-tseu)?\b", "Gongduzi"),
    (r"\b(?:Wen-kong|Le\s+duc|duc)\b", "Duke_Wen"),
    (r"\b(?:Tchin-siang|Tchin-tsin|Tchin-ta[ïi]|Tchin-kia|Tchin-tseu|\bSiang\b)\b", "Chen"),
    (r"\b(?:Yo|Lo)-tching(?:-tseu)?\b", "Yuezheng"),
    (r"\bPheng-keng\b", "Peng_Geng"),
    (r"\bTa[ïi]-pou-ching\b", "Dai_Busheng"),
    (r"\bChun-yu-k(?:h)?ouen\b", "Chunyu_Kun"),
    (r"\bKHOUNG-TSEU\b", "Confucius"),
]

MENCIUS_DE_MAP = [
    (r"\b(?:Mong\s+Ds[ïi]|Meister\s+Meng)\b", "Mencius"),
    (r"\b(?:König\s+Süan|Süan\s+von\s+Tsi|König\s+von\s+Tsi)\b", "King_Xuan"),
    (r"\b(?:König\s+Hui|König\s+Siang|Der\s+König|König)\b", "King"),
    (r"\bGung-Sun\s+Tschou\b", "Gongsun_Chou"),
    (r"\bWan\s+Dschang\b", "Wan_Zhang"),
    (r"\bGau\s+Ds[ïi]\b", "Gaozi"),
    (r"\bGung-Du(?:\s+Ds[ïi])?\b", "Gongduzi"),
    (r"\b(?:Herzog\s+Wen|Der\s+Herzog|Herzog)\b", "Duke_Wen"),
    (r"\b(?:Tschen\s+Siang|Tschen\s+Dschen|Tschen\s+Dai|Tschen\s+Gia)\b", "Chen"),
    (r"\bYo\s+Dscheng(?:\s+Ds[ïi])?\b", "Yuezheng"),
    (r"\bPong\s+Gong\b", "Peng_Geng"),
    (r"\bDai\s+Bu-Scheng\b", "Dai_Busheng"),
    (r"\bSchun-Yü\s+Kun\b", "Chunyu_Kun"),
    (r"\b(?:Meister\s+Kung|Kung\s+Ds[ïi])\b", "Confucius"),
]

ZHUANGZI_CHAPTER_META = [
    (1, "I", "莊子/逍遙遊", "1.+Esoterisches/Buch+I"),
    (2, "II", "莊子/齊物論", "1.+Esoterisches/Buch+II"),
    (4, "IV", "莊子/人間世", "1.+Esoterisches/Buch+IV"),
    (5, "V", "莊子/德充符", "1.+Esoterisches/Buch+V"),
    (6, "VI", "莊子/大宗師", "1.+Esoterisches/Buch+VI"),
    (7, "VII", "莊子/應帝王", "1.+Esoterisches/Buch+VII"),
    (12, "XII", "莊子/天地", "2.+Exoterisches/Buch+XII"),
    (13, "XIII", "莊子/天道", "2.+Exoterisches/Buch+XIII"),
    (14, "XIV", "莊子/天運", "2.+Exoterisches/Buch+XIV"),
    (17, "XVII", "莊子/秋水", "2.+Exoterisches/Buch+XVII"),
    (18, "XVIII", "莊子/至樂", "2.+Exoterisches/Buch+XVIII"),
    (19, "XIX", "莊子/達生", "2.+Exoterisches/Buch+XIX"),
    (20, "XX", "莊子/山木", "2.+Exoterisches/Buch+XX"),
    (21, "XXI", "莊子/田子方", "2.+Exoterisches/Buch+XXI"),
    (22, "XXII", "莊子/知北遊", "2.+Exoterisches/Buch+XXII"),
    (24, "XXIV", "莊子/徐無鬼", "3.+Verschiedenes/Buch+XXIV"),
    (25, "XXV", "莊子/則陽", "3.+Verschiedenes/Buch+XXV"),
    (26, "XXVI", "莊子/外物", "3.+Verschiedenes/Buch+XXVI"),
    (27, "XXVII", "莊子/寓言", "3.+Verschiedenes/Buch+XXVII"),
]

ZHUANGZI_SPK_PATTERNS = {
    "zh": [
        (r"莊子|莊周", "Zhuangzi"), (r"惠子|惠施", "Huizi"), (r"孔子|仲尼", "Confucius"),
        (r"老聃|老子", "Laozi"), (r"顏回|顏淵", "Yan_Hui"), (r"列子|列禦寇", "Liezi"),
        (r"子貢", "Zigong"), (r"子路", "Zilu"), (r"子綦|南郭子綦", "Ziqi"), (r"子游|顏成子游", "Ziyu"),
        (r"河伯", "River_God"), (r"北海若|若", "North_Sea"), (r"公|侯", "Duke"), (r"王|帝|君", "Ruler"),
    ],
    "en": [
        (r"\bChuang\s+Tz[uŭ]\b", "Zhuangzi"), (r"\bHui\s+Tz[uŭ]\b", "Huizi"), (r"\bConfucius\b", "Confucius"),
        (r"\bLao\s+Tz[uŭ]\b", "Laozi"), (r"\bYen\s+Hui\b", "Yan_Hui"), (r"\bLieh\s+Tz[uŭ]\b", "Liezi"),
        (r"\bTz[uŭ]\s+Kung\b", "Zigong"), (r"\bTz[uŭ]\s+Lu\b", "Zilu"), (r"\bTz[uŭ]\s+Ch'i\b", "Ziqi"),
        (r"\bTz[uŭ]\s+Yu\b", "Ziyu"), (r"\bRiver\s+God|Spirit\s+of\s+the\s+River\b", "River_God"),
        (r"\b(?:Ocean|Northern\s+Sea|Jo)\b", "North_Sea"), (r"\bDuke\b", "Duke"), (r"\b(?:King|Prince|Emperor)\b", "Ruler"),
    ],
    "fr": [
        (r"\bTchoang-tzeu|Tchouang-tzeu\b", "Zhuangzi"), (r"\bHoei-tzeu|Houei-tzeu\b", "Huizi"),
        (r"\bConfucius|K’ong-tzeu|K'ong-tzeu\b", "Confucius"), (r"\bLao-tzeu|Lao-tan\b", "Laozi"),
        (r"\bYen-hoei\b", "Yan_Hui"), (r"\bLie-tzeu\b", "Liezi"), (r"\bTzeu-kong\b", "Zigong"),
        (r"\bTzeu-lou\b", "Zilu"), (r"\bTzeu-k’i|Tzeu-ki\b", "Ziqi"), (r"\bTzeu-you\b", "Ziyu"),
        (r"\b(?:Fleuve|Ho-pai)\b", "River_God"), (r"\b(?:Mer\s+du\s+Nord|Océan|Jao)\b", "North_Sea"),
        (r"\b(?:duc|Duc)\b", "Duke"), (r"\b(?:roi|Roi|prince|empereur)\b", "Ruler"),
    ],
    "de": [
        (r"\bDschuang\s+Ds[ïi]\b", "Zhuangzi"), (r"\bHui\s+Ds[ïi]\b", "Huizi"),
        (r"\b(?:Konfuzius|Kung\s+Ds[ïi]|Kung\s+Fu)\b", "Confucius"), (r"\b(?:Lau\s+Ds[ïi]|Lau\s+Dan)\b", "Laozi"),
        (r"\bYen\s+Hui\b", "Yan_Hui"), (r"\bLiä\s+Ds[ïi]\b", "Liezi"), (r"\bDs[ïi]-Gung\b", "Zigong"),
        (r"\bDs[ïi]-Lu\b", "Zilu"), (r"\bDs[ïi]-Ki\b", "Ziqi"), (r"\bDs[ïi]-Yu\b", "Ziyu"),
        (r"\b(?:Flußgott|Flussgott|Herr\s+des\s+Flusses)\b", "River_God"), (r"\b(?:Nordmeer|Herr\s+des\s+Meeres)\b", "North_Sea"),
        (r"\bHerzog\b", "Duke"), (r"\b(?:König|Fürst|Kaiser)\b", "Ruler"),
    ],
}


def clean_ws(s: str) -> str:
    return " ".join(s.split())


def strip_html_tags(s: str) -> str:
    s = re.sub(r"<(script|style|sup|table)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<br\s*/?>|</p>|</div>|</h\d>", "\n\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    return "\n\n".join(clean_ws(p) for p in s.split("\n\n") if clean_ws(p))


def fetch_cached(raw_dir: Path, url: str, rel_path: str, encoding: str = "utf-8", timeout: int = 25, polite_delay: float = 0.0) -> str:
    full = raw_dir / rel_path
    full.parent.mkdir(parents=True, exist_ok=True)
    if not full.exists() or full.stat().st_size == 0:
        last_err: Optional[Exception] = None
        for attempt in range(4):
            if polite_delay > 0 and attempt == 0:
                time.sleep(polite_delay)
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    data = r.read()
                full.write_bytes(data)
                last_err = None
                break
            except Exception as exc:
                last_err = exc
                time.sleep(1.5 * (2 ** attempt))
        if last_err is not None:
            raise last_err
    return full.read_bytes().decode(encoding, errors="replace")


def pack_exchange_rounds(raw_turns: List[Dict[str, Any]], min_round_chars: int = 80, max_rounds: int = 45) -> List[Dict[str, Any]]:
    if not raw_turns:
        return []
    rounds_list: List[Dict[str, List[str]]] = []
    cur: Dict[str, List[str]] = {}
    cur_chars = 0
    for t in raw_turns:
        spk, txt = t["speaker"], clean_ws(t["text"])
        if not txt:
            continue
        if spk in cur and cur_chars >= min_round_chars:
            rounds_list.append(cur)
            cur = {}
            cur_chars = 0
        cur.setdefault(spk, []).append(txt)
        cur_chars += len(txt)
    if cur:
        rounds_list.append(cur)
    if len(rounds_list) > max_rounds:
        stride = (len(rounds_list) + max_rounds - 1) // max_rounds
        merged = []
        for i in range(0, len(rounds_list), stride):
            comb: Dict[str, List[str]] = {}
            for item in rounds_list[i : i + stride]:
                for s, segs in item.items():
                    comb.setdefault(s, []).extend(segs)
            merged.append(comb)
        rounds_list = merged
    out = []
    for r_i, robj in enumerate(rounds_list, 1):
        for s, segs in robj.items():
            out.append({"round": r_i, "speaker": s, "text": " ".join(segs)})
    return out


def match_spk(clause: str, mapping: List[Tuple[str, str]], default: str = "Interlocutor") -> str:
    for pat, canon in mapping:
        if re.search(pat, clause, re.I):
            return canon
    return default


def split_mencius_en_turns(text: str, default_other: str = "Interlocutor") -> List[Tuple[str, str]]:
    cue = re.compile(
        r"(?:^|(?<=[.?!;:\n'\"])\s+)"
        r"([A-Z][A-Za-z'\-\s]{1,32}?)\s+"
        r"(?:said|replied|asked|answered|inquired|continued|added|observed|exclaimed|pursued)\b"
    )
    ms = list(cue.finditer(text))
    if not ms:
        return [("Mencius", clean_ws(text))]
    intro = text[: ms[0].start()]
    inferred_other = match_spk(intro, [x for x in MENCIUS_EN_MAP if x[1] != "Mencius"], default=default_other)
    if inferred_other == default_other:
        first_c = match_spk(ms[0].group(1), [x for x in MENCIUS_EN_MAP if x[1] != "Mencius"], default=default_other)
        if first_c != default_other:
            inferred_other = first_c
    out = []
    for i, m in enumerate(ms):
        spk = match_spk(m.group(1), MENCIUS_EN_MAP, default=inferred_other)
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        seg = clean_ws(text[m.start() : end])
        if seg:
            out.append((spk, seg))
    return out


def split_mencius_zh_turns(text: str) -> Tuple[List[Tuple[str, str]], Dict[str, int]]:
    pat = re.compile(r"([^\s。？！；：「」『』]{0,12}?)(?:對|問|答)?曰[：:]?「")
    ms = list(pat.finditer(text))
    stats = {"explicit": 0, "alternated": 0, "default_mencius": 0}
    if not ms:
        stats["default_mencius"] += 1
        return [("Mencius", clean_ws(text))], stats

    intro = text[: ms[0].start()]
    other_spk = "Interlocutor"
    for pat_s, canon in MENCIUS_ZH_MAP:
        if canon != "Mencius" and re.search(pat_s, intro):
            other_spk = canon
            break

    out: List[Tuple[str, str]] = []
    last_spk: Optional[str] = None
    for i, m in enumerate(ms):
        tail = m.group(1).strip()[-6:]
        spk = None
        for pat_s, canon in MENCIUS_ZH_MAP:
            if re.search(pat_s, tail):
                spk = canon
                stats["explicit"] += 1
                break
        if spk is None:
            if last_spk == "Mencius":
                spk = other_spk
            elif last_spk is not None:
                spk = "Mencius"
            else:
                spk = other_spk if other_spk != "Interlocutor" else "Mencius"
            stats["alternated"] += 1
        last_spk = spk
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        seg = clean_ws(text[m.start() : end])
        if seg:
            out.append((spk, seg))
    return out, stats


def split_mencius_fr_turns(text: str) -> List[Tuple[str, str]]:
    t = re.sub(r"\[MENG-TSEU\]", "MENG-TSEU", text)
    t = re.sub(r"\[[^\]]{1,260}\]", " ", t)
    t = re.sub(r"_([^_]+)_", r"\1", t)
    cue = re.compile(
        r"(?:^|(?<=[.?!;:\n—\-»])\s*)"
        r"((?:MENG-TSEU|Le\s+roi|Le\s+duc|Le\s+prince|[A-ZÉÈÊ][A-Za-zÀ-ÿ'\-\s]{1,28}?))\s+"
        r"(?:dit|répondit|répliqua|ajouta|interrogea|demanda|poursuivit|reprit|s'écria|continua)\b"
    )
    ms = list(cue.finditer(t))
    if not ms:
        return [("Mencius", clean_ws(t))]
    intro = t[: ms[0].start()]
    default_other = match_spk(intro, [x for x in MENCIUS_FR_MAP if x[1] != "Mencius"], default="Interlocutor")
    out = []
    for i, m in enumerate(ms):
        spk = match_spk(m.group(1), MENCIUS_FR_MAP, default=default_other)
        end = ms[i + 1].start() if i + 1 < len(ms) else len(t)
        seg = clean_ws(t[m.start() : end])
        if seg:
            out.append((spk, seg))
    return out


def split_mencius_de_turns(text: str) -> List[Tuple[str, str]]:
    t = re.sub(r"\[\d+\]", " ", text)
    cue = re.compile(
        r"(?:^|(?<=[.?!;:\n«»])\s*)"
        r"((?:Mong\s+Ds[ïi]|Meister\s+Meng|Der\s+König|Der\s+Herzog|König\s+[A-ZÄÖÜ][a-zäöüß]+|Herzog\s+[A-ZÄÖÜ][a-zäöüß]+|[A-ZÄÖÜ][A-Za-zÄÖÜäöüßï'\-\s]{1,26}?))\s+"
        r"(?:sprach|erwiderte|antwortete|fragte|entgegnete|fuhr\s+fort|sagte|rief)\b"
    )
    ms = list(cue.finditer(t))
    if not ms:
        return [("Mencius", clean_ws(t))]
    intro = t[: ms[0].start()]
    default_other = match_spk(intro, [x for x in MENCIUS_DE_MAP if x[1] != "Mencius"], default="Interlocutor")
    out = []
    for i, m in enumerate(ms):
        spk = match_spk(m.group(1), MENCIUS_DE_MAP, default=default_other)
        end = ms[i + 1].start() if i + 1 < len(ms) else len(t)
        seg = clean_ws(t[m.start() : end])
        if seg:
            out.append((spk, seg))
    return out


def parse_zh_wikisource_text(wikitext: str) -> Dict[int, str]:
    wt = re.sub(r"\{\{[^}]*\}\}", "", wikitext, flags=re.S)
    wt = re.sub(r"<[^>]+>", "", wt)
    wt = re.sub(r"-\{([^}]*)\}-", r"\1", wt)
    ms = list(re.finditer(r"(?m)^={2,3}\s*(\d+)\s*={2,3}\s*$", wt))
    pmap: Dict[int, str] = {}
    for i, m in enumerate(ms):
        pnum = int(m.group(1))
        end = ms[i + 1].start() if i + 1 < len(ms) else len(wt)
        txt = clean_ws(wt[m.end() : end])
        if txt:
            pmap[pnum] = txt
    return pmap


def _hanzi_only(s: str) -> str:
    return "".join(re.findall(r"[\u4e00-\u9fff]", s))


def group_zh_en_into_numbered_passages(
    ch_pairs: List[Tuple[str, str]],
    zh_canon: Dict[int, str],
) -> Dict[int, Tuple[str, str]]:
    if not ch_pairs or not zh_canon:
        return {}
    pnums = sorted(zh_canon.keys())
    canon_hanzi = {pn: _hanzi_only(zh_canon[pn]) for pn in pnums}
    buckets: Dict[int, Tuple[List[str], List[str]]] = {pn: ([], []) for pn in pnums}

    cur_idx = 0
    for zh_seg, en_seg in ch_pairs:
        hz = _hanzi_only(zh_seg)
        if not hz:
            continue
        probe = hz[: min(10, len(hz))]
        probe_short = hz[: min(6, len(hz))]
        best_idx = None
        for offset in range(0, min(5, len(pnums) - cur_idx)):
            chz = canon_hanzi[pnums[cur_idx + offset]]
            if probe in chz or (len(probe_short) >= 4 and probe_short in chz):
                best_idx = cur_idx + offset
                break
        if best_idx is None:
            s_bi = {hz[k : k + 2] for k in range(max(0, len(hz) - 1))}
            best_sc, best_i = -1.0, cur_idx
            for offset in range(0, min(5, len(pnums) - cur_idx)):
                chz = canon_hanzi[pnums[cur_idx + offset]]
                c_bi = {chz[k : k + 2] for k in range(max(0, len(chz) - 1))}
                sc = len(s_bi & c_bi) / max(1, len(s_bi))
                if sc > best_sc:
                    best_sc, best_i = sc, cur_idx + offset
            best_idx = best_i if best_sc >= 0.25 else cur_idx
        cur_idx = best_idx
        pn = pnums[cur_idx]
        buckets[pn][0].append(zh_seg)
        buckets[pn][1].append(en_seg)

    return {pn: (" ".join(zs), " ".join(es)) for pn, (zs, es) in buckets.items() if zs and es}


def split_zhuangzi_turns(text: str, lang: str) -> List[Dict[str, Any]]:
    mapping = ZHUANGZI_SPK_PATTERNS[lang]
    if lang == "zh":
        pat = re.compile(r"([^\s。？！；：「」『』]{0,10}?)(?:對|問|答)?曰[：:]?「")
        ms = list(pat.finditer(text))
        out = []
        for i, m in enumerate(ms):
            spk = match_spk(m.group(1)[-6:], mapping, default="Interlocutor")
            end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
            seg = clean_ws(text[m.start() : end])
            if len(seg) >= 10:
                out.append({"speaker": spk, "text": seg})
        return out
    if lang == "en":
        cue = re.compile(
            r"(?:(?:said|replied|answered|asked|exclaimed|cried|observed|inquired|retorted|continued)\s+([A-Z][A-Za-z'ŭü\-\s]{1,28}?)(?=[,.:;?!\"])"
            r"|(?:^|(?<=[.?!;:\n])\s*)([A-Z][A-Za-z'ŭü\-\s]{1,28}?)\s+(?:said|replied|answered|asked|exclaimed|cried|observed|inquired|retorted|continued)\b)"
        )
        paras = [clean_ws(p) for p in re.split(r"\n\s*\n", text) if len(clean_ws(p)) >= 35 and not clean_ws(p).startswith(("_Argument_", "["))]
        out = []
        for p in paras:
            ms = list(cue.finditer(p))
            if ms:
                who = (ms[0].group(1) or ms[0].group(2) or "").strip()
                out.append({"speaker": match_spk(who, mapping, default="Interlocutor"), "text": p})
        return out
    if lang == "fr":
        cue = re.compile(r"([A-ZÉÈÊ][A-Za-zÀ-ÿ'’\-\s]{1,26}?)\s+(?:dit|répondit|demanda|répliqua|ajouta|interrogea|s'écria|reprit)\b")
        paras = [clean_ws(p) for p in re.split(r"\n\s*\n", text) if len(clean_ws(p)) >= 35]
        out = []
        for p in paras:
            ms = list(cue.finditer(p))
            for i, m in enumerate(ms):
                end = ms[i + 1].start() if i + 1 < len(ms) else len(p)
                seg = clean_ws(p[m.start() : end])
                if len(seg) >= 25:
                    out.append({"speaker": match_spk(m.group(1), mapping, default="Interlocutor"), "text": seg})
        return out
    t = re.sub(r"\[\d+\]", " ", text)
    cue = re.compile(r"([A-ZÄÖÜ][A-Za-zÄÖÜäöüßï'\-\s]{1,26}?)\s+(?:sprach|erwiderte|antwortete|fragte|entgegnete|sagte|rief)\b")
    paras = [clean_ws(p) for p in re.split(r"\n\s*\n", t) if len(clean_ws(p)) >= 35]
    out = []
    for p in paras:
        ms = list(cue.finditer(p))
        for i, m in enumerate(ms):
            end = ms[i + 1].start() if i + 1 < len(ms) else len(p)
            seg = clean_ws(p[m.start() : end])
            if len(seg) >= 25:
                out.append({"speaker": match_spk(m.group(1), mapping, default="Interlocutor"), "text": seg})
    return out


def ingest_rosetta_corpus(work_dir: Path) -> Dict[str, Any]:
    """Fetch public-domain, zero-OCR Mencius and Zhuangzi texts across ZH/EN/FR/DE on demand
    and write rosetta_traces.json into work_dir/corpora/ without redistributing raw texts in git."""
    raw_dir = work_dir / "raw"
    out_dir = work_dir / "corpora"
    raw_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    zh_url = "https://zh.wikisource.org/w/api.php?action=query&prop=revisions&rvprop=content&rvslots=main&format=json&formatversion=2&titles=" + urllib.parse.quote("|".join(ZH_MENCIUS_TITLES), safe="|")
    zh_data = json.loads(fetch_cached(raw_dir, zh_url, "mencius_zh_wikisource_all14.json"))
    by_zh_title = {p["title"]: p["revisions"][0]["slots"]["main"]["content"] for p in zh_data["query"]["pages"] if p.get("revisions")}
    zh_canon_all = {i: parse_zh_wikisource_text(by_zh_title.get(t, "")) for i, t in enumerate(ZH_MENCIUS_TITLES, 1)}

    en_titles = "|".join(f"The_Chinese_Classics/Volume_2/The_Works_of_Mencius/chapter{i:02d}" for i in range(1, 15))
    en_url = "https://en.wikisource.org/w/api.php?action=query&prop=revisions&rvprop=content&rvslots=main&format=json&formatversion=2&titles=" + urllib.parse.quote(en_titles, safe="|")
    en_data = json.loads(fetch_cached(raw_dir, en_url, "mencius_en_zh_all14.json"))
    zh_en_raw: Dict[int, List[Tuple[str, str]]] = {}
    for p in en_data["query"]["pages"]:
        m_num = re.search(r"chapter(\d{2})$", p.get("title", ""))
        if not m_num or not p.get("revisions"):
            continue
        ch_num = int(m_num.group(1))
        wt = p["revisions"][0].get("slots", {}).get("main", {}).get("content", "")
        wt = re.sub(r"\{\{header.*?\}\}", "", wt, flags=re.S)
        zh_ms = list(re.finditer(r"\{\{lang\|zh\|([^}]*)\}\}", wt))
        pairs = []
        for idx, zm in enumerate(zh_ms):
            ztxt = clean_ws(zm.group(1))
            if idx == 0 and len(ztxt) <= 6:
                continue
            end_pos = zh_ms[idx + 1].start() if idx + 1 < len(zh_ms) else len(wt)
            etxt = re.sub(r"\{\{[^}]*\}\}", "", wt[zm.end() : end_pos])
            etxt = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", etxt)
            etxt = clean_ws(re.sub(r"<[^>]+>", " ", etxt))
            if ztxt and etxt:
                pairs.append((ztxt, etxt))
        zh_en_raw[ch_num] = pairs

    fr_txt = fetch_cached(raw_dir, "https://www.gutenberg.org/cache/epub/44958/pg44958.txt", "mencius_fr_pauthier_44958.txt")
    m_end = re.search(r"\*\*\*\s*END OF THE PROJECT GUTENBERG", fr_txt)
    if m_end:
        fr_txt = fr_txt[: m_end.start()]
    mt = fr_txt[fr_txt.find("QUATRIÈME LIVRE CLASSIQUE") :]
    ch_ms = list(re.finditer(r"(?m)^CHAPITRE\s+(PREMIER|II|III|IV|V|VI|VII|VIII)\b.*$", mt))
    fr_by_ch: Dict[int, Dict[int, str]] = {}
    for ci, m in enumerate(ch_ms[:14], 1):
        body = mt[m.end() : ch_ms[ci].start() if ci < len(ch_ms) else len(mt)]
        fn_m = re.search(r"(?m)^\[1\]\s+", body)
        if fn_m:
            body = body[: fn_m.start()]
        p_ms = list(re.finditer(r"(?m)^(\d{1,2})\.\s+", body))
        pmap: Dict[int, str] = {}
        for pi, pm in enumerate(p_ms):
            pnum = int(pm.group(1))
            seg = clean_ws(body[pm.end() : p_ms[pi + 1].start() if pi + 1 < len(p_ms) else len(body)])
            if pnum not in pmap and len(seg) >= 20:
                pmap[pnum] = seg
        fr_by_ch[ci] = pmap

    roman_books = ["I", "II", "III", "IV", "V", "VI", "VII"]
    zeno_base = "http://www.zeno.org/Philosophie/M/Meng+Zi/Mong+Ds%C3%AF%3A+Die+Lehrgespr%C3%A4che+des+Meisters+Meng+K%27o"
    passage_jobs: List[Tuple[int, int, str]] = []
    ch_idx = 0
    for rbook in roman_books:
        for part in ("A", "B"):
            ch_idx += 1
            toc_html = fetch_cached(raw_dir, f"{zeno_base}/Buch+{rbook}/Abschnitt+{part}", f"mencius_de/toc_{ch_idx:02d}_{rbook}_{part}.html", encoding="cp1252", polite_delay=0.25)
            prefix = f"/Philosophie/M/Meng+Zi/Mong+Ds%C3%AF%3A+Die+Lehrgespr%C3%A4che+des+Meisters+Meng+K%27o/Buch+{rbook}/Abschnitt+{part}/"
            seen = set()
            for href in re.findall(r'href="([^"]+)"', toc_html):
                if href.startswith(prefix) and href not in seen:
                    seen.add(href)
                    m_p = re.search(r"/(\d{1,2})\.", href)
                    if m_p:
                        passage_jobs.append((ch_idx, int(m_p.group(1)), "http://www.zeno.org" + href))

    def _fetch_de(job: Tuple[int, int, str]):
        ci, pn, u = job
        try:
            h = fetch_cached(raw_dir, u, f"mencius_de/ch{ci:02d}_p{pn:02d}.html", encoding="cp1252", polite_delay=0.22)
            m_main = re.search(r'<div class="zenoCOMain">(.*?)<div class="zenoCOFooter"', h, re.S) or re.search(r'<div class="zenoCOMain">(.*?)</div>\s*<div', h, re.S)
            chunk = m_main.group(1) if m_main else h
            chunk = re.split(r'<hr\b|<div[^>]*Footnote', chunk, maxsplit=1, flags=re.I)[0]
            chunk = re.sub(r"<h[1-4][^>]*>.*?</h[1-4]>", " ", chunk, flags=re.S | re.I)
            return ci, pn, clean_ws(strip_html_tags(chunk)), None
        except Exception as exc:
            return ci, pn, "", str(exc)

    de_by_ch: Dict[int, Dict[int, str]] = collections.defaultdict(dict)
    exclusions: List[Dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=2) as ex:
        for ci, pn, txt, err in ex.map(_fetch_de, passage_jobs):
            if err or len(txt) < 15:
                exclusions.append({"cohort": "rosetta_mencius", "lang": "de", "raw_id": f"mencius::de::ch{ci:02d}_p{pn:02d}", "category": "fetch_or_empty", "reason": err or "empty"})
            else:
                de_by_ch[ci][pn] = txt

    traces: List[Dict[str, Any]] = []
    align_stats = {"total_passages_ref": 0, "matched_all_4": 0, "matched_zh_en": 0, "matched_fr": 0, "matched_de": 0, "wilhelm_missing": 0}
    zh_attr = {"total_passages_checked": 0, "speaker_set_exact_match": 0, "tp": 0, "fp": 0, "fn": 0, "zh_parser_counts": collections.Counter()}

    for ch in range(1, 15):
        fr_p, de_p = fr_by_ch.get(ch, {}), de_by_ch.get(ch, {})
        zh_en_p = group_zh_en_into_numbered_passages(zh_en_raw.get(ch, []), zh_canon_all.get(ch, {}))
        all_pnums = sorted(set(zh_en_p) | set(fr_p) | set(de_p))
        align_stats["total_passages_ref"] += len(all_pnums)

        fixed_cells: Dict[str, List[Dict[str, Any]]] = {lg: [] for lg in LANGS}
        native_turns: Dict[str, List[Dict[str, Any]]] = {lg: [] for lg in LANGS}
        matched_pnums = []

        for pnum in all_pnums:
            has_ze, has_fr, has_de = pnum in zh_en_p, pnum in fr_p, pnum in de_p
            align_stats["matched_zh_en"] += int(has_ze)
            align_stats["matched_fr"] += int(has_fr)
            align_stats["matched_de"] += int(has_de)
            align_stats["wilhelm_missing"] += int(not has_de)

            if has_ze:
                z_txt, e_txt = zh_en_p[pnum]
                en_t = split_mencius_en_turns(e_txt)
                zh_t, zst = split_mencius_zh_turns(z_txt)
                for k, v in zst.items():
                    zh_attr["zh_parser_counts"][k] += v
                en_s, zh_s = {s for s, _ in en_t}, {s for s, _ in zh_t}
                zh_attr["total_passages_checked"] += 1
                zh_attr["speaker_set_exact_match"] += int(en_s == zh_s)
                zh_attr["tp"] += len(en_s & zh_s)
                zh_attr["fp"] += len(zh_s - en_s)
                zh_attr["fn"] += len(en_s - zh_s)
                native_turns["en"].extend({"speaker": s, "text": u} for s, u in en_t)
                native_turns["zh"].extend({"speaker": s, "text": u} for s, u in zh_t)
            if has_fr:
                native_turns["fr"].extend({"speaker": s, "text": u} for s, u in split_mencius_fr_turns(fr_p[pnum]))
            if has_de:
                native_turns["de"].extend({"speaker": s, "text": u} for s, u in split_mencius_de_turns(de_p[pnum]))

            if not (has_ze and has_fr and has_de):
                exclusions.append({"cohort": "rosetta_mencius", "raw_id": f"mencius::ch{ch:02d}::p{pnum:02d}", "category": "not_applicable_alignment_gap", "reason": f"zh_en={has_ze}, fr={has_fr}, de={has_de}"})
                continue

            align_stats["matched_all_4"] += 1
            z_txt, e_txt = zh_en_p[pnum]
            by_lg_spk: Dict[str, Dict[str, str]] = {}
            for lg, turns_l in [
                ("en", split_mencius_en_turns(e_txt)),
                ("zh", split_mencius_zh_turns(z_txt)[0]),
                ("fr", split_mencius_fr_turns(fr_p[pnum])),
                ("de", split_mencius_de_turns(de_p[pnum])),
            ]:
                agg: Dict[str, List[str]] = collections.defaultdict(list)
                for s, u in turns_l:
                    agg[s].append(u)
                by_lg_spk[lg] = {s: " ".join(us) for s, us in agg.items()}

            shared_p = sorted(set(by_lg_spk["en"]) & set(by_lg_spk["zh"]) & set(by_lg_spk["fr"]) & set(by_lg_spk["de"]))
            if len(shared_p) < 2:
                non_m = {lg: [s for s in by_lg_spk[lg] if s != "Mencius"] for lg in LANGS}
                if all(len(non_m[lg]) >= 1 for lg in LANGS) and all("Mencius" in by_lg_spk[lg] for lg in LANGS):
                    named = collections.Counter(s for lg in LANGS for s in non_m[lg] if s != "Interlocutor")
                    canon_other = named.most_common(1)[0][0] if named else non_m["en"][0]
                    for lg in LANGS:
                        if canon_other not in by_lg_spk[lg]:
                            by_lg_spk[lg][canon_other] = " ".join(by_lg_spk[lg][s] for s in non_m[lg])
                    shared_p = sorted({"Mencius", canon_other})
            if not shared_p:
                continue
            matched_pnums.append(pnum)
            r_idx = len(matched_pnums)
            for s in shared_p:
                for lg in LANGS:
                    fixed_cells[lg].append({"round": r_idx, "speaker": s, "text": by_lg_spk[lg][s], "passage": pnum})

        n_r = len({u["round"] for u in fixed_cells["en"]})
        spks = sorted({u["speaker"] for u in fixed_cells["en"]})
        if n_r >= 4 and len(spks) >= 2:
            gid = f"rosetta_mencius::ch{ch:02d}::fixed_aligned"
            for lg in LANGS:
                traces.append({
                    "trace_id": f"{gid}::{lg}",
                    "parallel_group_id": gid,
                    "cohort": "rosetta_mencius",
                    "alignment_mode": "fixed_aligned",
                    "work": f"Mencius Half-Book {ch:02d}",
                    "lang": lg,
                    "translation_style": "original" if lg == "zh" else "literal_scholarly",
                    "T": n_r,
                    "N": len(spks),
                    "speakers": spks,
                    "turns": fixed_cells[lg],
                })

        nat_packed = {lg: pack_exchange_rounds(native_turns[lg], min_round_chars=60 if lg == "zh" else 160, max_rounds=35) for lg in LANGS}
        if all(len({u["round"] for u in nat_packed[lg]}) >= 4 and len({u["speaker"] for u in nat_packed[lg]}) >= 2 for lg in LANGS):
            ngid = f"rosetta_mencius::ch{ch:02d}::native_segmented"
            for lg in LANGS:
                sp_l = sorted({u["speaker"] for u in nat_packed[lg]})
                traces.append({
                    "trace_id": f"{ngid}::{lg}",
                    "parallel_group_id": ngid,
                    "cohort": "rosetta_mencius",
                    "alignment_mode": "native_segmented",
                    "work": f"Mencius Half-Book {ch:02d}",
                    "lang": lg,
                    "translation_style": "original" if lg == "zh" else "literal_scholarly",
                    "T": len({u["round"] for u in nat_packed[lg]}),
                    "N": len(sp_l),
                    "speakers": sp_l,
                    "turns": nat_packed[lg],
                })

    # Zhuangzi 4-language companion
    giles_txt = fetch_cached(raw_dir, "https://www.gutenberg.org/cache/epub/59709/pg59709.txt", "zhuangzi_en_giles_59709.txt")
    m_end = re.search(r"\*\*\*\s*END OF THE PROJECT GUTENBERG", giles_txt)
    if m_end:
        giles_txt = giles_txt[: m_end.start()]
    zz_ms = list(re.finditer(r"(?m)^\s*CHAPTER\s+([IVXLC]+)\.\s*$", giles_txt))
    en_by_roman = {m.group(1): giles_txt[m.end() : zz_ms[i + 1].start() if i + 1 < len(zz_ms) else len(giles_txt)] for i, m in enumerate(zz_ms)}

    fr_idx = json.loads(fetch_cached(raw_dir, "https://fr.wikisource.org/w/api.php?action=parse&page=Les_p%C3%A8res_du_syst%C3%A8me_tao%C3%AFste&prop=links&format=json", "zhuangzi_fr/index.json"))
    fr_title_by_num = {}
    for l in fr_idx["parse"]["links"]:
        t = l["*"]
        m_c = re.search(r"Chapitre\s+(\d{1,2})\.", t)
        if m_c and "Tchoang" in t:
            fr_title_by_num[int(m_c.group(1))] = t

    zz_zh_url = "https://zh.wikisource.org/w/api.php?action=query&prop=revisions&rvprop=content&rvslots=main&format=json&formatversion=2&titles=" + urllib.parse.quote("|".join(x[2] for x in ZHUANGZI_CHAPTER_META), safe="|")
    zz_zh_pages = json.loads(fetch_cached(raw_dir, zz_zh_url, "zhuangzi_zh/all_selected_batch.json"))["query"]["pages"]
    zh_by_title = {}
    for p in zz_zh_pages:
        if p.get("revisions"):
            wt = re.sub(r"<[^>]+>", "", re.sub(r"\{\{[^}]*\}\}", "", p["revisions"][0]["slots"]["main"]["content"]))
            zh_by_title[p["title"]] = wt

    fr_by_num: Dict[int, str] = {}
    for cnum, _, _, _ in ZHUANGZI_CHAPTER_META:
        ft = fr_title_by_num.get(cnum)
        if ft:
            try:
                j = json.loads(fetch_cached(raw_dir, f"https://fr.wikisource.org/w/api.php?action=parse&page={urllib.parse.quote(ft)}&prop=text&format=json", f"zhuangzi_fr/ch{cnum:02d}.json"))
                fr_by_num[cnum] = strip_html_tags(j["parse"]["text"]["*"])
            except Exception as exc:
                exclusions.append({"cohort": "rosetta_zhuangzi", "raw_id": f"zhuangzi::fr::ch{cnum:02d}", "category": "fetch_error", "reason": str(exc)})

    de_zz_base = "http://www.zeno.org/Philosophie/M/Zhuang+Zi+(Dschuang+Dsi)/Das+wahre+Buch+vom+s%C3%BCdlichen+Bl%C3%BCtenland/"
    de_by_num: Dict[int, str] = {}

    def _fetch_zz_de(item):
        cnum, _, _, zpath = item
        try:
            toc = fetch_cached(raw_dir, de_zz_base + zpath, f"zhuangzi_de/ch{cnum:02d}_toc.html", encoding="cp1252", polite_delay=0.25)
            prefix = f"/Philosophie/M/Zhuang+Zi+(Dschuang+Dsi)/Das+wahre+Buch+vom+s%C3%BCdlichen+Bl%C3%BCtenland/{zpath}/"
            subs = list(dict.fromkeys(h for h in re.findall(r'href="([^"]+)"', toc) if h.startswith(prefix)))
            if not subs:
                m_m = re.search(r'<div class="zenoCOMain">(.*?)<div class="zenoCOFooter"', toc, re.S)
                return cnum, strip_html_tags(m_m.group(1) if m_m else toc), None
            parts = []
            for si, href in enumerate(subs, 1):
                sh = fetch_cached(raw_dir, "http://www.zeno.org" + href, f"zhuangzi_de/ch{cnum:02d}_s{si:02d}.html", encoding="cp1252", polite_delay=0.22)
                m_m = re.search(r'<div class="zenoCOMain">(.*?)<div class="zenoCOFooter"', sh, re.S)
                chunk = re.split(r'<hr\b|<div[^>]*Footnote', m_m.group(1) if m_m else sh, maxsplit=1, flags=re.I)[0]
                chunk = re.sub(r"<h[1-4][^>]*>.*?</h[1-4]>", " ", chunk, flags=re.S | re.I)
                parts.append(strip_html_tags(chunk))
            return cnum, "\n\n".join(parts), None
        except Exception as exc:
            return cnum, "", str(exc)

    with ThreadPoolExecutor(max_workers=2) as ex:
        for cnum, txt, err in ex.map(_fetch_zz_de, ZHUANGZI_CHAPTER_META):
            if not err:
                de_by_num[cnum] = txt

    zz_loaded = 0
    for cnum, roman, ztitle, _ in ZHUANGZI_CHAPTER_META:
        texts = {"zh": zh_by_title.get(ztitle, ""), "en": en_by_roman.get(roman, ""), "fr": fr_by_num.get(cnum, ""), "de": de_by_num.get(cnum, "")}
        if not all(len(texts[lg]) >= 200 for lg in LANGS):
            continue
        turns_by_lg = {lg: pack_exchange_rounds(split_zhuangzi_turns(texts[lg], lg), min_round_chars=60 if lg == "zh" else 160, max_rounds=24) for lg in LANGS}
        shared_spks = sorted(set.intersection(*({u["speaker"] for u in turns_by_lg[lg]} for lg in LANGS)))
        if min(len({u["round"] for u in turns_by_lg[lg]}) for lg in LANGS) < 4 or len(shared_spks) < 2:
            exclusions.append({"cohort": "rosetta_zhuangzi", "raw_id": f"zhuangzi::ch{cnum:02d}", "category": "insufficient_shared_dialogue", "reason": f"shared_speakers={shared_spks}"})
            continue
        zz_loaded += 1
        gid = f"rosetta_zhuangzi::ch{cnum:02d}::native_segmented"
        for lg in LANGS:
            sp_l = sorted({u["speaker"] for u in turns_by_lg[lg]})
            traces.append({
                "trace_id": f"{gid}::{lg}",
                "parallel_group_id": gid,
                "cohort": "rosetta_zhuangzi",
                "alignment_mode": "native_segmented",
                "work": f"Zhuangzi Chapter {roman}",
                "lang": lg,
                "translation_style": "original" if lg == "zh" else ("interpretive_free_translation" if lg in ("en", "fr") else "literary_with_editorial_cuts"),
                "T": len({u["round"] for u in turns_by_lg[lg]}),
                "N": len(sp_l),
                "speakers": sp_l,
                "turns": turns_by_lg[lg],
            })

    tp, fp, fn = zh_attr["tp"], zh_attr["fp"], zh_attr["fn"]
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    f1 = 2 * prec * rec / max(1e-9, prec + rec)
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "mencius_audit": {
            "alignment": {**align_stats, "four_way_alignment_rate": round(align_stats["matched_all_4"] / max(1, align_stats["total_passages_ref"]), 4)},
            "zh_speaker_attribution_vs_en_legge": {
                "passages_checked": zh_attr["total_passages_checked"],
                "exact_speaker_set_match_rate": round(zh_attr["speaker_set_exact_match"] / max(1, zh_attr["total_passages_checked"]), 4),
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1": round(f1, 4),
                "zh_cue_counts": dict(zh_attr["zh_parser_counts"]),
            },
        },
        "zhuangzi_audit": {"candidate_chapters": len(ZHUANGZI_CHAPTER_META), "loaded_4way_chapters": zz_loaded},
        "exclusions": exclusions,
        "traces": traces,
    }
    (out_dir / "rosetta_traces.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
