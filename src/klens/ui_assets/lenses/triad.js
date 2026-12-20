(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.triad = mod;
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

  function sectorPath(cx, cy, rOuter, degStart, degEnd) {
    const a0 = (-degStart * Math.PI) / 180;
    const a1 = (-degEnd * Math.PI) / 180;
    const x0 = cx + rOuter * Math.cos(a0);
    const y0 = cy + rOuter * Math.sin(a0);
    const x1 = cx + rOuter * Math.cos(a1);
    const y1 = cy + rOuter * Math.sin(a1);
    const large = Math.abs(degEnd - degStart) > 180 ? 1 : 0;
    const sweep = degEnd > degStart ? 0 : 1;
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

  function resolveWfConfidence(bundle, triad) {
    const lenses = (bundle && bundle.lenses) || {};
    const rigor = lenses.rigor || {};
    const summary = (bundle && bundle.meta && bundle.meta.summary) || {};
    const rounds = Array.isArray(bundle && bundle.rounds) ? bundle.rounds : [];
    const lastRound = rounds.length ? rounds[rounds.length - 1] : null;
    const candidates = [
      triad && triad.walk_forward_confidence,
      rigor.walk_forward_confidence,
      summary.final_walk_forward_confidence,
      lastRound && lastRound.walk_forward_conf,
    ];
    for (let i = 0; i < candidates.length; i++) {
      const v = candidates[i];
      if (v != null && Number.isFinite(Number(v))) {
        return U.clamp(Number(v), 0, 1);
      }
    }
    return null;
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

  function selectStripAgents(agents, evo, focusSet, maxRows, profById, profByName) {
    const ranked = agents.map((a, idx) => {
      const spk = String(a.speaker || "");
      const sid = a.speaker_id != null ? Number(a.speaker_id) : idx;
      const prof = profById.get(sid) || profByName.get(spk) || {};
      let dissentScore = 0;
      let dissentCount = 0;
      let sigCount = 0;
      for (let i = 0; i < evo.length; i++) {
        const r = evo[i];
        if (!isActiveInRound(r, spk)) continue;
        const role = roleInRound(r, spk);
        if (role === "Orthogonal") {
          dissentScore += 4;
          dissentCount++;
        } else if (role === "Contrarian") {
          dissentScore += 3;
          dissentCount++;
        } else if (role === "Outlier") {
          dissentScore += 2;
          dissentCount++;
        }
        if (r.isSignificant && r.orthoSpeaker === spk) {
          dissentScore += 3;
          sigCount++;
        }
      }
      const finalRole = String(a.role || "Consensus");
      const hasEvent = dissentCount > 0 || sigCount > 0 || finalRole !== "Consensus";
      const absLoad = Math.abs(U.safeNum(a.signed_mode_loading, U.safeNum(a.mode_loading, 0)));
      return {
        agent: a,
        prof,
        origIdx: idx,
        sid,
        spk,
        finalRole,
        dissentScore,
        dissentCount,
        sigCount,
        hasEvent,
        absLoad,
        dLocal: U.safeNum(a.d_local, 0),
      };
    });

    ranked.sort((a, b) => {
      if (b.dissentScore !== a.dissentScore) return b.dissentScore - a.dissentScore;
      if (a.hasEvent !== b.hasEvent) return a.hasEvent ? -1 : 1;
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

  function resolveAgentDisplayRole(ag, prof, triad, isStatOrtho) {
    if (prof && prof.isProcedural) return "Procedural";
    const raw = String((ag && ag.role) || (prof && prof.triadRole) || "Consensus");
    const rLow = raw.toLowerCase();
    if (rLow.includes("contra") || rLow.includes("ortho") || rLow.includes("out")) {
      return raw;
    }
    if (isStatOrtho && triad && triad.orthogonal_agent && ag && ag.speaker === triad.orthogonal_agent) {
      return "Orthogonal";
    }
    return raw;
  }

  function prepareTriadData(bundle, state) {
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const lenses = b.lenses || {};
    const triad = lenses.triad || {};
    const geom = lenses.geometry || {};
    const speakers = Array.isArray(b.speakers) ? b.speakers : [];
    const rounds = Array.isArray(b.rounds) ? b.rounds : [];
    const agents = Array.isArray(triad.agents) ? triad.agents : [];
    const profMap = Glyphs.buildSpeakerProfileMap(b);
    const profByName = new Map();
    profMap.forEach((p) => {
      if (p && p.name != null) profByName.set(String(p.name), p);
    });

    const lam2 = U.safeNum(triad.lambda_2, 0);
    const hasLam2 = triad.lambda_2 != null && Number.isFinite(Number(triad.lambda_2));
    const tCert = triad.t_cert != null && Number.isFinite(Number(triad.t_cert)) ? Number(triad.t_cert) : null;
    const isUncert = tCert == null || tCert >= 999 || (hasLam2 && lam2 >= 0.999);
    const orthoZ = U.safeNum(triad.orthogonal_z_score, 0);
    const orthoSig = Boolean(triad.is_statistically_orthogonal);
    const contraDeg = U.clamp(U.safeNum(triad.contrarian_angle_deg, 126.87), 90, 178);
    const rawMode = triad.threshold_mode || geom.threshold_mode || meta.threshold_mode || "";
    const isAdaptive = String(rawMode).toLowerCase().includes("adapt");
    const cutoffLabel = Math.round(contraDeg) + "° " + (isAdaptive ? "adaptive" : "fixed");
    const wfConf = resolveWfConfidence(b, triad);
    const isoR = Math.max(0.05, U.safeNum(triad.isolation_radius, 0.5));
    const medResidual = U.safeNum(triad.med_local_residual, 0);
    const focusSet = U.normalizeFocus(st.focus);
    const onFocusSpeaker = typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null;
    const selectRound =
      typeof st.onSelectRound === "function"
        ? st.onSelectRound
        : typeof st.onSeekRound === "function"
          ? st.onSeekRound
          : null;

    const orthoName = triad.orthogonal_agent || triad.orthogonal_agent_detected || null;
    const contraName = triad.contrarian_agent || triad.contrarian_agent_detected || null;
    const orthoProf = orthoName ? profByName.get(String(orthoName)) || null : null;

    return {
      bundle: b,
      meta,
      triad,
      speakers,
      rounds,
      agents,
      profMap,
      profByName,
      lam2,
      hasLam2,
      tCert,
      isUncert,
      orthoZ,
      orthoSig,
      contraDeg,
      isAdaptive,
      cutoffLabel,
      wfConf,
      isoR,
      medResidual,
      focusSet,
      onFocusSpeaker,
      selectRound,
      orthoName,
      contraName,
      orthoProf,
    };
  }

  function selectTugAgents(agents, triad, focusSet, maxCount) {
    const sortedAll = agents
      .slice()
      .sort((a, b) => U.safeNum(b.signed_mode_loading, 0) - U.safeNum(a.signed_mode_loading, 0));
    if (sortedAll.length <= maxCount) {
      return { displayAgents: sortedAll, omittedCount: 0 };
    }
    const pinned = new Set();
    const picks = [];
    const contraName = triad.contrarian_agent || triad.contrarian_agent_detected;
    const orthoName = triad.orthogonal_agent || triad.orthogonal_agent_detected;
    for (let i = 0; i < sortedAll.length; i++) {
      const a = sortedAll[i];
      const sid = Number(a.speaker_id);
      const rLow = String(a.role || "").toLowerCase();
      const isPin =
        focusSet.has(sid) ||
        rLow.includes("contra") ||
        rLow.includes("ortho") ||
        (contraName && a.speaker === contraName) ||
        (orthoName && a.speaker === orthoName);
      if (isPin && picks.length < maxCount) {
        pinned.add(a.speaker);
        picks.push(a);
      }
    }
    const posPool = sortedAll.filter(
      (a) => !pinned.has(a.speaker) && U.safeNum(a.signed_mode_loading, 0) >= 0
    );
    const negPool = sortedAll
      .filter((a) => !pinned.has(a.speaker) && U.safeNum(a.signed_mode_loading, 0) < 0)
      .reverse();
    let pi = 0;
    let ni = 0;
    while (picks.length < maxCount && (pi < posPool.length || ni < negPool.length)) {
      if (pi < posPool.length && picks.length < maxCount) picks.push(posPool[pi++]);
      if (ni < negPool.length && picks.length < maxCount) picks.push(negPool[ni++]);
    }
    picks.sort((a, b) => U.safeNum(b.signed_mode_loading, 0) - U.safeNum(a.signed_mode_loading, 0));
    return {
      displayAgents: picks,
      omittedCount: Math.max(0, sortedAll.length - picks.length),
    };
  }

  function renderAstrolabePanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || prepareTriadData(bundle, state);
    const w = Math.max(220, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 588));
    const h = Math.max(200, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 568));
    const padX = cfg.inBroadsheet ? 0 : 12;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(180, w - padX * 2);

    const showSummary = cfg.showSummary != null ? Boolean(cfg.showSummary) : h >= 485 && innerW >= 420;
    const showKey = cfg.showKey != null ? Boolean(cfg.showKey) : h >= 390 && innerW >= 360;
    const summaryH = showSummary ? 62 : 0;
    const keyH = showKey ? 68 : 0;
    const keyGap = showKey && showSummary ? 8 : 0;
    const compassTop = padY + 4;
    const compassBottom = h - padY - summaryH - keyH - keyGap - 8;
    const compassH = Math.max(150, compassBottom - compassTop);

    const cx = innerX + innerW * 0.5;
    const cy = compassTop + compassH * 0.5;
    const R = Math.max(
      56,
      Math.min((innerW - 196) * 0.5, (compassH - 46) * 0.5, 184)
    );

    const agents = data.agents;
    const contraDeg = data.contraDeg;
    const isoR = data.isoR;
    let maxD = Math.max(isoR * 1.32, 0.35);
    for (let i = 0; i < agents.length; i++) {
      const d = U.safeNum(agents[i].d_local, U.safeNum(agents[i].d_global, 0)) * 1.12;
      if (d > maxD) maxD = d;
    }

    const isoPx = U.clamp((isoR / maxD) * R, 12, R * 0.96);
    const isoLbl = "Iso R=" + U.fmt(isoR, 2);
    const isoAng = (-34 * Math.PI) / 180;
    const isoLx = U.clamp(cx + isoPx * Math.cos(isoAng) + 4, innerX + 6, innerX + innerW - 60);
    const isoLy = cy + isoPx * Math.sin(isoAng) - 3;
    const isoW = U.approxTextWidth(isoLbl, 8.2, true) + 6;
    const isoObstacle = { x: isoLx - 5, y: isoLy - 11, w: isoW + 4, h: 15 };

    const frameSig = [
      "astrolabe",
      T.name,
      U.r2(w),
      U.r2(h),
      U.r2(maxD),
      U.r2(isoR),
      U.r2(contraDeg),
      data.cutoffLabel,
      data.contraName || "",
      data.orthoName || "",
      U.r2(data.orthoZ),
    ].join("|");

    panel.mountFrame(frameSig, (frame) => {
      if (!agents.length) {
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
          "No spectral triad agent data available"
        );
        return;
      }

      el(frame, "circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(R + 7),
        fill: T.strata,
        stroke: T.ruleSoft,
        "stroke-width": 0.8,
      });

      el(frame, "path", {
        d: sectorPath(cx, cy, R, -60, 60),
        fill: T.viridian,
        "fill-opacity": 0.06,
      });
      el(frame, "path", {
        d: sectorPath(cx, cy, R, 60, contraDeg),
        fill: T.aubergine,
        "fill-opacity": 0.065,
      });
      el(frame, "path", {
        d: sectorPath(cx, cy, R, -contraDeg, -60),
        fill: T.ochre,
        "fill-opacity": 0.065,
      });
      el(frame, "path", {
        d: sectorPath(cx, cy, R, contraDeg, 360 - contraDeg),
        fill: T.terracotta,
        "fill-opacity": 0.075,
      });

      for (let deg = 0; deg < 360; deg += 15) {
        const rad = (-deg * Math.PI) / 180;
        const isMajor = deg % 30 === 0;
        const r0 = R - (isMajor ? 5.5 : 3);
        const r1 = R + (isMajor ? 2.5 : 0);
        el(frame, "line", {
          x1: U.r2(cx + r0 * Math.cos(rad)),
          y1: U.r2(cy + r0 * Math.sin(rad)),
          x2: U.r2(cx + r1 * Math.cos(rad)),
          y2: U.r2(cy + r1 * Math.sin(rad)),
          stroke: isMajor ? T.inkFaint : T.rule,
          "stroke-width": isMajor ? 0.85 : 0.6,
        });
      }

      const rings = [0.25, 0.5, 0.75, 1.0];
      for (let i = 0; i < rings.length; i++) {
        const frac = rings[i];
        el(frame, "circle", {
          cx: U.r2(cx),
          cy: U.r2(cy),
          r: U.r2(R * frac),
          fill: "none",
          stroke: frac === 1.0 ? T.inkFaint : T.rule,
          "stroke-width": frac === 1.0 ? 0.95 : 0.65,
          "stroke-dasharray": frac === 1.0 ? null : "2 3",
        });
        if (frac === 0.5 || frac === 1.0) {
          const tickStr = U.fmt(maxD * frac, 2);
          const tx = cx + R * frac + 3;
          const ty = cy + 11;
          el(
            frame,
            "text",
            {
              x: U.r2(tx),
              y: U.r2(ty),
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.5,
            },
            tickStr
          );
        }
      }

      const spokes = [0, 60, contraDeg, 180, -contraDeg, -60];
      for (let i = 0; i < spokes.length; i++) {
        const deg = spokes[i];
        const rad = (-deg * Math.PI) / 180;
        el(frame, "line", {
          x1: U.r2(cx),
          y1: U.r2(cy),
          x2: U.r2(cx + R * Math.cos(rad)),
          y2: U.r2(cy + R * Math.sin(rad)),
          stroke: T.rule,
          "stroke-width": deg === 0 || deg === 180 ? 0.85 : 0.65,
        });
      }

      el(frame, "circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(isoPx),
        fill: "none",
        stroke: T.ochre,
        "stroke-width": 1.25,
        "stroke-dasharray": "5 3.5",
      });
      el(frame, "rect", {
        x: U.r2(isoLx - 3),
        y: U.r2(isoLy - 9),
        width: U.r2(isoW),
        height: 11.5,
        rx: 1.5,
        fill: T.strata,
        "fill-opacity": 0.88,
      });
      el(
        frame,
        "text",
        {
          x: U.r2(isoLx),
          y: U.r2(isoLy),
          fill: T.ochre,
          "font-family": T.fontMono,
          "font-size": 8.2,
          "font-weight": 700,
        },
        isoLbl
      );

      el(
        frame,
        "text",
        {
          x: U.r2(cx),
          y: U.r2(cy - R - 13),
          "text-anchor": "middle",
          fill: T.aubergine,
          "font-family": T.fontSans,
          "font-size": 9.0,
          "font-weight": 700,
          "letter-spacing": "0.05em",
        },
        "ORTHOGONAL (+λ₂)"
      );
      el(
        frame,
        "text",
        {
          x: U.r2(cx),
          y: U.r2(cy + R + 19),
          "text-anchor": "middle",
          fill: T.ochre,
          "font-family": T.fontSans,
          "font-size": 9.0,
          "font-weight": 700,
          "letter-spacing": "0.05em",
        },
        "ORTHOGONAL (−λ₂)"
      );
      el(
        frame,
        "text",
        {
          x: U.r2(cx + R + 11),
          y: U.r2(cy + 3),
          fill: T.viridian,
          "font-family": T.fontSans,
          "font-size": 8.8,
          "font-weight": 700,
        },
        "0° Aligned"
      );
      el(
        frame,
        "text",
        {
          x: U.r2(cx - R - 11),
          y: U.r2(cy + 3),
          "text-anchor": "end",
          fill: T.terracotta,
          "font-family": T.fontSans,
          "font-size": 8.8,
          "font-weight": 700,
        },
        "180° Contrarian"
      );

      const rimMarks = [
        { deg: 60, lbl: "60°", col: T.inkMuted, anchor: "start", rOff: 14 },
        { deg: -60, lbl: "60°", col: T.inkMuted, anchor: "start", rOff: 14 },
        { deg: contraDeg, lbl: data.cutoffLabel, col: T.terracotta, anchor: "end", rOff: 14 },
        { deg: -contraDeg, lbl: Math.round(contraDeg) + "°", col: T.terracotta, anchor: "end", rOff: 15 },
      ];
      for (let i = 0; i < rimMarks.length; i++) {
        const rm = rimMarks[i];
        const rad = (-rm.deg * Math.PI) / 180;
        const lx = cx + (R + rm.rOff) * Math.cos(rad);
        const ly = cy + (R + rm.rOff) * Math.sin(rad);
        el(
          frame,
          "text",
          {
            x: U.r2(lx),
            y: U.r2(ly + 3),
            "text-anchor": rm.anchor,
            fill: rm.col,
            "font-family": T.fontMono,
            "font-size": 7.9,
            "font-weight": 600,
          },
          rm.lbl
        );
      }

      if (showKey) {
        const keyY = compassBottom + 6;
        Glyphs.drawLupiGlyphKey(frame, innerX, keyY, innerW, {
          arcLabel: "Outer arc = Prior anchoring (closed = holdout)",
          auraLabel: "Halo & size = Velocity decoupling",
          stateLabel: "Solid = Active · Hollow = Silent · ✧ = Procedural",
          showRoles: true,
          showProcedural: true,
        });
      }

      if (showSummary) {
        const sumY = h - padY - summaryH;
        el(frame, "line", {
          x1: U.r2(innerX),
          y1: U.r2(sumY),
          x2: U.r2(innerX + innerW),
          y2: U.r2(sumY),
          stroke: T.rule,
          "stroke-width": 0.75,
        });
        const orthoProcNote = data.orthoProf && data.orthoProf.isProcedural ? " · Proc." : "";
        const sumCols = [
          {
            kicker: "CONTRARIAN POLE",
            val: data.contraName || "None",
            sub: data.contraName ? data.cutoffLabel + " threshold" : "No antipodal speaker",
            col: T.terracotta,
          },
          {
            kicker: "ORTHOGONAL PEAK",
            val: data.orthoName || "None",
            sub:
              (data.orthoSig ? "Stat. sig · Z=" : "Sub-thresh · Z=") +
              U.fmt(data.orthoZ, 2) +
              orthoProcNote,
            col: data.orthoProf && data.orthoProf.isProcedural ? T.stone : T.aubergine,
          },
          {
            kicker: "MED. LOCAL RESIDUAL",
            val: U.fmt(data.medResidual, 3),
            sub: "Iso orbit R = " + U.fmt(isoR, 3),
            col: T.indigo,
          },
        ];
        const colW = innerW / 3;
        for (let i = 0; i < sumCols.length; i++) {
          const sc = sumCols[i];
          const sx = innerX + i * colW;
          if (i > 0) {
            el(frame, "line", {
              x1: U.r2(sx - 8),
              y1: U.r2(sumY + 8),
              x2: U.r2(sx - 8),
              y2: U.r2(sumY + 56),
              stroke: T.ruleSoft,
              "stroke-width": 0.8,
            });
          }
          el(
            frame,
            "text",
            {
              x: U.r2(sx),
              y: U.r2(sumY + 17),
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.6,
              "font-weight": 700,
              "letter-spacing": "0.08em",
            },
            sc.kicker
          );
          el(
            frame,
            "text",
            {
              x: U.r2(sx),
              y: U.r2(sumY + 36),
              fill: sc.col,
              "font-family": T.fontSerif,
              "font-size": 13.8,
              "font-weight": 700,
            },
            U.trunc(sc.val, Math.max(10, Math.floor((colW - 12) / 8.2)))
          );
          el(
            frame,
            "text",
            {
              x: U.r2(sx),
              y: U.r2(sumY + 51),
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 8.0,
            },
            U.trunc(sc.sub, Math.max(14, Math.floor((colW - 10) / 5.0)))
          );
        }
      }
    });

    panel.clearInk();
    if (!agents.length) {
      panel.pruneEntities([]);
      return;
    }

    const pts = agents.map((ag, idx) => {
      const sid = ag.speaker_id != null ? Number(ag.speaker_id) : idx;
      const prof = data.profMap.get(sid) || data.profByName.get(String(ag.speaker || "")) || {};
      const sign = U.safeNum(ag.signed_mode_loading, 0) >= 0 ? 1 : -1;
      const deg = U.clamp(
        U.safeNum(ag.theta_deg, (U.safeNum(ag.theta_rad, 0) * 180) / Math.PI),
        0,
        180
      );
      const rad = (-sign * deg * Math.PI) / 180;
      const distR = U.clamp(
        (U.safeNum(ag.d_local, U.safeNum(ag.d_global, 0)) / maxD) * R,
        8,
        R * 0.96
      );
      const px = cx + distR * Math.cos(rad);
      const py = cy + distR * Math.sin(rad);
      const isProcedural = Boolean(prof.isProcedural);
      const role = resolveAgentDisplayRole(ag, prof, data.triad, data.orthoSig);
      const col = Glyphs.roleColor(role, isProcedural);
      const focused = data.focusSet.has(sid);
      const dimmed = data.focusSet.size > 0 && !focused;
      const active = ag.is_active !== false;
      const isSpecial = role !== "Consensus";
      const priority =
        (focused ? 240 : 0) +
        (role === "Contrarian"
          ? 130
          : role === "Orthogonal"
            ? 120
            : role === "Procedural"
              ? 105
              : role === "Outlier"
                ? 95
                : 10) +
        U.safeNum(ag.d_local, 0) * 30 +
        Math.abs(U.safeNum(ag.signed_mode_loading, 0)) * 40;
      return {
        sid,
        ag,
        prof,
        role,
        isProcedural,
        px,
        py,
        col,
        focused,
        dimmed,
        active,
        isSpecial,
        priority,
      };
    });

    const labelTargets = pts
      .slice()
      .sort((a, b) => b.priority - a.priority)
      .slice(0, Math.min(14, pts.length))
      .map((p) => {
        const txt = U.speakerName(p.ag, 13);
        return {
          sid: p.sid,
          px: p.px,
          py: p.py,
          ax: p.px,
          ay: p.py,
          txt,
          role: p.role,
          col: p.col,
          focused: p.focused,
          dimmed: p.dimmed,
          priority: p.priority,
          w: U.approxTextWidth(txt, 8.8, false) + 12,
          h: 15.5,
        };
      });

    const glyphObstacles = pts.map((p) => ({ x: p.px - 9, y: p.py - 9, w: 18, h: 18 }));
    glyphObstacles.push({ x: cx - 7, y: cy - 7, w: 14, h: 14 });
    glyphObstacles.push(isoObstacle);
    const placedLabels = Glyphs.solveBoxLabels(
      labelTargets,
      { x: innerX + 8, y: Math.max(padY + 4, cy - R - 6), w: innerW - 16, h: R * 2 + 12 },
      glyphObstacles
    );

    panel.appendInk("spokes", (slot) => {
      for (let i = 0; i < pts.length; i++) {
        const p = pts[i];
        const op = p.dimmed ? 0.1 : p.focused ? 0.82 : p.isSpecial ? 0.55 : 0.28;
        el(slot, "line", {
          x1: U.r2(cx),
          y1: U.r2(cy),
          x2: U.r2(p.px),
          y2: U.r2(p.py),
          stroke: p.col,
          "stroke-width": p.focused ? 1.8 : p.isSpecial ? 1.05 : 0.65,
          "stroke-opacity": U.r2(op),
        });
      }
      el(slot, "circle", { cx: U.r2(cx), cy: U.r2(cy), r: 3.2, fill: T.inkStrong });
    });

    panel.appendInk("leaders", (slot) => {
      for (let i = 0; i < placedLabels.length; i++) {
        const pl = placedLabels[i];
        const bx = pl.box.x + pl.box.w / 2;
        const by = pl.box.y + pl.box.h / 2;
        if (Math.hypot(bx - pl.px, by - pl.py) > 13) {
          const line = Glyphs.curvedLeader(
            slot,
            pl.px,
            pl.py,
            bx,
            by,
            pl.role === "Consensus" && !pl.focused ? T.inkFaint : pl.col
          );
          if (pl.dimmed) Svg.setAttr(line, "stroke-opacity", 0.16);
        }
      }
    });

    const activeIds = [];
    for (let i = 0; i < pts.length; i++) {
      const p = pts[i];
      const eid = "spk:" + p.sid;
      activeIds.push(eid);
      const cKey = [
        T.name,
        p.role,
        p.isProcedural ? 1 : 0,
        p.active ? 1 : 0,
        p.focused ? 1 : 0,
        p.dimmed ? 1 : 0,
      ].join(":");
      panel.syncEntity(eid, { x: p.px, y: p.py, contentKey: cKey }, (g) => {
        const holder = el(g, "g", { opacity: p.dimmed ? 0.2 : 1 });
        if (p.focused) {
          el(holder, "circle", {
            cx: 0,
            cy: 0,
            r: 12.5,
            fill: p.col,
            "fill-opacity": 0.14,
            stroke: p.col,
            "stroke-width": 1.1,
            "stroke-dasharray": "2.5 2",
          });
        }
        Glyphs.drawVoiceGlyph(holder, {
          cx: 0,
          cy: 0,
          entityId: eid,
          role: p.role,
          isProcedural: p.isProcedural,
          anchoringNorm: p.prof.anchoringNorm != null ? p.prof.anchoringNorm : 0.45,
          uptakeNorm: U.clamp(
            U.safeNum(p.ag.transverse_decoupling, U.safeNum(p.prof.uptakeNorm, 0.35)),
            0.1,
            1.0
          ),
          active: p.active,
          baseRadius: p.focused ? 6.0 : p.isSpecial ? 5.4 : 4.4,
          color: p.col,
          onClick: data.onFocusSpeaker
            ? (e) => data.onFocusSpeaker(p.sid, !!(e && e.shiftKey))
            : null,
        });
      });
    }

    for (let i = 0; i < placedLabels.length; i++) {
      const pl = placedLabels[i];
      const lid = "lbl:" + pl.sid;
      activeIds.push(lid);
      const lKey = [T.name, pl.txt, pl.role, pl.focused ? 1 : 0, pl.dimmed ? 1 : 0].join(":");
      panel.syncEntity(lid, { x: pl.box.x, y: pl.box.y, contentKey: lKey }, (g) => {
        const isNeutral = pl.role === "Consensus" && !pl.focused;
        const attrs = {
          opacity: pl.dimmed ? 0.24 : 1,
        };
        if (data.onFocusSpeaker) {
          attrs.className = "k-hit";
          attrs.onClick = (e) => data.onFocusSpeaker(pl.sid, !!(e && e.shiftKey));
        }
        const grp = el(g, "g", attrs);
        el(grp, "rect", {
          x: 0,
          y: 0,
          width: U.r2(pl.box.w),
          height: U.r2(pl.box.h),
          rx: 2,
          fill: T.paper,
          "fill-opacity": 0.94,
          stroke: isNeutral ? T.rule : pl.col,
          "stroke-width": pl.focused ? 1.25 : isNeutral ? 0.65 : 0.95,
        });
        el(
          grp,
          "text",
          {
            x: U.r2(pl.box.w / 2),
            y: U.r2(pl.box.h * 0.72),
            "text-anchor": "middle",
            fill: isNeutral ? T.inkStrong : pl.col,
            "font-family": T.fontSans,
            "font-size": 8.6,
            "font-weight": isNeutral ? 600 : 700,
          },
          pl.txt
        );
      });
    }

    panel.pruneEntities(activeIds);
  }

  function renderTugOfWarPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || prepareTriadData(bundle, state);
    const w = Math.max(220, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 500));
    const h = Math.max(200, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 568));
    const padX = cfg.inBroadsheet ? 0 : 12;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(180, w - padX * 2);

    const agents = data.agents;
    const { displayAgents } = selectTugAgents(agents, data.triad, data.focusSet, 14);
    const maxAbs =
      Math.max(0.05, ...displayAgents.map((a) => Math.abs(U.safeNum(a.signed_mode_loading, 0)))) *
      1.12;

    const showFoot = h >= 290 && innerW >= 320;
    const poleY = padY + 4;
    const poleH = 36;
    const barAreaTop = poleY + poleH + 14;
    const footH = showFoot ? 42 : 0;
    const barAreaBot = h - padY - footH - 22;
    const barAreaH = Math.max(96, barAreaBot - barAreaTop);

    const nameColW = U.clamp(Math.round(innerW * 0.27), 106, 142);
    const valColW = U.clamp(Math.round(innerW * 0.19), 78, 96);
    const chartX0 = innerX + nameColW;
    const chartW = Math.max(80, innerW - nameColW - valColW);
    const zeroX = chartX0 + chartW / 2;

    const negTerms =
      (Array.isArray(data.triad.mode_neg_terms) ? data.triad.mode_neg_terms.slice(0, 4).join(", ") : "") ||
      "opposing pole";
    const posTerms =
      (Array.isArray(data.triad.mode_pos_terms) ? data.triad.mode_pos_terms.slice(0, 4).join(", ") : "") ||
      "majority pole";

    const frameSig = [
      "tug",
      T.name,
      U.r2(w),
      U.r2(h),
      U.r2(maxAbs),
      negTerms,
      posTerms,
      U.r2(data.lam2),
      String(data.tCert),
      String(data.wfConf),
    ].join("|");

    panel.mountFrame(frameSig, (frame) => {
      if (!displayAgents.length) {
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
          "No eigenmode loading data available"
        );
        return;
      }

      el(frame, "line", {
        x1: U.r2(innerX),
        y1: U.r2(poleY + poleH),
        x2: U.r2(innerX + innerW),
        y2: U.r2(poleY + poleH),
        stroke: T.rule,
        "stroke-width": 0.75,
      });
      el(frame, "line", {
        x1: U.r2(innerX + innerW / 2),
        y1: U.r2(poleY),
        x2: U.r2(innerX + innerW / 2),
        y2: U.r2(poleY + poleH - 4),
        stroke: T.rule,
        "stroke-width": 0.75,
      });

      const poleMaxChars = Math.max(14, Math.floor((innerW / 2 - 14) / 5.7));
      el(
        frame,
        "text",
        {
          x: U.r2(innerX),
          y: U.r2(poleY + 10),
          fill: T.terracotta,
          "font-family": T.fontMono,
          "font-size": 7.9,
          "font-weight": 700,
          "letter-spacing": "0.08em",
        },
        "← OPPOSING POLE (−λ₂)"
      );
      el(
        frame,
        "text",
        {
          x: U.r2(innerX),
          y: U.r2(poleY + 26),
          fill: T.ink,
          "font-family": T.fontSerif,
          "font-style": "italic",
          "font-size": 10.2,
        },
        "“" + U.trunc(negTerms, poleMaxChars) + "”"
      );

      el(
        frame,
        "text",
        {
          x: U.r2(innerX + innerW),
          y: U.r2(poleY + 10),
          "text-anchor": "end",
          fill: T.indigo,
          "font-family": T.fontMono,
          "font-size": 7.9,
          "font-weight": 700,
          "letter-spacing": "0.08em",
        },
        "MAJORITY POLE (+λ₂) →"
      );
      el(
        frame,
        "text",
        {
          x: U.r2(innerX + innerW),
          y: U.r2(poleY + 26),
          "text-anchor": "end",
          fill: T.ink,
          "font-family": T.fontSerif,
          "font-style": "italic",
          "font-size": 10.2,
        },
        "“" + U.trunc(posTerms, poleMaxChars) + "”"
      );

      el(frame, "rect", {
        x: U.r2(chartX0),
        y: U.r2(barAreaTop - 4),
        width: U.r2(chartW),
        height: U.r2(barAreaH + 6),
        fill: T.strata,
        "fill-opacity": 0.55,
      });

      const fracs = [-1, -0.5, 0, 0.5, 1];
      for (let i = 0; i < fracs.length; i++) {
        const frac = fracs[i];
        const gx = zeroX + frac * (chartW / 2);
        el(frame, "line", {
          x1: U.r2(gx),
          y1: U.r2(barAreaTop - 4),
          x2: U.r2(gx),
          y2: U.r2(barAreaTop + barAreaH + 2),
          stroke: frac === 0 ? T.inkMuted : T.ruleSoft,
          "stroke-width": frac === 0 ? 1.0 : 0.75,
          "stroke-dasharray": frac === 0 ? null : "2 3",
        });
        if (frac === -1 || frac === 0 || frac === 1) {
          el(
            frame,
            "text",
            {
              x: U.r2(gx),
              y: U.r2(barAreaTop + barAreaH + 15),
              "text-anchor": "middle",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.9,
            },
            frac === 0 ? "0" : U.fmt(frac * maxAbs, 2)
          );
        }
      }

      if (showFoot) {
        const fy = h - padY - footH + 4;
        el(frame, "line", {
          x1: U.r2(innerX),
          y1: U.r2(fy),
          x2: U.r2(innerX + innerW),
          y2: U.r2(fy),
          stroke: T.rule,
          "stroke-width": 0.75,
        });
        const wfStr = data.wfConf != null ? Math.round(data.wfConf * 100) + "%" : "—";
        const wfCol =
          data.wfConf == null
            ? T.inkMuted
            : data.wfConf >= 0.7
              ? T.viridian
              : data.wfConf >= 0.45
                ? T.ochre
                : T.terracotta;
        const stats = [
          {
            lbl: "|λ₂| MODE",
            val: data.hasLam2 ? U.fmt(data.lam2, 3) : "—",
            col: data.lam2 >= 1 ? T.terracotta : data.lam2 >= 0.85 ? T.ochre : T.indigo,
          },
          {
            lbl: "T_CERT",
            val: data.isUncert ? "Uncert." : Math.round(data.tCert) + " turns",
            col: data.isUncert ? T.terracotta : T.viridian,
          },
          {
            lbl: "WF FIT CONF",
            val: wfStr,
            col: wfCol,
          },
          {
            lbl: "ORTHO MAD Z",
            val: U.fmt(data.orthoZ, 2) + (data.orthoSig ? "★" : ""),
            col: data.orthoSig ? T.aubergine : T.inkMuted,
          },
        ];
        const cellW = innerW / stats.length;
        for (let i = 0; i < stats.length; i++) {
          const stItem = stats[i];
          const sx = innerX + i * cellW;
          if (i > 0) {
            el(frame, "line", {
              x1: U.r2(sx - 6),
              y1: U.r2(fy + 6),
              x2: U.r2(sx - 6),
              y2: U.r2(fy + 34),
              stroke: T.ruleSoft,
              "stroke-width": 0.75,
            });
          }
          el(
            frame,
            "text",
            {
              x: U.r2(sx),
              y: U.r2(fy + 15),
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.4,
              "font-weight": 700,
              "letter-spacing": "0.08em",
            },
            stItem.lbl
          );
          el(
            frame,
            "text",
            {
              x: U.r2(sx),
              y: U.r2(fy + 31),
              fill: stItem.col,
              "font-family": T.fontMono,
              "font-size": 11.4,
              "font-weight": 700,
            },
            stItem.val
          );
        }
      }
    });

    panel.clearInk();
    if (!displayAgents.length) {
      panel.pruneEntities([]);
      return;
    }

    const rowStep = barAreaH / Math.max(1, displayAgents.length);
    const barThick = U.clamp(rowStep * 0.54, 8, 16);
    const nameMaxChars = Math.max(10, Math.floor((nameColW - 26) / 6.0));
    const activeIds = [];

    panel.appendInk("row-rules", (slot) => {
      for (let i = 1; i < displayAgents.length; i++) {
        const ly = barAreaTop + i * rowStep;
        el(slot, "line", {
          x1: U.r2(innerX),
          y1: U.r2(ly),
          x2: U.r2(innerX + innerW),
          y2: U.r2(ly),
          stroke: T.ruleSoft,
          "stroke-width": 0.55,
        });
      }
    });

    for (let idx = 0; idx < displayAgents.length; idx++) {
      const ag = displayAgents[idx];
      const sid = ag.speaker_id != null ? Number(ag.speaker_id) : idx;
      const prof = data.profMap.get(sid) || data.profByName.get(String(ag.speaker || "")) || {};
      const isProcedural = Boolean(prof.isProcedural);
      const role = resolveAgentDisplayRole(ag, prof, data.triad, data.orthoSig);
      const roleCol = Glyphs.roleColor(role, isProcedural);
      const val = U.safeNum(ag.signed_mode_loading, 0);
      const isContra =
        String(ag.role || "").toLowerCase().includes("contra") ||
        (data.contraName && ag.speaker === data.contraName);
      const isOrtho =
        role === "Orthogonal" || (!isProcedural && data.orthoName && ag.speaker === data.orthoName);
      const focused = data.focusSet.has(sid);
      const dimmed = data.focusSet.size > 0 && !focused;
      const ry = barAreaTop + idx * rowStep + rowStep * 0.5;
      const eid = "row:" + sid;
      activeIds.push(eid);

      const cKey = [
        T.name,
        U.r2(val),
        role,
        isProcedural ? 1 : 0,
        focused ? 1 : 0,
        dimmed ? 1 : 0,
        U.r2(innerW),
      ].join(":");

      panel.syncEntity(eid, { x: innerX, y: ry, contentKey: cKey }, (g) => {
        const attrs = { opacity: dimmed ? 0.24 : 1 };
        if (data.onFocusSpeaker) {
          attrs.className = "k-hit";
          attrs.onClick = (e) => data.onFocusSpeaker(sid, !!(e && e.shiftKey));
        }
        const rowG = el(g, "g", attrs);

        if (focused) {
          el(rowG, "rect", {
            x: 0,
            y: U.r2(-rowStep * 0.46),
            width: U.r2(innerW),
            height: U.r2(rowStep * 0.92),
            fill: T.strataWarm,
            "fill-opacity": 0.9,
          });
          el(rowG, "line", {
            x1: 0,
            y1: U.r2(-rowStep * 0.44),
            x2: 0,
            y2: U.r2(rowStep * 0.44),
            stroke: roleCol,
            "stroke-width": 2.4,
          });
        }

        Glyphs.drawVoiceGlyph(rowG, {
          cx: 9,
          cy: 0,
          role,
          isProcedural,
          anchoringNorm: prof.anchoringNorm != null ? prof.anchoringNorm : 0.45,
          uptakeNorm: U.clamp(U.safeNum(ag.transverse_decoupling, 0.35), 0.1, 1.0),
          active: ag.is_active !== false,
          baseRadius: 3.5,
          color: roleCol,
          showAura: false,
        });

        el(
          rowG,
          "text",
          {
            x: 23,
            y: 3.3,
            fill: isContra
              ? T.terracotta
              : isOrtho
                ? T.aubergine
                : isProcedural
                  ? T.inkMuted
                  : T.inkStrong,
            "font-family": T.fontSans,
            "font-size": 9.8,
            "font-weight": focused || isContra || isOrtho ? 700 : 500,
          },
          U.speakerName(ag, nameMaxChars)
        );

        const barCol = val >= 0 ? T.indigo : T.terracotta;
        const bw = Math.max(2, (Math.abs(val) / maxAbs) * (chartW / 2));
        const localZero = zeroX - innerX;
        const bx = val >= 0 ? localZero : localZero - bw;
        el(rowG, "rect", {
          x: U.r2(bx),
          y: U.r2(-barThick / 2),
          width: U.r2(bw),
          height: U.r2(barThick),
          rx: 1.5,
          fill: barCol,
          "fill-opacity": focused || isContra ? 0.92 : 0.78,
        });

        const degVal =
          ag.theta_deg != null && Number.isFinite(Number(ag.theta_deg))
            ? Math.round(Number(ag.theta_deg))
            : ag.theta_rad != null && Number.isFinite(Number(ag.theta_rad))
              ? Math.round((Number(ag.theta_rad) * 180) / Math.PI)
              : 180;
        const valStr =
          (val >= 0 ? "+" : "") + U.fmt(val, 2) + (isContra ? " [" + degVal + "°]" : "");
        el(
          rowG,
          "text",
          {
            x: U.r2(innerW),
            y: 3.3,
            "text-anchor": "end",
            fill: isContra ? T.terracotta : val >= 0 ? T.indigo : T.terracotta,
            "font-family": T.fontMono,
            "font-size": 9.0,
            "font-weight": isContra || focused ? 700 : 600,
          },
          valStr
        );
      });
    }

    panel.pruneEntities(activeIds);
  }

  function renderEvolutionPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || prepareTriadData(bundle, state);
    const w = Math.max(260, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 1120));
    const h = Math.max(140, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 286));
    const padX = cfg.inBroadsheet ? 0 : 12;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(200, w - padX * 2);

    const rawEvo = normalizeRoundEvolution(data.triad.round_evolution);
    const maxRows = h >= 240 ? 12 : Math.max(4, Math.floor((h - 46) / 18));
    const { stripAgents } = selectStripAgents(
      data.agents,
      rawEvo,
      data.focusSet,
      maxRows,
      data.profMap,
      data.profByName
    );
    const { cols } = selectEvolutionColumns(rawEvo, stripAgents, 22, 24);

    const mTop = padY + 4;
    const footReserve = 34;
    const availH = Math.max(60, h - mTop - footReserve - padY);
    const mNameW = U.clamp(Math.round(innerW * 0.135), 116, 152);
    const mGridX = innerX + mNameW;
    const mGridW = Math.max(100, innerW - mNameW);
    const nRows = stripAgents.length;
    const nCols = cols.length;
    const mRowH = Math.min(22, availH / Math.max(1, nRows));
    const mColW = mGridW / Math.max(1, nCols);

    const frameSig = ["evo", T.name, U.r2(w), U.r2(h), nRows, nCols].join("|");
    panel.mountFrame(frameSig, (frame) => {
      if (!nCols || !nRows) {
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
          "Round-by-round evolution matrix requires at least 2 deliberation rounds"
        );
        return;
      }

      const footY = mTop + nRows * mRowH + 14;
      const rFs = nCols > 18 ? 8.1 : 8.8;
      const zFs = nCols > 18 ? 7.4 : 8.0;

      for (let cIdx = 0; cIdx < nCols; cIdx++) {
        const rObj = cols[cIdx];
        const fx = mGridX + cIdx * mColW + mColW / 2;
        const sig = rObj.isSignificant;
        const zStr = Number.isFinite(rObj.orthoZ)
          ? "Z=" + U.fmt(rObj.orthoZ, 1) + (sig ? "★" : "")
          : "Z=—";
        const clickAttrs = data.selectRound
          ? { className: "k-hit", onClick: () => data.selectRound(rObj.roundIdx) }
          : {};
        const colG = el(frame, "g", clickAttrs);
        el(
          colG,
          "text",
          {
            x: U.r2(fx),
            y: U.r2(footY),
            "text-anchor": "middle",
            fill: sig ? T.aubergine : T.inkStrong,
            "font-family": T.fontMono,
            "font-size": rFs,
            "font-weight": 700,
          },
          "R" + rObj.round
        );
        el(
          colG,
          "text",
          {
            x: U.r2(fx),
            y: U.r2(footY + 12),
            "text-anchor": "middle",
            fill: sig ? T.aubergine : T.inkMuted,
            "font-family": T.fontMono,
            "font-size": zFs,
            "font-weight": sig ? 700 : 500,
          },
          zStr
        );
      }
    });

    panel.clearInk();
    if (!nCols || !nRows) {
      panel.pruneEntities([]);
      return;
    }

    const nameMaxChars = Math.max(10, Math.floor((mNameW - 24) / 5.9));
    const cellFs = U.clamp(Math.min(8.4, mRowH * 0.44, mColW * 0.22), 6.8, 8.4);
    const activeIds = [];

    for (let rIdx = 0; rIdx < nRows; rIdx++) {
      const entry = stripAgents[rIdx];
      const spk = entry.spk;
      const sid = entry.sid;
      const prof = entry.prof || {};
      const isProcedural = Boolean(prof.isProcedural);
      const role = resolveAgentDisplayRole(entry.agent, prof, data.triad, data.orthoSig);
      const roleCol = Glyphs.roleColor(role, isProcedural);
      const focused = data.focusSet.has(sid);
      const dimmed = data.focusSet.size > 0 && !focused;
      const y0 = mTop + rIdx * mRowH;
      const midY = mRowH / 2;
      const eid = "evo-row:" + sid;
      activeIds.push(eid);

      const cKey = [T.name, role, isProcedural ? 1 : 0, focused ? 1 : 0, dimmed ? 1 : 0, nCols].join(":");
      panel.syncEntity(eid, { x: innerX, y: y0, contentKey: cKey }, (g) => {
        const attrs = { opacity: dimmed ? 0.24 : 1 };
        if (data.onFocusSpeaker) {
          attrs.className = "k-hit";
          attrs.onClick = (e) => data.onFocusSpeaker(sid, !!(e && e.shiftKey));
        }
        const rowG = el(g, "g", attrs);

        if (focused) {
          el(rowG, "line", {
            x1: 0,
            y1: 2,
            x2: 0,
            y2: U.r2(mRowH - 2),
            stroke: roleCol,
            "stroke-width": 2.4,
          });
        }

        Glyphs.drawVoiceGlyph(rowG, {
          cx: 8,
          cy: midY,
          role,
          isProcedural,
          anchoringNorm: prof.anchoringNorm != null ? prof.anchoringNorm : 0.45,
          uptakeNorm: prof.decoupling != null ? prof.decoupling : 0.35,
          active: true,
          baseRadius: 3.1,
          color: roleCol,
          showArc: false,
          showAura: false,
        });

        el(
          rowG,
          "text",
          {
            x: 19,
            y: U.r2(midY + 3.1),
            fill: role === "Consensus" ? T.ink : roleCol,
            "font-family": T.fontSans,
            "font-size": 9.2,
            "font-weight": focused || role !== "Consensus" ? 700 : 500,
          },
          U.speakerName(entry.agent, nameMaxChars)
        );

        for (let cIdx = 0; cIdx < nCols; cIdx++) {
          const rObj = cols[cIdx];
          const cx0 = mGridX - innerX + cIdx * mColW;
          const active = isActiveInRound(rObj, spk);
          const cellRole = roleInRound(rObj, spk);
          const isSigPeak = rObj.orthoSpeaker === spk && rObj.isSignificant;

          let fill = T.viridianSoft;
          let ink = T.viridian;
          let txt = "·";
          let stroke = T.paper;
          let sw = 0.6;

          if (!active) {
            fill = T.stoneSoft;
            ink = T.inkFaint;
            txt = "—";
          } else if (cellRole === "Contrarian") {
            fill = T.terracotta;
            ink = T.onAccent;
            txt = isSigPeak ? "CON ★" : "CON";
          } else if (cellRole === "Orthogonal") {
            fill = T.aubergine;
            ink = T.onAccent;
            txt = isSigPeak ? "ORT ★" : "ORT";
          } else if (cellRole === "Outlier") {
            fill = T.ochre;
            ink = T.onAccent;
            txt = isSigPeak ? "OUT ★" : "OUT";
          } else if (isSigPeak) {
            fill = T.aubergineSoft;
            ink = T.aubergine;
            txt = "★";
            stroke = T.aubergine;
            sw = 1.1;
          }

          el(rowG, "rect", {
            x: U.r2(cx0 + 1.5),
            y: 1.5,
            width: U.r2(Math.max(4, mColW - 3)),
            height: U.r2(Math.max(4, mRowH - 3)),
            rx: 1.5,
            fill,
            stroke,
            "stroke-width": sw,
          });
          el(
            rowG,
            "text",
            {
              x: U.r2(cx0 + mColW / 2),
              y: U.r2(midY + 3.0),
              "text-anchor": "middle",
              fill: ink,
              "font-family": T.fontMono,
              "font-size": U.r2(cellFs),
              "font-weight": 700,
            },
            txt
          );
        }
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
    const svg = ctx.svgRoot(width, height, { "data-lens": "triad" });

    if (T.paper && T.paper !== T.bg) {
      el(svg, "rect", {
        x: 0,
        y: 0,
        width: U.r2(width),
        height: U.r2(height),
        fill: T.paper,
      });
    }

    const data = prepareTriadData(bundle, state);
    const m = width >= 960 ? 40 : 22;
    const cw = width - m * 2;
    const dispute = String(data.meta.center_of_disagreement || "").trim();
    const titleBase = String(data.meta.title || "Deliberation").trim();
    const subtitle = dispute
      ? "Dispute Axis: " + dispute + "  —  " + U.trunc(titleBase, 42)
      : titleBase;
    const wfVal = data.wfConf != null ? Math.round(data.wfConf * 100) + "%" : "—";
    const wfCol =
      data.wfConf == null
        ? T.inkMuted
        : data.wfConf >= 0.7
          ? T.viridian
          : data.wfConf >= 0.45
            ? T.ochre
            : T.terracotta;

    const kpis = [
      {
        label: "|λ₂| MODE",
        value: data.hasLam2 ? U.fmt(data.lam2, 3) : "—",
        accent: data.lam2 >= 1 ? T.terracotta : data.lam2 >= 0.85 ? T.ochre : T.indigo,
        valueColor: data.lam2 >= 1 ? T.terracotta : T.inkStrong,
      },
      {
        label: "T_CERT",
        value: data.isUncert ? "Uncert." : Math.round(data.tCert) + " turns",
        accent: data.isUncert ? T.terracotta : T.viridian,
        valueColor: data.isUncert ? T.terracotta : T.viridian,
      },
      {
        label: "WF FIT CONF",
        value: wfVal,
        accent: wfCol,
        valueColor: wfCol,
      },
      {
        label: "ORTHO Z",
        value: U.fmt(data.orthoZ, 2) + (data.orthoSig ? "★" : ""),
        accent: data.orthoSig ? T.aubergine : T.stone,
        valueColor: data.orthoSig ? T.aubergine : T.inkStrong,
      },
      {
        label: "CONTRA CUT",
        value: Math.round(data.contraDeg) + "°",
        accent: T.terracotta,
        valueColor: T.terracotta,
      },
    ];

    const mastBottom = Glyphs.drawMasthead(svg, width, {
      margin: m,
      plateId: "PLATE I",
      domainTag: "SPECTRAL TRIAD & POLAR DISSENT",
      title: "Spectral Triad & Polar Dissent Compass",
      subtitle,
      metaRight:
        "N = " +
        (data.speakers.length || data.agents.length) +
        " VOICES  ·  T = " +
        data.rounds.length +
        " ROUNDS  ·  KOOPMAN λ₂",
      kpis: width >= 960 ? kpis : kpis.slice(0, 4),
      kpiCellWidth: width >= 1140 ? 92 : 84,
    });

    const colophonReserve = 42;
    const topY = mastBottom + 12;
    const availBodyH = Math.max(200, height - topY - colophonReserve);

    if (!data.agents.length) {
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
        "No spectral triad agent data available"
      );
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "PROVENANCE: Maryanskyy et al. (2603.20324) · Khan & Dey (2608.05956) · Yang et al. (2605.15343)",
        "KLENS ARCHIVAL OBSERVATORY · PLATE I"
      );
      return svg;
    }

    const colGap = 32;
    const leftW = Math.round((cw - colGap) * 0.54);
    const rightW = cw - colGap - leftW;
    const leftX = m;
    const rightX = leftX + leftW + colGap;
    const divX = leftX + leftW + colGap / 2;

    const topRowH = isDossier ? Math.round(availBodyH * 0.645) : availBodyH;

    el(svg, "line", {
      x1: U.r2(divX),
      y1: U.r2(topY + 6),
      x2: U.r2(divX),
      y2: U.r2(topY + topRowH - 6),
      stroke: T.rule,
      "stroke-width": 0.75,
    });

    const contentTopA = Glyphs.drawSectionHeader(
      svg,
      leftX,
      topY,
      leftW,
      "A",
      "Celestial Polar Dissent Astrolabe",
      "0° Aligned · 60–" + data.cutoffLabel + " · 180° Contrarian"
    );

    const { omittedCount } = selectTugAgents(data.agents, data.triad, data.focusSet, 14);
    const tugNote =
      omittedCount > 0
        ? "Top 14 · +" + omittedCount + " mid-spectrum"
        : data.agents.length + " voices";
    const contentTopB = Glyphs.drawSectionHeader(
      svg,
      rightX,
      topY,
      rightW,
      "B",
      "Bilateral Eigenmode λ₂ Tug-of-War",
      tugNote
    );

    const panelA = PanelEngine.createLayeredPanel(svg, {
      id: "triad-astrolabe",
      x: leftX,
      y: contentTopA,
      width: leftW,
      height: Math.max(180, topY + topRowH - contentTopA),
    });
    renderAstrolabePanel(panelA, bundle, state, { prepared: data, inBroadsheet: true });

    const panelB = PanelEngine.createLayeredPanel(svg, {
      id: "triad-tug-of-war",
      x: rightX,
      y: contentTopB,
      width: rightW,
      height: Math.max(180, topY + topRowH - contentTopB),
    });
    renderTugOfWarPanel(panelB, bundle, state, { prepared: data, inBroadsheet: true });

    if (isDossier) {
      const stripGap = 12;
      const stripY = topY + topRowH + stripGap;
      const rawEvo = normalizeRoundEvolution(data.triad.round_evolution);
      const evoNote =
        rawEvo.length +
        " evaluated rounds  ·  CON Contrarian  ·  ORT Orthogonal  ·  OUT Outlier  ·  ★ Z ≥ 2.0";
      const contentTopC = Glyphs.drawSectionHeader(
        svg,
        leftX,
        stripY,
        cw,
        "C",
        "Round-by-Round Geometric Triad Evolution Matrix",
        evoNote
      );
      const panelC = PanelEngine.createLayeredPanel(svg, {
        id: "triad-evolution",
        x: leftX,
        y: contentTopC,
        width: cw,
        height: Math.max(120, height - colophonReserve - contentTopC),
      });
      renderEvolutionPanel(panelC, bundle, state, { prepared: data, inBroadsheet: true });
    }

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "PROVENANCE: Maryanskyy et al. (2603.20324) · Khan & Dey (2608.05956) · Yang et al. (2605.15343)",
      "KLENS ARCHIVAL OBSERVATORY · PLATE I"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("triad", "astrolabe", renderAstrolabePanel, {
      title: "Celestial Polar Dissent Astrolabe",
      letter: "A",
      width: 640,
      height: 580,
    });
    Panels.register("triad", "tug_of_war", renderTugOfWarPanel, {
      title: "Bilateral Eigenmode λ₂ Tug-of-War",
      letter: "B",
      width: 560,
      height: 560,
    });
    Panels.register("triad", "evolution", renderEvolutionPanel, {
      title: "Round-by-Round Geometric Triad Evolution Matrix",
      letter: "C",
      width: 1120,
      height: 320,
    });
  }

  return {
    render,
    renderAstrolabePanel,
    renderTugOfWarPanel,
    renderEvolutionPanel,
  };
});
