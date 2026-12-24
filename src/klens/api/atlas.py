from __future__ import annotations

import html
import json
import os
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple

from klens.encoders import list_backbone_presets
from klens.references import FOUNDATIONAL_LINEAGES, PRIMARY_PAPERS
from klens.render_svg import ALL_SVG_STYLES
from klens.representation_catalog import build_representation_catalog
from klens.ui_bundle import UI_ASSETS_DIR, _escape_inline_json, _escape_inline_script

ATLAS_SCHEMA_VERSION = "klens.atlas.v1"
ATLAS_DOMAINS: Tuple[str, ...] = (
    "All",
    "Legal",
    "Political",
    "Finance",
    "Game",
    "Negotiation",
    "Dialogue",
)

_REPO_ROOT = Path(__file__).resolve().parents[3]


def _resolve_corpus_dir(corpus_dir: str | os.PathLike[str]) -> Path:
    raw = Path(corpus_dir)
    if raw.is_dir():
        return raw.resolve()
    repo_rel = _REPO_ROOT / raw
    if repo_rel.is_dir():
        return repo_rel.resolve()
    return raw


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(_REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


def _humanize_stem(stem: str) -> str:
    return re.sub(r"[_-]+", " ", stem).strip().title()


def _infer_domain(
    filename: str,
    raw_domain: Optional[str] = None,
    raw_category: Optional[str] = None,
) -> str:
    haystack = " ".join(
        part.lower()
        for part in (filename, raw_domain or "", raw_category or "")
        if part
    )
    if any(k in haystack for k in ("scotus", "delaware", "des_moines", "puc", "legal", "court", "hearing", "scopes")):
        return "Legal"
    if any(k in haystack for k in ("werewolf", "game", "mafia")):
        return "Game"
    if any(k in haystack for k in ("negotiation", "bargain", "deal", "boardroom")):
        return "Negotiation"
    if any(k in haystack for k in ("fomc", "monetary", "bitcoin", "merger", "finance", "economic", "adcom", "fda")):
        return "Finance"
    if any(k in haystack for k in ("presidential", "bush", "kennedy", "lincoln", "senate", "council", "policy", "political", "buckley", "baldwin")):
        return "Political"
    return "Dialogue"


def _clip_quote(text: str, max_chars: int = 180) -> str:
    clean = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(clean) <= max_chars:
        return clean
    return clean[: max_chars - 1].rstrip() + "…"


def _parse_transcript_preview(path: Path) -> Optional[Dict[str, Any]]:
    raw_turns: List[Dict[str, Any]] = []
    meta: Dict[str, Any] = {}
    try:
        if path.suffix.lower() == ".jsonl":
            with path.open("r", encoding="utf-8") as fh:
                for line in fh:
                    stripped = line.strip()
                    if not stripped:
                        continue
                    obj = json.loads(stripped)
                    if isinstance(obj, dict):
                        raw_turns.append(obj)
        else:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                raw_turns = [row for row in data if isinstance(row, dict)]
            elif isinstance(data, dict):
                turns_val = data.get("turns")
                if isinstance(turns_val, list):
                    raw_turns = [row for row in turns_val if isinstance(row, dict)]
                meta = data
    except (OSError, json.JSONDecodeError, ValueError):
        return None

    if not raw_turns:
        return None

    speakers: List[str] = []
    seen_speakers: set[str] = set()
    rounds: set[int] = set()
    preview_quote: Optional[Dict[str, Any]] = None

    for idx, row in enumerate(raw_turns):
        spk = str(row.get("speaker") or "Unknown").strip()
        txt = str(row.get("text") or "").strip()
        try:
            rd = int(row.get("round", row.get("round_id", 1)))
        except (TypeError, ValueError):
            rd = idx + 1
        rounds.add(rd)
        if spk and spk not in seen_speakers:
            seen_speakers.add(spk)
            speakers.append(spk)
        if preview_quote is None and txt and spk != "[Narrator]":
            preview_quote = {
                "speaker": spk,
                "round_id": rd,
                "text": _clip_quote(txt),
            }

    if preview_quote is None:
        first = raw_turns[0]
        preview_quote = {
            "speaker": str(first.get("speaker") or "Speaker"),
            "round_id": int(first.get("round", first.get("round_id", 1))),
            "text": _clip_quote(str(first.get("text") or "")),
        }

    non_narrator = [s for s in speakers if s != "[Narrator]"]
    speaker_count = len(non_narrator) if len(non_narrator) >= 2 else len(speakers)
    meta_block = meta.get("metadata") if isinstance(meta.get("metadata"), dict) else {}
    raw_domain = str(meta.get("domain") or "") or None
    raw_category = str(meta_block.get("category") or "") or None
    title = str(meta.get("title") or _humanize_stem(path.stem)).strip()
    domain = _infer_domain(path.name, raw_domain=raw_domain, raw_category=raw_category)

    return {
        "id": path.stem,
        "title": title,
        "path": _display_path(path),
        "domain": domain,
        "speaker_count": int(speaker_count),
        "turn_count": int(len(raw_turns)),
        "round_count": int(len(rounds)),
        "speakers": speakers[:8],
        "preview_quote": preview_quote,
    }


def build_corpus_atlas(
    corpus_dir: str | os.PathLike[str] = "samples",
    max_files: Optional[int] = None,
) -> Dict[str, Any]:
    resolved_dir = _resolve_corpus_dir(corpus_dir)
    transcripts: List[Dict[str, Any]] = []

    if resolved_dir.is_dir():
        candidates = sorted(
            p
            for p in resolved_dir.iterdir()
            if p.is_file() and p.suffix.lower() in {".json", ".jsonl"}
        )
        selected = candidates if max_files is None else candidates[: max(0, int(max_files))]
        for path in selected:
            item = _parse_transcript_preview(path)
            if item is not None:
                transcripts.append(item)

    papers: List[Dict[str, Any]] = []
    for paper in PRIMARY_PAPERS:
        papers.append(
            {
                "id": paper.id,
                "short": paper.short,
                "title": paper.title,
                "authors": paper.authors,
                "year": int(paper.year),
                "venue_or_arxiv": paper.venue_or_arxiv,
                "url": paper.url,
                "default_dataset": paper.default_dataset,
                "modules": list(paper.modules),
                "primary_lenses": list(paper.primary_lenses),
                "primary_panels": list(paper.primary_panels),
                "key_claim": paper.key_claim,
                "epistemic_guard": paper.epistemic_guard,
            }
        )

    lineages = [lin.to_dict() for lin in FOUNDATIONAL_LINEAGES]
    catalog = build_representation_catalog()

    return {
        "schema_version": ATLAS_SCHEMA_VERSION,
        "corpus_dir": _display_path(resolved_dir),
        "domains": list(ATLAS_DOMAINS),
        "transcripts": transcripts,
        "papers": papers,
        "lineages": lineages,
        "backbones": list(list_backbone_presets()),
        "styles": list(ALL_SVG_STYLES),
        "catalog": catalog,
        "counts": {
            "transcripts": len(transcripts),
            "papers": len(papers),
            "lineages": len(lineages),
            "surfaces": len(catalog["surfaces"]),
            "lenses": len(catalog["lenses"]),
        },
    }


def _read_workbench_asset(filename: str) -> str:
    path = UI_ASSETS_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"Required KLens workbench asset not found: {path}")
    return path.read_text(encoding="utf-8")


def render_atlas_html(atlas: Dict[str, Any], *, server_base: str = "") -> str:
    esc = html.escape
    transcripts: List[Dict[str, Any]] = list(atlas.get("transcripts") or [])
    papers: List[Dict[str, Any]] = list(atlas.get("papers") or [])
    lineages: List[Dict[str, Any]] = list(atlas.get("lineages") or [])
    domains: List[str] = list(atlas.get("domains") or ATLAS_DOMAINS)
    backbones: List[str] = list(atlas.get("backbones") or list_backbone_presets())
    styles: List[str] = list(atlas.get("styles") or ALL_SVG_STYLES)

    wb_css = _read_workbench_asset("workbench.css").replace("</style>", "<\\/style>")
    wb_js = _read_workbench_asset("workbench.js")

    domain_buttons = "\n".join(
        f'<button type="button" class="btn is-sm filter-btn" data-domain="{esc(dom, quote=True)}" '
        f'aria-pressed="{"true" if dom == "All" else "false"}">{esc(dom)}</button>'
        for dom in domains
    )

    trace_options = "\n".join(
        f'<option value="{esc(str(item.get("path") or ""), quote=True)}">'
        f'{esc(str(item.get("title") or item.get("id") or ""))}</option>'
        for item in transcripts
    )
    second_trace_options = "\n".join(
        f'<option value="{esc(str(item.get("path") or ""), quote=True)}"{" selected" if idx == 1 else ""}>'
        f'{esc(str(item.get("title") or item.get("id") or ""))}</option>'
        for idx, item in enumerate(transcripts)
    )
    backbone_options = "\n".join(
        f'<option value="{esc(bb, quote=True)}"{" selected" if bb == "minilm" else ""}>{esc(bb)}</option>'
        for bb in backbones
    )
    backbone_options_alt = "\n".join(
        f'<option value="{esc(bb, quote=True)}"{" selected" if bb == "bge-base" else ""}>{esc(bb)}</option>'
        for bb in backbones
    )
    style_options = "\n".join(
        f'<option value="{esc(st, quote=True)}"{" selected" if st == "triad" else ""}>{esc(st)}</option>'
        for st in styles
    )
    cal_backbone_pills = "\n".join(
        f'<label class="backbone-pill"><input type="checkbox" data-cal-bb value="{esc(bb, quote=True)}"'
        f'{" checked" if bb == "tfidf" else ""} /> {esc(bb)}</label>'
        for bb in [*backbones, "tfidf"]
    )

    all_modules = sorted(
        {m for p in papers for m in (p.get("modules") or []) if m}
    )
    all_lenses = sorted(
        {ln for p in papers for ln in (p.get("primary_lenses") or []) if ln}
    )
    module_options = '<option value="">All modules</option>' + "".join(
        f'<option value="{esc(m, quote=True)}">{esc(m)}</option>' for m in all_modules
    )
    lens_filter_options = '<option value="">All lenses</option>' + "".join(
        f'<option value="{esc(ln, quote=True)}">{esc(ln)}</option>' for ln in all_lenses
    )

    corpus_cards: List[str] = []
    for item in transcripts:
        quote = item.get("preview_quote") or {}
        q_text = str(quote.get("text") or "")
        q_spk = str(quote.get("speaker") or "Speaker")
        t_path = str(item.get("path") or "")
        t_title = str(item.get("title") or item.get("id") or "Transcript")
        t_dom = str(item.get("domain") or "Dialogue")
        search_blob = f"{t_title} {t_dom} {t_path} {q_spk} {q_text}"
        corpus_cards.append(
            f'<article class="atlas-card corpus-card" data-domain="{esc(t_dom, quote=True)}" '
            f'data-search-text="{esc(search_blob, quote=True)}">'
            "<div>"
            '<div class="card-top">'
            f'<span class="domain-badge">{esc(t_dom)}</span>'
            f'<span class="card-stats">{int(item.get("speaker_count", 0))} voices · '
            f'{int(item.get("round_count", 0))} rounds · {int(item.get("turn_count", 0))} turns</span>'
            "</div>"
            f'<h3 class="card-title">{esc(t_title)}</h3>'
            "</div>"
            f'<blockquote class="card-quote">“{esc(q_text)}” — {esc(q_spk)}</blockquote>'
            '<div class="card-actions">'
            f'<button type="button" class="btn is-sm btn-sienna" data-open-surface="journey" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Open 3D Journey</button>"
            f'<button type="button" class="btn is-sm btn-sage" data-open-surface="folio" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Open Folio</button>"
            f'<button type="button" class="btn is-sm btn-indigo is-mono" data-pin-corpus="A" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Pin A</button>"
            f'<button type="button" class="btn is-sm is-mono" data-pin-corpus="B" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Pin B</button>"
            '<details class="wb-details" style="margin:0;padding:0;border:0;inline-size:100%;">'
            '<summary style="font-size:0.71rem;min-block-size:24px;">More surfaces &amp; CSV</summary>'
            '<div class="form-row" style="margin-block-start:0.35rem;">'
            f'<button type="button" class="btn is-sm" data-open-surface="workbench" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Observatory</button>"
            f'<button type="button" class="btn is-sm" data-open-surface="monograph" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Monograph</button>"
            f'<button type="button" class="btn is-sm is-mono" data-open-surface="csv" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "CSV</button>"
            "</div>"
            "</details>"
            "</div>"
            "</article>"
        )

    lineage_cards = "".join(
        '<div class="lineage-card">'
        f'<strong>{esc(str(lin.get("title") or lin.get("id") or ""))}</strong>'
        f'<div class="section-meta" style="margin-block:0.18rem 0.25rem;">{esc(" · ".join(lin.get("citations") or []))}</div>'
        f'<span>{esc(str(lin.get("summary") or ""))}</span>'
        "</div>"
        for lin in lineages
    )

    paper_cards: List[str] = []
    for paper in papers:
        pid = str(paper.get("id") or "")
        p_title = str(paper.get("title") or "")
        p_authors = str(paper.get("authors") or paper.get("short") or "")
        p_year = int(paper.get("year") or 0)
        p_url = str(paper.get("url") or "")
        p_venue = str(paper.get("venue_or_arxiv") or pid)
        p_claim = str(paper.get("key_claim") or "")
        p_guard = str(paper.get("epistemic_guard") or "")
        p_dataset = str(paper.get("default_dataset") or "")
        p_mods_list = list(paper.get("modules") or [])
        p_lenses_list = list(paper.get("primary_lenses") or [])
        p_mods = ",".join(p_mods_list)
        p_lenses = ",".join(p_lenses_list)
        primary_lens = p_lenses_list[0] if p_lenses_list else "triad"
        lens_chips_html = "".join(
            f'<button type="button" class="lens-chip" data-open-paper-lens="{esc(ln, quote=True)}" '
            f'data-paper-id="{esc(pid, quote=True)}" data-transcript-path="{esc(p_dataset, quote=True)}" '
            f'data-title="{esc(p_title, quote=True)}" '
            f'title="Open {esc(ln, quote=True)} justifying plate inline with mathematical rationale">'
            f'{esc(ln)} ↗</button>'
            for ln in p_lenses_list
        )
        venue_tag = (
            f'<a class="venue-badge" href="{esc(p_url, quote=True)}" target="_blank" rel="noopener" '
            f'style="text-decoration:none;">{esc(p_venue)} ↗</a>'
            if p_url
            else f'<span class="venue-badge">{esc(p_venue)}</span>'
        )
        paper_cards.append(
            f'<article id="paper-card-{esc(pid, quote=True)}" class="atlas-card is-paper paper-card" '
            f'data-paper-id="{esc(pid, quote=True)}" data-modules="{esc(p_mods, quote=True)}" '
            f'data-lenses="{esc(p_lenses, quote=True)}">'
            "<div>"
            '<div class="card-top">'
            f"{venue_tag}"
            f'<span class="card-stats">{p_year}</span>'
            "</div>"
            f'<h3 class="card-title">{esc(p_title)}</h3>'
            f'<div class="section-meta" style="margin-block-start:0.22rem;">{esc(p_authors)}</div>'
            "</div>"
            f'<p class="paper-claim"><strong>Claim:</strong> {esc(p_claim)}</p>'
            f'<p class="card-guard"><strong>Epistemic Guard:</strong> {esc(p_guard)}</p>'
            '<div class="paper-meta-row">'
            f'<span class="section-meta">Modules: <code>{esc(", ".join(p_mods_list))}</code> · Dataset: <code>{esc(p_dataset)}</code></span>'
            f'<div class="lens-chip-bar" aria-label="Justifying lenses for {esc(pid, quote=True)}">'
            '<span class="section-meta">Inspect Lens:</span>'
            f"{lens_chips_html}"
            "</div>"
            "</div>"
            f'<div id="receipt-{esc(pid, quote=True)}" class="receipt-inline" hidden></div>'
            '<div class="card-actions">'
            f'<button type="button" class="btn is-sm btn-indigo" data-replicate-paper="{esc(pid, quote=True)}" '
            f'data-primary-lens="{esc(primary_lens, quote=True)}" '
            f'data-transcript-path="{esc(p_dataset, quote=True)}" '
            f'data-title="{esc(p_title, quote=True)}">Validate Receipt</button>'
            f'<button type="button" class="btn is-sm btn-sage" data-open-paper-lens="{esc(primary_lens, quote=True)}" '
            f'data-paper-id="{esc(pid, quote=True)}" data-transcript-path="{esc(p_dataset, quote=True)}" '
            f'data-title="{esc(p_title, quote=True)}">Inspect {esc(primary_lens)}</button>'
            f'<button type="button" class="btn is-sm btn-sienna" data-open-surface="journey" '
            f'data-transcript-path="{esc(p_dataset, quote=True)}" '
            f'data-title="{esc(p_title, quote=True)}">Open 3D Journey</button>'
            f'<button type="button" class="btn is-sm" data-paper-monograph="{esc(pid, quote=True)}" '
            f'data-transcript-path="{esc(p_dataset, quote=True)}" '
            f'data-title="{esc(p_title, quote=True)}">Monograph</button>'
            "</div>"
            "</article>"
        )

    atlas_json = _escape_inline_json(atlas)
    base_json = _escape_inline_json(server_base)

    return (
        "<!doctype html>\n"
        '<html lang="en" data-atlas-theme="daylight">\n'
        "<head>\n"
        '<meta charset="utf-8" />\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 32 32\'%3E%3Crect width=\'32\' height=\'32\' rx=\'6\' fill=\'%23f5f1e8\' stroke=\'%232f4562\' stroke-width=\'2\'/%3E%3Ccircle cx=\'11\' cy=\'11\' r=\'3\' fill=\'%232f4562\'/%3E%3Ccircle cx=\'21\' cy=\'11\' r=\'3\' fill=\'%23973b1f\'/%3E%3Ccircle cx=\'11\' cy=\'21\' r=\'3\' fill=\'%232e6d56\'/%3E%3Ccircle cx=\'21\' cy=\'21\' r=\'3\' fill=\'%2380540d\'/%3E%3C/svg%3E" />\n'
        "<title>KLens · Research Workbench &amp; Act 0 Corpus Atlas</title>\n"
        f"<style>\n{wb_css}\n</style>\n"
        "</head>\n"
        "<body>\n"
        '<a href="#wb-main" class="skip-link visually-hidden">Skip to KLens Workbench</a>\n'
        '<div class="wb-shell">\n'
        '<header class="wb-mast">\n'
        '<div class="wb-mast-row">\n'
        '<div class="wb-brand">\n'
        '<span class="reg-mark" aria-hidden="true">'
        '<span class="reg-dot" style="background:var(--indigo);"></span>'
        '<span class="reg-dot" style="background:var(--sienna);"></span>'
        '<span class="reg-dot" style="background:var(--sage);"></span>'
        '<span class="reg-dot" style="background:var(--ochre);"></span>'
        "</span>\n"
        '<div>'
        '<h1 class="wb-brand-title">KLens · Research Workbench</h1>'
        '<span class="wb-kicker">Act 0 Corpus Atlas · Archival Cotton / Four-Ink · 1:1 CLI Parity</span>'
        "</div>\n"
        "</div>\n"
        '<div class="wb-mast-actions">\n'
        '<span class="live-badge"><span class="live-dot" aria-hidden="true"></span>Live · &lt;60ms StreamDelta</span>\n'
        '<button type="button" id="btn-toggle-cfg" class="btn is-sm is-mono btn-indigo" aria-expanded="true">'
        'Config: <span id="wb-cfg-pill">hybrid/minilm · adaptive</span></button>\n'
        '<button type="button" id="btn-run-demo" class="btn is-sm btn-ochre is-mono">▶ Run Demo</button>\n'
        '<button type="button" id="atlas-theme-btn" class="btn is-sm is-mono" aria-pressed="false">☾ Dusk</button>\n'
        "</div>\n"
        "</div>\n"
        '<div class="wb-tablist" role="tablist" aria-label="KLens Research Workbench sections">\n'
        '<button type="button" role="tab" id="tab-corpus" class="wb-tab" data-wb-tab="corpus" aria-selected="true" tabindex="0">'
        f'<span class="wb-tab-num">01</span> Corpus &amp; Ingest <span class="wb-tab-count">{len(transcripts)}</span></button>\n'
        '<button type="button" role="tab" id="tab-inspect" class="wb-tab" data-wb-tab="inspect" aria-selected="false" tabindex="-1">'
        '<span class="wb-tab-num">02</span> Inspect &amp; Playback <span class="wb-tab-count" id="wb-inspect-count">0</span></button>\n'
        '<button type="button" role="tab" id="tab-compare" class="wb-tab" data-wb-tab="compare" aria-selected="false" tabindex="-1">'
        '<span class="wb-tab-num">03</span> Compare <span class="wb-tab-count" id="wb-compare-count">0</span></button>\n'
        '<button type="button" role="tab" id="tab-calibrate" class="wb-tab" data-wb-tab="calibrate" aria-selected="false" tabindex="-1">'
        '<span class="wb-tab-num">04</span> Calibrate</button>\n'
        '<button type="button" role="tab" id="tab-replicate" class="wb-tab" data-wb-tab="replicate" aria-selected="false" tabindex="-1">'
        f'<span class="wb-tab-num">05</span> Replicate &amp; Lineage <span class="wb-tab-count">{len(papers)}</span></button>\n'
        '<button type="button" role="tab" id="tab-stream" class="wb-tab" data-wb-tab="stream" aria-selected="false" tabindex="-1">'
        '<span class="wb-tab-num">06</span> Live Stream</button>\n'
        "</div>\n"
        "</header>\n"
        # Persistent Session Run Tray
        '<section id="wb-run-tray" class="wb-run-tray" aria-label="Session analysis runs" hidden>\n'
        '<span class="wb-tray-label">Session Runs</span>\n'
        '<div id="wb-run-tray-list" style="display:flex;gap:0.4rem;align-items:center;"></div>\n'
        '<button type="button" id="btn-tray-compare" class="btn is-sm btn-sienna is-mono" style="margin-inline-start:auto;flex:none;">Compare A ↔ B</button>\n'
        "</section>\n"
        # Progressive Exposure CLI-First Configuration Plate
        '<section id="wb-cli-config-plate" class="cli-config-plate" aria-label="CLI-first analysis parameters">\n'
        '<div class="cli-config-summary">\n'
        '<div class="cli-config-head">\n'
        '<h2 class="cli-config-title">CLI-First Run Configuration</h2>\n'
        '<span class="section-meta">Shared across Corpus, Inspect Re-Run, Compare &amp; Replicate</span>\n'
        "</div>\n"
        "</div>\n"
        '<div class="cli-quick-row">\n'
        '<div class="cli-field"><label for="cfg-encoder">--encoder</label>'
        '<select id="cfg-encoder" class="field-select" data-cli-cfg>'
        '<option value="hybrid" selected>hybrid (MiniLM+NLI)</option>'
        '<option value="dense">dense (ONNX)</option>'
        '<option value="tfidf">tfidf (fast lexical)</option>'
        '<option value="tfidf-300">tfidf-300</option>'
        "</select></div>\n"
        '<div class="cli-field"><label for="cfg-backbone">--backbone</label>'
        f'<select id="cfg-backbone" class="field-select" data-cli-cfg>{backbone_options}</select></div>\n'
        '<div class="cli-field"><label for="cfg-threshold">--threshold-mode</label>'
        '<select id="cfg-threshold" class="field-select" data-cli-cfg>'
        '<option value="adaptive" selected>adaptive (null-calibrated)</option>'
        '<option value="fixed">fixed (static cutoffs)</option></select></div>\n'
        '<div class="cli-field"><label for="cfg-ui-theme">--ui-theme</label>'
        '<select id="cfg-ui-theme" class="field-select" data-cli-cfg>'
        '<option value="daylight" selected>daylight (Archival Cotton)</option>'
        '<option value="dusk">dusk (Dusk Folio)</option></select></div>\n'
        "</div>\n"
        '<details class="wb-details">\n'
        "<summary>Advanced Analysis, Certification &amp; Cast Flags (--calibration-dir, --t-cert-limit, --max-factions, --precision…)</summary>\n"
        '<div class="cli-config-grid">\n'
        '<div class="cli-field"><label for="cfg-precision">--precision</label>'
        '<select id="cfg-precision" class="field-select" data-cli-cfg>'
        '<option value="int8" selected>int8</option><option value="fp32">fp32 (batch-invariant)</option></select></div>\n'
        '<div class="cli-field"><label for="cfg-solver">--solver</label>'
        '<select id="cfg-solver" class="field-select" data-cli-cfg>'
        '<option value="auto" selected>auto</option><option value="primal">primal</option><option value="dual">dual</option></select></div>\n'
        '<div class="cli-field"><label for="cfg-potential-mode">--potential-mode</label>'
        '<select id="cfg-potential-mode" class="field-select" data-cli-cfg>'
        '<option value="log" selected>log (Boltzmann)</option><option value="linear">linear</option><option value="absolute">absolute</option></select></div>\n'
        '<div class="cli-field"><label for="cfg-narrator">--narrator-mode</label>'
        '<select id="cfg-narrator" class="field-select" data-cli-cfg>'
        '<option value="context_only" selected>context_only</option><option value="manifold">manifold</option></select></div>\n'
        '<div class="cli-field"><label for="cfg-max-speakers">--max-speakers</label>'
        '<input id="cfg-max-speakers" class="field-input" type="number" min="2" max="64" placeholder="all" data-cli-cfg /></div>\n'
        '<div class="cli-field"><label for="cfg-t-cert-limit">--t-cert-limit</label>'
        '<input id="cfg-t-cert-limit" class="field-input" type="number" min="5" max="500" value="50" data-cli-cfg /></div>\n'
        '<div class="cli-field"><label for="cfg-max-factions">--max-factions</label>'
        '<input id="cfg-max-factions" class="field-input" type="number" min="2" max="32" value="8" data-cli-cfg /></div>\n'
        '<div class="cli-field"><label for="cfg-calibration-dir">--calibration-dir (Split CP)</label>'
        '<input id="cfg-calibration-dir" class="field-input" type="text" placeholder="e.g., samples" data-cli-cfg /></div>\n'
        '<div class="cli-field"><label for="cfg-proposition">--proposition (NLI hypothesis)</label>'
        '<input id="cfg-proposition" class="field-input" type="text" placeholder="auto Round-1 anchors" data-cli-cfg /></div>\n'
        '<div class="cli-field" style="justify-content:flex-end;">'
        '<label for="cfg-hierarchical" style="display:flex;align-items:center;gap:0.4rem;cursor:pointer;min-block-size:30px;">'
        '<input id="cfg-hierarchical" type="checkbox" data-cli-cfg /> --hierarchical</label></div>\n'
        "</div>\n"
        "</details>\n"
        '<div class="cli-cmd-bar" style="margin-block-start:0.5rem;">\n'
        '<code id="atlas-cli-preview" class="cli-cmd-text">klens ui samples/debate_bush_clinton_perot_1992.json</code>\n'
        '<button type="button" id="btn-copy-atlas-cli" class="btn is-sm is-mono btn-indigo">Copy CLI</button>\n'
        "</div>\n"
        "</section>\n"
        '<div id="atlas-action-status" class="status-banner" role="status" aria-live="polite">'
        "Workbench ready. Pick a transcript to inspect inline, or pin two runs to compare."
        "</div>\n"
        '<main id="wb-main" tabindex="-1">\n'
        # ---- PANEL 01: CORPUS & INGEST ----
        '<div id="panel-corpus" class="wb-tabpanel" role="tabpanel" aria-labelledby="tab-corpus" data-wb-panel="corpus">\n'
        '<div class="wb-panel-body">\n'
        '<details class="wb-details-box">\n'
        "<summary>Upload Transcript or Diarize Raw Narrative (klens ingest · 4-track diarizer)</summary>\n"
        '<div style="margin-block-start:0.65rem;">\n'
        '<div class="cli-quick-row">\n'
        '<div class="cli-field"><label for="atlas-upload-file">Choose .json / .jsonl / .txt / .md file</label>'
        '<input id="atlas-upload-file" class="field-input" type="file" accept=".json,.jsonl,.txt,.md" /></div>\n'
        '<div class="cli-field"><label for="atlas-upload-title">Deliberation Title</label>'
        '<input id="atlas-upload-title" class="field-input" type="text" placeholder="e.g., Policy Review Session" /></div>\n'
        "</div>\n"
        '<label class="field-label" for="atlas-upload-text">Transcript Content (JSON, JSONL, Speaker: text, or raw prose/script)</label>\n'
        '<textarea id="atlas-upload-text" class="field-textarea" placeholder="Paste JSON/JSONL transcript or raw dialogue/book excerpt..."></textarea>\n'
        '<details class="wb-details">\n'
        "<summary>Diarizer Options (--backend rules|onnx|local-llm, --turns-per-round, --max-speakers)</summary>\n"
        '<div class="cli-config-grid">\n'
        '<div class="cli-field"><label for="ingest-backend">--backend</label>'
        '<select id="ingest-backend" class="field-select">'
        '<option value="rules" selected>rules (fast deterministic)</option>'
        '<option value="onnx">onnx (neural)</option>'
        '<option value="local-llm">local-llm</option></select></div>\n'
        '<div class="cli-field"><label for="ingest-turns-per-round">--turns-per-round</label>'
        '<input id="ingest-turns-per-round" class="field-input" type="number" min="2" max="100" value="12" /></div>\n'
        '<div class="cli-field"><label for="ingest-max-speakers">--max-speakers</label>'
        '<input id="ingest-max-speakers" class="field-input" type="number" min="2" max="64" value="16" /></div>\n'
        "</div>\n"
        "</details>\n"
        '<div class="form-row">\n'
        '<button type="button" id="btn-upload-journey" class="btn is-sm btn-sienna">Inspect 3D Journey</button>\n'
        '<button type="button" id="btn-upload-folio" class="btn is-sm btn-sage">Analyze in Folio</button>\n'
        '<button type="button" id="btn-upload-diarize" class="btn is-sm btn-ochre is-mono">Diarize (ingest)</button>\n'
        '<button type="button" id="btn-upload-pin-a" class="btn is-sm btn-indigo is-mono">Pin as Run A</button>\n'
        '<button type="button" id="btn-upload-pin-b" class="btn is-sm is-mono">Pin as Run B</button>\n'
        '<button type="button" id="btn-upload-workbench" class="btn is-sm">Observatory</button>\n'
        '<button type="button" id="btn-upload-monograph" class="btn is-sm">Monograph</button>\n'
        '<button type="button" id="btn-upload-download-json" class="btn is-sm is-mono" hidden>Download JSON</button>\n'
        "</div>\n"
        '<div id="atlas-upload-status" class="status-banner" role="status" aria-live="polite" style="margin-block-end:0;">Awaiting transcript or narrative input.</div>\n'
        "</div>\n"
        "</details>\n"
        '<div class="section-head">\n'
        '<h2 class="section-title">01 · Deliberation Corpus</h2>\n'
        f'<span id="corpus-count-meta" class="section-meta">{len(transcripts)} transcripts indexed</span>\n'
        "</div>\n"
        '<div class="corpus-toolbar">\n'
        f'<div class="filter-bar" role="group" aria-label="Filter corpus by domain">\n{domain_buttons}\n</div>\n'
        '<input id="corpus-search-input" class="field-input corpus-search" type="search" placeholder="Search title, speaker, or quote..." aria-label="Search corpus transcripts" />\n'
        "</div>\n"
        f'<div class="card-grid">\n{"".join(corpus_cards)}\n</div>\n'
        "</div>\n"
        "</div>\n"
        # ---- PANEL 02: INSPECT & PLAYBACK ----
        '<div id="panel-inspect" class="wb-tabpanel" role="tabpanel" aria-labelledby="tab-inspect" data-wb-panel="inspect" hidden="until-found">\n'
        '<div class="wb-panel-body">\n'
        '<div class="stage-toolbar">\n'
        '<div class="stage-toolbar-group">\n'
        '<label for="inspect-run-select" class="section-meta">Run:</label>\n'
        '<select id="inspect-run-select" class="field-select" style="inline-size:auto;min-inline-size:210px;"></select>\n'
        '<button type="button" class="btn is-sm" data-inspect-surface="journey" aria-pressed="true">3D Journey</button>\n'
        '<button type="button" class="btn is-sm" data-inspect-surface="folio" aria-pressed="false">2D Folio</button>\n'
        '<button type="button" class="btn is-sm" data-inspect-surface="lens" aria-pressed="false">Lens Plate (27)</button>\n'
        f'<select id="inspect-lens-select" class="field-select" style="inline-size:auto;" aria-label="Active analytical lens" hidden>{style_options}</select>\n'
        '<button type="button" class="btn is-sm" data-inspect-surface="workbench" aria-pressed="false">Observatory</button>\n'
        '<button type="button" class="btn is-sm" data-inspect-surface="monograph" aria-pressed="false">Monograph</button>\n'
        "</div>\n"
        '<div class="stage-toolbar-group">\n'
        '<button type="button" id="btn-inspect-rerun" class="btn is-sm btn-ochre is-mono" title="Re-run active trace with current CLI configuration and pin both for A/B diff">Re-Run w/ Config</button>\n'
        '<button type="button" id="btn-inspect-pin-a" class="btn is-sm btn-indigo is-mono">Pin A</button>\n'
        '<button type="button" id="btn-inspect-pin-b" class="btn is-sm is-mono">Pin B</button>\n'
        '<button type="button" class="btn is-sm btn-sage is-mono" popovertarget="wb-exports-popover">Exports ▾</button>\n'
        '<a id="inspect-popout-link" class="btn is-sm is-mono" target="_blank" rel="noopener" hidden>Pop Out ↗</a>\n'
        "</div>\n"
        "</div>\n"
        # Exports Popover (Priority 3 & 4 as clean on-demand export menu)
        '<div id="wb-exports-popover" class="wb-popover" popover="auto" aria-label="Export artifacts for active run">\n'
        "<h4>Export Active Run Artifacts</h4>\n"
        '<div class="section-meta" style="margin-block-end:0.35rem;">Interactive HTML &amp; Data</div>\n'
        '<div class="export-grid">\n'
        '<a class="btn is-sm is-mono" data-export-kind="html-journey" target="_blank" rel="noopener">HTML · 3D Journey</a>\n'
        '<a class="btn is-sm is-mono" data-export-kind="html-folio" target="_blank" rel="noopener">HTML · 2D Folio</a>\n'
        '<a class="btn is-sm is-mono" data-export-kind="csv" target="_blank" rel="noopener">Telemetry CSV</a>\n'
        '<a class="btn is-sm is-mono" data-export-kind="bundle" target="_blank" rel="noopener">Bundle .klens.json</a>\n'
        '<a class="btn is-sm is-mono" data-export-kind="z-sidecar" target="_blank" rel="noopener">State Tensor .Z.npz</a>\n'
        '<a class="btn is-sm is-mono" data-export-kind="monograph-origin" target="_blank" rel="noopener">Origin Monograph</a>\n'
        "</div>\n"
        '<div class="section-meta" style="margin-block:0.55rem 0.25rem;">Archival Lens Plate (SVG / PNG / PDF)</div>\n'
        '<div class="cli-config-grid" style="grid-template-columns:repeat(3,minmax(0,1fr));margin-block:0.25rem 0.45rem;">\n'
        f'<select id="export-plate-style" class="field-select" aria-label="Plate style">{style_options}</select>\n'
        '<select id="export-plate-theme" class="field-select" aria-label="Plate theme">'
        '<option value="folio" selected>folio</option><option value="folio_dusk">folio_dusk</option>'
        '<option value="paper">paper</option><option value="dark">dark</option></select>\n'
        '<select id="export-plate-density" class="field-select" aria-label="Plate density">'
        '<option value="dossier" selected>dossier</option><option value="compact">compact</option></select>\n'
        "</div>\n"
        '<div class="form-row" style="margin-block-start:0.2rem;">\n'
        '<a class="btn is-sm btn-indigo is-mono" data-export-kind="plate-svg" target="_blank" rel="noopener">SVG</a>\n'
        '<a class="btn is-sm btn-indigo is-mono" data-export-kind="plate-png" target="_blank" rel="noopener">PNG</a>\n'
        '<a class="btn is-sm btn-indigo is-mono" data-export-kind="plate-pdf" target="_blank" rel="noopener">PDF</a>\n'
        "</div>\n"
        '<details class="wb-details">\n'
        "<summary>Media &amp; Legacy Exports (--video MP4, --legacy-mpl)</summary>\n"
        '<div class="export-grid" style="margin-block-start:0.45rem;">\n'
        '<a class="btn is-sm is-mono" data-export-kind="video" target="_blank" rel="noopener">Walkthrough MP4</a>\n'
        '<a class="btn is-sm is-mono" data-export-kind="legacy-mpl" target="_blank" rel="noopener">Legacy MPL PNG</a>\n'
        '<a class="btn is-sm is-mono" data-export-kind="html-observatory" target="_blank" rel="noopener">HTML · Observatory</a>\n'
        "</div>\n"
        "</details>\n"
        "</div>\n"
        # Instrumentation & Visual Justification Drawer (Progressive Exposure)
        '<details id="inspect-rationale-box" class="wb-details-box" style="margin-block-end:0.65rem;">\n'
        '<summary id="inspect-rationale-summary">Instrumentation &amp; Visual Justification · Why This Representation?</summary>\n'
        '<div id="inspect-rationale-body" class="rationale-wrap"></div>\n'
        "</details>\n"
        # Live Counterfactual Shortcut Drawer
        '<details class="wb-details-box" style="margin-block-end:0.65rem;">\n'
        "<summary>Counterfactual Steering Simulator (--style shortcut · live centroid-blending diff on read-only Z.npz)</summary>\n"
        '<div class="shortcut-grid">\n'
        "<div>\n"
        '<label class="field-label" for="shortcut-alpha-slider">Blend Strength α: <strong id="shortcut-alpha-val">0.35</strong></label>\n'
        '<input id="shortcut-alpha-slider" type="range" min="0.05" max="0.90" step="0.05" value="0.35" style="inline-size:100%;" />\n'
        '<label class="field-label" for="shortcut-round-slider">Intervention Onset Round: <strong id="shortcut-round-val">R3</strong></label>\n'
        '<input id="shortcut-round-slider" type="range" min="2" max="10" step="1" value="3" style="inline-size:100%;" />\n'
        '<div class="form-row"><button type="button" id="btn-run-shortcut" class="btn is-sm btn-sienna">Simulate Steering</button></div>\n'
        '<div id="shortcut-metrics-strip" class="telemetry-strip"></div>\n'
        "</div>\n"
        '<div class="svg-plate-host" id="shortcut-svg-host"><p class="section-meta">Adjust α and onset round, then click Simulate Steering to compare baseline vs. centroid-blended contraction.</p></div>\n'
        "</div>\n"
        "</details>\n"
        '<div id="inspect-stage-host" class="stage-frame-wrap">\n'
        '<div class="stage-empty">\n'
        "<h3>No active deliberation loaded</h3>\n"
        '<p class="wb-prose" style="margin-inline:auto;">Select any transcript from <strong>01 · Corpus &amp; Ingest</strong> or click <strong>▶ Run Demo</strong> to inspect it inline across 3D Journey, 2D Folio, Observatory, and Monograph surfaces.</p>\n'
        "</div>\n"
        "</div>\n"
        "</div>\n"
        "</div>\n"
        # ---- PANEL 03: COMPARE (A/B & MATRIX) ----
        '<div id="panel-compare" class="wb-tabpanel" role="tabpanel" aria-labelledby="tab-compare" data-wb-panel="compare" hidden="until-found">\n'
        '<div class="wb-panel-body">\n'
        '<div class="section-head">\n'
        '<h2 class="section-title">03 · Comparative Analysis Workbench</h2>\n'
        '<span class="section-meta">Side-by-side A/B Diff · Same-Trace Config Sweep · Synced Round Step-Through · Multi-Run Matrix</span>\n'
        "</div>\n"
        '<details class="wb-details-box" style="margin-block-end:0.85rem;">\n'
        "<summary>Why Controlled Comparative A/B Diffing &amp; K-Channels? (Epistemic Rationale &amp; Blind Spots)</summary>\n"
        '<div class="rationale-grid" style="margin-block-start:0.55rem;">\n'
        '<div class="rationale-cell"><strong>Mathematical Invariant</strong>'
        "<p>Backbone-invariant centered effective channels (<code>ΔK*_delta</code>), matched spectral decay (<code>Δ|λ₂|</code>, "
        "<code>ΔT_cert</code>, <code>ΔT_CK</code>), RMS spread <code>D(t)</code>, and synchronized round-indexed lens states "
        "across two traces, two configs on the same trace, or any two pinned runs.</p></div>\n"
        '<div class="rationale-cell"><strong>Why This Representation?</strong>'
        "<p>Raw uncentered <code>K*</code> shifts with embedding cone anisotropy and cast size <code>N</code>. Pairing centered "
        "<code>K*_delta</code> with explicit Epistemic Guards, aligned trajectory overlays, and lockstep 27-lens scrubbing "
        "separates genuine dynamical divergence from encoder or cast-size artifacts.</p></div>\n"
        '<div class="rationale-cell"><strong>Author Validation Check</strong>'
        "<p>Run <strong>Same Trace · Two Configs</strong> (e.g., <code>hybrid/minilm</code> vs. <code>tfidf</code> or "
        "<code>adaptive</code> vs. <code>fixed</code>) and confirm Tier-1 trajectories track together while Epistemic Guards "
        "surface whenever cast sizes or encoders differ.</p></div>\n"
        '<div class="rationale-cell"><strong>Known Blind Spots</strong>'
        "<p>Cross-trace comparisons across unequal cast sizes (<code>N_A ≠ N_B</code>) or horizon lengths (<code>T_A ≠ T_B</code>) "
        "require reading <code>K*/N_active</code> and checking the Epistemic Guards strip before attributing deltas to consensus skill.</p></div>\n"
        "</div>\n"
        "</details>\n"
        '<div class="console-panel" style="margin-block-end:0.9rem;">\n'
        '<div class="cli-quick-row">\n'
        '<div class="cli-field"><label for="compare-mode">Comparison Mode</label>'
        '<select id="compare-mode" class="field-select">'
        '<option value="two_traces" selected>Two Corpus Traces (A vs. B)</option>'
        '<option value="same_trace">Same Trace · Two Configs (Encoder / Backbone / Threshold)</option>'
        '<option value="pinned">Pinned Session Runs (Run A vs. Run B)</option>'
        "</select></div>\n"
        '<div class="cli-field"><label for="compare-exclude">--exclude-speakers (optional)</label>'
        '<input id="compare-exclude" class="field-input" type="text" placeholder="e.g., Jim Lehrer, Moderator" /></div>\n'
        '<div class="cli-field"><label for="compare-label-a">--label-a (optional)</label>'
        '<input id="compare-label-a" class="field-input" type="text" placeholder="Baseline A" /></div>\n'
        '<div class="cli-field"><label for="compare-label-b">--label-b (optional)</label>'
        '<input id="compare-label-b" class="field-input" type="text" placeholder="Variant B" /></div>\n'
        "</div>\n"
        '<div id="cmp-box-two-traces" class="cli-quick-row">\n'
        f'<div class="cli-field"><label for="compare-trace-a">Baseline Trace (Run A)</label><select id="compare-trace-a" class="field-select">{trace_options}</select></div>\n'
        f'<div class="cli-field"><label for="compare-trace-b">Comparison Trace (Run B)</label><select id="compare-trace-b" class="field-select">{second_trace_options}</select></div>\n'
        "</div>\n"
        '<div id="cmp-box-same-trace" hidden>\n'
        f'<div class="cli-field" style="margin-block-end:0.5rem;"><label for="compare-same-trace">Target Transcript</label><select id="compare-same-trace" class="field-select">{trace_options}</select></div>\n'
        '<div class="console-grid">\n'
        '<div class="cmp-pane is-a">\n'
        '<div class="cmp-pane-head"><strong>Config A (Baseline)</strong></div>\n'
        '<div class="cli-quick-row">\n'
        '<div class="cli-field"><label for="cmp-cfg-a-encoder">Encoder</label><select id="cmp-cfg-a-encoder" class="field-select"><option value="tfidf">tfidf</option><option value="dense">dense</option><option value="hybrid" selected>hybrid</option></select></div>\n'
        f'<div class="cli-field"><label for="cmp-cfg-a-backbone">Backbone</label><select id="cmp-cfg-a-backbone" class="field-select">{backbone_options}</select></div>\n'
        '<div class="cli-field"><label for="cmp-cfg-a-threshold">Threshold</label><select id="cmp-cfg-a-threshold" class="field-select"><option value="adaptive" selected>adaptive</option><option value="fixed">fixed</option></select></div>\n'
        '<div class="cli-field"><label for="cmp-cfg-a-prop">Proposition</label><input id="cmp-cfg-a-prop" class="field-input" type="text" placeholder="auto" /></div>\n'
        "</div></div>\n"
        '<div class="cmp-pane is-b">\n'
        '<div class="cmp-pane-head"><strong>Config B (Treatment)</strong></div>\n'
        '<div class="cli-quick-row">\n'
        '<div class="cli-field"><label for="cmp-cfg-b-encoder">Encoder</label><select id="cmp-cfg-b-encoder" class="field-select"><option value="tfidf" selected>tfidf</option><option value="dense">dense</option><option value="hybrid">hybrid</option></select></div>\n'
        f'<div class="cli-field"><label for="cmp-cfg-b-backbone">Backbone</label><select id="cmp-cfg-b-backbone" class="field-select">{backbone_options_alt}</select></div>\n'
        '<div class="cli-field"><label for="cmp-cfg-b-threshold">Threshold</label><select id="cmp-cfg-b-threshold" class="field-select"><option value="adaptive" selected>adaptive</option><option value="fixed">fixed</option></select></div>\n'
        '<div class="cli-field"><label for="cmp-cfg-b-prop">Proposition</label><input id="cmp-cfg-b-prop" class="field-input" type="text" placeholder="auto" /></div>\n'
        "</div></div>\n"
        "</div>\n"
        "</div>\n"
        '<div id="cmp-box-pinned" class="cli-quick-row" hidden>\n'
        '<div class="cli-field"><label for="compare-pinned-a">Pinned Run A</label><select id="compare-pinned-a" class="field-select"></select></div>\n'
        '<div class="cli-field"><label for="compare-pinned-b">Pinned Run B</label><select id="compare-pinned-b" class="field-select"></select></div>\n'
        "</div>\n"
        '<div class="form-row">\n'
        '<button type="button" id="btn-run-compare" class="btn btn-sienna">Run Comparative Analysis</button>\n'
        "</div>\n"
        "</div>\n"
        '<div id="compare-result-box"></div>\n'
        # Layer 2: Synced Visual Diff
        '<section id="compare-visual-diff-section" class="console-panel" style="margin-block-end:0.95rem;" hidden>\n'
        '<div class="stage-toolbar" style="margin-block-end:0.45rem;">\n'
        '<div class="stage-toolbar-group">\n'
        "<strong>Synced Visual Diff</strong>\n"
        '<button type="button" class="btn is-sm" data-cmp-view="lenses" aria-pressed="true">Synced SVG Lenses</button>\n'
        '<button type="button" class="btn is-sm" data-cmp-view="journey" aria-pressed="false">Dual 3D Journey</button>\n'
        '<button type="button" class="btn is-sm" data-cmp-view="folio" aria-pressed="false">Dual 2D Folio</button>\n'
        "</div>\n"
        '<div class="stage-toolbar-group">\n'
        '<label for="cmp-lens-select" class="section-meta">Lens:</label>\n'
        f'<select id="cmp-lens-select" class="field-select" style="inline-size:auto;">{style_options}</select>\n'
        "</div>\n"
        "</div>\n"
        '<div class="scrubber-bar">\n'
        '<button type="button" id="btn-cmp-prev" class="btn is-sm is-mono">◀ Prev</button>\n'
        '<button type="button" id="btn-cmp-play" class="btn is-sm is-mono btn-indigo">▶ Step</button>\n'
        '<button type="button" id="btn-cmp-next" class="btn is-sm is-mono">Next ▶</button>\n'
        '<input id="cmp-round-scrubber" class="scrubber-range" type="range" min="0" max="5" step="1" value="0" aria-label="Synchronized round scrubber" />\n'
        '<span id="cmp-round-label" class="section-meta">Round 1</span>\n'
        "</div>\n"
        '<div id="cmp-lens-rationale-host" style="margin-block-end:0.55rem;"></div>\n'
        '<div id="compare-dual-host"></div>\n'
        "</section>\n"
        # Layer 3: Multi-Run Comparison Matrix
        '<div class="section-head" style="margin-block-start:1.1rem;">\n'
        '<h3 class="section-title" style="font-size:1.08rem;">Multi-Run Session Matrix</h3>\n'
        '<button type="button" id="btn-export-matrix-csv" class="btn is-sm is-mono">Export Matrix CSV</button>\n'
        "</div>\n"
        '<div class="wb-table-wrap" tabindex="0" role="region" aria-labelledby="wb-matrix-caption">\n'
        '<table class="result-table is-responsive">\n'
        '<caption id="wb-matrix-caption">Pinned &amp; analyzed deliberations in this workbench session (click headers to sort)</caption>\n'
        "<thead><tr>\n"
        '<th><button type="button" class="sort-btn" data-matrix-sort="title">Run ↕</button></th>\n'
        "<th>Encoder</th>\n"
        '<th><button type="button" class="sort-btn" data-matrix-sort="lambda_2">|λ₂| ↕</button></th>\n'
        '<th><button type="button" class="sort-btn" data-matrix-sort="t_cert">T_cert ↕</button></th>\n'
        '<th><button type="button" class="sort-btn" data-matrix-sort="t_ck">T_CK ↕</button></th>\n'
        '<th><button type="button" class="sort-btn" data-matrix-sort="k_star">K* ↕</button></th>\n'
        '<th><button type="button" class="sort-btn" data-matrix-sort="spread_final">Spread ↕</button></th>\n'
        '<th><button type="button" class="sort-btn" data-matrix-sort="false_consensus_risk">FCR ↕</button></th>\n'
        "<th>Regime</th>\n"
        "<th>Actions</th>\n"
        "</tr></thead>\n"
        '<tbody id="wb-matrix-tbody"></tbody>\n'
        "</table>\n"
        "</div>\n"
        "</div>\n"
        "</div>\n"
        # ---- PANEL 04: CALIBRATE ----
        '<div id="panel-calibrate" class="wb-tabpanel" role="tabpanel" aria-labelledby="tab-calibrate" data-wb-panel="calibrate" hidden="until-found">\n'
        '<div class="wb-panel-body">\n'
        '<div class="section-head">\n'
        '<h2 class="section-title">04 · Multi-Backbone Calibration &amp; C4 Audit</h2>\n'
        '<span class="section-meta">klens calibrate · Tier-1/2/3 Invariance · LOTO Placebos · C4 Archival Plate</span>\n'
        "</div>\n"
        '<details class="wb-details-box" style="margin-block-end:0.85rem;">\n'
        "<summary>Why Multi-Backbone Calibration &amp; the C4 Plate? (Epistemic Rationale &amp; Blind Spots)</summary>\n"
        '<div class="rationale-grid" style="margin-block-start:0.55rem;">\n'
        '<div class="rationale-cell"><strong>Mathematical Invariant</strong>'
        "<p>3-way applicability conservation (<code>computed_active + not_applicable + sparse_zero == M</code>), "
        "Tier-1 (4 cross-backbone pure-dense + 3 within-backbone hybrid) vs. Tier-2/3 Spearman invariance, "
        "and LOTO global cone-centered causal placebo bounds (<code>fwd − rev</code> vs. <code>fwd − cross_placebo</code>).</p></div>\n"
        '<div class="rationale-cell"><strong>Why This Representation?</strong>'
        "<p>Single-backbone numbers hide embedding cone anisotropy, silent-mask floor effects (<code>RANDOM_NULL</code>), "
        "and Simpson's Paradox in pooled lag-echo curves. The C4 plate pairs cross-backbone invariance tiers with "
        "adaptive vs. fixed calibration strips so fragile descriptors are explicitly demoted.</p></div>\n"
        '<div class="rationale-cell"><strong>Author Validation Check</strong>'
        "<p>Select 2+ backbones (e.g., <code>minilm</code> + <code>bge-base</code>) and confirm Tier-1 descriptors hold "
        "while any structurally undefined descriptor (e.g., <code>bridge_score</code> on 1-faction traces) is hatched <code>n/a</code> "
        "rather than silently zeroed.</p></div>\n"
        '<div class="rationale-cell"><strong>Known Blind Spots</strong>'
        "<p><code>--no-hybrid</code> skips DeBERTa NLI stance pairs (fast dense/lexical check only); small <code>--max-traces</code> "
        "samples have wider Spearman variance than the full 975-trace corpus benchmark.</p></div>\n"
        "</div>\n"
        "</details>\n"
        '<div class="console-panel" style="margin-block-end:0.9rem;">\n'
        '<div class="cli-quick-row">\n'
        '<div class="cli-field"><label for="cal-corpus-dir">Corpus Directory</label>'
        '<input id="cal-corpus-dir" class="field-input" type="text" value="samples" /></div>\n'
        '<div class="cli-field"><label for="cal-max-traces">--max-traces</label>'
        '<input id="cal-max-traces" class="field-input" type="number" min="1" max="200" value="4" /></div>\n'
        "</div>\n"
        '<span class="field-label">Backbones (--backbones · select 2+ for cross-backbone dense agreement)</span>\n'
        f'<div class="backbone-picker">{cal_backbone_pills}</div>\n'
        '<details class="wb-details">\n'
        "<summary>Advanced Calibration Options (--precision, --no-hybrid, --no-placebos)</summary>\n"
        '<div class="cli-config-grid">\n'
        '<div class="cli-field"><label for="cal-precision">--precision</label>'
        '<select id="cal-precision" class="field-select"><option value="int8" selected>int8</option><option value="fp32">fp32</option></select></div>\n'
        '<div class="cli-field" style="justify-content:flex-end;"><label style="display:flex;align-items:center;gap:0.35rem;cursor:pointer;"><input id="cal-no-hybrid" type="checkbox" checked /> --no-hybrid</label></div>\n'
        '<div class="cli-field" style="justify-content:flex-end;"><label style="display:flex;align-items:center;gap:0.35rem;cursor:pointer;"><input id="cal-no-placebos" type="checkbox" /> --no-placebos</label></div>\n'
        "</div>\n"
        "</details>\n"
        '<div class="form-row">\n'
        '<button type="button" id="btn-run-calibrate" class="btn btn-indigo">Run Calibration &amp; Render C4 Plate</button>\n'
        "</div>\n"
        "</div>\n"
        '<div id="calibrate-result-box"></div>\n'
        "</div>\n"
        "</div>\n"
        # ---- PANEL 05: REPLICATE & LINEAGE ----
        '<div id="panel-replicate" class="wb-tabpanel" role="tabpanel" aria-labelledby="tab-replicate" data-wb-panel="replicate" hidden="until-found">\n'
        '<div class="wb-panel-body">\n'
        '<div class="section-head">\n'
        '<h2 class="section-title">05 · 14-Paper Replications, Lineages &amp; References</h2>\n'
        '<div style="display:flex;flex-wrap:wrap;gap:0.38rem;align-items:center;">\n'
        f'<span id="papers-count-meta" class="section-meta">{len(papers)} primary papers</span>\n'
        '<button type="button" id="btn-open-origin-monograph" class="btn is-sm btn-ochre">Origin Monograph</button>\n'
        '<button type="button" id="btn-replicate-all" class="btn is-sm btn-sienna is-mono">Replicate All (14)</button>\n'
        '<button type="button" class="btn is-sm is-mono" data-copy-refs="bibtex">BibTeX</button>\n'
        '<button type="button" class="btn is-sm is-mono" data-copy-refs="markdown">Markdown</button>\n'
        '<button type="button" class="btn is-sm is-mono" data-copy-refs="json">JSON</button>\n'
        '<button type="button" class="btn is-sm is-mono" data-copy-refs="table">Table</button>\n'
        "</div>\n"
        "</div>\n"
        '<div class="cli-quick-row" style="margin-block-end:0.65rem;">\n'
        f'<div class="cli-field"><label for="ref-filter-module">Filter by Module (--module)</label><select id="ref-filter-module" class="field-select">{module_options}</select></div>\n'
        f'<div class="cli-field"><label for="ref-filter-lens">Filter by Lens (--lens)</label><select id="ref-filter-lens" class="field-select">{lens_filter_options}</select></div>\n'
        "</div>\n"
        '<details class="wb-details-box">\n'
        "<summary>Replication &amp; Monograph Options (--mode fast|active_source|full, custom --input, --with-receipt)</summary>\n"
        '<div class="cli-config-grid">\n'
        '<div class="cli-field"><label for="rep-mode-select">--mode</label>'
        '<select id="rep-mode-select" class="field-select">'
        '<option value="fast" selected>fast (canonical dataset)</option>'
        '<option value="active_source">active_source (custom transcript)</option>'
        '<option value="full">full (multi-dataset)</option></select></div>\n'
        f'<div class="cli-field"><label for="rep-custom-input">--input (for active_source)</label><select id="rep-custom-input" class="field-select">{trace_options}</select></div>\n'
        '<div class="cli-field" style="justify-content:flex-end;"><label style="display:flex;align-items:center;gap:0.38rem;cursor:pointer;"><input id="rep-with-receipt" type="checkbox" /> --with-receipt (embed in Monograph)</label></div>\n'
        "</div>\n"
        "</details>\n"
        '<div id="replicate-all-status" style="margin-block-end:0.75rem;" hidden></div>\n'
        f'<div class="lineage-rail" aria-label="4 Foundational Lineages">{lineage_cards}</div>\n'
        f'<div class="card-grid">\n{"".join(paper_cards)}\n</div>\n'
        "</div>\n"
        "</div>\n"
        # ---- PANEL 06: LIVE STREAM ----
        '<div id="panel-stream" class="wb-tabpanel" role="tabpanel" aria-labelledby="tab-stream" data-wb-panel="stream" hidden="until-found">\n'
        '<div class="wb-panel-body">\n'
        '<div class="section-head">\n'
        '<h2 class="section-title">06 · Live StreamDelta WebSocket Console</h2>\n'
        '<span class="section-meta">POST /api/v1/streams · WS /api/v1/streams/{id} · Causal &lt;60ms Telemetry</span>\n'
        "</div>\n"
        '<div class="console-grid">\n'
        '<div class="console-panel">\n'
        "<h3>Compose &amp; Stream Live Turns</h3>\n"
        '<label class="field-label" for="stream-title">Session Title</label>\n'
        '<input id="stream-title" class="field-input" type="text" value="Workbench Live Deliberation" />\n'
        '<div class="form-row"><button type="button" id="btn-start-stream" class="btn is-sm btn-sage">Start &amp; Connect WS Stream</button></div>\n'
        '<div class="cli-quick-row">\n'
        '<div class="cli-field"><label for="stream-speaker">Speaker</label><input id="stream-speaker" class="field-input" type="text" value="Alice" /></div>\n'
        '<div class="cli-field"><label for="stream-track">Track</label>'
        '<select id="stream-track" class="field-select">'
        '<option value="character">character</option>'
        '<option value="prose">prose</option>'
        '<option value="event_shock">event_shock</option>'
        '<option value="setting_anchor">setting_anchor</option></select></div>\n'
        "</div>\n"
        '<label class="field-label" for="stream-text">Turn Utterance</label>\n'
        '<textarea id="stream-text" class="field-textarea" placeholder="Enter live turn text..."></textarea>\n'
        '<div class="form-row"><button type="button" id="btn-push-turn" class="btn is-sm btn-sienna">Push Live Turn</button></div>\n'
        '<div id="ws-console-status" class="status-banner" role="status" aria-live="polite" style="margin-block-end:0;">Stream idle.</div>\n'
        "</div>\n"
        '<div class="console-panel">\n'
        "<h3>Live Telemetry, Interventions &amp; Turn Feed</h3>\n"
        '<div id="ws-telemetry-strip" class="telemetry-strip"></div>\n'
        '<div id="ws-intervention-list" class="intervention-list" aria-live="polite"></div>\n'
        '<div id="ws-turn-log" style="margin-block-start:0.65rem;"></div>\n'
        "</div>\n"
        "</div>\n"
        "</div>\n"
        "</div>\n"
        "</main>\n"
        '<footer class="atlas-footer">\n'
        f'<span>KLens · {esc(ATLAS_SCHEMA_VERSION)} · Archival Cotton / Dusk Folio · Four-Ink</span>\n'
        f'<span>{len(transcripts)} transcripts · {len(papers)} papers · {len(lineages)} lineages · Unified Research Workbench</span>\n'
        "</footer>\n"
        "</div>\n"
        f"<script>\nwindow.__KLENS_ATLAS__ = {atlas_json};\nwindow.__KLENS_SERVER_BASE__ = {base_json};\n</script>\n"
        f"<script>\n{_escape_inline_script(wb_js)}\n</script>\n"
        "</body>\n"
        "</html>\n"
    )
