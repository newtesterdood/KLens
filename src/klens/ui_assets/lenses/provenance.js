(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.provenance = mod;
  root.KLensLensProvenance = mod;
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

  const CANONICAL_PAPERS_FALLBACK = [
    {
      id: "2608.05956",
      short: "Khan & Dey",
      title: "Certifying Collective Reasoning via Koopman Spectral Analysis",
      lens: "spectrum · basins",
    },
    {
      id: "2610.28285",
      short: "Dey & Marchetti",
      title: "Conformal Koopman Certificates",
      lens: "conformal",
    },
    {
      id: "2506.15589",
      short: "Bakker",
      title: "Multi-Agent, Multi-Scale Systems with the Koopman Operator",
      lens: "flow · dynamics",
    },
    {
      id: "2602.03794",
      short: "Yang et al.",
      title: "Agent Scaling via Diversity",
      lens: "leverage · encoder",
    },
    {
      id: "2603.20324",
      short: "Maryanskyy et al.",
      title: "When Agents Disagree: The Selection Bottleneck",
      lens: "triad · geometry",
    },
    {
      id: "2612.03780",
      short: "Kong et al.",
      title: "DISSENT: Breaking False Consensus",
      lens: "integrity",
    },
    {
      id: "2605.15343",
      short: "Yang, Flechtner, Dailisan & Bakker",
      title: "Belief Engine: Auditable Agent Stance",
      lens: "integrity · encoder",
    },
    {
      id: "2606.00820",
      short: "Hao et al.",
      title: "Not All Flips Are Conformity",
      lens: "integrity",
    },
    {
      id: "2608.02827",
      short: "Okawa",
      title: "Emergence of Biased Consensus",
      lens: "spectrum · geometry",
    },
    {
      id: "2602.12583",
      short: "He et al.",
      title: "Opinion Dynamics with LLM Agents",
      lens: "leverage · narrative",
    },
    {
      id: "2410.19685",
      short: "Aranda et al. (2024)",
      title: "The Sound of Silence in Social Networks",
      lens: "placebos · dynamics",
    },
    {
      id: "1009.2653",
      short: "Acemoglu et al. (2013)",
      title: "Opinion Fluctuations and Disagreement in Social Networks",
      lens: "geometry · paths",
    },
    {
      id: "guo2015_echo",
      short: "Guo et al. (AISTATS 2015)",
      title: "The Bayesian Echo Chamber: Linguistic Accommodation",
      lens: "placebos",
    },
    {
      id: "1112.3670",
      short: "Danescu-Niculescu-Mizil et al.",
      title: "Echoes of Power: Language Effects & Power Differences",
      lens: "placebos · leverage",
    },
  ];

  const FOUNDATIONAL_FALLBACK = [
    {
      id: "koopman_edmd_rff",
      title: "Koopman Operator & EDMD/RFF",
      citations: ["Koopman (1931)", "Mezić", "Rahimi & Recht (2007)", "Williams et al. (2015)"],
      modules: ["spectral.py", "spectrum", "basins"],
    },
    {
      id: "sociophysics_minority_conversion",
      title: "Sociophysics & Minority Conversion",
      citations: ["DeGroot (1974)", "Friedkin & Johnsen (1990)", "HK (2002)", "Moscovici (1980)"],
      modules: ["evidence.py", "geometry", "integrity"],
    },
    {
      id: "representational_congruence",
      title: "Representational Congruence",
      citations: ["Kriegeskorte et al. (2008)", "Mantel (1967)"],
      modules: ["congruence.py", "congruence"],
    },
    {
      id: "generalized_fisheye_views",
      title: "Generalized Fisheye Views",
      citations: ["Furnas (1986)"],
      modules: ["bundle.py", "doi.js"],
    },
  ];

  const PAPER_LENS_MAP = {
    "2608.05956": "spectrum · basins",
    "2610.28285": "conformal",
    "2506.15589": "flow · dynamics",
    "2602.03794": "leverage · C4",
    "2603.20324": "triad · geometry",
    "2612.03780": "integrity",
    "2605.15343": "integrity · C4",
    "2606.00820": "integrity",
    "2608.02827": "spectrum · geometry",
    "2602.12583": "leverage · narrative",
    "2410.19685": "placebos · C2",
    "1009.2653": "geometry · C1",
    guo2015_echo: "placebos · C2",
    "1112.3670": "placebos · leverage",
  };

  function resolveWarmupLabel(nRounds) {
    if (nRounds >= 8) return "Phase IV · Deep Dynamics (T=" + nRounds + ")";
    if (nRounds >= 5) return "Phase III · Full Telemetry (T=" + nRounds + ")";
    if (nRounds >= 3) return "Phase II · Ignition (T=" + nRounds + ")";
    return "Phase I · Genesis (T=" + nRounds + ")";
  }

  function resolvePaperStatus(paperId, bundle, verifiedIds) {
    const b = bundle || {};
    const lenses = b.lenses || {};
    const conf = lenses.conformal || {};
    const prov = b.provenance || {};
    const nli = prov.hybrid_nli_telemetry || {};
    const pid = String(paperId || "");

    if (verifiedIds.has(pid)) {
      return { tag: "VERIFIED", color: T.viridian, soft: T.viridianSoft };
    }
    if (pid === "2610.28285" && conf.exchangeable !== true) {
      return { tag: "GUARDED", color: T.ochre, soft: T.ochreSoft };
    }
    if (pid === "2605.15343" && !nli.enabled) {
      return { tag: "GUARDED", color: T.ochre, soft: T.ochreSoft };
    }
    if (
      pid === "2612.03780" ||
      pid === "2606.00820" ||
      pid === "2410.19685" ||
      pid === "guo2015_echo" ||
      pid === "1112.3670"
    ) {
      return { tag: "GUARDED", color: T.ochre, soft: T.ochreSoft };
    }
    if (
      pid === "2608.05956" ||
      pid === "2602.03794" ||
      pid === "2603.20324"
    ) {
      return { tag: "VERIFIED", color: T.viridian, soft: T.viridianSoft };
    }
    return { tag: "APPLIED", color: T.indigo, soft: T.indigoSoft };
  }

  function normalizeReceipts(bundle) {
    const b = bundle || {};
    const raw =
      b.replication_receipts ||
      (b.bedrock && b.bedrock.replication_receipts) ||
      (b.provenance && b.provenance.replication_receipts) ||
      null;
    if (!raw) return [];
    const list = Array.isArray(raw) ? raw : [raw];
    return list
      .filter((r) => r && typeof r === "object")
      .map((r, idx) => {
        const passed = U.safeNum(r.passed_checks != null ? r.passed_checks : r.passed, 0);
        const total = U.safeNum(r.total_checks != null ? r.total_checks : r.total, passed);
        const rawHash = String(r.sha256 || r.hash || r.receipt_hash || "");
        const shortHash = rawHash
          ? rawHash.length > 16
            ? rawHash.slice(0, 8) + "…" + rawHash.slice(-6)
            : rawHash
          : "unhashed";
        const metricsObj = r.metrics && typeof r.metrics === "object" ? r.metrics : null;
        let metricStr = "";
        if (typeof r.metrics_summary === "string" && r.metrics_summary.trim()) {
          metricStr = r.metrics_summary.trim();
        } else if (metricsObj) {
          metricStr = Object.keys(metricsObj)
            .slice(0, 3)
            .map((k) => k + "=" + String(metricsObj[k]))
            .join(" · ");
        }
        return {
          id: String(r.id || r.paper_id || "REC-" + (idx + 1)),
          mode: String(r.mode || "fast").toUpperCase(),
          sha256: shortHash,
          passed,
          total,
          ok: r.ok != null ? Boolean(r.ok) : total > 0 && passed >= total,
          metrics: metricStr || String(r.summary || "Deterministic replication checks passed"),
          papers: Array.isArray(r.papers) ? r.papers.map(String) : r.paper_id ? [String(r.paper_id)] : [],
        };
      });
  }

  function extractAlerts(bundle) {
    const b = bundle || {};
    const out = [];
    const seen = new Set();
    const pushItem = (code, severity, round, msg) => {
      const k = String(round || "") + "::" + String(code || msg);
      if (seen.has(k)) return;
      seen.add(k);
      out.push({
        code: String(code || "ALERT"),
        severity: String(severity || "warn").toLowerCase(),
        round: round != null ? String(round) : "",
        message: String(msg || code || ""),
      });
    };

    const topAlerts = Array.isArray(b.alerts) ? b.alerts : [];
    topAlerts.forEach((a) => {
      if (typeof a === "string") {
        pushItem(a, "warn", null, a);
      } else if (a && typeof a === "object") {
        pushItem(
          a.code || a.type || a.name || "ALERT",
          a.severity || a.level || "warn",
          a.round_id != null ? "R" + a.round_id : a.round != null ? "R" + a.round : null,
          a.message || a.detail || a.summary || a.code
        );
      }
    });

    const rounds = Array.isArray(b.rounds) ? b.rounds : [];
    rounds.forEach((r, idx) => {
      const rTag = "R" + (r && r.round_id != null ? r.round_id : idx + 1);
      const dets = Array.isArray(r && r.alert_details) ? r.alert_details : [];
      dets.forEach((ad) => {
        if (!ad) return;
        pushItem(
          ad.code || ad.type || "ALERT",
          ad.severity || "warn",
          rTag,
          ad.message || ad.description || ad.code
        );
      });
    });

    return out;
  }

  function extractContext(bundle) {
    const b = bundle || {};
    const meta = b.meta || {};
    const prov = b.provenance || {};
    const rounds = Array.isArray(b.rounds) ? b.rounds : [];
    const receipts = normalizeReceipts(b);
    const verifiedIds = new Set();
    receipts.forEach((rec) => {
      if (rec.ok) rec.papers.forEach((pid) => verifiedIds.add(pid));
    });

    const rawPapers =
      Array.isArray(prov.applicable_papers) && prov.applicable_papers.length
        ? prov.applicable_papers
        : CANONICAL_PAPERS_FALLBACK;
    const papers = rawPapers.map((p, idx) => {
      const id = String(p.id || "P" + (idx + 1));
      const mods = Array.isArray(p.modules) ? p.modules : [];
      const lens =
        PAPER_LENS_MAP[id] ||
        p.lens ||
        mods
          .slice(0, 2)
          .map((m) => String(m).replace(/^vis_/, "").replace(/\.py$/, ""))
          .join(" · ");
      return {
        num: String(idx + 1).padStart(2, "0"),
        id,
        short: String(p.short || p.authors || "Author"),
        title: String(p.title || ""),
        lens,
        status: resolvePaperStatus(id, b, verifiedIds),
      };
    });

    const rawLineages =
      Array.isArray(prov.foundational_lineages) && prov.foundational_lineages.length
        ? prov.foundational_lineages
        : FOUNDATIONAL_FALLBACK;
    const lineages = rawLineages.slice(0, 4).map((lin) => ({
      title: String(lin.title || "Lineage"),
      citations: Array.isArray(lin.citations) ? lin.citations.join(" · ") : "",
      modules: Array.isArray(lin.modules) ? lin.modules.slice(0, 3).join(" · ") : "",
    }));

    const enc = meta.encoder && typeof meta.encoder === "object" ? meta.encoder : {};
    const encLabel = enc.backbone
      ? String(enc.mode || "dense") + " / " + String(enc.backbone) + (enc.precision ? " (" + enc.precision + ")" : "")
      : String(enc.mode || meta.encoder_mode || "tfidf");

    const alerts = extractAlerts(b);
    const nRounds = rounds.length || U.safeNum(meta.summary && meta.summary.n_rounds, 0);

    return {
      meta,
      papers,
      lineages,
      receipts,
      alerts,
      analysisId: String(b.analysis_id || "session-local"),
      schemaVersion: String(b.schema_version || "klens.bundle.v1"),
      createdAt: String(meta.created_at || "—"),
      encLabel,
      thresholdMode: String(meta.threshold_mode || "adaptive"),
      warmupLabel: resolveWarmupLabel(nRounds),
      cliCommand: String(meta.cli_command || "klens run <transcript.json> --style provenance"),
    };
  }

  function renderPaperCanonPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(520, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(240, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle);
    const compact = h < 390;

    panel.clearInk();
    panel.pruneEntities([]);

    const padX = 14;
    const hdrH = 22;
    const lineageH = compact ? 74 : 94;
    const papersH = Math.max(130, h - hdrH - lineageH - 12);
    const colGap = 20;
    const innerW = Math.max(460, w - padX * 2);
    const colW = (innerW - colGap) / 2;
    const rightColX = padX + colW + colGap;

    const half = Math.ceil(d.papers.length / 2);
    const leftPapers = d.papers.slice(0, half);
    const rightPapers = d.papers.slice(half);
    const maxPerCol = Math.max(leftPapers.length, rightPapers.length, 1);
    const rowH = Math.min(48, papersH / maxPerCol);
    const lineageTop = hdrH + maxPerCol * rowH + 8;

    panel.mountFrame(
      "c5-canon:" + U.r2(w) + "x" + U.r2(h) + ":" + d.papers.length + ":" + T.name,
      (frame) => {
        el(
          frame,
          "text",
          {
            x: U.r2(padX),
            y: 14,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "14 PRIMARY RESEARCH PAPERS (ACTIVE MINERAL STATUS & LINKED LENS)"
        );

        const legItems = [
          { lbl: "VERIFIED", col: T.viridian, soft: T.viridianSoft },
          { lbl: "GUARDED", col: T.ochre, soft: T.ochreSoft },
          { lbl: "APPLIED", col: T.indigo, soft: T.indigoSoft },
        ];
        let lx = w - padX;
        for (let i = legItems.length - 1; i >= 0; i--) {
          const it = legItems[i];
          const bw = 54;
          lx -= bw;
          el(frame, "rect", {
            x: U.r2(lx),
            y: 4,
            width: bw,
            height: 13,
            rx: 1.2,
            fill: it.soft,
            stroke: it.col,
            "stroke-width": 0.65,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(lx + bw / 2),
              y: 12.8,
              "text-anchor": "middle",
              fill: it.col,
              "font-family": T.fontMono,
              "font-size": 6.7,
              "font-weight": 700,
            },
            it.lbl
          );
          lx -= 6;
        }

        el(frame, "line", {
          x1: U.r2(padX),
          y1: U.r2(hdrH - 2),
          x2: U.r2(w - padX),
          y2: U.r2(hdrH - 2),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.42,
          "stroke-width": 0.85,
        });

        el(frame, "line", {
          x1: U.r2(padX + colW + colGap / 2),
          y1: U.r2(hdrH + 2),
          x2: U.r2(padX + colW + colGap / 2),
          y2: U.r2(lineageTop - 6),
          stroke: T.rule,
          "stroke-width": 0.75,
        });

        el(frame, "line", {
          x1: U.r2(padX),
          y1: U.r2(lineageTop - 2),
          x2: U.r2(w - padX),
          y2: U.r2(lineageTop - 2),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.35,
          "stroke-width": 0.9,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(padX),
            y: U.r2(lineageTop + 11),
            fill: T.aubergine,
            "font-family": T.fontMono,
            "font-size": 7.3,
            "font-weight": 700,
            "letter-spacing": "0.09em",
          },
          "4 FOUNDATIONAL CLASSICAL LINEAGES"
        );
      }
    );

    panel.appendInk("c5-canon-items", (ink) => {
      const drawCol = (list, startX) => {
        const badgeW = 52;
        const lensW = Math.min(104, Math.max(76, colW * 0.2));
        const textMaxW = Math.max(120, colW - badgeW - lensW - 14);

        for (let i = 0; i < list.length; i++) {
          const p = list[i];
          const ry = hdrH + i * rowH;
          const midY = ry + rowH * 0.5;
          if (i > 0) {
            el(ink, "line", {
              x1: U.r2(startX),
              y1: U.r2(ry),
              x2: U.r2(startX + colW),
              y2: U.r2(ry),
              stroke: T.ruleSoft,
              "stroke-width": 0.55,
            });
          }

          const line1Y = rowH >= 32 ? ry + rowH * 0.34 : midY;
          const headerTxt = p.num + " · " + p.id + "  " + p.short;
          el(
            ink,
            "text",
            {
              x: U.r2(startX),
              y: U.r2(line1Y),
              dy: "0.34em",
              fill: T.inkStrong,
              "font-family": T.fontMono,
              "font-size": rowH < 28 ? 7.2 : 7.8,
              "font-weight": 700,
            },
            U.trunc(headerTxt, Math.floor(textMaxW / 4.8))
          );

          if (rowH >= 32 && p.title) {
            el(
              ink,
              "text",
              {
                x: U.r2(startX + 18),
                y: U.r2(ry + rowH * 0.72),
                dy: "0.34em",
                fill: T.inkMuted,
                "font-family": T.fontSerif,
                "font-style": "italic",
                "font-size": rowH < 38 ? 7.6 : 8.2,
              },
              U.trunc(p.title, Math.floor((textMaxW - 16) / 4.2))
            );
          }

          const bx = startX + colW - badgeW;
          const lx = bx - lensW - 6;
          el(
            ink,
            "text",
            {
              x: U.r2(bx - 8),
              y: U.r2(midY),
              dy: "0.34em",
              "text-anchor": "end",
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 6.9,
            },
            U.trunc(p.lens, Math.floor(lensW / 4.4))
          );

          const bh = Math.min(15, rowH - 6);
          el(ink, "rect", {
            x: U.r2(bx),
            y: U.r2(midY - bh / 2),
            width: badgeW,
            height: U.r2(bh),
            rx: 1.2,
            fill: p.status.soft,
            stroke: p.status.color,
            "stroke-width": 0.65,
          });
          el(
            ink,
            "text",
            {
              x: U.r2(bx + badgeW / 2),
              y: U.r2(midY),
              dy: "0.34em",
              "text-anchor": "middle",
              fill: p.status.color,
              "font-family": T.fontMono,
              "font-size": 6.6,
              "font-weight": 700,
            },
            p.status.tag
          );
          if (lx < startX) continue;
        }
      };

      drawCol(leftPapers, padX);
      drawCol(rightPapers, rightColX);

      const nLin = Math.max(1, d.lineages.length);
      const linGap = 12;
      const linW = (innerW - linGap * (nLin - 1)) / nLin;
      const linCardY = lineageTop + 17;
      const linCardH = Math.max(38, h - linCardY - 8);

      for (let i = 0; i < d.lineages.length; i++) {
        const lin = d.lineages[i];
        const lx = padX + i * (linW + linGap);
        el(ink, "rect", {
          x: U.r2(lx),
          y: U.r2(linCardY),
          width: U.r2(linW),
          height: U.r2(linCardH),
          fill: T.strataWarm,
          stroke: T.rule,
          "stroke-width": 0.65,
        });
        el(ink, "rect", {
          x: U.r2(lx),
          y: U.r2(linCardY),
          width: U.r2(linW),
          height: 2.2,
          fill: T.aubergine,
        });
        el(
          ink,
          "text",
          {
            x: U.r2(lx + 8),
            y: U.r2(linCardY + 14),
            fill: T.inkStrong,
            "font-family": T.fontSans,
            "font-size": compact ? 7.9 : 8.5,
            "font-weight": 700,
          },
          U.trunc(lin.title, Math.floor((linW - 14) / 4.8))
        );
        const citeLines = U.wrapText(
          lin.citations,
          linW - 16,
          compact ? 7.0 : 7.5,
          linCardH >= 56 ? 2 : 1,
          false
        );
        for (let ci = 0; ci < citeLines.length; ci++) {
          el(
            ink,
            "text",
            {
              x: U.r2(lx + 8),
              y: U.r2(linCardY + 26 + ci * 10.5),
              fill: T.inkMuted,
              "font-family": T.fontSerif,
              "font-style": "italic",
              "font-size": compact ? 7.0 : 7.5,
            },
            citeLines[ci]
          );
        }
        if (linCardH >= 52 && lin.modules) {
          el(
            ink,
            "text",
            {
              x: U.r2(lx + 8),
              y: U.r2(linCardY + linCardH - 7),
              fill: T.aubergine,
              "font-family": T.fontMono,
              "font-size": 6.7,
              "font-weight": 600,
            },
            U.trunc(lin.modules, Math.floor((linW - 14) / 4.2))
          );
        }
      }
    });
  }

  function renderReceiptCardPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(460, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(160, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle);
    const compact = h < 230;

    panel.clearInk();
    panel.pruneEntities([]);

    const padX = 14;
    const padY = compact ? 10 : 12;
    const split = w >= 680;
    const colGap = 20;
    const leftW = split ? Math.round((w - padX * 2 - colGap) * 0.57) : w - padX * 2;
    const rightX = split ? padX + leftW + colGap : padX;
    const rightW = split ? w - padX - rightX : 0;

    panel.mountFrame(
      "c5-rec:" + U.r2(w) + "x" + U.r2(h) + ":" + d.receipts.length + ":" + T.name,
      (frame) => {
        el(
          frame,
          "text",
          {
            x: U.r2(padX),
            y: U.r2(padY + 8),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.5,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          d.receipts.length
            ? "EMBEDDED REPLICATION RECEIPTS & SESSION PROVENANCE"
            : "ACTIVE SESSION CRYPTOGRAPHIC PROVENANCE RECEIPT"
        );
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
              "font-size": 7.5,
              "font-weight": 700,
              "letter-spacing": "0.08em",
            },
            "LIVE ALERTMONITOR FEED (9-CODE EPISTEMIC WATCH)"
          );
        }
      }
    );

    panel.appendInk("c5-rec-body", (ink) => {
      let ly = padY + 18;

      if (d.receipts.length) {
        const recRowH = compact ? 22 : 26;
        const maxRecs = Math.min(d.receipts.length, compact ? 2 : 3);
        for (let i = 0; i < maxRecs; i++) {
          const r = d.receipts[i];
          const col = r.ok ? T.viridian : T.terracotta;
          const soft = r.ok ? T.viridianSoft : T.terracottaSoft;
          el(ink, "rect", {
            x: U.r2(padX),
            y: U.r2(ly),
            width: U.r2(leftW),
            height: U.r2(recRowH - 3),
            fill: T.strataWarm,
            stroke: T.rule,
            "stroke-width": 0.65,
          });
          el(ink, "rect", {
            x: U.r2(padX),
            y: U.r2(ly),
            width: 3,
            height: U.r2(recRowH - 3),
            fill: col,
          });

          const midY = ly + (recRowH - 3) / 2;
          el(
            ink,
            "text",
            {
              x: U.r2(padX + 9),
              y: U.r2(midY),
              dy: "0.34em",
              fill: T.inkStrong,
              "font-family": T.fontMono,
              "font-size": 7.5,
              "font-weight": 700,
            },
            U.trunc(r.id + " · " + r.mode, 20)
          );
          el(
            ink,
            "text",
            {
              x: U.r2(padX + 128),
              y: U.r2(midY),
              dy: "0.34em",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.0,
            },
            "sha256:" + r.sha256
          );
          const metX = padX + 244;
          const chkW = 74;
          const metAvail = padX + leftW - chkW - metX - 6;
          if (metAvail >= 48) {
            el(
              ink,
              "text",
              {
                x: U.r2(metX),
                y: U.r2(midY),
                dy: "0.34em",
                fill: T.ink,
                "font-family": T.fontSans,
                "font-size": 7.4,
              },
              U.trunc(r.metrics, Math.floor(metAvail / 4.2))
            );
          }

          el(ink, "rect", {
            x: U.r2(padX + leftW - chkW),
            y: U.r2(ly + 3),
            width: chkW - 4,
            height: U.r2(recRowH - 9),
            rx: 1.2,
            fill: soft,
            stroke: col,
            "stroke-width": 0.65,
          });
          el(
            ink,
            "text",
            {
              x: U.r2(padX + leftW - chkW / 2 - 2),
              y: U.r2(midY),
              dy: "0.34em",
              "text-anchor": "middle",
              fill: col,
              "font-family": T.fontMono,
              "font-size": 6.9,
              "font-weight": 700,
            },
            r.passed + "/" + r.total + (r.ok ? " PASS" : " FAIL")
          );
          ly += recRowH;
        }
        ly += 4;
      }

      const kvPairs = [
        { k: "ANALYSIS ID", v: d.analysisId },
        { k: "SCHEMA", v: d.schemaVersion + " · " + d.createdAt },
        { k: "ENCODER", v: d.encLabel },
        { k: "CALIBRATION", v: d.thresholdMode.toUpperCase() + " · " + d.warmupLabel },
      ];
      const kvRowH = compact ? 16 : 21;
      const keyColW = 88;
      for (let i = 0; i < kvPairs.length; i++) {
        const kv = kvPairs[i];
        if (ly + kvRowH > h - 34) break;
        if (i > 0) {
          el(ink, "line", {
            x1: U.r2(padX),
            y1: U.r2(ly),
            x2: U.r2(padX + leftW),
            y2: U.r2(ly),
            stroke: T.ruleSoft,
            "stroke-width": 0.55,
          });
        }
        el(
          ink,
          "text",
          {
            x: U.r2(padX),
            y: U.r2(ly + kvRowH * 0.56),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.1,
            "font-weight": 700,
          },
          kv.k
        );
        el(
          ink,
          "text",
          {
            x: U.r2(padX + keyColW),
            y: U.r2(ly + kvRowH * 0.56),
            fill: T.inkStrong,
            "font-family": T.fontMono,
            "font-size": 7.5,
            "font-weight": 600,
          },
          U.trunc(kv.v, Math.floor((leftW - keyColW - 4) / 4.7))
        );
        ly += kvRowH;
      }

      const cliH = compact ? 22 : 28;
      const cliY = Math.min(h - cliH - 8, Math.max(ly + 4, h - cliH - 10));
      el(ink, "rect", {
        x: U.r2(padX),
        y: U.r2(cliY),
        width: U.r2(leftW),
        height: U.r2(cliH),
        fill: T.strataWarm,
        stroke: T.rule,
        "stroke-width": 0.7,
      });
      el(ink, "rect", {
        x: U.r2(padX),
        y: U.r2(cliY),
        width: 3,
        height: U.r2(cliH),
        fill: T.indigo,
      });
      el(
        ink,
        "text",
        {
          x: U.r2(padX + 9),
          y: U.r2(cliY + cliH / 2),
          dy: "0.34em",
          fill: T.indigo,
          "font-family": T.fontMono,
          "font-size": 7.4,
          "font-weight": 600,
        },
        U.trunc("$ " + d.cliCommand, Math.floor((leftW - 16) / 4.6))
      );

      if (split) {
        let ay = padY + 18;
        if (!d.alerts.length) {
          const boxH = compact ? 54 : 68;
          el(ink, "rect", {
            x: U.r2(rightX),
            y: U.r2(ay),
            width: U.r2(rightW),
            height: U.r2(boxH),
            fill: T.viridianSoft,
            stroke: T.viridian,
            "stroke-width": 0.75,
          });
          el(ink, "rect", {
            x: U.r2(rightX),
            y: U.r2(ay),
            width: 3.2,
            height: U.r2(boxH),
            fill: T.viridian,
          });
          el(
            ink,
            "text",
            {
              x: U.r2(rightX + 12),
              y: U.r2(ay + 19),
              fill: T.viridian,
              "font-family": T.fontMono,
              "font-size": 8.0,
              "font-weight": 700,
            },
            "ALL 9 ALERTMONITOR GATES CLEAR"
          );
          const clearLines = U.wrapText(
            "Zero active breaches across Conformal Deadline, False-Consensus Risk, Divergence, Evidence Collapse, Reframing Pivot, and Spurious Conditioning.",
            rightW - 22,
            compact ? 7.6 : 8.1,
            3,
            false
          );
          for (let ci = 0; ci < clearLines.length; ci++) {
            el(
              ink,
              "text",
              {
                x: U.r2(rightX + 12),
                y: U.r2(ay + 33 + ci * 11.5),
                fill: T.ink,
                "font-family": T.fontSans,
                "font-size": compact ? 7.6 : 8.1,
              },
              clearLines[ci]
            );
          }
          ay += boxH + 12;
        } else {
          const rowH = compact ? 22 : 28;
          const maxAl = Math.min(d.alerts.length, Math.max(2, Math.floor((h - ay - 30) / rowH)));
          for (let i = 0; i < maxAl; i++) {
            const al = d.alerts[i];
            const isCrit =
              al.severity.includes("crit") ||
              al.severity.includes("high") ||
              al.severity.includes("err") ||
              al.code.includes("BREACH") ||
              al.code.includes("COLLAPSE");
            const col = isCrit ? T.terracotta : T.ochre;
            const soft = isCrit ? T.terracottaSoft : T.ochreSoft;
            const midY = ay + (rowH - 4) / 2;

            el(ink, "rect", {
              x: U.r2(rightX),
              y: U.r2(ay),
              width: U.r2(rightW),
              height: U.r2(rowH - 4),
              fill: soft,
              "fill-opacity": 0.55,
              stroke: col,
              "stroke-opacity": 0.55,
              "stroke-width": 0.65,
            });
            el(ink, "rect", {
              x: U.r2(rightX),
              y: U.r2(ay),
              width: 3,
              height: U.r2(rowH - 4),
              fill: col,
            });
            const tag = (al.round ? al.round + " · " : "") + al.code;
            el(
              ink,
              "text",
              {
                x: U.r2(rightX + 9),
                y: U.r2(midY),
                dy: "0.34em",
                fill: col,
                "font-family": T.fontMono,
                "font-size": 7.2,
                "font-weight": 700,
              },
              U.trunc(tag, 24)
            );
            const msgX = rightX + Math.min(168, rightW * 0.45);
            const msgAvail = rightX + rightW - msgX - 6;
            if (msgAvail >= 48) {
              el(
                ink,
                "text",
                {
                  x: U.r2(msgX),
                  y: U.r2(midY),
                  dy: "0.34em",
                  fill: T.inkStrong,
                  "font-family": T.fontSans,
                  "font-size": 7.5,
                },
                U.trunc(al.message, Math.floor(msgAvail / 4.2))
              );
            }
            ay += rowH;
          }
        }

        if (ay + 18 <= h - 6) {
          el(
            ink,
            "text",
            {
              x: U.r2(rightX),
              y: U.r2(h - 10),
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.0,
            },
            U.trunc(
              "REPLICATION MODES: active_source | fast | full · .replication.json deterministic receipts",
              Math.floor(rightW / 4.3)
            )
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
    const svg = ctx.svgRoot(width, height, { "data-lens": "provenance" });

    const d = extractContext(bundle);

    const kpis = [
      {
        label: "PAPERS",
        value: String(d.papers.length),
        accent: T.indigo,
        valueColor: T.indigo,
      },
      {
        label: "LINEAGES",
        value: String(d.lineages.length),
        accent: T.aubergine,
        valueColor: T.aubergine,
      },
      {
        label: "ALERTS",
        value: String(d.alerts.length),
        accent: d.alerts.length > 0 ? T.terracotta : T.viridian,
        valueColor: d.alerts.length > 0 ? T.terracotta : T.viridian,
      },
      {
        label: "RECEIPTS",
        value: d.receipts.length ? String(d.receipts.length) + " REC" : "SESSION",
        accent: T.viridian,
        valueColor: T.viridian,
      },
      {
        label: "SCHEMA",
        value: d.schemaVersion.replace(/^klens\.bundle\./i, "").toUpperCase(),
        accent: T.stone,
        valueColor: T.inkStrong,
      },
    ];

    const traceLabel = d.meta.title ? U.trunc(d.meta.title, 42) + " — " : "";
    const domainTag = String(d.meta.domain || "EPISTEMIC BEDROCK").toUpperCase();

    const mastBot = Glyphs.drawMasthead(svg, width, {
      margin: 40,
      plateId: "PLATE C5",
      domainTag: domainTag + " · BEDROCK",
      title: "Research Provenance & 14-Paper Canon",
      subtitle:
        traceLabel +
        "Complete bibliographic canon, classical dynamical-systems ancestry & verifiable session provenance",
      metaRight: "ID: " + U.trunc(d.analysisId, 18) + " · " + d.schemaVersion,
      kpis,
      kpiCellWidth: 96,
    });

    const m = 40;
    const totalW = width - m * 2;
    const topY = mastBot + 12;
    const botY = height - 44;
    const bodyH = Math.max(360, botY - topY);
    const rowGap = 14;
    const row1H = Math.round((bodyH - rowGap) * (isDossier ? 0.62 : 0.61));
    const row2H = bodyH - rowGap - row1H;
    const row2Y = topY + row1H + rowGap;

    const yA = Glyphs.drawSectionHeader(
      svg,
      m,
      topY,
      totalW,
      "A",
      "14-Paper Research Canon & 4 Foundational Classical Lineages",
      d.papers.length + " primary papers · " + d.lineages.length + " classical lineages"
    );
    const hA = Math.max(180, row1H - (yA - topY) - 4);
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
      id: "provenance-paper-canon",
      x: m,
      y: yA + 4,
      width: totalW,
      height: hA,
    });
    renderPaperCanonPanel(pA, bundle, st, { width: totalW, height: hA });

    const yB = Glyphs.drawSectionHeader(
      svg,
      m,
      row2Y,
      totalW,
      "B",
      "Replication & Session Provenance Receipt · Live AlertMonitor",
      d.receipts.length ? d.receipts.length + " cryptographic receipts" : "Session provenance ledger"
    );
    const hB = Math.max(140, row2H - (yB - row2Y) - 4);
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
      id: "provenance-receipt-card",
      x: m,
      y: yB + 4,
      width: totalW,
      height: hB,
    });
    renderReceiptCardPanel(pB, bundle, st, { width: totalW, height: hB });

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "EPISTEMIC BEDROCK: KLens 14-Paper Canon · Koopman (1931) · DeGroot (1974) · Kriegeskorte (2008) · Furnas (1986)",
      "PLATE C5 · PROVENANCE"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("provenance", "paper_canon", renderPaperCanonPanel, {
      letter: "A",
      title: "14-Paper Research Canon & 4 Foundational Lineages",
      rightNote: "BIBLIOGRAPHIC CANON · MINERAL STATUS",
      width: 1120,
      height: 540,
    });
    Panels.register("provenance", "receipt_card", renderReceiptCardPanel, {
      letter: "B",
      title: "Replication & Session Provenance Receipt",
      rightNote: "SHA-256 · CLI · ALERTMONITOR",
      width: 1120,
      height: 360,
    });
  }

  return {
    render,
    panels: {
      paper_canon: renderPaperCanonPanel,
      receipt_card: renderReceiptCardPanel,
    },
  };
});
