(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.conformal = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
  const Glyphs =
    root.KLensGlyphs || (typeof require === "function" ? require("../core/glyphs.js") : null);
  const PanelEngine =
    root.KLensPanelEngine ||
    (typeof require === "function" ? require("../core/panel_engine.js") : null);
  const Panels = root.KLensPanels || (PanelEngine ? PanelEngine.Panels : null);
  const T = Svg.THEME;
  const U = Svg.util;
  const el = Svg.el;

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

  function formatRoundTag(rawVal, fallbackIdx) {
    if (rawVal == null) return "R" + (fallbackIdx + 1);
    const s = String(rawVal).trim();
    if (!s) return "R" + (fallbackIdx + 1);
    return /^[0-9]+$/.test(s) ? "R" + s : s;
  }

  function resolveRecommendedRff(cData, sortedSweep) {
    if (cData && cData.recommended_num_rff != null && Number.isFinite(Number(cData.recommended_num_rff))) {
      return Number(cData.recommended_num_rff);
    }
    if (!sortedSweep.length) return null;
    const anySpurious = sortedSweep.some((d) => !!d.spurious_warning);
    if (!anySpurious) return null;
    const nonSpurious = sortedSweep.filter((d) => !d.spurious_warning);
    if (!nonSpurious.length) return null;
    let best = nonSpurious[0];
    for (let i = 1; i < nonSpurious.length; i++) {
      if (U.safeNum(nonSpurious[i].kappa_w, Infinity) < U.safeNum(best.kappa_w, Infinity)) {
        best = nonSpurious[i];
      }
    }
    return Number(best.num_rff);
  }

  function extractContext(bundle, state) {
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const cData = (b.lenses && b.lenses.conformal) || {};
    const time = U.resolveTime(b, st);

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

    const rhoHat = U.safeNum(cData.rho_hat, 0.9);
    const isContractive = cData.is_contractive !== false && rhoHat < 1.0 - 1e-6;
    const kappaW = U.safeNum(cData.kappa_w, 1.0);
    const qPlot = cData.q_primary_plot != null ? Number(cData.q_primary_plot) : NaN;
    const qExactFinite =
      cData.q_primary_exact != null && Number.isFinite(Number(cData.q_primary_exact));
    const isEmpMax = !!cData.q_primary_is_empirical_max || !qExactFinite;
    const qMedian = cData.q_median != null ? Number(cData.q_median) : NaN;
    const isExchangeable = cData.exchangeable === true;
    const spurious = !!cData.spurious_warning_nominal;
    const spuriousAny = !!cData.spurious_warning_any || sweep.some((d) => !!d.spurious_warning);
    const deltaVal = cData.delta != null ? U.safeNum(cData.delta, 0.1) : 0.1;
    const nCal = U.safeNum(cData.n_calibration, 0);
    const minNExact = Math.ceil((1 - deltaVal) / Math.max(1e-6, deltaVal));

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

    const sortedSweep = sweep
      .slice()
      .sort((a, b2) => U.safeNum(a.num_rff, 0) - U.safeNum(b2.num_rff, 0));
    const recRff = resolveRecommendedRff(cData, sortedSweep);

    return {
      meta,
      cData,
      time,
      envRounds,
      normDis,
      uncalEnv,
      cpEnv,
      medianEnv,
      kappaEnv,
      deadlines,
      validDeadlines,
      sweep,
      sortedSweep,
      rhoHat,
      isContractive,
      kappaW,
      qPlot,
      qExactFinite,
      isEmpMax,
      qMedian,
      isExchangeable,
      spurious,
      spuriousAny,
      deltaVal,
      nCal,
      minNExact,
      covUncal,
      covCp,
      covKappa,
      burnIn: U.safeNum(cData.burn_in, 1),
      activeRff: cData.num_rff != null ? Number(cData.num_rff) : null,
      recRff,
    };
  }

  function drawPanelEmpty(layer, w, h, message) {
    el(layer, "rect", {
      x: 4,
      y: 4,
      width: U.r2(Math.max(20, w - 8)),
      height: U.r2(Math.max(20, h - 8)),
      fill: T.strata,
      stroke: T.rule,
      "stroke-dasharray": "4 3",
      "stroke-width": 0.85,
    });
    el(
      layer,
      "text",
      {
        x: U.r2(w / 2),
        y: U.r2(h / 2),
        dy: "0.35em",
        "text-anchor": "middle",
        fill: T.inkMuted,
        "font-family": T.fontSerif,
        "font-style": "italic",
        "font-size": 11.2,
      },
      message
    );
  }

  function renderEnvelopePanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(200, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(180, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const nEnv = Math.max(
      d.envRounds.length,
      d.normDis.length,
      d.uncalEnv.length,
      d.cpEnv.length,
      d.medianEnv.length
    );

    panel.clearInk();
    panel.pruneEntities([]);

    if (nEnv < 2) {
      panel.mountFrame("empty-env:" + w + "x" + h + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "Insufficient envelope rounds for decay audit");
      });
      return;
    }

    const envCol = d.isExchangeable ? T.indigo : T.ochre;
    const envDash = d.isExchangeable ? null : "6 3.5";
    const stampCol = d.isExchangeable ? T.viridian : T.ochre;
    const stampSoft = d.isExchangeable ? T.viridianSoft : T.ochreSoft;
    const stampTxt = d.isExchangeable
      ? "FORMAL SPLIT CP · 1−δ"
      : "SINGLE-TRACE EMPIRICAL · NON-EXCHANGEABLE";

    const pX = 44;
    const pY = 38;
    const pW = Math.max(120, w - pX - 10);
    const pH = Math.max(96, h - pY - 40);

    const posVals = [];
    [d.normDis, d.uncalEnv, d.cpEnv, d.medianEnv, d.kappaEnv].forEach((arr) => {
      arr.forEach((v) => {
        const n = Number(v);
        if (Number.isFinite(n) && n > 1e-6) posVals.push(n);
      });
    });
    const yLoRaw = posVals.length ? Math.min(...posVals) : 1e-2;
    const yHiRaw = posVals.length ? Math.max(...posVals) : 2.0;
    const logMin = Math.floor(Math.log10(Math.max(1e-5, yLoRaw * 0.7)));
    const logMax = Math.ceil(Math.log10(Math.max(1.2, yHiRaw * 1.35)));
    const logSpan = Math.max(1, logMax - logMin);

    const mapEX = (i) => pX + (i / Math.max(1, nEnv - 1)) * pW;
    const mapEY = (val) => {
      const clamped = Math.max(Math.pow(10, logMin), U.safeNum(val, Math.pow(10, logMin)));
      return pY + pH - ((Math.log10(clamped) - logMin) / logSpan) * pH;
    };

    const clipId = "klens-cp-env-" + Math.round(w) + "-" + Math.round(h);

    panel.mountFrame(
      "env:" + w + "x" + h + ":" + nEnv + ":" + logMin + ":" + logMax + ":" + (d.isExchangeable ? "E" : "N") + ":" + T.name,
      (frame) => {
        const stampFs = w < 520 ? 7.2 : 7.6;
        const stampW = Math.ceil(U.approxTextWidth(stampTxt, stampFs, true) + 12);
        const stampX = Math.max(0, w - stampW);
        el(frame, "rect", {
          x: U.r2(stampX),
          y: 0,
          width: U.r2(stampW),
          height: 15,
          rx: 1.5,
          fill: stampSoft,
          stroke: stampCol,
          "stroke-dasharray": d.isExchangeable ? null : "3 2",
          "stroke-width": 0.85,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(stampX + stampW / 2),
            y: 10.2,
            "text-anchor": "middle",
            fill: stampCol,
            "font-family": T.fontMono,
            "font-size": stampFs,
            "font-weight": 700,
          },
          stampTxt
        );

        const covTxt =
          "COV  C=1: " +
          d.covUncal +
          "  ·  CP: " +
          d.covCp +
          "  ·  κ(W): " +
          d.covKappa +
          "  ·  q₅₀: " +
          U.fmt(d.qMedian, 2);
        el(
          frame,
          "text",
          {
            x: U.r2(pX),
            y: 28,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.8,
            "font-weight": 600,
          },
          covTxt
        );

        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(pH),
          fill: T.strata,
          stroke: T.ruleSoft,
          "stroke-width": 0.75,
        });

        U.logTicks(Math.pow(10, logMin), Math.pow(10, logMax)).forEach((tv) => {
          const gy = mapEY(tv);
          if (gy < pY - 2 || gy > pY + pH + 2) return;
          const isOne = Math.abs(tv - 1) < 1e-6;
          el(frame, "line", {
            x1: U.r2(pX),
            y1: U.r2(gy),
            x2: U.r2(pX + pW),
            y2: U.r2(gy),
            stroke: isOne ? T.inkMuted : T.ruleSoft,
            "stroke-opacity": isOne ? 0.55 : 0.9,
            "stroke-dasharray": isOne ? "3 3" : null,
            "stroke-width": isOne ? 0.85 : 0.65,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(pX - 6),
              y: U.r2(gy + 3),
              "text-anchor": "end",
              fill: isOne ? T.ink : T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.9,
              "font-weight": isOne ? 700 : 400,
            },
            formatPow10Sup(tv)
          );
        });

        el(frame, "line", {
          x1: U.r2(pX),
          y1: U.r2(pY + pH),
          x2: U.r2(pX + pW),
          y2: U.r2(pY + pH),
          stroke: T.inkMuted,
          "stroke-width": 0.85,
        });
        el(frame, "line", {
          x1: U.r2(pX),
          y1: U.r2(pY),
          x2: U.r2(pX),
          y2: U.r2(pY + pH),
          stroke: T.inkMuted,
          "stroke-width": 0.85,
        });

        const xTicks = U.sampleIndices(nEnv, 7, [d.time.nowIdx < nEnv ? d.time.nowIdx : nEnv - 1]);
        xTicks.forEach((ri) => {
          const lbl = formatRoundTag(d.envRounds[ri], ri);
          el(
            frame,
            "text",
            {
              x: U.r2(mapEX(ri)),
              y: U.r2(pY + pH + 14),
              "text-anchor": "middle",
              fill: ri === d.time.nowIdx ? T.ochre : T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 8.0,
              "font-weight": ri === d.time.nowIdx ? 700 : 500,
            },
            lbl
          );
        });

        const legItems = [
          { label: "Obs ||Δ(k)||", col: T.viridian, dash: null },
          { label: d.isExchangeable ? "Split CP q·ρ̂ᵏ" : "Emp. q·ρ̂ᵏ", col: envCol, dash: envDash },
          { label: "Median (q₅₀)", col: T.indigo, dash: "5 2 1.5 2" },
          { label: "Uncal ρ̂ᵏ", col: T.inkStrong, dash: "4 2.5" },
          { label: "κ(W)·ρ̂ᵏ", col: T.ochre, dash: "2 2.5" },
        ];
        const legFs = w < 520 ? 7.3 : 7.7;
        let lx = 0;
        const ly = pY + pH + 30;
        legItems.forEach((li) => {
          const itemW = 18 + U.approxTextWidth(li.label, legFs, true);
          if (lx + itemW > w + 4) return;
          el(frame, "line", {
            x1: U.r2(lx),
            y1: U.r2(ly),
            x2: U.r2(lx + 14),
            y2: U.r2(ly),
            stroke: li.col,
            "stroke-width": 1.8,
            "stroke-dasharray": li.dash,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(lx + 18),
              y: U.r2(ly + 2.8),
              fill: T.ink,
              "font-family": T.fontMono,
              "font-size": legFs,
            },
            li.label
          );
          lx += itemW + 12;
        });
      }
    );

    panel.appendInk("envelope-curves", (ink) => {
      const defs = el(ink, "defs");
      const cp = el(defs, "clipPath", { id: clipId });
      el(cp, "rect", { x: U.r2(pX), y: U.r2(pY), width: U.r2(pW), height: U.r2(pH) });
      const cg = el(ink, "g", { "clip-path": "url(#" + clipId + ")" });

      const buildPts = (arr) => {
        const pts = [];
        for (let i = 0; i < arr.length; i++) {
          const v = Number(arr[i]);
          if (Number.isFinite(v) && v > 0) pts.push([mapEX(i), mapEY(v)]);
        }
        return pts;
      };

      const kappaPts = buildPts(d.kappaEnv);
      const cpPts = buildPts(d.cpEnv);
      const medPts = buildPts(d.medianEnv);
      const uncalPts = buildPts(d.uncalEnv);
      const obsPts = buildPts(d.normDis);

      if (cpPts.length >= 2 && uncalPts.length === cpPts.length) {
        const band = cpPts
          .map((p) => U.r2(p[0]) + "," + U.r2(p[1]))
          .concat(uncalPts.slice().reverse().map((p) => U.r2(p[0]) + "," + U.r2(p[1])))
          .join(" ");
        el(cg, "polygon", { points: band, fill: envCol, "fill-opacity": 0.1 });
      }

      if (kappaPts.length >= 2) {
        el(cg, "path", {
          d: U.polylinePath(kappaPts),
          fill: "none",
          stroke: T.ochre,
          "stroke-opacity": 0.84,
          "stroke-width": 1.45,
          "stroke-dasharray": "2 2.5",
        });
      }

      if (uncalPts.length >= 2) {
        el(cg, "path", {
          d: U.polylinePath(uncalPts),
          fill: "none",
          stroke: T.inkStrong,
          "stroke-opacity": 0.72,
          "stroke-width": 1.5,
          "stroke-dasharray": "4.5 3",
        });
      }

      if (medPts.length >= 2) {
        el(cg, "path", {
          d: U.polylinePath(medPts),
          fill: "none",
          stroke: T.indigo,
          "stroke-opacity": 0.85,
          "stroke-width": 1.45,
          "stroke-dasharray": "5 2.5 1.5 2.5",
        });
      }

      if (cpPts.length >= 2) {
        el(cg, "path", {
          d: U.polylinePath(cpPts),
          fill: "none",
          stroke: envCol,
          "stroke-width": 2.3,
          "stroke-dasharray": envDash,
          "stroke-linejoin": "round",
        });
      }

      if (obsPts.length >= 2) {
        el(cg, "path", {
          d: U.polylinePath(obsPts),
          fill: "none",
          stroke: T.viridian,
          "stroke-width": 2.1,
          "stroke-linejoin": "round",
        });
        const stride = Math.max(1, Math.ceil(obsPts.length / 20));
        for (let i = 0; i < obsPts.length; i += stride) {
          el(cg, "circle", {
            cx: U.r2(obsPts[i][0]),
            cy: U.r2(obsPts[i][1]),
            r: 2.8,
            fill: T.viridian,
            stroke: T.strata,
            "stroke-width": 0.85,
          });
        }
      }

      if (d.time.nowIdx < nEnv) {
        const curX = mapEX(d.time.nowIdx);
        el(cg, "line", {
          x1: U.r2(curX),
          y1: U.r2(pY),
          x2: U.r2(curX),
          y2: U.r2(pY + pH),
          stroke: T.ochre,
          "stroke-opacity": 0.45,
          "stroke-dasharray": "2 3",
          "stroke-width": 1.0,
        });
      }
    });
  }

  function renderCorollaryPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(200, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(180, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);

    panel.clearInk();
    panel.pruneEntities([]);

    const dpX = 44;
    const dpY = 26;
    const dpW = Math.max(120, w - dpX - 10);
    const dpH = Math.max(96, h - dpY - 34);

    const drawTopLegend = (frame, items) => {
      let lx = dpX;
      const ly = 11;
      const fs = w < 520 ? 7.4 : 7.8;
      items.forEach((item) => {
        const itemW = 18 + U.approxTextWidth(item.lbl, fs, true);
        if (lx + itemW > w + 4) return;
        el(frame, "line", {
          x1: U.r2(lx),
          y1: ly,
          x2: U.r2(lx + 14),
          y2: ly,
          stroke: item.col,
          "stroke-width": item.width || 1.9,
          "stroke-dasharray": item.dash,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(lx + 18),
            y: ly + 2.8,
            fill: T.ink,
            "font-family": T.fontMono,
            "font-size": fs,
          },
          item.lbl
        );
        lx += itemW + 14;
      });
    };

    if (d.isContractive) {
      let dlRows = d.validDeadlines;
      if (dlRows.length < 2) {
        const epsGrid = [1e-1, 5e-2, 2e-2, 1e-2, 5e-3, 1e-3, 1e-4];
        const rhoSafe = U.clamp(d.rhoHat, 0.05, 0.999);
        const qSafe = Number.isFinite(d.qPlot) && d.qPlot > 0 ? d.qPlot : 1.0;
        const kSafe = d.kappaW > 0 ? d.kappaW : qSafe;
        dlRows = epsGrid.map((ev) => ({
          epsilon: ev,
          t_uncalibrated: counterfactualDeadline(1.0, rhoSafe, ev, d.burnIn),
          t_conformal_plot: counterfactualDeadline(qSafe, rhoSafe, ev, d.burnIn),
          t_kappa_bound: counterfactualDeadline(kSafe, rhoSafe, ev, d.burnIn),
        }));
      }

      const epsVals = dlRows.map((row) => Number(row.epsilon)).filter((v) => Number.isFinite(v) && v > 0);
      const eMin = Math.min(1e-4, ...epsVals);
      const eMax = Math.max(1e-1, ...epsVals);
      const lMin = Math.floor(Math.log10(Math.max(1e-6, eMin)));
      const lMax = Math.ceil(Math.log10(Math.max(eMin * 10, eMax)));
      const lSpan = Math.max(1, lMax - lMin);
      const mapDX = (eps) => dpX + ((lMax - Math.log10(Math.max(1e-6, eps))) / lSpan) * dpW;

      const sortedDl = dlRows.slice().sort((a, b) => Number(b.epsilon) - Number(a.epsilon));
      const d05 =
        sortedDl.find((row) => Math.abs(Number(row.epsilon) - 0.05) < 1e-6) ||
        sortedDl.reduce((best, cur) =>
          Math.abs(Number(cur.epsilon) - 0.05) < Math.abs(Number(best.epsilon) - 0.05) ? cur : best
        );

      const x05 = mapDX(0.05);
      const calloutW = Math.min(194, Math.max(150, dpW * 0.42));
      const calloutH = 54;
      const calloutX = Math.min(dpX + dpW - calloutW - 8, Math.max(dpX + 10, x05 + 10));
      const calloutY = dpY + 8;

      const tVals = [];
      let leftMaxT = 0;
      sortedDl.forEach((row) => {
        const px = mapDX(Number(row.epsilon));
        [row.t_uncalibrated, row.t_conformal_plot, row.t_kappa_bound].forEach((v) => {
          const n = Number(v);
          if (Number.isFinite(n) && n >= 0) {
            tVals.push(n);
            if (px <= calloutX + calloutW + 12 && n > leftMaxT) leftMaxT = n;
          }
        });
      });
      const rawMaxT = Math.max(10, ...tVals);
      const tMax = Math.max(rawMaxT * 1.15, leftMaxT > 0 ? leftMaxT / 0.65 : rawMaxT * 1.15);
      const mapDY = (turns) => dpY + dpH - (U.clamp(turns, 0, tMax) / tMax) * dpH;

      panel.mountFrame("cor1:" + w + "x" + h + ":" + U.r2(tMax) + ":" + T.name, (frame) => {
        drawTopLegend(frame, [
          { lbl: "Conformal T_CK", col: T.indigo, dash: null, width: 2.2 },
          { lbl: "Uncal T_K (C=1)", col: T.inkStrong, dash: "5 3", width: 1.55 },
          { lbl: "κ(W) bound", col: T.ochre, dash: "2.5 2.5", width: 1.65 },
        ]);

        el(frame, "rect", {
          x: U.r2(dpX),
          y: U.r2(dpY),
          width: U.r2(dpW),
          height: U.r2(dpH),
          fill: T.strata,
          stroke: T.ruleSoft,
          "stroke-width": 0.75,
        });

        U.niceTicks(0, tMax, 5).forEach((tv) => {
          const gy = mapDY(tv);
          if (gy < dpY - 2 || gy > dpY + dpH + 2) return;
          el(frame, "line", {
            x1: U.r2(dpX),
            y1: U.r2(gy),
            x2: U.r2(dpX + dpW),
            y2: U.r2(gy),
            stroke: T.ruleSoft,
            "stroke-width": 0.65,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(dpX - 6),
              y: U.r2(gy + 3),
              "text-anchor": "end",
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.9,
            },
            U.fmtCompact(tv)
          );
        });

        U.logTicks(Math.pow(10, lMin), Math.pow(10, lMax)).forEach((ev) => {
          const gx = mapDX(ev);
          if (gx < dpX - 2 || gx > dpX + dpW + 2) return;
          el(frame, "line", {
            x1: U.r2(gx),
            y1: U.r2(dpY),
            x2: U.r2(gx),
            y2: U.r2(dpY + dpH),
            stroke: T.ruleSoft,
            "stroke-width": 0.65,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(gx),
              y: U.r2(dpY + dpH + 14),
              "text-anchor": "middle",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 8.0,
            },
            formatPow10Sup(ev)
          );
        });

        el(frame, "line", {
          x1: U.r2(dpX),
          y1: U.r2(dpY + dpH),
          x2: U.r2(dpX + dpW),
          y2: U.r2(dpY + dpH),
          stroke: T.inkMuted,
          "stroke-width": 0.85,
        });
        el(frame, "line", {
          x1: U.r2(dpX),
          y1: U.r2(dpY),
          x2: U.r2(dpX),
          y2: U.r2(dpY + dpH),
          stroke: T.inkMuted,
          "stroke-width": 0.85,
        });

        el(
          frame,
          "text",
          {
            x: U.r2(dpX + dpW / 2),
            y: U.r2(dpY + dpH + 28),
            "text-anchor": "middle",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.0,
          },
          "Tolerance ε (log, tighter →)"
        );
      });

      const clipDl = "klens-cp-dl-" + Math.round(w) + "-" + Math.round(h);
      panel.appendInk("cor1-curves", (ink) => {
        const defs = el(ink, "defs");
        const cp = el(defs, "clipPath", { id: clipDl });
        el(cp, "rect", { x: U.r2(dpX), y: U.r2(dpY), width: U.r2(dpW), height: U.r2(dpH) });
        const dlG = el(ink, "g", { "clip-path": "url(#" + clipDl + ")" });

        if (x05 >= dpX && x05 <= dpX + dpW) {
          el(dlG, "line", {
            x1: U.r2(x05),
            y1: U.r2(dpY),
            x2: U.r2(x05),
            y2: U.r2(dpY + dpH),
            stroke: T.inkFaint,
            "stroke-dasharray": "4 3",
            "stroke-width": 0.95,
          });
        }

        const extractLine = (key) =>
          sortedDl
            .filter((row) => Number.isFinite(Number(row[key])))
            .map((row) => [mapDX(Number(row.epsilon)), mapDY(Number(row[key]))]);

        const kapPts = extractLine("t_kappa_bound");
        const cpDlPts = extractLine("t_conformal_plot");
        const uncalDlPts = extractLine("t_uncalibrated");

        if (
          kapPts.length >= 2 &&
          cpDlPts.length === kapPts.length &&
          Number.isFinite(d.qPlot) &&
          d.qPlot < d.kappaW
        ) {
          const gainPoly = cpDlPts
            .map((p) => U.r2(p[0]) + "," + U.r2(p[1]))
            .concat(kapPts.slice().reverse().map((p) => U.r2(p[0]) + "," + U.r2(p[1])))
            .join(" ");
          el(dlG, "polygon", { points: gainPoly, fill: T.viridian, "fill-opacity": 0.11 });
        }

        if (kapPts.length >= 2) {
          el(dlG, "path", {
            d: U.polylinePath(kapPts),
            fill: "none",
            stroke: T.ochre,
            "stroke-width": 1.6,
            "stroke-dasharray": "2.5 2.5",
          });
        }
        if (uncalDlPts.length >= 2) {
          el(dlG, "path", {
            d: U.polylinePath(uncalDlPts),
            fill: "none",
            stroke: T.inkStrong,
            "stroke-opacity": 0.72,
            "stroke-width": 1.55,
            "stroke-dasharray": "5 3",
          });
        }
        if (cpDlPts.length >= 2) {
          el(dlG, "path", {
            d: U.polylinePath(cpDlPts),
            fill: "none",
            stroke: T.indigo,
            "stroke-width": 2.3,
          });
          cpDlPts.forEach((pt) => {
            el(dlG, "circle", {
              cx: U.r2(pt[0]),
              cy: U.r2(pt[1]),
              r: 2.8,
              fill: T.indigo,
              stroke: T.strata,
              "stroke-width": 0.9,
            });
          });
        }

        if (d05 && x05 >= dpX && x05 <= dpX + dpW) {
          const tU05 = Number(d05.t_uncalibrated);
          const tC05 = Number(d05.t_conformal_plot);
          const tK05 = Number(d05.t_kappa_bound);
          [
            { v: tK05, col: T.ochre },
            { v: tU05, col: T.inkStrong },
            { v: tC05, col: T.indigo },
          ].forEach((mItem) => {
            if (!Number.isFinite(mItem.v)) return;
            el(dlG, "circle", {
              cx: U.r2(x05),
              cy: U.r2(mapDY(mItem.v)),
              r: 3.8,
              fill: mItem.col,
              stroke: T.strata,
              "stroke-width": 1.1,
            });
          });

          const ratioStr =
            Number.isFinite(tK05) && Number.isFinite(tC05) && tC05 > 0 && tK05 > tC05
              ? "κ = " + U.fmt(tK05 / tC05, 2) + "× T_CK"
              : "";
          if (calloutX > x05 + 2) {
            el(dlG, "line", {
              x1: U.r2(x05),
              y1: U.r2(calloutY + 13),
              x2: U.r2(calloutX),
              y2: U.r2(calloutY + 13),
              stroke: T.indigo,
              "stroke-opacity": 0.65,
              "stroke-width": 0.95,
            });
          }

          el(dlG, "rect", {
            x: U.r2(calloutX),
            y: U.r2(calloutY),
            width: U.r2(calloutW),
            height: U.r2(calloutH),
            rx: 1.5,
            fill: T.paper,
            "fill-opacity": 0.96,
            stroke: T.indigo,
            "stroke-width": 0.85,
          });
          el(
            dlG,
            "text",
            {
              x: U.r2(calloutX + 8),
              y: U.r2(calloutY + 14),
              fill: T.inkStrong,
              "font-family": T.fontMono,
              "font-size": 8.0,
              "font-weight": 700,
            },
            "AT ε = 0.05"
          );
          if (ratioStr) {
            el(
              dlG,
              "text",
              {
                x: U.r2(calloutX + calloutW - 8),
                y: U.r2(calloutY + 14),
                "text-anchor": "end",
                fill: T.viridian,
                "font-family": T.fontMono,
                "font-size": 7.9,
                "font-weight": 700,
              },
              ratioStr
            );
          }
          const tCkTxt = "T_CK " + (Number.isFinite(tC05) ? tC05 + "r" : "—");
          const tKTxt = "T_K " + (Number.isFinite(tU05) ? tU05 + "r" : "—");
          const tCkW = U.approxTextWidth(tCkTxt, 8.6, true);
          el(
            dlG,
            "text",
            {
              x: U.r2(calloutX + 8),
              y: U.r2(calloutY + 31),
              fill: T.indigo,
              "font-family": T.fontMono,
              "font-size": 8.6,
              "font-weight": 700,
            },
            tCkTxt
          );
          el(
            dlG,
            "text",
            {
              x: U.r2(calloutX + 14 + tCkW),
              y: U.r2(calloutY + 31),
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 8.4,
              "font-weight": 600,
            },
            "·  " + tKTxt
          );
          el(
            dlG,
            "text",
            {
              x: U.r2(calloutX + 8),
              y: U.r2(calloutY + 46),
              fill: T.ochre,
              "font-family": T.fontMono,
              "font-size": 8.2,
            },
            "T_κ " + (Number.isFinite(tK05) ? tK05 + "r" : "—") + "  (κ=" + U.fmt(d.kappaW, 2) + ")"
          );
        }
      });
      return;
    }

    const obsRho = U.safeNum(d.rhoHat, 1.02);
    const rhoMin = 0.74;
    const rhoMax = Math.min(1.32, Math.max(1.07, obsRho + 0.04));
    const rhoSpan = Math.max(0.1, rhoMax - rhoMin);
    const mapRX = (r) => dpX + ((r - rhoMin) / rhoSpan) * dpW;

    const qSafe = Number.isFinite(d.qPlot) && d.qPlot > 0 ? d.qPlot : 1.0;
    const kSafe = d.kappaW > 0 ? d.kappaW : qSafe;
    const rhoGrid = [];
    for (let i = 0; i <= 44; i++) rhoGrid.push(0.75 + (i / 44) * (0.97 - 0.75));
    const uCurve = rhoGrid.map((r) => ({ r, t: counterfactualDeadline(1.0, r, 0.05, d.burnIn) }));
    const cCurve = rhoGrid.map((r) => ({ r, t: counterfactualDeadline(qSafe, r, 0.05, d.burnIn) }));
    const kCurve = rhoGrid.map((r) => ({ r, t: counterfactualDeadline(kSafe, r, 0.05, d.burnIn) }));

    const badgeLine1 = "UNCERTIFIED AT |λ₂| = " + U.fmt(obsRho, 3) + " ≥ 1.0";
    const badgeLine2 = "Counterfactual horizon if contraction reached ρ";
    const badgeW = Math.min(
      Math.max(176, mapRX(1.0) - dpX - 16),
      Math.ceil(
        Math.max(U.approxTextWidth(badgeLine1, 8.1, true), U.approxTextWidth(badgeLine2, 8.1, false))
      ) + 16
    );
    const badgeH = 38;
    const badgeX = dpX + 8;
    const badgeY = dpY + 8;

    const allCfT = [];
    let badgeZoneMax = 0;
    [uCurve, cCurve, kCurve].forEach((curve) => {
      curve.forEach((pt) => {
        if (!Number.isFinite(pt.t)) return;
        allCfT.push(pt.t);
        if (mapRX(pt.r) <= badgeX + badgeW + 8 && pt.t > badgeZoneMax) badgeZoneMax = pt.t;
      });
    });
    const rawCfMax = Math.max(40, ...allCfT);
    const cfMaxT = Math.max(
      rawCfMax * 1.15,
      badgeZoneMax > 0 ? badgeZoneMax / 0.68 : rawCfMax * 1.15
    );
    const mapRY = (turns) => dpY + dpH - (U.clamp(turns, 0, cfMaxT) / cfMaxT) * dpH;

    panel.mountFrame("cf:" + w + "x" + h + ":" + U.r2(obsRho) + ":" + U.r2(cfMaxT) + ":" + T.name, (frame) => {
      drawTopLegend(frame, [
        { lbl: "T_CK(0.05)", col: T.indigo, dash: null, width: 2.2 },
        { lbl: "T_K(0.05)", col: T.inkStrong, dash: "5 3", width: 1.55 },
        { lbl: "T_κ(0.05)", col: T.ochre, dash: "2.5 2.5", width: 1.65 },
        { lbl: "Obs |λ₂|", col: T.terracotta, dash: null, width: 2.0 },
      ]);

      el(frame, "rect", {
        x: U.r2(dpX),
        y: U.r2(dpY),
        width: U.r2(dpW),
        height: U.r2(dpH),
        fill: T.strata,
        stroke: T.ruleSoft,
        "stroke-width": 0.75,
      });

      U.niceTicks(0, cfMaxT, 5).forEach((tv) => {
        const gy = mapRY(tv);
        if (gy < dpY - 2 || gy > dpY + dpH + 2) return;
        el(frame, "line", {
          x1: U.r2(dpX),
          y1: U.r2(gy),
          x2: U.r2(dpX + dpW),
          y2: U.r2(gy),
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(dpX - 6),
            y: U.r2(gy + 3),
            "text-anchor": "end",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.9,
          },
          U.fmtCompact(tv)
        );
      });

      const tickStep = rhoSpan > 0.42 ? 0.1 : 0.05;
      const rTicks = [];
      for (let rv = Math.ceil(rhoMin / tickStep - 1e-6) * tickStep; rv <= rhoMax + 1e-6; rv += tickStep) {
        rTicks.push(Math.round(rv * 100) / 100);
      }
      if (!rTicks.some((v) => Math.abs(v - 1.0) < 1e-4)) rTicks.push(1.0);
      rTicks.forEach((rv) => {
        const gx = mapRX(rv);
        if (gx < dpX - 2 || gx > dpX + dpW + 2) return;
        const isUnit = Math.abs(rv - 1.0) < 1e-4;
        el(frame, "line", {
          x1: U.r2(gx),
          y1: U.r2(dpY),
          x2: U.r2(gx),
          y2: U.r2(dpY + dpH),
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(gx),
            y: U.r2(dpY + dpH + 14),
            "text-anchor": "middle",
            fill: isUnit ? T.terracotta : T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.0,
            "font-weight": isUnit ? 700 : 400,
          },
          U.fmt(rv, 2)
        );
      });

      el(frame, "line", {
        x1: U.r2(dpX),
        y1: U.r2(dpY + dpH),
        x2: U.r2(dpX + dpW),
        y2: U.r2(dpY + dpH),
        stroke: T.inkMuted,
        "stroke-width": 0.85,
      });
      el(frame, "line", {
        x1: U.r2(dpX),
        y1: U.r2(dpY),
        x2: U.r2(dpX),
        y2: U.r2(dpY + dpH),
        stroke: T.inkMuted,
        "stroke-width": 0.85,
      });

      el(
        frame,
        "text",
        {
          x: U.r2(dpX + dpW / 2),
          y: U.r2(dpY + dpH + 28),
          "text-anchor": "middle",
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.0,
        },
        "Counterfactual Contraction Rate ρ = |λ₂|"
      );
    });

    const clipCf = "klens-cp-cf-" + Math.round(w) + "-" + Math.round(h);
    panel.appendInk("cf-curves", (ink) => {
      const defs = el(ink, "defs");
      const cp = el(defs, "clipPath", { id: clipCf });
      el(cp, "rect", { x: U.r2(dpX), y: U.r2(dpY), width: U.r2(dpW), height: U.r2(dpH) });
      const cfG = el(ink, "g", { "clip-path": "url(#" + clipCf + ")" });

      const unitX = mapRX(1.0);
      if (unitX < dpX + dpW) {
        el(cfG, "rect", {
          x: U.r2(Math.max(dpX, unitX)),
          y: U.r2(dpY),
          width: U.r2(dpX + dpW - Math.max(dpX, unitX)),
          height: U.r2(dpH),
          fill: T.terracotta,
          "fill-opacity": 0.09,
        });
        el(cfG, "line", {
          x1: U.r2(unitX),
          y1: U.r2(dpY),
          x2: U.r2(unitX),
          y2: U.r2(dpY + dpH),
          stroke: T.terracotta,
          "stroke-opacity": 0.72,
          "stroke-dasharray": "4 3",
          "stroke-width": 1.2,
        });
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
        el(cfG, "polygon", { points: band, fill: T.viridian, "fill-opacity": 0.09 });
      }
      if (kPts.length >= 2) {
        el(cfG, "path", {
          d: U.polylinePath(kPts),
          fill: "none",
          stroke: T.ochre,
          "stroke-width": 1.6,
          "stroke-dasharray": "2.5 2.5",
        });
      }
      if (uPts.length >= 2) {
        el(cfG, "path", {
          d: U.polylinePath(uPts),
          fill: "none",
          stroke: T.inkStrong,
          "stroke-opacity": 0.72,
          "stroke-width": 1.55,
          "stroke-dasharray": "5 3",
        });
      }
      if (cPts.length >= 2) {
        el(cfG, "path", {
          d: U.polylinePath(cPts),
          fill: "none",
          stroke: T.indigo,
          "stroke-width": 2.3,
        });
      }

      const obsClamped = U.clamp(obsRho, 1.0, rhoMax - 0.004);
      const obsX = mapRX(obsClamped);
      el(cfG, "line", {
        x1: U.r2(obsX),
        y1: U.r2(dpY),
        x2: U.r2(obsX),
        y2: U.r2(dpY + dpH),
        stroke: T.terracotta,
        "stroke-width": 2.1,
      });

      const obsTag = "|λ₂|=" + U.fmt(obsRho, 3);
      const obsTagW = Math.ceil(U.approxTextWidth(obsTag, 8.0, true) + 10);
      const tagX = obsX + obsTagW + 6 > dpX + dpW ? obsX - obsTagW - 5 : obsX + 5;
      const tagY = dpY + dpH - 22;
      el(cfG, "rect", {
        x: U.r2(tagX),
        y: U.r2(tagY),
        width: U.r2(obsTagW),
        height: 16,
        rx: 1.5,
        fill: T.paper,
        "fill-opacity": 0.96,
        stroke: T.terracotta,
        "stroke-width": 0.85,
      });
      el(
        cfG,
        "text",
        {
          x: U.r2(tagX + obsTagW / 2),
          y: U.r2(tagY + 10.8),
          "text-anchor": "middle",
          fill: T.terracotta,
          "font-family": T.fontMono,
          "font-size": 8.0,
          "font-weight": 700,
        },
        obsTag
      );

      el(cfG, "rect", {
        x: U.r2(badgeX),
        y: U.r2(badgeY),
        width: U.r2(badgeW),
        height: U.r2(badgeH),
        rx: 1.5,
        fill: T.paper,
        "fill-opacity": 0.96,
        stroke: T.terracotta,
        "stroke-width": 0.9,
      });
      el(
        cfG,
        "text",
        {
          x: U.r2(badgeX + 8),
          y: U.r2(badgeY + 14),
          fill: T.terracotta,
          "font-family": T.fontMono,
          "font-size": 8.1,
          "font-weight": 700,
        },
        U.trunc(badgeLine1, Math.floor((badgeW - 14) / 4.9))
      );
      el(
        cfG,
        "text",
        {
          x: U.r2(badgeX + 8),
          y: U.r2(badgeY + 29),
          fill: T.ink,
          "font-family": T.fontSerif,
          "font-style": "italic",
          "font-size": 8.2,
        },
        U.trunc(badgeLine2, Math.floor((badgeW - 14) / 4.2))
      );
    });
  }

  function renderNonconformityPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(240, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(160, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const { cData } = d;

    const rawScores = Array.isArray(cData.calibration_scores) ? cData.calibration_scores : [];
    const rawLabels = Array.isArray(cData.calibration_labels) ? cData.calibration_labels : [];
    const rawLoo = Array.isArray(cData.loo_scores) ? cData.loo_scores : [];

    const calEntries = rawScores
      .map((v, i) => ({ score: Number(v), label: cleanCalLabel(rawLabels[i], i) }))
      .filter((e) => Number.isFinite(e.score) && e.score >= 0)
      .sort((a, b) => b.score - a.score);
    const validLoo = rawLoo.map(Number).filter((v) => Number.isFinite(v) && v >= 0);

    panel.clearInk();
    const activeEntities = [];

    if (!calEntries.length && !validLoo.length) {
      panel.mountFrame("empty-nc:" + w + "x" + h + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "Insufficient non-zero disagreement for nonconformity scoring");
      });
      panel.pruneEntities(activeEntities);
      return;
    }

    const maxBars = 10;
    const overflowCount = Math.max(0, calEntries.length - maxBars);
    const shownBars = calEntries.slice(0, maxBars);
    const hasLoo = validLoo.length > 0;

    const qVal = Number.isFinite(d.qPlot)
      ? d.qPlot
      : d.qExactFinite
        ? Number(cData.q_primary_exact)
        : calEntries.length
          ? calEntries[0].score
          : 1.0;

    const scorePool = shownBars.map((e) => e.score).concat(validLoo);
    const maxScore = Math.max(1.0, qVal, ...(scorePool.length ? scorePool : [1.0]));
    const showKappa = d.kappaW > 0 && d.kappaW <= 2.2 * maxScore;
    const xMax = Math.max(maxScore * 1.18, showKappa ? d.kappaW * 1.1 : 0, 1.35);

    const padTop = cfg.inBroadsheet ? 0 : 6;
    const padBot = cfg.inBroadsheet ? 0 : 8;
    const cX = 88;
    const cY = 28 + padTop;
    const cW = Math.max(120, w - cX - 24);
    const cH = Math.max(84, h - cY - 34 - padBot);
    const mapCX = (v) => cX + (U.clamp(v, 0, xMax) / xMax) * cW;
    const nRows = shownBars.length + (hasLoo ? 1 : 0);
    const rowStep = cH / Math.max(1, nRows);
    const barH = U.clamp(rowStep * 0.56, 8, 20);

    const qRuleCol = d.isExchangeable ? T.indigo : T.ochre;
    const qRuleDash = d.isExchangeable ? null : "6 3";
    const qRuleLabel = d.isEmpMax
      ? "q_emp max = " + U.fmt(qVal, 2) + " (formal q = ∞, n < " + d.minNExact + ")"
      : "q(1−δ) = " + U.fmt(qVal, 2);

    const refLines = [
      {
        val: 1.0,
        x: mapCX(1.0),
        col: T.terracotta,
        dash: "5 3",
        width: 1.4,
        label: "C = 1.0",
      },
      {
        val: qVal,
        x: mapCX(qVal),
        col: qRuleCol,
        dash: qRuleDash,
        width: 2.1,
        label: qRuleLabel,
      },
    ];
    if (showKappa) {
      refLines.push({
        val: d.kappaW,
        x: mapCX(d.kappaW),
        col: T.ochre,
        dash: "2 3",
        width: 1.6,
        label: "κ(W) = " + U.fmt(d.kappaW, 2),
      });
    }

    panel.mountFrame(
      "nc:" + w + "x" + h + ":" + shownBars.length + ":" + U.r2(xMax) + ":" + (d.isEmpMax ? "M" : "E") + ":" + T.name,
      (frame) => {
        el(frame, "rect", {
          x: U.r2(cX),
          y: U.r2(cY),
          width: U.r2(cW),
          height: U.r2(cH),
          fill: T.strata,
          stroke: T.ruleSoft,
          "stroke-width": 0.75,
        });

        U.niceTicks(0, xMax, 7).forEach((tv) => {
          const gx = mapCX(tv);
          if (gx < cX - 2 || gx > cX + cW + 2) return;
          el(frame, "line", {
            x1: U.r2(gx),
            y1: U.r2(cY),
            x2: U.r2(gx),
            y2: U.r2(cY + cH),
            stroke: T.ruleSoft,
            "stroke-width": 0.65,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(gx),
              y: U.r2(cY + cH + 14),
              "text-anchor": "middle",
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 8.0,
            },
            U.fmtCompact(tv)
          );
        });

        el(frame, "line", {
          x1: U.r2(cX),
          y1: U.r2(cY + cH),
          x2: U.r2(cX + cW),
          y2: U.r2(cY + cH),
          stroke: T.inkMuted,
          "stroke-width": 0.85,
        });
        el(frame, "line", {
          x1: U.r2(cX),
          y1: U.r2(cY),
          x2: U.r2(cX),
          y2: U.r2(cY + cH),
          stroke: T.inkMuted,
          "stroke-width": 0.85,
        });

        if (hasLoo) {
          const looY = cY + rowStep * 0.5;
          el(frame, "rect", {
            x: U.r2(cX),
            y: U.r2(cY),
            width: U.r2(cW),
            height: U.r2(rowStep),
            fill: T.viridian,
            "fill-opacity": 0.06,
          });
          el(frame, "line", {
            x1: U.r2(cX),
            y1: U.r2(cY + rowStep),
            x2: U.r2(cX + cW),
            y2: U.r2(cY + rowStep),
            stroke: T.rule,
            "stroke-width": 0.75,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(cX - 8),
              y: U.r2(looY + 3),
              "text-anchor": "end",
              fill: T.viridian,
              "font-family": T.fontMono,
              "font-size": 8.3,
              "font-weight": 700,
            },
            "LOO (n=" + validLoo.length + ")"
          );
        }

        el(
          frame,
          "text",
          {
            x: U.r2(cX + cW / 2),
            y: U.r2(cY + cH + 28),
            "text-anchor": "middle",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.0,
          },
          "Trajectory Nonconformity Score  s(ζ) = maxₖ dₖ / (ρ̂ᵏ d₀)"
        );

        if (overflowCount > 0) {
          el(
            frame,
            "text",
            {
              x: U.r2(cX),
              y: U.r2(cY + cH + 28),
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.6,
            },
            "+" + overflowCount + " more calibration traces"
          );
        }

        if (!showKappa && d.kappaW > 0) {
          el(
            frame,
            "text",
            {
              x: U.r2(cX + cW),
              y: U.r2(cY + cH + 28),
              "text-anchor": "end",
              fill: T.ochre,
              "font-family": T.fontMono,
              "font-size": 7.6,
            },
            "κ(W) = " + U.fmtCompact(d.kappaW) + " (off-scale)"
          );
        }
      }
    );

    panel.appendInk("nc-bars-rules", (ink) => {
      shownBars.forEach((entry, idx) => {
        const rowIndex = idx + (hasLoo ? 1 : 0);
        const cy = cY + (rowIndex + 0.5) * rowStep;
        const bx2 = mapCX(entry.score);
        const bw = Math.max(2, bx2 - cX);
        const exceedsQ = entry.score > qVal + 1e-9;
        const barCol = exceedsQ ? T.terracotta : T.indigo;

        el(ink, "rect", {
          x: U.r2(cX),
          y: U.r2(cy - barH / 2),
          width: U.r2(bw),
          height: U.r2(barH),
          rx: 1.5,
          fill: barCol,
          "fill-opacity": exceedsQ ? 0.36 : 0.28,
          stroke: barCol,
          "stroke-opacity": 0.88,
          "stroke-width": 1.0,
        });
        el(
          ink,
          "text",
          {
            x: U.r2(cX - 8),
            y: U.r2(cy + 3),
            "text-anchor": "end",
            fill: T.ink,
            "font-family": T.fontMono,
            "font-size": 8.2,
          },
          entry.label
        );
        el(
          ink,
          "text",
          {
            x: U.r2(Math.min(cX + cW - 30, bx2 + 6)),
            y: U.r2(cy + 3),
            fill: exceedsQ ? T.terracotta : T.ink,
            "font-family": T.fontMono,
            "font-size": 8.1,
            "font-weight": 600,
          },
          U.fmt(entry.score, 2)
        );
      });

      refLines.forEach((rl) => {
        el(ink, "line", {
          x1: U.r2(rl.x),
          y1: U.r2(cY),
          x2: U.r2(rl.x),
          y2: U.r2(cY + cH),
          stroke: rl.col,
          "stroke-opacity": 0.92,
          "stroke-dasharray": rl.dash,
          "stroke-width": rl.width,
        });
      });

      const calloutFs = 7.9;
      const callouts = refLines
        .map((rl) => {
          const pw = Math.ceil(U.approxTextWidth(rl.label, calloutFs, true) + 12);
          const left = U.clamp(rl.x - pw / 2, cX, Math.max(cX, cX + cW - pw));
          return { rl, pw, left };
        })
        .sort((a, b) => a.rl.x - b.rl.x);

      for (let i = 1; i < callouts.length; i++) {
        const prev = callouts[i - 1];
        if (callouts[i].left < prev.left + prev.pw + 6) {
          callouts[i].left = prev.left + prev.pw + 6;
        }
      }
      if (callouts.length) {
        const last = callouts[callouts.length - 1];
        const over = last.left + last.pw - (cX + cW);
        if (over > 0) {
          last.left = Math.max(cX, last.left - over);
          for (let i = callouts.length - 2; i >= 0; i--) {
            const next = callouts[i + 1];
            if (callouts[i].left + callouts[i].pw + 6 > next.left) {
              callouts[i].left = Math.max(cX, next.left - callouts[i].pw - 6);
            }
          }
        }
      }

      const tagY = 4 + padTop;
      const tagH = 17;
      callouts.forEach((cp) => {
        const ax = U.clamp(cp.rl.x, cp.left + 6, cp.left + cp.pw - 6);
        el(ink, "line", {
          x1: U.r2(ax),
          y1: U.r2(tagY + tagH),
          x2: U.r2(cp.rl.x),
          y2: U.r2(cY),
          stroke: cp.rl.col,
          "stroke-opacity": 0.65,
          "stroke-width": 0.95,
        });
        el(ink, "rect", {
          x: U.r2(cp.left),
          y: U.r2(tagY),
          width: U.r2(cp.pw),
          height: tagH,
          rx: 1.5,
          fill: T.paper,
          stroke: cp.rl.col,
          "stroke-dasharray": cp.rl.dash ? "3 2" : null,
          "stroke-width": 0.9,
        });
        el(
          ink,
          "text",
          {
            x: U.r2(cp.left + cp.pw / 2),
            y: U.r2(tagY + 11.4),
            "text-anchor": "middle",
            fill: cp.rl.col,
            "font-family": T.fontMono,
            "font-size": calloutFs,
            "font-weight": 700,
          },
          cp.rl.label
        );
      });
    });

    if (hasLoo) {
      const looCenterY = cY + rowStep * 0.5;
      const looSorted = validLoo.slice().sort((a, b) => a - b);
      const minLooX = mapCX(looSorted[0]);
      const maxLooX = mapCX(looSorted[looSorted.length - 1]);

      if (looSorted.length >= 2) {
        panel.appendInk("loo-span", (ink) => {
          el(ink, "line", {
            x1: U.r2(minLooX),
            y1: U.r2(looCenterY),
            x2: U.r2(maxLooX),
            y2: U.r2(looCenterY),
            stroke: T.viridian,
            "stroke-opacity": 0.48,
            "stroke-width": 1.5,
          });
          const rangeTxt = U.fmt(looSorted[0], 2) + "–" + U.fmt(looSorted[looSorted.length - 1], 2);
          const rw = U.approxTextWidth(rangeTxt, 7.9, true);
          if (maxLooX + 10 + rw < cX + cW - 4) {
            el(
              ink,
              "text",
              {
                x: U.r2(maxLooX + 10),
                y: U.r2(looCenterY + 3),
                fill: T.viridian,
                "font-family": T.fontMono,
                "font-size": 7.9,
                "font-weight": 600,
              },
              rangeTxt
            );
          } else if (minLooX - 10 - rw > cX + 4) {
            el(
              ink,
              "text",
              {
                x: U.r2(minLooX - 10),
                y: U.r2(looCenterY + 3),
                "text-anchor": "end",
                fill: T.viridian,
                "font-family": T.fontMono,
                "font-size": 7.9,
                "font-weight": 600,
              },
              rangeTxt
            );
          }
        });
      }

      const maxJ = Math.min(6.5, Math.max(2.5, rowStep * 0.26));
      const lanes = [0, -maxJ * 0.65, maxJ * 0.65, -maxJ, maxJ];
      const laneLastX = lanes.map(() => -1e9);
      const rDia = Math.min(4.8, Math.max(3.4, rowStep * 0.19));

      looSorted.forEach((lv, idx) => {
        const lx = mapCX(lv);
        let laneIdx = 0;
        let bestGap = -1;
        for (let j = 0; j < lanes.length; j++) {
          const gapPx = lx - laneLastX[j];
          if (gapPx >= rDia * 2.1) {
            laneIdx = j;
            break;
          }
          if (gapPx > bestGap) {
            bestGap = gapPx;
            laneIdx = j;
          }
        }
        laneLastX[laneIdx] = lx;
        const ly = looCenterY + lanes[laneIdx];
        const eid = "loo:" + idx;
        activeEntities.push(eid);
        panel.syncEntity(eid, { x: lx, y: ly, contentKey: "dia:" + U.r2(rDia) + ":" + T.name }, (g) => {
          const pts =
            "0," +
            U.r2(-rDia) +
            " " +
            U.r2(rDia) +
            ",0 0," +
            U.r2(rDia) +
            " " +
            U.r2(-rDia) +
            ",0";
          el(g, "polygon", {
            points: pts,
            fill: T.viridian,
            "fill-opacity": 0.94,
            stroke: T.strata,
            "stroke-width": 0.9,
          });
        });
      });
    }

    panel.pruneEntities(activeEntities);
  }

  function renderConditioningPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(220, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(140, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const { sortedSweep, kappaW, activeRff, recRff, spuriousAny } = d;

    panel.clearInk();
    const activeEntities = [];

    if (!sortedSweep.length) {
      panel.mountFrame("empty-sw:" + w + "x" + h + ":" + T.name, (frame) => {
        drawPanelEmpty(
          frame,
          w,
          h,
          "No RFF dictionary sweep recorded (nominal κ(W) = " + U.fmtCompact(kappaW) + ")"
        );
      });
      panel.pruneEntities(activeEntities);
      return;
    }

    const swX = 56;
    const swY = 24;
    const swW = Math.max(120, w - swX - 48);
    const swH = Math.max(76, h - swY - 36);

    const logKappas = sortedSweep.map((item) => Math.log10(Math.max(1, U.safeNum(item.kappa_w, 1))));
    const lam2s = sortedSweep.map((item) => Math.abs(U.safeNum(item.lambda_2, 0)));
    const lkMax = Math.max(2.0, ...logKappas) * 1.24;
    const l2Max = Math.max(1.14, ...lam2s) * 1.1;

    const slotW = swW / Math.max(1, sortedSweep.length);
    const mapSwX = (i) => swX + (i + 0.5) * slotW;
    const mapLK = (v) => swY + swH - (U.clamp(v, 0, lkMax) / lkMax) * swH;
    const mapL2 = (v) => swY + swH - (U.clamp(v, 0, l2Max) / l2Max) * swH;
    const barW = U.clamp(slotW * 0.4, 12, 34);

    panel.mountFrame(
      "sw:" + w + "x" + h + ":" + sortedSweep.length + ":" + U.r2(lkMax) + ":" + U.r2(l2Max) + ":" + T.name,
      (frame) => {
        el(
          frame,
          "text",
          {
            x: U.r2(swX - 6),
            y: 12,
            "text-anchor": "end",
            fill: T.ochre,
            "font-family": T.fontMono,
            "font-size": 7.9,
            "font-weight": 700,
          },
          "log₁₀ κ(W)"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(swX + swW + 6),
            y: 12,
            fill: T.indigo,
            "font-family": T.fontMono,
            "font-size": 7.9,
            "font-weight": 700,
          },
          "|λ₂|"
        );

        const legItems = [
          { type: "box", lbl: "log₁₀ κ(W)", col: T.ochre },
          { type: "line", lbl: "|λ₂(D)|", col: T.indigo, dash: null },
          { type: "line", lbl: "|λ₂| = 1.0 stability", col: T.terracotta, dash: "4 3" },
        ];
        if (spuriousAny) legItems.push({ type: "box", lbl: "Spurious Jump", col: T.terracotta });
        if (recRff != null) legItems.push({ type: "dot", lbl: "Recommended D=" + recRff, col: T.viridian });

        let lx = swX + 6;
        const ly = 10;
        const legFs = 7.7;
        legItems.forEach((item) => {
          const itemW = 18 + U.approxTextWidth(item.lbl, legFs, true);
          if (lx + itemW > swX + swW - 4) return;
          if (item.type === "box") {
            el(frame, "rect", {
              x: U.r2(lx),
              y: ly - 4,
              width: 10,
              height: 7.5,
              rx: 1.2,
              fill: item.col,
              "fill-opacity": 0.34,
              stroke: item.col,
              "stroke-width": 0.9,
            });
          } else if (item.type === "dot") {
            el(frame, "circle", { cx: U.r2(lx + 5), cy: ly, r: 3.4, fill: item.col });
          } else {
            el(frame, "line", {
              x1: U.r2(lx),
              y1: ly,
              x2: U.r2(lx + 14),
              y2: ly,
              stroke: item.col,
              "stroke-width": 1.85,
              "stroke-dasharray": item.dash,
            });
          }
          el(
            frame,
            "text",
            {
              x: U.r2(lx + 17),
              y: ly + 2.8,
              fill: T.ink,
              "font-family": T.fontMono,
              "font-size": legFs,
            },
            item.lbl
          );
          lx += itemW + 16;
        });

        el(frame, "rect", {
          x: U.r2(swX),
          y: U.r2(swY),
          width: U.r2(swW),
          height: U.r2(swH),
          fill: T.strata,
          stroke: T.ruleSoft,
          "stroke-width": 0.75,
        });

        U.niceTicks(0, lkMax, 4).forEach((tv) => {
          const gy = mapLK(tv);
          if (gy < swY - 2 || gy > swY + swH + 2) return;
          el(frame, "line", {
            x1: U.r2(swX),
            y1: U.r2(gy),
            x2: U.r2(swX + swW),
            y2: U.r2(gy),
            stroke: T.ruleSoft,
            "stroke-width": 0.65,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(swX - 6),
              y: U.r2(gy + 3),
              "text-anchor": "end",
              fill: T.ochre,
              "font-family": T.fontMono,
              "font-size": 7.9,
            },
            U.fmt(tv, 1)
          );
        });

        [0, 0.5, 1.0].forEach((lv) => {
          const gy = mapL2(lv);
          if (gy < swY - 2 || gy > swY + swH + 2) return;
          el(
            frame,
            "text",
            {
              x: U.r2(swX + swW + 6),
              y: U.r2(gy + 3),
              fill: lv === 1.0 ? T.terracotta : T.indigo,
              "font-family": T.fontMono,
              "font-size": 7.9,
              "font-weight": lv === 1.0 ? 700 : 400,
            },
            U.fmt(lv, 1)
          );
        });

        const unitY = mapL2(1.0);
        el(frame, "line", {
          x1: U.r2(swX),
          y1: U.r2(unitY),
          x2: U.r2(swX + swW),
          y2: U.r2(unitY),
          stroke: T.terracotta,
          "stroke-opacity": 0.72,
          "stroke-dasharray": "4 3",
          "stroke-width": 1.15,
        });

        el(frame, "line", {
          x1: U.r2(swX),
          y1: U.r2(swY + swH),
          x2: U.r2(swX + swW),
          y2: U.r2(swY + swH),
          stroke: T.inkMuted,
          "stroke-width": 0.85,
        });
        el(frame, "line", {
          x1: U.r2(swX),
          y1: U.r2(swY),
          x2: U.r2(swX),
          y2: U.r2(swY + swH),
          stroke: T.ochre,
          "stroke-width": 0.85,
        });
        el(frame, "line", {
          x1: U.r2(swX + swW),
          y1: U.r2(swY),
          x2: U.r2(swX + swW),
          y2: U.r2(swY + swH),
          stroke: T.indigo,
          "stroke-width": 0.85,
        });
      }
    );

    const l2Pts = [];
    panel.appendInk("sw-bars", (ink) => {
      sortedSweep.forEach((item, idx) => {
        const cxBar = mapSwX(idx);
        const lk = logKappas[idx];
        const l2 = lam2s[idx];
        const by = mapLK(lk);
        const bh = Math.max(2, swY + swH - by);
        const warn = !!item.spurious_warning;
        const isActive = activeRff != null && Number(item.num_rff) === activeRff;
        const isRec = recRff != null && Number(item.num_rff) === recRff;
        const barCol = warn ? T.terracotta : isRec ? T.viridian : T.ochre;
        const dotY = mapL2(l2);

        el(ink, "rect", {
          x: U.r2(cxBar - barW / 2),
          y: U.r2(by),
          width: U.r2(barW),
          height: U.r2(bh),
          rx: 1.5,
          fill: barCol,
          "fill-opacity": warn ? 0.42 : isActive || isRec ? 0.36 : 0.25,
          stroke: barCol,
          "stroke-opacity": 0.9,
          "stroke-width": warn || isActive || isRec ? 1.4 : 0.95,
        });

        let xLbl = "D=" + item.num_rff;
        if (isActive && isRec) xLbl += " (act·rec)";
        else if (isActive) xLbl += " (active)";
        else if (isRec) xLbl += " (rec)";

        el(
          ink,
          "text",
          {
            x: U.r2(cxBar),
            y: U.r2(swY + swH + 14),
            "text-anchor": "middle",
            fill: warn ? T.terracotta : isRec ? T.viridian : isActive ? T.inkStrong : T.ink,
            "font-family": T.fontMono,
            "font-size": sortedSweep.length <= 8 ? 8.3 : 7.8,
            "font-weight": warn || isActive || isRec ? 700 : 500,
          },
          xLbl
        );
        if (item.effective_rank != null) {
          el(
            ink,
            "text",
            {
              x: U.r2(cxBar),
              y: U.r2(swY + swH + 26),
              "text-anchor": "middle",
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.6,
            },
            "r=" + U.fmt(item.effective_rank, 1)
          );
        }

        if (warn) {
          const spurY =
            Math.abs(by - 6 - dotY) < 12 && bh >= 22
              ? by + 13
              : Math.max(swY + 10, Math.min(by, dotY) - 7);
          el(
            ink,
            "text",
            {
              x: U.r2(cxBar),
              y: U.r2(spurY),
              "text-anchor": "middle",
              fill: T.terracotta,
              "font-family": T.fontMono,
              "font-size": 7.4,
              "font-weight": 700,
            },
            "SPURIOUS"
          );
        } else if (isRec && by - 6 > swY + 10 && Math.abs(by - 6 - dotY) > 14) {
          el(
            ink,
            "text",
            {
              x: U.r2(cxBar),
              y: U.r2(by - 6),
              "text-anchor": "middle",
              fill: T.viridian,
              "font-family": T.fontMono,
              "font-size": 7.5,
              "font-weight": 700,
            },
            "REC · κ=" + U.fmt(item.kappa_w, 1)
          );
        } else if (item.kappa_w != null && by - 6 > swY + 10 && Math.abs(by - 6 - dotY) > 14) {
          el(
            ink,
            "text",
            {
              x: U.r2(cxBar),
              y: U.r2(by - 6),
              "text-anchor": "middle",
              fill: T.ochre,
              "font-family": T.fontMono,
              "font-size": 7.6,
            },
            "κ=" + U.fmt(item.kappa_w, 1)
          );
        }

        l2Pts.push({ x: cxBar, y: dotY, warn, isRec, rff: item.num_rff });
      });

      if (l2Pts.length >= 2) {
        el(ink, "path", {
          d: U.polylinePath(l2Pts.map((p) => [p.x, p.y])),
          fill: "none",
          stroke: T.indigo,
          "stroke-width": 2.1,
          "stroke-linejoin": "round",
        });
      }
    });

    l2Pts.forEach((pt) => {
      const eid = "rff:" + pt.rff;
      activeEntities.push(eid);
      panel.syncEntity(
        eid,
        { x: pt.x, y: pt.y, contentKey: (pt.warn ? "W" : pt.isRec ? "R" : "N") + ":" + T.name },
        (g) => {
          el(g, "circle", {
            cx: 0,
            cy: 0,
            r: 3.7,
            fill: pt.warn ? T.terracotta : pt.isRec ? T.viridian : T.indigo,
            stroke: T.strata,
            "stroke-width": 1.1,
          });
        }
      );
    });

    panel.pruneEntities(activeEntities);
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const width = Math.max(640, U.safeNum(cfg.width, 1200));
    const height = Math.max(520, U.safeNum(cfg.height, 760));
    const isDossier = String(cfg.density || "").toLowerCase() === "dossier" || height >= 940;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "conformal" });

    const d = extractContext(bundle, st);
    const metaRight = d.isExchangeable
      ? "FORMAL SPLIT CP · 1−δ  ·  ARXIV:2610.28285"
      : "SINGLE-TRACE EMPIRICAL · NON-EXCHANGEABLE  ·  2610.28285";

    Glyphs.drawMasthead(svg, width, {
      plateId: "PLATE IV",
      domainTag: "CONFORMAL KOOPMAN CERTIFICATION",
      title: "Conformal Koopman Certification & Conditioning",
      subtitle:
        (d.meta.title ? U.trunc(d.meta.title, 48) + " — " : "") +
        "Split CP envelope, Cor. 1 deadlines & §IV-4 conditioning",
      metaRight,
      kpiCellWidth: 108,
      kpis: [
        {
          label: "CALIBRATION",
          value: d.isExchangeable ? "SPLIT CP" : "EMPIRICAL",
          accent: d.isExchangeable ? T.viridian : T.ochre,
          valueColor: d.isExchangeable ? T.viridian : T.ochre,
        },
        {
          label: "SPECTRAL ρ̂",
          value: U.fmt(d.rhoHat, 3),
          accent: d.isContractive ? T.viridian : T.terracotta,
          valueColor: d.isContractive ? T.viridian : T.terracotta,
        },
        {
          label: "QUANTILE q",
          value: U.fmt(d.qPlot, 2) + (d.isEmpMax ? "*" : ""),
          accent: d.isExchangeable ? T.indigo : T.ochre,
          valueColor: d.isExchangeable ? T.indigo : T.ochre,
        },
        {
          label: "COND κ(W)",
          value: U.fmtCompact(d.kappaW),
          accent: d.spurious ? T.terracotta : T.ochre,
          valueColor: d.spurious ? T.terracotta : T.inkStrong,
        },
      ],
    });

    const m = 40;
    const totalW = width - m * 2;
    const gap = 32;
    const colW = (totalW - gap) / 2;
    const leftX = m;
    const rightX = m + colW + gap;
    const midX = m + colW + gap / 2;

    if (!d.normDis.length && !d.cpEnv.length && !d.deadlines.length && !d.sweep.length) {
      const ep = PanelEngine.createLayeredPanel(svg, {
        id: "conformal-empty",
        x: m,
        y: 120,
        width: totalW,
        height: Math.max(120, height - 170),
      });
      ep.mountFrame("empty", (frame) => {
        drawPanelEmpty(frame, totalW, Math.max(120, height - 170), "No conformal certification telemetry available");
      });
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "PROVENANCE: Dey & Marchetti Conformal Koopman (arXiv:2610.28285) · Thm 1 Decay · Cor 1 Deadlines · Eq. 4–5 LOO · §IV-4 Conditioning",
        "KLENS · ARCHIVAL OBSERVATORY"
      );
      return svg;
    }

    const bodyTop = 118;
    const bodyBottom = height - 46;
    const bodyH = Math.max(360, bodyBottom - bodyTop);

    const panelANote = "δ=" + U.fmt(d.deltaVal, 2) + " · n_cal=" + d.nCal;
    const panelBTitle = d.isContractive
      ? "Corollary 1 Simultaneous Deadlines"
      : "Counterfactual Contraction Sensitivity";
    const panelBNote = d.isContractive
      ? "T̂_CK(ε) · Contractive |λ₂|=" + U.fmt(d.rhoHat, 3) + " < 1"
      : "T(0.05; ρ) · Uncertified |λ₂|=" + U.fmt(d.rhoHat, 3) + " ≥ 1";
    const panelCNote =
      (d.isExchangeable ? "Split CP (exchangeable)" : "Single-trace rolling (non-exch.)") +
      " · n=" +
      d.nCal +
      " · " +
      (d.isEmpMax
        ? "q_emp max (formal q = ∞, n < " + d.minNExact + ")"
        : "q_exact=" + U.fmt(d.cData.q_primary_exact, 2));
    const panelDNote = d.sortedSweep.length
      ? d.sortedSweep.length +
        " sizes · Active D=" +
        (d.activeRff != null ? d.activeRff : "—") +
        (d.spuriousAny
          ? " · Spurious flagged" + (d.recRff != null ? " (Rec D=" + d.recRff + ")" : "")
          : " · Condition stable")
      : "Nominal κ(W) only";

    if (!isDossier) {
      const rowGap = 16;
      const row1H = Math.round((bodyH - rowGap) * 0.61);
      const row2H = bodyH - rowGap - row1H;
      const row1Y = bodyTop;
      const row2Y = row1Y + row1H + rowGap;

      el(svg, "line", {
        x1: U.r2(midX),
        y1: U.r2(row1Y + 6),
        x2: U.r2(midX),
        y2: U.r2(row1Y + row1H),
        stroke: T.rule,
        "stroke-width": 0.75,
      });

      const yA = Glyphs.drawSectionHeader(svg, leftX, row1Y, colW, "A", "Log-Scale Decay Envelope (Thm 1)", panelANote);
      const pA = PanelEngine.createLayeredPanel(svg, {
        id: "conformal-envelope",
        x: leftX,
        y: yA + 2,
        width: colW,
        height: row1H - (yA - row1Y) - 2,
      });
      renderEnvelopePanel(pA, bundle, st, { width: pA.rect.width, height: pA.rect.height });

      const yB = Glyphs.drawSectionHeader(svg, rightX, row1Y, colW, "B", panelBTitle, panelBNote);
      const pB = PanelEngine.createLayeredPanel(svg, {
        id: "conformal-corollary1",
        x: rightX,
        y: yB + 2,
        width: colW,
        height: row1H - (yB - row1Y) - 2,
      });
      renderCorollaryPanel(pB, bundle, st, { width: pB.rect.width, height: pB.rect.height });

      const yC = Glyphs.drawSectionHeader(
        svg,
        leftX,
        row2Y,
        totalW,
        "C",
        "§IV-4 RFF Dictionary Conditioning Sweep",
        panelDNote
      );
      const pC = PanelEngine.createLayeredPanel(svg, {
        id: "conformal-conditioning",
        x: leftX,
        y: yC + 2,
        width: totalW,
        height: row2H - (yC - row2Y) - 2,
      });
      renderConditioningPanel(pC, bundle, st, { width: pC.rect.width, height: pC.rect.height });

      Glyphs.drawColophon(
        svg,
        width,
        height,
        "PROVENANCE: Dey & Marchetti Conformal Koopman (arXiv:2610.28285) · Thm 1 Decay · Cor 1 Deadlines · §IV-4 Conditioning",
        "KLENS · ARCHIVAL OBSERVATORY"
      );
      return svg;
    }

    const rowGap = 16;
    const usableH = bodyH - rowGap * 2;
    const row1H = Math.round(usableH * 0.378);
    const row2H = Math.round(usableH * 0.342);
    const row3H = usableH - row1H - row2H;
    const row1Y = bodyTop;
    const row2Y = row1Y + row1H + rowGap;
    const row3Y = row2Y + row2H + rowGap;

    el(svg, "line", {
      x1: U.r2(midX),
      y1: U.r2(row1Y + 6),
      x2: U.r2(midX),
      y2: U.r2(row1Y + row1H),
      stroke: T.rule,
      "stroke-width": 0.75,
    });

    const yA = Glyphs.drawSectionHeader(svg, leftX, row1Y, colW, "A", "Log-Scale Decay Envelope (Thm 1)", panelANote);
    const pA = PanelEngine.createLayeredPanel(svg, {
      id: "conformal-envelope",
      x: leftX,
      y: yA + 2,
      width: colW,
      height: row1H - (yA - row1Y) - 2,
    });
    renderEnvelopePanel(pA, bundle, st, { width: pA.rect.width, height: pA.rect.height });

    const yB = Glyphs.drawSectionHeader(svg, rightX, row1Y, colW, "B", panelBTitle, panelBNote);
    const pB = PanelEngine.createLayeredPanel(svg, {
      id: "conformal-corollary1",
      x: rightX,
      y: yB + 2,
      width: colW,
      height: row1H - (yB - row1Y) - 2,
    });
    renderCorollaryPanel(pB, bundle, st, { width: pB.rect.width, height: pB.rect.height });

    const yC = Glyphs.drawSectionHeader(
      svg,
      leftX,
      row2Y,
      totalW,
      "C",
      "Nonconformity Score Distribution & LOO Perturbations (Eq. 4–5)",
      panelCNote
    );
    const pC = PanelEngine.createLayeredPanel(svg, {
      id: "conformal-nonconformity",
      x: leftX,
      y: yC + 2,
      width: totalW,
      height: row2H - (yC - row2Y) - 2,
    });
    renderNonconformityPanel(pC, bundle, st, {
      width: pC.rect.width,
      height: pC.rect.height,
      inBroadsheet: true,
    });

    const yD = Glyphs.drawSectionHeader(
      svg,
      leftX,
      row3Y,
      totalW,
      "D",
      "§IV-4 RFF Dictionary Conditioning Sweep",
      panelDNote
    );
    const pD = PanelEngine.createLayeredPanel(svg, {
      id: "conformal-conditioning",
      x: leftX,
      y: yD + 2,
      width: totalW,
      height: row3H - (yD - row3Y) - 2,
    });
    renderConditioningPanel(pD, bundle, st, { width: pD.rect.width, height: pD.rect.height });

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "PROVENANCE: Dey & Marchetti Conformal Koopman (arXiv:2610.28285) · Thm 1 Decay · Cor 1 Deadlines · Eq. 4–5 LOO · §IV-4 Conditioning",
      "KLENS · ARCHIVAL OBSERVATORY"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("conformal", "envelope", renderEnvelopePanel, {
      letter: "A",
      title: "Log-Scale Decay Envelope (Thm 1)",
      rightNote: "Dey & Marchetti 2610.28285",
      width: 640,
      height: 420,
    });
    Panels.register("conformal", "corollary1", renderCorollaryPanel, {
      letter: "B",
      title: "Corollary 1 Deadlines & Counterfactual Sensitivity",
      rightNote: "T̂_CK(ε) · T(0.05; ρ) · 2610.28285",
      width: 640,
      height: 420,
    });
    Panels.register("conformal", "nonconformity", renderNonconformityPanel, {
      letter: "C",
      title: "Nonconformity Score Distribution & LOO (Eq. 4–5)",
      rightNote: "s(ζ) = max d_k / (ρ̂^k d_0)",
      width: 900,
      height: 360,
    });
    Panels.register("conformal", "conditioning", renderConditioningPanel, {
      letter: "D",
      title: "§IV-4 RFF Dictionary Conditioning Sweep",
      rightNote: "κ(W) & |λ₂(D)|",
      width: 900,
      height: 320,
    });
  }

  return {
    render,
    panels: {
      envelope: renderEnvelopePanel,
      corollary1: renderCorollaryPanel,
      nonconformity: renderNonconformityPanel,
      conditioning: renderConditioningPanel,
    },
  };
});
