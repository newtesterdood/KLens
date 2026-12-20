(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.evolution = mod;
  root.KLensLensEvolution = mod;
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

  function mineralColor(idx) {
    const pal =
      Array.isArray(T.mineralPalette) && T.mineralPalette.length ? T.mineralPalette : T.palette;
    return pal[Math.abs(idx || 0) % pal.length];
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
        ctx.text(U.trunc(message || "Insufficient temporal manifold data", 76), {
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

  function diamondPoints(cx, cy, r) {
    return (
      U.r2(cx) +
      "," +
      U.r2(cy - r) +
      " " +
      U.r2(cx + r) +
      "," +
      U.r2(cy) +
      " " +
      U.r2(cx) +
      "," +
      U.r2(cy + r) +
      " " +
      U.r2(cx - r) +
      "," +
      U.r2(cy)
    );
  }

  function convexHull2d(points) {
    const pts = (points || [])
      .filter((p) => p && Number.isFinite(p[0]) && Number.isFinite(p[1]))
      .map((p) => [p[0], p[1]])
      .sort((a, b) => (a[0] === b[0] ? a[1] - b[1] : a[0] - b[0]));
    if (pts.length <= 2) return pts;
    const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lower = [];
    for (let i = 0; i < pts.length; i++) {
      while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], pts[i]) <= 0) {
        lower.pop();
      }
      lower.push(pts[i]);
    }
    const upper = [];
    for (let i = pts.length - 1; i >= 0; i--) {
      while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], pts[i]) <= 0) {
        upper.pop();
      }
      upper.push(pts[i]);
    }
    upper.pop();
    lower.pop();
    return lower.concat(upper);
  }

  function paddedHullPoints(pts, padPx, bounds) {
    const hull = convexHull2d(pts);
    if (hull.length < 3) return null;
    let cx = 0;
    let cy = 0;
    for (let i = 0; i < hull.length; i++) {
      cx += hull[i][0];
      cy += hull[i][1];
    }
    cx /= hull.length;
    cy /= hull.length;
    const minX = bounds.x + 3;
    const maxX = bounds.x + bounds.w - 3;
    const minY = bounds.y + 3;
    const maxY = bounds.y + bounds.h - 3;
    return hull.map((p) => {
      const dx = p[0] - cx;
      const dy = p[1] - cy;
      const dist = Math.hypot(dx, dy) || 1;
      return [
        U.clamp(p[0] + (dx / dist) * padPx, minX, maxX),
        U.clamp(p[1] + (dy / dist) * padPx, minY, maxY),
      ];
    });
  }

  function drawHullWash(layer, ctx, screenPts, color, bounds, isPaper) {
    if (!Array.isArray(screenPts) || screenPts.length < 2) return;
    if (screenPts.length === 2) {
      const a = screenPts[0];
      const b = screenPts[1];
      const dist = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (dist < 2) {
        Svg.appendChild(
          layer,
          ctx.el("circle", {
            cx: U.r2(a[0]),
            cy: U.r2(a[1]),
            r: 12,
            fill: color,
            "fill-opacity": isPaper ? 0.09 : 0.14,
            stroke: color,
            "stroke-opacity": 0.28,
            "stroke-width": 0.75,
            "stroke-dasharray": "2.5 2",
          })
        );
        return;
      }
      const mx = (a[0] + b[0]) / 2;
      const my = (a[1] + b[1]) / 2;
      const ang = (Math.atan2(b[1] - a[1], b[0] - a[0]) * 180) / Math.PI;
      const rx = Math.min(bounds.w * 0.45, dist / 2 + 10);
      const ry = 10.5;
      Svg.appendChild(
        layer,
        ctx.el("ellipse", {
          cx: U.r2(mx),
          cy: U.r2(my),
          rx: U.r2(rx),
          ry: U.r2(ry),
          transform: "rotate(" + U.r2(ang) + " " + U.r2(mx) + " " + U.r2(my) + ")",
          fill: color,
          "fill-opacity": isPaper ? 0.08 : 0.13,
          stroke: color,
          "stroke-opacity": 0.28,
          "stroke-width": 0.75,
          "stroke-dasharray": "2.5 2",
        })
      );
      return;
    }
    const expanded = paddedHullPoints(screenPts, 10, bounds);
    if (!expanded || expanded.length < 3) {
      drawHullWash(layer, ctx, [screenPts[0], screenPts[screenPts.length - 1]], color, bounds, isPaper);
      return;
    }
    const poly = expanded.map((p) => U.r2(p[0]) + "," + U.r2(p[1])).join(" ");
    Svg.appendChild(
      layer,
      ctx.el("polygon", {
        points: poly,
        fill: color,
        "fill-opacity": isPaper ? 0.08 : 0.13,
        stroke: color,
        "stroke-opacity": 0.3,
        "stroke-width": 0.8,
        "stroke-dasharray": "2.5 2",
        "stroke-linejoin": "round",
      })
    );
  }

  function prepareEvolutionData(bundle, state) {
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const lenses = b.lenses || {};
    const pData = lenses.paths || {};
    const flowData = lenses.flow || {};
    const dynData = lenses.dynamics || {};
    const summary = dynData.summary || meta.summary || {};
    const roundsArr = Array.isArray(b.rounds) ? b.rounds : [];
    const speakersArr = Array.isArray(b.speakers) ? b.speakers : [];
    const speakerPaths = Array.isArray(pData.speaker_paths) ? pData.speaker_paths : [];
    const centroidPath = Array.isArray(pData.centroid_path) ? pData.centroid_path : [];
    const flowCols = Array.isArray(flowData.columns) ? flowData.columns : [];
    const kStarRaw = Array.isArray(pData.k_star_series)
      ? pData.k_star_series
      : Array.isArray(flowData.k_star_series)
        ? flowData.k_star_series
        : [];
    const poles = pData.axis_poles || dynData.axis_poles || meta.axis_poles || {};
    const varExp = Array.isArray(pData.var_explained)
      ? pData.var_explained
      : Array.isArray(meta.pc_variance_explained)
        ? meta.pc_variance_explained
        : [];

    const profMap =
      Glyphs && typeof Glyphs.buildSpeakerProfileMap === "function"
        ? Glyphs.buildSpeakerProfileMap(b)
        : new Map();
    const speakerById = new Map();
    for (let i = 0; i < speakersArr.length; i++) {
      const s = speakersArr[i];
      if (s && s.id != null) speakerById.set(Number(s.id), s);
    }

    const focusSet = U.normalizeFocus(st.focus);
    const time = U.resolveTime(b, st);
    const nR = Math.max(
      roundsArr.length,
      centroidPath.length,
      Array.isArray(pData.rounds) ? pData.rounds.length : 0
    );

    const pivotRoundIds = new Set();
    const dynPivots = Array.isArray(dynData.pivot_rounds)
      ? dynData.pivot_rounds
      : Array.isArray(summary.pivot_rounds)
        ? summary.pivot_rounds
        : [];
    for (let i = 0; i < dynPivots.length; i++) {
      const pv = Number(dynPivots[i]);
      if (Number.isFinite(pv)) pivotRoundIds.add(pv);
    }

    const orthoSpeakerId =
      pData.orthogonal_speaker_id != null
        ? Number(pData.orthogonal_speaker_id)
        : flowData.orthogonal_speaker_id != null
          ? Number(flowData.orthogonal_speaker_id)
          : null;

    const speakerMeta = [];
    const pathPointLookup = new Map();

    for (let idx = 0; idx < speakerPaths.length; idx++) {
      const sp = speakerPaths[idx] || {};
      const sid = sp.speaker_id != null ? Number(sp.speaker_id) : idx;
      const base = speakerById.get(sid) || {};
      const prof = profMap.get(sid) || {};
      const isProcedural = Boolean(prof.isProcedural);
      const isOrtho = Boolean(
        sp.is_orthogonal || (orthoSpeakerId != null && sid === orthoSpeakerId) || prof.isOrthogonal
      );
      const glyphRole = isProcedural
        ? "Procedural"
        : isOrtho && !isProcedural
          ? "Orthogonal"
          : prof.triadRole && prof.triadRole !== "Consensus"
            ? prof.triadRole
            : prof.role || base.base_triad_role || "Consensus";
      const roleCol =
        Glyphs && typeof Glyphs.roleColor === "function"
          ? Glyphs.roleColor(glyphRole, isProcedural)
          : mineralColor(idx);
      const color = isProcedural
        ? T.stone
        : isOrtho
          ? T.aubergine
          : String(glyphRole).toLowerCase().includes("contra")
            ? T.terracotta
            : String(glyphRole).toLowerCase().includes("out")
              ? T.ochre
              : prof.mineralColor || roleCol || mineralColor(idx);

      speakerMeta.push({
        sid,
        idx,
        name: String(sp.name || base.name || "Speaker " + idx),
        shortName: U.speakerName(
          { short_name: sp.short_name || base.short_name || prof.shortName, name: sp.name || base.name },
          14
        ),
        isProcedural,
        isOrtho,
        glyphRole,
        color,
        anchoringNorm: prof.anchoringNorm != null ? prof.anchoringNorm : 0.45,
        uptakeNorm: prof.uptakeNorm != null ? prof.uptakeNorm : 0.35,
        lowConfidence: Boolean(prof.lowConfidence),
        focused: focusSet.has(sid),
        dimmed: focusSet.size > 0 && !focusSet.has(sid),
      });

      const byRound = new Map();
      const pts = Array.isArray(sp.points) ? sp.points : [];
      for (let j = 0; j < pts.length; j++) {
        const pt = pts[j];
        if (!pt) continue;
        const ri = pt.round_index != null ? Number(pt.round_index) : j;
        byRound.set(ri, pt);
      }
      pathPointLookup.set(sid, byRound);
    }

    const allX = [];
    const allY = [];
    const roundModels = [];

    for (let t = 0; t < nR; t++) {
      const rObj = roundsArr[t] || {};
      const cObj = centroidPath[t] || {};
      const roundId =
        rObj.round_id != null
          ? Number(rObj.round_id)
          : cObj.round_id != null
            ? Number(cObj.round_id)
            : Array.isArray(pData.rounds) && pData.rounds[t] != null
              ? Number(pData.rounds[t])
              : t + 1;
      const spreadD =
        rObj.spread_D != null
          ? U.safeNum(rObj.spread_D, 0)
          : cObj.spread_D != null
            ? U.safeNum(cObj.spread_D, 0)
            : 0;
      const rateR =
        rObj.rate_r != null
          ? U.safeNum(rObj.rate_r, 0)
          : cObj.rate_r != null
            ? U.safeNum(cObj.rate_r, 0)
            : 0;
      const kStar =
        kStarRaw[t] != null
          ? U.safeNum(kStarRaw[t], 0)
          : rObj.k_star != null
            ? U.safeNum(rObj.k_star, 0)
            : null;
      const isPivot = Boolean(rObj.is_pivot || cObj.is_pivot || pivotRoundIds.has(roundId));
      const pivotAngle = U.safeNum(rObj.pivot_angle_deg, 0);

      const basinMap = new Map();
      if (Array.isArray(rObj.speaker_states)) {
        for (let i = 0; i < rObj.speaker_states.length; i++) {
          const ss = rObj.speaker_states[i];
          if (!ss || ss.speaker_id == null) continue;
          const bw = Array.isArray(ss.basin_weights) ? ss.basin_weights : [];
          let bestB = -1;
          let bestW = 0;
          for (let k = 0; k < bw.length; k++) {
            const wv = U.safeNum(bw[k], 0);
            if (wv > bestW) {
              bestW = wv;
              bestB = k;
            }
          }
          if (bestB >= 0) basinMap.set(Number(ss.speaker_id), bestB);
        }
      }

      const nodes = [];
      let sumX = 0;
      let sumY = 0;
      let spokenCount = 0;

      for (let i = 0; i < speakerMeta.length; i++) {
        const sm = speakerMeta[i];
        const ptMap = pathPointLookup.get(sm.sid);
        const pt = ptMap ? ptMap.get(t) : null;
        if (!pt || pt.present === false) continue;
        const x = Number(pt.x);
        const y = Number(pt.y);
        if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
        allX.push(x);
        allY.push(y);
        sumX += x;
        sumY += y;
        const spoken = pt.spoken !== false;
        if (spoken) spokenCount++;

        const prevPt = t > 0 && ptMap ? ptMap.get(t - 1) : null;
        const hasPrev =
          prevPt &&
          prevPt.present !== false &&
          Number.isFinite(Number(prevPt.x)) &&
          Number.isFinite(Number(prevPt.y));

        nodes.push({
          sm,
          sid: sm.sid,
          x,
          y,
          spoken,
          pull: U.safeNum(pt.pull, 0),
          prevX: hasPrev ? Number(prevPt.x) : null,
          prevY: hasPrev ? Number(prevPt.y) : null,
          basinId: basinMap.has(sm.sid) ? basinMap.get(sm.sid) : null,
        });
      }

      const cx =
        cObj.x != null && Number.isFinite(Number(cObj.x))
          ? Number(cObj.x)
          : nodes.length
            ? sumX / nodes.length
            : 0;
      const cy =
        cObj.y != null && Number.isFinite(Number(cObj.y))
          ? Number(cObj.y)
          : nodes.length
            ? sumY / nodes.length
            : 0;
      if (Number.isFinite(cx) && Number.isFinite(cy)) {
        allX.push(cx);
        allY.push(cy);
      }

      const colObj = flowCols.find((fc) => fc && Number(fc.round_index) === t) || flowCols[t] || null;
      const clusters = colObj && Array.isArray(colObj.clusters) ? colObj.clusters : [];

      roundModels.push({
        roundIdx: t,
        roundId,
        label: "R" + roundId,
        spreadD,
        rateR,
        kStar,
        isPivot,
        pivotAngle,
        cx,
        cy,
        nodes,
        spokenCount: rObj.active_count != null ? U.safeNum(rObj.active_count, spokenCount) : spokenCount,
        clusters,
      });
    }

    let minX = allX.length ? Math.min(...allX) : -1;
    let maxX = allX.length ? Math.max(...allX) : 1;
    let minY = allY.length ? Math.min(...allY) : -1;
    let maxY = allY.length ? Math.max(...allY) : 1;
    if (maxX - minX < 0.4) {
      const m = (minX + maxX) / 2;
      minX = m - 0.5;
      maxX = m + 0.5;
    }
    if (maxY - minY < 0.4) {
      const m = (minY + maxY) / 2;
      minY = m - 0.5;
      maxY = m + 0.5;
    }
    const padX = (maxX - minX) * 0.16;
    const padY = (maxY - minY) * 0.18;
    const axisBounds = {
      xMin: minX - padX,
      xMax: maxX + padX,
      yMin: minY - padY,
      yMax: maxY + padY,
    };

    let sampledIndices = [];
    if (nR <= 6) {
      for (let i = 0; i < nR; i++) sampledIndices.push(i);
    } else {
      const pivotCands = roundModels
        .filter((rm) => rm.isPivot && rm.roundIdx > 0 && rm.roundIdx < nR - 1)
        .sort((a, b) => {
          if (b.pivotAngle !== a.pivotAngle) return b.pivotAngle - a.pivotAngle;
          return Math.abs(b.rateR) - Math.abs(a.rateR);
        })
        .slice(0, 3)
        .map((rm) => rm.roundIdx);
      sampledIndices = U.sampleIndices(nR, 6, [0, nR - 1].concat(pivotCands));
    }

    const sampledSet = new Set(sampledIndices);
    const pivotCount = roundModels.filter((rm) => rm.isPivot).length;
    const initSpread =
      summary.initial_spread != null
        ? U.safeNum(summary.initial_spread, 0)
        : roundModels.length
          ? roundModels[0].spreadD
          : 0;
    const finalSpread =
      summary.final_spread != null
        ? U.safeNum(summary.final_spread, 0)
        : roundModels.length
          ? roundModels[roundModels.length - 1].spreadD
          : 0;
    const spreadRatio =
      summary.spread_ratio != null
        ? U.safeNum(summary.spread_ratio, 1)
        : summary.spread_ratio_final_to_init != null
          ? U.safeNum(summary.spread_ratio_final_to_init, 1)
          : initSpread > 1e-9
            ? finalSpread / initSpread
            : 1;

    const validK = roundModels
      .map((rm) => rm.kStar)
      .filter((v) => v != null && Number.isFinite(v));
    const k0 = validK.length ? validK[0] : null;
    const kEnd = validK.length ? validK[validK.length - 1] : null;

    const onFocusSpeaker = typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null;
    const selectRound =
      typeof st.onSeekRound === "function"
        ? st.onSeekRound
        : typeof st.onSelectRound === "function"
          ? st.onSelectRound
          : null;

    return {
      meta,
      summary,
      poles,
      pc1Pct: varExp[0] != null ? Math.round(U.safeNum(varExp[0], 0) * 100) : null,
      pc2Pct: varExp[1] != null ? Math.round(U.safeNum(varExp[1], 0) * 100) : null,
      speakerMeta,
      nSpeakers: Math.max(speakersArr.length, speakerMeta.length),
      nR,
      nowIdx: time.nowIdx,
      roundModels,
      sampledIndices,
      sampledSet,
      axisBounds,
      pivotCount,
      initSpread,
      finalSpread,
      spreadRatio,
      k0,
      kEnd,
      focusSet,
      onFocusSpeaker,
      selectRound,
    };
  }

  function drawLegendTile(parent, ctx, tileW, tileH, data, isDossier) {
    const isPaper = T.name === "paper";
    Svg.appendChild(
      parent,
      ctx.el("rect", {
        x: 0,
        y: 0,
        width: U.r2(tileW),
        height: U.r2(tileH),
        fill: T.strataWarm,
        "fill-opacity": isPaper ? 0.65 : 0.5,
        stroke: T.rule,
        "stroke-width": 0.75,
      })
    );
    Svg.appendChild(
      parent,
      ctx.el("line", {
        x1: 0,
        y1: 0.75,
        x2: U.r2(tileW),
        y2: 0.75,
        stroke: T.ruleHeavy,
        "stroke-opacity": 0.3,
        "stroke-width": 1.1,
      })
    );
    Svg.appendChild(
      parent,
      ctx.text("HOW TO READ · SHARED PC1 × PC2 SPACE", {
        x: 11,
        y: 16,
        className: "k-mono",
        "font-size": 7.8,
        "font-weight": "700",
        "letter-spacing": "0.09em",
        fill: T.inkMuted,
      })
    );
    Svg.appendChild(
      parent,
      ctx.el("line", {
        x1: 10,
        y1: 24,
        x2: U.r2(tileW - 10),
        y2: 24,
        stroke: T.rule,
        "stroke-width": 0.65,
      })
    );

    const fs = isDossier ? 8.6 : 7.8;
    const rowStep = isDossier ? 21 : 16.5;
    let curY = isDossier ? 40 : 35;

    const roles = [
      { role: "Consensus", label: "Active (solid)", active: true, col: T.viridian, isProc: false },
      { role: "Consensus", label: "SOM+ carry (hollow)", active: false, col: T.indigo, isProc: false },
      { role: "Orthogonal", label: "Orthogonal voice", active: true, col: T.aubergine, isProc: false },
      { role: "Procedural", label: "Procedural chair", active: true, col: T.stone, isProc: true },
    ];
    const colW = (tileW - 22) / 2;
    for (let i = 0; i < roles.length; i++) {
      const rItem = roles[i];
      const rx = 14 + (i % 2) * colW;
      const ry = curY + Math.floor(i / 2) * rowStep;
      if (Glyphs && typeof Glyphs.drawVoiceGlyph === "function") {
        Glyphs.drawVoiceGlyph(parent, {
          cx: rx + 4,
          cy: ry,
          role: rItem.role,
          isProcedural: rItem.isProc,
          active: rItem.active,
          baseRadius: isDossier ? 3.8 : 3.2,
          color: rItem.col,
          showArc: false,
          showAura: false,
        });
      }
      Svg.appendChild(
        parent,
        ctx.text(rItem.label, {
          x: U.r2(rx + 14),
          y: U.r2(ry),
          dy: "0.35em",
          className: "k-sans",
          "font-size": fs,
          fill: T.ink,
        })
      );
    }

    const midY = curY + 2 * rowStep + 4;
    Svg.appendChild(
      parent,
      ctx.el("polygon", {
        points: diamondPoints(18, midY, 4.4),
        fill: T.paper,
        stroke: T.indigo,
        "stroke-width": 1.35,
      })
    );
    Svg.appendChild(
      parent,
      ctx.text("Room centroid", {
        x: 28,
        y: U.r2(midY),
        dy: "0.35em",
        className: "k-sans",
        "font-size": fs,
        fill: T.ink,
      })
    );

    const trailX = 14 + colW;
    Svg.appendChild(
      parent,
      ctx.el("circle", {
        cx: U.r2(trailX + 1),
        cy: U.r2(midY),
        r: 2.0,
        fill: T.stone,
        "fill-opacity": 0.6,
      })
    );
    Svg.appendChild(
      parent,
      ctx.el("line", {
        x1: U.r2(trailX + 3),
        y1: U.r2(midY),
        x2: U.r2(trailX + 18),
        y2: U.r2(midY),
        stroke: T.indigo,
        "stroke-width": 1.2,
        "stroke-dasharray": "2.5 2",
      })
    );
    Svg.appendChild(
      parent,
      ctx.text("t−1 → t drift echo", {
        x: U.r2(trailX + 23),
        y: U.r2(midY),
        dy: "0.35em",
        className: "k-sans",
        "font-size": fs,
        fill: T.ink,
      })
    );

    const poleTop = midY + (isDossier ? 18 : 13);
    Svg.appendChild(
      parent,
      ctx.el("line", {
        x1: 10,
        y1: U.r2(poleTop),
        x2: U.r2(tileW - 10),
        y2: U.r2(poleTop),
        stroke: T.ruleSoft,
        "stroke-width": 0.7,
      })
    );

    const xNeg = data.poles.x_neg ? U.trunc(data.poles.x_neg, 24) : "PC1 −";
    const xPos = data.poles.x_pos ? U.trunc(data.poles.x_pos, 24) : "PC1 +";
    const zNeg = data.poles.z_neg ? U.trunc(data.poles.z_neg, 24) : "PC2 −";
    const zPos = data.poles.z_pos ? U.trunc(data.poles.z_pos, 24) : "PC2 +";
    const pc1Txt = "PC1" + (data.pc1Pct != null ? " (" + data.pc1Pct + "%)" : "");
    const pc2Txt = "PC2" + (data.pc2Pct != null ? " (" + data.pc2Pct + "%)" : "");
    const maxPoleChars = Math.max(24, Math.floor((tileW - 22) / ((isDossier ? 8.1 : 7.3) * 0.62)));

    Svg.appendChild(
      parent,
      ctx.text(U.trunc(pc1Txt + ": " + xNeg + "  ↔  " + xPos, maxPoleChars), {
        x: 11,
        y: U.r2(poleTop + (isDossier ? 16 : 13)),
        className: "k-mono",
        "font-size": isDossier ? 8.1 : 7.3,
        fill: T.inkMuted,
      })
    );
    Svg.appendChild(
      parent,
      ctx.text(U.trunc(pc2Txt + ": " + zNeg + "  ↕  " + zPos, maxPoleChars), {
        x: 11,
        y: U.r2(poleTop + (isDossier ? 32 : 26)),
        className: "k-mono",
        "font-size": isDossier ? 8.1 : 7.3,
        fill: T.inkMuted,
      })
    );
    if (tileH - (poleTop + 36) >= 16) {
      Svg.appendChild(
        parent,
        ctx.text("Identical axis scale across all frames · Click frame to inspect round", {
          x: 11,
          y: U.r2(tileH - 11),
          className: "k-sans",
          "font-size": isDossier ? 8.0 : 7.2,
          fill: T.inkFaint,
        })
      );
    }
  }

  function renderSmallMultiplesPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isDossier = cfg.isDossier != null ? Boolean(cfg.isDossier) : h >= 440;
    const isPaper = T.name === "paper";
    const data = cfg.data || prepareEvolutionData(bundle, state);

    if (!data.roundModels.length || !data.speakerMeta.length) {
      panel.mountFrame("evo-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No round-by-round opinion space coordinates available");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const tiles = data.sampledIndices.map((idx) => data.roundModels[idx]).filter(Boolean);
    const nTiles = tiles.length;
    const cols = nTiles <= 3 ? Math.max(1, nTiles) : nTiles === 4 ? 2 : 3;
    const rows = Math.ceil(nTiles / cols);
    const useLegendSlot = cols === 3 && rows === 2 && nTiles === 5;
    const showBottomKey = !useLegendSlot;
    const bottomKeyH = showBottomKey ? (isDossier ? 24 : 20) : 0;

    const pad = cfg.inBroadsheet ? 0 : 10;
    const innerW = Math.max(200, w - pad * 2);
    const innerH = Math.max(140, h - pad * 2 - bottomKeyH);
    const gapX = isDossier ? 14 : 10;
    const gapY = isDossier ? 12 : 9;
    const tileW = (innerW - gapX * (cols - 1)) / cols;
    const tileH = (innerH - gapY * (rows - 1)) / rows;

    panel.mountFrame(
      "evo-grid-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + nTiles + ":" + T.name,
      (frame) => {
        if (showBottomKey) {
          const ky = pad + innerH + 6;
          Svg.appendChild(
            frame,
            ctx.el("line", {
              x1: U.r2(pad),
              y1: U.r2(ky),
              x2: U.r2(pad + innerW),
              y2: U.r2(ky),
              stroke: T.ruleSoft,
              "stroke-width": 0.75,
            })
          );
          const cy = ky + (bottomKeyH - 6) * 0.55;
          let cx = pad + 6;
          const items = [
            { kind: "glyph", role: "Consensus", active: true, col: T.viridian, isProc: false, label: "Active" },
            { kind: "glyph", role: "Consensus", active: false, col: T.indigo, isProc: false, label: "SOM+ carry" },
            { kind: "glyph", role: "Orthogonal", active: true, col: T.aubergine, isProc: false, label: "Orthogonal" },
            { kind: "glyph", role: "Procedural", active: true, col: T.stone, isProc: true, label: "Chair" },
            { kind: "diamond", label: "Centroid" },
            { kind: "trail", label: "t−1 → t drift" },
          ];
          const kfs = isDossier ? 8.3 : 7.6;
          for (let i = 0; i < items.length; i++) {
            const it = items[i];
            if (it.kind === "glyph" && Glyphs && typeof Glyphs.drawVoiceGlyph === "function") {
              Glyphs.drawVoiceGlyph(frame, {
                cx: cx + 4,
                cy,
                role: it.role,
                isProcedural: it.isProc,
                active: it.active,
                baseRadius: 3.1,
                color: it.col,
                showArc: false,
                showAura: false,
              });
              cx += 13;
            } else if (it.kind === "diamond") {
              Svg.appendChild(
                frame,
                ctx.el("polygon", {
                  points: diamondPoints(cx + 4, cy, 3.8),
                  fill: T.paper,
                  stroke: T.indigo,
                  "stroke-width": 1.25,
                })
              );
              cx += 13;
            } else if (it.kind === "trail") {
              Svg.appendChild(
                frame,
                ctx.el("line", {
                  x1: U.r2(cx),
                  y1: U.r2(cy),
                  x2: U.r2(cx + 14),
                  y2: U.r2(cy),
                  stroke: T.indigo,
                  "stroke-width": 1.15,
                  "stroke-dasharray": "2.5 2",
                })
              );
              cx += 18;
            }
            Svg.appendChild(
              frame,
              ctx.text(it.label, {
                x: U.r2(cx),
                y: U.r2(cy),
                dy: "0.35em",
                className: "k-sans",
                "font-size": kfs,
                fill: T.inkMuted,
              })
            );
            cx += U.approxTextWidth(it.label, kfs, false) + 16;
          }

          const xPoles =
            data.poles.x_neg && data.poles.x_pos
              ? "PC1: " + U.trunc(data.poles.x_neg, 24) + " ↔ " + U.trunc(data.poles.x_pos, 24)
              : "";
          if (xPoles && pad + innerW - cx > 130) {
            Svg.appendChild(
              frame,
              ctx.text(xPoles, {
                x: U.r2(pad + innerW - 2),
                y: U.r2(cy),
                dy: "0.35em",
                "text-anchor": "end",
                className: "k-mono",
                "font-size": kfs - 0.3,
                fill: T.inkFaint,
              })
            );
          }
        }
      }
    );

    panel.clearInk();
    const activeIds = [];
    const ab = data.axisBounds;
    const headH = isDossier ? 24 : 21;
    const plotPadX = 12;
    const plotPadTop = 10;
    const plotPadBot = 12;

    for (let ti = 0; ti < tiles.length; ti++) {
      const rm = tiles[ti];
      const r = Math.floor(ti / cols);
      const c = ti % cols;
      const tx = pad + c * (tileW + gapX);
      const ty = pad + r * (tileH + gapY);
      const eid = "tile:r" + rm.roundIdx;
      activeIds.push(eid);

      const isNow = rm.roundIdx === data.nowIdx;
      const cKey =
        T.name +
        ":" +
        rm.roundIdx +
        ":" +
        (isNow ? 1 : 0) +
        ":" +
        data.focusSet.size +
        ":" +
        U.r2(tileW) +
        "x" +
        U.r2(tileH);

      panel.syncEntity(eid, { x: tx, y: ty, contentKey: cKey }, (g) => {
        const tileAttrs = data.selectRound
          ? { className: "k-hit", onClick: () => data.selectRound(rm.roundIdx) }
          : {};
        const rootG = ctx.el("g", tileAttrs);

        Svg.appendChild(
          rootG,
          ctx.el("rect", {
            x: 0,
            y: 0,
            width: U.r2(tileW),
            height: U.r2(tileH),
            fill: T.strata,
            stroke: isNow ? T.indigo : rm.isPivot ? T.ochre : T.rule,
            "stroke-opacity": isNow || rm.isPivot ? 0.85 : 1,
            "stroke-width": isNow ? 1.35 : rm.isPivot ? 1.0 : 0.75,
          })
        );

        if (rm.isPivot) {
          Svg.appendChild(
            rootG,
            ctx.el("rect", {
              x: 0.75,
              y: 0.75,
              width: U.r2(tileW - 1.5),
              height: U.r2(headH - 0.75),
              fill: T.ochreSoft,
              "fill-opacity": isPaper ? 0.65 : 0.42,
            })
          );
        }

        Svg.appendChild(
          rootG,
          ctx.el("line", {
            x1: 0,
            y1: 0.9,
            x2: U.r2(tileW),
            y2: 0.9,
            stroke: isNow ? T.indigo : rm.isPivot ? T.ochre : T.ruleHeavy,
            "stroke-opacity": isNow || rm.isPivot ? 0.95 : 0.28,
            "stroke-width": isNow || rm.isPivot ? 2.0 : 1.0,
          })
        );

        Svg.appendChild(
          rootG,
          ctx.el("line", {
            x1: 0,
            y1: U.r2(headH),
            x2: U.r2(tileW),
            y2: U.r2(headH),
            stroke: T.ruleSoft,
            "stroke-width": 0.7,
          })
        );

        const hMidY = headH * 0.54;
        const kStr = rm.kStar != null ? "K*=" + U.fmt(rm.kStar, 1) : "K*=—";
        const dStr = "D=" + U.fmt(rm.spreadD, 2);
        const hFs = isDossier ? 8.8 : 8.0;

        Svg.appendChild(
          rootG,
          ctx.text(rm.label, {
            x: 9,
            y: U.r2(hMidY),
            dy: "0.35em",
            className: "k-mono",
            "font-size": hFs + 0.5,
            "font-weight": "700",
            fill: isNow ? T.indigo : T.inkStrong,
          })
        );

        const rLblW = U.approxTextWidth(rm.label, hFs + 0.5, true);
        Svg.appendChild(
          rootG,
          ctx.text(" · " + kStr + " · " + dStr, {
            x: U.r2(9 + rLblW),
            y: U.r2(hMidY),
            dy: "0.35em",
            className: "k-mono",
            "font-size": hFs - 0.3,
            fill: T.inkMuted,
          })
        );

        if (rm.isPivot) {
          const pillW = 38;
          const pillH = 13.5;
          const pillX = tileW - pillW - 7;
          const pillY = (headH - pillH) / 2;
          Svg.appendChild(
            rootG,
            ctx.el("rect", {
              x: U.r2(pillX),
              y: U.r2(pillY),
              width: U.r2(pillW),
              height: U.r2(pillH),
              rx: 2,
              fill: T.ochreSoft,
              stroke: T.ochre,
              "stroke-width": 0.85,
            })
          );
          Svg.appendChild(
            rootG,
            ctx.text("PIVOT", {
              x: U.r2(pillX + pillW / 2),
              y: U.r2(pillY + pillH / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 7.0,
              "font-weight": "700",
              "letter-spacing": "0.06em",
              fill: T.ochre,
            })
          );
        } else {
          Svg.appendChild(
            rootG,
            ctx.text(rm.spokenCount + "/" + rm.nodes.length + " act", {
              x: U.r2(tileW - 8),
              y: U.r2(hMidY),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 7.4,
              fill: T.inkFaint,
            })
          );
        }

        const px = plotPadX;
        const py = headH + plotPadTop;
        const pw = Math.max(60, tileW - plotPadX * 2);
        const ph = Math.max(50, tileH - headH - plotPadTop - plotPadBot);
        const plotBounds = { x: px, y: py, w: pw, h: ph };

        const mapX = (vx) => px + ((vx - ab.xMin) / (ab.xMax - ab.xMin || 1)) * pw;
        const mapY = (vy) => py + ph - ((vy - ab.yMin) / (ab.yMax - ab.yMin || 1)) * ph;

        if (ab.xMin <= 0 && ab.xMax >= 0) {
          const zx = mapX(0);
          Svg.appendChild(
            rootG,
            ctx.el("line", {
              x1: U.r2(zx),
              y1: U.r2(py),
              x2: U.r2(zx),
              y2: U.r2(py + ph),
              stroke: T.ruleSoft,
              "stroke-width": 0.75,
              "stroke-dasharray": "2 2",
            })
          );
        }
        if (ab.yMin <= 0 && ab.yMax >= 0) {
          const zy = mapY(0);
          Svg.appendChild(
            rootG,
            ctx.el("line", {
              x1: U.r2(px),
              y1: U.r2(zy),
              x2: U.r2(px + pw),
              y2: U.r2(zy),
              stroke: T.ruleSoft,
              "stroke-width": 0.75,
              "stroke-dasharray": "2 2",
            })
          );
        }

        const nodeBySid = new Map();
        for (let i = 0; i < rm.nodes.length; i++) {
          const nd = rm.nodes[i];
          nodeBySid.set(nd.sid, {
            nd,
            sx: mapX(nd.x),
            sy: mapY(nd.y),
            psx: nd.prevX != null ? mapX(nd.prevX) : null,
            psy: nd.prevY != null ? mapY(nd.prevY) : null,
          });
        }

        let drewClusterHull = false;
        if (rm.clusters.length) {
          for (let ci = 0; ci < rm.clusters.length; ci++) {
            const cl = rm.clusters[ci];
            const ids = Array.isArray(cl.speaker_ids)
              ? cl.speaker_ids
              : Array.isArray(cl.members)
                ? cl.members
                : [];
            const pts = [];
            for (let j = 0; j < ids.length; j++) {
              const entry = nodeBySid.get(Number(ids[j]));
              if (entry) pts.push([entry.sx, entry.sy]);
            }
            if (pts.length >= 2) {
              const col = cl.is_orthogonal ? T.aubergine : mineralColor(ci);
              drawHullWash(rootG, ctx, pts, col, plotBounds, isPaper);
              drewClusterHull = true;
            }
          }
        }
        if (!drewClusterHull) {
          const byBasin = new Map();
          nodeBySid.forEach((entry) => {
            if (entry.nd.basinId == null) return;
            if (!byBasin.has(entry.nd.basinId)) byBasin.set(entry.nd.basinId, []);
            byBasin.get(entry.nd.basinId).push([entry.sx, entry.sy]);
          });
          byBasin.forEach((pts, bid) => {
            if (pts.length >= 2) {
              drawHullWash(rootG, ctx, pts, mineralColor(bid), plotBounds, isPaper);
            }
          });
        }

        nodeBySid.forEach((entry) => {
          if (entry.psx == null || entry.psy == null) return;
          const dist = Math.hypot(entry.sx - entry.psx, entry.sy - entry.psy);
          if (dist < 2.2) return;
          const op = entry.nd.sm.dimmed ? 0.1 : entry.nd.spoken ? 0.42 : 0.22;
          Svg.appendChild(
            rootG,
            ctx.el("line", {
              x1: U.r2(entry.psx),
              y1: U.r2(entry.psy),
              x2: U.r2(entry.sx),
              y2: U.r2(entry.sy),
              stroke: entry.nd.sm.color,
              "stroke-opacity": op,
              "stroke-width": 1.15,
              "stroke-dasharray": "2.4 2",
            })
          );
          Svg.appendChild(
            rootG,
            ctx.el("circle", {
              cx: U.r2(entry.psx),
              cy: U.r2(entry.psy),
              r: 1.7,
              fill: entry.nd.sm.color,
              "fill-opacity": op * 0.85,
            })
          );
        });

        const csx = mapX(rm.cx);
        const csy = mapY(rm.cy);
        Svg.appendChild(
          rootG,
          ctx.el("circle", {
            cx: U.r2(csx),
            cy: U.r2(csy),
            r: 8.5,
            fill: "none",
            stroke: T.indigo,
            "stroke-opacity": 0.22,
            "stroke-width": 0.8,
            "stroke-dasharray": "2 2",
          })
        );
        Svg.appendChild(
          rootG,
          ctx.el("polygon", {
            points: diamondPoints(csx, csy, 4.6),
            fill: T.paper,
            stroke: T.indigo,
            "stroke-width": 1.45,
          })
        );
        Svg.appendChild(
          rootG,
          ctx.el("circle", {
            cx: U.r2(csx),
            cy: U.r2(csy),
            r: 1.4,
            fill: T.indigo,
          })
        );

        const obstacles = [{ x: csx - 8, y: csy - 8, w: 16, h: 16 }];
        const scored = [];
        const glyphR = isDossier ? 4.3 : 3.5;

        nodeBySid.forEach((entry) => {
          const sm = entry.nd.sm;
          obstacles.push({
            x: entry.sx - glyphR - 3,
            y: entry.sy - glyphR - 3,
            w: (glyphR + 3) * 2,
            h: (glyphR + 3) * 2,
          });
          const distFromC = Math.hypot(entry.nd.x - rm.cx, entry.nd.y - rm.cy);
          const prio =
            (sm.focused ? 100 : 0) +
            (sm.isOrtho && !sm.isProcedural ? 40 : 0) +
            (entry.nd.spoken ? 20 : 0) +
            entry.nd.pull * 10 +
            distFromC * 2.5;
          scored.push({ entry, prio });

          const glyphWrap = ctx.el("g", { opacity: sm.dimmed ? 0.24 : 1 });
          if (Glyphs && typeof Glyphs.drawVoiceGlyph === "function") {
            Glyphs.drawVoiceGlyph(glyphWrap, {
              cx: entry.sx,
              cy: entry.sy,
              role: sm.glyphRole,
              isProcedural: sm.isProcedural,
              anchoringNorm: sm.anchoringNorm,
              uptakeNorm: sm.uptakeNorm,
              active: entry.nd.spoken,
              lowConfidence: false,
              baseRadius: glyphR,
              color: sm.color,
              showArc: isDossier && tileH >= 205,
              showAura: false,
              entityId: sm.sid,
              onClick: data.onFocusSpeaker
                ? (e) => {
                    if (e && typeof e.stopPropagation === "function") e.stopPropagation();
                    data.onFocusSpeaker(sm.sid, !!(e && e.shiftKey));
                  }
                : null,
            });
          } else {
            Svg.appendChild(
              glyphWrap,
              ctx.el("circle", {
                cx: U.r2(entry.sx),
                cy: U.r2(entry.sy),
                r: glyphR,
                fill: entry.nd.spoken ? sm.color : T.paper,
                stroke: sm.color,
                "stroke-width": 1.2,
              })
            );
          }
          Svg.appendChild(rootG, glyphWrap);
        });

        const maxCallouts = isDossier ? 4 : 3;
        scored.sort((a, b) => b.prio - a.prio);
        const lblFs = isDossier ? 8.1 : 7.4;
        const calloutInputs = scored.slice(0, maxCallouts).map((s) => {
          const nm = U.trunc(s.entry.nd.sm.shortName, 11);
          return {
            ax: s.entry.sx,
            ay: s.entry.sy,
            w: Math.ceil(U.approxTextWidth(nm, lblFs, false) + 6),
            h: lblFs + 4,
            priority: s.prio,
            text: nm,
            sm: s.entry.nd.sm,
          };
        });

        const placed =
          Glyphs && typeof Glyphs.solveBoxLabels === "function"
            ? Glyphs.solveBoxLabels(calloutInputs, plotBounds, obstacles)
            : [];

        for (let i = 0; i < placed.length; i++) {
          const pl = placed[i];
          const bx = pl.box;
          const cxBox = bx.x + bx.w / 2;
          const cyBox = bx.y + bx.h / 2;
          const dist = Math.hypot(cxBox - pl.ax, cyBox - pl.ay);
          const op = pl.sm.dimmed ? 0.28 : 1;
          const lblG = ctx.el("g", { opacity: op });
          if (dist > glyphR + 10 && Glyphs && typeof Glyphs.curvedLeader === "function") {
            const ex = U.clamp(pl.ax, bx.x + 2, bx.x + bx.w - 2);
            const ey = U.clamp(pl.ay, bx.y + 2, bx.y + bx.h - 2);
            Glyphs.curvedLeader(lblG, pl.ax, pl.ay, ex, ey, pl.sm.color);
          }
          Svg.appendChild(
            lblG,
            ctx.el("rect", {
              x: U.r2(bx.x),
              y: U.r2(bx.y),
              width: U.r2(bx.w),
              height: U.r2(bx.h),
              rx: 1.5,
              fill: T.paper,
              "fill-opacity": 0.88,
            })
          );
          Svg.appendChild(
            lblG,
            ctx.text(pl.text, {
              x: U.r2(bx.x + bx.w / 2),
              y: U.r2(bx.y + bx.h / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-sans",
              "font-size": lblFs,
              "font-weight": pl.sm.isOrtho || pl.sm.focused ? "700" : "600",
              fill: pl.sm.isOrtho && !pl.sm.isProcedural ? T.aubergine : T.inkStrong,
            })
          );
          Svg.appendChild(rootG, lblG);
        }

        if (ti === 0 && data.poles.x_neg && data.poles.x_pos) {
          Svg.appendChild(
            rootG,
            ctx.text("← " + U.trunc(data.poles.x_neg, 22), {
              x: U.r2(px),
              y: U.r2(tileH - 4),
              className: "k-mono",
              "font-size": 6.8,
              fill: T.inkFaint,
            })
          );
          Svg.appendChild(
            rootG,
            ctx.text(U.trunc(data.poles.x_pos, 22) + " →", {
              x: U.r2(px + pw),
              y: U.r2(tileH - 4),
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 6.8,
              fill: T.inkFaint,
            })
          );
        }

        Svg.appendChild(g, rootG);
      });
    }

    if (useLegendSlot) {
      const lx = pad + 2 * (tileW + gapX);
      const ly = pad + 1 * (tileH + gapY);
      activeIds.push("tile:legend");
      panel.syncEntity(
        "tile:legend",
        { x: lx, y: ly, contentKey: T.name + ":" + U.r2(tileW) + "x" + U.r2(tileH) },
        (g) => {
          drawLegendTile(g, ctx, tileW, tileH, data, isDossier);
        }
      );
    }

    panel.pruneEntities(activeIds);
  }

  function renderTrajectorySummaryPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isDossier = cfg.isDossier != null ? Boolean(cfg.isDossier) : h >= 190;
    const data = cfg.data || prepareEvolutionData(bundle, state);
    const rms = data.roundModels;

    if (!rms.length) {
      panel.mountFrame("evo-traj-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "Insufficient rounds for longitudinal telemetry");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const pLeft = 50;
    const pRight = 52;
    const legendY = 14;
    const topPlotY = 26;
    const botAxisH = 22;
    const laneGap = isDossier ? 14 : 10;
    const usableH = Math.max(80, h - topPlotY - botAxisH - laneGap);
    const topH = Math.round(usableH * 0.62);
    const botH = Math.max(34, usableH - topH);
    const botPlotY = topPlotY + topH + laneGap;
    const pW = Math.max(120, w - pLeft - pRight);

    const dVals = rms.map((r) => r.spreadD);
    const dMin = Math.max(0, Math.min(...dVals) * 0.86);
    const dMax = Math.max(dMin + 0.12, Math.max(...dVals) * 1.12);

    const kVals = rms.map((r) => r.kStar).filter((v) => v != null && Number.isFinite(v));
    const kMin = kVals.length ? Math.max(0, Math.min(...kVals) * 0.82) : 0;
    const kMax = kVals.length ? Math.max(kMin + 0.8, Math.max(...kVals) * 1.14) : 4;

    const rVals = rms.map((r) => r.rateR);
    const maxAbsR = Math.max(0.04, ...rVals.map((v) => Math.abs(v))) * 1.2;

    const innerPadX = rms.length > 1 ? Math.min(26, Math.max(18, Math.round(pW / (rms.length * 2.4)))) : 0;
    const mapX = (i) =>
      rms.length === 1
        ? pLeft + pW * 0.5
        : pLeft + innerPadX + (i / (rms.length - 1)) * Math.max(40, pW - innerPadX * 2);
    const mapD = (v) => topPlotY + topH - ((U.clamp(v, dMin, dMax) - dMin) / (dMax - dMin || 1)) * topH;
    const mapK = (v) => topPlotY + topH - ((U.clamp(v, kMin, kMax) - kMin) / (kMax - kMin || 1)) * topH;
    const zeroRY = botPlotY + botH / 2;
    const mapR = (v) => zeroRY - (U.clamp(v, -maxAbsR, maxAbsR) / maxAbsR) * (botH * 0.44);

    panel.mountFrame("evo-traj-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      let lx = pLeft;
      const lfs = isDossier ? 8.3 : 7.6;
      const legItems = [
        { col: T.indigo, dash: null, label: "Spread D(t) [left]" },
        { col: T.viridian, dash: "4 2.5", label: "Channels K*(t) [right]" },
        { col: T.ochre, dash: "2 2", label: "Sampled filmstrip frame" },
      ];
      for (let i = 0; i < legItems.length; i++) {
        const it = legItems[i];
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(lx),
            y1: U.r2(legendY),
            x2: U.r2(lx + 15),
            y2: U.r2(legendY),
            stroke: it.col,
            "stroke-width": 1.8,
            "stroke-dasharray": it.dash,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text(it.label, {
            x: U.r2(lx + 20),
            y: U.r2(legendY),
            dy: "0.35em",
            className: "k-sans",
            "font-size": lfs,
            fill: T.inkMuted,
          })
        );
        lx += 20 + U.approxTextWidth(it.label, lfs, false) + 18;
      }

      Svg.appendChild(
        frame,
        ctx.text("r(t): +Viridian conv / −Terracotta div", {
          x: U.r2(pLeft + pW),
          y: U.r2(legendY),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": lfs - 0.3,
          fill: T.inkFaint,
        })
      );

      U.niceTicks(dMin, dMax, 4).forEach((tv) => {
        const gy = mapD(tv);
        if (gy < topPlotY - 2 || gy > topPlotY + topH + 2) return;
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(pLeft),
            y1: U.r2(gy),
            x2: U.r2(pLeft + pW),
            y2: U.r2(gy),
            stroke: T.ruleSoft,
            "stroke-width": 0.7,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text(U.fmt(tv, 2), {
            x: U.r2(pLeft - 7),
            y: U.r2(gy),
            dy: "0.35em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 8.0,
            fill: T.indigo,
          })
        );
      });

      if (kVals.length) {
        U.niceTicks(kMin, kMax, 4).forEach((tv) => {
          const gy = mapK(tv);
          if (gy < topPlotY - 2 || gy > topPlotY + topH + 2) return;
          Svg.appendChild(
            frame,
            ctx.text(U.fmt(tv, 1), {
              x: U.r2(pLeft + pW + 7),
              y: U.r2(gy),
              dy: "0.35em",
              className: "k-mono",
              "font-size": 8.0,
              fill: T.viridian,
            })
          );
        });
      }

      Svg.appendChild(
        frame,
        ctx.el("rect", {
          x: U.r2(pLeft),
          y: U.r2(topPlotY),
          width: U.r2(pW),
          height: U.r2(topH),
          fill: "none",
          stroke: T.rule,
          "stroke-width": 0.75,
        })
      );

      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: U.r2(pLeft),
          y1: U.r2(zeroRY),
          x2: U.r2(pLeft + pW),
          y2: U.r2(zeroRY),
          stroke: T.rule,
          "stroke-width": 0.85,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("r(t)", {
          x: U.r2(pLeft - 7),
          y: U.r2(zeroRY),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.0,
          "font-weight": "700",
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("0%", {
          x: U.r2(pLeft + pW + 7),
          y: U.r2(zeroRY),
          dy: "0.35em",
          className: "k-mono",
          "font-size": 7.6,
          fill: T.inkFaint,
        })
      );
    });

    panel.clearInk();
    panel.appendInk("evo-traj-series", (ink) => {
      for (let i = 0; i < rms.length; i++) {
        const rm = rms[i];
        const x = mapX(i);
        const isSampled = data.sampledSet.has(i);
        const isNow = i === data.nowIdx;

        if (isSampled || isNow) {
          Svg.appendChild(
            ink,
            ctx.el("line", {
              x1: U.r2(x),
              y1: U.r2(topPlotY),
              x2: U.r2(x),
              y2: U.r2(topPlotY + topH),
              stroke: rm.isPivot ? T.ochre : T.indigo,
              "stroke-opacity": isNow ? 0.6 : 0.42,
              "stroke-width": isNow ? 1.2 : 0.9,
              "stroke-dasharray": isNow ? null : "2.5 2.5",
            })
          );
        }

        if (isSampled) {
          Svg.appendChild(
            ink,
            ctx.el("polygon", {
              points:
                U.r2(x - 3.2) +
                "," +
                U.r2(topPlotY - 4) +
                " " +
                U.r2(x + 3.2) +
                "," +
                U.r2(topPlotY - 4) +
                " " +
                U.r2(x) +
                "," +
                U.r2(topPlotY),
              fill: rm.isPivot ? T.ochre : T.indigo,
            })
          );
        }
      }

      const dPts = rms.map((rm, i) => [mapX(i), mapD(rm.spreadD)]);
      if (dPts.length >= 2) {
        Svg.appendChild(
          ink,
          ctx.el("path", {
            d: U.polylinePath(dPts),
            fill: "none",
            stroke: T.indigo,
            "stroke-width": 2.2,
            "stroke-linejoin": "round",
          })
        );
      }

      const kPts = rms
        .map((rm, i) => (rm.kStar != null ? [mapX(i), mapK(rm.kStar)] : null))
        .filter(Boolean);
      if (kPts.length >= 2) {
        Svg.appendChild(
          ink,
          ctx.el("path", {
            d: U.polylinePath(kPts),
            fill: "none",
            stroke: T.viridian,
            "stroke-width": 1.85,
            "stroke-dasharray": "5 3",
            "stroke-linejoin": "round",
          })
        );
      }

      const barW = U.clamp(Math.floor((pW / Math.max(3, rms.length)) * 0.28), 8, 28);
      for (let i = 0; i < rms.length; i++) {
        const rm = rms[i];
        const x = mapX(i);
        const yVal = mapR(rm.rateR);
        const isPos = rm.rateR >= 0;
        const barTop = isPos ? yVal : zeroRY;
        const barH = Math.max(Math.abs(rm.rateR) > 1e-4 ? 2 : 0, Math.abs(yVal - zeroRY));
        const col = isPos ? T.viridian : T.terracotta;

        if (barH > 0) {
          Svg.appendChild(
            ink,
            ctx.el("rect", {
              x: U.r2(x - barW / 2),
              y: U.r2(barTop),
              width: U.r2(barW),
              height: U.r2(barH),
              fill: col,
              "fill-opacity": 0.78,
            })
          );
          if (Math.abs(rm.rateR) >= 0.002 && (rms.length <= 12 || Math.abs(rm.rateR) >= maxAbsR * 0.35)) {
            const pctStr = (isPos ? "+" : "−") + Math.abs(rm.rateR * 100).toFixed(1) + "%";
            Svg.appendChild(
              ink,
              ctx.text(pctStr, {
                x: U.r2(x),
                y: U.r2(isPos ? barTop - 4 : barTop + barH + 8),
                "text-anchor": "middle",
                className: "k-mono",
                "font-size": 7.2,
                "font-weight": "600",
                fill: col,
              })
            );
          }
        }

        const tickAttrs = data.selectRound
          ? { className: "k-hit", onClick: () => data.selectRound(rm.roundIdx) }
          : {};
        Svg.appendChild(
          ink,
          ctx.text(
            rm.label,
            Object.assign(
              {
                x: U.r2(x),
                y: U.r2(h - 7),
                "text-anchor": "middle",
                className: "k-mono",
                "font-size": 8.2,
                "font-weight": i === data.nowIdx || data.sampledSet.has(i) ? "700" : "500",
                fill: i === data.nowIdx ? T.indigo : rm.isPivot ? T.ochre : T.inkMuted,
              },
              tickAttrs
            )
          )
        );
      }
    });

    const activeIds = [];
    for (let i = 0; i < rms.length; i++) {
      const rm = rms[i];
      const x = mapX(i);
      const yd = mapD(rm.spreadD);
      const did = "d:" + i;
      activeIds.push(did);
      panel.syncEntity(did, { x, y: yd, contentKey: T.name + ":" + (rm.isPivot ? 1 : 0) }, (g) => {
        Svg.appendChild(
          g,
          ctx.el("circle", {
            cx: 0,
            cy: 0,
            r: rm.isPivot ? 3.8 : 2.8,
            fill: rm.isPivot ? T.ochre : T.indigo,
            stroke: T.strata,
            "stroke-width": 1.0,
          })
        );
      });

      if (rm.kStar != null) {
        const yk = mapK(rm.kStar);
        const kid = "k:" + i;
        activeIds.push(kid);
        panel.syncEntity(kid, { x, y: yk, contentKey: T.name }, (g) => {
          Svg.appendChild(
            g,
            ctx.el("circle", {
              cx: 0,
              cy: 0,
              r: 2.7,
              fill: T.paper,
              stroke: T.viridian,
              "stroke-width": 1.35,
            })
          );
        });
      }
    }

    panel.pruneEntities(activeIds);
  }

  function mountBroadsheetZone(svg, ctx, id, x, y, w, h, letter, heading, rightNote, boxed) {
    const bodyStart =
      Glyphs && typeof Glyphs.drawSectionHeader === "function"
        ? Glyphs.drawSectionHeader(svg, x, y, w, letter, heading, rightNote) + 4
        : y + 24;
    const bodyH = Math.max(60, y + h - bodyStart);
    if (boxed) {
      Svg.appendChild(
        svg,
        ctx.el("rect", {
          x: U.r2(x),
          y: U.r2(bodyStart),
          width: U.r2(w),
          height: U.r2(bodyH),
          fill: T.strata,
          stroke: T.rule,
          "stroke-width": 0.75,
        })
      );
    }
    return PanelEngine.createLayeredPanel(svg, {
      id,
      x,
      y: bodyStart,
      width: w,
      height: bodyH,
    });
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const width = U.safeNum(cfg.width, 1200);
    const defaultH = cfg.density === "dossier" ? 1040 : 760;
    const height = U.safeNum(cfg.height, defaultH);
    const isDossier = cfg.density === "dossier" || height >= 920;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "evolution" });

    const data = prepareEvolutionData(bundle, st);
    const ratioAccent =
      data.spreadRatio > 1.05
        ? T.terracotta
        : data.spreadRatio < 0.92
          ? T.viridian
          : T.ochre;

    const kpis = [
      {
        label: "ROUNDS",
        value: String(data.nR),
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "SPREAD RATIO",
        value: U.fmt(data.spreadRatio, 2) + "×",
        accent: ratioAccent,
        valueColor: ratioAccent,
      },
      {
        label: "CHANNELS K*",
        value:
          data.k0 != null && data.kEnd != null
            ? U.fmt(data.k0, 1) + "→" + U.fmt(data.kEnd, 1)
            : U.fmt(data.kEnd, 2),
        accent: T.viridian,
        valueColor: T.inkStrong,
      },
      {
        label: "PIVOTS",
        value: String(data.pivotCount),
        accent: data.pivotCount > 0 ? T.ochre : T.stone,
        valueColor: data.pivotCount > 0 ? T.ochre : T.inkStrong,
      },
      {
        label: "VOICES",
        value: String(data.nSpeakers),
        accent: T.aubergine,
        valueColor: T.inkStrong,
      },
    ];

    const disputeAxis =
      data.meta.center_of_disagreement && String(data.meta.center_of_disagreement).trim()
        ? String(data.meta.center_of_disagreement).trim()
        : "";
    const subtitle = disputeAxis
      ? "Dispute Axis: " + disputeAxis
      : (data.meta.title ? U.trunc(data.meta.title, 44) + " · " : "") +
        "Shared-bound PC1 × PC2 temporal small multiples & longitudinal spread velocity";
    const domainTag = String(data.meta.domain || "DELIBERATION").toUpperCase();

    const mastBot =
      Glyphs && typeof Glyphs.drawMasthead === "function"
        ? Glyphs.drawMasthead(svg, width, {
            margin: 40,
            plateId: "PLATE XVII",
            domainTag,
            title: "Opinion Space Temporal Evolution",
            subtitle,
            metaRight: "N=" + data.nSpeakers + " · T=" + data.nR + " · SHARED PC1×PC2",
            kpis,
            kpiCellWidth: 104,
          })
        : 106;

    const margin = 40;
    const totalW = width - margin * 2;
    const topY = mastBot + 12;
    const botY = height - 42;
    const bodyH = Math.max(220, botY - topY);

    if (!data.roundModels.length) {
      addEmptyNotice(svg, ctx, margin, topY, totalW, bodyH, "No evolution trajectory data available");
      if (Glyphs && typeof Glyphs.drawColophon === "function") {
        Glyphs.drawColophon(
          svg,
          width,
          height,
          "KLens Archival Observatory · Shared-Bounds Small Multiples",
          "PLATE XVII · EVOLUTION"
        );
      }
      return svg;
    }

    const rowGap = isDossier ? 14 : 10;
    const topZoneH = Math.round((bodyH - rowGap) * (isDossier ? 0.675 : 0.655));
    const botZoneH = bodyH - rowGap - topZoneH;

    const sampledLabels = data.sampledIndices
      .map((idx) => (data.roundModels[idx] ? data.roundModels[idx].label : ""))
      .filter(Boolean)
      .join(" · ");
    const gridRightNote =
      data.sampledIndices.length < data.nR
        ? data.sampledIndices.length + "/" + data.nR + " key rounds (" + sampledLabels + ")"
        : "All " + data.nR + " rounds · Identical PC1×PC2 scale";

    const pA = mountBroadsheetZone(
      svg,
      ctx,
      "evolution-small-multiples",
      margin,
      topY,
      totalW,
      topZoneH,
      "A",
      "Opinion Space Temporal Filmstrip",
      gridRightNote,
      false
    );
    renderSmallMultiplesPanel(pA, bundle, st, {
      ctx,
      data,
      isDossier,
      inBroadsheet: true,
    });

    const trajRightNote =
      "D: " +
      U.fmt(data.initSpread, 2) +
      " → " +
      U.fmt(data.finalSpread, 2) +
      " (" +
      U.fmt(data.spreadRatio, 2) +
      "×) · Vertical markers = sampled frames";
    const pB = mountBroadsheetZone(
      svg,
      ctx,
      "evolution-trajectory-summary",
      margin,
      topY + topZoneH + rowGap,
      totalW,
      botZoneH,
      "B",
      "Longitudinal Spread, Channels & Velocity",
      trajRightNote,
      true
    );
    renderTrajectorySummaryPanel(pB, bundle, st, {
      ctx,
      data,
      isDossier,
      inBroadsheet: true,
    });

    if (Glyphs && typeof Glyphs.drawColophon === "function") {
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "Tufte Shared-Scale Small Multiples · Lupi Voice Glyphs (Solid Active · Hollow SOM+ · ✦ Ortho · ✧ Chair) · Faction Hull Wash",
        "PLATE XVII · EVOLUTION"
      );
    }

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("evolution", "round_small_multiples", renderSmallMultiplesPanel, {
      letter: "A",
      title: "Opinion Space Temporal Filmstrip",
      rightNote: "SHARED PC1×PC2 · SMALL MULTIPLES",
      width: 1120,
      height: 540,
    });
    Panels.register("evolution", "trajectory_summary", renderTrajectorySummaryPanel, {
      letter: "B",
      title: "Longitudinal Spread, Channels & Velocity",
      rightNote: "D(t) · K*(t) · r(t)",
      width: 1120,
      height: 250,
    });
  }

  return { render };
});
