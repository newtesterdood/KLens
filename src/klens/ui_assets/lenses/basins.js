(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.basins = mod;
  root.KLensLensBasins = mod;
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

  function formatConfPct(wfConf) {
    if (wfConf == null || !Number.isFinite(Number(wfConf))) return "—";
    return Math.round(U.clamp(Number(wfConf), 0, 1) * 100) + "%";
  }

  function formatTcert(tCert, lam2) {
    if (lam2 != null && Number.isFinite(Number(lam2)) && Number(lam2) >= 0.999) return "uncert";
    if (tCert == null || !Number.isFinite(Number(tCert)) || Number(tCert) >= 999) return "uncert";
    return Math.round(Number(tCert)) + "r";
  }

  function percentile(arr, q) {
    if (!arr.length) return 1;
    const sorted = arr.slice().sort((a, b) => a - b);
    const idx = U.clamp(Math.floor(q * (sorted.length - 1)), 0, sorted.length - 1);
    return sorted[idx];
  }

  function divFillColor(val, scale) {
    const u = U.clamp(val / Math.max(0.2, scale), -1, 1);
    const isPaper = T.name === "paper";
    const neutral = isPaper ? T.strataWarm : T.heatMid;
    const maxMix = isPaper ? 0.36 : 0.44;
    if (u < 0) return U.blendHex(neutral, T.viridian, Math.pow(-u, 0.78) * maxMix);
    if (u > 0) return U.blendHex(neutral, T.terracotta, Math.pow(u, 0.78) * maxMix);
    return neutral;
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
      U.trunc(message || "Phase-portrait unavailable", 74)
    );
  }

  function cleanPoleLabel(raw, maxChars) {
    if (!raw) return "";
    const joined = String(raw)
      .split("/")
      .map((part) => part.trim())
      .filter(Boolean)
      .join(" · ");
    return U.trunc(joined, maxChars || 36);
  }

  function extractContext(bundle, state) {
    const b = bundle || {};
    const st = state || {};
    const meta = b.meta || {};
    const lenses = b.lenses || {};
    const bas = lenses.basins || {};
    const rig = lenses.rigor || {};
    const time = U.resolveTime(b, st);
    const focusSet = U.normalizeFocus(st.focus);
    const onFocusSpeaker = typeof st.onFocusSpeaker === "function" ? st.onFocusSpeaker : null;

    const profileById = Glyphs.buildSpeakerProfileMap(b);
    const profileByName = new Map();
    const idByName = new Map();
    const speakersArr = Array.isArray(b.speakers) ? b.speakers : [];
    for (let i = 0; i < speakersArr.length; i++) {
      const sp = speakersArr[i];
      if (!sp) continue;
      const sid = sp.id != null ? Number(sp.id) : i;
      if (sp.name != null) idByName.set(String(sp.name), sid);
    }
    profileById.forEach((prof) => {
      if (prof && prof.name) profileByName.set(String(prof.name), prof);
    });

    const gridX = Array.isArray(bas.grid_x) ? bas.grid_x.map(Number) : [];
    const gridY = Array.isArray(bas.grid_y) ? bas.grid_y.map(Number) : [];
    const divGrid = Array.isArray(bas.divergence) ? bas.divergence : [];
    const vxGrid = Array.isArray(bas.Vx) ? bas.Vx : [];
    const vyGrid = Array.isArray(bas.Vy) ? bas.Vy : [];
    const speedGrid = Array.isArray(bas.speed) ? bas.speed : [];
    const traj2d = Array.isArray(bas.trajectories_2d) ? bas.trajectories_2d : [];
    const appearedMask = Array.isArray(bas.appeared_mask) ? bas.appeared_mask : [];
    const centroid2d = Array.isArray(bas.centroid_2d) ? bas.centroid_2d : [];
    const termCentroid = Array.isArray(bas.terminal_centroid_2d)
      ? bas.terminal_centroid_2d
      : centroid2d.length
        ? centroid2d[centroid2d.length - 1]
        : null;
    const basSpeakers = Array.isArray(bas.speakers) ? bas.speakers : [];
    const basShort = Array.isArray(bas.short_speakers) ? bas.short_speakers : [];
    const displacements = Array.isArray(bas.speaker_displacements) ? bas.speaker_displacements : [];
    const fidelity =
      bas.displacement_fidelity && typeof bas.displacement_fidelity === "object"
        ? bas.displacement_fidelity
        : {};
    const radProf =
      bas.radial_profile && typeof bas.radial_profile === "object" ? bas.radial_profile : {};
    const poles = bas.poles || bas.axis_poles || {};
    const evr = Array.isArray(bas.explained_variance_ratio) ? bas.explained_variance_ratio : [];

    const isStationary = Boolean(bas.is_stationary) || gridX.length < 2 || gridY.length < 2;

    const contractiveFrac =
      bas.contractive_area_fraction != null && Number.isFinite(Number(bas.contractive_area_fraction))
        ? U.clamp(Number(bas.contractive_area_fraction), 0, 1)
        : null;
    const centerDiv =
      bas.center_divergence != null && Number.isFinite(Number(bas.center_divergence))
        ? Number(bas.center_divergence)
        : null;
    const meanDiv =
      bas.mean_divergence != null && Number.isFinite(Number(bas.mean_divergence))
        ? Number(bas.mean_divergence)
        : null;
    const wfConf =
      bas.koopman_fit_confidence != null && Number.isFinite(Number(bas.koopman_fit_confidence))
        ? Number(bas.koopman_fit_confidence)
        : rig.walk_forward_confidence != null && Number.isFinite(Number(rig.walk_forward_confidence))
          ? Number(rig.walk_forward_confidence)
          : null;
    const wfErr =
      bas.koopman_walk_forward_error != null &&
      Number.isFinite(Number(bas.koopman_walk_forward_error))
        ? Number(bas.koopman_walk_forward_error)
        : fidelity.relative_error != null && Number.isFinite(Number(fidelity.relative_error))
          ? Number(fidelity.relative_error)
          : null;
    const lam2 =
      bas.lambda_2 != null && Number.isFinite(Number(bas.lambda_2))
        ? Number(bas.lambda_2)
        : meta.summary && meta.summary.final_lambda2 != null
          ? Number(meta.summary.final_lambda2)
          : null;
    const tCertRaw =
      bas.t_cert != null
        ? bas.t_cert
        : meta.summary && meta.summary.final_t_cert_koopman != null
          ? meta.summary.final_t_cert_koopman
          : null;

    return {
      meta,
      bas,
      time,
      focusSet,
      onFocusSpeaker,
      profileById,
      profileByName,
      idByName,
      gridX,
      gridY,
      divGrid,
      vxGrid,
      vyGrid,
      speedGrid,
      traj2d,
      appearedMask,
      centroid2d,
      termCentroid,
      basSpeakers,
      basShort,
      displacements,
      fidelity,
      radProf,
      poles,
      evr,
      isStationary,
      contractiveFrac,
      centerDiv,
      meanDiv,
      wfConf,
      wfConfPct: formatConfPct(wfConf),
      wfErr,
      lam2,
      tCertStr: formatTcert(tCertRaw, lam2),
    };
  }

  function resolveSpeakerProfile(d, name, idx) {
    const sid = d.idByName.has(String(name)) ? d.idByName.get(String(name)) : idx;
    const prof = d.profileById.get(sid) || d.profileByName.get(String(name)) || null;
    return { sid, prof };
  }

  function renderPhasePortraitPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(240, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(220, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const isPaper = T.name === "paper";

    panel.clearInk();
    panel.pruneEntities([]);

    if (d.isStationary) {
      panel.mountFrame("bas-stat:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        drawPanelEmpty(
          frame,
          w,
          h,
          "Stationary or low-variance dialogue — 2D Koopman phase portrait suppressed"
        );
      });
      return;
    }

    const showInlineKey = Boolean(cfg.showGlyphKey) && h >= 440;
    const keyH = showInlineKey ? 68 : 0;
    const pX = 36;
    const pY = 26;
    const pW = Math.max(120, w - pX - 18);
    const pH = Math.max(110, h - pY - 56 - keyH);

    const xMin = d.gridX[0];
    const xMax = d.gridX[d.gridX.length - 1];
    const yMin = d.gridY[0];
    const yMax = d.gridY[d.gridY.length - 1];
    const xSpan = xMax - xMin || 1;
    const ySpan = yMax - yMin || 1;

    const mapX = (vx) => pX + ((vx - xMin) / xSpan) * pW;
    const mapY = (vy) => pY + pH - ((vy - yMin) / ySpan) * pH;

    const absDivs = [];
    for (let iy = 0; iy < d.divGrid.length; iy++) {
      const row = d.divGrid[iy];
      if (!Array.isArray(row)) continue;
      for (let ix = 0; ix < row.length; ix++) {
        const v = Math.abs(U.safeNum(row[ix], 0));
        if (Number.isFinite(v)) absDivs.push(v);
      }
    }
    const divScale = Math.max(0.35, percentile(absDivs, 0.94));
    const clipId = "klens-bas-field-" + Math.round(w) + "-" + Math.round(h);

    panel.mountFrame(
      "bas-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + d.gridX.length + ":" + T.name,
      (frame) => {
        const defs = el(frame, "defs");
        const cp = el(defs, "clipPath", { id: clipId });
        el(cp, "rect", { x: U.r2(pX), y: U.r2(pY), width: U.r2(pW), height: U.r2(pH) });

        const fieldG = el(frame, "g", { "clip-path": "url(#" + clipId + ")" });
        const nx = d.gridX.length;
        const ny = d.gridY.length;
        const cellW = pW / Math.max(1, nx - 1);
        const cellH = pH / Math.max(1, ny - 1);

        el(fieldG, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(pH),
          fill: isPaper ? T.strataWarm : T.heatMid,
        });

        for (let iy = 0; iy < ny; iy++) {
          const row = d.divGrid[iy];
          if (!Array.isArray(row)) continue;
          const cy = mapY(d.gridY[iy]);
          const y0 = Math.floor(cy - cellH * 0.5);
          const y1 = Math.ceil(cy + cellH * 0.5);
          for (let ix = 0; ix < nx; ix++) {
            const val = U.safeNum(row[ix], 0);
            const cx = mapX(d.gridX[ix]);
            const x0 = Math.floor(cx - cellW * 0.5);
            const x1 = Math.ceil(cx + cellW * 0.5);
            el(fieldG, "rect", {
              x: x0,
              y: y0,
              width: Math.max(1, x1 - x0),
              height: Math.max(1, y1 - y0),
              fill: divFillColor(val, divScale),
            });
          }
        }

        if (xMin < 0 && xMax > 0) {
          el(fieldG, "line", {
            x1: U.r2(mapX(0)),
            y1: U.r2(pY),
            x2: U.r2(mapX(0)),
            y2: U.r2(pY + pH),
            stroke: T.inkFaint,
            "stroke-dasharray": "3 3",
            "stroke-width": 0.7,
            "stroke-opacity": 0.45,
          });
        }
        if (yMin < 0 && yMax > 0) {
          el(fieldG, "line", {
            x1: U.r2(pX),
            y1: U.r2(mapY(0)),
            x2: U.r2(pX + pW),
            y2: U.r2(mapY(0)),
            stroke: T.inkFaint,
            "stroke-dasharray": "3 3",
            "stroke-width": 0.7,
            "stroke-opacity": 0.45,
          });
        }

        const speeds = [];
        for (let iy = 0; iy < ny; iy++) {
          const rVx = d.vxGrid[iy];
          const rVy = d.vyGrid[iy];
          if (!Array.isArray(rVx) || !Array.isArray(rVy)) continue;
          for (let ix = 0; ix < nx; ix++) {
            const sp = Math.hypot(U.safeNum(rVx[ix], 0), U.safeNum(rVy[ix], 0));
            if (sp > 1e-6) speeds.push(sp);
          }
        }
        const p90Speed = Math.max(1e-4, percentile(speeds, 0.9));
        const stride = nx >= 16 ? 2 : 1;
        const maxArrowLen = Math.min(cellW, cellH) * stride * 0.74;

        for (let iy = 1; iy < ny - 1; iy += stride) {
          const rVx = d.vxGrid[iy];
          const rVy = d.vyGrid[iy];
          if (!Array.isArray(rVx) || !Array.isArray(rVy)) continue;
          for (let ix = 1; ix < nx - 1; ix += stride) {
            const vx = U.safeNum(rVx[ix], 0);
            const vy = U.safeNum(rVy[ix], 0);
            const sp = Math.hypot(vx, vy);
            if (sp < p90Speed * 0.04) continue;
            const sx = mapX(d.gridX[ix]);
            const sy = mapY(d.gridY[iy]);
            const dxRaw = (vx / xSpan) * pW;
            const dyRaw = (-vy / ySpan) * pH;
            const rawLen = Math.hypot(dxRaw, dyRaw) || 1;
            const ux = dxRaw / rawLen;
            const uy = dyRaw / rawLen;
            const magNorm = U.clamp(Math.sqrt(sp / p90Speed), 0.22, 1.0);
            const len = Math.max(5.5, magNorm * maxArrowLen);
            const ex = sx + ux * len;
            const ey = sy + uy * len;
            const headLen = Math.min(4.6, len * 0.36);
            const wing = headLen * 0.58;
            const hx1 = ex - ux * headLen - uy * wing;
            const hy1 = ey - uy * headLen + ux * wing;
            const hx2 = ex - ux * headLen + uy * wing;
            const hy2 = ey - uy * headLen - ux * wing;
            const op = U.r2(0.28 + 0.42 * magNorm);
            el(fieldG, "path", {
              d:
                "M " +
                U.r2(sx) +
                " " +
                U.r2(sy) +
                " L " +
                U.r2(ex) +
                " " +
                U.r2(ey) +
                " M " +
                U.r2(hx1) +
                " " +
                U.r2(hy1) +
                " L " +
                U.r2(ex) +
                " " +
                U.r2(ey) +
                " L " +
                U.r2(hx2) +
                " " +
                U.r2(hy2),
              fill: "none",
              stroke: T.ink,
              "stroke-width": 0.9,
              "stroke-linecap": "round",
              "stroke-linejoin": "round",
              "stroke-opacity": op,
            });
          }
        }

        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(pH),
          fill: "none",
          stroke: T.ruleHeavy,
          "stroke-opacity": 0.42,
          "stroke-width": 0.9,
        });

        const pc1Neg = cleanPoleLabel(d.poles.pc1_neg || d.poles.x_neg, 34);
        const pc1Pos = cleanPoleLabel(d.poles.pc1_pos || d.poles.x_pos, 34);
        const pc2Pos = cleanPoleLabel(d.poles.pc2_pos || d.poles.z_pos, 36);
        const pc2Neg = cleanPoleLabel(d.poles.pc2_neg || d.poles.z_neg, 36);

        const ev1 = d.evr[0] != null ? Math.round(Number(d.evr[0]) * 100) + "%" : "";
        const ev2 = d.evr[1] != null ? Math.round(Number(d.evr[1]) * 100) + "%" : "";

        if (pc2Pos) {
          el(
            frame,
            "text",
            {
              x: U.r2(pX + pW / 2),
              y: U.r2(pY - 8),
              "text-anchor": "middle",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.6,
              "font-weight": 600,
            },
            "▲ " + pc2Pos + (ev2 ? "  (PC2 " + ev2 + ")" : "")
          );
        }
        if (pc2Neg) {
          el(
            frame,
            "text",
            {
              x: U.r2(pX + pW / 2),
              y: U.r2(pY + pH + 14),
              "text-anchor": "middle",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.5,
            },
            "▼ " + pc2Neg
          );
        }
        if (pc1Neg) {
          el(
            frame,
            "text",
            {
              x: U.r2(pX),
              y: U.r2(pY + pH + 28),
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.5,
            },
            "◄ " + pc1Neg
          );
        }
        if (pc1Pos) {
          el(
            frame,
            "text",
            {
              x: U.r2(pX + pW),
              y: U.r2(pY + pH + 28),
              "text-anchor": "end",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.5,
            },
            pc1Pos + (ev1 ? " (" + ev1 + ")" : "") + " ►"
          );
        }

        const cbY = pY + pH + 41;
        const cbW = Math.min(180, pW * 0.4);
        const cbX = pX + (pW - cbW) / 2;
        const nSwatches = 14;
        const swW = cbW / nSwatches;
        for (let i = 0; i < nSwatches; i++) {
          const u = -1 + (2 * (i + 0.5)) / nSwatches;
          el(frame, "rect", {
            x: U.r2(cbX + i * swW),
            y: U.r2(cbY - 3.5),
            width: U.r2(swW + 0.4),
            height: 7,
            fill: divFillColor(u * divScale, divScale),
          });
        }
        el(frame, "rect", {
          x: U.r2(cbX),
          y: U.r2(cbY - 3.5),
          width: U.r2(cbW),
          height: 7,
          fill: "none",
          stroke: T.rule,
          "stroke-width": 0.65,
        });
        el(
          frame,
          "text",
          {
            x: U.r2(cbX - 6),
            y: U.r2(cbY),
            dy: "0.35em",
            "text-anchor": "end",
            fill: T.viridian,
            "font-family": T.fontMono,
            "font-size": 7.3,
            "font-weight": 700,
          },
          "∇·v < 0 Sink"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(cbX + cbW + 6),
            y: U.r2(cbY),
            dy: "0.35em",
            fill: T.terracotta,
            "font-family": T.fontMono,
            "font-size": 7.3,
            "font-weight": 700,
          },
          "∇·v > 0 Source"
        );

        if (showInlineKey) {
          Glyphs.drawLupiGlyphKey(frame, 12, pY + pH + 54, w - 24);
        }
      }
    );

    const nT = d.traj2d.length;
    const tCap = nT > 0 ? U.clamp(d.time.nowIdx, 0, nT - 1) : 0;
    const nSpk = d.basSpeakers.length;
    const labelItems = [];
    const obstacles = [];
    const activeIds = [];

    panel.appendInk("bas-trajectories", (ink) => {
      const centPts = [];
      for (let t = 0; t <= Math.min(tCap, d.centroid2d.length - 1); t++) {
        const pt = d.centroid2d[t];
        if (Array.isArray(pt) && pt.length >= 2) {
          centPts.push([mapX(U.safeNum(pt[0], 0)), mapY(U.safeNum(pt[1], 0))]);
        }
      }
      if (centPts.length >= 2) {
        el(ink, "path", {
          d: U.polylinePath(centPts),
          fill: "none",
          stroke: T.inkStrong,
          "stroke-width": 1.6,
          "stroke-dasharray": "4 2.5",
          "stroke-opacity": 0.72,
        });
      }
      if (centPts.length) {
        const lastC = centPts[centPts.length - 1];
        el(ink, "path", {
          d: Glyphs.fourPointStarPath(lastC[0], lastC[1], 6.4, 2.3),
          fill: T.inkStrong,
          stroke: T.paper,
          "stroke-width": 0.85,
        });
        obstacles.push({ x: lastC[0] - 9, y: lastC[1] - 9, w: 18, h: 18 });
      }

      for (let s = 0; s < nSpk; s++) {
        const name = d.basSpeakers[s];
        const shortName = d.basShort[s] || name;
        const { sid, prof } = resolveSpeakerProfile(d, name, s);
        const isFocused = d.focusSet.size === 0 || d.focusSet.has(Number(sid));
        const role = prof ? prof.role : "Consensus";
        const isProc = prof ? prof.isProcedural : false;
        const strokeCol = prof ? Glyphs.roleColor(role, isProc) : T.mineralPalette[s % T.mineralPalette.length];

        const pts = [];
        for (let t = 0; t <= tCap; t++) {
          const row = d.traj2d[t];
          if (!Array.isArray(row) || !Array.isArray(row[s])) continue;
          const appRow = d.appearedMask[t];
          if (Array.isArray(appRow) && appRow[s] === false) continue;
          const px = U.clamp(mapX(U.safeNum(row[s][0], 0)), pX + 4, pX + pW - 4);
          const py = U.clamp(mapY(U.safeNum(row[s][1], 0)), pY + 4, pY + pH - 4);
          if (!pts.length || Math.hypot(px - pts[pts.length - 1][0], py - pts[pts.length - 1][1]) > 0.6) {
            pts.push([px, py]);
          }
        }

        if (!pts.length && nT > 0 && Array.isArray(d.traj2d[tCap]) && Array.isArray(d.traj2d[tCap][s])) {
          const pt = d.traj2d[tCap][s];
          pts.push([
            U.clamp(mapX(U.safeNum(pt[0], 0)), pX + 4, pX + pW - 4),
            U.clamp(mapY(U.safeNum(pt[1], 0)), pY + 4, pY + pH - 4),
          ]);
        }
        if (!pts.length) continue;

        const op = isFocused ? 0.92 : 0.22;
        if (pts.length >= 2) {
          el(ink, "path", {
            d: U.polylinePath(pts),
            fill: "none",
            stroke: strokeCol,
            "stroke-width": isFocused ? 1.5 : 0.9,
            "stroke-opacity": isFocused ? 0.68 : 0.16,
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
          });
        }

        const startPt = pts[0];
        const endPt = pts[pts.length - 1];
        const dSize = 3.4;
        el(ink, "polygon", {
          points:
            U.r2(startPt[0]) +
            "," +
            U.r2(startPt[1] - dSize) +
            " " +
            U.r2(startPt[0] + dSize) +
            "," +
            U.r2(startPt[1]) +
            " " +
            U.r2(startPt[0]) +
            "," +
            U.r2(startPt[1] + dSize) +
            " " +
            U.r2(startPt[0] - dSize) +
            "," +
            U.r2(startPt[1]),
          fill: T.paper,
          stroke: strokeCol,
          "stroke-width": 1.1,
          "stroke-opacity": op,
        });

        obstacles.push({ x: endPt[0] - 13, y: endPt[1] - 13, w: 26, h: 26 });

        const eid = "spk:" + sid;
        activeIds.push(eid);
        panel.syncEntity(
          eid,
          { x: endPt[0], y: endPt[1], contentKey: role + ":" + (isFocused ? "1" : "0") + ":" + T.name },
          (g) => {
            const inner = el(g, "g", { opacity: isFocused ? 1 : 0.24 });
            Glyphs.drawVoiceGlyph(inner, {
              cx: 0,
              cy: 0,
              role,
              isProcedural: isProc,
              anchoringNorm: prof ? prof.anchoringNorm : 0.45,
              uptakeNorm: prof ? prof.uptakeNorm : 0.45,
              active: true,
              baseRadius: isFocused ? 5.2 : 4.4,
              color: strokeCol,
              entityId: sid,
              onClick: d.onFocusSpeaker
                ? (e) => d.onFocusSpeaker(sid, !!(e && e.shiftKey))
                : null,
            });
          }
        );

        const lbl = U.trunc(shortName, 14);
        labelItems.push({
          sid,
          ax: endPt[0],
          ay: endPt[1],
          w: Math.ceil(U.approxTextWidth(lbl, 8.2, false) + 10),
          h: 15,
          text: lbl,
          color: strokeCol,
          isFocused,
          priority: (isFocused ? 100 : 10) + (prof && (prof.isOrthogonal || prof.isProcedural) ? 40 : 0),
        });
      }
    });

    activeIds.push("labels");
    panel.syncEntity("labels", { x: 0, y: 0, contentKey: tCap + ":" + d.focusSet.size + ":" + T.name }, (lblLayer) => {
      const placed = Glyphs.solveBoxLabels(
        labelItems,
        { x: pX + 4, y: pY + 4, w: pW - 8, h: pH - 8 },
        obstacles
      );
      for (let i = 0; i < placed.length; i++) {
        const p = placed[i];
        const b = p.box;
        const op = p.isFocused ? 0.96 : 0.26;
        const tx = U.clamp(p.ax, b.x + 4, b.x + b.w - 4);
        const ty = U.clamp(p.ay, b.y + 2, b.y + b.h - 2);
        const gAttrs = { opacity: op };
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
            "font-size": 8.2,
            "font-weight": 600,
          },
          p.text
        );
      }
    });

    panel.pruneEntities(activeIds);
  }

  function renderRadialProfilePanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(220, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(170, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const rp = d.radProf || {};
    const radii = Array.isArray(rp.radii) ? rp.radii.map(Number) : [];
    const meanV = Array.isArray(rp.mean_v_rad) ? rp.mean_v_rad.map(Number) : [];
    const stdV = Array.isArray(rp.std_v_rad) ? rp.std_v_rad.map(Number) : [];
    const nPts = Math.min(radii.length, meanV.length);
    const isPaper = T.name === "paper";

    panel.clearInk();
    panel.pruneEntities([]);

    if (d.isStationary || nPts < 2) {
      panel.mountFrame("rad-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "Insufficient spatial coverage for radial velocity profile");
      });
      return;
    }

    const barSectionH = Math.max(46, Math.min(62, Math.round(h * 0.2)));
    const pX = 46;
    const pY = 20;
    const pW = Math.max(110, w - pX - 16);
    const pH = Math.max(70, h - pY - barSectionH - 36);

    const rMin = 0;
    const rMax = Math.max(0.25, ...radii) * 1.06;
    const yVals = [0];
    for (let i = 0; i < nPts; i++) {
      const m = U.safeNum(meanV[i], 0);
      const s = U.safeNum(stdV[i], 0);
      yVals.push(m + s, m - s);
    }
    const rawYMin = Math.min(-0.15, ...yVals);
    const rawYMax = Math.max(0.15, ...yVals);
    const yPad = Math.max(0.08, (rawYMax - rawYMin) * 0.12);
    const yMin = rawYMin - yPad;
    const yMax = rawYMax + yPad;

    const mapX = (r) => pX + ((U.clamp(r, rMin, rMax) - rMin) / (rMax - rMin || 1)) * pW;
    const mapY = (v) => pY + pH - ((U.clamp(v, yMin, yMax) - yMin) / (yMax - yMin || 1)) * pH;
    const yZero = mapY(0);

    panel.mountFrame(
      "rad:" + U.r2(w) + "x" + U.r2(h) + ":" + U.r2(yMin) + ":" + U.r2(yMax) + ":" + T.name,
      (frame) => {
        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(Math.max(0, yZero - pY)),
          fill: T.terracottaSoft,
          "fill-opacity": isPaper ? 0.52 : 0.36,
        });
        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(yZero),
          width: U.r2(pW),
          height: U.r2(Math.max(0, pY + pH - yZero)),
          fill: T.viridianSoft,
          "fill-opacity": isPaper ? 0.56 : 0.38,
        });

        U.niceTicks(yMin, yMax, 5).forEach((tv) => {
          const gy = mapY(tv);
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
              fill: Math.abs(tv) < 1e-6 ? T.inkStrong : T.inkFaint,
              "font-family": T.fontMono,
              "font-size": 7.9,
              "font-weight": Math.abs(tv) < 1e-6 ? 700 : 400,
            },
            U.fmt(tv, 2)
          );
        });

        el(frame, "line", {
          x1: U.r2(pX),
          y1: U.r2(yZero),
          x2: U.r2(pX + pW),
          y2: U.r2(yZero),
          stroke: T.inkStrong,
          "stroke-dasharray": "4 3",
          "stroke-width": 1.05,
          "stroke-opacity": 0.78,
        });

        el(
          frame,
          "text",
          {
            x: U.r2(pX + pW - 6),
            y: U.r2(pY + 11),
            "text-anchor": "end",
            fill: T.terracotta,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 700,
          },
          "v_rad > 0 ESCAPE"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(pX + pW - 6),
            y: U.r2(pY + pH - 6),
            "text-anchor": "end",
            fill: T.viridian,
            "font-family": T.fontMono,
            "font-size": 7.4,
            "font-weight": 700,
          },
          "v_rad < 0 SINK"
        );

        el(frame, "rect", {
          x: U.r2(pX),
          y: U.r2(pY),
          width: U.r2(pW),
          height: U.r2(pH),
          fill: "none",
          stroke: T.rule,
          "stroke-width": 0.75,
        });

        U.niceTicks(rMin, rMax, 5).forEach((rv) => {
          const gx = mapX(rv);
          if (gx < pX - 2 || gx > pX + pW + 2) return;
          el(
            frame,
            "text",
            {
              x: U.r2(gx),
              y: U.r2(pY + pH + 13),
              "text-anchor": "middle",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.8,
            },
            U.fmt(rv, 1)
          );
        });
        el(
          frame,
          "text",
          {
            x: U.r2(pX + pW / 2),
            y: U.r2(pY + pH + 24),
            "text-anchor": "middle",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.4,
          },
          "Radius r from Room Centroid  (shaded = ±1σ)"
        );

        const sTop = pY + pH + 34;
        el(frame, "line", {
          x1: U.r2(12),
          y1: U.r2(sTop),
          x2: U.r2(w - 12),
          y2: U.r2(sTop),
          stroke: T.rule,
          "stroke-width": 0.75,
        });

        const cf = d.contractiveFrac != null ? d.contractiveFrac : 0;
        const cfPct = d.contractiveFrac != null ? Math.round(cf * 100) + "%" : "—";
        const cDivStr =
          d.centerDiv != null ? (d.centerDiv >= 0 ? "+" : "") + U.fmt(d.centerDiv, 2) : "—";

        el(
          frame,
          "text",
          {
            x: U.r2(14),
            y: U.r2(sTop + 14),
            fill: T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.5,
            "font-weight": 700,
            "letter-spacing": "0.08em",
          },
          "CONTRACTIVE AREA FRACTION"
        );
        el(
          frame,
          "text",
          {
            x: U.r2(w - 14),
            y: U.r2(sTop + 14),
            "text-anchor": "end",
            fill: cf >= 0.6 ? T.viridian : cf >= 0.4 ? T.ochre : T.terracotta,
            "font-family": T.fontMono,
            "font-size": 8.3,
            "font-weight": 700,
          },
          cfPct + "  ·  Center ∇·v " + cDivStr
        );

        const bx = 14;
        const by = sTop + 23;
        const bw = Math.max(80, w - 28);
        const bh = 8;
        el(frame, "rect", {
          x: U.r2(bx),
          y: U.r2(by),
          width: U.r2(bw),
          height: bh,
          fill: T.terracottaSoft,
          stroke: T.rule,
          "stroke-width": 0.7,
        });
        el(frame, "rect", {
          x: U.r2(bx),
          y: U.r2(by),
          width: U.r2(bw * cf),
          height: bh,
          fill: T.viridian,
          "fill-opacity": 0.78,
        });
      }
    );

    panel.appendInk("rad-curve", (ink) => {
      const upperPts = [];
      const lowerPts = [];
      const linePts = [];
      for (let i = 0; i < nPts; i++) {
        const px = mapX(radii[i]);
        const m = U.safeNum(meanV[i], 0);
        const s = U.safeNum(stdV[i], 0);
        linePts.push([px, mapY(m), m]);
        upperPts.push([px, mapY(m + s)]);
        lowerPts.push([px, mapY(m - s)]);
      }

      if (upperPts.length >= 2) {
        const band = upperPts
          .map((p) => U.r2(p[0]) + "," + U.r2(p[1]))
          .concat(lowerPts.slice().reverse().map((p) => U.r2(p[0]) + "," + U.r2(p[1])))
          .join(" ");
        el(ink, "polygon", {
          points: band,
          fill: T.indigo,
          "fill-opacity": isPaper ? 0.14 : 0.22,
        });
      }

      if (linePts.length >= 2) {
        el(ink, "path", {
          d: U.polylinePath(linePts),
          fill: "none",
          stroke: T.indigo,
          "stroke-width": 2.2,
          "stroke-linejoin": "round",
        });
      }

      for (let i = 0; i < linePts.length; i++) {
        const pt = linePts[i];
        el(ink, "circle", {
          cx: U.r2(pt[0]),
          cy: U.r2(pt[1]),
          r: 3.1,
          fill: pt[2] < 0 ? T.viridian : T.terracotta,
          stroke: T.strata,
          "stroke-width": 0.85,
        });
      }
    });
  }

  function renderDisplacementAuditPanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const w = Math.max(240, U.safeNum(cfg.width, panel.rect.width));
    const h = Math.max(160, U.safeNum(cfg.height, panel.rect.height));
    const d = extractContext(bundle, state);
    const items = d.displacements;

    panel.clearInk();
    panel.pruneEntities([]);

    if (!items.length) {
      panel.mountFrame("disp-empty:" + U.r2(w) + "x" + U.r2(h) + ":" + T.name, (frame) => {
        drawPanelEmpty(frame, w, h, "No causal 1-step displacement audit available");
      });
      return;
    }

    const firstStep = items[0] || {};
    const stepStr =
      firstStep.step_round_from != null && firstStep.step_round_to != null
        ? "R" + firstStep.step_round_from + "→R" + firstStep.step_round_to
        : "1-STEP";
    const meanCos =
      d.fidelity.mean_cosine != null && Number.isFinite(Number(d.fidelity.mean_cosine))
        ? Number(d.fidelity.mean_cosine)
        : null;

    let maxAbsV = 0.25;
    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      if (!it) continue;
      const a = Math.abs(U.safeNum(it.obs_v_rad, 0));
      const p = Math.abs(U.safeNum(it.pred_v_rad, 0));
      if (a > maxAbsV) maxAbsV = a;
      if (p > maxAbsV) maxAbsV = p;
    }
    maxAbsV *= 1.1;

    const twoCol = w >= 720 && items.length > 6;
    const cols = twoCol ? 2 : 1;
    const rowsPerCol = Math.ceil(items.length / cols);

    panel.mountFrame(
      "disp-frame:" + U.r2(w) + "x" + U.r2(h) + ":" + cols + ":" + items.length + ":" + T.name,
      (frame) => {
        const bannerLeft =
          (d.fidelity.is_causal !== false ? "CAUSAL " : "") +
          stepStr +
          "  ·  WF FIT CONF " +
          d.wfConfPct +
          "  ·  WF ERR " +
          (d.wfErr != null ? U.fmt(d.wfErr, 3) : "—") +
          "  ·  T_CERT " +
          d.tCertStr;
        el(
          frame,
          "text",
          {
            x: 14,
            y: 15,
            fill: d.wfConf != null && d.wfConf < 0.5 ? T.ochre : T.inkStrong,
            "font-family": T.fontMono,
            "font-size": 7.9,
            "font-weight": 700,
          },
          U.trunc(bannerLeft, Math.max(24, Math.floor((w - 130) / 4.9)))
        );

        const cosLabel =
          "MEAN COS " + (meanCos != null ? (meanCos >= 0 ? "+" : "") + U.fmt(meanCos, 2) : "—");
        el(
          frame,
          "text",
          {
            x: U.r2(w - 14),
            y: 15,
            "text-anchor": "end",
            fill: meanCos != null && meanCos >= 0.35 ? T.viridian : T.inkMuted,
            "font-family": T.fontMono,
            "font-size": 7.9,
            "font-weight": 700,
          },
          cosLabel
        );

        el(frame, "line", {
          x1: 12,
          y1: 22,
          x2: U.r2(w - 12),
          y2: 22,
          stroke: T.rule,
          "stroke-width": 0.8,
        });

        const ly = h - 10;
        let lx = 14;
        const leg = [
          { col: T.viridian, label: "Obs v_rad < 0 (Conv)", solid: true },
          { col: T.terracotta, label: "Obs v_rad > 0 (Div)", solid: true },
          { col: T.indigo, label: "Pred v_rad (EDMD)", solid: false },
        ];
        for (let i = 0; i < leg.length; i++) {
          const li = leg[i];
          const iw = 16 + U.approxTextWidth(li.label, 7.4, true);
          if (lx + iw > w - 12) break;
          el(frame, "rect", {
            x: U.r2(lx),
            y: U.r2(ly - 3.5),
            width: 10,
            height: 6,
            fill: li.solid ? li.col : T.indigoSoft,
            stroke: li.col,
            "stroke-width": li.solid ? 0.5 : 1.0,
          });
          el(
            frame,
            "text",
            {
              x: U.r2(lx + 14),
              y: U.r2(ly),
              dy: "0.35em",
              fill: T.inkMuted,
              "font-family": T.fontMono,
              "font-size": 7.4,
            },
            li.label
          );
          lx += iw + 12;
        }
      }
    );

    const topY = 36;
    const availH = Math.max(60, h - topY - 24);
    const rowH = Math.min(34, availH / Math.max(1, rowsPerCol));
    const colGap = 24;
    const colW = twoCol ? (w - 28 - colGap) / 2 : w - 28;

    panel.appendInk("disp-rows", (ink) => {
      for (let c = 0; c < cols; c++) {
        const cx = 14 + c * (colW + colGap);
        if (c === 1) {
          el(ink, "line", {
            x1: U.r2(cx - colGap / 2),
            y1: 26,
            x2: U.r2(cx - colGap / 2),
            y2: U.r2(h - 22),
            stroke: T.rule,
            "stroke-width": 0.75,
          });
        }
        const nameW = Math.min(126, colW * 0.34);
        const cosW = 54;
        const barStart = cx + nameW + 6;
        const barW = Math.max(64, colW - nameW - cosW - 14);
        const barMid = barStart + barW / 2;

        el(
          ink,
          "text",
          {
            x: U.r2(cx + 18),
            y: 33,
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.1,
            "font-weight": 700,
          },
          "SPEAKER"
        );
        el(
          ink,
          "text",
          {
            x: U.r2(barMid),
            y: 33,
            "text-anchor": "middle",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.1,
            "font-weight": 700,
          },
          "← INWARD  |  OUTWARD →"
        );
        el(
          ink,
          "text",
          {
            x: U.r2(cx + colW),
            y: 33,
            "text-anchor": "end",
            fill: T.inkFaint,
            "font-family": T.fontMono,
            "font-size": 7.1,
            "font-weight": 700,
          },
          "ALIGN"
        );

        el(ink, "line", {
          x1: U.r2(barMid),
          y1: U.r2(topY),
          x2: U.r2(barMid),
          y2: U.r2(topY + rowsPerCol * rowH),
          stroke: T.inkFaint,
          "stroke-dasharray": "2 2",
          "stroke-width": 0.75,
          "stroke-opacity": 0.65,
        });
      }

      for (let i = 0; i < items.length; i++) {
        const it = items[i];
        if (!it) continue;
        const c = twoCol ? Math.floor(i / rowsPerCol) : 0;
        const r = twoCol ? i % rowsPerCol : i;
        const cx = 14 + c * (colW + colGap);
        const ry = topY + r * rowH;
        const midY = ry + rowH * 0.5;

        const sid = it.speaker_id != null ? Number(it.speaker_id) : i;
        const { prof } = resolveSpeakerProfile(d, it.speaker, sid);
        const role = prof ? prof.role : it.is_orthogonal ? "Orthogonal" : "Consensus";
        const isProc = prof ? prof.isProcedural : false;
        const roleCol = Glyphs.roleColor(role, isProc);
        const isFocused = d.focusSet.size === 0 || d.focusSet.has(sid);

        const rowAttrs = { opacity: isFocused ? 1 : 0.25 };
        if (d.onFocusSpeaker) {
          rowAttrs.className = "k-hit";
          rowAttrs.onClick = (e) => d.onFocusSpeaker(sid, !!(e && e.shiftKey));
        }
        const rg = el(ink, "g", rowAttrs);

        if (r > 0) {
          el(rg, "line", {
            x1: U.r2(cx),
            y1: U.r2(ry),
            x2: U.r2(cx + colW),
            y2: U.r2(ry),
            stroke: T.ruleSoft,
            "stroke-width": 0.6,
          });
        }

        Glyphs.drawVoiceGlyph(rg, {
          cx: cx + 7,
          cy: midY,
          role,
          isProcedural: isProc,
          anchoringNorm: prof ? prof.anchoringNorm : 0.45,
          uptakeNorm: prof ? prof.uptakeNorm : 0.35,
          active: it.moved !== false,
          baseRadius: 3.8,
          color: roleCol,
          showArc: false,
          showAura: false,
        });

        const nameW = Math.min(126, colW * 0.34);
        const cosW = 54;
        const barStart = cx + nameW + 6;
        const barW = Math.max(64, colW - nameW - cosW - 14);
        const barMid = barStart + barW / 2;
        const halfBar = barW * 0.48;

        const maxNameChars = Math.max(8, Math.floor((nameW - 18) / 5.4));
        el(
          rg,
          "text",
          {
            x: U.r2(cx + 18),
            y: U.r2(midY),
            dy: "0.35em",
            fill: it.moved === false ? T.inkMuted : T.inkStrong,
            "font-family": T.fontSans,
            "font-size": 8.6,
            "font-weight": it.moved === false ? 400 : 600,
          },
          U.trunc(it.short_speaker || it.speaker || "Speaker", maxNameChars)
        );

        const obsV = U.safeNum(it.obs_v_rad, 0);
        const predV = U.safeNum(it.pred_v_rad, 0);
        const obsPx = (U.clamp(obsV, -maxAbsV, maxAbsV) / maxAbsV) * halfBar;
        const predPx = (U.clamp(predV, -maxAbsV, maxAbsV) / maxAbsV) * halfBar;
        const barH = Math.max(4, Math.min(6, rowH * 0.24));

        el(rg, "rect", {
          x: U.r2(obsPx >= 0 ? barMid : barMid + obsPx),
          y: U.r2(midY - barH - 0.8),
          width: U.r2(Math.max(1.5, Math.abs(obsPx))),
          height: U.r2(barH),
          fill: obsV <= 0 ? T.viridian : T.terracotta,
          "fill-opacity": 0.88,
        });

        el(rg, "rect", {
          x: U.r2(predPx >= 0 ? barMid : barMid + predPx),
          y: U.r2(midY + 0.8),
          width: U.r2(Math.max(1.5, Math.abs(predPx))),
          height: U.r2(barH),
          fill: T.indigoSoft,
          stroke: T.indigo,
          "stroke-width": 0.9,
        });

        const cosVal =
          it.cosine_alignment != null && Number.isFinite(Number(it.cosine_alignment))
            ? Number(it.cosine_alignment)
            : null;
        const cosCol =
          cosVal == null
            ? T.inkFaint
            : cosVal >= 0.35
              ? T.viridian
              : cosVal <= -0.35
                ? T.terracotta
                : T.inkMuted;
        el(
          rg,
          "text",
          {
            x: U.r2(cx + colW),
            y: U.r2(midY),
            dy: "0.35em",
            "text-anchor": "end",
            fill: cosCol,
            "font-family": T.fontMono,
            "font-size": 8.2,
            "font-weight": 700,
          },
          cosVal != null ? (cosVal >= 0 ? "+" : "") + U.fmt(cosVal, 2) : "—"
        );
      }
    });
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
    const height = Math.max(540, U.safeNum(cfg.height, isDossier ? 1100 : 760));
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "basins" });

    const d = extractContext(bundle, st);
    const cfCol =
      d.contractiveFrac == null
        ? T.indigo
        : d.contractiveFrac >= 0.65
          ? T.viridian
          : d.contractiveFrac >= 0.4
            ? T.ochre
            : T.terracotta;
    const divCol =
      d.centerDiv == null ? T.inkMuted : d.centerDiv < 0 ? T.viridian : T.terracotta;
    const l2Col =
      d.lam2 == null
        ? T.indigo
        : d.lam2 >= 1.0
          ? T.terracotta
          : d.lam2 >= 0.85
            ? T.ochre
            : T.viridian;

    const kpis = [
      {
        label: "CONTRACTIVE %",
        value: d.contractiveFrac != null ? Math.round(d.contractiveFrac * 100) + "%" : "—",
        accent: cfCol,
        valueColor: cfCol,
      },
      {
        label: "CENTER DIV",
        value:
          d.centerDiv != null ? (d.centerDiv >= 0 ? "+" : "") + U.fmt(d.centerDiv, 2) : "—",
        accent: divCol,
        valueColor: divCol,
      },
      {
        label: "WF FIT CONF",
        value: d.wfConfPct,
        accent: d.wfConf != null && d.wfConf < 0.5 ? T.ochre : T.viridian,
        valueColor: d.wfConf != null && d.wfConf < 0.5 ? T.ochre : T.inkStrong,
      },
      {
        label: "SPECTRAL |λ₂|",
        value: d.lam2 != null ? U.fmt(d.lam2, 3) : "—",
        accent: l2Col,
        valueColor: l2Col,
      },
      {
        label: "T_CERT",
        value: d.tCertStr,
        accent: d.tCertStr === "uncert" ? T.terracotta : T.indigo,
        valueColor: d.tCertStr === "uncert" ? T.terracotta : T.inkStrong,
      },
    ];

    const disputeAxis = d.meta.center_of_disagreement
      ? String(d.meta.center_of_disagreement).trim()
      : "";
    const subtitle = disputeAxis
      ? "Dispute Axis: " + disputeAxis
      : (d.meta.title ? U.trunc(d.meta.title, 44) + " — " : "") +
        "2D Koopman velocity streamlines, divergence field ∇·v & causal 1-step audit";
    const domainTag = String(d.meta.domain || "DELIBERATION").toUpperCase();

    const mastBot = Glyphs.drawMasthead(svg, width, {
      margin: 40,
      plateId: "PLATE IX",
      domainTag,
      title: "Koopman Dynamical Phase-Portrait & Basins",
      subtitle,
      metaRight:
        "N=" +
        d.basSpeakers.length +
        " · GRID " +
        d.gridX.length +
        "×" +
        d.gridY.length +
        " · STREAMFLOW",
      kpis,
      kpiCellWidth: 96,
    });

    const m = 40;
    const totalW = width - m * 2;
    const topY = mastBot + 12;
    const botY = height - 42;
    const bodyH = Math.max(240, botY - topY);

    const ppRight =
      "∇·v mean " +
      (d.meanDiv != null ? (d.meanDiv >= 0 ? "+" : "") + U.fmt(d.meanDiv, 2) : "—") +
      " · ◇ Start → Voice Glyph";
    const radRight =
      "Sink " +
      (d.contractiveFrac != null ? Math.round(d.contractiveFrac * 100) + "%" : "—") +
      " · ±1σ band";
    const dispRight = "WF " + d.wfConfPct + " · T_cert " + d.tCertStr + " · Causal 1-step";

    if (isDossier) {
      const keyReserve = 72;
      const rowGap = 14;
      const colGap = 20;
      const mainH = bodyH - keyReserve - rowGap;
      const row1H = Math.round(mainH * 0.62);
      const row2H = mainH - row1H;
      const row2Y = topY + row1H + rowGap;

      const leftW = Math.round((totalW - colGap) * 0.59);
      const rightW = totalW - colGap - leftW;
      const rightX = m + leftW + colGap;

      const pA = mountZone(
        svg,
        "basins-phase-portrait",
        m,
        topY,
        leftW,
        row1H,
        "A",
        "Koopman Phase Portrait & Divergence Field",
        ppRight
      );
      renderPhasePortraitPanel(pA, bundle, st, { width: pA.rect.width, height: pA.rect.height });

      const pB = mountZone(
        svg,
        "basins-radial-profile",
        rightX,
        topY,
        rightW,
        row1H,
        "B",
        "Radial Velocity Profile v_rad(r)",
        radRight
      );
      renderRadialProfilePanel(pB, bundle, st, { width: pB.rect.width, height: pB.rect.height });

      const pC = mountZone(
        svg,
        "basins-displacement-audit",
        m,
        row2Y,
        totalW,
        row2H,
        "C",
        "Causal 1-Step Predicted vs Actual Speaker Displacement Audit",
        dispRight
      );
      renderDisplacementAuditPanel(pC, bundle, st, { width: pC.rect.width, height: pC.rect.height });

      Glyphs.drawLupiGlyphKey(svg, m, row2Y + row2H + 10, totalW);
    } else {
      const colGap = 18;
      const rowGap = 14;
      const leftW = Math.round((totalW - colGap) * 0.55);
      const rightW = totalW - colGap - leftW;
      const rightX = m + leftW + colGap;

      const rightTopH = Math.round((bodyH - rowGap) * 0.45);
      const rightBotH = bodyH - rowGap - rightTopH;
      const rightBotY = topY + rightTopH + rowGap;

      const pA = mountZone(
        svg,
        "basins-phase-portrait",
        m,
        topY,
        leftW,
        bodyH,
        "A",
        "Koopman Phase Portrait & Divergence Field",
        ppRight
      );
      renderPhasePortraitPanel(pA, bundle, st, { width: pA.rect.width, height: pA.rect.height });

      const pB = mountZone(
        svg,
        "basins-radial-profile",
        rightX,
        topY,
        rightW,
        rightTopH,
        "B",
        "Radial Velocity Profile v_rad(r)",
        radRight
      );
      renderRadialProfilePanel(pB, bundle, st, { width: pB.rect.width, height: pB.rect.height });

      const pC = mountZone(
        svg,
        "basins-displacement-audit",
        rightX,
        rightBotY,
        rightW,
        rightBotH,
        "C",
        "Causal 1-Step Displacement Audit",
        dispRight
      );
      renderDisplacementAuditPanel(pC, bundle, st, { width: pC.rect.width, height: pC.rect.height });
    }

    Glyphs.drawColophon(
      svg,
      width,
      height,
      "PROVENANCE: Khan & Dey (2608.05956) Koopman Vector Field & Causal 1-Step Audit · WF Fit Conf paired with T_cert",
      "PLATE IX · BASINS"
    );

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("basins", "phase_portrait", renderPhasePortraitPanel, {
      letter: "A",
      title: "Koopman Phase Portrait & Divergence Field",
      rightNote: "∇·v · STREAMLINES · VOICE GLYPHS",
      width: 680,
      height: 560,
    });
    Panels.register("basins", "radial_profile", renderRadialProfilePanel, {
      letter: "B",
      title: "Radial Velocity Profile v_rad(r)",
      rightNote: "SINK VS ESCAPE · ±1σ",
      width: 560,
      height: 420,
    });
    Panels.register("basins", "displacement_audit", renderDisplacementAuditPanel, {
      letter: "C",
      title: "Causal 1-Step Predicted vs Actual Displacement Audit",
      rightNote: "WF FIT CONF · T_CERT",
      width: 900,
      height: 380,
    });
  }

  return {
    render,
    panels: {
      phase_portrait: renderPhasePortraitPanel,
      radial_profile: renderRadialProfilePanel,
      displacement_audit: renderDisplacementAuditPanel,
    },
  };
});
