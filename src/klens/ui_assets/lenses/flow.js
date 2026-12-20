(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.flow = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
  const T = Svg.THEME;
  const U = Svg.util;

  function formatRoundTag(rawVal, rIdx) {
    if (rawVal != null) {
      const s = String(rawVal).trim();
      if (s) return /^[0-9]+$/.test(s) ? "R" + s : s;
    }
    return "R" + (rIdx + 1);
  }

  function luminance(hex) {
    const [r, g, b] = U.hexToRgb(hex);
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  }

  function resolveSpeakerColor(sp, idx, isOrtho, isPaper) {
    if (isOrtho) return T.rose;
    const raw =
      sp && typeof sp.color === "string" && sp.color.startsWith("#")
        ? sp.color
        : T.palette[Math.abs(idx || 0) % T.palette.length];
    if (isPaper && luminance(raw) > 0.54) {
      return U.blendHex(raw, T.inkStrong, 0.22);
    }
    return raw;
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

  function factionAccent(cl, isOrtho) {
    if (isOrtho) return T.rose;
    if (isDivergenceCluster(cl)) return T.amber;
    if (isCollectionCluster(cl)) return T.emerald;
    return T.cyan;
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

  function measurePx(str, fontSize, isMono, bold) {
    return U.approxTextWidth(str, fontSize, isMono) * (bold ? 1.07 : 1.03);
  }

  function fitLinePx(str, maxPx, fontSize, isMono, bold) {
    const clean = String(str == null ? "" : str).replace(/\s+/g, " ").trim();
    if (!clean || maxPx <= 6) return "";
    if (measurePx(clean, fontSize, isMono, bold) <= maxPx) return clean;
    const ellW = measurePx("…", fontSize, isMono, bold);
    const budget = Math.max(2, maxPx - ellW);
    let lo = 0;
    let hi = clean.length;
    while (lo < hi) {
      const mid = (lo + hi + 1) >> 1;
      if (measurePx(clean.slice(0, mid), fontSize, isMono, bold) <= budget) lo = mid;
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
        if (measurePx(full, fontSize, false, false) <= maxPx) {
          lines.push(full);
          wIdx = words.length;
        } else {
          const suffixW = measurePx("…" + suffix, fontSize, false, false);
          const avail = maxPx - suffixW;
          if (avail > 10) {
            let clipped = fitLinePx(
              rest,
              avail + measurePx("…", fontSize, false, false),
              fontSize,
              false,
              false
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
            lines.push(fitLinePx(prefix + words[wIdx] + suffix, maxPx, fontSize, false, false));
          }
          wIdx = words.length;
        }
        break;
      }

      let cur = prefix + words[wIdx];
      if (measurePx(cur, fontSize, false, false) > maxPx) {
        lines.push(fitLinePx(cur, maxPx, fontSize, false, false));
        wIdx++;
        continue;
      }
      wIdx++;
      while (wIdx < words.length) {
        const cand = cur + " " + words[wIdx];
        const remainingAfter = wIdx + 1 < words.length;
        const testStr = remainingAfter ? cand : cand + suffix;
        if (measurePx(testStr, fontSize, false, false) <= maxPx) {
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
      if (sp) return U.speakerName(sp, 11);
    }
    if (rawName) {
      const key = String(rawName).trim().toLowerCase();
      const matched = speakersByName.get(key);
      if (matched) return U.speakerName(matched, 11);
      return U.trunc(rawName, 11);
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
      return cl.member_names.map((n) => U.trunc(n, 11)).join(", ");
    }
    return members
      .map((sid) => {
        const sp = speakerMap.get(sid);
        return sp ? U.speakerName(sp, 11) : "S" + sid;
      })
      .join(", ");
  }

  function buildFlowContext(bundle, state, isPaper) {
    const meta = (bundle && bundle.meta) || {};
    const fData = (bundle && bundle.lenses && bundle.lenses.flow) || {};
    const columns = Array.isArray(fData.columns) ? fData.columns : [];
    const transitions = Array.isArray(fData.transitions) ? fData.transitions : [];
    const inflections = Array.isArray(fData.inflections) ? fData.inflections : [];
    const roundsMeta = Array.isArray(bundle && bundle.rounds) ? bundle.rounds : [];
    const speakers = Array.isArray(bundle && bundle.speakers) ? bundle.speakers : [];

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
      const isOrtho = orthoSpeakerId != null && sid === orthoSpeakerId;
      const entry = Object.assign(
        {
          _idx: idx,
          _sid: sid,
          _isOrtho: isOrtho,
          _color: resolveSpeakerColor(s, idx, isOrtho, isPaper),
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
    roundsMeta.forEach((r, idx) => {
      if (r && r.is_pivot) {
        pivotSet.add(idx);
        if (idx < columns.length) pivotColIndices.push(idx);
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
      const rIdx = ev.round_idx != null ? Number(ev.round_idx) : ev.round_index != null ? Number(ev.round_index) : -1;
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
    for (let i = 0; i < columns.length; i++) {
      const rIdx = columns[i] && columns[i].round_index != null ? Number(columns[i].round_index) : i;
      if (kByRound.has(rIdx)) {
        if (kStart == null) kStart = kByRound.get(rIdx);
        kEnd = kByRound.get(rIdx);
      }
    }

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
      kByRound,
      simByRound,
      badgesByRound,
      maxFactions,
      divergenceEvents,
      collectionEvents,
      kStart,
      kEnd,
    };
  }

  function buildHeaderBadges(fc, displayedCount) {
    const badges = [
      {
        label: "ROUNDS",
        value:
          displayedCount < fc.columns.length
            ? displayedCount + "/" + fc.columns.length
            : String(fc.columns.length),
        color: T.cyan,
      },
      { label: "MAX FACTIONS", value: String(fc.maxFactions), color: T.violet },
      { label: "COLLECTION", value: String(fc.collectionEvents), color: T.emerald },
      { label: "DIVERGENCE", value: String(fc.divergenceEvents), color: T.rose },
    ];
    if (fc.kStart != null && fc.kEnd != null) {
      badges.push({
        label: "K*",
        value: U.fmt(fc.kStart, 2) + "→" + U.fmt(fc.kEnd, 2),
        color: T.palette[0],
      });
    }
    return badges;
  }

  function buildHeaderSubtitle(fc, displayedCount) {
    const dispute = String(fc.meta.center_of_disagreement || "").trim();
    const sampleNote =
      displayedCount < fc.columns.length
        ? " · Showing " + displayedCount + "/" + fc.columns.length + " milestone rounds"
        : "";
    if (dispute) {
      return "Dispute Axis: " + dispute + sampleNote;
    }
    const prefix = fc.meta.title ? fc.meta.title + " · " : "";
    if (displayedCount < fc.columns.length) {
      return prefix + "Showing " + displayedCount + " milestone rounds of " + fc.columns.length + " (R1, pivots, active & final)";
    }
    return prefix + "All " + fc.columns.length + " rounds · Collection (emerald) vs Divergence (amber/crimson)";
  }

  function computeDossierLayouts(
    displayedCols,
    colCenterX,
    blockW,
    flowTop,
    flowH,
    fc
  ) {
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

      const blockGap = cls.length >= 6 ? 7 : cls.length >= 4 ? 11 : 14;
      const totalGap = Math.max(0, cls.length - 1) * blockGap;
      const availH = Math.max(60, flowH - totalGap);
      const colPop = cls.reduce((acc, c) => acc + Math.max(1, extractMembers(c).length), 0) || 1;

      const minBoxH = cls.length <= 5 ? 48 : cls.length <= 8 ? 34 : 22;
      const capTotalBoxesH = Math.min(
        availH,
        Math.max(cls.length * 102, cls.length * 145 + maxPop * 24)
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
          const excess = heights.map((h) => Math.max(0, h - minBoxH));
          const sumExcess = excess.reduce((a, b) => a + b, 0) || 1;
          const availExcess = availH - minSum;
          heights = excess.map((e) => minBoxH + (e / sumExcess) * availExcess);
        } else {
          const factor = availH / sumRaw;
          heights = heights.map((h) => h * factor);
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
        const hasFocus = members.some((m) => fc.focusSet.has(m));
        const cid =
          cl && cl.cluster_id != null
            ? String(cl.cluster_id)
            : cl && cl.id != null
              ? String(cl.id)
              : String(ci);
        const accent = factionAccent(cl, isOrtho);

        const slotInset = Math.min(4, bh * 0.08);
        const usableSlotH = Math.max(4, bh - slotInset * 2);
        const perSpkH = usableSlotH / Math.max(1, members.length);
        const strandGap = members.length > 1 ? Math.min(1.4, perSpkH * 0.1) : 0;

        members.forEach((sid, mi) => {
          const sTop = curY + slotInset + mi * perSpkH + strandGap * 0.5;
          const sBot = Math.max(sTop + 1.5, curY + slotInset + (mi + 1) * perSpkH - strandGap * 0.5);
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
          accent,
          isOrtho,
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
        cx,
        x: bx,
        w: blockW,
        blocks,
        blockList,
        speakerSlots,
      };
    });
  }

  function drawPerSpeakerRibbons(ctx, svg, colLayouts, fc, isPaper) {
    const dimLayer = ctx.el("g", {});
    const mainLayer = ctx.el("g", {});
    const orthoLayer = ctx.el("g", {});
    const focusLayer = ctx.el("g", {});

    const baseFillOp = isPaper ? 0.3 : 0.36;
    const orthoFillOp = isPaper ? 0.42 : 0.46;
    const focusFillOp = 0.65;

    for (let i = 0; i < colLayouts.length - 1; i++) {
      const leftCol = colLayouts[i];
      const rightCol = colLayouts[i + 1];
      const x0 = leftCol.x + leftCol.w;
      const x1 = rightCol.x;

      leftCol.speakerSlots.forEach((slotL, sid) => {
        const slotR = rightCol.speakerSlots.get(sid);
        if (!slotR) return;

        const sp = fc.speakerMap.get(sid);
        const isOrtho = fc.orthoSpeakerId != null && sid === fc.orthoSpeakerId;
        const col = sp ? sp._color : resolveSpeakerColor(null, sid, isOrtho, isPaper);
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

        const fillOp = dimmed ? 0.06 : focused ? focusFillOp : isOrtho ? orthoFillOp : baseFillOp;
        const strokeOp = dimmed ? 0.09 : focused ? 0.96 : isOrtho ? 0.8 : 0.55;
        const strokeW = dimmed ? 0.5 : focused ? 1.8 : isOrtho ? 1.15 : 0.75;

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

    svg.add(dimLayer, mainLayer, orthoLayer, focusLayer);
  }

  function drawDossierFactionBox(ctx, b, colL, fc, isPaper) {
    const cl = b.cl || {};
    const dimmed = fc.focusSet.size > 0 && !b.hasFocus;
    const accent = b.accent;
    const fillCol = U.blendHex(T.panel, accent, isPaper ? 0.085 : 0.16);
    const headCol = isPaper ? U.blendHex(accent, T.inkStrong, 0.36) : accent;
    const wedgeCol = isPaper ? U.blendHex(accent, T.inkStrong, 0.24) : U.blendHex(accent, T.inkStrong, 0.18);

    const clickAttrs = fc.selectRoundCb
      ? { className: "k-hit", onClick: () => fc.selectRoundCb(colL.roundIdx) }
      : fc.focusSpeakerCb && b.members.length
        ? {
            className: "k-hit",
            onClick: (e) => fc.focusSpeakerCb(b.members[0], !!(e && e.shiftKey)),
          }
        : {};

    const kids = [];
    if (b.hasFocus) {
      kids.push(
        ctx.el("rect", {
          x: U.r2(b.x - 2),
          y: U.r2(b.y - 2),
          width: U.r2(b.w + 4),
          height: U.r2(b.h + 4),
          rx: 7,
          fill: "none",
          stroke: accent,
          "stroke-opacity": 0.42,
          "stroke-width": 2.4,
        })
      );
    }

    kids.push(
      ctx.el("rect", {
        x: U.r2(b.x),
        y: U.r2(b.y),
        width: U.r2(b.w),
        height: U.r2(b.h),
        rx: 5.5,
        fill: fillCol,
        "fill-opacity": dimmed ? 0.45 : 0.98,
        stroke: b.hasFocus ? T.inkStrong : accent,
        "stroke-opacity": dimmed ? 0.32 : 0.92,
        "stroke-width": b.hasFocus ? 1.8 : cl.badge_id != null ? 1.65 : 1.15,
      })
    );

    const innerW = Math.max(16, b.w - 11);
    const wide = b.w >= 106;
    const med = b.w >= 76;
    const fsHead = wide ? 8.3 : med ? 7.5 : 6.9;
    const fsMem = wide ? 8.1 : med ? 7.3 : 6.7;
    const fsTerm = wide ? 7.6 : med ? 6.9 : 6.4;
    const fsQuote = wide ? 7.3 : med ? 6.7 : 6.3;

    const evRaw = String(cl.event_type || (b.isOrtho ? "Divergence" : "Collection")).toUpperCase();
    const evTag = b.w < 74 ? (evRaw.startsWith("DIV") ? "DIV" : evRaw.startsWith("COL") ? "COL" : evRaw.slice(0, 4)) : evRaw;
    const badgePrefix = cl.badge_id != null ? "[#" + cl.badge_id + "] " : "";
    const sizeNum = cl.size != null ? Number(cl.size) : b.members.length;
    const line1Text = fitLinePx(badgePrefix + evTag + " (" + sizeNum + ")", innerW, fsHead, false, true);

    const membersStr = resolveShortMembers(cl, b.members, fc.speakerMap);
    const line2Text = fitLinePx(membersStr, innerW, fsMem, false, true);

    const wedgeArr = Array.isArray(cl.wedge_terms) ? cl.wedge_terms.filter(Boolean) : [];
    const wedgeRaw = wedgeArr.length ? wedgeArr.slice(0, 2).join(", ") : String(cl.topic || cl.label || "").trim();
    const line3Text = wedgeRaw ? fitLinePx("▲ " + wedgeRaw, innerW, fsTerm, false, false) : "";

    const sharedArr = Array.isArray(cl.shared_terms) ? cl.shared_terms.filter(Boolean) : [];
    const sharedRaw = sharedArr.length ? sharedArr.slice(0, 2).join(", ") : "";
    const line4Text = sharedRaw ? fitLinePx("● " + sharedRaw, innerW, fsTerm, false, false) : "";

    const claimText = cleanClaim(cl.medoid_claim);
    const medSpk = resolveShortSpeaker(cl.medoid_speaker, cl.medoid_speaker_id, fc.speakerMap, fc.speakersByName);

    const rows = [];
    const availInnerH = Math.max(10, b.h - 8);
    let usedH = 0;

    function pushRow(text, fs, weight, fill, gapBefore, italic) {
      if (!text) return false;
      const step = fs + 2.8;
      const need = step + (gapBefore || 0);
      if (rows.length > 0 && usedH + need > availInnerH) return false;
      rows.push({ text, fs, weight, fill, step, gapBefore: gapBefore || 0, italic: !!italic });
      usedH += need;
      return true;
    }

    if (b.h >= 22) {
      pushRow(line1Text, fsHead, "700", headCol, 0, false);
    }
    if (b.h >= 34 && line2Text) {
      pushRow(line2Text, fsMem, "600", T.inkStrong, 0.5, false);
    }
    if (b.h >= 56 && line3Text) {
      pushRow(line3Text, fsTerm, "600", wedgeCol, 1.5, false);
    }
    if (b.h >= 74 && line4Text) {
      pushRow(line4Text, fsTerm, "500", T.inkMuted, 0.5, false);
    }
    if (b.h >= 96 && claimText) {
      const remH = availInnerH - usedH - 2.5;
      const qStep = fsQuote + 2.5;
      const capLines = b.h >= 220 ? 4 : b.h >= 156 ? 3 : 2;
      const maxQLines = Math.min(capLines, Math.floor(remH / qStep));
      if (maxQLines >= 1) {
        const qLines = wrapQuoteLines(claimText, medSpk, innerW, maxQLines, fsQuote);
        qLines.forEach((ql, qi) => {
          pushRow(ql, fsQuote, "400", T.ink, qi === 0 ? 2.5 : 0, true);
        });
      }
    }

    const cx = b.x + b.w / 2;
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
          className: "k-sans",
          "font-size": row.fs,
          "font-weight": row.weight,
          "font-style": row.italic ? "italic" : null,
          fill: row.fill,
          opacity: dimmed ? 0.42 : 0.98,
        })
      );
      curY += row.step;
    });

    return ctx.el("g", clickAttrs, kids);
  }

  function drawSpeakerLegendStrip(ctx, svg, fc, centerX, y, maxW) {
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
        if (fc.focusSet.has(sid) || sid === fc.orthoSpeakerId) prioritized.push(s);
        else rest.push(s);
      });
      shown = prioritized.concat(rest).slice(0, maxShown);
      hiddenCount = Math.max(0, allSpeakers.length - shown.length);
    }

    const fs = 9.5;
    const itemGap = 14;
    const swatchW = 14;
    const items = shown.map((s) => {
      const sid = Number(s.id);
      const sp = fc.speakerMap.get(sid);
      const isOrtho = fc.orthoSpeakerId != null && sid === fc.orthoSpeakerId;
      const focused = fc.focusSet.has(sid);
      const dimmed = fc.focusSet.size > 0 && !focused;
      const nameStr = U.speakerName(sp || s, 13) + (isOrtho ? " ★" : "");
      const w = swatchW + 6 + measurePx(nameStr, fs, false, focused) + (focused ? 10 : 0);
      return {
        sid,
        color: sp ? sp._color : T.palette[Math.abs(sid) % T.palette.length],
        label: nameStr,
        focused,
        dimmed,
        w,
      };
    });

    const moreStr = hiddenCount > 0 ? "+" + hiddenCount + " more" : "";
    const moreW = moreStr ? measurePx(moreStr, 9, true, false) + 6 : 0;

    let totalW =
      items.reduce((acc, it) => acc + it.w, 0) +
      Math.max(0, items.length - 1) * itemGap +
      (moreW ? itemGap + moreW : 0);

    while (totalW > maxW && items.length > 2) {
      items.pop();
      hiddenCount++;
      const mStr = "+" + hiddenCount + " more";
      const mW = measurePx(mStr, 9, true, false) + 6;
      totalW =
        items.reduce((acc, it) => acc + it.w, 0) +
        Math.max(0, items.length - 1) * itemGap +
        itemGap +
        mW;
    }

    let curX = centerX - totalW / 2;
    const g = ctx.el("g", {});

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
      const itemKids = [];
      if (it.focused) {
        itemKids.push(
          ctx.el("rect", {
            x: U.r2(curX - 4),
            y: U.r2(y - 9.5),
            width: U.r2(it.w),
            height: 19,
            rx: 9.5,
            fill: it.color,
            "fill-opacity": 0.14,
            stroke: it.color,
            "stroke-opacity": 0.65,
            "stroke-width": 1,
          })
        );
      }
      const xOff = it.focused ? 2 : 0;
      itemKids.push(
        ctx.el("rect", {
          x: U.r2(curX + xOff),
          y: U.r2(y - 3.5),
          width: swatchW,
          height: 7,
          rx: 2,
          fill: it.color,
          "fill-opacity": it.dimmed ? 0.25 : 0.85,
        }),
        ctx.text(it.label, {
          x: U.r2(curX + xOff + swatchW + 5),
          y: U.r2(y),
          dy: "0.35em",
          className: "k-sans",
          "font-size": fs,
          "font-weight": it.focused ? "700" : "500",
          fill: it.focused ? T.inkStrong : T.ink,
          opacity: it.dimmed ? 0.35 : 0.96,
        })
      );
      g.add(ctx.el("g", clickAttrs, itemKids));
      curX += it.w + itemGap;
    });

    if (hiddenCount > 0) {
      g.add(
        ctx.text("+" + hiddenCount + " more", {
          x: U.r2(curX),
          y: U.r2(y),
          dy: "0.35em",
          className: "k-mono",
          "font-size": 9,
          fill: T.inkDim,
        })
      );
    }

    svg.add(g);
  }

  function drawSynchronizedPanelB(
    ctx,
    svg,
    panelX,
    panelY,
    panelW,
    panelH,
    colLayouts,
    plotLeft,
    plotRight,
    fc,
    isPaper
  ) {
    const kColor = T.palette[0];
    const simColor = T.emerald;

    let trendText = "Effective Channels & Mean Active Cosine Similarity";
    let trendColor = T.inkMuted;
    if (fc.kStart != null && fc.kEnd != null) {
      const netK = fc.kEnd - fc.kStart;
      const tag =
        netK < -0.15 ? "Net Convergence" : netK > 0.15 ? "Net Divergence" : "Metastable Faction Split";
      trendColor = netK < -0.15 ? T.emerald : netK > 0.15 ? T.rose : T.amber;
      trendText = tag + ": K* " + U.fmt(fc.kStart, 2) + " → " + U.fmt(fc.kEnd, 2);
    }

    svg.add(
      U.drawPanel(ctx, panelX, panelY, panelW, panelH, {
        title: "B. SYNCHRONIZED SPECTRAL CHANNEL CONTRACTION & SIMILARITY",
        rightText: trendText,
        rightColor: trendColor,
      })
    );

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

    const plotW = Math.max(120, plotRight - plotLeft);
    const legendY = panelY + 42;
    const plotTop = panelY + 56;
    const plotBot = panelY + panelH - 32;
    const plotH = Math.max(80, plotBot - plotTop);

    if (!kPts.length && !simPts.length) {
      svg.add(
        U.drawEmptyState(
          ctx,
          plotLeft,
          plotTop,
          plotW,
          plotH,
          "Spectral channel K*(t) & similarity series unavailable"
        )
      );
      return;
    }

    svg.add(
      ctx.el("rect", {
        x: U.r2(plotLeft),
        y: U.r2(plotTop),
        width: U.r2(plotW),
        height: U.r2(plotH),
        rx: 5,
        fill: T.panelInset,
        stroke: T.border,
        "stroke-width": 0.9,
      })
    );

    const legItems = [];
    if (kPts.length) {
      legItems.push({ kind: "k", label: "Effective Channels K*(t) (↓ collection)", color: kColor });
    }
    if (simPts.length) {
      legItems.push({ kind: "sim", label: "Mean Active Cosine Similarity (↑ collection)", color: simColor });
    }
    let legRight = plotRight;
    for (let i = legItems.length - 1; i >= 0; i--) {
      const it = legItems[i];
      const lblW = measurePx(it.label, 9.2, false, false);
      const itemW = 24 + lblW;
      const ix = legRight - itemW;
      svg.add(
        ctx.el("line", {
          x1: U.r2(ix),
          y1: U.r2(legendY),
          x2: U.r2(ix + 18),
          y2: U.r2(legendY),
          stroke: it.color,
          "stroke-width": it.kind === "k" ? 2.2 : 1.9,
          "stroke-dasharray": it.kind === "sim" ? "5 3" : null,
        }),
        it.kind === "k"
          ? ctx.el("circle", {
              cx: U.r2(ix + 9),
              cy: U.r2(legendY),
              r: 3.3,
              fill: it.color,
              stroke: T.panel,
              "stroke-width": 1,
            })
          : ctx.el("rect", {
              x: U.r2(ix + 6),
              y: U.r2(legendY - 3),
              width: 6,
              height: 6,
              rx: 1,
              fill: it.color,
              stroke: T.panel,
              "stroke-width": 0.9,
            }),
        ctx.text(it.label, {
          x: U.r2(ix + 23),
          y: U.r2(legendY),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 9.2,
          "font-weight": "600",
          fill: T.ink,
        })
      );
      legRight = ix - 16;
    }

    let badgeCount = 0;
    fc.badgesByRound.forEach((arr) => {
      badgeCount += arr.length;
    });
    if (legRight - plotLeft > 190) {
      svg.add(
        ctx.text(
          badgeCount > 0
            ? "Aligned to Panel A rounds · " + badgeCount + " inflection badge(s)"
            : "Aligned round-for-round with Panel A",
          {
            x: U.r2(plotLeft),
            y: U.r2(legendY),
            dy: "0.35em",
            className: "k-mono",
            "font-size": 8.6,
            fill: T.inkDim,
          }
        )
      );
    }

    colLayouts.forEach((colL) => {
      svg.add(
        ctx.el("line", {
          x1: U.r2(colL.cx),
          y1: U.r2(plotTop),
          x2: U.r2(colL.cx),
          y2: U.r2(plotBot),
          stroke: colL.isNow ? T.cyan : T.grid,
          "stroke-opacity": colL.isNow ? 0.55 : isPaper ? 0.85 : 0.65,
          "stroke-dasharray": colL.isNow ? "4 3" : "2 3",
          "stroke-width": colL.isNow ? 1.2 : 0.8,
        })
      );
      const clickAttrs = fc.selectRoundCb
        ? { className: "k-hit", onClick: () => fc.selectRoundCb(colL.roundIdx) }
        : {};
      svg.add(
        ctx.text(
          colL.roundTag,
          Object.assign(
            {
              x: U.r2(colL.cx),
              y: U.r2(plotBot + 15),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": colL.isNow ? 9.6 : 9,
              "font-weight": colL.isNow || colL.isPivot ? "700" : "500",
              fill: colL.isNow ? T.cyan : colL.isPivot ? T.gold : T.inkMuted,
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

      const kTicks = U.niceTicks(kLo, kHi, 6);
      const kHasQuarter = kTicks.some((tv) => Math.abs(tv * 10 - Math.round(tv * 10)) > 1e-3);
      const kTickDigits = kHasQuarter ? 2 : 1;
      kTicks.forEach((tv) => {
        if (tv < kLo - 1e-6 || tv > kHi + 1e-6) return;
        const ty = mapKY(tv);
        svg.add(
          ctx.el("line", {
            x1: U.r2(plotLeft),
            y1: U.r2(ty),
            x2: U.r2(plotRight),
            y2: U.r2(ty),
            stroke: T.grid,
            "stroke-opacity": isPaper ? 0.85 : 0.65,
            "stroke-dasharray": "2 3",
            "stroke-width": 0.8,
          }),
          ctx.text(U.fmt(tv, kTickDigits), {
            x: U.r2(plotLeft - 8),
            y: U.r2(ty),
            dy: "0.35em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 8.8,
            fill: kColor,
          })
        );
      });

      const leftAxisX = panelX + 17;
      const axisMidY = (plotTop + plotBot) * 0.5;
      svg.add(
        ctx.text("Effective Channels K*(t)  ↓", {
          x: U.r2(leftAxisX),
          y: U.r2(axisMidY),
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": 9.2,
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
        svg.add(
          ctx.el("line", {
            x1: U.r2(plotRight - 4),
            y1: U.r2(ty),
            x2: U.r2(plotRight),
            y2: U.r2(ty),
            stroke: simColor,
            "stroke-opacity": 0.55,
            "stroke-width": 1,
          }),
          ctx.text(U.fmt(tv, 2), {
            x: U.r2(plotRight + 7),
            y: U.r2(ty),
            dy: "0.35em",
            "text-anchor": "start",
            className: "k-mono",
            "font-size": 8.6,
            fill: simColor,
          })
        );
      });

      const rightAxisX = panelX + panelW - 15;
      const axisMidY = (plotTop + plotBot) * 0.5;
      svg.add(
        ctx.text("Mean Active Cosine Sim.  ↑", {
          x: U.r2(rightAxisX),
          y: U.r2(axisMidY),
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": 9.2,
          "font-weight": "700",
          fill: simColor,
          transform: "rotate(90 " + U.r2(rightAxisX) + " " + U.r2(axisMidY) + ")",
        })
      );

      const simCoords = simPts.map((p) => [p.colL.cx, mapSimY(p.val)]);
      if (simCoords.length >= 2) {
        svg.add(
          ctx.el("path", {
            d: U.polylinePath(simCoords),
            fill: "none",
            stroke: simColor,
            "stroke-width": 2.0,
            "stroke-dasharray": "6 4",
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
        svg.add(
          ctx.el(
            "rect",
            Object.assign(
              {
                x: U.r2(sx - 3.6),
                y: U.r2(sy - 3.6),
                width: 7.2,
                height: 7.2,
                rx: 1.2,
                fill: simColor,
                stroke: T.panel,
                "stroke-width": 1.3,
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
        svg.add(
          ctx.el("path", {
            d: U.polylinePath(kCoords),
            fill: "none",
            stroke: kColor,
            "stroke-width": 2.4,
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
          svg.add(
            ctx.el("circle", {
              cx: U.r2(kx),
              cy: U.r2(ky),
              r: 9,
              fill: kColor,
              "fill-opacity": 0.18,
            })
          );
        }
        svg.add(
          ctx.el(
            "circle",
            Object.assign(
              {
                cx: U.r2(kx),
                cy: U.r2(ky),
                r: isNow ? 5.5 : 4.5,
                fill: kColor,
                stroke: T.panel,
                "stroke-width": 1.7,
              },
              clickAttrs
            )
          )
        );

        const bTags = fc.badgesByRound.get(p.colL.roundIdx) || [];
        const tagStr =
          "K*=" + U.fmt(p.val, 2) + (bTags.length ? " (" + bTags.join(" ") + ")" : "");
        const fs = kPts.length > 10 ? 7.6 : 8.4;
        const lw = Math.ceil(measurePx(tagStr, fs, true, true) + 6);
        const lh = 13;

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

        const candYs = preferBelow ? [ky + 16, ky - 15] : [ky - 15, ky + 16];
        let chosen = null;
        for (let ci = 0; ci < candYs.length; ci++) {
          const cy = U.clamp(candYs[ci], plotTop + 9, plotBot - 9);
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
          const cy = U.clamp(candYs[0], plotTop + 9, plotBot - 9);
          const lx = U.clamp(kx - lw / 2, plotLeft + 3, plotRight - lw - 3);
          chosen = { box: { x: lx, y: cy - lh / 2, w: lw, h: lh }, cx: lx + lw / 2, cy };
        }

        if (chosen) {
          placedLbls.push(chosen.box);
          svg.add(
            ctx.el("rect", {
              x: U.r2(chosen.box.x),
              y: U.r2(chosen.box.y),
              width: U.r2(chosen.box.w),
              height: U.r2(chosen.box.h),
              rx: 3,
              fill: T.panelInset,
              "fill-opacity": 0.94,
            }),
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
  }

  function renderDossier(ctx, svg, width, height, fc, isPaper) {
    const mustInclude = [0, fc.nowColIdx, Math.max(0, fc.columns.length - 1)].concat(fc.pivotColIndices);
    const displayIndices = U.sampleIndices(fc.columns.length, 12, mustInclude);
    const displayedCols = displayIndices.map((ci) => ({ colIdx: ci, col: fc.columns[ci] }));

    svg.add(
      U.drawHeader(
        ctx,
        width,
        "Alluvial Faction-Flow & Coalition Dynamics",
        buildHeaderSubtitle(fc, displayedCols.length),
        buildHeaderBadges(fc, displayedCols.length)
      )
    );

    if (!displayedCols.length) {
      svg.add(
        U.drawEmptyState(ctx, 24, 78, width - 48, height - 102, "No coalition flow columns available")
      );
      return svg;
    }

    const padX = 24;
    const panelW = width - padX * 2;
    const panelATop = 78;
    const bottomPad = 24;
    const gapY = 16;
    const availTotal = height - panelATop - bottomPad - gapY;
    const panelBH =
      height === 1040 ? 252 : Math.round(U.clamp(availTotal * 0.273, 210, 275));
    const panelAH = availTotal - panelBH;
    const panelBTop = panelATop + panelAH + gapY;

    svg.add(
      U.drawPanel(ctx, padX, panelATop, panelW, panelAH, {
        title: "A. ALLUVIAL FACTION-FLOW TIMELINE",
        rightText: fc.focusSet.size
          ? fc.focusSet.size + " speaker path(s) focused"
          : "Merges (Collection) · Splits (Divergence) · Wedge Concepts & Medoid Claims",
        rightColor: fc.focusSet.size ? T.gold : T.inkMuted,
      })
    );

    const stageX = padX + 12;
    const stageY = panelATop + 36;
    const stageW = panelW - 24;
    const legendStripH = 32;
    const stageH = Math.max(200, panelAH - 42 - legendStripH);

    svg.add(
      ctx.el("rect", {
        x: U.r2(stageX),
        y: U.r2(stageY),
        width: U.r2(stageW),
        height: U.r2(stageH),
        rx: 6,
        fill: T.panelInset,
        stroke: T.border,
        "stroke-opacity": 0.65,
        "stroke-width": 0.9,
      })
    );

    const nDisp = displayedCols.length;
    const plotLeft = padX + 66;
    const plotRight = width - padX - 66;
    const plotW = Math.max(200, plotRight - plotLeft);
    const edgePad = nDisp <= 3 ? 130 : nDisp <= 5 ? 66 : 16;
    const xLeft = plotLeft + edgePad;
    const xRight = plotRight - edgePad;
    const colStep = nDisp > 1 ? (xRight - xLeft) / (nDisp - 1) : 0;
    const maxSafeW = Math.max(44, (xLeft - (stageX + 8)) * 2);
    const blockW =
      nDisp === 1
        ? Math.min(220, plotW * 0.42)
        : Math.min(
            158,
            maxSafeW,
            Math.max(46, Math.floor(colStep * (nDisp <= 7 ? 0.72 : 0.67)))
          );

    const colCenterX = displayedCols.map((_, di) =>
      nDisp === 1 ? plotLeft + plotW * 0.5 : xLeft + di * colStep
    );

    const headerPillY = stageY + 19;
    const flowTop = stageY + 42;
    const flowBot = stageY + stageH - 12;
    const flowH = Math.max(150, flowBot - flowTop);

    const colLayouts = computeDossierLayouts(
      displayedCols,
      colCenterX,
      blockW,
      flowTop,
      flowH,
      fc
    );

    colLayouts.forEach((colL) => {
      if (colL.isNow) {
        svg.add(
          ctx.el("line", {
            x1: U.r2(colL.cx),
            y1: U.r2(headerPillY + 12),
            x2: U.r2(colL.cx),
            y2: U.r2(flowBot + 4),
            stroke: T.cyan,
            "stroke-opacity": 0.28,
            "stroke-dasharray": "4 3",
            "stroke-width": 1.1,
          })
        );
      }
    });

    drawPerSpeakerRibbons(ctx, svg, colLayouts, fc, isPaper);

    const nodeLayer = ctx.el("g", {});
    colLayouts.forEach((colL) => {
      const kStr = colL.kStar != null ? U.fmt(colL.kStar, 2) : null;
      const pillFs = nDisp <= 7 ? 9.1 : nDisp <= 10 ? 8.2 : 7.6;
      let pillLabel = colL.roundTag;
      if (kStr) {
        if (nDisp <= 8) pillLabel = colL.roundTag + " (K*=" + kStr + ")";
        else if (nDisp <= 11) pillLabel = colL.roundTag + "·" + kStr;
      }
      const maxPillW = nDisp > 1 ? Math.max(40, colStep - 6) : 160;
      const pillText = fitLinePx(pillLabel, maxPillW - 10, pillFs, true, true);
      const pillW = Math.min(
        maxPillW,
        Math.max(Math.min(blockW, maxPillW), Math.ceil(measurePx(pillText, pillFs, true, true) + 14))
      );
      const pillH = 22;
      const pillClick = fc.selectRoundCb
        ? { className: "k-hit", onClick: () => fc.selectRoundCb(colL.roundIdx) }
        : {};

      const pillFill = colL.isNow
        ? U.blendHex(T.panel, T.cyan, isPaper ? 0.14 : 0.24)
        : T.panelAlt;
      const pillStroke = colL.isNow ? T.cyan : colL.isPivot ? T.gold : T.border;

      const hdrKids = [
        ctx.el("rect", {
          x: U.r2(colL.cx - pillW / 2),
          y: U.r2(headerPillY - pillH / 2),
          width: U.r2(pillW),
          height: pillH,
          rx: 5,
          fill: pillFill,
          stroke: pillStroke,
          "stroke-width": colL.isNow ? 1.4 : 0.95,
        }),
        ctx.text(pillText, {
          x: U.r2(colL.cx),
          y: U.r2(headerPillY),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": pillFs,
          "font-weight": "700",
          fill: colL.isNow ? T.cyan : colL.isPivot ? T.gold : T.inkStrong,
        }),
      ];
      if (colL.isPivot) {
        hdrKids.push(
          ctx.el("circle", {
            cx: U.r2(colL.cx + pillW / 2 - 5),
            cy: U.r2(headerPillY - pillH / 2 + 5),
            r: 2.6,
            fill: T.gold,
          })
        );
      }
      nodeLayer.add(ctx.el("g", pillClick, hdrKids));

      colL.blockList.forEach((b) => {
        nodeLayer.add(drawDossierFactionBox(ctx, b, colL, fc, isPaper));
      });
    });

    svg.add(nodeLayer);

    drawSpeakerLegendStrip(
      ctx,
      svg,
      fc,
      padX + panelW * 0.5,
      panelATop + panelAH - 18,
      panelW - 40
    );

    drawSynchronizedPanelB(
      ctx,
      svg,
      padX,
      panelBTop,
      panelW,
      panelBH,
      colLayouts,
      plotLeft,
      plotRight,
      fc,
      isPaper
    );

    return svg;
  }

  function renderCompact(ctx, svg, width, height, fc, isPaper) {
    const mustInclude = [0, fc.nowColIdx, Math.max(0, fc.columns.length - 1)].concat(fc.pivotColIndices);
    const displayIndices = U.sampleIndices(fc.columns.length, 14, mustInclude);
    const displayedCols = displayIndices.map((ci) => ({ colIdx: ci, col: fc.columns[ci] }));

    svg.add(
      U.drawHeader(
        ctx,
        width,
        "Alluvial Faction-Flow & Coalition Dynamics",
        buildHeaderSubtitle(fc, displayedCols.length),
        buildHeaderBadges(fc, displayedCols.length)
      )
    );

    if (!displayedCols.length) {
      svg.add(
        U.drawEmptyState(ctx, 24, 78, width - 48, height - 102, "No coalition flow columns available")
      );
      return svg;
    }

    const padX = 24;
    const topY = 74;
    const bottomPad = 20;
    const inspH = 104;
    const gapY = 12;
    const panelW = width - padX * 2;
    const mainH = height - topY - bottomPad - inspH - gapY;

    svg.add(
      U.drawPanel(ctx, padX, topY, panelW, mainH, {
        title: "COALITION TRANSITION FLOW",
        rightText: fc.focusSet.size
          ? fc.focusSet.size + " speaker path(s) highlighted"
          : "Click round header to seek · Click speaker to focus",
        rightColor: fc.focusSet.size ? T.gold : T.inkMuted,
      })
    );

    const chartX = padX + 40;
    const chartW = panelW - 80;
    const headerRowY = topY + 50;
    const flowTop = topY + 94;
    const flowBot = topY + mainH - 56;
    const flowH = Math.max(150, flowBot - flowTop);

    const nDisp = displayedCols.length;
    const nodeW = nDisp <= 6 ? 38 : nDisp <= 10 ? 30 : 22;
    const xStep = nDisp > 1 ? (chartW - nodeW) / (nDisp - 1) : 0;
    const colCenterX = displayedCols.map((_, di) =>
      nDisp === 1 ? chartX + chartW * 0.5 : chartX + nodeW * 0.5 + di * xStep
    );

    const colLayouts = computeDossierLayouts(
      displayedCols,
      colCenterX,
      nodeW,
      flowTop,
      flowH,
      fc
    );

    drawPerSpeakerRibbons(ctx, svg, colLayouts, fc, isPaper);

    const nodeLayer = ctx.el("g", {});
    const topicLabels = [];

    colLayouts.forEach((colL) => {
      const cxMid = colL.cx;
      const seekAttrs = fc.selectRoundCb
        ? { className: "k-hit", onClick: () => fc.selectRoundCb(colL.roundIdx) }
        : {};

      const hdrKids = [];
      if (colL.isNow || colL.isPivot) {
        hdrKids.push(
          ctx.el("rect", {
            x: U.r2(cxMid - 22),
            y: U.r2(headerRowY - 10),
            width: 44,
            height: 20,
            rx: 5,
            fill: colL.isNow
              ? U.blendHex(T.panel, T.cyan, isPaper ? 0.14 : 0.22)
              : T.panelAlt,
            stroke: colL.isNow ? T.cyan : T.gold,
            "stroke-width": colL.isNow ? 1.3 : 1,
          })
        );
      }
      hdrKids.push(
        ctx.text(colL.roundTag, {
          x: U.r2(cxMid),
          y: U.r2(headerRowY),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": colL.isNow ? 10 : 9.2,
          "font-weight": colL.isNow || colL.isPivot ? "700" : "600",
          fill: colL.isNow ? T.cyan : colL.isPivot ? T.gold : T.inkMuted,
        })
      );
      if (colL.kStar != null && nDisp <= 11) {
        hdrKids.push(
          ctx.text("K*=" + U.fmt(colL.kStar, 2), {
            x: U.r2(cxMid),
            y: U.r2(headerRowY + 17),
            dy: "0.35em",
            "text-anchor": "middle",
            className: "k-mono",
            "font-size": 7.8,
            fill: T.inkDim,
          })
        );
      }
      if (colL.isPivot) {
        hdrKids.push(
          ctx.el("circle", {
            cx: U.r2(cxMid + 17),
            cy: U.r2(headerRowY - 5.5),
            r: 2.3,
            fill: T.gold,
          })
        );
      }
      nodeLayer.add(ctx.el("g", seekAttrs, hdrKids));

      if (colL.isNow) {
        nodeLayer.add(
          ctx.el("line", {
            x1: U.r2(cxMid),
            y1: U.r2(flowTop - 8),
            x2: U.r2(cxMid),
            y2: U.r2(flowBot + 8),
            stroke: T.cyan,
            "stroke-opacity": 0.28,
            "stroke-dasharray": "3 3",
            "stroke-width": 1,
          })
        );
      }

      colL.blockList.forEach((b, bi) => {
        const dimmed = fc.focusSet.size > 0 && !b.hasFocus;
        const clickAttrs = fc.selectRoundCb
          ? { className: "k-hit", onClick: () => fc.selectRoundCb(colL.roundIdx) }
          : {};
        const fillCol = U.blendHex(T.panel, b.accent, isPaper ? 0.14 : 0.28);
        const inkCol = isPaper ? U.blendHex(b.accent, T.inkStrong, 0.35) : T.inkStrong;
        const bKids = [
          ctx.el("rect", {
            x: U.r2(b.x),
            y: U.r2(b.y),
            width: U.r2(b.w),
            height: U.r2(b.h),
            rx: 4.5,
            fill: fillCol,
            "fill-opacity": dimmed ? 0.3 : 0.96,
            stroke: b.hasFocus ? T.inkStrong : b.accent,
            "stroke-opacity": dimmed ? 0.28 : 0.9,
            "stroke-width": b.hasFocus ? 1.8 : b.cl.badge_id != null ? 1.6 : 1.1,
          }),
        ];
        if (b.h >= 20) {
          const badgeTxt = b.cl.badge_id != null ? "#" + b.cl.badge_id + "·" + b.members.length : String(b.members.length);
          bKids.push(
            ctx.text(fitLinePx(badgeTxt, b.w - 4, 8.6, true, true), {
              x: U.r2(b.x + b.w / 2),
              y: U.r2(b.y + b.h / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 8.6,
              "font-weight": "700",
              fill: inkCol,
              opacity: dimmed ? 0.45 : 0.98,
            })
          );
        }
        nodeLayer.add(ctx.el("g", clickAttrs, bKids));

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
            y: isTopBlock ? flowTop - 13 : flowBot + 13,
            text: U.trunc(lbl, 18),
            color: b.accent,
            anchor: isFirst ? "start" : isLast ? "end" : "middle",
            edgeX: isFirst ? b.x : isLast ? b.x + b.w : b.x + b.w / 2,
            dimmed,
          });
        }
      });
    });

    svg.add(nodeLayer);

    const placedTopBoxes = [];
    topicLabels.forEach((it) => {
      const pw = Math.ceil(measurePx(it.text, 8.8, false, true) + 12);
      const ph = 15;
      const rawX =
        it.anchor === "start" ? it.edgeX : it.anchor === "end" ? it.edgeX - pw : it.edgeX - pw / 2;
      const lx = U.clamp(rawX, padX + 12, padX + panelW - pw - 12);
      const ly = it.y - ph / 2;
      const box = { x: lx, y: ly, w: pw, h: ph };
      const collides = placedTopBoxes.some(
        (b) =>
          !(
            box.x + box.w + 4 <= b.x ||
            b.x + b.w + 4 <= box.x ||
            box.y + box.h + 2 <= b.y ||
            b.y + b.h + 2 <= box.y
          )
      );
      if (collides) return;
      placedTopBoxes.push(box);
      svg.add(
        ctx.el("rect", {
          x: U.r2(lx),
          y: U.r2(ly),
          width: U.r2(pw),
          height: ph,
          rx: 3,
          fill: T.panel,
          "fill-opacity": it.dimmed ? 0.4 : 0.94,
          stroke: it.color,
          "stroke-opacity": it.dimmed ? 0.2 : 0.6,
          "stroke-width": 0.9,
        }),
        ctx.text(it.text, {
          x: U.r2(lx + pw / 2),
          y: U.r2(ly + ph / 2),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": 8.8,
          "font-weight": "600",
          fill: isPaper ? U.blendHex(it.color, T.inkStrong, 0.3) : it.color,
          opacity: it.dimmed ? 0.45 : 0.98,
        })
      );
    });

    drawSpeakerLegendStrip(
      ctx,
      svg,
      fc,
      padX + panelW * 0.5,
      topY + mainH - 16,
      panelW - 36
    );

    const activeCol = fc.columns[fc.nowColIdx] || fc.columns[fc.columns.length - 1] || {};
    const activeClusters = Array.isArray(activeCol.clusters) ? activeCol.clusters : [];
    const activeTag = formatRoundTag(activeCol.round_id, fc.nowColIdx);
    const inspY = topY + mainH + gapY;
    svg.add(
      U.drawPanel(ctx, padX, inspY, panelW, inspH, {
        title: "ACTIVE ROUND FACTIONS (" + activeTag + ")",
        rightText: activeClusters.length + " faction(s)",
        rightColor: T.cyan,
      })
    );

    const shownCl = activeClusters.slice(0, 4);
    if (shownCl.length) {
      const cGap = 10;
      const cw = (panelW - 28 - cGap * (shownCl.length - 1)) / shownCl.length;
      const cy = inspY + 36;
      const ch = inspH - 46;
      shownCl.forEach((cl, idx) => {
        const cx = padX + 14 + idx * (cw + cGap);
        const members = extractMembers(cl);
        const isOrtho = isOrthogonalCluster(cl, members, fc.orthoSpeakerId);
        const col = factionAccent(cl, isOrtho);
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
        const rightW = measurePx(badgeRight, 8.6, true, true) + 12;
        const titleTxt = fitLinePx(
          badgePrefix + (cl.topic || cl.label || "Faction " + (idx + 1)),
          Math.max(40, cw - 18 - rightW),
          10,
          false,
          true
        );

        svg.add(
          ctx.el("rect", {
            x: U.r2(cx),
            y: U.r2(cy),
            width: U.r2(cw),
            height: U.r2(ch),
            rx: 6,
            fill: T.panelInset,
            stroke: col,
            "stroke-opacity": 0.45,
            "stroke-width": 0.95,
          }),
          ctx.el("rect", {
            x: U.r2(cx),
            y: U.r2(cy),
            width: 3.2,
            height: U.r2(ch),
            rx: 1.5,
            fill: col,
          }),
          ctx.text(titleTxt, {
            x: U.r2(cx + 10),
            y: U.r2(cy + 14),
            className: "k-sans",
            "font-size": 10,
            "font-weight": "700",
            fill: T.inkStrong,
          }),
          ctx.text(badgeRight, {
            x: U.r2(cx + cw - 8),
            y: U.r2(cy + 14),
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 8.6,
            "font-weight": "600",
            fill: col,
          }),
          ctx.text(fitLinePx(claim, cw - 18, 9.1, false, false), {
            x: U.r2(cx + 10),
            y: U.r2(cy + 31),
            className: "k-sans",
            "font-size": 9.1,
            fill: T.inkMuted,
          }),
          metaLine
            ? ctx.text(fitLinePx(metaLine, cw - 18, 8.4, true, false), {
                x: U.r2(cx + 10),
                y: U.r2(cy + 47),
                className: "k-mono",
                "font-size": 8.4,
                fill: T.inkDim,
              })
            : null
        );
      });
    }

    return svg;
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const width = U.safeNum(cfg.width, 1200);
    const isDossierOpt = String(cfg.density || "").toLowerCase() === "dossier";
    const height = U.safeNum(cfg.height, isDossierOpt ? 1040 : 760);
    const isDossier = isDossierOpt || height >= 920;
    const isPaper = T.name === "paper";

    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height);
    const fc = buildFlowContext(bundle, state, isPaper);

    return isDossier
      ? renderDossier(ctx, svg, width, height, fc, isPaper)
      : renderCompact(ctx, svg, width, height, fc, isPaper);
  }

  return { render };
});
