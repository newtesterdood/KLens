(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.ribbons = mod;
  root.KLensLensRibbons = mod;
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

  function signedFmt(val, digits) {
    const d = digits == null ? 2 : digits;
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const eps = 0.5 * Math.pow(10, -d);
    const clean = Math.abs(n) < eps ? 0 : n;
    return (clean >= 0 ? "+" : "−") + Math.abs(clean).toFixed(d);
  }

  function fmtFixed(val, digits) {
    const d = digits == null ? 2 : digits;
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const eps = 0.5 * Math.pow(10, -d);
    const clean = Math.abs(n) < eps ? 0 : n;
    return clean.toFixed(d);
  }

  function shortFieldLabel(f, maxChars) {
    const raw =
      (f && Array.isArray(f.terms) && f.terms.length
        ? f.terms
            .slice(0, 2)
            .map((t) => {
              const s = String(t || "").trim();
              return s ? s.charAt(0).toUpperCase() + s.slice(1).toLowerCase() : "";
            })
            .filter(Boolean)
            .join(" / ")
        : "") || String((f && f.label) || "Stratum");
    return U.trunc(raw, maxChars || 18);
  }

  function resolveBackboneLabel(meta) {
    const enc = (meta && meta.encoder) || {};
    if (enc.backbone && String(enc.backbone).trim()) {
      const base = String(enc.backbone).trim().split("/").pop();
      const prec = enc.precision ? " (" + String(enc.precision).trim() + ")" : "";
      return U.trunc(base + prec, 22);
    }
    const mode = String(enc.mode || "").trim().toLowerCase();
    if (mode === "tfidf") return "TF-IDF";
    if (enc.encoder_class) return U.trunc(String(enc.encoder_class), 20);
    return mode ? mode.toUpperCase() : "DENSE";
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
        ctx.text(U.trunc(message || "Insufficient positional ribbon telemetry", 76), {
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

  function verticalBezierRibbon(cx, ys, halfWidths) {
    const n = ys.length;
    if (n === 0) return "";
    if (n === 1) {
      const hw = halfWidths[0];
      return (
        "M " +
        U.r2(cx - hw) +
        " " +
        U.r2(ys[0]) +
        " L " +
        U.r2(cx + hw) +
        " " +
        U.r2(ys[0]) +
        " Z"
      );
    }
    let d = "M " + U.r2(cx + halfWidths[0]) + " " + U.r2(ys[0]);
    for (let i = 0; i < n - 1; i++) {
      const y0 = ys[i];
      const y1 = ys[i + 1];
      const my = (y0 + y1) * 0.5;
      const x0 = cx + halfWidths[i];
      const x1 = cx + halfWidths[i + 1];
      d +=
        " C " +
        U.r2(x0) +
        " " +
        U.r2(my) +
        ", " +
        U.r2(x1) +
        " " +
        U.r2(my) +
        ", " +
        U.r2(x1) +
        " " +
        U.r2(y1);
    }
    d += " L " + U.r2(cx - halfWidths[n - 1]) + " " + U.r2(ys[n - 1]);
    for (let i = n - 1; i > 0; i--) {
      const y0 = ys[i];
      const y1 = ys[i - 1];
      const my = (y0 + y1) * 0.5;
      const x0 = cx - halfWidths[i];
      const x1 = cx - halfWidths[i - 1];
      d +=
        " C " +
        U.r2(x0) +
        " " +
        U.r2(my) +
        ", " +
        U.r2(x1) +
        " " +
        U.r2(my) +
        ", " +
        U.r2(x1) +
        " " +
        U.r2(y1);
    }
    return d + " Z";
  }

  function segmentRibbonPath(cx, y0, hw0, y1, hw1) {
    const my = (y0 + y1) * 0.5;
    return (
      "M " +
      U.r2(cx - hw0) +
      " " +
      U.r2(y0) +
      " L " +
      U.r2(cx + hw0) +
      " " +
      U.r2(y0) +
      " C " +
      U.r2(cx + hw0) +
      " " +
      U.r2(my) +
      ", " +
      U.r2(cx + hw1) +
      " " +
      U.r2(my) +
      ", " +
      U.r2(cx + hw1) +
      " " +
      U.r2(y1) +
      " L " +
      U.r2(cx - hw1) +
      " " +
      U.r2(y1) +
      " C " +
      U.r2(cx - hw1) +
      " " +
      U.r2(my) +
      ", " +
      U.r2(cx - hw0) +
      " " +
      U.r2(my) +
      ", " +
      U.r2(cx - hw0) +
      " " +
      U.r2(y0) +
      " Z"
    );
  }

  function buildRibbonsContext(bundle, state) {
    const st = state || {};
    const meta = (bundle && bundle.meta) || {};
    const env = (bundle && bundle.lenses && bundle.lenses.envelopes) || {};
    const rawFields = Array.isArray(env.fields) ? env.fields : [];
    const K = rawFields.length;
    const rawStrata = Array.isArray(env.strata_order) ? env.strata_order : [];
    const strataOrder =
      rawStrata.length === K
        ? rawStrata.map((n) => Number(n)).filter((n) => n >= 0 && n < K)
        : rawFields
            .map((f, idx) => ({ idx, z: Array.isArray(f.center) ? U.safeNum(f.center[2], 0) : 0 }))
            .sort((a, b) => b.z - a.z)
            .map((x) => x.idx);

    const rounds = Array.isArray(env.rounds) ? env.rounds : [];
    const bundleRounds = Array.isArray(bundle && bundle.rounds) ? bundle.rounds : [];
    const nRounds = rounds.length || bundleRounds.length || 1;
    const time = U.resolveTime(bundle, st);
    const nowIdx = U.clamp(time.nowIdx, 0, Math.max(0, nRounds - 1));
    const isFinalRound = nowIdx >= nRounds - 1;
    const roundTag = rounds[nowIdx] != null ? "R" + rounds[nowIdx] : "R" + (nowIdx + 1);

    const focusSet = U.normalizeFocus(st.focus != null ? st.focus : st.focusSpeakerIds);
    const basinFocus = st.basinFocus != null ? Number(st.basinFocus) : null;

    const profileMap =
      Glyphs && typeof Glyphs.buildSpeakerProfileMap === "function"
        ? Glyphs.buildSpeakerProfileMap(bundle)
        : new Map();
    const isPaper = T.name === "paper";

    const fields = rawFields.map((f, idx) => {
      const center = Array.isArray(f.center) ? f.center : [0, 0, 0];
      const fid = f.field_id != null ? Number(f.field_id) : idx + 1;
      const col = mineralColor(idx);
      const eta = U.clamp(U.safeNum(f.in_plane_fidelity, 0), 0, 1);
      return {
        idx,
        fieldId: fid,
        code: "F" + fid,
        label: String(f.label || "Field " + fid),
        shortLabel: shortFieldLabel(f, 18),
        cz: U.safeNum(center[2], 0),
        eta,
        inPlane: eta >= 0.65,
        color: col,
        textCol: isPaper ? U.blendHex(col, T.inkStrong, 0.18) : col,
        focused: basinFocus != null && (basinFocus === idx || basinFocus === fid),
      };
    });

    const orthoName = env.orthogonal_speaker ? String(env.orthogonal_speaker).trim() : null;
    const rawProfiles = Array.isArray(env.speaker_profiles) ? env.speaker_profiles : [];
    const speakerProfiles = rawProfiles.map((sp, idx) => {
      const sid = sp.speaker_id != null ? Number(sp.speaker_id) : idx;
      const prof = profileMap.get(sid) || {};
      const rProfs = Array.isArray(sp.round_profiles) ? sp.round_profiles : [];
      const curProfile =
        !isFinalRound && rProfs[nowIdx]
          ? rProfs[nowIdx]
          : Array.isArray(sp.final_profile)
            ? sp.final_profile
            : rProfs[rProfs.length - 1] || [];
      const initProfile = Array.isArray(sp.initial_profile) ? sp.initial_profile : curProfile;
      const isOrtho =
        Boolean(sp.is_orthogonal || prof.isOrthogonal) ||
        (orthoName != null && String(sp.speaker || "").trim() === orthoName);
      const isProc = Boolean(prof.isProcedural);
      const role = isProc ? "Procedural" : isOrtho ? "Orthogonal" : prof.role || "Consensus";
      const roleCol =
        Glyphs && typeof Glyphs.roleColor === "function"
          ? Glyphs.roleColor(role, isProc)
          : mineralColor(idx);
      const ribbonCol = isOrtho
        ? T.aubergine
        : isProc
          ? T.stone
          : role.toLowerCase().includes("contra")
            ? T.terracotta
            : mineralColor(idx);

      let sharpness = U.safeNum(sp.sharpness, 0);
      let shiftTv = U.safeNum(sp.shift_tv, 0);
      if (!isFinalRound) {
        let sum = 0;
        let sq = 0;
        let l1 = 0;
        for (let m = 0; m < curProfile.length; m++) {
          const vc = Math.max(0, U.safeNum(curProfile[m], 0));
          const vi = Math.max(0, U.safeNum(initProfile[m], 0));
          sum += vc;
          sq += vc * vc;
          l1 += Math.abs(vc - vi);
        }
        sharpness = sum > 1e-9 ? U.clamp(sq, 0, 1) : 0;
        shiftTv = sum > 1e-9 ? U.clamp(l1 * 0.5, 0, 1) : 0;
      }

      return {
        idx,
        sid,
        name: String(sp.speaker || "Speaker " + idx),
        shortName: String(sp.short_speaker || prof.shortName || U.trunc(sp.speaker, 12)),
        isOrthogonal: isOrtho,
        isProcedural: isProc,
        role,
        roleCol,
        ribbonCol,
        anchoringNorm: prof.anchoringNorm != null ? prof.anchoringNorm : 0.45,
        uptakeNorm: prof.uptakeNorm != null ? prof.uptakeNorm : 0.35,
        lowConfidence: Boolean(prof.lowConfidence),
        curProfile,
        initProfile,
        sharpness,
        shiftTv,
        focused: focusSet.has(sid),
      };
    });

    const rawOrder = Array.isArray(env.speaker_order) ? env.speaker_order : [];
    const speakerOrder =
      rawOrder.length === speakerProfiles.length
        ? rawOrder.map((i) => Number(i)).filter((i) => i >= 0 && i < speakerProfiles.length)
        : speakerProfiles.map((_, i) => i);

    const allOrdered = speakerOrder.map((i) => speakerProfiles[i]).filter(Boolean);
    let shownProfiles = allOrdered;
    let overflowCount = 0;
    if (allOrdered.length > 16) {
      const keep = new Set();
      allOrdered.forEach((sp, i) => {
        if (sp.focused || sp.isOrthogonal) keep.add(i);
      });
      for (let i = 0; i < allOrdered.length && keep.size < 14; i++) keep.add(i);
      shownProfiles = Array.from(keep)
        .sort((a, b) => a - b)
        .map((i) => allOrdered[i]);
      overflowCount = allOrdered.length - shownProfiles.length;
    }

    const roundOverlap = Array.isArray(env.round_mean_overlap) ? env.round_mean_overlap : [];
    const roundKStar = Array.isArray(env.round_k_star) ? env.round_k_star : [];
    const curOverlap = roundOverlap.length
      ? U.safeNum(roundOverlap[Math.min(nowIdx, roundOverlap.length - 1)], 0)
      : 0;
    const curKStar = roundKStar.length
      ? U.safeNum(roundKStar[Math.min(nowIdx, roundKStar.length - 1)], 0)
      : 0;

    let nActive = 0;
    if (bundleRounds[nowIdx] && Array.isArray(bundleRounds[nowIdx].speaker_states)) {
      nActive = bundleRounds[nowIdx].speaker_states.filter(
        (ss) => ss && ss.present !== false
      ).length;
    }
    if (nActive <= 0) {
      nActive = speakerProfiles.filter(
        (sp) =>
          Array.isArray(sp.curProfile) &&
          sp.curProfile.some((v) => U.safeNum(v, 0) > 1e-6)
      ).length;
    }
    if (nActive <= 0) {
      nActive = Math.max(
        1,
        speakerProfiles.length ||
          (Array.isArray(bundle && bundle.speakers) ? bundle.speakers.length : 1)
      );
    }
    const utilRatio = U.clamp(curKStar / Math.max(1, nActive), 0, 1);

    return {
      meta,
      st,
      env,
      fields,
      K,
      strataOrder,
      rounds,
      nRounds,
      nowIdx,
      roundTag,
      allOrdered,
      shownProfiles,
      overflowCount,
      roundOverlap,
      roundKStar,
      curOverlap,
      curKStar,
      nActive,
      utilRatio,
      focusSet,
      basinFocus,
      backboneLabel: resolveBackboneLabel(meta),
      onFocusSpeaker: typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null,
      onFocusBasin: typeof st.onFocusBasin === "function" ? st.onFocusBasin : null,
      onSeekRound: typeof st.onSeekRound === "function" ? st.onSeekRound : null,
    };
  }

  function renderSpinesPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const rc = cfg.rc || buildRibbonsContext(bundle, state);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isPaper = T.name === "paper";
    const K = rc.strataOrder.length;
    const M = rc.shownProfiles.length;

    if (!K || !M) {
      panel.mountFrame("rib-spines-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "Insufficient positional ribbon data");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const isCompactH = h < 380;
    const leftRailW = isCompactH ? 186 : 212;
    const rightPad = rc.overflowCount > 0 ? 52 : 24;
    const headerH = isCompactH ? 62 : 76;
    const footerH = 22;
    const plotX = leftRailW;
    const plotW = Math.max(180, w - leftRailW - rightPad);
    const stageTop = headerH + 14;
    const stageBot = h - footerH - 14;
    const stageH = Math.max(96, stageBot - stageTop);

    const bandStep = K > 1 ? stageH / K : stageH;
    const ys = [];
    for (let r = 0; r < K; r++) {
      ys.push(stageTop + (r + 0.5) * bandStep);
    }
    const bandHalfH = U.clamp(bandStep * 0.37, 10, 32);

    const colStep = plotW / Math.max(1, M);
    const colXs = rc.shownProfiles.map((_, i) => plotX + (i + 0.5) * colStep);
    const maxHalfW = U.clamp(colStep * 0.39, 10, 44);

    panel.mountFrame(
      "rib-spines-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name + ":" + String(rc.basinFocus),
      (frame) => {
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(leftRailW - 6),
            y1: 8,
            x2: U.r2(leftRailW - 6),
            y2: U.r2(h - footerH - 4),
            stroke: T.rule,
            "stroke-width": 0.75,
          })
        );

        Svg.appendChild(
          frame,
          ctx.text("PC3 STRATA (+ → −)", {
            x: 14,
            y: isCompactH ? 24 : 30,
            className: "k-mono",
            "font-size": 7.8,
            "font-weight": "700",
            "letter-spacing": "0.09em",
            fill: T.inkMuted,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text("Width & opacity = â_i,m", {
            x: 14,
            y: isCompactH ? 38 : 45,
            className: "k-serif",
            "font-style": "italic",
            "font-size": 8.2,
            fill: T.inkMuted,
          })
        );

        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: 12,
            y1: U.r2(headerH),
            x2: U.r2(w - 12),
            y2: U.r2(headerH),
            stroke: T.rule,
            "stroke-width": 0.75,
          })
        );

        rc.strataOrder.forEach((m, rIdx) => {
          const f = rc.fields[m];
          if (!f) return;
          const cy = ys[rIdx];
          const dimmed = rc.basinFocus != null && !f.focused;
          const clickAttrs = rc.onFocusBasin
            ? { className: "k-hit", onClick: () => rc.onFocusBasin(f.idx) }
            : {};
          const sg = ctx.el("g", Object.assign({ opacity: dimmed ? 0.25 : 1 }, clickAttrs));

          Svg.appendChild(
            sg,
            ctx.el("rect", {
              x: U.r2(plotX),
              y: U.r2(cy - bandHalfH),
              width: U.r2(plotW),
              height: U.r2(bandHalfH * 2),
              fill: f.color,
              "fill-opacity": f.focused ? (isPaper ? 0.13 : 0.2) : isPaper ? 0.05 : 0.085,
            })
          );
          Svg.appendChild(
            sg,
            ctx.el("line", {
              x1: U.r2(plotX),
              y1: U.r2(cy),
              x2: U.r2(plotX + plotW),
              y2: U.r2(cy),
              stroke: f.color,
              "stroke-opacity": f.focused ? 0.72 : 0.34,
              "stroke-width": f.focused ? 1.15 : 0.75,
              "stroke-dasharray": f.inPlane ? "2 3" : "4 3",
            })
          );

          Svg.appendChild(
            sg,
            ctx.el("circle", {
              cx: 15,
              cy: U.r2(cy - 6),
              r: 3.2,
              fill: f.color,
            })
          );
          const lblChars = Math.max(9, Math.floor((leftRailW - 34) / 5.4));
          Svg.appendChild(
            sg,
            ctx.text(f.code + " " + U.trunc(f.shortLabel, lblChars), {
              x: 24,
              y: U.r2(cy - 6),
              dy: "0.35em",
              className: "k-sans",
              "font-size": isCompactH ? 8.3 : 9.0,
              "font-weight": "700",
              fill: f.textCol,
            })
          );
          Svg.appendChild(
            sg,
            ctx.text("z=" + signedFmt(f.cz, 2) + " · η=" + Math.round(f.eta * 100) + "%", {
              x: 24,
              y: U.r2(cy + (isCompactH ? 6.5 : 8)),
              dy: "0.35em",
              className: "k-mono",
              "font-size": isCompactH ? 7.3 : 7.8,
              fill: T.inkMuted,
            })
          );

          Svg.appendChild(frame, sg);
        });

        const footY = h - 10;
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: 12,
            y1: U.r2(h - footerH),
            x2: U.r2(w - 12),
            y2: U.r2(h - footerH),
            stroke: T.ruleSoft,
            "stroke-width": 0.7,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text(
            "Filled spine = " +
              rc.roundTag +
              " commitment · Dashed outline = R1 start · Aubergine column = Orthogonal Dissenter · Ordered by overlap",
            {
              x: 14,
              y: U.r2(footY),
              dy: "0.3em",
              className: "k-mono",
              "font-size": 7.6,
              fill: T.inkMuted,
            }
          )
        );
        if (rc.overflowCount > 0) {
          Svg.appendChild(
            frame,
            ctx.text("+" + rc.overflowCount + " quiet voices", {
              x: U.r2(w - 14),
              y: U.r2(footY),
              dy: "0.3em",
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 7.7,
              "font-weight": "700",
              fill: T.ochre,
            })
          );
        }
      }
    );

    panel.clearInk();
    const activeIds = [];

    rc.shownProfiles.forEach((sp, ci) => {
      const cx = colXs[ci];
      const dimmed = rc.focusSet.size > 0 && !sp.focused;
      const eid = "spine:" + sp.sid;
      activeIds.push(eid);

      const curShares = rc.strataOrder.map((m) => U.clamp(U.safeNum(sp.curProfile[m], 0), 0, 1));
      const initShares = rc.strataOrder.map((m) => U.clamp(U.safeNum(sp.initProfile[m], 0), 0, 1));
      const curHW = curShares.map((s) => Math.max(1.8, s * maxHalfW));
      const initHW = initShares.map((s) => Math.max(1.2, s * maxHalfW));

      panel.syncEntity(
        eid,
        {
          x: 0,
          y: 0,
          contentKey:
            T.name +
            ":" +
            rc.roundTag +
            ":" +
            (dimmed ? 0 : 1) +
            ":" +
            (sp.focused ? 1 : 0) +
            ":" +
            U.r2(w) +
            "x" +
            U.r2(h),
        },
        (g) => {
          const clickAttrs = rc.onFocusSpeaker
            ? {
                className: "k-hit",
                onClick: (e) => rc.onFocusSpeaker(sp.sid, !!(e && e.shiftKey)),
              }
            : {};
          const wrap = ctx.el("g", Object.assign({ opacity: dimmed ? 0.22 : 1 }, clickAttrs));

          if (sp.isOrthogonal || sp.focused) {
            const hlW = Math.max(26, colStep - 4);
            const hlAccent = sp.isOrthogonal ? T.aubergine : sp.ribbonCol;
            const hlSoft = sp.isOrthogonal ? T.aubergineSoft : U.blendHex(T.strata, hlAccent, 0.12);
            Svg.appendChild(
              wrap,
              ctx.el("rect", {
                x: U.r2(cx - hlW / 2),
                y: 2,
                width: U.r2(hlW),
                height: U.r2(h - footerH - 4),
                fill: hlSoft,
                "fill-opacity": isPaper ? 0.52 : 0.38,
                stroke: hlAccent,
                "stroke-opacity": sp.focused ? 0.85 : 0.45,
                "stroke-width": sp.focused ? 1.1 : 0.75,
              })
            );
            Svg.appendChild(
              wrap,
              ctx.el("line", {
                x1: U.r2(cx - hlW / 2),
                y1: 2,
                x2: U.r2(cx + hlW / 2),
                y2: 2,
                stroke: hlAccent,
                "stroke-width": 2.4,
              })
            );
          }

          Svg.appendChild(
            wrap,
            ctx.el("line", {
              x1: U.r2(cx),
              y1: U.r2(ys[0] - bandHalfH * 0.6),
              x2: U.r2(cx),
              y2: U.r2(ys[ys.length - 1] + bandHalfH * 0.6),
              stroke: sp.isOrthogonal ? T.aubergine : T.rule,
              "stroke-opacity": sp.isOrthogonal ? 0.45 : 0.85,
              "stroke-width": 0.85,
            })
          );

          const glyphY = isCompactH ? 16 : 19;
          Glyphs.drawVoiceGlyph(wrap, {
            cx,
            cy: glyphY,
            role: sp.role,
            isProcedural: sp.isProcedural,
            anchoringNorm: sp.anchoringNorm,
            uptakeNorm: sp.uptakeNorm,
            active: true,
            lowConfidence: false,
            baseRadius: isCompactH ? 3.8 : 4.5,
            color: sp.roleCol,
            showArc: true,
            showAura: false,
          });

          const nameFs = colStep < 68 ? 7.8 : isCompactH ? 8.5 : 9.1;
          const nameChars = Math.max(5, Math.floor((colStep - 6) / (nameFs * 0.58)));
          Svg.appendChild(
            wrap,
            ctx.text(U.trunc(sp.shortName, nameChars), {
              x: U.r2(cx),
              y: U.r2(isCompactH ? 36 : 42),
              "text-anchor": "middle",
              className: "k-sans",
              "font-size": nameFs,
              "font-weight": "700",
              fill: sp.isOrthogonal ? T.aubergine : T.inkStrong,
            })
          );

          const metaText =
            colStep >= 82
              ? "H=" + fmtFixed(sp.sharpness, 2) + " Δ=" + fmtFixed(sp.shiftTv, 2)
              : colStep >= 54
                ? "H" + fmtFixed(sp.sharpness, 2).replace(/^0/, "") + " Δ" + fmtFixed(sp.shiftTv, 2).replace(/^0/, "")
                : "Δ" + fmtFixed(sp.shiftTv, 2).replace(/^0/, "");
          Svg.appendChild(
            wrap,
            ctx.text(metaText, {
              x: U.r2(cx),
              y: U.r2(isCompactH ? 49 : 56),
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": colStep < 68 ? 6.8 : 7.4,
              fill: sp.isOrthogonal ? T.aubergine : T.inkMuted,
            })
          );

          if (sp.isOrthogonal && !isCompactH) {
            Svg.appendChild(
              wrap,
              ctx.text("ORTHOGONAL", {
                x: U.r2(cx),
                y: 68,
                "text-anchor": "middle",
                className: "k-mono",
                "font-size": 6.8,
                "font-weight": "700",
                "letter-spacing": "0.08em",
                fill: T.aubergine,
              })
            );
          }

          for (let r = 0; r < K - 1; r++) {
            const avgShare = (curShares[r] + curShares[r + 1]) * 0.5;
            Svg.appendChild(
              wrap,
              ctx.el("path", {
                d: segmentRibbonPath(cx, ys[r], curHW[r], ys[r + 1], curHW[r + 1]),
                fill: sp.ribbonCol,
                "fill-opacity": U.r2((isPaper ? 0.14 : 0.2) + avgShare * 0.42),
                stroke: "none",
              })
            );
          }

          Svg.appendChild(
            wrap,
            ctx.el("path", {
              d: verticalBezierRibbon(cx, ys, curHW),
              fill: "none",
              stroke: sp.ribbonCol,
              "stroke-opacity": 0.9,
              "stroke-width": sp.isOrthogonal ? 1.85 : 1.45,
            })
          );

          Svg.appendChild(
            wrap,
            ctx.el("path", {
              d: verticalBezierRibbon(cx, ys, initHW),
              fill: "none",
              stroke: T.stone,
              "stroke-opacity": 0.72,
              "stroke-width": 1.0,
              "stroke-dasharray": "3 2.5",
            })
          );

          curShares.forEach((sh, rIdx) => {
            const cy = ys[rIdx];
            const hw = curHW[rIdx];
            if (sh < 0.04) {
              Svg.appendChild(
                wrap,
                ctx.el("circle", {
                  cx: U.r2(cx),
                  cy: U.r2(cy),
                  r: 1.8,
                  fill: T.paper,
                  stroke: sp.ribbonCol,
                  "stroke-opacity": 0.45,
                  "stroke-width": 0.85,
                })
              );
              return;
            }
            Svg.appendChild(
              wrap,
              ctx.el("ellipse", {
                cx: U.r2(cx),
                cy: U.r2(cy),
                rx: U.r2(Math.max(4, hw)),
                ry: U.r2(Math.min(bandHalfH * 0.48, Math.max(3.2, hw * 0.36))),
                fill: sp.ribbonCol,
                "fill-opacity": U.r2((isPaper ? 0.24 : 0.3) + sh * 0.46),
                stroke: sp.ribbonCol,
                "stroke-width": 1.0,
              })
            );
            if (sh >= 0.14 && colStep >= 42) {
              const pctTxt = Math.round(sh * 100) + "%";
              const tw = U.approxTextWidth(pctTxt, 7.5, true) + 5;
              Svg.appendChild(
                wrap,
                ctx.el("rect", {
                  x: U.r2(cx - tw / 2),
                  y: U.r2(cy - 5.5),
                  width: U.r2(tw),
                  height: 11,
                  rx: 2,
                  fill: T.paper,
                  "fill-opacity": 0.9,
                })
              );
              Svg.appendChild(
                wrap,
                ctx.text(pctTxt, {
                  x: U.r2(cx),
                  y: U.r2(cy),
                  dy: "0.35em",
                  "text-anchor": "middle",
                  className: "k-mono",
                  "font-size": 7.5,
                  "font-weight": "700",
                  fill: sp.isOrthogonal ? T.aubergine : T.inkStrong,
                })
              );
            }
          });

          Svg.appendChild(g, wrap);
        }
      );
    });

    panel.pruneEntities(activeIds);
  }

  function renderOverlapKStarPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const rc = cfg.rc || buildRibbonsContext(bundle, state);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isPaper = T.name === "paper";
    const Tlen = Math.max(rc.rounds.length, rc.roundOverlap.length, rc.roundKStar.length);

    if (!Tlen) {
      panel.mountFrame("rib-ts-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No round-level overlap / K* telemetry");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const gaugeW = w >= 640 ? (h >= 240 ? 228 : 206) : 0;
    const divX = gaugeW ? w - gaugeW : w;
    const padL = 52;
    const padR = 52;
    const padT = 28;
    const padB = 34;
    const plotX = padL;
    const plotY = padT;
    const plotW = Math.max(140, divX - padL - padR);
    const plotH = Math.max(84, h - padT - padB);

    const kVals = rc.roundKStar.map((v) => U.safeNum(v, 1));
    const kMaxRaw = kVals.length ? Math.max(...kVals) : 3.5;
    const kMin = 0.8;
    const kMax = Math.max(3.2, Math.ceil(kMaxRaw * 1.18 * 2) / 2);

    const mapX = (i) =>
      Tlen <= 1 ? plotX + plotW * 0.5 : plotX + (i / (Tlen - 1)) * plotW;
    const mapOv = (v) => plotY + plotH - U.clamp(U.safeNum(v, 0), 0, 1) * plotH;
    const mapK = (v) =>
      plotY + plotH - ((U.clamp(U.safeNum(v, kMin), kMin, kMax) - kMin) / Math.max(1e-6, kMax - kMin)) * plotH;

    const ovTicks = [0, 0.25, 0.5, 0.75, 1.0];
    const kTicks = U.niceTicks(kMin, kMax, 4).filter((v) => v >= kMin && v <= kMax + 1e-6);

    panel.mountFrame(
      "rib-ts-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name + ":" + rc.nowIdx,
      (frame) => {
        const legY = 14;
        Svg.appendChild(
          frame,
          ctx.el("g", {}, [
            ctx.el("line", {
              x1: U.r2(plotX),
              y1: U.r2(legY),
              x2: U.r2(plotX + 18),
              y2: U.r2(legY),
              stroke: T.viridian,
              "stroke-width": 2.3,
            }),
            ctx.el("circle", {
              cx: U.r2(plotX + 9),
              cy: U.r2(legY),
              r: 3.1,
              fill: T.viridian,
              stroke: T.paper,
              "stroke-width": 0.9,
            }),
            ctx.text("Mean Overlap Ō(t) [left]", {
              x: U.r2(plotX + 24),
              y: U.r2(legY),
              dy: "0.35em",
              className: "k-mono",
              "font-size": 8.0,
              "font-weight": "700",
              fill: T.viridian,
            }),
            ctx.el("line", {
              x1: U.r2(plotX + 174),
              y1: U.r2(legY),
              x2: U.r2(plotX + 192),
              y2: U.r2(legY),
              stroke: T.indigo,
              "stroke-width": 2.2,
            }),
            ctx.el("rect", {
              x: U.r2(plotX + 180),
              y: U.r2(legY - 3),
              width: 6,
              height: 6,
              fill: T.indigo,
              stroke: T.paper,
              "stroke-width": 0.9,
            }),
            ctx.text("Effective Channels K*(t) [right]", {
              x: U.r2(plotX + 198),
              y: U.r2(legY),
              dy: "0.35em",
              className: "k-mono",
              "font-size": 8.0,
              "font-weight": "700",
              fill: T.indigo,
            }),
          ])
        );

        Svg.appendChild(
          frame,
          ctx.el("rect", {
            x: U.r2(plotX),
            y: U.r2(plotY),
            width: U.r2(plotW),
            height: U.r2(plotH),
            fill: T.paper,
            stroke: T.rule,
            "stroke-width": 0.75,
          })
        );

        ovTicks.forEach((tv) => {
          const py = mapOv(tv);
          Svg.appendChild(
            frame,
            ctx.el("line", {
              x1: U.r2(plotX),
              y1: U.r2(py),
              x2: U.r2(plotX + plotW),
              y2: U.r2(py),
              stroke: T.ruleSoft,
              "stroke-width": 0.65,
            })
          );
          Svg.appendChild(
            frame,
            ctx.text(U.fmt(tv, 2), {
              x: U.r2(plotX - 7),
              y: U.r2(py),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 7.9,
              fill: T.viridian,
            })
          );
        });

        kTicks.forEach((tv) => {
          const py = mapK(tv);
          Svg.appendChild(
            frame,
            ctx.text(U.fmt(tv, 1), {
              x: U.r2(plotX + plotW + 7),
              y: U.r2(py),
              dy: "0.35em",
              "text-anchor": "start",
              className: "k-mono",
              "font-size": 7.9,
              fill: T.indigo,
            })
          );
        });

        const maxXTicks = Math.min(Tlen, 14);
        const tickIndices = U.sampleIndices(Tlen, maxXTicks, [0, rc.nowIdx, Tlen - 1]);
        tickIndices.forEach((i) => {
          const px = mapX(i);
          const lbl = rc.rounds[i] != null ? "R" + rc.rounds[i] : "R" + (i + 1);
          const isNow = i === rc.nowIdx;
          Svg.appendChild(
            frame,
            ctx.el("line", {
              x1: U.r2(px),
              y1: U.r2(plotY),
              x2: U.r2(px),
              y2: U.r2(plotY + plotH),
              stroke: isNow ? T.indigo : T.ruleSoft,
              "stroke-opacity": isNow ? 0.55 : 0.75,
              "stroke-width": isNow ? 1.25 : 0.6,
              "stroke-dasharray": isNow ? "3 2" : null,
            })
          );
          Svg.appendChild(
            frame,
            ctx.text(lbl, {
              x: U.r2(px),
              y: U.r2(plotY + plotH + 14),
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 8.0,
              "font-weight": isNow ? "700" : "500",
              fill: isNow ? T.inkStrong : T.inkMuted,
            })
          );
        });

        Svg.appendChild(
          frame,
          ctx.text("OVERLAP Ō(t)", {
            x: 13,
            y: U.r2(plotY + plotH / 2),
            "text-anchor": "middle",
            transform: "rotate(-90 13 " + U.r2(plotY + plotH / 2) + ")",
            className: "k-mono",
            "font-size": 8.0,
            "font-weight": "700",
            fill: T.viridian,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text("CHANNELS K*(t)", {
            x: U.r2(divX - 13),
            y: U.r2(plotY + plotH / 2),
            "text-anchor": "middle",
            transform: "rotate(90 " + U.r2(divX - 13) + " " + U.r2(plotY + plotH / 2) + ")",
            className: "k-mono",
            "font-size": 8.0,
            "font-weight": "700",
            fill: T.indigo,
          })
        );

        if (gaugeW > 0) {
          Svg.appendChild(
            frame,
            ctx.el("line", {
              x1: U.r2(divX),
              y1: 10,
              x2: U.r2(divX),
              y2: U.r2(h - 10),
              stroke: T.rule,
              "stroke-width": 0.75,
            })
          );

          const gx = divX + 16;
          const gw = gaugeW - 30;
          const isTight = h < 210;
          const utilPct = Math.round(rc.utilRatio * 100);
          const utilCol =
            rc.utilRatio >= 0.72
              ? T.ochre
              : rc.utilRatio <= 0.35
                ? T.terracotta
                : T.viridian;
          const utilState =
            rc.utilRatio >= 0.72
              ? "High Channel Plurality"
              : rc.utilRatio <= 0.35
                ? "Channel Contraction"
                : "Balanced Channel Split";

          Svg.appendChild(
            frame,
            ctx.text("CHANNEL UTILIZATION", {
              x: U.r2(gx),
              y: isTight ? 20 : 26,
              className: "k-mono",
              "font-size": 8.0,
              "font-weight": "700",
              "letter-spacing": "0.09em",
              fill: T.inkMuted,
            })
          );

          Svg.appendChild(
            frame,
            ctx.text(utilPct + "%", {
              x: U.r2(gx),
              y: isTight ? 46 : 56,
              className: "k-mono",
              "font-size": isTight ? 20 : 24,
              "font-weight": "700",
              fill: utilCol,
            })
          );
          Svg.appendChild(
            frame,
            ctx.text("K* / N_active", {
              x: U.r2(gx + gw),
              y: isTight ? 42 : 48,
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 7.8,
              fill: T.inkMuted,
            })
          );
          Svg.appendChild(
            frame,
            ctx.text(U.fmt(rc.curKStar, 2) + " / " + rc.nActive, {
              x: U.r2(gx + gw),
              y: isTight ? 54 : 62,
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 9.2,
              "font-weight": "700",
              fill: T.inkStrong,
            })
          );

          const barY = isTight ? 64 : 78;
          const barH = 10;
          Svg.appendChild(
            frame,
            ctx.el("rect", {
              x: U.r2(gx),
              y: U.r2(barY),
              width: U.r2(gw),
              height: barH,
              fill: T.strataWarm,
              stroke: T.rule,
              "stroke-width": 0.7,
            })
          );
          Svg.appendChild(
            frame,
            ctx.el("rect", {
              x: U.r2(gx),
              y: U.r2(barY),
              width: U.r2(gw * rc.utilRatio),
              height: barH,
              fill: utilCol,
              "fill-opacity": 0.85,
            })
          );
          [0.35, 0.72].forEach((mark) => {
            const mx = gx + gw * mark;
            Svg.appendChild(
              frame,
              ctx.el("line", {
                x1: U.r2(mx),
                y1: U.r2(barY - 2),
                x2: U.r2(mx),
                y2: U.r2(barY + barH + 2),
                stroke: T.ruleHeavy,
                "stroke-opacity": 0.55,
                "stroke-width": 0.9,
              })
            );
          });

          Svg.appendChild(
            frame,
            ctx.text(utilState, {
              x: U.r2(gx),
              y: U.r2(barY + 25),
              className: "k-serif",
              "font-style": "italic",
              "font-size": 9.4,
              "font-weight": "700",
              fill: utilCol,
            })
          );

          const metaTop = isTight ? barY + 38 : barY + 46;
          Svg.appendChild(
            frame,
            ctx.el("line", {
              x1: U.r2(gx),
              y1: U.r2(metaTop),
              x2: U.r2(gx + gw),
              y2: U.r2(metaTop),
              stroke: T.ruleSoft,
              "stroke-width": 0.75,
            })
          );

          Svg.appendChild(
            frame,
            ctx.text("BACKBONE", {
              x: U.r2(gx),
              y: U.r2(metaTop + 15),
              className: "k-mono",
              "font-size": 7.5,
              "font-weight": "700",
              fill: T.inkMuted,
            })
          );
          Svg.appendChild(
            frame,
            ctx.text(U.trunc(rc.backboneLabel, 17), {
              x: U.r2(gx + gw),
              y: U.r2(metaTop + 15),
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 8.0,
              "font-weight": "700",
              fill: T.inkStrong,
            })
          );

          if (!isTight) {
            Svg.appendChild(
              frame,
              ctx.text("ROUND", {
                x: U.r2(gx),
                y: U.r2(metaTop + 31),
                className: "k-mono",
                "font-size": 7.5,
                "font-weight": "700",
                fill: T.inkMuted,
              })
            );
            Svg.appendChild(
              frame,
              ctx.text(rc.roundTag + " · Ō=" + U.fmt(rc.curOverlap, 2), {
                x: U.r2(gx + gw),
                y: U.r2(metaTop + 31),
                "text-anchor": "end",
                className: "k-mono",
                "font-size": 8.0,
                "font-weight": "700",
                fill: T.viridian,
              })
            );
          }

          Svg.appendChild(
            frame,
            ctx.text("Yang et al. (2602.03794) spectral guard", {
              x: U.r2(gx),
              y: U.r2(h - 14),
              className: "k-serif",
              "font-style": "italic",
              "font-size": 8.0,
              fill: T.inkMuted,
            })
          );
        }
      }
    );

    panel.clearInk();
    panel.appendInk("series", (ink) => {
      const ovPts = [];
      const kPts = [];
      for (let i = 0; i < Tlen; i++) {
        const px = mapX(i);
        if (i < rc.roundOverlap.length && Number.isFinite(Number(rc.roundOverlap[i]))) {
          ovPts.push({ i, x: px, y: mapOv(rc.roundOverlap[i]), v: Number(rc.roundOverlap[i]) });
        }
        if (i < rc.roundKStar.length && Number.isFinite(Number(rc.roundKStar[i]))) {
          kPts.push({ i, x: px, y: mapK(rc.roundKStar[i]), v: Number(rc.roundKStar[i]) });
        }
      }

      if (ovPts.length >= 2) {
        const areaD =
          U.polylinePath(ovPts.map((p) => [p.x, p.y])) +
          " L " +
          U.r2(ovPts[ovPts.length - 1].x) +
          " " +
          U.r2(plotY + plotH) +
          " L " +
          U.r2(ovPts[0].x) +
          " " +
          U.r2(plotY + plotH) +
          " Z";
        Svg.appendChild(
          ink,
          ctx.el("path", {
            d: areaD,
            fill: T.viridian,
            "fill-opacity": isPaper ? 0.08 : 0.12,
          })
        );
        Svg.appendChild(
          ink,
          ctx.el("path", {
            d: U.polylinePath(ovPts.map((p) => [p.x, p.y])),
            fill: "none",
            stroke: T.viridian,
            "stroke-width": 2.3,
            "stroke-linejoin": "round",
            "stroke-linecap": "round",
          })
        );
      }

      if (kPts.length >= 2) {
        Svg.appendChild(
          ink,
          ctx.el("path", {
            d: U.polylinePath(kPts.map((p) => [p.x, p.y])),
            fill: "none",
            stroke: T.indigo,
            "stroke-width": 2.2,
            "stroke-linejoin": "round",
            "stroke-linecap": "round",
          })
        );
      }

      const placedBoxes = [];
      function tryPlaceCallout(px, py, txt, col, preferUp) {
        const lw = Math.ceil(U.approxTextWidth(txt, 7.8, true) + 7);
        const lh = 12;
        const cands = preferUp ? [py - 14, py + 15, py - 24, py + 24] : [py + 15, py - 14, py + 24, py - 24];
        for (let ci = 0; ci < cands.length; ci++) {
          const cy = U.clamp(cands[ci], plotY + 9, plotY + plotH - 9);
          const lx = U.clamp(px - lw / 2, plotX + 8, plotX + plotW - lw - 8);
          const box = { x: lx, y: cy - lh / 2, w: lw, h: lh };
          const hit = placedBoxes.some(
            (pb) =>
              !(
                box.x + box.w + 3 <= pb.x ||
                pb.x + pb.w + 3 <= box.x ||
                box.y + box.h + 2 <= pb.y ||
                pb.y + pb.h + 2 <= box.y
              )
          );
          if (!hit) {
            placedBoxes.push(box);
            Svg.appendChild(
              ink,
              ctx.el("rect", {
                x: U.r2(box.x),
                y: U.r2(box.y),
                width: U.r2(box.w),
                height: U.r2(box.h),
                rx: 2,
                fill: T.paper,
                "fill-opacity": 0.92,
              })
            );
            Svg.appendChild(
              ink,
              ctx.text(txt, {
                x: U.r2(lx + lw / 2),
                y: U.r2(cy),
                dy: "0.35em",
                "text-anchor": "middle",
                className: "k-mono",
                "font-size": 7.8,
                "font-weight": "700",
                fill: col,
              })
            );
            return;
          }
        }
      }

      ovPts.forEach((p, idx) => {
        const isNow = p.i === rc.nowIdx;
        const clickAttrs = rc.onSeekRound
          ? { className: "k-hit", onClick: () => rc.onSeekRound(p.i) }
          : {};
        if (isNow) {
          Svg.appendChild(
            ink,
            ctx.el("circle", {
              cx: U.r2(p.x),
              cy: U.r2(p.y),
              r: 8.2,
              fill: T.viridian,
              "fill-opacity": 0.16,
            })
          );
        }
        Svg.appendChild(
          ink,
          ctx.el(
            "circle",
            Object.assign(
              {
                cx: U.r2(p.x),
                cy: U.r2(p.y),
                r: isNow ? 4.6 : 3.6,
                fill: T.viridian,
                stroke: T.paper,
                "stroke-width": 1.3,
              },
              clickAttrs
            )
          )
        );
        if (idx === 0 || idx === ovPts.length - 1 || isNow) {
          tryPlaceCallout(p.x, p.y, "Ō=" + U.fmt(p.v, 2), T.viridian, p.y > plotY + plotH * 0.45);
        }
      });

      kPts.forEach((p, idx) => {
        const isNow = p.i === rc.nowIdx;
        const clickAttrs = rc.onSeekRound
          ? { className: "k-hit", onClick: () => rc.onSeekRound(p.i) }
          : {};
        if (isNow) {
          Svg.appendChild(
            ink,
            ctx.el("circle", {
              cx: U.r2(p.x),
              cy: U.r2(p.y),
              r: 8.2,
              fill: T.indigo,
              "fill-opacity": 0.16,
            })
          );
        }
        const sz = isNow ? 7.6 : 6.4;
        Svg.appendChild(
          ink,
          ctx.el(
            "rect",
            Object.assign(
              {
                x: U.r2(p.x - sz / 2),
                y: U.r2(p.y - sz / 2),
                width: sz,
                height: sz,
                fill: T.indigo,
                stroke: T.paper,
                "stroke-width": 1.2,
              },
              clickAttrs
            )
          )
        );
        if (idx === 0 || idx === kPts.length - 1 || isNow) {
          tryPlaceCallout(p.x, p.y, "K*=" + U.fmt(p.v, 2), T.indigo, p.y > plotY + plotH * 0.55);
        }
      });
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
    const width = U.safeNum(cfg.width, 1200);
    const isDossierOpt = String(cfg.density || "").toLowerCase() === "dossier";
    const height = U.safeNum(cfg.height, isDossierOpt ? 1040 : 760);
    const isDossier = isDossierOpt || height >= 920;

    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "ribbons" });
    const rc = buildRibbonsContext(bundle, state);

    const kpis = [
      {
        label: "STRATA (PC3)",
        value: String(rc.K),
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "OVERLAP Ō",
        value: U.fmt(rc.curOverlap, 2),
        accent: T.viridian,
        valueColor: T.inkStrong,
      },
      {
        label: "CHANNELS K*",
        value: U.fmt(rc.curKStar, 2),
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "UTILIZATION",
        value: Math.round(rc.utilRatio * 100) + "%",
        accent: rc.utilRatio >= 0.72 ? T.ochre : rc.utilRatio <= 0.35 ? T.terracotta : T.viridian,
        valueColor: T.inkStrong,
      },
      {
        label: "VOICES",
        value:
          rc.overflowCount > 0
            ? rc.shownProfiles.length + "/" + rc.allOrdered.length
            : String(rc.allOrdered.length),
        accent: T.aubergine,
        valueColor: T.inkStrong,
      },
    ];

    const dispute = String((rc.meta && rc.meta.center_of_disagreement) || "").trim();
    const subtitle = dispute
      ? "Dispute Axis: " + dispute
      : (rc.meta.title ? rc.meta.title + " · " : "") +
        "Vertical commitment spines across PC3-ordered concept strata & spectral channel utilization";
    const domainTag = String((rc.meta && rc.meta.domain) || "DELIBERATION").toUpperCase();

    const mastBot =
      Glyphs && typeof Glyphs.drawMasthead === "function"
        ? Glyphs.drawMasthead(svg, width, {
            margin: 40,
            plateId: "PLATE XVI",
            domainTag,
            title: "Stacked-Strata Positional Ribbons",
            subtitle,
            metaRight: rc.roundTag + " · " + rc.backboneLabel + " · N=" + rc.allOrdered.length,
            kpis,
            kpiCellWidth: 96,
          })
        : 106;

    const margin = 40;
    const totalW = width - margin * 2;
    const topY = mastBot + 10;
    const botY = height - 42;
    const bodyH = Math.max(240, botY - topY);
    const gapY = isDossier ? 14 : 12;
    const panelAH = Math.round((bodyH - gapY) * (isDossier ? 0.64 : 0.63));
    const panelBH = bodyH - gapY - panelAH;
    const panelBTop = topY + panelAH + gapY;

    const aNote =
      rc.overflowCount > 0
        ? "Showing " + rc.shownProfiles.length + "/" + rc.allOrdered.length + " voices · +PC3 top → −PC3 bottom"
        : rc.shownProfiles.length + " voices ordered by overlap · +PC3 top → −PC3 bottom";

    const pA = mountBroadsheetZone(
      svg,
      ctx,
      "ribbons-spines",
      margin,
      topY,
      totalW,
      panelAH,
      "A",
      "Stacked-Strata Positional Commitment Spines",
      aNote
    );
    renderSpinesPanel(pA, bundle, state, { ctx, rc });

    const pB = mountBroadsheetZone(
      svg,
      ctx,
      "ribbons-overlap-kstar",
      margin,
      panelBTop,
      totalW,
      panelBH,
      "B",
      "Positional Overlap Ō(t) vs. Effective Reasoning Channels K*(t)",
      "Yang et al. (2602.03794) · K* / N_active = " + Math.round(rc.utilRatio * 100) + "% · " + rc.backboneLabel
    );
    renderOverlapKStarPanel(pB, bundle, state, { ctx, rc });

    if (Glyphs && typeof Glyphs.drawColophon === "function") {
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "Bremer Bezier Positional Spines · Lupi 4-Channel Voice Glyphs · Yang et al. (2602.03794) K* / N_active Guard",
        "PLATE XVI · POSITIONAL RIBBONS"
      );
    }

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("ribbons", "spines", renderSpinesPanel, {
      letter: "A",
      title: "Stacked-Strata Positional Commitment Spines",
      rightNote: "BREMER BEZIER SPINES · +PC3 → −PC3",
      width: 1120,
      height: 540,
    });
    Panels.register("ribbons", "overlap_kstar", renderOverlapKStarPanel, {
      letter: "B",
      title: "Positional Overlap Ō(t) vs. Effective Reasoning Channels K*(t)",
      rightNote: "YANG ET AL. · 2602.03794",
      width: 1120,
      height: 300,
    });
  }

  return {
    render,
    panels: {
      spines: renderSpinesPanel,
      overlap_kstar: renderOverlapKStarPanel,
    },
  };
});
