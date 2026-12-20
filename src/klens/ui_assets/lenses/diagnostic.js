(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.diagnostic = mod;
  root.KLensLensDiagnostic = mod;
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

  function relativeLuminance(hex) {
    const rgb = U.hexToRgb(hex);
    const lin = rgb.map((c) => {
      const s = c / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
  }

  function cosineHeatColor(val) {
    const u = U.clamp(U.safeNum(val, 0), -1, 1);
    if (u >= 0) return U.blendHex(T.heatMid, T.viridian, Math.pow(u, 0.74) * 0.92);
    return U.blendHex(T.heatMid, T.terracotta, Math.pow(-u, 0.74) * 0.92);
  }

  function formatTcertShort(tCert, lam2) {
    if (lam2 != null && Number.isFinite(Number(lam2)) && Number(lam2) >= 0.999) return "∞";
    if (tCert == null || !Number.isFinite(Number(tCert)) || Number(tCert) >= 999) return "∞";
    return Math.round(Number(tCert)) + "r";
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
        ctx.text(U.trunc(message || "Insufficient diagnostic data", 76), {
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

  function prepareDiagnosticData(bundle, state) {
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const lenses = b.lenses || {};
    const diag = lenses.diagnostic || {};
    const triad = lenses.triad || {};
    const synth = lenses.synthesis || {};
    const rigor = lenses.rigor || {};
    const matrices = b.matrices || {};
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
    const orthoSid = diag.orthogonal_speaker_id != null ? Number(diag.orthogonal_speaker_id) : null;
    const orthoThresh =
      diag.orthogonal_threshold != null && Number.isFinite(Number(diag.orthogonal_threshold))
        ? U.clamp(Number(diag.orthogonal_threshold), 0, 1)
        : 0.85;

    const rawConic = Array.isArray(diag.conic_angles) ? diag.conic_angles : [];
    const conicRows = rawConic
      .filter(Boolean)
      .map((c, idx) => {
        const sid = c.speaker_id != null ? Number(c.speaker_id) : idx;
        const base = speakerById.get(sid) || {};
        const prof = profMap.get(sid) || {};
        const isProcedural = Boolean(prof.isProcedural);
        const isOrtho = Boolean(c.is_orthogonal || (orthoSid != null && sid === orthoSid));
        const sinTheta = U.clamp(U.safeNum(c.sin_theta, 0), 0, 1);
        const angleDeg =
          c.angle_deg != null && Number.isFinite(Number(c.angle_deg))
            ? Number(c.angle_deg)
            : (Math.asin(sinTheta) * 180) / Math.PI;
        const glyphRole = isProcedural
          ? "Procedural"
          : isOrtho
            ? "Orthogonal"
            : prof.triadRole && prof.triadRole !== "Consensus"
              ? prof.triadRole
              : prof.role || base.base_triad_role || "Consensus";
        return {
          sid,
          name: String(c.speaker || base.name || "Speaker " + sid),
          shortName: U.speakerName(
            { short_name: c.short_name || base.short_name || prof.shortName, name: c.speaker || base.name },
            13
          ),
          sinTheta,
          angleDeg,
          isOrtho,
          isProcedural,
          glyphRole,
          focused: focusSet.has(sid),
          dimmed: focusSet.size > 0 && !focusSet.has(sid),
        };
      })
      .sort((a, b) => b.sinTheta - a.sinTheta);

    const maxSinTheta = conicRows.length ? conicRows[0].sinTheta : null;
    const orthoRow =
      conicRows.find((r) => r.isOrtho) ||
      (orthoSid != null ? conicRows.find((r) => r.sid === orthoSid) : null) ||
      conicRows[0] ||
      null;
    const orthoShortName =
      (orthoRow && orthoRow.shortName) ||
      (diag.orthogonal_speaker ? U.trunc(diag.orthogonal_speaker, 12) : "—");
    const orthoIsProc = Boolean(orthoRow && orthoRow.isProcedural);

    const lam2 =
      diag.lambda_2 != null && Number.isFinite(Number(diag.lambda_2))
        ? Number(diag.lambda_2)
        : triad.lambda_2 != null
          ? Number(triad.lambda_2)
          : null;
    const tCert =
      diag.t_cert != null && Number.isFinite(Number(diag.t_cert))
        ? Number(diag.t_cert)
        : triad.t_cert != null
          ? Number(triad.t_cert)
          : null;
    const prunedL2 =
      diag.pruned_lambda_2 != null && Number.isFinite(Number(diag.pruned_lambda_2))
        ? Number(diag.pruned_lambda_2)
        : null;
    const prunedTcert =
      diag.pruned_t_cert != null && Number.isFinite(Number(diag.pruned_t_cert))
        ? Number(diag.pruned_t_cert)
        : null;
    const outlierZ =
      diag.outlier_score != null && Number.isFinite(Number(diag.outlier_score))
        ? Number(diag.outlier_score)
        : triad.orthogonal_z_score != null
          ? Number(triad.orthogonal_z_score)
          : null;

    const cosMatrix =
      Array.isArray(diag.cos_end) && diag.cos_end.length
        ? diag.cos_end
        : Array.isArray(matrices.cos_end)
          ? matrices.cos_end
          : [];
    const nMat = cosMatrix.length;
    let sumCos = 0;
    let cntCos = 0;
    for (let i = 0; i < nMat; i++) {
      const row = Array.isArray(cosMatrix[i]) ? cosMatrix[i] : [];
      for (let j = 0; j < row.length; j++) {
        if (i === j) continue;
        const v = Number(row[j]);
        if (Number.isFinite(v)) {
          sumCos += v;
          cntCos++;
        }
      }
    }
    const meanOffDiagCos = cntCos > 0 ? sumCos / cntCos : null;

    let matOrder = [];
    const candOrd = Array.isArray(rigor.order_indices) ? rigor.order_indices.map(Number) : [];
    const validOrd =
      candOrd.length === nMat &&
      new Set(candOrd).size === nMat &&
      candOrd.every((v) => Number.isInteger(v) && v >= 0 && v < nMat);
    if (validOrd) {
      matOrder = candOrd;
    } else if (conicRows.length === nMat) {
      matOrder = conicRows.map((r) => {
        const idx = speakersArr.findIndex((s) => Number(s.id) === r.sid);
        return idx >= 0 && idx < nMat ? idx : 0;
      });
      if (new Set(matOrder).size !== nMat) {
        matOrder = [];
        for (let i = 0; i < nMat; i++) matOrder.push(i);
      }
    } else {
      for (let i = 0; i < nMat; i++) matOrder.push(i);
    }

    const rawAgentNorms = Array.isArray(diag.agent_disagreement_norms)
      ? diag.agent_disagreement_norms
      : [];
    const normRows = [];
    const nAgents = Math.max(speakersArr.length, rawAgentNorms.length);
    for (let i = 0; i < nAgents; i++) {
      const s = speakersArr[i] || {};
      const sid = s.id != null ? Number(s.id) : i;
      const prof = profMap.get(sid) || {};
      const series = Array.isArray(rawAgentNorms[i]) ? rawAgentNorms[i] : [];
      let val = 0;
      if (series.length) {
        const idxNow = U.clamp(time.nowIdx, 0, series.length - 1);
        const rawNow = U.safeNum(series[idxNow], 0);
        if (rawNow > 0) {
          val = rawNow;
        } else {
          for (let t = idxNow; t >= 0; t--) {
            if (U.safeNum(series[t], 0) > 0) {
              val = U.safeNum(series[t], 0);
              break;
            }
          }
          if (val === 0) val = U.safeNum(series[series.length - 1], 0);
        }
      } else if (s.mean_tension != null) {
        val = U.safeNum(s.mean_tension, 0);
      }
      const isProcedural = Boolean(prof.isProcedural);
      const isOrtho = Boolean(
        (orthoSid != null && sid === orthoSid) || prof.isOrthogonal
      );
      const glyphRole = isProcedural
        ? "Procedural"
        : isOrtho
          ? "Orthogonal"
          : prof.triadRole && prof.triadRole !== "Consensus"
            ? prof.triadRole
            : prof.role || s.base_triad_role || "Consensus";
      normRows.push({
        sid,
        shortName: U.speakerName(
          { short_name: s.short_name || prof.shortName, name: s.name || "Speaker " + sid },
          13
        ),
        norm: val,
        isProcedural,
        isOrtho,
        glyphRole,
        focused: focusSet.has(sid),
        dimmed: focusSet.size > 0 && !focusSet.has(sid),
      });
    }
    normRows.sort((a, b) => b.norm - a.norm);

    const onFocusSpeaker = typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null;

    return {
      meta,
      diag,
      triad,
      synth,
      speakersArr,
      speakerById,
      profMap,
      focusSet,
      time,
      orthoSid,
      orthoThresh,
      orthoShortName,
      orthoIsProc,
      conicRows,
      maxSinTheta,
      lam2,
      tCert,
      prunedL2,
      prunedTcert,
      outlierZ,
      cosMatrix,
      nMat,
      matOrder,
      meanOffDiagCos,
      normRows,
      onFocusSpeaker,
    };
  }

  function renderConicOrthogonalityPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isDossier = cfg.isDossier != null ? Boolean(cfg.isDossier) : h >= 420;
    const isPaper = T.name === "paper";
    const data = cfg.data || prepareDiagnosticData(bundle, state);
    const rows = data.conicRows;

    if (!rows.length) {
      panel.mountFrame("diag-conic-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No NNLS conic orthogonality angles available");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const maxRows = 13;
    const shown = rows.slice(0, maxRows);
    const stripH = isDossier ? 68 : 60;
    const padX = 14;
    const topY = 24;
    const barsBot = h - stripH - 14;
    const barsH = Math.max(80, barsBot - topY);

    const glyphColW = 18;
    const nameColW = Math.min(104, Math.max(76, Math.round(w * 0.2)));
    const valColW = 84;
    const barX = padX + glyphColW + nameColW + 6;
    const barW = Math.max(90, w - barX - valColW - padX);
    const mapBar = (v) => barX + U.clamp(v, 0, 1) * barW;
    const thrX = mapBar(data.orthoThresh);

    panel.mountFrame("diag-conic-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      [0, 0.25, 0.5, 0.75, 1.0].forEach((tv) => {
        const gx = mapBar(tv);
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(gx),
            y1: U.r2(topY),
            x2: U.r2(gx),
            y2: U.r2(barsBot),
            stroke: T.ruleSoft,
            "stroke-width": 0.7,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text(tv.toFixed(2), {
            x: U.r2(gx),
            y: U.r2(topY - 7),
            "text-anchor": tv === 0 ? "start" : tv === 1 ? "end" : "middle",
            className: "k-mono",
            "font-size": 7.4,
            fill: T.inkFaint,
          })
        );
      });

      Svg.appendChild(
        frame,
        ctx.text("sin θ [deg]", {
          x: U.r2(w - padX),
          y: U.r2(topY - 7),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.4,
          "font-weight": "700",
          fill: T.inkMuted,
        })
      );

      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: U.r2(thrX),
          y1: U.r2(topY - 2),
          x2: U.r2(thrX),
          y2: U.r2(barsBot + 2),
          stroke: T.terracotta,
          "stroke-width": 1.25,
          "stroke-dasharray": "4 2.5",
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("thr=" + U.fmt(data.orthoThresh, 2), {
          x: U.r2(Math.min(barX + barW - 4, thrX - 4)),
          y: U.r2(barsBot + 10),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.4,
          "font-weight": "700",
          fill: T.terracotta,
        })
      );

      const stripY = h - stripH - 2;
      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: U.r2(padX),
          y1: U.r2(stripY),
          x2: U.r2(w - padX),
          y2: U.r2(stripY),
          stroke: T.rule,
          "stroke-width": 0.9,
        })
      );
      Svg.appendChild(
        frame,
        ctx.el("rect", {
          x: U.r2(padX),
          y: U.r2(stripY + 4),
          width: U.r2(w - padX * 2),
          height: U.r2(stripH - 10),
          fill: T.strataWarm,
          "fill-opacity": isPaper ? 0.72 : 0.45,
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        })
      );

      const roleTag = data.orthoIsProc ? "✧ CHAIR" : "✦ ORTHO";
      Svg.appendChild(
        frame,
        ctx.text(
          "COUNTERFACTUAL PRUNING  ·  EXCLUDING " +
            data.orthoShortName.toUpperCase() +
            " (" +
            roleTag +
            ")",
          {
            x: U.r2(padX + 10),
            y: U.r2(stripY + 17),
            className: "k-mono",
            "font-size": 7.4,
            "font-weight": "700",
            "letter-spacing": "0.07em",
            fill: data.orthoIsProc ? T.stone : T.aubergine,
          }
        )
      );

      const cellTop = stripY + 26;
      const innerW = w - padX * 2 - 20;
      const colFrac = [0, 0.45, 0.76];
      const dL2 =
        data.lam2 != null && data.prunedL2 != null ? data.prunedL2 - data.lam2 : null;
      const l2DeltaStr =
        dL2 != null ? " (" + (dL2 >= 0 ? "+" : "−") + Math.abs(dL2).toFixed(3) + ")" : "";
      const l2Col =
        dL2 == null
          ? T.inkStrong
          : dL2 < -0.005
            ? T.viridian
            : dL2 > 0.005
              ? T.terracotta
              : T.inkMuted;

      const cells = [
        {
          k: "FULL → PRUNED |λ₂|",
          v:
            (data.lam2 != null ? U.fmt(data.lam2, 3) : "—") +
            " → " +
            (data.prunedL2 != null ? U.fmt(data.prunedL2, 3) : "—") +
            l2DeltaStr,
          col: l2Col,
        },
        {
          k: "FULL → PRUNED T_CERT",
          v:
            formatTcertShort(data.tCert, data.lam2) +
            " → " +
            formatTcertShort(data.prunedTcert, data.prunedL2),
          col: T.indigo,
        },
        {
          k: "OUTLIER SCORE Z",
          v: data.outlierZ != null ? U.fmt(data.outlierZ, 2) + "σ" : "—",
          col: data.outlierZ != null && data.outlierZ >= 2.0 ? T.terracotta : T.aubergine,
        },
      ];

      for (let i = 0; i < cells.length; i++) {
        const cx = padX + 10 + colFrac[i] * innerW;
        if (i > 0) {
          Svg.appendChild(
            frame,
            ctx.el("line", {
              x1: U.r2(cx - 6),
              y1: U.r2(cellTop + 1),
              x2: U.r2(cx - 6),
              y2: U.r2(stripY + stripH - 10),
              stroke: T.rule,
              "stroke-width": 0.65,
            })
          );
        }
        Svg.appendChild(
          frame,
          ctx.text(cells[i].k, {
            x: U.r2(cx),
            y: U.r2(cellTop + 9),
            className: "k-mono",
            "font-size": 6.8,
            fill: T.inkFaint,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text(cells[i].v, {
            x: U.r2(cx),
            y: U.r2(cellTop + 24),
            className: "k-mono",
            "font-size": isDossier ? 9.5 : 8.8,
            "font-weight": "700",
            fill: cells[i].col,
          })
        );
      }
    });

    panel.clearInk();
    const activeIds = [];
    const rowStep = barsH / Math.max(1, shown.length);
    const barThick = U.clamp(rowStep * 0.48, 7, 15);
    const nameFs = shown.length > 10 ? 8.5 : 9.2;
    const valFs = shown.length > 10 ? 8.1 : 8.6;

    for (let i = 0; i < shown.length; i++) {
      const r = shown[i];
      const ry = topY + i * rowStep + rowStep * 0.5;
      const eid = "conic:" + r.sid;
      activeIds.push(eid);

      const barCol = r.isProcedural
        ? T.stone
        : r.isOrtho
          ? T.aubergine
          : r.sinTheta >= data.orthoThresh
            ? T.terracotta
            : T.indigo;

      panel.syncEntity(
        eid,
        {
          x: 0,
          y: ry,
          contentKey: T.name + ":" + (r.focused ? 1 : 0) + ":" + (r.dimmed ? 1 : 0) + ":" + U.r2(w),
        },
        (g) => {
          const clickAttrs = data.onFocusSpeaker
            ? {
                className: "k-hit",
                onClick: (e) => data.onFocusSpeaker(r.sid, !!(e && e.shiftKey)),
              }
            : {};
          const rowG = ctx.el("g", Object.assign({ opacity: r.dimmed ? 0.28 : 1 }, clickAttrs));

          if (r.focused || (r.isOrtho && !r.isProcedural)) {
            Svg.appendChild(
              rowG,
              ctx.el("rect", {
                x: U.r2(padX - 4),
                y: U.r2(-rowStep * 0.45),
                width: U.r2(w - padX * 2 + 8),
                height: U.r2(rowStep * 0.9),
                fill: r.isProcedural ? T.stoneSoft : T.aubergineSoft,
                "fill-opacity": isPaper ? 0.52 : 0.32,
              })
            );
          }

          if (Glyphs && typeof Glyphs.drawVoiceGlyph === "function") {
            Glyphs.drawVoiceGlyph(rowG, {
              cx: padX + 6,
              cy: 0,
              role: r.glyphRole,
              isProcedural: r.isProcedural,
              active: true,
              baseRadius: shown.length > 10 ? 3.5 : 4.0,
              color: barCol,
              showArc: false,
              showAura: false,
            });
          }

          Svg.appendChild(
            rowG,
            ctx.text(U.trunc(r.shortName, 12), {
              x: U.r2(padX + glyphColW),
              y: 0,
              dy: "0.35em",
              className: "k-sans",
              "font-size": nameFs,
              "font-weight": r.isOrtho || r.focused ? "700" : "500",
              fill: r.isOrtho && !r.isProcedural ? T.aubergine : r.focused ? T.indigo : T.ink,
            })
          );

          Svg.appendChild(
            rowG,
            ctx.el("rect", {
              x: U.r2(barX),
              y: U.r2(-barThick / 2),
              width: U.r2(barW),
              height: U.r2(barThick),
              fill: T.strataWarm,
              "fill-opacity": isPaper ? 0.72 : 0.45,
            })
          );

          const fillW = Math.max(2, r.sinTheta * barW);
          Svg.appendChild(
            rowG,
            ctx.el("rect", {
              x: U.r2(barX),
              y: U.r2(-barThick / 2),
              width: U.r2(fillW),
              height: U.r2(barThick),
              fill: barCol,
              "fill-opacity": r.isOrtho || r.focused ? 0.92 : 0.76,
            })
          );

          Svg.appendChild(
            rowG,
            ctx.text(U.fmt(r.sinTheta, 3) + " [" + r.angleDeg.toFixed(1) + "°]", {
              x: U.r2(w - padX),
              y: 0,
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-mono",
              "font-size": valFs,
              "font-weight": r.isOrtho || r.sinTheta >= data.orthoThresh ? "700" : "500",
              fill: r.isOrtho ? barCol : T.inkMuted,
            })
          );

          Svg.appendChild(g, rowG);
        }
      );
    }

    panel.pruneEntities(activeIds);
  }

  function renderCosineHeatmapPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isPaper = T.name === "paper";
    const data = cfg.data || prepareDiagnosticData(bundle, state);
    const mat = data.cosMatrix;
    const nMat = data.nMat;

    if (nMat < 2) {
      panel.mountFrame("diag-cos-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "Insufficient speakers for cosine similarity matrix");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const keepIdx = data.matOrder.slice(0, 14);
    const kMat = keepIdx.length;
    const rowLabelW = Math.min(98, Math.max(72, Math.round(w * 0.175)));
    const colLabelH = Math.min(62, Math.max(46, Math.round(h * 0.145)));
    const cbarW = 48;
    const padX = 12;
    const maxGridW = Math.max(100, w - padX * 2 - rowLabelW - cbarW - 14);
    const maxGridH = Math.max(100, h - colLabelH - 22);
    const maxCell = kMat <= 8 ? 48 : 36;
    const cellSize = Math.max(14, Math.min(maxCell, Math.floor(Math.min(maxGridW, maxGridH) / kMat)));
    const cellW = Math.min(Math.floor(maxGridW / kMat), Math.max(cellSize, 26));
    const cellH = Math.min(Math.floor(maxGridH / kMat), cellSize);
    const gridW = cellW * kMat;
    const gridH = cellH * kMat;
    const gridX = padX + rowLabelW + Math.max(0, Math.floor((maxGridW - gridW) * 0.4));
    const gridY = colLabelH + Math.max(2, Math.floor((maxGridH - gridH) * 0.42));

    panel.mountFrame("diag-cos-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      const cbX = gridX + gridW + 12;
      const cbY = gridY;
      const cbH = gridH;
      const gradId = "klens-diag-cos-grad";
      Svg.appendChild(
        frame,
        ctx.el("g", {}, [
          ctx.el("defs", {}, [
            ctx.el("linearGradient", { id: gradId, x1: "0%", y1: "0%", x2: "0%", y2: "100%" }, [
              ctx.el("stop", { offset: "0%", "stop-color": T.viridian }),
              ctx.el("stop", { offset: "50%", "stop-color": T.heatMid }),
              ctx.el("stop", { offset: "100%", "stop-color": T.terracotta }),
            ]),
          ]),
          ctx.el("rect", {
            x: U.r2(cbX),
            y: U.r2(cbY),
            width: 9,
            height: U.r2(cbH),
            fill: "url(#" + gradId + ")",
            stroke: T.rule,
            "stroke-width": 0.75,
          }),
          ctx.text("+1.0", {
            x: U.r2(cbX + 13),
            y: U.r2(cbY + 6),
            className: "k-mono",
            "font-size": 7.6,
            fill: T.viridian,
          }),
          ctx.text("0.0", {
            x: U.r2(cbX + 13),
            y: U.r2(cbY + cbH / 2),
            dy: "0.35em",
            className: "k-mono",
            "font-size": 7.6,
            fill: T.inkFaint,
          }),
          ctx.text("−1.0", {
            x: U.r2(cbX + 13),
            y: U.r2(cbY + cbH - 2),
            className: "k-mono",
            "font-size": 7.6,
            fill: T.terracotta,
          }),
        ])
      );
    });

    panel.clearInk();
    panel.appendInk("diag-cos-cells", (ink) => {
      const cellFs = Math.max(7.2, Math.min(9.4, cellH * 0.36, (cellW - 3) / 2.75));
      const lblFs = kMat > 10 ? 8.2 : 9.0;

      for (let a = 0; a < kMat; a++) {
        const origA = keepIdx[a];
        const spkA = data.speakersArr[origA] || {};
        const sidA = spkA.id != null ? Number(spkA.id) : origA;
        const nameA = U.speakerName(spkA, 11);
        const isFocA = data.focusSet.has(sidA);
        const isOrthoA = data.orthoSid != null && sidA === data.orthoSid;
        const clickA = data.onFocusSpeaker
          ? {
              className: "k-hit",
              onClick: (e) => data.onFocusSpeaker(sidA, !!(e && e.shiftKey)),
            }
          : {};

        Svg.appendChild(
          ink,
          ctx.text(
            nameA,
            Object.assign(
              {
                x: U.r2(gridX - 7),
                y: U.r2(gridY + a * cellH + cellH / 2),
                dy: "0.35em",
                "text-anchor": "end",
                className: "k-sans",
                "font-size": lblFs,
                "font-weight": isFocA || isOrthoA ? "700" : "500",
                fill: isFocA ? T.indigo : isOrthoA && !data.orthoIsProc ? T.aubergine : T.inkMuted,
              },
              clickA
            )
          )
        );

        const colX = gridX + a * cellW + cellW / 2;
        const colY = gridY - 6;
        Svg.appendChild(
          ink,
          ctx.text(
            U.trunc(nameA, 9),
            Object.assign(
              {
                x: U.r2(colX),
                y: U.r2(colY),
                "text-anchor": "start",
                transform: "rotate(-38 " + U.r2(colX) + " " + U.r2(colY) + ")",
                className: "k-sans",
                "font-size": lblFs - 0.3,
                "font-weight": isFocA || isOrthoA ? "700" : "500",
                fill: isFocA ? T.indigo : isOrthoA && !data.orthoIsProc ? T.aubergine : T.inkMuted,
              },
              clickA
            )
          )
        );

        for (let b = 0; b < kMat; b++) {
          const origB = keepIdx[b];
          const spkB = data.speakersArr[origB] || {};
          const sidB = spkB.id != null ? Number(spkB.id) : origB;
          const cxCell = gridX + b * cellW;
          const cyCell = gridY + a * cellH;

          if (a === b) {
            Svg.appendChild(
              ink,
              ctx.el("rect", {
                x: U.r2(cxCell + 0.4),
                y: U.r2(cyCell + 0.4),
                width: U.r2(cellW - 0.8),
                height: U.r2(cellH - 0.8),
                fill: T.strataWarm,
                stroke: T.ruleSoft,
                "stroke-width": 0.55,
              })
            );
            Svg.appendChild(
              ink,
              ctx.el("circle", {
                cx: U.r2(cxCell + cellW / 2),
                cy: U.r2(cyCell + cellH / 2),
                r: 1.5,
                fill: T.stone,
              })
            );
            continue;
          }

          const val = U.safeNum(mat[origA] && mat[origA][origB], 0);
          const col = cosineHeatColor(val);
          const isFocCell = isFocA || data.focusSet.has(sidB);
          const dimCell = data.focusSet.size > 0 && !isFocCell;

          Svg.appendChild(
            ink,
            ctx.el("rect", {
              x: U.r2(cxCell + 0.4),
              y: U.r2(cyCell + 0.4),
              width: U.r2(cellW - 0.8),
              height: U.r2(cellH - 0.8),
              fill: col,
              "fill-opacity": dimCell ? 0.34 : 1,
              stroke: isFocCell ? T.inkStrong : T.strata,
              "stroke-opacity": isFocCell ? 0.65 : 0.72,
              "stroke-width": isFocCell ? 1.0 : 0.55,
            })
          );

          if (kMat <= 14 && cellH >= 15) {
            const clean = Math.abs(val) < 0.005 ? 0 : val;
            const cellTxt = (clean < 0 ? "−" : "") + Math.abs(clean).toFixed(2);
            const lum = relativeLuminance(col);
            const txtInk = isPaper
              ? lum < 0.34
                ? T.onAccent
                : T.inkStrong
              : lum > 0.34
                ? T.onAccent
                : T.inkStrong;
            Svg.appendChild(
              ink,
              ctx.text(cellTxt, {
                x: U.r2(cxCell + cellW / 2),
                y: U.r2(cyCell + cellH / 2),
                dy: "0.35em",
                "text-anchor": "middle",
                className: "k-mono",
                "font-size": U.r2(cellFs),
                "font-weight": Math.abs(val) >= 0.45 ? "700" : "600",
                fill: txtInk,
                opacity: dimCell ? 0.45 : 1,
              })
            );
          }
        }
      }
    });

    panel.pruneEntities([]);
  }

  function renderDisagreementTriagePanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isPaper = T.name === "paper";
    const data = cfg.data || prepareDiagnosticData(bundle, state);
    const normRows = data.normRows;
    const synth = data.synth || {};

    const splitX = Math.round(w * 0.435);
    const padX = 14;
    const leftW = Math.max(160, splitX - padX * 2);
    const rightX = splitX + 18;
    const rightW = Math.max(180, w - rightX - padX);

    panel.mountFrame("diag-triage-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: U.r2(splitX),
          y1: 12,
          x2: U.r2(splitX),
          y2: U.r2(h - 12),
          stroke: T.rule,
          "stroke-width": 0.85,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("PER-AGENT DISAGREEMENT NORMS  ||z_i − z̄||", {
          x: U.r2(padX),
          y: 19,
          className: "k-mono",
          "font-size": 7.6,
          "font-weight": "700",
          "letter-spacing": "0.08em",
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("SEMANTIC SYNTHESIS MARGINALIA", {
          x: U.r2(rightX),
          y: 19,
          className: "k-mono",
          "font-size": 7.6,
          "font-weight": "700",
          "letter-spacing": "0.08em",
          fill: T.inkMuted,
        })
      );
    });

    panel.clearInk();
    const activeIds = [];

    const shown = normRows.slice(0, 12);
    if (shown.length) {
      const maxNorm = Math.max(0.25, ...shown.map((r) => r.norm)) * 1.08;
      const topY = 30;
      const botY = h - 12;
      const rowStep = Math.min(27, Math.max(16, (botY - topY) / shown.length));
      const barThick = U.clamp(rowStep * 0.46, 6, 13);
      const glyphW = 16;
      const nameW = Math.min(98, Math.max(70, Math.round(leftW * 0.24)));
      const valW = 42;
      const barX = padX + glyphW + nameW + 4;
      const barW = Math.max(60, splitX - 16 - barX - valW);
      const nFs = shown.length > 9 ? 8.3 : 9.0;

      for (let i = 0; i < shown.length; i++) {
        const r = shown[i];
        const ry = topY + i * rowStep + rowStep * 0.5;
        const eid = "norm:" + r.sid;
        activeIds.push(eid);

        const col = r.isProcedural
          ? T.stone
          : r.isOrtho
            ? T.aubergine
            : i === 0
              ? T.terracotta
              : T.indigo;

        panel.syncEntity(
          eid,
          { x: 0, y: ry, contentKey: T.name + ":" + (r.focused ? 1 : 0) + ":" + (r.dimmed ? 1 : 0) },
          (g) => {
            const clickAttrs = data.onFocusSpeaker
              ? {
                  className: "k-hit",
                  onClick: (e) => data.onFocusSpeaker(r.sid, !!(e && e.shiftKey)),
                }
              : {};
            const rowG = ctx.el("g", Object.assign({ opacity: r.dimmed ? 0.28 : 1 }, clickAttrs));

            if (Glyphs && typeof Glyphs.drawVoiceGlyph === "function") {
              Glyphs.drawVoiceGlyph(rowG, {
                cx: padX + 5.5,
                cy: 0,
                role: r.glyphRole,
                isProcedural: r.isProcedural,
                active: true,
                baseRadius: shown.length > 9 ? 3.3 : 3.8,
                color: col,
                showArc: false,
                showAura: false,
              });
            }

            Svg.appendChild(
              rowG,
              ctx.text(U.trunc(r.shortName, 12), {
                x: U.r2(padX + glyphW),
                y: 0,
                dy: "0.35em",
                className: "k-sans",
                "font-size": nFs,
                "font-weight": r.focused || i === 0 || r.isOrtho ? "700" : "500",
                fill: r.focused ? T.indigo : r.isOrtho && !r.isProcedural ? T.aubergine : T.ink,
              })
            );

            Svg.appendChild(
              rowG,
              ctx.el("rect", {
                x: U.r2(barX),
                y: U.r2(-barThick / 2),
                width: U.r2(barW),
                height: U.r2(barThick),
                fill: T.strataWarm,
                "fill-opacity": isPaper ? 0.72 : 0.45,
              })
            );
            Svg.appendChild(
              rowG,
              ctx.el("rect", {
                x: U.r2(barX),
                y: U.r2(-barThick / 2),
                width: U.r2(Math.max(2, (r.norm / maxNorm) * barW)),
                height: U.r2(barThick),
                fill: col,
                "fill-opacity": i === 0 || r.isOrtho ? 0.88 : 0.72,
              })
            );

            Svg.appendChild(
              rowG,
              ctx.text(U.fmt(r.norm, 3), {
                x: U.r2(splitX - 16),
                y: 0,
                dy: "0.35em",
                "text-anchor": "end",
                className: "k-mono",
                "font-size": nFs - 0.3,
                "font-weight": i === 0 || r.isOrtho ? "700" : "500",
                fill: i === 0 ? T.terracotta : T.inkMuted,
              })
            );

            Svg.appendChild(g, rowG);
          }
        );
      }
    }

    panel.appendInk("diag-triage-synthesis", (ink) => {
      let curY = 36;
      const centerTitle = String(
        synth.center_of_disagreement || data.meta.center_of_disagreement || "Primary Deliberation Axis"
      ).trim();
      const titleFs = 15.0;
      const titleLines = U.wrapText(centerTitle, rightW, titleFs, 2, false);
      for (let i = 0; i < titleLines.length; i++) {
        Svg.appendChild(
          ink,
          ctx.text(titleLines[i], {
            x: U.r2(rightX),
            y: U.r2(curY + i * 19),
            className: "k-serif",
            "font-size": titleFs,
            "font-weight": "700",
            fill: T.inkStrong,
          })
        );
      }
      curY += titleLines.length * 19 + 4;

      const poles = Array.isArray(synth.disagreement_poles) ? synth.disagreement_poles : [];
      const factions = Array.isArray(synth.factions) ? synth.factions : [];
      const primaryFaction =
        factions.find((f) => String(f.dynamical_role || "").toLowerCase().includes("primary")) ||
        factions.slice().sort((a, b) => U.safeNum(b.consensus_weight, 0) - U.safeNum(a.consensus_weight, 0))[0] ||
        null;
      const orthoStance = synth.orthogonal_stance || null;

      const poleGap = 14;
      const poleW = (rightW - poleGap) / 2;
      const poleH = Math.min(78, Math.max(58, Math.round(h * 0.22)));

      const leftPoleTitle = poles[0] || (primaryFaction && primaryFaction.topic) || "Majority Pole";
      const leftPoleSub = primaryFaction
        ? (Array.isArray(primaryFaction.members) ? primaryFaction.members.slice(0, 2).join(", ") : "") +
          " · " +
          String(primaryFaction.dynamical_role || "Primary Attractor")
        : "Primary thematic anchor";

      const rightPoleTitle = poles[1] || (orthoStance && orthoStance.topic) || "Counter-Pole / Dissent";
      const rightPoleSub = orthoStance
        ? (Array.isArray(orthoStance.members) ? orthoStance.members.slice(0, 2).join(", ") : "") +
          " · sinθ=" +
          U.fmt(orthoStance.orthogonality_sin_theta, 2)
        : "Minority / orthogonal tension";

      const drawPoleBox = (px, py, pw, ph, kicker, heading, detail, accent, softBg) => {
        Svg.appendChild(
          ink,
          ctx.el("rect", {
            x: U.r2(px),
            y: U.r2(py),
            width: U.r2(pw),
            height: U.r2(ph),
            fill: softBg,
            "fill-opacity": isPaper ? 0.52 : 0.34,
            stroke: T.ruleSoft,
            "stroke-width": 0.65,
          })
        );
        Svg.appendChild(
          ink,
          ctx.el("line", {
            x1: U.r2(px),
            y1: U.r2(py),
            x2: U.r2(px + pw),
            y2: U.r2(py),
            stroke: accent,
            "stroke-width": 1.8,
          })
        );
        Svg.appendChild(
          ink,
          ctx.text(kicker, {
            x: U.r2(px + 9),
            y: U.r2(py + 13),
            className: "k-mono",
            "font-size": 7.0,
            "font-weight": "700",
            "letter-spacing": "0.08em",
            fill: accent,
          })
        );
        Svg.appendChild(
          ink,
          ctx.text(U.trunc(heading, Math.max(14, Math.floor((pw - 18) / 6.2))), {
            x: U.r2(px + 9),
            y: U.r2(py + 29),
            className: "k-serif",
            "font-size": 10.6,
            "font-weight": "700",
            fill: T.inkStrong,
          })
        );
        const detLines = U.wrapText(detail, pw - 18, 8.2, 2, false);
        for (let i = 0; i < detLines.length; i++) {
          Svg.appendChild(
            ink,
            ctx.text(detLines[i], {
              x: U.r2(px + 9),
              y: U.r2(py + 44 + i * 11.5),
              className: "k-sans",
              "font-size": 8.2,
              fill: T.inkMuted,
            })
          );
        }
      };

      drawPoleBox(
        rightX,
        curY,
        poleW,
        poleH,
        "POLE A · MAJORITY / ATTRACTOR",
        leftPoleTitle,
        leftPoleSub,
        T.indigo,
        T.indigoSoft
      );
      drawPoleBox(
        rightX + poleW + poleGap,
        curY,
        poleW,
        poleH,
        "POLE B · MINORITY / ORTHOGONAL",
        rightPoleTitle,
        rightPoleSub,
        T.terracotta,
        T.terracottaSoft
      );
      curY += poleH + 14;

      const kwList = Array.isArray(synth.disagreement_keywords)
        ? synth.disagreement_keywords.filter(Boolean).slice(0, 7)
        : [];
      if (kwList.length) {
        Svg.appendChild(
          ink,
          ctx.text("WEDGE TERMS", {
            x: U.r2(rightX),
            y: U.r2(curY + 8),
            className: "k-mono",
            "font-size": 7.2,
            "font-weight": "700",
            "letter-spacing": "0.08em",
            fill: T.inkFaint,
          })
        );
        let kx = rightX + 74;
        let ky = curY;
        const maxKx = rightX + rightW;
        for (let i = 0; i < kwList.length; i++) {
          const term = String(kwList[i]).trim();
          const tw = Math.ceil(U.approxTextWidth(term, 8.0, true) + 12);
          if (kx + tw > maxKx) {
            kx = rightX;
            ky += 19;
          }
          if (ky > curY + 22) break;
          Svg.appendChild(
            ink,
            ctx.el("rect", {
              x: U.r2(kx),
              y: U.r2(ky - 2),
              width: U.r2(tw),
              height: 15,
              rx: 2,
              fill: T.strataWarm,
              stroke: T.rule,
              "stroke-width": 0.65,
            })
          );
          Svg.appendChild(
            ink,
            ctx.text(term, {
              x: U.r2(kx + tw / 2),
              y: U.r2(ky + 5.5),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 8.0,
              fill: T.ink,
            })
          );
          kx += tw + 6;
        }
        curY = ky + 22;
      }

      const footReserve = 22;
      const availQuoteH = h - curY - footReserve - 8;
      const rawQuote = String(
        synth.centroid_statement || synth.center_of_disagreement_statement || ""
      ).trim();
      if (rawQuote && availQuoteH >= 38) {
        Svg.appendChild(
          ink,
          ctx.text("VERBATIM ROOM TAKEAWAY", {
            x: U.r2(rightX),
            y: U.r2(curY + 6),
            className: "k-mono",
            "font-size": 7.2,
            "font-weight": "700",
            "letter-spacing": "0.08em",
            fill: T.viridian,
          })
        );
        const qTop = curY + 14;
        const qFs = 10.2;
        const lineH = 15.2;
        const maxLines = Math.max(2, Math.min(4, Math.floor((availQuoteH - 18) / lineH)));
        const qLines = U.wrapText("“" + rawQuote + "”", rightW - 18, qFs, maxLines, false);
        const qBlockH = qLines.length * lineH + 4;

        Svg.appendChild(
          ink,
          ctx.el("rect", {
            x: U.r2(rightX),
            y: U.r2(qTop),
            width: 2.5,
            height: U.r2(qBlockH),
            fill: T.viridian,
          })
        );
        for (let i = 0; i < qLines.length; i++) {
          Svg.appendChild(
            ink,
            ctx.text(qLines[i], {
              x: U.r2(rightX + 11),
              y: U.r2(qTop + 11 + i * lineH),
              className: "k-serif",
              "font-style": "italic",
              "font-size": qFs,
              fill: T.ink,
            })
          );
        }
      }

      const footBits = [];
      if (synth.centroid_concept) footBits.push("Centroid: " + U.trunc(synth.centroid_concept, 64));
      if (synth.effective_channels_k_star != null) {
        footBits.push(
          "K*=" +
            U.fmt(synth.effective_channels_k_star, 2) +
            (synth.total_channels_identified != null ? "/" + synth.total_channels_identified : "")
        );
      }
      if (footBits.length) {
        Svg.appendChild(
          ink,
          ctx.el("line", {
            x1: U.r2(rightX),
            y1: U.r2(h - 24),
            x2: U.r2(rightX + rightW),
            y2: U.r2(h - 24),
            stroke: T.ruleSoft,
            "stroke-width": 0.7,
          })
        );
        Svg.appendChild(
          ink,
          ctx.text(footBits.join("  ·  "), {
            x: U.r2(rightX),
            y: U.r2(h - 11),
            className: "k-mono",
            "font-size": 7.8,
            fill: T.inkMuted,
          })
        );
      }
    });

    panel.pruneEntities(activeIds);
  }

  function drawCompactSynthesisStrip(svg, ctx, x, y, w, h, data) {
    const synth = data.synth || {};
    const isPaper = T.name === "paper";
    const g = ctx.el("g", { className: "k-compact-synthesis" });
    Svg.appendChild(
      g,
      ctx.el("rect", {
        x: U.r2(x),
        y: U.r2(y),
        width: U.r2(w),
        height: U.r2(h),
        fill: T.strata,
        stroke: T.rule,
        "stroke-width": 0.75,
      })
    );
    Svg.appendChild(
      g,
      ctx.el("rect", {
        x: U.r2(x),
        y: U.r2(y),
        width: 3,
        height: U.r2(h),
        fill: T.viridian,
      })
    );
    const center = String(
      synth.center_of_disagreement || data.meta.center_of_disagreement || "Primary Deliberation Axis"
    ).trim();
    const kws = Array.isArray(synth.disagreement_keywords)
      ? synth.disagreement_keywords.slice(0, 6).join(" · ")
      : "";
    const quote = String(synth.centroid_statement || "").trim();

    Svg.appendChild(
      g,
      ctx.text("CENTER OF DISAGREEMENT", {
        x: U.r2(x + 14),
        y: U.r2(y + 15),
        className: "k-mono",
        "font-size": 7.4,
        "font-weight": "700",
        "letter-spacing": "0.09em",
        fill: T.viridian,
      })
    );
    if (kws) {
      Svg.appendChild(
        g,
        ctx.text("WEDGE: " + U.trunc(kws, 74), {
          x: U.r2(x + w - 12),
          y: U.r2(y + 15),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.6,
          fill: T.inkMuted,
        })
      );
    }
    Svg.appendChild(
      g,
      ctx.text(U.trunc(center, 66), {
        x: U.r2(x + 14),
        y: U.r2(y + 34),
        className: "k-serif",
        "font-size": 13.0,
        "font-weight": "700",
        fill: T.inkStrong,
      })
    );
    if (quote && h >= 62) {
      const qLine = U.wrapText("“" + quote + "”", w - 28, 9.0, 1, false)[0] || "";
      Svg.appendChild(
        g,
        ctx.text(qLine, {
          x: U.r2(x + 14),
          y: U.r2(y + 52),
          className: "k-serif",
          "font-style": "italic",
          "font-size": 9.0,
          fill: isPaper ? T.inkMuted : T.ink,
        })
      );
    }
    Svg.appendChild(svg, g);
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
    const defaultH = cfg.density === "dossier" ? 1080 : 760;
    const height = U.safeNum(cfg.height, defaultH);
    const isDossier = cfg.density === "dossier" || height >= 940;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "diagnostic" });

    const data = prepareDiagnosticData(bundle, st);
    const prunL2Col =
      data.prunedL2 == null
        ? T.indigo
        : data.prunedL2 >= 1.0
          ? T.terracotta
          : data.prunedL2 >= 0.85
            ? T.ochre
            : T.viridian;
    const cosCol =
      data.meanOffDiagCos == null
        ? T.indigo
        : data.meanOffDiagCos >= 0.35
          ? T.viridian
          : data.meanOffDiagCos >= 0.15
            ? T.ochre
            : T.terracotta;

    const kpis = [
      {
        label: "CONIC MAX sinθ",
        value: data.maxSinTheta != null ? U.fmt(data.maxSinTheta, 3) : "—",
        accent:
          data.maxSinTheta != null && data.maxSinTheta >= data.orthoThresh
            ? T.terracotta
            : T.aubergine,
        valueColor:
          data.maxSinTheta != null && data.maxSinTheta >= data.orthoThresh
            ? T.terracotta
            : T.inkStrong,
      },
      {
        label: "PRUNED |λ₂|",
        value: data.prunedL2 != null ? U.fmt(data.prunedL2, 3) : "—",
        accent: prunL2Col,
        valueColor: prunL2Col,
      },
      {
        label: "PRUNED T_CERT",
        value: formatTcertShort(data.prunedTcert, data.prunedL2),
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "ORTHO AGENT",
        value: U.trunc(data.orthoShortName, 9),
        accent: data.orthoIsProc ? T.stone : T.aubergine,
        valueColor: data.orthoIsProc ? T.stone : T.aubergine,
      },
      {
        label: "MEAN COS",
        value: data.meanOffDiagCos != null ? U.fmt(data.meanOffDiagCos, 3) : "—",
        accent: cosCol,
        valueColor: T.inkStrong,
      },
    ];

    const disputeAxis =
      data.meta.center_of_disagreement && String(data.meta.center_of_disagreement).trim()
        ? String(data.meta.center_of_disagreement).trim()
        : "";
    const subtitle = disputeAxis
      ? "Dispute Axis: " + disputeAxis
      : (data.meta.title ? U.trunc(data.meta.title, 44) + " · " : "") +
        "NNLS conic orthogonality, counterfactual pruning & full-space terminal cosine triage";
    const domainTag = String(data.meta.domain || "DELIBERATION").toUpperCase();

    const mastBot =
      Glyphs && typeof Glyphs.drawMasthead === "function"
        ? Glyphs.drawMasthead(svg, width, {
            margin: 40,
            plateId: "PLATE XIX",
            domainTag,
            title: "Faction Conic Orthogonality & Triage",
            subtitle,
            metaRight:
              "N=" + data.speakersArr.length + " · NNLS CONIC · FULL-D COSINE",
            kpis,
            kpiCellWidth: 106,
          })
        : 106;

    const margin = 40;
    const totalW = width - margin * 2;
    const topY = mastBot + 12;
    const botY = height - 42;
    const bodyH = Math.max(220, botY - topY);

    const conicRight =
      "thr=" + U.fmt(data.orthoThresh, 2) + " · ✦ Ortho vs ✧ Procedural Chair";
    const cosRight =
      data.nMat + "×" + data.nMat + " lossless · Mean=" + U.fmt(data.meanOffDiagCos, 3);

    if (isDossier) {
      const rowGap = 14;
      const colGap = 18;
      const row1H = Math.round((bodyH - rowGap) * 0.56);
      const row2H = bodyH - rowGap - row1H;
      const row2Y = topY + row1H + rowGap;

      const leftW = Math.round((totalW - colGap) * 0.475);
      const rightW = totalW - colGap - leftW;

      const pA = mountBroadsheetZone(
        svg,
        ctx,
        "diagnostic-conic",
        margin,
        topY,
        leftW,
        row1H,
        "A",
        "NNLS Conic Orthogonality & Pruning",
        conicRight
      );
      renderConicOrthogonalityPanel(pA, bundle, st, { ctx, data, isDossier: true });

      const pB = mountBroadsheetZone(
        svg,
        ctx,
        "diagnostic-cosine",
        margin + leftW + colGap,
        topY,
        rightW,
        row1H,
        "B",
        "Terminal Pairwise Cosine Matrix",
        cosRight
      );
      renderCosineHeatmapPanel(pB, bundle, st, { ctx, data, isDossier: true });

      const pC = mountBroadsheetZone(
        svg,
        ctx,
        "diagnostic-triage",
        margin,
        row2Y,
        totalW,
        row2H,
        "C",
        "Disagreement Norms & Synthesis Marginalia",
        "Terminal ||z_i − z̄|| · Editorial Room Takeaway"
      );
      renderDisagreementTriagePanel(pC, bundle, st, { ctx, data, isDossier: true });
    } else {
      const rowGap = 10;
      const colGap = 14;
      const stripH = 66;
      const topH = Math.max(220, bodyH - stripH - rowGap);
      const leftW = Math.round((totalW - colGap) * 0.48);
      const rightW = totalW - colGap - leftW;

      const pA = mountBroadsheetZone(
        svg,
        ctx,
        "diagnostic-conic",
        margin,
        topY,
        leftW,
        topH,
        "A",
        "NNLS Conic Orthogonality & Pruning",
        conicRight
      );
      renderConicOrthogonalityPanel(pA, bundle, st, { ctx, data, isDossier: false });

      const pB = mountBroadsheetZone(
        svg,
        ctx,
        "diagnostic-cosine",
        margin + leftW + colGap,
        topY,
        rightW,
        topH,
        "B",
        "Terminal Pairwise Cosine Matrix",
        cosRight
      );
      renderCosineHeatmapPanel(pB, bundle, st, { ctx, data, isDossier: false });

      drawCompactSynthesisStrip(svg, ctx, margin, topY + topH + rowGap, totalW, stripH, data);
    }

    if (Glyphs && typeof Glyphs.drawColophon === "function") {
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "Exact NNLS Conic Orthogonality sin(θ_k+) · Counterfactual Spectral Pruning · Maryanskyy (2603.20324) Chair Split · Full-D Cosine",
        "PLATE XIX · DIAGNOSTIC"
      );
    }

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("diagnostic", "conic_orthogonality", renderConicOrthogonalityPanel, {
      letter: "A",
      title: "NNLS Conic Orthogonality & Counterfactual Pruning",
      rightNote: "EXACT NNLS · CHAIR SPLIT",
      width: 560,
      height: 480,
    });
    Panels.register("diagnostic", "cosine_heatmap", renderCosineHeatmapPanel, {
      letter: "B",
      title: "Full-D Terminal Pairwise Cosine Matrix",
      rightNote: "ZERO-PCA FULL-D",
      width: 580,
      height: 480,
    });
    Panels.register("diagnostic", "disagreement_triage", renderDisagreementTriagePanel, {
      letter: "C",
      title: "Disagreement Norms & Semantic Synthesis Marginalia",
      rightNote: "ROOM TAKEAWAY · WEDGE TERMS",
      width: 1120,
      height: 360,
    });
  }

  return { render };
});
