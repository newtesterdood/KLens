from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import pytest

from klens.api import start_server
from klens.cli import main as cli_main
from klens.engine import AnalysisRequest, run_analysis
from klens.ui_bundle import assemble_journey_html, export_journey_html, has_ui_assets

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


def test_export_journey_html_budget_tokens_and_domain_purity(debate_analysis, tmp_path):
    assert has_ui_assets() is True
    out_path = tmp_path / "debate_journey.html"
    written = export_journey_html(debate_analysis, str(out_path), title="1992 Debate Journey")
    html_text = Path(written).read_text(encoding="utf-8")

    assert len(html_text.encode("utf-8")) < 3_000_000
    assert 'window.__KLENS_DEFAULT_SURFACE__ = "journey"' in html_text
    assert "KLensJourney" in html_text
    assert "klens-journey-root" in html_text
    assert "three.js 0.180.0" in html_text
    assert "cdn.jsdelivr.net" not in html_text
    assert "unpkg.com" not in html_text

    # Archival Cotton, Dusk Folio, Four Mineral Inks, and accessibility/motion contracts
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
        "uPullDir",
        "uVelDir",
        "uReducedMotion",
    ):
        assert token in html_text

    journey_js = (REPO_ROOT / "src/klens/ui_assets/components/journey_surface.js").read_text(encoding="utf-8")
    journey_css = (REPO_ROOT / "src/klens/ui_assets/journey.css").read_text(encoding="utf-8")
    for term in LATENTTAP_ML_JARGON:
        assert term not in journey_js
        assert term not in journey_css


def test_journey_three_way_peer_switcher_and_spec_purity(debate_analysis):
    html_text = assemble_journey_html(debate_analysis.bundle, title="3-Way Peer Check")
    for marker in (
        'data-peer-surface="folio"',
        'data-peer-surface="journey"',
        'data-peer-surface="observatory"',
        "klens-btn-journey",
        "folio-switch-journey",
        "setJourneyTheme",
        "setJourneyPotential",
        "getJourneyState",
        "journey-scale-btn",
        "journey-scale-panel",
        "journey-depth-slider",
        "journey-contrast-inline",
        "journey-contrast-slider",
        "journey-pull-slider",
        "journey-flow-legend",
        "journey-alpha-slider",
        "journey-detector-btn",
        "journey-detector-panel",
        'data-jdet-preset="strict"',
        'data-jdet-preset="balanced"',
        'data-jdet-preset="sensitive"',
        "journey-det-alpha-slider",
        "journey-det-prior",
        "journey-subset-card",
        "data-subset-speaker",
        'data-jscale="log"',
        'data-jscale="linear"',
        'data-jscale="absolute"',
    ):
        assert marker in html_text

    spec_path = REPO_ROOT / "docs/design-system/JOURNEY_SPEC.md"
    assert spec_path.is_file()
    spec_text = spec_path.read_text(encoding="utf-8")
    assert "KLens Journey" in spec_text
    assert "Archival Cotton" in spec_text
    assert "prefers-reduced-motion" in spec_text
    for term in LATENTTAP_ML_JARGON:
        assert term not in spec_text


def test_api_journey_route_and_atlas_button(tmp_path):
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
        assert "Open 3D Journey" in atlas_html
        assert 'data-open-surface="journey"' in atlas_html
        assert 'id="btn-upload-journey"' in atlas_html

        req = urllib.request.Request(
            f"{srv.base_url}/api/v1/analyses",
            data=json.dumps({"transcript_path": "samples/debate_bush_clinton_perot_1992.json"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with _NO_PROXY_OPENER.open(req, timeout=30) as resp:
            created = json.loads(resp.read().decode("utf-8"))
        assert created["journey_url"].endswith("/journey")

        with _NO_PROXY_OPENER.open(f"{srv.base_url}{created['journey_url']}", timeout=15) as resp:
            assert resp.status == 200
            journey_html = resp.read().decode("utf-8")
        assert 'window.__KLENS_DEFAULT_SURFACE__ = "journey"' in journey_html
        assert "KLensJourney" in journey_html
    finally:
        srv.close()


def test_cli_plot_html_journey_surface_flag(tmp_path):
    sample = SAMPLES_DIR / "debate_bush_clinton_perot_1992.json"
    out_html = tmp_path / "cli_journey.html"
    rc = cli_main(
        [
            "plot",
            str(sample),
            "--encoder",
            "tfidf",
            "--html",
            str(out_html),
            "--potential-mode",
            "linear",
            "--potential-depth",
            "1.35",
            "--potential-alpha",
            "6.0",
            "--ui-theme",
            "dusk",
        ]
    )
    assert rc == 0
    html_text = out_html.read_text(encoding="utf-8")
    assert 'window.__KLENS_DEFAULT_SURFACE__ = "journey"' in html_text
    assert '"potentialMode":"linear"' in html_text
    assert '"depthScale":1.35' in html_text
    assert '"theme":"dusk"' in html_text
    assert "KLensJourney" in html_text
    assert len(html_text.encode("utf-8")) < 3_000_000
