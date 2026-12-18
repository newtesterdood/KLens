from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = str(Path(__file__).resolve().parents[1])
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from klens.calibration import (
    DEFAULT_MASK_NULL_SEEDS,
    Q7_POSITIVE_CONTROL_CALIBRATION,
    EditionSensitivityTier,
    classify_echo_two_axis,
    compute_mask_immune_trajectory_metrics,
    compute_mask_jaccard,
    compute_mask_null_excess,
    compute_participation_telemetry,
    evaluate_causal_echo_and_placebos,
    evaluate_congruence_gate,
    generate_mask_null_state,
    perturb_drop_narrator_cues,
    perturb_merge_adjacent_rounds,
    perturb_shift_boundary_one_sentence,
    perturb_split_long_turns,
)
from klens.encoders import BACKBONE_PRESETS, get_backbone_spec
from klens.models import TranscriptTurn
from klens.state import InteractionState
from scripts.benchmarks.rosetta.directionality_positive_control import (
    build_synthetic_fallback_subspace,
    generate_semi_synthetic_cohort,
)
from scripts.benchmarks.rosetta.ingest_rosetta import (
    group_zh_en_into_numbered_passages,
    parse_zh_wikisource_text,
    split_mencius_de_turns,
    split_mencius_en_turns,
    split_mencius_fr_turns,
    split_mencius_zh_turns,
)


def test_multilingual_backbone_presets_registered():
    for name, expected_dim in (("me5-base", 768), ("pm-mpnet", 768), ("pm-minilm", 384)):
        spec = get_backbone_spec(name)
        assert spec.multilingual is True
        assert spec.dim == expected_dim
        assert spec.pad_id == 1
        assert spec.int8_file == "onnx/model_int8.onnx"
    assert BACKBONE_PRESETS["minilm"].multilingual is False
    assert BACKBONE_PRESETS["bge-base"].multilingual is False


def test_two_axis_echo_classifier_separates_reversible_and_directed():
    mu, basis_V, stds = build_synthetic_fallback_subspace(d=64, k_dim=24, seed=7)
    null_recs = generate_semi_synthetic_cohort(mu, basis_V, stds, M=12, T=18, N=4, alpha_uptake=0.0, seed=11)
    null_res = evaluate_causal_echo_and_placebos(null_recs, n_boot=80, seed=11)
    assert "two_axis_summary" in null_res
    assert "cohesion" in null_res["by_lag"]["1"]
    assert "directionality" in null_res["by_lag"]["1"]
    assert null_res["two_axis_summary"]["causal_language_licensed"] is False
    assert "calibration_scope_caveat" in Q7_POSITIVE_CONTROL_CALIBRATION
    assert "short_trace_saturation_caveat" in Q7_POSITIVE_CONTROL_CALIBRATION

    dir_recs = generate_semi_synthetic_cohort(mu, basis_V, stds, M=12, T=18, N=4, alpha_uptake=0.55, seed=19)
    dir_res = evaluate_causal_echo_and_placebos(dir_recs, n_boot=80, seed=19)
    assert dir_res["by_lag"]["1"]["directionality"]["diff"] > 0.01
    assert dir_res["two_axis_summary"]["regime_label"] == "directed_peer_uptake"
    assert dir_res["two_axis_summary"]["causal_language_licensed"] is True

    cls_topic = classify_echo_two_axis(
        cohesion={"diff": 0.06, "ci95": [0.04, 0.08], "p_boot": 0.0},
        directionality={"diff": 0.0005, "ci95": [-0.003, 0.004], "p_boot": 0.8},
    )
    assert cls_topic["regime_label"] == "local_topic_autocorrelation"
    assert cls_topic["causal_language_licensed"] is False
    assert cls_topic["implied_alpha_95_upper_bound"] <= 0.025


def test_congruence_gate_mask_null_and_mask_immune_metrics():
    rng = np.random.RandomState(42)
    T, N, D = 10, 3, 32
    sp = np.ones((T, N), dtype=bool)
    sp[1::2, 2] = False
    Z = rng.randn(T, N, D)
    Z /= np.linalg.norm(Z, axis=-1, keepdims=True)
    Z[~sp] = 0.0
    Q, _ = np.linalg.qr(rng.randn(D, D))
    Z_rot = Z @ Q

    st_a = InteractionState.from_raw(Z, spoken_mask=sp, rounds=list(range(1, T + 1)), speakers=["A", "B", "C"])
    st_b = InteractionState.from_raw(Z_rot, spoken_mask=sp.copy(), rounds=list(range(1, T + 1)), speakers=["A", "B", "C"])
    assert compute_mask_jaccard(st_a, st_b) == 1.0

    gate_ok = evaluate_congruence_gate([(st_a, st_b)], alignment_rate=0.9885, turn_length_ratios=[0.9, 1.0, 1.2])
    assert gate_ok["is_congruent"] is True
    assert gate_ok["congruence_status"] == "CONGRUENT"

    gate_bad = evaluate_congruence_gate([(st_a, st_b)], alignment_rate=0.89)
    assert gate_bad["is_congruent"] is False
    assert "NON_CONGRUENT" in gate_bad["congruence_status"]

    sem_rot = compute_mask_immune_trajectory_metrics(st_a, st_b, fixed_grid=True)
    assert sem_rot["trajectory_rdm_spearman"] is not None
    assert sem_rot["trajectory_rdm_spearman"] > 0.99

    null_st = generate_mask_null_state(st_a, seed=DEFAULT_MASK_NULL_SEEDS[0], dim=128)
    assert np.array_equal(null_st.spoken_mask, st_a.spoken_mask)
    sem_null = compute_mask_immune_trajectory_metrics(st_a, generate_mask_null_state(st_a, seed=101, dim=D), fixed_grid=True)
    assert abs(sem_null["aligned_cell_cos"]) < 0.25

    ex = compute_mask_null_excess(0.71, [0.80, 0.81, 0.805])
    assert ex["excess_over_null"] < 0.0

    part = compute_participation_telemetry([st_a, st_b], bridge_applicable_flags=[False, True])
    assert part["n_traces"] == 2
    assert part["bridge_applicable_fraction"] == 0.5
    assert 0.0 < part["silent_carry_forward_fraction"] < 0.5

    tier = EditionSensitivityTier(
        corpus="Mencius",
        translators_editors="ZH / EN / FR / DE",
        segmentation_mode="fixed_aligned",
        attribution_source="independent",
        alignment_rate=0.9885,
        mask_jaccard_mean=1.0,
        spoken_fraction_mean=0.40,
        congruence_status="CONGRUENT",
        mask_null_tier1_baseline=0.805,
    )
    assert tier.to_dict()["alignment_rate"] == 0.9885


def test_four_segmentation_perturbation_operators():
    turns = [
        TranscriptTurn(1, "Mencius", "Mencius replied, 'Benevolence is internal. Righteousness follows nature. Profit endangers the realm. Virtue secures harmony.'"),
        TranscriptTurn(1, "King", "The king asked, 'Can a kingdom prosper without profit? Tell me how ancient kings ruled.'"),
        TranscriptTurn(2, "Mencius", "Mencius said, 'Share your joy with the people. Then they will rejoice with you.'"),
        TranscriptTurn(2, "King", "The king answered, 'That is indeed a worthy counsel. Let us examine it carefully.'"),
    ]
    p1 = perturb_merge_adjacent_rounds(turns)
    assert len({t.round_id for t in p1}) == 1

    p2 = perturb_split_long_turns(turns, min_chars=80, is_cjk=False)
    assert len({t.round_id for t in p2}) > len({t.round_id for t in turns})

    p3 = perturb_drop_narrator_cues(turns, is_cjk=False)
    assert len(p3) == len(turns)
    assert "Mencius replied" not in p3[0].text
    assert "Benevolence is internal" in p3[0].text

    zh_turns = [TranscriptTurn(1, "Mencius", "孟子對曰：「王何必曰利？亦有仁義而已矣。」")]
    p3_zh = perturb_drop_narrator_cues(zh_turns, is_cjk=True)
    assert "孟子對曰" not in p3_zh[0].text
    assert "王何必曰利" in p3_zh[0].text

    p4 = perturb_shift_boundary_one_sentence(turns, is_cjk=False)
    assert len(p4) == len(turns)
    assert "Virtue secures harmony." in p4[1].text


def test_rosetta_parsers_and_cli_help():
    ws_text = "===1===\n孟子見梁惠王。王曰：「叟不遠千里而來。」\n===2===\n告子曰：「性，猶杞柳也。」\n"
    canon = parse_zh_wikisource_text(ws_text)
    assert set(canon.keys()) == {1, 2}

    grouped = group_zh_en_into_numbered_passages(
        [
            ("孟子見梁惠王。王曰：「叟不遠千里而來。」", "Mencius went to see king Hui. The king said, 'Venerable sir.'"),
            ("告子曰：「性，猶杞柳也。」", "The philosopher Gao said, 'Nature is like the willow.'"),
        ],
        canon,
    )
    assert set(grouped.keys()) == {1, 2}

    zh_t, st = split_mencius_zh_turns("孟子見梁惠王。王曰：「利吾國乎？」孟子對曰：「何必曰利？」")
    assert {s for s, _ in zh_t} == {"King", "Mencius"}
    assert st["explicit"] == 2

    en_t = split_mencius_en_turns("Gong Sun Chou asked, 'Master, are you perturbed?' Mencius replied, 'No.'")
    assert {s for s, _ in en_t} == {"Gongsun_Chou", "Mencius"}

    fr_t = split_mencius_fr_turns("_Kong-sun-tcheou_ dit: Êtes-vous troublé? [MENG-TSEU] répondit: Non.")
    assert {s for s, _ in fr_t} == {"Gongsun_Chou", "Mencius"}

    de_t = split_mencius_de_turns("Wan Dschang fragte: »Ist es so?« Mong Dsï erwiderte: »Ja.«")
    assert {s for s, _ in de_t} == {"Wan_Zhang", "Mencius"}

    proc = subprocess.run(
        [sys.executable, "scripts/run_rosetta_and_calibration.py", "--help"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "Rosetta Stone" in proc.stdout
    assert "--stages" in proc.stdout
