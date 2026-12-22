from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Callable, Dict, List, Literal, Optional, Sequence, Tuple
import urllib.error
import urllib.parse
import urllib.request

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from klens.causal_stream import CausalStreamLedger

Track = Literal["setting", "character", "event", "narrator"]

TRACK_SETTING: Track = "setting"
TRACK_CHARACTER: Track = "character"
TRACK_EVENT: Track = "event"
TRACK_NARRATOR: Track = "narrator"
VALID_TRACKS: Tuple[Track, ...] = (
    TRACK_SETTING,
    TRACK_CHARACTER,
    TRACK_EVENT,
    TRACK_NARRATOR,
)
NARRATOR_SPEAKER = "[Narrator]"
SETTING_SPEAKER = "[Setting]"
EVENT_SPEAKER = "[Event]"

DIARIZER_TO_LEDGER_TRACK: Dict[str, str] = {
    TRACK_SETTING: "setting_anchor",
    TRACK_CHARACTER: "utterance",
    TRACK_EVENT: "event_shock",
    TRACK_NARRATOR: "prose",
}

_SPEECH_VERBS = (
    "said|asked|replied|answered|whispered|murmured|shouted|yelled|cried|"
    "exclaimed|muttered|observed|remarked|noted|added|continued|insisted|"
    "demanded|pleaded|begged|warned|promised|declared|announced|explained|"
    "interrupted|protested|agreed|sighed|laughed|snapped|growled|breathed|"
    "called|inquired|responded|retorted|countered|urged|argued|suggested|"
    "claimed|admitted|confessed|boasted|taunted|hissed|roared|sobbed|"
    "stammered|stuttered|ventured|wondered|mused|spoke|told|returned|began|"
    "finished|snarled|chided|assented|objected|hesitated"
)

_HONORIFIC = (
    r"(?:(?:Mr|Mrs|Ms|Miss|Dr|Prof|Professor|Sir|Lady|Lord|Captain|Capt|"
    r"General|Colonel|Major|Sergeant|Inspector|Detective|Judge|Father|"
    r"Mother|Brother|Sister|King|Queen|Prince|Princess|Duke|Count|Saint|St)\.?\s+)?"
)
_NAME_BODY = r"[A-Z][A-Za-z'\-]+(?:\s+[A-Z][A-Za-z'\-]+){0,2}"
_PROPER_NAME = rf"{_HONORIFIC}{_NAME_BODY}"
_ROLE_NAME = r"the\s+(?:[a-z]+\s+){0,1}(?:man|woman|boy|girl|captain|stranger|guard|judge|king|queen|doctor|messenger|soldier|servant|clerk|officer|elder|priest|lady|gentleman)"
_PRONOUN = r"(?:he|she|they)"

_NON_SPEAKER_WORDS = frozenset(
    {
        "a",
        "ah",
        "all",
        "an",
        "and",
        "as",
        "at",
        "both",
        "but",
        "chapter",
        "during",
        "each",
        "either",
        "event",
        "everyone",
        "finally",
        "first",
        "for",
        "from",
        "he",
        "her",
        "here",
        "him",
        "his",
        "however",
        "i",
        "if",
        "in",
        "inside",
        "into",
        "it",
        "its",
        "just",
        "later",
        "look",
        "meanwhile",
        "moreover",
        "neither",
        "never",
        "no",
        "none",
        "nothing",
        "now",
        "oh",
        "on",
        "once",
        "one",
        "only",
        "or",
        "other",
        "our",
        "outside",
        "perhaps",
        "prolog",
        "prologue",
        "scene",
        "setting",
        "she",
        "silence",
        "so",
        "some",
        "someone",
        "something",
        "soon",
        "still",
        "suddenly",
        "that",
        "the",
        "their",
        "them",
        "then",
        "there",
        "these",
        "they",
        "this",
        "those",
        "though",
        "thus",
        "time",
        "today",
        "two",
        "until",
        "wait",
        "we",
        "well",
        "what",
        "when",
        "where",
        "which",
        "while",
        "who",
        "why",
        "with",
        "without",
        "yes",
        "yet",
        "you",
        "your",
    }
)

_RESERVED_COLON_PREFIXES = frozenset(
    {
        "note",
        "time",
        "date",
        "location",
        "place",
        "setting",
        "scene",
        "event",
        "action",
        "shock",
        "cue",
        "chapter",
        "act",
        "part",
        "section",
        "summary",
        "context",
        "title",
        "author",
        "http",
        "https",
    }
)

_SETTING_TAG_RE = re.compile(
    r"^\s*\[(?:Setting|Scene|Location|Time|Setting Anchor)\s*:\s*(.+?)\]\s*$",
    re.IGNORECASE,
)
_SLUGLINE_RE = re.compile(
    r"^\s*(?:INT\.|EXT\.|INT\./EXT\.|I/E\.)\s+.+$",
    re.IGNORECASE,
)
_MD_HEADING_RE = re.compile(r"^\s*(#{1,6})\s+(.+?)\s*$")
_CHAPTER_UPPER_RE = re.compile(
    r"^\s*(?:CHAPTER|PROLOGUE|EPILOGUE|PART|BOOK|ACT|SCENE)\b(?:\s+[IVXLCDM\d]+)?(?:[\s.:—–-]+.*)?$"
)
_CHAPTER_TITLE_RE = re.compile(
    r"^\s*(?:Chapter|Part|Act|Scene|Prologue|Epilogue|Book)\s+"
    r"(?:[IVXLCDM]+|\d+|One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|Eleven|Twelve)\b"
    r"(?:\s*[:.—–-]\s*[^\n]{0,80})?\s*$"
)
_PROLOGUE_RE = re.compile(
    r"^\s*(?:Prologue|Epilogue)\s*(?:[:.—–-]\s*[^\n]{0,80})?\s*$",
    re.IGNORECASE,
)
_DIVIDER_RE = re.compile(r"^\s*(?:---+|\*\*\*+|===+)\s*$")

_EVENT_TAG_RE = re.compile(
    r"^\s*\[(?:Event|Action|Shock|Cue)\s*:\s*(.+?)\]\s*$",
    re.IGNORECASE,
)
_EVENT_PREFIX_RE = re.compile(
    r"^\s*(?:EVENT|SHOCK|ACTION)\s*:\s*(.+)$",
    re.IGNORECASE,
)
_STAGE_DIR_BRACKET_RE = re.compile(
    r"^\s*\[(?:Enter|Exit|Exeunt|Aside|Stage|Lights|Curtain|Pause|Silence|Thunder|"
    r"Bell|Knock|Shot|Music|Dies|Falls|Rises|Turns|Whispers|Reads|Hands|Draws|"
    r"Leaves|Arrives|A\s+[a-z]+|The\s+[a-z]+)[^\]]*\]\s*$",
    re.IGNORECASE,
)
_STAGE_DIR_PAREN_RE = re.compile(
    r"^\s*\((?:Enter|Exit|Exeunt|Aside|To\s+[A-Z]\w*|Pause|Silence|Laughs|Sighs|"
    r"Weeping|Rising|Turning|Looking|A\s+knock|Thunder|Curtain)[^)]*\)\s*$",
    re.IGNORECASE,
)
_SHOCK_SENTENCE_RE = re.compile(
    r"(?:^(?:Suddenly|All at once|Without warning)\b.*?"
    r"(?:exploded|shattered|collapsed|struck|burst|rang out|tolled|sounded|died|"
    r"fell|arrived|attacked|erupted|alarm|verdict|earthquake|storm|gunshot|cannon|"
    r"bell|trumpet|crash|fire|thunder))|"
    r"(?:\b(?:alarm sounded|gunshot rang|explosion shook|verdict was announced|"
    r"earthquake struck|courier burst in|bells began to toll)\b)",
    re.IGNORECASE,
)

_MD_SPEAKER_RE = re.compile(
    r"^\s*\*\*([A-Za-z0-9_.'\- ]{1,40})\*\*\s*:\s*(.+?)\s*$"
)
_BRACKET_SPEAKER_RE = re.compile(
    r"^\s*\[([A-Z][A-Za-z0-9_.'\- ]{0,35})\]\s+(.+?)\s*$"
)
_COLON_SPEAKER_RE = re.compile(
    r"^\s*([A-Z][A-Z0-9_.'\- ]{1,30}|[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\s*:\s*(.+?)\s*$"
)
_UPPER_CUE_RE = re.compile(r"^\s*([A-Z][A-Z0-9_.'\- ]{1,28})\s*$")
_UPPER_CUE_EXCLUDE = frozenset(
    {
        "THE END",
        "END",
        "FINIS",
        "FADE IN",
        "FADE OUT",
        "CUT TO",
        "DISSOLVE TO",
        "INTERMISSION",
        "PROLOGUE",
        "EPILOGUE",
    }
)

_POST_QUOTE_VERB_NAME_RE = re.compile(
    rf"^\s*[,;—–-]?\s*(?:{_SPEECH_VERBS})\s+({_PROPER_NAME}|{_ROLE_NAME}|{_PRONOUN})\b([^.!?\n]*[.!?]?)",
    re.IGNORECASE,
)
_POST_QUOTE_NAME_VERB_RE = re.compile(
    rf"^\s*[,;—–-]?\s*({_PROPER_NAME}|{_ROLE_NAME}|{_PRONOUN})\s+(?:[a-z]+\s+)?(?:{_SPEECH_VERBS})\b([^.!?\n]*[.!?]?)",
    re.IGNORECASE,
)
_PRE_QUOTE_NAME_VERB_RE = re.compile(
    rf"({_PROPER_NAME}|{_ROLE_NAME}|{_PRONOUN})\s+(?:[a-z]+\s+)?(?:{_SPEECH_VERBS})\b[^.!?\n\"']{{0,60}}[,:]?\s*$",
    re.IGNORECASE,
)
_ACTION_BEAT_AFTER_RE = re.compile(
    rf"^\s*({_PROPER_NAME})\s+[a-z]{{2,}}(?:s|ed|ing)?\b[^.!?\n]*[.!?]?"
)
_ACTION_BEAT_BEFORE_RE = re.compile(
    rf"({_PROPER_NAME})\s+[a-z]{{2,}}(?:s|ed|ing)?\b[^.!?\n\"']*?[.!?]\s*$"
)
_PROPER_NAME_FIND_RE = re.compile(rf"\b({_PROPER_NAME})\b")
_QUOTED_SPAN_RE = re.compile(r'"([^"\n]+)"')


@dataclass(frozen=True)
class DiarizedTurn:
    round_id: int
    speaker: str
    text: str
    track: Track
    confidence: float
    chapter: Optional[str] = None
    turn_index: int = 0
    attribution_method: str = "rules"

    def __post_init__(self) -> None:
        if self.track not in VALID_TRACKS:
            raise ValueError(
                f"Invalid track {self.track!r}; expected one of {VALID_TRACKS}."
            )
        clamped = min(1.0, max(0.0, float(self.confidence)))
        object.__setattr__(self, "confidence", clamped)
        object.__setattr__(self, "round_id", int(self.round_id))
        object.__setattr__(self, "turn_index", int(self.turn_index))


@dataclass
class DiarizationResult:
    title: str
    backend: str
    narrator_mode: str
    turns: List[DiarizedTurn]
    speakers: List[str]
    track_counts: Dict[str, int]
    chapters: List[str]

    def to_klens_turns(
        self, include_narrator_in_manifold: bool = False
    ) -> List[Dict[str, Any]]:
        include_narrator = bool(include_narrator_in_manifold) or (
            self.narrator_mode == "manifold"
        )
        out: List[Dict[str, Any]] = []
        for turn in self.turns:
            if turn.track == TRACK_CHARACTER:
                keep = True
            elif turn.track == TRACK_NARRATOR and include_narrator:
                keep = True
            else:
                keep = False
            if not keep:
                continue
            out.append(
                {
                    "round_id": turn.round_id,
                    "speaker": turn.speaker,
                    "text": turn.text,
                    "track": turn.track,
                    "confidence": turn.confidence,
                    "chapter": turn.chapter,
                    "turn_index": turn.turn_index,
                    "attribution_method": turn.attribution_method,
                }
            )
        return out

    def to_causal_ledger(
        self,
        encoder_fn: Optional[Callable[[Sequence[str]], np.ndarray]] = None,
    ) -> CausalStreamLedger:
        texts = [t.text for t in self.turns]
        vectors = _encode_turn_texts(texts, encoder_fn=encoder_fn)
        dim = int(vectors.shape[1]) if vectors.ndim == 2 and vectors.shape[0] > 0 else 16
        ledger = CausalStreamLedger(dim=dim)

        for idx, turn in enumerate(self.turns):
            ledger_track = DIARIZER_TO_LEDGER_TRACK[turn.track]
            vec = vectors[idx] if idx < len(vectors) else np.zeros(dim, dtype=float)
            scene_id = turn.chapter or "scene_1"
            meta: Dict[str, Any] = {
                "diarizer_track": turn.track,
                "confidence": turn.confidence,
                "turn_index": turn.turn_index,
                "attribution_method": turn.attribution_method,
            }
            if turn.chapter is not None:
                meta["chapter"] = turn.chapter
            if turn.track == TRACK_SETTING:
                meta["label"] = turn.chapter or turn.text
            elif turn.track == TRACK_EVENT:
                meta["label"] = turn.text[:80]

            ledger.append(
                track=ledger_track,
                speaker=turn.speaker,
                text=turn.text,
                vector=vec,
                round_id=turn.round_id,
                scene_id=scene_id,
                metadata=meta,
            )
        return ledger

    def to_klens_json(self) -> Dict[str, Any]:
        klens_turns = self.to_klens_turns()
        valid_rounds = sorted({int(t["round_id"]) for t in klens_turns})
        fallback_round = valid_rounds[0] if valid_rounds else 1
        valid_round_set = set(valid_rounds)

        context_blocks: List[Dict[str, Any]] = []
        for idx, turn in enumerate(self.turns):
            mapped_round = (
                turn.round_id
                if turn.round_id in valid_round_set
                else fallback_round
            )
            context_blocks.append(
                {
                    "id": f"blk_{idx + 1}",
                    "round_id": mapped_round,
                    "kind": DIARIZER_TO_LEDGER_TRACK[turn.track],
                    "speaker_name": turn.speaker,
                    "text": turn.text,
                    "attribution": {
                        "method": turn.attribution_method,
                        "confidence": turn.confidence,
                    },
                }
            )

        return {
            "title": self.title,
            "domain": "narrative",
            "backend": self.backend,
            "narrator_mode": self.narrator_mode,
            "speakers": list(self.speakers),
            "chapters": list(self.chapters),
            "track_counts": dict(self.track_counts),
            "turns": klens_turns,
            "all_turns": [asdict(t) for t in self.turns],
            "context_blocks": context_blocks,
            "metadata": {
                "backend": self.backend,
                "narrator_mode": self.narrator_mode,
                "track_counts": dict(self.track_counts),
                "chapters": list(self.chapters),
            },
        }

    def save_json(self, path: str) -> str:
        parent = os.path.dirname(os.path.abspath(path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        payload = self.to_klens_json()
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
        return str(path)


def _deterministic_hash_vectors(texts: Sequence[str], dim: int = 16) -> np.ndarray:
    mat = np.zeros((len(texts), dim), dtype=float)
    for row_idx, raw in enumerate(texts):
        tokens = re.findall(r"[A-Za-z0-9']+", raw.lower())
        if not tokens:
            mat[row_idx, 0] = 1.0
            continue
        vec = np.zeros(dim, dtype=float)
        for tok in tokens:
            digest = hashlib.sha256(tok.encode("utf-8")).digest()
            bucket = int.from_bytes(digest[:4], "little") % dim
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[bucket] += sign
        norm = float(np.linalg.norm(vec))
        mat[row_idx] = vec / norm if norm > 1e-12 else np.eye(1, dim, 0)[0]
    return mat


def _encode_turn_texts(
    texts: Sequence[str],
    encoder_fn: Optional[Callable[[Sequence[str]], np.ndarray]] = None,
) -> np.ndarray:
    if not texts:
        return np.zeros((0, 16), dtype=float)

    if encoder_fn is not None:
        if hasattr(encoder_fn, "encode_texts"):
            arr = np.asarray(encoder_fn.encode_texts(texts), dtype=float)
        else:
            try:
                candidate = encoder_fn(texts)
                arr = np.asarray(candidate, dtype=float)
                if arr.ndim != 2 or arr.shape[0] != len(texts):
                    raise ValueError
            except Exception:
                rows = [
                    np.asarray(encoder_fn(t), dtype=float).ravel() for t in texts
                ]
                arr = np.vstack(rows)
        if arr.ndim == 1:
            arr = arr.reshape(len(texts), -1)
        if arr.shape[1] == 0:
            return _deterministic_hash_vectors(texts)
        norms = np.linalg.norm(arr, axis=1)
        zero_rows = norms <= 1e-12
        if np.any(zero_rows):
            fallback = _deterministic_hash_vectors(texts, dim=arr.shape[1])
            arr = arr.copy()
            arr[zero_rows] = fallback[zero_rows]
        return arr

    non_empty = [t.strip() for t in texts if t.strip()]
    if non_empty:
        try:
            vec = TfidfVectorizer(max_features=32)
            vec.fit(non_empty)
            mat = vec.transform([t if t.strip() else " " for t in texts]).toarray()
            if mat.ndim == 2 and mat.shape[1] > 0:
                norms = np.linalg.norm(mat, axis=1)
                zero_rows = norms <= 1e-12
                if np.any(zero_rows):
                    fallback = _deterministic_hash_vectors(
                        texts, dim=mat.shape[1]
                    )
                    mat[zero_rows] = fallback[zero_rows]
                return mat.astype(float)
        except Exception:
            pass
    return _deterministic_hash_vectors(texts)


def _normalize_text(text: str) -> str:
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = cleaned.replace("\u201c", '"').replace("\u201d", '"')
    cleaned = cleaned.replace("\u2018", "'").replace("\u2019", "'")
    return cleaned


def _clean_speaker_name(raw: str) -> str:
    name = " ".join(raw.strip().strip("*[]:,.-").split())
    if name.lower().startswith("the "):
        return " ".join(w.capitalize() for w in name.split())
    return name


def _is_valid_speaker_name(name: str) -> bool:
    cleaned = _clean_speaker_name(name)
    if not cleaned:
        return False
    low = cleaned.lower()
    if low in _NON_SPEAKER_WORDS or low in _RESERVED_COLON_PREFIXES:
        return False
    if len(cleaned) > 45:
        return False
    return True


def _extract_heading_label(line: str) -> Optional[str]:
    m_set = _SETTING_TAG_RE.match(line)
    if m_set:
        return " ".join(m_set.group(1).split())
    if _SLUGLINE_RE.match(line):
        return " ".join(line.strip().split())
    m_md = _MD_HEADING_RE.match(line)
    if m_md:
        return " ".join(m_md.group(2).split())
    if _CHAPTER_UPPER_RE.match(line):
        return " ".join(line.strip().split())
    if _CHAPTER_TITLE_RE.match(line):
        return " ".join(line.strip().split())
    if _PROLOGUE_RE.match(line):
        return " ".join(line.strip().split())
    return None


def _extract_event_text(line: str) -> Optional[str]:
    m_tag = _EVENT_TAG_RE.match(line)
    if m_tag:
        return " ".join(m_tag.group(1).split())
    m_pref = _EVENT_PREFIX_RE.match(line)
    if m_pref:
        return " ".join(m_pref.group(1).split())
    if _STAGE_DIR_BRACKET_RE.match(line):
        return " ".join(line.strip()[1:-1].split())
    if _STAGE_DIR_PAREN_RE.match(line):
        return " ".join(line.strip()[1:-1].split())
    return None


def _extract_script_dialogue(line: str) -> Optional[Tuple[str, str]]:
    m_md = _MD_SPEAKER_RE.match(line)
    if m_md:
        spk = _clean_speaker_name(m_md.group(1))
        if _is_valid_speaker_name(spk):
            return spk, " ".join(m_md.group(2).split())

    m_br = _BRACKET_SPEAKER_RE.match(line)
    if m_br:
        inner = m_br.group(1).strip()
        if ":" not in inner and not _STAGE_DIR_BRACKET_RE.match(f"[{inner}]"):
            spk = _clean_speaker_name(inner)
            if _is_valid_speaker_name(spk):
                return spk, " ".join(m_br.group(2).split())

    m_col = _COLON_SPEAKER_RE.match(line)
    if m_col:
        raw_spk = m_col.group(1).strip()
        if raw_spk.lower() not in _RESERVED_COLON_PREFIXES:
            spk = _clean_speaker_name(raw_spk)
            if _is_valid_speaker_name(spk):
                return spk, " ".join(m_col.group(2).split())
    return None


def _group_blocks(text: str) -> List[Tuple[str, str]]:
    lines = _normalize_text(text).split("\n")
    blocks: List[Tuple[str, str]] = []
    prose_buf: List[str] = []

    def flush_prose() -> None:
        if prose_buf:
            joined = " ".join(prose_buf).strip()
            if joined:
                blocks.append(("prose", joined))
            prose_buf.clear()

    idx = 0
    n = len(lines)
    while idx < n:
        raw_line = lines[idx]
        line = raw_line.strip()
        if not line:
            flush_prose()
            idx += 1
            continue

        if _DIVIDER_RE.match(line):
            flush_prose()
            blocks.append(("divider", line))
            idx += 1
            continue

        if _extract_heading_label(line) is not None:
            flush_prose()
            blocks.append(("setting", line))
            idx += 1
            continue

        if _extract_event_text(line) is not None:
            flush_prose()
            blocks.append(("event", line))
            idx += 1
            continue

        if _extract_script_dialogue(line) is not None:
            flush_prose()
            blocks.append(("script", line))
            idx += 1
            continue

        m_cue = _UPPER_CUE_RE.match(line)
        if (
            m_cue
            and line not in _UPPER_CUE_EXCLUDE
            and idx + 1 < n
            and lines[idx + 1].strip()
            and _extract_heading_label(lines[idx + 1].strip()) is None
            and not _DIVIDER_RE.match(lines[idx + 1].strip())
        ):
            flush_prose()
            cue_spk = _clean_speaker_name(m_cue.group(1))
            dlg_parts: List[str] = []
            idx += 1
            while idx < n:
                nxt = lines[idx].strip()
                if (
                    not nxt
                    or _DIVIDER_RE.match(nxt)
                    or _extract_heading_label(nxt) is not None
                    or _extract_event_text(nxt) is not None
                    or _extract_script_dialogue(nxt) is not None
                    or (
                        _UPPER_CUE_RE.match(nxt) is not None
                        and nxt not in _UPPER_CUE_EXCLUDE
                    )
                ):
                    break
                dlg_parts.append(nxt)
                idx += 1
            if dlg_parts and _is_valid_speaker_name(cue_spk):
                blocks.append(("script", f"{cue_spk}: {' '.join(dlg_parts)}"))
            continue

        if line.startswith('"') and prose_buf:
            combined_prev = " ".join(prose_buf)
            if combined_prev.count('"') % 2 == 0:
                flush_prose()

        prose_buf.append(line)
        idx += 1

    flush_prose()
    return blocks


@dataclass
class _DraftTurn:
    track: Track
    speaker: str
    text: str
    confidence: float
    chapter: Optional[str]
    attribution_method: str
    chapter_boundary: bool = False
    needs_disambiguation: bool = False


class _SpeakerTracker:
    def __init__(self) -> None:
        self.last_speaker: Optional[str] = None
        self.prev_speaker: Optional[str] = None
        self.recent_named: List[str] = []
        self.narrator_gap: int = 0

    def reset_scene(self) -> None:
        self.last_speaker = None
        self.prev_speaker = None
        self.narrator_gap = 0

    def record_speaker(self, speaker: str) -> None:
        if self.last_speaker and self.last_speaker != speaker:
            self.prev_speaker = self.last_speaker
        self.last_speaker = speaker
        self.narrator_gap = 0
        if speaker in self.recent_named:
            self.recent_named.remove(speaker)
        self.recent_named.append(speaker)

    def note_narrator(self, text: str) -> None:
        self.narrator_gap += 1
        for m in _PROPER_NAME_FIND_RE.finditer(text):
            cand = _clean_speaker_name(m.group(1))
            if _is_valid_speaker_name(cand):
                if cand in self.recent_named:
                    self.recent_named.remove(cand)
                self.recent_named.append(cand)

    def resolve_pronoun(self, local_context: str = "") -> Tuple[str, float, str]:
        local_names = [
            _clean_speaker_name(m.group(1))
            for m in _PROPER_NAME_FIND_RE.finditer(local_context)
            if _is_valid_speaker_name(m.group(1))
        ]
        if local_names:
            return local_names[-1], 0.85, "rules_pronoun"
        if self.prev_speaker and self.last_speaker and self.narrator_gap <= 3:
            return self.prev_speaker, 0.78, "rules_pronoun"
        if self.recent_named:
            return self.recent_named[-1], 0.68, "rules_pronoun"
        if self.last_speaker:
            return self.last_speaker, 0.60, "rules_pronoun"
        return "Speaker_1", 0.40, "rules_fallback"

    def resolve_unattributed(self, local_context: str = "") -> Tuple[str, float, str]:
        if self.prev_speaker and self.last_speaker and self.narrator_gap <= 2:
            return self.prev_speaker, 0.74, "rules_alternating"
        local_names = [
            _clean_speaker_name(m.group(1))
            for m in _PROPER_NAME_FIND_RE.finditer(local_context)
            if _is_valid_speaker_name(m.group(1))
        ]
        if local_names:
            return local_names[-1], 0.65, "rules_context"
        if self.last_speaker and self.narrator_gap <= 2:
            return self.last_speaker, 0.58, "rules_continuity"
        if self.recent_named:
            return self.recent_named[-1], 0.52, "rules_context"
        return "Speaker_1", 0.40, "rules_fallback"


def _split_prose_sentences(text: str) -> List[str]:
    stripped = text.strip()
    if not stripped:
        return []
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\[])", stripped)
    return [p.strip() for p in parts if p.strip()]


def _parse_prose_block(
    paragraph: str,
    chapter: Optional[str],
    tracker: _SpeakerTracker,
) -> List[_DraftTurn]:
    matches = list(_QUOTED_SPAN_RE.finditer(paragraph))
    if not matches:
        turns: List[_DraftTurn] = []
        for sent in _split_prose_sentences(paragraph):
            if _SHOCK_SENTENCE_RE.search(sent):
                turns.append(
                    _DraftTurn(
                        track=TRACK_EVENT,
                        speaker=EVENT_SPEAKER,
                        text=sent,
                        confidence=0.82,
                        chapter=chapter,
                        attribution_method="rules_event_cue",
                    )
                )
            else:
                tracker.note_narrator(sent)
                turns.append(
                    _DraftTurn(
                        track=TRACK_NARRATOR,
                        speaker=NARRATOR_SPEAKER,
                        text=sent,
                        confidence=0.95,
                        chapter=chapter,
                        attribution_method="rules_prose",
                    )
                )
        if len(turns) > 1 and all(t.track == TRACK_NARRATOR for t in turns):
            merged = " ".join(t.text for t in turns)
            return [
                _DraftTurn(
                    track=TRACK_NARRATOR,
                    speaker=NARRATOR_SPEAKER,
                    text=merged,
                    confidence=0.95,
                    chapter=chapter,
                    attribution_method="rules_prose",
                )
            ]
        return turns

    out: List[_DraftTurn] = []
    n_quotes = len(matches)
    gap_texts: List[str] = []
    prev_end = 0
    for m in matches:
        gap_texts.append(paragraph[prev_end : m.start()])
        prev_end = m.end()
    gap_texts.append(paragraph[prev_end:])

    consumed_gaps = [False] * len(gap_texts)
    q_idx = 0
    while q_idx < n_quotes:
        quote_text = " ".join(matches[q_idx].group(1).split())
        pre_gap = gap_texts[q_idx] if not consumed_gaps[q_idx] else ""
        post_gap = gap_texts[q_idx + 1]

        speaker: Optional[str] = None
        conf = 0.75
        method = "rules_alternating"
        needs_disambig = False
        local_before = paragraph[: matches[q_idx].start()]

        m_post_vn = _POST_QUOTE_VERB_NAME_RE.match(post_gap)
        m_post_nv = _POST_QUOTE_NAME_VERB_RE.match(post_gap)
        if m_post_vn or m_post_nv:
            m_post = m_post_vn or m_post_nv
            if m_post is not None:
                raw_cand = m_post.group(1).strip()
                if raw_cand.lower() in {"he", "she", "they"}:
                    speaker, conf, method = tracker.resolve_pronoun(local_before)
                else:
                    cand = _clean_speaker_name(raw_cand)
                    if _is_valid_speaker_name(cand):
                        speaker = cand
                        conf = 0.94
                        method = "rules_post_quote"
                if speaker is not None:
                    remainder = post_gap[m_post.end() :].strip()
                    if not remainder:
                        consumed_gaps[q_idx + 1] = True
                    else:
                        gap_texts[q_idx + 1] = remainder

        if speaker is None:
            m_pre = _PRE_QUOTE_NAME_VERB_RE.search(pre_gap)
            if m_pre:
                raw_cand = m_pre.group(1).strip()
                if raw_cand.lower() in {"he", "she", "they"}:
                    speaker, conf, method = tracker.resolve_pronoun(
                        pre_gap[: m_pre.start()]
                    )
                else:
                    cand = _clean_speaker_name(raw_cand)
                    if _is_valid_speaker_name(cand):
                        speaker = cand
                        conf = 0.94
                        method = "rules_pre_quote"
                if speaker is not None:
                    prefix_nar = pre_gap[: m_pre.start()].strip()
                    gap_texts[q_idx] = prefix_nar
                    pre_gap = prefix_nar

        if speaker is None:
            m_act_after = _ACTION_BEAT_AFTER_RE.match(post_gap)
            if m_act_after:
                cand = _clean_speaker_name(m_act_after.group(1))
                if _is_valid_speaker_name(cand):
                    speaker = cand
                    conf = 0.85
                    method = "rules_action_beat"

        if speaker is None:
            m_act_before = _ACTION_BEAT_BEFORE_RE.search(pre_gap)
            if m_act_before:
                cand = _clean_speaker_name(m_act_before.group(1))
                if _is_valid_speaker_name(cand):
                    speaker = cand
                    conf = 0.82
                    method = "rules_action_beat"

        if speaker is None:
            speaker, conf, method = tracker.resolve_unattributed(pre_gap)
            needs_disambig = method in {
                "rules_alternating",
                "rules_continuity",
                "rules_context",
                "rules_fallback",
            }

        pre_nar = gap_texts[q_idx].strip(" \t\n,;—–-")
        if pre_nar and not consumed_gaps[q_idx]:
            consumed_gaps[q_idx] = True
            if _SHOCK_SENTENCE_RE.search(pre_nar):
                out.append(
                    _DraftTurn(
                        track=TRACK_EVENT,
                        speaker=EVENT_SPEAKER,
                        text=pre_nar,
                        confidence=0.80,
                        chapter=chapter,
                        attribution_method="rules_event_cue",
                    )
                )
            else:
                tracker.note_narrator(pre_nar)
                out.append(
                    _DraftTurn(
                        track=TRACK_NARRATOR,
                        speaker=NARRATOR_SPEAKER,
                        text=pre_nar,
                        confidence=0.92,
                        chapter=chapter,
                        attribution_method="rules_prose",
                    )
                )

        merged_quotes = [quote_text]
        while q_idx + 1 < n_quotes:
            next_gap = gap_texts[q_idx + 1].strip()
            has_next_tag = bool(
                _POST_QUOTE_VERB_NAME_RE.match(gap_texts[q_idx + 2])
                or _POST_QUOTE_NAME_VERB_RE.match(gap_texts[q_idx + 2])
                or _PRE_QUOTE_NAME_VERB_RE.search(next_gap)
            )
            is_mid_tag_split = consumed_gaps[q_idx + 1] and not has_next_tag
            m_beat = _ACTION_BEAT_AFTER_RE.match(next_gap)
            is_same_beat_split = (
                not has_next_tag
                and bool(next_gap)
                and not _POST_QUOTE_VERB_NAME_RE.match(next_gap)
                and not _POST_QUOTE_NAME_VERB_RE.match(next_gap)
                and m_beat is not None
                and _clean_speaker_name(m_beat.group(1)) == speaker
            )
            if is_mid_tag_split or is_same_beat_split:
                if is_same_beat_split and next_gap:
                    tracker.note_narrator(next_gap)
                    out.append(
                        _DraftTurn(
                            track=TRACK_NARRATOR,
                            speaker=NARRATOR_SPEAKER,
                            text=next_gap,
                            confidence=0.92,
                            chapter=chapter,
                            attribution_method="rules_prose",
                        )
                    )
                    consumed_gaps[q_idx + 1] = True
                q_idx += 1
                merged_quotes.append(" ".join(matches[q_idx].group(1).split()))
            else:
                break

        tracker.record_speaker(speaker)
        out.append(
            _DraftTurn(
                track=TRACK_CHARACTER,
                speaker=speaker,
                text=" ".join(merged_quotes),
                confidence=conf,
                chapter=chapter,
                attribution_method=method,
                needs_disambiguation=needs_disambig,
            )
        )
        q_idx += 1

    tail_nar = gap_texts[-1].strip(" \t\n,;—–-")
    if tail_nar and not consumed_gaps[-1]:
        if _SHOCK_SENTENCE_RE.search(tail_nar):
            out.append(
                _DraftTurn(
                    track=TRACK_EVENT,
                    speaker=EVENT_SPEAKER,
                    text=tail_nar,
                    confidence=0.80,
                    chapter=chapter,
                    attribution_method="rules_event_cue",
                )
            )
        else:
            tracker.note_narrator(tail_nar)
            out.append(
                _DraftTurn(
                    track=TRACK_NARRATOR,
                    speaker=NARRATOR_SPEAKER,
                    text=tail_nar,
                    confidence=0.92,
                    chapter=chapter,
                    attribution_method="rules_prose",
                )
            )

    return out


def _parse_rules_draft(text: str) -> List[_DraftTurn]:
    blocks = _group_blocks(text)
    drafts: List[_DraftTurn] = []
    tracker = _SpeakerTracker()
    current_chapter: Optional[str] = None
    pending_scene_break = False

    for b_idx, (b_kind, b_text) in enumerate(blocks):
        if b_kind == "divider":
            next_is_setting = (
                b_idx + 1 < len(blocks) and blocks[b_idx + 1][0] == "setting"
            )
            if not next_is_setting and drafts:
                pending_scene_break = True
                tracker.reset_scene()
            continue

        if b_kind == "setting":
            label = _extract_heading_label(b_text) or b_text
            is_new_chapter = (
                current_chapter != label
                and any(d.track == TRACK_CHARACTER for d in drafts)
            )
            current_chapter = label
            if is_new_chapter or pending_scene_break:
                tracker.reset_scene()
            drafts.append(
                _DraftTurn(
                    track=TRACK_SETTING,
                    speaker=SETTING_SPEAKER,
                    text=label,
                    confidence=0.98,
                    chapter=current_chapter,
                    attribution_method="rules_heading",
                    chapter_boundary=is_new_chapter or pending_scene_break,
                )
            )
            pending_scene_break = False
            continue

        if b_kind == "event":
            ev_text = _extract_event_text(b_text) or b_text
            drafts.append(
                _DraftTurn(
                    track=TRACK_EVENT,
                    speaker=EVENT_SPEAKER,
                    text=ev_text,
                    confidence=0.95,
                    chapter=current_chapter,
                    attribution_method="rules_stage_event",
                    chapter_boundary=pending_scene_break,
                )
            )
            pending_scene_break = False
            continue

        if b_kind == "script":
            parsed = _extract_script_dialogue(b_text)
            if parsed is not None:
                spk, dlg = parsed
                tracker.record_speaker(spk)
                drafts.append(
                    _DraftTurn(
                        track=TRACK_CHARACTER,
                        speaker=spk,
                        text=dlg,
                        confidence=0.98,
                        chapter=current_chapter,
                        attribution_method="rules_script",
                        chapter_boundary=pending_scene_break,
                    )
                )
                pending_scene_break = False
                continue

        prose_turns = _parse_prose_block(b_text, current_chapter, tracker)
        if pending_scene_break and prose_turns:
            prose_turns[0].chapter_boundary = True
            pending_scene_break = False
        drafts.extend(prose_turns)

    return drafts


def _apply_speaker_cap(
    drafts: List[_DraftTurn], max_speakers: int
) -> List[_DraftTurn]:
    counts: Counter[str] = Counter()
    first_seen: Dict[str, int] = {}
    for idx, d in enumerate(drafts):
        if d.track == TRACK_CHARACTER:
            counts[d.speaker] += 1
            first_seen.setdefault(d.speaker, idx)
    if len(counts) <= max_speakers:
        return drafts

    ranked = sorted(
        counts.keys(), key=lambda spk: (-counts[spk], first_seen[spk], spk)
    )
    keep = set(ranked[:max_speakers])
    return [
        d for d in drafts if d.track != TRACK_CHARACTER or d.speaker in keep
    ]


def _finalize_drafts(
    drafts: List[_DraftTurn],
    *,
    title: str,
    backend: str,
    narrator_mode: str,
    max_speakers: int,
    turns_per_round: int,
) -> DiarizationResult:
    capped = _apply_speaker_cap(drafts, max_speakers)
    turns: List[DiarizedTurn] = []
    round_id = 1
    char_in_round = 0
    total_in_round = 0

    for draft in capped:
        if draft.chapter_boundary and char_in_round > 0:
            round_id += 1
            char_in_round = 0
            total_in_round = 0
        elif (
            draft.track == TRACK_CHARACTER and char_in_round >= turns_per_round
        ) or (total_in_round >= turns_per_round * 2 and char_in_round > 0):
            round_id += 1
            char_in_round = 0
            total_in_round = 0

        turns.append(
            DiarizedTurn(
                round_id=round_id,
                speaker=draft.speaker,
                text=draft.text,
                track=draft.track,
                confidence=draft.confidence,
                chapter=draft.chapter,
                turn_index=len(turns),
                attribution_method=draft.attribution_method,
            )
        )
        if draft.track == TRACK_CHARACTER:
            char_in_round += 1
        total_in_round += 1

    speakers: List[str] = []
    seen_spk = set()
    chapters: List[str] = []
    seen_chap = set()
    track_counts: Dict[str, int] = {tr: 0 for tr in VALID_TRACKS}

    for t in turns:
        track_counts[t.track] += 1
        if t.track == TRACK_CHARACTER and t.speaker not in seen_spk:
            seen_spk.add(t.speaker)
            speakers.append(t.speaker)
        if t.chapter and t.chapter not in seen_chap:
            seen_chap.add(t.chapter)
            chapters.append(t.chapter)

    return DiarizationResult(
        title=title,
        backend=backend,
        narrator_mode=narrator_mode,
        turns=turns,
        speakers=speakers,
        track_counts=track_counts,
        chapters=chapters,
    )


def _mark_fallback(drafts: List[_DraftTurn]) -> List[_DraftTurn]:
    for d in drafts:
        d.attribution_method = "rules_fallback"
    return drafts


def _apply_onnx_disambiguation(drafts: List[_DraftTurn]) -> Tuple[List[_DraftTurn], bool]:
    try:
        import importlib
        from huggingface_hub import hf_hub_download
        from klens.encoders import OnnxDenseTextEncoder, get_backbone_spec

        importlib.import_module("onnxruntime")
        importlib.import_module("tokenizers")

        spec = get_backbone_spec("minilm")
        hf_hub_download(
            repo_id=spec.repo_id,
            filename="tokenizer.json",
            local_files_only=True,
        )
        try:
            hf_hub_download(
                repo_id=spec.repo_id,
                filename=spec.int8_file,
                local_files_only=True,
            )
        except Exception:
            hf_hub_download(
                repo_id=spec.repo_id,
                filename=spec.fp32_file,
                local_files_only=True,
            )

        encoder = OnnxDenseTextEncoder(backbone="minilm", precision="int8")
        char_indices = [
            i for i, d in enumerate(drafts) if d.track == TRACK_CHARACTER
        ]
        if not char_indices:
            return drafts, True

        char_texts = [drafts[i].text for i in char_indices]
        embs = encoder.encode_texts(char_texts)
        emb_by_idx = {idx: embs[pos] for pos, idx in enumerate(char_indices)}

        centroids: Dict[str, List[np.ndarray]] = {}
        for idx in char_indices:
            d = drafts[idx]
            if not d.needs_disambiguation:
                centroids.setdefault(d.speaker, []).append(emb_by_idx[idx])

        if len(centroids) < 2:
            return drafts, True

        mean_vecs = {
            spk: np.mean(vecs, axis=0) for spk, vecs in centroids.items()
        }
        for spk, vec in mean_vecs.items():
            norm = float(np.linalg.norm(vec))
            if norm > 1e-12:
                mean_vecs[spk] = vec / norm

        last_speaker: Optional[str] = None
        for idx in char_indices:
            d = drafts[idx]
            if d.needs_disambiguation:
                q_vec = emb_by_idx[idx]
                scored: List[Tuple[float, str]] = []
                for spk, c_vec in mean_vecs.items():
                    sim = float(np.dot(q_vec, c_vec))
                    if spk == d.speaker:
                        sim += 0.05
                    if spk == last_speaker:
                        sim -= 0.05
                    scored.append((sim, spk))
                scored.sort(reverse=True)
                best_sim, best_spk = scored[0]
                second_sim = scored[1][0] if len(scored) > 1 else 0.0
                margin = max(0.0, best_sim - second_sim)
                d.speaker = best_spk
                d.confidence = min(0.92, max(0.55, 0.65 + margin))
                d.attribution_method = "onnx_continuity"
            last_speaker = d.speaker

        return drafts, True
    except Exception:
        return _mark_fallback(drafts), False


def _strip_json_fences(raw: str) -> str:
    txt = raw.strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```(?:json)?\s*", "", txt)
        txt = re.sub(r"\s*```$", "", txt)
    return txt.strip()


def _apply_local_llm(
    text: str,
    drafts: List[_DraftTurn],
    *,
    local_llm_url: Optional[str],
    local_llm_model: Optional[str],
) -> Tuple[List[_DraftTurn], bool]:
    url = (
        local_llm_url
        or os.environ.get("KLENS_LOCAL_LLM_URL")
        or "http://127.0.0.1:11434/v1/chat/completions"
    )
    model = (
        local_llm_model
        or os.environ.get("KLENS_LOCAL_LLM_MODEL")
        or "llama3.2"
    )
    if not url.startswith(("http://", "https://")):
        return _mark_fallback(drafts), False

    system_prompt = (
        "Diarize the narrative into a JSON array of objects with keys: "
        '"track" ("setting"|"character"|"event"|"narrator"), '
        '"speaker" (string), "text" (string), "chapter" (string or null).'
    )
    payload = json.dumps(
        {
            "model": model,
            "temperature": 0.0,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text[:16000]},
            ],
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    parsed_url = urllib.parse.urlparse(url)
    try:
        if parsed_url.hostname in {"127.0.0.1", "localhost", "::1"}:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            resp_ctx = opener.open(req, timeout=3.0)
        else:
            resp_ctx = urllib.request.urlopen(req, timeout=3.0)
        with resp_ctx as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"]
        parsed = json.loads(_strip_json_fences(content))
        if not isinstance(parsed, list) or not parsed:
            return _mark_fallback(drafts), False

        llm_drafts: List[_DraftTurn] = []
        last_chapter: Optional[str] = None
        for row in parsed:
            if not isinstance(row, dict):
                continue
            tr_raw = str(row.get("track", "narrator")).strip().lower()
            tr_val: Track
            if tr_raw == TRACK_SETTING:
                tr_val = TRACK_SETTING
            elif tr_raw == TRACK_CHARACTER:
                tr_val = TRACK_CHARACTER
            elif tr_raw == TRACK_EVENT:
                tr_val = TRACK_EVENT
            else:
                tr_val = TRACK_NARRATOR
            spk = str(row.get("speaker") or NARRATOR_SPEAKER).strip()
            txt = " ".join(str(row.get("text") or "").split())
            if not txt:
                continue
            chap_raw = row.get("chapter")
            chap = str(chap_raw).strip() if chap_raw else last_chapter
            boundary = bool(
                chap
                and chap != last_chapter
                and any(d.track == TRACK_CHARACTER for d in llm_drafts)
            )
            last_chapter = chap
            llm_drafts.append(
                _DraftTurn(
                    track=tr_val,
                    speaker=spk,
                    text=txt,
                    confidence=0.88,
                    chapter=chap,
                    attribution_method="local_llm",
                    chapter_boundary=boundary,
                )
            )
        if not llm_drafts:
            return _mark_fallback(drafts), False
        return llm_drafts, True
    except (
        urllib.error.URLError,
        TimeoutError,
        OSError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
    ):
        return _mark_fallback(drafts), False


def diarize_text(
    text: str,
    *,
    title: str = "Untitled Narrative",
    backend: str = "rules",
    narrator_mode: str = "context_only",
    max_speakers: int = 16,
    turns_per_round: int = 12,
    local_llm_url: Optional[str] = None,
    local_llm_model: Optional[str] = None,
) -> DiarizationResult:
    if backend not in {"rules", "onnx", "local-llm"}:
        raise ValueError(
            f"Unsupported backend {backend!r}; expected 'rules', 'onnx', or 'local-llm'."
        )
    if narrator_mode not in {"context_only", "manifold"}:
        raise ValueError(
            f"Unsupported narrator_mode {narrator_mode!r}; expected 'context_only' or 'manifold'."
        )
    if max_speakers < 1:
        raise ValueError(f"max_speakers must be >= 1, got {max_speakers}.")
    if turns_per_round < 1:
        raise ValueError(f"turns_per_round must be >= 1, got {turns_per_round}.")

    if not text or not text.strip():
        return DiarizationResult(
            title=title,
            backend=backend,
            narrator_mode=narrator_mode,
            turns=[],
            speakers=[],
            track_counts={tr: 0 for tr in VALID_TRACKS},
            chapters=[],
        )

    drafts = _parse_rules_draft(text)
    resolved_backend = backend

    if backend == "onnx":
        drafts, ok = _apply_onnx_disambiguation(drafts)
        resolved_backend = "onnx" if ok else "rules"
    elif backend == "local-llm":
        drafts, ok = _apply_local_llm(
            text,
            drafts,
            local_llm_url=local_llm_url,
            local_llm_model=local_llm_model,
        )
        resolved_backend = "local-llm" if ok else "rules"

    return _finalize_drafts(
        drafts,
        title=title,
        backend=resolved_backend,
        narrator_mode=narrator_mode,
        max_speakers=max_speakers,
        turns_per_round=turns_per_round,
    )


def _drafts_from_structured_rows(
    rows: Sequence[Dict[str, Any]],
) -> List[_DraftTurn]:
    drafts: List[_DraftTurn] = []
    last_chapter: Optional[str] = None
    for row in rows:
        txt = " ".join(str(row.get("text", "")).split())
        if not txt:
            continue
        raw_spk = row.get("speaker")
        raw_track = row.get("track")
        if raw_track in VALID_TRACKS:
            track: Track = raw_track
        elif raw_spk == NARRATOR_SPEAKER:
            track = TRACK_NARRATOR
        elif raw_spk == SETTING_SPEAKER:
            track = TRACK_SETTING
        elif raw_spk == EVENT_SPEAKER:
            track = TRACK_EVENT
        else:
            track = TRACK_CHARACTER

        if raw_spk is not None and str(raw_spk).strip():
            spk = str(raw_spk).strip()
        elif track == TRACK_NARRATOR:
            spk = NARRATOR_SPEAKER
        elif track == TRACK_SETTING:
            spk = SETTING_SPEAKER
        elif track == TRACK_EVENT:
            spk = EVENT_SPEAKER
        else:
            spk = "Unknown"

        chap = row.get("chapter")
        chap_str = str(chap).strip() if chap else last_chapter
        boundary = bool(
            chap_str
            and chap_str != last_chapter
            and any(d.track == TRACK_CHARACTER for d in drafts)
        )
        last_chapter = chap_str
        conf = float(row.get("confidence", 1.0))
        method = str(row.get("attribution_method", "structured_input"))
        drafts.append(
            _DraftTurn(
                track=track,
                speaker=spk,
                text=txt,
                confidence=conf,
                chapter=chap_str,
                attribution_method=method,
                chapter_boundary=boundary,
            )
        )
    return drafts


def diarize_file(path: str, **kwargs: Any) -> DiarizationResult:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Input file not found: {path}")

    p = Path(path)
    default_title = p.stem.replace("_", " ").strip() or "Untitled Narrative"
    kwargs.setdefault("title", default_title)
    backend = str(kwargs.get("backend", "rules"))
    narrator_mode = str(kwargs.get("narrator_mode", "context_only"))
    max_speakers = int(kwargs.get("max_speakers", 16))
    turns_per_round = int(kwargs.get("turns_per_round", 12))

    suffix = p.suffix.lower()
    if suffix == ".json":
        with open(p, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            if data.get("title") and kwargs.get("title") == default_title:
                kwargs["title"] = str(data["title"])
            rows = data.get("all_turns") or data.get("turns")
            if isinstance(rows, list) and all(isinstance(r, dict) for r in rows):
                non_empty_rows = [
                    r for r in rows if " ".join(str(r.get("text", "")).split())
                ]
                has_explicit_rounds = bool(non_empty_rows) and all(
                    ("round_id" in r or "round" in r) for r in non_empty_rows
                )
                drafts = _drafts_from_structured_rows(non_empty_rows)
                if has_explicit_rounds:
                    res = _finalize_drafts(
                        drafts,
                        title=str(kwargs["title"]),
                        backend=backend,
                        narrator_mode=narrator_mode,
                        max_speakers=max_speakers,
                        turns_per_round=10**9,
                    )
                    kept_speakers = set(res.speakers)
                    kept_pairs = [
                        (d, r)
                        for d, r in zip(drafts, non_empty_rows)
                        if d.track != TRACK_CHARACTER or d.speaker in kept_speakers
                    ]
                    if len(kept_pairs) == len(res.turns):
                        res.turns = [
                            DiarizedTurn(
                                round_id=int(
                                    r.get("round_id", r.get("round", t.round_id))
                                ),
                                speaker=t.speaker,
                                text=t.text,
                                track=t.track,
                                confidence=t.confidence,
                                chapter=t.chapter,
                                turn_index=idx,
                                attribution_method=t.attribution_method,
                            )
                            for idx, (t, (_, r)) in enumerate(
                                zip(res.turns, kept_pairs)
                            )
                        ]
                    return res
                return _finalize_drafts(
                    drafts,
                    title=str(kwargs["title"]),
                    backend=backend,
                    narrator_mode=narrator_mode,
                    max_speakers=max_speakers,
                    turns_per_round=turns_per_round,
                )
            if isinstance(data.get("text"), str):
                return diarize_text(data["text"], **kwargs)
        elif isinstance(data, list):
            if all(isinstance(r, dict) for r in data):
                drafts = _drafts_from_structured_rows(data)
                return _finalize_drafts(
                    drafts,
                    title=str(kwargs["title"]),
                    backend=backend,
                    narrator_mode=narrator_mode,
                    max_speakers=max_speakers,
                    turns_per_round=turns_per_round,
                )
            if all(isinstance(r, str) for r in data):
                return diarize_text("\n\n".join(data), **kwargs)
        raise ValueError(f"Unsupported JSON narrative structure in {path}")

    if suffix == ".jsonl":
        parsed_rows: List[Any] = []
        with open(p, "r", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    parsed_rows.append(json.loads(line))
        if parsed_rows and all(
            isinstance(r, dict) and ("speaker" in r or "track" in r)
            for r in parsed_rows
        ):
            drafts = _drafts_from_structured_rows(parsed_rows)
            return _finalize_drafts(
                drafts,
                title=str(kwargs["title"]),
                backend=backend,
                narrator_mode=narrator_mode,
                max_speakers=max_speakers,
                turns_per_round=turns_per_round,
            )
        lines_text = [
            r["text"] if isinstance(r, dict) and "text" in r else str(r)
            for r in parsed_rows
        ]
        return diarize_text("\n\n".join(lines_text), **kwargs)

    with open(p, "r", encoding="utf-8") as fh:
        raw_text = fh.read()
    return diarize_text(raw_text, **kwargs)
