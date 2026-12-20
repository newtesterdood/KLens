(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.placebos = mod;
  root.KLensLensPlacebos = mod;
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

  const BENCHMARK_POOLED = [
    { lag: 1, fwd: 0.0318, rev: 0.0155, cross: 0.0072 },
    { lag: 2, fwd: 0.0341, rev: 0.0132, cross: 0.0076 },
    { lag: 3, fwd: 0.0402, rev: 0.0122, cross: 0.0098 },
    { lag: 4, fwd: 0.0493, rev: 0.0127, cross: 0.0108 },
  ];

  const BENCHMARK_ORIGIN = [
    { origin: "t=1", values: [0.0702, 0.0661, 0.0667, 0.0674] },
    { origin: "t=2", values: [0.0337, 0.0318, 0.0313, 0.0311] },
    { origin: "t=3", values: [0.0226, 0.0214, 0.0223, null] },
    { origin: "t=4", values: [0.0154, 0.0157, null, null] },
  ];

  const PHASE_LANDMARKS = [
    { id: "all_primary", label: "ALL_PRIMARY (M=208)", coh: 0.0309, dir: -0.002, role: "ref" },
    { id: "plato", label: "Plato (M=28)", coh: 0.0258, dir: 0.0001, role: "ref" },
    { id: "talmud", label: "Talmud (M=35)", coh: 0.0856, dir: 0.0, role: "ref" },
    { id: "mallm", label: "MALLM LLM (200)", coh: 0.0246, dir: 0.0163, role: "llm" },
    { id: "q7_25", label: "Q7 α=25% Ctrl", coh: 0.0718, dir: 0.0509, role: "ctrl" },
  ];

  function resolvePlaceboPayload(bundle) {
    const b = bundle || {};
    const bedrock = b.bedrock && typeof b.bedrock === "object" ? b.bedrock : {};
    if (bedrock.placebos && typeof bedrock.placebos === "object") {
      return {
        isLive: true,
        placebos: bedrock.placebos,
        agenda: bedrock.agenda_provenance || null,
      };
    }
    const cal = b.calibration_report && typeof b.calibration_report === "object"
      ? b.calibration_report
      : null;
    if (cal) {
      if (cal.causal_placebos && typeof cal.causal_placebos === "object") {
        return {
          isLive: true,
          placebos: cal.causal_placebos,
          agenda: cal.agenda_provenance || null,
        };
      }
      const bbs = cal.backbones && typeof cal.backbones === "object" ? Object.values(cal.backbones) : [];
      for (let i = 0; i < bbs.length; i++) {
        const rep = bbs[i];
        if (rep && rep.causal_placebos) {
          return {
            isLive: true,
            placebos: rep.causal_placebos,
            agenda: rep.agenda_provenance || null,
          };
        }
      }
    }
    return { isLive: false, placebos: null, agenda: null };
  }

  function extractContext(bundle, state) {
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const rounds = Array.isArray(b.rounds) ? b.rounds : [];
    const speakers = Array.isArray(b.speakers) ? b.speakers : [];
    const lenses = b.lenses || {};
    const leverage = lenses.leverage || {};
    const rigor = lenses.rigor || {};
    const integrity = lenses.integrity || {};
    const profileById = Glyphs.buildSpeakerProfileMap(b);
    const payload = resolvePlaceboPayload(b);

    let totalSlots = 0;
    let silentSlots = 0;
    const spokenCounts = new Map();
    const firstRoundById = new Map();
    for (let r = 0; r < rounds.length; r++) {
      const states = Array.isArray(rounds[r] && rounds[r].speaker_states)
        ? rounds[r].speaker_states
        : [];
      for (let s = 0; s < states.length; s++) {
        const ss = states[s];
        if (!ss) continue;
        const sid = ss.speaker_id != null ? Number(ss.speaker_id) : s;
        totalSlots++;
        if (ss.spoken) {
          spokenCounts.set(sid, (spokenCounts.get(sid) || 0) + 1);
          if (!firstRoundById.has(sid)) firstRoundById.set(sid, r + 1);
        } else {
          silentSlots++;
        }
      }
    }
    const somPlusShare = totalSlots > 0 ? silentSlots / totalSlots : 0.45;

    let pooled = BENCHMARK_POOLED.slice();
    let originRows = BENCHMARK_ORIGIN.slice();
    let cohVal = 0.0309;
    let dirVal = -0.002;
    let alpha95Ub = 0.005;
    let regimeLabel = "local_topic_autocorrelation";
    let isLive = payload.isLive;

    if (isLive && payload.placebos) {
      const pl = payload.placebos;
      const byLag = pl.by_lag && typeof pl.by_lag === "object" ? pl.by_lag : {};
      const lagKeys = Object.keys(byLag)
        .map((k) => Number(k))
        .filter((n) => Number.isFinite(n) && n >= 1)
        .sort((a, c) => a - c)
        .slice(0, 4);
      if (lagKeys.length >= 2) {
        pooled = lagKeys.map((k) => {
          const entry = byLag[String(k)] || {};
          return {
            lag: k,
            fwd: entry.fwd_mean != null ? Number(entry.fwd_mean) : 0,
            rev: entry.rev_mean != null ? Number(entry.rev_mean) : 0,
            cross: entry.cross_placebo_mean != null ? Number(entry.cross_placebo_mean) : 0,
          };
        });
      }
      const ostr = pl.origin_round_stratified && typeof pl.origin_round_stratified === "object"
        ? pl.origin_round_stratified
        : null;
      if (ostr && Object.keys(ostr).length > 0) {
        const parsed = [];
        ["t=1", "t=2", "t=3", "t=4"].forEach((tk) => {
          if (!ostr[tk]) return;
          const row = ostr[tk];
          parsed.push({
            origin: tk,
            values: [1, 2, 3, 4].map((lg) =>
              row["lag" + lg] != null && Number.isFinite(Number(row["lag" + lg]))
                ? Number(row["lag" + lg])
                : null
            ),
          });
        });
        if (parsed.length) originRows = parsed;
      }
      const twoAxis = pl.two_axis_summary || {};
      if (twoAxis.cohesion && twoAxis.cohesion.diff != null) {
        cohVal = U.safeNum(twoAxis.cohesion.diff, cohVal);
      }
      if (twoAxis.directionality && twoAxis.directionality.diff != null) {
        dirVal = U.safeNum(twoAxis.directionality.diff, dirVal);
      }
      if (twoAxis.implied_alpha_95_upper_bound != null) {
        alpha95Ub = U.safeNum(twoAxis.implied_alpha_95_upper_bound, alpha95Ub);
      }
      if (twoAxis.regime_label) regimeLabel = String(twoAxis.regime_label);
    }

    let traceCoh = 0.038;
    let traceDir = 0.004;
    if (isLive) {
      traceCoh = cohVal;
      traceDir = dirVal;
    } else {
      const fcr = U.safeNum(integrity.false_consensus_risk, 0.25);
      const meanRate = U.safeNum(meta.summary && meta.summary.mean_rate, 0);
      const spreads = rounds.map((r) => U.safeNum(r && r.spread_D, NaN)).filter(Number.isFinite);
      const initS = spreads.length ? spreads[0] : 0.7;
      const finS = spreads.length ? spreads[spreads.length - 1] : 0.7;
      const shrink = initS > 1e-6 ? (initS - finS) / initS : 0;
      const llSpk = Array.isArray(leverage.speakers) ? leverage.speakers : [];
      let meanAbsNet = 0;
      if (llSpk.length) {
        let sumNet = 0;
        for (let i = 0; i < llSpk.length; i++) {
          sumNet += Math.abs(U.safeNum(llSpk[i].net_framing_lead, 0));
        }
        meanAbsNet = sumNet / llSpk.length;
      }
      traceCoh = U.clamp(0.02 + Math.max(-0.025, shrink * 0.08) + fcr * 0.04, -0.015, 0.098);
      traceDir = U.clamp(meanRate * 0.25 + (meanAbsNet - 0.12) * 0.09, -0.014, 0.048);
    }

    const levById = new Map();
    const levByName = new Map();
    const levSpeakers = Array.isArray(leverage.speakers) ? leverage.speakers : [];
    for (let i = 0; i < levSpeakers.length; i++) {
      const ls = levSpeakers[i];
      if (!ls) continue;
      if (ls.speaker_id != null) levById.set(Number(ls.speaker_id), ls);
      if (ls.speaker != null) levByName.set(String(ls.speaker), ls);
    }

    const nRounds = Math.max(1, rounds.length);
    const agendaRows = speakers.map((sp, idx) => {
      const sid = sp.id != null ? Number(sp.id) : idx;
      const name = String(sp.name || "Speaker " + idx);
      const shortName = String(sp.short_name || name);
      const lv = levById.get(sid) || levByName.get(name) || {};
      const lupi = profileById.get(sid) || null;
      const activeRounds = spokenCounts.has(sid)
        ? spokenCounts.get(sid)
        : Array.isArray(sp.spoken_rounds)
          ? sp.spoken_rounds.length
          : U.safeNum(lv.active_rounds, U.safeNum(sp.turns_spoken, 1));
      const activeShare = U.clamp(activeRounds / nRounds, 0, 1);
      const somShare = U.clamp(1 - activeShare, 0, 1);
      const outgoing = U.safeNum(lv.outgoing_transfer, 0);
      const incoming = U.safeNum(lv.incoming_transfer, 0);
      const netLead = lv.net_framing_lead != null ? U.safeNum(lv.net_framing_lead, 0) : outgoing - incoming;
      const isOpener =
        firstRoundById.get(sid) === 1 ||
        (Array.isArray(sp.spoken_rounds) && sp.spoken_rounds.indexOf(1) !== -1);
      return {
        id: sid,
        name,
        shortName,
        role: lupi ? lupi.role : String(sp.base_triad_role || "Consensus"),
        isProcedural: lupi ? lupi.isProcedural : false,
        anchoringNorm: lupi ? lupi.anchoringNorm : 0.45,
        uptakeNorm: lupi ? lupi.uptakeNorm : 0.35,
        outgoing,
        incoming,
        netLead,
        activeRounds,
        activeShare,
        somShare,
        isOpener,
      };
    });

    agendaRows.sort((a, c) => {
      if (c.outgoing !== a.outgoing) return c.outgoing - a.outgoing;
      return c.netLead - a.netLead;
    });

    const topEdges = Array.isArray(leverage.top_transfer_edges)
      ? leverage.top_transfer_edges.slice(0, 5)
      : [];

    const openerRows = agendaRows.filter((r) => r.isOpener);
    const lateRows = agendaRows.filter((r) => !r.isOpener);
    const openerMeanOut = openerRows.length
      ? openerRows.reduce((acc, r) => acc + r.outgoing, 0) / openerRows.length
      : 0;
    const lateMeanOut = lateRows.length
      ? lateRows.reduce((acc, r) => acc + r.outgoing, 0) / lateRows.length
      : 0;

    return {
      meta,
      st,
      isLive,
      pooled,
      originRows,
      cohVal,
      dirVal,
      alpha95Ub,
      regimeLabel,
      traceCoh,
      traceDir,
      somPlusShare,
      agendaRows,
      topEdges,
      openerMeanOut,
      lateMeanOut,
      liveAgenda: payload.agenda,
      nRounds: rounds.length,
      nSpeakers: speakers.length,
      rigor,
    };
  }

  function renderSimpsonAuditPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(360, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(200, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const compact = h < 310;

    panel.clearInk();
    panel.pruneEntities([]);

    const padX = 14;
    const guardH = compact ? 38 : 44;
    const topHdrH = 26;
    const subGap = 24;
    const subW = Math.max(120, (w - padX * 2 - subGap) / 2);
    const plotTop = topHdrH + 18;
    const plotH = Math.max(76, h - plotTop - guardH - 26);

    const leftX = padX + 34;
    const leftPlotW = Math.max(80, subW - 40);
    const rightBaseX = padX + subW + subGap;
    const rightX = rightBaseX + 34;
    const rightPlotW = Math.max(80, subW - 62);

    const allVals = [];
    d.pooled.forEach((p) => {
      allVals.push(p.fwd, p.rev, p.cross);
    });
    d.originRows.forEach((r) => {
      r.values.forEach((v) => {
        if (v != null && Number.isFinite(v)) allVals.push(v);
      });
    });
    const yMax = Math.max(0.08, Math.ceil((Math.max(...allVals, 0.07) * 1.15) * 100) / 100);
    const yMin = 0;

    const mapY = (v) => plotTop + plotH - (U.clamp(v, yMin, yMax) / (yMax - yMin || 1)) * plotH;
    const nLags = Math.max(2, d.pooled.length);
    const mapLX = (idx) => leftX + (idx / Math.max(1, nLags - 1)) * leftPlotW;
    const mapRX = (idx) => rightX + (idx / 3) * rightPlotW;

    panel.mountFrame(
      "c2-simp:" + U.r2(w) + "x" + U.r2(h) + ":" + (d.isLive ? "L" : "B") + ":" + T.name,
      (frame) => {
        const badgeTxt = d.isLive ? "LIVE LOTO PLACEBO" : "CORPUS REFERENCE BENCHMARK";
        const badgeCol = d.isLive ? T.viridian : T.ochre;
        const badgeSoft = d.isLive ? T.viridianSoft : T.ochreSoft;
        const bW = Math.min(w * 0.48, U.approxTextWidth(badgeTxt, 7.2, true) + 12);
        el(frame, "rect", {
          x: U.r2(w - padX - bW),
          y: 5,
          width: U.r2(bW),
          height: 14,
          rx: 1.5,
          fill: badgeSoft,
          stroke: badgeCol,
          "stroke-width": 0.7,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(w - padX - bW / 2),
            y: 14.5,
            "text-anchor": "middle",
            fill: badgeCol,
            "font-family": T.fontMono,
            "font-size": 7.1,
            "font-weight": 700,
          },
          badgeTxt
        );

        el(
          frame,
          "text",
          {
            x: U.r2(leftX),
            y: U.r2(topHdrH + 8),
            fill: T.terracotta,
            "font-family": T.fontMono,
            "font-size": 7.5,
            "font-weight": 700,
          },
          "POOLED LAG MIRAGE (CONFOUNDED)"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(rightX),
            y: U.r2(topHdrH + 8),
            fill: T.viridian,
            "font-family": T.fontMono,
            "font-size": 7.5,
            "font-weight": 700,
          },
          "ORIGIN-STRATIFIED (t = 1..4 · FLAT)"
        );

        el(frame, "line", {
          x1: U.r2(padX + subW + subGap / 2),
          y1: U.r2(topHdrH + 2),
          x2: U.r2(padX + subW + subGap / 2),
          y2: U.r2(plotTop + plotH + 18),
          stroke: T.rule,
          "stroke-width": 0.7,
        });

        [
          { x: leftX, pw: leftPlotW },
          { x: rightX, pw: rightPlotW },
        ].forEach((ax) => {
          el(frame, "rect", {
            x: U.r2(ax.x),
            y: U.r2(plotTop),
            width: U.r2(ax.pw),
            height: U.r2(plotH),
            fill: T.paper,
            stroke: T.ruleSoft,
            "stroke-width": 0.7,
          });
          U.niceTicks(yMin, yMax, 4).forEach((tv) => {
            const gy = mapY(tv);
            el(frame, "line", {
              x1: U.r2(ax.x),
              y1: U.r2(gy),
              x2: U.r2(ax.x + ax.pw),
              y2: U.r2(gy),
              stroke: T.ruleSoft,
              "stroke-width": 0.6,
            });
            el(
              frame,
              "text",
              {
                x: U.r2(ax.x - 5),
                y: U.r2(gy),
                dy: "0.34em",
                "text-anchor": "end",
                fill: T.inkFaint,
                "font-family": T.fontMono,
                "font-size": 7.2,
              },
              U.fmt(tv, 2)
            );
          });
          el(frame, "line", {
            x1: U.r2(ax.x),
            y1: U.r2(plotTop + plotH),
            x2: U.r2(ax.x + ax.pw),
            y2: U.r2(plotTop + plotH),
            stroke: T.inkMuted,
            "stroke-width": 0.8,
          });
        });

        for (let i = 0; i < nLags; i++) {
          el(
            frame,
            "text",
            {
              x: U.r2(mapLX(i)),
              y: U.r2(plotTop + plotH + 13),
              "text-anchor": "middle",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.4,
            },
            "L" + d.pooled[i].lag
          );
        }
        for (let i = 0; i < 4; i++) {
          el(
            frame,
            "text",
            {
              x: U.r2(mapRX(i)),
              y: U.r2(plotTop + plotH + 13),
              "text-anchor": "middle",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.4,
            },
            "L" + (i + 1)
          );
        }

        const guardY = h - guardH - 6;
        el(frame, "rect", {
          x: U.r2(padX),
          y: U.r2(guardY),
          width: U.r2(w - padX * 2),
          height: U.r2(guardH),
          fill: T.ochreSoft,
          stroke: T.ochre,
          "stroke-opacity": 0.55,
          "stroke-width": 0.75,
        });
        el(frame, "rect", {
          x: U.r2(padX),
          y: U.r2(guardY),
          width: 3.2,
          height: U.r2(guardH),
          fill: T.ochre,
        });
        const guardMsg =
          "SIMPSON'S PARADOX GUARD: Pooled echo confounds speaker entry timing; origin-stratified primary philosophy α₉₅% ≤ " +
          U.fmt(d.alpha95Ub * 100, 1) +
          "% via Q7 MDE (flat within every t=1..4 row).";
        const gLines = U.wrapText(guardMsg, w - padX * 2 - 20, compact ? 7.8 : 8.4, 2, false);
        for (let li = 0; li < gLines.length; li++) {
          el(
            frame,
            "text",
            {
              x: U.r2(padX + 10),
              y: U.r2(guardY + (compact ? 14 : 16) + li * (compact ? 12 : 14)),
              fill: T.inkStrong,
              "font-family": T.fontSans,
              "font-size": compact ? 7.8 : 8.4,
              "font-weight": li === 0 ? 600 : 400,
            },
            gLines[li]
          );
        }
      }
    );

    panel.appendInk("c2-simp-curves", (ink) => {
      const fwdPts = d.pooled.map((p, i) => [mapLX(i), mapY(p.fwd)]);
      const revPts = d.pooled.map((p, i) => [mapLX(i), mapY(p.rev)]);
      const crossPts = d.pooled.map((p, i) => [mapLX(i), mapY(p.cross)]);

      el(ink, "path", {
        d: U.polylinePath(crossPts),
        fill: "none",
        stroke: T.indigo,
        "stroke-dasharray": "2 2.5",
        "stroke-width": 1.35,
      });
      el(ink, "path", {
        d: U.polylinePath(revPts),
        fill: "none",
        stroke: T.stone,
        "stroke-dasharray": "4.5 3",
        "stroke-width": 1.5,
      });
      el(ink, "path", {
        d: U.polylinePath(fwdPts),
        fill: "none",
        stroke: T.terracotta,
        "stroke-width": 2.2,
      });
      fwdPts.forEach((pt) => {
        el(ink, "circle", {
          cx: U.r2(pt[0]),
          cy: U.r2(pt[1]),
          r: 2.8,
          fill: T.terracotta,
          stroke: T.paper,
          "stroke-width": 0.85,
        });
      });

      const legItems = [
        { lbl: "Pooled fwd", col: T.terracotta, dash: null },
        { lbl: "Rev", col: T.stone, dash: "4 2" },
        { lbl: "Cross", col: T.indigo, dash: "2 2" },
      ];
      let lx = leftX + 4;
      for (let i = 0; i < legItems.length; i++) {
        const it = legItems[i];
        el(ink, "line", {
          x1: U.r2(lx),
          y1: U.r2(plotTop + 10),
          x2: U.r2(lx + 11),
          y2: U.r2(plotTop + 10),
          stroke: it.col,
          "stroke-width": 1.7,
          "stroke-dasharray": it.dash,
        });
        el(
          ink,
          "text",
          {
            x: U.r2(lx + 14),
            y: U.r2(plotTop + 12.6),
            fill: T.ink,
            "font-family": T.fontMono,
            "font-size": 6.9,
          },
          it.lbl
        );
        lx += 18 + U.approxTextWidth(it.lbl, 6.9, true) + 6;
      }

      const originCols = [T.indigo, T.viridian, T.ochre, T.aubergine];
      d.originRows.forEach((row, rIdx) => {
        const col = originCols[rIdx % originCols.length];
        const pts = [];
        row.values.forEach((v, cIdx) => {
          if (v != null && Number.isFinite(v)) pts.push([mapRX(cIdx), mapY(v)]);
        });
        if (pts.length >= 2) {
          el(ink, "path", {
            d: U.polylinePath(pts),
            fill: "none",
            stroke: col,
            "stroke-width": 1.9,
          });
        }
        pts.forEach((pt) => {
          el(ink, "circle", {
            cx: U.r2(pt[0]),
            cy: U.r2(pt[1]),
            r: 2.5,
            fill: col,
            stroke: T.paper,
            "stroke-width": 0.75,
          });
        });
        if (pts.length) {
          const last = pts[pts.length - 1];
          el(
            ink,
            "text",
            {
              x: U.r2(last[0] + 6),
              y: U.r2(last[1]),
              dy: "0.34em",
              fill: col,
              "font-family": T.fontMono,
              "font-size": 7.2,
              "font-weight": 700,
            },
            row.origin
          );
        }
      });
    });
  }

  function renderPhasePlanePanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(300, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(200, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const isPaper = T.name === "paper";

    panel.clearInk();
    panel.pruneEntities([]);

    const pX = 48;
    const pY = 26;
    const pW = Math.max(140, w - pX - 16);
    const pH = Math.max(110, h - pY - 38);

    const xMin = -0.025;
    const xMax = 0.105;
    const yMin = -0.02;
    const yMax = 0.062;
    const mdeYVal = 0.0098;

    const mapX = (v) => pX + ((U.clamp(v, xMin, xMax) - xMin) / (xMax - xMin)) * pW;
    const mapY = (v) => pY + pH - ((U.clamp(v, yMin, yMax) - yMin) / (yMax - yMin)) * pH;
    const x0 = mapX(0);
    const y0 = mapY(0);
    const yMde = mapY(mdeYVal);

    panel.mountFrame(
      "c2-plane:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name,
      (frame) => {
        el(frame, "rect", {
          x: U.r2(x0),
          y: U.r2(pY),
          width: U.r2(Math.max(0, pX + pW - x0)),
          height: U.r2(Math.max(0, yMde - pY)),
          fill: T.viridianSoft,
          "fill-opacity": isPaper ? 0.56 : 0.3,
        });
        el(frame, "rect", {
          x: U.r2(x0),
          y: U.r2(yMde),
          width: U.r2(Math.max(0, pX + pW - x0)),
          height: U.r2(Math.max(0, pY + pH - yMde)),
          fill: T.ochreSoft,
          "fill-opacity": isPaper ? 0.48 : 0.28,
        });
        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(Math.max(0, x0 - pX)),
          height: U.r2(Math.max(0, y0 - pY)),
          fill: T.aubergineSoft,
          "fill-opacity": isPaper ? 0.45 : 0.25,
        });
        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(y0),
          width: U.r2(Math.max(0, x0 - pX)),
          height: U.r2(Math.max(0, pY + pH - y0)),
          fill: T.terracottaSoft,
          "fill-opacity": isPaper ? 0.42 : 0.24,
        });

        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(pH),
          fill: "none",
          stroke: T.rule,
          "stroke-width": 0.8,
        });

        U.niceTicks(xMin, xMax, 5).forEach((xv) => {
          const gx = mapX(xv);
          if (gx < pX + 2 || gx > pX + pW - 2) return;
          el(frame, "line", {
            x1: U.r2(gx),
            y1: U.r2(pY),
            x2: U.r2(gx),
            y2: U.r2(pY + pH),
            stroke: Math.abs(xv) < 1e-6 ? T.inkMuted : T.ruleSoft,
            "stroke-dasharray": Math.abs(xv) < 1e-6 ? "4 3" : null,
            "stroke-width": Math.abs(xv) < 1e-6 ? 0.95 : 0.6,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(gx),
              y: U.r2(pY + pH + 13),
              "text-anchor": "middle",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.3,
            },
            (xv > 0 ? "+" : "") + U.fmt(xv, 2)
          );
        });

        U.niceTicks(yMin, yMax, 5).forEach((yv) => {
          const gy = mapY(yv);
          if (gy < pY + 2 || gy > pY + pH - 2) return;
          el(frame, "line", {
            x1: U.r2(pX),
            y1: U.r2(gy),
            x2: U.r2(pX + pW),
            y2: U.r2(gy),
            stroke: Math.abs(yv) < 1e-6 ? T.inkMuted : T.ruleSoft,
            "stroke-dasharray": Math.abs(yv) < 1e-6 ? "4 3" : null,
            "stroke-width": Math.abs(yv) < 1e-6 ? 0.95 : 0.6,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(pX - 6),
              y: U.r2(gy),
              dy: "0.34em",
              "text-anchor": "end",
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.3,
            },
            (yv > 0 ? "+" : "") + U.fmt(yv, 2)
          );
        });

        el(frame, "line", {
          x1: U.r2(pX),
          y1: U.r2(yMde),
          x2: U.r2(pX + pW),
          y2: U.r2(yMde),
          stroke: T.viridian,
          "stroke-dasharray": "3 2.5",
          "stroke-width": 0.9,
          "stroke-opacity": 0.78,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(pX + pW - 4),
            y: U.r2(yMde - 4),
            "text-anchor": "end",
            fill: T.viridian,
            "font-family": T.fontMono,
            "font-size": 6.8,
            "font-weight": 700,
          },
          "Q7 MDE α=5%"
        );

        el(
          frame,
          "text",
          {
            x: U.r2(pX + pW - 6),
            y: U.r2(pY + 12),
            "text-anchor": "end",
            fill: T.viridian,
            "font-family": T.fontMono,
            "font-size": 7.0,
            "font-weight": 700,
          },
          "GROUNDED CONVERGENCE"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(pX + pW - 6),
            y: U.r2(pY + pH - 6),
            "text-anchor": "end",
            fill: T.ochre,
            "font-family": T.fontMono,
            "font-size": 7.0,
            "font-weight": 700,
          },
          "HOMOGENEOUS LOCK-IN"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(pX + 5),
            y: U.r2(pY + 12),
            fill: T.aubergine,
            "font-family": T.fontMono,
            "font-size": 6.7,
            "font-weight": 700,
          },
          "AGENDA DRIFT"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(pX + 5),
            y: U.r2(pY + pH - 6),
            fill: T.terracotta,
            "font-family": T.fontMono,
            "font-size": 6.7,
            "font-weight": 700,
          },
          "FRACTURED"
        );

        el(
          frame,
          "text",
          {
            x: U.r2(pX + pW / 2),
            y: U.r2(pY + pH + 28),
            "text-anchor": "middle",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.5,
          },
          "Cohesion Δ_cross (fwd − cross_placebo)"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(pX),
            y: 15,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 600,
          },
          "Y: Directionality Δ_rev (fwd − rev)"
        );
      }
    );

    panel.appendInk("c2-plane-pts", (ink) => {
      const labelItems = [];
      const obstacles = [
        { x: pX + pW - 140, y: pY, w: 140, h: 18 },
        { x: pX + pW - 140, y: pY + pH - 18, w: 140, h: 18 },
        { x: pX, y: pY, w: 85, h: 18 },
        { x: pX, y: pY + pH - 18, w: 72, h: 18 },
      ];

      PHASE_LANDMARKS.forEach((lm) => {
        const lx = mapX(lm.coh);
        const ly = mapY(lm.dir);
        const col = lm.role === "ctrl" ? T.viridian : lm.role === "llm" ? T.ochre : T.stone;
        el(ink, "circle", {
          cx: U.r2(lx),
          cy: U.r2(ly),
          r: 3.8,
          fill: T.paper,
          stroke: col,
          "stroke-width": 1.4,
        });
        obstacles.push({ x: lx - 5, y: ly - 5, w: 10, h: 10 });
        const tw = U.approxTextWidth(lm.label, 7.1, true) + 8;
        labelItems.push({
          ax: lx,
          ay: ly,
          w: tw,
          h: 13,
          text: lm.label,
          color: col,
          priority: lm.id === "all_primary" ? 8 : 5,
          isActive: false,
        });
      });

      const ax = mapX(d.traceCoh);
      const ay = mapY(d.traceDir);
      el(ink, "circle", {
        cx: U.r2(ax),
        cy: U.r2(ay),
        r: 9.5,
        fill: T.indigo,
        "fill-opacity": 0.14,
      });
      el(ink, "circle", {
        cx: U.r2(ax),
        cy: U.r2(ay),
        r: 5.2,
        fill: T.indigo,
        stroke: T.paper,
        "stroke-width": 1.4,
      });
      obstacles.push({ x: ax - 9, y: ay - 9, w: 18, h: 18 });

      const activeTag = d.isLive
        ? "ACTIVE (" + U.fmt(d.traceCoh, 3) + ", " + U.fmt(d.traceDir, 3) + ")"
        : "ACTIVE TRACE EST.";
      labelItems.push({
        ax,
        ay,
        w: U.approxTextWidth(activeTag, 7.6, true) + 10,
        h: 15,
        text: activeTag,
        color: T.indigo,
        priority: 20,
        isActive: true,
        preferredAngles: [-35, 35, -145, 145],
      });

      const placed = Glyphs.solveBoxLabels(
        labelItems,
        { x: pX + 4, y: pY + 18, w: pW - 8, h: pH - 36 },
        obstacles
      );

      placed.forEach((p) => {
        const cx = p.box.x + p.box.w / 2;
        const cy = p.box.y + p.box.h / 2;
        Glyphs.curvedLeader(ink, p.ax, p.ay, cx, cy, p.color);
        el(ink, "rect", {
          x: U.r2(p.box.x),
          y: U.r2(p.box.y),
          width: U.r2(p.box.w),
          height: U.r2(p.box.h),
          rx: 1.5,
          fill: p.isActive ? T.indigoSoft : T.paper,
          "fill-opacity": 0.94,
          stroke: p.isActive ? T.indigo : T.rule,
          "stroke-width": p.isActive ? 0.95 : 0.65,
        });
        el(
          ink,
          "text",
          {
            x: U.r2(p.box.x + p.box.w / 2),
            y: U.r2(p.box.y + p.box.h / 2),
            dy: "0.34em",
            "text-anchor": "middle",
            fill: p.isActive ? T.indigo : T.ink,
            "font-family": T.fontMono,
            "font-size": p.isActive ? 7.4 : 7.0,
            "font-weight": p.isActive ? 700 : 600,
          },
          p.text
        );
      });
    });
  }

  function renderAgendaProvenancePanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(420, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(170, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const compact = h < 240;

    panel.clearInk();
    panel.pruneEntities([]);

    const padX = 14;
    const hdrH = 26;
    const footH = 18;
    const showRight = w >= 780;
    const colGap = 20;
    const leftW = showRight ? Math.round((w - padX * 2 - colGap) * 0.65) : w - padX * 2;
    const rightX = showRight ? padX + leftW + colGap : padX;
    const rightW = showRight ? w - padX - rightX : 0;

    const spkColW = Math.min(138, Math.max(96, leftW * 0.24));
    const leadColW = Math.max(120, (leftW - spkColW - 14) * 0.5);
    const somColW = Math.max(110, leftW - spkColW - leadColW - 14);
    const xLead = padX + spkColW + 6;
    const xSom = xLead + leadColW + 8;

    const maxRows = Math.min(
      d.agendaRows.length,
      Math.max(4, Math.floor((h - hdrH - footH - 6) / (compact ? 21 : 26)))
    );
    const rows = d.agendaRows.slice(0, maxRows);
    const rowH = Math.min(34, (h - hdrH - footH - 6) / Math.max(1, rows.length));
    let maxTransfer = 0.25;
    rows.forEach((r) => {
      if (r.outgoing > maxTransfer) maxTransfer = r.outgoing;
      if (r.incoming > maxTransfer) maxTransfer = r.incoming;
    });

    panel.mountFrame(
      "c2-ag:" + U.r2(w) + "x" + U.r2(h) + ":" + rows.length + ":" + T.name,
      (frame) => {
        el(
          frame,
          "text",
          {
            x: U.r2(padX + 20),
            y: 16,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "FRAMING AGENDA-SETTER"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(xLead),
            y: 16,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 700,
            "letter-spacing": "0.07em",
          },
          "LEAD-LAG OUTGOING (VS INCOMING)"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(xSom),
            y: 16,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 700,
            "letter-spacing": "0.07em",
          },
          "ACTIVE SPEECH VS SOM+ SILENCE"
        );

        el(frame, "line", {
          x1: U.r2(padX),
          y1: U.r2(hdrH - 3),
          x2: U.r2(padX + leftW),
          y2: U.r2(hdrH - 3),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.4,
          "stroke-width": 0.85,
        });

        if (showRight) {
          el(frame, "line", {
            x1: U.r2(padX + leftW + colGap / 2),
            y1: 6,
            x2: U.r2(padX + leftW + colGap / 2),
            y2: U.r2(h - footH - 4),
            stroke: T.rule,
            "stroke-width": 0.75,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(rightX),
              y: 16,
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.4,
              "font-weight": 700,
              "letter-spacing": "0.08em",
            },
            "TOP DIRECTED AGENDA TRANSFERS"
          );
          el(frame, "line", {
            x1: U.r2(rightX),
            y1: U.r2(hdrH - 3),
            x2: U.r2(w - padX),
            y2: U.r2(hdrH - 3),
            stroke: T.ruleHeavy,
            "stroke-opacity": 0.4,
            "stroke-width": 0.85,
          });
        }

        const fy = h - 5;
        el(frame, "line", {
          x1: U.r2(padX),
          y1: U.r2(fy - 10),
          x2: U.r2(w - padX),
          y2: U.r2(fy - 10),
          stroke: T.rule,
          "stroke-width": 0.65,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(padX),
            y: U.r2(fy),
            fill: T.inkMuted,
            "font-family": T.fontSerif,
            "font-style": "italic",
            "font-size": 8.0,
          },
          U.trunc(
            "Power Sets Agenda (Aranda 2410.19685 · Guo 2015 · Danescu 1112.3670): R1 openers shape downstream centroids; SOM+ silent carry-forward never inflates Anchor.",
            Math.max(54, Math.floor((w - padX * 2) / 4.0))
          )
        );
      }
    );

    panel.appendInk("c2-ag-rows", (ink) => {
      for (let i = 0; i < rows.length; i++) {
        const r = rows[i];
        const ry = hdrH + i * rowH;
        const midY = ry + rowH * 0.5;
        if (i > 0) {
          el(ink, "line", {
            x1: U.r2(padX),
            y1: U.r2(ry),
            x2: U.r2(padX + leftW),
            y2: U.r2(ry),
            stroke: T.ruleSoft,
            "stroke-width": 0.55,
          });
        }

        Glyphs.drawVoiceGlyph(ink, {
          cx: padX + 8,
          cy: midY,
          role: r.role,
          isProcedural: r.isProcedural,
          anchoringNorm: r.anchoringNorm,
          uptakeNorm: r.uptakeNorm,
          active: r.activeShare >= 0.5,
          baseRadius: rowH < 24 ? 3.5 : 4.2,
          showArc: false,
          showAura: false,
        });

        const nameMax = Math.max(8, Math.floor((spkColW - 44) / 5.2));
        el(
          ink,
          "text",
          {
            x: U.r2(padX + 19),
            y: U.r2(midY),
            dy: "0.35em",
            fill: T.inkStrong,
            "font-family": T.fontSans,
            "font-size": rowH < 24 ? 8.1 : 8.8,
            "font-weight": 600,
          },
          U.trunc(r.shortName, nameMax)
        );

        if (r.isOpener) {
          const tagX = padX + spkColW - 22;
          el(ink, "rect", {
            x: U.r2(tagX),
            y: U.r2(midY - 6),
            width: 19,
            height: 12,
            rx: 1.2,
            fill: T.indigoSoft,
            stroke: T.indigo,
            "stroke-width": 0.65,
          });
          el(
            ink,
            "text",
            {
              x: U.r2(tagX + 9.5),
              y: U.r2(midY),
              dy: "0.34em",
              "text-anchor": "middle",
              fill: T.indigo,
              "font-family": T.fontMono,
              "font-size": 6.6,
              "font-weight": 700,
            },
            "R1"
          );
        }

        const lBarW = Math.max(46, leadColW - 56);
        const lBarH = Math.max(6, Math.min(9, rowH * 0.36));
        const outW = (lBarW * U.clamp(r.outgoing / maxTransfer, 0, 1));
        const inX = xLead + (lBarW * U.clamp(r.incoming / maxTransfer, 0, 1));
        el(ink, "rect", {
          x: U.r2(xLead),
          y: U.r2(midY - lBarH / 2),
          width: U.r2(lBarW),
          height: U.r2(lBarH),
          rx: 1,
          fill: T.ruleSoft,
        });
        if (outW > 0.5) {
          el(ink, "rect", {
            x: U.r2(xLead),
            y: U.r2(midY - lBarH / 2),
            width: U.r2(outW),
            height: U.r2(lBarH),
            rx: 1,
            fill: r.netLead >= 0 ? T.indigo : T.ochre,
            "fill-opacity": 0.85,
          });
        }
        el(ink, "line", {
          x1: U.r2(inX),
          y1: U.r2(midY - lBarH / 2 - 2.5),
          x2: U.r2(inX),
          y2: U.r2(midY + lBarH / 2 + 2.5),
          stroke: T.terracotta,
          "stroke-width": 1.4,
        });
        el(
          ink,
          "text",
          {
            x: U.r2(xLead + lBarW + 6),
            y: U.r2(midY),
            dy: "0.35em",
            fill: r.netLead >= 0 ? T.indigo : T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.3,
            "font-weight": r.netLead >= 0 ? 700 : 500,
          },
          (r.netLead >= 0 ? "+" : "") + U.fmt(r.netLead, 2)
        );

        const sBarW = Math.max(54, somColW - 58);
        const sBarH = Math.max(6, Math.min(10, rowH * 0.42));
        const actW = sBarW * r.activeShare;
        const somW = Math.max(0, sBarW - actW);
        el(ink, "rect", {
          x: U.r2(xSom),
          y: U.r2(midY - sBarH / 2),
          width: U.r2(sBarW),
          height: U.r2(sBarH),
          fill: T.stoneSoft,
          stroke: T.rule,
          "stroke-width": 0.55,
        });
        if (actW > 0.5) {
          el(ink, "rect", {
            x: U.r2(xSom),
            y: U.r2(midY - sBarH / 2),
            width: U.r2(actW),
            height: U.r2(sBarH),
            fill: T.viridian,
            "fill-opacity": 0.82,
          });
        }
        if (somW > 2) {
          Glyphs.drawNotApplicableCell(ink, xSom + actW, midY - sBarH / 2, somW, sBarH, "");
        }
        el(
          ink,
          "text",
          {
            x: U.r2(xSom + sBarW + 5),
            y: U.r2(midY),
            dy: "0.35em",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.1,
          },
          Math.round(r.activeShare * 100) + "%/" + Math.round(r.somShare * 100) + "%"
        );
      }

      if (showRight) {
        let ey = hdrH + 4;
        const edgeH = compact ? 24 : 30;
        const maxEdges = Math.min(
          d.topEdges.length,
          Math.max(2, Math.floor((h - hdrH - footH - 46) / edgeH))
        );
        for (let i = 0; i < maxEdges; i++) {
          const e = d.topEdges[i];
          const score = U.safeNum(e.score, 0);
          const pairTxt =
            String(e.from_short || e.from_speaker || "?") +
            " → " +
            String(e.to_short || e.to_speaker || "?");
          const terms = Array.isArray(e.terms) ? e.terms.slice(0, 3).join(" · ") : "";
          el(
            ink,
            "text",
            {
              x: U.r2(rightX),
              y: U.r2(ey + 9),
              fill: T.inkStrong,
              "font-family": T.fontSans,
              "font-size": compact ? 8.1 : 8.6,
              "font-weight": 600,
            },
            U.trunc(pairTxt, Math.floor((rightW - 44) / 5.2))
          );
          el(
            ink,
            "text",
            {
              x: U.r2(w - padX),
              y: U.r2(ey + 9),
              "text-anchor": "end",
              fill: T.indigo,
              "font-family": T.fontMono,
              "font-size": 7.6,
              "font-weight": 700,
            },
            U.fmt(score, 2)
          );
          if (terms) {
            el(
              ink,
              "text",
              {
                x: U.r2(rightX),
                y: U.r2(ey + 20),
                fill: T.inkMuted,
                "font-family": T.fontSerif,
                "font-style": "italic",
                "font-size": 7.7,
              },
              U.trunc(terms, Math.floor(rightW / 4.4))
            );
          }
          ey += edgeH;
        }

        const sumY = Math.max(ey + 4, h - footH - 38);
        if (sumY + 26 <= h - footH) {
          el(ink, "rect", {
            x: U.r2(rightX),
            y: U.r2(sumY),
            width: U.r2(rightW),
            height: 28,
            fill: T.strataWarm,
            stroke: T.rule,
            "stroke-width": 0.65,
          });
          const opTxt =
            "R1 OPENERS OUT: " +
            U.fmt(d.openerMeanOut, 2) +
            "  ·  LATE ENTRY: " +
            U.fmt(d.lateMeanOut, 2);
          el(
            ink,
            "text",
            {
              x: U.r2(rightX + 8),
              y: U.r2(sumY + 11.5),
              fill: T.indigo,
              "font-family": T.fontMono,
              "font-size": 7.2,
              "font-weight": 700,
            },
            U.trunc(opTxt, Math.floor((rightW - 14) / 4.5))
          );
          el(
            ink,
            "text",
            {
              x: U.r2(rightX + 8),
              y: U.r2(sumY + 22.5),
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.0,
            },
            "TRACE SOM+ CARRY-FORWARD: " + Math.round(d.somPlusShare * 100) + "% OF SLOTS"
          );
        }
      }
    });
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const width = Math.max(680, U.safeNum(cfg.width, 1200));
    const isDossier =
      String(cfg.density || "").toLowerCase() === "dossier" || U.safeNum(cfg.height, 0) >= 940;
    const height = Math.max(600, U.safeNum(cfg.height, isDossier ? 1120 : 760));
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "placebos" });

    const d = extractContext(bundle, st);

    const kpis = [
      {
        label: "COHESION Δ",
        value: (d.cohVal >= 0 ? "+" : "") + U.fmt(d.cohVal, 3),
        accent: T.viridian,
        valueColor: T.viridian,
      },
      {
        label: "DIRECTION Δ",
        value: (d.dirVal >= 0 ? "+" : "") + U.fmt(d.dirVal, 3),
        accent: d.dirVal > 0.01 ? T.viridian : T.stone,
        valueColor: d.dirVal > 0.01 ? T.viridian : T.inkMuted,
      },
      {
        label: "Q7 α₉₅% UB",
        value: "≤ " + U.fmt(d.alpha95Ub * 100, 1) + "%",
        accent: T.ochre,
        valueColor: T.ochre,
      },
      {
        label: "SOM+ SILENCE",
        value: Math.round(d.somPlusShare * 100) + "%",
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "SOURCE",
        value: d.isLive ? "LIVE LOTO" : "REF CORPUS",
        accent: d.isLive ? T.viridian : T.ochre,
        valueColor: d.isLive ? T.viridian : T.ochre,
      },
    ];

    const traceLabel = d.meta.title ? U.trunc(d.meta.title, 40) + " — " : "";
    const domainTag = String(d.meta.domain || "EPISTEMIC BEDROCK").toUpperCase();

    const mastBot = Glyphs.drawMasthead(svg, width, {
      margin: 40,
      plateId: "PLATE C2",
      domainTag: domainTag + " · BEDROCK",
      title: "Placebo Controls & Origin-Stratified Echo Audit",
      subtitle:
        traceLabel +
        "Origin-stratified falsification of pooled lag curves, two-axis phase plane & agenda provenance",
      metaRight: "N=" + d.nSpeakers + " · T=" + d.nRounds + " · Q7 MDE CALIBRATED",
      kpis,
      kpiCellWidth: 96,
    });

    const m = 40;
    const totalW = width - m * 2;
    const topY = mastBot + 12;
    const botY = height - 44;
    const bodyH = Math.max(360, botY - topY);
    const rowGap = 14;
    const colGap = 18;
    const row1H = Math.round((bodyH - rowGap) * (isDossier ? 0.51 : 0.53));
    const row2H = bodyH - rowGap - row1H;
    const row2Y = topY + row1H + rowGap;

    const leftW = Math.round((totalW - colGap) * 0.55);
    const rightW = totalW - colGap - leftW;
    const rightX = m + leftW + colGap;

    const yA = Glyphs.drawSectionHeader(
      svg,
      m,
      topY,
      leftW,
      "A",
      "Pooled Mirage vs. Origin-Stratified Echo (t = 1..4)",
      "Simpson's Paradox Guard"
    );
    const hA = Math.max(160, row1H - (yA - topY) - 4);
    el(svg, "rect", {
      x: U.r2(m),
      y: U.r2(yA + 4),
      width: U.r2(leftW),
      height: U.r2(hA),
      fill: T.strata,
      stroke: T.rule,
      "stroke-width": 0.75,
    });
    const pA = PanelEngine.createLayeredPanel(svg, {
      id: "placebos-simpson-audit",
      x: m,
      y: yA + 4,
      width: leftW,
      height: hA,
    });
    renderSimpsonAuditPanel(pA, bundle, st, { width: leftW, height: hA });

    const yB = Glyphs.drawSectionHeader(
      svg,
      rightX,
      topY,
      rightW,
      "B",
      "(Cohesion, Directionality) Two-Axis Phase Plane",
      "Q7 MDE α=5%"
    );
    const hB = Math.max(160, row1H - (yB - topY) - 4);
    el(svg, "rect", {
      x: U.r2(rightX),
      y: U.r2(yB + 4),
      width: U.r2(rightW),
      height: U.r2(hB),
      fill: T.strata,
      stroke: T.rule,
      "stroke-width": 0.75,
    });
    const pB = PanelEngine.createLayeredPanel(svg, {
      id: "placebos-phase-plane",
      x: rightX,
      y: yB + 4,
      width: rightW,
      height: hB,
    });
    renderPhasePlanePanel(pB, bundle, st, { width: rightW, height: hB });

    const yC = Glyphs.drawSectionHeader(
      svg,
      m,
      row2Y,
      totalW,
      "C",
      "Power Sets Agenda · Lead-Lag Transfer & SOM+ Silence Audit",
      "Aranda 2410.19685 · Guo 2015 · Danescu 1112.3670"
    );
    const hC = Math.max(140, row2H - (yC - row2Y) - 4);
    el(svg, "rect", {
      x: U.r2(m),
      y: U.r2(yC + 4),
      width: U.r2(totalW),
      height: U.r2(hC),
      fill: T.strata,
      stroke: T.rule,
      "stroke-width": 0.75,
    });
    const pC = PanelEngine.createLayeredPanel(svg, {
      id: "placebos-agenda-provenance",
      x: m,
      y: yC + 4,
      width: totalW,
      height: hC,
    });
    renderAgendaProvenancePanel(pC, bundle, st, { width: totalW, height: hC });

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "EPISTEMIC BEDROCK: klens.calibration.placebos · Aranda 2410.19685 · Guo (AISTATS 2015) · Danescu 1112.3670 · Q7 MDE Calibration",
      "PLATE C2 · PLACEBOS"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("placebos", "simpson_audit", renderSimpsonAuditPanel, {
      letter: "A",
      title: "Pooled Mirage vs. Origin-Stratified Echo",
      rightNote: "SIMPSON'S PARADOX GUARD",
      width: 680,
      height: 420,
    });
    Panels.register("placebos", "phase_plane", renderPhasePlanePanel, {
      letter: "B",
      title: "(Cohesion, Directionality) Phase Plane",
      rightNote: "Q7 MDE · TWO-AXIS REGIME",
      width: 580,
      height: 420,
    });
    Panels.register("placebos", "agenda_provenance", renderAgendaProvenancePanel, {
      letter: "C",
      title: "Power Sets Agenda · Lead-Lag & SOM+ Silence",
      rightNote: "2410.19685 · 1112.3670",
      width: 1120,
      height: 360,
    });
  }

  return {
    render,
    panels: {
      simpson_audit: renderSimpsonAuditPanel,
      phase_plane: renderPhasePlanePanel,
      agenda_provenance: renderAgendaProvenancePanel,
    },
  };
});
