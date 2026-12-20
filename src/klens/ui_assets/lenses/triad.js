(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.triad = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
  const T = Svg.THEME;
  const U = Svg.util;

  function roleColor(role) {
    const r = String(role || "").toLowerCase();
    if (r.includes("contra")) return T.rose;
    if (r.includes("ortho")) return T.violet;
    if (r.includes("out")) return T.amber;
    return T.emerald;
  }

  function plusPoints(cx, cy, r) {
    const arm = r * 1.12;
    const w = r * 0.38;
    const pts = [
      [cx - w, cy - arm],
      [cx + w, cy - arm],
      [cx + w, cy - w],
      [cx + arm, cy - w],
      [cx + arm, cy + w],
      [cx + w, cy + w],
      [cx + w, cy + arm],
      [cx - w, cy + arm],
      [cx - w, cy + w],
      [cx - arm, cy + w],
      [cx - arm, cy - w],
      [cx - w, cy - w],
    ];
    return pts.map((p) => U.r2(p[0]) + "," + U.r2(p[1])).join(" ");
  }

  function buildRoleMarker(ctx, cx, cy, r, role, color, opts) {
    const cfg = opts || {};
    const alpha = cfg.alpha != null ? cfg.alpha : 1;
    const inactive = !!cfg.inactive;
    const focused = !!cfg.focused;
    const fillCol = inactive ? T.panel : color;
    const strokeCol = focused ? T.inkStrong : inactive ? color : T.panel;
    const strokeW = focused ? 2 : 1.35;
    const rLow = String(role || "").toLowerCase();

    if (rLow.includes("contra")) {
      const pts = [
        [cx, cy - r * 1.18],
        [cx + r * 1.06, cy + r * 0.86],
        [cx - r * 1.06, cy + r * 0.86],
      ]
        .map((p) => U.r2(p[0]) + "," + U.r2(p[1]))
        .join(" ");
      return [
        ctx.el("polygon", {
          points: pts,
          fill: fillCol,
          "fill-opacity": alpha,
          stroke: strokeCol,
          "stroke-width": strokeW,
          "stroke-linejoin": "round",
        }),
      ];
    }

    if (rLow.includes("out")) {
      const d = r * 1.16;
      const pts = [
        [cx, cy - d],
        [cx + d, cy],
        [cx, cy + d],
        [cx - d, cy],
      ]
        .map((p) => U.r2(p[0]) + "," + U.r2(p[1]))
        .join(" ");
      return [
        ctx.el("polygon", {
          points: pts,
          fill: fillCol,
          "fill-opacity": alpha,
          stroke: strokeCol,
          "stroke-width": strokeW,
          "stroke-linejoin": "round",
        }),
      ];
    }

    if (rLow.includes("ortho")) {
      return [
        ctx.el("circle", {
          cx: U.r2(cx),
          cy: U.r2(cy),
          r: U.r2(r * 1.38),
          fill: color,
          "fill-opacity": U.r2(alpha * 0.14),
          stroke: color,
          "stroke-opacity": U.r2(alpha * 0.58),
          "stroke-width": 1.15,
        }),
        ctx.el("polygon", {
          points: plusPoints(cx, cy, r),
          fill: fillCol,
          "fill-opacity": alpha,
          stroke: strokeCol,
          "stroke-width": Math.max(1.0, strokeW * 0.85),
          "stroke-linejoin": "round",
        }),
      ];
    }

    return [
      ctx.el("circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(r),
        fill: fillCol,
        "fill-opacity": alpha,
        stroke: strokeCol,
        "stroke-width": strokeW,
      }),
    ];
  }

  function arcWedgePath(cx, cy, rInner, rOuter, degStart, degEnd) {
    const a0 = (degStart * Math.PI) / 180;
    const a1 = (degEnd * Math.PI) / 180;
    const large = Math.abs(degEnd - degStart) > 180 ? 1 : 0;
    const sweep = degEnd >= degStart ? 1 : 0;
    const x0 = cx + Math.cos(a0) * rOuter;
    const y0 = cy + Math.sin(a0) * rOuter;
    const x1 = cx + Math.cos(a1) * rOuter;
    const y1 = cy + Math.sin(a1) * rOuter;
    if (rInner <= 0.01) {
      return (
        "M " +
        U.r2(cx) +
        " " +
        U.r2(cy) +
        " L " +
        U.r2(x0) +
        " " +
        U.r2(y0) +
        " A " +
        U.r2(rOuter) +
        " " +
        U.r2(rOuter) +
        " 0 " +
        large +
        " " +
        sweep +
        " " +
        U.r2(x1) +
        " " +
        U.r2(y1) +
        " Z"
      );
    }
    const ix1 = cx + Math.cos(a1) * rInner;
    const iy1 = cy + Math.sin(a1) * rInner;
    const ix0 = cx + Math.cos(a0) * rInner;
    const iy0 = cy + Math.sin(a0) * rInner;
    return (
      "M " +
      U.r2(x0) +
      " " +
      U.r2(y0) +
      " A " +
      U.r2(rOuter) +
      " " +
      U.r2(rOuter) +
      " 0 " +
      large +
      " " +
      sweep +
      " " +
      U.r2(x1) +
      " " +
      U.r2(y1) +
      " L " +
      U.r2(ix1) +
      " " +
      U.r2(iy1) +
      " A " +
      U.r2(rInner) +
      " " +
      U.r2(rInner) +
      " 0 " +
      large +
      " " +
      (1 - sweep) +
      " " +
      U.r2(ix0) +
      " " +
      U.r2(iy0) +
      " Z"
    );
  }

  function normalizeRoundEvolution(rawEvo) {
    if (!Array.isArray(rawEvo)) return [];
    return rawEvo.map((r, idx) => {
      const obj = r && typeof r === "object" ? r : {};
      const zRaw = obj.ortho_z != null ? obj.ortho_z : obj.z_score;
      const zVal = zRaw != null && Number.isFinite(Number(zRaw)) ? Number(zRaw) : NaN;
      const isSig =
        obj.is_significant != null
          ? Boolean(obj.is_significant)
          : Number.isFinite(zVal) && zVal >= 2.0;
      return {
        round:
          obj.round != null
            ? obj.round
            : obj.round_idx != null
              ? Number(obj.round_idx) + 1
              : idx + 2,
        roundIdx: obj.round_idx != null ? Number(obj.round_idx) : idx + 1,
        roles: obj.roles && typeof obj.roles === "object" ? obj.roles : {},
        active:
          obj.active_speakers && typeof obj.active_speakers === "object"
            ? obj.active_speakers
            : null,
        orthoSpeaker: obj.ortho_speaker || obj.orthogonal_agent || null,
        orthoZ: zVal,
        isSignificant: isSig,
      };
    });
  }

  function isActiveInRound(revo, speaker) {
    if (revo.active && Object.prototype.hasOwnProperty.call(revo.active, speaker)) {
      return Boolean(revo.active[speaker]);
    }
    return !!(revo.roles && Object.prototype.hasOwnProperty.call(revo.roles, speaker));
  }

  function roleInRound(revo, speaker) {
    const raw = revo.roles && revo.roles[speaker];
    return raw ? String(raw) : "Consensus";
  }

  function selectStripAgents(agents, evo, focusSet, maxRows) {
    const ranked = agents.map((a, idx) => {
      const spk = String(a.speaker || "");
      let dissentCount = 0;
      let sigCount = 0;
      for (let i = 0; i < evo.length; i++) {
        const r = evo[i];
        if (!isActiveInRound(r, spk)) continue;
        if (roleInRound(r, spk) !== "Consensus") dissentCount++;
        if (r.isSignificant && r.orthoSpeaker === spk) sigCount++;
      }
      const finalRole = String(a.role || "Consensus");
      const hasEvent = dissentCount > 0 || sigCount > 0 || finalRole !== "Consensus";
      const absLoad = Math.abs(U.safeNum(a.signed_mode_loading, U.safeNum(a.mode_loading, 0)));
      return {
        agent: a,
        origIdx: idx,
        sid: Number(a.speaker_id),
        spk,
        finalRole,
        dissentCount,
        sigCount,
        hasEvent,
        absLoad,
        dLocal: U.safeNum(a.d_local, 0),
      };
    });

    ranked.sort((a, b) => {
      if (a.hasEvent !== b.hasEvent) return a.hasEvent ? -1 : 1;
      if (b.dissentCount !== a.dissentCount) return b.dissentCount - a.dissentCount;
      if (b.sigCount !== a.sigCount) return b.sigCount - a.sigCount;
      if (b.absLoad !== a.absLoad) return b.absLoad - a.absLoad;
      if (b.dLocal !== a.dLocal) return b.dLocal - a.dLocal;
      return a.spk.localeCompare(b.spk);
    });

    if (ranked.length <= maxRows) {
      return { stripAgents: ranked, omittedCount: 0, omittedQuietConsensus: true };
    }

    const keep = new Set();
    for (let i = 0; i < ranked.length; i++) {
      if (focusSet.has(ranked[i].sid) && keep.size < maxRows) {
        keep.add(ranked[i].spk);
      }
    }
    for (let i = 0; i < ranked.length && keep.size < maxRows; i++) {
      keep.add(ranked[i].spk);
    }

    const stripAgents = [];
    let omittedQuietConsensus = true;
    for (let i = 0; i < ranked.length; i++) {
      if (keep.has(ranked[i].spk)) {
        stripAgents.push(ranked[i]);
      } else if (ranked[i].hasEvent) {
        omittedQuietConsensus = false;
      }
    }
    return {
      stripAgents,
      omittedCount: Math.max(0, ranked.length - stripAgents.length),
      omittedQuietConsensus,
    };
  }

  function selectEvolutionColumns(evo, stripAgents, maxCols, triggerThreshold) {
    const total = evo.length;
    if (total <= triggerThreshold) {
      return { cols: evo, subsampled: false };
    }

    const spkList = stripAgents.map((entry) => entry.spk);
    const meta = evo.map((r, i) => {
      let flipCount = 0;
      if (i > 0) {
        const prev = evo[i - 1];
        for (let s = 0; s < spkList.length; s++) {
          const spk = spkList[s];
          const prevAct = isActiveInRound(prev, spk);
          const curAct = isActiveInRound(r, spk);
          const prevRole = prevAct ? roleInRound(prev, spk) : "__inactive__";
          const curRole = curAct ? roleInRound(r, spk) : "__inactive__";
          if (prevRole !== curRole) flipCount++;
        }
      }
      const isEdge = i === 0 || i === total - 1;
      const isFlip = flipCount > 0;
      const isSig = r.isSignificant;
      const zBonus = Number.isFinite(r.orthoZ) ? Math.min(1.5, Math.max(0, r.orthoZ - 1.5) * 0.4) : 0;
      const priority =
        (isFlip ? 2.5 : 0) + (isSig ? 2.0 : 0) + Math.min(2.0, flipCount * 0.5) + zBonus;
      return { idx: i, isEdge, isImportant: isEdge || isFlip || isSig, priority };
    });

    const important = meta.filter((m) => m.isImportant).map((m) => m.idx);
    let selected;

    if (important.length <= maxCols) {
      const chosen = new Set(important);
      while (chosen.size < maxCols) {
        const arr = Array.from(chosen).sort((a, b) => a - b);
        let bestGap = 0;
        let bestMid = -1;
        for (let k = 0; k < arr.length - 1; k++) {
          const gap = arr[k + 1] - arr[k];
          if (gap > bestGap) {
            bestGap = gap;
            bestMid = Math.round((arr[k] + arr[k + 1]) / 2);
          }
        }
        if (bestGap <= 1 || bestMid < 0 || chosen.has(bestMid)) break;
        chosen.add(bestMid);
      }
      selected = Array.from(chosen).sort((a, b) => a - b);
    } else {
      selected = important.slice();
      while (selected.length > maxCols) {
        let dropPos = 1;
        let minCost = Infinity;
        for (let k = 1; k < selected.length - 1; k++) {
          const span = selected[k + 1] - selected[k - 1];
          const cost = span + meta[selected[k]].priority * 1.15;
          if (cost < minCost) {
            minCost = cost;
            dropPos = k;
          }
        }
        selected.splice(dropPos, 1);
      }
    }

    return {
      cols: selected.map((idx) => evo[idx]),
      subsampled: true,
    };
  }

  function drawEvolutionStrip(ctx, svg, x, y, w, h, triad, agents, focusSet, onFocusSpeaker) {
    const rawEvo = normalizeRoundEvolution(triad.round_evolution);
    const { stripAgents, omittedCount, omittedQuietConsensus } = selectStripAgents(
      agents,
      rawEvo,
      focusSet,
      14
    );
    const { cols, subsampled } = selectEvolutionColumns(rawEvo, stripAgents, 22, 24);

    svg.add(U.drawPanel(ctx, x, y, w, h, {}));

    const headerG = ctx.el("g", {});
    headerG.add(
      ctx.el("line", {
        x1: U.r2(x + 12),
        y1: U.r2(y + 30),
        x2: U.r2(x + w - 12),
        y2: U.r2(y + 30),
        stroke: T.hairline,
        "stroke-opacity": 0.14,
        "stroke-width": 1,
      })
    );

    const legendItems = [
      { kind: "box", label: "CON", fill: T.rose, fillOp: 0.82, mono: true },
      { kind: "box", label: "ORT", fill: T.violet, fillOp: 0.82, mono: true },
      { kind: "box", label: "OUT", fill: T.amber, fillOp: 0.82, mono: true },
      {
        kind: "box",
        label: "Consensus",
        fill: T.emerald,
        fillOp: 0.16,
        stroke: T.emerald,
        strokeOp: 0.55,
        mono: false,
      },
      { kind: "star", label: "★ Z≥2", color: T.rose, mono: true },
    ];
    const swatchSz = 8.5;
    const itemGap = 10;
    const legendMeasures = legendItems.map((it) => {
      const tw = U.approxTextWidth(it.label, 8.8, it.mono);
      const iw = it.kind === "box" ? swatchSz + 4 + tw : tw;
      return { it, iw };
    });
    const legendTotalW =
      legendMeasures.reduce((acc, m) => acc + m.iw, 0) + itemGap * (legendMeasures.length - 1);
    const legendStartX = x + w - 14 - legendTotalW;

    let lx = legendStartX;
    for (let i = 0; i < legendMeasures.length; i++) {
      const { it, iw } = legendMeasures[i];
      if (it.kind === "box") {
        headerG.add(
          ctx.el("rect", {
            x: U.r2(lx),
            y: U.r2(y + 12.2),
            width: swatchSz,
            height: swatchSz,
            rx: 2,
            fill: it.fill,
            "fill-opacity": it.fillOp,
            stroke: it.stroke || null,
            "stroke-opacity": it.stroke ? it.strokeOp : null,
            "stroke-width": it.stroke ? 0.8 : null,
          }),
          ctx.text(it.label, {
            x: U.r2(lx + swatchSz + 4),
            y: U.r2(y + 19.6),
            className: it.mono ? "k-mono" : "k-sans",
            "font-size": 8.8,
            "font-weight": it.mono ? "600" : "500",
            fill: T.inkMuted,
          })
        );
      } else {
        headerG.add(
          ctx.text(it.label, {
            x: U.r2(lx),
            y: U.r2(y + 19.6),
            className: "k-mono",
            "font-size": 8.8,
            "font-weight": "700",
            fill: it.color,
          })
        );
      }
      lx += iw + itemGap;
    }

    let statusText = "";
    if (omittedCount > 0) {
      const omitLbl = omittedQuietConsensus ? " quiet consensus" : " more";
      statusText =
        "Top " +
        stripAgents.length +
        " · +" +
        omittedCount +
        omitLbl +
        (subsampled ? " · " + cols.length + "/" + rawEvo.length + "r" : "");
    } else if (subsampled) {
      statusText = cols.length + "/" + rawEvo.length + " rounds · flips & Z≥2";
    } else if (cols.length > 0) {
      statusText = stripAgents.length + " speakers · " + cols.length + " rounds";
    }

    const statusRightX = legendStartX - 16;
    let titleRightLimit = legendStartX - 16;
    if (statusText) {
      const statusW = U.approxTextWidth(statusText, 9.5, true);
      headerG.add(
        ctx.el("line", {
          x1: U.r2(legendStartX - 8),
          y1: U.r2(y + 10),
          x2: U.r2(legendStartX - 8),
          y2: U.r2(y + 22),
          stroke: T.hairline,
          "stroke-opacity": 0.28,
          "stroke-width": 1,
        }),
        ctx.text(statusText, {
          x: U.r2(statusRightX),
          y: U.r2(y + 20),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 9.5,
          fill: omittedCount > 0 || subsampled ? T.cyan : T.inkMuted,
        })
      );
      titleRightLimit = statusRightX - statusW - 14;
    }

    const maxTitleChars = Math.max(16, Math.floor((titleRightLimit - (x + 14)) / 7.1));
    headerG.add(
      ctx.text(U.trunc("ROUND-BY-ROUND GEOMETRIC TRIAD EVOLUTION STRIP", maxTitleChars), {
        x: U.r2(x + 14),
        y: U.r2(y + 20),
        className: "k-sans",
        "font-size": 11.5,
        "font-weight": "700",
        fill: T.ink,
        "letter-spacing": "0.02em",
      })
    );
    svg.add(headerG);

    if (!cols.length || !stripAgents.length) {
      svg.add(
        ctx.text("Round-by-round evolution strip requires at least 2 deliberation rounds", {
          x: U.r2(x + w / 2),
          y: U.r2(y + 30 + (h - 30) / 2),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": 11.5,
          fill: T.inkMuted,
        })
      );
      return;
    }

    const nameColW = 124;
    const gridLeft = x + 14 + nameColW;
    const gridRight = x + w - 14;
    const gridW = Math.max(120, gridRight - gridLeft);
    const axisAreaH = 38;
    const gridAreaTop = y + 38;
    const gridAreaBot = y + h - axisAreaH;
    const availH = Math.max(60, gridAreaBot - gridAreaTop);

    const nRows = stripAgents.length;
    const nCols = cols.length;
    const rowStep = Math.min(40, availH / Math.max(1, nRows));
    const totalGridH = rowStep * nRows;
    const matrixTop = gridAreaTop + Math.round((availH - totalGridH) * 0.48);
    const matrixBot = matrixTop + totalGridH;
    const colStep = gridW / Math.max(1, nCols);

    const gapX = colStep >= 36 ? 3 : 2;
    const gapY = rowStep >= 22 ? 2.4 : 1.6;
    const cellW = Math.max(8, colStep - gapX);
    const cellH = Math.max(8, rowStep - gapY);
    const cellRx = cellH >= 18 ? 3.5 : 2.5;
    const rowLabelFs = nRows > 10 ? 9.4 : 10;
    const cellFs = Math.min(9.5, Math.max(7.6, Math.min(cellH * 0.48, cellW * 0.21)));

    const roleStyle = {
      Contrarian: { code: "CON", fill: T.rose, fillOp: 0.82 },
      Orthogonal: { code: "ORT", fill: T.violet, fillOp: 0.82 },
      Outlier: { code: "OUT", fill: T.amber, fillOp: 0.82 },
    };

    const stripG = ctx.el("g", {});

    for (let rIdx = 0; rIdx < nRows; rIdx++) {
      const entry = stripAgents[rIdx];
      const a = entry.agent;
      const spk = entry.spk;
      const sid = entry.sid;
      const focused = focusSet.has(sid);
      const dimmed = focusSet.size > 0 && !focused;
      const ry = matrixTop + rIdx * rowStep;
      const rowCy = ry + rowStep / 2;
      const spCol = a.color || T.palette[entry.origIdx % T.palette.length];
      const clickAttrs =
        typeof onFocusSpeaker === "function"
          ? {
              className: "k-hit",
              onClick: (e) => onFocusSpeaker(sid, !!(e && e.shiftKey)),
            }
          : {};

      let nameFill = T.inkMuted;
      let nameWeight = "500";
      if (focused) {
        nameFill = T.inkStrong;
        nameWeight = "700";
      } else if (entry.finalRole === "Contrarian") {
        nameFill = T.rose;
        nameWeight = "600";
      } else if (entry.finalRole === "Orthogonal") {
        nameFill = T.violet;
        nameWeight = "600";
      } else if (entry.finalRole === "Outlier") {
        nameFill = T.amber;
        nameWeight = "600";
      } else if (entry.hasEvent) {
        nameFill = T.inkStrong;
        nameWeight = "600";
      }

      const rowKids = [];
      if (focused) {
        rowKids.push(
          ctx.el("rect", {
            x: U.r2(x + 10),
            y: U.r2(ry + gapY / 2),
            width: U.r2(nameColW),
            height: U.r2(cellH),
            rx: 4,
            fill: spCol,
            "fill-opacity": 0.14,
            stroke: spCol,
            "stroke-opacity": 0.45,
            "stroke-width": 0.9,
          })
        );
      }

      rowKids.push(
        ctx.el("circle", {
          cx: U.r2(x + 20),
          cy: U.r2(rowCy),
          r: focused ? 3.8 : 3,
          fill: spCol,
        }),
        ctx.text(U.speakerName(a, 14), {
          x: U.r2(x + 29),
          y: U.r2(rowCy),
          dy: "0.35em",
          className: "k-sans",
          "font-size": rowLabelFs,
          "font-weight": nameWeight,
          fill: nameFill,
        })
      );

      for (let cIdx = 0; cIdx < nCols; cIdx++) {
        const revo = cols[cIdx];
        const cxCell = gridLeft + cIdx * colStep + gapX / 2;
        const cyCell = ry + gapY / 2;
        const centerX = cxCell + cellW / 2;
        const centerY = cyCell + cellH / 2;
        const active = isActiveInRound(revo, spk);

        if (!active) {
          rowKids.push(
            ctx.el("rect", {
              x: U.r2(cxCell),
              y: U.r2(cyCell),
              width: U.r2(cellW),
              height: U.r2(cellH),
              rx: cellRx,
              fill: T.panelInset,
              "fill-opacity": 0.95,
              stroke: T.border,
              "stroke-opacity": 0.42,
              "stroke-width": 0.7,
            }),
            ctx.text("—", {
              x: U.r2(centerX),
              y: U.r2(centerY),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": U.r2(cellFs),
              fill: T.inkDim,
              opacity: 0.6,
            })
          );
          continue;
        }

        const role = roleInRound(revo, spk);
        const isSigCell = revo.isSignificant && revo.orthoSpeaker === spk;
        const styled = roleStyle[role];

        if (styled) {
          rowKids.push(
            ctx.el("rect", {
              x: U.r2(cxCell),
              y: U.r2(cyCell),
              width: U.r2(cellW),
              height: U.r2(cellH),
              rx: cellRx,
              fill: styled.fill,
              "fill-opacity": styled.fillOp,
              stroke: isSigCell ? T.inkStrong : styled.fill,
              "stroke-opacity": isSigCell ? 0.9 : 0.3,
              "stroke-width": isSigCell ? 1.3 : 0.7,
            }),
            ctx.text(isSigCell ? styled.code + " ★" : styled.code, {
              x: U.r2(centerX),
              y: U.r2(centerY),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": U.r2(isSigCell ? Math.min(cellFs, 8.6) : cellFs),
              "font-weight": "700",
              fill: T.onAccent,
            })
          );
        } else {
          rowKids.push(
            ctx.el("rect", {
              x: U.r2(cxCell),
              y: U.r2(cyCell),
              width: U.r2(cellW),
              height: U.r2(cellH),
              rx: cellRx,
              fill: T.emerald,
              "fill-opacity": 0.14,
              stroke: isSigCell ? T.rose : T.emerald,
              "stroke-opacity": isSigCell ? 0.8 : 0.22,
              "stroke-width": isSigCell ? 1.2 : 0.7,
            }),
            ctx.text(isSigCell ? "★" : "·", {
              x: U.r2(centerX),
              y: U.r2(centerY),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": U.r2(isSigCell ? Math.min(12.5, cellFs + 2.2) : Math.min(13, cellFs + 3)),
              "font-weight": "700",
              fill: isSigCell ? T.rose : T.emerald,
              opacity: isSigCell ? 0.96 : 0.68,
            })
          );
        }
      }

      stripG.add(
        ctx.el("g", Object.assign({ opacity: dimmed ? 0.26 : 1 }, clickAttrs), rowKids)
      );
    }

    const roundAxisFs = nCols > 18 ? 8.5 : 9.1;
    const zAxisFs = nCols > 18 ? 7.7 : 8.3;
    const roundLblY = matrixBot + 13;
    const zLblY = matrixBot + 25;

    for (let cIdx = 0; cIdx < nCols; cIdx++) {
      const revo = cols[cIdx];
      const colCx = gridLeft + cIdx * colStep + colStep / 2;
      const isSig = revo.isSignificant;
      const zStr = Number.isFinite(revo.orthoZ)
        ? "Z=" +
          (!isSig && revo.orthoZ >= 1.95 && revo.orthoZ < 2.0
            ? U.fmt(revo.orthoZ, 2)
            : U.fmt(revo.orthoZ, 1)) +
          (isSig ? "*" : "")
        : "Z=—";

      stripG.add(
        ctx.text("R" + revo.round, {
          x: U.r2(colCx),
          y: U.r2(roundLblY),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": roundAxisFs,
          "font-weight": isSig ? "700" : "600",
          fill: isSig ? T.rose : T.ink,
        }),
        ctx.text(zStr, {
          x: U.r2(colCx),
          y: U.r2(zLblY),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": zAxisFs,
          "font-weight": isSig ? "700" : "500",
          fill: isSig ? T.rose : T.inkDim,
        })
      );
    }

    svg.add(stripG);
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const width = U.safeNum(cfg.width, 1200);
    const height = U.safeNum(cfg.height, 760);
    const isDossier = cfg.density === "dossier" || height >= 940;
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height);

    const meta = (bundle && bundle.meta) || {};
    const triad = (bundle && bundle.lenses && bundle.lenses.triad) || {};
    const agents = Array.isArray(triad.agents) ? triad.agents : [];
    const focusSet = U.normalizeFocus(st.focus);

    const lam2 = triad.lambda_2;
    const tCert = triad.t_cert;
    const orthoZ = triad.orthogonal_z_score;
    const contraDeg = triad.contrarian_angle_deg;
    const isStatOrtho = !!triad.is_statistically_orthogonal;

    const isUncert =
      tCert == null ||
      !Number.isFinite(Number(tCert)) ||
      Number(tCert) >= 999 ||
      (lam2 != null && Number(lam2) >= 0.999);
    const disputeAxis = meta.center_of_disagreement
      ? String(meta.center_of_disagreement).trim()
      : "";
    const shortTitle = meta.title
      ? disputeAxis
        ? U.trunc(meta.title, 36) + " · "
        : meta.title + " · "
      : "";
    const subtitle =
      shortTitle +
      (disputeAxis
        ? "Dispute Axis: " + disputeAxis
        : "Angular consensus-orthogonal-contrarian geometry + subdominant eigenmode λ₂ tug-of-war");
    svg.add(
      U.drawHeader(
        ctx,
        width,
        "Spectral Triad & Polar Dissent Compass",
        subtitle,
        [
          { label: "|λ₂|", value: U.fmt(lam2, 3), color: T.cyan },
          {
            label: "T_cert",
            value: isUncert ? "Uncert." : U.fmt(tCert, 0) + "r",
            color: isUncert ? T.rose : T.violet,
          },
          {
            label: "ORTHO Z",
            value: U.fmt(orthoZ, 2),
            color: isStatOrtho ? T.amber : T.inkMuted,
          },
          {
            label: "CONTRA",
            value: contraDeg != null ? Math.round(contraDeg) + "°" : "—",
            color: T.rose,
          },
        ]
      )
    );

    if (!agents.length) {
      svg.add(
        U.drawEmptyState(ctx, 24, 78, width - 48, height - 102, "No spectral triad agent data available")
      );
      return svg;
    }

    const padX = 24;
    const topY = 74;
    const bodyH = height - topY - 20;
    const stripGap = 12;
    const topPanelH = isDossier ? Math.round((bodyH - stripGap) * 0.62) : bodyH;
    const gap = 16;
    const leftW = Math.round((width - padX * 2 - gap) * 0.54);
    const rightW = width - padX * 2 - gap - leftW;
    const leftX = padX;
    const rightX = leftX + leftW + gap;

    svg.add(
      U.drawPanel(ctx, leftX, topY, leftW, topPanelH, {
        title: "POLAR DISSENT COMPASS",
        rightText: "0° Aligned · 60°–127° Orthogonal · 127°–180° Contrarian",
        rightColor: T.inkMuted,
      })
    );

    const compassAreaTop = topY + 38;
    const summaryH = 68;
    const sumY = isDossier ? topY + topPanelH - 70 : topY + topPanelH - summaryH - 10;
    const legendBarH = 22;
    const legendBarY = sumY - legendBarH - 6;
    const compassAreaH = Math.max(168, legendBarY - compassAreaTop - 4);
    const cx = leftX + leftW * 0.525;
    const cy = compassAreaTop + compassAreaH * 0.5;
    const maxR = Math.max(84, Math.min(leftW * 0.34, compassAreaH * (isDossier ? 0.39 : 0.405)));

    const isoR = Math.max(0.05, U.safeNum(triad.isolation_radius, 0.5));
    let maxD = isoR * 1.35;
    agents.forEach((a) => {
      const d = Math.max(U.safeNum(a.d_local, 0), 0);
      if (d > maxD) maxD = d;
    });
    const rScaleMax = maxD * 1.12;
    const mapR = (d) => U.clamp(U.safeNum(d, 0) / rScaleMax, 0.06, 0.98) * maxR;

    const compassG = ctx.el("g", {});

    const zones = [
      { s: -60, e: 60, col: T.emerald, op: 0.08 },
      { s: 60, e: 127, col: T.amber, op: 0.085 },
      { s: -127, e: -60, col: T.cyan, op: 0.085 },
      { s: 127, e: 180, col: T.rose, op: 0.1 },
      { s: -180, e: -127, col: T.rose, op: 0.1 },
    ];
    zones.forEach((z) => {
      compassG.add(
        ctx.el("path", {
          d: arcWedgePath(cx, cy, 0, maxR, z.s, z.e),
          fill: z.col,
          "fill-opacity": z.op,
        })
      );
    });

    [0.33, 0.66, 1.0].forEach((f, idx) => {
      compassG.add(
        ctx.el("circle", {
          cx: U.r2(cx),
          cy: U.r2(cy),
          r: U.r2(maxR * f),
          fill: "none",
          stroke: T.hairline,
          "stroke-opacity": idx === 2 ? 0.28 : 0.14,
          "stroke-width": idx === 2 ? 1.1 : 0.8,
          "stroke-dasharray": idx === 2 ? null : "3 3",
        })
      );
    });

    const isoPx = mapR(isoR);
    compassG.add(
      ctx.el("circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(isoPx),
        fill: "none",
        stroke: T.amber,
        "stroke-opacity": 0.72,
        "stroke-width": 1.4,
        "stroke-dasharray": "5 4",
      }),
      ctx.text("Iso R=" + U.fmt(isoR, 2), {
        x: U.r2(cx + isoPx * Math.cos(-Math.PI / 4) + 5),
        y: U.r2(cy + isoPx * Math.sin(-Math.PI / 4) - 4),
        className: "k-mono",
        "font-size": 8.8,
        fill: T.amber,
      })
    );

    const spokeAngles = [0, 60, 127, 180, -60, -127];
    spokeAngles.forEach((deg) => {
      const rad = (deg * Math.PI) / 180;
      const x2 = cx + Math.cos(rad) * maxR;
      const y2 = cy + Math.sin(rad) * maxR;
      const isZoneEdge = Math.abs(deg) === 60 || Math.abs(deg) === 127;
      compassG.add(
        ctx.el("line", {
          x1: U.r2(cx),
          y1: U.r2(cy),
          x2: U.r2(x2),
          y2: U.r2(y2),
          stroke: isZoneEdge ? T.hairline : T.borderStrong,
          "stroke-opacity": isZoneEdge ? 0.35 : 0.4,
          "stroke-width": isZoneEdge ? 1 : 0.9,
          "stroke-dasharray": isZoneEdge ? "4 3" : null,
        })
      );
    });

    const degLabels = [
      { deg: 0, text: "0° Aligned", col: T.emerald, anchor: "start", dx: 8, dy: 0 },
      { deg: -60, text: "60°", col: T.inkMuted, anchor: "start", dx: 5, dy: -6 },
      { deg: -127, text: "127°", col: T.rose, anchor: "end", dx: -5, dy: -6 },
      { deg: 180, text: "180° Contrarian", col: T.rose, anchor: "end", dx: -8, dy: 0 },
      { deg: 127, text: "127°", col: T.rose, anchor: "end", dx: -5, dy: 10 },
      { deg: 60, text: "60°", col: T.inkMuted, anchor: "start", dx: 5, dy: 10 },
      { deg: -90, text: "Orthogonal (+λ₂)", col: T.cyan, anchor: "middle", dx: 0, dy: -11 },
      { deg: 90, text: "Orthogonal (−λ₂)", col: T.amber, anchor: "middle", dx: 0, dy: 15 },
    ];
    degLabels.forEach((dl) => {
      const rad = (dl.deg * Math.PI) / 180;
      const lx = cx + Math.cos(rad) * maxR + dl.dx;
      const ly = cy + Math.sin(rad) * maxR + dl.dy;
      compassG.add(
        ctx.text(dl.text, {
          x: U.r2(lx),
          y: U.r2(ly),
          dy: "0.35em",
          "text-anchor": dl.anchor,
          className: "k-mono",
          "font-size": 9.2,
          "font-weight": "600",
          fill: dl.col,
        })
      );
    });

    const plotted = agents.map((a, idx) => {
      const sid = Number(a.speaker_id);
      const deg = U.clamp(U.safeNum(a.theta_deg, (U.safeNum(a.theta_rad, 0) * 180) / Math.PI), 0, 180);
      const sign = U.safeNum(a.signed_mode_loading, 0) >= 0 ? -1 : 1;
      const rad = (sign * deg * Math.PI) / 180;
      const rr = mapR(a.d_local != null ? a.d_local : a.d_global);
      const px = cx + Math.cos(rad) * rr;
      const py = cy + Math.sin(rad) * rr;
      const roleStr = String(a.role || "Consensus");
      const col = roleColor(roleStr);
      const focused = focusSet.has(sid);
      const dimmed = focusSet.size > 0 && !focused;
      const roleLow = roleStr.toLowerCase();
      const isSpecial =
        roleLow.includes("contra") ||
        roleLow.includes("ortho") ||
        roleLow.includes("out") ||
        a.speaker === triad.contrarian_agent ||
        a.speaker === triad.orthogonal_agent;
      const td = U.clamp(U.safeNum(a.transverse_decoupling, 0), 0, 1);
      const dotR = (focused ? 1.5 : 0) + 5.0 + 4.5 * td;
      return {
        sid,
        a,
        roleStr,
        px,
        py,
        rr,
        deg,
        col,
        dotR,
        focused,
        dimmed,
        isSpecial,
      };
    });

    plotted.forEach((p) => {
      const alpha = p.dimmed ? 0.18 : 0.96;
      const dotR = p.dotR;
      const clickAttrs =
        typeof st.onFocusSpeaker === "function"
          ? {
              className: "k-hit",
              onClick: (e) => st.onFocusSpeaker(p.sid, !!(e && e.shiftKey)),
            }
          : {};
      const gKids = [
        ctx.el("line", {
          x1: U.r2(cx),
          y1: U.r2(cy),
          x2: U.r2(p.px),
          y2: U.r2(p.py),
          stroke: p.col,
          "stroke-opacity": U.r2(alpha * (p.focused ? 0.85 : 0.35)),
          "stroke-width": p.focused ? 2 : 1.1,
        }),
      ];
      if (p.focused) {
        gKids.push(
          ctx.el("circle", {
            cx: U.r2(p.px),
            cy: U.r2(p.py),
            r: U.r2(dotR + 5),
            fill: p.col,
            "fill-opacity": U.r2(alpha * 0.2),
          })
        );
      }
      gKids.push(
        ...buildRoleMarker(ctx, p.px, p.py, dotR, p.roleStr, p.col, {
          alpha,
          inactive: p.a.is_active === false,
          focused: p.focused,
        })
      );
      compassG.add(ctx.el("g", clickAttrs, gKids));
    });

    compassG.add(
      ctx.el("circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: 4,
        fill: T.inkStrong,
        stroke: T.bg,
        "stroke-width": 1.5,
      })
    );

    const labelCandidates = plotted.map((p) => ({
      x: p.px,
      y: p.py,
      text: U.speakerName(p.a, 13),
      color: p.col,
      priority:
        (p.focused ? 200 : 0) +
        (p.isSpecial ? 90 : 0) +
        Math.abs(U.safeNum(p.a.signed_mode_loading, 0)) * 40 +
        U.safeNum(p.a.d_local, 0) * 15,
      fontSize: 9.6,
      padX: 6.5,
      padY: 3.6,
      radius: Math.ceil(p.dotR + 3),
      dimmed: p.dimmed,
    }));

    const compassObstacles = plotted.map((p) => {
      const rPad = p.dotR + 2;
      return { x: p.px - rPad, y: p.py - rPad, w: rPad * 2, h: rPad * 2 };
    });
    compassObstacles.push({ x: cx - 6, y: cy - 6, w: 12, h: 12 });

    const placed = U.placeLabels(
      labelCandidates,
      {
        x: leftX + 12,
        y: compassAreaTop + 4,
        w: leftW - 24,
        h: compassAreaH - 8,
      },
      { pad: 3, obstacles: compassObstacles }
    );

    placed.forEach((pl) => {
      const it = pl.item;
      const ax = U.clamp(it.x, pl.lx, pl.lx + pl.w);
      const ay = U.clamp(it.y, pl.ly, pl.ly + pl.h);
      if (Math.hypot(ax - it.x, ay - it.y) > 9) {
        compassG.add(
          ctx.el("line", {
            x1: U.r2(it.x),
            y1: U.r2(it.y),
            x2: U.r2(ax),
            y2: U.r2(ay),
            stroke: it.color,
            "stroke-opacity": it.dimmed ? 0.14 : 0.42,
            "stroke-width": 0.85,
          })
        );
      }
      compassG.add(
        ctx.el("rect", {
          x: U.r2(pl.lx),
          y: U.r2(pl.ly),
          width: U.r2(pl.w),
          height: U.r2(pl.h),
          rx: 3,
          fill: T.bg,
          "fill-opacity": it.dimmed ? 0.35 : 0.85,
          stroke: it.color,
          "stroke-opacity": it.dimmed ? 0.15 : 0.48,
          "stroke-width": 0.85,
        }),
        ctx.text(it.text, {
          x: U.r2(pl.lx + pl.w / 2),
          y: U.r2(pl.ly + pl.h / 2),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": 9.8,
          "font-weight": "600",
          fill: T.ink,
          opacity: it.dimmed ? 0.35 : 0.96,
        })
      );
    });

    svg.add(compassG);

    const compassLegItems = [
      { kind: "role", role: "Consensus", label: "Consensus", col: T.emerald },
      { kind: "role", role: "Contrarian", label: "Contrarian", col: T.rose },
      { kind: "role", role: "Outlier", label: "Outlier", col: T.amber },
      { kind: "role", role: "Orthogonal", label: "Orthogonal", col: T.violet },
      { kind: "size", label: "Size ∝ Vel. Decoupling", col: T.inkMuted },
    ];
    const legFs = 8.4;
    const legGap = 13;
    const legMeasures = compassLegItems.map((it) => {
      const iconW = it.kind === "size" ? 13 : 11;
      return { it, iconW, totalW: iconW + 4 + U.approxTextWidth(it.label, legFs, false) };
    });
    const legRowW =
      legMeasures.reduce((acc, m) => acc + m.totalW, 0) + legGap * (legMeasures.length - 1);
    const legMidY = legendBarY + legendBarH / 2;

    svg.add(
      ctx.el("rect", {
        x: U.r2(leftX + 14),
        y: U.r2(legendBarY),
        width: U.r2(leftW - 28),
        height: legendBarH,
        rx: 5,
        fill: T.panelInset,
        stroke: T.border,
        "stroke-opacity": 0.7,
        "stroke-width": 0.8,
      })
    );

    let legCurX = leftX + (leftW - legRowW) / 2;
    legMeasures.forEach(({ it, iconW, totalW }) => {
      const iconCx = legCurX + iconW / 2;
      if (it.kind === "role") {
        svg.add(
          ...buildRoleMarker(ctx, iconCx, legMidY, 3.8, it.role, it.col, {
            alpha: 0.96,
            inactive: false,
            focused: false,
          })
        );
      } else {
        svg.add(
          ctx.el("circle", {
            cx: U.r2(iconCx),
            cy: U.r2(legMidY),
            r: 4.5,
            fill: T.hairline,
            "fill-opacity": 0.28,
            stroke: T.inkMuted,
            "stroke-width": 1.0,
          })
        );
      }
      svg.add(
        ctx.text(it.label, {
          x: U.r2(legCurX + iconW + 4),
          y: U.r2(legMidY),
          dy: "0.35em",
          className: "k-sans",
          "font-size": legFs,
          "font-weight": "500",
          fill: T.inkMuted,
        })
      );
      legCurX += totalW + legGap;
    });

    const sumCols = [
      {
        lbl: "CONTRARIAN POLE",
        val: U.trunc(triad.contrarian_agent || "None", 18),
        sub: contraDeg != null ? Math.round(contraDeg) + "° antipodal" : "—",
        col: T.rose,
      },
      {
        lbl: "ORTHOGONAL AGENT",
        val: U.trunc(triad.orthogonal_agent || "None", 18),
        sub: (isStatOrtho ? "Stat. significant · " : "Sub-threshold · ") + "Z=" + U.fmt(orthoZ, 2),
        col: isStatOrtho ? T.amber : T.inkMuted,
      },
      {
        lbl: "MED. LOCAL RESIDUAL",
        val: U.fmt(triad.med_local_residual, 3),
        sub: "Iso R = " + U.fmt(isoR, 3),
        col: T.cyan,
      },
    ];
    const sumCardW = (leftW - 28 - 16) / 3;
    sumCols.forEach((sc, idx) => {
      const sx = leftX + 14 + idx * (sumCardW + 8);
      svg.add(
        ctx.el("rect", {
          x: U.r2(sx),
          y: U.r2(sumY),
          width: U.r2(sumCardW),
          height: 58,
          rx: 6,
          fill: T.panelInset,
          stroke: T.border,
          "stroke-width": 0.9,
        }),
        ctx.text(sc.lbl, {
          x: U.r2(sx + 10),
          y: U.r2(sumY + 14),
          className: "k-mono",
          "font-size": 8.4,
          fill: T.inkDim,
        }),
        ctx.text(sc.val, {
          x: U.r2(sx + 10),
          y: U.r2(sumY + 32),
          className: "k-sans",
          "font-size": 11.5,
          "font-weight": "700",
          fill: sc.col,
        }),
        ctx.text(U.trunc(sc.sub, 30), {
          x: U.r2(sx + 10),
          y: U.r2(sumY + 48),
          className: "k-mono",
          "font-size": 8.8,
          fill: T.inkMuted,
        })
      );
    });

    const sortedByMode = agents
      .slice()
      .sort((a, b) => U.safeNum(b.signed_mode_loading, 0) - U.safeNum(a.signed_mode_loading, 0));

    let displayAgents = sortedByMode;
    let omittedCount = 0;
    if (sortedByMode.length > 14) {
      const keep = new Set();
      sortedByMode.forEach((a) => {
        const sid = Number(a.speaker_id);
        const rLow = String(a.role || "").toLowerCase();
        const isPinned =
          focusSet.has(sid) ||
          rLow.includes("contra") ||
          (triad.contrarian_agent && a.speaker === triad.contrarian_agent) ||
          (triad.orthogonal_agent && a.speaker === triad.orthogonal_agent);
        if (isPinned && keep.size < 14) keep.add(sid);
      });
      const half = Math.max(4, Math.floor((14 - keep.size) / 2));
      for (let i = 0; i < sortedByMode.length && keep.size < 14 && i < half + 3; i++) {
        keep.add(Number(sortedByMode[i].speaker_id));
      }
      for (let i = sortedByMode.length - 1; i >= 0 && keep.size < 14; i--) {
        keep.add(Number(sortedByMode[i].speaker_id));
      }
      displayAgents = sortedByMode.filter((a) => keep.has(Number(a.speaker_id)));
      omittedCount = Math.max(0, sortedByMode.length - displayAgents.length);
    }

    svg.add(
      U.drawPanel(ctx, rightX, topY, rightW, topPanelH, {
        title: "SUBDOMINANT EIGENMODE λ₂ TUG-OF-WAR",
        rightText: omittedCount > 0 ? "Top 14 · +" + omittedCount + " mid" : agents.length + " speakers",
        rightColor: T.cyan,
      })
    );

    const negTerms = Array.isArray(triad.mode_neg_terms) ? triad.mode_neg_terms.slice(0, 3).join(", ") : "Negative Pole";
    const posTerms = Array.isArray(triad.mode_pos_terms) ? triad.mode_pos_terms.slice(0, 3).join(", ") : "Positive Pole";

    const poleY = topY + 42;
    const poleHalfW = (rightW - 36) / 2;
    svg.add(
      ctx.el("rect", {
        x: U.r2(rightX + 14),
        y: U.r2(poleY),
        width: U.r2(poleHalfW),
        height: 36,
        rx: 5,
        fill: T.rose,
        "fill-opacity": 0.09,
        stroke: T.rose,
        "stroke-opacity": 0.35,
        "stroke-width": 0.9,
      }),
      ctx.text("− POLE", {
        x: U.r2(rightX + 22),
        y: U.r2(poleY + 13),
        className: "k-mono",
        "font-size": 8.5,
        "font-weight": "700",
        fill: T.rose,
      }),
      ctx.text(U.trunc(negTerms || "—", 28), {
        x: U.r2(rightX + 22),
        y: U.r2(poleY + 27),
        className: "k-sans",
        "font-size": 9.8,
        fill: T.ink,
      }),
      ctx.el("rect", {
        x: U.r2(rightX + 22 + poleHalfW),
        y: U.r2(poleY),
        width: U.r2(poleHalfW),
        height: 36,
        rx: 5,
        fill: T.cyan,
        "fill-opacity": 0.09,
        stroke: T.cyan,
        "stroke-opacity": 0.35,
        "stroke-width": 0.9,
      }),
      ctx.text("+ POLE", {
        x: U.r2(rightX + rightW - 22),
        y: U.r2(poleY + 13),
        "text-anchor": "end",
        className: "k-mono",
        "font-size": 8.5,
        "font-weight": "700",
        fill: T.cyan,
      }),
      ctx.text(U.trunc(posTerms || "—", 28), {
        x: U.r2(rightX + rightW - 22),
        y: U.r2(poleY + 27),
        "text-anchor": "end",
        className: "k-sans",
        "font-size": 9.8,
        fill: T.ink,
      })
    );

    const chartTop = poleY + 48;
    const chartBot = topY + topPanelH - 76;
    const chartH = Math.max(120, chartBot - chartTop);
    const nameColW = 120;
    const valColW = 82;
    const barLeft = rightX + 14 + nameColW;
    const barW = Math.max(120, rightW - 28 - nameColW - valColW);
    const xZero = barLeft + barW / 2;

    const maxAbsLoad = Math.max(
      0.05,
      ...displayAgents.map((a) => Math.abs(U.safeNum(a.signed_mode_loading, 0)))
    ) * 1.08;

    [-1, -0.5, 0, 0.5, 1].forEach((frac) => {
      const gx = xZero + frac * (barW / 2);
      svg.add(
        ctx.el("line", {
          x1: U.r2(gx),
          y1: U.r2(chartTop),
          x2: U.r2(gx),
          y2: U.r2(chartBot),
          stroke: frac === 0 ? T.hairline : T.grid,
          "stroke-opacity": frac === 0 ? 0.55 : 0.7,
          "stroke-width": frac === 0 ? 1.2 : 0.8,
          "stroke-dasharray": frac === 0 ? null : "2 3",
        }),
        ctx.text(frac === 0 ? "0" : U.fmt(frac * maxAbsLoad, 2), {
          x: U.r2(gx),
          y: U.r2(chartBot + 14),
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 8.5,
          fill: T.inkDim,
        })
      );
    });

    const rowH = chartH / Math.max(1, displayAgents.length);
    const barThick = Math.min(20, Math.max(8, rowH * 0.56));

    displayAgents.forEach((a, idx) => {
      const sid = Number(a.speaker_id);
      const val = U.safeNum(a.signed_mode_loading, 0);
      const focused = focusSet.has(sid);
      const dimmed = focusSet.size > 0 && !focused;
      const ry = chartTop + idx * rowH + rowH / 2;
      const frac = U.clamp(Math.abs(val) / maxAbsLoad, 0, 1);
      const bw = Math.max(2, frac * (barW / 2));
      const bx = val >= 0 ? xZero : xZero - bw;
      const barCol = val >= 0 ? T.cyan : T.rose;
      const spCol = a.color || T.palette[idx % T.palette.length];
      const roleLow = String(a.role || "").toLowerCase();
      const isContrarian =
        roleLow.includes("contra") ||
        (triad.contrarian_agent && a.speaker === triad.contrarian_agent);
      const degVal =
        a.theta_deg != null && Number.isFinite(Number(a.theta_deg))
          ? Math.round(Number(a.theta_deg))
          : a.theta_rad != null && Number.isFinite(Number(a.theta_rad))
            ? Math.round((Number(a.theta_rad) * 180) / Math.PI)
            : 180;
      const valText =
        (val >= 0 ? "+" : "") + U.fmt(val, 2) + (isContrarian ? " [" + degVal + "°]" : "");
      const clickAttrs =
        typeof st.onFocusSpeaker === "function"
          ? {
              className: "k-hit",
              onClick: (e) => st.onFocusSpeaker(sid, !!(e && e.shiftKey)),
            }
          : {};

      const rowKids = [];
      if (focused) {
        rowKids.push(
          ctx.el("rect", {
            x: U.r2(rightX + 10),
            y: U.r2(ry - rowH * 0.44),
            width: U.r2(rightW - 20),
            height: U.r2(rowH * 0.88),
            rx: 4,
            fill: spCol,
            "fill-opacity": 0.12,
            stroke: spCol,
            "stroke-opacity": 0.45,
            "stroke-width": 0.9,
          })
        );
      }
      rowKids.push(
        ctx.el("circle", {
          cx: U.r2(rightX + 20),
          cy: U.r2(ry),
          r: focused ? 4 : 3.2,
          fill: isContrarian ? T.rose : spCol,
        }),
        ctx.text(U.speakerName(a, 14), {
          x: U.r2(rightX + 30),
          y: U.r2(ry),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 10,
          "font-weight": focused || isContrarian ? "700" : "500",
          fill: isContrarian ? T.rose : focused ? T.inkStrong : T.ink,
        }),
        ctx.el("rect", {
          x: U.r2(bx),
          y: U.r2(ry - barThick / 2),
          width: U.r2(bw),
          height: U.r2(barThick),
          rx: 3,
          fill: barCol,
          "fill-opacity": focused || isContrarian ? 0.94 : 0.76,
          stroke: focused ? T.inkStrong : isContrarian ? T.rose : null,
          "stroke-width": focused ? 1 : isContrarian ? 0.9 : null,
        }),
        ctx.text(valText, {
          x: U.r2(rightX + rightW - 14),
          y: U.r2(ry),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 9.2,
          "font-weight": isContrarian ? "700" : "500",
          fill: isContrarian ? T.rose : val >= 0 ? T.cyan : T.rose,
        })
      );

      svg.add(
        ctx.el("g", Object.assign({ opacity: dimmed ? 0.25 : 1 }, clickAttrs), rowKids)
      );
    });

    const footY = topY + topPanelH - 48;
    const pills = [
      { label: "|λ₂|", value: U.fmt(lam2, 3), color: T.cyan },
      { label: "MAD Z", value: U.fmt(orthoZ, 2), color: isStatOrtho ? T.amber : T.inkMuted },
      {
        label: "T_cert",
        value: isUncert ? "Uncertified" : U.fmt(tCert, 0) + " turns",
        color: isUncert ? T.rose : T.violet,
      },
    ];
    const pillW = (rightW - 28 - 16) / 3;
    pills.forEach((p, idx) => {
      const px = rightX + 14 + idx * (pillW + 8);
      svg.add(
        ctx.el("rect", {
          x: U.r2(px),
          y: U.r2(footY),
          width: U.r2(pillW),
          height: 36,
          rx: 6,
          fill: T.panelInset,
          stroke: p.color,
          "stroke-opacity": 0.35,
          "stroke-width": 0.9,
        }),
        ctx.text(p.label, {
          x: U.r2(px + 10),
          y: U.r2(footY + 12),
          className: "k-mono",
          "font-size": 8.4,
          fill: T.inkDim,
        }),
        ctx.text(p.value, {
          x: U.r2(px + 10),
          y: U.r2(footY + 27),
          className: "k-mono",
          "font-size": 11,
          "font-weight": "700",
          fill: p.color,
        })
      );
    });

    if (isDossier) {
      const stripY = topY + topPanelH + stripGap;
      const stripH = bodyH - topPanelH - stripGap;
      drawEvolutionStrip(
        ctx,
        svg,
        padX,
        stripY,
        width - padX * 2,
        stripH,
        triad,
        agents,
        focusSet,
        st.onFocusSpeaker
      );
    }

    return svg;
  }

  return { render };
});
