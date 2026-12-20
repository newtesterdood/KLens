(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.paths = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
  const T = Svg.THEME;
  const U = Svg.util;

  function isPaperTheme() {
    return T.name === "paper";
  }

  function toneText(color) {
    if (!color) return T.ink;
    return isPaperTheme() ? U.blendHex(color, T.inkStrong, 0.22) : color;
  }

  function tintFill(color, paperAmt, darkAmt) {
    return isPaperTheme()
      ? U.blendHex(T.bg, color, paperAmt != null ? paperAmt : 0.06)
      : U.blendHex(T.panelInset, color, darkAmt != null ? darkAmt : 0.12);
  }

  function speakerColorForTheme(rawColor, idx, isOrtho, hasOrtho) {
    if (isOrtho) return T.rose;
    const roseLow = String(T.rose || "").toLowerCase();
    const pool = hasOrtho
      ? T.palette.filter((c) => String(c).toLowerCase() !== roseLow)
      : T.palette;
    const safePool = pool.length ? pool : T.palette;
    const palCol = safePool[Math.abs(idx || 0) % safePool.length];
    if (isPaperTheme()) return palCol;
    if (rawColor && (!hasOrtho || String(rawColor).toLowerCase() !== roseLow)) return rawColor;
    return palCol;
  }

  function fmtRound(val, fallbackIdx) {
    if (val == null) return "R" + (fallbackIdx + 1);
    const s = String(val).trim();
    if (!s) return "R" + (fallbackIdx + 1);
    return /^[0-9]+$/.test(s) ? "R" + s : s;
  }

  function textWidth(str, fs, isMono, isBold) {
    return U.approxTextWidth(str, fs, isMono) * (isBold ? 1.09 : 1.03);
  }

  function truncToWidth(str, maxW, fs, isMono, isBold) {
    const clean = String(str == null ? "" : str).replace(/\s+/g, " ").trim();
    if (!clean || maxW <= 0) return "";
    if (textWidth(clean, fs, isMono, isBold) <= maxW) return clean;
    const ellW = textWidth("…", fs, isMono, isBold);
    let lo = 0;
    let hi = clean.length;
    while (lo < hi) {
      const mid = (lo + hi + 1) >> 1;
      if (textWidth(clean.slice(0, mid), fs, isMono, isBold) + ellW <= maxW) lo = mid;
      else hi = mid - 1;
    }
    return lo <= 0 ? "…" : clean.slice(0, lo).replace(/[.,;:\s]+$/, "") + "…";
  }

  function wrapToWidth(str, maxW, fs, isMono, isBold, maxLines) {
    const clean = String(str == null ? "" : str).replace(/\s+/g, " ").trim();
    if (!clean || maxLines <= 0 || maxW <= 0) return [];
    const words = clean.split(" ");
    const lines = [];
    let cur = "";
    for (let i = 0; i < words.length; i++) {
      const w = words[i];
      const next = cur ? cur + " " + w : w;
      if (textWidth(next, fs, isMono, isBold) <= maxW) {
        cur = next;
      } else {
        if (lines.length === maxLines - 1) {
          const rest = (cur ? cur + " " : "") + words.slice(i).join(" ");
          lines.push(truncToWidth(rest, maxW, fs, isMono, isBold));
          return lines;
        }
        if (cur) {
          lines.push(cur);
          cur = textWidth(w, fs, isMono, isBold) <= maxW ? w : truncToWidth(w, maxW, fs, isMono, isBold);
        } else {
          lines.push(truncToWidth(w, maxW, fs, isMono, isBold));
          cur = "";
        }
      }
    }
    if (cur && lines.length < maxLines) lines.push(cur);
    return lines;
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

  function drawOrthoX(ctx, cx, cy, r, color, alpha) {
    const a = U.r2(alpha == null ? 1 : alpha);
    const x1 = U.r2(cx - r);
    const x2 = U.r2(cx + r);
    const y1 = U.r2(cy - r);
    const y2 = U.r2(cy + r);
    return ctx.el("g", {}, [
      ctx.el("circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(r + 5.2),
        fill: color,
        "fill-opacity": U.r2(a * 0.16),
        stroke: color,
        "stroke-opacity": U.r2(a * 0.45),
        "stroke-width": 1.1,
      }),
      ctx.el("line", {
        x1,
        y1,
        x2,
        y2,
        stroke: T.bg,
        "stroke-opacity": U.r2(a * 0.92),
        "stroke-width": 4.8,
        "stroke-linecap": "round",
      }),
      ctx.el("line", {
        x1,
        y1: y2,
        x2,
        y2: y1,
        stroke: T.bg,
        "stroke-opacity": U.r2(a * 0.92),
        "stroke-width": 4.8,
        "stroke-linecap": "round",
      }),
      ctx.el("line", {
        x1,
        y1,
        x2,
        y2,
        stroke: color,
        "stroke-opacity": a,
        "stroke-width": 2.6,
        "stroke-linecap": "round",
      }),
      ctx.el("line", {
        x1,
        y1: y2,
        x2,
        y2: y1,
        stroke: color,
        "stroke-opacity": a,
        "stroke-width": 2.6,
        "stroke-linecap": "round",
      }),
    ]);
  }

  function drawArrowhead(ctx, p0, p1, color, alpha, shrinkPx, size) {
    const dx = p1[0] - p0[0];
    const dy = p1[1] - p0[1];
    const len = Math.hypot(dx, dy);
    if (len < shrinkPx + size + 3) return null;
    const ang = Math.atan2(dy, dx);
    const tipX = p1[0] - Math.cos(ang) * shrinkPx;
    const tipY = p1[1] - Math.sin(ang) * shrinkPx;
    const spread = 0.46;
    const lx = tipX - Math.cos(ang - spread) * size;
    const ly = tipY - Math.sin(ang - spread) * size;
    const rx = tipX - Math.cos(ang + spread) * size;
    const ry = tipY - Math.sin(ang + spread) * size;
    return ctx.el("polygon", {
      points:
        U.r2(tipX) +
        "," +
        U.r2(tipY) +
        " " +
        U.r2(lx) +
        "," +
        U.r2(ly) +
        " " +
        U.r2(rx) +
        "," +
        U.r2(ry),
      fill: color,
      "fill-opacity": U.r2(alpha),
    });
  }

  function boxOverlapArea(a, b, pad) {
    const p = pad || 0;
    const ox = Math.min(a.x + a.w + p, b.x + b.w + p) - Math.max(a.x - p, b.x - p);
    if (ox <= 0) return 0;
    const oy = Math.min(a.y + a.h + p, b.y + b.h + p) - Math.max(a.y - p, b.y - p);
    return oy > 0 ? ox * oy : 0;
  }

  function placeItemsNoOverlap(items, bounds, obstacles, pad) {
    const gap = pad == null ? 3 : pad;
    const minX = bounds.x + 3;
    const minY = bounds.y + 3;
    const maxX = bounds.x + bounds.w - 3;
    const maxY = bounds.y + bounds.h - 3;
    const obs = Array.isArray(obstacles) ? obstacles.slice() : [];
    const ordered = (items || [])
      .filter((it) => it && Number.isFinite(it.x) && Number.isFinite(it.y) && it.text)
      .slice()
      .sort((a, b) => U.safeNum(b.priority, 0) - U.safeNum(a.priority, 0));

    const placed = [];
    const rings = [0, 12, 24, 38];
    const dirs = [
      [1, 0],
      [-1, 0],
      [0, -1],
      [0, 1],
      [0.82, -0.82],
      [-0.82, -0.82],
      [0.82, 0.82],
      [-0.82, 0.82],
    ];

    for (let i = 0; i < ordered.length; i++) {
      const it = ordered[i];
      const fs = U.safeNum(it.fontSize, 9.8);
      const w =
        it.fixedW != null
          ? it.fixedW
          : Math.ceil(textWidth(it.text, fs, !!it.mono, !!it.bold) + U.safeNum(it.padX, 9));
      const h = it.fixedH != null ? it.fixedH : Math.ceil(fs + U.safeNum(it.padY, 6));
      const r = U.safeNum(it.radius, 7);

      let chosen = null;
      let fallback = null;
      let bestPenalty = Infinity;

      for (let ri = 0; ri < rings.length && !chosen; ri++) {
        const dist = r + 5 + rings[ri];
        for (let di = 0; di < dirs.length; di++) {
          const [ux, uy] = dirs[di];
          const cx = it.x + ux * (dist + (ux !== 0 ? w * 0.5 : 0));
          const cy = it.y + uy * (dist + (uy !== 0 ? h * 0.5 : 0));
          const bx = U.clamp(cx - w * 0.5, minX, Math.max(minX, maxX - w));
          const by = U.clamp(cy - h * 0.5, minY, Math.max(minY, maxY - h));
          const box = { x: bx, y: by, w, h };

          let overlap = 0;
          for (let j = 0; j < obs.length; j++) {
            overlap += boxOverlapArea(box, obs[j], 2) * 3;
          }
          for (let j = 0; j < placed.length; j++) {
            overlap += boxOverlapArea(box, placed[j].box, gap);
          }

          if (overlap === 0) {
            chosen = { item: it, box, lx: bx, ly: by, w, h };
            break;
          }
          const pen = overlap * 10 + Math.hypot(bx + w * 0.5 - it.x, by + h * 0.5 - it.y) * 0.15;
          if (pen < bestPenalty) {
            bestPenalty = pen;
            fallback = { item: it, box, lx: bx, ly: by, w, h };
          }
        }
      }

      if (chosen) {
        placed.push(chosen);
      } else if (it.required && fallback) {
        placed.push(fallback);
      }
    }

    for (let iter = 0; iter < 14; iter++) {
      let moved = false;
      for (let i = 0; i < placed.length; i++) {
        const a = placed[i].box;
        for (let j = i + 1; j < placed.length; j++) {
          const b = placed[j].box;
          if (boxOverlapArea(a, b, gap) <= 0) continue;
          const acx = a.x + a.w * 0.5;
          const acy = a.y + a.h * 0.5;
          const bcx = b.x + b.w * 0.5;
          const bcy = b.y + b.h * 0.5;
          const dx = bcx - acx;
          const dy = bcy - acy;
          const ox = (a.w + b.w) * 0.5 + gap - Math.abs(dx);
          const oy = (a.h + b.h) * 0.5 + gap - Math.abs(dy);
          if (ox <= 0 || oy <= 0) continue;
          moved = true;
          if (oy <= ox) {
            const sgn = dy >= 0 ? 1 : -1;
            const shift = oy * 0.52;
            a.y = U.clamp(a.y - sgn * shift, minY, Math.max(minY, maxY - a.h));
            b.y = U.clamp(b.y + sgn * shift, minY, Math.max(minY, maxY - b.h));
          } else {
            const sgn = dx >= 0 ? 1 : -1;
            const shift = ox * 0.52;
            a.x = U.clamp(a.x - sgn * shift, minX, Math.max(minX, maxX - a.w));
            b.x = U.clamp(b.x + sgn * shift, minX, Math.max(minX, maxX - b.w));
          }
        }
        for (let k = 0; k < obs.length; k++) {
          const o = obs[k];
          if (boxOverlapArea(a, o, 2) <= 0) continue;
          moved = true;
          const pushLeft = o.x - a.w - 3;
          const pushDown = o.y + o.h + 3;
          if (pushLeft >= minX) a.x = pushLeft;
          else if (pushDown + a.h <= maxY) a.y = pushDown;
        }
        placed[i].lx = a.x;
        placed[i].ly = a.y;
      }
      if (!moved) break;
    }

    return placed;
  }

  function spreadVerticalLabels(entries, minY, maxY, minGap) {
    if (!entries.length) return [];
    const sorted = entries
      .slice()
      .sort((a, b) => a.yRaw - b.yRaw)
      .map((e) => Object.assign({}, e, { y: U.clamp(e.yRaw, minY, maxY) }));

    const maxPossibleGap =
      sorted.length > 1 ? Math.min(minGap, (maxY - minY) / (sorted.length - 1)) : minGap;
    const gap = Math.max(9.5, maxPossibleGap);

    for (let pass = 0; pass < 6; pass++) {
      for (let i = 1; i < sorted.length; i++) {
        if (sorted[i].y - sorted[i - 1].y < gap) {
          sorted[i].y = sorted[i - 1].y + gap;
        }
      }
      if (sorted[sorted.length - 1].y > maxY) {
        sorted[sorted.length - 1].y = maxY;
      }
      for (let i = sorted.length - 2; i >= 0; i--) {
        if (sorted[i + 1].y - sorted[i].y < gap) {
          sorted[i].y = sorted[i + 1].y - gap;
        }
      }
      if (sorted[0].y < minY) {
        sorted[0].y = minY;
      }
    }
    return sorted;
  }

  function normalizeClusterEvents(rawClusterInf, rawFallbackInf, rounds) {
    if (Array.isArray(rawClusterInf) && rawClusterInf.length) {
      return rawClusterInf.slice(0, 5).map((ev, idx) => {
        const membersArr = Array.isArray(ev.members) ? ev.members : [];
        const shortMembers = Array.isArray(ev.short_members)
          ? ev.short_members.join(", ")
          : String(ev.short_members || membersArr.join(", "));
        const rawType = String(ev.event_type || (ev.is_orthogonal ? "Divergence" : "Collection"));
        const isDiv = rawType.toLowerCase().includes("diverg") || !!ev.is_orthogonal;
        const rIdx = ev.round_idx != null ? Number(ev.round_idx) : ev.round_index != null ? Number(ev.round_index) : 0;
        const rVal = ev.round != null ? ev.round : rounds[rIdx];
        return {
          badgeId: ev.badge_id != null ? Number(ev.badge_id) : idx + 1,
          roundIdx: rIdx,
          roundLabel: fmtRound(rVal, rIdx),
          eventType: isDiv ? "Divergence" : "Collection",
          isDivergence: isDiv,
          isOrthogonal: !!ev.is_orthogonal,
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
      out.push({
        badgeId: out.length + 1,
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
        angleDeg: inf.angle_deg != null ? Number(inf.angle_deg) : null,
        fromCluster: false,
      });
    }
    return out;
  }

  function renderTrajectoryPlane(ctx, svg, rect, data, opts) {
    const {
      speakerItems,
      centroidPath,
      conceptPins,
      clusterEvents,
      poles,
      pc1Pct,
      pc2Pct,
      rounds,
      startIdx,
      nowIdx,
      focusSet,
      centroidConcept,
      selectRound,
      onFocusSpeaker,
    } = data;

    const isDossier = !!opts.isDossier;
    const px = rect.x;
    const py = rect.y;
    const pw = rect.w;
    const ph = rect.h;
    const rStartLbl = fmtRound(rounds[startIdx], startIdx);
    const rNowLbl = fmtRound(rounds[nowIdx], nowIdx);

    const rightTitleParts = [];
    if (pc1Pct != null) rightTitleParts.push("PC1 " + pc1Pct + "%");
    if (pc2Pct != null) rightTitleParts.push("PC2 " + pc2Pct + "%");
    rightTitleParts.push(rStartLbl + "–" + rNowLbl);

    svg.add(
      U.drawPanel(ctx, px, py, pw, ph, {
        title: isDossier
          ? "A. DIRECTED OPINION PATHS & SEMANTIC LANDMARKS"
          : "2D MANIFOLD TRAJECTORY PLANE",
        rightText: rightTitleParts.join(" · "),
        rightColor: T.cyan,
      })
    );

    let xMin = Infinity;
    let xMax = -Infinity;
    let yMin = Infinity;
    let yMax = -Infinity;
    const includeCoord = (x, y) => {
      if (!Number.isFinite(x) || !Number.isFinite(y)) return;
      if (x < xMin) xMin = x;
      if (x > xMax) xMax = x;
      if (y < yMin) yMin = y;
      if (y > yMax) yMax = y;
    };

    speakerItems.forEach((it) => {
      (it.sp.points || []).forEach((pt) => {
        if (pt.present !== false) includeCoord(Number(pt.x), Number(pt.y));
      });
    });
    centroidPath.forEach((pt) => includeCoord(Number(pt.x), Number(pt.y)));
    clusterEvents.forEach((ev) => {
      if (ev.fromCluster) includeCoord(ev.x, ev.y);
    });

    if (!Number.isFinite(xMin) || !Number.isFinite(yMin)) {
      xMin = -1;
      xMax = 1;
      yMin = -1;
      yMax = 1;
    }

    const baseSpanX = Math.max(0.25, xMax - xMin);
    const baseSpanY = Math.max(0.25, yMax - yMin);
    conceptPins.forEach((pin) => {
      const vx = Number(pin.x);
      const vy = Number(pin.y);
      if (
        Number.isFinite(vx) &&
        Number.isFinite(vy) &&
        vx >= xMin - baseSpanX * 0.35 &&
        vx <= xMax + baseSpanX * 0.35 &&
        vy >= yMin - baseSpanY * 0.35 &&
        vy <= yMax + baseSpanY * 0.35
      ) {
        includeCoord(vx, vy);
      }
    });

    const xPad = Math.max(0.18, (xMax - xMin) * 0.16);
    const yPad = Math.max(0.18, (yMax - yMin) * 0.16);
    xMin -= xPad;
    xMax += xPad;
    yMin -= yPad;
    yMax += yPad;

    const plotX = px + 52;
    const plotY = py + 52;
    const plotW = pw - 70;
    const plotH = ph - 108;

    const mapX = (v) => plotX + ((v - xMin) / (xMax - xMin || 1)) * plotW;
    const mapY = (v) => plotY + plotH - ((v - yMin) / (yMax - yMin || 1)) * plotH;

    svg.add(
      ctx.el("rect", {
        x: U.r2(plotX),
        y: U.r2(plotY),
        width: U.r2(plotW),
        height: U.r2(plotH),
        fill: T.panelInset,
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
      })
    );

    const xTicks = U.niceTicks(xMin, xMax, 6);
    const yTicks = U.niceTicks(yMin, yMax, 5);

    xTicks.forEach((tv) => {
      const gx = mapX(tv);
      if (gx < plotX - 1 || gx > plotX + plotW + 1) return;
      const isZero = Math.abs(tv) < 1e-6;
      svg.add(
        ctx.el("line", {
          x1: U.r2(gx),
          y1: U.r2(plotY),
          x2: U.r2(gx),
          y2: U.r2(plotY + plotH),
          stroke: isZero ? T.hairline : T.grid,
          "stroke-opacity": isZero ? 0.38 : 0.72,
          "stroke-width": isZero ? 1.05 : 0.75,
          "stroke-dasharray": isZero ? "4 3" : "2 3",
        }),
        ctx.text(U.fmtCompact(tv), {
          x: U.r2(gx),
          y: U.r2(plotY + plotH + 14),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.8,
          fill: T.inkDim,
        })
      );
    });

    yTicks.forEach((tv) => {
      const gy = mapY(tv);
      if (gy < plotY - 1 || gy > plotY + plotH + 1) return;
      const isZero = Math.abs(tv) < 1e-6;
      svg.add(
        ctx.el("line", {
          x1: U.r2(plotX),
          y1: U.r2(gy),
          x2: U.r2(plotX + plotW),
          y2: U.r2(gy),
          stroke: isZero ? T.hairline : T.grid,
          "stroke-opacity": isZero ? 0.38 : 0.72,
          "stroke-width": isZero ? 1.05 : 0.75,
          "stroke-dasharray": isZero ? "4 3" : "2 3",
        }),
        ctx.text(U.fmtCompact(tv), {
          x: U.r2(plotX - 7),
          y: U.r2(gy),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.8,
          fill: T.inkDim,
        })
      );
    });

    const poleTop = poles.z_pos || poles.y_pos || poles.pc2_pos || "";
    const poleBot = poles.z_neg || poles.y_neg || poles.pc2_neg || "";
    const poleLeft = poles.x_neg || poles.pc1_neg || "";
    const poleRight = poles.x_pos || poles.pc1_pos || "";
    const halfPoleMaxW = plotW * 0.46;

    if (poleTop) {
      const topStr =
        "↑ " + poleTop + (pc2Pct != null ? " (PC2 " + pc2Pct + "%)" : "");
      svg.add(
        ctx.text(truncToWidth(topStr, plotW - 16, 9.2, true, false), {
          x: U.r2(plotX + plotW / 2),
          y: U.r2(plotY - 8),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 9.2,
          fill: toneText(T.cyan),
        })
      );
    }
    if (poleLeft) {
      svg.add(
        ctx.text(truncToWidth("← " + poleLeft, halfPoleMaxW, 9.0, true, false), {
          x: U.r2(plotX),
          y: U.r2(plotY + plotH + 31),
          "text-anchor": "start",
          className: "k-mono",
          "font-size": 9.0,
          fill: T.inkMuted,
        })
      );
    }
    if (poleRight) {
      const rStr = poleRight + (pc1Pct != null ? " (PC1 " + pc1Pct + "%)" : "") + " →";
      svg.add(
        ctx.text(truncToWidth(rStr, halfPoleMaxW, 9.0, true, false), {
          x: U.r2(plotX + plotW),
          y: U.r2(plotY + plotH + 31),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 9.0,
          fill: toneText(T.cyan),
        })
      );
    }
    if (poleBot) {
      svg.add(
        ctx.text(truncToWidth("↓ " + poleBot, plotW - 24, 9.0, true, false), {
          x: U.r2(plotX + plotW / 2),
          y: U.r2(plotY + plotH + 46),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 9.0,
          fill: T.inkMuted,
        })
      );
    }

    const legendSorted = speakerItems
      .slice()
      .sort((a, b) => {
        if (a.isOrtho !== b.isOrtho) return a.isOrtho ? -1 : 1;
        if (a.focused !== b.focused) return a.focused ? -1 : 1;
        if (b.spokenCount !== a.spokenCount) return b.spokenCount - a.spokenCount;
        return b.disp - a.disp;
      });
    const legendLimit = 8;
    const legendShown = legendSorted.slice(0, legendLimit);
    const legendOverflow = Math.max(0, legendSorted.length - legendShown.length);
    const showLegend = legendShown.length > 0 && plotW >= 420;
    const legRowH = 14.5;
    const legW = 146;
    const legRowsCount =
      legendShown.length + (legendOverflow > 0 ? 1 : 0) + 2;
    const legH = 18 + legRowsCount * legRowH + 10;
    const legX = plotX + plotW - legW - 8;
    const legY = plotY + 8;
    const legendObstacle = showLegend
      ? { x: legX - 4, y: legY - 4, w: legW + 8, h: legH + 8 }
      : null;

    const clipId = isDossier ? "klens-paths-clip-a" : "klens-paths-clip";
    svg.add(
      ctx.el("defs", {}, [
        ctx.el("clipPath", { id: clipId }, [
          ctx.el("rect", {
            x: U.r2(plotX + 0.5),
            y: U.r2(plotY + 0.5),
            width: U.r2(plotW - 1),
            height: U.r2(plotH - 1),
          }),
        ]),
      ])
    );

    const trailG = ctx.el("g", { "clip-path": "url(#" + clipId + ")" });

    const pinBoxes = legendObstacle ? [legendObstacle] : [];
    const pinG = ctx.el("g", {});
    conceptPins.slice(0, 8).forEach((pin) => {
      const sx = mapX(Number(pin.x));
      const sy = mapY(Number(pin.y));
      if (sx < plotX + 4 || sx > plotX + plotW - 4 || sy < plotY + 4 || sy > plotY + plotH - 4) {
        return;
      }
      pinG.add(
        ctx.el("polygon", {
          points: diamondPoints(sx, sy, 3.6),
          fill: T.inkDim,
          "fill-opacity": isPaperTheme() ? 0.36 : 0.45,
          stroke: T.inkMuted,
          "stroke-opacity": 0.45,
          "stroke-width": 0.8,
        })
      );
      const term = truncToWidth(String(pin.term || ""), 84, 8.5, false, false);
      if (!term) return;
      const pwPin = Math.ceil(textWidth(term, 8.5, false, false) + 10);
      const phPin = 14;
      const pinCands = [
        [sx + 6, sy - phPin * 0.5],
        [sx - pwPin - 6, sy - phPin * 0.5],
        [sx - pwPin * 0.5, sy - phPin - 5],
        [sx - pwPin * 0.5, sy + 5],
      ];
      let pBox = null;
      for (let c = 0; c < pinCands.length; c++) {
        const bx = U.clamp(pinCands[c][0], plotX + 4, plotX + plotW - pwPin - 4);
        const by = U.clamp(pinCands[c][1], plotY + 4, plotY + plotH - phPin - 4);
        const cand = { x: bx, y: by, w: pwPin, h: phPin };
        if (!pinBoxes.some((ob) => boxOverlapArea(cand, ob, 2) > 0)) {
          pBox = cand;
          break;
        }
      }
      if (pBox) {
        pinBoxes.push(pBox);
        pinG.add(
          ctx.el("rect", {
            x: U.r2(pBox.x),
            y: U.r2(pBox.y),
            width: U.r2(pBox.w),
            height: U.r2(pBox.h),
            rx: 3,
            fill: T.panelAlt,
            "fill-opacity": isPaperTheme() ? 0.78 : 0.7,
            stroke: T.border,
            "stroke-opacity": 0.5,
            "stroke-width": 0.65,
          }),
          ctx.text(term, {
            x: U.r2(pBox.x + pBox.w / 2),
            y: U.r2(pBox.y + pBox.h / 2),
            dy: "0.34em",
            "text-anchor": "middle",
            className: "k-sans",
            "font-size": 8.4,
            "font-style": "italic",
            fill: T.inkMuted,
            opacity: 0.88,
          })
        );
      }
    });
    trailG.add(pinG);

    const N = speakerItems.length;
    const drawOrder = speakerItems
      .slice()
      .sort((a, b) => Number(a.focused) - Number(b.focused) || Number(a.isOrtho) - Number(b.isOrtho));

    const labelItems = [];
    const turnTagBoxes = legendObstacle ? [legendObstacle] : [];

    drawOrder.forEach((item) => {
      if (!item.pts.length) return;
      const screenPts = item.pts.map((p) => [mapX(Number(p.x)), mapY(Number(p.y))]);
      const alpha = item.dimmed ? 0.16 : 1;
      const clickAttrs = onFocusSpeaker
        ? {
            className: "k-hit",
            onClick: (e) => onFocusSpeaker(item.sid, !!(e && e.shiftKey)),
          }
        : {};

      const kids = [];
      const nSegs = screenPts.length - 1;
      const baseW = item.focused ? 2.6 : item.isOrtho ? 2.25 : N > 12 ? 1.3 : 1.85;

      if (nSegs >= 1) {
        if (item.focused) {
          kids.push(
            ctx.el("path", {
              d: U.polylinePath(screenPts),
              fill: "none",
              stroke: item.color,
              "stroke-opacity": 0.22,
              "stroke-width": 6.8,
              "stroke-linecap": "round",
              "stroke-linejoin": "round",
            })
          );
        }

        for (let si = 0; si < nSegs; si++) {
          const p0 = screenPts[si];
          const p1 = screenPts[si + 1];
          const prog = (si + 1) / Math.max(1, nSegs);
          const segOpacity = item.dimmed
            ? 0.14
            : item.focused || item.isOrtho
            ? 0.48 + 0.48 * prog
            : (N > 12 ? 0.28 : 0.36) + (N > 12 ? 0.44 : 0.56) * prog;
          const segW = baseW * (0.86 + 0.22 * prog);
          kids.push(
            ctx.el("path", {
              d: U.polylinePath([p0, p1]),
              fill: "none",
              stroke: item.color,
              "stroke-opacity": U.r2(segOpacity),
              "stroke-width": U.r2(segW),
              "stroke-linecap": "round",
            })
          );

          const drawSegArrow =
            si === nSegs - 1 || N <= 8 || item.focused || item.isOrtho;
          if (drawSegArrow && !item.dimmed) {
            const shrink = si === nSegs - 1 ? (item.isOrtho ? 8.5 : 6.5) : 4.2;
            const arrSize = si === nSegs - 1 ? 6.2 : 5.0;
            const arrowEl = drawArrowhead(
              ctx,
              p0,
              p1,
              item.color,
              Math.min(0.95, segOpacity + 0.1),
              shrink,
              arrSize
            );
            if (arrowEl) kids.push(arrowEl);
          }
        }
      }

      const startPt = screenPts[0];
      kids.push(
        ctx.el("polygon", {
          points: diamondPoints(startPt[0], startPt[1], item.focused || item.isOrtho ? 4.6 : 3.6),
          fill: T.bg,
          stroke: item.color,
          "stroke-opacity": U.r2(alpha * 0.9),
          "stroke-width": 1.45,
        })
      );

      for (let mi = 1; mi < screenPts.length - 1; mi++) {
        const mp = screenPts[mi];
        const rawPt = item.pts[mi];
        const spokenMid = rawPt.spoken !== false;
        kids.push(
          ctx.el("circle", {
            cx: U.r2(mp[0]),
            cy: U.r2(mp[1]),
            r: spokenMid ? 2.6 : 2.1,
            fill: spokenMid ? item.color : T.bg,
            "fill-opacity": U.r2(alpha * (spokenMid ? 0.78 : 0.85)),
            stroke: item.color,
            "stroke-opacity": U.r2(alpha * 0.8),
            "stroke-width": spokenMid ? 0.6 : 1.0,
          })
        );
      }

      if ((N <= 6 || item.focused) && !item.dimmed) {
        const tagIndices = [0];
        for (let mi = 1; mi < screenPts.length - 1; mi++) {
          const prev = screenPts[mi - 1];
          const cur = screenPts[mi];
          const nxt = screenPts[mi + 1];
          const v1x = cur[0] - prev[0];
          const v1y = cur[1] - prev[1];
          const v2x = nxt[0] - cur[0];
          const v2y = nxt[1] - cur[1];
          const l1 = Math.hypot(v1x, v1y);
          const l2 = Math.hypot(v2x, v2y);
          if (l1 > 16 && l2 > 16) {
            const cosA = U.clamp((v1x * v2x + v1y * v2y) / (l1 * l2), -1, 1);
            if (Math.acos(cosA) > 0.55) tagIndices.push(mi);
          }
        }
        tagIndices.forEach((ti) => {
          const pt = screenPts[ti];
          const rawPt = item.pts[ti];
          const rLbl = fmtRound(rawPt.round_id, U.safeNum(rawPt.round_index, ti));
          const tw = Math.ceil(textWidth(rLbl, 7.6, true, false) + 4);
          const th = 10;
          const bx = U.clamp(pt[0] - tw - 4, plotX + 3, plotX + plotW - tw - 3);
          const by = U.clamp(pt[1] + 5, plotY + 3, plotY + plotH - th - 3);
          const tBox = { x: bx, y: by, w: tw, h: th };
          if (!turnTagBoxes.some((b) => boxOverlapArea(tBox, b, 2) > 0)) {
            turnTagBoxes.push(tBox);
            kids.push(
              ctx.text(rLbl, {
                x: U.r2(bx + tw / 2),
                y: U.r2(by + th / 2),
                dy: "0.35em",
                "text-anchor": "middle",
                className: "k-mono",
                "font-size": 7.6,
                "font-weight": "600",
                fill: toneText(item.color),
                opacity: 0.78,
              })
            );
          }
        });
      }

      const lastRaw = item.pts[item.pts.length - 1];
      const endPt = screenPts[screenPts.length - 1];
      const isSpoken = lastRaw.spoken !== false;
      const endR = item.focused ? 6.6 : isSpoken ? (N > 12 ? 4.4 : 5.3) : 4.2;

      if (item.focused && !item.isOrtho) {
        kids.push(
          ctx.el("circle", {
            cx: U.r2(endPt[0]),
            cy: U.r2(endPt[1]),
            r: endR + 5,
            fill: item.color,
            "fill-opacity": 0.2,
          })
        );
      }

      if (item.isOrtho) {
        kids.push(drawOrthoX(ctx, endPt[0], endPt[1], item.focused ? 5.6 : 4.8, item.color, alpha));
      } else if (isSpoken) {
        kids.push(
          ctx.el("circle", {
            cx: U.r2(endPt[0]),
            cy: U.r2(endPt[1]),
            r: endR,
            fill: item.color,
            "fill-opacity": alpha,
            stroke: item.focused || isPaperTheme() ? T.inkStrong : T.bg,
            "stroke-width": item.focused ? 1.8 : 1.1,
          })
        );
      } else {
        kids.push(
          ctx.el("circle", {
            cx: U.r2(endPt[0]),
            cy: U.r2(endPt[1]),
            r: endR,
            fill: T.bg,
            "fill-opacity": U.r2(alpha * 0.92),
            stroke: item.color,
            "stroke-opacity": U.r2(alpha * 0.9),
            "stroke-width": 1.6,
            "stroke-dasharray": "2.4 1.6",
          })
        );
      }

      trailG.add(ctx.el("g", clickAttrs, kids));

      labelItems.push({
        kind: "speaker",
        sid: item.sid,
        x: endPt[0],
        y: endPt[1],
        text: U.speakerName(item.sp, 14),
        color: item.color,
        priority:
          (item.focused ? 230 : 0) +
          (item.isOrtho ? 210 : 0) +
          (isSpoken ? 50 : 12) +
          item.disp * 18 +
          item.spokenCount * 3,
        fontSize: 9.4,
        bold: item.isOrtho || item.focused,
        padX: 8,
        padY: 4,
        radius: item.isOrtho ? 10 : 8,
        dimmed: item.dimmed,
        isOrtho: item.isOrtho,
        required: item.focused || item.isOrtho || N <= 8,
      });
    });

    const centSlice = centroidPath.slice(startIdx, nowIdx + 1);
    const showCentroidConceptPill = Boolean(isDossier && centroidConcept && N <= 10);
    const centLabelIndices = new Set(U.sampleIndices(centSlice.length, 7));
    if (centSlice.length) {
      const cPts = centSlice.map((p) => [mapX(Number(p.x)), mapY(Number(p.y))]);
      if (cPts.length >= 2) {
        trailG.add(
          ctx.el("path", {
            d: U.polylinePath(cPts),
            fill: "none",
            stroke: T.inkStrong,
            "stroke-opacity": 0.14,
            "stroke-width": 5.5,
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
          }),
          ctx.el("path", {
            d: U.polylinePath(cPts),
            fill: "none",
            stroke: T.inkStrong,
            "stroke-opacity": 0.88,
            "stroke-width": 2.2,
            "stroke-dasharray": "6 4",
            "stroke-linecap": "round",
          })
        );
      }
      centSlice.forEach((p, idx) => {
        const pt = cPts[idx];
        const rIdx = startIdx + idx;
        const rLbl = fmtRound(p && p.round_id != null ? p.round_id : rounds[rIdx], rIdx);
        const rClick = selectRound
          ? { className: "k-hit", onClick: () => selectRound(rIdx) }
          : {};
        if (p && p.is_pivot) {
          trailG.add(
            ctx.el("g", rClick, [
              ctx.el("polygon", {
                points: diamondPoints(pt[0], pt[1], 7.8),
                fill: T.gold,
                "fill-opacity": 0.24,
                stroke: T.gold,
                "stroke-width": 1.7,
              }),
              ctx.el("polygon", {
                points: diamondPoints(pt[0], pt[1], 3.3),
                fill: T.gold,
              }),
            ])
          );
          labelItems.push({
            kind: "pivot",
            roundIdx: rIdx,
            x: pt[0],
            y: pt[1],
            text: rLbl + " Pivot",
            color: T.gold,
            priority: 175,
            fontSize: 8.8,
            mono: true,
            bold: true,
            padX: 7,
            padY: 4,
            radius: 10,
            isPivot: true,
          });
        } else {
          trailG.add(
            ctx.el("g", rClick, [
              ctx.el("circle", {
                cx: U.r2(pt[0]),
                cy: U.r2(pt[1]),
                r: 3.6,
                fill: T.gold,
                "fill-opacity": 0.9,
                stroke: T.inkStrong,
                "stroke-width": 0.9,
              }),
            ])
          );
          const skipEndMicroTag = showCentroidConceptPill && idx === centSlice.length - 1;
          if (centLabelIndices.has(idx) && !skipEndMicroTag) {
            const tw = Math.ceil(textWidth(rLbl, 7.8, true, true) + 4);
            const th = 10;
            const bx = U.clamp(pt[0] + 6, plotX + 3, plotX + plotW - tw - 3);
            const by = U.clamp(pt[1] - 12, plotY + 3, plotY + plotH - th - 3);
            const cBox = { x: bx, y: by, w: tw, h: th };
            if (!turnTagBoxes.some((b) => boxOverlapArea(cBox, b, 2) > 0)) {
              turnTagBoxes.push(cBox);
              trailG.add(
                ctx.text(rLbl, {
                  x: U.r2(bx + tw / 2),
                  y: U.r2(by + th / 2),
                  dy: "0.35em",
                  "text-anchor": "middle",
                  className: "k-mono",
                  "font-size": 7.8,
                  "font-weight": "700",
                  fill: toneText(T.gold),
                })
              );
            }
          }
        }
      });

      const cHead = cPts[cPts.length - 1];
      trailG.add(
        ctx.el("circle", {
          cx: U.r2(cHead[0]),
          cy: U.r2(cHead[1]),
          r: 5.8,
          fill: T.inkStrong,
          stroke: T.gold,
          "stroke-width": 2,
        })
      );
      if (showCentroidConceptPill) {
        const endLbl = fmtRound(rounds[nowIdx], nowIdx);
        labelItems.push({
          kind: "centroid",
          x: cHead[0],
          y: cHead[1],
          text: endLbl + " Consensus: " + truncToWidth(centroidConcept, 136, 8.6, false, true),
          color: T.gold,
          priority: 140,
          fontSize: 8.6,
          bold: true,
          padX: 7,
          padY: 4,
          radius: 10,
          isPivot: true,
        });
      }
    }

    svg.add(trailG);

    const visibleBadges = clusterEvents.filter(
      (ev) =>
        ev.fromCluster &&
        Number.isFinite(ev.x) &&
        Number.isFinite(ev.y) &&
        ev.roundIdx >= startIdx &&
        ev.roundIdx <= nowIdx
    );

    visibleBadges.forEach((ev) => {
      const sx = mapX(ev.x);
      const sy = mapY(ev.y);
      if (sx < plotX || sx > plotX + plotW || sy < plotY || sy > plotY + plotH) return;
      labelItems.push({
        kind: "badge",
        roundIdx: ev.roundIdx,
        x: sx,
        y: sy,
        text: "#" + ev.badgeId,
        color: ev.isDivergence ? T.rose : T.emerald,
        isDivergence: ev.isDivergence,
        priority: 300 - ev.badgeId,
        fontSize: 9.2,
        mono: true,
        bold: true,
        fixedW: 26,
        fixedH: 19,
        radius: 11,
        required: true,
      });
    });

    const maxSpeakerLabels = N <= 10 ? N : 8 + focusSet.size;
    const nonSpeakerLabels = labelItems.filter((it) => it.kind !== "speaker");
    const speakerLabels = labelItems
      .filter((it) => it.kind === "speaker")
      .sort((a, b) => b.priority - a.priority)
      .slice(0, maxSpeakerLabels);

    const placed = placeItemsNoOverlap(
      nonSpeakerLabels.concat(speakerLabels),
      { x: plotX, y: plotY, w: plotW, h: plotH },
      turnTagBoxes,
      3
    );

    placed.forEach((pl) => {
      const it = pl.item;
      const ax = U.clamp(it.x, pl.lx, pl.lx + pl.w);
      const ay = U.clamp(it.y, pl.ly, pl.ly + pl.h);
      const dist = Math.hypot(ax - it.x, ay - it.y);
      const leaderEl =
        dist > 6
          ? ctx.el("line", {
              x1: U.r2(it.x),
              y1: U.r2(it.y),
              x2: U.r2(ax),
              y2: U.r2(ay),
              stroke: it.color,
              "stroke-opacity": it.dimmed ? 0.14 : it.kind === "badge" ? 0.72 : 0.45,
              "stroke-width": it.kind === "badge" ? 1.15 : 0.85,
            })
          : null;

      if (it.kind === "badge") {
        const badgeClick = selectRound
          ? { className: "k-hit", onClick: () => selectRound(it.roundIdx) }
          : {};
        svg.add(
          ctx.el("g", badgeClick, [
            leaderEl,
            ctx.el("circle", {
              cx: U.r2(it.x),
              cy: U.r2(it.y),
              r: 2.5,
              fill: it.color,
            }),
            ctx.el("rect", {
              x: U.r2(pl.lx),
              y: U.r2(pl.ly),
              width: U.r2(pl.w),
              height: U.r2(pl.h),
              rx: 9.5,
              fill: tintFill(it.color, 0.1, 0.22),
              stroke: it.color,
              "stroke-width": 1.4,
            }),
            ctx.text(it.text, {
              x: U.r2(pl.lx + pl.w / 2),
              y: U.r2(pl.ly + pl.h / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 9.2,
              "font-weight": "700",
              fill: toneText(it.color),
            }),
          ])
        );
        return;
      }

      const itemClick =
        it.kind === "speaker" && onFocusSpeaker
          ? {
              className: "k-hit",
              onClick: (e) => onFocusSpeaker(it.sid, !!(e && e.shiftKey)),
            }
          : it.kind === "pivot" && selectRound
          ? {
              className: "k-hit",
              onClick: () => selectRound(it.roundIdx),
            }
          : {};

      svg.add(
        ctx.el("g", itemClick, [
          leaderEl,
          ctx.el("rect", {
            x: U.r2(pl.lx),
            y: U.r2(pl.ly),
            width: U.r2(pl.w),
            height: U.r2(pl.h),
            rx: 3.5,
            fill: it.isPivot
              ? T.pivotFill
              : it.isOrtho
              ? tintFill(T.rose, 0.08, 0.16)
              : T.bg,
            "fill-opacity": it.dimmed ? 0.35 : 0.9,
            stroke: it.color,
            "stroke-opacity": it.dimmed ? 0.18 : 0.6,
            "stroke-width": it.isPivot || it.isOrtho ? 1.1 : 0.85,
          }),
          ctx.text(it.text, {
            x: U.r2(pl.lx + pl.w / 2),
            y: U.r2(pl.ly + pl.h / 2),
            dy: "0.35em",
            "text-anchor": "middle",
            className: it.mono ? "k-mono" : "k-sans",
            "font-size": it.fontSize,
            "font-weight": it.bold ? "700" : "600",
            fill: it.isPivot
              ? toneText(T.gold)
              : it.isOrtho
              ? toneText(T.rose)
              : T.ink,
            opacity: it.dimmed ? 0.35 : 0.96,
          }),
        ])
      );
    });

    if (showLegend) {
      const legKids = [
        ctx.el("rect", {
          x: U.r2(legX),
          y: U.r2(legY),
          width: U.r2(legW),
          height: U.r2(legH),
          rx: 6,
          fill: T.panel,
          "fill-opacity": 0.93,
          stroke: T.border,
          "stroke-width": 1,
        }),
        ctx.text("SPEAKERS", {
          x: U.r2(legX + 9),
          y: U.r2(legY + 12),
          className: "k-mono",
          "font-size": 8.0,
          "font-weight": "700",
          fill: T.inkDim,
        }),
      ];

      legendShown.forEach((it, idx) => {
        const ry = legY + 24 + idx * legRowH;
        const rowClick = onFocusSpeaker
          ? {
              className: "k-hit",
              onClick: (e) => onFocusSpeaker(it.sid, !!(e && e.shiftKey)),
            }
          : {};
        const icon = it.isOrtho
          ? ctx.el("g", {}, [
              ctx.el("line", {
                x1: U.r2(legX + 10),
                y1: U.r2(ry - 3.2),
                x2: U.r2(legX + 16.4),
                y2: U.r2(ry + 3.2),
                stroke: it.color,
                "stroke-width": 1.8,
                "stroke-linecap": "round",
              }),
              ctx.el("line", {
                x1: U.r2(legX + 10),
                y1: U.r2(ry + 3.2),
                x2: U.r2(legX + 16.4),
                y2: U.r2(ry - 3.2),
                stroke: it.color,
                "stroke-width": 1.8,
                "stroke-linecap": "round",
              }),
            ])
          : ctx.el("circle", {
              cx: U.r2(legX + 13),
              cy: U.r2(ry),
              r: 3.4,
              fill: it.color,
              stroke: isPaperTheme() ? T.inkStrong : T.bg,
              "stroke-width": 0.7,
            });
        const nm = truncToWidth(
          U.speakerName(it.sp, 20) + (it.isOrtho ? " (⊥)" : ""),
          legW - 28,
          8.8,
          false,
          it.isOrtho || it.focused
        );
        legKids.push(
          ctx.el("g", rowClick, [
            icon,
            ctx.text(nm, {
              x: U.r2(legX + 22),
              y: U.r2(ry),
              dy: "0.35em",
              className: "k-sans",
              "font-size": 8.8,
              "font-weight": it.isOrtho || it.focused ? "700" : "500",
              fill: it.isOrtho ? toneText(T.rose) : T.ink,
              opacity: it.dimmed ? 0.38 : 0.96,
            }),
          ])
        );
      });

      let curY = legY + 24 + legendShown.length * legRowH;
      if (legendOverflow > 0) {
        legKids.push(
          ctx.text("+" + legendOverflow + " more speakers", {
            x: U.r2(legX + 22),
            y: U.r2(curY),
            dy: "0.35em",
            className: "k-sans",
            "font-size": 8.2,
            "font-style": "italic",
            fill: T.inkDim,
          })
        );
        curY += legRowH;
      }

      legKids.push(
        ctx.el("line", {
          x1: U.r2(legX + 8),
          y1: U.r2(curY - 5),
          x2: U.r2(legX + legW - 8),
          y2: U.r2(curY - 5),
          stroke: T.border,
          "stroke-opacity": 0.6,
          "stroke-width": 0.8,
        }),
        ctx.el("line", {
          x1: U.r2(legX + 9),
          y1: U.r2(curY + 4),
          x2: U.r2(legX + 19),
          y2: U.r2(curY + 4),
          stroke: T.inkStrong,
          "stroke-width": 1.8,
          "stroke-dasharray": "3 2",
        }),
        ctx.text("Consensus z̄(t)", {
          x: U.r2(legX + 22),
          y: U.r2(curY + 4),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 8.4,
          "font-weight": "600",
          fill: T.inkMuted,
        }),
        ctx.el("polygon", {
          points: diamondPoints(legX + 13, curY + 4 + legRowH, 3.0),
          fill: T.bg,
          stroke: T.inkMuted,
          "stroke-width": 1.2,
        }),
        ctx.text("Start", {
          x: U.r2(legX + 21),
          y: U.r2(curY + 4 + legRowH),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 8.0,
          fill: T.inkDim,
        }),
        ctx.el("circle", {
          cx: U.r2(legX + 64),
          cy: U.r2(curY + 4 + legRowH),
          r: 2.9,
          fill: T.inkMuted,
        }),
        ctx.text("End", {
          x: U.r2(legX + 71),
          y: U.r2(curY + 4 + legRowH),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 8.0,
          fill: T.inkDim,
        }),
        ctx.el("circle", {
          cx: U.r2(legX + 101),
          cy: U.r2(curY + 4 + legRowH),
          r: 2.9,
          fill: T.bg,
          stroke: T.inkMuted,
          "stroke-width": 1.2,
          "stroke-dasharray": "2 1.4",
        }),
        ctx.text("Silent", {
          x: U.r2(legX + 108),
          y: U.r2(curY + 4 + legRowH),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 8.0,
          fill: T.inkDim,
        })
      );

      svg.add(ctx.el("g", {}, legKids));
    }
  }

  function renderDriftPanel(ctx, svg, rect, data) {
    const { speakerItems, centroidPath, rounds, nR, nowIdx, focusSet, onFocusSpeaker, selectRound } = data;
    const px = rect.x;
    const py = rect.y;
    const pw = rect.w;
    const ph = rect.h;

    svg.add(
      U.drawPanel(ctx, px, py, pw, ph, {
        title: "B. PULL VS. DRIFT FROM CONSENSUS",
        rightText: "‖zᵢ(t) − z̄(t)‖",
        rightColor: T.inkMuted,
      })
    );

    const seriesList = speakerItems.map((it) => {
      const raw = Array.isArray(it.sp.drift_to_center) ? it.sp.drift_to_center : null;
      const vals = [];
      for (let t = 0; t < nR; t++) {
        let v = null;
        if (raw && t < raw.length && raw[t] != null && Number.isFinite(Number(raw[t]))) {
          v = Number(raw[t]);
        } else if (!raw) {
          const pt = (it.sp.points || []).find(
            (p, pi) => (p.round_index != null ? Number(p.round_index) : pi) === t
          );
          const cp = centroidPath[t];
          if (pt && pt.spoken !== false && cp) {
            v = Math.hypot(Number(pt.x) - Number(cp.x), Number(pt.y) - Number(cp.y));
          }
        }
        vals.push(v);
      }
      const activePts = [];
      for (let t = 0; t < vals.length; t++) {
        if (vals[t] != null) activePts.push({ t, v: vals[t] });
      }
      const last = activePts.length ? activePts[activePts.length - 1] : null;
      const first = activePts.length ? activePts[0] : null;
      const meanV = activePts.length
        ? activePts.reduce((acc, p) => acc + p.v, 0) / activePts.length
        : 0;
      return {
        item: it,
        vals,
        activePts,
        first,
        last,
        meanV,
      };
    });

    let maxD = 0;
    seriesList.forEach((s) => {
      s.activePts.forEach((p) => {
        if (p.v > maxD) maxD = p.v;
      });
    });

    if (maxD <= 0 || nR === 0) {
      svg.add(U.drawEmptyState(ctx, px + 12, py + 38, pw - 24, ph - 50, "No consensus drift data"));
      return;
    }

    const yHi = Math.max(0.4, maxD * 1.14);
    const labelColW = 94;
    const plotX = px + 46;
    const plotY = py + 44;
    const plotW = pw - 46 - labelColW - 10;
    const plotH = ph - 82;

    const mapX = (t) =>
      nR <= 1 ? plotX + plotW / 2 : plotX + 10 + (t / (nR - 1)) * (plotW - 20);
    const mapY = (v) => plotY + plotH - (U.clamp(v, 0, yHi) / yHi) * plotH;

    svg.add(
      ctx.el("rect", {
        x: U.r2(plotX),
        y: U.r2(plotY),
        width: U.r2(plotW),
        height: U.r2(plotH),
        fill: T.panelInset,
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
      })
    );

    const yTicks = U.niceTicks(0, yHi, 5);
    yTicks.forEach((tv) => {
      if (tv < -1e-6 || tv > yHi + 1e-6) return;
      const gy = mapY(tv);
      svg.add(
        ctx.el("line", {
          x1: U.r2(plotX),
          y1: U.r2(gy),
          x2: U.r2(plotX + plotW),
          y2: U.r2(gy),
          stroke: T.grid,
          "stroke-opacity": 0.72,
          "stroke-width": 0.75,
          "stroke-dasharray": "2 3",
        }),
        ctx.text(U.fmtCompact(tv), {
          x: U.r2(plotX - 6),
          y: U.r2(gy),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.5,
          fill: T.inkDim,
        })
      );
    });

    const xTickIdx = U.sampleIndices(nR, 7);
    xTickIdx.forEach((ri) => {
      const gx = mapX(ri);
      const rClick = selectRound
        ? { className: "k-hit", onClick: () => selectRound(ri) }
        : {};
      svg.add(
        ctx.el("line", {
          x1: U.r2(gx),
          y1: U.r2(plotY),
          x2: U.r2(gx),
          y2: U.r2(plotY + plotH),
          stroke: T.grid,
          "stroke-opacity": 0.55,
          "stroke-width": 0.7,
          "stroke-dasharray": "2 3",
        }),
        ctx.text(fmtRound(rounds[ri], ri), Object.assign({
          x: U.r2(gx),
          y: U.r2(plotY + plotH + 14),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.5,
          fill: ri === nowIdx ? toneText(T.cyan) : T.inkDim,
          "font-weight": ri === nowIdx ? "700" : "400",
        }, rClick))
      );
    });

    const nowX = mapX(nowIdx);
    svg.add(
      ctx.el("line", {
        x1: U.r2(nowX),
        y1: U.r2(plotY),
        x2: U.r2(nowX),
        y2: U.r2(plotY + plotH),
        stroke: T.cyan,
        "stroke-opacity": 0.42,
        "stroke-width": 1.2,
        "stroke-dasharray": "3 3",
      }),
      ctx.text("Debate Round", {
        x: U.r2(plotX + plotW / 2),
        y: U.r2(plotY + plotH + 28),
        "text-anchor": "middle",
        className: "k-sans",
        "font-size": 8.8,
        fill: T.inkMuted,
      }),
      ctx.text("Distance to Center", {
        x: U.r2(px + 13),
        y: U.r2(plotY + plotH / 2),
        "text-anchor": "middle",
        className: "k-sans",
        "font-size": 8.8,
        fill: T.inkMuted,
        transform: "rotate(-90 " + U.r2(px + 13) + " " + U.r2(plotY + plotH / 2) + ")",
      })
    );

    const N = seriesList.length;
    const rankedIds = new Set(
      seriesList
        .filter((s) => s.activePts.length > 0)
        .slice()
        .sort((a, b) => {
          if (a.item.focused !== b.item.focused) return a.item.focused ? -1 : 1;
          if (a.item.isOrtho !== b.item.isOrtho) return a.item.isOrtho ? -1 : 1;
          if (b.activePts.length !== a.activePts.length) return b.activePts.length - a.activePts.length;
          return b.meanV - a.meanV;
        })
        .slice(0, Math.min(8 + focusSet.size, N))
        .map((s) => s.item.sid)
    );

    const drawList = seriesList
      .slice()
      .sort(
        (a, b) =>
          Number(rankedIds.has(a.item.sid)) - Number(rankedIds.has(b.item.sid)) ||
          Number(a.item.focused) - Number(b.item.focused) ||
          Number(a.item.isOrtho) - Number(b.item.isOrtho)
      );

    const endLabelEntries = [];

    drawList.forEach((s) => {
      if (!s.activePts.length) return;
      const it = s.item;
      const isHighlighted = rankedIds.has(it.sid);
      const alpha = it.dimmed ? 0.14 : isHighlighted ? (it.isOrtho || it.focused ? 0.96 : 0.84) : 0.24;
      const strokeW = it.focused ? 2.4 : it.isOrtho ? 2.2 : isHighlighted ? 1.55 : 1.0;
      const clickAttrs = onFocusSpeaker
        ? {
            className: "k-hit",
            onClick: (e) => onFocusSpeaker(it.sid, !!(e && e.shiftKey)),
          }
        : {};

      const kids = [];
      for (let i = 0; i < s.activePts.length - 1; i++) {
        const a = s.activePts[i];
        const b = s.activePts[i + 1];
        const isGap = b.t - a.t > 1;
        kids.push(
          ctx.el("path", {
            d: U.polylinePath([
              [mapX(a.t), mapY(a.v)],
              [mapX(b.t), mapY(b.v)],
            ]),
            fill: "none",
            stroke: it.color,
            "stroke-opacity": U.r2(isGap ? alpha * 0.52 : alpha),
            "stroke-width": U.r2(isGap ? Math.max(0.9, strokeW * 0.8) : strokeW),
            "stroke-dasharray": isGap ? "3 2.5" : null,
            "stroke-linecap": "round",
          })
        );
      }

      if (isHighlighted || N <= 8) {
        const fx = mapX(s.first.t);
        const fy = mapY(s.first.v);
        kids.push(
          ctx.el("polygon", {
            points: diamondPoints(fx, fy, it.isOrtho || it.focused ? 4.0 : 3.3),
            fill: T.bg,
            stroke: it.color,
            "stroke-opacity": U.r2(alpha),
            "stroke-width": 1.35,
          })
        );

        for (let i = 1; i < s.activePts.length - 1; i++) {
          kids.push(
            ctx.el("circle", {
              cx: U.r2(mapX(s.activePts[i].t)),
              cy: U.r2(mapY(s.activePts[i].v)),
              r: 2.1,
              fill: it.color,
              "fill-opacity": U.r2(alpha * 0.78),
            })
          );
        }

        const lx = mapX(s.last.t);
        const ly = mapY(s.last.v);
        if (it.isOrtho) {
          kids.push(drawOrthoX(ctx, lx, ly, 3.8, it.color, alpha));
        } else {
          kids.push(
            ctx.el("circle", {
              cx: U.r2(lx),
              cy: U.r2(ly),
              r: it.focused ? 4.8 : 3.8,
              fill: it.color,
              "fill-opacity": U.r2(alpha),
              stroke: isPaperTheme() ? T.inkStrong : T.bg,
              "stroke-width": 0.95,
            })
          );
        }

        if (isHighlighted) {
          endLabelEntries.push({
            sid: it.sid,
            xEnd: lx,
            yRaw: ly,
            name: truncToWidth(U.speakerName(it.sp, 14), labelColW - 8, 8.6, false, it.isOrtho || it.focused),
            color: it.color,
            isOrtho: it.isOrtho,
            focused: it.focused,
            dimmed: it.dimmed,
          });
        }
      }

      svg.add(ctx.el("g", clickAttrs, kids));
    });

    const placedRight = spreadVerticalLabels(
      endLabelEntries.slice(0, 8),
      plotY + 7,
      plotY + plotH - 7,
      13.5
    );
    const labelX = plotX + plotW + 7;

    placedRight.forEach((lbl) => {
      const clickAttrs = onFocusSpeaker
        ? {
            className: "k-hit",
            onClick: (e) => onFocusSpeaker(lbl.sid, !!(e && e.shiftKey)),
          }
        : {};
      const elbowX = plotX + plotW + 2;
      svg.add(
        ctx.el("g", clickAttrs, [
          ctx.el("path", {
            d: U.polylinePath([
              [lbl.xEnd + 4, lbl.yRaw],
              [elbowX, lbl.y],
              [labelX - 2, lbl.y],
            ]),
            fill: "none",
            stroke: lbl.color,
            "stroke-opacity": lbl.dimmed ? 0.14 : 0.48,
            "stroke-width": 0.85,
          }),
          ctx.text(lbl.name, {
            x: U.r2(labelX),
            y: U.r2(lbl.y),
            dy: "0.35em",
            className: "k-sans",
            "font-size": 8.6,
            "font-weight": lbl.isOrtho || lbl.focused ? "700" : "600",
            fill: toneText(lbl.color),
            opacity: lbl.dimmed ? 0.25 : 0.96,
          }),
        ])
      );
    });
  }

  function renderClusteringPanel(ctx, svg, rect, data) {
    const { kStarSeries, meanSimSeries, clusterEvents, rounds, nR, nowIdx, speakerCount, selectRound } = data;
    const px = rect.x;
    const py = rect.y;
    const pw = rect.w;
    const ph = rect.h;

    const validK = kStarSeries.filter((v) => v != null && Number.isFinite(Number(v))).map(Number);
    const validSim = meanSimSeries.filter((v) => v != null && Number.isFinite(Number(v))).map(Number);
    const hasK = validK.length > 0;
    const hasSim = validSim.length > 0;

    let rightText = "";
    let rightColor = T.inkMuted;
    if (validK.length >= 2) {
      const k0 = validK[0];
      const k1 = validK[validK.length - 1];
      const net = k1 - k0;
      const tag = net < -0.15 ? "Net Convergence" : net > 0.15 ? "Net Divergence" : "Metastable";
      rightText = tag + " · K* " + U.fmt(k0, 2) + "→" + U.fmt(k1, 2);
      rightColor = net < -0.15 ? T.emerald : net > 0.15 ? T.rose : T.amber;
    } else if (validK.length === 1) {
      rightText = "K* " + U.fmt(validK[0], 2);
      rightColor = T.cyan;
    }

    svg.add(
      U.drawPanel(ctx, px, py, pw, ph, {
        title: "C. CLUSTERING VS. DIVERGENCE",
        rightText,
        rightColor,
      })
    );

    if (!hasK && !hasSim) {
      svg.add(U.drawEmptyState(ctx, px + 12, py + 38, pw - 24, ph - 50, "No clustering time-series data"));
      return;
    }

    const kColor = isPaperTheme() ? T.palette[0] : T.cyan;
    const simColor = T.emerald;

    const plotX = px + 46;
    const plotY = py + 60;
    const plotW = pw - (hasSim ? 92 : 62);
    const plotH = ph - 102;
    const nPts = Math.max(nR, kStarSeries.length, meanSimSeries.length);

    const legendY = py + 44;
    if (hasK) {
      svg.add(
        ctx.el("line", {
          x1: U.r2(plotX),
          y1: U.r2(legendY),
          x2: U.r2(plotX + 14),
          y2: U.r2(legendY),
          stroke: kColor,
          "stroke-width": 2.1,
        }),
        ctx.el("circle", {
          cx: U.r2(plotX + 7),
          cy: U.r2(legendY),
          r: 3,
          fill: kColor,
        }),
        ctx.text("K*(t) (↓ clustering)", {
          x: U.r2(plotX + 18),
          y: U.r2(legendY),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 8.3,
          "font-weight": "600",
          fill: toneText(kColor),
        })
      );
    }
    if (hasSim) {
      const lx2 = hasK ? plotX + 146 : plotX;
      svg.add(
        ctx.el("line", {
          x1: U.r2(lx2),
          y1: U.r2(legendY),
          x2: U.r2(lx2 + 14),
          y2: U.r2(legendY),
          stroke: simColor,
          "stroke-width": 1.9,
          "stroke-dasharray": "4 2.5",
        }),
        ctx.el("rect", {
          x: U.r2(lx2 + 4.5),
          y: U.r2(legendY - 2.5),
          width: 5,
          height: 5,
          fill: simColor,
        }),
        ctx.text("Mean Cosine Sim (↑ clustering)", {
          x: U.r2(lx2 + 18),
          y: U.r2(legendY),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 8.3,
          "font-weight": "600",
          fill: toneText(simColor),
        })
      );
    }

    svg.add(
      ctx.el("rect", {
        x: U.r2(plotX),
        y: U.r2(plotY),
        width: U.r2(plotW),
        height: U.r2(plotH),
        fill: T.panelInset,
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
      })
    );

    const mapX = (t) =>
      nPts <= 1 ? plotX + plotW / 2 : plotX + 14 + (t / (nPts - 1)) * (plotW - 28);

    const kMinRaw = hasK ? Math.min(...validK) : 1;
    const kMaxRaw = hasK ? Math.max(...validK) : 2;
    const kLo = Math.max(0.5, Math.min(0.8, Math.floor((kMinRaw - 0.25) * 4) / 4));
    const kHi = Math.max(
      kLo + 1.0,
      Math.min(Math.max(speakerCount + 0.6, kMaxRaw + 0.8), kMaxRaw + Math.max(0.55, (kMaxRaw - kMinRaw) * 0.36))
    );
    const mapKY = (v) => plotY + plotH - ((U.clamp(v, kLo, kHi) - kLo) / (kHi - kLo || 1)) * plotH;

    const simMinRaw = hasSim ? Math.min(...validSim) : 0;
    const simLo = simMinRaw < 0 ? Math.max(-1, Math.floor((simMinRaw - 0.08) * 10) / 10) : 0;
    const simHi = 1.06;
    const mapSimY = (v) =>
      plotY + plotH - ((U.clamp(v, simLo, simHi) - simLo) / (simHi - simLo || 1)) * plotH;

    const kTicks = U.niceTicks(kLo, kHi, 5);
    kTicks.forEach((tv) => {
      if (tv < kLo - 1e-6 || tv > kHi + 1e-6) return;
      const gy = mapKY(tv);
      svg.add(
        ctx.el("line", {
          x1: U.r2(plotX),
          y1: U.r2(gy),
          x2: U.r2(plotX + plotW),
          y2: U.r2(gy),
          stroke: T.grid,
          "stroke-opacity": 0.72,
          "stroke-width": 0.75,
          "stroke-dasharray": "2 3",
        }),
        ctx.text(U.fmtCompact(tv), {
          x: U.r2(plotX - 6),
          y: U.r2(gy),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.5,
          fill: toneText(kColor),
        })
      );
    });

    if (hasSim) {
      const simTicks = simLo < 0 ? U.niceTicks(simLo, 1.0, 5) : [0, 0.25, 0.5, 0.75, 1.0];
      simTicks.forEach((tv) => {
        if (tv < simLo - 1e-6 || tv > 1.001) return;
        const gy = mapSimY(tv);
        svg.add(
          ctx.text(U.fmt(tv, 2), {
            x: U.r2(plotX + plotW + 6),
            y: U.r2(gy),
            dy: "0.35em",
            "text-anchor": "start",
            className: "k-mono",
            "font-size": 8.3,
            fill: toneText(simColor),
          })
        );
      });
      svg.add(
        ctx.text("Mean Cosine Similarity", {
          x: U.r2(px + pw - 11),
          y: U.r2(plotY + plotH / 2),
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": 8.5,
          fill: toneText(simColor),
          transform: "rotate(90 " + U.r2(px + pw - 11) + " " + U.r2(plotY + plotH / 2) + ")",
        })
      );
    }

    const xTickIdx = U.sampleIndices(nPts, 7);
    xTickIdx.forEach((ri) => {
      const gx = mapX(ri);
      const rClick = selectRound
        ? { className: "k-hit", onClick: () => selectRound(ri) }
        : {};
      svg.add(
        ctx.el("line", {
          x1: U.r2(gx),
          y1: U.r2(plotY),
          x2: U.r2(gx),
          y2: U.r2(plotY + plotH),
          stroke: T.grid,
          "stroke-opacity": 0.55,
          "stroke-width": 0.7,
          "stroke-dasharray": "2 3",
        }),
        ctx.text(fmtRound(rounds[ri], ri), Object.assign({
          x: U.r2(gx),
          y: U.r2(plotY + plotH + 14),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.5,
          fill: ri === nowIdx ? toneText(T.cyan) : T.inkDim,
          "font-weight": ri === nowIdx ? "700" : "400",
        }, rClick))
      );
    });

    svg.add(
      ctx.el("line", {
        x1: U.r2(mapX(nowIdx)),
        y1: U.r2(plotY),
        x2: U.r2(mapX(nowIdx)),
        y2: U.r2(plotY + plotH),
        stroke: T.cyan,
        "stroke-opacity": 0.42,
        "stroke-width": 1.2,
        "stroke-dasharray": "3 3",
      }),
      ctx.text("Debate Round", {
        x: U.r2(plotX + plotW / 2),
        y: U.r2(plotY + plotH + 28),
        "text-anchor": "middle",
        className: "k-sans",
        "font-size": 8.8,
        fill: T.inkMuted,
      }),
      ctx.text("Effective Channels K*(t)", {
        x: U.r2(px + 13),
        y: U.r2(plotY + plotH / 2),
        "text-anchor": "middle",
        className: "k-sans",
        "font-size": 8.5,
        fill: toneText(kColor),
        transform: "rotate(-90 " + U.r2(px + 13) + " " + U.r2(plotY + plotH / 2) + ")",
      })
    );

    if (hasSim) {
      const simPts = [];
      for (let t = 0; t < meanSimSeries.length; t++) {
        const v = Number(meanSimSeries[t]);
        if (Number.isFinite(v)) simPts.push({ t, x: mapX(t), y: mapSimY(v) });
      }
      if (simPts.length >= 2) {
        svg.add(
          ctx.el("path", {
            d: U.polylinePath(simPts.map((p) => [p.x, p.y])),
            fill: "none",
            stroke: simColor,
            "stroke-width": 1.95,
            "stroke-dasharray": "5 3.5",
            "stroke-opacity": 0.9,
          })
        );
      }
      simPts.forEach((p) => {
        const rClick = selectRound
          ? { className: "k-hit", onClick: () => selectRound(p.t) }
          : {};
        svg.add(
          ctx.el("rect", Object.assign({
            x: U.r2(p.x - 3),
            y: U.r2(p.y - 3),
            width: 6,
            height: 6,
            rx: 1,
            fill: simColor,
            stroke: T.bg,
            "stroke-width": 0.9,
          }, rClick))
        );
      });
    }

    if (hasK) {
      const kPts = [];
      for (let t = 0; t < kStarSeries.length; t++) {
        const v = Number(kStarSeries[t]);
        if (Number.isFinite(v)) kPts.push({ t, x: mapX(t), y: mapKY(v), v });
      }
      if (kPts.length >= 2) {
        svg.add(
          ctx.el("path", {
            d: U.polylinePath(kPts.map((p) => [p.x, p.y])),
            fill: "none",
            stroke: kColor,
            "stroke-opacity": 0.16,
            "stroke-width": 5.5,
            "stroke-linecap": "round",
          }),
          ctx.el("path", {
            d: U.polylinePath(kPts.map((p) => [p.x, p.y])),
            fill: "none",
            stroke: kColor,
            "stroke-width": 2.25,
            "stroke-linecap": "round",
          })
        );
      }
      kPts.forEach((p) => {
        const rClick = selectRound
          ? { className: "k-hit", onClick: () => selectRound(p.t) }
          : {};
        svg.add(
          ctx.el("circle", Object.assign({
            cx: U.r2(p.x),
            cy: U.r2(p.y),
            r: 4.1,
            fill: kColor,
            stroke: T.bg,
            "stroke-width": 1.15,
          }, rClick))
        );
      });

      const byRound = new Map();
      clusterEvents.forEach((ev) => {
        if (!ev.fromCluster) return;
        const arr = byRound.get(ev.roundIdx) || [];
        arr.push(ev);
        byRound.set(ev.roundIdx, arr);
      });

      const pillBoxes = [];
      Array.from(byRound.entries())
        .sort((a, b) => a[0] - b[0])
        .forEach(([rIdx, evs]) => {
          if (rIdx < 0 || rIdx >= kStarSeries.length) return;
          const kv = Number(kStarSeries[rIdx]);
          if (!Number.isFinite(kv)) return;
          const label = evs.map((e) => "#" + e.badgeId).join(" ");
          const pwPill = Math.ceil(textWidth(label, 8.2, true, true) + 10);
          const phPill = 15;
          const cx = mapX(rIdx);
          const cy = mapKY(kv);
          const bx = U.clamp(cx - pwPill / 2, plotX + 3, plotX + plotW - pwPill - 3);
          let by = U.clamp(cy - phPill - 7, plotY + 3, plotY + plotH - phPill - 3);
          let pBox = { x: bx, y: by, w: pwPill, h: phPill };
          if (pillBoxes.some((b) => boxOverlapArea(pBox, b, 2) > 0)) {
            const altBelow = U.clamp(cy + 8, plotY + 3, plotY + plotH - phPill - 3);
            const altBox = { x: bx, y: altBelow, w: pwPill, h: phPill };
            if (!pillBoxes.some((b) => boxOverlapArea(altBox, b, 2) > 0)) {
              pBox = altBox;
            } else {
              pBox.y = U.clamp(by - phPill - 3, plotY + 3, plotY + plotH - phPill - 3);
            }
          }
          pillBoxes.push(pBox);

          const allDiv = evs.every((e) => e.isDivergence);
          const allCol = evs.every((e) => !e.isDivergence);
          const strokeCol = allDiv ? T.rose : allCol ? T.emerald : T.borderStrong;
          const rClick = selectRound
            ? { className: "k-hit", onClick: () => selectRound(rIdx) }
            : {};

          svg.add(
            ctx.el("g", rClick, [
              ctx.el("rect", {
                x: U.r2(pBox.x),
                y: U.r2(pBox.y),
                width: U.r2(pBox.w),
                height: U.r2(pBox.h),
                rx: 4,
                fill: T.panel,
                "fill-opacity": 0.94,
                stroke: strokeCol,
                "stroke-width": 1.0,
              }),
              ctx.text(label, {
                x: U.r2(pBox.x + pBox.w / 2),
                y: U.r2(pBox.y + pBox.h / 2),
                dy: "0.35em",
                "text-anchor": "middle",
                className: "k-mono",
                "font-size": 8.2,
                "font-weight": "700",
                fill: allDiv ? toneText(T.rose) : allCol ? toneText(T.emerald) : T.inkStrong,
              }),
            ])
          );
        });
    }
  }

  function renderInflectionDossier(ctx, svg, rect, data) {
    const { clusterEvents, nowIdx, selectRound, onFocusSpeaker } = data;
    const px = rect.x;
    const py = rect.y;
    const pw = rect.w;
    const ph = rect.h;

    svg.add(
      U.drawPanel(ctx, px, py, pw, ph, {
        title: "D. COLLECTION & DIVERGENCE INFLECTION DOSSIER",
        rightText: clusterEvents.length
          ? clusterEvents.length + " key events · Wedge concepts, shared terms & medoid claims"
          : "No cluster inflections",
        rightColor: T.inkMuted,
      })
    );

    if (!clusterEvents.length) {
      svg.add(
        U.drawEmptyState(
          ctx,
          px + 14,
          py + 40,
          pw - 28,
          ph - 52,
          "No collection or divergence inflection events detected"
        )
      );
      return;
    }

    const cards = clusterEvents.slice(0, 5);
    const padInner = 14;
    const cardGap = 11;
    const availW = pw - padInner * 2;
    const cardW = (availW - cardGap * (cards.length - 1)) / cards.length;
    const cardY = py + 38;
    const cardH = ph - 50;

    const defsKids = cards.map((_, idx) =>
      ctx.el("clipPath", { id: "klens-paths-dcard-" + idx }, [
        ctx.el("rect", {
          x: U.r2(px + padInner + idx * (cardW + cardGap)),
          y: U.r2(cardY),
          width: U.r2(cardW),
          height: U.r2(cardH),
          rx: 7,
        }),
      ])
    );
    svg.add(ctx.el("defs", {}, defsKids));

    cards.forEach((ev, idx) => {
      const cx = px + padInner + idx * (cardW + cardGap);
      const accent = ev.isDivergence ? T.rose : T.emerald;
      const headColor = toneText(accent);
      const isCurrent = ev.roundIdx === nowIdx;
      const innerX = cx + 10;
      const innerW = cardW - 20;

      const clickAttrs = selectRound
        ? { className: "k-hit", onClick: () => selectRound(ev.roundIdx) }
        : onFocusSpeaker && ev.speakerId != null
        ? {
            className: "k-hit",
            onClick: (e) => onFocusSpeaker(ev.speakerId, !!(e && e.shiftKey)),
          }
        : {};

      const headerStr = truncToWidth(
        "#" +
          ev.badgeId +
          " · " +
          ev.roundLabel +
          " " +
          ev.eventType.toUpperCase() +
          " (" +
          ev.memberCount +
          ")",
        innerW,
        9.4,
        true,
        true
      );

      const subStr = ev.shortMembers ? ev.topic + " | " + ev.shortMembers : ev.topic;
      const subLines = wrapToWidth(subStr, innerW, 9.4, false, true, 2);

      const wedgeJoined = ev.wedgeTerms.length ? ev.wedgeTerms.slice(0, 3).join(", ") : "n/a";
      const sharedJoined = ev.sharedTerms.length ? ev.sharedTerms.slice(0, 3).join(", ") : "n/a";
      const wedgeLines = wrapToWidth("▲ Wedge: " + wedgeJoined, innerW, 8.9, false, true, 2);
      const sharedLine = truncToWidth("● Shared: " + sharedJoined, innerW, 8.8, false, false);

      let curY = cardY + 42;
      const kids = [
        ctx.el("rect", {
          x: U.r2(cx),
          y: U.r2(cardY),
          width: U.r2(cardW),
          height: U.r2(cardH),
          rx: 7,
          fill: tintFill(accent, 0.055, 0.11),
          stroke: accent,
          "stroke-opacity": isCurrent ? 0.92 : isPaperTheme() ? 0.52 : 0.45,
          "stroke-width": isCurrent ? 1.6 : 1.05,
        }),
        ctx.el("rect", {
          x: U.r2(cx),
          y: U.r2(cardY),
          width: U.r2(cardW),
          height: 3.5,
          fill: accent,
          "fill-opacity": 0.9,
        }),
        ctx.text(headerStr, {
          x: U.r2(innerX),
          y: U.r2(cardY + 19),
          className: "k-mono",
          "font-size": 9.4,
          "font-weight": "700",
          fill: headColor,
        }),
        ctx.el("line", {
          x1: U.r2(innerX),
          y1: U.r2(cardY + 27),
          x2: U.r2(cx + cardW - 10),
          y2: U.r2(cardY + 27),
          stroke: accent,
          "stroke-opacity": 0.22,
          "stroke-width": 0.85,
        }),
      ];

      subLines.forEach((line, li) => {
        kids.push(
          ctx.text(line, {
            x: U.r2(innerX),
            y: U.r2(curY + li * 13),
            className: "k-sans",
            "font-size": 9.4,
            "font-weight": "700",
            fill: T.inkStrong,
          })
        );
      });
      curY += subLines.length * 13 + 7;

      wedgeLines.forEach((line, li) => {
        kids.push(
          ctx.text(line, {
            x: U.r2(innerX),
            y: U.r2(curY + li * 12.5),
            className: "k-sans",
            "font-size": 8.9,
            "font-weight": "700",
            fill: headColor,
          })
        );
      });
      curY += wedgeLines.length * 12.5 + 4;

      kids.push(
        ctx.text(sharedLine, {
          x: U.r2(innerX),
          y: U.r2(curY),
          className: "k-sans",
          "font-size": 8.8,
          fill: T.inkMuted,
        })
      );
      curY += 10;

      kids.push(
        ctx.el("line", {
          x1: U.r2(innerX),
          y1: U.r2(curY),
          x2: U.r2(cx + cardW - 10),
          y2: U.r2(curY),
          stroke: T.border,
          "stroke-opacity": 0.55,
          "stroke-width": 0.75,
        })
      );

      const quoteTop = curY + 13;
      const attrY = cardY + cardH - 10;
      const maxQuoteLines = Math.min(4, Math.max(2, Math.floor((attrY - 14 - quoteTop) / 13.2) + 1));
      const claimRaw = (ev.medoidClaim || "Active vector position recorded.")
        .replace(/^[“”"']+|[“”"']+$/g, "")
        .trim();
      const quoteLines = wrapToWidth("“" + claimRaw + "”", innerW, 9.0, false, false, maxQuoteLines);

      quoteLines.forEach((line, li) => {
        kids.push(
          ctx.text(line, {
            x: U.r2(innerX),
            y: U.r2(quoteTop + li * 13.2),
            className: "k-sans",
            "font-size": 9.0,
            "font-style": "italic",
            fill: T.inkMuted,
          })
        );
      });

      const attrStr = truncToWidth("(" + ev.medoidSpeaker + ")", innerW, 8.6, false, true);
      kids.push(
        ctx.text(attrStr, {
          x: U.r2(cx + cardW - 10),
          y: U.r2(attrY),
          "text-anchor": "end",
          className: "k-sans",
          "font-size": 8.6,
          "font-weight": "700",
          fill: T.inkDim,
        })
      );

      const clippedGroup = ctx.el("g", { "clip-path": "url(#klens-paths-dcard-" + idx + ")" }, kids);
      svg.add(ctx.el("g", clickAttrs, [clippedGroup]));
    });
  }

  function renderCompactInflections(ctx, svg, rect, data) {
    const { clusterEvents, rawInflections, selectRound, onFocusSpeaker } = data;
    const px = rect.x;
    const py = rect.y;
    const pw = rect.w;
    const ph = rect.h;

    const shown = clusterEvents.length ? clusterEvents.slice(0, 4) : [];
    if (!shown.length) return;

    svg.add(
      U.drawPanel(ctx, px, py, pw, ph, {
        title: clusterEvents[0].fromCluster
          ? "COLLECTION & DIVERGENCE INFLECTIONS"
          : "VERBATIM INFLECTION & PIVOT CALLOUTS",
        rightText:
          (clusterEvents[0].fromCluster ? clusterEvents.length : rawInflections.length) + " detected",
        rightColor: T.gold,
      })
    );

    const cardGap = 10;
    const cardW = (pw - 28 - cardGap * (shown.length - 1)) / shown.length;
    const cardY = py + 38;
    const cardH = ph - 48;

    shown.forEach((ev, idx) => {
      const cxCard = px + 14 + idx * (cardW + cardGap);
      const accent = ev.fromCluster ? (ev.isDivergence ? T.rose : T.emerald) : T.gold;
      const innerW = cardW - 20;
      const clickAttrs = selectRound
        ? { className: "k-hit", onClick: () => selectRound(ev.roundIdx) }
        : onFocusSpeaker && ev.speakerId != null
        ? {
            className: "k-hit",
            onClick: (e) => onFocusSpeaker(ev.speakerId, !!(e && e.shiftKey)),
          }
        : {};

      const headText = ev.fromCluster
        ? "#" + ev.badgeId + " · " + ev.roundLabel + " " + ev.eventType.toUpperCase()
        : ev.roundLabel + " · " + ev.medoidSpeaker;
      const rightTag = ev.fromCluster
        ? "(" + ev.memberCount + ")"
        : ev.angleDeg != null
        ? Math.round(ev.angleDeg) + "°"
        : "";
      const claimTxt = ev.medoidClaim ? "“" + ev.medoidClaim + "”" : "Directional pivot detected.";
      const qLines = wrapToWidth(claimTxt, innerW, 9.2, false, false, 3);

      const kids = [
        ctx.el("rect", {
          x: U.r2(cxCard),
          y: U.r2(cardY),
          width: U.r2(cardW),
          height: U.r2(cardH),
          rx: 6,
          fill: tintFill(accent, 0.05, 0.09),
          stroke: accent,
          "stroke-opacity": 0.42,
          "stroke-width": 0.95,
        }),
        ctx.el("polygon", {
          points: diamondPoints(cxCard + 13, cardY + 14, 4.0),
          fill: accent,
        }),
        ctx.text(truncToWidth(headText, innerW - 38, 9.6, false, true), {
          x: U.r2(cxCard + 23),
          y: U.r2(cardY + 14),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 9.6,
          "font-weight": "700",
          fill: toneText(accent),
        }),
        ctx.text(rightTag, {
          x: U.r2(cxCard + cardW - 10),
          y: U.r2(cardY + 14),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 9.2,
          "font-weight": "700",
          fill: toneText(accent),
        }),
      ];

      qLines.forEach((line, li) => {
        kids.push(
          ctx.text(line, {
            x: U.r2(cxCard + 10),
            y: U.r2(cardY + 34 + li * 13.5),
            className: "k-sans",
            "font-size": 9.2,
            fill: T.inkMuted,
          })
        );
      });

      svg.add(ctx.el("g", clickAttrs, kids));
    });
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const requestedDossier = String(cfg.density || "").trim().toLowerCase() === "dossier";
    const width = U.safeNum(cfg.width, 1200);
    const height = U.safeNum(cfg.height, requestedDossier ? 1080 : 760);
    const isDossier = requestedDossier || height >= 940;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height);

    const meta = (bundle && bundle.meta) || {};
    const pData = (bundle && bundle.lenses && bundle.lenses.paths) || {};
    const flowData = (bundle && bundle.lenses && bundle.lenses.flow) || {};
    const speakerPaths = Array.isArray(pData.speaker_paths) ? pData.speaker_paths : [];
    const centroidPath = Array.isArray(pData.centroid_path) ? pData.centroid_path : [];
    const rawInflections = Array.isArray(pData.inflections) ? pData.inflections : [];
    const conceptPins = Array.isArray(pData.concept_pins) ? pData.concept_pins : [];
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

    const poles = pData.axis_poles || meta.axis_poles || {};
    const varExp = Array.isArray(pData.var_explained)
      ? pData.var_explained
      : Array.isArray(meta.pc_variance_explained)
      ? meta.pc_variance_explained
      : [];

    const focusSet = U.normalizeFocus(st.focus);
    const time = U.resolveTime(bundle, st);
    const rounds =
      Array.isArray(pData.rounds) && pData.rounds.length
        ? pData.rounds
        : Array.isArray(bundle && bundle.rounds)
        ? bundle.rounds.map((r) => r.round_id)
        : [];
    const nR = Math.max(rounds.length, centroidPath.length);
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

    const speakerItems = speakerPaths.map((sp, idx) => {
      const sid = Number(sp.speaker_id);
      const isOrtho = Boolean(sp.is_orthogonal || (orthoSpeakerId != null && sid === orthoSpeakerId));
      const focused = focusSet.has(sid);
      const dimmed = focusSet.size > 0 && !focused;
      const pts = (sp.points || []).filter((p, pi) => {
        const ri = p.round_index != null ? Number(p.round_index) : pi;
        return ri >= startIdx && ri <= nowIdx && p.present !== false;
      });
      let disp = 0;
      if (pts.length >= 2) {
        disp = Math.hypot(
          U.safeNum(pts[pts.length - 1].x, 0) - U.safeNum(pts[0].x, 0),
          U.safeNum(pts[pts.length - 1].y, 0) - U.safeNum(pts[0].y, 0)
        );
      }
      const spokenCount = pts.filter((p) => p.spoken !== false).length;
      return {
        sid,
        sp,
        idx,
        isOrtho,
        color: speakerColorForTheme(sp.color, idx, isOrtho, hasOrtho),
        focused,
        dimmed,
        pts,
        disp,
        spokenCount,
      };
    });

    const clusterEvents = normalizeClusterEvents(rawClusterInf, rawInflections, rounds);
    const pc1Pct = varExp[0] != null ? Math.round(U.safeNum(varExp[0], 0) * 100) : null;
    const pc2Pct = varExp[1] != null ? Math.round(U.safeNum(varExp[1], 0) * 100) : null;
    const totPct = pc1Pct != null && pc2Pct != null ? pc1Pct + pc2Pct : null;
    const pivotCount = centroidPath.filter((c) => c && c.is_pivot).length;
    const rStartLbl = fmtRound(rounds[startIdx], startIdx);
    const rNowLbl = fmtRound(rounds[nowIdx], nowIdx);

    const validK = kStarSeries.filter((v) => v != null && Number.isFinite(Number(v))).map(Number);
    let kPill = null;
    if (validK.length >= 2) {
      const k0 = validK[0];
      const k1 = validK[validK.length - 1];
      const net = k1 - k0;
      kPill = {
        label: "K*",
        value: U.fmt(k0, 2) + "→" + U.fmt(k1, 2),
        color: net < -0.15 ? T.emerald : net > 0.15 ? T.rose : T.cyan,
      };
    } else if (validK.length === 1) {
      kPill = { label: "K*", value: U.fmt(validK[0], 2), color: T.cyan };
    }

    const disputeAxis = String(meta.center_of_disagreement || "").trim();
    const titlePrefix = meta.title ? U.trunc(meta.title, disputeAxis ? 50 : 60) + " · " : "";
    const subtitle = disputeAxis
      ? titlePrefix + "Dispute Axis: " + disputeAxis
      : titlePrefix +
        "Window " +
        rStartLbl +
        " → " +
        rNowLbl +
        " · ◇ start → ● current · dashed = consensus centroid";

    const headerBadges = [
      totPct != null ? { label: "PC1+PC2", value: totPct + "%", color: T.cyan } : null,
      kPill,
      { label: "PIVOTS", value: String(pivotCount), color: T.gold },
      { label: "SPEAKERS", value: String(speakerPaths.length), color: T.violet },
    ].filter(Boolean);

    svg.add(
      U.drawHeader(
        ctx,
        width,
        isDossier
          ? "Directed Opinion Paths, Drift & Clustering"
          : "Directed Semantic Trajectories (PC1 × PC2)",
        subtitle,
        headerBadges
      )
    );

    if (!speakerPaths.length && !centroidPath.length) {
      svg.add(
        U.drawEmptyState(ctx, 24, 78, width - 48, height - 102, "No trajectory path data available")
      );
      return svg;
    }

    const onFocusSpeaker = typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null;
    const selectRound =
      typeof st.onSelectRound === "function"
        ? st.onSelectRound
        : typeof st.onSeekRound === "function"
        ? st.onSeekRound
        : null;

    const sharedData = {
      speakerItems,
      speakerCount: speakerItems.length,
      centroidPath,
      conceptPins,
      clusterEvents,
      rawInflections,
      kStarSeries,
      meanSimSeries,
      poles,
      pc1Pct,
      pc2Pct,
      rounds,
      nR,
      startIdx,
      nowIdx,
      focusSet,
      centroidConcept: String(meta.centroid_concept || "").trim(),
      onFocusSpeaker,
      selectRound,
    };

    if (isDossier) {
      renderTrajectoryPlane(
        ctx,
        svg,
        { x: 24, y: 78, w: 702, h: 692 },
        sharedData,
        { isDossier: true }
      );
      renderDriftPanel(ctx, svg, { x: 742, y: 78, w: 434, h: 334 }, sharedData);
      renderClusteringPanel(ctx, svg, { x: 742, y: 428, w: 434, h: 342 }, sharedData);
      renderInflectionDossier(ctx, svg, { x: 24, y: 786, w: 1152, h: 270 }, sharedData);
      return svg;
    }

    const padX = 24;
    const topY = 74;
    const bottomPad = 20;
    const hasInf = clusterEvents.length > 0;
    const infH = hasInf ? 128 : 0;
    const gapY = hasInf ? 12 : 0;
    const plotPanelW = width - padX * 2;
    const plotPanelH = height - topY - bottomPad - infH - gapY;

    renderTrajectoryPlane(
      ctx,
      svg,
      { x: padX, y: topY, w: plotPanelW, h: plotPanelH },
      sharedData,
      { isDossier: false }
    );
    if (hasInf) {
      renderCompactInflections(
        ctx,
        svg,
        { x: padX, y: topY + plotPanelH + gapY, w: plotPanelW, h: infH },
        sharedData
      );
    }

    return svg;
  }

  return { render };
});
