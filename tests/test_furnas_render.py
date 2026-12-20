from __future__ import annotations

import os
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from klens.cli import main as cli_main
from klens.engine import AnalysisRequest, run_analysis
from klens.render_svg import (
    TIER_A_STYLES,
    HeadlessSvgRenderer,
    has_js_runtime,
    render_lens_file,
    render_lens_svg,
)
from klens.ui_bundle import export_furnas_html, has_ui_assets
from klens.vis_dynamics import export_dynamics_threejs_html

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"


@pytest.fixture(scope="module")
def sample_analysis():
    sample = SAMPLES_DIR / "real_llm_negotiation_targeted_adv.json"
    req = AnalysisRequest(
        transcript_path=str(sample),
        encoder_mode="tfidf",
        title="Targeted Adversary Negotiation",
        domain="debate",
    )
    return run_analysis(req)


def test_js_runtime_and_ui_assets_present():
    assert has_js_runtime() is True
    assert has_ui_assets() is True


@pytest.mark.parametrize("style", TIER_A_STYLES)
def test_headless_svg_renders_all_tier_a_lenses(sample_analysis, style):
    svg_xml = render_lens_svg(sample_analysis.bundle, style, width=1200, height=760)
    assert svg_xml.lstrip().startswith("<svg")
    assert svg_xml.rstrip().endswith("</svg>")
    assert "NaN" not in svg_xml
    assert "undefined" not in svg_xml
    root = ET.fromstring(svg_xml)
    assert root.tag.endswith("svg")
    assert root.attrib.get("width") == "1200"
    assert root.attrib.get("height") == "760"


def test_headless_renderer_focus_round_peaks_and_warm_speed(sample_analysis, tmp_path):
    renderer = HeadlessSvgRenderer()
    try:
        _ = renderer.render_svg(sample_analysis.bundle, "triad")

        t0 = time.perf_counter()
        svg_focused = renderer.render_svg(
            sample_analysis.bundle,
            "dynamics",
            round_idx=3,
            focus=[0, 1],
            terrain_mode="peaks",
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert elapsed_ms < 200.0
        assert "NaN" not in svg_focused
        ET.fromstring(svg_focused)
    finally:
        renderer.close()

    svg_path = tmp_path / "triad.svg"
    png_path = tmp_path / "triad.png"
    pdf_path = tmp_path / "triad.pdf"

    render_lens_file(sample_analysis.bundle, "triad", str(svg_path))
    render_lens_file(sample_analysis.bundle, "triad", str(png_path))
    render_lens_file(sample_analysis.bundle, "triad", str(pdf_path))

    assert svg_path.exists() and svg_path.read_text(encoding="utf-8").startswith("<svg")
    assert png_path.exists() and png_path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert png_path.stat().st_size > 20_000
    assert pdf_path.exists() and pdf_path.read_bytes()[:5] == b"%PDF-"


def test_export_furnas_standalone_html_offline_and_compact(sample_analysis, tmp_path):
    html_path = tmp_path / "furnas_offline.html"
    written = export_furnas_html(sample_analysis, str(html_path), title="Furnas Offline Test")
    assert os.path.exists(written)
    raw = html_path.read_bytes()
    assert len(raw) < 2_500_000

    text = raw.decode("utf-8")
    assert '<meta name="color-scheme" content="dark light" />' in text
    assert "window.__KLENS_BUNDLE__" in text
    assert "KLENS_FURNAS" in text
    assert "KLENS_DYNAMICS" in text
    assert "three.js 0.180.0" in text
    assert "cdn.jsdelivr.net" not in text
    assert "unpkg.com" not in text
    assert "touch-action: none" in text

    via_vis = tmp_path / "via_vis_furnas.html"
    export_dynamics_threejs_html(sample_analysis.bundle, str(via_vis), title="Bundle Auto Dispatch")
    assert "window.__KLENS_BUNDLE__" in via_vis.read_text(encoding="utf-8")

    via_flag = tmp_path / "via_flag_furnas.html"
    export_dynamics_threejs_html(sample_analysis.processor, str(via_flag), furnas=True)
    assert "window.__KLENS_BUNDLE__" in via_flag.read_text(encoding="utf-8")


def test_cli_plot_tier_a_svg_and_furnas_html(tmp_path):
    sample = SAMPLES_DIR / "real_llm_negotiation_targeted_adv.json"
    out_svg = tmp_path / "conformal.svg"
    rc = cli_main(["plot", str(sample), "--style", "conformal", "--output", str(out_svg)])
    assert rc == 0
    svg_txt = out_svg.read_text(encoding="utf-8")
    assert svg_txt.lstrip().startswith("<svg")
    assert "NaN" not in svg_txt

    out_html = tmp_path / "dynamics_furnas.html"
    rc2 = cli_main(["plot", str(sample), "--style", "dynamics", "--html", str(out_html)])
    assert rc2 == 0
    html_txt = out_html.read_text(encoding="utf-8")
    assert "window.__KLENS_BUNDLE__" in html_txt
    assert "KLENS_DYNAMICS" in html_txt
    assert "cdn.jsdelivr.net" not in html_txt


@pytest.mark.parametrize(
    "style,expected_h",
    [
        ("triad", 1080),
        ("conformal", 1080),
        ("rigor", 1120),
        ("integrity", 1100),
        ("paths", 1080),
        ("flow", 1040),
        ("footprints", 960),
    ],
)
def test_option_b_dossier_and_paper_theme(sample_analysis, tmp_path, style, expected_h):
    svg_dark = render_lens_svg(sample_analysis.bundle, style, density="dossier", theme="dark")
    svg_paper = render_lens_svg(sample_analysis.bundle, style, density="dossier", theme="paper")
    for xml in (svg_dark, svg_paper):
        assert "NaN" not in xml and "undefined" not in xml
        root = ET.fromstring(xml)
        assert int(root.attrib["height"]) == expected_h
    assert "#ffffff" in svg_paper.lower()
    assert "klens-bg-wash" not in svg_paper

    sample = SAMPLES_DIR / "real_llm_negotiation_targeted_adv.json"
    out_dossier = tmp_path / f"{style}_paper.svg"
    rc = cli_main(["plot", str(sample), "--style", style, "--theme", "paper", "--output", str(out_dossier)])
    assert rc == 0
    assert ET.fromstring(out_dossier.read_text(encoding="utf-8")).attrib["height"] == str(expected_h)

    out_compact = tmp_path / f"{style}_compact.svg"
    rc2 = cli_main(["plot", str(sample), "--style", style, "--compact", "--output", str(out_compact)])
    assert rc2 == 0
    compact_txt = out_compact.read_text(encoding="utf-8")
    assert ET.fromstring(compact_txt).attrib["height"] == "760"
    assert "#ffffff" in compact_txt.lower()


def test_default_auto_theme_uses_paper_for_2d_and_dark_for_dynamics(sample_analysis):
    svg_triad = render_lens_svg(sample_analysis.bundle, "triad")
    assert "#ffffff" in svg_triad.lower()
    assert "klens-bg-wash" not in svg_triad

    svg_dyn = render_lens_svg(sample_analysis.bundle, "dynamics")
    assert "#060a14" in svg_dyn.lower()
    assert "klens-bg-wash" in svg_dyn
