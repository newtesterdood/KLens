(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.spectrum = mod;
  root.KLensLensSpectrum = mod;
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

  function formatConfPct(wfConf) {
    if (wfConf == null || !Number.isFinite(Number(wfConf))) return "—";
    return Math.round(U.clamp(Number(wfConf), 0, 1) * 100) + "%";
  }

  function formatTcert(tCert, lam2) {
    if (lam2 != null && Number.isFinite(Number(lam2)) && Number(lam2) >= 0.999) return "uncert";
    if (tCert == null || !Number.isFinite(Number(tCert)) || Number(tCert) >= 999) return "uncert";
    return Math.round(Number(tCert)) + "r";
  }

  function formatRoundTag(rawVal, idx) {
    if (rawVal == null) return "R" + (idx + 1);
    const s = String(rawVal).trim();
    if (!s) return "R" + (idx + 1);
    return /^[0-9]+$/.test(s) ? "R" + s : s;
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

  function drawPanelEmpty(layer, w, h, message) {
    el(layer, "rect", {
      x: 6,
      y: 6,
      width: U.r2(Math.max(20, w - 12)),
      height: U.r2(Math.max(20, h - 12)),
      fill: T.strataWarm,
      "fill-opacity": 0.52,
      stroke: T.rule,
      "stroke-dasharray": "4 3",
      "stroke-width": 0.8,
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
      U.trunc(message || "Insufficient spectral telemetry", 72)
    );
  }

  function extractContext(bundle, state) {
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const lenses = b.lenses || {};
    const sp = lenses.spectrum || {};
    const rig = lenses.rigor || {};
    const bas = lenses.basins || {};
    const time = U.resolveTime(b, st);
    const rounds = Array.isArray(b.rounds) ? b.rounds : [];

    const prefixSpectra = Array.isArray(sp.prefix_spectra) ? sp.prefix_spectra : [];
    const evalRounds =
      Array.isArray(sp.eval_rounds) && sp.eval_rounds.length
        ? sp.eval_rounds
        : prefixSpectra.map((p, idx) => (p && p.round != null ? p.round : idx + 2));

    const rawModeTraj = Array.isArray(sp.mode_trajectories) ? sp.mode_trajectories : [];
    const modeTraj = [];
    for (let m = 0; m < Math.min(4, rawModeTraj.length); m++) {
      if (Array.isArray(rawModeTraj[m])) modeTraj.push(rawModeTraj[m]);
    }

    const termEigs = Array.isArray(sp.terminal_eigenvalues)
      ? sp.terminal_eigenvalues
      : Array.isArray(rig.terminal_eigenvalues)
        ? rig.terminal_eigenvalues
        : [];

    const oscModes = Array.isArray(sp.terminal_oscillatory_modes)
      ? sp.terminal_oscillatory_modes
      : Array.isArray(sp.oscillatory_modes)
        ? sp.oscillatory_modes
        : termEigs.filter((e) => e && e.is_oscillatory && U.safeNum(e.imag, 0) > 1e-4);

    const monoModes = Array.isArray(sp.terminal_monotonic_modes)
      ? sp.terminal_monotonic_modes
      : termEigs.filter((e) => e && !e.is_oscillatory && !e.is_bias);

    const bifWarnings = Array.isArray(sp.bifurcation_warnings) ? sp.bifurcation_warnings : [];
    const tg = sp.transient_growth && typeof sp.transient_growth === "object" ? sp.transient_growth : {};

    const termL2 =
      sp.terminal_lambda_2 != null && Number.isFinite(Number(sp.terminal_lambda_2))
        ? Number(sp.terminal_lambda_2)
        : sp.lambda_2 != null && Number.isFinite(Number(sp.lambda_2))
          ? Number(sp.lambda_2)
          : meta.summary && meta.summary.final_lambda2 != null
            ? Number(meta.summary.final_lambda2)
            : null;

    const specGap =
      sp.terminal_spectral_gap != null && Number.isFinite(Number(sp.terminal_spectral_gap))
        ? Number(sp.terminal_spectral_gap)
        : null;

    const tCertRaw =
      meta.summary && meta.summary.final_t_cert_koopman != null
        ? meta.summary.final_t_cert_koopman
        : sp.t_cert != null
          ? sp.t_cert
          : bas.t_cert;

    const wfConf =
      rig.walk_forward_confidence != null && Number.isFinite(Number(rig.walk_forward_confidence))
        ? Number(rig.walk_forward_confidence)
        : bas.koopman_fit_confidence != null && Number.isFinite(Number(bas.koopman_fit_confidence))
          ? Number(bas.koopman_fit_confidence)
          : meta.summary && meta.summary.final_walk_forward_confidence != null
            ? Number(meta.summary.final_walk_forward_confidence)
            : null;

    const nuF =
      tg.non_normality_index != null && Number.isFinite(Number(tg.non_normality_index))
        ? U.clamp(Number(tg.non_normality_index), 0, 1)
        : null;

    const peakOpNorm =
      tg.peak_operator_norm != null && Number.isFinite(Number(tg.peak_operator_norm))
        ? Number(tg.peak_operator_norm)
        : null;

    const peakOpStep =
      tg.peak_operator_step != null && Number.isFinite(Number(tg.peak_operator_step))
        ? Number(tg.peak_operator_step)
        : 0;

    const peakAmp =
      tg.peak_amplification_factor != null && Number.isFinite(Number(tg.peak_amplification_factor))
        ? Number(tg.peak_amplification_factor)
        : null;

    const hasOvershoot = Boolean(tg.has_transient_overshoot);

    const seekRound =
      typeof st.onSeekRound === "function"
        ? st.onSeekRound
        : typeof st.onSelectRound === "function"
          ? st.onSelectRound
          : null;

    const roundIdToIdx = new Map();
    for (let i = 0; i < rounds.length; i++) {
      const r = rounds[i];
      if (r && r.round_id != null) roundIdToIdx.set(Number(r.round_id), i);
      else if (r && r.round != null) roundIdToIdx.set(Number(r.round), i);
      else roundIdToIdx.set(i + 1, i);
    }

    return {
      meta,
      sp,
      time,
      rounds,
      prefixSpectra,
      evalRounds,
      modeTraj,
      termEigs,
      oscModes,
      monoModes,
      bifWarnings,
      tg,
      termL2,
      specGap,
      tCertStr: formatTcert(tCertRaw, termL2),
      wfConf,
      wfConfPct: formatConfPct(wfConf),
      nuF,
      peakOpNorm,
      peakOpStep,
      peakAmp,
      hasOvershoot,
      seekRound,
      roundIdToIdx,
    };
  }

  function resolveEvalRoundIdx(evalVal, fallbackIdx, d) {
    const n = Number(evalVal);
    if (Number.isFinite(n) && d.roundIdToIdx.has(n)) return d.roundIdToIdx.get(n);
    if (Number.isFinite(n) && n >= 1) return Math.max(0, Math.round(n) - 1);
    return fallbackIdx;
  }

  function renderWaterfallPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(240, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(160, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const nEval = d.evalRounds.length;
    const isPaper = T.name === "paper";

    panel.clearInk();
    panel.pruneEntities([]);

    if (!nEval || !d.modeTraj.length) {
      panel.mountFrame("wf-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "Insufficient prefix rounds for multi-mode spectral waterfall");
      });
      return;
    }

    const pX = 46;
    const pY = 24;
    const pW = Math.max(120, w - pX - 16);
    const pH = Math.max(76, h - pY - 46);

    let maxVal = 1.08;
    for (let m = 0; m < d.modeTraj.length; m++) {
      const arr = d.modeTraj[m];
      for (let i = 0; i < arr.length; i++) {
        const v = Number(arr[i]);
        if (Number.isFinite(v) && v * 1.14 > maxVal) maxVal = v * 1.14;
      }
    }
    const yMin = 0;
    const yMax = Math.max(1.2, Math.min(2.4, Math.ceil(maxVal * 10) / 10));
    const mapX = (i) => (nEval === 1 ? pX + pW * 0.5 : pX + (i / (nEval - 1)) * pW);
    const mapY = (v) => pY + pH - ((U.clamp(v, yMin, yMax) - yMin) / (yMax - yMin || 1)) * pH;

    const y085 = mapY(0.85);
    const y100 = mapY(1.0);

    const modeSpecs = [
      { label: "|λ₂| Dominant", col: T.indigo, width: 2.35, dash: null },
      { label: "|λ₃| Mode 3", col: T.viridian, width: 1.85, dash: null },
      { label: "|λ₄| Mode 4", col: T.ochre, width: 1.6, dash: "4.5 2.5" },
      { label: "|λ₅| Mode 5", col: T.aubergine, width: 1.5, dash: "2.2 2.2" },
    ];

    panel.mountFrame(
      "wf:" + U.r2(w) + "x" + U.r2(h) + ":" + U.r2(yMax) + ":" + nEval + ":" + T.name,
      (frame) => {
        const guardTxt =
          "T_cert = " +
          d.tCertStr +
          "  ·  WF Fit Conf = " +
          d.wfConfPct +
          "  ·  Khan & Dey (2608.05956)";
        el(
          frame,
          "text",
          {
            x: U.r2(pX),
            y: 13.5,
            fill: d.wfConf != null && d.wfConf < 0.5 ? T.ochre : T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.9,
            "font-weight": 600,
          },
          U.trunc(guardTxt, Math.max(24, Math.floor(pW / 5.1)))
        );

        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(y085),
          width: U.r2(pW),
          height: U.r2(Math.max(0, pY + pH - y085)),
          fill: T.viridianSoft,
          "fill-opacity": isPaper ? 0.62 : 0.44,
        });
        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(y100),
          width: U.r2(pW),
          height: U.r2(Math.max(0, y085 - y100)),
          fill: T.ochreSoft,
          "fill-opacity": isPaper ? 0.66 : 0.46,
        });
        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(Math.max(0, y100 - pY)),
          fill: T.terracottaSoft,
          "fill-opacity": isPaper ? 0.66 : 0.48,
        });

        U.niceTicks(yMin, yMax, 5).forEach((tv) => {
          const gy = mapY(tv);
          if (gy < pY - 2 || gy > pY + pH + 2) return;
          el(frame, "line", {
            x1: U.r2(pX),
            y1: U.r2(gy),
            x2: U.r2(pX + pW),
            y2: U.r2(gy),
            stroke: T.ruleSoft,
            "stroke-width": 0.7,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(pX - 7),
              y: U.r2(gy),
              dy: "0.35em",
              "text-anchor": "end",
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 8.2,
            },
            U.fmt(tv, 2)
          );
        });

        el(frame, "line", {
          x1: U.r2(pX),
          y1: U.r2(y085),
          x2: U.r2(pX + pW),
          y2: U.r2(y085),
          stroke: T.ochre,
          "stroke-dasharray": "4 3",
          "stroke-width": 1.0,
          "stroke-opacity": 0.85,
        });
        el(frame, "line", {
          x1: U.r2(pX),
          y1: U.r2(y100),
          x2: U.r2(pX + pW),
          y2: U.r2(y100),
          stroke: T.terracotta,
          "stroke-dasharray": "5 3",
          "stroke-width": 1.15,
          "stroke-opacity": 0.9,
        });

        el(
          frame,
          "text",
          {
            x: U.r2(pX + 6),
            y: U.r2(y100 - 4),
            fill: T.terracotta,
            "font-family": T.fontMono,
            "font-size": 7.5,
            "font-weight": 700,
          },
          "1.00 DIVERGENT"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(pX + 6),
            y: U.r2(y085 + 9.5),
            fill: T.ochre,
            "font-family": T.fontMono,
            "font-size": 7.5,
            "font-weight": 700,
          },
          "0.85 METASTABLE"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(pX + 6),
            y: U.r2(pY + pH - 6),
            fill: T.viridian,
            "font-family": T.fontSans,
            "font-size": 7.8,
            "font-weight": 600,
          },
          "Contractive (< 0.85)"
        );

        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(pH),
          fill: "none",
          stroke: T.rule,
          "stroke-width": 0.8,
        });

        const ly = h - 10;
        let lx = pX;
        for (let m = 0; m < Math.min(modeSpecs.length, d.modeTraj.length); m++) {
          const spc = modeSpecs[m];
          const itemW = 20 + U.approxTextWidth(spc.label, 8.0, true);
          if (lx + itemW > w - 12) break;
          el(frame, "line", {
            x1: U.r2(lx),
            y1: U.r2(ly),
            x2: U.r2(lx + 15),
            y2: U.r2(ly),
            stroke: spc.col,
            "stroke-width": spc.width,
            "stroke-dasharray": spc.dash,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(lx + 19),
              y: U.r2(ly),
              dy: "0.35em",
              fill: T.ink,
              "font-family": T.fontMono,
              "font-size": 8.0,
            },
            spc.label
          );
          lx += itemW + 14;
        }

        if (d.bifWarnings.length && lx + 96 < w - 8) {
          el(frame, "polygon", {
            points:
              U.r2(lx + 5) +
              "," +
              U.r2(ly - 4) +
              " " +
              U.r2(lx + 9) +
              "," +
              U.r2(ly) +
              " " +
              U.r2(lx + 5) +
              "," +
              U.r2(ly + 4) +
              " " +
              U.r2(lx + 1) +
              "," +
              U.r2(ly),
            fill: T.terracotta,
            stroke: T.strata,
            "stroke-width": 0.7,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(lx + 14),
              y: U.r2(ly),
              dy: "0.35em",
              fill: T.terracotta,
              "font-family": T.fontMono,
              "font-size": 8.0,
              "font-weight": 700,
            },
            "Bifurcation Pin"
          );
        }
      }
    );

    let nowPos = -1;
    for (let i = 0; i < nEval; i++) {
      if (resolveEvalRoundIdx(d.evalRounds[i], i, d) === d.time.nowIdx) {
        nowPos = i;
        break;
      }
    }

    const allPlottedPts = [];

    panel.appendInk("wf-series", (ink) => {
      if (nowPos >= 0) {
        const nx = mapX(nowPos);
        el(ink, "line", {
          x1: U.r2(nx),
          y1: U.r2(pY),
          x2: U.r2(nx),
          y2: U.r2(pY + pH),
          stroke: T.ochre,
          "stroke-dasharray": "3 2.5",
          "stroke-width": 1.05,
          "stroke-opacity": 0.7,
        });
      }

      const drawOrder = [3, 1, 2, 0];
      for (let dIdx = 0; dIdx < drawOrder.length; dIdx++) {
        const m = drawOrder[dIdx];
        if (m >= Math.min(modeSpecs.length, d.modeTraj.length)) continue;
        const arr = d.modeTraj[m];
        const spc = modeSpecs[m];
        const pts = [];
        for (let i = 0; i < nEval; i++) {
          const raw = arr[i];
          if (raw != null && Number.isFinite(Number(raw))) {
            const pt = [mapX(i), mapY(Number(raw))];
            pts.push(pt);
            allPlottedPts.push(pt);
          } else {
            pts.push(null);
          }
        }
        const pathD = U.polylinePath(pts);
        if (pathD) {
          el(ink, "path", {
            d: pathD,
            fill: "none",
            stroke: spc.col,
            "stroke-width": spc.width,
            "stroke-dasharray": spc.dash,
            "stroke-linejoin": "round",
            "stroke-linecap": "round",
          });
        }
        for (let i = 0; i < pts.length; i++) {
          if (!pts[i]) continue;
          const rIdx = resolveEvalRoundIdx(d.evalRounds[i], i, d);
          const dotAttrs = {
            cx: U.r2(pts[i][0]),
            cy: U.r2(pts[i][1]),
            r: m === 0 ? 3.2 : 2.2,
            fill: spc.col,
            stroke: T.strata,
            "stroke-width": m === 0 ? 0.95 : 0.65,
          };
          if (d.seekRound) {
            dotAttrs.className = "k-hit";
            dotAttrs.onClick = () => d.seekRound(rIdx);
          }
          el(ink, "circle", dotAttrs);
        }
      }

      const xIdxs = U.sampleIndices(nEval, Math.min(10, nEval), nowPos >= 0 ? [nowPos] : []);
      let prevTx = -Infinity;
      for (let k = 0; k < xIdxs.length; k++) {
        const si = xIdxs[k];
        const tx = mapX(si);
        if (k > 0 && tx - prevTx < 26 && si !== nEval - 1) continue;
        prevTx = tx;
        const rIdx = resolveEvalRoundIdx(d.evalRounds[si], si, d);
        const tAttrs = {
          x: U.r2(tx),
          y: U.r2(pY + pH + 13.5),
          "text-anchor": "middle",
          fill: si === nowPos ? T.ochre : T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.2,
          "font-weight": si === nowPos ? 700 : 500,
        };
        if (d.seekRound) {
          tAttrs.className = "k-hit";
          tAttrs.onClick = () => d.seekRound(rIdx);
        }
        el(ink, "text", tAttrs, formatRoundTag(d.evalRounds[si], si));
      }
    });

    const activeIds = [];
    const placedBoxes = [
      { x: pX + 2, y: y100 - 13, w: 92, h: 13 },
      { x: pX + 2, y: y085 + 1, w: 96, h: 13 },
      { x: pX + 2, y: pY + pH - 15, w: 112, h: 14 },
    ];

    const warningsToShow = d.bifWarnings.slice(-3);
    for (let wi = 0; wi < warningsToShow.length; wi++) {
      const bw = warningsToShow[wi];
      if (!bw) continue;
      let ei = -1;
      for (let i = 0; i < nEval; i++) {
        if (Number(d.evalRounds[i]) === Number(bw.round)) {
          ei = i;
          break;
        }
      }
      if (ei < 0) ei = nEval - 1;
      const bxPt = mapX(ei);
      const byPt = mapY(U.safeNum(bw.magnitude, 0.85));
      const eid = "bif:" + wi;
      activeIds.push(eid);

      const perStr =
        bw.is_oscillatory && bw.period != null && Number.isFinite(Number(bw.period))
          ? " · P=" + U.fmt(bw.period, 1) + "r"
          : "";
      const bLbl =
        "R" +
        (bw.round != null ? bw.round : ei + 2) +
        " |λ" +
        (bw.mode_rank != null ? bw.mode_rank : 3) +
        "|=" +
        U.fmt(bw.magnitude, 3) +
        perStr;
      const boxW = Math.min(pW * 0.45, Math.ceil(U.approxTextWidth(bLbl, 7.8, true) + 12));
      const boxH = 18;

      const cands = [
        { x: bxPt - boxW - 18, y: byPt + 24 },
        { x: bxPt - boxW - 18, y: y085 + 22 },
        { x: bxPt - boxW - 18, y: byPt - boxH / 2 },
        { x: bxPt - boxW - 18, y: byPt - boxH - 18 },
        { x: bxPt + 14, y: byPt + 16 },
        { x: bxPt - boxW / 2, y: byPt + 24 },
        { x: bxPt - boxW / 2, y: pY + pH - boxH - 10 },
      ];
      let bestBox = {
        x: U.clamp(bxPt - boxW - 18, pX + 6, Math.max(pX + 6, pX + pW - boxW - 6)),
        y: U.clamp(byPt + 22, pY + 4, Math.max(pY + 4, pY + pH - boxH - 4)),
        w: boxW,
        h: boxH,
      };
      let bestScore = Infinity;
      for (let c = 0; c < cands.length; c++) {
        const cx = U.clamp(cands[c].x, pX + 6, Math.max(pX + 6, pX + pW - boxW - 6));
        const cy = U.clamp(cands[c].y, pY + 4, Math.max(pY + 4, pY + pH - boxH - 4));
        const cand = { x: cx, y: cy, w: boxW, h: boxH };
        let sc = 0;
        for (let o = 0; o < placedBoxes.length; o++) {
          if (boxesOverlap(cand, placedBoxes[o], 3)) sc += 8000;
        }
        if (boxesOverlap(cand, { x: bxPt - 10, y: byPt - 10, w: 20, h: 20 }, 0)) sc += 800;
        if (y100 >= cand.y - 3 && y100 <= cand.y + cand.h + 3) sc += 260;
        if (y085 >= cand.y - 2 && y085 <= cand.y + cand.h + 2) sc += 140;
        for (let m = 0; m < Math.min(4, d.modeTraj.length); m++) {
          const arr = d.modeTraj[m];
          for (let i = 0; i < nEval - 1; i++) {
            const v0 = arr[i];
            const v1 = arr[i + 1];
            if (v0 == null || v1 == null) continue;
            const x0 = mapX(i);
            const y0 = mapY(Number(v0));
            const x1 = mapX(i + 1);
            const y1 = mapY(Number(v1));
            for (let s = 0; s <= 4; s++) {
              const t = s / 4;
              const sx = x0 + (x1 - x0) * t;
              const sy = y0 + (y1 - y0) * t;
              if (sx >= cand.x - 4 && sx <= cand.x + cand.w + 4 && sy >= cand.y - 4 && sy <= cand.y + cand.h + 4) {
                sc += 240;
              }
            }
          }
        }
        sc += 0.14 * Math.hypot(cx + boxW / 2 - bxPt, cy + boxH / 2 - byPt);
        if (sc < bestScore) {
          bestScore = sc;
          bestBox = cand;
        }
      }
      placedBoxes.push(bestBox);

      panel.syncEntity(eid, { x: 0, y: 0, contentKey: bLbl + ":" + T.name }, (g) => {
        const ax = U.clamp(bxPt, bestBox.x + 4, bestBox.x + bestBox.w - 4);
        const ay = U.clamp(byPt, bestBox.y + 2, bestBox.y + bestBox.h - 2);
        Glyphs.curvedLeader(g, bxPt, byPt, ax, ay, T.terracotta);
        el(g, "circle", {
          cx: U.r2(bxPt),
          cy: U.r2(byPt),
          r: 7.2,
          fill: "none",
          stroke: T.terracotta,
          "stroke-width": 1.1,
          "stroke-opacity": 0.78,
        });
        el(g, "polygon", {
          points:
            U.r2(bxPt) +
            "," +
            U.r2(byPt - 4.6) +
            " " +
            U.r2(bxPt + 4.6) +
            "," +
            U.r2(byPt) +
            " " +
            U.r2(bxPt) +
            "," +
            U.r2(byPt + 4.6) +
            " " +
            U.r2(bxPt - 4.6) +
            "," +
            U.r2(byPt),
          fill: T.terracotta,
          stroke: T.paper,
          "stroke-width": 0.85,
        });
        el(g, "rect", {
          x: U.r2(bestBox.x),
          y: U.r2(bestBox.y),
          width: U.r2(bestBox.w),
          height: U.r2(bestBox.h),
          rx: 1.5,
          fill: T.paper,
          "fill-opacity": 0.95,
          stroke: T.terracotta,
          "stroke-width": 0.85,
          "stroke-opacity": 0.82,
        });
        el(
          g,
          "text",
          {
            x: U.r2(bestBox.x + bestBox.w / 2),
            y: U.r2(bestBox.y + bestBox.h / 2),
            dy: "0.35em",
            "text-anchor": "middle",
            fill: T.terracotta,
            "font-family": T.fontMono,
            "font-size": 7.8,
            "font-weight": 700,
          },
          bLbl
        );
      });
    }

    if (d.termL2 != null && nEval >= 1) {
      const lxPt = mapX(nEval - 1);
      const lyPt = mapY(d.termL2);
      const eid = "l2-end";
      activeIds.push(eid);
      const l2Col = d.termL2 >= 1.0 ? T.terracotta : d.termL2 >= 0.85 ? T.ochre : T.viridian;
      panel.syncEntity(eid, { x: lxPt, y: lyPt, contentKey: U.fmt(d.termL2, 3) + ":" + T.name }, (g) => {
        el(g, "circle", {
          cx: 0,
          cy: 0,
          r: 6.4,
          fill: "none",
          stroke: l2Col,
          "stroke-width": 1.15,
        });
        el(g, "circle", {
          cx: 0,
          cy: 0,
          r: 3.6,
          fill: l2Col,
          stroke: T.strata,
          "stroke-width": 0.9,
        });
      });
    }

    panel.pruneEntities(activeIds);
  }

  function renderSeismographPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(240, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(180, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const tg = d.tg || {};
    const steps = Array.isArray(tg.steps) ? tg.steps : [];
    const opNorms = Array.isArray(tg.operator_norms) ? tg.operator_norms : [];
    const asymEnv = Array.isArray(tg.asymptotic_envelope) ? tg.asymptotic_envelope : [];
    const nSteps = Math.min(steps.length, opNorms.length);
    const isPaper = T.name === "paper";

    panel.clearInk();
    panel.pruneEntities([]);

    if (nSteps < 2) {
      panel.mountFrame("seis-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "Insufficient horizon steps for transient-growth seismograph");
      });
      return;
    }

    const gaugeH = Math.max(46, Math.min(58, Math.round(h * 0.22)));
    const pX = 44;
    const pY = 22;
    const pW = Math.max(110, w - pX - 16);
    const pH = Math.max(70, h - pY - gaugeH - 36);

    const allVals = [];
    for (let i = 0; i < nSteps; i++) {
      const a = Number(opNorms[i]);
      const b = Number(asymEnv[i]);
      if (Number.isFinite(a)) allVals.push(a);
      if (Number.isFinite(b)) allVals.push(b);
    }
    const yMin = 0;
    const yMax = Math.max(1.35, Math.max(1.0, ...allVals) * 1.18);

    const mapX = (i) => pX + (i / Math.max(1, nSteps - 1)) * pW;
    const mapY = (v) => pY + pH - ((U.clamp(v, yMin, yMax) - yMin) / (yMax - yMin || 1)) * pH;
    const y1 = mapY(1.0);
    const opCol = d.hasOvershoot ? T.terracotta : T.indigo;

    panel.mountFrame(
      "seis:" + U.r2(w) + "x" + U.r2(h) + ":" + U.r2(yMax) + ":" + (d.hasOvershoot ? "O" : "N") + ":" + T.name,
      (frame) => {
        const legItems = [
          { label: "||Kᵏ||₂ Operator Norm", col: opCol, dash: null, width: 2.1 },
          { label: "|λ₂|ᵏ Asymptotic", col: T.inkStrong, dash: "4.5 3", width: 1.5 },
        ];
        if (d.hasOvershoot) {
          legItems.push({ label: "Transient Overshoot", col: T.terracotta, isFill: true });
        }
        let lx = pX;
        const ly = 11;
        for (let i = 0; i < legItems.length; i++) {
          const li = legItems[i];
          const iw = 18 + U.approxTextWidth(li.label, 7.6, true);
          if (lx + iw > w - 8) break;
          if (li.isFill) {
            el(frame, "rect", {
              x: U.r2(lx),
              y: U.r2(ly - 4),
              width: 12,
              height: 8,
              fill: li.col,
              "fill-opacity": 0.22,
              stroke: li.col,
              "stroke-width": 0.7,
            });
          } else {
            el(frame, "line", {
              x1: U.r2(lx),
              y1: U.r2(ly),
              x2: U.r2(lx + 13),
              y2: U.r2(ly),
              stroke: li.col,
              "stroke-width": li.width,
              "stroke-dasharray": li.dash,
            });
          }
          el(
            frame,
            "text",
            {
              x: U.r2(lx + 17),
              y: U.r2(ly + 2.8),
              fill: T.ink,
              "font-family": T.fontMono,
              "font-size": 7.6,
            },
            li.label
          );
          lx += iw + 12;
        }

        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(pH),
          fill: T.strata,
          stroke: T.rule,
          "stroke-width": 0.75,
        });

        U.niceTicks(yMin, yMax, 5).forEach((tv) => {
          const gy = mapY(tv);
          if (gy < pY - 2 || gy > pY + pH + 2) return;
          el(frame, "line", {
            x1: U.r2(pX),
            y1: U.r2(gy),
            x2: U.r2(pX + pW),
            y2: U.r2(gy),
            stroke: T.ruleSoft,
            "stroke-width": 0.65,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(pX - 6),
              y: U.r2(gy),
              dy: "0.35em",
              "text-anchor": "end",
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 8.0,
            },
            U.fmt(tv, 2)
          );
        });

        el(frame, "line", {
          x1: U.r2(pX),
          y1: U.r2(y1),
          x2: U.r2(pX + pW),
          y2: U.r2(y1),
          stroke: T.inkMuted,
          "stroke-dasharray": "2.5 2.5",
          "stroke-width": 0.9,
          "stroke-opacity": 0.72,
        });

        const xTicks = U.sampleIndices(nSteps, Math.min(7, nSteps), [0, nSteps - 1]);
        xTicks.forEach((si) => {
          el(
            frame,
            "text",
            {
              x: U.r2(mapX(si)),
              y: U.r2(pY + pH + 13),
              "text-anchor": "middle",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.9,
            },
            "k=" + steps[si]
          );
        });

        const gTop = pY + pH + 24;
        el(frame, "line", {
          x1: U.r2(12),
          y1: U.r2(gTop),
          x2: U.r2(w - 12),
          y2: U.r2(gTop),
          stroke: T.rule,
          "stroke-width": 0.75,
        });

        const nu = d.nuF != null ? d.nuF : 0;
        const nuCol = nu >= 0.7 ? T.terracotta : nu >= 0.4 ? T.ochre : T.viridian;
        const nuBand =
          nu >= 0.7 ? "STRONG NON-NORMALITY" : nu >= 0.4 ? "MODERATE NON-NORMAL" : "NEAR-NORMAL";

        el(
          frame,
          "text",
          {
            x: U.r2(14),
            y: U.r2(gTop + 14),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.6,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "HENRICI NON-NORMALITY GAUGE  ν_F ∈ [0, 1]"
        );

        el(
          frame,
          "text",
          {
            x: U.r2(w - 14),
            y: U.r2(gTop + 14),
            "text-anchor": "end",
            fill: nuCol,
            "font-family": T.fontMono,
            "font-size": 8.2,
            "font-weight": 700,
          },
          "ν_F = " + (d.nuF != null ? U.fmt(d.nuF, 3) : "—") + " · " + nuBand
        );

        const barX = 14;
        const barY = gTop + 23;
        const barW = Math.max(80, w - 28);
        const barH = 7;

        el(frame, "rect", {
          x: U.r2(barX),
          y: U.r2(barY),
          width: U.r2(barW * 0.4),
          height: barH,
          fill: T.viridianSoft,
          "fill-opacity": isPaper ? 0.95 : 0.75,
        });
        el(frame, "rect", {
          x: U.r2(barX + barW * 0.4),
          y: U.r2(barY),
          width: U.r2(barW * 0.3),
          height: barH,
          fill: T.ochreSoft,
          "fill-opacity": isPaper ? 0.95 : 0.75,
        });
        el(frame, "rect", {
          x: U.r2(barX + barW * 0.7),
          y: U.r2(barY),
          width: U.r2(barW * 0.3),
          height: barH,
          fill: T.terracottaSoft,
          "fill-opacity": isPaper ? 0.95 : 0.75,
        });
        el(frame, "rect", {
          x: U.r2(barX),
          y: U.r2(barY),
          width: U.r2(barW),
          height: barH,
          fill: "none",
          stroke: T.rule,
          "stroke-width": 0.75,
        });

        [0, 0.25, 0.5, 0.75, 1.0].forEach((tv) => {
          const tx = barX + tv * barW;
          el(frame, "line", {
            x1: U.r2(tx),
            y1: U.r2(barY + barH),
            x2: U.r2(tx),
            y2: U.r2(barY + barH + 3.5),
            stroke: T.inkFaint,
            "stroke-width": 0.7,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(tx),
              y: U.r2(barY + barH + 12),
              "text-anchor": tv === 0 ? "start" : tv === 1 ? "end" : "middle",
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.2,
            },
            tv === 0 ? "0.00 Normal" : tv === 1 ? "1.00 Max" : U.fmt(tv, 2)
          );
        });

        if (d.nuF != null) {
          const mx = barX + U.clamp(d.nuF, 0, 1) * barW;
          el(frame, "rect", {
            x: U.r2(barX),
            y: U.r2(barY + 1.5),
            width: U.r2(Math.max(0, mx - barX)),
            height: barH - 3,
            fill: nuCol,
            "fill-opacity": 0.72,
          });
          el(frame, "line", {
            x1: U.r2(mx),
            y1: U.r2(barY - 3),
            x2: U.r2(mx),
            y2: U.r2(barY + barH + 3),
            stroke: T.inkStrong,
            "stroke-width": 1.6,
          });
          el(frame, "polygon", {
            points:
              U.r2(mx) +
              "," +
              U.r2(barY - 6) +
              " " +
              U.r2(mx + 3.5) +
              "," +
              U.r2(barY - 1.5) +
              " " +
              U.r2(mx - 3.5) +
              "," +
              U.r2(barY - 1.5),
            fill: nuCol,
          });
        }
      }
    );

    const opPts = [];
    const envPts = [];
    for (let i = 0; i < nSteps; i++) {
      opPts.push([mapX(i), mapY(U.safeNum(opNorms[i], 0))]);
      if (i < asymEnv.length && Number.isFinite(Number(asymEnv[i]))) {
        envPts.push([mapX(i), mapY(Number(asymEnv[i]))]);
      }
    }

    panel.appendInk("seis-curves", (ink) => {
      if (envPts.length === opPts.length && opPts.length >= 2) {
        const shadeCol = d.hasOvershoot ? T.terracotta : T.indigo;
        const polyPts = opPts
          .map((p) => U.r2(p[0]) + "," + U.r2(p[1]))
          .concat(envPts.slice().reverse().map((p) => U.r2(p[0]) + "," + U.r2(p[1])))
          .join(" ");
        el(ink, "polygon", {
          points: polyPts,
          fill: shadeCol,
          "fill-opacity": d.hasOvershoot ? (isPaper ? 0.17 : 0.23) : 0.08,
        });
      }

      if (envPts.length >= 2) {
        el(ink, "path", {
          d: U.polylinePath(envPts),
          fill: "none",
          stroke: T.inkStrong,
          "stroke-opacity": 0.78,
          "stroke-width": 1.55,
          "stroke-dasharray": "4.5 3",
          "stroke-linejoin": "round",
        });
      }

      if (opPts.length >= 2) {
        el(ink, "path", {
          d: U.polylinePath(opPts),
          fill: "none",
          stroke: opCol,
          "stroke-width": 2.25,
          "stroke-linejoin": "round",
        });
      }

      for (let i = 0; i < opPts.length; i++) {
        el(ink, "circle", {
          cx: U.r2(opPts[i][0]),
          cy: U.r2(opPts[i][1]),
          r: i === d.peakOpStep ? 3.8 : 2.3,
          fill: opCol,
          stroke: T.strata,
          "stroke-width": 0.85,
        });
      }
    });

    const pIdx = U.clamp(Math.round(d.peakOpStep), 0, opPts.length - 1);
    const pkX = opPts[pIdx][0];
    const pkY = opPts[pIdx][1];
    const ampText = d.peakAmp != null ? " · AMP " + U.fmt(d.peakAmp, 2) + "×" : "";
    const pkLabel =
      "PEAK ||K^" +
      steps[pIdx] +
      "||₂ = " +
      U.fmt(d.peakOpNorm != null ? d.peakOpNorm : opNorms[pIdx], 2) +
      ampText;
    const boxW = Math.min(pW - 16, Math.ceil(U.approxTextWidth(pkLabel, 7.8, true) + 12));
    const boxH = 19;

    const cands = [
      { x: pkX + 16, y: pkY - boxH - 8 },
      { x: pkX - boxW - 16, y: pkY - boxH - 8 },
      { x: pkX + 16, y: pkY + 18 },
      { x: pkX - boxW / 2, y: pkY + 24 },
      { x: pkX - boxW - 16, y: pkY + 16 },
      { x: pX + pW - boxW - 10, y: pY + 8 },
      { x: pX + 12, y: pY + pH - boxH - 10 },
    ];

    let bestBox = {
      x: U.clamp(pkX + 16, pX + 6, Math.max(pX + 6, pX + pW - boxW - 6)),
      y: U.clamp(pkY - boxH - 8, pY + 5, Math.max(pY + 5, pY + pH - boxH - 5)),
      w: boxW,
      h: boxH,
    };
    let bestScore = Infinity;
    for (let c = 0; c < cands.length; c++) {
      const bx = U.clamp(cands[c].x, pX + 6, Math.max(pX + 6, pX + pW - boxW - 6));
      const by = U.clamp(cands[c].y, pY + 5, Math.max(pY + 5, pY + pH - boxH - 5));
      const box = { x: bx, y: by, w: boxW, h: boxH };
      let sc = 0;
      if (boxesOverlap(box, { x: pkX - 10, y: pkY - 10, w: 20, h: 20 }, 0)) sc += 700;
      for (let i = 0; i < opPts.length - 1; i++) {
        for (let s = 0; s <= 4; s++) {
          const t = s / 4;
          const sx = opPts[i][0] + (opPts[i + 1][0] - opPts[i][0]) * t;
          const sy = opPts[i][1] + (opPts[i + 1][1] - opPts[i][1]) * t;
          if (sx >= box.x - 4 && sx <= box.x + box.w + 4 && sy >= box.y - 4 && sy <= box.y + box.h + 4) {
            sc += 240;
          }
        }
      }
      for (let i = 0; i < envPts.length - 1; i++) {
        for (let s = 0; s <= 3; s++) {
          const t = s / 3;
          const sx = envPts[i][0] + (envPts[i + 1][0] - envPts[i][0]) * t;
          const sy = envPts[i][1] + (envPts[i + 1][1] - envPts[i][1]) * t;
          if (sx >= box.x - 3 && sx <= box.x + box.w + 3 && sy >= box.y - 3 && sy <= box.y + box.h + 3) {
            sc += 110;
          }
        }
      }
      sc += 0.14 * Math.hypot(bx + boxW / 2 - pkX, by + boxH / 2 - pkY);
      if (sc < bestScore) {
        bestScore = sc;
        bestBox = box;
      }
    }

    panel.syncEntity("peak-op", { x: 0, y: 0, contentKey: pkLabel + ":" + T.name }, (g) => {
      const ax = U.clamp(pkX, bestBox.x + 6, bestBox.x + bestBox.w - 6);
      const ay = U.clamp(pkY, bestBox.y + 2, bestBox.y + bestBox.h - 2);
      Glyphs.curvedLeader(g, pkX, pkY, ax, ay, opCol);
      el(g, "circle", {
        cx: U.r2(pkX),
        cy: U.r2(pkY),
        r: 7.4,
        fill: "none",
        stroke: opCol,
        "stroke-width": 1.15,
      });
      el(g, "rect", {
        x: U.r2(bestBox.x),
        y: U.r2(bestBox.y),
        width: U.r2(bestBox.w),
        height: U.r2(bestBox.h),
        rx: 1.5,
        fill: T.paper,
        "fill-opacity": 0.95,
        stroke: opCol,
        "stroke-width": 0.9,
      });
      el(
        g,
        "text",
        {
          x: U.r2(bestBox.x + bestBox.w / 2),
          y: U.r2(bestBox.y + bestBox.h / 2),
          dy: "0.35em",
          "text-anchor": "middle",
          fill: T.inkStrong,
          "font-family": T.fontMono,
          "font-size": 7.8,
          "font-weight": 700,
        },
        U.trunc(pkLabel, Math.max(18, Math.floor((bestBox.w - 8) / 4.8)))
      );
    });
    panel.pruneEntities(["peak-op"]);
  }

  function renderUnitDiskPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(200, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(180, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const eigs = d.termEigs;
    const isPaper = T.name === "paper";

    panel.clearInk();
    panel.pruneEntities([]);

    if (!eigs.length) {
      panel.mountFrame("disk-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "No terminal eigenvalues available");
      });
      return;
    }

    const legH = 22;
    const padTop = 16;
    const padSide = 22;
    const availW = w - padSide * 2;
    const availH = h - padTop - legH - 10;
    const diskR = Math.max(46, Math.min(availW, availH) * 0.44);
    const cx = w * 0.5;
    const cy = padTop + availH * 0.5;

    let maxMag = 1.15;
    for (let i = 0; i < eigs.length; i++) {
      const e = eigs[i];
      if (!e) continue;
      const m = Math.max(U.safeNum(e.mag, 0), Math.hypot(U.safeNum(e.real, 0), U.safeNum(e.imag, 0)));
      if (m * 1.14 > maxMag) maxMag = m * 1.14;
    }

    const unitPxR = (1.0 / maxMag) * diskR;
    const mapRe = (re) => cx + (re / maxMag) * diskR;
    const mapIm = (im) => cy - (im / maxMag) * diskR;

    panel.mountFrame("disk:" + U.r2(w) + "x" + U.r2(h) + ":" + U.r2(maxMag) + ":" + T.name, (frame) => {
      el(frame, "circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(unitPxR),
        fill: T.viridianSoft,
        "fill-opacity": isPaper ? 0.55 : 0.42,
      });

      el(frame, "circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(unitPxR * 0.85),
        fill: "none",
        stroke: T.ochre,
        "stroke-dasharray": "3 2.5",
        "stroke-width": 0.8,
        "stroke-opacity": 0.6,
      });

      el(frame, "circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(unitPxR * 0.5),
        fill: "none",
        stroke: T.rule,
        "stroke-dasharray": "2 2.5",
        "stroke-width": 0.7,
      });

      el(frame, "line", {
        x1: U.r2(cx - diskR - 8),
        y1: U.r2(cy),
        x2: U.r2(cx + diskR + 8),
        y2: U.r2(cy),
        stroke: T.rule,
        "stroke-width": 0.8,
      });
      el(frame, "line", {
        x1: U.r2(cx),
        y1: U.r2(cy - diskR - 8),
        x2: U.r2(cx),
        y2: U.r2(cy + diskR + 8),
        stroke: T.rule,
        "stroke-width": 0.8,
      });

      el(frame, "circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(unitPxR),
        fill: "none",
        stroke: T.inkMuted,
        "stroke-width": 1.05,
      });

      for (let deg = 0; deg < 360; deg += 15) {
        const rad = (deg * Math.PI) / 180;
        const isCard = deg % 90 === 0;
        const isMid = deg % 45 === 0 && !isCard;
        const rIn = unitPxR - (isCard ? 5.0 : isMid ? 3.4 : 2.2);
        const rOut = unitPxR + (isCard ? 3.0 : isMid ? 1.8 : 1.0);
        el(frame, "line", {
          x1: U.r2(cx + Math.cos(rad) * rIn),
          y1: U.r2(cy - Math.sin(rad) * rIn),
          x2: U.r2(cx + Math.cos(rad) * rOut),
          y2: U.r2(cy - Math.sin(rad) * rOut),
          stroke: isCard ? T.inkStrong : T.inkFaint,
          "stroke-width": isCard ? 1.0 : 0.65,
          "stroke-opacity": isCard ? 0.85 : 0.65,
        });
      }

      el(
        frame,
        "text",
        {
          x: U.r2(cx + diskR + 10),
          y: U.r2(cy + 3),
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.6,
        },
        "+Re"
      );
      el(
        frame,
        "text",
        {
          x: U.r2(cx - diskR - 10),
          y: U.r2(cy + 3),
          "text-anchor": "end",
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.6,
        },
        "−Re"
      );
      el(
        frame,
        "text",
        {
          x: U.r2(cx),
          y: U.r2(cy - diskR - 11),
          "text-anchor": "middle",
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.6,
        },
        "+Im"
      );
      el(
        frame,
        "text",
        {
          x: U.r2(cx),
          y: U.r2(cy + diskR + 16),
          "text-anchor": "middle",
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.6,
        },
        "−Im"
      );

      const ly = h - 9;
      const items = [
        { shape: "star", col: T.terracotta, label: "λ₂ Subdom." },
        { shape: "dot", col: T.aubergine, label: "Oscillatory" },
        { shape: "dot", col: T.indigo, label: "Monotonic" },
        { shape: "cross", col: T.stone, label: "Bias λ₁" },
      ];
      let totalLegW = 0;
      items.forEach((it) => {
        totalLegW += 16 + U.approxTextWidth(it.label, 7.6, true) + 12;
      });
      let lx = Math.max(10, (w - totalLegW + 12) / 2);
      for (let i = 0; i < items.length; i++) {
        const it = items[i];
        const iw = 16 + U.approxTextWidth(it.label, 7.6, true);
        if (lx + iw > w - 6) break;
        if (it.shape === "star") {
          el(frame, "path", {
            d: Glyphs.fourPointStarPath(lx + 4, ly, 4.6, 1.7),
            fill: it.col,
          });
        } else if (it.shape === "cross") {
          el(frame, "line", {
            x1: U.r2(lx + 1),
            y1: U.r2(ly - 3),
            x2: U.r2(lx + 7),
            y2: U.r2(ly + 3),
            stroke: it.col,
            "stroke-width": 1.2,
          });
          el(frame, "line", {
            x1: U.r2(lx + 1),
            y1: U.r2(ly + 3),
            x2: U.r2(lx + 7),
            y2: U.r2(ly - 3),
            stroke: it.col,
            "stroke-width": 1.2,
          });
        } else {
          el(frame, "circle", { cx: U.r2(lx + 4), cy: U.r2(ly), r: 3.1, fill: it.col });
        }
        el(
          frame,
          "text",
          {
            x: U.r2(lx + 12),
            y: U.r2(ly),
            dy: "0.35em",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.6,
          },
          it.label
        );
        lx += iw + 12;
      }
    });

    panel.appendInk("disk-modes", (ink) => {
      const visitedPairs = new Set();
      for (let i = 0; i < eigs.length; i++) {
        const a = eigs[i];
        if (!a || !a.is_oscillatory || U.safeNum(a.imag, 0) <= 1e-4) continue;
        for (let j = 0; j < eigs.length; j++) {
          if (i === j || visitedPairs.has(j)) continue;
          const b = eigs[j];
          if (
            b &&
            Math.abs(U.safeNum(a.real, 0) - U.safeNum(b.real, 0)) < 1e-3 &&
            Math.abs(U.safeNum(a.imag, 0) + U.safeNum(b.imag, 0)) < 1e-3
          ) {
            visitedPairs.add(i);
            visitedPairs.add(j);
            const xA = mapRe(U.safeNum(a.real, 0));
            const yA = mapIm(U.safeNum(a.imag, 0));
            const yB = mapIm(U.safeNum(b.imag, 0));
            el(ink, "line", {
              x1: U.r2(xA),
              y1: U.r2(yA),
              x2: U.r2(xA),
              y2: U.r2(yB),
              stroke: T.aubergine,
              "stroke-width": 0.9,
              "stroke-dasharray": "2 2",
              "stroke-opacity": 0.55,
            });
            break;
          }
        }
      }

      const labelItems = [];
      const obstacles = [
        { x: cx - 14, y: cy - diskR - 20, w: 28, h: 16 },
        { x: cx - 14, y: cy + diskR + 6, w: 28, h: 16 },
      ];

      let subEig = null;
      const oscAnnot = [];
      for (let i = 0; i < eigs.length; i++) {
        const ev = eigs[i];
        if (!ev) continue;
        const ex = mapRe(U.safeNum(ev.real, 0));
        const ey = mapIm(U.safeNum(ev.imag, 0));
        obstacles.push({ x: ex - 7, y: ey - 7, w: 14, h: 14 });
        if (ev.is_subdominant) {
          subEig = ev;
          continue;
        }
        if (ev.is_bias) {
          const arm = 3.4;
          el(ink, "line", {
            x1: U.r2(ex - arm),
            y1: U.r2(ey - arm),
            x2: U.r2(ex + arm),
            y2: U.r2(ey + arm),
            stroke: T.stone,
            "stroke-width": 1.35,
          });
          el(ink, "line", {
            x1: U.r2(ex - arm),
            y1: U.r2(ey + arm),
            x2: U.r2(ex + arm),
            y2: U.r2(ey - arm),
            stroke: T.stone,
            "stroke-width": 1.35,
          });
        } else {
          const col = ev.is_oscillatory ? T.aubergine : T.indigo;
          el(ink, "circle", {
            cx: U.r2(ex),
            cy: U.r2(ey),
            r: ev.is_oscillatory ? 3.8 : 3.4,
            fill: col,
            stroke: T.paper,
            "stroke-width": 0.85,
          });
          if (ev.is_oscillatory && U.safeNum(ev.imag, 0) > 1e-4) {
            oscAnnot.push(ev);
          }
        }
      }

      if (subEig) {
        const sx = mapRe(U.safeNum(subEig.real, 0));
        const sy = mapIm(U.safeNum(subEig.imag, 0));
        const sCol = U.safeNum(subEig.mag, 0) >= 1.0 ? T.terracotta : T.indigo;
        el(ink, "circle", {
          cx: U.r2(sx),
          cy: U.r2(sy),
          r: 8.2,
          fill: "none",
          stroke: T.terracotta,
          "stroke-width": 1.1,
          "stroke-opacity": 0.72,
        });
        el(ink, "path", {
          d: Glyphs.fourPointStarPath(sx, sy, 6.4, 2.2),
          fill: T.terracotta,
          stroke: T.paper,
          "stroke-width": 0.7,
        });
        const l2Txt = "λ₂=" + U.fmt(subEig.mag, 3);
        labelItems.push({
          ax: sx,
          ay: sy,
          w: Math.ceil(U.approxTextWidth(l2Txt, 7.8, true) + 10),
          h: 16,
          text: l2Txt,
          color: sCol,
          priority: 100,
          preferredAngles: [-45, 45, -135, 135],
        });
      }

      oscAnnot
        .sort((a, b) => U.safeNum(b.mag, 0) - U.safeNum(a.mag, 0))
        .slice(0, 2)
        .forEach((ev, idx) => {
          const ex = mapRe(U.safeNum(ev.real, 0));
          const ey = mapIm(U.safeNum(ev.imag, 0));
          const pTxt =
            ev.period != null && Number.isFinite(Number(ev.period))
              ? "P=" + U.fmt(ev.period, 1) + "r"
              : "|λ|=" + U.fmt(ev.mag, 2);
          const lbl = "λ" + (ev.mode_rank != null ? ev.mode_rank : idx + 3) + " · " + pTxt;
          labelItems.push({
            ax: ex,
            ay: ey,
            w: Math.ceil(U.approxTextWidth(lbl, 7.5, true) + 9),
            h: 15,
            text: lbl,
            color: T.aubergine,
            priority: 60 - idx * 10,
            preferredAngles: [-60, -120, -30, -150, 30, 150],
          });
        });

      const placed = Glyphs.solveBoxLabels(
        labelItems,
        { x: 6, y: 6, w: w - 12, h: h - legH - 10 },
        obstacles
      );
      for (let i = 0; i < placed.length; i++) {
        const p = placed[i];
        const b = p.box;
        const tx = U.clamp(p.ax, b.x + 4, b.x + b.w - 4);
        const ty = U.clamp(p.ay, b.y + 2, b.y + b.h - 2);
        Glyphs.curvedLeader(ink, p.ax, p.ay, tx, ty, p.color);
        el(ink, "rect", {
          x: U.r2(b.x),
          y: U.r2(b.y),
          width: U.r2(b.w),
          height: U.r2(b.h),
          rx: 1.5,
          fill: T.paper,
          "fill-opacity": 0.94,
          stroke: p.color,
          "stroke-width": 0.75,
          "stroke-opacity": 0.75,
        });
        el(
          ink,
          "text",
          {
            x: U.r2(b.x + b.w / 2),
            y: U.r2(b.y + b.h / 2),
            dy: "0.35em",
            "text-anchor": "middle",
            fill: T.inkStrong,
            "font-family": T.fontMono,
            "font-size": 7.6,
            "font-weight": 700,
          },
          p.text
        );
      }
    });
  }

  function renderModeTablePanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(360, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(120, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);

    panel.clearInk();
    panel.pruneEntities([]);

    const dedupModes = [];
    const seenConj = new Set();
    for (let i = 0; i < d.termEigs.length; i++) {
      const e = d.termEigs[i];
      if (!e || e.is_bias) continue;
      if (e.is_oscillatory && U.safeNum(e.imag, 0) < -1e-4) continue;
      const key = U.r2(U.safeNum(e.real, 0)) + ":" + U.r2(Math.abs(U.safeNum(e.imag, 0)));
      if (e.is_oscillatory && seenConj.has(key)) continue;
      if (e.is_oscillatory) seenConj.add(key);
      dedupModes.push(e);
    }

    panel.mountFrame("modetbl:" + U.r2(w) + "x" + U.r2(h) + ":" + dedupModes.length + ":" + T.name, (frame) => {
      if (!dedupModes.length) {
        drawPanelEmpty(frame, w, h, "No terminal eigenmodes available for tabular ledger");
        return;
      }

      const splitX = Math.round(w * 0.67);
      el(frame, "line", {
        x1: U.r2(splitX),
        y1: 10,
        x2: U.r2(splitX),
        y2: U.r2(h - 10),
        stroke: T.rule,
        "stroke-width": 0.75,
      });

      const tx = 14;
      const tw = splitX - 28;
      const cols = [
        { label: "MODE", x: tx, anchor: "start" },
        { label: "RE ± IM", x: tx + tw * 0.17, anchor: "start" },
        { label: "|λ|", x: tx + tw * 0.46, anchor: "end" },
        { label: "ANGLE°", x: tx + tw * 0.62, anchor: "end" },
        { label: "PERIOD", x: tx + tw * 0.77, anchor: "end" },
        { label: "TYPE", x: tx + tw, anchor: "end" },
      ];

      const hdrY = 18;
      for (let c = 0; c < cols.length; c++) {
        el(
          frame,
          "text",
          {
            x: U.r2(cols[c].x),
            y: hdrY,
            "text-anchor": cols[c].anchor,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.6,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          cols[c].label
        );
      }
      el(frame, "line", {
        x1: U.r2(tx),
        y1: 24,
        x2: U.r2(tx + tw),
        y2: 24,
        stroke: T.ruleHeavy,
        "stroke-opacity": 0.45,
        "stroke-width": 0.9,
      });

      const maxRows = Math.min(dedupModes.length, Math.max(3, Math.floor((h - 36) / 24)));
      const rowH = Math.min(28, (h - 34) / Math.max(1, maxRows));

      for (let r = 0; r < maxRows; r++) {
        const e = dedupModes[r];
        const ry = 26 + r * rowH;
        const midY = ry + rowH * 0.54;
        if (r > 0) {
          el(frame, "line", {
            x1: U.r2(tx),
            y1: U.r2(ry),
            x2: U.r2(tx + tw),
            y2: U.r2(ry),
            stroke: T.ruleSoft,
            "stroke-width": 0.65,
          });
        }
        const mag = U.safeNum(e.mag, 0);
        const magCol = mag >= 1.0 ? T.terracotta : mag >= 0.85 ? T.ochre : T.viridian;
        const rankStr = e.is_subdominant
          ? "✦ λ₂"
          : e.is_oscillatory
            ? "λ" + (e.mode_rank != null ? e.mode_rank : r + 2) + "±"
            : "λ" + (e.mode_rank != null ? e.mode_rank : r + 2);
        const reStr = (U.safeNum(e.real, 0) >= 0 ? "+" : "") + U.fmt(e.real, 3);
        const imAbs = Math.abs(U.safeNum(e.imag, 0));
        const cpxStr = imAbs > 1e-4 ? reStr + " ± " + U.fmt(imAbs, 3) + "i" : reStr + " + 0.000i";
        const angStr = e.angle_deg != null ? U.fmt(Math.abs(Number(e.angle_deg)), 1) + "°" : "0.0°";
        const perStr =
          e.period != null && Number.isFinite(Number(e.period)) ? U.fmt(e.period, 1) + "r" : "—";
        const typeStr = e.is_subdominant
          ? "SUBDOMINANT"
          : e.is_oscillatory
            ? "OSCILLATORY"
            : "MONOTONIC";
        const typeCol = e.is_subdominant
          ? T.terracotta
          : e.is_oscillatory
            ? T.aubergine
            : T.indigo;

        el(
          frame,
          "text",
          {
            x: U.r2(cols[0].x),
            y: U.r2(midY),
            dy: "0.35em",
            fill: e.is_subdominant ? T.terracotta : T.inkStrong,
            "font-family": T.fontMono,
            "font-size": 8.6,
            "font-weight": 700,
          },
          rankStr
        );
        el(
          frame,
          "text",
          {
            x: U.r2(cols[1].x),
            y: U.r2(midY),
            dy: "0.35em",
            fill: T.ink,
            "font-family": T.fontMono,
            "font-size": 8.3,
          },
          cpxStr
        );
        el(
          frame,
          "text",
          {
            x: U.r2(cols[2].x),
            y: U.r2(midY),
            dy: "0.35em",
            "text-anchor": "end",
            fill: magCol,
            "font-family": T.fontMono,
            "font-size": 8.6,
            "font-weight": 700,
          },
          U.fmt(mag, 4)
        );
        el(
          frame,
          "text",
          {
            x: U.r2(cols[3].x),
            y: U.r2(midY),
            dy: "0.35em",
            "text-anchor": "end",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.2,
          },
          angStr
        );
        el(
          frame,
          "text",
          {
            x: U.r2(cols[4].x),
            y: U.r2(midY),
            dy: "0.35em",
            "text-anchor": "end",
            fill: e.is_oscillatory ? T.aubergine : T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 8.2,
            "font-weight": e.is_oscillatory ? 600 : 400,
          },
          perStr
        );
        el(
          frame,
          "text",
          {
            x: U.r2(cols[5].x),
            y: U.r2(midY),
            dy: "0.35em",
            "text-anchor": "end",
            fill: typeCol,
            "font-family": T.fontMono,
            "font-size": 7.6,
            "font-weight": 700,
          },
          typeStr
        );
      }

      const sx = splitX + 16;
      const sw = w - sx - 14;
      el(
        frame,
        "text",
        {
          x: U.r2(sx),
          y: hdrY,
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.6,
          "font-weight": 700,
          "letter-spacing": "0.08em",
        },
        "BIFURCATION & NON-NORMAL SUMMARY"
      );
      el(frame, "line", {
        x1: U.r2(sx),
        y1: 24,
        x2: U.r2(sx + sw),
        y2: 24,
        stroke: T.ruleHeavy,
        "stroke-opacity": 0.45,
        "stroke-width": 0.9,
      });

      const summaryRows = [
        {
          k: "Bifurcation Alerts",
          v: d.bifWarnings.length
            ? d.bifWarnings.length +
              " pinned (R" +
              d.bifWarnings[d.bifWarnings.length - 1].round +
              " |λ" +
              d.bifWarnings[d.bifWarnings.length - 1].mode_rank +
              "|=" +
              U.fmt(d.bifWarnings[d.bifWarnings.length - 1].magnitude, 3) +
              ")"
            : "None detected",
          col: d.bifWarnings.length ? T.terracotta : T.viridian,
        },
        {
          k: "Spectral Gap (|λ₂|−|λ₃|)",
          v: d.specGap != null ? U.fmt(d.specGap, 4) : "—",
          col: d.specGap != null && d.specGap < 0.08 ? T.ochre : T.indigo,
        },
        {
          k: "Transient Overshoot",
          v: d.hasOvershoot
            ? "YES · Peak " + U.fmt(d.peakOpNorm, 2) + " (" + U.fmt(d.peakAmp, 2) + "×)"
            : "None (monotone envelope)",
          col: d.hasOvershoot ? T.terracotta : T.viridian,
        },
        {
          k: "Certification Guard",
          v: "T_cert " + d.tCertStr + " · WF Conf " + d.wfConfPct,
          col: d.wfConf != null && d.wfConf < 0.5 ? T.ochre : T.inkStrong,
        },
      ];

      const sRowH = Math.min(34, (h - 34) / summaryRows.length);
      for (let i = 0; i < summaryRows.length; i++) {
        const sr = summaryRows[i];
        const sy = 28 + i * sRowH;
        if (i > 0) {
          el(frame, "line", {
            x1: U.r2(sx),
            y1: U.r2(sy),
            x2: U.r2(sx + sw),
            y2: U.r2(sy),
            stroke: T.ruleSoft,
            "stroke-width": 0.6,
          });
        }
        el(
          frame,
          "text",
          {
            x: U.r2(sx),
            y: U.r2(sy + sRowH * 0.36),
            fill: T.inkMuted,
            "font-family": T.fontSans,
            "font-size": 8.0,
          },
          sr.k
        );
        el(
          frame,
          "text",
          {
            x: U.r2(sx),
            y: U.r2(sy + sRowH * 0.78),
            fill: sr.col,
            "font-family": T.fontMono,
            "font-size": 8.4,
            "font-weight": 700,
          },
          U.trunc(sr.v, Math.max(20, Math.floor(sw / 5.2)))
        );
      }
    });
  }

  function mountZone(svg, id, x, y, w, h, letter, heading, rightNote) {
    const bodyStart = Glyphs.drawSectionHeader(svg, x, y, w, letter, heading, rightNote) + 4;
    const bodyH = Math.max(60, y + h - bodyStart);
    el(svg, "rect", {
      x: U.r2(x),
      y: U.r2(bodyStart),
      width: U.r2(w),
      height: U.r2(bodyH),
      fill: T.strata,
      stroke: T.rule,
      "stroke-width": 0.75,
    });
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
    const width = Math.max(640, U.safeNum(cfg.width, 1200));
    const isDossier =
      String(cfg.density || "").toLowerCase() === "dossier" || U.safeNum(cfg.height, 0) >= 940;
    const height = Math.max(540, U.safeNum(cfg.height, isDossier ? 1100 : 760));
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "spectrum" });

    const d = extractContext(bundle, st);
    const l2Col =
      d.termL2 == null
        ? T.indigo
        : d.termL2 >= 1.0
          ? T.terracotta
          : d.termL2 >= 0.85
            ? T.ochre
            : T.viridian;
    const nuCol =
      d.nuF == null
        ? T.indigo
        : d.nuF >= 0.7
          ? T.terracotta
          : d.nuF >= 0.4
            ? T.ochre
            : T.viridian;

    const kpis = [
      {
        label: "|λ₂| MODE",
        value: d.termL2 != null ? U.fmt(d.termL2, 3) : "—",
        accent: l2Col,
        valueColor: l2Col,
      },
      {
        label: "SPECTRAL GAP",
        value: d.specGap != null ? U.fmt(d.specGap, 3) : "—",
        accent: d.specGap != null && d.specGap < 0.08 ? T.ochre : T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "NON-NORMAL ν_F",
        value: d.nuF != null ? U.fmt(d.nuF, 3) : "—",
        accent: nuCol,
        valueColor: nuCol,
      },
      {
        label: "PEAK ||K^k||",
        value: d.peakOpNorm != null ? U.fmt(d.peakOpNorm, 2) : "—",
        accent: d.hasOvershoot ? T.terracotta : T.indigo,
        valueColor: d.hasOvershoot ? T.terracotta : T.inkStrong,
      },
      {
        label: "OSC MODES",
        value: String(d.oscModes.length),
        accent: d.oscModes.length > 0 ? T.aubergine : T.stone,
        valueColor: d.oscModes.length > 0 ? T.aubergine : T.inkMuted,
      },
    ];

    const disputeAxis = d.meta.center_of_disagreement
      ? String(d.meta.center_of_disagreement).trim()
      : "";
    const subtitle = disputeAxis
      ? "Dispute Axis: " + disputeAxis
      : (d.meta.title ? U.trunc(d.meta.title, 44) + " — " : "") +
        "Prefix EDMD |λ₂..λ₅(t)| waterfall, Henrici non-normality & terminal unit disk";
    const domainTag = String(d.meta.domain || "DELIBERATION").toUpperCase();

    const mastBot = Glyphs.drawMasthead(svg, width, {
      margin: 40,
      plateId: "PLATE VIII",
      domainTag,
      title: "Multi-Mode Spectral Waterfall & Transient Growth",
      subtitle,
      metaRight: "T=" + Math.max(d.rounds.length, d.evalRounds.length) + " · H=" + (d.sp.horizon || 12) + " · EDMD",
      kpis,
      kpiCellWidth: 96,
    });

    const m = 40;
    const totalW = width - m * 2;
    const topY = mastBot + 12;
    const botY = height - 42;
    const bodyH = Math.max(240, botY - topY);

    const wfRight =
      "|λ₂|=" +
      (d.termL2 != null ? U.fmt(d.termL2, 3) : "—") +
      " · T_cert=" +
      d.tCertStr +
      " · WF " +
      d.wfConfPct;
    const seisRight =
      (d.hasOvershoot ? "TRANSIENT OVERSHOOT" : "MONOTONE ENVELOPE") +
      " · ν_F=" +
      (d.nuF != null ? U.fmt(d.nuF, 3) : "—");
    const diskRight =
      d.oscModes.length + " osc pairs · " + d.monoModes.length + " real · 15° ticks";

    if (isDossier) {
      const rowGap = 14;
      const colGap = 20;
      const usableH = bodyH - rowGap * 2;
      const row1H = Math.round(usableH * 0.35);
      const row2H = Math.round(usableH * 0.39);
      const row3H = usableH - row1H - row2H;

      const row1Y = topY;
      const row2Y = row1Y + row1H + rowGap;
      const row3Y = row2Y + row2H + rowGap;

      const leftW = Math.round((totalW - colGap) * 0.58);
      const rightW = totalW - colGap - leftW;
      const rightX = m + leftW + colGap;

      const pA = mountZone(
        svg,
        "spectrum-waterfall",
        m,
        row1Y,
        totalW,
        row1H,
        "A",
        "Multi-Mode Eigenvalue Waterfall |λ₂(t)..λ₅(t)|",
        wfRight
      );
      renderWaterfallPanel(pA, bundle, st, { width: pA.rect.width, height: pA.rect.height });

      const pB = mountZone(
        svg,
        "spectrum-seismograph",
        m,
        row2Y,
        leftW,
        row2H,
        "B",
        "Non-Normal Transient-Growth Seismograph & Henrici Gauge",
        seisRight
      );
      renderSeismographPanel(pB, bundle, st, { width: pB.rect.width, height: pB.rect.height });

      const pC = mountZone(
        svg,
        "spectrum-unit-disk",
        rightX,
        row2Y,
        rightW,
        row2H,
        "C",
        "Terminal Complex Unit Disk",
        diskRight
      );
      renderUnitDiskPanel(pC, bundle, st, { width: pC.rect.width, height: pC.rect.height });

      const pD = mountZone(
        svg,
        "spectrum-mode-table",
        m,
        row3Y,
        totalW,
        row3H,
        "D",
        "Terminal Eigenmode Ledger & Bifurcation Summary",
        d.termEigs.length + " modes · Gap " + (d.specGap != null ? U.fmt(d.specGap, 3) : "—")
      );
      renderModeTablePanel(pD, bundle, st, { width: pD.rect.width, height: pD.rect.height });
    } else {
      const rowGap = 14;
      const colGap = 18;
      const row1H = Math.round((bodyH - rowGap) * 0.47);
      const row2H = bodyH - rowGap - row1H;
      const row2Y = topY + row1H + rowGap;

      const leftW = Math.round((totalW - colGap) * 0.58);
      const rightW = totalW - colGap - leftW;
      const rightX = m + leftW + colGap;

      const pA = mountZone(
        svg,
        "spectrum-waterfall",
        m,
        topY,
        totalW,
        row1H,
        "A",
        "Multi-Mode Eigenvalue Waterfall |λ₂(t)..λ₅(t)|",
        wfRight
      );
      renderWaterfallPanel(pA, bundle, st, { width: pA.rect.width, height: pA.rect.height });

      const pB = mountZone(
        svg,
        "spectrum-seismograph",
        m,
        row2Y,
        leftW,
        row2H,
        "B",
        "Non-Normal Transient-Growth Seismograph",
        seisRight
      );
      renderSeismographPanel(pB, bundle, st, { width: pB.rect.width, height: pB.rect.height });

      const pC = mountZone(
        svg,
        "spectrum-unit-disk",
        rightX,
        row2Y,
        rightW,
        row2H,
        "C",
        "Terminal Complex Unit Disk",
        diskRight
      );
      renderUnitDiskPanel(pC, bundle, st, { width: pC.rect.width, height: pC.rect.height });
    }

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "PROVENANCE: Khan & Dey (2608.05956) Multi-Mode EDMD & T_cert/WF Guard · Bakker (2506.15589) · Henrici Non-Normal Departure ν_F",
      "PLATE VIII · SPECTRUM"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("spectrum", "waterfall", renderWaterfallPanel, {
      letter: "A",
      title: "Multi-Mode Eigenvalue Waterfall |λ₂(t)..λ₅(t)|",
      rightNote: "KHAN & DEY · 2608.05956",
      width: 960,
      height: 380,
    });
    Panels.register("spectrum", "seismograph", renderSeismographPanel, {
      letter: "B",
      title: "Non-Normal Transient-Growth Seismograph & Henrici Gauge",
      rightNote: "||K^k||₂ VS |λ₂|^k",
      width: 680,
      height: 400,
    });
    Panels.register("spectrum", "unit_disk", renderUnitDiskPanel, {
      letter: "C",
      title: "Terminal Complex Unit Disk",
      rightNote: "15° BREMER TICKS",
      width: 520,
      height: 440,
    });
  }

  return {
    render,
    panels: {
      waterfall: renderWaterfallPanel,
      seismograph: renderSeismographPanel,
      unit_disk: renderUnitDiskPanel,
      mode_table: renderModeTablePanel,
    },
  };
});
