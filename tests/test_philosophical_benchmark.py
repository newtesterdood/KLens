from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = str(Path(__file__).resolve().parents[1])
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from scripts.benchmarks.philosophical.analyze_corpus import align_audit_pair, eval_paired_list
from scripts.benchmarks.philosophical.ingest_wave1 import norm_plato_spk, parse_perseus_plato_xml
from scripts.benchmarks.philosophical.ingest_wave2 import (
    extract_bold_only,
    parse_analects_book_text,
    parse_talmud_segments,
)
from scripts.benchmarks.philosophical.io_utils import pack_exchange_rounds


def test_perseus_nested_said_inside_paragraph_not_swallowed():
    xml = """
    <TEI xmlns="http://www.tei-c.org/ns/1.0">
      <teiHeader><editor role="translator">W. R. M. Lamb</editor></teiHeader>
      <text><body>
        <said who="#Socrates">
          <p>I asked him directly,
            <said who="#Lysis">Yes, Socrates, I certainly think so.</said>
            And then I turned to Menexenus,
            <said who="#Menexenus">By all means, Socrates.</said>
          </p>
        </said>
      </body></text>
    </TEI>
    """
    turns, translator = parse_perseus_plato_xml(xml)
    assert translator == "W. R. M. Lamb"
    speakers = {t["speaker"] for t in turns}
    assert speakers == {"Socrates", "Lysis", "Menexenus"}
    assert norm_plato_spk("#ATHENIAN STRANGER") == "Athenian"
    assert norm_plato_spk("#Lysis #Menexenus") == "Lysis"


def test_analects_inline_footnotes_stripped_for_speaker_alignment():
    lyall_sample = """
    BOOK I

    1. The Master said, To learn and then practice, is not that a pleasure?

    4. Tseng-tzu[3] said, Thrice daily I examine myself on faithfulness and sincerity.

    [Footnote 3: A disciple.]

    7. Tzu-hsia[4] said, If a man values virtue over beauty and keeps his word, I call him learned.
    """
    turns = parse_analects_book_text(lyall_sample, "Book_1")
    speakers = [t["speaker"] for t in turns]
    assert speakers == ["Confucius", "Zengzi", "Zixia"]


def test_talmud_separates_historical_sages_commentator_layer_and_bold_core():
    segs = [
        "<b>The Mishna teaches:</b> From when is Shema recited? The Rabbis say: Until midnight. <b>Rabban Gamliel says: One may recite Shema until dawn.</b>",
        "The Gemara asks: <b>What is the reason for Rabban Gamliel's ruling?</b> Rabbi Eliezer says: <b>It is derived from Scripture.</b>",
    ]
    full_turns, stats = parse_talmud_segments(segs, bold_only=False)
    speakers = {t["speaker"] for t in full_turns}
    assert "Stam_Gemara" in speakers
    assert "Rabban Gamliel" in speakers
    assert "Rabbi Eliezer" in speakers
    assert "Sages" in speakers
    assert stats["named_sage"] >= 3
    assert stats["commentator_layer"] >= 1

    bold = extract_bold_only(segs[0])
    assert "Rabban Gamliel says: One may recite Shema until dawn." in bold
    assert "The Rabbis say" not in bold


def test_align_audit_pair_and_stratification_n_ge_3_vs_dyad():
    def _audit(scores_by_spk):
        profs = []
        for s, val in scores_by_spk.items():
            profs.append({
                "speaker": s,
                "procedural_score": val,
                "effective_rank": val + 1.0,
                "anchor_score": val * 0.1,
                "orbiter_score": 0.5 + val * 0.1,
                "radial_velocity": val - 0.5,
                "spiral_score": val - 0.5,
                "shadow_score": 0.3 + val * 0.1,
                "pendulum_score": 0.0,
                "wedge_score": 0.0,
                "reframer_score": 0.2 + val * 0.1,
                "satellite_score": 0.0,
                "bridge_score": 0.0,
                "vortex_score": 0.0,
                "goalpost_score": 0.0,
            })
        return {
            "speaker_profiles": profs,
            "descriptor_applicability": {"bridge_score": {"applicable": False, "reason": "lt_2_factions"}},
            "bridge_applicable": False,
            "centroid_path_length": 5.0,
            "max_frame_rotation_deg": 12.0,
            "abs_l2": 0.95,
            "k_star": 3.0,
        }

    aud_a = {
        "tr_multi_1": _audit({"A": 0.1, "B": 0.5, "C": 0.9, "ExtraA": 0.2}),
        "tr_dyad_1": _audit({"X": 0.2, "Y": 0.9}),
    }
    aud_b = {
        "tr_multi_2": _audit({"C": 0.8, "B": 0.4, "A": 0.1, "ExtraB": 0.3}),
        "tr_dyad_2": _audit({"Y": 0.95, "X": 0.15}),
    }
    a1, b1, shared = align_audit_pair(aud_a["tr_multi_1"], aud_b["tr_multi_2"])
    assert shared == ["A", "B", "C"]
    assert [p["speaker"] for p in a1["speaker_profiles"]] == ["A", "B", "C"]
    assert [p["speaker"] for p in b1["speaker_profiles"]] == ["A", "B", "C"]

    res = eval_paired_list([("tr_multi_1", "tr_multi_2"), ("tr_dyad_1", "tr_dyad_2")], aud_a, aud_b)
    assert res["n_ge3_pairs"] == 1
    assert res["n_eq2_dyads"] == 1
    assert res["N_ge_3"]["descriptors"]["procedural_score"]["mean_rho"] == 1.0
    assert res["N_ge_3"]["descriptors"]["bridge_score"]["na"] == 1
    assert res["N_eq_2_dyads"]["tier1_mean_winner_agree"] == 1.0


def test_pack_exchange_rounds_respects_section_and_round_cap():
    raw = [
        {"speaker": f"S{i % 2}", "text": "x" * 150, "section": f"sec_{i // 10}"}
        for i in range(60)
    ]
    packed, _ = pack_exchange_rounds(raw, min_round_chars=200, max_rounds=12)
    rounds = {t["round"] for t in packed}
    assert 4 <= len(rounds) <= 12


def test_philosophical_cli_entrypoint_help():
    proc = subprocess.run(
        [sys.executable, "scripts/run_philosophical_benchmark.py", "--help"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Philosophical Discourse Benchmark" in proc.stdout
    assert "--stages" in proc.stdout
