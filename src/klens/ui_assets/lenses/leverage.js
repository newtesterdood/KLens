(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.leverage = mod;
  root.KLensLensLeverage = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
  const Glyphs =
    root.KLensGlyphs || (typeof require === "function" ? require("../core/glyphs.js") : null);
  const PanelEngine =
    root.KLensPanelEngine ||
    (typeof require === "function" ? require("../core/panel_engine.js") : null);
  const Panels = root.KLensPanels || (PanelEngine && PanelEngine.Panels) || null;
  const U = Svg.util;
  const el = Svg.el;

  function relativeLuminance(hex) {
    const rgb = U.hexToRgb(hex);
    const lin = rgb.map((c) => {
      const s = c / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
  }

  function quadrantColor(quad, T) {
    const q = String(quad || "").toLowerCase();
    if (q.includes("holdout")) return T.ochre;
    if (q.includes("stabil")) return T.viridian;
    if (q.includes("friction")) return T.terracotta;
    return T.stone;
  }

  function quadrantTag(quad) {
    const q = String(quad || "").toLowerCase();
    if (q.includes("holdout")) return "Holdout";
    if (q.includes("stabil")) return "Stabilizer";
    if (q.includes("friction")) return "Friction";
    return "Echo";
  }

  function transferHeatColor(val, T) {
    const u = U.clamp(U.safeNum(val, 0), 0, 1);
    const lowStop = T.name === "paper" ? T.heatMid : T.strataWarm;
    if (u <= 0.55) {
      return U.blendHex(lowStop, T.indigo, Math.pow(u / 0.55, 0.9) * 0.85);
    }
    return U.blendHex(T.indigo, T.viridian, Math.pow((u - 0.55) / 0.45, 0.9) * 0.88);
  }

  function signedFmt(v, digits) {
    const n = U.safeNum(v, 0);
    const d = digits == null ? 2 : digits;
    const clean = Math.abs(n) < Math.pow(10, -d) * 0.5 ? 0 : n;
    return (clean > 0 ? "+" : clean < 0 ? "−" : "") + Math.abs(clean).toFixed(d);
  }

  function formatCompactTransferKpi(edge) {
    if (!edge) return "—";
    const a = String(edge.from_short || edge.from_speaker || "").trim();
    const b = String(edge.to_short || edge.to_speaker || "").trim();
    if (!a || !b) return "—";
    const full = a + "→" + b;
    if (full.length <= 10) return full;
    return a.slice(0, 4) + "→" + b.slice(0, 4);
  }

  function prepareLeverageData(bundle, state) {
    const T = Svg.THEME;
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const lev = (b.lenses && b.lenses.leverage) || {};
    const profMap = Glyphs.buildSpeakerProfileMap(b);
    const profByName = new Map();
    profMap.forEach((p) => {
      if (p && p.name != null) profByName.set(String(p.name), p);
    });

    const focusSet = U.normalizeFocus(st.focus);
    const onFocusSpeaker = typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null;

    const rawSpeakers = Array.isArray(lev.speakers) ? lev.speakers : [];
    const baseKStar =
      lev.k_star_full != null
        ? U.safeNum(lev.k_star_full, 0)
        : U.safeNum(lev.base_k_star, 0);
    const baseL2 = lev.base_lambda_2 != null ? U.safeNum(lev.base_lambda_2, 0) : null;
    const baseTcert = lev.base_t_cert != null ? U.safeNum(lev.base_t_cert, 0) : null;
    const looSkipped = Boolean(lev.loo_skipped) || rawSpeakers.length <= 2;

    const speakerByName = new Map();
    const speakerItems = rawSpeakers.map((s, idx) => {
      const sid = s.speaker_id != null ? Number(s.speaker_id) : idx;
      const name = String(s.speaker || s.name || "Speaker " + idx);
      const shortName = String(s.short_name || U.trunc(name, 12));
      const prof = profMap.get(sid) || profByName.get(name) || {};
      const isProcedural = Boolean(prof.isProcedural);
      const isOrthogonal = Boolean(prof.isOrthogonal);
      const glyphRole = isProcedural
        ? "Procedural"
        : isOrthogonal
          ? "Orthogonal"
          : prof.triadRole || "Consensus";
      const dL2 = U.safeNum(s.delta_lambda_2, 0);
      const dK =
        s.delta_k_star != null
          ? U.safeNum(s.delta_k_star, 0)
          : s.loo_k_star != null
            ? baseKStar - U.safeNum(s.loo_k_star, baseKStar)
            : 0;
      const quad = String(s.quadrant || "Redundant Echo");
      const qCol = isProcedural ? T.stone : quadrantColor(quad, T);
      const focused = focusSet.has(sid);
      const dimmed = focusSet.size > 0 && !focused;
      const item = {
        sid,
        idx,
        name,
        shortName,
        prof,
        isProcedural,
        isOrthogonal,
        glyphRole,
        quadrant: quad,
        quadColor: qCol,
        deltaL2: dL2,
        deltaK: dK,
        looL2: U.safeNum(s.loo_lambda_2, baseL2 || 0),
        looKStar: U.safeNum(s.loo_k_star, baseKStar),
        looTcert: U.safeNum(s.loo_t_cert, 0),
        impactScore: U.safeNum(s.impact_score, Math.hypot(dL2, dK)),
        outgoing: U.safeNum(s.outgoing_transfer, 0),
        incoming: U.safeNum(s.incoming_transfer, 0),
        netLead: U.safeNum(s.net_framing_lead, 0),
        activityRatio: U.clamp(U.safeNum(s.activity_ratio, 1), 0, 1),
        activeRounds: U.safeNum(s.active_rounds, 0),
        focused,
        dimmed,
      };
      speakerByName.set(name, item);
      speakerByName.set(shortName, item);
      return item;
    });

    const qCounts = lev.quadrant_counts || {};
    const holdouts = U.safeNum(
      qCounts["Principled Holdout"],
      speakerItems.filter((s) => s.quadrant === "Principled Holdout").length
    );
    const stabilizers = U.safeNum(
      qCounts["Keystone Stabilizer"],
      speakerItems.filter((s) => s.quadrant === "Keystone Stabilizer").length
    );
    const frictions = U.safeNum(
      qCounts["Pure Friction"],
      speakerItems.filter((s) => s.quadrant === "Pure Friction").length
    );
    const echoes = U.safeNum(
      qCounts["Redundant Echo"],
      speakerItems.filter((s) => s.quadrant === "Redundant Echo").length
    );

    const matrix = Array.isArray(lev.lead_lag_matrix) ? lev.lead_lag_matrix : [];
    const shortNames = Array.isArray(lev.short_names)
      ? lev.short_names
      : speakerItems.map((s) => s.shortName);
    const orderIndices =
      Array.isArray(lev.lead_lag_order_indices) && lev.lead_lag_order_indices.length === matrix.length
        ? lev.lead_lag_order_indices.map(Number)
        : matrix.map((_, i) => i);
    const topEdges = Array.isArray(lev.top_transfer_edges) ? lev.top_transfer_edges : [];
    const rawMax = U.safeNum(lev.lead_lag_raw_max, 0);

    return {
      bundle: b,
      meta,
      lev,
      speakerItems,
      speakerByName,
      baseKStar,
      baseL2,
      baseTcert,
      looSkipped,
      holdouts,
      stabilizers,
      frictions,
      echoes,
      matrix,
      shortNames,
      orderIndices,
      topEdges,
      rawMax,
      focusSet,
      onFocusSpeaker,
    };
  }

  function renderKeystoneQuadrantPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || prepareLeverageData(bundle, state);
    const w = Math.max(260, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 600));
    const h = Math.max(220, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 520));
    const padX = cfg.inBroadsheet ? 0 : 12;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(200, w - padX * 2);

    const showKey = cfg.showKey != null ? Boolean(cfg.showKey) : h >= 390 && innerW >= 340;
    const keyH = showKey ? 82 : 0;
    const px0 = innerX + 48;
    const py0 = padY + 20;
    const pw = Math.max(140, innerW - 60);
    const ph = Math.max(120, h - py0 - 34 - keyH - padY);
    const isPaper = T.name === "paper";

    if (data.looSkipped || !data.speakerItems.length) {
      panel.mountFrame("keystone-skip:" + T.name + ":" + U.r2(w) + "x" + U.r2(h), (frame) => {
        Glyphs.drawWarmupVeil(frame, innerX + 8, padY + 10, innerW - 16, Math.max(110, h - padY * 2 - 20), {
          phase: "LOO COUNTERFACTUAL SKIPPED",
          title: "Leave-One-Out Keystone Map requires N ≥ 3 speakers",
          roundsNeeded:
            data.speakerItems.length <= 2
              ? "Active panel has N = " + data.speakerItems.length + " speakers"
              : "Counterfactual ablation unavailable",
        });
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const xs = data.speakerItems.map((s) => s.deltaL2);
    const ys = data.speakerItems.map((s) => s.deltaK);
    const maxAbsX = Math.max(0.05, ...xs.map((v) => Math.abs(v)));
    const maxAbsY = Math.max(0.12, ...ys.map((v) => Math.abs(v)));
    const minX = Math.min(-maxAbsX * 0.42, Math.min(...xs) - maxAbsX * 0.24);
    const maxX = Math.max(maxAbsX * 0.42, Math.max(...xs) + maxAbsX * 0.24);
    const minY = Math.min(-maxAbsY * 0.36, Math.min(...ys) - maxAbsY * 0.22);
    const maxY = Math.max(maxAbsY * 0.48, Math.max(...ys) + maxAbsY * 0.24);

    const sx = (v) => px0 + ((v - minX) / (maxX - minX || 1)) * pw;
    const sy = (v) => py0 + ph - ((v - minY) / (maxY - minY || 1)) * ph;
    const zx = U.clamp(sx(0), px0, px0 + pw);
    const zy = U.clamp(sy(0), py0, py0 + ph);

    const frameSig = [
      "keystone",
      T.name,
      U.r2(w),
      U.r2(h),
      U.r2(minX),
      U.r2(maxX),
      U.r2(minY),
      U.r2(maxY),
    ].join("|");

    panel.mountFrame(frameSig, (frame) => {
      const washOp = isPaper ? 0.52 : 0.36;
      el(frame, "rect", {
        x: U.r2(px0),
        y: U.r2(py0),
        width: U.r2(Math.max(0, zx - px0)),
        height: U.r2(Math.max(0, zy - py0)),
        fill: T.viridianSoft,
        "fill-opacity": washOp,
      });
      el(frame, "rect", {
        x: U.r2(zx),
        y: U.r2(py0),
        width: U.r2(Math.max(0, px0 + pw - zx)),
        height: U.r2(Math.max(0, zy - py0)),
        fill: T.ochreSoft,
        "fill-opacity": washOp,
      });
      el(frame, "rect", {
        x: U.r2(zx),
        y: U.r2(zy),
        width: U.r2(Math.max(0, px0 + pw - zx)),
        height: U.r2(Math.max(0, py0 + ph - zy)),
        fill: T.terracottaSoft,
        "fill-opacity": washOp,
      });
      el(frame, "rect", {
        x: U.r2(px0),
        y: U.r2(zy),
        width: U.r2(Math.max(0, zx - px0)),
        height: U.r2(Math.max(0, py0 + ph - zy)),
        fill: T.stoneSoft,
        "fill-opacity": isPaper ? 0.56 : 0.4,
      });

      const xTicks = U.niceTicks(minX, maxX, 5);
      for (let i = 0; i < xTicks.length; i++) {
        const tv = xTicks[i];
        const gx = sx(tv);
        if (gx < px0 - 1 || gx > px0 + pw + 1) continue;
        el(frame, "line", {
          x1: U.r2(gx),
          y1: U.r2(py0),
          x2: U.r2(gx),
          y2: U.r2(py0 + ph),
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(gx),
            y: U.r2(py0 + ph + 13),
            "text-anchor": "middle",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 8.0,
          },
          signedFmt(tv, 2)
        );
      }

      const yTicks = U.niceTicks(minY, maxY, 5);
      for (let i = 0; i < yTicks.length; i++) {
        const tv = yTicks[i];
        const gy = sy(tv);
        if (gy < py0 - 1 || gy > py0 + ph + 1) continue;
        el(frame, "line", {
          x1: U.r2(px0),
          y1: U.r2(gy),
          x2: U.r2(px0 + pw),
          y2: U.r2(gy),
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(px0 - 7),
            y: U.r2(gy + 3),
            "text-anchor": "end",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 8.0,
          },
          signedFmt(tv, 2)
        );
      }

      el(frame, "line", {
        x1: U.r2(zx),
        y1: U.r2(py0),
        x2: U.r2(zx),
        y2: U.r2(py0 + ph),
        stroke: T.inkMuted,
        "stroke-width": 0.95,
        "stroke-dasharray": "3 3",
      });
      el(frame, "line", {
        x1: U.r2(px0),
        y1: U.r2(zy),
        x2: U.r2(px0 + pw),
        y2: U.r2(zy),
        stroke: T.inkMuted,
        "stroke-width": 0.95,
        "stroke-dasharray": "3 3",
      });

      el(frame, "rect", {
        x: U.r2(px0),
        y: U.r2(py0),
        width: U.r2(pw),
        height: U.r2(ph),
        fill: "none",
        stroke: T.rule,
        "stroke-width": 0.8,
      });

      const qFont = 8.4;
      if (zx - px0 > 74 && zy - py0 > 24) {
        el(
          frame,
          "text",
          {
            x: U.r2(px0 + 8),
            y: U.r2(py0 + 14),
            fill: T.viridian,
            "font-family": T.fontSans,
            "font-size": qFont,
            "font-weight": 700,
          },
          "KEYSTONE STABILIZER"
        );
      }
      if (px0 + pw - zx > 84 && zy - py0 > 24) {
        el(
          frame,
          "text",
          {
            x: U.r2(px0 + pw - 8),
            y: U.r2(py0 + 14),
            "text-anchor": "end",
            fill: T.ochre,
            "font-family": T.fontSans,
            "font-size": qFont,
            "font-weight": 700,
          },
          "PRINCIPLED HOLDOUT"
        );
      }
      if (px0 + pw - zx > 72 && py0 + ph - zy > 24) {
        el(
          frame,
          "text",
          {
            x: U.r2(px0 + pw - 8),
            y: U.r2(py0 + ph - 8),
            "text-anchor": "end",
            fill: T.terracotta,
            "font-family": T.fontSans,
            "font-size": qFont,
            "font-weight": 700,
          },
          "PURE FRICTION"
        );
      }
      if (zx - px0 > 74 && py0 + ph - zy > 24) {
        el(
          frame,
          "text",
          {
            x: U.r2(px0 + 8),
            y: U.r2(py0 + ph - 8),
            fill: T.stone,
            "font-family": T.fontSans,
            "font-size": qFont,
            "font-weight": 700,
          },
          "REDUNDANT ECHO"
        );
      }

      el(
        frame,
        "text",
        {
          x: U.r2(px0 + pw / 2),
          y: U.r2(py0 - 7),
          "text-anchor": "middle",
          fill: T.indigo,
          "font-family": T.fontMono,
          "font-size": 8.0,
          "font-weight": 700,
        },
        "↑ Adds Diversity (+ΔK*)  ·  Redundant (−ΔK*) ↓"
      );

      el(
        frame,
        "text",
        {
          x: U.r2(px0 + pw / 2),
          y: U.r2(py0 + ph + 26),
          "text-anchor": "middle",
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.1,
          "font-weight": 600,
        },
        "← Stabilizes (−Δ|λ₂|)  ·  Slows (+Δ|λ₂|) →"
      );

      if (showKey) {
        Glyphs.drawLupiGlyphKey(frame, innerX, py0 + ph + 35, innerW, {
          arcLabel: "Outer arc = Prior anchoring",
          auraLabel: "Halo = Decoupling / uptake",
          stateLabel: "✦ = Substantive Orthogonal · ✧ = Procedural Chair",
          showRoles: true,
          showProcedural: true,
        });
      }
    });

    panel.clearInk();
    const obstacles = [
      { x: px0 + 4, y: py0 + 2, w: 132, h: 18 },
      { x: px0 + pw - 138, y: py0 + 2, w: 134, h: 18 },
      { x: px0 + pw - 104, y: py0 + ph - 20, w: 100, h: 18 },
      { x: px0 + 4, y: py0 + ph - 20, w: 112, h: 18 },
    ];

    const labelInputs = [];
    const activeIds = [];
    const drawOrder = data.speakerItems
      .slice()
      .sort((a, b) => Number(a.focused) - Number(b.focused) || a.impactScore - b.impactScore);

    for (let i = 0; i < drawOrder.length; i++) {
      const it = drawOrder[i];
      const gx = U.clamp(sx(it.deltaL2), px0 + 8, px0 + pw - 8);
      const gy = U.clamp(sy(it.deltaK), py0 + 8, py0 + ph - 8);
      const eid = "spk:" + it.sid;
      activeIds.push(eid);
      obstacles.push({ x: gx - 11, y: gy - 11, w: 22, h: 22 });

      const lblText =
        data.speakerItems.length <= 9
          ? U.trunc(it.shortName, 11) + " (" + signedFmt(it.deltaL2, 2) + ")"
          : U.trunc(it.shortName, 10);
      const lblW = Math.ceil(U.approxTextWidth(lblText, 8.6, false) + 10);
      labelInputs.push({
        item: it,
        text: lblText,
        ax: gx,
        ay: gy,
        w: lblW,
        h: 16,
        priority: (it.focused ? 100 : 0) + (it.isOrthogonal ? 20 : 0) + it.impactScore * 10,
      });

      const cKey = [T.name, it.quadColor, it.glyphRole, it.focused ? 1 : 0, it.dimmed ? 1 : 0].join(":");
      panel.syncEntity(eid, { x: gx, y: gy, contentKey: cKey }, (g) => {
        const wrap = el(g, "g", {
          opacity: it.dimmed ? 0.24 : 1,
        });
        if (it.focused) {
          el(wrap, "circle", {
            cx: 0,
            cy: 0,
            r: 13.5,
            fill: "none",
            stroke: it.quadColor,
            "stroke-width": 1.35,
            "stroke-dasharray": "2.5 2",
          });
        }
        Glyphs.drawVoiceGlyph(wrap, {
          cx: 0,
          cy: 0,
          role: it.glyphRole,
          isProcedural: it.isProcedural,
          anchoringNorm: it.prof.anchoringNorm != null ? it.prof.anchoringNorm : 0.45,
          uptakeNorm: it.prof.uptakeNorm != null ? it.prof.uptakeNorm : 0.42,
          active: it.activityRatio > 0,
          r2: null,
          lowConfidence: false,
          baseRadius: it.focused ? 6.2 : 5.4,
          color: it.quadColor,
          entityId: it.sid,
          onClick: data.onFocusSpeaker
            ? (e) => data.onFocusSpeaker(it.sid, !!(e && e.shiftKey))
            : null,
        });
      });
    }

    const solved = Glyphs.solveBoxLabels(
      labelInputs,
      { x: px0 + 4, y: py0 + 20, w: pw - 8, h: Math.max(40, ph - 38) },
      obstacles
    );

    panel.appendInk("keystone-labels", (slot) => {
      for (let i = 0; i < solved.length; i++) {
        const s = solved[i];
        const it = s.item;
        const b = s.box;
        const cx = b.x + b.w / 2;
        const cy = b.y + b.h / 2;
        const dist = Math.hypot(cx - s.ax, cy - s.ay);
        const edgeX = U.clamp(s.ax, b.x + 2, b.x + b.w - 2);
        const edgeY = U.clamp(s.ay, b.y + 2, b.y + b.h - 2);
        const op = it.dimmed ? 0.25 : 1;
        const lg = el(slot, "g", { opacity: op });
        if (dist > 14) {
          Glyphs.curvedLeader(lg, s.ax, s.ay, edgeX, edgeY, it.quadColor);
        }
        el(lg, "rect", {
          x: U.r2(b.x),
          y: U.r2(b.y),
          width: U.r2(b.w),
          height: U.r2(b.h),
          rx: 2,
          fill: T.paper,
          "fill-opacity": 0.9,
          stroke: it.focused ? it.quadColor : T.ruleSoft,
          "stroke-width": it.focused ? 1.0 : 0.65,
        });
        const tAttrs = {
          x: U.r2(b.x + b.w / 2),
          y: U.r2(b.y + b.h / 2),
          dy: "0.34em",
          "text-anchor": "middle",
          fill: it.focused ? T.inkStrong : T.ink,
          "font-family": T.fontSans,
          "font-size": 8.5,
          "font-weight": it.focused || it.isOrthogonal ? 700 : 600,
        };
        if (data.onFocusSpeaker) {
          tAttrs.className = "k-hit";
          tAttrs.onClick = (e) => data.onFocusSpeaker(it.sid, !!(e && e.shiftKey));
        }
        el(lg, "text", tAttrs, s.text);
      }
    });

    panel.pruneEntities(activeIds);
  }

  function renderLeadLagMatrixPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || prepareLeverageData(bundle, state);
    const w = Math.max(260, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 560));
    const h = Math.max(220, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 520));
    const padX = cfg.inBroadsheet ? 0 : 12;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(200, w - padX * 2);
    const innerH = Math.max(180, h - padY * 2);
    const isPaper = T.name === "paper";

    const nMat = data.matrix.length;
    const ordered = data.orderIndices.filter((i) => i >= 0 && i < nMat);
    const keepIdx = ordered.slice(0, 14);
    const kMat = keepIdx.length;

    const showTable = innerH >= 310;
    const matAreaH = showTable ? Math.round(innerH * 0.6) : innerH;
    const tblY = padY + matAreaH + 10;
    const tblH = Math.max(80, padY + innerH - tblY);

    panel.mountFrame("leadlag:" + T.name + ":" + U.r2(w) + "x" + U.r2(h), (frame) => {
      if (kMat < 2) {
        el(
          frame,
          "text",
          {
            x: U.r2(w / 2),
            y: U.r2(h / 2),
            "text-anchor": "middle",
            fill: T.inkMuted,
            "font-family": T.fontSans,
            "font-size": 11.5,
          },
          "Insufficient speakers for directed adoption matrix"
        );
        return;
      }
      if (showTable) {
        el(frame, "line", {
          x1: U.r2(innerX),
          y1: U.r2(tblY - 5),
          x2: U.r2(innerX + innerW),
          y2: U.r2(tblY - 5),
          stroke: T.rule,
          "stroke-width": 0.85,
        });
      }
    });

    panel.clearInk();
    panel.pruneEntities([]);
    if (kMat < 2) return;

    panel.appendInk("leadlag-body", (slot) => {
      const rowLabelW = Math.min(88, Math.max(62, Math.round(innerW * 0.16)));
      const colLabelH = Math.min(54, Math.max(40, Math.round(matAreaH * 0.19)));
      const cbarW = 52;
      const maxGridW = Math.max(90, innerW - rowLabelW - cbarW - 18);
      const maxGridH = Math.max(80, matAreaH - colLabelH - 12);
      const cell = Math.max(12, Math.min(30, Math.floor(Math.min(maxGridW, maxGridH) / kMat)));
      const gridW = cell * kMat;
      const gridH = cell * kMat;
      const gridX = innerX + rowLabelW + Math.max(0, Math.floor((maxGridW - gridW) * 0.35));
      const gridY = padY + colLabelH + Math.max(2, Math.floor((maxGridH - gridH) * 0.35));
      const cellFs = Math.max(6.8, Math.min(8.8, cell * 0.35));

      el(
        slot,
        "text",
        {
          x: U.r2(innerX),
          y: U.r2(padY + 11),
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.8,
          "font-weight": 700,
          "letter-spacing": "0.07em",
        },
        "ROW LEADS → COL ADOPTS"
      );

      for (let r = 0; r < kMat; r++) {
        const oi = keepIdx[r];
        const nm = U.trunc(data.shortNames[oi] || "S" + oi, 10);
        const isFoc = data.focusSet.has(oi);
        const clickAttrs = data.onFocusSpeaker
          ? {
              className: "k-hit",
              onClick: (e) => data.onFocusSpeaker(oi, !!(e && e.shiftKey)),
            }
          : {};

        el(
          slot,
          "text",
          Object.assign(
            {
              x: U.r2(gridX - 6),
              y: U.r2(gridY + r * cell + cell / 2),
              dy: "0.34em",
              "text-anchor": "end",
              fill: isFoc ? T.indigo : T.ink,
              "font-family": T.fontSans,
              "font-size": kMat > 10 ? 7.8 : 8.6,
              "font-weight": isFoc ? 700 : 600,
            },
            clickAttrs
          ),
          nm
        );

        const cxHead = gridX + r * cell + cell / 2;
        const cyHead = gridY - 5;
        el(
          slot,
          "text",
          Object.assign(
            {
              x: U.r2(cxHead),
              y: U.r2(cyHead),
              "text-anchor": "start",
              transform: "rotate(-38 " + U.r2(cxHead) + " " + U.r2(cyHead) + ")",
              fill: isFoc ? T.indigo : T.inkMuted,
              "font-family": T.fontSans,
              "font-size": kMat > 10 ? 7.6 : 8.4,
              "font-weight": isFoc ? 700 : 500,
            },
            clickAttrs
          ),
          U.trunc(nm, 9)
        );

        for (let c = 0; c < kMat; c++) {
          const oj = keepIdx[c];
          const xCell = gridX + c * cell;
          const yCell = gridY + r * cell;
          if (r === c) {
            el(slot, "rect", {
              x: U.r2(xCell + 0.4),
              y: U.r2(yCell + 0.4),
              width: U.r2(cell - 0.8),
              height: U.r2(cell - 0.8),
              fill: T.strataWarm,
              stroke: T.ruleSoft,
              "stroke-width": 0.5,
            });
            el(slot, "circle", {
              cx: U.r2(xCell + cell / 2),
              cy: U.r2(yCell + cell / 2),
              r: 1.2,
              fill: T.stone,
            });
            continue;
          }
          const val = U.safeNum(data.matrix[oi] && data.matrix[oi][oj], 0);
          const col = transferHeatColor(val, T);
          const focCell = isFoc || data.focusSet.has(oj);
          el(slot, "rect", {
            x: U.r2(xCell + 0.4),
            y: U.r2(yCell + 0.4),
            width: U.r2(cell - 0.8),
            height: U.r2(cell - 0.8),
            fill: col,
            stroke: focCell ? T.inkStrong : T.paper,
            "stroke-opacity": focCell ? 0.72 : 0.65,
            "stroke-width": focCell ? 0.95 : 0.5,
          });
          if (kMat <= 14 && cell >= 14 && val >= 0.05) {
            const lum = relativeLuminance(col);
            const ink = isPaper
              ? lum < 0.36
                ? T.onAccent
                : T.inkStrong
              : lum > 0.36
                ? T.onAccent
                : T.inkStrong;
            const txt = val >= 0.995 ? "1.0" : val.toFixed(2).replace(/^0/, "");
            el(
              slot,
              "text",
              {
                x: U.r2(xCell + cell / 2),
                y: U.r2(yCell + cell / 2),
                dy: "0.34em",
                "text-anchor": "middle",
                fill: ink,
                "font-family": T.fontMono,
                "font-size": U.r2(cellFs),
                "font-weight": val >= 0.6 ? 700 : 500,
              },
              txt
            );
          }
        }
      }

      const cbX = gridX + gridW + 12;
      const cbY = gridY;
      const cbH = gridH;
      const gradId = "klens-lev-cbar-" + (cfg.inBroadsheet ? "main" : "single");
      const defs = el(slot, "defs", {});
      const lg = el(defs, "linearGradient", {
        id: gradId,
        x1: "0%",
        y1: "0%",
        x2: "0%",
        y2: "100%",
      });
      el(lg, "stop", { offset: "0%", "stop-color": T.viridian });
      el(lg, "stop", { offset: "45%", "stop-color": T.indigo });
      el(lg, "stop", { offset: "100%", "stop-color": isPaper ? T.heatMid : T.strataWarm });

      el(slot, "rect", {
        x: U.r2(cbX),
        y: U.r2(cbY),
        width: 8,
        height: U.r2(cbH),
        fill: "url(#" + gradId + ")",
        stroke: T.rule,
        "stroke-width": 0.7,
      });
      el(
        slot,
        "text",
        {
          x: U.r2(cbX + 12),
          y: U.r2(cbY + 6),
          fill: T.viridian,
          "font-family": T.fontMono,
          "font-size": 7.7,
          "font-weight": 700,
        },
        "1.0"
      );
      el(
        slot,
        "text",
        {
          x: U.r2(cbX + 12),
          y: U.r2(cbY + cbH / 2),
          dy: "0.34em",
          fill: T.inkFaint,
          "font-family": T.fontMono,
          "font-size": 7.5,
        },
        "0.5"
      );
      el(
        slot,
        "text",
        {
          x: U.r2(cbX + 12),
          y: U.r2(cbY + cbH - 1),
          fill: T.inkFaint,
          "font-family": T.fontMono,
          "font-size": 7.5,
        },
        "0.0"
      );
      if (data.rawMax > 0) {
        el(
          slot,
          "text",
          {
            x: U.r2(cbX),
            y: U.r2(cbY + cbH + 12),
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.3,
          },
          "raw " + U.fmt(data.rawMax, 2)
        );
      }

      if (showTable) {
        el(slot, "line", {
          x1: U.r2(innerX),
          y1: U.r2(tblY),
          x2: U.r2(innerX + innerW),
          y2: U.r2(tblY),
          stroke: T.indigo,
          "stroke-width": 1.6,
        });
        el(
          slot,
          "text",
          {
            x: U.r2(innerX),
            y: U.r2(tblY + 14),
            fill: T.indigo,
            "font-family": T.fontMono,
            "font-size": 8.2,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "TOP FRAMING TRANSFERS (SOURCE → TARGET)"
        );
        el(
          slot,
          "text",
          {
            x: U.r2(innerX + innerW),
            y: U.r2(tblY + 14),
            "text-anchor": "end",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.8,
          },
          "NORM L_ij"
        );
        el(slot, "line", {
          x1: U.r2(innerX),
          y1: U.r2(tblY + 20),
          x2: U.r2(innerX + innerW),
          y2: U.r2(tblY + 20),
          stroke: T.rule,
          "stroke-width": 0.7,
        });

        const maxRows = Math.max(3, Math.min(5, Math.floor((tblH - 22) / 26)));
        const edges = data.topEdges.slice(0, maxRows);
        if (!edges.length) {
          el(
            slot,
            "text",
            {
              x: U.r2(innerX),
              y: U.r2(tblY + 46),
              fill: T.inkMuted,
              "font-family": T.fontSans,
              "font-size": 9.5,
            },
            "No directed vocabulary adoption edges detected"
          );
        } else {
          const rowStart = tblY + 22;
          const rowH = (tblH - 24) / edges.length;
          const pairColW = Math.min(168, Math.round(innerW * 0.34));
          const scoreColW = 68;
          const termColX = innerX + pairColW + 8;
          const termColW = Math.max(80, innerW - pairColW - scoreColW - 14);
          const termChars = Math.max(14, Math.floor(termColW / 5.2));

          for (let i = 0; i < edges.length; i++) {
            const ed = edges[i];
            const ry = rowStart + i * rowH;
            const cyRow = ry + rowH * 0.5;
            if (i > 0) {
              el(slot, "line", {
                x1: U.r2(innerX),
                y1: U.r2(ry),
                x2: U.r2(innerX + innerW),
                y2: U.r2(ry),
                stroke: T.ruleSoft,
                "stroke-width": 0.65,
              });
            }
            const srcObj = data.speakerByName.get(String(ed.from_speaker || ed.from_short || ""));
            const srcId = srcObj ? srcObj.sid : null;
            const dimRow = data.focusSet.size > 0 && srcId != null && !data.focusSet.has(srcId);
            const rowG = el(slot, "g", {
              opacity: dimRow ? 0.32 : 1,
              className: data.onFocusSpeaker && srcId != null ? "k-hit" : null,
              onClick:
                data.onFocusSpeaker && srcId != null
                  ? (e) => data.onFocusSpeaker(srcId, !!(e && e.shiftKey))
                  : null,
            });
            const pairStr =
              U.trunc(ed.from_short || ed.from_speaker || "—", 9) +
              " → " +
              U.trunc(ed.to_short || ed.to_speaker || "—", 9);
            el(
              rowG,
              "text",
              {
                x: U.r2(innerX + 2),
                y: U.r2(cyRow),
                dy: "0.34em",
                fill: T.inkStrong,
                "font-family": T.fontSans,
                "font-size": 9.3,
                "font-weight": 600,
              },
              pairStr
            );

            const terms = Array.isArray(ed.terms) ? ed.terms.slice(0, 3).join(" · ") : "—";
            el(
              rowG,
              "text",
              {
                x: U.r2(termColX),
                y: U.r2(cyRow),
                dy: "0.34em",
                fill: T.inkMuted,
                "font-family": T.fontMono,
                "font-size": 8.1,
              },
              U.trunc(terms || "—", termChars)
            );

            const sc = U.clamp(U.safeNum(ed.score, 0), 0, 1);
            const barMaxW = 30;
            const barX = innerX + innerW - scoreColW;
            el(rowG, "rect", {
              x: U.r2(barX),
              y: U.r2(cyRow - 2.6),
              width: barMaxW,
              height: 5.2,
              fill: T.ruleSoft,
            });
            el(rowG, "rect", {
              x: U.r2(barX),
              y: U.r2(cyRow - 2.6),
              width: U.r2(barMaxW * sc),
              height: 5.2,
              fill: sc >= 0.7 ? T.viridian : T.indigo,
            });
            el(
              rowG,
              "text",
              {
                x: U.r2(innerX + innerW - 2),
                y: U.r2(cyRow),
                dy: "0.34em",
                "text-anchor": "end",
                fill: sc >= 0.7 ? T.viridian : T.indigo,
                "font-family": T.fontMono,
                "font-size": 8.8,
                "font-weight": 700,
              },
              U.fmt(sc, 2)
            );
          }
        }
      }
    });
  }

  function renderImpactBarsPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || prepareLeverageData(bundle, state);
    const w = Math.max(320, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 1120));
    const h = Math.max(180, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 340));
    const padX = cfg.inBroadsheet ? 0 : 14;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(260, w - padX * 2);
    const innerH = Math.max(150, h - padY * 2);

    const colGap = 30;
    const halfW = (innerW - colGap) / 2;
    const leftX = innerX;
    const rightX = innerX + halfW + colGap;
    const divX = innerX + halfW + colGap / 2;

    panel.mountFrame("impact:" + T.name + ":" + U.r2(w) + "x" + U.r2(h), (frame) => {
      if (!data.speakerItems.length) {
        el(
          frame,
          "text",
          {
            x: U.r2(w / 2),
            y: U.r2(h / 2),
            "text-anchor": "middle",
            fill: T.inkMuted,
            "font-family": T.fontSans,
            "font-size": 11.5,
          },
          "No speaker leverage scores available"
        );
        return;
      }
      el(frame, "line", {
        x1: U.r2(divX),
        y1: U.r2(padY + 2),
        x2: U.r2(divX),
        y2: U.r2(padY + innerH - 6),
        stroke: T.rule,
        "stroke-width": 0.75,
      });
    });

    panel.clearInk();
    panel.pruneEntities([]);
    if (!data.speakerItems.length) return;

    const maxRows = Math.max(4, Math.min(10, Math.floor((innerH - 36) / 24)));

    const drawDivergingColumn = (slot, cx, cw, title, subtitle, rows, valKey, posCol, negCol, showRoleMeta) => {
      el(
        slot,
        "text",
        {
          x: U.r2(cx),
          y: U.r2(padY + 13),
          fill: T.inkStrong,
          "font-family": T.fontMono,
          "font-size": 8.4,
          "font-weight": 700,
          "letter-spacing": "0.08em",
        },
        title
      );
      el(
        slot,
        "text",
        {
          x: U.r2(cx + cw),
          y: U.r2(padY + 13),
          "text-anchor": "end",
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.9,
        },
        subtitle
      );
      el(slot, "line", {
        x1: U.r2(cx),
        y1: U.r2(padY + 20),
        x2: U.r2(cx + cw),
        y2: U.r2(padY + 20),
        stroke: T.rule,
        "stroke-width": 0.75,
      });

      const list = rows.slice(0, maxRows);
      const maxAbs = Math.max(
        0.05,
        ...list.map((r) => Math.abs(U.safeNum(r[valKey], 0)))
      );
      const nameW = Math.min(126, Math.round(cw * 0.25));
      const valW = showRoleMeta ? 132 : 66;
      const barX = cx + nameW + 6;
      const barW = Math.max(70, cw - nameW - valW - 14);
      const zeroX = barX + barW / 2;
      const rowTop = padY + 25;
      const rowH = (innerH - 30) / Math.max(1, list.length);
      const barH = Math.min(12, Math.max(7, rowH * 0.44));

      el(slot, "line", {
        x1: U.r2(zeroX),
        y1: U.r2(rowTop - 2),
        x2: U.r2(zeroX),
        y2: U.r2(rowTop + rowH * list.length - 2),
        stroke: T.inkMuted,
        "stroke-width": 0.85,
        "stroke-dasharray": "2.5 2.5",
      });

      for (let i = 0; i < list.length; i++) {
        const it = list[i];
        const ry = rowTop + i * rowH;
        const cyRow = ry + rowH / 2;
        if (i > 0) {
          el(slot, "line", {
            x1: U.r2(cx),
            y1: U.r2(ry),
            x2: U.r2(cx + cw),
            y2: U.r2(ry),
            stroke: T.ruleSoft,
            "stroke-width": 0.55,
          });
        }
        const rg = el(slot, "g", {
          opacity: it.dimmed ? 0.26 : 1,
          className: data.onFocusSpeaker ? "k-hit" : null,
          onClick: data.onFocusSpeaker
            ? (e) => data.onFocusSpeaker(it.sid, !!(e && e.shiftKey))
            : null,
        });

        Glyphs.drawVoiceGlyph(rg, {
          cx: cx + 9,
          cy: cyRow,
          role: it.glyphRole,
          isProcedural: it.isProcedural,
          anchoringNorm: it.prof.anchoringNorm != null ? it.prof.anchoringNorm : 0.45,
          uptakeNorm: 0.22,
          active: it.activityRatio > 0,
          baseRadius: 4.0,
          color: it.quadColor,
          showArc: false,
          showAura: false,
        });

        el(
          rg,
          "text",
          {
            x: U.r2(cx + 21),
            y: U.r2(cyRow),
            dy: "0.34em",
            fill: it.focused ? T.indigo : T.inkStrong,
            "font-family": T.fontSans,
            "font-size": 9.3,
            "font-weight": it.focused ? 700 : 600,
          },
          U.trunc(it.shortName, 12)
        );

        const val = U.safeNum(it[valKey], 0);
        const frac = U.clamp(Math.abs(val) / maxAbs, 0, 1);
        const bw = frac * (barW / 2 - 2);
        const bCol = val >= 0 ? posCol : negCol;
        el(rg, "rect", {
          x: U.r2(val >= 0 ? zeroX : zeroX - bw),
          y: U.r2(cyRow - barH / 2),
          width: U.r2(Math.max(1.2, bw)),
          height: U.r2(barH),
          fill: bCol,
          "fill-opacity": it.focused ? 0.95 : 0.82,
        });

        if (showRoleMeta) {
          el(
            rg,
            "text",
            {
              x: U.r2(cx + cw - 72),
              y: U.r2(cyRow),
              dy: "0.34em",
              "text-anchor": "end",
              fill: bCol,
              "font-family": T.fontMono,
              "font-size": 8.8,
              "font-weight": 700,
            },
            signedFmt(val, 2)
          );
          el(
            rg,
            "text",
            {
              x: U.r2(cx + cw),
              y: U.r2(cyRow),
              dy: "0.34em",
              "text-anchor": "end",
              fill: it.quadColor,
              "font-family": T.fontMono,
              "font-size": 7.8,
              "font-weight": 700,
            },
            quadrantTag(it.quadrant).toUpperCase()
          );
        } else {
          el(
            rg,
            "text",
            {
              x: U.r2(cx + cw),
              y: U.r2(cyRow),
              dy: "0.34em",
              "text-anchor": "end",
              fill: bCol,
              "font-family": T.fontMono,
              "font-size": 8.9,
              "font-weight": 700,
            },
            signedFmt(val, 3)
          );
        }
      }
    };

    const byLead = data.speakerItems.slice().sort((a, b) => b.netLead - a.netLead);
    const byDeltaK = data.speakerItems.slice().sort((a, b) => b.deltaK - a.deltaK);

    panel.appendInk("impact-columns", (slot) => {
      drawDivergingColumn(
        slot,
        leftX,
        halfW,
        "NET FRAMING LEAD (OUT − IN)",
        "−Adopter · +Agenda Setter",
        byLead,
        "netLead",
        T.indigo,
        T.terracotta,
        false
      );
      drawDivergingColumn(
        slot,
        rightX,
        halfW,
        "COUNTERFACTUAL LOO ΔK* (K* FULL − LOO)",
        "−Redundant · +Adds Diversity",
        byDeltaK,
        "deltaK",
        T.viridian,
        T.terracotta,
        true
      );
    });
  }

  function renderCore(bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const st = state || {};
    const requestedCompact = String(cfg.density || "").trim().toLowerCase() === "compact";
    const requestedDossier = String(cfg.density || "").trim().toLowerCase() === "dossier";
    const width = Math.max(320, U.safeNum(cfg.width, 1200));
    const defaultH = requestedDossier ? 1080 : 760;
    const height = Math.max(240, U.safeNum(cfg.height, defaultH));
    const isDossier = requestedDossier || (!requestedCompact && height >= 940);
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "leverage" });

    if (T.paper && T.paper !== T.bg) {
      el(svg, "rect", {
        x: 0,
        y: 0,
        width: U.r2(width),
        height: U.r2(height),
        fill: T.paper,
      });
    }

    const data = prepareLeverageData(bundle, st);
    const m = width >= 960 ? 40 : 22;
    const cw = width - m * 2;
    const dispute = String(data.meta.center_of_disagreement || "").trim();
    const titleBase = String(data.meta.title || "Deliberation").trim();
    const subtitle = dispute
      ? "Dispute Axis: " + dispute + "  —  " + U.trunc(titleBase, 38)
      : titleBase + "  ·  Counterfactual Leave-One-Out & Directed Lead-Lag Framing";

    const l2Accent =
      data.baseL2 == null
        ? T.indigo
        : data.baseL2 >= 1.0
          ? T.terracotta
          : data.baseL2 >= 0.85
            ? T.ochre
            : T.viridian;

    const kpis = [
      {
        label: "BASE |λ₂|",
        value: data.baseL2 != null ? U.fmt(data.baseL2, 3) : "—",
        accent: l2Accent,
        valueColor: l2Accent,
      },
      {
        label: "CHANNELS K*",
        value: U.fmt(data.baseKStar, 2),
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "HOLDOUTS",
        value: String(data.holdouts),
        accent: T.ochre,
        valueColor: data.holdouts > 0 ? T.ochre : T.inkStrong,
      },
      {
        label: "STABILIZERS",
        value: String(data.stabilizers),
        accent: T.viridian,
        valueColor: data.stabilizers > 0 ? T.viridian : T.inkStrong,
      },
      {
        label: "TOP TRANSFER",
        value: formatCompactTransferKpi(data.topEdges[0]),
        accent: T.aubergine,
        valueColor: T.inkStrong,
      },
    ];

    const domainTag = String(data.meta.domain || "DELIBERATION").toUpperCase();
    const mastBottom = Glyphs.drawMasthead(svg, width, {
      margin: m,
      plateId: "PLATE XI",
      domainTag: domainTag + " · SPECTRAL LEVERAGE",
      title: "Spectral Leverage & Counterfactual Keystone Map",
      subtitle,
      metaRight: "N=" + data.speakerItems.length + " · LOO ABLATION & LEAD-LAG",
      kpis,
      kpiCellWidth: width >= 1140 ? 104 : 88,
    });

    const colophonReserve = 40;
    const topY = mastBottom + 12;
    const availH = Math.max(200, height - topY - colophonReserve);

    const colGap = 28;
    const leftW = Math.round((cw - colGap) * 0.525);
    const rightW = cw - colGap - leftW;
    const leftX = m;
    const rightX = leftX + leftW + colGap;
    const divX = leftX + leftW + colGap / 2;
    const topAreaH = isDossier ? Math.round(availH * 0.6) : availH;

    el(svg, "line", {
      x1: U.r2(divX),
      y1: U.r2(topY + 6),
      x2: U.r2(divX),
      y2: U.r2(topY + topAreaH - 6),
      stroke: T.rule,
      "stroke-width": 0.75,
    });

    const aNote = data.looSkipped ? "LOO skipped (N ≤ 2)" : "LOO Δ|λ₂| vs. ΔK*";
    const topA = Glyphs.drawSectionHeader(
      svg,
      leftX,
      topY,
      leftW,
      "A",
      "Counterfactual Keystone Map",
      aNote
    );
    const panelA = PanelEngine.createLayeredPanel(svg, {
      id: "leverage-keystone",
      x: leftX,
      y: topA,
      width: leftW,
      height: Math.max(180, topY + topAreaH - topA),
    });
    renderKeystoneQuadrantPanel(panelA, bundle, st, { prepared: data, inBroadsheet: true });

    const bNote =
      data.matrix.length +
      "×" +
      data.matrix.length +
      " L_ij · Top " +
      Math.min(5, data.topEdges.length) +
      " transfers";
    const topB = Glyphs.drawSectionHeader(
      svg,
      rightX,
      topY,
      rightW,
      "B",
      "Vocabulary Adoption Matrix",
      bNote
    );
    const panelB = PanelEngine.createLayeredPanel(svg, {
      id: "leverage-lead-lag",
      x: rightX,
      y: topB,
      width: rightW,
      height: Math.max(180, topY + topAreaH - topB),
    });
    renderLeadLagMatrixPanel(panelB, bundle, st, { prepared: data, inBroadsheet: true });

    if (isDossier) {
      const cGap = 14;
      const cTop = topY + topAreaH + cGap;
      const topC = Glyphs.drawSectionHeader(
        svg,
        leftX,
        cTop,
        cw,
        "C",
        "Ranked Net Framing Lead & Counterfactual Channel Impact",
        "Ranked by Out − In Lead & LOO ΔK* · Voice Glyph Role Key"
      );
      const panelC = PanelEngine.createLayeredPanel(svg, {
        id: "leverage-impact-bars",
        x: leftX,
        y: topC,
        width: cw,
        height: Math.max(140, height - colophonReserve - topC),
      });
      renderImpactBarsPanel(panelC, bundle, st, { prepared: data, inBroadsheet: true });
    }

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "PROVENANCE: Leave-One-Out Koopman spectral leverage Δ|λ₂| · Effective channel diversity ΔK* = K*_full − K*_LOO · Directed lead-lag L_ij",
      "KLENS ARCHIVAL OBSERVATORY · PLATE XI"
    );

    return svg;
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    if (cfg.theme) {
      return Svg.withTheme(cfg.theme, () => renderCore(bundle, state, cfg));
    }
    return renderCore(bundle, state, cfg);
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("leverage", "keystone_quadrant", renderKeystoneQuadrantPanel, {
      title: "Counterfactual Leave-One-Out Keystone Map",
      letter: "A",
      rightNote: "ΔK* vs. Δ|λ₂|",
      width: 640,
      height: 540,
    });
    Panels.register("leverage", "lead_lag_matrix", renderLeadLagMatrixPanel, {
      title: "Directed Vocabulary Adoption & Framing Transfers",
      letter: "B",
      rightNote: "L_ij MATRIX",
      width: 620,
      height: 540,
    });
    Panels.register("leverage", "impact_bars", renderImpactBarsPanel, {
      title: "Ranked Net Framing Lead & Counterfactual Impact",
      letter: "C",
      rightNote: "OUT−IN · LOO ΔK*",
      width: 1120,
      height: 360,
    });
  }

  return {
    render,
    renderKeystoneQuadrantPanel,
    renderLeadLagMatrixPanel,
    renderImpactBarsPanel,
  };
});
