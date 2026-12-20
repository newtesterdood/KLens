(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.telemetry = mod;
  root.KLensLensTelemetry = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
  const Glyphs =
    root.KLensGlyphs || (typeof require === "function" ? require("../core/glyphs.js") : null);
  const PanelEngine =
    root.KLensPanelEngine ||
    (typeof require === "function" ? require("../core/panel_engine.js") : null);
  const Panels = root.KLensPanels || (PanelEngine && PanelEngine.Panels) || null;
  const T = Svg.THEME;
  const U = Svg.util;

  function mineralColor(idx) {
    const pal =
      Array.isArray(T.mineralPalette) && T.mineralPalette.length ? T.mineralPalette : T.palette;
    return pal[Math.abs(idx || 0) % pal.length];
  }

  function formatConfPct(wfConf) {
    if (wfConf == null || !Number.isFinite(Number(wfConf))) return "—";
    return Math.round(U.clamp(Number(wfConf), 0, 1) * 100) + "%";
  }

  function formatTcertShort(tCert, lam2) {
    if (lam2 != null && Number.isFinite(Number(lam2)) && Number(lam2) >= 0.999) return "∞";
    if (tCert == null || !Number.isFinite(Number(tCert)) || Number(tCert) >= 999) return "∞";
    return Math.round(Number(tCert)) + "r";
  }

  function formatTcertLong(tCert, lam2) {
    if (lam2 != null && Number.isFinite(Number(lam2)) && Number(lam2) >= 0.999) {
      return "Uncertified (|λ₂| ≥ 1)";
    }
    if (tCert == null || !Number.isFinite(Number(tCert)) || Number(tCert) >= 999) {
      return "Uncertified";
    }
    return Math.round(Number(tCert)) + " rounds";
  }

  function diamondPoints(cx, cy, r) {
    return (
      U.r2(cx) +
      "," +
      U.r2(cy - r) +
      " " +
      U.r2(cx + r) +
      "," +
      U.r2(cy) +
      " " +
      U.r2(cx) +
      "," +
      U.r2(cy + r) +
      " " +
      U.r2(cx - r) +
      "," +
      U.r2(cy)
    );
  }

  function addEmptyNotice(layer, ctx, x, y, w, h, message) {
    Svg.appendChild(
      layer,
      ctx.el("g", {}, [
        ctx.el("rect", {
          x: U.r2(x),
          y: U.r2(y),
          width: U.r2(w),
          height: U.r2(h),
          fill: T.strataWarm,
          "fill-opacity": 0.55,
          stroke: T.rule,
          "stroke-dasharray": "4 3",
          "stroke-width": 0.75,
        }),
        ctx.text(U.trunc(message || "Insufficient spectral telemetry", 76), {
          x: U.r2(x + w / 2),
          y: U.r2(y + h / 2),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": 11,
          fill: T.inkMuted,
        }),
      ])
    );
  }

  function normalizeEigenSpectrum(diag, rigor) {
    const raw =
      Array.isArray(diag.eigen_spectrum) && diag.eigen_spectrum.length
        ? diag.eigen_spectrum
        : Array.isArray(rigor.terminal_eigenvalues)
          ? rigor.terminal_eigenvalues
          : [];
    return raw
      .filter(Boolean)
      .map((e) => {
        const re = e.re != null ? U.safeNum(e.re, 0) : U.safeNum(e.real, 0);
        const im = e.im != null ? U.safeNum(e.im, 0) : U.safeNum(e.imag, 0);
        const mag = e.mag != null ? U.safeNum(e.mag, Math.hypot(re, im)) : Math.hypot(re, im);
        return {
          re,
          im,
          mag,
          is_bias: Boolean(e.is_bias),
          is_subdominant: Boolean(e.is_subdominant),
        };
      });
  }

  function prepareTelemetryData(bundle, state) {
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const summary = meta.summary || {};
    const lenses = b.lenses || {};
    const diag = lenses.diagnostic || {};
    const rigor = lenses.rigor || {};
    const pData = lenses.paths || {};
    const triad = lenses.triad || {};
    const roundsArr = Array.isArray(b.rounds) ? b.rounds : [];
    const speakersArr = Array.isArray(b.speakers) ? b.speakers : [];

    const profMap =
      Glyphs && typeof Glyphs.buildSpeakerProfileMap === "function"
        ? Glyphs.buildSpeakerProfileMap(b)
        : new Map();
    const speakerById = new Map();
    for (let i = 0; i < speakersArr.length; i++) {
      const s = speakersArr[i];
      if (s && s.id != null) speakerById.set(Number(s.id), s);
    }

    const focusSet = U.normalizeFocus(st.focus);
    const time = U.resolveTime(b, st);
    const eigs = normalizeEigenSpectrum(diag, rigor);

    const subEig = eigs.find((e) => e.is_subdominant) || null;
    const lam2 =
      diag.lambda_2 != null && Number.isFinite(Number(diag.lambda_2))
        ? Number(diag.lambda_2)
        : subEig
          ? subEig.mag
          : summary.final_lambda2 != null
            ? Number(summary.final_lambda2)
            : null;
    const tCert =
      diag.t_cert != null && Number.isFinite(Number(diag.t_cert))
        ? Number(diag.t_cert)
        : summary.final_t_cert_koopman != null
          ? Number(summary.final_t_cert_koopman)
          : null;
    const wfConf =
      rigor.walk_forward_confidence != null && Number.isFinite(Number(rigor.walk_forward_confidence))
        ? Number(rigor.walk_forward_confidence)
        : summary.final_walk_forward_confidence != null
          ? Number(summary.final_walk_forward_confidence)
          : null;
    const prunedL2 =
      diag.pruned_lambda_2 != null && Number.isFinite(Number(diag.pruned_lambda_2))
        ? Number(diag.pruned_lambda_2)
        : null;
    const prunedTcert =
      diag.pruned_t_cert != null && Number.isFinite(Number(diag.pruned_t_cert))
        ? Number(diag.pruned_t_cert)
        : null;
    const orthoZ =
      diag.outlier_score != null && Number.isFinite(Number(diag.outlier_score))
        ? Number(diag.outlier_score)
        : triad.orthogonal_z_score != null
          ? Number(triad.orthogonal_z_score)
          : null;
    const orthoSid = diag.orthogonal_speaker_id != null ? Number(diag.orthogonal_speaker_id) : null;
    const orthoProf = orthoSid != null ? profMap.get(orthoSid) || {} : {};
    const orthoName =
      (orthoProf && orthoProf.shortName) ||
      (diag.orthogonal_speaker ? U.trunc(diag.orthogonal_speaker, 14) : "—");
    const orthoIsProc = Boolean(orthoProf && orthoProf.isProcedural);

    const norms = Array.isArray(diag.disagreement_norms)
      ? diag.disagreement_norms.map((v) => U.safeNum(v, 0))
      : [];
    const horizon = Array.isArray(diag.forward_horizon) ? diag.forward_horizon : [];
    const epsilon = diag.epsilon != null ? U.safeNum(diag.epsilon, 0.05) : 0.05;
    const d0Norm = diag.d0_norm != null ? U.safeNum(diag.d0_norm, norms[0] || 1) : norms[0] || 1;

    const kSeries = Array.isArray(pData.k_star_series)
      ? pData.k_star_series
      : roundsArr.map((r) => r.k_star);
    const validK = kSeries.filter((v) => v != null && Number.isFinite(Number(v))).map(Number);
    const finalKStar = validK.length ? validK[validK.length - 1] : null;
    const finalSpread =
      summary.final_spread != null
        ? U.safeNum(summary.final_spread, 0)
        : roundsArr.length
          ? U.safeNum(roundsArr[roundsArr.length - 1].spread_D, 0)
          : null;
    const spreadRatio =
      summary.spread_ratio != null
        ? U.safeNum(summary.spread_ratio, 1)
        : summary.spread_ratio_final_to_init != null
          ? U.safeNum(summary.spread_ratio_final_to_init, 1)
          : 1;

    const rateSeries = roundsArr.map((r, i) => ({
      roundIdx: i,
      roundId: r.round_id != null ? Number(r.round_id) : i + 1,
      label: "R" + (r.round_id != null ? Number(r.round_id) : i + 1),
      rateR: U.safeNum(r.rate_r, 0),
      spreadD: U.safeNum(r.spread_D, 0),
      isPivot: Boolean(r.is_pivot),
    }));

    const speakerPaths = Array.isArray(pData.speaker_paths) ? pData.speaker_paths : [];
    const centroidPath = Array.isArray(pData.centroid_path) ? pData.centroid_path : [];
    const poles = pData.axis_poles || meta.axis_poles || {};
    const varExp = Array.isArray(pData.var_explained)
      ? pData.var_explained
      : Array.isArray(meta.pc_variance_explained)
        ? meta.pc_variance_explained
        : [];

    const nowIdx = Math.max(0, Math.min(time.nowIdx, Math.max(0, roundsArr.length - 1)));
    const manifoldItems = [];
    for (let idx = 0; idx < speakerPaths.length; idx++) {
      const sp = speakerPaths[idx] || {};
      const sid = sp.speaker_id != null ? Number(sp.speaker_id) : idx;
      const base = speakerById.get(sid) || {};
      const prof = profMap.get(sid) || {};
      const isProcedural = Boolean(prof.isProcedural);
      const isOrtho = Boolean(
        sp.is_orthogonal || (orthoSid != null && sid === orthoSid) || prof.isOrthogonal
      );
      const glyphRole = isProcedural
        ? "Procedural"
        : isOrtho && !isProcedural
          ? "Orthogonal"
          : prof.triadRole && prof.triadRole !== "Consensus"
            ? prof.triadRole
            : prof.role || base.base_triad_role || "Consensus";
      const roleCol =
        Glyphs && typeof Glyphs.roleColor === "function"
          ? Glyphs.roleColor(glyphRole, isProcedural)
          : mineralColor(idx);
      const color = isProcedural
        ? T.stone
        : isOrtho
          ? T.aubergine
          : String(glyphRole).toLowerCase().includes("contra")
            ? T.terracotta
            : String(glyphRole).toLowerCase().includes("out")
              ? T.ochre
              : prof.mineralColor || roleCol || mineralColor(idx);

      const rawPts = Array.isArray(sp.points) ? sp.points : [];
      const trail = [];
      let endPt = null;
      for (let j = 0; j < rawPts.length; j++) {
        const p = rawPts[j];
        if (!p || p.present === false) continue;
        const ri = p.round_index != null ? Number(p.round_index) : j;
        if (ri > nowIdx) continue;
        const x = Number(p.x);
        const y = Number(p.y);
        if (!Number.isFinite(x) || !Number.isFinite(y)) continue;
        const rec = { roundIdx: ri, x, y, spoken: p.spoken !== false, pull: U.safeNum(p.pull, 0) };
        trail.push(rec);
        endPt = rec;
      }
      if (!endPt) continue;
      manifoldItems.push({
        sid,
        idx,
        shortName: U.speakerName(
          { short_name: sp.short_name || base.short_name || prof.shortName, name: sp.name || base.name },
          13
        ),
        isProcedural,
        isOrtho,
        glyphRole,
        color,
        anchoringNorm: prof.anchoringNorm != null ? prof.anchoringNorm : 0.45,
        uptakeNorm: prof.uptakeNorm != null ? prof.uptakeNorm : 0.35,
        lowConfidence: Boolean(prof.lowConfidence),
        focused: focusSet.has(sid),
        dimmed: focusSet.size > 0 && !focusSet.has(sid),
        trail,
        endPt,
      });
    }

    const termCentroid =
      centroidPath[nowIdx] ||
      centroidPath[centroidPath.length - 1] || {
        x: manifoldItems.length
          ? manifoldItems.reduce((acc, m) => acc + m.endPt.x, 0) / manifoldItems.length
          : 0,
        y: manifoldItems.length
          ? manifoldItems.reduce((acc, m) => acc + m.endPt.y, 0) / manifoldItems.length
          : 0,
      };

    const onFocusSpeaker = typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null;
    const selectRound =
      typeof st.onSeekRound === "function"
        ? st.onSeekRound
        : typeof st.onSelectRound === "function"
          ? st.onSelectRound
          : null;

    let verdictTag = "METASTABLE";
    let verdictCol = T.ochre;
    let verdictBody = "Slow spectral decay; monitor deadlock threshold.";
    if (lam2 != null && lam2 >= 1.0) {
      verdictTag = "DIVERGING";
      verdictCol = T.terracotta;
      verdictBody =
        "Unstable Koopman mode (|λ₂| ≥ 1); spread widened " +
        U.fmt((spreadRatio - 1) * 100, 1) +
        "% without finite T_cert.";
    } else if (lam2 != null && lam2 < 0.85 && spreadRatio <= 0.95) {
      verdictTag = "CONVERGING";
      verdictCol = T.viridian;
      verdictBody =
        "Contractive spectral mode (|λ₂| < 0.85) paired with empirical spread compression.";
    } else if (lam2 != null && lam2 < 1.0) {
      verdictTag = spreadRatio > 1.04 ? "NEAR-DEADLOCK" : "SLOW DECAY";
      verdictCol = T.ochre;
      verdictBody =
        "Sub-unit |λ₂|=" +
        U.fmt(lam2, 3) +
        " projects " +
        formatTcertShort(tCert, lam2) +
        ", while spread ratio stands at " +
        U.fmt(spreadRatio, 2) +
        "×.";
    }

    return {
      meta,
      summary,
      diag,
      rigor,
      eigs,
      subEig,
      lam2,
      tCert,
      wfConf,
      prunedL2,
      prunedTcert,
      orthoZ,
      orthoName,
      orthoIsProc,
      norms,
      horizon,
      epsilon,
      d0Norm,
      finalKStar,
      finalSpread,
      spreadRatio,
      rateSeries,
      manifoldItems,
      termCentroid,
      poles,
      pc1Pct: varExp[0] != null ? Math.round(U.safeNum(varExp[0], 0) * 100) : null,
      pc2Pct: varExp[1] != null ? Math.round(U.safeNum(varExp[1], 0) * 100) : null,
      nRounds: Math.max(roundsArr.length, norms.length),
      nSpeakers: Math.max(speakersArr.length, manifoldItems.length),
      nowIdx,
      focusSet,
      onFocusSpeaker,
      selectRound,
      verdictTag,
      verdictCol,
      verdictBody,
    };
  }

  function renderUnitDiskPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isDossier = cfg.isDossier != null ? Boolean(cfg.isDossier) : h >= 300;
    const isPaper = T.name === "paper";
    const data = cfg.data || prepareTelemetryData(bundle, state);
    const eigs = data.eigs;

    if (!eigs.length) {
      panel.mountFrame("tel-disk-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No Koopman eigenvalue spectrum available");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    let maxMag = 1.16;
    for (let i = 0; i < eigs.length; i++) {
      const m = Math.max(eigs[i].mag, Math.hypot(eigs[i].re, eigs[i].im));
      if (m * 1.15 > maxMag) maxMag = m * 1.15;
    }

    const footH = isDossier ? 24 : 20;
    const padTop = 16;
    const padSide = 28;
    const availW = Math.max(120, w - padSide * 2);
    const availH = Math.max(110, h - padTop - footH - 12);
    const diskR = Math.max(46, Math.min(availW, availH) * 0.455);
    const cx = w * 0.5;
    const cy = padTop + availH * 0.52;
    const unitR = (1.0 / maxMag) * diskR;
    const mapRe = (re) => cx + (re / maxMag) * diskR;
    const mapIm = (im) => cy - (im / maxMag) * diskR;

    panel.mountFrame("tel-disk-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      Svg.appendChild(
        frame,
        ctx.el("circle", {
          cx: U.r2(cx),
          cy: U.r2(cy),
          r: U.r2(unitR),
          fill: T.viridianSoft,
          "fill-opacity": isPaper ? 0.52 : 0.36,
        })
      );

      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: U.r2(cx - diskR - 8),
          y1: U.r2(cy),
          x2: U.r2(cx + diskR + 8),
          y2: U.r2(cy),
          stroke: T.rule,
          "stroke-width": 0.75,
        })
      );
      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: U.r2(cx),
          y1: U.r2(cy - diskR - 6),
          x2: U.r2(cx),
          y2: U.r2(cy + diskR + 6),
          stroke: T.rule,
          "stroke-width": 0.75,
        })
      );

      Svg.appendChild(
        frame,
        ctx.el("circle", {
          cx: U.r2(cx),
          cy: U.r2(cy),
          r: U.r2(unitR * 0.5),
          fill: "none",
          stroke: T.rule,
          "stroke-dasharray": "2 2.5",
          "stroke-width": 0.65,
        })
      );
      Svg.appendChild(
        frame,
        ctx.el("circle", {
          cx: U.r2(cx),
          cy: U.r2(cy),
          r: U.r2(unitR * 0.85),
          fill: "none",
          stroke: T.ochre,
          "stroke-opacity": 0.48,
          "stroke-dasharray": "3 2.5",
          "stroke-width": 0.75,
        })
      );
      Svg.appendChild(
        frame,
        ctx.el("circle", {
          cx: U.r2(cx),
          cy: U.r2(cy),
          r: U.r2(unitR),
          fill: "none",
          stroke: T.inkMuted,
          "stroke-width": 1.05,
        })
      );

      for (let deg = 0; deg < 360; deg += 15) {
        const ang = (deg * Math.PI) / 180;
        const isCard = deg % 90 === 0;
        const isMed = deg % 30 === 0;
        const tIn = unitR - (isCard ? 5.2 : isMed ? 3.5 : 2.1);
        const tOut = unitR + (isCard ? 3.0 : isMed ? 1.8 : 1.0);
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(cx + Math.cos(ang) * tIn),
            y1: U.r2(cy + Math.sin(ang) * tIn),
            x2: U.r2(cx + Math.cos(ang) * tOut),
            y2: U.r2(cy + Math.sin(ang) * tOut),
            stroke: isCard ? T.ink : T.inkFaint,
            "stroke-width": isCard ? 1.05 : isMed ? 0.75 : 0.55,
            "stroke-opacity": isCard ? 0.9 : 0.62,
          })
        );
      }

      const axFs = isDossier ? 8.2 : 7.5;
      Svg.appendChild(
        frame,
        ctx.text("+1", {
          x: U.r2(cx + unitR + 8),
          y: U.r2(cy + 13),
          className: "k-mono",
          "font-size": axFs,
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("−1", {
          x: U.r2(cx - unitR - 8),
          y: U.r2(cy - 6),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": axFs,
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("+i", {
          x: U.r2(cx + 7),
          y: U.r2(cy - unitR - 5),
          className: "k-mono",
          "font-size": axFs,
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("−i", {
          x: U.r2(cx + 7),
          y: U.r2(cy + unitR + 11),
          className: "k-mono",
          "font-size": axFs,
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("0.5", {
          x: U.r2(cx - unitR * 0.5 + 3),
          y: U.r2(cy + 10),
          className: "k-mono",
          "font-size": 7.0,
          fill: T.inkFaint,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("0.85", {
          x: U.r2(cx - unitR * 0.85 * 0.707 + 4),
          y: U.r2(cy + unitR * 0.85 * 0.707 - 3),
          className: "k-mono",
          "font-size": 7.0,
          fill: T.ochre,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("Re(λ)", {
          x: U.r2(w - 10),
          y: U.r2(cy - 6),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.4,
          fill: T.inkFaint,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("Im(λ)", {
          x: U.r2(cx - 6),
          y: U.r2(13),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.4,
          fill: T.inkFaint,
        })
      );

      const ly = h - footH * 0.45;
      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: 12,
          y1: U.r2(h - footH),
          x2: U.r2(w - 12),
          y2: U.r2(h - footH),
          stroke: T.ruleSoft,
          "stroke-width": 0.7,
        })
      );
      const lfs = isDossier ? 7.9 : 7.2;
      let lx = 14;
      Svg.appendChild(
        frame,
        ctx.el("circle", {
          cx: U.r2(lx + 3.5),
          cy: U.r2(ly),
          r: 3.1,
          fill: T.paper,
          stroke: T.stone,
          "stroke-width": 1.35,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("λ₁ bias", {
          x: U.r2(lx + 10),
          y: U.r2(ly),
          dy: "0.35em",
          className: "k-sans",
          "font-size": lfs,
          fill: T.inkMuted,
        })
      );
      lx += 52;
      Svg.appendChild(
        frame,
        ctx.el("path", {
          d: Glyphs.fourPointStarPath(lx + 4, ly, 4.4, 1.5),
          fill: data.lam2 != null && data.lam2 >= 1 ? T.terracotta : T.aubergine,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("λ₂ subdom", {
          x: U.r2(lx + 11),
          y: U.r2(ly),
          dy: "0.35em",
          className: "k-sans",
          "font-size": lfs,
          fill: T.inkMuted,
        })
      );
      lx += 68;
      Svg.appendChild(
        frame,
        ctx.el("circle", {
          cx: U.r2(lx + 3),
          cy: U.r2(ly),
          r: 2.7,
          fill: T.indigo,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("Inner · Chord = conj", {
          x: U.r2(lx + 9),
          y: U.r2(ly),
          dy: "0.35em",
          className: "k-sans",
          "font-size": lfs,
          fill: T.inkMuted,
        })
      );
    });

    panel.clearInk();
    const activeIds = [];
    const pairedIdx = new Set();
    const chords = [];

    for (let i = 0; i < eigs.length; i++) {
      if (pairedIdx.has(i) || Math.abs(eigs[i].im) < 1e-3) continue;
      for (let j = i + 1; j < eigs.length; j++) {
        if (pairedIdx.has(j)) continue;
        if (Math.abs(eigs[i].re - eigs[j].re) < 2e-3 && Math.abs(eigs[i].im + eigs[j].im) < 2e-3) {
          pairedIdx.add(i);
          pairedIdx.add(j);
          chords.push([eigs[i], eigs[j]]);
          break;
        }
      }
    }

    const sub = data.subEig;
    const subCol = sub && sub.mag >= 1.0 ? T.terracotta : T.aubergine;

    panel.appendInk("tel-disk-chords", (ink) => {
      for (let i = 0; i < chords.length; i++) {
        const a = chords[i][0];
        const b = chords[i][1];
        Svg.appendChild(
          ink,
          ctx.el("line", {
            x1: U.r2(mapRe(a.re)),
            y1: U.r2(mapIm(a.im)),
            x2: U.r2(mapRe(b.re)),
            y2: U.r2(mapIm(b.im)),
            stroke: T.indigo,
            "stroke-opacity": 0.42,
            "stroke-width": 1.05,
            "stroke-dasharray": "2.5 2.5",
          })
        );
      }

      if (sub) {
        const sx = mapRe(sub.re);
        const sy = mapIm(sub.im);
        const subRadPx = (sub.mag / maxMag) * diskR;
        Svg.appendChild(
          ink,
          ctx.el("circle", {
            cx: U.r2(cx),
            cy: U.r2(cy),
            r: U.r2(subRadPx),
            fill: "none",
            stroke: subCol,
            "stroke-opacity": 0.48,
            "stroke-width": 1.05,
            "stroke-dasharray": "3.5 2.5",
          })
        );
        Svg.appendChild(
          ink,
          ctx.el("line", {
            x1: U.r2(cx),
            y1: U.r2(cy),
            x2: U.r2(sx),
            y2: U.r2(sy),
            stroke: subCol,
            "stroke-opacity": 0.72,
            "stroke-width": 1.15,
            "stroke-dasharray": "3 2",
          })
        );
      }
    });

    const hasExplicitBias = eigs.some((e) => e.is_bias);
    if (!hasExplicitBias) {
      const bx = mapRe(1.0);
      const by = mapIm(0.0);
      activeIds.push("eig:bias-ref");
      panel.syncEntity("eig:bias-ref", { x: bx, y: by, contentKey: T.name }, (g) => {
        Svg.appendChild(
          g,
          ctx.el("circle", {
            cx: 0,
            cy: 0,
            r: 4.3,
            fill: T.paper,
            stroke: T.stone,
            "stroke-width": 1.5,
          })
        );
      });
    }

    const obstacles = [
      { x: cx - 10, y: cy - 10, w: 20, h: 20 },
      { x: cx + unitR + 4, y: cy + 3, w: 22, h: 16 },
      { x: cx - unitR - 26, y: cy - 16, w: 22, h: 16 },
    ];
    for (let i = 0; i < eigs.length; i++) {
      const ev = eigs[i];
      const ex = mapRe(ev.re);
      const ey = mapIm(ev.im);
      const eid = "eig:" + i;
      activeIds.push(eid);
      obstacles.push({ x: ex - 7, y: ey - 7, w: 14, h: 14 });

      panel.syncEntity(
        eid,
        {
          x: ex,
          y: ey,
          contentKey: T.name + ":" + (ev.is_subdominant ? "s" : ev.is_bias ? "b" : "i"),
        },
        (g) => {
          if (ev.is_bias) {
            Svg.appendChild(
              g,
              ctx.el("circle", {
                cx: 0,
                cy: 0,
                r: 4.5,
                fill: T.paper,
                stroke: T.stone,
                "stroke-width": 1.6,
              })
            );
          } else if (ev.is_subdominant) {
            Svg.appendChild(
              g,
              ctx.el("circle", {
                cx: 0,
                cy: 0,
                r: 8.2,
                fill: "none",
                stroke: subCol,
                "stroke-opacity": 0.55,
                "stroke-width": 1.1,
              })
            );
            Svg.appendChild(
              g,
              ctx.el("path", {
                d: Glyphs.fourPointStarPath(0, 0, 6.4, 2.2),
                fill: subCol,
                stroke: T.paper,
                "stroke-width": 0.65,
              })
            );
          } else {
            Svg.appendChild(
              g,
              ctx.el("circle", {
                cx: 0,
                cy: 0,
                r: isDossier ? 3.5 : 3.0,
                fill: T.indigo,
                "fill-opacity": 0.88,
                stroke: T.paper,
                "stroke-width": 0.85,
              })
            );
          }
        }
      );
    }

    if (sub) {
      const sx = mapRe(sub.re);
      const sy = mapIm(sub.im);
      const tagTxt = "✦ |λ₂|=" + U.fmt(sub.mag, 3);
      const tagFs = isDossier ? 8.6 : 7.9;
      const tagW = Math.ceil(U.approxTextWidth(tagTxt, tagFs, true) + 10);
      const tagH = 17;
      const labelBox = Glyphs.solveBoxLabels(
        [
          {
            ax: sx,
            ay: sy,
            w: tagW,
            h: tagH,
            priority: 100,
            preferredAngles: [-35, -55, -135, -110, 45, 135],
          },
        ],
        { x: 10, y: 12, w: w - 20, h: h - footH - 18 },
        obstacles
      )[0];
      if (labelBox) {
        const bx = labelBox.box;
        activeIds.push("eig:sub-lbl");
        panel.syncEntity("eig:sub-lbl", { x: 0, y: 0, contentKey: tagTxt + ":" + T.name }, (g) => {
          const ex = U.clamp(sx, bx.x + 3, bx.x + bx.w - 3);
          const ey = U.clamp(sy, bx.y + 3, bx.y + bx.h - 3);
          Glyphs.curvedLeader(g, sx, sy, ex, ey, subCol);
          Svg.appendChild(
            g,
            ctx.el("rect", {
              x: U.r2(bx.x),
              y: U.r2(bx.y),
              width: U.r2(bx.w),
              height: U.r2(bx.h),
              rx: 2,
              fill: T.paper,
              "fill-opacity": 0.94,
              stroke: subCol,
              "stroke-width": 0.85,
            })
          );
          Svg.appendChild(
            g,
            ctx.text(tagTxt, {
              x: U.r2(bx.x + bx.w / 2),
              y: U.r2(bx.y + bx.h / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": tagFs,
              "font-weight": "700",
              fill: subCol,
            })
          );
        });
      }
    }

    panel.pruneEntities(activeIds);
  }

  function renderDecayEnvelopePanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isDossier = cfg.isDossier != null ? Boolean(cfg.isDossier) : h >= 300;
    const isPaper = T.name === "paper";
    const data = cfg.data || prepareTelemetryData(bundle, state);
    const norms = data.norms;
    const horizon = data.horizon;

    if (!norms.length && !horizon.length) {
      panel.mountFrame("tel-decay-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No disagreement norm decay series available");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const nObs = Math.max(1, norms.length);
    const maxK = horizon.length ? Math.max(...horizon.map((pt) => U.safeNum(pt.k, 0))) : 8;
    const totalSteps = nObs - 1 + maxK;

    const allVals = [0, data.epsilon];
    norms.forEach((v) => allVals.push(v));
    horizon.forEach((pt) => {
      if (pt && Number.isFinite(Number(pt.projected))) allVals.push(Number(pt.projected));
      if (pt && Number.isFinite(Number(pt.from_terminal))) allVals.push(Number(pt.from_terminal));
    });
    const yMin = 0;
    const yMax = Math.max(0.5, Math.max(...allVals) * 1.14);

    const guardH = isDossier ? 28 : 24;
    const pX = 46;
    const pY = guardH + 10;
    const pW = Math.max(120, w - pX - 20);
    const pH = Math.max(70, h - pY - 40);

    const mapX = (step) => (totalSteps <= 0 ? pX : pX + (step / totalSteps) * pW);
    const mapY = (v) => pY + pH - ((U.clamp(v, yMin, yMax) - yMin) / (yMax - yMin || 1)) * pH;
    const termX = mapX(nObs - 1);
    const epsY = mapY(data.epsilon);

    const projCol =
      data.lam2 != null && data.lam2 >= 1.0
        ? T.terracotta
        : data.lam2 != null && data.lam2 >= 0.85
          ? T.ochre
          : T.viridian;
    const wfPct = formatConfPct(data.wfConf);
    const wfLow = data.wfConf != null && data.wfConf < 0.5;
    const guardCol = wfLow ? T.ochre : T.viridian;

    panel.mountFrame("tel-decay-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      Svg.appendChild(
        frame,
        ctx.el("rect", {
          x: U.r2(pX),
          y: 6,
          width: U.r2(pW),
          height: U.r2(guardH - 4),
          fill: wfLow ? T.ochreSoft : T.viridianSoft,
          "fill-opacity": isPaper ? 0.65 : 0.42,
          stroke: guardCol,
          "stroke-opacity": 0.55,
          "stroke-width": 0.75,
        })
      );
      const guardMidY = 6 + (guardH - 4) / 2;
      const gFs = isDossier ? 8.3 : 7.5;
      Svg.appendChild(
        frame,
        ctx.el("circle", {
          cx: U.r2(pX + 9),
          cy: U.r2(guardMidY),
          r: 2.8,
          fill: guardCol,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("T_cert: " + formatTcertLong(data.tCert, data.lam2) + "  ·  WF Fit Conf: " + wfPct, {
          x: U.r2(pX + 17),
          y: U.r2(guardMidY),
          dy: "0.35em",
          className: "k-mono",
          "font-size": gFs,
          "font-weight": "700",
          fill: T.inkStrong,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text(wfLow ? "EPISTEMIC GUARD · LOW WF" : "KHAN & DEY GUARD", {
          x: U.r2(pX + pW - 8),
          y: U.r2(guardMidY),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": gFs - 0.6,
          "font-weight": "700",
          "letter-spacing": "0.06em",
          fill: guardCol,
        })
      );

      Svg.appendChild(
        frame,
        ctx.el("rect", {
          x: U.r2(termX),
          y: U.r2(pY),
          width: U.r2(Math.max(0, pX + pW - termX)),
          height: U.r2(pH),
          fill: T.strataWarm,
          "fill-opacity": isPaper ? 0.68 : 0.45,
        })
      );

      U.niceTicks(yMin, yMax, 5).forEach((tv) => {
        const gy = mapY(tv);
        if (gy < pY - 2 || gy > pY + pH + 2) return;
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(pX),
            y1: U.r2(gy),
            x2: U.r2(pX + pW),
            y2: U.r2(gy),
            stroke: T.ruleSoft,
            "stroke-width": 0.7,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text(U.fmt(tv, 2), {
            x: U.r2(pX - 7),
            y: U.r2(gy),
            dy: "0.35em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 8.0,
            fill: T.inkFaint,
          })
        );
      });

      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: U.r2(pX),
          y1: U.r2(epsY),
          x2: U.r2(pX + pW),
          y2: U.r2(epsY),
          stroke: T.viridian,
          "stroke-width": 1.15,
          "stroke-dasharray": "4 3",
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("ε = " + U.fmt(data.epsilon, 2) + " target", {
          x: U.r2(pX + pW - 6),
          y: U.r2(epsY - 5),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.6,
          "font-weight": "700",
          fill: T.viridian,
        })
      );

      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: U.r2(termX),
          y1: U.r2(pY),
          x2: U.r2(termX),
          y2: U.r2(pY + pH),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.35,
          "stroke-dasharray": "3 2",
          "stroke-width": 1.0,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("HORIZON (+k)", {
          x: U.r2(termX + 6),
          y: U.r2(pY + 11),
          className: "k-mono",
          "font-size": 7.2,
          "font-weight": "700",
          "letter-spacing": "0.06em",
          fill: T.inkFaint,
        })
      );

      Svg.appendChild(
        frame,
        ctx.el("rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(pH),
          fill: "none",
          stroke: T.rule,
          "stroke-width": 0.75,
        })
      );

      const ly = h - 9;
      let lx = pX;
      const lfs = isDossier ? 8.0 : 7.3;
      const legs = [
        { col: T.indigo, dash: null, label: "Observed ||D(t)||" },
        { col: T.aubergine, dash: "2 2.5", label: "|λ₂|^k · d₀ (k=0..8)" },
        { col: projCol, dash: "5 3", label: "Forecast |λ₂|^k · D(T)" },
      ];
      for (let i = 0; i < legs.length; i++) {
        const lg = legs[i];
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(lx),
            y1: U.r2(ly),
            x2: U.r2(lx + 14),
            y2: U.r2(ly),
            stroke: lg.col,
            "stroke-width": 1.8,
            "stroke-dasharray": lg.dash,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text(lg.label, {
            x: U.r2(lx + 18),
            y: U.r2(ly),
            dy: "0.35em",
            className: "k-sans",
            "font-size": lfs,
            fill: T.inkMuted,
          })
        );
        lx += 18 + U.approxTextWidth(lg.label, lfs, false) + 15;
      }
    });

    panel.clearInk();
    panel.appendInk("tel-decay-series", (ink) => {
      const obsPts = norms.map((v, i) => [mapX(i), mapY(v)]);

      const d0Pts = horizon
        .filter((pt) => pt && Number.isFinite(Number(pt.k)) && Number.isFinite(Number(pt.projected)))
        .map((pt) => [mapX(U.clamp(Number(pt.k), 0, totalSteps)), mapY(Number(pt.projected))]);
      if (d0Pts.length >= 2) {
        Svg.appendChild(
          ink,
          ctx.el("path", {
            d: U.polylinePath(d0Pts),
            fill: "none",
            stroke: T.aubergine,
            "stroke-opacity": 0.72,
            "stroke-width": 1.45,
            "stroke-dasharray": "2.4 2.6",
          })
        );
      }

      const termPts = horizon
        .filter((pt) => pt && Number.isFinite(Number(pt.k)) && Number.isFinite(Number(pt.from_terminal)))
        .map((pt) => [mapX(nObs - 1 + Number(pt.k)), mapY(Number(pt.from_terminal))]);
      if (termPts.length >= 2) {
        Svg.appendChild(
          ink,
          ctx.el("path", {
            d: U.polylinePath(termPts),
            fill: "none",
            stroke: projCol,
            "stroke-width": 2.0,
            "stroke-dasharray": "5 3",
          })
        );
        const lastP = termPts[termPts.length - 1];
        const lastVal = horizon[horizon.length - 1].from_terminal;
        Svg.appendChild(
          ink,
          ctx.text(U.fmt(lastVal, 2), {
            x: U.r2(lastP[0] - 2),
            y: U.r2(Math.max(pY + 12, lastP[1] - 11)),
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 8.0,
            "font-weight": "700",
            fill: projCol,
          })
        );
      }

      if (obsPts.length >= 2) {
        Svg.appendChild(
          ink,
          ctx.el("path", {
            d: U.polylinePath(obsPts),
            fill: "none",
            stroke: T.indigo,
            "stroke-width": 2.3,
            "stroke-linejoin": "round",
          })
        );
      }

      const nowStep = U.clamp(data.nowIdx, 0, nObs - 1);
      if (nowStep < nObs - 1) {
        const nx = mapX(nowStep);
        Svg.appendChild(
          ink,
          ctx.el("line", {
            x1: U.r2(nx),
            y1: U.r2(pY),
            x2: U.r2(nx),
            y2: U.r2(pY + pH),
            stroke: T.ochre,
            "stroke-opacity": 0.72,
            "stroke-dasharray": "3 2",
            "stroke-width": 1.1,
          })
        );
      }

      const tickSteps = [];
      const obsSample = U.sampleIndices(nObs, 5, [0, nObs - 1]);
      obsSample.forEach((i) => tickSteps.push({ step: i, label: "R" + (i + 1), isFut: false }));
      [2, 4, 6, 8].forEach((k) => {
        if (k <= maxK) tickSteps.push({ step: nObs - 1 + k, label: "+" + k, isFut: true });
      });

      let lastTickX = -1e9;
      tickSteps.forEach((ts) => {
        const tx = mapX(ts.step);
        if (tx - lastTickX < 26) return;
        lastTickX = tx;
        const attrs =
          !ts.isFut && data.selectRound
            ? { className: "k-hit", onClick: () => data.selectRound(ts.step) }
            : {};
        Svg.appendChild(
          ink,
          ctx.text(
            ts.label,
            Object.assign(
              {
                x: U.r2(tx),
                y: U.r2(pY + pH + 13),
                "text-anchor": "middle",
                className: "k-mono",
                "font-size": 8.0,
                "font-weight": !ts.isFut && ts.step === nowStep ? "700" : "500",
                fill: ts.isFut ? T.inkFaint : ts.step === nowStep ? T.indigo : T.inkMuted,
              },
              attrs
            )
          )
        );
      });
    });

    const activeIds = [];
    for (let i = 0; i < norms.length; i++) {
      const eid = "norm:" + i;
      activeIds.push(eid);
      const isEnd = i === norms.length - 1;
      panel.syncEntity(eid, { x: mapX(i), y: mapY(norms[i]), contentKey: T.name + ":" + (isEnd ? 1 : 0) }, (g) => {
        Svg.appendChild(
          g,
          ctx.el("circle", {
            cx: 0,
            cy: 0,
            r: isEnd ? 4.0 : 2.9,
            fill: T.indigo,
            stroke: T.strata,
            "stroke-width": 1.0,
          })
        );
      });
    }
    panel.pruneEntities(activeIds);
  }

  function renderPcaSnapshotPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isDossier = cfg.isDossier != null ? Boolean(cfg.isDossier) : h >= 380;
    const data = cfg.data || prepareTelemetryData(bundle, state);
    const items = data.manifoldItems;

    if (!items.length) {
      panel.mountFrame("tel-pca-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No PC1 × PC2 manifold positions available");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const showFullKey = isDossier && h >= 400 && w >= 460;
    const keyH = showFullKey ? 68 : 22;
    const padX = 16;
    const pX = padX + 20;
    const pY = 22;
    const pW = Math.max(140, w - padX * 2 - 24);
    const pH = Math.max(120, h - pY - 22 - keyH);
    const plotBounds = { x: pX, y: pY, w: pW, h: pH };

    const allX = [U.safeNum(data.termCentroid.x, 0)];
    const allY = [U.safeNum(data.termCentroid.y, 0)];
    for (let i = 0; i < items.length; i++) {
      for (let j = 0; j < items[i].trail.length; j++) {
        allX.push(items[i].trail[j].x);
        allY.push(items[i].trail[j].y);
      }
    }
    let minX = Math.min(...allX);
    let maxX = Math.max(...allX);
    let minY = Math.min(...allY);
    let maxY = Math.max(...allY);
    if (maxX - minX < 0.4) {
      minX -= 0.5;
      maxX += 0.5;
    }
    if (maxY - minY < 0.4) {
      minY -= 0.5;
      maxY += 0.5;
    }
    const padDX = (maxX - minX) * 0.16;
    const padDY = (maxY - minY) * 0.18;
    const xMin = minX - padDX;
    const xMax = maxX + padDX;
    const yMin = minY - padDY;
    const yMax = maxY + padDY;

    const mapX = (vx) => pX + ((vx - xMin) / (xMax - xMin || 1)) * pW;
    const mapY = (vy) => pY + pH - ((vy - yMin) / (yMax - yMin || 1)) * pH;
    const cSx = mapX(U.safeNum(data.termCentroid.x, 0));
    const cSy = mapY(U.safeNum(data.termCentroid.y, 0));

    let sumSqR = 0;
    for (let i = 0; i < items.length; i++) {
      const dx = mapX(items[i].endPt.x) - cSx;
      const dy = mapY(items[i].endPt.y) - cSy;
      sumSqR += dx * dx + dy * dy;
    }
    const rmsPx = Math.max(24, Math.sqrt(sumSqR / Math.max(1, items.length)));
    const maxRingR = Math.min(pW, pH) * 0.46;

    panel.mountFrame("tel-pca-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      if (xMin <= 0 && xMax >= 0) {
        const zx = mapX(0);
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(zx),
            y1: U.r2(pY),
            x2: U.r2(zx),
            y2: U.r2(pY + pH),
            stroke: T.ruleSoft,
            "stroke-width": 0.75,
            "stroke-dasharray": "2.5 2.5",
          })
        );
      }
      if (yMin <= 0 && yMax >= 0) {
        const zy = mapY(0);
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(pX),
            y1: U.r2(zy),
            x2: U.r2(pX + pW),
            y2: U.r2(zy),
            stroke: T.ruleSoft,
            "stroke-width": 0.75,
            "stroke-dasharray": "2.5 2.5",
          })
        );
      }

      Svg.appendChild(
        frame,
        ctx.el("rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(pH),
          fill: "none",
          stroke: T.rule,
          "stroke-width": 0.75,
        })
      );

      const poleFs = isDossier ? 7.9 : 7.2;
      const pc1Lbl = "PC1" + (data.pc1Pct != null ? " (" + data.pc1Pct + "%)" : "");
      const pc2Lbl = "PC2" + (data.pc2Pct != null ? " (" + data.pc2Pct + "%)" : "");
      const xNeg = data.poles.x_neg ? "← " + U.trunc(data.poles.x_neg, 20) : "← " + pc1Lbl + " −";
      const xPos = data.poles.x_pos ? U.trunc(data.poles.x_pos, 20) + " →" : pc1Lbl + " + →";
      const zPos = data.poles.z_pos ? "↑ " + U.trunc(data.poles.z_pos, 22) : "↑ " + pc2Lbl + " +";
      const zNeg = data.poles.z_neg ? "↓ " + U.trunc(data.poles.z_neg, 22) : "↓ " + pc2Lbl + " −";

      Svg.appendChild(
        frame,
        ctx.text(zPos, {
          x: U.r2(pX + pW / 2),
          y: U.r2(pY - 7),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": poleFs,
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text(xNeg, {
          x: U.r2(pX),
          y: U.r2(pY + pH + 13),
          className: "k-mono",
          "font-size": poleFs,
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text(xPos, {
          x: U.r2(pX + pW),
          y: U.r2(pY + pH + 13),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": poleFs,
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text(zNeg, {
          x: U.r2(pX + pW / 2),
          y: U.r2(pY + pH + 13),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": poleFs - 0.3,
          fill: T.inkFaint,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text(pc2Lbl, {
          x: U.r2(pX - 10),
          y: U.r2(pY + pH / 2),
          "text-anchor": "middle",
          transform: "rotate(-90 " + U.r2(pX - 10) + " " + U.r2(pY + pH / 2) + ")",
          className: "k-mono",
          "font-size": poleFs - 0.2,
          fill: T.inkFaint,
        })
      );

      if (showFullKey && Glyphs && typeof Glyphs.drawLupiGlyphKey === "function") {
        Glyphs.drawLupiGlyphKey(frame, 14, h - keyH + 2, w - 28, {
          arcLabel: "Outer arc = Prior anchoring",
          auraLabel: "Halo = Uptake / decoupling",
          stateLabel: "Solid = Active · Hollow = SOM+ carry",
          showRoles: true,
          showProcedural: true,
        });
      } else {
        const ky = h - 10;
        Svg.appendChild(
          frame,
          ctx.text("Voice Glyphs: ● Consensus · ▲ Contrarian · ◆ Outlier · ✦ Orthogonal · ✧ Procedural Chair", {
            x: U.r2(pX),
            y: U.r2(ky),
            className: "k-sans",
            "font-size": 7.5,
            fill: T.inkMuted,
          })
        );
      }
    });

    panel.clearInk();
    panel.appendInk("tel-pca-contours-trails", (ink) => {
      const clipId = "klens-tel-pca-clip";
      const defs = ctx.el("defs", {}, [
        ctx.el("clipPath", { id: clipId }, [
          ctx.el("rect", {
            x: U.r2(pX),
            y: U.r2(pY),
            width: U.r2(pW),
            height: U.r2(pH),
          }),
        ]),
      ]);
      Svg.appendChild(ink, defs);
      const clipped = ctx.el("g", { "clip-path": "url(#" + clipId + ")" });

      let prevRingR = 0;
      [0.5, 1.0, 1.5].forEach((mult) => {
        const rr = Math.min(maxRingR, rmsPx * mult);
        if (rr < 10 || rr - prevRingR < 16) return;
        prevRingR = rr;
        Svg.appendChild(
          clipped,
          ctx.el("circle", {
            cx: U.r2(cSx),
            cy: U.r2(cSy),
            r: U.r2(rr),
            fill: mult === 0.5 ? T.indigo : "none",
            "fill-opacity": mult === 0.5 ? 0.04 : 0,
            stroke: T.indigo,
            "stroke-opacity": mult === 1.0 ? 0.24 : 0.14,
            "stroke-width": mult === 1.0 ? 0.9 : 0.7,
            "stroke-dasharray": "3 3",
          })
        );
        if (cSx + rr < pX + pW - 22) {
          Svg.appendChild(
            clipped,
            ctx.text(mult.toFixed(1) + "σ", {
              x: U.r2(cSx + rr + 3),
              y: U.r2(cSy - 2),
              className: "k-mono",
              "font-size": 6.8,
              fill: T.inkFaint,
            })
          );
        }
      });

      for (let i = 0; i < items.length; i++) {
        const it = items[i];
        const tr = it.trail;
        if (tr.length < 2) continue;
        const baseOp = it.dimmed ? 0.14 : 1;
        Svg.appendChild(
          clipped,
          ctx.el("circle", {
            cx: U.r2(mapX(tr[0].x)),
            cy: U.r2(mapY(tr[0].y)),
            r: 2.0,
            fill: T.paper,
            stroke: it.color,
            "stroke-opacity": 0.45 * baseOp,
            "stroke-width": 0.9,
          })
        );
        for (let s = 1; s < tr.length; s++) {
          const frac = s / (tr.length - 1);
          Svg.appendChild(
            clipped,
            ctx.el("line", {
              x1: U.r2(mapX(tr[s - 1].x)),
              y1: U.r2(mapY(tr[s - 1].y)),
              x2: U.r2(mapX(tr[s].x)),
              y2: U.r2(mapY(tr[s].y)),
              stroke: it.color,
              "stroke-opacity": U.r2((0.14 + 0.44 * frac) * baseOp),
              "stroke-width": U.r2(0.85 + 0.85 * frac),
            })
          );
        }
      }

      Svg.appendChild(
        clipped,
        ctx.el("polygon", {
          points: diamondPoints(cSx, cSy, 5.2),
          fill: T.paper,
          stroke: T.indigo,
          "stroke-width": 1.6,
        })
      );
      Svg.appendChild(
        clipped,
        ctx.el("circle", {
          cx: U.r2(cSx),
          cy: U.r2(cSy),
          r: 1.6,
          fill: T.indigo,
        })
      );

      Svg.appendChild(ink, clipped);
    });

    const activeIds = [];
    const obstacles = [{ x: cSx - 9, y: cSy - 9, w: 18, h: 18 }];
    const lblFs = isDossier ? 8.6 : 7.8;
    const glyphR = isDossier ? 5.2 : 4.2;
    const labelInputs = [];

    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      const sx = mapX(it.endPt.x);
      const sy = mapY(it.endPt.y);
      const eid = "spk:" + it.sid;
      activeIds.push(eid);
      obstacles.push({
        x: sx - glyphR - 4,
        y: sy - glyphR - 4,
        w: (glyphR + 4) * 2,
        h: (glyphR + 4) * 2,
      });

      panel.syncEntity(
        eid,
        {
          x: sx,
          y: sy,
          contentKey: T.name + ":" + (it.focused ? 1 : 0) + ":" + (it.dimmed ? 1 : 0) + ":" + (it.endPt.spoken ? 1 : 0),
        },
        (g) => {
          const wrap = ctx.el("g", { opacity: it.dimmed ? 0.25 : 1 });
          Glyphs.drawVoiceGlyph(wrap, {
            cx: 0,
            cy: 0,
            role: it.glyphRole,
            isProcedural: it.isProcedural,
            anchoringNorm: it.anchoringNorm,
            uptakeNorm: it.uptakeNorm,
            active: it.endPt.spoken,
            lowConfidence: false,
            baseRadius: glyphR,
            color: it.color,
            showArc: isDossier,
            showAura: isDossier,
            entityId: it.sid,
            onClick: data.onFocusSpeaker
              ? (e) => data.onFocusSpeaker(it.sid, !!(e && e.shiftKey))
              : null,
          });
          Svg.appendChild(g, wrap);
        }
      );

      const prio =
        (it.focused ? 120 : 0) +
        (it.isOrtho && !it.isProcedural ? 60 : 0) +
        (it.endPt.spoken ? 25 : 0) +
        it.endPt.pull * 10;
      labelInputs.push({
        ax: sx,
        ay: sy,
        w: Math.ceil(U.approxTextWidth(it.shortName, lblFs, false) + 8),
        h: lblFs + 4.5,
        priority: prio,
        text: it.shortName,
        it,
      });
    }

    const placed = Glyphs.solveBoxLabels(
      labelInputs.slice(0, isDossier ? 12 : 8),
      { x: pX + 3, y: pY + 3, w: pW - 6, h: pH - 6 },
      obstacles
    );
    activeIds.push("pca-labels");
    panel.syncEntity("pca-labels", { x: 0, y: 0, contentKey: T.name + ":" + data.nowIdx + ":" + data.focusSet.size }, (g) => {
      for (let i = 0; i < placed.length; i++) {
        const pl = placed[i];
        const bx = pl.box;
        const it = pl.it;
        const lblG = ctx.el("g", { opacity: it.dimmed ? 0.28 : 1 });
        const dist = Math.hypot(bx.x + bx.w / 2 - pl.ax, bx.y + bx.h / 2 - pl.ay);
        if (dist > glyphR + 10) {
          const ex = U.clamp(pl.ax, bx.x + 2, bx.x + bx.w - 2);
          const ey = U.clamp(pl.ay, bx.y + 2, bx.y + bx.h - 2);
          Glyphs.curvedLeader(lblG, pl.ax, pl.ay, ex, ey, it.color);
        }
        Svg.appendChild(
          lblG,
          ctx.el("rect", {
            x: U.r2(bx.x),
            y: U.r2(bx.y),
            width: U.r2(bx.w),
            height: U.r2(bx.h),
            rx: 1.5,
            fill: T.paper,
            "fill-opacity": 0.9,
          })
        );
        Svg.appendChild(
          lblG,
          ctx.text(pl.text, {
            x: U.r2(bx.x + bx.w / 2),
            y: U.r2(bx.y + bx.h / 2),
            dy: "0.35em",
            "text-anchor": "middle",
            className: "k-sans",
            "font-size": lblFs,
            "font-weight": it.isOrtho || it.focused ? "700" : "600",
            fill: it.isOrtho && !it.isProcedural ? T.aubergine : T.inkStrong,
          })
        );
        Svg.appendChild(g, lblG);
      }
    });

    panel.pruneEntities(activeIds);
  }

  function renderForwardForecastPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isDossier = cfg.isDossier != null ? Boolean(cfg.isDossier) : h >= 360;
    const isPaper = T.name === "paper";
    const data = cfg.data || prepareTelemetryData(bundle, state);
    const rs = data.rateSeries;

    const topH = Math.round(h * (isDossier ? 0.43 : 0.42));
    const divY = topH + 4;
    const padX = 14;
    const barLeft = 40;
    const barRight = 14;
    const barTop = 24;
    const barBot = topH - 22;
    const barW = Math.max(80, w - barLeft - barRight);
    const barH = Math.max(40, barBot - barTop);
    const zeroY = barTop + barH / 2;

    const maxAbsR = Math.max(0.05, ...rs.map((r) => Math.abs(r.rateR))) * 1.25;
    const mapRY = (v) => zeroY - (U.clamp(v, -maxAbsR, maxAbsR) / maxAbsR) * (barH * 0.46);

    panel.mountFrame("tel-ff-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      Svg.appendChild(
        frame,
        ctx.text("PER-ROUND RATE r(t)  ·  +VIRIDIAN CONV / −TERRACOTTA DIV", {
          x: U.r2(padX),
          y: 14,
          className: "k-mono",
          "font-size": 7.4,
          "font-weight": "700",
          "letter-spacing": "0.07em",
          fill: T.inkMuted,
        })
      );

      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: U.r2(barLeft),
          y1: U.r2(zeroY),
          x2: U.r2(barLeft + barW),
          y2: U.r2(zeroY),
          stroke: T.rule,
          "stroke-width": 0.9,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("+" + Math.round(maxAbsR * 100) + "%", {
          x: U.r2(barLeft - 6),
          y: U.r2(barTop + 4),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.4,
          fill: T.viridian,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("0", {
          x: U.r2(barLeft - 6),
          y: U.r2(zeroY),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.4,
          fill: T.inkFaint,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("−" + Math.round(maxAbsR * 100) + "%", {
          x: U.r2(barLeft - 6),
          y: U.r2(barBot - 2),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.4,
          fill: T.terracotta,
        })
      );

      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: U.r2(padX),
          y1: U.r2(divY),
          x2: U.r2(w - padX),
          y2: U.r2(divY),
          stroke: T.rule,
          "stroke-width": 0.9,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("SPECTRAL DIAGNOSTICS READOUT", {
          x: U.r2(padX),
          y: U.r2(divY + 15),
          className: "k-mono",
          "font-size": 7.6,
          "font-weight": "700",
          "letter-spacing": "0.09em",
          fill: T.inkMuted,
        })
      );
    });

    panel.clearInk();
    panel.appendInk("tel-ff-content", (ink) => {
      if (rs.length) {
        const slotW = barW / rs.length;
        const rectW = U.clamp(slotW * 0.56, 8, 28);
        for (let i = 0; i < rs.length; i++) {
          const r = rs[i];
          const cxBar = barLeft + (i + 0.5) * slotW;
          const yv = mapRY(r.rateR);
          const isPos = r.rateR >= 0;
          const col = isPos ? T.viridian : T.terracotta;
          const bTop = isPos ? yv : zeroY;
          const bH = Math.max(Math.abs(r.rateR) > 1e-4 ? 2 : 0, Math.abs(yv - zeroY));
          const clickAttrs = data.selectRound
            ? { className: "k-hit", onClick: () => data.selectRound(r.roundIdx) }
            : {};

          if (bH > 0) {
            Svg.appendChild(
              ink,
              ctx.el(
                "rect",
                Object.assign(
                  {
                    x: U.r2(cxBar - rectW / 2),
                    y: U.r2(bTop),
                    width: U.r2(rectW),
                    height: U.r2(bH),
                    fill: col,
                    "fill-opacity": i === data.nowIdx ? 0.95 : 0.76,
                    stroke: i === data.nowIdx ? T.inkStrong : null,
                    "stroke-width": i === data.nowIdx ? 0.85 : null,
                  },
                  clickAttrs
                )
              )
            );
            if (Math.abs(r.rateR) >= 0.002 && (rs.length <= 10 || Math.abs(r.rateR) >= maxAbsR * 0.35)) {
              const sTxt = (isPos ? "+" : "−") + Math.abs(r.rateR * 100).toFixed(1);
              Svg.appendChild(
                ink,
                ctx.text(sTxt, {
                  x: U.r2(cxBar),
                  y: U.r2(isPos ? bTop - 4 : bTop + bH + 8),
                  "text-anchor": "middle",
                  className: "k-mono",
                  "font-size": 7.0,
                  "font-weight": "600",
                  fill: col,
                })
              );
            }
          }

          Svg.appendChild(
            ink,
            ctx.text(
              r.label,
              Object.assign(
                {
                  x: U.r2(cxBar),
                  y: U.r2(topH - 6),
                  "text-anchor": "middle",
                  className: "k-mono",
                  "font-size": 7.6,
                  "font-weight": i === data.nowIdx ? "700" : "500",
                  fill: i === data.nowIdx ? T.indigo : r.isPivot ? T.ochre : T.inkMuted,
                },
                clickAttrs
              )
            )
          );
        }
      }

      const wfPct = formatConfPct(data.wfConf);
      const wfLow = data.wfConf != null && data.wfConf < 0.5;
      const l2Col =
        data.lam2 == null
          ? T.inkStrong
          : data.lam2 >= 1.0
            ? T.terracotta
            : data.lam2 >= 0.85
              ? T.ochre
              : T.viridian;
      const prunCol =
        data.prunedL2 == null
          ? T.inkMuted
          : data.prunedL2 >= 1.0
            ? T.terracotta
            : data.prunedL2 >= 0.85
              ? T.ochre
              : T.viridian;

      const rows = [
        {
          label: "Subdominant |λ₂|",
          val: data.lam2 != null ? U.fmt(data.lam2, 4) : "—",
          col: l2Col,
        },
        {
          label: "Certified Horizon T_cert",
          val: formatTcertLong(data.tCert, data.lam2),
          col: data.lam2 != null && data.lam2 >= 1.0 ? T.terracotta : T.inkStrong,
        },
        {
          label: "Walk-Forward Fit Conf",
          val: wfPct + (wfLow ? " (Low — guard)" : ""),
          col: wfLow ? T.ochre : T.viridian,
        },
        {
          label: "Pruned |λ₂| · T_cert",
          val:
            (data.prunedL2 != null ? U.fmt(data.prunedL2, 3) : "—") +
            " · " +
            formatTcertShort(data.prunedTcert, data.prunedL2),
          col: prunCol,
        },
        {
          label: "Outlier Z · Ortho Agent",
          val:
            (data.orthoZ != null ? U.fmt(data.orthoZ, 2) : "—") +
            " · " +
            (data.orthoIsProc ? "✧ " : "✦ ") +
            U.trunc(data.orthoName, 12),
          col: data.orthoIsProc ? T.stone : T.aubergine,
        },
      ];

      const tableStartY = divY + 24;
      const verdictH = isDossier ? 66 : 46;
      const tableAvailH = Math.max(70, h - tableStartY - verdictH - 12);
      const rowStep = Math.min(isDossier ? 29 : 21, tableAvailH / rows.length);
      const rFs = isDossier ? 9.1 : 8.1;

      for (let i = 0; i < rows.length; i++) {
        const ry = tableStartY + i * rowStep;
        if (i > 0) {
          Svg.appendChild(
            ink,
            ctx.el("line", {
              x1: U.r2(padX),
              y1: U.r2(ry),
              x2: U.r2(w - padX),
              y2: U.r2(ry),
              stroke: T.ruleSoft,
              "stroke-width": 0.65,
            })
          );
        }
        const midY = ry + rowStep * 0.54;
        Svg.appendChild(
          ink,
          ctx.text(rows[i].label, {
            x: U.r2(padX),
            y: U.r2(midY),
            dy: "0.35em",
            className: "k-sans",
            "font-size": rFs,
            fill: T.inkMuted,
          })
        );
        Svg.appendChild(
          ink,
          ctx.text(rows[i].val, {
            x: U.r2(w - padX),
            y: U.r2(midY),
            dy: "0.35em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": rFs,
            "font-weight": "700",
            fill: rows[i].col,
          })
        );
      }

      const vY = h - verdictH - 8;
      const vW = w - padX * 2;
      Svg.appendChild(
        ink,
        ctx.el("rect", {
          x: U.r2(padX),
          y: U.r2(vY),
          width: U.r2(vW),
          height: U.r2(verdictH),
          fill:
            data.verdictCol === T.terracotta
              ? T.terracottaSoft
              : data.verdictCol === T.viridian
                ? T.viridianSoft
                : T.ochreSoft,
          "fill-opacity": isPaper ? 0.65 : 0.42,
        })
      );
      Svg.appendChild(
        ink,
        ctx.el("rect", {
          x: U.r2(padX),
          y: U.r2(vY),
          width: 3,
          height: U.r2(verdictH),
          fill: data.verdictCol,
        })
      );
      Svg.appendChild(
        ink,
        ctx.text("OKAWA 2D VERDICT  ·  " + data.verdictTag, {
          x: U.r2(padX + 10),
          y: U.r2(vY + 13),
          className: "k-mono",
          "font-size": 7.6,
          "font-weight": "700",
          "letter-spacing": "0.08em",
          fill: data.verdictCol,
        })
      );
      const bodyFs = isDossier ? 8.8 : 7.8;
      const wrapped = U.wrapText(data.verdictBody, vW - 18, bodyFs, isDossier ? 3 : 2, false);
      for (let li = 0; li < wrapped.length; li++) {
        Svg.appendChild(
          ink,
          ctx.text(wrapped[li], {
            x: U.r2(padX + 10),
            y: U.r2(vY + 27 + li * (bodyFs + 4)),
            className: "k-sans",
            "font-size": bodyFs,
            fill: T.ink,
          })
        );
      }
    });

    panel.pruneEntities([]);
  }

  function mountBroadsheetZone(svg, ctx, id, x, y, w, h, letter, heading, rightNote) {
    const bodyStart =
      Glyphs && typeof Glyphs.drawSectionHeader === "function"
        ? Glyphs.drawSectionHeader(svg, x, y, w, letter, heading, rightNote) + 4
        : y + 24;
    const bodyH = Math.max(60, y + h - bodyStart);
    Svg.appendChild(
      svg,
      ctx.el("rect", {
        x: U.r2(x),
        y: U.r2(bodyStart),
        width: U.r2(w),
        height: U.r2(bodyH),
        fill: T.strata,
        stroke: T.rule,
        "stroke-width": 0.75,
      })
    );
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
    const width = U.safeNum(cfg.width, 1200);
    const defaultH = cfg.density === "dossier" ? 1060 : 760;
    const height = U.safeNum(cfg.height, defaultH);
    const isDossier = cfg.density === "dossier" || height >= 920;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "telemetry" });

    const data = prepareTelemetryData(bundle, st);
    const l2Accent =
      data.lam2 == null
        ? T.indigo
        : data.lam2 >= 1.0
          ? T.terracotta
          : data.lam2 >= 0.85
            ? T.ochre
            : T.viridian;
    const wfLow = data.wfConf != null && data.wfConf < 0.5;

    const kpis = [
      {
        label: "SPECTRAL |λ₂|",
        value: data.lam2 != null ? U.fmt(data.lam2, 3) : "—",
        accent: l2Accent,
        valueColor: l2Accent,
      },
      {
        label: "T_CERT / WF",
        value: formatTcertShort(data.tCert, data.lam2) + " · " + formatConfPct(data.wfConf),
        accent: wfLow ? T.ochre : T.viridian,
        valueColor: T.inkStrong,
      },
      {
        label: "SPREAD D(T)",
        value: data.finalSpread != null ? U.fmt(data.finalSpread, 3) : "—",
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "CHANNELS K*",
        value: data.finalKStar != null ? U.fmt(data.finalKStar, 2) : "—",
        accent: T.viridian,
        valueColor: T.inkStrong,
      },
      {
        label: "ORTHO Z",
        value: data.orthoZ != null ? U.fmt(data.orthoZ, 2) : "—",
        accent: data.orthoZ != null && data.orthoZ >= 2.0 ? T.terracotta : T.aubergine,
        valueColor: data.orthoZ != null && data.orthoZ >= 2.0 ? T.terracotta : T.inkStrong,
      },
    ];

    const disputeAxis =
      data.meta.center_of_disagreement && String(data.meta.center_of_disagreement).trim()
        ? String(data.meta.center_of_disagreement).trim()
        : "";
    const subtitle = disputeAxis
      ? "Dispute Axis: " + disputeAxis
      : (data.meta.title ? U.trunc(data.meta.title, 44) + " · " : "") +
        "Koopman complex spectrum, decay horizon, terminal manifold & epistemic diagnostics";
    const domainTag = String(data.meta.domain || "DELIBERATION").toUpperCase();

    const mastBot =
      Glyphs && typeof Glyphs.drawMasthead === "function"
        ? Glyphs.drawMasthead(svg, width, {
            margin: 40,
            plateId: "PLATE XVIII",
            domainTag,
            title: "Primary Spectral Telemetry",
            subtitle,
            metaRight: "N=" + data.nSpeakers + " · T=" + data.nRounds + " · KOOPMAN EDMD",
            kpis,
            kpiCellWidth: 108,
          })
        : 106;

    const margin = 40;
    const totalW = width - margin * 2;
    const topY = mastBot + 12;
    const botY = height - 42;
    const bodyH = Math.max(220, botY - topY);

    const rowGap = isDossier ? 14 : 10;
    const colGap = isDossier ? 18 : 14;
    const row1H = Math.round((bodyH - rowGap) * (isDossier ? 0.43 : 0.44));
    const row2H = bodyH - rowGap - row1H;
    const row2Y = topY + row1H + rowGap;

    const r1LeftW = Math.round((totalW - colGap) * 0.43);
    const r1RightW = totalW - colGap - r1LeftW;
    const r2LeftW = Math.round((totalW - colGap) * 0.58);
    const r2RightW = totalW - colGap - r2LeftW;

    const pA = mountBroadsheetZone(
      svg,
      ctx,
      "telemetry-unit-disk",
      margin,
      topY,
      r1LeftW,
      row1H,
      "A",
      "Bremer Complex Unit Disk",
      data.eigs.length + " modes · 15° ticks"
    );
    renderUnitDiskPanel(pA, bundle, st, { ctx, data, isDossier });

    const pB = mountBroadsheetZone(
      svg,
      ctx,
      "telemetry-decay-envelope",
      margin + r1LeftW + colGap,
      topY,
      r1RightW,
      row1H,
      "B",
      "Disagreement Decay & Horizon",
      "d₀=" + U.fmt(data.d0Norm, 2) + " · ε=" + U.fmt(data.epsilon, 2)
    );
    renderDecayEnvelopePanel(pB, bundle, st, { ctx, data, isDossier });

    const pC = mountBroadsheetZone(
      svg,
      ctx,
      "telemetry-pca-snapshot",
      margin,
      row2Y,
      r2LeftW,
      row2H,
      "C",
      "Terminal PC1 × PC2 Manifold",
      "R" + (data.nowIdx + 1) + " · Radial σ contours"
    );
    renderPcaSnapshotPanel(pC, bundle, st, { ctx, data, isDossier });

    const pD = mountBroadsheetZone(
      svg,
      ctx,
      "telemetry-forward-forecast",
      margin + r2LeftW + colGap,
      row2Y,
      r2RightW,
      row2H,
      "D",
      "Convergence Rate & Readout",
      data.verdictTag
    );
    renderForwardForecastPanel(pD, bundle, st, { ctx, data, isDossier });

    if (Glyphs && typeof Glyphs.drawColophon === "function") {
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "Bremer 15° Complex Disk · Khan & Dey (2608.05956) WF Fit Guard · Okawa 2D Stability Verdict · Lupi Voice Glyphs",
        "PLATE XVIII · TELEMETRY"
      );
    }

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("telemetry", "unit_disk", renderUnitDiskPanel, {
      letter: "A",
      title: "Bremer Complex Unit Disk · Eigen-Spectrum",
      rightNote: "15° TICKS · CONJUGATE CHORDS",
      width: 540,
      height: 380,
    });
    Panels.register("telemetry", "decay_envelope", renderDecayEnvelopePanel, {
      letter: "B",
      title: "Disagreement Decay Envelope & Forward Horizon",
      rightNote: "KHAN & DEY · 2608.05956",
      width: 620,
      height: 380,
    });
    Panels.register("telemetry", "pca_snapshot", renderPcaSnapshotPanel, {
      letter: "C",
      title: "Terminal PC1 × PC2 Semantic Manifold",
      rightNote: "RADIAL CONTOURS · LUPI GLYPHS",
      width: 660,
      height: 480,
    });
    Panels.register("telemetry", "forward_forecast", renderForwardForecastPanel, {
      letter: "D",
      title: "Convergence Rate r(t) & Spectral Readout",
      rightNote: "CATALOGTREE · OKAWA 2D",
      width: 460,
      height: 480,
    });
  }

  return { render };
});
