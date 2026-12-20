(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.envelopes = mod;
  root.KLensLensEnvelopes = mod;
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

  function relativeLuminance(hex) {
    const rgb = U.hexToRgb(hex);
    const lin = rgb.map((c) => {
      const s = c / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
  }

  function contrastInk(bgHex) {
    const lum = relativeLuminance(bgHex);
    if (T.name === "paper") return lum < 0.36 ? T.onAccent : T.inkStrong;
    return lum > 0.38 ? T.onAccent : T.inkStrong;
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

  function overlapRamp(val) {
    const u = U.clamp(U.safeNum(val, 0), 0, 1);
    const base = T.name === "paper" ? T.heatMid : T.strataWarm;
    if (u <= 0.52) return U.blendHex(base, T.viridian, Math.pow(u / 0.52, 0.92) * 0.74);
    const mid = U.blendHex(base, T.viridian, 0.74);
    return U.blendHex(mid, T.indigo, Math.pow((u - 0.52) / 0.48, 0.95) * 0.9);
  }

  function coalitionPalette(groupId, idx) {
    const id = String(groupId || "").toLowerCase();
    if (id === "primary") return { accent: T.indigo, soft: T.indigoSoft };
    if (id === "opposing" || id === "counter") return { accent: T.viridian, soft: T.viridianSoft };
    if (id === "orthogonal") return { accent: T.aubergine, soft: T.aubergineSoft };
    const col = mineralColor(idx);
    return { accent: col, soft: U.blendHex(T.strata, col, 0.14) };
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
    return U.trunc(raw, maxChars || 16);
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
        ctx.text(U.trunc(message || "Insufficient positional envelope telemetry", 76), {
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

  function computeOverlap(a, b) {
    const k = Math.min(a.length, b.length);
    let sumA = 0;
    let sumB = 0;
    let ov = 0;
    for (let i = 0; i < k; i++) {
      const va = Math.max(0, U.safeNum(a[i], 0));
      const vb = Math.max(0, U.safeNum(b[i], 0));
      sumA += va;
      sumB += vb;
      ov += Math.min(va, vb);
    }
    if (sumA <= 1e-9 || sumB <= 1e-9) return 0;
    return U.clamp(ov, 0, 1);
  }

  function computeSharpness(p) {
    let sum = 0;
    let sq = 0;
    for (let i = 0; i < p.length; i++) {
      const v = Math.max(0, U.safeNum(p[i], 0));
      sum += v;
      sq += v * v;
    }
    return sum > 1e-9 ? U.clamp(sq, 0, 1) : 0;
  }

  function computeShiftTV(cur, init) {
    const k = Math.min(cur.length, init.length);
    let sumC = 0;
    let sumI = 0;
    let d = 0;
    for (let i = 0; i < k; i++) {
      const vc = Math.max(0, U.safeNum(cur[i], 0));
      const vi = Math.max(0, U.safeNum(init[i], 0));
      sumC += vc;
      sumI += vi;
      d += Math.abs(vc - vi);
    }
    if (sumC <= 1e-9 || sumI <= 1e-9) return 0;
    return U.clamp(d * 0.5, 0, 1);
  }

  function buildEnvelopesContext(bundle, state) {
    const st = state || {};
    const meta = (bundle && bundle.meta) || {};
    const env = (bundle && bundle.lenses && bundle.lenses.envelopes) || {};
    const rawFields = Array.isArray(env.fields) ? env.fields : [];
    const K = rawFields.length;
    const rawStrataOrder = Array.isArray(env.strata_order) ? env.strata_order : [];
    const strataOrder =
      rawStrataOrder.length === K
        ? rawStrataOrder.map((n) => Number(n)).filter((n) => n >= 0 && n < K)
        : rawFields
            .map((f, idx) => ({ idx, z: Array.isArray(f.center) ? U.safeNum(f.center[2], 0) : 0 }))
            .sort((a, b) => b.z - a.z)
            .map((x) => x.idx);

    const rounds = Array.isArray(env.rounds) ? env.rounds : [];
    const time = U.resolveTime(bundle, st);
    const nRounds = rounds.length || time.nRounds || 1;
    const nowIdx = U.clamp(time.nowIdx, 0, Math.max(0, nRounds - 1));
    const isFinalRound = nowIdx >= nRounds - 1;
    const roundTag = rounds[nowIdx] != null ? "R" + rounds[nowIdx] : "R" + (nowIdx + 1);

    const focusSet = U.normalizeFocus(st.focus != null ? st.focus : st.focusSpeakerIds);
    const basinFocus = st.basinFocus != null ? Number(st.basinFocus) : null;

    const profileMap =
      Glyphs && typeof Glyphs.buildSpeakerProfileMap === "function"
        ? Glyphs.buildSpeakerProfileMap(bundle)
        : new Map();
    const speakerByName = new Map();
    (Array.isArray(bundle && bundle.speakers) ? bundle.speakers : []).forEach((s, i) => {
      if (s && s.name) speakerByName.set(String(s.name).trim(), s.id != null ? Number(s.id) : i);
    });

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
        shortLabel: shortFieldLabel(f, 16),
        cz: U.safeNum(center[2], 0),
        eta,
        inPlane: eta >= 0.65,
        color: col,
        textCol: isPaper ? U.blendHex(col, T.inkStrong, 0.18) : col,
        focused: basinFocus != null && (basinFocus === idx || basinFocus === fid),
      };
    });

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
      const sharpness = isFinalRound
        ? U.safeNum(sp.sharpness, computeSharpness(curProfile))
        : computeSharpness(curProfile);
      const shiftTv = isFinalRound
        ? U.safeNum(sp.shift_tv, computeShiftTV(curProfile, initProfile))
        : computeShiftTV(curProfile, initProfile);
      const isOrtho = Boolean(sp.is_orthogonal || prof.isOrthogonal);
      const isProc = Boolean(prof.isProcedural);
      const role = isProc ? "Procedural" : isOrtho ? "Orthogonal" : prof.role || "Consensus";
      const roleCol =
        Glyphs && typeof Glyphs.roleColor === "function"
          ? Glyphs.roleColor(role, isProc)
          : mineralColor(idx);

      return {
        idx,
        sid,
        name: String(sp.speaker || "Speaker " + idx),
        shortName: String(sp.short_speaker || prof.shortName || U.trunc(sp.speaker, 12)),
        isOrthogonal: isOrtho,
        isProcedural: isProc,
        role,
        color: roleCol,
        anchoringNorm: prof.anchoringNorm != null ? prof.anchoringNorm : 0.45,
        uptakeNorm: prof.uptakeNorm != null ? prof.uptakeNorm : 0.35,
        lowConfidence: Boolean(prof.lowConfidence),
        curProfile,
        initProfile,
        sharpness,
        shiftTv,
        spanLayers: U.safeNum(sp.span_layers, 0),
        focused: focusSet.has(sid),
      };
    });

    const rawOrder = Array.isArray(env.speaker_order) ? env.speaker_order : [];
    const speakerOrder =
      rawOrder.length === speakerProfiles.length
        ? rawOrder.map((i) => Number(i)).filter((i) => i >= 0 && i < speakerProfiles.length)
        : speakerProfiles.map((_, i) => i);

    const orderedProfiles = speakerOrder.map((i) => speakerProfiles[i]).filter(Boolean);

    let orderedOverlap;
    if (
      isFinalRound &&
      Array.isArray(env.ordered_overlap_matrix) &&
      env.ordered_overlap_matrix.length === orderedProfiles.length
    ) {
      orderedOverlap = env.ordered_overlap_matrix;
    } else {
      orderedOverlap = orderedProfiles.map((a, ai) =>
        orderedProfiles.map((b, bi) =>
          ai === bi ? 1 : computeOverlap(a.curProfile, b.curProfile)
        )
      );
    }

    const rawGroups = Array.isArray(env.focal_groups) ? env.focal_groups : [];
    const focalGroups = rawGroups.map((g, gi) => {
      const pal = coalitionPalette(g.group_id, gi);
      const rProfs = Array.isArray(g.round_profiles) ? g.round_profiles : [];
      const curProfile =
        !isFinalRound && rProfs[nowIdx]
          ? rProfs[nowIdx]
          : Array.isArray(g.final_profile)
            ? g.final_profile
            : rProfs[rProfs.length - 1] || [];
      const members = Array.isArray(g.members) ? g.members : [];
      const memberIds = members
        .map((m) => speakerByName.get(String(m).trim()))
        .filter((id) => id != null);
      const hasFocus = memberIds.some((id) => focusSet.has(id));
      return {
        idx: gi,
        groupId: String(g.group_id || "group-" + gi),
        name: String(g.name || "Group " + (gi + 1)),
        shortTag:
          g.group_id === "primary"
            ? "Primary"
            : g.group_id === "opposing"
              ? "Counter"
              : g.group_id === "orthogonal"
                ? "Orthogonal"
                : U.trunc(g.name, 11),
        shortMembers: String(g.short_members || members.slice(0, 3).join(", ")),
        members,
        memberIds,
        accent: pal.accent,
        soft: pal.soft,
        textCol: isPaper ? U.blendHex(pal.accent, T.inkStrong, 0.16) : pal.accent,
        profile: curProfile,
        hasFocus,
      };
    });

    const roundOv = Array.isArray(env.round_mean_overlap) ? env.round_mean_overlap : [];
    const curMeanOverlap = roundOv.length
      ? U.safeNum(roundOv[Math.min(nowIdx, roundOv.length - 1)], 0)
      : 0;

    let sumH = 0;
    let maxShift = 0;
    speakerProfiles.forEach((sp) => {
      sumH += sp.sharpness;
      if (sp.shiftTv > maxShift) maxShift = sp.shiftTv;
    });
    const meanSharpness = speakerProfiles.length ? sumH / speakerProfiles.length : 0;

    return {
      meta,
      st,
      env,
      fields,
      K,
      strataOrder,
      speakerProfiles,
      orderedProfiles,
      orderedOverlap,
      focalGroups,
      curMeanOverlap,
      meanSharpness,
      maxShift,
      nowIdx,
      roundTag,
      focusSet,
      basinFocus,
      backboneLabel: resolveBackboneLabel(meta),
      onFocusSpeaker: typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null,
      onFocusBasin: typeof st.onFocusBasin === "function" ? st.onFocusBasin : null,
      onSeekRound: typeof st.onSeekRound === "function" ? st.onSeekRound : null,
    };
  }

  function closedVerticalMembranePath(cx, ys, halfWidths) {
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

  function renderMembranesPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const ec = cfg.ec || buildEnvelopesContext(bundle, state);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isPaper = T.name === "paper";
    const K = ec.strataOrder.length;
    const G = ec.focalGroups.length;

    if (!K || !G) {
      panel.mountFrame("env-mem-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "Insufficient coalition membrane data");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const isCompactH = h < 360;
    const legendH = isCompactH ? 52 : 68;
    const topHdrH = 26;
    const stageTop = topHdrH + 14;
    const stageBot = h - legendH - 12;
    const stageH = Math.max(90, stageBot - stageTop);

    const leftLblW = Math.min(182, Math.max(134, Math.round(w * 0.31)));
    const rightAxisW = 24;
    const planeLeft = leftLblW + 10;
    const planeRight = w - rightAxisW - 10;
    const planeW = Math.max(140, planeRight - planeLeft);
    const planeCx = planeLeft + planeW * 0.5;
    const planeRx = planeW * 0.48;

    const ys = [];
    const stepY = K > 1 ? stageH / (K - 1) : 0;
    const planeRy = U.clamp(K > 1 ? stepY * 0.23 : 18, 9, 19);
    for (let r = 0; r < K; r++) {
      ys.push(K > 1 ? stageTop + planeRy + r * ((stageH - planeRy * 2) / (K - 1)) : stageTop + stageH * 0.5);
    }

    const laneSpan = G > 1 ? (planeRx * 1.24) / (G - 1) : 0;
    const laneXs = ec.focalGroups.map((_, gi) =>
      G === 1 ? planeCx : planeCx - planeRx * 0.62 + gi * laneSpan
    );
    const maxArmHalfW = U.clamp(G > 1 ? laneSpan * 0.42 : planeRx * 0.38, 16, 46);

    panel.mountFrame(
      "env-mem-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name + ":" + String(ec.basinFocus),
      (frame) => {
        const axisX = w - 14;
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(axisX),
            y1: U.r2(ys[0] - 8),
            x2: U.r2(axisX),
            y2: U.r2(ys[ys.length - 1] + 8),
            stroke: T.ruleHeavy,
            "stroke-opacity": 0.38,
            "stroke-width": 0.9,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text("+PC3", {
            x: U.r2(axisX),
            y: U.r2(ys[0] - 13),
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": 7.2,
            "font-weight": "700",
            fill: T.viridian,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text("−PC3", {
            x: U.r2(axisX),
            y: U.r2(ys[ys.length - 1] + 19),
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": 7.2,
            "font-weight": "700",
            fill: T.terracotta,
          })
        );

        ec.strataOrder.forEach((m, rIdx) => {
          const f = ec.fields[m];
          if (!f) return;
          const cy = ys[rIdx];
          const dimmed = ec.basinFocus != null && !f.focused;
          const clickAttrs = ec.onFocusBasin
            ? { className: "k-hit", onClick: () => ec.onFocusBasin(f.idx) }
            : {};
          const sg = ctx.el("g", Object.assign({ opacity: dimmed ? 0.25 : 1 }, clickAttrs));

          Svg.appendChild(
            sg,
            ctx.el("ellipse", {
              cx: U.r2(planeCx),
              cy: U.r2(cy),
              rx: U.r2(planeRx),
              ry: U.r2(planeRy),
              fill: f.color,
              "fill-opacity": f.focused ? (isPaper ? 0.14 : 0.22) : isPaper ? 0.055 : 0.1,
              stroke: f.color,
              "stroke-opacity": f.focused ? 0.9 : 0.45,
              "stroke-width": f.focused ? 1.45 : 0.9,
              "stroke-dasharray": f.inPlane ? null : "4 3",
            })
          );
          Svg.appendChild(
            sg,
            ctx.el("line", {
              x1: U.r2(planeCx - planeRx * 0.94),
              y1: U.r2(cy),
              x2: U.r2(planeCx + planeRx * 0.94),
              y2: U.r2(cy),
              stroke: f.color,
              "stroke-opacity": 0.2,
              "stroke-width": 0.65,
              "stroke-dasharray": "2 2.5",
            })
          );
          Svg.appendChild(
            sg,
            ctx.el("line", {
              x1: U.r2(leftLblW - 2),
              y1: U.r2(cy),
              x2: U.r2(planeCx - planeRx),
              y2: U.r2(cy),
              stroke: T.rule,
              "stroke-width": 0.65,
            })
          );

          Svg.appendChild(
            sg,
            ctx.el("circle", {
              cx: 13,
              cy: U.r2(cy - 5),
              r: 3.0,
              fill: f.color,
            })
          );
          const lblChars = Math.max(8, Math.floor((leftLblW - 28) / 5.4));
          Svg.appendChild(
            sg,
            ctx.text(f.code + " " + U.trunc(f.shortLabel, lblChars), {
              x: 21,
              y: U.r2(cy - 5),
              dy: "0.35em",
              className: "k-sans",
              "font-size": isCompactH ? 8.1 : 8.8,
              "font-weight": "700",
              fill: f.textCol,
            })
          );
          Svg.appendChild(
            sg,
            ctx.text("z=" + signedFmt(f.cz, 2) + " · η=" + Math.round(f.eta * 100) + "%", {
              x: 21,
              y: U.r2(cy + (isCompactH ? 6.5 : 8)),
              dy: "0.35em",
              className: "k-mono",
              "font-size": isCompactH ? 7.2 : 7.7,
              fill: T.inkMuted,
            })
          );

          Svg.appendChild(frame, sg);
        });

        const legTop = h - legendH;
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: 12,
            y1: U.r2(legTop),
            x2: U.r2(w - 12),
            y2: U.r2(legTop),
            stroke: T.rule,
            "stroke-width": 0.75,
          })
        );

        const colW = (w - 24) / G;
        ec.focalGroups.forEach((grp, gi) => {
          const gx = 12 + gi * colW;
          const dimmed = ec.focusSet.size > 0 && !grp.hasFocus;
          const clickAttrs =
            ec.onFocusSpeaker && grp.memberIds.length
              ? { className: "k-hit", onClick: () => ec.onFocusSpeaker(grp.memberIds[0], false) }
              : {};
          const lg = ctx.el("g", Object.assign({ opacity: dimmed ? 0.3 : 1 }, clickAttrs));

          if (gi > 0) {
            Svg.appendChild(
              lg,
              ctx.el("line", {
                x1: U.r2(gx - 2),
                y1: U.r2(legTop + 8),
                x2: U.r2(gx - 2),
                y2: U.r2(h - 8),
                stroke: T.ruleSoft,
                "stroke-width": 0.7,
              })
            );
          }

          Svg.appendChild(
            lg,
            ctx.el("rect", {
              x: U.r2(gx + 4),
              y: U.r2(legTop + 9),
              width: U.r2(Math.max(18, colW - 14)),
              height: 2.4,
              fill: grp.accent,
            })
          );

          const titleChars = Math.max(10, Math.floor((colW - 14) / 5.4));
          Svg.appendChild(
            lg,
            ctx.text(U.trunc(grp.name, titleChars), {
              x: U.r2(gx + 4),
              y: U.r2(legTop + (isCompactH ? 23 : 25)),
              className: "k-sans",
              "font-size": isCompactH ? 8.3 : 9.0,
              "font-weight": "700",
              fill: grp.textCol,
            })
          );

          const memChars = Math.max(12, Math.floor((colW - 14) / 4.8));
          Svg.appendChild(
            lg,
            ctx.text(U.trunc(grp.shortMembers || "—", memChars), {
              x: U.r2(gx + 4),
              y: U.r2(legTop + (isCompactH ? 37 : 41)),
              className: "k-serif",
              "font-style": "italic",
              "font-size": isCompactH ? 8.0 : 8.6,
              fill: T.ink,
            })
          );

          if (!isCompactH) {
            let bestM = ec.strataOrder[0];
            let bestVal = -1;
            ec.strataOrder.forEach((m) => {
              const v = U.safeNum(grp.profile[m], 0);
              if (v > bestVal) {
                bestVal = v;
                bestM = m;
              }
            });
            const bf = ec.fields[bestM];
            Svg.appendChild(
              lg,
              ctx.text(
                "Peak: " + (bf ? bf.code : "—") + " (" + Math.round(Math.max(0, bestVal) * 100) + "%)",
                {
                  x: U.r2(gx + 4),
                  y: U.r2(legTop + 56),
                  className: "k-mono",
                  "font-size": 7.6,
                  fill: T.inkMuted,
                }
              )
            );
          }

          Svg.appendChild(frame, lg);
        });
      }
    );

    panel.clearInk();
    const activeIds = [];

    ec.focalGroups.forEach((grp, gi) => {
      const cx = laneXs[gi];
      const dimmed = ec.focusSet.size > 0 && !grp.hasFocus;
      const eid = "coalition:" + grp.groupId;
      activeIds.push(eid);

      const shares = ec.strataOrder.map((m) => U.clamp(U.safeNum(grp.profile[m], 0), 0, 1));
      const halfWidths = shares.map((s) => Math.max(2.0, s * maxArmHalfW));

      panel.syncEntity(
        eid,
        {
          x: 0,
          y: 0,
          contentKey: T.name + ":" + ec.roundTag + ":" + (dimmed ? 0 : 1) + ":" + U.r2(w) + "x" + U.r2(h),
        },
        (g) => {
          const clickAttrs =
            ec.onFocusSpeaker && grp.memberIds.length
              ? { className: "k-hit", onClick: () => ec.onFocusSpeaker(grp.memberIds[0], false) }
              : {};
          const wrap = ctx.el("g", Object.assign({ opacity: dimmed ? 0.22 : 1 }, clickAttrs));

          Svg.appendChild(
            wrap,
            ctx.text(grp.shortTag.toUpperCase(), {
              x: U.r2(cx),
              y: 16,
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 8.0,
              "font-weight": "700",
              "letter-spacing": "0.06em",
              fill: grp.textCol,
            })
          );

          Svg.appendChild(
            wrap,
            ctx.el("line", {
              x1: U.r2(cx),
              y1: U.r2(ys[0]),
              x2: U.r2(cx),
              y2: U.r2(ys[ys.length - 1]),
              stroke: grp.accent,
              "stroke-opacity": 0.42,
              "stroke-width": 1.0,
              "stroke-dasharray": "2.5 2.5",
            })
          );

          Svg.appendChild(
            wrap,
            ctx.el("path", {
              d: closedVerticalMembranePath(cx, ys, halfWidths),
              fill: grp.accent,
              "fill-opacity": isPaper ? 0.2 : 0.26,
              stroke: grp.accent,
              "stroke-opacity": 0.88,
              "stroke-width": 1.6,
            })
          );

          shares.forEach((sh, rIdx) => {
            const cy = ys[rIdx];
            if (sh < 0.025) {
              Svg.appendChild(
                wrap,
                ctx.el("circle", {
                  cx: U.r2(cx),
                  cy: U.r2(cy),
                  r: 2.0,
                  fill: T.paper,
                  stroke: grp.accent,
                  "stroke-opacity": 0.45,
                  "stroke-width": 0.9,
                })
              );
              return;
            }
            const hw = halfWidths[rIdx];
            Svg.appendChild(
              wrap,
              ctx.el("ellipse", {
                cx: U.r2(cx),
                cy: U.r2(cy),
                rx: U.r2(Math.max(4.5, hw)),
                ry: U.r2(Math.max(2.6, Math.min(planeRy * 0.62, hw * 0.34))),
                fill: grp.accent,
                "fill-opacity": U.r2(0.24 + 0.42 * sh),
                stroke: grp.accent,
                "stroke-width": 1.15,
              })
            );
            Svg.appendChild(
              wrap,
              ctx.el("circle", {
                cx: U.r2(cx),
                cy: U.r2(cy),
                r: U.r2(2.8 + 2.6 * sh),
                fill: grp.accent,
                stroke: T.paper,
                "stroke-width": 0.9,
              })
            );
            if (sh >= 0.09) {
              const txt = Math.round(sh * 100) + "%";
              const tw = U.approxTextWidth(txt, 7.8, true) + 6;
              Svg.appendChild(
                wrap,
                ctx.el("rect", {
                  x: U.r2(cx - tw / 2),
                  y: U.r2(cy - 6),
                  width: U.r2(tw),
                  height: 12,
                  rx: 2,
                  fill: T.paper,
                  "fill-opacity": 0.9,
                })
              );
              Svg.appendChild(
                wrap,
                ctx.text(txt, {
                  x: U.r2(cx),
                  y: U.r2(cy),
                  dy: "0.35em",
                  "text-anchor": "middle",
                  className: "k-mono",
                  "font-size": 7.8,
                  "font-weight": "700",
                  fill: grp.textCol,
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

  function renderOverlapMatrixPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const ec = cfg.ec || buildEnvelopesContext(bundle, state);
    const w = panel.rect.width;
    const h = panel.rect.height;

    const allOrdered = ec.orderedProfiles;
    if (!allOrdered.length) {
      panel.mountFrame("env-ov-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No pairwise overlap matrix available");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const maxShown = 16;
    const shownIdx = [];
    if (allOrdered.length <= maxShown) {
      for (let i = 0; i < allOrdered.length; i++) shownIdx.push(i);
    } else {
      const keep = new Set();
      allOrdered.forEach((sp, i) => {
        if (sp.focused || sp.isOrthogonal) keep.add(i);
      });
      for (let i = 0; i < allOrdered.length && keep.size < maxShown; i++) keep.add(i);
      Array.from(keep)
        .sort((a, b) => a - b)
        .forEach((i) => shownIdx.push(i));
    }

    const N = shownIdx.length;
    const isTight = h < 340 || N >= 10;
    const leftPad = Math.min(118, Math.max(84, Math.round(w * 0.24)));
    const topPad = isTight ? 54 : 68;
    const botPad = 34;
    const rightPad = 16;

    const availW = Math.max(80, w - leftPad - rightPad);
    const availH = Math.max(80, h - topPad - botPad);
    const cellSize = Math.min(availW / N, availH / N, 48);
    const matW = cellSize * N;
    const matH = cellSize * N;
    const matX = leftPad + (availW - matW) * 0.35;
    const matY = topPad + (availH - matH) * 0.45;
    const showNums = N <= 14 && cellSize >= 17;

    panel.mountFrame(
      "env-ov:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name + ":" + ec.roundTag + ":" + ec.focusSet.size,
      (frame) => {
        for (let ri = 0; ri < N; ri++) {
          const oi = shownIdx[ri];
          const sp = allOrdered[oi];
          const dimmed = ec.focusSet.size > 0 && !sp.focused;
          const clickAttrs = ec.onFocusSpeaker
            ? {
                className: "k-hit",
                onClick: (e) => ec.onFocusSpeaker(sp.sid, !!(e && e.shiftKey)),
              }
            : {};

          const cy = matY + (ri + 0.5) * cellSize;
          const cx = matX + (ri + 0.5) * cellSize;

          const rowG = ctx.el("g", Object.assign({ opacity: dimmed ? 0.28 : 1 }, clickAttrs));
          const glyphCx = matX - 11;
          Glyphs.drawVoiceGlyph(rowG, {
            cx: glyphCx,
            cy,
            role: sp.role,
            isProcedural: sp.isProcedural,
            anchoringNorm: sp.anchoringNorm,
            uptakeNorm: sp.uptakeNorm,
            active: true,
            lowConfidence: false,
            baseRadius: Math.min(3.8, Math.max(2.6, cellSize * 0.14)),
            color: sp.color,
            showArc: false,
            showAura: false,
          });
          const lblChars = Math.max(6, Math.floor((glyphCx - 16) / 5.3));
          Svg.appendChild(
            rowG,
            ctx.text(U.trunc(sp.shortName, lblChars), {
              x: U.r2(glyphCx - 9),
              y: U.r2(cy),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-sans",
              "font-size": N >= 10 ? 7.9 : 8.7,
              "font-weight": sp.isOrthogonal || sp.focused ? "700" : "600",
              fill: sp.isOrthogonal ? T.aubergine : sp.focused ? T.indigo : T.inkStrong,
            })
          );
          Svg.appendChild(frame, rowG);

          const colLabel = U.trunc(sp.shortName, N >= 10 ? 9 : 11);
          Svg.appendChild(
            frame,
            ctx.text(
              colLabel,
              Object.assign(
                {
                  x: U.r2(cx),
                  y: U.r2(matY - 6),
                  "text-anchor": "start",
                  transform: "rotate(-38 " + U.r2(cx) + " " + U.r2(matY - 6) + ")",
                  className: "k-sans",
                  "font-size": N >= 10 ? 7.7 : 8.4,
                  "font-weight": sp.isOrthogonal || sp.focused ? "700" : "600",
                  fill: sp.isOrthogonal ? T.aubergine : T.ink,
                  opacity: dimmed ? 0.28 : 1,
                },
                clickAttrs
              )
            )
          );
        }

        for (let ri = 0; ri < N; ri++) {
          const oi = shownIdx[ri];
          const spR = allOrdered[oi];
          for (let ci = 0; ci < N; ci++) {
            const oj = shownIdx[ci];
            const spC = allOrdered[oj];
            const rawVal =
              Array.isArray(ec.orderedOverlap[oi]) && ec.orderedOverlap[oi][oj] != null
                ? U.safeNum(ec.orderedOverlap[oi][oj], ri === ci ? 1 : 0)
                : ri === ci
                  ? 1
                  : 0;
            const x = matX + ci * cellSize;
            const y = matY + ri * cellSize;
            const fillHex = overlapRamp(rawVal);
            const inkCol = contrastInk(fillHex);
            const dimmed =
              ec.focusSet.size > 0 && !spR.focused && !spC.focused;

            Svg.appendChild(
              frame,
              ctx.el("rect", {
                x: U.r2(x + 0.5),
                y: U.r2(y + 0.5),
                width: U.r2(Math.max(1.5, cellSize - 1)),
                height: U.r2(Math.max(1.5, cellSize - 1)),
                fill: fillHex,
                opacity: dimmed ? 0.24 : 1,
                stroke: ri === ci ? T.paper : T.strata,
                "stroke-opacity": ri === ci ? 0.85 : 0.4,
                "stroke-width": ri === ci ? 1.0 : 0.5,
              })
            );

            if (showNums) {
              const numStr =
                cellSize >= 27
                  ? fmtFixed(rawVal, 2)
                  : rawVal >= 0.995
                    ? "1.0"
                    : fmtFixed(rawVal, 2).replace(/^0/, "");
              Svg.appendChild(
                frame,
                ctx.text(numStr, {
                  x: U.r2(x + cellSize / 2),
                  y: U.r2(y + cellSize / 2),
                  dy: "0.35em",
                  "text-anchor": "middle",
                  className: "k-mono",
                  "font-size": cellSize >= 28 ? 8.0 : 7.0,
                  "font-weight": ri === ci ? "700" : "600",
                  fill: inkCol,
                  opacity: dimmed ? 0.24 : 1,
                })
              );
            }
          }
        }

        const barW = Math.min(180, Math.max(90, matW));
        const barX = matX + (matW - barW) * 0.5;
        const barY = h - 16;
        const steps = 18;
        for (let s = 0; s < steps; s++) {
          const u = s / (steps - 1);
          Svg.appendChild(
            frame,
            ctx.el("rect", {
              x: U.r2(barX + (s / steps) * barW),
              y: U.r2(barY - 4),
              width: U.r2(barW / steps + 0.6),
              height: 6,
              fill: overlapRamp(u),
            })
          );
        }
        Svg.appendChild(
          frame,
          ctx.text("0.00 disjoint", {
            x: U.r2(barX - 5),
            y: U.r2(barY),
            dy: "0.28em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 7.4,
            fill: T.inkMuted,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text("1.00 identical", {
            x: U.r2(barX + barW + 5),
            y: U.r2(barY),
            dy: "0.28em",
            className: "k-mono",
            "font-size": 7.4,
            fill: T.inkMuted,
          })
        );
      }
    );

    panel.clearInk();
    panel.pruneEntities([]);
  }

  function renderSharpnessShiftPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const ec = cfg.ec || buildEnvelopesContext(bundle, state);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const isPaper = T.name === "paper";
    const profiles = ec.speakerProfiles;

    if (!profiles.length || !ec.K) {
      panel.mountFrame("env-scat-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No sharpness / shift profiles available");
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const showGlyphKey = h >= 265;
    const keyH = showGlyphKey ? 68 : 0;
    const padL = 56;
    const padR = 24;
    const padT = 18;
    const padB = showGlyphKey ? 40 + keyH : 38;
    const plotX = padL;
    const plotY = padT;
    const plotW = Math.max(160, w - padL - padR);
    const plotH = Math.max(96, h - padT - padB);

    const invK = 1 / Math.max(1, ec.K);
    const xMin = Math.max(0, Math.min(invK - 0.06, ...profiles.map((p) => p.sharpness - 0.04)));
    const xMax = 1.05;
    const yMax = Math.min(1.08, Math.max(0.64, ec.maxShift * 1.18 + 0.06));
    const yMin = -Math.max(0.08, yMax * 0.14);

    const mapX = (vx) => plotX + ((vx - xMin) / Math.max(1e-6, xMax - xMin)) * plotW;
    const mapY = (vy) => plotY + plotH - ((vy - yMin) / Math.max(1e-6, yMax - yMin)) * plotH;
    const xTicks = U.niceTicks(Math.max(0, xMin), 1.0, 6).filter((v) => v >= xMin && v <= 1.001);
    const yTicks = U.niceTicks(0, Math.min(1.0, yMax), 5).filter((v) => v >= 0 && v <= yMax);
    const invKX = mapX(invK);
    const midShiftY = mapY(Math.min(0.35, yMax * 0.5));

    panel.mountFrame("env-scat-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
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

      xTicks.forEach((tv) => {
        const px = mapX(tv);
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(px),
            y1: U.r2(plotY),
            x2: U.r2(px),
            y2: U.r2(plotY + plotH),
            stroke: T.ruleSoft,
            "stroke-width": 0.65,
          })
        );
        Svg.appendChild(
          frame,
          ctx.text(U.fmt(tv, 2), {
            x: U.r2(px),
            y: U.r2(plotY + plotH + 13),
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": 8.0,
            fill: T.inkMuted,
          })
        );
      });

      yTicks.forEach((tv) => {
        const py = mapY(tv);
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
            "font-size": 8.0,
            fill: T.inkMuted,
          })
        );
      });

      if (invKX >= plotX + 4 && invKX <= plotX + plotW - 4) {
        Svg.appendChild(
          frame,
          ctx.el("line", {
            x1: U.r2(invKX),
            y1: U.r2(plotY),
            x2: U.r2(invKX),
            y2: U.r2(plotY + plotH),
            stroke: T.stone,
            "stroke-width": 1.15,
            "stroke-dasharray": "4 3",
          })
        );
        Svg.appendChild(
          frame,
          ctx.text("Uniform 1/K = " + U.fmt(invK, 2), {
            x: U.r2(invKX + 5),
            y: U.r2(plotY + 12),
            className: "k-mono",
            "font-size": 7.6,
            "font-weight": "700",
            fill: T.stone,
          })
        );
      }

      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: U.r2(plotX),
          y1: U.r2(midShiftY),
          x2: U.r2(plotX + plotW),
          y2: U.r2(midShiftY),
          stroke: T.rule,
          "stroke-width": 0.75,
          "stroke-dasharray": "2.5 3",
        })
      );

      Svg.appendChild(
        frame,
        ctx.text("Pivoting Spear", {
          x: U.r2(plotX + plotW - 8),
          y: U.r2(plotY + 13),
          "text-anchor": "end",
          className: "k-serif",
          "font-style": "italic",
          "font-size": 8.6,
          fill: T.inkMuted,
          opacity: isPaper ? 0.78 : 0.65,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("Anchored Spear", {
          x: U.r2(plotX + plotW - 8),
          y: U.r2(plotY + plotH - 5),
          "text-anchor": "end",
          className: "k-serif",
          "font-style": "italic",
          "font-size": 8.4,
          fill: T.inkMuted,
          opacity: isPaper ? 0.78 : 0.65,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("Anchored Straddler", {
          x: U.r2(Math.max(plotX + 8, invKX + 6)),
          y: U.r2(plotY + plotH - 5),
          className: "k-serif",
          "font-style": "italic",
          "font-size": 8.4,
          fill: T.inkMuted,
          opacity: isPaper ? 0.78 : 0.65,
        })
      );

      Svg.appendChild(
        frame,
        ctx.text("← Straddler", {
          x: U.r2(plotX),
          y: U.r2(plotY + plotH + 28),
          className: "k-serif",
          "font-style": "italic",
          "font-size": 8.4,
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("STANCE SHARPNESS H_conc = Σ â_m²", {
          x: U.r2(plotX + plotW / 2),
          y: U.r2(plotY + plotH + 28),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.4,
          "font-weight": "700",
          fill: T.ink,
        })
      );
      Svg.appendChild(
        frame,
        ctx.text("Spear →", {
          x: U.r2(plotX + plotW),
          y: U.r2(plotY + plotH + 28),
          "text-anchor": "end",
          className: "k-serif",
          "font-style": "italic",
          "font-size": 8.4,
          fill: T.inkMuted,
        })
      );

      Svg.appendChild(
        frame,
        ctx.text("CROSS-ROUND SHIFT Δ_TV", {
          x: 14,
          y: U.r2(plotY + plotH / 2),
          "text-anchor": "middle",
          transform: "rotate(-90 14 " + U.r2(plotY + plotH / 2) + ")",
          className: "k-mono",
          "font-size": 8.3,
          "font-weight": "700",
          fill: T.ink,
        })
      );

      if (showGlyphKey && Glyphs && typeof Glyphs.drawLupiGlyphKey === "function") {
        Glyphs.drawLupiGlyphKey(frame, plotX, plotY + plotH + 38, plotW, {
          arcLabel: "Outer arc = Prior anchoring (closed = holdout)",
          auraLabel: "Halo & radius = Uptake / decoupling",
          stateLabel: "Solid = Active voice · Hollow = Silent carry-forward",
        });
      }
    });

    panel.clearInk();
    const activeIds = [];
    const obstacles = [
      { x: plotX + plotW - 92, y: plotY + 2, w: 90, h: 16 },
      { x: plotX + plotW - 92, y: plotY + plotH - 16, w: 90, h: 16 },
      { x: Math.max(plotX + 4, invKX + 2), y: plotY + plotH - 16, w: 108, h: 16 },
      { x: Math.max(plotX + 4, invKX + 2), y: plotY + 2, w: 108, h: 16 },
    ];
    const labelItems = [];

    profiles.forEach((sp) => {
      const sx = U.clamp(mapX(sp.sharpness), plotX + 9, plotX + plotW - 9);
      const sy = U.clamp(mapY(sp.shiftTv), plotY + 9, plotY + plotH - 9);
      const dimmed = ec.focusSet.size > 0 && !sp.focused;
      const eid = "env-spk:" + sp.sid;
      activeIds.push(eid);
      obstacles.push({ x: sx - 10, y: sy - 10, w: 20, h: 20 });

      panel.syncEntity(
        eid,
        {
          x: sx,
          y: sy,
          contentKey: T.name + ":" + ec.roundTag + ":" + (dimmed ? 0 : 1) + ":" + (sp.focused ? 1 : 0),
        },
        (g) => {
          const wrap = ctx.el("g", { opacity: dimmed ? 0.25 : 1 });
          Glyphs.drawVoiceGlyph(wrap, {
            cx: 0,
            cy: 0,
            role: sp.role,
            isProcedural: sp.isProcedural,
            anchoringNorm: sp.anchoringNorm,
            uptakeNorm: sp.uptakeNorm,
            active: true,
            lowConfidence: false,
            baseRadius: sp.focused ? 6.2 : sp.isOrthogonal ? 5.8 : 5.0,
            color: sp.color,
            showArc: true,
            showAura: true,
            onClick: ec.onFocusSpeaker
              ? (e) => ec.onFocusSpeaker(sp.sid, !!(e && e.shiftKey))
              : null,
          });
          Svg.appendChild(g, wrap);
        }
      );

      const tag =
        showGlyphKey && profiles.length <= 12
          ? U.trunc(sp.shortName, 11) +
            " (H=" +
            fmtFixed(sp.sharpness, 2) +
            ", Δ=" +
            fmtFixed(sp.shiftTv, 2) +
            ")"
          : U.trunc(sp.shortName, 12);
      const lw = Math.ceil(U.approxTextWidth(tag, 8.3, false) * 1.05 + 8);
      labelItems.push({
        ax: sx,
        ay: sy,
        w: lw,
        h: 14,
        text: tag,
        color: sp.isOrthogonal ? T.aubergine : T.inkStrong,
        accent: sp.color,
        dimmed,
        priority: (sp.focused ? 140 : 0) + (sp.isOrthogonal ? 90 : 40) + sp.shiftTv * 20,
      });
    });

    const solved = Glyphs.solveBoxLabels(
      labelItems,
      { x: plotX + 4, y: plotY + 14, w: plotW - 8, h: plotH - 22 },
      obstacles
    );

    const lblId = "env-scat-labels";
    activeIds.push(lblId);
    panel.syncEntity(
      lblId,
      {
        x: 0,
        y: 0,
        contentKey: T.name + ":" + ec.roundTag + ":" + ec.focusSet.size,
      },
      (g) => {
        solved.forEach((it) => {
          const box = it.box;
          const cx = box.x + box.w / 2;
          const cy = box.y + box.h / 2;
          const nearX = U.clamp(it.ax, box.x, box.x + box.w);
          const nearY = U.clamp(it.ay, box.y, box.y + box.h);
          const dist = Math.hypot(cx - it.ax, cy - it.ay);
          const wrap = ctx.el("g", { opacity: it.dimmed ? 0.25 : 1 });

          if (dist > 14) {
            Glyphs.curvedLeader(wrap, it.ax, it.ay, nearX, nearY, it.accent);
          }

          Svg.appendChild(
            wrap,
            ctx.el("rect", {
              x: U.r2(box.x),
              y: U.r2(box.y),
              width: U.r2(box.w),
              height: U.r2(box.h),
              rx: 2,
              fill: T.paper,
              "fill-opacity": 0.9,
            })
          );
          Svg.appendChild(
            wrap,
            ctx.text(it.text, {
              x: U.r2(cx),
              y: U.r2(cy),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-sans",
              "font-size": 8.3,
              "font-weight": "700",
              fill: it.color,
            })
          );
          Svg.appendChild(g, wrap);
        });
      }
    );

    panel.pruneEntities(activeIds);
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
    const height = U.safeNum(cfg.height, isDossierOpt ? 1080 : 760);
    const isDossier = isDossierOpt || height >= 920;

    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "envelopes" });
    const ec = buildEnvelopesContext(bundle, state);

    const kpis = [
      {
        label: "FOCAL GROUPS",
        value: String(ec.focalGroups.length),
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "MEAN OVERLAP",
        value: U.fmt(ec.curMeanOverlap, 2),
        accent: T.viridian,
        valueColor: T.inkStrong,
      },
      {
        label: "STRATA K",
        value: String(ec.K),
        accent: T.ochre,
        valueColor: T.inkStrong,
      },
      {
        label: "SHARPNESS H",
        value: U.fmt(ec.meanSharpness, 2),
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "MAX SHIFT Δ",
        value: U.fmt(ec.maxShift, 2),
        accent: ec.maxShift >= 0.45 ? T.terracotta : T.aubergine,
        valueColor: ec.maxShift >= 0.45 ? T.terracotta : T.inkStrong,
      },
    ];

    const dispute = String((ec.meta && ec.meta.center_of_disagreement) || "").trim();
    const subtitle = dispute
      ? "Dispute Axis: " + dispute
      : (ec.meta.title ? ec.meta.title + " · " : "") +
        "PC3-stratified coalition commitment membranes & pairwise volumetric overlap";
    const domainTag = String((ec.meta && ec.meta.domain) || "DELIBERATION").toUpperCase();

    const mastBot =
      Glyphs && typeof Glyphs.drawMasthead === "function"
        ? Glyphs.drawMasthead(svg, width, {
            margin: 40,
            plateId: "PLATE XV",
            domainTag,
            title: "Positional Envelopes & Coalition Membranes",
            subtitle,
            metaRight: ec.roundTag + " · " + ec.backboneLabel + " · N=" + ec.speakerProfiles.length,
            kpis,
            kpiCellWidth: 96,
          })
        : 106;

    const margin = 40;
    const totalW = width - margin * 2;
    const topY = mastBot + 10;
    const botY = height - 42;
    const bodyH = Math.max(240, botY - topY);
    const colGap = 18;
    const rowGap = isDossier ? 14 : 12;
    const wA = Math.round((totalW - colGap) * 0.53);
    const wB = totalW - colGap - wA;
    const row1H = Math.round((bodyH - rowGap) * (isDossier ? 0.57 : 0.56));
    const row2H = bodyH - rowGap - row1H;
    const row2Y = topY + row1H + rowGap;

    const pA = mountBroadsheetZone(
      svg,
      ctx,
      "envelopes-membranes",
      margin,
      topY,
      wA,
      row1H,
      "A",
      "PC3-Stratified Coalition Membrane Atlas",
      "Primary · Counter · Orthogonal"
    );
    renderMembranesPanel(pA, bundle, state, { ctx, ec });

    const pB = mountBroadsheetZone(
      svg,
      ctx,
      "envelopes-overlap-matrix",
      margin + wA + colGap,
      topY,
      wB,
      row1H,
      "B",
      "Pairwise Volumetric Positional Overlap O_ij",
      "O_ij = Σ min(â_i, â_j) · " + ec.roundTag
    );
    renderOverlapMatrixPanel(pB, bundle, state, { ctx, ec });

    const pC = mountBroadsheetZone(
      svg,
      ctx,
      "envelopes-sharpness-shift",
      margin,
      row2Y,
      totalW,
      row2H,
      "C",
      "Stance Sharpness vs. Cross-Round Positional Shift",
      "H_conc = Σ â² (1/K uniform → 1.0 spear) · Δ_TV = ½‖â_T − â_1‖₁"
    );
    renderSharpnessShiftPanel(pC, bundle, state, { ctx, ec });

    if (Glyphs && typeof Glyphs.drawColophon === "function") {
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "Stratified Coalition Membranes (+PC3 → −PC3) · Volumetric Overlap O_ij · Lupi 4-Channel Voice Glyphs",
        "PLATE XV · POSITIONAL ENVELOPES"
      );
    }

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("envelopes", "membranes", renderMembranesPanel, {
      letter: "A",
      title: "PC3-Stratified Coalition Membrane Atlas",
      rightNote: "COALITION COMMITMENT STRATA",
      width: 600,
      height: 520,
    });
    Panels.register("envelopes", "overlap_matrix", renderOverlapMatrixPanel, {
      letter: "B",
      title: "Pairwise Volumetric Positional Overlap Matrix",
      rightNote: "O_ij = Σ min(â_i, â_j)",
      width: 540,
      height: 520,
    });
    Panels.register("envelopes", "sharpness_shift", renderSharpnessShiftPanel, {
      letter: "C",
      title: "Stance Sharpness vs. Cross-Round Positional Shift",
      rightNote: "H_conc × Δ_TV · LUPI GLYPHS",
      width: 1120,
      height: 380,
    });
  }

  return {
    render,
    panels: {
      membranes: renderMembranesPanel,
      overlap_matrix: renderOverlapMatrixPanel,
      sharpness_shift: renderSharpnessShiftPanel,
    },
  };
});
