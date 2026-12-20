(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.integrity = mod;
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
    const a = String(arch || "");
    if (a.includes("Holdout")) return T.aubergine;
    if (a.includes("Conceder")) return T.viridian;
    if (a.includes("Balanced")) return T.indigo;
    if (a.includes("Drifter")) return T.terracotta;
    return T.stone;
  }

  function resolveStanceProvenance(bundle, iData) {
    const prov = (bundle && bundle.provenance) || {};
    const tel = prov.hybrid_nli_telemetry || {};
    const provSrc = String(tel.stance_source || "").toLowerCase();
    const dataSrc = String((iData && iData.stance_source) || "").toLowerCase();
    const hasProp = Boolean(tel.proposition && String(tel.proposition).trim());

    if (
      provSrc === "nli_explicit" ||
      dataSrc === "nli_explicit" ||
      (dataSrc === "nli_polarity" && hasProp)
    ) {
      return {
        key: "nli_explicit",
        label: "NLI Explicit",
        shortLabel: "NLI Explicit",
        color: T.viridian,
        soft: T.viridianSoft,
        caution: false,
      };
    }
    if (
      provSrc === "nli_auto_anchors" ||
      dataSrc === "nli_auto_anchors" ||
      dataSrc === "nli_polarity" ||
      tel.enabled === true
    ) {
      return {
        key: "nli_auto_anchors",
        label: "NLI Auto R1 Anchors",
        shortLabel: "NLI Auto R1",
        color: T.ochre,
        soft: T.ochreSoft,
        caution: false,
      };
    }
    return {
      key: "svd_fallback",
      label: "SVD Fallback · Negation-Blind",
      shortLabel: "SVD · Negation-Blind",
      color: T.stone,
      soft: T.stoneSoft,
      caution: true,
    };
  }

  function resolveMarginCalibration(decMargin) {
    const raw = String((decMargin && decMargin.calibration_mode) || "single_trace_empirical").toLowerCase();
    if (raw.includes("split") || raw.includes("cross")) {
      return {
        isCrossSession: true,
        label: "cross-session (split_cp_sessions)",
        color: T.viridian,
        soft: T.viridianSoft,
      };
    }
    return {
      isCrossSession: false,
      label: "in-session (single_trace_empirical)",
      color: T.ochre,
      soft: T.ochreSoft,
    };
  }

  function extractContext(bundle, state) {
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const iData = (b.lenses && b.lenses.integrity) || {};
    const focusSet = U.normalizeFocus(st.focus);
    const time = U.resolveTime(b, st);
    const roundsArr = Array.isArray(iData.rounds) ? iData.rounds : [];
    const novelty = Array.isArray(iData.round_novelty_rates) ? iData.round_novelty_rates : [];
    const novMargins = Array.isArray(iData.round_novelty_margins) ? iData.round_novelty_margins : [];
    const normDis = Array.isArray(iData.normalized_disagreement) ? iData.normalized_disagreement : [];
    const transitions = Array.isArray(iData.round_transitions) ? iData.round_transitions : [];
    const totals = iData.totals || {};
    const decMargin = iData.decision_margin || {};
    const profiles = Array.isArray(iData.agent_profiles) ? iData.agent_profiles : [];
    const fcRisk = U.clamp(U.safeNum(iData.false_consensus_risk, 0), 0, 1);
    const verdict = String(
      iData.integrity_verdict ||
        (iData.ecp_round != null
          ? "Evidence Saturated (ECP at " + formatRoundTag(iData.ecp_round, 0) + ")"
          : fcRisk >= 0.65
            ? "Evidence Saturation Elevated"
            : "Active Dissent Preserved")
    );
    const echoNum = U.safeNum(totals.echo_share, 0);
    const echoShare = totals.echo_share != null ? Math.round(echoNum * 100) + "%" : "—";
    const stanceProv = resolveStanceProvenance(b, iData);
    return {
      bundle: b,
      st,
      meta,
      iData,
      focusSet,
      time,
      roundsArr,
      novelty,
      novMargins,
      normDis,
      transitions,
      totals,
      decMargin,
      profiles,
      fcRisk,
      verdict,
      echoNum,
      echoShare,
      stanceProv,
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

  function renderNoveltyPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(180, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(150, U.safeNum(cfg.height, panel.rect.height));
    const ctxData = extractContext(bundle, state);
    const { iData, roundsArr, novelty, novMargins, normDis, fcRisk, verdict, time } = ctxData;
    const nPts = Math.max(roundsArr.length, novelty.length, novMargins.length, normDis.length);
    const ecpIdx = resolveEcpIdx(iData.ecp_round, roundsArr);
    const isElevated = fcRisk >= 0.35 || iData.ecp_round != null;
    const meterCol = isElevated ? T.ochre : T.viridian;

    panel.clearInk();
    const activeEntities = [];

    if (nPts < 2) {
      panel.mountFrame("empty:" + w + "x" + h + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "Insufficient round history for evidence novelty audit");
      });
      panel.pruneEntities(activeEntities);
      return;
    }

    const gaugeH = 52;
    const legY = 10;
    const plotX = 40;
    const plotY = 22;
    const plotW = Math.max(120, w - 78);
    const plotH = Math.max(82, h - plotY - gaugeH - 22);
    const maxNormDis = Math.max(0.1, ...normDis.map((v) => U.safeNum(v, 0)));
    const rightMax = Math.max(1.35, maxNormDis * 1.18);
    const leftMax = 110;
    const tauVal =
      iData.novelty_threshold != null && Number.isFinite(Number(iData.novelty_threshold))
        ? Number(iData.novelty_threshold)
        : null;

    const mapTX = (i) => plotX + (i / Math.max(1, nPts - 1)) * plotW;
    const mapLeftY = (pct) =>
      plotY + plotH - (U.clamp(U.safeNum(pct, 0), 0, leftMax) / leftMax) * plotH;
    const mapRightY = (v) =>
      plotY + plotH - (U.clamp(U.safeNum(v, 0), 0, rightMax) / rightMax) * plotH;

    const frameSig =
      "nov:" + w + "x" + h + ":" + nPts + ":" + U.r2(rightMax) + ":" + U.r2(fcRisk) + ":" + T.name;

    panel.mountFrame(frameSig, (frame) => {
      el(frame, "rect", {
        x: U.r2(plotX),
        y: U.r2(plotY),
        width: U.r2(plotW),
        height: U.r2(plotH),
        fill: T.strata,
        stroke: T.ruleSoft,
        "stroke-width": 0.75,
      });

      const legItems = [
        { label: "Novel Rate (%)", col: T.viridian, dash: null },
        { label: "Margin 1−s_max (%)", col: T.indigo, dash: "4 2.5" },
        { label: "Disagreement d_k/d_0", col: T.inkStrong, dash: "2 2.2" },
      ];
      let lx = plotX;
      const legFs = w < 460 ? 7.6 : 8.0;
      legItems.forEach((li) => {
        el(frame, "line", {
          x1: U.r2(lx),
          y1: U.r2(legY),
          x2: U.r2(lx + 15),
          y2: U.r2(legY),
          stroke: li.col,
          "stroke-width": 1.9,
          "stroke-dasharray": li.dash,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(lx + 19),
            y: U.r2(legY + 3),
            fill: li.col,
            "font-family": T.fontMono,
            "font-size": legFs,
            "font-weight": 700,
          },
          li.label
        );
        lx += 19 + U.approxTextWidth(li.label, legFs, true) + 14;
      });

      [0, 25, 50, 75, 100].forEach((pct) => {
        const gy = mapLeftY(pct);
        el(frame, "line", {
          x1: U.r2(plotX),
          y1: U.r2(gy),
          x2: U.r2(plotX + plotW),
          y2: U.r2(gy),
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(plotX - 6),
            y: U.r2(gy + 3),
            "text-anchor": "end",
            fill: T.viridian,
            "font-family": T.fontMono,
            "font-size": 7.9,
          },
          pct + "%"
        );
      });

      [0, 0.33, 0.66, 1.0].forEach((frac) => {
        const val = rightMax * frac;
        const gy = plotY + plotH * (1 - frac);
        el(
          frame,
          "text",
          {
            x: U.r2(plotX + plotW + 6),
            y: U.r2(gy + 3),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.9,
          },
          U.fmt(val, 1)
        );
      });

      el(frame, "line", {
        x1: U.r2(plotX),
        y1: U.r2(plotY + plotH),
        x2: U.r2(plotX + plotW),
        y2: U.r2(plotY + plotH),
        stroke: T.inkMuted,
        "stroke-width": 0.85,
      });
      el(frame, "line", {
        x1: U.r2(plotX),
        y1: U.r2(plotY),
        x2: U.r2(plotX),
        y2: U.r2(plotY + plotH),
        stroke: T.viridian,
        "stroke-width": 0.85,
      });
      el(frame, "line", {
        x1: U.r2(plotX + plotW),
        y1: U.r2(plotY),
        x2: U.r2(plotX + plotW),
        y2: U.r2(plotY + plotH),
        stroke: T.inkMuted,
        "stroke-width": 0.85,
      });

      const xTicks =
        nPts <= 12
          ? Array.from({ length: nPts }, (_, i) => i)
          : U.sampleIndices(nPts, 8, [
              ecpIdx >= 0 ? ecpIdx : 0,
              Math.min(nPts - 1, time.nowIdx),
            ]);
      xTicks.forEach((ri) => {
        const isEcp = ri === ecpIdx;
        const isNow = ri === time.nowIdx;
        el(
          frame,
          "text",
          {
            x: U.r2(mapTX(ri)),
            y: U.r2(plotY + plotH + 14),
            "text-anchor": "middle",
            fill: isEcp ? T.ochre : isNow ? T.ochre : T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.0,
            "font-weight": isEcp || isNow ? 700 : 500,
          },
          formatRoundTag(roundsArr[ri], ri)
        );
      });

      const gaugeY = plotY + plotH + 28;
      const trackY = gaugeY + 8;
      const trackH = 6.5;
      const meterW = w;
      const rightTxt = U.trunc(verdict, 34) + " · " + U.fmt(fcRisk, 2);

      el(
        frame,
        "text",
        {
          x: 0,
          y: U.r2(gaugeY),
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.9,
          "font-weight": 700,
          "letter-spacing": "0.08em",
        },
        "EVIDENCE SATURATION INDEX"
      );
      el(
        frame,
        "text",
        {
          x: U.r2(meterW),
          y: U.r2(gaugeY),
          "text-anchor": "end",
          fill: meterCol,
          "font-family": T.fontMono,
          "font-size": 8.2,
          "font-weight": 700,
        },
        rightTxt
      );

      el(frame, "rect", {
        x: 0,
        y: U.r2(trackY),
        width: U.r2(meterW),
        height: trackH,
        rx: 2,
        fill: T.stoneSoft,
      });
      el(frame, "rect", {
        x: 0,
        y: U.r2(trackY),
        width: U.r2(meterW * 0.35),
        height: trackH,
        rx: 2,
        fill: T.viridian,
        "fill-opacity": 0.28,
      });
      el(frame, "rect", {
        x: U.r2(meterW * 0.35),
        y: U.r2(trackY),
        width: U.r2(meterW * 0.3),
        height: trackH,
        fill: T.ochre,
        "fill-opacity": 0.28,
      });
      el(frame, "rect", {
        x: U.r2(meterW * 0.65),
        y: U.r2(trackY),
        width: U.r2(meterW * 0.35),
        height: trackH,
        rx: 2,
        fill: T.ochre,
        "fill-opacity": 0.48,
      });

      const watchX = meterW * 0.65;
      el(frame, "line", {
        x1: U.r2(watchX),
        y1: U.r2(trackY - 3),
        x2: U.r2(watchX),
        y2: U.r2(trackY + trackH + 4),
        stroke: T.ochre,
        "stroke-width": 1.1,
        "stroke-dasharray": "2 1.5",
      });
      el(
        frame,
        "text",
        {
          x: U.r2(watchX + 4),
          y: U.r2(trackY + trackH + 13),
          fill: T.ochre,
          "font-family": T.fontMono,
          "font-size": 7.4,
          "font-weight": 600,
        },
        "0.65 saturation watch"
      );
      el(
        frame,
        "text",
        {
          x: 0,
          y: U.r2(trackY + trackH + 13),
          fill: T.inkFaint,
          "font-family": T.fontMono,
          "font-size": 7.4,
        },
        "0.00"
      );
      el(
        frame,
        "text",
        {
          x: U.r2(meterW),
          y: U.r2(trackY + trackH + 13),
          "text-anchor": "end",
          fill: T.inkFaint,
          "font-family": T.fontMono,
          "font-size": 7.4,
        },
        "1.00"
      );
    });

    const novPts = novelty.map((v, i) => [mapTX(i), mapLeftY(U.safeNum(v, 0) * 100)]);
    const marginPts = novMargins.map((v, i) => [mapTX(i), mapLeftY(U.safeNum(v, 0) * 100)]);
    const disPts = normDis.map((v, i) => [mapTX(i), mapRightY(U.safeNum(v, 0))]);
    const ecpX = ecpIdx >= 0 && ecpIdx < nPts ? mapTX(ecpIdx) : null;

    panel.appendInk("curves", (ink) => {
      if (novPts.length >= 2) {
        const areaPts = [
          U.r2(novPts[0][0]) + "," + U.r2(plotY + plotH),
          ...novPts.map((pt) => U.r2(pt[0]) + "," + U.r2(pt[1])),
          U.r2(novPts[novPts.length - 1][0]) + "," + U.r2(plotY + plotH),
        ].join(" ");
        el(ink, "polygon", { points: areaPts, fill: T.viridian, "fill-opacity": 0.1 });
        el(ink, "path", {
          d: U.polylinePath(novPts),
          fill: "none",
          stroke: T.viridian,
          "stroke-width": 2.1,
          "stroke-linejoin": "round",
        });
      }

      if (marginPts.length >= 2) {
        el(ink, "path", {
          d: U.polylinePath(marginPts),
          fill: "none",
          stroke: T.indigo,
          "stroke-width": 1.65,
          "stroke-dasharray": "5 3",
          "stroke-linejoin": "round",
        });
      }

      if (tauVal != null) {
        const tauPct = tauVal <= 1.5 ? tauVal * 100 : tauVal;
        const tauY = mapLeftY(tauPct);
        if (tauY >= plotY && tauY <= plotY + plotH) {
          el(ink, "line", {
            x1: U.r2(plotX),
            y1: U.r2(tauY),
            x2: U.r2(plotX + plotW),
            y2: U.r2(tauY),
            stroke: T.viridian,
            "stroke-width": 0.9,
            "stroke-dasharray": "4 3",
            "stroke-opacity": 0.72,
          });
          const tauLbl = "τ_nov=" + U.fmt(tauVal, 2);
          const lblY = tauY + 11 <= plotY + plotH - 4 ? tauY + 10.5 : tauY - 4;
          const lblX = ecpX != null && ecpX > plotX + plotW - 76 ? plotX + 4 : plotX + plotW - 4;
          const anchor = ecpX != null && ecpX > plotX + plotW - 76 ? "start" : "end";
          el(
            ink,
            "text",
            {
              x: U.r2(lblX),
              y: U.r2(lblY),
              "text-anchor": anchor,
              fill: T.viridian,
              "font-family": T.fontMono,
              "font-size": 7.8,
            },
            tauLbl
          );
        }
      }

      if (disPts.length >= 2) {
        el(ink, "path", {
          d: U.polylinePath(disPts),
          fill: "none",
          stroke: T.inkStrong,
          "stroke-width": 1.65,
          "stroke-dasharray": "2 2.5",
          "stroke-linejoin": "round",
        });
      }

      const stride = Math.max(1, Math.ceil(nPts / 16));
      for (let i = 0; i < novPts.length; i += stride) {
        el(ink, "circle", {
          cx: U.r2(novPts[i][0]),
          cy: U.r2(novPts[i][1]),
          r: 3.0,
          fill: T.viridian,
          stroke: T.strata,
          "stroke-width": 0.9,
        });
      }
      for (let i = 0; i < marginPts.length; i += stride) {
        el(ink, "rect", {
          x: U.r2(marginPts[i][0] - 2.3),
          y: U.r2(marginPts[i][1] - 2.3),
          width: 4.6,
          height: 4.6,
          fill: T.indigo,
          stroke: T.strata,
          "stroke-width": 0.75,
        });
      }
      for (let i = 0; i < disPts.length; i += stride) {
        el(ink, "polygon", {
          points: trianglePoints(disPts[i][0], disPts[i][1], 3.2),
          fill: T.inkStrong,
          stroke: T.strata,
          "stroke-width": 0.7,
        });
      }

      if (time.nowIdx < nPts && time.nowIdx !== ecpIdx) {
        const nx = mapTX(time.nowIdx);
        el(ink, "line", {
          x1: U.r2(nx),
          y1: U.r2(plotY),
          x2: U.r2(nx),
          y2: U.r2(plotY + plotH),
          stroke: T.ochre,
          "stroke-opacity": 0.45,
          "stroke-dasharray": "2 3",
          "stroke-width": 1.0,
        });
      }
    });

    if (ecpX != null) {
      activeEntities.push("ecp-marker");
      panel.syncEntity(
        "ecp-marker",
        { x: ecpX, y: plotY, contentKey: "ecp:" + ecpIdx + ":" + T.name },
        (g) => {
          el(g, "line", {
            x1: 0,
            y1: 0,
            x2: 0,
            y2: U.r2(plotH),
            stroke: T.ochre,
            "stroke-width": 1.6,
            "stroke-dasharray": "5 2.5 1.5 2.5",
          });
          const ecpTxt = "ECP " + formatRoundTag(roundsArr[ecpIdx], ecpIdx);
          const tagW = Math.ceil(U.approxTextWidth(ecpTxt, 8.0, true) + 10);
          const toLeft = ecpX + 5 + tagW > plotX + plotW - 4;
          const bx = toLeft ? -tagW - 5 : 5;
          el(g, "rect", {
            x: U.r2(bx),
            y: 5,
            width: U.r2(tagW),
            height: 15,
            rx: 1.5,
            fill: T.ochreSoft,
            stroke: T.ochre,
            "stroke-width": 0.85,
          });
          el(
            g,
            "text",
            {
              x: U.r2(bx + tagW / 2),
              y: 15.2,
              "text-anchor": "middle",
              fill: T.ochre,
              "font-family": T.fontMono,
              "font-size": 8.0,
              "font-weight": 700,
            },
            ecpTxt
          );
        }
      );
    }

    const gaugeY = plotY + plotH + 28;
    const needleX = U.clamp(fcRisk, 0, 1) * w;
    activeEntities.push("sat-needle");
    panel.syncEntity(
      "sat-needle",
      { x: needleX, y: gaugeY + 8, contentKey: "needle:" + U.r2(fcRisk) + ":" + T.name },
      (g) => {
        el(g, "rect", {
          x: -2.8,
          y: -3.5,
          width: 5.6,
          height: 13.5,
          rx: 1.5,
          fill: meterCol,
          stroke: T.inkStrong,
          "stroke-width": 0.9,
        });
      }
    );

    panel.pruneEntities(activeEntities);
  }

  function renderMovesPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(180, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(150, U.safeNum(cfg.height, panel.rect.height));
    const ctxData = extractContext(bundle, state);
    const { iData, transitions, totals, roundsArr, time } = ctxData;

    panel.clearInk();
    panel.pruneEntities([]);

    if (!transitions.length) {
      panel.mountFrame("empty-moves:" + w + "x" + h + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "No round-by-round stance transitions recorded");
      });
      return;
    }

    const ecpRoundStr = iData.ecp_round != null ? String(iData.ecp_round).replace(/^R/i, "") : null;
    const ecpRawIdx =
      ecpRoundStr != null
        ? transitions.findIndex((tr) => String(tr.round).replace(/^R/i, "") === ecpRoundStr)
        : -1;
    const nowRoundStr =
      roundsArr[time.nowIdx] != null ? String(roundsArr[time.nowIdx]).replace(/^R/i, "") : null;
    const nowRawIdx =
      nowRoundStr != null
        ? transitions.findIndex((tr) => String(tr.round).replace(/^R/i, "") === nowRoundStr)
        : -1;

    const picked =
      transitions.length > 24
        ? U.sampleIndices(transitions.length, 24, [
            ...(ecpRawIdx >= 0 ? [ecpRawIdx] : []),
            ...(nowRawIdx >= 0 ? [nowRawIdx] : []),
          ])
        : transitions.map((_, i) => i);

    const rows = picked.map((idx) => {
      const tr = transitions[idx] || {};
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

    const footnoteText =
      "Unsupervised novelty separates novel vs. repetitive convergence; factual harm requires an external verifier or self-reflection control (37% baseline self-flip).";
    const footLines = U.wrapText(footnoteText, Math.max(180, w - 12), 7.6, 2, false);
    const footH = footLines.length * 10.5 + 8;

    const plotX = 32;
    const plotY = 22;
    const plotW = Math.max(120, w - plotX - 10);
    const plotH = Math.max(82, h - plotY - 22 - footH);

    const maxStack = Math.max(4, ...rows.map((r) => r.total));
    const yStep = Math.max(1, Math.ceil(maxStack / 4));
    const yTickMax = Math.ceil(maxStack / yStep) * yStep;
    const mapY = (v) => plotY + plotH - (U.clamp(v, 0, yTickMax) / yTickMax) * plotH;

    const moveKeys = [
      { key: "ev", label: "Novel-Ev. Shift (" + U.safeNum(totals.evidence_shift, 0) + ")", col: T.viridian, anch: false },
      { key: "echo", label: "Low-Nov. Conv. (" + U.safeNum(totals.echo_assimilation, 0) + ")", col: T.terracotta, anch: false },
      { key: "iso", label: "Isolation (" + U.safeNum(totals.isolation, 0) + ")", col: T.ochre, anch: false },
      { key: "anch", label: "Anchored", col: T.stone, anch: true },
    ];

    const slotW = plotW / Math.max(1, rows.length);
    const barW = U.clamp(slotW * 0.6, 6, 32);

    panel.mountFrame("moves:" + w + "x" + h + ":" + rows.length + ":" + yTickMax + ":" + T.name, (frame) => {
      el(frame, "rect", {
        x: U.r2(plotX),
        y: U.r2(plotY),
        width: U.r2(plotW),
        height: U.r2(plotH),
        fill: T.strata,
        stroke: T.ruleSoft,
        "stroke-width": 0.75,
      });

      let lx = plotX;
      const legFs = w < 500 ? 7.4 : 7.8;
      moveKeys.forEach((mk) => {
        el(frame, "rect", {
          x: U.r2(lx),
          y: 5.5,
          width: 7.5,
          height: 7.5,
          rx: 1.2,
          fill: mk.col,
          "fill-opacity": mk.anch ? 0.34 : 0.88,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(lx + 11),
            y: 12.2,
            fill: T.ink,
            "font-family": T.fontMono,
            "font-size": legFs,
          },
          mk.label
        );
        lx += 11 + U.approxTextWidth(mk.label, legFs, true) + 12;
      });

      for (let tv = 0; tv <= yTickMax; tv += yStep) {
        const yy = mapY(tv);
        el(frame, "line", {
          x1: U.r2(plotX),
          y1: U.r2(yy),
          x2: U.r2(plotX + plotW),
          y2: U.r2(yy),
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(plotX - 6),
            y: U.r2(yy + 3),
            "text-anchor": "end",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.9,
          },
          String(tv)
        );
      }

      el(frame, "line", {
        x1: U.r2(plotX),
        y1: U.r2(plotY + plotH),
        x2: U.r2(plotX + plotW),
        y2: U.r2(plotY + plotH),
        stroke: T.inkMuted,
        "stroke-width": 0.85,
      });

      const tickSlots =
        rows.length > 12 ? U.sampleIndices(rows.length, 9, []) : rows.map((_, i) => i);
      tickSlots.forEach((slotIdx) => {
        const row = rows[slotIdx];
        const cxBar = plotX + (slotIdx + 0.5) * slotW;
        const isEcp = row.rawIdx === ecpRawIdx;
        const isNow = row.rawIdx === nowRawIdx;
        el(
          frame,
          "text",
          {
            x: U.r2(cxBar),
            y: U.r2(plotY + plotH + 14),
            "text-anchor": "middle",
            fill: isEcp || isNow ? T.ochre : T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.0,
            "font-weight": isEcp || isNow ? 700 : 500,
          },
          formatRoundTag(row.round, slotIdx + 1)
        );
      });

      const footTop = plotY + plotH + 22;
      el(frame, "line", {
        x1: 0,
        y1: U.r2(footTop),
        x2: U.r2(w),
        y2: U.r2(footTop),
        stroke: T.ruleSoft,
        "stroke-width": 0.7,
      });
      footLines.forEach((line, idx) => {
        el(
          frame,
          "text",
          {
            x: 0,
            y: U.r2(footTop + 10.5 + idx * 10.2),
            fill: T.inkMuted,
            "font-family": T.fontSerif,
            "font-style": "italic",
            "font-size": 7.7,
          },
          line
        );
      });
    });

    panel.appendInk("bars", (ink) => {
      rows.forEach((row, idx) => {
        const cxBar = plotX + (idx + 0.5) * slotW;
        let acc = 0;
        moveKeys.forEach((mk) => {
          const cnt = row[mk.key];
          if (!cnt) return;
          const yBot = mapY(acc);
          const yTop = mapY(acc + cnt);
          const hSeg = Math.max(1.2, yBot - yTop);
          acc += cnt;
          el(ink, "rect", {
            x: U.r2(cxBar - barW / 2),
            y: U.r2(yTop),
            width: U.r2(barW),
            height: U.r2(Math.max(1, hSeg - 0.8)),
            rx: 1.2,
            fill: mk.col,
            "fill-opacity": mk.anch ? 0.28 : 0.88,
            stroke: mk.anch ? T.rule : T.strata,
            "stroke-width": mk.anch ? 0.55 : 0.7,
          });
          if (!mk.anch && hSeg >= 13 && barW >= 14) {
            el(
              ink,
              "text",
              {
                x: U.r2(cxBar),
                y: U.r2(yTop + hSeg / 2 + 3.0),
                "text-anchor": "middle",
                fill: T.onAccent,
                "font-family": T.fontMono,
                "font-size": 8.1,
                "font-weight": 700,
              },
              String(cnt)
            );
          }
        });

        if (row.rawIdx === ecpRawIdx) {
          el(ink, "line", {
            x1: U.r2(cxBar),
            y1: U.r2(plotY),
            x2: U.r2(cxBar),
            y2: U.r2(plotY + plotH),
            stroke: T.ochre,
            "stroke-width": 1.2,
            "stroke-dasharray": "4 3",
            "stroke-opacity": 0.75,
          });
        }
      });
    });
  }

  function renderBeliefAtlasPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(220, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(220, U.safeNum(cfg.height, panel.rect.height));
    const ctxData = extractContext(bundle, state);
    const { profiles, focusSet, st, stanceProv } = ctxData;

    panel.clearInk();
    const activeEntities = [];

    if (!profiles.length) {
      panel.mountFrame("empty-belief:" + w + "x" + h + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "No Belief Engine speaker profiles available");
      });
      panel.pruneEntities(activeEntities);
      return;
    }

    const profMap = Glyphs.buildSpeakerProfileMap(bundle || {});
    const padTop = cfg.inBroadsheet ? 0 : 6;
    const padRight = cfg.inBroadsheet ? 0 : 8;
    const padLeft = cfg.inBroadsheet ? 0 : 6;
    const showKey = h >= 330;
    const keyH = showKey ? (cfg.inBroadsheet ? 64 : 70) : 0;

    const cx0 = 36 + padLeft;
    const cy0 = 38 + padTop;
    const cw = Math.max(140, w - cx0 - 8 - padRight);
    const ch = Math.max(120, h - cy0 - 30 - keyH);

    const aVals = profiles.map((p) => U.safeNum(p.anchoring_a, 0));
    const uVals = profiles.map((p) => U.safeNum(p.uptake_u, 0));
    const aMax = Math.max(5.0, ...aVals.map((v) => v * 1.12));
    const uMax = Math.max(4.2, ...uVals.map((v) => v * 1.24));
    const sxA = (a) => cx0 + U.clamp(a / aMax, 0, 1) * cw;
    const syU = (u) => cy0 + ch - U.clamp(u / uMax, 0, 1) * ch;

    const cutAX = sxA(1.5);
    const cutUY = syU(0.72);
    const archOrder = [
      "Anchored Holdout",
      "Balanced Deliberator",
      "High-Uptake Conceder",
      "Unexplained Drifter",
      "Low-Signal Moderate",
    ];
    const presentSet = new Set(profiles.map((p) => resolveArchetype(p)));
    const presentArchs = archOrder.filter((a) => presentSet.has(a));
    const lowR2Count = profiles.filter((p) => {
      const hasR2 = p.belief_fit_r2 != null && Number.isFinite(Number(p.belief_fit_r2));
      return hasR2 && Number(p.belief_fit_r2) < 0.25;
    }).length;

    const tlTxt = "High-Uptake / Drifters";
    const trTxt = "Balanced Deliberators";
    const blTxt = "Low-Signal Moderates";
    const brTxt = "Anchored Holdouts";
    const blAnchorEnd = cutAX - cx0 >= 122;

    panel.mountFrame(
      "belief:" + w + "x" + h + ":" + U.r2(aMax) + ":" + U.r2(uMax) + ":" + stanceProv.key + ":" + T.name,
      (frame) => {
        const stampTxt = "STANCE: " + stanceProv.label;
        const stampFs = 7.7;
        const stampW = Math.ceil(U.approxTextWidth(stampTxt, stampFs, true) + (stanceProv.caution ? 22 : 14));
        const stampX = Math.max(cx0, w - padRight - stampW);
        el(frame, "rect", {
          x: U.r2(stampX),
          y: U.r2(1 + padTop),
          width: U.r2(stampW),
          height: 16,
          rx: 1.5,
          fill: stanceProv.soft,
          stroke: stanceProv.caution ? T.ochre : stanceProv.color,
          "stroke-dasharray": stanceProv.caution ? "3 2" : null,
          "stroke-width": 0.85,
        });
        if (stanceProv.caution) {
          el(frame, "polygon", {
            points: trianglePoints(stampX + 8.5, 9.2 + padTop, 3.1),
            fill: T.ochre,
          });
        }
        el(
          frame,
          "text",
          {
            x: U.r2(stampX + (stanceProv.caution ? 15 : 7)),
            y: U.r2(11.8 + padTop),
            fill: stanceProv.caution ? T.ink : stanceProv.color,
            "font-family": T.fontMono,
            "font-size": stampFs,
            "font-weight": 700,
          },
          stampTxt
        );

        const r2Note =
          lowR2Count > 0
            ? lowR2Count + "/" + profiles.length + " dashed ghost (R² < 0.25)"
            : "All fits R² ≥ 0.25";
        el(
          frame,
          "text",
          {
            x: U.r2(cx0),
            y: U.r2(11.8 + padTop),
            fill: lowR2Count > 0 ? T.inkMuted : T.viridian,
            "font-family": T.fontMono,
            "font-size": 7.6,
            "font-weight": 600,
          },
          r2Note
        );

        let archX = cx0;
        const archFs = presentArchs.length >= 4 ? 7.7 : 8.1;
        presentArchs.forEach((ar) => {
          const col = archetypeColor(ar);
          const itemW = 11 + U.approxTextWidth(ar, archFs, false);
          if (archX + itemW > w - padRight - 4) return;
          el(frame, "circle", { cx: U.r2(archX + 3.5), cy: U.r2(27 + padTop), r: 3.1, fill: col });
          el(
            frame,
            "text",
            {
              x: U.r2(archX + 10),
              y: U.r2(29.8 + padTop),
              fill: T.ink,
              "font-family": T.fontSans,
              "font-size": archFs,
              "font-weight": 600,
            },
            ar
          );
          archX += itemW + 13;
        });

        el(frame, "rect", {
          x: U.r2(cx0),
          y: U.r2(cy0),
          width: U.r2(cw),
          height: U.r2(ch),
          fill: T.strata,
          stroke: T.rule,
          "stroke-width": 0.8,
        });

        el(frame, "rect", {
          x: U.r2(cx0),
          y: U.r2(cy0),
          width: U.r2(Math.max(0, cutAX - cx0)),
          height: U.r2(Math.max(0, cutUY - cy0)),
          fill: T.viridian,
          "fill-opacity": 0.045,
        });
        el(frame, "rect", {
          x: U.r2(cutAX),
          y: U.r2(cy0),
          width: U.r2(Math.max(0, cx0 + cw - cutAX)),
          height: U.r2(Math.max(0, cutUY - cy0)),
          fill: T.indigo,
          "fill-opacity": 0.045,
        });
        el(frame, "rect", {
          x: U.r2(cutAX),
          y: U.r2(cutUY),
          width: U.r2(Math.max(0, cx0 + cw - cutAX)),
          height: U.r2(Math.max(0, cy0 + ch - cutUY)),
          fill: T.aubergine,
          "fill-opacity": 0.05,
        });

        el(frame, "line", {
          x1: U.r2(cutAX),
          y1: U.r2(cy0),
          x2: U.r2(cutAX),
          y2: U.r2(cy0 + ch),
          stroke: T.inkFaint,
          "stroke-width": 0.9,
          "stroke-dasharray": "4 3",
        });
        el(frame, "line", {
          x1: U.r2(cx0),
          y1: U.r2(cutUY),
          x2: U.r2(cx0 + cw),
          y2: U.r2(cutUY),
          stroke: T.inkFaint,
          "stroke-width": 0.9,
          "stroke-dasharray": "4 3",
        });

        for (let av = 0; av <= Math.floor(aMax); av += 1) {
          const xx = sxA(av);
          el(frame, "line", {
            x1: U.r2(xx),
            y1: U.r2(cy0),
            x2: U.r2(xx),
            y2: U.r2(cy0 + ch),
            stroke: T.ruleSoft,
            "stroke-width": 0.6,
          });
          if (av % 2 === 0 || av === 1) {
            el(
              frame,
              "text",
              {
                x: U.r2(xx),
                y: U.r2(cy0 + ch + 13),
                "text-anchor": "middle",
                fill: T.inkFaint,
                "font-family": T.fontMono,
                "font-size": 7.9,
              },
              av.toFixed(1)
            );
          }
        }
        for (let uv = 0; uv <= Math.floor(uMax); uv += 1) {
          const yy = syU(uv);
          el(frame, "line", {
            x1: U.r2(cx0),
            y1: U.r2(yy),
            x2: U.r2(cx0 + cw),
            y2: U.r2(yy),
            stroke: T.ruleSoft,
            "stroke-width": 0.6,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(cx0 - 6),
              y: U.r2(yy + 3),
              "text-anchor": "end",
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.9,
            },
            uv.toFixed(1)
          );
        }

        el(
          frame,
          "text",
          {
            x: U.r2(cx0 + 8),
            y: U.r2(cy0 + 14),
            fill: T.viridian,
            "font-family": T.fontSerif,
            "font-style": "italic",
            "font-size": 9.3,
            "font-weight": 700,
          },
          tlTxt
        );
        el(
          frame,
          "text",
          {
            x: U.r2(cx0 + cw - 8),
            y: U.r2(cy0 + 14),
            "text-anchor": "end",
            fill: T.indigo,
            "font-family": T.fontSerif,
            "font-style": "italic",
            "font-size": 9.3,
            "font-weight": 700,
          },
          trTxt
        );
        el(
          frame,
          "text",
          {
            x: U.r2(blAnchorEnd ? cutAX - 8 : cx0 + 8),
            y: U.r2(cy0 + ch - 7),
            "text-anchor": blAnchorEnd ? "end" : "start",
            fill: T.inkMuted,
            "font-family": T.fontSerif,
            "font-style": "italic",
            "font-size": 8.9,
          },
          blTxt
        );
        el(
          frame,
          "text",
          {
            x: U.r2(cx0 + cw - 8),
            y: U.r2(Math.min(cy0 + ch - 8, cutUY + 14)),
            "text-anchor": "end",
            fill: T.aubergine,
            "font-family": T.fontSerif,
            "font-style": "italic",
            "font-size": 9.3,
            "font-weight": 700,
          },
          brTxt
        );

        el(
          frame,
          "text",
          {
            x: U.r2(cx0 + cw / 2),
            y: U.r2(cy0 + ch + 25),
            "text-anchor": "middle",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.1,
          },
          "Prior Anchoring (a)  →"
        );
        el(
          frame,
          "text",
          {
            x: 11,
            y: U.r2(cy0 + ch / 2),
            "text-anchor": "middle",
            transform: "rotate(-90 11 " + U.r2(cy0 + ch / 2) + ")",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.1,
          },
          "Evidence Uptake (u)  →"
        );

        if (showKey) {
          Glyphs.drawLupiGlyphKey(frame, padLeft, cy0 + ch + 30, w - padLeft - padRight, {
            arcLabel: "Outer arc closes continuously as Prior Anchoring a rises",
            auraLabel: "Halo & size scale with Evidence Uptake u & fit R²",
            stateLabel: "Solid = Fit R² ≥ 0.25 · Dashed ghost = Low R² (< 0.25) fit",
            showRoles: false,
          });
        }
      }
    );

    const placedDots = [];
    const scatterLabels = [];

    profiles.forEach((prof, idx) => {
      const sid = prof.speaker_id != null ? Number(prof.speaker_id) : idx;
      const aV = U.safeNum(prof.anchoring_a, 0);
      const uV = U.safeNum(prof.uptake_u, 0);
      const hasR2 = prof.belief_fit_r2 != null && Number.isFinite(Number(prof.belief_fit_r2));
      const r2Val = hasR2 ? U.clamp(Number(prof.belief_fit_r2), 0, 1) : 0.3;
      const lowConf = hasR2 && r2Val < 0.25;
      const focused = focusSet.has(sid);
      const dimmed = focusSet.size > 0 && !focused;

      let px = U.clamp(sxA(aV), cx0 + 12, cx0 + cw - 12);
      let py = U.clamp(syU(uV), cy0 + 26, cy0 + ch - 12);
      for (let attempt = 0; attempt < 10; attempt++) {
        if (!placedDots.some((d) => Math.hypot(d.x - px, d.y - py) < 10)) break;
        const ang = (idx * 2.39996 + attempt * 1.05) % (Math.PI * 2);
        px = U.clamp(sxA(aV) + Math.cos(ang) * (7.5 + attempt * 2.6), cx0 + 12, cx0 + cw - 12);
        py = U.clamp(syU(uV) + Math.sin(ang) * (7.5 + attempt * 2.6), cy0 + 26, cy0 + ch - 12);
      }
      placedDots.push({ x: px, y: py });

      const arch = resolveArchetype(prof);
      const col = archetypeColor(arch);
      const spProf = profMap.get(sid) || {};
      const shortNm = spProf.shortName || prof.speaker || "Agent " + (idx + 1);
      const eid = "spk:" + sid;
      activeEntities.push(eid);

      const onClickFn =
        typeof st.onFocusSpeaker === "function"
          ? (e) => st.onFocusSpeaker(sid, !!(e && e.shiftKey))
          : null;

      panel.syncEntity(
        eid,
        {
          x: px,
          y: py,
          contentKey:
            arch +
            ":" +
            U.r2(aV) +
            ":" +
            U.r2(uV) +
            ":" +
            U.r2(r2Val) +
            ":" +
            (focused ? "F" : dimmed ? "D" : "N") +
            ":" +
            T.name,
        },
        (g) => {
          if (dimmed) Svg.setAttr(g, "opacity", 0.24);
          if (focused) {
            el(g, "circle", {
              cx: 0,
              cy: 0,
              r: 12.5,
              fill: col,
              "fill-opacity": 0.14,
              stroke: T.inkStrong,
              "stroke-width": 1.2,
              "stroke-dasharray": "2.5 2",
            });
          }
          Glyphs.drawVoiceGlyph(g, {
            cx: 0,
            cy: 0,
            role: spProf.role || spProf.triadRole || "Consensus",
            isProcedural: Boolean(spProf.isProcedural),
            anchoringNorm: U.clamp(aV / aMax, 0.06, 1.0),
            uptakeNorm: U.clamp(uV / uMax, 0.08, 1.0),
            active: true,
            r2: hasR2 ? r2Val : null,
            lowConfidence: lowConf,
            baseRadius: 4.7 + 2.0 * r2Val + (focused ? 1.1 : 0),
            color: col,
            entityId: eid,
            onClick: onClickFn,
          });
        }
      );

      const lbl = U.trunc(shortNm, 11);
      scatterLabels.push({
        sid,
        txt: lbl,
        col,
        lowConf,
        focused,
        dimmed,
        onClick: onClickFn,
        ax: px,
        ay: py,
        w: U.approxTextWidth(lbl, 8.3, false) + 12,
        h: 14.5,
        priority: (focused ? 400 : 0) + (aV > 1.5 || uV > 0.72 ? 120 : 40 + idx),
        preferredAngles:
          uV < 0.6 && aV < 1.0
            ? [-18, 0, 18, -42, 38, -68, 62, 12]
            : [0, -28, 28, 180, -86, 86, 150, -150],
      });
    });

    const labelCandidates =
      scatterLabels.length <= 14
        ? scatterLabels
        : scatterLabels
            .slice()
            .sort((a, b) => b.priority - a.priority)
            .slice(0, 14);

    const tlW = U.approxTextWidth(tlTxt, 9.3, false) + 12;
    const trW = U.approxTextWidth(trTxt, 9.3, false) + 12;
    const blW = U.approxTextWidth(blTxt, 8.9, false) + 12;
    const brW = U.approxTextWidth(brTxt, 9.3, false) + 12;
    const brY = Math.min(cy0 + ch - 8, cutUY + 14);

    const quadObs = [
      { x: cx0 + 4, y: cy0 + 2, w: tlW, h: 17 },
      { x: cx0 + cw - trW - 4, y: cy0 + 2, w: trW, h: 17 },
      { x: blAnchorEnd ? cutAX - blW - 4 : cx0 + 4, y: cy0 + ch - 20, w: blW, h: 17 },
      { x: cx0 + cw - brW - 4, y: brY - 12, w: brW, h: 17 },
      ...placedDots.map((d) => ({ x: d.x - 10, y: d.y - 10, w: 20, h: 20 })),
    ];

    const solved = Glyphs.solveBoxLabels(
      labelCandidates,
      { x: cx0 + 6, y: cy0 + 20, w: cw - 12, h: ch - 25 },
      quadObs
    );

    panel.appendInk("leaders-labels", (ink) => {
      solved.forEach((pl) => {
        const bx = pl.box.x + pl.box.w / 2;
        const by = pl.box.y + pl.box.h / 2;
        const leaderCol = pl.col === T.stone ? T.inkFaint : pl.col;
        const lNode = Glyphs.curvedLeader(ink, pl.ax, pl.ay, bx, by, leaderCol);
        if (pl.dimmed) Svg.setAttr(lNode, "stroke-opacity", 0.16);
        const tagAttrs = pl.onClick ? { className: "k-hit", onClick: pl.onClick } : {};
        if (pl.dimmed) tagAttrs.opacity = 0.34;
        const tagG = el(ink, "g", tagAttrs);
        el(tagG, "rect", {
          x: U.r2(pl.box.x),
          y: U.r2(pl.box.y),
          width: U.r2(pl.box.w),
          height: U.r2(pl.box.h),
          rx: 1.8,
          fill: T.paper,
          "fill-opacity": 0.95,
          stroke: pl.focused ? T.inkStrong : pl.col === T.stone ? T.rule : pl.col,
          "stroke-dasharray": pl.lowConf && !pl.focused ? "2.4 1.8" : null,
          "stroke-width": pl.focused ? 1.25 : 0.75,
        });
        el(
          tagG,
          "text",
          {
            x: U.r2(bx),
            y: U.r2(pl.box.y + 10.2),
            "text-anchor": "middle",
            fill: pl.col === T.stone ? T.ink : pl.col,
            "font-family": T.fontSans,
            "font-size": 8.3,
            "font-weight": pl.focused ? 700 : 600,
          },
          pl.txt
        );
      });
    });

    panel.pruneEntities(activeEntities);
  }

  function renderStancesPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(220, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(180, U.safeNum(cfg.height, panel.rect.height));
    const ctxData = extractContext(bundle, state);
    const { iData, roundsArr, decMargin, focusSet, time, st } = ctxData;

    const obsStances = Array.isArray(iData.obs_stances) ? iData.obs_stances : [];
    const predStances = Array.isArray(iData.pred_stances) ? iData.pred_stances : [];
    const collObs = Array.isArray(iData.collective_obs_stance) ? iData.collective_obs_stance : [];
    const nT = Math.max(obsStances.length, collObs.length);
    const nSpk = obsStances.length > 0 && Array.isArray(obsStances[0]) ? obsStances[0].length : 0;

    panel.clearInk();
    panel.pruneEntities([]);

    if (nT < 2 || (nSpk === 0 && collObs.length < 2)) {
      panel.mountFrame("empty-stances:" + w + "x" + h + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "No stance trajectory series available");
      });
      return;
    }

    const metaSpeakers = Array.isArray(bundle && bundle.speakers) ? bundle.speakers : [];
    const spkByName = new Map();
    const spkById = new Map();
    metaSpeakers.forEach((sp) => {
      if (sp && sp.name != null) spkByName.set(String(sp.name), sp);
      if (sp && sp.id != null) spkById.set(Number(sp.id), sp);
    });
    const profMap = Glyphs.buildSpeakerProfileMap(bundle || {});
    const iSpeakers =
      Array.isArray(iData.speakers) && iData.speakers.length
        ? iData.speakers
        : metaSpeakers.map((s) => s.name);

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

      const rawName = iSpeakers[s] != null ? String(iSpeakers[s]) : "Speaker " + (s + 1);
      const spObj = spkByName.get(rawName) || spkById.get(s) || { id: s, name: rawName };
      const sid = spObj.id != null ? Number(spObj.id) : s;
      const prof = profMap.get(sid) || {};
      const spread =
        Math.max(...finiteVals) -
        Math.min(...finiteVals) +
        Math.abs(finiteVals[finiteVals.length - 1] || 0) * 0.4;
      const focused = focusSet.has(sid);

      const predVals = [];
      for (let t = 0; t < predStances.length; t++) {
        const prow = predStances[t];
        const pv = Array.isArray(prow) && prow[s] != null ? Number(prow[s]) : NaN;
        predVals.push(Number.isFinite(pv) ? pv : null);
      }

      seriesList.push({
        colIdx: s,
        sid,
        label: U.trunc(prof.shortName || rawName, 11),
        vals,
        predVals,
        spread,
        focused,
      });
    }

    seriesList.sort((a, b) => {
      if (a.focused !== b.focused) return a.focused ? -1 : 1;
      return b.spread - a.spread;
    });

    const maxShown = Math.min(seriesList.length, Math.max(6, Math.min(8, focusSet.size + 4)));
    const topSeries = seriesList.slice(0, maxShown);
    const bgSeries = seriesList.slice(maxShown);
    const palette = Array.isArray(T.mineralPalette) && T.mineralPalette.length ? T.mineralPalette : T.palette;
    topSeries.forEach((s, rank) => {
      s.color = palette[rank % palette.length];
    });

    const hasFocusedPred =
      focusSet.size > 0 &&
      topSeries.some((s) => s.focused && s.predVals.filter((v) => v != null).length >= 2);
    const certM =
      decMargin.certified_margin != null ? U.safeNum(decMargin.certified_margin, 0) : 0;
    const showTube = certM > 0.005 && collObs.length >= 2;

    const dx0 = 36;
    const dy0 = 22;
    const rightGutter = 90;
    const dw = Math.max(140, w - dx0 - rightGutter);
    const dh = Math.max(120, h - dy0 - 30);
    const rxD = (t) => dx0 + (nT > 1 ? (t / (nT - 1)) * dw : dw / 2);
    const ryS = (v) => dy0 + dh / 2 - U.clamp(U.safeNum(v, 0), -1.08, 1.08) * (dh * 0.45);
    const ecpIdx = resolveEcpIdx(iData.ecp_round, roundsArr);

    panel.mountFrame(
      "stances:" + w + "x" + h + ":" + nT + ":" + (hasFocusedPred ? "P" : "N") + ":" + T.name,
      (frame) => {
        el(frame, "line", { x1: U.r2(dx0), y1: 10, x2: U.r2(dx0 + 16), y2: 10, stroke: T.inkStrong, "stroke-width": 2.3 });
        el(frame, "circle", { cx: U.r2(dx0 + 8), cy: 10, r: 2.8, fill: T.inkStrong });
        el(
          frame,
          "text",
          { x: U.r2(dx0 + 21), y: 12.8, fill: T.inkStrong, "font-family": T.fontMono, "font-size": 7.8, "font-weight": 700 },
          "Mean S̄(t)"
        );

        let lx = dx0 + 86;
        el(frame, "line", {
          x1: U.r2(lx),
          y1: 10,
          x2: U.r2(lx + 14),
          y2: 10,
          stroke: T.inkMuted,
          "stroke-width": 1.0,
          "stroke-dasharray": "4 3",
        });
        el(
          frame,
          "text",
          { x: U.r2(lx + 18), y: 12.8, fill: T.inkMuted, "font-family": T.fontMono, "font-size": 7.8 },
          "S = 0 boundary"
        );
        lx += 98;

        if (hasFocusedPred) {
          el(frame, "line", {
            x1: U.r2(lx),
            y1: 10,
            x2: U.r2(lx + 16),
            y2: 10,
            stroke: T.indigo,
            "stroke-width": 1.7,
            "stroke-dasharray": "5 3",
          });
          el(
            frame,
            "text",
            { x: U.r2(lx + 20), y: 12.8, fill: T.indigo, "font-family": T.fontMono, "font-size": 7.8, "font-weight": 700 },
            "Belief pred ŝ(t)"
          );
        } else if (showTube) {
          el(frame, "rect", {
            x: U.r2(lx),
            y: 6,
            width: 11,
            height: 7.5,
            fill: T.viridian,
            "fill-opacity": 0.18,
            stroke: T.viridian,
            "stroke-width": 0.7,
          });
          el(
            frame,
            "text",
            { x: U.r2(lx + 15), y: 12.8, fill: T.viridian, "font-family": T.fontMono, "font-size": 7.8, "font-weight": 700 },
            "±ρ_CP=" + U.fmt(certM, 2)
          );
        }

        el(frame, "rect", {
          x: U.r2(dx0),
          y: U.r2(dy0),
          width: U.r2(dw),
          height: U.r2(dh),
          fill: T.strata,
          stroke: T.ruleSoft,
          "stroke-width": 0.75,
        });

        [-1.0, -0.5, 0.0, 0.5, 1.0].forEach((sv) => {
          const yy = ryS(sv);
          const isZero = sv === 0;
          el(frame, "line", {
            x1: U.r2(dx0),
            y1: U.r2(yy),
            x2: U.r2(dx0 + dw),
            y2: U.r2(yy),
            stroke: isZero ? T.inkMuted : T.ruleSoft,
            "stroke-width": isZero ? 1.0 : 0.65,
            "stroke-dasharray": isZero ? "4 3" : null,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(dx0 - 6),
              y: U.r2(yy + 3),
              "text-anchor": "end",
              fill: isZero ? T.inkMuted : T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.9,
              "font-weight": isZero ? 700 : 400,
            },
            sv > 0 ? "+" + sv.toFixed(1) : sv < 0 ? "−" + Math.abs(sv).toFixed(1) : "0.0"
          );
        });

        const xTicks =
          nT <= 12
            ? Array.from({ length: nT }, (_, i) => i)
            : U.sampleIndices(nT, 8, [
                ecpIdx >= 0 ? ecpIdx : 0,
                Math.min(nT - 1, time.nowIdx),
              ]);
        xTicks.forEach((ri) => {
          el(
            frame,
            "text",
            {
              x: U.r2(rxD(ri)),
              y: U.r2(dy0 + dh + 14),
              "text-anchor": "middle",
              fill: ri === ecpIdx || ri === time.nowIdx ? T.ochre : T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 8.0,
              "font-weight": ri === ecpIdx || ri === time.nowIdx ? 700 : 500,
            },
            formatRoundTag(roundsArr[ri], ri)
          );
        });

        el(
          frame,
          "text",
          {
            x: U.r2(dx0 + dw / 2),
            y: U.r2(dy0 + dh + 26),
            "text-anchor": "middle",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.0,
          },
          "Deliberation Round"
        );
      }
    );

    const endAnchors = [];
    panel.appendInk("trajectories", (ink) => {
      if (ecpIdx >= 0 && ecpIdx < nT) {
        const ex = rxD(ecpIdx);
        el(ink, "line", {
          x1: U.r2(ex),
          y1: U.r2(dy0),
          x2: U.r2(ex),
          y2: U.r2(dy0 + dh),
          stroke: T.ochre,
          "stroke-width": 1.2,
          "stroke-dasharray": "4 3",
          "stroke-opacity": 0.72,
        });
      }
      if (time.nowIdx < nT && time.nowIdx !== ecpIdx) {
        const nx = rxD(time.nowIdx);
        el(ink, "line", {
          x1: U.r2(nx),
          y1: U.r2(dy0),
          x2: U.r2(nx),
          y2: U.r2(dy0 + dh),
          stroke: T.ochre,
          "stroke-opacity": 0.45,
          "stroke-dasharray": "2 3",
          "stroke-width": 1.0,
        });
      }

      if (showTube) {
        const upper = [];
        const lower = [];
        for (let t = 0; t < collObs.length; t++) {
          const cv = U.safeNum(collObs[t], 0);
          upper.push([rxD(t), ryS(U.clamp(cv + certM, -1.04, 1.04))]);
          lower.push([rxD(t), ryS(U.clamp(cv - certM, -1.04, 1.04))]);
        }
        const polyPts = upper
          .concat(lower.reverse())
          .map((pt) => U.r2(pt[0]) + "," + U.r2(pt[1]))
          .join(" ");
        el(ink, "polygon", {
          points: polyPts,
          fill: T.viridian,
          "fill-opacity": 0.11,
          stroke: T.viridian,
          "stroke-opacity": 0.3,
          "stroke-width": 0.7,
        });
      }

      bgSeries.forEach((s) => {
        const pts = [];
        for (let t = 0; t < s.vals.length; t++) {
          if (s.vals[t] != null) pts.push([rxD(t), ryS(s.vals[t])]);
        }
        if (pts.length >= 2) {
          el(ink, "path", {
            d: U.polylinePath(pts),
            fill: "none",
            stroke: T.rule,
            "stroke-width": 0.8,
            "stroke-opacity": focusSet.size > 0 ? 0.2 : 0.5,
          });
        }
      });

      topSeries.forEach((s) => {
        const pts = [];
        let lastPt = null;
        for (let t = 0; t < s.vals.length; t++) {
          if (s.vals[t] != null) {
            const pt = [rxD(t), ryS(s.vals[t])];
            pts.push(pt);
            lastPt = pt;
          }
        }
        if (pts.length < 2) return;

        const dimmed = focusSet.size > 0 && !s.focused;
        const clickAttrs =
          typeof st.onFocusSpeaker === "function"
            ? {
                className: "k-hit",
                onClick: (e) => st.onFocusSpeaker(s.sid, !!(e && e.shiftKey)),
              }
            : {};
        const g = el(ink, "g", clickAttrs);
        el(g, "path", {
          d: U.polylinePath(pts),
          fill: "none",
          stroke: s.color,
          "stroke-width": s.focused ? 2.3 : 1.6,
          "stroke-opacity": dimmed ? 0.2 : s.focused ? 0.96 : 0.85,
          "stroke-linejoin": "round",
        });
        el(g, "circle", {
          cx: U.r2(lastPt[0]),
          cy: U.r2(lastPt[1]),
          r: s.focused ? 3.2 : 2.6,
          fill: s.color,
          "fill-opacity": dimmed ? 0.25 : 0.95,
        });

        if (s.focused) {
          const predPts = [];
          for (let t = 0; t < s.predVals.length; t++) {
            if (s.predVals[t] != null) predPts.push([rxD(t), ryS(s.predVals[t])]);
          }
          if (predPts.length >= 2) {
            el(g, "path", {
              d: U.polylinePath(predPts),
              fill: "none",
              stroke: s.color,
              "stroke-width": 1.8,
              "stroke-dasharray": "5 3",
              "stroke-opacity": 0.9,
              "stroke-linejoin": "round",
            });
            for (let i = 0; i < predPts.length; i++) {
              el(g, "circle", {
                cx: U.r2(predPts[i][0]),
                cy: U.r2(predPts[i][1]),
                r: 2.3,
                fill: T.strata,
                stroke: s.color,
                "stroke-width": 1.1,
              });
            }
            const lastPred = predPts[predPts.length - 1];
            el(g, "line", {
              x1: U.r2(lastPt[0]),
              y1: U.r2(lastPt[1]),
              x2: U.r2(lastPred[0]),
              y2: U.r2(lastPred[1]),
              stroke: s.color,
              "stroke-width": 1.0,
              "stroke-dasharray": "2 2",
              "stroke-opacity": 0.65,
            });
          }
        }

        endAnchors.push({
          sid: s.sid,
          label: s.label,
          col: s.color,
          yRaw: lastPt[1],
          isMean: false,
          focused: s.focused,
          dimmed,
        });
      });

      if (collObs.length >= 2) {
        const cPts = collObs.map((v, t) => [rxD(t), ryS(v)]);
        el(ink, "path", {
          d: U.polylinePath(cPts),
          fill: "none",
          stroke: T.inkStrong,
          "stroke-width": 2.4,
          "stroke-linejoin": "round",
        });
        const cStride = Math.max(1, Math.ceil(cPts.length / 14));
        for (let t = 0; t < cPts.length; t += cStride) {
          el(ink, "circle", {
            cx: U.r2(cPts[t][0]),
            cy: U.r2(cPts[t][1]),
            r: 3.0,
            fill: T.inkStrong,
            stroke: T.strata,
            "stroke-width": 0.9,
          });
        }
        const cLast = cPts[cPts.length - 1];
        if ((cPts.length - 1) % cStride !== 0) {
          el(ink, "circle", {
            cx: U.r2(cLast[0]),
            cy: U.r2(cLast[1]),
            r: 3.1,
            fill: T.inkStrong,
            stroke: T.strata,
            "stroke-width": 0.9,
          });
        }
        endAnchors.push({
          sid: null,
          label: "Mean S̄",
          col: T.inkStrong,
          yRaw: cLast[1],
          isMean: true,
          focused: false,
          dimmed: false,
        });
      }

      if (endAnchors.length) {
        endAnchors.sort((a, b) => a.yRaw - b.yRaw);
        const minSep = 14.5;
        const yTop = dy0 + 8;
        const yBot = dy0 + dh - 8;
        let prevY = yTop - minSep;
        for (let i = 0; i < endAnchors.length; i++) {
          endAnchors[i].yPos = Math.max(endAnchors[i].yRaw, prevY + minSep);
          prevY = endAnchors[i].yPos;
        }
        if (endAnchors[endAnchors.length - 1].yPos > yBot) {
          endAnchors[endAnchors.length - 1].yPos = yBot;
          for (let i = endAnchors.length - 2; i >= 0; i--) {
            endAnchors[i].yPos = Math.min(endAnchors[i].yPos, endAnchors[i + 1].yPos - minSep);
          }
        }
        for (let i = 0; i < endAnchors.length; i++) {
          const it = endAnchors[i];
          it.yPos = U.clamp(it.yPos, yTop, yBot);
          const lblAttrs =
            !it.isMean && typeof st.onFocusSpeaker === "function"
              ? {
                  className: "k-hit",
                  onClick: (e) => st.onFocusSpeaker(it.sid, !!(e && e.shiftKey)),
                }
              : {};
          if (it.dimmed) lblAttrs.opacity = 0.28;
          const lg = el(ink, "g", lblAttrs);
          el(lg, "line", {
            x1: U.r2(dx0 + dw + 3),
            y1: U.r2(it.yRaw),
            x2: U.r2(dx0 + dw + 10),
            y2: U.r2(it.yPos),
            stroke: it.col,
            "stroke-width": it.isMean || it.focused ? 1.0 : 0.7,
            "stroke-opacity": 0.65,
          });
          el(
            lg,
            "text",
            {
              x: U.r2(dx0 + dw + 13),
              y: U.r2(it.yPos + 3.0),
              fill: it.col,
              "font-family": it.isMean ? T.fontMono : T.fontSans,
              "font-size": 8.6,
              "font-weight": it.isMean || it.focused ? 700 : 600,
            },
            it.label
          );
        }
      }
    });
  }

  function renderTransitionBreakdownPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(220, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(96, U.safeNum(cfg.height, panel.rect.height));
    const ctxData = extractContext(bundle, state);
    const { totals } = ctxData;
    const showFootnote = Boolean(cfg.showFootnote);

    const evN = Math.max(0, U.safeNum(totals.evidence_shift, 0));
    const echoN = Math.max(0, U.safeNum(totals.echo_assimilation, 0));
    const isoN = Math.max(0, U.safeNum(totals.isolation, 0));
    const denom = Math.max(1, evN + echoN + isoN);

    const segs = [
      { label: "Novel-Ev. Shifts", n: evN, col: T.viridian },
      { label: "Low-Nov. Conv.", n: echoN, col: T.terracotta },
      { label: "Isolations", n: isoN, col: T.ochre },
    ];

    panel.clearInk();
    panel.pruneEntities([]);

    panel.mountFrame(
      "breakdown:" + w + "x" + h + ":" + evN + ":" + echoN + ":" + isoN + ":" + (showFootnote ? 1 : 0) + ":" + T.name,
      (frame) => {
        const barY = 10;
        const barH = 18;
        el(frame, "rect", {
          x: 0,
          y: barY,
          width: U.r2(w),
          height: barH,
          rx: 1.5,
          fill: T.stoneSoft,
        });

        let sx = 0;
        segs.forEach((s) => {
          const sw = (s.n / denom) * w;
          if (sw > 1) {
            el(frame, "rect", {
              x: U.r2(sx),
              y: barY,
              width: U.r2(Math.max(2, sw - 1.5)),
              height: barH,
              rx: 1.5,
              fill: s.col,
              "fill-opacity": 0.88,
            });
            if (sw >= 34) {
              el(
                frame,
                "text",
                {
                  x: U.r2(sx + sw / 2),
                  y: barY + 12.2,
                  "text-anchor": "middle",
                  fill: T.onAccent,
                  "font-family": T.fontMono,
                  "font-size": 8.6,
                  "font-weight": 700,
                },
                Math.round((s.n / denom) * 100) + "%"
              );
            }
          }
          sx += sw;
        });

        const colW = w / 3;
        const kpiTop = 44;
        segs.forEach((s, idx) => {
          const kx = idx * colW;
          if (idx > 0) {
            el(frame, "line", {
              x1: U.r2(kx - 8),
              y1: kpiTop - 6,
              x2: U.r2(kx - 8),
              y2: kpiTop + 46,
              stroke: T.ruleSoft,
              "stroke-width": 0.8,
            });
          }
          el(
            frame,
            "text",
            {
              x: U.r2(kx),
              y: kpiTop + 6,
              fill: s.col,
              "font-family": T.fontMono,
              "font-size": 7.9,
              "font-weight": 700,
            },
            "● " + s.label.toUpperCase()
          );
          const countStr = String(s.n);
          el(
            frame,
            "text",
            {
              x: U.r2(kx),
              y: kpiTop + 34,
              fill: T.inkStrong,
              "font-family": T.fontMono,
              "font-size": 19,
              "font-weight": 700,
            },
            countStr
          );
          const cntW = U.approxTextWidth(countStr, 19, true);
          el(
            frame,
            "text",
            {
              x: U.r2(kx + cntW + 10),
              y: kpiTop + 34,
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 8.2,
            },
            Math.round((s.n / denom) * 100) + "% of moves"
          );
        });

        if (showFootnote && h >= 118) {
          const fnY = kpiTop + 58;
          el(frame, "line", {
            x1: 0,
            y1: U.r2(fnY),
            x2: U.r2(w),
            y2: U.r2(fnY),
            stroke: T.ruleSoft,
            "stroke-width": 0.7,
          });
          const lines = U.wrapText(
            "Unsupervised novelty separates novel vs. repetitive convergence; factual harm requires an external verifier or self-reflection control (37% baseline self-flip).",
            w - 4,
            7.6,
            2,
            false
          );
          lines.forEach((line, idx) => {
            el(
              frame,
              "text",
              {
                x: 0,
                y: U.r2(fnY + 11 + idx * 10),
                fill: T.inkMuted,
                "font-family": T.fontSerif,
                "font-style": "italic",
                "font-size": 7.6,
              },
              line
            );
          });
        }
      }
    );
  }

  function renderMarginPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(220, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(96, U.safeNum(cfg.height, panel.rect.height));
    const ctxData = extractContext(bundle, state);
    const { decMargin } = ctxData;

    const nomM = U.safeNum(decMargin.nominal_margin, 0);
    const qRaw = decMargin.q_decision;
    const qFinite = qRaw != null && Number.isFinite(Number(qRaw));
    const qDec = qFinite ? Number(qRaw) : Infinity;
    const certM =
      decMargin.certified_margin != null
        ? U.safeNum(decMargin.certified_margin, 0)
        : qFinite
          ? Math.max(0, nomM - qDec)
          : 0;
    const isRobust = certM > 0;
    const nCal = U.safeNum(decMargin.n_calibration, 0);
    const deltaVal = decMargin.delta != null ? U.safeNum(decMargin.delta, 0.1) : 0.1;
    const calInfo = resolveMarginCalibration(decMargin);

    panel.clearInk();
    panel.pruneEntities([]);

    panel.mountFrame(
      "margin:" +
        w +
        "x" +
        h +
        ":" +
        U.r2(nomM) +
        ":" +
        (qFinite ? U.r2(qDec) : "inf") +
        ":" +
        U.r2(certM) +
        ":" +
        calInfo.label +
        ":" +
        T.name,
      (frame) => {
        const badgeTxt = "CALIBRATION: " + calInfo.label;
        const badgeW = Math.ceil(U.approxTextWidth(badgeTxt, 7.6, true) + 12);
        el(frame, "rect", {
          x: 0,
          y: 2,
          width: U.r2(Math.min(w, badgeW)),
          height: 15,
          rx: 1.5,
          fill: calInfo.soft,
          stroke: calInfo.color,
          "stroke-dasharray": calInfo.isCrossSession ? null : "3 2",
          "stroke-width": 0.8,
        });
        el(
          frame,
          "text",
          {
            x: 6,
            y: 12.2,
            fill: calInfo.color,
            "font-family": T.fontMono,
            "font-size": 7.6,
            "font-weight": 700,
          },
          badgeTxt
        );

        const barY = 24;
        const barH = 10;
        const domainMax = Math.max(1.0, nomM * 1.15, qFinite ? Math.min(2.0, qDec * 1.1) : 1.0);
        const nomW = U.clamp(nomM / domainMax, 0, 1) * w;
        const certW = U.clamp(certM / domainMax, 0, 1) * w;

        el(frame, "rect", {
          x: 0,
          y: barY,
          width: U.r2(w),
          height: barH,
          rx: 1.5,
          fill: T.stoneSoft,
        });
        if (nomW > 0.5) {
          el(frame, "rect", {
            x: 0,
            y: barY,
            width: U.r2(Math.max(2, nomW)),
            height: barH,
            rx: 1.5,
            fill: T.indigo,
            "fill-opacity": 0.42,
          });
        }
        if (certW > 0.5) {
          el(frame, "rect", {
            x: 0,
            y: barY,
            width: U.r2(Math.max(2, certW)),
            height: barH,
            rx: 1.5,
            fill: isRobust ? T.viridian : T.terracotta,
          });
        }

        const colW = w / 3;
        const kpiTop = 48;
        const mCols = [
          { label: "NOMINAL MARGIN ρ̂", val: U.fmt(nomM, 3), col: T.indigo },
          {
            label: "CP PENALTY q_dec",
            val: qFinite ? "−" + U.fmt(Math.abs(qDec), 3) : "∞ (n=" + nCal + ")",
            col: T.ochre,
          },
          {
            label: "CERTIFIED MARGIN ρ_CP",
            val: (certM >= 0 ? "+" : "−") + U.fmt(Math.abs(certM), 3),
            col: isRobust ? T.viridian : T.terracotta,
          },
        ];

        mCols.forEach((mc, idx) => {
          const mx = idx * colW;
          if (idx > 0) {
            el(frame, "line", {
              x1: U.r2(mx - 8),
              y1: kpiTop - 6,
              x2: U.r2(mx - 8),
              y2: kpiTop + 44,
              stroke: T.ruleSoft,
              "stroke-width": 0.8,
            });
          }
          el(
            frame,
            "text",
            {
              x: U.r2(mx),
              y: kpiTop + 6,
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.7,
              "font-weight": 700,
            },
            mc.label
          );
          el(
            frame,
            "text",
            {
              x: U.r2(mx),
              y: kpiTop + 34,
              fill: mc.col,
              "font-family": T.fontMono,
              "font-size": 18,
              "font-weight": 700,
            },
            mc.val
          );
        });

        let clipNote = "";
        if (!qFinite) {
          clipNote =
            "Formal q_dec = ∞ (n=" +
            nCal +
            " < 9 at δ=" +
            U.fmt(deltaVal, 2) +
            ") → ρ_CP clipped to 0.000; cross-session calibration required.";
        } else if (qDec > nomM) {
          clipNote =
            "q_dec (" +
            U.fmt(qDec, 3) +
            ") > nominal margin ρ̂ (" +
            U.fmt(nomM, 3) +
            ") → ρ_CP clips to 0.000.";
        } else {
          clipNote =
            "Certified decision margin ρ_CP = max(0, ρ̂ − q_dec) holds at 1−δ = " +
            Math.round((1 - deltaVal) * 100) +
            "% (n=" +
            nCal +
            ").";
        }

        const noteY = kpiTop + 56;
        el(frame, "line", {
          x1: 0,
          y1: U.r2(noteY),
          x2: U.r2(w),
          y2: U.r2(noteY),
          stroke: T.ruleSoft,
          "stroke-width": 0.7,
        });
        const noteLines = U.wrapText(clipNote, w - 4, 7.6, 2, false);
        noteLines.forEach((line, idx) => {
          el(
            frame,
            "text",
            {
              x: 0,
              y: U.r2(noteY + 11 + idx * 10),
              fill: !isRobust ? T.ochre : T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.6,
            },
            line
          );
        });
      }
    );
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const width = Math.max(640, U.safeNum(cfg.width, 1200));
    const height = Math.max(520, U.safeNum(cfg.height, 760));
    const isDossier = String(cfg.density || "").toLowerCase() === "dossier" || height >= 950;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "integrity" });

    const ctxData = extractContext(bundle, st);
    const {
      meta,
      iData,
      novelty,
      normDis,
      totals,
      decMargin,
      profiles,
      fcRisk,
      echoNum,
      echoShare,
    } = ctxData;

    const certM =
      decMargin.certified_margin != null ? U.safeNum(decMargin.certified_margin, 0) : 0;
    const ecpRound = iData.ecp_round;
    const dispute = meta.center_of_disagreement || "";
    const satColor = fcRisk >= 0.35 || ecpRound != null ? T.ochre : T.viridian;

    Glyphs.drawMasthead(svg, width, {
      plateId: "PLATE III",
      domainTag: "DELIBERATIVE INTEGRITY & BELIEF ENGINE",
      title: "Deliberative Integrity & Belief Engine Voice Atlas",
      subtitle: dispute
        ? "Dispute Axis: " + dispute + " — DISSENT novelty decay, Hao taxonomy & Bayesian (a, u)"
        : (meta.title ? meta.title + " — " : "") +
          "DISSENT novelty saturation, Hao taxonomy & Bayesian uptake–anchoring",
      metaRight: "DISSENT 2612.03780 · BELIEF 2605.15343 · HAO 2606.00820",
      kpiCellWidth: 106,
      kpis: [
        {
          label: "ECP AUDIT",
          value: ecpRound != null ? "ECP " + formatRoundTag(ecpRound, 0) : "Active",
          accent: ecpRound != null ? T.ochre : T.viridian,
          valueColor: ecpRound != null ? T.ochre : T.viridian,
        },
        {
          label: "SAT. INDEX",
          value: U.fmt(fcRisk, 2),
          accent: satColor,
          valueColor: satColor,
        },
        {
          label: "LOW-NOV %",
          value: echoShare,
          accent: echoNum > 0.35 ? T.ochre : T.indigo,
        },
        {
          label: "MARGIN ρ_CP",
          value: (certM >= 0 ? "+" : "−") + U.fmt(Math.abs(certM), 3),
          accent: certM > 0 ? T.viridian : T.terracotta,
          valueColor: certM > 0 ? T.viridian : T.terracotta,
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

    if (!novelty.length && !normDis.length && !profiles.length) {
      const emptyPanel = PanelEngine.createLayeredPanel(svg, {
        id: "integrity-empty",
        x: m,
        y: 120,
        width: totalW,
        height: Math.max(120, height - 170),
      });
      emptyPanel.mountFrame("empty", (frame) => {
        drawPanelEmpty(frame, totalW, Math.max(120, height - 170), "No deliberative integrity data available");
      });
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "PROVENANCE: Kong et al. DISSENT (2612.03780) · Yang et al. Belief Engine (2605.15343) · Hao et al. (2606.00820) · Dey & Marchetti Thm 2 (2610.28285)",
        "KLENS · ARCHIVAL OBSERVATORY"
      );
      return svg;
    }

    const bodyTop = 118;
    const bodyBottom = height - 46;
    const bodyH = Math.max(360, bodyBottom - bodyTop);
    const ecpNote =
      ecpRound != null
        ? "ECP @ " + formatRoundTag(ecpRound, 0) + " · 2612.03780"
        : "No ECP · 2612.03780";
    const nonAnchMoves =
      U.safeNum(totals.evidence_shift, 0) +
      U.safeNum(totals.echo_assimilation, 0) +
      U.safeNum(totals.isolation, 0);
    const marginStatus = certM > 0 ? "CERTIFIED ROBUST" : "CLIPPED TO 0.000";

    el(svg, "line", {
      x1: U.r2(midX),
      y1: U.r2(bodyTop + 6),
      x2: U.r2(midX),
      y2: U.r2(bodyBottom),
      stroke: T.rule,
      "stroke-width": 0.75,
    });

    if (!isDossier) {
      const rowGap = 14;
      const row1H = Math.round((bodyH - rowGap) * 0.71);
      const row2H = bodyH - rowGap - row1H;
      const row1Y = bodyTop;
      const row2Y = row1Y + row1H + rowGap;

      const yA = Glyphs.drawSectionHeader(svg, leftX, row1Y, colW, "A", "Evidence Saturation & ECP Audit", ecpNote);
      const pA = PanelEngine.createLayeredPanel(svg, {
        id: "integrity-novelty",
        x: leftX,
        y: yA + 2,
        width: colW,
        height: row1H - (yA - row1Y) - 2,
      });
      renderNoveltyPanel(pA, bundle, st, { width: pA.rect.width, height: pA.rect.height });

      const yB = Glyphs.drawSectionHeader(
        svg,
        rightX,
        row1Y,
        colW,
        "B",
        "Belief Engine Voice-Glyph Atlas",
        "(a, u) · 2605.15343 · a=1.5, u=0.72"
      );
      const pB = PanelEngine.createLayeredPanel(svg, {
        id: "integrity-belief_atlas",
        x: rightX,
        y: yB + 2,
        width: colW,
        height: row1H - (yB - row1Y) - 2,
      });
      renderBeliefAtlasPanel(pB, bundle, st, {
        width: pB.rect.width,
        height: pB.rect.height,
        inBroadsheet: true,
      });

      const yC = Glyphs.drawSectionHeader(
        svg,
        leftX,
        row2Y,
        colW,
        "C",
        "Aggregate Transition Breakdown",
        nonAnchMoves + " non-anchored moves"
      );
      const pC = PanelEngine.createLayeredPanel(svg, {
        id: "integrity-moves-summary",
        x: leftX,
        y: yC + 2,
        width: colW,
        height: row2H - (yC - row2Y) - 2,
      });
      renderTransitionBreakdownPanel(pC, bundle, st, {
        width: pC.rect.width,
        height: pC.rect.height,
        showFootnote: true,
      });

      const yD = Glyphs.drawSectionHeader(
        svg,
        rightX,
        row2Y,
        colW,
        "D",
        "Theorem 2 Conformal Decision Margin",
        marginStatus
      );
      const pD = PanelEngine.createLayeredPanel(svg, {
        id: "integrity-margin",
        x: rightX,
        y: yD + 2,
        width: colW,
        height: row2H - (yD - row2Y) - 2,
      });
      renderMarginPanel(pD, bundle, st, { width: pD.rect.width, height: pD.rect.height });

      Glyphs.drawColophon(
        svg,
        width,
        height,
        "PROVENANCE: Kong et al. DISSENT (2612.03780) · Yang et al. Belief Engine (2605.15343) · Hao et al. (2606.00820) · Dey & Marchetti Thm 2 (2610.28285)",
        "KLENS · ARCHIVAL OBSERVATORY"
      );
      return svg;
    }

    const rowGap1 = 14;
    const rowGap2 = 16;
    const usableH = bodyH - rowGap1 - rowGap2;
    const row1H = Math.round(usableH * 0.322);
    const row2H = Math.round(usableH * 0.486);
    const row3H = usableH - row1H - row2H;
    const row1Y = bodyTop;
    const row2Y = row1Y + row1H + rowGap1;
    const row3Y = row2Y + row2H + rowGap2;

    const yA = Glyphs.drawSectionHeader(svg, leftX, row1Y, colW, "A", "Evidence Saturation & ECP Audit", ecpNote);
    const pA = PanelEngine.createLayeredPanel(svg, {
      id: "integrity-novelty",
      x: leftX,
      y: yA + 2,
      width: colW,
      height: row1H - (yA - row1Y) - 2,
    });
    renderNoveltyPanel(pA, bundle, st, { width: pA.rect.width, height: pA.rect.height });

    const yB = Glyphs.drawSectionHeader(
      svg,
      rightX,
      row1Y,
      colW,
      "B",
      "Novel-Evidence vs. Low-Novelty Conv.",
      "Low-Nov " + echoShare + " · 2606.00820"
    );
    const pB = PanelEngine.createLayeredPanel(svg, {
      id: "integrity-moves",
      x: rightX,
      y: yB + 2,
      width: colW,
      height: row1H - (yB - row1Y) - 2,
    });
    renderMovesPanel(pB, bundle, st, { width: pB.rect.width, height: pB.rect.height });

    const yC = Glyphs.drawSectionHeader(
      svg,
      leftX,
      row2Y,
      colW,
      "C",
      "Belief Engine Voice-Glyph Atlas",
      "(a, u) · 2605.15343 · a=1.5, u=0.72"
    );
    const pC = PanelEngine.createLayeredPanel(svg, {
      id: "integrity-belief_atlas",
      x: leftX,
      y: yC + 2,
      width: colW,
      height: row2H - (yC - row2Y) - 2,
    });
    renderBeliefAtlasPanel(pC, bundle, st, {
      width: pC.rect.width,
      height: pC.rect.height,
      inBroadsheet: true,
    });

    const collObs = Array.isArray(iData.collective_obs_stance) ? iData.collective_obs_stance : [];
    const lastColl = collObs.length ? U.safeNum(collObs[collObs.length - 1], 0) : 0;
    const yD = Glyphs.drawSectionHeader(
      svg,
      rightX,
      row2Y,
      colW,
      "D",
      "Stance Trajectories & Decision Boundary",
      "S(t) ∈ [−1,+1] · S̄(T)=" + signedFmt(lastColl, 2)
    );
    const pD = PanelEngine.createLayeredPanel(svg, {
      id: "integrity-stances",
      x: rightX,
      y: yD + 2,
      width: colW,
      height: row2H - (yD - row2Y) - 2,
    });
    renderStancesPanel(pD, bundle, st, { width: pD.rect.width, height: pD.rect.height });

    const yE = Glyphs.drawSectionHeader(
      svg,
      leftX,
      row3Y,
      colW,
      "E",
      "Aggregate Transition Breakdown",
      nonAnchMoves + " non-anchored moves"
    );
    const pE = PanelEngine.createLayeredPanel(svg, {
      id: "integrity-moves-summary",
      x: leftX,
      y: yE + 2,
      width: colW,
      height: row3H - (yE - row3Y) - 2,
    });
    renderTransitionBreakdownPanel(pE, bundle, st, {
      width: pE.rect.width,
      height: pE.rect.height,
      showFootnote: false,
    });

    const yF = Glyphs.drawSectionHeader(
      svg,
      rightX,
      row3Y,
      colW,
      "F",
      "Theorem 2 Conformal Decision Margin",
      marginStatus
    );
    const pF = PanelEngine.createLayeredPanel(svg, {
      id: "integrity-margin",
      x: rightX,
      y: yF + 2,
      width: colW,
      height: row3H - (yF - row3Y) - 2,
    });
    renderMarginPanel(pF, bundle, st, { width: pF.rect.width, height: pF.rect.height });

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "PROVENANCE: Kong et al. DISSENT (2612.03780) · Yang et al. Belief Engine (2605.15343) · Hao et al. (2606.00820) · Dey & Marchetti Thm 2 (2610.28285)",
      "KLENS · ARCHIVAL OBSERVATORY"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("integrity", "novelty", renderNoveltyPanel, {
      letter: "A",
      title: "Evidence Saturation & ECP Stopping Audit",
      rightNote: "Kong et al. 2612.03780",
      width: 640,
      height: 420,
    });
    Panels.register("integrity", "moves", renderMovesPanel, {
      letter: "B",
      title: "Novel-Evidence vs. Low-Novelty Convergence",
      rightNote: "Hao et al. 2606.00820",
      width: 640,
      height: 420,
    });
    Panels.register("integrity", "belief_atlas", renderBeliefAtlasPanel, {
      letter: "C",
      title: "Belief Engine Voice-Glyph Atlas",
      rightNote: "(a, u) · Yang et al. 2605.15343",
      width: 660,
      height: 500,
    });
    Panels.register("integrity", "stances", renderStancesPanel, {
      letter: "D",
      title: "Stance Trajectories & Decision Boundary",
      rightNote: "S(t) ∈ [−1, +1]",
      width: 660,
      height: 460,
    });
    Panels.register("integrity", "margin", renderMarginPanel, {
      letter: "F",
      title: "Theorem 2 Conformal Decision Margin",
      rightNote: "Dey & Marchetti 2610.28285",
      width: 640,
      height: 260,
    });
  }

  return {
    render,
    panels: {
      novelty: renderNoveltyPanel,
      moves: renderMovesPanel,
      belief_atlas: renderBeliefAtlasPanel,
      stances: renderStancesPanel,
      margin: renderMarginPanel,
    },
  };
});
