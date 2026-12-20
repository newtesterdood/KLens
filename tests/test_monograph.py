from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess

import pytest

from klens.cli import main as cli_main
from klens.engine import AnalysisRequest, run_analysis
from klens.monograph import (
    STORY_SCHEMA_VERSION,
    StoryDocument,
    build_paper_story,
    build_story_from_bundle,
    compile_monograph_html,
    compile_monograph_screenshots,
    compile_monograph_video,
    list_paper_story_ids,
)
from klens.references import PRIMARY_PAPERS, run_paper_replication
from klens.render_svg import BEDROCK_STYLES, HeadlessSvgRenderer, has_js_runtime

SCOTUS_PATH = "samples/scotus_trump_v_us_2024.json"
BUSH_PATH = "samples/debate_bush_clinton_perot_1992.json"


@pytest.fixture(scope="module")
def scotus_bundle():
    res = run_analysis(
        AnalysisRequest(
            transcript_path=SCOTUS_PATH,
            title="SCOTUS Trump v. United States (2024)",
            domain="legal",
        )
    )
    return res.bundle


@pytest.fixture(scope="module")
def bush_bundle():
    res = run_analysis(
        AnalysisRequest(
            transcript_path=BUSH_PATH,
            title="1992 Presidential Debate (Bush / Clinton / Perot)",
            domain="political",
        )
    )
    return res.bundle


def test_all_14_paper_stories_validate_and_bind_data(scotus_bundle):
    story_ids = list_paper_story_ids()
    paper_ids = [p.id for p in PRIMARY_PAPERS]
    assert len(story_ids) == 14
    assert set(story_ids) == set(paper_ids)

    for pid in story_ids:
        story = build_paper_story(pid, scotus_bundle)
        story.validate()
        assert story.schema_version == STORY_SCHEMA_VERSION
        assert pid in story.paper_ids
        assert 4 <= len(story.beats) <= 6
        rt = StoryDocument.from_dict(story.to_dict())
        rt.validate()
        assert len(rt.beats) == len(story.beats)
        for beat in story.beats:
            assert beat.prose.strip()
            assert beat.insight_takeaway.strip()


def test_generic_story_from_new_transcript_bundle(bush_bundle):
    story = build_story_from_bundle(bush_bundle, title="Custom 1992 Debate Monograph")
    story.validate()
    assert story.title == "Custom 1992 Debate Monograph"
    assert len(story.beats) == 5
    assert story.supports_streaming is True


@pytest.mark.skipif(not has_js_runtime(), reason="No JS runtime on PATH")
@pytest.mark.parametrize("style", BEDROCK_STYLES)
def test_c1_to_c5_bedrock_plates_render_cleanly(scotus_bundle, style):
    renderer = HeadlessSvgRenderer()
    try:
        svg = renderer.render_svg(scotus_bundle, style, theme="paper", density="dossier")
        assert svg.startswith("<svg")
        assert "NaN" not in svg
        assert "undefined" not in svg
    finally:
        renderer.close()


@pytest.mark.skipif(not has_js_runtime(), reason="No JS runtime on PATH")
def test_compile_monograph_html_screenshots_and_video(tmp_path, scotus_bundle):
    receipt = run_paper_replication("2610.28285", mode="fast")
    story = build_paper_story("2610.28285", scotus_bundle, receipt=receipt)

    html_path = tmp_path / "monograph_2610_28285.html"
    html_str = compile_monograph_html(story, scotus_bundle, receipt=receipt, output_path=str(html_path))
    assert html_path.is_file()
    assert html_str.startswith("<!DOCTYPE html>")
    assert "<svg" in html_str
    assert "klens.story.v1" in html_str
    assert receipt["dataset_sha256"][:12] in html_str

    shots_dir = tmp_path / "shots"
    manifest = compile_monograph_screenshots(story, scotus_bundle, str(shots_dir), png_scale=1.0)
    assert len(manifest["figures"]) == len(story.beats)
    for fig in manifest["figures"]:
        assert Path(fig["svg_path"]).is_file()
        assert Path(fig["png_path"]).is_file()
        assert Path(fig["png_path"]).stat().st_size > 4000

    if shutil.which("ffmpeg"):
        video_path = tmp_path / "monograph_2610_28285.mp4"
        slides_dir = tmp_path / "slides"
        vmeta = compile_monograph_video(
            story,
            scotus_bundle,
            str(video_path),
            receipt=receipt,
            width=1280,
            height=720,
            fps=12,
            title_sec=1.5,
            receipt_sec=1.5,
            slides_out_dir=str(slides_dir),
        )
        assert video_path.is_file()
        assert vmeta["size_bytes"] > 10000
        assert vmeta["slide_count"] == len(story.beats) + 2
        if shutil.which("ffprobe"):
            probe = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=codec_name,width,height",
                    "-of",
                    "json",
                    str(video_path),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            info = json.loads(probe.stdout)
            stream = info["streams"][0]
            assert stream["codec_name"] == "h264"
            assert int(stream["width"]) == 1280
            assert int(stream["height"]) == 720


def test_cli_references_replicate_and_monograph(tmp_path, capsys):
    assert cli_main(["references", "--format", "bibtex"]) == 0
    bib = capsys.readouterr().out
    assert "2610.28285" in bib
    assert "Bayesian Echo Chamber" in bib

    rep_dir = tmp_path / "rep"
    assert cli_main(["replicate", "2610.28285", "--mode", "fast", "--out-dir", str(rep_dir)]) == 0
    assert (rep_dir / "2610.28285.replication.json").is_file()

    if has_js_runtime():
        html_out = tmp_path / "custom_mono.html"
        assert cli_main(["monograph", "--input", BUSH_PATH, "--html", str(html_out)]) == 0
        assert html_out.is_file()
        assert html_out.stat().st_size > 20000
