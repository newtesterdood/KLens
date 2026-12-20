(function (global) {
  "use strict";

  function escapeHtml(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function getSpeakerId(spk, idx) {
    if (spk && spk.id !== undefined && spk.id !== null) return spk.id;
    if (spk && spk.idx !== undefined && spk.idx !== null) return spk.idx;
    return idx;
  }

  function getPos(st) {
    if (!st) return [0, 0, 0];
    if (Array.isArray(st.pos_3d)) return st.pos_3d;
    if (Array.isArray(st.pos)) return st.pos;
    return [0, 0, 0];
  }

  function isSpoken(st) {
    if (!st) return false;
    return Boolean(st.spoken !== undefined ? st.spoken : st.active);
  }

  function isPresent(st) {
    if (!st) return false;
    if (st.present !== undefined) return Boolean(st.present);
    if (st.has_spoken !== undefined) return Boolean(st.has_spoken);
    return isSpoken(st);
  }

  function getBasinCoords(b) {
    if (Array.isArray(b.center_3d)) {
      return {
        x: b.center_3d[0],
        y: b.center_3d[1],
        z: b.center_3d[2],
        surfaceY: b.surface_y !== undefined ? b.surface_y : b.center_3d[1],
      };
    }
    return {
      x: Number(b.x || 0),
      y: Number(b.y || 0),
      z: Number(b.z || 0),
      surfaceY: Number(b.surface_y || 0),
    };
  }

  function dominantBasinIndex(st) {
    if (!st || !Array.isArray(st.basin_weights) || st.basin_weights.length === 0) return -1;
    let bestIdx = 0;
    let bestVal = -Infinity;
    for (let i = 0; i < st.basin_weights.length; i++) {
      if (st.basin_weights[i] > bestVal) {
        bestVal = st.basin_weights[i];
        bestIdx = i;
      }
    }
    return bestVal > 0 ? bestIdx : -1;
  }

  function clearGroup(grp) {
    while (grp.children.length > 0) {
      const ch = grp.children[0];
      grp.remove(ch);
      if (ch.geometry) ch.geometry.dispose();
      if (ch.material) {
        if (Array.isArray(ch.material)) ch.material.forEach((m) => m.dispose());
        else ch.material.dispose();
      }
    }
  }

  function mount(hostEl, bundle, store) {
    const THREE = global.THREE;
    const ROUNDS = (bundle && bundle.rounds) || [];
    const SPEAKERS = (bundle && bundle.speakers) || [];
    const BASINS = (bundle && bundle.basins) || [];
    const TERRAIN = (bundle && bundle.terrain) || {
      n_grid: 2,
      half_extent: 5.0,
      max_height: 1.8,
      heights: [[0, 0], [0, 0]],
      basin_map: [[0, 0], [0, 0]],
      contours: [],
    };
    const AXIS_POLES =
      (bundle && bundle.meta && bundle.meta.axis_poles) ||
      (bundle && bundle.axis_poles) || {
        x_neg: "Axis 1 (-)",
        x_pos: "Axis 1 (+)",
        z_neg: "Axis 2 (-)",
        z_pos: "Axis 2 (+)",
      };
    const DSPACE = (bundle && bundle.dspace_summaries) || {};
    const ECP_ROUND =
      bundle && bundle.lenses && bundle.lenses.integrity && bundle.lenses.integrity.ecp_round != null
        ? Number(bundle.lenses.integrity.ecp_round)
        : null;
    const LIMIT_CYCLE_DETECTED = Boolean(
      bundle &&
        bundle.lenses &&
        bundle.lenses.geometry &&
        bundle.lenses.geometry.limit_cycle &&
        bundle.lenses.geometry.limit_cycle.detected
    );
    const SPEAKER_PROFILES =
      global.KLensGlyphs && typeof global.KLensGlyphs.buildSpeakerProfileMap === "function"
        ? global.KLensGlyphs.buildSpeakerProfileMap(bundle)
        : new Map();
    const speakerIdByName = new Map();
    for (let i = 0; i < SPEAKERS.length; i++) {
      const spk = SPEAKERS[i];
      const sid = getSpeakerId(spk, i);
      if (spk && spk.name) speakerIdByName.set(String(spk.name), sid);
      if (spk && spk.short_name && !speakerIdByName.has(String(spk.short_name))) {
        speakerIdByName.set(String(spk.short_name), sid);
      }
    }
    const T = ROUNDS.length;
    const N = SPEAKERS.length;

    hostEl.innerHTML = `
      <canvas class="klens-three-canvas" aria-label="3D Potential Wells Concept Manifold"></canvas>
      <div class="klens-overlay-layer"></div>
      <div class="klens-stage-badge">
        <div class="stage-badge-row">
          <span class="stage-round-num">R1</span>
          <span class="stage-pivot-pill" hidden>PIVOT</span>
          <span class="stage-focus-pill" hidden></span>
        </div>
        <div class="stage-badge-sub"></div>
      </div>
      <div class="klens-stage-legend" aria-label="3D trajectory color legend">
        <span><i class="lg-dot" style="background:#10b981"></i>Converging</span>
        <span><i class="lg-dot" style="background:#f59e0b"></i>Deadlock</span>
        <span><i class="lg-dot" style="background:#f43f5e"></i>Diverging</span>
        <span><i class="lg-ring"></i>Reframing Pivot</span>
        <span><i class="lg-dot" style="background:#38bdf8"></i>Koopman Cone</span>
      </div>
      <div class="klens-stage-toolbar" role="toolbar" aria-label="3D view controls">
        <button type="button" class="stage-chip active" data-action="terrain-mode" title="Toggle Potential Wells vs Density Peaks (W)">Wells</button>
        <button type="button" class="stage-chip active" data-cam="iso" title="3D Orbit View (1)">Iso</button>
        <button type="button" class="stage-chip" data-cam="top" title="Top-Down View (2)">Top</button>
        <button type="button" class="stage-chip" data-cam="side" title="Side Elevation View (3)">Side</button>
        <button type="button" class="stage-chip" data-action="camera-mode" title="Room Camera vs Track Focused Speaker">Room</button>
        <button type="button" class="stage-chip active" data-opt="showForecast">Forecast</button>
        <button type="button" class="stage-chip active" data-opt="showTrails">Trails</button>
        <button type="button" class="stage-chip active" data-opt="showTethers">Tethers</button>
        <button type="button" class="stage-chip active" data-opt="showTerrain">Surface</button>
      </div>
      <div class="klens-pip-controls">
        <button type="button" class="klens-pip-min" aria-label="Minimize 3D preview" title="Minimize 3D preview">—</button>
        <button type="button" class="klens-pip-return" aria-label="Return to full 3D view">Return to 3D ↗</button>
      </div>
      <div class="klens-hover-tooltip" role="status" aria-live="polite"></div>
    `;

    const canvas = hostEl.querySelector(".klens-three-canvas");
    const overlayEl = hostEl.querySelector(".klens-overlay-layer");
    const roundNumEl = hostEl.querySelector(".stage-round-num");
    const pivotPillEl = hostEl.querySelector(".stage-pivot-pill");
    const focusPillEl = hostEl.querySelector(".stage-focus-pill");
    const badgeSubEl = hostEl.querySelector(".stage-badge-sub");
    const toolbarEl = hostEl.querySelector(".klens-stage-toolbar");
    const pipReturnBtn = hostEl.querySelector(".klens-pip-return");
    const pipMinBtn = hostEl.querySelector(".klens-pip-min");
    const hoverTooltip = hostEl.querySelector(".klens-hover-tooltip");

    let isPip = false;
    let isPipMinimized = false;
    let renderer = null;
    try {
      renderer = new THREE.WebGLRenderer({
        canvas,
        antialias: true,
        alpha: false,
        preserveDrawingBuffer: true,
      });
      renderer.setPixelRatio(Math.min(global.devicePixelRatio || 1, 2));
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.15;
    } catch (err) {
      hostEl.classList.add("webgl-unavailable");
      badgeSubEl.textContent = "WebGL unavailable";
      return {
        resize() {},
        setPipMode(flag) {
          isPip = Boolean(flag);
          hostEl.classList.toggle("is-pip", isPip);
        },
        setOrbitAngles() {},
        morphForLens() {},
        renderNow() {},
      };
    }

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x060b16);
    scene.fog = new THREE.FogExp2(0x060b16, 0.022);

    const camera = new THREE.PerspectiveCamera(42, 1.6, 0.1, 140);
    const PLATEAU_Y = Math.max(1.5, Number(TERRAIN.max_height || 2.0) * 0.96);

    const orbit = {
      target: new THREE.Vector3(0, 1.0, 0),
      azimuth: 0.82,
      polar: 0.8,
      distance: 13.8,
      dragging: false,
      panning: false,
      lastX: 0,
      lastY: 0,
      downX: 0,
      downY: 0,
      movedDist: 0,
    };

    function syncCameraFromOrbit() {
      orbit.polar = Math.max(0.06, Math.min(Math.PI * 0.48, orbit.polar));
      orbit.distance = Math.max(4.2, Math.min(28.0, orbit.distance));
      const aspectBoost =
        camera.aspect < 0.88 ? Math.min(1.52, 0.92 / Math.max(camera.aspect, 0.42)) : 1.0;
      const effDist = orbit.distance * aspectBoost;
      const sinP = Math.sin(orbit.polar);
      camera.position.set(
        orbit.target.x + effDist * sinP * Math.cos(orbit.azimuth),
        orbit.target.y + effDist * Math.cos(orbit.polar),
        orbit.target.z + effDist * sinP * Math.sin(orbit.azimuth)
      );
      camera.lookAt(orbit.target);
    }

    scene.add(new THREE.AmbientLight(0xbcd3f5, 0.95));
    scene.add(new THREE.HemisphereLight(0x93c5fd, 0x0f172a, 0.9));
    const dirKey = new THREE.DirectionalLight(0xe0f2fe, 1.55);
    dirKey.position.set(10, 16, 9);
    scene.add(dirKey);
    const dirRim = new THREE.DirectionalLight(0x818cf8, 0.75);
    dirRim.position.set(-10, 8, -11);
    scene.add(dirRim);

    const terrainGroup = new THREE.Group();
    scene.add(terrainGroup);

    const halfExt = Number(TERRAIN.half_extent || 5.4);
    const gridHelper = new THREE.GridHelper(halfExt * 2.0, 12, 0x132642, 0x0a1529);
    gridHelper.position.y = -0.02;
    scene.add(gridHelper);

    const borderGeo = new THREE.EdgesGeometry(new THREE.BoxGeometry(halfExt * 2.0, 0.02, halfExt * 2.0));
    const borderLine = new THREE.LineSegments(
      borderGeo,
      new THREE.LineBasicMaterial({ color: 0x334155, transparent: true, opacity: 0.72 })
    );
    borderLine.position.y = PLATEAU_Y;
    scene.add(borderLine);

    const dynamicGroup = new THREE.Group();
    scene.add(dynamicGroup);
    const ribbonGroup = new THREE.Group();
    const pivotGroup = new THREE.Group();
    const trailsGroup = new THREE.Group();
    const tethersGroup = new THREE.Group();
    const focusGroup = new THREE.Group();
    const migrationsGroup = new THREE.Group();
    const forecastGroup = new THREE.Group();
    const orbsGroup = new THREE.Group();
    dynamicGroup.add(
      ribbonGroup,
      pivotGroup,
      trailsGroup,
      tethersGroup,
      focusGroup,
      migrationsGroup,
      forecastGroup,
      orbsGroup
    );

    const basinRings = [];
    let terrainMeshRef = null;
    let terrainWireRef = null;
    const speakerMeshById = new Map();
    const speakerHaloById = new Map();
    const speakerDropById = new Map();
    const speakerCrownById = new Map();
    const speakerMeshes = [];

    const orbGeo = new THREE.SphereGeometry(0.19, 24, 24);
    const haloGeo = new THREE.RingGeometry(0.24, 0.31, 24);
    haloGeo.rotateX(-Math.PI / 2);

    function createStarHaloGroup(rOuter, rInner) {
      const grp = new THREE.Group();
      const shape = new THREE.Shape();
      const loopPts = [];
      for (let k = 0; k < 8; k++) {
        const ang = (k * Math.PI) / 4;
        const rad = k % 2 === 0 ? rOuter : rInner;
        const px = Math.cos(ang) * rad;
        const py = Math.sin(ang) * rad;
        if (k === 0) shape.moveTo(px, py);
        else shape.lineTo(px, py);
        loopPts.push(new THREE.Vector3(px, 0.015, -py));
      }
      shape.closePath();
      const fillGeo = new THREE.ShapeGeometry(shape);
      fillGeo.rotateX(-Math.PI / 2);
      const fillMat = new THREE.MeshBasicMaterial({
        color: 0xc084fc,
        transparent: true,
        opacity: 0.28,
        side: THREE.DoubleSide,
        depthWrite: false,
      });
      const fillMesh = new THREE.Mesh(fillGeo, fillMat);
      fillMesh.position.y = 0.01;
      grp.add(fillMesh);

      const lineGeo = new THREE.BufferGeometry().setFromPoints(loopPts);
      const lineMat = new THREE.LineBasicMaterial({
        color: 0xd8b4fe,
        transparent: true,
        opacity: 0.9,
      });
      grp.add(new THREE.LineLoop(lineGeo, lineMat));
      return {
        group: grp,
        parts: [
          { mat: fillMat, baseOpacity: 0.28 },
          { mat: lineMat, baseOpacity: 0.9 },
        ],
      };
    }

    function buildRoleCrown(profile) {
      if (!profile) return null;
      const roleLow = String(profile.role || "").toLowerCase();
      const triadLow = String(profile.triadRole || "").toLowerCase();
      const isProc = Boolean(profile.isProcedural);
      const isContra = !isProc && (roleLow.includes("contra") || triadLow.includes("contra"));
      const isOrtho = !isProc && Boolean(profile.isOrthogonal);
      if (!isProc && !isContra && !isOrtho) return null;

      const crown = new THREE.Group();
      const parts = [];

      if (isProc) {
        const ringGeo = new THREE.TorusGeometry(0.285, 0.017, 8, 28);
        const ringMat = new THREE.MeshBasicMaterial({
          color: 0x94a3b8,
          transparent: true,
          opacity: 0.84,
        });
        const ringMesh = new THREE.Mesh(ringGeo, ringMat);
        ringMesh.rotation.x = Math.PI / 2;
        crown.add(ringMesh);
        parts.push({ mat: ringMat, baseOpacity: 0.84 });

        const tickPts = [
          new THREE.Vector3(-0.36, 0, 0),
          new THREE.Vector3(-0.24, 0, 0),
          new THREE.Vector3(0.24, 0, 0),
          new THREE.Vector3(0.36, 0, 0),
          new THREE.Vector3(0, 0, -0.36),
          new THREE.Vector3(0, 0, -0.24),
          new THREE.Vector3(0, 0, 0.24),
          new THREE.Vector3(0, 0, 0.36),
        ];
        const tickMat = new THREE.LineBasicMaterial({
          color: 0xcbd5e1,
          transparent: true,
          opacity: 0.78,
        });
        crown.add(new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(tickPts), tickMat));
        parts.push({ mat: tickMat, baseOpacity: 0.78 });
      }

      if (isOrtho) {
        const star = createStarHaloGroup(0.43, 0.17);
        crown.add(star.group);
        for (let k = 0; k < star.parts.length; k++) parts.push(star.parts[k]);
      }

      if (isContra) {
        const triGeo = new THREE.ConeGeometry(0.115, 0.17, 3);
        const triMat = new THREE.MeshStandardMaterial({
          color: 0xf87171,
          emissive: 0xef4444,
          emissiveIntensity: 0.72,
          roughness: 0.25,
          transparent: true,
          opacity: 0.94,
        });
        const triMesh = new THREE.Mesh(triGeo, triMat);
        triMesh.position.y = 0.33;
        crown.add(triMesh);
        parts.push({ mat: triMat, baseOpacity: 0.94 });

        const cRingGeo = new THREE.TorusGeometry(0.255, 0.018, 8, 24);
        const cRingMat = new THREE.MeshBasicMaterial({
          color: 0xf87171,
          transparent: true,
          opacity: 0.86,
        });
        const cRing = new THREE.Mesh(cRingGeo, cRingMat);
        cRing.rotation.x = Math.PI / 2;
        crown.add(cRing);
        parts.push({ mat: cRingMat, baseOpacity: 0.86 });
      }

      crown.userData = { parts };
      return crown;
    }

    for (let i = 0; i < N; i++) {
      const spk = SPEAKERS[i];
      const sid = getSpeakerId(spk, i);
      const col = new THREE.Color(spk.color || "#38bdf8");
      const mat = new THREE.MeshStandardMaterial({
        color: col,
        emissive: col,
        emissiveIntensity: 0.42,
        roughness: 0.25,
        metalness: 0.2,
        transparent: true,
        opacity: 0.96,
      });
      const mesh = new THREE.Mesh(orbGeo, mat);
      mesh.userData = { speakerId: sid, speakerIdx: i };
      orbsGroup.add(mesh);
      speakerMeshById.set(sid, mesh);
      speakerMeshes.push(mesh);

      const crown = buildRoleCrown(SPEAKER_PROFILES.get(sid));
      if (crown) {
        orbsGroup.add(crown);
        speakerCrownById.set(sid, crown);
      }

      const hMat = new THREE.MeshBasicMaterial({
        color: col,
        transparent: true,
        opacity: 0.48,
        side: THREE.DoubleSide,
      });
      const halo = new THREE.Mesh(haloGeo, hMat);
      orbsGroup.add(halo);
      speakerHaloById.set(sid, halo);

      const dGeo = new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(0, 0, 0),
        new THREE.Vector3(0, 1, 0),
      ]);
      const dMat = new THREE.LineBasicMaterial({
        color: col,
        transparent: true,
        opacity: 0.38,
      });
      const dLine = new THREE.Line(dGeo, dMat);
      orbsGroup.add(dLine);
      speakerDropById.set(sid, dLine);
    }

    const centroidOrb = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.25, 1),
      new THREE.MeshStandardMaterial({
        color: 0xffffff,
        emissive: 0x38bdf8,
        emissiveIntensity: 0.85,
        roughness: 0.15,
        metalness: 0.3,
      })
    );
    orbsGroup.add(centroidOrb);

    const centroidAura = new THREE.Mesh(
      new THREE.RingGeometry(0.32, 0.43, 32),
      new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        transparent: true,
        opacity: 0.72,
        side: THREE.DoubleSide,
      })
    );
    centroidAura.rotation.x = -Math.PI / 2;
    orbsGroup.add(centroidAura);

    function surfaceYFromDensity(h) {
      const val = Number(h || 0);
      if (store.getState().terrainMode === "wells") {
        return Math.max(0.06, PLATEAU_Y - val * 0.92);
      }
      return val;
    }

    function liftPoint(posArr, surfH) {
      const sh = Number(surfH || 0);
      const offset = Number(posArr[1] || 0) - sh;
      return [Number(posArr[0] || 0), surfaceYFromDensity(sh) + offset, Number(posArr[2] || 0)];
    }

    function lerpVec3(a, b, f) {
      return new THREE.Vector3(
        a[0] + (b[0] - a[0]) * f,
        a[1] + (b[1] - a[1]) * f,
        a[2] + (b[2] - a[2]) * f
      );
    }

    function rateToColor(rate) {
      if (rate >= 0.015) return new THREE.Color(0x10b981);
      if (rate <= -0.015) return new THREE.Color(0xf43f5e);
      return new THREE.Color(0xf59e0b);
    }

    function buildTerrain() {
      clearGroup(terrainGroup);
      basinRings.length = 0;

      const isWells = store.getState().terrainMode === "wells";
      borderLine.position.y = isWells ? PLATEAU_Y : -0.01;
      gridHelper.position.y = -0.02;

      const ng = Number(TERRAIN.n_grid || 2);
      const extent = halfExt * 2.0;
      const geo = new THREE.PlaneGeometry(extent, extent, Math.max(1, ng - 1), Math.max(1, ng - 1));
      geo.rotateX(-Math.PI / 2);

      const pos = geo.attributes.position;
      const colors = new Float32Array(pos.count * 3);
      const lowColor = new THREE.Color(isWells ? 0x070d1c : 0x0b152a);
      const midColor = new THREE.Color(isWells ? 0x132c52 : 0x163259);
      const basinColors = BASINS.map((b) => new THREE.Color(b.color || "#38bdf8"));
      const tmpColor = new THREE.Color();
      const maxH = Math.max(Number(TERRAIN.max_height || 1.0), 0.01);

      for (let j = 0; j < ng; j++) {
        for (let i = 0; i < ng; i++) {
          const idx = j * ng + i;
          if (idx >= pos.count) continue;
          const h = (TERRAIN.heights && TERRAIN.heights[j] && TERRAIN.heights[j][i]) || 0;
          pos.setY(idx, surfaceYFromDensity(h));
          const norm = Math.min(1.0, h / maxH);
          const bId = (TERRAIN.basin_map && TERRAIN.basin_map[j] && TERRAIN.basin_map[j][i]) || 0;
          const coreCol = basinColors[bId] || new THREE.Color(0x38bdf8);
          if (norm < 0.38) {
            tmpColor.copy(lowColor).lerp(midColor, norm / 0.38);
          } else {
            tmpColor.copy(midColor).lerp(coreCol, ((norm - 0.38) / 0.62) * (isWells ? 0.84 : 0.72));
          }
          colors[idx * 3] = tmpColor.r;
          colors[idx * 3 + 1] = tmpColor.g;
          colors[idx * 3 + 2] = tmpColor.b;
        }
      }
      geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
      geo.computeVertexNormals();

      const mat = new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: isWells ? 0.56 : 0.62,
        metalness: 0.16,
        transparent: true,
        opacity: isWells ? 0.6 : 0.88,
        depthWrite: !isWells,
        side: THREE.DoubleSide,
      });
      const terrainMesh = new THREE.Mesh(geo, mat);
      terrainMesh.renderOrder = 1;
      terrainGroup.add(terrainMesh);
      terrainMeshRef = terrainMesh;

      const wireMat = new THREE.MeshBasicMaterial({
        color: 0x38bdf8,
        wireframe: true,
        transparent: true,
        opacity: isWells ? 0.16 : 0.09,
        depthWrite: false,
      });
      const wireMesh = new THREE.Mesh(geo, wireMat);
      wireMesh.position.y = 0.008;
      wireMesh.renderOrder = 2;
      terrainGroup.add(wireMesh);
      terrainWireRef = wireMesh;

      (TERRAIN.contours || []).forEach((cObj, cIdx) => {
        if (!cObj.segments || cObj.segments.length === 0) return;
        const verts = [];
        const yLvl = surfaceYFromDensity(cObj.level) + 0.018;
        for (let k = 0; k < cObj.segments.length; k++) {
          const seg = cObj.segments[k];
          verts.push(seg[0], yLvl, seg[1], seg[2], yLvl, seg[3]);
        }
        const cGeo = new THREE.BufferGeometry();
        cGeo.setAttribute("position", new THREE.Float32BufferAttribute(verts, 3));
        const cMat = new THREE.LineBasicMaterial({
          color: cIdx >= 2 ? 0x7dd3fc : 0x38bdf8,
          transparent: true,
          opacity: (isWells ? 0.34 : 0.25) + cIdx * 0.13,
        });
        terrainGroup.add(new THREE.LineSegments(cGeo, cMat));
      });

      BASINS.forEach((b, bIdx) => {
        const bc = getBasinCoords(b);
        const rad = Number(b.radius || 0.85);
        const ringGeo = new THREE.RingGeometry(Math.max(0.28, rad * 0.44), Math.max(0.35, rad * 0.52), 40);
        ringGeo.rotateX(-Math.PI / 2);
        const ringBaseCol = new THREE.Color(b.color || "#38bdf8");
        const ringMat = new THREE.MeshBasicMaterial({
          color: ringBaseCol.clone(),
          transparent: true,
          opacity: isWells ? 0.68 : 0.55,
          side: THREE.DoubleSide,
        });
        const ring = new THREE.Mesh(ringGeo, ringMat);
        ring.position.set(bc.x, surfaceYFromDensity(bc.surfaceY) + 0.035, bc.z);
        ring.userData = {
          basinId: b.id !== undefined ? b.id : bIdx,
          baseOpacity: isWells ? 0.68 : 0.55,
          baseColor: ringBaseCol,
        };
        terrainGroup.add(ring);
        basinRings.push(ring);
      });
    }

    let activeArcBadge = null;

    function getPairAngle(idA, idB) {
      const iA = store.speakerIndexById.get(idA);
      const iB = store.speakerIndexById.get(idB);
      if (
        iA !== undefined &&
        iB !== undefined &&
        DSPACE.pairwise_angle_deg &&
        Array.isArray(DSPACE.pairwise_angle_deg[iA])
      ) {
        const val = DSPACE.pairwise_angle_deg[iA][iB];
        if (typeof val === "number" && Number.isFinite(val)) return val;
      }
      const spkA = store.speakerById.get(idA);
      if (spkA && spkA.antipode_id === idB && typeof spkA.antipode_angle_deg === "number") {
        return spkA.antipode_angle_deg;
      }
      return null;
    }

    function addCurvedTether(pA, pB, colorHex, opts) {
      const options = opts || {};
      const mid = new THREE.Vector3().lerpVectors(pA, pB, 0.5);
      const span = pA.distanceTo(pB);
      mid.y += Math.max(0.45, Math.min(1.65, span * 0.24));
      const curve = new THREE.QuadraticBezierCurve3(pA, mid, pB);

      if (options.tube) {
        const tubeGeo = new THREE.TubeGeometry(curve, 24, options.radius || 0.048, 8, false);
        const tubeMat = new THREE.MeshStandardMaterial({
          color: colorHex,
          emissive: colorHex,
          emissiveIntensity: 0.72,
          roughness: 0.25,
          transparent: true,
          opacity: options.opacity !== undefined ? options.opacity : 0.92,
        });
        focusGroup.add(new THREE.Mesh(tubeGeo, tubeMat));
      } else {
        const pts = curve.getPoints(24);
        const geo = new THREE.BufferGeometry().setFromPoints(pts);
        let mat;
        if (options.dashed) {
          mat = new THREE.LineDashedMaterial({
            color: colorHex,
            dashSize: 0.2,
            gapSize: 0.12,
            transparent: true,
            opacity: options.opacity !== undefined ? options.opacity : 0.92,
          });
        } else {
          mat = new THREE.LineBasicMaterial({
            color: colorHex,
            transparent: true,
            opacity: options.opacity !== undefined ? options.opacity : 0.9,
          });
        }
        const line = new THREE.Line(geo, mat);
        if (options.dashed) line.computeLineDistances();
        focusGroup.add(line);
      }

      return mid;
    }

    function sampleCentroidPoints(tFloat) {
      const maxIdx = Math.min(T - 1, Math.floor(tFloat));
      const frac = Math.max(0, Math.min(1, tFloat - maxIdx));
      const pts = [];
      for (let i = 0; i <= maxIdx; i++) {
        const c = liftPoint(ROUNDS[i].centroid_3d, ROUNDS[i].centroid_surface_y);
        pts.push(new THREE.Vector3(c[0], c[1], c[2]));
      }
      if (frac > 0.001 && maxIdx + 1 < T) {
        const c0 = liftPoint(ROUNDS[maxIdx].centroid_3d, ROUNDS[maxIdx].centroid_surface_y);
        const c1 = liftPoint(ROUNDS[maxIdx + 1].centroid_3d, ROUNDS[maxIdx + 1].centroid_surface_y);
        pts.push(lerpVec3(c0, c1, frac));
      }
      return pts;
    }

    function buildFocusedTrajectory(speakerId, idx0, pNow) {
      const spk = store.speakerById.get(speakerId);
      const col = new THREE.Color((spk && spk.color) || "#38bdf8");
      const pastPts = [];
      const futurePts = [];
      const ghostPositions = [];

      for (let t = 0; t < T; t++) {
        const st = store.getSpeakerStateAt(t, speakerId);
        if (!isPresent(st)) continue;
        const posL = liftPoint(getPos(st), st.surface_y);
        const v = new THREE.Vector3(posL[0], posL[1], posL[2]);
        if (t <= idx0) {
          pastPts.push(v);
        } else {
          futurePts.push(v);
        }
        if (!isSpoken(st)) {
          ghostPositions.push(v);
        }
      }
      if (pNow) {
        if (pastPts.length === 0 || pastPts[pastPts.length - 1].distanceTo(pNow) > 0.01) {
          pastPts.push(pNow.clone());
        }
        futurePts.unshift(pNow.clone());
      }

      if (pastPts.length >= 2) {
        const totalSegs = pastPts.length - 1;
        const baseRad = T > 30 ? 0.019 : T > 14 ? 0.028 : 0.04;
        const recentStart = Math.max(0, totalSegs - 10);
        for (let k = 0; k < totalSegs; k++) {
          if (pastPts[k].distanceTo(pastPts[k + 1]) < 1e-4) continue;
          const isRecent = k >= recentStart;
          const segCurve = new THREE.LineCurve3(pastPts[k], pastPts[k + 1]);
          const tubeGeo = new THREE.TubeGeometry(segCurve, 4, isRecent ? baseRad * 1.45 : baseRad, 8, false);
          const tubeMat = new THREE.MeshStandardMaterial({
            color: col,
            emissive: col,
            emissiveIntensity: isRecent ? 0.82 : 0.35,
            roughness: 0.28,
            transparent: true,
            opacity: isRecent ? 0.94 : T > 24 ? 0.44 : 0.72,
          });
          focusGroup.add(new THREE.Mesh(tubeGeo, tubeMat));
        }
      }

      if (futurePts.length >= 2) {
        const futGeo = new THREE.BufferGeometry().setFromPoints(futurePts);
        const futMat = new THREE.LineDashedMaterial({
          color: col,
          dashSize: 0.16,
          gapSize: 0.14,
          transparent: true,
          opacity: 0.45,
        });
        const futLine = new THREE.Line(futGeo, futMat);
        futLine.computeLineDistances();
        focusGroup.add(futLine);
      }

      const ghostGeo = new THREE.TorusGeometry(0.15, 0.024, 10, 22);
      const ghostMat = new THREE.MeshBasicMaterial({
        color: col,
        transparent: true,
        opacity: 0.62,
      });
      for (let g = 0; g < ghostPositions.length; g++) {
        const ring = new THREE.Mesh(ghostGeo, ghostMat);
        ring.rotation.x = Math.PI / 2;
        ring.position.copy(ghostPositions[g]);
        focusGroup.add(ring);
      }
    }

    function rebuildSceneForRound(tFloat) {
      if (T === 0) return;
      const st = store.getState();
      const clamped = Math.max(0, Math.min(T - 1, tFloat));
      const idx0 = Math.floor(clamped);
      const idx1 = Math.min(T - 1, idx0 + 1);
      const frac = clamped - idx0;
      const rCurrIdx = Math.round(clamped);
      const rCurr = ROUNDS[rCurrIdx];
      const rBase = ROUNDS[idx0];
      const rNext = ROUNDS[idx1];

      const focus = st.focus;
      const basinFocus = st.basinFocus;
      const hasSpeakerFocus = focus.length > 0;
      const isDualFocus = focus.length === 2;
      const primarySpk = focus.length >= 1 ? store.speakerById.get(focus[0]) : null;
      const allyId = focus.length === 1 && primarySpk ? primarySpk.ally_id : null;
      const antipodeId = focus.length === 1 && primarySpk ? primarySpk.antipode_id : null;

      terrainGroup.visible = st.showTerrain;
      tethersGroup.visible = st.showTethers;
      forecastGroup.visible = st.showForecast;
      trailsGroup.visible = st.showTrails;

      clearGroup(ribbonGroup);
      clearGroup(pivotGroup);
      clearGroup(trailsGroup);
      clearGroup(tethersGroup);
      clearGroup(focusGroup);
      clearGroup(migrationsGroup);
      clearGroup(forecastGroup);
      activeArcBadge = null;

      const cBaseLifted = liftPoint(rBase.centroid_3d, rBase.centroid_surface_y);
      const cNextLifted = liftPoint(rNext.centroid_3d, rNext.centroid_surface_y);
      const cPos = lerpVec3(cBaseLifted, cNextLifted, frac);
      centroidOrb.position.copy(cPos);
      const surfY =
        surfaceYFromDensity(rBase.centroid_surface_y) +
        (surfaceYFromDensity(rNext.centroid_surface_y) - surfaceYFromDensity(rBase.centroid_surface_y)) * frac;
      centroidAura.position.set(cPos.x, surfY + 0.05, cPos.z);

      const regColor = new THREE.Color(rCurr.regime_color || "#38bdf8");
      centroidOrb.material.emissive.copy(regColor);
      centroidOrb.material.opacity = hasSpeakerFocus ? 0.55 : 0.98;
      centroidOrb.material.transparent = true;
      centroidAura.material.color.copy(regColor);

      const pathPts = sampleCentroidPoints(clamped);
      const longHorizonStride = T > 20 ? Math.max(2, Math.round(T / 14)) : 1;
      const tubeRadius = T > 24 ? 0.048 : 0.07;
      const ribbonOpacity = hasSpeakerFocus ? 0.32 : 0.92;
      if (pathPts.length >= 2) {
        for (let s = 0; s < pathPts.length - 1; s++) {
          const pA = pathPts[s];
          const pB = pathPts[s + 1];
          if (pA.distanceTo(pB) < 1e-4) continue;
          const segRound = Math.min(T - 1, s + 1);
          const segRate =
            ROUNDS[segRound].rate_r !== undefined ? ROUNDS[segRound].rate_r : ROUNDS[segRound].rate || 0;
          const segCol = rateToColor(segRate);
          const segCurve = new THREE.LineCurve3(pA, pB);
          const tubeGeo = new THREE.TubeGeometry(segCurve, 5, tubeRadius, 8, false);
          const tubeMat = new THREE.MeshStandardMaterial({
            color: segCol,
            emissive: segCol,
            emissiveIntensity: hasSpeakerFocus ? 0.25 : 0.55,
            roughness: 0.3,
            metalness: 0.2,
            transparent: hasSpeakerFocus,
            opacity: ribbonOpacity,
          });
          ribbonGroup.add(new THREE.Mesh(tubeGeo, tubeMat));

          const dir = new THREE.Vector3().subVectors(pB, pA);
          const len = dir.length();
          if (!hasSpeakerFocus && len > 0.28 && (s % longHorizonStride === 0 || s === pathPts.length - 2)) {
            const cone = new THREE.Mesh(
              new THREE.ConeGeometry(T > 24 ? 0.095 : 0.125, T > 24 ? 0.2 : 0.26, 10),
              new THREE.MeshStandardMaterial({
                color: segCol,
                emissive: segCol,
                emissiveIntensity: 0.65,
              })
            );
            const mid = new THREE.Vector3().lerpVectors(pA, pB, 0.64);
            cone.position.copy(mid);
            cone.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.normalize());
            ribbonGroup.add(cone);
          }
        }
      }

      for (let t = 0; t <= idx0; t++) {
        const rt = ROUNDS[t];
        const cl = liftPoint(rt.centroid_3d, rt.centroid_surface_y);
        const cp = new THREE.Vector3(cl[0], cl[1], cl[2]);
        if (t === 0 || t === idx0 || rt.is_pivot || t % longHorizonStride === 0) {
          const bead = new THREE.Mesh(
            new THREE.SphereGeometry(t === 0 ? 0.12 : T > 24 ? 0.065 : 0.09, 12, 12),
            new THREE.MeshStandardMaterial({
              color: t === 0 ? 0x38bdf8 : 0xf8fafc,
              emissive: t === 0 ? 0x0284c7 : 0x64748b,
              emissiveIntensity: 0.45,
              transparent: hasSpeakerFocus,
              opacity: hasSpeakerFocus ? 0.35 : 0.95,
            })
          );
          bead.position.copy(cp);
          ribbonGroup.add(bead);
        }

        if (rt.is_pivot) {
          const torus = new THREE.Mesh(
            new THREE.TorusGeometry(0.42, 0.044, 10, 28),
            new THREE.MeshStandardMaterial({
              color: 0xfbbf24,
              emissive: 0xf59e0b,
              emissiveIntensity: 0.88,
              transparent: hasSpeakerFocus,
              opacity: hasSpeakerFocus ? 0.45 : 0.98,
            })
          );
          torus.rotation.x = Math.PI / 2;
          torus.position.set(cp.x, cp.y, cp.z);
          pivotGroup.add(torus);
        }
      }

      const occupiedDualBasins = new Set();
      const speakerPosNow = new Map();
      const dissenterId = rCurr.dissenter_id !== undefined ? rCurr.dissenter_id : rCurr.dissenter_idx;

      for (let i = 0; i < N; i++) {
        const spk = SPEAKERS[i];
        const sid = getSpeakerId(spk, i);
        const s0 = store.getSpeakerStateAt(idx0, sid);
        const s1 = store.getSpeakerStateAt(idx1, sid);
        const mesh = speakerMeshById.get(sid);
        const halo = speakerHaloById.get(sid);
        const dLine = speakerDropById.get(sid);
        const crown = speakerCrownById.get(sid);
        if (!mesh || !halo || !dLine) continue;

        const visible = isPresent(s0) || (frac > 0.1 && isPresent(s1));
        const activeNow = frac < 0.5 ? isSpoken(s0) : isSpoken(s1);
        mesh.visible = visible;
        dLine.visible = visible;
        if (crown) crown.visible = visible;
        if (!visible) {
          halo.visible = false;
          continue;
        }

        const p0L = liftPoint(getPos(s0 || s1), (s0 || s1).surface_y);
        const p1L = liftPoint(getPos(s1 || s0), (s1 || s0).surface_y);
        const pNow = lerpVec3(p0L, p1L, frac);
        const sy0 = surfaceYFromDensity((s0 || s1).surface_y);
        const sy1 = surfaceYFromDensity((s1 || s0).surface_y);
        const syNow = sy0 + (sy1 - sy0) * frac;

        mesh.position.copy(pNow);
        halo.position.set(pNow.x, syNow + 0.035, pNow.z);
        speakerPosNow.set(sid, pNow);

        const isFocused = focus.indexOf(sid) !== -1;
        const isHovered = st.hoveredSpeaker === sid;
        const isAlly = allyId === sid;
        const isAntipode = antipodeId === sid;
        const isDissenter = dissenterId === sid;
        const curSt = store.getSpeakerStateAt(rCurrIdx, sid);
        const domBasin = dominantBasinIndex(curSt);
        if (isDualFocus && isFocused && domBasin >= 0) {
          occupiedDualBasins.add(domBasin);
        }

        let scale = activeNow ? (isDissenter ? 1.22 : 1.05) : 0.65;
        let opacity = activeNow ? 0.98 : 0.34;
        let emissive = activeNow ? 0.48 : 0.12;
        let showHalo = activeNow;

        if (isDualFocus) {
          if (isFocused) {
            scale = 1.44;
            opacity = 1.0;
            emissive = 1.05;
            showHalo = true;
          } else {
            scale = 0.62;
            opacity = isHovered ? 0.65 : 0.18;
            emissive = isHovered ? 0.5 : 0.06;
            showHalo = false;
          }
        } else if (hasSpeakerFocus) {
          if (isFocused) {
            scale = 1.48;
            opacity = 1.0;
            emissive = 1.1;
            showHalo = true;
          } else if (isAlly || isAntipode) {
            scale = 1.14;
            opacity = 0.88;
            emissive = 0.6;
            showHalo = true;
          } else {
            scale = 0.64;
            opacity = isHovered ? 0.65 : 0.2;
            emissive = isHovered ? 0.45 : 0.06;
            showHalo = false;
          }
        } else if (basinFocus !== null) {
          if (domBasin === basinFocus) {
            scale = activeNow ? 1.24 : 0.92;
            opacity = 0.98;
            emissive = 0.72;
            showHalo = true;
          } else {
            scale = 0.65;
            opacity = isHovered ? 0.65 : 0.22;
            emissive = 0.08;
            showHalo = false;
          }
        } else if (isHovered) {
          scale = 1.4;
          opacity = 1.0;
          emissive = 0.95;
          showHalo = true;
        }

        mesh.scale.setScalar(scale);
        mesh.material.opacity = opacity;
        mesh.material.emissiveIntensity = emissive;
        halo.visible = showHalo;
        halo.material.opacity = isFocused ? 0.82 : 0.45;
        if (crown) {
          crown.position.copy(pNow);
          crown.scale.setScalar(scale);
          const crownFactor = isFocused ? 1.0 : hasSpeakerFocus ? 0.24 : activeNow ? 0.94 : 0.36;
          const parts = crown.userData && crown.userData.parts ? crown.userData.parts : [];
          for (let p = 0; p < parts.length; p++) {
            parts[p].mat.opacity = Math.min(1, parts[p].baseOpacity * crownFactor);
          }
        }

        const posAttr = dLine.geometry.attributes.position;
        posAttr.setXYZ(0, pNow.x, syNow + 0.02, pNow.z);
        posAttr.setXYZ(1, pNow.x, pNow.y - 0.16, pNow.z);
        posAttr.needsUpdate = true;
        dLine.material.opacity = isFocused ? 0.72 : hasSpeakerFocus ? 0.09 : activeNow ? 0.42 : 0.14;

        if (st.showTethers && activeNow && !hasSpeakerFocus) {
          const tGeo = new THREE.BufferGeometry().setFromPoints([cPos, pNow]);
          const tMat = new THREE.LineBasicMaterial({
            color: isDissenter ? 0xfb7185 : new THREE.Color(spk.color || "#38bdf8"),
            transparent: true,
            opacity: isHovered ? 0.95 : isDissenter ? 0.68 : 0.28,
          });
          tethersGroup.add(new THREE.Line(tGeo, tMat));
        }

        if (st.showTrails && !isFocused && idx0 >= 1) {
          const trailPts = [];
          for (let t = 0; t <= idx0; t++) {
            const spT = store.getSpeakerStateAt(t, sid);
            if (isPresent(spT)) {
              const tp = liftPoint(getPos(spT), spT.surface_y);
              trailPts.push(new THREE.Vector3(tp[0], tp[1], tp[2]));
            }
          }
          if (frac > 0.01 && isPresent(s1)) trailPts.push(pNow.clone());
          if (trailPts.length >= 2) {
            const trGeo = new THREE.BufferGeometry().setFromPoints(trailPts);
            const trMat = new THREE.LineBasicMaterial({
              color: new THREE.Color(spk.color || "#38bdf8"),
              transparent: true,
              opacity: hasSpeakerFocus ? 0.08 : isHovered ? 0.86 : N > 10 ? 0.2 : 0.38,
            });
            trailsGroup.add(new THREE.Line(trGeo, trMat));
          }
        }
      }

      const rCurrId = rCurr.round_id !== undefined ? rCurr.round_id : rCurrIdx + 1;
      const ecpActive = ECP_ROUND !== null && Number(rCurrId) >= ECP_ROUND;
      const stoneTint = new THREE.Color(0x9e978b);
      if (terrainMeshRef && terrainMeshRef.material) {
        terrainMeshRef.material.color.setHex(ecpActive ? 0xc4beb4 : 0xffffff);
      }
      if (terrainWireRef && terrainWireRef.material) {
        terrainWireRef.material.color.setHex(ecpActive ? 0x9e978b : 0x38bdf8);
      }

      basinRings.forEach((ring) => {
        const bid = ring.userData.basinId;
        const baseCol = ring.userData.baseColor || new THREE.Color(0x38bdf8);
        if (ecpActive) {
          ring.material.color.copy(baseCol).lerp(stoneTint, 0.62);
        } else {
          ring.material.color.copy(baseCol);
        }
        const ecpOpMul = ecpActive ? 0.72 : 1.0;
        if (basinFocus !== null) {
          ring.material.opacity = (bid === basinFocus ? 0.96 : 0.16) * ecpOpMul;
          ring.scale.setScalar(bid === basinFocus ? 1.14 : 0.96);
        } else if (isDualFocus && occupiedDualBasins.size > 0) {
          const hit = occupiedDualBasins.has(bid);
          ring.material.opacity = (hit ? 0.9 : 0.18) * ecpOpMul;
          ring.scale.setScalar(hit ? 1.08 : 0.98);
        } else {
          ring.material.opacity = ring.userData.baseOpacity * ecpOpMul;
          ring.scale.setScalar(1.0);
        }
      });

      if (rCurrIdx >= 1) {
        const migIds = new Set();
        const rawMigs = Array.isArray(rCurr.agent_migrations) ? rCurr.agent_migrations : [];
        for (let m = 0; m < rawMigs.length; m++) {
          const entry = rawMigs[m];
          if (typeof entry === "string") {
            const rMatch = entry.match(/at Round (\d+)\)\s*$/i);
            if (rMatch && Number(rMatch[1]) !== Number(rCurrId)) continue;
            const spkName = entry.split(" (")[0].trim();
            if (speakerIdByName.has(spkName)) migIds.add(speakerIdByName.get(spkName));
          } else if (entry && typeof entry === "object") {
            if (entry.round_id != null && Number(entry.round_id) !== Number(rCurrId)) continue;
            if (entry.speaker_id != null) migIds.add(entry.speaker_id);
            else if (entry.speaker && speakerIdByName.has(String(entry.speaker))) {
              migIds.add(speakerIdByName.get(String(entry.speaker)));
            }
          }
        }
        if (migIds.size === 0) {
          for (let i = 0; i < N; i++) {
            const sid = getSpeakerId(SPEAKERS[i], i);
            const prevSt = store.getSpeakerStateAt(rCurrIdx - 1, sid);
            const curSt = store.getSpeakerStateAt(rCurrIdx, sid);
            if (!isPresent(prevSt) || !isPresent(curSt)) continue;
            const bPrev = dominantBasinIndex(prevSt);
            const bCur = dominantBasinIndex(curSt);
            if (bPrev >= 0 && bCur >= 0 && bPrev !== bCur) migIds.add(sid);
          }
        }

        const migArcs = [];
        migIds.forEach((sid) => {
          const prevSt = store.getSpeakerStateAt(rCurrIdx - 1, sid);
          const pCurr = speakerPosNow.get(sid);
          if (!isPresent(prevSt) || !pCurr) return;
          const pPrevL = liftPoint(getPos(prevSt), prevSt.surface_y);
          const pPrev = new THREE.Vector3(pPrevL[0], pPrevL[1], pPrevL[2]);
          const dist = pPrev.distanceTo(pCurr);
          if (dist < 0.15) return;
          migArcs.push({ sid, pPrev, pCurr, dist, focused: focus.indexOf(sid) !== -1 });
        });
        migArcs.sort((a, b) => (b.focused ? 100 : 0) + b.dist - ((a.focused ? 100 : 0) + a.dist));
        const shownArcs = migArcs.slice(0, 8);
        for (let k = 0; k < shownArcs.length; k++) {
          const item = shownArcs[k];
          const dimmed = hasSpeakerFocus && !item.focused;
          const mid = new THREE.Vector3().lerpVectors(item.pPrev, item.pCurr, 0.5);
          mid.y = Math.max(item.pPrev.y, item.pCurr.y) + Math.max(0.68, Math.min(2.05, item.dist * 0.36));
          const curve = new THREE.QuadraticBezierCurve3(item.pPrev, mid, item.pCurr);
          const arcPts = curve.getPoints(28);

          const dashGeo = new THREE.BufferGeometry().setFromPoints(arcPts);
          const dashMat = new THREE.LineDashedMaterial({
            color: 0xfbbf24,
            dashSize: 0.22,
            gapSize: 0.12,
            transparent: true,
            opacity: dimmed ? 0.2 : 0.92,
          });
          const dashLine = new THREE.Line(dashGeo, dashMat);
          dashLine.computeLineDistances();
          migrationsGroup.add(dashLine);

          const glowPts = arcPts.map((pt) => new THREE.Vector3(pt.x, pt.y - 0.035, pt.z));
          const glowGeo = new THREE.BufferGeometry().setFromPoints(glowPts);
          const glowMat = new THREE.LineBasicMaterial({
            color: 0x60a5fa,
            transparent: true,
            opacity: dimmed ? 0.08 : 0.36,
          });
          migrationsGroup.add(new THREE.Line(glowGeo, glowMat));

          const tipPos = curve.getPoint(0.72);
          const tipTan = curve.getTangent(0.72).normalize();
          const chev = new THREE.Mesh(
            new THREE.ConeGeometry(0.078, 0.19, 8),
            new THREE.MeshStandardMaterial({
              color: 0xfbbf24,
              emissive: 0xd97706,
              emissiveIntensity: 0.85,
              transparent: true,
              opacity: dimmed ? 0.22 : 0.94,
            })
          );
          chev.position.copy(tipPos);
          chev.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), tipTan);
          migrationsGroup.add(chev);

          const srcRing = new THREE.Mesh(
            new THREE.TorusGeometry(0.135, 0.017, 8, 20),
            new THREE.MeshBasicMaterial({
              color: 0x60a5fa,
              transparent: true,
              opacity: dimmed ? 0.14 : 0.62,
            })
          );
          srcRing.rotation.x = Math.PI / 2;
          srcRing.position.copy(item.pPrev);
          migrationsGroup.add(srcRing);
        }
      }

      if (focus.length === 1) {
        const fid = focus[0];
        const fPos = speakerPosNow.get(fid);
        buildFocusedTrajectory(fid, idx0, fPos);
        if (fPos && allyId !== null && allyId !== undefined && speakerPosNow.has(allyId)) {
          addCurvedTether(fPos, speakerPosNow.get(allyId), 0x10b981, { opacity: 0.92 });
        }
        if (fPos && antipodeId !== null && antipodeId !== undefined && speakerPosNow.has(antipodeId)) {
          const mid = addCurvedTether(fPos, speakerPosNow.get(antipodeId), 0xf43f5e, {
            dashed: true,
            opacity: 0.95,
          });
          const ang = getPairAngle(fid, antipodeId);
          if (ang !== null) {
            activeArcBadge = {
              pos: mid,
              text: `${ang.toFixed(0)}° antipode`,
              tone: "rose",
            };
          }
        }
      } else if (isDualFocus) {
        const idA = focus[0];
        const idB = focus[1];
        const pA = speakerPosNow.get(idA);
        const pB = speakerPosNow.get(idB);
        buildFocusedTrajectory(idA, idx0, pA);
        buildFocusedTrajectory(idB, idx0, pB);
        if (pA && pB) {
          const ang = getPairAngle(idA, idB);
          const colHex =
            ang === null ? 0x38bdf8 : ang >= 125 ? 0xf43f5e : ang >= 55 ? 0xf59e0b : 0x10b981;
          const tone =
            ang === null ? "cyan" : ang >= 125 ? "rose" : ang >= 55 ? "amber" : "emerald";
          const mid = addCurvedTether(pA, pB, colHex, { tube: true, radius: 0.052, opacity: 0.94 });
          const label =
            ang !== null
              ? `${ang.toFixed(1)}° ${ang >= 125 ? "Contrarian" : ang >= 55 ? "Orthogonal" : "Aligned"}`
              : "Tension Geodesic";
          activeArcBadge = { pos: mid, text: label, tone };
        }
      }

      const fcObj = rCurr.forecast_cone_3d || rCurr.forecast || null;
      const fcPath = fcObj ? fcObj.path || fcObj.forecast_centroid_3d : null;
      const fcSurf = fcObj ? fcObj.surface_y || fcObj.forecast_surface_y : null;
      const fcRadii = fcObj ? fcObj.radii || fcObj.forecast_radius_3d : null;

      if (st.showForecast && Array.isArray(fcPath) && fcPath.length >= 2) {
        const coneColor = LIMIT_CYCLE_DETECTED ? new THREE.Color(0xfbbf24) : regColor;
        const fPts = [cPos.clone()];
        fcPath.forEach((p, fIdx) => {
          const fh = Array.isArray(fcSurf) && fcSurf[fIdx] !== undefined ? fcSurf[fIdx] : 0;
          const lp = Array.isArray(fcSurf) ? liftPoint(p, fh) : p;
          fPts.push(new THREE.Vector3(lp[0], lp[1], lp[2]));
        });

        const spineGeo = new THREE.BufferGeometry().setFromPoints(fPts);
        const spineMat = new THREE.LineDashedMaterial({
          color: coneColor,
          dashSize: 0.24,
          gapSize: 0.14,
          transparent: true,
          opacity: hasSpeakerFocus ? 0.32 : 0.9,
        });
        const spine = new THREE.Line(spineGeo, spineMat);
        spine.computeLineDistances();
        forecastGroup.add(spine);

        const rStart = 0.85;
        for (let k = 0; k < fPts.length - 1; k++) {
          const pA = fPts[k];
          const pB = fPts[k + 1];
          const segVec = new THREE.Vector3().subVectors(pB, pA);
          const segLen = segVec.length();
          if (segLen < 0.02) continue;

          const radA =
            k === 0
              ? rStart
              : Array.isArray(fcRadii) && fcRadii[k - 1] !== undefined
                ? fcRadii[k - 1]
                : 0.6;
          const radB =
            Array.isArray(fcRadii) && fcRadii[k] !== undefined ? fcRadii[k] : radA;

          const cylGeo = new THREE.CylinderGeometry(radB * 0.55, radA * 0.55, segLen, 18, 1, true);
          const cylMat = new THREE.MeshStandardMaterial({
            color: coneColor,
            emissive: coneColor,
            emissiveIntensity: LIMIT_CYCLE_DETECTED ? 0.5 : 0.35,
            transparent: true,
            opacity: (hasSpeakerFocus ? 0.35 : 1.0) * Math.max(0.1, 0.26 - k * 0.03),
            side: THREE.DoubleSide,
            depthWrite: false,
          });
          const cyl = new THREE.Mesh(cylGeo, cylMat);
          cyl.position.copy(pA).add(pB).multiplyScalar(0.5);
          cyl.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), segVec.clone().normalize());
          forecastGroup.add(cyl);

          const outerGeo = new THREE.CylinderGeometry(radB * 0.78, radA * 0.78, segLen, 14, 1, true);
          const outerMat = new THREE.MeshBasicMaterial({
            color: coneColor,
            wireframe: true,
            transparent: true,
            opacity: (hasSpeakerFocus ? 0.25 : 1.0) * Math.max(0.05, 0.15 - k * 0.015),
            depthWrite: false,
          });
          const outerCyl = new THREE.Mesh(outerGeo, outerMat);
          outerCyl.position.copy(cyl.position);
          outerCyl.quaternion.copy(cyl.quaternion);
          forecastGroup.add(outerCyl);

          if (LIMIT_CYCLE_DETECTED) {
            const lcRing = new THREE.Mesh(
              new THREE.TorusGeometry(Math.max(0.18, ((radA + radB) * 0.5) * 0.62), 0.02, 8, 24),
              new THREE.MeshBasicMaterial({
                color: 0xf59e0b,
                transparent: true,
                opacity: (hasSpeakerFocus ? 0.2 : 0.72) * Math.max(0.35, 1 - k * 0.16),
              })
            );
            lcRing.position.copy(cyl.position);
            lcRing.quaternion.copy(cyl.quaternion);
            lcRing.rotateX(Math.PI / 2);
            forecastGroup.add(lcRing);
          }
        }

        const endRad =
          Array.isArray(fcRadii) && fcRadii.length > 0 ? fcRadii[fcRadii.length - 1] : 0.45;
        const targetMarker = new THREE.Mesh(
          new THREE.TorusGeometry(Math.max(0.2, endRad * 0.55), 0.028, 10, 26),
          new THREE.MeshBasicMaterial({
            color: coneColor,
            transparent: true,
            opacity: hasSpeakerFocus ? 0.3 : 0.85,
          })
        );
        targetMarker.rotation.x = Math.PI / 2;
        targetMarker.position.copy(fPts[fPts.length - 1]);
        forecastGroup.add(targetMarker);
      }

      const rId = rCurr.round_id !== undefined ? rCurr.round_id : rCurrIdx + 1;
      const lastId = ROUNDS[T - 1].round_id !== undefined ? ROUNDS[T - 1].round_id : T;
      roundNumEl.textContent = `R${rId} / R${lastId}`;
      pivotPillEl.hidden = !rCurr.is_pivot;

      if (isDualFocus) {
        const spA = store.speakerById.get(focus[0]);
        const spB = store.speakerById.get(focus[1]);
        focusPillEl.hidden = false;
        focusPillEl.textContent = `${(spA && spA.short_name) || focus[0]} ↔ ${(spB && spB.short_name) || focus[1]}`;
      } else if (focus.length === 1) {
        const spA = store.speakerById.get(focus[0]);
        focusPillEl.hidden = false;
        focusPillEl.textContent = `Follow: ${(spA && spA.short_name) || focus[0]}`;
      } else if (basinFocus !== null) {
        const bObj = BASINS.find((b, idx) => (b.id !== undefined ? b.id : idx) === basinFocus);
        focusPillEl.hidden = false;
        focusPillEl.textContent = `Well: ${(bObj && bObj.label) || basinFocus}`;
      } else {
        focusPillEl.hidden = true;
      }

      const spreadVal = rCurr.spread_D !== undefined ? rCurr.spread_D : rCurr.spread;
      const spreadTxt = typeof spreadVal === "number" ? `D=${spreadVal.toFixed(2)}` : "";
      const activeTxt = `${rCurr.active_count !== undefined ? rCurr.active_count : 0}/${N} active`;
      badgeSubEl.textContent = [activeTxt, spreadTxt, rCurr.nearest_basin_label || ""].filter(Boolean).join(" · ");
    }

    function projectToScreen(vec3) {
      const v = vec3.clone().project(camera);
      if (v.z > 1.0) return null;
      const w = hostEl.clientWidth;
      const h = hostEl.clientHeight;
      return {
        x: (v.x * 0.5 + 0.5) * w,
        y: (-v.y * 0.5 + 0.5) * h,
      };
    }

    function updateProjectedLabels(tFloat) {
      overlayEl.innerHTML = "";
      const w = hostEl.clientWidth;
      const h = hostEl.clientHeight;
      if (w < 80 || h < 80) return;

      const st = store.getState();
      if (isPip) {
        if (activeArcBadge) {
          const sc = projectToScreen(activeArcBadge.pos);
          if (sc && sc.x > 16 && sc.x < w - 16 && sc.y > 24 && sc.y < h - 16) {
            const el = document.createElement("div");
            el.className = `geodesic-tag tone-${activeArcBadge.tone}`;
            el.textContent = activeArcBadge.text;
            el.style.left = `${sc.x.toFixed(1)}px`;
            el.style.top = `${sc.y.toFixed(1)}px`;
            overlayEl.appendChild(el);
          }
        }
        return;
      }

      const placed = [];
      function tryPlace(x, y, bw, bh) {
        let cx = Math.max(bw * 0.5 + 8, Math.min(w - bw * 0.5 - 8, x));
        let cy = Math.max(bh * 0.5 + 52, Math.min(h - bh * 0.5 - 48, y));
        for (let attempt = 0; attempt < 6; attempt++) {
          let clash = false;
          for (let k = 0; k < placed.length; k++) {
            const box = placed[k];
            if (Math.abs(cx - box.x) < (bw + box.w) * 0.5 + 4 && Math.abs(cy - box.y) < (bh + box.h) * 0.5 + 3) {
              clash = true;
              cy -= bh + 5;
              break;
            }
          }
          if (!clash) break;
        }
        placed.push({ x: cx, y: cy, w: bw, h: bh });
        return { x: cx, y: cy };
      }

      if (w >= 460) {
        const e = halfExt + 0.35;
        const poleY = st.terrainMode === "wells" ? PLATEAU_Y + 0.12 : 0.15;
        const poleSpecs = [
          { text: `← ${AXIS_POLES.x_neg}`, pos: new THREE.Vector3(-e, poleY, 0) },
          { text: `${AXIS_POLES.x_pos} →`, pos: new THREE.Vector3(e, poleY, 0) },
          { text: `↑ ${AXIS_POLES.z_neg}`, pos: new THREE.Vector3(0, poleY, -e) },
          { text: `↓ ${AXIS_POLES.z_pos}`, pos: new THREE.Vector3(0, poleY, e) },
        ];
        poleSpecs.forEach((p) => {
          const sc = projectToScreen(p.pos);
          if (!sc || sc.x < 48 || sc.x > w - 48 || sc.y < 52 || sc.y > h - 46) return;
          const el = document.createElement("div");
          el.className = "pole-tag";
          el.textContent = p.text;
          el.style.left = `${sc.x.toFixed(1)}px`;
          el.style.top = `${sc.y.toFixed(1)}px`;
          overlayEl.appendChild(el);
        });
      }

      BASINS.forEach((b, bIdx) => {
        const bid = b.id !== undefined ? b.id : bIdx;
        const bc = getBasinCoords(b);
        const bSurf = surfaceYFromDensity(bc.surfaceY);
        const bLabelY =
          st.terrainMode === "wells" ? Math.max(bSurf + 0.92, PLATEAU_Y * 0.72) : bSurf + 0.95;
        const sc = projectToScreen(new THREE.Vector3(bc.x, bLabelY, bc.z));
        if (!sc) return;
        const lbl = String(b.label || `Basin ${bid + 1}`);
        const estW = Math.min(185, lbl.length * 6.8 + 20);
        const pos = tryPlace(sc.x, sc.y, estW, 21);
        const el = document.createElement("button");
        el.type = "button";
        el.className = "basin-tag" + (st.basinFocus === bid ? " is-focused" : "");
        el.style.borderColor = b.color || "#38bdf8";
        el.textContent = lbl;
        el.style.left = `${pos.x.toFixed(1)}px`;
        el.style.top = `${pos.y.toFixed(1)}px`;
        el.dataset.basinId = String(bid);
        overlayEl.appendChild(el);
      });

      if (activeArcBadge) {
        const sc = projectToScreen(activeArcBadge.pos);
        if (sc) {
          const pos = tryPlace(sc.x, sc.y, 128, 22);
          const el = document.createElement("div");
          el.className = `geodesic-tag tone-${activeArcBadge.tone}`;
          el.textContent = activeArcBadge.text;
          el.style.left = `${pos.x.toFixed(1)}px`;
          el.style.top = `${pos.y.toFixed(1)}px`;
          overlayEl.appendChild(el);
        }
      }

      if (T === 0) return;
      const rIdx = Math.round(Math.max(0, Math.min(T - 1, tFloat)));
      const focusSet = new Set(st.focus);
      const primarySpk = st.focus.length === 1 ? store.speakerById.get(st.focus[0]) : null;
      const relIds = new Set(st.focus);
      if (primarySpk) {
        if (primarySpk.ally_id !== null && primarySpk.ally_id !== undefined) relIds.add(primarySpk.ally_id);
        if (primarySpk.antipode_id !== null && primarySpk.antipode_id !== undefined) relIds.add(primarySpk.antipode_id);
      }

      const candidates = [];
      for (let i = 0; i < N; i++) {
        const spk = SPEAKERS[i];
        const sid = getSpeakerId(spk, i);
        const mesh = speakerMeshById.get(sid);
        if (!mesh || !mesh.visible) continue;
        const spSt = store.getSpeakerStateAt(rIdx, sid);
        const spoke = isSpoken(spSt);
        if (st.focus.length > 0) {
          if (!relIds.has(sid) && st.hoveredSpeaker !== sid) continue;
        } else if (!spoke && st.hoveredSpeaker !== sid) {
          continue;
        }
        const pull = spSt ? Number(spSt.pull !== undefined ? spSt.pull : spSt.tension || 0) : 0;
        candidates.push({ spk, sid, mesh, pull });
      }

      let labeled = candidates;
      if (candidates.length > 6) {
        candidates.sort((a, b) => {
          const af = focusSet.has(a.sid) ? 10 : 0;
          const bf = focusSet.has(b.sid) ? 10 : 0;
          return bf + b.pull - (af + a.pull);
        });
        labeled = candidates.slice(0, 6);
      }

      labeled.forEach(({ spk, sid, mesh }) => {
        const sc = projectToScreen(new THREE.Vector3(mesh.position.x, mesh.position.y + 0.34, mesh.position.z));
        if (!sc) return;
        const name = spk.short_name || spk.name || String(sid);
        const estW = Math.min(130, name.length * 6.5 + 24);
        const pos = tryPlace(sc.x, sc.y, estW, 19);
        const el = document.createElement("button");
        el.type = "button";
        el.className = "speaker-tag" + (focusSet.has(sid) ? " pinned" : "");
        el.dataset.speakerId = String(sid);
        el.innerHTML = `<span class="spk-tag-dot" style="background:${escapeHtml(spk.color || "#38bdf8")}"></span><span>${escapeHtml(name)}</span>`;
        el.style.left = `${pos.x.toFixed(1)}px`;
        el.style.top = `${pos.y.toFixed(1)}px`;
        overlayEl.appendChild(el);
      });
    }

    overlayEl.addEventListener("click", (e) => {
      const spkBtn = e.target.closest("[data-speaker-id]");
      if (spkBtn) {
        e.stopPropagation();
        const sid = Number(spkBtn.dataset.speakerId);
        store.commitSpeakerFocus(Number.isNaN(sid) ? spkBtn.dataset.speakerId : sid, e.shiftKey);
        return;
      }
      const bBtn = e.target.closest("[data-basin-id]");
      if (bBtn) {
        e.stopPropagation();
        const bid = Number(bBtn.dataset.basinId);
        store.commitBasinFocus(Number.isNaN(bid) ? bBtn.dataset.basinId : bid);
      }
    });

    function syncToolbarUi() {
      const st = store.getState();
      const tmBtn = toolbarEl.querySelector('[data-action="terrain-mode"]');
      if (tmBtn) {
        tmBtn.textContent = st.terrainMode === "wells" ? "Wells" : "Peaks";
        tmBtn.classList.toggle("active", st.terrainMode === "wells");
      }
      const cmBtn = toolbarEl.querySelector('[data-action="camera-mode"]');
      if (cmBtn) {
        cmBtn.textContent = st.cameraMode === "track" ? "Track" : "Room";
        cmBtn.classList.toggle("active", st.cameraMode === "track");
      }
      toolbarEl.querySelectorAll("[data-cam]").forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.cam === st.cameraPreset);
      });
      toolbarEl.querySelectorAll("[data-opt]").forEach((btn) => {
        btn.classList.toggle("active", Boolean(st[btn.dataset.opt]));
      });
    }

    toolbarEl.addEventListener("click", (e) => {
      const btn = e.target.closest("button");
      if (!btn) return;
      if (btn.dataset.action === "terrain-mode") {
        store.setTerrainMode(store.getState().terrainMode === "wells" ? "peaks" : "wells");
      } else if (btn.dataset.action === "camera-mode") {
        store.setCameraMode(store.getState().cameraMode === "track" ? "room" : "track");
      } else if (btn.dataset.cam) {
        store.setCameraPreset(btn.dataset.cam);
      } else if (btn.dataset.opt) {
        const k = btn.dataset.opt;
        store.setOption(k, !store.getState()[k]);
      }
    });

    pipReturnBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      isPipMinimized = false;
      hostEl.classList.remove("is-pip-min");
      store.setActiveLens("dynamics");
    });

    if (pipMinBtn) {
      pipMinBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        isPipMinimized = !isPipMinimized;
        hostEl.classList.toggle("is-pip-min", isPipMinimized);
        pipMinBtn.textContent = isPipMinimized ? "3D +" : "—";
        pipMinBtn.title = isPipMinimized ? "Expand 3D preview" : "Minimize 3D preview";
        global.requestAnimationFrame(resize);
      });
    }

    let camMorph = null;

    function prefersReducedMotion() {
      return Boolean(
        global.matchMedia && global.matchMedia("(prefers-reduced-motion: reduce)").matches
      );
    }

    function shortestAngleDelta(fromRad, toRad) {
      let diff = (toRad - fromRad) % (Math.PI * 2);
      if (diff > Math.PI) diff -= Math.PI * 2;
      if (diff < -Math.PI) diff += Math.PI * 2;
      return diff;
    }

    function startCameraMorph(dest, durationMs) {
      const dur = prefersReducedMotion() ? 0 : Math.max(0, Number(durationMs || 320));
      const toTarget = dest.target
        ? dest.target.clone()
        : new THREE.Vector3(0, store.getState().terrainMode === "wells" ? 1.0 : 0.85, 0);
      if (dur <= 0) {
        camMorph = null;
        orbit.azimuth = dest.azimuth;
        orbit.polar = dest.polar;
        orbit.distance = dest.distance;
        orbit.target.copy(toTarget);
        syncCameraFromOrbit();
        markDirty(false);
        return;
      }
      camMorph = {
        startTs: performance.now(),
        duration: dur,
        fromAz: orbit.azimuth,
        deltaAz: shortestAngleDelta(orbit.azimuth, dest.azimuth),
        fromPol: orbit.polar,
        toPol: dest.polar,
        fromDist: orbit.distance,
        toDist: dest.distance,
        fromTarget: orbit.target.clone(),
        toTarget,
      };
      markDirty(false);
    }

    function morphForLens(lensKey) {
      const key = String(lensKey || "dynamics").toLowerCase();
      const isWells = store.getState().terrainMode === "wells";
      const baseY = isWells ? 1.0 : 0.85;
      const roomCenter = new THREE.Vector3(0, baseY, 0);
      const centroidTarget = centroidOrb ? centroidOrb.position.clone() : roomCenter;

      if (key === "paths") {
        startCameraMorph(
          { azimuth: Math.PI * 0.5, polar: 0.07, distance: 14.8, target: roomCenter },
          320
        );
      } else if (key === "triad" || key === "footprints") {
        startCameraMorph(
          { azimuth: 0.58, polar: 0.58, distance: 11.8, target: centroidTarget },
          320
        );
      } else if (key === "flow") {
        startCameraMorph(
          { azimuth: 0.14, polar: 1.24, distance: 13.6, target: roomCenter },
          320
        );
      } else if (key === "dynamics") {
        startCameraMorph(
          { azimuth: 0.82, polar: isWells ? 0.8 : 0.92, distance: 13.8, target: roomCenter },
          320
        );
      } else {
        startCameraMorph(
          { azimuth: 1.02, polar: 0.76, distance: 13.4, target: centroidTarget },
          320
        );
      }
    }

    function applyCameraPreset(preset) {
      const isWells = store.getState().terrainMode === "wells";
      const target = new THREE.Vector3(0, isWells ? 1.0 : 0.85, 0);
      if (preset === "top") {
        startCameraMorph({ azimuth: Math.PI * 0.5, polar: 0.07, distance: 14.8, target }, 320);
      } else if (preset === "side") {
        startCameraMorph({ azimuth: 0.22, polar: 1.24, distance: 13.4, target }, 320);
      } else {
        startCameraMorph({ azimuth: 0.82, polar: isWells ? 0.8 : 0.92, distance: 13.8, target }, 320);
      }
    }

    const activePointers = new Map();
    let lastPinchDist = null;
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();

    function pickSpeakerAtClient(clientX, clientY) {
      const rect = canvas.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) return null;
      pointer.x = ((clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const hits = raycaster.intersectObjects(speakerMeshes.filter((m) => m.visible));
      if (hits.length > 0) return hits[0].object.userData.speakerId;
      return null;
    }

    canvas.addEventListener("pointerdown", (e) => {
      camMorph = null;
      activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      orbit.dragging = true;
      orbit.panning = e.button === 2 || e.shiftKey;
      orbit.lastX = e.clientX;
      orbit.lastY = e.clientY;
      orbit.downX = e.clientX;
      orbit.downY = e.clientY;
      orbit.movedDist = 0;
      lastPinchDist = null;
      try {
        canvas.setPointerCapture(e.pointerId);
      } catch (_) {}
    });

    canvas.addEventListener("pointerup", (e) => {
      const wasClick = activePointers.size <= 1 && orbit.movedDist < 6;
      activePointers.delete(e.pointerId);
      if (activePointers.size === 0) orbit.dragging = false;
      lastPinchDist = null;
      try {
        canvas.releasePointerCapture(e.pointerId);
      } catch (_) {}

      if (wasClick) {
        if (isPip) {
          store.setActiveLens("dynamics");
          return;
        }
        const hitId = pickSpeakerAtClient(e.clientX, e.clientY);
        if (hitId !== null) {
          store.commitSpeakerFocus(hitId, e.shiftKey);
        }
      }
    });

    canvas.addEventListener("pointercancel", (e) => {
      activePointers.delete(e.pointerId);
      if (activePointers.size === 0) orbit.dragging = false;
      lastPinchDist = null;
    });

    canvas.addEventListener("pointermove", (e) => {
      if (activePointers.has(e.pointerId)) {
        activePointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
        if (activePointers.size === 2) {
          const pts = Array.from(activePointers.values());
          const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
          if (lastPinchDist !== null && dist > 10) {
            orbit.distance *= Math.pow(lastPinchDist / dist, 0.9);
            orbit.movedDist += 10;
            syncCameraFromOrbit();
            markDirty(false);
          }
          lastPinchDist = dist;
          return;
        }

        if (orbit.dragging) {
          const dx = e.clientX - orbit.lastX;
          const dy = e.clientY - orbit.lastY;
          orbit.lastX = e.clientX;
          orbit.lastY = e.clientY;
          orbit.movedDist += Math.hypot(dx, dy);
          if (orbit.panning) {
            const panScale = orbit.distance * 0.0014;
            orbit.target.x -= dx * panScale * Math.sin(orbit.azimuth);
            orbit.target.z += dx * panScale * Math.cos(orbit.azimuth);
            orbit.target.y = Math.max(0.1, Math.min(3.5, orbit.target.y + dy * panScale));
          } else {
            orbit.azimuth += dx * 0.0065;
            orbit.polar -= dy * 0.0065;
          }
          syncCameraFromOrbit();
          markDirty(false);
          return;
        }
      }

      if (isPip || e.pointerType === "touch") {
        hoverTooltip.style.display = "none";
        return;
      }

      const hitId = pickSpeakerAtClient(e.clientX, e.clientY);
      if (hitId !== null) {
        store.setHoverSpeaker(hitId);
        const rIdx = store.getState().time.now;
        const rObj = ROUNDS[rIdx];
        const spk = store.speakerById.get(hitId);
        const spSt = store.getSpeakerStateAt(rIdx, hitId);
        const rect = canvas.getBoundingClientRect();
        const pullVal = spSt ? Number(spSt.pull !== undefined ? spSt.pull : spSt.tension || 0) : 0;
        const spoke = isSpoken(spSt);
        const rId = rObj && rObj.round_id !== undefined ? rObj.round_id : rIdx + 1;
        hoverTooltip.innerHTML = `
          <div class="tt-name" style="color:${escapeHtml((spk && spk.color) || "#38bdf8")}">${escapeHtml((spk && spk.name) || hitId)}</div>
          <div class="tt-meta">R${rId} · Pull ${pullVal.toFixed(2)} · ${spoke ? "Spoke" : "Silent (carried)"}</div>
          <div class="tt-quote">${spSt && spSt.quote ? `&ldquo;${escapeHtml(spSt.quote)}&rdquo;` : "Click to follow · Shift+click to compare"}</div>
        `;
        const lx = Math.min(rect.width - 268, Math.max(10, e.clientX - rect.left + 14));
        const ly = Math.min(rect.height - 96, Math.max(10, e.clientY - rect.top - 12));
        hoverTooltip.style.left = `${lx}px`;
        hoverTooltip.style.top = `${ly}px`;
        hoverTooltip.style.display = "block";
        canvas.style.cursor = "pointer";
      } else {
        store.setHoverSpeaker(null);
        hoverTooltip.style.display = "none";
        canvas.style.cursor = isPip ? "pointer" : "grab";
      }
    });

    canvas.addEventListener("pointerleave", () => {
      hoverTooltip.style.display = "none";
      store.setHoverSpeaker(null);
    });

    canvas.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        camMorph = null;
        orbit.distance *= Math.exp(e.deltaY * 0.001);
        syncCameraFromOrbit();
        markDirty(false);
      },
      { passive: false }
    );
    canvas.addEventListener("contextmenu", (e) => e.preventDefault());

    let needsScene = true;
    let needsRender = true;

    function markDirty(rebuild) {
      if (rebuild) needsScene = true;
      needsRender = true;
    }

    function resize() {
      const w = Math.max(80, hostEl.clientWidth);
      const h = Math.max(80, hostEl.clientHeight);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h, false);
      syncCameraFromOrbit();
      markDirty(false);
      renderFrame();
    }

    function renderFrame() {
      if (needsScene) {
        rebuildSceneForRound(store.getState().time.roundFloat);
        needsScene = false;
      }
      renderer.render(scene, camera);
      updateProjectedLabels(store.getState().time.roundFloat);
      needsRender = false;
    }

    buildTerrain();
    syncCameraFromOrbit();
    syncToolbarUi();

    store.subscribe((st, meta) => {
      if (meta.terrainModeChanged) {
        buildTerrain();
        syncToolbarUi();
        markDirty(true);
        return;
      }
      if (meta.cameraPresetChanged) {
        applyCameraPreset(st.cameraPreset);
        syncToolbarUi();
        return;
      }
      if (meta.cameraChanged || meta.optionChanged) {
        syncToolbarUi();
        markDirty(true);
        return;
      }
      if (meta.hoverOnly || meta.roundChanged || meta.focusChanged || meta.rangeChanged) {
        markDirty(true);
      }
    });

    const ro = new ResizeObserver(() => resize());
    ro.observe(hostEl);

    let lastTs = performance.now();
    function animate(now) {
      global.requestAnimationFrame(animate);
      const dt = Math.min(0.05, (now - lastTs) / 1000);
      lastTs = now;
      const st = store.getState();

      if (st.isPlaying && T > 1) {
        const nextR = st.time.roundFloat + dt * 0.65 * st.speedMult;
        if (nextR >= T - 1) {
          store.setRound(T - 1, true);
        } else {
          store.setRound(nextR, false, { playingTick: true });
        }
      }

      if (camMorph) {
        const elapsed = now - camMorph.startTs;
        const u = camMorph.duration > 0 ? Math.min(1, Math.max(0, elapsed / camMorph.duration)) : 1;
        const ease = 1 - Math.pow(1 - u, 3);
        orbit.azimuth = camMorph.fromAz + camMorph.deltaAz * ease;
        orbit.polar = camMorph.fromPol + (camMorph.toPol - camMorph.fromPol) * ease;
        orbit.distance = camMorph.fromDist + (camMorph.toDist - camMorph.fromDist) * ease;
        orbit.target.lerpVectors(camMorph.fromTarget, camMorph.toTarget, ease);
        syncCameraFromOrbit();
        needsRender = true;
        if (u >= 1) camMorph = null;
      }

      if (st.autoSpin && !orbit.dragging && !camMorph) {
        orbit.azimuth += dt * 0.35;
        syncCameraFromOrbit();
        needsRender = true;
      }

      if (st.cameraMode === "track" && st.focus.length >= 1 && !orbit.dragging && !camMorph) {
        const mesh = speakerMeshById.get(st.focus[0]);
        if (mesh && mesh.visible && orbit.target.distanceTo(mesh.position) > 0.015) {
          orbit.target.lerp(mesh.position, 0.09);
          syncCameraFromOrbit();
          needsRender = true;
        }
      } else if (st.cameraMode === "room" && !orbit.dragging && !orbit.panning && !camMorph) {
        const defaultTarget = new THREE.Vector3(0, st.terrainMode === "wells" ? 1.0 : 0.85, 0);
        if (st.focus.length === 0 && orbit.target.distanceTo(defaultTarget) > 0.015 && orbit.movedDist === 0) {
          orbit.target.lerp(defaultTarget, 0.08);
          syncCameraFromOrbit();
          needsRender = true;
        }
      }

      if (st.basinFocus !== null) {
        const pulse = 1.12 + Math.sin(now * 0.004) * 0.07;
        basinRings.forEach((ring) => {
          if (ring.userData.basinId === st.basinFocus) {
            ring.scale.setScalar(pulse);
            needsRender = true;
          }
        });
      }

      if (needsScene || needsRender) {
        renderFrame();
      }
    }

    resize();
    global.requestAnimationFrame(animate);

    return {
      resize,
      setPipMode(flag) {
        const next = Boolean(flag);
        if (isPip === next) return;
        isPip = next;
        hostEl.classList.toggle("is-pip", isPip);
        if (!isPip) {
          isPipMinimized = false;
          hostEl.classList.remove("is-pip-min");
          if (pipMinBtn) pipMinBtn.textContent = "—";
        }
        hoverTooltip.style.display = "none";
        global.requestAnimationFrame(resize);
      },
      setOrbitAngles(azimuthRad, polarRad, distance) {
        camMorph = null;
        orbit.target.set(0, store.getState().terrainMode === "wells" ? 1.0 : 0.85, 0);
        orbit.azimuth = Number(azimuthRad);
        orbit.polar = Math.max(0.06, Math.min(Math.PI * 0.47, Number(polarRad)));
        orbit.distance = Number(distance || 13.8);
        syncCameraFromOrbit();
        markDirty(false);
        renderFrame();
      },
      morphForLens,
      renderNow() {
        markDirty(true);
        renderFrame();
      },
    };
  }

  global.KLensStage3D = {
    mount,
  };
})(window);
