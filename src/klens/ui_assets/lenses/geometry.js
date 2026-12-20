(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.geometry = mod;
  root.KLensLensGeometry = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
  const Glyphs =
    root.KLensGlyphs || (typeof require === "function" ? require("../core/glyphs.js") : null);
  const PanelEngine =
    root.KLensPanelEngine ||
    (typeof require === "function" ? require("../core/panel_engine.js") : null);
  const Panels = root.KLensPanels || (PanelEngine ? PanelEngine.Panels : null);
  const T = Svg.THEME;
  const U = Svg.util;
  const el = Svg.el;

  function drawHatchedNA(parent, x, y, w, h, label) {
    if (Glyphs && typeof Glyphs.drawHatchedNA === "function") {
      return Glyphs.drawHatchedNA(parent, x, y, w, h, label);
    }
    return Glyphs.drawNotApplicableCell(parent, x, y, w, h, label);
  }

  function relativeLuminance(hex) {
    const rgb = U.hexToRgb(hex);
    const lin = rgb.map((c) => {
      const s = c / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
  }

  function shortPolytopeLabel(raw) {
    const s = String(raw || "—").trim();
    if (!s || s === "—") return "—";
    const low = s.toLowerCase();
    if (low.includes("simplex")) return "SIMPLEX";
    if (low.includes("dipole") || low.includes("bipolar")) return "DIPOLE";
    if (low.includes("triad") || low.includes("triangle")) return "TRIAD";
    if (low.includes("collapse") || low.includes("point")) return "COLLAPSE";
    return U.trunc(s, 10).toUpperCase();
  }

  function extendedRoleColor(extRole, isProcedural) {
    if (isProcedural) return T.stone;
    const r = String(extRole || "").toLowerCase();
    if (r.includes("facilitat") || r.includes("proc")) return T.stone;
    if (r.includes("wedge") || r.includes("contra")) return T.terracotta;
    if (r.includes("refram") || r.includes("outlier") || r.includes("goalpost")) return T.ochre;
    if (r.includes("shadow") || r.includes("ortho") || r.includes("orbit")) return T.aubergine;
    if (r.includes("bridge") || r.includes("anchor")) return T.indigo;
    return T.viridian;
  }

  function boxesOverlap(a, b, pad) {
    const p = pad || 0;
    return !(
      a.x + a.w + p <= b.x ||
      b.x + b.w + p <= a.x ||
      a.y + a.h + p <= b.y ||
      b.y + b.h + p <= a.y
    );
  }

  function drawPanelEmpty(layer, w, h, message) {
    el(layer, "rect", {
      x: 6,
      y: 6,
      width: U.r2(Math.max(20, w - 12)),
      height: U.r2(Math.max(20, h - 12)),
      fill: T.strataWarm,
      "fill-opacity": 0.52,
      stroke: T.rule,
      "stroke-dasharray": "4 3",
      "stroke-width": 0.8,
    });
    el(
      layer,
      "text",
      {
        x: U.r2(w / 2),
        y: U.r2(h / 2),
        dy: "0.35em",
        "text-anchor": "middle",
        fill: T.inkMuted,
        "font-family": T.fontSerif,
        "font-style": "italic",
        "font-size": 11.2,
      },
      U.trunc(message || "No Layer 2 geometric profile data available", 74)
    );
  }

  function buildColumns() {
    return [
      {
        id: "anchor_score",
        label: "Anchor",
        signed: false,
        tags: ["anchor"],
        accent: () => T.indigo,
      },
      {
        id: "radial_velocity",
        label: "Conv/Div",
        signed: true,
        tags: ["converger", "diverger", "spiral in", "spiral out"],
        accent: () => T.viridian,
      },
      {
        id: "orbiter_score",
        label: "Orbiter",
        signed: false,
        tags: ["orbiter"],
        accent: () => T.aubergine,
      },
      {
        id: "satellite_score",
        label: "Satellite",
        signed: false,
        tags: ["satellite"],
        accent: () => T.indigo,
      },
      {
        id: "bridge_score",
        label: "Bridge",
        signed: false,
        tags: ["bridge", "convex bridge"],
        accent: () => T.viridian,
      },
      {
        id: "wedge_score",
        label: "Wedge",
        signed: false,
        tags: ["wedge", "wedge splitter"],
        accent: () => T.terracotta,
      },
      {
        id: "reframer_score",
        label: "Reframer",
        signed: false,
        tags: ["reframer", "agenda reframer"],
        accent: () => T.ochre,
      },
      {
        id: "shadow_score",
        label: "Shadow",
        signed: false,
        tags: ["shadow", "overton shadow"],
        accent: () => T.aubergine,
      },
      {
        id: "pendulum_score",
        label: "Pendulum",
        signed: false,
        tags: ["pendulum"],
        accent: () => T.ochre,
      },
      {
        id: "goalpost_score",
        label: "Goalpost",
        signed: false,
        tags: ["goalpost", "moving goalposts"],
        accent: () => T.terracotta,
      },
      {
        id: "procedural_score",
        label: "Facilitator",
        signed: false,
        tags: ["procedural", "facilitator", "chair"],
        accent: () => T.stone,
      },
    ];
  }

  function extractContext(bundle, state) {
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const lenses = b.lenses || {};
    const geom = lenses.geometry || {};
    const prov = b.provenance || {};
    const time = U.resolveTime(b, st);
    const focusSet = U.normalizeFocus(st.focus);
    const onFocusSpeaker = typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null;
    const seekRound =
      typeof st.onSeekRound === "function"
        ? st.onSeekRound
        : typeof st.onSelectRound === "function"
          ? st.onSelectRound
          : null;

    const profileById = Glyphs.buildSpeakerProfileMap(b);
    const idByName = new Map();
    const shortByName = new Map();
    const speakersArr = Array.isArray(b.speakers) ? b.speakers : [];
    for (let i = 0; i < speakersArr.length; i++) {
      const sp = speakersArr[i];
      if (!sp) continue;
      const sid = sp.id != null ? Number(sp.id) : i;
      if (sp.name != null) {
        idByName.set(String(sp.name), sid);
        shortByName.set(String(sp.name), String(sp.short_name || sp.name));
      }
    }

    const daProv =
      prov.descriptor_applicability && typeof prov.descriptor_applicability === "object"
        ? prov.descriptor_applicability
        : {};
    const daGeom =
      geom.descriptor_applicability && typeof geom.descriptor_applicability === "object"
        ? geom.descriptor_applicability
        : {};
    const descriptorApplicability = Object.assign({}, daProv, daGeom);

    const tiers = Object.assign(
      {},
      prov.descriptor_tiers && typeof prov.descriptor_tiers === "object" ? prov.descriptor_tiers : {},
      geom.descriptor_tiers && typeof geom.descriptor_tiers === "object" ? geom.descriptor_tiers : {}
    );

    const profiles = Array.isArray(geom.speaker_profiles) ? geom.speaker_profiles : [];
    const roundRotations = Array.isArray(geom.round_rotations) ? geom.round_rotations : [];
    const polytope =
      geom.polytope_topology && typeof geom.polytope_topology === "object"
        ? geom.polytope_topology
        : {};
    const shear = geom.shear && typeof geom.shear === "object" ? geom.shear : {};
    const limitCycle =
      geom.limit_cycle && typeof geom.limit_cycle === "object" ? geom.limit_cycle : {};
    const calSummary =
      geom.calibration_summary && typeof geom.calibration_summary === "object"
        ? geom.calibration_summary
        : {};
    const procList = Array.isArray(geom.procedural_facilitators)
      ? geom.procedural_facilitators
      : [];

    const rounds = Array.isArray(b.rounds) ? b.rounds : [];
    const roundIdToIdx = new Map();
    for (let i = 0; i < rounds.length; i++) {
      const r = rounds[i];
      if (r && r.round_id != null) roundIdToIdx.set(Number(r.round_id), i);
      else if (r && r.round != null) roundIdToIdx.set(Number(r.round), i);
      else roundIdToIdx.set(i + 1, i);
    }

    return {
      meta,
      geom,
      time,
      focusSet,
      onFocusSpeaker,
      seekRound,
      profileById,
      idByName,
      shortByName,
      descriptorApplicability,
      tiers,
      profiles,
      roundRotations,
      polytope,
      shear,
      limitCycle,
      calSummary,
      procList,
      roundIdToIdx,
      vortexIdx:
        geom.vortex_circulation_index != null && Number.isFinite(Number(geom.vortex_circulation_index))
          ? Number(geom.vortex_circulation_index)
          : null,
      maxRotDeg:
        geom.max_frame_rotation_deg != null && Number.isFinite(Number(geom.max_frame_rotation_deg))
          ? Number(geom.max_frame_rotation_deg)
          : null,
      meanRadVel:
        geom.mean_radial_velocity != null && Number.isFinite(Number(geom.mean_radial_velocity))
          ? Number(geom.mean_radial_velocity)
          : null,
    };
  }

  function isDescriptorApplicable(colId, speakerProf, d) {
    const da = d.descriptorApplicability[colId];
    if (da && (da.applicable === false || String(da.status || "").toLowerCase() === "not_applicable")) {
      return false;
    }
    if (colId === "bridge_score") {
      if (
        d.geom.bridge_applicable === false ||
        String(d.geom.bridge_status || "").toLowerCase() === "not_applicable"
      ) {
        return false;
      }
      if (
        speakerProf &&
        (speakerProf.bridge_applicable === false ||
          String(speakerProf.bridge_status || "").toLowerCase() === "not_applicable")
      ) {
        return false;
      }
    }
    return true;
  }

  function hasMatchingTag(speakerProf, tags) {
    const spTags = Array.isArray(speakerProf && speakerProf.layer2_tags)
      ? speakerProf.layer2_tags
      : [];
    for (let i = 0; i < spTags.length; i++) {
      const low = String(spTags[i] || "").toLowerCase();
      for (let j = 0; j < tags.length; j++) {
        if (low.includes(tags[j])) return true;
      }
    }
    return false;
  }

  function renderRoleMatrixPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(420, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(180, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const profiles = d.profiles;
    const cols = buildColumns();
    const isPaper = T.name === "paper";

    panel.clearInk();
    panel.pruneEntities([]);

    if (!profiles.length) {
      panel.mountFrame("gm-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "No Layer 2 speaker geometric profiles available");
      });
      return;
    }

    const padX = 14;
    const hdrH = 34;
    const footH = 24;
    const showRoleCol = w >= 860;
    const spkColW = Math.min(164, Math.max(116, w * 0.16));
    const roleColW = showRoleCol ? Math.min(138, Math.max(104, w * 0.125)) : 0;
    const gridX = padX + spkColW + 6;
    const gridW = Math.max(220, w - gridX - roleColW - padX - (showRoleCol ? 8 : 0));
    const colW = gridW / cols.length;
    const roleX = gridX + gridW + 8;

    const maxVisibleRows = Math.min(profiles.length, Math.max(4, Math.floor((h - hdrH - footH - 8) / 17)));
    const rows = profiles.slice(0, maxVisibleRows);
    const bodyAvailH = Math.max(60, h - hdrH - footH - 8);
    const rowH = Math.min(30, bodyAvailH / Math.max(1, rows.length));

    const colScales = cols.map((col) => {
      if (col.signed) {
        let m = 0.08;
        for (let i = 0; i < rows.length; i++) {
          const v = Math.abs(U.safeNum(rows[i][col.id], 0));
          if (v > m) m = v;
        }
        return m;
      }
      let m = 0.35;
      for (let i = 0; i < rows.length; i++) {
        const v = U.safeNum(rows[i][col.id], 0);
        if (v > m) m = v;
      }
      return Math.min(1.0, Math.max(0.35, m));
    });

    panel.mountFrame(
      "gm-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + rows.length + ":" + T.name,
      (frame) => {
        el(
          frame,
          "text",
          {
            x: U.r2(padX + 20),
            y: 18,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.6,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "VOICE / SPEAKER"
        );

        for (let c = 0; c < cols.length; c++) {
          const col = cols[c];
          const cx = gridX + c * colW + colW / 2;
          const app = isDescriptorApplicable(col.id, null, d);
          const tierObj = d.tiers[col.id];
          const tierCode =
            tierObj && tierObj.tier
              ? String(tierObj.tier).startsWith("tier1")
                ? "T1"
                : String(tierObj.tier).startsWith("tier2")
                  ? "T2"
                  : "T3"
              : "";
          el(
            frame,
            "text",
            {
              x: U.r2(cx),
              y: 14,
              "text-anchor": "middle",
              fill: app ? T.inkStrong : T.stone,
              "font-family": T.fontSans,
              "font-size": colW < 58 ? 7.6 : 8.3,
              "font-weight": 700,
            },
            col.label
          );
          if (tierCode) {
            el(
              frame,
              "text",
              {
                x: U.r2(cx),
                y: 25,
                "text-anchor": "middle",
                fill: app ? T.inkFaint : T.stone,
                "font-family": T.fontMono,
                "font-size": 6.8,
              },
              app ? tierCode : "N/A"
            );
          }
        }

        if (showRoleCol) {
          el(
            frame,
            "text",
            {
              x: U.r2(roleX + 4),
              y: 18,
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.6,
              "font-weight": 700,
              "letter-spacing": "0.08em",
            },
            "PRIMARY ROLE"
          );
        }

        el(frame, "line", {
          x1: U.r2(padX),
          y1: U.r2(hdrH - 3),
          x2: U.r2(w - padX),
          y2: U.r2(hdrH - 3),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.45,
          "stroke-width": 0.9,
        });

        const footY = h - 9;
        el(frame, "line", {
          x1: U.r2(padX),
          y1: U.r2(footY - 11),
          x2: U.r2(w - padX),
          y2: U.r2(footY - 11),
          stroke: T.rule,
          "stroke-width": 0.7,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(padX),
            y: U.r2(footY),
            fill: T.inkMuted,
            "font-family": T.fontSerif,
            "font-style": "italic",
            "font-size": 8.4,
          },
          U.trunc(
            "Hatched n/a cells denote structural inapplicability (e.g., convex bridge requires opposing factions), distinct from numeric zero.",
            Math.max(48, Math.floor((w - padX * 2) / 4.2))
          )
        );
      }
    );

    panel.appendInk("gm-cells", (ink) => {
      const cellPadX = 2.2;
      const cellPadY = Math.max(1.6, Math.min(3.2, rowH * 0.12));

      for (let r = 0; r < rows.length; r++) {
        const sp = rows[r];
        const name = String(sp.speaker || "Speaker " + r);
        const sid = d.idByName.has(name) ? d.idByName.get(name) : r;
        const shortName = d.shortByName.get(name) || name;
        const lupi = d.profileById.get(sid) || null;
        const isProc = lupi ? lupi.isProcedural : d.procList.indexOf(name) !== -1;
        const role = lupi ? lupi.role : String(sp.triad_role || "Consensus");
        const roleCol = Glyphs.roleColor(role, isProc);
        const isFocused = d.focusSet.size === 0 || d.focusSet.has(sid);

        const ry = hdrH + r * rowH;
        const midY = ry + rowH * 0.5;
        const rowAttrs = { opacity: isFocused ? 1 : 0.24 };
        if (d.onFocusSpeaker) {
          rowAttrs.className = "k-hit";
          rowAttrs.onClick = (e) => d.onFocusSpeaker(sid, !!(e && e.shiftKey));
        }
        const rg = el(ink, "g", rowAttrs);

        if (r > 0) {
          el(rg, "line", {
            x1: U.r2(padX),
            y1: U.r2(ry),
            x2: U.r2(w - padX),
            y2: U.r2(ry),
            stroke: T.ruleSoft,
            "stroke-width": 0.6,
          });
        }

        Glyphs.drawVoiceGlyph(rg, {
          cx: padX + 8,
          cy: midY,
          role,
          isProcedural: isProc,
          anchoringNorm: lupi ? lupi.anchoringNorm : 0.45,
          uptakeNorm: lupi ? lupi.uptakeNorm : 0.35,
          active: U.safeNum(sp.spoken_rounds, 1) > 0,
          baseRadius: rowH < 21 ? 3.5 : 4.2,
          color: roleCol,
          showArc: false,
          showAura: false,
        });

        const maxNameChars = Math.max(9, Math.floor((spkColW - 22) / 5.4));
        el(
          rg,
          "text",
          {
            x: U.r2(padX + 20),
            y: U.r2(midY),
            dy: "0.35em",
            fill: T.inkStrong,
            "font-family": T.fontSans,
            "font-size": rowH < 21 ? 8.3 : 9.1,
            "font-weight": 600,
          },
          U.trunc(shortName, maxNameChars)
        );

        for (let c = 0; c < cols.length; c++) {
          const col = cols[c];
          const cx = gridX + c * colW + cellPadX;
          const cy = ry + cellPadY;
          const cw = Math.max(12, colW - cellPadX * 2);
          const ch = Math.max(10, rowH - cellPadY * 2);

          if (!isDescriptorApplicable(col.id, sp, d)) {
            drawHatchedNA(rg, cx, cy, cw, ch, "n/a");
            continue;
          }

          const val = U.safeNum(sp[col.id], 0);
          const scale = colScales[c];
          const flagged = hasMatchingTag(sp, col.tags);
          let fillCol = T.paper;
          let txtCol = T.inkFaint;
          let accentCol = col.accent();

          const darkInk = isPaper ? T.inkStrong : T.onAccent;
          const lightInk = isPaper ? T.onAccent : T.inkStrong;
          if (col.signed) {
            const u = U.clamp(val / Math.max(0.04, scale), -1, 1);
            const absU = Math.abs(u);
            accentCol = val < 0 ? T.viridian : T.terracotta;
            const baseNeutral = isPaper ? T.strataWarm : T.strata;
            fillCol =
              absU < 0.04
                ? baseNeutral
                : U.blendHex(baseNeutral, accentCol, Math.pow(absU, 0.8) * (isPaper ? 0.62 : 0.72));
            const lum = relativeLuminance(fillCol);
            txtCol = absU < 0.04 ? T.inkFaint : lum > 0.34 ? darkInk : lightInk;
          } else {
            const u = U.clamp(val / Math.max(0.1, scale), 0, 1);
            const baseNeutral = isPaper ? T.strataWarm : T.strata;
            fillCol =
              val <= 1e-4
                ? baseNeutral
                : U.blendHex(baseNeutral, accentCol, Math.pow(u, 0.85) * (isPaper ? 0.58 : 0.68));
            const lum = relativeLuminance(fillCol);
            txtCol = val <= 1e-4 ? T.inkFaint : lum > 0.34 ? darkInk : lightInk;
          }

          el(rg, "rect", {
            x: U.r2(cx),
            y: U.r2(cy),
            width: U.r2(cw),
            height: U.r2(ch),
            rx: 1.2,
            fill: fillCol,
            stroke: flagged ? accentCol : T.ruleSoft,
            "stroke-width": flagged ? 1.25 : 0.6,
          });

          const fixedVal = Math.abs(val) < 0.005 ? 0 : val;
          const disp = col.signed
            ? (fixedVal > 0 ? "+" : "") + fixedVal.toFixed(2)
            : fixedVal.toFixed(2);

          el(
            rg,
            "text",
            {
              x: U.r2(cx + cw / 2),
              y: U.r2(cy + ch / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              fill: txtCol,
              "font-family": T.fontMono,
              "font-size": rowH < 21 ? 7.4 : 8.0,
              "font-weight": flagged ? 700 : 500,
            },
            disp
          );
        }

        if (showRoleCol) {
          const extRole = String(sp.extended_role || role);
          const extCol = extendedRoleColor(extRole, isProc);
          const maxRoleChars = Math.max(10, Math.floor((roleColW - 10) / 5.2));
          el(
            rg,
            "text",
            {
              x: U.r2(roleX + 4),
              y: U.r2(midY),
              dy: "0.35em",
              fill: extCol,
              "font-family": T.fontMono,
              "font-size": rowH < 21 ? 7.3 : 7.8,
              "font-weight": 700,
            },
            U.trunc(extRole, maxRoleChars)
          );
        }
      }
    });
  }

  function renderKinematicsPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(240, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(180, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const profiles = d.profiles;
    const isPaper = T.name === "paper";

    panel.clearInk();
    panel.pruneEntities([]);

    if (!profiles.length) {
      panel.mountFrame("kin-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "No speaker kinematic measurements available");
      });
      return;
    }

    const showInlineKey = Boolean(cfg.showGlyphKey) && h >= 360;
    const keyH = showInlineKey ? 68 : 0;
    const pX = 46;
    const pY = 18;
    const pW = Math.max(120, w - pX - 18);
    const pH = Math.max(90, h - pY - 40 - keyH);

    let maxAbsRv = 0.08;
    let maxOrb = 0.9;
    let maxPath = 1.0;
    for (let i = 0; i < profiles.length; i++) {
      const sp = profiles[i];
      const rv = Math.abs(U.safeNum(sp.radial_velocity, 0));
      const ob = U.safeNum(sp.orbiter_score, 0);
      const pl = U.safeNum(sp.speaker_path_length, 0);
      if (rv > maxAbsRv) maxAbsRv = rv;
      if (ob > maxOrb) maxOrb = ob;
      if (pl > maxPath) maxPath = pl;
    }
    const xBound = Math.max(0.08, Math.ceil(maxAbsRv * 125) / 100);
    const yMin = -0.04;
    const yMax = Math.min(1.08, Math.max(1.02, maxOrb * 1.1));

    const mapX = (rv) => pX + ((U.clamp(rv, -xBound, xBound) + xBound) / (2 * xBound)) * pW;
    const mapY = (ob) => pY + pH - ((U.clamp(ob, yMin, yMax) - yMin) / (yMax - yMin || 1)) * pH;
    const xZero = mapX(0);
    const yHalf = mapY(0.5);

    panel.mountFrame(
      "kin:" + U.r2(w) + "x" + U.r2(h) + ":" + U.r2(xBound) + ":" + T.name,
      (frame) => {
        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(Math.max(0, xZero - pX)),
          height: U.r2(pH),
          fill: T.viridianSoft,
          "fill-opacity": isPaper ? 0.5 : 0.32,
        });
        el(frame, "rect", {
          x: U.r2(xZero),
          y: U.r2(pY),
          width: U.r2(Math.max(0, pX + pW - xZero)),
          height: U.r2(pH),
          fill: T.terracottaSoft,
          "fill-opacity": isPaper ? 0.45 : 0.3,
        });

        U.niceTicks(0, 1.0, 5).forEach((yv) => {
          const gy = mapY(yv);
          if (gy < pY - 2 || gy > pY + pH + 2) return;
          el(frame, "line", {
            x1: U.r2(pX),
            y1: U.r2(gy),
            x2: U.r2(pX + pW),
            y2: U.r2(gy),
            stroke: T.ruleSoft,
            "stroke-width": 0.65,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(pX - 6),
              y: U.r2(gy),
              dy: "0.35em",
              "text-anchor": "end",
              fill: T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.9,
            },
            U.fmt(yv, 2)
          );
        });

        el(frame, "line", {
          x1: U.r2(xZero),
          y1: U.r2(pY),
          x2: U.r2(xZero),
          y2: U.r2(pY + pH),
          stroke: T.inkMuted,
          "stroke-dasharray": "4 3",
          "stroke-width": 1.0,
          "stroke-opacity": 0.78,
        });
        el(frame, "line", {
          x1: U.r2(pX),
          y1: U.r2(yHalf),
          x2: U.r2(pX + pW),
          y2: U.r2(yHalf),
          stroke: T.rule,
          "stroke-dasharray": "2.5 2.5",
          "stroke-width": 0.8,
        });

        el(
          frame,
          "text",
          {
            x: U.r2(pX + 6),
            y: U.r2(pY + 11),
            fill: T.viridian,
            "font-family": T.fontMono,
            "font-size": 7.2,
            "font-weight": 700,
          },
          "← CONVERGING ORBIT"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(pX + pW - 6),
            y: U.r2(pY + 11),
            "text-anchor": "end",
            fill: T.terracotta,
            "font-family": T.fontMono,
            "font-size": 7.2,
            "font-weight": 700,
          },
          "DIVERGING ORBIT →"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(pX + 6),
            y: U.r2(pY + pH - 6),
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.1,
          },
          "ANCHORED / LOW ORBIT"
        );

        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(pH),
          fill: "none",
          stroke: T.rule,
          "stroke-width": 0.8,
        });

        U.niceTicks(-xBound, xBound, 5).forEach((xv) => {
          const gx = mapX(xv);
          if (gx < pX - 2 || gx > pX + pW + 2) return;
          el(
            frame,
            "text",
            {
              x: U.r2(gx),
              y: U.r2(pY + pH + 13),
              "text-anchor": "middle",
              fill: Math.abs(xv) < 1e-6 ? T.inkStrong : T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.8,
              "font-weight": Math.abs(xv) < 1e-6 ? 700 : 400,
            },
            (xv > 0 ? "+" : "") + U.fmt(xv, 2)
          );
        });

        el(
          frame,
          "text",
          {
            x: U.r2(pX + pW / 2),
            y: U.r2(pY + pH + 26),
            "text-anchor": "middle",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.5,
          },
          "Signed Radial Velocity v_rad  (Y = Tangential Orbit Share)"
        );

        if (showInlineKey) {
          Glyphs.drawLupiGlyphKey(frame, 12, pY + pH + 36, w - 24);
        }
      }
    );

    const obstacles = [
      { x: pX + 2, y: pY + 2, w: 120, h: 14 },
      { x: pX + pW - 122, y: pY + 2, w: 120, h: 14 },
      { x: pX + 2, y: pY + pH - 16, w: 126, h: 14 },
    ];
    const labelItems = [];
    const activeIds = [];

    const posCounts = new Map();
    for (let i = 0; i < profiles.length; i++) {
      const sp = profiles[i];
      const name = String(sp.speaker || "Speaker " + i);
      const sid = d.idByName.has(name) ? d.idByName.get(name) : i;
      const shortName = d.shortByName.get(name) || name;
      const lupi = d.profileById.get(sid) || null;
      const isProc = lupi ? lupi.isProcedural : d.procList.indexOf(name) !== -1;
      const role = lupi ? lupi.role : String(sp.triad_role || "Consensus");
      const extCol = extendedRoleColor(sp.extended_role || role, isProc);
      const isFocused = d.focusSet.size === 0 || d.focusSet.has(sid);

      const rv = U.safeNum(sp.radial_velocity, 0);
      const ob = U.safeNum(sp.orbiter_score, 0);
      const key = U.r2(rv) + ":" + U.r2(ob);
      const dupIdx = posCounts.get(key) || 0;
      posCounts.set(key, dupIdx + 1);
      const jitterX = dupIdx > 0 ? (dupIdx % 2 === 1 ? 1 : -1) * Math.ceil(dupIdx / 2) * 11 : 0;

      const px = U.clamp(mapX(rv) + jitterX, pX + 10, pX + pW - 10);
      const py = U.clamp(mapY(ob), pY + 10, pY + pH - 10);
      const pathNorm = U.clamp(U.safeNum(sp.speaker_path_length, 0) / maxPath, 0.15, 1.0);
      const rad = 4.3 + 2.1 * pathNorm;

      obstacles.push({ x: px - 12, y: py - 12, w: 24, h: 24 });
      const eid = "kin:" + sid;
      activeIds.push(eid);

      panel.syncEntity(
        eid,
        { x: px, y: py, contentKey: role + ":" + extCol + ":" + (isFocused ? "1" : "0") + ":" + T.name },
        (g) => {
          const inner = el(g, "g", { opacity: isFocused ? 1 : 0.24 });
          Glyphs.drawVoiceGlyph(inner, {
            cx: 0,
            cy: 0,
            role,
            isProcedural: isProc,
            anchoringNorm: lupi ? lupi.anchoringNorm : 0.45,
            uptakeNorm: lupi ? lupi.uptakeNorm : pathNorm,
            active: U.safeNum(sp.spoken_rounds, 1) > 0,
            baseRadius: rad,
            color: extCol,
            entityId: sid,
            onClick: d.onFocusSpeaker
              ? (e) => d.onFocusSpeaker(sid, !!(e && e.shiftKey))
              : null,
          });
        }
      );

      const lbl = U.trunc(shortName, 13);
      labelItems.push({
        sid,
        ax: px,
        ay: py,
        w: Math.ceil(U.approxTextWidth(lbl, 8.1, false) + 10),
        h: 15,
        text: lbl,
        color: extCol,
        isFocused,
        priority: (isFocused ? 100 : 10) + (Array.isArray(sp.layer2_tags) ? sp.layer2_tags.length * 10 : 0),
      });
    }

    activeIds.push("kin-labels");
    panel.syncEntity(
      "kin-labels",
      { x: 0, y: 0, contentKey: profiles.length + ":" + d.focusSet.size + ":" + T.name },
      (lblLayer) => {
        const placed = Glyphs.solveBoxLabels(
          labelItems,
          { x: pX + 4, y: pY + 14, w: pW - 8, h: pH - 20 },
          obstacles
        );
        for (let i = 0; i < placed.length; i++) {
          const p = placed[i];
          const b = p.box;
          const tx = U.clamp(p.ax, b.x + 4, b.x + b.w - 4);
          const ty = U.clamp(p.ay, b.y + 2, b.y + b.h - 2);
          const gAttrs = { opacity: p.isFocused ? 0.96 : 0.24 };
          if (d.onFocusSpeaker) {
            gAttrs.className = "k-hit";
            gAttrs.onClick = (e) => d.onFocusSpeaker(p.sid, !!(e && e.shiftKey));
          }
          const lg = el(lblLayer, "g", gAttrs);
          Glyphs.curvedLeader(lg, p.ax, p.ay, tx, ty, p.color);
          el(lg, "rect", {
            x: U.r2(b.x),
            y: U.r2(b.y),
            width: U.r2(b.w),
            height: U.r2(b.h),
            rx: 1.5,
            fill: T.paper,
            "fill-opacity": 0.92,
            stroke: p.color,
            "stroke-opacity": 0.62,
            "stroke-width": 0.72,
          });
          el(
            lg,
            "text",
            {
              x: U.r2(b.x + b.w / 2),
              y: U.r2(b.y + b.h / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              fill: T.inkStrong,
              "font-family": T.fontSans,
              "font-size": 8.1,
              "font-weight": 600,
            },
            p.text
          );
        }
      }
    );

    panel.pruneEntities(activeIds);
  }

  function renderTopologyPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(240, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(200, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const rots = d.roundRotations;
    const isPaper = T.name === "paper";

    panel.clearInk();
    panel.pruneEntities([]);

    const stripH = Math.max(106, Math.min(138, Math.round(h * 0.43)));
    const pX = 44;
    const pY = 20;
    const pW = Math.max(120, w - pX - 16);
    const pH = Math.max(66, h - pY - stripH - 28);

    const nullMean =
      d.calSummary.null_frame_rotation_mean_deg != null &&
      Number.isFinite(Number(d.calSummary.null_frame_rotation_mean_deg))
        ? Number(d.calSummary.null_frame_rotation_mean_deg)
        : null;

    const yMin = 0;
    const yMax = 96;
    const mapX = (i) => (rots.length <= 1 ? pX + pW * 0.5 : pX + (i / (rots.length - 1)) * pW);
    const mapY = (deg) => pY + pH - ((U.clamp(deg, yMin, yMax) - yMin) / (yMax - yMin)) * pH;

    panel.mountFrame(
      "topo:" + U.r2(w) + "x" + U.r2(h) + ":" + rots.length + ":" + (d.limitCycle.detected ? "L" : "N") + ":" + T.name,
      (frame) => {
        el(
          frame,
          "text",
          {
            x: U.r2(pX),
            y: 12,
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.5,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "FRAME ROTATION θ_rot(t)  &  AGENDA REFRAMER PEAK"
        );

        if (rots.length) {
          el(frame, "rect", {
            x: U.r2(pX),
            y: U.r2(pY),
            width: U.r2(pW),
            height: U.r2(pH),
            fill: T.strata,
            stroke: T.rule,
            "stroke-width": 0.75,
          });

          [0, 30, 60, 90].forEach((deg) => {
            const gy = mapY(deg);
            el(frame, "line", {
              x1: U.r2(pX),
              y1: U.r2(gy),
              x2: U.r2(pX + pW),
              y2: U.r2(gy),
              stroke: T.ruleSoft,
              "stroke-width": 0.65,
            });
            el(
              frame,
              "text",
              {
                x: U.r2(pX - 6),
                y: U.r2(gy),
                dy: "0.35em",
                "text-anchor": "end",
                fill: T.inkFaint,
                "font-family": T.fontMono,
                "font-size": 7.8,
              },
              deg + "°"
            );
          });

          if (nullMean != null) {
            const ny = mapY(nullMean);
            el(frame, "line", {
              x1: U.r2(pX),
              y1: U.r2(ny),
              x2: U.r2(pX + pW),
              y2: U.r2(ny),
              stroke: T.stone,
              "stroke-dasharray": "3 3",
              "stroke-width": 0.85,
              "stroke-opacity": 0.8,
            });
            el(
              frame,
              "text",
              {
                x: U.r2(pX + pW - 4),
                y: U.r2(ny - 3),
                "text-anchor": "end",
                fill: T.stone,
                "font-family": T.fontMono,
                "font-size": 7.0,
              },
              "Null μ=" + U.fmt(nullMean, 0) + "°"
            );
          }
        } else {
          drawPanelEmpty(frame, w, pH + 24, "Insufficient rounds for frame rotation");
        }

        const sTop = pY + pH + 26;
        el(frame, "line", {
          x1: 12,
          y1: U.r2(sTop),
          x2: U.r2(w - 12),
          y2: U.r2(sTop),
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.4,
          "stroke-width": 0.9,
        });

        const pad = 14;
        const innerW = w - pad * 2;
        const midColX = pad + innerW * 0.5;
        const cellH = Math.max(44, (h - sTop - 8) / 2);
        const row2Y = sTop + cellH;

        el(frame, "line", {
          x1: U.r2(midColX),
          y1: U.r2(sTop + 5),
          x2: U.r2(midColX),
          y2: U.r2(h - 6),
          stroke: T.rule,
          "stroke-width": 0.75,
        });
        el(frame, "line", {
          x1: U.r2(pad),
          y1: U.r2(row2Y),
          x2: U.r2(w - pad),
          y2: U.r2(row2Y),
          stroke: T.ruleSoft,
          "stroke-width": 0.75,
        });

        const cellW = innerW * 0.5 - 10;
        const polyLbl = String(d.polytope.label || "Unclassified");
        const polySub =
          "k*=" +
          U.fmt(d.polytope.terminal_k_star, 2) +
          " · Fac " +
          U.safeNum(d.polytope.faction_count, 0) +
          " · ∠" +
          U.fmt(d.polytope.mean_pairwise_angle_deg, 0) +
          "°";

        el(
          frame,
          "text",
          {
            x: U.r2(pad),
            y: U.r2(sTop + 13),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.3,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "POLYTOPE TOPOLOGY"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(pad),
            y: U.r2(sTop + 28),
            fill: T.indigo,
            "font-family": T.fontSerif,
            "font-size": 12.2,
            "font-weight": 700,
          },
          U.trunc(polyLbl, Math.max(14, Math.floor(cellW / 6.8)))
        );
        el(
          frame,
          "text",
          {
            x: U.r2(pad),
            y: U.r2(sTop + 41),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.6,
          },
          U.trunc(polySub, Math.max(18, Math.floor(cellW / 4.8)))
        );

        const c2x = midColX + 10;
        const shearDet = Boolean(d.shear.detected);
        const migRate =
          d.shear.migration_rate != null ? Math.round(U.safeNum(d.shear.migration_rate, 0) * 100) + "%" : "—";
        const shearSub =
          "Mig " +
          migRate +
          " (" +
          U.safeNum(d.shear.migration_count, 0) +
          ") · Coh " +
          U.fmt(d.shear.within_faction_coherence, 2);

        el(
          frame,
          "text",
          {
            x: U.r2(c2x),
            y: U.r2(sTop + 13),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.3,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "SHEAR & MIGRATION"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(c2x),
            y: U.r2(sTop + 28),
            fill: shearDet ? T.terracotta : T.viridian,
            "font-family": T.fontMono,
            "font-size": 10.6,
            "font-weight": 700,
          },
          shearDet ? "SHEAR ACTIVE (" + U.fmt(d.shear.score, 2) + ")" : "COHERENT · NO SHEAR"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(c2x),
            y: U.r2(sTop + 41),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.6,
          },
          U.trunc(shearSub, Math.max(18, Math.floor(cellW / 4.8)))
        );

        const vtx = d.vortexIdx != null ? U.clamp(d.vortexIdx, 0, 1) : 0;
        el(
          frame,
          "text",
          {
            x: U.r2(pad),
            y: U.r2(row2Y + 13),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.3,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "VORTEX CIRCULATION"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(pad + cellW),
            y: U.r2(row2Y + 13),
            "text-anchor": "end",
            fill: vtx >= 0.25 ? T.aubergine : T.inkStrong,
            "font-family": T.fontMono,
            "font-size": 8.6,
            "font-weight": 700,
          },
          d.vortexIdx != null ? U.fmt(d.vortexIdx, 3) : "—"
        );
        const vBarY = row2Y + 21;
        el(frame, "rect", {
          x: U.r2(pad),
          y: U.r2(vBarY),
          width: U.r2(cellW),
          height: 6,
          fill: T.aubergineSoft,
          stroke: T.rule,
          "stroke-width": 0.65,
        });
        el(frame, "rect", {
          x: U.r2(pad),
          y: U.r2(vBarY),
          width: U.r2(cellW * vtx),
          height: 6,
          fill: T.aubergine,
          "fill-opacity": 0.82,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(pad),
            y: U.r2(row2Y + 39),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.5,
          },
          "Mean v_rad " +
            (d.meanRadVel != null ? (d.meanRadVel >= 0 ? "+" : "") + U.fmt(d.meanRadVel, 3) : "—")
        );

        const lcDet = Boolean(d.limitCycle.detected);
        el(
          frame,
          "text",
          {
            x: U.r2(c2x),
            y: U.r2(row2Y + 13),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.3,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "LIMIT CYCLE REGIME"
        );

        if (lcDet) {
          const bW = Math.min(cellW, 152);
          el(frame, "rect", {
            x: U.r2(c2x),
            y: U.r2(row2Y + 18),
            width: U.r2(bW),
            height: 16,
            rx: 2,
            fill: T.ochreSoft,
            stroke: T.ochre,
            "stroke-width": 1.0,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(c2x + bW / 2),
              y: U.r2(row2Y + 26),
              dy: "0.35em",
              "text-anchor": "middle",
              fill: T.ochre,
              "font-family": T.fontMono,
              "font-size": 7.6,
              "font-weight": 700,
            },
            "● LIMIT CYCLE DETECTED"
          );
          const lcSub =
            "P=" +
            U.fmt(d.limitCycle.period_rounds, 1) +
            "r · |λ|=" +
            U.fmt(d.limitCycle.dominant_magnitude, 3) +
            " · " +
            U.fmt(d.limitCycle.angle_deg, 0) +
            "°";
          el(
            frame,
            "text",
            {
              x: U.r2(c2x),
              y: U.r2(row2Y + 44),
              fill: T.ink,
              "font-family": T.fontMono,
              "font-size": 7.5,
            },
            U.trunc(lcSub, Math.max(18, Math.floor(cellW / 4.8)))
          );
        } else {
          el(
            frame,
            "text",
            {
              x: U.r2(c2x),
              y: U.r2(row2Y + 28),
              fill: T.stone,
              "font-family": T.fontMono,
              "font-size": 9.6,
              "font-weight": 700,
            },
            "NO LIMIT CYCLE"
          );
          const lcSub =
            d.limitCycle.dominant_magnitude != null
              ? "Max |λc|=" +
                U.fmt(d.limitCycle.dominant_magnitude, 3) +
                (d.limitCycle.period_rounds != null
                  ? " · P=" + U.fmt(d.limitCycle.period_rounds, 1) + "r"
                  : "")
              : "No complex cycle above threshold";
          el(
            frame,
            "text",
            {
              x: U.r2(c2x),
              y: U.r2(row2Y + 41),
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.5,
            },
            U.trunc(lcSub, Math.max(18, Math.floor(cellW / 4.8)))
          );
        }
      }
    );

    if (!rots.length) return;

    const pts = rots.map((r, i) => [mapX(i), mapY(U.safeNum(r.principal_angle_deg, 0))]);
    let peakIdx = 0;
    for (let i = 1; i < rots.length; i++) {
      if (U.safeNum(rots[i].principal_angle_deg, 0) > U.safeNum(rots[peakIdx].principal_angle_deg, 0)) {
        peakIdx = i;
      }
    }

    panel.appendInk("topo-rot", (ink) => {
      if (pts.length >= 2) {
        const areaPoly =
          U.r2(pts[0][0]) +
          "," +
          U.r2(pY + pH) +
          " " +
          pts.map((p) => U.r2(p[0]) + "," + U.r2(p[1])).join(" ") +
          " " +
          U.r2(pts[pts.length - 1][0]) +
          "," +
          U.r2(pY + pH);
        el(ink, "polygon", {
          points: areaPoly,
          fill: T.ochre,
          "fill-opacity": isPaper ? 0.11 : 0.16,
        });
        el(ink, "path", {
          d: U.polylinePath(pts),
          fill: "none",
          stroke: T.ochre,
          "stroke-width": 2.05,
          "stroke-linejoin": "round",
        });
      }

      for (let i = 0; i < rots.length; i++) {
        const r = rots[i];
        const rId = r.round != null ? Number(r.round) : i + 2;
        const rIdx = d.roundIdToIdx.has(rId) ? d.roundIdToIdx.get(rId) : Math.max(0, rId - 1);
        const isNow = rIdx === d.time.nowIdx;
        const isPeak = i === peakIdx;
        const dotAttrs = {
          cx: U.r2(pts[i][0]),
          cy: U.r2(pts[i][1]),
          r: isPeak ? 4.1 : 2.9,
          fill: isPeak ? T.terracotta : T.ochre,
          stroke: T.strata,
          "stroke-width": 0.9,
        };
        if (d.seekRound) {
          dotAttrs.className = "k-hit";
          dotAttrs.onClick = () => d.seekRound(rIdx);
        }
        el(ink, "circle", dotAttrs);

        if (r.wedge_splitter) {
          const wx = pts[i][0];
          const wy = pY + pH - 4;
          el(ink, "polygon", {
            points:
              U.r2(wx) +
              "," +
              U.r2(wy - 4.5) +
              " " +
              U.r2(wx + 3.6) +
              "," +
              U.r2(wy + 2) +
              " " +
              U.r2(wx - 3.6) +
              "," +
              U.r2(wy + 2),
            fill: T.terracotta,
            "fill-opacity": 0.75,
          });
        }

        const lblAttrs = {
          x: U.r2(pts[i][0]),
          y: U.r2(pY + pH + 12.5),
          "text-anchor": "middle",
          fill: isNow ? T.ochre : T.inkMuted,
          "font-family": T.fontMono,
          "font-size": 7.7,
          "font-weight": isNow ? 700 : 500,
        };
        if (d.seekRound) {
          lblAttrs.className = "k-hit";
          lblAttrs.onClick = () => d.seekRound(rIdx);
        }
        el(ink, "text", lblAttrs, "R" + rId);
      }
    });

    const pk = rots[peakIdx];
    const pkX = pts[peakIdx][0];
    const pkY = pts[peakIdx][1];
    const refRaw = pk.reframer ? d.shortByName.get(String(pk.reframer)) || String(pk.reframer) : "";
    const pkLbl =
      "Peak " +
      U.fmt(pk.principal_angle_deg, 1) +
      "° · R" +
      (pk.round != null ? pk.round : peakIdx + 2) +
      (refRaw ? " (" + U.trunc(refRaw, 12) + ")" : "");
    const boxW = Math.min(pW - 14, Math.ceil(U.approxTextWidth(pkLbl, 7.6, true) + 12));
    const boxH = 17;

    const cands = [
      { x: pX + 10, y: pY + pH - boxH - 14 },
      { x: pkX - boxW / 2, y: pY + pH - boxH - 14 },
      { x: pX + pW - boxW - 10, y: pY + pH - boxH - 14 },
      { x: pkX + 14, y: pkY + 18 },
      { x: pkX - boxW - 14, y: pkY + 18 },
    ];
    let bestBox = {
      x: U.clamp(pkX + 14, pX + 6, Math.max(pX + 6, pX + pW - boxW - 6)),
      y: U.clamp(pY + pH - boxH - 14, pY + 6, Math.max(pY + 6, pY + pH - boxH - 6)),
      w: boxW,
      h: boxH,
    };
    let bestScore = Infinity;
    for (let c = 0; c < cands.length; c++) {
      const bx = U.clamp(cands[c].x, pX + 6, Math.max(pX + 6, pX + pW - boxW - 6));
      const by = U.clamp(cands[c].y, pY + 6, Math.max(pY + 6, pY + pH - boxH - 6));
      const box = { x: bx, y: by, w: boxW, h: boxH };
      let sc = 0;
      if (boxesOverlap(box, { x: pkX - 10, y: pkY - 10, w: 20, h: 20 }, 0)) sc += 600;
      for (let i = 0; i < pts.length - 1; i++) {
        for (let s = 0; s <= 4; s++) {
          const t = s / 4;
          const sx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t;
          const sy = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t;
          if (sx >= box.x - 4 && sx <= box.x + box.w + 4 && sy >= box.y - 4 && sy <= box.y + box.h + 4) {
            sc += 240;
          }
        }
      }
      sc += 0.12 * Math.hypot(bx + boxW / 2 - pkX, by + boxH / 2 - pkY);
      if (sc < bestScore) {
        bestScore = sc;
        bestBox = box;
      }
    }

    panel.syncEntity("rot-peak", { x: 0, y: 0, contentKey: pkLbl + ":" + T.name }, (g) => {
      const ax = U.clamp(pkX, bestBox.x + 6, bestBox.x + bestBox.w - 6);
      const ay = U.clamp(pkY, bestBox.y + 2, bestBox.y + bestBox.h - 2);
      Glyphs.curvedLeader(g, pkX, pkY, ax, ay, T.terracotta);
      el(g, "circle", {
        cx: U.r2(pkX),
        cy: U.r2(pkY),
        r: 7.2,
        fill: "none",
        stroke: T.terracotta,
        "stroke-width": 1.1,
      });
      el(g, "rect", {
        x: U.r2(bestBox.x),
        y: U.r2(bestBox.y),
        width: U.r2(bestBox.w),
        height: U.r2(bestBox.h),
        rx: 1.5,
        fill: T.paper,
        "fill-opacity": 0.94,
        stroke: T.terracotta,
        "stroke-width": 0.85,
      });
      el(
        g,
        "text",
        {
          x: U.r2(bestBox.x + bestBox.w / 2),
          y: U.r2(bestBox.y + bestBox.h / 2),
          dy: "0.35em",
          "text-anchor": "middle",
          fill: T.inkStrong,
          "font-family": T.fontMono,
          "font-size": 7.5,
          "font-weight": 700,
        },
        U.trunc(pkLbl, Math.max(16, Math.floor((bestBox.w - 8) / 4.7)))
      );
    });
    panel.pruneEntities(["rot-peak"]);
  }

  function mountZone(svg, id, x, y, w, h, letter, heading, rightNote) {
    const bodyStart = Glyphs.drawSectionHeader(svg, x, y, w, letter, heading, rightNote) + 4;
    const bodyH = Math.max(60, y + h - bodyStart);
    el(svg, "rect", {
      x: U.r2(x),
      y: U.r2(bodyStart),
      width: U.r2(w),
      height: U.r2(bodyH),
      fill: T.strata,
      stroke: T.rule,
      "stroke-width": 0.75,
    });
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
    const st = state || {};
    const width = Math.max(640, U.safeNum(cfg.width, 1200));
    const isDossier =
      String(cfg.density || "").toLowerCase() === "dossier" || U.safeNum(cfg.height, 0) >= 940;
    const height = Math.max(540, U.safeNum(cfg.height, isDossier ? 1120 : 760));
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "geometry" });

    const d = extractContext(bundle, st);
    const lcDet = Boolean(d.limitCycle.detected);
    const lcVal = lcDet
      ? "P=" + U.fmt(d.limitCycle.period_rounds, 1) + "r"
      : "NONE";

    const kpis = [
      {
        label: "POLYTOPE",
        value: shortPolytopeLabel(d.polytope.label),
        accent: T.indigo,
        valueColor: T.indigo,
      },
      {
        label: "MAX ROTATION",
        value: d.maxRotDeg != null ? U.fmt(d.maxRotDeg, 1) + "°" : "—",
        accent: d.maxRotDeg != null && d.maxRotDeg >= 75 ? T.ochre : T.indigo,
        valueColor: d.maxRotDeg != null && d.maxRotDeg >= 75 ? T.ochre : T.inkStrong,
      },
      {
        label: "VORTEX IDX",
        value: d.vortexIdx != null ? U.fmt(d.vortexIdx, 3) : "—",
        accent: d.vortexIdx != null && d.vortexIdx >= 0.25 ? T.aubergine : T.indigo,
        valueColor: d.vortexIdx != null && d.vortexIdx >= 0.25 ? T.aubergine : T.inkStrong,
      },
      {
        label: "LIMIT CYCLE",
        value: lcVal,
        accent: lcDet ? T.ochre : T.stone,
        valueColor: lcDet ? T.ochre : T.inkMuted,
      },
      {
        label: "FACILITATORS",
        value: String(d.procList.length),
        accent: d.procList.length > 0 ? T.stone : T.rule,
        valueColor: d.procList.length > 0 ? T.inkStrong : T.inkMuted,
      },
    ];

    const disputeAxis = d.meta.center_of_disagreement
      ? String(d.meta.center_of_disagreement).trim()
      : "";
    const subtitle = disputeAxis
      ? "Dispute Axis: " + disputeAxis
      : (d.meta.title ? U.trunc(d.meta.title, 44) + " — " : "") +
        "Layer 2 geometric descriptor atlas, radial/tangential kinematics & room topology";
    const domainTag = String(d.meta.domain || "DELIBERATION").toUpperCase();

    const mastBot = Glyphs.drawMasthead(svg, width, {
      margin: 40,
      plateId: "PLATE X",
      domainTag,
      title: "Extended Geometric Relationships & Dynamics Atlas",
      subtitle,
      metaRight:
        "N=" +
        d.profiles.length +
        " · " +
        String(d.geom.threshold_mode || "adaptive").toUpperCase() +
        " · LAYER-2",
      kpis,
      kpiCellWidth: 96,
    });

    const m = 40;
    const totalW = width - m * 2;
    const topY = mastBot + 12;
    const botY = height - 42;
    const bodyH = Math.max(240, botY - topY);

    const naCols = buildColumns().filter((c) => !isDescriptorApplicable(c.id, null, d));
    const matRight =
      d.profiles.length +
      " speakers · 11 descriptors" +
      (naCols.length ? " · " + naCols.length + " n/a gated" : "");
    const kinRight = "v_rad vs Orbit · Size = path";
    const topoRight =
      (lcDet ? "● LIMIT CYCLE · " : "") +
      "Max θ=" +
      (d.maxRotDeg != null ? U.fmt(d.maxRotDeg, 1) + "°" : "—");

    if (isDossier) {
      const keyReserve = 72;
      const rowGap = 14;
      const colGap = 20;
      const mainH = bodyH - keyReserve - rowGap;
      const row1H = Math.round(mainH * 0.51);
      const row2H = mainH - row1H;
      const row2Y = topY + row1H + rowGap;

      const leftW = Math.round((totalW - colGap) * 0.51);
      const rightW = totalW - colGap - leftW;
      const rightX = m + leftW + colGap;

      const pA = mountZone(
        svg,
        "geometry-role-matrix",
        m,
        topY,
        totalW,
        row1H,
        "A",
        "Layer 2 Multi-Label Geometric Descriptor & Role Matrix",
        matRight
      );
      renderRoleMatrixPanel(pA, bundle, st, { width: pA.rect.width, height: pA.rect.height });

      const pB = mountZone(
        svg,
        "geometry-kinematics",
        m,
        row2Y,
        leftW,
        row2H,
        "B",
        "Speaker Radial vs Tangential Kinematics",
        kinRight
      );
      renderKinematicsPanel(pB, bundle, st, { width: pB.rect.width, height: pB.rect.height });

      const pC = mountZone(
        svg,
        "geometry-topology",
        rightX,
        row2Y,
        rightW,
        row2H,
        "C",
        "Room Dynamical Regime & Frame Rotation",
        topoRight
      );
      renderTopologyPanel(pC, bundle, st, { width: pC.rect.width, height: pC.rect.height });

      Glyphs.drawLupiGlyphKey(svg, m, row2Y + row2H + 10, totalW);
    } else {
      const rowGap = 14;
      const colGap = 18;
      const row1H = Math.round((bodyH - rowGap) * 0.49);
      const row2H = bodyH - rowGap - row1H;
      const row2Y = topY + row1H + rowGap;

      const leftW = Math.round((totalW - colGap) * 0.5);
      const rightW = totalW - colGap - leftW;
      const rightX = m + leftW + colGap;

      const pA = mountZone(
        svg,
        "geometry-role-matrix",
        m,
        topY,
        totalW,
        row1H,
        "A",
        "Layer 2 Multi-Label Geometric Descriptor Matrix",
        matRight
      );
      renderRoleMatrixPanel(pA, bundle, st, { width: pA.rect.width, height: pA.rect.height });

      const pB = mountZone(
        svg,
        "geometry-kinematics",
        m,
        row2Y,
        leftW,
        row2H,
        "B",
        "Radial vs Tangential Kinematics",
        kinRight
      );
      renderKinematicsPanel(pB, bundle, st, { width: pB.rect.width, height: pB.rect.height });

      const pC = mountZone(
        svg,
        "geometry-topology",
        rightX,
        row2Y,
        rightW,
        row2H,
        "C",
        "Room Dynamical Regime & Frame Rotation",
        topoRight
      );
      renderTopologyPanel(pC, bundle, st, { width: pC.rect.width, height: pC.rect.height });
    }

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "PROVENANCE: Maryanskyy et al. (2603.20324) · ADR-001 Epistemic Applicability Guards (hatched n/a ≠ 0) · Tier 1–3 Calibration",
      "PLATE X · GEOMETRY"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("geometry", "role_matrix", renderRoleMatrixPanel, {
      letter: "A",
      title: "Layer 2 Multi-Label Geometric Descriptor & Role Matrix",
      rightNote: "ADR-001 APPLICABILITY GUARD",
      width: 1080,
      height: 480,
    });
    Panels.register("geometry", "kinematics", renderKinematicsPanel, {
      letter: "B",
      title: "Speaker Radial vs Tangential Kinematics",
      rightNote: "VOICE GLYPHS · EXTENDED ROLES",
      width: 620,
      height: 460,
    });
    Panels.register("geometry", "topology", renderTopologyPanel, {
      letter: "C",
      title: "Room Dynamical Regime & Frame Rotation",
      rightNote: "θ_rot(t) · POLYTOPE · LIMIT CYCLE",
      width: 620,
      height: 440,
    });
  }

  return {
    render,
    panels: {
      role_matrix: renderRoleMatrixPanel,
      kinematics: renderKinematicsPanel,
      topology: renderTopologyPanel,
    },
  };
});
