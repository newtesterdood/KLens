(function (root, factory) {
  const svgMod =
    root.KLensSvg || (typeof require === "function" ? require("./svg_dom.js") : null);
  const mod = factory(svgMod);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensGlyphs = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (Svg) {
  const U = Svg.util;
  const el = Svg.el;

  function isProceduralRole(role) {
    const r = String(role || "").toLowerCase();
    return (
      r.includes("proc") ||
      r.includes("facilitat") ||
      r.includes("chair") ||
      r.includes("moder")
    );
  }

  function canonicalRoleKey(role, isProcedural) {
    if (isProcedural || isProceduralRole(role)) return "procedural";
    const r = String(role || "Consensus").toLowerCase();
    if (r.includes("contra")) return "contrarian";
    if (r.includes("ortho")) return "orthogonal";
    if (r.includes("out")) return "outlier";
    return "consensus";
  }

  function roleColor(role, isProcedural) {
    const T = Svg.THEME;
    const key = canonicalRoleKey(role, isProcedural);
    if (key === "procedural") return T.stone;
    if (key === "contrarian") return T.terracotta;
    if (key === "orthogonal") return T.aubergine;
    if (key === "outlier") return T.ochre;
    return T.viridian;
  }

  function roleSoftColor(role, isProcedural) {
    const T = Svg.THEME;
    const key = canonicalRoleKey(role, isProcedural);
    if (key === "procedural") return T.stoneSoft;
    if (key === "contrarian") return T.terracottaSoft;
    if (key === "orthogonal") return T.aubergineSoft;
    if (key === "outlier") return T.ochreSoft;
    return T.viridianSoft;
  }

  function resolveProceduralState(speaker, geom, geomProfile) {
    const name = speaker && speaker.name != null ? String(speaker.name) : "";
    const g = geom || {};
    const gp = geomProfile || {};
    const procList = Array.isArray(g.procedural_facilitators) ? g.procedural_facilitators : [];
    const scoreMap =
      g.procedural_score && typeof g.procedural_score === "object" ? g.procedural_score : null;
    const rawScore =
      gp.procedural_score != null
        ? U.safeNum(gp.procedural_score, 0)
        : scoreMap && scoreMap[name] != null
          ? U.safeNum(scoreMap[name], 0)
          : speaker && speaker.procedural_score != null
            ? U.safeNum(speaker.procedural_score, 0)
            : 0;
    const extRoleRaw =
      (g.extended_roles && g.extended_roles[name]) ||
      gp.extended_role ||
      (speaker && speaker.triad_role) ||
      "";
    const tags = [];
    const tagSources = [
      g.layer2_tags && g.layer2_tags[name],
      gp.layer2_tags,
      speaker && speaker.layer2_tags,
    ];
    for (let i = 0; i < tagSources.length; i++) {
      const src = tagSources[i];
      if (!Array.isArray(src)) continue;
      for (let j = 0; j < src.length; j++) {
        const tag = String(src[j] || "").trim();
        if (tag && tags.indexOf(tag) === -1) tags.push(tag);
      }
    }
    const tagProcedural = tags.some((t) => isProceduralRole(t));
    const isProcedural =
      procList.indexOf(name) !== -1 ||
      isProceduralRole(extRoleRaw) ||
      tagProcedural ||
      rawScore >= 0.48;
    return {
      isProcedural,
      proceduralScore: U.clamp(rawScore, 0, 1),
      extendedRole: String(extRoleRaw || ""),
      layer2Tags: tags,
    };
  }

  function buildSpeakerProfileMap(bundle) {
    const T = Svg.THEME;
    const map = new Map();
    const b = bundle || {};
    const speakers = Array.isArray(b.speakers) ? b.speakers : [];
    const lenses = b.lenses || {};
    const triad = lenses.triad || {};
    const integrity = lenses.integrity || {};
    const geom = lenses.geometry || {};

    const triadAgents = Array.isArray(triad.agents) ? triad.agents : [];
    const integrityProfiles = Array.isArray(integrity.agent_profiles)
      ? integrity.agent_profiles
      : [];
    const geomProfiles = Array.isArray(geom.speaker_profiles) ? geom.speaker_profiles : [];

    const triadByName = new Map();
    const triadById = new Map();
    for (let i = 0; i < triadAgents.length; i++) {
      const a = triadAgents[i];
      if (!a) continue;
      if (a.speaker != null) triadByName.set(String(a.speaker), a);
      if (a.speaker_id != null) triadById.set(Number(a.speaker_id), a);
    }

    const intByName = new Map();
    const intById = new Map();
    for (let i = 0; i < integrityProfiles.length; i++) {
      const p = integrityProfiles[i];
      if (!p) continue;
      if (p.speaker != null) intByName.set(String(p.speaker), p);
      if (p.speaker_id != null) intById.set(Number(p.speaker_id), p);
    }

    const geomByName = new Map();
    for (let i = 0; i < geomProfiles.length; i++) {
      const gp = geomProfiles[i];
      if (gp && gp.speaker != null) geomByName.set(String(gp.speaker), gp);
    }

    const orthoName = triad.orthogonal_agent_detected || triad.orthogonal_agent || null;
    let maxAnchor = 2.5;
    let maxUptake = 1.8;
    for (let i = 0; i < integrityProfiles.length; i++) {
      const p = integrityProfiles[i] || {};
      const a = U.safeNum(p.anchoring_a, 0);
      const u = U.safeNum(p.uptake_u, 0);
      if (a > maxAnchor) maxAnchor = a;
      if (u > maxUptake) maxUptake = u;
    }

    const palette =
      Array.isArray(T.mineralPalette) && T.mineralPalette.length ? T.mineralPalette : T.palette;

    for (let idx = 0; idx < speakers.length; idx++) {
      const s = speakers[idx] || {};
      const id = s.id != null ? s.id : idx;
      const name = String(s.name != null ? s.name : "Speaker " + idx);
      const ta = triadById.get(Number(id)) || triadByName.get(name) || {};
      const ip = intById.get(Number(id)) || intByName.get(name) || {};
      const gp = geomByName.get(name) || {};

      const procInfo = resolveProceduralState(s, geom, gp);
      const triadRole = String(ta.role || s.base_triad_role || "Consensus");
      const isOrthogonal =
        canonicalRoleKey(triadRole, false) === "orthogonal" ||
        (orthoName != null && name === String(orthoName)) ||
        canonicalRoleKey(procInfo.extendedRole, false) === "orthogonal";

      const resolvedRole = procInfo.isProcedural
        ? "Procedural"
        : isOrthogonal && canonicalRoleKey(triadRole, false) === "consensus"
          ? "Orthogonal"
          : triadRole;

      const anchorRaw =
        ip.anchoring_a != null
          ? U.safeNum(ip.anchoring_a, 0)
          : U.safeNum(ta.d_local, 0.45) * 1.6;
      const uptakeRaw =
        ip.uptake_u != null
          ? U.safeNum(ip.uptake_u, 0)
          : U.safeNum(ta.transverse_decoupling, 0.35) * 1.4;
      const hasFit = ip.belief_fit_r2 != null || ip.r2 != null;
      const fitR2 = hasFit
        ? U.clamp(U.safeNum(ip.belief_fit_r2 != null ? ip.belief_fit_r2 : ip.r2, 0.4), 0, 1)
        : 0.4;

      map.set(id, {
        id,
        name,
        shortName: String(s.short_name || name),
        role: resolvedRole,
        triadRole,
        extendedRole: procInfo.extendedRole || resolvedRole,
        layer2Tags: procInfo.layer2Tags,
        isOrthogonal,
        isProcedural: procInfo.isProcedural,
        proceduralScore: procInfo.proceduralScore,
        anchoringRaw: anchorRaw,
        anchoringNorm: U.clamp(anchorRaw / maxAnchor, 0.08, 1.0),
        uptakeRaw,
        uptakeNorm: U.clamp(uptakeRaw / maxUptake, 0.08, 1.0),
        decoupling: U.clamp(U.safeNum(ta.transverse_decoupling, 0.35), 0, 1),
        archetype: String(ip.archetype || "Low-Signal Moderate"),
        r2: fitR2,
        lowConfidence: hasFit && fitR2 < 0.25,
        mineralColor: palette[idx % palette.length],
      });
    }

    return map;
  }

  function polarArcPath(cx, cy, r, startDeg, sweepDeg) {
    const x = U.safeNum(cx, 0);
    const y = U.safeNum(cy, 0);
    const rad = Math.max(0.5, U.safeNum(r, 1));
    const sweep = U.clamp(U.safeNum(sweepDeg, 42), 8, 354);
    const start = U.safeNum(startDeg, 0);
    const a0 = ((start - 90) * Math.PI) / 180;
    const a1 = ((start + sweep - 90) * Math.PI) / 180;
    const x0 = x + rad * Math.cos(a0);
    const y0 = y + rad * Math.sin(a0);
    const x1 = x + rad * Math.cos(a1);
    const y1 = y + rad * Math.sin(a1);
    const large = sweep > 180 ? 1 : 0;
    return (
      "M " +
      U.r2(x0) +
      " " +
      U.r2(y0) +
      " A " +
      U.r2(rad) +
      " " +
      U.r2(rad) +
      " 0 " +
      large +
      " 1 " +
      U.r2(x1) +
      " " +
      U.r2(y1)
    );
  }

  function fourPointStarPath(cx, cy, rOuter, rInner) {
    const x = U.safeNum(cx, 0);
    const y = U.safeNum(cy, 0);
    const ro = Math.max(1, U.safeNum(rOuter, 7));
    const ri = Math.max(0.4, U.safeNum(rInner, ro * 0.34));
    const pts = [];
    for (let i = 0; i < 8; i++) {
      const ang = (i * Math.PI) / 4 - Math.PI / 2;
      const rad = i % 2 === 0 ? ro : ri;
      pts.push(
        (i === 0 ? "M " : "L ") +
          U.r2(x + rad * Math.cos(ang)) +
          " " +
          U.r2(y + rad * Math.sin(ang))
      );
    }
    return pts.join(" ") + " Z";
  }

  function compassRosePath(cx, cy, rOuter, rInner) {
    const x = U.safeNum(cx, 0);
    const y = U.safeNum(cy, 0);
    const ro = Math.max(1, U.safeNum(rOuter, 7.5));
    const ri = Math.max(0.4, U.safeNum(rInner, ro * 0.32));
    const rDiag = ro * 0.66;
    const pts = [];
    for (let i = 0; i < 16; i++) {
      const ang = (i * Math.PI) / 8 - Math.PI / 2;
      const rad = i % 4 === 0 ? ro : i % 4 === 2 ? rDiag : ri;
      pts.push(
        (i === 0 ? "M " : "L ") +
          U.r2(x + rad * Math.cos(ang)) +
          " " +
          U.r2(y + rad * Math.sin(ang))
      );
    }
    return pts.join(" ") + " Z";
  }

  function drawVoiceGlyph(parent, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const cx = U.safeNum(cfg.cx, 0);
    const cy = U.safeNum(cfg.cy, 0);
    const role = cfg.role || "Consensus";
    const isProcedural = Boolean(cfg.isProcedural) || isProceduralRole(role);
    const roleKey = canonicalRoleKey(role, isProcedural);
    const anchoringNorm = U.clamp(U.safeNum(cfg.anchoringNorm, 0.4), 0, 1);
    const uptakeFallback = cfg.decoupling != null ? U.safeNum(cfg.decoupling, 0.4) : 0.4;
    const uptakeNorm = U.clamp(U.safeNum(cfg.uptakeNorm, uptakeFallback), 0, 1);
    const active = cfg.active !== false;
    const hasR2 = cfg.r2 != null && Number.isFinite(Number(cfg.r2));
    const lowConfidence = Boolean(cfg.lowConfidence) || (hasR2 && Number(cfg.r2) < 0.25);
    const warmupLocked = Boolean(cfg.warmupLocked);
    const baseRadius = Math.max(1.5, U.safeNum(cfg.baseRadius, 5.4));
    const col = cfg.color || roleColor(role, isProcedural);
    const showArc = cfg.showArc !== false;
    const showAura = cfg.showAura !== false;

    const interactive = !!(cfg.onClick || cfg.onMouseEnter || cfg.onMouseLeave || cfg.onMouseMove);
    const gAttrs = {
      className: interactive ? "k-voice-glyph k-hit" : "k-voice-glyph",
      "data-role": roleKey,
      "data-active": active ? "true" : "false",
      "data-confidence": lowConfidence ? "low" : "ok",
      "data-warmup": warmupLocked ? "locked" : "ready",
    };
    if (cfg.entityId != null) gAttrs["data-entity-id"] = String(cfg.entityId);
    if (lowConfidence) gAttrs.opacity = 0.52;
    if (cfg.onClick) gAttrs.onClick = cfg.onClick;
    if (cfg.onMouseEnter) gAttrs.onMouseEnter = cfg.onMouseEnter;
    if (cfg.onMouseLeave) gAttrs.onMouseLeave = cfg.onMouseLeave;
    if (cfg.onMouseMove) gAttrs.onMouseMove = cfg.onMouseMove;

    const g = el(parent, "g", gAttrs);
    const r = baseRadius * (0.86 + 0.36 * uptakeNorm);
    const arcR = r + 3.4;

    if (showAura && !lowConfidence && uptakeNorm >= 0.32) {
      el(g, "circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(r + 5.5 + 3.5 * uptakeNorm),
        fill: col,
        "fill-opacity": U.r2(0.08 + 0.08 * uptakeNorm),
      });
    }

    if (showArc) {
      el(g, "circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(arcR),
        fill: "none",
        stroke: warmupLocked ? T.stone : T.rule,
        "stroke-width": warmupLocked ? 0.95 : 0.75,
        "stroke-dasharray": "1.6 2.1",
        "stroke-opacity": warmupLocked ? 0.9 : 0.85,
      });
      if (!warmupLocked) {
        const sweep = 42 + 308 * anchoringNorm;
        el(g, "path", {
          d: polarArcPath(cx, cy, arcR, -sweep / 2, sweep),
          fill: "none",
          stroke: col,
          "stroke-width": active && !lowConfidence ? 1.45 : 1.0,
          "stroke-linecap": "round",
          "stroke-dasharray": lowConfidence ? "2.4 2.2" : null,
          "stroke-opacity": lowConfidence ? 0.6 : active ? 0.88 : 0.5,
        });
      }
    }

    if (roleKey === "procedural") {
      const procDash = !active || lowConfidence ? "2 1.5" : null;
      el(g, "path", {
        d: compassRosePath(cx, cy, r * 1.42, r * 0.44),
        fill: T.paper,
        stroke: col,
        "stroke-width": active && !lowConfidence ? 1.35 : 1.15,
        "stroke-linejoin": "round",
        "stroke-dasharray": procDash,
      });
      if (active && !lowConfidence) {
        el(g, "circle", {
          cx: U.r2(cx),
          cy: U.r2(cy),
          r: U.r2(Math.max(1.1, r * 0.24)),
          fill: col,
        });
      }
      return g;
    }

    const isSolid = active && !lowConfidence;
    const fillCol = isSolid ? col : T.paper;
    const strokeCol = isSolid ? T.paper : col;
    const sw = isSolid ? 1.1 : lowConfidence ? 1.35 : 1.5;
    const dash = isSolid ? null : lowConfidence ? "2.2 1.8" : "2 1.5";

    if (roleKey === "contrarian") {
      const h = r * 1.24;
      const w = r * 1.18;
      const pts =
        U.r2(cx) +
        "," +
        U.r2(cy - h) +
        " " +
        U.r2(cx + w) +
        "," +
        U.r2(cy + h * 0.72) +
        " " +
        U.r2(cx - w) +
        "," +
        U.r2(cy + h * 0.72);
      el(g, "polygon", {
        points: pts,
        fill: fillCol,
        stroke: strokeCol,
        "stroke-width": sw,
        "stroke-dasharray": dash,
      });
    } else if (roleKey === "orthogonal") {
      el(g, "path", {
        d: fourPointStarPath(cx, cy, r * 1.38, r * 0.44),
        fill: fillCol,
        stroke: strokeCol,
        "stroke-width": U.r2(sw * 0.9),
        "stroke-dasharray": dash,
      });
    } else if (roleKey === "outlier") {
      const d = r * 1.22;
      const pts =
        U.r2(cx) +
        "," +
        U.r2(cy - d) +
        " " +
        U.r2(cx + d) +
        "," +
        U.r2(cy) +
        " " +
        U.r2(cx) +
        "," +
        U.r2(cy + d) +
        " " +
        U.r2(cx - d) +
        "," +
        U.r2(cy);
      el(g, "polygon", {
        points: pts,
        fill: fillCol,
        stroke: strokeCol,
        "stroke-width": sw,
        "stroke-dasharray": dash,
      });
    } else {
      el(g, "circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(r),
        fill: fillCol,
        stroke: strokeCol,
        "stroke-width": sw,
        "stroke-dasharray": dash,
      });
    }

    return g;
  }

  function drawLupiGlyphKey(parent, x, y, w, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const px = U.safeNum(x, 0);
    const py = U.safeNum(y, 0);
    const pw = Math.max(260, U.safeNum(w, 600));
    const arcLabel = cfg.arcLabel || "Outer arc = Prior anchoring (closed = holdout)";
    const auraLabel = cfg.auraLabel || "Halo & size = Uptake / decoupling";
    const stateLabel =
      cfg.stateLabel || "Solid = Active · Hollow = Silent carry-forward · Ghost = Low R²";
    const showRoles = cfg.showRoles !== false;
    const showProcedural = cfg.showProcedural !== false;

    const g = el(parent, "g", { className: "k-glyph-key" });
    el(g, "line", {
      x1: U.r2(px),
      y1: U.r2(py),
      x2: U.r2(px + pw),
      y2: U.r2(py),
      stroke: T.rule,
      "stroke-width": 0.75,
    });
    el(
      g,
      "text",
      {
        x: U.r2(px),
        y: U.r2(py + 14),
        fill: T.inkMuted,
        "font-family": T.fontMono,
        "font-size": 8.2,
        "font-weight": 700,
        "letter-spacing": "0.1em",
      },
      "HOW TO READ THE VOICE GLYPH"
    );

    const gx = px + 30;
    const gy = py + 40;
    drawVoiceGlyph(g, {
      cx: gx,
      cy: gy,
      role: "Orthogonal",
      anchoringNorm: 0.72,
      uptakeNorm: 0.85,
      active: true,
      baseRadius: 7.4,
      color: T.aubergine,
    });

    const rx = showRoles ? px + Math.max(338, pw * 0.56) : px + pw;
    const noteMaxChars = Math.max(26, Math.floor((rx - 22 - (gx + 34)) / 4.8));
    const notes = [
      { py: gy - 12, px1: gx + 16, tx: gx + 34, ty: gy - 13, text: arcLabel },
      { py: gy + 1, px1: gx + 13, tx: gx + 34, ty: gy + 2, text: auraLabel },
      { py: gy + 14, px1: gx + 9, tx: gx + 34, ty: gy + 17, text: stateLabel },
    ];
    for (let i = 0; i < notes.length; i++) {
      const n = notes[i];
      el(g, "path", {
        d:
          "M " +
          U.r2(n.px1) +
          " " +
          U.r2(n.py) +
          " Q " +
          U.r2((n.px1 + n.tx) / 2) +
          " " +
          U.r2(n.ty) +
          " " +
          U.r2(n.tx - 4) +
          " " +
          U.r2(n.ty),
        fill: "none",
        stroke: T.inkFaint,
        "stroke-width": 0.75,
      });
      el(
        g,
        "text",
        {
          x: U.r2(n.tx),
          y: U.r2(n.ty + 3),
          fill: T.ink,
          "font-family": T.fontSans,
          "font-size": 9.0,
        },
        U.trunc(n.text, noteMaxChars)
      );
    }

    if (showRoles && rx < px + pw - 90) {
      el(g, "line", {
        x1: U.r2(rx - 14),
        y1: U.r2(py + 10),
        x2: U.r2(rx - 14),
        y2: U.r2(py + 60),
        stroke: T.ruleSoft,
        "stroke-width": 0.8,
      });
      el(
        g,
        "text",
        {
          x: U.r2(rx),
          y: U.r2(py + 14),
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.0,
          "font-weight": 700,
          "letter-spacing": "0.09em",
        },
        "ROLE SILHOUETTE"
      );

      const roles = [
        { role: "Consensus", label: "Consensus", col: T.viridian, isProcedural: false },
        { role: "Contrarian", label: "Contrarian", col: T.terracotta, isProcedural: false },
        { role: "Outlier", label: "Outlier", col: T.ochre, isProcedural: false },
        { role: "Orthogonal", label: "Orthogonal", col: T.aubergine, isProcedural: false },
      ];
      if (showProcedural) {
        roles.push({ role: "Procedural", label: "Procedural", col: T.stone, isProcedural: true });
      }

      const rightSpan = Math.max(140, px + pw - rx);
      const cols = roles.length > 4 && rightSpan >= 240 ? 3 : 2;
      const colW = rightSpan / cols;

      for (let idx = 0; idx < roles.length; idx++) {
        const item = roles[idx];
        const colIdx = idx % cols;
        const rowIdx = Math.floor(idx / cols);
        const ix = rx + colIdx * colW;
        const iy = py + 32 + rowIdx * 20;
        drawVoiceGlyph(g, {
          cx: ix + 6,
          cy: iy,
          role: item.role,
          isProcedural: item.isProcedural,
          anchoringNorm: 0.55,
          uptakeNorm: 0.2,
          active: true,
          baseRadius: 4.3,
          color: item.col,
          showArc: false,
          showAura: false,
        });
        el(
          g,
          "text",
          {
            x: U.r2(ix + 16),
            y: U.r2(iy + 3.2),
            fill: T.ink,
            "font-family": T.fontSans,
            "font-size": 9.0,
            "font-weight": 600,
          },
          item.label
        );
      }
    }

    return g;
  }

  function drawMasthead(svg, width, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const w = Math.max(320, U.safeNum(width, 1200));
    const m = U.safeNum(cfg.margin, 40);
    const plateId = cfg.plateId || "PLATE I";
    const domainTag = cfg.domainTag || "DELIBERATION";
    const title = cfg.title || "KLens Archival Observatory";
    const subtitle = cfg.subtitle || "";
    const metaRight = cfg.metaRight || "";
    const kpis = Array.isArray(cfg.kpis) ? cfg.kpis.filter(Boolean) : [];

    const g = el(svg, "g", { className: "k-masthead" });
    el(g, "line", {
      x1: U.r2(m),
      y1: 24,
      x2: U.r2(w - m),
      y2: 24,
      stroke: T.ruleHeavy,
      "stroke-width": 1.8,
    });

    el(
      g,
      "text",
      {
        x: U.r2(m),
        y: 40,
        fill: T.inkMuted,
        "font-family": T.fontMono,
        "font-size": 8.8,
        "font-weight": 700,
        "letter-spacing": "0.12em",
      },
      "KLENS ARCHIVAL OBSERVATORY  ·  " + plateId + "  ·  " + domainTag
    );

    if (metaRight) {
      el(
        g,
        "text",
        {
          x: U.r2(w - m),
          y: 40,
          "text-anchor": "end",
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.6,
          "letter-spacing": "0.06em",
        },
        metaRight
      );
    }

    const cellW = U.safeNum(cfg.kpiCellWidth, 104);
    const totalKpiW = kpis.length ? kpis.length * cellW : 0;
    const titleAvail = Math.max(180, w - m * 2 - totalKpiW - (totalKpiW ? 16 : 0));
    const maxTitleChars = Math.max(18, Math.floor(titleAvail / 12.2));
    const maxSubChars = Math.max(24, Math.floor(titleAvail / 6.2));

    el(
      g,
      "text",
      {
        x: U.r2(m),
        y: 72,
        fill: T.inkStrong,
        "font-family": T.fontSerif,
        "font-size": 22.5,
        "font-weight": 700,
      },
      U.trunc(title, maxTitleChars)
    );

    if (subtitle) {
      el(
        g,
        "text",
        {
          x: U.r2(m),
          y: 92,
          fill: T.inkMuted,
          "font-family": T.fontSerif,
          "font-style": "italic",
          "font-size": 11.8,
        },
        U.trunc(subtitle, maxSubChars)
      );
    }

    if (kpis.length) {
      const startX = w - m - totalKpiW;
      const topY = 50;
      for (let i = 0; i < kpis.length; i++) {
        const k = kpis[i];
        const cx = startX + i * cellW;
        if (i > 0) {
          el(g, "line", {
            x1: U.r2(cx),
            y1: U.r2(topY + 2),
            x2: U.r2(cx),
            y2: U.r2(topY + 42),
            stroke: T.rule,
            "stroke-width": 0.75,
          });
        }
        el(g, "line", {
          x1: U.r2(cx + 8),
          y1: U.r2(topY),
          x2: U.r2(cx + cellW - 4),
          y2: U.r2(topY),
          stroke: k.accent || T.indigo,
          "stroke-width": 2.0,
        });
        el(
          g,
          "text",
          {
            x: U.r2(cx + 10),
            y: U.r2(topY + 14),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.8,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          String(k.label == null ? "" : k.label)
        );
        el(
          g,
          "text",
          {
            x: U.r2(cx + 10),
            y: U.r2(topY + 34),
            fill: k.valueColor || T.inkStrong,
            "font-family": T.fontMono,
            "font-size": 14.2,
            "font-weight": 700,
          },
          String(k.value == null ? "—" : k.value)
        );
      }
    }

    el(g, "line", {
      x1: U.r2(m),
      y1: 106,
      x2: U.r2(w - m),
      y2: 106,
      stroke: T.rule,
      "stroke-width": 0.9,
    });
    return 106;
  }

  function drawSectionHeader(svg, x, y, w, letter, heading, rightNote) {
    const T = Svg.THEME;
    const px = U.safeNum(x, 0);
    const py = U.safeNum(y, 0);
    const pw = Math.max(80, U.safeNum(w, 400));
    const g = el(svg, "g", { className: "k-section-header" });
    el(g, "line", {
      x1: U.r2(px),
      y1: U.r2(py),
      x2: U.r2(px + pw),
      y2: U.r2(py),
      stroke: T.ruleHeavy,
      "stroke-width": 0.9,
      "stroke-opacity": 0.35,
    });
    const kicker =
      (letter ? String(letter) + "  ·  " : "") +
      String(heading || "").replace(/[a-z]/g, (c) => c.toUpperCase());
    el(
      g,
      "text",
      {
        x: U.r2(px),
        y: U.r2(py + 17),
        fill: T.inkStrong,
        "font-family": T.fontSans,
        "font-size": 10.6,
        "font-weight": 700,
        "letter-spacing": "0.09em",
      },
      kicker
    );
    if (rightNote) {
      el(
        g,
        "text",
        {
          x: U.r2(px + pw),
          y: U.r2(py + 17),
          "text-anchor": "end",
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 8.8,
        },
        String(rightNote)
      );
    }
    return py + 26;
  }

  function drawColophon(svg, width, height, leftText, rightText) {
    const T = Svg.THEME;
    const w = Math.max(200, U.safeNum(width, 1200));
    const h = Math.max(80, U.safeNum(height, 760));
    const m = 40;
    const y = h - 24;
    const g = el(svg, "g", { className: "k-colophon" });
    el(g, "line", {
      x1: U.r2(m),
      y1: U.r2(y - 12),
      x2: U.r2(w - m),
      y2: U.r2(y - 12),
      stroke: T.rule,
      "stroke-width": 0.75,
    });
    if (leftText) {
      el(
        g,
        "text",
        {
          x: U.r2(m),
          y: U.r2(y),
          fill: T.inkFaint,
          "font-family": T.fontMono,
          "font-size": 8.0,
          "letter-spacing": "0.04em",
        },
        String(leftText)
      );
    }
    if (rightText) {
      el(
        g,
        "text",
        {
          x: U.r2(w - m),
          y: U.r2(y),
          "text-anchor": "end",
          fill: T.inkFaint,
          "font-family": T.fontMono,
          "font-size": 8.0,
          "letter-spacing": "0.08em",
        },
        String(rightText)
      );
    }
    return g;
  }

  function drawNotApplicableCell(parent, x, y, w, h, label) {
    const T = Svg.THEME;
    const px = U.safeNum(x, 0);
    const py = U.safeNum(y, 0);
    const pw = Math.max(4, U.safeNum(w, 40));
    const ph = Math.max(4, U.safeNum(h, 22));
    const text = label == null || label === "" ? "n/a" : String(label);

    const g = el(parent, "g", {
      className: "k-na-cell",
      "data-applicability": "not_applicable",
    });
    el(g, "rect", {
      x: U.r2(px),
      y: U.r2(py),
      width: U.r2(pw),
      height: U.r2(ph),
      fill: T.stoneSoft,
      stroke: T.rule,
      "stroke-width": 0.65,
    });

    const step = 6;
    const segs = [];
    for (let c = step; c < pw + ph; c += step) {
      const x1 = px + Math.max(0, c - ph);
      const y1 = py + Math.min(ph, c);
      const x2 = px + Math.min(pw, c);
      const y2 = py + Math.max(0, c - pw);
      segs.push("M " + U.r2(x1) + " " + U.r2(y1) + " L " + U.r2(x2) + " " + U.r2(y2));
    }
    if (segs.length) {
      el(g, "path", {
        d: segs.join(" "),
        fill: "none",
        stroke: T.stone,
        "stroke-width": 0.7,
        "stroke-opacity": 0.38,
      });
    }

    if (pw >= 16 && ph >= 10) {
      const fs = U.clamp(Math.min(8.6, ph * 0.44), 6.5, 8.6);
      const pillW = Math.min(pw - 4, U.approxTextWidth(text, fs, true) + 6);
      const pillH = Math.min(ph - 2, fs + 3.5);
      el(g, "rect", {
        x: U.r2(px + (pw - pillW) / 2),
        y: U.r2(py + (ph - pillH) / 2),
        width: U.r2(pillW),
        height: U.r2(pillH),
        rx: 1.5,
        fill: T.stoneSoft,
        "fill-opacity": 0.88,
      });
      el(
        g,
        "text",
        {
          x: U.r2(px + pw / 2),
          y: U.r2(py + ph / 2),
          dy: "0.34em",
          "text-anchor": "middle",
          fill: T.inkMuted,
          "font-family": T.fontMono,
          "font-size": U.r2(fs),
          "font-weight": 600,
        },
        text
      );
    }

    return g;
  }

  function drawWarmupVeil(parent, x, y, w, h, opts) {
    const T = Svg.THEME;
    const cfg = opts || {};
    const px = U.safeNum(x, 0);
    const py = U.safeNum(y, 0);
    const pw = Math.max(60, U.safeNum(w, 260));
    const ph = Math.max(48, U.safeNum(h, 140));
    const title = cfg.title || "Instrument Calibrating";
    const phase = cfg.phase || "CALIBRATING";
    const rn = cfg.roundsNeeded;
    let roundsText = "Not yet computable";
    if (typeof rn === "string" && rn.trim()) {
      roundsText = rn.trim();
    } else if (rn != null && Number.isFinite(Number(rn))) {
      const n = Math.max(0, Math.round(Number(rn)));
      roundsText = n === 1 ? "Needs 1 more round" : "Needs " + n + " more rounds";
    }

    const cx = px + pw / 2;
    const cy = py + ph / 2;
    const g = el(parent, "g", {
      className: "k-warmup-veil",
      "data-warmup-phase": String(phase),
    });

    el(g, "rect", {
      x: U.r2(px),
      y: U.r2(py),
      width: U.r2(pw),
      height: U.r2(ph),
      fill: T.stoneSoft,
      "fill-opacity": 0.56,
      stroke: T.stone,
      "stroke-width": 1.0,
      "stroke-dasharray": "3 3",
    });

    if (ph >= 72 && pw >= 110) {
      const outerR = Math.min(pw, ph) * 0.28;
      el(g, "circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(outerR),
        fill: "none",
        stroke: T.stone,
        "stroke-width": 0.8,
        "stroke-dasharray": "2 3",
        "stroke-opacity": 0.45,
      });
      el(g, "circle", {
        cx: U.r2(cx),
        cy: U.r2(cy),
        r: U.r2(outerR * 0.55),
        fill: "none",
        stroke: T.stone,
        "stroke-width": 0.7,
        "stroke-dasharray": "1.6 2.4",
        "stroke-opacity": 0.35,
      });
    }

    const maxTitleChars = Math.max(14, Math.floor((pw - 24) / 6.5));
    const maxMonoChars = Math.max(14, Math.floor((pw - 24) / 5.4));

    el(
      g,
      "text",
      {
        x: U.r2(cx),
        y: U.r2(cy - 14),
        "text-anchor": "middle",
        fill: T.stone,
        "font-family": T.fontMono,
        "font-size": 7.8,
        "font-weight": 700,
        "letter-spacing": "0.11em",
      },
      U.trunc(String(phase).toUpperCase(), maxMonoChars)
    );
    el(
      g,
      "text",
      {
        x: U.r2(cx),
        y: U.r2(cy + 3),
        "text-anchor": "middle",
        fill: T.ink,
        "font-family": T.fontSans,
        "font-size": 11.2,
        "font-weight": 600,
      },
      U.trunc(title, maxTitleChars)
    );
    el(
      g,
      "text",
      {
        x: U.r2(cx),
        y: U.r2(cy + 19),
        "text-anchor": "middle",
        fill: T.inkMuted,
        "font-family": T.fontMono,
        "font-size": 8.6,
      },
      U.trunc(roundsText, maxMonoChars)
    );

    return g;
  }

  function solveBoxLabels(items, bounds, obstacles) {
    const b = bounds || { x: 0, y: 0, w: 600, h: 400 };
    const obs = Array.isArray(obstacles) ? obstacles : [];
    const placed = [];
    const pad = 4;
    const overlaps = function (a, c) {
      return (
        a.x < c.x + c.w + pad &&
        a.x + a.w + pad > c.x &&
        a.y < c.y + c.h + pad &&
        a.y + a.h + pad > c.y
      );
    };

    const sorted = (Array.isArray(items) ? items : [])
      .filter((it) => it && Number.isFinite(Number(it.ax)) && Number.isFinite(Number(it.ay)))
      .slice()
      .sort((a, c) => U.safeNum(c.priority, 0) - U.safeNum(a.priority, 0));

    const radii = [14, 24, 36, 50, 68, 88, 112, 138, 166];
    const defaultAngles = [0, -24, 24, -52, 52, -82, 82, 180, 152, -152, 120, -120];
    const bxMin = U.safeNum(b.x, 0);
    const byMin = U.safeNum(b.y, 0);
    const bW = Math.max(10, U.safeNum(b.w, 600));
    const bH = Math.max(10, U.safeNum(b.h, 400));

    for (let i = 0; i < sorted.length; i++) {
      const it = sorted[i];
      const bw = Math.max(4, U.safeNum(it.w, 60));
      const bh = Math.max(4, U.safeNum(it.h, 16));
      const ax = U.safeNum(it.ax, bxMin);
      const ay = U.safeNum(it.ay, byMin);
      const maxX = Math.max(bxMin, bxMin + bW - bw);
      const maxY = Math.max(byMin, byMin + bH - bh);
      const baseAngles = Array.isArray(it.preferredAngles) && it.preferredAngles.length
        ? it.preferredAngles
        : defaultAngles;

      let best = {
        x: U.clamp(ax - bw / 2, bxMin, maxX),
        y: U.clamp(ay - bh / 2, byMin, maxY),
        w: bw,
        h: bh,
      };
      let bestScore = Infinity;

      for (let rIdx = 0; rIdx < radii.length; rIdx++) {
        const rad = radii[rIdx];
        for (let aIdx = 0; aIdx < baseAngles.length; aIdx++) {
          const a = (baseAngles[aIdx] * Math.PI) / 180;
          const cx = ax + Math.cos(a) * (rad + bw * 0.35);
          const cy = ay + Math.sin(a) * (rad + bh * 0.25);
          const cand = {
            x: U.clamp(cx - bw / 2, bxMin, maxX),
            y: U.clamp(cy - bh / 2, byMin, maxY),
            w: bw,
            h: bh,
          };
          let pen = Math.hypot(cand.x + bw / 2 - ax, cand.y + bh / 2 - ay) * 0.45;
          for (let j = 0; j < obs.length; j++) {
            if (overlaps(cand, obs[j])) pen += 5000;
          }
          for (let j = 0; j < placed.length; j++) {
            if (overlaps(cand, placed[j].box)) pen += 9000;
          }
          if (pen < bestScore) {
            bestScore = pen;
            best = cand;
          }
          if (pen < 35) break;
        }
        if (bestScore < 35) break;
      }

      placed.push(Object.assign({}, it, { box: best }));
    }

    return placed;
  }

  function curvedLeader(parent, x0, y0, x1, y1, color) {
    const T = Svg.THEME;
    const sx = U.safeNum(x0, 0);
    const sy = U.safeNum(y0, 0);
    const ex = U.safeNum(x1, 0);
    const ey = U.safeNum(y1, 0);
    const mx = (sx + ex) / 2;
    const my = (sy + ey) / 2;
    const dx = ex - sx;
    const dy = ey - sy;
    const dist = Math.hypot(dx, dy);
    const bend = U.clamp(dist * 0.14, 3, 12);
    const norm = dist || 1;
    const nx = -dy / norm;
    const ny = dx / norm;
    return el(parent, "path", {
      d:
        "M " +
        U.r2(sx) +
        " " +
        U.r2(sy) +
        " Q " +
        U.r2(mx + nx * bend) +
        " " +
        U.r2(my + ny * bend) +
        " " +
        U.r2(ex) +
        " " +
        U.r2(ey),
      fill: "none",
      stroke: color || T.inkFaint,
      "stroke-width": 0.75,
      "stroke-opacity": 0.65,
    });
  }

  return {
    buildSpeakerProfileMap,
    roleColor,
    roleSoftColor,
    fourPointStarPath,
    compassRosePath,
    polarArcPath,
    drawVoiceGlyph,
    drawLupiGlyphKey,
    drawMasthead,
    drawSectionHeader,
    drawColophon,
    drawNotApplicableCell,
    drawWarmupVeil,
    solveBoxLabels,
    curvedLeader,
  };
});
