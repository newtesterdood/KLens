(function (global) {
  "use strict";

  function escapeHtml(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function installPopoverHintFallback() {
    if (typeof document === "undefined") return;
    const probe = document.createElement("div");
    if ("popover" in probe) {
      probe.popover = "hint";
      if (probe.popover !== "hint") {
        document.addEventListener(
          "beforetoggle",
          (e) => {
            const target = e.target;
            if (!target || !target.id) return;
            const isToggletip =
              target.getAttribute("popover") === "hint" &&
              document.querySelector(`[popovertarget="${CSS.escape(target.id)}"]`);
            if (e.newState === "open" && isToggletip) {
              target.popover = "auto";
            }
          },
          true
        );
      }
    }

    document.addEventListener(
      "toggle",
      (e) => {
        const target = e.target;
        if (!target || !target.id) return;
        const triggers = document.querySelectorAll(
          `[popovertarget="${CSS.escape(target.id)}"], [interestfor="${CSS.escape(target.id)}"]`
        );
        const expanded = e.newState === "open" ? "true" : "false";
        triggers.forEach((tr) => {
          if (tr.hasAttribute("popovertarget")) {
            tr.setAttribute("aria-expanded", expanded);
          }
        });
      },
      true
    );
  }

  function boot() {
    installPopoverHintFallback();

    const bundle = global.__KLENS_BUNDLE__;
    let root = document.getElementById("klens-app");
    if (!root) {
      root = document.createElement("div");
      root.id = "klens-app";
      document.body.appendChild(root);
    }
    root.className = "klens-shell";

    if (!bundle || !Array.isArray(bundle.rounds)) {
      root.innerHTML = `<div style="padding:24px;color:#94a3b8;">No KLens bundle found on <code>window.__KLENS_BUNDLE__</code>.</div>`;
      return;
    }

    const meta = bundle.meta || {};
    const summary = meta.summary || {};
    const defaultLens =
      global.__KLENS_DEFAULT_LENS__ || meta.default_lens || "dynamics";
    const store = global.KLensState.createStore(bundle, defaultLens);
    const ROUNDS = bundle.rounds || [];
    const SPEAKERS = bundle.speakers || [];
    const BASINS = bundle.basins || [];
    const T = ROUNDS.length;
    const N = SPEAKERS.length;

    const titleText = meta.title || "KLens Concept Manifold & Furnas Explorer";
    const varSum = Array.isArray(meta.pc_variance_explained)
      ? Math.round(meta.pc_variance_explained.reduce((a, b) => a + Number(b || 0), 0) * 100)
      : null;
    const subText =
      meta.subtitle ||
      `${T} rounds · ${N} speakers${varSum !== null ? ` · PCA ${varSum}% var` : ""}`;

    root.innerHTML = `
      <header class="klens-topbar">
        <div class="tb-brand">
          <div class="tb-mark" aria-hidden="true">K</div>
          <div class="tb-titles">
            <h1 class="tb-title">${escapeHtml(titleText)}</h1>
            <span class="tb-sub">${escapeHtml(subText)}</span>
          </div>
        </div>
        <div class="tb-controls">
          <button type="button" class="tb-pill tb-pill-btn" id="klens-pill-regime" title="Click to open Conformal certification lens">
            <span class="tb-dot"></span>
            <span id="klens-regime-text">Analyzing</span>
          </button>
          <span class="tb-pill tb-pill-verdict" id="klens-pill-verdict" hidden></span>
          <button type="button" class="tb-pill tb-pill-btn tb-pill-mono" id="klens-pill-lambda" title="Subdominant Koopman eigenvalue |λ₂|">|λ₂| = —</button>
          <span class="tb-pill tb-pill-mono" id="klens-pill-wf">WF = —</span>
          <button type="button" class="tb-pill tb-pill-btn" id="klens-btn-provenance" aria-haspopup="dialog"><span class="lbl-full">Provenance</span><span class="lbl-short">Prov</span></button>
          <button type="button" class="tb-pill tb-pill-btn" id="klens-btn-copy-cli"><span class="lbl-full">Copy CLI</span><span class="lbl-short">CLI</span></button>
          <button
            type="button"
            class="tb-help-btn"
            id="klens-btn-help"
            interestfor="klens-help-tip"
            popovertarget="klens-help-tip"
            popovertargetaction="show"
            aria-label="How to read and navigate KLens"
            aria-expanded="false"
          >?</button>
          <div id="klens-help-tip" popover="hint" role="tooltip" class="klens-help-popover">
            <strong>4-Fisheye Furnas Controls</strong>
            <ul>
              <li><strong>Click orb / row</strong>: commit Participant Follow Mode (full path, ally &amp; antipode tethers, ghost silence rings).</li>
              <li><strong>Shift + Click</strong>: Dual-Focus Contrast with live d-space semantic geodesic &amp; angle.</li>
              <li><strong>Timeline drag</strong>: brush a temporal range [t₀, t₁]; use <strong>◀ Spoken ▶</strong> to step through focused turns.</li>
              <li><strong>Keys</strong>: Space play/pause · ←/→ step · W Wells/Peaks · 1/2/3 camera · ⌘K all 20 views · F fullscreen.</li>
            </ul>
          </div>
          <button type="button" class="tb-pill tb-pill-btn" id="klens-btn-fullscreen" aria-label="Toggle fullscreen"><span class="lbl-full">⛶ Full</span><span class="lbl-short">⛶</span></button>
        </div>
      </header>

      <main class="klens-stage-col" id="klens-stage-col">
        <section class="klens-l2-stage" id="klens-l2-stage" hidden aria-label="Active 2D analytical lens">
          <div class="l2-hdr">
            <div class="l2-hdr-left">
              <span class="l2-title" id="klens-l2-title">Lens</span>
              <span class="l2-focus-chip" id="klens-l2-focus" hidden></span>
            </div>
            <div class="l2-hdr-actions">
              <button type="button" class="l2-btn active" id="klens-btn-export-theme" title="Toggle Paper (white) vs Dark theme for SVG exports">Theme: Paper</button>
              <button type="button" class="l2-btn" id="klens-btn-export-svg">Export SVG</button>
              <button type="button" class="l2-btn" id="klens-btn-export-dossier" title="Export full multi-panel publication dossier SVG">Dossier SVG</button>
              <button type="button" class="l2-btn l2-btn-primary" id="klens-btn-return-3d">Return to 3D</button>
            </div>
          </div>
          <div class="klens-l2-svg-host" id="klens-l2-svg-host"></div>
        </section>
        <div class="klens-stage3d-wrap" id="klens-stage3d-wrap"></div>
        <button type="button" class="klens-fs-exit-btn" id="klens-btn-fs-exit">✕ Exit Full</button>
      </main>

      <aside class="klens-rail" id="klens-rail" aria-label="Marginalia inspector"></aside>
      <section class="klens-timeline-bar" id="klens-timeline" aria-label="Fisheye timeline"></section>
      <nav class="klens-lens-dock" id="klens-lens-dock" aria-label="Lens switcher"></nav>
    `;

    const toastEl = document.createElement("div");
    toastEl.className = "klens-toast";
    toastEl.setAttribute("role", "status");
    toastEl.setAttribute("aria-live", "polite");
    document.body.appendChild(toastEl);

    let toastTimer = null;
    function showToast(msg) {
      toastEl.textContent = msg;
      toastEl.classList.add("is-visible");
      if (toastTimer) clearTimeout(toastTimer);
      toastTimer = setTimeout(() => toastEl.classList.remove("is-visible"), 2000);
    }

    function copyText(text, successMsg) {
      const done = () => showToast(successMsg || "Copied!");
      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        navigator.clipboard
          .writeText(text)
          .then(done)
          .catch(() => {
            fallbackCopy(text);
            done();
          });
      } else {
        fallbackCopy(text);
        done();
      }
    }

    function fallbackCopy(text) {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand("copy");
      } catch (_) {}
      ta.remove();
    }

    const regimePill = root.querySelector("#klens-pill-regime");
    const regimeText = root.querySelector("#klens-regime-text");
    const verdictPill = root.querySelector("#klens-pill-verdict");
    const lambdaPill = root.querySelector("#klens-pill-lambda");
    const wfPill = root.querySelector("#klens-pill-wf");
    const provBtn = root.querySelector("#klens-btn-provenance");
    const copyCliBtn = root.querySelector("#klens-btn-copy-cli");
    const fsBtn = root.querySelector("#klens-btn-fullscreen");
    const fsExitBtn = root.querySelector("#klens-btn-fs-exit");

    const l2Stage = root.querySelector("#klens-l2-stage");
    const l2Title = root.querySelector("#klens-l2-title");
    const l2FocusChip = root.querySelector("#klens-l2-focus");
    const l2SvgHost = root.querySelector("#klens-l2-svg-host");
    const exportThemeBtn = root.querySelector("#klens-btn-export-theme");
    const exportSvgBtn = root.querySelector("#klens-btn-export-svg");
    const exportDossierBtn = root.querySelector("#klens-btn-export-dossier");
    const return3dBtn = root.querySelector("#klens-btn-return-3d");
    let exportTheme = "paper";

    const stage3dWrap = root.querySelector("#klens-stage3d-wrap");
    const railHost = root.querySelector("#klens-rail");
    const timelineHost = root.querySelector("#klens-timeline");
    const lensDockHost = root.querySelector("#klens-lens-dock");

    const stage3d = global.KLensStage3D.mount(stage3dWrap, bundle, store);
    const timeline = global.KLensTimeline.mount(timelineHost, bundle, store);
    const marginalia = global.KLensMarginalia.mount(railHost, bundle, store);
    const lensStrip = global.KLensLensStrip.mount(lensDockHost, bundle, store, { copyText });

    let currentSvgEl = null;

    function buildLensState(st) {
      return {
        focus: st.focus.slice(),
        focusSpeakerId: st.focus.length > 0 ? st.focus[0] : null,
        compareSpeakerId: st.focus.length > 1 ? st.focus[1] : null,
        basinFocus: st.basinFocus,
        hoveredSpeaker: st.hoveredSpeaker,
        terrainMode: st.terrainMode,
        activeLens: st.activeLens,
        time: {
          now: st.time.now,
          roundFloat: st.time.roundFloat,
          range: st.time.range ? st.time.range.slice() : null,
        },
        roundIndex: st.time.now,
        onFocusSpeaker: (sid, shiftKey) => store.commitSpeakerFocus(sid, Boolean(shiftKey)),
        onFocusBasin: (bid) => store.commitBasinFocus(bid),
        onSeekRound: (rIdx) => store.setRound(rIdx, true),
      };
    }

    function renderActiveLensStage() {
      const st = store.getState();
      const key = st.activeLens || "dynamics";
      const is3D = key === "dynamics";

      l2Stage.hidden = is3D;
      stage3d.setPipMode(!is3D);

      if (is3D) {
        currentSvgEl = null;
        return;
      }

      const viewMeta =
        (global.KLensDoi &&
          global.KLensDoi.ALL_20_VIEWS.find((v) => v.key === key)) || { label: key };
      l2Title.textContent = `${viewMeta.label} Lens`;
      exportDossierBtn.hidden = !Object.prototype.hasOwnProperty.call(DOSSIER_HEIGHTS, key);

      if (st.focus.length === 2) {
        const sA = store.speakerById.get(st.focus[0]);
        const sB = store.speakerById.get(st.focus[1]);
        l2FocusChip.hidden = false;
        l2FocusChip.textContent = `${(sA && sA.short_name) || st.focus[0]} vs ${(sB && sB.short_name) || st.focus[1]}`;
      } else if (st.focus.length === 1) {
        const sA = store.speakerById.get(st.focus[0]);
        l2FocusChip.hidden = false;
        l2FocusChip.textContent = `Focus: ${(sA && sA.short_name) || st.focus[0]}`;
      } else if (st.basinFocus !== null) {
        const bObj = BASINS.find((b, idx) => (b.id !== undefined ? b.id : idx) === st.basinFocus);
        l2FocusChip.hidden = false;
        l2FocusChip.textContent = `Basin: ${(bObj && bObj.label) || st.basinFocus}`;
      } else {
        l2FocusChip.hidden = true;
      }

      const lensesRegistry = global.KLensLenses || {};
      const renderer = lensesRegistry[key];
      l2SvgHost.innerHTML = "";
      currentSvgEl = null;

      if (!renderer || typeof renderer.render !== "function") {
        l2SvgHost.innerHTML = `<div class="ctx-empty">Lens renderer "${escapeHtml(key)}" is not loaded.</div>`;
        return;
      }

      const w = Math.max(320, Math.round(l2SvgHost.clientWidth || 860));
      const h = Math.max(240, Math.round(l2SvgHost.clientHeight || 540));
      try {
        const svgNode = renderer.render(bundle, buildLensState(st), { width: w, height: h });
        if (svgNode && svgNode.nodeType) {
          svgNode.style.width = "100%";
          svgNode.style.height = "100%";
          l2SvgHost.appendChild(svgNode);
          currentSvgEl = svgNode;
        } else if (svgNode && typeof svgNode.toXml === "function") {
          l2SvgHost.innerHTML = svgNode.toXml();
          currentSvgEl = l2SvgHost.querySelector("svg");
        }
      } catch (err) {
        l2SvgHost.innerHTML = `<div class="ctx-empty">Unable to render ${escapeHtml(key)} lens.</div>`;
        if (typeof console !== "undefined" && console.error) console.error(err);
      }
    }

    function updateTopbarMetrics() {
      const st = store.getState();
      root.dataset.mobileTab = st.mobileTab;
      if (T === 0) return;
      const rObj = ROUNDS[st.time.now] || ROUNDS[T - 1];
      const regCol = rObj.regime_color || summary.final_regime_color || "#38bdf8";
      const regLbl = rObj.regime_label || summary.final_regime_label || rObj.regime || "Active";
      regimePill.style.color = regCol;
      regimePill.style.borderColor = regCol;
      regimeText.textContent = regLbl;

      const projLbl = rObj.projected_turns_label || summary.final_projected_label || "";
      if (verdictPill) {
        verdictPill.hidden = !projLbl;
        verdictPill.textContent = projLbl;
      }

      const lam = rObj.lambda_2 !== undefined ? rObj.lambda_2 : rObj.lambda2;
      lambdaPill.textContent =
        typeof lam === "number" && Number.isFinite(lam) ? `|λ₂| = ${Math.abs(lam).toFixed(3)}` : "|λ₂| = n/a";

      const wf = rObj.walk_forward_conf !== undefined ? rObj.walk_forward_conf : summary.final_walk_forward_confidence;
      wfPill.textContent =
        typeof wf === "number" && Number.isFinite(wf) ? `WF = ${Math.round(wf * 100)}%` : "WF = n/a";
    }

    function setFullscreen(active) {
      const next = Boolean(active);
      document.body.classList.toggle("is-fullscreen", next);
      fsBtn.innerHTML = next
        ? '<span class="lbl-full">✕ Exit</span><span class="lbl-short">✕</span>'
        : '<span class="lbl-full">⛶ Full</span><span class="lbl-short">⛶</span>';
      fsBtn.classList.toggle("active", next);
      global.requestAnimationFrame(() => {
        stage3d.resize();
        renderActiveLensStage();
        timeline.render();
      });
    }

    function toggleFullscreen() {
      const next = !document.body.classList.contains("is-fullscreen");
      setFullscreen(next);
      try {
        if (next && document.documentElement.requestFullscreen && !document.fullscreenElement) {
          const p = document.documentElement.requestFullscreen();
          if (p && typeof p.catch === "function") p.catch(() => {});
        } else if (!next && document.fullscreenElement && document.exitFullscreen) {
          const p = document.exitFullscreen();
          if (p && typeof p.catch === "function") p.catch(() => {});
        }
      } catch (_) {}
    }

    document.addEventListener("fullscreenchange", () => {
      if (!document.fullscreenElement && document.body.classList.contains("is-fullscreen")) {
        setFullscreen(false);
      } else {
        global.requestAnimationFrame(() => {
          stage3d.resize();
          renderActiveLensStage();
        });
      }
    });

    regimePill.addEventListener("click", () => store.setActiveLens("conformal"));
    lambdaPill.addEventListener("click", () => store.setActiveLens("conformal"));
    provBtn.addEventListener("click", () => lensStrip.openProvenanceDialog());
    copyCliBtn.addEventListener("click", () => copyText(store.buildCliCommand(), "Copied CLI command"));
    fsBtn.addEventListener("click", toggleFullscreen);
    fsExitBtn.addEventListener("click", () => toggleFullscreen());
    return3dBtn.addEventListener("click", () => store.setActiveLens("dynamics"));
    const DOSSIER_HEIGHTS = {
      triad: 1080,
      conformal: 1080,
      rigor: 1120,
      integrity: 1100,
      paths: 1080,
      flow: 1040,
      footprints: 960,
    };

    function downloadRenderedSvg(density) {
      const st = store.getState();
      const key = st.activeLens || "dynamics";
      const lensesRegistry = global.KLensLenses || {};
      const renderer = lensesRegistry[key];
      const svgLib = global.KLensSvg;
      if (!renderer || typeof renderer.render !== "function" || !svgLib) {
        if (currentSvgEl && lensStrip.exportSvgElement(currentSvgEl, `klens_${key}.svg`)) {
          showToast(`Exported klens_${key}.svg`);
        }
        return;
      }
      const isDossier = density === "dossier" && Object.prototype.hasOwnProperty.call(DOSSIER_HEIGHTS, key);
      const w = 1200;
      const h = isDossier ? DOSSIER_HEIGHTS[key] : 760;
      const xml = svgLib.withTheme(exportTheme, () => {
        const vnode = renderer.render(bundle, buildLensState(st), {
          width: w,
          height: h,
          density: isDossier ? "dossier" : "compact",
          theme: exportTheme,
          virtual: true,
        });
        return svgLib.serialize(vnode);
      });
      const suffix = (isDossier ? "_dossier" : "") + (exportTheme === "paper" ? "_paper" : "");
      const filename = `klens_${key}${suffix}.svg`;
      const blob = new Blob([xml], { type: "image/svg+xml;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      showToast(`Exported ${filename}`);
    }

    exportThemeBtn.addEventListener("click", () => {
      exportTheme = exportTheme === "dark" ? "paper" : "dark";
      exportThemeBtn.textContent = exportTheme === "paper" ? "Theme: Paper" : "Theme: Dark";
      exportThemeBtn.classList.toggle("active", exportTheme === "paper");
    });

    exportSvgBtn.addEventListener("click", () => downloadRenderedSvg("compact"));
    exportDossierBtn.addEventListener("click", () => downloadRenderedSvg("dossier"));

    l2SvgHost.addEventListener("click", (e) => {
      const spkNode = e.target.closest("[data-speaker-id]");
      if (spkNode) {
        const sid = Number(spkNode.dataset.speakerId);
        store.commitSpeakerFocus(Number.isNaN(sid) ? spkNode.dataset.speakerId : sid, e.shiftKey);
        return;
      }
      const bNode = e.target.closest("[data-basin-id]");
      if (bNode) {
        const bid = Number(bNode.dataset.basinId);
        store.commitBasinFocus(Number.isNaN(bid) ? bNode.dataset.basinId : bid);
        return;
      }
      const rNode = e.target.closest("[data-round-index]");
      if (rNode) {
        const rIdx = Number(rNode.dataset.roundIndex);
        if (!Number.isNaN(rIdx)) store.setRound(rIdx, true);
      }
    });

    const l2ResizeObs = new ResizeObserver(() => {
      if (!l2Stage.hidden) renderActiveLensStage();
    });
    l2ResizeObs.observe(l2SvgHost);

    global.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        lensStrip.openViewsDialog();
        return;
      }
      if (lensStrip.hasOpenDialog()) return;
      const tag = e.target && e.target.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;

      if (e.code === "Space") {
        e.preventDefault();
        store.togglePlay();
      } else if (e.code === "ArrowRight") {
        e.preventDefault();
        store.setRound(Math.min(T - 1, store.getState().time.now + 1), true);
      } else if (e.code === "ArrowLeft") {
        e.preventDefault();
        store.setRound(Math.max(0, store.getState().time.now - 1), true);
      } else if (e.key === "1") {
        store.setCameraPreset("iso");
      } else if (e.key === "2") {
        store.setCameraPreset("top");
      } else if (e.key === "3") {
        store.setCameraPreset("side");
      } else if (e.key === "w" || e.key === "W") {
        store.setTerrainMode(store.getState().terrainMode === "wells" ? "peaks" : "wells");
      } else if (e.key === "f" || e.key === "F") {
        toggleFullscreen();
      } else if (e.key === "Escape") {
        if (document.body.classList.contains("is-fullscreen")) {
          setFullscreen(false);
        } else {
          store.clearFocus();
        }
      }
    });

    let lastLensRound = -1;
    store.subscribe((st, meta) => {
      if (meta.hoverOnly) return;
      updateTopbarMetrics();
      if (meta.playingTick && st.time.now === lastLensRound) return;
      lastLensRound = st.time.now;
      if (
        meta.lensChanged ||
        meta.focusChanged ||
        meta.roundChanged ||
        meta.rangeChanged ||
        meta.terrainModeChanged
      ) {
        renderActiveLensStage();
      }
    });

    updateTopbarMetrics();
    renderActiveLensStage();

    const api = {
      ready: true,
      setRound: (rFloat) => store.setRound(Number(rFloat), true),
      setFocus: (ids) => store.setFocus(ids),
      clearFocus: () => store.clearFocus(),
      setBasinFocus: (bid) => store.commitBasinFocus(bid),
      setLens: (key) => store.setActiveLens(key),
      setTerrainMode: (mode) => store.setTerrainMode(mode),
      setCameraMode: (mode) => store.setCameraMode(mode),
      setCameraPreset: (preset) => store.setCameraPreset(preset),
      setOrbitAngles: (az, pol, dist) => stage3d.setOrbitAngles(az, pol, dist),
      setRailTab: (tab) => store.setRailTab(tab),
      setMobileTab: (tab) => store.setMobileTab(tab),
      setContextMode: (mode) => store.setContextMode(mode),
      setRange: (range) => store.setRange(range),
      setOptions: (opts) => {
        const o = opts || {};
        if (typeof o.terrain === "boolean") store.setOption("showTerrain", o.terrain);
        if (typeof o.tethers === "boolean") store.setOption("showTethers", o.tethers);
        if (typeof o.forecast === "boolean") store.setOption("showForecast", o.forecast);
        if (typeof o.trails === "boolean") store.setOption("showTrails", o.trails);
        if (o.terrainMode === "wells" || o.terrainMode === "peaks") store.setTerrainMode(o.terrainMode);
      },
      toggleFullscreen,
      setFullscreen,
      openViews: () => lensStrip.openViewsDialog(),
      openProvenance: () => lensStrip.openProvenanceDialog(),
      copyCli: () => {
        const cmd = store.buildCliCommand();
        copyText(cmd, "Copied CLI command");
        return cmd;
      },
      getCliCommand: () => store.buildCliCommand(),
      renderNow: () => {
        stage3d.renderNow();
        renderActiveLensStage();
        timeline.render();
        marginalia.render();
        lensStrip.render();
      },
      getState: () => {
        const st = store.getState();
        return {
          focus: st.focus.slice(),
          basinFocus: st.basinFocus,
          activeLens: st.activeLens,
          terrainMode: st.terrainMode,
          cameraMode: st.cameraMode,
          cameraPreset: st.cameraPreset,
          railTab: st.railTab,
          mobileTab: st.mobileTab,
          contextMode: st.contextMode,
          isPlaying: st.isPlaying,
          time: {
            now: st.time.now,
            roundFloat: st.time.roundFloat,
            range: st.time.range ? st.time.range.slice() : null,
          },
        };
      },
      getSummary: () => {
        const st = store.getState();
        return {
          ready: true,
          nRounds: T,
          nSpeakers: N,
          currentRound: st.time.roundFloat,
          terrainMode: st.terrainMode,
          activeLens: st.activeLens,
          focus: st.focus.slice(),
          basinFocus: st.basinFocus,
          finalRegime: summary.final_regime || (ROUNDS[T - 1] && ROUNDS[T - 1].regime) || null,
          finalLabel:
            summary.final_projected_label ||
            (ROUNDS[T - 1] && ROUNDS[T - 1].projected_turns_label) ||
            null,
          basins: BASINS.map((b) => b.label),
        };
      },
    };

    global.KLENS_FURNAS = api;
    global.KLENS_DYNAMICS = api;
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot, { once: true });
  } else {
    boot();
  }
})(window);
