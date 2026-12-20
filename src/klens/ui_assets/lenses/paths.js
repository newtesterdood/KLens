(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.paths = mod;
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

  const CIRCLED = ["①", "②", "③", "④", "⑤", "⑥"];

  function badgeMark(idx) {
    return CIRCLED[idx] || "#" + (idx + 1);
  }

  function fmtRound(val, fallbackIdx) {
    if (val == null) return "R" + (fallbackIdx + 1);
    const s = String(val).trim();
    if (!s) return "R" + (fallbackIdx + 1);
    return /^[0-9]+$/.test(s) ? "R" + s : s;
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

  function mineralSpeakerColor(idx, isOrtho, hasOrtho, T) {
    if (isOrtho) return T.terracotta;
    const basePool =
      Array.isArray(T.mineralPalette) && T.mineralPalette.length ? T.mineralPalette : T.palette;
    const terraLow = String(T.terracotta || "").toLowerCase();
    const pool = hasOrtho
      ? basePool.filter((c) => String(c).toLowerCase() !== terraLow)
      : basePool;
    const safePool = pool.length ? pool : basePool;
    return safePool[Math.abs(idx || 0) % safePool.length];
  }

  function spreadVerticalLabels(entries, minY, maxY, minGap) {
    if (!entries.length) return [];
    const sorted = entries
      .slice()
      .sort((a, b) => a.yRaw - b.yRaw)
      .map((e) => Object.assign({}, e, { yPos: U.clamp(e.yRaw, minY, maxY) }));
    const maxPossibleGap =
      sorted.length > 1 ? Math.min(minGap, (maxY - minY) / (sorted.length - 1)) : minGap;
    const gap = Math.max(9.5, maxPossibleGap);
    for (let pass = 0; pass < 6; pass++) {
      for (let i = 1; i < sorted.length; i++) {
        if (sorted[i].yPos - sorted[i - 1].yPos < gap) {
          sorted[i].yPos = sorted[i - 1].yPos + gap;
        }
      }
      if (sorted[sorted.length - 1].yPos > maxY) {
        sorted[sorted.length - 1].yPos = maxY;
      }
      for (let i = sorted.length - 2; i >= 0; i--) {
        if (sorted[i + 1].yPos - sorted[i].yPos < gap) {
          sorted[i].yPos = sorted[i + 1].yPos - gap;
        }
      }
      if (sorted[0].yPos < minY) {
        sorted[0].yPos = minY;
      }
    }
    return sorted;
  }

  function boxesHit(a, b, pad) {
    const p = pad || 2;
    return !(
      a.x + a.w + p <= b.x ||
      b.x + b.w + p <= a.x ||
      a.y + a.h + p <= b.y ||
      b.y + b.h + p <= a.y
    );
  }

  function normalizeClusterEvents(rawClusterInf, rawFallbackInf, rounds) {
    if (Array.isArray(rawClusterInf) && rawClusterInf.length) {
      return rawClusterInf.slice(0, 5).map((ev, idx) => {
        const membersArr = Array.isArray(ev.members) ? ev.members : [];
        const shortMembers = Array.isArray(ev.short_members)
          ? ev.short_members.join(", ")
          : String(ev.short_members || membersArr.join(", "));
        const rawType = String(ev.event_type || (ev.is_orthogonal ? "Divergence" : "Collection"));
        const isDiv = !rawType.toLowerCase().includes("coll");
        const rIdx =
          ev.round_idx != null
            ? Number(ev.round_idx)
            : ev.round_index != null
              ? Number(ev.round_index)
              : Math.max(
                  0,
                  rounds.findIndex((rv) => Number(rv) === Number(ev.round))
                );
        const rVal = ev.round != null ? ev.round : rounds[rIdx];
        return {
          idx,
          badgeId: ev.badge_id != null ? Number(ev.badge_id) : idx + 1,
          mark: badgeMark(idx),
          round: rVal != null ? rVal : rIdx + 1,
          roundIdx: rIdx,
          roundLabel: fmtRound(rVal, rIdx),
          eventType: isDiv ? "Divergence" : "Collection",
          isDivergence: isDiv,
          isOrthogonal: Boolean(ev.is_orthogonal),
          memberCount: membersArr.length || (shortMembers ? shortMembers.split(",").length : 1),
          members: membersArr,
          shortMembers,
          x: ev.x != null ? Number(ev.x) : NaN,
          y: ev.y != null ? Number(ev.y) : NaN,
          topic: String(ev.topic || "Cluster " + (idx + 1)),
          sharedTerms: Array.isArray(ev.shared_terms) ? ev.shared_terms.filter(Boolean) : [],
          wedgeTerms: Array.isArray(ev.wedge_terms) ? ev.wedge_terms.filter(Boolean) : [],
          medoidSpeaker: String(ev.medoid_short_speaker || ev.medoid_speaker || "Speaker"),
          medoidClaim: String(ev.medoid_claim || ""),
          fromCluster: true,
        };
      });
    }

    const seen = new Set();
    const out = [];
    const list = Array.isArray(rawFallbackInf) ? rawFallbackInf : [];
    for (let i = 0; i < list.length && out.length < 5; i++) {
      const inf = list[i];
      const spk = String(inf.speaker_name || inf.speaker || "Centroid");
      const rIdx = inf.round_index != null ? Number(inf.round_index) : i;
      const key = String(inf.round_id || rIdx) + "::" + spk;
      if (seen.has(key)) continue;
      seen.add(key);
      const isDiv = String(inf.kind || "").toLowerCase() === "dissent";
      const idx = out.length;
      out.push({
        idx,
        badgeId: idx + 1,
        mark: badgeMark(idx),
        round: inf.round_id != null ? inf.round_id : rounds[rIdx] != null ? rounds[rIdx] : rIdx + 1,
        roundIdx: rIdx,
        roundLabel: fmtRound(inf.round_id != null ? inf.round_id : rounds[rIdx], rIdx),
        eventType: isDiv ? "Divergence" : "Pivot",
        isDivergence: isDiv,
        isOrthogonal: false,
        memberCount: 1,
        members: [spk],
        shortMembers: U.trunc(spk, 18),
        x: inf.x != null ? Number(inf.x) : NaN,
        y: inf.y != null ? Number(inf.y) : NaN,
        topic: isDiv ? "High-Pull Dissent" : "Trajectory Pivot",
        sharedTerms: [],
        wedgeTerms: [],
        medoidSpeaker: U.trunc(spk, 16),
        medoidClaim: String(inf.quote || ""),
        speakerId: inf.speaker_id != null ? Number(inf.speaker_id) : null,
        fromCluster: false,
      });
    }
    return out;
  }

  function preparePathsData(bundle, state) {
    const T = Svg.THEME;
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const lenses = b.lenses || {};
    const pData = lenses.paths || {};
    const flowData = lenses.flow || {};
    const profMap = Glyphs.buildSpeakerProfileMap(b);
    const profByName = new Map();
    profMap.forEach((p) => {
      if (p && p.name != null) profByName.set(String(p.name), p);
    });

    const speakerPaths = Array.isArray(pData.speaker_paths) ? pData.speaker_paths : [];
    const centroidPath = Array.isArray(pData.centroid_path) ? pData.centroid_path : [];
    const conceptPins = Array.isArray(pData.concept_pins) ? pData.concept_pins : [];
    const basins = Array.isArray(b.basins) ? b.basins : [];
    const kStarSeries = Array.isArray(pData.k_star_series)
      ? pData.k_star_series
      : Array.isArray(flowData.k_star_series)
        ? flowData.k_star_series
        : [];
    const meanSimSeries = Array.isArray(pData.mean_sim_series)
      ? pData.mean_sim_series
      : Array.isArray(flowData.mean_sim_series)
        ? flowData.mean_sim_series
        : [];
    const rawClusterInf = Array.isArray(pData.cluster_inflections)
      ? pData.cluster_inflections
      : Array.isArray(flowData.inflections)
        ? flowData.inflections
        : [];
    const rawInflections = Array.isArray(pData.inflections) ? pData.inflections : [];
    const poles = pData.axis_poles || meta.axis_poles || {};
    const varExp = Array.isArray(pData.var_explained)
      ? pData.var_explained
      : Array.isArray(meta.pc_variance_explained)
        ? meta.pc_variance_explained
        : [];

    const focusSet = U.normalizeFocus(st.focus);
    const time = U.resolveTime(b, st);
    const rounds =
      Array.isArray(pData.rounds) && pData.rounds.length
        ? pData.rounds
        : Array.isArray(b.rounds)
          ? b.rounds.map((r) => r.round_id)
          : [];
    const nR = Math.max(rounds.length, centroidPath.length, kStarSeries.length);
    const startIdx = nR > 0 ? U.clamp(time.startIdx, 0, nR - 1) : 0;
    const nowIdx = nR > 0 ? U.clamp(time.nowIdx, startIdx, nR - 1) : 0;

    const orthoSpeakerId =
      pData.orthogonal_speaker_id != null
        ? Number(pData.orthogonal_speaker_id)
        : flowData.orthogonal_speaker_id != null
          ? Number(flowData.orthogonal_speaker_id)
          : null;
    const hasOrtho =
      orthoSpeakerId != null || speakerPaths.some((sp) => Boolean(sp && sp.is_orthogonal));

    const nowRoundId = rounds[nowIdx];
    let presentAtNow = 0;

    const speakerItems = speakerPaths.map((sp, idx) => {
      const sid = sp.speaker_id != null ? Number(sp.speaker_id) : idx;
      const prof = profMap.get(sid) || profByName.get(String(sp.name || "")) || {};
      const isOrtho = Boolean(
        sp.is_orthogonal || (orthoSpeakerId != null && sid === orthoSpeakerId)
      );
      const isProcedural = Boolean(prof.isProcedural);
      const glyphRole = isProcedural
        ? "Procedural"
        : prof.triadRole && prof.triadRole !== "Consensus"
          ? prof.triadRole
          : isOrtho
            ? "Orthogonal"
            : "Consensus";
      const focused = focusSet.has(sid);
      const dimmed = focusSet.size > 0 && !focused;
      const allPts = Array.isArray(sp.points) ? sp.points : [];
      const windowPts = allPts.filter((p, pi) => {
        const ri = p.round_index != null ? Number(p.round_index) : pi;
        return ri >= startIdx && ri <= nowIdx && p.present !== false;
      });
      const spokenPts = windowPts.filter((p) => p.spoken === true);
      const validPts = spokenPts.length ? spokenPts : windowPts;

      const atNowPt = allPts.find(
        (p, pi) => (p.round_index != null ? Number(p.round_index) : pi) === nowIdx
      );
      if (!atNowPt || atNowPt.present !== false) presentAtNow++;
      const activeAtEnd = atNowPt
        ? atNowPt.spoken !== false && atNowPt.present !== false
        : validPts.length > 0 &&
          (validPts[validPts.length - 1].round_id === nowRoundId ||
            validPts[validPts.length - 1].spoken !== false);

      let disp = 0;
      if (validPts.length >= 2) {
        disp = Math.hypot(
          U.safeNum(validPts[validPts.length - 1].x, 0) - U.safeNum(validPts[0].x, 0),
          U.safeNum(validPts[validPts.length - 1].y, 0) - U.safeNum(validPts[0].y, 0)
        );
      }

      return {
        sid,
        sp,
        prof,
        idx,
        isOrtho,
        isProcedural,
        glyphRole,
        color: mineralSpeakerColor(idx, isOrtho, hasOrtho, T),
        focused,
        dimmed,
        validPts,
        spokenCount: spokenPts.length,
        activeAtEnd,
        disp,
      };
    });

    const nActiveForK = Math.max(1, presentAtNow || speakerItems.length);
    const clusterEvents = normalizeClusterEvents(rawClusterInf, rawInflections, rounds);
    const pc1Pct = varExp[0] != null ? Math.round(U.safeNum(varExp[0], 0) * 100) : null;
    const pc2Pct = varExp[1] != null ? Math.round(U.safeNum(varExp[1], 0) * 100) : null;
    const totPct = pc1Pct != null && pc2Pct != null ? pc1Pct + pc2Pct : null;
    const pivotCount = centroidPath.filter((c) => c && c.is_pivot).length;

    const validK = kStarSeries.filter((v) => v != null && Number.isFinite(Number(v))).map(Number);
    const k0 = validK.length ? validK[0] : null;
    const kEnd = validK.length ? validK[validK.length - 1] : null;
    const kUtilPct =
      kEnd != null ? Math.min(100, Math.round((kEnd / nActiveForK) * 100)) : null;

    const onFocusSpeaker = typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null;
    const selectRound =
      typeof st.onSelectRound === "function"
        ? st.onSelectRound
        : typeof st.onSeekRound === "function"
          ? st.onSeekRound
          : null;

    return {
      bundle: b,
      meta,
      speakerItems,
      centroidPath,
      conceptPins,
      basins,
      kStarSeries,
      meanSimSeries,
      clusterEvents,
      poles,
      pc1Pct,
      pc2Pct,
      totPct,
      pivotCount,
      rounds,
      nR,
      startIdx,
      nowIdx,
      focusSet,
      nActiveForK,
      k0,
      kEnd,
      kUtilPct,
      onFocusSpeaker,
      selectRound,
    };
  }

  function computeSharedTimePlotGeom(w, padX) {
    const innerX = padX;
    const innerW = Math.max(160, w - padX * 2);
    const leftMargin = 34;
    const rightMargin = U.clamp(Math.round(innerW * 0.2), 68, 86);
    const plotX = innerX + leftMargin;
    const plotW = Math.max(90, innerW - leftMargin - rightMargin);
    return { innerX, innerW, plotX, plotW, rightMargin };
  }

  function renderManifoldPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || preparePathsData(bundle, state);
    const w = Math.max(260, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 668));
    const h = Math.max(220, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 590));
    const padX = cfg.inBroadsheet ? 0 : 12;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(200, w - padX * 2);

    const showKey = cfg.showKey != null ? Boolean(cfg.showKey) : h >= 420 && innerW >= 380;
    const keyH = showKey ? 68 : 0;
    const px0 = innerX + 36;
    const py0 = padY + 20;
    const pw = Math.max(140, innerW - 44);
    const ph = Math.max(130, h - py0 - 24 - keyH - padY);

    const allX = [];
    const allY = [];
    for (let i = 0; i < data.speakerItems.length; i++) {
      const pts = data.speakerItems[i].validPts;
      for (let j = 0; j < pts.length; j++) {
        const vx = Number(pts[j].x);
        const vy = Number(pts[j].y);
        if (Number.isFinite(vx) && Number.isFinite(vy)) {
          allX.push(vx);
          allY.push(vy);
        }
      }
    }
    const centSlice = data.centroidPath.slice(data.startIdx, data.nowIdx + 1);
    for (let i = 0; i < centSlice.length; i++) {
      const vx = Number(centSlice[i].x);
      const vy = Number(centSlice[i].y);
      if (Number.isFinite(vx) && Number.isFinite(vy)) {
        allX.push(vx);
        allY.push(vy);
      }
    }
    for (let i = 0; i < data.conceptPins.length; i++) {
      const vx = Number(data.conceptPins[i].x);
      const vy = Number(data.conceptPins[i].y);
      if (Number.isFinite(vx) && Number.isFinite(vy)) {
        allX.push(vx);
        allY.push(vy);
      }
    }

    const rawMinX = allX.length ? Math.min(...allX) : -1;
    const rawMaxX = allX.length ? Math.max(...allX) : 1;
    const rawMinY = allY.length ? Math.min(...allY) : -1;
    const rawMaxY = allY.length ? Math.max(...allY) : 1;
    const spanX = Math.max(0.5, rawMaxX - rawMinX);
    const spanY = Math.max(0.5, rawMaxY - rawMinY);
    const minX = rawMinX - Math.max(0.45, spanX * 0.12);
    const maxX = rawMaxX + Math.max(0.55, spanX * 0.15);
    const minY = rawMinY - Math.max(0.45, spanY * 0.12);
    const maxY = rawMaxY + Math.max(0.45, spanY * 0.12);

    const sx = (v) => px0 + ((v - minX) / (maxX - minX || 1)) * pw;
    const sy = (v) => py0 + ph - ((v - minY) / (maxY - minY || 1)) * ph;

    const clipId = "klens-paths-manifold-" + (cfg.inBroadsheet ? "main" : "single");

    const showLegend = data.speakerItems.length > 0 && pw >= 380;
    const legOrdered = data.speakerItems
      .slice()
      .sort((a, b) => {
        if (a.isOrtho !== b.isOrtho) return a.isOrtho ? -1 : 1;
        if (a.focused !== b.focused) return a.focused ? -1 : 1;
        return b.spokenCount - a.spokenCount || b.disp - a.disp;
      });
    const legRows = Math.min(8, legOrdered.length);
    const legOverflow = Math.max(0, legOrdered.length - legRows);
    const legW = 144;
    const legH = 38 + (legRows + (legOverflow > 0 ? 1 : 0)) * 15.5;
    const legX = px0 + pw - legW - 10;
    const legY = py0 + 10;
    const legBox = showLegend ? { x: legX - 4, y: legY - 4, w: legW + 8, h: legH + 8 } : null;

    const frameSig = [
      "manifold",
      T.name,
      U.r2(w),
      U.r2(h),
      U.r2(minX),
      U.r2(maxX),
      U.r2(minY),
      U.r2(maxY),
      data.basins.length,
      data.conceptPins.length,
    ].join("|");

    panel.mountFrame(frameSig, (frame) => {
      if (!data.speakerItems.length && !data.centroidPath.length) {
        el(
          frame,
          "text",
          {
            x: U.r2(w / 2),
            y: U.r2(h / 2),
            "text-anchor": "middle",
            fill: T.inkMuted,
            "font-family": T.fontSans,
            "font-size": 12,
          },
          "No trajectory path data available"
        );
        return;
      }

      const defs = el(frame, "defs", {});
      const cp = el(defs, "clipPath", { id: clipId });
      el(cp, "rect", {
        x: U.r2(px0 + 0.5),
        y: U.r2(py0 + 0.5),
        width: U.r2(pw - 1),
        height: U.r2(ph - 1),
      });

      el(frame, "rect", {
        x: U.r2(px0),
        y: U.r2(py0),
        width: U.r2(pw),
        height: U.r2(ph),
        fill: T.strata,
        stroke: T.rule,
        "stroke-width": 0.8,
      });

      const poleTop = data.poles.z_pos || data.poles.y_pos || data.poles.pc2_pos || "+PC2";
      const poleBot = data.poles.z_neg || data.poles.y_neg || data.poles.pc2_neg || "−PC2";
      const poleLeft = data.poles.x_neg || data.poles.pc1_neg || "−PC1";
      const poleRight = data.poles.x_pos || data.poles.pc1_pos || "+PC1";
      const halfChars = Math.max(12, Math.floor((pw * 0.34) / 5.1));

      el(
        frame,
        "text",
        {
          x: U.r2(px0 + pw / 2),
          y: U.r2(py0 - 7),
          "text-anchor": "middle",
          fill: T.indigo,
          "font-family": T.fontSerif,
          "font-style": "italic",
          "font-size": 9.6,
        },
        "↑ " + U.trunc(poleTop, 40)
      );
      el(
        frame,
        "text",
        {
          x: U.r2(px0 + pw / 2),
          y: U.r2(py0 + ph + 15),
          "text-anchor": "middle",
          fill: T.inkMuted,
          "font-family": T.fontSerif,
          "font-style": "italic",
          "font-size": 9.4,
        },
        "↓ " + U.trunc(poleBot, 32)
      );
      el(
        frame,
        "text",
        {
          x: U.r2(px0 + 2),
          y: U.r2(py0 + ph + 15),
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.0,
        },
        "← " + U.trunc(poleLeft, halfChars)
      );
      el(
        frame,
        "text",
        {
          x: U.r2(px0 + pw - 2),
          y: U.r2(py0 + ph + 15),
          "text-anchor": "end",
          fill: T.indigo,
          "font-family": T.fontMono,
          "font-size": 8.0,
        },
        U.trunc(poleRight, halfChars) + " →"
      );

      for (let i = 0; i < 4; i++) {
        const tx = minX + ((i + 0.5) / 4) * (maxX - minX);
        const ty = minY + ((i + 0.5) / 4) * (maxY - minY);
        el(frame, "line", {
          x1: U.r2(sx(tx)),
          y1: U.r2(py0),
          x2: U.r2(sx(tx)),
          y2: U.r2(py0 + ph),
          stroke: T.ruleSoft,
          "stroke-width": 0.6,
        });
        el(frame, "line", {
          x1: U.r2(px0),
          y1: U.r2(sy(ty)),
          x2: U.r2(px0 + pw),
          y2: U.r2(sy(ty)),
          stroke: T.ruleSoft,
          "stroke-width": 0.6,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(px0 - 6),
            y: U.r2(sy(ty) + 3),
            "text-anchor": "end",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.9,
          },
          U.fmt(ty, 1)
        );
      }

      const zx = sx(0);
      const zy = sy(0);
      if (zx > px0 + 4 && zx < px0 + pw - 4) {
        el(frame, "line", {
          x1: U.r2(zx),
          y1: U.r2(py0),
          x2: U.r2(zx),
          y2: U.r2(py0 + ph),
          stroke: T.rule,
          "stroke-width": 0.75,
          "stroke-dasharray": "3 3",
        });
      }
      if (zy > py0 + 4 && zy < py0 + ph - 4) {
        el(frame, "line", {
          x1: U.r2(px0),
          y1: U.r2(zy),
          x2: U.r2(px0 + pw),
          y2: U.r2(zy),
          stroke: T.rule,
          "stroke-width": 0.75,
          "stroke-dasharray": "3 3",
        });
      }

      const fieldClip = el(frame, "g", { "clip-path": "url(#" + clipId + ")" });
      const basinCols = [T.indigo, T.aubergine, T.viridian, T.ochre];
      for (let i = 0; i < data.basins.length; i++) {
        const bs = data.basins[i];
        const bx = sx(U.safeNum(bs.x, 0));
        const by = sy(U.safeNum(bs.z, 0));
        const col = basinCols[i % basinCols.length];
        const radii = [62, 40];
        for (let rIdx = 0; rIdx < radii.length; rIdx++) {
          const rad = radii[rIdx];
          el(fieldClip, "circle", {
            cx: U.r2(bx),
            cy: U.r2(by),
            r: rad,
            fill: col,
            "fill-opacity": rIdx === 0 ? 0.032 : 0.044,
            stroke: col,
            "stroke-opacity": 0.14,
            "stroke-width": 0.65,
            "stroke-dasharray": "2 4",
          });
        }
      }

      const pinBoxes = legBox ? [legBox] : [];
      for (let i = 0; i < data.conceptPins.length; i++) {
        const pin = data.conceptPins[i];
        const lx = sx(Number(pin.x));
        const ly = sy(Number(pin.y));
        if (lx < px0 + 10 || lx > px0 + pw - 24 || ly < py0 + 10 || ly > py0 + ph - 10) continue;
        const term = U.trunc(String(pin.term || ""), 16);
        const tw = U.approxTextWidth(term, 8.8, false) + 12;
        const pBox = { x: lx - 4, y: ly - 7, w: tw, h: 14 };
        if (pinBoxes.some((ob) => boxesHit(pBox, ob, 3))) continue;
        pinBoxes.push(pBox);
        el(fieldClip, "path", {
          d: Glyphs.fourPointStarPath(lx, ly, 4.0, 1.4),
          fill: T.stone,
          "fill-opacity": 0.65,
        });
        el(
          fieldClip,
          "text",
          {
            x: U.r2(lx + 6),
            y: U.r2(ly + 3),
            fill: T.inkFaint,
            "font-family": T.fontSerif,
            "font-style": "italic",
            "font-size": 8.9,
          },
          term
        );
      }

      if (showKey) {
        const keyY = py0 + ph + 26;
        Glyphs.drawLupiGlyphKey(frame, innerX, keyY, innerW, {
          arcLabel: "Outer arc = Prior anchoring",
          auraLabel: "Halo = Evidence uptake",
          stateLabel: "Solid = Active · Hollow = SOM+ Silent · ✧ = Procedural",
          showRoles: true,
          showProcedural: true,
        });
      }
    });

    panel.clearInk();
    if (!data.speakerItems.length && !data.centroidPath.length) {
      panel.pruneEntities([]);
      return;
    }

    const spkEndpoints = [];
    const drawOrder = data.speakerItems
      .slice()
      .sort((a, b) => Number(a.focused) - Number(b.focused) || Number(a.isOrtho) - Number(b.isOrtho));

    panel.appendInk("trajectories", (slot) => {
      const clipped = el(slot, "g", { "clip-path": "url(#" + clipId + ")" });

      for (let i = 0; i < drawOrder.length; i++) {
        const it = drawOrder[i];
        if (!it.validPts.length) continue;
        const screenPts = it.validPts.map((p) => [sx(Number(p.x)), sy(Number(p.y))]);
        const alpha = it.dimmed ? 0.14 : 1;
        const nSeg = screenPts.length - 1;
        const clickAttrs = data.onFocusSpeaker
          ? {
              className: "k-hit",
              onClick: (e) => data.onFocusSpeaker(it.sid, !!(e && e.shiftKey)),
            }
          : {};
        const trG = el(clipped, "g", clickAttrs);

        if (it.focused && nSeg >= 1) {
          el(trG, "path", {
            d: U.polylinePath(screenPts),
            fill: "none",
            stroke: it.color,
            "stroke-opacity": 0.18,
            "stroke-width": 6.2,
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
          });
        }

        for (let k = 0; k < nSeg; k++) {
          const p0 = screenPts[k];
          const p1 = screenPts[k + 1];
          const frac = (k + 1) / Math.max(1, nSeg);
          const sw = it.focused
            ? 2.2 + 0.9 * frac
            : it.isOrtho
              ? 1.5 + 1.2 * frac
              : data.speakerItems.length > 12
                ? 0.85 + 0.85 * frac
                : 1.0 + 1.1 * frac;
          const op = it.dimmed ? 0.12 : (0.28 + 0.62 * frac) * alpha;
          el(trG, "path", {
            d: U.polylinePath([p0, p1]),
            fill: "none",
            stroke: it.color,
            "stroke-width": U.r2(sw),
            "stroke-opacity": U.r2(op),
            "stroke-linecap": "round",
          });
          if (!it.dimmed && Math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 22) {
            const drawArr = k === nSeg - 1 || data.speakerItems.length <= 10 || it.focused || it.isOrtho;
            if (drawArr) {
              const ang = Math.atan2(p1[1] - p0[1], p1[0] - p0[0]);
              const mx = p0[0] + (p1[0] - p0[0]) * 0.58;
              const my = p0[1] + (p1[1] - p0[1]) * 0.58;
              const al = 5.2;
              const ax1 = mx - al * Math.cos(ang - 0.45);
              const ay1 = my - al * Math.sin(ang - 0.45);
              const ax2 = mx - al * Math.cos(ang + 0.45);
              const ay2 = my - al * Math.sin(ang + 0.45);
              el(trG, "polyline", {
                points:
                  U.r2(ax1) +
                  "," +
                  U.r2(ay1) +
                  " " +
                  U.r2(mx) +
                  "," +
                  U.r2(my) +
                  " " +
                  U.r2(ax2) +
                  "," +
                  U.r2(ay2),
                fill: "none",
                stroke: it.color,
                "stroke-width": 1.15,
                "stroke-opacity": U.r2(0.42 + 0.48 * frac),
              });
            }
          }
        }

        if (screenPts.length > 1) {
          el(trG, "polygon", {
            points: diamondPoints(screenPts[0][0], screenPts[0][1], it.focused || it.isOrtho ? 4.4 : 3.8),
            fill: T.strata,
            stroke: it.color,
            "stroke-opacity": U.r2(alpha * 0.9),
            "stroke-width": 1.25,
          });
        }

        const endPt = screenPts[screenPts.length - 1];
        spkEndpoints.push({
          item: it,
          lx: endPt[0],
          ly: endPt[1],
        });
      }

      if (centSlice.length >= 2) {
        const cPts = centSlice.map((p) => [sx(Number(p.x)), sy(Number(p.y))]);
        el(clipped, "path", {
          d: U.polylinePath(cPts),
          fill: "none",
          stroke: T.inkStrong,
          "stroke-width": 2.0,
          "stroke-dasharray": "6 3.5",
          "stroke-opacity": 0.82,
        });
      }
    });

    const pivotObstacles = [];
    panel.appendInk("centroid-nodes", (slot) => {
      const clipped = el(slot, "g", { "clip-path": "url(#" + clipId + ")" });
      for (let i = 0; i < centSlice.length; i++) {
        const cp = centSlice[i];
        const cxp = sx(Number(cp.x));
        const cyp = sy(Number(cp.y));
        const rIdx = data.startIdx + i;
        const clickAttrs = data.selectRound
          ? { className: "k-hit", onClick: () => data.selectRound(rIdx) }
          : {};
        const cg = el(clipped, "g", clickAttrs);
        if (cp.is_pivot) {
          el(cg, "polygon", {
            points: diamondPoints(cxp, cyp, 6.0),
            fill: T.ochreSoft,
            stroke: T.ochre,
            "stroke-width": 1.6,
          });
          pivotObstacles.push({ x: cxp - 8, y: cyp - 8, w: 16, h: 16 });
        } else {
          el(cg, "circle", {
            cx: U.r2(cxp),
            cy: U.r2(cyp),
            r: 3.0,
            fill: T.inkStrong,
          });
        }
      }
    });

    const labelItems = [];
    const maxSpkLabels = data.speakerItems.length <= 10 ? data.speakerItems.length : 10 + data.focusSet.size;
    const rankedEndpoints = spkEndpoints
      .slice()
      .sort((a, b) => {
        if (a.item.focused !== b.item.focused) return a.item.focused ? -1 : 1;
        if (a.item.isOrtho !== b.item.isOrtho) return a.item.isOrtho ? -1 : 1;
        if (a.item.activeAtEnd !== b.item.activeAtEnd) return a.item.activeAtEnd ? -1 : 1;
        return b.item.disp - a.item.disp;
      })
      .slice(0, maxSpkLabels);

    for (let i = 0; i < rankedEndpoints.length; i++) {
      const e = rankedEndpoints[i];
      const txt = U.speakerName(e.item.sp, 13);
      labelItems.push({
        kind: "spk",
        sid: e.item.sid,
        txt,
        col: e.item.color,
        isOrtho: e.item.isOrtho,
        focused: e.item.focused,
        dimmed: e.item.dimmed,
        ax: e.lx,
        ay: e.ly,
        w: U.approxTextWidth(txt, 8.8, false) + 12,
        h: 15.5,
        priority: (e.item.focused ? 220 : 0) + (e.item.isOrtho ? 140 : 80) + e.item.disp * 12,
      });
    }

    const visibleInfs = data.clusterEvents.filter(
      (ev) =>
        Number.isFinite(ev.x) &&
        Number.isFinite(ev.y) &&
        ev.roundIdx >= data.startIdx &&
        ev.roundIdx <= data.nowIdx
    );

    panel.appendInk("inf-dots", (slot) => {
      for (let i = 0; i < visibleInfs.length; i++) {
        const ev = visibleInfs[i];
        const ix = sx(ev.x);
        const iy = sy(ev.y);
        if (ix < px0 + 4 || ix > px0 + pw - 4 || iy < py0 + 4 || iy > py0 + ph - 4) continue;
        const col = ev.isDivergence ? T.terracotta : T.viridian;
        el(slot, "circle", { cx: U.r2(ix), cy: U.r2(iy), r: 3.0, fill: col });
        labelItems.push({
          kind: "inf",
          evIdx: ev.idx,
          roundIdx: ev.roundIdx,
          isDivergence: ev.isDivergence,
          txt: ev.mark + " " + ev.roundLabel,
          col,
          ax: ix,
          ay: iy,
          w: 39,
          h: 16.5,
          priority: 185 - i * 4,
        });
      }
    });

    const obstacles = spkEndpoints
      .map((e) => ({ x: e.lx - 10, y: e.ly - 10, w: 20, h: 20 }))
      .concat(pivotObstacles);
    if (legBox) obstacles.push(legBox);

    const placed = Glyphs.solveBoxLabels(
      labelItems,
      { x: px0 + 6, y: py0 + 6, w: pw - 12, h: ph - 12 },
      obstacles
    );

    panel.appendInk("leaders", (slot) => {
      for (let i = 0; i < placed.length; i++) {
        const pl = placed[i];
        const bx = pl.box.x + pl.box.w / 2;
        const by = pl.box.y + pl.box.h / 2;
        if (Math.hypot(bx - pl.ax, by - pl.ay) > 13) {
          const line = Glyphs.curvedLeader(slot, pl.ax, pl.ay, bx, by, pl.col);
          if (pl.dimmed) Svg.setAttr(line, "stroke-opacity", 0.16);
        }
      }
    });

    const activeIds = [];
    for (let i = 0; i < spkEndpoints.length; i++) {
      const e = spkEndpoints[i];
      const it = e.item;
      const eid = "spk:" + it.sid;
      activeIds.push(eid);
      const cKey = [
        T.name,
        it.glyphRole,
        it.isProcedural ? 1 : 0,
        it.activeAtEnd ? 1 : 0,
        it.focused ? 1 : 0,
        it.dimmed ? 1 : 0,
      ].join(":");
      panel.syncEntity(eid, { x: e.lx, y: e.ly, contentKey: cKey }, (g) => {
        const holder = el(g, "g", { opacity: it.dimmed ? 0.2 : 1 });
        if (it.focused) {
          el(holder, "circle", {
            cx: 0,
            cy: 0,
            r: 12,
            fill: it.color,
            "fill-opacity": 0.15,
            stroke: it.color,
            "stroke-width": 1.1,
            "stroke-dasharray": "2.5 2",
          });
        }
        Glyphs.drawVoiceGlyph(holder, {
          cx: 0,
          cy: 0,
          entityId: eid,
          role: it.glyphRole,
          isProcedural: it.isProcedural,
          anchoringNorm: it.prof.anchoringNorm != null ? it.prof.anchoringNorm : 0.45,
          uptakeNorm: it.prof.uptakeNorm != null ? it.prof.uptakeNorm : 0.45,
          active: it.activeAtEnd,
          baseRadius: it.focused ? 6.0 : it.isOrtho ? 5.6 : 4.6,
          color: it.color,
          onClick: data.onFocusSpeaker
            ? (ev) => data.onFocusSpeaker(it.sid, !!(ev && ev.shiftKey))
            : null,
        });
      });
    }

    if (showLegend) {
      const legId = "legend";
      activeIds.push(legId);
      const legKey = [T.name, legRows, legOverflow, data.focusSet.size].join(":");
      panel.syncEntity(legId, { x: legX, y: legY, contentKey: legKey }, (slot) => {
        el(slot, "rect", {
          x: 0,
          y: 0,
          width: U.r2(legW),
          height: U.r2(legH),
          fill: T.paper,
          "fill-opacity": 0.96,
          stroke: T.rule,
          "stroke-width": 0.75,
        });
        el(
          slot,
          "text",
          {
            x: 10,
            y: 14,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.5,
            "font-weight": 700,
            "letter-spacing": "0.1em",
          },
          "VOICES"
        );
        for (let i = 0; i < legRows; i++) {
          const it = legOrdered[i];
          const ry = 28 + i * 15.5;
          const rowAttrs = { opacity: it.dimmed ? 0.3 : 1 };
          if (data.onFocusSpeaker) {
            rowAttrs.className = "k-hit";
            rowAttrs.onClick = (e) => data.onFocusSpeaker(it.sid, !!(e && e.shiftKey));
          }
          const rg = el(slot, "g", rowAttrs);
          Glyphs.drawVoiceGlyph(rg, {
            cx: 16,
            cy: ry - 2,
            role: it.glyphRole,
            isProcedural: it.isProcedural,
            anchoringNorm: it.prof.anchoringNorm != null ? it.prof.anchoringNorm : 0.45,
            uptakeNorm: 0.3,
            active: it.activeAtEnd,
            baseRadius: 3.2,
            color: it.color,
            showArc: false,
            showAura: false,
          });
          const nm = U.speakerName(it.sp, 13) + (it.isOrtho ? " ✦" : "");
          el(
            rg,
            "text",
            {
              x: 27,
              y: U.r2(ry + 1),
              fill: it.isOrtho ? T.terracotta : T.inkStrong,
              "font-family": T.fontSans,
              "font-size": 8.8,
              "font-weight": it.isOrtho || it.focused ? 700 : 500,
            },
            nm
          );
        }
        if (legOverflow > 0) {
          const oy = 28 + legRows * 15.5;
          el(
            slot,
            "text",
            {
              x: 27,
              y: U.r2(oy + 1),
              fill: T.inkFaint,
              "font-family": T.fontSans,
              "font-style": "italic",
              "font-size": 8.0,
            },
            "+" + legOverflow + " more voices"
          );
        }
        el(slot, "line", {
          x1: 10,
          y1: U.r2(legH - 13),
          x2: 26,
          y2: U.r2(legH - 13),
          stroke: T.inkStrong,
          "stroke-width": 1.6,
          "stroke-dasharray": "4 2.5",
        });
        el(
          slot,
          "text",
          {
            x: 31,
            y: U.r2(legH - 10),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.6,
          },
          "Consensus z̄(t)"
        );
      });
    }

    for (let i = 0; i < placed.length; i++) {
      const pl = placed[i];
      const lid = pl.kind === "inf" ? "inf:" + pl.evIdx : "lbl:" + pl.sid;
      activeIds.push(lid);
      const lKey = [T.name, pl.kind, pl.txt, pl.focused ? 1 : 0, pl.dimmed ? 1 : 0].join(":");
      panel.syncEntity(lid, { x: pl.box.x, y: pl.box.y, contentKey: lKey }, (g) => {
        if (pl.kind === "inf") {
          const attrs = data.selectRound
            ? { className: "k-hit", onClick: () => data.selectRound(pl.roundIdx) }
            : {};
          const ig = el(g, "g", attrs);
          el(ig, "rect", {
            x: 0,
            y: 0,
            width: U.r2(pl.box.w),
            height: U.r2(pl.box.h),
            rx: 8.2,
            fill: pl.isDivergence ? T.terracottaSoft : T.viridianSoft,
            stroke: pl.col,
            "stroke-width": 1.1,
          });
          el(
            ig,
            "text",
            {
              x: U.r2(pl.box.w / 2),
              y: U.r2(pl.box.h * 0.72),
              "text-anchor": "middle",
              fill: pl.col,
              "font-family": T.fontMono,
              "font-size": 8.4,
              "font-weight": 700,
            },
            pl.txt
          );
          return;
        }

        const attrs = { opacity: pl.dimmed ? 0.24 : 1 };
        if (data.onFocusSpeaker) {
          attrs.className = "k-hit";
          attrs.onClick = (ev) => data.onFocusSpeaker(pl.sid, !!(ev && ev.shiftKey));
        }
        const sg = el(g, "g", attrs);
        el(sg, "rect", {
          x: 0,
          y: 0,
          width: U.r2(pl.box.w),
          height: U.r2(pl.box.h),
          rx: 2,
          fill: T.paper,
          "fill-opacity": 0.94,
          stroke: pl.focused || pl.isOrtho ? pl.col : T.rule,
          "stroke-width": pl.focused ? 1.2 : pl.isOrtho ? 1.0 : 0.7,
        });
        el(
          sg,
          "text",
          {
            x: U.r2(pl.box.w / 2),
            y: U.r2(pl.box.h * 0.72),
            "text-anchor": "middle",
            fill: pl.isOrtho ? T.terracotta : T.inkStrong,
            "font-family": T.fontSans,
            "font-size": 8.7,
            "font-weight": pl.isOrtho || pl.focused ? 700 : 600,
          },
          pl.txt
        );
      });
    }

    panel.pruneEntities(activeIds);
  }

  function renderDriftPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || preparePathsData(bundle, state);
    const w = Math.max(220, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 420));
    const h = Math.max(160, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 272));
    const padX = cfg.inBroadsheet ? 0 : 12;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const geom = computeSharedTimePlotGeom(w, padX);
    const bx0 = geom.plotX;
    const bw = geom.plotW;
    const by0 = padY + 8;
    const bh = Math.max(84, h - by0 - 24 - padY);
    const nPts = Math.max(1, data.nR);

    const seriesList = data.speakerItems.map((it) => {
      const raw = Array.isArray(it.sp.drift_to_center) ? it.sp.drift_to_center : null;
      const ptsValid = [];
      for (let t = 0; t < nPts; t++) {
        let v = null;
        if (raw && t < raw.length && raw[t] != null && Number.isFinite(Number(raw[t]))) {
          v = Number(raw[t]);
        } else if (!raw) {
          const pt = (it.sp.points || []).find(
            (p, pi) => (p.round_index != null ? Number(p.round_index) : pi) === t
          );
          const cp = data.centroidPath[t];
          if (pt && pt.spoken !== false && cp) {
            v = Math.hypot(Number(pt.x) - Number(cp.x), Number(pt.y) - Number(cp.y));
          }
        }
        if (v != null && Number.isFinite(v)) ptsValid.push({ t, v });
      }
      const meanV = ptsValid.length
        ? ptsValid.reduce((acc, p) => acc + p.v, 0) / ptsValid.length
        : 0;
      return {
        item: it,
        ptsValid,
        last: ptsValid.length ? ptsValid[ptsValid.length - 1] : null,
        meanV,
      };
    });

    let rawMax = 0;
    for (let i = 0; i < seriesList.length; i++) {
      for (let j = 0; j < seriesList[i].ptsValid.length; j++) {
        if (seriesList[i].ptsValid[j].v > rawMax) rawMax = seriesList[i].ptsValid[j].v;
      }
    }
    const maxDrift = Math.max(1.0, rawMax) * 1.08;
    const rxAt = (tIdx) => bx0 + (nPts > 1 ? (tIdx / (nPts - 1)) * bw : bw / 2);
    const ryDrift = (v) => by0 + bh - U.clamp(v / maxDrift, 0, 1) * bh;

    const frameSig = ["drift", T.name, U.r2(w), U.r2(h), U.r2(maxDrift), nPts, data.nowIdx].join("|");
    panel.mountFrame(frameSig, (frame) => {
      if (rawMax <= 0) {
        el(
          frame,
          "text",
          {
            x: U.r2(w / 2),
            y: U.r2(h / 2),
            "text-anchor": "middle",
            fill: T.inkMuted,
            "font-family": T.fontSans,
            "font-size": 11.5,
          },
          "No consensus drift series available"
        );
        return;
      }

      el(frame, "rect", {
        x: U.r2(bx0),
        y: U.r2(by0),
        width: U.r2(bw),
        height: U.r2(bh),
        fill: T.strata,
        stroke: T.ruleSoft,
        "stroke-width": 0.75,
      });

      const fracs = [0.25, 0.5, 0.75, 1.0];
      for (let i = 0; i < fracs.length; i++) {
        const frac = fracs[i];
        const yy = by0 + bh * (1 - frac);
        el(frame, "line", {
          x1: U.r2(bx0),
          y1: U.r2(yy),
          x2: U.r2(bx0 + bw),
          y2: U.r2(yy),
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(bx0 - 6),
            y: U.r2(yy + 3),
            "text-anchor": "end",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.9,
          },
          U.fmt(maxDrift * frac, 2)
        );
      }

      const xTickIndices = U.sampleIndices(nPts, 7, [data.nowIdx]);
      for (let i = 0; i < xTickIndices.length; i++) {
        const tIdx = xTickIndices[i];
        const xx = rxAt(tIdx);
        el(frame, "line", {
          x1: U.r2(xx),
          y1: U.r2(by0),
          x2: U.r2(xx),
          y2: U.r2(by0 + bh),
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        });
        const attrs = {
          x: U.r2(xx),
          y: U.r2(by0 + bh + 14),
          "text-anchor": "middle",
          fill: tIdx === data.nowIdx ? T.inkStrong : T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.2,
          "font-weight": tIdx === data.nowIdx ? 700 : 500,
        };
        if (data.selectRound) {
          attrs.className = "k-hit";
          attrs.onClick = () => data.selectRound(tIdx);
        }
        el(frame, "text", attrs, fmtRound(data.rounds[tIdx], tIdx));
      }

      if (data.nowIdx < nPts - 1) {
        const nx = rxAt(data.nowIdx);
        el(frame, "line", {
          x1: U.r2(nx),
          y1: U.r2(by0),
          x2: U.r2(nx),
          y2: U.r2(by0 + bh),
          stroke: T.indigo,
          "stroke-width": 1.0,
          "stroke-opacity": 0.45,
          "stroke-dasharray": "3 2.5",
        });
      }

      el(frame, "line", {
        x1: U.r2(bx0),
        y1: U.r2(by0 + bh),
        x2: U.r2(bx0 + bw),
        y2: U.r2(by0 + bh),
        stroke: T.inkMuted,
        "stroke-width": 0.85,
      });
      el(frame, "line", {
        x1: U.r2(bx0),
        y1: U.r2(by0),
        x2: U.r2(bx0),
        y2: U.r2(by0 + bh),
        stroke: T.inkMuted,
        "stroke-width": 0.85,
      });
    });

    panel.clearInk();
    if (rawMax <= 0) {
      panel.pruneEntities([]);
      return;
    }

    const maxLabeled = Math.min(10, seriesList.length);
    const topIds = new Set(
      seriesList
        .filter((s) => s.ptsValid.length > 0)
        .slice()
        .sort((a, b) => {
          if (a.item.focused !== b.item.focused) return a.item.focused ? -1 : 1;
          if (a.item.isOrtho !== b.item.isOrtho) return a.item.isOrtho ? -1 : 1;
          if (b.ptsValid.length !== a.ptsValid.length) return b.ptsValid.length - a.ptsValid.length;
          return b.meanV - a.meanV;
        })
        .slice(0, maxLabeled)
        .map((s) => s.item.sid)
    );

    const drawOrder = seriesList
      .slice()
      .sort(
        (a, b) =>
          Number(topIds.has(a.item.sid)) - Number(topIds.has(b.item.sid)) ||
          Number(a.item.focused) - Number(b.item.focused) ||
          Number(a.item.isOrtho) - Number(b.item.isOrtho)
      );

    const endEntries = [];
    panel.appendInk("drift-lines", (slot) => {
      for (let i = 0; i < drawOrder.length; i++) {
        const s = drawOrder[i];
        if (!s.ptsValid.length) continue;
        const it = s.item;
        const isTop = topIds.has(it.sid);
        const op = it.dimmed ? 0.12 : isTop ? (it.isOrtho || it.focused ? 0.95 : 0.8) : 0.2;
        const sw = it.focused ? 2.2 : it.isOrtho ? 2.0 : isTop ? 1.4 : 0.9;
        const clickAttrs = data.onFocusSpeaker
          ? {
              className: "k-hit",
              onClick: (e) => data.onFocusSpeaker(it.sid, !!(e && e.shiftKey)),
            }
          : {};
        const lg = el(slot, "g", clickAttrs);

        for (let k = 0; k < s.ptsValid.length - 1; k++) {
          const a = s.ptsValid[k];
          const b = s.ptsValid[k + 1];
          const skipped = b.t - a.t > 1;
          el(lg, "path", {
            d: U.polylinePath([
              [rxAt(a.t), ryDrift(a.v)],
              [rxAt(b.t), ryDrift(b.v)],
            ]),
            fill: "none",
            stroke: it.color,
            "stroke-width": U.r2(skipped ? Math.max(0.85, sw * 0.8) : sw),
            "stroke-dasharray": skipped ? "3 2.5" : null,
            "stroke-opacity": U.r2(skipped ? op * 0.65 : op),
            "stroke-linecap": "round",
          });
        }

        if (isTop && s.last) {
          endEntries.push({
            sid: it.sid,
            item: it,
            xEnd: rxAt(s.last.t),
            yRaw: ryDrift(s.last.v),
          });
        }
      }
    });

    const placedRight = spreadVerticalLabels(endEntries, by0 + 7, by0 + bh - 7, 13.5);
    const maxNameChars = Math.max(7, Math.floor((geom.rightMargin - 12) / 5.4));
    const activeIds = [];

    panel.appendInk("drift-connectors", (slot) => {
      for (let i = 0; i < placedRight.length; i++) {
        const it = placedRight[i];
        el(slot, "line", {
          x1: U.r2(it.xEnd + 4),
          y1: U.r2(it.yRaw),
          x2: U.r2(bx0 + bw + 7),
          y2: U.r2(it.yPos),
          stroke: it.item.color,
          "stroke-width": 0.65,
          "stroke-opacity": it.item.dimmed ? 0.14 : 0.55,
        });
      }
    });

    for (let i = 0; i < placedRight.length; i++) {
      const it = placedRight[i];
      const dotId = "drift-dot:" + it.sid;
      const lblId = "drift-lbl:" + it.sid;
      activeIds.push(dotId, lblId);

      panel.syncEntity(
        dotId,
        { x: it.xEnd, y: it.yRaw, contentKey: T.name + ":" + (it.item.dimmed ? 1 : 0) },
        (g) => {
          const attrs = {
            cx: 0,
            cy: 0,
            r: it.item.focused ? 4.2 : it.item.isOrtho ? 3.7 : 2.8,
            fill: it.item.color,
            opacity: it.item.dimmed ? 0.2 : 1,
          };
          if (data.onFocusSpeaker) {
            attrs.className = "k-hit";
            attrs.onClick = (e) => data.onFocusSpeaker(it.sid, !!(e && e.shiftKey));
          }
          el(g, "circle", attrs);
        }
      );

      panel.syncEntity(
        lblId,
        {
          x: bx0 + bw + 10,
          y: it.yPos,
          contentKey: T.name + ":" + (it.item.focused ? 1 : 0) + ":" + (it.item.dimmed ? 1 : 0),
        },
        (g) => {
          const attrs = {
            x: 0,
            y: 3.1,
            fill: it.item.isOrtho ? T.terracotta : it.item.color,
            "font-family": T.fontSans,
            "font-size": 8.6,
            "font-weight": it.item.isOrtho || it.item.focused ? 700 : 600,
            opacity: it.item.dimmed ? 0.24 : 1,
          };
          if (data.onFocusSpeaker) {
            attrs.className = "k-hit";
            attrs.onClick = (e) => data.onFocusSpeaker(it.sid, !!(e && e.shiftKey));
          }
          el(g, "text", attrs, U.speakerName(it.item.sp, maxNameChars));
        }
      );
    }

    panel.pruneEntities(activeIds);
  }

  function renderClusteringPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || preparePathsData(bundle, state);
    const w = Math.max(220, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 420));
    const h = Math.max(160, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 274));
    const padX = cfg.inBroadsheet ? 0 : 12;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const geom = computeSharedTimePlotGeom(w, padX);
    const cx0 = geom.plotX;
    const cw = geom.plotW;
    const keyY = padY + 11;
    const cy0 = padY + 24;
    const ch = Math.max(84, h - cy0 - 24 - padY);

    const kStar = data.kStarSeries;
    const meanSim = data.meanSimSeries;
    const validK = kStar.filter((v) => v != null && Number.isFinite(Number(v))).map(Number);
    const validSim = meanSim.filter((v) => v != null && Number.isFinite(Number(v))).map(Number);
    const hasK = validK.length > 0;
    const hasSim = validSim.length > 0;
    const nPts = Math.max(1, data.nR, kStar.length, meanSim.length);

    const kMax = Math.max(4, ...(hasK ? validK : [4])) * 1.18;
    const simMinRaw = hasSim ? Math.min(...validSim) : 0;
    const simLo = simMinRaw < 0 ? Math.max(-1, Math.floor((simMinRaw - 0.08) * 10) / 10) : 0;
    const simHi = 1.05;

    const rxAt = (tIdx) => cx0 + (nPts > 1 ? (tIdx / (nPts - 1)) * cw : cw / 2);
    const ryK = (v) => cy0 + ch - U.clamp(v / kMax, 0, 1) * ch;
    const ryS = (v) => cy0 + ch - U.clamp((v - simLo) / (simHi - simLo || 1), 0, 1) * ch;

    const frameSig = ["clust", T.name, U.r2(w), U.r2(h), U.r2(kMax), U.r2(simLo), nPts, data.nowIdx].join("|");
    panel.mountFrame(frameSig, (frame) => {
      if (!hasK && !hasSim) {
        el(
          frame,
          "text",
          {
            x: U.r2(w / 2),
            y: U.r2(h / 2),
            "text-anchor": "middle",
            fill: T.inkMuted,
            "font-family": T.fontSans,
            "font-size": 11.5,
          },
          "No clustering time-series available"
        );
        return;
      }

      if (hasK) {
        el(frame, "line", {
          x1: U.r2(cx0),
          y1: U.r2(keyY),
          x2: U.r2(cx0 + 16),
          y2: U.r2(keyY),
          stroke: T.indigo,
          "stroke-width": 2.0,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(cx0 + 20),
            y: U.r2(keyY + 3),
            fill: T.indigo,
            "font-family": T.fontMono,
            "font-size": 7.9,
            "font-weight": 700,
          },
          "K*(t) (↓ clustering)"
        );
      }
      if (hasSim) {
        const sx2 = hasK ? cx0 + 150 : cx0;
        el(frame, "line", {
          x1: U.r2(sx2),
          y1: U.r2(keyY),
          x2: U.r2(sx2 + 16),
          y2: U.r2(keyY),
          stroke: T.viridian,
          "stroke-width": 1.8,
          "stroke-dasharray": "4 2.5",
        });
        el(
          frame,
          "text",
          {
            x: U.r2(sx2 + 20),
            y: U.r2(keyY + 3),
            fill: T.viridian,
            "font-family": T.fontMono,
            "font-size": 7.9,
            "font-weight": 700,
          },
          "Mean Cosine Sim (↑)"
        );
      }

      el(frame, "rect", {
        x: U.r2(cx0),
        y: U.r2(cy0),
        width: U.r2(cw),
        height: U.r2(ch),
        fill: T.strata,
        stroke: T.ruleSoft,
        "stroke-width": 0.75,
      });

      const fracs = [0.25, 0.5, 0.75, 1.0];
      for (let i = 0; i < fracs.length; i++) {
        const frac = fracs[i];
        const yy = cy0 + ch * (1 - frac);
        el(frame, "line", {
          x1: U.r2(cx0),
          y1: U.r2(yy),
          x2: U.r2(cx0 + cw),
          y2: U.r2(yy),
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        });
        if (hasK) {
          el(
            frame,
            "text",
            {
              x: U.r2(cx0 - 6),
              y: U.r2(yy + 3),
              "text-anchor": "end",
              fill: T.indigo,
              "font-family": T.fontMono,
              "font-size": 7.9,
            },
            U.fmt(kMax * frac, 1)
          );
        }
        if (hasSim) {
          el(
            frame,
            "text",
            {
              x: U.r2(cx0 + cw + 6),
              y: U.r2(yy + 3),
              fill: T.viridian,
              "font-family": T.fontMono,
              "font-size": 7.9,
            },
            U.fmt(simLo + (simHi - simLo) * frac, 2)
          );
        }
      }

      const xTickIndices = U.sampleIndices(nPts, 7, [data.nowIdx]);
      for (let i = 0; i < xTickIndices.length; i++) {
        const tIdx = xTickIndices[i];
        const xx = rxAt(tIdx);
        el(frame, "line", {
          x1: U.r2(xx),
          y1: U.r2(cy0),
          x2: U.r2(xx),
          y2: U.r2(cy0 + ch),
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        });
        const attrs = {
          x: U.r2(xx),
          y: U.r2(cy0 + ch + 14),
          "text-anchor": "middle",
          fill: tIdx === data.nowIdx ? T.inkStrong : T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.2,
          "font-weight": tIdx === data.nowIdx ? 700 : 500,
        };
        if (data.selectRound) {
          attrs.className = "k-hit";
          attrs.onClick = () => data.selectRound(tIdx);
        }
        el(frame, "text", attrs, fmtRound(data.rounds[tIdx], tIdx));
      }

      if (data.nowIdx < nPts - 1) {
        const nx = rxAt(data.nowIdx);
        el(frame, "line", {
          x1: U.r2(nx),
          y1: U.r2(cy0),
          x2: U.r2(nx),
          y2: U.r2(cy0 + ch),
          stroke: T.indigo,
          "stroke-width": 1.0,
          "stroke-opacity": 0.45,
          "stroke-dasharray": "3 2.5",
        });
      }

      el(frame, "line", {
        x1: U.r2(cx0),
        y1: U.r2(cy0 + ch),
        x2: U.r2(cx0 + cw),
        y2: U.r2(cy0 + ch),
        stroke: T.inkMuted,
        "stroke-width": 0.85,
      });
      el(frame, "line", {
        x1: U.r2(cx0),
        y1: U.r2(cy0),
        x2: U.r2(cx0),
        y2: U.r2(cy0 + ch),
        stroke: T.indigo,
        "stroke-width": 0.85,
      });
      if (hasSim) {
        el(frame, "line", {
          x1: U.r2(cx0 + cw),
          y1: U.r2(cy0),
          x2: U.r2(cx0 + cw),
          y2: U.r2(cy0 + ch),
          stroke: T.viridian,
          "stroke-width": 0.85,
        });
      }
    });

    panel.clearInk();
    if (!hasK && !hasSim) {
      panel.pruneEntities([]);
      return;
    }

    const kPts = [];
    for (let i = 0; i < kStar.length; i++) {
      const v = Number(kStar[i]);
      if (kStar[i] != null && Number.isFinite(v)) {
        kPts.push({ i, x: rxAt(i), y: ryK(v), v });
      }
    }
    const simPts = [];
    for (let i = 0; i < meanSim.length; i++) {
      const v = Number(meanSim[i]);
      if (meanSim[i] != null && Number.isFinite(v)) {
        simPts.push({ i, x: rxAt(i), y: ryS(v), v });
      }
    }

    panel.appendInk("series", (slot) => {
      if (kPts.length >= 2) {
        el(slot, "path", {
          d: U.polylinePath(kPts.map((p) => [p.x, p.y])),
          fill: "none",
          stroke: T.indigo,
          "stroke-width": 2.2,
          "stroke-linecap": "round",
          "stroke-linejoin": "round",
        });
      }
      if (simPts.length >= 2) {
        el(slot, "path", {
          d: U.polylinePath(simPts.map((p) => [p.x, p.y])),
          fill: "none",
          stroke: T.viridian,
          "stroke-width": 1.9,
          "stroke-dasharray": "5 3",
          "stroke-linecap": "round",
        });
      }
      for (let i = 0; i < simPts.length; i++) {
        const p = simPts[i];
        const attrs = {
          x: U.r2(p.x - 2.7),
          y: U.r2(p.y - 2.7),
          width: 5.4,
          height: 5.4,
          fill: T.viridian,
          stroke: T.strata,
          "stroke-width": 0.9,
        };
        if (data.selectRound) {
          attrs.className = "k-hit";
          attrs.onClick = () => data.selectRound(p.i);
        }
        el(slot, "rect", attrs);
      }
    });

    const badgesByIdx = new Map();
    for (let i = 0; i < data.clusterEvents.length; i++) {
      const ev = data.clusterEvents[i];
      const idx = ev.roundIdx;
      if (!badgesByIdx.has(idx)) badgesByIdx.set(idx, []);
      badgesByIdx.get(idx).push(ev);
    }

    const activeIds = [];
    for (let j = 0; j < kPts.length; j++) {
      const p = kPts[j];
      const eid = "kpt:" + p.i;
      activeIds.push(eid);
      const evs = badgesByIdx.get(p.i) || [];
      const marks = evs.map((e) => e.mark).join(" ");
      const hasDiv = evs.some((e) => e.isDivergence);
      const allCol = evs.length > 0 && evs.every((e) => !e.isDivergence);
      const cKey = T.name + ":" + marks + ":" + (p.i === data.nowIdx ? 1 : 0);

      panel.syncEntity(eid, { x: p.x, y: p.y, contentKey: cKey }, (g) => {
        const clickAttrs = data.selectRound
          ? { className: "k-hit", onClick: () => data.selectRound(p.i) }
          : {};
        const pg = el(g, "g", clickAttrs);
        el(pg, "circle", {
          cx: 0,
          cy: 0,
          r: p.i === data.nowIdx ? 4.3 : 3.7,
          fill: T.indigo,
          stroke: T.strata,
          "stroke-width": 1.1,
        });
        if (marks) {
          const ly = p.y - 11 < cy0 + 10 ? 17 : -10;
          const mHalfW = U.approxTextWidth(marks, 9.1, true) * 0.5;
          const clampedAbsX = U.clamp(p.x, cx0 + mHalfW + 4, cx0 + cw - mHalfW - 4);
          el(
            pg,
            "text",
            {
              x: U.r2(clampedAbsX - p.x),
              y: ly,
              "text-anchor": "middle",
              fill: hasDiv ? T.terracotta : allCol ? T.viridian : T.indigo,
              "font-family": T.fontMono,
              "font-size": 9.1,
              "font-weight": 700,
            },
            marks
          );
        }
      });
    }

    panel.pruneEntities(activeIds);
  }

  function renderMarginaliaPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || preparePathsData(bundle, state);
    const w = Math.max(260, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 1120));
    const h = Math.max(150, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 262));
    const padX = cfg.inBroadsheet ? 0 : 12;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(200, w - padX * 2);
    const inflections = data.clusterEvents.slice(0, 5);

    const frameSig = ["marg", T.name, U.r2(w), U.r2(h), inflections.length].join("|");
    panel.mountFrame(frameSig, (frame) => {
      if (!inflections.length) {
        el(
          frame,
          "text",
          {
            x: U.r2(w / 2),
            y: U.r2(h / 2),
            "text-anchor": "middle",
            fill: T.inkMuted,
            "font-family": T.fontSans,
            "font-size": 11.5,
          },
          "No verbatim inflection events detected"
        );
      }
    });

    panel.clearInk();
    if (!inflections.length) {
      panel.pruneEntities([]);
      return;
    }

    const nCards = inflections.length;
    const colGap = nCards >= 4 ? 20 : 24;
    const cardW = (innerW - colGap * (nCards - 1)) / nCards;
    const cardY = padY + 4;
    const cardH = Math.max(130, h - cardY - padY);
    const activeIds = [];

    panel.appendInk("dividers", (slot) => {
      for (let i = 1; i < nCards; i++) {
        const dx = innerX + i * (cardW + colGap) - colGap / 2;
        el(slot, "line", {
          x1: U.r2(dx),
          y1: U.r2(cardY + 4),
          x2: U.r2(dx),
          y2: U.r2(cardY + cardH - 8),
          stroke: T.rule,
          "stroke-width": 0.75,
        });
      }
    });

    for (let idx = 0; idx < nCards; idx++) {
      const inf = inflections[idx];
      const x0 = innerX + idx * (cardW + colGap);
      const accent = inf.isDivergence ? T.terracotta : T.viridian;
      const eid = "marg:" + idx;
      activeIds.push(eid);

      const cKey = [
        T.name,
        inf.roundLabel,
        inf.eventType,
        inf.topic,
        U.r2(cardW),
        U.r2(cardH),
        inf.roundIdx === data.nowIdx ? 1 : 0,
      ].join("|");

      panel.syncEntity(eid, { x: x0, y: cardY, contentKey: cKey }, (g) => {
        const clickAttrs = data.selectRound
          ? { className: "k-hit", onClick: () => data.selectRound(inf.roundIdx) }
          : data.onFocusSpeaker && inf.speakerId != null
            ? {
                className: "k-hit",
                onClick: (e) => data.onFocusSpeaker(inf.speakerId, !!(e && e.shiftKey)),
              }
            : {};
        const cg = el(g, "g", clickAttrs);

        el(cg, "line", {
          x1: 0,
          y1: 0,
          x2: U.r2(cardW),
          y2: 0,
          stroke: accent,
          "stroke-width": 2.2,
        });

        const headTxt =
          inf.mark +
          "  " +
          inf.roundLabel +
          " · " +
          inf.eventType.toUpperCase() +
          " (" +
          inf.memberCount +
          ")";
        el(
          cg,
          "text",
          {
            x: 0,
            y: 17,
            fill: accent,
            "font-family": T.fontMono,
            "font-size": 8.7,
            "font-weight": 700,
            "letter-spacing": "0.05em",
          },
          U.trunc(headTxt, Math.max(14, Math.floor(cardW / 5.6)))
        );

        const topicLine = inf.shortMembers
          ? U.trunc(inf.topic, 22) + " · " + U.trunc(inf.shortMembers, 20)
          : U.trunc(inf.topic, 38);
        const topicWrapped = U.wrapText(topicLine, cardW - 2, 9.8, 2, false);
        let cursorY = 34;
        for (let li = 0; li < topicWrapped.length; li++) {
          el(
            cg,
            "text",
            {
              x: 0,
              y: U.r2(cursorY),
              fill: T.inkStrong,
              "font-family": T.fontSans,
              "font-size": 9.8,
              "font-weight": 700,
            },
            topicWrapped[li]
          );
          cursorY += 13.5;
        }

        const wedgeStr = inf.wedgeTerms.slice(0, 3).join(", ") || "—";
        const sharedStr = inf.sharedTerms.slice(0, 3).join(", ") || "—";
        cursorY += 3;
        el(
          cg,
          "text",
          {
            x: 0,
            y: U.r2(cursorY),
            fill: accent,
            "font-family": T.fontMono,
            "font-size": 8.2,
            "font-weight": 700,
          },
          U.trunc("▲ Wedge: " + wedgeStr, Math.max(14, Math.floor(cardW / 5.2)))
        );
        cursorY += 13;
        el(
          cg,
          "text",
          {
            x: 0,
            y: U.r2(cursorY),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.0,
          },
          U.trunc("● Shared: " + sharedStr, Math.max(14, Math.floor(cardW / 5.1)))
        );

        cursorY += 10;
        el(cg, "line", {
          x1: 0,
          y1: U.r2(cursorY),
          x2: U.r2(cardW * 0.45),
          y2: U.r2(cursorY),
          stroke: T.ruleSoft,
          "stroke-width": 0.9,
        });
        cursorY += 15;

        const attrY = cardH - 8;
        const quoteLead = 14.0;
        const maxLines = Math.max(1, Math.min(6, Math.floor((attrY - 14 - cursorY) / quoteLead) + 1));
        const claimRaw = String(inf.medoidClaim || "Active position recorded.")
          .replace(/^[“”"']+|[“”"']+$/g, "")
          .replace(/\s+/g, " ")
          .trim();
        const quoteLines = U.wrapText("“" + claimRaw + "”", cardW - 4, 9.8, maxLines, false);
        for (let qi = 0; qi < quoteLines.length; qi++) {
          el(
            cg,
            "text",
            {
              x: 0,
              y: U.r2(cursorY + qi * quoteLead),
              fill: T.ink,
              "font-family": T.fontSerif,
              "font-style": "italic",
              "font-size": 9.8,
            },
            quoteLines[qi]
          );
        }

        el(
          cg,
          "text",
          {
            x: U.r2(cardW),
            y: U.r2(attrY),
            "text-anchor": "end",
            fill: T.inkMuted,
            "font-family": T.fontSerif,
            "font-size": 9.2,
            "font-weight": 600,
          },
          "— " + U.trunc(inf.medoidSpeaker || "", Math.max(10, Math.floor(cardW / 6.5)))
        );
      });
    }

    panel.pruneEntities(activeIds);
  }

  function render(bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const requestedDossier = String(cfg.density || "").trim().toLowerCase() === "dossier";
    const width = Math.max(320, U.safeNum(cfg.width, 1200));
    const height = Math.max(240, U.safeNum(cfg.height, requestedDossier ? 1080 : 760));
    const isDossier = requestedDossier || height >= 940;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "paths" });

    if (T.paper && T.paper !== T.bg) {
      el(svg, "rect", {
        x: 0,
        y: 0,
        width: U.r2(width),
        height: U.r2(height),
        fill: T.paper,
      });
    }

    const data = preparePathsData(bundle, state);
    const m = width >= 960 ? 40 : 22;
    const cw = width - m * 2;
    const dispute = String(data.meta.center_of_disagreement || "").trim();
    const titleBase = String(data.meta.title || "Deliberation").trim();
    const rStartLbl = fmtRound(data.rounds[data.startIdx], data.startIdx);
    const rNowLbl = fmtRound(data.rounds[data.nowIdx], data.nowIdx);
    const subtitle = dispute
      ? "Dispute Axis: " + dispute + "  —  " + U.trunc(titleBase, 42)
      : titleBase + "  ·  " + rStartLbl + "–" + rNowLbl;

    const kTrendColor =
      data.k0 != null && data.kEnd != null
        ? data.kEnd > data.k0 + 0.25
          ? T.terracotta
          : data.kEnd < data.k0 - 0.25
            ? T.viridian
            : T.ochre
        : T.indigo;
    const kValStr =
      data.k0 != null && data.kEnd != null
        ? U.fmt(data.k0, 2) + "→" + U.fmt(data.kEnd, 2)
        : data.kEnd != null
          ? U.fmt(data.kEnd, 2)
          : "—";

    const kpis = [
      {
        label: "PC1 + PC2",
        value: data.totPct != null ? data.totPct + "%" : "—",
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "CHANNELS K*",
        value: kValStr,
        accent: kTrendColor,
        valueColor: kTrendColor,
      },
      {
        label: "PIVOTS",
        value: String(data.pivotCount),
        accent: T.ochre,
        valueColor: T.inkStrong,
      },
      {
        label: "VOICES",
        value: String(data.speakerItems.length),
        accent: T.aubergine,
        valueColor: T.inkStrong,
      },
    ];

    const metaParts = [];
    if (data.totPct != null) metaParts.push("PC1+PC2 = " + data.totPct + "% VAR");
    metaParts.push(rStartLbl + "–" + rNowLbl);

    const mastBottom = Glyphs.drawMasthead(svg, width, {
      margin: m,
      plateId: "PLATE II",
      domainTag: "DIRECTED MANIFOLD TRAJECTORIES & MARGINALIA",
      title: isDossier
        ? "Directed Opinion Paths, Drift & Verbatim Marginalia"
        : "Directed Opinion Paths & Drift",
      subtitle,
      metaRight: metaParts.join("  ·  "),
      kpis,
      kpiCellWidth: width >= 1140 ? 102 : 88,
    });

    const colophonReserve = 42;
    const topY = mastBottom + 12;
    const availBodyH = Math.max(200, height - topY - colophonReserve);

    if (!data.speakerItems.length && !data.centroidPath.length) {
      el(svg, "rect", {
        x: U.r2(m),
        y: U.r2(topY),
        width: U.r2(cw),
        height: U.r2(availBodyH),
        fill: T.strata,
        stroke: T.rule,
        "stroke-width": 0.75,
      });
      el(
        svg,
        "text",
        {
          x: U.r2(width / 2),
          y: U.r2(topY + availBodyH / 2),
          "text-anchor": "middle",
          fill: T.inkMuted,
          "font-family": T.fontSans,
          "font-size": 12.5,
        },
        "No trajectory path data available"
      );
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "PROVENANCE: Silence-aware PCA projection · High-dimensional drift ‖zᵢ(t)−z̄(t)‖ · Effective channels K*(t) (Yang et al. 2602.03794)",
        "KLENS ARCHIVAL OBSERVATORY · PLATE II"
      );
      return svg;
    }

    const colGap = 32;
    const leftW = Math.round((cw - colGap) * 0.614);
    const rightW = cw - colGap - leftW;
    const leftX = m;
    const rightX = leftX + leftW + colGap;
    const divX = leftX + leftW + colGap / 2;

    const topAreaH = isDossier ? Math.round(availBodyH * 0.665) : availBodyH;

    el(svg, "line", {
      x1: U.r2(divX),
      y1: U.r2(topY + 6),
      x2: U.r2(divX),
      y2: U.r2(topY + topAreaH - 6),
      stroke: T.rule,
      "stroke-width": 0.75,
    });

    const aNote =
      (data.pc1Pct != null ? "PC1 " + data.pc1Pct + "% · " : "") +
      (data.pc2Pct != null ? "PC2 " + data.pc2Pct + "% · " : "") +
      "◇ Start → Voice Glyph End";
    const contentTopA = Glyphs.drawSectionHeader(
      svg,
      leftX,
      topY,
      leftW,
      "A",
      "Directed Opinion Paths & Semantic Landmarks",
      aNote
    );

    const panelA = PanelEngine.createLayeredPanel(svg, {
      id: "paths-manifold",
      x: leftX,
      y: contentTopA,
      width: leftW,
      height: Math.max(180, topY + topAreaH - contentTopA),
    });
    renderManifoldPanel(panelA, bundle, state, { prepared: data, inBroadsheet: true });

    const rightGap = 14;
    const panelBH = Math.round((topAreaH - rightGap) * 0.49);
    const cTop = topY + panelBH + rightGap;
    const panelCH = topAreaH - panelBH - rightGap;

    const contentTopB = Glyphs.drawSectionHeader(
      svg,
      rightX,
      topY,
      rightW,
      "B",
      "Pull Toward vs. Drift From Consensus",
      "‖zᵢ(t) − z̄(t)‖"
    );
    const panelB = PanelEngine.createLayeredPanel(svg, {
      id: "paths-drift",
      x: rightX,
      y: contentTopB,
      width: rightW,
      height: Math.max(120, topY + panelBH - contentTopB),
    });
    renderDriftPanel(panelB, bundle, state, { prepared: data, inBroadsheet: true });

    const cNoteParts = [];
    if (data.k0 != null && data.kEnd != null) {
      cNoteParts.push("K* " + U.fmt(data.k0, 2) + "→" + U.fmt(data.kEnd, 2));
    } else if (data.kEnd != null) {
      cNoteParts.push("K* " + U.fmt(data.kEnd, 2));
    }
    if (data.kUtilPct != null) {
      cNoteParts.push(data.kUtilPct + "% of N=" + data.nActiveForK);
    }
    const contentTopC = Glyphs.drawSectionHeader(
      svg,
      rightX,
      cTop,
      rightW,
      "C",
      "Clustering vs. Divergence",
      cNoteParts.join(" · ")
    );
    const panelC = PanelEngine.createLayeredPanel(svg, {
      id: "paths-clustering",
      x: rightX,
      y: contentTopC,
      width: rightW,
      height: Math.max(120, cTop + panelCH - contentTopC),
    });
    renderClusteringPanel(panelC, bundle, state, { prepared: data, inBroadsheet: true });

    if (isDossier) {
      const dGap = 14;
      const dTop = topY + topAreaH + dGap;
      const dNote =
        data.clusterEvents.length +
        " key events  ·  Contrastive wedge concepts, shared terms & human voice excerpts";
      const contentTopD = Glyphs.drawSectionHeader(
        svg,
        leftX,
        dTop,
        cw,
        "D",
        "Verbatim Inflection Marginalia",
        dNote
      );
      const panelD = PanelEngine.createLayeredPanel(svg, {
        id: "paths-marginalia",
        x: leftX,
        y: contentTopD,
        width: cw,
        height: Math.max(130, height - colophonReserve - contentTopD),
      });
      renderMarginaliaPanel(panelD, bundle, state, { prepared: data, inBroadsheet: true });
    }

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "PROVENANCE: Silence-aware PCA projection · High-dimensional drift ‖zᵢ(t)−z̄(t)‖ · Effective channels K*(t) (Yang et al. 2602.03794)",
      "KLENS ARCHIVAL OBSERVATORY · PLATE II"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("paths", "manifold", renderManifoldPanel, {
      title: "Directed Opinion Paths & Semantic Landmarks",
      letter: "A",
      width: 700,
      height: 600,
    });
    Panels.register("paths", "drift", renderDriftPanel, {
      title: "Pull Toward vs. Drift From Consensus",
      letter: "B",
      width: 480,
      height: 320,
    });
    Panels.register("paths", "clustering", renderClusteringPanel, {
      title: "Clustering vs. Divergence",
      letter: "C",
      width: 480,
      height: 320,
    });
    Panels.register("paths", "marginalia", renderMarginaliaPanel, {
      title: "Verbatim Inflection Marginalia",
      letter: "D",
      width: 1120,
      height: 300,
    });
  }

  return {
    render,
    renderManifoldPanel,
    renderDriftPanel,
    renderClusteringPanel,
    renderMarginaliaPanel,
  };
});
