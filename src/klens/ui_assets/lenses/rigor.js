(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.rigor = mod;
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

  function parsePair(item) {
    if (!item) return null;
    if (Array.isArray(item)) {
      return {
        a: String(item[0] != null ? item[0] : "—"),
        b: String(item[1] != null ? item[1] : "—"),
        delta: U.safeNum(item[2], 0),
      };
    }
    const rawDelta =
      item.delta != null ? item.delta : item.delta_cos != null ? item.delta_cos : item.value;
    return {
      a: String(item.short_a || item.speaker_a || item.a || item.from || "—"),
      b: String(item.short_b || item.speaker_b || item.b || item.to || "—"),
      delta: U.safeNum(rawDelta, 0),
    };
  }

  function relativeLuminance(hex) {
    const rgb = U.hexToRgb(hex);
    const lin = rgb.map((c) => {
      const s = c / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
  }

  function heatColor(val, maxAbs) {
    const u = U.clamp(val / Math.max(0.05, maxAbs), -1, 1);
    if (u >= 0) return U.blendHex(T.heatMid, T.viridian, Math.pow(u, 0.85) * 0.92);
    return U.blendHex(T.heatMid, T.terracotta, Math.pow(-u, 0.85) * 0.92);
  }

  function residualHeatColor(val, vmax) {
    const u = U.clamp(val / Math.max(0.25, vmax), 0, 1);
    const lowStop = T.name === "paper" ? T.paper : T.strataWarm;
    if (u <= 0.55) {
      return U.blendHex(lowStop, T.ochre, Math.pow(u / 0.55, 1.15));
    }
    return U.blendHex(T.ochre, T.terracotta, Math.pow((u - 0.55) / 0.45, 0.92));
  }

  function boxesOverlap(a, b, pad) {
    const p = pad || 0;
    return !(
      a.x + a.w + p <= b.x ||
      b.x + b.w + p <= a.x ||
      a.y + a.h + p <= b.y ||
      b.y + b.h + p <= a.y
    );
  }

  function formatConfPct(wfConf) {
    if (wfConf == null || !Number.isFinite(Number(wfConf))) return "—";
    return Math.round(U.clamp(Number(wfConf), 0, 1) * 100) + "%";
  }

  function formatTcert(tCert, lam2) {
    if (lam2 != null && Number.isFinite(Number(lam2)) && Number(lam2) >= 0.999) return "uncert";
    if (tCert == null || !Number.isFinite(Number(tCert))) return "—";
    return Math.round(Number(tCert)) + "r";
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
        ctx.text(U.trunc(message || "Insufficient data", 76), {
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

  function drawUnitDiskInset(layer, ctx, insX, insY, insW, insH, termEigs) {
    const dcx = insX + insW / 2;
    const dcy = insY + 15 + (insH - 19) / 2;
    const diskPxR = Math.max(18, Math.min(insW - 18, insH - 26) / 2);

    let maxMag = 1.15;
    for (let i = 0; i < termEigs.length; i++) {
      const e = termEigs[i];
      const m = Math.max(
        U.safeNum(e.mag, 0),
        Math.hypot(U.safeNum(e.real, 0), U.safeNum(e.imag, 0))
      );
      if (m * 1.14 > maxMag) maxMag = m * 1.14;
    }

    const unitPxR = (1.0 / maxMag) * diskPxR;
    const mapRe = (re) => dcx + (re / maxMag) * diskPxR;
    const mapIm = (im) => dcy - (im / maxMag) * diskPxR;
    const isPaper = T.name === "paper";

    const kids = [
      ctx.el("rect", {
        x: U.r2(insX),
        y: U.r2(insY),
        width: U.r2(insW),
        height: U.r2(insH),
        fill: T.paper,
        "fill-opacity": 0.95,
        stroke: T.rule,
        "stroke-width": 0.8,
      }),
      ctx.text("UNIT DISK λ", {
        x: U.r2(dcx),
        y: U.r2(insY + 10.5),
        "text-anchor": "middle",
        className: "k-mono",
        "font-size": 7.4,
        "font-weight": "700",
        "letter-spacing": "0.08em",
        fill: T.inkMuted,
      }),
      ctx.el("circle", {
        cx: U.r2(dcx),
        cy: U.r2(dcy),
        r: U.r2(unitPxR),
        fill: T.viridianSoft,
        "fill-opacity": isPaper ? 0.55 : 0.42,
      }),
      ctx.el("line", {
        x1: U.r2(dcx - diskPxR),
        y1: U.r2(dcy),
        x2: U.r2(dcx + diskPxR),
        y2: U.r2(dcy),
        stroke: T.ruleSoft,
        "stroke-width": 0.7,
      }),
      ctx.el("line", {
        x1: U.r2(dcx),
        y1: U.r2(dcy - diskPxR),
        x2: U.r2(dcx),
        y2: U.r2(dcy + diskPxR),
        stroke: T.ruleSoft,
        "stroke-width": 0.7,
      }),
      ctx.el("circle", {
        cx: U.r2(dcx),
        cy: U.r2(dcy),
        r: U.r2(unitPxR * 0.5),
        fill: "none",
        stroke: T.rule,
        "stroke-dasharray": "1.5 2",
        "stroke-width": 0.6,
      }),
      ctx.el("circle", {
        cx: U.r2(dcx),
        cy: U.r2(dcy),
        r: U.r2(unitPxR),
        fill: "none",
        stroke: T.inkFaint,
        "stroke-width": 0.85,
      }),
    ];

    for (let deg = 0; deg < 360; deg += 15) {
      const ang = (deg * Math.PI) / 180;
      const isCard = deg % 90 === 0;
      const tickIn = unitPxR - (isCard ? 3.2 : 1.8);
      const tickOut = unitPxR + (isCard ? 1.8 : 0.9);
      kids.push(
        ctx.el("line", {
          x1: U.r2(dcx + Math.cos(ang) * tickIn),
          y1: U.r2(dcy + Math.sin(ang) * tickIn),
          x2: U.r2(dcx + Math.cos(ang) * tickOut),
          y2: U.r2(dcy + Math.sin(ang) * tickOut),
          stroke: isCard ? T.inkMuted : T.inkFaint,
          "stroke-width": isCard ? 0.85 : 0.55,
          "stroke-opacity": isCard ? 0.85 : 0.6,
        })
      );
    }

    let subEig = null;
    for (let i = 0; i < termEigs.length; i++) {
      const ev = termEigs[i];
      if (!ev) continue;
      if (ev.is_subdominant) {
        subEig = ev;
        continue;
      }
      const ex = mapRe(U.safeNum(ev.real, 0));
      const ey = mapIm(U.safeNum(ev.imag, 0));
      if (ev.is_bias) {
        const arm = 2.4;
        kids.push(
          ctx.el("line", {
            x1: U.r2(ex - arm),
            y1: U.r2(ey - arm),
            x2: U.r2(ex + arm),
            y2: U.r2(ey + arm),
            stroke: T.stone,
            "stroke-width": 1.1,
          }),
          ctx.el("line", {
            x1: U.r2(ex - arm),
            y1: U.r2(ey + arm),
            x2: U.r2(ex + arm),
            y2: U.r2(ey - arm),
            stroke: T.stone,
            "stroke-width": 1.1,
          })
        );
      } else {
        kids.push(
          ctx.el("circle", {
            cx: U.r2(ex),
            cy: U.r2(ey),
            r: 2.2,
            fill: T.indigo,
            "fill-opacity": 0.82,
            stroke: T.paper,
            "stroke-width": 0.5,
          })
        );
      }
    }

    if (subEig) {
      const sx = mapRe(U.safeNum(subEig.real, 0));
      const sy = mapIm(U.safeNum(subEig.imag, 0));
      const starPath =
        Glyphs && typeof Glyphs.fourPointStarPath === "function"
          ? Glyphs.fourPointStarPath(sx, sy, 5.4, 1.9)
          : "";
      kids.push(
        ctx.el("circle", {
          cx: U.r2(sx),
          cy: U.r2(sy),
          r: 6.4,
          fill: "none",
          stroke: T.terracotta,
          "stroke-width": 0.95,
          "stroke-opacity": 0.68,
        }),
        starPath
          ? ctx.el("path", {
              d: starPath,
              fill: T.terracotta,
              stroke: T.paper,
              "stroke-width": 0.55,
            })
          : ctx.el("circle", {
              cx: U.r2(sx),
              cy: U.r2(sy),
              r: 3.6,
              fill: T.terracotta,
            })
      );
    }

    Svg.appendChild(layer, ctx.el("g", { className: "k-unit-disk" }, kids));
  }

  function renderStabilityPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const rData = (bundle && bundle.lenses && bundle.lenses.rigor) || {};
    const time = U.resolveTime(bundle, state || {});
    const roundMetrics = Array.isArray(rData.round_metrics) ? rData.round_metrics : [];
    const evalPts = roundMetrics.filter(
      (r) => r && r.lambda_2 != null && Number.isFinite(Number(r.lambda_2))
    );
    const termEigs = Array.isArray(rData.terminal_eigenvalues) ? rData.terminal_eigenvalues : [];
    const wfConf = rData.walk_forward_confidence;
    const wfConfPct = formatConfPct(wfConf);
    const isPaper = T.name === "paper";

    panel.mountFrame("stability-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      if (!evalPts.length) {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "Insufficient rounds for spectral stability");
        return;
      }

      const pX = 44;
      const pY = 14;
      const pW = Math.max(80, w - 58);
      const pH = Math.max(60, h - 54);
      const l2Vals = evalPts.map((r) => U.safeNum(r.lambda_2, 0));
      const maxL2 = Math.max(0.1, ...l2Vals);
      const yMin = 0;
      const yMax = Math.max(1.24, maxL2 * 1.18);
      const mapY = (v) => pY + pH - ((U.clamp(v, yMin, yMax) - yMin) / (yMax - yMin || 1)) * pH;
      const y085 = mapY(0.85);
      const y100 = mapY(1.0);

      Svg.appendChild(
        frame,
        ctx.el("g", {}, [
          ctx.el("rect", {
            x: U.r2(pX),
            y: U.r2(y085),
            width: U.r2(pW),
            height: U.r2(Math.max(0, pY + pH - y085)),
            fill: T.viridianSoft,
            "fill-opacity": isPaper ? 0.62 : 0.45,
          }),
          ctx.el("rect", {
            x: U.r2(pX),
            y: U.r2(y100),
            width: U.r2(pW),
            height: U.r2(Math.max(0, y085 - y100)),
            fill: T.ochreSoft,
            "fill-opacity": isPaper ? 0.65 : 0.48,
          }),
          ctx.el("rect", {
            x: U.r2(pX),
            y: U.r2(pY),
            width: U.r2(pW),
            height: U.r2(Math.max(0, y100 - pY)),
            fill: T.terracottaSoft,
            "fill-opacity": isPaper ? 0.65 : 0.5,
          }),
        ])
      );

      U.niceTicks(yMin, yMax, 5).forEach((tv) => {
        const gy = mapY(tv);
        if (gy < pY - 2 || gy > pY + pH + 2) return;
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(pX),
            y1: U.r2(gy),
            x2: U.r2(pX + pW),
            y2: U.r2(gy),
            stroke: T.ruleSoft,
            "stroke-width": 0.7,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text(U.fmt(tv, 2), {
            x: U.r2(pX - 7),
            y: U.r2(gy),
            dy: "0.35em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 8.4,
            fill: T.inkFaint,
          })
        );
      });

      Svg.appendChild(
        frame,
        ctx.el("g", {}, [
          ctx.el("line", {
            x1: U.r2(pX),
            y1: U.r2(y085),
            x2: U.r2(pX + pW),
            y2: U.r2(y085),
            stroke: T.ochre,
            "stroke-dasharray": "4 3",
            "stroke-width": 1.0,
            "stroke-opacity": 0.85,
          }),
          ctx.el("line", {
            x1: U.r2(pX),
            y1: U.r2(y100),
            x2: U.r2(pX + pW),
            y2: U.r2(y100),
            stroke: T.terracotta,
            "stroke-dasharray": "5 3",
            "stroke-width": 1.15,
            "stroke-opacity": 0.9,
          }),
          ctx.text("0.85", {
            x: U.r2(pX + 5),
            y: U.r2(y085 + 9.5),
            className: "k-mono",
            "font-size": 7.5,
            "font-weight": "700",
            fill: T.ochre,
          }),
          ctx.text("1.00", {
            x: U.r2(pX + 5),
            y: U.r2(y100 - 4),
            className: "k-mono",
            "font-size": 7.5,
            "font-weight": "700",
            fill: T.terracotta,
          }),
          ctx.text("Contractive (< 0.85)", {
            x: U.r2(pX + 7),
            y: U.r2(pY + pH - 6),
            className: "k-sans",
            "font-size": 8.0,
            "font-weight": "600",
            fill: T.viridian,
          }),
          ctx.text("Divergent (≥ 1.0)", {
            x: U.r2(pX + pW - 6),
            y: U.r2(pY + 11),
            "text-anchor": "end",
            className: "k-sans",
            "font-size": 8.0,
            "font-weight": "600",
            fill: T.terracotta,
          }),
          ctx.el("rect", {
            x: U.r2(pX),
            y: U.r2(pY),
            width: U.r2(pW),
            height: U.r2(pH),
            fill: "none",
            stroke: T.rule,
            "stroke-width": 0.75,
          }),
        ])
      );

      const ly = h - 10;
      const items = [
        { col: T.viridian, label: "<0.85 Contractive" },
        { col: T.ochre, label: "0.85–1.0 Metastable" },
        { col: T.terracotta, label: "≥1.0 Divergent · ✦ λ₂" },
      ];
      let lx = pX;
      items.forEach((it) => {
        Svg.appendChild(
          frame,
          ctx.el("circle", { cx: U.r2(lx + 3.5), cy: U.r2(ly), r: 2.8, fill: it.col })
        );
        Svg.appendChild(
          frame,
          ctx.text(it.label, {
            x: U.r2(lx + 10),
            y: U.r2(ly),
            dy: "0.35em",
            className: "k-sans",
            "font-size": 8.2,
            fill: T.inkMuted,
          })
        );
        lx += U.approxTextWidth(it.label, 8.2, false) + 22;
      });
    });

    if (!evalPts.length) return;

    const pX = 44;
    const pY = 14;
    const pW = Math.max(80, w - 58);
    const pH = Math.max(60, h - 54);
    const l2Vals = evalPts.map((r) => U.safeNum(r.lambda_2, 0));
    const maxL2 = Math.max(0.1, ...l2Vals);
    const yMin = 0;
    const yMax = Math.max(1.24, maxL2 * 1.18);
    const mapX = (i) =>
      evalPts.length === 1 ? pX + pW * 0.5 : pX + (i / (evalPts.length - 1)) * pW;
    const mapY = (v) => pY + pH - ((U.clamp(v, yMin, yMax) - yMin) / (yMax - yMin || 1)) * pH;
    const y085 = mapY(0.85);
    const y100 = mapY(1.0);
    const pts = evalPts.map((r, i) => [mapX(i), mapY(U.safeNum(r.lambda_2, 0))]);

    let peakIdx = 0;
    for (let i = 1; i < l2Vals.length; i++) {
      if (l2Vals[i] > l2Vals[peakIdx]) peakIdx = i;
    }

    let curPos = -1;
    for (let i = 0; i < evalPts.length; i++) {
      if (Number(evalPts[i].round_idx) === time.nowIdx) {
        curPos = i;
        break;
      }
    }

    panel.clearInk();
    panel.appendInk("stability-series", (ink) => {
      if (curPos >= 0) {
        const cxNow = mapX(curPos);
        Svg.appendChild(
          ink,
          ctx.el("line", {
            x1: U.r2(cxNow),
            y1: U.r2(pY),
            x2: U.r2(cxNow),
            y2: U.r2(pY + pH),
            stroke: T.ochre,
            "stroke-opacity": 0.72,
            "stroke-dasharray": "3 2",
            "stroke-width": 1.1,
          })
        );
      }

      if (pts.length >= 2) {
        Svg.appendChild(
          ink,
          ctx.el("path", {
            d: U.polylinePath(pts),
            fill: "none",
            stroke: T.indigo,
            "stroke-width": 2.15,
            "stroke-linejoin": "round",
          })
        );
      }

      const rawXIdxs = U.sampleIndices(evalPts.length, 9, curPos >= 0 ? [curPos] : []);
      const xTicks = [];
      rawXIdxs.forEach((si) => {
        const tx = mapX(si);
        const isEdgeOrNow = si === 0 || si === evalPts.length - 1 || si === curPos;
        if (xTicks.length && Math.abs(tx - xTicks[xTicks.length - 1].tx) < 28) {
          if (isEdgeOrNow && !xTicks[xTicks.length - 1].pinned) {
            xTicks[xTicks.length - 1] = { si, tx, pinned: true };
          }
          return;
        }
        xTicks.push({ si, tx, pinned: isEdgeOrNow });
      });
      xTicks.forEach(({ si, tx }) => {
        const pt = evalPts[si];
        const lbl = pt.round != null ? "R" + pt.round : "R" + (U.safeNum(pt.round_idx, si) + 1);
        Svg.appendChild(
          ink,
          ctx.text(lbl, {
            x: U.r2(tx),
            y: U.r2(pY + pH + 13),
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": 8.4,
            "font-weight": si === curPos ? "700" : "500",
            fill: si === curPos ? T.ochre : T.inkFaint,
          })
        );
      });
    });

    const dotKeep = new Set(
      U.sampleIndices(evalPts.length, 24, [peakIdx].concat(curPos >= 0 ? [curPos] : []))
    );
    const activeEntityIds = [];
    dotKeep.forEach((i) => {
      const v = l2Vals[i];
      const dotCol = v >= 1.0 ? T.terracotta : v >= 0.85 ? T.ochre : T.viridian;
      const isPeak = i === peakIdx;
      const eid = "l2:" + i;
      activeEntityIds.push(eid);
      panel.syncEntity(
        eid,
        { x: pts[i][0], y: pts[i][1], contentKey: dotCol + ":" + (isPeak ? 1 : 0) },
        (g) => {
          if (isPeak) {
            Svg.appendChild(
              g,
              ctx.el("circle", {
                cx: 0,
                cy: 0,
                r: 7.4,
                fill: "none",
                stroke: dotCol,
                "stroke-width": 1.15,
                "stroke-opacity": 0.78,
              })
            );
          }
          Svg.appendChild(
            g,
            ctx.el("circle", {
              cx: 0,
              cy: 0,
              r: isPeak ? 4.2 : 3.0,
              fill: dotCol,
              stroke: T.strata,
              "stroke-width": 1.0,
            })
          );
        }
      );
    });

    let insetBox = null;
    if (termEigs.length > 0 && pW >= 240 && pH >= 110) {
      const insW = Math.min(92, Math.max(74, Math.floor(pW * 0.2)));
      const insH = Math.min(92, Math.max(74, Math.floor(pH * 0.48)));
      const insX = pX + pW - insW - 6;
      const insY = pY + pH - insH - 6;
      insetBox = { x: insX, y: insY, w: insW, h: insH };
      activeEntityIds.push("unit-disk");
      panel.syncEntity("unit-disk", { x: 0, y: 0, contentKey: T.name + ":" + termEigs.length }, (g) => {
        drawUnitDiskInset(g, ctx, insX, insY, insW, insH, termEigs);
      });
    }

    const peakPt = evalPts[peakIdx];
    const peakVal = l2Vals[peakIdx];
    const peakCol = peakVal >= 1.0 ? T.terracotta : peakVal >= 0.85 ? T.ochre : T.viridian;
    const peakX = pts[peakIdx][0];
    const peakY = pts[peakIdx][1];
    const peakTcert = formatTcert(peakPt && peakPt.t_cert, peakVal);
    const peakLabel =
      "Peak |λ₂|=" + U.fmt(peakVal, 3) + " · T_cert=" + peakTcert + " · WF " + wfConfPct;
    const boxW = Math.min(pW - 14, Math.ceil(U.approxTextWidth(peakLabel, 8.1, true) + 12));
    const boxH = 19;

    const obstacles = [
      { x: pX + pW - 110, y: pY + 2, w: 108, h: 15 },
      { x: pX + 4, y: pY + pH - 16, w: 120, h: 15 },
      { x: pX + 3, y: y100 - 12, w: 30, h: 12 },
      { x: pX + 3, y: y085 + 1, w: 30, h: 12 },
    ];
    if (insetBox) {
      obstacles.push({
        x: insetBox.x - 6,
        y: insetBox.y - 6,
        w: insetBox.w + 12,
        h: insetBox.h + 12,
      });
    }

    const rawCands = [
      { x: peakX - boxW / 2, y: peakY + 28 },
      { x: peakX - boxW - 14, y: peakY + 26 },
      { x: pX + 24, y: y085 + 22 },
      { x: peakX - boxW + 20, y: peakY + 22 },
      { x: peakX - boxW / 2, y: peakY - boxH - 14 },
      { x: peakX - boxW - 12, y: peakY - boxH - 12 },
      { x: peakX + 12, y: peakY + 16 },
      { x: peakX + 12, y: peakY - boxH - 12 },
      { x: pX + 38, y: pY + 6 },
      { x: pX + 38, y: y085 + 14 },
    ];

    let bestBox = {
      x: U.clamp(peakX - boxW / 2, pX + 6, Math.max(pX + 6, pX + pW - boxW - 6)),
      y: U.clamp(peakY + 18, pY + 5, Math.max(pY + 5, pY + pH - boxH - 5)),
      w: boxW,
      h: boxH,
    };
    let bestScore = Infinity;
    for (let c = 0; c < rawCands.length; c++) {
      const bx = U.clamp(rawCands[c].x, pX + 6, Math.max(pX + 6, pX + pW - boxW - 6));
      const by = U.clamp(rawCands[c].y, pY + 5, Math.max(pY + 5, pY + pH - boxH - 5));
      const box = { x: bx, y: by, w: boxW, h: boxH };
      let score = 0;
      for (let o = 0; o < obstacles.length; o++) {
        if (boxesOverlap(box, obstacles[o], 2)) score += 10000;
      }
      if (boxesOverlap(box, { x: peakX - 9, y: peakY - 9, w: 18, h: 18 }, 0)) score += 320;
      if (y100 >= box.y - 4 && y100 <= box.y + box.h + 4) score += 60;
      if (y085 >= box.y - 2 && y085 <= box.y + box.h + 2) score += 22;
      for (let k = 0; k < pts.length; k++) {
        if (
          pts[k][0] >= box.x - 6 &&
          pts[k][0] <= box.x + box.w + 6 &&
          pts[k][1] >= box.y - 6 &&
          pts[k][1] <= box.y + box.h + 6
        ) {
          score += 140;
        }
      }
      score += 0.16 * Math.hypot(bx + boxW / 2 - peakX, by + boxH / 2 - peakY);
      if (score < bestScore) {
        bestScore = score;
        bestBox = box;
      }
    }

    const anchorX = U.clamp(peakX, bestBox.x + 6, bestBox.x + bestBox.w - 6);
    const anchorY = U.clamp(peakY, bestBox.y, bestBox.y + bestBox.h);
    activeEntityIds.push("peak-callout");
    panel.syncEntity("peak-callout", { x: 0, y: 0, contentKey: peakLabel + ":" + T.name }, (g) => {
      Svg.appendChild(
        g,
        ctx.el("line", {
          x1: U.r2(peakX),
          y1: U.r2(peakY),
          x2: U.r2(anchorX),
          y2: U.r2(anchorY),
          stroke: peakCol,
          "stroke-width": 0.9,
          "stroke-opacity": 0.72,
        })
      );
      Svg.appendChild(
        g,
        ctx.el("rect", {
          x: U.r2(bestBox.x),
          y: U.r2(bestBox.y),
          width: U.r2(bestBox.w),
          height: U.r2(bestBox.h),
          fill: T.paper,
          "fill-opacity": 0.95,
          stroke: peakCol,
          "stroke-opacity": 0.72,
          "stroke-width": 0.85,
        })
      );
      Svg.appendChild(
        g,
        ctx.text(U.trunc(peakLabel, Math.max(18, Math.floor((bestBox.w - 8) / 4.9))), {
          x: U.r2(bestBox.x + bestBox.w / 2),
          y: U.r2(bestBox.y + bestBox.h / 2),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.1,
          "font-weight": "700",
          fill: T.inkStrong,
        })
      );
    });

    panel.pruneEntities(activeEntityIds);
  }

  function renderWalkForwardPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isDossier = cfg.isDossier !== false;
    const rData = (bundle && bundle.lenses && bundle.lenses.rigor) || {};
    const wfSteps = Array.isArray(rData.walk_forward_steps) ? rData.walk_forward_steps : [];
    const time = U.resolveTime(bundle, state || {});
    const isPaper = T.name === "paper";

    panel.mountFrame("oos-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      if (wfSteps.length < 2) {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "Insufficient walk-forward steps");
        return;
      }

      const pX = 48;
      const pY = 14;
      const pW = Math.max(80, w - 64);
      const pH = Math.max(60, h - 54);
      const acts = wfSteps.map((s) => U.safeNum(s.actual_norm, 0));
      const preds = wfSteps.map((s) => U.safeNum(s.predicted_norm, 0));
      const vMin = Math.min(0, ...acts, ...preds);
      const vMax = Math.max(0.1, ...acts, ...preds) * 1.14;
      const mapWY = (v) => pY + pH - ((v - vMin) / (vMax - vMin || 1)) * pH;

      U.niceTicks(vMin, vMax, 5).forEach((tv) => {
        const gy = mapWY(tv);
        if (gy < pY - 2 || gy > pY + pH + 2) return;
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(pX),
            y1: U.r2(gy),
            x2: U.r2(pX + pW),
            y2: U.r2(gy),
            stroke: T.ruleSoft,
            "stroke-width": 0.75,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text(U.fmtCompact(tv), {
            x: U.r2(pX - 7),
            y: U.r2(gy),
            dy: "0.35em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 8.4,
            fill: T.inkFaint,
          })
        );
      });

      Svg.appendChild(
        frame,
        ctx.el("rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(pH),
          fill: "none",
          stroke: T.rule,
          "stroke-width": 0.75,
        })
      );

      const ly = h - 10;
      Svg.appendChild(
        frame,
        ctx.el("g", {}, [
          ctx.el("line", {
            x1: U.r2(pX),
            y1: U.r2(ly),
            x2: U.r2(pX + 16),
            y2: U.r2(ly),
            stroke: T.indigo,
            "stroke-width": 2.2,
          }),
          ctx.text("Observed ‖Δ(t)‖", {
            x: U.r2(pX + 21),
            y: U.r2(ly),
            dy: "0.35em",
            className: "k-sans",
            "font-size": 8.5,
            fill: T.inkMuted,
          }),
          ctx.el("line", {
            x1: U.r2(pX + 114),
            y1: U.r2(ly),
            x2: U.r2(pX + 130),
            y2: U.r2(ly),
            stroke: T.aubergine,
            "stroke-width": 1.9,
            "stroke-dasharray": "4 2.5",
          }),
          ctx.text("Causal 1-Step ‖Δ̂(t)‖", {
            x: U.r2(pX + 135),
            y: U.r2(ly),
            dy: "0.35em",
            className: "k-sans",
            "font-size": 8.5,
            fill: T.inkMuted,
          }),
          ctx.el("rect", {
            x: U.r2(pX + 244),
            y: U.r2(ly - 4),
            width: 11,
            height: 8,
            fill: T.aubergine,
            "fill-opacity": isPaper ? 0.16 : 0.22,
            stroke: T.aubergine,
            "stroke-opacity": 0.45,
            "stroke-width": 0.6,
          }),
          ctx.text("Residual", {
            x: U.r2(pX + 259),
            y: U.r2(ly),
            dy: "0.35em",
            className: "k-sans",
            "font-size": 8.5,
            fill: T.inkMuted,
          }),
        ])
      );
    });

    if (wfSteps.length < 2) return;

    const pX = 48;
    const pY = 14;
    const pW = Math.max(80, w - 64);
    const pH = Math.max(60, h - 54);
    const acts = wfSteps.map((s) => U.safeNum(s.actual_norm, 0));
    const preds = wfSteps.map((s) => U.safeNum(s.predicted_norm, 0));
    const vMin = Math.min(0, ...acts, ...preds);
    const vMax = Math.max(0.1, ...acts, ...preds) * 1.14;
    const mapWX = (i) => pX + (i / Math.max(1, wfSteps.length - 1)) * pW;
    const mapWY = (v) => pY + pH - ((v - vMin) / (vMax - vMin || 1)) * pH;

    const actPts = acts.map((v, i) => [mapWX(i), mapWY(v)]);
    const predPts = preds.map((v, i) => [mapWX(i), mapWY(v)]);
    const gapPoly = actPts
      .map((p) => U.r2(p[0]) + "," + U.r2(p[1]))
      .concat(predPts.slice().reverse().map((p) => U.r2(p[0]) + "," + U.r2(p[1])))
      .join(" ");

    let curStepPos = -1;
    for (let i = 0; i < wfSteps.length; i++) {
      if (Number(wfSteps[i].round_idx) === time.nowIdx) {
        curStepPos = i;
        break;
      }
    }

    panel.clearInk();
    panel.appendInk("oos-curves", (ink) => {
      if (curStepPos >= 0) {
        const cxNow = mapWX(curStepPos);
        Svg.appendChild(
          ink,
          ctx.el("line", {
            x1: U.r2(cxNow),
            y1: U.r2(pY),
            x2: U.r2(cxNow),
            y2: U.r2(pY + pH),
            stroke: T.ochre,
            "stroke-opacity": 0.72,
            "stroke-dasharray": "3 2",
            "stroke-width": 1.1,
          })
        );
      }

      Svg.appendChild(
        ink,
        ctx.el("polygon", {
          points: gapPoly,
          fill: T.aubergine,
          "fill-opacity": isPaper ? 0.12 : 0.18,
        })
      );
      Svg.appendChild(
        ink,
        ctx.el("path", {
          d: U.polylinePath(predPts),
          fill: "none",
          stroke: T.aubergine,
          "stroke-width": 1.9,
          "stroke-dasharray": "5 3",
        })
      );
      Svg.appendChild(
        ink,
        ctx.el("path", {
          d: U.polylinePath(actPts),
          fill: "none",
          stroke: T.indigo,
          "stroke-width": 2.25,
          "stroke-linejoin": "round",
        })
      );

      const xIdxs = U.sampleIndices(
        wfSteps.length,
        isDossier ? 8 : 6,
        curStepPos >= 0 ? [curStepPos] : []
      );
      xIdxs.forEach((si) => {
        const stp = wfSteps[si];
        const lbl =
          stp.round != null ? "R" + String(stp.round) : "R" + (U.safeNum(stp.round_idx, si) + 1);
        Svg.appendChild(
          ink,
          ctx.text(lbl, {
            x: U.r2(mapWX(si)),
            y: U.r2(pY + pH + 13),
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": 8.4,
            "font-weight": si === curStepPos ? "700" : "500",
            fill: si === curStepPos ? T.ochre : T.inkFaint,
          })
        );
      });
    });

    const stride = Math.max(1, Math.ceil(wfSteps.length / 18));
    const activeIds = [];
    for (let i = 0; i < wfSteps.length; i += stride) {
      const aid = "act:" + i;
      const pid = "pred:" + i;
      activeIds.push(aid, pid);
      panel.syncEntity(aid, { x: actPts[i][0], y: actPts[i][1], contentKey: T.name }, (g) => {
        Svg.appendChild(
          g,
          ctx.el("circle", {
            cx: 0,
            cy: 0,
            r: 3.0,
            fill: T.indigo,
            stroke: T.strata,
            "stroke-width": 0.9,
          })
        );
      });
      panel.syncEntity(pid, { x: predPts[i][0], y: predPts[i][1], contentKey: T.name }, (g) => {
        Svg.appendChild(
          g,
          ctx.el("circle", {
            cx: 0,
            cy: 0,
            r: 2.7,
            fill: T.strata,
            stroke: T.aubergine,
            "stroke-width": 1.25,
          })
        );
      });
    }
    panel.pruneEntities(activeIds);
  }

  function buildIsolationRowsAndCols(bundle, rData, focusSet, time) {
    const resMatrix = Array.isArray(rData.residual_matrix) ? rData.residual_matrix : [];
    const roundMetrics = Array.isArray(rData.round_metrics) ? rData.round_metrics : [];
    const ordIdsRaw = Array.isArray(rData.ordered_speaker_ids)
      ? rData.ordered_speaker_ids.map(Number)
      : [];
    const ordNamesRaw = Array.isArray(rData.ordered_short_speakers)
      ? rData.ordered_short_speakers
      : [];
    const ordFullRaw = Array.isArray(rData.ordered_speakers) ? rData.ordered_speakers : [];
    const persistence =
      rData.orthogonal_persistence && typeof rData.orthogonal_persistence === "object"
        ? rData.orthogonal_persistence
        : {};
    const bundleSpeakers = Array.isArray(bundle && bundle.speakers) ? bundle.speakers : [];

    const totalT = resMatrix.length;
    const totalN = totalT > 0 && Array.isArray(resMatrix[0]) ? resMatrix[0].length : 0;

    let allRows = [];
    if (totalN > 0) {
      const rowOrder = ordIdsRaw.length
        ? ordIdsRaw.filter((id) => Number.isFinite(id) && id >= 0 && id < totalN)
        : Array.from({ length: totalN }, (_, idx) => idx);

      allRows = rowOrder.map((origId, ordPos) => {
        const bSpk = bundleSpeakers[origId] || {};
        const fullName = String(ordFullRaw[ordPos] || bSpk.name || "Speaker " + origId);
        const shortName = String(ordNamesRaw[ordPos] || bSpk.short_name || fullName);
        let maxRes = 0;
        let sumRes = 0;
        for (let t = 0; t < totalT; t++) {
          const v = U.safeNum(resMatrix[t] && resMatrix[t][origId], 0);
          if (v > maxRes) maxRes = v;
          sumRes += v;
        }
        const meanRes = totalT > 0 ? sumRes / totalT : 0;
        const persistCount = U.safeNum(persistence[fullName], 0);
        return {
          ordPos,
          origId,
          fullName,
          shortName,
          maxRes,
          meanRes,
          persistCount,
        };
      });
    }

    let keptRows = allRows;
    if (allRows.length > 12) {
      const scored = allRows.map((row) => ({
        row,
        score:
          (focusSet.has(row.origId) ? 1e6 : 0) +
          row.maxRes * 0.65 +
          row.meanRes * 0.35 +
          (row.persistCount > 0 ? 0.05 : 0),
      }));
      scored.sort((a, b) => b.score - a.score);
      keptRows = scored
        .slice(0, 12)
        .map((s) => s.row)
        .sort((a, b) => a.ordPos - b.ordPos);
    }

    let keptCols = [];
    if (totalT <= 24) {
      for (let t = 0; t < totalT; t++) keptCols.push(t);
    } else {
      const sigCols = [];
      for (let t = 1; t < totalT; t++) {
        const rm = roundMetrics[t];
        if (rm && (rm.is_stat_ortho || U.safeNum(rm.mad_z, 0) >= 2.0)) {
          sigCols.push({ t, z: U.safeNum(rm.mad_z, 0) });
        }
      }
      sigCols.sort((a, b) => b.z - a.z);
      const mustInclude = sigCols.slice(0, 20).map((s) => s.t);
      if (time.nowIdx >= 0 && time.nowIdx < totalT) mustInclude.push(time.nowIdx);
      keptCols = U.sampleIndices(totalT, 24, mustInclude);
    }

    return { resMatrix, roundMetrics, allRows, keptRows, keptCols, totalT };
  }

  function renderIsolationHeatmapToArea(layer, ctx, x, y, w, h, bundle, state) {
    const st = state || {};
    const rData = (bundle && bundle.lenses && bundle.lenses.rigor) || {};
    const focusSet = U.normalizeFocus(st.focus);
    const time = U.resolveTime(bundle, st);
    const { resMatrix, roundMetrics, keptRows, keptCols } = buildIsolationRowsAndCols(
      bundle,
      rData,
      focusSet,
      time
    );

    if (!keptRows.length || !keptCols.length) {
      addEmptyNotice(layer, ctx, x + 12, y + 12, w - 24, h - 24, "No high-dim residual matrix available");
      return;
    }

    let vmax = 0.25;
    for (let r = 0; r < keptRows.length; r++) {
      const origId = keptRows[r].origId;
      for (let c = 0; c < keptCols.length; c++) {
        const v = U.safeNum(resMatrix[keptCols[c]] && resMatrix[keptCols[c]][origId], 0);
        if (v > vmax) vmax = v;
      }
    }

    const rowLabelW = Math.min(110, Math.max(82, Math.round(w * 0.18)));
    const cbarW = 50;
    const topPad = 12;
    const botAxisH = 34;
    const availW = Math.max(100, w - rowLabelW - cbarW - 30);
    const availH = Math.max(70, h - topPad - botAxisH);

    const nRows = keptRows.length;
    const nCols = keptCols.length;
    const cellW = availW / nCols;
    const cellH = Math.min(30, availH / nRows);
    const gridW = cellW * nCols;
    const gridH = cellH * nRows;
    const gridX = x + 10 + rowLabelW;
    const gridY = y + topPad + Math.floor((availH - gridH) * 0.5);
    const isPaper = T.name === "paper";
    const lowStop = isPaper ? T.paper : T.strataWarm;

    for (let r = 0; r < nRows; r++) {
      const row = keptRows[r];
      const isFoc = focusSet.has(row.origId);
      const clickAttrs =
        typeof st.onFocusSpeaker === "function"
          ? {
              className: "k-hit",
              onClick: (e) => st.onFocusSpeaker(row.origId, !!(e && e.shiftKey)),
            }
          : {};
      const rowLabel =
        row.persistCount >= 2
          ? U.trunc(row.shortName, 9) + " (×" + row.persistCount + ")"
          : U.trunc(row.shortName, 13);
      const ry = gridY + r * cellH + cellH / 2;

      Svg.appendChild(
        layer,
        ctx.text(
          rowLabel,
          Object.assign(
            {
              x: U.r2(gridX - 7),
              y: U.r2(ry),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-sans",
              "font-size": nRows > 10 ? 8.5 : 9.1,
              "font-weight": isFoc || row.persistCount >= 2 ? "700" : "500",
              fill: isFoc ? T.indigo : row.persistCount >= 2 ? T.inkStrong : T.inkMuted,
            },
            clickAttrs
          )
        )
      );

      for (let c = 0; c < nCols; c++) {
        const tCol = keptCols[c];
        const val = U.safeNum(resMatrix[tCol] && resMatrix[tCol][row.origId], 0);
        const cxCell = gridX + c * cellW;
        const cyCell = gridY + r * cellH;
        const col = residualHeatColor(val, vmax);

        Svg.appendChild(
          layer,
          ctx.el("rect", {
            x: U.r2(cxCell + 0.4),
            y: U.r2(cyCell + 0.4),
            width: U.r2(Math.max(1, cellW - 0.8)),
            height: U.r2(Math.max(1, cellH - 0.8)),
            fill: col,
            stroke: isFoc ? T.inkStrong : T.strata,
            "stroke-opacity": isFoc ? 0.55 : 0.72,
            "stroke-width": isFoc ? 0.9 : 0.55,
          })
        );

        const rm = roundMetrics[tCol];
        const isOrtho =
          tCol >= 1 &&
          rm &&
          ((rm.ortho_idx != null && Number(rm.ortho_idx) === row.origId) ||
            (rm.ortho_speaker && rm.ortho_speaker === row.fullName));
        if (isOrtho) {
          const mx = cxCell + cellW / 2;
          const my = cyCell + cellH / 2;
          const arm = Math.max(2.8, Math.min(4.8, Math.min(cellW, cellH) * 0.24));
          const lum = relativeLuminance(col);
          const xInk = isPaper
            ? lum < 0.36
              ? T.onAccent
              : T.inkStrong
            : lum > 0.36
              ? T.onAccent
              : T.inkStrong;
          const haloInk = xInk === T.inkStrong ? T.paper : T.inkStrong;
          Svg.appendChild(
            layer,
            ctx.el("g", {}, [
              ctx.el("line", {
                x1: U.r2(mx - arm),
                y1: U.r2(my - arm),
                x2: U.r2(mx + arm),
                y2: U.r2(my + arm),
                stroke: haloInk,
                "stroke-opacity": 0.65,
                "stroke-width": 2.9,
                "stroke-linecap": "round",
              }),
              ctx.el("line", {
                x1: U.r2(mx - arm),
                y1: U.r2(my + arm),
                x2: U.r2(mx + arm),
                y2: U.r2(my - arm),
                stroke: haloInk,
                "stroke-opacity": 0.65,
                "stroke-width": 2.9,
                "stroke-linecap": "round",
              }),
              ctx.el("line", {
                x1: U.r2(mx - arm),
                y1: U.r2(my - arm),
                x2: U.r2(mx + arm),
                y2: U.r2(my + arm),
                stroke: xInk,
                "stroke-width": 1.55,
                "stroke-linecap": "round",
              }),
              ctx.el("line", {
                x1: U.r2(mx - arm),
                y1: U.r2(my + arm),
                x2: U.r2(mx + arm),
                y2: U.r2(my - arm),
                stroke: xInk,
                "stroke-width": 1.55,
                "stroke-linecap": "round",
              }),
            ])
          );
        }
      }
    }

    const activeColPos = keptCols.indexOf(time.nowIdx);
    if (activeColPos >= 0) {
      Svg.appendChild(
        layer,
        ctx.el("rect", {
          x: U.r2(gridX + activeColPos * cellW + 0.4),
          y: U.r2(gridY + 0.4),
          width: U.r2(Math.max(1, cellW - 0.8)),
          height: U.r2(Math.max(1, gridH - 0.8)),
          fill: "none",
          stroke: T.ochre,
          "stroke-opacity": 0.85,
          "stroke-width": 1.35,
        })
      );
    }

    const colSlots = keptCols.map((tCol, c) => {
      const rm = roundMetrics[tCol] || {};
      const rNum = rm.round != null ? rm.round : tCol + 1;
      const zVal = rm.mad_z != null ? U.safeNum(rm.mad_z, 0) : null;
      const isSig = tCol >= 1 && (!!rm.is_stat_ortho || (zVal != null && zVal >= 2.0));
      const rText = "R" + rNum;
      const zText = tCol >= 1 && zVal != null ? "Z=" + U.fmt(zVal, 1) + (isSig ? "*" : "") : "";
      const cx = gridX + c * cellW + cellW / 2;
      const wNeeded = Math.max(
        U.approxTextWidth(rText, 8.0, true),
        zText ? U.approxTextWidth(zText, 7.4, true) : 0
      );
      const priority =
        (isSig ? 100 + (zVal || 0) : 0) +
        (c === 0 || c === nCols - 1 ? 40 : 0) +
        (tCol === time.nowIdx ? 35 : 0);
      return { c, tCol, cx, rText, zText, isSig, wNeeded, priority, show: false };
    });

    const byPrio = colSlots.slice().sort((a, b) => b.priority - a.priority || a.c - b.c);
    const chosenSpans = [];
    for (let i = 0; i < byPrio.length; i++) {
      const s = byPrio[i];
      const left = s.cx - s.wNeeded / 2 - 2;
      const right = s.cx + s.wNeeded / 2 + 2;
      let clashes = false;
      for (let j = 0; j < chosenSpans.length; j++) {
        if (!(right <= chosenSpans[j][0] || left >= chosenSpans[j][1])) {
          clashes = true;
          break;
        }
      }
      if (!clashes) {
        s.show = true;
        chosenSpans.push([left, right]);
      }
    }

    const rLabelY = gridY + gridH + 12;
    const zLabelY = gridY + gridH + 22.5;
    colSlots.forEach((s) => {
      if (!s.show) return;
      const isNow = s.tCol === time.nowIdx;
      Svg.appendChild(
        layer,
        ctx.text(s.rText, {
          x: U.r2(s.cx),
          y: U.r2(rLabelY),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.0,
          "font-weight": s.isSig || isNow ? "700" : "500",
          fill: isNow ? T.ochre : s.isSig ? T.terracotta : T.inkMuted,
        })
      );
      if (s.zText) {
        Svg.appendChild(
          layer,
          ctx.text(s.zText, {
            x: U.r2(s.cx),
            y: U.r2(zLabelY),
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": 7.4,
            "font-weight": s.isSig ? "700" : "500",
            fill: s.isSig ? T.terracotta : T.inkFaint,
          })
        );
      }
    });

    const cbX = gridX + gridW + 12;
    const cbY = gridY;
    const cbH = gridH;
    const gradId = "klens-rigor-res-cbar";
    Svg.appendChild(
      layer,
      ctx.el("g", {}, [
        ctx.el("defs", {}, [
          ctx.el("linearGradient", { id: gradId, x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, [
            ctx.el("stop", { offset: "0%", "stop-color": T.terracotta }),
            ctx.el("stop", { offset: "48%", "stop-color": T.ochre }),
            ctx.el("stop", { offset: "100%", "stop-color": lowStop }),
          ]),
        ]),
        ctx.el("rect", {
          x: U.r2(cbX),
          y: U.r2(cbY),
          width: 9,
          height: U.r2(cbH),
          fill: "url(#" + gradId + ")",
          stroke: T.rule,
          "stroke-width": 0.75,
        }),
        ctx.text(U.fmt(vmax, 2), {
          x: U.r2(cbX + 13),
          y: U.r2(cbY + 6),
          className: "k-mono",
          "font-size": 7.9,
          fill: T.terracotta,
        }),
        ctx.text(U.fmt(vmax / 2, 2), {
          x: U.r2(cbX + 13),
          y: U.r2(cbY + cbH / 2),
          dy: "0.35em",
          className: "k-mono",
          "font-size": 7.9,
          fill: T.ochre,
        }),
        ctx.text("0.00", {
          x: U.r2(cbX + 13),
          y: U.r2(cbY + cbH - 2),
          className: "k-mono",
          "font-size": 7.9,
          fill: T.inkFaint,
        }),
      ])
    );
  }

  function renderMadZToArea(layer, ctx, x, y, w, h, bundle, state, maxRows, isDossier) {
    const st = state || {};
    const rData = (bundle && bundle.lenses && bundle.lenses.rigor) || {};
    const madBars = Array.isArray(rData.mad_z_bars) ? rData.mad_z_bars : [];
    const focusSet = U.normalizeFocus(st.focus);
    const profiles =
      Glyphs && typeof Glyphs.buildSpeakerProfileMap === "function"
        ? Glyphs.buildSpeakerProfileMap(bundle)
        : new Map();

    const sortedMad = madBars.slice().sort((a, b) => U.safeNum(b.mad_z, 0) - U.safeNum(a.mad_z, 0));
    let shownMad = sortedMad;
    if (sortedMad.length > maxRows) {
      const keep = new Set();
      sortedMad.forEach((b) => {
        if (focusSet.has(Number(b.speaker_id))) keep.add(Number(b.speaker_id));
      });
      for (let i = 0; i < sortedMad.length && keep.size < maxRows; i++) {
        keep.add(Number(sortedMad[i].speaker_id));
      }
      shownMad = sortedMad.filter((b) => keep.has(Number(b.speaker_id)));
    }

    if (!shownMad.length) {
      addEmptyNotice(layer, ctx, x + 12, y + 12, w - 24, h - 24, "No MAD Z isolation data");
      return;
    }

    const mTop = y + 20;
    const mBot = y + h - 22;
    const mH = Math.max(70, mBot - mTop);
    const nameW = isDossier ? Math.min(118, Math.max(96, Math.round(w * 0.29))) : 126;
    const valW = 44;
    const barX = x + 12 + nameW;
    const barW = Math.max(72, w - 24 - nameW - valW);
    const zMax = Math.max(2.6, ...shownMad.map((b) => U.safeNum(b.mad_z, 0))) * 1.12;
    const mapZ = (z) => barX + (U.clamp(z, 0, zMax) / zMax) * barW;

    U.niceTicks(0, zMax, 4).forEach((zv) => {
      const gx = mapZ(zv);
      Svg.appendChild(
        layer,
        ctx.el("line", {
          x1: U.r2(gx),
          y1: U.r2(mTop),
          x2: U.r2(gx),
          y2: U.r2(mBot),
          stroke: T.ruleSoft,
          "stroke-width": 0.75,
        })
      );
      Svg.appendChild(
        layer,
        ctx.text(U.fmt(zv, 1), {
          x: U.r2(gx),
          y: U.r2(mBot + 13),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.2,
          fill: T.inkFaint,
        })
      );
    });

    const z2X = mapZ(2.0);
    Svg.appendChild(
      layer,
      ctx.el("g", {}, [
        ctx.el("line", {
          x1: U.r2(z2X),
          y1: U.r2(mTop - 2),
          x2: U.r2(z2X),
          y2: U.r2(mBot),
          stroke: T.terracotta,
          "stroke-opacity": 0.85,
          "stroke-dasharray": "4 2.5",
          "stroke-width": 1.2,
        }),
        ctx.text("Z = 2.0", {
          x: U.r2(z2X),
          y: U.r2(mTop - 6),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.0,
          "font-weight": "700",
          fill: T.terracotta,
        }),
      ])
    );

    const rH = mH / shownMad.length;
    const bThick = Math.min(12.5, Math.max(5.5, rH * 0.56));
    const glyphR = U.clamp(rH * 0.24, 3.1, 4.0);
    const maxNameChars = isDossier ? 11 : 13;

    shownMad.forEach((b, idx) => {
      const sid = Number(b.speaker_id);
      const z = U.safeNum(b.mad_z, 0);
      const focused = focusSet.has(sid);
      const dimmed = focusSet.size > 0 && !focused;
      const ry = mTop + idx * rH + rH / 2;
      const prof = profiles.get(sid) || {};
      const role = prof.role || (b.is_orthogonal ? "Orthogonal" : "Consensus");
      const isProcedural = Boolean(prof.isProcedural);
      const roleCol =
        Glyphs && typeof Glyphs.roleColor === "function"
          ? Glyphs.roleColor(role, isProcedural)
          : T.indigo;
      const barCol = z >= 2.0 ? T.terracotta : z >= 1.2 ? T.ochre : T.indigo;
      const bw = Math.max(2, mapZ(z) - barX);
      const clickAttrs =
        typeof st.onFocusSpeaker === "function"
          ? {
              className: "k-hit",
              onClick: (e) => st.onFocusSpeaker(sid, !!(e && e.shiftKey)),
            }
          : {};
      const zDisp = Math.abs(z) < 0.005 ? "0.00" : U.fmt(z, 2);

      const rowG = ctx.el("g", Object.assign({ opacity: dimmed ? 0.25 : 1 }, clickAttrs));
      if (focused) {
        Svg.appendChild(
          rowG,
          ctx.el("rect", {
            x: U.r2(x + 6),
            y: U.r2(ry - rH * 0.45),
            width: U.r2(w - 12),
            height: U.r2(rH * 0.9),
            fill: roleCol,
            "fill-opacity": 0.1,
          })
        );
      }

      if (Glyphs && typeof Glyphs.drawVoiceGlyph === "function") {
        Glyphs.drawVoiceGlyph(rowG, {
          cx: x + 17,
          cy: ry,
          role,
          isProcedural,
          anchoringNorm: prof.anchoringNorm != null ? prof.anchoringNorm : 0.45,
          uptakeNorm: prof.uptakeNorm != null ? prof.uptakeNorm : 0.35,
          active: true,
          lowConfidence: false,
          baseRadius: glyphR,
          color: roleCol,
          showArc: rH >= 22,
          showAura: false,
        });
      } else {
        Svg.appendChild(
          rowG,
          ctx.el("circle", { cx: U.r2(x + 17), cy: U.r2(ry), r: 3, fill: roleCol })
        );
      }

      Svg.appendChild(
        rowG,
        ctx.text(U.speakerName(b, maxNameChars), {
          x: U.r2(x + 28),
          y: U.r2(ry),
          dy: "0.35em",
          className: "k-sans",
          "font-size": rH < 17 ? 8.6 : 9.2,
          "font-weight": focused || z >= 2.0 ? "700" : "500",
          fill: focused ? T.inkStrong : T.ink,
        })
      );
      Svg.appendChild(
        rowG,
        ctx.el("rect", {
          x: U.r2(barX),
          y: U.r2(ry - bThick / 2),
          width: U.r2(bw),
          height: U.r2(bThick),
          fill: barCol,
          "fill-opacity": focused ? 0.96 : 0.8,
        })
      );
      Svg.appendChild(
        rowG,
        ctx.text(zDisp, {
          x: U.r2(x + w - 10),
          y: U.r2(ry),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.9,
          "font-weight": z >= 2.0 ? "700" : "500",
          fill: barCol,
        })
      );
      Svg.appendChild(layer, rowG);
    });
  }

  function renderIsolationPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const mode = cfg.submode || (w >= 620 ? "combined" : "heatmap");
    const maxRows = cfg.maxRows || 14;
    const isDossier = cfg.isDossier !== false;

    panel.mountFrame("iso-frame:" + mode + ":" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      if (mode === "combined") {
        const splitX = Math.round(w * 0.62);
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(splitX),
            y1: 10,
            x2: U.r2(splitX),
            y2: U.r2(h - 10),
            stroke: T.rule,
            "stroke-width": 0.75,
          })
        );
      }
    });

    panel.clearInk();
    panel.appendInk("iso-content", (ink) => {
      if (mode === "mad") {
        renderMadZToArea(ink, ctx, 0, 0, w, h, bundle, state, maxRows, isDossier);
      } else if (mode === "combined") {
        const splitX = Math.round(w * 0.62);
        renderIsolationHeatmapToArea(ink, ctx, 0, 0, splitX - 4, h, bundle, state);
        renderMadZToArea(ink, ctx, splitX + 4, 0, w - splitX - 4, h, bundle, state, maxRows, isDossier);
      } else {
        renderIsolationHeatmapToArea(ink, ctx, 0, 0, w, h, bundle, state);
      }
    });
  }

  function renderDeltaCosinePanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const st = state || {};
    const w = panel.rect.width;
    const h = panel.rect.height;
    const rData = (bundle && bundle.lenses && bundle.lenses.rigor) || {};
    const focusSet = U.normalizeFocus(st.focus);
    const ordIds = Array.isArray(rData.ordered_speaker_ids)
      ? rData.ordered_speaker_ids.map(Number)
      : [];
    const ordNames = Array.isArray(rData.ordered_short_speakers) ? rData.ordered_short_speakers : [];
    const matrix = Array.isArray(rData.delta_cosine_matrix) ? rData.delta_cosine_matrix : [];
    const topConv = Array.isArray(rData.top_converged_pairs) ? rData.top_converged_pairs : [];
    const topPol = Array.isArray(rData.top_polarized_pairs) ? rData.top_polarized_pairs : [];

    const nMat = matrix.length;
    let keepIndices = [];
    if (nMat <= 14) {
      for (let i = 0; i < nMat; i++) keepIndices.push(i);
    } else {
      const scored = [];
      for (let i = 0; i < nMat; i++) {
        const sid = ordIds[i];
        let mag = 0;
        const row = matrix[i] || [];
        for (let j = 0; j < row.length; j++) {
          if (i !== j) mag += Math.abs(U.safeNum(row[j], 0));
        }
        scored.push({ idx: i, score: (focusSet.has(sid) ? 1e6 : 0) + mag });
      }
      scored.sort((a, b) => b.score - a.score);
      keepIndices = scored
        .slice(0, 14)
        .map((s) => s.idx)
        .sort((a, b) => a - b);
    }

    const showCallouts = w >= 660;
    const calloutW = showCallouts ? Math.min(340, Math.max(240, Math.round(w * 0.31))) : 0;
    const heatAreaW = showCallouts ? w - calloutW - 28 : w;
    const dividerX = heatAreaW + 10;
    const calloutX = heatAreaW + 20;

    panel.mountFrame("delta-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      if (showCallouts) {
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(dividerX),
            y1: 10,
            x2: U.r2(dividerX),
            y2: U.r2(h - 10),
            stroke: T.rule,
            "stroke-width": 0.75,
          })
        );
      }
    });

    panel.clearInk();
    panel.appendInk("delta-matrix", (ink) => {
      const kMat = keepIndices.length;
      if (kMat >= 2) {
        let maxAbsDelta = 0.05;
        for (let a = 0; a < kMat; a++) {
          for (let b = 0; b < kMat; b++) {
            if (a === b) continue;
            const v = Math.abs(
              U.safeNum(matrix[keepIndices[a]] && matrix[keepIndices[a]][keepIndices[b]], 0)
            );
            if (v > maxAbsDelta) maxAbsDelta = v;
          }
        }

        const rowLabelW = Math.min(106, Math.max(76, Math.round(heatAreaW * 0.16)));
        const colLabelH = Math.min(54, Math.max(40, Math.round(h * 0.16)));
        const cbarW = 54;
        const maxGridW = Math.max(80, heatAreaW - rowLabelW - cbarW - 26);
        const maxGridH = Math.max(80, h - colLabelH - 18);
        const cellH = Math.max(12, Math.min(28, Math.floor(Math.min(maxGridW, maxGridH) / kMat)));
        const cellW =
          cellH >= 25 ? cellH : Math.min(Math.floor(maxGridW / kMat), Math.max(cellH, 25));
        const gridW = cellW * kMat;
        const gridH = cellH * kMat;
        const gridX = 12 + rowLabelW + Math.max(0, Math.floor((maxGridW - gridW) * 0.35));
        const gridY = colLabelH + Math.max(4, Math.floor((maxGridH - gridH) * 0.4));
        const isPaper = T.name === "paper";
        const cellFs = Math.max(7.1, Math.min(9.2, cellH * 0.36, (cellW - 2.2) / 3.05));

        for (let a = 0; a < kMat; a++) {
          const origA = keepIndices[a];
          const sidA = ordIds[origA];
          const nameA = U.trunc(ordNames[origA] || "S" + origA, 13);
          const isFocA = focusSet.has(sidA);
          const clickA =
            typeof st.onFocusSpeaker === "function" && Number.isFinite(sidA)
              ? {
                  className: "k-hit",
                  onClick: (e) => st.onFocusSpeaker(sidA, !!(e && e.shiftKey)),
                }
              : {};

          Svg.appendChild(
            ink,
            ctx.text(
              nameA,
              Object.assign(
                {
                  x: U.r2(gridX - 7),
                  y: U.r2(gridY + a * cellH + cellH / 2),
                  dy: "0.35em",
                  "text-anchor": "end",
                  className: "k-sans",
                  "font-size": kMat > 11 ? 8.3 : 9.0,
                  "font-weight": isFocA ? "700" : "500",
                  fill: isFocA ? T.indigo : T.inkMuted,
                },
                clickA
              )
            )
          );

          const colX = gridX + a * cellW + cellW / 2;
          const colY = gridY - 6;
          Svg.appendChild(
            ink,
            ctx.text(U.trunc(nameA, 10), {
              x: U.r2(colX),
              y: U.r2(colY),
              "text-anchor": "start",
              transform: "rotate(-36 " + U.r2(colX) + " " + U.r2(colY) + ")",
              className: "k-sans",
              "font-size": kMat > 11 ? 8.1 : 8.7,
              "font-weight": isFocA ? "700" : "500",
              fill: isFocA ? T.indigo : T.inkMuted,
            })
          );

          for (let b = 0; b < kMat; b++) {
            const origB = keepIndices[b];
            const cxCell = gridX + b * cellW;
            const cyCell = gridY + a * cellH;
            if (a === b) {
              Svg.appendChild(
                ink,
                ctx.el("rect", {
                  x: U.r2(cxCell + 0.4),
                  y: U.r2(cyCell + 0.4),
                  width: U.r2(cellW - 0.8),
                  height: U.r2(cellH - 0.8),
                  fill: T.strataWarm,
                  stroke: T.ruleSoft,
                  "stroke-width": 0.55,
                })
              );
              Svg.appendChild(
                ink,
                ctx.el("circle", {
                  cx: U.r2(cxCell + cellW / 2),
                  cy: U.r2(cyCell + cellH / 2),
                  r: 1.3,
                  fill: T.stone,
                })
              );
              continue;
            }
            const val = U.safeNum(matrix[origA] && matrix[origA][origB], 0);
            const col = heatColor(val, maxAbsDelta);
            const isFocCell = isFocA || focusSet.has(ordIds[origB]);
            Svg.appendChild(
              ink,
              ctx.el("rect", {
                x: U.r2(cxCell + 0.4),
                y: U.r2(cyCell + 0.4),
                width: U.r2(cellW - 0.8),
                height: U.r2(cellH - 0.8),
                fill: col,
                stroke: isFocCell ? T.inkStrong : T.strata,
                "stroke-opacity": isFocCell ? 0.6 : 0.72,
                "stroke-width": isFocCell ? 0.95 : 0.55,
              })
            );
            if (kMat <= 14 && cellH >= 14) {
              const cleanVal = Math.abs(val) < 0.005 ? 0 : val;
              const cellTxt = (cleanVal >= 0 ? "+" : "-") + Math.abs(cleanVal).toFixed(2);
              const lum = relativeLuminance(col);
              const txtInk = isPaper
                ? lum < 0.34
                  ? T.onAccent
                  : T.inkStrong
                : lum > 0.34
                  ? T.onAccent
                  : T.inkStrong;
              Svg.appendChild(
                ink,
                ctx.text(cellTxt, {
                  x: U.r2(cxCell + cellW / 2),
                  y: U.r2(cyCell + cellH / 2),
                  dy: "0.35em",
                  "text-anchor": "middle",
                  className: "k-mono",
                  "font-size": U.r2(cellFs),
                  "font-weight": Math.abs(val) >= 0.45 ? "700" : "600",
                  fill: txtInk,
                })
              );
            }
          }
        }

        const cbX = gridX + gridW + 14;
        const cbY = gridY;
        const cbH = gridH;
        const gradId = "klens-rigor-cbar";
        Svg.appendChild(
          ink,
          ctx.el("g", {}, [
            ctx.el("defs", {}, [
              ctx.el("linearGradient", { id: gradId, x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, [
                ctx.el("stop", { offset: "0%", "stop-color": T.viridian }),
                ctx.el("stop", { offset: "50%", "stop-color": T.heatMid }),
                ctx.el("stop", { offset: "100%", "stop-color": T.terracotta }),
              ]),
            ]),
            ctx.el("rect", {
              x: U.r2(cbX),
              y: U.r2(cbY),
              width: 9,
              height: U.r2(cbH),
              fill: "url(#" + gradId + ")",
              stroke: T.rule,
              "stroke-width": 0.75,
            }),
            ctx.text("+" + U.fmt(maxAbsDelta, 2), {
              x: U.r2(cbX + 13),
              y: U.r2(cbY + 6),
              className: "k-mono",
              "font-size": 8.0,
              fill: T.viridian,
            }),
            ctx.text("0.00", {
              x: U.r2(cbX + 13),
              y: U.r2(cbY + cbH / 2),
              dy: "0.35em",
              className: "k-mono",
              "font-size": 8.0,
              fill: T.inkFaint,
            }),
            ctx.text("-" + U.fmt(maxAbsDelta, 2), {
              x: U.r2(cbX + 13),
              y: U.r2(cbY + cbH - 2),
              className: "k-mono",
              "font-size": 8.0,
              fill: T.terracotta,
            }),
          ])
        );
      } else {
        addEmptyNotice(ink, ctx, 12, 12, heatAreaW - 24, h - 24, "Insufficient speakers for shift matrix");
      }

      if (showCallouts) {
        const tableGap = 16;
        const tableH = Math.floor((h - 28 - tableGap) / 2);
        const drawTabularPairs = (bx, by, bw, bh, boxTitle, list, color) => {
          const g = ctx.el("g", {}, [
            ctx.el("line", {
              x1: U.r2(bx),
              y1: U.r2(by),
              x2: U.r2(bx + bw),
              y2: U.r2(by),
              stroke: color,
              "stroke-width": 1.6,
            }),
            ctx.text(boxTitle, {
              x: U.r2(bx),
              y: U.r2(by + 15),
              className: "k-mono",
              "font-size": 8.4,
              "font-weight": "700",
              "letter-spacing": "0.08em",
              fill: color,
            }),
            ctx.text("ΔS_ij", {
              x: U.r2(bx + bw),
              y: U.r2(by + 15),
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 8.0,
              fill: T.inkFaint,
            }),
            ctx.el("line", {
              x1: U.r2(bx),
              y1: U.r2(by + 22),
              x2: U.r2(bx + bw),
              y2: U.r2(by + 22),
              stroke: T.rule,
              "stroke-width": 0.7,
            }),
          ]);

          const parsed = list.map(parsePair).filter(Boolean).slice(0, 4);
          if (!parsed.length) {
            Svg.appendChild(
              g,
              ctx.text("No notable pairs detected", {
                x: U.r2(bx),
                y: U.r2(by + bh * 0.56),
                className: "k-sans",
                "font-size": 9.4,
                fill: T.inkFaint,
              })
            );
          } else {
            const startY = by + 25;
            const stepY = Math.max(18, (bh - 27) / parsed.length);
            parsed.forEach((p, idx) => {
              const ry = startY + idx * stepY + stepY * 0.5;
              const pairLabel = U.trunc(p.a, 14) + " ↔ " + U.trunc(p.b, 14);
              if (idx > 0) {
                Svg.appendChild(
                  g,
                  ctx.el("line", {
                    x1: U.r2(bx),
                    y1: U.r2(startY + idx * stepY),
                    x2: U.r2(bx + bw),
                    y2: U.r2(startY + idx * stepY),
                    stroke: T.ruleSoft,
                    "stroke-width": 0.6,
                  })
                );
              }
              Svg.appendChild(
                g,
                ctx.text(pairLabel, {
                  x: U.r2(bx + 2),
                  y: U.r2(ry),
                  dy: "0.35em",
                  className: "k-sans",
                  "font-size": 9.6,
                  fill: T.ink,
                })
              );
              Svg.appendChild(
                g,
                ctx.text((p.delta >= 0 ? "+" : "") + U.fmt(p.delta, 3), {
                  x: U.r2(bx + bw - 2),
                  y: U.r2(ry),
                  dy: "0.35em",
                  "text-anchor": "end",
                  className: "k-mono",
                  "font-size": 9.6,
                  "font-weight": "700",
                  fill: color,
                })
              );
            });
          }
          Svg.appendChild(ink, g);
        };

        drawTabularPairs(
          calloutX,
          12,
          calloutW - 8,
          tableH,
          "TOP CONVERGED PAIRS (+ΔS)",
          topConv,
          T.viridian
        );
        drawTabularPairs(
          calloutX,
          12 + tableH + tableGap,
          calloutW - 8,
          tableH,
          "TOP POLARIZED PAIRS (−ΔS)",
          topPol,
          T.terracotta
        );
      }
    });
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
    const st = state || {};
    const width = U.safeNum(cfg.width, 1200);
    const defaultH = cfg.density === "dossier" ? 1120 : 760;
    const height = U.safeNum(cfg.height, defaultH);
    const isDossier = cfg.density === "dossier" || height >= 960;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "rigor" });

    const meta = (bundle && bundle.meta) || {};
    const rData = (bundle && bundle.lenses && bundle.lenses.rigor) || {};
    const focusSet = U.normalizeFocus(st.focus);
    const time = U.resolveTime(bundle, st);

    const roundMetrics = Array.isArray(rData.round_metrics) ? rData.round_metrics : [];
    const wfSteps = Array.isArray(rData.walk_forward_steps) ? rData.walk_forward_steps : [];
    const madBars = Array.isArray(rData.mad_z_bars) ? rData.mad_z_bars : [];
    const ordIds = Array.isArray(rData.ordered_speaker_ids)
      ? rData.ordered_speaker_ids.map(Number)
      : [];
    const matrix = Array.isArray(rData.delta_cosine_matrix) ? rData.delta_cosine_matrix : [];
    const resMatrix = Array.isArray(rData.residual_matrix) ? rData.residual_matrix : [];

    const wfConf = rData.walk_forward_confidence;
    const wfErr = rData.walk_forward_error;
    const wfConfPct = formatConfPct(wfConf);
    const maxMadZ = madBars.length ? Math.max(...madBars.map((b) => U.safeNum(b.mad_z, 0))) : 0;

    const evalPts = roundMetrics.filter(
      (r) => r && r.lambda_2 != null && Number.isFinite(Number(r.lambda_2))
    );
    const lastPt = evalPts.length ? evalPts[evalPts.length - 1] : null;
    const finalL2 = lastPt ? U.safeNum(lastPt.lambda_2, 0) : null;
    const finalTcert = formatTcert(lastPt && lastPt.t_cert, finalL2);
    const l2Accent =
      finalL2 == null
        ? T.indigo
        : finalL2 >= 1.0
          ? T.terracotta
          : finalL2 >= 0.85
            ? T.ochre
            : T.viridian;
    const confAccent =
      wfConf != null && Number(wfConf) < 0.5 ? T.ochre : T.viridian;

    const kpis = [];
    if (finalL2 != null) {
      kpis.push({
        label: "SPECTRAL |λ₂|",
        value: U.fmt(finalL2, 3),
        accent: l2Accent,
        valueColor: l2Accent,
      });
    }
    kpis.push(
      {
        label: "T_CERT / WF",
        value: finalTcert + " · " + wfConfPct,
        accent: confAccent,
        valueColor: T.inkStrong,
      },
      {
        label: "OOS REL ERR",
        value: wfErr != null ? U.fmt(wfErr, 3) : "—",
        accent: T.aubergine,
        valueColor: T.inkStrong,
      },
      {
        label: "MAX MAD Z",
        value: U.fmt(maxMadZ, 2),
        accent: maxMadZ >= 2.0 ? T.terracotta : T.indigo,
        valueColor: maxMadZ >= 2.0 ? T.terracotta : T.inkStrong,
      }
    );

    const disputeAxis = meta.center_of_disagreement
      ? String(meta.center_of_disagreement).trim()
      : "";
    const subtitle = disputeAxis
      ? "Dispute Axis: " + disputeAxis
      : (meta.title ? U.trunc(meta.title, 42) + " · " : "") +
        "Zero-PCA full-space |λ₂(t)|, walk-forward forecast, d_i(t) isolation & ΔS_ij shifts";
    const nSpk = Math.max(madBars.length, ordIds.length, (bundle && bundle.speakers ? bundle.speakers.length : 0));
    const nRnd = Math.max(roundMetrics.length, resMatrix.length, time.nRounds);
    const domainTag = String(meta.domain || "DELIBERATION").toUpperCase();

    const mastBot =
      Glyphs && typeof Glyphs.drawMasthead === "function"
        ? Glyphs.drawMasthead(svg, width, {
            margin: 40,
            plateId: "PLATE VII",
            domainTag,
            title: "Spectral Rigor & Full-Space Shifts",
            subtitle,
            metaRight: "N=" + nSpk + " · T=" + nRnd + " · FULL-D",
            kpis,
            kpiCellWidth: 108,
          })
        : 106;

    const margin = 40;
    const totalW = width - margin * 2;
    const topY = mastBot + 12;
    const botY = height - 42;
    const bodyH = Math.max(200, botY - topY);

    if (
      !wfSteps.length &&
      !madBars.length &&
      !matrix.length &&
      !roundMetrics.length &&
      !resMatrix.length
    ) {
      addEmptyNotice(svg, ctx, margin, topY, totalW, bodyH, "No full-space rigor metrics available");
      if (Glyphs && typeof Glyphs.drawColophon === "function") {
        Glyphs.drawColophon(
          svg,
          width,
          height,
          "KLens Archival Observatory · Full-Space Koopman Validation",
          "PLATE VII · RIGOR"
        );
      }
      return svg;
    }

    const stabRight =
      finalL2 != null
        ? "|λ₂|=" + U.fmt(finalL2, 3) + " · T_cert=" + finalTcert + " · WF Conf " + wfConfPct
        : "No stability trajectory";
    const oosRight = "WF Conf " + wfConfPct + " · Rel Err " + U.fmt(wfErr, 3);
    const isoMeta = buildIsolationRowsAndCols(bundle, rData, focusSet, time);
    const isoNotes = ["d_i(t)"];
    if (isoMeta.keptRows.length < isoMeta.allRows.length) {
      isoNotes.push("Top " + isoMeta.keptRows.length + "/" + isoMeta.allRows.length);
    }
    if (isoMeta.keptCols.length < isoMeta.totalT) {
      isoNotes.push(isoMeta.keptCols.length + "/" + isoMeta.totalT + "r");
    }
    isoNotes.push("× Ortho · * Z≥2");
    const isoRight = isoNotes.join(" · ");

    const madOmit = Math.max(0, madBars.length - 14);
    const madRight =
      madOmit > 0 ? "Top 14 · +" + madOmit + " more · Z=2.0 rule" : "Z = 2.0 Terracotta rule";
    const nMat = matrix.length;
    const shownMat = Math.min(14, nMat);
    const matRight =
      (shownMat < nMat
        ? "Top " + shownMat + "/" + nMat + " active"
        : nMat + "×" + nMat + " lossless ΔS_ij") + " · Viridian +Conv / Terracotta −Pol";

    if (isDossier) {
      const rowGap = 14;
      const colGap = 18;
      const availH = bodyH - rowGap * 2;
      const row1H = Math.round(availH * 0.28);
      const row2H = Math.round(availH * 0.315);
      const row3H = availH - row1H - row2H;

      const row1Y = topY;
      const row2Y = row1Y + row1H + rowGap;
      const row3Y = row2Y + row2H + rowGap;

      const r1LeftW = Math.round((totalW - colGap) * 0.5);
      const r1RightW = totalW - colGap - r1LeftW;
      const r1RightX = margin + r1LeftW + colGap;

      const r2LeftW = Math.round((totalW - colGap) * 0.615);
      const r2RightW = totalW - colGap - r2LeftW;
      const r2RightX = margin + r2LeftW + colGap;

      const pA = mountBroadsheetZone(
        svg,
        ctx,
        "rigor-stability",
        margin,
        row1Y,
        r1LeftW,
        row1H,
        "A",
        "Spectral Stability & Terminal Unit Disk",
        stabRight
      );
      renderStabilityPanel(pA, bundle, st, { ctx, isDossier: true });

      const pB = mountBroadsheetZone(
        svg,
        ctx,
        "rigor-oos",
        r1RightX,
        row1Y,
        r1RightW,
        row1H,
        "B",
        "Walk-Forward Out-of-Sample Forecast",
        oosRight
      );
      renderWalkForwardPanel(pB, bundle, st, { ctx, isDossier: true });

      const pC = mountBroadsheetZone(
        svg,
        ctx,
        "rigor-isolation-heat",
        margin,
        row2Y,
        r2LeftW,
        row2H,
        "C",
        "High-Dim Isolation Rhythm & MAD Z",
        isoRight
      );
      renderIsolationPanel(pC, bundle, st, { ctx, submode: "heatmap", isDossier: true });

      const pD = mountBroadsheetZone(
        svg,
        ctx,
        "rigor-isolation-mad",
        r2RightX,
        row2Y,
        r2RightW,
        row2H,
        "D",
        "Terminal Isolation MAD Z",
        madRight
      );
      renderIsolationPanel(pD, bundle, st, { ctx, submode: "mad", maxRows: 14, isDossier: true });

      const pE = mountBroadsheetZone(
        svg,
        ctx,
        "rigor-delta-matrix",
        margin,
        row3Y,
        totalW,
        row3H,
        "E",
        "Pairwise Full-Space Cosine Shift Matrix",
        matRight
      );
      renderDeltaCosinePanel(pE, bundle, st, { ctx, isDossier: true });
    } else {
      const rowGap = 12;
      const colGap = 16;
      const topH = Math.round((bodyH - rowGap) * 0.445);
      const botH = bodyH - rowGap - topH;
      const leftW = Math.round((totalW - colGap) * 0.5);
      const rightW = totalW - colGap - leftW;
      const rightX = margin + leftW + colGap;
      const botYRow = topY + topH + rowGap;

      const pA = mountBroadsheetZone(
        svg,
        ctx,
        "rigor-oos",
        margin,
        topY,
        leftW,
        topH,
        "A",
        "Walk-Forward Out-of-Sample Forecast",
        oosRight
      );
      renderWalkForwardPanel(pA, bundle, st, { ctx, isDossier: false });

      const pB = mountBroadsheetZone(
        svg,
        ctx,
        "rigor-isolation-mad",
        rightX,
        topY,
        rightW,
        topH,
        "B",
        "Terminal Isolation MAD Z",
        madRight
      );
      renderIsolationPanel(pB, bundle, st, { ctx, submode: "mad", maxRows: 12, isDossier: false });

      const pC = mountBroadsheetZone(
        svg,
        ctx,
        "rigor-delta-matrix",
        margin,
        botYRow,
        totalW,
        botH,
        "C",
        "Pairwise Full-Space Cosine Shift Matrix",
        matRight
      );
      renderDeltaCosinePanel(pC, bundle, st, { ctx, isDossier: false });
    }

    if (Glyphs && typeof Glyphs.drawColophon === "function") {
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "Khan & Dey (2608.05956) · T_cert paired with WF Fit Conf · Maryanskyy et al. (2603.20324) Full-D MAD Z",
        "PLATE VII · SPECTRAL RIGOR"
      );
    }

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("rigor", "stability", renderStabilityPanel, {
      letter: "A",
      title: "Spectral Stability |λ₂(t)| & Terminal Unit Disk",
      rightNote: "KHAN & DEY · 2608.05956",
      width: 640,
      height: 360,
    });
    Panels.register("rigor", "oos", renderWalkForwardPanel, {
      letter: "B",
      title: "Walk-Forward Out-of-Sample Forecast",
      rightNote: "CAUSAL 1-STEP EDMD",
      width: 640,
      height: 360,
    });
    Panels.register("rigor", "isolation", renderIsolationPanel, {
      letter: "C",
      title: "High-Dim Isolation Rhythm d_i(t) & MAD Z",
      rightNote: "MARYANSKYY · 2603.20324",
      width: 960,
      height: 400,
    });
    Panels.register("rigor", "delta_matrix", renderDeltaCosinePanel, {
      letter: "E",
      title: "Pairwise Full-Space ΔS_ij Cosine Shift Matrix",
      rightNote: "ZERO-PCA FULL-D",
      width: 1040,
      height: 460,
    });
  }

  return { render };
});
