from __future__ import annotations

import html
import json
import os
from pathlib import Path
import re
from typing import TYPE_CHECKING, Dict, Optional, Tuple, Union

from klens.bundle import BUNDLE_SCHEMA_VERSION, _sanitize_json, build_klens_bundle

if TYPE_CHECKING:
    from klens.engine import AnalysisResult
    from klens.stream import LiveTranscriptStreamProcessor

UI_ASSETS_DIR = Path(__file__).resolve().parent / "ui_assets"

CSS_FILES: Tuple[str, ...] = ("styles.css", "folio.css", "journey.css")

SCRIPT_FILES: Tuple[str, ...] = (
    "vendor/three.min.js",
    "core/svg_dom.js",
    "core/glyphs.js",
    "core/panel_engine.js",
    "core/doi.js",
    "core/state.js",
    "lenses/dynamics_iso.js",
    "lenses/footprints.js",
    "lenses/triad.js",
    "lenses/paths.js",
    "lenses/flow.js",
    "lenses/conformal.js",
    "lenses/rigor.js",
    "lenses/integrity.js",
    "lenses/spectrum.js",
    "lenses/basins.js",
    "lenses/geometry.js",
    "lenses/leverage.js",
    "lenses/channels.js",
    "lenses/narrative.js",
    "lenses/shortcut.js",
    "lenses/fields.js",
    "lenses/envelopes.js",
    "lenses/ribbons.js",
    "lenses/evolution.js",
    "lenses/telemetry.js",
    "lenses/diagnostic.js",
    "lenses/applicability.js",
    "lenses/placebos.js",
    "lenses/congruence.js",
    "lenses/encoder.js",
    "lenses/provenance.js",
    "lenses/replication_evidence.js",
    "components/stage3d.js",
    "components/timeline.js",
    "components/marginalia.js",
    "components/lens_strip.js",
    "components/folio_surface.js",
    "components/journey_surface.js",
    "app.js",
)

_CLOSING_SCRIPT_RE = re.compile(r"</(script)", re.IGNORECASE)
_CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)


def _compact_css(text: str) -> str:
    stripped = _CSS_COMMENT_RE.sub("", text)
    lines = [line.strip() for line in stripped.splitlines()]
    return "\n".join(line for line in lines if line)


def _compact_js(text: str, rel_path: str) -> str:
    if rel_path.startswith("vendor/"):
        return text
    out = []
    for raw in text.splitlines():
        s = raw.lstrip(" \t")
        if not s or s.startswith("//"):
            continue
        out.append(s)
    return "\n".join(out)


def _escape_inline_script(text: str) -> str:
    escaped = _CLOSING_SCRIPT_RE.sub(r"<\\/\1", text)
    return escaped.replace("<!--", r"<\!--")


def _escape_inline_json(obj: object) -> str:
    raw = json.dumps(_sanitize_json(obj), separators=(",", ":"), allow_nan=False, ensure_ascii=False)
    return (
        _escape_inline_script(raw)
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def has_ui_assets() -> bool:
    return all((UI_ASSETS_DIR / rel).is_file() for rel in (*CSS_FILES, *SCRIPT_FILES))


def _read_asset(rel_path: str) -> str:
    asset_path = UI_ASSETS_DIR / rel_path
    if not asset_path.is_file():
        raise FileNotFoundError(f"Required KLens UI asset not found: {asset_path}")
    return asset_path.read_text(encoding="utf-8")


def _resolve_bundle(
    source: Union[Dict[str, object], "AnalysisResult", "LiveTranscriptStreamProcessor"],
    title: Optional[str] = None,
) -> Dict[str, object]:
    if isinstance(source, dict):
        if source.get("schema_version") == BUNDLE_SCHEMA_VERSION:
            return source
        raise ValueError(
            f"Expected dict with schema_version={BUNDLE_SCHEMA_VERSION!r}, got {source.get('schema_version')!r}"
        )

    if hasattr(source, "bundle") and hasattr(source, "processor"):
        existing = getattr(source, "bundle")
        if isinstance(existing, dict) and existing.get("schema_version") == BUNDLE_SCHEMA_VERSION:
            return existing
        req = getattr(source, "request", None)
        return build_klens_bundle(
            source.processor,
            title=title or (req.title if req is not None else None),
            domain=req.domain if req is not None else "dialogue",
            cli_command=req.to_cli_command() if req is not None else "",
            analysis_id=getattr(source, "analysis_id", None),
            source_id=getattr(source, "source_id", None),
            all_turns=getattr(source, "all_turns", None),
        )

    if hasattr(source, "latest_Z") or hasattr(source, "transcript_buffer"):
        return build_klens_bundle(source, title=title)

    raise TypeError(f"Unsupported source type for export_furnas_html: {type(source).__name__}")


def assemble_furnas_html(
    bundle: Dict[str, object],
    *,
    title: Optional[str] = None,
    default_lens: str = "dynamics",
    default_surface: str = "journey",
    journey_options: Optional[Dict[str, object]] = None,
) -> str:
    meta = bundle.get("meta") if isinstance(bundle.get("meta"), dict) else {}
    resolved_title = str(title or meta.get("title") or "KLens Deliberation Explorer")
    safe_title = html.escape(resolved_title, quote=True)

    css_blocks = [_compact_css(_read_asset(rel)).replace("</style>", "<\\/style>") for rel in CSS_FILES]
    style_tag = "<style>\n" + "\n".join(css_blocks) + "\n</style>"

    bundle_json = _escape_inline_json(bundle)
    default_lens_json = _escape_inline_json(str(default_lens or "dynamics"))
    surface_raw = str(default_surface or "").strip().lower()
    resolved_surface = surface_raw if surface_raw in {"journey", "folio", "observatory"} else "journey"
    default_surface_json = _escape_inline_json(resolved_surface)
    journey_opts_json = _escape_inline_json(journey_options or {})
    data_script = (
        "<script>\n"
        f"window.__KLENS_BUNDLE__ = {bundle_json};\n"
        f"window.__KLENS_DEFAULT_LENS__ = {default_lens_json};\n"
        f"window.__KLENS_DEFAULT_SURFACE__ = {default_surface_json};\n"
        f"window.__KLENS_JOURNEY_OPTS__ = {journey_opts_json};\n"
        "</script>"
    )

    script_tags = [
        f"<script>\n{_escape_inline_script(_compact_js(_read_asset(rel), rel))}\n</script>"
        for rel in SCRIPT_FILES
    ]
    scripts_html = "\n".join(script_tags)

    favicon = (
        "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
        "%3Crect width='32' height='32' rx='8' fill='%230284c7'/%3E"
        "%3Ctext x='16' y='22' text-anchor='middle' font-family='sans-serif' "
        "font-weight='800' font-size='18' fill='white'%3EK%3C/text%3E%3C/svg%3E"
    )

    return (
        "<!doctype html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="utf-8" />\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        '<meta name="color-scheme" content="dark light" />\n'
        f'<link rel="icon" href="{favicon}" />\n'
        f"<title>{safe_title}</title>\n"
        f"{style_tag}\n"
        "</head>\n"
        "<body>\n"
        '<div id="klens-app"></div>\n'
        f"{data_script}\n"
        f"{scripts_html}\n"
        "</body>\n"
        "</html>\n"
    )


def assemble_folio_html(
    bundle: Dict[str, object],
    *,
    title: Optional[str] = None,
    default_lens: str = "dynamics",
    journey_options: Optional[Dict[str, object]] = None,
) -> str:
    return assemble_furnas_html(
        bundle,
        title=title,
        default_lens=default_lens,
        default_surface="folio",
        journey_options=journey_options,
    )


def assemble_journey_html(
    bundle: Dict[str, object],
    *,
    title: Optional[str] = None,
    default_lens: str = "dynamics",
    journey_options: Optional[Dict[str, object]] = None,
) -> str:
    return assemble_furnas_html(
        bundle,
        title=title,
        default_lens=default_lens,
        default_surface="journey",
        journey_options=journey_options,
    )


def export_furnas_html(
    source: Union[Dict[str, object], "AnalysisResult", "LiveTranscriptStreamProcessor"],
    output_path: str,
    *,
    title: Optional[str] = None,
    default_lens: str = "dynamics",
    default_surface: str = "journey",
    journey_options: Optional[Dict[str, object]] = None,
) -> str:
    bundle = _resolve_bundle(source, title=title)
    html_doc = assemble_furnas_html(
        bundle,
        title=title,
        default_lens=default_lens,
        default_surface=default_surface,
        journey_options=journey_options,
    )
    abs_path = os.path.abspath(output_path)
    parent = os.path.dirname(abs_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(abs_path, "w", encoding="utf-8") as fh:
        fh.write(html_doc)
    return abs_path


def export_folio_html(
    source: Union[Dict[str, object], "AnalysisResult", "LiveTranscriptStreamProcessor"],
    output_path: str,
    *,
    title: Optional[str] = None,
    default_lens: str = "dynamics",
    journey_options: Optional[Dict[str, object]] = None,
) -> str:
    return export_furnas_html(
        source,
        output_path,
        title=title,
        default_lens=default_lens,
        default_surface="folio",
        journey_options=journey_options,
    )


def export_journey_html(
    source: Union[Dict[str, object], "AnalysisResult", "LiveTranscriptStreamProcessor"],
    output_path: str,
    *,
    title: Optional[str] = None,
    default_lens: str = "dynamics",
    journey_options: Optional[Dict[str, object]] = None,
) -> str:
    return export_furnas_html(
        source,
        output_path,
        title=title,
        default_lens=default_lens,
        default_surface="journey",
        journey_options=journey_options,
    )
