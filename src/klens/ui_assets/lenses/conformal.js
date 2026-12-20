(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.conformal = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
  const T = Svg.THEME;
  const U = Svg.util;

  function formatPow10Sup(val) {
    if (!Number.isFinite(val) || val <= 0) return "0";
    const exp = Math.round(Math.log10(val));
    if (Math.abs(Math.pow(10, exp) - val) / val < 0.05) {
      const supMap = {
        "-": "⁻",
        0: "⁰",
        1: "¹",
        2: "²",
        3: "³",
        4: "⁴",
        5: "⁵",
        6: "⁶",
        7: "⁷",
        8: "⁸",
        9: "⁹",
      };
      const sup = String(exp)
        .split("")
        .map((ch) => supMap[ch] || ch)
        .join("");
      return "10" + sup;
    }
    return U.fmtCompact(val);
  }

  function counterfactualDeadline(prefactor, rho, eps, burnIn, cap) {
    if (!(rho > 0 && rho < 1 - 1e-6)) return null;
    if (!Number.isFinite(prefactor) || prefactor <= 0 || eps <= 0) return null;
    const b = Math.max(1, Math.floor(U.safeNum(burnIn, 1)));
    if (prefactor <= eps) return b;
    const raw = Math.log(eps / prefactor) / Math.log(rho);
    if (!Number.isFinite(raw)) return null;
    return Math.min(cap || 999, Math.max(b, Math.ceil(raw)));
  }

  function cleanCalLabel(raw, idx) {
    const s = String(raw == null ? "Cal " + (idx + 1) : raw)
      .replace(/^Sub-traj\s+/i, "")
      .replace(/\.\./g, "→")
      .trim();
    return U.trunc(s || "Cal " + (idx + 1), 16);
  }

  function drawPanelA(ctx, svg, box, data, time) {
    const { x, y, w, h } = box;
    const {
      envRounds,
      normDis,
      uncalEnv,
      cpEnv,
      medianEnv,
      kappaEnv,
      deltaVal,
      nCal,
      covUncal,
      covCp,
      covKappa,
      qMedian,
    } = data;

    svg.add(
      U.drawPanel(ctx, x, y, w, h, {
        title: "A · LOG-SCALE DISAGREEMENT DECAY ENVELOPE",
        rightText: "δ=" + U.fmt(deltaVal, 2) + " · n_cal=" + nCal,
        rightColor: T.cyan,
      })
    );

    const nEnv = Math.max(
      envRounds.length,
      normDis.length,
      uncalEnv.length,
      cpEnv.length,
      medianEnv.length
    );
    if (nEnv < 2) {
      svg.add(
        U.drawEmptyState(ctx, x + 14, y + 42, w - 28, h - 56, "Insufficient envelope rounds")
      );
      return;
    }

    const pX = x + 56;
    const pY = y + 66;
    const pW = w - 74;
    const pH = h - 106;

    const pillsRow = [
      { txt: "CP Cov " + covCp, col: T.cyan },
      { txt: "Uncal Cov " + covUncal, col: T.inkMuted },
      { txt: "κ(W) Cov " + covKappa, col: T.amber },
      { txt: "q_med " + U.fmt(qMedian, 2), col: T.violet },
    ];
    let pxPill = x + 14;
    pillsRow.forEach((pr) => {
      const res = U.drawPill(ctx, pxPill, y + 37, pr.txt, {
        color: pr.col,
        fontSize: 8.9,
        height: 19,
        padX: 6.5,
        mono: true,
      });
      svg.add(res.node);
      pxPill += res.width + 6;
    });

    const posVals = [];
    [normDis, uncalEnv, cpEnv, medianEnv, kappaEnv].forEach((arr) => {
      arr.forEach((v) => {
        const n = Number(v);
        if (Number.isFinite(n) && n > 1e-6) posVals.push(n);
      });
    });
    const yLoRaw = posVals.length ? Math.min(...posVals) : 1e-2;
    const yHiRaw = posVals.length ? Math.max(...posVals) : 2;
    const logMin = Math.floor(Math.log10(Math.max(1e-5, yLoRaw * 0.7)));
    const logMax = Math.ceil(Math.log10(Math.max(1.2, yHiRaw * 1.4)));
    const logSpan = Math.max(1, logMax - logMin);

    const mapEX = (i) => pX + (i / Math.max(1, nEnv - 1)) * pW;
    const mapEY = (val) => {
      const clamped = Math.max(Math.pow(10, logMin), U.safeNum(val, Math.pow(10, logMin)));
      const lv = Math.log10(clamped);
      return pY + pH - ((lv - logMin) / logSpan) * pH;
    };

    const yTicks = U.logTicks(Math.pow(10, logMin), Math.pow(10, logMax));
    yTicks.forEach((tv) => {
      const gy = mapEY(tv);
      if (gy < pY - 2 || gy > pY + pH + 2) return;
      svg.add(
        ctx.el("line", {
          x1: U.r2(pX),
          y1: U.r2(gy),
          x2: U.r2(pX + pW),
          y2: U.r2(gy),
          stroke: Math.abs(tv - 1) < 1e-6 ? T.hairline : T.grid,
          "stroke-opacity": Math.abs(tv - 1) < 1e-6 ? 0.35 : 0.75,
          "stroke-width": 0.85,
        }),
        ctx.text(U.formatPowerOfTen(tv), {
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

    const clipEnv = "klens-cp-env-clip";
    svg.add(
      ctx.el("defs", {}, [
        ctx.el("clipPath", { id: clipEnv }, [
          ctx.el("rect", { x: U.r2(pX), y: U.r2(pY), width: U.r2(pW), height: U.r2(pH) }),
        ]),
      ])
    );
    const envG = ctx.el("g", { "clip-path": "url(#" + clipEnv + ")" });

    const buildSeriesPts = (arr) => {
      const pts = [];
      for (let i = 0; i < arr.length; i++) {
        const v = Number(arr[i]);
        if (!Number.isFinite(v) || v <= 0) continue;
        pts.push([mapEX(i), mapEY(v)]);
      }
      return pts;
    };

    const kappaPts = buildSeriesPts(kappaEnv);
    const cpPts = buildSeriesPts(cpEnv);
    const medPts = buildSeriesPts(medianEnv);
    const uncalPts = buildSeriesPts(uncalEnv);
    const obsPts = buildSeriesPts(normDis);

    if (cpPts.length >= 2 && uncalPts.length === cpPts.length) {
      const band = cpPts
        .map((p) => U.r2(p[0]) + "," + U.r2(p[1]))
        .concat(uncalPts.slice().reverse().map((p) => U.r2(p[0]) + "," + U.r2(p[1])))
        .join(" ");
      envG.add(ctx.el("polygon", { points: band, fill: T.cyan, "fill-opacity": 0.1 }));
    }

    if (kappaPts.length >= 2) {
      envG.add(
        ctx.el("path", {
          d: U.polylinePath(kappaPts),
          fill: "none",
          stroke: T.amber,
          "stroke-opacity": 0.78,
          "stroke-width": 1.45,
          "stroke-dasharray": "3 3",
        })
      );
    }

    if (uncalPts.length >= 2) {
      envG.add(
        ctx.el("path", {
          d: U.polylinePath(uncalPts),
          fill: "none",
          stroke: T.inkMuted,
          "stroke-opacity": 0.85,
          "stroke-width": 1.6,
          "stroke-dasharray": "5 3",
        })
      );
    }

    if (medPts.length >= 2) {
      envG.add(
        ctx.el("path", {
          d: U.polylinePath(medPts),
          fill: "none",
          stroke: T.cyan,
          "stroke-opacity": 0.88,
          "stroke-width": 1.55,
          "stroke-dasharray": "6 2.5 1.5 2.5",
        })
      );
    }

    if (cpPts.length >= 2) {
      envG.add(
        ctx.el("path", {
          d: U.polylinePath(cpPts),
          fill: "none",
          stroke: T.cyan,
          "stroke-opacity": 0.2,
          "stroke-width": 6,
        }),
        ctx.el("path", {
          d: U.polylinePath(cpPts),
          fill: "none",
          stroke: T.cyan,
          "stroke-width": 2.4,
        })
      );
    }

    if (obsPts.length >= 2) {
      envG.add(
        ctx.el("path", {
          d: U.polylinePath(obsPts),
          fill: "none",
          stroke: T.emerald,
          "stroke-width": 2.1,
        })
      );
      const dotStride = Math.max(1, Math.ceil(obsPts.length / 22));
      for (let i = 0; i < obsPts.length; i += dotStride) {
        envG.add(
          ctx.el("circle", {
            cx: U.r2(obsPts[i][0]),
            cy: U.r2(obsPts[i][1]),
            r: 2.9,
            fill: T.emerald,
            stroke: T.bg,
            "stroke-width": 0.9,
          })
        );
      }
    }

    if (time.nowIdx < nEnv) {
      const curX = mapEX(time.nowIdx);
      envG.add(
        ctx.el("line", {
          x1: U.r2(curX),
          y1: U.r2(pY),
          x2: U.r2(curX),
          y2: U.r2(pY + pH),
          stroke: T.gold,
          "stroke-opacity": 0.55,
          "stroke-dasharray": "3 3",
          "stroke-width": 1.1,
        })
      );
    }

    svg.add(envG);

    const xTicksIdx = U.sampleIndices(nEnv, 7, [time.nowIdx < nEnv ? time.nowIdx : nEnv - 1]);
    xTicksIdx.forEach((ri) => {
      const tx = mapEX(ri);
      const lbl = envRounds[ri] != null ? String(envRounds[ri]) : "R" + (ri + 1);
      svg.add(
        ctx.text(lbl, {
          x: U.r2(tx),
          y: U.r2(pY + pH + 15),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.8,
          fill: ri === time.nowIdx ? T.gold : T.inkDim,
        })
      );
    });

    const legItems = [
      { label: "Observed ||Δ(k)||", col: T.emerald, dash: null },
      { label: "Split CP q·ρ̂ᵏ", col: T.cyan, dash: null },
      { label: "Median (q₅₀)", col: T.cyan, dash: "5 2 1.5 2" },
      { label: "Uncal ρ̂ᵏ", col: T.inkMuted, dash: "4 2" },
      { label: "κ(W)·ρ̂ᵏ", col: T.amber, dash: "2 2" },
    ];
    const legFs = 8.4;
    let lx = x + 16;
    const ly = y + h - 12;
    legItems.forEach((li) => {
      svg.add(
        ctx.el("line", {
          x1: U.r2(lx),
          y1: U.r2(ly),
          x2: U.r2(lx + 15),
          y2: U.r2(ly),
          stroke: li.col,
          "stroke-width": 1.9,
          "stroke-dasharray": li.dash,
        }),
        ctx.text(li.label, {
          x: U.r2(lx + 19),
          y: U.r2(ly),
          dy: "0.35em",
          className: "k-sans",
          "font-size": legFs,
          fill: T.inkMuted,
        })
      );
      lx += U.approxTextWidth(li.label, legFs, false) + 30;
    });
  }

  function drawPanelBCompact(ctx, svg, box, data) {
    const { x: rightX, y: topY, w: rightW, h: topH } = box;
    const { isContractive, validDeadlines, rhoHat } = data;

    svg.add(
      U.drawPanel(ctx, rightX, topY, rightW, topH, {
        title: "B · COROLLARY 1 DEADLINE T̂_CK(ε)",
        rightText: isContractive ? "Contractive (|λ₂| < 1)" : "Non-contractive",
        rightColor: isContractive ? T.emerald : T.rose,
      })
    );

    if (!isContractive || validDeadlines.length < 2) {
      const bx = rightX + 24;
      const by = topY + 66;
      const bw = rightW - 48;
      const bh = topH - 96;
      svg.add(
        ctx.el("rect", {
          x: U.r2(bx),
          y: U.r2(by),
          width: U.r2(bw),
          height: U.r2(bh),
          rx: 8,
          fill: T.rose,
          "fill-opacity": 0.08,
          stroke: T.rose,
          "stroke-opacity": 0.55,
          "stroke-width": 1.3,
          "stroke-dasharray": "6 4",
        }),
        ctx.text("UNCERTIFIED (|λ₂| ≥ 1.0)", {
          x: U.r2(bx + bw / 2),
          y: U.r2(by + bh * 0.34),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 15,
          "font-weight": "700",
          fill: T.rose,
        }),
        ctx.text("Spectral radius ρ̂ = " + U.fmt(rhoHat, 3) + " fails contraction bound ρ̂ < 1.", {
          x: U.r2(bx + bw / 2),
          y: U.r2(by + bh * 0.5),
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": 11,
          fill: T.ink,
        }),
        ctx.text("Finite Corollary 1 convergence horizon T̂_CK(ε) does not exist.", {
          x: U.r2(bx + bw / 2),
          y: U.r2(by + bh * 0.62),
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": 10.2,
          fill: T.inkMuted,
        })
      );
      return;
    }

    const dpX = rightX + 54;
    const dpY = topY + 52;
    const dpW = rightW - 72;
    const dpH = topH - 94;

    const epsVals = validDeadlines.map((d) => Number(d.epsilon));
    const eMin = Math.min(1e-4, ...epsVals);
    const eMax = Math.max(1e-1, ...epsVals);
    const lMin = Math.log10(Math.max(1e-6, eMin));
    const lMax = Math.log10(Math.max(eMin * 10, eMax));
    const lSpan = Math.max(1, lMax - lMin);

    const tVals = [];
    validDeadlines.forEach((d) => {
      [d.t_uncalibrated, d.t_conformal_plot, d.t_kappa_bound].forEach((v) => {
        const n = Number(v);
        if (Number.isFinite(n) && n >= 0) tVals.push(n);
      });
    });
    const tMax = Math.max(5, ...tVals) * 1.12;

    const mapDX = (eps) => dpX + ((Math.log10(Math.max(1e-6, eps)) - lMin) / lSpan) * dpW;
    const mapDY = (turns) => dpY + dpH - (U.clamp(turns, 0, tMax) / tMax) * dpH;

    U.niceTicks(0, tMax, 5).forEach((tv) => {
      const gy = mapDY(tv);
      if (gy < dpY - 2 || gy > dpY + dpH + 2) return;
      svg.add(
        ctx.el("line", {
          x1: U.r2(dpX),
          y1: U.r2(gy),
          x2: U.r2(dpX + dpW),
          y2: U.r2(gy),
          stroke: T.grid,
          "stroke-width": 0.85,
        }),
        ctx.text(U.fmtCompact(tv), {
          x: U.r2(dpX - 8),
          y: U.r2(gy),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.8,
          fill: T.inkDim,
        })
      );
    });

    U.logTicks(Math.pow(10, Math.floor(lMin)), Math.pow(10, Math.ceil(lMax))).forEach((ev) => {
      const gx = mapDX(ev);
      if (gx < dpX - 2 || gx > dpX + dpW + 2) return;
      svg.add(
        ctx.el("line", {
          x1: U.r2(gx),
          y1: U.r2(dpY),
          x2: U.r2(gx),
          y2: U.r2(dpY + dpH),
          stroke: T.grid,
          "stroke-width": 0.8,
        }),
        ctx.text(U.formatPowerOfTen(ev), {
          x: U.r2(gx),
          y: U.r2(dpY + dpH + 15),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.8,
          fill: T.inkDim,
        })
      );
    });

    svg.add(
      ctx.el("rect", {
        x: U.r2(dpX),
        y: U.r2(dpY),
        width: U.r2(dpW),
        height: U.r2(dpH),
        fill: "none",
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
      }),
      ctx.text("Tolerance ε (log)", {
        x: U.r2(dpX + dpW / 2),
        y: U.r2(dpY + dpH + 31),
        "text-anchor": "middle",
        className: "k-mono",
        "font-size": 8.8,
        fill: T.inkMuted,
      })
    );

    const sortedDl = validDeadlines.slice().sort((a, b) => Number(a.epsilon) - Number(b.epsilon));
    const extractLine = (key) =>
      sortedDl
        .filter((d) => Number.isFinite(Number(d[key])))
        .map((d) => [mapDX(Number(d.epsilon)), mapDY(Number(d[key]))]);

    const kapPts = extractLine("t_kappa_bound");
    const cpDlPts = extractLine("t_conformal_plot");
    const uncalDlPts = extractLine("t_uncalibrated");

    if (kapPts.length >= 2) {
      svg.add(
        ctx.el("path", {
          d: U.polylinePath(kapPts),
          fill: "none",
          stroke: T.amber,
          "stroke-width": 1.5,
          "stroke-dasharray": "3 3",
          "stroke-opacity": 0.8,
        })
      );
    }
    if (uncalDlPts.length >= 2) {
      svg.add(
        ctx.el("path", {
          d: U.polylinePath(uncalDlPts),
          fill: "none",
          stroke: T.inkMuted,
          "stroke-width": 1.6,
          "stroke-dasharray": "5 3",
        })
      );
    }
    if (cpDlPts.length >= 2) {
      svg.add(
        ctx.el("path", {
          d: U.polylinePath(cpDlPts),
          fill: "none",
          stroke: T.cyan,
          "stroke-opacity": 0.22,
          "stroke-width": 6,
        }),
        ctx.el("path", {
          d: U.polylinePath(cpDlPts),
          fill: "none",
          stroke: T.cyan,
          "stroke-width": 2.4,
        })
      );
      cpDlPts.forEach((pt, idx) => {
        if (idx % Math.max(1, Math.ceil(cpDlPts.length / 8)) !== 0 && idx !== cpDlPts.length - 1)
          return;
        svg.add(
          ctx.el("circle", {
            cx: U.r2(pt[0]),
            cy: U.r2(pt[1]),
            r: 3,
            fill: T.cyan,
            stroke: T.bg,
            "stroke-width": 0.9,
          })
        );
      });
    }

    const dLeg = [
      { lbl: "Conformal", col: T.cyan, dash: null },
      { lbl: "Uncal", col: T.inkMuted, dash: "4 2" },
      { lbl: "κ(W) bound", col: T.amber, dash: "2 2" },
    ];
    let dlx = dpX + dpW - 220;
    dLeg.forEach((item) => {
      svg.add(
        ctx.el("line", {
          x1: U.r2(dlx),
          y1: U.r2(dpY + 12),
          x2: U.r2(dlx + 14),
          y2: U.r2(dpY + 12),
          stroke: item.col,
          "stroke-width": 2,
          "stroke-dasharray": item.dash,
        }),
        ctx.text(item.lbl, {
          x: U.r2(dlx + 18),
          y: U.r2(dpY + 12),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 8.8,
          fill: T.inkMuted,
        })
      );
      dlx += U.approxTextWidth(item.lbl, 8.8, false) + 28;
    });
  }

  function drawPanelBDossier(ctx, svg, box, data) {
    const { x: rightX, y: topY, w: rightW, h: topH } = box;
    const { isContractive, validDeadlines, rhoHat, qPlot, kappaW, burnIn } = data;

    const dpX = rightX + 54;
    const dpY = topY + 66;
    const dpW = rightW - 72;
    const dpH = topH - 106;

    const drawTopLegend = (items) => {
      let lx = dpX;
      const ly = topY + 46;
      items.forEach((item) => {
        svg.add(
          ctx.el("line", {
            x1: U.r2(lx),
            y1: U.r2(ly),
            x2: U.r2(lx + 15),
            y2: U.r2(ly),
            stroke: item.col,
            "stroke-width": item.width || 2,
            "stroke-dasharray": item.dash,
          }),
          ctx.text(item.lbl, {
            x: U.r2(lx + 19),
            y: U.r2(ly),
            dy: "0.35em",
            className: "k-sans",
            "font-size": 8.8,
            fill: T.inkMuted,
          })
        );
        lx += U.approxTextWidth(item.lbl, 8.8, false) + 32;
      });
    };

    if (isContractive) {
      svg.add(
        U.drawPanel(ctx, rightX, topY, rightW, topH, {
          title: "B · COROLLARY 1 DEADLINE T̂_CK(ε)",
          rightText: "Contractive (|λ₂| = " + U.fmt(rhoHat, 3) + " < 1)",
          rightColor: T.emerald,
        })
      );

      let dlRows = validDeadlines;
      if (dlRows.length < 2) {
        const epsGrid = [1e-1, 5e-2, 2e-2, 1e-2, 5e-3, 1e-3, 1e-4];
        const rhoSafe = U.clamp(U.safeNum(rhoHat, 0.9), 0.05, 0.999);
        const qSafe = U.safeNum(qPlot, 1.0);
        const kSafe = U.safeNum(kappaW, qSafe);
        dlRows = epsGrid.map((ev) => ({
          epsilon: ev,
          t_uncalibrated: counterfactualDeadline(1.0, rhoSafe, ev, burnIn),
          t_conformal_plot: counterfactualDeadline(qSafe, rhoSafe, ev, burnIn),
          t_kappa_bound: counterfactualDeadline(kSafe, rhoSafe, ev, burnIn),
        }));
      }

      drawTopLegend([
        { lbl: "Conformal T_CK", col: T.cyan, dash: null, width: 2.3 },
        { lbl: "Uncal T_K (C=1)", col: T.inkMuted, dash: "5 3", width: 1.7 },
        { lbl: "κ(W) bound", col: T.amber, dash: "3 3", width: 1.7 },
      ]);

      const epsVals = dlRows.map((d) => Number(d.epsilon)).filter((v) => Number.isFinite(v) && v > 0);
      const eMin = Math.min(1e-4, ...epsVals);
      const eMax = Math.max(1e-1, ...epsVals);
      const lMin = Math.floor(Math.log10(Math.max(1e-6, eMin)));
      const lMax = Math.ceil(Math.log10(Math.max(eMin * 10, eMax)));
      const lSpan = Math.max(1, lMax - lMin);

      const mapDX = (eps) => dpX + ((lMax - Math.log10(Math.max(1e-6, eps))) / lSpan) * dpW;

      const sortedDl = dlRows.slice().sort((a, b) => Number(b.epsilon) - Number(a.epsilon));
      const d05 =
        sortedDl.find((d) => Math.abs(Number(d.epsilon) - 0.05) < 1e-6) ||
        sortedDl.reduce((best, cur) =>
          Math.abs(Number(cur.epsilon) - 0.05) < Math.abs(Number(best.epsilon) - 0.05) ? cur : best
        );

      const x05 = mapDX(0.05);
      const calloutW = 196;
      const calloutH = 58;
      const calloutX = Math.min(dpX + dpW - calloutW - 8, Math.max(dpX + 10, x05 + 10));
      const calloutY = dpY + 8;

      const tVals = [];
      let leftMaxT = 0;
      sortedDl.forEach((d) => {
        const px = mapDX(Number(d.epsilon));
        [d.t_uncalibrated, d.t_conformal_plot, d.t_kappa_bound].forEach((v) => {
          const n = Number(v);
          if (Number.isFinite(n) && n >= 0) {
            tVals.push(n);
            if (px <= calloutX + calloutW + 14) {
              if (n > leftMaxT) leftMaxT = n;
            }
          }
        });
      });
      const rawMaxT = Math.max(10, ...tVals);
      const tMax = Math.max(rawMaxT * 1.15, leftMaxT > 0 ? leftMaxT / 0.65 : rawMaxT * 1.15);
      const mapDY = (turns) => dpY + dpH - (U.clamp(turns, 0, tMax) / tMax) * dpH;

      U.niceTicks(0, tMax, 5).forEach((tv) => {
        const gy = mapDY(tv);
        if (gy < dpY - 2 || gy > dpY + dpH + 2) return;
        svg.add(
          ctx.el("line", {
            x1: U.r2(dpX),
            y1: U.r2(gy),
            x2: U.r2(dpX + dpW),
            y2: U.r2(gy),
            stroke: T.grid,
            "stroke-width": 0.85,
          }),
          ctx.text(U.fmtCompact(tv), {
            x: U.r2(dpX - 8),
            y: U.r2(gy),
            dy: "0.35em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 8.8,
            fill: T.inkDim,
          })
        );
      });

      U.logTicks(Math.pow(10, lMin), Math.pow(10, lMax)).forEach((ev) => {
        const gx = mapDX(ev);
        if (gx < dpX - 2 || gx > dpX + dpW + 2) return;
        svg.add(
          ctx.el("line", {
            x1: U.r2(gx),
            y1: U.r2(dpY),
            x2: U.r2(gx),
            y2: U.r2(dpY + dpH),
            stroke: T.grid,
            "stroke-width": 0.8,
          }),
          ctx.text(formatPow10Sup(ev), {
            x: U.r2(gx),
            y: U.r2(dpY + dpH + 15),
            "text-anchor": "middle",
            className: "k-sans",
            "font-size": 9,
            fill: T.inkDim,
          })
        );
      });

      const clipDl = "klens-cp-dl-clip";
      svg.add(
        ctx.el("defs", {}, [
          ctx.el("clipPath", { id: clipDl }, [
            ctx.el("rect", { x: U.r2(dpX), y: U.r2(dpY), width: U.r2(dpW), height: U.r2(dpH) }),
          ]),
        ])
      );
      const dlG = ctx.el("g", { "clip-path": "url(#" + clipDl + ")" });

      if (x05 >= dpX && x05 <= dpX + dpW) {
        dlG.add(
          ctx.el("line", {
            x1: U.r2(x05),
            y1: U.r2(dpY),
            x2: U.r2(x05),
            y2: U.r2(dpY + dpH),
            stroke: T.hairline,
            "stroke-opacity": 0.65,
            "stroke-dasharray": "4 3",
            "stroke-width": 1.15,
          })
        );
      }

      const extractLine = (key) =>
        sortedDl
          .filter((d) => Number.isFinite(Number(d[key])))
          .map((d) => [mapDX(Number(d.epsilon)), mapDY(Number(d[key]))]);

      const kapPts = extractLine("t_kappa_bound");
      const cpDlPts = extractLine("t_conformal_plot");
      const uncalDlPts = extractLine("t_uncalibrated");

      if (
        kapPts.length >= 2 &&
        cpDlPts.length === kapPts.length &&
        U.safeNum(qPlot, 0) < U.safeNum(kappaW, 0)
      ) {
        const gainPoly = cpDlPts
          .map((p) => U.r2(p[0]) + "," + U.r2(p[1]))
          .concat(kapPts.slice().reverse().map((p) => U.r2(p[0]) + "," + U.r2(p[1])))
          .join(" ");
        dlG.add(ctx.el("polygon", { points: gainPoly, fill: T.emerald, "fill-opacity": 0.1 }));
      }

      if (kapPts.length >= 2) {
        dlG.add(
          ctx.el("path", {
            d: U.polylinePath(kapPts),
            fill: "none",
            stroke: T.amber,
            "stroke-width": 1.7,
            "stroke-dasharray": "3 3",
            "stroke-opacity": 0.88,
          })
        );
      }
      if (uncalDlPts.length >= 2) {
        dlG.add(
          ctx.el("path", {
            d: U.polylinePath(uncalDlPts),
            fill: "none",
            stroke: T.inkMuted,
            "stroke-width": 1.7,
            "stroke-dasharray": "5 3",
          })
        );
      }
      if (cpDlPts.length >= 2) {
        dlG.add(
          ctx.el("path", {
            d: U.polylinePath(cpDlPts),
            fill: "none",
            stroke: T.cyan,
            "stroke-opacity": 0.2,
            "stroke-width": 6,
          }),
          ctx.el("path", {
            d: U.polylinePath(cpDlPts),
            fill: "none",
            stroke: T.cyan,
            "stroke-width": 2.4,
          })
        );
        cpDlPts.forEach((pt) => {
          dlG.add(
            ctx.el("circle", {
              cx: U.r2(pt[0]),
              cy: U.r2(pt[1]),
              r: 3.1,
              fill: T.cyan,
              stroke: T.bg,
              "stroke-width": 0.95,
            })
          );
        });
      }

      if (d05 && x05 >= dpX && x05 <= dpX + dpW) {
        const tU05 = Number(d05.t_uncalibrated);
        const tC05 = Number(d05.t_conformal_plot);
        const tK05 = Number(d05.t_kappa_bound);
        [
          { v: tK05, col: T.amber },
          { v: tU05, col: T.inkMuted },
          { v: tC05, col: T.cyan },
        ].forEach((m) => {
          if (!Number.isFinite(m.v)) return;
          dlG.add(
            ctx.el("circle", {
              cx: U.r2(x05),
              cy: U.r2(mapDY(m.v)),
              r: 4.2,
              fill: m.col,
              stroke: T.bg,
              "stroke-width": 1.2,
            })
          );
        });

        const ratioStr =
          Number.isFinite(tK05) && Number.isFinite(tC05) && tC05 > 0 && tK05 > tC05
            ? "κ = " + U.fmt(tK05 / tC05, 2) + "× T_CK"
            : "";

        const minY05 = Math.min(
          Number.isFinite(tU05) ? tU05 : Infinity,
          Number.isFinite(tC05) ? tC05 : Infinity
        );
        if (Number.isFinite(minY05) && mapDY(minY05) < dpY + dpH - 18) {
          dlG.add(
            ctx.text("ε=0.05", {
              x: U.r2(x05 + 4),
              y: U.r2(dpY + dpH - 6),
              className: "k-mono",
              "font-size": 7.8,
              fill: T.inkDim,
            })
          );
        }

        if (calloutX > x05 + 2) {
          dlG.add(
            ctx.el("line", {
              x1: U.r2(x05),
              y1: U.r2(calloutY + 14),
              x2: U.r2(calloutX),
              y2: U.r2(calloutY + 14),
              stroke: T.cyan,
              "stroke-opacity": 0.65,
              "stroke-width": 1.1,
            })
          );
        }

        const tCkTxt = "T_CK " + (Number.isFinite(tC05) ? tC05 + "r" : "—");
        const tKTxt = "T_K " + (Number.isFinite(tU05) ? tU05 + "r" : "—");
        const tCkW = U.approxTextWidth(tCkTxt, 9.2, true);

        dlG.add(
          ctx.el("rect", {
            x: U.r2(calloutX),
            y: U.r2(calloutY),
            width: U.r2(calloutW),
            height: U.r2(calloutH),
            rx: 6,
            fill: T.panelInset,
            "fill-opacity": 0.97,
            stroke: T.cyan,
            "stroke-opacity": 0.55,
            "stroke-width": 1,
          }),
          ctx.text("AT ε = 0.05", {
            x: U.r2(calloutX + 9),
            y: U.r2(calloutY + 15),
            className: "k-mono",
            "font-size": 8.6,
            "font-weight": "700",
            fill: T.inkStrong,
          }),
          ratioStr
            ? ctx.text(ratioStr, {
                x: U.r2(calloutX + calloutW - 9),
                y: U.r2(calloutY + 15),
                "text-anchor": "end",
                className: "k-mono",
                "font-size": 8.3,
                "font-weight": "700",
                fill: T.emerald,
              })
            : null,
          ctx.text(tCkTxt, {
            x: U.r2(calloutX + 9),
            y: U.r2(calloutY + 33),
            className: "k-mono",
            "font-size": 9.2,
            "font-weight": "700",
            fill: T.cyan,
          }),
          ctx.text("·  " + tKTxt, {
            x: U.r2(calloutX + 16 + tCkW),
            y: U.r2(calloutY + 33),
            className: "k-mono",
            "font-size": 9.0,
            "font-weight": "600",
            fill: T.inkMuted,
          }),
          ctx.text(
            "T_κ  " + (Number.isFinite(tK05) ? tK05 + "r" : "—") + "  (κ=" + U.fmt(kappaW, 2) + ")",
            {
              x: U.r2(calloutX + 9),
              y: U.r2(calloutY + 49),
              className: "k-mono",
              "font-size": 8.8,
              fill: T.amber,
            }
          )
        );
      }

      svg.add(
        dlG,
        ctx.el("rect", {
          x: U.r2(dpX),
          y: U.r2(dpY),
          width: U.r2(dpW),
          height: U.r2(dpH),
          fill: "none",
          stroke: T.borderStrong,
          "stroke-opacity": 0.45,
          "stroke-width": 1,
        }),
        ctx.text("Tolerance ε (log, tighter →)", {
          x: U.r2(dpX + dpW / 2),
          y: U.r2(topY + topH - 11),
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": 9,
          fill: T.inkMuted,
        })
      );
      return;
    }

    svg.add(
      U.drawPanel(ctx, rightX, topY, rightW, topH, {
        title: "B · COUNTERFACTUAL ρ-SENSITIVITY T(0.05; ρ)",
        rightText: "Uncertified (|λ₂| = " + U.fmt(rhoHat, 3) + " ≥ 1)",
        rightColor: T.rose,
      })
    );

    drawTopLegend([
      { lbl: "T_CK(0.05)", col: T.cyan, dash: null, width: 2.3 },
      { lbl: "T_K(0.05)", col: T.inkMuted, dash: "5 3", width: 1.7 },
      { lbl: "T_κ(0.05)", col: T.amber, dash: "3 3", width: 1.7 },
      { lbl: "Obs |λ₂|", col: T.rose, dash: null, width: 2.2 },
    ]);

    const obsRho = U.safeNum(rhoHat, 1.02);
    const rhoMin = 0.74;
    const rhoMax = Math.min(1.32, Math.max(1.06, obsRho + 0.035));
    const rhoSpan = Math.max(0.1, rhoMax - rhoMin);
    const mapRX = (r) => dpX + ((r - rhoMin) / rhoSpan) * dpW;

    const qSafe = Math.max(1e-3, U.safeNum(qPlot, 1.0));
    const kSafe = Math.max(1e-3, U.safeNum(kappaW, qSafe));
    const nSteps = 44;
    const rhoGrid = [];
    for (let i = 0; i <= nSteps; i++) {
      rhoGrid.push(0.75 + (i / nSteps) * (0.97 - 0.75));
    }

    const uCurve = rhoGrid.map((r) => ({ r, t: counterfactualDeadline(1.0, r, 0.05, burnIn) }));
    const cCurve = rhoGrid.map((r) => ({ r, t: counterfactualDeadline(qSafe, r, 0.05, burnIn) }));
    const kCurve = rhoGrid.map((r) => ({ r, t: counterfactualDeadline(kSafe, r, 0.05, burnIn) }));

    const badgeLine1 = "UNCERTIFIED (|λ₂| = " + U.fmt(obsRho, 3) + " ≥ 1.0)";
    const badgeLine2 = "— curves show counterfactual T(0.05) if ρ < 1";
    const badgeW = Math.min(
      Math.max(180, mapRX(1.0) - dpX - 18),
      Math.ceil(
        Math.max(U.approxTextWidth(badgeLine1, 8.8, true), U.approxTextWidth(badgeLine2, 8.5, false))
      ) + 18
    );
    const badgeH = 42;
    const badgeX = dpX + 8;
    const badgeY = dpY + 8;

    const allCfT = [];
    let badgeZoneMaxT = 0;
    [uCurve, cCurve, kCurve].forEach((curve) => {
      curve.forEach((pt) => {
        if (!Number.isFinite(pt.t)) return;
        allCfT.push(pt.t);
        if (mapRX(pt.r) <= badgeX + badgeW + 8 && pt.t > badgeZoneMaxT) {
          badgeZoneMaxT = pt.t;
        }
      });
    });
    const rawCfMax = Math.max(40, ...allCfT);
    const cfMaxT = Math.max(
      rawCfMax * 1.15,
      badgeZoneMaxT > 0 ? badgeZoneMaxT / 0.68 : rawCfMax * 1.15
    );
    const mapRY = (turns) => dpY + dpH - (U.clamp(turns, 0, cfMaxT) / cfMaxT) * dpH;

    U.niceTicks(0, cfMaxT, 5).forEach((tv) => {
      const gy = mapRY(tv);
      if (gy < dpY - 2 || gy > dpY + dpH + 2) return;
      svg.add(
        ctx.el("line", {
          x1: U.r2(dpX),
          y1: U.r2(gy),
          x2: U.r2(dpX + dpW),
          y2: U.r2(gy),
          stroke: T.grid,
          "stroke-width": 0.85,
        }),
        ctx.text(U.fmtCompact(tv), {
          x: U.r2(dpX - 8),
          y: U.r2(gy),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.8,
          fill: T.inkDim,
        })
      );
    });

    const tickStep = rhoSpan > 0.42 ? 0.1 : 0.05;
    const rTicks = [];
    for (
      let rv = Math.ceil(rhoMin / tickStep - 1e-6) * tickStep;
      rv <= rhoMax + 1e-6;
      rv += tickStep
    ) {
      rTicks.push(Math.round(rv * 100) / 100);
    }
    if (!rTicks.some((v) => Math.abs(v - 1.0) < 1e-4)) rTicks.push(1.0);
    rTicks.forEach((rv) => {
      const gx = mapRX(rv);
      if (gx < dpX - 2 || gx > dpX + dpW + 2) return;
      svg.add(
        ctx.el("line", {
          x1: U.r2(gx),
          y1: U.r2(dpY),
          x2: U.r2(gx),
          y2: U.r2(dpY + dpH),
          stroke: T.grid,
          "stroke-width": 0.8,
        }),
        ctx.text(U.fmt(rv, 2), {
          x: U.r2(gx),
          y: U.r2(dpY + dpH + 15),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.8,
          fill: Math.abs(rv - 1.0) < 1e-4 ? T.rose : T.inkDim,
          "font-weight": Math.abs(rv - 1.0) < 1e-4 ? "700" : "400",
        })
      );
    });

    const clipCf = "klens-cp-cf-clip";
    svg.add(
      ctx.el("defs", {}, [
        ctx.el("clipPath", { id: clipCf }, [
          ctx.el("rect", { x: U.r2(dpX), y: U.r2(dpY), width: U.r2(dpW), height: U.r2(dpH) }),
        ]),
      ])
    );
    const cfG = ctx.el("g", { "clip-path": "url(#" + clipCf + ")" });

    const unitX = mapRX(1.0);
    if (unitX < dpX + dpW) {
      cfG.add(
        ctx.el("rect", {
          x: U.r2(Math.max(dpX, unitX)),
          y: U.r2(dpY),
          width: U.r2(dpX + dpW - Math.max(dpX, unitX)),
          height: U.r2(dpH),
          fill: T.rose,
          "fill-opacity": T.name === "paper" ? 0.1 : 0.13,
        }),
        ctx.el("line", {
          x1: U.r2(unitX),
          y1: U.r2(dpY),
          x2: U.r2(unitX),
          y2: U.r2(dpY + dpH),
          stroke: T.rose,
          "stroke-opacity": 0.72,
          "stroke-dasharray": "4 3",
          "stroke-width": 1.3,
        })
      );
    }

    const toPts = (arr) =>
      arr.filter((p) => Number.isFinite(p.t)).map((p) => [mapRX(p.r), mapRY(p.t)]);
    const kPts = toPts(kCurve);
    const cPts = toPts(cCurve);
    const uPts = toPts(uCurve);

    if (kPts.length >= 2 && cPts.length === kPts.length && qSafe < kSafe) {
      const band = cPts
        .map((p) => U.r2(p[0]) + "," + U.r2(p[1]))
        .concat(kPts.slice().reverse().map((p) => U.r2(p[0]) + "," + U.r2(p[1])))
        .join(" ");
      cfG.add(ctx.el("polygon", { points: band, fill: T.emerald, "fill-opacity": 0.08 }));
    }

    if (kPts.length >= 2) {
      cfG.add(
        ctx.el("path", {
          d: U.polylinePath(kPts),
          fill: "none",
          stroke: T.amber,
          "stroke-width": 1.7,
          "stroke-dasharray": "3 3",
          "stroke-opacity": 0.88,
        })
      );
    }
    if (uPts.length >= 2) {
      cfG.add(
        ctx.el("path", {
          d: U.polylinePath(uPts),
          fill: "none",
          stroke: T.inkMuted,
          "stroke-width": 1.7,
          "stroke-dasharray": "5 3",
        })
      );
    }
    if (cPts.length >= 2) {
      cfG.add(
        ctx.el("path", {
          d: U.polylinePath(cPts),
          fill: "none",
          stroke: T.cyan,
          "stroke-opacity": 0.2,
          "stroke-width": 6,
        }),
        ctx.el("path", {
          d: U.polylinePath(cPts),
          fill: "none",
          stroke: T.cyan,
          "stroke-width": 2.4,
        })
      );
    }

    const obsClamped = U.clamp(obsRho, 1.0, rhoMax - 0.004);
    const obsX = mapRX(obsClamped);
    cfG.add(
      ctx.el("line", {
        x1: U.r2(obsX),
        y1: U.r2(dpY),
        x2: U.r2(obsX),
        y2: U.r2(dpY + dpH),
        stroke: T.rose,
        "stroke-width": 2.3,
      })
    );
    const obsTag = "|λ₂|=" + U.fmt(obsRho, 3);
    const obsTagW = U.approxTextWidth(obsTag, 8.4, true) + 10;
    const placeLeft = obsX + obsTagW + 6 > dpX + dpW;
    const tagX = placeLeft ? obsX - obsTagW - 5 : obsX + 5;
    const tagY = dpY + dpH - 24;
    cfG.add(
      ctx.el("rect", {
        x: U.r2(tagX),
        y: U.r2(tagY),
        width: U.r2(obsTagW),
        height: 17,
        rx: 4,
        fill: T.panelInset,
        "fill-opacity": 0.98,
        stroke: T.rose,
        "stroke-opacity": 0.72,
        "stroke-width": 0.95,
      }),
      ctx.text(obsTag, {
        x: U.r2(tagX + obsTagW / 2),
        y: U.r2(tagY + 8.5),
        dy: "0.35em",
        "text-anchor": "middle",
        className: "k-mono",
        "font-size": 8.3,
        "font-weight": "700",
        fill: T.rose,
      })
    );

    cfG.add(
      ctx.el("rect", {
        x: U.r2(badgeX),
        y: U.r2(badgeY),
        width: U.r2(badgeW),
        height: U.r2(badgeH),
        rx: 6,
        fill: T.panelInset,
        "fill-opacity": 0.98,
        stroke: T.rose,
        "stroke-opacity": 0.7,
        "stroke-width": 1.1,
      }),
      ctx.text(badgeLine1, {
        x: U.r2(badgeX + 9),
        y: U.r2(badgeY + 15),
        className: "k-mono",
        "font-size": 8.8,
        "font-weight": "700",
        fill: T.rose,
      }),
      ctx.text(badgeLine2, {
        x: U.r2(badgeX + 9),
        y: U.r2(badgeY + 31),
        className: "k-sans",
        "font-size": 8.5,
        fill: T.ink,
      })
    );

    svg.add(
      cfG,
      ctx.el("rect", {
        x: U.r2(dpX),
        y: U.r2(dpY),
        width: U.r2(dpW),
        height: U.r2(dpH),
        fill: "none",
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
      }),
      ctx.text("Spectral Contraction Rate ρ = |λ₂|", {
        x: U.r2(dpX + dpW / 2),
        y: U.r2(topY + topH - 11),
        "text-anchor": "middle",
        className: "k-sans",
        "font-size": 9,
        fill: T.inkMuted,
      })
    );
  }

  function drawPanelCDossier(ctx, svg, box, data) {
    const { x: padX, y: rowY, w: totalW, h: rowH } = box;
    const { cData, qPlot, kappaW } = data;

    const rawScores = Array.isArray(cData.calibration_scores) ? cData.calibration_scores : [];
    const rawLabels = Array.isArray(cData.calibration_labels) ? cData.calibration_labels : [];
    const rawLoo = Array.isArray(cData.loo_scores) ? cData.loo_scores : [];
    const nCal = U.safeNum(cData.n_calibration, rawScores.length);
    const isExch = !!cData.exchangeable;
    const qExactFinite =
      cData.q_primary_exact != null && Number.isFinite(Number(cData.q_primary_exact));
    const isEmpMax = !!cData.q_primary_is_empirical_max;

    const modeSummary =
      (isExch ? "Split CP (exchangeable)" : "Single-trace rolling") +
      " · n=" +
      nCal +
      " · q_exact=" +
      (qExactFinite ? U.fmt(cData.q_primary_exact, 2) : "+∞ (emp max)");

    svg.add(
      U.drawPanel(ctx, padX, rowY, totalW, rowH, {
        title: "C · NONCONFORMITY SCORE DISTRIBUTION s(ζ) & LOO PERTURBATIONS (EQ. 4–5)",
        rightText: modeSummary,
        rightColor: isExch ? T.emerald : T.amber,
      })
    );

    const calEntries = rawScores
      .map((v, i) => ({ score: Number(v), label: cleanCalLabel(rawLabels[i], i) }))
      .filter((e) => Number.isFinite(e.score) && e.score >= 0)
      .sort((a, b) => b.score - a.score);
    const validLoo = rawLoo.map(Number).filter((v) => Number.isFinite(v) && v >= 0);

    if (!calEntries.length && !validLoo.length) {
      svg.add(
        U.drawEmptyState(
          ctx,
          padX + 16,
          rowY + 42,
          totalW - 32,
          rowH - 56,
          "Insufficient non-zero disagreement for nonconformity scoring"
        )
      );
      return;
    }

    const maxBars = 10;
    const overflowCount = Math.max(0, calEntries.length - maxBars);
    const shownBars = calEntries.slice(0, maxBars);
    const hasLoo = validLoo.length > 0;

    const qVal = Number.isFinite(Number(qPlot))
      ? Number(qPlot)
      : qExactFinite
        ? Number(cData.q_primary_exact)
        : calEntries.length
          ? calEntries[0].score
          : 1.0;

    const scorePool = shownBars.map((e) => e.score).concat(validLoo);
    const maxScore = Math.max(1.0, qVal, ...(scorePool.length ? scorePool : [1.0]));
    const showKappa =
      Number.isFinite(Number(kappaW)) && Number(kappaW) > 0 && Number(kappaW) <= 2.2 * maxScore;
    const xMax = Math.max(
      maxScore * 1.16,
      showKappa ? Number(kappaW) * 1.1 : 0,
      1.35
    );

    const cX = padX + 96;
    const cY = rowY + 62;
    const cW = totalW - 124;
    const cH = rowH - 104;
    const mapCX = (v) => cX + (U.clamp(v, 0, xMax) / xMax) * cW;

    U.niceTicks(0, xMax, 7).forEach((tv) => {
      const gx = mapCX(tv);
      if (gx < cX - 2 || gx > cX + cW + 2) return;
      svg.add(
        ctx.el("line", {
          x1: U.r2(gx),
          y1: U.r2(cY),
          x2: U.r2(gx),
          y2: U.r2(cY + cH),
          stroke: T.grid,
          "stroke-width": 0.85,
        }),
        ctx.text(U.fmtCompact(tv), {
          x: U.r2(gx),
          y: U.r2(cY + cH + 14),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.8,
          fill: T.inkDim,
        })
      );
    });

    const nRows = shownBars.length + (hasLoo ? 1 : 0);
    const rowStep = cH / Math.max(1, nRows);
    const barH = U.clamp(rowStep * 0.56, 9, 22);

    if (hasLoo) {
      const looCenterY = cY + rowStep * 0.5;
      svg.add(
        ctx.el("rect", {
          x: U.r2(cX),
          y: U.r2(cY),
          width: U.r2(cW),
          height: U.r2(rowStep),
          fill: T.emerald,
          "fill-opacity": T.name === "paper" ? 0.06 : 0.07,
        }),
        ctx.el("line", {
          x1: U.r2(cX),
          y1: U.r2(cY + rowStep),
          x2: U.r2(cX + cW),
          y2: U.r2(cY + rowStep),
          stroke: T.hairline,
          "stroke-opacity": 0.28,
          "stroke-width": 0.9,
        }),
        ctx.text("LOO (n=" + validLoo.length + ")", {
          x: U.r2(cX - 10),
          y: U.r2(looCenterY),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 9.2,
          "font-weight": "700",
          fill: T.emerald,
        })
      );
    }

    shownBars.forEach((entry, idx) => {
      const rowIndex = idx + (hasLoo ? 1 : 0);
      const cy = cY + (rowIndex + 0.5) * rowStep;
      const bx2 = mapCX(entry.score);
      const bw = Math.max(2, bx2 - cX);
      const exceedsQ = entry.score > qVal + 1e-9;
      const barCol = exceedsQ ? T.rose : T.cyan;

      svg.add(
        ctx.el("rect", {
          x: U.r2(cX),
          y: U.r2(cy - barH / 2),
          width: U.r2(bw),
          height: U.r2(barH),
          rx: 3,
          fill: barCol,
          "fill-opacity": exceedsQ ? 0.42 : T.name === "paper" ? 0.34 : 0.3,
          stroke: barCol,
          "stroke-opacity": 0.88,
          "stroke-width": 1.1,
        }),
        ctx.text(entry.label, {
          x: U.r2(cX - 10),
          y: U.r2(cy),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 9.1,
          fill: T.ink,
        }),
        ctx.text(U.fmt(entry.score, 2), {
          x: U.r2(Math.min(cX + cW - 34, bx2 + 7)),
          y: U.r2(cy),
          dy: "0.35em",
          className: "k-mono",
          "font-size": 8.9,
          "font-weight": "600",
          fill: exceedsQ ? T.rose : T.ink,
        })
      );
    });

    const refLines = [
      {
        val: 1.0,
        x: mapCX(1.0),
        col: T.rose,
        dash: "5 3",
        width: 1.5,
        label: "C = 1.0",
        glow: false,
      },
      {
        val: qVal,
        x: mapCX(qVal),
        col: T.cyan,
        dash: null,
        width: 2.3,
        label: "q(1−δ) = " + U.fmt(qVal, 2) + (isEmpMax ? " (max)" : ""),
        glow: true,
      },
    ];
    if (showKappa) {
      refLines.push({
        val: Number(kappaW),
        x: mapCX(Number(kappaW)),
        col: T.amber,
        dash: "2 3",
        width: 1.8,
        label: "κ(W) = " + U.fmt(Number(kappaW), 2),
        glow: false,
      });
    }

    refLines.forEach((rl) => {
      if (rl.glow) {
        svg.add(
          ctx.el("line", {
            x1: U.r2(rl.x),
            y1: U.r2(cY),
            x2: U.r2(rl.x),
            y2: U.r2(cY + cH),
            stroke: rl.col,
            "stroke-opacity": 0.18,
            "stroke-width": 5.5,
          })
        );
      }
      svg.add(
        ctx.el("line", {
          x1: U.r2(rl.x),
          y1: U.r2(cY),
          x2: U.r2(rl.x),
          y2: U.r2(cY + cH),
          stroke: rl.col,
          "stroke-opacity": rl.dash ? 0.88 : 1.0,
          "stroke-dasharray": rl.dash,
          "stroke-width": rl.width,
        })
      );
    });

    if (hasLoo) {
      const looCenterY = cY + rowStep * 0.5;
      const looSorted = validLoo.slice().sort((a, b) => a - b);
      const minLooX = mapCX(looSorted[0]);
      const maxLooX = mapCX(looSorted[looSorted.length - 1]);
      if (looSorted.length >= 2) {
        svg.add(
          ctx.el("line", {
            x1: U.r2(minLooX),
            y1: U.r2(looCenterY),
            x2: U.r2(maxLooX),
            y2: U.r2(looCenterY),
            stroke: T.emerald,
            "stroke-opacity": 0.48,
            "stroke-width": 1.6,
          })
        );
      }

      const maxJitter = Math.min(7.5, Math.max(3, rowStep * 0.28));
      const jitterLanes = [0, -maxJitter * 0.65, maxJitter * 0.65, -maxJitter, maxJitter];
      const laneLastX = jitterLanes.map(() => -1e9);
      const rDia = Math.min(5.2, Math.max(3.8, rowStep * 0.2));

      looSorted.forEach((lv) => {
        const lx = mapCX(lv);
        let laneIdx = 0;
        let bestGap = -1;
        for (let j = 0; j < jitterLanes.length; j++) {
          const gapPx = lx - laneLastX[j];
          if (gapPx >= rDia * 2.15) {
            laneIdx = j;
            bestGap = gapPx;
            break;
          }
          if (gapPx > bestGap) {
            bestGap = gapPx;
            laneIdx = j;
          }
        }
        laneLastX[laneIdx] = lx;
        const ly = looCenterY + jitterLanes[laneIdx];
        const pts = [
          [lx, ly - rDia],
          [lx + rDia, ly],
          [lx, ly + rDia],
          [lx - rDia, ly],
        ]
          .map((p) => U.r2(p[0]) + "," + U.r2(p[1]))
          .join(" ");
        svg.add(
          ctx.el("polygon", {
            points: pts,
            fill: T.emerald,
            "fill-opacity": 0.94,
            stroke: T.bg,
            "stroke-width": 1.05,
          })
        );
      });

      const rangeTxt =
        looSorted.length >= 2
          ? U.fmt(looSorted[0], 2) + "–" + U.fmt(looSorted[looSorted.length - 1], 2)
          : U.fmt(looSorted[0], 2);
      const rangeW = U.approxTextWidth(rangeTxt, 8.6, true);
      if (maxLooX + 10 + rangeW < cX + cW - 4) {
        svg.add(
          ctx.text(rangeTxt, {
            x: U.r2(maxLooX + 10),
            y: U.r2(looCenterY),
            dy: "0.35em",
            className: "k-mono",
            "font-size": 8.6,
            "font-weight": "600",
            fill: T.emerald,
          })
        );
      } else if (minLooX - 10 - rangeW > cX + 4) {
        svg.add(
          ctx.text(rangeTxt, {
            x: U.r2(minLooX - 10),
            y: U.r2(looCenterY),
            dy: "0.35em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 8.6,
            "font-weight": "600",
            fill: T.emerald,
          })
        );
      }
    }

    const calloutPills = refLines
      .map((rl) => {
        const pw = Math.ceil(U.approxTextWidth(rl.label, 8.8, true) + 14);
        const left = U.clamp(rl.x - pw / 2, cX, cX + cW - pw);
        return { rl, pw, left };
      })
      .sort((a, b) => a.rl.x - b.rl.x);

    for (let i = 1; i < calloutPills.length; i++) {
      const prev = calloutPills[i - 1];
      if (calloutPills[i].left < prev.left + prev.pw + 6) {
        calloutPills[i].left = prev.left + prev.pw + 6;
      }
    }
    if (calloutPills.length) {
      const last = calloutPills[calloutPills.length - 1];
      const overflowRight = last.left + last.pw - (cX + cW);
      if (overflowRight > 0) {
        last.left -= overflowRight;
        for (let i = calloutPills.length - 2; i >= 0; i--) {
          const next = calloutPills[i + 1];
          if (calloutPills[i].left + calloutPills[i].pw + 6 > next.left) {
            calloutPills[i].left = Math.max(cX, next.left - calloutPills[i].pw - 6);
          }
        }
      }
    }

    const pillY = rowY + 37;
    const pillH = 19;
    calloutPills.forEach((cp) => {
      const anchorX = U.clamp(cp.rl.x, cp.left + 6, cp.left + cp.pw - 6);
      svg.add(
        ctx.el("line", {
          x1: U.r2(anchorX),
          y1: U.r2(pillY + pillH),
          x2: U.r2(cp.rl.x),
          y2: U.r2(cY),
          stroke: cp.rl.col,
          "stroke-opacity": 0.65,
          "stroke-width": 1.1,
        }),
        ctx.el("rect", {
          x: U.r2(cp.left),
          y: U.r2(pillY),
          width: U.r2(cp.pw),
          height: pillH,
          rx: 5,
          fill: T.panelInset,
          stroke: cp.rl.col,
          "stroke-opacity": 0.7,
          "stroke-width": 1,
        }),
        ctx.el("rect", {
          x: U.r2(cp.left),
          y: U.r2(pillY),
          width: U.r2(cp.pw),
          height: pillH,
          rx: 5,
          fill: cp.rl.col,
          "fill-opacity": 0.12,
        }),
        ctx.text(cp.rl.label, {
          x: U.r2(cp.left + cp.pw / 2),
          y: U.r2(pillY + pillH / 2),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.8,
          "font-weight": "700",
          fill: cp.rl.col,
        })
      );
    });

    svg.add(
      ctx.el("rect", {
        x: U.r2(cX),
        y: U.r2(cY),
        width: U.r2(cW),
        height: U.r2(cH),
        fill: "none",
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
      }),
      ctx.text("Trajectory Nonconformity Score  s(ζ) = maxₖ dₖ / (ρ̂ᵏ d₀)", {
        x: U.r2(cX + cW / 2),
        y: U.r2(rowY + rowH - 10),
        "text-anchor": "middle",
        className: "k-sans",
        "font-size": 9,
        fill: T.inkMuted,
      })
    );

    if (overflowCount > 0) {
      svg.add(
        ctx.text("+" + overflowCount + " more calibration sub-trajectories", {
          x: U.r2(cX),
          y: U.r2(rowY + rowH - 10),
          className: "k-mono",
          "font-size": 8.4,
          fill: T.inkDim,
        })
      );
    }

    if (!showKappa && Number.isFinite(Number(kappaW)) && Number(kappaW) > 0) {
      svg.add(
        ctx.text("κ(W) = " + U.fmtCompact(kappaW) + " (> 2.2× max, off-scale)", {
          x: U.r2(cX + cW),
          y: U.r2(rowY + rowH - 10),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.4,
          fill: T.amber,
        })
      );
    }
  }

  function drawPanelSweep(ctx, svg, box, data, isDossier) {
    const { x: padX, y: botY, w: totalW, h: botH } = box;
    const { sweep, spurious, kappaW, activeRff } = data;

    svg.add(
      U.drawPanel(ctx, padX, botY, totalW, botH, {
        title: (isDossier ? "D" : "C") + " · §IV-4 RFF DICTIONARY CONDITIONING SWEEP",
        rightText: sweep.length
          ? sweep.length + " dictionary sizes · spurious flagged in rose"
          : "Nominal conditioning only",
        rightColor: spurious ? T.rose : T.amber,
      })
    );

    if (!sweep.length) {
      svg.add(
        U.drawEmptyState(
          ctx,
          padX + 16,
          botY + 42,
          totalW - 32,
          botH - 56,
          "No RFF dictionary sweep points recorded (nominal κ(W) = " + U.fmtCompact(kappaW) + ")"
        )
      );
      return;
    }

    const swX = padX + (isDossier ? 76 : 64);
    const swY = botY + (isDossier ? 52 : 46);
    const swW = totalW - (isDossier ? 140 : 128);
    const swH = botH - (isDossier ? 92 : 86);

    const sortedSweep = sweep
      .slice()
      .sort((a, b) => U.safeNum(a.num_rff, 0) - U.safeNum(b.num_rff, 0));
    const logKappas = sortedSweep.map((d) => Math.log10(Math.max(1, U.safeNum(d.kappa_w, 1))));
    const lam2s = sortedSweep.map((d) => Math.abs(U.safeNum(d.lambda_2, 0)));
    const lkMax = Math.max(2, ...logKappas) * 1.15;
    const l2Max = Math.max(1.1, ...lam2s) * 1.05;

    const slotW = swW / Math.max(1, sortedSweep.length);
    const mapSwX = (i) => swX + (i + 0.5) * slotW;
    const mapLK = (v) => swY + swH - (U.clamp(v, 0, lkMax) / lkMax) * swH;
    const mapL2 = (v) => swY + swH - (U.clamp(v, 0, l2Max) / l2Max) * swH;

    U.niceTicks(0, lkMax, 4).forEach((tv) => {
      const gy = mapLK(tv);
      if (gy < swY - 2 || gy > swY + swH + 2) return;
      svg.add(
        ctx.el("line", {
          x1: U.r2(swX),
          y1: U.r2(gy),
          x2: U.r2(swX + swW),
          y2: U.r2(gy),
          stroke: T.grid,
          "stroke-width": 0.8,
        }),
        ctx.text(U.fmt(tv, 1), {
          x: U.r2(swX - 8),
          y: U.r2(gy),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.8,
          fill: T.amber,
        })
      );
    });

    [0, 0.5, 1.0].forEach((lv) => {
      const gy = mapL2(lv);
      svg.add(
        ctx.text(U.fmt(lv, 1), {
          x: U.r2(swX + swW + 8),
          y: U.r2(gy),
          dy: "0.35em",
          className: "k-mono",
          "font-size": 8.8,
          fill: T.cyan,
        })
      );
    });

    const unitY = mapL2(1.0);
    const axisHeaderY = swY - 10;
    svg.add(
      ctx.el("line", {
        x1: U.r2(swX),
        y1: U.r2(unitY),
        x2: U.r2(swX + swW),
        y2: U.r2(unitY),
        stroke: T.rose,
        "stroke-opacity": 0.55,
        "stroke-dasharray": "4 3",
        "stroke-width": 1.1,
      }),
      ctx.text("log₁₀ κ(W)", {
        x: U.r2(swX - 8),
        y: U.r2(axisHeaderY),
        "text-anchor": "end",
        className: "k-mono",
        "font-size": 8.8,
        "font-weight": "700",
        fill: T.amber,
      }),
      ctx.text("|λ₂|", {
        x: U.r2(swX + swW + 8),
        y: U.r2(axisHeaderY),
        className: "k-mono",
        "font-size": 8.8,
        "font-weight": "700",
        fill: T.cyan,
      })
    );

    if (isDossier) {
      const dLeg = [
        { type: "box", lbl: "log₁₀ κ(W)", col: T.amber },
        { type: "line", lbl: "|λ₂(D)|", col: T.cyan, dash: null },
        { type: "line", lbl: "|λ₂| = 1.0 boundary", col: T.rose, dash: "4 3" },
      ];
      let dlx = swX + 10;
      const dly = axisHeaderY - 2;
      dLeg.forEach((item) => {
        if (item.type === "box") {
          svg.add(
            ctx.el("rect", {
              x: U.r2(dlx),
              y: U.r2(dly - 4),
              width: 11,
              height: 8,
              rx: 2,
              fill: item.col,
              "fill-opacity": 0.35,
              stroke: item.col,
              "stroke-width": 1,
            })
          );
        } else {
          svg.add(
            ctx.el("line", {
              x1: U.r2(dlx),
              y1: U.r2(dly),
              x2: U.r2(dlx + 14),
              y2: U.r2(dly),
              stroke: item.col,
              "stroke-width": 2,
              "stroke-dasharray": item.dash,
            })
          );
        }
        svg.add(
          ctx.text(item.lbl, {
            x: U.r2(dlx + 18),
            y: U.r2(dly),
            dy: "0.35em",
            className: "k-sans",
            "font-size": 8.8,
            fill: T.inkMuted,
          })
        );
        dlx += U.approxTextWidth(item.lbl, 8.8, false) + 34;
      });
    }

    const barW = Math.min(34, Math.max(10, slotW * 0.42));
    const l2LinePts = [];

    sortedSweep.forEach((d, idx) => {
      const cxBar = mapSwX(idx);
      const lk = logKappas[idx];
      const l2 = lam2s[idx];
      const by = mapLK(lk);
      const bh = Math.max(2, swY + swH - by);
      const warn = !!d.spurious_warning;
      const isActive =
        isDossier && activeRff != null && Number(d.num_rff) === Number(activeRff);
      const barCol = warn ? T.rose : T.amber;
      const dotY = mapL2(l2);

      const xLbl =
        isDossier && sortedSweep.length <= 8
          ? "D=" + d.num_rff + (isActive ? " (active)" : "")
          : String(d.num_rff);

      svg.add(
        ctx.el("rect", {
          x: U.r2(cxBar - barW / 2),
          y: U.r2(by),
          width: U.r2(barW),
          height: U.r2(bh),
          rx: 3,
          fill: barCol,
          "fill-opacity": warn ? 0.45 : isActive ? 0.4 : 0.28,
          stroke: barCol,
          "stroke-opacity": 0.9,
          "stroke-width": warn || isActive ? 1.5 : 1,
        }),
        ctx.text(xLbl, {
          x: U.r2(cxBar),
          y: U.r2(swY + swH + 14),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 9.1,
          "font-weight": warn || isActive ? "700" : "500",
          fill: warn ? T.rose : isActive ? T.inkStrong : T.ink,
        }),
        d.effective_rank != null
          ? ctx.text("r=" + U.fmt(d.effective_rank, 1), {
              x: U.r2(cxBar),
              y: U.r2(swY + swH + 27),
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 8.2,
              fill: T.inkDim,
            })
          : null
      );

      if (isDossier && !warn && d.kappa_w != null) {
        const lblAboveY = by - 6;
        if (lblAboveY > swY + 10 && Math.abs(lblAboveY - dotY) > 16) {
          svg.add(
            ctx.text("κ=" + U.fmt(d.kappa_w, 1), {
              x: U.r2(cxBar),
              y: U.r2(lblAboveY),
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 8.2,
              fill: T.amber,
            })
          );
        }
      }

      if (warn) {
        svg.add(
          ctx.text("SPURIOUS", {
            x: U.r2(cxBar),
            y: U.r2(Math.max(swY + 10, by - 7)),
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": 7.8,
            "font-weight": "700",
            fill: T.rose,
          })
        );
      }

      l2LinePts.push([cxBar, dotY]);
    });

    if (l2LinePts.length >= 2) {
      svg.add(
        ctx.el("path", {
          d: U.polylinePath(l2LinePts),
          fill: "none",
          stroke: T.cyan,
          "stroke-width": 2.2,
        })
      );
    }
    l2LinePts.forEach((pt, idx) => {
      const warn = !!sortedSweep[idx].spurious_warning;
      svg.add(
        ctx.el("circle", {
          cx: U.r2(pt[0]),
          cy: U.r2(pt[1]),
          r: 4,
          fill: warn ? T.rose : T.cyan,
          stroke: T.bg,
          "stroke-width": 1.2,
        })
      );
    });

    svg.add(
      ctx.el("rect", {
        x: U.r2(swX),
        y: U.r2(swY),
        width: U.r2(swW),
        height: U.r2(swH),
        fill: "none",
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
      })
    );
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const width = U.safeNum(cfg.width, 1200);
    const height = U.safeNum(cfg.height, 760);
    const isDossier = String(cfg.density || "").toLowerCase() === "dossier" || height >= 940;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height);

    const meta = (bundle && bundle.meta) || {};
    const cData = (bundle && bundle.lenses && bundle.lenses.conformal) || {};
    const time = U.resolveTime(bundle, st);

    const envRounds = Array.isArray(cData.envelope_rounds) ? cData.envelope_rounds : [];
    const anchorIdx = Math.max(0, Math.floor(U.safeNum(cData.anchor_index, 0)));
    const rawNormDis = Array.isArray(cData.normalized_disagreement)
      ? cData.normalized_disagreement
      : [];
    const normDis =
      envRounds.length && rawNormDis.length > envRounds.length
        ? rawNormDis.slice(anchorIdx)
        : rawNormDis;
    const uncalEnv = Array.isArray(cData.uncalibrated_envelope) ? cData.uncalibrated_envelope : [];
    const cpEnv = Array.isArray(cData.conformal_envelope) ? cData.conformal_envelope : [];
    const medianEnv = Array.isArray(cData.median_envelope) ? cData.median_envelope : [];
    const kappaEnv = Array.isArray(cData.kappa_envelope) ? cData.kappa_envelope : [];
    const deadlines = Array.isArray(cData.deadline_curves) ? cData.deadline_curves : [];
    const sweep = Array.isArray(cData.dictionary_sweep) ? cData.dictionary_sweep : [];

    const rhoHat = cData.rho_hat;
    const isContractive = cData.is_contractive !== false && U.safeNum(rhoHat, 0.9) < 1.0;
    const kappaW = cData.kappa_w;
    const qPlot = cData.q_primary_plot;
    const spurious = !!cData.spurious_warning_nominal;
    const modeLbl = cData.calibration_mode || "split_cp";
    const deltaVal = cData.delta != null ? cData.delta : 0.1;
    const nCal = U.safeNum(cData.n_calibration, 0);

    svg.add(
      U.drawHeader(
        ctx,
        width,
        "Conformal Koopman Certification & Conditioning",
        (meta.title ? meta.title + " · " : "") +
          "Distribution-free Split CP decay envelope, Corollary 1 deadlines & §IV-4 RFF conditioning (arXiv:2610.28285)",
        [
          { label: "ρ̂", value: U.fmt(rhoHat, 3), color: isContractive ? T.emerald : T.rose },
          { label: "q(1-δ)", value: U.fmt(qPlot, 2), color: T.cyan },
          { label: "κ(W)", value: U.fmtCompact(kappaW), color: spurious ? T.rose : T.amber },
          {
            label: spurious ? "COND" : "MODE",
            value: spurious ? "SPURIOUS" : U.trunc(modeLbl, 12),
            color: spurious ? T.rose : T.violet,
          },
        ]
      )
    );

    if (!normDis.length && !cpEnv.length && !deadlines.length && !sweep.length) {
      svg.add(
        U.drawEmptyState(
          ctx,
          24,
          78,
          width - 48,
          height - 102,
          "No conformal certification telemetry available"
        )
      );
      return svg;
    }

    const padX = 24;
    const topY = 74;
    const bottomPad = 20;
    const gap = 14;
    const totalW = width - padX * 2;
    const bodyH = height - topY - bottomPad;

    const covUncal =
      cData.empirical_coverage_uncalibrated != null
        ? Math.round(U.safeNum(cData.empirical_coverage_uncalibrated, 0) * 100) + "%"
        : "—";
    const covCp =
      cData.empirical_coverage_conformal != null
        ? Math.round(U.safeNum(cData.empirical_coverage_conformal, 0) * 100) + "%"
        : "—";
    const covKappa =
      cData.empirical_coverage_kappa != null
        ? Math.round(U.safeNum(cData.empirical_coverage_kappa, 0) * 100) + "%"
        : "—";

    const validDeadlines = deadlines.filter(
      (d) =>
        d &&
        Number.isFinite(Number(d.epsilon)) &&
        Number(d.epsilon) > 0 &&
        (Number.isFinite(Number(d.t_conformal_plot)) || Number.isFinite(Number(d.t_uncalibrated)))
    );

    const panelAData = {
      envRounds,
      normDis,
      uncalEnv,
      cpEnv,
      medianEnv,
      kappaEnv,
      deltaVal,
      nCal,
      covUncal,
      covCp,
      covKappa,
      qMedian: cData.q_median,
    };

    const panelBData = {
      isContractive,
      validDeadlines,
      rhoHat,
      qPlot,
      kappaW,
      burnIn: cData.burn_in,
    };

    const panelSweepData = {
      sweep,
      spurious,
      kappaW,
      activeRff: cData.num_rff,
    };

    if (!isDossier) {
      const topH = Math.round(bodyH * 0.6);
      const botH = bodyH - topH - gap;
      const leftW = Math.round((totalW - gap) * 0.56);
      const rightW = totalW - gap - leftW;
      const leftX = padX;
      const rightX = leftX + leftW + gap;
      const botY = topY + topH + gap;

      drawPanelA(ctx, svg, { x: leftX, y: topY, w: leftW, h: topH }, panelAData, time);
      drawPanelBCompact(ctx, svg, { x: rightX, y: topY, w: rightW, h: topH }, panelBData);
      drawPanelSweep(ctx, svg, { x: padX, y: botY, w: totalW, h: botH }, panelSweepData, false);
      return svg;
    }

    const availH = bodyH - gap * 2;
    const row1H = Math.round(availH * 0.365);
    const row2H = Math.round(availH * 0.355);
    const row3H = availH - row1H - row2H;
    const row1Y = topY;
    const row2Y = row1Y + row1H + gap;
    const row3Y = row2Y + row2H + gap;

    const leftW = Math.round((totalW - gap) * 0.53);
    const rightW = totalW - gap - leftW;
    const leftX = padX;
    const rightX = leftX + leftW + gap;

    drawPanelA(ctx, svg, { x: leftX, y: row1Y, w: leftW, h: row1H }, panelAData, time);
    drawPanelBDossier(ctx, svg, { x: rightX, y: row1Y, w: rightW, h: row1H }, panelBData);
    drawPanelCDossier(ctx, svg, { x: padX, y: row2Y, w: totalW, h: row2H }, {
      cData,
      qPlot,
      kappaW,
    });
    drawPanelSweep(ctx, svg, { x: padX, y: row3Y, w: totalW, h: row3H }, panelSweepData, true);

    return svg;
  }

  return { render };
});
