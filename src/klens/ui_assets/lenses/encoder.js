(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.encoder = mod;
  root.KLensLensEncoder = mod;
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

  const ENCODER_MATRIX = [
    {
      id: "tfidf",
      aliases: ["tfidf", "tf-idf"],
      name: "TF-IDF Lexical",
      dim: "300d sparse",
      isotropy: 0.92,
      kSens: "Lexical exact",
      stanceNote: "SVD Fallback · Negation-Blind",
      tone: "ochre",
    },
    {
      id: "minilm",
      aliases: ["minilm", "pm-minilm", "all-minilm"],
      name: "MiniLM (L6/L12)",
      dim: "384d EN/ML",
      isotropy: 0.86,
      kSens: "Preserved (EN)",
      stanceNote: "Fast CPU · Most isotropic cone",
      tone: "viridian",
    },
    {
      id: "bge",
      aliases: ["bge", "bge-base", "bge-small"],
      name: "BGE (Base/Small)",
      dim: "768d EN CLS",
      isotropy: 0.44,
      kSens: "Crushes raw K*",
      stanceNote: "High neg AUROC · Narrow cone",
      tone: "ochre",
    },
    {
      id: "e5",
      aliases: ["e5", "e5-base", "e5-small", "me5-base"],
      name: "E5 / mE5-Base",
      dim: "768d EN/ML",
      isotropy: 0.56,
      kSens: "Top RDM ML",
      stanceNote: "Zero CJK penalty · 'passage:'",
      tone: "indigo",
    },
    {
      id: "mpnet",
      aliases: ["mpnet", "pm-mpnet"],
      name: "MPNet Multilingual",
      dim: "768d ML mean",
      isotropy: 0.78,
      kSens: "Top K* & Step",
      stanceNote: "Paired with mE5 for Rosetta",
      tone: "viridian",
    },
    {
      id: "nomic",
      aliases: ["nomic", "gte-modernbert", "modernbert"],
      name: "Nomic / ModernBERT",
      dim: "768d long-ctx",
      isotropy: 0.69,
      kSens: "Balanced PR",
      stanceNote: "Long transcripts · CLS pool",
      tone: "indigo",
    },
    {
      id: "qwen3",
      aliases: ["qwen3", "qwen"],
      name: "Qwen3-Embedding",
      dim: "dense ML",
      isotropy: 0.74,
      kSens: "High step & PR",
      stanceNote: "Strong multi-domain fidelity",
      tone: "aubergine",
    },
  ];

  function resolveWarmupPhase(nRounds) {
    if (nRounds >= 8) return { idx: 4, code: "PHASE IV", label: "Deep Dynamics (t ≥ 8)" };
    if (nRounds >= 5) return { idx: 3, code: "PHASE III", label: "Full Telemetry (t = 5..7)" };
    if (nRounds >= 3) return { idx: 2, code: "PHASE II", label: "Ignition (t = 3..4)" };
    return { idx: 1, code: "PHASE I", label: "Genesis (t = 1..2)" };
  }

  function resolveStanceBadge(nliTel, integrity) {
    const raw = String(
      (nliTel && nliTel.stance_source) ||
        (integrity && integrity.stance_source) ||
        "svd_fallback"
    ).toLowerCase();
    if (raw.includes("explicit")) {
      return {
        label: "NLI EXPLICIT",
        short: "NLI EXPLICIT",
        detail: "Proposition-anchored DeBERTa NLI stance",
        color: T.viridian,
        soft: T.viridianSoft,
      };
    }
    if (raw.includes("auto")) {
      return {
        label: "AUTO R1 ANCHORS",
        short: "NLI AUTO R1",
        detail: "Zero-oracle Round-1 opposing NLI anchors",
        color: T.indigo,
        soft: T.indigoSoft,
      };
    }
    return {
      label: "SVD FALLBACK · NEGATION-BLIND",
      short: "SVD Fallb.",
      detail: "Lexical SVD projection — sensitive to negation/polarity flips",
      color: T.terracotta,
      soft: T.terracottaSoft,
    };
  }

  function extractContext(bundle) {
    const b = bundle || {};
    const meta = b.meta || {};
    const prov = b.provenance || {};
    const lenses = b.lenses || {};
    const triad = lenses.triad || {};
    const integrity = lenses.integrity || {};
    const rigor = lenses.rigor || {};
    const conformal = lenses.conformal || {};
    const geom = lenses.geometry || {};
    const rounds = Array.isArray(b.rounds) ? b.rounds : [];
    const speakers = Array.isArray(b.speakers) ? b.speakers : [];
    const cal = b.calibration_report && typeof b.calibration_report === "object"
      ? b.calibration_report
      : null;
    const bedrock = b.bedrock && typeof b.bedrock === "object" ? b.bedrock : {};
    const nliTel = prov.hybrid_nli_telemetry && typeof prov.hybrid_nli_telemetry === "object"
      ? prov.hybrid_nli_telemetry
      : {};

    const encObj = meta.encoder && typeof meta.encoder === "object" ? meta.encoder : {};
    const encMode = String(encObj.mode || meta.encoder_mode || "tfidf").toLowerCase();
    const encBackbone = String(encObj.backbone || meta.backbone || encMode).toLowerCase();
    const encPrecision = encObj.precision ? String(encObj.precision) : "fp32/lexical";
    const thresholdMode = String(
      meta.threshold_mode || geom.threshold_mode || (cal && cal.threshold_mode) || "adaptive"
    ).toLowerCase();

    const contrarianDeg = U.safeNum(
      (cal && cal.thresholds && cal.thresholds.contrarian_cutoff_deg) != null
        ? cal.thresholds.contrarian_cutoff_deg
        : triad.contrarian_angle_deg,
      126.87
    );

    const madBars = Array.isArray(rigor.mad_z_bars) ? rigor.mad_z_bars : [];
    let peakMadZ = 1.5;
    if (madBars.length) {
      let mx = 0;
      for (let i = 0; i < madBars.length; i++) {
        const v = U.safeNum(madBars[i] && (madBars[i].mad_z != null ? madBars[i].mad_z : madBars[i].z), 0);
        if (v > mx) mx = v;
      }
      if (mx > 0) peakMadZ = mx;
    } else if (triad.isolation_radius != null && triad.med_local_residual != null) {
      peakMadZ = U.safeNum(triad.isolation_radius, 1.0) / Math.max(0.2, U.safeNum(triad.med_local_residual, 0.7));
    }
    const orthoCutoff = U.safeNum(
      cal && cal.thresholds && cal.thresholds.orthogonal_mad_z,
      1.5
    );

    const novThreshold = U.safeNum(
      (cal && cal.thresholds && cal.thresholds.nov_threshold) != null
        ? cal.thresholds.nov_threshold
        : integrity.novelty_threshold,
      0.5
    );
    const novRates = Array.isArray(integrity.round_novelty_rates)
      ? integrity.round_novelty_rates.map((v) => Number(v)).filter(Number.isFinite)
      : [];
    const novMin = novRates.length ? Math.min(...novRates) : Math.max(0.1, novThreshold - 0.18);
    const novMax = novRates.length ? Math.max(...novRates) : Math.min(0.95, novThreshold + 0.15);

    const nRounds = rounds.length || U.safeNum(meta.summary && meta.summary.n_rounds, 0);
    const warmup = resolveWarmupPhase(nRounds);

    const lastRound = rounds.length ? rounds[rounds.length - 1] : {};
    const kStar = U.safeNum(
      lastRound.k_star != null ? lastRound.k_star : meta.summary && meta.summary.final_k_star,
      2.5
    );
    const nActive = Math.max(
      1,
      U.safeNum(lastRound.active_count, speakers.length || 1)
    );
    const kUtil = U.clamp(kStar / Math.max(1, nActive), 0, 1);

    const wfConf =
      rigor.walk_forward_confidence != null && Number.isFinite(Number(rigor.walk_forward_confidence))
        ? Number(rigor.walk_forward_confidence)
        : lastRound.walk_forward_conf != null && Number.isFinite(Number(lastRound.walk_forward_conf))
          ? Number(lastRound.walk_forward_conf)
          : null;

    const kappaW =
      conformal.kappa_w != null && Number.isFinite(Number(conformal.kappa_w))
        ? Number(conformal.kappa_w)
        : null;
    const spuriousKappa = Boolean(conformal.spurious_warning_nominal || conformal.spurious_warning_any);
    const numRff = conformal.num_rff != null ? Number(conformal.num_rff) : null;

    const achievedRatio =
      nliTel.achieved_stance_ratio != null && Number.isFinite(Number(nliTel.achieved_stance_ratio))
        ? Number(nliTel.achieved_stance_ratio)
        : null;
    const targetRatio =
      nliTel.target_stance_ratio != null && Number.isFinite(Number(nliTel.target_stance_ratio))
        ? Number(nliTel.target_stance_ratio)
        : 0.266;
    const anchors = Array.isArray(nliTel.anchors) ? nliTel.anchors.filter(Boolean) : [];
    const stanceBadge = resolveStanceBadge(nliTel, integrity);

    const calSummary = geom.calibration_summary || {};
    const isLiveCal = Boolean(
      (cal && (cal.thresholds || cal.backbones)) || (bedrock && bedrock.encoder_calibration)
    );

    return {
      meta,
      encMode,
      encBackbone,
      encPrecision,
      thresholdMode,
      contrarianDeg,
      orthoCutoff,
      peakMadZ,
      novThreshold,
      novMin,
      novMax,
      nRounds,
      nSpeakers: speakers.length,
      warmup,
      kStar,
      nActive,
      kUtil,
      wfConf,
      kappaW,
      spuriousKappa,
      numRff,
      nliEnabled: Boolean(nliTel.enabled),
      achievedRatio,
      targetRatio,
      anchors,
      stanceBadge,
      calSummary,
      isLiveCal,
      narratorMode: String(meta.narrator_mode || "context_only"),
      castMinUtt: U.safeNum(meta.cast_filter && meta.cast_filter.min_utterances, 1),
    };
  }

  function renderCalibrationThresholdsPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(460, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(200, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle);
    const compact = h < 270;

    panel.clearInk();
    panel.pruneEntities([]);

    const padX = 14;
    const topBarH = 26;
    const footH = 18;
    const innerW = Math.max(380, w - padX * 2);

    const lblW = Math.min(186, Math.max(134, innerW * 0.2));
    const valColW = Math.min(206, Math.max(146, innerW * 0.22));
    const rulerX = padX + lblW + 8;
    const rulerW = Math.max(150, innerW - lblW - valColW - 18);
    const valX = rulerX + rulerW + 12;

    const tracks = [
      {
        key: "contrarian_cutoff_deg",
        label: "Contrarian Cutoff (°)",
        sub: "Maryanskyy 2603.20324",
        min: 90,
        max: 180,
        p10: 112,
        p90: 148,
        fixed: 126.9,
        active: d.contrarianDeg,
        fmtFn: (v) => U.fmt(v, 1) + "°",
        note: "Adaptive avoids d=300 0/25 cliff",
        col: T.terracotta,
        soft: T.terracottaSoft,
      },
      {
        key: "orthogonal_mad_z",
        label: "Orthogonal MAD Z",
        sub: "90° Off-Axis Gate",
        min: 0,
        max: 4.0,
        p10: 0.9,
        p90: 2.6,
        fixed: 1.5,
        active: d.orthoCutoff,
        obsMarker: d.peakMadZ,
        fmtFn: (v) => U.fmt(v, 2) + " Z",
        note: "Peak trace Z=" + U.fmt(d.peakMadZ, 2) + " (AUROC 0.930)",
        col: T.aubergine,
        soft: T.aubergineSoft,
      },
      {
        key: "nov_threshold",
        label: "Novelty Threshold τ",
        sub: "DISSENT ECP Control",
        min: 0,
        max: 1.0,
        p10: d.novMin,
        p90: d.novMax,
        fixed: 0.5,
        active: d.novThreshold,
        fmtFn: (v) => U.fmt(v, 3),
        note: "Trace novelty [" + U.fmt(d.novMin, 2) + ", " + U.fmt(d.novMax, 2) + "]",
        col: T.ochre,
        soft: T.ochreSoft,
      },
      {
        key: "warmup_phase",
        label: "Instrument Warm-Up",
        sub: "4-Phase Causal Gate",
        isPhase: true,
        phaseIdx: d.warmup.idx,
        activeLabel: d.warmup.code + " · T=" + d.nRounds,
        note: d.warmup.label,
        col: T.indigo,
        soft: T.indigoSoft,
      },
    ];

    const bodyH = Math.max(120, h - topBarH - footH - 6);
    const rowH = Math.min(68, bodyH / tracks.length);

    panel.mountFrame(
      "c4-cal:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name,
      (frame) => {
        const badgeTxt = d.isLiveCal
          ? "LIVE CALIBRATION REPORT · " + d.thresholdMode.toUpperCase()
          : "ACTIVE TRACE (" + d.thresholdMode.toUpperCase() + ") · CORPUS REFERENCE BENCHMARK";
        const badgeCol = d.isLiveCal ? T.viridian : T.ochre;
        const badgeSoft = d.isLiveCal ? T.viridianSoft : T.ochreSoft;
        const bw = Math.min(innerW * 0.54, U.approxTextWidth(badgeTxt, 7.1, true) + 12);
        el(frame, "rect", {
          x: U.r2(w - padX - bw),
          y: 5,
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
            y: 14.5,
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
            x: U.r2(padX),
            y: 15,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "CALIBRATED PARAMETER"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(rulerX),
            y: 15,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "ADAPTIVE PIN (●) VS FIXED DEFAULT (┆) & PERCENTILE BAND"
        );
        el(frame, "line", {
          x1: U.r2(padX),
          y1: U.r2(topBarH - 2),
          x2: U.r2(w - padX),
          y2: U.r2(topBarH - 2),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.4,
          "stroke-width": 0.85,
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
        const nullShuf = U.safeNum(d.calSummary.n_null_shuffles, 40);
        const rotZ =
          d.calSummary.frame_rotation_null_z != null
            ? U.fmt(d.calSummary.frame_rotation_null_z, 2)
            : "—";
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
            "Null calibration: " +
              nullShuf +
              " round-shuffles · Grassmannian frame rotation null Z = " +
              rotZ +
              " · per_trace_rms plateau r ∈ [0.15, 0.266] before 0.35 cliff.",
            Math.max(52, Math.floor(innerW / 4.0))
          )
        );
      }
    );

    panel.appendInk("c4-cal-tracks", (ink) => {
      for (let i = 0; i < tracks.length; i++) {
        const tr = tracks[i];
        const ry = topBarH + i * rowH;
        const midY = ry + rowH * 0.5;
        if (i > 0) {
          el(ink, "line", {
            x1: U.r2(padX),
            y1: U.r2(ry),
            x2: U.r2(w - padX),
            y2: U.r2(ry),
            stroke: T.ruleSoft,
            "stroke-width": 0.6,
          });
        }

        el(
          ink,
          "text",
          {
            x: U.r2(padX),
            y: U.r2(midY - (compact ? 2 : 5)),
            dy: "0.34em",
            fill: T.inkStrong,
            "font-family": T.fontSans,
            "font-size": compact ? 8.3 : 9.1,
            "font-weight": 700,
          },
          tr.label
        );
        if (!compact || rowH >= 34) {
          el(
            ink,
            "text",
            {
              x: U.r2(padX),
              y: U.r2(midY + (compact ? 9 : 10)),
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.0,
            },
            tr.sub
          );
        }

        if (tr.isPhase) {
          const phases = [
            { idx: 1, title: "I · Genesis", sub: "t=1..2" },
            { idx: 2, title: "II · Ignition", sub: "t=3..4" },
            { idx: 3, title: "III · Full", sub: "t=5..7" },
            { idx: 4, title: "IV · Deep", sub: "t≥8" },
          ];
          const segGap = 5;
          const segW = (rulerW - segGap * 3) / 4;
          const segH = compact ? 18 : 22;
          const sy = midY - segH / 2;
          phases.forEach((ph, pIdx) => {
            const sx = rulerX + pIdx * (segW + segGap);
            const active = ph.idx === tr.phaseIdx;
            const passed = ph.idx < tr.phaseIdx;
            el(ink, "rect", {
              x: U.r2(sx),
              y: U.r2(sy),
              width: U.r2(segW),
              height: U.r2(segH),
              rx: 1.2,
              fill: active ? T.indigo : passed ? T.indigoSoft : T.stoneSoft,
              stroke: active || passed ? T.indigo : T.rule,
              "stroke-dasharray": !active && !passed ? "2.5 2" : null,
              "stroke-width": active ? 1.1 : 0.65,
            });
            el(
              ink,
              "text",
              {
                x: U.r2(sx + segW / 2),
                y: U.r2(midY),
                dy: "0.34em",
                "text-anchor": "middle",
                fill: active ? T.onAccent : passed ? T.indigo : T.inkMuted,
                "font-family": T.fontMono,
                "font-size": 7.0,
                "font-weight": active ? 700 : 600,
              },
              U.trunc(ph.title + " " + ph.sub, Math.floor((segW - 6) / 4.4))
            );
          });

          el(
            ink,
            "text",
            {
              x: U.r2(valX),
              y: U.r2(midY - (compact ? 2 : 5)),
              dy: "0.34em",
              fill: T.indigo,
              "font-family": T.fontMono,
              "font-size": compact ? 8.1 : 8.8,
              "font-weight": 700,
            },
            tr.activeLabel
          );
          if (!compact || rowH >= 34) {
            el(
              ink,
              "text",
              {
                x: U.r2(valX),
                y: U.r2(midY + (compact ? 9 : 10)),
                fill: T.inkMuted,
                "font-family": T.fontSans,
                "font-size": 7.4,
              },
              U.trunc(tr.note, Math.floor((valColW - 4) / 4.4))
            );
          }
          continue;
        }

        const mapX = (v) =>
          rulerX + ((U.clamp(v, tr.min, tr.max) - tr.min) / (tr.max - tr.min || 1)) * rulerW;
        const barH = compact ? 7 : 9;
        const by = midY - barH / 2;
        el(ink, "rect", {
          x: U.r2(rulerX),
          y: U.r2(by),
          width: U.r2(rulerW),
          height: U.r2(barH),
          rx: 1.2,
          fill: T.ruleSoft,
        });

        const xP10 = mapX(tr.p10);
        const xP90 = mapX(tr.p90);
        el(ink, "rect", {
          x: U.r2(Math.min(xP10, xP90)),
          y: U.r2(by),
          width: U.r2(Math.max(4, Math.abs(xP90 - xP10))),
          height: U.r2(barH),
          rx: 1.2,
          fill: tr.col,
          "fill-opacity": 0.28,
          stroke: tr.col,
          "stroke-opacity": 0.55,
          "stroke-width": 0.7,
        });

        const xFix = mapX(tr.fixed);
        el(ink, "line", {
          x1: U.r2(xFix),
          y1: U.r2(by - 6),
          x2: U.r2(xFix),
          y2: U.r2(by + barH + 6),
          stroke: T.inkMuted,
          "stroke-dasharray": "2.5 2",
          "stroke-width": 1.2,
        });

        if (tr.obsMarker != null) {
          const xObs = mapX(tr.obsMarker);
          el(ink, "polygon", {
            points:
              U.r2(xObs) +
              "," +
              U.r2(by - 6) +
              " " +
              U.r2(xObs + 4) +
              "," +
              U.r2(by - 1) +
              " " +
              U.r2(xObs - 4) +
              "," +
              U.r2(by - 1),
            fill: T.indigo,
          });
        }

        const xAct = mapX(tr.active);
        el(ink, "circle", {
          cx: U.r2(xAct),
          cy: U.r2(midY),
          r: compact ? 4.5 : 5.4,
          fill: tr.col,
          stroke: T.paper,
          "stroke-width": 1.3,
        });

        el(
          ink,
          "text",
          {
            x: U.r2(rulerX),
            y: U.r2(by + barH + 10),
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 6.7,
          },
          tr.fmtFn(tr.min)
        );
        el(
          ink,
          "text",
          {
            x: U.r2(rulerX + rulerW),
            y: U.r2(by + barH + 10),
            "text-anchor": "end",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 6.7,
          },
          tr.fmtFn(tr.max)
        );

        el(
          ink,
          "text",
          {
            x: U.r2(valX),
            y: U.r2(midY - (compact ? 2 : 5)),
            dy: "0.34em",
            fill: tr.col,
            "font-family": T.fontMono,
            "font-size": compact ? 8.1 : 8.8,
            "font-weight": 700,
          },
          "ACT " + tr.fmtFn(tr.active) + "  ·  FIX " + tr.fmtFn(tr.fixed)
        );
        if (!compact || rowH >= 34) {
          el(
            ink,
            "text",
            {
              x: U.r2(valX),
              y: U.r2(midY + (compact ? 9 : 10)),
              fill: T.inkMuted,
              "font-family": T.fontSans,
              "font-size": 7.4,
            },
            U.trunc(tr.note, Math.floor((valColW - 4) / 4.4))
          );
        }
      }
    });
  }

  function renderEncoderProfilePanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(480, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(200, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle);
    const compact = h < 270;

    panel.clearInk();
    panel.pruneEntities([]);

    const padX = 14;
    const padY = compact ? 10 : 12;
    const split = w >= 720;
    const colGap = 20;
    const leftW = split ? Math.round((w - padX * 2 - colGap) * 0.39) : w - padX * 2;
    const rightX = split ? padX + leftW + colGap : padX;
    const rightW = split ? w - padX - rightX : 0;

    panel.mountFrame(
      "c4-prof:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name,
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
          "ACTIVE ENCODER TELEMETRY & STANCE SOURCE"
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
            "BACKBONE TRADE-OFF MATRIX (TF-IDF VS DENSE PRESETS)"
          );
        }
      }
    );

    panel.appendInk("c4-prof-body", (ink) => {
      let ly = padY + 18;
      const sb = d.stanceBadge;

      const sbH = compact ? 30 : 38;
      el(ink, "rect", {
        x: U.r2(padX),
        y: U.r2(ly),
        width: U.r2(leftW),
        height: U.r2(sbH),
        fill: sb.soft,
        stroke: sb.color,
        "stroke-width": 0.8,
      });
      el(ink, "rect", {
        x: U.r2(padX),
        y: U.r2(ly),
        width: 3.2,
        height: U.r2(sbH),
        fill: sb.color,
      });
      el(
        ink,
        "text",
        {
          x: U.r2(padX + 10),
          y: U.r2(ly + (compact ? 12 : 14)),
          fill: sb.color,
          "font-family": T.fontMono,
          "font-size": compact ? 7.5 : 8.1,
          "font-weight": 700,
        },
        sb.label
      );
      el(
        ink,
        "text",
        {
          x: U.r2(padX + 10),
          y: U.r2(ly + (compact ? 23 : 28)),
          fill: T.ink,
          "font-family": T.fontSans,
          "font-size": compact ? 7.3 : 7.9,
        },
        U.trunc(sb.detail, Math.floor((leftW - 16) / 4.4))
      );

      ly += sbH + (compact ? 10 : 14);

      const gauges = [
        {
          label: "K* / N_active Utilization",
          valText: U.fmt(d.kStar, 2) + " / " + d.nActive + " (" + Math.round(d.kUtil * 100) + "%)",
          frac: d.kUtil,
          col: T.indigo,
          na: false,
        },
        {
          label: "Walk-Forward Fit Conf",
          valText: d.wfConf != null ? Math.round(d.wfConf * 100) + "%" : "n/a",
          frac: d.wfConf != null ? U.clamp(d.wfConf, 0, 1) : 0,
          col: d.wfConf != null && d.wfConf >= 0.7 ? T.viridian : T.ochre,
          na: d.wfConf == null,
        },
        {
          label: "RFF Conditioning κ(W)" + (d.numRff ? " (D=" + d.numRff + ")" : ""),
          valText:
            d.kappaW != null
              ? U.fmtCompact(d.kappaW) + (d.spuriousKappa ? " ⚠" : " OK")
              : "n/a",
          frac: d.kappaW != null ? U.clamp(Math.log10(Math.max(1, d.kappaW)) / 3.5, 0.05, 1) : 0,
          col: d.spuriousKappa ? T.terracotta : T.viridian,
          na: d.kappaW == null,
        },
        {
          label: "Per-Trace RMS Stance Ratio",
          valText: d.achievedRatio != null ? U.fmt(d.achievedRatio, 3) + " (tgt 0.266)" : "n/a · SVD",
          frac: d.achievedRatio != null ? U.clamp(d.achievedRatio / 0.45, 0, 1) : 0,
          col:
            d.achievedRatio != null && d.achievedRatio >= 0.35 ? T.terracotta : T.viridian,
          na: d.achievedRatio == null,
        },
      ];

      const gGap = compact ? 28 : 34;
      for (let i = 0; i < gauges.length; i++) {
        const g = gauges[i];
        const gy = ly + i * gGap;
        if (gy + 16 > h - 22) break;
        el(
          ink,
          "text",
          {
            x: U.r2(padX),
            y: U.r2(gy),
            fill: T.inkStrong,
            "font-family": T.fontSans,
            "font-size": compact ? 7.8 : 8.3,
            "font-weight": 600,
          },
          g.label
        );
        el(
          ink,
          "text",
          {
            x: U.r2(padX + leftW),
            y: U.r2(gy),
            "text-anchor": "end",
            fill: g.na ? T.inkMuted : g.col,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 700,
          },
          g.valText
        );
        const barY = gy + 4;
        const barH = compact ? 8 : 10;
        if (g.na) {
          Glyphs.drawNotApplicableCell(ink, padX, barY, leftW, barH, "n/a");
        } else {
          el(ink, "rect", {
            x: U.r2(padX),
            y: U.r2(barY),
            width: U.r2(leftW),
            height: U.r2(barH),
            rx: 1,
            fill: T.ruleSoft,
          });
          el(ink, "rect", {
            x: U.r2(padX),
            y: U.r2(barY),
            width: U.r2(Math.max(3, leftW * g.frac)),
            height: U.r2(barH),
            rx: 1,
            fill: g.col,
            "fill-opacity": 0.85,
          });
        }
      }

      const footNoteY = h - 10;
      const policyTxt = d.anchors.length
        ? "R1 NLI Anchor: \"" + U.trunc(d.anchors[0], 46) + "\""
        : "SilencePolicy.GATED · Narrator: " + d.narratorMode + " · MinUtt ≥ " + d.castMinUtt;
      el(
        ink,
        "text",
        {
          x: U.r2(padX),
          y: U.r2(footNoteY),
          fill: T.inkMuted,
          "font-family": d.anchors.length ? T.fontSerif : T.fontMono,
          "font-style": d.anchors.length ? "italic" : "normal",
          "font-size": 7.3,
        },
        U.trunc(policyTxt, Math.floor(leftW / 4.4))
      );

      if (split) {
        const hdrY = padY + 26;
        const colNameW = Math.min(144, Math.max(106, rightW * 0.24));
        const colDimW = Math.min(88, Math.max(66, rightW * 0.14));
        const colIsoW = Math.min(104, Math.max(76, rightW * 0.17));
        const colKSensW = Math.min(106, Math.max(76, rightW * 0.17));
        const xDim = rightX + colNameW;
        const xIso = xDim + colDimW;
        const xKSens = xIso + colIsoW + 6;
        const xNote = xKSens + colKSensW + 4;

        [
          { x: rightX, t: "BACKBONE" },
          { x: xDim, t: "DIM / SCOPE" },
          { x: xIso, t: "ISOTROPY" },
          { x: xKSens, t: "K* SENSITIVITY" },
          { x: xNote, t: "VERDICT / GUARD" },
        ].forEach((hd) => {
          el(
            ink,
            "text",
            {
              x: U.r2(hd.x),
              y: U.r2(hdrY),
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.1,
              "font-weight": 700,
              "letter-spacing": "0.06em",
            },
            hd.t
          );
        });
        el(ink, "line", {
          x1: U.r2(rightX),
          y1: U.r2(hdrY + 4),
          x2: U.r2(w - padX),
          y2: U.r2(hdrY + 4),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.4,
          "stroke-width": 0.85,
        });

        const tableTop = hdrY + 8;
        const tableFootH = 22;
        const rowH = Math.min(34, (h - tableTop - tableFootH) / ENCODER_MATRIX.length);

        for (let i = 0; i < ENCODER_MATRIX.length; i++) {
          const r = ENCODER_MATRIX[i];
          const ry = tableTop + i * rowH;
          const midY = ry + rowH * 0.5;
          const isAct = r.aliases.some(
            (a) => d.encBackbone === a || d.encBackbone.includes(a) || d.encMode === a
          );

          if (isAct) {
            el(ink, "rect", {
              x: U.r2(rightX),
              y: U.r2(ry + 1),
              width: U.r2(rightW),
              height: U.r2(rowH - 2),
              fill: T.indigoSoft,
              "fill-opacity": 0.65,
            });
            el(ink, "rect", {
              x: U.r2(rightX),
              y: U.r2(ry + 1),
              width: 2.8,
              height: U.r2(rowH - 2),
              fill: T.indigo,
            });
          } else if (i > 0) {
            el(ink, "line", {
              x1: U.r2(rightX),
              y1: U.r2(ry),
              x2: U.r2(w - padX),
              y2: U.r2(ry),
              stroke: T.ruleSoft,
              "stroke-width": 0.55,
            });
          }

          el(
            ink,
            "text",
            {
              x: U.r2(rightX + (isAct ? 6 : 2)),
              y: U.r2(midY),
              dy: "0.34em",
              fill: isAct ? T.indigo : T.inkStrong,
              "font-family": T.fontSans,
              "font-size": rowH < 22 ? 7.7 : 8.4,
              "font-weight": 700,
            },
            U.trunc(r.name + (isAct ? " ★" : ""), Math.floor((colNameW - 8) / 4.8))
          );

          el(
            ink,
            "text",
            {
              x: U.r2(xDim),
              y: U.r2(midY),
              dy: "0.34em",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.1,
            },
            r.dim
          );

          const ibW = Math.max(36, colIsoW - 32);
          const ibH = 6.5;
          const isoCol = r.isotropy >= 0.75 ? T.viridian : r.isotropy >= 0.55 ? T.indigo : T.ochre;
          el(ink, "rect", {
            x: U.r2(xIso),
            y: U.r2(midY - ibH / 2),
            width: U.r2(ibW),
            height: U.r2(ibH),
            rx: 1,
            fill: T.ruleSoft,
          });
          el(ink, "rect", {
            x: U.r2(xIso),
            y: U.r2(midY - ibH / 2),
            width: U.r2(ibW * r.isotropy),
            height: U.r2(ibH),
            rx: 1,
            fill: isoCol,
            "fill-opacity": 0.85,
          });
          el(
            ink,
            "text",
            {
              x: U.r2(xIso + ibW + 4),
              y: U.r2(midY),
              dy: "0.34em",
              fill: isoCol,
              "font-family": T.fontMono,
              "font-size": 7.0,
              "font-weight": 700,
            },
            Math.round(r.isotropy * 100) + "%"
          );

          el(
            ink,
            "text",
            {
              x: U.r2(xKSens),
              y: U.r2(midY),
              dy: "0.34em",
              fill: r.kSens.includes("Crushes") ? T.terracotta : T.ink,
              "font-family": T.fontMono,
              "font-size": 7.1,
              "font-weight": r.kSens.includes("Crushes") ? 700 : 500,
            },
            U.trunc(r.kSens, Math.floor(colKSensW / 4.4))
          );

          const noteAvail = w - padX - xNote;
          if (noteAvail >= 40) {
            el(
              ink,
              "text",
              {
                x: U.r2(xNote),
                y: U.r2(midY),
                dy: "0.34em",
                fill: r.tone === "ochre" ? T.ochre : T.inkMuted,
                "font-family": T.fontSans,
                "font-size": 7.4,
              },
              U.trunc(r.stanceNote, Math.floor(noteAvail / 4.2))
            );
          }
        }

        el(
          ink,
          "text",
          {
            x: U.r2(rightX),
            y: U.r2(h - 9),
            fill: T.inkMuted,
            "font-family": T.fontSerif,
            "font-style": "italic",
            "font-size": 7.8,
          },
          U.trunc(
            "int8 vs fp32 batch-invariant ONNX · Never compare raw uncentered K* across narrow-cone (BGE/E5) vs isotropic (MiniLM) backbones.",
            Math.floor(rightW / 3.9)
          )
        );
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
    const svg = ctx.svgRoot(width, height, { "data-lens": "encoder" });

    const d = extractContext(bundle);

    const kpis = [
      {
        label: "ENCODER",
        value: U.trunc(d.encBackbone.toUpperCase(), 9),
        accent: T.indigo,
        valueColor: T.indigo,
      },
      {
        label: "THRESHOLDS",
        value: d.thresholdMode.toUpperCase(),
        accent: d.thresholdMode === "adaptive" ? T.viridian : T.ochre,
        valueColor: d.thresholdMode === "adaptive" ? T.viridian : T.ochre,
      },
      {
        label: "STANCE SRC",
        value: d.stanceBadge.short,
        accent: d.stanceBadge.color,
        valueColor: d.stanceBadge.color,
      },
      {
        label: "WARM-UP",
        value: d.warmup.code,
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "RFF κ(W)",
        value: d.kappaW != null ? U.fmtCompact(d.kappaW) : "—",
        accent: d.spuriousKappa ? T.terracotta : T.viridian,
        valueColor: d.spuriousKappa ? T.terracotta : T.viridian,
      },
    ];

    const traceLabel = d.meta.title ? U.trunc(d.meta.title, 42) + " — " : "";
    const domainTag = String(d.meta.domain || "EPISTEMIC BEDROCK").toUpperCase();

    const mastBot = Glyphs.drawMasthead(svg, width, {
      margin: 40,
      plateId: "PLATE C4",
      domainTag: domainTag + " · BEDROCK",
      title: "Encoder Trade-Offs & Calibration Diagnostics",
      subtitle:
        traceLabel +
        "Adaptive vs fixed threshold diagnostics, hybrid NLI stance provenance & cross-backbone cone geometry",
      metaRight: "ENC: " + d.encBackbone.toUpperCase() + " · " + d.encPrecision.toUpperCase(),
      kpis,
      kpiCellWidth: 96,
    });

    const m = 40;
    const totalW = width - m * 2;
    const topY = mastBot + 12;
    const botY = height - 44;
    const bodyH = Math.max(360, botY - topY);
    const rowGap = 14;
    const row1H = Math.round((bodyH - rowGap) * (isDossier ? 0.48 : 0.48));
    const row2H = bodyH - rowGap - row1H;
    const row2Y = topY + row1H + rowGap;

    const yA = Glyphs.drawSectionHeader(
      svg,
      m,
      topY,
      totalW,
      "A",
      "Adaptive vs. Fixed Threshold Calibration Strip",
      "contrarian_deg · orthogonal_mad_z · nov_threshold · warm-up"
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
      id: "encoder-calibration-thresholds",
      x: m,
      y: yA + 4,
      width: totalW,
      height: hA,
    });
    renderCalibrationThresholdsPanel(pA, bundle, st, { width: totalW, height: hA });

    const yB = Glyphs.drawSectionHeader(
      svg,
      m,
      row2Y,
      totalW,
      "B",
      "Active Encoder Telemetry & Backbone Trade-Off Matrix",
      "Stance Provenance · K* / N_active · WF Conf · κ(W)"
    );
    const hB = Math.max(160, row2H - (yB - row2Y) - 4);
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
      id: "encoder-profile",
      x: m,
      y: yB + 4,
      width: totalW,
      height: hB,
    });
    renderEncoderProfilePanel(pB, bundle, st, { width: totalW, height: hB });

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "EPISTEMIC BEDROCK: klens.encoders · Yang Belief Engine (2605.15343) · per_trace_rms=0.266 · Yang Diversity (2602.03794)",
      "PLATE C4 · ENCODER"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("encoder", "calibration_thresholds", renderCalibrationThresholdsPanel, {
      letter: "A",
      title: "Adaptive vs. Fixed Threshold Calibration Strip",
      rightNote: "ADAPTIVE VS FIXED · 4-PHASE WARM-UP",
      width: 1120,
      height: 400,
    });
    Panels.register("encoder", "encoder_profile", renderEncoderProfilePanel, {
      letter: "B",
      title: "Active Encoder Telemetry & Backbone Trade-Offs",
      rightNote: "NLI PROVENANCE · K* / N · κ(W)",
      width: 1120,
      height: 420,
    });
  }

  return {
    render,
    panels: {
      calibration_thresholds: renderCalibrationThresholdsPanel,
      encoder_profile: renderEncoderProfilePanel,
    },
  };
});
