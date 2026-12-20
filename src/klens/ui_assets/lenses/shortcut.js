(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.shortcut = mod;
  root.KLensLensShortcut = mod;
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

  function fmtRound(val, fallbackIdx) {
    if (val == null) return "R" + (fallbackIdx + 1);
    const s = String(val).trim();
    if (!s) return "R" + (fallbackIdx + 1);
    return /^[0-9]+$/.test(s) ? "R" + s : s;
  }

  function formatTcert(tCert, lam2) {
    if (lam2 != null && Number.isFinite(Number(lam2)) && Number(lam2) >= 0.999) return "uncert";
    if (tCert == null || !Number.isFinite(Number(tCert)) || Number(tCert) >= 999) return "uncert";
    if (Number(tCert) <= 0) return "—";
    return Math.round(Number(tCert)) + "r";
  }

  function formatConfPct(wfConf) {
    if (wfConf == null || !Number.isFinite(Number(wfConf))) return "—";
    return Math.round(U.clamp(Number(wfConf), 0, 1) * 100) + "%";
  }

  function lambdaColor(lam2, T) {
    if (lam2 == null || !Number.isFinite(Number(lam2))) return T.inkMuted;
    const v = Number(lam2);
    if (v >= 1.0) return T.terracotta;
    if (v >= 0.85) return T.ochre;
    return T.viridian;
  }

  function spreadVerticalLabels(entries, minY, maxY, minGap) {
    if (!entries.length) return [];
    const sorted = entries
      .slice()
      .sort((a, b) => a.yRaw - b.yRaw)
      .map((e) => Object.assign({}, e, { yPos: U.clamp(e.yRaw, minY, maxY) }));
    const maxPossibleGap =
      sorted.length > 1 ? Math.min(minGap, (maxY - minY) / (sorted.length - 1)) : minGap;
    const gap = Math.max(12, maxPossibleGap);
    for (let pass = 0; pass < 8; pass++) {
      for (let i = 1; i < sorted.length; i++) {
        if (sorted[i].yPos - sorted[i - 1].yPos < gap) {
          sorted[i].yPos = sorted[i - 1].yPos + gap;
        }
      }
      if (sorted[sorted.length - 1].yPos > maxY) {
        sorted[sorted.length - 1].yPos = maxY;
      }
      for (let i = sorted.length - 2; i >= 0; i--) {
        if (sorted[i + 1].yPos - sorted[i].yPos < gap) {
          sorted[i].yPos = sorted[i + 1].yPos - gap;
        }
      }
      if (sorted[0].yPos < minY) {
        sorted[0].yPos = minY;
      }
    }
    return sorted;
  }

  function prepareShortcutData(bundle, state) {
    const T = Svg.THEME;
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const sc = (b.lenses && b.lenses.shortcut) || {};
    const rigor = (b.lenses && b.lenses.rigor) || {};
    const summary = meta.summary || {};
    const time = U.resolveTime(b, st);

    const selectRound =
      typeof st.onSelectRound === "function"
        ? st.onSelectRound
        : typeof st.onSeekRound === "function"
          ? st.onSeekRound
          : null;

    const baseNorms = Array.isArray(sc.base_norms)
      ? sc.base_norms.map((v) => U.safeNum(v, 0))
      : [];
    const shortNorms = Array.isArray(sc.short_norms)
      ? sc.short_norms.map((v) => U.safeNum(v, 0))
      : [];
    const rounds =
      Array.isArray(sc.rounds) && sc.rounds.length
        ? sc.rounds
        : baseNorms.map((_, i) => i + 1);
    const nR = Math.max(rounds.length, baseNorms.length, shortNorms.length);
    const shortcutIdx = nR > 0 ? U.clamp(U.safeNum(sc.shortcut_idx, 0), 0, nR - 1) : 0;
    const shortcutRound =
      sc.shortcut_round != null ? sc.shortcut_round : rounds[shortcutIdx] || shortcutIdx + 1;
    const blendAlpha = U.safeNum(sc.blend_alpha, 0.35);
    const baseL2 = sc.base_lambda_2 != null ? U.safeNum(sc.base_lambda_2, 0) : null;
    const shortL2 = sc.short_lambda_2 != null ? U.safeNum(sc.short_lambda_2, 0) : null;
    const baseTcert = sc.base_t_cert != null ? U.safeNum(sc.base_t_cert, 0) : null;
    const shortTcert = sc.short_t_cert != null ? U.safeNum(sc.short_t_cert, 0) : null;
    const reductionPct = U.safeNum(sc.terminal_reduction_pct, 0);

    const wfConfRaw =
      rigor.walk_forward_confidence != null
        ? rigor.walk_forward_confidence
        : summary.final_walk_forward_confidence;
    const wfConf = wfConfRaw != null && Number.isFinite(Number(wfConfRaw)) ? Number(wfConfRaw) : null;
    const wfConfPct = formatConfPct(wfConf);

    const rawSweep = Array.isArray(sc.sweep) ? sc.sweep : [];
    const sweepSorted = rawSweep
      .filter((s) => s && Array.isArray(s.short_norms))
      .map((s) => {
        const a = U.safeNum(s.alpha, 0);
        const isPrimary = Math.abs(a - blendAlpha) < 0.02;
        const isMild = a < blendAlpha - 0.02;
        return {
          alpha: a,
          isPrimary,
          isMild,
          label: isPrimary
            ? "Primary (α=" + a.toFixed(2) + ")"
            : isMild
              ? "Mild (α=" + a.toFixed(2) + ")"
              : "Strong (α=" + a.toFixed(2) + ")",
          fullLabel: isPrimary
            ? "Primary Counterfactual (α = " + a.toFixed(2) + ")"
            : isMild
              ? "Mild Blending (α = " + a.toFixed(2) + ")"
              : "Strong Blending (α = " + a.toFixed(2) + ")",
          color: isPrimary ? T.viridian : isMild ? T.indigo : T.ochre,
          dashed: !isPrimary,
          lambda2: U.safeNum(s.short_lambda_2, 0),
          tCert: U.safeNum(s.short_t_cert, 0),
          norms: s.short_norms.map((v) => U.safeNum(v, 0)),
          reductionPct: U.safeNum(s.terminal_reduction_pct, 0),
        };
      })
      .sort((a, b) => a.alpha - b.alpha);

    const hasPrimaryInSweep = sweepSorted.some((s) => s.isPrimary);
    if (!hasPrimaryInSweep && shortNorms.length) {
      sweepSorted.push({
        alpha: blendAlpha,
        isPrimary: true,
        isMild: false,
        label: "Primary (α=" + blendAlpha.toFixed(2) + ")",
        fullLabel: "Primary Counterfactual (α = " + blendAlpha.toFixed(2) + ")",
        color: T.viridian,
        dashed: false,
        lambda2: shortL2 != null ? shortL2 : 0,
        tCert: shortTcert != null ? shortTcert : 0,
        norms: shortNorms,
        reductionPct,
      });
      sweepSorted.sort((a, b) => a.alpha - b.alpha);
    }

    const tableRows = [];
    if (baseNorms.length) {
      tableRows.push({
        alpha: 0,
        isObserved: true,
        isPrimary: false,
        fullLabel: "Observed Baseline (α = 0.00)",
        shortLabel: "Observed (α=0.00)",
        color: T.terracotta,
        dashed: false,
        lambda2: baseL2,
        tCert: baseTcert,
        terminalNorm: baseNorms[baseNorms.length - 1],
        reductionPct: 0,
      });
    }
    for (let i = 0; i < sweepSorted.length; i++) {
      const s = sweepSorted[i];
      tableRows.push({
        alpha: s.alpha,
        isObserved: false,
        isPrimary: s.isPrimary,
        fullLabel: s.fullLabel,
        shortLabel: s.label,
        color: s.color,
        dashed: s.dashed,
        lambda2: s.lambda2,
        tCert: s.tCert,
        terminalNorm: s.norms.length ? s.norms[s.norms.length - 1] : 0,
        reductionPct: s.reductionPct,
      });
    }

    return {
      bundle: b,
      meta,
      rounds,
      nR,
      shortcutIdx,
      shortcutRound,
      blendAlpha,
      baseL2,
      shortL2,
      baseTcert,
      shortTcert,
      baseNorms,
      shortNorms,
      reductionPct,
      wfConf,
      wfConfPct,
      sweep: sweepSorted,
      tableRows,
      time,
      selectRound,
    };
  }

  function renderTrajectoriesPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || prepareShortcutData(bundle, state);
    const w = Math.max(320, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 1120));
    const h = Math.max(200, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 440));
    const padX = cfg.inBroadsheet ? 0 : 14;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(240, w - padX * 2);
    const innerH = Math.max(170, h - padY * 2);
    const isPaper = T.name === "paper";

    if (data.baseNorms.length < 2 || data.shortNorms.length < 2) {
      panel.mountFrame("sc-empty:" + T.name + ":" + U.r2(w) + "x" + U.r2(h), (frame) => {
        Glyphs.drawWarmupVeil(frame, innerX + 8, padY + 8, innerW - 16, innerH - 16, {
          phase: "INSUFFICIENT ROUNDS",
          title: "Counterfactual centroid blending requires T ≥ 2 rounds",
          roundsNeeded: "Observed rounds: " + data.baseNorms.length,
        });
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const leftMargin = 54;
    const rightMargin = Math.min(188, Math.max(146, Math.round(innerW * 0.175)));
    const topMargin = 26;
    const botMargin = 34;
    const px0 = innerX + leftMargin;
    const py0 = padY + topMargin;
    const pw = Math.max(140, innerW - leftMargin - rightMargin);
    const ph = Math.max(100, innerH - topMargin - botMargin);

    const allVals = data.baseNorms.concat(data.shortNorms);
    for (let i = 0; i < data.sweep.length; i++) {
      for (let j = 0; j < data.sweep[i].norms.length; j++) {
        allVals.push(data.sweep[i].norms[j]);
      }
    }
    const yMin = 0;
    const yMax = Math.max(0.5, ...allVals) * 1.15;
    const nPts = data.baseNorms.length;
    const rx = (i) => (nPts === 1 ? px0 + pw / 2 : px0 + (i / (nPts - 1)) * pw);
    const ry = (v) => py0 + ph - ((U.clamp(v, yMin, yMax) - yMin) / (yMax - yMin || 1)) * ph;

    const frameSig = [
      "sc-traj",
      T.name,
      U.r2(w),
      U.r2(h),
      nPts,
      data.shortcutIdx,
      U.r2(yMax),
    ].join("|");

    panel.mountFrame(frameSig, (frame) => {
      const onsetX = rx(data.shortcutIdx);
      el(frame, "rect", {
        x: U.r2(px0),
        y: U.r2(py0),
        width: U.r2(pw),
        height: U.r2(ph),
        fill: T.strata,
      });
      el(frame, "rect", {
        x: U.r2(onsetX),
        y: U.r2(py0),
        width: U.r2(Math.max(0, px0 + pw - onsetX)),
        height: U.r2(ph),
        fill: T.indigoSoft,
        "fill-opacity": isPaper ? 0.34 : 0.22,
      });

      const yTicks = U.niceTicks(yMin, yMax, 5);
      for (let i = 0; i < yTicks.length; i++) {
        const tv = yTicks[i];
        const gy = ry(tv);
        if (gy < py0 - 1 || gy > py0 + ph + 1) continue;
        el(frame, "line", {
          x1: U.r2(px0),
          y1: U.r2(gy),
          x2: U.r2(px0 + pw),
          y2: U.r2(gy),
          stroke: T.ruleSoft,
          "stroke-width": 0.7,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(px0 - 8),
            y: U.r2(gy + 3),
            "text-anchor": "end",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 8.2,
          },
          U.fmt(tv, 2)
        );
      }

      const xTickIdx = U.sampleIndices(nPts, Math.min(12, nPts), [data.shortcutIdx, data.time.nowIdx]);
      for (let i = 0; i < xTickIdx.length; i++) {
        const ti = xTickIdx[i];
        const gx = rx(ti);
        el(frame, "line", {
          x1: U.r2(gx),
          y1: U.r2(py0),
          x2: U.r2(gx),
          y2: U.r2(py0 + ph),
          stroke: T.ruleSoft,
          "stroke-width": 0.6,
        });
        const isOnset = ti === data.shortcutIdx;
        const isNow = ti === data.time.nowIdx;
        const tAttrs = {
          x: U.r2(gx),
          y: U.r2(py0 + ph + 15),
          "text-anchor": "middle",
          fill: isOnset ? T.indigo : isNow ? T.inkStrong : T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.3,
          "font-weight": isOnset || isNow ? 700 : 500,
        };
        if (data.selectRound) {
          tAttrs.className = "k-hit";
          tAttrs.onClick = () => data.selectRound(ti);
        }
        el(frame, "text", tAttrs, fmtRound(data.rounds[ti], ti));
      }

      el(frame, "line", {
        x1: U.r2(px0),
        y1: U.r2(py0 + ph),
        x2: U.r2(px0 + pw),
        y2: U.r2(py0 + ph),
        stroke: T.inkMuted,
        "stroke-width": 0.85,
      });
      el(frame, "line", {
        x1: U.r2(px0),
        y1: U.r2(py0),
        x2: U.r2(px0),
        y2: U.r2(py0 + ph),
        stroke: T.inkMuted,
        "stroke-width": 0.85,
      });
      el(frame, "rect", {
        x: U.r2(px0),
        y: U.r2(py0),
        width: U.r2(pw),
        height: U.r2(ph),
        fill: "none",
        stroke: T.rule,
        "stroke-width": 0.75,
      });

      el(
        frame,
        "text",
        {
          x: U.r2(innerX + 12),
          y: U.r2(py0 + ph / 2),
          "text-anchor": "middle",
          transform: "rotate(-90 " + U.r2(innerX + 12) + " " + U.r2(py0 + ph / 2) + ")",
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.2,
          "font-weight": 700,
          "letter-spacing": "0.06em",
        },
        "DISAGREEMENT NORM ‖Δ(t)‖₂"
      );

      el(
        frame,
        "text",
        {
          x: U.r2(px0),
          y: U.r2(py0 - 10),
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.0,
          "font-weight": 700,
          "letter-spacing": "0.06em",
        },
        "OBSERVED BASELINE vs. SIMULATED CENTROID-BLENDING SWEEP"
      );
      el(
        frame,
        "text",
        {
          x: U.r2(px0 + pw),
          y: U.r2(py0 - 10),
          "text-anchor": "end",
          fill: T.viridian,
          "font-family": T.fontMono,
          "font-size": 8.0,
          "font-weight": 700,
        },
        "SHADED AREA = ACCELERATED CONVERGENCE GAIN (α = " + data.blendAlpha.toFixed(2) + ")"
      );

      el(
        frame,
        "text",
        {
          x: U.r2(px0 + pw / 2),
          y: U.r2(py0 + ph + 28),
          "text-anchor": "middle",
          fill: T.inkFaint,
          "font-family": T.fontMono,
          "font-size": 7.9,
        },
        "DELIBERATION ROUND (CLICK ROUND TICK TO SCRUB)"
      );
    });

    panel.clearInk();
    const activeIds = [];

    panel.appendInk("shortcut-curves", (slot) => {
      const onsetX = rx(data.shortcutIdx);
      const fillStart = Math.max(0, data.shortcutIdx - 1);
      if (fillStart < nPts - 1) {
        const polyPts = [];
        for (let i = fillStart; i < nPts; i++) {
          polyPts.push([rx(i), ry(data.baseNorms[i])]);
        }
        for (let i = nPts - 1; i >= fillStart; i--) {
          polyPts.push([rx(i), ry(data.shortNorms[i])]);
        }
        el(slot, "path", {
          d: U.polylinePath(polyPts) + " Z",
          fill: T.viridian,
          "fill-opacity": isPaper ? 0.11 : 0.16,
          stroke: "none",
        });
      }

      el(slot, "line", {
        x1: U.r2(onsetX),
        y1: U.r2(py0),
        x2: U.r2(onsetX),
        y2: U.r2(py0 + ph),
        stroke: T.indigo,
        "stroke-width": 1.35,
        "stroke-dasharray": "4.5 3",
      });

      const onsetLbl = "Simulated Blending Onset · " + fmtRound(data.shortcutRound, data.shortcutIdx);
      const onsetW = Math.ceil(U.approxTextWidth(onsetLbl, 8.0, true) + 12);
      const onsetBoxX = U.clamp(onsetX - onsetW / 2, px0 + 6, px0 + pw - onsetW - 6);
      const onsetBoxY = py0 + 6;
      el(slot, "rect", {
        x: U.r2(onsetBoxX),
        y: U.r2(onsetBoxY),
        width: U.r2(onsetW),
        height: 17,
        rx: 2,
        fill: T.paper,
        "fill-opacity": 0.94,
        stroke: T.indigo,
        "stroke-opacity": 0.72,
        "stroke-width": 0.85,
      });
      el(
        slot,
        "text",
        {
          x: U.r2(onsetBoxX + onsetW / 2),
          y: U.r2(onsetBoxY + 8.5),
          dy: "0.34em",
          "text-anchor": "middle",
          fill: T.indigo,
          "font-family": T.fontMono,
          "font-size": 8.0,
          "font-weight": 700,
        },
        onsetLbl
      );

      if (data.time.nowIdx < nPts - 1 && data.time.nowIdx !== data.shortcutIdx) {
        const nx = rx(data.time.nowIdx);
        el(slot, "line", {
          x1: U.r2(nx),
          y1: U.r2(py0),
          x2: U.r2(nx),
          y2: U.r2(py0 + ph),
          stroke: T.ochre,
          "stroke-opacity": 0.55,
          "stroke-width": 1.0,
          "stroke-dasharray": "2.5 2.5",
        });
      }

      for (let s = 0; s < data.sweep.length; s++) {
        const sw = data.sweep[s];
        if (sw.isPrimary) continue;
        const pts = sw.norms.map((v, i) => [rx(i), ry(v)]);
        el(slot, "path", {
          d: U.polylinePath(pts),
          fill: "none",
          stroke: sw.color,
          "stroke-width": 1.55,
          "stroke-opacity": 0.76,
          "stroke-dasharray": "5.5 3.5",
          "stroke-linejoin": "round",
        });
        for (let i = data.shortcutIdx; i < pts.length; i++) {
          el(slot, "circle", {
            cx: U.r2(pts[i][0]),
            cy: U.r2(pts[i][1]),
            r: 2.3,
            fill: sw.color,
            "fill-opacity": 0.82,
          });
        }
      }

      const basePts = data.baseNorms.map((v, i) => [rx(i), ry(v)]);
      const shortPts = data.shortNorms.map((v, i) => [rx(i), ry(v)]);

      el(slot, "path", {
        d: U.polylinePath(basePts),
        fill: "none",
        stroke: T.terracotta,
        "stroke-width": 2.45,
        "stroke-linejoin": "round",
        "stroke-linecap": "round",
      });

      el(slot, "path", {
        d: U.polylinePath(shortPts),
        fill: "none",
        stroke: T.viridian,
        "stroke-width": 2.45,
        "stroke-linejoin": "round",
        "stroke-linecap": "round",
      });

      const endX = rx(nPts - 1);
      const endBaseY = ry(data.baseNorms[nPts - 1]);
      const endShortY = ry(data.shortNorms[nPts - 1]);
      if (Math.abs(endShortY - endBaseY) >= 44) {
        const mildCurve = data.sweep.find((s) => s.isMild && s.norms.length === nPts);
        const endMildY = mildCurve ? ry(mildCurve.norms[nPts - 1]) : null;
        let midGapY = (endBaseY + endShortY) / 2;
        if (endMildY != null && endMildY > endBaseY + 12 && endMildY < endShortY - 12) {
          const upperSpan = endMildY - endBaseY;
          const lowerSpan = endShortY - endMildY;
          midGapY = upperSpan >= lowerSpan ? (endBaseY + endMildY) / 2 : (endMildY + endShortY) / 2;
        }
        const brX = endX - 10;
        el(slot, "line", {
          x1: U.r2(brX),
          y1: U.r2(endBaseY + 6),
          x2: U.r2(brX),
          y2: U.r2(endShortY - 6),
          stroke: T.viridian,
          "stroke-width": 1.15,
          "stroke-opacity": 0.72,
        });
        const redLbl = "−" + U.fmt(data.reductionPct, 1) + "%";
        const redW = Math.ceil(U.approxTextWidth(redLbl, 8.4, true) + 10);
        el(slot, "rect", {
          x: U.r2(brX - redW - 6),
          y: U.r2(midGapY - 8.5),
          width: U.r2(redW),
          height: 17,
          rx: 2,
          fill: T.paper,
          "fill-opacity": 0.94,
          stroke: T.viridian,
          "stroke-opacity": 0.75,
          "stroke-width": 0.85,
        });
        el(
          slot,
          "text",
          {
            x: U.r2(brX - redW / 2 - 6),
            y: U.r2(midGapY),
            dy: "0.34em",
            "text-anchor": "middle",
            fill: T.viridian,
            "font-family": T.fontMono,
            "font-size": 8.4,
            "font-weight": 700,
          },
          redLbl
        );
      }

      const rightLabels = [
        {
          id: "obs",
          yRaw: endBaseY,
          color: T.terracotta,
          bold: true,
          dashed: false,
          text: "Observed (α=0.00)",
          val: U.fmt(data.baseNorms[nPts - 1], 2),
        },
      ];
      for (let s = 0; s < data.sweep.length; s++) {
        const sw = data.sweep[s];
        if (!sw.norms.length) continue;
        const termVal = sw.norms[sw.norms.length - 1];
        rightLabels.push({
          id: "a-" + sw.alpha,
          yRaw: ry(termVal),
          color: sw.color,
          bold: sw.isPrimary,
          dashed: sw.dashed,
          text: sw.label,
          val: U.fmt(termVal, 2),
        });
      }

      const spread = spreadVerticalLabels(rightLabels, py0 + 10, py0 + ph - 10, 20);
      const lblStartX = px0 + pw + 18;
      const lblMaxW = Math.max(80, innerX + innerW - lblStartX);
      for (let i = 0; i < spread.length; i++) {
        const it = spread[i];
        el(slot, "path", {
          d:
            "M " +
            U.r2(endX + 4) +
            " " +
            U.r2(it.yRaw) +
            " L " +
            U.r2(px0 + pw + 10) +
            " " +
            U.r2(it.yPos) +
            " L " +
            U.r2(lblStartX - 3) +
            " " +
            U.r2(it.yPos),
          fill: "none",
          stroke: it.color,
          "stroke-opacity": it.bold ? 0.8 : 0.55,
          "stroke-width": it.bold ? 1.0 : 0.8,
        });
        el(slot, "line", {
          x1: U.r2(lblStartX),
          y1: U.r2(it.yPos),
          x2: U.r2(lblStartX + 12),
          y2: U.r2(it.yPos),
          stroke: it.color,
          "stroke-width": it.bold ? 2.2 : 1.5,
          "stroke-dasharray": it.dashed ? "3 2" : null,
        });
        el(
          slot,
          "text",
          {
            x: U.r2(lblStartX + 16),
            y: U.r2(it.yPos),
            dy: "0.34em",
            fill: it.color,
            "font-family": T.fontSans,
            "font-size": it.bold ? 8.9 : 8.4,
            "font-weight": it.bold ? 700 : 600,
          },
          U.trunc(it.text, Math.max(12, Math.floor((lblMaxW - 46) / 4.9)))
        );
        el(
          slot,
          "text",
          {
            x: U.r2(innerX + innerW - 2),
            y: U.r2(it.yPos),
            dy: "0.34em",
            "text-anchor": "end",
            fill: it.color,
            "font-family": T.fontMono,
            "font-size": 8.4,
            "font-weight": 700,
          },
          it.val
        );
      }
    });

    for (let i = 0; i < nPts; i++) {
      const bx = rx(i);
      const by = ry(data.baseNorms[i]);
      const sy = ry(data.shortNorms[i]);
      const eidB = "base:" + i;
      const eidS = "short:" + i;
      activeIds.push(eidB, eidS);
      const isOnset = i === data.shortcutIdx;

      panel.syncEntity(eidB, { x: bx, y: by, contentKey: T.name + ":" + (isOnset ? 1 : 0) }, (g) => {
        const attrs = {
          cx: 0,
          cy: 0,
          r: isOnset ? 4.4 : 3.6,
          fill: T.terracotta,
          stroke: T.strata,
          "stroke-width": 1.1,
        };
        if (data.selectRound) {
          attrs.className = "k-hit";
          attrs.onClick = () => data.selectRound(i);
        }
        el(g, "circle", attrs);
      });

      panel.syncEntity(eidS, { x: bx, y: sy, contentKey: T.name + ":" + (isOnset ? 1 : 0) }, (g) => {
        const sz = isOnset ? 6.6 : 5.6;
        const attrs = {
          x: U.r2(-sz / 2),
          y: U.r2(-sz / 2),
          width: U.r2(sz),
          height: U.r2(sz),
          fill: T.viridian,
          stroke: T.strata,
          "stroke-width": 1.0,
        };
        if (data.selectRound) {
          attrs.className = "k-hit";
          attrs.onClick = () => data.selectRound(i);
        }
        el(g, "rect", attrs);
      });
    }

    panel.pruneEntities(activeIds);
  }

  function renderAlphaSensitivityPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || prepareShortcutData(bundle, state);
    const w = Math.max(320, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 1120));
    const h = Math.max(180, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 340));
    const padX = cfg.inBroadsheet ? 0 : 14;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(260, w - padX * 2);
    const innerH = Math.max(150, h - padY * 2);
    const isPaper = T.name === "paper";
    const isCompact = innerH < 240;

    panel.mountFrame("sc-sens:" + T.name + ":" + U.r2(w) + "x" + U.r2(h), (frame) => {
      if (!data.tableRows.length) {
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
          "No alpha sensitivity sweep available"
        );
      }
    });

    panel.clearInk();
    panel.pruneEntities([]);
    if (!data.tableRows.length) return;

    panel.appendInk("alpha-table", (slot) => {
      const noteH = isCompact ? 50 : 62;
      const tblTop = padY + 4;
      const tblH = Math.max(105, innerH - noteH - 14);
      const headerH = isCompact ? 22 : 26;
      const rows = data.tableRows;
      const rowH = (tblH - headerH - 2) / Math.max(1, rows.length);

      const c1X = innerX;
      const c2X = innerX + Math.round(innerW * 0.34);
      const c3X = innerX + Math.round(innerW * 0.47);
      const c4X = innerX + Math.round(innerW * 0.65);
      const c5X = innerX + Math.round(innerW * 0.77);
      const c5W = innerX + innerW - c5X;

      el(slot, "line", {
        x1: U.r2(innerX),
        y1: U.r2(tblTop),
        x2: U.r2(innerX + innerW),
        y2: U.r2(tblTop),
        stroke: T.ruleHeavy,
        "stroke-width": 1.2,
      });

      const hY = tblTop + headerH * 0.62;
      const headers = [
        { x: c1X + 4, text: "COUNTERFACTUAL REGIME & BLEND α", anchor: "start" },
        { x: c2X, text: "SPECTRAL |λ₂|", anchor: "start" },
        { x: c3X, text: "T_CERT · WF FIT CONF", anchor: "start" },
        { x: c4X, text: "TERMINAL ‖Δ‖₂", anchor: "start" },
        { x: innerX + innerW - 2, text: "% DISAGREEMENT REDUCTION", anchor: "end" },
      ];
      for (let i = 0; i < headers.length; i++) {
        el(
          slot,
          "text",
          {
            x: U.r2(headers[i].x),
            y: U.r2(hY),
            "text-anchor": headers[i].anchor,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.0,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          headers[i].text
        );
      }

      el(slot, "line", {
        x1: U.r2(innerX),
        y1: U.r2(tblTop + headerH),
        x2: U.r2(innerX + innerW),
        y2: U.r2(tblTop + headerH),
        stroke: T.rule,
        "stroke-width": 0.9,
      });

      for (let i = 0; i < rows.length; i++) {
        const r = rows[i];
        const ry = tblTop + headerH + i * rowH;
        const cyRow = ry + rowH / 2;

        if (r.isPrimary) {
          el(slot, "rect", {
            x: U.r2(innerX),
            y: U.r2(ry + 1),
            width: U.r2(innerW),
            height: U.r2(Math.max(4, rowH - 2)),
            fill: T.viridianSoft,
            "fill-opacity": isPaper ? 0.72 : 0.45,
          });
          el(slot, "line", {
            x1: U.r2(innerX),
            y1: U.r2(ry + 1),
            x2: U.r2(innerX),
            y2: U.r2(ry + rowH - 1),
            stroke: T.viridian,
            "stroke-width": 2.4,
          });
        }

        if (i > 0) {
          el(slot, "line", {
            x1: U.r2(innerX),
            y1: U.r2(ry),
            x2: U.r2(innerX + innerW),
            y2: U.r2(ry),
            stroke: T.ruleSoft,
            "stroke-width": 0.7,
          });
        }

        const swX = c1X + 10;
        el(slot, "line", {
          x1: U.r2(swX),
          y1: U.r2(cyRow),
          x2: U.r2(swX + 20),
          y2: U.r2(cyRow),
          stroke: r.color,
          "stroke-width": r.isObserved || r.isPrimary ? 2.4 : 1.7,
          "stroke-dasharray": r.dashed ? "4 2.5" : null,
        });
        if (r.isObserved) {
          el(slot, "circle", { cx: U.r2(swX + 10), cy: U.r2(cyRow), r: 3.1, fill: r.color });
        } else if (r.isPrimary) {
          el(slot, "rect", {
            x: U.r2(swX + 7.2),
            y: U.r2(cyRow - 2.8),
            width: 5.6,
            height: 5.6,
            fill: r.color,
          });
        }

        el(
          slot,
          "text",
          {
            x: U.r2(swX + 28),
            y: U.r2(cyRow),
            dy: "0.34em",
            fill: r.isPrimary || r.isObserved ? T.inkStrong : T.ink,
            "font-family": T.fontSans,
            "font-size": isCompact ? 9.6 : 10.4,
            "font-weight": r.isPrimary || r.isObserved ? 700 : 600,
          },
          r.fullLabel
        );

        const l2Col = lambdaColor(r.lambda2, T);
        el(
          slot,
          "text",
          {
            x: U.r2(c2X),
            y: U.r2(cyRow),
            dy: "0.34em",
            fill: l2Col,
            "font-family": T.fontMono,
            "font-size": isCompact ? 9.6 : 10.4,
            "font-weight": 700,
          },
          r.lambda2 != null ? U.fmt(r.lambda2, 3) : "—"
        );

        const tcStr = formatTcert(r.tCert, r.lambda2);
        el(
          slot,
          "text",
          {
            x: U.r2(c3X),
            y: U.r2(cyRow),
            dy: "0.34em",
            fill: tcStr === "uncert" ? T.terracotta : T.inkStrong,
            "font-family": T.fontMono,
            "font-size": isCompact ? 9.2 : 9.9,
            "font-weight": 600,
          },
          tcStr + " · WF " + data.wfConfPct
        );

        el(
          slot,
          "text",
          {
            x: U.r2(c4X),
            y: U.r2(cyRow),
            dy: "0.34em",
            fill: T.ink,
            "font-family": T.fontMono,
            "font-size": isCompact ? 9.4 : 10.0,
            "font-weight": 600,
          },
          U.fmt(r.terminalNorm, 3)
        );

        const pct = U.clamp(U.safeNum(r.reductionPct, 0), 0, 100);
        const valTextW = 54;
        const barTrackW = Math.max(48, c5W - valTextW - 10);
        const barH = isCompact ? 7 : 9;
        el(slot, "rect", {
          x: U.r2(c5X),
          y: U.r2(cyRow - barH / 2),
          width: U.r2(barTrackW),
          height: barH,
          fill: T.ruleSoft,
        });
        if (pct > 0.2) {
          el(slot, "rect", {
            x: U.r2(c5X),
            y: U.r2(cyRow - barH / 2),
            width: U.r2((barTrackW * pct) / 100),
            height: barH,
            fill: r.color,
            "fill-opacity": r.isPrimary ? 0.92 : 0.78,
          });
        }
        el(
          slot,
          "text",
          {
            x: U.r2(innerX + innerW - 2),
            y: U.r2(cyRow),
            dy: "0.34em",
            "text-anchor": "end",
            fill: r.isObserved ? T.inkMuted : r.color,
            "font-family": T.fontMono,
            "font-size": isCompact ? 9.6 : 10.3,
            "font-weight": 700,
          },
          r.isObserved ? "0.0%" : "−" + U.fmt(pct, 1) + "%"
        );
      }

      const tblBottom = tblTop + headerH + rows.length * rowH;
      el(slot, "line", {
        x1: U.r2(innerX),
        y1: U.r2(tblBottom),
        x2: U.r2(innerX + innerW),
        y2: U.r2(tblBottom),
        stroke: T.rule,
        "stroke-width": 0.9,
      });

      const noteY = tblBottom + (isCompact ? 8 : 14);
      const noteActualH = Math.max(40, padY + innerH - noteY - 4);
      el(slot, "rect", {
        x: U.r2(innerX),
        y: U.r2(noteY),
        width: U.r2(innerW),
        height: U.r2(noteActualH),
        fill: T.strataWarm,
        "fill-opacity": isPaper ? 0.65 : 0.55,
      });
      el(slot, "line", {
        x1: U.r2(innerX),
        y1: U.r2(noteY),
        x2: U.r2(innerX),
        y2: U.r2(noteY + noteActualH),
        stroke: T.indigo,
        "stroke-width": 2.4,
      });
      el(slot, "line", {
        x1: U.r2(innerX),
        y1: U.r2(noteY),
        x2: U.r2(innerX + innerW),
        y2: U.r2(noteY),
        stroke: T.rule,
        "stroke-width": 0.7,
      });
      el(
        slot,
        "text",
        {
          x: U.r2(innerX + 12),
          y: U.r2(noteY + (isCompact ? 14 : 17)),
          fill: T.indigo,
          "font-family": T.fontMono,
          "font-size": 8.0,
          "font-weight": 700,
          "letter-spacing": "0.09em",
        },
        "ADR-001 EPISTEMIC NOTE · COUNTERFACTUAL SIMULATION BOUNDARY"
      );
      el(
        slot,
        "text",
        {
          x: U.r2(innerX + 12),
          y: U.r2(noteY + (isCompact ? 29 : 35)),
          fill: T.inkStrong,
          "font-family": T.fontSerif,
          "font-style": "italic",
          "font-size": isCompact ? 9.6 : 10.5,
        },
        "Read-only counterfactual simulation on carried-forward state Z_cf; observed transcript and live operator state are never mutated."
      );
      if (!isCompact && noteActualH >= 52) {
        el(
          slot,
          "text",
          {
            x: U.r2(innerX + 12),
            y: U.r2(noteY + 51),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.0,
          },
          "Onset " +
            fmtRound(data.shortcutRound, data.shortcutIdx) +
            " · Walk-Forward Fit Confidence " +
            data.wfConfPct +
            " · α-sweep quantifies linear centroid-blending sensitivity only"
        );
      }
    });
  }

  function renderCore(bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const st = state || {};
    const requestedCompact = String(cfg.density || "").trim().toLowerCase() === "compact";
    const requestedDossier = String(cfg.density || "").trim().toLowerCase() === "dossier";
    const width = Math.max(320, U.safeNum(cfg.width, 1200));
    const defaultH = requestedDossier ? 1050 : 760;
    const height = Math.max(240, U.safeNum(cfg.height, defaultH));
    const isDossier = requestedDossier || (!requestedCompact && height >= 940);
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "shortcut" });

    if (T.paper && T.paper !== T.bg) {
      el(svg, "rect", {
        x: 0,
        y: 0,
        width: U.r2(width),
        height: U.r2(height),
        fill: T.paper,
      });
    }

    const data = prepareShortcutData(bundle, st);
    const m = width >= 960 ? 40 : 22;
    const cw = width - m * 2;
    const dispute = String(data.meta.center_of_disagreement || "").trim();
    const titleBase = String(data.meta.title || "Deliberation").trim();
    const subtitle = dispute
      ? "Dispute Axis: " + dispute + "  —  " + U.trunc(titleBase, 38)
      : titleBase + "  ·  Counterfactual Centroid-Blending Sensitivity on Carried-Forward State Z_cf";

    const baseTcStr = formatTcert(data.baseTcert, data.baseL2);
    const shortTcStr = formatTcert(data.shortTcert, data.shortL2);
    const shortTcImproved =
      shortTcStr !== "uncert" &&
      (baseTcStr === "uncert" ||
        (data.shortTcert != null && data.baseTcert != null && data.shortTcert <= data.baseTcert));
    const shortTcCol =
      shortTcStr === "uncert" ? T.terracotta : shortTcImproved ? T.viridian : T.ochre;

    const kpis = [
      {
        label: "BASE |λ₂|",
        value: data.baseL2 != null ? U.fmt(data.baseL2, 3) : "—",
        accent: lambdaColor(data.baseL2, T),
        valueColor: lambdaColor(data.baseL2, T),
      },
      {
        label: "SHORT |λ₂|",
        value: data.shortL2 != null ? U.fmt(data.shortL2, 3) : "—",
        accent: lambdaColor(data.shortL2, T),
        valueColor: lambdaColor(data.shortL2, T),
      },
      {
        label: "BASE T_CERT",
        value: baseTcStr,
        accent: T.terracotta,
        valueColor: baseTcStr === "uncert" ? T.terracotta : T.inkStrong,
      },
      {
        label: "SHORT T_CERT",
        value: shortTcStr,
        accent: shortTcCol,
        valueColor: shortTcCol,
      },
      {
        label: "REDUCTION",
        value: "−" + U.fmt(data.reductionPct, 1) + "%",
        accent: T.viridian,
        valueColor: T.viridian,
      },
    ];

    const domainTag = String(data.meta.domain || "DELIBERATION").toUpperCase();
    const mastBottom = Glyphs.drawMasthead(svg, width, {
      margin: m,
      plateId: "PLATE XIII",
      domainTag: domainTag + " · COUNTERFACTUAL SIMULATION",
      title: "Counterfactual Centroid-Blending Simulation",
      subtitle,
      metaRight:
        "ONSET " +
        fmtRound(data.shortcutRound, data.shortcutIdx) +
        " · α=" +
        data.blendAlpha.toFixed(2) +
        " · WF " +
        data.wfConfPct,
      kpis,
      kpiCellWidth: width >= 1140 ? 102 : 88,
    });

    const colophonReserve = 40;
    const topY = mastBottom + 12;
    const availH = Math.max(220, height - topY - colophonReserve);
    const rowGap = isDossier ? 18 : 12;
    const panelAH = Math.round((availH - rowGap) * (isDossier ? 0.56 : 0.52));
    const panelBY = topY + panelAH + rowGap;
    const panelBH = availH - rowGap - panelAH;

    const topA = Glyphs.drawSectionHeader(
      svg,
      m,
      topY,
      cw,
      "A",
      "Counterfactual Disagreement Trajectories ‖Δ(t)‖₂",
      "Observed Baseline vs. α ∈ {0.15, 0.35, 0.55} · Onset " +
        fmtRound(data.shortcutRound, data.shortcutIdx)
    );
    const panelA = PanelEngine.createLayeredPanel(svg, {
      id: "shortcut-trajectories",
      x: m,
      y: topA,
      width: cw,
      height: Math.max(140, topY + panelAH - topA),
    });
    renderTrajectoriesPanel(panelA, bundle, st, { prepared: data, inBroadsheet: true });

    const topB = Glyphs.drawSectionHeader(
      svg,
      m,
      panelBY,
      cw,
      "B",
      "Alpha Sensitivity Audit & ADR-001 Epistemic Boundary",
      "T_cert paired with WF Fit Conf " + data.wfConfPct + " · Read-Only Z_cf"
    );
    const panelB = PanelEngine.createLayeredPanel(svg, {
      id: "shortcut-sensitivity",
      x: m,
      y: topB,
      width: cw,
      height: Math.max(140, panelBY + panelBH - topB),
    });
    renderAlphaSensitivityPanel(panelB, bundle, st, { prepared: data, inBroadsheet: true });

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "PROVENANCE: Read-only centroid-blending counterfactual on carried-forward state Z_cf · T_cert paired with Walk-Forward Fit Confidence (ADR-001)",
      "KLENS ARCHIVAL OBSERVATORY · PLATE XIII"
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
    Panels.register("shortcut", "trajectories", renderTrajectoriesPanel, {
      title: "Counterfactual Disagreement Trajectories ‖Δ(t)‖₂",
      letter: "A",
      rightNote: "OBSERVED vs. α-SWEEP",
      width: 1120,
      height: 480,
    });
    Panels.register("shortcut", "alpha_sensitivity", renderAlphaSensitivityPanel, {
      title: "Alpha Sensitivity Audit & ADR-001 Epistemic Note",
      letter: "B",
      rightNote: "α ∈ {0.00, 0.15, 0.35, 0.55}",
      width: 1120,
      height: 360,
    });
  }

  return {
    render,
    renderTrajectoriesPanel,
    renderAlphaSensitivityPanel,
  };
});
