(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.rigor = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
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
    if (u >= 0) return U.blendHex(T.heatMid, T.emerald, Math.pow(u, 0.85) * 0.92);
    return U.blendHex(T.heatMid, T.rose, Math.pow(-u, 0.85) * 0.92);
  }

  function residualHeatColor(val, vmax) {
    const u = U.clamp(val / Math.max(0.25, vmax), 0, 1);
    if (u <= 0.55) {
      return U.blendHex(T.panelInset, T.amber, Math.pow(u / 0.55, 1.2));
    }
    return U.blendHex(T.amber, T.rose, Math.pow((u - 0.55) / 0.45, 0.95));
  }

  function starPoints(cx, cy, rOuter, rInner) {
    const pts = [];
    for (let i = 0; i < 10; i++) {
      const ang = -Math.PI / 2 + (i * Math.PI) / 5;
      const r = i % 2 === 0 ? rOuter : rInner;
      pts.push(U.r2(cx + Math.cos(ang) * r) + "," + U.r2(cy + Math.sin(ang) * r));
    }
    return pts.join(" ");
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

  function drawUnitDiskInset(ctx, svg, insX, insY, insW, insH, termEigs) {
    const dcx = insX + insW / 2;
    const dcy = insY + 15 + (insH - 19) / 2;
    const diskPxR = Math.max(18, Math.min(insW - 18, insH - 25) / 2);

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

    const kids = [
      ctx.el("rect", {
        x: U.r2(insX),
        y: U.r2(insY),
        width: U.r2(insW),
        height: U.r2(insH),
        rx: 6,
        fill: T.panelInset,
        "fill-opacity": 0.94,
        stroke: T.borderStrong,
        "stroke-opacity": 0.72,
        "stroke-width": 0.9,
      }),
      ctx.text("Terminal λ", {
        x: U.r2(dcx),
        y: U.r2(insY + 10.5),
        "text-anchor": "middle",
        className: "k-mono",
        "font-size": 7.8,
        "font-weight": "700",
        fill: T.inkMuted,
      }),
      ctx.el("circle", {
        cx: U.r2(dcx),
        cy: U.r2(dcy),
        r: U.r2(unitPxR),
        fill: T.emerald,
        "fill-opacity": T.name === "paper" ? 0.08 : 0.06,
      }),
      ctx.el("line", {
        x1: U.r2(dcx - diskPxR),
        y1: U.r2(dcy),
        x2: U.r2(dcx + diskPxR),
        y2: U.r2(dcy),
        stroke: T.grid,
        "stroke-width": 0.75,
      }),
      ctx.el("line", {
        x1: U.r2(dcx),
        y1: U.r2(dcy - diskPxR),
        x2: U.r2(dcx),
        y2: U.r2(dcy + diskPxR),
        stroke: T.grid,
        "stroke-width": 0.75,
      }),
      ctx.el("circle", {
        cx: U.r2(dcx),
        cy: U.r2(dcy),
        r: U.r2(unitPxR),
        fill: "none",
        stroke: T.inkDim,
        "stroke-dasharray": "3 2",
        "stroke-width": 0.95,
      }),
    ];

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
        const arm = 2.6;
        kids.push(
          ctx.el("line", {
            x1: U.r2(ex - arm),
            y1: U.r2(ey - arm),
            x2: U.r2(ex + arm),
            y2: U.r2(ey + arm),
            stroke: T.inkDim,
            "stroke-width": 1.2,
          }),
          ctx.el("line", {
            x1: U.r2(ex - arm),
            y1: U.r2(ey + arm),
            x2: U.r2(ex + arm),
            y2: U.r2(ey - arm),
            stroke: T.inkDim,
            "stroke-width": 1.2,
          })
        );
      } else {
        kids.push(
          ctx.el("circle", {
            cx: U.r2(ex),
            cy: U.r2(ey),
            r: 2.3,
            fill: T.cyan,
            "fill-opacity": 0.8,
            stroke: T.bg,
            "stroke-width": 0.55,
          })
        );
      }
    }

    if (subEig) {
      const sx = mapRe(U.safeNum(subEig.real, 0));
      const sy = mapIm(U.safeNum(subEig.imag, 0));
      kids.push(
        ctx.el("circle", {
          cx: U.r2(sx),
          cy: U.r2(sy),
          r: 6.2,
          fill: "none",
          stroke: T.rose,
          "stroke-width": 1.1,
          "stroke-opacity": 0.72,
        }),
        ctx.el("polygon", {
          points: starPoints(sx, sy, 4.8, 2.1),
          fill: T.rose,
          stroke: T.bg,
          "stroke-width": 0.55,
        })
      );
    }

    svg.add(ctx.el("g", {}, kids));
  }

  function drawStabilityPanel(ctx, svg, x, y, w, h, title, rData, time) {
    const roundMetrics = Array.isArray(rData.round_metrics) ? rData.round_metrics : [];
    const evalPts = roundMetrics.filter(
      (r) => r && r.lambda_2 != null && Number.isFinite(Number(r.lambda_2))
    );
    const termEigs = Array.isArray(rData.terminal_eigenvalues) ? rData.terminal_eigenvalues : [];

    const lastPt = evalPts.length ? evalPts[evalPts.length - 1] : null;
    const lastL2 = lastPt ? U.safeNum(lastPt.lambda_2, 0) : null;
    const lastTcert = lastPt && lastPt.t_cert != null ? lastPt.t_cert : null;
    const rightCol =
      lastL2 == null
        ? T.inkMuted
        : lastL2 >= 1.0
        ? T.rose
        : lastL2 >= 0.85
        ? T.amber
        : T.emerald;

    svg.add(
      U.drawPanel(ctx, x, y, w, h, {
        title,
        rightText:
          lastL2 != null
            ? "|λ₂|=" + U.fmt(lastL2, 3) + (lastTcert != null ? " · T_cert=" + lastTcert : "")
            : "No trajectory",
        rightColor: rightCol,
      })
    );

    if (!evalPts.length) {
      svg.add(
        U.drawEmptyState(ctx, x + 14, y + 42, w - 28, h - 56, "Insufficient rounds for spectral stability")
      );
      return;
    }

    const pX = x + 48;
    const pY = y + 46;
    const pW = w - 64;
    const pH = h - 82;

    const l2Vals = evalPts.map((r) => U.safeNum(r.lambda_2, 0));
    const maxL2 = Math.max(0.1, ...l2Vals);
    const yMin = 0;
    const yMax = Math.max(1.24, maxL2 * 1.18);

    const mapX = (i) =>
      evalPts.length === 1 ? pX + pW * 0.5 : pX + (i / (evalPts.length - 1)) * pW;
    const mapY = (v) => pY + pH - ((U.clamp(v, yMin, yMax) - yMin) / (yMax - yMin || 1)) * pH;

    const y085 = mapY(0.85);
    const y100 = mapY(1.0);
    const isPaper = T.name === "paper";

    svg.add(
      ctx.el("rect", {
        x: U.r2(pX),
        y: U.r2(y085),
        width: U.r2(pW),
        height: U.r2(pY + pH - y085),
        fill: T.emerald,
        "fill-opacity": isPaper ? 0.075 : 0.08,
      }),
      ctx.el("rect", {
        x: U.r2(pX),
        y: U.r2(y100),
        width: U.r2(pW),
        height: U.r2(Math.max(0, y085 - y100)),
        fill: T.amber,
        "fill-opacity": isPaper ? 0.08 : 0.065,
      }),
      ctx.el("rect", {
        x: U.r2(pX),
        y: U.r2(pY),
        width: U.r2(pW),
        height: U.r2(Math.max(0, y100 - pY)),
        fill: T.rose,
        "fill-opacity": isPaper ? 0.085 : 0.095,
      })
    );

    U.niceTicks(yMin, yMax, 5).forEach((tv) => {
      const gy = mapY(tv);
      if (gy < pY - 2 || gy > pY + pH + 2) return;
      svg.add(
        ctx.el("line", {
          x1: U.r2(pX),
          y1: U.r2(gy),
          x2: U.r2(pX + pW),
          y2: U.r2(gy),
          stroke: T.grid,
          "stroke-width": 0.8,
        }),
        ctx.text(U.fmt(tv, 2), {
          x: U.r2(pX - 7),
          y: U.r2(gy),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.6,
          fill: T.inkDim,
        })
      );
    });

    svg.add(
      ctx.el("line", {
        x1: U.r2(pX),
        y1: U.r2(y085),
        x2: U.r2(pX + pW),
        y2: U.r2(y085),
        stroke: T.amber,
        "stroke-dasharray": "4 3",
        "stroke-width": 1.15,
        "stroke-opacity": 0.85,
      }),
      ctx.el("line", {
        x1: U.r2(pX),
        y1: U.r2(y100),
        x2: U.r2(pX + pW),
        y2: U.r2(y100),
        stroke: T.rose,
        "stroke-dasharray": "5 3",
        "stroke-width": 1.3,
        "stroke-opacity": 0.9,
      }),
      ctx.text("0.85", {
        x: U.r2(pX + 5),
        y: U.r2(y085 + 10),
        className: "k-mono",
        "font-size": 7.6,
        "font-weight": "700",
        fill: T.amber,
      }),
      ctx.text("1.00", {
        x: U.r2(pX + 5),
        y: U.r2(y100 - 4),
        className: "k-mono",
        "font-size": 7.6,
        "font-weight": "700",
        fill: T.rose,
      }),
      ctx.text("Contractive (|λ₂| < 0.85)", {
        x: U.r2(pX + 7),
        y: U.r2(pY + pH - 7),
        className: "k-sans",
        "font-size": 8.3,
        "font-weight": "600",
        fill: T.emerald,
      }),
      ctx.text("Divergent (≥ 1.0)", {
        x: U.r2(pX + pW - 7),
        y: U.r2(pY + 12),
        "text-anchor": "end",
        className: "k-sans",
        "font-size": 8.3,
        "font-weight": "600",
        fill: T.rose,
      })
    );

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
    if (curPos >= 0) {
      const cxNow = mapX(curPos);
      svg.add(
        ctx.el("line", {
          x1: U.r2(cxNow),
          y1: U.r2(pY),
          x2: U.r2(cxNow),
          y2: U.r2(pY + pH),
          stroke: T.gold,
          "stroke-opacity": 0.7,
          "stroke-dasharray": "3 2",
          "stroke-width": 1.2,
        })
      );
    }

    if (pts.length >= 2) {
      svg.add(
        ctx.el("path", {
          d: U.polylinePath(pts),
          fill: "none",
          stroke: T.cyan,
          "stroke-width": 2.25,
        })
      );
    }

    const dotKeep = new Set(
      U.sampleIndices(evalPts.length, 24, [peakIdx].concat(curPos >= 0 ? [curPos] : []))
    );
    dotKeep.forEach((i) => {
      const v = l2Vals[i];
      const dotCol = v >= 1.0 ? T.rose : v >= 0.85 ? T.amber : T.emerald;
      const isPeak = i === peakIdx;
      svg.add(
        ctx.el("circle", {
          cx: U.r2(pts[i][0]),
          cy: U.r2(pts[i][1]),
          r: isPeak ? 4.4 : 3.2,
          fill: dotCol,
          stroke: T.bg,
          "stroke-width": 1.05,
        })
      );
    });

    let insetBox = null;
    if (termEigs.length > 0) {
      const insW = Math.min(94, Math.max(76, Math.floor(pW * 0.2)));
      const insH = Math.min(94, Math.max(76, Math.floor(pH * 0.43)));
      const insX = pX + pW - insW - 7;
      const insY = pY + pH - insH - 7;
      insetBox = { x: insX, y: insY, w: insW, h: insH };
      drawUnitDiskInset(ctx, svg, insX, insY, insW, insH, termEigs);
    }

    const peakPt = evalPts[peakIdx];
    const peakVal = l2Vals[peakIdx];
    const peakCol = peakVal >= 1.0 ? T.rose : peakVal >= 0.85 ? T.amber : T.emerald;
    const peakX = pts[peakIdx][0];
    const peakY = pts[peakIdx][1];
    const peakLabel =
      "Peak |λ₂|=" +
      U.fmt(peakVal, 3) +
      (peakPt && peakPt.t_cert != null ? ", T_cert=" + peakPt.t_cert : "");
    const boxW = Math.ceil(U.approxTextWidth(peakLabel, 8.6, true) + 14);
    const boxH = 21;

    const obstacles = [
      { x: pX + pW - 114, y: pY + 2, w: 112, h: 15 },
      { x: pX + 4, y: pY + pH - 18, w: 146, h: 16 },
      { x: pX + 3, y: y100 - 13, w: 32, h: 13 },
      { x: pX + 3, y: y085 + 1, w: 32, h: 13 },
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
      { x: peakX - boxW / 2, y: peakY + 22 },
      { x: peakX - boxW + 24, y: peakY + 22 },
      { x: peakX - boxW - 12, y: peakY + 14 },
      { x: peakX - boxW / 2, y: peakY + 30 },
      { x: peakX - boxW - 12, y: peakY - boxH - 12 },
      { x: peakX - boxW / 2, y: peakY - boxH - 14 },
      { x: peakX + 12, y: peakY + 14 },
      { x: peakX + 12, y: peakY - boxH - 12 },
      { x: peakX - boxW - 14, y: peakY - boxH / 2 },
      { x: pX + 38, y: pY + 8 },
      { x: pX + 38, y: y085 + 16 },
    ];

    let bestBox = null;
    let bestScore = Infinity;
    for (let c = 0; c < rawCands.length; c++) {
      const bx = U.clamp(rawCands[c].x, pX + 6, Math.max(pX + 6, pX + pW - boxW - 6));
      const by = U.clamp(rawCands[c].y, pY + 5, Math.max(pY + 5, pY + pH - boxH - 5));
      const box = { x: bx, y: by, w: boxW, h: boxH };
      let score = 0;
      for (let o = 0; o < obstacles.length; o++) {
        if (boxesOverlap(box, obstacles[o], 2)) score += 10000;
      }
      if (boxesOverlap(box, { x: peakX - 9, y: peakY - 9, w: 18, h: 18 }, 0)) {
        score += 300;
      }
      if (y100 >= box.y - 4 && y100 <= box.y + box.h + 4) score += 60;
      if (y085 >= box.y - 2 && y085 <= box.y + box.h + 2) score += 22;
      for (let k = 0; k < pts.length; k++) {
        if (
          pts[k][0] >= box.x - 4 &&
          pts[k][0] <= box.x + box.w + 4 &&
          pts[k][1] >= box.y - 4 &&
          pts[k][1] <= box.y + box.h + 4
        ) {
          score += 24;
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

    svg.add(
      ctx.el("circle", {
        cx: U.r2(peakX),
        cy: U.r2(peakY),
        r: 7.8,
        fill: "none",
        stroke: peakCol,
        "stroke-width": 1.25,
        "stroke-opacity": 0.78,
      }),
      ctx.el("line", {
        x1: U.r2(peakX),
        y1: U.r2(peakY),
        x2: U.r2(anchorX),
        y2: U.r2(anchorY),
        stroke: peakCol,
        "stroke-width": 1,
        "stroke-opacity": 0.7,
      }),
      ctx.el("rect", {
        x: U.r2(bestBox.x),
        y: U.r2(bestBox.y),
        width: U.r2(bestBox.w),
        height: U.r2(bestBox.h),
        rx: 4.5,
        fill: T.panelInset,
        "fill-opacity": 0.94,
        stroke: peakCol,
        "stroke-opacity": 0.68,
        "stroke-width": 1,
      }),
      ctx.text(peakLabel, {
        x: U.r2(bestBox.x + bestBox.w / 2),
        y: U.r2(bestBox.y + bestBox.h / 2),
        dy: "0.35em",
        "text-anchor": "middle",
        className: "k-mono",
        "font-size": 8.6,
        "font-weight": "700",
        fill: T.inkStrong,
      })
    );

    svg.add(
      ctx.el("rect", {
        x: U.r2(pX),
        y: U.r2(pY),
        width: U.r2(pW),
        height: U.r2(pH),
        fill: "none",
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
      })
    );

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
      svg.add(
        ctx.text(lbl, {
          x: U.r2(tx),
          y: U.r2(pY + pH + 14),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.6,
          fill: si === curPos ? T.gold : T.inkDim,
        })
      );
    });

    const ly = y + h - 11;
    svg.add(
      ctx.el("circle", { cx: U.r2(pX + 4), cy: U.r2(ly), r: 3, fill: T.emerald }),
      ctx.text("<0.85 Contractive", {
        x: U.r2(pX + 11),
        y: U.r2(ly),
        dy: "0.35em",
        className: "k-sans",
        "font-size": 8.6,
        fill: T.inkMuted,
      }),
      ctx.el("circle", { cx: U.r2(pX + 108), cy: U.r2(ly), r: 3, fill: T.amber }),
      ctx.text("0.85–1.0 Metastable", {
        x: U.r2(pX + 115),
        y: U.r2(ly),
        dy: "0.35em",
        className: "k-sans",
        "font-size": 8.6,
        fill: T.inkMuted,
      }),
      ctx.el("circle", { cx: U.r2(pX + 224), cy: U.r2(ly), r: 3, fill: T.rose }),
      ctx.text("≥1.0 Divergent / ★ λ₂", {
        x: U.r2(pX + 231),
        y: U.r2(ly),
        dy: "0.35em",
        className: "k-sans",
        "font-size": 8.6,
        fill: T.inkMuted,
      })
    );
  }

  function drawWalkForwardPanel(ctx, svg, x, y, w, h, title, wfSteps, wfConf, wfErr, time, isDossier) {
    svg.add(
      U.drawPanel(ctx, x, y, w, h, {
        title,
        rightText:
          "Conf " +
          (wfConf != null ? Math.round(U.safeNum(wfConf, 0) * 100) + "%" : "—") +
          " · Err " +
          U.fmt(wfErr, 3),
        rightColor: T.cyan,
      })
    );

    if (wfSteps.length < 2) {
      svg.add(
        U.drawEmptyState(ctx, x + 14, y + 42, w - 28, h - 56, "Insufficient walk-forward steps")
      );
      return;
    }

    const pX = x + 54;
    const pY = y + 48;
    const pW = w - 72;
    const pH = h - 86;

    const acts = wfSteps.map((s) => U.safeNum(s.actual_norm, 0));
    const preds = wfSteps.map((s) => U.safeNum(s.predicted_norm, 0));
    const vMin = Math.min(0, ...acts, ...preds);
    const vMax = Math.max(0.1, ...acts, ...preds) * 1.14;

    const mapWX = (i) => pX + (i / Math.max(1, wfSteps.length - 1)) * pW;
    const mapWY = (v) => pY + pH - ((v - vMin) / (vMax - vMin || 1)) * pH;

    U.niceTicks(vMin, vMax, 5).forEach((tv) => {
      const gy = mapWY(tv);
      if (gy < pY - 2 || gy > pY + pH + 2) return;
      svg.add(
        ctx.el("line", {
          x1: U.r2(pX),
          y1: U.r2(gy),
          x2: U.r2(pX + pW),
          y2: U.r2(gy),
          stroke: T.grid,
          "stroke-width": 0.85,
        }),
        ctx.text(U.fmtCompact(tv), {
          x: U.r2(pX - 8),
          y: U.r2(gy),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.8,
          fill: T.inkDim,
        })
      );
    });

    const actPts = acts.map((v, i) => [mapWX(i), mapWY(v)]);
    const predPts = preds.map((v, i) => [mapWX(i), mapWY(v)]);

    const gapPoly = actPts
      .map((p) => U.r2(p[0]) + "," + U.r2(p[1]))
      .concat(predPts.slice().reverse().map((p) => U.r2(p[0]) + "," + U.r2(p[1])))
      .join(" ");

    svg.add(
      ctx.el("polygon", { points: gapPoly, fill: T.violet, "fill-opacity": 0.14 }),
      ctx.el("path", {
        d: U.polylinePath(predPts),
        fill: "none",
        stroke: T.violet,
        "stroke-width": 2,
        "stroke-dasharray": "5 3",
      }),
      ctx.el("path", {
        d: U.polylinePath(actPts),
        fill: "none",
        stroke: T.cyan,
        "stroke-width": 2.3,
      })
    );

    const stride = Math.max(1, Math.ceil(wfSteps.length / 18));
    for (let i = 0; i < wfSteps.length; i += stride) {
      svg.add(
        ctx.el("circle", {
          cx: U.r2(actPts[i][0]),
          cy: U.r2(actPts[i][1]),
          r: 3.1,
          fill: T.cyan,
          stroke: T.bg,
          "stroke-width": 0.9,
        }),
        ctx.el("circle", {
          cx: U.r2(predPts[i][0]),
          cy: U.r2(predPts[i][1]),
          r: 2.8,
          fill: T.bg,
          stroke: T.violet,
          "stroke-width": 1.3,
        })
      );
    }

    let curStepPos = -1;
    for (let i = 0; i < wfSteps.length; i++) {
      if (Number(wfSteps[i].round_idx) === time.nowIdx) {
        curStepPos = i;
        break;
      }
    }
    if (curStepPos >= 0) {
      const cxNow = mapWX(curStepPos);
      svg.add(
        ctx.el("line", {
          x1: U.r2(cxNow),
          y1: U.r2(pY),
          x2: U.r2(cxNow),
          y2: U.r2(pY + pH),
          stroke: T.gold,
          "stroke-opacity": 0.7,
          "stroke-dasharray": "3 2",
          "stroke-width": 1.2,
        })
      );
    }

    svg.add(
      ctx.el("rect", {
        x: U.r2(pX),
        y: U.r2(pY),
        width: U.r2(pW),
        height: U.r2(pH),
        fill: "none",
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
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
        stp.round != null
          ? (isDossier ? "R" : "") + String(stp.round)
          : "R" + (U.safeNum(stp.round_idx, si) + 1);
      svg.add(
        ctx.text(lbl, {
          x: U.r2(mapWX(si)),
          y: U.r2(pY + pH + 14),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.6,
          fill: si === curStepPos ? T.gold : T.inkDim,
        })
      );
    });

    const ly = y + h - 12;
    svg.add(
      ctx.el("line", {
        x1: U.r2(pX),
        y1: U.r2(ly),
        x2: U.r2(pX + 16),
        y2: U.r2(ly),
        stroke: T.cyan,
        "stroke-width": 2.2,
      }),
      ctx.text("Actual ||x||", {
        x: U.r2(pX + 21),
        y: U.r2(ly),
        dy: "0.35em",
        className: "k-sans",
        "font-size": 9,
        fill: T.inkMuted,
      }),
      ctx.el("line", {
        x1: U.r2(pX + 94),
        y1: U.r2(ly),
        x2: U.r2(pX + 110),
        y2: U.r2(ly),
        stroke: T.violet,
        "stroke-width": 2,
        "stroke-dasharray": "4 2",
      }),
      ctx.text("Predicted ||x̂||", {
        x: U.r2(pX + 115),
        y: U.r2(ly),
        dy: "0.35em",
        className: "k-sans",
        "font-size": 9,
        fill: T.inkMuted,
      })
    );
  }

  function drawIsolationHeatmapPanel(ctx, svg, x, y, w, h, title, bundle, rData, focusSet, st, time) {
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

    const rightNotes = [];
    if (keptRows.length < allRows.length) {
      rightNotes.push("Top " + keptRows.length + " of " + allRows.length);
    }
    if (keptCols.length < totalT) {
      rightNotes.push(keptCols.length + "/" + totalT + " rounds");
    }
    rightNotes.push("× = Ortho · * = Z≥2");

    svg.add(
      U.drawPanel(ctx, x, y, w, h, {
        title,
        rightText: rightNotes.join(" · "),
        rightColor: keptRows.length < allRows.length ? T.amber : T.inkMuted,
      })
    );

    if (!keptRows.length || !keptCols.length) {
      svg.add(
        U.drawEmptyState(ctx, x + 14, y + 42, w - 28, h - 56, "No high-dim residual matrix available")
      );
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

    const rowLabelW = 114;
    const cbarW = 54;
    const topPad = 42;
    const botAxisH = 38;
    const availW = Math.max(120, w - rowLabelW - cbarW - 34);
    const availH = Math.max(80, h - topPad - botAxisH);

    const nRows = keptRows.length;
    const nCols = keptCols.length;
    const cellW = availW / nCols;
    const cellH = Math.min(34, availH / nRows);
    const gridW = cellW * nCols;
    const gridH = cellH * nRows;
    const gridX = x + 12 + rowLabelW;
    const gridY = y + topPad + Math.floor((availH - gridH) * 0.5);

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
          ? U.trunc(row.shortName, 10) + " (×" + row.persistCount + ")"
          : U.trunc(row.shortName, 14);
      const ry = gridY + r * cellH + cellH / 2;

      svg.add(
        ctx.text(
          rowLabel,
          Object.assign(
            {
              x: U.r2(gridX - 8),
              y: U.r2(ry),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-sans",
              "font-size": nRows > 10 ? 8.8 : 9.4,
              "font-weight": isFoc || row.persistCount >= 2 ? "700" : "500",
              fill: isFoc ? T.cyan : row.persistCount >= 2 ? T.ink : T.inkMuted,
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

        svg.add(
          ctx.el("rect", {
            x: U.r2(cxCell + 0.5),
            y: U.r2(cyCell + 0.5),
            width: U.r2(Math.max(1, cellW - 1)),
            height: U.r2(Math.max(1, cellH - 1)),
            rx: 2,
            fill: col,
            stroke: isFoc ? T.inkStrong : T.bg,
            "stroke-opacity": isFoc ? 0.5 : 0.72,
            "stroke-width": isFoc ? 0.95 : 0.65,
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
          const arm = Math.max(3.0, Math.min(5.2, Math.min(cellW, cellH) * 0.23));
          svg.add(
            ctx.el("line", {
              x1: U.r2(mx - arm),
              y1: U.r2(my - arm),
              x2: U.r2(mx + arm),
              y2: U.r2(my + arm),
              stroke: T.inkStrong,
              "stroke-opacity": 0.82,
              "stroke-width": 3.5,
              "stroke-linecap": "round",
            }),
            ctx.el("line", {
              x1: U.r2(mx - arm),
              y1: U.r2(my + arm),
              x2: U.r2(mx + arm),
              y2: U.r2(my - arm),
              stroke: T.inkStrong,
              "stroke-opacity": 0.82,
              "stroke-width": 3.5,
              "stroke-linecap": "round",
            }),
            ctx.el("line", {
              x1: U.r2(mx - arm),
              y1: U.r2(my - arm),
              x2: U.r2(mx + arm),
              y2: U.r2(my + arm),
              stroke: T.onAccent,
              "stroke-width": 1.8,
              "stroke-linecap": "round",
            }),
            ctx.el("line", {
              x1: U.r2(mx - arm),
              y1: U.r2(my + arm),
              x2: U.r2(mx + arm),
              y2: U.r2(my - arm),
              stroke: T.onAccent,
              "stroke-width": 1.8,
              "stroke-linecap": "round",
            })
          );
        }
      }
    }

    const activeColPos = keptCols.indexOf(time.nowIdx);
    if (activeColPos >= 0) {
      svg.add(
        ctx.el("rect", {
          x: U.r2(gridX + activeColPos * cellW + 0.5),
          y: U.r2(gridY + 0.5),
          width: U.r2(Math.max(1, cellW - 1)),
          height: U.r2(Math.max(1, gridH - 1)),
          rx: 2,
          fill: "none",
          stroke: T.gold,
          "stroke-opacity": 0.78,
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
      const zText =
        tCol >= 1 && zVal != null ? "Z=" + U.fmt(zVal, 1) + (isSig ? "*" : "") : "";
      const cx = gridX + c * cellW + cellW / 2;
      const wNeeded = Math.max(
        U.approxTextWidth(rText, 8.2, true),
        zText ? U.approxTextWidth(zText, 7.6, true) : 0
      );
      const priority = (isSig ? 100 + (zVal || 0) : 0) + (c === 0 || c === nCols - 1 ? 40 : 0) + (tCol === time.nowIdx ? 35 : 0);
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
    const zLabelY = gridY + gridH + 23;
    colSlots.forEach((s) => {
      if (!s.show) return;
      const isNow = s.tCol === time.nowIdx;
      svg.add(
        ctx.text(s.rText, {
          x: U.r2(s.cx),
          y: U.r2(rLabelY),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.2,
          "font-weight": s.isSig || isNow ? "700" : "500",
          fill: isNow ? T.gold : s.isSig ? T.rose : T.inkMuted,
        })
      );
      if (s.zText) {
        svg.add(
          ctx.text(s.zText, {
            x: U.r2(s.cx),
            y: U.r2(zLabelY),
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": 7.6,
            "font-weight": s.isSig ? "700" : "500",
            fill: s.isSig ? T.rose : T.inkDim,
          })
        );
      }
    });

    const cbX = gridX + gridW + 14;
    const cbY = gridY;
    const cbH = gridH;
    const gradId = "klens-rigor-res-cbar";
    svg.add(
      ctx.el("defs", {}, [
        ctx.el("linearGradient", { id: gradId, x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, [
          ctx.el("stop", { offset: "0%", "stop-color": T.rose }),
          ctx.el("stop", { offset: "45%", "stop-color": T.amber }),
          ctx.el("stop", { offset: "100%", "stop-color": T.panelInset }),
        ]),
      ]),
      ctx.el("rect", {
        x: U.r2(cbX),
        y: U.r2(cbY),
        width: 10,
        height: U.r2(cbH),
        rx: 3,
        fill: "url(#" + gradId + ")",
        stroke: T.borderStrong,
        "stroke-width": 0.8,
      }),
      ctx.text(U.fmt(vmax, 2), {
        x: U.r2(cbX + 14),
        y: U.r2(cbY + 6),
        className: "k-mono",
        "font-size": 8.1,
        fill: T.rose,
      }),
      ctx.text(U.fmt(vmax / 2, 2), {
        x: U.r2(cbX + 14),
        y: U.r2(cbY + cbH / 2),
        dy: "0.35em",
        className: "k-mono",
        "font-size": 8.1,
        fill: T.amber,
      }),
      ctx.text("0.00", {
        x: U.r2(cbX + 14),
        y: U.r2(cbY + cbH - 2),
        className: "k-mono",
        "font-size": 8.1,
        fill: T.inkDim,
      })
    );
  }

  function drawMadZPanel(ctx, svg, x, y, w, h, title, madBars, maxMadZ, focusSet, st, maxRows, isDossier) {
    const sortedMad = madBars.slice().sort((a, b) => U.safeNum(b.mad_z, 0) - U.safeNum(a.mad_z, 0));
    let shownMad = sortedMad;
    let omittedMad = 0;
    if (sortedMad.length > maxRows) {
      const keep = new Set();
      sortedMad.forEach((b) => {
        if (focusSet.has(Number(b.speaker_id))) keep.add(Number(b.speaker_id));
      });
      for (let i = 0; i < sortedMad.length && keep.size < maxRows; i++) {
        keep.add(Number(sortedMad[i].speaker_id));
      }
      shownMad = sortedMad.filter((b) => keep.has(Number(b.speaker_id)));
      omittedMad = Math.max(0, sortedMad.length - shownMad.length);
    }

    svg.add(
      U.drawPanel(ctx, x, y, w, h, {
        title,
        rightText:
          omittedMad > 0
            ? "Top " + maxRows + " · +" + omittedMad + (isDossier ? "" : " more")
            : isDossier
            ? "Z = 2.0 rule"
            : "Threshold Z = 2.0",
        rightColor: maxMadZ >= 2 ? T.rose : T.inkMuted,
      })
    );

    if (!shownMad.length) {
      svg.add(U.drawEmptyState(ctx, x + 14, y + 42, w - 28, h - 56, "No MAD Z isolation data"));
      return;
    }

    const mTop = y + 48;
    const mBot = y + h - 28;
    const mH = Math.max(80, mBot - mTop);
    const nameW = isDossier ? Math.min(114, Math.max(92, Math.round(w * 0.26))) : 122;
    const valW = isDossier ? 46 : 54;
    const barX = x + 14 + nameW;
    const barW = Math.max(100, w - 28 - nameW - valW);
    const zMax = Math.max(2.6, ...shownMad.map((b) => U.safeNum(b.mad_z, 0))) * 1.12;
    const mapZ = (z) => barX + (U.clamp(z, 0, zMax) / zMax) * barW;

    U.niceTicks(0, zMax, 4).forEach((zv) => {
      const gx = mapZ(zv);
      svg.add(
        ctx.el("line", {
          x1: U.r2(gx),
          y1: U.r2(mTop),
          x2: U.r2(gx),
          y2: U.r2(mBot),
          stroke: T.grid,
          "stroke-width": 0.8,
        }),
        ctx.text(U.fmt(zv, 1), {
          x: U.r2(gx),
          y: U.r2(mBot + 14),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.5,
          fill: T.inkDim,
        })
      );
    });

    const z2X = mapZ(2.0);
    svg.add(
      ctx.el("line", {
        x1: U.r2(z2X),
        y1: U.r2(mTop - 2),
        x2: U.r2(z2X),
        y2: U.r2(mBot),
        stroke: T.rose,
        "stroke-opacity": 0.82,
        "stroke-dasharray": "4 3",
        "stroke-width": 1.3,
      }),
      ctx.text("Z = 2.0", {
        x: U.r2(z2X),
        y: U.r2(mTop - 6),
        "text-anchor": "middle",
        className: "k-mono",
        "font-size": 8.4,
        "font-weight": "700",
        fill: T.rose,
      })
    );

    const rH = mH / shownMad.length;
    const bThick = Math.min(14, Math.max(6, rH * 0.58));
    const maxNameChars = isDossier ? 12 : 14;

    shownMad.forEach((b, idx) => {
      const sid = Number(b.speaker_id);
      const z = U.safeNum(b.mad_z, 0);
      const focused = focusSet.has(sid);
      const dimmed = focusSet.size > 0 && !focused;
      const ry = mTop + idx * rH + rH / 2;
      const spCol = b.color || T.palette[idx % T.palette.length];
      const barCol = z >= 2.0 ? T.rose : z >= 1.2 ? T.amber : T.cyan;
      const bw = Math.max(2, mapZ(z) - barX);
      const clickAttrs =
        typeof st.onFocusSpeaker === "function"
          ? {
              className: "k-hit",
              onClick: (e) => st.onFocusSpeaker(sid, !!(e && e.shiftKey)),
            }
          : {};
      const zDisp = Math.abs(z) < 0.005 ? "0.00" : U.fmt(z, 2);

      svg.add(
        ctx.el("g", Object.assign({ opacity: dimmed ? 0.25 : 1 }, clickAttrs), [
          focused
            ? ctx.el("rect", {
                x: U.r2(x + 10),
                y: U.r2(ry - rH * 0.46),
                width: U.r2(w - 20),
                height: U.r2(rH * 0.92),
                rx: 3,
                fill: spCol,
                "fill-opacity": 0.12,
              })
            : null,
          ctx.el("circle", {
            cx: U.r2(x + 20),
            cy: U.r2(ry),
            r: focused ? 3.8 : 2.9,
            fill: spCol,
          }),
          ctx.text(U.speakerName(b, maxNameChars), {
            x: U.r2(x + 29),
            y: U.r2(ry),
            dy: "0.35em",
            className: "k-sans",
            "font-size": 9.6,
            "font-weight": focused ? "700" : "500",
            fill: focused ? T.inkStrong : T.ink,
          }),
          ctx.el("rect", {
            x: U.r2(barX),
            y: U.r2(ry - bThick / 2),
            width: U.r2(bw),
            height: U.r2(bThick),
            rx: 2.5,
            fill: barCol,
            "fill-opacity": focused ? 0.96 : 0.78,
          }),
          ctx.text(zDisp, {
            x: U.r2(x + w - 14),
            y: U.r2(ry),
            dy: "0.35em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 9.2,
            "font-weight": z >= 2 ? "700" : "500",
            fill: barCol,
          }),
        ])
      );
    });
  }

  function drawDeltaCosinePanel(ctx, svg, x, y, w, h, title, rData, focusSet, st) {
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

    svg.add(
      U.drawPanel(ctx, x, y, w, h, {
        title,
        rightText:
          keepIndices.length < nMat
            ? "Top " +
              keepIndices.length +
              " of " +
              nMat +
              " active speakers · Emerald +Converged / Rose −Polarized"
            : nMat + "×" + nMat + " full d-space cosine shift · Emerald +Converged / Rose −Polarized",
        rightColor: T.emerald,
      })
    );

    const kMat = keepIndices.length;
    const calloutW = Math.min(365, Math.round(w * 0.31));
    const heatAreaW = w - calloutW - 36;
    const calloutX = x + heatAreaW + 24;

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

      const rowLabelW = 112;
      const colLabelH = 48;
      const cbarW = 54;
      const maxGridW = heatAreaW - rowLabelW - cbarW - 22;
      const maxGridH = h - 34 - colLabelH - 10;
      const cellH = Math.max(12, Math.min(30, Math.floor(Math.min(maxGridW, maxGridH) / kMat)));
      const cellW =
        cellH >= 25 ? cellH : Math.min(Math.floor(maxGridW / kMat), Math.max(cellH, 25));
      const gridW = cellW * kMat;
      const gridH = cellH * kMat;
      const gridX = x + 14 + rowLabelW + Math.max(0, Math.floor((maxGridW - gridW) * 0.4));
      const gridY = y + 34 + colLabelH;
      const isPaper = T.name === "paper";
      const cellFs = Math.max(7.2, Math.min(9.5, cellH * 0.34, (cellW - 2.2) / 3.05));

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

        svg.add(
          ctx.text(
            nameA,
            Object.assign(
              {
                x: U.r2(gridX - 8),
                y: U.r2(gridY + a * cellH + cellH / 2),
                dy: "0.35em",
                "text-anchor": "end",
                className: "k-sans",
                "font-size": kMat > 11 ? 8.6 : 9.3,
                "font-weight": isFocA ? "700" : "500",
                fill: isFocA ? T.cyan : T.inkMuted,
              },
              clickA
            )
          )
        );

        const colX = gridX + a * cellW + cellW / 2;
        const colY = gridY - 6;
        svg.add(
          ctx.text(U.trunc(nameA, 11), {
            x: U.r2(colX),
            y: U.r2(colY),
            "text-anchor": "start",
            transform: "rotate(-38 " + U.r2(colX) + " " + U.r2(colY) + ")",
            className: "k-sans",
            "font-size": kMat > 11 ? 8.4 : 9.0,
            "font-weight": isFocA ? "700" : "500",
            fill: isFocA ? T.cyan : T.inkMuted,
          })
        );

        for (let b = 0; b < kMat; b++) {
          const origB = keepIndices[b];
          const cxCell = gridX + b * cellW;
          const cyCell = gridY + a * cellH;
          if (a === b) {
            svg.add(
              ctx.el("rect", {
                x: U.r2(cxCell + 0.5),
                y: U.r2(cyCell + 0.5),
                width: U.r2(cellW - 1),
                height: U.r2(cellH - 1),
                rx: 2,
                fill: T.panelInset,
                stroke: T.border,
                "stroke-width": 0.6,
              }),
              ctx.el("circle", {
                cx: U.r2(cxCell + cellW / 2),
                cy: U.r2(cyCell + cellH / 2),
                r: 1.5,
                fill: T.inkDim,
              })
            );
            continue;
          }
          const val = U.safeNum(matrix[origA] && matrix[origA][origB], 0);
          const col = heatColor(val, maxAbsDelta);
          const isFocCell = isFocA || focusSet.has(ordIds[origB]);
          svg.add(
            ctx.el("rect", {
              x: U.r2(cxCell + 0.5),
              y: U.r2(cyCell + 0.5),
              width: U.r2(cellW - 1),
              height: U.r2(cellH - 1),
              rx: 2,
              fill: col,
              stroke: isFocCell ? T.inkStrong : T.bg,
              "stroke-opacity": isFocCell ? 0.55 : 0.7,
              "stroke-width": isFocCell ? 1 : 0.6,
            })
          );
          if (kMat <= 14 && cellH >= 15) {
            const cleanVal = Math.abs(val) < 0.005 ? 0 : val;
            const cellTxt = (cleanVal >= 0 ? "+" : "-") + Math.abs(cleanVal).toFixed(2);
            const lum = relativeLuminance(col);
            const txtInk = isPaper
              ? lum < 0.34
                ? T.onAccent
                : T.inkStrong
              : lum > 0.32
                ? T.onAccent
                : T.inkStrong;
            svg.add(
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

      const cbX = gridX + gridW + 16;
      const cbY = gridY;
      const cbH = gridH;
      const gradId = "klens-rigor-cbar";
      svg.add(
        ctx.el("defs", {}, [
          ctx.el("linearGradient", { id: gradId, x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, [
            ctx.el("stop", { offset: "0%", "stop-color": T.emerald }),
            ctx.el("stop", { offset: "50%", "stop-color": T.heatMid }),
            ctx.el("stop", { offset: "100%", "stop-color": T.rose }),
          ]),
        ]),
        ctx.el("rect", {
          x: U.r2(cbX),
          y: U.r2(cbY),
          width: 10,
          height: U.r2(cbH),
          rx: 3,
          fill: "url(#" + gradId + ")",
          stroke: T.borderStrong,
          "stroke-width": 0.8,
        }),
        ctx.text("+" + U.fmt(maxAbsDelta, 2), {
          x: U.r2(cbX + 15),
          y: U.r2(cbY + 6),
          className: "k-mono",
          "font-size": 8.4,
          fill: T.emerald,
        }),
        ctx.text("0.00", {
          x: U.r2(cbX + 15),
          y: U.r2(cbY + cbH / 2),
          dy: "0.35em",
          className: "k-mono",
          "font-size": 8.4,
          fill: T.inkDim,
        }),
        ctx.text("-" + U.fmt(maxAbsDelta, 2), {
          x: U.r2(cbX + 15),
          y: U.r2(cbY + cbH - 2),
          className: "k-mono",
          "font-size": 8.4,
          fill: T.rose,
        })
      );
    } else {
      svg.add(
        U.drawEmptyState(ctx, x + 14, y + 42, heatAreaW - 14, h - 54, "Insufficient speakers for shift matrix")
      );
    }

    const pairBoxH = Math.floor((h - 54 - 10) / 2);
    const drawPairList = (bx, by, bw, bh, boxTitle, list, color) => {
      const kids = [
        ctx.el("rect", {
          x: U.r2(bx),
          y: U.r2(by),
          width: U.r2(bw),
          height: U.r2(bh),
          rx: 6,
          fill: T.panelInset,
          stroke: color,
          "stroke-opacity": 0.34,
          "stroke-width": 0.9,
        }),
        ctx.text(boxTitle, {
          x: U.r2(bx + 12),
          y: U.r2(by + 16),
          className: "k-mono",
          "font-size": 9,
          "font-weight": "700",
          fill: color,
        }),
      ];
      const parsed = list.map(parsePair).filter(Boolean).slice(0, 4);
      if (!parsed.length) {
        kids.push(
          ctx.text("No notable pairs detected", {
            x: U.r2(bx + 12),
            y: U.r2(by + bh * 0.56),
            className: "k-sans",
            "font-size": 9.8,
            fill: T.inkDim,
          })
        );
      } else {
        const startY = by + 32;
        const stepY = (bh - 38) / Math.max(1, parsed.length);
        parsed.forEach((p, idx) => {
          const ry = startY + idx * stepY + stepY * 0.45;
          const pairLabel = U.trunc(p.a, 13) + " ↔ " + U.trunc(p.b, 13);
          kids.push(
            ctx.text(pairLabel, {
              x: U.r2(bx + 12),
              y: U.r2(ry),
              dy: "0.35em",
              className: "k-sans",
              "font-size": 10,
              fill: T.ink,
            }),
            ctx.text((p.delta >= 0 ? "+" : "") + U.fmt(p.delta, 3), {
              x: U.r2(bx + bw - 12),
              y: U.r2(ry),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 10,
              "font-weight": "700",
              fill: color,
            })
          );
        });
      }
      svg.add(ctx.el("g", {}, kids));
    };

    drawPairList(calloutX, y + 42, calloutW, pairBoxH, "TOP CONVERGED PAIRS (+ΔS)", topConv, T.emerald);
    drawPairList(
      calloutX,
      y + 42 + pairBoxH + 10,
      calloutW,
      pairBoxH,
      "TOP POLARIZED PAIRS (−ΔS)",
      topPol,
      T.rose
    );
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const width = U.safeNum(cfg.width, 1200);
    const defaultH = cfg.density === "dossier" ? 1120 : 760;
    const height = U.safeNum(cfg.height, defaultH);
    const isDossier = cfg.density === "dossier" || height >= 960;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height);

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
    const maxMadZ = madBars.length ? Math.max(...madBars.map((b) => U.safeNum(b.mad_z, 0))) : 0;

    const evalL2 = roundMetrics
      .map((r) => (r && r.lambda_2 != null ? Number(r.lambda_2) : NaN))
      .filter((v) => Number.isFinite(v));
    const finalL2 = evalL2.length ? evalL2[evalL2.length - 1] : null;

    const badges = [];
    if (isDossier && finalL2 != null) {
      badges.push({
        label: "|λ₂|",
        value: U.fmt(finalL2, 3),
        color: finalL2 >= 1.0 ? T.rose : finalL2 >= 0.85 ? T.amber : T.emerald,
      });
    }
    badges.push(
      {
        label: "OOS CONF",
        value: wfConf != null ? Math.round(U.safeNum(wfConf, 0) * 100) + "%" : "—",
        color: T.emerald,
      },
      {
        label: "REL ERR",
        value: wfErr != null ? U.fmt(wfErr, 3) : "—",
        color: T.violet,
      },
      {
        label: "MAX MAD Z",
        value: U.fmt(maxMadZ, 2),
        color: maxMadZ >= 2 ? T.rose : T.cyan,
      },
      { label: "SPEAKERS", value: String(Math.max(madBars.length, ordIds.length)), color: T.amber }
    );

    const disputeAxis = meta.center_of_disagreement
      ? String(meta.center_of_disagreement).trim()
      : "";
    const shortTitle = meta.title
      ? disputeAxis
        ? U.trunc(meta.title, 34) + " · "
        : meta.title + " · "
      : "";
    const subtitle = isDossier
      ? shortTitle +
        (disputeAxis
          ? "Dispute Axis: " + disputeAxis
          : "Full-space |λ₂(t)|, OOS forecast, d_i(t) & ΔS_ij")
      : shortTitle +
        (disputeAxis
          ? "Dispute Axis: " + disputeAxis
          : "Zero-PCA-distortion d-space validation: walk-forward forecast, MAD Z isolation & pairwise ΔS_ij shifts");

    svg.add(
      U.drawHeader(
        ctx,
        width,
        "Out-of-Sample Spectral Rigor & Full-Space Shifts",
        subtitle,
        badges
      )
    );

    if (!wfSteps.length && !madBars.length && !matrix.length && !roundMetrics.length && !resMatrix.length) {
      svg.add(
        U.drawEmptyState(ctx, 24, 78, width - 48, height - 102, "No full-space rigor metrics available")
      );
      return svg;
    }

    const padX = 24;
    const topY = 74;
    const bottomPad = 20;
    const gap = 14;
    const totalW = width - padX * 2;
    const bodyH = height - topY - bottomPad;

    if (isDossier) {
      const availH = bodyH - gap * 2;
      const row1H = Math.round(availH * 0.285);
      const row2H = Math.round(availH * 0.315);
      const row3H = availH - row1H - row2H;

      const row1Y = topY;
      const row2Y = row1Y + row1H + gap;
      const row3Y = row2Y + row2H + gap;

      const r1LeftW = Math.round((totalW - gap) * 0.5);
      const r1RightW = totalW - gap - r1LeftW;
      const r1RightX = padX + r1LeftW + gap;

      const r2LeftW = Math.round((totalW - gap) * 0.62);
      const r2RightW = totalW - gap - r2LeftW;
      const r2RightX = padX + r2LeftW + gap;

      drawStabilityPanel(
        ctx,
        svg,
        padX,
        row1Y,
        r1LeftW,
        row1H,
        "A · SPECTRAL STABILITY |λ₂(t)| & TERMINAL UNIT DISK",
        rData,
        time
      );
      drawWalkForwardPanel(
        ctx,
        svg,
        r1RightX,
        row1Y,
        r1RightW,
        row1H,
        "B · WALK-FORWARD OUT-OF-SAMPLE FORECAST",
        wfSteps,
        wfConf,
        wfErr,
        time,
        true
      );
      drawIsolationHeatmapPanel(
        ctx,
        svg,
        padX,
        row2Y,
        r2LeftW,
        row2H,
        "C · HIGH-DIM ISOLATION RHYTHM d_i(t) & MAD Z(t)",
        bundle,
        rData,
        focusSet,
        st,
        time
      );
      drawMadZPanel(
        ctx,
        svg,
        r2RightX,
        row2Y,
        r2RightW,
        row2H,
        "D · TERMINAL SPEAKER ISOLATION MAD Z",
        madBars,
        maxMadZ,
        focusSet,
        st,
        14,
        true
      );
      drawDeltaCosinePanel(
        ctx,
        svg,
        padX,
        row3Y,
        totalW,
        row3H,
        "E · PAIRWISE FULL-SPACE ΔS_ij COSINE SHIFT HEATMAP",
        rData,
        focusSet,
        st
      );
      return svg;
    }

    const topH = Math.round(bodyH * 0.455);
    const botH = bodyH - topH - gap;
    const leftW = Math.round((totalW - gap) * 0.49);
    const rightW = totalW - gap - leftW;
    const leftX = padX;
    const rightX = leftX + leftW + gap;
    const botY = topY + topH + gap;

    drawWalkForwardPanel(
      ctx,
      svg,
      leftX,
      topY,
      leftW,
      topH,
      "A · WALK-FORWARD OUT-OF-SAMPLE FORECAST",
      wfSteps,
      wfConf,
      wfErr,
      time,
      false
    );
    drawMadZPanel(
      ctx,
      svg,
      rightX,
      topY,
      rightW,
      topH,
      "B · SPEAKER ISOLATION MAD Z-SCORE",
      madBars,
      maxMadZ,
      focusSet,
      st,
      14,
      false
    );
    drawDeltaCosinePanel(
      ctx,
      svg,
      padX,
      botY,
      totalW,
      botH,
      "C · PAIRWISE FULL-SPACE ΔS_ij COSINE SHIFT HEATMAP",
      rData,
      focusSet,
      st
    );

    return svg;
  }

  return { render };
});
