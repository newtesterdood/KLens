(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.fields = mod;
  root.KLensLensFields = mod;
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

  function mineralFieldColor(idx) {
    const pal =
      Array.isArray(T.mineralPalette) && T.mineralPalette.length ? T.mineralPalette : T.palette;
    return pal[Math.abs(idx || 0) % pal.length];
  }

  function relativeLuminance(hex) {
    const rgb = U.hexToRgb(hex);
    const lin = rgb.map((c) => {
      const s = c / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
  }

  function contrastInk(bgHex) {
    const lum = relativeLuminance(bgHex);
    if (T.name === "paper") return lum < 0.36 ? T.onAccent : T.inkStrong;
    return lum > 0.38 ? T.onAccent : T.inkStrong;
  }

  function signedFmt(val, digits) {
    const d = digits == null ? 2 : digits;
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const eps = 0.5 * Math.pow(10, -d);
    const clean = Math.abs(n) < eps ? 0 : n;
    return (clean >= 0 ? "+" : "−") + Math.abs(clean).toFixed(d);
  }

  function pctInt(val) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    return Math.round(U.clamp(n, 0, 1) * 100) + "%";
  }

  function fmtFixed(val, digits) {
    const d = digits == null ? 2 : digits;
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const eps = 0.5 * Math.pow(10, -d);
    const clean = Math.abs(n) < eps ? 0 : n;
    return clean.toFixed(d);
  }

  function formatRoundTag(bundle, idx) {
    const rounds = Array.isArray(bundle && bundle.rounds) ? bundle.rounds : [];
    const r = rounds[idx];
    if (r && r.round_id != null) {
      const s = String(r.round_id).trim();
      return /^[0-9]+$/.test(s) ? "R" + s : s;
    }
    return "R" + (idx + 1);
  }

  function resolveBackboneLabel(meta) {
    const enc = (meta && meta.encoder) || {};
    if (enc.backbone && String(enc.backbone).trim()) {
      const base = String(enc.backbone).trim().split("/").pop();
      const prec = enc.precision ? " (" + String(enc.precision).trim() + ")" : "";
      return U.trunc(base + prec, 22);
    }
    const mode = String(enc.mode || "").trim().toLowerCase();
    if (mode === "tfidf") return "TF-IDF";
    if (enc.encoder_class) return U.trunc(String(enc.encoder_class), 20);
    return mode ? mode.toUpperCase() : "DENSE";
  }

  function shortFieldTitle(f, maxChars) {
    const raw =
      (f && Array.isArray(f.terms) && f.terms.length
        ? f.terms
            .slice(0, 2)
            .map((t) => {
              const s = String(t || "").trim();
              return s ? s.charAt(0).toUpperCase() + s.slice(1).toLowerCase() : "";
            })
            .filter(Boolean)
            .join(" / ")
        : "") || String((f && f.label) || "Field");
    return U.trunc(raw, maxChars || 18);
  }

  function ellipseDataPath(cx, cy, rx, ry, angleDeg, scale, mapX, mapY) {
    const rad = (U.safeNum(angleDeg, 0) * Math.PI) / 180;
    const ca = Math.cos(rad);
    const sa = Math.sin(rad);
    const a = Math.max(0.02, U.safeNum(rx, 0.25) * scale);
    const b = Math.max(0.02, U.safeNum(ry, 0.18) * scale);
    const steps = 48;
    const parts = [];
    for (let i = 0; i < steps; i++) {
      const t = (i / steps) * Math.PI * 2;
      const lx = a * Math.cos(t);
      const ly = b * Math.sin(t);
      const dx = cx + lx * ca - ly * sa;
      const dy = cy + lx * sa + ly * ca;
      parts.push((i === 0 ? "M " : "L ") + U.r2(mapX(dx)) + " " + U.r2(mapY(dy)));
    }
    return parts.join(" ") + " Z";
  }

  function marchingContourPath(grid, gridX, gridY, level, mapX, mapY) {
    if (!Array.isArray(grid) || grid.length < 2) return "";
    if (!Array.isArray(gridX) || !Array.isArray(gridY)) return "";
    const nR = Math.min(grid.length, gridY.length);
    const nC = Math.min(Array.isArray(grid[0]) ? grid[0].length : 0, gridX.length);
    if (nR < 2 || nC < 2) return "";
    const segs = [];

    function interp(x1, y1, v1, x2, y2, v2) {
      const dv = v2 - v1;
      const t = Math.abs(dv) < 1e-9 ? 0.5 : U.clamp((level - v1) / dv, 0, 1);
      return [mapX(x1 + (x2 - x1) * t), mapY(y1 + (y2 - y1) * t)];
    }

    for (let r = 0; r < nR - 1; r++) {
      const row0 = grid[r];
      const row1 = grid[r + 1];
      if (!Array.isArray(row0) || !Array.isArray(row1)) continue;
      const y0 = U.safeNum(gridY[r], 0);
      const y1 = U.safeNum(gridY[r + 1], 0);
      for (let c = 0; c < nC - 1; c++) {
        const x0 = U.safeNum(gridX[c], 0);
        const x1 = U.safeNum(gridX[c + 1], 0);
        const v00 = U.safeNum(row0[c], 0);
        const v10 = U.safeNum(row0[c + 1], 0);
        const v11 = U.safeNum(row1[c + 1], 0);
        const v01 = U.safeNum(row1[c], 0);
        const pts = [];
        if ((v00 >= level) !== (v10 >= level)) pts.push(interp(x0, y0, v00, x1, y0, v10));
        if ((v10 >= level) !== (v11 >= level)) pts.push(interp(x1, y0, v10, x1, y1, v11));
        if ((v11 >= level) !== (v01 >= level)) pts.push(interp(x1, y1, v11, x0, y1, v01));
        if ((v01 >= level) !== (v00 >= level)) pts.push(interp(x0, y1, v01, x0, y0, v00));
        if (pts.length === 2) {
          segs.push(
            "M " +
              U.r2(pts[0][0]) +
              " " +
              U.r2(pts[0][1]) +
              " L " +
              U.r2(pts[1][0]) +
              " " +
              U.r2(pts[1][1])
          );
        } else if (pts.length === 4) {
          segs.push(
            "M " +
              U.r2(pts[0][0]) +
              " " +
              U.r2(pts[0][1]) +
              " L " +
              U.r2(pts[1][0]) +
              " " +
              U.r2(pts[1][1]) +
              " M " +
              U.r2(pts[2][0]) +
              " " +
              U.r2(pts[2][1]) +
              " L " +
              U.r2(pts[3][0]) +
              " " +
              U.r2(pts[3][1])
          );
        }
      }
    }
    return segs.join(" ");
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
        ctx.text(U.trunc(message || "Insufficient concept field telemetry", 76), {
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

  function buildFieldsContext(bundle, state) {
    const st = state || {};
    const meta = (bundle && bundle.meta) || {};
    const fd = (bundle && bundle.lenses && bundle.lenses.fields) || {};
    const rawFields = Array.isArray(fd.fields) ? fd.fields : [];
    const fieldGrids = Array.isArray(fd.field_grids) ? fd.field_grids : [];
    const gridX = Array.isArray(fd.grid_x) ? fd.grid_x : [];
    const gridY = Array.isArray(fd.grid_y) ? fd.grid_y : [];
    const ovMat = Array.isArray(fd.spatial_overlap_matrix) ? fd.spatial_overlap_matrix : [];
    const angMat = Array.isArray(fd.orientation_angle_deg_matrix)
      ? fd.orientation_angle_deg_matrix
      : [];
    const spkRounds = Array.isArray(fd.speaker_3d_rounds) ? fd.speaker_3d_rounds : [];
    const cent3d = Array.isArray(fd.centroid_3d) ? fd.centroid_3d : [];
    const evr = Array.isArray(fd.explained_variance_ratio)
      ? fd.explained_variance_ratio
      : Array.isArray(meta.pc_variance_explained)
        ? meta.pc_variance_explained
        : [0, 0, 0];

    const time = U.resolveTime(bundle, st);
    const nowIdx = spkRounds.length ? U.clamp(time.nowIdx, 0, spkRounds.length - 1) : 0;
    const roundTag = formatRoundTag(bundle, nowIdx);
    const focusSet = U.normalizeFocus(st.focus != null ? st.focus : st.focusSpeakerIds);
    const basinFocus = st.basinFocus != null ? Number(st.basinFocus) : null;

    const speakers = Array.isArray(bundle && bundle.speakers) ? bundle.speakers : [];
    const profileMap =
      Glyphs && typeof Glyphs.buildSpeakerProfileMap === "function"
        ? Glyphs.buildSpeakerProfileMap(bundle)
        : new Map();
    const speakerByName = new Map();
    speakers.forEach((s, idx) => {
      if (s && s.name) speakerByName.set(String(s.name).trim(), { id: s.id != null ? Number(s.id) : idx, s });
    });

    const isPaper = T.name === "paper";
    const fields = rawFields.map((f, idx) => {
      const center = Array.isArray(f.center) ? f.center : [0, 0, 0];
      const cx = U.safeNum(center[0], 0);
      const cy = U.safeNum(center[1], 0);
      const cz = U.safeNum(center[2], 0);
      const eta = U.clamp(U.safeNum(f.in_plane_fidelity, 0), 0, 1);
      const pc3Fid = U.clamp(U.safeNum(f.pc3_fidelity, 0), 0, 1);
      const resFid = U.clamp(U.safeNum(f.residual_fidelity, 0), 0, 1);
      const col = mineralFieldColor(idx);
      const textCol = isPaper ? U.blendHex(col, T.inkStrong, 0.2) : col;
      const fid = f.field_id != null ? Number(f.field_id) : idx + 1;
      return {
        idx,
        fieldId: fid,
        code: "F" + fid,
        label: String(f.label || "Field " + fid),
        shortTitle: shortFieldTitle(f, 17),
        terms: Array.isArray(f.terms) ? f.terms.map((t) => String(t)) : [],
        cx,
        cy,
        cz,
        peak2d: Array.isArray(f.peak_2d)
          ? [U.safeNum(f.peak_2d[0], cx), U.safeNum(f.peak_2d[1], cy)]
          : [cx, cy],
        rx: Math.max(0.08, U.safeNum(f.ellipse_rx, 0.28)),
        ry: Math.max(0.06, U.safeNum(f.ellipse_ry, 0.2)),
        angleDeg: U.safeNum(f.ellipse_angle_deg, 0),
        grad3d: Array.isArray(f.gradient_3d)
          ? [
              U.safeNum(f.gradient_3d[0], 0),
              U.safeNum(f.gradient_3d[1], 0),
              U.safeNum(f.gradient_3d[2], 0),
            ]
          : [0, 0, 0],
        eta,
        pc3Fid,
        resFid,
        etaSq: eta * eta,
        pc3Sq: pc3Fid * pc3Fid,
        resSq: resFid * resFid,
        inPlane: eta >= 0.65,
        meanRPerp: U.safeNum(f.mean_r_perp, 0),
        color: col,
        textCol,
        grid: fieldGrids[idx] || null,
        focused: basinFocus != null && (basinFocus === idx || basinFocus === fid),
      };
    });

    const curSpkRaw = Array.isArray(spkRounds[nowIdx]) ? spkRounds[nowIdx] : [];
    const curSpeakers = curSpkRaw.map((row, idx) => {
      const name = String(row.speaker || "Speaker " + idx).trim();
      const matched = speakerByName.get(name);
      const sid =
        row.speaker_id != null && Number.isFinite(Number(row.speaker_id))
          ? Number(row.speaker_id)
          : matched
            ? matched.id
            : idx;
      const prof = profileMap.get(sid) || {};
      const role = prof.isProcedural
        ? "Procedural"
        : prof.isOrthogonal
          ? "Orthogonal"
          : prof.role || "Consensus";
      const roleCol =
        Glyphs && typeof Glyphs.roleColor === "function"
          ? Glyphs.roleColor(role, prof.isProcedural)
          : mineralFieldColor(idx);
      return {
        sid,
        idx,
        name,
        shortName: String(row.short_speaker || prof.shortName || U.trunc(name, 12)),
        x: U.safeNum(row.x, 0),
        y: U.safeNum(row.y, 0),
        z: U.safeNum(row.z, 0),
        rPerp: U.safeNum(row.r_perp, 0),
        active: row.active !== false,
        hasSpoken: row.has_spoken !== false,
        role,
        isOrthogonal: Boolean(prof.isOrthogonal),
        isProcedural: Boolean(prof.isProcedural),
        anchoringNorm: prof.anchoringNorm != null ? prof.anchoringNorm : 0.45,
        uptakeNorm: prof.uptakeNorm != null ? prof.uptakeNorm : 0.35,
        lowConfidence: Boolean(prof.lowConfidence),
        color: roleCol,
        focused: focusSet.has(sid),
      };
    });

    const rawB = fd.bounds_3d || {};
    let xMin = U.safeNum(rawB.min_x, -1);
    let xMax = U.safeNum(rawB.max_x, 1);
    let yMin = U.safeNum(rawB.min_y, -1);
    let yMax = U.safeNum(rawB.max_y, 1);
    let zMin = U.safeNum(rawB.min_z, -0.7);
    let zMax = U.safeNum(rawB.max_z, 0.7);

    fields.forEach((f) => {
      if (f.cx - f.rx * 0.6 < xMin) xMin = f.cx - f.rx * 0.6;
      if (f.cx + f.rx * 0.6 > xMax) xMax = f.cx + f.rx * 0.6;
      if (f.cy - f.ry * 0.6 < yMin) yMin = f.cy - f.ry * 0.6;
      if (f.cy + f.ry * 0.6 > yMax) yMax = f.cy + f.ry * 0.6;
      if (f.cz < zMin) zMin = f.cz;
      if (f.cz > zMax) zMax = f.cz;
    });
    curSpeakers.forEach((s) => {
      if (!s.hasSpoken) return;
      if (s.x < xMin) xMin = s.x;
      if (s.x > xMax) xMax = s.x;
      if (s.y < yMin) yMin = s.y;
      if (s.y > yMax) yMax = s.y;
      if (s.z < zMin) zMin = s.z;
      if (s.z > zMax) zMax = s.z;
    });

    const xPad = Math.max(0.12, (xMax - xMin) * 0.08);
    const yPad = Math.max(0.12, (yMax - yMin) * 0.08);
    const zAbs = Math.max(0.32, Math.abs(zMin), Math.abs(zMax)) * 1.18;

    const bounds = {
      xMin: xMin - xPad,
      xMax: xMax + xPad,
      yMin: yMin - yPad,
      yMax: yMax + yPad,
      zMin: -zAbs,
      zMax: zAbs,
    };

    const cumVar =
      U.safeNum(evr[0], 0) + U.safeNum(evr[1], 0) + U.safeNum(evr[2], 0);
    let minFieldZ = Infinity;
    let maxFieldZ = -Infinity;
    let sumEta = 0;
    fields.forEach((f) => {
      if (f.cz < minFieldZ) minFieldZ = f.cz;
      if (f.cz > maxFieldZ) maxFieldZ = f.cz;
      sumEta += f.eta;
    });
    const maxPc3Span =
      fields.length >= 2 && Number.isFinite(maxFieldZ - minFieldZ)
        ? maxFieldZ - minFieldZ
        : 0;
    const meanEta = fields.length ? sumEta / fields.length : 0;

    return {
      meta,
      st,
      fd,
      fields,
      gridX,
      gridY,
      ovMat,
      angMat,
      curSpeakers,
      cent3d,
      evr,
      cumVar,
      maxPc3Span,
      meanEta,
      nowIdx,
      roundTag,
      focusSet,
      basinFocus,
      bounds,
      backboneLabel: resolveBackboneLabel(meta),
      onFocusSpeaker: typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null,
      onFocusBasin: typeof st.onFocusBasin === "function" ? st.onFocusBasin : null,
      onSeekRound: typeof st.onSeekRound === "function" ? st.onSeekRound : null,
    };
  }

  function renderTopographyPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const fc = cfg.fc || buildFieldsContext(bundle, state);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isPaper = T.name === "paper";

    if (!fc.fields.length) {
      panel.mountFrame("fields-topo-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No semantic concept fields extracted");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const legendH = 22;
    const padL = 50;
    const padR = 16;
    const padT = legendH + 8;
    const padB = 38;
    const plotX = padL;
    const plotY = padT;
    const plotW = Math.max(120, w - padL - padR);
    const plotH = Math.max(100, h - padT - padB);
    const b = fc.bounds;

    const mapX = (vx) => plotX + ((vx - b.xMin) / Math.max(1e-6, b.xMax - b.xMin)) * plotW;
    const mapY = (vy) => plotY + plotH - ((vy - b.yMin) / Math.max(1e-6, b.yMax - b.yMin)) * plotH;

    const xTicks = U.niceTicks(b.xMin, b.xMax, 5);
    const yTicks = U.niceTicks(b.yMin, b.yMax, 5);
    const pc1Pct = (U.safeNum(fc.evr[0], 0) * 100).toFixed(1) + "%";
    const pc2Pct = (U.safeNum(fc.evr[1], 0) * 100).toFixed(1) + "%";
    const poles = (fc.meta && fc.meta.axis_poles) || {};

    panel.mountFrame(
      "fields-topo:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name + ":" + fc.roundTag,
      (frame) => {
        const legY = 13;
        Svg.appendChild(
          frame,
          ctx.el("g", {}, [
            ctx.el("line", {
              x1: U.r2(plotX),
              y1: U.r2(legY),
              x2: U.r2(plotX + 16),
              y2: U.r2(legY),
              stroke: T.indigo,
              "stroke-width": 1.8,
            }),
            ctx.text("η≥65% in-plane", {
              x: U.r2(plotX + 20),
              y: U.r2(legY),
              dy: "0.35em",
              className: "k-mono",
              "font-size": 8.0,
              fill: T.ink,
            }),
            ctx.el("line", {
              x1: U.r2(plotX + 106),
              y1: U.r2(legY),
              x2: U.r2(plotX + 122),
              y2: U.r2(legY),
              stroke: T.ochre,
              "stroke-width": 1.6,
              "stroke-dasharray": "4 2.5",
            }),
            ctx.text("η<65% out-of-plane", {
              x: U.r2(plotX + 126),
              y: U.r2(legY),
              dy: "0.35em",
              className: "k-mono",
              "font-size": 8.0,
              fill: T.inkMuted,
            }),
            ctx.el("path", {
              d: Glyphs.fourPointStarPath(plotX + 234, legY, 4.4, 1.7),
              fill: T.indigo,
            }),
            ctx.text("Field center", {
              x: U.r2(plotX + 242),
              y: U.r2(legY),
              dy: "0.35em",
              className: "k-mono",
              "font-size": 8.0,
              fill: T.inkMuted,
            }),
            ctx.text("⊕ Centroid (" + fc.roundTag + ")", {
              x: U.r2(plotX + plotW),
              y: U.r2(legY),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 8.0,
              fill: T.inkMuted,
            }),
          ])
        );

        Svg.appendChild(
          frame,
          ctx.el("rect", {
            x: U.r2(plotX),
            y: U.r2(plotY),
            width: U.r2(plotW),
            height: U.r2(plotH),
            fill: T.paper,
            stroke: T.rule,
            "stroke-width": 0.75,
          })
        );

        xTicks.forEach((tv) => {
          const px = mapX(tv);
          if (px < plotX + 2 || px > plotX + plotW - 2) return;
          const isZero = Math.abs(tv) < 1e-6;
          Svg.appendChild(
            frame,
            ctx.el("line", {
              x1: U.r2(px),
              y1: U.r2(plotY),
              x2: U.r2(px),
              y2: U.r2(plotY + plotH),
              stroke: isZero ? T.ruleHeavy : T.ruleSoft,
              "stroke-opacity": isZero ? 0.28 : 0.9,
              "stroke-width": isZero ? 0.9 : 0.65,
              "stroke-dasharray": isZero ? "3 3" : null,
            })
          );
          Svg.appendChild(
            frame,
            ctx.text(U.fmt(tv, 1), {
              x: U.r2(px),
              y: U.r2(plotY + plotH + 13),
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 8.0,
              fill: T.inkMuted,
            })
          );
        });

        yTicks.forEach((tv) => {
          const py = mapY(tv);
          if (py < plotY + 2 || py > plotY + plotH - 2) return;
          const isZero = Math.abs(tv) < 1e-6;
          Svg.appendChild(
            frame,
            ctx.el("line", {
              x1: U.r2(plotX),
              y1: U.r2(py),
              x2: U.r2(plotX + plotW),
              y2: U.r2(py),
              stroke: isZero ? T.ruleHeavy : T.ruleSoft,
              "stroke-opacity": isZero ? 0.28 : 0.9,
              "stroke-width": isZero ? 0.9 : 0.65,
              "stroke-dasharray": isZero ? "3 3" : null,
            })
          );
          Svg.appendChild(
            frame,
            ctx.text(U.fmt(tv, 1), {
              x: U.r2(plotX - 7),
              y: U.r2(py),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 8.0,
              fill: T.inkMuted,
            })
          );
        });

        const xNeg = poles.x_neg ? "← " + U.trunc(poles.x_neg, 20) : "";
        const xPos = poles.x_pos ? U.trunc(poles.x_pos, 20) + " →" : "";
        if (xNeg) {
          Svg.appendChild(
            frame,
            ctx.text(xNeg, {
              x: U.r2(plotX),
              y: U.r2(plotY + plotH + 28),
              className: "k-serif",
              "font-style": "italic",
              "font-size": 8.4,
              fill: T.inkMuted,
            })
          );
        }
        Svg.appendChild(
          frame,
          ctx.text("PC1 (" + pc1Pct + ")", {
            x: U.r2(plotX + plotW / 2),
            y: U.r2(plotY + plotH + 28),
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": 8.4,
            "font-weight": "700",
            fill: T.ink,
          })
        );
        if (xPos) {
          Svg.appendChild(
            frame,
            ctx.text(xPos, {
              x: U.r2(plotX + plotW),
              y: U.r2(plotY + plotH + 28),
              "text-anchor": "end",
              className: "k-serif",
              "font-style": "italic",
              "font-size": 8.4,
              fill: T.inkMuted,
            })
          );
        }

        Svg.appendChild(
          frame,
          ctx.text("PC2 (" + pc2Pct + ")", {
            x: 13,
            y: U.r2(plotY + plotH / 2),
            "text-anchor": "middle",
            transform: "rotate(-90 13 " + U.r2(plotY + plotH / 2) + ")",
            className: "k-mono",
            "font-size": 8.4,
            "font-weight": "700",
            fill: T.ink,
          })
        );
      }
    );

    panel.clearInk();
    const clipId = "fields-topo-clip-" + Math.round(plotW) + "-" + Math.round(plotH);
    panel.appendInk("contours", (ink) => {
      const defs = ctx.el("defs", {}, [
        ctx.el("clipPath", { id: clipId }, [
          ctx.el("rect", {
            x: U.r2(plotX + 0.5),
            y: U.r2(plotY + 0.5),
            width: U.r2(plotW - 1),
            height: U.r2(plotH - 1),
          }),
        ]),
      ]);
      Svg.appendChild(ink, defs);

      const clipped = ctx.el("g", { "clip-path": "url(#" + clipId + ")" });

      fc.fields.forEach((f) => {
        const dimmed = fc.basinFocus != null && !f.focused;
        const fOpacity = dimmed ? 0.2 : 1;
        const clickAttrs = fc.onFocusBasin
          ? { className: "k-hit", onClick: () => fc.onFocusBasin(f.idx) }
          : {};
        const fg = ctx.el("g", Object.assign({ opacity: fOpacity }, clickAttrs));

        [
          { scale: 1.15, fillOp: isPaper ? 0.055 : 0.09 },
          { scale: 0.82, fillOp: isPaper ? 0.075 : 0.11 },
          { scale: 0.48, fillOp: isPaper ? 0.095 : 0.14 },
        ].forEach((shell) => {
          Svg.appendChild(
            fg,
            ctx.el("path", {
              d: ellipseDataPath(f.cx, f.cy, f.rx, f.ry, f.angleDeg, shell.scale, mapX, mapY),
              fill: f.color,
              "fill-opacity": shell.fillOp,
              stroke: "none",
            })
          );
        });

        if (f.grid && fc.gridX.length >= 2 && fc.gridY.length >= 2) {
          const iso = marchingContourPath(f.grid, fc.gridX, fc.gridY, 0.56, mapX, mapY);
          if (iso) {
            Svg.appendChild(
              fg,
              ctx.el("path", {
                d: iso,
                fill: "none",
                stroke: f.color,
                "stroke-opacity": isPaper ? 0.34 : 0.44,
                "stroke-width": 0.9,
                "stroke-dasharray": f.inPlane ? null : "2.5 2.5",
              })
            );
          }
        }

        Svg.appendChild(
          fg,
          ctx.el("path", {
            d: ellipseDataPath(f.cx, f.cy, f.rx, f.ry, f.angleDeg, 1.0, mapX, mapY),
            fill: "none",
            stroke: f.color,
            "stroke-opacity": f.focused ? 0.98 : f.inPlane ? 0.86 : 0.78,
            "stroke-width": f.focused ? 2.2 : f.inPlane ? 1.65 : 1.45,
            "stroke-dasharray": f.inPlane ? null : "5.5 3.5",
          })
        );

        const scx = mapX(f.cx);
        const scy = mapY(f.cy);
        const gNorm = Math.hypot(f.grad3d[0], f.grad3d[1]);
        if (gNorm > 0.08) {
          const gx2 = scx + (f.grad3d[0] / gNorm) * 16;
          const gy2 = scy - (f.grad3d[1] / gNorm) * 16;
          Svg.appendChild(
            fg,
            ctx.el("line", {
              x1: U.r2(scx),
              y1: U.r2(scy),
              x2: U.r2(gx2),
              y2: U.r2(gy2),
              stroke: f.color,
              "stroke-opacity": 0.55,
              "stroke-width": 1.0,
            })
          );
        }

        Svg.appendChild(
          fg,
          ctx.el("path", {
            d: Glyphs.fourPointStarPath(scx, scy, f.focused ? 7.2 : 5.8, f.focused ? 2.6 : 2.1),
            fill: f.color,
            stroke: T.paper,
            "stroke-width": 0.85,
          })
        );

        Svg.appendChild(clipped, fg);
      });

      if (fc.cent3d.length) {
        const upto = Math.min(fc.nowIdx, fc.cent3d.length - 1);
        if (upto >= 1) {
          const trailPts = [];
          for (let i = 0; i <= upto; i++) {
            const c3 = fc.cent3d[i];
            if (Array.isArray(c3)) trailPts.push([mapX(U.safeNum(c3[0], 0)), mapY(U.safeNum(c3[1], 0))]);
          }
          if (trailPts.length >= 2) {
            Svg.appendChild(
              clipped,
              ctx.el("path", {
                d: U.polylinePath(trailPts),
                fill: "none",
                stroke: T.inkMuted,
                "stroke-opacity": 0.55,
                "stroke-width": 1.1,
                "stroke-dasharray": "2.5 2.5",
              })
            );
          }
        }
        const curC = fc.cent3d[upto];
        if (Array.isArray(curC)) {
          const ccx = mapX(U.safeNum(curC[0], 0));
          const ccy = mapY(U.safeNum(curC[1], 0));
          Svg.appendChild(
            clipped,
            ctx.el("g", {}, [
              ctx.el("circle", {
                cx: U.r2(ccx),
                cy: U.r2(ccy),
                r: 5.8,
                fill: T.paper,
                "fill-opacity": 0.85,
                stroke: T.inkStrong,
                "stroke-width": 1.25,
              }),
              ctx.el("line", {
                x1: U.r2(ccx - 4.2),
                y1: U.r2(ccy),
                x2: U.r2(ccx + 4.2),
                y2: U.r2(ccy),
                stroke: T.inkStrong,
                "stroke-width": 1.1,
              }),
              ctx.el("line", {
                x1: U.r2(ccx),
                y1: U.r2(ccy - 4.2),
                x2: U.r2(ccx),
                y2: U.r2(ccy + 4.2),
                stroke: T.inkStrong,
                "stroke-width": 1.1,
              }),
            ])
          );
        }
      }

      Svg.appendChild(ink, clipped);
    });

    const activeIds = [];
    const obstacles = [];
    const labelItems = [];

    fc.fields.forEach((f) => {
      const sx = U.clamp(mapX(f.cx), plotX + 6, plotX + plotW - 6);
      const sy = U.clamp(mapY(f.cy), plotY + 6, plotY + plotH - 6);
      obstacles.push({ x: sx - 8, y: sy - 8, w: 16, h: 16 });
      const tag = f.code + " " + f.shortTitle + " · η" + pctInt(f.eta);
      const lw = Math.ceil(U.approxTextWidth(tag, 8.7, false) * 1.08 + 10);
      labelItems.push({
        kind: "field",
        key: "f:" + f.idx,
        ax: sx,
        ay: sy,
        w: lw,
        h: 15,
        text: tag,
        color: f.textCol,
        accent: f.color,
        inPlane: f.inPlane,
        dimmed: fc.basinFocus != null && !f.focused,
        priority: 120 + (f.focused ? 40 : 0) - f.idx,
        preferredAngles: [-90, 90, 0, 180, -45, 45, -135, 135],
      });
    });

    fc.curSpeakers.forEach((sp) => {
      if (!sp.hasSpoken) return;
      const sx = U.clamp(mapX(sp.x), plotX + 8, plotX + plotW - 8);
      const sy = U.clamp(mapY(sp.y), plotY + 8, plotY + plotH - 8);
      const dimmed = fc.focusSet.size > 0 && !sp.focused;
      const eid = "topo-spk:" + sp.sid;
      activeIds.push(eid);
      obstacles.push({ x: sx - 9, y: sy - 9, w: 18, h: 18 });

      panel.syncEntity(
        eid,
        {
          x: sx,
          y: sy,
          contentKey: T.name + ":" + fc.roundTag + ":" + (dimmed ? 0 : 1) + ":" + (sp.focused ? 1 : 0),
        },
        (g) => {
          const wrap = ctx.el("g", { opacity: dimmed ? 0.28 : 1 });
          Glyphs.drawVoiceGlyph(wrap, {
            cx: 0,
            cy: 0,
            role: sp.role,
            isProcedural: sp.isProcedural,
            anchoringNorm: sp.anchoringNorm,
            uptakeNorm: sp.uptakeNorm,
            active: sp.active,
            lowConfidence: false,
            baseRadius: sp.focused ? 6.0 : sp.isOrthogonal ? 5.6 : 4.8,
            color: sp.color,
            showArc: true,
            showAura: true,
            onClick: fc.onFocusSpeaker
              ? (e) => fc.onFocusSpeaker(sp.sid, !!(e && e.shiftKey))
              : null,
          });
          Svg.appendChild(g, wrap);
        }
      );

      const sTag = U.trunc(sp.shortName, 11);
      const sw = Math.ceil(U.approxTextWidth(sTag, 8.6, false) * 1.06 + 8);
      labelItems.push({
        kind: "speaker",
        key: "s:" + sp.sid,
        ax: sx,
        ay: sy,
        w: sw,
        h: 13.5,
        text: sTag,
        color: sp.isOrthogonal ? T.aubergine : T.inkStrong,
        accent: sp.color,
        dimmed,
        priority: (sp.focused ? 150 : 0) + (sp.isOrthogonal ? 90 : 40) - sp.idx * 0.5,
      });
    });

    const solved = Glyphs.solveBoxLabels(
      labelItems,
      { x: plotX + 4, y: plotY + 4, w: plotW - 8, h: plotH - 8 },
      obstacles
    );

    const lblId = "topo-labels";
    activeIds.push(lblId);
    panel.syncEntity(
      lblId,
      {
        x: 0,
        y: 0,
        contentKey: T.name + ":" + fc.roundTag + ":" + fc.focusSet.size + ":" + String(fc.basinFocus),
      },
      (g) => {
        solved.forEach((it) => {
          const box = it.box;
          const cx = box.x + box.w / 2;
          const cy = box.y + box.h / 2;
          const dist = Math.hypot(cx - it.ax, cy - it.ay);
          const nearX = U.clamp(it.ax, box.x, box.x + box.w);
          const nearY = U.clamp(it.ay, box.y, box.y + box.h);
          const wrap = ctx.el("g", { opacity: it.dimmed ? 0.25 : 1 });

          if (dist > 14) {
            Glyphs.curvedLeader(wrap, it.ax, it.ay, nearX, nearY, it.accent);
          }

          if (it.kind === "field") {
            Svg.appendChild(
              wrap,
              ctx.el("rect", {
                x: U.r2(box.x),
                y: U.r2(box.y),
                width: U.r2(box.w),
                height: U.r2(box.h),
                rx: 2,
                fill: T.paper,
                "fill-opacity": 0.9,
                stroke: it.accent,
                "stroke-opacity": 0.52,
                "stroke-width": 0.7,
                "stroke-dasharray": it.inPlane ? null : "3 2",
              })
            );
            Svg.appendChild(
              wrap,
              ctx.text(it.text, {
                x: U.r2(cx),
                y: U.r2(cy),
                dy: "0.35em",
                "text-anchor": "middle",
                className: "k-serif",
                "font-style": "italic",
                "font-size": 8.6,
                "font-weight": "700",
                fill: it.color,
              })
            );
          } else {
            Svg.appendChild(
              wrap,
              ctx.el("rect", {
                x: U.r2(box.x),
                y: U.r2(box.y),
                width: U.r2(box.w),
                height: U.r2(box.h),
                rx: 2,
                fill: T.paper,
                "fill-opacity": 0.86,
              })
            );
            Svg.appendChild(
              wrap,
              ctx.text(it.text, {
                x: U.r2(cx),
                y: U.r2(cy),
                dy: "0.35em",
                "text-anchor": "middle",
                className: "k-sans",
                "font-size": 8.5,
                "font-weight": "700",
                fill: it.color,
              })
            );
          }
          Svg.appendChild(g, wrap);
        });
      }
    );

    panel.pruneEntities(activeIds);
  }

  function renderElevationPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const fc = cfg.fc || buildFieldsContext(bundle, state);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isPaper = T.name === "paper";

    if (!fc.fields.length) {
      panel.mountFrame("fields-elev-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No PC3 elevation coordinates available");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const padL = 52;
    const padR = 16;
    const padT = 26;
    const padB = 38;
    const plotX = padL;
    const plotY = padT;
    const plotW = Math.max(100, w - padL - padR);
    const plotH = Math.max(100, h - padT - padB);
    const b = fc.bounds;

    const mapX = (vx) => plotX + ((vx - b.xMin) / Math.max(1e-6, b.xMax - b.xMin)) * plotW;
    const mapZ = (vz) => plotY + plotH - ((vz - b.zMin) / Math.max(1e-6, b.zMax - b.zMin)) * plotH;
    const yZero = mapZ(0);

    const xTicks = U.niceTicks(b.xMin, b.xMax, 5);
    const zTicks = U.niceTicks(b.zMin, b.zMax, 5);
    const pc1Pct = (U.safeNum(fc.evr[0], 0) * 100).toFixed(1) + "%";
    const pc3Pct = (U.safeNum(fc.evr[2], 0) * 100).toFixed(1) + "%";

    panel.mountFrame("fields-elev:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      Svg.appendChild(
        frame,
        ctx.text("Vertical tethers drop to z = 0 floor · Halo radius = PC3 separation", {
          x: U.r2(plotX),
          y: 13,
          dy: "0.35em",
          className: "k-mono",
          "font-size": 7.9,
          fill: T.inkMuted,
        })
      );

      Svg.appendChild(
        frame,
        ctx.el("rect", {
          x: U.r2(plotX),
          y: U.r2(plotY),
          width: U.r2(plotW),
          height: U.r2(Math.max(0, yZero - plotY)),
          fill: T.viridianSoft,
          "fill-opacity": isPaper ? 0.34 : 0.25,
        })
      );
      Svg.appendChild(
        frame,
        ctx.el("rect", {
          x: U.r2(plotX),
          y: U.r2(yZero),
          width: U.r2(plotW),
          height: U.r2(Math.max(0, plotY + plotH - yZero)),
          fill: T.terracottaSoft,
          "fill-opacity": isPaper ? 0.3 : 0.22,
        })
      );
      Svg.appendChild(
        frame,
        ctx.el("rect", {
          x: U.r2(plotX),
          y: U.r2(plotY),
          width: U.r2(plotW),
          height: U.r2(plotH),
          fill: "none",
          stroke: T.rule,
          "stroke-width": 0.75,
        })
      );

      xTicks.forEach((tv) => {
        const px = mapX(tv);
        if (px < plotX + 2 || px > plotX + plotW - 2) return;
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(px),
            y1: U.r2(plotY),
            x2: U.r2(px),
            y2: U.r2(plotY + plotH),
            stroke: T.ruleSoft,
            "stroke-width": 0.65,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text(U.fmt(tv, 1), {
            x: U.r2(px),
            y: U.r2(plotY + plotH + 13),
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": 8.0,
            fill: T.inkMuted,
          })
        );
      });

      zTicks.forEach((tv) => {
        const py = mapZ(tv);
        if (py < plotY + 2 || py > plotY + plotH - 2) return;
        const isZero = Math.abs(tv) < 1e-6;
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(plotX),
            y1: U.r2(py),
            x2: U.r2(plotX + plotW),
            y2: U.r2(py),
            stroke: isZero ? T.ruleHeavy : T.rule,
            "stroke-opacity": isZero ? 0.65 : 0.65,
            "stroke-width": isZero ? 1.25 : 0.6,
            "stroke-dasharray": isZero ? null : "2.5 3",
          })
        );
        Svg.appendChild(
          frame,
          ctx.text(signedFmt(tv, 1), {
            x: U.r2(plotX - 7),
            y: U.r2(py),
            dy: "0.35em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 8.0,
            "font-weight": isZero ? "700" : "400",
            fill: isZero ? T.inkStrong : T.inkMuted,
          })
        );
      });

      Svg.appendChild(
        frame,
        ctx.text("+PC3 UPPER", {
          x: U.r2(plotX + plotW - 6),
          y: U.r2(plotY + 12),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.5,
          "font-weight": "700",
          "letter-spacing": "0.08em",
          fill: T.viridian,
          opacity: 0.85,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("z = 0 FLOOR", {
          x: U.r2(plotX + 6),
          y: U.r2(yZero - 5),
          "text-anchor": "start",
          className: "k-mono",
          "font-size": 7.4,
          "font-weight": "700",
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("−PC3 LOWER", {
          x: U.r2(plotX + plotW - 6),
          y: U.r2(plotY + plotH - 7),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.5,
          "font-weight": "700",
          "letter-spacing": "0.08em",
          fill: T.terracotta,
          opacity: 0.85,
        })
      );

      Svg.appendChild(
        frame,
        ctx.text("PC1 (" + pc1Pct + ")", {
          x: U.r2(plotX + plotW / 2),
          y: U.r2(plotY + plotH + 28),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.4,
          "font-weight": "700",
          fill: T.ink,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("PC3 ELEVATION (" + pc3Pct + ")", {
          x: 13,
          y: U.r2(plotY + plotH / 2),
          "text-anchor": "middle",
          transform: "rotate(-90 13 " + U.r2(plotY + plotH / 2) + ")",
          className: "k-mono",
          "font-size": 8.4,
          "font-weight": "700",
          fill: T.ink,
        })
      );
    });

    panel.clearInk();
    panel.appendInk("tethers", (ink) => {
      fc.fields.forEach((f) => {
        const dimmed = fc.basinFocus != null && !f.focused;
        const sx = U.clamp(mapX(f.cx), plotX + 10, plotX + plotW - 10);
        const sz = U.clamp(mapZ(f.cz), plotY + 10, plotY + plotH - 10);
        const haloR = U.clamp(12 + f.pc3Fid * 24 + f.rx * 12, 14, 34);
        const clickAttrs = fc.onFocusBasin
          ? { className: "k-hit", onClick: () => fc.onFocusBasin(f.idx) }
          : {};
        const g = ctx.el("g", Object.assign({ opacity: dimmed ? 0.2 : 1 }, clickAttrs));

        Svg.appendChild(
          g,
          ctx.el("line", {
            x1: U.r2(sx),
            y1: U.r2(yZero),
            x2: U.r2(sx),
            y2: U.r2(sz),
            stroke: f.color,
            "stroke-opacity": 0.72,
            "stroke-width": f.focused ? 2.0 : 1.35,
            "stroke-dasharray": f.inPlane ? null : "3 2.5",
          })
        );
        Svg.appendChild(
          g,
          ctx.el("circle", {
            cx: U.r2(sx),
            cy: U.r2(yZero),
            r: 2.8,
            fill: f.color,
            stroke: T.paper,
            "stroke-width": 0.8,
          })
        );
        Svg.appendChild(
          g,
          ctx.el("circle", {
            cx: U.r2(sx),
            cy: U.r2(sz),
            r: U.r2(haloR),
            fill: f.color,
            "fill-opacity": isPaper ? 0.14 : 0.2,
            stroke: f.color,
            "stroke-opacity": f.focused ? 0.96 : 0.75,
            "stroke-width": f.focused ? 2.0 : 1.3,
            "stroke-dasharray": f.inPlane ? null : "4.5 3",
          })
        );
        Svg.appendChild(
          g,
          ctx.el("path", {
            d: Glyphs.fourPointStarPath(sx, sz, 5.4, 2.0),
            fill: f.color,
            stroke: T.paper,
            "stroke-width": 0.8,
          })
        );
        Svg.appendChild(ink, g);
      });

      if (fc.cent3d.length) {
        const curC = fc.cent3d[Math.min(fc.nowIdx, fc.cent3d.length - 1)];
        if (Array.isArray(curC)) {
          const ccx = U.clamp(mapX(U.safeNum(curC[0], 0)), plotX + 6, plotX + plotW - 6);
          const ccz = U.clamp(mapZ(U.safeNum(curC[2], 0)), plotY + 6, plotY + plotH - 6);
          Svg.appendChild(
            ink,
            ctx.el("g", {}, [
              ctx.el("circle", {
                cx: U.r2(ccx),
                cy: U.r2(ccz),
                r: 5.0,
                fill: T.paper,
                "fill-opacity": 0.9,
                stroke: T.inkStrong,
                "stroke-width": 1.15,
              }),
              ctx.el("line", {
                x1: U.r2(ccx - 3.5),
                y1: U.r2(ccz),
                x2: U.r2(ccx + 3.5),
                y2: U.r2(ccz),
                stroke: T.inkStrong,
                "stroke-width": 1.0,
              }),
              ctx.el("line", {
                x1: U.r2(ccx),
                y1: U.r2(ccz - 3.5),
                x2: U.r2(ccx),
                y2: U.r2(ccz + 3.5),
                stroke: T.inkStrong,
                "stroke-width": 1.0,
              }),
            ])
          );
        }
      }
    });

    const activeIds = [];
    const obstacles = [
      { x: plotX + plotW - 76, y: plotY + 2, w: 74, h: 16 },
      { x: plotX + plotW - 76, y: plotY + plotH - 18, w: 74, h: 16 },
      { x: plotX + 2, y: yZero - 16, w: 72, h: 14 },
    ];
    const labelItems = [];

    fc.fields.forEach((f) => {
      const sx = U.clamp(mapX(f.cx), plotX + 10, plotX + plotW - 10);
      const sz = U.clamp(mapZ(f.cz), plotY + 10, plotY + plotH - 10);
      obstacles.push({ x: sx - 8, y: sz - 8, w: 16, h: 16 });
      const tag = f.code + " z=" + signedFmt(f.cz, 2) + " · η" + pctInt(f.eta);
      const lw = Math.ceil(U.approxTextWidth(tag, 8.2, true) * 1.04 + 9);
      labelItems.push({
        kind: "field",
        key: "ef:" + f.idx,
        ax: sx,
        ay: sz,
        w: lw,
        h: 14.5,
        text: tag,
        color: f.textCol,
        accent: f.color,
        inPlane: f.inPlane,
        dimmed: fc.basinFocus != null && !f.focused,
        priority: 130 + (f.focused ? 30 : 0) - f.idx,
        preferredAngles: f.cz >= 0 ? [-90, -45, -135, 0, 180] : [90, 45, 135, 0, 180],
      });
    });

    const spokenList = fc.curSpeakers.filter((s) => s.hasSpoken);
    const maxSpkLabels = plotW < 420 ? 6 : 9;
    const zRanked = spokenList
      .slice()
      .sort((a, c) => {
        if (a.focused !== c.focused) return a.focused ? -1 : 1;
        if (a.isOrthogonal !== c.isOrthogonal) return a.isOrthogonal ? -1 : 1;
        return Math.abs(c.z) - Math.abs(a.z);
      })
      .slice(0, maxSpkLabels);
    const labelSpkSet = new Set(zRanked.map((s) => s.sid));

    spokenList.forEach((sp) => {
      const sx = U.clamp(mapX(sp.x), plotX + 8, plotX + plotW - 8);
      const sz = U.clamp(mapZ(sp.z), plotY + 8, plotY + plotH - 8);
      const dimmed = fc.focusSet.size > 0 && !sp.focused;
      const eid = "elev-spk:" + sp.sid;
      activeIds.push(eid);
      obstacles.push({ x: sx - 7, y: sz - 7, w: 14, h: 14 });

      panel.syncEntity(
        eid,
        {
          x: sx,
          y: sz,
          contentKey: T.name + ":" + fc.roundTag + ":" + (dimmed ? 0 : 1) + ":" + (sp.focused ? 1 : 0),
        },
        (g) => {
          const wrap = ctx.el("g", { opacity: dimmed ? 0.25 : 1 });
          if (sp.isOrthogonal || sp.focused) {
            Svg.appendChild(
              wrap,
              ctx.el("line", {
                x1: 0,
                y1: 0,
                x2: 0,
                y2: U.r2(yZero - sz),
                stroke: sp.color,
                "stroke-opacity": 0.48,
                "stroke-width": 1.0,
                "stroke-dasharray": "2 2",
              })
            );
          }
          Glyphs.drawVoiceGlyph(wrap, {
            cx: 0,
            cy: 0,
            role: sp.role,
            isProcedural: sp.isProcedural,
            anchoringNorm: sp.anchoringNorm,
            uptakeNorm: sp.uptakeNorm,
            active: sp.active,
            lowConfidence: false,
            baseRadius: sp.focused ? 5.2 : sp.isOrthogonal ? 5.0 : 4.2,
            color: sp.color,
            showArc: true,
            showAura: false,
            onClick: fc.onFocusSpeaker
              ? (e) => fc.onFocusSpeaker(sp.sid, !!(e && e.shiftKey))
              : null,
          });
          Svg.appendChild(g, wrap);
        }
      );

      if (labelSpkSet.has(sp.sid)) {
        const sTag = U.trunc(sp.shortName, 10);
        const sw = Math.ceil(U.approxTextWidth(sTag, 8.1, false) * 1.05 + 7);
        labelItems.push({
          kind: "speaker",
          key: "es:" + sp.sid,
          ax: sx,
          ay: sz,
          w: sw,
          h: 13,
          text: sTag,
          color: sp.isOrthogonal ? T.aubergine : T.inkStrong,
          accent: sp.color,
          dimmed,
          priority: (sp.focused ? 140 : 0) + (sp.isOrthogonal ? 95 : 35) + Math.abs(sp.z) * 20,
        });
      }
    });

    const solved = Glyphs.solveBoxLabels(
      labelItems,
      { x: plotX + 4, y: plotY + 16, w: plotW - 8, h: plotH - 28 },
      obstacles
    );

    const lblId = "elev-labels";
    activeIds.push(lblId);
    panel.syncEntity(
      lblId,
      {
        x: 0,
        y: 0,
        contentKey: T.name + ":" + fc.roundTag + ":" + fc.focusSet.size + ":" + String(fc.basinFocus),
      },
      (g) => {
        solved.forEach((it) => {
          const box = it.box;
          const cx = box.x + box.w / 2;
          const cy = box.y + box.h / 2;
          const nearX = U.clamp(it.ax, box.x, box.x + box.w);
          const nearY = U.clamp(it.ay, box.y, box.y + box.h);
          const dist = Math.hypot(cx - it.ax, cy - it.ay);
          const wrap = ctx.el("g", { opacity: it.dimmed ? 0.25 : 1 });

          if (dist > 13) {
            Glyphs.curvedLeader(wrap, it.ax, it.ay, nearX, nearY, it.accent);
          }

          Svg.appendChild(
            wrap,
            ctx.el("rect", {
              x: U.r2(box.x),
              y: U.r2(box.y),
              width: U.r2(box.w),
              height: U.r2(box.h),
              rx: 2,
              fill: T.paper,
              "fill-opacity": 0.9,
              stroke: it.kind === "field" ? it.accent : "none",
              "stroke-opacity": 0.5,
              "stroke-width": 0.65,
              "stroke-dasharray": it.kind === "field" && !it.inPlane ? "3 2" : null,
            })
          );
          Svg.appendChild(
            wrap,
            ctx.text(it.text, {
              x: U.r2(cx),
              y: U.r2(cy),
              dy: "0.35em",
              "text-anchor": "middle",
              className: it.kind === "field" ? "k-mono" : "k-sans",
              "font-size": it.kind === "field" ? 8.0 : 8.1,
              "font-weight": "700",
              fill: it.color,
            })
          );
          Svg.appendChild(g, wrap);
        });
      }
    );

    panel.pruneEntities(activeIds);
  }

  function overlapCellColor(v) {
    const u = U.clamp(U.safeNum(v, 0), 0, 1);
    const base = T.name === "paper" ? T.heatMid : T.strataWarm;
    if (u <= 0.5) return U.blendHex(base, T.viridian, (u / 0.5) * 0.72);
    return U.blendHex(U.blendHex(base, T.viridian, 0.72), T.indigo, ((u - 0.5) / 0.5) * 0.88);
  }

  function renderCoactivationPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const fc = cfg.fc || buildFieldsContext(bundle, state);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isPaper = T.name === "paper";
    const K = fc.fields.length;

    if (!K) {
      panel.mountFrame("fields-coact-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No field overlap matrix available");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const leftW = Math.round(w * 0.44);
    const divX = leftW;
    const rightX = divX + 18;
    const rightW = Math.max(240, w - rightX - 14);

    panel.mountFrame(
      "fields-coact:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name + ":" + String(fc.basinFocus),
      (frame) => {
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(divX),
            y1: 12,
            x2: U.r2(divX),
            y2: U.r2(h - 12),
            stroke: T.rule,
            "stroke-width": 0.75,
          })
        );

        Svg.appendChild(
          frame,
          ctx.text("FULL-d CO-ACTIVATION Ω & TURN ANGLE θ°", {
            x: 14,
            y: 18,
            className: "k-mono",
            "font-size": 8.4,
            "font-weight": "700",
            "letter-spacing": "0.08em",
            fill: T.inkStrong,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text("Diag: η & PC3 z", {
            x: U.r2(divX - 14),
            y: 18,
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 7.8,
            fill: T.inkMuted,
          })
        );

        const rowLblW = Math.min(116, Math.max(76, leftW * 0.25));
        const matTop = 44;
        const matBot = h - 34;
        const availMatW = Math.max(100, divX - 16 - (14 + rowLblW));
        const availMatH = Math.max(100, matBot - matTop);
        const cellSize = Math.min(availMatW / K, availMatH / K, 54);
        const matW = cellSize * K;
        const matH = cellSize * K;
        const matX = 14 + rowLblW + (availMatW - matW) * 0.25;
        const matY = matTop + (availMatH - matH) * 0.45;

        fc.fields.forEach((f, i) => {
          const cx = matX + (i + 0.5) * cellSize;
          const cy = matY + (i + 0.5) * cellSize;
          const dimmed = fc.basinFocus != null && !f.focused;
          const clickAttrs = fc.onFocusBasin
            ? { className: "k-hit", onClick: () => fc.onFocusBasin(f.idx) }
            : {};

          Svg.appendChild(
            frame,
            ctx.text(
              f.code,
              Object.assign(
                {
                  x: U.r2(cx),
                  y: U.r2(matY - 8),
                  "text-anchor": "middle",
                  className: "k-mono",
                  "font-size": 8.6,
                  "font-weight": "700",
                  fill: f.textCol,
                  opacity: dimmed ? 0.3 : 1,
                },
                clickAttrs
              )
            )
          );

          const rowG = ctx.el("g", Object.assign({ opacity: dimmed ? 0.3 : 1 }, clickAttrs));
          Svg.appendChild(
            rowG,
            ctx.el("circle", {
              cx: 18,
              cy: U.r2(cy),
              r: 3.1,
              fill: f.color,
            })
          );
          const lblChars = Math.max(7, Math.floor((matX - 28) / 5.4));
          Svg.appendChild(
            rowG,
            ctx.text(f.code + " " + U.trunc(f.shortTitle, lblChars), {
              x: 25,
              y: U.r2(cy),
              dy: "0.35em",
              className: "k-sans",
              "font-size": 8.4,
              "font-weight": f.focused ? "700" : "600",
              fill: f.focused ? f.textCol : T.ink,
            })
          );
          Svg.appendChild(frame, rowG);
        });

        for (let r = 0; r < K; r++) {
          for (let c = 0; c < K; c++) {
            const x = matX + c * cellSize;
            const y = matY + r * cellSize;
            const ov =
              Array.isArray(fc.ovMat[r]) && fc.ovMat[r][c] != null
                ? U.safeNum(fc.ovMat[r][c], r === c ? 1 : 0)
                : r === c
                  ? 1
                  : 0;
            const ang =
              Array.isArray(fc.angMat[r]) && fc.angMat[r][c] != null
                ? U.safeNum(fc.angMat[r][c], 0)
                : 0;
            const isDiag = r === c;
            const fR = fc.fields[r];
            const dimmed =
              fc.basinFocus != null && !fc.fields[r].focused && !fc.fields[c].focused;
            const cellFill = isDiag
              ? U.blendHex(T.strata, fR.color, isPaper ? 0.16 : 0.26)
              : overlapCellColor(ov);
            const inkCol = isDiag ? fR.textCol : contrastInk(cellFill);

            const cg = ctx.el("g", { opacity: dimmed ? 0.25 : 1 });
            Svg.appendChild(
              cg,
              ctx.el("rect", {
                x: U.r2(x + 0.6),
                y: U.r2(y + 0.6),
                width: U.r2(Math.max(2, cellSize - 1.2)),
                height: U.r2(Math.max(2, cellSize - 1.2)),
                fill: cellFill,
                stroke: isDiag ? fR.color : T.paper,
                "stroke-opacity": isDiag ? 0.75 : 0.6,
                "stroke-width": isDiag ? 1.15 : 0.8,
              })
            );

            if (cellSize >= 32) {
              const line1 = isDiag ? "η=" + pctInt(fR.eta) : "Ω=" + fmtFixed(ov, 2);
              const line2 = isDiag ? "z=" + signedFmt(fR.cz, 2) : Math.round(ang) + "°";
              const fs1 = cellSize >= 44 ? 8.1 : 7.3;
              const fs2 = cellSize >= 44 ? 7.5 : 6.8;
              Svg.appendChild(
                cg,
                ctx.text(line1, {
                  x: U.r2(x + cellSize / 2),
                  y: U.r2(y + cellSize * 0.37),
                  dy: "0.35em",
                  "text-anchor": "middle",
                  className: "k-mono",
                  "font-size": fs1,
                  "font-weight": "700",
                  fill: inkCol,
                })
              );
              Svg.appendChild(
                cg,
                ctx.text(line2, {
                  x: U.r2(x + cellSize / 2),
                  y: U.r2(y + cellSize * 0.68),
                  dy: "0.35em",
                  "text-anchor": "middle",
                  className: "k-mono",
                  "font-size": fs2,
                  fill: inkCol,
                  opacity: isDiag ? 0.92 : 0.85,
                })
              );
            } else if (cellSize >= 20) {
              Svg.appendChild(
                cg,
                ctx.text(isDiag ? pctInt(fR.eta) : fmtFixed(ov, 2), {
                  x: U.r2(x + cellSize / 2),
                  y: U.r2(y + cellSize / 2),
                  dy: "0.35em",
                  "text-anchor": "middle",
                  className: "k-mono",
                  "font-size": 7.2,
                  "font-weight": "700",
                  fill: inkCol,
                })
              );
            }
            Svg.appendChild(frame, cg);
          }
        }

        const barW = Math.min(160, matW);
        const barX = matX;
        const barY = h - 18;
        const steps = 16;
        for (let s = 0; s < steps; s++) {
          const u = s / (steps - 1);
          Svg.appendChild(
            frame,
            ctx.el("rect", {
              x: U.r2(barX + (s / steps) * barW),
              y: U.r2(barY - 4),
              width: U.r2(barW / steps + 0.6),
              height: 6,
              fill: overlapCellColor(u),
            })
          );
        }
        Svg.appendChild(
          frame,
          ctx.text("Ω=0", {
            x: U.r2(barX - 4),
            y: U.r2(barY),
            dy: "0.28em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 7.5,
            fill: T.inkMuted,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text("1.00", {
            x: U.r2(barX + barW + 4),
            y: U.r2(barY),
            dy: "0.28em",
            className: "k-mono",
            "font-size": 7.5,
            fill: T.inkMuted,
          })
        );

        Svg.appendChild(
          frame,
          ctx.text("FIELD FIDELITY DECOMPOSITION (η_in² + pc3² + res² = 100%)", {
            x: U.r2(rightX),
            y: 18,
            className: "k-mono",
            "font-size": 8.4,
            "font-weight": "700",
            "letter-spacing": "0.08em",
            fill: T.inkStrong,
          })
        );

        const legItems = [
          { label: "η_in²", col: T.indigo },
          { label: "pc3²", col: T.ochre },
          { label: "res²", col: T.stone },
        ];
        let lx = rightX + rightW;
        for (let li = legItems.length - 1; li >= 0; li--) {
          const item = legItems[li];
          const tw = U.approxTextWidth(item.label, 7.8, true);
          lx -= tw;
          Svg.appendChild(
            frame,
            ctx.text(item.label, {
              x: U.r2(lx),
              y: 18,
              className: "k-mono",
              "font-size": 7.8,
              "font-weight": "700",
              fill: item.col,
            })
          );
          lx -= 10;
          Svg.appendChild(
            frame,
            ctx.el("rect", {
              x: U.r2(lx),
              y: 11.5,
              width: 7,
              height: 7,
              fill: item.col,
            })
          );
          lx -= 10;
        }

        const cFieldW = Math.round(rightW * 0.24);
        const cTermsW = Math.round(rightW * 0.24);
        const cSplitW = Math.round(rightW * 0.34);
        const cZW = rightW - cFieldW - cTermsW - cSplitW;

        const xField = rightX;
        const xTerms = xField + cFieldW;
        const xSplit = xTerms + cTermsW;
        const xZ = xSplit + cSplitW;

        const tblTop = 34;
        const headH = 20;
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(rightX),
            y1: U.r2(tblTop),
            x2: U.r2(rightX + rightW),
            y2: U.r2(tblTop),
            stroke: T.ruleHeavy,
            "stroke-opacity": 0.45,
            "stroke-width": 1.0,
          })
        );

        [
          { text: "FIELD", x: xField, anchor: "start" },
          { text: "TOP TERMS", x: xTerms, anchor: "start" },
          { text: "η_in² · pc3² · res²", x: xSplit, anchor: "start" },
          { text: "PC3 ELEVATION z", x: xZ + cZW, anchor: "end" },
        ].forEach((hdr) => {
          Svg.appendChild(
            frame,
            ctx.text(hdr.text, {
              x: U.r2(hdr.x),
              y: U.r2(tblTop + 12),
              "text-anchor": hdr.anchor,
              className: "k-mono",
              "font-size": 7.6,
              "font-weight": "700",
              "letter-spacing": "0.07em",
              fill: T.inkMuted,
            })
          );
        });

        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(rightX),
            y1: U.r2(tblTop + headH),
            x2: U.r2(rightX + rightW),
            y2: U.r2(tblTop + headH),
            stroke: T.rule,
            "stroke-width": 0.85,
          })
        );

        const bodyTop = tblTop + headH + 2;
        const bodyH = Math.max(80, h - bodyTop - 26);
        const rowH = Math.min(52, bodyH / K);
        const maxAbsZ = Math.max(0.25, ...fc.fields.map((f) => Math.abs(f.cz)));

        fc.fields.forEach((f, idx) => {
          const ry = bodyTop + idx * rowH;
          const midY = ry + rowH * 0.5;
          const dimmed = fc.basinFocus != null && !f.focused;
          const clickAttrs = fc.onFocusBasin
            ? { className: "k-hit", onClick: () => fc.onFocusBasin(f.idx) }
            : {};
          const rg = ctx.el("g", Object.assign({ opacity: dimmed ? 0.25 : 1 }, clickAttrs));

          if (f.focused) {
            Svg.appendChild(
              rg,
              ctx.el("rect", {
                x: U.r2(rightX),
                y: U.r2(ry + 1),
                width: U.r2(rightW),
                height: U.r2(rowH - 2),
                fill: f.color,
                "fill-opacity": 0.08,
              })
            );
          }

          if (idx > 0) {
            Svg.appendChild(
              rg,
              ctx.el("line", {
                x1: U.r2(rightX),
                y1: U.r2(ry),
                x2: U.r2(rightX + rightW),
                y2: U.r2(ry),
                stroke: T.ruleSoft,
                "stroke-width": 0.7,
              })
            );
          }

          Svg.appendChild(
            rg,
            ctx.el("circle", {
              cx: U.r2(xField + 5),
              cy: U.r2(midY - 5),
              r: 3.3,
              fill: f.color,
            })
          );
          const fChars = Math.max(8, Math.floor((cFieldW - 22) / 5.5));
          Svg.appendChild(
            rg,
            ctx.text(f.code + " " + U.trunc(f.shortTitle, fChars), {
              x: U.r2(xField + 13),
              y: U.r2(midY - 5),
              dy: "0.35em",
              className: "k-sans",
              "font-size": 8.8,
              "font-weight": "700",
              fill: f.textCol,
            })
          );
          Svg.appendChild(
            rg,
            ctx.text(
              (f.inPlane ? "SOLID" : "DASHED") + " · η=" + pctInt(f.eta),
              {
                x: U.r2(xField + 13),
                y: U.r2(midY + 8),
                dy: "0.35em",
                className: "k-mono",
                "font-size": 7.5,
                fill: f.inPlane ? T.viridian : T.ochre,
              }
            )
          );

          const termsStr = f.terms.length ? f.terms.slice(0, 3).join(", ") : "—";
          const tChars = Math.max(10, Math.floor((cTermsW - 10) / 5.2));
          Svg.appendChild(
            rg,
            ctx.text(U.trunc(termsStr, tChars), {
              x: U.r2(xTerms + 2),
              y: U.r2(midY),
              dy: "0.35em",
              className: "k-serif",
              "font-style": "italic",
              "font-size": 8.7,
              fill: T.ink,
            })
          );

          const totalSq = Math.max(1e-6, f.etaSq + f.pc3Sq + f.resSq);
          const pEta = f.etaSq / totalSq;
          const pPc3 = f.pc3Sq / totalSq;
          const pRes = f.resSq / totalSq;
          const sBarW = Math.max(50, cSplitW - 16);
          const sBarH = 7.5;
          const sBarY = midY - 8.5;
          const w1 = sBarW * pEta;
          const w2 = sBarW * pPc3;
          const w3 = Math.max(0, sBarW - w1 - w2);

          Svg.appendChild(
            rg,
            ctx.el("rect", {
              x: U.r2(xSplit),
              y: U.r2(sBarY),
              width: U.r2(w1),
              height: sBarH,
              fill: T.indigo,
            })
          );
          Svg.appendChild(
            rg,
            ctx.el("rect", {
              x: U.r2(xSplit + w1),
              y: U.r2(sBarY),
              width: U.r2(w2),
              height: sBarH,
              fill: T.ochre,
            })
          );
          Svg.appendChild(
            rg,
            ctx.el("rect", {
              x: U.r2(xSplit + w1 + w2),
              y: U.r2(sBarY),
              width: U.r2(w3),
              height: sBarH,
              fill: T.stone,
              "fill-opacity": 0.65,
            })
          );
          Svg.appendChild(
            rg,
            ctx.text(
              Math.round(pEta * 100) +
                "%  ·  " +
                Math.round(pPc3 * 100) +
                "%  ·  " +
                Math.round(pRes * 100) +
                "%",
              {
                x: U.r2(xSplit),
                y: U.r2(midY + 8),
                dy: "0.35em",
                className: "k-mono",
                "font-size": 7.6,
                fill: T.inkMuted,
              }
            )
          );

          const zValW = 36;
          const zBarArea = Math.max(24, cZW - zValW - 10);
          const zMidX = xZ + zBarArea * 0.5;
          const zHalfW = zBarArea * 0.46;
          const zLen = (Math.abs(f.cz) / maxAbsZ) * zHalfW;
          const zCol = f.cz >= 0 ? T.viridian : T.terracotta;

          Svg.appendChild(
            rg,
            ctx.el("line", {
              x1: U.r2(zMidX),
              y1: U.r2(midY - 8),
              x2: U.r2(zMidX),
              y2: U.r2(midY + 8),
              stroke: T.ruleHeavy,
              "stroke-opacity": 0.45,
              "stroke-width": 0.85,
            })
          );
          Svg.appendChild(
            rg,
            ctx.el("rect", {
              x: U.r2(f.cz >= 0 ? zMidX : zMidX - zLen),
              y: U.r2(midY - 3.5),
              width: U.r2(Math.max(1.5, zLen)),
              height: 7,
              fill: zCol,
              "fill-opacity": 0.82,
            })
          );
          Svg.appendChild(
            rg,
            ctx.text(signedFmt(f.cz, 2), {
              x: U.r2(xZ + cZW),
              y: U.r2(midY),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 8.4,
              "font-weight": "700",
              fill: zCol,
            })
          );

          Svg.appendChild(frame, rg);
        });

        Svg.appendChild(
          frame,
          ctx.text("Solid contour when in-plane fidelity η ≥ 65%; dashed contour marks out-of-plane PC3/residual energy.", {
            x: U.r2(rightX),
            y: U.r2(h - 11),
            className: "k-serif",
            "font-style": "italic",
            "font-size": 8.2,
            fill: T.inkMuted,
          })
        );
      }
    );

    panel.clearInk();
    panel.pruneEntities([]);
  }

  function mountBroadsheetZone(svg, ctx, id, x, y, w, h, letter, heading, rightNote) {
    const bodyStart =
      Glyphs && typeof Glyphs.drawSectionHeader === "function"
        ? Glyphs.drawSectionHeader(svg, x, y, w, letter, heading, rightNote) + 4
        : y + 24;
    const bodyH = Math.max(60, y + h - bodyStart);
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
    const width = U.safeNum(cfg.width, 1200);
    const isDossierOpt = String(cfg.density || "").toLowerCase() === "dossier";
    const height = U.safeNum(cfg.height, isDossierOpt ? 1060 : 760);
    const isDossier = isDossierOpt || height >= 920;

    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "fields" });
    const fc = buildFieldsContext(bundle, state);

    const kpis = [
      {
        label: "CONCEPT FIELDS",
        value: String(fc.fields.length),
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "PC1+PC2+PC3",
        value: (fc.cumVar * 100).toFixed(1) + "%",
        accent: T.viridian,
        valueColor: T.inkStrong,
      },
      {
        label: "MAX PC3 SPAN",
        value: U.fmt(fc.maxPc3Span, 2),
        accent: T.ochre,
        valueColor: T.inkStrong,
      },
      {
        label: "MEAN η IN-PLANE",
        value: Math.round(fc.meanEta * 100) + "%",
        accent: fc.meanEta >= 0.65 ? T.viridian : T.terracotta,
        valueColor: fc.meanEta >= 0.65 ? T.viridian : T.terracotta,
      },
      {
        label: "VOICES",
        value: String(fc.curSpeakers.length),
        accent: T.aubergine,
        valueColor: T.inkStrong,
      },
    ];

    const dispute = String((fc.meta && fc.meta.center_of_disagreement) || "").trim();
    const subtitle = dispute
      ? "Dispute Axis: " + dispute
      : (fc.meta.title ? fc.meta.title + " · " : "") +
        "Macro-concept contour topography & PC3 elevation plane distinction";
    const domainTag = String((fc.meta && fc.meta.domain) || "DELIBERATION").toUpperCase();

    const mastBot =
      Glyphs && typeof Glyphs.drawMasthead === "function"
        ? Glyphs.drawMasthead(svg, width, {
            margin: 40,
            plateId: "PLATE XIV",
            domainTag,
            title: "Semantic Concept Fields & PC3 Planar Distinction",
            subtitle,
            metaRight: fc.roundTag + " · " + fc.backboneLabel + " · K=" + fc.fields.length,
            kpis,
            kpiCellWidth: 96,
          })
        : 106;

    const margin = 40;
    const totalW = width - margin * 2;
    const topY = mastBot + 10;
    const botY = height - 42;
    const bodyH = Math.max(220, botY - topY);
    const colGap = 18;
    const wA = Math.round((totalW - colGap) * 0.565);
    const wB = totalW - colGap - wA;

    if (isDossier) {
      const rowGap = 14;
      const row1H = Math.round((bodyH - rowGap) * 0.57);
      const row2H = bodyH - rowGap - row1H;
      const row2Y = topY + row1H + rowGap;

      const pA = mountBroadsheetZone(
        svg,
        ctx,
        "fields-topography",
        margin,
        topY,
        wA,
        row1H,
        "A",
        "PC1 × PC2 Semantic Floor Topography",
        fc.roundTag + " · Solid η≥65% · Dashed out-of-plane"
      );
      renderTopographyPanel(pA, bundle, state, { ctx, fc });

      const pB = mountBroadsheetZone(
        svg,
        ctx,
        "fields-elevation",
        margin + wA + colGap,
        topY,
        wB,
        row1H,
        "B",
        "PC1 × PC3 Side-Elevation Planar Distinction",
        "Span " + U.fmt(fc.maxPc3Span, 2) + " across PC3"
      );
      renderElevationPanel(pB, bundle, state, { ctx, fc });

      const pC = mountBroadsheetZone(
        svg,
        ctx,
        "fields-coactivation",
        margin,
        row2Y,
        totalW,
        row2H,
        "C",
        "Full-d Co-Activation Matrix & Fidelity Decomposition",
        "ZERO-PCA Ω_AB & θ° · CATALOGTREE TABLE"
      );
      renderCoactivationPanel(pC, bundle, state, { ctx, fc });
    } else {
      const pA = mountBroadsheetZone(
        svg,
        ctx,
        "fields-topography",
        margin,
        topY,
        wA,
        bodyH,
        "A",
        "PC1 × PC2 Semantic Floor Topography",
        fc.roundTag + " · Solid η≥65% · Dashed <65%"
      );
      renderTopographyPanel(pA, bundle, state, { ctx, fc });

      const pB = mountBroadsheetZone(
        svg,
        ctx,
        "fields-elevation",
        margin + wA + colGap,
        topY,
        wB,
        bodyH,
        "B",
        "PC1 × PC3 Side-Elevation Planar Distinction",
        "Span " + U.fmt(fc.maxPc3Span, 2)
      );
      renderElevationPanel(pB, bundle, state, { ctx, fc });
    }

    if (Glyphs && typeof Glyphs.drawColophon === "function") {
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "Topographic Mineral Contours (η_in ≥ 65% solid, < 65% dashed) · PC3 Elevation Drop-Tethers · Full-d Ω_AB & θ°",
        "PLATE XIV · CONCEPT FIELDS"
      );
    }

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("fields", "topography", renderTopographyPanel, {
      letter: "A",
      title: "PC1 × PC2 Semantic Floor Topography",
      rightNote: "CONTOUR FIDELITY · η_in",
      width: 640,
      height: 460,
    });
    Panels.register("fields", "elevation", renderElevationPanel, {
      letter: "B",
      title: "PC1 × PC3 Side-Elevation Planar Distinction",
      rightNote: "PC3 STRATA SEPARATION",
      width: 520,
      height: 460,
    });
    Panels.register("fields", "coactivation", renderCoactivationPanel, {
      letter: "C",
      title: "Full-d Co-Activation Matrix & Fidelity Decomposition",
      rightNote: "Ω_AB · θ° · η² + pc3² + res²",
      width: 1120,
      height: 360,
    });
  }

  return {
    render,
    panels: {
      topography: renderTopographyPanel,
      elevation: renderElevationPanel,
      coactivation: renderCoactivationPanel,
    },
  };
});
