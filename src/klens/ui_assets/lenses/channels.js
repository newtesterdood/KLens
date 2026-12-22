(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.channels = mod;
  root.KLensLensChannels = mod;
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

  function channelPalette(T) {
    return [T.indigo, T.viridian, T.ochre, T.aubergine, T.terracotta, T.teal];
  }

  function statusColor(status, T) {
    const s = String(status || "").toLowerCase();
    if (s.includes("primary")) return T.viridian;
    if (s.includes("unreconciled")) return T.terracotta;
    if (s.includes("procedural")) return T.stone;
    return T.indigo;
  }

  function regimeColor(regime, T) {
    const r = String(regime || "").toLowerCase();
    if (r.includes("collapse")) return T.terracotta;
    if (r.includes("organic")) return T.viridian;
    if (r.includes("bipolar")) return T.ochre;
    if (r.includes("lock")) return T.stone;
    return T.indigo;
  }

  function shortRegime(regime) {
    const r = String(regime || "").toLowerCase();
    if (r.includes("collapse")) return "Collapse";
    if (r.includes("organic")) return "Organic";
    if (r.includes("bipolar")) return "Bipolar";
    if (r.includes("lock")) return "Consensus";
    return "Polyphonic";
  }

  function signedFmt(v, digits) {
    if (v == null || !Number.isFinite(Number(v))) return "n/a";
    const n = Number(v);
    const d = digits == null ? 2 : digits;
    const clean = Math.abs(n) < Math.pow(10, -d) * 0.5 ? 0 : n;
    return (clean > 0 ? "+" : clean < 0 ? "−" : "") + Math.abs(clean).toFixed(d);
  }

  function panelDims(panel, opts, defW, defH) {
    const cfg = opts || {};
    const w = Math.max(220, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, defW));
    const h = Math.max(120, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, defH));
    return { w, h };
  }

  function prepareChannelsData(bundle, state) {
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const ch = (b.lenses && b.lenses.channels) || {};
    const summary = ch.summary || {};
    const rounds = Array.isArray(ch.rounds) ? ch.rounds : [];
    const perspectives = Array.isArray(ch.perspectives) ? ch.perspectives : [];
    const leverage = Array.isArray(ch.speaker_leverage) ? ch.speaker_leverage : [];
    const focusSet = U.normalizeFocus(st.focus);
    const onFocusSpeaker = typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null;

    const spkIdByName = new Map();
    const spkShortByName = new Map();
    const spks = Array.isArray(b.speakers) ? b.speakers : [];
    spks.forEach((s, idx) => {
      const name = String(s.name || s.speaker || "Speaker " + idx);
      const id = s.id != null ? Number(s.id) : idx;
      spkIdByName.set(name, id);
      spkShortByName.set(name, String(s.short_name || U.trunc(name, 12)));
    });

    return {
      meta,
      encoderId: String(ch.encoder_id || (meta.encoder && (meta.encoder.backbone || meta.encoder.mode)) || "unknown"),
      regime: String(ch.regime || summary.regime || "Polyphonic Exploration"),
      summary,
      rounds,
      perspectives,
      leverage,
      focusSet,
      onFocusSpeaker,
      spkIdByName,
      spkShortByName,
    };
  }

  function buildExecutiveTakeaway(data) {
    const s = data.summary || {};
    const nSpk = Number(s.n_speakers || 0);
    const nSpokenT = Number(s.n_spoken_terminal || nSpk);
    const kd0 = s.initial_k_star_delta != null ? Number(s.initial_k_star_delta) : null;
    const kdT = s.terminal_k_star_delta != null ? Number(s.terminal_k_star_delta) : null;
    const kr0 = Number(s.initial_k_star_raw || 1);
    const krT = Number(s.terminal_k_star_raw || 1);
    const rmsT = Number(s.terminal_rms_delta || 0);
    const top3 = Array.isArray(s.top3_variance_shares) ? s.top3_variance_shares : [0, 0, 0];
    const top1Pct = Math.round(Number(top3[0] || 0) * 100);
    const top2Pct = Math.round((Number(top3[0] || 0) + Number(top3[1] || 0)) * 100);
    const reg = data.regime;

    let line1 = "";
    if (reg === "Low-Rank Collapse") {
      line1 =
        "LOW-RANK COLLAPSE: " +
        nSpk +
        " speakers collapsed from " +
        (kd0 != null ? kd0.toFixed(1) : "—") +
        " to " +
        (kdT != null ? kdT.toFixed(1) : "—") +
        " disagreement dimensions (top 2 axes hold " +
        top2Pct +
        "% of variance) — voices homogenized onto a narrow subspace.";
    } else if (reg === "Organic Convergence") {
      line1 =
        "ORGANIC CONVERGENCE: " +
        nSpk +
        " speakers moved closer together (K*_raw " +
        kr0.toFixed(1) +
        " → " +
        krT.toFixed(1) +
        ") while preserving nuanced residual perspectives (K*_Δ " +
        (kd0 != null ? kd0.toFixed(1) : "—") +
        " → " +
        (kdT != null ? kdT.toFixed(1) : "—") +
        ", RMS " +
        rmsT.toFixed(2) +
        ").";
    } else if (reg === "Bipolar Split") {
      line1 =
        "BIPOLAR SPLIT: Disagreement aligns along one dominant contention axis (K*_Δ = " +
        (kdT != null ? kdT.toFixed(2) : "—") +
        ", top axis = " +
        top1Pct +
        "% of variance, RMS spread " +
        rmsT.toFixed(2) +
        ").";
    } else if (reg === "Consensus Lock") {
      line1 =
        "CONSENSUS LOCK: Terminal room spread fell below the disagreement gate (RMS " +
        rmsT.toFixed(2) +
        "); K*_Δ is marked n/a so near-consensus noise is not misread as diversity.";
    } else {
      line1 =
        "POLYPHONIC EXPLORATION: " +
        nSpk +
        " speakers (" +
        nSpokenT +
        " active at end) sustain " +
        (kdT != null ? kdT.toFixed(2) : "—") +
        " independent disagreement dimensions" +
        (kd0 != null ? " (from " + kd0.toFixed(2) + " at R1)" : "") +
        " at RMS spread " +
        rmsT.toFixed(2) +
        " — no single axis dominates (top = " +
        top1Pct +
        "%).";
    }

    const primary = data.perspectives.find((p) => String(p.lifecycle_status).toLowerCase().includes("primary")) || data.perspectives[0];
    const unreconciled = data.perspectives.filter((p) => String(p.lifecycle_status).toLowerCase().includes("unreconciled"));
    const topKey = data.leverage[0] || null;

    const parts2 = [];
    if (primary) {
      parts2.push(
        "Primary consensus anchor: C" +
          primary.channel_id +
          " “" +
          U.trunc(primary.label, 24) +
          "” (" +
          Math.round(Number(primary.terminal_nnls_weight || 0) * 100) +
          "% NNLS share)"
      );
    }
    if (unreconciled.length > 0) {
      parts2.push(
        unreconciled.length +
          " unreconciled perspective" +
          (unreconciled.length > 1 ? "s" : "") +
          " dropped (" +
          unreconciled.map((u) => "C" + u.channel_id + " “" + U.trunc(u.label, 18) + "”").join(", ") +
          ")"
      );
    } else {
      parts2.push("0 perspectives dropped unreconciled");
    }
    if (topKey) {
      const kShort = data.spkShortByName.get(topKey.speaker) || U.trunc(topKey.speaker, 14);
      const kVal =
        topKey.delta_k_star_delta != null ? "ΔK*_Δ=" + signedFmt(topKey.delta_k_star_delta, 2) : "ΔK*=" + signedFmt(topKey.delta_k_star_raw, 2);
      parts2.push("Top unique-perspective keystone: " + kShort + " (" + kVal + ")");
    }

    return { line1, line2: parts2.join("  ·  ") };
  }

  function renderTrajectoryPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const data = (opts && opts.prepared) || prepareChannelsData(bundle, state);
    const { w, h } = panelDims(panel, opts, 600, 420);
    const frame = panel.frameLayer;
    const ink = panel.inkLayer;
    const ent = panel.entitiesLayer;

    const capY = 11;
    el(
      frame,
      "text",
      {
        x: 4,
        y: capY,
        fill: T.inkMuted,
        "font-size": 8.6,
        "font-style": "italic",
        "font-family": T.fontSerif,
      },
      "Independent disagreement axes (K*_Δ) vs. spread (RMS); shaded = consensus gate."
    );

    const padL = 44;
    const padR = 46;
    const padT = 36;
    const padB = 30;
    const pw = Math.max(80, w - padL - padR);
    const ph = Math.max(80, h - padT - padB);

    const rounds = data.rounds;
    if (!rounds.length) {
      el(frame, "text", { x: w / 2, y: h / 2, fill: T.inkDim, "text-anchor": "middle", "font-size": 11 }, "No channel rounds available");
      return;
    }

    const nR = rounds.length;
    const xAt = (idx) => (nR === 1 ? padL + pw / 2 : padL + (idx / (nR - 1)) * pw);

    let maxK = 2.0;
    rounds.forEach((r) => {
      if (r.k_star_delta_present != null) maxK = Math.max(maxK, Number(r.k_star_delta_present));
      if (r.k_star_delta_spoken != null) maxK = Math.max(maxK, Number(r.k_star_delta_spoken));
      if (r.k_star_raw_present != null) maxK = Math.max(maxK, Number(r.k_star_raw_present));
    });
    const yMax = Math.max(2.0, Math.ceil(maxK * 1.15));
    const yAt = (val) => padT + ph - (U.clamp(val, 0, yMax) / yMax) * ph;
    const yRms = (val) => padT + ph - U.clamp(val, 0, 1) * ph;

    el(frame, "rect", {
      x: padL,
      y: padT,
      width: pw,
      height: ph,
      fill: T.paper,
      stroke: T.rule,
      "stroke-width": 0.75,
    });

    const yTicks = 4;
    for (let i = 0; i <= yTicks; i++) {
      const val = (yMax * i) / yTicks;
      const y = yAt(val);
      el(frame, "line", {
        x1: padL,
        y1: U.r2(y),
        x2: padL + pw,
        y2: U.r2(y),
        stroke: T.grid,
        "stroke-width": 0.6,
        "stroke-dasharray": i === 0 ? null : "2,3",
      });
      el(
        frame,
        "text",
        {
          x: padL - 6,
          y: U.r2(y + 3),
          fill: T.inkDim,
          "text-anchor": "end",
          "font-size": 8.5,
          "font-family": T.fontMono,
        },
        val.toFixed(1)
      );
    }

    el(
      frame,
      "text",
      {
        x: padL + pw + 6,
        y: padT + 4,
        fill: T.ochre,
        "font-size": 8,
        "font-family": T.fontMono,
      },
      "RMS 1.0"
    );
    el(
      frame,
      "text",
      {
        x: padL + pw + 6,
        y: padT + ph + 3,
        fill: T.ochre,
        "font-size": 8,
        "font-family": T.fontMono,
      },
      "0.0"
    );

    rounds.forEach((r, idx) => {
      const x = xAt(idx);
      const showLabel = nR <= 10 || idx === 0 || idx === nR - 1 || idx % Math.ceil(nR / 6) === 0;
      if (showLabel) {
        el(
          frame,
          "text",
          {
            x: U.r2(x),
            y: padT + ph + 14,
            fill: T.inkDim,
            "text-anchor": "middle",
            "font-size": 8.5,
            "font-family": T.fontMono,
          },
          "R" + r.round_id
        );
      }
      if (!r.k_star_delta_present_applicable) {
        const bw = nR > 1 ? pw / nR : pw * 0.4;
        el(frame, "rect", {
          x: U.r2(Math.max(padL, x - bw / 2)),
          y: padT,
          width: U.r2(Math.min(bw, padL + pw - Math.max(padL, x - bw / 2))),
          height: ph,
          fill: T.stone,
          "fill-opacity": 0.16,
        });
      }
    });

    function drawSeries(getter, color, strokeW, dash) {
      let dStr = "";
      rounds.forEach((r, idx) => {
        const v = getter(r);
        if (v == null || !Number.isFinite(Number(v))) return;
        const cmd = dStr ? " L " : "M ";
        dStr += cmd + U.r2(xAt(idx)) + " " + U.r2(yAt(Number(v)));
      });
      if (dStr) {
        el(ink, "path", {
          d: dStr,
          fill: "none",
          stroke: color,
          "stroke-width": strokeW,
          "stroke-dasharray": dash || null,
          "stroke-linecap": "round",
          "stroke-linejoin": "round",
        });
      }
    }

    drawSeries((r) => (r.k_star_delta_present_applicable ? r.k_star_delta_present : null), T.indigo, 2.2, null);
    drawSeries((r) => (r.k_star_delta_spoken_applicable ? r.k_star_delta_spoken : null), T.viridian, 1.5, "4,3");
    drawSeries((r) => r.k_star_raw_present, T.stone, 1.4, "2,2");

    let rmsPath = "";
    rounds.forEach((r, idx) => {
      const v = Number(r.rms_delta_present || 0);
      rmsPath += (rmsPath ? " L " : "M ") + U.r2(xAt(idx)) + " " + U.r2(yRms(v));
    });
    if (rmsPath) {
      el(ink, "path", {
        d: rmsPath,
        fill: "none",
        stroke: T.ochre,
        "stroke-width": 1.2,
        "stroke-opacity": 0.85,
      });
    }

    rounds.forEach((r, idx) => {
      const x = xAt(idx);
      if (r.k_star_delta_present_applicable && r.k_star_delta_present != null) {
        el(ent, "circle", {
          cx: U.r2(x),
          cy: U.r2(yAt(Number(r.k_star_delta_present))),
          r: idx === nR - 1 ? 4.2 : 2.8,
          fill: T.indigo,
          stroke: T.paper,
          "stroke-width": 1.1,
        });
      }
      if (r.k_star_delta_spoken_applicable && r.k_star_delta_spoken != null) {
        el(ent, "circle", {
          cx: U.r2(x),
          cy: U.r2(yAt(Number(r.k_star_delta_spoken))),
          r: 2.3,
          fill: T.viridian,
        });
      }
    });

    const legY = 25;
    const legendItems = [
      { label: "K*_Δ Standing (present)", color: T.indigo, dash: null },
      { label: "K*_Δ Spoken (active turn)", color: T.viridian, dash: "4,3" },
      { label: "K*_raw", color: T.stone, dash: "2,2" },
      { label: "RMS Spread", color: T.ochre, dash: null },
    ];
    let lx = padL;
    legendItems.forEach((item) => {
      el(frame, "line", {
        x1: lx,
        y1: legY,
        x2: lx + 12,
        y2: legY,
        stroke: item.color,
        "stroke-width": 2,
        "stroke-dasharray": item.dash,
      });
      el(
        frame,
        "text",
        {
          x: lx + 16,
          y: legY + 3,
          fill: T.inkDim,
          "font-size": 8.0,
          "font-family": T.fontSans,
        },
        item.label
      );
      lx += 16 + item.label.length * 4.5 + 10;
    });
  }

  function renderPerspectivesPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const data = (opts && opts.prepared) || prepareChannelsData(bundle, state);
    const { w, h } = panelDims(panel, opts, 560, 420);
    const frame = panel.frameLayer;
    const ent = panel.entitiesLayer;
    const pal = channelPalette(T);

    el(
      frame,
      "text",
      {
        x: 4,
        y: 11,
        fill: T.inkMuted,
        "font-size": 8.6,
        "font-style": "italic",
        "font-family": T.fontSerif,
      },
      "Ranked by variance share (var). NNLS = share of consensus; sinθ ≈ 1.0 = orthogonal."
    );

    const persp = data.perspectives;
    if (!persp.length) {
      el(frame, "text", { x: w / 2, y: h / 2, fill: T.inkDim, "text-anchor": "middle", "font-size": 11 }, "No distinct perspectives extracted");
      return;
    }

    const padX = 6;
    const padT = 22;
    const padB = 8;
    const n = persp.length;
    const rowH = Math.max(40, Math.min(64, (h - padT - padB) / n));
    const maxVar = Math.max(0.15, ...persp.map((p) => Number(p.variance_share || 0)));

    persp.forEach((p, idx) => {
      const y = padT + idx * rowH;
      const col = pal[idx % pal.length];
      const vShare = Number(p.variance_share || 0);
      const nnlsW = Number(p.terminal_nnls_weight || 0);
      const glyph = p.is_procedural_heavy ? "✧" : "✦";
      const stCol = statusColor(p.lifecycle_status, T);

      el(frame, "line", {
        x1: padX,
        y1: U.r2(y + rowH - 2),
        x2: w - padX,
        y2: U.r2(y + rowH - 2),
        stroke: T.rule,
        "stroke-width": 0.5,
        "stroke-opacity": 0.75,
      });

      el(
        ent,
        "text",
        {
          x: padX,
          y: U.r2(y + 12),
          fill: col,
          "font-size": 10.2,
          "font-weight": "700",
          "font-family": T.fontSans,
        },
        glyph + " C" + p.channel_id + " · " + U.trunc(p.label, 34)
      );

      el(
        ent,
        "text",
        {
          x: w - padX,
          y: U.r2(y + 12),
          fill: stCol,
          "text-anchor": "end",
          "font-size": 8.3,
          "font-weight": "700",
          "font-family": T.fontMono,
        },
        String(p.lifecycle_status || "").toUpperCase()
      );

      const barX = padX;
      const barW = Math.max(60, w - padX * 2 - 154);
      const barY = y + 17;
      el(frame, "rect", {
        x: barX,
        y: U.r2(barY),
        width: U.r2(barW),
        height: 5.5,
        rx: 2,
        fill: T.panelAlt,
        stroke: T.rule,
        "stroke-width": 0.5,
      });
      el(ent, "rect", {
        x: barX,
        y: U.r2(barY),
        width: U.r2(Math.max(3, (vShare / maxVar) * barW)),
        height: 5.5,
        rx: 2,
        fill: col,
      });

      const carriers = (Array.isArray(p.carrier_speakers) ? p.carrier_speakers : [])
        .slice(0, 3)
        .map((s) => data.spkShortByName.get(s) || U.trunc(s, 11))
        .join(", ");
      const metaStr =
        "var " +
        Math.round(vShare * 100) +
        "% · NNLS " +
        Math.round(nnlsW * 100) +
        "% · sinθ " +
        U.fmt(p.orthogonality_sin_theta, 2);

      el(
        ent,
        "text",
        {
          x: barX + barW + 8,
          y: U.r2(barY + 5.5),
          fill: T.inkDim,
          "font-size": 7.9,
          "font-family": T.fontMono,
        },
        metaStr
      );

      el(
        ent,
        "text",
        {
          x: padX,
          y: U.r2(barY + 16),
          fill: T.inkMuted,
          "font-size": 8.0,
          "font-family": T.fontSans,
        },
        "R" +
          p.birth_round +
          "+ · Carriers: " +
          (carriers || "—") +
          (p.procedural_score >= 0.35 ? " · proc=" + U.fmt(p.procedural_score, 2) : "")
      );

      const quote = String(p.anchor_quote || "").trim();
      if (quote && rowH >= 48) {
        const qSpeaker = data.spkShortByName.get(p.anchor_speaker) || U.trunc(p.anchor_speaker || "", 12);
        const qLine = (qSpeaker ? qSpeaker + ": " : "") + "“" + U.trunc(quote, Math.floor((w - padX * 2) / 4.7)) + "”";
        el(
          ent,
          "text",
          {
            x: padX,
            y: U.r2(barY + 28),
            fill: T.inkDim,
            "font-size": 8.0,
            "font-style": "italic",
            "font-family": T.fontSerif,
          },
          qLine
        );
      }
    });
  }

  function renderSurvivalPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const data = (opts && opts.prepared) || prepareChannelsData(bundle, state);
    const { w, h } = panelDims(panel, opts, 600, 320);
    const frame = panel.frameLayer;
    const ink = panel.inkLayer;
    const pal = channelPalette(T);

    el(
      frame,
      "text",
      {
        x: 4,
        y: 11,
        fill: T.inkMuted,
        "font-size": 8.6,
        "font-style": "italic",
        "font-family": T.fontSerif,
      },
      "Share of the moving consensus centroid explained by each perspective (NNLS, sums to 100%)."
    );

    const rounds = data.rounds;
    const persp = data.perspectives;
    if (!rounds.length || !persp.length) {
      el(frame, "text", { x: w / 2, y: h / 2, fill: T.inkDim, "text-anchor": "middle", "font-size": 11 }, "Insufficient rounds for NNLS survival");
      return;
    }

    const legRowH = 13;
    const cols = Math.min(3, persp.length);
    const legRows = Math.ceil(persp.length / cols);
    const colW = (w - 16) / cols;
    persp.forEach((p, idx) => {
      const rIdx = Math.floor(idx / cols);
      const cIdx = idx % cols;
      const lx = 6 + cIdx * colW;
      const ly = 21 + rIdx * legRowH;
      const col = pal[idx % pal.length];
      el(frame, "rect", {
        x: U.r2(lx),
        y: U.r2(ly),
        width: 8,
        height: 8,
        rx: 1.5,
        fill: col,
        "fill-opacity": 0.85,
      });
      el(
        frame,
        "text",
        {
          x: U.r2(lx + 11),
          y: U.r2(ly + 7),
          fill: T.ink,
          "font-size": 7.9,
          "font-family": T.fontSans,
        },
        "C" + p.channel_id + " " + U.trunc(p.label, 17) + " (" + Math.round(Number(p.terminal_nnls_weight || 0) * 100) + "%)"
      );
    });

    const padL = 38;
    const padR = 16;
    const padT = 24 + legRows * legRowH + 4;
    const padB = 24;
    const pw = Math.max(80, w - padL - padR);
    const ph = Math.max(60, h - padT - padB);
    const nR = rounds.length;
    const xAt = (idx) => (nR === 1 ? padL + pw / 2 : padL + (idx / (nR - 1)) * pw);
    const yAt = (frac) => padT + ph - U.clamp(frac, 0, 1) * ph;

    el(frame, "rect", {
      x: padL,
      y: padT,
      width: pw,
      height: ph,
      fill: T.paper,
      stroke: T.rule,
      "stroke-width": 0.75,
    });

    const cumPrev = new Array(nR).fill(0);
    persp.forEach((p, cIdx) => {
      const cid = String(p.channel_id);
      const col = pal[cIdx % pal.length];
      const topPts = [];
      const botPts = [];
      for (let r = 0; r < nR; r++) {
        const wMap = rounds[r].nnls_weights || {};
        const val = Math.max(0, Number(wMap[cid] != null ? wMap[cid] : 0));
        const lo = cumPrev[r];
        const hi = Math.min(1.0, lo + val);
        cumPrev[r] = hi;
        topPts.push([xAt(r), yAt(hi)]);
        botPts.push([xAt(r), yAt(lo)]);
      }
      if (nR === 1) {
        const bx = padL + pw * 0.25;
        const bw = pw * 0.5;
        el(ink, "rect", {
          x: U.r2(bx),
          y: U.r2(topPts[0][1]),
          width: U.r2(bw),
          height: U.r2(Math.max(1, botPts[0][1] - topPts[0][1])),
          fill: col,
          "fill-opacity": 0.75,
        });
      } else {
        const poly =
          "M " +
          topPts.map((pt) => U.r2(pt[0]) + " " + U.r2(pt[1])).join(" L ") +
          " L " +
          botPts
            .slice()
            .reverse()
            .map((pt) => U.r2(pt[0]) + " " + U.r2(pt[1]))
            .join(" L ") +
          " Z";
        el(ink, "path", {
          d: poly,
          fill: col,
          "fill-opacity": 0.74,
          stroke: T.paper,
          "stroke-width": 0.8,
        });
      }
    });

    [0, 0.5, 1.0].forEach((v) => {
      el(
        frame,
        "text",
        {
          x: padL - 5,
          y: U.r2(yAt(v) + 3),
          fill: T.inkDim,
          "text-anchor": "end",
          "font-size": 8,
          "font-family": T.fontMono,
        },
        Math.round(v * 100) + "%"
      );
    });

    rounds.forEach((r, idx) => {
      if (nR <= 10 || idx === 0 || idx === nR - 1 || idx % Math.ceil(nR / 6) === 0) {
        el(
          frame,
          "text",
          {
            x: U.r2(xAt(idx)),
            y: padT + ph + 13,
            fill: T.inkDim,
            "text-anchor": "middle",
            "font-size": 8,
            "font-family": T.fontMono,
          },
          "R" + r.round_id
        );
      }
    });
  }

  function renderKeystonesPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const data = (opts && opts.prepared) || prepareChannelsData(bundle, state);
    const { w, h } = panelDims(panel, opts, 560, 320);
    const frame = panel.frameLayer;
    const ent = panel.entitiesLayer;

    el(
      frame,
      "text",
      {
        x: 4,
        y: 11,
        fill: T.inkMuted,
        "font-size": 8.6,
        "font-style": "italic",
        "font-family": T.fontSerif,
      },
      "Leave-one-out drop: +ΔK*_Δ = carries unique perspective; − = redundant echo."
    );

    const rows = data.leverage.slice(0, 9);
    if (!rows.length) {
      el(frame, "text", { x: w / 2, y: h / 2, fill: T.inkDim, "text-anchor": "middle", "font-size": 11 }, "Insufficient speakers for LOO leverage");
      return;
    }

    const padL = 94;
    const padR = 114;
    const padT = 30;
    const padB = 12;
    const pw = Math.max(80, w - padL - padR);
    const ph = Math.max(60, h - padT - padB);
    const rowH = ph / rows.length;

    const useDelta = rows.some((r) => r.delta_k_star_delta != null);
    const vals = rows.map((r) => Number(useDelta && r.delta_k_star_delta != null ? r.delta_k_star_delta : r.delta_k_star_raw || 0));
    const maxAbs = Math.max(0.25, ...vals.map((v) => Math.abs(v)));
    const hasNeg = vals.some((v) => v < -0.01);
    const zeroX = hasNeg ? padL + pw * 0.36 : padL + 2;

    el(frame, "line", {
      x1: U.r2(zeroX),
      y1: padT - 4,
      x2: U.r2(zeroX),
      y2: padT + ph,
      stroke: T.rule,
      "stroke-width": 1,
    });

    el(
      frame,
      "text",
      {
        x: U.r2(zeroX + 4),
        y: padT - 7,
        fill: T.inkDim,
        "font-size": 7.8,
        "font-family": T.fontMono,
      },
      useDelta ? "UNIQUE PERSPECTIVE (+ΔK*_Δ) →" : "UNIQUE CHANNEL (+ΔK*_raw) →"
    );

    rows.forEach((r, idx) => {
      const v = vals[idx];
      const y = padT + idx * rowH;
      const barH = Math.max(7, Math.min(13, rowH * 0.56));
      const barY = y + (rowH - barH) / 2;
      const col = v > 0.05 ? T.indigo : v < -0.02 ? T.stone : T.viridian;
      const shortName = data.spkShortByName.get(r.speaker) || U.trunc(r.speaker, 12);
      const posSpan = padL + pw - zeroX - 4;
      const negSpan = Math.max(10, zeroX - padL - 4);
      const bw = v >= 0 ? (Math.abs(v) / maxAbs) * posSpan : (Math.abs(v) / maxAbs) * negSpan;
      const bx = v >= 0 ? zeroX : zeroX - bw;

      el(
        ent,
        "text",
        {
          x: padL - 6,
          y: U.r2(barY + barH * 0.8),
          fill: T.ink,
          "text-anchor": "end",
          "font-size": 8.6,
          "font-family": T.fontSans,
        },
        shortName
      );

      el(ent, "rect", {
        x: U.r2(bx),
        y: U.r2(barY),
        width: U.r2(Math.max(1.5, bw)),
        height: U.r2(barH),
        rx: 1.5,
        fill: col,
        "fill-opacity": 0.86,
      });

      const roleShort =
        String(r.role || "").includes("Keystone")
          ? "KEYSTONE"
          : String(r.role || "").includes("Echo")
            ? "ECHO"
            : "BALANCED";
      const chTag = r.primary_channel_id != null ? " · C" + r.primary_channel_id : "";

      el(
        ent,
        "text",
        {
          x: padL + pw + 6,
          y: U.r2(barY + barH * 0.8),
          fill: col,
          "font-size": 8.0,
          "font-weight": "600",
          "font-family": T.fontMono,
        },
        signedFmt(v, 2) + " " + roleShort + chTag
      );
    });
  }

  function renderCore(bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const requestedCompact = String(cfg.density || "").trim().toLowerCase() === "compact";
    const requestedDossier = String(cfg.density || "").trim().toLowerCase() === "dossier";
    const width = Math.max(320, U.safeNum(cfg.width, 1200));
    const defaultH = requestedDossier ? 1160 : 760;
    const height = Math.max(240, U.safeNum(cfg.height, defaultH));
    const isDossier = requestedDossier || (!requestedCompact && height >= 940);
    const st = state || {};

    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "channels" });
    if (T.paper && T.paper !== T.bg) {
      el(svg, "rect", { x: 0, y: 0, width: U.r2(width), height: U.r2(height), fill: T.paper });
    }

    const data = prepareChannelsData(bundle, st);
    const s = data.summary || {};
    const m = width >= 960 ? 40 : 22;
    const cw = width - m * 2;
    const titleBase = String(data.meta.title || "Deliberation").trim();
    const kdTerm = s.terminal_k_star_delta != null ? U.fmt(s.terminal_k_star_delta, 2) : "n/a";
    const kRawTerm = U.fmt(s.terminal_k_star_raw != null ? s.terminal_k_star_raw : 1.0, 2);
    const regCol = regimeColor(data.regime, T);

    const kpis = [
      {
        label: "K*_Δ (DIM)",
        value: kdTerm,
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "K*_RAW",
        value: kRawTerm,
        accent: T.stone,
        valueColor: T.inkStrong,
      },
      {
        label: "PERSPECTIVES",
        value: String(s.n_perspectives != null ? s.n_perspectives : data.perspectives.length),
        accent: T.viridian,
        valueColor: T.inkStrong,
      },
      {
        label: "UNRECONCILED",
        value: String(s.n_unreconciled_perspectives != null ? s.n_unreconciled_perspectives : 0),
        accent: T.terracotta,
        valueColor: Number(s.n_unreconciled_perspectives || 0) > 0 ? T.terracotta : T.inkStrong,
      },
      {
        label: "REGIME",
        value: shortRegime(data.regime),
        accent: regCol,
        valueColor: regCol,
      },
    ];

    const domainTag = String(data.meta.domain || "DELIBERATION").toUpperCase();
    const mastBottom = Glyphs.drawMasthead(svg, width, {
      margin: m,
      plateId: "PLATE XXI",
      domainTag: domainTag + " · K-CHANNELS",
      title: "K-Channels Perspective Atlas",
      subtitle: titleBase + "  ·  Independent perspectives, survival & keystones",
      metaRight: "ENC: " + data.encoderId + " · N=" + (s.n_speakers || 0),
      kpis,
      kpiCellWidth: width >= 1140 ? 104 : 88,
    });

    const takeaway = buildExecutiveTakeaway(data);
    const bannerY = mastBottom + 8;
    const bannerH = 44;
    el(svg, "rect", {
      x: m,
      y: bannerY,
      width: cw,
      height: bannerH,
      rx: 3,
      fill: T.panelAlt,
      stroke: T.rule,
      "stroke-width": 0.75,
    });
    el(svg, "rect", {
      x: m,
      y: bannerY,
      width: 4,
      height: bannerH,
      rx: 1.5,
      fill: regCol,
    });
    const maxBannerChars = Math.floor((cw - 24) / 5.15);
    el(
      svg,
      "text",
      {
        x: m + 12,
        y: bannerY + 17,
        fill: T.inkStrong,
        "font-size": 9.8,
        "font-weight": "600",
        "font-family": T.fontSans,
      },
      U.trunc(takeaway.line1, maxBannerChars)
    );
    el(
      svg,
      "text",
      {
        x: m + 12,
        y: bannerY + 34,
        fill: T.inkMuted,
        "font-size": 9.2,
        "font-style": "italic",
        "font-family": T.fontSerif,
      },
      U.trunc(takeaway.line2, Math.floor((cw - 24) / 4.7))
    );

    const colophonReserve = 40;
    const topY = bannerY + bannerH + 14;
    const availH = Math.max(200, height - topY - colophonReserve);
    const colGap = 28;
    const leftW = Math.round((cw - colGap) * 0.49);
    const rightW = cw - colGap - leftW;
    const leftX = m;
    const rightX = leftX + leftW + colGap;
    const topAreaH = isDossier ? Math.round(availH * 0.55) : availH;

    const topA = Glyphs.drawSectionHeader(
      svg,
      leftX,
      topY,
      leftW,
      "A",
      "Perspective Trajectory & Spread Gate",
      "Standing vs. Spoken K*_Δ · RMS Spread"
    );
    const panelA = PanelEngine.createLayeredPanel(svg, {
      id: "channels-trajectory",
      x: leftX,
      y: topA,
      width: leftW,
      height: Math.max(160, topY + topAreaH - topA),
    });
    renderTrajectoryPanel(panelA, bundle, st, { prepared: data, inBroadsheet: true });

    const topB = Glyphs.drawSectionHeader(
      svg,
      rightX,
      topY,
      rightW,
      "B",
      "Named Perspective Basis",
      "✦ Substantive · ✧ Procedural · Top-M SVD"
    );
    const panelB = PanelEngine.createLayeredPanel(svg, {
      id: "channels-perspectives",
      x: rightX,
      y: topB,
      width: rightW,
      height: Math.max(160, topY + topAreaH - topB),
    });
    renderPerspectivesPanel(panelB, bundle, st, { prepared: data, inBroadsheet: true });

    if (isDossier) {
      const botY = topY + topAreaH + 16;
      const botH = Math.max(160, height - colophonReserve - botY);

      const topC = Glyphs.drawSectionHeader(
        svg,
        leftX,
        botY,
        leftW,
        "C",
        "Causal NNLS Conclusion Survival",
        "Normalized α_c(t) Share of Consensus"
      );
      const panelC = PanelEngine.createLayeredPanel(svg, {
        id: "channels-survival",
        x: leftX,
        y: topC,
        width: leftW,
        height: Math.max(120, botY + botH - topC),
      });
      renderSurvivalPanel(panelC, bundle, st, { prepared: data, inBroadsheet: true });

      const topD = Glyphs.drawSectionHeader(
        svg,
        rightX,
        botY,
        rightW,
        "D",
        "Channel Diversity Keystones (LOO)",
        "Unified Sign: + = Unique Perspective Carrier"
      );
      const panelD = PanelEngine.createLayeredPanel(svg, {
        id: "channels-keystones",
        x: rightX,
        y: topD,
        width: rightW,
        height: Math.max(120, botY + botH - topD),
      });
      renderKeystonesPanel(panelD, bundle, st, { prepared: data, inBroadsheet: true });
    }

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "GUIDE: K*_Δ = independent axes (encoder-invariant) · RMS = spread · NNLS = consensus share · Do not compare raw K* across encoders",
      "KLENS ARCHIVAL OBSERVATORY · PLATE XXI"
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
    Panels.register("channels", "trajectory", renderTrajectoryPanel, {
      title: "Perspective Trajectory & Spread Gate",
      letter: "A",
      rightNote: "K*_Δ · K*_raw · RMS",
      width: 620,
      height: 460,
    });
    Panels.register("channels", "perspectives", renderPerspectivesPanel, {
      title: "Named Perspective Basis",
      letter: "B",
      rightNote: "SVD + NNLS + sinθ",
      width: 580,
      height: 460,
    });
    Panels.register("channels", "survival", renderSurvivalPanel, {
      title: "Causal NNLS Conclusion Survival",
      letter: "C",
      rightNote: "α_c(t)",
      width: 620,
      height: 360,
    });
    Panels.register("channels", "keystones", renderKeystonesPanel, {
      title: "Channel Diversity Keystones (LOO)",
      letter: "D",
      rightNote: "ΔK*_Δ",
      width: 580,
      height: 360,
    });
  }

  return {
    render,
    renderTrajectoryPanel,
    renderPerspectivesPanel,
    renderSurvivalPanel,
    renderKeystonesPanel,
  };
});
