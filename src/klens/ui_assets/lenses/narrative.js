(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.narrative = mod;
  root.KLensLensNarrative = mod;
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

  const CIRCLED = ["①", "②", "③", "④", "⑤"];

  function badgeMark(idx) {
    return CIRCLED[idx] || "#" + (idx + 1);
  }

  function fmtRound(val, fallbackIdx) {
    if (val == null) return "R" + (fallbackIdx + 1);
    const s = String(val).trim();
    if (!s) return "R" + (fallbackIdx + 1);
    return /^[0-9]+$/.test(s) ? "R" + s : s;
  }

  function regimeColor(regime, T) {
    const r = String(regime || "").toLowerCase();
    if (r.includes("synth") || r.includes("consens") || r.includes("settled")) return T.viridian;
    if (r.includes("explor") || r.includes("broad")) return T.indigo;
    if (r.includes("standoff") || r.includes("entrench") || r.includes("polar")) return T.terracotta;
    if (r.includes("lock") || r.includes("stall")) return T.ochre;
    return T.stone;
  }

  function shortRegimeLabel(regime) {
    const r = String(regime || "").toLowerCase();
    if (r.includes("synth")) return "Synthesis";
    if (r.includes("settled") || r.includes("consens")) return "Consensus";
    if (r.includes("explor")) return "Explore";
    if (r.includes("standoff") || r.includes("entrench")) return "Standoff";
    if (r.includes("lock")) return "Lock-in";
    return U.trunc(String(regime || "Phase"), 9);
  }

  function archetypeColor(archetype, isOrtho, isProcedural, T) {
    if (isProcedural) return T.stone;
    if (isOrtho) return T.aubergine;
    const a = String(archetype || "").toLowerCase();
    if (a.includes("anchor")) return T.indigo;
    if (a.includes("broker") || a.includes("synth")) return T.viridian;
    if (a.includes("conced") || a.includes("co-opt")) return T.ochre;
    if (a.includes("dissent")) return T.terracotta;
    return T.stone;
  }

  function catalystColor(catType, T) {
    const c = String(catType || "").toLowerCase();
    if (c.includes("synth")) return T.viridian;
    if (c.includes("bridge") || c.includes("coalit")) return T.indigo;
    if (c.includes("pivot") || c.includes("agenda")) return T.terracotta;
    return T.ochre;
  }

  function prepareNarrativeData(bundle, state) {
    const T = Svg.THEME;
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const nar = (b.lenses && b.lenses.narrative) || {};
    const profMap = Glyphs.buildSpeakerProfileMap(b);
    const profByName = new Map();
    profMap.forEach((p) => {
      if (p && p.name != null) profByName.set(String(p.name), p);
    });

    const focusSet = U.normalizeFocus(st.focus);
    const time = U.resolveTime(b, st);
    const onFocusSpeaker = typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null;
    const selectRound =
      typeof st.onSelectRound === "function"
        ? st.onSelectRound
        : typeof st.onSeekRound === "function"
          ? st.onSeekRound
          : null;

    const rawProfiles = Array.isArray(nar.speaker_profiles) ? nar.speaker_profiles : [];
    const profileById = new Map();
    const profileByName = new Map();
    const profiles = rawProfiles.map((p, idx) => {
      const sid = p.speaker_id != null ? Number(p.speaker_id) : idx;
      const name = String(p.speaker || "Speaker " + idx);
      const shortName = String(p.short_speaker || U.trunc(name, 11));
      const gp = profMap.get(sid) || profByName.get(name) || {};
      const isProcedural = Boolean(gp.isProcedural);
      const isOrtho = Boolean(p.is_orthogonal || gp.isOrthogonal);
      const glyphRole = isProcedural
        ? "Procedural"
        : isOrtho
          ? "Orthogonal"
          : gp.triadRole || "Consensus";
      const archetype = String(p.archetype || "Peripheral Holdout");
      const col = archetypeColor(archetype, isOrtho, isProcedural, T);
      const focused = focusSet.has(sid);
      const dimmed = focusSet.size > 0 && !focused;
      const item = {
        sid,
        idx,
        name,
        shortName,
        concession: U.safeNum(p.concession, 0),
        influencePct: U.safeNum(p.influence_pct, 0),
        nnlsWeightPct: U.safeNum(p.nnls_weight_pct, 0),
        vocabOverlapPct: U.safeNum(p.vocab_overlap_pct, 0),
        sinThetaPct: U.safeNum(p.sin_theta_pct, 0),
        isOrtho,
        isProcedural,
        falseConsensus: Boolean(p.false_consensus),
        archetype,
        glyphRole,
        color: col,
        prof: gp,
        signatureTerms: Array.isArray(p.signature_terms) ? p.signature_terms.filter(Boolean) : [],
        focused,
        dimmed,
      };
      profileById.set(sid, item);
      profileByName.set(name, item);
      return item;
    });

    const medConcession = U.safeNum(nar.med_concession, 0);
    const medInfluence = U.safeNum(nar.med_influence, 0);
    const midKStar = U.safeNum(nar.mid_k_star, 1);
    const midVelocity = U.safeNum(nar.mid_velocity, 0);

    const transfers = (Array.isArray(nar.concept_transfers) ? nar.concept_transfers : []).map(
      (tr, idx) => ({
        idx,
        round: tr.round != null ? tr.round : idx + 1,
        roundIdx: tr.round_idx != null ? Number(tr.round_idx) : idx,
        roundLabel: fmtRound(tr.round, tr.round_idx != null ? Number(tr.round_idx) : idx),
        fromSpeaker: String(tr.from_speaker || "—"),
        toSpeaker: String(tr.to_speaker || "—"),
        fromShort: String(tr.from_short || U.trunc(tr.from_speaker || "—", 10)),
        toShort: String(tr.to_short || U.trunc(tr.to_speaker || "—", 10)),
        fromId: tr.from_speaker_id != null ? Number(tr.from_speaker_id) : null,
        toId: tr.to_speaker_id != null ? Number(tr.to_speaker_id) : null,
        terms: Array.isArray(tr.terms) ? tr.terms.filter(Boolean) : [],
        score: U.safeNum(tr.score, 0),
      })
    );

    const phaseRounds = (Array.isArray(nar.phase_rounds) ? nar.phase_rounds : []).map((pr, idx) => ({
      idx,
      round: pr.round != null ? pr.round : idx + 1,
      roundIdx: pr.round_idx != null ? Number(pr.round_idx) : idx,
      roundLabel: fmtRound(pr.round, pr.round_idx != null ? Number(pr.round_idx) : idx),
      kStar: U.safeNum(pr.k_star, 0),
      deltaK: U.safeNum(pr.delta_k_star, 0),
      velocity: U.safeNum(pr.velocity, 0),
      rotationDeg: U.safeNum(pr.rotation_deg, 0),
      isPivot: Boolean(pr.is_pivot),
      regime: String(pr.regime || "Phase"),
      dominantTerms: Array.isArray(pr.dominant_terms) ? pr.dominant_terms.filter(Boolean) : [],
      surgeTerms: Array.isArray(pr.surge_terms) ? pr.surge_terms.filter(Boolean) : [],
    }));

    const catalysts = (Array.isArray(nar.catalyst_events) ? nar.catalyst_events : []).map(
      (ce, idx) => {
        const sid = ce.speaker_id != null ? Number(ce.speaker_id) : null;
        const matched =
          (sid != null ? profileById.get(sid) : null) ||
          profileByName.get(String(ce.speaker || "")) ||
          null;
        return {
          idx,
          mark: badgeMark(idx),
          round: ce.round != null ? ce.round : idx + 1,
          roundIdx: ce.round_idx != null ? Number(ce.round_idx) : idx,
          roundLabel: fmtRound(ce.round, ce.round_idx != null ? Number(ce.round_idx) : idx),
          speaker: String(ce.speaker || "Speaker"),
          shortSpeaker: String(ce.short_speaker || U.trunc(ce.speaker || "Speaker", 14)),
          sid,
          catalystType: String(ce.catalyst_type || "Catalyst Turn"),
          deltaK: U.safeNum(ce.delta_k_star, 0),
          rotationDeg: U.safeNum(ce.rotation_deg, 0),
          bridgedCamps: String(ce.bridged_camps || ""),
          bridgeTerms: Array.isArray(ce.bridge_terms) ? ce.bridge_terms.filter(Boolean) : [],
          claim: String(ce.claim || ""),
          score: U.safeNum(ce.score, 0),
          profile: matched,
        };
      }
    );

    const anchors = profiles
      .filter((p) => p.archetype.toLowerCase().includes("anchor"))
      .sort((a, b) => b.influencePct - a.influencePct);
    const topAnchor =
      anchors[0] ||
      profiles.slice().sort((a, b) => b.influencePct - a.influencePct)[0] ||
      null;

    let peakPhase = null;
    for (let i = 0; i < phaseRounds.length; i++) {
      if (!peakPhase || phaseRounds[i].velocity > peakPhase.velocity) {
        peakPhase = phaseRounds[i];
      }
    }

    return {
      bundle: b,
      meta,
      profiles,
      profileById,
      medConcession,
      medInfluence,
      midKStar,
      midVelocity,
      transfers,
      phaseRounds,
      catalysts,
      topAnchor,
      peakPhase,
      focusSet,
      time,
      onFocusSpeaker,
      selectRound,
    };
  }

  function renderInfluenceQuadrantPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || prepareNarrativeData(bundle, state);
    const w = Math.max(260, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 580));
    const h = Math.max(220, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 520));
    const padX = cfg.inBroadsheet ? 0 : 12;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(200, w - padX * 2);
    const isPaper = T.name === "paper";

    const showKey = cfg.showKey != null ? Boolean(cfg.showKey) : h >= 390 && innerW >= 340;
    const keyH = showKey ? 82 : 0;
    const px0 = innerX + 46;
    const py0 = padY + 18;
    const pw = Math.max(140, innerW - 58);
    const ph = Math.max(120, h - py0 - 34 - keyH - padY);

    if (!data.profiles.length) {
      panel.mountFrame("inf-empty:" + T.name + ":" + U.r2(w) + "x" + U.r2(h), (frame) => {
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
          "No speaker influence profiles available"
        );
      });
      panel.clearInk();
      panel.pruneEntities([]);
      return;
    }

    const xs = data.profiles.map((p) => p.concession);
    const ys = data.profiles.map((p) => p.influencePct);
    const rawMinX = Math.min(data.medConcession, ...xs);
    const rawMaxX = Math.max(data.medConcession, ...xs);
    const rawMinY = Math.min(data.medInfluence, ...ys);
    const rawMaxY = Math.max(data.medInfluence, ...ys);
    const spanX = Math.max(0.6, rawMaxX - rawMinX);
    const spanY = Math.max(6, rawMaxY - rawMinY);
    const minX = Math.max(0, rawMinX - spanX * 0.16);
    const maxX = rawMaxX + spanX * 0.24;
    const minY = Math.max(0, rawMinY - spanY * 0.18);
    const maxY = rawMaxY + spanY * 0.22;

    const sx = (v) => px0 + ((v - minX) / (maxX - minX || 1)) * pw;
    const sy = (v) => py0 + ph - ((v - minY) / (maxY - minY || 1)) * ph;
    const mx = U.clamp(sx(data.medConcession), px0, px0 + pw);
    const my = U.clamp(sy(data.medInfluence), py0, py0 + ph);

    const frameSig = [
      "infquad",
      T.name,
      U.r2(w),
      U.r2(h),
      U.r2(minX),
      U.r2(maxX),
      U.r2(minY),
      U.r2(maxY),
    ].join("|");

    panel.mountFrame(frameSig, (frame) => {
      const washOp = isPaper ? 0.52 : 0.36;
      el(frame, "rect", {
        x: U.r2(px0),
        y: U.r2(py0),
        width: U.r2(Math.max(0, mx - px0)),
        height: U.r2(Math.max(0, my - py0)),
        fill: T.indigoSoft,
        "fill-opacity": washOp,
      });
      el(frame, "rect", {
        x: U.r2(mx),
        y: U.r2(py0),
        width: U.r2(Math.max(0, px0 + pw - mx)),
        height: U.r2(Math.max(0, my - py0)),
        fill: T.viridianSoft,
        "fill-opacity": washOp,
      });
      el(frame, "rect", {
        x: U.r2(mx),
        y: U.r2(my),
        width: U.r2(Math.max(0, px0 + pw - mx)),
        height: U.r2(Math.max(0, py0 + ph - my)),
        fill: T.ochreSoft,
        "fill-opacity": washOp,
      });
      el(frame, "rect", {
        x: U.r2(px0),
        y: U.r2(my),
        width: U.r2(Math.max(0, mx - px0)),
        height: U.r2(Math.max(0, py0 + ph - my)),
        fill: T.stoneSoft,
        "fill-opacity": isPaper ? 0.56 : 0.4,
      });

      const xTicks = U.niceTicks(minX, maxX, 5);
      for (let i = 0; i < xTicks.length; i++) {
        const tv = xTicks[i];
        const gx = sx(tv);
        if (gx < px0 - 1 || gx > px0 + pw + 1) continue;
        el(frame, "line", {
          x1: U.r2(gx),
          y1: U.r2(py0),
          x2: U.r2(gx),
          y2: U.r2(py0 + ph),
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(gx),
            y: U.r2(py0 + ph + 13),
            "text-anchor": "middle",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 8.0,
          },
          U.fmt(tv, 1)
        );
      }

      const yTicks = U.niceTicks(minY, maxY, 5);
      for (let i = 0; i < yTicks.length; i++) {
        const tv = yTicks[i];
        const gy = sy(tv);
        if (gy < py0 - 1 || gy > py0 + ph + 1) continue;
        el(frame, "line", {
          x1: U.r2(px0),
          y1: U.r2(gy),
          x2: U.r2(px0 + pw),
          y2: U.r2(gy),
          stroke: T.ruleSoft,
          "stroke-width": 0.65,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(px0 - 6),
            y: U.r2(gy + 3),
            "text-anchor": "end",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 8.0,
          },
          Math.round(tv) + "%"
        );
      }

      el(frame, "line", {
        x1: U.r2(mx),
        y1: U.r2(py0),
        x2: U.r2(mx),
        y2: U.r2(py0 + ph),
        stroke: T.inkMuted,
        "stroke-width": 0.95,
        "stroke-dasharray": "3 3",
      });
      el(frame, "line", {
        x1: U.r2(px0),
        y1: U.r2(my),
        x2: U.r2(px0 + pw),
        y2: U.r2(my),
        stroke: T.inkMuted,
        "stroke-width": 0.95,
        "stroke-dasharray": "3 3",
      });

      el(
        frame,
        "text",
        {
          x: U.r2(U.clamp(mx + 4, px0 + 4, px0 + pw - 52)),
          y: U.r2(py0 + ph - 4),
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.3,
        },
        "med " + U.fmt(data.medConcession, 2)
      );
      el(
        frame,
        "text",
        {
          x: U.r2(px0 + pw - 5),
          y: U.r2(U.clamp(my - 4, py0 + 18, py0 + ph - 14)),
          "text-anchor": "end",
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.3,
        },
        "med " + U.fmt(data.medInfluence, 1) + "%"
      );

      el(frame, "rect", {
        x: U.r2(px0),
        y: U.r2(py0),
        width: U.r2(pw),
        height: U.r2(ph),
        fill: "none",
        stroke: T.rule,
        "stroke-width": 0.8,
      });

      const qFs = 8.4;
      if (mx - px0 > 74 && my - py0 > 22) {
        el(
          frame,
          "text",
          {
            x: U.r2(px0 + 8),
            y: U.r2(py0 + 14),
            fill: T.indigo,
            "font-family": T.fontSans,
            "font-size": qFs,
            "font-weight": 700,
          },
          "FRAMING ANCHORS"
        );
      }
      if (px0 + pw - mx > 74 && my - py0 > 22) {
        el(
          frame,
          "text",
          {
            x: U.r2(px0 + pw - 8),
            y: U.r2(py0 + 14),
            "text-anchor": "end",
            fill: T.viridian,
            "font-family": T.fontSans,
            "font-size": qFs,
            "font-weight": 700,
          },
          "BRIDGE BROKERS"
        );
      }
      if (px0 + pw - mx > 86 && py0 + ph - my > 22) {
        el(
          frame,
          "text",
          {
            x: U.r2(px0 + pw - 8),
            y: U.r2(py0 + ph - 8),
            "text-anchor": "end",
            fill: T.ochre,
            "font-family": T.fontSans,
            "font-size": qFs,
            "font-weight": 700,
          },
          "CO-OPTED CONCEDERS"
        );
      }
      if (mx - px0 > 84 && py0 + ph - my > 22) {
        el(
          frame,
          "text",
          {
            x: U.r2(px0 + 8),
            y: U.r2(py0 + ph - 8),
            fill: T.stone,
            "font-family": T.fontSans,
            "font-size": qFs,
            "font-weight": 700,
          },
          "SILENT / PERIPHERAL"
        );
      }

      el(
        frame,
        "text",
        {
          x: U.r2(px0 + pw / 2),
          y: U.r2(py0 - 6),
          "text-anchor": "middle",
          fill: T.indigo,
          "font-family": T.fontMono,
          "font-size": 8.0,
          "font-weight": 700,
        },
        "↑ Higher Deliberative Influence (%)"
      );
      el(
        frame,
        "text",
        {
          x: U.r2(px0 + pw / 2),
          y: U.r2(py0 + ph + 26),
          "text-anchor": "middle",
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.1,
          "font-weight": 600,
        },
        "← Holds Frame (Low Concession)  ·  Yields / Concedes (High Concession) →"
      );

      if (showKey) {
        Glyphs.drawLupiGlyphKey(frame, innerX, py0 + ph + 35, innerW, {
          arcLabel: "Outer arc = Prior anchoring",
          auraLabel: "Halo = Evidence uptake",
          stateLabel: "✦ = Orthogonal Dissenter · ✧ = Procedural Chair",
          showRoles: true,
          showProcedural: true,
        });
      }
    });

    panel.clearInk();
    const medConcX = U.clamp(mx + 4, px0 + 4, px0 + pw - 56);
    const medConcY = py0 + ph - 4;
    const medInfY = U.clamp(my - 4, py0 + 18, py0 + ph - 14);
    const obstacles = [
      { x: px0 + 4, y: py0 + 2, w: 118, h: 18 },
      { x: px0 + pw - 118, y: py0 + 2, w: 114, h: 18 },
      { x: px0 + pw - 134, y: py0 + ph - 20, w: 130, h: 18 },
      { x: px0 + 4, y: py0 + ph - 20, w: 120, h: 18 },
      { x: medConcX - 2, y: medConcY - 12, w: 56, h: 14 },
      { x: px0 + pw - 64, y: medInfY - 11, w: 62, h: 14 },
    ];
    const labelInputs = [];
    const activeIds = [];
    const drawOrder = data.profiles
      .slice()
      .sort((a, b) => Number(a.focused) - Number(b.focused) || a.influencePct - b.influencePct);

    for (let i = 0; i < drawOrder.length; i++) {
      const p = drawOrder[i];
      const gx = U.clamp(sx(p.concession), px0 + 8, px0 + pw - 8);
      const gy = U.clamp(sy(p.influencePct), py0 + 8, py0 + ph - 8);
      const eid = "nar:" + p.sid;
      activeIds.push(eid);
      obstacles.push({ x: gx - 11, y: gy - 11, w: 22, h: 22 });

      const lblText =
        data.profiles.length <= 9
          ? U.trunc(p.shortName, 11) + " · " + Math.round(p.influencePct) + "%"
          : U.trunc(p.shortName, 10);
      const lblW = Math.ceil(U.approxTextWidth(lblText, 8.5, false) + 10);
      labelInputs.push({
        item: p,
        text: lblText,
        ax: gx,
        ay: gy,
        w: lblW,
        h: 16,
        priority: (p.focused ? 100 : 0) + (p.isOrtho ? 24 : 0) + p.influencePct,
      });

      const cKey = [T.name, p.color, p.glyphRole, p.focused ? 1 : 0, p.dimmed ? 1 : 0].join(":");
      panel.syncEntity(eid, { x: gx, y: gy, contentKey: cKey }, (g) => {
        const wrap = el(g, "g", { opacity: p.dimmed ? 0.24 : 1 });
        if (p.focused) {
          el(wrap, "circle", {
            cx: 0,
            cy: 0,
            r: 13.5,
            fill: "none",
            stroke: p.color,
            "stroke-width": 1.35,
            "stroke-dasharray": "2.5 2",
          });
        }
        Glyphs.drawVoiceGlyph(wrap, {
          cx: 0,
          cy: 0,
          role: p.glyphRole,
          isProcedural: p.isProcedural,
          anchoringNorm: p.prof.anchoringNorm != null ? p.prof.anchoringNorm : 0.45,
          uptakeNorm: p.prof.uptakeNorm != null ? p.prof.uptakeNorm : 0.42,
          active: true,
          r2: null,
          lowConfidence: false,
          baseRadius: p.focused ? 6.2 : 5.4,
          color: p.color,
          entityId: p.sid,
          onClick: data.onFocusSpeaker
            ? (e) => data.onFocusSpeaker(p.sid, !!(e && e.shiftKey))
            : null,
        });
      });
    }

    const solved = Glyphs.solveBoxLabels(
      labelInputs,
      { x: px0 + 6, y: py0 + 20, w: pw - 14, h: Math.max(40, ph - 40) },
      obstacles
    );

    panel.appendInk("inf-labels", (slot) => {
      for (let i = 0; i < solved.length; i++) {
        const s = solved[i];
        const p = s.item;
        const b = s.box;
        const cx = b.x + b.w / 2;
        const cy = b.y + b.h / 2;
        const dist = Math.hypot(cx - s.ax, cy - s.ay);
        const edgeX = U.clamp(s.ax, b.x + 2, b.x + b.w - 2);
        const edgeY = U.clamp(s.ay, b.y + 2, b.y + b.h - 2);
        const lg = el(slot, "g", { opacity: p.dimmed ? 0.25 : 1 });
        if (dist > 14) {
          Glyphs.curvedLeader(lg, s.ax, s.ay, edgeX, edgeY, p.color);
        }
        el(lg, "rect", {
          x: U.r2(b.x),
          y: U.r2(b.y),
          width: U.r2(b.w),
          height: U.r2(b.h),
          rx: 2,
          fill: T.paper,
          "fill-opacity": 0.9,
          stroke: p.focused ? p.color : T.ruleSoft,
          "stroke-width": p.focused ? 1.0 : 0.65,
        });
        const tAttrs = {
          x: U.r2(b.x + b.w / 2),
          y: U.r2(b.y + b.h / 2),
          dy: "0.34em",
          "text-anchor": "middle",
          fill: p.focused ? T.inkStrong : T.ink,
          "font-family": T.fontSans,
          "font-size": 8.4,
          "font-weight": p.focused || p.isOrtho ? 700 : 600,
        };
        if (data.onFocusSpeaker) {
          tAttrs.className = "k-hit";
          tAttrs.onClick = (e) => data.onFocusSpeaker(p.sid, !!(e && e.shiftKey));
        }
        el(lg, "text", tAttrs, s.text);
      }
    });

    panel.pruneEntities(activeIds);
  }

  function renderConceptTransfersPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || prepareNarrativeData(bundle, state);
    const w = Math.max(260, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 580));
    const h = Math.max(220, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 520));
    const padX = cfg.inBroadsheet ? 0 : 12;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(200, w - padX * 2);
    const innerH = Math.max(180, h - padY * 2);

    const topH = Math.round(innerH * 0.46);
    const botY = padY + topH + 12;
    const botH = Math.max(100, padY + innerH - botY);

    panel.mountFrame("transfers:" + T.name + ":" + U.r2(w) + "x" + U.r2(h), (frame) => {
      el(frame, "line", {
        x1: U.r2(innerX),
        y1: U.r2(botY - 6),
        x2: U.r2(innerX + innerW),
        y2: U.r2(botY - 6),
        stroke: T.rule,
        "stroke-width": 0.85,
      });
    });

    panel.clearInk();
    panel.pruneEntities([]);

    panel.appendInk("phase-and-transfers", (slot) => {
      const prs = data.phaseRounds;
      if (prs.length) {
        const cx0 = innerX + 36;
        const cy0 = padY + 34;
        const cw = Math.max(100, innerW - 74);
        const ch = Math.max(62, topH - 58);
        const nP = prs.length;
        const rx = (i) => (nP === 1 ? cx0 + cw / 2 : cx0 + (i / (nP - 1)) * cw);

        const kVals = prs.map((p) => p.kStar);
        const vVals = prs.map((p) => p.velocity);
        const kMax = Math.max(1.5, data.midKStar * 1.25, ...kVals) * 1.12;
        const vMax = Math.max(0.25, data.midVelocity * 1.3, ...vVals) * 1.16;
        const ryK = (v) => cy0 + ch - (U.clamp(v, 0, kMax) / (kMax || 1)) * ch;
        const ryV = (v) => cy0 + ch - (U.clamp(v, 0, vMax) / (vMax || 1)) * ch;

        el(
          slot,
          "text",
          {
            x: U.r2(innerX),
            y: U.r2(padY + 11),
            fill: T.indigo,
            "font-family": T.fontMono,
            "font-size": 8.0,
            "font-weight": 700,
            "letter-spacing": "0.07em",
          },
          "PHASE REGIMES · K*(t) SOLID  &  VELOCITY DASHED"
        );
        el(
          slot,
          "text",
          {
            x: U.r2(innerX + innerW),
            y: U.r2(padY + 11),
            "text-anchor": "end",
            fill: T.ochre,
            "font-family": T.fontMono,
            "font-size": 7.8,
          },
          "mid K*=" + U.fmt(data.midKStar, 2) + " · mid v=" + U.fmt(data.midVelocity, 2)
        );

        const ribbonY = padY + 18;
        const ribbonH = 11;
        const segW = cw / Math.max(1, nP);
        let runStart = 0;
        for (let i = 0; i <= nP; i++) {
          const same = i < nP && prs[i].regime === prs[runStart].regime;
          if (!same && i > runStart) {
            const x1 = cx0 + runStart * segW;
            const x2 = cx0 + i * segW;
            const rCol = regimeColor(prs[runStart].regime, T);
            el(slot, "rect", {
              x: U.r2(x1 + 0.6),
              y: U.r2(ribbonY),
              width: U.r2(Math.max(2, x2 - x1 - 1.2)),
              height: ribbonH,
              fill: rCol,
              "fill-opacity": T.name === "paper" ? 0.16 : 0.24,
              stroke: rCol,
              "stroke-opacity": 0.48,
              "stroke-width": 0.6,
            });
            const bandW = x2 - x1;
            if (bandW >= 42) {
              const lbl = shortRegimeLabel(prs[runStart].regime);
              el(
                slot,
                "text",
                {
                  x: U.r2((x1 + x2) / 2),
                  y: U.r2(ribbonY + ribbonH / 2),
                  dy: "0.34em",
                  "text-anchor": "middle",
                  fill: rCol,
                  "font-family": T.fontMono,
                  "font-size": 7.1,
                  "font-weight": 700,
                },
                U.trunc(lbl, Math.max(5, Math.floor((bandW - 6) / 4.5)))
              );
            }
            runStart = i;
          }
        }

        for (let s = 0; s <= 3; s++) {
          const frac = s / 3;
          const yy = cy0 + ch - frac * ch;
          el(slot, "line", {
            x1: U.r2(cx0),
            y1: U.r2(yy),
            x2: U.r2(cx0 + cw),
            y2: U.r2(yy),
            stroke: T.ruleSoft,
            "stroke-width": 0.65,
          });
          el(
            slot,
            "text",
            {
              x: U.r2(cx0 - 6),
              y: U.r2(yy + 3),
              "text-anchor": "end",
              fill: T.indigo,
              "font-family": T.fontMono,
              "font-size": 7.7,
            },
            U.fmt(kMax * frac, 1)
          );
          el(
            slot,
            "text",
            {
              x: U.r2(cx0 + cw + 6),
              y: U.r2(yy + 3),
              fill: T.ochre,
              "font-family": T.fontMono,
              "font-size": 7.7,
            },
            U.fmt(vMax * frac, 2)
          );
        }

        const midKY = ryK(data.midKStar);
        el(slot, "line", {
          x1: U.r2(cx0),
          y1: U.r2(midKY),
          x2: U.r2(cx0 + cw),
          y2: U.r2(midKY),
          stroke: T.indigo,
          "stroke-opacity": 0.38,
          "stroke-width": 0.85,
          "stroke-dasharray": "2.5 2.5",
        });
        const midVY = ryV(data.midVelocity);
        el(slot, "line", {
          x1: U.r2(cx0),
          y1: U.r2(midVY),
          x2: U.r2(cx0 + cw),
          y2: U.r2(midVY),
          stroke: T.ochre,
          "stroke-opacity": 0.38,
          "stroke-width": 0.85,
          "stroke-dasharray": "2 3",
        });

        const nowPos = prs.findIndex((p) => p.roundIdx === data.time.nowIdx);
        if (nowPos >= 0) {
          const nx = rx(nowPos);
          el(slot, "line", {
            x1: U.r2(nx),
            y1: U.r2(cy0),
            x2: U.r2(nx),
            y2: U.r2(cy0 + ch),
            stroke: T.terracotta,
            "stroke-opacity": 0.45,
            "stroke-width": 1.0,
            "stroke-dasharray": "3 2",
          });
        }

        const kPts = prs.map((p, i) => [rx(i), ryK(p.kStar)]);
        const vPts = prs.map((p, i) => [rx(i), ryV(p.velocity)]);
        if (kPts.length >= 2) {
          el(slot, "path", {
            d: U.polylinePath(kPts),
            fill: "none",
            stroke: T.indigo,
            "stroke-width": 2.1,
            "stroke-linejoin": "round",
          });
        }
        if (vPts.length >= 2) {
          el(slot, "path", {
            d: U.polylinePath(vPts),
            fill: "none",
            stroke: T.ochre,
            "stroke-width": 1.75,
            "stroke-dasharray": "4.5 2.8",
            "stroke-linejoin": "round",
          });
        }

        for (let i = 0; i < prs.length; i++) {
          const pr = prs[i];
          const px = kPts[i][0];
          const pyK = kPts[i][1];
          const pyV = vPts[i][1];
          const clickAttrs = data.selectRound
            ? { className: "k-hit", onClick: () => data.selectRound(pr.roundIdx) }
            : {};
          if (pr.isPivot) {
            el(slot, "circle", {
              cx: U.r2(px),
              cy: U.r2(pyK),
              r: 6.4,
              fill: "none",
              stroke: T.terracotta,
              "stroke-width": 1.05,
              "stroke-opacity": 0.78,
            });
          }
          el(
            slot,
            "circle",
            Object.assign(
              {
                cx: U.r2(px),
                cy: U.r2(pyK),
                r: pr.isPivot ? 3.5 : 2.9,
                fill: pr.isPivot ? T.terracotta : T.indigo,
                stroke: T.paper,
                "stroke-width": 0.9,
              },
              clickAttrs
            )
          );
          el(slot, "rect", {
            x: U.r2(px - 2.3),
            y: U.r2(pyV - 2.3),
            width: 4.6,
            height: 4.6,
            fill: T.ochre,
            stroke: T.paper,
            "stroke-width": 0.75,
          });
        }

        const xIdx = nP <= 12 ? prs.map((_, i) => i) : U.sampleIndices(nP, 10, nowPos >= 0 ? [nowPos] : []);
        for (let i = 0; i < xIdx.length; i++) {
          const idx = xIdx[i];
          const pr = prs[idx];
          const tAttrs = {
            x: U.r2(rx(idx)),
            y: U.r2(cy0 + ch + 13),
            "text-anchor": "middle",
            fill: idx === nowPos ? T.inkStrong : T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.0,
            "font-weight": idx === nowPos ? 700 : 500,
          };
          if (data.selectRound) {
            tAttrs.className = "k-hit";
            tAttrs.onClick = () => data.selectRound(pr.roundIdx);
          }
          el(slot, "text", tAttrs, pr.roundLabel);
        }

        el(slot, "line", {
          x1: U.r2(cx0),
          y1: U.r2(cy0 + ch),
          x2: U.r2(cx0 + cw),
          y2: U.r2(cy0 + ch),
          stroke: T.inkMuted,
          "stroke-width": 0.8,
        });
        el(slot, "line", {
          x1: U.r2(cx0),
          y1: U.r2(cy0),
          x2: U.r2(cx0),
          y2: U.r2(cy0 + ch),
          stroke: T.indigo,
          "stroke-width": 0.85,
        });
        el(slot, "line", {
          x1: U.r2(cx0 + cw),
          y1: U.r2(cy0),
          x2: U.r2(cx0 + cw),
          y2: U.r2(cy0 + ch),
          stroke: T.ochre,
          "stroke-width": 0.85,
        });
      } else {
        el(
          slot,
          "text",
          {
            x: U.r2(innerX + innerW / 2),
            y: U.r2(padY + topH / 2),
            "text-anchor": "middle",
            fill: T.inkMuted,
            "font-family": T.fontSans,
            "font-size": 10.5,
          },
          "No phase regime trajectory available"
        );
      }

      el(slot, "line", {
        x1: U.r2(innerX),
        y1: U.r2(botY),
        x2: U.r2(innerX + innerW),
        y2: U.r2(botY),
        stroke: T.viridian,
        "stroke-width": 1.6,
      });
      el(
        slot,
        "text",
        {
          x: U.r2(innerX),
          y: U.r2(botY + 14),
          fill: T.viridian,
          "font-family": T.fontMono,
          "font-size": 8.2,
          "font-weight": 700,
          "letter-spacing": "0.08em",
        },
        "DIRECTED CONCEPT TRANSFERS (ROUND · SOURCE → TARGET)"
      );
      el(
        slot,
        "text",
        {
          x: U.r2(innerX + innerW),
          y: U.r2(botY + 14),
          "text-anchor": "end",
          fill: T.inkFaint,
          "font-family": T.fontMono,
          "font-size": 7.8,
        },
        "ADOPTION SCORE"
      );
      el(slot, "line", {
        x1: U.r2(innerX),
        y1: U.r2(botY + 20),
        x2: U.r2(innerX + innerW),
        y2: U.r2(botY + 20),
        stroke: T.rule,
        "stroke-width": 0.7,
      });

      const maxRows = Math.max(3, Math.min(6, Math.floor((botH - 22) / 28)));
      const rows = data.transfers.slice(0, maxRows);
      if (!rows.length) {
        el(
          slot,
          "text",
          {
            x: U.r2(innerX),
            y: U.r2(botY + 46),
            fill: T.inkMuted,
            "font-family": T.fontSans,
            "font-size": 9.8,
          },
          "No cross-speaker concept transfers detected"
        );
        return;
      }

      const maxScore = Math.max(0.2, ...rows.map((r) => r.score));
      const startY = botY + 22;
      const rowH = (botH - 24) / rows.length;
      const badgeW = 30;
      const arcColW = 30;
      const pairColX = innerX + badgeW + arcColW + 6;
      const pairColW = Math.min(148, Math.round(innerW * 0.28));
      const scoreColW = 74;
      const termColX = pairColX + pairColW + 8;
      const termColW = Math.max(76, innerX + innerW - termColX - scoreColW - 8);
      const termChars = Math.max(12, Math.floor(termColW / 5.1));

      for (let i = 0; i < rows.length; i++) {
        const tr = rows[i];
        const ry = startY + i * rowH;
        const cyRow = ry + rowH / 2;
        if (i > 0) {
          el(slot, "line", {
            x1: U.r2(innerX),
            y1: U.r2(ry),
            x2: U.r2(innerX + innerW),
            y2: U.r2(ry),
            stroke: T.ruleSoft,
            "stroke-width": 0.65,
          });
        }

        const involvesFocus =
          data.focusSet.size === 0 ||
          (tr.fromId != null && data.focusSet.has(tr.fromId)) ||
          (tr.toId != null && data.focusSet.has(tr.toId));
        const rowG = el(slot, "g", { opacity: involvesFocus ? 1 : 0.28 });

        const roundBadgeG = el(rowG, "g", {
          className: data.selectRound ? "k-hit" : null,
          onClick: data.selectRound ? () => data.selectRound(tr.roundIdx) : null,
        });
        const isNow = tr.roundIdx === data.time.nowIdx;
        el(roundBadgeG, "rect", {
          x: U.r2(innerX),
          y: U.r2(cyRow - 7.5),
          width: badgeW - 4,
          height: 15,
          rx: 2,
          fill: isNow ? T.indigoSoft : T.strataWarm,
          stroke: isNow ? T.indigo : T.rule,
          "stroke-width": 0.75,
        });
        el(
          roundBadgeG,
          "text",
          {
            x: U.r2(innerX + (badgeW - 4) / 2),
            y: U.r2(cyRow),
            dy: "0.34em",
            "text-anchor": "middle",
            fill: isNow ? T.indigo : T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.7,
            "font-weight": 700,
          },
          tr.roundLabel
        );

        const ax0 = innerX + badgeW + 3;
        const ax1 = innerX + badgeW + arcColW - 3;
        const srcProf = tr.fromId != null ? data.profileById.get(tr.fromId) : null;
        const dstProf = tr.toId != null ? data.profileById.get(tr.toId) : null;
        const arcCol = srcProf ? srcProf.color : T.indigo;
        el(rowG, "path", {
          d:
            "M " +
            U.r2(ax0) +
            " " +
            U.r2(cyRow + 2) +
            " Q " +
            U.r2((ax0 + ax1) / 2) +
            " " +
            U.r2(cyRow - 8) +
            " " +
            U.r2(ax1) +
            " " +
            U.r2(cyRow + 2),
          fill: "none",
          stroke: arcCol,
          "stroke-width": 1.25,
          "stroke-opacity": 0.85,
        });
        el(rowG, "circle", {
          cx: U.r2(ax0),
          cy: U.r2(cyRow + 2),
          r: 2.3,
          fill: arcCol,
        });
        el(rowG, "circle", {
          cx: U.r2(ax1),
          cy: U.r2(cyRow + 2),
          r: 2.3,
          fill: dstProf ? dstProf.color : T.viridian,
        });

        const pairAttrs = {
          x: U.r2(pairColX),
          y: U.r2(cyRow),
          dy: "0.34em",
          fill: T.inkStrong,
          "font-family": T.fontSans,
          "font-size": 9.1,
          "font-weight": 600,
        };
        if (data.onFocusSpeaker && tr.fromId != null) {
          pairAttrs.className = "k-hit";
          pairAttrs.onClick = (e) => data.onFocusSpeaker(tr.fromId, !!(e && e.shiftKey));
        }
        el(
          rowG,
          "text",
          pairAttrs,
          U.trunc(tr.fromShort, 9) + " → " + U.trunc(tr.toShort, 9)
        );

        const termStr = tr.terms.slice(0, 3).join(" · ") || "—";
        el(
          rowG,
          "text",
          {
            x: U.r2(termColX),
            y: U.r2(cyRow),
            dy: "0.34em",
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 8.0,
          },
          U.trunc(termStr, termChars)
        );

        const frac = U.clamp(tr.score / maxScore, 0, 1);
        const barW = 34;
        const barX = innerX + innerW - scoreColW;
        el(rowG, "rect", {
          x: U.r2(barX),
          y: U.r2(cyRow - 2.6),
          width: barW,
          height: 5.2,
          fill: T.ruleSoft,
        });
        el(rowG, "rect", {
          x: U.r2(barX),
          y: U.r2(cyRow - 2.6),
          width: U.r2(barW * frac),
          height: 5.2,
          fill: T.viridian,
        });
        el(
          rowG,
          "text",
          {
            x: U.r2(innerX + innerW - 1),
            y: U.r2(cyRow),
            dy: "0.34em",
            "text-anchor": "end",
            fill: T.viridian,
            "font-family": T.fontMono,
            "font-size": 8.6,
            "font-weight": 700,
          },
          U.fmt(tr.score, 2)
        );
      }
    });
  }

  function renderCatalystsPanel(panel, bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const data = cfg.prepared || prepareNarrativeData(bundle, state);
    const w = Math.max(260, U.safeNum(panel && panel.rect ? panel.rect.width : cfg.width, 1120));
    const h = Math.max(160, U.safeNum(panel && panel.rect ? panel.rect.height : cfg.height, 300));
    const padX = cfg.inBroadsheet ? 0 : 12;
    const padY = cfg.inBroadsheet ? 0 : 8;
    const innerX = padX;
    const innerW = Math.max(200, w - padX * 2);
    const events = data.catalysts.slice(0, 5);

    panel.mountFrame("cats:" + T.name + ":" + U.r2(w) + "x" + U.r2(h) + ":" + events.length, (frame) => {
      if (!events.length) {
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
          "No catalyst turns detected in this deliberation"
        );
      }
    });

    panel.clearInk();
    if (!events.length) {
      panel.pruneEntities([]);
      return;
    }

    const nCards = events.length;
    const colGap = nCards >= 4 ? 20 : 24;
    const cardW = (innerW - colGap * (nCards - 1)) / nCards;
    const cardY = padY + 4;
    const cardH = Math.max(135, h - cardY - padY);
    const activeIds = [];

    panel.appendInk("cat-dividers", (slot) => {
      for (let i = 1; i < nCards; i++) {
        const dx = innerX + i * (cardW + colGap) - colGap / 2;
        el(slot, "line", {
          x1: U.r2(dx),
          y1: U.r2(cardY + 4),
          x2: U.r2(dx),
          y2: U.r2(cardY + cardH - 6),
          stroke: T.rule,
          "stroke-width": 0.75,
        });
      }
    });

    for (let idx = 0; idx < nCards; idx++) {
      const ce = events[idx];
      const x0 = innerX + idx * (cardW + colGap);
      const accent = catalystColor(ce.catalystType, T);
      const eid = "cat:" + idx;
      activeIds.push(eid);
      const dimmed = data.focusSet.size > 0 && ce.sid != null && !data.focusSet.has(ce.sid);

      const cKey = [
        T.name,
        ce.roundLabel,
        ce.catalystType,
        ce.shortSpeaker,
        U.r2(cardW),
        U.r2(cardH),
        dimmed ? 1 : 0,
      ].join("|");

      panel.syncEntity(eid, { x: x0, y: cardY, contentKey: cKey }, (g) => {
        const clickAttrs = data.selectRound
          ? { className: "k-hit", onClick: () => data.selectRound(ce.roundIdx) }
          : data.onFocusSpeaker && ce.sid != null
            ? {
                className: "k-hit",
                onClick: (e) => data.onFocusSpeaker(ce.sid, !!(e && e.shiftKey)),
              }
            : {};
        const cg = el(g, "g", Object.assign({ opacity: dimmed ? 0.3 : 1 }, clickAttrs));

        el(cg, "line", {
          x1: 0,
          y1: 0,
          x2: U.r2(cardW),
          y2: 0,
          stroke: accent,
          "stroke-width": 2.2,
        });

        const headTxt = ce.mark + "  " + ce.roundLabel + " · " + ce.catalystType.toUpperCase();
        el(
          cg,
          "text",
          {
            x: 0,
            y: 16,
            fill: accent,
            "font-family": T.fontMono,
            "font-size": 8.4,
            "font-weight": 700,
            "letter-spacing": "0.05em",
          },
          U.trunc(headTxt, Math.max(14, Math.floor(cardW / 5.4)))
        );

        const spkY = 34;
        const prof = ce.profile;
        Glyphs.drawVoiceGlyph(cg, {
          cx: 7,
          cy: spkY - 3,
          role: prof ? prof.glyphRole : "Consensus",
          isProcedural: prof ? prof.isProcedural : false,
          anchoringNorm: prof && prof.prof && prof.prof.anchoringNorm != null ? prof.prof.anchoringNorm : 0.45,
          uptakeNorm: 0.25,
          active: true,
          baseRadius: 4.0,
          color: prof ? prof.color : accent,
          showArc: false,
          showAura: false,
        });

        const roleLabel = prof ? prof.archetype : "Catalyst";
        el(
          cg,
          "text",
          {
            x: 18,
            y: spkY,
            fill: T.inkStrong,
            "font-family": T.fontSans,
            "font-size": 10.2,
            "font-weight": 700,
          },
          U.trunc(ce.shortSpeaker, Math.max(10, Math.floor((cardW - 22) / 6.2)))
        );
        el(
          cg,
          "text",
          {
            x: 18,
            y: spkY + 13,
            fill: T.inkMuted,
            "font-family": T.fontSans,
            "font-size": 8.5,
          },
          U.trunc(
            roleLabel + " · ΔK* " + (ce.deltaK >= 0 ? "+" : "") + U.fmt(ce.deltaK, 2),
            Math.max(14, Math.floor((cardW - 20) / 4.8))
          )
        );

        let cursorY = spkY + 29;
        const camps = ce.bridgedCamps || "Cross-camp pivot";
        el(
          cg,
          "text",
          {
            x: 0,
            y: U.r2(cursorY),
            fill: accent,
            "font-family": T.fontMono,
            "font-size": 7.9,
            "font-weight": 700,
          },
          U.trunc("↔ " + camps, Math.max(14, Math.floor(cardW / 5.0)))
        );
        cursorY += 13;
        const termsStr = ce.bridgeTerms.slice(0, 3).join(", ") || "—";
        el(
          cg,
          "text",
          {
            x: 0,
            y: U.r2(cursorY),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.9,
          },
          U.trunc("● Terms: " + termsStr, Math.max(14, Math.floor(cardW / 5.0)))
        );

        cursorY += 9;
        el(cg, "line", {
          x1: 0,
          y1: U.r2(cursorY),
          x2: U.r2(cardW * 0.45),
          y2: U.r2(cursorY),
          stroke: T.ruleSoft,
          "stroke-width": 0.9,
        });
        cursorY += 14;

        const footerY = cardH - 6;
        const quoteLead = 14.4;
        const availLines = Math.max(1, Math.min(8, Math.floor((footerY - 12 - cursorY) / quoteLead) + 1));
        const rawClaim = String(ce.claim || "Catalyst intervention recorded.")
          .replace(/^[“”"']+|[“”"']+$/g, "")
          .replace(/\s+/g, " ")
          .trim();
        const qLines = U.wrapText("“" + rawClaim + "”", cardW - 4, 10.0, availLines, false);
        for (let qi = 0; qi < qLines.length; qi++) {
          el(
            cg,
            "text",
            {
              x: 0,
              y: U.r2(cursorY + qi * quoteLead),
              fill: T.ink,
              "font-family": T.fontSerif,
              "font-style": "italic",
              "font-size": 10.0,
            },
            qLines[qi]
          );
        }

        el(
          cg,
          "text",
          {
            x: U.r2(cardW),
            y: U.r2(footerY),
            "text-anchor": "end",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.8,
          },
          "rot " + Math.round(ce.rotationDeg) + "° · score " + U.fmt(ce.score, 2)
        );
      });
    }

    panel.pruneEntities(activeIds);
  }

  function renderCore(bundle, state, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const st = state || {};
    const requestedCompact = String(cfg.density || "").trim().toLowerCase() === "compact";
    const requestedDossier = String(cfg.density || "").trim().toLowerCase() === "dossier";
    const width = Math.max(320, U.safeNum(cfg.width, 1200));
    const defaultH = requestedDossier ? 1080 : 760;
    const height = Math.max(240, U.safeNum(cfg.height, defaultH));
    const isDossier = requestedDossier || (!requestedCompact && height >= 940);
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "narrative" });

    if (T.paper && T.paper !== T.bg) {
      el(svg, "rect", {
        x: 0,
        y: 0,
        width: U.r2(width),
        height: U.r2(height),
        fill: T.paper,
      });
    }

    const data = prepareNarrativeData(bundle, st);
    const m = width >= 960 ? 40 : 22;
    const cw = width - m * 2;
    const dispute = String(data.meta.center_of_disagreement || "").trim();
    const titleBase = String(data.meta.title || "Deliberation").trim();
    const subtitle = dispute
      ? "Dispute Axis: " + dispute + "  —  " + U.trunc(titleBase, 38)
      : titleBase + "  ·  Framing Anchors, Regime Shifts & Verbatim Catalyst Turns";

    const kpis = [
      {
        label: "TRANSFERS",
        value: String(data.transfers.length),
        accent: T.indigo,
        valueColor: T.inkStrong,
      },
      {
        label: "CATALYSTS",
        value: String(data.catalysts.length),
        accent: T.terracotta,
        valueColor: data.catalysts.length > 0 ? T.terracotta : T.inkStrong,
      },
      {
        label: "TOP ANCHOR",
        value: data.topAnchor ? U.trunc(data.topAnchor.shortName, 9) : "—",
        accent: T.viridian,
        valueColor: T.viridian,
      },
      {
        label: "PEAK PHASE",
        value: data.peakPhase ? shortRegimeLabel(data.peakPhase.regime) : "—",
        accent: T.ochre,
        valueColor: data.peakPhase ? regimeColor(data.peakPhase.regime, T) : T.inkStrong,
      },
      {
        label: "VOICES",
        value: String(data.profiles.length),
        accent: T.aubergine,
        valueColor: T.inkStrong,
      },
    ];

    const domainTag = String(data.meta.domain || "DELIBERATION").toUpperCase();
    const mastBottom = Glyphs.drawMasthead(svg, width, {
      margin: m,
      plateId: "PLATE XII",
      domainTag: domainTag + " · NARRATIVE DYNAMICS",
      title: "Narrative Influence, Regimes & Catalysts",
      subtitle,
      metaRight: "N=" + data.profiles.length + " · T=" + data.phaseRounds.length + " ROUNDS",
      kpis,
      kpiCellWidth: width >= 1140 ? 102 : 88,
    });

    const colophonReserve = 40;
    const topY = mastBottom + 12;
    const availH = Math.max(200, height - topY - colophonReserve);

    const colGap = 28;
    const leftW = Math.round((cw - colGap) * 0.49);
    const rightW = cw - colGap - leftW;
    const leftX = m;
    const rightX = leftX + leftW + colGap;
    const divX = leftX + leftW + colGap / 2;
    const topAreaH = isDossier ? Math.round(availH * 0.655) : availH;

    el(svg, "line", {
      x1: U.r2(divX),
      y1: U.r2(topY + 6),
      x2: U.r2(divX),
      y2: U.r2(topY + topAreaH - 6),
      stroke: T.rule,
      "stroke-width": 0.75,
    });

    const topA = Glyphs.drawSectionHeader(
      svg,
      leftX,
      topY,
      leftW,
      "A",
      "Framing Anchors vs. Co-opted Conceders",
      "Concession vs. Influence % · Medians"
    );
    const panelA = PanelEngine.createLayeredPanel(svg, {
      id: "narrative-influence",
      x: leftX,
      y: topA,
      width: leftW,
      height: Math.max(180, topY + topAreaH - topA),
    });
    renderInfluenceQuadrantPanel(panelA, bundle, st, { prepared: data, inBroadsheet: true });

    const topB = Glyphs.drawSectionHeader(
      svg,
      rightX,
      topY,
      rightW,
      "B",
      "Phase Regimes & Concept Transfer Ledger",
      data.phaseRounds.length + " rounds · " + data.transfers.length + " directed transfers"
    );
    const panelB = PanelEngine.createLayeredPanel(svg, {
      id: "narrative-transfers",
      x: rightX,
      y: topB,
      width: rightW,
      height: Math.max(180, topY + topAreaH - topB),
    });
    renderConceptTransfersPanel(panelB, bundle, st, { prepared: data, inBroadsheet: true });

    if (isDossier) {
      const cGap = 14;
      const cTop = topY + topAreaH + cGap;
      const topC = Glyphs.drawSectionHeader(
        svg,
        leftX,
        cTop,
        cw,
        "C",
        "Verbatim Catalyst Turns & Bridge Excerpts",
        data.catalysts.length + " inflection turns · Bridged camps, vocabulary & verbatim quotes"
      );
      const panelC = PanelEngine.createLayeredPanel(svg, {
        id: "narrative-catalysts",
        x: leftX,
        y: topC,
        width: cw,
        height: Math.max(150, height - colophonReserve - topC),
      });
      renderCatalystsPanel(panelC, bundle, st, { prepared: data, inBroadsheet: true });
    }

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "PROVENANCE: Narrative concession vs. NNLS influence · Round phase regimes K*(t) & velocity · Verbatim catalyst bridge excerpts",
      "KLENS ARCHIVAL OBSERVATORY · PLATE XII"
    );

    return svg;
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    if (cfg.theme) {
      return Svg.withTheme(cfg.theme, () => renderCore(bundle, state, cfg));
    }
    return renderCore(bundle, state, cfg);
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("narrative", "influence_quadrant", renderInfluenceQuadrantPanel, {
      title: "Framing Anchors vs. Co-opted Conceders",
      letter: "A",
      rightNote: "CONCESSION vs. INFLUENCE",
      width: 620,
      height: 540,
    });
    Panels.register("narrative", "concept_transfers", renderConceptTransfersPanel, {
      title: "Phase Regimes & Concept Transfer Ledger",
      letter: "B",
      rightNote: "K*(t) · VELOCITY · TRANSFERS",
      width: 640,
      height: 540,
    });
    Panels.register("narrative", "catalysts", renderCatalystsPanel, {
      title: "Verbatim Catalyst Turns & Bridge Excerpts",
      letter: "C",
      rightNote: "CATALYST MARGINALIA",
      width: 1120,
      height: 340,
    });
  }

  return {
    render,
    renderInfluenceQuadrantPanel,
    renderConceptTransfersPanel,
    renderCatalystsPanel,
  };
});
