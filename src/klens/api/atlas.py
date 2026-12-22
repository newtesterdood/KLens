from __future__ import annotations

import html
import json
import os
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from klens.references import PRIMARY_PAPERS
from klens.ui_bundle import _escape_inline_json, _escape_inline_script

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
    max_files: int = 30,
) -> Dict[str, Any]:
    resolved_dir = _resolve_corpus_dir(corpus_dir)
    transcripts: List[Dict[str, Any]] = []

    if resolved_dir.is_dir():
        candidates = sorted(
            p
            for p in resolved_dir.iterdir()
            if p.is_file() and p.suffix.lower() in {".json", ".jsonl"}
        )
        for path in candidates[: max(0, int(max_files))]:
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
                "primary_lenses": list(paper.primary_lenses),
                "primary_panels": list(paper.primary_panels),
                "key_claim": paper.key_claim,
                "epistemic_guard": paper.epistemic_guard,
            }
        )

    return {
        "schema_version": ATLAS_SCHEMA_VERSION,
        "corpus_dir": _display_path(resolved_dir),
        "domains": list(ATLAS_DOMAINS),
        "transcripts": transcripts,
        "papers": papers,
        "counts": {
            "transcripts": len(transcripts),
            "papers": len(papers),
        },
    }


_ATLAS_CSS = """
:root {
  color-scheme: only light;
  --paper: #f5f1e8;
  --plate: #fbf8f2;
  --band: #ece6d8;
  --hover: #e5decb;
  --ink: #1e1b18;
  --ink-soft: #4e473e;
  --ink-muted: #675f54;
  --rule: rgba(30, 27, 24, 0.14);
  --rule-strong: rgba(30, 27, 24, 0.30);

  --indigo: #2f4562;
  --indigo-soft: rgba(47, 69, 98, 0.11);
  --sienna: #973b1f;
  --sienna-soft: rgba(151, 59, 31, 0.12);
  --sage: #2e6d56;
  --sage-soft: rgba(46, 109, 86, 0.12);
  --ochre: #80540d;
  --ochre-soft: rgba(128, 84, 13, 0.13);
  --on-ink: #fbf8f2;

  --font-serif: 'Newsreader', Georgia, serif;
  --font-sans: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}

[data-atlas-theme="dusk"] {
  color-scheme: only dark;
  --paper: #151412;
  --plate: #1c1a17;
  --band: #23201c;
  --hover: #2d2924;
  --ink: #ebe5d8;
  --ink-soft: #bdb4a5;
  --ink-muted: #938a7c;
  --rule: rgba(235, 229, 216, 0.13);
  --rule-strong: rgba(235, 229, 216, 0.28);

  --indigo: #88a8cf;
  --indigo-soft: rgba(136, 168, 207, 0.16);
  --sienna: #eb8567;
  --sienna-soft: rgba(235, 133, 103, 0.17);
  --sage: #73ba9f;
  --sage-soft: rgba(115, 186, 159, 0.16);
  --ochre: #e3af54;
  --ochre-soft: rgba(227, 175, 84, 0.16);
  --on-ink: #151412;
}

*, *::before, *::after { box-sizing: border-box; }

html {
  background: var(--paper);
  color: var(--ink);
  font-family: var(--font-sans);
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
}

body {
  margin: 0;
  min-block-size: 100dvh;
  background: var(--paper);
  color: var(--ink);
  accent-color: var(--sienna);
}

.visually-hidden:where(:not(:focus-within, :active)) {
  position: absolute !important;
  clip-path: inset(50%) !important;
  overflow: hidden !important;
  inline-size: 1px !important;
  block-size: 1px !important;
  margin: -1px !important;
  padding: 0 !important;
  border: 0 !important;
  white-space: nowrap !important;
}

.skip-link:focus {
  position: fixed;
  inset-block-start: 0.75rem;
  inset-inline-start: 0.75rem;
  z-index: 9999;
  padding: 0.5rem 0.9rem;
  background: var(--ink);
  color: var(--on-ink);
  font: 500 0.84rem/1.2 var(--font-sans);
  text-decoration: none;
}

:where(a, button, input, textarea, select, summary):focus-visible {
  outline: 2px solid var(--sienna);
  outline-offset: 2px;
}

.atlas-shell {
  max-inline-size: 1440px;
  margin-inline: auto;
  padding-inline: clamp(1rem, 2.5vw, 2.25rem);
  padding-block: 1rem 3.5rem;
}

.atlas-mast {
  border-block-start: 2px solid var(--ink);
  border-block-end: 1px solid var(--rule-strong);
  padding-block: 0.95rem 1.1rem;
  margin-block-end: 1.25rem;
}

.mast-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.65rem;
  margin-block-end: 0.5rem;
}

.brand-row {
  display: inline-flex;
  align-items: center;
  gap: 0.55rem;
}

.reg-mark {
  display: grid;
  grid-template-columns: 6px 6px;
  gap: 2.5px;
}

.reg-dot {
  inline-size: 6px;
  block-size: 6px;
  border-radius: 50%;
}

.kicker {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 500;
  color: var(--ink-soft);
}

.mast-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.45rem;
}

.live-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.38rem;
  padding: 0.22rem 0.6rem;
  background: var(--sage-soft);
  border: 1px solid var(--sage);
  color: var(--sage);
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-variant-numeric: tabular-nums;
}

.live-dot {
  inline-size: 7px;
  block-size: 7px;
  border-radius: 50%;
  background: var(--sage);
}

.mast-title {
  margin: 0 0 0.25rem;
  font-family: var(--font-serif);
  font-size: clamp(1.6rem, 2.4vw, 2.25rem);
  font-weight: 500;
  letter-spacing: -0.02em;
  color: var(--ink);
  line-height: 1.18;
  text-wrap: balance;
}

.mast-subtitle {
  margin: 0 0 0.9rem;
  font-size: 0.92rem;
  color: var(--ink-soft);
  max-inline-size: 80ch;
  text-wrap: pretty;
}

.section-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  align-items: center;
}

.nav-pill {
  display: inline-flex;
  align-items: center;
  min-block-size: 32px;
  padding: 0.3rem 0.72rem;
  border: 1px solid var(--rule-strong);
  background: var(--plate);
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 0.75rem;
  text-decoration: none;
}

.nav-pill:hover {
  background: var(--hover);
  border-color: var(--sienna);
}

/* CLI-first config bar */
.cli-config-plate {
  background: var(--plate);
  border: 1px solid var(--rule-strong);
  padding: 0.85rem 1rem;
  margin-block-end: 1.4rem;
}

.cli-config-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem 1rem;
  margin-block-end: 0.65rem;
}

.cli-config-title {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 1.04rem;
  font-weight: 500;
  color: var(--ink);
}

.cli-config-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 0.55rem 0.75rem;
  margin-block-end: 0.7rem;
}

.cli-field {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.cli-field label {
  font-family: var(--font-mono);
  font-size: 0.69rem;
  color: var(--ink-muted);
}

.cli-cmd-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.48rem 0.7rem;
  background: var(--band);
  border: 1px solid var(--rule);
}

.cli-cmd-text {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--ink);
  word-break: break-all;
  user-select: all;
  flex: 1 1 320px;
}

.atlas-section {
  margin-block-end: 2.3rem;
}

.section-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.65rem 1.25rem;
  border-block-end: 1px solid var(--rule-strong);
  padding-block-end: 0.45rem;
  margin-block-end: 1rem;
}

.section-title {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 1.32rem;
  font-weight: 500;
  color: var(--ink);
}

.section-meta {
  font-family: var(--font-mono);
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
  color: var(--ink-muted);
}

.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-block-end: 1rem;
}

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.32rem;
  min-block-size: 32px;
  min-inline-size: 32px;
  padding: 0.32rem 0.68rem;
  border: 1px solid var(--rule-strong);
  background: var(--plate);
  color: var(--ink);
  font-family: var(--font-sans);
  font-size: 0.79rem;
  font-weight: 500;
  cursor: pointer;
}

.btn.is-mono {
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-variant-numeric: tabular-nums;
}

.btn:hover { background: var(--hover); }

.btn-sienna {
  background: var(--sienna);
  border-color: var(--sienna);
  color: var(--on-ink);
}

.btn-sienna:hover {
  filter: brightness(1.06);
  background: var(--sienna);
}

.btn-sage {
  background: var(--sage-soft);
  border-color: var(--sage);
  color: var(--sage);
}

.btn-indigo {
  background: var(--indigo-soft);
  border-color: var(--indigo);
  color: var(--indigo);
}

.btn-ochre {
  background: var(--ochre-soft);
  border-color: var(--ochre);
  color: var(--ochre);
}

.filter-btn[aria-pressed="true"] {
  background: var(--ink);
  border-color: var(--ink);
  color: var(--on-ink);
}

.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 340px), 1fr));
  gap: 0.9rem;
}

.atlas-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 0.62rem;
  padding: 0.92rem 1rem;
  background: var(--plate);
  border: 1px solid var(--rule);
  border-block-start: 2px solid var(--indigo);
}

.atlas-card[hidden] { display: none; }
.atlas-card.is-paper { border-block-start-color: var(--ochre); }

.card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.domain-badge, .venue-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.14rem 0.48rem;
  font-family: var(--font-mono);
  font-size: 0.7rem;
  font-weight: 500;
}

.domain-badge { background: var(--indigo-soft); color: var(--indigo); }
.venue-badge { background: var(--ochre-soft); color: var(--ochre); }

.card-stats {
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--ink-muted);
  font-variant-numeric: tabular-nums;
}

.card-title {
  margin: 0.15rem 0 0;
  font-family: var(--font-serif);
  font-size: 1.05rem;
  font-weight: 500;
  line-height: 1.3;
  color: var(--ink);
}

.card-quote {
  margin: 0;
  padding: 0.45rem 0.65rem;
  background: var(--band);
  border-inline-start: 2px solid var(--rule-strong);
  font-size: 0.83rem;
  color: var(--ink-soft);
}

.card-guard {
  margin: 0;
  padding: 0.48rem 0.65rem;
  background: var(--ochre-soft);
  border-inline-start: 2px solid var(--ochre);
  font-size: 0.8rem;
  color: var(--ink);
}

.card-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  margin-block-start: auto;
}

.receipt-inline {
  padding: 0.48rem 0.65rem;
  background: var(--sage-soft);
  border: 1px solid var(--sage);
  font-family: var(--font-mono);
  font-size: 0.73rem;
  color: var(--ink);
}

.receipt-inline.is-fail {
  background: var(--sienna-soft);
  border-color: var(--sienna);
}

.console-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 420px), 1fr));
  gap: 1.05rem;
}

.console-panel {
  padding: 1rem 1.08rem;
  background: var(--plate);
  border: 1px solid var(--rule-strong);
}

.console-panel h3 {
  margin: 0 0 0.55rem;
  font-family: var(--font-serif);
  font-size: 1.08rem;
  font-weight: 500;
  color: var(--ink);
}

.field-label {
  display: block;
  margin-block: 0.5rem 0.22rem;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  color: var(--ink-soft);
}

.field-input, .field-textarea, .field-select {
  inline-size: 100%;
  min-block-size: 32px;
  padding: 0.4rem 0.58rem;
  border: 1px solid var(--rule-strong);
  background: var(--paper);
  color: var(--ink);
  font-family: var(--font-mono);
  font-size: 0.78rem;
}

.field-textarea {
  min-block-size: 120px;
  resize: vertical;
}

.form-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-block-start: 0.7rem;
}

.status-banner {
  margin-block: 0.7rem;
  padding: 0.48rem 0.7rem;
  background: var(--band);
  border-inline-start: 3px solid var(--indigo);
  font-size: 0.81rem;
  color: var(--ink);
}

.telemetry-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-block-start: 0.7rem;
}

.telemetry-pill {
  padding: 0.22rem 0.52rem;
  background: var(--band);
  border: 1px solid var(--rule);
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-variant-numeric: tabular-nums;
}

.result-table {
  inline-size: 100%;
  border-collapse: collapse;
  margin-block-start: 0.7rem;
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-variant-numeric: tabular-nums;
}

.result-table th, .result-table td {
  padding: 0.35rem 0.45rem;
  border-bottom: 1px solid var(--rule);
  text-align: left;
}

.result-table th { color: var(--ink-muted); font-weight: 500; }

.intervention-list {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  margin-block-start: 0.7rem;
}

.intervention-card {
  padding: 0.55rem 0.7rem;
  background: var(--sienna-soft);
  border: 1px solid var(--sienna);
  border-inline-start: 3px solid var(--sienna);
  font-size: 0.8rem;
}

.intervention-card strong { display: block; color: var(--sienna); margin-block-end: 0.18rem; }

.atlas-footer {
  border-block-start: 1px solid var(--rule-strong);
  padding-block-start: 0.85rem;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.5rem;
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--ink-muted);
}

@media (prefers-reduced-motion: no-preference) {
  .btn, .nav-pill {
    transition: background-color 180ms cubic-bezier(0.22, 1, 0.36, 1),
      border-color 180ms cubic-bezier(0.22, 1, 0.36, 1),
      color 180ms cubic-bezier(0.22, 1, 0.36, 1);
  }
}

@media (pointer: coarse) {
  .btn, .nav-pill { min-block-size: 38px; }
}

@media (forced-colors: active) {
  .atlas-card, .console-panel, .cli-config-plate, .btn {
    border: 1px solid CanvasText;
  }
}
"""

_ATLAS_JS = r"""
(() => {
  const ATLAS = window.__KLENS_ATLAS__ || {};
  const API_BASE = window.__KLENS_SERVER_BASE__ || "";
  const statusEl = document.getElementById("atlas-action-status");
  const rootEl = document.documentElement;
  let lastTranscriptPath = (ATLAS.transcripts && ATLAS.transcripts[0] && ATLAS.transcripts[0].path) || "samples/debate_bush_clinton_perot_1992.json";

  function setStatus(msg) {
    if (statusEl) statusEl.textContent = msg;
  }

  // Theme toggle
  const themeBtn = document.getElementById("atlas-theme-btn");
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const dusk = rootEl.dataset.atlasTheme === "dusk";
      rootEl.dataset.atlasTheme = dusk ? "daylight" : "dusk";
      themeBtn.setAttribute("aria-pressed", dusk ? "false" : "true");
      themeBtn.textContent = dusk ? "☾ Dusk" : "☀ Daylight";
      const uiThemeSel = document.getElementById("cfg-ui-theme");
      if (uiThemeSel) uiThemeSel.value = dusk ? "daylight" : "dusk";
      syncCliPreview();
    });
  }

  function readCliConfig() {
    const val = (id, fb) => {
      const el = document.getElementById(id);
      return el ? el.value : fb;
    };
    const chk = (id) => {
      const el = document.getElementById(id);
      return Boolean(el && el.checked);
    };
    const maxSpkRaw = String(val("cfg-max-speakers", "")).trim();
    return {
      encoder_mode: val("cfg-encoder", "hybrid"),
      backbone: val("cfg-backbone", "minilm"),
      precision: val("cfg-precision", "int8"),
      threshold_mode: val("cfg-threshold", "adaptive"),
      solver: val("cfg-solver", "auto"),
      narrator_mode: val("cfg-narrator", "context_only"),
      max_speakers: maxSpkRaw ? Number(maxSpkRaw) : null,
      hierarchical: chk("cfg-hierarchical"),
      proposition: String(val("cfg-proposition", "")).trim() || null,
      potential_mode: val("cfg-potential-mode", "log"),
      ui_theme: val("cfg-ui-theme", "daylight"),
    };
  }

  function buildSurfaceQuery(cfg) {
    const qs = new URLSearchParams();
    if (cfg.potential_mode && cfg.potential_mode !== "log") qs.set("potential_mode", cfg.potential_mode);
    if (cfg.ui_theme && cfg.ui_theme !== "daylight") qs.set("theme", cfg.ui_theme);
    const s = qs.toString();
    return s ? `?${s}` : "";
  }

  function buildCliCommand(pathArg, surfaceArg) {
    const cfg = readCliConfig();
    const parts = ["klens", "ui", pathArg || lastTranscriptPath];
    if (surfaceArg && surfaceArg !== "journey") parts.push("--surface", surfaceArg);
    if (cfg.encoder_mode !== "hybrid") parts.push("--encoder", cfg.encoder_mode);
    if ((cfg.encoder_mode === "dense" || cfg.encoder_mode === "hybrid") && cfg.backbone !== "minilm") parts.push("--backbone", cfg.backbone);
    if (cfg.precision !== "int8") parts.push("--precision", cfg.precision);
    if (cfg.threshold_mode !== "adaptive") parts.push("--threshold-mode", cfg.threshold_mode);
    if (cfg.solver !== "auto") parts.push("--solver", cfg.solver);
    if (cfg.max_speakers) parts.push("--max-speakers", String(cfg.max_speakers));
    if (cfg.narrator_mode !== "context_only") parts.push("--narrator-mode", cfg.narrator_mode);
    if (cfg.hierarchical) parts.push("--hierarchical");
    if (cfg.proposition && cfg.encoder_mode === "hybrid") parts.push("--proposition", JSON.stringify(cfg.proposition));
    if (cfg.potential_mode !== "log") parts.push("--potential-mode", cfg.potential_mode);
    if (cfg.ui_theme !== "daylight") parts.push("--ui-theme", cfg.ui_theme);
    return parts.join(" ");
  }

  function syncCliPreview() {
    const el = document.getElementById("atlas-cli-preview");
    if (el) el.textContent = buildCliCommand(lastTranscriptPath, "journey");
  }

  document.querySelectorAll("[data-cli-cfg]").forEach((el) => {
    el.addEventListener("change", syncCliPreview);
    el.addEventListener("input", syncCliPreview);
  });

  function copyText(text, btn, defaultLabel) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).catch(() => {});
    }
    if (btn) {
      btn.textContent = "Copied";
      setTimeout(() => { btn.textContent = defaultLabel; }, 1300);
    }
  }

  const copyCliBtn = document.getElementById("btn-copy-atlas-cli");
  if (copyCliBtn) {
    copyCliBtn.addEventListener("click", () => {
      copyText(buildCliCommand(lastTranscriptPath, "journey"), copyCliBtn, "Copy CLI");
    });
  }

  const filterBtns = Array.from(document.querySelectorAll(".filter-btn"));
  const corpusCards = Array.from(document.querySelectorAll(".corpus-card"));
  filterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const domain = btn.getAttribute("data-domain") || "All";
      filterBtns.forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
      let visible = 0;
      corpusCards.forEach((card) => {
        const match = domain === "All" || card.getAttribute("data-domain") === domain;
        card.hidden = !match;
        if (match) visible += 1;
      });
      setStatus(`Showing ${visible} deliberation(s) for domain: ${domain}.`);
    });
  });

  async function postJson(url, payload) {
    const resp = await fetch(API_BASE + url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload || {})
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || data.detail || `HTTP ${resp.status}`);
    return data;
  }

  function resolveSurfaceUrl(res, surfaceKey, cfg) {
    const qs = buildSurfaceQuery(cfg);
    if (surfaceKey === "journey") return res.journey_url + qs;
    if (surfaceKey === "folio") return res.folio_url + qs;
    if (surfaceKey === "workbench") return res.workbench_url;
    if (surfaceKey === "csv") return res.csv_url;
    return res.monograph_url;
  }

  async function openSurface(transcriptPath, surfaceKey, title) {
    lastTranscriptPath = transcriptPath || lastTranscriptPath;
    syncCliPreview();
    const cfg = readCliConfig();
    setStatus(`Analyzing ${transcriptPath} (${cfg.encoder_mode})...`);
    try {
      const res = await postJson("/api/v1/analyses", {
        transcript_path: transcriptPath,
        title: title || undefined,
        encoder_mode: cfg.encoder_mode,
        backbone: cfg.backbone,
        precision: cfg.precision,
        threshold_mode: cfg.threshold_mode,
        solver: cfg.solver,
        narrator_mode: cfg.narrator_mode,
        max_speakers: cfg.max_speakers,
        hierarchical: cfg.hierarchical,
        proposition: cfg.proposition,
      });
      const target = resolveSurfaceUrl(res, surfaceKey, cfg);
      setStatus(`Opened ${surfaceKey} for ${res.analysis_id.slice(0, 16)}.`);
      window.open(API_BASE + target, "_blank", "noopener");
    } catch (err) {
      setStatus(`Analysis error: ${err.message}`);
    }
  }

  document.querySelectorAll("[data-open-surface]").forEach((btn) => {
    btn.addEventListener("click", () => {
      openSurface(
        btn.getAttribute("data-transcript-path"),
        btn.getAttribute("data-open-surface"),
        btn.getAttribute("data-title")
      );
    });
  });

  const demoBtn = document.getElementById("btn-run-demo");
  if (demoBtn) {
    demoBtn.addEventListener("click", async () => {
      const cfg = readCliConfig();
      setStatus("Running 6-agent reference debate demo...");
      try {
        const res = await postJson("/api/v1/demo", {
          encoder_mode: cfg.encoder_mode,
          backbone: cfg.backbone,
          solver: cfg.solver,
          hierarchical: cfg.hierarchical,
        });
        setStatus(`Demo ready (${res.analysis_id.slice(0, 14)}). Opening 3D Journey...`);
        window.open(API_BASE + resolveSurfaceUrl(res, "journey", cfg), "_blank", "noopener");
      } catch (err) {
        setStatus(`Demo error: ${err.message}`);
      }
    });
  }

  // Replications & References (klens replicate / klens references)
  document.querySelectorAll("[data-replicate-paper]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const paperId = btn.getAttribute("data-replicate-paper");
      const targetEl = document.getElementById(`receipt-${paperId}`);
      const cfg = readCliConfig();
      if (targetEl) {
        targetEl.hidden = false;
        targetEl.textContent = "Running replication check...";
      }
      try {
        const rec = await postJson(`/api/v1/replicate/${encodeURIComponent(paperId)}`, {
          mode: "fast",
          encoder_mode: cfg.encoder_mode === "tfidf-300" ? "tfidf" : cfg.encoder_mode,
          backbone: cfg.backbone,
        });
        const passed = rec.checks ? rec.checks.filter((c) => c.passed).length : 0;
        const total = rec.checks ? rec.checks.length : 0;
        if (targetEl) {
          targetEl.className = "receipt-inline" + (rec.passed ? "" : " is-fail");
          targetEl.textContent = `${rec.verdict || (rec.passed ? "PASS" : "FAIL")} · ${passed}/${total} checks · ${rec.elapsed_seconds}s`;
        }
      } catch (err) {
        if (targetEl) {
          targetEl.className = "receipt-inline is-fail";
          targetEl.textContent = `Error: ${err.message}`;
        }
      }
    });
  });

  document.querySelectorAll("[data-copy-refs]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const fmt = btn.getAttribute("data-copy-refs") || "bibtex";
      const orig = btn.textContent;
      try {
        const resp = await fetch(`${API_BASE}/api/v1/references?format=${encodeURIComponent(fmt)}`);
        const text = await resp.text();
        copyText(text, btn, orig);
        setStatus(`Copied 14-paper references (${fmt}).`);
      } catch (err) {
        setStatus(`References error: ${err.message}`);
      }
    });
  });

  // Upload & Diarize (klens run / klens ingest)
  function parseUploadedTurns(rawText) {
    const trimmed = String(rawText || "").trim();
    if (!trimmed) throw new Error("Transcript input is empty.");
    if (trimmed.startsWith("{") || trimmed.startsWith("[")) {
      const parsed = JSON.parse(trimmed);
      if (Array.isArray(parsed)) return { turns: parsed };
      if (parsed && Array.isArray(parsed.turns)) return { turns: parsed.turns, title: parsed.title, domain: parsed.domain };
    }
    const lines = trimmed.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    if (lines.every((l) => l.startsWith("{"))) {
      return { turns: lines.map((l) => JSON.parse(l)) };
    }
    const turns = [];
    lines.forEach((line, idx) => {
      const colon = line.indexOf(":");
      const speaker = colon > 0 ? line.slice(0, colon).trim() : `Speaker_${(idx % 2) + 1}`;
      const text = colon > 0 ? line.slice(colon + 1).trim() : line;
      turns.push({ round: Math.floor(idx / 2) + 1, speaker, text });
    });
    return { turns };
  }

  const fileInput = document.getElementById("atlas-upload-file");
  const uploadText = document.getElementById("atlas-upload-text");
  const uploadTitle = document.getElementById("atlas-upload-title");
  const uploadStatus = document.getElementById("atlas-upload-status");

  if (fileInput && uploadText) {
    fileInput.addEventListener("change", async () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) return;
      uploadText.value = await file.text();
      if (uploadTitle && !uploadTitle.value) uploadTitle.value = file.name.replace(/\.[^.]+$/, "");
      if (uploadStatus) uploadStatus.textContent = `Loaded ${file.name}. Ready to analyze or diarize.`;
    });
  }

  async function submitUploaded(surfaceKey) {
    const cfg = readCliConfig();
    try {
      const parsed = parseUploadedTurns(uploadText ? uploadText.value : "");
      const payload = {
        turns: parsed.turns,
        title: (uploadTitle && uploadTitle.value.trim()) || parsed.title || "Uploaded Deliberation",
        domain: parsed.domain || "dialogue",
        encoder_mode: cfg.encoder_mode,
        backbone: cfg.backbone,
        precision: cfg.precision,
        threshold_mode: cfg.threshold_mode,
        solver: cfg.solver,
        narrator_mode: cfg.narrator_mode,
        max_speakers: cfg.max_speakers,
        hierarchical: cfg.hierarchical,
        proposition: cfg.proposition,
      };
      if (uploadStatus) uploadStatus.textContent = `Running spectral analysis (${cfg.encoder_mode})...`;
      const res = await postJson("/api/v1/analyses", payload);
      const url = resolveSurfaceUrl(res, surfaceKey, cfg);
      if (uploadStatus) uploadStatus.textContent = `Analyzed (${res.analysis_id.slice(0, 14)}). Opening ${surfaceKey}...`;
      window.open(API_BASE + url, "_blank", "noopener");
    } catch (err) {
      if (uploadStatus) uploadStatus.textContent = `Upload error: ${err.message}`;
    }
  }

  const btnOpenJourney = document.getElementById("btn-upload-journey");
  const btnOpenFolio = document.getElementById("btn-upload-folio");
  const btnOpenWb = document.getElementById("btn-upload-workbench");
  const btnOpenMono = document.getElementById("btn-upload-monograph");
  const btnDiarize = document.getElementById("btn-upload-diarize");
  if (btnOpenJourney) btnOpenJourney.addEventListener("click", () => submitUploaded("journey"));
  if (btnOpenFolio) btnOpenFolio.addEventListener("click", () => submitUploaded("folio"));
  if (btnOpenWb) btnOpenWb.addEventListener("click", () => submitUploaded("workbench"));
  if (btnOpenMono) btnOpenMono.addEventListener("click", () => submitUploaded("monograph"));
  if (btnDiarize) {
    btnDiarize.addEventListener("click", async () => {
      const raw = uploadText ? uploadText.value : "";
      if (!raw.trim()) {
        if (uploadStatus) uploadStatus.textContent = "Paste raw prose or script text to diarize.";
        return;
      }
      const cfg = readCliConfig();
      if (uploadStatus) uploadStatus.textContent = "Running 4-track diarizer (klens ingest)...";
      try {
        const res = await postJson("/api/v1/ingest", {
          text: raw,
          title: (uploadTitle && uploadTitle.value.trim()) || "Diarized Narrative",
          backend: "rules",
          narrator_mode: cfg.narrator_mode,
          max_speakers: cfg.max_speakers || 16,
        });
        if (uploadText) uploadText.value = JSON.stringify(res.klens_json, null, 2);
        if (uploadStatus) {
          uploadStatus.textContent = `Diarized ${res.turn_count} turns across ${res.speakers.length} voices · CLI: ${res.cli_command}`;
        }
      } catch (err) {
        if (uploadStatus) uploadStatus.textContent = `Diarize error: ${err.message}`;
      }
    });
  }

  // K-Channels A/B Compare (klens compare)
  const btnCompare = document.getElementById("btn-run-compare");
  const cmpOut = document.getElementById("compare-result-box");
  if (btnCompare && cmpOut) {
    btnCompare.addEventListener("click", async () => {
      const cfg = readCliConfig();
      const traceA = document.getElementById("compare-trace-a").value;
      const traceB = document.getElementById("compare-trace-b").value;
      const excl = document.getElementById("compare-exclude").value;
      cmpOut.innerHTML = '<div class="status-banner">Running K-Channels A/B comparison...</div>';
      try {
        const res = await postJson("/api/v1/compare", {
          trace_a: traceA,
          trace_b: traceB,
          encoder_mode: cfg.encoder_mode,
          backbone: cfg.backbone,
          precision: cfg.precision,
          exclude_speakers: excl,
        });
        const c = res.comparison || {};
        const fmt = (v, d) => (v == null || !Number.isFinite(Number(v)) ? "n/a" : Number(v).toFixed(d == null ? 3 : d));
        cmpOut.innerHTML = `
          <table class="result-table">
            <thead><tr><th>Metric</th><th>Run A (${c.label_a || "A"})</th><th>Run B (${c.label_b || "B"})</th><th>Delta</th></tr></thead>
            <tbody>
              <tr><td>K*_delta (invariant)</td><td>${fmt(c.k_delta_terminal_a)}</td><td>${fmt(c.k_delta_terminal_b)}</td><td>${fmt(c.delta_k_delta_terminal)}</td></tr>
              <tr><td>K*_raw</td><td>${fmt(c.k_raw_terminal_a)}</td><td>${fmt(c.k_raw_terminal_b)}</td><td>${fmt(c.delta_k_raw_terminal)}</td></tr>
              <tr><td>RMS Spread</td><td>${fmt(c.rms_delta_terminal_a)}</td><td>${fmt(c.rms_delta_terminal_b)}</td><td>${fmt(c.delta_rms_delta_terminal)}</td></tr>
              <tr><td>Regime</td><td>${c.regime_a || "—"}</td><td>${c.regime_b || "—"}</td><td>${c.verdict || "—"}</td></tr>
            </tbody>
          </table>
          <div class="status-banner" style="font-family:var(--font-mono);font-size:0.74rem;">CLI: ${res.cli_command}</div>
        `;
      } catch (err) {
        cmpOut.innerHTML = `<div class="receipt-inline is-fail">Compare error: ${err.message}</div>`;
      }
    });
  }

  // Calibration Runner (klens calibrate)
  const btnCal = document.getElementById("btn-run-calibrate");
  const calOut = document.getElementById("calibrate-result-box");
  if (btnCal && calOut) {
    btnCal.addEventListener("click", async () => {
      const corpusDir = document.getElementById("cal-corpus-dir").value.trim() || "samples";
      const backbones = document.getElementById("cal-backbones").value.trim() || "tfidf";
      const maxTraces = Number(document.getElementById("cal-max-traces").value || 4);
      calOut.innerHTML = '<div class="status-banner">Running corpus calibration...</div>';
      try {
        const res = await postJson("/api/v1/calibrate", {
          corpus_dir: corpusDir,
          backbones,
          max_traces: maxTraces,
          no_hybrid: backbones === "tfidf",
        });
        const rep = res.report || {};
        const inv = rep.inventory || {};
        const bbRows = Object.entries(rep.backbones || {}).map(([bb, r]) => {
          const dh = r.dense_vs_hybrid_auto;
          const summary = dh ? `${dh.pass_count_13}/13 (ρ=${dh.mean_rho_13})` : "dense/lexical";
          return `<tr><td>${bb}</td><td>${r.elapsed_s}s</td><td>${summary}</td></tr>`;
        }).join("");
        calOut.innerHTML = `
          <div class="telemetry-strip">
            <span class="telemetry-pill">Loaded: ${inv.loaded || 0}/${inv.attempted || 0}</span>
            <span class="telemetry-pill">Elapsed: ${rep.elapsed_s || 0}s</span>
          </div>
          <table class="result-table"><thead><tr><th>Backbone</th><th>Time</th><th>Consistency</th></tr></thead><tbody>${bbRows}</tbody></table>
          <div class="status-banner" style="font-family:var(--font-mono);font-size:0.74rem;">CLI: ${res.cli_command}</div>
        `;
      } catch (err) {
        calOut.innerHTML = `<div class="receipt-inline is-fail">Calibration error: ${err.message}</div>`;
      }
    });
  }

  // Live WS Console
  let activeWs = null;
  let activeSessionId = null;
  const wsStatus = document.getElementById("ws-console-status");
  const wsMetrics = document.getElementById("ws-telemetry-strip");
  const wsCards = document.getElementById("ws-intervention-list");
  const btnStartWs = document.getElementById("btn-start-stream");
  const btnPushTurn = document.getElementById("btn-push-turn");

  function renderDelta(delta) {
    if (wsMetrics) {
      const pills = [
        `Latency: ${delta.elapsed_ms} ms`,
        `Tier: ${delta.tier}`,
        `Warmup: ${delta.warmup.phase} (R${delta.round_id})`,
        `Spread: ${delta.telemetry.spread}`,
        `Novelty: ${Math.round(delta.telemetry.novelty_rate * 100)}%`,
        `Basins: ${delta.field.basins.length}`
      ];
      wsMetrics.innerHTML = pills.map((p) => `<span class="telemetry-pill">${p}</span>`).join("");
    }
    if (wsCards && Array.isArray(delta.intervention_cards)) {
      delta.intervention_cards.forEach((card) => {
        const div = document.createElement("div");
        div.className = "intervention-card";
        const strong = document.createElement("strong");
        strong.textContent = `${card.title} (${card.paper_id})`;
        const msg = document.createElement("span");
        msg.textContent = `${card.message} Prompt: ${card.recommended_prompt}`;
        div.appendChild(strong);
        div.appendChild(msg);
        wsCards.prepend(div);
      });
    }
  }

  if (btnStartWs) {
    btnStartWs.addEventListener("click", async () => {
      try {
        const session = await postJson("/api/v1/streams", { title: "Atlas Live Stream" });
        activeSessionId = session.session_id;
        const origin = API_BASE ? new URL(API_BASE) : window.location;
        const proto = origin.protocol === "https:" ? "wss:" : "ws:";
        const wsUrl = `${proto}//${origin.host}${session.ws_url}`;
        if (activeWs) activeWs.close();
        activeWs = new WebSocket(wsUrl);
        activeWs.addEventListener("open", () => {
          if (wsStatus) wsStatus.textContent = `Connected to ${session.ws_url} (Session ID: ${activeSessionId})`;
        });
        activeWs.addEventListener("message", (ev) => {
          const delta = JSON.parse(ev.data);
          if (delta && delta.schema_version) renderDelta(delta);
        });
        activeWs.addEventListener("close", () => {
          if (wsStatus) wsStatus.textContent = "Stream socket closed.";
        });
      } catch (err) {
        if (wsStatus) wsStatus.textContent = `Stream setup error: ${err.message}`;
      }
    });
  }

  if (btnPushTurn) {
    btnPushTurn.addEventListener("click", async () => {
      const spk = document.getElementById("stream-speaker").value.trim() || "Alice";
      const track = document.getElementById("stream-track").value;
      const text = document.getElementById("stream-text").value.trim();
      if (!text) return;
      if (activeWs && activeWs.readyState === WebSocket.OPEN) {
        activeWs.send(JSON.stringify({ speaker: spk, text, track }));
        return;
      }
      if (!activeSessionId) {
        const session = await postJson("/api/v1/streams", { title: "Atlas Live Stream" });
        activeSessionId = session.session_id;
      }
      const delta = await postJson(`/api/v1/streams/${activeSessionId}/turns`, { speaker: spk, text, track });
      renderDelta(delta);
    });
  }

  syncCliPreview();
  if (ATLAS.counts) {
    setStatus(`Indexed ${ATLAS.counts.transcripts} transcripts and ${ATLAS.counts.papers} primary papers. Default surface: 3D Journey.`);
  }
})();
"""


def render_atlas_html(atlas: Dict[str, Any], *, server_base: str = "") -> str:
    esc = html.escape
    transcripts: List[Dict[str, Any]] = list(atlas.get("transcripts") or [])
    papers: List[Dict[str, Any]] = list(atlas.get("papers") or [])
    domains: List[str] = list(atlas.get("domains") or ATLAS_DOMAINS)

    domain_buttons = "\n".join(
        f'<button type="button" class="btn filter-btn" data-domain="{esc(dom, quote=True)}" '
        f'aria-pressed="{"true" if dom == "All" else "false"}">{esc(dom)}</button>'
        for dom in domains
    )

    trace_options = "\n".join(
        f'<option value="{esc(str(item.get("path") or ""), quote=True)}">{esc(str(item.get("title") or item.get("id") or ""))}</option>'
        for item in transcripts
    )
    second_trace_options = "\n".join(
        f'<option value="{esc(str(item.get("path") or ""), quote=True)}"{" selected" if idx == 1 else ""}>'
        f'{esc(str(item.get("title") or item.get("id") or ""))}</option>'
        for idx, item in enumerate(transcripts)
    )

    corpus_cards: List[str] = []
    for item in transcripts:
        quote = item.get("preview_quote") or {}
        q_text = str(quote.get("text") or "")
        q_spk = str(quote.get("speaker") or "Speaker")
        t_path = str(item.get("path") or "")
        t_title = str(item.get("title") or item.get("id") or "Transcript")
        t_dom = str(item.get("domain") or "Dialogue")
        corpus_cards.append(
            f'<article class="atlas-card corpus-card" data-domain="{esc(t_dom, quote=True)}">'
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
            f'<button type="button" class="btn btn-sienna" data-open-surface="journey" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Open 3D Journey</button>"
            f'<button type="button" class="btn btn-sage" data-open-surface="folio" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Open Folio</button>"
            f'<button type="button" class="btn" data-open-surface="workbench" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Open Workbench</button>"
            f'<button type="button" class="btn" data-open-surface="monograph" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Monograph</button>"
            f'<button type="button" class="btn is-mono" data-open-surface="csv" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "CSV</button>"
            "</div>"
            "</article>"
        )

    paper_cards: List[str] = []
    for paper in papers:
        pid = str(paper.get("id") or "")
        p_title = str(paper.get("title") or "")
        p_venue = str(paper.get("venue_or_arxiv") or pid)
        p_short = str(paper.get("short") or "")
        p_guard = str(paper.get("epistemic_guard") or "")
        p_dataset = str(paper.get("default_dataset") or "")
        paper_cards.append(
            '<article class="atlas-card is-paper">'
            "<div>"
            '<div class="card-top">'
            f'<span class="venue-badge">{esc(p_venue)}</span>'
            f'<span class="card-stats">{esc(p_short)}</span>'
            "</div>"
            f'<h3 class="card-title">{esc(p_title)}</h3>'
            "</div>"
            f'<p class="card-guard"><strong>Epistemic Guard:</strong> {esc(p_guard)}</p>'
            f'<div id="receipt-{esc(pid, quote=True)}" class="receipt-inline" hidden></div>'
            '<div class="card-actions">'
            f'<button type="button" class="btn btn-sienna" data-open-surface="journey" '
            f'data-transcript-path="{esc(p_dataset, quote=True)}" '
            f'data-title="{esc(p_title, quote=True)}">Open 3D Journey</button>'
            f'<button type="button" class="btn btn-indigo" data-open-surface="monograph" '
            f'data-transcript-path="{esc(p_dataset, quote=True)}" '
            f'data-title="{esc(p_title, quote=True)}">Monograph</button>'
            f'<button type="button" class="btn" data-replicate-paper="{esc(pid, quote=True)}">'
            "Replication Receipt</button>"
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
        "<title>KLens · Act 0 Corpus Atlas &amp; CLI Workbench</title>\n"
        f"<style>\n{_ATLAS_CSS}\n</style>\n"
        "</head>\n"
        "<body>\n"
        '<a href="#atlas-main" class="skip-link visually-hidden">Skip to Corpus Atlas</a>\n'
        '<div class="atlas-shell">\n'
        '<header class="atlas-mast">\n'
        '<div class="mast-top">\n'
        '<div class="brand-row">\n'
        '<span class="reg-mark" aria-hidden="true">'
        '<span class="reg-dot" style="background:var(--indigo);"></span>'
        '<span class="reg-dot" style="background:var(--sienna);"></span>'
        '<span class="reg-dot" style="background:var(--sage);"></span>'
        '<span class="reg-dot" style="background:var(--ochre);"></span>'
        "</span>\n"
        '<span class="kicker">KLens · Act 0 Corpus Atlas</span>\n'
        "</div>\n"
        '<div class="mast-actions">\n'
        '<span class="live-badge"><span class="live-dot" aria-hidden="true"></span>Live Server · &lt;60ms StreamDelta</span>\n'
        '<button type="button" id="btn-run-demo" class="btn btn-ochre is-mono">▶ Run Demo</button>\n'
        '<button type="button" id="atlas-theme-btn" class="btn is-mono" aria-pressed="false">☾ Dusk</button>\n'
        "</div>\n"
        "</div>\n"
        '<h1 class="mast-title">Deliberation Corpus &amp; Scientific Lineage Atlas</h1>\n'
        '<p class="mast-subtitle">Primary UI for KLens with 1:1 CLI parity. Launch any transcript into the '
        "3D Topological Journey Map (default) or 2D Folio Broadsheet, compare K-Channels A/B, diarize raw narratives, "
        "calibrate backbones, verify all 14 foundational papers, or stream live multi-agent turns.</p>\n"
        '<nav class="section-nav" aria-label="Corpus sections">\n'
        '<a class="nav-pill" href="#section-corpus">01 · Corpus</a>\n'
        '<a class="nav-pill" href="#section-console">02 · Upload, Diarize &amp; Live WS</a>\n'
        '<a class="nav-pill" href="#section-compare">03 · Compare &amp; Calibrate</a>\n'
        '<a class="nav-pill" href="#section-papers">04 · 14-Paper Replications &amp; BibTeX</a>\n'
        "</nav>\n"
        "</header>\n"
        '<main id="atlas-main" tabindex="-1">\n'
        '<section class="cli-config-plate" aria-label="CLI-first analysis parameters">\n'
        '<div class="cli-config-head">\n'
        '<h2 class="cli-config-title">CLI-First Run Configuration</h2>\n'
        '<span class="section-meta">Applies to Corpus Cards, Uploads &amp; A/B Compare</span>\n'
        "</div>\n"
        '<div class="cli-config-grid">\n'
        '<div class="cli-field"><label for="cfg-encoder">--encoder</label>'
        '<select id="cfg-encoder" class="field-select" data-cli-cfg>'
        '<option value="hybrid" selected>hybrid (MiniLM+NLI)</option>'
        '<option value="dense">dense (ONNX)</option>'
        '<option value="tfidf">tfidf (fast lexical)</option>'
        '<option value="tfidf-300">tfidf-300</option>'
        "</select></div>\n"
        '<div class="cli-field"><label for="cfg-backbone">--backbone</label>'
        '<select id="cfg-backbone" class="field-select" data-cli-cfg>'
        '<option value="minilm" selected>minilm</option>'
        '<option value="bge-base">bge-base</option>'
        '<option value="e5-base">e5-base</option>'
        '<option value="gte-modernbert">gte-modernbert</option>'
        '<option value="me5-base">me5-base</option>'
        '<option value="pm-mpnet">pm-mpnet</option>'
        '<option value="pm-minilm">pm-minilm</option>'
        "</select></div>\n"
        '<div class="cli-field"><label for="cfg-precision">--precision</label>'
        '<select id="cfg-precision" class="field-select" data-cli-cfg>'
        '<option value="int8" selected>int8</option><option value="fp32">fp32</option></select></div>\n'
        '<div class="cli-field"><label for="cfg-threshold">--threshold-mode</label>'
        '<select id="cfg-threshold" class="field-select" data-cli-cfg>'
        '<option value="adaptive" selected>adaptive</option><option value="fixed">fixed</option></select></div>\n'
        '<div class="cli-field"><label for="cfg-solver">--solver</label>'
        '<select id="cfg-solver" class="field-select" data-cli-cfg>'
        '<option value="auto" selected>auto</option><option value="primal">primal</option><option value="dual">dual</option></select></div>\n'
        '<div class="cli-field"><label for="cfg-potential-mode">--potential-mode</label>'
        '<select id="cfg-potential-mode" class="field-select" data-cli-cfg>'
        '<option value="log" selected>log (Boltzmann)</option><option value="linear">linear</option><option value="absolute">absolute</option></select></div>\n'
        '<div class="cli-field"><label for="cfg-ui-theme">--ui-theme</label>'
        '<select id="cfg-ui-theme" class="field-select" data-cli-cfg>'
        '<option value="daylight" selected>daylight</option><option value="dusk">dusk</option></select></div>\n'
        '<div class="cli-field"><label for="cfg-narrator">--narrator-mode</label>'
        '<select id="cfg-narrator" class="field-select" data-cli-cfg>'
        '<option value="context_only" selected>context_only</option><option value="manifold">manifold</option></select></div>\n'
        '<div class="cli-field"><label for="cfg-max-speakers">--max-speakers</label>'
        '<input id="cfg-max-speakers" class="field-input" type="number" min="2" max="64" placeholder="all" data-cli-cfg /></div>\n'
        '<div class="cli-field"><label for="cfg-proposition">--proposition (NLI)</label>'
        '<input id="cfg-proposition" class="field-input" type="text" placeholder="auto round-1 anchors" data-cli-cfg /></div>\n'
        '<div class="cli-field" style="justify-content:flex-end;">'
        '<label for="cfg-hierarchical" style="display:flex;align-items:center;gap:0.4rem;cursor:pointer;min-block-size:32px;">'
        '<input id="cfg-hierarchical" type="checkbox" data-cli-cfg /> --hierarchical</label></div>\n'
        "</div>\n"
        '<div class="cli-cmd-bar">\n'
        '<code id="atlas-cli-preview" class="cli-cmd-text">klens ui samples/debate_bush_clinton_perot_1992.json</code>\n'
        '<button type="button" id="btn-copy-atlas-cli" class="btn is-mono btn-indigo">Copy CLI</button>\n'
        "</div>\n"
        "</section>\n"
        '<div id="atlas-action-status" class="status-banner" role="status" aria-live="polite">'
        "Ready to launch 3D Journey, Folio, Workbench, Monograph, or live WebSocket stream."
        "</div>\n"
        '<section id="section-corpus" class="atlas-section">\n'
        '<div class="section-head">\n'
        '<h2 class="section-title">01 · Deliberation Corpus</h2>\n'
        f'<span class="section-meta">{len(transcripts)} transcripts indexed</span>\n'
        "</div>\n"
        f'<div class="filter-bar" role="group" aria-label="Filter corpus by domain">\n{domain_buttons}\n</div>\n'
        f'<div class="card-grid">\n{"".join(corpus_cards)}\n</div>\n'
        "</section>\n"
        '<section id="section-console" class="atlas-section">\n'
        '<div class="section-head">\n'
        '<h2 class="section-title">02 · Upload, 4-Track Diarizer (klens ingest) &amp; Live Stream</h2>\n'
        '<span class="section-meta">POST /api/v1/analyses · POST /api/v1/ingest · WS /api/v1/streams/{id}</span>\n'
        "</div>\n"
        '<div class="console-grid">\n'
        '<div class="console-panel">\n'
        "<h3>Upload Transcript or Diarize Narrative</h3>\n"
        '<label class="field-label" for="atlas-upload-file">Choose .json / .jsonl / .txt / .md file</label>\n'
        '<input id="atlas-upload-file" class="field-input" type="file" accept=".json,.jsonl,.txt,.md" />\n'
        '<label class="field-label" for="atlas-upload-title">Deliberation Title</label>\n'
        '<input id="atlas-upload-title" class="field-input" type="text" placeholder="e.g., Policy Review Session" />\n'
        '<label class="field-label" for="atlas-upload-text">Transcript Content (JSON, JSONL, Speaker: text, or raw prose)</label>\n'
        '<textarea id="atlas-upload-text" class="field-textarea"></textarea>\n'
        '<div class="form-row">\n'
        '<button type="button" id="btn-upload-journey" class="btn btn-sienna">Open 3D Journey</button>\n'
        '<button type="button" id="btn-upload-folio" class="btn btn-sage">Analyze in Folio</button>\n'
        '<button type="button" id="btn-upload-diarize" class="btn btn-ochre is-mono">Diarize (ingest)</button>\n'
        '<button type="button" id="btn-upload-workbench" class="btn">Workbench</button>\n'
        '<button type="button" id="btn-upload-monograph" class="btn">Monograph</button>\n'
        "</div>\n"
        '<div id="atlas-upload-status" class="status-banner" role="status" aria-live="polite">Awaiting transcript or narrative input.</div>\n'
        "</div>\n"
        '<div class="console-panel">\n'
        "<h3>Live StreamDelta WebSocket Console</h3>\n"
        '<div class="form-row">\n'
        '<button type="button" id="btn-start-stream" class="btn btn-sage">Start &amp; Connect WS Stream</button>\n'
        "</div>\n"
        '<label class="field-label" for="stream-speaker">Speaker</label>\n'
        '<input id="stream-speaker" class="field-input" type="text" value="Alice" />\n'
        '<label class="field-label" for="stream-track">Track</label>\n'
        '<select id="stream-track" class="field-select">\n'
        '<option value="character">character</option>\n'
        '<option value="prose">prose</option>\n'
        '<option value="event_shock">event_shock</option>\n'
        '<option value="setting_anchor">setting_anchor</option>\n'
        "</select>\n"
        '<label class="field-label" for="stream-text">Turn Utterance</label>\n'
        '<textarea id="stream-text" class="field-textarea" placeholder="Enter live turn text..."></textarea>\n'
        '<div class="form-row">\n'
        '<button type="button" id="btn-push-turn" class="btn btn-sienna">Push Live Turn</button>\n'
        "</div>\n"
        '<div id="ws-console-status" class="status-banner" role="status" aria-live="polite">Stream idle.</div>\n'
        '<div id="ws-telemetry-strip" class="telemetry-strip"></div>\n'
        '<div id="ws-intervention-list" class="intervention-list" aria-live="polite"></div>\n'
        "</div>\n"
        "</div>\n"
        "</section>\n"
        '<section id="section-compare" class="atlas-section">\n'
        '<div class="section-head">\n'
        '<h2 class="section-title">03 · K-Channels A/B Compare &amp; Corpus Calibration</h2>\n'
        '<span class="section-meta">klens compare · klens calibrate</span>\n'
        "</div>\n"
        '<div class="console-grid">\n'
        '<div class="console-panel">\n'
        "<h3>K-Channels A/B Comparison (klens compare)</h3>\n"
        '<label class="field-label" for="compare-trace-a">Baseline Trace (Run A)</label>\n'
        f'<select id="compare-trace-a" class="field-select">{trace_options}</select>\n'
        '<label class="field-label" for="compare-trace-b">Comparison Trace (Run B)</label>\n'
        f'<select id="compare-trace-b" class="field-select">{second_trace_options}</select>\n'
        '<label class="field-label" for="compare-exclude">Exclude Speakers (comma-separated, optional)</label>\n'
        '<input id="compare-exclude" class="field-input" type="text" placeholder="e.g., Jim Lehrer, Moderator" />\n'
        '<div class="form-row">\n'
        '<button type="button" id="btn-run-compare" class="btn btn-indigo">Run A/B Compare</button>\n'
        "</div>\n"
        '<div id="compare-result-box"></div>\n'
        "</div>\n"
        '<div class="console-panel">\n'
        "<h3>Multi-Backbone Calibration (klens calibrate)</h3>\n"
        '<label class="field-label" for="cal-corpus-dir">Corpus Directory</label>\n'
        '<input id="cal-corpus-dir" class="field-input" type="text" value="samples" />\n'
        '<label class="field-label" for="cal-backbones">Backbones (comma-separated)</label>\n'
        '<input id="cal-backbones" class="field-input" type="text" value="tfidf" />\n'
        '<label class="field-label" for="cal-max-traces">Max Traces Cap</label>\n'
        '<input id="cal-max-traces" class="field-input" type="number" min="1" max="50" value="4" />\n'
        '<div class="form-row">\n'
        '<button type="button" id="btn-run-calibrate" class="btn btn-indigo">Run Calibration</button>\n'
        "</div>\n"
        '<div id="calibrate-result-box"></div>\n'
        "</div>\n"
        "</div>\n"
        "</section>\n"
        '<section id="section-papers" class="atlas-section">\n'
        '<div class="section-head">\n'
        '<h2 class="section-title">04 · 14-Paper Replications &amp; Reference Exports</h2>\n'
        '<div style="display:flex;flex-wrap:wrap;gap:0.4rem;align-items:center;">\n'
        f'<span class="section-meta">{len(papers)} primary papers</span>\n'
        '<button type="button" class="btn is-mono" data-copy-refs="bibtex">Copy BibTeX</button>\n'
        '<button type="button" class="btn is-mono" data-copy-refs="markdown">Copy Markdown</button>\n'
        '<button type="button" class="btn is-mono" data-copy-refs="json">Copy JSON</button>\n'
        "</div>\n"
        "</div>\n"
        f'<div class="card-grid">\n{"".join(paper_cards)}\n</div>\n'
        "</section>\n"
        "</main>\n"
        '<footer class="atlas-footer">\n'
        f'<span>KLens · {esc(ATLAS_SCHEMA_VERSION)} · Archival Cotton / Four-Ink</span>\n'
        f'<span>{len(transcripts)} transcripts · {len(papers)} papers · 3D Journey primary · 1:1 CLI parity</span>\n'
        "</footer>\n"
        "</div>\n"
        f"<script>\nwindow.__KLENS_ATLAS__ = {atlas_json};\nwindow.__KLENS_SERVER_BASE__ = {base_json};\n</script>\n"
        f"<script>\n{_escape_inline_script(_ATLAS_JS)}\n</script>\n"
        "</body>\n"
        "</html>\n"
    )
