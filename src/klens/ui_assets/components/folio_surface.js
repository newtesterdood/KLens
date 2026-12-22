(function (global) {
  "use strict";

  function esc(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function num(v, fallback) {
    const n = Number(v);
    return Number.isFinite(n) ? n : fallback == null ? 0 : fallback;
  }

  function clamp(v, lo, hi) {
    const n = num(v, lo);
    return n < lo ? lo : n > hi ? hi : n;
  }

  function fmt(v, digits) {
    const n = Number(v);
    if (!Number.isFinite(n)) return "—";
    return n.toFixed(digits == null ? 2 : digits);
  }

  function trunc(str, max) {
    const s = String(str == null ? "" : str).replace(/\s+/g, " ").trim();
    if (!max || s.length <= max) return s;
    return s.slice(0, max - 1).trimEnd() + "…";
  }

  const BEDROCK_VIEWS = [
    { key: "applicability", group: "bedrock", label: "Applicability", desc: "Tier stability & n/a gating" },
    { key: "placebos", group: "bedrock", label: "Placebos", desc: "LOTO cohesion & directionality" },
    { key: "congruence", group: "bedrock", label: "Congruence", desc: "Mask-null & perturbation audit" },
    { key: "encoder", group: "bedrock", label: "Encoder", desc: "Backbone & NLI calibration" },
    { key: "provenance", group: "bedrock", label: "Provenance", desc: "14-paper scientific lineage" },
  ];

  const ATLAS_FAMILIES = [
    { id: "space", label: "01 · Space" },
    { id: "participants", label: "02 · Voices" },
    { id: "tensions", label: "03 · Tensions" },
    { id: "certify", label: "04 · Certify" },
    { id: "bedrock", label: "05 · Bedrock" },
  ];

  const DOSSIER_HEIGHTS = {
    triad: 1080,
    conformal: 1080,
    rigor: 1120,
    integrity: 1100,
    paths: 1080,
    flow: 1040,
    footprints: 960,
    spectrum: 1100,
    basins: 1100,
    geometry: 1120,
    leverage: 1080,
    channels: 1160,
    narrative: 1080,
    shortcut: 1000,
    fields: 1080,
    envelopes: 1080,
    ribbons: 1040,
    evolution: 1040,
    telemetry: 1040,
    diagnostic: 1060,
    applicability: 1040,
    placebos: 1060,
    congruence: 1060,
    encoder: 1040,
    provenance: 1060,
  };

  const WW_PRESETS = {
    survey: { label: "Survey", minNorm: 0.0, gamma: 0.85, desc: "Broad saliency window showing full cast context" },
    tension: { label: "Tension", minNorm: 0.25, gamma: 1.0, desc: "Working window focused on active tension and shifts" },
    outlier: { label: "Outlier", minNorm: 0.55, gamma: 1.25, desc: "Narrow high-level window isolating peak dissenters" },
  };

  function roleInkVar(roleKey) {
    if (roleKey === "contrarian") return "var(--f-sienna)";
    if (roleKey === "orthogonal" || roleKey === "outlier") return "var(--f-ochre)";
    if (roleKey === "procedural") return "var(--f-indigo)";
    return "var(--f-sage)";
  }

  function canonicalRole(profile) {
    const p = profile || {};
    if (p.isProcedural) return "procedural";
    const r = String(p.role || p.triadRole || "consensus").toLowerCase();
    if (r.includes("contra")) return "contrarian";
    if (r.includes("ortho")) return "orthogonal";
    if (r.includes("out")) return "outlier";
    return "consensus";
  }

  function regimeInkVar(regime) {
    const r = String(regime || "").toUpperCase();
    if (r.includes("CONVERG")) return "var(--f-sage)";
    if (r.includes("DIVERG") || r.includes("POLAR") || r.includes("DISSOL")) return "var(--f-sienna)";
    if (r.includes("META") || r.includes("LOCK") || r.includes("PIVOT")) return "var(--f-ochre)";
    return "var(--f-indigo)";
  }

  function polarPoint(cx, cy, r, deg) {
    const rad = ((deg - 90) * Math.PI) / 180;
    return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
  }

  function arcPath(cx, cy, r, startDeg, sweepDeg) {
    const sweep = clamp(sweepDeg, 8, 352);
    const p0 = polarPoint(cx, cy, r, startDeg);
    const p1 = polarPoint(cx, cy, r, startDeg + sweep);
    const large = sweep > 180 ? 1 : 0;
    return `M ${p0.x.toFixed(1)} ${p0.y.toFixed(1)} A ${r.toFixed(1)} ${r.toFixed(1)} 0 ${large} 1 ${p1.x.toFixed(1)} ${p1.y.toFixed(1)}`;
  }

  function starPath(cx, cy, ro, ri) {
    const pts = [];
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI) / 4 - Math.PI / 2;
      const rad = i % 2 === 0 ? ro : ri;
      pts.push(`${i === 0 ? "M" : "L"} ${(cx + rad * Math.cos(a)).toFixed(1)} ${(cy + rad * Math.sin(a)).toFixed(1)}`);
    }
    return pts.join(" ") + " Z";
  }

  function buildVoiceGlyphSvg(profile, spoken, size) {
    const s = size || 54;
    const cx = s / 2;
    const cy = s / 2;
    const rRing = s * 0.37;
    const rCore = s * 0.145;
    const roleKey = canonicalRole(profile);
    const ink = roleInkVar(roleKey);
    const anchorNorm = clamp(profile && profile.anchoringNorm != null ? profile.anchoringNorm : 0.45, 0.12, 1.0);
    const uptakeNorm = clamp(profile && profile.uptakeNorm != null ? profile.uptakeNorm : 0.4, 0.12, 1.0);
    const sweep = 42 + anchorNorm * 304;
    const haloR = rCore + uptakeNorm * (s * 0.2);

    let coreShape = "";
    const fillAttr = spoken ? ink : "var(--f-paper)";
    const strokeDash = spoken ? "" : ' stroke-dasharray="2.4,2"';
    if (roleKey === "contrarian") {
      const h = rCore * 1.25;
      coreShape = `<polygon points="${cx.toFixed(1)},${(cy - h).toFixed(1)} ${(cx - h).toFixed(1)},${(cy + h * 0.85).toFixed(1)} ${(cx + h).toFixed(1)},${(cy + h * 0.85).toFixed(1)}" fill="${fillAttr}" stroke="${ink}" stroke-width="1.6"${strokeDash} />`;
    } else if (roleKey === "orthogonal") {
      coreShape = `<path d="${starPath(cx, cy, rCore * 1.38, rCore * 0.5)}" fill="${fillAttr}" stroke="${ink}" stroke-width="1.4"${strokeDash} />`;
    } else if (roleKey === "outlier") {
      const h = rCore * 1.25;
      coreShape = `<polygon points="${cx.toFixed(1)},${(cy - h).toFixed(1)} ${(cx + h).toFixed(1)},${cy.toFixed(1)} ${cx.toFixed(1)},${(cy + h).toFixed(1)} ${(cx - h).toFixed(1)},${cy.toFixed(1)}" fill="${fillAttr}" stroke="${ink}" stroke-width="1.5"${strokeDash} />`;
    } else {
      coreShape = `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${rCore.toFixed(1)}" fill="${fillAttr}" stroke="${ink}" stroke-width="1.6"${strokeDash} />`;
    }

    const stamp =
      roleKey === "procedural"
        ? `<circle cx="${cx.toFixed(1)}" cy="${(cy - rRing - 3).toFixed(1)}" r="2.3" fill="none" stroke="var(--f-indigo)" stroke-width="1.2" />`
        : roleKey === "orthogonal"
          ? `<polygon points="${cx.toFixed(1)},${(cy - rRing - 5.2).toFixed(1)} ${(cx - 2.6).toFixed(1)},${(cy - rRing - 1).toFixed(1)} ${(cx + 2.6).toFixed(1)},${(cy - rRing - 1).toFixed(1)}" fill="var(--f-ochre)" />`
          : "";

    return (
      `<svg width="${s}" height="${s}" viewBox="0 0 ${s} ${s}" aria-hidden="true" style="flex-shrink:0;display:block;">` +
      `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${haloR.toFixed(1)}" fill="${ink}" fill-opacity="${(0.08 + uptakeNorm * 0.14).toFixed(2)}" />` +
      `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${rRing.toFixed(1)}" fill="none" stroke="var(--f-rule-strong)" stroke-width="0.8" stroke-dasharray="2,2.4" />` +
      `<path d="${arcPath(cx, cy, rRing, 0, sweep)}" fill="none" stroke="${ink}" stroke-width="1.9" stroke-linecap="round"${profile && profile.lowConfidence ? ' stroke-dasharray="3,2"' : ""} />` +
      stamp +
      coreShape +
      `</svg>`
    );
  }

  function mount(hostEl, bundle, store, opts) {
    const options = opts || {};
    const onSwitchSurface = typeof options.onSwitchSurface === "function" ? options.onSwitchSurface : null;
    const onSwitchObservatory =
      typeof options.onSwitchObservatory === "function"
        ? options.onSwitchObservatory
        : onSwitchSurface
          ? () => onSwitchSurface("observatory")
          : null;
    const onSwitchJourney =
      typeof options.onSwitchJourney === "function"
        ? options.onSwitchJourney
        : onSwitchSurface
          ? () => onSwitchSurface("journey")
          : null;
    const copyText = typeof options.copyText === "function" ? options.copyText : null;

    const meta = (bundle && bundle.meta) || {};
    const summary = meta.summary || {};
    const ROUNDS = (bundle && Array.isArray(bundle.rounds)) ? bundle.rounds : [];
    const SPEAKERS = (bundle && Array.isArray(bundle.speakers)) ? bundle.speakers : [];
    const BASINS = (bundle && Array.isArray(bundle.basins)) ? bundle.basins : [];
    const BLOCKS = (bundle && bundle.context_track && Array.isArray(bundle.context_track.blocks))
      ? bundle.context_track.blocks
      : [];
    const PROV = (bundle && bundle.provenance) || {};
    const T = ROUNDS.length;
    const N = SPEAKERS.length;

    const SPEAKER_PROFILES =
      global.KLensGlyphs && typeof global.KLensGlyphs.buildSpeakerProfileMap === "function"
        ? global.KLensGlyphs.buildSpeakerProfileMap(bundle)
        : new Map();

    const blocksByRoundIdx = new Map();
    const roundIdToIdx = new Map();
    for (let i = 0; i < T; i++) {
      const rId = ROUNDS[i] && ROUNDS[i].round_id != null ? Number(ROUNDS[i].round_id) : i + 1;
      roundIdToIdx.set(rId, i);
      blocksByRoundIdx.set(i, []);
    }
    for (let i = 0; i < BLOCKS.length; i++) {
      const blk = BLOCKS[i];
      if (!blk) continue;
      let rIdx = blk.round_index != null ? Number(blk.round_index) : roundIdToIdx.get(Number(blk.round_id));
      if (!Number.isFinite(rIdx)) rIdx = 0;
      rIdx = clamp(rIdx, 0, Math.max(0, T - 1));
      if (!blocksByRoundIdx.has(rIdx)) blocksByRoundIdx.set(rIdx, []);
      blocksByRoundIdx.get(rIdx).push(blk);
    }

    const speakerById = new Map();
    for (let i = 0; i < N; i++) {
      const sp = SPEAKERS[i];
      const sid = sp && sp.id != null ? sp.id : i;
      speakerById.set(sid, sp);
    }

    let activePlate = "broadsheet";
    let theme = "daylight";
    let orreryMode = "rounds";
    let prunePct = 25;
    let wwPreset = "tension";
    let slabDelta = 2;
    let scoutOpen = false;
    let atlasLensKey = "triad";
    let atlasDensity = "compact";
    let isVisible = false;

    const titleText = meta.title || "KLens Deliberation";
    const domainText = meta.domain ? String(meta.domain) : "deliberation";
    const encoderMeta = meta.encoder || {};
    const encoderLabel = [encoderMeta.mode || "tfidf", encoderMeta.backbone || ""].filter(Boolean).join(" · ");

    hostEl.className = "folio-root";
    hostEl.dataset.folioTheme = theme;
    hostEl.innerHTML = `
      <a class="folio-skip-link" href="#folio-main-content">Skip to Folio broadsheet</a>
      <header class="folio-masthead">
        <div class="folio-brand">
          <div class="folio-reg-mark" aria-hidden="true">
            <span class="folio-reg-dot" style="background:var(--f-indigo);"></span>
            <span class="folio-reg-dot" style="background:var(--f-sienna);"></span>
            <span class="folio-reg-dot" style="background:var(--f-sage);"></span>
            <span class="folio-reg-dot" style="background:var(--f-ochre);"></span>
          </div>
          <span class="folio-wordmark">KLens</span>
          <span class="folio-edition-tag">Folio</span>
          <span class="folio-specimen-stamp" title="${esc(titleText)}">
            <span>${esc(trunc(titleText, 34))} · ${T}r · ${N} voices</span>
          </span>
        </div>

        <nav class="folio-nav" aria-label="Folio plates">
          <button type="button" class="folio-nav-tab" data-plate="broadsheet" aria-pressed="true">01 · Broadsheet</button>
          <button type="button" class="folio-nav-tab" data-plate="tomograph" aria-pressed="false">02 · Round Tomograph</button>
          <button type="button" class="folio-nav-tab" data-plate="atlas" aria-pressed="false">03 · Analytical Atlas</button>
          <button type="button" class="folio-nav-tab" data-plate="specimen" aria-pressed="false">04 · Specimen Key</button>
        </nav>

        <div class="folio-masthead-actions">
          <button type="button" id="folio-theme-btn" class="folio-btn is-mono" aria-pressed="false" title="Switch between Daylight Broadsheet and Dusk Folio">☾ Dusk</button>
          <button type="button" id="folio-copy-cli" class="folio-btn is-mono" title="Copy exact reproducible KLens CLI command">Copy CLI</button>
          <button type="button" id="folio-export-csv" class="folio-btn is-mono" title="Download round telemetry CSV">CSV</button>
          <a id="folio-back-atlas" class="folio-btn is-mono" href="/" style="text-decoration:none;" hidden>← Atlas</a>
          ${onSwitchJourney ? '<button type="button" id="folio-switch-journey" class="folio-btn is-sage" title="Open the 3D Topological Journey Map">Journey ↗</button>' : ""}
          ${onSwitchObservatory ? '<button type="button" id="folio-switch-obs" class="folio-btn is-indigo" title="Return to the 3D Observatory Workbench">Observatory ↗</button>' : ""}
        </div>
      </header>

      <div class="folio-control-wrap">
        <div class="folio-control-strip">
          <div class="folio-strip-group">
            <button type="button" id="folio-prev-round" class="folio-btn is-mono" aria-label="Previous round">◀</button>
            <button type="button" id="folio-play-btn" class="folio-btn is-mono" aria-label="Play or pause rounds">▶ Play</button>
            <button type="button" id="folio-next-round" class="folio-btn is-mono" aria-label="Next round">▶</button>
            <label class="folio-ctrl-label" for="folio-round-slider">
              <span class="folio-ctrl-kicker">Round</span>
              <input id="folio-round-slider" type="range" min="0" max="${Math.max(0, T - 1)}" step="1" value="${Math.max(0, T - 1)}" style="width:110px;" />
              <span id="folio-round-readout" class="folio-mono" style="color:var(--f-sienna);font-weight:600;min-width:3.4rem;">R${T}/${T}</span>
            </label>
            <label class="folio-ctrl-label" for="folio-voice-select">
              <span class="folio-ctrl-kicker">Voice</span>
              <select id="folio-voice-select" class="folio-ctrl-select"></select>
            </label>
            <button type="button" id="folio-clear-focus" class="folio-btn" hidden>Reset Focus</button>
          </div>
          <div class="folio-strip-group" id="folio-telemetry-strip"></div>
        </div>
      </div>

      <main id="folio-main-content" class="folio-broadsheet" tabindex="-1">
        <section id="folio-plate-broadsheet" class="folio-emerge"></section>
        <section id="folio-plate-tomograph" class="folio-emerge folio-is-hidden"></section>
        <section id="folio-plate-atlas" class="folio-emerge folio-is-hidden"></section>
        <section id="folio-plate-specimen" class="folio-emerge folio-is-hidden"></section>
      </main>
    `;

    const navBtns = Array.from(hostEl.querySelectorAll(".folio-nav-tab"));
    const themeBtn = hostEl.querySelector("#folio-theme-btn");
    const switchJourneyBtn = hostEl.querySelector("#folio-switch-journey");
    const switchObsBtn = hostEl.querySelector("#folio-switch-obs");
    const prevRoundBtn = hostEl.querySelector("#folio-prev-round");
    const playBtn = hostEl.querySelector("#folio-play-btn");
    const nextRoundBtn = hostEl.querySelector("#folio-next-round");
    const roundSlider = hostEl.querySelector("#folio-round-slider");
    const roundReadout = hostEl.querySelector("#folio-round-readout");
    const voiceSelect = hostEl.querySelector("#folio-voice-select");
    const clearFocusBtn = hostEl.querySelector("#folio-clear-focus");
    const telemetryStrip = hostEl.querySelector("#folio-telemetry-strip");

    const plateSections = {
      broadsheet: hostEl.querySelector("#folio-plate-broadsheet"),
      tomograph: hostEl.querySelector("#folio-plate-tomograph"),
      atlas: hostEl.querySelector("#folio-plate-atlas"),
      specimen: hostEl.querySelector("#folio-plate-specimen"),
    };

    function populateVoiceSelect() {
      const st = store.getState();
      const selId = st.focus.length > 0 ? String(st.focus[0]) : "";
      const optsHtml = ['<option value="">All voices (room view)</option>'];
      for (let i = 0; i < N; i++) {
        const sp = SPEAKERS[i];
        const sid = sp && sp.id != null ? sp.id : i;
        const label = sp ? sp.name || sp.short_name || `Speaker ${i + 1}` : `Speaker ${i + 1}`;
        const role = sp && sp.triad_role ? ` · ${sp.triad_role}` : "";
        optsHtml.push(`<option value="${esc(sid)}"${String(sid) === selId ? " selected" : ""}>${esc(label)}${esc(role)}</option>`);
      }
      voiceSelect.innerHTML = optsHtml.join("");
    }

    function openAtlasLens(lensKey) {
      atlasLensKey = lensKey;
      setActivePlate("atlas");
    }

    function setActivePlate(plate) {
      if (!plateSections[plate]) return;
      activePlate = plate;
      navBtns.forEach((b) => {
        b.setAttribute("aria-pressed", b.dataset.plate === plate ? "true" : "false");
      });
      Object.keys(plateSections).forEach((k) => {
        plateSections[k].classList.toggle("folio-is-hidden", k !== plate);
      });
      renderCurrentPlate();
    }

    function setTheme(nextTheme) {
      theme = nextTheme === "dusk" ? "dusk" : "daylight";
      hostEl.dataset.folioTheme = theme;
      themeBtn.setAttribute("aria-pressed", theme === "dusk" ? "true" : "false");
      themeBtn.textContent = theme === "dusk" ? "☀ Daylight" : "☾ Dusk";
      if (isVisible) renderCurrentPlate();
    }

    function renderControlStrip() {
      const st = store.getState();
      const rIdx = clamp(st.time.now, 0, Math.max(0, T - 1));
      const rObj = ROUNDS[rIdx] || {};
      const rId = rObj.round_id != null ? rObj.round_id : rIdx + 1;

      roundSlider.value = String(rIdx);
      roundReadout.textContent = T > 0 ? `R${rId}/${T}` : "—";
      prevRoundBtn.disabled = rIdx <= 0;
      nextRoundBtn.disabled = rIdx >= T - 1;
      playBtn.textContent = st.isPlaying ? "❚❚ Pause" : "▶ Play";
      clearFocusBtn.hidden = st.focus.length === 0 && st.basinFocus === null;
      populateVoiceSelect();

      const lam = rObj.lambda_2 != null ? Math.abs(num(rObj.lambda_2, NaN)) : NaN;
      const kStar = rObj.k_star != null ? num(rObj.k_star, NaN) : NaN;
      const spread = rObj.spread_D != null ? num(rObj.spread_D, NaN) : NaN;
      const wf = rObj.walk_forward_conf != null ? num(rObj.walk_forward_conf, NaN) : NaN;
      const regLabel = rObj.regime_label || summary.final_regime_label || rObj.regime || "Active";
      const topo = rObj.topological_state || meta.terminal_topological_state || "Convergence";
      const regInk = regimeInkVar(rObj.regime || summary.final_regime);

      telemetryStrip.innerHTML = `
        <button type="button" class="folio-telemetry-btn" data-jump-lens="conformal" title="Open Conformal certification plate">
          <span class="folio-telemetry-dot" style="background:${regInk};"></span>
          <span>${esc(regLabel)}</span>
        </button>
        <button type="button" class="folio-telemetry-btn" data-jump-lens="rigor" title="Subdominant Koopman eigenvalue |λ₂|">
          <span>|λ₂| ${Number.isFinite(lam) ? lam.toFixed(3) : "—"}</span>
        </button>
        <button type="button" class="folio-telemetry-btn" data-jump-lens="channels" title="Effective reasoning channels K*">
          <span style="color:var(--f-ochre);">K* ${Number.isFinite(kStar) ? kStar.toFixed(2) : "—"}</span>
        </button>
        <button type="button" class="folio-telemetry-btn" data-jump-lens="paths" title="Semantic spread D(t)">
          <span>D ${Number.isFinite(spread) ? spread.toFixed(2) : "—"}</span>
        </button>
        <button type="button" class="folio-telemetry-btn" data-jump-lens="flow" title="Topological phase state">
          <span>${esc(topo)}${Number.isFinite(wf) ? ` · WF ${Math.round(wf * 100)}%` : ""}</span>
        </button>
      `;
    }

    function getRoundUtterances(rIdx) {
      const blocks = blocksByRoundIdx.get(rIdx) || [];
      if (blocks.length > 0) return blocks;
      const rObj = ROUNDS[rIdx];
      if (!rObj || !Array.isArray(rObj.speaker_states)) return [];
      const fallback = [];
      for (let i = 0; i < rObj.speaker_states.length; i++) {
        const s = rObj.speaker_states[i];
        if (!s || (!s.spoken && !s.quote)) continue;
        const sp = speakerById.get(s.speaker_id);
        fallback.push({
          speaker_id: s.speaker_id,
          speaker_name: sp ? sp.name : `Speaker ${s.speaker_id}`,
          text: s.quote || "(Spoke in this round)",
          kind: "utterance",
        });
      }
      return fallback;
    }

    function buildOrrerySvg(rIdx, st) {
      const W = 560;
      const H = 500;
      const cx = 280;
      const cy = 248;
      const rRim = 166;
      const rInner = 148;
      const startDeg = -225;
      const spanDeg = 270;
      const focusIds = st.focus || [];
      const threshold = prunePct / 100;

      const pieces = [];
      pieces.push(`<circle cx="${cx}" cy="${cy}" r="${rRim}" fill="none" stroke="var(--f-rule)" stroke-width="1" stroke-dasharray="2,3" />`);
      pieces.push(`<circle cx="${cx}" cy="${cy}" r="${rInner}" fill="none" stroke="var(--f-rule)" stroke-width="0.7" />`);

      if (orreryMode === "rounds") {
        const count = Math.max(1, T);
        const maxK = Math.max(1, ...ROUNDS.map((r) => num(r && r.k_star, 0)));
        const maxD = Math.max(0.1, ...ROUNDS.map((r) => num(r && r.spread_D, 0)));
        const nodes = [];

        for (let i = 0; i < T; i++) {
          const rObj = ROUNDS[i] || {};
          const frac = count === 1 ? 0.5 : i / (count - 1);
          const deg = startDeg + frac * spanDeg;
          const pt = polarPoint(cx, cy, rRim, deg);
          const ptIn = polarPoint(cx, cy, rInner, deg);
          const kNorm = clamp(num(rObj.k_star, 0) / maxK, 0.08, 1);
          const dNorm = clamp(num(rObj.spread_D, 0) / maxD, 0.08, 1);
          const coronaPt = polarPoint(cx, cy, rRim + 8 + kNorm * 36, deg);
          const lblPt = polarPoint(cx, cy, rRim + 54, deg);
          const isPivot = Boolean(rObj.is_pivot);
          const isActive = i === rIdx;
          const ink = isPivot ? "var(--f-ochre)" : regimeInkVar(rObj.regime);
          nodes.push({ i, rObj, deg, pt, ptIn, coronaPt, lblPt, kNorm, dNorm, isPivot, isActive, ink });
        }

        // Chords between consecutive rounds and pivot jumps
        for (let i = 1; i < nodes.length; i++) {
          const prev = nodes[i - 1];
          const curr = nodes[i];
          const deltaD = Math.abs(num(curr.rObj.spread_D, 0) - num(prev.rObj.spread_D, 0)) / maxD;
          const weight = clamp(deltaD * 2.2 + (curr.isPivot ? 0.55 : 0.15), 0.1, 1.0);
          const visible = weight >= threshold || curr.isActive || prev.isActive;
          const op = curr.isActive || prev.isActive ? 0.85 : visible ? 0.42 : 0.07;
          const chordInk = curr.isPivot ? "var(--f-ochre)" : num(curr.rObj.rate_r, 0) > 0 ? "var(--f-sage)" : "var(--f-sienna)";
          const dash = num(curr.rObj.rate_r, 0) > 0 ? ' stroke-dasharray="4,2.5"' : "";
          pieces.push(
            `<path d="M ${prev.ptIn.x.toFixed(1)} ${prev.ptIn.y.toFixed(1)} Q ${cx} ${cy} ${curr.ptIn.x.toFixed(1)} ${curr.ptIn.y.toFixed(1)}" fill="none" stroke="${chordInk}" stroke-width="${(1 + weight * 1.9).toFixed(1)}" stroke-opacity="${op.toFixed(2)}"${dash} />`
          );
        }

        // Outer K* corona + clickable round rim nodes
        const labelStep = T > 18 ? Math.ceil(T / 14) : 1;
        for (let i = 0; i < nodes.length; i++) {
          const n = nodes[i];
          const rId = n.rObj.round_id != null ? n.rObj.round_id : i + 1;
          pieces.push(
            `<line x1="${n.pt.x.toFixed(1)}" y1="${n.pt.y.toFixed(1)}" x2="${n.coronaPt.x.toFixed(1)}" y2="${n.coronaPt.y.toFixed(1)}" stroke="${n.isPivot ? "var(--f-ochre)" : "var(--f-indigo)"}" stroke-width="${n.isActive ? 2.4 : 1.5}" stroke-opacity="${n.isActive ? 0.95 : 0.58}" />`
          );
          if (n.isActive) {
            pieces.push(`<circle cx="${n.pt.x.toFixed(1)}" cy="${n.pt.y.toFixed(1)}" r="10.5" fill="var(--f-sienna-soft)" stroke="var(--f-sienna)" stroke-width="1.5" />`);
          }
          pieces.push(
            `<g data-orrery-round="${i}" style="cursor:pointer;" role="button" tabindex="0" aria-label="Round ${rId}, K* ${fmt(n.rObj.k_star, 2)}">` +
            `<circle cx="${n.pt.x.toFixed(1)}" cy="${n.pt.y.toFixed(1)}" r="${n.isActive ? 5.6 : n.isPivot ? 4.8 : 4.0}" fill="${n.ink}" stroke="var(--f-plate)" stroke-width="1.4" />` +
            `<circle cx="${n.pt.x.toFixed(1)}" cy="${n.pt.y.toFixed(1)}" r="13" fill="transparent" />` +
            `</g>`
          );
          if (i === 0 || i === T - 1 || n.isActive || n.isPivot || i % labelStep === 0) {
            pieces.push(
              `<text x="${n.lblPt.x.toFixed(1)}" y="${(n.lblPt.y + 3).toFixed(1)}" text-anchor="middle" font-family="var(--f-mono)" font-size="9.5" fill="${n.isActive ? "var(--f-sienna)" : "var(--f-ink-muted)"}" font-weight="${n.isActive ? 600 : 400}">R${rId}${n.isPivot ? "★" : ""}</text>`
            );
          }
        }

        const currR = ROUNDS[rIdx] || {};
        const currId = currR.round_id != null ? currR.round_id : rIdx + 1;
        pieces.push(
          `<text x="${cx}" y="${cy - 8}" text-anchor="middle" font-family="var(--f-serif)" font-size="16" fill="var(--f-ink)">Round ${currId}</text>` +
          `<text x="${cx}" y="${cy + 12}" text-anchor="middle" font-family="var(--f-mono)" font-size="10.5" fill="var(--f-ink-soft)">|λ₂| ${fmt(currR.lambda_2 != null ? Math.abs(currR.lambda_2) : NaN, 3)} · K* ${fmt(currR.k_star, 2)}</text>` +
          `<text x="${cx}" y="${cy + 30}" text-anchor="middle" font-family="var(--f-mono)" font-size="9.5" fill="var(--f-ink-muted)">${esc(currR.topological_state || "Active")} · D ${fmt(currR.spread_D, 2)}</text>`
        );
      } else {
        // Voices radial astrolabe: speakers around the arc + ally (sage) & antipode (sienna) Bezier chords
        const count = Math.max(1, N);
        const nodes = [];
        const nodeById = new Map();
        const rObj = ROUNDS[rIdx] || {};
        const states = rObj.speaker_states || [];
        const stateBySid = new Map();
        for (let i = 0; i < states.length; i++) {
          const s = states[i];
          if (s) stateBySid.set(s.speaker_id != null ? s.speaker_id : s.speaker_idx, s);
        }

        for (let i = 0; i < N; i++) {
          const sp = SPEAKERS[i] || {};
          const sid = sp.id != null ? sp.id : i;
          const prof = SPEAKER_PROFILES.get(sid) || {};
          const spSt = stateBySid.get(sid);
          const spoken = Boolean(spSt && (spSt.spoken || spSt.active));
          const frac = count === 1 ? 0.5 : i / (count - 1);
          const deg = startDeg + frac * spanDeg;
          const pt = polarPoint(cx, cy, rRim, deg);
          const ptIn = polarPoint(cx, cy, rInner, deg);
          const pull = clamp(spSt && spSt.pull != null ? spSt.pull : num(sp.mean_tension, 0.4), 0.08, 1.0);
          const coronaPt = polarPoint(cx, cy, rRim + 6 + pull * 34, deg);
          const lblPt = polarPoint(cx, cy, rRim + 50, deg);
          const ink = roleInkVar(canonicalRole(prof));
          const isFocus = focusIds.indexOf(sid) !== -1;
          const entry = { sid, sp, prof, spoken, pt, ptIn, coronaPt, lblPt, pull, ink, isFocus };
          nodes.push(entry);
          nodeById.set(sid, entry);
        }

        const drawnPairs = new Set();
        for (let i = 0; i < nodes.length; i++) {
          const a = nodes[i];
          const pairs = [
            { targetId: a.sp.antipode_id, kind: "antipode", w: clamp(num(a.sp.antipode_angle_deg, 110) / 180, 0.25, 1) },
            { targetId: a.sp.ally_id, kind: "ally", w: clamp(Math.abs(num(a.sp.ally_cos, 0.35)), 0.2, 1) },
          ];
          for (let j = 0; j < pairs.length; j++) {
            const pr = pairs[j];
            if (pr.targetId == null || !nodeById.has(pr.targetId)) continue;
            const key = `${pr.kind}:${Math.min(a.sid, pr.targetId)}:${Math.max(a.sid, pr.targetId)}`;
            if (drawnPairs.has(key)) continue;
            drawnPairs.add(key);
            const b = nodeById.get(pr.targetId);
            const linkedFocus = focusIds.length === 0 || a.isFocus || b.isFocus;
            const passPrune = pr.w >= threshold;
            const op = (a.isFocus || b.isFocus) ? 0.88 : (linkedFocus && passPrune ? 0.42 : 0.07);
            const ink = pr.kind === "antipode" ? "var(--f-sienna)" : "var(--f-sage)";
            const dash = pr.kind === "ally" ? ' stroke-dasharray="4,2.5"' : "";
            pieces.push(
              `<path d="M ${a.ptIn.x.toFixed(1)} ${a.ptIn.y.toFixed(1)} Q ${cx} ${cy} ${b.ptIn.x.toFixed(1)} ${b.ptIn.y.toFixed(1)}" fill="none" stroke="${ink}" stroke-width="${(1.1 + pr.w * 1.8).toFixed(1)}" stroke-opacity="${op.toFixed(2)}"${dash} />`
            );
          }
        }

        for (let i = 0; i < nodes.length; i++) {
          const n = nodes[i];
          pieces.push(
            `<line x1="${n.pt.x.toFixed(1)}" y1="${n.pt.y.toFixed(1)}" x2="${n.coronaPt.x.toFixed(1)}" y2="${n.coronaPt.y.toFixed(1)}" stroke="${n.ink}" stroke-width="${n.isFocus ? 2.4 : 1.5}" stroke-opacity="${n.spoken ? 0.9 : 0.4}" />`
          );
          if (n.isFocus) {
            pieces.push(`<circle cx="${n.pt.x.toFixed(1)}" cy="${n.pt.y.toFixed(1)}" r="10.5" fill="var(--f-sienna-soft)" stroke="var(--f-sienna)" stroke-width="1.5" />`);
          }
          pieces.push(
            `<g data-orrery-speaker="${esc(n.sid)}" style="cursor:pointer;" role="button" tabindex="0" aria-label="${esc(n.sp.name)}">` +
            `<circle cx="${n.pt.x.toFixed(1)}" cy="${n.pt.y.toFixed(1)}" r="${n.isFocus ? 5.8 : 4.4}" fill="${n.spoken ? n.ink : "var(--f-plate)"}" stroke="${n.ink}" stroke-width="1.6"${n.spoken ? "" : ' stroke-dasharray="2,1.5"'} />` +
            `<circle cx="${n.pt.x.toFixed(1)}" cy="${n.pt.y.toFixed(1)}" r="13" fill="transparent" />` +
            `</g>`
          );
          pieces.push(
            `<text x="${n.lblPt.x.toFixed(1)}" y="${(n.lblPt.y + 3).toFixed(1)}" text-anchor="middle" font-family="var(--f-mono)" font-size="9.5" fill="${n.isFocus ? "var(--f-sienna)" : "var(--f-ink-soft)"}" font-weight="${n.isFocus ? 600 : 400}">${esc(trunc(n.sp.short_name || n.sp.name, 11))}</text>`
          );
        }

        pieces.push(
          `<text x="${cx}" y="${cy - 6}" text-anchor="middle" font-family="var(--f-serif)" font-size="16" fill="var(--f-ink)">${N} Voices</text>` +
          `<text x="${cx}" y="${cy + 14}" text-anchor="middle" font-family="var(--f-mono)" font-size="10" fill="var(--f-ink-muted)">Antipode tension &amp; ally bonds</text>`
        );
      }

      // Bottom cartouche caption
      pieces.push(
        `<line x1="120" y1="452" x2="440" y2="452" stroke="var(--f-rule)" stroke-width="1" />` +
        `<text x="${cx}" y="472" text-anchor="middle" font-family="var(--f-mono)" font-size="10" fill="var(--f-ink-muted)">Click any rim node to focus · Outer corona = ${orreryMode === "rounds" ? "Channel Breadth K*(t)" : "Speaker Pull Tension"}</text>`
      );

      return `<svg id="folio-orrery-svg" width="100%" viewBox="0 0 ${W} ${H}" role="img" aria-label="Deliberation Astrolabe radial map"><title>Deliberation Astrolabe radial map</title>${pieces.join("")}</svg>`;
    }

    function buildTrajectorySvg(rIdx) {
      const W = 740;
      const H = 220;
      const padL = 44;
      const padR = 20;
      const padT = 22;
      const padB = 34;
      const pw = W - padL - padR;
      const ph = H - padT - padB;

      if (T === 0) {
        return `<svg width="100%" viewBox="0 0 ${W} ${H}" role="img" aria-label="No rounds available"><text x="20" y="40" fill="var(--f-ink-muted)">No trajectory data.</text></svg>`;
      }

      const dVals = ROUNDS.map((r) => num(r && r.spread_D, 0));
      const kVals = ROUNDS.map((r) => num(r && r.k_star, 0));
      const lVals = ROUNDS.map((r) => (r && r.lambda_2 != null ? Math.abs(num(r.lambda_2, 0)) : null));

      const maxD = Math.max(0.25, ...dVals);
      const maxK = Math.max(1.0, ...kVals);
      const xAt = (i) => padL + (T === 1 ? pw / 2 : (i / (T - 1)) * pw);
      const yNorm = (v) => padT + ph * (1 - clamp(v, 0, 1));

      const dPts = dVals.map((v, i) => `${xAt(i).toFixed(1)},${yNorm(v / maxD).toFixed(1)}`).join(" ");
      const kPts = kVals.map((v, i) => `${xAt(i).toFixed(1)},${yNorm(v / maxK).toFixed(1)}`).join(" ");
      const lPts = lVals
        .map((v, i) => (v == null ? null : `${xAt(i).toFixed(1)},${yNorm(clamp(v / 1.35, 0, 1)).toFixed(1)}`))
        .filter(Boolean)
        .join(" ");

      const parts = [];
      for (let g = 0; g <= 4; g++) {
        const y = padT + (ph * g) / 4;
        parts.push(`<line x1="${padL}" y1="${y.toFixed(1)}" x2="${W - padR}" y2="${y.toFixed(1)}" stroke="var(--f-rule)" stroke-width="0.8" />`);
      }

      // |lambda_2| = 1.0 contraction boundary line
      const yUnit = yNorm(1.0 / 1.35);
      parts.push(`<line x1="${padL}" y1="${yUnit.toFixed(1)}" x2="${W - padR}" y2="${yUnit.toFixed(1)}" stroke="var(--f-indigo)" stroke-width="1" stroke-dasharray="4,3" stroke-opacity="0.7" />`);
      parts.push(`<text x="${W - padR}" y="${(yUnit - 4).toFixed(1)}" text-anchor="end" font-family="var(--f-mono)" font-size="9" fill="var(--f-indigo)">|λ₂| = 1.0 boundary</text>`);

      // Active round hairline cursor
      const ax = xAt(rIdx);
      parts.push(`<line x1="${ax.toFixed(1)}" y1="${padT}" x2="${ax.toFixed(1)}" y2="${padT + ph}" stroke="var(--f-sienna)" stroke-width="1.2" stroke-opacity="0.65" />`);

      if (lPts) parts.push(`<polyline points="${lPts}" fill="none" stroke="var(--f-indigo)" stroke-width="1.5" stroke-dasharray="3,2.5" />`);
      parts.push(`<polyline points="${kPts}" fill="none" stroke="var(--f-ochre)" stroke-width="1.8" />`);
      parts.push(`<polyline points="${dPts}" fill="none" stroke="var(--f-sienna)" stroke-width="2.1" />`);

      const tickStep = T > 14 ? Math.ceil(T / 10) : 1;
      for (let i = 0; i < T; i++) {
        const x = xAt(i);
        const yD = yNorm(dVals[i] / maxD);
        const rObj = ROUNDS[i] || {};
        const rId = rObj.round_id != null ? rObj.round_id : i + 1;
        const isAct = i === rIdx;
        if (rObj.is_pivot) {
          parts.push(`<text x="${x.toFixed(1)}" y="${padT - 5}" text-anchor="middle" font-family="var(--f-mono)" font-size="10" fill="var(--f-ochre)">★</text>`);
        }
        parts.push(
          `<g data-traj-round="${i}" style="cursor:pointer;">` +
          `<circle cx="${x.toFixed(1)}" cy="${yD.toFixed(1)}" r="${isAct ? 5.2 : 3.2}" fill="${isAct ? "var(--f-sienna)" : "var(--f-plate)"}" stroke="var(--f-sienna)" stroke-width="1.6" />` +
          `<rect x="${(x - 10).toFixed(1)}" y="${padT}" width="20" height="${ph}" fill="transparent" />` +
          `</g>`
        );
        if (i === 0 || i === T - 1 || isAct || i % tickStep === 0) {
          parts.push(`<text x="${x.toFixed(1)}" y="${H - 10}" text-anchor="middle" font-family="var(--f-mono)" font-size="9.5" fill="${isAct ? "var(--f-sienna)" : "var(--f-ink-muted)"}">R${rId}</text>`);
        }
      }

      // Legend header
      parts.push(
        `<text x="${padL}" y="12" font-family="var(--f-mono)" font-size="9.5" fill="var(--f-sienna)">— Spread D(t)</text>` +
        `<text x="${padL + 104}" y="12" font-family="var(--f-mono)" font-size="9.5" fill="var(--f-ochre)">— Channels K*(t)</text>` +
        `<text x="${padL + 224}" y="12" font-family="var(--f-mono)" font-size="9.5" fill="var(--f-indigo)">-- |λ₂(t)|</text>`
      );

      return `<svg width="100%" viewBox="0 0 ${W} ${H}" role="img" aria-label="Spectral stability, spread, and channel breadth across rounds"><title>Deliberation trajectory across rounds</title>${parts.join("")}</svg>`;
    }

    function renderBroadsheet() {
      const st = store.getState();
      const rIdx = clamp(st.time.now, 0, Math.max(0, T - 1));
      const rObj = ROUNDS[rIdx] || {};
      const rId = rObj.round_id != null ? rObj.round_id : rIdx + 1;
      const focusIds = st.focus || [];
      const primaryFocusId = focusIds.length > 0 ? focusIds[0] : null;
      const compareFocusId = focusIds.length > 1 ? focusIds[1] : null;

      const utterances = getRoundUtterances(rIdx);
      const stateBySid = new Map();
      const rStates = rObj.speaker_states || [];
      for (let i = 0; i < rStates.length; i++) {
        const s = rStates[i];
        if (s) stateBySid.set(s.speaker_id != null ? s.speaker_id : s.speaker_idx, s);
      }

      const rawDisagree = meta.center_of_disagreement || "";
      const rawCentroid = meta.centroid_concept || "";
      const isRawEmb = (s) => !s || /\b(emb_|dim_|feat_|__stance_polarity__)/i.test(String(s));
      const basinSubtitle = BASINS.length
        ? BASINS.slice(0, 4).map((b) => b.label).filter(Boolean).join("  ·  ")
        : "";
      const subtitle =
        (!isRawEmb(rawDisagree) && rawDisagree) ||
        (!isRawEmb(rawCentroid) && rawCentroid) ||
        basinSubtitle ||
        `${domainText} · ${summary.channel_regime || "spectral deliberation study"}`;

      const utterancesHtml = utterances.length
        ? utterances
            .map((blk) => {
              const sid = blk.speaker_id;
              const sp = speakerById.get(sid) || {};
              const prof = SPEAKER_PROFILES.get(sid) || {};
              const spSt = stateBySid.get(sid);
              const isFocus = sid === primaryFocusId;
              const isCmp = sid === compareFocusId;
              const isDim = primaryFocusId !== null && !isFocus && !isCmp;
              const pull = spSt && spSt.pull != null ? num(spSt.pull, 0) : num(sp.mean_tension, 0);
              const roleLbl = prof.extendedRole || sp.triad_role || "Participant";
              return `
                <button type="button" class="folio-utterance-item${isFocus ? " is-focused" : ""}${isCmp ? " is-compare" : ""}${isDim ? " is-dimmed" : ""}" data-focus-speaker="${esc(sid)}" aria-pressed="${isFocus || isCmp ? "true" : "false"}">
                  ${buildVoiceGlyphSvg(prof, true, 34)}
                  <div style="min-width:0;">
                    <div class="folio-utterance-head">
                      <span class="folio-utterance-speaker">${esc(blk.speaker_name || sp.name || "Speaker")}</span>
                      <span class="folio-mono folio-muted" style="font-size:0.69rem;">${esc(roleLbl)} · pull ${fmt(pull, 2)}</span>
                    </div>
                    <p class="folio-utterance-prose">${esc(trunc(blk.text, 340))}</p>
                    <div class="folio-utterance-tags">
                      <span>λ₂ load ${fmt(sp.mode_loading_l2, 2)}</span>
                      <span>ΔK* ${sp.leave_one_out_delta_k_star != null ? (num(sp.leave_one_out_delta_k_star, 0) >= 0 ? "+" : "") + fmt(sp.leave_one_out_delta_k_star, 2) : "—"}</span>
                      ${sp.antipode_angle_deg != null ? `<span>antipode ${Math.round(num(sp.antipode_angle_deg, 0))}°</span>` : ""}
                    </div>
                  </div>
                </button>
              `;
            })
            .join("")
        : `<p class="folio-soft" style="font-size:0.86rem;">No recorded utterances in Round ${rId}. Scrub to an adjacent round or inspect silent carry-forward states in the Round Tomograph.</p>`;

      // Human Margin Note synthesis
      let marginProse = "";
      let marginMath = "";
      if (primaryFocusId !== null && speakerById.has(primaryFocusId)) {
        const sp = speakerById.get(primaryFocusId);
        const prof = SPEAKER_PROFILES.get(primaryFocusId) || {};
        const spSt = stateBySid.get(primaryFocusId);
        const spokenNow = Boolean(spSt && (spSt.spoken || spSt.active));
        const anti = sp.antipode_id != null ? speakerById.get(sp.antipode_id) : null;
        const ally = sp.ally_id != null ? speakerById.get(sp.ally_id) : null;
        marginProse =
          `${sp.name} reads as ${prof.extendedRole || sp.triad_role || "a core voice"}` +
          `${spokenNow ? ` (active in Round ${rId})` : ` (silent carry-forward in Round ${rId})`}` +
          `${anti ? `, standing ${Math.round(num(sp.antipode_angle_deg, 0))}° opposite ${anti.short_name || anti.name}` : ""}` +
          `${ally ? ` while aligning closest with ${ally.short_name || ally.name}` : ""}.`;
        marginMath = `Voice ${sp.short_name || sp.name} · pull ${fmt(spSt ? spSt.pull : sp.mean_tension, 2)} · λ₂ loading ${fmt(sp.mode_loading_l2, 3)} · LOO ΔK* ${fmt(sp.leave_one_out_delta_k_star, 2)} · spoken ${Array.isArray(sp.spoken_rounds) ? sp.spoken_rounds.length : sp.turns_spoken || 0}/${T} rounds`;
      } else {
        const drv = rObj.driver_idx != null ? speakerById.get(rObj.driver_idx) : null;
        const diss = rObj.dissenter_idx != null ? speakerById.get(rObj.dissenter_idx) : null;
        marginProse =
          `Round ${rId} sits in ${rObj.topological_state || "active"} phase near the “${rObj.nearest_basin_label || (BASINS[0] && BASINS[0].label) || "central"}” basin` +
          `${rObj.is_pivot ? ` with a ${Math.round(num(rObj.pivot_angle_deg, 0))}° reframing pivot` : ""}` +
          `${drv ? `, pulled most strongly by ${drv.short_name || drv.name}` : ""}` +
          `${diss ? ` with ${diss.short_name || diss.name} holding peak residual tension` : ""}.`;
        marginMath = `R${rId}/${T} · Spread D ${fmt(rObj.spread_D, 3)} · |λ₂| ${fmt(rObj.lambda_2 != null ? Math.abs(rObj.lambda_2) : NaN, 3)} · K* ${fmt(rObj.k_star, 2)} · Active ${rObj.active_count != null ? rObj.active_count : utterances.length}/${N} · ${summary.final_projected_label || rObj.regime_label || ""}`;
      }

      // Top 3 salient speaker specimen cards (DOI-ranked if available)
      let rankedSpeakers = SPEAKERS.slice();
      if (global.KLensDoi && typeof global.KLensDoi.computeSpeakerDoi === "function") {
        const doiMap = global.KLensDoi.computeSpeakerDoi(bundle, st);
        rankedSpeakers.sort((a, b) => {
          const da = doiMap.get(a.id) ? doiMap.get(a.id).doi : 0;
          const db = doiMap.get(b.id) ? doiMap.get(b.id).doi : 0;
          return db - da;
        });
      }
      const trio = rankedSpeakers.slice(0, 3);
      const trioHtml = trio
        .map((sp) => {
          const sid = sp.id;
          const prof = SPEAKER_PROFILES.get(sid) || {};
          const spSt = stateBySid.get(sid);
          const spoken = Boolean(spSt && (spSt.spoken || spSt.active));
          const isSel = sid === primaryFocusId;
          const isCmp = sid === compareFocusId;
          return `
            <div class="folio-specimen-cell${isSel ? " is-selected" : ""}${isCmp ? " is-compare" : ""}">
              <button type="button" class="folio-specimen-head" data-focus-speaker="${esc(sid)}" aria-pressed="${isSel ? "true" : "false"}">
                ${buildVoiceGlyphSvg(prof, spoken, 52)}
                <div style="min-width:0;">
                  <div class="folio-specimen-name">${esc(sp.short_name || sp.name)}</div>
                  <div class="folio-specimen-role">${esc(prof.extendedRole || sp.triad_role || "Participant")}</div>
                  <div class="folio-mono folio-muted" style="font-size:0.67rem;margin-top:0.12rem;">${spoken ? "Spoken R" + rId : "Silent carry"} · pull ${fmt(spSt ? spSt.pull : sp.mean_tension, 2)}</div>
                </div>
              </button>
              <div class="folio-mono folio-soft" style="font-size:0.68rem;">
                λ₂ ${fmt(sp.mode_loading_l2, 2)} · ΔK* ${sp.leave_one_out_delta_k_star != null ? (num(sp.leave_one_out_delta_k_star, 0) >= 0 ? "+" : "") + fmt(sp.leave_one_out_delta_k_star, 2) : "—"}
              </div>
              <div class="folio-valve-row">
                <button type="button" class="folio-valve-btn${isSel ? " on-sienna" : ""}" data-focus-speaker="${esc(sid)}">${isSel ? "Following" : "Follow"}</button>
                <button type="button" class="folio-valve-btn${isCmp ? " on-indigo" : ""}" data-compare-speaker="${esc(sid)}">${isCmp ? "Comparing" : "Compare"}</button>
              </div>
            </div>
          `;
        })
        .join("");

      const basinsHtml = BASINS.length
        ? BASINS.map((b) => {
            const pct = Math.round(clamp(num(b.mass_share, 0), 0, 1) * 100);
            const activeB = st.basinFocus === b.id;
            const terms = Array.isArray(b.terms) ? b.terms.slice(0, 4).join(" · ") : "";
            return `
              <button type="button" class="folio-basin-row${activeB ? " is-active" : ""}" data-focus-basin="${esc(b.id)}" aria-pressed="${activeB ? "true" : "false"}">
                <div style="min-width:0;">
                  <div style="font-weight:600;font-size:0.82rem;color:var(--f-ink);">${esc(b.label || `Basin ${b.id + 1}`)}</div>
                  <div class="folio-mono folio-muted" style="font-size:0.68rem;">${esc(terms || `${b.utterance_count || 0} turns`)}</div>
                </div>
                <div class="folio-bar-track" aria-hidden="true">
                  <div class="folio-bar-fill" style="width:${Math.max(4, pct)}%;background:${activeB ? "var(--f-ochre)" : "var(--f-indigo)"};"></div>
                </div>
                <span class="folio-mono" style="font-size:0.74rem;text-align:right;color:var(--f-ink-soft);">${pct}%</span>
              </button>
            `;
          }).join("")
        : `<p class="folio-soft" style="font-size:0.82rem;">No semantic basins extracted.</p>`;

      const initD = summary.initial_spread != null ? fmt(summary.initial_spread, 2) : fmt(ROUNDS[0] && ROUNDS[0].spread_D, 2);
      const tCert = summary.final_t_cert_conformal != null
        ? `${summary.final_t_cert_conformal}r`
        : summary.final_t_cert_koopman != null
          ? `${summary.final_t_cert_koopman}r`
          : "∞";

      plateSections.broadsheet.innerHTML = `
        <div class="folio-top-grid">
          <div class="folio-col-left">
            <div>
              <div class="folio-plate-header">
                <span class="folio-fig-id">FIG. 01 · Deliberation Transcript &amp; Human Marginalia</span>
                <span class="folio-fig-note">Round ${rId} of ${T} · ${esc(encoderLabel || "spectral")}</span>
              </div>
              <h1 class="folio-headline">${esc(titleText)}</h1>
              <p class="folio-subhead">${esc(subtitle)}</p>
            </div>

            <div class="folio-reading-bands">
              <div class="folio-baseline-band">
                <div class="folio-band-meta">
                  <span class="folio-band-title" style="color:var(--f-indigo);">Room Baseline</span>
                  <span class="folio-mono folio-muted" style="font-size:0.69rem;">R1 → R${rId}</span>
                </div>
                <p class="folio-soft" style="font-size:0.84rem;line-height:1.58;text-wrap:pretty;">
                  Spread moved from <strong class="folio-mono">${initD}</strong> to <strong class="folio-mono">${fmt(rObj.spread_D, 2)}</strong> across <strong>${BASINS.length}</strong> semantic basins.
                  Current phase is <strong>${esc(rObj.topological_state || "Active")}</strong> (${esc(rObj.regime_label || summary.final_regime_label || "tracking")}).
                </p>
                <div class="folio-mono folio-muted" style="font-size:0.7rem;border-top:1px solid var(--f-rule);padding-top:0.5rem;display:grid;gap:0.2rem;">
                  <span>Active speakers: ${rObj.active_count != null ? rObj.active_count : utterances.length}/${N}</span>
                  <span>Basin center: ${esc(rObj.nearest_basin_label || "—")}</span>
                  <span>Pivots: ${Array.isArray(summary.pivot_rounds) && summary.pivot_rounds.length ? summary.pivot_rounds.map((p) => "R" + p).join(", ") : "None"}</span>
                </div>
              </div>

              <div class="folio-utterance-band">
                <div class="folio-band-meta">
                  <span class="folio-band-title" style="color:var(--f-sienna);">Round ${rId} Voices &amp; Utterances</span>
                  <span class="folio-mono folio-muted" style="font-size:0.69rem;">Click to follow · Shift+click to compare</span>
                </div>
                <div class="folio-utterance-list">${utterancesHtml}</div>
              </div>
            </div>

            <div class="folio-margin-note" aria-live="polite">
              <div>
                <div class="folio-margin-prose">${esc(marginProse)}</div>
                <div class="folio-margin-math">${esc(marginMath)}</div>
              </div>
              <div class="folio-margin-actions">
                <button type="button" class="folio-btn is-sienna" data-open-plate="tomograph">Inspect R${rId} Sheet ↘</button>
                <button type="button" class="folio-btn is-indigo" data-jump-lens="triad">Open Triad Plate →</button>
              </div>
            </div>

            <div class="folio-mech-plate">
              <div class="folio-plate-header" style="margin-bottom:0;padding-bottom:0.4rem;">
                <span class="folio-fig-id">FIG. 03 · Deliberation Flow Highway &amp; Voice Specimens</span>
                <span class="folio-fig-note">Click any stage or voice to inspect</span>
              </div>

              <div class="folio-highway" role="group" aria-label="Deliberation causal pipeline">
                <button type="button" class="folio-hw-node" data-jump-lens="paths">
                  <span class="folio-hw-step">01 · Spread</span>
                  <span class="folio-hw-val" style="color:var(--f-indigo);">${initD} → ${fmt(rObj.spread_D, 2)}</span>
                  <span class="folio-hw-lbl">Trajectory Paths</span>
                </button>
                <button type="button" class="folio-hw-node" data-jump-lens="channels">
                  <span class="folio-hw-step">02 · Channels</span>
                  <span class="folio-hw-val" style="color:var(--f-ochre);">K* ${fmt(rObj.k_star, 2)}</span>
                  <span class="folio-hw-lbl">Reasoning Breadth</span>
                </button>
                <button type="button" class="folio-hw-node" data-jump-lens="spectrum">
                  <span class="folio-hw-step">03 · Operator</span>
                  <span class="folio-hw-val" style="color:${num(rObj.lambda_2, 0) >= 1 ? "var(--f-sienna)" : "var(--f-sage)"};">|λ₂| ${fmt(rObj.lambda_2 != null ? Math.abs(rObj.lambda_2) : NaN, 3)}</span>
                  <span class="folio-hw-lbl">Koopman Spectrum</span>
                </button>
                <button type="button" class="folio-hw-node" data-jump-lens="conformal">
                  <span class="folio-hw-step">04 · Bound</span>
                  <span class="folio-hw-val">T_cert ${esc(tCert)}</span>
                  <span class="folio-hw-lbl">Conformal Margin</span>
                </button>
                <button type="button" class="folio-hw-node" data-jump-lens="integrity">
                  <span class="folio-hw-step">05 · Integrity</span>
                  <span class="folio-hw-val" style="color:${regimeInkVar(rObj.regime)};">${esc(rObj.topological_state || "Active")}</span>
                  <span class="folio-hw-lbl">Evidence &amp; Beliefs</span>
                </button>
              </div>

              <div>
                <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:0.5rem;flex-wrap:wrap;gap:0.4rem;">
                  <span class="folio-mono folio-muted" style="font-size:0.7rem;">Highest-DOI Voice Specimens (Round ${rId})</span>
                  <button type="button" class="folio-btn is-mono" data-jump-lens="footprints">All Footprints →</button>
                </div>
                <div class="folio-glyph-trio">${trioHtml}</div>
              </div>
            </div>
          </div>

          <div class="folio-col-right">
            <div class="folio-plate-header" style="margin-bottom:0;">
              <span class="folio-fig-id">FIG. 02 · Deliberation Astrolabe</span>
              <div class="folio-seg-group" role="group" aria-label="Astrolabe mode">
                <button type="button" class="folio-seg-btn" data-orrery-mode="rounds" aria-pressed="${orreryMode === "rounds" ? "true" : "false"}">Rounds</button>
                <button type="button" class="folio-seg-btn" data-orrery-mode="voices" aria-pressed="${orreryMode === "voices" ? "true" : "false"}">Voices</button>
              </div>
            </div>

            <div class="folio-orrery-wrap">
              ${buildOrrerySvg(rIdx, st)}
              <div class="folio-orrery-controls">
                <span class="folio-mono folio-soft" style="font-size:0.71rem;">${orreryMode === "rounds" ? `Focus R${rId} · ${T} integer rounds` : `${N} voices · pairwise tension arcs`}</span>
                <label style="display:inline-flex;align-items:center;gap:0.45rem;color:var(--f-ink-soft);">
                  <span class="folio-mono" style="font-size:0.7rem;">Prune</span>
                  <input id="folio-prune-slider" type="range" min="0" max="85" step="5" value="${prunePct}" style="width:90px;" aria-label="Arc saliency pruning threshold" />
                  <span id="folio-prune-val" class="folio-mono" style="color:var(--f-sienna);font-weight:600;min-width:2.7rem;">≥ ${prunePct}%</span>
                </label>
              </div>
            </div>

            <div class="folio-key-grid" aria-label="Visual notation key">
              <div class="folio-key-item">
                <span class="folio-key-label"><span style="width:10px;height:2px;background:var(--f-sienna);display:inline-block;"></span> Divergence</span>
                <span class="folio-muted">Opposition &amp; active pull</span>
              </div>
              <div class="folio-key-item">
                <span class="folio-key-label"><span style="width:10px;height:0;border-top:1.5px dashed var(--f-sage);display:inline-block;"></span> Equilibrium</span>
                <span class="folio-muted">Convergence &amp; ally bonds</span>
              </div>
              <div class="folio-key-item">
                <span class="folio-key-label"><span style="width:8px;height:8px;border-radius:50%;background:var(--f-ochre);display:inline-block;"></span> Landmarks</span>
                <span class="folio-muted">Pivots ★, K* &amp; 90° voices</span>
              </div>
              <div class="folio-key-item">
                <span class="folio-key-label"><span style="width:8px;height:8px;border:1.5px solid var(--f-indigo);border-radius:50%;display:inline-block;"></span> Structure</span>
                <span class="folio-muted">Baseline &amp; operator frame</span>
              </div>
            </div>
          </div>
        </div>

        <div class="folio-lower-plate">
          <div class="folio-plate-header">
            <span class="folio-fig-id">FIG. 04 · Spectral Trajectory &amp; Coalition Basin Mass</span>
            <span class="folio-fig-note">Click any round or semantic basin to focus</span>
          </div>
          <div class="folio-lower-grid">
            <div class="folio-plate-box">
              <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:0.55rem;flex-wrap:wrap;gap:0.5rem;">
                <h2 class="folio-serif" style="font-size:1.15rem;font-weight:400;">Spread D(t), Channel Breadth K*(t) &amp; Spectral Radius |λ₂(t)|</h2>
                <button type="button" class="folio-btn is-mono" data-jump-lens="rigor">Open Rigor Plate →</button>
              </div>
              ${buildTrajectorySvg(rIdx)}
            </div>
            <div class="folio-plate-box">
              <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:0.45rem;">
                <h2 class="folio-serif" style="font-size:1.15rem;font-weight:400;">Coalition Basins</h2>
                <span class="folio-mono folio-muted" style="font-size:0.7rem;">${BASINS.length} topic wells</span>
              </div>
              <div>${basinsHtml}</div>
            </div>
          </div>
        </div>
      `;
    }

    function buildOrthographicSliceSvg(rIdx, st) {
      const W = 540;
      const H = 310;
      const pad = 34;
      const rObj = ROUNDS[rIdx] || {};
      const rStates = rObj.speaker_states || [];
      const focusIds = st.focus || [];
      const preset = WW_PRESETS[wwPreset] || WW_PRESETS.tension;

      const xs = [];
      const zs = [];
      for (let i = 0; i < BASINS.length; i++) {
        const b = BASINS[i];
        if (b && b.x != null && b.z != null) {
          xs.push(num(b.x, 0));
          zs.push(num(b.z, 0));
        }
      }
      for (let i = 0; i < rStates.length; i++) {
        const p = rStates[i] && rStates[i].pos_3d;
        if (Array.isArray(p) && p.length >= 3) {
          xs.push(num(p[0], 0));
          zs.push(num(p[2], 0));
        }
      }
      const minX = xs.length ? Math.min(...xs) - 0.6 : -2;
      const maxX = xs.length ? Math.max(...xs) + 0.6 : 2;
      const minZ = zs.length ? Math.min(...zs) - 0.6 : -2;
      const maxZ = zs.length ? Math.max(...zs) + 0.6 : 2;
      const sx = (v) => pad + ((v - minX) / Math.max(0.01, maxX - minX)) * (W - pad * 2);
      const sy = (v) => H - pad - ((v - minZ) / Math.max(0.01, maxZ - minZ)) * (H - pad * 2);

      const parts = [];
      // Hairline orthographic axes
      const zx = sx(0);
      const zy = sy(0);
      parts.push(`<rect x="${pad}" y="${pad}" width="${W - pad * 2}" height="${H - pad * 2}" fill="var(--f-paper)" stroke="var(--f-rule)" stroke-width="1" />`);
      if (zx >= pad && zx <= W - pad) parts.push(`<line x1="${zx.toFixed(1)}" y1="${pad}" x2="${zx.toFixed(1)}" y2="${H - pad}" stroke="var(--f-rule)" stroke-dasharray="3,3" />`);
      if (zy >= pad && zy <= H - pad) parts.push(`<line x1="${pad}" y1="${zy.toFixed(1)}" x2="${W - pad}" y2="${zy.toFixed(1)}" stroke="var(--f-rule)" stroke-dasharray="3,3" />`);

      // Basin contours
      for (let i = 0; i < BASINS.length; i++) {
        const b = BASINS[i];
        const bx = sx(num(b.x, 0));
        const by = sy(num(b.z, 0));
        const rad = clamp(num(b.mass_share, 0.25) * 95 + 18, 22, 62);
        const isBFoc = st.basinFocus === b.id;
        parts.push(
          `<g data-focus-basin="${esc(b.id)}" style="cursor:pointer;">` +
          `<circle cx="${bx.toFixed(1)}" cy="${by.toFixed(1)}" r="${rad.toFixed(1)}" fill="${isBFoc ? "var(--f-ochre-soft)" : "var(--f-indigo-soft)"}" stroke="${isBFoc ? "var(--f-ochre)" : "var(--f-indigo)"}" stroke-width="${isBFoc ? 1.5 : 0.9}" stroke-dasharray="3,2.5" />` +
          `<text x="${bx.toFixed(1)}" y="${(by - rad - 5).toFixed(1)}" text-anchor="middle" font-family="var(--f-mono)" font-size="9" fill="var(--f-ink-muted)">${esc(trunc(b.label, 22))}</text>` +
          `</g>`
        );
      }

      // Centroid crosshair
      if (Array.isArray(rObj.centroid_3d) && rObj.centroid_3d.length >= 3) {
        const cx = sx(num(rObj.centroid_3d[0], 0));
        const cy = sy(num(rObj.centroid_3d[2], 0));
        parts.push(
          `<line x1="${(cx - 7).toFixed(1)}" y1="${cy.toFixed(1)}" x2="${(cx + 7).toFixed(1)}" y2="${cy.toFixed(1)}" stroke="var(--f-ink-muted)" stroke-width="1" />` +
          `<line x1="${cx.toFixed(1)}" y1="${(cy - 7).toFixed(1)}" x2="${cx.toFixed(1)}" y2="${(cy + 7).toFixed(1)}" stroke="var(--f-ink-muted)" stroke-width="1" />`
        );
      }

      // Speaker points gated by WW/WL contrast window
      const posMap = new Map();
      for (let i = 0; i < rStates.length; i++) {
        const s = rStates[i];
        if (!s || !Array.isArray(s.pos_3d) || s.pos_3d.length < 3) continue;
        const sid = s.speaker_id != null ? s.speaker_id : s.speaker_idx;
        posMap.set(sid, { x: sx(num(s.pos_3d[0], 0)), y: sy(num(s.pos_3d[2], 0)), state: s });
      }

      // Focused speaker antipode / ally vectors
      for (let i = 0; i < focusIds.length; i++) {
        const fid = focusIds[i];
        const sp = speakerById.get(fid);
        const fp = posMap.get(fid);
        if (!sp || !fp) continue;
        if (sp.antipode_id != null && posMap.has(sp.antipode_id)) {
          const ap = posMap.get(sp.antipode_id);
          parts.push(`<line x1="${fp.x.toFixed(1)}" y1="${fp.y.toFixed(1)}" x2="${ap.x.toFixed(1)}" y2="${ap.y.toFixed(1)}" stroke="var(--f-sienna)" stroke-width="1.5" stroke-opacity="0.85" />`);
        }
        if (sp.ally_id != null && posMap.has(sp.ally_id)) {
          const al = posMap.get(sp.ally_id);
          parts.push(`<line x1="${fp.x.toFixed(1)}" y1="${fp.y.toFixed(1)}" x2="${al.x.toFixed(1)}" y2="${al.y.toFixed(1)}" stroke="var(--f-sage)" stroke-width="1.4" stroke-dasharray="4,2.5" stroke-opacity="0.8" />`);
        }
      }

      posMap.forEach((pt, sid) => {
        const sp = speakerById.get(sid) || {};
        const prof = SPEAKER_PROFILES.get(sid) || {};
        const spoken = Boolean(pt.state.spoken || pt.state.active);
        const pull = clamp(num(pt.state.pull, num(sp.mean_tension, 0.3)), 0, 1);
        const isFoc = focusIds.indexOf(sid) !== -1;
        const passWW = isFoc || pull >= preset.minNorm;
        const op = passWW ? (spoken ? 1.0 : 0.68) : 0.2;
        const ink = roleInkVar(canonicalRole(prof));
        const r = isFoc ? 7.2 : 5.4;
        parts.push(
          `<g data-focus-speaker="${esc(sid)}" style="cursor:pointer;" opacity="${op.toFixed(2)}">` +
          (isFoc ? `<circle cx="${pt.x.toFixed(1)}" cy="${pt.y.toFixed(1)}" r="12" fill="var(--f-sienna-soft)" stroke="var(--f-sienna)" stroke-width="1.4" />` : "") +
          `<circle cx="${pt.x.toFixed(1)}" cy="${pt.y.toFixed(1)}" r="${r}" fill="${spoken ? ink : "var(--f-plate)"}" stroke="${ink}" stroke-width="1.7"${spoken ? "" : ' stroke-dasharray="2.2,1.8"'} />` +
          `<text x="${(pt.x + 9).toFixed(1)}" y="${(pt.y + 3.5).toFixed(1)}" font-family="var(--f-sans)" font-size="10.5" font-weight="${isFoc ? 600 : 500}" fill="var(--f-ink)">${esc(sp.short_name || sp.name)}</text>` +
          `</g>`
        );
      });

      parts.push(`<text x="${pad + 6}" y="${pad + 14}" font-family="var(--f-mono)" font-size="9" fill="var(--f-ink-muted)">0° Orthographic Slice · PC1 × PC2 · Window: ${esc(preset.label)}</text>`);
      return `<svg width="100%" viewBox="0 0 ${W} ${H}" role="img" aria-label="Orthographic spatial slice for Round ${rObj.round_id || rIdx + 1}"><title>Round ${rObj.round_id || rIdx + 1} orthographic spatial slice</title>${parts.join("")}</svg>`;
    }

    function buildScoutStripHtml(rIdx, st) {
      const focusIds = st.focus || [];
      const maxPull = Math.max(0.25, ...SPEAKERS.map((s) => num(s && s.mean_tension, 0.4)));
      const spRows = SPEAKERS.slice(0, 12).map((sp) => {
        const sid = sp.id;
        const isFoc = focusIds.indexOf(sid) !== -1;
        const cells = ROUNDS.map((r, t) => {
          const spSt = (r.speaker_states || []).find((x) => (x.speaker_id != null ? x.speaker_id : x.speaker_idx) === sid);
          const pull = clamp(num(spSt && spSt.pull, 0) / Math.max(1, maxPull), 0, 1);
          const spoken = Boolean(spSt && (spSt.spoken || spSt.active));
          const isCur = t === rIdx;
          const bg = spoken
            ? `color-mix(in oklab, var(--f-sienna) ${Math.round(14 + pull * 72)}%, var(--f-paper))`
            : "var(--f-band)";
          return `<button type="button" data-scout-round="${t}" data-focus-speaker="${esc(sid)}" title="${esc(sp.short_name || sp.name)} · R${r.round_id || t + 1} · pull ${fmt(spSt && spSt.pull, 2)}" style="border:${isCur ? "1.5px solid var(--f-ink)" : "1px solid var(--f-rule)"};background:${bg};min-block-size:18px;padding:0;cursor:pointer;" aria-label="${esc(sp.name)} Round ${r.round_id || t + 1}"></button>`;
        }).join("");
        return `
          <div style="display:grid;grid-template-columns:86px repeat(${Math.max(1, T)}, minmax(12px, 1fr));gap:2px;align-items:center;">
            <span class="folio-mono" style="font-size:0.68rem;color:${isFoc ? "var(--f-sienna)" : "var(--f-ink-soft)"};overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(sp.short_name || sp.name)}</span>
            ${cells}
          </div>
        `;
      }).join("");

      const basinRows = BASINS.map((b) => {
        const cells = ROUNDS.map((r, t) => {
          const states = r.speaker_states || [];
          let sum = 0;
          let cnt = 0;
          for (let i = 0; i < states.length; i++) {
            const bw = states[i] && Array.isArray(states[i].basin_weights) ? states[i].basin_weights[b.id] : null;
            if (bw != null) {
              sum += num(bw, 0);
              cnt++;
            }
          }
          const share = cnt > 0 ? clamp(sum / cnt, 0, 1) : 0;
          const isCur = t === rIdx;
          const bg = `color-mix(in oklab, var(--f-indigo) ${Math.round(10 + share * 78)}%, var(--f-paper))`;
          return `<button type="button" data-scout-round="${t}" data-focus-basin="${esc(b.id)}" title="${esc(b.label)} · R${r.round_id || t + 1} · ${Math.round(share * 100)}%" style="border:${isCur ? "1.5px solid var(--f-ink)" : "1px solid var(--f-rule)"};background:${bg};min-block-size:20px;padding:0;cursor:pointer;" aria-label="${esc(b.label)} Round ${r.round_id || t + 1}"></button>`;
        }).join("");
        return `
          <div style="display:grid;grid-template-columns:112px repeat(${Math.max(1, T)}, minmax(12px, 1fr));gap:2px;align-items:center;">
            <span class="folio-mono" style="font-size:0.68rem;color:var(--f-ink-soft);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(trunc(b.label, 16))}</span>
            ${cells}
          </div>
        `;
      }).join("");

      return `
        <div>
          <div class="folio-plate-header" style="margin-bottom:0.55rem;">
            <span class="folio-fig-id">Coronal Scout · Voice × Round Tension</span>
            <span class="folio-fig-note">Linked crosshair</span>
          </div>
          <div style="display:flex;flex-direction:column;gap:3px;">${spRows}</div>
        </div>
        <div>
          <div class="folio-plate-header" style="margin-bottom:0.55rem;">
            <span class="folio-fig-id">Sagittal Scout · Basin × Round Mass</span>
            <span class="folio-fig-note">Click any cell to scrub</span>
          </div>
          <div style="display:flex;flex-direction:column;gap:4px;">${basinRows || '<span class="folio-muted">No basins</span>'}</div>
        </div>
      `;
    }

    function renderTomograph() {
      const st = store.getState();
      const rIdx = clamp(st.time.now, 0, Math.max(0, T - 1));
      const rObj = ROUNDS[rIdx] || {};
      const rId = rObj.round_id != null ? rObj.round_id : rIdx + 1;
      const maxD = Math.max(0.25, ...ROUNDS.map((r) => num(r && r.spread_D, 0)));

      const spineRowsHtml = ROUNDS.map((r, i) => {
        const id = r.round_id != null ? r.round_id : i + 1;
        const dist = Math.abs(i - rIdx);
        const inSlab = slabDelta >= 99 || dist <= slabDelta;
        const isLandmark = i === 0 || i === T - 1 || Boolean(r.is_pivot) || (Array.isArray(r.alerts) && r.alerts.length > 0);
        const isGhost = !inSlab && !isLandmark;
        const dPct = Math.round(clamp(num(r.spread_D, 0) / maxD, 0.05, 1) * 100);
        const barColor = r.is_pivot ? "var(--f-ochre)" : regimeInkVar(r.regime);
        return `
          <button type="button" class="folio-spine-row${i === rIdx ? " is-focus" : ""}${inSlab && i !== rIdx ? " is-in-slab" : ""}${isGhost ? " is-ghost" : ""}" data-tomo-round="${i}" aria-pressed="${i === rIdx ? "true" : "false"}">
            <span class="folio-mono" style="font-size:0.74rem;font-weight:${i === rIdx ? 700 : 500};">R${id}${r.is_pivot ? "★" : ""}</span>
            <span class="folio-mono folio-muted" style="font-size:0.68rem;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(r.topological_state || "Active")}</span>
            <span class="folio-bar-track" aria-hidden="true"><span class="folio-bar-fill" style="display:block;width:${dPct}%;background:${barColor};"></span></span>
            <span class="folio-mono" style="font-size:0.7rem;text-align:right;">D ${fmt(r.spread_D, 2)}</span>
            <span class="folio-mono folio-muted" style="font-size:0.69rem;text-align:right;">K* ${fmt(r.k_star, 1)}</span>
          </button>
        `;
      }).join("");

      const alertsHtml = Array.isArray(rObj.alert_details) && rObj.alert_details.length
        ? `<div style="display:flex;flex-wrap:wrap;gap:0.4rem;">` +
          rObj.alert_details.map((a) => `<span class="folio-mono" style="font-size:0.69rem;padding:0.2rem 0.5rem;border:1px solid var(--f-sienna);background:var(--f-sienna-soft);color:var(--f-sienna);">${esc(a.code)}: ${esc(trunc(a.message, 86))}</span>`).join("") +
          `</div>`
        : "";

      const slabBounds = slabDelta >= 99
        ? `R1–R${T} (Full)`
        : `R${Math.max(1, rId - slabDelta)}–R${Math.min(T, rId + slabDelta)} (Δr = ±${slabDelta})`;

      plateSections.tomograph.innerHTML = `
        <div class="folio-plate-header">
          <span class="folio-fig-id">PLATE 02 · Round Tomograph &amp; 0° Pull-Out Specimen Sheet</span>
          <span class="folio-fig-note">Discrete integer rounds · Furnas DOI + McGuffin pull-out</span>
        </div>

        <div class="folio-tomo-rail">
          <div class="folio-strip-group">
            <span class="folio-ctrl-kicker">Contrast Window (WW/WL)</span>
            <div class="folio-seg-group" role="group" aria-label="Saliency contrast window">
              ${Object.keys(WW_PRESETS).map((k) => `<button type="button" class="folio-seg-btn" data-ww-preset="${k}" aria-pressed="${wwPreset === k ? "true" : "false"}">${esc(WW_PRESETS[k].label)}</button>`).join("")}
            </div>
          </div>

          <div class="folio-strip-group">
            <span class="folio-ctrl-kicker">Slab Caliper</span>
            <div class="folio-seg-group" role="group" aria-label="Integer round slab half-width">
              ${[0, 1, 2, 4, 99].map((d) => `<button type="button" class="folio-seg-btn" data-slab-delta="${d}" aria-pressed="${slabDelta === d ? "true" : "false"}">${d === 99 ? "All" : "±" + d}</button>`).join("")}
            </div>
            <span class="folio-mono folio-muted" style="font-size:0.7rem;">${esc(slabBounds)}</span>
          </div>

          <button type="button" id="folio-scout-toggle" class="folio-btn is-mono${scoutOpen ? " is-indigo" : ""}" aria-expanded="${scoutOpen ? "true" : "false"}">
            ${scoutOpen ? "Hide MPR Scout ▲" : "MPR Scout Strip ▼"}
          </button>
        </div>

        <div class="folio-tomo-grid">
          <div class="folio-spine-panel">
            <div style="padding:0.65rem 0.75rem;border-bottom:1px solid var(--f-rule);display:flex;justify-content:space-between;align-items:baseline;">
              <span class="folio-serif" style="font-size:1.02rem;">Furnas DOI Round Spine</span>
              <span class="folio-mono folio-muted" style="font-size:0.69rem;">${T} integer slices</span>
            </div>
            <div class="folio-spine-list">${spineRowsHtml}</div>
          </div>

          <div class="folio-pullout-sheet">
            <div style="display:flex;justify-content:space-between;align-items:baseline;gap:0.75rem;flex-wrap:wrap;">
              <div>
                <div class="folio-mono folio-muted" style="font-size:0.69rem;">McGuffin 0° Pull-Out Specimen Sheet</div>
                <h2 class="folio-serif" style="font-size:1.32rem;font-weight:400;">Round ${rId} · ${esc(rObj.nearest_basin_label || "Deliberation Slice")}</h2>
              </div>
              <div style="display:flex;gap:0.4rem;">
                <button type="button" class="folio-btn is-mono" data-jump-lens="paths">Paths Plate →</button>
                <button type="button" class="folio-btn is-mono" data-jump-lens="basins">Vector Basins →</button>
              </div>
            </div>

            <div class="folio-kpi-strip">
              <div class="folio-kpi-cell"><span class="folio-kpi-lbl">Spread D</span><span class="folio-kpi-val">${fmt(rObj.spread_D, 3)}</span></div>
              <div class="folio-kpi-cell"><span class="folio-kpi-lbl">Rate r</span><span class="folio-kpi-val">${fmt(rObj.rate_r, 3)}</span></div>
              <div class="folio-kpi-cell"><span class="folio-kpi-lbl">Koopman |λ₂|</span><span class="folio-kpi-val" style="color:${num(rObj.lambda_2, 0) >= 1 ? "var(--f-sienna)" : "var(--f-sage)"};">${fmt(rObj.lambda_2 != null ? Math.abs(rObj.lambda_2) : NaN, 3)}</span></div>
              <div class="folio-kpi-cell"><span class="folio-kpi-lbl">Channels K*</span><span class="folio-kpi-val" style="color:var(--f-ochre);">${fmt(rObj.k_star, 2)}</span></div>
              <div class="folio-kpi-cell"><span class="folio-kpi-lbl">Phase</span><span class="folio-kpi-val">${esc(rObj.topological_state || "—")}</span></div>
            </div>

            ${alertsHtml}
            ${buildOrthographicSliceSvg(rIdx, st)}

            <p class="folio-soft" style="font-size:0.76rem;margin-top:-0.25rem;">
              ${esc((WW_PRESETS[wwPreset] || WW_PRESETS.tension).desc)}. Solid markers spoke in Round ${rId}; hollow dashed rings mark silent carry-forward positions.
            </p>
          </div>
        </div>

        <div class="folio-scout-strip" id="folio-scout-strip"${scoutOpen ? "" : " hidden"}>
          ${scoutOpen ? buildScoutStripHtml(rIdx, st) : ""}
        </div>
      `;
    }

    function renderAtlasSvgInto(container) {
      const st = store.getState();
      const lensesReg = global.KLensLenses || {};
      const svgLib = global.KLensSvg;
      const renderer = lensesReg[atlasLensKey];
      if (!renderer || typeof renderer.render !== "function" || !svgLib) {
        container.innerHTML = `<p class="folio-soft" style="padding:1rem;">Lens renderer <code>${esc(atlasLensKey)}</code> is not registered in this bundle.</p>`;
        return;
      }

      const svgTheme = theme === "dusk" ? "folio_dusk" : "folio";
      const isDossier = atlasDensity === "dossier" && Object.prototype.hasOwnProperty.call(DOSSIER_HEIGHTS, atlasLensKey);
      const w = 1200;
      const h = isDossier ? DOSSIER_HEIGHTS[atlasLensKey] : 760;

      const lensState = {
        focus: st.focus.slice(),
        focusSpeakerId: st.focus.length > 0 ? st.focus[0] : null,
        compareSpeakerId: st.focus.length > 1 ? st.focus[1] : null,
        basinFocus: st.basinFocus,
        hoveredSpeaker: st.hoveredSpeaker,
        terrainMode: st.terrainMode,
        activeLens: atlasLensKey,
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

      container.innerHTML = "";
      svgLib.withTheme(svgTheme, () => {
        const node = renderer.render(bundle, lensState, {
          width: w,
          height: h,
          density: isDossier ? "dossier" : "compact",
          theme: svgTheme,
          virtual: false,
        });
        if (node) container.appendChild(node);
      });
    }

    function renderAtlas() {
      const allViews = (global.KLensDoi && Array.isArray(global.KLensDoi.ALL_20_VIEWS))
        ? global.KLensDoi.ALL_20_VIEWS
        : [];
      const salience = (bundle && bundle.lens_salience) || {};
      const combined = allViews.concat(BEDROCK_VIEWS);
      const activeMeta = combined.find((v) => v.key === atlasLensKey) || { key: atlasLensKey, label: atlasLensKey };

      const colsHtml = ATLAS_FAMILIES.map((fam) => {
        const items = combined.filter((v) => v.group === fam.id);
        const itemsHtml = items
          .map((item) => {
            const sal = salience[item.key];
            const residue = sal && sal.residue ? sal.residue : item.desc || "";
            const pressed = item.key === atlasLensKey;
            return `
              <button type="button" class="folio-tax-item" data-atlas-lens="${esc(item.key)}" aria-pressed="${pressed ? "true" : "false"}">
                <span class="folio-tax-name">${esc(item.label)}</span>
                <span class="folio-tax-residue">${esc(residue || item.key)}</span>
              </button>
            `;
          })
          .join("");
        return `
          <div class="folio-tax-col">
            <div class="folio-tax-head">${esc(fam.label)}</div>
            ${itemsHtml}
          </div>
        `;
      }).join("");

      const hasDossier = Object.prototype.hasOwnProperty.call(DOSSIER_HEIGHTS, atlasLensKey);

      plateSections.atlas.innerHTML = `
        <div class="folio-plate-header">
          <span class="folio-fig-id">PLATE 03 · Analytical Atlas &amp; Epistemic Bedrock (${combined.length} Plates)</span>
          <span class="folio-fig-note">Native Archival Cotton / Dusk Folio SVG rendering</span>
        </div>

        <div class="folio-taxonomy-grid">${colsHtml}</div>

        <div class="folio-atlas-stage">
          <div class="folio-atlas-toolbar">
            <div>
              <span class="folio-mono folio-muted" style="font-size:0.69rem;">Active Analytical Plate</span>
              <h2 class="folio-serif" style="font-size:1.28rem;font-weight:400;">${esc(activeMeta.label)}</h2>
            </div>
            <div class="folio-strip-group">
              ${hasDossier ? `
                <div class="folio-seg-group" role="group" aria-label="Plate density">
                  <button type="button" class="folio-seg-btn" data-atlas-density="compact" aria-pressed="${atlasDensity === "compact" ? "true" : "false"}">Compact</button>
                  <button type="button" class="folio-seg-btn" data-atlas-density="dossier" aria-pressed="${atlasDensity === "dossier" ? "true" : "false"}">Dossier</button>
                </div>
              ` : ""}
              <button type="button" id="folio-export-svg" class="folio-btn is-mono">Export SVG</button>
            </div>
          </div>
          <div class="folio-svg-frame" id="folio-atlas-svg-host"></div>
        </div>
      `;

      const svgHost = plateSections.atlas.querySelector("#folio-atlas-svg-host");
      if (svgHost) renderAtlasSvgInto(svgHost);
    }

    function renderSpecimen() {
      const papers = Array.isArray(PROV.applicable_papers) ? PROV.applicable_papers : [];
      const cliCmd = typeof store.buildCliCommand === "function" ? store.buildCliCommand() : (meta.cli_command || "");

      const papersHtml = papers.length
        ? papers.map((p) => {
            if (typeof p === "string") {
              return `<div class="folio-paper-item"><span class="folio-mono" style="font-size:0.72rem;color:var(--f-indigo);">arXiv:${esc(p)}</span></div>`;
            }
            const mods = Array.isArray(p.modules) ? p.modules.join(" · ") : "";
            return `
              <div class="folio-paper-item">
                <div style="display:flex;justify-content:space-between;gap:0.5rem;align-items:baseline;">
                  <strong class="folio-mono" style="font-size:0.72rem;color:var(--f-indigo);">${esc(p.id || "")}</strong>
                  <span class="folio-mono folio-muted" style="font-size:0.67rem;">${esc(p.authors || p.short || "")}</span>
                </div>
                <div style="font-weight:600;font-size:0.82rem;color:var(--f-ink);">${esc(p.title || p.short || "")}</div>
                ${p.paper_scope ? `<p class="folio-soft" style="font-size:0.75rem;line-height:1.45;">${esc(p.paper_scope)}</p>` : ""}
                ${mods ? `<span class="folio-mono folio-muted" style="font-size:0.66rem;">${esc(mods)}</span>` : ""}
              </div>
            `;
          }).join("")
        : `<p class="folio-soft">No provenance papers attached to this bundle.</p>`;

      plateSections.specimen.innerHTML = `
        <div class="folio-plate-header">
          <span class="folio-fig-id">PLATE 04 · Archival Cotton Four-Ink Key &amp; Epistemic Provenance</span>
          <span class="folio-fig-note">WCAG AA dual-theme contract</span>
        </div>

        <div class="folio-spec-grid">
          <div class="folio-plate-box" style="display:flex;flex-direction:column;gap:0.85rem;">
            <h2 class="folio-serif" style="font-size:1.22rem;font-weight:400;">Four-Ink Deliberation Palette</h2>
            <p class="folio-soft" style="font-size:0.82rem;text-wrap:pretty;">
              Ninety percent of ink remains neutral paper and warm charcoal. Each mineral ink carries one strict semantic role across all plates, paired with shape, dash style, and tabular labels.
            </p>
            <div class="folio-ink-row">
              <div class="folio-ink-swatch">
                <div class="folio-ink-bar" style="background:var(--f-indigo);"></div>
                <div class="folio-ink-meta"><strong class="folio-mono">Iron-Gall</strong><div class="folio-muted">Baseline · Operator</div></div>
              </div>
              <div class="folio-ink-swatch">
                <div class="folio-ink-bar" style="background:var(--f-sienna);"></div>
                <div class="folio-ink-meta"><strong class="folio-mono">Burnt Sienna</strong><div class="folio-muted">Focus · Divergence</div></div>
              </div>
              <div class="folio-ink-swatch">
                <div class="folio-ink-bar" style="background:var(--f-sage);"></div>
                <div class="folio-ink-meta"><strong class="folio-mono">Verdigris</strong><div class="folio-muted">Consensus · Allies</div></div>
              </div>
              <div class="folio-ink-swatch">
                <div class="folio-ink-bar" style="background:var(--f-ochre);"></div>
                <div class="folio-ink-meta"><strong class="folio-mono">Raw Ochre</strong><div class="folio-muted">Pivots ★ · K* · 90°</div></div>
              </div>
            </div>
            <div style="border-top:1px solid var(--f-rule);padding-top:0.7rem;display:grid;grid-template-columns:1fr 1fr;gap:0.75rem;font-size:0.78rem;">
              <div>
                <div class="folio-serif" style="font-size:1.2rem;">Newsreader Editorial</div>
                <div class="folio-muted">Plate titles, headlines, italic marginalia</div>
              </div>
              <div>
                <div class="folio-mono" style="font-size:0.92rem;">JetBrains Mono · |λ₂| 0.942</div>
                <div class="folio-muted">Tabular coordinates, K*, spread, bounds</div>
              </div>
            </div>
          </div>

          <div class="folio-plate-box" style="display:flex;flex-direction:column;gap:0.75rem;">
            <h2 class="folio-serif" style="font-size:1.22rem;font-weight:400;">Anatomy of a KLens Voice Glyph</h2>
            <p class="folio-soft" style="font-size:0.82rem;text-wrap:pretty;">
              Four deliberative dimensions unified in one tactile mark so silence, persistence, uptake, and geometric role remain legible at every scale:
            </p>
            <svg width="100%" viewBox="0 0 480 185" role="img" aria-label="Annotated anatomy of a KLens Voice Glyph">
              <title>Anatomy of a KLens Voice Glyph</title>
              <circle cx="110" cy="94" r="46" fill="var(--f-sienna)" fill-opacity="0.14" />
              <circle cx="110" cy="94" r="34" fill="none" stroke="var(--f-rule-strong)" stroke-width="1" stroke-dasharray="2.5,2.5" />
              <path d="${arcPath(110, 94, 34, 0, 260)}" fill="none" stroke="var(--f-sienna)" stroke-width="2.4" stroke-linecap="round" />
              <polygon points="110,49 105,57 115,57" fill="var(--f-ochre)" />
              <polygon points="110,80 96,104 124,104" fill="var(--f-sienna)" stroke="var(--f-paper)" stroke-width="1.6" />
              <g font-family="var(--f-mono)" font-size="9.5" fill="var(--f-ink)" stroke="var(--f-rule-strong)" stroke-width="0.8">
                <line x1="116" y1="53" x2="200" y2="34" /><text x="207" y="37" stroke="none">1. Role stamp (△ off-axis · ○ procedural)</text>
                <line x1="142" y1="74" x2="200" y2="70" /><text x="207" y="73" stroke="none">2. Outer compass arc = anchoring a</text>
                <line x1="124" y1="96" x2="200" y2="106" /><text x="207" y="109" stroke="none">3. Core silhouette (● consensus · ▲ 180° · ✦ 90°)</text>
                <line x1="146" y1="124" x2="200" y2="142" /><text x="207" y="145" stroke="none">4. Halo = uptake u · Hollow dashed = silent carry</text>
              </g>
            </svg>
          </div>
        </div>

        <div class="folio-plate-box">
          <div style="display:flex;justify-content:space-between;align-items:baseline;gap:0.75rem;flex-wrap:wrap;margin-bottom:0.75rem;">
            <h2 class="folio-serif" style="font-size:1.2rem;font-weight:400;">Epistemic Provenance &amp; Scientific Canon (${papers.length} Papers)</h2>
            <span class="folio-mono folio-muted" style="font-size:0.7rem;">Click Copy CLI for exact terminal parity</span>
          </div>
          <div class="folio-papers-grid">${papersHtml}</div>
          ${cliCmd ? `
            <div class="folio-cli-bar">
              <code class="folio-cli-code">${esc(cliCmd)}</code>
              <button type="button" id="folio-copy-cli" class="folio-btn is-mono is-indigo">Copy CLI</button>
            </div>
          ` : ""}
        </div>
      `;
    }

    function renderCurrentPlate() {
      renderControlStrip();
      if (activePlate === "broadsheet") renderBroadsheet();
      else if (activePlate === "tomograph") renderTomograph();
      else if (activePlate === "atlas") renderAtlas();
      else if (activePlate === "specimen") renderSpecimen();
    }

    function exportCurrentAtlasSvg() {
      const lensesReg = global.KLensLenses || {};
      const svgLib = global.KLensSvg;
      const renderer = lensesReg[atlasLensKey];
      if (!renderer || !svgLib) return;
      const st = store.getState();
      const svgTheme = theme === "dusk" ? "folio_dusk" : "folio";
      const isDossier = atlasDensity === "dossier" && Object.prototype.hasOwnProperty.call(DOSSIER_HEIGHTS, atlasLensKey);
      const w = 1200;
      const h = isDossier ? DOSSIER_HEIGHTS[atlasLensKey] : 760;
      const xml = svgLib.withTheme(svgTheme, () => {
        const vnode = renderer.render(bundle, {
          focus: st.focus.slice(),
          focusSpeakerId: st.focus.length > 0 ? st.focus[0] : null,
          compareSpeakerId: st.focus.length > 1 ? st.focus[1] : null,
          basinFocus: st.basinFocus,
          activeLens: atlasLensKey,
          time: { now: st.time.now, roundFloat: st.time.roundFloat, range: st.time.range ? st.time.range.slice() : null },
          roundIndex: st.time.now,
        }, { width: w, height: h, density: isDossier ? "dossier" : "compact", theme: svgTheme, virtual: true });
        return svgLib.serialize(vnode);
      });
      const blob = new Blob([xml], { type: "image/svg+xml;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `klens_folio_${atlasLensKey}_${theme}.svg`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }

    // Event delegation
    navBtns.forEach((btn) => {
      btn.addEventListener("click", () => setActivePlate(btn.dataset.plate));
    });

    themeBtn.addEventListener("click", () => {
      setTheme(theme === "dusk" ? "daylight" : "dusk");
    });

    if (switchJourneyBtn && onSwitchJourney) {
      switchJourneyBtn.addEventListener("click", () => onSwitchJourney());
    }

    if (switchObsBtn && onSwitchObservatory) {
      switchObsBtn.addEventListener("click", () => onSwitchObservatory());
    }

    prevRoundBtn.addEventListener("click", () => {
      store.setRound(Math.max(0, store.getState().time.now - 1), true);
    });
    nextRoundBtn.addEventListener("click", () => {
      store.setRound(Math.min(Math.max(0, T - 1), store.getState().time.now + 1), true);
    });
    playBtn.addEventListener("click", () => store.togglePlay());
    roundSlider.addEventListener("input", () => {
      store.setRound(Number(roundSlider.value), true);
    });
    voiceSelect.addEventListener("change", () => {
      const val = voiceSelect.value;
      if (val === "") store.clearFocus();
      else store.setFocus([Number.isNaN(Number(val)) ? val : Number(val)]);
    });
    clearFocusBtn.addEventListener("click", () => store.clearFocus());

    hostEl.addEventListener("click", (e) => {
      const target = e.target;
      if (!target || !target.closest) return;

      const jumpLens = target.closest("[data-jump-lens]");
      if (jumpLens) {
        openAtlasLens(jumpLens.dataset.jumpLens);
        return;
      }

      const openPlate = target.closest("[data-open-plate]");
      if (openPlate) {
        setActivePlate(openPlate.dataset.openPlate);
        return;
      }

      const cmpBtn = target.closest("[data-compare-speaker]");
      if (cmpBtn) {
        const raw = cmpBtn.dataset.compareSpeaker;
        const sid = Number.isNaN(Number(raw)) ? raw : Number(raw);
        store.commitSpeakerFocus(sid, true);
        return;
      }

      const spkBtn = target.closest("[data-focus-speaker]");
      if (spkBtn) {
        const scoutR = spkBtn.dataset.scoutRound;
        if (scoutR != null) store.setRound(Number(scoutR), true);
        const raw = spkBtn.dataset.focusSpeaker;
        const sid = Number.isNaN(Number(raw)) ? raw : Number(raw);
        store.commitSpeakerFocus(sid, Boolean(e.shiftKey));
        return;
      }

      const basinBtn = target.closest("[data-focus-basin]");
      if (basinBtn) {
        const scoutR = basinBtn.dataset.scoutRound;
        if (scoutR != null) store.setRound(Number(scoutR), true);
        const raw = basinBtn.dataset.focusBasin;
        const bid = Number.isNaN(Number(raw)) ? raw : Number(raw);
        store.commitBasinFocus(bid);
        return;
      }

      const orrMode = target.closest("[data-orrery-mode]");
      if (orrMode) {
        orreryMode = orrMode.dataset.orreryMode === "voices" ? "voices" : "rounds";
        renderBroadsheet();
        return;
      }

      const orrRound = target.closest("[data-orrery-round]");
      if (orrRound) {
        store.setRound(Number(orrRound.dataset.orreryRound), true);
        return;
      }

      const orrSpk = target.closest("[data-orrery-speaker]");
      if (orrSpk) {
        const raw = orrSpk.dataset.orrerySpeaker;
        store.commitSpeakerFocus(Number.isNaN(Number(raw)) ? raw : Number(raw), Boolean(e.shiftKey));
        return;
      }

      const trajR = target.closest("[data-traj-round]");
      if (trajR) {
        store.setRound(Number(trajR.dataset.trajRound), true);
        return;
      }

      const tomoR = target.closest("[data-tomo-round]");
      if (tomoR) {
        store.setRound(Number(tomoR.dataset.tomoRound), true);
        return;
      }

      const wwBtn = target.closest("[data-ww-preset]");
      if (wwBtn && WW_PRESETS[wwBtn.dataset.wwPreset]) {
        wwPreset = wwBtn.dataset.wwPreset;
        renderTomograph();
        return;
      }

      const slabBtn = target.closest("[data-slab-delta]");
      if (slabBtn) {
        slabDelta = Number(slabBtn.dataset.slabDelta);
        renderTomograph();
        return;
      }

      if (target.closest("#folio-scout-toggle")) {
        scoutOpen = !scoutOpen;
        renderTomograph();
        return;
      }

      const atlasBtn = target.closest("[data-atlas-lens]");
      if (atlasBtn) {
        atlasLensKey = atlasBtn.dataset.atlasLens;
        renderAtlas();
        return;
      }

      const densBtn = target.closest("[data-atlas-density]");
      if (densBtn) {
        atlasDensity = densBtn.dataset.atlasDensity === "dossier" ? "dossier" : "compact";
        renderAtlas();
        return;
      }

      if (target.closest("#folio-export-svg")) {
        exportCurrentAtlasSvg();
        return;
      }

      if (target.closest("#folio-copy-cli")) {
        const cmd = typeof store.buildCliCommand === "function" ? store.buildCliCommand() : (meta.cli_command || "");
        if (copyText) copyText(cmd, "Copied CLI command");
        else if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(cmd).catch(() => {});
        return;
      }

      // Click inside embedded Atlas SVG
      const atlasHost = target.closest("#folio-atlas-svg-host");
      if (atlasHost) {
        const svgSpk = target.closest("[data-speaker-id]");
        if (svgSpk) {
          const raw = svgSpk.dataset.speakerId;
          store.commitSpeakerFocus(Number.isNaN(Number(raw)) ? raw : Number(raw), Boolean(e.shiftKey));
          return;
        }
        const svgBasin = target.closest("[data-basin-id]");
        if (svgBasin) {
          const raw = svgBasin.dataset.basinId;
          store.commitBasinFocus(Number.isNaN(Number(raw)) ? raw : Number(raw));
          return;
        }
        const svgRound = target.closest("[data-round-index]");
        if (svgRound) {
          const rVal = Number(svgRound.dataset.roundIndex);
          if (Number.isFinite(rVal)) store.setRound(rVal, true);
        }
      }
    });

    hostEl.addEventListener("input", (e) => {
      if (e.target && e.target.id === "folio-prune-slider") {
        prunePct = Number(e.target.value);
        const valEl = hostEl.querySelector("#folio-prune-val");
        if (valEl) valEl.textContent = `≥ ${prunePct}%`;
        const svgEl = hostEl.querySelector("#folio-orrery-svg");
        if (svgEl) {
          const st = store.getState();
          const rIdx = clamp(st.time.now, 0, Math.max(0, T - 1));
          svgEl.outerHTML = buildOrrerySvg(rIdx, st);
        }
      }
    });

    store.subscribe((_st, changeMeta) => {
      if (!isVisible) return;
      if (changeMeta && changeMeta.hoverOnly) return;
      renderCurrentPlate();
    });

    const folioCopyCliBtn = hostEl.querySelector("#folio-copy-cli");
    const folioExportCsvBtn = hostEl.querySelector("#folio-export-csv");
    const folioBackAtlas = hostEl.querySelector("#folio-back-atlas");
    if (folioBackAtlas && global.location && /^https?:$/i.test(global.location.protocol)) {
      folioBackAtlas.hidden = false;
    }
    if (folioCopyCliBtn) {
      folioCopyCliBtn.addEventListener("click", () => {
        const base =
          (typeof store.buildCliCommand === "function" ? store.buildCliCommand() : "") ||
          meta.cli_command ||
          "klens ui <transcript.json>";
        const cmd = /--surface\b/.test(base) ? base : `${base} --surface folio`;
        if (global.navigator && global.navigator.clipboard && global.navigator.clipboard.writeText) {
          global.navigator.clipboard.writeText(cmd).catch(() => {});
        }
        folioCopyCliBtn.textContent = "Copied";
        setTimeout(() => { folioCopyCliBtn.textContent = "Copy CLI"; }, 1400);
      });
    }
    if (folioExportCsvBtn) {
      folioExportCsvBtn.addEventListener("click", () => {
        const cols = ["round_id", "active_count", "lambda_2", "k_star", "spread_D", "rate_r", "regime", "topological_state", "is_pivot", "nearest_basin_label"];
        const rows = [cols.join(",")];
        for (let i = 0; i < ROUNDS.length; i++) {
          const r = ROUNDS[i] || {};
          rows.push(cols.map((k) => JSON.stringify(r[k] == null ? "" : r[k])).join(","));
        }
        const blob = new Blob([rows.join("\n")], { type: "text/csv;charset=utf-8" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `${(meta.title || "klens").toLowerCase().replace(/[^a-z0-9]+/g, "_")}_telemetry.csv`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      });
    }

    (function applyFolioBootTheme() {
      let bootTheme = global.__KLENS_JOURNEY_OPTS__ && global.__KLENS_JOURNEY_OPTS__.theme;
      try {
        const sp = new URLSearchParams((global.location && global.location.search) || "");
        if (sp.get("theme")) bootTheme = sp.get("theme");
      } catch (_e) {}
      if (bootTheme === "dusk") setTheme("dusk");
    })();

    return {
      show: () => {
        isVisible = true;
        hostEl.hidden = false;
        renderCurrentPlate();
      },
      hide: () => {
        isVisible = false;
        hostEl.hidden = true;
      },
      setPlate: setActivePlate,
      getPlate: () => activePlate,
      setTheme,
      getTheme: () => theme,
      openLens: openAtlasLens,
      renderNow: () => {
        if (isVisible) renderCurrentPlate();
      },
    };
  }

  global.KLensFolio = { mount };
})(window);
