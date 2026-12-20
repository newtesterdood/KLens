(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.flow = mod;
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

  function formatRoundTag(rawVal, rIdx) {
    if (rawVal != null) {
      const s = String(rawVal).trim();
      if (s) return /^[0-9]+$/.test(s) ? "R" + s : s;
    }
    return "R" + (rIdx + 1);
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

  function resolveSpeakerRibbonColor(idx, profile, isOrtho) {
    const prof = profile || {};
    if (prof.isProcedural) return T.stone;
    const roleLow = String(prof.role || prof.triadRole || "").toLowerCase();
    if (isOrtho || prof.isOrthogonal || roleLow.includes("ortho")) return T.aubergine;
    if (roleLow.includes("contra")) return T.terracotta;
    const pal =
      Array.isArray(T.mineralPalette) && T.mineralPalette.length ? T.mineralPalette : T.palette;
    return pal[Math.abs(idx || 0) % pal.length];
  }

  function isDivergenceCluster(cl) {
    const ev = String((cl && cl.event_type) || "").toLowerCase();
    return ev.includes("diverg") || ev.includes("split") || ev.includes("fractur");
  }

  function isCollectionCluster(cl) {
    const ev = String((cl && cl.event_type) || "").toLowerCase();
    return ev.includes("collect") || ev.includes("merg") || ev.includes("converg");
  }

  function isOrthogonalCluster(cl, members, orthoSpeakerId) {
    if (cl && cl.is_orthogonal) return true;
    return orthoSpeakerId != null && members.length === 1 && members[0] === orthoSpeakerId;
  }

  function factionColors(cl, isOrtho, isProceduralOnly) {
    if (isProceduralOnly) {
      return { accent: T.stone, soft: T.stoneSoft };
    }
    if (isOrtho) {
      return { accent: T.aubergine, soft: T.aubergineSoft };
    }
    if (isDivergenceCluster(cl)) {
      const hasBadge = cl && cl.badge_id != null;
      return hasBadge
        ? { accent: T.terracotta, soft: T.terracottaSoft }
        : { accent: T.ochre, soft: T.ochreSoft };
    }
    if (isCollectionCluster(cl)) {
      return { accent: T.viridian, soft: T.viridianSoft };
    }
    return { accent: T.indigo, soft: T.indigoSoft };
  }

  function ribbonPath(x0, y0Top, y0Bot, x1, y1Top, y1Bot) {
    const midX = (x0 + x1) * 0.5;
    return (
      "M " +
      U.r2(x0) +
      " " +
      U.r2(y0Top) +
      " C " +
      U.r2(midX) +
      " " +
      U.r2(y0Top) +
      ", " +
      U.r2(midX) +
      " " +
      U.r2(y1Top) +
      ", " +
      U.r2(x1) +
      " " +
      U.r2(y1Top) +
      " L " +
      U.r2(x1) +
      " " +
      U.r2(y1Bot) +
      " C " +
      U.r2(midX) +
      " " +
      U.r2(y1Bot) +
      ", " +
      U.r2(midX) +
      " " +
      U.r2(y0Bot) +
      ", " +
      U.r2(x0) +
      " " +
      U.r2(y0Bot) +
      " Z"
    );
  }

  function measurePx(str, fontSize, isMono, bold, isSerif) {
    const mult = isSerif ? 1.13 : bold ? 1.07 : 1.04;
    return U.approxTextWidth(str, fontSize, isMono) * mult;
  }

  function fitLinePx(str, maxPx, fontSize, isMono, bold, isSerif) {
    const clean = String(str == null ? "" : str).replace(/\s+/g, " ").trim();
    if (!clean || maxPx <= 6) return "";
    if (measurePx(clean, fontSize, isMono, bold, isSerif) <= maxPx) return clean;
    const ellW = measurePx("…", fontSize, isMono, bold, isSerif);
    const budget = Math.max(2, maxPx - ellW);
    let lo = 0;
    let hi = clean.length;
    while (lo < hi) {
      const mid = (lo + hi + 1) >> 1;
      if (measurePx(clean.slice(0, mid), fontSize, isMono, bold, isSerif) <= budget) lo = mid;
      else hi = mid - 1;
    }
    const cut = clean.slice(0, Math.max(1, lo)).trimEnd();
    return cut + "…";
  }

  function wrapQuoteLines(claim, attrName, maxPx, maxLines, fontSize) {
    if (!claim || maxLines <= 0 || maxPx <= 18) return [];
    const suffix = attrName ? "” (" + attrName + ")" : "”";
    const words = claim.split(/\s+/).filter(Boolean);
    if (!words.length) return [];

    const lines = [];
    let wIdx = 0;
    for (let li = 0; li < maxLines && wIdx < words.length; li++) {
      const isFirst = li === 0;
      const isLast = li === maxLines - 1;
      const prefix = isFirst ? "“" : "";

      if (isLast) {
        const rest = prefix + words.slice(wIdx).join(" ");
        const full = rest + suffix;
        if (measurePx(full, fontSize, false, false, true) <= maxPx) {
          lines.push(full);
          wIdx = words.length;
        } else {
          const suffixW = measurePx("…" + suffix, fontSize, false, false, true);
          const avail = maxPx - suffixW;
          if (avail > 10) {
            const clipped = fitLinePx(
              rest,
              avail + measurePx("…", fontSize, false, false, true),
              fontSize,
              false,
              false,
              true
            );
            let stem = clipped.endsWith("…") ? clipped.slice(0, -1) : clipped;
            const lastSp = stem.lastIndexOf(" ");
            if (lastSp > 2 && lastSp >= stem.length * 0.62) {
              stem = stem.slice(0, lastSp).replace(/[,;:\-—\s]+$/, "");
            } else {
              stem = stem.replace(/[,;:\-—\s]+$/, "");
            }
            lines.push((stem || clipped.replace(/…$/, "")) + "…" + suffix);
          } else {
            lines.push(fitLinePx(prefix + words[wIdx] + suffix, maxPx, fontSize, false, false, true));
          }
          wIdx = words.length;
        }
        break;
      }

      let cur = prefix + words[wIdx];
      if (measurePx(cur, fontSize, false, false, true) > maxPx) {
        lines.push(fitLinePx(cur, maxPx, fontSize, false, false, true));
        wIdx++;
        continue;
      }
      wIdx++;
      while (wIdx < words.length) {
        const cand = cur + " " + words[wIdx];
        const remainingAfter = wIdx + 1 < words.length;
        const testStr = remainingAfter ? cand : cand + suffix;
        if (measurePx(testStr, fontSize, false, false, true) <= maxPx) {
          cur = cand;
          wIdx++;
        } else {
          break;
        }
      }
      if (wIdx >= words.length) {
        lines.push(cur + suffix);
        break;
      }
      lines.push(cur);
    }
    return lines;
  }

  function cleanClaim(raw) {
    return String(raw == null ? "" : raw)
      .replace(/\*\*([^*]+)\*\*/g, "$1")
      .replace(/__([^_]+)__/g, "$1")
      .replace(/\s+/g, " ")
      .trim();
  }

  function resolveShortSpeaker(rawName, rawId, speakerMap, speakersByName) {
    if (rawId != null && Number.isFinite(Number(rawId))) {
      const sp = speakerMap.get(Number(rawId));
      if (sp) return U.speakerName(sp, 10);
    }
    if (rawName) {
      const key = String(rawName).trim().toLowerCase();
      const matched = speakersByName.get(key);
      if (matched) return U.speakerName(matched, 10);
      return U.trunc(rawName, 10);
    }
    return "";
  }

  function extractMembers(cl) {
    const src = Array.isArray(cl && cl.speaker_ids)
      ? cl.speaker_ids
      : Array.isArray(cl && cl.members)
        ? cl.members
        : [];
    return src.map(Number).filter((n) => Number.isFinite(n));
  }

  function resolveShortMembers(cl, members, speakerMap) {
    if (cl && typeof cl.short_members === "string" && cl.short_members.trim()) {
      return cl.short_members.trim();
    }
    if (Array.isArray(cl && cl.member_names) && cl.member_names.length) {
      return cl.member_names.map((n) => U.trunc(n, 10)).join(", ");
    }
    return members
      .map((sid) => {
        const sp = speakerMap.get(sid);
        return sp ? U.speakerName(sp, 10) : "S" + sid;
      })
      .join(", ");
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
        ctx.text(U.trunc(message || "No coalition data available", 76), {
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

  function buildFlowContext(bundle, state) {
    const meta = (bundle && bundle.meta) || {};
    const fData = (bundle && bundle.lenses && bundle.lenses.flow) || {};
    const columns = Array.isArray(fData.columns) ? fData.columns : [];
    const transitions = Array.isArray(fData.transitions) ? fData.transitions : [];
    const inflections = Array.isArray(fData.inflections) ? fData.inflections : [];
    const roundsMeta = Array.isArray(bundle && bundle.rounds) ? bundle.rounds : [];
    const speakers = Array.isArray(bundle && bundle.speakers) ? bundle.speakers : [];
    const profileMap =
      Glyphs && typeof Glyphs.buildSpeakerProfileMap === "function"
        ? Glyphs.buildSpeakerProfileMap(bundle)
        : new Map();

    let orthoSpeakerId =
      fData.orthogonal_speaker_id != null && Number.isFinite(Number(fData.orthogonal_speaker_id))
        ? Number(fData.orthogonal_speaker_id)
        : null;
    if (orthoSpeakerId == null) {
      for (let ci = 0; ci < columns.length && orthoSpeakerId == null; ci++) {
        const cls = Array.isArray(columns[ci] && columns[ci].clusters) ? columns[ci].clusters : [];
        for (let k = 0; k < cls.length; k++) {
          const m = extractMembers(cls[k]);
          if (cls[k] && cls[k].is_orthogonal && m.length === 1) {
            orthoSpeakerId = m[0];
            break;
          }
        }
      }
    }

    const speakerMap = new Map();
    const speakersByName = new Map();
    speakers.forEach((s, idx) => {
      const sid = Number(s.id);
      const prof = profileMap.get(sid) || {};
      const isOrtho = (orthoSpeakerId != null && sid === orthoSpeakerId) || Boolean(prof.isOrthogonal);
      const color = resolveSpeakerRibbonColor(idx, prof, isOrtho);
      const entry = Object.assign(
        {
          _idx: idx,
          _sid: sid,
          _isOrtho: isOrtho,
          _isProcedural: Boolean(prof.isProcedural),
          _role: prof.isProcedural ? "Procedural" : isOrtho ? "Orthogonal" : prof.role || "Consensus",
          _profile: prof,
          _color: color,
        },
        s
      );
      speakerMap.set(sid, entry);
      if (s.name) speakersByName.set(String(s.name).trim().toLowerCase(), entry);
      if (s.short_name) speakersByName.set(String(s.short_name).trim().toLowerCase(), entry);
    });

    const st = state || {};
    const focusSet = U.normalizeFocus(st.focus != null ? st.focus : st.focusSpeakerIds);
    const time = U.resolveTime(bundle, st);
    const nowColIdx = columns.length
      ? st.roundIdx != null && Number.isFinite(Number(st.roundIdx))
        ? U.clamp(Math.round(Number(st.roundIdx)), 0, columns.length - 1)
        : U.clamp(time.nowIdx, 0, columns.length - 1)
      : 0;

    const selectRoundCb =
      typeof st.onSeekRound === "function"
        ? st.onSeekRound
        : typeof st.onSelectRound === "function"
          ? st.onSelectRound
          : null;
    const focusSpeakerCb = typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null;

    const pivotColIndices = [];
    const pivotSet = new Set();
    const migrationsByRound = new Map();
    let totalMigrations = 0;
    roundsMeta.forEach((r, idx) => {
      if (r && r.is_pivot) {
        pivotSet.add(idx);
        if (idx < columns.length) pivotColIndices.push(idx);
      }
      const migs = Array.isArray(r && r.agent_migrations) ? r.agent_migrations.filter(Boolean) : [];
      if (migs.length) {
        migrationsByRound.set(idx, migs);
        totalMigrations += migs.length;
      }
    });

    const rawK = Array.isArray(fData.k_star_series) ? fData.k_star_series : [];
    const rawSim = Array.isArray(fData.mean_sim_series) ? fData.mean_sim_series : [];
    const kByRound = new Map();
    const simByRound = new Map();
    const badgesByRound = new Map();

    columns.forEach((col, ci) => {
      const rIdx = col && col.round_index != null ? Number(col.round_index) : ci;
      let kv = ci < rawK.length ? Number(rawK[ci]) : NaN;
      if (!Number.isFinite(kv) && rIdx >= 0 && rIdx < roundsMeta.length && roundsMeta[rIdx]) {
        const rm = roundsMeta[rIdx];
        const fallbackK = rm.k_star != null ? rm.k_star : rm.effective_channels;
        if (fallbackK != null && Number.isFinite(Number(fallbackK))) kv = Number(fallbackK);
      }
      if (Number.isFinite(kv)) kByRound.set(rIdx, kv);

      const sv = ci < rawSim.length ? Number(rawSim[ci]) : NaN;
      if (Number.isFinite(sv)) simByRound.set(rIdx, sv);

      const cls = Array.isArray(col && col.clusters) ? col.clusters : [];
      const bSet = new Set();
      cls.forEach((cl) => {
        if (cl && cl.badge_id != null && Number.isFinite(Number(cl.badge_id))) {
          bSet.add("#" + Number(cl.badge_id));
        }
      });
      if (bSet.size) badgesByRound.set(rIdx, Array.from(bSet));
    });

    inflections.forEach((ev) => {
      if (!ev || ev.badge_id == null) return;
      const rIdx =
        ev.round_idx != null
          ? Number(ev.round_idx)
          : ev.round_index != null
            ? Number(ev.round_index)
            : -1;
      if (!Number.isFinite(rIdx) || rIdx < 0) return;
      const list = badgesByRound.get(rIdx) || [];
      const tag = "#" + Number(ev.badge_id);
      if (list.indexOf(tag) === -1) list.push(tag);
      badgesByRound.set(rIdx, list);
    });

    let maxFactions = 0;
    let divergenceEvents = 0;
    let collectionEvents = 0;
    columns.forEach((col) => {
      const cls = Array.isArray(col && col.clusters) ? col.clusters : [];
      if (cls.length > maxFactions) maxFactions = cls.length;
      cls.forEach((cl) => {
        if (isDivergenceCluster(cl)) divergenceEvents++;
        else if (isCollectionCluster(cl)) collectionEvents++;
      });
    });

    let kStart = null;
    let kEnd = null;
    let lastActiveCount = speakers.length;
    for (let i = 0; i < columns.length; i++) {
      const rIdx = columns[i] && columns[i].round_index != null ? Number(columns[i].round_index) : i;
      if (kByRound.has(rIdx)) {
        if (kStart == null) kStart = kByRound.get(rIdx);
        kEnd = kByRound.get(rIdx);
      }
      if (roundsMeta[rIdx] && roundsMeta[rIdx].active_count != null) {
        lastActiveCount = Math.max(1, Number(roundsMeta[rIdx].active_count));
      }
    }
    const nActiveRef = Math.max(1, lastActiveCount || speakers.length || 1);
    const backboneLabel = resolveBackboneLabel(meta);

    return {
      meta,
      fData,
      columns,
      transitions,
      roundsMeta,
      speakers,
      speakerMap,
      speakersByName,
      orthoSpeakerId,
      focusSet,
      nowColIdx,
      selectRoundCb,
      focusSpeakerCb,
      pivotColIndices,
      pivotSet,
      migrationsByRound,
      totalMigrations,
      kByRound,
      simByRound,
      badgesByRound,
      maxFactions,
      divergenceEvents,
      collectionEvents,
      kStart,
      kEnd,
      nActiveRef,
      backboneLabel,
    };
  }

  function pickDisplayedCols(fc, maxCols) {
    const mustInclude = [0, fc.nowColIdx, Math.max(0, fc.columns.length - 1)].concat(
      fc.pivotColIndices
    );
    const displayIndices = U.sampleIndices(fc.columns.length, maxCols, mustInclude);
    return displayIndices.map((ci) => ({ colIdx: ci, col: fc.columns[ci] }));
  }

  function computeSharedPlotMetrics(panelW, displayedCols) {
    const nDisp = displayedCols.length;
    const plotLeft = 64;
    const plotRight = Math.max(plotLeft + 140, panelW - 64);
    const plotW = Math.max(140, plotRight - plotLeft);
    const edgePad = nDisp <= 3 ? Math.min(115, plotW * 0.16) : nDisp <= 5 ? 54 : 26;
    const xLeft = plotLeft + edgePad;
    const xRight = plotRight - edgePad;
    const colStep = nDisp > 1 ? (xRight - xLeft) / (nDisp - 1) : 0;
    const maxSafeW = Math.max(44, (xLeft - 10) * 2);
    const blockW =
      nDisp === 1
        ? Math.min(210, plotW * 0.42)
        : Math.min(
            152,
            maxSafeW,
            Math.max(44, Math.floor(colStep * (nDisp <= 7 ? 0.72 : 0.67)))
          );
    const colCenterX = displayedCols.map((_, di) =>
      nDisp === 1 ? plotLeft + plotW * 0.5 : xLeft + di * colStep
    );
    return { plotLeft, plotRight, plotW, colStep, blockW, colCenterX };
  }

  function computeDossierLayouts(displayedCols, colCenterX, blockW, flowTop, flowH, fc) {
    let maxPop = 1;
    displayedCols.forEach((d) => {
      const cls = Array.isArray(d.col && d.col.clusters) ? d.col.clusters : [];
      const sumM = cls.reduce((acc, c) => acc + Math.max(1, extractMembers(c).length), 0);
      if (sumM > maxPop) maxPop = sumM;
    });

    return displayedCols.map((d, di) => {
      const col = d.col || {};
      const rIdx = col.round_index != null ? Number(col.round_index) : d.colIdx;
      const cls = (Array.isArray(col.clusters) ? col.clusters : []).slice();
      const cx = colCenterX[di];
      const bx = cx - blockW / 2;

      const blockGap = cls.length >= 6 ? 7 : cls.length >= 4 ? 10 : 13;
      const totalGap = Math.max(0, cls.length - 1) * blockGap;
      const availH = Math.max(60, flowH - totalGap);
      const colPop = cls.reduce((acc, c) => acc + Math.max(1, extractMembers(c).length), 0) || 1;

      const minBoxH = cls.length <= 5 ? 46 : cls.length <= 8 ? 32 : 22;
      const capTotalBoxesH = Math.min(
        availH,
        Math.max(cls.length * 100, cls.length * 140 + maxPop * 22)
      );
      const effPop = Math.max(colPop, Math.min(maxPop, colPop * 1.45));
      const scaleH = capTotalBoxesH / effPop;

      const rawHeights = cls.map((c) => {
        const mCnt = Math.max(1, extractMembers(c).length);
        return Math.max(minBoxH, mCnt * scaleH);
      });

      let heights = rawHeights.slice();
      const sumRaw = heights.reduce((a, b) => a + b, 0);
      if (sumRaw > availH) {
        const minSum = cls.length * minBoxH;
        if (minSum < availH) {
          const excess = heights.map((hh) => Math.max(0, hh - minBoxH));
          const sumExcess = excess.reduce((a, b) => a + b, 0) || 1;
          const availExcess = availH - minSum;
          heights = excess.map((e) => minBoxH + (e / sumExcess) * availExcess);
        } else {
          const factor = availH / sumRaw;
          heights = heights.map((hh) => hh * factor);
        }
      }

      const usedH = heights.reduce((a, b) => a + b, 0) + totalGap;
      let curY = flowTop + (flowH - usedH) / 2;

      const blocks = new Map();
      const speakerSlots = new Map();
      const blockList = cls.map((cl, ci) => {
        const bh = heights[ci];
        const members = extractMembers(cl).slice().sort((a, b) => a - b);
        const isOrtho = isOrthogonalCluster(cl, members, fc.orthoSpeakerId);
        const isProcOnly =
          members.length === 1 &&
          fc.speakerMap.has(members[0]) &&
          fc.speakerMap.get(members[0])._isProcedural;
        const hasFocus = members.some((m) => fc.focusSet.has(m));
        const cid =
          cl && cl.cluster_id != null
            ? String(cl.cluster_id)
            : cl && cl.id != null
              ? String(cl.id)
              : String(ci);
        const fCols = factionColors(cl, isOrtho, isProcOnly);

        const slotInset = Math.min(4, bh * 0.08);
        const usableSlotH = Math.max(4, bh - slotInset * 2);
        const perSpkH = usableSlotH / Math.max(1, members.length);
        const strandGap = members.length > 1 ? Math.min(1.4, perSpkH * 0.1) : 0;

        members.forEach((sid, mi) => {
          const sTop = curY + slotInset + mi * perSpkH + strandGap * 0.5;
          const sBot = Math.max(
            sTop + 1.5,
            curY + slotInset + (mi + 1) * perSpkH - strandGap * 0.5
          );
          speakerSlots.set(sid, { y0: sTop, y1: sBot, blockId: cid });
        });

        const b = {
          id: cid,
          cl,
          idx: ci,
          x: bx,
          y: curY,
          w: blockW,
          h: bh,
          accent: fCols.accent,
          softFill: fCols.soft,
          isOrtho,
          isProcOnly,
          members,
          memberSet: new Set(members),
          hasFocus,
        };
        curY += bh + blockGap;
        blocks.set(cid, b);
        return b;
      });

      return {
        di,
        colIdx: d.colIdx,
        roundIdx: rIdx,
        roundTag: formatRoundTag(col.round_id, rIdx),
        kStar: fc.kByRound.has(rIdx) ? fc.kByRound.get(rIdx) : null,
        meanSim: fc.simByRound.has(rIdx) ? fc.simByRound.get(rIdx) : null,
        isPivot: fc.pivotSet.has(rIdx),
        isNow: d.colIdx === fc.nowColIdx || rIdx === fc.nowColIdx,
        migrations: fc.migrationsByRound.get(rIdx) || [],
        cx,
        x: bx,
        w: blockW,
        blocks,
        blockList,
        speakerSlots,
      };
    });
  }

  function drawPerSpeakerRibbons(layer, ctx, colLayouts, fc, isPaper) {
    const dimLayer = ctx.el("g", {});
    const mainLayer = ctx.el("g", {});
    const orthoLayer = ctx.el("g", {});
    const focusLayer = ctx.el("g", {});

    const baseFillOp = isPaper ? 0.27 : 0.34;
    const orthoFillOp = isPaper ? 0.4 : 0.46;
    const focusFillOp = 0.62;

    for (let i = 0; i < colLayouts.length - 1; i++) {
      const leftCol = colLayouts[i];
      const rightCol = colLayouts[i + 1];
      const x0 = leftCol.x + leftCol.w;
      const x1 = rightCol.x;

      leftCol.speakerSlots.forEach((slotL, sid) => {
        const slotR = rightCol.speakerSlots.get(sid);
        if (!slotR) return;

        const sp = fc.speakerMap.get(sid);
        const isOrtho = Boolean(sp && sp._isOrtho);
        const isProc = Boolean(sp && sp._isProcedural);
        const col = sp ? sp._color : resolveSpeakerRibbonColor(sid, null, isOrtho);
        const focused = fc.focusSet.has(sid);
        const dimmed = fc.focusSet.size > 0 && !focused;

        const dPath = ribbonPath(x0, slotL.y0, slotL.y1, x1, slotR.y0, slotR.y1);
        const clickAttrs = fc.focusSpeakerCb
          ? {
              className: "k-hit",
              onClick: (e) => {
                if (e && typeof e.stopPropagation === "function") e.stopPropagation();
                fc.focusSpeakerCb(sid, !!(e && e.shiftKey));
              },
            }
          : {};

        const fillOp = dimmed
          ? 0.05
          : focused
            ? focusFillOp
            : isProc
              ? 0.16
              : isOrtho
                ? orthoFillOp
                : baseFillOp;
        const strokeOp = dimmed ? 0.08 : focused ? 0.94 : isProc ? 0.35 : isOrtho ? 0.78 : 0.5;
        const strokeW = dimmed ? 0.45 : focused ? 1.65 : isOrtho ? 1.05 : 0.7;

        const node = ctx.el(
          "path",
          Object.assign(
            {
              d: dPath,
              fill: col,
              "fill-opacity": fillOp,
              stroke: col,
              "stroke-opacity": strokeOp,
              "stroke-width": strokeW,
            },
            clickAttrs
          )
        );

        if (dimmed) dimLayer.add(node);
        else if (focused) focusLayer.add(node);
        else if (isOrtho) orthoLayer.add(node);
        else mainLayer.add(node);
      });
    }

    Svg.appendChild(layer, dimLayer);
    Svg.appendChild(layer, mainLayer);
    Svg.appendChild(layer, orthoLayer);
    Svg.appendChild(layer, focusLayer);
  }

  function drawDossierFactionBox(ctx, b, colL, fc, isPaper) {
    const cl = b.cl || {};
    const dimmed = fc.focusSet.size > 0 && !b.hasFocus;
    const accent = b.accent;
    const fillCol = b.softFill || U.blendHex(T.strata, accent, isPaper ? 0.09 : 0.16);
    const headCol = isPaper ? U.blendHex(accent, T.inkStrong, 0.25) : accent;
    const wedgeCol = isPaper ? U.blendHex(accent, T.inkStrong, 0.18) : accent;

    const clickAttrs = fc.selectRoundCb
      ? { className: "k-hit", onClick: () => fc.selectRoundCb(colL.roundIdx) }
      : fc.focusSpeakerCb && b.members.length
        ? {
            className: "k-hit",
            onClick: (e) => fc.focusSpeakerCb(b.members[0], !!(e && e.shiftKey)),
          }
        : {};

    const kids = [
      ctx.el("rect", {
        x: U.r2(b.x),
        y: U.r2(b.y),
        width: U.r2(b.w),
        height: U.r2(b.h),
        fill: fillCol,
        "fill-opacity": dimmed ? 0.42 : 0.96,
        stroke: b.hasFocus ? T.inkStrong : accent,
        "stroke-opacity": dimmed ? 0.3 : cl.badge_id != null ? 0.95 : 0.72,
        "stroke-width": b.hasFocus ? 1.7 : cl.badge_id != null ? 1.45 : 0.85,
      }),
      ctx.el("rect", {
        x: U.r2(b.x),
        y: U.r2(b.y),
        width: 2.6,
        height: U.r2(b.h),
        fill: accent,
        "fill-opacity": dimmed ? 0.35 : 0.92,
      }),
    ];

    const innerW = Math.max(14, b.w - 11);
    const wide = b.w >= 104;
    const med = b.w >= 74;
    const hasBadge = cl.badge_id != null;
    const fsHead = wide ? (hasBadge && b.w < 126 ? 7.2 : 7.8) : med ? 7.0 : 6.5;
    const fsMem = wide ? 7.9 : med ? 7.1 : 6.5;
    const fsTerm = wide ? 7.5 : med ? 6.8 : 6.2;
    const fsQuote = wide ? 7.4 : med ? 6.8 : 6.2;

    const evRaw = String(cl.event_type || (b.isOrtho ? "Divergence" : "Collection")).toUpperCase();
    const evTag =
      b.w < 74
        ? evRaw.startsWith("DIV")
          ? "DIV"
          : evRaw.startsWith("COL")
            ? "COL"
            : evRaw.slice(0, 4)
        : evRaw;
    const badgePrefix = cl.badge_id != null ? "[#" + cl.badge_id + "] " : "";
    const sizeNum = cl.size != null ? Number(cl.size) : b.members.length;
    const line1Text = fitLinePx(badgePrefix + evTag + " (" + sizeNum + ")", innerW, fsHead, true, true, false);

    const membersStr = resolveShortMembers(cl, b.members, fc.speakerMap);
    const line2Text = fitLinePx(membersStr, innerW, fsMem, false, true, false);

    const wedgeArr = Array.isArray(cl.wedge_terms) ? cl.wedge_terms.filter(Boolean) : [];
    const wedgeRaw = wedgeArr.length
      ? wedgeArr.slice(0, 2).join(", ")
      : String(cl.topic || cl.label || "").trim();
    const line3Text = wedgeRaw ? fitLinePx("▲ " + wedgeRaw, innerW, fsTerm, false, false, false) : "";

    const sharedArr = Array.isArray(cl.shared_terms) ? cl.shared_terms.filter(Boolean) : [];
    const sharedRaw = sharedArr.length ? sharedArr.slice(0, 2).join(", ") : "";
    const line4Text = sharedRaw ? fitLinePx("● " + sharedRaw, innerW, fsTerm, false, false, false) : "";

    const claimText = cleanClaim(cl.medoid_claim);
    const medSpk = resolveShortSpeaker(
      cl.medoid_speaker,
      cl.medoid_speaker_id,
      fc.speakerMap,
      fc.speakersByName
    );

    const rows = [];
    const availInnerH = Math.max(10, b.h - 10);
    let usedH = 0;

    function pushRow(text, fs, weight, fill, gapBefore, clsName, italic) {
      if (!text) return false;
      const step = fs + 2.8;
      const need = step + (gapBefore || 0);
      if (rows.length > 0 && usedH + need > availInnerH) return false;
      rows.push({
        text,
        fs,
        weight,
        fill,
        step,
        gapBefore: gapBefore || 0,
        clsName: clsName || "k-sans",
        italic: !!italic,
      });
      usedH += need;
      return true;
    }

    if (b.h >= 20) {
      pushRow(line1Text, fsHead, "700", headCol, 0, "k-mono", false);
    }
    if (b.h >= 34 && line2Text) {
      pushRow(line2Text, fsMem, "600", T.inkStrong, 0.5, "k-sans", false);
    }
    if (b.h >= 56 && line3Text) {
      pushRow(line3Text, fsTerm, "600", wedgeCol, 1.5, "k-sans", false);
    }
    if (b.h >= 74 && line4Text) {
      pushRow(line4Text, fsTerm, "500", T.inkMuted, 0.5, "k-sans", false);
    }
    if (b.h >= 96 && claimText) {
      const remH = availInnerH - usedH - 2.5;
      const qStep = fsQuote + 2.6;
      const capLines = b.h >= 210 ? 4 : b.h >= 150 ? 3 : 2;
      const maxQLines = Math.min(capLines, Math.floor(remH / qStep));
      if (maxQLines >= 1) {
        const qLines = wrapQuoteLines(claimText, medSpk, innerW, maxQLines, fsQuote);
        qLines.forEach((ql, qi) => {
          pushRow(ql, fsQuote, "400", T.ink, qi === 0 ? 2.5 : 0, "k-serif", true);
        });
      }
    }

    const cx = b.x + 1.5 + b.w / 2;
    let curY = b.y + (b.h - usedH) / 2;
    rows.forEach((row) => {
      curY += row.gapBefore;
      const midY = curY + row.step * 0.5;
      kids.push(
        ctx.text(row.text, {
          x: U.r2(cx),
          y: U.r2(midY),
          dy: "0.35em",
          "text-anchor": "middle",
          className: row.clsName,
          "font-size": row.fs,
          "font-weight": row.weight,
          "font-style": row.italic ? "italic" : null,
          fill: row.fill,
          opacity: dimmed ? 0.4 : 0.98,
        })
      );
      curY += row.step;
    });

    return ctx.el("g", clickAttrs, kids);
  }

  function drawSpeakerLegendStrip(layer, ctx, fc, centerX, y, maxW) {
    const allSpeakers = fc.speakers;
    if (!allSpeakers.length) return;

    const maxShown = 10;
    let shown = allSpeakers.slice();
    let hiddenCount = 0;
    if (shown.length > maxShown) {
      const prioritized = [];
      const rest = [];
      shown.forEach((s) => {
        const sid = Number(s.id);
        const sp = fc.speakerMap.get(sid);
        if (fc.focusSet.has(sid) || (sp && (sp._isOrtho || sp._isProcedural))) prioritized.push(s);
        else rest.push(s);
      });
      shown = prioritized.concat(rest).slice(0, maxShown);
      hiddenCount = Math.max(0, allSpeakers.length - shown.length);
    }

    const fs = 9.1;
    const itemGap = 14;
    const glyphSpan = 14;
    const swatchW = 10;
    const items = shown.map((s) => {
      const sid = Number(s.id);
      const sp = fc.speakerMap.get(sid) || {};
      const focused = fc.focusSet.has(sid);
      const dimmed = fc.focusSet.size > 0 && !focused;
      const nameStr = U.speakerName(sp || s, 12);
      const w = glyphSpan + swatchW + 7 + measurePx(nameStr, fs, false, focused, false) + (focused ? 8 : 0);
      return {
        sid,
        sp,
        color: sp._color || T.indigo,
        role: sp._role || "Consensus",
        isProcedural: Boolean(sp._isProcedural),
        label: nameStr,
        focused,
        dimmed,
        w,
      };
    });

    const moreStr = hiddenCount > 0 ? "+" + hiddenCount + " more" : "";
    const moreW = moreStr ? measurePx(moreStr, 8.6, true, false, false) + 6 : 0;

    let totalW =
      items.reduce((acc, it) => acc + it.w, 0) +
      Math.max(0, items.length - 1) * itemGap +
      (moreW ? itemGap + moreW : 0);

    while (totalW > maxW && items.length > 2) {
      items.pop();
      hiddenCount++;
      const mStr = "+" + hiddenCount + " more";
      const mW = measurePx(mStr, 8.6, true, false, false) + 6;
      totalW =
        items.reduce((acc, it) => acc + it.w, 0) +
        Math.max(0, items.length - 1) * itemGap +
        itemGap +
        mW;
    }

    let curX = centerX - totalW / 2;
    const g = ctx.el("g", { className: "k-flow-legend" });

    items.forEach((it) => {
      const clickAttrs = fc.focusSpeakerCb
        ? {
            className: "k-hit",
            onClick: (e) => {
              if (e && typeof e.stopPropagation === "function") e.stopPropagation();
              fc.focusSpeakerCb(it.sid, !!(e && e.shiftKey));
            },
          }
        : {};
      const itemG = ctx.el("g", Object.assign({ opacity: it.dimmed ? 0.35 : 1 }, clickAttrs));
      if (it.focused) {
        Svg.appendChild(
          itemG,
          ctx.el("line", {
            x1: U.r2(curX - 2),
            y1: U.r2(y + 9),
            x2: U.r2(curX + it.w - 4),
            y2: U.r2(y + 9),
            stroke: it.color,
            "stroke-width": 1.6,
          })
        );
      }

      if (Glyphs && typeof Glyphs.drawVoiceGlyph === "function") {
        Glyphs.drawVoiceGlyph(itemG, {
          cx: curX + 5.5,
          cy: y,
          role: it.role,
          isProcedural: it.isProcedural,
          active: true,
          baseRadius: 3.3,
          color: it.color,
          showArc: false,
          showAura: false,
        });
      } else {
        Svg.appendChild(
          itemG,
          ctx.el("circle", { cx: U.r2(curX + 5.5), cy: U.r2(y), r: 3.2, fill: it.color })
        );
      }

      Svg.appendChild(
        itemG,
        ctx.el("rect", {
          x: U.r2(curX + glyphSpan),
          y: U.r2(y - 2.0),
          width: swatchW,
          height: 4,
          fill: it.color,
          "fill-opacity": 0.72,
        })
      );
      Svg.appendChild(
        itemG,
        ctx.text(it.label, {
          x: U.r2(curX + glyphSpan + swatchW + 5),
          y: U.r2(y),
          dy: "0.35em",
          className: "k-sans",
          "font-size": fs,
          "font-weight": it.focused ? "700" : "500",
          fill: it.focused ? T.inkStrong : T.ink,
        })
      );
      Svg.appendChild(g, itemG);
      curX += it.w + itemGap;
    });

    if (hiddenCount > 0) {
      Svg.appendChild(
        g,
        ctx.text("+" + hiddenCount + " more", {
          x: U.r2(curX),
          y: U.r2(y),
          dy: "0.35em",
          className: "k-mono",
          "font-size": 8.6,
          fill: T.inkFaint,
        })
      );
    }

    Svg.appendChild(layer, g);
  }

  function renderAlluvialPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const isPaper = T.name === "paper";
    const isCompact = Boolean(cfg.isCompact);
    const w = panel.rect.width;
    const h = panel.rect.height;
    const fc = cfg.fc || buildFlowContext(bundle, state);
    const displayedCols = cfg.displayedCols || pickDisplayedCols(fc, isCompact ? 14 : 12);

    if (!displayedCols.length) {
      panel.mountFrame("alluvial-empty:" + U.r2(w) + "x" + U.r2(h), (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No coalition flow columns available");
      });
      return { colLayouts: [], metrics: null };
    }

    const nDisp = displayedCols.length;
    const metrics = isCompact
      ? (function () {
          const chartX = 36;
          const chartW = Math.max(140, w - 72);
          const nodeW = nDisp <= 6 ? 38 : nDisp <= 10 ? 30 : 22;
          const colStep = nDisp > 1 ? (chartW - nodeW) / (nDisp - 1) : 0;
          const colCenterX = displayedCols.map((_, di) =>
            nDisp === 1 ? chartX + chartW * 0.5 : chartX + nodeW * 0.5 + di * colStep
          );
          return { plotLeft: chartX, plotRight: chartX + chartW, plotW: chartW, colStep, blockW: nodeW, colCenterX };
        })()
      : computeSharedPlotMetrics(w, displayedCols);

    const anyMigrations = displayedCols.some((d) => {
      const rIdx = d.col && d.col.round_index != null ? Number(d.col.round_index) : d.colIdx;
      return (fc.migrationsByRound.get(rIdx) || []).length > 0;
    });

    const legendStripH = 28;
    const headerRowY = 16;
    const migRowY = 31;
    const flowTop = isCompact ? (anyMigrations ? 68 : 54) : anyMigrations ? 44 : 34;
    const flowBot = h - legendStripH - (isCompact ? 22 : 10);
    const flowH = Math.max(100, flowBot - flowTop);

    const colLayouts = computeDossierLayouts(
      displayedCols,
      metrics.colCenterX,
      metrics.blockW,
      flowTop,
      flowH,
      fc
    );

    panel.mountFrame("alluvial-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: 12,
          y1: U.r2(h - legendStripH),
          x2: U.r2(w - 12),
          y2: U.r2(h - legendStripH),
          stroke: T.ruleSoft,
          "stroke-width": 0.7,
        })
      );
    });

    panel.clearInk();
    panel.appendInk("alluvial-ribbons", (ink) => {
      colLayouts.forEach((colL) => {
        if (colL.isNow) {
          Svg.appendChild(
            ink,
            ctx.el("line", {
              x1: U.r2(colL.cx),
              y1: U.r2(headerRowY + 10),
              x2: U.r2(colL.cx),
              y2: U.r2(flowBot + 4),
              stroke: T.indigo,
              "stroke-opacity": 0.3,
              "stroke-dasharray": "4 3",
              "stroke-width": 1.0,
            })
          );
        }
      });
      drawPerSpeakerRibbons(ink, ctx, colLayouts, fc, isPaper);
    });

    const activeIds = [];
    const topicLabels = [];

    colLayouts.forEach((colL) => {
      const cid = "col:" + colL.di;
      activeIds.push(cid);
      panel.syncEntity(cid, { x: 0, y: 0, contentKey: T.name + ":" + colL.roundIdx + ":" + fc.focusSet.size }, (g) => {
        const kStr = colL.kStar != null ? U.fmt(colL.kStar, 2) : null;
        const hdrFs = isCompact ? 8.8 : nDisp <= 7 ? 8.8 : nDisp <= 10 ? 8.0 : 7.4;
        let hdrLabel = colL.roundTag;
        if (!isCompact && kStr) {
          if (nDisp <= 8) hdrLabel = colL.roundTag + " (K*=" + kStr + ")";
          else if (nDisp <= 11) hdrLabel = colL.roundTag + "·" + kStr;
        }
        const maxHdrW = nDisp > 1 ? Math.max(38, metrics.colStep - 6) : 160;
        const hdrText = fitLinePx(hdrLabel, maxHdrW - 6, hdrFs, true, true, false);
        const ruleHalf = Math.min(maxHdrW * 0.48, Math.max(metrics.blockW * 0.5, 22));
        const seekAttrs = fc.selectRoundCb
          ? { className: "k-hit", onClick: () => fc.selectRoundCb(colL.roundIdx) }
          : {};

        const hdrKids = [
          ctx.el("line", {
            x1: U.r2(colL.cx - ruleHalf),
            y1: U.r2(headerRowY + 8.5),
            x2: U.r2(colL.cx + ruleHalf),
            y2: U.r2(headerRowY + 8.5),
            stroke: colL.isNow ? T.indigo : colL.isPivot ? T.ochre : T.rule,
            "stroke-width": colL.isNow ? 1.8 : colL.isPivot ? 1.3 : 0.85,
          }),
          ctx.text(hdrText, {
            x: U.r2(colL.cx),
            y: U.r2(headerRowY),
            dy: "0.35em",
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": hdrFs,
            "font-weight": colL.isNow || colL.isPivot ? "700" : "600",
            fill: colL.isNow ? T.indigo : colL.isPivot ? T.ochre : T.inkStrong,
          }),
        ];

        if (isCompact && kStr && nDisp <= 11) {
          hdrKids.push(
            ctx.text("K*=" + kStr, {
              x: U.r2(colL.cx),
              y: U.r2(headerRowY + 15),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 7.3,
              fill: T.inkFaint,
            })
          );
        }

        if (colL.migrations.length > 0) {
          const my = isCompact ? headerRowY + 25 : migRowY;
          const mLabel = "⇄" + colL.migrations.length;
          const mW = measurePx(mLabel, 7.4, true, true, false);
          const pipX = colL.cx - mW * 0.5 - 4.5;
          const dR = 2.6;
          hdrKids.push(
            ctx.el("polygon", {
              points:
                U.r2(pipX) +
                "," +
                U.r2(my - dR) +
                " " +
                U.r2(pipX + dR) +
                "," +
                U.r2(my) +
                " " +
                U.r2(pipX) +
                "," +
                U.r2(my + dR) +
                " " +
                U.r2(pipX - dR) +
                "," +
                U.r2(my),
              fill: T.ochre,
            }),
            ctx.text(mLabel, {
              x: U.r2(pipX + 5),
              y: U.r2(my),
              dy: "0.35em",
              "text-anchor": "start",
              className: "k-mono",
              "font-size": 7.4,
              "font-weight": "700",
              fill: T.ochre,
            })
          );
        }

        Svg.appendChild(g, ctx.el("g", seekAttrs, hdrKids));

        colL.blockList.forEach((b, bi) => {
          if (!isCompact) {
            Svg.appendChild(g, drawDossierFactionBox(ctx, b, colL, fc, isPaper));
          } else {
            const dimmed = fc.focusSet.size > 0 && !b.hasFocus;
            const clickAttrs = fc.selectRoundCb
              ? { className: "k-hit", onClick: () => fc.selectRoundCb(colL.roundIdx) }
              : {};
            const inkCol = isPaper ? U.blendHex(b.accent, T.inkStrong, 0.28) : T.inkStrong;
            const bKids = [
              ctx.el("rect", {
                x: U.r2(b.x),
                y: U.r2(b.y),
                width: U.r2(b.w),
                height: U.r2(b.h),
                fill: b.softFill,
                "fill-opacity": dimmed ? 0.3 : 0.96,
                stroke: b.hasFocus ? T.inkStrong : b.accent,
                "stroke-opacity": dimmed ? 0.28 : 0.9,
                "stroke-width": b.hasFocus ? 1.65 : b.cl.badge_id != null ? 1.45 : 0.95,
              }),
              ctx.el("rect", {
                x: U.r2(b.x),
                y: U.r2(b.y),
                width: 2.2,
                height: U.r2(b.h),
                fill: b.accent,
                "fill-opacity": dimmed ? 0.3 : 0.95,
              }),
            ];
            if (b.h >= 18) {
              const badgeTxt =
                b.cl.badge_id != null
                  ? "#" + b.cl.badge_id + "·" + b.members.length
                  : String(b.members.length);
              bKids.push(
                ctx.text(fitLinePx(badgeTxt, b.w - 5, 8.2, true, true, false), {
                  x: U.r2(b.x + 1 + b.w / 2),
                  y: U.r2(b.y + b.h / 2),
                  dy: "0.35em",
                  "text-anchor": "middle",
                  className: "k-mono",
                  "font-size": 8.2,
                  "font-weight": "700",
                  fill: inkCol,
                  opacity: dimmed ? 0.42 : 0.98,
                })
              );
            }
            Svg.appendChild(g, ctx.el("g", clickAttrs, bKids));

            const isFirst = colL.di === 0;
            const isLast = colL.di === colLayouts.length - 1;
            const isIsolatedPivot = colL.isPivot && colL.di >= 2 && colL.di <= colLayouts.length - 3;
            const isTopBlock = bi === 0;
            const isBotBlock = bi === colL.blockList.length - 1 && colL.blockList.length > 1;
            const lbl = b.cl && (b.cl.topic || b.cl.label);
            if (
              (isFirst || isLast || isIsolatedPivot) &&
              (isTopBlock || (isBotBlock && (isFirst || isLast))) &&
              lbl
            ) {
              topicLabels.push({
                y: isTopBlock ? flowTop - 10 : flowBot + 11,
                text: U.trunc(lbl, 16),
                color: b.accent,
                anchor: isFirst ? "start" : isLast ? "end" : "middle",
                edgeX: isFirst ? b.x : isLast ? b.x + b.w : b.x + b.w / 2,
                dimmed,
              });
            }
          }
        });
      });
    });

    if (isCompact && topicLabels.length) {
      activeIds.push("compact-topics");
      panel.syncEntity("compact-topics", { x: 0, y: 0, contentKey: T.name + ":" + topicLabels.length }, (g) => {
        const placed = [];
        topicLabels.forEach((it) => {
          const pw = Math.ceil(measurePx(it.text, 8.2, false, true, false) + 10);
          const ph = 13.5;
          const rawX =
            it.anchor === "start" ? it.edgeX : it.anchor === "end" ? it.edgeX - pw : it.edgeX - pw / 2;
          const lx = U.clamp(rawX, 10, w - pw - 10);
          const ly = it.y - ph / 2;
          const box = { x: lx, y: ly, w: pw, h: ph };
          const collides = placed.some(
            (pb) =>
              !(
                box.x + box.w + 4 <= pb.x ||
                pb.x + pb.w + 4 <= box.x ||
                box.y + box.h + 2 <= pb.y ||
                pb.y + pb.h + 2 <= box.y
              )
          );
          if (collides) return;
          placed.push(box);
          Svg.appendChild(
            g,
            ctx.el("rect", {
              x: U.r2(lx),
              y: U.r2(ly),
              width: U.r2(pw),
              height: ph,
              fill: T.strata,
              "fill-opacity": it.dimmed ? 0.4 : 0.94,
              stroke: it.color,
              "stroke-opacity": it.dimmed ? 0.2 : 0.55,
              "stroke-width": 0.75,
            })
          );
          Svg.appendChild(
            g,
            ctx.text(it.text, {
              x: U.r2(lx + pw / 2),
              y: U.r2(ly + ph / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-sans",
              "font-size": 8.2,
              "font-weight": "600",
              fill: isPaper ? U.blendHex(it.color, T.inkStrong, 0.25) : it.color,
              opacity: it.dimmed ? 0.45 : 0.98,
            })
          );
        });
      });
    }

    activeIds.push("speaker-legend");
    panel.syncEntity("speaker-legend", { x: 0, y: 0, contentKey: T.name + ":" + fc.focusSet.size }, (g) => {
      drawSpeakerLegendStrip(g, ctx, fc, w * 0.5, h - legendStripH * 0.5, w - 30);
    });

    panel.pruneEntities(activeIds);
    return { colLayouts, metrics };
  }

  function renderContractionPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const isPaper = T.name === "paper";
    const w = panel.rect.width;
    const h = panel.rect.height;
    const fc = cfg.fc || buildFlowContext(bundle, state);
    const displayedCols = cfg.displayedCols || pickDisplayedCols(fc, 12);
    const metrics = cfg.metrics || computeSharedPlotMetrics(w, displayedCols);
    const colLayouts =
      cfg.colLayouts ||
      displayedCols.map((d, di) => {
        const col = d.col || {};
        const rIdx = col.round_index != null ? Number(col.round_index) : d.colIdx;
        return {
          di,
          colIdx: d.colIdx,
          roundIdx: rIdx,
          roundTag: formatRoundTag(col.round_id, rIdx),
          kStar: fc.kByRound.has(rIdx) ? fc.kByRound.get(rIdx) : null,
          meanSim: fc.simByRound.has(rIdx) ? fc.simByRound.get(rIdx) : null,
          isPivot: fc.pivotSet.has(rIdx),
          isNow: d.colIdx === fc.nowColIdx || rIdx === fc.nowColIdx,
          cx: metrics.colCenterX[di],
        };
      });

    const plotLeft = metrics.plotLeft;
    const plotRight = metrics.plotRight;
    const plotW = Math.max(120, plotRight - plotLeft);
    const legendY = 15;
    const plotTop = 30;
    const plotBot = Math.max(plotTop + 56, h - 26);
    const plotH = plotBot - plotTop;
    const kColor = T.indigo;
    const simColor = T.viridian;

    const kPts = [];
    const simPts = [];
    colLayouts.forEach((colL) => {
      if (colL.kStar != null && Number.isFinite(colL.kStar)) {
        kPts.push({ colL, val: colL.kStar });
      }
      if (colL.meanSim != null && Number.isFinite(colL.meanSim)) {
        simPts.push({ colL, val: colL.meanSim });
      }
    });

    panel.mountFrame("contraction-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
      if (!kPts.length && !simPts.length) {
        addEmptyNotice(
          frame,
          ctx,
          12,
          12,
          w - 24,
          h - 24,
          "Spectral channel K*(t) & similarity series unavailable"
        );
        return;
      }

      Svg.appendChild(
        frame,
        ctx.el("rect", {
          x: U.r2(plotLeft),
          y: U.r2(plotTop),
          width: U.r2(plotW),
          height: U.r2(plotH),
          fill: T.paper,
          stroke: T.rule,
          "stroke-width": 0.75,
        })
      );

      const utilFrac = fc.kEnd != null ? U.clamp(fc.kEnd / Math.max(1, fc.nActiveRef), 0, 1) : null;
      const utilPct = utilFrac != null ? Math.round(utilFrac * 100) + "%" : "—";
      const utilText =
        (fc.kEnd != null
          ? "K*/N_active = " + U.fmt(fc.kEnd, 2) + "/" + fc.nActiveRef + " (" + utilPct + ")"
          : "N_active = " + fc.nActiveRef) +
        " · BACKBONE: " +
        fc.backboneLabel;

      const gaugeW = 34;
      const gaugeX = plotLeft;
      if (utilFrac != null) {
        Svg.appendChild(
          frame,
          ctx.el("g", {}, [
            ctx.el("rect", {
              x: U.r2(gaugeX),
              y: U.r2(legendY - 3),
              width: gaugeW,
              height: 6,
              fill: T.ruleSoft,
              stroke: T.rule,
              "stroke-width": 0.6,
            }),
            ctx.el("rect", {
              x: U.r2(gaugeX),
              y: U.r2(legendY - 3),
              width: U.r2(Math.max(2, gaugeW * utilFrac)),
              height: 6,
              fill: utilFrac < 0.25 ? T.ochre : T.indigo,
            }),
          ])
        );
      }
      Svg.appendChild(
        frame,
        ctx.text(utilText, {
          x: U.r2(utilFrac != null ? gaugeX + gaugeW + 7 : plotLeft),
          y: U.r2(legendY),
          dy: "0.35em",
          className: "k-mono",
          "font-size": 8.1,
          "font-weight": "600",
          fill: T.inkMuted,
        })
      );

      const legItems = [];
      if (kPts.length) legItems.push({ kind: "k", label: "K*(t) Channels", color: kColor });
      if (simPts.length) legItems.push({ kind: "sim", label: "Mean Cosine Sim.", color: simColor });
      let legRight = plotRight;
      for (let i = legItems.length - 1; i >= 0; i--) {
        const it = legItems[i];
        const lblW = measurePx(it.label, 8.6, false, true, false);
        const itemW = 22 + lblW;
        const ix = legRight - itemW;
        Svg.appendChild(
          frame,
          ctx.el("g", {}, [
            ctx.el("line", {
              x1: U.r2(ix),
              y1: U.r2(legendY),
              x2: U.r2(ix + 16),
              y2: U.r2(legendY),
              stroke: it.color,
              "stroke-width": it.kind === "k" ? 2.1 : 1.8,
              "stroke-dasharray": it.kind === "sim" ? "5 3" : null,
            }),
            it.kind === "k"
              ? ctx.el("circle", {
                  cx: U.r2(ix + 8),
                  cy: U.r2(legendY),
                  r: 2.9,
                  fill: it.color,
                  stroke: T.strata,
                  "stroke-width": 0.9,
                })
              : ctx.el("rect", {
                  x: U.r2(ix + 5.5),
                  y: U.r2(legendY - 2.5),
                  width: 5,
                  height: 5,
                  fill: it.color,
                  stroke: T.strata,
                  "stroke-width": 0.8,
                }),
            ctx.text(it.label, {
              x: U.r2(ix + 20),
              y: U.r2(legendY),
              dy: "0.35em",
              className: "k-sans",
              "font-size": 8.6,
              "font-weight": "600",
              fill: T.ink,
            }),
          ])
        );
        legRight = ix - 14;
      }
    });

    if (!kPts.length && !simPts.length) return;

    panel.clearInk();
    panel.appendInk("contraction-series", (ink) => {
      colLayouts.forEach((colL) => {
        Svg.appendChild(
          ink,
          ctx.el("line", {
            x1: U.r2(colL.cx),
            y1: U.r2(plotTop),
            x2: U.r2(colL.cx),
            y2: U.r2(plotBot),
            stroke: colL.isNow ? T.indigo : T.ruleSoft,
            "stroke-opacity": colL.isNow ? 0.55 : isPaper ? 0.9 : 0.7,
            "stroke-dasharray": colL.isNow ? "4 3" : "2 3",
            "stroke-width": colL.isNow ? 1.15 : 0.7,
          })
        );
        const clickAttrs = fc.selectRoundCb
          ? { className: "k-hit", onClick: () => fc.selectRoundCb(colL.roundIdx) }
          : {};
        Svg.appendChild(
          ink,
          ctx.text(
            colL.roundTag,
            Object.assign(
              {
                x: U.r2(colL.cx),
                y: U.r2(plotBot + 14),
                dy: "0.35em",
                "text-anchor": "middle",
                className: "k-mono",
                "font-size": colL.isNow ? 9.0 : 8.5,
                "font-weight": colL.isNow || colL.isPivot ? "700" : "500",
                fill: colL.isNow ? T.indigo : colL.isPivot ? T.ochre : T.inkMuted,
              },
              clickAttrs
            )
          )
        );
      });

      let mapKY = null;
      if (kPts.length) {
        const kVals = kPts.map((p) => p.val);
        const kMinRaw = Math.min(...kVals);
        const kMaxRaw = Math.max(...kVals);
        const kLo = Math.max(0.5, Math.min(0.8, Math.floor((kMinRaw - 0.2) * 2) / 2));
        const kSpan = Math.max(0.6, kMaxRaw - kLo);
        const kHi = kMaxRaw + Math.max(0.45, kSpan * 0.34);

        mapKY = (v) => plotBot - U.clamp((v - kLo) / (kHi - kLo), 0, 1) * plotH;

        const kTicks = U.niceTicks(kLo, kHi, 5);
        const kHasQuarter = kTicks.some((tv) => Math.abs(tv * 10 - Math.round(tv * 10)) > 1e-3);
        const kTickDigits = kHasQuarter ? 2 : 1;
        kTicks.forEach((tv) => {
          if (tv < kLo - 1e-6 || tv > kHi + 1e-6) return;
          const ty = mapKY(tv);
          Svg.appendChild(
            ink,
            ctx.el("line", {
              x1: U.r2(plotLeft),
              y1: U.r2(ty),
              x2: U.r2(plotRight),
              y2: U.r2(ty),
              stroke: T.ruleSoft,
              "stroke-dasharray": "2 3",
              "stroke-width": 0.7,
            })
          );
          Svg.appendChild(
            ink,
            ctx.text(U.fmt(tv, kTickDigits), {
              x: U.r2(plotLeft - 7),
              y: U.r2(ty),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-mono",
              "font-size": 8.4,
              fill: kColor,
            })
          );
        });

        const leftAxisX = 16;
        const axisMidY = (plotTop + plotBot) * 0.5;
        Svg.appendChild(
          ink,
          ctx.text("Effective Channels K*(t)", {
            x: U.r2(leftAxisX),
            y: U.r2(axisMidY),
            "text-anchor": "middle",
            className: "k-sans",
            "font-size": 8.6,
            "font-weight": "700",
            fill: kColor,
            transform: "rotate(-90 " + U.r2(leftAxisX) + " " + U.r2(axisMidY) + ")",
          })
        );
      }

      let mapSimY = null;
      if (simPts.length) {
        const simLo = -0.05;
        const simHi = 1.05;
        mapSimY = (v) => plotBot - U.clamp((v - simLo) / (simHi - simLo), 0, 1) * plotH;

        [0.0, 0.25, 0.5, 0.75, 1.0].forEach((tv) => {
          const ty = mapSimY(tv);
          Svg.appendChild(
            ink,
            ctx.el("line", {
              x1: U.r2(plotRight - 4),
              y1: U.r2(ty),
              x2: U.r2(plotRight),
              y2: U.r2(ty),
              stroke: simColor,
              "stroke-opacity": 0.55,
              "stroke-width": 0.9,
            })
          );
          Svg.appendChild(
            ink,
            ctx.text(U.fmt(tv, 2), {
              x: U.r2(plotRight + 6),
              y: U.r2(ty),
              dy: "0.35em",
              "text-anchor": "start",
              className: "k-mono",
              "font-size": 8.3,
              fill: simColor,
            })
          );
        });

        const rightAxisX = w - 15;
        const axisMidY = (plotTop + plotBot) * 0.5;
        Svg.appendChild(
          ink,
          ctx.text("Mean Cosine Sim.", {
            x: U.r2(rightAxisX),
            y: U.r2(axisMidY),
            "text-anchor": "middle",
            className: "k-sans",
            "font-size": 8.6,
            "font-weight": "700",
            fill: simColor,
            transform: "rotate(90 " + U.r2(rightAxisX) + " " + U.r2(axisMidY) + ")",
          })
        );

        const simCoords = simPts.map((p) => [p.colL.cx, mapSimY(p.val)]);
        if (simCoords.length >= 2) {
          Svg.appendChild(
            ink,
            ctx.el("path", {
              d: U.polylinePath(simCoords),
              fill: "none",
              stroke: simColor,
              "stroke-width": 1.9,
              "stroke-dasharray": "6 3.5",
              "stroke-opacity": 0.92,
            })
          );
        }
        simPts.forEach((p) => {
          const sx = p.colL.cx;
          const sy = mapSimY(p.val);
          const clickAttrs = fc.selectRoundCb
            ? { className: "k-hit", onClick: () => fc.selectRoundCb(p.colL.roundIdx) }
            : {};
          Svg.appendChild(
            ink,
            ctx.el(
              "rect",
              Object.assign(
                {
                  x: U.r2(sx - 3.2),
                  y: U.r2(sy - 3.2),
                  width: 6.4,
                  height: 6.4,
                  fill: simColor,
                  stroke: T.paper,
                  "stroke-width": 1.1,
                },
                clickAttrs
              )
            )
          );
        });
      }

      if (kPts.length && mapKY) {
        const kCoords = kPts.map((p) => [p.colL.cx, mapKY(p.val)]);
        if (kCoords.length >= 2) {
          Svg.appendChild(
            ink,
            ctx.el("path", {
              d: U.polylinePath(kCoords),
              fill: "none",
              stroke: kColor,
              "stroke-width": 2.3,
              "stroke-linejoin": "round",
              "stroke-linecap": "round",
            })
          );
        }

        const placedLbls = [];
        kPts.forEach((p, idx) => {
          const kx = p.colL.cx;
          const ky = mapKY(p.val);
          const isNow = p.colL.isNow;
          const clickAttrs = fc.selectRoundCb
            ? { className: "k-hit", onClick: () => fc.selectRoundCb(p.colL.roundIdx) }
            : {};

          if (isNow) {
            Svg.appendChild(
              ink,
              ctx.el("circle", {
                cx: U.r2(kx),
                cy: U.r2(ky),
                r: 8.5,
                fill: kColor,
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
                  cx: U.r2(kx),
                  cy: U.r2(ky),
                  r: isNow ? 4.8 : 4.0,
                  fill: kColor,
                  stroke: T.paper,
                  "stroke-width": 1.4,
                },
                clickAttrs
              )
            )
          );

          const bTags = fc.badgesByRound.get(p.colL.roundIdx) || [];
          const tagStr =
            "K*=" + U.fmt(p.val, 2) + (bTags.length ? " (" + bTags.join(" ") + ")" : "");
          const fs = kPts.length > 10 ? 7.4 : 8.1;
          const lw = Math.ceil(measurePx(tagStr, fs, true, true, false) + 6);
          const lh = 12.5;

          const simY =
            mapSimY && p.colL.meanSim != null && Number.isFinite(p.colL.meanSim)
              ? mapSimY(p.colL.meanSim)
              : null;
          const nextY = idx + 1 < kPts.length ? mapKY(kPts[idx + 1].val) : null;
          const prevY = idx > 0 ? mapKY(kPts[idx - 1].val) : null;
          const localValley =
            (prevY == null || prevY < ky - 8) && (nextY == null || nextY < ky - 8);
          const preferBelow =
            ky - plotTop < 22 ||
            (localValley && plotBot - ky > 22) ||
            (simY != null && simY < ky && ky - simY < 26 && plotBot - ky > 24);

          const candYs = preferBelow ? [ky + 15, ky - 14] : [ky - 14, ky + 15];
          let chosen = null;
          for (let ci = 0; ci < candYs.length; ci++) {
            const cy = U.clamp(candYs[ci], plotTop + 8, plotBot - 8);
            const lx = U.clamp(kx - lw / 2, plotLeft + 3, plotRight - lw - 3);
            const box = { x: lx, y: cy - lh / 2, w: lw, h: lh };
            const hits = placedLbls.some(
              (pb) =>
                !(
                  box.x + box.w + 3 <= pb.x ||
                  pb.x + pb.w + 3 <= box.x ||
                  box.y + box.h + 2 <= pb.y ||
                  pb.y + pb.h + 2 <= box.y
                )
            );
            if (!hits) {
              chosen = { box, cx: lx + lw / 2, cy };
              break;
            }
          }

          const isPriority = idx === 0 || idx === kPts.length - 1 || isNow || bTags.length > 0;
          if (!chosen && isPriority && kPts.length <= 10) {
            const cy = U.clamp(candYs[0], plotTop + 8, plotBot - 8);
            const lx = U.clamp(kx - lw / 2, plotLeft + 3, plotRight - lw - 3);
            chosen = { box: { x: lx, y: cy - lh / 2, w: lw, h: lh }, cx: lx + lw / 2, cy };
          }

          if (chosen) {
            placedLbls.push(chosen.box);
            Svg.appendChild(
              ink,
              ctx.el("rect", {
                x: U.r2(chosen.box.x),
                y: U.r2(chosen.box.y),
                width: U.r2(chosen.box.w),
                height: U.r2(chosen.box.h),
                fill: T.paper,
                "fill-opacity": 0.93,
              })
            );
            Svg.appendChild(
              ink,
              ctx.text(tagStr, {
                x: U.r2(chosen.cx),
                y: U.r2(chosen.cy),
                dy: "0.35em",
                "text-anchor": "middle",
                className: "k-mono",
                "font-size": fs,
                "font-weight": "700",
                fill: bTags.length ? kColor : T.inkStrong,
              })
            );
          }
        });
      }
    });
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
    const svg = ctx.svgRoot(width, height, { "data-lens": "flow" });
    const fc = buildFlowContext(bundle, state);
    const displayedCols = pickDisplayedCols(fc, isDossier ? 12 : 14);

    const kpis = [
      {
        label: "ROUNDS",
        value:
          displayedCols.length < fc.columns.length
            ? displayedCols.length + "/" + fc.columns.length
            : String(fc.columns.length),
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "COL / DIV",
        value: fc.collectionEvents + " / " + fc.divergenceEvents,
        accent: fc.divergenceEvents > fc.collectionEvents ? T.terracotta : T.viridian,
        valueColor: T.inkStrong,
      },
      {
        label: "MIGRATIONS",
        value: String(fc.totalMigrations),
        accent: fc.totalMigrations > 0 ? T.ochre : T.stone,
        valueColor: fc.totalMigrations > 0 ? T.ochre : T.inkStrong,
      },
    ];
    if (fc.kStart != null && fc.kEnd != null) {
      kpis.push({
        label: "K* FLOW",
        value: U.fmt(fc.kStart, 2) + "→" + U.fmt(fc.kEnd, 2),
        accent: fc.kEnd < fc.kStart - 0.15 ? T.viridian : fc.kEnd > fc.kStart + 0.15 ? T.terracotta : T.indigo,
        valueColor: T.inkStrong,
      });
    }

    const dispute = String(fc.meta.center_of_disagreement || "").trim();
    const sampleNote =
      displayedCols.length < fc.columns.length
        ? " · Showing " + displayedCols.length + "/" + fc.columns.length + " milestone rounds"
        : "";
    const subtitle = dispute
      ? "Dispute Axis: " + dispute + sampleNote
      : (fc.meta.title ? fc.meta.title + " · " : "") +
        "Viridian collection vs. Ochre/Terracotta divergence · Aubergine orthogonal strands" +
        sampleNote;
    const domainTag = String(fc.meta.domain || "DELIBERATION").toUpperCase();

    const mastBot =
      Glyphs && typeof Glyphs.drawMasthead === "function"
        ? Glyphs.drawMasthead(svg, width, {
            margin: 40,
            plateId: "PLATE V",
            domainTag,
            title: "Alluvial Faction-Flow & Coalition Dynamics",
            subtitle,
            metaRight: "N=" + fc.speakers.length + " · MAX FACTIONS=" + fc.maxFactions + " · " + fc.backboneLabel,
            kpis,
            kpiCellWidth: 102,
          })
        : 106;

    const margin = 40;
    const totalW = width - margin * 2;
    const topY = mastBot + 12;
    const botY = height - 42;
    const bodyH = Math.max(200, botY - topY);

    if (!displayedCols.length) {
      addEmptyNotice(svg, ctx, margin, topY, totalW, bodyH, "No coalition flow columns available");
      if (Glyphs && typeof Glyphs.drawColophon === "function") {
        Glyphs.drawColophon(
          svg,
          width,
          height,
          "Bakker (2506.15589) Hungarian Migrations · Yang et al. (2602.03794) K*/N_active Guard",
          "PLATE V · ALLUVIAL FLOW"
        );
      }
      return svg;
    }

    const aNote = fc.focusSet.size
      ? fc.focusSet.size + " speaker strand(s) spotlighted"
      : fc.totalMigrations > 0
        ? fc.totalMigrations + " Hungarian migration(s) (◆ ⇄N) · Serif italic = verbatim medoid"
        : "Viridian collection · Ochre/Terracotta divergence · Serif italic = medoid";

    if (isDossier) {
      const gapY = 14;
      const avail = bodyH - gapY;
      const panelBH = Math.round(U.clamp(avail * 0.295, 224, 272));
      const panelAH = avail - panelBH;
      const panelBTop = topY + panelAH + gapY;

      const pA = mountBroadsheetZone(
        svg,
        ctx,
        "flow-alluvial",
        margin,
        topY,
        totalW,
        panelAH,
        "A",
        "Alluvial Faction-Flow & Coalition Dynamics",
        aNote
      );
      const alluvialOut = renderAlluvialPanel(pA, bundle, state, {
        ctx,
        fc,
        displayedCols,
        isCompact: false,
      });

      let bNote = "K*/N_active utilization · " + fc.backboneLabel;
      if (fc.kStart != null && fc.kEnd != null) {
        const netK = fc.kEnd - fc.kStart;
        const tag =
          netK < -0.15 ? "Net Contraction" : netK > 0.15 ? "Net Expansion" : "Metastable Split";
        bNote = tag + ": K* " + U.fmt(fc.kStart, 2) + " → " + U.fmt(fc.kEnd, 2) + " · " + fc.backboneLabel;
      }

      const pB = mountBroadsheetZone(
        svg,
        ctx,
        "flow-contraction",
        margin,
        panelBTop,
        totalW,
        panelBH,
        "B",
        "Synchronized Spectral Channel Contraction & Similarity",
        bNote
      );
      renderContractionPanel(pB, bundle, state, {
        ctx,
        fc,
        displayedCols,
        colLayouts: alluvialOut.colLayouts,
        metrics: alluvialOut.metrics,
      });
    } else {
      const gapY = 12;
      const inspH = 114;
      const mainH = bodyH - gapY - inspH;
      const inspY = topY + mainH + gapY;

      const pA = mountBroadsheetZone(
        svg,
        ctx,
        "flow-alluvial",
        margin,
        topY,
        totalW,
        mainH,
        "A",
        "Coalition Transition Flow",
        aNote
      );
      renderAlluvialPanel(pA, bundle, state, {
        ctx,
        fc,
        displayedCols,
        isCompact: true,
      });

      const activeCol = fc.columns[fc.nowColIdx] || fc.columns[fc.columns.length - 1] || {};
      const activeClusters = Array.isArray(activeCol.clusters) ? activeCol.clusters : [];
      const activeTag = formatRoundTag(activeCol.round_id, fc.nowColIdx);
      const pInsp = mountBroadsheetZone(
        svg,
        ctx,
        "flow-active-factions",
        margin,
        inspY,
        totalW,
        inspH,
        "B",
        "Active Round Factions (" + activeTag + ")",
        activeClusters.length + " faction(s) · Backbone: " + fc.backboneLabel
      );

      const shownCl = activeClusters.slice(0, 4);
      const iw = pInsp.rect.width;
      const ih = pInsp.rect.height;
      pInsp.mountFrame("active-factions:" + activeTag + ":" + T.name, (frame) => {
        if (!shownCl.length) return;
        const cGap = 12;
        const cw = (iw - 24 - cGap * (shownCl.length - 1)) / shownCl.length;
        const ch = Math.max(46, ih - 16);
        shownCl.forEach((cl, idx) => {
          const cx = 12 + idx * (cw + cGap);
          const cy = 8;
          const members = extractMembers(cl);
          const isOrtho = isOrthogonalCluster(cl, members, fc.orthoSpeakerId);
          const isProcOnly =
            members.length === 1 &&
            fc.speakerMap.has(members[0]) &&
            fc.speakerMap.get(members[0])._isProcedural;
          const fCols = factionColors(cl, isOrtho, isProcOnly);
          const col = fCols.accent;
          const ev = cl.event_type || (isOrtho ? "Divergence" : "Faction");
          const badgePrefix = cl.badge_id != null ? "[#" + cl.badge_id + "] " : "";
          const wedge =
            Array.isArray(cl.wedge_terms) && cl.wedge_terms.length
              ? cl.wedge_terms.slice(0, 3).join(" · ")
              : "";
          const claimRaw = cleanClaim(cl.medoid_claim);
          const claim = claimRaw ? "“" + claimRaw + "”" : wedge || "Cluster medoid";
          const memberLine = resolveShortMembers(cl, members, fc.speakerMap);
          const metaLine = [memberLine, wedge ? "▲ " + wedge : ""].filter(Boolean).join("  |  ");
          const badgeRight = members.length + " · " + ev;
          const rightW = measurePx(badgeRight, 8.2, true, true, false) + 10;
          const titleTxt = fitLinePx(
            badgePrefix + (cl.topic || cl.label || "Faction " + (idx + 1)),
            Math.max(36, cw - 16 - rightW),
            9.4,
            false,
            true,
            false
          );

          Svg.appendChild(
            frame,
            ctx.el("g", {}, [
              ctx.el("rect", {
                x: U.r2(cx),
                y: U.r2(cy),
                width: U.r2(cw),
                height: U.r2(ch),
                fill: fCols.soft,
                "fill-opacity": 0.6,
                stroke: T.rule,
                "stroke-width": 0.7,
              }),
              ctx.el("rect", {
                x: U.r2(cx),
                y: U.r2(cy),
                width: 2.6,
                height: U.r2(ch),
                fill: col,
              }),
              ctx.text(titleTxt, {
                x: U.r2(cx + 9),
                y: U.r2(cy + 14),
                className: "k-sans",
                "font-size": 9.4,
                "font-weight": "700",
                fill: T.inkStrong,
              }),
              ctx.text(badgeRight, {
                x: U.r2(cx + cw - 7),
                y: U.r2(cy + 14),
                "text-anchor": "end",
                className: "k-mono",
                "font-size": 8.2,
                "font-weight": "600",
                fill: col,
              }),
              ctx.text(fitLinePx(claim, cw - 16, 8.9, false, false, true), {
                x: U.r2(cx + 9),
                y: U.r2(cy + 31),
                className: "k-serif",
                "font-style": "italic",
                "font-size": 8.9,
                fill: T.ink,
              }),
              metaLine
                ? ctx.text(fitLinePx(metaLine, cw - 16, 8.0, true, false, false), {
                    x: U.r2(cx + 9),
                    y: U.r2(cy + 47),
                    className: "k-mono",
                    "font-size": 8.0,
                    fill: T.inkMuted,
                  })
                : null,
            ])
          );
        });
      });
    }

    if (Glyphs && typeof Glyphs.drawColophon === "function") {
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "Bakker (2506.15589) Hungarian Migrations · Yang et al. (2602.03794) K*/N_active & Backbone Guard",
        "PLATE V · ALLUVIAL FLOW"
      );
    }

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("flow", "alluvial", renderAlluvialPanel, {
      letter: "A",
      title: "Alluvial Faction-Flow & Coalition Dynamics",
      rightNote: "BAKKER · 2506.15589",
      width: 1120,
      height: 580,
    });
    Panels.register("flow", "contraction", renderContractionPanel, {
      letter: "B",
      title: "Synchronized Spectral Channel Contraction & Similarity",
      rightNote: "YANG ET AL. · 2602.03794",
      width: 1120,
      height: 280,
    });
  }

  return { render };
});
