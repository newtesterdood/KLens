(function (global) {
  "use strict";

  function escapeHtml(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function getSpeakerId(spk, idx) {
    if (spk && spk.id !== undefined && spk.id !== null) return spk.id;
    if (spk && spk.idx !== undefined && spk.idx !== null) return spk.idx;
    return idx;
  }

  function isSpoken(st) {
    if (!st) return false;
    return Boolean(st.spoken !== undefined ? st.spoken : st.active);
  }

  function matrixCell(mat, i, j) {
    if (!Array.isArray(mat) || !Array.isArray(mat[i])) return null;
    const v = mat[i][j];
    return typeof v === "number" && Number.isFinite(v) ? v : null;
  }

  function buildSparklineSvg(values, color, activeIdx, totalRounds) {
    const W = 48;
    const H = 16;
    const arr = Array.isArray(values) && values.length > 0 ? values : [0];
    const n = arr.length;
    const maxV = Math.max(0.05, ...arr.map((v) => (typeof v === "number" && Number.isFinite(v) ? v : 0)));
    const pts = [];
    for (let i = 0; i < n; i++) {
      const x = n > 1 ? (i / (n - 1)) * (W - 4) + 2 : W * 0.5;
      const v = typeof arr[i] === "number" && Number.isFinite(arr[i]) ? arr[i] : 0;
      const y = H - 2.5 - (v / maxV) * (H - 5);
      pts.push(`${x.toFixed(1)},${y.toFixed(1)}`);
    }
    const idx = Math.max(0, Math.min(n - 1, totalRounds > 1 ? Math.round((activeIdx / (totalRounds - 1)) * (n - 1)) : 0));
    const cx = n > 1 ? (idx / (n - 1)) * (W - 4) + 2 : W * 0.5;
    const cv = typeof arr[idx] === "number" && Number.isFinite(arr[idx]) ? arr[idx] : 0;
    const cy = H - 2.5 - (cv / maxV) * (H - 5);
    return `<svg class="spk-spark" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true">
      <polyline points="${pts.join(" ")}" fill="none" stroke="${escapeHtml(color)}" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" opacity="0.82"/>
      <circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="2.2" fill="#f8fafc" stroke="${escapeHtml(color)}" stroke-width="1.1"/>
    </svg>`;
  }

  function buildMiniFootprintSvg(basins, wBase, wNow, color) {
    const S = 112;
    const cx = S * 0.5;
    const cy = S * 0.5;
    const R = 36;
    const K = Math.max(1, basins.length);

    const normArr = (arr) => {
      const out = [];
      for (let k = 0; k < K; k++) {
        const v = Array.isArray(arr) && typeof arr[k] === "number" && Number.isFinite(arr[k]) ? arr[k] : 0;
        out.push(Math.max(0, Math.min(1, v)));
      }
      const m = Math.max(0.25, ...out);
      return out.map((v) => v / m);
    };

    const nBase = normArr(wBase);
    const nNow = normArr(wNow);
    const parts = [];

    if (K === 1) {
      const r0 = 10 + nBase[0] * (R - 10);
      const r1 = 10 + nNow[0] * (R - 10);
      parts.push(`<circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="rgba(148,163,184,0.2)" stroke-width="1"/>`);
      parts.push(`<circle cx="${cx}" cy="${cy}" r="${r0.toFixed(1)}" fill="none" stroke="#94a3b8" stroke-width="1.3" stroke-dasharray="3 2"/>`);
      parts.push(`<circle cx="${cx}" cy="${cy}" r="${r1.toFixed(1)}" fill="${escapeHtml(color)}" fill-opacity="0.28" stroke="${escapeHtml(color)}" stroke-width="1.8"/>`);
    } else if (K === 2) {
      const yBase = cy - 12;
      const yNow = cy + 12;
      parts.push(`<line x1="16" y1="${yBase}" x2="${S - 16}" y2="${yBase}" stroke="rgba(148,163,184,0.3)" stroke-width="4" stroke-linecap="round"/>`);
      parts.push(`<line x1="16" y1="${yBase}" x2="${(16 + nBase[0] * (S - 32)).toFixed(1)}" y2="${yBase}" stroke="#94a3b8" stroke-width="4" stroke-dasharray="3 2"/>`);
      parts.push(`<line x1="16" y1="${yNow}" x2="${S - 16}" y2="${yNow}" stroke="rgba(148,163,184,0.3)" stroke-width="5" stroke-linecap="round"/>`);
      parts.push(`<line x1="16" y1="${yNow}" x2="${(16 + nNow[0] * (S - 32)).toFixed(1)}" y2="${yNow}" stroke="${escapeHtml(color)}" stroke-width="5" stroke-linecap="round"/>`);
      parts.push(`<text x="16" y="20" fill="${escapeHtml(basins[0].color || "#38bdf8")}" font-size="8" font-family="monospace">B1</text>`);
      parts.push(`<text x="${S - 16}" y="20" text-anchor="end" fill="${escapeHtml(basins[1].color || "#a78bfa")}" font-size="8" font-family="monospace">B2</text>`);
    } else {
      for (let ring = 1; ring <= 2; ring++) {
        const rr = (R * ring) / 2;
        const ringPts = [];
        for (let k = 0; k < K; k++) {
          const ang = -Math.PI / 2 + (k * Math.PI * 2) / K;
          ringPts.push(`${(cx + rr * Math.cos(ang)).toFixed(1)},${(cy + rr * Math.sin(ang)).toFixed(1)}`);
        }
        parts.push(`<polygon points="${ringPts.join(" ")}" fill="none" stroke="rgba(148,163,184,0.18)" stroke-width="1"/>`);
      }

      const basePts = [];
      const nowPts = [];
      for (let k = 0; k < K; k++) {
        const ang = -Math.PI / 2 + (k * Math.PI * 2) / K;
        const ux = Math.cos(ang);
        const uy = Math.sin(ang);
        parts.push(`<line x1="${cx}" y1="${cy}" x2="${(cx + R * ux).toFixed(1)}" y2="${(cy + R * uy).toFixed(1)}" stroke="rgba(148,163,184,0.22)" stroke-width="1"/>`);
        const rb = 6 + nBase[k] * (R - 6);
        const rn = 6 + nNow[k] * (R - 6);
        basePts.push(`${(cx + rb * ux).toFixed(1)},${(cy + rb * uy).toFixed(1)}`);
        nowPts.push(`${(cx + rn * ux).toFixed(1)},${(cy + rn * uy).toFixed(1)}`);

        const lx = cx + (R + 10) * ux;
        const ly = cy + (R + 10) * uy;
        const bCol = (basins[k] && basins[k].color) || "#94a3b8";
        parts.push(`<circle cx="${(cx + (R + 2) * ux).toFixed(1)}" cy="${(cy + (R + 2) * uy).toFixed(1)}" r="2.4" fill="${escapeHtml(bCol)}"/>`);
        parts.push(`<text x="${lx.toFixed(1)}" y="${(ly + 3).toFixed(1)}" text-anchor="middle" fill="#94a3b8" font-size="8" font-family="monospace">B${k + 1}</text>`);
      }

      parts.push(`<polygon points="${basePts.join(" ")}" fill="none" stroke="#94a3b8" stroke-width="1.35" stroke-dasharray="3 2"/>`);
      parts.push(`<polygon points="${nowPts.join(" ")}" fill="${escapeHtml(color)}" fill-opacity="0.26" stroke="${escapeHtml(color)}" stroke-width="1.8"/>`);
    }

    return `<svg class="mini-footprint-svg" viewBox="0 0 ${S} ${S}" width="${S}" height="${S}" aria-label="R1 baseline vs live basin footprint">${parts.join("")}</svg>`;
  }

  function mount(hostEl, bundle, store) {
    const ROUNDS = (bundle && bundle.rounds) || [];
    const SPEAKERS = (bundle && bundle.speakers) || [];
    const BASINS = (bundle && bundle.basins) || [];
    const DSPACE = (bundle && bundle.dspace_summaries) || {};
    const DYN_SUMMARY =
      (bundle && bundle.lenses && bundle.lenses.dynamics && bundle.lenses.dynamics.summary) || {};
    const INTEGRITY_DATA = (bundle && bundle.lenses && bundle.lenses.integrity) || {};
    const NLI_TELEMETRY =
      (bundle && bundle.provenance && bundle.provenance.hybrid_nli_telemetry) || {};
    const WARMUP = (bundle && bundle.meta && bundle.meta.warmup) || null;
    const RAW_BLOCKS = (bundle && bundle.context_track && Array.isArray(bundle.context_track.blocks)
      ? bundle.context_track.blocks
      : []);
    const T = ROUNDS.length;
    const WARMUP_PHASE_INDEX =
      WARMUP && WARMUP.phase_index != null
        ? Number(WARMUP.phase_index)
        : T <= 2
          ? 1
          : T <= 4
            ? 2
            : T <= 7
              ? 3
              : 4;
    const MANIFOLD_N = Math.max(
      1,
      SPEAKERS.filter((s) => s && s.in_manifold !== false).length || SPEAKERS.length
    );

    const SPEAKER_PROFILES =
      global.KLensGlyphs && typeof global.KLensGlyphs.buildSpeakerProfileMap === "function"
        ? global.KLensGlyphs.buildSpeakerProfileMap(bundle)
        : new Map();
    const integrityById = new Map();
    const integrityByName = new Map();
    const rawIntProfiles = Array.isArray(INTEGRITY_DATA.agent_profiles)
      ? INTEGRITY_DATA.agent_profiles
      : [];
    for (let i = 0; i < rawIntProfiles.length; i++) {
      const p = rawIntProfiles[i];
      if (!p) continue;
      if (p.speaker_id != null) integrityById.set(Number(p.speaker_id), p);
      if (p.speaker != null) integrityByName.set(String(p.speaker), p);
    }

    const glyphSvgCache = new Map();
    function buildInlineVoiceGlyphSvg(speakerId, active, sizePx) {
      const sz = sizePx || 18;
      const act = Boolean(active);
      const cacheKey = `${speakerId}:${act ? 1 : 0}:${sz}`;
      if (glyphSvgCache.has(cacheKey)) return glyphSvgCache.get(cacheKey);

      const spk = store.speakerById.get(speakerId);
      const svgLib = global.KLensSvg;
      const glyphsLib = global.KLensGlyphs;
      if (!svgLib || !glyphsLib || typeof glyphsLib.drawVoiceGlyph !== "function") {
        const dot = `<span class="rr-dot" style="background:${escapeHtml((spk && spk.color) || "#38bdf8")}"></span>`;
        glyphSvgCache.set(cacheKey, dot);
        return dot;
      }

      const prof = SPEAKER_PROFILES.get(speakerId) || SPEAKER_PROFILES.get(Number(speakerId)) || {};
      const xml = svgLib.withTheme("dark", () => {
        const ctx = svgLib.createContext({ virtual: true });
        const svg = ctx.el("svg", {
          xmlns: svgLib.SVG_NS,
          className: "klens-inline-glyph",
          viewBox: "1 1 20 20",
          width: sz,
          height: sz,
          "aria-hidden": "true",
        });
        glyphsLib.drawVoiceGlyph(svg, {
          cx: 11,
          cy: 11,
          role: prof.role || (spk && spk.triad_role) || "Consensus",
          isProcedural: Boolean(prof.isProcedural),
          anchoringNorm: prof.anchoringNorm != null ? prof.anchoringNorm : 0.45,
          uptakeNorm: prof.uptakeNorm != null ? prof.uptakeNorm : 0.4,
          active: act,
          r2: prof.r2,
          lowConfidence: Boolean(prof.lowConfidence),
          warmupLocked: WARMUP_PHASE_INDEX <= 2,
          baseRadius: 3.8,
          showArc: true,
          showAura: false,
        });
        return svgLib.serialize(svg);
      });
      glyphSvgCache.set(cacheKey, xml);
      return xml;
    }

    function stanceSourceLabel() {
      const src = String(NLI_TELEMETRY.stance_source || "").toLowerCase();
      if (src === "nli_explicit") return "NLI Explicit";
      if (src === "nli_auto_anchors") return "NLI Auto Anchors";
      return "SVD Fallback";
    }

    function isOkawaLockInWatch(rIdx, rObj) {
      const reg = String((rObj && rObj.regime) || DYN_SUMMARY.final_regime || "").toUpperCase();
      if (reg !== "CONVERGING") return false;
      const rId = rObj && rObj.round_id != null ? Number(rObj.round_id) : rIdx + 1;
      const ecpR = INTEGRITY_DATA.ecp_round != null ? Number(INTEGRITY_DATA.ecp_round) : null;
      if (ecpR !== null && rId >= ecpR) return true;
      const kStar =
        rObj && typeof rObj.k_star === "number" && Number.isFinite(rObj.k_star)
          ? rObj.k_star
          : null;
      const novArr = Array.isArray(INTEGRITY_DATA.round_novelty_rates)
        ? INTEGRITY_DATA.round_novelty_rates
        : null;
      const nov =
        novArr && typeof novArr[rIdx] === "number" && Number.isFinite(novArr[rIdx])
          ? novArr[rIdx]
          : null;
      return kStar !== null && kStar / MANIFOLD_N < 0.45 && nov !== null && nov < 0.3;
    }

    const roundSpeeds = ROUNDS.map((r, idx) => {
      if (idx === 0) return 0;
      const p0 = ROUNDS[idx - 1] && ROUNDS[idx - 1].centroid_3d;
      const p1 = r && r.centroid_3d;
      if (!Array.isArray(p0) || !Array.isArray(p1)) return 0;
      return Math.hypot(
        (p1[0] || 0) - (p0[0] || 0),
        (p1[1] || 0) - (p0[1] || 0),
        (p1[2] || 0) - (p0[2] || 0)
      );
    });

    const roundIdToIndex = new Map();
    ROUNDS.forEach((r, idx) => {
      if (r.round_id !== undefined) roundIdToIndex.set(r.round_id, idx);
    });

    const normalizedBlocks = RAW_BLOCKS.map((blk, bIdx) => {
      let rIdx = blk.round_index;
      if (rIdx === undefined || rIdx === null) {
        rIdx = roundIdToIndex.has(blk.round_id) ? roundIdToIndex.get(blk.round_id) : Math.min(T - 1, bIdx);
      }
      const spk = store.speakerById.get(blk.speaker_id);
      return {
        id: blk.id || `blk_${bIdx}`,
        round_index: Math.max(0, Math.min(Math.max(0, T - 1), rIdx)),
        round_id: blk.round_id !== undefined ? blk.round_id : rIdx + 1,
        scene_id: blk.scene_id || null,
        kind: blk.kind || "utterance",
        speaker_id: blk.speaker_id,
        speaker_name: blk.speaker_name || (spk && (spk.short_name || spk.name)) || (blk.kind === "prose" ? "Narrator" : "Speaker"),
        speaker_color: (spk && spk.color) || "#94a3b8",
        addressee_id: blk.addressee_id,
        text: String(blk.text || ""),
        attribution: blk.attribution || null,
      };
    });

    hostEl.innerHTML = `
      <div class="rail-tabs" role="tablist" aria-label="Inspector tabs">
        <button type="button" class="rail-tab active" role="tab" aria-selected="true" data-tab="roster">Roster / Follow</button>
        <button type="button" class="rail-tab" role="tab" aria-selected="false" data-tab="context">Context Track</button>
        <button type="button" class="rail-tab mobile-only-tab" role="tab" aria-selected="false" data-tab="lenses">Lenses</button>
      </div>
      <div class="rail-body">
        <div class="rail-pane rail-pane-roster scroll-thin" id="klens-pane-roster">
          <div class="focus-card-slot"></div>
          <div class="roster-hdr">
            <span class="roster-title">Participants (DOI)</span>
            <span class="roster-hint">Click follow · Shift+click pair</span>
          </div>
          <div class="roster-list"></div>
        </div>
        <div class="rail-pane rail-pane-context" id="klens-pane-context" hidden>
          <div class="ctx-toolbar">
            <div class="ctx-mode-pills">
              <button type="button" class="ctx-mode-btn active" data-ctx-mode="full">Full Prose</button>
              <button type="button" class="ctx-mode-btn" data-ctx-mode="fisheye">Fisheye Thread</button>
            </div>
            <span class="ctx-count-badge"></span>
          </div>
          <div class="ctx-scroll-viewport scroll-thin">
            <div class="ctx-spacer-top"></div>
            <div class="ctx-items-host"></div>
            <div class="ctx-spacer-bottom"></div>
          </div>
        </div>
      </div>
    `;

    const tabBtns = hostEl.querySelectorAll(".rail-tab");
    const rosterPane = hostEl.querySelector("#klens-pane-roster");
    const contextPane = hostEl.querySelector("#klens-pane-context");
    const focusCardSlot = hostEl.querySelector(".focus-card-slot");
    const rosterListEl = hostEl.querySelector(".roster-list");
    const ctxModeBtns = hostEl.querySelectorAll("[data-ctx-mode]");
    const ctxCountBadge = hostEl.querySelector(".ctx-count-badge");
    const ctxViewport = hostEl.querySelector(".ctx-scroll-viewport");
    const ctxSpacerTop = hostEl.querySelector(".ctx-spacer-top");
    const ctxItemsHost = hostEl.querySelector(".ctx-items-host");
    const ctxSpacerBottom = hostEl.querySelector(".ctx-spacer-bottom");

    const expandedFoldKeys = new Set();
    let virtualItems = [];
    let prefixTops = [];
    let totalHeight = 0;
    let userScrollUntil = 0;
    let lastAutoScrolledRound = -1;
    let ignoringScrollEvent = false;

    function syncTabs() {
      const st = store.getState();
      const isMobile = global.matchMedia && global.matchMedia("(max-width: 960px)").matches;
      const activeKey = isMobile ? st.mobileTab : st.railTab;

      tabBtns.forEach((btn) => {
        const isAct = btn.dataset.tab === activeKey;
        btn.classList.toggle("active", isAct);
        btn.setAttribute("aria-selected", isAct ? "true" : "false");
      });

      const showRoster = activeKey === "roster" || (!isMobile && st.railTab === "roster");
      const showContext = activeKey === "context" || (!isMobile && st.railTab === "context");
      rosterPane.hidden = !showRoster;
      contextPane.hidden = !showContext;

      ctxModeBtns.forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.ctxMode === st.contextMode);
      });
    }

    function renderDualContrastCard(idA, idB, rIdx) {
      const spA = store.speakerById.get(idA);
      const spB = store.speakerById.get(idB);
      if (!spA || !spB) return "";

      const iA = store.speakerIndexById.get(idA);
      const iB = store.speakerIndexById.get(idB);
      const angle = matrixCell(DSPACE.pairwise_angle_deg, iA, iB);
      const cos0 = matrixCell(DSPACE.pairwise_cos_start, iA, iB);
      const cos1 = matrixCell(DSPACE.pairwise_cos_end, iA, iB);
      const omega = matrixCell(DSPACE.basin_overlap_omega, iA, iB);

      let angleClass = "Aligned";
      let tone = "emerald";
      if (angle !== null) {
        if (angle >= 125) {
          angleClass = "Contrarian ~180°";
          tone = "rose";
        } else if (angle >= 55) {
          angleClass = "Orthogonal ~90°";
          tone = "amber";
        }
      }

      const stA = store.getSpeakerStateAt(rIdx, idA);
      const stB = store.getSpeakerStateAt(rIdx, idB);
      const topBasin = (spSt) => {
        if (!spSt || !Array.isArray(spSt.basin_weights) || spSt.basin_weights.length === 0) return null;
        let best = 0;
        for (let k = 1; k < spSt.basin_weights.length; k++) {
          if (spSt.basin_weights[k] > spSt.basin_weights[best]) best = k;
        }
        return BASINS[best] ? BASINS[best].label : `Basin ${best + 1}`;
      };
      const bA = topBasin(stA);
      const bB = topBasin(stB);
      const wellNote =
        bA && bB ? (bA === bB ? `Shared well: ${bA}` : `Disjoint: ${bA} vs ${bB}`) : "Basin overlap computed";

      const deltaCos =
        cos0 !== null && cos1 !== null ? `${cos0.toFixed(2)} → ${cos1.toFixed(2)}` : "n/a";

      return `
        <section class="focus-card dual-card">
          <div class="fc-head">
            <div class="fc-pair-title">
              ${buildInlineVoiceGlyphSvg(idA, isSpoken(stA), 19)}
              <span>${escapeHtml(spA.short_name || spA.name)}</span>
              <span class="fc-vs">vs</span>
              ${buildInlineVoiceGlyphSvg(idB, isSpoken(stB), 19)}
              <span>${escapeHtml(spB.short_name || spB.name)}</span>
            </div>
            <button type="button" class="fc-clear-btn" data-action="clear-focus">Clear</button>
          </div>
          <div class="fc-dual-kpis">
            <div class="fc-kpi">
              <span class="fc-kpi-lbl">d-Space Angle</span>
              <span class="fc-kpi-val tone-${tone}">${angle !== null ? `${angle.toFixed(1)}°` : "n/a"}</span>
              <span class="fc-kpi-sub">${angleClass}</span>
            </div>
            <div class="fc-kpi">
              <span class="fc-kpi-lbl">Δ cos (R1→RT)</span>
              <span class="fc-kpi-val">${deltaCos}</span>
              <span class="fc-kpi-sub">Ω = ${omega !== null ? omega.toFixed(2) : "n/a"}</span>
            </div>
          </div>
          <div class="fc-well-line">${escapeHtml(wellNote)}</div>
        </section>
      `;
    }

    function renderSpeakerFollowCard(fid, rIdx) {
      const spk = store.speakerById.get(fid);
      if (!spk) return "";
      const spSt = store.getSpeakerStateAt(rIdx, fid);
      const spoken = isSpoken(spSt);
      const spokenList = store.spokenRoundsBySpeaker.get(fid) || [];
      const firstSpokenIdx = spokenList.length > 0 ? spokenList[0] : 0;
      const baseSt = store.getSpeakerStateAt(firstSpokenIdx, fid);
      const wBase = baseSt && Array.isArray(baseSt.basin_weights) ? baseSt.basin_weights : [];
      const wNow = spSt && Array.isArray(spSt.basin_weights) ? spSt.basin_weights : wBase;

      const lamLoad =
        typeof spk.mode_loading_l2 === "number" && Number.isFinite(spk.mode_loading_l2)
          ? spk.mode_loading_l2.toFixed(2)
          : "n/a";
      const dKstar =
        typeof spk.leave_one_out_delta_k_star === "number" && Number.isFinite(spk.leave_one_out_delta_k_star)
          ? `${spk.leave_one_out_delta_k_star >= 0 ? "+" : ""}${spk.leave_one_out_delta_k_star.toFixed(2)}`
          : "n/a";

      const tags = [];
      const seenTags = new Set();
      if (spk.triad_role) {
        seenTags.add(String(spk.triad_role).trim().toLowerCase());
        tags.push(`<span class="fc-tag role">${escapeHtml(spk.triad_role)}</span>`);
      }
      if (Array.isArray(spk.layer2_tags)) {
        spk.layer2_tags.forEach((t) => {
          const norm = String(t || "").trim().toLowerCase();
          if (!norm || seenTags.has(norm) || tags.length >= 4) return;
          seenTags.add(norm);
          tags.push(`<span class="fc-tag">${escapeHtml(t)}</span>`);
        });
      }

      let quoteHtml = "";
      if (spoken) {
        let qText = spSt && spSt.quote ? spSt.quote : "";
        if (!qText) {
          const blk = normalizedBlocks.find((b) => b.round_index === rIdx && b.speaker_id === fid);
          if (blk) qText = blk.text;
        }
        quoteHtml = `<div class="fc-quote">&ldquo;${escapeHtml(qText || "Spoke in this round.")}&rdquo;</div>`;
      } else {
        const prevIdx = store.getLastSpokenRoundBefore(fid, rIdx);
        const prevId =
          prevIdx !== null && ROUNDS[prevIdx]
            ? ROUNDS[prevIdx].round_id !== undefined
              ? ROUNDS[prevIdx].round_id
              : prevIdx + 1
            : null;
        quoteHtml = `<div class="fc-silent-badge">${
          prevId !== null ? `Silent (carried forward from R${prevId})` : "Silent (not yet spoken)"
        }</div>`;
      }

      const miniSvg = BASINS.length > 0 ? buildMiniFootprintSvg(BASINS, wBase, wNow, spk.color || "#38bdf8") : "";
      const intProf =
        integrityById.get(Number(fid)) ||
        (spk.name ? integrityByName.get(String(spk.name)) : null) ||
        null;
      const sLabel = stanceSourceLabel();
      let beliefPart = "";
      if (WARMUP_PHASE_INDEX <= 2) {
        beliefPart = `<span class="fc-tel-sep">·</span><span class="fc-tel-cal">Calibrating (Phase ${WARMUP_PHASE_INDEX === 1 ? "I" : "II"})</span>`;
      } else if (
        intProf &&
        typeof intProf.anchoring_a === "number" &&
        typeof intProf.uptake_u === "number"
      ) {
        const r2Val =
          typeof intProf.belief_fit_r2 === "number" && Number.isFinite(intProf.belief_fit_r2)
            ? intProf.belief_fit_r2
            : null;
        const r2Cls = r2Val !== null && r2Val < 0.25 ? " fc-r2-low" : "";
        const r2Txt =
          r2Val !== null
            ? `<span class="fc-tel-sep">·</span><span class="fc-tel-r2${r2Cls}" title="${r2Val < 0.25 ? "Low within-session Belief Engine fit (arXiv:2605.15343)" : "Belief Engine fit R²"}">R²=${r2Val.toFixed(2)}${r2Val < 0.25 ? " low" : ""}</span>`
            : "";
        beliefPart = `<span class="fc-tel-sep">·</span><span>a=${intProf.anchoring_a.toFixed(2)} u=${intProf.uptake_u.toFixed(2)}</span>${r2Txt}`;
      }
      const telemetryLineHtml = `
        <div class="fc-telemetry-line">
          <span>Stance: <strong>${escapeHtml(sLabel)}</strong></span>
          ${beliefPart}
        </div>
      `;

      return `
        <section class="focus-card follow-card" style="border-left-color:${escapeHtml(spk.color || "#38bdf8")}">
          <div class="fc-head">
            <div class="fc-title-wrap">
              ${buildInlineVoiceGlyphSvg(fid, spoken, 20)}
              <span class="fc-name">${escapeHtml(spk.name || spk.short_name)}</span>
            </div>
            <button type="button" class="fc-clear-btn" data-action="clear-focus">Clear</button>
          </div>
          <div class="fc-tags">${tags.join("")}</div>
          ${telemetryLineHtml}
          <div class="fc-body-grid">
            <div class="fc-stats-col">
              <div class="fc-stat-row"><span>|λ₂| load</span><strong>${lamLoad}</strong></div>
              <div class="fc-stat-row"><span>ΔK* (LOO)</span><strong>${dKstar}</strong></div>
              <div class="fc-stat-row"><span>Spoken</span><strong>${spokenList.length} / ${T}</strong></div>
              <div class="fc-spoken-nav">
                <button type="button" class="fc-nav-btn" data-action="prev-spoken">◀ Spoken</button>
                <button type="button" class="fc-nav-btn" data-action="next-spoken">Spoken ▶</button>
              </div>
            </div>
            <div class="fc-footprint-col">
              ${miniSvg}
              <div class="fc-fp-legend"><span>--- R1</span><span>━ Rt</span></div>
            </div>
          </div>
          ${quoteHtml}
        </section>
      `;
    }

    function renderBasinFocusCard(basinId, rIdx) {
      const bIdx = BASINS.findIndex((b, idx) => (b.id !== undefined ? b.id : idx) === basinId);
      const basin = bIdx >= 0 ? BASINS[bIdx] : null;
      if (!basin) return "";

      const terms = (basin.terms || basin.keywords || [])
        .slice(0, 5)
        .map((t) => `<span class="fc-tag">${escapeHtml(t)}</span>`)
        .join("");

      const occupants = [];
      for (let i = 0; i < SPEAKERS.length; i++) {
        const sid = getSpeakerId(SPEAKERS[i], i);
        const spSt = store.getSpeakerStateAt(rIdx, sid);
        const w = spSt && Array.isArray(spSt.basin_weights) ? spSt.basin_weights[bIdx] : 0;
        if (typeof w === "number" && w >= 0.3) {
          occupants.push({ spk: SPEAKERS[i], sid, w });
        }
      }
      occupants.sort((a, b) => b.w - a.w);
      const occHtml = occupants
        .slice(0, 6)
        .map(
          ({ spk, sid, w }) =>
            `<button type="button" class="fc-occ-chip" data-pick-speaker="${escapeHtml(sid)}">
              <span class="fc-dot" style="background:${escapeHtml(spk.color || "#38bdf8")}"></span>
              ${escapeHtml(spk.short_name || spk.name)} (${Math.round(w * 100)}%)
            </button>`
        )
        .join("");

      const massStr =
        typeof basin.mass_share === "number" ? `${(basin.mass_share * 100).toFixed(0)}%` : "n/a";
      const fidStr =
        typeof basin.in_plane_fidelity === "number" ? `${(basin.in_plane_fidelity * 100).toFixed(0)}%` : "n/a";
      const pc3Str =
        typeof basin.pc3_elevation === "number" ? basin.pc3_elevation.toFixed(2) : "n/a";

      return `
        <section class="focus-card basin-card" style="border-left-color:${escapeHtml(basin.color || "#38bdf8")}">
          <div class="fc-head">
            <div class="fc-title-wrap">
              <span class="fc-dot" style="background:${escapeHtml(basin.color || "#38bdf8")}"></span>
              <span class="fc-name">${escapeHtml(basin.label || `Basin ${bIdx + 1}`)}</span>
            </div>
            <button type="button" class="fc-clear-btn" data-action="clear-focus">Clear</button>
          </div>
          <div class="fc-tags">${terms}</div>
          <div class="fc-basin-kpis">
            <span>Mass <strong>${massStr}</strong></span>
            <span>In-plane <strong>${fidStr}</strong></span>
            <span>PC3 <strong>${pc3Str}</strong></span>
          </div>
          ${occHtml ? `<div class="fc-occ-list">${occHtml}</div>` : ""}
        </section>
      `;
    }

    function buildRateChartSvg(rIdx) {
      if (T === 0) return "";
      const W = 286;
      const H = 64;
      const padL = 30;
      const padR = 8;
      const padT = 8;
      const padB = 14;
      const plotW = W - padL - padR;
      const plotH = H - padT - padB;
      const midY = padT + plotH * 0.5;
      const rates = ROUNDS.map((r) => (typeof r.rate_r === "number" && Number.isFinite(r.rate_r) ? r.rate_r : 0));
      const maxAbs = Math.max(0.08, ...rates.map((v) => Math.abs(v))) * 1.15;
      const pctLabel = Math.round(maxAbs * 100);
      const slot = plotW / Math.max(1, T);
      const barW = Math.max(2, Math.min(18, slot * 0.62));
      const spoilerFree = Boolean(store.getState().spoilerFree);
      const bars = [];
      for (let i = 0; i < T; i++) {
        const rv = rates[i];
        const cx = padL + i * slot + slot * 0.5;
        const veiled = spoilerFree && i > rIdx;
        const bh = veiled ? 2.4 : Math.max(1.4, (Math.abs(rv) / maxAbs) * (plotH * 0.46));
        const y = veiled ? midY - 1.2 : rv >= 0 ? midY - bh : midY;
        const col = veiled ? "#475569" : rv > 0.008 ? "#10b981" : rv < -0.008 ? "#f43f5e" : "#64748b";
        const isNow = i === rIdx;
        bars.push(
          `<rect class="dyn-seek-bar" data-seek-round="${i}" x="${(cx - barW * 0.5).toFixed(1)}" y="${y.toFixed(1)}" width="${barW.toFixed(1)}" height="${bh.toFixed(1)}" rx="1.6" fill="${col}" fill-opacity="${veiled ? "0.28" : isNow ? "1" : "0.78"}"${isNow ? ' stroke="#f8fafc" stroke-width="1"' : ""}/>`
        );
      }
      const nowX = padL + rIdx * slot + slot * 0.5;
      const stepStride = T <= 6 ? 1 : Math.max(1, Math.ceil(T / 6));
      const ticks = [];
      for (let i = 0; i < T; i += stepStride) {
        const tx = padL + i * slot + slot * 0.5;
        const lbl = `R${ROUNDS[i].round_id != null ? ROUNDS[i].round_id : i + 1}`;
        ticks.push(`<text x="${tx.toFixed(1)}" y="${H - 2}" text-anchor="middle" fill="${i === rIdx ? "#e2e8f0" : "#64748b"}" font-size="8" font-family="monospace">${escapeHtml(lbl)}</text>`);
      }
      if ((T - 1) % stepStride !== 0 && T > 1) {
        const tx = padL + (T - 1) * slot + slot * 0.5;
        const lbl = `R${ROUNDS[T - 1].round_id != null ? ROUNDS[T - 1].round_id : T}`;
        ticks.push(`<text x="${tx.toFixed(1)}" y="${H - 2}" text-anchor="middle" fill="${T - 1 === rIdx ? "#e2e8f0" : "#64748b"}" font-size="8" font-family="monospace">${escapeHtml(lbl)}</text>`);
      }
      return `<svg class="dyn-svg" viewBox="0 0 ${W} ${H}" width="100%" height="${H}" aria-label="Convergence and divergence rate by round">
        <line x1="${padL}" y1="${midY.toFixed(1)}" x2="${W - padR}" y2="${midY.toFixed(1)}" stroke="rgba(148,163,184,0.28)" stroke-dasharray="2 2"/>
        <text x="${padL - 4}" y="${padT + 4}" text-anchor="end" fill="#10b981" font-size="8" font-family="monospace">+${pctLabel}%</text>
        <text x="${padL - 4}" y="${(midY + 2.5).toFixed(1)}" text-anchor="end" fill="#64748b" font-size="8" font-family="monospace">0</text>
        <text x="${padL - 4}" y="${padT + plotH + 1}" text-anchor="end" fill="#f43f5e" font-size="8" font-family="monospace">-${pctLabel}%</text>
        <line x1="${nowX.toFixed(1)}" y1="${padT}" x2="${nowX.toFixed(1)}" y2="${padT + plotH}" stroke="#38bdf8" stroke-width="1" stroke-dasharray="2 2" opacity="0.75"/>
        ${bars.join("")}
        ${ticks.join("")}
      </svg>`;
    }

    function buildSpreadFunnelSvg(rIdx) {
      if (T === 0) return "";
      const W = 286;
      const H = 68;
      const padL = 28;
      const padR = 8;
      const padT = 8;
      const padB = 14;
      const plotW = W - padL - padR;
      const plotH = H - padT - padB;

      const rObj = ROUNDS[rIdx] || ROUNDS[T - 1];
      const fc = (rObj && rObj.forecast_cone_3d) || {};
      const fcSpread = Array.isArray(fc.spread) ? fc.spread : [];
      const fcLower = Array.isArray(fc.lower) ? fc.lower : [];
      const fcUpper = Array.isArray(fc.upper) ? fc.upper : [];
      const horizon = fcSpread.length;
      const totalSteps = Math.max(1, T - 1 + horizon);

      const obsD = ROUNDS.map((r) => (typeof r.spread_D === "number" && Number.isFinite(r.spread_D) ? r.spread_D : 0));
      const targetD = typeof DYN_SUMMARY.target_spread === "number" && Number.isFinite(DYN_SUMMARY.target_spread) ? DYN_SUMMARY.target_spread : 0.2;
      const maxD = Math.max(0.35, targetD * 1.4, ...obsD, ...fcUpper, ...fcSpread) * 1.12;
      const xOf = (s) => padL + (s / totalSteps) * plotW;
      const yOf = (v) => padT + plotH - (Math.max(0, v) / maxD) * plotH;

      const spoilerFree = Boolean(store.getState().spoilerFree);
      const obsPts = [];
      for (let i = 0; i <= rIdx; i++) {
        obsPts.push(`${xOf(i).toFixed(1)},${yOf(obsD[i]).toFixed(1)}`);
      }
      const futPts = [];
      if (!spoilerFree) {
        for (let i = rIdx; i < T; i++) {
          futPts.push(`${xOf(i).toFixed(1)},${yOf(obsD[i]).toFixed(1)}`);
        }
      }

      const regCol = rObj.regime_color || DYN_SUMMARY.final_regime_color || "#38bdf8";
      let conePoly = "";
      let coneLine = "";
      if (horizon > 0) {
        const upPts = [`${xOf(rIdx).toFixed(1)},${yOf(obsD[rIdx]).toFixed(1)}`];
        const loPts = [`${xOf(rIdx).toFixed(1)},${yOf(obsD[rIdx]).toFixed(1)}`];
        const midPts = [`${xOf(rIdx).toFixed(1)},${yOf(obsD[rIdx]).toFixed(1)}`];
        for (let k = 0; k < horizon; k++) {
          const sx = xOf(rIdx + k + 1).toFixed(1);
          const sv = typeof fcSpread[k] === "number" ? fcSpread[k] : obsD[rIdx];
          const uv = typeof fcUpper[k] === "number" ? fcUpper[k] : sv;
          const lv = typeof fcLower[k] === "number" ? fcLower[k] : sv;
          upPts.push(`${sx},${yOf(uv).toFixed(1)}`);
          loPts.push(`${sx},${yOf(lv).toFixed(1)}`);
          midPts.push(`${sx},${yOf(sv).toFixed(1)}`);
        }
        conePoly = `<polygon points="${upPts.concat(loPts.reverse()).join(" ")}" fill="${escapeHtml(regCol)}" fill-opacity="0.22"/>`;
        coneLine = `<polyline points="${midPts.join(" ")}" fill="none" stroke="${escapeHtml(regCol)}" stroke-width="1.4" stroke-dasharray="3 2"/>`;
      }

      const targetY = yOf(targetD);
      const nowX = xOf(rIdx);
      const nowY = yOf(obsD[rIdx]);
      const rNowLbl = `R${rObj.round_id != null ? rObj.round_id : rIdx + 1}`;
      const r1Lbl = `R${ROUNDS[0].round_id != null ? ROUNDS[0].round_id : 1}`;

      return `<svg class="dyn-svg" viewBox="0 0 ${W} ${H}" width="100%" height="${H}" aria-label="Semantic spread and projected Koopman conformal funnel">
        <line x1="${padL}" y1="${targetY.toFixed(1)}" x2="${W - padR}" y2="${targetY.toFixed(1)}" stroke="#10b981" stroke-width="1" stroke-dasharray="3 2" opacity="0.72"/>
        <text x="${W - padR - 2}" y="${(targetY - 2.5).toFixed(1)}" text-anchor="end" fill="#10b981" font-size="7.6" font-family="monospace">Target (${targetD.toFixed(2)})</text>
        <text x="${padL - 4}" y="${padT + 4}" text-anchor="end" fill="#64748b" font-size="8" font-family="monospace">${maxD.toFixed(2)}</text>
        <text x="${padL - 4}" y="${padT + plotH + 1}" text-anchor="end" fill="#64748b" font-size="8" font-family="monospace">0.0</text>
        ${conePoly}
        ${coneLine}
        ${futPts.length > 1 ? `<polyline points="${futPts.join(" ")}" fill="none" stroke="rgba(148,163,184,0.3)" stroke-width="1.2" stroke-dasharray="2 2"/>` : ""}
        <polyline points="${obsPts.join(" ")}" fill="none" stroke="#f8fafc" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"/>
        <line x1="${nowX.toFixed(1)}" y1="${padT}" x2="${nowX.toFixed(1)}" y2="${padT + plotH}" stroke="#38bdf8" stroke-width="1" stroke-dasharray="2 2" opacity="0.75"/>
        <circle cx="${nowX.toFixed(1)}" cy="${nowY.toFixed(1)}" r="3.2" fill="#38bdf8" stroke="#060a14" stroke-width="1.1"/>
        <text x="${padL}" y="${H - 2}" fill="#64748b" font-size="8" font-family="monospace">${escapeHtml(r1Lbl)}</text>
        <text x="${nowX.toFixed(1)}" y="${H - 2}" text-anchor="middle" fill="#e2e8f0" font-size="8" font-family="monospace">${escapeHtml(rNowLbl)}</text>
        ${horizon > 0 ? `<text x="${W - padR}" y="${H - 2}" text-anchor="end" fill="${escapeHtml(regCol)}" font-size="8" font-family="monospace">+${horizon}t</text>` : WARMUP_PHASE_INDEX <= 2 ? `<text x="${W - padR}" y="${H - 2}" text-anchor="end" fill="#9E978B" font-size="7.6" font-family="monospace">Calibrating (Ph ${WARMUP_PHASE_INDEX === 1 ? "I" : "II"})</text>` : ""}
      </svg>`;
    }

    function buildNavKinematicsSvg(rIdx) {
      if (T < 2) return "";
      const W = 286;
      const H = 36;
      const padL = 26;
      const padR = 8;
      const padT = 8;
      const padB = 4;
      const plotW = W - padL - padR;
      const plotH = H - padT - padB;
      const maxSp = Math.max(0.1, ...roundSpeeds);
      const xOf = (i) => padL + (i / Math.max(1, T - 1)) * plotW;
      const spPts = [];
      const angPts = [];
      for (let i = 0; i < T; i++) {
        const sy = padT + plotH - (roundSpeeds[i] / maxSp) * plotH;
        const ang = typeof ROUNDS[i].pivot_angle_deg === "number" ? Math.min(180, Math.max(0, ROUNDS[i].pivot_angle_deg)) : 0;
        const ay = padT + plotH - (ang / 180) * plotH;
        spPts.push(`${xOf(i).toFixed(1)},${sy.toFixed(1)}`);
        angPts.push(`${xOf(i).toFixed(1)},${ay.toFixed(1)}`);
      }
      const nowX = xOf(rIdx);
      return `<svg class="dyn-svg" viewBox="0 0 ${W} ${H}" width="100%" height="${H}" aria-label="Centroid speed and turning angle">
        <text x="${padL - 4}" y="${padT + 4}" text-anchor="end" fill="#64748b" font-size="7.5" font-family="monospace">180°</text>
        <text x="${padL - 4}" y="${H - 3}" text-anchor="end" fill="#64748b" font-size="7.5" font-family="monospace">0°</text>
        <polyline points="${spPts.join(" ")}" fill="none" stroke="#38bdf8" stroke-width="1.35" opacity="0.88"/>
        <polyline points="${angPts.join(" ")}" fill="none" stroke="#fbbf24" stroke-width="1.2" stroke-dasharray="2.5 2" opacity="0.88"/>
        <line x1="${nowX.toFixed(1)}" y1="${padT - 2}" x2="${nowX.toFixed(1)}" y2="${H - 2}" stroke="#38bdf8" stroke-width="1" stroke-dasharray="2 2" opacity="0.7"/>
      </svg>`;
    }

    function renderLiveDynamicsTelemetryCard(rIdx) {
      if (T === 0) return "";
      const rObj = ROUNDS[rIdx] || ROUNDS[T - 1];
      const spreadNow = typeof rObj.spread_D === "number" ? rObj.spread_D : 0;
      const initSpread = typeof DYN_SUMMARY.initial_spread === "number" && DYN_SUMMARY.initial_spread > 1e-6
        ? DYN_SUMMARY.initial_spread
        : (typeof ROUNDS[0].spread_D === "number" && ROUNDS[0].spread_D > 1e-6 ? ROUNDS[0].spread_D : spreadNow || 1);
      const deltaPct = ((spreadNow - initSpread) / initSpread) * 100;
      const deltaStr = `${deltaPct >= 0 ? "+" : ""}${deltaPct.toFixed(1)}% vs R1`;

      const rateVal = typeof rObj.rate_r === "number" && Number.isFinite(rObj.rate_r) ? rObj.rate_r : 0;
      const ratePct = rateVal * 100;
      const rateStr = `${ratePct >= 0 ? "+" : ""}${ratePct.toFixed(1)}%`;
      const rateSub = rateVal > 0.005 ? "narrowing / turn" : rateVal < -0.005 ? "widening / turn" : "flat / turn";
      const rateCol = rateVal > 0.005 ? "#10b981" : rateVal < -0.005 ? "#f43f5e" : "#f59e0b";

      const spVal = roundSpeeds[rIdx] || 0;
      const curvVal = typeof rObj.pivot_angle_deg === "number" ? Math.round(rObj.pivot_angle_deg) : 0;
      let maxPullSpk = null;
      let maxPullVal = -1;
      const rStates = rObj.speaker_states || [];
      for (let i = 0; i < rStates.length; i++) {
        const s = rStates[i];
        if (isSpoken(s) && typeof s.pull === "number" && s.pull > maxPullVal) {
          maxPullVal = s.pull;
          maxPullSpk = store.speakerById.get(s.speaker_id);
        }
      }
      const maxPullStr = maxPullSpk ? `max pull: ${maxPullSpk.short_name || maxPullSpk.name}` : "click orb to follow";

      const okawaGuard = isOkawaLockInWatch(rIdx, rObj);
      const regLbl = okawaGuard
        ? "LOCK-IN WATCH"
        : String(rObj.regime_label || DYN_SUMMARY.final_regime_label || "Active").toUpperCase();
      const regCol = okawaGuard
        ? "#FBBF24"
        : rObj.regime_color || DYN_SUMMARY.final_regime_color || "#38bdf8";
      const projLbl = okawaGuard
        ? "Low K*/N or saturated novelty (Okawa 2608.02827)"
        : rObj.projected_turns_label || DYN_SUMMARY.final_projected_label || "Tracking dynamics";
      const tCk = DYN_SUMMARY.final_t_cert_conformal;
      const tCkStr =
        WARMUP_PHASE_INDEX <= 2
          ? `Phase ${WARMUP_PHASE_INDEX === 1 ? "I" : "II"}`
          : typeof tCk === "number" && Number.isFinite(tCk) && tCk < 999
            ? `T_CK=${Math.round(tCk)}r`
            : "";
      const basinLbl = rObj.nearest_basin_label || "";
      const warmupBadge =
        WARMUP_PHASE_INDEX <= 2
          ? `<span class="warmup-pill" title="Short trace (${T} rounds): higher Koopman &amp; belief operators unlock at Phase III (T≥5)">Calibrating (Phase ${WARMUP_PHASE_INDEX === 1 ? "I" : "II"})</span>`
          : "";

      return `
        <div class="dyn-stack">
          <section class="dyn-card">
            <div class="dyn-card-hdr">
              <span class="dyn-card-title">LIVE DELIBERATION STATE</span>
              ${warmupBadge || (basinLbl ? `<span class="dyn-card-meta">${escapeHtml(basinLbl)}</span>` : "")}
            </div>
            <div class="dyn-kpis">
              <div class="dyn-kpi">
                <span class="dyn-kpi-lbl">SPREAD D(T)</span>
                <strong class="dyn-kpi-val">${spreadNow.toFixed(3)}</strong>
                <span class="dyn-kpi-sub">${escapeHtml(deltaStr)}</span>
              </div>
              <div class="dyn-kpi">
                <span class="dyn-kpi-lbl">TURN RATE R(T)</span>
                <strong class="dyn-kpi-val" style="color:${rateCol}">${escapeHtml(rateStr)}</strong>
                <span class="dyn-kpi-sub">${escapeHtml(rateSub)}</span>
              </div>
              <div class="dyn-kpi">
                <span class="dyn-kpi-lbl">SPEED / CURV</span>
                <strong class="dyn-kpi-val">${spVal.toFixed(2)} / ${curvVal}°</strong>
                <span class="dyn-kpi-sub">${escapeHtml(maxPullStr)}</span>
              </div>
            </div>
            <div class="dyn-verdict" style="border-color:${escapeHtml(regCol)}66;color:${escapeHtml(regCol)};background:${escapeHtml(regCol)}18"${okawaGuard ? ' title="Okawa 2D Convergence Guard (arXiv:2608.02827): Fast convergence with collapsed channel diversity K*/N or saturated evidence novelty"' : ""}>
              <span class="dyn-verdict-txt">${escapeHtml(regLbl)}: ${escapeHtml(projLbl)}</span>
              ${tCkStr ? `<span class="dyn-verdict-tck">${escapeHtml(tCkStr)}</span>` : ""}
            </div>
          </section>

          <section class="dyn-card">
            <div class="dyn-card-hdr">
              <span class="dyn-card-title">CONVERGENCE / DIVERGENCE RATE R(T)</span>
              <span class="dyn-card-meta"><span style="color:#10b981">+Green</span> / <span style="color:#f43f5e">-Red</span></span>
            </div>
            ${buildRateChartSvg(rIdx)}
          </section>

          <section class="dyn-card">
            <div class="dyn-card-hdr">
              <span class="dyn-card-title">SPREAD D(T) &amp; KOOPMAN FUNNEL</span>
              ${WARMUP_PHASE_INDEX <= 2 ? warmupBadge : '<span class="dyn-card-meta">90% Conformal Band</span>'}
            </div>
            ${buildSpreadFunnelSvg(rIdx)}
          </section>

          ${T >= 2 ? `
          <section class="dyn-card dyn-card-compact">
            <div class="dyn-card-hdr">
              <span class="dyn-card-title">NAVIGATION KINEMATICS</span>
              <span class="dyn-card-meta"><span style="color:#38bdf8">Speed</span> · <span style="color:#fbbf24">Angle θ</span></span>
            </div>
            ${buildNavKinematicsSvg(rIdx)}
          </section>` : ""}
        </div>
      `;
    }

    function renderRoster() {
      const st = store.getState();
      const rIdx = st.time.now;
      const focus = st.focus;

      let cardHtml = "";
      if (focus.length === 2) {
        cardHtml = renderDualContrastCard(focus[0], focus[1], rIdx) + renderSpeakerFollowCard(focus[0], rIdx);
      } else if (focus.length === 1) {
        cardHtml = renderSpeakerFollowCard(focus[0], rIdx);
      } else if (st.basinFocus !== null) {
        cardHtml = renderBasinFocusCard(st.basinFocus, rIdx);
      } else {
        cardHtml = renderLiveDynamicsTelemetryCard(rIdx);
      }
      focusCardSlot.innerHTML = cardHtml;

      const doiMap = global.KLensDoi
        ? global.KLensDoi.computeSpeakerDoi(bundle, st)
        : new Map();

      const entries = SPEAKERS.map((spk, idx) => {
        const sid = getSpeakerId(spk, idx);
        const info = doiMap.get(sid) || {
          doi: 0.5,
          relation: "active",
          expanded: true,
        };
        return { spk, sid, idx, info };
      });
      entries.sort((a, b) => b.info.doi - a.info.doi);

      const primarySpk = focus.length >= 1 ? store.speakerById.get(focus[0]) : null;
      const visibleRows = [];
      const quietRows = [];
      for (let i = 0; i < entries.length; i++) {
        if (entries[i].info.expanded || st.quietExpanded || SPEAKERS.length <= 6) {
          visibleRows.push(entries[i]);
        } else {
          quietRows.push(entries[i]);
        }
      }

      const isL0Overview = focus.length === 0 && st.basinFocus === null;
      const rowHtml = (entry, rowIndex) => {
        const { spk, sid, info } = entry;
        const isFoc = focus.indexOf(sid) !== -1;
        const isHov = st.hoveredSpeaker === sid;
        let relLabel = "";
        let relTone = "";
        if (info.relation === "focus") {
          relLabel = "Focus";
          relTone = "cyan";
        } else if (info.relation === "compare") {
          relLabel = "Pair";
          relTone = "violet";
        } else if (info.relation === "ally") {
          relLabel = "Ally";
          relTone = "emerald";
        } else if (info.relation === "antipode") {
          const ang =
            primarySpk && primarySpk.antipode_id === sid && typeof primarySpk.antipode_angle_deg === "number"
              ? ` ${Math.round(primarySpk.antipode_angle_deg)}°`
              : "";
          relLabel = `Antipode${ang}`;
          relTone = "rose";
        } else if (info.relation === "in-basin") {
          relLabel = "In Well";
          relTone = "cyan";
        } else if (info.relation === "active") {
          relLabel = "Active";
          relTone = "slate";
        }

        const spark = buildSparklineSvg(spk.sparkline_pull, spk.color || "#38bdf8", rIdx, T);
        const stNow = store.getSpeakerStateAt(rIdx, sid);
        const spokeNow = isSpoken(stNow);
        const glyphSvg = buildInlineVoiceGlyphSvg(sid, spokeNow, 19);
        let quoteSnippet = "";
        if (isL0Overview && rowIndex < 3) {
          const pullStr = stNow && typeof stNow.pull === "number" ? `pull ${stNow.pull.toFixed(2)}` : "";
          const blk = normalizedBlocks.find((b) => b.round_index === rIdx && b.speaker_id === sid && b.text);
          if (blk) {
            const clipped = blk.text.length > 96 ? blk.text.slice(0, 93).trimEnd() + "…" : blk.text;
            quoteSnippet = `<span class="rr-quote">“${escapeHtml(clipped)}”${pullStr ? ` <em>(${escapeHtml(pullStr)})</em>` : ""}</span>`;
          }
        }
        return `
          <button type="button" class="roster-row${isFoc ? " is-focused" : ""}${isHov ? " is-hovered" : ""}${quoteSnippet ? " has-quote" : ""}" data-speaker-id="${escapeHtml(sid)}">
            <span class="rr-top">
              ${glyphSvg}
              <span class="rr-name">${escapeHtml(spk.short_name || spk.name)}</span>
              ${relLabel ? `<span class="rr-rel tone-${relTone}">${escapeHtml(relLabel)}</span>` : ""}
              ${spark}
            </span>
            ${quoteSnippet}
          </button>
        `;
      };

      const parts = visibleRows.map((entry, idx) => rowHtml(entry, idx));
      if (SPEAKERS.length > 6 && (quietRows.length > 0 || st.quietExpanded)) {
        const hiddenCount = quietRows.length;
        parts.push(`
          <button type="button" class="roster-quiet-toggle" data-action="toggle-quiet">
            ${st.quietExpanded ? "▲ Collapse quiet speakers" : `··· ${hiddenCount} quiet speaker${hiddenCount === 1 ? "" : "s"} ···`}
          </button>
        `);
      }

      rosterListEl.innerHTML = parts.join("");
    }

    function updateHoverHighlightOnly() {
      const hov = store.getState().hoveredSpeaker;
      rosterListEl.querySelectorAll(".roster-row").forEach((el) => {
        const sid = Number(el.dataset.speakerId);
        const match = (Number.isNaN(sid) ? el.dataset.speakerId : sid) === hov;
        el.classList.toggle("is-hovered", match);
      });
    }

    const expandedBlockIds = new Set();

    function estimateBlockHeight(blk) {
      const shownLen = expandedBlockIds.has(blk.id) ? blk.text.length : Math.min(260, blk.text.length);
      const lines = Math.max(1, Math.ceil(shownLen / 38));
      const warnExtra = blk.attribution && blk.attribution.confidence < 0.75 ? 18 : 0;
      const moreExtra = blk.text.length > 260 ? 18 : 0;
      return Math.min(360, 42 + lines * 18 + warnExtra + moreExtra);
    }

    function rebuildVirtualItems() {
      const st = store.getState();
      const range = st.time.range;
      const tNow = st.time.now;
      const focusSet = new Set(st.focus);

      const spoilerFree = Boolean(st.spoilerFree);
      const scoped = [];
      let veiledFutureCount = 0;
      for (let i = 0; i < normalizedBlocks.length; i++) {
        const b = normalizedBlocks[i];
        if (range && (b.round_index < range[0] || b.round_index > range[1])) continue;
        if (spoilerFree && b.round_index > tNow) {
          veiledFutureCount++;
          continue;
        }
        scoped.push(b);
      }

      ctxCountBadge.textContent = spoilerFree
        ? `${scoped.length}${veiledFutureCount > 0 ? ` · ${veiledFutureCount} veiled` : " shown"}`
        : `${scoped.length} block${scoped.length === 1 ? "" : "s"}`;

      const items = [];
      if (st.contextMode === "full") {
        for (let i = 0; i < scoped.length; i++) {
          items.push({ type: "block", block: scoped[i], height: estimateBlockHeight(scoped[i]) });
        }
      } else {
        let pending = [];
        const flushPending = () => {
          if (pending.length === 0) return;
          if (pending.length === 1) {
            items.push({ type: "block", block: pending[0], height: estimateBlockHeight(pending[0]) });
          } else {
            const key = `${pending[0].id}:${pending[pending.length - 1].id}`;
            if (expandedFoldKeys.has(key)) {
              for (let k = 0; k < pending.length; k++) {
                items.push({ type: "block", block: pending[k], height: estimateBlockHeight(pending[k]) });
              }
            } else {
              items.push({
                type: "collapsed",
                key,
                count: pending.length,
                startRoundId: pending[0].round_id,
                endRoundId: pending[pending.length - 1].round_id,
                round_index: pending[0].round_index,
                height: 34,
              });
            }
          }
          pending = [];
        };

        for (let i = 0; i < scoped.length; i++) {
          const b = scoped[i];
          const rObj = ROUNDS[b.round_index];
          const nearNow = Math.abs(b.round_index - tNow) <= 2;
          const isPivot = Boolean(rObj && rObj.is_pivot);
          const isFoc = focusSet.has(b.speaker_id);
          const isImportant = nearNow || isPivot || isFoc || b.kind === "shock";
          if (isImportant) {
            flushPending();
            items.push({ type: "block", block: b, height: estimateBlockHeight(b) });
          } else {
            pending.push(b);
          }
        }
        flushPending();
      }

      if (spoilerFree && veiledFutureCount > 0) {
        const rNowId =
          ROUNDS[tNow] && ROUNDS[tNow].round_id != null ? ROUNDS[tNow].round_id : tNow + 1;
        items.push({
          type: "curtain",
          count: veiledFutureCount,
          roundId: rNowId,
          round_index: tNow + 1,
          height: 38,
        });
      }

      virtualItems = items;
      prefixTops = new Array(items.length + 1);
      prefixTops[0] = 0;
      for (let i = 0; i < items.length; i++) {
        prefixTops[i + 1] = prefixTops[i] + items[i].height;
      }
      totalHeight = prefixTops[items.length];
    }

    function findItemIndexAtY(y) {
      const n = virtualItems.length;
      if (n === 0) return 0;
      let lo = 0;
      let hi = n - 1;
      while (lo <= hi) {
        const mid = (lo + hi) >> 1;
        if (prefixTops[mid + 1] <= y) lo = mid + 1;
        else if (prefixTops[mid] > y) hi = mid - 1;
        else return mid;
      }
      return Math.max(0, Math.min(n - 1, lo));
    }

    function renderVisibleContextSlice() {
      if (contextPane.hidden) return;
      const n = virtualItems.length;
      if (n === 0) {
        ctxSpacerTop.style.height = "0px";
        ctxSpacerBottom.style.height = "0px";
        ctxItemsHost.innerHTML = `<div class="ctx-empty">No context blocks in this window.</div>`;
        return;
      }

      const st = store.getState();
      const tNow = st.time.now;
      const focusSet = new Set(st.focus);
      const hasFocus = focusSet.size > 0;

      const scrollTop = ctxViewport.scrollTop;
      const viewH = Math.max(240, ctxViewport.clientHeight || 420);
      const firstVis = findItemIndexAtY(scrollTop);
      const lastVis = findItemIndexAtY(scrollTop + viewH);

      const start = Math.max(0, firstVis - 6);
      const end = Math.min(n - 1, Math.min(start + 46, lastVis + 8));

      const topH = prefixTops[start];
      const botH = Math.max(0, totalHeight - prefixTops[end + 1]);
      ctxSpacerTop.style.height = `${topH}px`;
      ctxSpacerBottom.style.height = `${botH}px`;

      const html = [];
      for (let i = start; i <= end; i++) {
        const item = virtualItems[i];
        if (item.type === "collapsed") {
          html.push(`
            <button type="button" class="ctx-fold-pill" data-fold-key="${escapeHtml(item.key)}">
              ··· ${item.count} turns collapsed (R${item.startRoundId}–R${item.endRoundId}) ···
            </button>
          `);
          continue;
        }
        if (item.type === "curtain") {
          html.push(`
            <div class="ctx-spoiler-curtain" role="status">
              Causal Curtain active · ${item.count} future turn${item.count === 1 ? "" : "s"} after R${item.roundId} veiled
            </div>
          `);
          continue;
        }
        const b = item.block;
        const isCurrent = b.round_index === tNow;
        const isFoc = focusSet.has(b.speaker_id);
        const dimmed = hasFocus && !isFoc;
        const lowConf = b.attribution && typeof b.attribution.confidence === "number" && b.attribution.confidence < 0.75;
        const kindTag = b.kind && b.kind !== "utterance"
          ? `<span class="ctx-kind-chip">${escapeHtml(b.kind)}</span>`
          : "";
        const warnTag = lowConf
          ? `<span class="ctx-warn-chip" title="Attribution confidence below 75%">⚠ ${Math.round(b.attribution.confidence * 100)}%</span>`
          : "";
        const spkGlyph =
          b.speaker_id !== null && b.speaker_id !== undefined && store.speakerById.has(b.speaker_id)
            ? buildInlineVoiceGlyphSvg(b.speaker_id, true, 18)
            : "";

        const isLong = b.text.length > 260;
        const isExpanded = expandedBlockIds.has(b.id);
        const bodyText = isLong && !isExpanded ? b.text.slice(0, 256).trimEnd() + "…" : b.text;
        const expandBtn = isLong
          ? `<button type="button" class="ctx-more-btn" data-toggle-block="${escapeHtml(b.id)}">${isExpanded ? "Show less" : "Show full"}</button>`
          : "";

        html.push(`
          <article class="ctx-block${isCurrent ? " is-current" : ""}${isFoc ? " is-focused" : ""}${dimmed ? " is-dimmed" : ""}" data-round-index="${b.round_index}" style="border-left-color:${escapeHtml(isFoc ? b.speaker_color : isCurrent ? "#38bdf8" : "rgba(148,163,184,0.22)")}">
            <div class="ctx-block-hdr">
              <span class="ctx-round-tag">R${b.round_id}</span>
              ${spkGlyph}
              <span class="ctx-spk-name" style="color:${escapeHtml(b.speaker_color)}">${escapeHtml(b.speaker_name)}</span>
              ${kindTag}
              ${warnTag}
            </div>
            <div class="ctx-block-text">${escapeHtml(bodyText)}</div>
            ${expandBtn}
          </article>
        `);
      }

      ctxItemsHost.innerHTML = html.join("");
    }

    function autoScrollContextToRound(roundIdx) {
      if (contextPane.hidden) return;
      if (performance.now() < userScrollUntil) return;
      if (lastAutoScrolledRound === roundIdx) return;
      lastAutoScrolledRound = roundIdx;

      let targetIdx = -1;
      for (let i = 0; i < virtualItems.length; i++) {
        const it = virtualItems[i];
        const r = it.type === "block" ? it.block.round_index : it.round_index;
        if (r >= roundIdx) {
          targetIdx = i;
          break;
        }
      }
      if (targetIdx < 0) return;

      const viewH = Math.max(200, ctxViewport.clientHeight || 360);
      const targetTop = Math.max(0, prefixTops[targetIdx] - viewH * 0.34);
      ignoringScrollEvent = true;
      ctxViewport.scrollTop = targetTop;
      global.requestAnimationFrame(() => {
        ignoringScrollEvent = false;
        renderVisibleContextSlice();
      });
    }

    tabBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const tab = btn.dataset.tab;
        const isMobile = global.matchMedia && global.matchMedia("(max-width: 960px)").matches;
        if (isMobile) {
          store.setMobileTab(tab);
        } else if (tab === "roster" || tab === "context") {
          store.setRailTab(tab);
        }
      });
    });

    ctxModeBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        store.setContextMode(btn.dataset.ctxMode);
      });
    });

    focusCardSlot.addEventListener("click", (e) => {
      const bar = e.target.closest("[data-seek-round]");
      if (bar) {
        const targetRound = Number(bar.dataset.seekRound);
        if (Number.isFinite(targetRound)) store.setRound(targetRound, true);
        return;
      }
      const btn = e.target.closest("button");
      if (!btn) return;
      if (btn.dataset.action === "clear-focus") {
        store.clearFocus();
      } else if (btn.dataset.action === "prev-spoken") {
        store.stepSpoken(-1);
      } else if (btn.dataset.action === "next-spoken") {
        store.stepSpoken(1);
      } else if (btn.dataset.pickSpeaker !== undefined) {
        const sid = Number(btn.dataset.pickSpeaker);
        store.commitSpeakerFocus(Number.isNaN(sid) ? btn.dataset.pickSpeaker : sid, e.shiftKey);
      }
    });

    rosterListEl.addEventListener("click", (e) => {
      const toggle = e.target.closest('[data-action="toggle-quiet"]');
      if (toggle) {
        store.setOption("quietExpanded", !store.getState().quietExpanded);
        return;
      }
      const row = e.target.closest(".roster-row");
      if (!row) return;
      const sid = Number(row.dataset.speakerId);
      store.commitSpeakerFocus(Number.isNaN(sid) ? row.dataset.speakerId : sid, e.shiftKey);
    });

    rosterListEl.addEventListener("pointerover", (e) => {
      const row = e.target.closest(".roster-row");
      if (!row) return;
      const sid = Number(row.dataset.speakerId);
      store.setHoverSpeaker(Number.isNaN(sid) ? row.dataset.speakerId : sid);
    });

    rosterListEl.addEventListener("pointerleave", () => {
      store.setHoverSpeaker(null);
    });

    ctxItemsHost.addEventListener("click", (e) => {
      const fold = e.target.closest(".ctx-fold-pill");
      if (fold) {
        expandedFoldKeys.add(fold.dataset.foldKey);
        rebuildVirtualItems();
        renderVisibleContextSlice();
        return;
      }
      const moreBtn = e.target.closest("[data-toggle-block]");
      if (moreBtn) {
        const bid = moreBtn.dataset.toggleBlock;
        if (expandedBlockIds.has(bid)) expandedBlockIds.delete(bid);
        else expandedBlockIds.add(bid);
        rebuildVirtualItems();
        renderVisibleContextSlice();
        return;
      }
      const blk = e.target.closest(".ctx-block");
      if (blk) {
        const rIdx = Number(blk.dataset.roundIndex);
        if (!Number.isNaN(rIdx)) {
          userScrollUntil = performance.now() + 900;
          store.setRound(rIdx, true);
        }
      }
    });

    ctxViewport.addEventListener(
      "scroll",
      () => {
        if (!ignoringScrollEvent) {
          userScrollUntil = performance.now() + 1400;
        }
        renderVisibleContextSlice();
      },
      { passive: true }
    );

    let lastRenderedRound = -1;
    function fullRender(meta) {
      const st = store.getState();
      if (meta && meta.hoverOnly) {
        updateHoverHighlightOnly();
        return;
      }
      if (meta && meta.playingTick && st.time.now === lastRenderedRound) {
        return;
      }
      lastRenderedRound = st.time.now;
      syncTabs();
      renderRoster();
      if (!contextPane.hidden) {
        rebuildVirtualItems();
        renderVisibleContextSlice();
        if (meta && (meta.roundChanged || meta.tabChanged || meta.contextModeChanged || meta.optionChanged === "spoilerFree")) {
          if (meta.optionChanged === "spoilerFree") lastAutoScrolledRound = -1;
          autoScrollContextToRound(st.time.now);
        }
      }
    }

    store.subscribe((_st, meta) => fullRender(meta));
    global.addEventListener("resize", () => {
      syncTabs();
      if (!contextPane.hidden) {
        rebuildVirtualItems();
        renderVisibleContextSlice();
      }
    });

    fullRender({ tabChanged: true });

    return {
      render: () => fullRender({ tabChanged: true }),
    };
  }

  global.KLensMarginalia = {
    mount,
  };
})(window);
