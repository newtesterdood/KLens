(() => {
  "use strict";

  const ATLAS = window.__KLENS_ATLAS__ || {};
  const API_BASE = window.__KLENS_SERVER_BASE__ || "";
  const rootEl = document.documentElement;
  const statusEl = document.getElementById("atlas-action-status");

  const state = {
    activeTab: "corpus",
    runs: [],
    activeRunId: null,
    activeSurface: "journey",
    activeLens: "triad",
    pinA: null,
    pinB: null,
    lastCompare: null,
    compareOverlayMetric: "spread_D",
    compareViewMode: "lenses",
    compareLens: "triad",
    compareRoundIdx: 0,
    comparePlayTimer: null,
    matrixSortKey: "created_at",
    matrixSortDir: "desc",
    lastCalibration: null,
    lastReplicationAll: null,
    receiptsByPaper: {},
    customTurnsA: null,
    customTurnsB: null,
    lastTranscriptPath:
      (ATLAS.transcripts && ATLAS.transcripts[0] && ATLAS.transcripts[0].path) ||
      "samples/debate_bush_clinton_perot_1992.json",
  };

  function esc(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function fmtNum(v, digits = 3, fallback = "—") {
    if (v == null || v === "") return fallback;
    const n = Number(v);
    if (!Number.isFinite(n)) return fallback;
    return n.toFixed(digits);
  }

  function fmtDelta(v, digits = 3) {
    if (v == null || !Number.isFinite(Number(v))) return "n/a";
    const n = Number(v);
    return `${n >= 0 ? "+" : ""}${n.toFixed(digits)}`;
  }

  function setStatus(msg) {
    if (statusEl) statusEl.textContent = msg;
  }

  function currentTheme() {
    return rootEl.dataset.atlasTheme === "dusk" ? "dusk" : "daylight";
  }

  function svgThemeForUi() {
    return currentTheme() === "dusk" ? "folio_dusk" : "folio";
  }

  function downloadBlob(content, filename, mime) {
    const blob = content instanceof Blob ? content : new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function copyText(text, btn, defaultLabel) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).catch(() => {});
    }
    if (btn) {
      const prev = defaultLabel || btn.textContent;
      btn.textContent = "Copied";
      setTimeout(() => {
        btn.textContent = prev;
      }, 1300);
    }
  }

  async function apiJson(url, opts) {
    const resp = await fetch(API_BASE + url, opts);
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || data.detail || `HTTP ${resp.status}`);
    return data;
  }

  function postJson(url, payload) {
    return apiJson(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload || {}),
    });
  }

  // ---- Accessible Tablist Controller (Modern Web Guidance) ----
  const tabs = Array.from(document.querySelectorAll('[role="tab"][data-wb-tab]'));
  const panels = Array.from(document.querySelectorAll('[role="tabpanel"][data-wb-panel]'));

  function selectTab(tabKey, { focusTab = false } = {}) {
    state.activeTab = tabKey;
    tabs.forEach((tab) => {
      const active = tab.getAttribute("data-wb-tab") === tabKey;
      tab.setAttribute("aria-selected", active ? "true" : "false");
      tab.setAttribute("tabindex", active ? "0" : "-1");
      if (active) {
        tab.scrollIntoView({ block: "nearest", inline: "nearest" });
        if (focusTab) tab.focus();
      }
    });
    panels.forEach((panel) => {
      const active = panel.getAttribute("data-wb-panel") === tabKey;
      if (active) {
        panel.removeAttribute("hidden");
      } else {
        panel.hidden = "until-found";
      }
    });
    if (tabKey === "compare") {
      renderMultiRunMatrix();
      syncPinnedSelectors();
    }
  }

  tabs.forEach((tab, idx) => {
    tab.addEventListener("click", () => selectTab(tab.getAttribute("data-wb-tab")));
    tab.addEventListener("keydown", (e) => {
      let nextIdx = null;
      if (e.key === "ArrowRight") nextIdx = (idx + 1) % tabs.length;
      else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + tabs.length) % tabs.length;
      else if (e.key === "Home") nextIdx = 0;
      else if (e.key === "End") nextIdx = tabs.length - 1;
      if (nextIdx != null) {
        e.preventDefault();
        selectTab(tabs[nextIdx].getAttribute("data-wb-tab"), { focusTab: true });
      }
    });
  });

  panels.forEach((panel) => {
    panel.addEventListener("beforematch", () => {
      selectTab(panel.getAttribute("data-wb-panel"));
    });
  });

  // ---- Theme Toggle ----
  const themeBtn = document.getElementById("atlas-theme-btn");
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const next = currentTheme() === "dusk" ? "daylight" : "dusk";
      rootEl.dataset.atlasTheme = next;
      themeBtn.setAttribute("aria-pressed", next === "dusk" ? "true" : "false");
      themeBtn.textContent = next === "dusk" ? "☀ Daylight" : "☾ Dusk";
      const uiThemeSel = document.getElementById("cfg-ui-theme");
      if (uiThemeSel) uiThemeSel.value = next;
      syncCliPreview();
      if (state.activeRunId) renderInspectFrame();
      if (state.lastCompare) renderCompareVisuals();
    });
  }

  // ---- CLI-First Run Configuration ----
  function readCliConfig() {
    const val = (id, fb) => {
      const el = document.getElementById(id);
      return el ? el.value : fb;
    };
    const chk = (id) => {
      const el = document.getElementById(id);
      return Boolean(el && el.checked);
    };
    const numOrNull = (id) => {
      const raw = String(val(id, "")).trim();
      if (!raw) return null;
      const n = Number(raw);
      return Number.isFinite(n) ? n : null;
    };
    return {
      encoder_mode: val("cfg-encoder", "hybrid"),
      backbone: val("cfg-backbone", "minilm"),
      precision: val("cfg-precision", "int8"),
      threshold_mode: val("cfg-threshold", "adaptive"),
      solver: val("cfg-solver", "auto"),
      narrator_mode: val("cfg-narrator", "context_only"),
      max_speakers: numOrNull("cfg-max-speakers"),
      hierarchical: chk("cfg-hierarchical"),
      max_factions: numOrNull("cfg-max-factions") || 8,
      t_cert_limit: numOrNull("cfg-t-cert-limit") || 50,
      calibration_dir: String(val("cfg-calibration-dir", "")).trim() || null,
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
    const parts = ["klens", "ui", pathArg || state.lastTranscriptPath];
    if (surfaceArg && surfaceArg !== "journey") parts.push("--surface", surfaceArg);
    if (cfg.encoder_mode !== "hybrid") parts.push("--encoder", cfg.encoder_mode);
    if ((cfg.encoder_mode === "dense" || cfg.encoder_mode === "hybrid") && cfg.backbone !== "minilm") {
      parts.push("--backbone", cfg.backbone);
    }
    if (cfg.precision !== "int8") parts.push("--precision", cfg.precision);
    if (cfg.threshold_mode !== "adaptive") parts.push("--threshold-mode", cfg.threshold_mode);
    if (cfg.solver !== "auto") parts.push("--solver", cfg.solver);
    if (cfg.max_speakers) parts.push("--max-speakers", String(cfg.max_speakers));
    if (cfg.narrator_mode !== "context_only") parts.push("--narrator-mode", cfg.narrator_mode);
    if (cfg.hierarchical) {
      parts.push("--hierarchical");
      if (cfg.max_factions !== 8) parts.push("--max-factions", String(cfg.max_factions));
    }
    if (cfg.t_cert_limit !== 50) parts.push("--t-cert-limit", String(cfg.t_cert_limit));
    if (cfg.calibration_dir) parts.push("--calibration-dir", cfg.calibration_dir);
    if (cfg.proposition && cfg.encoder_mode === "hybrid") {
      parts.push("--proposition", JSON.stringify(cfg.proposition));
    }
    if (cfg.potential_mode !== "log") parts.push("--potential-mode", cfg.potential_mode);
    if (cfg.ui_theme !== "daylight") parts.push("--ui-theme", cfg.ui_theme);
    return parts.join(" ");
  }

  function syncCliPreview() {
    const cfg = readCliConfig();
    const el = document.getElementById("atlas-cli-preview");
    if (el) el.textContent = buildCliCommand(state.lastTranscriptPath, state.activeSurface);
    const badge = document.getElementById("wb-cfg-pill");
    if (badge) {
      const enc = cfg.encoder_mode === "hybrid" || cfg.encoder_mode === "dense" ? `${cfg.encoder_mode}/${cfg.backbone}` : cfg.encoder_mode;
      const extra = [];
      if (cfg.calibration_dir) extra.push("Split-CP");
      if (cfg.hierarchical) extra.push("Hier");
      if (cfg.precision === "fp32") extra.push("fp32");
      badge.textContent = [enc, cfg.threshold_mode, ...extra].join(" · ");
    }
  }

  document.querySelectorAll("[data-cli-cfg]").forEach((el) => {
    el.addEventListener("change", syncCliPreview);
    el.addEventListener("input", syncCliPreview);
  });

  const cfgUiTheme = document.getElementById("cfg-ui-theme");
  if (cfgUiTheme) {
    cfgUiTheme.addEventListener("change", () => {
      const next = cfgUiTheme.value === "dusk" ? "dusk" : "daylight";
      rootEl.dataset.atlasTheme = next;
      if (themeBtn) {
        themeBtn.setAttribute("aria-pressed", next === "dusk" ? "true" : "false");
        themeBtn.textContent = next === "dusk" ? "☀ Daylight" : "☾ Dusk";
      }
    });
  }

  const copyCliBtn = document.getElementById("btn-copy-atlas-cli");
  if (copyCliBtn) {
    copyCliBtn.addEventListener("click", () => {
      copyText(buildCliCommand(state.lastTranscriptPath, state.activeSurface), copyCliBtn, "Copy CLI");
    });
  }

  const cfgToggleBtn = document.getElementById("btn-toggle-cfg");
  const cfgPlate = document.getElementById("wb-cli-config-plate");
  if (cfgToggleBtn && cfgPlate) {
    cfgToggleBtn.addEventListener("click", () => {
      const nextHidden = !cfgPlate.hidden;
      cfgPlate.hidden = nextHidden;
      cfgToggleBtn.setAttribute("aria-expanded", nextHidden ? "false" : "true");
    });
  }

  // ---- Session Run Store & Persistent Run Tray ----
  function upsertRun(summaryResp) {
    if (!summaryResp || !summaryResp.analysis_id) return;
    const aid = summaryResp.analysis_id;
    const existingIdx = state.runs.findIndex((r) => r.analysis_id === aid);
    const norm = {
      analysis_id: aid,
      title: summaryResp.title || aid.slice(0, 16),
      domain: summaryResp.domain || "dialogue",
      cli_command: summaryResp.cli_command || "",
      config: summaryResp.config || {},
      metrics: summaryResp.metrics || {},
      created_at: summaryResp.created_at || Date.now() / 1000,
      rounds_count: summaryResp.rounds_count || (summaryResp.metrics && summaryResp.metrics.rounds_count) || 0,
      speakers_count: summaryResp.speakers_count || (summaryResp.metrics && summaryResp.metrics.speakers_count) || 0,
    };
    if (existingIdx >= 0) {
      state.runs[existingIdx] = Object.assign({}, state.runs[existingIdx], norm);
    } else {
      state.runs.unshift(norm);
    }
    renderRunTray();
    renderMultiRunMatrix();
    syncPinnedSelectors();
  }

  async function refreshRunsFromServer() {
    try {
      const data = await apiJson("/api/v1/analyses");
      if (Array.isArray(data.analyses)) {
        data.analyses.forEach((item) => upsertRun(item));
      }
    } catch (_) {
      // Ignore on offline boot
    }
  }

  function renderRunTray() {
    const tray = document.getElementById("wb-run-tray");
    const listEl = document.getElementById("wb-run-tray-list");
    const tabCount = document.getElementById("wb-inspect-count");
    const cmpCount = document.getElementById("wb-compare-count");
    if (tabCount) tabCount.textContent = String(state.runs.length);
    if (cmpCount) cmpCount.textContent = String(state.runs.length);
    if (!tray || !listEl) return;

    if (!state.runs.length) {
      tray.hidden = true;
      listEl.innerHTML = "";
      return;
    }
    tray.hidden = false;
    listEl.innerHTML = state.runs
      .map((run) => {
        const m = run.metrics || {};
        const enc = m.encoder_mode || (run.config && run.config.encoder_mode) || "";
        const bb = m.backbone || (run.config && run.config.backbone) || "";
        const encTag = enc === "hybrid" || enc === "dense" ? `${enc}/${bb}` : enc || "run";
        const isActive = run.analysis_id === state.activeRunId;
        const isA = run.analysis_id === state.pinA;
        const isB = run.analysis_id === state.pinB;
        return `
          <div class="wb-run-chip${isActive ? " is-active" : ""}" data-run-chip="${esc(run.analysis_id)}">
            <button type="button" class="wb-chip-btn" data-tray-inspect="${esc(run.analysis_id)}" title="Inspect ${esc(run.title)}">
              <span class="wb-run-chip-title">${esc(run.title)}</span>
            </button>
            <span class="section-meta">${esc(encTag)} · |λ₂| ${fmtNum(m.lambda_2, 2)} · K* ${fmtNum(m.k_star, 2)}</span>
            <button type="button" class="wb-chip-btn${isA ? " is-pin-a" : ""}" data-tray-pin-a="${esc(run.analysis_id)}" title="Pin as Run A">A</button>
            <button type="button" class="wb-chip-btn${isB ? " is-pin-b" : ""}" data-tray-pin-b="${esc(run.analysis_id)}" title="Pin as Run B">B</button>
          </div>
        `;
      })
      .join("");

    listEl.querySelectorAll("[data-tray-inspect]").forEach((btn) => {
      btn.addEventListener("click", () => {
        openRunInWorkbench(btn.getAttribute("data-tray-inspect"), state.activeSurface);
      });
    });
    listEl.querySelectorAll("[data-tray-pin-a]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.pinA = btn.getAttribute("data-tray-pin-a");
        renderRunTray();
        syncPinnedSelectors();
        setStatus(`Pinned Run A: ${runTitle(state.pinA)}`);
      });
    });
    listEl.querySelectorAll("[data-tray-pin-b]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.pinB = btn.getAttribute("data-tray-pin-b");
        renderRunTray();
        syncPinnedSelectors();
        setStatus(`Pinned Run B: ${runTitle(state.pinB)}`);
      });
    });

    const inspectSelect = document.getElementById("inspect-run-select");
    if (inspectSelect) {
      inspectSelect.innerHTML = state.runs
        .map((r) => {
          const enc = (r.metrics && r.metrics.encoder_mode) || (r.config && r.config.encoder_mode) || "";
          const sel = r.analysis_id === state.activeRunId ? " selected" : "";
          return `<option value="${esc(r.analysis_id)}"${sel}>${esc(r.title)} (${esc(enc || r.analysis_id.slice(0, 8))})</option>`;
        })
        .join("");
    }
  }

  function runTitle(aid) {
    const r = state.runs.find((item) => item.analysis_id === aid);
    return r ? r.title : (aid || "").slice(0, 12);
  }

  const trayCompareBtn = document.getElementById("btn-tray-compare");
  if (trayCompareBtn) {
    trayCompareBtn.addEventListener("click", () => {
      selectTab("compare");
      const modeSel = document.getElementById("compare-mode");
      if (modeSel && state.pinA && state.pinB) {
        modeSel.value = "pinned";
        updateCompareModeVisibility();
        runComparison();
      }
    });
  }

  // ---- Representation & Instrumentation Justification Catalog ----
  const CATALOG_SURFACES = Object.fromEntries(
    ((ATLAS.catalog && ATLAS.catalog.surfaces) || []).map((s) => [s.id, s])
  );
  const CATALOG_LENSES = Object.fromEntries(
    ((ATLAS.catalog && ATLAS.catalog.lenses) || []).map((l) => [l.id, l])
  );
  const PAPERS_MAP = Object.fromEntries(
    (ATLAS.papers || []).map((p) => [p.id, p])
  );

  function jumpToPaperCard(paperId) {
    if (!paperId) return;
    selectTab("replicate");
    if (refModuleFilter) refModuleFilter.value = "";
    if (refLensFilter) refLensFilter.value = "";
    applyPaperFilters();
    document.querySelectorAll(".paper-card.is-highlighted").forEach((el) => {
      el.classList.remove("is-highlighted");
    });
    const card = document.getElementById(`paper-card-${paperId}`);
    if (card) {
      card.classList.add("is-highlighted");
      card.scrollIntoView({ behavior: "smooth", block: "center" });
      setStatus(`Focused primary paper ${paperId} in 05 · Replicate & Lineage.`);
    }
  }

  function renderRationaleHtml(entry) {
    if (!entry) {
      return '<p class="section-meta">Select a surface or analytical lens to inspect its mathematical justification.</p>';
    }
    const paperBtns = (entry.papers || [])
      .map((pid) => {
        const p = PAPERS_MAP[pid];
        const label = p ? `${pid} · ${p.short}` : pid;
        return `<button type="button" class="lens-chip" data-jump-paper="${esc(pid)}">${esc(label)}</button>`;
      })
      .join("");
    return `
      <div class="rationale-grid">
        <div class="rationale-cell">
          <strong>Mathematical Invariant</strong>
          <p>${esc(entry.invariant)}</p>
        </div>
        <div class="rationale-cell">
          <strong>Why This Representation?</strong>
          <p>${esc(entry.why_representation)}</p>
        </div>
        <div class="rationale-cell">
          <strong>Visual Channels</strong>
          <p>${esc(entry.visual_channels)}</p>
        </div>
        <div class="rationale-cell is-guard">
          <strong>Blind Spots &amp; Epistemic Guard</strong>
          <p>${esc(entry.blind_spots)}</p>
        </div>
        <div class="rationale-cell is-check">
          <strong>Author Validation Check</strong>
          <p>${esc(entry.validation_check)}</p>
        </div>
      </div>
      ${
        paperBtns
          ? `<div class="rationale-papers"><span class="section-meta">Instrumented Papers:</span>${paperBtns}</div>`
          : ""
      }
    `;
  }

  function bindPaperJumpButtons(container) {
    if (!container) return;
    container.querySelectorAll("[data-jump-paper]").forEach((btn) => {
      btn.addEventListener("click", () => jumpToPaperCard(btn.getAttribute("data-jump-paper")));
    });
  }

  function renderInspectRationale() {
    const sumEl = document.getElementById("inspect-rationale-summary");
    const bodyEl = document.getElementById("inspect-rationale-body");
    if (!bodyEl) return;
    const entry =
      state.activeSurface === "lens"
        ? CATALOG_LENSES[state.activeLens] || CATALOG_SURFACES.lens
        : CATALOG_SURFACES[state.activeSurface] || CATALOG_SURFACES.journey;
    if (sumEl && entry) {
      sumEl.textContent = `Instrumentation & Visual Justification · ${entry.title}`;
    }
    bodyEl.innerHTML = renderRationaleHtml(entry);
    bindPaperJumpButtons(bodyEl);
  }

  function renderCompareRationale() {
    const host = document.getElementById("cmp-lens-rationale-host");
    if (!host) return;
    const entry =
      state.compareViewMode === "journey"
        ? CATALOG_SURFACES.journey
        : state.compareViewMode === "folio"
          ? CATALOG_SURFACES.folio
          : CATALOG_LENSES[state.compareLens];
    if (!entry) {
      host.innerHTML = "";
      return;
    }
    host.innerHTML = `
      <details class="wb-details">
        <summary>Why ${esc(entry.title)} for Side-by-Side Diff? (Invariant &amp; Blind Spots)</summary>
        <div class="rationale-wrap">${renderRationaleHtml(entry)}</div>
      </details>
    `;
    bindPaperJumpButtons(host);
  }

  // ---- Tab 02 · Inspect & Playback Surface ----
  function surfaceUrlForRun(aid, surfaceKey) {
    const cfg = readCliConfig();
    const qs = buildSurfaceQuery(cfg);
    const encId = encodeURIComponent(aid);
    if (surfaceKey === "folio") return `${API_BASE}/api/v1/analyses/${encId}/folio${qs}`;
    if (surfaceKey === "workbench") return `${API_BASE}/api/v1/analyses/${encId}/workbench${qs}`;
    if (surfaceKey === "monograph") return `${API_BASE}/api/v1/analyses/${encId}/monograph`;
    if (surfaceKey === "lens") {
      return `${API_BASE}/api/v1/analyses/${encId}/svg/${encodeURIComponent(state.activeLens)}?theme=${encodeURIComponent(svgThemeForUi())}&density=dossier&width=1120`;
    }
    return `${API_BASE}/api/v1/analyses/${encId}/journey${qs}`;
  }

  function openRunInWorkbench(aid, surfaceKey = "journey", { lens = null, expandRationale = false } = {}) {
    if (!aid) return;
    state.activeRunId = aid;
    state.activeSurface = surfaceKey || "journey";
    if (lens) {
      state.activeLens = lens;
      const lensSel = document.getElementById("inspect-lens-select");
      if (lensSel) lensSel.value = lens;
    }
    selectTab("inspect");
    if (expandRationale) {
      const box = document.getElementById("inspect-rationale-box");
      if (box) box.open = true;
    }
    renderRunTray();
    renderInspectFrame();
  }

  async function renderInspectFrame() {
    const host = document.getElementById("inspect-stage-host");
    const popout = document.getElementById("inspect-popout-link");
    const lensSel = document.getElementById("inspect-lens-select");
    const run = state.runs.find((r) => r.analysis_id === state.activeRunId);

    document.querySelectorAll("[data-inspect-surface]").forEach((btn) => {
      btn.setAttribute(
        "aria-pressed",
        btn.getAttribute("data-inspect-surface") === state.activeSurface ? "true" : "false"
      );
    });
    if (lensSel) {
      lensSel.hidden = state.activeSurface !== "lens";
      lensSel.value = state.activeLens;
    }
    renderInspectRationale();

    if (!host) return;
    if (!state.activeRunId) {
      host.innerHTML = `
        <div class="stage-empty">
          <h3>No active deliberation loaded</h3>
          <p class="wb-prose" style="margin-inline:auto;">Select any transcript from <strong>01 · Corpus &amp; Ingest</strong>, jump from a paper's justifying lens in <strong>05 · Replicate &amp; Lineage</strong>, or click <strong>▶ Run Demo</strong>.</p>
        </div>
      `;
      if (popout) popout.hidden = true;
      return;
    }

    const url = surfaceUrlForRun(state.activeRunId, state.activeSurface);
    if (popout) {
      popout.hidden = false;
      popout.href = url;
    }

    if (state.activeSurface === "lens") {
      const entry = CATALOG_LENSES[state.activeLens];
      const title = entry ? entry.title : state.activeLens;
      const activeId = state.activeRunId;
      const activeLens = state.activeLens;
      host.innerHTML = `
        <div class="lens-stage-wrap">
          <div class="lens-stage-head">
            <div>
              <strong>${esc(title)}</strong>
              <span class="section-meta"> · ${esc(run ? run.title : activeId)} · <code>--style ${esc(activeLens)}</code></span>
            </div>
            <div class="stage-toolbar-group">
              <a class="btn is-sm is-mono" href="${esc(url)}" target="_blank" rel="noopener">Raw SVG ↗</a>
              <a class="btn is-sm is-mono btn-indigo" href="${API_BASE}/api/v1/analyses/${encodeURIComponent(activeId)}/plate/${encodeURIComponent(activeLens)}?format=png&theme=${encodeURIComponent(svgThemeForUi())}&density=dossier&download=1" target="_blank" rel="noopener">PNG</a>
              <a class="btn is-sm is-mono" href="${API_BASE}/api/v1/analyses/${encodeURIComponent(activeId)}/plate/${encodeURIComponent(activeLens)}?format=pdf&theme=${encodeURIComponent(svgThemeForUi())}&density=dossier&download=1" target="_blank" rel="noopener">PDF</a>
            </div>
          </div>
          <div class="svg-plate-host" id="inspect-lens-svg-host"><span class="section-meta">Rendering ${esc(activeLens)} plate...</span></div>
        </div>
      `;
      try {
        const resp = await fetch(url);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const svgText = await resp.text();
        if (state.activeRunId === activeId && state.activeSurface === "lens" && state.activeLens === activeLens) {
          const svgHost = document.getElementById("inspect-lens-svg-host");
          if (svgHost) svgHost.innerHTML = svgText;
        }
      } catch (err) {
        const svgHost = document.getElementById("inspect-lens-svg-host");
        if (svgHost) svgHost.innerHTML = `<div class="receipt-inline is-fail">Plate render error: ${esc(err.message)}</div>`;
      }
    } else {
      host.innerHTML = `<iframe class="stage-iframe" src="${esc(url)}" title="KLens ${esc(state.activeSurface)} view for ${esc(run ? run.title : state.activeRunId)}"></iframe>`;
    }

    const shortcutRoundInput = document.getElementById("shortcut-round-slider");
    const rCount = (run && run.rounds_count) || 5;
    if (shortcutRoundInput) {
      shortcutRoundInput.max = String(Math.max(2, rCount));
      if (Number(shortcutRoundInput.value) > rCount) {
        shortcutRoundInput.value = String(Math.max(2, Math.ceil(rCount / 2)));
      }
      const lbl = document.getElementById("shortcut-round-val");
      if (lbl) lbl.textContent = `R${shortcutRoundInput.value}`;
    }
    updateExportLinks();
  }

  document.querySelectorAll("[data-inspect-surface]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeSurface = btn.getAttribute("data-inspect-surface") || "journey";
      renderInspectFrame();
      syncCliPreview();
    });
  });

  const inspectLensSelect = document.getElementById("inspect-lens-select");
  if (inspectLensSelect) {
    inspectLensSelect.addEventListener("change", () => {
      state.activeLens = inspectLensSelect.value || "triad";
      if (state.activeSurface === "lens") renderInspectFrame();
    });
  }

  const inspectRunSelect = document.getElementById("inspect-run-select");
  if (inspectRunSelect) {
    inspectRunSelect.addEventListener("change", () => {
      if (inspectRunSelect.value) {
        state.activeRunId = inspectRunSelect.value;
        renderRunTray();
        renderInspectFrame();
      }
    });
  }

  const inspectPinA = document.getElementById("btn-inspect-pin-a");
  if (inspectPinA) {
    inspectPinA.addEventListener("click", () => {
      if (!state.activeRunId) return;
      state.pinA = state.activeRunId;
      renderRunTray();
      syncPinnedSelectors();
      setStatus(`Pinned active run as Run A: ${runTitle(state.pinA)}`);
    });
  }

  const inspectPinB = document.getElementById("btn-inspect-pin-b");
  if (inspectPinB) {
    inspectPinB.addEventListener("click", () => {
      if (!state.activeRunId) return;
      state.pinB = state.activeRunId;
      renderRunTray();
      syncPinnedSelectors();
      setStatus(`Pinned active run as Run B: ${runTitle(state.pinB)}`);
    });
  }

  const inspectRerunBtn = document.getElementById("btn-inspect-rerun");
  if (inspectRerunBtn) {
    inspectRerunBtn.addEventListener("click", async () => {
      if (!state.activeRunId) {
        setStatus("Load a run first before re-running with updated parameters.");
        return;
      }
      const cfg = readCliConfig();
      const prevId = state.activeRunId;
      setStatus(`Re-running ${runTitle(prevId)} with ${cfg.encoder_mode}/${cfg.backbone}...`);
      try {
        const res = await postJson(`/api/v1/analyses/${encodeURIComponent(prevId)}/rerun`, cfg);
        upsertRun(res);
        state.pinA = prevId;
        state.pinB = res.analysis_id;
        openRunInWorkbench(res.analysis_id, state.activeSurface);
        setStatus(`Re-run complete (${res.analysis_id.slice(0, 12)}). Previous pinned as A, new run pinned as B.`);
      } catch (err) {
        setStatus(`Re-run error: ${err.message}`);
      }
    });
  }

  // ---- Exports Popover ----
  function updateExportLinks() {
    const aid = state.activeRunId;
    const plateStyle = (document.getElementById("export-plate-style") || {}).value || "triad";
    const plateTheme = (document.getElementById("export-plate-theme") || {}).value || svgThemeForUi();
    const plateDensity = (document.getElementById("export-plate-density") || {}).value || "dossier";
    const disabled = !aid;
    document.querySelectorAll("[data-export-kind]").forEach((el) => {
      if (disabled) {
        el.setAttribute("aria-disabled", "true");
        el.removeAttribute("href");
        return;
      }
      el.removeAttribute("aria-disabled");
      const encId = encodeURIComponent(aid);
      const kind = el.getAttribute("data-export-kind");
      const base = `${API_BASE}/api/v1/analyses/${encId}`;
      if (kind === "html-journey") el.href = `${base}/export?surface=journey&download=1&theme=${encodeURIComponent(currentTheme())}`;
      else if (kind === "html-folio") el.href = `${base}/export?surface=folio&download=1&theme=${encodeURIComponent(currentTheme())}`;
      else if (kind === "html-observatory") el.href = `${base}/export?surface=observatory&download=1`;
      else if (kind === "csv") el.href = `${base}/csv?conformal=1&download=1`;
      else if (kind === "bundle") el.href = `${base}/bundle`;
      else if (kind === "z-sidecar") el.href = `${base}/z-sidecar`;
      else if (kind === "plate-svg") el.href = `${base}/plate/${encodeURIComponent(plateStyle)}?format=svg&theme=${encodeURIComponent(plateTheme)}&density=${encodeURIComponent(plateDensity)}&download=1`;
      else if (kind === "plate-png") el.href = `${base}/plate/${encodeURIComponent(plateStyle)}?format=png&theme=${encodeURIComponent(plateTheme)}&density=${encodeURIComponent(plateDensity)}&download=1`;
      else if (kind === "plate-pdf") el.href = `${base}/plate/${encodeURIComponent(plateStyle)}?format=pdf&theme=${encodeURIComponent(plateTheme)}&density=${encodeURIComponent(plateDensity)}&download=1`;
      else if (kind === "legacy-mpl") el.href = `${base}/legacy-mpl?style=telemetry`;
      else if (kind === "video") el.href = `${base}/video`;
      else if (kind === "monograph-origin") el.href = `${base}/monograph?paper_id=origin`;
    });
  }

  ["export-plate-style", "export-plate-theme", "export-plate-density"].forEach((id) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("change", updateExportLinks);
  });

  // ---- Interactive Counterfactual Shortcut Drawer ----
  const alphaSlider = document.getElementById("shortcut-alpha-slider");
  const roundSlider = document.getElementById("shortcut-round-slider");
  const btnRunShortcut = document.getElementById("btn-run-shortcut");

  if (alphaSlider) {
    alphaSlider.addEventListener("input", () => {
      const lbl = document.getElementById("shortcut-alpha-val");
      if (lbl) lbl.textContent = Number(alphaSlider.value).toFixed(2);
    });
  }
  if (roundSlider) {
    roundSlider.addEventListener("input", () => {
      const lbl = document.getElementById("shortcut-round-val");
      if (lbl) lbl.textContent = `R${roundSlider.value}`;
    });
  }

  function renderShortcutSvg(sim) {
    const host = document.getElementById("shortcut-svg-host");
    if (!host) return;
    const base = sim.base_norms || [];
    const steered = sim.short_norms || [];
    const rounds = sim.rounds || base.map((_, i) => i + 1);
    if (!base.length) {
      host.innerHTML = '<p class="section-meta">No trajectory norms returned.</p>';
      return;
    }
    const W = 620;
    const H = 210;
    const pad = { l: 46, r: 22, t: 24, b: 32 };
    const pw = W - pad.l - pad.r;
    const ph = H - pad.t - pad.b;
    const maxY = Math.max(0.1, ...base, ...steered) * 1.12;
    const xAt = (i) => pad.l + (base.length <= 1 ? pw / 2 : (i / (base.length - 1)) * pw);
    const yAt = (v) => pad.t + ph - (Math.max(0, Number(v) || 0) / maxY) * ph;
    const pathFor = (arr) => arr.map((v, i) => `${i === 0 ? "M" : "L"}${xAt(i).toFixed(1)},${yAt(v).toFixed(1)}`).join(" ");
    const onsetX = xAt(Math.min(base.length - 1, Math.max(0, Number(sim.shortcut_idx || 0))));

    const ticks = [0, 0.5, 1].map((f) => {
      const y = pad.t + ph * (1 - f);
      const val = (maxY * f).toFixed(2);
      return `<line x1="${pad.l}" y1="${y}" x2="${W - pad.r}" y2="${y}" stroke="var(--rule)" stroke-width="1"/>
        <text x="${pad.l - 6}" y="${y + 3}" text-anchor="end" fill="var(--ink-muted)" font-family="var(--font-mono)" font-size="10">${val}</text>`;
    });

    const xLabels = rounds.map((r, i) =>
      `<text x="${xAt(i).toFixed(1)}" y="${H - 10}" text-anchor="middle" fill="var(--ink-muted)" font-family="var(--font-mono)" font-size="10">R${r}</text>`
    );

    host.innerHTML = `
      <svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Counterfactual centroid blending disagreement norm comparison">
        ${ticks.join("")}
        <line x1="${onsetX.toFixed(1)}" y1="${pad.t}" x2="${onsetX.toFixed(1)}" y2="${H - pad.b}" stroke="var(--ochre)" stroke-dasharray="4 3" stroke-width="1.5"/>
        <text x="${(onsetX + 4).toFixed(1)}" y="${pad.t + 11}" fill="var(--ochre)" font-family="var(--font-mono)" font-size="10">Onset R${sim.shortcut_round || ""}</text>
        <path d="${pathFor(base)}" fill="none" stroke="var(--sienna)" stroke-width="2.2"/>
        <path d="${pathFor(steered)}" fill="none" stroke="var(--sage)" stroke-width="2.2" stroke-dasharray="6 3"/>
        ${base.map((v, i) => `<circle cx="${xAt(i).toFixed(1)}" cy="${yAt(v).toFixed(1)}" r="3" fill="var(--sienna)"/>`).join("")}
        ${steered.map((v, i) => `<circle cx="${xAt(i).toFixed(1)}" cy="${yAt(v).toFixed(1)}" r="3" fill="var(--sage)"/>`).join("")}
        ${xLabels.join("")}
        <text x="${pad.l}" y="14" fill="var(--sienna)" font-family="var(--font-mono)" font-size="10">● Baseline |λ₂|=${fmtNum(sim.base_lambda_2, 3)} (T=${sim.base_t_cert}r)</text>
        <text x="${W - pad.r}" y="14" text-anchor="end" fill="var(--sage)" font-family="var(--font-mono)" font-size="10">--- Steered α=${fmtNum(sim.blend_alpha, 2)} |λ₂|'=${fmtNum(sim.short_lambda_2, 3)} (T'=${sim.short_t_cert}r, −${fmtNum(sim.terminal_reduction_pct, 1)}%)</text>
      </svg>
    `;
  }

  async function runLiveShortcut() {
    if (!state.activeRunId) {
      setStatus("Load an analysis first to simulate counterfactual centroid steering.");
      return;
    }
    const alpha = alphaSlider ? Number(alphaSlider.value) : 0.35;
    const roundIdx = roundSlider ? Math.max(0, Number(roundSlider.value) - 1) : null;
    try {
      const sim = await postJson(`/api/v1/analyses/${encodeURIComponent(state.activeRunId)}/shortcut`, {
        blend_alpha: alpha,
        shortcut_round_idx: roundIdx,
      });
      renderShortcutSvg(sim);
      const metricsEl = document.getElementById("shortcut-metrics-strip");
      if (metricsEl) {
        metricsEl.innerHTML = [
          `Baseline |λ₂|: ${fmtNum(sim.base_lambda_2, 3)} → Steered: ${fmtNum(sim.short_lambda_2, 3)}`,
          `Deadline T_cert: ${sim.base_t_cert}r → ${sim.short_t_cert}r`,
          `Terminal Norm Δ: −${fmtNum(sim.terminal_reduction_pct, 1)}%`,
          `Computed in ${fmtNum(sim.elapsed_ms, 1)} ms (read-only Z.npz)`,
        ]
          .map((t) => `<span class="telemetry-pill">${esc(t)}</span>`)
          .join("");
      }
    } catch (err) {
      const host = document.getElementById("shortcut-svg-host");
      if (host) host.innerHTML = `<div class="receipt-inline is-fail">${esc(err.message)}</div>`;
    }
  }

  if (btnRunShortcut) btnRunShortcut.addEventListener("click", runLiveShortcut);

  // ---- Tab 01 · Corpus Filtering, Search & Card Actions ----
  const filterBtns = Array.from(document.querySelectorAll(".filter-btn"));
  const corpusCards = Array.from(document.querySelectorAll(".corpus-card"));
  const corpusSearch = document.getElementById("corpus-search-input");
  let activeDomain = "All";

  function applyCorpusFilter() {
    const q = String(corpusSearch ? corpusSearch.value : "").trim().toLowerCase();
    let visible = 0;
    corpusCards.forEach((card) => {
      const domMatch = activeDomain === "All" || card.getAttribute("data-domain") === activeDomain;
      const text = (card.getAttribute("data-search-text") || card.textContent || "").toLowerCase();
      const qMatch = !q || text.includes(q);
      const show = domMatch && qMatch;
      card.hidden = !show;
      if (show) visible += 1;
    });
    const meta = document.getElementById("corpus-count-meta");
    if (meta) meta.textContent = `${visible} / ${corpusCards.length} transcripts shown`;
  }

  filterBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeDomain = btn.getAttribute("data-domain") || "All";
      filterBtns.forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
      applyCorpusFilter();
    });
  });
  if (corpusSearch) corpusSearch.addEventListener("input", applyCorpusFilter);

  async function analyzeAndOpen(transcriptPath, surfaceKey, title, { pinSlot = null, newTab = false, openAfter = true } = {}) {
    state.lastTranscriptPath = transcriptPath || state.lastTranscriptPath;
    syncCliPreview();
    const cfg = readCliConfig();
    setStatus(`Analyzing ${transcriptPath} (${cfg.encoder_mode}/${cfg.backbone})...`);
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
        max_factions: cfg.max_factions,
        t_cert_limit: cfg.t_cert_limit,
        calibration_dir: cfg.calibration_dir,
        proposition: cfg.proposition,
      });
      upsertRun(res);
      if (pinSlot === "A") {
        state.pinA = res.analysis_id;
        renderRunTray();
        syncPinnedSelectors();
        setStatus(`Pinned as Run A: ${res.title}`);
        return res;
      }
      if (pinSlot === "B") {
        state.pinB = res.analysis_id;
        renderRunTray();
        syncPinnedSelectors();
        setStatus(`Pinned as Run B: ${res.title}`);
        return res;
      }
      if (!openAfter) return res;
      if (surfaceKey === "csv") {
        window.open(`${API_BASE}${res.csv_url}?conformal=1&download=1`, "_blank", "noopener");
        setStatus(`Downloaded CSV for ${res.title}.`);
        return res;
      }
      if (newTab) {
        window.open(surfaceUrlForRun(res.analysis_id, surfaceKey), "_blank", "noopener");
      } else {
        openRunInWorkbench(res.analysis_id, surfaceKey);
      }
      setStatus(`Loaded ${res.title} in ${surfaceKey} (${res.analysis_id.slice(0, 12)}).`);
      return res;
    } catch (err) {
      setStatus(`Analysis error: ${err.message}`);
      return null;
    }
  }

  document.querySelectorAll("[data-open-surface]").forEach((btn) => {
    btn.addEventListener("click", () => {
      analyzeAndOpen(
        btn.getAttribute("data-transcript-path"),
        btn.getAttribute("data-open-surface"),
        btn.getAttribute("data-title"),
        { newTab: btn.hasAttribute("data-new-tab") }
      );
    });
  });

  document.querySelectorAll("[data-pin-corpus]").forEach((btn) => {
    btn.addEventListener("click", () => {
      analyzeAndOpen(
        btn.getAttribute("data-transcript-path"),
        "journey",
        btn.getAttribute("data-title"),
        { pinSlot: btn.getAttribute("data-pin-corpus") }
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
          max_factions: cfg.max_factions,
          t_cert_limit: cfg.t_cert_limit,
        });
        upsertRun(res);
        openRunInWorkbench(res.analysis_id, "journey");
        setStatus(`Reference demo ready (${res.analysis_id.slice(0, 12)}).`);
      } catch (err) {
        setStatus(`Demo error: ${err.message}`);
      }
    });
  }

  // ---- Upload & 4-Track Diarizer (klens ingest) ----
  function parseUploadedTurns(rawText) {
    const trimmed = String(rawText || "").trim();
    if (!trimmed) throw new Error("Transcript input is empty.");
    if (trimmed.startsWith("{") || trimmed.startsWith("[")) {
      const parsed = JSON.parse(trimmed);
      if (Array.isArray(parsed)) return { turns: parsed };
      if (parsed && Array.isArray(parsed.turns)) {
        return { turns: parsed.turns, title: parsed.title, domain: parsed.domain };
      }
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
      if (uploadStatus) uploadStatus.textContent = `Loaded ${file.name}. Ready to analyze, diarize, or pin for A/B comparison.`;
    });
  }

  async function submitUploaded(surfaceKey, pinSlot = null) {
    const cfg = readCliConfig();
    try {
      const parsed = parseUploadedTurns(uploadText ? uploadText.value : "");
      const title = (uploadTitle && uploadTitle.value.trim()) || parsed.title || "Uploaded Deliberation";
      if (uploadStatus) uploadStatus.textContent = `Running spectral analysis (${cfg.encoder_mode})...`;
      const res = await postJson("/api/v1/analyses", {
        turns: parsed.turns,
        title,
        domain: parsed.domain || "dialogue",
        encoder_mode: cfg.encoder_mode,
        backbone: cfg.backbone,
        precision: cfg.precision,
        threshold_mode: cfg.threshold_mode,
        solver: cfg.solver,
        narrator_mode: cfg.narrator_mode,
        max_speakers: cfg.max_speakers,
        hierarchical: cfg.hierarchical,
        max_factions: cfg.max_factions,
        t_cert_limit: cfg.t_cert_limit,
        calibration_dir: cfg.calibration_dir,
        proposition: cfg.proposition,
      });
      upsertRun(res);
      if (pinSlot === "A") {
        state.pinA = res.analysis_id;
        renderRunTray();
        syncPinnedSelectors();
        if (uploadStatus) uploadStatus.textContent = `Pinned uploaded trace as Run A (${res.analysis_id.slice(0, 12)}).`;
        return;
      }
      if (pinSlot === "B") {
        state.pinB = res.analysis_id;
        renderRunTray();
        syncPinnedSelectors();
        if (uploadStatus) uploadStatus.textContent = `Pinned uploaded trace as Run B (${res.analysis_id.slice(0, 12)}).`;
        return;
      }
      if (uploadStatus) uploadStatus.textContent = `Analyzed ${title} (${res.analysis_id.slice(0, 12)}).`;
      openRunInWorkbench(res.analysis_id, surfaceKey);
    } catch (err) {
      if (uploadStatus) uploadStatus.textContent = `Upload error: ${err.message}`;
    }
  }

  const bindClick = (id, fn) => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("click", fn);
  };
  bindClick("btn-upload-journey", () => submitUploaded("journey"));
  bindClick("btn-upload-folio", () => submitUploaded("folio"));
  bindClick("btn-upload-workbench", () => submitUploaded("workbench"));
  bindClick("btn-upload-monograph", () => submitUploaded("monograph"));
  bindClick("btn-upload-pin-a", () => submitUploaded("journey", "A"));
  bindClick("btn-upload-pin-b", () => submitUploaded("journey", "B"));

  bindClick("btn-upload-diarize", async () => {
    const raw = uploadText ? uploadText.value : "";
    if (!raw.trim()) {
      if (uploadStatus) uploadStatus.textContent = "Paste raw prose or script text to diarize.";
      return;
    }
    const cfg = readCliConfig();
    const backend = (document.getElementById("ingest-backend") || {}).value || "rules";
    const turnsPerRound = Number((document.getElementById("ingest-turns-per-round") || {}).value || 12);
    const maxSpeakers = Number((document.getElementById("ingest-max-speakers") || {}).value || cfg.max_speakers || 16);
    if (uploadStatus) uploadStatus.textContent = `Running 4-track diarizer (${backend})...`;
    try {
      const res = await postJson("/api/v1/ingest", {
        text: raw,
        title: (uploadTitle && uploadTitle.value.trim()) || "Diarized Narrative",
        backend,
        narrator_mode: cfg.narrator_mode,
        max_speakers: maxSpeakers,
        turns_per_round: turnsPerRound,
      });
      if (uploadText) uploadText.value = JSON.stringify(res.klens_json, null, 2);
      const dlBtn = document.getElementById("btn-upload-download-json");
      if (dlBtn) dlBtn.hidden = false;
      if (uploadStatus) {
        uploadStatus.textContent = `Diarized ${res.turn_count} turns across ${res.speakers.length} voices (${res.backend}) · CLI: ${res.cli_command}`;
      }
    } catch (err) {
      if (uploadStatus) uploadStatus.textContent = `Diarize error: ${err.message}`;
    }
  });

  bindClick("btn-upload-download-json", () => {
    if (!uploadText || !uploadText.value.trim()) return;
    const stem = ((uploadTitle && uploadTitle.value.trim()) || "diarized").replace(/[^a-z0-9_-]+/gi, "_");
    downloadBlob(uploadText.value, `${stem}_diarized.json`, "application/json;charset=utf-8");
  });

  // ---- Tab 03 · Comparative Analysis Workbench ----
  const cmpModeSel = document.getElementById("compare-mode");

  function updateCompareModeVisibility() {
    const mode = cmpModeSel ? cmpModeSel.value : "two_traces";
    const twoBox = document.getElementById("cmp-box-two-traces");
    const sameBox = document.getElementById("cmp-box-same-trace");
    const pinBox = document.getElementById("cmp-box-pinned");
    if (twoBox) twoBox.hidden = mode !== "two_traces";
    if (sameBox) sameBox.hidden = mode !== "same_trace";
    if (pinBox) pinBox.hidden = mode !== "pinned";
  }
  if (cmpModeSel) {
    cmpModeSel.addEventListener("change", updateCompareModeVisibility);
    updateCompareModeVisibility();
  }

  function syncPinnedSelectors() {
    const selA = document.getElementById("compare-pinned-a");
    const selB = document.getElementById("compare-pinned-b");
    if (!selA || !selB) return;
    const opts = state.runs
      .map((r) => {
        const enc = (r.metrics && r.metrics.encoder_mode) || (r.config && r.config.encoder_mode) || "";
        return `<option value="${esc(r.analysis_id)}">${esc(r.title)} (${esc(enc || r.analysis_id.slice(0, 8))})</option>`;
      })
      .join("");
    selA.innerHTML = opts || '<option value="">Analyze a trace to pin Run A</option>';
    selB.innerHTML = opts || '<option value="">Analyze a trace to pin Run B</option>';
    if (state.pinA) selA.value = state.pinA;
    if (state.pinB) selB.value = state.pinB;
    else if (state.runs.length > 1) selB.value = state.runs[1].analysis_id;
  }

  async function runComparison() {
    const outBox = document.getElementById("compare-result-box");
    const cfg = readCliConfig();
    const mode = cmpModeSel ? cmpModeSel.value : "two_traces";
    const excl = (document.getElementById("compare-exclude") || {}).value || "";
    const labelA = (document.getElementById("compare-label-a") || {}).value || "";
    const labelB = (document.getElementById("compare-label-b") || {}).value || "";

    const payload = {
      encoder_mode: cfg.encoder_mode,
      backbone: cfg.backbone,
      precision: cfg.precision,
      threshold_mode: cfg.threshold_mode,
      solver: cfg.solver,
      hierarchical: cfg.hierarchical,
      max_factions: cfg.max_factions,
      t_cert_limit: cfg.t_cert_limit,
      calibration_dir: cfg.calibration_dir,
      max_speakers: cfg.max_speakers,
      narrator_mode: cfg.narrator_mode,
      proposition: cfg.proposition,
      exclude_speakers: excl,
      label_a: labelA.trim() || undefined,
      label_b: labelB.trim() || undefined,
    };

    if (mode === "two_traces") {
      payload.trace_a = (document.getElementById("compare-trace-a") || {}).value;
      payload.trace_b = (document.getElementById("compare-trace-b") || {}).value;
    } else if (mode === "same_trace") {
      const sameTrace = (document.getElementById("compare-same-trace") || {}).value;
      payload.trace_a = sameTrace;
      payload.trace_b = sameTrace;
      const encA = (document.getElementById("cmp-cfg-a-encoder") || {}).value || "tfidf";
      const bbA = (document.getElementById("cmp-cfg-a-backbone") || {}).value || "minilm";
      const thrA = (document.getElementById("cmp-cfg-a-threshold") || {}).value || "adaptive";
      const propA = ((document.getElementById("cmp-cfg-a-prop") || {}).value || "").trim() || null;
      const encB = (document.getElementById("cmp-cfg-b-encoder") || {}).value || "hybrid";
      const bbB = (document.getElementById("cmp-cfg-b-backbone") || {}).value || "minilm";
      const thrB = (document.getElementById("cmp-cfg-b-threshold") || {}).value || "adaptive";
      const propB = ((document.getElementById("cmp-cfg-b-prop") || {}).value || "").trim() || null;
      payload.config_a = { encoder_mode: encA, backbone: bbA, threshold_mode: thrA, proposition: propA };
      payload.config_b = { encoder_mode: encB, backbone: bbB, threshold_mode: thrB, proposition: propB };
      payload.label_a = payload.label_a || `A (${encA}/${bbA}, ${thrA})`;
      payload.label_b = payload.label_b || `B (${encB}/${bbB}, ${thrB})`;
    } else {
      const idA = (document.getElementById("compare-pinned-a") || {}).value;
      const idB = (document.getElementById("compare-pinned-b") || {}).value;
      if (!idA || !idB) {
        if (outBox) outBox.innerHTML = '<div class="receipt-inline is-fail">Pin or analyze at least two runs to compare pinned runs.</div>';
        return;
      }
      payload.analysis_id_a = idA;
      payload.analysis_id_b = idB;
    }

    if (outBox) outBox.innerHTML = '<div class="status-banner">Computing A/B Koopman, K-Channels &amp; trajectory diff...</div>';
    setStatus("Running comparative A/B analysis...");
    try {
      const res = await postJson("/api/v1/compare", payload);
      state.lastCompare = res;
      if (res.analysis_a) upsertRun(res.analysis_a);
      if (res.analysis_b) upsertRun(res.analysis_b);
      if (res.analysis_a) state.pinA = res.analysis_a.analysis_id;
      if (res.analysis_b) state.pinB = res.analysis_b.analysis_id;
      renderRunTray();
      syncPinnedSelectors();

      const maxRounds = Math.max(
        (res.round_series_a || []).length,
        (res.round_series_b || []).length,
        1
      );
      state.compareRoundIdx = maxRounds - 1;
      renderCompareSummary(res);
      renderCompareVisuals();
      setStatus(`Comparison complete: ${(res.comparison && res.comparison.verdict) || "done"}`);
    } catch (err) {
      if (outBox) outBox.innerHTML = `<div class="receipt-inline is-fail">Compare error: ${esc(err.message)}</div>`;
      setStatus(`Compare error: ${err.message}`);
    }
  }

  function renderCompareOverlaySvg(res, metricKey) {
    const sa = res.round_series_a || [];
    const sb = res.round_series_b || [];
    const labelA = (res.comparison && res.comparison.label_a) || "Run A";
    const labelB = (res.comparison && res.comparison.label_b) || "Run B";
    const valsA = sa.map((r) => (r[metricKey] != null ? Number(r[metricKey]) : null));
    const valsB = sb.map((r) => (r[metricKey] != null ? Number(r[metricKey]) : null));
    const allVals = [...valsA, ...valsB].filter((v) => v != null && Number.isFinite(v));
    if (!allVals.length) return '<p class="section-meta">No numeric series available for this metric.</p>';

    const W = 760;
    const H = 220;
    const pad = { l: 48, r: 24, t: 28, b: 32 };
    const pw = W - pad.l - pad.r;
    const ph = H - pad.t - pad.b;
    const nMax = Math.max(sa.length, sb.length, 2);
    const minY = Math.min(0, ...allVals);
    const maxY = Math.max(minY + 0.1, ...allVals) * 1.12;
    const xAt = (i) => pad.l + (i / (nMax - 1)) * pw;
    const yAt = (v) => pad.t + ph - ((v - minY) / (maxY - minY)) * ph;

    const buildPath = (vals) => {
      let d = "";
      vals.forEach((v, i) => {
        if (v == null || !Number.isFinite(v)) return;
        d += `${d ? "L" : "M"}${xAt(i).toFixed(1)},${yAt(v).toFixed(1)} `;
      });
      return d;
    };

    const grid = [0, 0.5, 1].map((f) => {
      const val = minY + (maxY - minY) * f;
      const y = yAt(val);
      return `<line x1="${pad.l}" y1="${y.toFixed(1)}" x2="${W - pad.r}" y2="${y.toFixed(1)}" stroke="var(--rule)" stroke-width="1"/>
        <text x="${pad.l - 6}" y="${(y + 3).toFixed(1)}" text-anchor="end" fill="var(--ink-muted)" font-family="var(--font-mono)" font-size="10">${val.toFixed(2)}</text>`;
    });

    const curX = xAt(Math.min(nMax - 1, state.compareRoundIdx));
    const metricLabel = { spread_D: "Spread D(t)", lambda_2: "|λ₂(t)|", k_star: "Effective Channels K*(t)" }[metricKey] || metricKey;

    return `
      <svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Trajectory comparison overlay for ${esc(metricLabel)}">
        ${grid.join("")}
        <line x1="${curX.toFixed(1)}" y1="${pad.t}" x2="${curX.toFixed(1)}" y2="${H - pad.b}" stroke="var(--ochre)" stroke-dasharray="3 3" stroke-width="1.3"/>
        <path d="${buildPath(valsA)}" fill="none" stroke="var(--indigo)" stroke-width="2.2"/>
        <path d="${buildPath(valsB)}" fill="none" stroke="var(--sienna)" stroke-width="2.2" stroke-dasharray="6 3"/>
        ${valsA.map((v, i) => (v != null ? `<circle cx="${xAt(i).toFixed(1)}" cy="${yAt(v).toFixed(1)}" r="${sa[i] && sa[i].is_pivot ? 4.5 : 3}" fill="var(--indigo)"/>` : "")).join("")}
        ${valsB.map((v, i) => (v != null ? `<circle cx="${xAt(i).toFixed(1)}" cy="${yAt(v).toFixed(1)}" r="${sb[i] && sb[i].is_pivot ? 4.5 : 3}" fill="var(--sienna)"/>` : "")).join("")}
        ${Array.from({ length: nMax }, (_, i) => `<text x="${xAt(i).toFixed(1)}" y="${H - 10}" text-anchor="middle" fill="var(--ink-muted)" font-family="var(--font-mono)" font-size="10">R${i + 1}</text>`).join("")}
        <text x="${pad.l}" y="15" fill="var(--indigo)" font-family="var(--font-mono)" font-size="10">● Run A: ${esc(labelA)}</text>
        <text x="${W - pad.r}" y="15" text-anchor="end" fill="var(--sienna)" font-family="var(--font-mono)" font-size="10">--- Run B: ${esc(labelB)} · ${esc(metricLabel)}</text>
      </svg>
    `;
  }

  function renderCompareSummary(res) {
    const outBox = document.getElementById("compare-result-box");
    if (!outBox) return;
    const c = res.comparison || {};
    const md = res.metric_deltas || { a: {}, b: {}, delta: {} };
    const ka = md.a || {};
    const kb = md.b || {};
    const d = md.delta || {};
    const warnings = Array.isArray(c.warnings) ? c.warnings : [];

    const kpiCard = (label, va, vb, dv, digits = 3, invertGood = false) => {
      const cls = dv == null ? "" : (invertGood ? dv < 0 : dv > 0) ? "delta-pos" : dv === 0 ? "" : "delta-neg";
      return `
        <div class="cmp-kpi">
          <div class="cmp-kpi-label">${esc(label)}</div>
          <div class="cmp-kpi-val ${cls}">${fmtDelta(dv, digits)}</div>
          <div class="cmp-kpi-sub">A ${fmtNum(va, digits)} → B ${fmtNum(vb, digits)}</div>
        </div>
      `;
    };

    outBox.innerHTML = `
      <div class="cmp-kpi-grid">
        ${kpiCard("K*_delta (invariant)", c.k_delta_terminal_a, c.k_delta_terminal_b, c.delta_k_delta_terminal, 3)}
        ${kpiCard("Spectral |λ₂|", ka.lambda_2, kb.lambda_2, d.lambda_2, 3, true)}
        ${kpiCard("Deadline T_cert (r)", ka.t_cert, kb.t_cert, d.t_cert, 0, true)}
        ${kpiCard("Conformal T_CK (r)", ka.t_ck, kb.t_ck, d.t_ck, 0, true)}
        ${kpiCard("RMS Spread", c.rms_delta_terminal_a, c.rms_delta_terminal_b, c.delta_rms_delta_terminal, 3, true)}
        ${kpiCard("False-Consensus Risk", ka.false_consensus_risk, kb.false_consensus_risk, d.false_consensus_risk, 3, true)}
      </div>
      <div class="status-banner">
        <strong>Verdict:</strong> ${esc(c.verdict || "—")} ·
        <strong>Regime:</strong> ${esc(c.regime_a || ka.regime || "—")} → ${esc(c.regime_b || kb.regime || "—")} ·
        <strong>Perspectives:</strong> ${c.n_perspectives_a ?? "—"}/${c.n_unreconciled_a ?? "—"} → ${c.n_perspectives_b ?? "—"}/${c.n_unreconciled_b ?? "—"}
      </div>
      ${warnings.length ? `<div class="card-guard" style="margin-block-end:0.65rem;"><strong>Epistemic Guards:</strong> ${esc(warnings.join(" · "))}</div>` : ""}
      <div class="cli-cmd-bar" style="margin-block-end:0.75rem;">
        <code class="cli-cmd-text">${esc(res.cli_command || "")}</code>
        <button type="button" class="btn is-sm is-mono btn-indigo" id="btn-copy-cmp-cli">Copy CLI</button>
        <button type="button" class="btn is-sm is-mono" id="btn-download-cmp-json">Export JSON</button>
      </div>
      <div class="console-panel" style="margin-block-end:0.8rem;">
        <div class="stage-toolbar" style="margin-block-end:0.5rem;">
          <strong>Aligned Trajectory Overlay (A vs. B)</strong>
          <div class="stage-toolbar-group">
            <button type="button" class="btn is-sm is-mono" data-overlay-metric="spread_D" aria-pressed="${state.compareOverlayMetric === "spread_D"}">Spread D(t)</button>
            <button type="button" class="btn is-sm is-mono" data-overlay-metric="lambda_2" aria-pressed="${state.compareOverlayMetric === "lambda_2"}">|λ₂(t)|</button>
            <button type="button" class="btn is-sm is-mono" data-overlay-metric="k_star" aria-pressed="${state.compareOverlayMetric === "k_star"}">K*(t)</button>
          </div>
        </div>
        <div class="svg-plate-host" id="compare-overlay-host">${renderCompareOverlaySvg(res, state.compareOverlayMetric)}</div>
      </div>
    `;

    bindClick("btn-copy-cmp-cli", () => {
      copyText(res.cli_command || "", document.getElementById("btn-copy-cmp-cli"), "Copy CLI");
    });
    bindClick("btn-download-cmp-json", () => {
      downloadBlob(JSON.stringify(res, null, 2), "klens_compare_report.json", "application/json;charset=utf-8");
    });
    outBox.querySelectorAll("[data-overlay-metric]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.compareOverlayMetric = btn.getAttribute("data-overlay-metric");
        outBox.querySelectorAll("[data-overlay-metric]").forEach((b) => {
          b.setAttribute("aria-pressed", String(b === btn));
        });
        const host = document.getElementById("compare-overlay-host");
        if (host) host.innerHTML = renderCompareOverlaySvg(res, state.compareOverlayMetric);
      });
    });

    const visualSection = document.getElementById("compare-visual-diff-section");
    if (visualSection) visualSection.hidden = false;
  }

  async function renderCompareVisuals() {
    const res = state.lastCompare;
    const host = document.getElementById("compare-dual-host");
    if (!res || !host || !res.analysis_a || !res.analysis_b) return;
    const aidA = res.analysis_a.analysis_id;
    const aidB = res.analysis_b.analysis_id;
    const labelA = (res.comparison && res.comparison.label_a) || res.analysis_a.title || "Run A";
    const labelB = (res.comparison && res.comparison.label_b) || res.analysis_b.title || "Run B";
    const maxRounds = Math.max(
      (res.round_series_a || []).length,
      (res.round_series_b || []).length,
      1
    );
    state.compareRoundIdx = Math.max(0, Math.min(maxRounds - 1, state.compareRoundIdx));

    const scrubber = document.getElementById("cmp-round-scrubber");
    const rLbl = document.getElementById("cmp-round-label");
    if (scrubber) {
      scrubber.max = String(maxRounds - 1);
      scrubber.value = String(state.compareRoundIdx);
    }
    if (rLbl) rLbl.textContent = `Round ${state.compareRoundIdx + 1} / ${maxRounds}`;
    const overlayHost = document.getElementById("compare-overlay-host");
    if (overlayHost) overlayHost.innerHTML = renderCompareOverlaySvg(res, state.compareOverlayMetric);
    renderCompareRationale();

    if (state.compareViewMode === "journey" || state.compareViewMode === "folio") {
      const surf = state.compareViewMode;
      const urlA = surfaceUrlForRun(aidA, surf);
      const urlB = surfaceUrlForRun(aidB, surf);
      host.innerHTML = `
        <div class="cmp-dual-grid">
          <div class="cmp-pane is-a">
            <div class="cmp-pane-head"><strong>Run A · ${esc(labelA)}</strong><button type="button" class="btn is-sm" data-cmp-open-a>Full Stage</button></div>
            <iframe class="cmp-iframe" src="${esc(urlA)}" title="Run A ${esc(surf)}"></iframe>
          </div>
          <div class="cmp-pane is-b">
            <div class="cmp-pane-head"><strong>Run B · ${esc(labelB)}</strong><button type="button" class="btn is-sm" data-cmp-open-b>Full Stage</button></div>
            <iframe class="cmp-iframe" src="${esc(urlB)}" title="Run B ${esc(surf)}"></iframe>
          </div>
        </div>
      `;
      const btnA = host.querySelector("[data-cmp-open-a]");
      const btnB = host.querySelector("[data-cmp-open-b]");
      if (btnA) btnA.addEventListener("click", () => openRunInWorkbench(aidA, surf));
      if (btnB) btnB.addEventListener("click", () => openRunInWorkbench(aidB, surf));
      return;
    }

    const lens = state.compareLens;
    const theme = svgThemeForUi();
    const rIdxA = Math.min(Math.max(0, (res.round_series_a || []).length - 1), state.compareRoundIdx);
    const rIdxB = Math.min(Math.max(0, (res.round_series_b || []).length - 1), state.compareRoundIdx);
    const urlA = `${API_BASE}/api/v1/analyses/${encodeURIComponent(aidA)}/svg/${encodeURIComponent(lens)}?round_idx=${rIdxA}&theme=${encodeURIComponent(theme)}&density=compact&width=900`;
    const urlB = `${API_BASE}/api/v1/analyses/${encodeURIComponent(aidB)}/svg/${encodeURIComponent(lens)}?round_idx=${rIdxB}&theme=${encodeURIComponent(theme)}&density=compact&width=900`;

    host.innerHTML = `
      <div class="cmp-dual-grid">
        <div class="cmp-pane is-a">
          <div class="cmp-pane-head">
            <strong>Run A · ${esc(labelA)} (R${rIdxA + 1})</strong>
            <a class="btn is-sm is-mono" href="${esc(urlA)}" target="_blank" rel="noopener">SVG ↗</a>
          </div>
          <div class="svg-plate-host" id="cmp-svg-a"><span class="section-meta">Rendering ${esc(lens)}...</span></div>
        </div>
        <div class="cmp-pane is-b">
          <div class="cmp-pane-head">
            <strong>Run B · ${esc(labelB)} (R${rIdxB + 1})</strong>
            <a class="btn is-sm is-mono" href="${esc(urlB)}" target="_blank" rel="noopener">SVG ↗</a>
          </div>
          <div class="svg-plate-host" id="cmp-svg-b"><span class="section-meta">Rendering ${esc(lens)}...</span></div>
        </div>
      </div>
    `;
    try {
      const [svgA, svgB] = await Promise.all([
        fetch(urlA).then((r) => (r.ok ? r.text() : Promise.reject(new Error(`HTTP ${r.status}`)))),
        fetch(urlB).then((r) => (r.ok ? r.text() : Promise.reject(new Error(`HTTP ${r.status}`)))),
      ]);
      const elA = document.getElementById("cmp-svg-a");
      const elB = document.getElementById("cmp-svg-b");
      if (elA) elA.innerHTML = svgA;
      if (elB) elB.innerHTML = svgB;
    } catch (err) {
      const elA = document.getElementById("cmp-svg-a");
      if (elA) elA.innerHTML = `<div class="receipt-inline is-fail">SVG render error: ${esc(err.message)}</div>`;
    }
  }

  bindClick("btn-run-compare", runComparison);

  const cmpLensSel = document.getElementById("cmp-lens-select");
  if (cmpLensSel) {
    cmpLensSel.addEventListener("change", () => {
      state.compareLens = cmpLensSel.value;
      renderCompareVisuals();
    });
  }

  document.querySelectorAll("[data-cmp-view]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.compareViewMode = btn.getAttribute("data-cmp-view");
      document.querySelectorAll("[data-cmp-view]").forEach((b) => {
        b.setAttribute("aria-pressed", String(b === btn));
      });
      renderCompareVisuals();
    });
  });

  const cmpScrubber = document.getElementById("cmp-round-scrubber");
  if (cmpScrubber) {
    cmpScrubber.addEventListener("input", () => {
      state.compareRoundIdx = Number(cmpScrubber.value);
      renderCompareVisuals();
    });
  }
  bindClick("btn-cmp-prev", () => {
    state.compareRoundIdx = Math.max(0, state.compareRoundIdx - 1);
    renderCompareVisuals();
  });
  bindClick("btn-cmp-next", () => {
    state.compareRoundIdx += 1;
    renderCompareVisuals();
  });
  bindClick("btn-cmp-play", () => {
    const playBtn = document.getElementById("btn-cmp-play");
    if (state.comparePlayTimer) {
      clearInterval(state.comparePlayTimer);
      state.comparePlayTimer = null;
      if (playBtn) playBtn.textContent = "▶ Step";
      return;
    }
    if (playBtn) playBtn.textContent = "⏸ Pause";
    state.comparePlayTimer = setInterval(() => {
      const res = state.lastCompare;
      const maxR = Math.max((res && res.round_series_a ? res.round_series_a.length : 1), (res && res.round_series_b ? res.round_series_b.length : 1), 1);
      state.compareRoundIdx = (state.compareRoundIdx + 1) % maxR;
      renderCompareVisuals();
    }, 1100);
  });

  // ---- Multi-Run Session Matrix (Sortable Responsive Table) ----
  function renderMultiRunMatrix() {
    const tbody = document.getElementById("wb-matrix-tbody");
    if (!tbody) return;
    if (!state.runs.length) {
      tbody.innerHTML = '<tr><td colspan="10" style="text-align:center;color:var(--ink-muted);">Analyze two or more traces (or re-run one trace with different encoders) to populate the comparative matrix.</td></tr>';
      return;
    }
    const key = state.matrixSortKey;
    const dir = state.matrixSortDir === "asc" ? 1 : -1;
    const valOf = (r, k) => {
      if (k === "title") return String(r.title || "").toLowerCase();
      if (k === "created_at") return Number(r.created_at || 0);
      const m = r.metrics || {};
      return m[k] == null ? -Infinity : Number(m[k]);
    };
    const sorted = [...state.runs].sort((a, b) => {
      const va = valOf(a, key);
      const vb = valOf(b, key);
      if (va < vb) return -1 * dir;
      if (va > vb) return 1 * dir;
      return 0;
    });

    tbody.innerHTML = sorted
      .map((r) => {
        const m = r.metrics || {};
        const enc = m.encoder_mode || (r.config && r.config.encoder_mode) || "—";
        const bb = m.backbone || (r.config && r.config.backbone) || "";
        const encDisp = enc === "hybrid" || enc === "dense" ? `${enc}/${bb}` : enc;
        return `
          <tr>
            <th scope="row">${esc(r.title)}</th>
            <td data-label="Encoder">${esc(encDisp)}</td>
            <td data-label="|λ₂|">${fmtNum(m.lambda_2, 3)}</td>
            <td data-label="T_cert">${m.t_cert != null ? `${m.t_cert}r` : "—"}</td>
            <td data-label="T_CK">${m.t_ck != null ? `${m.t_ck}r` : "—"}</td>
            <td data-label="K*">${fmtNum(m.k_star, 2)}</td>
            <td data-label="Spread">${fmtNum(m.spread_final, 3)}</td>
            <td data-label="FCR">${fmtNum(m.false_consensus_risk, 2)}</td>
            <td data-label="Regime">${esc(m.regime || "—")}</td>
            <td data-label="Actions">
              <button type="button" class="wb-chip-btn" data-mx-inspect="${esc(r.analysis_id)}">Inspect</button>
              <button type="button" class="wb-chip-btn${r.analysis_id === state.pinA ? " is-pin-a" : ""}" data-mx-a="${esc(r.analysis_id)}">A</button>
              <button type="button" class="wb-chip-btn${r.analysis_id === state.pinB ? " is-pin-b" : ""}" data-mx-b="${esc(r.analysis_id)}">B</button>
            </td>
          </tr>
        `;
      })
      .join("");

    tbody.querySelectorAll("[data-mx-inspect]").forEach((btn) => {
      btn.addEventListener("click", () => openRunInWorkbench(btn.getAttribute("data-mx-inspect"), "journey"));
    });
    tbody.querySelectorAll("[data-mx-a]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.pinA = btn.getAttribute("data-mx-a");
        renderRunTray();
        renderMultiRunMatrix();
        syncPinnedSelectors();
      });
    });
    tbody.querySelectorAll("[data-mx-b]").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.pinB = btn.getAttribute("data-mx-b");
        renderRunTray();
        renderMultiRunMatrix();
        syncPinnedSelectors();
      });
    });
  }

  document.querySelectorAll("[data-matrix-sort]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const nextKey = btn.getAttribute("data-matrix-sort");
      if (state.matrixSortKey === nextKey) {
        state.matrixSortDir = state.matrixSortDir === "asc" ? "desc" : "asc";
      } else {
        state.matrixSortKey = nextKey;
        state.matrixSortDir = "desc";
      }
      renderMultiRunMatrix();
    });
  });

  bindClick("btn-export-matrix-csv", () => {
    if (!state.runs.length) return;
    const header = ["analysis_id", "title", "encoder", "backbone", "lambda_2", "t_cert", "t_ck", "k_star", "spread_final", "false_consensus_risk", "regime"];
    const rows = state.runs.map((r) => {
      const m = r.metrics || {};
      return [
        r.analysis_id,
        JSON.stringify(r.title || ""),
        m.encoder_mode || "",
        m.backbone || "",
        m.lambda_2 ?? "",
        m.t_cert ?? "",
        m.t_ck ?? "",
        m.k_star ?? "",
        m.spread_final ?? "",
        m.false_consensus_risk ?? "",
        JSON.stringify(m.regime || ""),
      ].join(",");
    });
    downloadBlob([header.join(","), ...rows].join("\n"), "klens_workbench_matrix.csv", "text/csv;charset=utf-8");
  });

  // ---- Tab 04 · Calibration Workbench ----
  bindClick("btn-run-calibrate", async () => {
    const calOut = document.getElementById("calibrate-result-box");
    const corpusDir = ((document.getElementById("cal-corpus-dir") || {}).value || "samples").trim() || "samples";
    const checkedBbs = Array.from(document.querySelectorAll("[data-cal-bb]:checked")).map((el) => el.value);
    const backbones = checkedBbs.length ? checkedBbs : ["tfidf"];
    const maxTraces = Number((document.getElementById("cal-max-traces") || {}).value || 4);
    const precision = (document.getElementById("cal-precision") || {}).value || "int8";
    const noHybrid = Boolean((document.getElementById("cal-no-hybrid") || {}).checked);
    const noPlacebos = Boolean((document.getElementById("cal-no-placebos") || {}).checked);

    if (calOut) calOut.innerHTML = `<div class="status-banner">Running multi-backbone calibration (${esc(backbones.join(", "))})...</div>`;
    setStatus(`Calibrating ${corpusDir} across ${backbones.join(", ")}...`);
    try {
      const res = await postJson("/api/v1/calibrate", {
        corpus_dir: corpusDir,
        backbones,
        precision,
        no_hybrid: noHybrid,
        no_placebos: noPlacebos,
        max_traces: maxTraces,
        include_plate: true,
        plate_theme: svgThemeForUi(),
      });
      state.lastCalibration = res;
      const rep = res.report || {};
      const inv = rep.inventory || {};
      const bbRows = Object.entries(rep.backbones || {})
        .map(([bb, r]) => {
          const dh = r.dense_vs_hybrid_auto;
          const summary = dh ? `${dh.pass_count_13}/13 (ρ=${dh.mean_rho_13}, T1=${dh.tier1_pass_7}/7)` : "dense/lexical only";
          return `<tr><th scope="row">${esc(bb)}</th><td>${esc(r.elapsed_s)}s</td><td>${esc(summary)}</td></tr>`;
        })
        .join("");
      const crossRows = Object.entries(rep.cross_backbone_dense || {})
        .map(([pair, ev]) => `<tr><th scope="row">${esc(pair)}</th><td>${ev.pass_count_13}/13</td><td>ρ=${ev.mean_rho_13} · T1=${ev.tier1_dense_pass_4}/4</td></tr>`)
        .join("");

      if (calOut) {
        calOut.innerHTML = `
          <div class="telemetry-strip" style="margin-block-end:0.65rem;">
            <span class="telemetry-pill">Loaded: ${inv.loaded || 0}/${inv.attempted || 0}</span>
            <span class="telemetry-pill">Excluded: ${inv.excluded || 0}</span>
            <span class="telemetry-pill">Elapsed: ${rep.elapsed_s || 0}s</span>
            <span class="telemetry-pill">Precision: ${esc(precision)}</span>
          </div>
          <div class="cli-cmd-bar" style="margin-block-end:0.65rem;">
            <code class="cli-cmd-text">${esc(res.cli_command || "")}</code>
            <button type="button" class="btn is-sm is-mono btn-indigo" id="btn-copy-cal-cli">Copy CLI</button>
            <button type="button" class="btn is-sm is-mono" id="btn-download-cal-json">Export JSON</button>
            ${res.c4_svg ? '<button type="button" class="btn is-sm is-mono btn-sage" id="btn-download-cal-svg">Export C4 SVG</button>' : ""}
          </div>
          <div class="wb-table-wrap" tabindex="0" role="region" aria-label="Backbone calibration summary" style="margin-block-end:0.75rem;">
            <table class="result-table">
              <thead><tr><th>Backbone</th><th>Elapsed</th><th>Dense vs. Hybrid Consistency</th></tr></thead>
              <tbody>${bbRows}</tbody>
            </table>
          </div>
          ${crossRows ? `
            <div class="wb-table-wrap" tabindex="0" role="region" aria-label="Cross-backbone dense agreement" style="margin-block-end:0.75rem;">
              <table class="result-table">
                <thead><tr><th>Cross-Backbone Pair</th><th>Pass Count</th><th>Agreement</th></tr></thead>
                <tbody>${crossRows}</tbody>
              </table>
            </div>` : ""}
          ${res.c4_svg ? `<div class="svg-plate-host" id="cal-c4-plate-host">${res.c4_svg}</div>` : ""}
        `;
        bindClick("btn-copy-cal-cli", () => copyText(res.cli_command || "", document.getElementById("btn-copy-cal-cli"), "Copy CLI"));
        bindClick("btn-download-cal-json", () => downloadBlob(JSON.stringify(rep, null, 2), "klens_calibration_report.json", "application/json;charset=utf-8"));
        bindClick("btn-download-cal-svg", () => {
          if (res.c4_svg) downloadBlob(res.c4_svg, "klens_c4_calibration.svg", "image/svg+xml;charset=utf-8");
        });
      }
      setStatus(`Calibration finished (${inv.loaded || 0} traces in ${rep.elapsed_s || 0}s).`);
    } catch (err) {
      if (calOut) calOut.innerHTML = `<div class="receipt-inline is-fail">Calibration error: ${esc(err.message)}</div>`;
      setStatus(`Calibration error: ${err.message}`);
    }
  });

  // ---- Tab 05 · Replicate & Lineage ----
  const paperCards = Array.from(document.querySelectorAll(".paper-card"));
  const refModuleFilter = document.getElementById("ref-filter-module");
  const refLensFilter = document.getElementById("ref-filter-lens");

  function applyPaperFilters() {
    const mod = (refModuleFilter ? refModuleFilter.value : "").trim().toLowerCase();
    const lens = (refLensFilter ? refLensFilter.value : "").trim().toLowerCase();
    let visible = 0;
    paperCards.forEach((card) => {
      const mods = (card.getAttribute("data-modules") || "").toLowerCase();
      const lenses = (card.getAttribute("data-lenses") || "").toLowerCase();
      const show = (!mod || mods.includes(mod)) && (!lens || lenses.includes(lens));
      card.hidden = !show;
      if (show) visible += 1;
    });
    const meta = document.getElementById("papers-count-meta");
    if (meta) meta.textContent = `${visible} / ${paperCards.length} primary papers`;
  }
  if (refModuleFilter) refModuleFilter.addEventListener("change", applyPaperFilters);
  if (refLensFilter) refLensFilter.addEventListener("change", applyPaperFilters);

  document.querySelectorAll("[data-copy-refs]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const fmt = btn.getAttribute("data-copy-refs") || "bibtex";
      const orig = btn.textContent;
      const qs = new URLSearchParams({ format: fmt });
      if (refModuleFilter && refModuleFilter.value) qs.set("module", refModuleFilter.value);
      if (refLensFilter && refLensFilter.value) qs.set("lens", refLensFilter.value);
      try {
        const resp = await fetch(`${API_BASE}/api/v1/references?${qs.toString()}`);
        const text = await resp.text();
        copyText(text, btn, orig);
        setStatus(`Copied references (${fmt}).`);
      } catch (err) {
        setStatus(`References error: ${err.message}`);
      }
    });
  });

  function readReplicationOptions() {
    const cfg = readCliConfig();
    const mode = (document.getElementById("rep-mode-select") || {}).value || "fast";
    const customInput = ((document.getElementById("rep-custom-input") || {}).value || "").trim() || null;
    const withReceipt = Boolean((document.getElementById("rep-with-receipt") || {}).checked);
    return {
      mode,
      transcript_path: mode === "active_source" ? customInput : null,
      encoder_mode: cfg.encoder_mode === "tfidf-300" ? "tfidf" : cfg.encoder_mode,
      backbone: cfg.backbone,
      withReceipt,
    };
  }

  function fmtObserved(val) {
    if (val == null) return "null";
    if (typeof val === "object") {
      try {
        return JSON.stringify(val);
      } catch (_) {
        return String(val);
      }
    }
    return String(val);
  }

  function guardBadgeClass(status) {
    const s = String(status || "").toLowerCase();
    if (s === "pass") return "is-pass";
    if (s === "fail") return "is-fail";
    if (s === "caution" || s === "guard_active") return "is-caution";
    return "is-info";
  }

  async function openPaperLensInline(paperId, lensStyle, datasetPath, title) {
    const opts = readReplicationOptions();
    const targetPath = opts.mode === "active_source" && opts.transcript_path ? opts.transcript_path : datasetPath;
    setStatus(`Analyzing ${targetPath} for ${paperId} (${lensStyle} lens)...`);
    const res = await analyzeAndOpen(targetPath, "lens", title || paperId, { openAfter: false });
    if (!res) return;
    openRunInWorkbench(res.analysis_id, "lens", { lens: lensStyle || "triad", expandRationale: true });
    setStatus(`Loaded ${lensStyle} justifying plate for ${paperId} (${res.analysis_id.slice(0, 12)}).`);
  }

  function renderPaperReceipt(paperId, rec) {
    const targetEl = document.getElementById(`receipt-${paperId}`);
    if (!targetEl || !rec) return;
    state.receiptsByPaper[paperId] = rec;
    const checks = Array.isArray(rec.checks) ? rec.checks : [];
    const guards = Array.isArray(rec.guards) ? rec.guards : [];
    const metrics = rec.metrics && typeof rec.metrics === "object" ? rec.metrics : {};
    const passed = checks.filter((c) => c.passed).length;
    const total = checks.length;
    const paper = PAPERS_MAP[paperId] || {};
    const primaryLens = (paper.primary_lenses && paper.primary_lenses[0]) || "triad";
    const datasetPath = rec.dataset || paper.default_dataset || "";
    const shaShort = rec.dataset_sha256 ? String(rec.dataset_sha256).slice(0, 19) + "…" : "";

    const checksHtml = checks
      .map(
        (c) => `
          <div class="receipt-check-item">
            <div class="receipt-check-head">
              <span class="audit-badge ${c.passed ? "is-pass" : "is-fail"}">${c.passed ? "PASS" : "FAIL"}</span>
              <code>${esc(c.name)}</code>
            </div>
            <div class="receipt-check-obs">Observed: ${esc(fmtObserved(c.observed))}</div>
            <div class="receipt-check-exp">Expected: ${esc(c.expectation)}</div>
          </div>
        `
      )
      .join("");

    const guardsHtml = guards
      .map(
        (g) => `
          <div class="receipt-guard-item">
            <span class="audit-badge ${guardBadgeClass(g.status)}">${esc(g.status || "info")}</span>
            <strong>${esc(g.label || g.code)}</strong> — ${esc(g.detail)}
          </div>
        `
      )
      .join("");

    const metricRows = Object.entries(metrics)
      .map(([k, v]) => `<tr><td><code>${esc(k)}</code></td><td><code>${esc(fmtObserved(v))}</code></td></tr>`)
      .join("");

    targetEl.hidden = false;
    targetEl.className = "receipt-inline" + (rec.passed ? "" : " is-fail");
    targetEl.innerHTML = `
      <div class="receipt-audit">
        <div class="receipt-verdict-row">
          <span class="audit-badge ${rec.passed ? "is-pass" : "is-fail"}">${rec.passed ? "PASS" : "FAIL"} · ${passed}/${total} checks</span>
          <span>${esc(rec.verdict || "")}</span>
        </div>
        <div class="telemetry-strip" style="margin-block-start:0;">
          <span class="telemetry-pill">Mode: ${esc(rec.mode || "fast")}</span>
          <span class="telemetry-pill">Encoder: ${esc(rec.encoder_mode || "")}${rec.backbone ? "/" + esc(rec.backbone) : ""}</span>
          ${datasetPath ? `<span class="telemetry-pill">Dataset: ${esc(datasetPath)}</span>` : ""}
          ${shaShort ? `<span class="telemetry-pill" title="${esc(rec.dataset_sha256)}">${esc(shaShort)}</span>` : ""}
          <span class="telemetry-pill">${esc(rec.elapsed_seconds)}s</span>
        </div>
        ${checksHtml ? `<div class="receipt-check-list" role="region" aria-label="Observed vs Expected checks for ${esc(paperId)}">${checksHtml}</div>` : ""}
        ${guardsHtml ? `<div class="receipt-guard-list">${guardsHtml}</div>` : ""}
        ${
          metricRows
            ? `<details class="wb-details" style="margin:0;">
                <summary>Instrumented Metrics (${Object.keys(metrics).length} observables)</summary>
                <div class="wb-table-wrap" style="margin-block-start:0.35rem;">
                  <table class="receipt-mini-table">
                    <thead><tr><th>Metric</th><th>Value</th></tr></thead>
                    <tbody>${metricRows}</tbody>
                  </table>
                </div>
              </details>`
            : ""
        }
        <div class="form-row" style="margin-block-start:0.2rem;">
          <button type="button" class="wb-chip-btn" data-receipt-lens="${esc(primaryLens)}">Inspect ${esc(primaryLens)} Plate</button>
          <button type="button" class="wb-chip-btn" data-receipt-lens="replication_evidence">Evidence Ledger Plate</button>
          <button type="button" class="wb-chip-btn" data-dl-receipt="${esc(paperId)}">Download .replication.json</button>
        </div>
      </div>
    `;

    targetEl.querySelectorAll("[data-receipt-lens]").forEach((b) => {
      b.addEventListener("click", () => {
        openPaperLensInline(paperId, b.getAttribute("data-receipt-lens"), datasetPath, paper.title || paperId);
      });
    });
    const dl = targetEl.querySelector("[data-dl-receipt]");
    if (dl) {
      dl.addEventListener("click", () => {
        downloadBlob(
          JSON.stringify(rec, null, 2),
          `${paperId.replace(/[^a-z0-9._-]+/gi, "_")}.replication.json`,
          "application/json;charset=utf-8"
        );
      });
    }
  }

  document.querySelectorAll("[data-open-paper-lens]").forEach((btn) => {
    btn.addEventListener("click", () => {
      openPaperLensInline(
        btn.getAttribute("data-paper-id"),
        btn.getAttribute("data-open-paper-lens"),
        btn.getAttribute("data-transcript-path"),
        btn.getAttribute("data-title")
      );
    });
  });

  document.querySelectorAll("[data-replicate-paper]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const paperId = btn.getAttribute("data-replicate-paper");
      const targetEl = document.getElementById(`receipt-${paperId}`);
      const opts = readReplicationOptions();
      if (targetEl) {
        targetEl.hidden = false;
        targetEl.className = "receipt-inline";
        targetEl.textContent = `Running ${opts.mode} author validation receipt for ${paperId}...`;
      }
      try {
        const rec = await postJson(`/api/v1/replicate/${encodeURIComponent(paperId)}`, {
          mode: opts.mode,
          transcript_path: opts.transcript_path,
          encoder_mode: opts.encoder_mode,
          backbone: opts.backbone,
        });
        renderPaperReceipt(paperId, rec);
        setStatus(`Validation receipt complete for ${paperId}: ${rec.passed ? "PASS" : "FAIL"}.`);
      } catch (err) {
        if (targetEl) {
          targetEl.className = "receipt-inline is-fail";
          targetEl.textContent = `Error: ${err.message}`;
        }
      }
    });
  });

  document.querySelectorAll("[data-paper-monograph]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const paperId = btn.getAttribute("data-paper-monograph");
      const dataset = btn.getAttribute("data-transcript-path");
      const title = btn.getAttribute("data-title");
      const opts = readReplicationOptions();
      const res = await analyzeAndOpen(dataset, "monograph", title, { openAfter: false });
      if (!res) return;
      const qs = new URLSearchParams({ paper_id: paperId, with_receipt: opts.withReceipt ? "1" : "0" });
      const monoUrl = `${API_BASE}/api/v1/analyses/${encodeURIComponent(res.analysis_id)}/monograph?${qs.toString()}`;
      state.activeRunId = res.analysis_id;
      state.activeSurface = "monograph";
      selectTab("inspect");
      renderRunTray();
      const host = document.getElementById("inspect-stage-host");
      const popout = document.getElementById("inspect-popout-link");
      if (host) host.innerHTML = `<iframe class="stage-iframe" src="${esc(monoUrl)}" title="KLens Monograph for ${esc(paperId)}"></iframe>`;
      if (popout) {
        popout.hidden = false;
        popout.href = monoUrl;
      }
      setStatus(`Loaded Paper Monograph (${paperId}) inline.`);
    });
  });

  bindClick("btn-replicate-all", async () => {
    const out = document.getElementById("replicate-all-status");
    const opts = readReplicationOptions();
    if (out) {
      out.hidden = false;
      out.textContent = "Running full 14-paper replication suite...";
    }
    setStatus("Running 14-paper replication suite...");
    try {
      const manifest = await postJson("/api/v1/replicate/all", {
        mode: opts.mode === "full" ? "full" : "fast",
        encoder_mode: opts.encoder_mode,
        backbone: opts.backbone,
      });
      state.lastReplicationAll = manifest;
      const results = Array.isArray(manifest.results)
        ? manifest.results
        : Object.values(manifest.papers || {});
      const passCnt = Number.isFinite(Number(manifest.passed_count))
        ? Number(manifest.passed_count)
        : results.filter((r) => r && r.passed).length;
      const totalCnt = Number.isFinite(Number(manifest.total_papers))
        ? Number(manifest.total_papers)
        : results.length;
      if (out) {
        out.innerHTML = `
          <div class="receipt-inline${passCnt === totalCnt && totalCnt > 0 ? "" : " is-fail"}">
            <strong>14-Paper Suite (${esc(opts.mode)}):</strong> ${passCnt}/${totalCnt} passed
            <button type="button" class="wb-chip-btn" id="btn-dl-all-receipts" style="margin-inline-start:0.5rem;">Download Manifest JSON</button>
          </div>
        `;
        bindClick("btn-dl-all-receipts", () => {
          downloadBlob(JSON.stringify(manifest, null, 2), "klens_replication_manifest.json", "application/json;charset=utf-8");
        });
      }
      results.forEach((rec) => {
        if (rec && rec.paper_id) renderPaperReceipt(rec.paper_id, rec);
      });
      setStatus(`14-paper replication complete: ${passCnt}/${totalCnt} passed.`);
    } catch (err) {
      if (out) {
        out.hidden = false;
        out.innerHTML = `<div class="receipt-inline is-fail">Replication suite error: ${esc(err.message)}</div>`;
      }
      setStatus(`Replication error: ${err.message}`);
    }
  });

  bindClick("btn-open-origin-monograph", () => {
    const cfg = readCliConfig();
    const enc = cfg.encoder_mode === "tfidf-300" ? "tfidf" : cfg.encoder_mode;
    window.open(
      `${API_BASE}/api/v1/monograph/origin?encoder=${encodeURIComponent(enc)}&backbone=${encodeURIComponent(cfg.backbone)}`,
      "_blank",
      "noopener"
    );
  });

  // ---- Tab 06 · Live StreamDelta WebSocket Console ----
  let activeWs = null;
  let activeSessionId = null;
  const wsStatus = document.getElementById("ws-console-status");
  const wsMetrics = document.getElementById("ws-telemetry-strip");
  const wsCards = document.getElementById("ws-intervention-list");
  const wsLog = document.getElementById("ws-turn-log");

  function renderDelta(delta, metaTurn) {
    if (wsMetrics) {
      const pills = [
        `Latency: ${delta.elapsed_ms} ms`,
        `Tier: ${delta.tier}`,
        `Warmup: ${delta.warmup.phase} (R${delta.round_id})`,
        `Spread: ${delta.telemetry.spread}`,
        `Novelty: ${Math.round(delta.telemetry.novelty_rate * 100)}%`,
        `Basins: ${delta.field.basins.length}`,
      ];
      wsMetrics.innerHTML = pills.map((p) => `<span class="telemetry-pill">${esc(p)}</span>`).join("");
    }
    if (wsLog && metaTurn) {
      const row = document.createElement("div");
      row.className = "card-quote";
      row.style.marginBlockStart = "0.35rem";
      row.textContent = `[R${delta.round_id} · ${metaTurn.track}] ${metaTurn.speaker}: “${metaTurn.text}”`;
      wsLog.prepend(row);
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

  bindClick("btn-start-stream", async () => {
    try {
      const title = ((document.getElementById("stream-title") || {}).value || "").trim() || "Workbench Live Stream";
      const session = await postJson("/api/v1/streams", { title });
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

  bindClick("btn-push-turn", async () => {
    const spk = ((document.getElementById("stream-speaker") || {}).value || "").trim() || "Alice";
    const track = (document.getElementById("stream-track") || {}).value || "character";
    const textEl = document.getElementById("stream-text");
    const text = (textEl ? textEl.value : "").trim();
    if (!text) return;
    const metaTurn = { speaker: spk, track, text };
    if (activeWs && activeWs.readyState === WebSocket.OPEN) {
      activeWs.send(JSON.stringify(metaTurn));
      if (wsLog) {
        const row = document.createElement("div");
        row.className = "card-quote";
        row.style.marginBlockStart = "0.35rem";
        row.textContent = `[WS · ${track}] ${spk}: “${text}”`;
        wsLog.prepend(row);
      }
      if (textEl) textEl.value = "";
      return;
    }
    if (!activeSessionId) {
      const session = await postJson("/api/v1/streams", { title: "Workbench Live Stream" });
      activeSessionId = session.session_id;
    }
    const delta = await postJson(`/api/v1/streams/${activeSessionId}/turns`, metaTurn);
    renderDelta(delta, metaTurn);
    if (textEl) textEl.value = "";
  });

  // ---- Init ----
  syncCliPreview();
  renderInspectRationale();
  applyCorpusFilter();
  applyPaperFilters();
  refreshRunsFromServer();
  if (ATLAS.counts) {
    setStatus(
      `Workbench ready · ${ATLAS.counts.transcripts} transcripts & ${ATLAS.counts.papers} primary papers indexed.`
    );
  }
})();
