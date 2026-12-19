from __future__ import annotations

import json
import os
import re

import numpy as np

from klens.cli import main as cli_main
from klens.stream import LiveTranscriptStreamProcessor
from klens.vis_dynamics import (
    export_dynamics_threejs_html,
    extract_dynamics_manifold_data,
    render_dynamics_dashboard,
)


def _make_synthetic_trace(mode: str, T: int = 8, N: int = 5, d: int = 12) -> np.ndarray:
    rng = np.random.default_rng(7)
    base = rng.normal(0.0, 0.35, size=(N, d))
    base -= base.mean(axis=0, keepdims=True)
    Z = np.zeros((T, N, d), dtype=float)
    centroid = np.zeros(d, dtype=float)
    for t in range(T):
        if mode == "converging":
            scale = 0.78 ** t
            centroid = centroid + np.linspace(0.06, -0.04, d) * (0.85 ** t)
        elif mode == "diverging":
            scale = 1.12 ** t
            centroid = centroid + np.sin(np.arange(d) + t * 0.9) * 0.14
        else:
            scale = 1.0 + 0.015 * np.sin(t * 1.4)
            centroid = centroid + np.cos(np.arange(d) + t * 0.4) * 0.03
        Z[t] = centroid[np.newaxis, :] + base * scale + rng.normal(0.0, 0.015, size=(N, d))
    return Z


def test_extract_dynamics_regimes_and_honesty():
    z_conv = _make_synthetic_trace("converging")
    d_conv = extract_dynamics_manifold_data(z_conv)
    assert d_conv["summary"]["final_regime"] in ("CONVERGING", "SLOW_CONVERGENCE")
    assert d_conv["summary"]["final_projected_turns"] is not None
    assert d_conv["summary"]["final_spread"] < d_conv["summary"]["initial_spread"]
    assert len(d_conv["basins"]) >= 2
    assert len(d_conv["terrain"]["contours"]) == 4

    z_div = _make_synthetic_trace("diverging")
    d_div = extract_dynamics_manifold_data(z_div)
    assert d_div["summary"]["final_regime"] == "DIVERGING"
    assert d_div["summary"]["final_projected_turns"] is None
    assert d_div["summary"]["final_spread"] > d_div["summary"]["initial_spread"]

    z_dead = _make_synthetic_trace("deadlock")
    d_dead = extract_dynamics_manifold_data(z_dead)
    assert d_dead["summary"]["final_regime"] in ("DEADLOCK", "DIVERGING")
    assert d_dead["summary"]["final_projected_turns"] is None


def test_silent_speaker_mask_honesty():
    z = _make_synthetic_trace("converging", T=6, N=4, d=8)
    z[2, 3, :] = 0.0
    z[3, 3, :] = 0.0
    data = extract_dynamics_manifold_data(z)
    assert data["rounds"][2]["active_count"] == 3
    assert data["rounds"][2]["speakers"][3]["active"] is False
    assert data["rounds"][2]["speakers"][3]["has_spoken"] is True
    assert data["rounds"][0]["active_count"] == 4


def test_export_threejs_html_and_static_png(tmp_path):
    proc = LiveTranscriptStreamProcessor(auto_init_csv=False)
    turns = [
        (1, "Alice", "Monetary liquidity facilities stabilize treasury markets immediately."),
        (1, "Bob", "Fiscal inflation risk requires careful interest rate discipline."),
        (1, "Carol", "Treasury liquidity and rate cuts calm credit spreads quickly."),
        (2, "Alice", "Emergency liquidity support protects treasury auctions and banks."),
        (2, "Bob", "Targeted liquidity facilities paired with inflation guidance can work."),
        (2, "Carol", "Coordinated rate cuts and liquidity facilities reassure credit markets."),
        (3, "Alice", "Agreed: emergency liquidity facilities and rate cuts stabilize markets."),
        (3, "Bob", "Agreed: coordinated rate cuts with liquidity facilities stabilize credit."),
        (3, "Carol", "Consensus on emergency rate cuts and treasury liquidity facilities."),
    ]
    for r, spk, txt in turns:
        proc.ingest_turn(round_id=r, speaker=spk, text=txt)
    for r in (1, 2, 3):
        proc.process_round_event(r)

    html_out = tmp_path / "dynamics_test.html"
    written = export_dynamics_threejs_html(proc, str(html_out), title="Unit Test 3D Manifold")
    assert os.path.exists(written)
    html = html_out.read_text(encoding="utf-8")

    assert '<meta name="color-scheme" content="dark light" />' in html
    assert 'type="range"' in html
    assert 'popover="hint"' in html
    assert "three@0.170.0" in html
    assert "window.KLENS_DYNAMICS" in html
    assert 'terrainMode: "wells"' in html
    assert "setTerrainMode" in html
    assert "toggleFullscreen" in html
    assert "touch-action: none" in html
    assert "@media (max-width: 960px)" in html

    m = re.search(r"const DATA = (\{.*?\});\n", html)
    assert m is not None
    parsed = json.loads(m.group(1))
    assert parsed["summary"]["n_rounds"] == 3
    assert parsed["summary"]["n_speakers"] == 3
    assert any(b["label"] for b in parsed["basins"])
    assert any(s["quote"] for s in parsed["rounds"][0]["speakers"])

    png_out = tmp_path / "dynamics_test.png"
    render_dynamics_dashboard(proc, output_path=str(png_out), show=False)
    assert png_out.exists()
    assert png_out.stat().st_size > 20_000


def test_cli_plot_dynamics_style(tmp_path):
    sample = tmp_path / "mini.json"
    sample.write_text(
        json.dumps(
            [
                {"round": 1, "speaker": "A", "text": "Solar grid storage cuts peak emissions."},
                {"round": 1, "speaker": "B", "text": "Nuclear baseload secures grid reliability."},
                {"round": 2, "speaker": "A", "text": "Pairing solar storage with nuclear baseload works."},
                {"round": 2, "speaker": "B", "text": "Hybrid nuclear baseload and solar storage secures reliability."},
                {"round": 3, "speaker": "A", "text": "Consensus on hybrid nuclear baseload and solar storage."},
                {"round": 3, "speaker": "B", "text": "Consensus reached on hybrid nuclear and solar grid storage."},
            ]
        ),
        encoding="utf-8",
    )
    png_path = tmp_path / "out_dyn.png"
    html_path = tmp_path / "out_dyn.html"
    rc = cli_main(
        [
            "plot",
            str(sample),
            "--style",
            "dynamics",
            "--output",
            str(png_path),
            "--html",
            str(html_path),
        ]
    )
    assert rc == 0
    assert png_path.exists() and png_path.stat().st_size > 15_000
    assert html_path.exists() and "KLENS_DYNAMICS" in html_path.read_text(encoding="utf-8")
