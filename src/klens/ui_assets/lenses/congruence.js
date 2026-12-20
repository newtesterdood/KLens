(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.congruence = mod;
  root.KLensLensCongruence = mod;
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

  const RANDOM_NULL_FLOOR = {
    id: "random_null",
    label: "RANDOM_NULL",
    sub: "3-seed mask floor",
    cellCos: -0.0002,
    stepCos: 0.0006,
    rdmMantel: 0.0055,
    rawTier1: 0.831,
    kStarCorr: 0.996,
    isNull: true,
  };

  const BENCHMARK_BACKBONES = [
    {
      id: "e5-small",
      aliases: ["e5", "e5-small", "e5-base", "me5-base", "me5"],
      label: "E5-Small / mE5",
      sub: "384–768d · top RDM",
      cellCos: 0.808,
      stepCos: 0.237,
      rdmMantel: 0.581,
      rawTier1: 0.71,
      kStarCorr: 0.737,
    },
    {
      id: "qwen3",
      aliases: ["qwen3", "qwen"],
      label: "Qwen3-Emb",
      sub: "dense · high cone",
      cellCos: 0.785,
      stepCos: 0.348,
      rdmMantel: 0.536,
      rawTier1: 0.724,
      kStarCorr: 0.812,
    },
    {
      id: "bge-small",
      aliases: ["bge", "bge-small", "bge-base"],
      label: "BGE-Small / Base",
      sub: "384–768d · narrow cone",
      cellCos: 0.764,
      stepCos: 0.295,
      rdmMantel: 0.492,
      rawTier1: 0.743,
      kStarCorr: 0.618,
    },
    {
      id: "nomic",
      aliases: ["nomic", "gte-modernbert", "modernbert"],
      label: "Nomic / ModernBERT",
      sub: "768d · long context",
      cellCos: 0.742,
      stepCos: 0.312,
      rdmMantel: 0.468,
      rawTier1: 0.738,
      kStarCorr: 0.784,
    },
    {
      id: "mpnet",
      aliases: ["mpnet", "pm-mpnet"],
      label: "MPNet",
      sub: "768d · top Step Cos",
      cellCos: 0.703,
      stepCos: 0.42,
      rdmMantel: 0.374,
      rawTier1: 0.667,
      kStarCorr: 0.896,
    },
    {
      id: "minilm",
      aliases: ["minilm", "pm-minilm", "all-minilm"],
      label: "MiniLM",
      sub: "384d · fast isotropic",
      cellCos: 0.66,
      stepCos: 0.38,
      rdmMantel: 0.372,
      rawTier1: 0.713,
      kStarCorr: 0.895,
    },
    {
      id: "tfidf",
      aliases: ["tfidf", "tf-idf", "bow"],
      label: "TF-IDF",
      sub: "300d · sparse lexical",
      cellCos: 0.31,
      stepCos: 0.165,
      rdmMantel: 0.244,
      rawTier1: 0.592,
      kStarCorr: 0.68,
    },
  ];

  const PERTURBATIONS = [
    {
      code: "P1",
      name: "Merge Adjacent Rounds",
      status: "STABLE",
      metric: "T1 +0.758 · ex +0.076",
      tone: "viridian",
    },
    {
      code: "P2",
      name: "Split Long Turns",
      status: "VULNERABLE",
      metric: "orbiter breaks (+0.006..+0.137)",
      tone: "terracotta",
    },
    {
      code: "P3",
      name: "Drop Narrator Cues",
      status: "STABLE",
      metric: "T1 +0.966 · RDM +0.922",
      tone: "viridian",
    },
    {
      code: "P4",
      name: "Shift Boundary ±1 Sent",
      status: "STABLE",
      metric: "T1 +0.909 · RDM +0.680",
      tone: "viridian",
    },
  ];

  function resolveActiveEncoderKey(meta) {
    const enc = meta && meta.encoder && typeof meta.encoder === "object" ? meta.encoder : {};
    const raw = String(
      enc.backbone || meta.backbone || enc.mode || meta.encoder_mode || "tfidf"
    )
      .trim()
      .toLowerCase();
    return raw || "tfidf";
  }

  function matchesBackbone(row, activeKey) {
    const key = String(activeKey || "").toLowerCase();
    if (!key) return false;
    if (String(row.id || "").toLowerCase() === key) return true;
    const aliases = Array.isArray(row.aliases) ? row.aliases : [];
    for (let i = 0; i < aliases.length; i++) {
      if (key === aliases[i] || key.includes(aliases[i]) || aliases[i].includes(key)) return true;
    }
    return false;
  }

  function extractContext(bundle) {
    const b = bundle || {};
    const meta = b.meta || {};
    const rounds = Array.isArray(b.rounds) ? b.rounds : [];
    const speakers = Array.isArray(b.speakers) ? b.speakers : [];
    const bedrock = b.bedrock && typeof b.bedrock === "object" ? b.bedrock : {};
    const cal = b.calibration_report && typeof b.calibration_report === "object"
      ? b.calibration_report
      : null;

    const activeKey = resolveActiveEncoderKey(meta);
    const encObj = meta.encoder && typeof meta.encoder === "object" ? meta.encoder : {};
    const activeDisplay = encObj.backbone
      ? String(encObj.backbone).toUpperCase()
      : String(encObj.mode || meta.encoder_mode || "TF-IDF").toUpperCase();

    let isLive = false;
    let rows = BENCHMARK_BACKBONES.map((r) => Object.assign({}, r));
    let nullFloor = Object.assign({}, RANDOM_NULL_FLOOR);
    let gateStatus = "BENCHMARK";

    const liveCong =
      (bedrock.congruence && typeof bedrock.congruence === "object" ? bedrock.congruence : null) ||
      (cal && cal.congruence && typeof cal.congruence === "object" ? cal.congruence : null);

    if (liveCong && Array.isArray(liveCong.backbones) && liveCong.backbones.length) {
      isLive = true;
      rows = liveCong.backbones.map((r) => ({
        id: String(r.id || r.name || "backbone").toLowerCase(),
        aliases: Array.isArray(r.aliases) ? r.aliases : [String(r.id || r.name || "").toLowerCase()],
        label: String(r.label || r.name || r.id || "Backbone"),
        sub: String(r.sub || r.note || ""),
        cellCos: U.safeNum(r.aligned_cell_cos != null ? r.aligned_cell_cos : r.cellCos, 0),
        stepCos: U.safeNum(r.centered_step_cos != null ? r.centered_step_cos : r.stepCos, 0),
        rdmMantel: U.safeNum(
          r.trajectory_rdm_spearman != null ? r.trajectory_rdm_spearman : r.rdmMantel,
          0
        ),
        rawTier1: U.safeNum(r.raw_tier1 != null ? r.raw_tier1 : r.rawTier1, 0),
        kStarCorr: U.safeNum(r.k_star_corr != null ? r.k_star_corr : r.kStarCorr, 0),
      }));
      if (liveCong.random_null) {
        nullFloor = Object.assign({}, RANDOM_NULL_FLOOR, {
          cellCos: U.safeNum(liveCong.random_null.aligned_cell_cos, RANDOM_NULL_FLOOR.cellCos),
          stepCos: U.safeNum(liveCong.random_null.centered_step_cos, RANDOM_NULL_FLOOR.stepCos),
          rdmMantel: U.safeNum(liveCong.random_null.trajectory_rdm_spearman, RANDOM_NULL_FLOOR.rdmMantel),
          rawTier1: U.safeNum(liveCong.random_null.raw_tier1, RANDOM_NULL_FLOOR.rawTier1),
          kStarCorr: U.safeNum(liveCong.random_null.k_star_corr, RANDOM_NULL_FLOOR.kStarCorr),
        });
      }
      gateStatus = String(liveCong.congruence_status || "CONGRUENT").toUpperCase();
    }

    let activeRow = null;
    rows = rows.map((r) => {
      const isActive = matchesBackbone(r, activeKey);
      const out = Object.assign({}, r, { isActive });
      if (isActive && !activeRow) activeRow = out;
      return out;
    });
    if (!activeRow && rows.length) activeRow = rows[0];

    let totalSlots = 0;
    let spokenSlots = 0;
    const spokenBySpk = new Map();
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
          spokenSlots++;
          spokenBySpk.set(sid, (spokenBySpk.get(sid) || 0) + 1);
        }
      }
    }
    const spokenFrac = totalSlots > 0 ? spokenSlots / totalSlots : 0.45;
    const silentFrac = 1 - spokenFrac;
    let singletonCount = 0;
    const nSpk = Math.max(1, speakers.length);
    for (let i = 0; i < speakers.length; i++) {
      const sid = speakers[i] && speakers[i].id != null ? Number(speakers[i].id) : i;
      const cnt = spokenBySpk.get(sid) || U.safeNum(speakers[i] && speakers[i].turns_spoken, 0);
      if (cnt <= 1) singletonCount++;
    }
    const singletonFrac = singletonCount / nSpk;

    let bestRdm = 0;
    rows.forEach((r) => {
      if (r.rdmMantel > bestRdm) bestRdm = r.rdmMantel;
    });

    return {
      meta,
      isLive,
      rows,
      nullFloor,
      activeKey,
      activeDisplay,
      activeRow,
      gateStatus,
      bestRdm,
      spokenFrac,
      silentFrac,
      singletonFrac,
      nRounds: rounds.length,
      nSpeakers: speakers.length,
    };
  }

  function renderMaskImmuneBarsPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(500, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(220, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle);
    const compact = h < 310;

    panel.clearInk();
    panel.pruneEntities([]);

    const allRows = d.rows.concat([d.nullFloor]);
    const padX = 14;
    const topBandH = compact ? 36 : 42;
    const footH = compact ? 16 : 20;
    const innerW = Math.max(440, w - padX * 2);

    const lblColW = Math.min(168, Math.max(118, innerW * 0.165));
    const dividerGap = 18;
    const metricSpace = Math.max(280, innerW - lblColW - dividerGap);
    const leftGroupW = Math.round(metricSpace * 0.6);
    const rightGroupW = metricSpace - leftGroupW;

    const immuneCols = [
      { key: "cellCos", label: "CELL COS", col: () => T.viridian, nullVal: d.nullFloor.cellCos },
      { key: "stepCos", label: "STEP COS", col: () => T.indigo, nullVal: d.nullFloor.stepCos },
      { key: "rdmMantel", label: "RDM MANTEL", col: () => T.aubergine, nullVal: d.nullFloor.rdmMantel },
    ];
    const rawCols = [
      { key: "rawTier1", label: "RAW TIER-1", col: () => T.ochre, nullVal: d.nullFloor.rawTier1 },
      { key: "kStarCorr", label: "K* CORR", col: () => T.stone, nullVal: d.nullFloor.kStarCorr },
    ];

    const colGap = 10;
    const immColW = (leftGroupW - colGap * (immuneCols.length - 1)) / immuneCols.length;
    const rawColW = (rightGroupW - colGap * (rawCols.length - 1)) / rawCols.length;
    const xImmStart = padX + lblColW;
    const xDiv = xImmStart + leftGroupW + dividerGap / 2;
    const xRawStart = xImmStart + leftGroupW + dividerGap;

    const availH = Math.max(120, h - topBandH - footH - 8);
    const rowH = Math.min(36, availH / Math.max(1, allRows.length));

    panel.mountFrame(
      "c3-bars:" + U.r2(w) + "x" + U.r2(h) + ":" + (d.isLive ? "L" : "B") + ":" + T.name,
      (frame) => {
        const badgeTxt = d.isLive ? "LIVE CROSS-BACKBONE" : "CORPUS REFERENCE BENCHMARK · ROSETTA & 975-TRACE";
        const badgeCol = d.isLive ? T.viridian : T.ochre;
        const badgeSoft = d.isLive ? T.viridianSoft : T.ochreSoft;
        const bw = Math.min(innerW * 0.44, U.approxTextWidth(badgeTxt, 7.1, true) + 12);
        el(frame, "rect", {
          x: U.r2(w - padX - bw),
          y: 4,
          width: U.r2(bw),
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
            x: U.r2(w - padX - bw / 2),
            y: 13.5,
            "text-anchor": "middle",
            fill: badgeCol,
            "font-family": T.fontMono,
            "font-size": 7.0,
            "font-weight": 700,
          },
          U.trunc(badgeTxt, Math.floor((bw - 8) / 4.4))
        );

        el(
          frame,
          "text",
          {
            x: U.r2(xImmStart),
            y: 14,
            fill: T.viridian,
            "font-family": T.fontMono,
            "font-size": 7.6,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "MASK-IMMUNE PRIMARY METRICS (SEMANTIC SIGNAL)"
        );

        el(
          frame,
          "text",
          {
            x: U.r2(xRawStart),
            y: 14,
            fill: T.terracotta,
            "font-family": T.fontMono,
            "font-size": 7.5,
            "font-weight": 700,
            "letter-spacing": "0.06em",
          },
          U.trunc("RAW STRUCTURAL (MASK-CONFOUNDED)", Math.floor((w - padX - bw - xRawStart - 6) / 4.8))
        );

        el(
          frame,
          "text",
          {
            x: U.r2(padX),
            y: U.r2(topBandH - 7),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "BACKBONE"
        );

        immuneCols.forEach((c, idx) => {
          const cx = xImmStart + idx * (immColW + colGap);
          el(
            frame,
            "text",
            {
              x: U.r2(cx),
              y: U.r2(topBandH - 7),
              fill: c.col(),
              "font-family": T.fontMono,
              "font-size": 7.3,
              "font-weight": 700,
            },
            c.label
          );
        });

        rawCols.forEach((c, idx) => {
          const cx = xRawStart + idx * (rawColW + colGap);
          el(
            frame,
            "text",
            {
              x: U.r2(cx),
              y: U.r2(topBandH - 7),
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.3,
              "font-weight": 700,
            },
            c.label
          );
        });

        el(frame, "line", {
          x1: U.r2(padX),
          y1: U.r2(topBandH),
          x2: U.r2(w - padX),
          y2: U.r2(topBandH),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.42,
          "stroke-width": 0.9,
        });

        el(frame, "line", {
          x1: U.r2(xDiv),
          y1: 6,
          x2: U.r2(xDiv),
          y2: U.r2(h - footH - 4),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.35,
          "stroke-width": 1.1,
        });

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
            "Vertical crimson dashed lines mark 3-seed RANDOM_NULL ceiling (Raw T1 = +0.831 · K* = +0.996) vs ~0.00 on Mask-Immune columns.",
            Math.max(50, Math.floor(innerW / 4.0))
          )
        );
      }
    );

    panel.appendInk("c3-bars-rows", (ink) => {
      const valSpace = 36;
      const immBarW = Math.max(40, immColW - valSpace);
      const rawBarW = Math.max(40, rawColW - valSpace);
      const rowsTop = topBandH + 2;
      const rowsBottom = rowsTop + allRows.length * rowH;

      for (let i = 0; i < allRows.length; i++) {
        const r = allRows[i];
        const ry = rowsTop + i * rowH;
        const midY = ry + rowH * 0.5;

        if (r.isNull) {
          el(ink, "rect", {
            x: U.r2(padX),
            y: U.r2(ry + 1),
            width: U.r2(innerW),
            height: U.r2(rowH - 2),
            fill: T.terracottaSoft,
            "fill-opacity": 0.65,
          });
          el(ink, "line", {
            x1: U.r2(padX),
            y1: U.r2(ry),
            x2: U.r2(w - padX),
            y2: U.r2(ry),
            stroke: T.terracotta,
            "stroke-dasharray": "4 2.5",
            "stroke-width": 1.0,
          });
        } else if (r.isActive) {
          el(ink, "rect", {
            x: U.r2(padX),
            y: U.r2(ry + 1),
            width: U.r2(innerW),
            height: U.r2(rowH - 2),
            fill: T.indigoSoft,
            "fill-opacity": 0.62,
          });
          el(ink, "rect", {
            x: U.r2(padX),
            y: U.r2(ry + 1),
            width: 3,
            height: U.r2(rowH - 2),
            fill: T.indigo,
          });
        } else if (i > 0) {
          el(ink, "line", {
            x1: U.r2(padX),
            y1: U.r2(ry),
            x2: U.r2(w - padX),
            y2: U.r2(ry),
            stroke: T.ruleSoft,
            "stroke-width": 0.55,
          });
        }

        const labelY = rowH >= 26 && r.sub ? midY - 4 : midY;
        el(
          ink,
          "text",
          {
            x: U.r2(padX + (r.isActive ? 7 : 2)),
            y: U.r2(labelY),
            dy: "0.34em",
            fill: r.isNull ? T.terracotta : r.isActive ? T.indigo : T.inkStrong,
            "font-family": r.isNull ? T.fontMono : T.fontSans,
            "font-size": rowH < 22 ? 7.8 : 8.7,
            "font-weight": 700,
          },
          U.trunc(r.label + (r.isActive ? " ★" : ""), Math.floor((lblColW - 10) / 5.2))
        );

        if (rowH >= 26 && r.sub) {
          el(
            ink,
            "text",
            {
              x: U.r2(padX + (r.isActive ? 7 : 2)),
              y: U.r2(midY + 7.5),
              fill: r.isNull ? T.terracotta : T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 6.8,
            },
            U.trunc(r.sub, Math.floor((lblColW - 10) / 4.3))
          );
        }

        const barH = Math.max(6, Math.min(10, rowH * 0.36));
        immuneCols.forEach((c, idx) => {
          const cx = xImmStart + idx * (immColW + colGap);
          const v = U.safeNum(r[c.key], 0);
          const fillW = immBarW * U.clamp(Math.max(0, v), 0, 1);
          el(ink, "rect", {
            x: U.r2(cx),
            y: U.r2(midY - barH / 2),
            width: U.r2(immBarW),
            height: U.r2(barH),
            rx: 1,
            fill: T.ruleSoft,
          });
          if (fillW > 0.6) {
            el(ink, "rect", {
              x: U.r2(cx),
              y: U.r2(midY - barH / 2),
              width: U.r2(fillW),
              height: U.r2(barH),
              rx: 1,
              fill: r.isNull ? T.terracotta : c.col(),
              "fill-opacity": r.isNull ? 0.85 : r.isActive ? 0.95 : 0.8,
            });
          }
          el(
            ink,
            "text",
            {
              x: U.r2(cx + immBarW + 4),
              y: U.r2(midY),
              dy: "0.34em",
              fill: r.isNull ? T.terracotta : T.ink,
              "font-family": T.fontMono,
              "font-size": 7.3,
              "font-weight": r.isActive || r.isNull ? 700 : 500,
            },
            (v >= 0 ? "+" : "") + U.fmt(v, 2)
          );
        });

        rawCols.forEach((c, idx) => {
          const cx = xRawStart + idx * (rawColW + colGap);
          const v = U.safeNum(r[c.key], 0);
          const fillW = rawBarW * U.clamp(Math.max(0, v), 0, 1);
          el(ink, "rect", {
            x: U.r2(cx),
            y: U.r2(midY - barH / 2),
            width: U.r2(rawBarW),
            height: U.r2(barH),
            rx: 1,
            fill: T.ruleSoft,
          });
          if (fillW > 0.6) {
            el(ink, "rect", {
              x: U.r2(cx),
              y: U.r2(midY - barH / 2),
              width: U.r2(fillW),
              height: U.r2(barH),
              rx: 1,
              fill: r.isNull ? T.terracotta : c.col(),
              "fill-opacity": r.isNull ? 0.92 : 0.65,
            });
          }
          el(
            ink,
            "text",
            {
              x: U.r2(cx + rawBarW + 4),
              y: U.r2(midY),
              dy: "0.34em",
              fill: r.isNull ? T.terracotta : T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.3,
              "font-weight": r.isNull ? 700 : 500,
            },
            (v >= 0 ? "+" : "") + U.fmt(v, 2)
          );
        });
      }

      rawCols.forEach((c, idx) => {
        const cx = xRawStart + idx * (rawColW + colGap);
        const nullX = cx + rawBarW * U.clamp(c.nullVal, 0, 1);
        el(ink, "line", {
          x1: U.r2(nullX),
          y1: U.r2(rowsTop),
          x2: U.r2(nullX),
          y2: U.r2(rowsBottom),
          stroke: T.terracotta,
          "stroke-dasharray": "3.5 2.5",
          "stroke-width": 1.35,
        });
      });
    });
  }

  function renderMaskNullCeilingPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(460, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(180, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle);
    const compact = h < 250;

    panel.clearInk();
    panel.pruneEntities([]);

    const padX = 14;
    const padY = compact ? 10 : 14;
    const split = w >= 680;
    const colGap = 20;
    const leftW = split ? Math.round((w - padX * 2 - colGap) * 0.58) : w - padX * 2;
    const rightX = split ? padX + leftW + colGap : padX;
    const rightW = split ? w - padX - rightX : 0;

    const pX = padX + 36;
    const pY = padY + 26;
    const pW = Math.max(180, leftW - 42);
    const pH = Math.max(82, h - pY - 34);

    const bestObs = d.rows.length ? d.rows[0] : BENCHMARK_BACKBONES[0];
    const activeObs = d.activeRow || bestObs;
    const metrics = [
      {
        label: "Cell Cos",
        obs: bestObs.cellCos,
        active: activeObs.cellCos,
        nullVal: Math.max(0, d.nullFloor.cellCos),
        immune: true,
        col: T.viridian,
      },
      {
        label: "Step Cos",
        obs: Math.max(bestObs.stepCos, 0.42),
        active: activeObs.stepCos,
        nullVal: Math.max(0, d.nullFloor.stepCos),
        immune: true,
        col: T.indigo,
      },
      {
        label: "RDM Mantel",
        obs: bestObs.rdmMantel,
        active: activeObs.rdmMantel,
        nullVal: Math.max(0, d.nullFloor.rdmMantel),
        immune: true,
        col: T.aubergine,
      },
      {
        label: "Raw Tier-1",
        obs: bestObs.rawTier1,
        active: activeObs.rawTier1,
        nullVal: d.nullFloor.rawTier1,
        immune: false,
        col: T.ochre,
      },
      {
        label: "K* Corr",
        obs: bestObs.kStarCorr,
        active: activeObs.kStarCorr,
        nullVal: d.nullFloor.kStarCorr,
        immune: false,
        col: T.stone,
      },
    ];

    const mapY = (v) => pY + pH - U.clamp(v, 0, 1.08) / 1.08 * pH;
    const slotW = pW / metrics.length;
    const yNullT1 = mapY(d.nullFloor.rawTier1);
    const yNullK = mapY(d.nullFloor.kStarCorr);

    panel.mountFrame(
      "c3-null:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name,
      (frame) => {
        el(
          frame,
          "text",
          {
            x: U.r2(padX),
            y: U.r2(padY + 8),
            fill: T.terracotta,
            "font-family": T.fontMono,
            "font-size": 7.6,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "MANDATORY MASK-NULL CEILING · OBSERVED VS 3-SEED RANDOM_NULL"
        );

        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(pH),
          fill: T.paper,
          stroke: T.ruleSoft,
          "stroke-width": 0.7,
        });

        [0, 0.25, 0.5, 0.75, 1.0].forEach((yv) => {
          const gy = mapY(yv);
          el(frame, "line", {
            x1: U.r2(pX),
            y1: U.r2(gy),
            x2: U.r2(pX + pW),
            y2: U.r2(gy),
            stroke: T.ruleSoft,
            "stroke-width": 0.6,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(pX - 5),
              y: U.r2(gy),
              dy: "0.34em",
              "text-anchor": "end",
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.2,
            },
            U.fmt(yv, 2)
          );
        });

        const sepX = pX + slotW * 3;
        el(frame, "line", {
          x1: U.r2(sepX),
          y1: U.r2(pY),
          x2: U.r2(sepX),
          y2: U.r2(pY + pH),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.35,
          "stroke-dasharray": "3 2",
          "stroke-width": 0.9,
        });

        el(frame, "line", {
          x1: U.r2(pX),
          y1: U.r2(pY + pH),
          x2: U.r2(pX + pW),
          y2: U.r2(pY + pH),
          stroke: T.inkMuted,
          "stroke-width": 0.85,
        });

        if (split) {
          el(frame, "line", {
            x1: U.r2(padX + leftW + colGap / 2),
            y1: U.r2(padY),
            x2: U.r2(padX + leftW + colGap / 2),
            y2: U.r2(h - padY),
            stroke: T.rule,
            "stroke-width": 0.75,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(rightX),
              y: U.r2(padY + 8),
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.6,
              "font-weight": 700,
              "letter-spacing": "0.08em",
            },
            "ACTIVE MASK SPARSITY & P1–P4 PERTURBATIONS"
          );
        }
      }
    );

    panel.appendInk("c3-null-bars", (ink) => {
      const barW = Math.min(24, Math.max(11, slotW * 0.24));
      metrics.forEach((m, idx) => {
        const cx = pX + (idx + 0.5) * slotW;
        const obsX = cx - barW - 2;
        const nullX = cx + 2;
        const obsY = mapY(m.obs);
        const nullY = mapY(m.nullVal);
        const baseY = mapY(0);

        el(ink, "rect", {
          x: U.r2(obsX),
          y: U.r2(obsY),
          width: U.r2(barW),
          height: U.r2(Math.max(2, baseY - obsY)),
          rx: 1,
          fill: m.col,
          "fill-opacity": 0.84,
        });

        el(ink, "rect", {
          x: U.r2(nullX),
          y: U.r2(nullY),
          width: U.r2(barW),
          height: U.r2(Math.max(2, baseY - nullY)),
          rx: 1,
          fill: T.terracotta,
          "fill-opacity": m.immune ? 0.35 : 0.88,
          stroke: T.terracotta,
          "stroke-dasharray": m.immune ? null : "2 1.5",
          "stroke-width": 0.8,
        });

        const activeY = mapY(m.active);
        el(ink, "line", {
          x1: U.r2(obsX - 2),
          y1: U.r2(activeY),
          x2: U.r2(obsX + barW + 2),
          y2: U.r2(activeY),
          stroke: T.inkStrong,
          "stroke-width": 1.6,
        });

        const excess = m.obs - m.nullVal;
        const exLabel = (excess >= 0 ? "+" : "") + U.fmt(excess, 2);
        el(
          ink,
          "text",
          {
            x: U.r2(cx),
            y: U.r2(Math.min(obsY, nullY) - 4),
            "text-anchor": "middle",
            fill: m.immune ? T.viridian : T.terracotta,
            "font-family": T.fontMono,
            "font-size": 7.0,
            "font-weight": 700,
          },
          "Δ" + exLabel
        );

        el(
          ink,
          "text",
          {
            x: U.r2(cx),
            y: U.r2(pY + pH + 13),
            "text-anchor": "middle",
            fill: m.immune ? T.inkStrong : T.terracotta,
            "font-family": T.fontMono,
            "font-size": 7.3,
            "font-weight": 700,
          },
          m.label
        );
      });

      el(ink, "line", {
        x1: U.r2(pX),
        y1: U.r2(yNullT1),
        x2: U.r2(pX + pW),
        y2: U.r2(yNullT1),
        stroke: T.terracotta,
        "stroke-dasharray": "5 3",
        "stroke-width": 1.45,
      });
      el(ink, "rect", {
        x: U.r2(pX + slotW * 0.95),
        y: U.r2(yNullT1 - 16),
        width: Math.min(pW * 0.56, 224),
        height: 12,
        rx: 1.2,
        fill: T.terracottaSoft,
        "fill-opacity": 0.94,
      });
      el(
        ink,
        "text",
        {
          x: U.r2(pX + slotW * 0.95 + 4),
          y: U.r2(yNullT1 - 7.5),
          fill: T.terracotta,
          "font-family": T.fontMono,
          "font-size": 7.0,
          "font-weight": 700,
        },
        "RANDOM_NULL CEILING: T1=+0.831 · K*=+0.996"
      );

      el(ink, "line", {
        x1: U.r2(pX + slotW * 3),
        y1: U.r2(yNullK),
        x2: U.r2(pX + pW),
        y2: U.r2(yNullK),
        stroke: T.terracotta,
        "stroke-dasharray": "2.5 2",
        "stroke-width": 1.15,
      });

      const legY = pY + pH + 26;
      const items = [
        { lbl: "Top Dense Backbone", col: T.viridian },
        { lbl: "3-Seed RANDOM_NULL", col: T.terracotta },
        { lbl: "Active Trace (" + d.activeDisplay + ")", col: T.inkStrong },
      ];
      let lx = pX;
      items.forEach((it) => {
        el(ink, "rect", {
          x: U.r2(lx),
          y: U.r2(legY - 5),
          width: 8,
          height: 5,
          fill: it.col,
        });
        el(
          ink,
          "text",
          {
            x: U.r2(lx + 11),
            y: U.r2(legY),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.0,
          },
          it.lbl
        );
        lx += 16 + U.approxTextWidth(it.lbl, 7.0, true) + 10;
      });

      if (split) {
        let ry = padY + 20;
        const barH = compact ? 14 : 18;
        el(
          ink,
          "text",
          {
            x: U.r2(rightX),
            y: U.r2(ry),
            fill: T.inkStrong,
            "font-family": T.fontSans,
            "font-size": 8.2,
            "font-weight": 600,
          },
          "Active Trace Mask Density (T=" + d.nRounds + ", N=" + d.nSpeakers + ")"
        );
        el(
          ink,
          "text",
          {
            x: U.r2(w - padX),
            y: U.r2(ry),
            "text-anchor": "end",
            fill: T.indigo,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 700,
          },
          "ENC: " + d.activeDisplay
        );
        ry += 6;
        const spW = rightW * d.spokenFrac;
        const silW = Math.max(0, rightW - spW);
        el(ink, "rect", {
          x: U.r2(rightX),
          y: U.r2(ry),
          width: U.r2(rightW),
          height: U.r2(barH),
          fill: T.stoneSoft,
          stroke: T.rule,
          "stroke-width": 0.65,
        });
        if (spW > 1) {
          el(ink, "rect", {
            x: U.r2(rightX),
            y: U.r2(ry),
            width: U.r2(spW),
            height: U.r2(barH),
            fill: T.indigo,
            "fill-opacity": 0.85,
          });
        }
        if (silW > 2) {
          Glyphs.drawNotApplicableCell(
            ink,
            rightX + spW,
            ry,
            silW,
            barH,
            silW >= 54 ? "SOM+ " + Math.round(d.silentFrac * 100) + "%" : ""
          );
        }
        if (spW >= 54) {
          el(
            ink,
            "text",
            {
              x: U.r2(rightX + spW / 2),
              y: U.r2(ry + barH / 2),
              dy: "0.34em",
              "text-anchor": "middle",
              fill: T.onAccent,
              "font-family": T.fontMono,
              "font-size": 7.1,
              "font-weight": 700,
            },
            "Spoken " + Math.round(d.spokenFrac * 100) + "%"
          );
        }

        ry += barH + (compact ? 14 : 18);
        el(
          ink,
          "text",
          {
            x: U.r2(rightX),
            y: U.r2(ry),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.2,
            "font-weight": 700,
            "letter-spacing": "0.07em",
          },
          "P1–P4 SEGMENTATION PERTURBATION AUDIT"
        );
        ry += 8;
        const pRowH = Math.min(26, Math.max(16, (h - ry - 10) / PERTURBATIONS.length));
        for (let i = 0; i < PERTURBATIONS.length; i++) {
          const pt = PERTURBATIONS[i];
          const py = ry + i * pRowH;
          if (py + 12 > h - 4) break;
          const pCol = pt.tone === "terracotta" ? T.terracotta : T.viridian;
          const pSoft = pt.tone === "terracotta" ? T.terracottaSoft : T.viridianSoft;
          el(ink, "rect", {
            x: U.r2(rightX),
            y: U.r2(py + 1),
            width: 22,
            height: U.r2(pRowH - 4),
            rx: 1.2,
            fill: pSoft,
            stroke: pCol,
            "stroke-width": 0.65,
          });
          el(
            ink,
            "text",
            {
              x: U.r2(rightX + 11),
              y: U.r2(py + (pRowH - 2) / 2),
              dy: "0.34em",
              "text-anchor": "middle",
              fill: pCol,
              "font-family": T.fontMono,
              "font-size": 6.9,
              "font-weight": 700,
            },
            pt.code
          );
          el(
            ink,
            "text",
            {
              x: U.r2(rightX + 28),
              y: U.r2(py + (pRowH - 2) / 2),
              dy: "0.34em",
              fill: T.inkStrong,
              "font-family": T.fontSans,
              "font-size": compact ? 7.6 : 8.2,
              "font-weight": 600,
            },
            U.trunc(pt.name, 20)
          );
          el(
            ink,
            "text",
            {
              x: U.r2(w - padX),
              y: U.r2(py + (pRowH - 2) / 2),
              dy: "0.34em",
              "text-anchor": "end",
              fill: pCol,
              "font-family": T.fontMono,
              "font-size": 7.0,
              "font-weight": 700,
            },
            U.trunc(pt.metric, Math.max(14, Math.floor((rightW - 140) / 4.4)))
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
    const svg = ctx.svgRoot(width, height, { "data-lens": "congruence" });

    const d = extractContext(bundle);

    const kpis = [
      {
        label: "ACTIVE ENC",
        value: U.trunc(d.activeDisplay, 9),
        accent: T.indigo,
        valueColor: T.indigo,
      },
      {
        label: "NULL T1 FLOOR",
        value: "+" + U.fmt(d.nullFloor.rawTier1, 3),
        accent: T.terracotta,
        valueColor: T.terracotta,
      },
      {
        label: "NULL K* FLOOR",
        value: "+" + U.fmt(d.nullFloor.kStarCorr, 3),
        accent: T.terracotta,
        valueColor: T.terracotta,
      },
      {
        label: "PEAK RDM ρ",
        value: "+" + U.fmt(d.bestRdm, 3),
        accent: T.viridian,
        valueColor: T.viridian,
      },
      {
        label: "GATE STATUS",
        value: U.trunc(d.gateStatus, 10),
        accent: d.isLive ? T.viridian : T.ochre,
        valueColor: d.isLive ? T.viridian : T.ochre,
      },
    ];

    const traceLabel = d.meta.title ? U.trunc(d.meta.title, 42) + " — " : "";
    const domainTag = String(d.meta.domain || "EPISTEMIC BEDROCK").toUpperCase();

    const mastBot = Glyphs.drawMasthead(svg, width, {
      margin: 40,
      plateId: "PLATE C3",
      domainTag: domainTag + " · BEDROCK",
      title: "Multi-Backbone Congruence & Mask-Null Ceiling",
      subtitle:
        traceLabel +
        "Mask-immune semantic metrics (Cell Cos · Step Cos · RDM Mantel) vs sparse participation-mask artifacts",
      metaRight: "ACTIVE: " + d.activeDisplay + " · 3-SEED RANDOM_NULL",
      kpis,
      kpiCellWidth: 96,
    });

    const m = 40;
    const totalW = width - m * 2;
    const topY = mastBot + 12;
    const botY = height - 44;
    const bodyH = Math.max(360, botY - topY);
    const rowGap = 14;
    const row1H = Math.round((bodyH - rowGap) * (isDossier ? 0.55 : 0.56));
    const row2H = bodyH - rowGap - row1H;
    const row2Y = topY + row1H + rowGap;

    const yA = Glyphs.drawSectionHeader(
      svg,
      m,
      topY,
      totalW,
      "A",
      "Multi-Backbone Congruence Matrix (Mask-Immune First)",
      "Active backbone highlighted · RANDOM_NULL ceiling shown"
    );
    const hA = Math.max(170, row1H - (yA - topY) - 4);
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
      id: "congruence-mask-immune-bars",
      x: m,
      y: yA + 4,
      width: totalW,
      height: hA,
    });
    renderMaskImmuneBarsPanel(pA, bundle, st, { width: totalW, height: hA });

    const yB = Glyphs.drawSectionHeader(
      svg,
      m,
      row2Y,
      totalW,
      "B",
      "Mandatory Mask-Null Ceiling & Active Mask Sparsity Audit",
      "RANDOM_NULL T1=+0.831 · K*=+0.996"
    );
    const hB = Math.max(150, row2H - (yB - row2Y) - 4);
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
      id: "congruence-mask-null-ceiling",
      x: m,
      y: yB + 4,
      width: totalW,
      height: hB,
    });
    renderMaskNullCeilingPanel(pB, bundle, st, { width: totalW, height: hB });

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "EPISTEMIC BEDROCK: klens.calibration.congruence · Kriegeskorte RDM / Mantel (1967) · 11-Point Congruence Gate · 3-Seed RANDOM_NULL",
      "PLATE C3 · CONGRUENCE"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("congruence", "mask_immune_bars", renderMaskImmuneBarsPanel, {
      letter: "A",
      title: "Multi-Backbone Congruence Matrix (Mask-Immune First)",
      rightNote: "CELL COS · STEP COS · RDM MANTEL",
      width: 1120,
      height: 440,
    });
    Panels.register("congruence", "mask_null_ceiling", renderMaskNullCeilingPanel, {
      letter: "B",
      title: "Mandatory Mask-Null Ceiling & P1–P4 Audit",
      rightNote: "RANDOM_NULL T1=+0.831 · K*=+0.996",
      width: 1120,
      height: 360,
    });
  }

  return {
    render,
    panels: {
      mask_immune_bars: renderMaskImmuneBarsPanel,
      mask_null_ceiling: renderMaskNullCeilingPanel,
    },
  };
});
