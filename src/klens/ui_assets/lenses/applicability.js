(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.applicability = mod;
  root.KLensLensApplicability = mod;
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

  const DESCRIPTOR_BENCHMARKS = [
    {
      key: "procedural_score",
      label: "Procedural Facilitator",
      family: "role",
      tier: "tier1_dense_core",
      signed: false,
      corpusAppPct: 100,
      corpusActivePct: 95,
      corpusSparsePct: 5,
      corpusRho: 0.99,
      guardNote: "Pure-dense invariant across 4 backbones",
    },
    {
      key: "effective_rank",
      label: "Effective Rank (PR)",
      family: "breadth",
      tier: "tier1_dense_core",
      signed: false,
      corpusAppPct: 100,
      corpusActivePct: 100,
      corpusSparsePct: 0,
      corpusRho: 0.98,
      guardNote: "Pure-dense invariant · P1–P4 stable",
    },
    {
      key: "anchor_score",
      label: "Stubborn Anchor",
      family: "motion",
      tier: "tier1_dense_core",
      signed: false,
      corpusAppPct: 100,
      corpusActivePct: 89,
      corpusSparsePct: 11,
      corpusRho: 0.85,
      guardNote: "Observed-speech gated ≥ ceil(0.5T)",
    },
    {
      key: "orbiter_score",
      label: "Tangential Orbiter",
      family: "motion",
      tier: "tier1_dense_core",
      signed: false,
      corpusAppPct: 100,
      corpusActivePct: 94,
      corpusSparsePct: 6,
      corpusRho: 0.9,
      guardNote: "Unit-sphere Z_null ≥ 1.65 guard",
    },
    {
      key: "radial_velocity",
      label: "Radial Velocity",
      family: "motion",
      tier: "tier1_hybrid_core",
      signed: true,
      corpusAppPct: 100,
      corpusActivePct: 96,
      corpusSparsePct: 4,
      corpusRho: 0.83,
      guardNote: "T1 hybrid plateau r ∈ [0.15, 0.266]",
    },
    {
      key: "spiral_score",
      label: "Spiral Trajectory",
      family: "motion",
      tier: "tier1_hybrid_core",
      signed: true,
      corpusAppPct: 100,
      corpusActivePct: 92,
      corpusSparsePct: 8,
      corpusRho: 0.82,
      guardNote: "Signed orbiter × radial convergence",
    },
    {
      key: "shadow_score",
      label: "Overton Shadow",
      family: "motion",
      tier: "tier1_hybrid_core",
      signed: false,
      corpusAppPct: 100,
      corpusActivePct: 91,
      corpusSparsePct: 9,
      corpusRho: 0.88,
      guardNote: "T1 hybrid plateau · parallel tracking",
    },
    {
      key: "pendulum_score",
      label: "Velocity Pendulum",
      family: "motion",
      tier: "tier2_sensitive",
      signed: false,
      corpusAppPct: 100,
      corpusActivePct: 74,
      corpusSparsePct: 26,
      corpusRho: 0.78,
      guardNote: "Anchored to t_prev_sp · sparse on short T",
    },
    {
      key: "wedge_score",
      label: "Wedge Splitter",
      family: "subspace",
      tier: "tier2_sensitive",
      signed: false,
      corpusAppPct: 100,
      corpusActivePct: 79,
      corpusSparsePct: 21,
      corpusRho: 0.73,
      guardNote: "Sensitive to narrow embedding cones",
    },
    {
      key: "reframer_score",
      label: "Agenda Reframer",
      family: "subspace",
      tier: "tier2_sensitive",
      signed: false,
      corpusAppPct: 100,
      corpusActivePct: 84,
      corpusSparsePct: 16,
      corpusRho: 0.76,
      guardNote: "Grassmannian 2D subspace swap sensitive",
    },
    {
      key: "satellite_score",
      label: "Faction Satellite",
      family: "faction",
      tier: "tier2_sensitive",
      signed: false,
      corpusAppPct: 100,
      corpusActivePct: 68,
      corpusSparsePct: 32,
      corpusRho: 0.65,
      guardNote: "Sensitive to discrete k-means boundaries",
    },
    {
      key: "bridge_score",
      label: "Convex Bridge",
      family: "faction",
      tier: "tier2_applicability_gated",
      signed: false,
      corpusAppPct: 38,
      corpusActivePct: 34,
      corpusSparsePct: 4,
      corpusRho: 0.73,
      guardNote: "Inapplicable on 56–69% of traces (≥2 factions)",
    },
    {
      key: "conformal_cp",
      label: "Exact Split CP q₁₋δ",
      family: "cert",
      tier: "tier2_applicability_gated",
      signed: false,
      corpusAppPct: 64,
      corpusActivePct: 64,
      corpusSparsePct: 0,
      corpusRho: 0.92,
      guardNote: "Formal q_exact = ∞ when n_cal < 9 (δ=0.10)",
    },
    {
      key: "vortex_score",
      label: "Principal Vortex",
      family: "plane",
      tier: "tier3_sensitive",
      signed: false,
      corpusAppPct: 100,
      corpusActivePct: 63,
      corpusSparsePct: 37,
      corpusRho: 0.56,
      guardNote: "Fragile to 2D PCA plane rotation",
    },
    {
      key: "goalpost_score",
      label: "Moving Goalposts",
      family: "motion",
      tier: "tier3_sparse",
      signed: false,
      corpusAppPct: 100,
      corpusActivePct: 16,
      corpusSparsePct: 84,
      corpusRho: 0.42,
      guardNote: "Structurally rare across natural corpora",
    },
  ];

  function tierMeta(tierKey) {
    const k = String(tierKey || "tier2_sensitive").toLowerCase();
    if (k === "tier1_dense_core") {
      return {
        group: 1,
        short: "T1·D",
        groupLabel: "T1 · Dense/Hybrid Core",
        color: T.viridian,
        soft: T.viridianSoft,
      };
    }
    if (k === "tier1_hybrid_core") {
      return {
        group: 1,
        short: "T1·H",
        groupLabel: "T1 · Dense/Hybrid Core",
        color: T.indigo,
        soft: T.indigoSoft,
      };
    }
    if (k === "tier2_applicability_gated") {
      return {
        group: 2,
        short: "T2·G",
        groupLabel: "T2 · Sensitive / Gated",
        color: T.terracotta,
        soft: T.terracottaSoft,
      };
    }
    if (k === "tier2_sensitive") {
      return {
        group: 2,
        short: "T2·S",
        groupLabel: "T2 · Sensitive / Gated",
        color: T.ochre,
        soft: T.ochreSoft,
      };
    }
    if (k === "tier3_sparse") {
      return {
        group: 3,
        short: "T3·SP",
        groupLabel: "T3 · Sparse / Sensitive",
        color: T.stone,
        soft: T.stoneSoft,
      };
    }
    return {
      group: 3,
      short: "T3·P",
      groupLabel: "T3 · Sparse / Sensitive",
      color: T.aubergine,
      soft: T.aubergineSoft,
    };
  }

  function resolveCalibrationDescriptors(bundle) {
    const b = bundle || {};
    const bedrock = b.bedrock && typeof b.bedrock === "object" ? b.bedrock : {};
    if (bedrock.applicability && bedrock.applicability.descriptors) {
      return {
        isLive: true,
        nTraces: U.safeNum(bedrock.applicability.n_traces, 0),
        descriptors: bedrock.applicability.descriptors,
        tier1Pass: bedrock.applicability.tier1_pass_7,
        pass13: bedrock.applicability.pass_count_13,
      };
    }
    const cal = b.calibration_report && typeof b.calibration_report === "object"
      ? b.calibration_report
      : null;
    if (cal) {
      if (cal.descriptors && typeof cal.descriptors === "object") {
        return {
          isLive: true,
          nTraces: U.safeNum(cal.n_traces, 0),
          descriptors: cal.descriptors,
          tier1Pass: cal.tier1_pass_7,
          pass13: cal.pass_count_13,
        };
      }
      const bbs = cal.backbones && typeof cal.backbones === "object" ? Object.values(cal.backbones) : [];
      for (let i = 0; i < bbs.length; i++) {
        const rep = bbs[i];
        if (rep && rep.dense_vs_hybrid_auto && rep.dense_vs_hybrid_auto.descriptors) {
          const pair = rep.dense_vs_hybrid_auto;
          return {
            isLive: true,
            nTraces: U.safeNum(pair.n_traces, U.safeNum(rep.n_traces, 0)),
            descriptors: pair.descriptors,
            tier1Pass: pair.tier1_pass_7,
            pass13: pair.pass_count_13,
          };
        }
      }
    }
    return {
      isLive: false,
      nTraces: 19,
      descriptors: null,
      tier1Pass: 7,
      pass13: 8,
    };
  }

  function extractContext(bundle) {
    const b = bundle || {};
    const meta = b.meta || {};
    const prov = b.provenance || {};
    const lenses = b.lenses || {};
    const geom = lenses.geometry || {};
    const conf = lenses.conformal || {};
    const profiles = Array.isArray(geom.speaker_profiles) ? geom.speaker_profiles : [];
    const appMap = Object.assign(
      {},
      prov.descriptor_applicability && typeof prov.descriptor_applicability === "object"
        ? prov.descriptor_applicability
        : {},
      geom.descriptor_applicability && typeof geom.descriptor_applicability === "object"
        ? geom.descriptor_applicability
        : {}
    );
    const tierMap = Object.assign(
      {},
      prov.descriptor_tiers && typeof prov.descriptor_tiers === "object"
        ? prov.descriptor_tiers
        : {},
      geom.descriptor_tiers && typeof geom.descriptor_tiers === "object"
        ? geom.descriptor_tiers
        : {}
    );
    const calSource = resolveCalibrationDescriptors(b);

    const nCal = U.safeNum(conf.n_calibration, 0);
    const deltaVal = conf.delta != null ? U.safeNum(conf.delta, 0.1) : 0.1;
    const minNExact = Math.ceil((1 - deltaVal) / Math.max(1e-6, deltaVal));
    const cpExactFinite =
      conf.q_primary_exact != null && Number.isFinite(Number(conf.q_primary_exact));
    const cpApplicable = nCal >= minNExact && cpExactFinite;

    const rows = DESCRIPTOR_BENCHMARKS.map((spec) => {
      const liveTier = tierMap[spec.key];
      const tier = (liveTier && liveTier.tier) || spec.tier;
      const family = (liveTier && liveTier.family) || spec.family;
      const signed = liveTier && liveTier.signed != null ? Boolean(liveTier.signed) : spec.signed;

      let applicable = true;
      let naReason = null;
      let status = "active";
      let peakVal = null;
      let activeSpeakers = 0;

      if (spec.key === "conformal_cp") {
        applicable = cpApplicable;
        if (!applicable) {
          status = "not_applicable";
          naReason = "n_cal=" + nCal + " < " + minNExact + " (q_exact=∞)";
        } else {
          status = "active";
          peakVal = Number(conf.q_primary_exact);
        }
      } else {
        const entry = appMap[spec.key];
        if (
          entry &&
          (entry.applicable === false ||
            String(entry.status || "").toLowerCase() === "not_applicable")
        ) {
          applicable = false;
          naReason = entry.reason || "structurally_gated";
        } else if (
          spec.key === "bridge_score" &&
          (geom.bridge_applicable === false ||
            String(geom.bridge_status || "").toLowerCase() === "not_applicable")
        ) {
          applicable = false;
          naReason = geom.bridge_na_reason || "lt_2_multi_member_factions";
        }

        if (!applicable) {
          status = "not_applicable";
        } else if (profiles.length > 0) {
          let maxAbs = 0;
          let signedPeak = 0;
          for (let i = 0; i < profiles.length; i++) {
            const raw = profiles[i] ? profiles[i][spec.key] : null;
            const v = Number(raw);
            if (!Number.isFinite(v)) continue;
            if (Math.abs(v) > 1e-4) activeSpeakers++;
            if (Math.abs(v) > maxAbs) {
              maxAbs = Math.abs(v);
              signedPeak = v;
            }
          }
          peakVal = signed ? signedPeak : maxAbs;
          if (maxAbs <= 1e-4) {
            status = tier === "tier3_sparse" ? "sparse_zero" : "zero_computed";
          } else {
            status = "active";
          }
        } else {
          status = "zero_computed";
          peakVal = 0;
        }
      }

      let appPct = spec.corpusAppPct;
      let actPct = spec.corpusActivePct;
      let spPct = spec.corpusSparsePct;
      let rho = spec.corpusRho;
      let verdict = rho >= 0.7 ? "PASS" : rho >= 0.5 ? "SENSITIVE" : "SPARSE";

      if (calSource.isLive && calSource.descriptors && calSource.descriptors[spec.key]) {
        const cd = calSource.descriptors[spec.key];
        const total = Math.max(1, U.safeNum(cd.n_traces, calSource.nTraces || 1));
        const nComp = U.safeNum(cd.computed_active, 0);
        const nSp = U.safeNum(cd.sparse_zero, 0);
        const nNa = U.safeNum(cd.not_applicable, 0);
        appPct = Math.round(((total - nNa) / total) * 100);
        actPct = Math.round((nComp / total) * 100);
        spPct = Math.round((nSp / total) * 100);
        if (cd.mean_rho != null && Number.isFinite(Number(cd.mean_rho))) {
          rho = Number(cd.mean_rho);
        }
        if (cd.verdict) verdict = String(cd.verdict);
      }

      const naPct = Math.max(0, 100 - appPct);

      return {
        key: spec.key,
        label: spec.label,
        family,
        tier,
        signed,
        applicable,
        naReason,
        status,
        peakVal,
        activeSpeakers,
        nSpeakers: profiles.length,
        appPct,
        actPct,
        spPct,
        naPct,
        rho,
        verdict,
        guardNote: naReason || spec.guardNote,
      };
    });

    const counts = {
      total: rows.length,
      active: rows.filter((r) => r.status === "active").length,
      zeroComputed: rows.filter((r) => r.status === "zero_computed").length,
      sparseZero: rows.filter((r) => r.status === "sparse_zero").length,
      notApplicable: rows.filter((r) => r.status === "not_applicable").length,
      t1: rows.filter((r) => tierMeta(r.tier).group === 1).length,
      t2: rows.filter((r) => tierMeta(r.tier).group === 2).length,
      t3: rows.filter((r) => tierMeta(r.tier).group === 3).length,
    };

    const gatedRows = rows.filter(
      (r) => r.status === "not_applicable" || r.status === "sparse_zero"
    );

    return {
      meta,
      geom,
      conf,
      rows,
      counts,
      gatedRows,
      calSource,
      thresholdMode: String(meta.threshold_mode || geom.threshold_mode || "adaptive"),
      nRounds: Array.isArray(b.rounds) ? b.rounds.length : U.safeNum(meta.summary && meta.summary.n_rounds, 0),
      nSpeakers: Array.isArray(b.speakers) ? b.speakers.length : profiles.length,
    };
  }

  function renderMatrixPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(460, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(220, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle);
    const rows = d.rows;
    const compact = h < 410;

    panel.clearInk();
    panel.pruneEntities([]);

    const padX = 14;
    const topBarH = compact ? 22 : 26;
    const hdrH = topBarH + 18;
    const footH = compact ? 16 : 20;
    const innerW = Math.max(360, w - padX * 2);

    const colTierW = 46;
    const colNameW = Math.min(182, Math.max(122, innerW * 0.175));
    const colFamW = innerW >= 780 ? 58 : 0;
    const colStatusW = Math.min(120, Math.max(96, innerW * 0.112));
    const colPeakW = innerW >= 680 ? Math.min(106, Math.max(82, innerW * 0.098)) : 0;
    const colAppW = Math.min(204, Math.max(140, innerW * 0.19));
    const colRhoW = Math.max(120, innerW - colTierW - colNameW - colFamW - colStatusW - colPeakW - colAppW);

    const xTier = padX;
    const xName = xTier + colTierW + 4;
    const xFam = xName + colNameW;
    const xStatus = xFam + colFamW;
    const xPeak = xStatus + colStatusW + 6;
    const xApp = xPeak + colPeakW + (colPeakW ? 8 : 0);
    const xRho = xApp + colAppW + 10;

    const groupGaps = 12;
    const availRowsH = Math.max(120, h - hdrH - footH - groupGaps - 4);
    const rowH = Math.min(31, availRowsH / Math.max(1, rows.length));

    panel.mountFrame(
      "c1-mat:" + U.r2(w) + "x" + U.r2(h) + ":" + (d.calSource.isLive ? "L" : "B") + ":" + T.name,
      (frame) => {
        const badgeTxt = d.calSource.isLive
          ? "LIVE CALIBRATION · M=" + d.calSource.nTraces + " TRACES"
          : "CORPUS REFERENCE BENCHMARK · 19-TRACE & 975-TRACE AUDITED RATES";
        const badgeCol = d.calSource.isLive ? T.viridian : T.ochre;
        const badgeSoft = d.calSource.isLive ? T.viridianSoft : T.ochreSoft;
        const badgeFs = 7.4;
        const badgeW = Math.min(innerW * 0.56, U.approxTextWidth(badgeTxt, badgeFs, true) + 14);
        el(frame, "rect", {
          x: U.r2(w - padX - badgeW),
          y: 4,
          width: U.r2(badgeW),
          height: 15,
          rx: 1.5,
          fill: badgeSoft,
          stroke: badgeCol,
          "stroke-width": 0.75,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(w - padX - badgeW / 2),
            y: 14,
            "text-anchor": "middle",
            fill: badgeCol,
            "font-family": T.fontMono,
            "font-size": badgeFs,
            "font-weight": 700,
          },
          U.trunc(badgeTxt, Math.floor((badgeW - 10) / 4.6))
        );

        const legItems = [
          { lbl: "T1·D Dense", col: T.viridian },
          { lbl: "T1·H Hybrid", col: T.indigo },
          { lbl: "T2·S Sensitive", col: T.ochre },
          { lbl: "T2·G Gated", col: T.terracotta },
          { lbl: "T3 Sparse", col: T.aubergine },
        ];
        let lx = padX;
        for (let i = 0; i < legItems.length; i++) {
          const it = legItems[i];
          const tw = U.approxTextWidth(it.lbl, 7.2, true);
          if (lx + tw + 18 > w - padX - badgeW - 10) break;
          el(frame, "rect", {
            x: U.r2(lx),
            y: 7.5,
            width: 7,
            height: 7,
            rx: 1,
            fill: it.col,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(lx + 10),
              y: 14,
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.2,
              "font-weight": 600,
            },
            it.lbl
          );
          lx += tw + 20;
        }

        const hy = hdrH - 6;
        const headers = [
          { x: xTier, txt: "TIER", anchor: "start" },
          { x: xName, txt: "DESCRIPTOR", anchor: "start" },
        ];
        if (colFamW) headers.push({ x: xFam, txt: "FAMILY", anchor: "start" });
        headers.push({ x: xStatus + colStatusW / 2, txt: "TRACE STATUS", anchor: "middle" });
        if (colPeakW) headers.push({ x: xPeak, txt: "PEAK SIGNAL", anchor: "start" });
        headers.push({ x: xApp, txt: "CORPUS APPLICABILITY (%)", anchor: "start" });
        headers.push({ x: xRho, txt: "CROSS-BACKBONE ρ & GUARD", anchor: "start" });

        headers.forEach((hd) => {
          el(
            frame,
            "text",
            {
              x: U.r2(hd.x),
              y: U.r2(hy),
              "text-anchor": hd.anchor,
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.4,
              "font-weight": 700,
              "letter-spacing": "0.07em",
            },
            hd.txt
          );
        });

        el(frame, "line", {
          x1: U.r2(padX),
          y1: U.r2(hdrH),
          x2: U.r2(w - padX),
          y2: U.r2(hdrH),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.45,
          "stroke-width": 0.9,
        });

        const fy = h - 6;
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
            "3-way separation: Active (solid ink) · 0 (computed/sparse) · Hatched Warm-Stone n/a (structurally gated — never averaged as 0).",
            Math.max(50, Math.floor(innerW / 4.0))
          )
        );
      }
    );

    panel.appendInk("c1-mat-rows", (ink) => {
      let curY = hdrH + 2;
      let prevGroup = null;
      const fsRow = rowH < 19 ? 7.6 : rowH < 24 ? 8.3 : 9.0;
      const fsMono = rowH < 19 ? 7.0 : 7.6;

      for (let i = 0; i < rows.length; i++) {
        const r = rows[i];
        const tm = tierMeta(r.tier);
        if (prevGroup != null && tm.group !== prevGroup) {
          curY += 6;
          el(ink, "line", {
            x1: U.r2(padX),
            y1: U.r2(curY - 3),
            x2: U.r2(w - padX),
            y2: U.r2(curY - 3),
            stroke: T.ruleHeavy,
            "stroke-opacity": 0.28,
            "stroke-width": 0.85,
          });
        } else if (i > 0) {
          el(ink, "line", {
            x1: U.r2(padX),
            y1: U.r2(curY),
            x2: U.r2(w - padX),
            y2: U.r2(curY),
            stroke: T.ruleSoft,
            "stroke-width": 0.55,
          });
        }
        prevGroup = tm.group;

        const midY = curY + rowH * 0.5;
        const cellPadY = Math.max(1.5, Math.min(3.5, rowH * 0.14));
        const cellH = Math.max(11, rowH - cellPadY * 2);

        if (r.status === "not_applicable") {
          el(ink, "rect", {
            x: U.r2(padX),
            y: U.r2(curY + 0.5),
            width: U.r2(innerW),
            height: U.r2(rowH - 1),
            fill: T.stoneSoft,
            "fill-opacity": 0.32,
          });
        }

        el(ink, "rect", {
          x: U.r2(xTier),
          y: U.r2(curY + cellPadY),
          width: U.r2(colTierW - 4),
          height: U.r2(cellH),
          rx: 1.2,
          fill: tm.soft,
          stroke: tm.color,
          "stroke-width": 0.7,
        });
        el(
          ink,
          "text",
          {
            x: U.r2(xTier + (colTierW - 4) / 2),
            y: U.r2(midY),
            dy: "0.35em",
            "text-anchor": "middle",
            fill: tm.color,
            "font-family": T.fontMono,
            "font-size": U.r2(fsMono - 0.2),
            "font-weight": 700,
          },
          tm.short
        );

        const maxNameChars = Math.max(12, Math.floor((colNameW - 8) / (fsRow * 0.56)));
        el(
          ink,
          "text",
          {
            x: U.r2(xName),
            y: U.r2(midY),
            dy: "0.35em",
            fill: r.applicable ? T.inkStrong : T.inkMuted,
            "font-family": T.fontSans,
            "font-size": U.r2(fsRow),
            "font-weight": r.applicable ? 600 : 500,
          },
          U.trunc(r.label, maxNameChars)
        );

        if (colFamW) {
          el(
            ink,
            "text",
            {
              x: U.r2(xFam),
              y: U.r2(midY),
              dy: "0.35em",
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": U.r2(fsMono - 0.2),
            },
            r.family
          );
        }

        if (r.status === "not_applicable") {
          Glyphs.drawNotApplicableCell(ink, xStatus, curY + cellPadY, colStatusW, cellH, "n/a");
        } else if (r.status === "sparse_zero") {
          el(ink, "rect", {
            x: U.r2(xStatus),
            y: U.r2(curY + cellPadY),
            width: U.r2(colStatusW),
            height: U.r2(cellH),
            rx: 1.2,
            fill: T.stoneSoft,
            stroke: T.stone,
            "stroke-dasharray": "2.5 2",
            "stroke-width": 0.7,
          });
          el(
            ink,
            "text",
            {
              x: U.r2(xStatus + colStatusW / 2),
              y: U.r2(midY),
              dy: "0.35em",
              "text-anchor": "middle",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": U.r2(fsMono - 0.2),
              "font-weight": 600,
            },
            "0 (sparse)"
          );
        } else if (r.status === "zero_computed") {
          el(ink, "rect", {
            x: U.r2(xStatus),
            y: U.r2(curY + cellPadY),
            width: U.r2(colStatusW),
            height: U.r2(cellH),
            rx: 1.2,
            fill: T.strataWarm,
            stroke: T.rule,
            "stroke-width": 0.65,
          });
          el(
            ink,
            "text",
            {
              x: U.r2(xStatus + colStatusW / 2),
              y: U.r2(midY),
              dy: "0.35em",
              "text-anchor": "middle",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": U.r2(fsMono - 0.2),
            },
            "0 (computed)"
          );
        } else {
          const stCol = tm.group === 1 ? T.viridian : tm.group === 2 ? T.indigo : T.aubergine;
          const stSoft = tm.group === 1 ? T.viridianSoft : tm.group === 2 ? T.indigoSoft : T.aubergineSoft;
          el(ink, "rect", {
            x: U.r2(xStatus),
            y: U.r2(curY + cellPadY),
            width: U.r2(colStatusW),
            height: U.r2(cellH),
            rx: 1.2,
            fill: stSoft,
            stroke: stCol,
            "stroke-width": 0.7,
          });
          el(
            ink,
            "text",
            {
              x: U.r2(xStatus + colStatusW / 2),
              y: U.r2(midY),
              dy: "0.35em",
              "text-anchor": "middle",
              fill: stCol,
              "font-family": T.fontMono,
              "font-size": U.r2(fsMono - 0.1),
              "font-weight": 700,
            },
            "ACTIVE"
          );
        }

        if (colPeakW) {
          if (!r.applicable) {
            Glyphs.drawNotApplicableCell(ink, xPeak, curY + cellPadY, colPeakW - 4, cellH, "n/a");
          } else {
            const pv = r.peakVal != null ? Number(r.peakVal) : 0;
            const norm = U.clamp(Math.abs(pv) / (r.key === "effective_rank" ? 6.0 : r.key === "conformal_cp" ? 5.0 : 1.0), 0, 1);
            const barW = Math.max(24, colPeakW - 42);
            const barH = Math.max(5, Math.min(8, cellH * 0.45));
            const by = midY - barH / 2;
            el(ink, "rect", {
              x: U.r2(xPeak),
              y: U.r2(by),
              width: U.r2(barW),
              height: U.r2(barH),
              rx: 1,
              fill: T.ruleSoft,
            });
            if (norm > 0.01) {
              el(ink, "rect", {
                x: U.r2(xPeak),
                y: U.r2(by),
                width: U.r2(Math.max(2, barW * norm)),
                height: U.r2(barH),
                rx: 1,
                fill: r.signed && pv < 0 ? T.viridian : tm.color,
                "fill-opacity": 0.85,
              });
            }
            const valStr = r.signed
              ? (pv > 0 ? "+" : "") + U.fmt(pv, 2)
              : U.fmt(pv, 2);
            el(
              ink,
              "text",
              {
                x: U.r2(xPeak + barW + 5),
                y: U.r2(midY),
                dy: "0.35em",
                fill: Math.abs(pv) <= 1e-4 ? T.inkFaint : T.ink,
                "font-family": T.fontMono,
                "font-size": U.r2(fsMono - 0.2),
                "font-weight": Math.abs(pv) > 0.2 ? 700 : 500,
              },
              valStr
            );
          }
        }

        const appBarW = Math.max(64, colAppW - 44);
        const appBarH = Math.max(6, Math.min(10, cellH * 0.62));
        const appY = midY - appBarH / 2;
        const wAct = (appBarW * U.clamp(r.actPct, 0, 100)) / 100;
        const wSp = (appBarW * U.clamp(r.spPct, 0, 100 - r.actPct)) / 100;
        const wNa = Math.max(0, appBarW - wAct - wSp);

        el(ink, "rect", {
          x: U.r2(xApp),
          y: U.r2(appY),
          width: U.r2(appBarW),
          height: U.r2(appBarH),
          fill: T.strataWarm,
          stroke: T.rule,
          "stroke-width": 0.55,
        });
        if (wAct > 0.5) {
          el(ink, "rect", {
            x: U.r2(xApp),
            y: U.r2(appY),
            width: U.r2(wAct),
            height: U.r2(appBarH),
            fill: r.appPct < 60 ? T.ochre : T.viridian,
            "fill-opacity": 0.82,
          });
        }
        if (wSp > 0.5) {
          el(ink, "rect", {
            x: U.r2(xApp + wAct),
            y: U.r2(appY),
            width: U.r2(wSp),
            height: U.r2(appBarH),
            fill: T.stone,
            "fill-opacity": 0.34,
          });
        }
        if (wNa > 1.5) {
          Glyphs.drawNotApplicableCell(ink, xApp + wAct + wSp, appY, wNa, appBarH, "");
        }
        el(
          ink,
          "text",
          {
            x: U.r2(xApp + appBarW + 5),
            y: U.r2(midY),
            dy: "0.35em",
            fill: r.appPct < 60 ? T.terracotta : T.ink,
            "font-family": T.fontMono,
            "font-size": U.r2(fsMono - 0.1),
            "font-weight": r.appPct < 60 ? 700 : 600,
          },
          r.appPct + "%"
        );

        const rhoBarW = Math.min(72, Math.max(40, colRhoW * 0.28));
        const rhoBarH = Math.max(5, Math.min(8, cellH * 0.45));
        const rhoY = midY - rhoBarH / 2;
        const rhoCol = r.rho >= 0.78 ? T.viridian : r.rho >= 0.65 ? T.indigo : r.rho >= 0.5 ? T.ochre : T.terracotta;
        el(ink, "rect", {
          x: U.r2(xRho),
          y: U.r2(rhoY),
          width: U.r2(rhoBarW),
          height: U.r2(rhoBarH),
          rx: 1,
          fill: T.ruleSoft,
        });
        el(ink, "rect", {
          x: U.r2(xRho),
          y: U.r2(rhoY),
          width: U.r2(Math.max(2, rhoBarW * U.clamp(r.rho, 0, 1))),
          height: U.r2(rhoBarH),
          rx: 1,
          fill: rhoCol,
          "fill-opacity": 0.85,
        });
        el(ink, "line", {
          x1: U.r2(xRho + rhoBarW * 0.5),
          y1: U.r2(rhoY - 1.5),
          x2: U.r2(xRho + rhoBarW * 0.5),
          y2: U.r2(rhoY + rhoBarH + 1.5),
          stroke: T.inkMuted,
          "stroke-dasharray": "1.5 1.5",
          "stroke-width": 0.75,
        });
        el(
          ink,
          "text",
          {
            x: U.r2(xRho + rhoBarW + 5),
            y: U.r2(midY),
            dy: "0.35em",
            fill: rhoCol,
            "font-family": T.fontMono,
            "font-size": U.r2(fsMono - 0.1),
            "font-weight": 700,
          },
          "+" + U.fmt(r.rho, 2)
        );

        const noteX = xRho + rhoBarW + 38;
        const noteAvail = w - padX - noteX;
        if (noteAvail >= 46) {
          const maxNoteChars = Math.max(10, Math.floor(noteAvail / (fsMono * 0.58)));
          el(
            ink,
            "text",
            {
              x: U.r2(noteX),
              y: U.r2(midY),
              dy: "0.35em",
              fill: r.status === "not_applicable" ? T.terracotta : T.inkMuted,
              "font-family": T.fontSans,
              "font-size": U.r2(fsMono - 0.1),
              "font-weight": r.status === "not_applicable" ? 600 : 400,
            },
            U.trunc(r.guardNote, maxNoteChars)
          );
        }

        curY += rowH;
      }
    });
  }

  function renderTierBudgetPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(420, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(160, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle);
    const c = d.counts;
    const compact = h < 230;

    panel.clearInk();
    panel.pruneEntities([]);

    const padX = 14;
    const padY = compact ? 10 : 14;
    const split = w >= 660;
    const colGap = 20;
    const leftW = split ? Math.round((w - padX * 2 - colGap) * 0.54) : w - padX * 2;
    const rightX = split ? padX + leftW + colGap : padX;
    const rightW = split ? w - padX - rightX : w - padX * 2;

    panel.mountFrame("c1-budget:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      if (split) {
        el(frame, "line", {
          x1: U.r2(padX + leftW + colGap / 2),
          y1: U.r2(padY),
          x2: U.r2(padX + leftW + colGap / 2),
          y2: U.r2(h - padY),
          stroke: T.rule,
          "stroke-width": 0.75,
        });
      }

      el(
        frame,
        "text",
        {
          x: U.r2(padX),
          y: U.r2(padY + 9),
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.6,
          "font-weight": 700,
          "letter-spacing": "0.09em",
        },
        "TIER & 3-WAY APPLICABILITY BUDGET"
      );

      if (split) {
        el(
          frame,
          "text",
          {
            x: U.r2(rightX),
            y: U.r2(padY + 9),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.6,
            "font-weight": 700,
            "letter-spacing": "0.09em",
          },
          "ADR-001 EPISTEMIC INVARIANT & GATING LEDGER"
        );
      }
    });

    panel.appendInk("c1-budget-bars", (ink) => {
      const barH = compact ? 16 : 20;
      const trackGap = compact ? 36 : 48;
      const startY = padY + (compact ? 24 : 30);

      const tracks = [
        {
          title: "Active Trace Status (" + c.total + " descriptors)",
          summary:
            c.active +
            " Active · " +
            (c.zeroComputed + c.sparseZero) +
            " Zero · " +
            c.notApplicable +
            " n/a",
          segments: [
            { val: c.active, col: T.viridian, label: "Active", hatched: false },
            { val: c.zeroComputed, col: T.indigo, label: "0 (comp)", hatched: false },
            { val: c.sparseZero, col: T.stone, label: "0 (sparse)", hatched: false },
            { val: c.notApplicable, col: T.stone, label: "n/a", hatched: true },
          ],
        },
        {
          title: "Calibration Tier Architecture",
          summary: "T1 Core: " + c.t1 + " · T2 Sens/Gated: " + c.t2 + " · T3 Sparse: " + c.t3,
          segments: [
            { val: 4, col: T.viridian, label: "T1 Dense (4)", hatched: false },
            { val: 3, col: T.indigo, label: "T1 Hybrid (3)", hatched: false },
            { val: 4, col: T.ochre, label: "T2 Sens (4)", hatched: false },
            { val: 2, col: T.terracotta, label: "T2 Gated (2)", hatched: false },
            { val: 2, col: T.aubergine, label: "T3 (2)", hatched: false },
          ],
        },
        {
          title: "Empirical Bridge Gating Audit (975 Traces · 4 Backbones)",
          summary: "31–44% Applicable · 56–69% Gated n/a · 0/975 Leaks",
          segments: [
            { val: 38, col: T.viridian, label: "Applicable 38%", hatched: false },
            { val: 62, col: T.stone, label: "Gated n/a 62%", hatched: true },
          ],
        },
      ];

      for (let t = 0; t < tracks.length; t++) {
        const tr = tracks[t];
        const ty = startY + t * trackGap;
        if (ty + barH > h - 6) break;

        el(
          ink,
          "text",
          {
            x: U.r2(padX),
            y: U.r2(ty - 4),
            fill: T.inkStrong,
            "font-family": T.fontSans,
            "font-size": compact ? 8.2 : 8.8,
            "font-weight": 600,
          },
          tr.title
        );
        el(
          ink,
          "text",
          {
            x: U.r2(padX + leftW),
            y: U.r2(ty - 4),
            "text-anchor": "end",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": compact ? 7.2 : 7.6,
          },
          U.trunc(tr.summary, Math.floor(leftW / 5.4))
        );

        const total = tr.segments.reduce((acc, s) => acc + Math.max(0, s.val), 0) || 1;
        let sx = padX;
        el(ink, "rect", {
          x: U.r2(padX),
          y: U.r2(ty),
          width: U.r2(leftW),
          height: U.r2(barH),
          fill: T.strataWarm,
          stroke: T.rule,
          "stroke-width": 0.65,
        });

        for (let s = 0; s < tr.segments.length; s++) {
          const seg = tr.segments[s];
          if (seg.val <= 0) continue;
          const sw = (leftW * seg.val) / total;
          if (seg.hatched) {
            Glyphs.drawNotApplicableCell(ink, sx, ty, sw, barH, sw >= 42 ? seg.label : "n/a");
          } else {
            el(ink, "rect", {
              x: U.r2(sx),
              y: U.r2(ty),
              width: U.r2(sw),
              height: U.r2(barH),
              fill: seg.col,
              "fill-opacity": 0.82,
            });
            if (sw >= 48) {
              el(
                ink,
                "text",
                {
                  x: U.r2(sx + sw / 2),
                  y: U.r2(ty + barH / 2),
                  dy: "0.35em",
                  "text-anchor": "middle",
                  fill: T.onAccent,
                  "font-family": T.fontMono,
                  "font-size": 7.2,
                  "font-weight": 700,
                },
                U.trunc(seg.label, Math.floor((sw - 6) / 4.6))
              );
            }
          }
          sx += sw;
        }
      }

      if (split) {
        const ruleTop = padY + (compact ? 18 : 22);
        const ruleQuote =
          "Not applicable is not zero — structurally gated descriptors render hatched n/a cells so downstream averages and alarms never conflate absence with zero.";
        const quoteFs = compact ? 8.8 : 9.8;
        const quoteLines = U.wrapText(ruleQuote, rightW - 24, quoteFs, 4, false);
        const boxH = quoteLines.length * (quoteFs + 4.5) + 18;

        el(ink, "rect", {
          x: U.r2(rightX),
          y: U.r2(ruleTop),
          width: U.r2(rightW),
          height: U.r2(boxH),
          fill: T.strataWarm,
          stroke: T.rule,
          "stroke-width": 0.7,
        });
        el(ink, "rect", {
          x: U.r2(rightX),
          y: U.r2(ruleTop),
          width: 3.2,
          height: U.r2(boxH),
          fill: T.terracotta,
        });

        for (let li = 0; li < quoteLines.length; li++) {
          el(
            ink,
            "text",
            {
              x: U.r2(rightX + 12),
              y: U.r2(ruleTop + 16 + li * (quoteFs + 4.5)),
              fill: T.inkStrong,
              "font-family": T.fontSerif,
              "font-style": "italic",
              "font-size": quoteFs,
            },
            quoteLines[li]
          );
        }

        let ly = ruleTop + boxH + (compact ? 12 : 16);
        el(
          ink,
          "text",
          {
            x: U.r2(rightX),
            y: U.r2(ly),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.3,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "ACTIVE TRACE STRUCTURAL GATES · N_active + N_sparse + N_na = " + c.total
        );
        ly += 10;

        const items = d.gatedRows.length
          ? d.gatedRows
          : [{ label: "All descriptors active", status: "active", guardNote: "Zero structural gates triggered on this trace" }];
        const itemH = compact ? 18 : 22;
        for (let i = 0; i < items.length && ly + itemH <= h - 6; i++) {
          const it = items[i];
          const isNa = it.status === "not_applicable";
          if (isNa) {
            Glyphs.drawNotApplicableCell(ink, rightX, ly, 44, itemH - 3, "n/a");
          } else {
            el(ink, "rect", {
              x: U.r2(rightX),
              y: U.r2(ly),
              width: 44,
              height: U.r2(itemH - 3),
              rx: 1.2,
              fill: it.status === "sparse_zero" ? T.stoneSoft : T.viridianSoft,
              stroke: it.status === "sparse_zero" ? T.stone : T.viridian,
              "stroke-width": 0.65,
            });
            el(
              ink,
              "text",
              {
                x: U.r2(rightX + 22),
                y: U.r2(ly + (itemH - 3) / 2),
                dy: "0.34em",
                "text-anchor": "middle",
                fill: it.status === "sparse_zero" ? T.inkMuted : T.viridian,
                "font-family": T.fontMono,
                "font-size": 6.8,
                "font-weight": 700,
              },
              it.status === "sparse_zero" ? "SPARSE" : "CLEAR"
            );
          }

          el(
            ink,
            "text",
            {
              x: U.r2(rightX + 52),
              y: U.r2(ly + (itemH - 3) / 2),
              dy: "0.34em",
              fill: T.inkStrong,
              "font-family": T.fontSans,
              "font-size": compact ? 8.0 : 8.6,
              "font-weight": 600,
            },
            U.trunc(it.label + " — " + it.guardNote, Math.max(20, Math.floor((rightW - 56) / 4.8)))
          );
          ly += itemH + 2;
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
    const svg = ctx.svgRoot(width, height, { "data-lens": "applicability" });

    const d = extractContext(bundle);
    const c = d.counts;

    const kpis = [
      {
        label: "ACTIVE",
        value: c.active + "/" + c.total,
        accent: T.viridian,
        valueColor: T.viridian,
      },
      {
        label: "GATED N/A",
        value: String(c.notApplicable),
        accent: c.notApplicable > 0 ? T.terracotta : T.stone,
        valueColor: c.notApplicable > 0 ? T.terracotta : T.inkMuted,
      },
      {
        label: "TIER-1 CORE",
        value: String(d.calSource.tier1Pass != null ? d.calSource.tier1Pass : 7) + "/7",
        accent: T.indigo,
        valueColor: T.indigo,
      },
      {
        label: "THRESHOLDS",
        value: d.thresholdMode.toUpperCase(),
        accent: T.ochre,
        valueColor: T.inkStrong,
      },
      {
        label: "SOURCE",
        value: d.calSource.isLive ? "LIVE CAL" : "REF CORPUS",
        accent: d.calSource.isLive ? T.viridian : T.stone,
        valueColor: d.calSource.isLive ? T.viridian : T.inkMuted,
      },
    ];

    const traceLabel = d.meta.title ? U.trunc(d.meta.title, 44) + " — " : "";
    const domainTag = String(d.meta.domain || "EPISTEMIC BEDROCK").toUpperCase();

    const mastBot = Glyphs.drawMasthead(svg, width, {
      margin: 40,
      plateId: "PLATE C1",
      domainTag: domainTag + " · BEDROCK",
      title: "Descriptor Applicability & Tier Calibration Matrix",
      subtitle:
        traceLabel +
        "3-way applicability separation (Active · Zero · Hatched n/a) paired with Tier 1–3 invariance",
      metaRight:
        "N=" + d.nSpeakers + " · T=" + d.nRounds + " · ADR-001 GATING",
      kpis,
      kpiCellWidth: 96,
    });

    const m = 40;
    const totalW = width - m * 2;
    const topY = mastBot + 12;
    const botY = height - 44;
    const bodyH = Math.max(360, botY - topY);
    const rowGap = 14;
    const row1H = Math.round((bodyH - rowGap) * (isDossier ? 0.64 : 0.65));
    const row2H = bodyH - rowGap - row1H;
    const row2Y = topY + row1H + rowGap;

    const yA = Glyphs.drawSectionHeader(
      svg,
      m,
      topY,
      totalW,
      "A",
      "Descriptor Applicability & Cross-Backbone Tier Matrix",
      c.total + " descriptors · " + c.notApplicable + " structurally gated n/a"
    );
    const hA = Math.max(160, row1H - (yA - topY) - 4);
    el(svg, "rect", {
      x: U.r2(m),
      y: U.r2(yA + 4),
      width: U.r2(totalW),
      height: U.r2(hA),
      fill: T.strata,
      stroke: T.rule,
      "stroke-width": 0.75,
    });
    const pA = PanelEngine.createLayeredPanel(svg, {
      id: "applicability-matrix",
      x: m,
      y: yA + 4,
      width: totalW,
      height: hA,
    });
    renderMatrixPanel(pA, bundle, st, { width: totalW, height: hA });

    const yB = Glyphs.drawSectionHeader(
      svg,
      m,
      row2Y,
      totalW,
      "B",
      "Tier Composition Budget & ADR-001 Epistemic Rule",
      "3-Way Conservation · 0/975 Bridge Leaks"
    );
    const hB = Math.max(130, row2H - (yB - row2Y) - 4);
    el(svg, "rect", {
      x: U.r2(m),
      y: U.r2(yB + 4),
      width: U.r2(totalW),
      height: U.r2(hB),
      fill: T.strata,
      stroke: T.rule,
      "stroke-width": 0.75,
    });
    const pB = PanelEngine.createLayeredPanel(svg, {
      id: "applicability-tier-budget",
      x: m,
      y: yB + 4,
      width: totalW,
      height: hB,
    });
    renderTierBudgetPanel(pB, bundle, st, { width: totalW, height: hB });

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "EPISTEMIC BEDROCK: klens.calibration.descriptors · ADR-001 Honest Absence (hatched n/a ≠ 0) · Dey & Marchetti 2610.28285",
      "PLATE C1 · APPLICABILITY"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("applicability", "matrix", renderMatrixPanel, {
      letter: "A",
      title: "Descriptor Applicability & Tier Matrix",
      rightNote: "TIER 1–3 · ADR-001 N/A GATING",
      width: 1120,
      height: 580,
    });
    Panels.register("applicability", "tier_budget", renderTierBudgetPanel, {
      letter: "B",
      title: "Tier Composition Budget & ADR-001 Rule",
      rightNote: "3-WAY CONSERVATION",
      width: 1120,
      height: 320,
    });
  }

  return {
    render,
    panels: {
      matrix: renderMatrixPanel,
      tier_budget: renderTierBudgetPanel,
    },
  };
});
