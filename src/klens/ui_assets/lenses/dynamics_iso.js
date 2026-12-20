(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.dynamics = mod;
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

  function readGrid2D(arr, nGrid) {
    if (!Array.isArray(arr) || !arr.length || nGrid <= 0) return null;
    if (Array.isArray(arr[0])) return arr;
    const out = [];
    for (let r = 0; r < nGrid; r++) {
      out.push(arr.slice(r * nGrid, (r + 1) * nGrid));
    }
    return out;
  }

  function sampleGridIndices(n, maxN) {
    if (n <= maxN) {
      const idx = [];
      for (let i = 0; i < n; i++) idx.push(i);
      return idx;
    }
    const idx = [];
    for (let k = 0; k < maxN; k++) {
      idx.push(Math.round((k * (n - 1)) / (maxN - 1)));
    }
    return idx;
  }

  function interpSurface(heights2d, gridX, gridZ, x, z) {
    if (!heights2d || !gridX || !gridZ || gridX.length < 2 || gridZ.length < 2) return 0;
    const nx = gridX.length;
    const nz = gridZ.length;
    const x0 = gridX[0];
    const x1 = gridX[nx - 1];
    const z0 = gridZ[0];
    const z1 = gridZ[nz - 1];
    const tx = U.clamp((x - x0) / (x1 - x0 || 1), 0, 1) * (nx - 1);
    const tz = U.clamp((z - z0) / (z1 - z0 || 1), 0, 1) * (nz - 1);
    const ix = Math.min(nx - 2, Math.floor(tx));
    const iz = Math.min(nz - 2, Math.floor(tz));
    const fx = tx - ix;
    const fz = tz - iz;
    const h00 = U.safeNum(heights2d[iz] && heights2d[iz][ix], 0);
    const h10 = U.safeNum(heights2d[iz] && heights2d[iz][ix + 1], 0);
    const h01 = U.safeNum(heights2d[iz + 1] && heights2d[iz + 1][ix], 0);
    const h11 = U.safeNum(heights2d[iz + 1] && heights2d[iz + 1][ix + 1], 0);
    return U.lerp(U.lerp(h00, h10, fx), U.lerp(h01, h11, fx), fz);
  }

  function mineralRegimeColor(regime) {
    const r = String(regime || "").toLowerCase();
    if (r.includes("converg") || r.includes("consens") || r.includes("align")) return T.viridian;
    if (r.includes("diverg") || r.includes("polar") || r.includes("splinter")) return T.terracotta;
    if (r.includes("deadlock") || r.includes("stall") || r.includes("oscill") || r.includes("meta")) {
      return T.ochre;
    }
    return T.indigo;
  }

  function topologicalStyle(stateStr) {
    const raw = String(stateStr || "Convergence").trim();
    const low = raw.toLowerCase();
    if (low.includes("dissol") || low.includes("faction")) {
      return { label: raw.toUpperCase(), color: T.terracotta, soft: T.terracottaSoft };
    }
    if (low.includes("dissent")) {
      return { label: raw.toUpperCase(), color: T.aubergine, soft: T.aubergineSoft };
    }
    if (low.includes("migrat")) {
      return { label: raw.toUpperCase(), color: T.ochre, soft: T.ochreSoft };
    }
    return { label: raw.toUpperCase(), color: T.viridian, soft: T.viridianSoft };
  }

  function resolve2DConvergenceVerdict(bundle, curRound, summary, time, nSpeakers) {
    const lam2 = curRound.lambda_2 != null ? Number(curRound.lambda_2) : Number(summary.final_lambda2);
    const regRaw = String(curRound.regime || summary.final_regime || "").toLowerCase();
    const spreadRatio = summary.spread_ratio != null ? Number(summary.spread_ratio) : null;
    const isConverging =
      (Number.isFinite(lam2) && lam2 < 0.85) ||
      regRaw.includes("converg") ||
      (spreadRatio != null && Number.isFinite(spreadRatio) && spreadRatio < 0.82);
    const isDivergent =
      (Number.isFinite(lam2) && lam2 >= 1.0) ||
      regRaw.includes("diverg") ||
      regRaw.includes("polar");

    const kStar = curRound.k_star != null ? Number(curRound.k_star) : null;
    const nActive = Math.max(1, U.safeNum(curRound.active_count, nSpeakers || 1));
    const kUtil = kStar != null && Number.isFinite(kStar) ? kStar / nActive : null;

    const integ = (bundle && bundle.lenses && bundle.lenses.integrity) || {};
    const fcr = integ.false_consensus_risk != null ? Number(integ.false_consensus_risk) : null;
    const novRates = Array.isArray(integ.round_novelty_rates) ? integ.round_novelty_rates : [];
    const curNov =
      novRates[time.nowIdx] != null && Number.isFinite(Number(novRates[time.nowIdx]))
        ? Number(novRates[time.nowIdx])
        : null;

    const lowDiversity =
      (kStar != null && Number.isFinite(kStar) && kStar < 1.65) ||
      (kUtil != null && kUtil < 0.22) ||
      (curNov != null && curNov < 0.25) ||
      (fcr != null && Number.isFinite(fcr) && fcr >= 0.5);

    if (isConverging && lowDiversity) {
      return {
        label: "Homogeneous Lock-In Risk",
        shortLabel: "LOCK-IN RISK",
        color: T.ochre,
        soft: T.ochreSoft,
      };
    }
    if (isConverging) {
      return {
        label: "Grounded Convergence",
        shortLabel: "GROUNDED",
        color: T.viridian,
        soft: T.viridianSoft,
      };
    }
    if (isDivergent) {
      return {
        label: "Divergent Polarization",
        shortLabel: "DIVERGENT",
        color: T.terracotta,
        soft: T.terracottaSoft,
      };
    }
    return {
      label: "Metastable Friction",
      shortLabel: "METASTABLE",
      color: T.ochre,
      soft: T.ochreSoft,
    };
  }

  function mineralBasinColor(bi) {
    const pal =
      Array.isArray(T.mineralPalette) && T.mineralPalette.length ? T.mineralPalette : T.palette;
    return pal[Math.abs(bi || 0) % pal.length];
  }

  function mineralSpeakerColor(idx, profile) {
    const prof = profile || {};
    if (prof.isProcedural) return T.stone;
    if (prof.isOrthogonal) return T.aubergine;
    const roleLow = String(prof.role || "").toLowerCase();
    if (roleLow.includes("contra")) return T.terracotta;
    if (roleLow.includes("out")) return T.ochre;
    return mineralBasinColor(idx);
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
          fill: T.strata,
          stroke: T.rule,
          "stroke-dasharray": "4 3",
          "stroke-width": 0.75,
        }),
        ctx.text(U.trunc(message || "No deliberation rounds available", 76), {
          x: U.r2(x + w / 2),
          y: U.r2(y + h / 2),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-sans",
          "font-size": 11.5,
          fill: T.inkMuted,
        }),
      ])
    );
  }

  function renderIsoStagePanel(panel, bundle, state, opts) {
    const cfg = opts || {};
    const ctx = cfg.ctx || Svg.contextFor(panel.frameLayer);
    const st = state || {};
    const w = panel.rect.width;
    const h = panel.rect.height;

    const meta = (bundle && bundle.meta) || {};
    const summary = meta.summary || {};
    const rounds = Array.isArray(bundle && bundle.rounds) ? bundle.rounds : [];
    const speakers = Array.isArray(bundle && bundle.speakers) ? bundle.speakers : [];
    const basins = Array.isArray(bundle && bundle.basins) ? bundle.basins : [];
    const terrain = (bundle && bundle.terrain) || {};

    if (!rounds.length) {
      panel.mountFrame("iso-empty:" + U.r2(w) + "x" + U.r2(h), (frame) => {
        addEmptyNotice(frame, ctx, 12, 12, w - 24, h - 24, "No deliberation rounds available");
      });
      return { projectedSpeakers: [] };
    }

    const focusSet = U.normalizeFocus(st.focus);
    const basinFocus = st.basinFocus != null ? st.basinFocus : null;
    const terrainMode = st.terrainMode === "peaks" ? "peaks" : "wells";
    const time = U.resolveTime(bundle, st);
    const curRound = rounds[time.nowIdx] || {};
    const profileMap =
      Glyphs && typeof Glyphs.buildSpeakerProfileMap === "function"
        ? Glyphs.buildSpeakerProfileMap(bundle)
        : new Map();

    const speakerMap = new Map();
    speakers.forEach((s, idx) => {
      const sid = Number(s.id);
      const prof = profileMap.get(sid) || {};
      speakerMap.set(
        sid,
        Object.assign(
          {
            _idx: idx,
            _prof: prof,
            _color: mineralSpeakerColor(idx, prof),
          },
          s
        )
      );
    });

    const nGrid = U.safeNum(terrain.n_grid, 0);
    const heights2d = readGrid2D(terrain.heights, nGrid);
    const basinMap2d = readGrid2D(terrain.basin_map, nGrid);
    const gridX = Array.isArray(terrain.grid_x) && terrain.grid_x.length ? terrain.grid_x : null;
    const gridZ = Array.isArray(terrain.grid_z) && terrain.grid_z.length ? terrain.grid_z : null;

    let halfExt = U.safeNum(terrain.half_extent, 0);
    if (halfExt <= 0) {
      let maxCoord = 1.5;
      rounds.forEach((r) => {
        if (Array.isArray(r.centroid_3d)) {
          maxCoord = Math.max(
            maxCoord,
            Math.abs(r.centroid_3d[0] || 0),
            Math.abs(r.centroid_3d[2] || 0)
          );
        }
        (r.speaker_states || []).forEach((ss) => {
          if (Array.isArray(ss.pos_3d)) {
            maxCoord = Math.max(
              maxCoord,
              Math.abs(ss.pos_3d[0] || 0),
              Math.abs(ss.pos_3d[2] || 0)
            );
          }
        });
      });
      halfExt = maxCoord * 1.15;
    }

    let minH = Infinity;
    let maxH = -Infinity;
    if (heights2d) {
      for (let r = 0; r < heights2d.length; r++) {
        const row = heights2d[r] || [];
        for (let c = 0; c < row.length; c++) {
          const v = U.safeNum(row[c], 0);
          if (v < minH) minH = v;
          if (v > maxH) maxH = v;
        }
      }
    }
    if (!Number.isFinite(minH) || !Number.isFinite(maxH) || minH === maxH) {
      minH = 0;
      maxH = Math.max(1, U.safeNum(terrain.max_height, 1));
    }
    const hSpan = Math.max(0.25, maxH - minH);
    const nonNegativeTerrain = minH >= -1e-4 && maxH > 0;
    const heightSign = nonNegativeTerrain
      ? terrainMode === "wells"
        ? -1
        : 1
      : terrainMode === "peaks"
        ? -1
        : 1;

    function toElevation(rawY) {
      return U.safeNum(rawY, 0) * heightSign;
    }

    const legendBarH = 26;
    const vpX = 8;
    const vpY = 8;
    const vpW = Math.max(100, w - 16);
    const vpH = Math.max(100, h - legendBarH - 12);

    const az = (38 * Math.PI) / 180;
    const cosA = Math.cos(az);
    const sinA = Math.sin(az);
    const sinP = Math.sin((30 * Math.PI) / 180);

    const maxIsoX = halfExt * (cosA + sinA);
    const scaleX = Math.min((vpW * 0.43) / maxIsoX, (vpH * 0.34) / (maxIsoX * sinP));
    const scaleY = (vpH * 0.24) / hSpan;
    const cx = vpX + vpW * 0.5;
    const cy = vpY + vpH * (terrainMode === "wells" ? 0.44 : 0.6);

    function project(x, rawY, z) {
      const yVal = toElevation(rawY);
      const rx = x * cosA - z * sinA;
      const rz = x * sinA + z * cosA;
      return {
        x: cx + rx * scaleX,
        y: cy + rz * scaleX * sinP - yVal * scaleY,
        depth: rz,
      };
    }

    const clipId = "klens-dyn-clip-" + Math.round(w) + "x" + Math.round(h);
    const basePlaneRaw = nonNegativeTerrain
      ? terrainMode === "wells"
        ? maxH * 1.08
        : minH
      : terrainMode === "wells"
        ? minH
        : maxH;

    panel.mountFrame("iso-terrain:" + U.r2(w) + "x" + U.r2(h) + ":" + terrainMode + ":" + T.name, (frame) => {
      Svg.appendChild(
        frame,
        ctx.el("defs", {}, [
          ctx.el("clipPath", { id: clipId }, [
            ctx.el("rect", {
              x: U.r2(vpX),
              y: U.r2(vpY),
              width: U.r2(vpW),
              height: U.r2(vpH),
            }),
          ]),
        ])
      );

      const terrainG = ctx.el("g", { "clip-path": "url(#" + clipId + ")" });
      const corners = [
        project(-halfExt, basePlaneRaw, -halfExt),
        project(halfExt, basePlaneRaw, -halfExt),
        project(halfExt, basePlaneRaw, halfExt),
        project(-halfExt, basePlaneRaw, halfExt),
      ];
      terrainG.add(
        ctx.el("polygon", {
          points: corners.map((c) => U.r2(c.x) + "," + U.r2(c.y)).join(" "),
          fill: T.paper,
          "fill-opacity": 0.72,
          stroke: T.rule,
          "stroke-opacity": 0.7,
          "stroke-width": 0.9,
        })
      );

      if (heights2d && gridX && gridZ && nGrid >= 2) {
        const sxIdx = sampleGridIndices(gridX.length, 21);
        const szIdx = sampleGridIndices(gridZ.length, 21);
        const quads = [];
        for (let iz = 0; iz < szIdx.length - 1; iz++) {
          const r0 = szIdx[iz];
          const r1 = szIdx[iz + 1];
          for (let ix = 0; ix < sxIdx.length - 1; ix++) {
            const c0 = sxIdx[ix];
            const c1 = sxIdx[ix + 1];
            const h00 = U.safeNum(heights2d[r0] && heights2d[r0][c0], 0);
            const h10 = U.safeNum(heights2d[r0] && heights2d[r0][c1], 0);
            const h11 = U.safeNum(heights2d[r1] && heights2d[r1][c1], 0);
            const h01 = U.safeNum(heights2d[r1] && heights2d[r1][c0], 0);
            const p00 = project(gridX[c0], h00, gridZ[r0]);
            const p10 = project(gridX[c1], h10, gridZ[r0]);
            const p11 = project(gridX[c1], h11, gridZ[r1]);
            const p01 = project(gridX[c0], h01, gridZ[r1]);
            const avgH = (h00 + h10 + h11 + h01) * 0.25;
            const normH = U.clamp((avgH - minH) / hSpan, 0, 1);
            const bRaw = basinMap2d && basinMap2d[r0] ? basinMap2d[r0][c0] : -1;
            const baseCol = bRaw >= 0 && basins[bRaw] ? mineralBasinColor(bRaw) : T.indigo;
            const fillHex = U.blendHex(T.surfaceBase, baseCol, 0.14 + normH * 0.26);
            quads.push({
              depth: (p00.depth + p10.depth + p11.depth + p01.depth) * 0.25,
              pts:
                U.r2(p00.x) +
                "," +
                U.r2(p00.y) +
                " " +
                U.r2(p10.x) +
                "," +
                U.r2(p10.y) +
                " " +
                U.r2(p11.x) +
                "," +
                U.r2(p11.y) +
                " " +
                U.r2(p01.x) +
                "," +
                U.r2(p01.y),
              fill: fillHex,
              stroke: U.blendHex(T.surfaceWire, baseCol, 0.3 + normH * 0.28),
              normH,
            });
          }
        }
        quads.sort((a, b) => a.depth - b.depth);
        const meshG = ctx.el("g", {});
        for (let i = 0; i < quads.length; i++) {
          const q = quads[i];
          meshG.add(
            ctx.el("polygon", {
              points: q.pts,
              fill: q.fill,
              "fill-opacity": U.r2(0.78 + q.normH * 0.15),
              stroke: q.stroke,
              "stroke-opacity": U.r2(0.28 + q.normH * 0.28),
              "stroke-width": 0.65,
            })
          );
        }
        terrainG.add(meshG);
      } else {
        const steps = 12;
        const gridG = ctx.el("g", {});
        for (let i = 0; i <= steps; i++) {
          const u = -halfExt + (2 * halfExt * i) / steps;
          const a1 = project(u, 0, -halfExt);
          const a2 = project(u, 0, halfExt);
          const b1 = project(-halfExt, 0, u);
          const b2 = project(halfExt, 0, u);
          gridG.add(
            ctx.el("line", {
              x1: U.r2(a1.x),
              y1: U.r2(a1.y),
              x2: U.r2(a2.x),
              y2: U.r2(a2.y),
              stroke: T.indigo,
              "stroke-opacity": 0.18,
              "stroke-width": 0.7,
            }),
            ctx.el("line", {
              x1: U.r2(b1.x),
              y1: U.r2(b1.y),
              x2: U.r2(b2.x),
              y2: U.r2(b2.y),
              stroke: T.indigo,
              "stroke-opacity": 0.18,
              "stroke-width": 0.7,
            })
          );
        }
        terrainG.add(gridG);
      }

      const contours = Array.isArray(terrain.contours) ? terrain.contours : [];
      if (contours.length) {
        const cG = ctx.el("g", {});
        const stepC = Math.max(1, Math.ceil(contours.length / 8));
        for (let ci = 0; ci < contours.length; ci += stepC) {
          const cObj = contours[ci];
          const segs = Array.isArray(cObj && cObj.segments) ? cObj.segments : [];
          let pathD = "";
          const segStride = Math.max(1, Math.floor(segs.length / 180));
          for (let si = 0; si < segs.length; si += segStride) {
            const s = segs[si];
            if (!Array.isArray(s) || s.length < 4) continue;
            const h1 = heights2d
              ? interpSurface(heights2d, gridX, gridZ, s[0], s[1])
              : U.safeNum(cObj.level, 0);
            const h2 = heights2d
              ? interpSurface(heights2d, gridX, gridZ, s[2], s[3])
              : U.safeNum(cObj.level, 0);
            const p1 = project(s[0], h1, s[1]);
            const p2 = project(s[2], h2, s[3]);
            pathD += "M" + U.r2(p1.x) + " " + U.r2(p1.y) + "L" + U.r2(p2.x) + " " + U.r2(p2.y);
          }
          if (pathD) {
            cG.add(
              ctx.el("path", {
                d: pathD,
                fill: "none",
                stroke: T.indigo,
                "stroke-opacity": 0.34,
                "stroke-width": 0.85,
              })
            );
          }
        }
        terrainG.add(cG);
      }

      const poles = meta.axis_poles || {};
      const poleCoords = [
        { txt: poles.x_neg ? "← " + U.trunc(poles.x_neg, 24) : "", x: vpX + 8, y: vpY + vpH - 12, anchor: "start" },
        { txt: poles.x_pos ? U.trunc(poles.x_pos, 24) + " →" : "", x: vpX + vpW - 8, y: vpY + vpH - 12, anchor: "end" },
        { txt: poles.z_pos ? "↑ " + U.trunc(poles.z_pos, 24) : "", x: vpX + 8, y: vpY + 13, anchor: "start" },
        { txt: poles.z_neg ? U.trunc(poles.z_neg, 24) + " ↓" : "", x: vpX + vpW - 8, y: vpY + 13, anchor: "end" },
      ];
      poleCoords.forEach((pc) => {
        if (!pc.txt) return;
        terrainG.add(
          ctx.text(pc.txt, {
            x: U.r2(pc.x),
            y: U.r2(pc.y),
            "text-anchor": pc.anchor,
            className: "k-mono",
            "font-size": 8.6,
            fill: T.inkMuted,
          })
        );
      });

      Svg.appendChild(frame, terrainG);

      Svg.appendChild(
        frame,
        ctx.el("line", {
          x1: 10,
          y1: U.r2(h - legendBarH),
          x2: U.r2(w - 10),
          y2: U.r2(h - legendBarH),
          stroke: T.ruleSoft,
          "stroke-width": 0.7,
        })
      );

      const legendY = h - legendBarH * 0.5;
      const legendItems = [
        { label: "Converging", color: T.viridian },
        { label: "Metastable", color: T.ochre },
        { label: "Diverging", color: T.terracotta },
        { label: "Forecast", color: T.indigo },
        { label: "Orthogonal ✦", color: T.aubergine },
      ];
      let lx = 12;
      legendItems.forEach((li) => {
        if (lx + 64 > w - 10) return;
        Svg.appendChild(
          frame,
          ctx.el("circle", { cx: U.r2(lx + 3.5), cy: U.r2(legendY), r: 2.9, fill: li.color })
        );
        Svg.appendChild(
          frame,
          ctx.text(li.label, {
            x: U.r2(lx + 10),
            y: U.r2(legendY),
            dy: "0.35em",
            className: "k-sans",
            "font-size": 8.6,
            fill: T.inkMuted,
          })
        );
        lx += U.approxTextWidth(li.label, 8.6, false) + 22;
      });
    });

    const basinLabelItems = [];
    const statesNow = Array.isArray(curRound.speaker_states) ? curRound.speaker_states : [];
    const projectedSpeakers = statesNow.map((ss, idx) => {
      const sid = Number(ss.speaker_id);
      const sp = speakerMap.get(sid) || { id: sid, short_name: "S" + sid, _prof: {}, _color: mineralBasinColor(idx) };
      const pos = Array.isArray(ss.pos_3d) ? ss.pos_3d : [0, 0, 0];
      const sx3 = U.safeNum(pos[0], 0);
      const sz3 = U.safeNum(pos[2], 0);
      const sy3 =
        ss.surface_y != null
          ? U.safeNum(ss.surface_y, 0)
          : heights2d
            ? interpSurface(heights2d, gridX, gridZ, sx3, sz3)
            : U.safeNum(pos[1], 0);
      const surfaceP = project(sx3, sy3, sz3);
      const orbLift = ss.spoken ? 14 : 7;
      const orbP = { x: surfaceP.x, y: surfaceP.y - orbLift, depth: surfaceP.depth };
      return {
        sid,
        sp,
        prof: sp._prof || {},
        ss,
        color: sp._color || mineralBasinColor(idx),
        surfaceP,
        orbP,
        focused: focusSet.has(sid),
        dimmed: focusSet.size > 0 && !focusSet.has(sid),
        score:
          (focusSet.has(sid) ? 1000 : 0) +
          (sp._prof && sp._prof.isOrthogonal ? 90 : 0) +
          (ss.spoken ? 50 : 0) +
          U.safeNum(ss.pull, 0) * 30 +
          U.safeNum(sp.api_score, 0) * 20,
      };
    });
    projectedSpeakers.sort((a, b) => a.orbP.depth - b.orbP.depth);

    panel.clearInk();
    panel.appendInk("iso-scene", (ink) => {
      const sceneG = ctx.el("g", { "clip-path": "url(#" + clipId + ")" });

      const basinG = ctx.el("g", {});
      for (let bi = 0; bi < basins.length; bi++) {
        const b = basins[bi];
        const c3 = Array.isArray(b.center_3d) ? b.center_3d : [0, 0, 0];
        const bx = U.safeNum(c3[0], 0);
        const bz = U.safeNum(c3[2], 0);
        const by =
          b.surface_y != null
            ? U.safeNum(b.surface_y, 0)
            : heights2d
              ? interpSurface(heights2d, gridX, gridZ, bx, bz)
              : U.safeNum(c3[1], 0);
        const rad = Math.max(0.22, U.safeNum(b.radius, halfExt * 0.2));
        const bCol = mineralBasinColor(bi);
        const isFocusedBasin = basinFocus != null && basinFocus === b.id;
        const ringPts = [];
        const nRing = 24;
        for (let k = 0; k < nRing; k++) {
          const ang = (k / nRing) * Math.PI * 2;
          const rx = bx + Math.cos(ang) * rad;
          const rz = bz + Math.sin(ang) * rad;
          const ry = heights2d ? interpSurface(heights2d, gridX, gridZ, rx, rz) : by;
          const p = project(rx, ry, rz);
          ringPts.push(U.r2(p.x) + "," + U.r2(p.y));
        }
        const centerP = project(bx, by, bz);
        const clickAttrs =
          typeof st.onFocusBasin === "function"
            ? { className: "k-hit", onClick: () => st.onFocusBasin(b.id) }
            : {};
        basinG.add(
          ctx.el("g", clickAttrs, [
            ctx.el("polygon", {
              points: ringPts.join(" "),
              fill: bCol,
              "fill-opacity": isFocusedBasin ? 0.22 : 0.1,
              stroke: bCol,
              "stroke-opacity": isFocusedBasin ? 0.95 : 0.65,
              "stroke-width": isFocusedBasin ? 1.9 : 1.15,
              "stroke-dasharray": isFocusedBasin ? null : "4 3",
            }),
            ctx.el("circle", {
              cx: U.r2(centerP.x),
              cy: U.r2(centerP.y),
              r: 3.0,
              fill: bCol,
              "fill-opacity": 0.9,
            }),
          ])
        );
        const sharePct = b.mass_share != null ? " " + Math.round(b.mass_share * 100) + "%" : "";
        basinLabelItems.push({
          x: centerP.x,
          y: centerP.y,
          text: U.trunc(b.label || "Basin " + (bi + 1), 16) + sharePct,
          color: bCol,
          priority: 90 + (isFocusedBasin ? 30 : 0) + U.safeNum(b.mass_share, 0) * 10,
          fontSize: 8.8,
          mono: true,
          padX: 12,
          padY: 6,
          radius: 11,
          kind: "basin",
          basinId: b.id,
        });
      }
      sceneG.add(basinG);

      const trajG = ctx.el("g", {});
      const centroidPts = [];
      for (let ri = time.startIdx; ri <= time.nowIdx; ri++) {
        const r = rounds[ri];
        if (!r || !Array.isArray(r.centroid_3d)) continue;
        const cx3 = U.safeNum(r.centroid_3d[0], 0);
        const cz3 = U.safeNum(r.centroid_3d[2], 0);
        const cy3 =
          r.centroid_surface_y != null
            ? U.safeNum(r.centroid_surface_y, 0)
            : heights2d
              ? interpSurface(heights2d, gridX, gridZ, cx3, cz3)
              : U.safeNum(r.centroid_3d[1], 0);
        const p = project(cx3, cy3, cz3);
        centroidPts.push({ p, round: r, idx: ri });
      }

      for (let i = 1; i < centroidPts.length; i++) {
        const a = centroidPts[i - 1];
        const b = centroidPts[i];
        const rate = U.safeNum(b.round.rate_r, 0);
        const segCol = rate > 0.02 ? T.viridian : rate < -0.02 ? T.terracotta : T.ochre;
        trajG.add(
          ctx.el("line", {
            x1: U.r2(a.p.x),
            y1: U.r2(a.p.y),
            x2: U.r2(b.p.x),
            y2: U.r2(b.p.y),
            stroke: segCol,
            "stroke-opacity": 0.24,
            "stroke-width": 5.5,
            "stroke-linecap": "round",
          }),
          ctx.el("line", {
            x1: U.r2(a.p.x),
            y1: U.r2(a.p.y),
            x2: U.r2(b.p.x),
            y2: U.r2(b.p.y),
            stroke: segCol,
            "stroke-opacity": 0.95,
            "stroke-width": 2.2,
            "stroke-linecap": "round",
          })
        );
      }

      for (let i = 0; i < centroidPts.length; i++) {
        const c = centroidPts[i];
        if (c.round.is_pivot) {
          trajG.add(
            ctx.el("circle", {
              cx: U.r2(c.p.x),
              cy: U.r2(c.p.y),
              r: 6.6,
              fill: "none",
              stroke: T.ochre,
              "stroke-width": 1.6,
              "stroke-opacity": 0.9,
            }),
            ctx.el("circle", {
              cx: U.r2(c.p.x),
              cy: U.r2(c.p.y),
              r: 2.6,
              fill: T.ochre,
            })
          );
        }
      }

      const lam2Now = curRound.lambda_2 != null ? Number(curRound.lambda_2) : Number(summary.final_lambda2);
      const coneCol = Number.isFinite(lam2Now) && lam2Now >= 1.0 ? T.terracotta : T.indigo;
      const cone = curRound.forecast_cone_3d;
      if (cone && Array.isArray(cone.path) && cone.path.length > 1) {
        const conePts = [];
        for (let k = 0; k < cone.path.length; k++) {
          const pt = cone.path[k];
          if (!Array.isArray(pt)) continue;
          const sy =
            Array.isArray(cone.surface_y) && cone.surface_y[k] != null
              ? U.safeNum(cone.surface_y[k], 0)
              : U.safeNum(pt[1], 0);
          const pr = project(U.safeNum(pt[0], 0), sy, U.safeNum(pt[2], 0));
          const rad = Array.isArray(cone.radii) ? U.safeNum(cone.radii[k], 0) : 0;
          conePts.push({ pr, raw: pt, sy, rad });
        }
        if (conePts.length > 1) {
          trajG.add(
            ctx.el("path", {
              d: U.polylinePath(conePts.map((c) => [c.pr.x, c.pr.y])),
              fill: "none",
              stroke: coneCol,
              "stroke-width": 1.5,
              "stroke-dasharray": "4 3",
              "stroke-opacity": 0.85,
            })
          );
          for (let k = 1; k < conePts.length; k++) {
            const cp = conePts[k];
            if (cp.rad <= 0.01) continue;
            const rPts = [];
            for (let j = 0; j < 18; j++) {
              const ang = (j / 18) * Math.PI * 2;
              const rp = project(
                cp.raw[0] + Math.cos(ang) * cp.rad,
                cp.sy,
                cp.raw[2] + Math.sin(ang) * cp.rad
              );
              rPts.push(U.r2(rp.x) + "," + U.r2(rp.y));
            }
            trajG.add(
              ctx.el("polygon", {
                points: rPts.join(" "),
                fill: coneCol,
                "fill-opacity": U.r2(0.08 * (1 - k / (conePts.length + 1))),
                stroke: coneCol,
                "stroke-opacity": U.r2(0.42 * (1 - (k - 1) / (conePts.length + 1))),
                "stroke-width": 0.95,
              })
            );
          }
        }
      }

      if (centroidPts.length) {
        const head = centroidPts[centroidPts.length - 1];
        trajG.add(
          ctx.el("circle", {
            cx: U.r2(head.p.x),
            cy: U.r2(head.p.y),
            r: 9.5,
            fill: T.inkStrong,
            "fill-opacity": 0.14,
            stroke: T.inkStrong,
            "stroke-opacity": 0.8,
            "stroke-width": 1.4,
          }),
          ctx.el("circle", {
            cx: U.r2(head.p.x),
            cy: U.r2(head.p.y),
            r: 3.6,
            fill: T.inkStrong,
          })
        );
      }
      sceneG.add(trajG);

      const orbG = ctx.el("g", {});
      for (let i = 0; i < projectedSpeakers.length; i++) {
        const item = projectedSpeakers[i];
        const alpha = item.dimmed ? 0.18 : 1;
        const rOrb = item.focused ? 7.2 : item.ss.spoken ? 5.6 : 4.3;
        const isSubOrtho = Boolean(item.prof && item.prof.isOrthogonal && !item.prof.isProcedural);
        const clickAttrs =
          typeof st.onFocusSpeaker === "function"
            ? {
                className: "k-hit",
                onClick: (e) => st.onFocusSpeaker(item.sid, !!(e && e.shiftKey)),
              }
            : {};
        const gChildren = [
          ctx.el("line", {
            x1: U.r2(item.surfaceP.x),
            y1: U.r2(item.surfaceP.y),
            x2: U.r2(item.orbP.x),
            y2: U.r2(item.orbP.y),
            stroke: item.color,
            "stroke-opacity": U.r2(alpha * 0.45),
            "stroke-width": 1.05,
            "stroke-dasharray": item.ss.spoken ? null : "2 2",
          }),
          ctx.el("ellipse", {
            cx: U.r2(item.surfaceP.x),
            cy: U.r2(item.surfaceP.y),
            rx: 3.8,
            ry: 1.9,
            fill: item.color,
            "fill-opacity": U.r2(alpha * 0.3),
          }),
        ];

        if (item.focused || item.ss.spoken) {
          gChildren.push(
            ctx.el("circle", {
              cx: U.r2(item.orbP.x),
              cy: U.r2(item.orbP.y),
              r: rOrb + (item.focused ? 4.8 : 3.0),
              fill: item.color,
              "fill-opacity": U.r2(alpha * (item.focused ? 0.24 : 0.14)),
            })
          );
        }

        if (isSubOrtho && Glyphs && typeof Glyphs.fourPointStarPath === "function") {
          gChildren.push(
            ctx.el("path", {
              d: Glyphs.fourPointStarPath(item.orbP.x, item.orbP.y, rOrb * 1.48, rOrb * 0.48),
              fill: item.ss.spoken ? item.color : T.paper,
              "fill-opacity": alpha,
              stroke: item.focused ? T.inkStrong : item.ss.spoken ? T.paper : item.color,
              "stroke-width": item.focused ? 1.6 : 1.0,
            })
          );
        } else if (item.ss.spoken) {
          gChildren.push(
            ctx.el("circle", {
              cx: U.r2(item.orbP.x),
              cy: U.r2(item.orbP.y),
              r: rOrb,
              fill: item.color,
              "fill-opacity": alpha,
              stroke: item.focused ? T.inkStrong : T.paper,
              "stroke-width": item.focused ? 1.8 : 1.1,
            }),
            ctx.el("circle", {
              cx: U.r2(item.orbP.x - rOrb * 0.26),
              cy: U.r2(item.orbP.y - rOrb * 0.26),
              r: U.r2(rOrb * 0.28),
              fill: T.inkStrong,
              "fill-opacity": U.r2(alpha * 0.55),
            })
          );
        } else {
          gChildren.push(
            ctx.el("circle", {
              cx: U.r2(item.orbP.x),
              cy: U.r2(item.orbP.y),
              r: rOrb,
              fill: T.paper,
              "fill-opacity": U.r2(alpha * 0.88),
              stroke: item.color,
              "stroke-opacity": U.r2(alpha * 0.85),
              "stroke-width": item.focused ? 1.8 : 1.3,
              "stroke-dasharray": "2.4 1.6",
            })
          );
        }
        orbG.add(ctx.el("g", clickAttrs, gChildren));
      }
      sceneG.add(orbG);

      const rankedForLabels = projectedSpeakers
        .slice()
        .sort((a, b) => b.score - a.score)
        .slice(
          0,
          projectedSpeakers.length <= 8
            ? projectedSpeakers.length
            : Math.max(6, focusSet.size + 5)
        );

      const speakerLabelItems = rankedForLabels.map((item) => ({
        x: item.orbP.x,
        y: item.orbP.y,
        text: U.speakerName(item.sp, 13),
        color: item.color,
        priority: item.focused
          ? 200
          : item.ss.spoken
            ? 70 + U.safeNum(item.ss.pull, 0) * 10
            : 40,
        fontSize: 9.4,
        padX: 9,
        padY: 5,
        radius: 9,
        kind: "speaker",
        dimmed: item.dimmed,
      }));

      const placedAll = U.placeLabels(
        basinLabelItems.concat(speakerLabelItems),
        { x: vpX + 6, y: vpY + 20, w: vpW - 12, h: vpH - 40 },
        { pad: 6 }
      );

      const labelG = ctx.el("g", {});
      for (let i = 0; i < placedAll.length; i++) {
        const pl = placedAll[i];
        const it = pl.item;
        const anchorX = U.clamp(it.x, pl.lx, pl.lx + pl.w);
        const anchorY = U.clamp(it.y, pl.ly, pl.ly + pl.h);
        const dist = Math.hypot(anchorX - it.x, anchorY - it.y);
        if (dist > 9) {
          labelG.add(
            ctx.el("line", {
              x1: U.r2(it.x),
              y1: U.r2(it.y),
              x2: U.r2(anchorX),
              y2: U.r2(anchorY),
              stroke: it.color,
              "stroke-opacity": it.dimmed ? 0.16 : 0.45,
              "stroke-width": 0.85,
            })
          );
        }
        if (it.kind === "basin") {
          labelG.add(
            ctx.el("rect", {
              x: U.r2(pl.lx),
              y: U.r2(pl.ly),
              width: U.r2(pl.w),
              height: U.r2(pl.h),
              fill: T.paper,
              "fill-opacity": 0.88,
              stroke: it.color,
              "stroke-opacity": 0.62,
              "stroke-width": 0.85,
            }),
            ctx.text(it.text, {
              x: U.r2(pl.lx + pl.w / 2),
              y: U.r2(pl.ly + pl.h / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-mono",
              "font-size": 8.6,
              "font-weight": "700",
              fill: it.color,
            })
          );
        } else {
          labelG.add(
            ctx.el("rect", {
              x: U.r2(pl.lx),
              y: U.r2(pl.ly),
              width: U.r2(pl.w),
              height: U.r2(pl.h),
              fill: T.paper,
              "fill-opacity": it.dimmed ? 0.3 : 0.84,
              stroke: it.color,
              "stroke-opacity": it.dimmed ? 0.15 : 0.45,
              "stroke-width": 0.75,
            }),
            ctx.text(it.text, {
              x: U.r2(pl.lx + pl.w / 2),
              y: U.r2(pl.ly + pl.h / 2),
              dy: "0.35em",
              "text-anchor": "middle",
              className: "k-sans",
              "font-size": 9.3,
              "font-weight": "600",
              fill: T.ink,
              opacity: it.dimmed ? 0.35 : 0.96,
            })
          );
        }
      }
      sceneG.add(labelG);
      Svg.appendChild(ink, sceneG);
    });

    return { projectedSpeakers };
  }

  function mountObservatoryZone(svg, ctx, x, y, w, h, letter, heading, rightNote, fillColor) {
    const bodyStart =
      Glyphs && typeof Glyphs.drawSectionHeader === "function"
        ? Glyphs.drawSectionHeader(svg, x, y, w, letter, heading, rightNote) + 4
        : y + 24;
    const bodyH = Math.max(48, y + h - bodyStart);
    Svg.appendChild(
      svg,
      ctx.el("rect", {
        x: U.r2(x),
        y: U.r2(bodyStart),
        width: U.r2(w),
        height: U.r2(bodyH),
        fill: fillColor || T.strata,
        stroke: T.rule,
        "stroke-width": 0.75,
      })
    );
    return { x, y: bodyStart, w, h: bodyH };
  }

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const width = U.safeNum(cfg.width, 1200);
    const height = U.safeNum(cfg.height, 760);
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height, { "data-lens": "dynamics" });

    const meta = (bundle && bundle.meta) || {};
    const summary = meta.summary || {};
    const rounds = Array.isArray(bundle && bundle.rounds) ? bundle.rounds : [];
    const speakers = Array.isArray(bundle && bundle.speakers) ? bundle.speakers : [];

    const focusSet = U.normalizeFocus(st.focus);
    const terrainMode = st.terrainMode === "peaks" ? "peaks" : "wells";
    const time = U.resolveTime(bundle, st);
    const curRound = rounds[time.nowIdx] || {};

    const regColor = mineralRegimeColor(curRound.regime || summary.final_regime);
    const regLabel = curRound.regime_label || summary.final_regime_label || "Tracking";
    const lam2 = curRound.lambda_2 != null ? curRound.lambda_2 : summary.final_lambda2;
    const spreadNow = curRound.spread_D != null ? curRound.spread_D : summary.final_spread;
    const spreadRatio = summary.spread_ratio;
    const topoRaw = curRound.topological_state || meta.terminal_topological_state || "Convergence";
    const topo = topologicalStyle(topoRaw);
    const migCount = Array.isArray(curRound.agent_migrations) ? curRound.agent_migrations.length : 0;
    const verdict2D = resolve2DConvergenceVerdict(bundle, curRound, summary, time, speakers.length);

    const lam2Accent =
      lam2 == null
        ? T.indigo
        : Number(lam2) >= 1.0
          ? T.terracotta
          : Number(lam2) >= 0.85
            ? T.ochre
            : T.viridian;

    const kpis = [
      { label: "SPECTRAL |λ₂|", value: U.fmt(lam2, 3), accent: lam2Accent, valueColor: lam2Accent },
      { label: "SPREAD D(t)", value: U.fmt(spreadNow, 3), accent: T.indigo, valueColor: T.inkStrong },
      {
        label: "RATIO D/D₀",
        value: spreadRatio != null ? U.fmt(spreadRatio, 2) + "×" : "—",
        accent: T.aubergine,
        valueColor: T.inkStrong,
      },
      {
        label: "TOPOLOGY",
        value: U.trunc(topo.label, 9),
        accent: topo.color,
        valueColor: topo.color,
      },
    ];

    const roundTag = curRound.round_id != null ? "R" + curRound.round_id : "R" + (time.nowIdx + 1);
    const dispute = String(meta.center_of_disagreement || "").trim();
    const subtitle = dispute
      ? "Dispute Axis: " + dispute
      : (meta.title ? meta.title + " · " : "") +
        "Round " +
        roundTag +
        " / " +
        Math.max(1, time.nRounds) +
        " · " +
        (terrainMode === "peaks" ? "Density Peaks" : "Potential Wells");
    const domainTag = String(meta.domain || "OBSERVATORY").toUpperCase();

    const mastBot =
      Glyphs && typeof Glyphs.drawMasthead === "function"
        ? Glyphs.drawMasthead(svg, width, {
            margin: 40,
            plateId: "PLATE I",
            domainTag,
            title: "Potential Manifold & Deliberation Dynamics",
            subtitle,
            metaRight: roundTag + "/" + Math.max(1, time.nRounds) + " · N=" + speakers.length,
            kpis,
            kpiCellWidth: 96,
          })
        : 106;

    const margin = 40;
    const totalW = width - margin * 2;
    const topY = mastBot + 10;
    const botY = height - 42;
    const bodyH = Math.max(220, botY - topY);

    if (!rounds.length) {
      addEmptyNotice(svg, ctx, margin, topY, totalW, bodyH, "No deliberation rounds available");
      if (Glyphs && typeof Glyphs.drawColophon === "function") {
        Glyphs.drawColophon(
          svg,
          width,
          height,
          "KLens Dark Observatory · Potential Manifold & 5-State Topological Phase Machine",
          "PLATE I · DYNAMICS"
        );
      }
      return svg;
    }

    const colGap = 18;
    const rightW = Math.min(344, Math.max(296, Math.round(totalW * 0.305)));
    const leftW = totalW - rightW - colGap;
    const leftX = margin;
    const rightX = leftX + leftW + colGap;

    const stageBox = mountObservatoryZone(
      svg,
      ctx,
      leftX,
      topY,
      leftW,
      bodyH,
      "A",
      "Isometric Semantic Potential Surface",
      (terrainMode === "peaks" ? "PEAKS" : "WELLS") + " · " + roundTag,
      T.paper
    );
    const isoPanel = PanelEngine.createLayeredPanel(svg, {
      id: "dynamics-iso",
      x: stageBox.x,
      y: stageBox.y,
      width: stageBox.w,
      height: stageBox.h,
    });
    const { projectedSpeakers } = renderIsoStagePanel(isoPanel, bundle, st, { ctx });

    const cardGap = 10;
    const c1H = Math.round(U.clamp(bodyH * 0.275, 152, 174));
    const c2H = Math.round(U.clamp(bodyH * 0.245, 134, 160));
    const c3H = Math.round(U.clamp(bodyH * 0.205, 114, 134));
    const c4H = Math.max(106, bodyH - c1H - c2H - c3H - cardGap * 3);

    let cyCard = topY;
    const z1 = mountObservatoryZone(
      svg,
      ctx,
      rightX,
      cyCard,
      rightW,
      c1H,
      "B",
      "Verdict & Topological Phase",
      roundTag,
      T.strata
    );

    const padIn = 10;
    const innerW = z1.w - padIn * 2;
    const topoTag = "PHASE · " + topo.label + (migCount > 0 ? " (⇄" + migCount + ")" : "");
    const regTag = U.trunc(String(regLabel || "Tracking").toUpperCase(), 14);
    const leftBadgeW = Math.round(innerW * 0.58);
    const rightBadgeW = innerW - leftBadgeW - 6;

    Svg.appendChild(
      svg,
      ctx.el("g", {}, [
        ctx.el("rect", {
          x: U.r2(z1.x + padIn),
          y: U.r2(z1.y + 8),
          width: U.r2(leftBadgeW),
          height: 22,
          fill: topo.soft,
          stroke: topo.color,
          "stroke-opacity": 0.72,
          "stroke-width": 0.9,
        }),
        ctx.text(U.trunc(topoTag, 24), {
          x: U.r2(z1.x + padIn + 7),
          y: U.r2(z1.y + 19),
          dy: "0.35em",
          className: "k-mono",
          "font-size": 8.0,
          "font-weight": "700",
          fill: topo.color,
        }),
        ctx.el("rect", {
          x: U.r2(z1.x + padIn + leftBadgeW + 6),
          y: U.r2(z1.y + 8),
          width: U.r2(rightBadgeW),
          height: 22,
          fill: T.paper,
          stroke: regColor,
          "stroke-opacity": 0.65,
          "stroke-width": 0.9,
        }),
        ctx.text(regTag, {
          x: U.r2(z1.x + padIn + leftBadgeW + 6 + rightBadgeW / 2),
          y: U.r2(z1.y + 19),
          dy: "0.35em",
          "text-anchor": "middle",
          className: "k-mono",
          "font-size": 7.9,
          "font-weight": "700",
          fill: regColor,
        }),
      ])
    );

    const v2Y = z1.y + 36;
    const rawProj = String(curRound.projected_turns_label || summary.final_projected_label || "").trim();
    const shortProj = rawProj.split("(")[0].split("·")[0].trim();
    Svg.appendChild(
      svg,
      ctx.el("g", {}, [
        ctx.el("rect", {
          x: U.r2(z1.x + padIn),
          y: U.r2(v2Y),
          width: U.r2(innerW),
          height: 22,
          fill: verdict2D.soft,
          stroke: verdict2D.color,
          "stroke-opacity": 0.65,
          "stroke-width": 0.85,
        }),
        ctx.el("rect", {
          x: U.r2(z1.x + padIn),
          y: U.r2(v2Y),
          width: 2.5,
          height: 22,
          fill: verdict2D.color,
        }),
        ctx.text("2D VERDICT: " + verdict2D.label, {
          x: U.r2(z1.x + padIn + 8),
          y: U.r2(v2Y + 11),
          dy: "0.35em",
          className: "k-mono",
          "font-size": 8.2,
          "font-weight": "700",
          fill: verdict2D.color,
        }),
      ])
    );

    const statesNow = Array.isArray(curRound.speaker_states) ? curRound.speaker_states : [];
    const kpiMetrics = [
      {
        lbl: "ACTIVE",
        val:
          (curRound.active_count != null
            ? curRound.active_count
            : statesNow.filter((s) => s.spoken).length) +
          "/" +
          speakers.length,
        col: T.indigo,
      },
      {
        lbl: "WF CONF",
        val:
          curRound.walk_forward_conf != null
            ? Math.round(curRound.walk_forward_conf * 100) + "%"
            : summary.final_walk_forward_confidence != null
              ? Math.round(summary.final_walk_forward_confidence * 100) + "%"
              : "—",
        col: T.viridian,
      },
      {
        lbl: "K* CHANNELS",
        val: curRound.k_star != null ? U.fmt(curRound.k_star, 2) : "—",
        col: T.aubergine,
      },
    ];
    const kpiY = z1.y + 66;
    const kpiW = innerW / 3;
    kpiMetrics.forEach((km, idx) => {
      const kx = z1.x + padIn + idx * kpiW;
      if (idx > 0) {
        Svg.appendChild(
          svg,
          ctx.el("line", {
            x1: U.r2(kx),
            y1: U.r2(kpiY + 2),
            x2: U.r2(kx),
            y2: U.r2(kpiY + 32),
            stroke: T.rule,
            "stroke-width": 0.7,
          })
        );
      }
      Svg.appendChild(
        svg,
        ctx.el("line", {
          x1: U.r2(kx + (idx === 0 ? 0 : 6)),
          y1: U.r2(kpiY),
          x2: U.r2(kx + kpiW - (idx === 2 ? 0 : 6)),
          y2: U.r2(kpiY),
          stroke: km.col,
          "stroke-width": 1.6,
        })
      );
      Svg.appendChild(
        svg,
        ctx.text(km.lbl, {
          x: U.r2(kx + (idx === 0 ? 2 : 8)),
          y: U.r2(kpiY + 11),
          className: "k-mono",
          "font-size": 7.4,
          "font-weight": "700",
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(
        svg,
        ctx.text(km.val, {
          x: U.r2(kx + (idx === 0 ? 2 : 8)),
          y: U.r2(kpiY + 26),
          className: "k-mono",
          "font-size": 11.2,
          "font-weight": "700",
          fill: km.col,
        })
      );
    });

    const basinNote = "Basin: " + U.trunc(curRound.nearest_basin_label || "—", 24);
    Svg.appendChild(
      svg,
      ctx.text(basinNote, {
        x: U.r2(z1.x + padIn),
        y: U.r2(z1.y + z1.h - 10),
        className: "k-mono",
        "font-size": 8.0,
        fill: T.inkMuted,
      })
    );
    if (shortProj) {
      Svg.appendChild(
        svg,
        ctx.text(U.trunc(shortProj, 18), {
          x: U.r2(z1.x + z1.w - padIn),
          y: U.r2(z1.y + z1.h - 10),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.0,
          "font-weight": "600",
          fill: T.ink,
        })
      );
    }

    cyCard += c1H + cardGap;
    const z2 = mountObservatoryZone(
      svg,
      ctx,
      rightX,
      cyCard,
      rightW,
      c2H,
      "C",
      "Spread & Forecast Band",
      "D(t)=" + U.fmt(spreadNow, 3),
      T.strata
    );

    const spX = z2.x + 38;
    const spY = z2.y + 12;
    const spW = z2.w - 48;
    const spH = Math.max(40, z2.h - 32);
    const dSeries = rounds.map((r) => U.safeNum(r.spread_D, 0));
    const cone = curRound.forecast_cone_3d;
    const fcSpread = cone && Array.isArray(cone.spread) ? cone.spread : [];
    const fcLower = cone && Array.isArray(cone.lower) ? cone.lower : [];
    const fcUpper = cone && Array.isArray(cone.upper) ? cone.upper : [];
    const extraHorizon = Math.max(0, fcSpread.length - 1);
    const totalXSpan = Math.max(1, rounds.length - 1 + extraHorizon);
    const targetD = summary.target_spread != null ? U.safeNum(summary.target_spread, 0) : null;
    const allVals = dSeries.concat(fcUpper, fcLower, targetD != null ? [targetD] : []);
    const dMin = Math.min(0, ...allVals);
    const dMax = Math.max(0.1, ...allVals) * 1.1;
    const mapSX = (idx) => spX + (idx / totalXSpan) * spW;
    const mapSY = (val) => spY + spH - ((val - dMin) / (dMax - dMin || 1)) * spH;

    U.niceTicks(dMin, dMax, 4).forEach((tv) => {
      const ty = mapSY(tv);
      if (ty < spY - 2 || ty > spY + spH + 2) return;
      Svg.appendChild(
        svg,
        ctx.el("line", {
          x1: U.r2(spX),
          y1: U.r2(ty),
          x2: U.r2(spX + spW),
          y2: U.r2(ty),
          stroke: T.ruleSoft,
          "stroke-width": 0.7,
        })
      );
      Svg.appendChild(
        svg,
        ctx.text(U.fmtCompact(tv), {
          x: U.r2(spX - 5),
          y: U.r2(ty),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.0,
          fill: T.inkFaint,
        })
      );
    });

    if (targetD != null && targetD >= dMin && targetD <= dMax) {
      const ty = mapSY(targetD);
      Svg.appendChild(
        svg,
        ctx.el("line", {
          x1: U.r2(spX),
          y1: U.r2(ty),
          x2: U.r2(spX + spW),
          y2: U.r2(ty),
          stroke: T.viridian,
          "stroke-opacity": 0.7,
          "stroke-dasharray": "4 3",
          "stroke-width": 0.95,
        })
      );
      Svg.appendChild(
        svg,
        ctx.text("target", {
          x: U.r2(spX + spW - 2),
          y: U.r2(ty - 4),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.6,
          fill: T.viridian,
        })
      );
    }

    if (fcUpper.length > 1 && fcLower.length === fcUpper.length) {
      const bandPts = [];
      for (let k = 0; k < fcUpper.length; k++) {
        bandPts.push(U.r2(mapSX(time.nowIdx + k)) + "," + U.r2(mapSY(U.safeNum(fcUpper[k], 0))));
      }
      for (let k = fcLower.length - 1; k >= 0; k--) {
        bandPts.push(U.r2(mapSX(time.nowIdx + k)) + "," + U.r2(mapSY(U.safeNum(fcLower[k], 0))));
      }
      Svg.appendChild(
        svg,
        ctx.el("polygon", {
          points: bandPts.join(" "),
          fill: T.indigo,
          "fill-opacity": 0.16,
        })
      );
    }
    if (fcSpread.length > 1) {
      const fPts = fcSpread.map((v, k) => [mapSX(time.nowIdx + k), mapSY(U.safeNum(v, 0))]);
      Svg.appendChild(
        svg,
        ctx.el("path", {
          d: U.polylinePath(fPts),
          fill: "none",
          stroke: T.indigo,
          "stroke-width": 1.35,
          "stroke-dasharray": "3 2",
          "stroke-opacity": 0.85,
        })
      );
    }

    const dPts = dSeries.map((v, i) => [mapSX(i), mapSY(v)]);
    const dArea =
      U.polylinePath(dPts) +
      " L " +
      U.r2(dPts[dPts.length - 1][0]) +
      " " +
      U.r2(spY + spH) +
      " L " +
      U.r2(dPts[0][0]) +
      " " +
      U.r2(spY + spH) +
      " Z";
    Svg.appendChild(svg, ctx.el("path", { d: dArea, fill: T.indigo, "fill-opacity": 0.1 }));
    Svg.appendChild(
      svg,
      ctx.el("path", {
        d: U.polylinePath(dPts),
        fill: "none",
        stroke: T.indigo,
        "stroke-width": 1.9,
      })
    );

    const nowSX = mapSX(time.nowIdx);
    const nowSY = mapSY(dSeries[time.nowIdx]);
    Svg.appendChild(
      svg,
      ctx.el("line", {
        x1: U.r2(nowSX),
        y1: U.r2(spY),
        x2: U.r2(nowSX),
        y2: U.r2(spY + spH),
        stroke: T.ochre,
        "stroke-opacity": 0.75,
        "stroke-width": 1.1,
        "stroke-dasharray": "3 2",
      })
    );
    Svg.appendChild(
      svg,
      ctx.el("circle", {
        cx: U.r2(nowSX),
        cy: U.r2(nowSY),
        r: 3.4,
        fill: T.ochre,
        stroke: T.strata,
        "stroke-width": 1.1,
      })
    );

    const xTickIdx = U.sampleIndices(rounds.length, 5, [time.nowIdx]);
    xTickIdx.forEach((ri) => {
      const tx = mapSX(ri);
      const clickAttrs =
        typeof st.onSeekRound === "function"
          ? { className: "k-mono k-hit", onClick: () => st.onSeekRound(ri) }
          : { className: "k-mono" };
      Svg.appendChild(
        svg,
        ctx.text(
          rounds[ri].round_id != null ? "R" + rounds[ri].round_id : "R" + (ri + 1),
          Object.assign(
            {
              x: U.r2(tx),
              y: U.r2(spY + spH + 12),
              "text-anchor": "middle",
              "font-size": 8.0,
              fill: ri === time.nowIdx ? T.ochre : T.inkFaint,
            },
            clickAttrs
          )
        )
      );
    });

    cyCard += c2H + cardGap;
    const z3 = mountObservatoryZone(
      svg,
      ctx,
      rightX,
      cyCard,
      rightW,
      c3H,
      "D",
      "Convergence Rate",
      "r(t)=" + U.fmt(curRound.rate_r, 3),
      T.strata
    );

    const rX = z3.x + 38;
    const rY = z3.y + 10;
    const rW = z3.w - 48;
    const rH = Math.max(36, z3.h - 20);
    const rates = rounds.map((r) => U.safeNum(r.rate_r, 0));
    const maxAbsR = Math.max(0.08, ...rates.map((v) => Math.abs(v))) * 1.15;
    const zeroY = rY + rH / 2;

    Svg.appendChild(
      svg,
      ctx.el("g", {}, [
        ctx.el("line", {
          x1: U.r2(rX),
          y1: U.r2(zeroY),
          x2: U.r2(rX + rW),
          y2: U.r2(zeroY),
          stroke: T.rule,
          "stroke-width": 0.9,
        }),
        ctx.text("+" + U.fmt(maxAbsR, 2), {
          x: U.r2(rX - 5),
          y: U.r2(rY + 4),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.8,
          fill: T.viridian,
        }),
        ctx.text("0", {
          x: U.r2(rX - 5),
          y: U.r2(zeroY),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.8,
          fill: T.inkFaint,
        }),
        ctx.text("-" + U.fmt(maxAbsR, 2), {
          x: U.r2(rX - 5),
          y: U.r2(rY + rH - 2),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 7.8,
          fill: T.terracotta,
        }),
      ])
    );

    const barSlot = rW / Math.max(1, rates.length);
    const barW = Math.max(1.8, Math.min(11, barSlot * 0.7));
    rates.forEach((rv, i) => {
      const bx = rX + i * barSlot + (barSlot - barW) / 2;
      const bh = (Math.abs(rv) / maxAbsR) * (rH / 2 - 2);
      const by = rv >= 0 ? zeroY - bh : zeroY;
      const col = rv > 0.015 ? T.viridian : rv < -0.015 ? T.terracotta : T.ochre;
      const isNow = i === time.nowIdx;
      const clickAttrs =
        typeof st.onSeekRound === "function"
          ? { className: "k-hit", onClick: () => st.onSeekRound(i) }
          : {};
      Svg.appendChild(
        svg,
        ctx.el(
          "rect",
          Object.assign(
            {
              x: U.r2(bx),
              y: U.r2(by),
              width: U.r2(barW),
              height: U.r2(Math.max(1.5, bh)),
              fill: col,
              "fill-opacity": isNow ? 1 : 0.74,
              stroke: isNow ? T.inkStrong : null,
              "stroke-width": isNow ? 1.1 : null,
            },
            clickAttrs
          )
        )
      );
    });

    cyCard += c3H + cardGap;
    const z4 = mountObservatoryZone(
      svg,
      ctx,
      rightX,
      cyCard,
      rightW,
      c4H,
      "E",
      "Top Speaker Pull",
      focusSet.size ? focusSet.size + " focused" : roundTag,
      T.strata
    );

    const pullRows = projectedSpeakers
      .slice()
      .sort((a, b) => {
        if (a.focused !== b.focused) return a.focused ? -1 : 1;
        return U.safeNum(b.ss.pull, 0) - U.safeNum(a.ss.pull, 0);
      });
    const maxRows = Math.max(3, Math.min(5, Math.floor((z4.h - 10) / 20)));
    const shownPull = pullRows.slice(0, maxRows);
    const maxPull = Math.max(0.01, ...shownPull.map((p) => Math.abs(U.safeNum(p.ss.pull, 0))));
    const rowStart = z4.y + 6;
    const rowH = (z4.h - 12) / Math.max(1, shownPull.length);

    shownPull.forEach((item, idx) => {
      const ry = rowStart + idx * rowH + rowH * 0.5;
      const pVal = U.safeNum(item.ss.pull, 0);
      const frac = U.clamp(Math.abs(pVal) / maxPull, 0, 1);
      const barX = z4.x + 124;
      const barMaxW = z4.w - 172;
      const clickAttrs =
        typeof st.onFocusSpeaker === "function"
          ? {
              className: "k-hit",
              onClick: (e) => st.onFocusSpeaker(item.sid, !!(e && e.shiftKey)),
            }
          : {};
      const rowG = ctx.el("g", clickAttrs);
      if (Glyphs && typeof Glyphs.drawVoiceGlyph === "function") {
        Glyphs.drawVoiceGlyph(rowG, {
          cx: z4.x + 16,
          cy: ry,
          role: (item.prof && item.prof.role) || "Consensus",
          isProcedural: Boolean(item.prof && item.prof.isProcedural),
          active: Boolean(item.ss.spoken),
          baseRadius: 3.1,
          color: item.color,
          showArc: false,
          showAura: false,
        });
      } else {
        Svg.appendChild(
          rowG,
          ctx.el("circle", { cx: U.r2(z4.x + 16), cy: U.r2(ry), r: 3, fill: item.color })
        );
      }
      Svg.appendChild(
        rowG,
        ctx.text(U.speakerName(item.sp, 13), {
          x: U.r2(z4.x + 26),
          y: U.r2(ry),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 9.3,
          "font-weight": item.focused ? "700" : "500",
          fill: item.focused ? T.inkStrong : T.ink,
        })
      );
      Svg.appendChild(
        rowG,
        ctx.el("rect", {
          x: U.r2(barX),
          y: U.r2(ry - 3.2),
          width: U.r2(barMaxW),
          height: 6.4,
          fill: T.paper,
        })
      );
      Svg.appendChild(
        rowG,
        ctx.el("rect", {
          x: U.r2(barX),
          y: U.r2(ry - 3.2),
          width: U.r2(Math.max(2.5, barMaxW * frac)),
          height: 6.4,
          fill: item.color,
          "fill-opacity": item.dimmed ? 0.35 : 0.88,
        })
      );
      Svg.appendChild(
        rowG,
        ctx.text(U.fmt(pVal, 2), {
          x: U.r2(z4.x + z4.w - 10),
          y: U.r2(ry),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.9,
          fill: T.inkMuted,
        })
      );
      Svg.appendChild(svg, rowG);
    });

    if (Glyphs && typeof Glyphs.drawColophon === "function") {
      Glyphs.drawColophon(
        svg,
        width,
        height,
        "Okawa (2608.02827) & He (2602.12583) 2D Convergence Guard · 5-State Topological Phase Machine",
        "PLATE I · OBSERVATORY DYNAMICS"
      );
    }

    return svg;
  }

  if (Panels && typeof Panels.register === "function") {
    Panels.register("dynamics", "iso", renderIsoStagePanel, {
      letter: "A",
      title: "Isometric Semantic Potential Surface",
      rightNote: "OBSERVATORY · 3D MANIFOLD",
      width: 780,
      height: 540,
    });
  }

  return { render };
});
