from __future__ import annotations

import json
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from klens.api import start_server
from klens.cli import main as cli_main
from klens.engine import AnalysisRequest, run_analysis
from klens.render_svg import render_lens_svg
from klens.ui_bundle import assemble_folio_html, export_folio_html, has_ui_assets

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLES_DIR = REPO_ROOT / "samples"
_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

LATENTTAP_ML_JARGON = (
    "W_down",
    "SwiGLU",
    "Logit Lens",
    "J-Lens",
    "Qwen",
    "SAE latent",
    "Residual Highway",
    "Neuron Specimen",
)


@pytest.fixture(scope="module")
def debate_analysis():
    sample = SAMPLES_DIR / "debate_bush_clinton_perot_1992.json"
    req = AnalysisRequest(
        transcript_path=str(sample),
        encoder_mode="tfidf",
        title="1992 Presidential Debate",
        domain="debate",
    )
    return run_analysis(req)


@pytest.mark.parametrize("style", ["triad", "paths", "conformal", "integrity", "geometry"])
@pytest.mark.parametrize(
    "theme,expected_bg",
    [
        ("folio", "#f5f1e8"),
        ("folio_dusk", "#151412"),
    ],
)
def test_folio_svg_themes_render_cleanly(debate_analysis, style, theme, expected_bg):
    svg_xml = render_lens_svg(debate_analysis.bundle, style, width=1200, height=760, theme=theme)
    assert svg_xml.lstrip().startswith("<svg")
    assert svg_xml.rstrip().endswith("</svg>")
    assert "NaN" not in svg_xml
    assert "undefined" not in svg_xml
    assert expected_bg in svg_xml.lower()
    root = ET.fromstring(svg_xml)
    assert root.tag.endswith("svg")


def test_export_folio_html_tokens_accessibility_and_domain_purity(debate_analysis, tmp_path):
    assert has_ui_assets() is True
    out_path = tmp_path / "debate_folio.html"
    written = export_folio_html(debate_analysis, str(out_path), title="1992 Debate Folio")
    html_text = Path(written).read_text(encoding="utf-8")

    assert len(html_text.encode("utf-8")) < 3_000_000
    assert 'window.__KLENS_DEFAULT_SURFACE__ = "folio"' in html_text
    assert "KLensFolio" in html_text
    assert "cdn.jsdelivr.net" not in html_text
    assert "unpkg.com" not in html_text

    # Archival Cotton & Dusk Folio + Four-Ink tokens
    for token in (
        "#f5f1e8",
        "#fbf8f2",
        "#ece6d8",
        "#151412",
        "#1c1a17",
        "#23201c",
        "#2f4562",
        "#88a8cf",
        "#973b1f",
        "#eb8567",
        "#2e6d56",
        "#73ba9f",
        "#80540d",
        "#e3af54",
        "'Newsreader'",
        "'JetBrains Mono'",
        "tabular-nums",
        "prefers-reduced-motion: no-preference",
        "forced-colors: active",
    ):
        assert token in html_text

    # Domain purity: ensure zero LatentTap-specific ML terminology leaked into Folio assets
    folio_js = (REPO_ROOT / "src/klens/ui_assets/components/folio_surface.js").read_text(encoding="utf-8")
    folio_css = (REPO_ROOT / "src/klens/ui_assets/folio.css").read_text(encoding="utf-8")
    for term in LATENTTAP_ML_JARGON:
        assert term not in folio_js
        assert term not in folio_css


def test_standalone_folio_mock_and_spec_domain_purity():
    spec_path = REPO_ROOT / "docs/design-system/FOLIO_SPEC.md"
    mock_path = REPO_ROOT / "docs/design-system/folio-mock.html"
    assert spec_path.is_file()
    assert mock_path.is_file()

    spec_text = spec_path.read_text(encoding="utf-8")
    mock_text = mock_path.read_text(encoding="utf-8")

    assert "Archival Cotton" in spec_text
    assert "<!DOCTYPE html>" in mock_text
    assert 'meta name="color-scheme" content="light dark"' in mock_text
    assert "cdn.jsdelivr.net" not in mock_text
    assert "unpkg.com" not in mock_text

    for term in LATENTTAP_ML_JARGON:
        assert term not in spec_text
        assert term not in mock_text


def test_api_folio_route_and_atlas_button(tmp_path):
    srv = start_server(
        host="127.0.0.1",
        port=0,
        corpus_dir="samples",
        background=True,
        cache_dir=tmp_path / "cache",
    )
    try:
        with _NO_PROXY_OPENER.open(f"{srv.base_url}/", timeout=15) as resp:
            atlas_html = resp.read().decode("utf-8")
        assert "Open Folio" in atlas_html
        assert 'data-open-surface="folio"' in atlas_html

        req = urllib.request.Request(
            f"{srv.base_url}/api/v1/analyses",
            data=json.dumps({"transcript_path": "samples/debate_bush_clinton_perot_1992.json"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with _NO_PROXY_OPENER.open(req, timeout=30) as resp:
            created = json.loads(resp.read().decode("utf-8"))
        assert created["folio_url"].endswith("/folio")

        with _NO_PROXY_OPENER.open(f"{srv.base_url}{created['folio_url']}", timeout=15) as resp:
            assert resp.status == 200
            folio_html = resp.read().decode("utf-8")
        assert 'window.__KLENS_DEFAULT_SURFACE__ = "folio"' in folio_html
        assert "01 · Broadsheet" in folio_html
    finally:
        srv.close()


def test_cli_plot_html_folio_surface_flag(tmp_path):
    sample = SAMPLES_DIR / "debate_bush_clinton_perot_1992.json"
    out_html = tmp_path / "cli_folio.html"
    rc = cli_main(
        [
            "plot",
            str(sample),
            "--encoder",
            "tfidf",
            "--style",
            "dynamics",
            "--html",
            str(out_html),
            "--surface",
            "folio",
        ]
    )
    assert rc == 0
    html_text = out_html.read_text(encoding="utf-8")
    assert 'window.__KLENS_DEFAULT_SURFACE__ = "folio"' in html_text
    assert "KLensFolio" in html_text
