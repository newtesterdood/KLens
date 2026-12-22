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
  --paper: #FBF9F5;
  --strata: #FFFFFF;
  --strata-warm: #F5F1E8;
  --ink-strong: #1C1B19;
  --ink: #3B3833;
  --ink-muted: #736D63;
  --rule-heavy: #1C1B19;
  --rule: #D9D2C5;
  --rule-soft: #ECE6DA;
  --viridian: #246B5A;
  --viridian-soft: #E7F2EE;
  --terracotta: #BE3F32;
  --terracotta-soft: #FAECE9;
  --ochre: #B5761A;
  --ochre-soft: #FAF2E2;
  --indigo: #2A5482;
  --indigo-soft: #E9F0F6;
  --aubergine: #6B427D;
  --aubergine-soft: #F3ECF6;
  --stone: #9E978B;
  --stone-soft: #F1EDE5;
  --font-serif: 'Noto Serif', 'Liberation Serif', Georgia, serif;
  --font-sans: 'Adwaita Sans', 'Noto Sans', 'Inter', system-ui, sans-serif;
  --font-mono: 'JetBrainsMono NF', 'iA Writer Mono S', 'Liberation Mono', ui-monospace, monospace;
}

*, *::before, *::after { box-sizing: border-box; }

html {
  background: var(--paper);
  color: var(--ink);
  font-family: var(--font-serif);
  line-height: 1.6;
  -webkit-font-smoothing: antialiased;
}

body {
  margin: 0;
  min-block-size: 100dvh;
  background: var(--paper);
  color: var(--ink);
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
  background: var(--ink-strong);
  color: var(--paper);
  font-family: var(--font-sans);
  font-size: 0.85rem;
  text-decoration: none;
}

:where(a, button, input, textarea, select):focus-visible {
  outline: 2px solid var(--indigo);
  outline-offset: 2px;
}

.atlas-shell {
  max-inline-size: 1420px;
  margin-inline: auto;
  padding-inline: clamp(1rem, 2.4vw, 2.25rem);
  padding-block: 1.1rem 3.5rem;
}

.atlas-mast {
  border-block-start: 2px solid var(--rule-heavy);
  border-block-end: 1px solid var(--rule);
  padding-block: 0.95rem 1.1rem;
  margin-block-end: 1.5rem;
}

.mast-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  margin-block-end: 0.5rem;
}

.kicker {
  font-family: var(--font-sans);
  font-size: 0.74rem;
  font-weight: 700;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--indigo);
}

.live-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.2rem 0.65rem;
  background: var(--viridian-soft);
  border: 1px solid color-mix(in srgb, var(--viridian) 35%, transparent);
  color: var(--viridian);
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-weight: 600;
}

.live-dot {
  inline-size: 7px;
  block-size: 7px;
  border-radius: 50%;
  background: var(--viridian);
}

.mast-title {
  margin: 0 0 0.25rem;
  font-size: clamp(1.55rem, 2.4vw, 2.2rem);
  font-weight: 700;
  color: var(--ink-strong);
  line-height: 1.2;
}

.mast-subtitle {
  margin: 0 0 0.9rem;
  font-family: var(--font-sans);
  font-size: 0.95rem;
  color: var(--ink-muted);
  max-inline-size: 76ch;
}

.section-nav {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}

.nav-pill {
  display: inline-flex;
  align-items: center;
  min-block-size: 36px;
  padding: 0.35rem 0.8rem;
  border: 1px solid var(--rule);
  background: var(--strata);
  color: var(--ink-strong);
  font-family: var(--font-sans);
  font-size: 0.8rem;
  font-weight: 600;
  text-decoration: none;
}

.nav-pill:hover {
  border-color: var(--indigo);
  color: var(--indigo);
}

.atlas-section {
  margin-block-end: 2.5rem;
}

.section-head {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem 1.25rem;
  border-block-end: 1px solid var(--rule);
  padding-block-end: 0.55rem;
  margin-block-end: 1rem;
}

.section-title {
  margin: 0;
  font-size: 1.28rem;
  color: var(--ink-strong);
}

.section-meta {
  font-family: var(--font-mono);
  font-size: 0.78rem;
  color: var(--ink-muted);
}

.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-block-end: 1rem;
}

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.35rem;
  min-block-size: 36px;
  padding: 0.36rem 0.78rem;
  border: 1px solid var(--rule);
  border-radius: 2px;
  background: var(--strata);
  color: var(--ink-strong);
  font-family: var(--font-sans);
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
}

.btn:hover { border-color: var(--ink-muted); }

.btn-primary {
  background: var(--indigo);
  border-color: var(--indigo);
  color: #FFFFFF;
}

.btn-viridian {
  background: var(--viridian);
  border-color: var(--viridian);
  color: #FFFFFF;
}

.filter-btn[aria-pressed="true"] {
  background: var(--ink-strong);
  border-color: var(--ink-strong);
  color: var(--paper);
}

.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 330px), 1fr));
  gap: 0.95rem;
}

.atlas-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 0.65rem;
  padding: 0.95rem 1rem;
  background: var(--strata);
  border: 1px solid var(--rule);
  border-block-start: 3px solid var(--indigo);
}

.atlas-card[hidden] { display: none; }

.atlas-card.is-paper {
  border-block-start-color: var(--aubergine);
}

.card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.domain-badge, .venue-badge {
  display: inline-flex;
  align-items: center;
  padding: 0.14rem 0.5rem;
  font-family: var(--font-mono);
  font-size: 0.72rem;
  font-weight: 600;
}

.domain-badge {
  background: var(--indigo-soft);
  color: var(--indigo);
}

.venue-badge {
  background: var(--aubergine-soft);
  color: var(--aubergine);
}

.card-stats {
  font-family: var(--font-mono);
  font-size: 0.73rem;
  color: var(--ink-muted);
  font-variant-numeric: tabular-nums;
}

.card-title {
  margin: 0.15rem 0 0;
  font-size: 1.02rem;
  line-height: 1.32;
  color: var(--ink-strong);
}

.card-quote {
  margin: 0;
  padding: 0.45rem 0.65rem;
  background: var(--strata-warm);
  border-inline-start: 2px solid var(--stone);
  font-size: 0.84rem;
  color: var(--ink);
}

.card-guard {
  margin: 0;
  padding: 0.5rem 0.65rem;
  background: var(--ochre-soft);
  border-inline-start: 2px solid var(--ochre);
  font-family: var(--font-sans);
  font-size: 0.81rem;
  color: var(--ink);
}

.card-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
  margin-block-start: auto;
}

.receipt-inline {
  padding: 0.5rem 0.65rem;
  background: var(--viridian-soft);
  border: 1px solid color-mix(in srgb, var(--viridian) 30%, transparent);
  font-family: var(--font-mono);
  font-size: 0.74rem;
  color: var(--ink-strong);
}

.receipt-inline.is-fail {
  background: var(--terracotta-soft);
  border-color: color-mix(in srgb, var(--terracotta) 35%, transparent);
}

.console-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 420px), 1fr));
  gap: 1.15rem;
}

.console-panel {
  padding: 1rem 1.1rem;
  background: var(--strata);
  border: 1px solid var(--rule);
}

.console-panel h3 {
  margin: 0 0 0.65rem;
  font-size: 1.05rem;
  color: var(--ink-strong);
}

.field-label {
  display: block;
  margin-block: 0.55rem 0.25rem;
  font-family: var(--font-sans);
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--ink-strong);
}

.field-input, .field-textarea, .field-select {
  inline-size: 100%;
  padding: 0.48rem 0.62rem;
  border: 1px solid var(--rule);
  border-radius: 2px;
  background: var(--paper);
  color: var(--ink-strong);
  font-family: var(--font-mono);
  font-size: 0.82rem;
}

.field-textarea {
  min-block-size: 135px;
  resize: vertical;
}

.form-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-block-start: 0.75rem;
}

.status-banner {
  margin-block-start: 0.75rem;
  padding: 0.5rem 0.7rem;
  background: var(--stone-soft);
  border-inline-start: 3px solid var(--indigo);
  font-family: var(--font-sans);
  font-size: 0.82rem;
  color: var(--ink-strong);
}

.telemetry-strip {
  display: flex;
  flex-wrap: wrap;
  gap: 0.55rem;
  margin-block-start: 0.75rem;
}

.telemetry-pill {
  padding: 0.25rem 0.55rem;
  background: var(--strata-warm);
  border: 1px solid var(--rule);
  font-family: var(--font-mono);
  font-size: 0.74rem;
  font-variant-numeric: tabular-nums;
}

.intervention-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin-block-start: 0.75rem;
}

.intervention-card {
  padding: 0.6rem 0.75rem;
  background: var(--terracotta-soft);
  border: 1px solid color-mix(in srgb, var(--terracotta) 35%, transparent);
  border-inline-start: 4px solid var(--terracotta);
  font-family: var(--font-sans);
  font-size: 0.82rem;
}

.intervention-card strong {
  display: block;
  color: var(--terracotta);
  margin-block-end: 0.2rem;
}

.atlas-footer {
  border-block-start: 1px solid var(--rule);
  padding-block-start: 0.9rem;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.5rem;
  font-family: var(--font-mono);
  font-size: 0.75rem;
  color: var(--ink-muted);
}
"""

_ATLAS_JS = r"""
(() => {
  const ATLAS = window.__KLENS_ATLAS__ || {};
  const API_BASE = window.__KLENS_SERVER_BASE__ || "";
  const statusEl = document.getElementById("atlas-action-status");

  function setStatus(msg) {
    if (statusEl) statusEl.textContent = msg;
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
    if (!resp.ok) {
      throw new Error(data.error || `HTTP ${resp.status}`);
    }
    return data;
  }

  async function openSurface(transcriptPath, surfaceKey, title) {
    setStatus(`Analyzing ${transcriptPath}...`);
    try {
      const res = await postJson("/api/v1/analyses", {
        transcript_path: transcriptPath,
        title: title || undefined
      });
      const target =
        surfaceKey === "folio"
          ? res.folio_url
          : surfaceKey === "journey"
            ? res.journey_url
            : surfaceKey === "workbench"
              ? res.workbench_url
              : res.monograph_url;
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

  document.querySelectorAll("[data-replicate-paper]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const paperId = btn.getAttribute("data-replicate-paper");
      const targetEl = document.getElementById(`receipt-${paperId}`);
      if (targetEl) {
        targetEl.hidden = false;
        targetEl.textContent = "Running replication check...";
      }
      try {
        const rec = await postJson(`/api/v1/replicate/${encodeURIComponent(paperId)}`, { mode: "fast" });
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
      if (uploadStatus) uploadStatus.textContent = `Loaded ${file.name}. Ready to analyze.`;
    });
  }

  async function submitUploaded(surfaceKey) {
    try {
      const parsed = parseUploadedTurns(uploadText ? uploadText.value : "");
      const payload = {
        turns: parsed.turns,
        title: (uploadTitle && uploadTitle.value.trim()) || parsed.title || "Uploaded Deliberation",
        domain: parsed.domain || "dialogue"
      };
      if (uploadStatus) uploadStatus.textContent = "Running spectral analysis...";
      const res = await postJson("/api/v1/analyses", payload);
      const url =
        surfaceKey === "folio"
          ? res.folio_url
          : surfaceKey === "journey"
            ? res.journey_url
            : surfaceKey === "workbench"
              ? res.workbench_url
              : res.monograph_url;
      if (uploadStatus) uploadStatus.textContent = `Analyzed (${res.analysis_id.slice(0, 14)}). Opening ${surfaceKey}...`;
      window.open(API_BASE + url, "_blank", "noopener");
    } catch (err) {
      if (uploadStatus) uploadStatus.textContent = `Upload error: ${err.message}`;
    }
  }

  const btnOpenWb = document.getElementById("btn-upload-workbench");
  const btnOpenFolio = document.getElementById("btn-upload-folio");
  const btnOpenJourney = document.getElementById("btn-upload-journey");
  const btnOpenMono = document.getElementById("btn-upload-monograph");
  if (btnOpenWb) btnOpenWb.addEventListener("click", () => submitUploaded("workbench"));
  if (btnOpenFolio) btnOpenFolio.addEventListener("click", () => submitUploaded("folio"));
  if (btnOpenJourney) btnOpenJourney.addEventListener("click", () => submitUploaded("journey"));
  if (btnOpenMono) btnOpenMono.addEventListener("click", () => submitUploaded("monograph"));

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
          if (wsStatus) wsStatus.textContent = `Connected to ${session.ws_url}`;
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
      const delta = await postJson(`/api/v1/streams/${activeSessionId}/turns`, {
        speaker: spk,
        text,
        track
      });
      renderDelta(delta);
    });
  }

  if (ATLAS.counts) {
    setStatus(`Indexed ${ATLAS.counts.transcripts} transcripts and ${ATLAS.counts.papers} primary papers.`);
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
            f'<button type="button" class="btn btn-primary" data-open-surface="folio" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Open Folio</button>"
            f'<button type="button" class="btn btn-viridian" data-open-surface="journey" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Open 3D Journey</button>"
            f'<button type="button" class="btn" data-open-surface="workbench" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Open Workbench</button>"
            f'<button type="button" class="btn" data-open-surface="monograph" '
            f'data-transcript-path="{esc(t_path, quote=True)}" data-title="{esc(t_title, quote=True)}">'
            "Open Monograph</button>"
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
            f'<button type="button" class="btn btn-primary" data-open-surface="monograph" '
            f'data-transcript-path="{esc(p_dataset, quote=True)}" '
            f'data-title="{esc(p_title, quote=True)}">Open Monograph</button>'
            f'<button type="button" class="btn" data-replicate-paper="{esc(pid, quote=True)}">'
            "Run Replication Receipt</button>"
            "</div>"
            "</article>"
        )

    atlas_json = _escape_inline_json(atlas)
    base_json = _escape_inline_json(server_base)

    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="utf-8" />\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1" />\n'
        "<title>KLens Archival Observatory · Act 0 Corpus Atlas</title>\n"
        f"<style>\n{_ATLAS_CSS}\n</style>\n"
        "</head>\n"
        "<body>\n"
        '<a href="#atlas-main" class="skip-link visually-hidden">Skip to Corpus Atlas</a>\n'
        '<div class="atlas-shell">\n'
        '<header class="atlas-mast">\n'
        '<div class="mast-top">\n'
        '<span class="kicker">KLENS ARCHIVAL OBSERVATORY · ACT 0 CORPUS ATLAS</span>\n'
        '<span class="live-badge"><span class="live-dot" aria-hidden="true"></span>LIVE OBSERVATORY SERVER</span>\n'
        "</div>\n"
        '<h1 class="mast-title">Deliberation Corpus &amp; Scientific Lineage Atlas</h1>\n'
        '<p class="mast-subtitle">Inspect indexed transcripts in Surface A (Observatory Workbench) or Surface B '
        "(Narrative Monograph), verify all 14 foundational papers, or stream live multi-agent turns under 60 ms.</p>\n"
        '<nav class="section-nav" aria-label="Corpus sections">\n'
        '<a class="nav-pill" href="#section-corpus">Deliberation Corpus</a>\n'
        '<a class="nav-pill" href="#section-papers">14-Paper Replications</a>\n'
        '<a class="nav-pill" href="#section-console">Live Stream &amp; Upload</a>\n'
        "</nav>\n"
        "</header>\n"
        '<main id="atlas-main" tabindex="-1">\n'
        '<div id="atlas-action-status" class="status-banner" role="status" aria-live="polite">'
        "Ready to launch Workbench, Monograph, or live WebSocket stream."
        "</div>\n"
        '<section id="section-corpus" class="atlas-section">\n'
        '<div class="section-head">\n'
        '<h2 class="section-title">Section A — Deliberation Corpus Cards</h2>\n'
        f'<span class="section-meta">{len(transcripts)} transcripts indexed</span>\n'
        "</div>\n"
        f'<div class="filter-bar" role="group" aria-label="Filter corpus by domain">\n{domain_buttons}\n</div>\n'
        f'<div class="card-grid">\n{"".join(corpus_cards)}\n</div>\n'
        "</section>\n"
        '<section id="section-papers" class="atlas-section">\n'
        '<div class="section-head">\n'
        '<h2 class="section-title">Section B — 14-Paper Replication Showcase</h2>\n'
        f'<span class="section-meta">{len(papers)} primary papers</span>\n'
        "</div>\n"
        f'<div class="card-grid">\n{"".join(paper_cards)}\n</div>\n'
        "</section>\n"
        '<section id="section-console" class="atlas-section">\n'
        '<div class="section-head">\n'
        '<h2 class="section-title">Section C — Live Stream &amp; Upload Console</h2>\n'
        '<span class="section-meta">RFC 6455 WS /api/v1/streams/{session_id}</span>\n'
        "</div>\n"
        '<div class="console-grid">\n'
        '<div class="console-panel">\n'
        "<h3>Upload or Paste Transcript</h3>\n"
        '<label class="field-label" for="atlas-upload-file">Choose .json / .jsonl / .txt file</label>\n'
        '<input id="atlas-upload-file" class="field-input" type="file" accept=".json,.jsonl,.txt" />\n'
        '<label class="field-label" for="atlas-upload-title">Deliberation Title</label>\n'
        '<input id="atlas-upload-title" class="field-input" type="text" placeholder="e.g., Policy Review Session" />\n'
        '<label class="field-label" for="atlas-upload-text">Transcript Content (JSON, JSONL, or Speaker: text)</label>\n'
        '<textarea id="atlas-upload-text" class="field-textarea"></textarea>\n'
        '<div class="form-row">\n'
        '<button type="button" id="btn-upload-folio" class="btn btn-primary">Analyze in Folio</button>\n'
        '<button type="button" id="btn-upload-journey" class="btn btn-viridian">Open 3D Journey</button>\n'
        '<button type="button" id="btn-upload-workbench" class="btn">Analyze in Workbench</button>\n'
        '<button type="button" id="btn-upload-monograph" class="btn">Analyze as Monograph</button>\n'
        "</div>\n"
        '<div id="atlas-upload-status" class="status-banner" role="status" aria-live="polite">Awaiting transcript input.</div>\n'
        "</div>\n"
        '<div class="console-panel">\n'
        "<h3>Live StreamDelta WebSocket Console</h3>\n"
        '<div class="form-row">\n'
        '<button type="button" id="btn-start-stream" class="btn btn-viridian">Start &amp; Connect WS Stream</button>\n'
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
        '<button type="button" id="btn-push-turn" class="btn btn-primary">Push Live Turn</button>\n'
        "</div>\n"
        '<div id="ws-console-status" class="status-banner" role="status" aria-live="polite">Stream idle.</div>\n'
        '<div id="ws-telemetry-strip" class="telemetry-strip"></div>\n'
        '<div id="ws-intervention-list" class="intervention-list" aria-live="polite"></div>\n'
        "</div>\n"
        "</div>\n"
        "</section>\n"
        "</main>\n"
        '<footer class="atlas-footer">\n'
        f'<span>KLENS ARCHIVAL OBSERVATORY · {esc(ATLAS_SCHEMA_VERSION)}</span>\n'
        f'<span>{len(transcripts)} TRANSCRIPTS · {len(papers)} PAPERS · &lt;60ms STREAMDELTA</span>\n'
        "</footer>\n"
        "</div>\n"
        f"<script>\nwindow.__KLENS_ATLAS__ = {atlas_json};\nwindow.__KLENS_SERVER_BASE__ = {base_json};\n</script>\n"
        f"<script>\n{_escape_inline_script(_ATLAS_JS)}\n</script>\n"
        "</body>\n"
        "</html>\n"
    )
