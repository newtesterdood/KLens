from __future__ import annotations

import math
import time

import numpy as np
import pytest

from klens.causal_stream import (
    GOLDEN_RATIO,
    AdaptiveMacroBeatScheduler,
    AdditivePotentialField,
    CausalStreamLedger,
    ProcrustesOnlineProjector,
    StreamEvent,
    WarmupPhase,
    compute_warmup_phase,
)
from klens.geometry import analyze_geometric_relationships
from klens.spectral import compute_koopman_metrics
from klens.state import SilencePolicy


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    fa = np.asarray(a, dtype=float).ravel()
    fb = np.asarray(b, dtype=float).ravel()
    denom = float(np.linalg.norm(fa) * np.linalg.norm(fb))
    if denom <= 1e-12:
        return 1.0
    return float(np.dot(fa, fb) / denom)


def test_warmup_phase_transitions_and_multiscene_unlock():
    p0 = compute_warmup_phase(0)
    p1 = compute_warmup_phase(1)
    p2 = compute_warmup_phase(2)
    assert p0["phase"] == WarmupPhase.GENESIS.value
    assert p1["phase"] == "genesis"
    assert p2["phase"] == "genesis"
    assert p2["phase_index"] == 1
    assert p2["next_phase"] == "ignition"
    assert p0["rounds_to_next"] == 3
    assert p1["rounds_to_next"] == 2
    assert p2["rounds_to_next"] == 1
    assert p2["active_instruments"] == ["context_track", "orbs", "spread", "r1_anchors"]
    for veiled in (
        "koopman",
        "forecast_cone",
        "triad",
        "dissent_novelty",
        "conformal",
        "walk_forward",
        "belief_engine",
        "geometry_layer2",
        "multimode_spectrum",
        "limit_cycles",
    ):
        assert veiled in p2["veiled_instruments"]

    p3 = compute_warmup_phase(3)
    p4 = compute_warmup_phase(4)
    assert p3["phase"] == WarmupPhase.IGNITION.value
    assert p3["phase_index"] == 2
    assert p3["next_phase"] == "full_telemetry"
    assert p3["rounds_to_next"] == 2
    assert p4["rounds_to_next"] == 1
    for unlocked in ("koopman", "forecast_cone", "terrain_wells", "triad", "dissent_novelty"):
        assert unlocked in p3["active_instruments"]
        assert unlocked not in p3["veiled_instruments"]
    assert compute_warmup_phase(4, n_scenes=2)["next_phase"] == "deep_dynamics"

    p5 = compute_warmup_phase(5)
    p7 = compute_warmup_phase(7)
    assert p5["phase"] == WarmupPhase.FULL_TELEMETRY.value
    assert p5["phase_index"] == 3
    assert p5["next_phase"] == "deep_dynamics"
    assert p5["rounds_to_next"] == 3
    assert p7["rounds_to_next"] == 1
    for unlocked in ("conformal", "walk_forward", "hao_moves", "belief_engine", "geometry_layer2"):
        assert unlocked in p5["active_instruments"]
        assert unlocked not in p5["veiled_instruments"]

    p8 = compute_warmup_phase(8)
    p5_multi = compute_warmup_phase(5, n_scenes=2)
    for deep in (p8, p5_multi):
        assert deep["phase"] == WarmupPhase.DEEP_DYNAMICS.value
        assert deep["phase_index"] == 4
        assert deep["next_phase"] is None
        assert deep["rounds_to_next"] == 0
        assert deep["veiled_instruments"] == []
        for unlocked in (
            "multimode_spectrum",
            "limit_cycles",
            "henrici_transient",
            "cross_scene_handoffs",
        ):
            assert unlocked in deep["active_instruments"]

    all_instruments = set(p8["active_instruments"])
    for beats in range(0, 10):
        st = compute_warmup_phase(beats)
        act = set(st["active_instruments"])
        vei = set(st["veiled_instruments"])
        assert act.isdisjoint(vei)
        assert act | vei == all_instruments


def test_causal_ledger_strict_causality_invariance():
    rng = np.random.RandomState(7)
    ledger = CausalStreamLedger(feature_names=["f0", "f1", "f2", "f3"])

    v_a1 = np.array([1.0, 0.2, 0.0, 0.0], dtype=float)
    v_b1 = np.array([0.0, 1.0, 0.1, 0.0], dtype=float)
    v_a2 = np.array([0.8, 0.5, 0.2, 0.0], dtype=float)

    ledger.append("setting_anchor", speaker="Chamber", text="Assembly hall", vector=np.array([0.0, 0.0, 1.0, 0.0]))
    ev_a1 = ledger.append("utterance", speaker="Alice", text="Open", vector=v_a1, scene_id="s1")
    v_a1[0] = -999.0
    assert ev_a1.vector is not None and ev_a1.vector[0] == pytest.approx(1.0)
    with pytest.raises(ValueError):
        ev_a1.vector[0] = 0.0

    ledger.append("utterance", speaker="Bob", text="Reply", vector=v_b1, scene_id="s1")
    ledger.append("prose", text="A pause settles over the room.", scene_id="s1")
    ledger.append("event_shock", speaker="Moderator", text="New ruling", vector=np.array([0.0, 0.0, 0.0, 1.0]), scene_id="s1")
    ev_k = ledger.append("utterance", speaker="Alice", text="Beat two start", vector=v_a2, scene_id="s1")

    k = ev_k.seq
    before = ledger.to_interaction_state(up_to_seq=k)
    before.assert_causal_safe()
    assert before.silence_policy == SilencePolicy.GATED
    assert before.Z_cf.flags.writeable is False
    assert before.Z_raw.flags.writeable is False
    assert not np.any(before.spoken_mask & ~before.present_mask)
    assert before.speakers == ("Alice", "Bob")

    ledger.append("utterance", speaker="Alice", text="Same beat continuation", vector=rng.randn(4), scene_id="s1")
    ledger.append("utterance", speaker="Bob", text="Beat two reply", vector=rng.randn(4), scene_id="s1", nli_stance=0.6, nli_confidence=0.9)
    ledger.append("utterance", speaker="Carol", text="New voice", vector=rng.randn(4), scene_id="s1")
    ledger.append("utterance", speaker="Dave", text="Fourth voice", vector=rng.randn(4), scene_id="s1")
    ledger.append("tool_call", speaker="Carol", text="search('precedent')", scene_id="s1")
    ledger.append("setting_anchor", speaker="Courtyard", text="Outside", vector=rng.randn(4), scene_id="s2")
    ledger.append("event_shock", speaker="Court", text="Verdict issued", vector=rng.randn(4), scene_id="s2")
    ledger.append("utterance", speaker="Eve", text="Scene two opens", vector=rng.randn(4), scene_id="s2", nli_stance=-0.8, nli_confidence=0.95)
    ledger.append("utterance", speaker="Alice", text="Scene two reply", vector=rng.randn(4), scene_id="s2")
    ledger.append("prose", text="Curtain falls.", scene_id="s2")

    after = ledger.to_interaction_state(up_to_seq=k)
    assert np.array_equal(before.Z_raw, after.Z_raw)
    assert np.array_equal(before.Z_cf, after.Z_cf)
    assert np.array_equal(before.spoken_mask, after.spoken_mask)
    assert np.array_equal(before.present_mask, after.present_mask)
    assert before.speakers == after.speakers
    assert before.rounds == after.rounds
    assert before.scene_boundaries == after.scene_boundaries
    assert before.exogenous_shocks == after.exogenous_shocks
    assert before.stance_matrix is None and after.stance_matrix is None
    assert before.stance_confidence is None and after.stance_confidence is None
    assert before.encoder_metadata == after.encoder_metadata


def test_causal_ledger_open_cast_four_tracks_scenes_and_window():
    ledger = CausalStreamLedger()

    ledger.append(
        "setting_anchor",
        speaker="Harbor",
        text="Foggy dockside",
        vector=np.array([1.0, 0.0, 0.0]),
        scene_id="act1",
        metadata={"label": "Harbor Dock"},
    )
    ledger.append("prose", text="Narrator opens act one.", scene_id="act1")
    ledger.append("tool_call", speaker="ToolBot", text="fetch_context()", scene_id="act1")

    ledger.append("utterance", speaker="Alice", text="A1", vector=np.array([1.0, 0.0, 0.0]), scene_id="act1", nli_stance=0.8, nli_confidence=0.9)
    ledger.append("utterance", speaker="Bob", text="B1", vector=np.array([0.0, 1.0, 0.0]), scene_id="act1", nli_stance=-0.6, nli_confidence=0.85)
    assert ledger.speaker_uids == {"Alice": 0, "Bob": 1}

    ledger.append("utterance", speaker="Alice", text="A2", vector=np.array([0.9, 0.1, 0.0]), scene_id="act1")
    ledger.append("utterance", speaker="Bob", text="B2", vector=np.array([0.1, 0.9, 0.0]), scene_id="act1")

    ledger.append("utterance", speaker="Carol", text="C3", vector=np.array([0.0, 0.0, 1.0]), scene_id="act1")
    ledger.append("utterance", speaker="Dave", text="D3", vector=np.array([0.5, 0.5, 0.0]), scene_id="act1")
    ledger.append("utterance", speaker="Eve", text="E3", vector=np.array([0.0, 0.5, 0.5]), scene_id="act1")
    assert ledger.speaker_uids == {"Alice": 0, "Bob": 1, "Carol": 2, "Dave": 3, "Eve": 4}

    ledger.append(
        "event_shock",
        speaker="Herald",
        text="Storm warning",
        vector=np.array([0.0, 0.0, -1.0]),
        scene_id="act2",
        metadata={"label": "storm_shock"},
    )
    ledger.append("utterance", speaker="Carol", text="C4", vector=np.array([0.2, 0.2, 0.8]), scene_id="act2")
    ledger.append("utterance", speaker="Eve", text="E4", vector=np.array([0.1, 0.4, 0.6]), scene_id="act2")

    full = ledger.to_interaction_state()
    full.assert_causal_safe()
    assert full.speakers == ("Alice", "Bob", "Carol", "Dave", "Eve")
    assert "Harbor" not in full.speakers
    assert "ToolBot" not in full.speakers
    assert "Herald" not in full.speakers
    assert len(ledger.setting_anchors()) == 1
    assert ledger.setting_anchors()[0]["label"] == "Harbor Dock"
    assert len(ledger.events(tracks=("prose", "tool_call"))) == 2
    assert len(full.exogenous_shocks) == 1
    assert full.exogenous_shocks[0].label == "storm_shock"
    assert full.shocks_at_round(full.rounds[-1]) == [full.exogenous_shocks[0]]

    assert len(full.scene_boundaries) == 1
    b_idx = full.scene_boundaries[0]
    assert b_idx == full.num_rounds - 1
    assert bool(full.present_mask[b_idx, 0]) is False
    assert bool(full.present_mask[b_idx, 1]) is False
    assert bool(full.present_mask[b_idx, 2]) is True
    assert bool(full.present_mask[b_idx, 4]) is True
    assert np.allclose(full.Z_cf[b_idx, 0], 0.0)
    assert full.ego_transitions(2) == []

    assert full.stance_matrix is not None
    assert full.stance_confidence is not None
    assert full.stance_matrix[0, 0] == pytest.approx(0.8)
    assert full.stance_confidence[0, 1] == pytest.approx(0.85)

    win = ledger.to_interaction_state(window_beats=2)
    win.assert_causal_safe()
    assert win.num_rounds == 2
    assert win.rounds == full.rounds[-2:]
    assert win.scene_boundaries == (1,)
    assert len(win.exogenous_shocks) == 1


def test_adaptive_macro_beat_scheduler_prevents_p2_split_artifacts():
    ledger = CausalStreamLedger()
    v1 = np.array([1.0, 0.0], dtype=float)
    v2 = np.array([3.0, 0.0], dtype=float)
    vb1 = np.array([0.0, 2.0], dtype=float)
    vb2 = np.array([0.0, 4.0], dtype=float)

    e0 = ledger.append("utterance", speaker="A", text="part 1", vector=v1)
    e1 = ledger.append("utterance", speaker="A", text="part 2", vector=v2)
    e2 = ledger.append("utterance", speaker="B", text="b part 1", vector=vb1)
    ledger.append("tool_call", speaker="B", text="lookup()")
    ledger.append("prose", text="B continues immediately.")
    e3 = ledger.append("utterance", speaker="B", text="b part 2", vector=vb2)
    e4 = ledger.append("utterance", speaker="A", text="beat 2 part 1", vector=v1)
    e5 = ledger.append("utterance", speaker="A", text="beat 2 part 2", vector=v2)
    e6 = ledger.append("utterance", speaker="B", text="beat 2 b", vector=vb1)

    assert (e0.round_id, e1.round_id, e2.round_id, e3.round_id) == (1, 1, 1, 1)
    assert (e4.round_id, e5.round_id, e6.round_id) == (2, 2, 2)

    state = ledger.to_interaction_state()
    assert state.rounds == (1, 2)
    assert np.all(state.spoken_mask)
    assert np.allclose(state.Z_raw[0, 0], [2.0, 0.0])
    assert np.allclose(state.Z_raw[0, 1], [0.0, 3.0])

    sched = AdaptiveMacroBeatScheduler()
    r1 = sched.assign("utterance", speaker="P1", round_id=10, scene_id="s1")
    r2 = sched.assign("utterance", speaker="P2", round_id=10, scene_id="s1")
    r3 = sched.assign("utterance", speaker="P1", round_id=15, scene_id="s2")
    assert r1.beat_id == 10 and not r1.is_scene_boundary
    assert r2.beat_id == 10 and not r2.opened_new_beat
    assert r3.beat_id == 15 and r3.opened_new_beat and r3.is_scene_boundary

    q_sched = AdaptiveMacroBeatScheduler(quorum_fraction=0.6, min_quorum=2, max_quorum=8)
    for spk in ("S1", "S2", "S3", "S4", "S5"):
        q_sched.assign("utterance", speaker=spk)
    b_start = q_sched.assign("utterance", speaker="S1").beat_id
    b_next1 = q_sched.assign("utterance", speaker="S2").beat_id
    b_next2 = q_sched.assign("utterance", speaker="S3").beat_id
    b_quorum = q_sched.assign("utterance", speaker="S4").beat_id
    assert b_start == b_next1 == b_next2
    assert b_quorum == b_start + 1


def test_procrustes_online_projector_sign_permanence_and_tectonic_shift():
    rng = np.random.RandomState(42)
    d = 12
    proj = ProcrustesOnlineProjector(min_samples=4, tectonic_threshold_deg=25.0)

    u_empty = proj.update(np.zeros((0, d)))
    assert u_empty.coords_3d.shape == (0, 3)
    assert not proj.is_initialized

    base_pts = np.zeros((16, d), dtype=float)
    seed_3d = np.array(
        [
            [2.2, 0.2, 0.1],
            [-2.1, 0.3, -0.2],
            [0.1, 1.8, -0.3],
            [-0.2, -1.7, 1.6],
            [0.4, 0.3, -1.7],
            [1.6, 1.2, 0.8],
            [-1.5, -1.1, 0.9],
            [0.3, 2.3, -0.6],
            [-0.2, -2.4, 0.7],
            [0.5, 2.5, 0.4],
            [-0.4, -2.5, -0.5],
            [1.1, 1.9, 1.3],
            [-1.0, -1.8, -1.4],
            [0.8, 2.1, -1.1],
            [-0.9, -2.0, 1.2],
            [1.4, -1.3, 0.9],
        ],
        dtype=float,
    )
    base_pts[:, :3] = seed_3d
    base_pts[:, 3:] = 0.04 * rng.randn(16, d - 3)

    for m in (1, 2, 3):
        fb = proj.update(base_pts[:m])
        assert fb.coords_3d.shape == (m, 3)
        assert not proj.is_initialized
        assert fb.delta_theta_deg == 0.0
        assert fb.tectonic_shift is False

    prev_upd = proj.update(base_pts[:4])
    assert proj.is_initialized
    assert prev_upd.coords_3d.shape == (4, 3)
    assert prev_upd.basis.shape == (d, 3)
    assert np.allclose(prev_upd.basis.T @ prev_upd.basis, np.eye(3), atol=1e-10)
    assert prev_upd.delta_theta_deg == 0.0
    assert prev_upd.tectonic_shift is False

    for m in range(5, 17):
        upd = proj.update(base_pts[:m])
        assert upd.coords_3d.shape == (m, 3)
        assert np.allclose(upd.basis.T @ upd.basis, np.eye(3), atol=1e-10)
        sim = _cosine(prev_upd.coords_3d, upd.coords_3d[: m - 1])
        assert sim > 0.90, f"Unexpected sign/rotation flip at m={m}: cosine={sim:.4f}"
        assert upd.tectonic_shift is False
        prev_upd = upd

    ortho_burst = np.zeros((8, d), dtype=float)
    for j in range(8):
        ortho_burst[j, 7] = 12.0 * ((-1) ** j)
        ortho_burst[j, 8] = 9.0 * math.sin(0.9 * j)
    shifted = proj.update(np.vstack([base_pts, ortho_burst]))
    assert shifted.delta_theta_deg > 25.0
    assert shifted.tectonic_shift is True

    anchor_3d = proj.project(np.eye(d)[7])
    assert anchor_3d.shape == (3,)
    assert np.linalg.norm(anchor_3d) > 0.5

    plane_proj = ProcrustesOnlineProjector()
    plane_pts = np.zeros((8, 10), dtype=float)
    plane_pts[:, 0] = np.linspace(-2.0, 2.0, 8)
    plane_pts[:, 1] = np.sin(np.linspace(0.0, 3.0, 8))
    plane_proj.update(plane_pts[:5])
    for m in (6, 7, 8):
        pu = plane_proj.update(plane_pts[:m])
        assert pu.delta_theta_deg < 1e-6
        assert pu.tectonic_shift is False

    proj_2d = ProcrustesOnlineProjector()
    u2 = proj_2d.update(rng.randn(6, 2))
    assert u2.coords_3d.shape == (6, 3)
    assert np.allclose(u2.coords_3d[:, 2], 0.0)
    assert sum(u2.var_explained) == pytest.approx(1.0, abs=1e-6)


def test_additive_potential_field_speed_exactness_rescale_and_persistent_basins():
    field = AdditivePotentialField(n_grid=41, half_extent=3.5, sigma=0.65)
    assert field.detect_basins() == []

    rng = np.random.RandomState(19)
    timings_ms = []
    for _ in range(100):
        x = float(rng.uniform(-2.0, 2.0))
        z = float(rng.uniform(-2.0, 2.0))
        t0 = time.perf_counter()
        rescaled = field.add_point(x, z, weight=0.1)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        assert not rescaled
        timings_ms.append(dt_ms)
    assert max(timings_ms) < 5.0
    assert float(np.mean(timings_ms)) < 1.0

    xs, zs = field.axes
    assert field.grid[20, 20] == pytest.approx(field.evaluate(xs[20], zs[20]), abs=1e-10)

    bf = AdditivePotentialField(n_grid=41, half_extent=3.5, sigma=0.65)
    bf.add_point(-1.5, 0.0, weight=0.20, label_terms=["solar", "grid"])
    assert bf.detect_basins(min_depth=0.35, min_sep_cells=4) == []

    bf.add_point(-1.45, 0.05, weight=0.30, label_terms=["solar", "storage"])
    basins_1 = bf.detect_basins(min_depth=0.35, min_sep_cells=4)
    assert len(basins_1) == 1
    b0_id = basins_1[0].basin_id
    assert b0_id == 0
    assert basins_1[0].depth >= 0.35
    assert "solar" in basins_1[0].top_terms

    bf.add_point(-1.52, -0.04, weight=0.60, label_terms=["solar"])
    basins_1b = bf.detect_basins(min_depth=0.35, min_sep_cells=4)
    assert [b.basin_id for b in basins_1b] == [b0_id]
    assert basins_1b[0].depth > basins_1[0].depth

    bf.add_point(1.6, 0.2, weight=0.50, label_terms=["nuclear", "baseload"])
    basins_2 = bf.detect_basins(min_depth=0.35, min_sep_cells=4)
    assert len(basins_2) == 2
    b1_id = [b.basin_id for b in basins_2 if b.basin_id != b0_id][0]
    assert b1_id == 1

    for dx, dz in ((0.05, -0.04), (-0.03, 0.06), (0.02, 0.01)):
        bf.add_point(1.6 + dx, 0.2 + dz, weight=0.65, label_terms=["nuclear"])
    basins_flipped = bf.detect_basins(min_depth=0.35, min_sep_cells=4)
    by_id = {b.basin_id: b for b in basins_flipped}
    assert set(by_id.keys()) == {b0_id, b1_id}
    assert by_id[b1_id].depth > by_id[b0_id].depth
    assert by_id[b0_id].x < 0.0
    assert by_id[b1_id].x > 0.0
    assert "nuclear" in by_id[b1_id].top_terms

    prev_extent = bf.half_extent
    did_rescale = bf.add_point(0.0, 3.2, weight=0.80, label_terms=["geothermal"])
    assert did_rescale is True
    assert bf.half_extent == pytest.approx(prev_extent * GOLDEN_RATIO, rel=1e-12)
    rxs, rzs = bf.axes
    assert bf.grid[10, 20] == pytest.approx(bf.evaluate(rxs[10], rzs[20]), abs=1e-10)

    basins_post = bf.detect_basins(min_depth=0.35, min_sep_cells=4)
    post_by_id = {b.basin_id: b for b in basins_post}
    assert b0_id in post_by_id and post_by_id[b0_id].x < 0.0
    assert b1_id in post_by_id and 0.8 < post_by_id[b1_id].x < 2.4
    assert len(basins_post) == 3
    b2_id = [bid for bid in post_by_id if bid not in {b0_id, b1_id}][0]
    assert b2_id == 2
    assert post_by_id[b2_id].z == pytest.approx(3.2, abs=0.1)
    assert "geothermal" in post_by_id[b2_id].top_terms

    extent_after = bf.half_extent
    assert bf.add_point(0.1, 0.1, weight=0.1) is False
    assert bf.half_extent == extent_after


def test_stream_event_validation():
    with pytest.raises(ValueError):
        StreamEvent(seq=0, track="unknown", speaker=None, text="x", vector=None)
    with pytest.raises(ValueError):
        StreamEvent(seq=-1, track="prose", speaker=None, text="x", vector=None)
    with pytest.raises(ValueError):
        StreamEvent(seq=0, track="utterance", speaker="A", text="x", vector=np.zeros((2, 2)))


def test_causal_ledger_validation_warmup_and_downstream_integration():
    ledger = CausalStreamLedger()
    ledger.append("prose", text="Prelude")
    with pytest.raises(ValueError):
        ledger.to_interaction_state()

    with pytest.raises(ValueError):
        ledger.append("utterance", speaker="", text="no speaker", vector=np.ones(4))
    with pytest.raises(ValueError):
        ledger.append("utterance", speaker="A", text="no vec", vector=None)

    rng = np.random.RandomState(11)
    speakers = ["A", "B", "C", "D"]
    seq_by_beat = {}
    for beat in range(1, 7):
        for spk in speakers:
            ev = ledger.append(
                "utterance",
                speaker=spk,
                text=f"{spk} beat {beat}",
                vector=rng.randn(6),
                round_id=beat,
                scene_id="scene_1" if beat <= 4 else "scene_2",
            )
        seq_by_beat[beat] = ev.seq

    with pytest.raises(ValueError):
        ledger.append("utterance", speaker="A", text="bad dim", vector=np.ones(3))
    with pytest.raises(ValueError):
        ledger.to_interaction_state(window_beats=0)

    assert ledger.warmup_status(up_to_seq=seq_by_beat[2])["phase"] == "genesis"
    assert ledger.warmup_status(up_to_seq=seq_by_beat[4])["phase"] == "ignition"
    assert ledger.warmup_status(up_to_seq=seq_by_beat[5])["phase"] == "deep_dynamics"

    state = ledger.to_interaction_state()
    state.assert_causal_safe()
    l2_mag, _, _, _ = compute_koopman_metrics(state.Z_cf, active_mask=state.present_mask, seed=42)
    assert math.isfinite(l2_mag)
    geo = analyze_geometric_relationships(state=state, n_null_shuffles=0)
    assert len(geo["speaker_profiles"]) == 4

    monologue = AdaptiveMacroBeatScheduler()
    beats = [monologue.assign("utterance", speaker="Solo").beat_id for _ in range(5)]
    assert beats == [1, 1, 1, 1, 1]

    big_field = AdditivePotentialField(n_grid=41, half_extent=3.5, sigma=0.65)
    assert big_field.add_point(10.0, 0.0, weight=1.0) is True
    assert big_field.half_extent > 10.0 / 0.85
    with pytest.raises(ValueError):
        big_field.add_point(0.0, 0.0, weight=-0.5)
