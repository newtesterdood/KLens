(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.footprints = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
  const Glyphs =
    root.KLensGlyphs || (typeof require === "function" ? require("../core/glyphs.js") : null);
  const PanelEngine =
    root.KLensPanelEngine ||
    (typeof require === "function" ? require("../core/panel_engine.js") : null);
  const Panels = root.KLensPanels || (PanelEngine && PanelEngine.Panels) || null;
  const T = Svg.THEME;
  const U = Svg.util;

  function shortRoleLabel(role, isProcedural, isOrthogonal) {
    if (isProcedural) return "CHAIR";
    if (isOrthogonal) return "ORTHOGONAL";
    const raw = String(role || "Active").trim();
    const low = raw.toLowerCase();
    if (low.includes("contra")) return "CONTRARIAN";
    if (low.includes("ortho")) return "ORTHOGONAL";
    if (low.includes("refram")) return "REFRAMER";
    if (low.includes("wedge")) return "WEDGE";
    if (low.includes("procedur")) return "CHAIR";
    if (low.includes("outlier")) return "OUTLIER";
    if (low.includes("shadow")) return "SHADOW";
    if (low.includes("bridge")) return "BRIDGE";
    if (low.includes("anchor")) return "ANCHOR";
    if (low.includes("orbit")) return "ORBITER";
    if (low.includes("consens") || low.includes("align")) return "CONSENSUS";
    return U.trunc(raw, 10).toUpperCase();
  }

  function mineralBasinColor(idx) {
    const pal =
      Array.isArray(T.mineralPalette) && T.mineralPalette.length ? T.mineralPalette : T.palette;
    return pal[Math.abs(idx || 0) % pal.length];
  }

  function signedFmt(val, digits) {
    const d = digits == null ? 2 : digits;
    const n = Number(val);
    if (!Number.isFinite(n)) return null;
    const eps = 0.5 * Math.pow(10, -d);
    const clean = Math.abs(n) < eps ? 0 : n;
    return (clean >= 0 ? "+" : "−") + Math.abs(clean).toFixed(d);
  }

  function fmtFixed(val, digits) {
    const d = digits == null ? 2 : digits;
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const eps = 0.5 * Math.pow(10, -d);
    const clean = Math.abs(n) < eps ? 0 : n;
    return clean.toFixed(d);
  }

  function primaryTerm(basin, maxChars) {
    const limit = maxChars || 11;
    let raw = "";
    if (basin && Array.isArray(basin.terms) && basin.terms.length) {
      raw = String(basin.terms[0] || "").trim();
    }
    if (!raw && basin && basin.label) {
      raw = String(basin.label).split(/[·/|,;]/)[0].trim();
    }
    if (!raw) return "";
    const titled = raw.charAt(0).toUpperCase() + raw.slice(1);
    return U.trunc(titled, limit);
  }

  function normWeights(arr, k) {
    const out = new Array(k).fill(0);
    if (!Array.isArray(arr) || !arr.length) return out;
    let maxV = 0;
    for (let i = 0; i < k; i++) {
      const v = Math.max(0, U.safeNum(arr[i], 0));
      out[i] = v;
      if (v > maxV) maxV = v;
    }
    if (maxV > 1.01) {
      for (let i = 0; i < k; i++) out[i] /= maxV;
    }
    return out;
  }

  function computeHerfindahl(weights) {
    let sum = 0;
    let sq = 0;
    for (let i = 0; i < weights.length; i++) {
      sum += Math.max(0, U.safeNum(weights[i], 0));
    }
    if (sum <= 1e-12) return 0;
    for (let i = 0; i < weights.length; i++) {
      const p = Math.max(0, U.safeNum(weights[i], 0)) / sum;
      sq += p * p;
    }
    return U.clamp(sq, 0, 1);
  }

  function computeEntropy(weights) {
    const k = weights.length;
    if (k <= 1) return 0;
    let sum = 0;
    for (let i = 0; i < k; i++) sum += Math.max(0, U.safeNum(weights[i], 0));
    if (sum <= 1e-12) return 0;
    let h = 0;
    for (let i = 0; i < k; i++) {
      const p = Math.max(0, U.safeNum(weights[i], 0)) / sum;
      if (p > 1e-12) h -= p * Math.log(p);
    }
    return U.clamp(h / Math.log(k), 0, 1);
  }

  function computeDriftTV(cur, r1) {
    let d = 0;
    for (let i = 0; i < cur.length; i++) {
      d += Math.abs(U.safeNum(cur[i], 0) - U.safeNum(r1[i], 0));
    }
    return d * 0.5;
  }

  function fitSpeakerLabel(fullName, shortName, availW, fontSize) {
    const full = String(fullName || "").trim();
    const short = String(shortName || "").trim();
    if (full && U.approxTextWidth(full, fontSize, false) <= availW) return full;
    if (short && U.approxTextWidth(short, fontSize, false) <= availW) return short;
    const base = short || full || "Speaker";
    const maxChars = Math.max(5, Math.floor(availW / (fontSize * 0.59)));
    return U.trunc(base, maxChars);
  }

  function addEmptyNotice(layer, ctx, x, y, w, h, message) {
    Svg.appendChild(
      layer,
      ctx.el("g", {}, [
        ctx.el("rect", {
          x: U.r2(x),
          y: U.r2(y),
          width: U.r2(w),
          height: U.r2(h),
          fill: T.strataWarm,
          "fill-opacity": 0.55,
          stroke: T.rule,
          "stroke-dasharray": "4 3",
          "stroke-width": 0.75,
        }),
        ctx.text(U.trunc(message || "Insufficient basin affinity data", 76), {
          x: U.r2(x + w / 2),
          y: U.r2(y + h / 2),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": 11,
          fill: T.inkMuted,
        }),
      ])
    );
  }

  function buildFootprintsContext(bundle, state, isDossier) {
    const st = state || {};
    const meta = (bundle && bundle.meta) || {};
    const fp = (bundle && bundle.lenses && bundle.lenses.footprints) || {};
    const basins =
      Array.isArray(fp.basins) && fp.basins.length
        ? fp.basins
        : Array.isArray(bundle && bundle.basins)
          ? bundle.basins
          : [];
    const fpSpeakers = Array.isArray(fp.speakers) ? fp.speakers : [];
    const metaSpeakers = Array.isArray(bundle && bundle.speakers) ? bundle.speakers : [];
    const profileMap =
      Glyphs && typeof Glyphs.buildSpeakerProfileMap === "function"
        ? Glyphs.buildSpeakerProfileMap(bundle)
        : new Map();

    const apiMap = new Map();
    metaSpeakers.forEach((s, i) => {
      apiMap.set(Number(s.id), {
        api_score: U.safeNum(s.api_score, 0),
        role: s.triad_role || s.base_triad_role || "",
        idx: i,
      });
    });

    const overlapRank = new Map();
    if (Array.isArray(fp.overlap_order)) {
      fp.overlap_order.forEach((id, i) => {
        const num = Number(id);
        if (Number.isFinite(num) && !overlapRank.has(num)) overlapRank.set(num, i);
      });
    }
    const hasOverlapOrder = overlapRank.size > 0;

    const focusSet = U.normalizeFocus(st.focus);
    const basinFocus = st.basinFocus != null ? st.basinFocus : null;
    const time = U.resolveTime(bundle, st);
    const rounds = Array.isArray(bundle && bundle.rounds) ? bundle.rounds : [];
    const curRound = rounds[time.nowIdx] || {};
    const rawRoundId = curRound.round_id;
    const curLabel = rawRoundId != null ? "R" + rawRoundId : "R" + (time.nowIdx + 1);
    const isFinalRound = time.nRounds <= 1 || time.nowIdx >= time.nRounds - 1;

    const spokenNowMap = new Map();
    if (Array.isArray(curRound.speaker_states)) {
      curRound.speaker_states.forEach((ss) => {
        if (ss && ss.speaker_id != null) spokenNowMap.set(Number(ss.speaker_id), Boolean(ss.spoken));
      });
    }

    const enriched = fpSpeakers.map((sp, idx) => {
      const sid = Number(sp.speaker_id);
      const m = apiMap.get(sid) || {};
      const prof = profileMap.get(sid) || {};
      const byRound = Array.isArray(sp.by_round_weights) ? sp.by_round_weights : [];
      const curW =
        byRound.length && byRound[time.nowIdx]
          ? byRound[time.nowIdx]
          : sp.final_weights || sp.r1_weights || [];
      const r1W = sp.r1_weights || (byRound.length ? byRound[0] : curW);
      const isProcedural = Boolean(prof.isProcedural);
      const isOrthogonal = Boolean(sp.is_orthogonal || prof.isOrthogonal);
      const glyphRole = isProcedural
        ? "Procedural"
        : isOrthogonal
          ? "Orthogonal"
          : prof.role || sp.role || m.role || "Consensus";
      const roleLow = String(glyphRole).toLowerCase();
      const mineralCol = isProcedural
        ? T.stone
        : isOrthogonal
          ? T.aubergine
          : roleLow.includes("contra")
            ? T.terracotta
            : prof.mineralColor || mineralBasinColor(idx);

      return {
        sid,
        fullName: String(sp.name || sp.speaker || sp.short_name || "Speaker").trim(),
        shortName: U.speakerName(sp, 20),
        color: mineralCol,
        role: sp.role || prof.extendedRole || m.role || "Active",
        glyphRole,
        isOrthogonal,
        isProcedural,
        anchoringNorm: prof.anchoringNorm != null ? prof.anchoringNorm : 0.45,
        uptakeNorm: prof.uptakeNorm != null ? prof.uptakeNorm : 0.35,
        lowConfidence: Boolean(prof.lowConfidence),
        activeNow: spokenNowMap.has(sid) ? spokenNowMap.get(sid) : true,
        turns: U.safeNum(sp.turns_spoken, 0),
        apiScore: U.safeNum(m.api_score, 0),
        focused: focusSet.has(sid),
        overlapPos: overlapRank.has(sid) ? overlapRank.get(sid) : 1e6 + idx,
        rawSharpness: Number.isFinite(Number(sp.sharpness)) ? Number(sp.sharpness) : null,
        rawEntropy: Number.isFinite(Number(sp.entropy)) ? Number(sp.entropy) : null,
        rawDrift: Number.isFinite(Number(sp.drift_l1)) ? Number(sp.drift_l1) : null,
        dominantBasinId: Number.isFinite(Number(sp.dominant_basin_id))
          ? Number(sp.dominant_basin_id)
          : null,
        r1W,
        curW,
      };
    });

    const maxCards = 12;
    let selected = enriched.slice();
    if (selected.length > maxCards) {
      selected.sort((a, b) => {
        if (a.focused !== b.focused) return a.focused ? -1 : 1;
        if (a.isOrthogonal !== b.isOrthogonal) return a.isOrthogonal ? -1 : 1;
        if (b.turns !== a.turns) return b.turns - a.turns;
        if (b.apiScore !== a.apiScore) return b.apiScore - a.apiScore;
        return a.overlapPos - b.overlapPos;
      });
      selected = selected.slice(0, maxCards);
    }

    const useOverlapOrdering = hasOverlapOrder && (isDossier || focusSet.size === 0);
    selected.sort((a, b) => {
      if (a.focused !== b.focused) return a.focused ? -1 : 1;
      if (useOverlapOrdering) return a.overlapPos - b.overlapPos;
      if (b.apiScore !== a.apiScore) return b.apiScore - a.apiScore;
      return b.turns - a.turns;
    });

    const isPaper = T.name === "paper";
    const basinMeta = basins.map((b, bi) => {
      const col = mineralBasinColor(bi);
      const textCol = isPaper ? U.blendHex(col, T.inkStrong, 0.14) : col;
      const zStr = signedFmt(b.pc3_elevation, 2);
      const fidNum = Number(b.in_plane_fidelity);
      const fidPct = Number.isFinite(fidNum) ? Math.round(U.clamp(fidNum, 0, 1) * 100) : null;
      return {
        id: b.id != null ? b.id : bi,
        idx: bi,
        code: "B" + (bi + 1),
        label: String(b.label || "Basin " + (bi + 1)),
        term: primaryTerm(b, isDossier ? 11 : 9),
        strokeCol: col,
        textCol,
        zStr,
        fidPct,
      };
    });

    return {
      meta,
      st,
      basins,
      basinMeta,
      enriched,
      shown: selected,
      quietCount: Math.max(0, enriched.length - selected.length),
      focusSet,
      basinFocus,
      curLabel,
      isFinalRound,
      useOverlapOrdering,
    };
  }

  function drawBasinLegendRail(parent, ctx, x, y, w, h, fc, isDossier) {
    const g = ctx.el("g", { className: "k-basin-rail" });
    Svg.appendChild(
      g,
      ctx.el("rect", {
        x: U.r2(x),
        y: U.r2(y),
        width: U.r2(w),
        height: U.r2(h),
        fill: T.strata,
        stroke: T.rule,
        "stroke-width": 0.75,
      })
    );

    const keyW = Math.min(310, Math.max(210, Math.round(w * 0.285)));
    const keyDivX = x + w - keyW;
    const basinAreaX = x + 6;
    const basinAreaW = Math.max(180, keyDivX - 6 - basinAreaX);
    const k = Math.max(1, fc.basinMeta.length);
    const cellW = basinAreaW / k;

    fc.basinMeta.forEach((bm, bi) => {
      const px = basinAreaX + bi * cellW;
      const isBFoc = fc.basinFocus != null && fc.basinFocus === bm.id;
      const clickAttrs =
        typeof fc.st.onFocusBasin === "function"
          ? { className: "k-hit", onClick: () => fc.st.onFocusBasin(bm.id) }
          : {};

      if (bi > 0) {
        Svg.appendChild(
          g,
          ctx.el("line", {
            x1: U.r2(px),
            y1: U.r2(y + 6),
            x2: U.r2(px),
            y2: U.r2(y + h - 6),
            stroke: T.ruleSoft,
            "stroke-width": 0.75,
          })
        );
      }

      const metaBits = [];
      if (bm.zStr != null) metaBits.push("z=" + bm.zStr);
      if (bm.fidPct != null) metaBits.push("η=" + bm.fidPct + "%");
      const metaLine = metaBits.join(" · ");

      const lblFs = isDossier ? 9.4 : 8.7;
      const subFs = isDossier ? 8.2 : 7.6;
      const availTextW = Math.max(36, cellW - 22);
      const codeW = Math.ceil(U.approxTextWidth(bm.code, lblFs, true)) + 5;
      const maxLblChars = Math.max(6, Math.floor((availTextW - codeW) / (lblFs * 0.58)));
      const labelShown = U.trunc(bm.label, maxLblChars);
      const line1Y = metaLine ? y + (isDossier ? 14 : 12.5) : y + h * 0.5;
      const line2Y = y + (isDossier ? 29.5 : 26);

      const cellG = ctx.el("g", clickAttrs);
      if (isBFoc) {
        Svg.appendChild(
          cellG,
          ctx.el("rect", {
            x: U.r2(px + 2),
            y: U.r2(y + 2),
            width: U.r2(cellW - 4),
            height: U.r2(h - 4),
            fill: bm.strokeCol,
            "fill-opacity": 0.09,
          })
        );
        Svg.appendChild(
          cellG,
          ctx.el("line", {
            x1: U.r2(px + 2),
            y1: U.r2(y + 1),
            x2: U.r2(px + cellW - 2),
            y2: U.r2(y + 1),
            stroke: bm.strokeCol,
            "stroke-width": 1.8,
          })
        );
      }

      Svg.appendChild(
        cellG,
        ctx.el("circle", {
          cx: U.r2(px + 10),
          cy: U.r2(line1Y),
          r: 3.3,
          fill: bm.strokeCol,
        })
      );
      Svg.appendChild(
        cellG,
        ctx.text(bm.code, {
          x: U.r2(px + 18),
          y: U.r2(line1Y),
          dy: "0.35em",
          className: "k-mono",
          "font-size": lblFs,
          "font-weight": "700",
          fill: bm.textCol,
        })
      );
      Svg.appendChild(
        cellG,
        ctx.text(labelShown, {
          x: U.r2(px + 18 + codeW),
          y: U.r2(line1Y),
          dy: "0.35em",
          className: "k-sans",
          "font-size": lblFs,
          "font-weight": isBFoc ? "700" : "600",
          fill: isBFoc ? bm.textCol : T.inkStrong,
        })
      );
      if (metaLine) {
        Svg.appendChild(
          cellG,
          ctx.text(metaLine, {
            x: U.r2(px + 18),
            y: U.r2(line2Y),
            dy: "0.35em",
            className: "k-mono",
            "font-size": subFs,
            fill: T.inkMuted,
          })
        );
      }
      Svg.appendChild(g, cellG);
    });

    Svg.appendChild(
      g,
      ctx.el("line", {
        x1: U.r2(keyDivX),
        y1: U.r2(y + 5),
        x2: U.r2(keyDivX),
        y2: U.r2(y + h - 5),
        stroke: T.rule,
        "stroke-width": 0.75,
      })
    );

    const kx = keyDivX + 12;
    const row1Y = y + (isDossier ? 14 : 12.5);
    const row2Y = y + (isDossier ? 29.5 : 26);
    const keyFs = isDossier ? 8.1 : 7.5;

    Svg.appendChild(
      g,
      ctx.el("g", {}, [
        ctx.el("line", {
          x1: U.r2(kx),
          y1: U.r2(row1Y),
          x2: U.r2(kx + 14),
          y2: U.r2(row1Y),
          stroke: T.stone,
          "stroke-width": 1.35,
          "stroke-dasharray": "3 2",
        }),
        ctx.text("R1 base", {
          x: U.r2(kx + 18),
          y: U.r2(row1Y),
          dy: "0.35em",
          className: "k-mono",
          "font-size": keyFs,
          fill: T.inkMuted,
        }),
        ctx.el("rect", {
          x: U.r2(kx + 72),
          y: U.r2(row1Y - 4),
          width: 11,
          height: 8,
          fill: T.indigo,
          "fill-opacity": 0.24,
          stroke: T.indigo,
          "stroke-width": 1.3,
        }),
        ctx.text(fc.curLabel + " now", {
          x: U.r2(kx + 87),
          y: U.r2(row1Y),
          dy: "0.35em",
          className: "k-mono",
          "font-size": keyFs,
          fill: T.ink,
        }),
        ctx.el("circle", {
          cx: U.r2(kx + 146),
          cy: U.r2(row1Y),
          r: 4.0,
          fill: "none",
          stroke: T.aubergine,
          "stroke-width": 1.6,
        }),
        ctx.text("Ortho ring", {
          x: U.r2(kx + 154),
          y: U.r2(row1Y),
          dy: "0.35em",
          className: "k-mono",
          "font-size": keyFs,
          "font-weight": "600",
          fill: T.aubergine,
        }),
      ])
    );

    const glyphRoles = [
      { role: "Orthogonal", label: "Ortho", col: T.aubergine, isProc: false },
      { role: "Procedural", label: "Chair", col: T.stone, isProc: true },
      { role: "Contrarian", label: "Contr", col: T.terracotta, isProc: false },
      { role: "Consensus", label: "Cons", col: T.viridian, isProc: false },
    ];
    let gx = kx + 4;
    const stepG = Math.max(54, Math.floor((keyW - 18) / glyphRoles.length));
    glyphRoles.forEach((gr) => {
      if (Glyphs && typeof Glyphs.drawVoiceGlyph === "function") {
        Glyphs.drawVoiceGlyph(g, {
          cx: gx,
          cy: row2Y,
          role: gr.role,
          isProcedural: gr.isProc,
          active: true,
          baseRadius: 3.1,
          color: gr.col,
          showArc: false,
          showAura: false,
        });
      }
      Svg.appendChild(
        g,
        ctx.text(gr.label, {
          x: U.r2(gx + 8),
          y: U.r2(row2Y),
          dy: "0.35em",
          className: "k-sans",
          "font-size": keyFs,
          "font-weight": "600",
          fill: T.inkMuted,
        })
      );
      gx += stepG;
    });

    Svg.appendChild(parent, g);
  }

  function renderFootprintsGridPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const isPaper = T.name === "paper";
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isDossier = cfg.isDossier != null ? Boolean(cfg.isDossier) : h >= 580;
    const includeLegend = cfg.includeLegend !== false;
    const fc = cfg.fc || buildFootprintsContext(bundle, state, isDossier);

    if (!fc.shown.length || fc.basins.length < 2) {
      panel.mountFrame("fp-empty:" + U.r2(w) + "x" + U.r2(h), (frame) => {
        addEmptyNotice(
          frame,
          ctx,
          12,
          12,
          w - 24,
          h - 24,
          "Insufficient basin affinity data to render concept footprints"
        );
      });
      return;
    }

    const legendH = includeLegend ? (isDossier ? 44 : 38) : 0;
    const gridTop = includeLegend ? legendH + 10 : 0;
    const gridH = Math.max(120, h - gridTop);
    const gridW = w;
    const n = fc.shown.length;
    const k = fc.basins.length;
    const cols = n <= 3 ? n : n <= 4 ? 2 : n <= 9 ? 3 : 4;
    const rows = Math.ceil(n / cols);
    const gapX = 12;
    const gapY = isDossier ? 12 : 9;
    const cardW = (gridW - gapX * (cols - 1)) / cols;
    const cardH = (gridH - gapY * (rows - 1)) / rows;

    panel.mountFrame("fp-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + includeLegend + ":" + T.name, (frame) => {
      if (includeLegend) {
        drawBasinLegendRail(frame, ctx, 0, 0, w, legendH, fc, isDossier);
      }
    });

    const angles = [];
    for (let i = 0; i < k; i++) {
      angles.push(-Math.PI / 2 + (i * Math.PI * 2) / k);
    }

    const cardHeaderH = isDossier ? 40 : 34;
    const cardFooterH = isDossier ? 21 : 18;
    const radarPadX = 8;
    const lblFs1 = isDossier ? (cols <= 3 ? 9.3 : 8.7) : cols <= 3 ? 8.4 : 7.9;
    const lblFs2 = isDossier ? (cols <= 3 ? 8.2 : 7.7) : cols <= 3 ? 7.4 : 7.0;
    const gapV = isDossier ? 5 : 4;
    const gapH = isDossier ? 6 : 5;
    const hasAnyZ = fc.basinMeta.some((bm) => bm.zStr != null);
    const lineGap = isDossier ? 2.2 : 1.8;
    const lblBlockH = hasAnyZ ? lblFs1 + lblFs2 + lineGap + 2 : lblFs1 + 2;

    const radarAvailH = Math.max(52, cardH - cardHeaderH - cardFooterH);
    const halfCardInnerW = cardW / 2 - radarPadX;

    let topExtra = 6;
    let botExtra = 6;
    for (let i = 0; i < k; i++) {
      const sa = Math.sin(angles[i]);
      const ca = Math.cos(angles[i]);
      if (Math.abs(ca) < 0.25 && sa < 0) {
        topExtra = Math.max(topExtra, gapV + lblBlockH + 3);
      } else if (Math.abs(ca) < 0.25 && sa > 0) {
        botExtra = Math.max(botExtra, gapV + lblBlockH + 3);
      } else if (sa < -0.5) {
        topExtra = Math.max(topExtra, lblBlockH * 0.5 + 5);
      } else if (sa > 0.5) {
        botExtra = Math.max(botExtra, lblBlockH * 0.5 + 5);
      }
    }

    const maxRv = Math.max(20, (radarAvailH - topExtra - botExtra) / 2);
    const vertexSpec = fc.basinMeta.map((bm, i) => {
      const a = angles[i];
      const ca = Math.cos(a);
      const sa = Math.sin(a);
      const line1Full = bm.term ? bm.code + " " + bm.term : bm.code;
      const line2 = bm.zStr != null ? "(z=" + bm.zStr + ")" : "";
      const w1 = U.approxTextWidth(line1Full, lblFs1, false) + 5;
      const w2 = line2 ? U.approxTextWidth(line2, lblFs2, true) + 3 : 0;
      const lw = Math.max(w1, w2);
      return { bm, a, ca, sa, line1Full, line2, lw };
    });

    let maxRh = halfCardInnerW - 8;
    vertexSpec.forEach((vs) => {
      const absCa = Math.abs(vs.ca);
      if (absCa >= 0.25) {
        const allow = (halfCardInnerW - vs.lw - gapH) / absCa;
        if (allow < maxRh) maxRh = allow;
      }
    });

    const minR = isDossier ? 30 : 22;
    const maxR = Math.max(minR, Math.min(maxRv, Math.max(minR, maxRh)));

    panel.clearInk();
    const activeIds = [];

    fc.shown.forEach((sp, idx) => {
      const r = Math.floor(idx / cols);
      const c = idx % cols;
      const cxCard = c * (cardW + gapX);
      const cyCard = gridTop + r * (cardH + gapY);
      const eid = "spk:" + sp.sid;
      activeIds.push(eid);

      panel.syncEntity(
        eid,
        {
          x: cxCard,
          y: cyCard,
          contentKey: T.name + ":" + fc.curLabel + ":" + (sp.focused ? 1 : 0) + ":" + U.r2(cardW) + "x" + U.r2(cardH),
        },
        (g) => {
          const dimmed = fc.focusSet.size > 0 && !sp.focused;
          const r1 = normWeights(sp.r1W, k);
          const cur = normWeights(sp.curW, k);

          let domIdx = 0;
          let maxCur = -1;
          for (let i = 0; i < k; i++) {
            if (cur[i] > maxCur) {
              maxCur = cur[i];
              domIdx = i;
            }
          }
          if (
            maxCur <= 1e-9 &&
            sp.dominantBasinId != null &&
            sp.dominantBasinId >= 0 &&
            sp.dominantBasinId < k
          ) {
            domIdx = sp.dominantBasinId;
          }

          const sharpnessVal = fc.isFinalRound
            ? sp.rawSharpness != null
              ? sp.rawSharpness
              : sp.rawEntropy != null
                ? U.clamp(1 - sp.rawEntropy, 0, 1)
                : computeHerfindahl(cur)
            : computeHerfindahl(cur);
          const driftVal = fc.isFinalRound
            ? sp.rawDrift != null
              ? sp.rawDrift
              : computeDriftTV(cur, r1)
            : computeDriftTV(cur, r1);
          const entropyVal = fc.isFinalRound
            ? sp.rawEntropy != null
              ? sp.rawEntropy
              : computeEntropy(cur)
            : computeEntropy(cur);

          const isSubOrtho = sp.isOrthogonal && !sp.isProcedural;
          const ringCol = sp.isProcedural
            ? T.stone
            : isSubOrtho
              ? T.aubergine
              : sp.color;
          const accentCol = sp.color;
          const roleCol =
            Glyphs && typeof Glyphs.roleColor === "function"
              ? Glyphs.roleColor(sp.glyphRole, sp.isProcedural)
              : accentCol;

          const clickAttrs =
            typeof fc.st.onFocusSpeaker === "function"
              ? {
                  className: "k-hit",
                  onClick: (e) => fc.st.onFocusSpeaker(sp.sid, !!(e && e.shiftKey)),
                }
              : {};

          const tileG = ctx.el("g", Object.assign({ opacity: dimmed ? 0.32 : 1 }, clickAttrs));

          Svg.appendChild(
            tileG,
            ctx.el("rect", {
              x: 0,
              y: 0,
              width: U.r2(cardW),
              height: U.r2(cardH),
              fill: T.strata,
              stroke: sp.focused ? accentCol : isSubOrtho ? T.aubergine : T.rule,
              "stroke-opacity": sp.focused ? 1 : isSubOrtho ? 0.65 : 1,
              "stroke-width": sp.focused ? 1.6 : isSubOrtho ? 1.15 : 0.75,
            })
          );

          if (isSubOrtho || sp.isProcedural) {
            Svg.appendChild(
              tileG,
              ctx.el("rect", {
                x: 0.75,
                y: 0.75,
                width: U.r2(cardW - 1.5),
                height: U.r2(cardHeaderH - 0.75),
                fill: isSubOrtho ? T.aubergineSoft : T.stoneSoft,
                "fill-opacity": isPaper ? 0.55 : 0.4,
              })
            );
          }

          Svg.appendChild(
            tileG,
            ctx.el("line", {
              x1: 0,
              y1: 0.75,
              x2: U.r2(cardW),
              y2: 0.75,
              stroke: sp.focused ? accentCol : isSubOrtho ? T.aubergine : sp.isProcedural ? T.stone : T.ruleHeavy,
              "stroke-opacity": sp.focused || isSubOrtho || sp.isProcedural ? 0.95 : 0.28,
              "stroke-width": sp.focused || isSubOrtho ? 2.0 : 1.0,
            })
          );

          const roleShort = shortRoleLabel(sp.role, sp.isProcedural, isSubOrtho);
          const roleFs = isDossier ? 7.6 : 7.1;
          const roleW = Math.ceil(U.approxTextWidth(roleShort, roleFs, true) + 6);
          const nameFs = isDossier ? 10.6 : 9.8;
          const nameAvailW = Math.max(46, cardW - roleW - 38);
          const displayName = fitSpeakerLabel(sp.fullName, sp.shortName, nameAvailW, nameFs);

          const glyphCx = 16;
          const glyphCy = cardHeaderH * 0.5;
          const headerLine1Y = isDossier ? 13.5 : 11.5;
          const headerLine2Y = isDossier ? 28.5 : 24.5;

          if (Glyphs && typeof Glyphs.drawVoiceGlyph === "function") {
            Glyphs.drawVoiceGlyph(tileG, {
              cx: glyphCx,
              cy: glyphCy,
              role: sp.glyphRole,
              isProcedural: sp.isProcedural,
              anchoringNorm: sp.anchoringNorm,
              uptakeNorm: sp.uptakeNorm,
              active: true,
              lowConfidence: false,
              baseRadius: isDossier ? 4.3 : 3.6,
              color: roleCol,
              showArc: true,
              showAura: false,
            });
          } else {
            Svg.appendChild(
              tileG,
              ctx.el("circle", { cx: glyphCx, cy: glyphCy, r: 3.6, fill: roleCol })
            );
          }

          Svg.appendChild(
            tileG,
            ctx.text(displayName, {
              x: 29,
              y: U.r2(headerLine1Y),
              dy: "0.35em",
              className: "k-sans",
              "font-size": nameFs,
              "font-weight": "700",
              fill: isSubOrtho ? T.aubergine : T.inkStrong,
            })
          );

          Svg.appendChild(
            tileG,
            ctx.text(roleShort, {
              x: U.r2(cardW - 8),
              y: U.r2(headerLine1Y),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-mono",
              "font-size": roleFs,
              "font-weight": "700",
              "letter-spacing": "0.05em",
              fill: roleCol,
            })
          );

          Svg.appendChild(
            tileG,
            ctx.text("H=" + fmtFixed(sharpnessVal, 2) + " · Δ=" + fmtFixed(driftVal, 2), {
              x: 29,
              y: U.r2(headerLine2Y),
              dy: "0.35em",
              className: "k-mono",
              "font-size": isDossier ? 8.6 : 7.9,
              "font-weight": "600",
              fill: T.inkMuted,
            })
          );

          Svg.appendChild(
            tileG,
            ctx.el("line", {
              x1: 8,
              y1: U.r2(cardHeaderH),
              x2: U.r2(cardW - 8),
              y2: U.r2(cardHeaderH),
              stroke: isSubOrtho ? T.aubergine : T.ruleSoft,
              "stroke-opacity": isSubOrtho ? 0.35 : 1,
              "stroke-width": 0.7,
            })
          );

          const radarTop = cardHeaderH;
          const radarBot = cardH - cardFooterH;
          const radarH = Math.max(40, radarBot - radarTop);
          const rCx = cardW / 2;
          const rCy = radarTop + (radarH + topExtra - botExtra) / 2;

          Svg.appendChild(
            tileG,
            ctx.el("circle", {
              cx: U.r2(rCx),
              cy: U.r2(rCy),
              r: U.r2(maxR),
              fill: T.paper,
              "fill-opacity": isPaper ? 0.85 : 0.55,
            })
          );

          for (let deg = 0; deg < 360; deg += 15) {
            const ang = (deg * Math.PI) / 180;
            const isMajor = deg % 90 === 0;
            const tIn = maxR - (isMajor ? 2.5 : 1.4);
            const tOut = maxR + (isMajor ? 1.6 : 0.8);
            Svg.appendChild(
              tileG,
              ctx.el("line", {
                x1: U.r2(rCx + Math.cos(ang) * tIn),
                y1: U.r2(rCy + Math.sin(ang) * tIn),
                x2: U.r2(rCx + Math.cos(ang) * tOut),
                y2: U.r2(rCy + Math.sin(ang) * tOut),
                stroke: isSubOrtho ? T.aubergine : T.inkFaint,
                "stroke-opacity": isSubOrtho ? 0.55 : 0.4,
                "stroke-width": isMajor ? 0.7 : 0.45,
              })
            );
          }

          [0.33, 0.67, 1.0].forEach((lvl, li) => {
            const isOuter = li === 2;
            Svg.appendChild(
              tileG,
              ctx.el("circle", {
                cx: U.r2(rCx),
                cy: U.r2(rCy),
                r: U.r2(maxR * lvl),
                fill: "none",
                stroke: isOuter ? (sp.isOrthogonal ? ringCol : T.ruleHeavy) : T.rule,
                "stroke-opacity": isOuter ? (sp.isOrthogonal ? 0.92 : 0.35) : 0.85,
                "stroke-width": isOuter ? (sp.isOrthogonal ? 1.85 : 0.85) : 0.65,
                "stroke-dasharray": isOuter ? (sp.isProcedural ? "3 2" : null) : "2 2.5",
              })
            );
          });

          for (let i = 0; i < k; i++) {
            const vs = vertexSpec[i];
            const bm = vs.bm;
            const isBFoc = fc.basinFocus != null && fc.basinFocus === bm.id;
            const vx = rCx + vs.ca * maxR;
            const vy = rCy + vs.sa * maxR;

            Svg.appendChild(
              tileG,
              ctx.el("line", {
                x1: U.r2(rCx),
                y1: U.r2(rCy),
                x2: U.r2(vx),
                y2: U.r2(vy),
                stroke: isBFoc ? bm.strokeCol : T.rule,
                "stroke-opacity": isBFoc ? 0.9 : 0.8,
                "stroke-width": isBFoc ? 1.3 : 0.7,
              })
            );
            Svg.appendChild(
              tileG,
              ctx.el("circle", {
                cx: U.r2(vx),
                cy: U.r2(vy),
                r: isBFoc ? 3.0 : 2.1,
                fill: bm.strokeCol,
                "fill-opacity": isBFoc ? 1 : 0.88,
              })
            );

            let anchor = "middle";
            let lx = rCx;
            let y1 = rCy;
            let y2 = rCy;
            let maxSideW = cardW - 12;

            if (Math.abs(vs.ca) < 0.25 && vs.sa < 0) {
              anchor = "middle";
              lx = rCx;
              if (vs.line2) {
                y2 = rCy - maxR - gapV - lblFs2 * 0.35;
                y1 = y2 - lblFs2 - lineGap;
              } else {
                y1 = rCy - maxR - gapV - lblFs1 * 0.35;
              }
            } else if (Math.abs(vs.ca) < 0.25 && vs.sa > 0) {
              anchor = "middle";
              lx = rCx;
              y1 = rCy + maxR + gapV + lblFs1 * 0.55;
              y2 = y1 + lblFs1 + lineGap;
            } else if (vs.ca > 0) {
              anchor = "start";
              lx = rCx + vs.ca * maxR + gapH;
              maxSideW = Math.max(22, cardW - 6 - lx);
              const midY = U.clamp(
                rCy + vs.sa * (maxR + (Math.abs(vs.sa) > 0.25 ? 4 : 0)),
                radarTop + lblBlockH * 0.5 + 2,
                radarBot - lblBlockH * 0.5 - 2
              );
              if (vs.line2) {
                y1 = midY - (lblFs2 * 0.45 + 1);
                y2 = midY + (lblFs1 * 0.55 + 1.5);
              } else {
                y1 = midY;
              }
            } else {
              anchor = "end";
              lx = rCx + vs.ca * maxR - gapH;
              maxSideW = Math.max(22, lx - 6);
              const midY = U.clamp(
                rCy + vs.sa * (maxR + (Math.abs(vs.sa) > 0.25 ? 4 : 0)),
                radarTop + lblBlockH * 0.5 + 2,
                radarBot - lblBlockH * 0.5 - 2
              );
              if (vs.line2) {
                y1 = midY - (lblFs2 * 0.45 + 1);
                y2 = midY + (lblFs1 * 0.55 + 1.5);
              } else {
                y1 = midY;
              }
            }

            let termText = bm.term;
            if (termText) {
              const codeW = U.approxTextWidth(bm.code + " ", lblFs1, false);
              const availTermW = maxSideW - codeW;
              if (availTermW < 14) {
                termText = "";
              } else if (U.approxTextWidth(termText, lblFs1, false) > availTermW) {
                const fitChars = Math.max(3, Math.floor(availTermW / (lblFs1 * 0.59)));
                termText = U.trunc(termText, fitChars);
              }
            }

            const line1Text = termText ? bm.code + " " + termText : bm.code;
            Svg.appendChild(
              tileG,
              ctx.text(line1Text, {
                x: U.r2(lx),
                y: U.r2(y1),
                dy: "0.35em",
                "text-anchor": anchor,
                className: "k-sans",
                "font-size": lblFs1,
                "font-weight": "700",
                fill: bm.textCol,
              })
            );

            if (vs.line2) {
              const zW = U.approxTextWidth(vs.line2, lblFs2, true);
              const effFs2 = zW > maxSideW ? Math.max(6.2, lblFs2 * (maxSideW / zW)) : lblFs2;
              Svg.appendChild(
                tileG,
                ctx.text(vs.line2, {
                  x: U.r2(lx),
                  y: U.r2(y2),
                  dy: "0.35em",
                  "text-anchor": anchor,
                  className: "k-mono",
                  "font-size": U.r2(effFs2),
                  fill: T.inkMuted,
                })
              );
            }
          }

          const r1Pts = angles.map((a, i) => {
            const rr = maxR * U.clamp(r1[i], 0.03, 1);
            return [rCx + Math.cos(a) * rr, rCy + Math.sin(a) * rr];
          });
          const curPts = angles.map((a, i) => {
            const rr = maxR * U.clamp(cur[i], 0.03, 1);
            return [rCx + Math.cos(a) * rr, rCy + Math.sin(a) * rr];
          });

          Svg.appendChild(
            tileG,
            ctx.el("polygon", {
              points: r1Pts.map((p) => U.r2(p[0]) + "," + U.r2(p[1])).join(" "),
              fill: T.stone,
              "fill-opacity": isPaper ? 0.08 : 0.1,
              stroke: T.stone,
              "stroke-opacity": 0.85,
              "stroke-width": 1.25,
              "stroke-dasharray": "3.5 2.5",
            })
          );
          Svg.appendChild(
            tileG,
            ctx.el("polygon", {
              points: curPts.map((p) => U.r2(p[0]) + "," + U.r2(p[1])).join(" "),
              fill: accentCol,
              "fill-opacity": isPaper ? 0.22 : 0.25,
              stroke: accentCol,
              "stroke-opacity": 0.96,
              "stroke-width": 1.9,
            })
          );

          curPts.forEach((p) => {
            Svg.appendChild(
              tileG,
              ctx.el("circle", {
                cx: U.r2(p[0]),
                cy: U.r2(p[1]),
                r: isDossier ? 2.7 : 2.3,
                fill: accentCol,
                stroke: T.strata,
                "stroke-width": 0.95,
              })
            );
          });

          const domMeta = fc.basinMeta[domIdx] || { label: "B" + (domIdx + 1), textCol: T.inkMuted };
          const footFs = isDossier ? 8.5 : 7.9;
          const footY = cardH - cardFooterH / 2;
          const rightFoot = sp.turns + "t · Ent " + fmtFixed(entropyVal, 2);
          const rightFootW = U.approxTextWidth(rightFoot, footFs, true);
          const topPrefixW = U.approxTextWidth("Top: ", footFs, false);
          const availLeftW = Math.max(32, cardW - 18 - rightFootW - 8 - topPrefixW);
          const maxDomChars = Math.max(6, Math.floor(availLeftW / (footFs * 0.59)));

          Svg.appendChild(
            tileG,
            ctx.el("line", {
              x1: 8,
              y1: U.r2(cardH - cardFooterH),
              x2: U.r2(cardW - 8),
              y2: U.r2(cardH - cardFooterH),
              stroke: T.ruleSoft,
              "stroke-width": 0.65,
            })
          );
          Svg.appendChild(
            tileG,
            ctx.text("Top: " + U.trunc(domMeta.label, maxDomChars), {
              x: 9,
              y: U.r2(footY),
              dy: "0.35em",
              className: "k-sans",
              "font-size": footFs,
              "font-weight": "600",
              fill: domMeta.textCol,
            })
          );
          Svg.appendChild(
            tileG,
            ctx.text(rightFoot, {
              x: U.r2(cardW - 9),
              y: U.r2(footY),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-mono",
              "font-size": footFs,
              fill: T.inkMuted,
            })
          );

          Svg.appendChild(g, tileG);
        }
      );
    });

    panel.pruneEntities(activeIds);
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const width = U.safeNum(cfg.width, 1200);
    const height = U.safeNum(cfg.height, cfg.density === "dossier" ? 960 : 760);
    const isDossier = cfg.density === "dossier" || height >= 880;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "footprints" });

    const fc = buildFootprintsContext(bundle, state, isDossier);
    const orthoSpk = fc.shown.find((s) => s.isOrthogonal && !s.isProcedural) || null;
    const procSpk = fc.shown.find((s) => s.isProcedural) || null;

    const kpis = [
      { label: "BASINS", value: String(fc.basins.length), accent: T.indigo, valueColor: T.inkStrong },
      { label: "ROUND", value: fc.curLabel, accent: T.viridian, valueColor: T.inkStrong },
      {
        label: "VOICES",
        value: fc.shown.length + "/" + fc.enriched.length,
        accent: T.ochre,
        valueColor: T.inkStrong,
      },
      {
        label: orthoSpk ? "ORTHOGONAL" : procSpk ? "CHAIR" : "ORDERING",
        value: orthoSpk
          ? U.trunc(orthoSpk.shortName, 9)
          : procSpk
            ? U.trunc(procSpk.shortName, 9)
            : fc.useOverlapOrdering
              ? "OVERLAP"
              : "API",
        accent: orthoSpk ? T.aubergine : procSpk ? T.stone : T.indigo,
        valueColor: orthoSpk ? T.aubergine : T.inkStrong,
      },
    ];

    const disputeAxis =
      fc.meta.center_of_disagreement && String(fc.meta.center_of_disagreement).trim()
        ? String(fc.meta.center_of_disagreement).trim()
        : "";
    const orderPhrase = fc.useOverlapOrdering
      ? "Ordered by Positional Overlap"
      : "Ranked by Focus & Activity";
    const subtitle = disputeAxis
      ? "Dispute Axis: " + disputeAxis
      : (fc.meta.title ? fc.meta.title + " · " : "") +
        "R1 dashed baseline → " +
        fc.curLabel +
        " mineral silhouette · " +
        orderPhrase;
    const domainTag = String(fc.meta.domain || "DELIBERATION").toUpperCase();

    const mastBot =
      Glyphs && typeof Glyphs.drawMasthead === "function"
        ? Glyphs.drawMasthead(svg, width, {
            margin: 40,
            plateId: "PLATE III",
            domainTag,
            title: "Concept Constellation Footprints",
            subtitle,
            metaRight:
              fc.quietCount > 0
                ? fc.curLabel + " · +" + fc.quietCount + " QUIET VOICES"
                : fc.curLabel + " · N=" + fc.enriched.length,
            kpis,
            kpiCellWidth: 96,
          })
        : 106;

    const margin = 40;
    const totalW = width - margin * 2;
    const botY = height - 42;

    if (!fc.shown.length || fc.basins.length < 2) {
      addEmptyNotice(
        svg,
        ctx,
        margin,
        mastBot + 14,
        totalW,
        Math.max(120, botY - (mastBot + 14)),
        "Insufficient basin affinity data to render concept footprints"
      );
      if (Glyphs && typeof Glyphs.drawColophon === "function") {
        Glyphs.drawColophon(
          svg,
          width,
          height,
          "Bremer Concentric Polar Silhouettes · Lupi 4-Channel Voice Glyphs · Maryanskyy (2603.20324) Chair Split",
          "PLATE III · FOOTPRINTS"
        );
      }
      return svg;
    }

    const railY = mastBot + 10;
    const railH = isDossier ? 44 : 38;
    drawBasinLegendRail(svg, ctx, margin, railY, totalW, railH, fc, isDossier);

    const secY = railY + railH + 10;
    const gridTop =
      Glyphs && typeof Glyphs.drawSectionHeader === "function"
        ? Glyphs.drawSectionHeader(
            svg,
            margin,
            secY,
            totalW,
            "A",
            "Speaker Concept Footprints",
            orderPhrase + " · Dashed R1 → Filled " + fc.curLabel
          ) + 4
        : secY + 26;
    const gridH = Math.max(120, botY - gridTop);

    const panel = PanelEngine.createLayeredPanel(svg, {
      id: "footprints-grid",
      x: margin,
      y: gridTop,
      width: totalW,
      height: gridH,
    });
    renderFootprintsGridPanel(panel, bundle, state, {
      ctx,
      fc,
      isDossier,
      includeLegend: false,
    });

    if (Glyphs && typeof Glyphs.drawColophon === "function") {
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "Bremer Polar Silhouettes (0.33 / 0.67 / 1.0) · Lupi Voice Glyphs (✦ Ortho · ✧ Chair · ▲ Contr · ● Cons)",
        "PLATE III · FOOTPRINTS"
      );
    }

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("footprints", "grid", renderFootprintsGridPanel, {
      letter: "A",
      title: "Concept Constellation Footprints",
      rightNote: "LUPI × BREMER · SMALL MULTIPLES",
      width: 1120,
      height: 760,
    });
  }

  return { render };
});
