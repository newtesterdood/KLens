(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensLenses = root.KLensLenses || {};
  root.KLensLenses.dynamics = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function (root) {
  const Svg =
    root.KLensSvg || (typeof require === "function" ? require("../core/svg_dom.js") : null);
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

  function render(bundle, state, opts) {
    const cfg = opts || {};
    const st = state || {};
    const width = U.safeNum(cfg.width, 1200);
    const height = U.safeNum(cfg.height, 760);
    const ctx = Svg.createContext({ virtual: !!cfg.virtual });
    const svg = ctx.svgRoot(width, height);

    const meta = (bundle && bundle.meta) || {};
    const summary = meta.summary || {};
    const rounds = Array.isArray(bundle && bundle.rounds) ? bundle.rounds : [];
    const speakers = Array.isArray(bundle && bundle.speakers) ? bundle.speakers : [];
    const basins = Array.isArray(bundle && bundle.basins) ? bundle.basins : [];
    const terrain = (bundle && bundle.terrain) || {};

    const focusSet = U.normalizeFocus(st.focus);
    const basinFocus = st.basinFocus != null ? st.basinFocus : null;
    const terrainMode = st.terrainMode === "peaks" ? "peaks" : "wells";
    const time = U.resolveTime(bundle, st);
    const curRound = rounds[time.nowIdx] || {};

    const speakerMap = new Map();
    speakers.forEach((s, idx) => {
      speakerMap.set(Number(s.id), Object.assign({ _idx: idx }, s));
    });

    const regColor = U.regimeColor(
      curRound.regime || summary.final_regime,
      curRound.regime_color || summary.final_regime_color
    );
    const regLabel = curRound.regime_label || summary.final_regime_label || "Tracking";
    const lam2 = curRound.lambda_2 != null ? curRound.lambda_2 : summary.final_lambda2;
    const spreadNow = curRound.spread_D != null ? curRound.spread_D : summary.final_spread;
    const spreadRatio = summary.spread_ratio;

    const subtitle =
      (meta.title ? meta.title + " · " : "") +
      "Round " +
      (curRound.round_id || "R" + (time.nowIdx + 1)) +
      " / " +
      Math.max(1, time.nRounds) +
      " · Mode: " +
      (terrainMode === "peaks" ? "Density Peaks" : "Potential Wells") +
      " · " +
      speakers.length +
      " speakers";

    svg.add(
      U.drawHeader(ctx, width, "Potential Manifold & Deliberation Dynamics", subtitle, [
        { label: "REGIME", value: regLabel, color: regColor },
        { label: "|λ₂|", value: U.fmt(lam2, 3), color: T.cyan },
        { label: "D(t)", value: U.fmt(spreadNow, 3), color: T.amber },
        spreadRatio != null
          ? { label: "D/D₀", value: U.fmt(spreadRatio, 2) + "×", color: T.violet }
          : null,
      ])
    );

    if (!rounds.length) {
      svg.add(U.drawEmptyState(ctx, 24, 78, width - 48, height - 102, "No deliberation rounds available"));
      return svg;
    }

    const padX = 24;
    const topY = 74;
    const bottomPad = 20;
    const bodyH = height - topY - bottomPad;
    const gap = 16;
    const rightW = Math.min(340, Math.max(296, Math.round(width * 0.285)));
    const leftW = width - padX * 2 - rightW - gap;
    const leftX = padX;
    const rightX = leftX + leftW + gap;

    svg.add(
      U.drawPanel(ctx, leftX, topY, leftW, bodyH, {
        title: "ISOMETRIC SEMANTIC POTENTIAL SURFACE",
        rightText:
          (terrainMode === "peaks" ? "PEAKS" : "WELLS") +
          " · " +
          (curRound.round_id || "R" + (time.nowIdx + 1)),
        rightColor: T.cyan,
      })
    );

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
          maxCoord = Math.max(maxCoord, Math.abs(r.centroid_3d[0] || 0), Math.abs(r.centroid_3d[2] || 0));
        }
        (r.speaker_states || []).forEach((ss) => {
          if (Array.isArray(ss.pos_3d)) {
            maxCoord = Math.max(maxCoord, Math.abs(ss.pos_3d[0] || 0), Math.abs(ss.pos_3d[2] || 0));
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

    const vpX = leftX + 12;
    const vpY = topY + 34;
    const vpW = leftW - 24;
    const vpH = bodyH - 46;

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

    const clipId = "klens-dyn-clip";
    svg.add(
      ctx.el("defs", {}, [
        ctx.el("clipPath", { id: clipId }, [
          ctx.el("rect", {
            x: U.r2(vpX),
            y: U.r2(vpY),
            width: U.r2(vpW),
            height: U.r2(vpH),
            rx: 4,
          }),
        ]),
      ])
    );

    const sceneG = ctx.el("g", { "clip-path": "url(#" + clipId + ")" });

    const basePlaneRaw = nonNegativeTerrain
      ? terrainMode === "wells"
        ? maxH * 1.08
        : minH
      : terrainMode === "wells"
      ? minH
      : maxH;
    const corners = [
      project(-halfExt, basePlaneRaw, -halfExt),
      project(halfExt, basePlaneRaw, -halfExt),
      project(halfExt, basePlaneRaw, halfExt),
      project(-halfExt, basePlaneRaw, halfExt),
    ];
    sceneG.add(
      ctx.el("polygon", {
        points: corners.map((c) => U.r2(c.x) + "," + U.r2(c.y)).join(" "),
        fill: T.panelInset,
        "fill-opacity": 0.65,
        stroke: T.borderStrong,
        "stroke-opacity": 0.45,
        "stroke-width": 1,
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
          const bObj = bRaw >= 0 && basins[bRaw] ? basins[bRaw] : null;
          const baseCol = bObj && bObj.color ? bObj.color : T.cyan;
          const fillHex = U.blendHex(T.surfaceBase, baseCol, 0.14 + normH * 0.28);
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
            stroke: U.blendHex(T.surfaceWire, baseCol, 0.32 + normH * 0.3),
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
            "fill-opacity": U.r2(0.76 + q.normH * 0.16),
            stroke: q.stroke,
            "stroke-opacity": U.r2(0.3 + q.normH * 0.28),
            "stroke-width": 0.7,
          })
        );
      }
      sceneG.add(meshG);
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
            stroke: T.cyan,
            "stroke-opacity": 0.16,
            "stroke-width": 0.75,
          }),
          ctx.el("line", {
            x1: U.r2(b1.x),
            y1: U.r2(b1.y),
            x2: U.r2(b2.x),
            y2: U.r2(b2.y),
            stroke: T.cyan,
            "stroke-opacity": 0.16,
            "stroke-width": 0.75,
          })
        );
      }
      sceneG.add(gridG);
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
              stroke: T.cyan,
              "stroke-opacity": 0.34,
              "stroke-width": 0.9,
            })
          );
        }
      }
      sceneG.add(cG);
    }

    const basinLabelItems = [];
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
      const bCol = b.color || T.palette[bi % T.palette.length];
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
          ? {
              className: "k-hit",
              onClick: () => st.onFocusBasin(b.id),
            }
          : {};
      basinG.add(
        ctx.el("g", clickAttrs, [
          ctx.el("polygon", {
            points: ringPts.join(" "),
            fill: bCol,
            "fill-opacity": isFocusedBasin ? 0.24 : 0.1,
            stroke: bCol,
            "stroke-opacity": isFocusedBasin ? 0.95 : 0.65,
            "stroke-width": isFocusedBasin ? 2.1 : 1.25,
            "stroke-dasharray": isFocusedBasin ? null : "4 3",
          }),
          ctx.el("circle", {
            cx: U.r2(centerP.x),
            cy: U.r2(centerP.y),
            r: 3.2,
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
        fontSize: 9.5,
        padX: 10,
        padY: 6,
        radius: 10,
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
      const segCol = rate > 0.02 ? T.emerald : rate < -0.02 ? T.rose : T.amber;
      trajG.add(
        ctx.el("line", {
          x1: U.r2(a.p.x),
          y1: U.r2(a.p.y),
          x2: U.r2(b.p.x),
          y2: U.r2(b.p.y),
          stroke: segCol,
          "stroke-opacity": 0.25,
          "stroke-width": 6,
          "stroke-linecap": "round",
        }),
        ctx.el("line", {
          x1: U.r2(a.p.x),
          y1: U.r2(a.p.y),
          x2: U.r2(b.p.x),
          y2: U.r2(b.p.y),
          stroke: segCol,
          "stroke-opacity": 0.95,
          "stroke-width": 2.4,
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
            r: 7,
            fill: "none",
            stroke: T.gold,
            "stroke-width": 1.8,
            "stroke-opacity": 0.92,
          }),
          ctx.el("circle", {
            cx: U.r2(c.p.x),
            cy: U.r2(c.p.y),
            r: 2.8,
            fill: T.gold,
          })
        );
      }
    }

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
            stroke: T.cyan,
            "stroke-width": 1.6,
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
              fill: T.cyan,
              "fill-opacity": U.r2(0.08 * (1 - k / (conePts.length + 1))),
              stroke: T.cyan,
              "stroke-opacity": U.r2(0.42 * (1 - (k - 1) / (conePts.length + 1))),
              "stroke-width": 1,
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
          r: 10,
          fill: T.inkStrong,
          "fill-opacity": 0.14,
          stroke: T.inkStrong,
          "stroke-opacity": 0.8,
          "stroke-width": 1.5,
        }),
        ctx.el("circle", {
          cx: U.r2(head.p.x),
          cy: U.r2(head.p.y),
          r: 4,
          fill: T.inkStrong,
        })
      );
    }
    sceneG.add(trajG);

    const statesNow = Array.isArray(curRound.speaker_states) ? curRound.speaker_states : [];
    const projectedSpeakers = statesNow.map((ss, idx) => {
      const sid = Number(ss.speaker_id);
      const sp = speakerMap.get(sid) || { id: sid, short_name: "S" + sid };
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
        ss,
        color: U.speakerColor(sp, sp._idx != null ? sp._idx : idx),
        surfaceP,
        orbP,
        focused: focusSet.has(sid),
        dimmed: focusSet.size > 0 && !focusSet.has(sid),
        score:
          (focusSet.has(sid) ? 1000 : 0) +
          (ss.spoken ? 50 : 0) +
          U.safeNum(ss.pull, 0) * 30 +
          U.safeNum(sp.api_score, 0) * 20,
      };
    });

    projectedSpeakers.sort((a, b) => a.orbP.depth - b.orbP.depth);

    const orbG = ctx.el("g", {});
    for (let i = 0; i < projectedSpeakers.length; i++) {
      const item = projectedSpeakers[i];
      const alpha = item.dimmed ? 0.2 : 1;
      const rOrb = item.focused ? 7.5 : item.ss.spoken ? 5.8 : 4.5;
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
          "stroke-width": 1.1,
          "stroke-dasharray": item.ss.spoken ? null : "2 2",
        }),
        ctx.el("ellipse", {
          cx: U.r2(item.surfaceP.x),
          cy: U.r2(item.surfaceP.y),
          rx: 4,
          ry: 2,
          fill: item.color,
          "fill-opacity": U.r2(alpha * 0.3),
        }),
      ];

      if (item.focused || item.ss.spoken) {
        gChildren.push(
          ctx.el("circle", {
            cx: U.r2(item.orbP.x),
            cy: U.r2(item.orbP.y),
            r: rOrb + (item.focused ? 5 : 3.2),
            fill: item.color,
            "fill-opacity": U.r2(alpha * (item.focused ? 0.24 : 0.14)),
          })
        );
      }

      if (item.ss.spoken) {
        gChildren.push(
          ctx.el("circle", {
            cx: U.r2(item.orbP.x),
            cy: U.r2(item.orbP.y),
            r: rOrb,
            fill: item.color,
            "fill-opacity": alpha,
            stroke: item.focused ? T.inkStrong : T.bg,
            "stroke-width": item.focused ? 2 : 1.2,
          }),
          ctx.el("circle", {
            cx: U.r2(item.orbP.x - rOrb * 0.28),
            cy: U.r2(item.orbP.y - rOrb * 0.28),
            r: U.r2(rOrb * 0.3),
            fill: T.inkStrong,
            "fill-opacity": U.r2(alpha * 0.65),
          })
        );
      } else {
        gChildren.push(
          ctx.el("circle", {
            cx: U.r2(item.orbP.x),
            cy: U.r2(item.orbP.y),
            r: rOrb,
            fill: T.bg,
            "fill-opacity": U.r2(alpha * 0.85),
            stroke: item.color,
            "stroke-opacity": U.r2(alpha * 0.85),
            "stroke-width": item.focused ? 2 : 1.4,
            "stroke-dasharray": "2.5 1.8",
          })
        );
      }
      orbG.add(ctx.el("g", clickAttrs, gChildren));
    }
    sceneG.add(orbG);

    const rankedForLabels = projectedSpeakers
      .slice()
      .sort((a, b) => b.score - a.score)
      .slice(0, projectedSpeakers.length <= 8 ? projectedSpeakers.length : Math.max(6, focusSet.size + 5));

    const speakerLabelItems = rankedForLabels.map((item) => ({
      x: item.orbP.x,
      y: item.orbP.y,
      text: U.speakerName(item.sp, 13),
      color: item.color,
      priority: item.focused ? 200 : item.ss.spoken ? 70 + U.safeNum(item.ss.pull, 0) * 10 : 40,
      fontSize: 10,
      padX: 7,
      padY: 4,
      radius: 8,
      kind: "speaker",
      dimmed: item.dimmed,
    }));

    const placedAll = U.placeLabels(
      basinLabelItems.concat(speakerLabelItems),
      { x: vpX + 6, y: vpY + 6, w: vpW - 12, h: vpH - 26 },
      { pad: 4 }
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
            "stroke-width": 0.9,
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
            rx: 4,
            fill: T.panelInset,
            "fill-opacity": 0.88,
            stroke: it.color,
            "stroke-opacity": 0.6,
            "stroke-width": 1,
          }),
          ctx.text(it.text, {
            x: U.r2(pl.lx + pl.w / 2),
            y: U.r2(pl.ly + pl.h / 2),
            dy: "0.35em",
            "text-anchor": "middle",
            className: "k-sans",
            "font-size": 9.5,
            "font-weight": "600",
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
            rx: 3,
            fill: T.bg,
            "fill-opacity": it.dimmed ? 0.3 : 0.82,
            stroke: it.color,
            "stroke-opacity": it.dimmed ? 0.15 : 0.42,
            "stroke-width": 0.8,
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
      }
    }
    sceneG.add(labelG);

    const poles = meta.axis_poles || {};
    const poleCoords = [
      { txt: poles.x_neg ? "← " + U.trunc(poles.x_neg, 26) : "", x: vpX + 10, y: vpY + vpH - 28, anchor: "start" },
      { txt: poles.x_pos ? U.trunc(poles.x_pos, 26) + " →" : "", x: vpX + vpW - 10, y: vpY + vpH - 28, anchor: "end" },
      { txt: poles.z_pos ? "↑ " + U.trunc(poles.z_pos, 26) : "", x: vpX + 10, y: vpY + 14, anchor: "start" },
      { txt: poles.z_neg ? U.trunc(poles.z_neg, 26) + " ↓" : "", x: vpX + vpW - 10, y: vpY + 14, anchor: "end" },
    ];
    poleCoords.forEach((pc) => {
      if (!pc.txt) return;
      sceneG.add(
        ctx.text(pc.txt, {
          x: U.r2(pc.x),
          y: U.r2(pc.y),
          "text-anchor": pc.anchor,
          className: "k-mono",
          "font-size": 9.5,
          fill: T.inkMuted,
        })
      );
    });

    svg.add(sceneG);

    const legendY = topY + bodyH - 16;
    const legendItems = [
      { label: "Converging", color: T.emerald },
      { label: "Stalled", color: T.amber },
      { label: "Diverging", color: T.rose },
      { label: "Pivot", color: T.gold },
      { label: "Forecast", color: T.cyan },
    ];
    let lx = leftX + 16;
    legendItems.forEach((li) => {
      svg.add(
        ctx.el("circle", { cx: U.r2(lx + 4), cy: U.r2(legendY), r: 3.2, fill: li.color }),
        ctx.text(li.label, {
          x: U.r2(lx + 11),
          y: U.r2(legendY),
          dy: "0.35em",
          className: "k-sans",
          "font-size": 9.5,
          fill: T.inkMuted,
        })
      );
      lx += U.approxTextWidth(li.label, 9.5, false) + 26;
    });

    const cardGap = 12;
    const c1H = 138;
    const c2H = 172;
    const c3H = 144;
    const c4H = bodyH - c1H - c2H - c3H - cardGap * 3;

    let cyCard = topY;
    svg.add(
      U.drawPanel(ctx, rightX, cyCard, rightW, c1H, {
        title: "REGIME VERDICT",
        rightText: curRound.round_id || "R" + (time.nowIdx + 1),
        rightColor: regColor,
      })
    );
    const pillRes = U.drawPill(ctx, rightX + 14, cyCard + 40, regLabel, {
      color: regColor,
      fontSize: 11,
      height: 24,
      padX: 10,
    });
    svg.add(pillRes.node);
    const projTxt = curRound.projected_turns_label || summary.final_projected_label || "—";
    svg.add(
      ctx.text(U.trunc(projTxt, 28), {
        x: U.r2(rightX + rightW - 14),
        y: U.r2(cyCard + 52),
        dy: "0.35em",
        "text-anchor": "end",
        className: "k-mono",
        "font-size": 9.4,
        "font-weight": "700",
        fill: T.ink,
      })
    );

    const kpiMetrics = [
      { lbl: "Active", val: (curRound.active_count != null ? curRound.active_count : statesNow.filter((s) => s.spoken).length) + "/" + speakers.length, col: T.cyan },
      { lbl: "WF Conf", val: curRound.walk_forward_conf != null ? Math.round(curRound.walk_forward_conf * 100) + "%" : summary.final_walk_forward_confidence != null ? Math.round(summary.final_walk_forward_confidence * 100) + "%" : "—", col: T.emerald },
      { lbl: "k*", val: curRound.k_star != null ? U.fmt(curRound.k_star, 1) : "—", col: T.violet },
    ];
    const kpiW = (rightW - 28 - 12) / 3;
    kpiMetrics.forEach((km, idx) => {
      const kx = rightX + 14 + idx * (kpiW + 6);
      const ky = cyCard + 74;
      svg.add(
        ctx.el("rect", {
          x: U.r2(kx),
          y: U.r2(ky),
          width: U.r2(kpiW),
          height: 36,
          rx: 5,
          fill: T.panelInset,
          stroke: T.border,
          "stroke-width": 0.9,
        }),
        ctx.text(km.lbl, {
          x: U.r2(kx + 8),
          y: U.r2(ky + 12),
          className: "k-sans",
          "font-size": 9,
          fill: T.inkMuted,
        }),
        ctx.text(km.val, {
          x: U.r2(kx + 8),
          y: U.r2(ky + 27),
          className: "k-mono",
          "font-size": 11.5,
          "font-weight": "700",
          fill: km.col,
        })
      );
    });
    svg.add(
      ctx.text(
        "Nearest Basin: " + U.trunc(curRound.nearest_basin_label || "—", 28),
        {
          x: U.r2(rightX + 14),
          y: U.r2(cyCard + c1H - 12),
          className: "k-sans",
          "font-size": 9.8,
          fill: T.inkMuted,
        }
      )
    );

    cyCard += c1H + cardGap;
    svg.add(
      U.drawPanel(ctx, rightX, cyCard, rightW, c2H, {
        title: "SPREAD D(t) & FORECAST BAND",
        rightText: "D=" + U.fmt(spreadNow, 3),
        rightColor: T.cyan,
      })
    );
    const spX = rightX + 40;
    const spY = cyCard + 42;
    const spW = rightW - 54;
    const spH = c2H - 68;
    const dSeries = rounds.map((r) => U.safeNum(r.spread_D, 0));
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
      svg.add(
        ctx.el("line", {
          x1: U.r2(spX),
          y1: U.r2(ty),
          x2: U.r2(spX + spW),
          y2: U.r2(ty),
          stroke: T.grid,
          "stroke-width": 0.8,
        }),
        ctx.text(U.fmtCompact(tv), {
          x: U.r2(spX - 6),
          y: U.r2(ty),
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.8,
          fill: T.inkDim,
        })
      );
    });

    if (targetD != null && targetD >= dMin && targetD <= dMax) {
      const ty = mapSY(targetD);
      svg.add(
        ctx.el("line", {
          x1: U.r2(spX),
          y1: U.r2(ty),
          x2: U.r2(spX + spW),
          y2: U.r2(ty),
          stroke: T.emerald,
          "stroke-opacity": 0.65,
          "stroke-dasharray": "4 3",
          "stroke-width": 1,
        }),
        ctx.text("target", {
          x: U.r2(spX + spW - 2),
          y: U.r2(ty - 4),
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 8.5,
          fill: T.emerald,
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
      svg.add(
        ctx.el("polygon", {
          points: bandPts.join(" "),
          fill: T.cyan,
          "fill-opacity": 0.16,
        })
      );
    }
    if (fcSpread.length > 1) {
      const fPts = fcSpread.map((v, k) => [mapSX(time.nowIdx + k), mapSY(U.safeNum(v, 0))]);
      svg.add(
        ctx.el("path", {
          d: U.polylinePath(fPts),
          fill: "none",
          stroke: T.cyan,
          "stroke-width": 1.4,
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
    svg.add(
      ctx.el("path", { d: dArea, fill: T.cyan, "fill-opacity": 0.1 }),
      ctx.el("path", {
        d: U.polylinePath(dPts),
        fill: "none",
        stroke: T.cyan,
        "stroke-width": 2,
      })
    );

    const nowSX = mapSX(time.nowIdx);
    const nowSY = mapSY(dSeries[time.nowIdx]);
    svg.add(
      ctx.el("line", {
        x1: U.r2(nowSX),
        y1: U.r2(spY),
        x2: U.r2(nowSX),
        y2: U.r2(spY + spH),
        stroke: T.gold,
        "stroke-opacity": 0.7,
        "stroke-width": 1.2,
        "stroke-dasharray": "3 2",
      }),
      ctx.el("circle", {
        cx: U.r2(nowSX),
        cy: U.r2(nowSY),
        r: 3.8,
        fill: T.gold,
        stroke: T.bg,
        "stroke-width": 1.2,
      })
    );

    const xTickIdx = U.sampleIndices(rounds.length, 5, [time.nowIdx]);
    xTickIdx.forEach((ri) => {
      const tx = mapSX(ri);
      const clickAttrs =
        typeof st.onSeekRound === "function"
          ? { className: "k-mono k-hit", onClick: () => st.onSeekRound(ri) }
          : { className: "k-mono" };
      svg.add(
        ctx.text(rounds[ri].round_id || "R" + (ri + 1), Object.assign({
          x: U.r2(tx),
          y: U.r2(spY + spH + 14),
          "text-anchor": "middle",
          "font-size": 8.8,
          fill: ri === time.nowIdx ? T.gold : T.inkDim,
        }, clickAttrs))
      );
    });

    cyCard += c2H + cardGap;
    svg.add(
      U.drawPanel(ctx, rightX, cyCard, rightW, c3H, {
        title: "CONVERGENCE RATE r(t)",
        rightText: "r=" + U.fmt(curRound.rate_r, 3),
        rightColor: U.safeNum(curRound.rate_r, 0) >= 0 ? T.emerald : T.rose,
      })
    );
    const rX = rightX + 40;
    const rY = cyCard + 40;
    const rW = rightW - 54;
    const rH = c3H - 60;
    const rates = rounds.map((r) => U.safeNum(r.rate_r, 0));
    const maxAbsR = Math.max(0.08, ...rates.map((v) => Math.abs(v))) * 1.15;
    const zeroY = rY + rH / 2;
    svg.add(
      ctx.el("line", {
        x1: U.r2(rX),
        y1: U.r2(zeroY),
        x2: U.r2(rX + rW),
        y2: U.r2(zeroY),
        stroke: T.hairline,
        "stroke-opacity": 0.35,
        "stroke-width": 1,
      }),
      ctx.text("+" + U.fmt(maxAbsR, 2), {
        x: U.r2(rX - 6),
        y: U.r2(rY + 4),
        "text-anchor": "end",
        className: "k-mono",
        "font-size": 8.5,
        fill: T.emerald,
      }),
      ctx.text("0", {
        x: U.r2(rX - 6),
        y: U.r2(zeroY),
        dy: "0.35em",
        "text-anchor": "end",
        className: "k-mono",
        "font-size": 8.5,
        fill: T.inkDim,
      }),
      ctx.text("-" + U.fmt(maxAbsR, 2), {
        x: U.r2(rX - 6),
        y: U.r2(rY + rH - 2),
        "text-anchor": "end",
        className: "k-mono",
        "font-size": 8.5,
        fill: T.rose,
      })
    );

    const barSlot = rW / Math.max(1, rates.length);
    const barW = Math.max(1.8, Math.min(12, barSlot * 0.72));
    rates.forEach((rv, i) => {
      const bx = rX + i * barSlot + (barSlot - barW) / 2;
      const bh = (Math.abs(rv) / maxAbsR) * (rH / 2 - 2);
      const by = rv >= 0 ? zeroY - bh : zeroY;
      const col = rv > 0.015 ? T.emerald : rv < -0.015 ? T.rose : T.amber;
      const isNow = i === time.nowIdx;
      const clickAttrs =
        typeof st.onSeekRound === "function"
          ? { className: "k-hit", onClick: () => st.onSeekRound(i) }
          : {};
      svg.add(
        ctx.el("rect", Object.assign({
          x: U.r2(bx),
          y: U.r2(by),
          width: U.r2(barW),
          height: U.r2(Math.max(1.5, bh)),
          rx: 1.5,
          fill: col,
          "fill-opacity": isNow ? 1 : 0.72,
          stroke: isNow ? T.inkStrong : null,
          "stroke-width": isNow ? 1.2 : null,
        }, clickAttrs))
      );
    });

    cyCard += c3H + cardGap;
    svg.add(
      U.drawPanel(ctx, rightX, cyCard, rightW, c4H, {
        title: "TOP SPEAKER PULL",
        rightText: focusSet.size ? focusSet.size + " focused" : "R" + (time.nowIdx + 1),
        rightColor: T.inkMuted,
      })
    );

    const pullRows = projectedSpeakers
      .slice()
      .sort((a, b) => {
        if (a.focused !== b.focused) return a.focused ? -1 : 1;
        return U.safeNum(b.ss.pull, 0) - U.safeNum(a.ss.pull, 0);
      });
    const maxRows = Math.max(3, Math.min(6, Math.floor((c4H - 42) / 21)));
    const shownPull = pullRows.slice(0, maxRows);
    const maxPull = Math.max(0.01, ...shownPull.map((p) => Math.abs(U.safeNum(p.ss.pull, 0))));
    const rowStart = cyCard + 40;
    const rowH = (c4H - 48) / Math.max(1, shownPull.length);

    shownPull.forEach((item, idx) => {
      const ry = rowStart + idx * rowH + rowH * 0.5;
      const pVal = U.safeNum(item.ss.pull, 0);
      const frac = U.clamp(Math.abs(pVal) / maxPull, 0, 1);
      const barX = rightX + 122;
      const barMaxW = rightW - 184;
      const clickAttrs =
        typeof st.onFocusSpeaker === "function"
          ? {
              className: "k-hit",
              onClick: (e) => st.onFocusSpeaker(item.sid, !!(e && e.shiftKey)),
            }
          : {};
      svg.add(
        ctx.el("g", clickAttrs, [
          ctx.el("circle", {
            cx: U.r2(rightX + 19),
            cy: U.r2(ry),
            r: item.focused ? 4.2 : 3.2,
            fill: item.color,
          }),
          ctx.text(U.speakerName(item.sp, 14), {
            x: U.r2(rightX + 29),
            y: U.r2(ry),
            dy: "0.35em",
            className: "k-sans",
            "font-size": 10,
            "font-weight": item.focused ? "700" : "500",
            fill: item.focused ? T.inkStrong : T.ink,
          }),
          ctx.el("rect", {
            x: U.r2(barX),
            y: U.r2(ry - 4),
            width: U.r2(barMaxW),
            height: 8,
            rx: 4,
            fill: T.panelInset,
          }),
          ctx.el("rect", {
            x: U.r2(barX),
            y: U.r2(ry - 4),
            width: U.r2(Math.max(3, barMaxW * frac)),
            height: 8,
            rx: 4,
            fill: item.color,
            "fill-opacity": item.dimmed ? 0.35 : 0.88,
          }),
          ctx.text(U.fmt(pVal, 2), {
            x: U.r2(rightX + rightW - 14),
            y: U.r2(ry),
            dy: "0.35em",
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 9.8,
            fill: T.inkMuted,
          }),
        ])
      );
    });

    return svg;
  }

  return { render };
});
