from __future__ import annotations

import json
import os
import tempfile

import numpy as np
import pytest

from klens.calibration import (
    CausalTraceRecord,
    TIER1_PURE_DENSE_KEYS,
    TIER1_SHARED_STANCE_KEYS,
    analyze_agenda_provenance,
    compute_loto_centered_states,
    compute_reference_mean,
    evaluate_causal_echo_and_placebos,
    evaluate_descriptor_pair,
    get_descriptor_tiers,
)
from klens.cli import main
from klens.geometry import analyze_geometric_relationships
from klens.state import ExogenousShock, InteractionState, SilencePolicy


def test_interaction_state_enforces_invariants_scenes_and_shocks():
    Z_raw = np.zeros((4, 3, 2), dtype=float)
    Z_raw[0, 0] = [1.0, 0.0]
    Z_raw[0, 1] = [0.0, 1.0]
    Z_raw[1, 1] = [0.2, 0.8]
    Z_raw[2, 0] = [0.5, 0.5]
    Z_raw[2, 2] = [-1.0, 0.0]
    Z_raw[3, 0] = [0.8, 0.2]
    Z_raw[3, 2] = [-0.5, 0.5]
    spoken = np.linalg.norm(Z_raw, axis=2) > 1e-12

    shock = ExogenousShock(round_id=3, label="scene_event", text="New evidence revealed")
    st = InteractionState.from_raw(
        Z_raw,
        spoken_mask=spoken,
        rounds=[1, 2, 3, 4],
        speakers=["A", "B", "C"],
        scene_boundaries=[2],
        exogenous_shocks=[shock],
    )

    with pytest.raises(ValueError):
        st.Z_cf[0, 0, 0] = 99.0

    # Speaker B spoke at rounds 0 & 1, then scene resets at index 2 -> B must NOT carry forward into round 2
    assert st.present_mask[1, 0] is np.True_
    assert st.present_mask[2, 1] is np.False_
    assert np.allclose(st.Z_cf[2, 1], 0.0)

    # Speaker A spoke at 0, 2, 3 -> transition 0->2 crosses scene boundary 2 and is dropped; 2->3 is kept
    trans_a = st.ego_transitions(0)
    assert len(trans_a) == 1
    assert trans_a[0][0] == 2 and trans_a[0][1] == 3
    assert np.allclose(trans_a[0][2], Z_raw[3, 0] - Z_raw[2, 0])

    assert st.shocks_at_round(3) == [shock]
    assert st.shocks_at_round(1) == []

    # Invalid presence mask (spoken=True where present=False) must be rejected
    bad_pres = st.present_mask.copy()
    bad_pres[0, 0] = False
    with pytest.raises(ValueError):
        InteractionState.from_raw(Z_raw, spoken_mask=spoken, present_mask=bad_pres)

    # Causal guard must reject per-trace centered states
    st_centered = InteractionState.from_raw(Z_raw, spoken_mask=spoken, is_per_trace_centered=True)
    with pytest.raises(ValueError):
        st_centered.assert_causal_safe()


def test_centered_delta_bridge_is_invariant_to_narrow_cone_shift():
    speakers = ["PoleA1", "PoleA2", "PoleB1", "PoleB2", "Mediator"]
    Z_base = np.array(
        [
            [[1.0, 0.0, 0.0], [0.98, 0.02, 0.0], [0.0, 1.0, 0.0], [0.02, 0.98, 0.0], [0.5, 0.5, 0.0]],
            [[1.0, 0.0, 0.0], [0.99, 0.01, 0.0], [0.0, 1.0, 0.0], [0.01, 0.99, 0.0], [0.5, 0.5, 0.0]],
            [[1.0, 0.0, 0.0], [0.99, 0.01, 0.0], [0.0, 1.0, 0.0], [0.01, 0.99, 0.0], [0.5, 0.5, 0.0]],
        ],
        dtype=float,
    )
    cone_shift = np.array([10.0, 10.0, 10.0], dtype=float)
    Z_cone = Z_base + cone_shift[None, None, :]

    st_base = InteractionState.from_raw(Z_base, speakers=speakers)
    st_cone = InteractionState.from_raw(Z_cone, speakers=speakers)

    res_base = analyze_geometric_relationships(state=st_base, n_null_shuffles=0)
    res_cone = analyze_geometric_relationships(state=st_cone, n_null_shuffles=0)

    assert res_base["bridge_applicable"] is True
    assert res_cone["bridge_applicable"] is True
    pb = {p["speaker"]: p["bridge_score"] for p in res_base["speaker_profiles"]}
    pc = {p["speaker"]: p["bridge_score"] for p in res_cone["speaker_profiles"]}
    assert pb["Mediator"] >= 0.95
    assert pc["Mediator"] == pytest.approx(pb["Mediator"], abs=1e-6)
    for spk in speakers:
        assert pc[spk] == pytest.approx(pb[spk], abs=1e-6)

    # Tier & applicability metadata attached cleanly
    assert "descriptor_applicability" in res_base
    assert "descriptor_tiers" in res_base
    assert res_base["descriptor_applicability"]["bridge_score"]["applicable"] is True
    tiers = get_descriptor_tiers()
    for k in TIER1_PURE_DENSE_KEYS:
        assert tiers[k]["pure_dense_invariant"] is True
    for k in TIER1_SHARED_STANCE_KEYS:
        assert tiers[k]["shared_stance_invariant"] is True


def test_evaluate_descriptor_pair_separates_not_applicable_from_zero():
    # Trace 1: applicable bridge with perfect agreement; Trace 2: N/A (<4 speakers)
    Z_app = np.array(
        [
            [[1.0, 0.0, 0.0], [0.98, 0.02, 0.0], [0.0, 1.0, 0.0], [0.02, 0.98, 0.0], [0.5, 0.5, 0.0]],
            [[1.0, 0.0, 0.0], [0.99, 0.01, 0.0], [0.0, 1.0, 0.0], [0.01, 0.99, 0.0], [0.5, 0.5, 0.0]],
            [[1.0, 0.0, 0.0], [0.99, 0.01, 0.0], [0.0, 1.0, 0.0], [0.01, 0.99, 0.0], [0.5, 0.5, 0.0]],
        ],
        dtype=float,
    )
    Z_na = np.array(
        [
            [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.5, 0.5, 0.0]],
            [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.5, 0.5, 0.0]],
        ],
        dtype=float,
    )
    a1 = analyze_geometric_relationships(Z_app, n_null_shuffles=0)
    a2 = analyze_geometric_relationships(Z_na, n_null_shuffles=0)
    audits = {"t1": a1, "t2": a2}

    ev = evaluate_descriptor_pair(audits, audits, ["t1", "t2"])
    br = ev["descriptors"]["bridge_score"]
    assert br["computed_active"] == 1
    assert br["not_applicable"] == 1
    assert br["sparse_zero"] == 0
    assert br["na_reasons"].get("lt_4_speakers") == 1
    assert br["mean_rho"] == pytest.approx(1.0)


def test_loto_placebos_and_agenda_provenance():
    rng = np.random.RandomState(123)
    cone_axis = np.array([1.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=float)
    records = []
    for k in range(4):
        Z = cone_axis[None, None, :] + 0.15 * rng.randn(5, 4, 6)
        Z /= np.maximum(np.linalg.norm(Z, axis=2, keepdims=True), 1e-12)
        st = InteractionState.from_raw(Z, speakers=["Chair", "P1", "P2", "P3"])
        records.append(
            CausalTraceRecord(
                trace_id=f"tr_{k}",
                state=st,
                topic="shared_topic",
                speaker_roles={"Chair": "leader", "P1": "member", "P2": "member", "P3": "member"},
            )
        )

    mu = compute_reference_mean([r.state for r in records])
    assert mu.shape == (6,)
    assert float(mu[0]) > 0.85

    loto = compute_loto_centered_states(records)
    assert len(loto) == 4
    echo_rep = evaluate_causal_echo_and_placebos(records, min_residual_norm=0.10, max_lag=2, n_boot=30, seed=42)
    assert echo_rep["centering"] == "loto_global"
    assert echo_rep["same_topic_donor_frac"] == 1.0
    assert "1" in echo_rep["by_lag"]

    prov = analyze_agenda_provenance(records)
    assert prov["n_traces"] == 4
    assert "leader" in prov["by_role_mean_alignment"]


def test_cli_calibrate_command_end_to_end():
    sample_turns = [
        {"round": 1, "speaker": "A", "text": "We must invest in solar energy grids and battery storage."},
        {"round": 1, "speaker": "B", "text": "Nuclear baseload power is essential for industrial reliability."},
        {"round": 1, "speaker": "C", "text": "Both solar storage and nuclear baseload fit a balanced grid."},
        {"round": 2, "speaker": "A", "text": "Solar storage scales quickly and lowers marginal electricity costs."},
        {"round": 2, "speaker": "B", "text": "Nuclear reliability complements intermittent renewables on cold nights."},
        {"round": 2, "speaker": "C", "text": "A portfolio mixing solar storage with nuclear reliability works best."},
        {"round": 3, "speaker": "A", "text": "Pairing solar storage with baseload reliability is acceptable."},
        {"round": 3, "speaker": "B", "text": "Pairing baseload nuclear with solar storage is acceptable."},
        {"round": 3, "speaker": "C", "text": "Consensus reached on balanced solar and nuclear grid reliability."},
    ]
    with tempfile.TemporaryDirectory() as tmpdir:
        for name in ("trace_a.json", "trace_b.json"):
            with open(os.path.join(tmpdir, name), "w", encoding="utf-8") as fh:
                json.dump(sample_turns, fh)
        out_json = os.path.join(tmpdir, "cal_out.json")
        rc = main(["calibrate", tmpdir, "--backbones", "tfidf", "--no-hybrid", "--output", out_json])
        assert rc == 0
        assert os.path.exists(out_json)
        rep = json.load(open(out_json, encoding="utf-8"))
        assert rep["inventory"]["loaded"] == 2
        assert rep["inventory"]["excluded"] == 0
        assert "tfidf" in rep["backbones"]
