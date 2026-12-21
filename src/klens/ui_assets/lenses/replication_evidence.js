(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.replication_evidence = mod;
  root.KLensLensReplicationEvidence = mod;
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

  function resolveTone(tone, fallback) {
    const k = String(tone || fallback || "indigo").trim().toLowerCase();
    if (k.includes("virid") || k.includes("pass") || k.includes("emeral") || k.includes("green")) {
      return { name: "viridian", col: T.viridian, soft: T.viridianSoft };
    }
    if (k.includes("terra") || k.includes("fail") || k.includes("falsif") || k.includes("rose") || k.includes("red")) {
      return { name: "terracotta", col: T.terracotta, soft: T.terracottaSoft };
    }
    if (k.includes("ochre") || k.includes("part") || k.includes("guard") || k.includes("amber") || k.includes("warn")) {
      return { name: "ochre", col: T.ochre, soft: T.ochreSoft };
    }
    if (k.includes("auberg") || k.includes("novel") || k.includes("orig") || k.includes("invent") || k.includes("violet")) {
      return { name: "aubergine", col: T.aubergine, soft: T.aubergineSoft };
    }
    if (k.includes("stone") || k.includes("null") || k.includes("chance") || k.includes("gray")) {
      return { name: "stone", col: T.stone, soft: T.stoneSoft };
    }
    if (k.includes("teal")) {
      return { name: "teal", col: T.teal, soft: T.viridianSoft };
    }
    return { name: "indigo", col: T.indigo, soft: T.indigoSoft };
  }

  function resolveVerdictSpec(rawVerdict) {
    const v = String(rawVerdict || "PARTIAL").trim().toUpperCase();
    if (v.includes("FALSIF") || v === "FAIL" || v === "FAILED" || v.includes("REFUT")) {
      return {
        raw: v,
        stamp: "HONEST FALSIFICATION",
        tone: resolveTone("terracotta"),
      };
    }
    if (v.includes("ORIGINAL") || v.includes("INVENT") || v.includes("NOVEL")) {
      return {
        raw: v,
        stamp: "KLENS ORIGINAL NOVELTY",
        tone: resolveTone("aubergine"),
      };
    }
    if (v.includes("PASS") || v.includes("VERIF")) {
      return {
        raw: v,
        stamp: "VERIFIED PASS",
        tone: resolveTone("viridian"),
      };
    }
    return {
      raw: v,
      stamp: "PARTIAL · GUARDED",
      tone: resolveTone("ochre"),
    };
  }

  function resolveStatusBadge(rawStatus) {
    const s = String(rawStatus || "PARTIAL").trim().toUpperCase();
    if (s.includes("PASS") || s.includes("VERIF")) {
      return { label: "PASS", tone: resolveTone("viridian") };
    }
    if (s.includes("FAIL") || s.includes("FALSIF") || s.includes("BREACH")) {
      return { label: "FAIL", tone: resolveTone("terracotta") };
    }
    if (s.includes("NOVEL") || s.includes("ORIG")) {
      return { label: "NOVEL", tone: resolveTone("aubergine") };
    }
    if (s.includes("NULL") || s.includes("CHANCE")) {
      return { label: "NULL", tone: resolveTone("stone") };
    }
    return { label: "PARTIAL", tone: resolveTone("ochre") };
  }

  function formatMetricValue(val, fmt) {
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const f = String(fmt || "dec2").trim().toLowerCase();
    if (f === "pct") {
      const pct = n * 100;
      const fixed2 = pct.toFixed(2);
      if (fixed2.endsWith("0")) return fixed2.slice(0, -1) + "%";
      return fixed2 + "%";
    }
    if (f === "ratio") {
      const r = U.fmt(n, 2);
      return (r.endsWith("0") && r.includes(".") ? r.slice(0, -1) : r) + "×";
    }
    if (f === "dec3" || f === "auroc") {
      return U.fmt(n, 3);
    }
    return U.fmt(n, 2);
  }

  function buildFallbackEvidence(bundle) {
    const b = bundle || {};
    const meta = b.meta && typeof b.meta === "object" ? b.meta : {};
    const prov = b.provenance && typeof b.provenance === "object" ? b.provenance : {};
    const summary = meta.summary && typeof meta.summary === "object" ? meta.summary : {};
    const rounds = Array.isArray(b.rounds) ? b.rounds : [];
    const speakers = Array.isArray(b.speakers) ? b.speakers : [];
    const lenses = b.lenses && typeof b.lenses === "object" ? b.lenses : {};
    const conf = lenses.conformal && typeof lenses.conformal === "object" ? lenses.conformal : {};
    const enc = meta.encoder && typeof meta.encoder === "object" ? meta.encoder : {};
    const encName = enc.backbone
      ? String(enc.backbone).toUpperCase()
      : String(enc.mode || meta.encoder_mode || "TF-IDF").toUpperCase();

    const rawRec =
      b.replication_receipts ||
      (b.bedrock && b.bedrock.replication_receipts) ||
      prov.replication_receipts ||
      null;
    const receipts = Array.isArray(rawRec) ? rawRec.filter((r) => r && typeof r === "object") : rawRec && typeof rawRec === "object" ? [rawRec] : [];

    const papers = Array.isArray(prov.applicable_papers) ? prov.applicable_papers : [];
    const nRounds = rounds.length || U.safeNum(summary.n_rounds, 0);
    const nSpeakers = speakers.length || U.safeNum(summary.n_speakers, 0);

    let verdict = "PARTIAL";
    let passedTotal = 0;
    let checksTotal = 0;
    for (let i = 0; i < receipts.length; i++) {
      passedTotal += U.safeNum(receipts[i].passed_checks != null ? receipts[i].passed_checks : receipts[i].passed, 0);
      checksTotal += U.safeNum(receipts[i].total_checks != null ? receipts[i].total_checks : receipts[i].total, 0);
    }
    if (receipts.length && checksTotal > 0) {
      verdict = passedTotal >= checksTotal ? "PASS" : "PARTIAL";
    }

    const traceTitle = meta.title ? String(meta.title) : "Single-Session Deliberation Trace";
    const paperIds = papers.slice(0, 4).map((p) => String(p.id || "")).filter(Boolean);

    const kpis = [
      { label: "ROUNDS", value: String(nRounds), tone: "indigo" },
      { label: "VOICES", value: String(nSpeakers), tone: "indigo" },
      {
        label: "RECEIPTS",
        value: receipts.length ? passedTotal + "/" + Math.max(passedTotal, checksTotal) : "SESSION",
        tone: receipts.length && passedTotal >= checksTotal ? "viridian" : "ochre",
      },
      { label: "VERDICT", value: verdict, tone: verdict === "PASS" ? "viridian" : "ochre" },
    ];

    const comparisons = [];
    if (receipts.length && checksTotal > 0) {
      comparisons.push({
        label: "Deterministic Replication Gate Pass Rate",
        baseline_label: "Chance / Unchecked",
        baseline_val: 0.5,
        klens_label: "Verified Receipts",
        klens_val: passedTotal / Math.max(1, checksTotal),
        target_val: 1.0,
        target_label: "100% Gate",
        min_val: 0,
        max_val: 1,
        fmt: "pct",
        verdict: passedTotal >= checksTotal ? "PASS" : "PARTIAL",
        note: receipts.length + " embedded receipt(s)",
      });
    }
    if (conf.coverage != null && Number.isFinite(Number(conf.coverage))) {
      comparisons.push({
        label: "Conformal Envelope Coverage",
        baseline_label: "Uncalibrated",
        baseline_val: 0.07,
        klens_label: "Session CP",
        klens_val: U.clamp(Number(conf.coverage), 0, 1),
        target_val: 0.9,
        target_label: "90% Nominal",
        min_val: 0,
        max_val: 1,
        fmt: "pct",
        verdict: Number(conf.coverage) >= 0.85 ? "PASS" : "PARTIAL",
        note: conf.exchangeable === true ? "exchangeable" : "rolling guard",
      });
    }
    if (!comparisons.length) {
      comparisons.push({
        label: "Session Provenance & Instrument Readiness",
        baseline_label: "Minimal Trace",
        baseline_val: 0.25,
        klens_label: "Active Bundle",
        klens_val: papers.length ? 0.75 : 0.5,
        target_val: 0.9,
        target_label: "Corpus Proof",
        min_val: 0,
        max_val: 1,
        fmt: "pct",
        verdict: "PARTIAL",
        note: "T=" + nRounds + " · N=" + nSpeakers + " · " + encName,
      });
    }

    const cohorts = [];
    for (let i = 0; i < receipts.length && cohorts.length < 7; i++) {
      const r = receipts[i];
      const p = U.safeNum(r.passed_checks != null ? r.passed_checks : r.passed, 0);
      const t = U.safeNum(r.total_checks != null ? r.total_checks : r.total, p);
      const frac = t > 0 ? U.clamp(p / t, 0, 1) : r.ok ? 1 : 0.5;
      cohorts.push({
        cohort: String(r.id || r.paper_id || "Receipt " + (i + 1)),
        n: String(t || 1) + " checks",
        metric: p + "/" + Math.max(p, t) + " ok",
        delta: String(r.mode || "fast").toUpperCase(),
        status: r.ok !== false && p >= t ? "PASS" : "PARTIAL",
        bar_frac: frac,
      });
    }
    if (!cohorts.length) {
      cohorts.push({
        cohort: U.trunc(traceTitle, 26),
        n: "T=" + nRounds + ", N=" + nSpeakers,
        metric: papers.length + " papers",
        delta: encName,
        status: "PARTIAL",
        bar_frac: nRounds >= 5 ? 0.72 : 0.45,
      });
    }

    return {
      paper_id: paperIds[0] || String(b.analysis_id || "SESSION"),
      paper_citation: papers.length
        ? "Provenance Canon (" + papers.length + " linked papers)"
        : "KLens Session Provenance Fallback",
      title: traceTitle + " — Replication Evidence",
      verdict,
      verdict_summary: receipts.length
        ? "Derived from " + receipts.length + " embedded deterministic receipt(s) and session provenance metadata."
        : "Single-session fallback constructed from bundle.meta and bundle.provenance; supply bundle.replication_evidence for corpus-scale proof.",
      corpora_summary: "Session T=" + nRounds + " rounds · N=" + nSpeakers + " speakers · Encoder " + encName,
      paper_scope: paperIds.length
        ? "Linked primary canon (" + paperIds.join(", ") + "): spectral, conformal, stance, and congruence formulations."
        : "Source methodologies from the KLens 14-paper provenance canon applied to this deliberation trace.",
      klens_beyond:
        "KLens instruments runtime exchangeability guards, mask-null ceilings, counterfactual stability audits, and cryptographic provenance receipts.",
      kpis,
      comparisons,
      cohorts,
      epistemic_note:
        "Single-session provenance fallback active. Cross-corpus statistical verification requires bundle.replication_evidence populated from benchmark runs.",
    };
  }

  function extractContext(bundle) {
    const b = bundle || {};
    const raw =
      (b.replication_evidence && typeof b.replication_evidence === "object"
        ? b.replication_evidence
        : null) ||
      (b.bedrock &&
      b.bedrock.replication_evidence &&
      typeof b.bedrock.replication_evidence === "object"
        ? b.bedrock.replication_evidence
        : null);

    const fb = buildFallbackEvidence(b);
    const src = raw || fb;

    const verdictSpec = resolveVerdictSpec(src.verdict || fb.verdict);
    const rawKpis = Array.isArray(src.kpis) && src.kpis.length ? src.kpis : fb.kpis;
    const kpis = rawKpis.slice(0, 5).map((k) => {
      const tone = resolveTone(k && k.tone, verdictSpec.tone.name);
      return {
        label: String((k && k.label) || "METRIC").toUpperCase(),
        value: String(k && k.value != null ? k.value : "—"),
        accent: tone.col,
        valueColor: tone.col,
      };
    });

    const rawComps =
      Array.isArray(src.comparisons) && src.comparisons.length ? src.comparisons : fb.comparisons;
    const comparisons = rawComps.slice(0, 6).map((c) => {
      const item = c || {};
      const fmt = String(item.fmt || "dec2").toLowerCase();
      const baseVal =
        item.baseline_val != null && Number.isFinite(Number(item.baseline_val))
          ? Number(item.baseline_val)
          : null;
      const klensVal =
        item.klens_val != null && Number.isFinite(Number(item.klens_val))
          ? Number(item.klens_val)
          : null;
      const targetVal =
        item.target_val != null && Number.isFinite(Number(item.target_val))
          ? Number(item.target_val)
          : null;
      const finiteVals = [baseVal, klensVal, targetVal].filter((v) => v != null);
      let minVal =
        item.min_val != null && Number.isFinite(Number(item.min_val))
          ? Number(item.min_val)
          : finiteVals.length
            ? Math.min(0, Math.min.apply(null, finiteVals))
            : 0;
      let maxVal =
        item.max_val != null && Number.isFinite(Number(item.max_val))
          ? Number(item.max_val)
          : finiteVals.length
            ? fmt === "pct" || fmt === "auroc" || fmt === "dec3"
              ? Math.max(1, Math.max.apply(null, finiteVals))
              : Math.max.apply(null, finiteVals) * 1.15
            : 1;
      for (let i = 0; i < finiteVals.length; i++) {
        if (finiteVals[i] < minVal) minVal = finiteVals[i];
        if (finiteVals[i] > maxVal) maxVal = finiteVals[i];
      }
      if (maxVal <= minVal) maxVal = minVal + 1;
      const badge = resolveStatusBadge(item.verdict || src.verdict || "PARTIAL");
      return {
        label: String(item.label || "Metric Comparison"),
        baselineLabel: String(item.baseline_label || "Baseline"),
        baselineVal: baseVal,
        klensLabel: String(item.klens_label || "KLens"),
        klensVal,
        targetVal,
        targetLabel: item.target_label != null ? String(item.target_label) : "",
        minVal,
        maxVal,
        fmt,
        badge,
        note: String(item.note || ""),
      };
    });

    const rawCohorts =
      Array.isArray(src.cohorts) && src.cohorts.length ? src.cohorts : fb.cohorts;
    const cohorts = rawCohorts.slice(0, 7).map((ch) => {
      const item = ch || {};
      const badge = resolveStatusBadge(item.status || src.verdict || "PARTIAL");
      const rawFrac = item.bar_frac != null ? Number(item.bar_frac) : 0.5;
      return {
        cohort: String(item.cohort || "Cohort"),
        n: String(item.n != null ? item.n : "—"),
        metric: String(item.metric != null ? item.metric : "—"),
        delta: String(item.delta != null ? item.delta : ""),
        badge,
        barFrac: U.clamp(Number.isFinite(rawFrac) ? rawFrac : 0.5, 0, 1),
      };
    });

    return {
      paperId: String(src.paper_id || fb.paper_id),
      paperCitation: String(src.paper_citation || fb.paper_citation),
      title: String(src.title || fb.title),
      verdictSpec,
      verdictSummary: String(src.verdict_summary || fb.verdict_summary),
      corporaSummary: String(src.corpora_summary || fb.corpora_summary),
      paperScope: String(src.paper_scope || fb.paper_scope),
      klensBeyond: String(src.klens_beyond || fb.klens_beyond),
      kpis,
      comparisons,
      cohorts,
      epistemicNote: String(src.epistemic_note || fb.epistemic_note),
    };
  }

  function drawDiamond(parent, cx, cy, r, attrs) {
    const x = U.safeNum(cx, 0);
    const y = U.safeNum(cy, 0);
    const rad = Math.max(2, U.safeNum(r, 4.5));
    const pts = [
      U.r2(x) + "," + U.r2(y - rad),
      U.r2(x + rad) + "," + U.r2(y),
      U.r2(x) + "," + U.r2(y + rad),
      U.r2(x - rad) + "," + U.r2(y),
    ].join(" ");
    return el(parent, "polygon", Object.assign({ points: pts }, attrs || {}));
  }

  function renderScorecardPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(360, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(220, U.safeNum(cfg.height, panel.rect.height));
    const d = cfg.prepared || extractContext(bundle);
    const inBroadsheet = Boolean(cfg.inBroadsheet);
    const padX = inBroadsheet ? 4 : 14;
    const innerW = Math.max(300, w - padX * 2);

    panel.clearInk();
    panel.pruneEntities([]);

    const vs = d.verdictSpec;
    const stampTxt = vs.stamp;
    const stampFs = w >= 520 ? 8.6 : 7.8;
    const stampW = Math.min(innerW * 0.42, Math.max(134, U.approxTextWidth(stampTxt, stampFs, true) + 22));
    const summaryAvailW = Math.max(140, innerW - stampW - 14);
    const summaryFs = h >= 440 ? 10.2 : 9.4;
    const summaryLines = U.wrapText(d.verdictSummary, summaryAvailW * 0.92, summaryFs, 3, false);
    const bannerH = Math.max(46, 16 + Math.max(1, summaryLines.length) * (summaryFs + 4.2));
    const legendY = bannerH + 14;
    const chartTop = legendY + 14;
    const nRows = Math.max(1, d.comparisons.length);
    const availRowsH = Math.max(100, h - chartTop - 6);
    const rowH = Math.min(76, Math.max(44, availRowsH / nRows));

    panel.mountFrame(
      "r1-scorecard:" + U.r2(w) + "x" + U.r2(h) + ":" + vs.raw + ":" + nRows + ":" + T.name,
      (frame) => {
        el(frame, "rect", {
          x: U.r2(padX),
          y: 4,
          width: U.r2(innerW),
          height: U.r2(bannerH),
          fill: vs.tone.soft,
          "fill-opacity": 0.45,
          stroke: vs.tone.col,
          "stroke-opacity": 0.38,
          "stroke-width": 0.75,
        });
        el(frame, "rect", {
          x: U.r2(padX),
          y: 4,
          width: 3.5,
          height: U.r2(bannerH),
          fill: vs.tone.col,
        });

        const legX0 = padX;
        drawDiamond(frame, legX0 + 5, legendY, 4.2, {
          fill: T.paper,
          stroke: T.stone,
          "stroke-width": 1.6,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(legX0 + 14),
            y: U.r2(legendY + 3),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.1,
          },
          "Baseline / Published"
        );
        const legX1 = legX0 + 132;
        el(frame, "rect", {
          x: U.r2(legX1),
          y: U.r2(legendY - 3.5),
          width: 12,
          height: 6.5,
          rx: 1,
          fill: T.indigo,
          "fill-opacity": 0.85,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(legX1 + 17),
            y: U.r2(legendY + 3),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.1,
          },
          "KLens Measured"
        );
        const legX2 = legX1 + 114;
        el(frame, "line", {
          x1: U.r2(legX2),
          y1: U.r2(legendY - 5),
          x2: U.r2(legX2),
          y2: U.r2(legendY + 5),
          stroke: T.inkStrong,
          "stroke-width": 1.3,
          "stroke-dasharray": "2.2 1.8",
        });
        el(
          frame,
          "text",
          {
            x: U.r2(legX2 + 7),
            y: U.r2(legendY + 3),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.1,
          },
          "Target / Null Line"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(padX + innerW),
            y: U.r2(legendY + 3),
            "text-anchor": "end",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.0,
          },
          d.comparisons.length + " EVIDENCE TRACKS"
        );
      }
    );

    panel.appendInk("r1-scorecard-ink", (ink) => {
      const stampH = Math.min(28, bannerH - 12);
      const stampY = 4 + (bannerH - stampH) / 2;
      const stampX = padX + 10;
      el(ink, "rect", {
        x: U.r2(stampX),
        y: U.r2(stampY),
        width: U.r2(stampW - 6),
        height: U.r2(stampH),
        rx: 1.8,
        fill: T.strata,
        stroke: vs.tone.col,
        "stroke-width": 1.25,
      });
      el(
        ink,
        "text",
        {
          x: U.r2(stampX + (stampW - 6) / 2),
          y: U.r2(stampY + stampH / 2),
          dy: "0.34em",
          "text-anchor": "middle",
          fill: vs.tone.col,
          "font-family": T.fontMono,
          "font-size": U.r2(stampFs),
          "font-weight": 700,
          "letter-spacing": "0.06em",
        },
        U.trunc(stampTxt, Math.floor((stampW - 14) / 5.1))
      );

      const sumX = padX + stampW + 12;
      const sumBlockH = summaryLines.length * (summaryFs + 4.2);
      const sumStartY = 4 + Math.max(12, (bannerH - sumBlockH) / 2 + summaryFs * 0.85);
      for (let i = 0; i < summaryLines.length; i++) {
        el(
          ink,
          "text",
          {
            x: U.r2(sumX),
            y: U.r2(sumStartY + i * (summaryFs + 4.2)),
            fill: T.inkStrong,
            "font-family": T.fontSerif,
            "font-style": "italic",
            "font-size": U.r2(summaryFs),
          },
          summaryLines[i]
        );
      }

      const readoutW = Math.min(182, Math.max(138, innerW * 0.29));
      const xTrack = padX + 4;
      const trackW = Math.max(120, innerW - readoutW - 14);
      const xRead = xTrack + trackW + 10;

      for (let i = 0; i < d.comparisons.length; i++) {
        const c = d.comparisons[i];
        const ry = chartTop + i * rowH;
        const badgeCol = c.badge.tone.col;
        const badgeSoft = c.badge.tone.soft;

        el(ink, "line", {
          x1: U.r2(padX),
          y1: U.r2(ry),
          x2: U.r2(padX + innerW),
          y2: U.r2(ry),
          stroke: i === 0 ? T.rule : T.ruleSoft,
          "stroke-width": i === 0 ? 0.8 : 0.6,
        });

        const badgeW = 48;
        const badgeX = padX + innerW - badgeW;
        const hdrY = ry + 13;

        el(ink, "rect", {
          x: U.r2(badgeX),
          y: U.r2(hdrY - 9.5),
          width: badgeW,
          height: 13.5,
          rx: 1.2,
          fill: badgeSoft,
          stroke: badgeCol,
          "stroke-width": 0.65,
        });
        el(
          ink,
          "text",
          {
            x: U.r2(badgeX + badgeW / 2),
            y: U.r2(hdrY - 2.6),
            dy: "0.34em",
            "text-anchor": "middle",
            fill: badgeCol,
            "font-family": T.fontMono,
            "font-size": 6.6,
            "font-weight": 700,
          },
          c.badge.label
        );

        const noteMaxW = c.note ? Math.min(innerW * 0.36, U.approxTextWidth(c.note, 7.0, true) + 6) : 0;
        if (c.note && noteMaxW > 18) {
          el(
            ink,
            "text",
            {
              x: U.r2(badgeX - 7),
              y: U.r2(hdrY),
              "text-anchor": "end",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.0,
            },
            U.trunc(c.note, Math.floor(noteMaxW / 4.4))
          );
        }

        const lblAvail = Math.max(90, badgeX - noteMaxW - padX - 16);
        el(
          ink,
          "text",
          {
            x: U.r2(padX),
            y: U.r2(hdrY),
            fill: T.inkStrong,
            "font-family": T.fontSans,
            "font-size": rowH >= 56 ? 9.1 : 8.4,
            "font-weight": 700,
          },
          U.trunc(c.label, Math.floor(lblAvail / 5.1))
        );

        const trackMidY = ry + 21 + (rowH - 25) * 0.43;
        const railH = 9;
        el(ink, "rect", {
          x: U.r2(xTrack),
          y: U.r2(trackMidY - railH / 2),
          width: U.r2(trackW),
          height: railH,
          rx: 1.5,
          fill: T.panelAlt,
          stroke: T.rule,
          "stroke-width": 0.6,
        });

        const normPos = (val) => {
          const frac = (val - c.minVal) / (c.maxVal - c.minVal);
          return xTrack + U.clamp(frac, 0, 1) * trackW;
        };

        const xBase = c.baselineVal != null ? normPos(c.baselineVal) : null;
        const xKlens = c.klensVal != null ? normPos(c.klensVal) : null;
        const xTarget = c.targetVal != null ? normPos(c.targetVal) : null;

        if (xKlens != null) {
          const barW = Math.max(3, xKlens - xTrack);
          el(ink, "rect", {
            x: U.r2(xTrack),
            y: U.r2(trackMidY - 3.5),
            width: U.r2(barW),
            height: 7,
            rx: 1,
            fill: badgeCol,
            "fill-opacity": 0.84,
          });
        }

        if (xBase != null && xKlens != null && Math.abs(xBase - xKlens) > 4) {
          el(ink, "line", {
            x1: U.r2(Math.min(xBase, xKlens)),
            y1: U.r2(trackMidY),
            x2: U.r2(Math.max(xBase, xKlens)),
            y2: U.r2(trackMidY),
            stroke: T.inkStrong,
            "stroke-opacity": 0.35,
            "stroke-width": 1.1,
          });
        }

        if (xTarget != null) {
          el(ink, "line", {
            x1: U.r2(xTarget),
            y1: U.r2(trackMidY - 9.5),
            x2: U.r2(xTarget),
            y2: U.r2(trackMidY + 9.5),
            stroke: T.inkStrong,
            "stroke-width": 1.35,
            "stroke-dasharray": "2.4 1.8",
          });
          if (c.targetLabel && rowH >= 50) {
            const tTxt = U.trunc(c.targetLabel, 20);
            const tHalf = U.approxTextWidth(tTxt, 6.7, true) / 2;
            const tx = U.clamp(xTarget, xTrack + tHalf + 2, xTrack + trackW - tHalf - 2);
            el(
              ink,
              "text",
              {
                x: U.r2(tx),
                y: U.r2(trackMidY + 17.5),
                "text-anchor": "middle",
                fill: T.inkMuted,
                "font-family": T.fontMono,
                "font-size": 6.7,
                "font-weight": 600,
              },
              tTxt
            );
          }
        }

        if (xKlens != null) {
          el(ink, "circle", {
            cx: U.r2(xKlens),
            cy: U.r2(trackMidY),
            r: 3.4,
            fill: badgeCol,
            stroke: T.paper,
            "stroke-width": 1.0,
          });
        }

        if (xBase != null) {
          drawDiamond(ink, xBase, trackMidY, 4.8, {
            fill: T.paper,
            stroke: T.stone,
            "stroke-width": 1.75,
          });
        }

        const kStr = formatMetricValue(c.klensVal, c.fmt);
        const bStr = formatMetricValue(c.baselineVal, c.fmt);
        const kLblW = Math.max(44, readoutW - 56);
        el(
          ink,
          "text",
          {
            x: U.r2(xRead),
            y: U.r2(trackMidY - 2),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 6.9,
          },
          U.trunc(c.klensLabel, Math.floor(kLblW / 4.3))
        );
        el(
          ink,
          "text",
          {
            x: U.r2(padX + innerW),
            y: U.r2(trackMidY - 2),
            "text-anchor": "end",
            fill: badgeCol,
            "font-family": T.fontMono,
            "font-size": 8.6,
            "font-weight": 700,
          },
          kStr
        );

        el(
          ink,
          "text",
          {
            x: U.r2(xRead),
            y: U.r2(trackMidY + 10.5),
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 6.8,
          },
          U.trunc(c.baselineLabel, Math.floor(kLblW / 4.3))
        );
        el(
          ink,
          "text",
          {
            x: U.r2(padX + innerW),
            y: U.r2(trackMidY + 10.5),
            "text-anchor": "end",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.6,
            "font-weight": 600,
          },
          bStr
        );
      }
    });
  }

  function renderCohortBarsPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(320, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(200, U.safeNum(cfg.height, panel.rect.height));
    const d = cfg.prepared || extractContext(bundle);
    const inBroadsheet = Boolean(cfg.inBroadsheet);
    const padX = inBroadsheet ? 4 : 14;
    const innerW = Math.max(280, w - padX * 2);

    panel.clearInk();
    panel.pruneEntities([]);

    const badgeW = 52;
    const nW = Math.min(68, Math.max(46, Math.round(innerW * 0.125)));
    const metricW = Math.min(134, Math.max(92, Math.round(innerW * 0.22)));
    const barColW = Math.min(150, Math.max(58, Math.round(innerW * 0.19)));
    const colPad = 7;
    const cohortW = Math.max(82, innerW - badgeW - nW - metricW - barColW - colPad * 4);

    const xCohort = padX;
    const xN = xCohort + cohortW + colPad;
    const xBar = xN + nW + colPad;
    const xMetric = xBar + barColW + colPad;
    const xBadge = padX + innerW - badgeW;

    const hdrY = 12;
    const startY = 22;
    const rows = d.cohorts;
    const availH = Math.max(90, h - startY - 6);
    const rowH = Math.min(68, Math.max(36, availH / Math.max(1, rows.length)));

    panel.mountFrame(
      "r1-cohorts:" + U.r2(w) + "x" + U.r2(h) + ":" + rows.length + ":" + T.name,
      (frame) => {
        const hdrs = [
          { x: xCohort, anchor: "start", lbl: "COHORT / BENCHMARK" },
          { x: xN, anchor: "start", lbl: "N" },
          { x: xBar, anchor: "start", lbl: "MAGNITUDE" },
          { x: xMetric + metricW, anchor: "end", lbl: "OBSERVED · DELTA" },
          { x: xBadge + badgeW / 2, anchor: "middle", lbl: "STATUS" },
        ];
        for (let i = 0; i < hdrs.length; i++) {
          el(
            frame,
            "text",
            {
              x: U.r2(hdrs[i].x),
              y: U.r2(hdrY),
              "text-anchor": hdrs[i].anchor,
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 6.9,
              "font-weight": 700,
              "letter-spacing": "0.07em",
            },
            hdrs[i].lbl
          );
        }
        el(frame, "line", {
          x1: U.r2(padX),
          y1: U.r2(startY - 3),
          x2: U.r2(padX + innerW),
          y2: U.r2(startY - 3),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.35,
          "stroke-width": 0.85,
        });
      }
    );

    panel.appendInk("r1-cohorts-ink", (ink) => {
      for (let i = 0; i < rows.length; i++) {
        const r = rows[i];
        const ry = startY + i * rowH;
        const midY = ry + rowH * 0.5;
        const col = r.badge.tone.col;
        const soft = r.badge.tone.soft;

        if (i > 0) {
          el(ink, "line", {
            x1: U.r2(padX),
            y1: U.r2(ry),
            x2: U.r2(padX + innerW),
            y2: U.r2(ry),
            stroke: T.ruleSoft,
            "stroke-width": 0.6,
          });
        }

        const cFs = rowH >= 48 ? 8.4 : 7.8;
        const cLines = U.wrapText(r.cohort, cohortW * 0.94, cFs, rowH >= 44 ? 2 : 1, false);
        const cBlockH = cLines.length * (cFs + 3);
        const cStartY = midY - cBlockH / 2 + cFs * 0.82;
        for (let li = 0; li < cLines.length; li++) {
          el(
            ink,
            "text",
            {
              x: U.r2(xCohort),
              y: U.r2(cStartY + li * (cFs + 3)),
              fill: T.inkStrong,
              "font-family": T.fontSans,
              "font-size": U.r2(cFs),
              "font-weight": 600,
            },
            cLines[li]
          );
        }

        el(
          ink,
          "text",
          {
            x: U.r2(xN),
            y: U.r2(midY),
            dy: "0.34em",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.3,
          },
          U.trunc(r.n, Math.floor(nW / 4.5))
        );

        const barH = 7;
        el(ink, "rect", {
          x: U.r2(xBar),
          y: U.r2(midY - barH / 2),
          width: U.r2(barColW),
          height: barH,
          rx: 1,
          fill: T.panelAlt,
          stroke: T.rule,
          "stroke-width": 0.55,
        });
        el(ink, "rect", {
          x: U.r2(xBar),
          y: U.r2(midY - barH / 2),
          width: U.r2(Math.max(2, barColW * r.barFrac)),
          height: barH,
          rx: 1,
          fill: col,
          "fill-opacity": 0.85,
        });

        const hasDelta = Boolean(r.delta);
        const mY = hasDelta ? midY - 4.5 : midY;
        el(
          ink,
          "text",
          {
            x: U.r2(xMetric + metricW),
            y: U.r2(mY),
            dy: hasDelta ? null : "0.34em",
            "text-anchor": "end",
            fill: T.inkStrong,
            "font-family": T.fontMono,
            "font-size": 8.0,
            "font-weight": 700,
          },
          U.trunc(r.metric, Math.floor(metricW / 4.9))
        );
        if (hasDelta) {
          el(
            ink,
            "text",
            {
              x: U.r2(xMetric + metricW),
              y: U.r2(midY + 9.5),
              "text-anchor": "end",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 6.9,
            },
            U.trunc(r.delta, Math.floor(metricW / 4.3))
          );
        }

        const bh = 16;
        el(ink, "rect", {
          x: U.r2(xBadge),
          y: U.r2(midY - bh / 2),
          width: badgeW,
          height: bh,
          rx: 1.4,
          fill: soft,
          stroke: col,
          "stroke-width": 0.65,
        });
        el(
          ink,
          "text",
          {
            x: U.r2(xBadge + badgeW / 2),
            y: U.r2(midY),
            dy: "0.34em",
            "text-anchor": "middle",
            fill: col,
            "font-family": T.fontMono,
            "font-size": 6.7,
            "font-weight": 700,
          },
          r.badge.label
        );
      }
    });
  }

  function renderCreditBoundaryPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(460, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(180, U.safeNum(cfg.height, panel.rect.height));
    const d = cfg.prepared || extractContext(bundle);
    const inBroadsheet = Boolean(cfg.inBroadsheet);
    const padX = inBroadsheet ? 4 : 14;
    const topPad = inBroadsheet ? 4 : 10;
    const botPad = inBroadsheet ? 2 : 10;
    const innerW = Math.max(400, w - padX * 2);

    panel.clearInk();
    panel.pruneEntities([]);

    const noteFs = h >= 260 ? 8.6 : 8.0;
    const noteLines = U.wrapText(d.epistemicNote, (innerW - 26) * 0.92, noteFs, 3, false);
    const noteH = Math.max(44, 24 + Math.max(1, noteLines.length) * (noteFs + 3.8));
    const noteY = h - noteH - botPad;

    const colGap = 28;
    const colW = (innerW - colGap) / 2;
    const leftX = padX;
    const rightX = padX + colW + colGap;
    const divX = padX + colW + colGap / 2;
    const colsBottom = noteY - 12;

    panel.mountFrame(
      "r1-credit:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name,
      (frame) => {
        el(frame, "rect", {
          x: U.r2(leftX),
          y: U.r2(topPad),
          width: U.r2(colW),
          height: 2.2,
          fill: T.indigo,
        });
        el(frame, "rect", {
          x: U.r2(rightX),
          y: U.r2(topPad),
          width: U.r2(colW),
          height: 2.2,
          fill: T.aubergine,
        });
        el(frame, "line", {
          x1: U.r2(divX),
          y1: U.r2(topPad),
          x2: U.r2(divX),
          y2: U.r2(colsBottom),
          stroke: T.rule,
          "stroke-width": 0.75,
        });

        el(frame, "rect", {
          x: U.r2(padX),
          y: U.r2(noteY),
          width: U.r2(innerW),
          height: U.r2(noteH),
          fill: T.ochreSoft,
          "fill-opacity": 0.56,
          stroke: T.ochre,
          "stroke-opacity": 0.42,
          "stroke-width": 0.7,
        });
        el(frame, "rect", {
          x: U.r2(padX),
          y: U.r2(noteY),
          width: 3.5,
          height: U.r2(noteH),
          fill: T.ochre,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(padX + 12),
            y: U.r2(noteY + 14),
            fill: T.ochre,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 700,
            "letter-spacing": "0.09em",
          },
          "EPISTEMIC BOUNDARY NOTE"
        );
      }
    );

    panel.appendInk("r1-credit-ink", (ink) => {
      el(
        ink,
        "text",
        {
          x: U.r2(leftX),
          y: U.r2(topPad + 15),
          fill: T.indigo,
          "font-family": T.fontMono,
          "font-size": 7.6,
          "font-weight": 700,
          "letter-spacing": "0.07em",
        },
        U.trunc("SOURCE PAPER SCOPE — WHAT THE ORIGINAL PAPER ACTUALLY DID", Math.floor(colW / 4.7))
      );
      el(
        ink,
        "text",
        {
          x: U.r2(leftX),
          y: U.r2(topPad + 29),
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.2,
        },
        U.trunc(d.paperCitation + (d.paperId ? " · ID " + d.paperId : ""), Math.floor(colW / 4.5))
      );

      el(
        ink,
        "text",
        {
          x: U.r2(rightX),
          y: U.r2(topPad + 15),
          fill: T.aubergine,
          "font-family": T.fontMono,
          "font-size": 7.6,
          "font-weight": 700,
          "letter-spacing": "0.07em",
        },
        U.trunc("KLENS EXTENSION — WHAT WE BUILT BEYOND THE PAPER", Math.floor(colW / 4.7))
      );
      el(
        ink,
        "text",
        {
          x: U.r2(rightX),
          y: U.r2(topPad + 29),
          fill: T.viridian,
          "font-family": T.fontMono,
          "font-size": 7.2,
          "font-weight": 600,
        },
        "ORIGINAL INSTRUMENTATION & CREDIT SEPARATION"
      );

      const proseTop = topPad + 46;
      const proseAvailH = Math.max(48, colsBottom - proseTop - 4);
      const proseFs = h >= 240 ? 10.2 : 9.2;
      const lineStep = proseFs + 5.2;
      const maxLines = Math.max(3, Math.floor(proseAvailH / lineStep));

      const leftLines = U.wrapText(d.paperScope, colW * 0.91, proseFs, maxLines, false);
      for (let i = 0; i < leftLines.length; i++) {
        el(
          ink,
          "text",
          {
            x: U.r2(leftX),
            y: U.r2(proseTop + i * lineStep),
            fill: T.inkStrong,
            "font-family": T.fontSerif,
            "font-size": U.r2(proseFs),
          },
          leftLines[i]
        );
      }

      const rightLines = U.wrapText(d.klensBeyond, colW * 0.91, proseFs, maxLines, false);
      for (let i = 0; i < rightLines.length; i++) {
        el(
          ink,
          "text",
          {
            x: U.r2(rightX),
            y: U.r2(proseTop + i * lineStep),
            fill: T.inkStrong,
            "font-family": T.fontSerif,
            "font-size": U.r2(proseFs),
          },
          rightLines[i]
        );
      }

      for (let i = 0; i < noteLines.length; i++) {
        el(
          ink,
          "text",
          {
            x: U.r2(padX + 12),
            y: U.r2(noteY + 28 + i * (noteFs + 3.8)),
            fill: T.inkStrong,
            "font-family": T.fontSans,
            "font-size": U.r2(noteFs),
          },
          noteLines[i]
        );
      }
    });
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const width = Math.max(680, U.safeNum(cfg.width, 1200));
    const isDossierOpt = String(cfg.density || "").toLowerCase() === "dossier";
    const height = Math.max(600, U.safeNum(cfg.height, isDossierOpt ? 1080 : 760));
    const isDossier = isDossierOpt || height >= 940;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "replication_evidence" });

    const d = extractContext(bundle);

    const mastBot = Glyphs.drawMasthead(svg, width, {
      margin: 40,
      plateId: "PLATE R1",
      domainTag: "EMPIRICAL REPLICATION & CREDIT BOUNDARY",
      title: d.title,
      subtitle:
        (d.paperCitation ? d.paperCitation + "  ·  " : "") + d.corporaSummary,
      metaRight: "REF: " + U.trunc(d.paperId, 20),
      kpis: d.kpis,
      kpiCellWidth: d.kpis.length >= 5 ? 92 : 102,
    });

    const m = 40;
    const totalW = width - m * 2;
    const topY = mastBot + 14;
    const botY = height - 42;
    const availBodyH = Math.max(360, botY - topY);
    const colGap = 28;
    const leftW = Math.round((totalW - colGap) * 0.54);
    const rightW = totalW - colGap - leftW;
    const leftX = m;
    const rightX = leftX + leftW + colGap;
    const divX = leftX + leftW + colGap / 2;

    const rowGap = 14;
    const topRowH = isDossier ? Math.round((availBodyH - rowGap) * 0.62) : availBodyH;

    el(svg, "line", {
      x1: U.r2(divX),
      y1: U.r2(topY + 6),
      x2: U.r2(divX),
      y2: U.r2(topY + topRowH - 6),
      stroke: T.rule,
      "stroke-width": 0.75,
    });

    const contentTopA = Glyphs.drawSectionHeader(
      svg,
      leftX,
      topY,
      leftW,
      "A",
      "Replication Verdict & Paired Benchmark Scorecard",
      d.verdictSpec.stamp
    );
    const hA = Math.max(200, topY + topRowH - contentTopA);
    const pA = PanelEngine.createLayeredPanel(svg, {
      id: "replication_evidence-scorecard",
      x: leftX,
      y: contentTopA,
      width: leftW,
      height: hA,
    });
    renderScorecardPanel(pA, bundle, st, {
      prepared: d,
      inBroadsheet: true,
      width: leftW,
      height: hA,
    });

    const contentTopB = Glyphs.drawSectionHeader(
      svg,
      rightX,
      topY,
      rightW,
      "B",
      "Per-Cohort Empirical Replication Ledger",
      d.cohorts.length + " evaluated cohorts"
    );
    const hB = Math.max(200, topY + topRowH - contentTopB);
    const pB = PanelEngine.createLayeredPanel(svg, {
      id: "replication_evidence-cohort_bars",
      x: rightX,
      y: contentTopB,
      width: rightW,
      height: hB,
    });
    renderCohortBarsPanel(pB, bundle, st, {
      prepared: d,
      inBroadsheet: true,
      width: rightW,
      height: hB,
    });

    if (isDossier) {
      const stripY = topY + topRowH + rowGap;
      const contentTopC = Glyphs.drawSectionHeader(
        svg,
        leftX,
        stripY,
        totalW,
        "C",
        "Credit Boundary: Source Paper Scope vs. KLens Extension",
        d.paperCitation
      );
      const hC = Math.max(160, botY - contentTopC);
      const pC = PanelEngine.createLayeredPanel(svg, {
        id: "replication_evidence-credit_boundary",
        x: leftX,
        y: contentTopC,
        width: totalW,
        height: hC,
      });
      renderCreditBoundaryPanel(pC, bundle, st, {
        prepared: d,
        inBroadsheet: true,
        width: totalW,
        height: hC,
      });
    }

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "EMPIRICAL REPLICATION EVIDENCE · " + d.paperCitation + " · " + d.corporaSummary,
      "KLENS ARCHIVAL OBSERVATORY · PLATE R1"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("replication_evidence", "scorecard", renderScorecardPanel, {
      letter: "A",
      title: "Replication Verdict & Paired Benchmark Scorecard",
      rightNote: "EMPIRICAL REPLICATION SCORECARD",
      width: 680,
      height: 520,
    });
    Panels.register("replication_evidence", "cohort_bars", renderCohortBarsPanel, {
      letter: "B",
      title: "Per-Cohort Empirical Replication Ledger",
      rightNote: "CORPUS BREAKDOWN",
      width: 600,
      height: 520,
    });
    Panels.register("replication_evidence", "credit_boundary", renderCreditBoundaryPanel, {
      letter: "C",
      title: "Credit Boundary: Source Paper Scope vs. KLens Extension",
      rightNote: "PROVENANCE & NOVELTY BOUNDARY",
      width: 1120,
      height: 320,
    });
  }

  return {
    render,
    panels: {
      scorecard: renderScorecardPanel,
      cohort_bars: renderCohortBarsPanel,
      credit_boundary: renderCreditBoundaryPanel,
    },
  };
});
