(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.integrity = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
  const T = Svg.THEME;
  const U = Svg.util;

  function verdictColor(verdict, fcRisk) {
    const v = String(verdict || "").toLowerCase();
    if (v.includes("false") || v.includes("echo") || v.includes("compromis") || v.includes("high")) {
      return T.rose;
    }
    if (v.includes("caution") || v.includes("mixed") || v.includes("warn") || v.includes("moderate")) {
      return T.amber;
    }
    if (v.includes("genuine") || v.includes("healthy") || v.includes("evidence") || v.includes("high_integrity")) {
      return T.emerald;
    }
    if (U.safeNum(fcRisk, 0) >= 0.65) return T.rose;
    if (U.safeNum(fcRisk, 0) >= 0.4) return T.amber;
    return T.emerald;
  }

  function resolveEcpIdx(ecpRound, roundsArr) {
    if (ecpRound == null) return -1;
    if (typeof ecpRound === "number" && Number.isFinite(ecpRound)) {
      for (let i = 0; i < roundsArr.length; i++) {
        if (Number(roundsArr[i]) === ecpRound) return i;
      }
      if (ecpRound >= 0 && ecpRound < roundsArr.length) return Math.round(ecpRound);
    }
    const target = String(ecpRound);
    for (let i = 0; i < roundsArr.length; i++) {
      if (String(roundsArr[i]) === target) return i;
    }
    const numMatch = target.match(/\d+/);
    if (numMatch) {
      const n = Number(numMatch[0]) - 1;
      if (n >= 0 && n < roundsArr.length) return n;
    }
    return -1;
  }

  function speakerColorForTheme(rawColor, idx) {
    const palCol = T.palette[Math.abs(idx || 0) % T.palette.length];
    if (T.name === "paper") return palCol;
    return rawColor || palCol;
  }

  function formatRoundTag(rawVal, fallbackIdx) {
    if (rawVal == null) return "R" + (fallbackIdx + 1);
    const s = String(rawVal).trim();
    if (!s) return "R" + (fallbackIdx + 1);
    return /^[0-9]+$/.test(s) ? "R" + s : s;
  }

  function signedFmt(v, digits) {
    const n = U.safeNum(v, 0);
    return (n >= 0 ? "+" : "−") + U.fmt(Math.abs(n), digits);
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

  function trianglePoints(cx, cy, r) {
    return (
      U.r2(cx) +
      "," +
      U.r2(cy - r * 1.1) +
      " " +
      U.r2(cx + r) +
      "," +
      U.r2(cy + r * 0.85) +
      " " +
      U.r2(cx - r) +
      "," +
      U.r2(cy + r * 0.85)
    );
  }

  function resolveArchetype(prof) {
    if (prof && prof.archetype) return String(prof.archetype);
    const u = U.safeNum(prof && prof.uptake_u, 0);
    const a = U.safeNum(prof && prof.anchoring_a, 0);
    const r2 = U.safeNum(prof && prof.belief_fit_r2, 0);
    if (r2 < 0.3 && u > 1.2) return "Unexplained Drifter";
    if (a >= 1.5 && u <= 0.6) return "Anchored Holdout";
    if (a < 1.5 && u >= 0.85) return "High-Uptake Conceder";
    if (a >= 1.5 && u > 0.6) return "Balanced Deliberator";
    return "Low-Signal Moderate";
  }

  function archetypeColor(arch) {
    if (arch === "Anchored Holdout") return T.violet;
    if (arch === "High-Uptake Conceder") return T.emerald;
    if (arch === "Balanced Deliberator") return T.palette[0];
    if (arch === "Unexplained Drifter") return T.rose;
    return T.name === "paper" ? T.inkDim : T.inkMuted;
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

  function segmentsIntersect(ax, ay, bx, by, cx, cy, dx, dy) {
    const ccw = (p1x, p1y, p2x, p2y, p3x, p3y) =>
      (p3y - p1y) * (p2x - p1x) > (p2y - p1y) * (p3x - p1x);
    return (
      ccw(ax, ay, cx, cy, dx, dy) !== ccw(bx, by, cx, cy, dx, dy) &&
      ccw(ax, ay, bx, by, cx, cy) !== ccw(ax, ay, bx, by, dx, dy)
    );
  }

  function segmentHitsBox(x1, y1, x2, y2, box) {
    const rx1 = box.x;
    const ry1 = box.y;
    const rx2 = box.x + box.w;
    const ry2 = box.y + box.h;
    if (
      (x1 >= rx1 && x1 <= rx2 && y1 >= ry1 && y1 <= ry2) ||
      (x2 >= rx1 && x2 <= rx2 && y2 >= ry1 && y2 <= ry2)
    ) {
      return true;
    }
    return (
      segmentsIntersect(x1, y1, x2, y2, rx1, ry1, rx2, ry1) ||
      segmentsIntersect(x1, y1, x2, y2, rx2, ry1, rx2, ry2) ||
      segmentsIntersect(x1, y1, x2, y2, rx2, ry2, rx1, ry2) ||
      segmentsIntersect(x1, y1, x2, y2, rx1, ry2, rx1, ry1)
    );
  }

  function solveScatterLabels(items, bounds, obstacles, threshX, threshY) {
    const minX = bounds.x;
    const minY = bounds.y;
    const maxX = bounds.x + bounds.w;
    const maxY = bounds.y + bounds.h;
    const pad = 3.5;

    const prepared = items.map((it, idx) => {
      const fs = it.fontSize || 8.8;
      const w = Math.ceil(U.approxTextWidth(it.text, fs, false) + (it.padX || 6) * 2);
      const h = Math.ceil(fs + (it.padY || 4) * 2);
      return Object.assign({}, it, { idx, fs, w, h });
    });

    const neighborCount = prepared.map((a) => {
      let cnt = 0;
      for (let j = 0; j < prepared.length; j++) {
        if (Math.hypot(a.x - prepared[j].x, a.y - prepared[j].y) < 42) cnt++;
      }
      return cnt;
    });

    const order = prepared
      .map((it, i) => ({ it, i, dense: neighborCount[i] }))
      .sort((a, b) => {
        if (a.it.focused !== b.it.focused) return a.it.focused ? -1 : 1;
        if (a.dense !== b.dense) return a.dense - b.dense;
        return b.it.priority - a.it.priority;
      });

    function buildCandidates(it) {
      const cands = [];
      const r = it.dotR || 6;
      const w = it.w;
      const h = it.h;
      const close = [
        [r + 6, -h / 2],
        [-r - 6 - w, -h / 2],
        [-w / 2, -r - h - 5],
        [-w / 2, r + 5],
        [r + 5, -r - h - 2],
        [-r - 5 - w, -r - h - 2],
        [r + 5, r + 2],
        [-r - 5 - w, r + 2],
      ];
      for (let i = 0; i < close.length; i++) {
        cands.push({
          bx: U.clamp(it.x + close[i][0], minX, Math.max(minX, maxX - w)),
          by: U.clamp(it.y + close[i][1], minY, Math.max(minY, maxY - h)),
        });
      }
      const radii = [20, 34, 50, 68, 88, 112, 140, 172];
      const nAng = 16;
      for (let ri = 0; ri < radii.length; ri++) {
        const rad = radii[ri];
        for (let ai = 0; ai < nAng; ai++) {
          const ang = (ai / nAng) * Math.PI * 2 + (ri % 2) * (Math.PI / nAng);
          const cx = it.x + Math.cos(ang) * rad;
          const cy = it.y + Math.sin(ang) * rad;
          cands.push({
            bx: U.clamp(cx - w / 2, minX, Math.max(minX, maxX - w)),
            by: U.clamp(cy - h / 2, minY, Math.max(minY, maxY - h)),
          });
        }
      }
      return cands;
    }

    function scoreCandidate(it, bx, by, others) {
      const box = { x: bx, y: by, w: it.w, h: it.h };
      const ax = U.clamp(it.x, bx, bx + it.w);
      const ay = U.clamp(it.y, by, by + it.h);
      const dist = Math.hypot(ax - it.x, ay - it.y);
      let score = dist * 1.15;

      for (let j = 0; j < others.length; j++) {
        const o = others[j];
        if (!o || o.it.idx === it.idx) continue;
        if (boxesOverlap(box, o.box, pad)) score += 100000;
        if (
          dist > 6 &&
          o.dist > 6 &&
          segmentsIntersect(it.x, it.y, ax, ay, o.it.x, o.it.y, o.ax, o.ay)
        ) {
          score += 550;
        }
      }
      for (let j = 0; j < obstacles.length; j++) {
        const ob = obstacles[j];
        if (boxesOverlap(box, ob, ob.pad != null ? ob.pad : 2)) {
          score += ob.weight || 4000;
        }
        if (ob.blockLeader && dist > 6 && segmentHitsBox(it.x, it.y, ax, ay, ob)) {
          score += 900;
        }
      }
      if (threshX >= bx - 2 && threshX <= bx + it.w + 2) score += 28;
      if (threshY >= by - 2 && threshY <= by + it.h + 2) score += 28;
      return { score, box, ax, ay, dist };
    }

    const slots = new Array(prepared.length).fill(null);
    for (let k = 0; k < order.length; k++) {
      const it = order[k].it;
      const cands = buildCandidates(it);
      let best = null;
      for (let c = 0; c < cands.length; c++) {
        const res = scoreCandidate(it, cands[c].bx, cands[c].by, slots);
        if (!best || res.score < best.score) {
          best = Object.assign({ it, lx: cands[c].bx, ly: cands[c].by, w: it.w, h: it.h }, res);
        }
      }
      slots[it.idx] = best;
    }

    for (let pass = 0; pass < 2; pass++) {
      for (let k = 0; k < order.length; k++) {
        const it = order[k].it;
        const cands = buildCandidates(it);
        let best = slots[it.idx];
        const curScore = scoreCandidate(it, best.lx, best.ly, slots).score;
        best = Object.assign({}, best, { score: curScore });
        for (let c = 0; c < cands.length; c++) {
          const res = scoreCandidate(it, cands[c].bx, cands[c].by, slots);
          if (res.score + 0.5 < best.score) {
            best = Object.assign({ it, lx: cands[c].bx, ly: cands[c].by, w: it.w, h: it.h }, res);
          }
        }
        slots[it.idx] = best;
      }
    }

    return slots.filter(Boolean);
  }

  function drawNoveltyPanel(svg, ctx, box, opts) {
    const { x, y, w, h } = box;
    const { iData, roundsArr, novelty, normDis, fcRisk, verdict, vCol, time, isDossier } = opts;
    const novMargins = Array.isArray(iData.round_novelty_margins) ? iData.round_novelty_margins : [];

    svg.add(
      U.drawPanel(ctx, x, y, w, h, {
        title: "A · EVIDENCE NOVELTY DECAY & DISAGREEMENT",
        rightText:
          iData.ecp_round != null ? "ECP Collapse @ R" + String(iData.ecp_round).replace(/^R/i, "") : "No ECP Collapse",
        rightColor: iData.ecp_round != null ? T.rose : T.emerald,
      })
    );

    const nPts = Math.max(roundsArr.length, novelty.length, novMargins.length, normDis.length);
    const gaugeH = isDossier ? 62 : 72;
    const legY = y + 43;
    const plotX = x + 52;
    const rightPad = 48;
    const plotY = y + 57;
    const plotW = Math.max(140, w - 52 - rightPad);
    const plotH = Math.max(104, h - 57 - gaugeH - 36);

    if (nPts >= 2) {
      const novColor = T.teal;
      const marginColor = T.cyan;
      const disColor = T.ink;

      const legFs = w < 540 ? 8.1 : 8.5;
      const legItems = [
        { kind: "circle", label: "Novel Rate (%)", col: novColor, dash: null },
        { kind: "square", label: "Novelty Margin 1−s_max (%)", col: marginColor, dash: "4 2.5" },
        { kind: "tri", label: "Disagreement d_k/d_0", col: disColor, dash: "2 2" },
      ];
      let lx = x + 16;
      legItems.forEach((li) => {
        const mx = lx + 9;
        svg.add(
          ctx.el("line", {
            x1: U.r2(lx),
            y1: U.r2(legY),
            x2: U.r2(lx + 18),
            y2: U.r2(legY),
            stroke: li.col,
            "stroke-width": 1.9,
            "stroke-dasharray": li.dash,
          })
        );
        if (li.kind === "circle") {
          svg.add(
            ctx.el("circle", {
              cx: U.r2(mx),
              cy: U.r2(legY),
              r: 2.8,
              fill: li.col,
              stroke: T.panel,
              "stroke-width": 0.7,
            })
          );
        } else if (li.kind === "square") {
          svg.add(
            ctx.el("rect", {
              x: U.r2(mx - 2.4),
              y: U.r2(legY - 2.4),
              width: 4.8,
              height: 4.8,
              fill: li.col,
              stroke: T.panel,
              "stroke-width": 0.7,
            })
          );
        } else {
          svg.add(
            ctx.el("polygon", {
              points: trianglePoints(mx, legY, 3.1),
              fill: li.col,
              stroke: T.panel,
              "stroke-width": 0.65,
            })
          );
        }
        svg.add(
          ctx.text(li.label, {
            x: U.r2(lx + 22),
            y: U.r2(legY),
            dy: "0.35em",
            className: "k-sans",
            "font-size": legFs,
            fill: T.inkMuted,
          })
        );
        lx += 22 + U.approxTextWidth(li.label, legFs, false) + 14;
      });

      const leftMax = 110;
      const maxNormDis = Math.max(0.1, ...normDis.map((v) => U.safeNum(v, 0)));
      const rightMax = Math.max(1.35, maxNormDis * 1.25);

      const mapTX = (i) => plotX + (i / Math.max(1, nPts - 1)) * plotW;
      const mapLeftY = (pct) =>
        plotY + plotH - (U.clamp(U.safeNum(pct, 0), 0, leftMax) / leftMax) * plotH;
      const mapRightY = (v) =>
        plotY + plotH - (U.clamp(U.safeNum(v, 0), 0, rightMax) / rightMax) * plotH;

      [0, 25, 50, 75, 100].forEach((pct) => {
        const gy = mapLeftY(pct);
        svg.add(
          ctx.el("line", {
            x1: U.r2(plotX),
            y1: U.r2(gy),
            x2: U.r2(plotX + plotW),
            y2: U.r2(gy),
            stroke: T.grid,
            "stroke-width": 0.85,
          }),
          ctx.el("line", {
            x1: U.r2(plotX - 3.5),
            y1: U.r2(gy),
            x2: U.r2(plotX),
            y2: U.r2(gy),
            stroke: novColor,
            "stroke-opacity": 0.75,
            "stroke-width": 0.9,
          }),
          ctx.text(pct + "%", {
            x: U.r2(plotX - 6),
            y: U.r2(gy),
            dy: "0.35em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 8.4,
            fill: novColor,
          })
        );
      });

      const rightTicks = U.niceTicks(0, rightMax, 5);
      const rightNeedTwo = rightTicks.some((tv) => Math.abs(tv * 10 - Math.round(tv * 10)) > 1e-4);
      rightTicks.forEach((tv) => {
        const gy = mapRightY(tv);
        if (gy < plotY - 2 || gy > plotY + plotH + 2) return;
        svg.add(
          ctx.el("line", {
            x1: U.r2(plotX + plotW),
            y1: U.r2(gy),
            x2: U.r2(plotX + plotW + 3.5),
            y2: U.r2(gy),
            stroke: T.inkMuted,
            "stroke-opacity": 0.75,
            "stroke-width": 0.9,
          }),
          ctx.text(U.fmt(tv, rightNeedTwo ? 2 : 1), {
            x: U.r2(plotX + plotW + 6),
            y: U.r2(gy),
            dy: "0.35em",
            "text-anchor": "start",
            className: "k-mono",
            "font-size": 8.4,
            fill: T.inkMuted,
          })
        );
      });

      const novPts = novelty.map((v, i) => [mapTX(i), mapLeftY(U.safeNum(v, 0) * 100)]);
      if (novPts.length >= 2) {
        const areaPoly = [
          U.r2(novPts[0][0]) + "," + U.r2(plotY + plotH),
          ...novPts.map((pt) => U.r2(pt[0]) + "," + U.r2(pt[1])),
          U.r2(novPts[novPts.length - 1][0]) + "," + U.r2(plotY + plotH),
        ].join(" ");
        svg.add(
          ctx.el("polygon", {
            points: areaPoly,
            fill: novColor,
            "fill-opacity": T.name === "paper" ? 0.13 : 0.16,
          }),
          ctx.el("path", {
            d: U.polylinePath(novPts),
            fill: "none",
            stroke: novColor,
            "stroke-width": 2.3,
            "stroke-linejoin": "round",
          })
        );
      }

      const marginPts = novMargins.map((v, i) => [mapTX(i), mapLeftY(U.safeNum(v, 0) * 100)]);
      if (marginPts.length >= 2) {
        svg.add(
          ctx.el("path", {
            d: U.polylinePath(marginPts),
            fill: "none",
            stroke: marginColor,
            "stroke-width": 1.85,
            "stroke-dasharray": "5 3",
            "stroke-linejoin": "round",
          })
        );
      }

      const ecpIdx = resolveEcpIdx(iData.ecp_round, roundsArr);
      const ecpX = ecpIdx >= 0 && ecpIdx < nPts ? mapTX(ecpIdx) : null;

      const disPts = normDis.map((v, i) => [mapTX(i), mapRightY(v)]);

      if (iData.novelty_threshold != null && Number.isFinite(Number(iData.novelty_threshold))) {
        const th = Number(iData.novelty_threshold);
        const thPct = th <= 1.5 ? th * 100 : th;
        const thY = mapLeftY(thPct);
        if (thY >= plotY && thY <= plotY + plotH) {
          const tauTxt = "τ_nov=" + U.fmt(th, 2);
          const tauW = Math.ceil(U.approxTextWidth(tauTxt, 8.2, true) + 8);
          const tauH = 13;
          const allCurvePts = [...novPts, ...marginPts, ...disPts];
          const tauCands = [
            { x: plotX + plotW - tauW - 4, y: thY + 4 },
            { x: plotX + plotW - tauW - 4, y: thY - tauH - 3 },
            { x: plotX + 4, y: thY + 4 },
            { x: plotX + 4, y: thY - tauH - 3 },
          ];
          let bestTau = tauCands[0];
          let bestTauScore = Infinity;
          tauCands.forEach((cand, cIdx) => {
            const cx = U.clamp(cand.x, plotX + 3, plotX + plotW - tauW - 3);
            const cy = U.clamp(cand.y, plotY + 3, plotY + plotH - tauH - 3);
            let sc = cIdx * 4;
            if (ecpX != null && ecpX >= cx - 6 && ecpX <= cx + tauW + 6 && cy < plotY + 32) {
              sc += 500;
            }
            for (let k = 0; k < allCurvePts.length; k++) {
              const pt = allCurvePts[k];
              if (pt[0] >= cx - 10 && pt[0] <= cx + tauW + 10) {
                const dy = Math.abs(pt[1] - (cy + tauH / 2));
                if (dy < 12) sc += (12 - dy) * 20;
              }
            }
            if (sc < bestTauScore) {
              bestTauScore = sc;
              bestTau = { x: cx, y: cy };
            }
          });
          svg.add(
            ctx.el("line", {
              x1: U.r2(plotX),
              y1: U.r2(thY),
              x2: U.r2(plotX + plotW),
              y2: U.r2(thY),
              stroke: T.emerald,
              "stroke-opacity": 0.65,
              "stroke-dasharray": "4 3",
              "stroke-width": 1.1,
            }),
            ctx.el("rect", {
              x: U.r2(bestTau.x),
              y: U.r2(bestTau.y),
              width: U.r2(tauW),
              height: tauH,
              rx: 3,
              fill: T.panel,
              "fill-opacity": 0.94,
            }),
            ctx.text(tauTxt, {
              x: U.r2(bestTau.x + tauW / 2),
              y: U.r2(bestTau.y + tauH / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 8.2,
              fill: T.emerald,
            })
          );
        }
      }

      if (disPts.length >= 2) {
        svg.add(
          ctx.el("path", {
            d: U.polylinePath(disPts),
            fill: "none",
            stroke: T.panel,
            "stroke-opacity": 0.72,
            "stroke-width": 3.6,
            "stroke-linejoin": "round",
          }),
          ctx.el("path", {
            d: U.polylinePath(disPts),
            fill: "none",
            stroke: disColor,
            "stroke-width": 2.0,
            "stroke-dasharray": "2.4 2.4",
            "stroke-linejoin": "round",
          })
        );
      }

      const markerStride = Math.max(1, Math.ceil(nPts / 18));
      for (let i = 0; i < novPts.length; i += markerStride) {
        svg.add(
          ctx.el("circle", {
            cx: U.r2(novPts[i][0]),
            cy: U.r2(novPts[i][1]),
            r: 3.3,
            fill: novColor,
            stroke: T.panel,
            "stroke-width": 0.95,
          })
        );
      }
      for (let i = 0; i < marginPts.length; i += markerStride) {
        svg.add(
          ctx.el("rect", {
            x: U.r2(marginPts[i][0] - 2.6),
            y: U.r2(marginPts[i][1] - 2.6),
            width: 5.2,
            height: 5.2,
            fill: marginColor,
            stroke: T.panel,
            "stroke-width": 0.85,
          })
        );
      }
      for (let i = 0; i < disPts.length; i += markerStride) {
        svg.add(
          ctx.el("polygon", {
            points: trianglePoints(disPts[i][0], disPts[i][1], 3.5),
            fill: disColor,
            stroke: T.panel,
            "stroke-width": 0.85,
          })
        );
      }

      if (ecpX != null) {
        svg.add(
          ctx.el("line", {
            x1: U.r2(ecpX),
            y1: U.r2(plotY),
            x2: U.r2(ecpX),
            y2: U.r2(plotY + plotH),
            stroke: T.rose,
            "stroke-width": 1.8,
            "stroke-dasharray": "5 2.5 1.5 2.5",
          })
        );
        const ecpText = "ECP " + formatRoundTag(roundsArr[ecpIdx], ecpIdx);
        const ecpW = Math.max(66, Math.ceil(U.approxTextWidth(ecpText, 8.8, true) + 14));
        const placeLeft = ecpX + 6 + ecpW > plotX + plotW - 4;
        const ecpPillX = placeLeft
          ? U.clamp(ecpX - ecpW - 6, plotX + 4, plotX + plotW - ecpW - 4)
          : U.clamp(ecpX + 6, plotX + 4, plotX + plotW - ecpW - 4);
        svg.add(
          ctx.el("rect", {
            x: U.r2(ecpPillX),
            y: U.r2(plotY + 5),
            width: U.r2(ecpW),
            height: 17,
            rx: 8.5,
            fill: T.panel,
          })
        );
        const ecpPill = U.drawPill(ctx, ecpPillX, plotY + 5, ecpText, {
          color: T.rose,
          fontSize: 8.8,
          height: 17,
          padX: 7,
          mono: true,
          minWidth: ecpW,
        });
        svg.add(ecpPill.node);
      }

      if (time.nowIdx < nPts) {
        const nx = mapTX(time.nowIdx);
        svg.add(
          ctx.el("line", {
            x1: U.r2(nx),
            y1: U.r2(plotY),
            x2: U.r2(nx),
            y2: U.r2(plotY + plotH),
            stroke: T.gold,
            "stroke-opacity": 0.55,
            "stroke-dasharray": "2 3",
            "stroke-width": 1.1,
          })
        );
      }

      svg.add(
        ctx.el("rect", {
          x: U.r2(plotX),
          y: U.r2(plotY),
          width: U.r2(plotW),
          height: U.r2(plotH),
          fill: "none",
          stroke: T.borderStrong,
          "stroke-opacity": 0.45,
          "stroke-width": 1,
        }),
        ctx.text("Novelty / Margin (%)", {
          x: U.r2(plotX - 38),
          y: U.r2(plotY + plotH / 2),
          "text-anchor": "middle",
          transform: "rotate(-90 " + U.r2(plotX - 38) + " " + U.r2(plotY + plotH / 2) + ")",
          className: "k-mono",
          "font-size": 8.4,
          fill: novColor,
        }),
        ctx.text("Disagreement d_k/d_0", {
          x: U.r2(plotX + plotW + 37),
          y: U.r2(plotY + plotH / 2),
          "text-anchor": "middle",
          transform: "rotate(90 " + U.r2(plotX + plotW + 37) + " " + U.r2(plotY + plotH / 2) + ")",
          className: "k-mono",
          "font-size": 8.4,
          fill: T.inkMuted,
        })
      );

      const xTicks =
        isDossier && nPts <= 12
          ? Array.from({ length: nPts }, (_, i) => i)
          : U.sampleIndices(nPts, isDossier ? 8 : 7, [
              ecpIdx >= 0 ? ecpIdx : 0,
              Math.min(nPts - 1, time.nowIdx),
            ]);
      xTicks.forEach((ri) => {
        const lbl = isDossier
          ? formatRoundTag(roundsArr[ri], ri)
          : roundsArr[ri] != null
          ? String(roundsArr[ri])
          : "R" + (ri + 1);
        svg.add(
          ctx.text(lbl, {
            x: U.r2(mapTX(ri)),
            y: U.r2(plotY + plotH + 14),
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": 8.6,
            fill: ri === ecpIdx ? T.rose : ri === time.nowIdx ? T.gold : T.inkDim,
          })
        );
      });
    }

    const gBoxX = x + 14;
    const gBoxY = y + h - gaugeH - (isDossier ? 8 : 10);
    const gBoxW = w - 28;
    const gTrackX = gBoxX + 14;
    const gTrackY = gBoxY + (isDossier ? 35 : 42);
    const gTrackW = gBoxW - 28;
    const gTrackH = isDossier ? 10 : 12;

    svg.add(
      ctx.el("rect", {
        x: U.r2(gBoxX),
        y: U.r2(gBoxY),
        width: U.r2(gBoxW),
        height: U.r2(gaugeH),
        rx: 6,
        fill: T.panelInset,
        stroke: vCol,
        "stroke-opacity": 0.35,
        "stroke-width": 0.9,
      }),
      ctx.text("FALSE-CONSENSUS RISK GAUGE", {
        x: U.r2(gTrackX),
        y: U.r2(gBoxY + (isDossier ? 16 : 17)),
        className: "k-mono",
        "font-size": isDossier ? 8.8 : 9,
        "font-weight": "700",
        fill: T.inkMuted,
      })
    );

    const vFs = isDossier ? 8.8 : 9.4;
    const vText = U.trunc(verdict, isDossier ? 24 : 18) + " · " + U.fmt(fcRisk, 2);
    const vPillW = Math.ceil(U.approxTextWidth(vText, vFs, true) + 16);
    const vPill = U.drawPill(ctx, gBoxX + gBoxW - 12 - vPillW, gBoxY + (isDossier ? 6 : 8), vText, {
      color: vCol,
      fontSize: vFs,
      height: isDossier ? 18 : 20,
      padX: 8,
      mono: true,
    });
    svg.add(vPill.node);

    svg.add(
      ctx.el("rect", {
        x: U.r2(gTrackX),
        y: U.r2(gTrackY),
        width: U.r2(gTrackW * 0.4),
        height: gTrackH,
        rx: 3,
        fill: T.emerald,
        "fill-opacity": T.name === "paper" ? 0.34 : 0.32,
      }),
      ctx.el("rect", {
        x: U.r2(gTrackX + gTrackW * 0.4),
        y: U.r2(gTrackY),
        width: U.r2(gTrackW * 0.25),
        height: gTrackH,
        fill: T.amber,
        "fill-opacity": T.name === "paper" ? 0.38 : 0.35,
      }),
      ctx.el("rect", {
        x: U.r2(gTrackX + gTrackW * 0.65),
        y: U.r2(gTrackY),
        width: U.r2(gTrackW * 0.35),
        height: gTrackH,
        rx: 3,
        fill: T.rose,
        "fill-opacity": T.name === "paper" ? 0.38 : 0.38,
      }),
      ctx.el("line", {
        x1: U.r2(gTrackX + gTrackW * 0.65),
        y1: U.r2(gTrackY - 4),
        x2: U.r2(gTrackX + gTrackW * 0.65),
        y2: U.r2(gTrackY + gTrackH + 4),
        stroke: T.rose,
        "stroke-width": 1.4,
        "stroke-dasharray": "2 2",
      }),
      ctx.text("0.65 alert", {
        x: U.r2(gTrackX + gTrackW * 0.65 + 5),
        y: U.r2(gTrackY + gTrackH + (isDossier ? 11 : 12)),
        className: "k-mono",
        "font-size": 8.2,
        fill: T.rose,
      }),
      ctx.text("0.00", {
        x: U.r2(gTrackX),
        y: U.r2(gTrackY + gTrackH + (isDossier ? 11 : 12)),
        className: "k-mono",
        "font-size": 8.2,
        fill: T.inkDim,
      }),
      ctx.text("1.00", {
        x: U.r2(gTrackX + gTrackW),
        y: U.r2(gTrackY + gTrackH + (isDossier ? 11 : 12)),
        "text-anchor": "end",
        className: "k-mono",
        "font-size": 8.2,
        fill: T.inkDim,
      })
    );

    const needleX = gTrackX + fcRisk * gTrackW;
    svg.add(
      ctx.el("rect", {
        x: U.r2(needleX - 3),
        y: U.r2(gTrackY - 4),
        width: 6,
        height: gTrackH + 8,
        rx: 2,
        fill: vCol,
        stroke: T.inkStrong,
        "stroke-width": 1.2,
      })
    );
  }

  function drawTaxonomyPanel(svg, ctx, box, opts) {
    const { x, y, w, h } = box;
    const { iData, totals, echoShare, roundsArr, time } = opts;

    const echoNum = U.safeNum(totals.echo_share, 0);
    svg.add(
      U.drawPanel(ctx, x, y, w, h, {
        title: "B · ROUND-BY-ROUND STANCE-MOVE TAXONOMY (HAO ET AL.)",
        rightText: "Echo Share " + echoShare,
        rightColor: echoNum > 0.45 ? T.rose : echoNum > 0.25 ? T.amber : T.emerald,
      })
    );

    const rawTrans = Array.isArray(iData.round_transitions) ? iData.round_transitions : [];
    if (!rawTrans.length) {
      svg.add(
        U.drawEmptyState(ctx, x + 14, y + 42, w - 28, h - 56, "No round-by-round stance transitions")
      );
      return;
    }

    const ecpRoundNum = iData.ecp_round != null ? String(iData.ecp_round).replace(/^R/i, "") : null;
    const ecpRawIdx =
      ecpRoundNum != null
        ? rawTrans.findIndex((tr) => String(tr.round).replace(/^R/i, "") === ecpRoundNum)
        : -1;
    const nowRoundVal = roundsArr[time.nowIdx] != null ? String(roundsArr[time.nowIdx]).replace(/^R/i, "") : null;
    const nowRawIdx =
      nowRoundVal != null
        ? rawTrans.findIndex((tr) => String(tr.round).replace(/^R/i, "") === nowRoundVal)
        : -1;

    const pickedIdxs =
      rawTrans.length > 24
        ? U.sampleIndices(rawTrans.length, 24, [
            ...(ecpRawIdx >= 0 ? [ecpRawIdx] : []),
            ...(nowRawIdx >= 0 ? [nowRawIdx] : []),
          ])
        : rawTrans.map((_, idx) => idx);

    const rows = pickedIdxs.map((idx) => {
      const tr = rawTrans[idx] || {};
      const ev = Math.max(0, U.safeNum(tr.evidence_shift, 0));
      const echo = Math.max(0, U.safeNum(tr.echo_assimilation, 0));
      const iso = Math.max(0, U.safeNum(tr.isolation, 0));
      const anch = Math.max(0, U.safeNum(tr.anchored, 0));
      return {
        rawIdx: idx,
        round: tr.round != null ? tr.round : idx + 2,
        ev,
        echo,
        iso,
        anch,
        total: ev + echo + iso + anch,
      };
    });

    const evTot = Math.max(0, U.safeNum(totals.evidence_shift, 0));
    const echoTot = Math.max(0, U.safeNum(totals.echo_assimilation, 0));
    const isoTot = Math.max(0, U.safeNum(totals.isolation, 0));
    const legItems = [
      { label: "Evidence Shift (" + evTot + ")", fill: T.emerald, fillOp: 0.86, stroke: null },
      { label: "Echo Assim. (" + echoTot + ")", fill: T.rose, fillOp: 0.86, stroke: null },
      { label: "Isolation (" + isoTot + ")", fill: T.amber, fillOp: 0.86, stroke: null },
      { label: "Anchored", fill: T.hairline, fillOp: 0.28, stroke: T.hairline },
    ];

    const legY = y + 44;
    let lx = x + 46;
    legItems.forEach((li) => {
      svg.add(
        ctx.el("rect", {
          x: U.r2(lx),
          y: U.r2(legY - 4.5),
          width: 9,
          height: 9,
          rx: 2,
          fill: li.fill,
          "fill-opacity": li.fillOp,
          stroke: li.stroke || "none",
          "stroke-opacity": li.stroke ? 0.55 : null,
          "stroke-width": li.stroke ? 0.8 : null,
        }),
        ctx.text(li.label, {
          x: U.r2(lx + 13),
          y: U.r2(legY),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 8.9,
          fill: T.inkMuted,
        })
      );
      lx += 13 + U.approxTextWidth(li.label, 8.9, false) + 14;
    });

    const plotX = x + 46;
    const plotY = y + 60;
    const plotW = w - 64;
    const plotH = Math.max(110, h - 60 - 42);

    const maxStack = Math.max(1, ...rows.map((r) => r.total));
    const rawStep = Math.max(1, Math.ceil((maxStack * 1.08) / 4));
    const niceSteps = [1, 2, 3, 4, 5, 10, 15, 20, 25, 50, 100];
    let yStep = niceSteps.find((s) => s >= rawStep);
    if (!yStep) yStep = Math.ceil(rawStep / 50) * 50;
    const yMax = Math.max(yStep * 2, Math.ceil((maxStack * 1.06) / yStep) * yStep);
    const mapY = (v) => plotY + plotH - (U.clamp(v, 0, yMax) / yMax) * plotH;

    for (let iv = 0; iv <= yMax; iv += yStep) {
      const gy = mapY(iv);
      svg.add(
        ctx.el("line", {
          x1: U.r2(plotX),
          y1: U.r2(gy),
          x2: U.r2(plotX + plotW),
          y2: U.r2(gy),
          stroke: T.grid,
          "stroke-width": 0.85,
        }),
        ctx.text(String(iv), {
          x: U.r2(plotX - 7),
          y: U.r2(gy),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.6,
          fill: T.inkDim,
        })
      );
    }

    const slotW = plotW / rows.length;
    const barW = U.clamp(slotW * 0.56, 6, 34);
    const solidOp = T.name === "paper" ? 0.88 : 0.84;

    rows.forEach((row, i) => {
      const cx = plotX + (i + 0.5) * slotW;
      let acc = 0;
      const stack = [
        { val: row.ev, fill: T.emerald, op: solidOp, anchored: false },
        { val: row.echo, fill: T.rose, op: solidOp, anchored: false },
        { val: row.iso, fill: T.amber, op: solidOp, anchored: false },
        { val: row.anch, fill: T.hairline, op: 0.28, anchored: true },
      ];

      stack.forEach((seg) => {
        if (seg.val <= 0) return;
        const yBot = mapY(acc);
        const yTop = mapY(acc + seg.val);
        const segH = Math.max(1.2, yBot - yTop);
        acc += seg.val;
        svg.add(
          ctx.el("rect", {
            x: U.r2(cx - barW / 2),
            y: U.r2(yTop),
            width: U.r2(barW),
            height: U.r2(segH),
            rx: 1.5,
            fill: seg.fill,
            "fill-opacity": seg.op,
            stroke: seg.anchored ? T.hairline : T.panel,
            "stroke-opacity": seg.anchored ? 0.42 : 0.85,
            "stroke-width": seg.anchored ? 0.75 : 0.85,
          })
        );
        if (!seg.anchored && segH >= 15 && barW >= 18) {
          svg.add(
            ctx.text(String(seg.val), {
              x: U.r2(cx),
              y: U.r2(yTop + segH / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 8.2,
              "font-weight": "700",
              fill: T.onAccent,
            })
          );
        }
      });

      if (row.rawIdx === ecpRawIdx) {
        svg.add(
          ctx.el("line", {
            x1: U.r2(cx),
            y1: U.r2(plotY),
            x2: U.r2(cx),
            y2: U.r2(plotY + plotH),
            stroke: T.rose,
            "stroke-width": 1.3,
            "stroke-dasharray": "4 3",
            "stroke-opacity": 0.75,
          })
        );
      }
    });

    svg.add(
      ctx.el("rect", {
        x: U.r2(plotX),
        y: U.r2(plotY),
        width: U.r2(plotW),
        height: U.r2(plotH),
        fill: "none",
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
      }),
      ctx.text("Agent Transitions", {
        x: U.r2(plotX - 31),
        y: U.r2(plotY + plotH / 2),
        "text-anchor": "middle",
        transform: "rotate(-90 " + U.r2(plotX - 31) + " " + U.r2(plotY + plotH / 2) + ")",
        className: "k-mono",
        "font-size": 8.6,
        fill: T.inkMuted,
      }),
      ctx.text(
        rawTrans.length > 24
          ? "Transition Round (24 of " + rawTrans.length + " sampled)"
          : "Transition Round",
        {
          x: U.r2(plotX + plotW / 2),
          y: U.r2(plotY + plotH + 30),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.6,
          fill: T.inkMuted,
        }
      )
    );

    const mustSlots = new Set(
      [
        ecpRawIdx >= 0 ? rows.findIndex((r) => r.rawIdx === ecpRawIdx) : -1,
        nowRawIdx >= 0 ? rows.findIndex((r) => r.rawIdx === nowRawIdx) : -1,
      ].filter((k) => k >= 0)
    );
    const rawTickSlots =
      rows.length > 12
        ? U.sampleIndices(rows.length, 9, Array.from(mustSlots))
        : rows.map((_, i) => i);
    const xTickSlots =
      rows.length > 12
        ? rawTickSlots.filter((slotIdx) => {
            if (mustSlots.has(slotIdx)) return true;
            for (const ms of mustSlots) {
              if (Math.abs(slotIdx - ms) * slotW < 28) return false;
            }
            return true;
          })
        : rawTickSlots;

    xTickSlots.forEach((slotIdx) => {
      const row = rows[slotIdx];
      const cx = plotX + (slotIdx + 0.5) * slotW;
      const isEcp = row.rawIdx === ecpRawIdx;
      const isNow = row.rawIdx === nowRawIdx;
      svg.add(
        ctx.text(formatRoundTag(row.round, slotIdx + 1), {
          x: U.r2(cx),
          y: U.r2(plotY + plotH + 14),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.6,
          fill: isEcp ? T.rose : isNow ? T.gold : T.inkDim,
        })
      );
    });
  }

  function drawBeliefScatterPanel(svg, ctx, box, opts) {
    const { x, y, w, h } = box;
    const { title, profiles, bundle, focusSet, st } = opts;

    svg.add(
      U.drawPanel(ctx, x, y, w, h, {
        title,
        rightText: "Size ∝ R² · a=1.5, u=0.72",
        rightColor: T.cyan,
      })
    );

    if (!profiles.length) {
      svg.add(
        U.drawEmptyState(ctx, x + 14, y + 42, w - 28, h - 56, "No agent belief-engine profiles")
      );
      return;
    }

    const archOrder = [
      "Anchored Holdout",
      "Balanced Deliberator",
      "High-Uptake Conceder",
      "Unexplained Drifter",
      "Low-Signal Moderate",
    ];
    const presentArch = new Set(profiles.map((p) => resolveArchetype(p)));
    const activeArch = archOrder.filter((a) => presentArch.has(a));

    const legY = y + 43;
    const legFs = activeArch.length >= 4 ? 8.1 : 8.6;
    const legGap = activeArch.length >= 4 ? 10 : 14;
    let legX = x + 16;
    activeArch.forEach((arch) => {
      const col = archetypeColor(arch);
      const itemW = 12 + U.approxTextWidth(arch, legFs, false);
      if (legX + itemW > x + w - 12) return;
      svg.add(
        ctx.el("circle", {
          cx: U.r2(legX + 4),
          cy: U.r2(legY),
          r: 3.6,
          fill: col,
          stroke: T.panel,
          "stroke-width": 0.8,
        }),
        ctx.text(arch, {
          x: U.r2(legX + 11),
          y: U.r2(legY),
          dy: "0.35em",
          className: "k-sans",
          "font-size": legFs,
          "font-weight": "600",
          fill: T.inkMuted,
        })
      );
      legX += itemW + legGap;
    });

    const scX = x + 48;
    const scY = y + 57;
    const scW = w - 64;
    const scH = h - 101;

    const aVals = profiles.map((p) => U.safeNum(p.anchoring_a, 0));
    const uVals = profiles.map((p) => U.safeNum(p.uptake_u, 0));
    const aMax = Math.max(3.2, ...aVals) * 1.14;
    const uMax = Math.max(1.6, ...uVals) * 1.16;
    const aMin = -0.05 * aMax;
    const uMin = -0.06 * uMax;
    const aSpan = Math.max(1e-3, aMax - aMin);
    const uSpan = Math.max(1e-3, uMax - uMin);

    const mapA = (a) => scX + ((U.clamp(a, aMin, aMax) - aMin) / aSpan) * scW;
    const mapU = (u) => scY + scH - ((U.clamp(u, uMin, uMax) - uMin) / uSpan) * scH;

    const qAX = mapA(1.5);
    const qUY = mapU(0.72);

    svg.add(
      ctx.el("rect", {
        x: U.r2(scX),
        y: U.r2(scY),
        width: U.r2(Math.max(0, qAX - scX)),
        height: U.r2(Math.max(0, qUY - scY)),
        fill: T.emerald,
        "fill-opacity": 0.055,
      }),
      ctx.el("rect", {
        x: U.r2(qAX),
        y: U.r2(scY),
        width: U.r2(Math.max(0, scX + scW - qAX)),
        height: U.r2(Math.max(0, qUY - scY)),
        fill: T.palette[0],
        "fill-opacity": 0.055,
      }),
      ctx.el("rect", {
        x: U.r2(scX),
        y: U.r2(qUY),
        width: U.r2(Math.max(0, qAX - scX)),
        height: U.r2(Math.max(0, scY + scH - qUY)),
        fill: T.inkDim,
        "fill-opacity": 0.035,
      }),
      ctx.el("rect", {
        x: U.r2(qAX),
        y: U.r2(qUY),
        width: U.r2(Math.max(0, scX + scW - qAX)),
        height: U.r2(Math.max(0, scY + scH - qUY)),
        fill: T.violet,
        "fill-opacity": 0.06,
      })
    );

    U.niceTicks(0, aMax, 5).forEach((av) => {
      const gx = mapA(av);
      if (gx < scX - 1 || gx > scX + scW + 1) return;
      svg.add(
        ctx.el("line", {
          x1: U.r2(gx),
          y1: U.r2(scY),
          x2: U.r2(gx),
          y2: U.r2(scY + scH),
          stroke: T.grid,
          "stroke-width": 0.8,
        }),
        ctx.text(U.fmt(av, 1), {
          x: U.r2(gx),
          y: U.r2(scY + scH + 14),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.6,
          fill: T.inkDim,
        })
      );
    });

    U.niceTicks(0, uMax, 5).forEach((uv) => {
      const gy = mapU(uv);
      if (gy < scY - 1 || gy > scY + scH + 1) return;
      svg.add(
        ctx.el("line", {
          x1: U.r2(scX),
          y1: U.r2(gy),
          x2: U.r2(scX + scW),
          y2: U.r2(gy),
          stroke: T.grid,
          "stroke-width": 0.8,
        }),
        ctx.text(U.fmt(uv, 2), {
          x: U.r2(scX - 7),
          y: U.r2(gy),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.6,
          fill: T.inkDim,
        })
      );
    });

    const tlTxt = "High-Uptake / Drifters";
    const trTxt = "Balanced Deliberators";
    const blTxt = "Low-Signal Moderates";
    const brTxt = "Anchored Holdouts";
    const blY = Math.min(scY + scH - 8, qUY + 13);
    const brY = Math.min(scY + scH - 8, qUY + 13);

    svg.add(
      ctx.el("line", {
        x1: U.r2(qAX),
        y1: U.r2(scY),
        x2: U.r2(qAX),
        y2: U.r2(scY + scH),
        stroke: T.hairline,
        "stroke-opacity": 0.55,
        "stroke-dasharray": "4 3",
        "stroke-width": 1.1,
      }),
      ctx.el("line", {
        x1: U.r2(scX),
        y1: U.r2(qUY),
        x2: U.r2(scX + scW),
        y2: U.r2(qUY),
        stroke: T.hairline,
        "stroke-opacity": 0.55,
        "stroke-dasharray": "4 3",
        "stroke-width": 1.1,
      }),
      ctx.text(tlTxt, {
        x: U.r2(scX + 7),
        y: U.r2(scY + 13),
        className: "k-sans",
        "font-size": 8.6,
        "font-weight": "700",
        fill: T.emerald,
      }),
      ctx.text(trTxt, {
        x: U.r2(scX + scW - 7),
        y: U.r2(scY + 13),
        "text-anchor": "end",
        className: "k-sans",
        "font-size": 8.6,
        "font-weight": "700",
        fill: T.palette[0],
      }),
      ctx.text(blTxt, {
        x: U.r2(scX + 7),
        y: U.r2(blY),
        className: "k-sans",
        "font-size": 8.4,
        "font-weight": "600",
        fill: T.inkDim,
      }),
      ctx.text(brTxt, {
        x: U.r2(scX + scW - 7),
        y: U.r2(brY),
        "text-anchor": "end",
        className: "k-sans",
        "font-size": 8.6,
        "font-weight": "700",
        fill: T.violet,
      }),
      ctx.text("Prior Anchoring (a) →", {
        x: U.r2(scX + scW / 2),
        y: U.r2(scY + scH + 30),
        "text-anchor": "middle",
        className: "k-mono",
        "font-size": 8.8,
        fill: T.inkMuted,
      }),
      ctx.text("Evidence Uptake (u) →", {
        x: U.r2(scX - 34),
        y: U.r2(scY + scH / 2),
        "text-anchor": "middle",
        transform: "rotate(-90 " + U.r2(scX - 34) + " " + U.r2(scY + scH / 2) + ")",
        className: "k-mono",
        "font-size": 8.8,
        fill: T.inkMuted,
      }),
      ctx.el("rect", {
        x: U.r2(scX),
        y: U.r2(scY),
        width: U.r2(scW),
        height: U.r2(scH),
        fill: "none",
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
      })
    );

    const metaSpeakers = Array.isArray(bundle && bundle.speakers) ? bundle.speakers : [];
    const speakerById = new Map();
    metaSpeakers.forEach((sp) => speakerById.set(Number(sp.id), sp));

    const sortedProfiles = profiles
      .map((p, idx) => ({
        p,
        idx,
        sid: p.speaker_id != null ? Number(p.speaker_id) : idx,
        aVal: U.safeNum(p.anchoring_a, 0),
        uVal: U.safeNum(p.uptake_u, 0),
      }))
      .sort((x1, x2) => x1.aVal - x2.aVal || x1.uVal - x2.uVal || x1.sid - x2.sid);

    const placedDots = [];
    const dotLabelItems = [];
    const dotObstacles = [];

    sortedProfiles.forEach((entry, rankIdx) => {
      const { p, sid, aVal, uVal } = entry;
      const baseX = U.clamp(mapA(aVal), scX + 8, scX + scW - 8);
      const baseY = U.clamp(mapU(uVal), scY + 10, scY + scH - 10);

      let px = baseX;
      let py = baseY;
      const hasOverlap = placedDots.some((d) => Math.hypot(baseX - d.x, baseY - d.y) < 4.0);
      if (hasOverlap) {
        const jRadii = [5.5, 8.5, 12.0, 16.0, 20.5];
        let found = false;
        for (let rIdx = 0; rIdx < jRadii.length && !found; rIdx++) {
          const jr = jRadii[rIdx];
          for (let step = 0; step < 12; step++) {
            const ang = rankIdx * 2.39996 + (step / 12) * Math.PI * 2;
            const cx = U.clamp(baseX + Math.cos(ang) * jr, scX + 8, scX + scW - 8);
            const cy = U.clamp(baseY + Math.sin(ang) * jr, scY + 10, scY + scH - 10);
            if (!placedDots.some((d) => Math.hypot(cx - d.x, cy - d.y) < 6.0)) {
              px = cx;
              py = cy;
              found = true;
              break;
            }
          }
        }
      }
      placedDots.push({ x: px, y: py });

      const r2Val = U.clamp(U.safeNum(p.belief_fit_r2, 0.4), 0, 1);
      const arch = resolveArchetype(p);
      const col = archetypeColor(arch);
      const focused = focusSet.has(sid);
      const dimmed = focusSet.size > 0 && !focused;
      const rad = (focused ? 2 : 0) + 4.4 + r2Val * 5.0;
      const alpha = dimmed ? 0.2 : 0.92;
      const clickAttrs =
        typeof st.onFocusSpeaker === "function"
          ? {
              className: "k-hit",
              onClick: (e) => st.onFocusSpeaker(sid, !!(e && e.shiftKey)),
            }
          : {};

      svg.add(
        ctx.el("g", clickAttrs, [
          focused
            ? ctx.el("circle", {
                cx: U.r2(px),
                cy: U.r2(py),
                r: U.r2(rad + 4.5),
                fill: col,
                "fill-opacity": 0.22,
              })
            : null,
          ctx.el("circle", {
            cx: U.r2(px),
            cy: U.r2(py),
            r: U.r2(rad),
            fill: col,
            "fill-opacity": U.r2(alpha * 0.86),
            stroke: focused ? T.inkStrong : T.panel,
            "stroke-opacity": alpha,
            "stroke-width": focused ? 2 : 1.25,
          }),
        ])
      );

      dotObstacles.push({
        x: px - rad - 1.5,
        y: py - rad - 1.5,
        w: (rad + 1.5) * 2,
        h: (rad + 1.5) * 2,
        pad: 1,
        weight: 1800,
      });

      const metaSp = speakerById.get(sid);
      dotLabelItems.push({
        x: px,
        y: py,
        dotR: rad,
        text: U.speakerName(metaSp || p, 12),
        color: col,
        focused,
        dimmed,
        priority: (focused ? 200 : 0) + r2Val * 50 + aVal * 10 + uVal * 10,
        fontSize: 8.6,
        padX: 5,
        padY: 2.8,
      });
    });

    const labelSet =
      dotLabelItems.length <= 14
        ? dotLabelItems
        : dotLabelItems
            .slice()
            .sort((a, b) => b.priority - a.priority)
            .slice(0, 14);

    const tlW = U.approxTextWidth(tlTxt, 8.6, false) + 8;
    const trW = U.approxTextWidth(trTxt, 8.6, false) + 8;
    const blW = U.approxTextWidth(blTxt, 8.4, false) + 8;
    const brW = U.approxTextWidth(brTxt, 8.6, false) + 8;
    const quadObstacles = [
      { x: scX + 4, y: scY + 3, w: tlW, h: 15, pad: 2, weight: 8000, blockLeader: true },
      { x: scX + scW - trW - 4, y: scY + 3, w: trW, h: 15, pad: 2, weight: 8000, blockLeader: true },
      { x: scX + 4, y: blY - 10, w: blW, h: 14, pad: 2, weight: 8000, blockLeader: true },
      { x: scX + scW - brW - 4, y: brY - 10, w: brW, h: 14, pad: 2, weight: 8000, blockLeader: true },
      ...dotObstacles,
    ];

    const placedScatter = solveScatterLabels(
      labelSet,
      { x: scX + 3, y: scY + 17, w: scW - 6, h: scH - 20 },
      quadObstacles,
      qAX,
      qUY
    );

    placedScatter.forEach((pl) => {
      const it = pl.it;
      if (pl.dist > it.dotR + 2) {
        const dx = pl.ax - it.x;
        const dy = pl.ay - it.y;
        const len = Math.max(1, Math.hypot(dx, dy));
        const sx = it.x + (dx / len) * (it.dotR + 1);
        const sy = it.y + (dy / len) * (it.dotR + 1);
        svg.add(
          ctx.el("line", {
            x1: U.r2(sx),
            y1: U.r2(sy),
            x2: U.r2(pl.ax),
            y2: U.r2(pl.ay),
            stroke: it.color,
            "stroke-opacity": it.dimmed ? 0.14 : 0.45,
            "stroke-width": 0.9,
          })
        );
      }
      svg.add(
        ctx.el("rect", {
          x: U.r2(pl.lx),
          y: U.r2(pl.ly),
          width: U.r2(pl.w),
          height: U.r2(pl.h),
          rx: 3,
          fill: T.panel,
          "fill-opacity": it.dimmed ? 0.3 : 0.93,
          stroke: it.color,
          "stroke-opacity": it.dimmed ? 0.18 : 0.58,
          "stroke-width": 0.85,
        }),
        ctx.text(it.text, {
          x: U.r2(pl.lx + pl.w / 2),
          y: U.r2(pl.ly + pl.h / 2),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": it.fs,
          "font-weight": "600",
          fill: T.ink,
          opacity: it.dimmed ? 0.35 : 0.97,
        })
      );
    });
  }

  function drawStanceTrajectoriesPanel(svg, ctx, box, opts) {
    const { x, y, w, h } = box;
    const { iData, bundle, roundsArr, decMargin, focusSet, time, st, stanceSrc } = opts;

    const obsStances = Array.isArray(iData.obs_stances) ? iData.obs_stances : [];
    const collObs = Array.isArray(iData.collective_obs_stance) ? iData.collective_obs_stance : [];
    const nT = Math.max(obsStances.length, collObs.length);
    const nSpk = obsStances.length > 0 && Array.isArray(obsStances[0]) ? obsStances[0].length : 0;
    const lastColl = collObs.length ? U.safeNum(collObs[collObs.length - 1], 0) : 0;

    svg.add(
      U.drawPanel(ctx, x, y, w, h, {
        title: "D · STANCE TRAJECTORIES S(t) ∈ [−1, +1] & BOUNDARY",
        rightText: "S̄(T)=" + signedFmt(lastColl, 2) + " · " + stanceSrc,
        rightColor: T.inkMuted,
      })
    );

    if (nT < 2 || (nSpk === 0 && collObs.length < 2)) {
      svg.add(
        U.drawEmptyState(ctx, x + 14, y + 42, w - 28, h - 56, "No stance trajectory series available")
      );
      return;
    }

    const metaSpeakers = Array.isArray(bundle && bundle.speakers) ? bundle.speakers : [];
    const speakerById = new Map();
    const speakerByName = new Map();
    metaSpeakers.forEach((sp) => {
      speakerById.set(Number(sp.id), sp);
      if (sp.name) speakerByName.set(String(sp.name), sp);
    });
    const iSpeakers = Array.isArray(iData.speakers) ? iData.speakers : [];

    const seriesList = [];
    for (let s = 0; s < nSpk; s++) {
      const vals = [];
      const finiteVals = [];
      for (let t = 0; t < obsStances.length; t++) {
        const row = obsStances[t];
        const v = Array.isArray(row) && row[s] != null ? Number(row[s]) : NaN;
        vals.push(Number.isFinite(v) ? v : null);
        if (Number.isFinite(v)) finiteVals.push(v);
      }
      if (finiteVals.length < 2) continue;

      const mean = finiteVals.reduce((acc, v) => acc + v, 0) / finiteVals.length;
      const variance =
        finiteVals.reduce((acc, v) => acc + (v - mean) * (v - mean), 0) / finiteVals.length;
      const absEnd = Math.abs(finiteVals[finiteVals.length - 1]);
      const shift = Math.abs(finiteVals[finiteVals.length - 1] - finiteVals[0]);

      const rawName = iSpeakers[s] != null ? String(iSpeakers[s]) : null;
      const spObj =
        (rawName && speakerByName.get(rawName)) ||
        speakerById.get(s) || { id: s, name: rawName || "Agent " + (s + 1) };
      const sid = spObj.id != null ? Number(spObj.id) : s;
      const focused = focusSet.has(sid);

      seriesList.push({
        idx: s,
        sid,
        spObj,
        label: U.speakerName(spObj, 11),
        color: speakerColorForTheme(spObj.color, sid),
        vals,
        endVal: finiteVals[finiteVals.length - 1],
        focused,
        score: Math.sqrt(variance) + 0.55 * absEnd + 0.35 * shift,
      });
    }

    seriesList.sort((a, b) => {
      if (a.focused !== b.focused) return a.focused ? -1 : 1;
      return b.score - a.score;
    });

    const maxShown = Math.min(seriesList.length, Math.max(6, Math.min(8, focusSet.size)));
    const topSeries = seriesList.slice(0, maxShown);
    const bgSeries = seriesList.slice(maxShown);

    const certM =
      decMargin.certified_margin != null
        ? U.safeNum(decMargin.certified_margin, 0)
        : U.safeNum(decMargin.nominal_margin, 0) - U.safeNum(decMargin.q_decision, 0);
    const showTube = certM > 0.005 && collObs.length >= 2;

    const legY = y + 43;
    const legX = x + 46;
    svg.add(
      ctx.el("line", {
        x1: U.r2(legX),
        y1: U.r2(legY),
        x2: U.r2(legX + 16),
        y2: U.r2(legY),
        stroke: T.inkStrong,
        "stroke-width": 2.4,
      }),
      ctx.el("polygon", {
        points: diamondPoints(legX + 8, legY, 3.6),
        fill: T.inkStrong,
        stroke: T.panel,
        "stroke-width": 0.8,
      }),
      ctx.text("Collective Mean S̄(t)", {
        x: U.r2(legX + 22),
        y: U.r2(legY),
        dy: "0.35em",
        className: "k-sans",
        "font-size": 8.9,
        "font-weight": "600",
        fill: T.ink,
      }),
      ctx.el("line", {
        x1: U.r2(legX + 132),
        y1: U.r2(legY),
        x2: U.r2(legX + 148),
        y2: U.r2(legY),
        stroke: T.hairline,
        "stroke-width": 1.2,
        "stroke-dasharray": "4 3",
      }),
      ctx.text("Decision S = 0", {
        x: U.r2(legX + 153),
        y: U.r2(legY),
        dy: "0.35em",
        className: "k-sans",
        "font-size": 8.9,
        fill: T.inkMuted,
      })
    );

    if (showTube) {
      svg.add(
        ctx.el("rect", {
          x: U.r2(legX + 236),
          y: U.r2(legY - 4),
          width: 12,
          height: 8,
          rx: 1.5,
          fill: T.emerald,
          "fill-opacity": 0.24,
          stroke: T.emerald,
          "stroke-opacity": 0.65,
          "stroke-width": 0.8,
        }),
        ctx.text("±ρ_CP=" + U.fmt(certM, 2), {
          x: U.r2(legX + 253),
          y: U.r2(legY),
          dy: "0.35em",
          className: "k-mono",
          "font-size": 8.4,
          fill: T.emerald,
        })
      );
    } else {
      svg.add(
        ctx.text("Top " + topSeries.length + " speakers by spread", {
          x: U.r2(x + w - 16),
          y: U.r2(legY),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-sans",
          "font-size": 8.6,
          fill: T.inkDim,
        })
      );
    }

    const labelGutterW = 88;
    const plotX = x + 46;
    const plotY = y + 58;
    const plotW = Math.max(160, w - 46 - labelGutterW - 10);
    const plotH = Math.max(120, h - 58 - 44);

    const yMinDom = -1.08;
    const yMaxDom = 1.08;
    const mapX = (t) => plotX + (t / Math.max(1, nT - 1)) * plotW;
    const mapY = (v) =>
      plotY + plotH - ((U.clamp(U.safeNum(v, 0), yMinDom, yMaxDom) - yMinDom) / (yMaxDom - yMinDom)) * plotH;

    [-1.0, -0.5, 0.0, 0.5, 1.0].forEach((sv) => {
      const gy = mapY(sv);
      const isZero = sv === 0;
      svg.add(
        ctx.el("line", {
          x1: U.r2(plotX),
          y1: U.r2(gy),
          x2: U.r2(plotX + plotW),
          y2: U.r2(gy),
          stroke: isZero ? T.hairline : T.grid,
          "stroke-opacity": isZero ? 0.72 : 1,
          "stroke-dasharray": isZero ? "5 3" : null,
          "stroke-width": isZero ? 1.25 : 0.85,
        }),
        ctx.text(sv > 0 ? "+" + U.fmt(sv, 1) : sv < 0 ? "−" + U.fmt(Math.abs(sv), 1) : "0.0", {
          x: U.r2(plotX - 7),
          y: U.r2(gy),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.6,
          "font-weight": isZero ? "700" : "400",
          fill: isZero ? T.inkMuted : T.inkDim,
        })
      );
    });

    const ecpIdx = resolveEcpIdx(iData.ecp_round, roundsArr);
    if (ecpIdx >= 0 && ecpIdx < nT) {
      const ex = mapX(ecpIdx);
      svg.add(
        ctx.el("line", {
          x1: U.r2(ex),
          y1: U.r2(plotY),
          x2: U.r2(ex),
          y2: U.r2(plotY + plotH),
          stroke: T.rose,
          "stroke-width": 1.35,
          "stroke-dasharray": "4 3",
          "stroke-opacity": 0.75,
        })
      );
    }

    if (time.nowIdx < nT) {
      const nx = mapX(time.nowIdx);
      svg.add(
        ctx.el("line", {
          x1: U.r2(nx),
          y1: U.r2(plotY),
          x2: U.r2(nx),
          y2: U.r2(plotY + plotH),
          stroke: T.gold,
          "stroke-opacity": 0.55,
          "stroke-dasharray": "2 3",
          "stroke-width": 1.1,
        })
      );
    }

    if (showTube) {
      const upper = [];
      const lower = [];
      for (let t = 0; t < collObs.length; t++) {
        const cv = U.safeNum(collObs[t], 0);
        upper.push([mapX(t), mapY(U.clamp(cv + certM, -1.04, 1.04))]);
        lower.push([mapX(t), mapY(U.clamp(cv - certM, -1.04, 1.04))]);
      }
      const polyPts = upper
        .concat(lower.reverse())
        .map((pt) => U.r2(pt[0]) + "," + U.r2(pt[1]))
        .join(" ");
      svg.add(
        ctx.el("polygon", {
          points: polyPts,
          fill: T.emerald,
          "fill-opacity": 0.14,
          stroke: T.emerald,
          "stroke-opacity": 0.35,
          "stroke-width": 0.75,
        })
      );
    }

    bgSeries.forEach((s) => {
      const pts = [];
      for (let t = 0; t < s.vals.length; t++) {
        if (s.vals[t] != null) pts.push([mapX(t), mapY(s.vals[t])]);
      }
      if (pts.length >= 2) {
        svg.add(
          ctx.el("path", {
            d: U.polylinePath(pts),
            fill: "none",
            stroke: T.hairline,
            "stroke-opacity": 0.16,
            "stroke-width": 0.9,
          })
        );
      }
    });

    const dotStride = Math.max(1, Math.ceil(nT / 14));
    const endAnchors = [];

    topSeries.forEach((s) => {
      const pts = [];
      let lastPt = null;
      for (let t = 0; t < s.vals.length; t++) {
        if (s.vals[t] != null) {
          const pt = [mapX(t), mapY(s.vals[t])];
          pts.push(pt);
          lastPt = pt;
        }
      }
      if (pts.length < 2) return;

      const dimmed = focusSet.size > 0 && !s.focused;
      const strokeOp = dimmed ? 0.22 : s.focused ? 0.98 : 0.85;
      const strokeW = s.focused ? 2.4 : 1.7;
      const clickAttrs =
        typeof st.onFocusSpeaker === "function"
          ? {
              className: "k-hit",
              onClick: (e) => st.onFocusSpeaker(s.sid, !!(e && e.shiftKey)),
            }
          : {};

      const grpChildren = [
        ctx.el("path", {
          d: U.polylinePath(pts),
          fill: "none",
          stroke: s.color,
          "stroke-opacity": strokeOp,
          "stroke-width": strokeW,
          "stroke-linejoin": "round",
          "stroke-linecap": "round",
        }),
      ];

      for (let i = 0; i < pts.length; i += dotStride) {
        grpChildren.push(
          ctx.el("circle", {
            cx: U.r2(pts[i][0]),
            cy: U.r2(pts[i][1]),
            r: s.focused ? 3.0 : 2.3,
            fill: s.color,
            "fill-opacity": strokeOp,
            stroke: T.panel,
            "stroke-width": 0.7,
          })
        );
      }
      if (pts.length > 1 && (pts.length - 1) % dotStride !== 0) {
        grpChildren.push(
          ctx.el("circle", {
            cx: U.r2(lastPt[0]),
            cy: U.r2(lastPt[1]),
            r: s.focused ? 3.2 : 2.6,
            fill: s.color,
            "fill-opacity": strokeOp,
            stroke: T.panel,
            "stroke-width": 0.8,
          })
        );
      }

      svg.add(ctx.el("g", clickAttrs, grpChildren));
      endAnchors.push({
        endX: lastPt[0],
        yRaw: lastPt[1],
        text: s.label,
        color: s.color,
        isMean: false,
        dimmed,
        priority: (s.focused ? 200 : 100) + s.score * 20,
      });
    });

    if (collObs.length >= 2) {
      const cPts = collObs.map((v, t) => [mapX(t), mapY(v)]);
      svg.add(
        ctx.el("path", {
          d: U.polylinePath(cPts),
          fill: "none",
          stroke: T.panel,
          "stroke-opacity": 0.85,
          "stroke-width": 4.8,
          "stroke-linejoin": "round",
          "stroke-linecap": "round",
        }),
        ctx.el("path", {
          d: U.polylinePath(cPts),
          fill: "none",
          stroke: T.inkStrong,
          "stroke-width": 2.6,
          "stroke-linejoin": "round",
          "stroke-linecap": "round",
        })
      );
      const cStride = Math.max(1, Math.ceil(cPts.length / 16));
      for (let i = 0; i < cPts.length; i += cStride) {
        svg.add(
          ctx.el("polygon", {
            points: diamondPoints(cPts[i][0], cPts[i][1], 4.2),
            fill: T.inkStrong,
            stroke: T.panel,
            "stroke-width": 1.0,
          })
        );
      }
      const cLast = cPts[cPts.length - 1];
      if ((cPts.length - 1) % cStride !== 0) {
        svg.add(
          ctx.el("polygon", {
            points: diamondPoints(cLast[0], cLast[1], 4.4),
            fill: T.inkStrong,
            stroke: T.panel,
            "stroke-width": 1.0,
          })
        );
      }
      endAnchors.push({
        endX: cLast[0],
        yRaw: cLast[1],
        text: "Mean S̄",
        color: T.inkStrong,
        isMean: true,
        dimmed: false,
        priority: 400,
      });
    }

    svg.add(
      ctx.el("rect", {
        x: U.r2(plotX),
        y: U.r2(plotY),
        width: U.r2(plotW),
        height: U.r2(plotH),
        fill: "none",
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
      }),
      ctx.text("Stance S(t)", {
        x: U.r2(plotX - 33),
        y: U.r2(plotY + plotH / 2),
        "text-anchor": "middle",
        transform: "rotate(-90 " + U.r2(plotX - 33) + " " + U.r2(plotY + plotH / 2) + ")",
        className: "k-mono",
        "font-size": 8.6,
        fill: T.inkMuted,
      }),
      ctx.text("Deliberation Round", {
        x: U.r2(plotX + plotW / 2),
        y: U.r2(plotY + plotH + 31),
        "text-anchor": "middle",
        className: "k-mono",
        "font-size": 8.6,
        fill: T.inkMuted,
      })
    );

    const xTicks =
      nT <= 12
        ? Array.from({ length: nT }, (_, i) => i)
        : U.sampleIndices(nT, 8, [
            ecpIdx >= 0 ? ecpIdx : 0,
            Math.min(nT - 1, time.nowIdx),
          ]);
    xTicks.forEach((ri) => {
      svg.add(
        ctx.text(formatRoundTag(roundsArr[ri], ri), {
          x: U.r2(mapX(ri)),
          y: U.r2(plotY + plotH + 14),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.6,
          fill: ri === ecpIdx ? T.rose : ri === time.nowIdx ? T.gold : T.inkDim,
        })
      );
    });

    if (endAnchors.length) {
      endAnchors.sort((a, b) => a.yRaw - b.yRaw);
      const minSep = 17.5;
      const yTopLim = plotY + 8;
      const yBotLim = plotY + plotH - 8;
      let prevY = yTopLim - minSep;
      for (let i = 0; i < endAnchors.length; i++) {
        endAnchors[i].ySlot = Math.max(endAnchors[i].yRaw, prevY + minSep);
        prevY = endAnchors[i].ySlot;
      }
      if (endAnchors[endAnchors.length - 1].ySlot > yBotLim) {
        endAnchors[endAnchors.length - 1].ySlot = yBotLim;
        for (let i = endAnchors.length - 2; i >= 0; i--) {
          endAnchors[i].ySlot = Math.min(endAnchors[i].ySlot, endAnchors[i + 1].ySlot - minSep);
        }
      }
      for (let i = 0; i < endAnchors.length; i++) {
        endAnchors[i].ySlot = U.clamp(endAnchors[i].ySlot, yTopLim, yBotLim);
      }

      const labelItems = endAnchors.map((ea) => ({
        x: plotX + plotW + 2,
        y: ea.ySlot,
        endX: ea.endX,
        yRaw: ea.yRaw,
        text: ea.text,
        color: ea.color,
        isMean: ea.isMean,
        dimmed: ea.dimmed,
        priority: ea.priority,
        fontSize: 8.6,
        padX: 7,
        padY: 4.5,
        radius: 4,
        required: true,
      }));

      const placedEnd = U.placeLabels(
        labelItems,
        { x: plotX + plotW + 4, y: plotY - 2, w: labelGutterW, h: plotH + 4 },
        { pad: 2 }
      );

      placedEnd.forEach((pl) => {
        const it = pl.item;
        const midY = pl.ly + pl.h / 2;
        svg.add(
          ctx.el("path", {
            d:
              "M " +
              U.r2(it.endX + 4) +
              " " +
              U.r2(it.yRaw) +
              " L " +
              U.r2(pl.lx - 3) +
              " " +
              U.r2(midY),
            fill: "none",
            stroke: it.color,
            "stroke-opacity": it.dimmed ? 0.16 : it.isMean ? 0.72 : 0.45,
            "stroke-width": it.isMean ? 1.15 : 0.85,
          }),
          ctx.el("rect", {
            x: U.r2(pl.lx),
            y: U.r2(pl.ly),
            width: U.r2(pl.w),
            height: U.r2(pl.h),
            rx: 3,
            fill: T.panel,
            "fill-opacity": it.dimmed ? 0.35 : 0.94,
            stroke: it.color,
            "stroke-opacity": it.dimmed ? 0.18 : it.isMean ? 0.85 : 0.55,
            "stroke-width": it.isMean ? 1.15 : 0.85,
          }),
          ctx.text(it.text, {
            x: U.r2(pl.lx + pl.w / 2),
            y: U.r2(midY),
            dy: "0.35em",
            "text-anchor": "middle",
            className: "k-sans",
            "font-size": 8.6,
            "font-weight": it.isMean ? "700" : "600",
            fill: it.isMean ? T.inkStrong : T.ink,
            opacity: it.dimmed ? 0.35 : 0.96,
          })
        );
      });
    }
  }

  function drawTransitionSummaryPanel(svg, ctx, box, opts) {
    const { x, y, w, h } = box;
    const { title, totals, echoShare } = opts;

    const evCount = Math.max(0, U.safeNum(totals.evidence_shift, 0));
    const echoCount = Math.max(0, U.safeNum(totals.echo_assimilation, 0));
    const isoCount = Math.max(0, U.safeNum(totals.isolation, 0));
    const totMoves = Math.max(U.safeNum(totals.moves, 0), evCount + echoCount + isoCount);

    svg.add(
      U.drawPanel(ctx, x, y, w, h, {
        title,
        rightText: totMoves + " total moves · Echo Share " + echoShare,
        rightColor: U.safeNum(totals.echo_share, 0) > 0.45 ? T.rose : T.emerald,
      })
    );

    const segs = [
      { label: "Evidence Shifts", count: evCount, color: T.emerald },
      { label: "Echo Assimilations", count: echoCount, color: T.rose },
      { label: "Isolations", count: isoCount, color: T.amber },
    ];
    const barX = x + 16;
    const barY = y + 48;
    const barW = w - 32;
    const barH = 26;
    const denom = Math.max(1, evCount + echoCount + isoCount);

    svg.add(
      ctx.el("rect", {
        x: U.r2(barX),
        y: U.r2(barY),
        width: U.r2(barW),
        height: barH,
        rx: 5,
        fill: T.panelInset,
        stroke: T.border,
        "stroke-width": 0.9,
      })
    );

    let sxCur = barX;
    const barFillOp = T.name === "paper" ? 0.9 : 0.8;
    segs.forEach((sg) => {
      const wSeg = (sg.count / denom) * barW;
      if (wSeg <= 0.5) return;
      const pct = Math.round((sg.count / denom) * 100);
      svg.add(
        ctx.el("rect", {
          x: U.r2(sxCur),
          y: U.r2(barY),
          width: U.r2(wSeg),
          height: barH,
          rx: 3,
          fill: sg.color,
          "fill-opacity": barFillOp,
          stroke: T.bg,
          "stroke-width": 1,
        }),
        wSeg >= 36
          ? ctx.text(pct + "%", {
              x: U.r2(sxCur + wSeg / 2),
              y: U.r2(barY + barH / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 10,
              "font-weight": "700",
              fill: T.onAccent,
            })
          : null
      );
      sxCur += wSeg;
    });

    const statCardY = barY + barH + 14;
    const statCardH = Math.max(54, h - (statCardY - y) - 14);
    const statW = (barW - 16) / 3;
    segs.forEach((sg, idx) => {
      const cx = barX + idx * (statW + 8);
      const pct = Math.round((sg.count / denom) * 100);
      svg.add(
        ctx.el("rect", {
          x: U.r2(cx),
          y: U.r2(statCardY),
          width: U.r2(statW),
          height: U.r2(statCardH),
          rx: 6,
          fill: T.panelInset,
          stroke: sg.color,
          "stroke-opacity": 0.34,
          "stroke-width": 0.9,
        }),
        ctx.el("circle", { cx: U.r2(cx + 12), cy: U.r2(statCardY + 17), r: 3.5, fill: sg.color }),
        ctx.text(sg.label, {
          x: U.r2(cx + 21),
          y: U.r2(statCardY + 17),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 9.8,
          fill: T.inkMuted,
        }),
        ctx.text(String(sg.count), {
          x: U.r2(cx + 12),
          y: U.r2(statCardY + statCardH - 18),
          className: "k-mono",
          "font-size": 15,
          "font-weight": "700",
          fill: sg.color,
        }),
        ctx.text(pct + "% of moves", {
          x: U.r2(cx + statW - 10),
          y: U.r2(statCardY + statCardH - 18),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 9,
          fill: T.inkDim,
        })
      );
    });
  }

  function drawRobustnessMarginPanel(svg, ctx, box, opts) {
    const { x, y, w, h } = box;
    const { title, decMargin } = opts;

    const nomM = U.safeNum(decMargin.nominal_margin, 0);
    const qDec = U.safeNum(decMargin.q_decision, 0);
    const certM =
      decMargin.certified_margin != null ? U.safeNum(decMargin.certified_margin, 0) : nomM - qDec;
    const isRobust = certM > 0;

    svg.add(
      U.drawPanel(ctx, x, y, w, h, {
        title,
        rightText: isRobust ? "CERTIFIED ROBUST" : "FRAGILE MARGIN",
        rightColor: isRobust ? T.emerald : T.rose,
      })
    );

    const mX = x + 16;
    const mW = w - 32;
    const trackY = y + 54;
    const trackH = 18;
    const scaleMax = Math.max(0.5, Math.abs(nomM), Math.abs(certM), qDec, 1.0) * 1.15;
    const minDomain = certM < 0 ? Math.min(-0.2, certM * 1.2) : 0;
    const spanDomain = Math.max(0.2, scaleMax - minDomain);
    const mapM = (v) => mX + ((U.clamp(v, minDomain, scaleMax) - minDomain) / spanDomain) * mW;
    const xZeroM = mapM(0);
    const xNom = mapM(nomM);
    const xCert = mapM(certM);

    const nomLabel = "Nominal " + U.fmt(nomM, 3);
    const nomLabelW = U.approxTextWidth(nomLabel, 8.4, true);
    const nomRightSide = xNom - xZeroM < 88;
    const nomLabelX = nomRightSide
      ? Math.min(mX + mW - nomLabelW - 2, Math.max(xZeroM + 14, xNom + 4))
      : Math.min(mX + mW - 4, xNom);

    svg.add(
      ctx.el("rect", {
        x: U.r2(mX),
        y: U.r2(trackY),
        width: U.r2(mW),
        height: trackH,
        rx: 4,
        fill: T.panelInset,
        stroke: T.border,
        "stroke-width": 0.9,
      }),
      ctx.el("rect", {
        x: U.r2(Math.min(xZeroM, xNom)),
        y: U.r2(trackY + 2),
        width: U.r2(Math.max(2, Math.abs(xNom - xZeroM))),
        height: trackH - 4,
        rx: 3,
        fill: T.cyan,
        "fill-opacity": 0.28,
        stroke: T.cyan,
        "stroke-opacity": 0.65,
        "stroke-width": 1,
      }),
      ctx.el("rect", {
        x: U.r2(Math.min(xZeroM, xCert)),
        y: U.r2(trackY + 4),
        width: U.r2(Math.max(2, Math.abs(xCert - xZeroM))),
        height: trackH - 8,
        rx: 2,
        fill: isRobust ? T.emerald : T.rose,
        "fill-opacity": 0.9,
      }),
      ctx.el("line", {
        x1: U.r2(xZeroM),
        y1: U.r2(trackY - 6),
        x2: U.r2(xZeroM),
        y2: U.r2(trackY + trackH + 6),
        stroke: T.inkStrong,
        "stroke-opacity": 0.65,
        "stroke-width": 1.2,
      }),
      ctx.text("0", {
        x: U.r2(xZeroM),
        y: U.r2(trackY - 9),
        "text-anchor": xZeroM <= mX + 4 ? "start" : "middle",
        className: "k-mono",
        "font-size": 8.4,
        fill: T.inkMuted,
      }),
      ctx.text(nomLabel, {
        x: U.r2(nomLabelX),
        y: U.r2(trackY - 9),
        "text-anchor": nomRightSide ? "start" : "end",
        className: "k-mono",
        "font-size": 8.4,
        fill: T.cyan,
      })
    );

    const dmCards = [
      { lbl: "Nominal Margin", val: U.fmt(nomM, 3), col: T.cyan },
      { lbl: "CP Penalty q_dec", val: "−" + U.fmt(qDec, 3), col: T.amber },
      {
        lbl: "Certified Margin",
        val: (certM >= 0 ? "+" : "−") + U.fmt(Math.abs(certM), 3),
        col: isRobust ? T.emerald : T.rose,
      },
    ];
    const dmW = (mW - 16) / 3;
    const dmY = y + 48 + 26 + 14;
    const dmH = Math.max(54, h - (dmY - y) - 14);
    dmCards.forEach((dc, idx) => {
      const dx = mX + idx * (dmW + 8);
      svg.add(
        ctx.el("rect", {
          x: U.r2(dx),
          y: U.r2(dmY),
          width: U.r2(dmW),
          height: U.r2(dmH),
          rx: 6,
          fill: T.panelInset,
          stroke: dc.col,
          "stroke-opacity": 0.34,
          "stroke-width": 0.9,
        }),
        ctx.text(dc.lbl, {
          x: U.r2(dx + 10),
          y: U.r2(dmY + 17),
          className: "k-sans",
          "font-size": 9.3,
          fill: T.inkMuted,
        }),
        ctx.text(dc.val, {
          x: U.r2(dx + 10),
          y: U.r2(dmY + dmH - 18),
          className: "k-mono",
          "font-size": 14,
          "font-weight": "700",
          fill: dc.col,
        })
      );
    });
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const width = U.safeNum(cfg.width, 1200);
    const height = U.safeNum(cfg.height, 760);
    const isDossier = cfg.density === "dossier" || height >= 950;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height);

    const meta = (bundle && bundle.meta) || {};
    const iData = (bundle && bundle.lenses && bundle.lenses.integrity) || {};
    const focusSet = U.normalizeFocus(st.focus);
    const time = U.resolveTime(bundle, st);

    const roundsArr = Array.isArray(iData.rounds) ? iData.rounds : [];
    const novelty = Array.isArray(iData.round_novelty_rates) ? iData.round_novelty_rates : [];
    const normDis = Array.isArray(iData.normalized_disagreement) ? iData.normalized_disagreement : [];
    const totals = iData.totals || {};
    const decMargin = iData.decision_margin || {};
    const profiles = Array.isArray(iData.agent_profiles) ? iData.agent_profiles : [];

    const fcRisk = U.clamp(U.safeNum(iData.false_consensus_risk, 0), 0, 1);
    const verdict = iData.integrity_verdict || (fcRisk >= 0.65 ? "False Consensus Risk" : "Evidence-Driven");
    const vCol = verdictColor(verdict, fcRisk);
    const echoShare =
      totals.echo_share != null ? Math.round(U.safeNum(totals.echo_share, 0) * 100) + "%" : "—";
    const stanceSrc = iData.stance_source || "embedding";

    svg.add(
      U.drawHeader(
        ctx,
        width,
        "Deliberative Integrity & Belief Engine",
        (meta.title ? meta.title + " · " : "") +
          "DISSENT evidence novelty vs false-consensus risk, (u, a) belief dynamics & Hao transition decomposition · stance: " +
          stanceSrc,
        [
          { label: "VERDICT", value: U.trunc(verdict, 16), color: vCol },
          {
            label: "FC RISK",
            value: U.fmt(fcRisk, 2),
            color: fcRisk >= 0.65 ? T.rose : fcRisk >= 0.4 ? T.amber : T.emerald,
          },
          { label: "ECHO", value: echoShare, color: T.rose },
          iData.ecp_round != null
            ? { label: "ECP", value: String(iData.ecp_round), color: T.amber }
            : { label: "AGENTS", value: String(profiles.length), color: T.cyan },
        ]
      )
    );

    if (!novelty.length && !normDis.length && !profiles.length) {
      svg.add(
        U.drawEmptyState(ctx, 24, 78, width - 48, height - 102, "No deliberative integrity data available")
      );
      return svg;
    }

    const padX = 24;
    const topY = 74;
    const bottomPad = 20;
    const gap = 14;
    const totalW = width - padX * 2;
    const bodyH = height - topY - bottomPad;

    if (!isDossier) {
      const topH = Math.round(bodyH * 0.685);
      const botH = bodyH - topH - gap;
      const leftW = Math.round((totalW - gap) * 0.55);
      const rightW = totalW - gap - leftW;
      const leftX = padX;
      const rightX = leftX + leftW + gap;
      const botY = topY + topH + gap;

      drawNoveltyPanel(svg, ctx, { x: leftX, y: topY, w: leftW, h: topH }, {
        iData,
        roundsArr,
        novelty,
        normDis,
        fcRisk,
        verdict,
        vCol,
        time,
        isDossier: false,
      });

      drawBeliefScatterPanel(svg, ctx, { x: rightX, y: topY, w: rightW, h: topH }, {
        title: "B · BELIEF ENGINE UPTAKE–ANCHORING MAP",
        profiles,
        bundle,
        focusSet,
        st,
        isDossier: false,
      });

      drawTransitionSummaryPanel(svg, ctx, { x: leftX, y: botY, w: leftW, h: botH }, {
        title: "C · HAO ET AL. TRANSITION DECOMPOSITION",
        totals,
        echoShare,
      });

      drawRobustnessMarginPanel(svg, ctx, { x: rightX, y: botY, w: rightW, h: botH }, {
        title: "D · THEOREM 2 DECISION ROBUSTNESS MARGIN",
        decMargin,
      });

      return svg;
    }

    const usableH = bodyH - gap * 2;
    const row1H = Math.round(usableH * 0.378);
    const row2H = Math.round(usableH * 0.415);
    const row3H = usableH - row1H - row2H;

    const row1Y = topY;
    const row2Y = row1Y + row1H + gap;
    const row3Y = row2Y + row2H + gap;

    const halfLW = Math.floor((totalW - gap) / 2);
    const halfRW = totalW - gap - halfLW;
    const halfRX = padX + halfLW + gap;

    const row3LW = Math.round((totalW - gap) * 0.52);
    const row3RW = totalW - gap - row3LW;
    const row3RX = padX + row3LW + gap;

    drawNoveltyPanel(svg, ctx, { x: padX, y: row1Y, w: halfLW, h: row1H }, {
      iData,
      roundsArr,
      novelty,
      normDis,
      fcRisk,
      verdict,
      vCol,
      time,
      isDossier: true,
    });

    drawTaxonomyPanel(svg, ctx, { x: halfRX, y: row1Y, w: halfRW, h: row1H }, {
      iData,
      totals,
      echoShare,
      roundsArr,
      time,
    });

    drawBeliefScatterPanel(svg, ctx, { x: padX, y: row2Y, w: halfLW, h: row2H }, {
      title: "C · BELIEF ENGINE UPTAKE–ANCHORING (2605.15343)",
      profiles,
      bundle,
      focusSet,
      st,
      isDossier: true,
    });

    drawStanceTrajectoriesPanel(svg, ctx, { x: halfRX, y: row2Y, w: halfRW, h: row2H }, {
      iData,
      bundle,
      roundsArr,
      decMargin,
      focusSet,
      time,
      st,
      stanceSrc,
    });

    drawTransitionSummaryPanel(svg, ctx, { x: padX, y: row3Y, w: row3LW, h: row3H }, {
      title: "E · HAO ET AL. AGGREGATE TRANSITIONS",
      totals,
      echoShare,
    });

    drawRobustnessMarginPanel(svg, ctx, { x: row3RX, y: row3Y, w: row3RW, h: row3H }, {
      title: "F · THEOREM 2 CONFORMAL DECISION ROBUSTNESS MARGIN",
      decMargin,
    });

    return svg;
  }

  return { render };
});
