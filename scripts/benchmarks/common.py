from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

from klens.models import TranscriptTurn

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FULL_CORPUS_DIR = str(REPO_ROOT / "research" / "replication_data" / "full_corpus")
DEFAULT_SILENCE_OUT_DIR = str(REPO_ROOT / "research" / "replication_data" / "silence_ablation")
DEFAULT_PHILOSOPHICAL_DIR = str(REPO_ROOT / "research" / "replication_data" / "philosophical_discourse")

BACKBONE_KEY_TO_PRESET: Dict[str, str] = {
    "minilm": "minilm",
    "bge_base": "bge-base",
    "e5_base": "e5-base",
    "gte_modernbert": "gte-modernbert",
}

INSTITUTIONAL_SPECS: List[Dict[str, str]] = [
    {
        "id": "lincoln_douglas",
        "path": "samples/debate_lincoln_douglas_1858.json",
        "prop_a": "Territories may lawfully exclude slavery prior to statehood through local legislation.",
        "prop_b": "The federal government must restrict the spread of slavery across American territories.",
    },
    {
        "id": "fomc_aug2011",
        "path": "samples/fomc_monetary_policy_aug2011.json",
        "prop_a": "The Federal Reserve should announce explicit calendar-based forward guidance to keep interest rates exceptionally low.",
        "prop_b": "Additional monetary policy accommodation is warranted despite inflation risks.",
    },
    {
        "id": "scotus_bruen",
        "path": "samples/scotus_bruen_oral_argument.json",
        "prop_a": "The Second Amendment guarantees a right to carry firearms in public for self-defense without showing special need.",
        "prop_b": "States may restrict public carry of handguns using discretionary proper-cause licensing standards.",
    },
    {
        "id": "baldwin_buckley",
        "path": "samples/debate_baldwin_buckley_1965.json",
        "prop_a": "The American Dream is at the expense of the American Negro.",
        "prop_b": "American institutions provide equal opportunity and progress for Black citizens.",
    },
    {
        "id": "boardroom_deadlock",
        "path": "samples/boardroom_deadlock_polarization.jsonl",
        "prop_a": "We should migrate our core workloads to public cloud infrastructure.",
        "prop_b": "Data sovereignty, security compliance, and cost predictability require keeping core infrastructure on-premises.",
    },
    {
        "id": "scotus_trump_2024",
        "path": "samples/scotus_trump_v_us_2024.json",
        "prop_a": "A former president enjoys absolute criminal immunity for official acts performed in office.",
        "prop_b": "Former presidents remain subject to federal criminal prosecution for unlawful official acts.",
    },
    {
        "id": "fomc_covid_2020",
        "path": "samples/fomc_emergency_covid_mar2020.json",
        "prop_a": "The Federal Reserve should immediately cut rates to zero and launch large-scale asset purchases.",
        "prop_b": "Monetary policy easing should proceed cautiously to preserve policy space.",
    },
    {
        "id": "fda_adcom",
        "path": "samples/fda_aducanumab_adcom.json",
        "prop_a": "Clinical trial Study 302 provides substantial evidence of effectiveness for aducanumab.",
        "prop_b": "Conflicting trial results fail to establish sufficient clinical efficacy for approval.",
    },
    {
        "id": "senate_ai_2023",
        "path": "samples/senate_ai_oversight_hearing_2023.json",
        "prop_a": "Congress should establish a federal licensing regime and oversight agency for frontier AI models.",
        "prop_b": "Strict federal AI licensing risks stifling open innovation and American competitiveness.",
    },
    {
        "id": "bush_1992_full",
        "path": "samples/debate_bush_clinton_perot_1992_full.json",
        "prop_a": "Targeted federal investment in jobs, education, and healthcare is necessary to revive the economy.",
        "prop_b": "Lower taxes, spending discipline, and deficit reduction should drive economic recovery.",
    },
    {
        "id": "kennedy_nixon_1960_full",
        "path": "samples/debate_kennedy_nixon_1960_full.json",
        "prop_a": "America needs stronger federal action to accelerate economic growth and social investment.",
        "prop_b": "Current administration policies have built unmatched prosperity without excessive government spending.",
    },
    {
        "id": "delaware_merger",
        "path": "samples/delaware_merger_deliberation.json",
        "prop_a": "The board should approve the cash acquisition as maximizing fiduciary shareholder value.",
        "prop_b": "Financing risks and governance concerns argue against accepting the buyout terms.",
    },
    {
        "id": "city_council_housing",
        "path": "samples/city_council_policy_meeting.json",
        "prop_a": "The zoning amendment should be approved to expand affordable housing supply across all neighborhoods.",
        "prop_b": "Upzoning threatens suburban neighborhood character and local infrastructure capacity.",
    },
]

NEG_PROP_A = (
    "The city should approve the Harbor Sport Park development with strong "
    "environmental protections and community compensation."
)
NEG_PROP_B = (
    "The Harbor Sport Park proposal should prioritize commercial viability and "
    "minimal regulatory restrictions over environmental mandates."
)


def resolve_output_dir(cli_dir: Optional[str] = None, default_dir: str = DEFAULT_FULL_CORPUS_DIR) -> str:
    target = cli_dir or os.environ.get("KLENS_BENCHMARK_DIR") or default_dir
    os.makedirs(target, exist_ok=True)
    return target


def turns_to_grid(raw_turns: List[dict]):
    records = [
        TranscriptTurn(
            round_id=int(t.get("round", t.get("round_id", 1))),
            speaker=str(t.get("speaker", "Unknown")),
            text=str(t.get("text", "")),
        )
        for t in raw_turns
    ]
    rounds = sorted({r.round_id for r in records})
    speakers = sorted({r.speaker for r in records})
    grid: Dict[Tuple[int, str], str] = {(r, s): "" for r in rounds for s in speakers}
    for rec in records:
        grid[(rec.round_id, rec.speaker)] += " " + rec.text
    spoken = np.array([[bool(grid[(r, s)].strip()) for s in speakers] for r in rounds], dtype=bool)
    return records, rounds, speakers, grid, spoken


def compute_silence_weights(spoken_mask: np.ndarray, lam: Optional[float]) -> np.ndarray:
    T, N = spoken_mask.shape
    w = np.zeros((T, N), dtype=float)
    last_sp = np.full(N, -1, dtype=int)
    for t in range(T):
        for i in range(N):
            if spoken_mask[t, i]:
                last_sp[i] = t
                w[t, i] = 1.0
            elif last_sp[i] >= 0:
                w[t, i] = 0.0 if lam is None else math.exp(-lam * (t - last_sp[i]))
    return w


def select_opposing_anchors(
    Z_dense: np.ndarray,
    text_grid: Dict[Tuple[int, str], str],
    rounds: List[int],
    speakers: List[str],
) -> Tuple[str, Optional[str]]:
    r0 = rounds[0]
    r0_texts: List[Tuple[int, str]] = []
    for s_idx, spk in enumerate(speakers):
        txt = " ".join(text_grid.get((r0, spk), "").split())
        if txt:
            r0_texts.append((s_idx, txt[:320]))

    if not r0_texts:
        for r in rounds:
            for s_idx, spk in enumerate(speakers):
                txt = " ".join(text_grid.get((r, spk), "").split())
                if txt:
                    r0_texts.append((s_idx, txt[:320]))
            if r0_texts:
                break

    if not r0_texts:
        return "", None
    if len(r0_texts) == 1:
        return r0_texts[0][1], None

    vecs = np.array([Z_dense[0, idx] for idx, _ in r0_texts], dtype=float)
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    unit = vecs / np.maximum(norms, 1e-9)
    sim = unit @ unit.T
    np.fill_diagonal(sim, 2.0)
    flat_min = int(np.argmin(sim))
    i_min, j_min = divmod(flat_min, len(r0_texts))
    if i_min > j_min:
        i_min, j_min = j_min, i_min
    return r0_texts[i_min][1], r0_texts[j_min][1]
