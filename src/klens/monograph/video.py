from __future__ import annotations

import base64
import html
import json
import math
import shutil
import subprocess
import tempfile
import textwrap
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from klens.monograph.compiler import (
    build_receipt_summary,
    render_story_beat_svgs,
)
from klens.monograph.schema import STORY_SCHEMA_VERSION, StoryBeat, StoryDocument
from klens.render_svg import HeadlessSvgRenderer, rasterize_svg

_PAPER = "#FBF9F5"
_STRATA = "#FFFFFF"
_STRATA_WARM = "#F3EFE7"
_INK_STRONG = "#1A1916"
_INK = "#2B2925"
_INK_MUTED = "#5C584F"
_INK_FAINT = "#8A8478"
_RULE = "#DDD7CB"
_RULE_HEAVY = "#2B2925"
_INDIGO = "#2C5282"
_VIRIDIAN = "#2E6F5E"
_TERRACOTTA = "#B84233"
_OCHRE = "#A67C2E"
_AUBERGINE = "#6B3F6E"

_FONT_SERIF = "Noto Serif, Georgia, serif"
_FONT_SANS = "Adwaita Sans, Inter, sans-serif"
_FONT_MONO = "JetBrainsMono NF, monospace"


def _esc(text: Any) -> str:
    return html.escape(str(text or ""), quote=True)


def _wrap(text: str, width: int, max_lines: int) -> List[str]:
    clean = " ".join(str(text or "").split())
    if not clean:
        return []
    lines = textwrap.wrap(clean, width=width, break_long_words=False, break_on_hyphens=False)
    if len(lines) > max_lines:
        trimmed = lines[:max_lines]
        last = trimmed[-1]
        trimmed[-1] = (last[: max(1, width - 3)].rstrip(" ,.;:") + "...") if len(last) >= width - 2 else (last + "...")
        return trimmed
    return lines


def _tspan_lines(
    lines: Sequence[str],
    *,
    x: float,
    y: float,
    line_height: float,
    font_family: str,
    font_size: float,
    fill: str,
    font_weight: int = 400,
    font_style: str = "normal",
    letter_spacing: str = "",
) -> str:
    if not lines:
        return ""
    attrs = [
        f'x="{x:.1f}"',
        f'y="{y:.1f}"',
        f'fill="{fill}"',
        f'font-family="{font_family}"',
        f'font-size="{font_size:.1f}"',
        f'font-weight="{font_weight}"',
    ]
    if font_style != "normal":
        attrs.append(f'font-style="{font_style}"')
    if letter_spacing:
        attrs.append(f'letter-spacing="{letter_spacing}"')
    spans = []
    for idx, line in enumerate(lines):
        dy = "0" if idx == 0 else f"{line_height:.1f}"
        spans.append(f'<tspan x="{x:.1f}" dy="{dy}">{_esc(line)}</tspan>')
    return f'<text {" ".join(attrs)}>{"".join(spans)}</text>'


def _build_title_slide_svg(
    story: StoryDocument,
    rcpt: Dict[str, Any],
    width: int,
    height: int,
) -> str:
    m = 72
    inner_w = width - 2 * m
    paper_tags = "  ·  ".join(story.paper_ids) if story.paper_ids else "CUSTOM TRANSCRIPT"
    title_lines = _wrap(story.title, 34, 3)
    sub_lines = _wrap(story.subtitle, 64, 2)
    abs_lines = _wrap(story.abstract, 78, 5)
    caveat_lines = _wrap(story.epistemic_caveat, 84, 3)

    title_y = 248
    sub_y = title_y + len(title_lines) * 66 + 18
    abs_y = sub_y + max(1, len(sub_lines)) * 34 + 44
    caveat_y = height - 244

    kpis = [
        ("PAPER CANON", paper_tags[:28], _INDIGO),
        ("BEATS", f"{len(story.beats)} plates", _VIRIDIAN),
        ("DATASET", Path(story.default_dataset or "active_source").name[:28], _OCHRE),
        ("RECEIPT SHA-256", str(rcpt.get("sha256") or "session")[:14], _AUBERGINE),
    ]
    kpi_html = []
    kpi_w = (inner_w - 3 * 24) / 4.0
    kpi_y = abs_y + max(1, len(abs_lines)) * 30 + 46
    for idx, (lbl, val, accent) in enumerate(kpis):
        kx = m + idx * (kpi_w + 24)
        kpi_html.append(
            f'<line x1="{kx:.1f}" y1="{kpi_y:.1f}" x2="{kx + kpi_w:.1f}" y2="{kpi_y:.1f}" stroke="{accent}" stroke-width="2.5"/>'
            f'<text x="{kx:.1f}" y="{kpi_y + 24:.1f}" fill="{_INK_MUTED}" font-family="{_FONT_MONO}" font-size="13" font-weight="700" letter-spacing="0.09em">{_esc(lbl)}</text>'
            f'<text x="{kx:.1f}" y="{kpi_y + 54:.1f}" fill="{_INK_STRONG}" font-family="{_FONT_MONO}" font-size="21" font-weight="700">{_esc(val)}</text>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f'<rect width="{width}" height="{height}" fill="{_PAPER}"/>'
        f'<line x1="{m}" y1="54" x2="{width - m}" y2="54" stroke="{_RULE_HEAVY}" stroke-width="2"/>'
        f'<text x="{m}" y="86" fill="{_INK_MUTED}" font-family="{_FONT_MONO}" font-size="15" font-weight="700" letter-spacing="0.12em">KLENS ARCHIVAL OBSERVATORY  ·  SURFACE B MONOGRAPH WALKTHROUGH</text>'
        f'<text x="{width - m}" y="86" text-anchor="end" fill="{_INDIGO}" font-family="{_FONT_MONO}" font-size="15" font-weight="700">{_esc(story.kicker.upper())}</text>'
        f'<line x1="{m}" y1="104" x2="{width - m}" y2="104" stroke="{_RULE}" stroke-width="1"/>'
        + _tspan_lines(title_lines, x=m, y=title_y, line_height=66, font_family=_FONT_SERIF, font_size=54, fill=_INK_STRONG, font_weight=700)
        + _tspan_lines(sub_lines, x=m, y=sub_y, line_height=34, font_family=_FONT_SERIF, font_size=24, fill=_INK_MUTED, font_style="italic")
        + _tspan_lines(abs_lines, x=m, y=abs_y, line_height=30, font_family=_FONT_SANS, font_size=20, fill=_INK)
        + "".join(kpi_html)
        + f'<rect x="{m}" y="{caveat_y}" width="{inner_w}" height="114" fill="{_STRATA_WARM}" stroke="{_RULE}" stroke-width="1"/>'
        + f'<line x1="{m}" y1="{caveat_y}" x2="{m}" y2="{caveat_y + 114}" stroke="{_OCHRE}" stroke-width="4"/>'
        + f'<text x="{m + 24}" y="{caveat_y + 28}" fill="{_OCHRE}" font-family="{_FONT_MONO}" font-size="13" font-weight="700" letter-spacing="0.1em">EPISTEMIC BOUNDARY &amp; SCIENTIFIC GUARD</text>'
        + _tspan_lines(caveat_lines, x=m + 24, y=caveat_y + 56, line_height=24, font_family=_FONT_SERIF, font_size=17, fill=_INK, font_style="italic")
        + f'<line x1="{m}" y1="{height - 76}" x2="{width - m}" y2="{height - 76}" stroke="{_RULE}" stroke-width="1"/>'
        + f'<text x="{m}" y="{height - 46}" fill="{_INK_FAINT}" font-family="{_FONT_MONO}" font-size="13">{_esc(STORY_SCHEMA_VERSION)}  ·  DETERMINISTIC ARCHIVAL EDITION</text>'
        + f'<text x="{width - m}" y="{height - 46}" text-anchor="end" fill="{_INK_FAINT}" font-family="{_FONT_MONO}" font-size="13">TITLE CARD  ·  0 / {len(story.beats)}</text>'
        + "</svg>"
    )


def _build_beat_slide_svg(
    story: StoryDocument,
    beat: StoryBeat,
    plate_b64: str,
    beat_idx: int,
    total_beats: int,
    width: int,
    height: int,
) -> str:
    m = 48
    left_w = 572
    gap = 36
    right_x = m + left_w + gap
    right_w = width - right_x - m
    top_y = 84
    bottom_bar_y = height - 62
    stage_h = bottom_bar_y - top_y - 20

    plate_tag = f"{beat.style.upper()} · {beat.panel_id.upper()}" if beat.panel_id else beat.style.upper()
    head_lines = _wrap(beat.heading, 28, 3)
    prose_lines = _wrap(beat.prose, 48, 12)
    take_lines = _wrap(beat.insight_takeaway, 46, 4)

    cur_y = top_y + 24
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="{_PAPER}"/>',
        f'<line x1="{m}" y1="34" x2="{width - m}" y2="34" stroke="{_RULE_HEAVY}" stroke-width="1.8"/>',
        f'<text x="{m}" y="60" fill="{_INK_MUTED}" font-family="{_FONT_MONO}" font-size="13" font-weight="700" letter-spacing="0.1em">{_esc(story.kicker.upper())}  ·  {_esc(story.title[:72])}</text>',
        f'<text x="{width - m}" y="60" text-anchor="end" fill="{_INDIGO}" font-family="{_FONT_MONO}" font-size="13" font-weight="700">BEAT {beat_idx + 1} / {total_beats}  ·  {_esc(plate_tag)}</text>',
        f'<line x1="{m}" y1="72" x2="{width - m}" y2="72" stroke="{_RULE}" stroke-width="1"/>',
        f'<text x="{m}" y="{cur_y}" fill="{_VIRIDIAN}" font-family="{_FONT_MONO}" font-size="13" font-weight="700" letter-spacing="0.1em">{_esc(beat.kicker.upper())}</text>',
    ]
    cur_y += 38
    parts.append(_tspan_lines(head_lines, x=m, y=cur_y, line_height=38, font_family=_FONT_SERIF, font_size=30, fill=_INK_STRONG, font_weight=700))
    cur_y += len(head_lines) * 38 + 20
    parts.append(f'<line x1="{m}" y1="{cur_y - 10}" x2="{m + 96}" y2="{cur_y - 10}" stroke="{_INDIGO}" stroke-width="2"/>')
    cur_y += 14
    parts.append(_tspan_lines(prose_lines, x=m, y=cur_y, line_height=28, font_family=_FONT_SERIF, font_size=18.5, fill=_INK))
    cur_y += len(prose_lines) * 28 + 22

    if beat.verbatim_quote and cur_y < bottom_bar_y - 210:
        q_lines = _wrap(f"“{beat.verbatim_quote['text']}”", 46, 4)
        q_h = 26 + len(q_lines) * 24 + 28
        parts.append(
            f'<rect x="{m}" y="{cur_y}" width="{left_w}" height="{q_h}" fill="{_STRATA}" stroke="{_RULE}" stroke-width="0.9"/>'
            f'<line x1="{m}" y1="{cur_y}" x2="{m}" y2="{cur_y + q_h}" stroke="{_TERRACOTTA}" stroke-width="3"/>'
        )
        parts.append(_tspan_lines(q_lines, x=m + 18, y=cur_y + 28, line_height=24, font_family=_FONT_SERIF, font_size=16, fill=_INK_STRONG, font_style="italic"))
        r_tag = f" · R{beat.verbatim_quote['round_id']}" if beat.verbatim_quote.get("round_id") is not None else ""
        parts.append(
            f'<text x="{m + left_w - 16}" y="{cur_y + q_h - 12}" text-anchor="end" fill="{_INK_MUTED}" font-family="{_FONT_MONO}" font-size="12">— {_esc(beat.verbatim_quote["speaker"])}{_esc(r_tag)}</text>'
        )
        cur_y += q_h + 18

    take_h = max(84, 34 + len(take_lines) * 23 + 18)
    take_y = max(cur_y, bottom_bar_y - take_h - 22)
    if take_y + take_h > bottom_bar_y - 12:
        take_y = bottom_bar_y - take_h - 12
    parts.append(
        f'<rect x="{m}" y="{take_y}" width="{left_w}" height="{take_h}" fill="{_STRATA_WARM}" stroke="{_RULE}" stroke-width="0.9"/>'
        f'<line x1="{m}" y1="{take_y}" x2="{m + left_w}" y2="{take_y}" stroke="{_INDIGO}" stroke-width="2.2"/>'
        f'<text x="{m + 16}" y="{take_y + 24}" fill="{_INDIGO}" font-family="{_FONT_MONO}" font-size="12" font-weight="700" letter-spacing="0.09em">KEY SCIENTIFIC INSIGHT</text>'
        + _tspan_lines(take_lines, x=m + 16, y=take_y + 48, line_height=23, font_family=_FONT_SANS, font_size=15.5, fill=_INK_STRONG, font_weight=600)
    )

    parts.append(
        f'<rect x="{right_x}" y="{top_y}" width="{right_w}" height="{stage_h}" fill="{_STRATA}" stroke="{_RULE}" stroke-width="1"/>'
        f'<image href="data:image/png;base64,{plate_b64}" x="{right_x + 10}" y="{top_y + 10}" width="{right_w - 20}" height="{stage_h - 20}" preserveAspectRatio="xMidYMid meet"/>'
    )

    progress = (beat_idx + 1) / max(1, total_beats)
    bar_w = width - 2 * m
    parts.append(
        f'<line x1="{m}" y1="{bottom_bar_y}" x2="{width - m}" y2="{bottom_bar_y}" stroke="{_RULE}" stroke-width="2"/>'
        f'<line x1="{m}" y1="{bottom_bar_y}" x2="{m + bar_w * progress:.1f}" y2="{bottom_bar_y}" stroke="{_INDIGO}" stroke-width="3"/>'
        f'<text x="{m}" y="{height - 26}" fill="{_INK_FAINT}" font-family="{_FONT_MONO}" font-size="12">KLENS ARCHIVAL OBSERVATORY  ·  {", ".join(story.paper_ids) or "CUSTOM"}</text>'
        f'<text x="{width - m}" y="{height - 26}" text-anchor="end" fill="{_INK_MUTED}" font-family="{_FONT_MONO}" font-size="12">PLATE {beat_idx + 1} OF {total_beats}  ·  {_esc(beat.style)} ({_esc(beat.theme)})</text>'
        "</svg>"
    )
    return "".join(parts)


def _build_receipt_slide_svg(
    story: StoryDocument,
    rcpt: Dict[str, Any],
    width: int,
    height: int,
) -> str:
    m = 72
    inner_w = width - 2 * m
    checks = list(rcpt.get("checks") or [])[:6]
    verdict = str(rcpt.get("verdict") or "Deterministic KLens replication monograph compiled from verified bundle telemetry.")
    verdict_lines = _wrap(verdict, 78, 3)
    cli_cmd = str(rcpt.get("cli_command") or "klens run <transcript> --bundle out.klens.json")

    rows_html = []
    ry = 368
    for chk in checks:
        passed = bool(chk.get("passed", True))
        badge_col = _VIRIDIAN if passed else _TERRACOTTA
        badge_txt = "PASS" if passed else "WARN"
        rows_html.append(
            f'<line x1="{m}" y1="{ry}" x2="{width - m}" y2="{ry}" stroke="{_RULE}" stroke-width="0.9"/>'
            f'<text x="{m}" y="{ry + 32}" fill="{badge_col}" font-family="{_FONT_MONO}" font-size="14" font-weight="700">{badge_txt}</text>'
            f'<text x="{m + 84}" y="{ry + 32}" fill="{_INK_STRONG}" font-family="{_FONT_SANS}" font-size="17" font-weight="600">{_esc(str(chk.get("name") or "")[:48])}</text>'
            f'<text x="{width - m}" y="{ry + 32}" text-anchor="end" fill="{_INK_MUTED}" font-family="{_FONT_MONO}" font-size="15">{_esc(str(chk.get("observed") or "")[:54])}</text>'
        )
        ry += 52

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">'
        f'<rect width="{width}" height="{height}" fill="{_PAPER}"/>'
        f'<line x1="{m}" y1="54" x2="{width - m}" y2="54" stroke="{_RULE_HEAVY}" stroke-width="2"/>'
        f'<text x="{m}" y="86" fill="{_INK_MUTED}" font-family="{_FONT_MONO}" font-size="15" font-weight="700" letter-spacing="0.12em">REPLICATION RECEIPT &amp; PROVENANCE COLOPHON</text>'
        f'<text x="{width - m}" y="86" text-anchor="end" fill="{_VIRIDIAN}" font-family="{_FONT_MONO}" font-size="15" font-weight="700">VERIFIED ARCHIVAL RECORD</text>'
        f'<text x="{m}" y="168" fill="{_INK_STRONG}" font-family="{_FONT_SERIF}" font-size="40" font-weight="700">{_esc(story.title[:72])}</text>'
        + _tspan_lines(verdict_lines, x=m, y=224, line_height=30, font_family=_FONT_SERIF, font_size=20, fill=_INK, font_style="italic")
        + f'<text x="{m}" y="346" fill="{_INDIGO}" font-family="{_FONT_MONO}" font-size="14" font-weight="700" letter-spacing="0.1em">INVARIANT &amp; REPLICATION CHECKS</text>'
        + "".join(rows_html)
        + f'<rect x="{m}" y="{height - 210}" width="{inner_w}" height="96" fill="{_STRATA_WARM}" stroke="{_RULE}" stroke-width="1"/>'
        + f'<text x="{m + 22}" y="{height - 178}" fill="{_INK_MUTED}" font-family="{_FONT_MONO}" font-size="13" font-weight="700" letter-spacing="0.09em">REPRODUCIBLE CLI COMMAND  ·  SHA-256: {_esc(str(rcpt.get("sha256") or "")[:24])}</text>'
        + f'<text x="{m + 22}" y="{height - 140}" fill="{_INK_STRONG}" font-family="{_FONT_MONO}" font-size="16">{_esc(cli_cmd[:110])}</text>'
        + f'<line x1="{m}" y1="{height - 76}" x2="{width - m}" y2="{height - 76}" stroke="{_RULE}" stroke-width="1"/>'
        + f'<text x="{m}" y="{height - 46}" fill="{_INK_FAINT}" font-family="{_FONT_MONO}" font-size="13">KLENS ARCHIVAL OBSERVATORY  ·  {_esc(STORY_SCHEMA_VERSION)}</text>'
        + f'<text x="{width - m}" y="{height - 46}" text-anchor="end" fill="{_INK_FAINT}" font-family="{_FONT_MONO}" font-size="13">END OF WALKTHROUGH</text>'
        + "</svg>"
    )


def compile_monograph_video(
    story: StoryDocument,
    bundle: Dict[str, Any],
    output_path: str,
    *,
    receipt: Optional[Dict[str, Any]] = None,
    width: int = 1920,
    height: int = 1080,
    fps: int = 24,
    transition_sec: float = 0.45,
    title_sec: float = 3.0,
    receipt_sec: float = 3.5,
    slides_out_dir: Optional[str] = None,
    renderer: Optional[HeadlessSvgRenderer] = None,
) -> Dict[str, Any]:
    story.validate()
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is required to compile Surface B monograph videos.")

    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rcpt_summary = build_receipt_summary(story, bundle, receipt)
    rendered_beats = render_story_beat_svgs(story, bundle, renderer=renderer)

    slide_specs: List[Tuple[str, float, str]] = []
    with tempfile.TemporaryDirectory(prefix="klens_monograph_vid_") as tmp:
        tmp_dir = Path(tmp)
        save_dir = Path(slides_out_dir) if slides_out_dir else None
        if save_dir is not None:
            save_dir.mkdir(parents=True, exist_ok=True)

        title_svg = _build_title_slide_svg(story, rcpt_summary, width, height)
        title_png = tmp_dir / "slide_00_title.png"
        rasterize_svg(title_svg, str(title_png), fmt="png", width=width, height=height)
        if save_dir is not None:
            shutil.copy2(title_png, save_dir / title_png.name)
        slide_specs.append((str(title_png), max(1.5, float(title_sec)), "title"))

        for idx, item in enumerate(rendered_beats):
            beat: StoryBeat = item["beat"]
            plate_png = tmp_dir / f"plate_{idx:02d}.png"
            pw = min(1440, int(item["width"]))
            ph = max(480, int(round(pw * (int(item["height"]) / max(1, int(item["width"]))))))
            rasterize_svg(item["svg"], str(plate_png), fmt="png", width=pw, height=ph)
            plate_b64 = base64.b64encode(plate_png.read_bytes()).decode("ascii")
            slide_svg = _build_beat_slide_svg(
                story,
                beat,
                plate_b64,
                idx,
                len(rendered_beats),
                width,
                height,
            )
            slide_png = tmp_dir / f"slide_{idx + 1:02d}_{beat.beat_id}.png"
            rasterize_svg(slide_svg, str(slide_png), fmt="png", width=width, height=height)
            if save_dir is not None:
                shutil.copy2(slide_png, save_dir / slide_png.name)
            slide_specs.append((str(slide_png), max(2.0, float(beat.duration_sec)), beat.beat_id))

        rcpt_svg = _build_receipt_slide_svg(story, rcpt_summary, width, height)
        rcpt_png = tmp_dir / f"slide_{len(rendered_beats) + 1:02d}_receipt.png"
        rasterize_svg(rcpt_svg, str(rcpt_png), fmt="png", width=width, height=height)
        if save_dir is not None:
            shutil.copy2(rcpt_png, save_dir / rcpt_png.name)
        slide_specs.append((str(rcpt_png), max(1.5, float(receipt_sec)), "receipt"))

        xfade = max(0.0, min(float(transition_sec), 1.0))
        cmd: List[str] = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
        for png_path, dur, _ in slide_specs:
            cmd.extend(["-loop", "1", "-t", f"{dur:.3f}", "-framerate", str(int(fps)), "-i", png_path])

        n_slides = len(slide_specs)
        if n_slides == 1 or xfade <= 0.01:
            filter_inputs = "".join(f"[{i}:v]format=yuv420p[v{i}];" for i in range(n_slides))
            concat_in = "".join(f"[v{i}]" for i in range(n_slides))
            filter_complex = f"{filter_inputs}{concat_in}concat=n={n_slides}:v=1:a=0[vout]"
            total_dur = sum(d for _, d, _ in slide_specs)
        else:
            filter_parts = [f"[{i}:v]fps={int(fps)},format=yuv420p,setsar=1[v{i}]" for i in range(n_slides)]
            offset = slide_specs[0][1] - xfade
            prev = "v0"
            for i in range(1, n_slides):
                nxt = f"xf{i}" if i < n_slides - 1 else "vout"
                safe_off = max(0.05, offset)
                filter_parts.append(
                    f"[{prev}][v{i}]xfade=transition=fade:duration={xfade:.3f}:offset={safe_off:.3f}[{nxt}]"
                )
                prev = nxt
                offset = safe_off + slide_specs[i][1] - xfade
            filter_complex = ";".join(filter_parts)
            total_dur = sum(d for _, d, _ in slide_specs) - xfade * (n_slides - 1)

        is_webm = out_path.suffix.lower() == ".webm"
        codec_args = (
            ["-c:v", "libvpx-vp9", "-b:v", "0", "-crf", "32"]
            if is_webm
            else ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-movflags", "+faststart"]
        )
        cmd.extend(
            [
                "-filter_complex",
                filter_complex,
                "-map",
                "[vout]",
                "-r",
                str(int(fps)),
                "-pix_fmt",
                "yuv420p",
                *codec_args,
                str(out_path),
            ]
        )
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg monograph video compilation failed: {proc.stderr.strip()}")

    return {
        "schema_version": STORY_SCHEMA_VERSION,
        "story_id": story.story_id,
        "output_path": str(out_path),
        "width": int(width),
        "height": int(height),
        "fps": int(fps),
        "duration_sec": round(float(total_dur), 2),
        "beat_count": len(rendered_beats),
        "slide_count": len(slide_specs),
        "size_bytes": int(out_path.stat().st_size),
    }
