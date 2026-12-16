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
