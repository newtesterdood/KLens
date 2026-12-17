from __future__ import annotations

import math
import os
import tempfile

import matplotlib.image as mpimg
import numpy as np

from klens.cli import main
from klens.geometry import analyze_geometric_relationships
from klens.models import TranscriptTurn
from klens.stream import LiveTranscriptStreamProcessor
from klens.vis import render_spectral_dashboard
from klens.vis_geometry import (
    extract_geometric_relationships_data,
    render_geometric_relationships_dashboard,
)

SAMPLES_DIR = os.path.join(os.path.dirname(__file__), "..", "samples")


def test_convex_bridge_and_polytope_topologies():
    # Bipolar Dipole + Convex Bridge sitting cleanly at 50/50 midpoint between two opposing poles
    speakers = ["PoleA1", "PoleA2", "PoleB1", "PoleB2", "Mediator"]
    Z_bridge = np.array([
        [[1.0, 0.0, 0.0], [0.98, 0.02, 0.0], [0.0, 1.0, 0.0], [0.02, 0.98, 0.0], [0.5, 0.5, 0.0]],
        [[1.0, 0.0, 0.0], [0.99, 0.01, 0.0], [0.0, 1.0, 0.0], [0.01, 0.99, 0.0], [0.5, 0.5, 0.0]],
        [[1.0, 0.0, 0.0], [0.99, 0.01, 0.0], [0.0, 1.0, 0.0], [0.01, 0.99, 0.0], [0.5, 0.5, 0.0]],
    ], dtype=float)
    res = analyze_geometric_relationships(Z_bridge, speakers=speakers)
    profs = {p["speaker"]: p for p in res["speaker_profiles"]}
    assert profs["Mediator"]["bridge_score"] >= 0.70
    assert profs["Mediator"]["bridge_score"] > profs["PoleA1"]["bridge_score"] + 0.4
    assert res["convex_bridge_detected"] == "Mediator"

    # Simplex Standoff (3 mutually orthogonal multi-agent corners forming 120 deg simplex)
    Z_simplex = np.array([
        [[1.0, 0.0, 0.0], [0.98, 0.05, 0.0], [0.0, 1.0, 0.0], [0.05, 0.98, 0.0], [0.0, 0.0, 1.0], [0.0, 0.05, 0.98]],
        [[1.0, 0.0, 0.0], [0.98, 0.05, 0.0], [0.0, 1.0, 0.0], [0.05, 0.98, 0.0], [0.0, 0.0, 1.0], [0.0, 0.05, 0.98]],
    ], dtype=float)
    res_sim = analyze_geometric_relationships(Z_simplex)
    assert res_sim["polytope_topology"]["label"] == "Simplex Standoff"
    assert 95.0 <= res_sim["polytope_topology"]["mean_pairwise_angle_deg"] <= 130.0

    # Collapsed Consensus
    Z_col = np.ones((3, 4, 3), dtype=float)
    res_col = analyze_geometric_relationships(Z_col)
    assert res_col["polytope_topology"]["label"] == "Collapsed Consensus"


def test_moving_goalposts_overton_shadow_and_pendulum():
    # 1. Moving Goalposts: Peers step along +x toward Mover, while Mover keeps stepping further +x!
    speakers = ["Peer1", "Peer2", "Peer3", "Mover"]
    Z_gp = np.array([
        [[0.0, 0.1], [0.0, -0.1], [0.0, 0.0], [2.0, 0.0]],
        [[0.6, 0.1], [0.6, -0.1], [0.6, 0.0], [2.8, 0.0]],
        [[1.2, 0.1], [1.2, -0.1], [1.2, 0.0], [3.6, 0.0]],
        [[1.8, 0.1], [1.8, -0.1], [1.8, 0.0], [4.4, 0.0]],
    ], dtype=float)
    res_gp = analyze_geometric_relationships(Z_gp, speakers=speakers)
    profs_gp = {p["speaker"]: p for p in res_gp["speaker_profiles"]}
    assert profs_gp["Mover"]["goalpost_score"] >= 0.80
    assert profs_gp["Mover"]["extended_role"] == "Moving Goalposts"
    assert res_gp["moving_goalposts_detected"] == "Mover"

    # 2. Overton Shadow: All agents drift steadily along +x, while Shadow tracks +x at fixed perpendicular y=+2.0 offset
    Z_sh = np.array([
        [[0.0, 0.0], [0.1, 0.1], [-0.1, -0.1], [0.0, 2.0]],
        [[1.0, 0.0], [1.1, 0.1], [0.9, -0.1], [1.0, 2.0]],
        [[2.0, 0.0], [2.1, 0.1], [1.9, -0.1], [2.0, 2.0]],
        [[3.0, 0.0], [3.1, 0.1], [2.9, -0.1], [3.0, 2.0]],
    ], dtype=float)
    res_sh = analyze_geometric_relationships(Z_sh, speakers=["Core1", "Core2", "Core3", "Shadow"])
    profs_sh = {p["speaker"]: p for p in res_sh["speaker_profiles"]}
    assert profs_sh["Shadow"]["shadow_score"] >= 0.80
    assert profs_sh["Shadow"]["velocity_parallelism"] >= 0.95

    # 3. Pendulum (true A -> B -> A -> B reversal) vs. sequential A -> B -> C topic drift
    Z_pd = np.array([
        [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
        [[-1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 1.0, 0.0]],
        [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]],
        [[-1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
    ], dtype=float)
    res_pd = analyze_geometric_relationships(Z_pd, speakers=["FlipFlop", "Steady", "Sequential"])
    profs_pd = {p["speaker"]: p for p in res_pd["speaker_profiles"]}
    assert profs_pd["FlipFlop"]["pendulum_score"] >= 0.95
    assert profs_pd["FlipFlop"]["extended_role"] == "Pendulum"
    assert profs_pd["Sequential"]["pendulum_score"] < 0.25


def test_vortex_reframer_wedge_rank_and_procedural_facilitator():
    # 1. Vortex: circular orbit in (x, y) plane around origin
    T = 8
    angles = np.linspace(0.0, 1.5 * np.pi, T)
    Z_vort = np.zeros((T, 3, 2), dtype=float)
    for t, th in enumerate(angles):
        for i in range(3):
            ph = th + i * (2.0 * math.pi / 3.0)
            Z_vort[t, i] = [math.cos(ph), math.sin(ph)]
    res_v = analyze_geometric_relationships(Z_vort)
    assert res_v["vortex_circulation_index"] >= 0.70

    # 2. Grassmannian Frame Rotation (Reframer) & Wedge Splitter
    Z_rot = np.array([
        [[1.0, 0.0, 0.0, 0.0], [0.9, 0.1, 0.0, 0.0], [-0.9, 0.1, 0.0, 0.0], [-1.0, 0.0, 0.0, 0.0]],
        [[1.0, 0.0, 0.0, 0.0], [0.9, 0.1, 0.0, 0.0], [-0.9, 0.1, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]],
        [[0.1, 0.0, 0.9, 0.2], [0.1, 0.0, -0.9, 0.2], [-0.1, 0.0, 0.8, -0.3], [0.0, 0.0, 1.0, 0.0]],
    ], dtype=float)
    res_rot = analyze_geometric_relationships(Z_rot, speakers=["A", "B", "C", "Catalyst"])
    assert res_rot["max_frame_rotation_deg"] >= 45.0
    assert res_rot["reframer_detected"] == "Catalyst"

    # 3. Broken Record (PR = 1.0) vs. Umbrella Synthesizer (PR ~ 4.0)
    Z_rank = np.array([
        [[1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0]],
        [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]],
        [[1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]],
        [[1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0]],
    ], dtype=float)
    res_rk = analyze_geometric_relationships(Z_rank, speakers=["BrokenRec", "Umbrella"])
    profs_rk = {p["speaker"]: p for p in res_rk["speaker_profiles"]}
    assert profs_rk["BrokenRec"]["rank_style"] == "Broken Record"
    assert profs_rk["BrokenRec"]["effective_rank"] == 1.0
    assert profs_rk["Umbrella"]["rank_style"] == "Umbrella Synthesizer"
    assert profs_rk["Umbrella"]["effective_rank"] >= 3.5

    # 4. Procedural Facilitator separation via live stream records
    proc = LiveTranscriptStreamProcessor(auto_init_csv=False)
    turns = [
        (1, "Moderator", "Thank you, counsel. Next question?"),
        (1, "AdvocateA", "The statutory text clearly prohibits broad executive immunity under constitutional separation of powers and precedent."),
        (1, "AdvocateB", "Official acts require absolute criminal immunity so future presidents can exercise core constitutional duties without fear of prosecution."),
        (2, "Moderator", "Your time is up. Let us proceed to rebuttal?"),
        (2, "AdvocateA", "Criminal accountability under federal statutes remains essential to deter abuse of official executive authority."),
        (2, "AdvocateB", "Without immunity for core official duties, partisan prosecutions would paralyze executive branch decision making."),
    ]
    for r, s, tx in turns:
        proc.ingest_turn(r, s, tx)
    m = proc.process_round_event(2)
    assert m is not None
    assert "Moderator" in m.procedural_facilitators
    assert m.geometric_roles["Moderator"] == "Procedural Facilitator"
    assert m.geometric_roles["AdvocateA"] != "Procedural Facilitator"


def test_geometry_dashboard_cli_and_api_rendering():
    bush_file = os.path.join(SAMPLES_DIR, "debate_bush_clinton_perot_1992.json")
    with tempfile.TemporaryDirectory() as tmpdir:
        out_cli = os.path.join(tmpdir, "bush_geometry.png")
        assert main(["plot", bush_file, "--style", "geometry", "--output", out_cli]) == 0
        assert os.path.getsize(out_cli) > 20000
        img = mpimg.imread(out_cli)
        assert float(np.std(img[:, :, :3])) > 0.05

        out_raw = os.path.join(tmpdir, "raw_geometry.png")
        Z_raw = np.random.RandomState(5).rand(4, 4, 6)
        fig = render_geometric_relationships_dashboard(Z_raw, output_path=out_raw, dpi=110)
        assert fig is not None and len(fig.axes) >= 5
        assert os.path.getsize(out_raw) > 10000


def test_planted_converger_diverger_anchor_orbiter_and_spirals():
    T = 6
    # 1. Pure Converger vs. Pure Diverger around static centroid at origin
    Z_rad = np.zeros((T, 4, 3), dtype=float)
    for t in range(T):
        r_conv = 2.0 - 0.30 * t
        r_div = 0.4 + 0.30 * t
        Z_rad[t, 0] = [r_conv, 0.0, 0.0]
        Z_rad[t, 1] = [-r_conv, 0.0, 0.0]
        Z_rad[t, 2] = [0.0, r_div, 0.0]
        Z_rad[t, 3] = [0.0, -r_div, 0.0]
    res_rad = analyze_geometric_relationships(Z_rad, speakers=["ConvA", "ConvB", "DivA", "DivB"])
    profs_rad = {p["speaker"]: p for p in res_rad["speaker_profiles"]}
    assert profs_rad["ConvA"]["radial_velocity"] < -0.15
    assert "Converger" in profs_rad["ConvA"]["layer2_tags"]
    assert profs_rad["DivA"]["radial_velocity"] > 0.15
    assert "Diverger" in profs_rad["DivA"]["layer2_tags"]
    assert len(profs_rad["ConvA"]["per_round"]["radial_velocity"]) == T

    # 2. Path-Length Anchor in a drifting room vs. Orbiter at constant radius
    Z_ao = np.zeros((T, 4, 3), dtype=float)
    for t in range(T):
        drift = 0.6 * t
        Z_ao[t, 0] = [0.0, 0.0, 1.0]
        Z_ao[t, 1] = [drift + 1.0, 0.2, 0.0]
        Z_ao[t, 2] = [drift + 1.0, -0.2, 0.0]
        Z_ao[t, 3] = [drift + 1.2, 0.0, 0.1]
    res_ao = analyze_geometric_relationships(Z_ao, speakers=["Anchor", "Drift1", "Drift2", "Drift3"])
    profs_ao = {p["speaker"]: p for p in res_ao["speaker_profiles"]}
    assert profs_ao["Anchor"]["anchor_score"] >= 0.70
    assert profs_ao["Anchor"]["anchor_score"] > profs_ao["Drift1"]["anchor_score"] + 0.50
    assert "Anchor" in profs_ao["Anchor"]["layer2_tags"]
    assert res_ao["anchor_detected"] == "Anchor"

    # Constant-radius orbiter must read as Orbiter, NOT Anchor
    Z_orb = np.zeros((8, 4, 3), dtype=float)
    for t in range(8):
        th = t * (math.pi / 4.0)
        Z_orb[t, 0] = [math.cos(th), math.sin(th), 0.0]
        Z_orb[t, 1] = [0.1 * t, 0.0, 0.2]
        Z_orb[t, 2] = [0.1 * t, 0.0, -0.2]
        Z_orb[t, 3] = [0.1 * t, 0.0, 0.0]
    res_orb = analyze_geometric_relationships(Z_orb, speakers=["Orbiter", "C1", "C2", "C3"])
    profs_orb = {p["speaker"]: p for p in res_orb["speaker_profiles"]}
    assert profs_orb["Orbiter"]["orbiter_score"] >= 0.80
    assert "Orbiter" in profs_orb["Orbiter"]["layer2_tags"]
    assert profs_orb["Orbiter"]["anchor_score"] < 0.25
    assert "Anchor" not in profs_orb["Orbiter"]["layer2_tags"]

    # 3. Spiral In vs. Spiral Out
    Z_sp = np.zeros((8, 4, 3), dtype=float)
    for t in range(8):
        th = t * (math.pi / 3.5)
        r_in = 2.0 * (0.82 ** t)
        r_out = 0.4 * (1.22 ** t)
        Z_sp[t, 0] = [r_in * math.cos(th), r_in * math.sin(th), 0.0]
        Z_sp[t, 1] = [-r_in * math.cos(th), -r_in * math.sin(th), 0.0]
        Z_sp[t, 2] = [r_out * math.cos(th), r_out * math.sin(th), 0.5]
        Z_sp[t, 3] = [-r_out * math.cos(th), -r_out * math.sin(th), -0.5]
    res_sp = analyze_geometric_relationships(Z_sp, speakers=["SpIn1", "SpIn2", "SpOut1", "SpOut2"])
    profs_sp = {p["speaker"]: p for p in res_sp["speaker_profiles"]}
    assert profs_sp["SpIn1"]["spiral_score"] < -0.06
    assert "Spiral In" in profs_sp["SpIn1"]["layer2_tags"]
    assert profs_sp["SpOut1"]["spiral_score"] > 0.06
    assert "Spiral Out" in profs_sp["SpOut1"]["layer2_tags"]


def test_planted_satellite_shear_limit_cycle_and_multilabel_bridge():
    # 1. Satellite inside persistent faction + Room-Level Shear (0 migrations)
    T = 6
    Z_sat = np.zeros((T, 6, 3), dtype=float)
    for t in range(T):
        Z_sat[t, 0] = [1.0, 0.02, 0.0]
        Z_sat[t, 1] = [0.99, -0.02, 0.0]
        Z_sat[t, 2] = [0.98, 0.02 + 0.09 * t, 0.04 * t]
        Z_sat[t, 3] = [0.0, 1.0, 0.0]
        Z_sat[t, 4] = [0.02, 0.99, 0.0]
        Z_sat[t, 5] = [-0.02, 0.98, 0.0]
    res_sat = analyze_geometric_relationships(
        Z_sat,
        speakers=["A1", "A2", "SatA", "B1", "B2", "B3"],
    )
    profs_sat = {p["speaker"]: p for p in res_sat["speaker_profiles"]}
    assert profs_sat["SatA"]["faction_persistence"] >= 0.70
    assert profs_sat["SatA"]["satellite_slope"] > 0.05
    assert profs_sat["SatA"]["satellite_score"] >= 0.45
    assert "Satellite" in profs_sat["SatA"]["layer2_tags"]
    assert res_sat["satellite_detected"] == "SatA"
    assert res_sat["shear"]["detected"] is True
    assert res_sat["shear"]["migration_count"] == 0

    # 2. Bridge not_applicable when < 2 multi-member factions (3 singleton speakers)
    Z_3spk = np.array([
        [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.5, 0.5, 0.0]],
        [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.5, 0.5, 0.0]],
        [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.5, 0.5, 0.0]],
    ], dtype=float)
    res_3 = analyze_geometric_relationships(Z_3spk, speakers=["P1", "P2", "Mid"])
    assert res_3["bridge_applicable"] is False
    assert res_3["bridge_status"] == "not_applicable"
    assert res_3["bridge_na_reason"] == "lt_4_speakers"
    assert res_3["convex_bridge_detected"] is None
    for prof in res_3["speaker_profiles"]:
        assert prof["bridge_score"] == 0.0
        assert prof["bridge_applicable"] is False
        assert prof["bridge_status"] == "not_applicable"
        assert all(v == 0.0 for v in prof["per_round"]["bridge_score"])

    # 3. Multi-label co-occurrence: Anchor + Convex Bridge simultaneously
    # Room drifts in z from 1.0 -> 0.0 toward SteadyBridge waiting at [0.5, 0.5, 0.0]
    Z_ml = np.zeros((5, 5, 3), dtype=float)
    for t in range(5):
        s = 0.25 * (4 - t)
        Z_ml[t, 0] = [1.0, 0.0, s]
        Z_ml[t, 1] = [0.98, 0.02, s]
        Z_ml[t, 2] = [0.0, 1.0, s]
        Z_ml[t, 3] = [0.02, 0.98, s]
        Z_ml[t, 4] = [0.5, 0.5, 0.0]
    res_ml = analyze_geometric_relationships(Z_ml, speakers=["A1", "A2", "B1", "B2", "SteadyBridge"])
    profs_ml = {p["speaker"]: p for p in res_ml["speaker_profiles"]}
    assert "Anchor" in profs_ml["SteadyBridge"]["layer2_tags"]
    assert "Convex Bridge" in profs_ml["SteadyBridge"]["layer2_tags"]

    # 4. Planted Limit Cycle with known period T = 4.0 rounds
    T_cyc = 12
    Z_cyc = np.zeros((T_cyc, 3, 2), dtype=float)
    for t in range(T_cyc):
        th = t * (2.0 * math.pi / 4.0)
        for i in range(3):
            ph = th + i * (2.0 * math.pi / 3.0)
            Z_cyc[t, i] = [math.cos(ph), math.sin(ph)]
    res_cyc = analyze_geometric_relationships(Z_cyc, speakers=["C1", "C2", "C3"])
    assert res_cyc["limit_cycle"]["detected"] is True
    assert 3.4 <= float(res_cyc["limit_cycle"]["period_rounds"]) <= 4.6


def test_silent_carry_forward_speaker_not_anchor():
    Z = np.zeros((5, 5, 3), dtype=float)
    spoken = np.ones((5, 5), dtype=bool)
    spoken[1:, 0] = False
    for t in range(5):
        drift = 0.6 * t
        Z[t, 0] = [0.5, 0.5, 1.0] if t == 0 else [0.0, 0.0, 0.0]
        Z[t, 1] = [drift + 1.0, 0.05, 0.0]
        Z[t, 2] = [drift + 0.98, -0.05, 0.0]
        Z[t, 3] = [drift + 0.05, 1.0, 0.0]
        Z[t, 4] = [drift - 0.05, 0.98, 0.0]
    for mode in ("adaptive", "fixed"):
        res = analyze_geometric_relationships(
            Z,
            speakers=["SilentOne", "A1", "A2", "B1", "B2"],
            spoken_mask=spoken,
            threshold_mode=mode,
        )
        profs = {p["speaker"]: p for p in res["speaker_profiles"]}
        so = profs["SilentOne"]
        for key in (
            "radial_velocity",
            "anchor_score",
            "orbiter_score",
            "spiral_score",
            "satellite_score",
            "bridge_score",
            "wedge_score",
            "reframer_score",
            "goalpost_score",
            "shadow_score",
            "pendulum_score",
            "vortex_score",
        ):
            assert so[key] == 0.0, f"SilentOne contaminated {key}={so[key]} in mode={mode}"
        assert so["layer2_tags"] == []


def test_adaptive_vs_fixed_threshold_modes_and_percentiles():
    import pytest

    with pytest.raises(ValueError):
        analyze_geometric_relationships(np.ones((3, 3, 2)), threshold_mode="invalid")

    # Realistic attenuated Anchor: Anchor moves modestly (path ~ 0.60 * peer_path) so anchor_score ~ 0.35-0.45
    T = 6
    Z_att = np.zeros((T, 5, 3), dtype=float)
    for t in range(T):
        drift = 0.5 * t
        Z_att[t, 0] = [0.28 * t, 0.0, 1.0]
        Z_att[t, 1] = [drift + 1.0, 0.2, 0.0]
        Z_att[t, 2] = [drift + 1.0, -0.2, 0.0]
        Z_att[t, 3] = [drift + 1.1, 0.1, 0.0]
        Z_att[t, 4] = [drift + 0.9, -0.1, 0.0]

    res_adapt = analyze_geometric_relationships(
        Z_att, speakers=["QuietAnchor", "D1", "D2", "D3", "D4"], threshold_mode="adaptive"
    )
    res_fixed = analyze_geometric_relationships(
        Z_att, speakers=["QuietAnchor", "D1", "D2", "D3", "D4"], threshold_mode="fixed"
    )
    pa = {p["speaker"]: p for p in res_adapt["speaker_profiles"]}["QuietAnchor"]
    pf = {p["speaker"]: p for p in res_fixed["speaker_profiles"]}["QuietAnchor"]
    assert 0.25 <= pa["anchor_score"] < 0.55
    assert pa["score_percentiles"]["anchor_score"] == 1.0
    assert "Anchor" in pa["layer2_tags"]
    assert res_adapt["anchor_detected"] == "QuietAnchor"
    assert "Anchor" not in pf["layer2_tags"]
    assert res_fixed["anchor_detected"] is None
    assert res_adapt["calibration_summary"]["n_null_shuffles"] == 40
    assert "radial_velocity" in pa["null_z_scores"]

    # Flat uniform drift room: everyone moves identically -> adaptive must NOT fabricate an Anchor
    Z_flat = np.zeros((5, 4, 3), dtype=float)
    for t in range(5):
        for i in range(4):
            Z_flat[t, i] = [0.5 * t + 0.1 * i, 0.2 * (i % 2), 0.0]
    res_flat = analyze_geometric_relationships(Z_flat, threshold_mode="adaptive")
    assert res_flat["anchor_detected"] is None
    for p in res_flat["speaker_profiles"]:
        assert "Anchor" not in p["layer2_tags"]

    # CLI --threshold-mode fixed and adaptive both run cleanly
    bush_file = os.path.join(SAMPLES_DIR, "debate_bush_clinton_perot_1992.json")
    with tempfile.TemporaryDirectory() as tmpdir:
        out_f = os.path.join(tmpdir, "bush_fixed.png")
        assert main(["plot", bush_file, "--style", "geometry", "--threshold-mode", "fixed", "--output", out_f]) == 0
        assert os.path.getsize(out_f) > 20000


def test_layer1_triad_invariance():
    from klens.spectral import classify_geometric_triad

    rng = np.random.RandomState(11)
    Z = rng.randn(5, 6, 8)
    speakers = [f"S{i}" for i in range(6)]
    for mode in ("adaptive", "fixed"):
        triad_direct, contra_direct = classify_geometric_triad(Z, speakers=speakers, seed=42, threshold_mode=mode)
        res = analyze_geometric_relationships(Z, speakers=speakers, seed=42, threshold_mode=mode)
        assert res["triad_roles"] == triad_direct
        assert res["contrarian_detected"] == contra_direct
