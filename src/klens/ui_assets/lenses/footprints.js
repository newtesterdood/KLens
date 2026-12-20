(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.footprints = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
  const T = Svg.THEME;
  const U = Svg.util;

  function shortRoleLabel(role) {
    const raw = String(role || "Active").trim();
    const low = raw.toLowerCase();
    if (low.includes("contra")) return "Contrarian";
    if (low.includes("ortho")) return "Orthogonal";
    if (low.includes("refram")) return "Reframer";
    if (low.includes("wedge")) return "Wedge";
    if (low.includes("procedur")) return "Procedural";
    if (low.includes("outlier")) return "Outlier";
    if (low.includes("shadow")) return "Shadow";
    if (low.includes("bridge")) return "Bridge";
    if (low.includes("anchor")) return "Anchor";
    if (low.includes("orbit")) return "Orbiter";
    if (low.includes("consens") || low.includes("align")) return "Consensus";
    return U.trunc(raw, 12);
  }

  function roleColor(role) {
    const r = String(role || "").toLowerCase();
    if (r.includes("contra")) return T.rose;
    if (r.includes("ortho") || r.includes("refram") || r.includes("outlier")) return T.amber;
    if (r.includes("bridge") || r.includes("wedge") || r.includes("shadow")) return T.violet;
    if (r.includes("align") || r.includes("consens")) return T.emerald;
    return T.cyan;
  }

  function adaptColor(hex, fallback) {
    const raw = typeof hex === "string" && hex.startsWith("#") ? hex : fallback || T.cyan;
    if (T.name !== "paper") return raw;
    const rgb = U.hexToRgb(raw);
    const lum = (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255;
    if (lum > 0.48) {
      const amt = U.clamp((lum - 0.35) * 0.85, 0.22, 0.46);
      return U.blendHex(raw, T.inkStrong, amt);
    }
    return raw;
  }

  function adaptTextColor(hex, fallback) {
    const raw = typeof hex === "string" && hex.startsWith("#") ? hex : fallback || T.ink;
    if (T.name !== "paper") return raw;
    const rgb = U.hexToRgb(raw);
    const lum = (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255;
    if (lum > 0.4) {
      const amt = U.clamp((lum - 0.26) * 0.9, 0.24, 0.54);
      return U.blendHex(raw, T.inkStrong, amt);
    }
    return raw;
  }

  function signedFmt(val, digits) {
    const d = digits == null ? 2 : digits;
    const n = Number(val);
    if (!Number.isFinite(n)) return null;
    const eps = 0.5 * Math.pow(10, -d);
    const clean = Math.abs(n) < eps ? 0 : n;
    return (clean >= 0 ? "+" : "") + clean.toFixed(d);
  }

  function fmtFixed(val, digits) {
    const d = digits == null ? 2 : digits;
    const n = Number(val);
    if (!Number.isFinite(n)) return "—";
    const eps = 0.5 * Math.pow(10, -d);
    const clean = Math.abs(n) < eps ? 0 : n;
    return clean.toFixed(d);
  }

  function primaryTerm(basin, maxChars) {
    const limit = maxChars || 11;
    let raw = "";
    if (basin && Array.isArray(basin.terms) && basin.terms.length) {
      raw = String(basin.terms[0] || "").trim();
    }
    if (!raw && basin && basin.label) {
      raw = String(basin.label).split(/[·/|,;]/)[0].trim();
    }
    if (!raw) return "";
    const titled = raw.charAt(0).toUpperCase() + raw.slice(1);
    return U.trunc(titled, limit);
  }

  function normWeights(arr, k) {
    const out = new Array(k).fill(0);
    if (!Array.isArray(arr) || !arr.length) return out;
    let maxV = 0;
    for (let i = 0; i < k; i++) {
      const v = Math.max(0, U.safeNum(arr[i], 0));
      out[i] = v;
      if (v > maxV) maxV = v;
    }
    if (maxV > 1.01) {
      for (let i = 0; i < k; i++) out[i] /= maxV;
    }
    return out;
  }

  function computeHerfindahl(weights) {
    let sum = 0;
    let sq = 0;
    for (let i = 0; i < weights.length; i++) {
      const v = Math.max(0, U.safeNum(weights[i], 0));
      sum += v;
    }
    if (sum <= 1e-12) return 0;
    for (let i = 0; i < weights.length; i++) {
      const p = Math.max(0, U.safeNum(weights[i], 0)) / sum;
      sq += p * p;
    }
    return U.clamp(sq, 0, 1);
  }

  function computeEntropy(weights) {
    const k = weights.length;
    if (k <= 1) return 0;
    let sum = 0;
    for (let i = 0; i < k; i++) sum += Math.max(0, U.safeNum(weights[i], 0));
    if (sum <= 1e-12) return 0;
    let h = 0;
    for (let i = 0; i < k; i++) {
      const p = Math.max(0, U.safeNum(weights[i], 0)) / sum;
      if (p > 1e-12) h -= p * Math.log(p);
    }
    return U.clamp(h / Math.log(k), 0, 1);
  }

  function computeDriftTV(cur, r1) {
    let d = 0;
    for (let i = 0; i < cur.length; i++) {
      d += Math.abs(U.safeNum(cur[i], 0) - U.safeNum(r1[i], 0));
    }
    return d * 0.5;
  }

  function fitSpeakerLabel(fullName, shortName, availW, fontSize) {
    const full = String(fullName || "").trim();
    const short = String(shortName || "").trim();
    if (full && U.approxTextWidth(full, fontSize, false) <= availW) return full;
    if (short && U.approxTextWidth(short, fontSize, false) <= availW) return short;
    const base = short || full || "Speaker";
    const maxChars = Math.max(6, Math.floor(availW / (fontSize * 0.58)));
    return U.trunc(base, maxChars);
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const width = U.safeNum(cfg.width, 1200);
    const height = U.safeNum(cfg.height, 760);
    const isDossier = cfg.density === "dossier" || height >= 880;
    const isPaper = T.name === "paper";
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height);

    const meta = (bundle && bundle.meta) || {};
    const fp = (bundle && bundle.lenses && bundle.lenses.footprints) || {};
    const basins =
      Array.isArray(fp.basins) && fp.basins.length
        ? fp.basins
        : Array.isArray(bundle && bundle.basins)
          ? bundle.basins
          : [];
    const fpSpeakers = Array.isArray(fp.speakers) ? fp.speakers : [];
    const metaSpeakers = Array.isArray(bundle && bundle.speakers) ? bundle.speakers : [];

    const apiMap = new Map();
    metaSpeakers.forEach((s, i) => {
      apiMap.set(Number(s.id), {
        api_score: U.safeNum(s.api_score, 0),
        role: s.triad_role || s.base_triad_role || "",
        color: U.speakerColor(s, i),
      });
    });

    const overlapRank = new Map();
    if (Array.isArray(fp.overlap_order)) {
      fp.overlap_order.forEach((id, i) => {
        const num = Number(id);
        if (Number.isFinite(num) && !overlapRank.has(num)) overlapRank.set(num, i);
      });
    }
    const hasOverlapOrder = overlapRank.size > 0;

    const focusSet = U.normalizeFocus(st.focus);
    const basinFocus = st.basinFocus != null ? st.basinFocus : null;
    const time = U.resolveTime(bundle, st);
    const rounds = Array.isArray(bundle && bundle.rounds) ? bundle.rounds : [];
    const rawRoundId = rounds[time.nowIdx] && rounds[time.nowIdx].round_id;
    const curLabel = rawRoundId != null ? "R" + rawRoundId : "R" + (time.nowIdx + 1);
    const isFinalRound = time.nRounds <= 1 || time.nowIdx >= time.nRounds - 1;

    const enriched = fpSpeakers.map((sp, idx) => {
      const sid = Number(sp.speaker_id);
      const m = apiMap.get(sid) || {};
      const byRound = Array.isArray(sp.by_round_weights) ? sp.by_round_weights : [];
      const curW =
        byRound.length && byRound[time.nowIdx]
          ? byRound[time.nowIdx]
          : sp.final_weights || sp.r1_weights || [];
      const r1W = sp.r1_weights || (byRound.length ? byRound[0] : curW);
      const rawColor = sp.color || m.color || T.palette[idx % T.palette.length];
      return {
        sid,
        fullName: String(sp.name || sp.speaker || sp.short_name || "Speaker").trim(),
        shortName: U.speakerName(sp, 20),
        color: adaptColor(rawColor, T.palette[idx % T.palette.length]),
        role: sp.role || m.role || "Active",
        isOrthogonal: Boolean(sp.is_orthogonal),
        turns: U.safeNum(sp.turns_spoken, 0),
        apiScore: U.safeNum(m.api_score, 0),
        focused: focusSet.has(sid),
        overlapPos: overlapRank.has(sid) ? overlapRank.get(sid) : 1e6 + idx,
        rawSharpness: Number.isFinite(Number(sp.sharpness)) ? Number(sp.sharpness) : null,
        rawEntropy: Number.isFinite(Number(sp.entropy)) ? Number(sp.entropy) : null,
        rawDrift: Number.isFinite(Number(sp.drift_l1)) ? Number(sp.drift_l1) : null,
        dominantBasinId: Number.isFinite(Number(sp.dominant_basin_id))
          ? Number(sp.dominant_basin_id)
          : null,
        r1W,
        curW,
      };
    });

    const maxCards = 12;
    let selected = enriched.slice();
    if (selected.length > maxCards) {
      selected.sort((a, b) => {
        if (a.focused !== b.focused) return a.focused ? -1 : 1;
        if (a.isOrthogonal !== b.isOrthogonal) return a.isOrthogonal ? -1 : 1;
        if (b.turns !== a.turns) return b.turns - a.turns;
        if (b.apiScore !== a.apiScore) return b.apiScore - a.apiScore;
        return a.overlapPos - b.overlapPos;
      });
      selected = selected.slice(0, maxCards);
    }

    const useOverlapOrdering = hasOverlapOrder && (isDossier || focusSet.size === 0);
    selected.sort((a, b) => {
      if (a.focused !== b.focused) return a.focused ? -1 : 1;
      if (useOverlapOrdering) return a.overlapPos - b.overlapPos;
      if (b.apiScore !== a.apiScore) return b.apiScore - a.apiScore;
      return b.turns - a.turns;
    });

    const shown = selected;
    const quietCount = Math.max(0, enriched.length - shown.length);

    const headerBadges = [
      { label: "BASINS", value: String(basins.length), color: T.cyan },
      { label: "ROUND", value: curLabel, color: T.emerald },
      { label: "SHOWN", value: shown.length + "/" + enriched.length, color: T.violet },
    ];
    if (quietCount > 0) {
      headerBadges.push({ label: "", value: "+" + quietCount + " more", color: T.amber });
    }

    const disputeAxis =
      meta.center_of_disagreement && String(meta.center_of_disagreement).trim()
        ? String(meta.center_of_disagreement).trim()
        : "";
    const orderPhrase = useOverlapOrdering
      ? "Ordered by Positional Overlap"
      : "Ranked by Focus & Activity";
    const subTail = "Dashed = R1 Start · Filled = " + curLabel + " Position · " + orderPhrase;
    const maxSubBudget = quietCount > 0 ? 116 : 132;
    let subtitle = subTail;
    if (disputeAxis) {
      const leadBudget = Math.max(18, maxSubBudget - subTail.length - 17);
      subtitle = "Dispute Axis: " + U.trunc(disputeAxis, leadBudget) + " · " + subTail;
    } else if (meta.title) {
      const leadBudget = Math.max(18, maxSubBudget - subTail.length - 3);
      subtitle = U.trunc(String(meta.title).trim(), leadBudget) + " · " + subTail;
    }

    svg.add(
      U.drawHeader(
        ctx,
        width,
        "Concept Constellation Footprints",
        subtitle,
        headerBadges
      )
    );

    if (!shown.length || basins.length < 2) {
      svg.add(
        U.drawEmptyState(
          ctx,
          24,
          78,
          width - 48,
          height - 102,
          "Insufficient basin affinity data to render concept footprints"
        )
      );
      return svg;
    }

    const padX = 24;
    const legendY = 70;
    const legendH = isDossier ? 44 : 38;
    const legendW = width - padX * 2;
    svg.add(
      ctx.el("rect", {
        x: padX,
        y: legendY,
        width: legendW,
        height: legendH,
        rx: 7,
        fill: T.panel,
        stroke: T.border,
        "stroke-width": 1,
      })
    );

    const keyW = 200;
    const keyDivX = padX + legendW - keyW - 8;
    const basinAreaX = padX + 8;
    const basinAreaW = Math.max(200, keyDivX - 8 - basinAreaX);
    const k = basins.length;
    const pillGap = 7;
    const pillW = (basinAreaW - pillGap * (k - 1)) / k;
    const pillH = legendH - 10;
    const pillY = legendY + 5;

    const basinMeta = basins.map((b, bi) => {
      const rawCol = b.color || T.palette[bi % T.palette.length];
      const strokeCol = adaptColor(rawCol, T.palette[bi % T.palette.length]);
      const textCol = adaptTextColor(rawCol, T.inkStrong);
      const zStr = signedFmt(b.pc3_elevation, 2);
      const fidNum = Number(b.in_plane_fidelity);
      const fidPct = Number.isFinite(fidNum) ? Math.round(U.clamp(fidNum, 0, 1) * 100) : null;
      return {
        id: b.id != null ? b.id : bi,
        idx: bi,
        code: "B" + (bi + 1),
        label: String(b.label || "Basin " + (bi + 1)),
        term: primaryTerm(b, isDossier ? 11 : 10),
        strokeCol,
        textCol,
        zStr,
        fidPct,
      };
    });

    basinMeta.forEach((bm, bi) => {
      const px = basinAreaX + bi * (pillW + pillGap);
      const isBFoc = basinFocus != null && basinFocus === bm.id;
      const clickAttrs =
        typeof st.onFocusBasin === "function"
          ? { className: "k-hit", onClick: () => st.onFocusBasin(bm.id) }
          : {};

      const metaBits = [];
      if (bm.zStr != null) metaBits.push("z=" + bm.zStr);
      if (bm.fidPct != null) metaBits.push("η=" + bm.fidPct + "%");
      const metaLine = metaBits.join(" · ");

      const lblFs = isDossier ? 9.8 : 9.1;
      const subFs = isDossier ? 8.6 : 8.0;
      const availTextW = Math.max(40, pillW - 24);
      const codeW = Math.ceil(U.approxTextWidth(bm.code, lblFs, false)) + 5;
      const maxLblChars = Math.max(6, Math.floor((availTextW - codeW) / (lblFs * 0.57)));
      const labelShown = U.trunc(bm.label, maxLblChars);
      const line1Y = metaLine ? pillY + (isDossier ? 11.5 : 9.5) : pillY + pillH / 2;
      const line2Y = pillY + (isDossier ? 24.5 : 20.5);

      const pillChildren = [
        ctx.el("rect", {
          x: U.r2(px),
          y: U.r2(pillY),
          width: U.r2(pillW),
          height: U.r2(pillH),
          rx: 5,
          fill: bm.strokeCol,
          "fill-opacity": isBFoc ? 0.2 : isPaper ? 0.06 : 0.09,
          stroke: bm.strokeCol,
          "stroke-opacity": isBFoc ? 0.95 : 0.36,
          "stroke-width": isBFoc ? 1.5 : 0.9,
        }),
        ctx.el("circle", {
          cx: U.r2(px + 10),
          cy: U.r2(pillY + pillH / 2),
          r: 3.6,
          fill: bm.strokeCol,
        }),
        ctx.text(bm.code, {
          x: U.r2(px + 19),
          y: U.r2(line1Y),
          dy: "0.35em",
          className: "k-sans",
          "font-size": lblFs,
          "font-weight": "700",
          fill: bm.textCol,
        }),
        ctx.text(labelShown, {
          x: U.r2(px + 19 + codeW),
          y: U.r2(line1Y),
          dy: "0.35em",
          className: "k-sans",
          "font-size": lblFs,
          "font-weight": isBFoc ? "700" : "600",
          fill: isBFoc ? bm.textCol : T.inkStrong,
        }),
      ];

      if (metaLine) {
        pillChildren.push(
          ctx.text(metaLine, {
            x: U.r2(px + 19),
            y: U.r2(line2Y),
            dy: "0.35em",
            className: "k-mono",
            "font-size": subFs,
            fill: T.inkMuted,
          })
        );
      }

      svg.add(ctx.el("g", clickAttrs, pillChildren));
    });

    const keyX = keyDivX + 10;
    const keyRow1Y = legendY + (isDossier ? 14.5 : 12.5);
    const keyRow2Y = legendY + (isDossier ? 30.5 : 26.5);
    const keyFs = isDossier ? 9 : 8.4;

    svg.add(
      ctx.el("line", {
        x1: U.r2(keyDivX),
        y1: U.r2(legendY + 7),
        x2: U.r2(keyDivX),
        y2: U.r2(legendY + legendH - 7),
        stroke: T.hairline,
        "stroke-opacity": 0.25,
        "stroke-width": 1,
      }),
      ctx.el("line", {
        x1: U.r2(keyX),
        y1: U.r2(keyRow1Y),
        x2: U.r2(keyX + 18),
        y2: U.r2(keyRow1Y),
        stroke: T.inkMuted,
        "stroke-width": 1.6,
        "stroke-dasharray": "4 2.5",
      }),
      ctx.text("R1 start", {
        x: U.r2(keyX + 23),
        y: U.r2(keyRow1Y),
        dy: "0.35em",
        className: "k-mono",
        "font-size": keyFs,
        fill: T.inkMuted,
      }),
      ctx.el("rect", {
        x: U.r2(keyX + 92),
        y: U.r2(keyRow1Y - 4.5),
        width: 13,
        height: 9,
        rx: 2,
        fill: T.cyan,
        "fill-opacity": 0.28,
        stroke: T.cyan,
        "stroke-width": 1.4,
      }),
      ctx.text(curLabel + " now", {
        x: U.r2(keyX + 110),
        y: U.r2(keyRow1Y),
        dy: "0.35em",
        className: "k-mono",
        "font-size": keyFs,
        fill: T.ink,
      }),
      ctx.el("circle", {
        cx: U.r2(keyX + 9),
        cy: U.r2(keyRow2Y),
        r: 4.2,
        fill: T.rose,
        "fill-opacity": 0.14,
        stroke: T.rose,
        "stroke-width": 1.8,
      }),
      ctx.text("Orthogonal (crimson)", {
        x: U.r2(keyX + 23),
        y: U.r2(keyRow2Y),
        dy: "0.35em",
        className: "k-mono",
        "font-size": keyFs - 0.3,
        "font-weight": "600",
        fill: T.rose,
      })
    );

    const gridTop = legendY + legendH + (isDossier ? 12 : 10);
    const gridBotPad = isDossier ? 18 : 16;
    const gridH = height - gridTop - gridBotPad;
    const gridW = legendW;
    const n = shown.length;
    const cols = n <= 3 ? n : n <= 4 ? 2 : n <= 9 ? 3 : 4;
    const rows = Math.ceil(n / cols);
    const gapX = 12;
    const gapY = isDossier ? 12 : 10;
    const cardW = (gridW - gapX * (cols - 1)) / cols;
    const cardH = (gridH - gapY * (rows - 1)) / rows;

    const angles = [];
    for (let i = 0; i < k; i++) {
      angles.push(-Math.PI / 2 + (i * Math.PI * 2) / k);
    }

    const cardHeaderH = isDossier ? 44 : 38;
    const cardFooterH = isDossier ? 22 : 19;
    const radarPadX = 10;
    const lblFs1 = isDossier ? (cols <= 3 ? 9.8 : 9.2) : cols <= 3 ? 8.9 : 8.4;
    const lblFs2 = isDossier ? (cols <= 3 ? 8.8 : 8.3) : cols <= 3 ? 8.0 : 7.5;
    const gapV = isDossier ? 6 : 5;
    const gapH = isDossier ? 7 : 6;
    const hasAnyZ = basinMeta.some((bm) => bm.zStr != null);
    const lineGap = isDossier ? 2.5 : 2;
    const lblBlockH = hasAnyZ ? lblFs1 + lblFs2 + lineGap + 2 : lblFs1 + 2;

    const radarAvailH = Math.max(60, cardH - cardHeaderH - cardFooterH);
    const halfCardInnerW = cardW / 2 - radarPadX;

    let topExtra = 6;
    let botExtra = 6;
    for (let i = 0; i < k; i++) {
      const sa = Math.sin(angles[i]);
      const ca = Math.cos(angles[i]);
      if (Math.abs(ca) < 0.25 && sa < 0) {
        topExtra = Math.max(topExtra, gapV + lblBlockH + 3);
      } else if (Math.abs(ca) < 0.25 && sa > 0) {
        botExtra = Math.max(botExtra, gapV + lblBlockH + 3);
      } else if (sa < -0.5) {
        topExtra = Math.max(topExtra, lblBlockH * 0.5 + 6);
      } else if (sa > 0.5) {
        botExtra = Math.max(botExtra, lblBlockH * 0.5 + 6);
      }
    }

    const maxRv = Math.max(22, (radarAvailH - topExtra - botExtra) / 2);
    const vertexSpec = basinMeta.map((bm, i) => {
      const a = angles[i];
      const ca = Math.cos(a);
      const sa = Math.sin(a);
      const line1Full = bm.term ? bm.code + " " + bm.term : bm.code;
      const line2 = bm.zStr != null ? "(z=" + bm.zStr + ")" : "";
      const w1 = U.approxTextWidth(line1Full, lblFs1, false) + 6;
      const w2 = line2 ? U.approxTextWidth(line2, lblFs2, true) + 3 : 0;
      const lw = Math.max(w1, w2);
      return { bm, a, ca, sa, line1Full, line2, lw };
    });

    let maxRh = halfCardInnerW - 10;
    vertexSpec.forEach((vs) => {
      const absCa = Math.abs(vs.ca);
      if (absCa >= 0.25) {
        const allow = (halfCardInnerW - vs.lw - gapH) / absCa;
        if (allow < maxRh) maxRh = allow;
      }
    });

    const minR = isDossier ? 34 : 26;
    const maxR = Math.max(minR, Math.min(maxRv, Math.max(minR, maxRh)));

    shown.forEach((sp, idx) => {
      const r = Math.floor(idx / cols);
      const c = idx % cols;
      const cxCard = padX + c * (cardW + gapX);
      const cyCard = gridTop + r * (cardH + gapY);
      const dimmed = focusSet.size > 0 && !sp.focused;

      const r1 = normWeights(sp.r1W, k);
      const cur = normWeights(sp.curW, k);

      let domIdx = 0;
      let maxCur = -1;
      for (let i = 0; i < k; i++) {
        if (cur[i] > maxCur) {
          maxCur = cur[i];
          domIdx = i;
        }
      }
      if (maxCur <= 1e-9 && sp.dominantBasinId != null && sp.dominantBasinId >= 0 && sp.dominantBasinId < k) {
        domIdx = sp.dominantBasinId;
      }

      const sharpnessVal = isFinalRound
        ? sp.rawSharpness != null
          ? sp.rawSharpness
          : sp.rawEntropy != null
            ? U.clamp(1 - sp.rawEntropy, 0, 1)
            : computeHerfindahl(cur)
        : computeHerfindahl(cur);
      const driftVal = isFinalRound
        ? sp.rawDrift != null
          ? sp.rawDrift
          : computeDriftTV(cur, r1)
        : computeDriftTV(cur, r1);
      const entropyVal = isFinalRound
        ? sp.rawEntropy != null
          ? sp.rawEntropy
          : computeEntropy(cur)
        : computeEntropy(cur);

      const accentCol = sp.isOrthogonal ? T.rose : sp.color;
      const clickAttrs =
        typeof st.onFocusSpeaker === "function"
          ? {
              className: "k-hit",
              onClick: (e) => st.onFocusSpeaker(sp.sid, !!(e && e.shiftKey)),
            }
          : {};

      const cardChildren = [
        ctx.el("rect", {
          x: U.r2(cxCard),
          y: U.r2(cyCard),
          width: U.r2(cardW),
          height: U.r2(cardH),
          rx: 8,
          fill: T.panel,
          stroke: sp.focused ? accentCol : sp.isOrthogonal ? T.rose : T.border,
          "stroke-opacity": sp.focused ? 1 : sp.isOrthogonal ? 0.65 : 1,
          "stroke-width": sp.focused ? 2.1 : sp.isOrthogonal ? 1.5 : 1,
        }),
      ];

      if (sp.isOrthogonal) {
        cardChildren.push(
          ctx.el("rect", {
            x: U.r2(cxCard + 1),
            y: U.r2(cyCard + 1),
            width: U.r2(cardW - 2),
            height: U.r2(cardHeaderH - 1),
            rx: 7,
            fill: T.rose,
            "fill-opacity": isPaper ? 0.045 : 0.09,
          })
        );
      }

      if (sp.focused || sp.isOrthogonal) {
        cardChildren.push(
          ctx.el("rect", {
            x: U.r2(cxCard + 1),
            y: U.r2(cyCard + 1),
            width: U.r2(cardW - 2),
            height: sp.focused ? 3 : 2.5,
            rx: 1.5,
            fill: accentCol,
            "fill-opacity": sp.focused ? 1 : 0.85,
          })
        );
      }

      const roleShort = sp.isOrthogonal ? "ORTHOGONAL" : shortRoleLabel(sp.role);
      const roleCol = sp.isOrthogonal ? T.rose : roleColor(sp.role);
      const roleFs = sp.isOrthogonal ? (isDossier ? 8.2 : 7.6) : isDossier ? 8.5 : 8.0;
      const rolePillW = Math.ceil(
        U.approxTextWidth(roleShort, roleFs, false) + (sp.isOrthogonal ? 14 : 12)
      );
      const rolePillH = isDossier ? 17 : 15.5;
      const nameFs = isDossier ? 11.4 : 10.6;
      const nameAvailW = Math.max(52, cardW - rolePillW - 38);
      const displayName = fitSpeakerLabel(sp.fullName, sp.shortName, nameAvailW, nameFs);

      const headerLine1Y = cyCard + (isDossier ? 15.5 : 13.5);
      const headerLine2Y = cyCard + (isDossier ? 32.5 : 28.5);
      const rolePillY = headerLine1Y - rolePillH / 2;

      cardChildren.push(
        ctx.el("circle", {
          cx: U.r2(cxCard + 13),
          cy: U.r2(headerLine1Y),
          r: 4,
          fill: accentCol,
        }),
        ctx.text(displayName, {
          x: U.r2(cxCard + 22),
          y: U.r2(headerLine1Y),
          dy: "0.35em",
          className: "k-sans",
          "font-size": nameFs,
          "font-weight": "700",
          fill: sp.isOrthogonal ? T.rose : T.inkStrong,
        }),
        ctx.el("rect", {
          x: U.r2(cxCard + cardW - rolePillW - 9),
          y: U.r2(rolePillY),
          width: U.r2(rolePillW),
          height: U.r2(rolePillH),
          rx: U.r2(rolePillH / 2),
          fill: roleCol,
          "fill-opacity": sp.isOrthogonal ? (isPaper ? 0.14 : 0.22) : 0.12,
          stroke: roleCol,
          "stroke-opacity": sp.isOrthogonal ? 0.8 : 0.45,
          "stroke-width": sp.isOrthogonal ? 1.1 : 0.8,
        }),
        ctx.text(roleShort, {
          x: U.r2(cxCard + cardW - rolePillW / 2 - 9),
          y: U.r2(headerLine1Y),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": roleFs,
          "font-weight": sp.isOrthogonal ? "700" : "600",
          "letter-spacing": sp.isOrthogonal ? "0.03em" : null,
          fill: roleCol,
        }),
        ctx.text("H=" + fmtFixed(sharpnessVal, 2) + " · Δ=" + fmtFixed(driftVal, 2), {
          x: U.r2(cxCard + 22),
          y: U.r2(headerLine2Y),
          dy: "0.35em",
          className: "k-mono",
          "font-size": isDossier ? 9.4 : 8.6,
          "font-weight": "600",
          fill: T.inkMuted,
        })
      );

      if (sp.isOrthogonal) {
        const subRole = shortRoleLabel(sp.role);
        if (subRole && subRole !== "Orthogonal") {
          cardChildren.push(
            ctx.text(subRole, {
              x: U.r2(cxCard + cardW - 10),
              y: U.r2(headerLine2Y),
              dy: "0.35em",
              "text-anchor": "end",
              className: "k-sans",
              "font-size": isDossier ? 8.4 : 7.8,
              fill: T.inkDim,
            })
          );
        }
      }

      cardChildren.push(
        ctx.el("line", {
          x1: U.r2(cxCard + 9),
          y1: U.r2(cyCard + cardHeaderH),
          x2: U.r2(cxCard + cardW - 9),
          y2: U.r2(cyCard + cardHeaderH),
          stroke: sp.isOrthogonal ? T.rose : T.hairline,
          "stroke-opacity": sp.isOrthogonal ? 0.25 : 0.16,
          "stroke-width": 0.8,
        })
      );

      const radarTop = cyCard + cardHeaderH;
      const radarBot = cyCard + cardH - cardFooterH;
      const radarH = Math.max(40, radarBot - radarTop);
      const rCx = cxCard + cardW / 2;
      const rCy = radarTop + (radarH + topExtra - botExtra) / 2;

      cardChildren.push(
        ctx.el("circle", {
          cx: U.r2(rCx),
          cy: U.r2(rCy),
          r: U.r2(maxR),
          fill: T.panelInset,
          "fill-opacity": isPaper ? 0.72 : 0.55,
          stroke: "none",
        })
      );

      [0.33, 0.67, 1.0].forEach((lvl, li) => {
        const isOuter = li === 2;
        cardChildren.push(
          ctx.el("circle", {
            cx: U.r2(rCx),
            cy: U.r2(rCy),
            r: U.r2(maxR * lvl),
            fill: "none",
            stroke: isOuter ? (sp.isOrthogonal ? T.rose : T.borderStrong) : T.hairline,
            "stroke-opacity": isOuter
              ? sp.isOrthogonal
                ? 0.95
                : isPaper
                  ? 0.55
                  : 0.56
              : isPaper
                ? 0.34
                : 0.26,
            "stroke-width": isOuter ? (sp.isOrthogonal ? 2.2 : 1.15) : 0.75,
            "stroke-dasharray": isOuter ? null : "2.5 2.5",
          })
        );
      });

      for (let i = 0; i < k; i++) {
        const vs = vertexSpec[i];
        const bm = vs.bm;
        const isBFoc = basinFocus != null && basinFocus === bm.id;
        const vx = rCx + vs.ca * maxR;
        const vy = rCy + vs.sa * maxR;

        cardChildren.push(
          ctx.el("line", {
            x1: U.r2(rCx),
            y1: U.r2(rCy),
            x2: U.r2(vx),
            y2: U.r2(vy),
            stroke: isBFoc ? bm.strokeCol : T.hairline,
            "stroke-opacity": isBFoc ? 0.85 : isPaper ? 0.34 : 0.22,
            "stroke-width": isBFoc ? 1.5 : 0.85,
          }),
          ctx.el("circle", {
            cx: U.r2(vx),
            cy: U.r2(vy),
            r: isBFoc ? 3.2 : 2.3,
            fill: bm.strokeCol,
            "fill-opacity": isBFoc ? 1 : 0.85,
          })
        );

        let anchor = "middle";
        let lx = rCx;
        let y1 = rCy;
        let y2 = rCy;
        let maxSideW = cardW - 14;

        if (Math.abs(vs.ca) < 0.25 && vs.sa < 0) {
          anchor = "middle";
          lx = rCx;
          if (vs.line2) {
            y2 = rCy - maxR - gapV - lblFs2 * 0.35;
            y1 = y2 - lblFs2 - lineGap;
          } else {
            y1 = rCy - maxR - gapV - lblFs1 * 0.35;
          }
        } else if (Math.abs(vs.ca) < 0.25 && vs.sa > 0) {
          anchor = "middle";
          lx = rCx;
          y1 = rCy + maxR + gapV + lblFs1 * 0.55;
          y2 = y1 + lblFs1 + lineGap;
        } else if (vs.ca > 0) {
          anchor = "start";
          lx = rCx + vs.ca * maxR + gapH;
          maxSideW = Math.max(24, cxCard + cardW - 6 - lx);
          const midY = U.clamp(
            rCy + vs.sa * (maxR + (Math.abs(vs.sa) > 0.25 ? 4 : 0)),
            radarTop + lblBlockH * 0.5 + 2,
            radarBot - lblBlockH * 0.5 - 2
          );
          if (vs.line2) {
            y1 = midY - (lblFs2 * 0.45 + 1);
            y2 = midY + (lblFs1 * 0.55 + 1.5);
          } else {
            y1 = midY;
          }
        } else {
          anchor = "end";
          lx = rCx + vs.ca * maxR - gapH;
          maxSideW = Math.max(24, lx - (cxCard + 6));
          const midY = U.clamp(
            rCy + vs.sa * (maxR + (Math.abs(vs.sa) > 0.25 ? 4 : 0)),
            radarTop + lblBlockH * 0.5 + 2,
            radarBot - lblBlockH * 0.5 - 2
          );
          if (vs.line2) {
            y1 = midY - (lblFs2 * 0.45 + 1);
            y2 = midY + (lblFs1 * 0.55 + 1.5);
          } else {
            y1 = midY;
          }
        }

        let termText = bm.term;
        if (termText) {
          const codeW = U.approxTextWidth(bm.code + " ", lblFs1, false);
          const availTermW = maxSideW - codeW;
          if (U.approxTextWidth(termText, lblFs1, false) > availTermW) {
            const fitChars = Math.max(3, Math.floor(availTermW / (lblFs1 * 0.58)));
            termText = U.trunc(termText, fitChars);
          }
        }

        const line1Text = termText ? bm.code + " " + termText : bm.code;
        cardChildren.push(
          ctx.text(line1Text, {
            x: U.r2(lx),
            y: U.r2(y1),
            dy: "0.35em",
            "text-anchor": anchor,
            className: "k-sans",
            "font-size": lblFs1,
            "font-weight": "700",
            fill: bm.textCol,
          })
        );

        if (vs.line2) {
          cardChildren.push(
            ctx.text(vs.line2, {
              x: U.r2(lx),
              y: U.r2(y2),
              dy: "0.35em",
              "text-anchor": anchor,
              className: "k-mono",
              "font-size": lblFs2,
              fill: T.inkMuted,
            })
          );
        }
      }

      const r1Pts = angles.map((a, i) => {
        const rr = maxR * U.clamp(r1[i], 0.03, 1);
        return [rCx + Math.cos(a) * rr, rCy + Math.sin(a) * rr];
      });
      const curPts = angles.map((a, i) => {
        const rr = maxR * U.clamp(cur[i], 0.03, 1);
        return [rCx + Math.cos(a) * rr, rCy + Math.sin(a) * rr];
      });

      cardChildren.push(
        ctx.el("polygon", {
          points: r1Pts.map((p) => U.r2(p[0]) + "," + U.r2(p[1])).join(" "),
          fill: T.inkMuted,
          "fill-opacity": isPaper ? 0.07 : 0.08,
          stroke: T.inkMuted,
          "stroke-opacity": 0.82,
          "stroke-width": 1.4,
          "stroke-dasharray": "4 2.5",
        }),
        ctx.el("polygon", {
          points: curPts.map((p) => U.r2(p[0]) + "," + U.r2(p[1])).join(" "),
          fill: accentCol,
          "fill-opacity": isPaper ? 0.24 : 0.26,
          stroke: accentCol,
          "stroke-opacity": 0.96,
          "stroke-width": 2.1,
        })
      );

      curPts.forEach((p) => {
        cardChildren.push(
          ctx.el("circle", {
            cx: U.r2(p[0]),
            cy: U.r2(p[1]),
            r: isDossier ? 3.1 : 2.6,
            fill: accentCol,
            stroke: T.panel,
            "stroke-width": 1.1,
          })
        );
      });

      const domMeta = basinMeta[domIdx] || { label: "B" + (domIdx + 1), textCol: T.inkMuted };
      const footFs = isDossier ? 9.0 : 8.4;
      const footY = cyCard + cardH - cardFooterH / 2;
      const rightFoot = sp.turns + "t · Ent " + fmtFixed(entropyVal, 2);
      const rightFootW = U.approxTextWidth(rightFoot, footFs, true);
      const topPrefixW = U.approxTextWidth("Top: ", footFs, false);
      const availLeftW = Math.max(36, cardW - 22 - rightFootW - 10 - topPrefixW);
      const maxDomChars = Math.max(7, Math.floor(availLeftW / (footFs * 0.58)));

      cardChildren.push(
        ctx.el("line", {
          x1: U.r2(cxCard + 9),
          y1: U.r2(cyCard + cardH - cardFooterH),
          x2: U.r2(cxCard + cardW - 9),
          y2: U.r2(cyCard + cardH - cardFooterH),
          stroke: T.hairline,
          "stroke-opacity": 0.14,
          "stroke-width": 0.75,
        }),
        ctx.text("Top: " + U.trunc(domMeta.label, maxDomChars), {
          x: U.r2(cxCard + 11),
          y: U.r2(footY),
          dy: "0.35em",
          className: "k-sans",
          "font-size": footFs,
          "font-weight": "600",
          fill: domMeta.textCol,
        }),
        ctx.text(rightFoot, {
          x: U.r2(cxCard + cardW - 11),
          y: U.r2(footY),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": footFs,
          fill: T.inkDim,
        })
      );

      svg.add(
        ctx.el("g", Object.assign({ opacity: dimmed ? 0.34 : 1 }, clickAttrs), cardChildren)
      );
    });

    return svg;
  }

  return { render };
});
