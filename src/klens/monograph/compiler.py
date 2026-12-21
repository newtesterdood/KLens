from __future__ import annotations

import hashlib
import html
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from klens.monograph.benchmark_evidence import PAPER_BENCHMARK_EVIDENCE, get_benchmark_evidence
from klens.monograph.schema import STORY_SCHEMA_VERSION, StoryBeat, StoryDocument
from klens.render_svg import (
    HeadlessSvgRenderer,
    rasterize_svg,
    resolve_render_layout,
)
from klens.ui_bundle import _escape_inline_json, _escape_inline_script

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

PANEL_DEFAULT_SIZE: Tuple[int, int] = (1040, 740)
BROADSHEET_DEFAULT_WIDTH = 1200


def _read_asset(name: str) -> str:
    path = ASSETS_DIR / name
    if not path.is_file():
        raise FileNotFoundError(f"Monograph asset not found: {path}")
    return path.read_text(encoding="utf-8")


def _dict(obj: Any) -> Dict[str, Any]:
    return obj if isinstance(obj, dict) else {}


def _list(obj: Any) -> List[Any]:
    return obj if isinstance(obj, list) else []


def _num(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _fmt(val: Any, digits: int = 3, fallback: str = "n/a") -> str:
    f = _num(val)
    return f"{f:.{digits}f}" if f is not None else fallback


def resolve_focus_speaker_ids(
    bundle: Dict[str, Any],
    focus_speakers: Optional[Sequence[Any]],
) -> Optional[List[int]]:
    if not focus_speakers:
        return None
    name_to_id: Dict[str, int] = {}
    for spk in _list(bundle.get("speakers")):
        if not isinstance(spk, dict) or spk.get("id") is None:
            continue
        sid = int(spk["id"])
        for key in ("name", "short_name"):
            nm = str(spk.get(key) or "").strip().lower()
            if nm:
                name_to_id[nm] = sid
    out: List[int] = []
    for item in focus_speakers:
        if isinstance(item, int) and not isinstance(item, bool):
            if item not in out:
                out.append(item)
        else:
            raw = str(item).strip()
            if not raw:
                continue
            try:
                sid = int(raw)
            except ValueError:
                sid = name_to_id.get(raw.lower())
            if sid is not None and sid not in out:
                out.append(sid)
    return out or None


def resolve_beat_dimensions(
    beat: StoryBeat,
    *,
    width: Optional[int] = None,
    height: Optional[int] = None,
) -> Tuple[int, int]:
    if beat.panel_id:
        w = int(width) if width is not None else PANEL_DEFAULT_SIZE[0]
        h = int(height) if height is not None else PANEL_DEFAULT_SIZE[1]
        return w, h
    _, resolved_w, resolved_h = resolve_render_layout(
        beat.style,
        density=beat.density,
        width=int(width) if width is not None else BROADSHEET_DEFAULT_WIDTH,
        height=height,
    )
    return resolved_w, resolved_h


def _resolve_beat_bundle(
    story: StoryDocument,
    beat: StoryBeat,
    bundle: Dict[str, Any],
) -> Dict[str, Any]:
    if str(beat.style or "").strip().lower() != "replication_evidence":
        return bundle
    story_key = (
        "origin_master"
        if story.story_id == "origin_research_to_observatory"
        else (story.paper_ids[0] if story.paper_ids else "")
    )
    if not story_key or story_key not in PAPER_BENCHMARK_EVIDENCE:
        return bundle
    existing = bundle.get("replication_evidence")
    if isinstance(existing, dict) and existing:
        existing_id = str(existing.get("paper_id") or "").strip()
        if existing_id == story_key or (
            story_key == "origin_master"
            and existing_id in {"origin_master", "origin_research_to_observatory"}
        ):
            return bundle
    beat_bundle = dict(bundle)
    beat_bundle["replication_evidence"] = get_benchmark_evidence(story_key)
    return beat_bundle


def render_story_beat_svgs(
    story: StoryDocument,
    bundle: Dict[str, Any],
    *,
    renderer: Optional[HeadlessSvgRenderer] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
) -> List[Dict[str, Any]]:
    story.validate()
    owns_renderer = renderer is None
    active_renderer = renderer if renderer is not None else HeadlessSvgRenderer()
    rendered: List[Dict[str, Any]] = []
    try:
        for beat in story.beats:
            beat_bundle = _resolve_beat_bundle(story, beat, bundle)
            w, h = resolve_beat_dimensions(beat, width=width, height=height)
            focus_ids = resolve_focus_speaker_ids(beat_bundle, beat.focus_speakers)
            svg_xml = active_renderer.render_svg(
                beat_bundle,
                beat.style,
                panel=beat.panel_id,
                round_idx=beat.round_idx,
                focus=focus_ids,
                width=w,
                height=h,
                density=beat.density,
                theme=beat.theme,
            )
            rendered.append(
                {
                    "beat": beat,
                    "svg": svg_xml,
                    "width": w,
                    "height": h,
                }
            )
    finally:
        if owns_renderer:
            active_renderer.close()
    return rendered


def build_receipt_summary(
    story: StoryDocument,
    bundle: Dict[str, Any],
    receipt: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    meta = _dict(bundle.get("meta"))
    summary = _dict(meta.get("summary"))
    lenses = _dict(bundle.get("lenses"))
    conformal = _dict(lenses.get("conformal"))
    integrity = _dict(lenses.get("integrity"))
    synthesis = _dict(lenses.get("synthesis"))

    rcpt = _dict(receipt)
    raw_sha = str(rcpt.get("dataset_sha256") or rcpt.get("sha256") or rcpt.get("receipt_hash") or rcpt.get("hash") or "").strip()
    if not raw_sha:
        payload = json.dumps(
            {
                "story_id": story.story_id,
                "analysis_id": bundle.get("analysis_id"),
                "source_id": bundle.get("source_id"),
                "paper_ids": story.paper_ids,
            },
            sort_keys=True,
        ).encode("utf-8")
        raw_sha = hashlib.sha256(payload).hexdigest()

    checks = _list(rcpt.get("checks"))
    total_checks = rcpt.get("total_checks")
    pass_count = rcpt.get("pass_count")
    if checks and total_checks is None:
        total_checks = len(checks)
    if checks and pass_count is None:
        pass_count = sum(1 for c in checks if isinstance(c, dict) and c.get("passed"))

    status = str(rcpt.get("status") or rcpt.get("verdict") or ("verified" if rcpt else "diagnostic")).strip()
    cli_command = str(
        rcpt.get("cli_command")
        or meta.get("cli_command")
        or (f"klens run {story.default_dataset}" if story.default_dataset else "klens run <transcript.json>")
    ).strip()

    metrics_rows: List[Dict[str, str]] = [
        {"metric": "Schema", "value": STORY_SCHEMA_VERSION, "note": "Surface B Archival Monograph"},
        {"metric": "|λ₂| Subdominant", "value": _fmt(summary.get("final_lambda2"), 4), "note": str(summary.get("final_regime_label") or "regime")},
        {"metric": "Effective Channels K*", "value": _fmt(synthesis.get("effective_channels_k_star"), 3), "note": f"N = {summary.get('n_speakers', len(_list(bundle.get('speakers'))))} speakers"},
        {"metric": "Koopman T_cert", "value": str(summary.get("final_t_cert_koopman") or "unbounded"), "note": f"WF Fit Conf = {_fmt(summary.get('final_walk_forward_confidence'), 3)}"},
        {"metric": "Conformal Mode", "value": str(conformal.get("calibration_mode") or "rolling_empirical"), "note": f"q_90 = {_fmt(conformal.get('q_primary_exact'), 3)}"},
        {"metric": "Integrity Verdict", "value": str(integrity.get("integrity_verdict") or "Active Dissent Preserved"), "note": f"FCR = {_fmt(integrity.get('false_consensus_risk'), 3)}"},
    ]
    extra_metrics = _dict(rcpt.get("metrics"))
    for k, v in list(extra_metrics.items())[:8]:
        metrics_rows.append({"metric": str(k), "value": str(v), "note": "replication receipt"})

    return {
        "present": bool(rcpt),
        "status": status,
        "sha256": raw_sha,
        "pass_count": int(pass_count) if pass_count is not None else None,
        "total_checks": int(total_checks) if total_checks is not None else None,
        "checks": checks,
        "cli_command": cli_command,
        "metrics_rows": metrics_rows,
        "paper_ids": list(story.paper_ids),
        "dataset": story.default_dataset or str(meta.get("title") or "active bundle"),
    }


def _extract_stream_rounds(bundle: Dict[str, Any]) -> List[Dict[str, Any]]:
    id_to_name: Dict[int, str] = {}
    for spk in _list(bundle.get("speakers")):
        if isinstance(spk, dict) and spk.get("id") is not None:
            id_to_name[int(spk["id"])] = str(spk.get("name") or spk.get("short_name") or f"Speaker {spk['id']}")

    out: List[Dict[str, Any]] = []
    for idx, r_obj in enumerate(_list(bundle.get("rounds"))):
        if not isinstance(r_obj, dict):
            continue
        rid = int(r_obj.get("round_id") or (idx + 1))
        turns: List[Dict[str, Any]] = []
        for st in _list(r_obj.get("speaker_states")):
            if not isinstance(st, dict):
                continue
            q = str(st.get("quote") or "").strip()
            if not q:
                continue
            sid = int(st.get("speaker_id") or 0)
            turns.append(
                {
                    "speaker_id": sid,
                    "speaker": id_to_name.get(sid, f"Speaker {sid}"),
                    "round_id": rid,
                    "text": q,
                    "spoken": bool(st.get("spoken", True)),
                }
            )
        out.append(
            {
                "round_index": idx,
                "round_id": rid,
                "spread_D": _num(r_obj.get("spread_D")),
                "k_star": _num(r_obj.get("k_star")),
                "lambda_2": _num(r_obj.get("lambda_2")),
                "topological_state": str(r_obj.get("topological_state") or ""),
                "turns": turns,
            }
        )
    if out:
        return out
    return [{"round_index": 0, "round_id": 1, "turns": []}]


def _render_beat_card_html(beat: StoryBeat) -> str:
    esc = html.escape
    metrics_html = ""
    if beat.metrics:
        pills = "".join(
            f'<span class="metric-pill" data-tone="{esc(m.get("tone", "indigo"), quote=True)}">'
            f'<span class="metric-pill-label">{esc(m.get("label", ""))}</span>'
            f'<span>{esc(m.get("value", ""))}</span></span>'
            for m in beat.metrics
        )
        metrics_html = f'<div class="beat-metrics">{pills}</div>'

    quote_html = ""
    if beat.verbatim_quote:
        q_text = esc(str(beat.verbatim_quote.get("text") or ""))
        q_spk = esc(str(beat.verbatim_quote.get("speaker") or "Speaker"))
        q_rd = beat.verbatim_quote.get("round_id")
        rd_suffix = f" · Round R{int(q_rd)}" if q_rd is not None else ""
        quote_html = (
            f'<blockquote class="beat-quote">“{q_text}”'
            f"<footer>— {q_spk}{rd_suffix}</footer></blockquote>"
        )

    plate_tag = beat.style.upper() + (f" · {beat.panel_id.upper()}" if beat.panel_id else " · BROADSHEET")
    active_cls = " is-active" if beat.index == 0 else ""

    return (
        f'<section id="beat-{esc(beat.beat_id, quote=True)}" '
        f'class="story-beat{active_cls}" data-beat-index="{beat.index}" tabindex="-1">'
        '<div class="beat-meta-row">'
        f'<span class="beat-kicker">{esc(beat.kicker)}</span>'
        f'<span class="beat-plate-tag">{esc(plate_tag)}</span>'
        "</div>"
        f'<h2 class="beat-heading">{esc(beat.heading)}</h2>'
        '<div class="beat-veiled-banner">Causal Curtain active</div>'
        '<div class="beat-body">'
        f"{metrics_html}"
        f'<p class="beat-prose">{esc(beat.prose)}</p>'
        f'<p class="beat-takeaway"><strong>Key Finding</strong>{esc(beat.insight_takeaway)}</p>'
        f"{quote_html}"
        "</div>"
        "</section>"
    )


def _render_receipt_dialog_html(rcpt_summary: Dict[str, Any], story: StoryDocument) -> str:
    esc = html.escape
    status = str(rcpt_summary.get("status") or "diagnostic")
    is_pass = status.lower() in {"pass", "passed", "verified", "ok"}
    status_cls = "is-pass" if is_pass else "is-warn"
    checks_text = (
        f"{rcpt_summary['pass_count']} / {rcpt_summary['total_checks']} passed"
        if rcpt_summary.get("pass_count") is not None and rcpt_summary.get("total_checks") is not None
        else ("Receipt verified" if rcpt_summary.get("present") else "Diagnostic bundle snapshot")
    )
    rows_html = "".join(
        "<tr>"
        f'<th scope="row">{esc(r["metric"])}</th>'
        f'<td>{esc(r["value"])}</td>'
        f'<td>{esc(r["note"])}</td>'
        "</tr>"
        for r in _list(rcpt_summary.get("metrics_rows"))
    )
    papers_html = "".join(f'<span class="paper-pill">{esc(pid)}</span>' for pid in story.paper_ids)
    cli_cmd = esc(str(rcpt_summary.get("cli_command") or ""))
    sha_short = esc(str(rcpt_summary.get("sha256") or "")[:24])

    return (
        '<dialog id="receipt-dialog" closedby="any" aria-labelledby="receipt-title">'
        '<div class="dialog-head">'
        '<h1 id="receipt-title" class="dialog-title">Verification Receipt &amp; Provenance</h1>'
        '<form method="dialog"><button type="submit" class="btn" autofocus>Close</button></form>'
        "</div>"
        '<div class="dialog-body">'
        '<div class="receipt-meta-grid">'
        f'<div class="receipt-card"><div class="kpi-label">Status</div>'
        f'<span class="receipt-status {status_cls}">{esc(status)}</span></div>'
        f'<div class="receipt-card"><div class="kpi-label">Checks</div>'
        f'<div class="kpi-val">{esc(checks_text)}</div></div>'
        f'<div class="receipt-card"><div class="kpi-label">SHA-256 Fingerprint</div>'
        f'<div class="kpi-val">{sha_short}</div></div>'
        "</div>"
        f'<div class="mast-kicker-group" style="margin-block-end:0.8rem;">'
        f'<span class="kicker-text">Linked Papers</span>{papers_html}</div>'
        '<table class="receipt-table">'
        "<caption>Audited Telemetry &amp; Replication Metrics</caption>"
        '<thead><tr><th scope="col">Metric</th><th scope="col">Observed</th><th scope="col">Context</th></tr></thead>'
        f"<tbody>{rows_html}</tbody>"
        "</table>"
        '<div class="cli-box">'
        f"<code>{cli_cmd}</code>"
        '<button type="button" id="btn-copy-cli" class="btn">Copy CLI Repro Command</button>'
        "</div>"
        '<div id="copy-cli-feedback" class="status-banner" role="status" aria-live="polite">'
        f'Dataset provenance: {esc(str(rcpt_summary.get("dataset") or ""))}'
        "</div>"
        "</div>"
        "</dialog>"
    )


def _render_intake_dialog_html() -> str:
    return (
        '<dialog id="intake-dialog" closedby="any" aria-labelledby="intake-title">'
        '<div class="dialog-head">'
        '<h1 id="intake-title" class="dialog-title">Load or Stream New Transcript</h1>'
        '<form method="dialog"><button type="submit" class="btn" autofocus>Close</button></form>'
        "</div>"
        '<div class="dialog-body">'
        '<div class="intake-tabs">'
        '<button type="button" id="tab-paste" class="btn" aria-pressed="true">Paste / Drop JSON or Dialogue</button>'
        '<button type="button" id="tab-ws" class="btn" aria-pressed="false">Live StreamDelta WebSocket</button>'
        "</div>"
        '<div id="panel-paste" class="intake-panel">'
        '<div id="intake-dropzone" class="drop-zone">'
        'Drop a <code>.json</code>, <code>.jsonl</code>, or plain dialogue file here, or choose a file below.'
        "</div>"
        '<label class="field-label" for="intake-file">Select Local Transcript File</label>'
        '<input id="intake-file" type="file" accept=".json,.jsonl,.txt" class="field-input" />'
        '<div style="margin-block-start:0.75rem;">'
        '<label class="field-label" for="intake-title">Monograph Title</label>'
        '<input id="intake-title" type="text" class="field-input" placeholder="e.g., Boardroom Policy Deliberation" />'
        "</div>"
        '<div style="margin-block-start:0.75rem;">'
        '<label class="field-label" for="intake-textarea">Transcript Content</label>'
        '<span id="intake-hint" class="field-hint">Accepts KLens JSON, JSONL, or plain lines formatted as Speaker: text.</span>'
        '<textarea id="intake-textarea" class="field-textarea" aria-describedby="intake-hint"></textarea>'
        "</div>"
        '<div class="form-row">'
        '<button type="button" id="btn-apply-transcript" class="btn btn-accent">Apply Transcript</button>'
        '<button type="button" id="btn-load-sample-transcript" class="btn">Load Sample Micro-Debate</button>'
        "</div>"
        '<div id="intake-status" class="status-banner" role="status" aria-live="polite">'
        "Ready to inspect brand-new transcripts locally in this Archival Monograph."
        "</div>"
        "</div>"
        '<div id="panel-ws" class="intake-panel" hidden>'
        '<label class="field-label" for="ws-endpoint-url">Wave 5 StreamDelta WebSocket URL</label>'
        '<span id="ws-hint" class="field-hint">Streams live turn deltas and RoundTelemetryDelta frames into the Causal Curtain ledger.</span>'
        '<input id="ws-endpoint-url" type="url" class="field-input" value="ws://localhost:8000/api/v1/streams/live" aria-describedby="ws-hint" />'
        '<div class="form-row">'
        '<button type="button" id="btn-ws-connect" class="btn btn-accent">Connect Stream</button>'
        "</div>"
        '<div id="ws-status" class="status-banner" role="status" aria-live="polite">'
        "Idle. Start a KLens StreamDelta server and connect to stream live dialogue."
        "</div>"
        "</div>"
        "</div>"
        "</dialog>"
    )


def _render_lightbox_dialog_html() -> str:
    return (
        '<dialog id="lightbox-dialog" class="dialog-wide" closedby="any" aria-labelledby="lightbox-title">'
        '<div class="dialog-head">'
        '<h1 id="lightbox-title" class="dialog-title">Archival Plate Inspection</h1>'
        '<div class="stage-controls">'
        '<button type="button" id="btn-zoom-out" class="btn" aria-label="Zoom out">−</button>'
        '<span id="lightbox-zoom-label" class="beat-plate-tag">100%</span>'
        '<button type="button" id="btn-zoom-in" class="btn" aria-label="Zoom in">+</button>'
        '<button type="button" id="btn-zoom-reset" class="btn">Reset</button>'
        '<button type="button" id="btn-lightbox-download" class="btn">Download SVG</button>'
        '<form method="dialog"><button type="submit" class="btn btn-accent" autofocus>Close</button></form>'
        "</div>"
        "</div>"
        '<div class="dialog-body">'
        '<div class="lightbox-canvas"><div id="lightbox-inner" class="lightbox-inner"></div></div>'
        "</div>"
        "</dialog>"
    )


def compile_monograph_html(
    story: StoryDocument,
    bundle: Dict[str, Any],
    *,
    receipt: Optional[Dict[str, Any]] = None,
    output_path: Optional[str] = None,
    include_all_styles: bool = True,
    renderer: Optional[HeadlessSvgRenderer] = None,
) -> str:
    story.validate()
    rendered_beats = render_story_beat_svgs(story, bundle, renderer=renderer)
    rcpt_summary = build_receipt_summary(story, bundle, receipt=receipt)
    stream_rounds = _extract_stream_rounds(bundle)

    meta = _dict(bundle.get("meta"))
    summary = _dict(meta.get("summary"))
    lenses = _dict(bundle.get("lenses"))
    synthesis = _dict(lenses.get("synthesis"))
    conformal = _dict(lenses.get("conformal"))

    esc = html.escape
    css_text = _read_asset("monograph.css").replace("</style>", "<\\/style>")
    js_text = _escape_inline_script(_read_asset("monograph.js"))

    paper_pills_html = "".join(f'<span class="paper-pill">{esc(pid)}</span>' for pid in story.paper_ids)
    rail_links_html = "".join(
        f'<a href="#beat-{esc(b.beat_id, quote=True)}" class="{"is-active" if b.index == 0 else ""}" '
        f'aria-current="{"true" if b.index == 0 else "false"}">'
        f'<span class="beat-rail-num">{b.index + 1:02d}</span>'
        f'<span>{esc(b.heading[:32] + ("…" if len(b.heading) > 32 else ""))}</span></a>'
        for b in story.beats
    )

    beats_html = "\n".join(_render_beat_card_html(item["beat"]) for item in rendered_beats)

    plates_html = "\n".join(
        f'<div class="plate-frame{" is-active" if idx == 0 else ""}" data-plate-index="{idx}">'
        f'{item["svg"]}</div>'
        for idx, item in enumerate(rendered_beats)
    )

    pips_html = "".join(
        f'<button type="button" class="scrubber-pip{" is-active" if b.index == 0 else ""}" '
        f'aria-label="Beat {b.index + 1}: {esc(b.heading, quote=True)}" '
        f'aria-current="{"true" if b.index == 0 else "false"}">{b.index + 1:02d}</button>'
        for b in story.beats
    )

    first_beat = story.beats[0]
    first_plate_tag = (
        f"PLATE 01 / {len(story.beats):02d} · {first_beat.style.upper()}"
        + (f" · {first_beat.panel_id.upper()}" if first_beat.panel_id else " · BROADSHEET")
    )

    kpis_html = "".join(
        f'<div class="kpi-cell"><span class="kpi-label">{esc(lbl)}</span>'
        f'<span class="kpi-val">{esc(val)}</span></div>'
        for lbl, val in (
            ("|λ₂|", _fmt(summary.get("final_lambda2"), 4)),
            ("K*", _fmt(synthesis.get("effective_channels_k_star"), 2)),
            ("T_cert", str(summary.get("final_t_cert_koopman") or "∞")),
            ("Calibration", "Split CP" if conformal.get("exchangeable") else "Rolling Emp."),
            ("Regime", str(summary.get("final_regime_label") or "Metastable")),
        )
    )

    payload_obj = {
        "schema_version": STORY_SCHEMA_VERSION,
        "story": story.to_dict(),
        "receipt": rcpt_summary,
        "stream_rounds": stream_rounds,
        "cli_command": rcpt_summary["cli_command"],
        "include_all_styles": bool(include_all_styles),
        "available_styles": sorted({b.style for b in story.beats}),
    }
    payload_json = _escape_inline_json(payload_obj)

    favicon = (
        "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
        "%3Crect width='32' height='32' fill='%231C1B19'/%3E"
        "%3Ctext x='16' y='22' text-anchor='middle' font-family='Georgia,serif' "
        "font-weight='700' font-size='18' fill='%23FBF9F5'%3EK%3C/text%3E%3C/svg%3E"
    )

    doc_html = (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="utf-8" />\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        f'<link rel="icon" href="{favicon}" />\n'
        f"<title>{esc(story.title)} | KLens Archival Monograph</title>\n"
        f"<style>\n{css_text}\n</style>\n"
        "</head>\n"
        "<body>\n"
        '<a href="#monograph-main" class="skip-link visually-hidden">Skip to monograph narrative</a>\n'
        '<div id="live-announcer" class="visually-hidden" aria-live="polite" aria-atomic="true"></div>\n'
        '<div class="monograph-shell">\n'
        '<header class="mast">\n'
        '<div class="mast-top">\n'
        '<div class="mast-kicker-group">\n'
        f'<span class="kicker-text">{esc(story.kicker)}</span>\n'
        f"{paper_pills_html}\n"
        "</div>\n"
        '<div class="mast-actions">\n'
        '<button type="button" id="btn-stream-toggle" class="btn" aria-pressed="false">Stream Beat-by-Beat</button>\n'
        '<button type="button" id="btn-open-intake" class="btn">Load / Stream Transcript</button>\n'
        '<button type="button" id="btn-open-receipt" class="btn">Verification Receipt</button>\n'
        "</div>\n"
        "</div>\n"
        '<div class="mast-headline-row">\n'
        '<div class="mast-title-block">\n'
        f'<h1 class="mast-title">{esc(story.title)}</h1>\n'
        f'<p class="mast-subtitle">{esc(story.subtitle)}</p>\n'
        "</div>\n"
        f'<div class="kpi-strip" aria-label="Key telemetry">{kpis_html}</div>\n'
        "</div>\n"
        f'<nav class="beat-rail" aria-label="Story beats">{rail_links_html}</nav>\n'
        "</header>\n"
        '<main id="monograph-main" class="monograph-grid" tabindex="-1">\n'
        '<article class="narrative-column" aria-label="Monograph narrative">\n'
        '<section class="preamble-card">\n'
        f'<p class="preamble-abstract">{esc(story.abstract)}</p>\n'
        '<div class="epistemic-guard">'
        '<span class="epistemic-guard-title">Epistemic Interpretive Guard</span>'
        f"{esc(story.epistemic_caveat)}</div>\n"
        "</section>\n"
        '<section id="stream-panel" class="stream-panel" hidden aria-label="Causal stream replay">\n'
        '<div class="stream-header">\n'
        '<span class="stream-badge"><span class="stream-dot" aria-hidden="true"></span>'
        '<span id="stream-cursor-badge">CAUSAL CURTAIN · ROUND R1</span></span>\n'
        '<div class="stream-controls">\n'
        '<button type="button" id="btn-stream-back" class="btn">−1R</button>\n'
        '<button type="button" id="btn-stream-play" class="btn btn-accent">Play</button>\n'
        '<button type="button" id="btn-stream-step" class="btn">+1R</button>\n'
        '<button type="button" id="btn-stream-live" class="btn">Unveil All</button>\n'
        '<label class="visually-hidden" for="stream-speed">Replay speed</label>\n'
        '<select id="stream-speed" class="btn" aria-label="Replay speed">'
        '<option value="1">1×</option><option value="2">2×</option><option value="3">3×</option></select>\n'
        "</div>\n"
        "</div>\n"
        '<div class="stream-progress-track"><div id="stream-progress-fill" class="stream-progress-fill"></div></div>\n'
        '<div id="stream-feed" class="stream-feed"></div>\n'
        "</section>\n"
        f"{beats_html}\n"
        "</article>\n"
        '<aside class="stage-column" aria-label="Archival plate stage">\n'
        '<div class="stage-bar">\n'
        '<div class="stage-label-group">\n'
        f'<span id="stage-plate-id" class="stage-plate-id">{esc(first_plate_tag)}</span>\n'
        f'<span id="stage-plate-heading" class="stage-plate-heading">{esc(first_beat.heading)}</span>\n'
        "</div>\n"
        '<div class="stage-controls">\n'
        '<button type="button" id="btn-prev-beat" class="btn" aria-label="Previous beat">← Prev</button>\n'
        '<button type="button" id="btn-next-beat" class="btn" aria-label="Next beat">Next →</button>\n'
        '<button type="button" id="btn-expand-plate" class="btn">Expand</button>\n'
        '<button type="button" id="btn-download-svg" class="btn">Download SVG</button>\n'
        "</div>\n"
        "</div>\n"
        '<figure class="stage-figure">\n'
        f'<div class="stage-viewport">{plates_html}</div>\n'
        f'<figcaption id="stage-caption" class="stage-caption">{esc(first_beat.insight_takeaway)}</figcaption>\n'
        "</figure>\n"
        '<div class="stage-scrubber">\n'
        f'<div class="scrubber-pips" role="group" aria-label="Beat selector">{pips_html}</div>\n'
        '<span class="scrubber-hint">Keys: ← / → or j / k</span>\n'
        "</div>\n"
        "</aside>\n"
        "</main>\n"
        '<footer class="colophon-footer">\n'
        f'<span>KLENS ARCHIVAL OBSERVATORY · SURFACE B ({esc(STORY_SCHEMA_VERSION)})</span>\n'
        f'<span>SHA-256: {esc(rcpt_summary["sha256"][:16])} · {len(story.beats)} BEATS · OFFLINE SELF-CONTAINED</span>\n'
        "</footer>\n"
        "</div>\n"
        f"{_render_lightbox_dialog_html()}\n"
        f"{_render_intake_dialog_html()}\n"
        f"{_render_receipt_dialog_html(rcpt_summary, story)}\n"
        f"<script>\nwindow.__KLENS_MONOGRAPH__ = {payload_json};\n</script>\n"
        f"<script>\n{js_text}\n</script>\n"
        "</body>\n"
        "</html>\n"
    )

    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(doc_html, encoding="utf-8")

    return doc_html


def compile_monograph_screenshots(
    story: StoryDocument,
    bundle: Dict[str, Any],
    out_dir: str,
    *,
    png_scale: float = 2.0,
    width: Optional[int] = None,
    height: Optional[int] = None,
    renderer: Optional[HeadlessSvgRenderer] = None,
) -> Dict[str, Any]:
    story.validate()
    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    scale = float(png_scale) if png_scale and float(png_scale) > 0 else 1.0

    rendered_beats = render_story_beat_svgs(
        story,
        bundle,
        renderer=renderer,
        width=width,
        height=height,
    )

    figures: List[Dict[str, Any]] = []
    for item in rendered_beats:
        beat: StoryBeat = item["beat"]
        svg_xml: str = item["svg"]
        w = int(item["width"])
        h = int(item["height"])
        png_w = int(round(w * scale))
        png_h = int(round(h * scale))

        svg_path = target_dir / f"{beat.beat_id}.svg"
        png_path = target_dir / f"{beat.beat_id}.png"
        rasterize_svg(svg_xml, str(svg_path), fmt="svg")
        rasterize_svg(svg_xml, str(png_path), fmt="png", width=png_w, height=png_h)

        figures.append(
            {
                "beat_id": beat.beat_id,
                "index": beat.index,
                "kicker": beat.kicker,
                "heading": beat.heading,
                "prose": beat.prose,
                "insight_takeaway": beat.insight_takeaway,
                "style": beat.style,
                "panel_id": beat.panel_id,
                "svg_path": str(svg_path),
                "png_path": str(png_path),
                "width": w,
                "height": h,
                "png_width": png_w,
                "png_height": png_h,
            }
        )

    story_path = target_dir / "story.json"
    story_path.write_text(json.dumps(story.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    manifest: Dict[str, Any] = {
        "schema_version": STORY_SCHEMA_VERSION,
        "story_id": story.story_id,
        "title": story.title,
        "subtitle": story.subtitle,
        "paper_ids": list(story.paper_ids),
        "default_dataset": story.default_dataset,
        "png_scale": scale,
        "story_path": str(story_path),
        "figures": figures,
    }
    manifest_path = target_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path)
    return manifest
