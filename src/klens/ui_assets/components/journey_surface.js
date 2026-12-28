(function (global) {
  "use strict";

  function esc(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function num(v, fallback) {
    const n = Number(v);
    return Number.isFinite(n) ? n : fallback == null ? 0 : fallback;
  }

  function clamp(v, lo, hi) {
    const n = num(v, lo);
    return n < lo ? lo : n > hi ? hi : n;
  }

  function fmt(v, digits) {
    const n = Number(v);
    if (!Number.isFinite(n)) return "—";
    return n.toFixed(digits == null ? 2 : digits);
  }

  function trunc(str, max) {
    const s = String(str == null ? "" : str).replace(/\s+/g, " ").trim();
    if (!max || s.length <= max) return s;
    return s.slice(0, max - 1).trimEnd() + "…";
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
    if (b && Array.isArray(b.center_3d)) {
      return {
        x: num(b.center_3d[0], 0),
        y: num(b.center_3d[1], 0),
        z: num(b.center_3d[2], 0),
        surfaceY: num(b.surface_y !== undefined ? b.surface_y : b.center_3d[1], 0),
      };
    }
    return {
      x: num(b && b.x, 0),
      y: num(b && b.y, 0),
      z: num(b && b.z, 0),
      surfaceY: num(b && b.surface_y, 0),
    };
  }

  function canonicalRole(profile) {
    const p = profile || {};
    if (p.isProcedural) return "procedural";
    const r = String(p.role || p.triadRole || "consensus").toLowerCase();
    if (r.includes("contra")) return "contrarian";
    if (r.includes("ortho")) return "orthogonal";
    if (r.includes("out")) return "outlier";
    return "consensus";
  }

  const PALETTE = {
    daylight: {
      paper: "#f5f1e8",
      plate: "#fbf8f2",
      band: "#ece6d8",
      ink: "#1e1b18",
      inkSoft: "#4e473e",
      inkMuted: "#675f54",
      indigo: "#2f4562",
      sienna: "#973b1f",
      sage: "#2e6d56",
      ochre: "#80540d",
      terrainLow: "#b9ab92",
      terrainMid: "#e5dccb",
      terrainHigh: "#f7f3ea",
      gridMajor: "#a99c85",
      gridMinor: "#cfc5b2",
      contour: "#6b6050",
      contourHigh: "#2f4562",
      fogDensity: 0.012,
      keyLight: "#fff8eb",
      rimLight: "#98b4d0",
      hemiSky: "#fbf7ee",
      hemiGround: "#a89d88",
    },
    dusk: {
      paper: "#151412",
      plate: "#1c1a17",
      band: "#23201c",
      ink: "#ebe5d8",
      inkSoft: "#bdb4a5",
      inkMuted: "#938a7c",
      indigo: "#88a8cf",
      sienna: "#eb8567",
      sage: "#73ba9f",
      ochre: "#e3af54",
      terrainLow: "#0c0b0a",
      terrainMid: "#1e1b17",
      terrainHigh: "#302b24",
      gridMajor: "#4a4338",
      gridMinor: "#2c2721",
      contour: "#8b8172",
      contourHigh: "#88a8cf",
      fogDensity: 0.014,
      keyLight: "#f6e7cf",
      rimLight: "#73ba9f",
      hemiSky: "#88a8cf",
      hemiGround: "#11100e",
    },
  };

  function roleHex(roleKey, themeName) {
    const p = PALETTE[themeName === "dusk" ? "dusk" : "daylight"];
    if (roleKey === "contrarian") return p.sienna;
    if (roleKey === "orthogonal" || roleKey === "outlier") return p.ochre;
    if (roleKey === "procedural") return p.indigo;
    return p.sage;
  }

  function roleTypeCode(roleKey) {
    if (roleKey === "contrarian") return 1.0;
    if (roleKey === "orthogonal" || roleKey === "outlier") return 2.0;
    if (roleKey === "procedural") return 3.0;
    return 0.0;
  }

  function basinHex(idx, themeName) {
    const p = PALETTE[themeName === "dusk" ? "dusk" : "daylight"];
    const inks = [p.indigo, p.sage, p.ochre, p.sienna];
    return inks[Math.abs(idx) % inks.length];
  }

  function roleInkVar(roleKey) {
    if (roleKey === "contrarian") return "var(--j-sienna)";
    if (roleKey === "orthogonal" || roleKey === "outlier") return "var(--j-ochre)";
    if (roleKey === "procedural") return "var(--j-indigo)";
    return "var(--j-sage)";
  }

  function polarPoint(cx, cy, r, deg) {
    const rad = ((deg - 90) * Math.PI) / 180;
    return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
  }

  function arcPath(cx, cy, r, startDeg, sweepDeg) {
    const sweep = clamp(sweepDeg, 8, 352);
    const p0 = polarPoint(cx, cy, r, startDeg);
    const p1 = polarPoint(cx, cy, r, startDeg + sweep);
    const large = sweep > 180 ? 1 : 0;
    return `M ${p0.x.toFixed(1)} ${p0.y.toFixed(1)} A ${r.toFixed(1)} ${r.toFixed(1)} 0 ${large} 1 ${p1.x.toFixed(1)} ${p1.y.toFixed(1)}`;
  }

  function starPath(cx, cy, ro, ri) {
    const pts = [];
    for (let i = 0; i < 8; i++) {
      const a = (i * Math.PI) / 4 - Math.PI / 2;
      const rad = i % 2 === 0 ? ro : ri;
      pts.push(`${i === 0 ? "M" : "L"} ${(cx + rad * Math.cos(a)).toFixed(1)} ${(cy + rad * Math.sin(a)).toFixed(1)}`);
    }
    return pts.join(" ") + " Z";
  }

  function buildVoiceGlyphSvg(profile, spoken, size) {
    const s = size || 46;
    const cx = s / 2;
    const cy = s / 2;
    const rRing = s * 0.37;
    const rCore = s * 0.145;
    const roleKey = canonicalRole(profile);
    const ink = roleInkVar(roleKey);
    const anchorNorm = clamp(profile && profile.anchoringNorm != null ? profile.anchoringNorm : 0.45, 0.12, 1.0);
    const uptakeNorm = clamp(profile && profile.uptakeNorm != null ? profile.uptakeNorm : 0.4, 0.12, 1.0);
    const sweep = 42 + anchorNorm * 304;
    const haloR = rCore + uptakeNorm * (s * 0.2);

    const fillAttr = spoken ? ink : "var(--j-paper)";
    const strokeDash = spoken ? "" : ' stroke-dasharray="2.4,2"';
    let coreShape = "";
    if (roleKey === "contrarian") {
      const h = rCore * 1.25;
      coreShape = `<polygon points="${cx.toFixed(1)},${(cy - h).toFixed(1)} ${(cx - h).toFixed(1)},${(cy + h * 0.85).toFixed(1)} ${(cx + h).toFixed(1)},${(cy + h * 0.85).toFixed(1)}" fill="${fillAttr}" stroke="${ink}" stroke-width="1.6"${strokeDash} />`;
    } else if (roleKey === "orthogonal") {
      coreShape = `<path d="${starPath(cx, cy, rCore * 1.38, rCore * 0.5)}" fill="${fillAttr}" stroke="${ink}" stroke-width="1.4"${strokeDash} />`;
    } else if (roleKey === "outlier") {
      const h = rCore * 1.25;
      coreShape = `<polygon points="${cx.toFixed(1)},${(cy - h).toFixed(1)} ${(cx + h).toFixed(1)},${cy.toFixed(1)} ${cx.toFixed(1)},${(cy + h).toFixed(1)} ${(cx - h).toFixed(1)},${cy.toFixed(1)}" fill="${fillAttr}" stroke="${ink}" stroke-width="1.5"${strokeDash} />`;
    } else {
      coreShape = `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${rCore.toFixed(1)}" fill="${fillAttr}" stroke="${ink}" stroke-width="1.6"${strokeDash} />`;
    }

    return (
      `<svg width="${s}" height="${s}" viewBox="0 0 ${s} ${s}" aria-hidden="true" style="flex-shrink:0;display:block;">` +
      `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${haloR.toFixed(1)}" fill="${ink}" fill-opacity="${(0.09 + uptakeNorm * 0.15).toFixed(2)}" />` +
      `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${rRing.toFixed(1)}" fill="none" stroke="var(--j-rule-strong)" stroke-width="0.8" stroke-dasharray="2,2.4" />` +
      `<path d="${arcPath(cx, cy, rRing, 0, sweep)}" fill="none" stroke="${ink}" stroke-width="1.9" stroke-linecap="round" />` +
      coreShape +
      `</svg>`
    );
  }

  const AMOEBA_VERT = `
    uniform float uTime;
    uniform float uSeed;
    uniform vec3 uVelDir;
    uniform float uVelMag;
    uniform vec3 uPullDir;
    uniform float uPullStrength;
    uniform vec3 uSecondPullDir;
    uniform float uSecondPullStrength;
    uniform float uAnchoring;
    uniform float uUptake;
    uniform float uRoleType;
    uniform float uReducedMotion;
    varying vec3 vNormalW;
    varying vec3 vViewDir;
    varying float vLobe;
    varying vec3 vLocalPos;

    float organicNoise(vec3 p, float t) {
      float n1 = sin(p.x * 3.1 + t * 1.4 + uSeed) * cos(p.y * 2.9 - t * 1.1 + uSeed * 0.7) * sin(p.z * 3.3 + t * 0.9);
      float n2 = sin(p.x * 5.7 - p.z * 4.8 + t * 1.9 + uSeed * 1.3) * 0.5;
      float n3 = cos(p.y * 6.2 + p.x * 4.1 - t * 1.5 - uSeed) * 0.32;
      return (n1 + n2 + n3) / 1.82;
    }

    void main() {
      vec3 n = normalize(position);
      float t = uReducedMotion > 0.5 ? 0.0 : uTime;
      float viscosity = mix(1.0, 0.42, clamp(uAnchoring, 0.0, 1.0));
      float reach = 0.65 + 0.85 * clamp(uUptake, 0.0, 1.0);

      float wave = organicNoise(n * 1.45, t) * 0.19 * viscosity;
      float az = atan(n.z, n.x);
      float roleWave = 0.0;

      if (uRoleType > 0.5 && uRoleType < 1.5) {
        float tri = pow(max(0.0, cos(3.0 * az + t * 0.5 + uSeed)), 2.2);
        roleWave = tri * 0.24 * (1.0 - abs(n.y) * 0.5);
      } else if (uRoleType >= 1.5 && uRoleType < 2.5) {
        float star = pow(0.5 + 0.5 * cos(5.0 * az - t * 0.45 + uSeed), 2.8);
        roleWave = star * 0.34 * (1.0 - abs(n.y) * 0.65) * reach;
      } else if (uRoleType >= 2.5) {
        roleWave = sin(az * 4.0 + uSeed) * 0.04;
      } else {
        roleWave = sin(az * 2.0 + t * 0.7 + uSeed) * 0.08 * (1.0 - abs(n.y) * 0.4);
      }

      float velDot = max(0.0, dot(n, normalize(uVelDir + vec3(1e-5, 0.0, 0.0))));
      float velPod = pow(velDot, 3.2) * (0.08 + 0.42 * clamp(uVelMag, 0.0, 1.4)) * reach;

      float pullDot = max(0.0, dot(n, normalize(uPullDir + vec3(1e-5, 0.0, 0.0))));
      float pullPod = pow(pullDot, 3.8) * clamp(uPullStrength, 0.0, 1.2) * 0.52 * reach;

      float secDot = max(0.0, dot(n, normalize(uSecondPullDir + vec3(1e-5, 0.0, 0.0))));
      float secPod = pow(secDot, 4.2) * clamp(uSecondPullStrength, 0.0, 1.0) * 0.32 * reach;

      float disp = 1.0 + wave + roleWave + velPod + pullPod + secPod;
      vec3 displaced = position * disp;
      displaced.y *= 0.72;
      displaced.y += (velPod + pullPod) * 0.04;

      vLobe = clamp(velPod + pullPod + secPod + max(0.0, roleWave), 0.0, 1.0);
      vLocalPos = displaced;

      vec4 worldPos = modelMatrix * vec4(displaced, 1.0);
      vNormalW = normalize(mat3(modelMatrix) * normalize(n + uPullDir * pullPod * 0.35 + uVelDir * velPod * 0.35));
      vViewDir = normalize(cameraPosition - worldPos.xyz);
      gl_Position = projectionMatrix * viewMatrix * worldPos;
    }
  `;

  const AMOEBA_FRAG = `
    uniform vec3 uBaseColor;
    uniform vec3 uRimColor;
    uniform vec3 uCoreColor;
    uniform float uOpacity;
    uniform float uSpoken;
    uniform float uFocusBoost;
    uniform float uTime;
    uniform float uSeed;
    uniform float uReducedMotion;
    varying vec3 vNormalW;
    varying vec3 vViewDir;
    varying float vLobe;
    varying vec3 vLocalPos;

    void main() {
      vec3 N = normalize(vNormalW);
      vec3 V = normalize(vViewDir);
      float ndv = clamp(abs(dot(N, V)), 0.0, 1.0);
      float fresnel = pow(1.0 - ndv, 2.15);

      vec3 lightDir = normalize(vec3(0.55, 0.85, 0.42));
      float diffuse = 0.52 + 0.48 * max(dot(N, lightDir), 0.0);
      float t = uReducedMotion > 0.5 ? 0.0 : uTime;
      float plasma = 0.5 + 0.5 * sin(vLocalPos.x * 11.0 + vLocalPos.z * 9.0 - t * 1.8 + uSeed);

      vec3 bodyCol = mix(uBaseColor * diffuse, uCoreColor, (1.0 - fresnel) * 0.22 + plasma * 0.12);
      vec3 col = mix(bodyCol, uRimColor, clamp(fresnel * 0.88 + vLobe * 0.28, 0.0, 1.0));

      if (uFocusBoost > 0.5) {
        col = mix(col, uRimColor, 0.22);
      }

      float alpha = uOpacity * mix(0.52, 0.96, fresnel * 0.72 + (1.0 - vLobe * 0.25) * 0.28);
      if (uSpoken < 0.5) {
        float stipple = step(0.25, fract((vLocalPos.x + vLocalPos.z) * 14.0));
        alpha *= mix(0.22, 0.48, fresnel) * mix(0.7, 1.0, stipple);
      }

      gl_FragColor = vec4(col, clamp(alpha, 0.1, 0.96));
    }
  `;

  const VEIN_VERT = `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `;

  const VEIN_FRAG = `
    uniform vec3 uColor;
    uniform vec3 uPulseColor;
    uniform float uTime;
    uniform float uOpacity;
    uniform float uReducedMotion;
    varying vec2 vUv;

    void main() {
      float t = uReducedMotion > 0.5 ? 0.0 : uTime;
      float pulse = pow(0.5 + 0.5 * sin(vUv.x * 24.0 - t * 3.8), 3.0);
      float taper = smoothstep(0.0, 0.16, vUv.x) * (0.45 + 0.55 * vUv.x);
      vec3 col = mix(uColor, uPulseColor, pulse * 0.65);
      float alpha = uOpacity * taper * (0.68 + 0.32 * pulse);
      gl_FragColor = vec4(col, clamp(alpha, 0.05, 0.95));
    }
  `;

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

  function mount(hostEl, bundle, store, opts) {
    const options = opts || {};
    const onSwitchSurface =
      typeof options.onSwitchSurface === "function"
        ? options.onSwitchSurface
        : typeof options.onSwitchObservatory === "function"
          ? (s) => {
              if (s === "observatory") options.onSwitchObservatory();
            }
          : null;

    const THREE = global.THREE;
    const meta = (bundle && bundle.meta) || {};
    const summary = meta.summary || {};
    const ROUNDS = (bundle && Array.isArray(bundle.rounds)) ? bundle.rounds : [];
    const SPEAKERS = (bundle && Array.isArray(bundle.speakers)) ? bundle.speakers : [];
    const BASINS = (bundle && Array.isArray(bundle.basins)) ? bundle.basins : [];
    const DSPACE = (bundle && bundle.dspace_summaries) || {};
    const BLOCKS = (bundle && bundle.context_track && Array.isArray(bundle.context_track.blocks))
      ? bundle.context_track.blocks
      : [];
    const TERRAIN = (bundle && bundle.terrain) || {
      n_grid: 2,
      half_extent: 5.0,
      max_height: 1.8,
      heights: [[0, 0], [0, 0]],
      basin_map: [[0, 0], [0, 0]],
      contours: [],
    };
    const T = ROUNDS.length;
    const N = SPEAKERS.length;
    const B = BASINS.length;

    const SPEAKER_PROFILES =
      global.KLensGlyphs && typeof global.KLensGlyphs.buildSpeakerProfileMap === "function"
        ? global.KLensGlyphs.buildSpeakerProfileMap(bundle)
        : new Map();

    const speakerById = new Map();
    const speakerIds = [];
    for (let i = 0; i < N; i++) {
      const sp = SPEAKERS[i];
      const sid = getSpeakerId(sp, i);
      speakerById.set(sid, sp);
      speakerIds.push(sid);
    }

    const roundIdToIdx = new Map();
    const blocksByRoundIdx = new Map();
    for (let i = 0; i < T; i++) {
      const rId = ROUNDS[i] && ROUNDS[i].round_id != null ? Number(ROUNDS[i].round_id) : i + 1;
      roundIdToIdx.set(rId, i);
      blocksByRoundIdx.set(i, []);
    }
    for (let i = 0; i < BLOCKS.length; i++) {
      const blk = BLOCKS[i];
      if (!blk) continue;
      let rIdx = blk.round_index != null ? Number(blk.round_index) : roundIdToIdx.get(Number(blk.round_id));
      if (!Number.isFinite(rIdx)) rIdx = 0;
      rIdx = clamp(rIdx, 0, Math.max(0, T - 1));
      if (!blocksByRoundIdx.has(rIdx)) blocksByRoundIdx.set(rIdx, []);
      blocksByRoundIdx.get(rIdx).push(blk);
    }

    const basinCoords = BASINS.map((b, idx) => {
      const c = getBasinCoords(b);
      return {
        id: b && b.id !== undefined ? b.id : idx,
        idx,
        label: (b && b.label) || `Basin ${idx + 1}`,
        x: c.x,
        y: c.y,
        z: c.z,
        surfaceY: c.surfaceY,
        radius: Math.max(0.65, num(b && b.radius, 1.05)),
        massShare: clamp(num(b && b.mass_share, 1 / Math.max(1, B)), 0.05, 1.0),
        apiScore: num(b && b.api_score, 0.5),
        inPlaneFidelity: num(b && b.in_plane_fidelity, 0.85),
        keywords: Array.isArray(b && b.keywords) ? b.keywords : Array.isArray(b && b.terms) ? b.terms : [],
      };
    });

    const halfExt = Math.max(2.5, num(TERRAIN.half_extent, 5.2));
    const maxTerrainH = Math.max(0.25, num(TERRAIN.max_height, 1.8));
    const PLATEAU_Y = Math.max(1.5, maxTerrainH * 0.96);

    const motionMq =
      typeof global.matchMedia === "function"
        ? global.matchMedia("(prefers-reduced-motion: reduce)")
        : null;
    let reducedMotion = Boolean(motionMq && motionMq.matches);
    if (motionMq && typeof motionMq.addEventListener === "function") {
      motionMq.addEventListener("change", (ev) => {
        reducedMotion = Boolean(ev.matches);
        syncReducedMotionUniforms();
      });
    }

    let theme = "daylight";
    let isVisible = false;
    let showVeins = true;
    let showHyphae = true;
    let showContours = true;
    let showFlow = false;
    let fieldMode = "density"; // "density" | "koopman" | "mismatch"
    let cameraPreset = "iso";
    let dossierOpen = false;
    let liveDripActive = false;
    let liveWs = null;
    let liveWsStatus = "Disconnected";
    let liveDeltaNote = "";
    let liveStreamHelmholtz = null;
    let liveStreamAdaptive = null;
    let liveStreamInterventions = [];
    let liveWsSessionId = null;
    let lastExternalPlayTickTs = 0;

    const ADAPTIVE_PRESET_MAP = {
      strict: { alpha: 0.08, z_advisory: 0.85, z_critical: 1.50, label: "Strict" },
      balanced: { alpha: 0.15, z_advisory: 0.75, z_critical: 1.40, label: "Bal" },
      sensitive: { alpha: 0.22, z_advisory: 0.60, z_critical: 1.25, label: "Sens" },
    };
    const initAdSummary = (bundle && bundle.adaptive_summary) || {};
    const initAdCfg = (initAdSummary && initAdSummary.config) || {};
    let adaptiveState = {
      preset: "balanced",
      alpha: num(initAdCfg.alpha, 0.15),
      zAdvisory: num(initAdCfg.z_advisory, 0.75),
      zCritical: num(initAdCfg.z_critical, 1.40),
      domainPrior: String(initAdCfg.domain_prior || "matched"),
      domainHint: String(initAdSummary.domain_hint || "auto"),
      source: "Bundle",
    };
    if (adaptiveState.alpha <= 0.10) adaptiveState.preset = "strict";
    else if (adaptiveState.alpha >= 0.20) adaptiveState.preset = "sensitive";
    let adaptiveTimelineOverride = null;
    let adaptiveSummaryOverride = null;
    let detectorPanelOpen = false;
    let adaptiveFetchTimer = null;
    let adaptiveAbortCtrl = null;

    const subsetSelectedIds = new Set();
    let subsetPhysicsCache = null;
    let subsetPhysicsCacheKey = "";
    let subsetPhysicsPending = false;
    let subsetAbortCtrl = null;
    const apiAnalysisBase =
      global.location && /^https?:$/i.test(global.location.protocol) && bundle && bundle.analysis_id
        ? `/api/v1/analyses/${encodeURIComponent(String(bundle.analysis_id))}`
        : null;

    const titleText = meta.title || "KLens Deliberation";

    hostEl.className = "journey-root";
    hostEl.dataset.journeyTheme = theme;
    hostEl.innerHTML = `
      <a class="journey-skip-link" href="#journey-main-stage">Skip to 3D Topological Journey Map</a>
      <header class="journey-masthead">
        <div class="journey-brand">
          <div class="journey-reg-mark" aria-hidden="true">
            <span class="journey-reg-dot" style="background:var(--j-indigo);"></span>
            <span class="journey-reg-dot" style="background:var(--j-sienna);"></span>
            <span class="journey-reg-dot" style="background:var(--j-sage);"></span>
            <span class="journey-reg-dot" style="background:var(--j-ochre);"></span>
          </div>
          <span class="journey-wordmark">KLens</span>
          <span class="journey-edition-tag">Journey</span>
          <span class="journey-specimen-stamp" title="${esc(titleText)}">
            <span>${esc(trunc(titleText, 30))} · ${T}r · ${N} voices</span>
          </span>
        </div>

        <nav class="journey-surface-switch" aria-label="KLens peer surfaces">
          <button type="button" class="journey-seg-btn" data-peer-surface="journey" aria-pressed="true">Journey</button>
          <button type="button" class="journey-seg-btn" data-peer-surface="folio" aria-pressed="false">Folio</button>
          <button type="button" class="journey-seg-btn" data-peer-surface="observatory" aria-pressed="false">Observatory</button>
        </nav>

        <div class="journey-controls-bar" role="toolbar" aria-label="3D Journey map controls">
          <div class="journey-seg-group" role="group" aria-label="Camera presets">
            <button type="button" class="journey-seg-btn" data-jcam="iso" aria-pressed="true">Iso</button>
            <button type="button" class="journey-seg-btn" data-jcam="top" aria-pressed="false">Top</button>
            <button type="button" class="journey-seg-btn" data-jcam="follow" aria-pressed="false">Follow</button>
          </div>

          <div class="journey-seg-group" role="group" aria-label="Terrain elevation mode">
            <button type="button" class="journey-seg-btn" data-jterrain="wells" aria-pressed="true">Wells</button>
            <button type="button" class="journey-seg-btn" data-jterrain="peaks" aria-pressed="false">Peaks</button>
          </div>

          <div class="journey-seg-group" role="group" aria-label="Surface potential field">
            <button type="button" class="journey-seg-btn" data-jfield="density" aria-pressed="true" title="Empirical Boltzmann occupation surface V_occ (where discussion spent time)">Density</button>
            <button type="button" class="journey-seg-btn" data-jfield="koopman" aria-pressed="false" title="Dynamical Koopman Helmholtz potential Phi_K (where the vector field pulls)">Koopman Φ</button>
            <button type="button" class="journey-seg-btn" data-jfield="mismatch" aria-pressed="false" title="Signed contrast Phi_K minus V_occ (Indigo=emerging/hijack sink, Sienna=holdout crater)">Δ Mismatch</button>
          </div>

          <button type="button" class="journey-btn is-mono" id="journey-scale-btn" aria-expanded="false" aria-controls="journey-scale-panel" title="Configure potential well scaling law, contrastive relief, and pull vector scale">Scale: Log</button>
          <button type="button" class="journey-btn is-mono" id="journey-detector-btn" aria-expanded="false" aria-controls="journey-detector-panel" title="Adaptive Conformal Detector sensitivity (α) and domain baseline prior">Detector: Bal</button>

          <div class="journey-contrast-pill" title="Purely visual relief & pull-contrast exaggeration — mathematical metrics (V_occ, Φ_K, ρ, Shift, |λ₂|) stay unscaled">
            <label for="journey-contrast-inline">Contrast</label>
            <input id="journey-contrast-inline" class="journey-slider" type="range" min="0.5" max="3.5" step="0.1" value="1.6" aria-label="Visual contrastive relief scale (math unscaled)" />
            <span class="journey-contrast-val" id="journey-contrast-inline-val">1.6×</span>
          </div>

          <button type="button" class="journey-btn is-mono" id="journey-opt-veins" aria-pressed="true">Veins</button>
          <button type="button" class="journey-btn is-mono" id="journey-opt-hyphae" aria-pressed="true">Hyphae</button>
          <button type="button" class="journey-btn is-mono" id="journey-opt-contours" aria-pressed="true">Contours</button>
          <button type="button" class="journey-btn is-mono" id="journey-opt-flow" aria-pressed="false" title="Overlay draped 3D Koopman vector streamlines colored by rotational curl">Flow</button>
          <button type="button" class="journey-btn is-mono" id="journey-theme-btn" aria-pressed="false">☾ Dusk</button>
          <button type="button" class="journey-btn is-mono" id="journey-cli-btn" aria-expanded="false" aria-controls="journey-cli-panel" title="CLI command & data exports">CLI</button>
          <button type="button" class="journey-btn is-indigo" id="journey-dossier-btn" aria-expanded="false" aria-controls="journey-dossier">Dossier</button>
        </div>
      </header>

      <main id="journey-main-stage" class="journey-main" tabindex="-1">
        <div class="journey-canvas-host" id="journey-canvas-host">
          <canvas class="journey-canvas" id="journey-canvas" aria-label="3D Topological Journey Map with organic amoeboid agents and semantic attractor wells"></canvas>
          <div class="journey-labels-layer" id="journey-labels-layer"></div>
        </div>

        <section class="journey-hud-plate" aria-label="Live topological telemetry">
          <div class="journey-hud-row">
            <span class="journey-hud-round" id="journey-hud-round">Round 1</span>
            <span class="journey-hud-pill" id="journey-hud-regime">Active</span>
            <span class="journey-hud-pill is-pivot" id="journey-hud-pivot" hidden>★ Pivot</span>
            <span class="journey-hud-pill is-caution" id="journey-hud-caution" hidden>⚠ Caution</span>
            <span class="journey-hud-pill is-live" id="journey-hud-live" hidden>● Live</span>
          </div>
          <div class="journey-hud-sub" id="journey-hud-sub"></div>
          <div class="journey-hud-metrics" id="journey-hud-metrics"></div>
          <div class="journey-caution-banner" id="journey-caution-banner" role="alert" hidden></div>
        </section>

        <div class="journey-legend-bar" aria-label="Morphological ink legend">
          <span class="journey-legend-item"><span class="journey-proj-dot" style="background:var(--j-sage);"></span>Consensus</span>
          <span class="journey-legend-item"><span class="journey-proj-dot" style="background:var(--j-sienna);"></span>Contrarian 180°</span>
          <span class="journey-legend-item"><span class="journey-proj-dot" style="background:var(--j-ochre);"></span>Orthogonal 90°</span>
          <span class="journey-legend-item"><span class="journey-proj-dot" style="background:var(--j-indigo);"></span>Chair</span>
        </div>

        <div class="journey-fallback-badge" id="journey-fallback-badge" hidden>2D Organic Canvas Mode</div>

        <div class="journey-flow-legend" id="journey-flow-legend" aria-label="Vector field and visual contrast legend" hidden>
          <span class="journey-flow-chip"><span class="journey-flow-swatch" style="background:#0284c7;"></span>Inward Pull</span>
          <span class="journey-flow-chip"><span class="journey-flow-swatch" style="background:#ea580c;"></span>Curl Spin</span>
          <span class="journey-flow-chip"><span class="journey-flow-swatch" style="background:#f59e0b;"></span>V_occ → <span class="journey-flow-swatch" style="background:#06b6d4;"></span>Φ_K Shift</span>
          <span class="journey-flow-chip">Thickness = Pull Speed</span>
          <span class="journey-flow-tag-pure" id="journey-flow-pure-tag">Contrast 1.6× · Math Unscaled</span>
        </div>

        <div class="journey-tooltip" id="journey-tooltip" role="status" aria-live="polite" hidden></div>

        <section class="journey-scale-panel" id="journey-scale-panel" aria-label="Potential well scaling controls" hidden>
          <div class="journey-scale-head">
            <strong class="journey-serif" style="font-size:0.98rem;font-weight:500;color:var(--j-ink);">Potential Scaling</strong>
            <button type="button" class="journey-btn is-mono" id="journey-scale-close" aria-label="Close potential scaling controls" style="min-block-size:24px;padding:0.15rem 0.45rem;">✕</button>
          </div>
          <div class="journey-scale-row">
            <div class="journey-scale-head">
              <span>Law</span>
              <span class="journey-mono" id="journey-scale-mode-desc" style="font-size:0.68rem;">Boltzmann free energy</span>
            </div>
            <div class="journey-seg-group" role="group" aria-label="Potential scaling law" style="width:100%;">
              <button type="button" class="journey-seg-btn" data-jscale="log" aria-pressed="true" style="flex:1;">Log</button>
              <button type="button" class="journey-seg-btn" data-jscale="linear" aria-pressed="false" style="flex:1;">Linear</button>
              <button type="button" class="journey-seg-btn" data-jscale="absolute" aria-pressed="false" style="flex:1;">Absolute</button>
            </div>
          </div>
          <div class="journey-scale-row">
            <div class="journey-scale-head">
              <label for="journey-contrast-slider">Contrastive Relief (Visual)</label>
              <span class="journey-mono" id="journey-contrast-val" style="color:var(--j-indigo);font-weight:600;">1.6×</span>
            </div>
            <input id="journey-contrast-slider" class="journey-slider" type="range" min="0.5" max="3.5" step="0.1" value="1.6" />
          </div>
          <div class="journey-scale-row">
            <div class="journey-scale-head">
              <label for="journey-pull-slider">Pull Vector Scale</label>
              <span class="journey-mono" id="journey-pull-val" style="color:var(--j-sage);font-weight:600;">1.5×</span>
            </div>
            <input id="journey-pull-slider" class="journey-slider" type="range" min="0.5" max="3.0" step="0.1" value="1.5" />
          </div>
          <div class="journey-scale-row">
            <div class="journey-scale-head">
              <label for="journey-depth-slider">Relief Depth</label>
              <span class="journey-mono" id="journey-depth-val" style="color:var(--j-sienna);font-weight:600;">1.0×</span>
            </div>
            <input id="journey-depth-slider" class="journey-slider" type="range" min="0.4" max="1.8" step="0.05" value="1.0" />
          </div>
          <div class="journey-scale-row" id="journey-alpha-row">
            <div class="journey-scale-head">
              <label for="journey-alpha-slider">Log Compression (α)</label>
              <span class="journey-mono" id="journey-alpha-val" style="color:var(--j-indigo);font-weight:600;">4.0</span>
            </div>
            <input id="journey-alpha-slider" class="journey-slider" type="range" min="1.0" max="12.0" step="0.5" value="4.0" />
          </div>
          <div class="journey-scale-eq" id="journey-scale-eq">V(x,z;t) = -ln(1 + 4.0·ρ/ρ_max) / ln(5.0)</div>
          <div class="journey-scale-eq" style="color:var(--j-ink-soft);font-size:0.65rem;">Visual contrast &amp; pull sliders exaggerate 3D legibility only; all reported metrics stay mathematically unscaled.</div>
        </section>

        <section class="journey-scale-panel" id="journey-detector-panel" aria-label="Adaptive conformal detector settings" hidden>
          <div class="journey-scale-head">
            <strong class="journey-serif" style="font-size:0.98rem;font-weight:500;color:var(--j-ink);">Adaptive Detector</strong>
            <button type="button" class="journey-btn is-mono" id="journey-detector-close" aria-label="Close adaptive detector settings" style="min-block-size:24px;padding:0.15rem 0.45rem;">✕</button>
          </div>
          <div class="journey-scale-row">
            <div class="journey-scale-head">
              <span>Sensitivity Preset</span>
              <span class="journey-mono" id="journey-det-source" style="font-size:0.65rem;color:var(--j-ink-muted);">Bundle</span>
            </div>
            <div class="journey-seg-group" role="group" aria-label="Adaptive detector sensitivity preset" style="width:100%;">
              <button type="button" class="journey-seg-btn" data-jdet-preset="strict" aria-pressed="false" style="flex:1;">Strict</button>
              <button type="button" class="journey-seg-btn" data-jdet-preset="balanced" aria-pressed="true" style="flex:1;">Balanced</button>
              <button type="button" class="journey-seg-btn" data-jdet-preset="sensitive" aria-pressed="false" style="flex:1;">Sensitive</button>
            </div>
          </div>
          <div class="journey-scale-row">
            <div class="journey-scale-head">
              <label for="journey-det-alpha-slider">Conformal Ceiling (α)</label>
              <span class="journey-mono" id="journey-det-alpha-val" style="color:var(--j-indigo);font-weight:600;">0.15</span>
            </div>
            <input id="journey-det-alpha-slider" class="journey-slider" type="range" min="0.05" max="0.30" step="0.01" value="0.15" />
          </div>
          <div class="journey-scale-row">
            <label for="journey-det-prior" style="font-size:0.74rem;color:var(--j-ink-soft);">Domain Baseline Prior</label>
            <select id="journey-det-prior" class="journey-select">
              <option value="matched">Matched (Bundle Domain)</option>
              <option value="human_deliberation">Human Deliberation</option>
              <option value="adversarial_game">Adversarial Game</option>
              <option value="open_llm_debate">Open LLM Debate</option>
              <option value="auto">Auto (Pooled)</option>
            </select>
          </div>
          <div class="journey-det-status" id="journey-det-status"></div>
          <details class="journey-det-details">
            <summary>Conformal calibration &amp; risk channels</summary>
            <div style="margin-top:0.35rem;line-height:1.45;">
              Calibrated against the 16-trace healthy cross-domain pool (LOGO-CV AUROC 0.871, Human Debate FPR 0%). Flags only when both conformal p ≤ α and domain-standardized EWMA score clear threshold.
            </div>
          </details>
        </section>

        <section class="journey-scale-panel" id="journey-cli-panel" aria-label="CLI command and export parity" hidden>
          <div class="journey-scale-head">
            <strong class="journey-serif" style="font-size:0.98rem;font-weight:500;color:var(--j-ink);">CLI &amp; Exports</strong>
            <button type="button" class="journey-btn is-mono" id="journey-cli-close" aria-label="Close CLI panel" style="min-block-size:24px;padding:0.15rem 0.45rem;">✕</button>
          </div>
          <div class="journey-scale-eq" id="journey-cli-cmd" style="word-break:break-all;user-select:all;"></div>
          <div style="display:flex;flex-wrap:wrap;gap:0.35rem;">
            <button type="button" class="journey-btn is-mono is-sienna" id="journey-copy-cli">Copy CLI</button>
            <button type="button" class="journey-btn is-mono" id="journey-dl-csv">CSV</button>
            <button type="button" class="journey-btn is-mono" id="journey-dl-bundle">Bundle JSON</button>
            <a class="journey-btn is-mono is-indigo" id="journey-back-atlas" href="/" style="text-decoration:none;" hidden>← Atlas</a>
          </div>
        </section>

        <aside class="journey-dossier" id="journey-dossier" aria-label="Voice and Attractor Dossier" hidden>
          <div class="journey-dossier-head">
            <h2 class="journey-dossier-title" id="journey-dossier-title">Voice &amp; Attractor Dossier</h2>
            <div style="display:flex;gap:0.35rem;align-items:center;">
              <button type="button" class="journey-btn is-mono" id="journey-clear-focus" hidden>Reset</button>
              <button type="button" class="journey-btn is-mono" id="journey-dossier-close" aria-label="Close dossier">✕</button>
            </div>
          </div>
          <div class="journey-dossier-body" id="journey-dossier-body"></div>
        </aside>

        <section class="journey-rail" aria-label="Playback and Attractor Strength controls">
          <div class="journey-playback-group">
            <button type="button" class="journey-btn is-mono" id="journey-prev-btn" aria-label="Previous round">◀</button>
            <button type="button" class="journey-btn is-mono is-sienna" id="journey-play-btn">▶ Play</button>
            <button type="button" class="journey-btn is-mono" id="journey-next-btn" aria-label="Next round">▶</button>
            <div class="journey-seg-group" role="group" aria-label="Playback speed">
              <button type="button" class="journey-seg-btn" data-jspeed="0.5" aria-pressed="false">0.5×</button>
              <button type="button" class="journey-seg-btn" data-jspeed="1" aria-pressed="true">1×</button>
              <button type="button" class="journey-seg-btn" data-jspeed="2" aria-pressed="false">2×</button>
            </div>
          </div>

          <div class="journey-scrubber-wrap">
            <div class="journey-scrubber-head">
              <label for="journey-scrubber">Timeline Journey</label>
              <span id="journey-scrubber-readout" class="journey-mono">R${T}/${T}</span>
            </div>
            <input
              id="journey-scrubber"
              class="journey-slider"
              type="range"
              min="0"
              max="${Math.max(0, T - 1)}"
              step="0.01"
              value="${Math.max(0, T - 1)}"
              aria-valuetext="Round ${T} of ${T}"
            />
            <div class="journey-pivot-ticks" id="journey-pivot-ticks" aria-label="Reframing pivot markers"></div>
          </div>

          <div class="journey-attractors-strip" id="journey-attractors-strip" aria-label="Live attractor basin strength"></div>

          <div class="journey-live-wrap">
            <button type="button" class="journey-btn is-mono" id="journey-drip-btn" aria-pressed="false">Live Drip</button>
            <button type="button" class="journey-btn is-mono" id="journey-ws-toggle" aria-expanded="false" aria-controls="journey-ws-popover">WS</button>
            <div class="journey-ws-popover" id="journey-ws-popover" hidden>
              <label for="journey-ws-session" class="journey-card-label">Live Stream Session ID (/api/v1/streams/{id})</label>
              <input id="journey-ws-session" class="journey-ws-input" type="text" placeholder="session_id or ws://..." />
              <div style="display:flex;gap:0.4rem;">
                <button type="button" class="journey-btn is-mono" id="journey-ws-connect">Connect</button>
                <button type="button" class="journey-btn is-mono" id="journey-ws-disconnect">Disconnect</button>
              </div>
              <div class="journey-ws-status" id="journey-ws-status">Disconnected</div>
            </div>
          </div>
        </section>
      </main>
    `;

    const canvasHost = hostEl.querySelector("#journey-canvas-host");
    const canvas = hostEl.querySelector("#journey-canvas");
    const labelsLayer = hostEl.querySelector("#journey-labels-layer");
    const hudRound = hostEl.querySelector("#journey-hud-round");
    const hudRegime = hostEl.querySelector("#journey-hud-regime");
    const hudPivot = hostEl.querySelector("#journey-hud-pivot");
    const hudCaution = hostEl.querySelector("#journey-hud-caution");
    const hudLive = hostEl.querySelector("#journey-hud-live");
    const hudSub = hostEl.querySelector("#journey-hud-sub");
    const hudMetrics = hostEl.querySelector("#journey-hud-metrics");
    const cautionBanner = hostEl.querySelector("#journey-caution-banner");
    const fallbackBadge = hostEl.querySelector("#journey-fallback-badge");
    const tooltipEl = hostEl.querySelector("#journey-tooltip");
    const dossierEl = hostEl.querySelector("#journey-dossier");
    const dossierTitle = hostEl.querySelector("#journey-dossier-title");
    const dossierBody = hostEl.querySelector("#journey-dossier-body");
    const dossierBtn = hostEl.querySelector("#journey-dossier-btn");
    const dossierCloseBtn = hostEl.querySelector("#journey-dossier-close");
    const clearFocusBtn = hostEl.querySelector("#journey-clear-focus");
    const prevBtn = hostEl.querySelector("#journey-prev-btn");
    const playBtn = hostEl.querySelector("#journey-play-btn");
    const nextBtn = hostEl.querySelector("#journey-next-btn");
    const scrubber = hostEl.querySelector("#journey-scrubber");
    const scrubberReadout = hostEl.querySelector("#journey-scrubber-readout");
    const pivotTicksEl = hostEl.querySelector("#journey-pivot-ticks");
    const attractorsStrip = hostEl.querySelector("#journey-attractors-strip");
    const dripBtn = hostEl.querySelector("#journey-drip-btn");
    const wsToggleBtn = hostEl.querySelector("#journey-ws-toggle");
    const wsPopover = hostEl.querySelector("#journey-ws-popover");
    const wsSessionInput = hostEl.querySelector("#journey-ws-session");
    const wsConnectBtn = hostEl.querySelector("#journey-ws-connect");
    const wsDisconnectBtn = hostEl.querySelector("#journey-ws-disconnect");
    const wsStatusEl = hostEl.querySelector("#journey-ws-status");
    const scaleBtn = hostEl.querySelector("#journey-scale-btn");
    const scalePanel = hostEl.querySelector("#journey-scale-panel");
    const scaleCloseBtn = hostEl.querySelector("#journey-scale-close");
    const detectorBtn = hostEl.querySelector("#journey-detector-btn");
    const detectorPanel = hostEl.querySelector("#journey-detector-panel");
    const detectorCloseBtn = hostEl.querySelector("#journey-detector-close");
    const detAlphaSlider = hostEl.querySelector("#journey-det-alpha-slider");
    const detAlphaValEl = hostEl.querySelector("#journey-det-alpha-val");
    const detPriorSelect = hostEl.querySelector("#journey-det-prior");
    const detSourceEl = hostEl.querySelector("#journey-det-source");
    const detStatusEl = hostEl.querySelector("#journey-det-status");
    const scaleModeDesc = hostEl.querySelector("#journey-scale-mode-desc");
    const scaleEqEl = hostEl.querySelector("#journey-scale-eq");
    const depthSlider = hostEl.querySelector("#journey-depth-slider");
    const depthValEl = hostEl.querySelector("#journey-depth-val");
    const contrastInlineSlider = hostEl.querySelector("#journey-contrast-inline");
    const contrastInlineValEl = hostEl.querySelector("#journey-contrast-inline-val");
    const contrastSlider = hostEl.querySelector("#journey-contrast-slider");
    const contrastValEl = hostEl.querySelector("#journey-contrast-val");
    const pullSlider = hostEl.querySelector("#journey-pull-slider");
    const pullValEl = hostEl.querySelector("#journey-pull-val");
    const flowLegendEl = hostEl.querySelector("#journey-flow-legend");
    const flowPureTagEl = hostEl.querySelector("#journey-flow-pure-tag");
    const alphaRow = hostEl.querySelector("#journey-alpha-row");
    const alphaSlider = hostEl.querySelector("#journey-alpha-slider");
    const alphaValEl = hostEl.querySelector("#journey-alpha-val");
    const themeBtn = hostEl.querySelector("#journey-theme-btn");
    const optVeinsBtn = hostEl.querySelector("#journey-opt-veins");
    const optHyphaeBtn = hostEl.querySelector("#journey-opt-hyphae");
    const optContoursBtn = hostEl.querySelector("#journey-opt-contours");
    const optFlowBtn = hostEl.querySelector("#journey-opt-flow");

    function buildPivotTicks() {
      if (T <= 1) {
        pivotTicksEl.innerHTML = "";
        return;
      }
      const htmlParts = [];
      for (let i = 0; i < T; i++) {
        const rObj = ROUNDS[i];
        if (!rObj || !rObj.is_pivot) continue;
        const pct = (i / (T - 1)) * 100;
        const rId = rObj.round_id != null ? rObj.round_id : i + 1;
        htmlParts.push(
          `<button type="button" class="journey-pivot-tick" style="left:${pct.toFixed(2)}%;" data-seek-round="${i}" aria-label="Jump to pivot Round ${rId}" title="Pivot ★ Round ${rId}">★</button>`
        );
      }
      pivotTicksEl.innerHTML = htmlParts.join("");
    }
    buildPivotTicks();

    function syncSliderCssVars() {
      scrubber.style.setProperty("--attr-min", scrubber.min || "0");
      scrubber.style.setProperty("--attr-max", scrubber.max || "1");
      scrubber.style.setProperty("--control-value", scrubber.value || "0");
    }

    function getPairAngle(idA, idB) {
      const iA = store.speakerIndexById.get(idA);
      const iB = store.speakerIndexById.get(idB);
      if (iA !== undefined && iB !== undefined && DSPACE.pairwise_angle_deg && Array.isArray(DSPACE.pairwise_angle_deg[iA])) {
        const val = DSPACE.pairwise_angle_deg[iA][iB];
        if (typeof val === "number" && Number.isFinite(val)) return val;
      }
      const spA = speakerById.get(idA);
      if (spA && spA.antipode_id === idB && typeof spA.antipode_angle_deg === "number") {
        return spA.antipode_angle_deg;
      }
      return null;
    }

    function getRoundUtterances(rIdx) {
      const blocks = blocksByRoundIdx.get(rIdx) || [];
      if (blocks.length > 0) return blocks;
      const rObj = ROUNDS[rIdx];
      if (!rObj || !Array.isArray(rObj.speaker_states)) return [];
      const fallback = [];
      for (let i = 0; i < rObj.speaker_states.length; i++) {
        const s = rObj.speaker_states[i];
        if (!s || (!isSpoken(s) && !s.quote)) continue;
        const sp = speakerById.get(s.speaker_id);
        fallback.push({
          speaker_id: s.speaker_id,
          speaker_name: sp ? sp.name : `Speaker ${s.speaker_id}`,
          text: s.quote || "(Spoke in this round)",
        });
      }
      return fallback;
    }

    // Exact causal Boltzmann / Langevin free-energy potential V(x, z; t) with live configurable law & relief sliders
    const CAUSAL_GRID_N = 48;
    const BASE_WELL_DEPTH = 1.15;
    const ABS_REF_DENSITY = 12.0;
    let potentialMode = "log"; // "log" | "linear" | "absolute"
    let depthScaleMult = 1.0;
    let contrastGain = 1.6;
    let pullVectorScale = 1.5;
    let boltzmannAlpha = 4.0;
    let scalePanelOpen = false;
    let potentialConfigRev = 0;
    let minBasinSep = Infinity;
    for (let a = 0; a < B; a++) {
      for (let b = a + 1; b < B; b++) {
        const d = Math.hypot(basinCoords[a].x - basinCoords[b].x, basinCoords[a].z - basinCoords[b].z);
        if (d > 0.15 && d < minBasinSep) minBasinSep = d;
      }
    }
    const CAUSAL_SIGMA = Number.isFinite(minBasinSep)
      ? clamp(minBasinSep * 0.4, 0.56, 0.96)
      : 0.78;
    const INV_2SIGMA2 = 1.0 / (2.0 * CAUSAL_SIGMA * CAUSAL_SIGMA);

    const gridAxisCoords = new Float32Array(CAUSAL_GRID_N);
    for (let k = 0; k < CAUSAL_GRID_N; k++) {
      gridAxisCoords[k] = -halfExt + (k / (CAUSAL_GRID_N - 1)) * (halfExt * 2.0);
    }

    const roundDensityGrids = [];
    const cumDensityGrids = [];
    const nearestBasinGrid = new Int16Array(CAUSAL_GRID_N * CAUSAL_GRID_N);
    for (let j = 0; j < CAUSAL_GRID_N; j++) {
      const gz = gridAxisCoords[j];
      for (let i = 0; i < CAUSAL_GRID_N; i++) {
        const gx = gridAxisCoords[i];
        let bestB = 0;
        let bestD2 = Infinity;
        for (let b = 0; b < B; b++) {
          const dx = gx - basinCoords[b].x;
          const dz = gz - basinCoords[b].z;
          const d2 = dx * dx + dz * dz;
          if (d2 < bestD2) {
            bestD2 = d2;
            bestB = b;
          }
        }
        nearestBasinGrid[j * CAUSAL_GRID_N + i] = B > 0 ? bestB : -1;
      }
    }

    let globalMaxCausalDensity = 1e-6;
    for (let t = 0; t < T; t++) {
      const rg = new Float32Array(CAUSAL_GRID_N * CAUSAL_GRID_N);
      const pts = [];
      for (let i = 0; i < N; i++) {
        const spSt = store.getSpeakerStateAt(t, speakerIds[i]);
        if (!spSt || !isPresent(spSt)) continue;
        const w = isSpoken(spSt) ? 1.0 : 0.12;
        const p = getPos(spSt);
        pts.push([num(p[0], 0), num(p[2], 0), w]);
      }
      for (let j = 0; j < CAUSAL_GRID_N; j++) {
        const gz = gridAxisCoords[j];
        const rowOff = j * CAUSAL_GRID_N;
        for (let i = 0; i < CAUSAL_GRID_N; i++) {
          const gx = gridAxisCoords[i];
          let sum = 0;
          for (let k = 0; k < pts.length; k++) {
            const dx = gx - pts[k][0];
            const dz = gz - pts[k][1];
            sum += pts[k][2] * Math.exp(-(dx * dx + dz * dz) * INV_2SIGMA2);
          }
          rg[rowOff + i] = sum;
        }
      }
      roundDensityGrids.push(rg);

      const cg = new Float32Array(CAUSAL_GRID_N * CAUSAL_GRID_N);
      const prev = t > 0 ? cumDensityGrids[t - 1] : null;
      for (let idx = 0; idx < cg.length; idx++) {
        const val = (prev ? prev[idx] : 0) + rg[idx];
        cg[idx] = val;
        if (t === T - 1 && val > globalMaxCausalDensity) {
          globalMaxCausalDensity = val;
        }
      }
      cumDensityGrids.push(cg);
    }

    const currentDepthGrid = new Float32Array(CAUSAL_GRID_N * CAUSAL_GRID_N);
    let lastDepthGridT = -1;
    let lastDepthConfigRev = -1;

    function syncRangeInputTrack(el, val, textLabel) {
      if (!el) return;
      el.value = String(val);
      el.style.setProperty("--attr-min", el.min || "0");
      el.style.setProperty("--attr-max", el.max || "1");
      el.style.setProperty("--control-value", String(val));
      if (textLabel) el.setAttribute("aria-valuetext", textLabel);
    }

    function syncScaleUi() {
      const modeLabel = potentialMode === "linear" ? "Linear" : potentialMode === "absolute" ? "Abs" : "Log";
      if (scaleBtn) scaleBtn.textContent = `Scale: ${modeLabel}`;
      hostEl.querySelectorAll("[data-jscale]").forEach((btn) => {
        btn.setAttribute("aria-pressed", btn.dataset.jscale === potentialMode ? "true" : "false");
      });
      const depthTxt = `${depthScaleMult.toFixed(2).replace(/0$/, "")}×`;
      const contrastTxt = `${contrastGain.toFixed(1)}×`;
      const pullTxt = `${pullVectorScale.toFixed(1)}×`;
      if (depthValEl) depthValEl.textContent = depthTxt;
      syncRangeInputTrack(depthSlider, depthScaleMult, `${depthTxt} relief depth`);
      if (contrastInlineValEl) contrastInlineValEl.textContent = contrastTxt;
      syncRangeInputTrack(contrastInlineSlider, contrastGain, `${contrastTxt} visual contrast, math unscaled`);
      if (contrastValEl) contrastValEl.textContent = contrastTxt;
      syncRangeInputTrack(contrastSlider, contrastGain, `${contrastTxt} visual contrast, math unscaled`);
      if (pullValEl) pullValEl.textContent = pullTxt;
      syncRangeInputTrack(pullSlider, pullVectorScale, `${pullTxt} pull vector scale`);
      if (alphaRow) alphaRow.hidden = potentialMode !== "log";
      if (alphaValEl) alphaValEl.textContent = boltzmannAlpha.toFixed(1);
      syncRangeInputTrack(alphaSlider, boltzmannAlpha, `${boltzmannAlpha.toFixed(1)} log compression`);
      if (flowPureTagEl) flowPureTagEl.textContent = `Contrast ${contrastTxt} · Pull ${pullTxt} · Math Unscaled`;
      if (flowLegendEl) flowLegendEl.hidden = !(showFlow || fieldMode !== "density");
      if (scaleModeDesc) {
        scaleModeDesc.textContent =
          potentialMode === "linear"
            ? "Proportional to trace peak"
            : potentialMode === "absolute"
              ? `Fixed scale (${ABS_REF_DENSITY.toFixed(0)} turns ref)`
              : "Boltzmann free energy";
      }
      if (scaleEqEl) {
        if (potentialMode === "linear") {
          scaleEqEl.textContent = "V(x,z;t) = -ρ(x,z;t) / ρ_max  (linear relative)";
        } else if (potentialMode === "absolute") {
          scaleEqEl.textContent = `V(x,z;t) = -min(1, ρ(x,z;t) / ${ABS_REF_DENSITY.toFixed(1)})  (cross-trace)`;
        } else {
          const aStr = boltzmannAlpha.toFixed(1);
          const denom = (1.0 + boltzmannAlpha).toFixed(1);
          scaleEqEl.textContent = `V(x,z;t) = -ln(1 + ${aStr}·ρ/ρ_max) / ln(${denom})`;
        }
      }
    }

    function setPotentialConfig(cfg) {
      const c = cfg || {};
      if (c.mode === "log" || c.mode === "linear" || c.mode === "absolute") {
        potentialMode = c.mode;
      }
      if (c.depthScale != null && Number.isFinite(Number(c.depthScale))) {
        depthScaleMult = clamp(Number(c.depthScale), 0.4, 1.8);
      }
      if (c.contrast != null && Number.isFinite(Number(c.contrast))) {
        contrastGain = clamp(Number(c.contrast), 0.5, 3.5);
      }
      if (c.pullScale != null && Number.isFinite(Number(c.pullScale))) {
        pullVectorScale = clamp(Number(c.pullScale), 0.5, 3.0);
      }
      if (c.alpha != null && Number.isFinite(Number(c.alpha))) {
        boltzmannAlpha = clamp(Number(c.alpha), 1.0, 12.0);
      }
      potentialConfigRev += 1;
      lastDepthConfigRev = -1;
      lastContourBuildKey = "";
      lastFlowBuildKey = "";
      lastVeinBuildKey = "";
      syncScaleUi();
      if (isVisible) {
        updateSceneFrame(lastClockSec);
        renderHudAndRail();
      }
    }

    const currentMismatchGrid = new Float32Array(CAUSAL_GRID_N * CAUSAL_GRID_N);

    function getActiveHelmholtz(rIdx) {
      if (liveStreamHelmholtz) return liveStreamHelmholtz;
      const clampedIdx = clamp(Math.round(rIdx), 0, Math.max(0, T - 1));
      for (let k = clampedIdx; k >= 0; k--) {
        const h = ROUNDS[k] && ROUNDS[k].helmholtz;
        if (h && Array.isArray(h.phi_depth_norm) && h.phi_depth_norm.length > 0) {
          return h;
        }
      }
      const basH = bundle && bundle.lenses && bundle.lenses.basins && bundle.lenses.basins.helmholtz;
      if (basH && Array.isArray(basH.phi_depth_norm) && basH.phi_depth_norm.length > 0) {
        return basH;
      }
      return null;
    }

    function getHelmholtzSourceBounds(srcX, srcY) {
      const hasX = Array.isArray(srcX) && srcX.length >= 2;
      const hasY = Array.isArray(srcY) && srcY.length >= 2;
      const xMin = hasX ? Number(srcX[0]) : -halfExt;
      const xMax = hasX ? Number(srcX[srcX.length - 1]) : halfExt;
      const yMin = hasY ? Number(srcY[0]) : -halfExt;
      const yMax = hasY ? Number(srcY[srcY.length - 1]) : halfExt;
      const maxAbs = Math.max(Math.abs(xMin), Math.abs(xMax), Math.abs(yMin), Math.abs(yMax));
      const isPcaSpace = maxAbs > 1e-6 && maxAbs < halfExt * 0.65;
      return { xMin, xMax, yMin, yMax, dxSpan: Math.max(1e-6, xMax - xMin), dySpan: Math.max(1e-6, yMax - yMin), isPcaSpace };
    }

    function mapHelmholtzPointToWorld(px, pz, bounds) {
      if (!bounds || !bounds.isPcaSpace) {
        return [clamp(px, -halfExt, halfExt), clamp(pz, -halfExt, halfExt)];
      }
      const u = clamp((px - bounds.xMin) / bounds.dxSpan, 0, 1);
      const v = clamp((pz - bounds.yMin) / bounds.dySpan, 0, 1);
      return [-halfExt + u * (halfExt * 2.0), -halfExt + v * (halfExt * 2.0)];
    }

    function resample2dGridToCausal(mat2d, srcX, srcY, outArr, defaultVal) {
      if (!Array.isArray(mat2d) || mat2d.length < 2 || !Array.isArray(mat2d[0]) || mat2d[0].length < 2) {
        outArr.fill(defaultVal);
        return false;
      }
      const ny = mat2d.length;
      const nx = mat2d[0].length;
      const b = getHelmholtzSourceBounds(srcX, srcY);
      const worldSpan = Math.max(1e-6, halfExt * 2.0);
      for (let j = 0; j < CAUSAL_GRID_N; j++) {
        const gz = gridAxisCoords[j];
        const vNorm = b.isPcaSpace
          ? clamp((gz + halfExt) / worldSpan, 0, 1)
          : clamp((gz - b.yMin) / b.dySpan, 0, 1);
        const v = vNorm * (ny - 1);
        const j0 = Math.min(ny - 2, Math.floor(v));
        const fv = v - j0;
        const rowOff = j * CAUSAL_GRID_N;
        for (let i = 0; i < CAUSAL_GRID_N; i++) {
          const gx = gridAxisCoords[i];
          const uNorm = b.isPcaSpace
            ? clamp((gx + halfExt) / worldSpan, 0, 1)
            : clamp((gx - b.xMin) / b.dxSpan, 0, 1);
          const u = uNorm * (nx - 1);
          const i0 = Math.min(nx - 2, Math.floor(u));
          const fu = u - i0;
          const v00 = Number(mat2d[j0][i0] || 0);
          const v10 = Number(mat2d[j0][i0 + 1] || 0);
          const v01 = Number(mat2d[j0 + 1][i0] || 0);
          const v11 = Number(mat2d[j0 + 1][i0 + 1] || 0);
          outArr[rowOff + i] =
            (v00 * (1 - fu) + v10 * fu) * (1 - fv) +
            (v01 * (1 - fu) + v11 * fu) * fv;
        }
      }
      return true;
    }

    function setFieldMode(nextMode) {
      if (nextMode !== "density" && nextMode !== "koopman" && nextMode !== "mismatch") return;
      fieldMode = nextMode;
      if ((fieldMode === "koopman" || fieldMode === "mismatch") && !showFlow) {
        showFlow = true;
        if (optFlowBtn) optFlowBtn.setAttribute("aria-pressed", "true");
      }
      potentialConfigRev += 1;
      lastDepthConfigRev = -1;
      lastContourBuildKey = "";
      lastFlowBuildKey = "";
      lastVeinBuildKey = "";
      hostEl.querySelectorAll("[data-jfield]").forEach((btn) => {
        btn.setAttribute("aria-pressed", btn.dataset.jfield === fieldMode ? "true" : "false");
      });
      syncScaleUi();
      if (isVisible) {
        updateSceneFrame(lastClockSec);
        renderHudAndRail();
      }
    }

    function setShowFlow(flag) {
      showFlow = Boolean(flag);
      if (optFlowBtn) optFlowBtn.setAttribute("aria-pressed", showFlow ? "true" : "false");
      lastFlowBuildKey = "";
      syncScaleUi();
      if (isVisible) {
        rebuildFlowStreamlines();
      }
    }

    const ADAPTIVE_CAL_BANK = {
      mode1: [0.0, 0.0, 0.0, 0.0, 0.0, 0.054, 0.256, 0.304, 0.446, 0.585, 0.638, 0.819, 1.066, 1.088, 1.425, 1.79],
      mode2: [0.0, 0.0, 0.0, 0.002, 0.013, 0.018, 0.13, 0.134, 0.22, 0.22, 0.242, 0.269, 0.315, 0.321, 0.435, 0.691],
      echo: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    };

    function conformalPOffline(channel, score) {
      const cal = ADAPTIVE_CAL_BANK[channel] || [];
      if (!cal.length) return 1.0;
      let exceed = 0;
      for (let i = 0; i < cal.length; i++) {
        if (cal[i] >= score) exceed += 1;
      }
      return (1 + exceed) / (cal.length + 1);
    }

    function getActiveAdaptiveVerdict(rIdx) {
      if (liveStreamAdaptive) return liveStreamAdaptive;
      const rObj = ROUNDS[rIdx] || {};
      const rId = rObj.round_id != null ? Number(rObj.round_id) : rIdx + 1;
      if (Array.isArray(adaptiveTimelineOverride) && adaptiveTimelineOverride.length > 0) {
        const hit = adaptiveTimelineOverride.find((v) => Number(v.round_id) === rId);
        if (hit) return hit;
        if (rIdx > 0) return adaptiveTimelineOverride[Math.min(rIdx - 1, adaptiveTimelineOverride.length - 1)];
      }
      const baseV = rObj.adaptive_verdict || null;
      if (!baseV) return null;
      if (baseV.regime === "Warmup") return baseV;
      const m1 = num(baseV.mode1_score, 0);
      const m2 = num(baseV.mode2_score, 0);
      const ec = num(baseV.echo_score, 0);
      const p1 = conformalPOffline("mode1", m1);
      const p2 = conformalPOffline("mode2", m2);
      const pe = conformalPOffline("echo", ec);
      const cands = [
        ["MODE1_HIJACK_RISK", m1, p1],
        ["MODE2_FRAGMENTATION_RISK", m2, p2],
        ["ECHO_COLLAPSE_RISK", ec, pe],
      ];
      cands.sort((a, b) => (1 - b[2]) - (1 - a[2]) || b[1] - a[1]);
      const bestReg = cands[0][0];
      const bestSc = cands[0][1];
      const bestP = cands[0][2];
      const isCrit =
        (bestP <= adaptiveState.alpha * 0.55 && bestSc >= adaptiveState.zCritical) ||
        (bestReg === "ECHO_COLLAPSE_RISK" && ec >= 1.2);
      const isAdv = (bestP <= adaptiveState.alpha && bestSc >= adaptiveState.zAdvisory) || isCrit;
      if (!isAdv && !isCrit) {
        return Object.assign({}, baseV, {
          regime: baseV.regime === "HEALTHY_CONVERGENCE" ? "HEALTHY_CONVERGENCE" : "HEALTHY_SKEPTICISM",
          severity: "none",
          conformal_p: Number(bestP.toFixed(4)),
          action: "No intervention needed.",
        });
      }
      return Object.assign({}, baseV, {
        regime: bestReg,
        severity: isCrit ? "critical" : "advisory",
        conformal_p: Number(bestP.toFixed(4)),
      });
    }

    function getActiveAdaptiveSummary() {
      return adaptiveSummaryOverride || (bundle && bundle.adaptive_summary) || {};
    }

    function syncDetectorUi() {
      const presetInfo = ADAPTIVE_PRESET_MAP[adaptiveState.preset];
      const tag = presetInfo ? presetInfo.label : `α=${adaptiveState.alpha.toFixed(2)}`;
      if (detectorBtn) detectorBtn.textContent = `Detector: ${tag}`;
      hostEl.querySelectorAll("[data-jdet-preset]").forEach((btn) => {
        btn.setAttribute("aria-pressed", btn.dataset.jdetPreset === adaptiveState.preset ? "true" : "false");
      });
      if (detAlphaValEl) detAlphaValEl.textContent = adaptiveState.alpha.toFixed(2);
      syncRangeInputTrack(detAlphaSlider, adaptiveState.alpha, `Conformal ceiling alpha ${adaptiveState.alpha.toFixed(2)}`);
      if (detPriorSelect) detPriorSelect.value = adaptiveState.domainPrior;
      if (detSourceEl) detSourceEl.textContent = adaptiveState.source;

      if (detStatusEl) {
        const st = store.getState();
        const rIdx = clamp(Math.round(st.time.roundFloat), 0, Math.max(0, T - 1));
        const adObj = getActiveAdaptiveVerdict(rIdx);
        if (!adObj) {
          detStatusEl.innerHTML = `<span style="color:var(--j-ink-muted);">No adaptive verdict on this round.</span>`;
        } else {
          const sevCls = adObj.severity === "critical" ? "is-critical" : adObj.severity === "advisory" ? "is-advisory" : "is-healthy";
          const regLbl = String(adObj.regime || "Warmup").replace(/_/g, " ");
          detStatusEl.innerHTML =
            `<div class="journey-det-status-head">` +
            `<span class="journey-det-pill ${sevCls}">${esc(regLbl)}</span>` +
            `<span>p=${num(adObj.conformal_p, 1).toFixed(3)} · α=${adaptiveState.alpha.toFixed(2)}</span>` +
            `</div>` +
            `<div style="color:var(--j-ink-soft);">M1 ${num(adObj.mode1_score, 0).toFixed(2)} · M2 ${num(adObj.mode2_score, 0).toFixed(2)} · Echo ${num(adObj.echo_score, 0).toFixed(2)} · Base Rot ${(num(adObj.baseline_rot, 0) * 100).toFixed(1)}%</div>` +
            `<div style="color:var(--j-ink-muted);">${esc(adObj.reason || "")}</div>`;
        }
      }
    }

    function syncAdaptiveWithApi() {
      const payload = {
        mode: "hybrid_conformal",
        domain_prior: adaptiveState.domainPrior,
        alpha: adaptiveState.alpha,
        z_advisory: adaptiveState.zAdvisory,
        z_critical: adaptiveState.zCritical,
      };
      if (apiAnalysisBase && typeof global.fetch === "function") {
        if (adaptiveFetchTimer) clearTimeout(adaptiveFetchTimer);
        adaptiveFetchTimer = setTimeout(() => {
          if (adaptiveAbortCtrl) adaptiveAbortCtrl.abort();
          adaptiveAbortCtrl = typeof global.AbortController === "function" ? new global.AbortController() : null;
          global
            .fetch(`${apiAnalysisBase}/adaptive`, {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(payload),
              signal: adaptiveAbortCtrl ? adaptiveAbortCtrl.signal : undefined,
            })
            .then((resp) => (resp.ok ? resp.json() : null))
            .then((data) => {
              if (!data || !Array.isArray(data.timeline)) return;
              adaptiveTimelineOverride = data.timeline;
              adaptiveSummaryOverride = data.summary || null;
              adaptiveState.source = "Live API";
              renderHudAndRail();
              if (dossierOpen) renderDossier();
            })
            .catch(() => {});
        }, 140);
      } else {
        adaptiveState.source = "Offline Browser";
      }
      if (liveWsSessionId && global.location && /^https?:$/i.test(global.location.protocol) && typeof global.fetch === "function") {
        global
          .fetch(`/api/v1/streams/${encodeURIComponent(liveWsSessionId)}/adaptive`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
          })
          .catch(() => {});
      }
    }

    function setAdaptiveConfig(next) {
      const cfg = next || {};
      if (cfg.preset && ADAPTIVE_PRESET_MAP[cfg.preset]) {
        const p = ADAPTIVE_PRESET_MAP[cfg.preset];
        adaptiveState.preset = cfg.preset;
        adaptiveState.alpha = p.alpha;
        adaptiveState.zAdvisory = p.z_advisory;
        adaptiveState.zCritical = p.z_critical;
      }
      if (cfg.alpha != null && Number.isFinite(Number(cfg.alpha))) {
        adaptiveState.alpha = clamp(Number(cfg.alpha), 0.05, 0.30);
        adaptiveState.preset =
          Math.abs(adaptiveState.alpha - 0.08) < 0.015
            ? "strict"
            : Math.abs(adaptiveState.alpha - 0.15) < 0.015
              ? "balanced"
              : Math.abs(adaptiveState.alpha - 0.22) < 0.015
                ? "sensitive"
                : "custom";
      }
      if (cfg.domainPrior) {
        adaptiveState.domainPrior = String(cfg.domainPrior);
      }
      adaptiveTimelineOverride = null;
      adaptiveSummaryOverride = null;
      syncDetectorUi();
      renderHudAndRail();
      if (dossierOpen) renderDossier();
      syncAdaptiveWithApi();
    }

    function computeSubsetPhysicsOffline(selIds) {
      const bas = (bundle && bundle.lenses && bundle.lenses.basins) || {};
      const traj = Array.isArray(bas.trajectories_2d) ? bas.trajectories_2d : [];
      const app = Array.isArray(bas.appeared_mask) ? bas.appeared_mask : [];
      const spkNames = Array.isArray(bas.speakers) ? bas.speakers : [];
      const selNames = [];
      const selIdxs = [];
      for (let i = 0; i < selIds.length; i++) {
        const sp = speakerById.get(selIds[i]);
        if (!sp || !sp.name) continue;
        const idx = spkNames.indexOf(sp.name);
        if (idx !== -1) {
          selNames.push(sp.name);
          selIdxs.push(idx);
        }
      }
      if (!selIdxs.length || !traj.length) return null;
      const T2 = traj.length;
      const N2 = spkNames.length;
      const allPts = [];
      for (let t = 0; t < T2; t++) {
        for (let i = 0; i < N2; i++) {
          if (!app.length || (app[t] && app[t][i])) {
            allPts.push(traj[t][i]);
          }
        }
      }
      if (!allPts.length) return null;
      let cx = 0;
      let cy = 0;
      let minX = Infinity;
      let maxX = -Infinity;
      let minY = Infinity;
      let maxY = -Infinity;
      for (let k = 0; k < allPts.length; k++) {
        const px = num(allPts[k][0], 0);
        const py = num(allPts[k][1], 0);
        cx += px;
        cy += py;
        if (px < minX) minX = px;
        if (px > maxX) maxX = px;
        if (py < minY) minY = py;
        if (py > maxY) maxY = py;
      }
      cx /= allPts.length;
      cy /= allPts.length;
      const span = Math.max(maxX - minX, maxY - minY, 1e-5);

      const dists = [];
      const rvs = [];
      const torques = [];
      const velByIdx = new Map();
      const topicSum = new Array(B).fill(0);
      let sumLooK = 0;
      for (let k = 0; k < selIdxs.length; k++) {
        const idx = selIdxs[k];
        const sid = selIds[k];
        const sp = speakerById.get(sid) || {};
        sumLooK += num(sp.leave_one_out_delta_k_star, 0);
        const bw = Array.isArray(sp.basin_weights_mean) ? sp.basin_weights_mean : [];
        for (let b = 0; b < B && b < bw.length; b++) topicSum[b] += num(bw[b], 0);
        const pts = [];
        const vSeries = [];
        const rvL = [];
        const tL = [];
        for (let t = 0; t < T2; t++) {
          const ok = !app.length || (app[t] && app[t][idx]);
          if (ok) pts.push(traj[t][idx]);
          if (t < T2 - 1) {
            const ok2 = !app.length || (app[t + 1] && app[t + 1][idx]);
            if (ok && ok2) {
              const x0 = num(traj[t][idx][0], 0);
              const y0 = num(traj[t][idx][1], 0);
              const x1 = num(traj[t + 1][idx][0], 0);
              const y1 = num(traj[t + 1][idx][1], 0);
              const vx = x1 - x0;
              const vy = y1 - y0;
              vSeries.push([vx, vy]);
              const rx = x0 - cx;
              const ry = y0 - cy;
              tL.push((rx * vy - ry * vx) / (span * span));
              rvL.push((Math.hypot(x1 - cx, y1 - cy) - Math.hypot(rx, ry)) / span);
            } else {
              vSeries.push([0, 0]);
            }
          }
        }
        velByIdx.set(idx, vSeries);
        if (pts.length) {
          let mx = 0;
          let my = 0;
          for (let q = 0; q < pts.length; q++) {
            mx += num(pts[q][0], 0);
            my += num(pts[q][1], 0);
          }
          dists.push(Math.hypot(mx / pts.length - cx, my / pts.length - cy) / span);
        }
        rvs.push(rvL.length ? rvL.reduce((a, b) => a + b, 0) / rvL.length : 0);
        torques.push(tL.length ? tL.reduce((a, b) => a + b, 0) / tL.length : 0);
      }

      const phaseCos = [];
      const pairDist = [];
      if (selIdxs.length >= 2) {
        for (let a = 0; a < selIdxs.length; a++) {
          for (let b = a + 1; b < selIdxs.length; b++) {
            const ia = selIdxs[a];
            const ib = selIdxs[b];
            const va = velByIdx.get(ia) || [];
            const vb = velByIdx.get(ib) || [];
            for (let t = 0; t < va.length && t < vb.length; t++) {
              const na = Math.hypot(va[t][0], va[t][1]);
              const nb = Math.hypot(vb[t][0], vb[t][1]);
              if (na > 1e-6 && nb > 1e-6) {
                phaseCos.push((va[t][0] * vb[t][0] + va[t][1] * vb[t][1]) / (na * nb));
              }
            }
            let dSum = 0;
            let dCnt = 0;
            for (let t = 0; t < T2; t++) {
              const oka = !app.length || (app[t] && app[t][ia]);
              const okb = !app.length || (app[t] && app[t][ib]);
              if (oka && okb) {
                dSum += Math.hypot(traj[t][ia][0] - traj[t][ib][0], traj[t][ia][1] - traj[t][ib][1]) / span;
                dCnt += 1;
              }
            }
            if (dCnt > 0) pairDist.push(dSum / dCnt);
          }
        }
      }

      const meanDist = dists.length ? dists.reduce((a, b) => a + b, 0) / dists.length : 0;
      const meanRv = rvs.length ? rvs.reduce((a, b) => a + b, 0) / rvs.length : 0;
      const netTorque = torques.reduce((a, b) => a + b, 0);
      const phaseLock = phaseCos.length ? phaseCos.reduce((a, b) => a + b, 0) / phaseCos.length : null;
      const spacing = pairDist.length ? pairDist.reduce((a, b) => a + b, 0) / pairDist.length : null;

      let archetype = "Interior Deliberator";
      if (phaseLock != null && phaseLock <= -0.12 && meanDist >= 0.2) archetype = "Anti-Phase Flanking Coalition";
      else if (meanRv > 0.008) archetype = "Perimeter / Low-Commitment Observer";
      else if (phaseLock != null && phaseLock >= 0.3) archetype = "Phase-Locked Coalition Bloc";

      const tSum = topicSum.reduce((a, b) => a + b, 0);
      const domTopics = [];
      if (tSum > 1e-6) {
        topicSum
          .map((w, bIdx) => ({ bIdx, share: w / tSum }))
          .sort((a, b) => b.share - a.share)
          .slice(0, 3)
          .forEach((x) => {
            if (x.share > 0.05 && basinCoords[x.bIdx]) {
              domTopics.push({ label: basinCoords[x.bIdx].label, share: Number(x.share.toFixed(3)) });
            }
          });
      }
      return {
        selected: selNames,
        subset_size: selNames.length,
        room_size: N2,
        physics_archetype: archetype,
        dominant_topics: domTopics,
        subset_kinematics: {
          mean_dist_from_room: Number(meanDist.toFixed(4)),
          mean_radial_velocity: Number(meanRv.toFixed(4)),
          net_orbital_torque: Number(netTorque.toFixed(4)),
          coalition_phase_locking: phaseLock != null ? Number(phaseLock.toFixed(3)) : null,
          mean_internal_spacing: spacing != null ? Number(spacing.toFixed(4)) : null,
        },
        room_level_impact_lso: {
          computed: false,
          sum_loo_delta_k_star: Number(sumLooK.toFixed(3)),
        },
        _source: "Offline Kinematics",
      };
    }

    function refreshSubsetPhysics() {
      const selIds = Array.from(subsetSelectedIds);
      if (!selIds.length) {
        subsetPhysicsCache = null;
        subsetPhysicsCacheKey = "";
        subsetPhysicsPending = false;
        if (dossierOpen) renderDossier();
        if (isVisible) updateSceneFrame(lastClockSec);
        return;
      }
      const selNames = selIds
        .map((sid) => {
          const sp = speakerById.get(sid);
          return sp && sp.name ? String(sp.name) : null;
        })
        .filter(Boolean);
      const key = selNames.slice().sort().join("|");
      subsetPhysicsCache = computeSubsetPhysicsOffline(selIds);
      subsetPhysicsCacheKey = key;
      if (isVisible) updateSceneFrame(lastClockSec);
      if (dossierOpen) renderDossier();

      if (apiAnalysisBase && selNames.length && typeof global.fetch === "function") {
        if (subsetAbortCtrl) subsetAbortCtrl.abort();
        subsetAbortCtrl = typeof global.AbortController === "function" ? new global.AbortController() : null;
        subsetPhysicsPending = true;
        global
          .fetch(`${apiAnalysisBase}/subset-physics`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ speakers: selNames }),
            signal: subsetAbortCtrl ? subsetAbortCtrl.signal : undefined,
          })
          .then((resp) => (resp.ok ? resp.json() : null))
          .then((data) => {
            subsetPhysicsPending = false;
            if (!data || data.error || subsetPhysicsCacheKey !== key) return;
            data._source = "Live API LSO";
            subsetPhysicsCache = data;
            if (dossierOpen) renderDossier();
          })
          .catch(() => {
            subsetPhysicsPending = false;
          });
      }
    }

    function updateCausalDepthGrid(tFloat) {
      if (T === 0) return;
      const clamped = clamp(tFloat, 0, Math.max(0, T - 1));
      if (Math.abs(clamped - lastDepthGridT) < 1e-4 && lastDepthConfigRev === potentialConfigRev) return;
      lastDepthGridT = clamped;
      lastDepthConfigRev = potentialConfigRev;
      const idx0 = Math.floor(clamped);
      const idx1 = Math.min(T - 1, idx0 + 1);
      const frac = clamped - idx0;
      const baseGrid = cumDensityGrids[idx0];
      const nextRound = idx1 > idx0 ? roundDensityGrids[idx1] : null;
      const invMax = 1.0 / Math.max(1e-6, globalMaxCausalDensity);
      const invAbs = 1.0 / ABS_REF_DENSITY;
      const invLn = 1.0 / Math.log(1.0 + boltzmannAlpha);
      for (let idx = 0; idx < currentDepthGrid.length; idx++) {
        const raw = baseGrid[idx] + (nextRound ? nextRound[idx] * frac : 0);
        if (potentialMode === "linear") {
          currentDepthGrid[idx] = clamp(raw * invMax, 0, 1);
        } else if (potentialMode === "absolute") {
          currentDepthGrid[idx] = clamp(raw * invAbs, 0, 1);
        } else {
          const rhoNorm = clamp(raw * invMax, 0, 1);
          currentDepthGrid[idx] = clamp(Math.log(1.0 + boltzmannAlpha * rhoNorm) * invLn, 0, 1);
        }
      }
      currentMismatchGrid.fill(0);

      if (fieldMode === "koopman" || fieldMode === "mismatch") {
        const h = getActiveHelmholtz(clamped);
        if (h) {
          const phiBuf = new Float32Array(CAUSAL_GRID_N * CAUSAL_GRID_N);
          const ok = resample2dGridToCausal(h.phi_depth_norm, h.grid_x, h.grid_y, phiBuf, 0);
          if (ok) {
            if (fieldMode === "koopman") {
              for (let idx = 0; idx < currentDepthGrid.length; idx++) {
                currentDepthGrid[idx] = clamp(phiBuf[idx], 0, 1);
              }
            } else {
              for (let idx = 0; idx < currentDepthGrid.length; idx++) {
                const diff = clamp(phiBuf[idx] - currentDepthGrid[idx], -1, 1);
                currentMismatchGrid[idx] = diff;
                currentDepthGrid[idx] = clamp(0.5 + 0.5 * diff, 0, 1);
              }
            }
          }
        }
      }
    }

    function sampleCausalDepth(x, z) {
      const u = clamp((x + halfExt) / Math.max(0.01, halfExt * 2.0), 0, 1) * (CAUSAL_GRID_N - 1);
      const v = clamp((z + halfExt) / Math.max(0.01, halfExt * 2.0), 0, 1) * (CAUSAL_GRID_N - 1);
      const i0 = Math.min(CAUSAL_GRID_N - 2, Math.floor(u));
      const j0 = Math.min(CAUSAL_GRID_N - 2, Math.floor(v));
      const fu = u - i0;
      const fv = v - j0;
      const r0 = j0 * CAUSAL_GRID_N;
      const r1 = (j0 + 1) * CAUSAL_GRID_N;
      const d00 = currentDepthGrid[r0 + i0];
      const d10 = currentDepthGrid[r0 + i0 + 1];
      const d01 = currentDepthGrid[r1 + i0];
      const d11 = currentDepthGrid[r1 + i0 + 1];
      const d0 = d00 + (d10 - d00) * fu;
      const d1 = d01 + (d11 - d01) * fu;
      return clamp(d0 + (d1 - d0) * fv, 0, 1);
    }

    function computeLiveBasinStrengths(tFloat) {
      updateCausalDepthGrid(tFloat);
      const out = new Array(B).fill(0);
      for (let b = 0; b < B; b++) {
        const bc = basinCoords[b];
        out[b] = clamp(sampleCausalDepth(bc.x, bc.z), 0, 1);
      }
      return out;
    }

    function applyVisualContrast(depthNorm) {
      const x = clamp(depthNorm, 0, 1);
      if (Math.abs(contrastGain - 1.0) < 1e-3) return x;
      const g = contrastGain;
      const a = Math.pow(Math.max(x, 1e-6), g);
      const b = Math.pow(Math.max(1 - x, 1e-6), g);
      return clamp(a / (a + b), 0, 1);
    }

    function depthToSurfaceY(depthNorm) {
      const dVis = applyVisualContrast(depthNorm);
      const reliefGain = 0.62 + 0.42 * contrastGain;
      const maxD = BASE_WELL_DEPTH * depthScaleMult * reliefGain;
      const plateauY = 0.24 + maxD;
      if (store.getState().terrainMode === "wells") {
        return plateauY - maxD * dVis;
      }
      return 0.14 + maxD * dVis;
    }

    let currentBasinStrengths = computeLiveBasinStrengths(store.getState().time.roundFloat);

    function sampleDynamicSurfaceY(x, z, _rawSurfaceH, _strengths, _clockSec) {
      return depthToSurfaceY(sampleCausalDepth(x, z));
    }

    function sampleSpeakerFrame(sid, tFloat, strengths, clockSec) {
      if (T === 0) return null;
      const clamped = clamp(tFloat, 0, Math.max(0, T - 1));
      const idx0 = Math.floor(clamped);
      const idx1 = Math.min(T - 1, idx0 + 1);
      const frac = clamped - idx0;

      const st0 = store.getSpeakerStateAt(idx0, sid);
      const st1 = store.getSpeakerStateAt(idx1, sid);
      const activeSt = frac > 0.5 ? st1 || st0 : st0 || st1;
      if (!activeSt) return null;

      const present = isPresent(st0) || (frac > 0.02 && isPresent(st1));
      const spoken = frac > 0.5 ? isSpoken(st1 || st0) : isSpoken(st0);

      const p0 = getPos(st0 || st1);
      const p1 = getPos(st1 || st0);
      const sh0 = num(st0 && st0.surface_y, p0[1]);
      const sh1 = num(st1 && st1.surface_y, p1[1]);

      const x = num(p0[0], 0) + (num(p1[0], 0) - num(p0[0], 0)) * frac;
      const z = num(p0[2], 0) + (num(p1[2], 0) - num(p0[2], 0)) * frac;
      const sh = sh0 + (sh1 - sh0) * frac;
      const ySurf = sampleDynamicSurfaceY(x, z, sh, strengths, clockSec);
      const y = ySurf + 0.14;

      const prevIdx = Math.max(0, idx0 - (frac < 0.08 ? 1 : 0));
      const nextIdx = Math.min(T - 1, idx0 + 1);
      const stPrev = store.getSpeakerStateAt(prevIdx, sid) || st0;
      const stNext = store.getSpeakerStateAt(nextIdx, sid) || st1 || st0;
      const pp = getPos(stPrev);
      const pn = getPos(stNext);
      const vx = num(pn[0], x) - num(pp[0], x);
      const vz = num(pn[2], z) - num(pp[2], z);
      const vLen = Math.hypot(vx, vz);

      const w0 = (st0 && Array.isArray(st0.basin_weights)) ? st0.basin_weights : [];
      const w1 = (st1 && Array.isArray(st1.basin_weights)) ? st1.basin_weights : w0;
      const weights = [];
      for (let b = 0; b < B; b++) {
        const wb0 = num(w0[b], 0);
        const wb1 = num(w1[b], wb0);
        weights.push(wb0 + (wb1 - wb0) * frac);
      }

      const rankedBasins = weights
        .map((w, bIdx) => ({ bIdx, w }))
        .sort((a, b) => b.w - a.w);

      const pull0 = num(st0 && st0.pull, 0);
      const pull1 = num(st1 && st1.pull, pull0);
      const pull = pull0 + (pull1 - pull0) * frac;

      let pullDx = 0;
      let pullDz = 0;
      let pullStrength = 0;
      if (rankedBasins[0] && rankedBasins[0].w > 0.04 && basinCoords[rankedBasins[0].bIdx]) {
        const bc = basinCoords[rankedBasins[0].bIdx];
        const dx = bc.x - x;
        const dz = bc.z - z;
        const dist = Math.hypot(dx, dz) || 1;
        pullDx = dx / dist;
        pullDz = dz / dist;
        pullStrength = clamp(rankedBasins[0].w * (0.55 + pull * 0.9), 0, 1.2);
      }

      let secDx = 0;
      let secDz = 0;
      let secStrength = 0;
      if (rankedBasins[1] && rankedBasins[1].w > 0.14 && basinCoords[rankedBasins[1].bIdx]) {
        const bc2 = basinCoords[rankedBasins[1].bIdx];
        const dx = bc2.x - x;
        const dz = bc2.z - z;
        const dist = Math.hypot(dx, dz) || 1;
        secDx = dx / dist;
        secDz = dz / dist;
        secStrength = clamp(rankedBasins[1].w * (0.45 + pull * 0.7), 0, 1.0);
      }

      return {
        sid,
        x,
        y,
        z,
        ySurf,
        present,
        spoken,
        pull,
        weights,
        topBasinIdx: rankedBasins[0] && rankedBasins[0].w > 0.05 ? rankedBasins[0].bIdx : -1,
        velDir: vLen > 1e-4 ? [vx / vLen, 0, vz / vLen] : [1, 0, 0],
        velMag: clamp(vLen * 0.55, 0, 1.4),
        pullDir: [pullDx, -0.14, pullDz],
        pullStrength,
        secPullDir: [secDx, -0.1, secDz],
        secPullStrength: secStrength,
        quote: activeSt.quote || "",
      };
    }

    function setDossierOpen(open) {
      dossierOpen = Boolean(open);
      dossierEl.hidden = !dossierOpen;
      dossierBtn.setAttribute("aria-expanded", dossierOpen ? "true" : "false");
      if (dossierOpen) renderDossier();
    }

    function renderAttractorStrip() {
      const st = store.getState();
      const htmlParts = [];
      for (let b = 0; b < B; b++) {
        const bc = basinCoords[b];
        const strength = clamp(currentBasinStrengths[b] != null ? currentBasinStrengths[b] : 0.15, 0.05, 1.0);
        const pct = Math.round(strength * 100);
        const ink = basinHex(b, theme);
        const isSel = st.basinFocus === bc.id;
        htmlParts.push(`
          <button type="button" class="journey-basin-meter" data-focus-basin="${esc(bc.id)}" aria-pressed="${isSel ? "true" : "false"}" title="Focus basin ${esc(bc.label)} (${pct}% attractor pull)">
            <div class="journey-basin-meter-head">
              <span class="journey-basin-meter-name">${esc(trunc(bc.label, 14))}</span>
              <span style="color:${ink};font-weight:600;">${pct}%</span>
            </div>
            <div class="journey-basin-meter-bar">
              <div class="journey-basin-meter-fill" style="width:${pct}%;background:${ink};"></div>
            </div>
          </button>
        `);
      }
      attractorsStrip.innerHTML = htmlParts.join("");
    }

    function renderHudAndRail() {
      const st = store.getState();
      const rFloat = clamp(st.time.roundFloat, 0, Math.max(0, T - 1));
      const rIdx = clamp(Math.round(rFloat), 0, Math.max(0, T - 1));
      const rObj = ROUNDS[rIdx] || {};
      const rId = rObj.round_id != null ? rObj.round_id : rIdx + 1;

      hudRound.textContent = T > 0 ? `Round ${rId}` : "No Rounds";
      hudRegime.textContent = rObj.regime_label || summary.final_regime_label || rObj.regime || "Active";
      hudPivot.hidden = !rObj.is_pivot;
      hudLive.hidden = !(liveDripActive || (liveWs && liveWs.readyState === 1));

      const focusIds = st.focus || [];
      if (liveDeltaNote) {
        hudSub.textContent = liveDeltaNote;
      } else if (focusIds.length === 2) {
        const sA = speakerById.get(focusIds[0]);
        const sB = speakerById.get(focusIds[1]);
        const ang = getPairAngle(focusIds[0], focusIds[1]);
        hudSub.textContent = `Contrast: ${(sA && sA.short_name) || focusIds[0]} ↔ ${(sB && sB.short_name) || focusIds[1]}${ang != null ? ` · ${Math.round(ang)}° separation` : ""}`;
      } else if (focusIds.length === 1) {
        const sA = speakerById.get(focusIds[0]);
        const spSt = store.getSpeakerStateAt(rIdx, focusIds[0]);
        hudSub.textContent = `${(sA && sA.name) || focusIds[0]} · ${isSpoken(spSt) ? "Active membrane" : "Silent carry-forward ghost"} · pull ${fmt(spSt ? spSt.pull : 0, 2)}`;
      } else if (st.basinFocus !== null) {
        const bc = basinCoords.find((b) => b.id === st.basinFocus);
        hudSub.textContent = bc ? `Attractor Well: ${bc.label} · live mass ${Math.round((currentBasinStrengths[bc.idx] || 0) * 100)}%` : "Attractor Well focused";
      } else {
        hudSub.textContent = rObj.nearest_basin_label
          ? `Centroid gliding near “${rObj.nearest_basin_label}” · ${rObj.topological_state || "Active"}`
          : meta.center_of_disagreement || "Living semantic attractor landscape";
      }

      const lam = rObj.lambda_2 != null ? Math.abs(num(rObj.lambda_2, NaN)) : NaN;
      const kStar = rObj.k_star != null ? num(rObj.k_star, NaN) : NaN;
      const spread = rObj.spread_D != null ? num(rObj.spread_D, NaN) : NaN;
      const hObj = getActiveHelmholtz(rFloat);
      const adObj = getActiveAdaptiveVerdict(rIdx);
      const hMetricsHtml = hObj
        ? `<span>ρ(Occ,Φ) ${hObj.rho_occ_phi >= 0 ? "+" : ""}${num(hObj.rho_occ_phi, 0).toFixed(2)}</span>` +
          `<span>Rot ${(num(hObj.rotational_energy_fraction, 0) * 100).toFixed(1)}%</span>` +
          `<span>Shift ${(num(hObj.well_shift, 0) * 100).toFixed(0)}%</span>`
        : "";
      const adMetricsHtml =
        adObj && adObj.regime && adObj.regime !== "Warmup"
          ? `<span>Conf p=${num(adObj.conformal_p, 1).toFixed(2)}</span>`
          : "";
      hudMetrics.innerHTML = `
        <span>|λ₂| ${Number.isFinite(lam) ? lam.toFixed(3) : "—"}</span>
        <span>K* ${Number.isFinite(kStar) ? kStar.toFixed(2) : "—"}</span>
        <span>D ${Number.isFinite(spread) ? spread.toFixed(2) : "—"}</span>
        <span>Active ${rObj.active_count != null ? rObj.active_count : 0}/${N}</span>
        ${hMetricsHtml}
        ${adMetricsHtml}
      `;
      syncDetectorUi();

      const activeFlags = [];
      if (adObj) {
        if (adObj.severity === "advisory" || adObj.severity === "critical") {
          activeFlags.push({
            code: adObj.regime,
            severity: adObj.severity,
            title: String(adObj.regime || "Adaptive Caution").replace(/_/g, " "),
            message: `${adObj.reason || ""} (conformal p=${num(adObj.conformal_p, 1).toFixed(3)})`.trim(),
            recommended_prompt: adObj.action || "",
          });
        }
      } else if (hObj && Array.isArray(hObj.caution_flags)) {
        hObj.caution_flags.forEach((f) => activeFlags.push(f));
      }
      if (liveStreamInterventions.length > 0) {
        liveStreamInterventions.slice(-2).forEach((card) => {
          if (!activeFlags.some((x) => x.code === card.code)) {
            activeFlags.push(card);
          }
        });
      }
      if (hudCaution && cautionBanner) {
        if (activeFlags.length > 0) {
          const topFlag = activeFlags[0];
          const isCrit = String(topFlag.severity || "").toLowerCase() === "critical";
          hudCaution.hidden = false;
          hudCaution.classList.toggle("is-critical", isCrit);
          hudCaution.textContent = `⚠ ${adObj && adObj.severity !== "none" ? topFlag.title : (hObj && hObj.regime ? hObj.regime : topFlag.title || "Caution")}`;
          cautionBanner.hidden = false;
          cautionBanner.classList.toggle("is-critical", isCrit);
          cautionBanner.innerHTML =
            `<strong>⚠ ${esc(topFlag.title || topFlag.code || "Caution")}</strong>` +
            `<span>${esc(topFlag.message || "")}</span>` +
            (topFlag.recommended_prompt
              ? `<span class="caution-prompt">Action: ${esc(topFlag.recommended_prompt)}</span>`
              : "");
        } else {
          hudCaution.hidden = true;
          cautionBanner.hidden = true;
        }
      }

      scrubber.value = String(rFloat.toFixed(2));
      scrubber.setAttribute("aria-valuetext", `Round ${rId} of ${T}`);
      syncSliderCssVars();
      scrubberReadout.textContent = T > 0 ? `R${rId}/${T}` : "—";

      prevBtn.disabled = rIdx <= 0;
      nextBtn.disabled = rIdx >= T - 1;
      playBtn.textContent = st.isPlaying ? "❚❚ Pause" : "▶ Play";
      clearFocusBtn.hidden = focusIds.length === 0 && st.basinFocus === null;

      hostEl.querySelectorAll("[data-jspeed]").forEach((btn) => {
        btn.setAttribute("aria-pressed", Number(btn.dataset.jspeed) === st.speedMult ? "true" : "false");
      });
      hostEl.querySelectorAll("[data-jterrain]").forEach((btn) => {
        btn.setAttribute("aria-pressed", btn.dataset.jterrain === st.terrainMode ? "true" : "false");
      });
      hostEl.querySelectorAll("[data-jfield]").forEach((btn) => {
        btn.setAttribute("aria-pressed", btn.dataset.jfield === fieldMode ? "true" : "false");
      });
      if (optFlowBtn) optFlowBtn.setAttribute("aria-pressed", showFlow ? "true" : "false");
      hostEl.querySelectorAll("[data-jcam]").forEach((btn) => {
        btn.setAttribute("aria-pressed", btn.dataset.jcam === cameraPreset ? "true" : "false");
      });

      renderAttractorStrip();
    }

    function renderDossier() {
      if (!dossierOpen) return;
      const st = store.getState();
      const rIdx = clamp(Math.round(st.time.roundFloat), 0, Math.max(0, T - 1));
      const rObj = ROUNDS[rIdx] || {};
      const rId = rObj.round_id != null ? rObj.round_id : rIdx + 1;
      const focusIds = st.focus || [];
      const utterances = getRoundUtterances(rIdx);

      if (focusIds.length > 0 && speakerById.has(focusIds[0])) {
        const sid = focusIds[0];
        const sp = speakerById.get(sid);
        const prof = SPEAKER_PROFILES.get(sid) || {};
        const spSt = store.getSpeakerStateAt(rIdx, sid);
        const spokenNow = isSpoken(spSt);
        const weights = (spSt && Array.isArray(spSt.basin_weights)) ? spSt.basin_weights : [];
        const ally = sp.ally_id != null ? speakerById.get(sp.ally_id) : null;
        const anti = sp.antipode_id != null ? speakerById.get(sp.antipode_id) : null;

        dossierTitle.textContent = sp.name || `Voice ${sid}`;

        const pullBarsHtml = basinCoords
          .map((bc, bIdx) => {
            const w = clamp(num(weights[bIdx], 0), 0, 1);
            const pct = Math.round(w * 100);
            return `
              <div class="journey-pull-bar-row">
                <div class="journey-pull-bar-meta">
                  <span>${esc(bc.label)}</span>
                  <span class="journey-mono">${pct}%</span>
                </div>
                <div class="journey-pull-track">
                  <div class="journey-pull-fill" style="width:${pct}%;background:${basinHex(bIdx, theme)};"></div>
                </div>
              </div>
            `;
          })
          .join("");

        const speakerUtterances = utterances.filter((u) => u.speaker_id === sid);
        const quotesHtml = speakerUtterances.length
          ? speakerUtterances
              .map((u) => `<blockquote class="journey-quote-block">“${esc(trunc(u.text, 320))}”</blockquote>`)
              .join("")
          : spSt && spSt.quote
            ? `<blockquote class="journey-quote-block">“${esc(trunc(spSt.quote, 320))}”</blockquote>`
            : `<p style="margin:0;font-size:0.8rem;color:var(--j-ink-muted);">Silent carry-forward in Round ${rId}. Membrane holds prior semantic coordinates with ghosted halo.</p>`;

        dossierBody.innerHTML = `
          <div class="journey-card">
            <div class="journey-voice-header">
              ${buildVoiceGlyphSvg(prof, spokenNow, 48)}
              <div style="min-width:0;">
                <div class="journey-voice-name">${esc(sp.name || sid)}</div>
                <div class="journey-voice-role">${esc(prof.extendedRole || sp.triad_role || "Participant")} · ${spokenNow ? `Spoken R${rId}` : `Silent carry R${rId}`}</div>
              </div>
            </div>
            <div class="journey-kv-grid">
              <div class="journey-kv"><span>Pull Tension</span><span>${fmt(spSt ? spSt.pull : sp.mean_tension, 2)}</span></div>
              <div class="journey-kv"><span>λ₂ Loading</span><span>${fmt(sp.mode_loading_l2, 3)}</span></div>
              <div class="journey-kv"><span>Anchoring a</span><span>${fmt(prof.anchoringNorm, 2)}</span></div>
              <div class="journey-kv"><span>Uptake u</span><span>${fmt(prof.uptakeNorm, 2)}</span></div>
              <div class="journey-kv"><span>LOO ΔK*</span><span>${fmt(sp.leave_one_out_delta_k_star, 2)}</span></div>
              <div class="journey-kv"><span>Antipode Angle</span><span>${sp.antipode_angle_deg != null ? Math.round(num(sp.antipode_angle_deg, 0)) + "°" : "—"}</span></div>
            </div>
          </div>

          <div class="journey-card">
            <div class="journey-card-head">
              <span class="journey-card-label">Live Attractor Pull Weights (R${rId})</span>
            </div>
            ${pullBarsHtml || '<span style="font-size:0.78rem;color:var(--j-ink-muted);">No basin weights recorded.</span>'}
          </div>

          <div class="journey-card">
            <div class="journey-card-head">
              <span class="journey-card-label">Vascular Bonds (Ally &amp; Antipode)</span>
            </div>
            <div style="display:flex;gap:0.4rem;flex-wrap:wrap;">
              ${ally ? `<button type="button" class="journey-btn is-mono" data-compare-speaker="${esc(ally.id)}">Ally: ${esc(ally.short_name || ally.name)} (cos ${fmt(sp.ally_cos, 2)})</button>` : ""}
              ${anti ? `<button type="button" class="journey-btn is-mono is-sienna" data-compare-speaker="${esc(anti.id)}">Antipode: ${esc(anti.short_name || anti.name)} (${Math.round(num(sp.antipode_angle_deg, 0))}°)</button>` : ""}
            </div>
          </div>

          <div class="journey-card">
            <div class="journey-card-head">
              <span class="journey-card-label">Verbatim Utterance · Round ${rId}</span>
            </div>
            ${quotesHtml}
          </div>
        `;
        return;
      }

      if (st.basinFocus !== null) {
        const bc = basinCoords.find((b) => b.id === st.basinFocus);
        if (bc) {
          dossierTitle.textContent = bc.label;
          const strengthPct = Math.round((currentBasinStrengths[bc.idx] || 0) * 100);
          const attracted = speakerIds
            .map((sid) => {
              const spSt = store.getSpeakerStateAt(rIdx, sid);
              const w = spSt && Array.isArray(spSt.basin_weights) ? num(spSt.basin_weights[bc.idx], 0) : 0;
              return { sid, sp: speakerById.get(sid), w, spoken: isSpoken(spSt) };
            })
            .filter((x) => x.w > 0.08)
            .sort((a, b) => b.w - a.w);

          const attractedHtml = attracted.length
            ? attracted
                .map(
                  (a) => `
                <button type="button" class="journey-roster-btn" data-focus-speaker="${esc(a.sid)}" aria-pressed="false">
                  <span>${esc((a.sp && a.sp.name) || a.sid)}</span>
                  <span class="journey-mono" style="font-size:0.72rem;">${Math.round(a.w * 100)}% pull · ${a.spoken ? "Spoken" : "Ghost"}</span>
                </button>`
                )
                .join("")
            : `<p style="margin:0;font-size:0.78rem;color:var(--j-ink-muted);">No active amoebas pulled into this well at Round ${rId}.</p>`;

          dossierBody.innerHTML = `
            <div class="journey-card">
              <div class="journey-card-label">Semantic Attractor Well · Round ${rId}</div>
              <div class="journey-kv-grid">
                <div class="journey-kv"><span>Live Strength</span><span>${strengthPct}%</span></div>
                <div class="journey-kv"><span>Mass Share</span><span>${Math.round(bc.massShare * 100)}%</span></div>
                <div class="journey-kv"><span>API Score</span><span>${fmt(bc.apiScore, 2)}</span></div>
                <div class="journey-kv"><span>In-Plane Fid.</span><span>${Math.round(bc.inPlaneFidelity * 100)}%</span></div>
              </div>
              ${bc.keywords.length ? `<div class="journey-mono" style="font-size:0.71rem;color:var(--j-ink-soft);">Terms: ${esc(bc.keywords.join(" · "))}</div>` : ""}
            </div>
            <div class="journey-card">
              <div class="journey-card-label">Voices Pulled Into Basin (R${rId})</div>
              <div class="journey-roster-list">${attractedHtml}</div>
            </div>
          `;
          return;
        }
      }

      dossierTitle.textContent = `Room Overview · Round ${rId}`;
      const rosterHtml = speakerIds
        .map((sid) => {
          const sp = speakerById.get(sid) || {};
          const prof = SPEAKER_PROFILES.get(sid) || {};
          const spSt = store.getSpeakerStateAt(rIdx, sid);
          const spoken = isSpoken(spSt);
          const isSel = focusIds.indexOf(sid) !== -1;
          return `
            <button type="button" class="journey-roster-btn" data-focus-speaker="${esc(sid)}" aria-pressed="${isSel ? "true" : "false"}">
              <span style="display:inline-flex;align-items:center;gap:0.45rem;">
                ${buildVoiceGlyphSvg(prof, spoken, 26)}
                <span>${esc(sp.short_name || sp.name || sid)}</span>
              </span>
              <span class="journey-mono" style="font-size:0.69rem;color:var(--j-ink-muted);">${spoken ? "Spoken" : "Ghost"} · ${fmt(spSt ? spSt.pull : 0, 2)}</span>
            </button>
          `;
        })
        .join("");

      const latestQuotes = utterances
        .slice(0, 3)
        .map(
          (u) => `<blockquote class="journey-quote-block"><strong>${esc(u.speaker_name || "Voice")}:</strong> “${esc(trunc(u.text, 200))}”</blockquote>`
        )
        .join("");

      const subsetChipsHtml = speakerIds
        .map((sid) => {
          const sp = speakerById.get(sid) || {};
          const checked = subsetSelectedIds.has(sid);
          return `<label class="journey-subset-chip"><input type="checkbox" data-subset-speaker="${esc(sid)}" ${checked ? "checked" : ""} /><span>${esc(sp.short_name || sp.name || sid)}</span></label>`;
        })
        .join("");

      let subsetResultHtml = `<div style="font-size:0.74rem;color:var(--j-ink-muted);">Check 1+ voices to derive coalition kinematics, topic ownership, and Leave-Subset-Out Helmholtz impact.</div>`;
      if (subsetPhysicsCache && subsetSelectedIds.size > 0) {
        const sphy = subsetPhysicsCache;
        const kin = sphy.subset_kinematics || {};
        const lso = sphy.room_level_impact_lso || {};
        const isAlertArch = /Hijacker|Flanking|Vorticity/i.test(String(sphy.physics_archetype || ""));
        const domHtml = (sphy.dominant_topics || [])
          .map((t) => `<span class="journey-mono" style="font-size:0.67rem;color:var(--j-ink-soft);">${esc(t.label)} (${Math.round(num(t.share, 0) * 100)}%)</span>`)
          .join(" · ");
        const lsoHtml = lso.computed
          ? `<div class="journey-kv"><span>LSO Sink Pull</span><span>${fmt(lso.sink_displacement_norm, 3)}</span></div>` +
            `<div class="journey-kv"><span>LSO ΔRot</span><span>${num(lso.delta_rot_pct, 0) >= 0 ? "+" : ""}${fmt(lso.delta_rot_pct, 2)}%</span></div>` +
            `<div class="journey-kv"><span>LSO Δρ(Occ,Φ)</span><span>${num(lso.delta_rho_occ_phi, 0) >= 0 ? "+" : ""}${fmt(lso.delta_rho_occ_phi, 3)}</span></div>` +
            `<div class="journey-kv"><span>Σ LOO Δ|λ₂|</span><span>${fmt(lso.sum_loo_delta_lambda2, 3)}</span></div>`
          : `<div class="journey-kv"><span>Σ LOO ΔK*</span><span>${fmt(lso.sum_loo_delta_k_star, 3)}</span></div>` +
            `<div class="journey-kv"><span>LSO Mode</span><span>${subsetPhysicsPending ? "Computing…" : esc(sphy._source || "Offline")}</span></div>`;
        subsetResultHtml = `
          <div style="display:flex;align-items:center;justify-content:space-between;gap:0.4rem;flex-wrap:wrap;">
            <span class="journey-subset-badge ${isAlertArch ? "is-alert" : ""}">${esc(sphy.physics_archetype || "Coalition")}</span>
            <span class="journey-mono" style="font-size:0.66rem;color:var(--j-ink-muted);">${sphy.subset_size}/${sphy.room_size} voices · ${esc(sphy._source || "Kinematics")}</span>
          </div>
          <div class="journey-kv-grid">
            <div class="journey-kv"><span>Dist from Room</span><span>${fmt(kin.mean_dist_from_room, 3)}</span></div>
            <div class="journey-kv"><span>Radial Vel</span><span>${num(kin.mean_radial_velocity, 0) >= 0 ? "+" : ""}${fmt(kin.mean_radial_velocity, 4)}</span></div>
            <div class="journey-kv"><span>Orbital Torque</span><span>${num(kin.net_orbital_torque, 0) >= 0 ? "+" : ""}${fmt(kin.net_orbital_torque, 4)}</span></div>
            <div class="journey-kv"><span>Phase-Lock</span><span>${kin.coalition_phase_locking != null ? fmt(kin.coalition_phase_locking, 3) : "—"}</span></div>
            ${lsoHtml}
          </div>
          ${domHtml ? `<div style="margin-top:0.2rem;">${domHtml}</div>` : ""}
        `;
      }

      const adSum = getActiveAdaptiveSummary();
      const watchlist = Array.isArray(adSum.perimeter_watchlist) ? adSum.perimeter_watchlist : [];
      const watchlistHtml = watchlist.length
        ? `<div class="journey-card">
            <div class="journey-card-head">
              <span class="journey-card-label">Geometric Perimeter Watchlist (Non-Deception)</span>
            </div>
            <div class="journey-roster-list">
              ${watchlist
                .map(
                  (w) => `<div class="journey-watchlist-row"><span>${esc(w.speaker)}</span><span>rim z=${fmt(w.rim_z, 2)} · dist ${fmt(w.dist_from_room, 2)}</span></div>`
                )
                .join("")}
            </div>
          </div>`
        : "";

      dossierBody.innerHTML = `
        <div class="journey-card">
          <div class="journey-card-label">Koopman &amp; Manifold Telemetry (R${rId})</div>
          <div class="journey-kv-grid">
            <div class="journey-kv"><span>|λ₂| Mode</span><span>${rObj.lambda_2 != null ? fmt(Math.abs(rObj.lambda_2), 3) : "—"}</span></div>
            <div class="journey-kv"><span>Channels K*</span><span>${fmt(rObj.k_star, 2)}</span></div>
            <div class="journey-kv"><span>Spread D(t)</span><span>${fmt(rObj.spread_D, 2)}</span></div>
            <div class="journey-kv"><span>Walk-Forward</span><span>${rObj.walk_forward_conf != null ? Math.round(num(rObj.walk_forward_conf, 0) * 100) + "%" : "—"}</span></div>
          </div>
        </div>
        <div class="journey-card" id="journey-subset-card">
          <div class="journey-card-head">
            <span class="journey-card-label">Multi-Speaker Coalition Physics</span>
            ${subsetSelectedIds.size > 0 ? `<button type="button" class="journey-btn is-mono" id="journey-subset-clear" style="min-block-size:22px;padding:0.1rem 0.42rem;">Clear</button>` : ""}
          </div>
          <div class="journey-subset-chips" role="group" aria-label="Select speakers for coalition physics">${subsetChipsHtml}</div>
          ${subsetResultHtml}
        </div>
        ${watchlistHtml}
        <div class="journey-card">
          <div class="journey-card-label">Living Voices (click amoeba or row to inspect)</div>
          <div class="journey-roster-list">${rosterHtml}</div>
        </div>
        ${latestQuotes ? `<div class="journey-card"><div class="journey-card-label">Round ${rId} Utterances</div>${latestQuotes}</div>` : ""}
      `;
    }

    let backendMode = "webgl";
    let renderer = null;
    let scene = null;
    let camera = null;
    let keyLight = null;
    let rimLight = null;
    let hemiLight = null;
    let gridHelper = null;
    let drapedGridLine = null;
    let drapedGridIndices = null;
    let lastContourBuildKey = "";
    let terrainMesh = null;
    let terrainBaseHeights = null;
    let terrainGridN = 2;
    let terrainVertexCoords = null;
    let terrainBasinGauss = null;
    let contourGroup = null;
    let flowGroup = null;
    let basinGroup = null;
    let veinsGroup = null;
    let hyphaeGroup = null;
    let amoebaGroup = null;
    let pivotWaveMesh = null;
    let lastFlowBuildKey = "";

    const amoebaEntries = new Map();
    const amoebaPickMeshes = [];
    const basinRingEntries = [];
    const basinPickMeshes = [];
    const veinMaterials = [];
    let lastVeinBuildKey = "";
    let lastClockSec = 0;

    const orbit = {
      target: THREE ? new THREE.Vector3(0, 0.85, 0) : { x: 0, y: 0.85, z: 0 },
      azimuth: 0.78,
      polar: 0.84,
      distance: 13.6,
      dragging: false,
      panning: false,
      lastX: 0,
      lastY: 0,
      downX: 0,
      downY: 0,
      movedDist: 0,
    };

    let ctx2d = null;
    let fallbackEntities = [];

    function initWebGL() {
      if (!THREE) return false;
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
        renderer.toneMappingExposure = 1.06;
      } catch (_err) {
        renderer = null;
        return false;
      }

      const pal = PALETTE[theme];
      scene = new THREE.Scene();
      scene.background = new THREE.Color(pal.paper);
      scene.fog = new THREE.FogExp2(pal.paper, pal.fogDensity);

      camera = new THREE.PerspectiveCamera(42, 1.6, 0.1, 140);

      hemiLight = new THREE.HemisphereLight(pal.hemiSky, pal.hemiGround, 0.56);
      scene.add(hemiLight);
      keyLight = new THREE.DirectionalLight(pal.keyLight, 1.72);
      keyLight.position.set(15, 7.2, 11);
      scene.add(keyLight);
      rimLight = new THREE.DirectionalLight(pal.rimLight, 0.72);
      rimLight.position.set(-12, 5.5, -10);
      scene.add(rimLight);

      contourGroup = new THREE.Group();
      flowGroup = new THREE.Group();
      basinGroup = new THREE.Group();
      veinsGroup = new THREE.Group();
      hyphaeGroup = new THREE.Group();
      amoebaGroup = new THREE.Group();
      scene.add(contourGroup, flowGroup, basinGroup, veinsGroup, hyphaeGroup, amoebaGroup);

      buildTerrainGeometry();
      buildBasinVisuals();
      buildAmoebas();

      const pwGeo = new THREE.RingGeometry(0.42, 0.56, 48);
      pwGeo.rotateX(-Math.PI / 2);
      const pwMat = new THREE.MeshBasicMaterial({
        color: new THREE.Color(pal.ochre),
        transparent: true,
        opacity: 0.0,
        side: THREE.DoubleSide,
        depthWrite: false,
      });
      pivotWaveMesh = new THREE.Mesh(pwGeo, pwMat);
      pivotWaveMesh.visible = false;
      scene.add(pivotWaveMesh);

      return true;
    }

    function buildTerrainGeometry() {
      if (terrainMesh) {
        scene.remove(terrainMesh);
        terrainMesh.geometry.dispose();
        terrainMesh.material.dispose();
      }
      if (drapedGridLine) {
        scene.remove(drapedGridLine);
        drapedGridLine.geometry.dispose();
        drapedGridLine.material.dispose();
        drapedGridLine = null;
      }

      terrainGridN = CAUSAL_GRID_N;
      const extent = halfExt * 2.0;
      const geo = new THREE.PlaneGeometry(extent, extent, terrainGridN - 1, terrainGridN - 1);
      geo.rotateX(-Math.PI / 2);

      const pos = geo.attributes.position;
      const count = pos.count;
      const colors = new Float32Array(count * 3);
      geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));

      const mat = new THREE.MeshStandardMaterial({
        vertexColors: true,
        roughness: 0.74,
        metalness: 0.04,
        transparent: true,
        opacity: 0.96,
        side: THREE.DoubleSide,
      });
      terrainMesh = new THREE.Mesh(geo, mat);
      terrainMesh.renderOrder = 1;
      scene.add(terrainMesh);

      // Draped bathymetric lattice (16x16 curved lines hugging exact terrain vertices)
      const stride = 3;
      const segIndices = [];
      for (let j = 0; j < terrainGridN; j += stride) {
        for (let i = 0; i < terrainGridN - 1; i++) {
          segIndices.push(j * terrainGridN + i, j * terrainGridN + i + 1);
        }
      }
      for (let i = 0; i < terrainGridN; i += stride) {
        for (let j = 0; j < terrainGridN - 1; j++) {
          segIndices.push(j * terrainGridN + i, (j + 1) * terrainGridN + i);
        }
      }
      drapedGridIndices = new Uint32Array(segIndices);
      const gridVerts = new Float32Array(drapedGridIndices.length * 3);
      const gridGeo = new THREE.BufferGeometry();
      gridGeo.setAttribute("position", new THREE.BufferAttribute(gridVerts, 3));
      const pal = PALETTE[theme];
      const gridMat = new THREE.LineBasicMaterial({
        color: new THREE.Color(pal.gridMajor),
        transparent: true,
        opacity: theme === "dusk" ? 0.34 : 0.36,
        depthWrite: false,
      });
      drapedGridLine = new THREE.LineSegments(gridGeo, gridMat);
      drapedGridLine.renderOrder = 2;
      scene.add(drapedGridLine);

      lastContourBuildKey = "";
      rebuildContours();
    }

    function marchingSquaresOnDepth(level) {
      const segs = [];
      const n = CAUSAL_GRID_N;
      function interp(p1, p2, v1, v2) {
        const dv = v2 - v1;
        if (Math.abs(dv) < 1e-9) return 0.5 * (p1 + p2);
        return p1 + clamp((level - v1) / dv, 0, 1) * (p2 - p1);
      }
      for (let j = 0; j < n - 1; j++) {
        const z0 = gridAxisCoords[j];
        const z1 = gridAxisCoords[j + 1];
        const r0 = j * n;
        const r1 = (j + 1) * n;
        for (let i = 0; i < n - 1; i++) {
          const x0 = gridAxisCoords[i];
          const x1 = gridAxisCoords[i + 1];
          const v00 = currentDepthGrid[r0 + i];
          const v10 = currentDepthGrid[r0 + i + 1];
          const v11 = currentDepthGrid[r1 + i + 1];
          const v01 = currentDepthGrid[r1 + i];
          const pts = [];
          if ((v00 < level) !== (v10 < level)) pts.push([interp(x0, x1, v00, v10), z0]);
          if ((v10 < level) !== (v11 < level)) pts.push([x1, interp(z0, z1, v10, v11)]);
          if ((v01 < level) !== (v11 < level)) pts.push([interp(x0, x1, v01, v11), z1]);
          if ((v00 < level) !== (v01 < level)) pts.push([x0, interp(z0, z1, v00, v01)]);
          if (pts.length >= 2) {
            segs.push(pts[0][0], pts[0][1], pts[1][0], pts[1][1]);
            if (pts.length === 4) segs.push(pts[2][0], pts[2][1], pts[3][0], pts[3][1]);
          }
        }
      }
      return segs;
    }

    function rebuildContours() {
      if (!contourGroup || !THREE) return;
      const st = store.getState();
      const quantT = Math.round(st.time.roundFloat * 8) / 8;
      const key = `${quantT}|${st.terrainMode}|${theme}|${showContours}|${potentialConfigRev}`;
      if (key === lastContourBuildKey) return;
      lastContourBuildKey = key;

      clearGroup(contourGroup);
      if (!showContours) return;
      const pal = PALETTE[theme];
      const levels = [0.12, 0.24, 0.38, 0.54, 0.70, 0.85];
      for (let cIdx = 0; cIdx < levels.length; cIdx++) {
        const lvl = levels[cIdx];
        const segs = marchingSquaresOnDepth(lvl);
        if (segs.length === 0) continue;
        const yLvl = depthToSurfaceY(lvl) + 0.022;
        const verts = new Float32Array((segs.length / 4) * 6);
        let vi = 0;
        for (let k = 0; k < segs.length; k += 4) {
          verts[vi++] = segs[k];
          verts[vi++] = yLvl;
          verts[vi++] = segs[k + 1];
          verts[vi++] = segs[k + 2];
          verts[vi++] = yLvl;
          verts[vi++] = segs[k + 3];
        }
        const geo = new THREE.BufferGeometry();
        geo.setAttribute("position", new THREE.BufferAttribute(verts, 3));
        const mat = new THREE.LineBasicMaterial({
          color: new THREE.Color(cIdx >= 3 ? pal.contourHigh : pal.contour),
          transparent: true,
          opacity: (theme === "dusk" ? 0.34 : 0.42) + cIdx * 0.08,
          depthWrite: false,
        });
        const ls = new THREE.LineSegments(geo, mat);
        ls.renderOrder = 3;
        contourGroup.add(ls);
      }
    }

    function rebuildFlowStreamlines() {
      if (!flowGroup || !THREE) return;
      const st = store.getState();
      const rIdx = clamp(Math.round(st.time.roundFloat), 0, Math.max(0, T - 1));
      const hObj = getActiveHelmholtz(rIdx);
      const key = `${rIdx}|${st.terrainMode}|${fieldMode}|${theme}|${showFlow}|${potentialConfigRev}|${contrastGain}|${pullVectorScale}|${hObj ? hObj.well_shift : "none"}`;
      if (key === lastFlowBuildKey) return;
      lastFlowBuildKey = key;

      clearGroup(flowGroup);
      if (!showFlow || !hObj || !Array.isArray(hObj.streamlines) || hObj.streamlines.length === 0) return;

      const hBounds = getHelmholtzSourceBounds(hObj.grid_x, hObj.grid_y);
      const gradCol = new THREE.Color(theme === "dusk" ? "#38bdf8" : "#0284c7");
      const midPullCol = new THREE.Color(theme === "dusk" ? "#a78bfa" : "#2563eb");
      const curlCol = new THREE.Color(theme === "dusk" ? "#fb923c" : "#ea580c");
      const hotCurlCol = new THREE.Color(theme === "dusk" ? "#f87171" : "#dc2626");
      const lineCol = new THREE.Color();

      for (let s = 0; s < hObj.streamlines.length; s++) {
        const sl = hObj.streamlines[s];
        const pts2 = sl && Array.isArray(sl.points) ? sl.points : [];
        if (pts2.length < 3) continue;
        const pts3 = [];
        for (let k = 0; k < pts2.length; k++) {
          const [px, pz] = mapHelmholtzPointToWorld(Number(pts2[k][0]), Number(pts2[k][1]), hBounds);
          const py = depthToSurfaceY(sampleCausalDepth(px, pz)) + 0.055;
          pts3.push(new THREE.Vector3(px, py, pz));
        }

        const speedNorm = clamp(Number(sl.mean_speed_norm != null ? sl.mean_speed_norm : 0.45), 0.08, 1.0);
        const curlNorm = clamp(Number(sl.mean_curl_norm || 0), 0, 1);
        const curlMix = clamp(Math.pow(curlNorm, 0.78) * (0.75 + 0.35 * contrastGain), 0, 1);
        if (curlMix < 0.45) {
          lineCol.copy(gradCol).lerp(midPullCol, curlMix / 0.45);
        } else if (curlMix < 0.78) {
          lineCol.copy(midPullCol).lerp(curlCol, (curlMix - 0.45) / 0.33);
        } else {
          lineCol.copy(curlCol).lerp(hotCurlCol, (curlMix - 0.78) / 0.22);
        }

        const speedVis = Math.pow(speedNorm, 0.75);
        const tubeRadius = (0.012 + 0.036 * speedVis) * pullVectorScale;
        const opacity = clamp(0.36 + 0.56 * speedVis, 0.32, 0.94);

        const curve = new THREE.CatmullRomCurve3(pts3);
        const tubeSegs = Math.max(8, Math.min(28, pts3.length * 2));
        const tubeGeo = new THREE.TubeGeometry(curve, tubeSegs, tubeRadius, 5, false);
        const tubeMat = new THREE.MeshStandardMaterial({
          color: lineCol.clone(),
          emissive: lineCol.clone(),
          emissiveIntensity: theme === "dusk" ? 0.36 : 0.16,
          roughness: 0.48,
          metalness: 0.05,
          transparent: true,
          opacity,
          depthWrite: false,
        });
        const tubeMesh = new THREE.Mesh(tubeGeo, tubeMat);
        tubeMesh.renderOrder = 4;
        flowGroup.add(tubeMesh);

        const coneIndices = pts3.length >= 5 ? [Math.floor(pts3.length * 0.52), pts3.length - 1] : [pts3.length - 1];
        for (let ci = 0; ci < coneIndices.length; ci++) {
          const idxTip = coneIndices[ci];
          const tip = pts3[idxTip];
          const prev = pts3[Math.max(0, idxTip - 1)];
          const dir = new THREE.Vector3().subVectors(tip, prev);
          if (dir.length() > 1e-4) {
            dir.normalize();
            const isEnd = ci === coneIndices.length - 1;
            const cScale = (isEnd ? 1.0 : 0.78) * (0.68 + 0.85 * speedVis) * pullVectorScale;
            const coneGeo = new THREE.ConeGeometry(0.056 * cScale, 0.155 * cScale, 7);
            const coneMat = new THREE.MeshStandardMaterial({
              color: lineCol.clone(),
              emissive: lineCol.clone(),
              emissiveIntensity: theme === "dusk" ? 0.42 : 0.22,
              roughness: 0.38,
              transparent: true,
              opacity: clamp(opacity + 0.08, 0.45, 0.98),
            });
            const cone = new THREE.Mesh(coneGeo, coneMat);
            cone.position.copy(tip);
            cone.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
            cone.renderOrder = 5;
            flowGroup.add(cone);
          }
        }
      }

      if (Array.isArray(hObj.occ_min_xy) && Array.isArray(hObj.koopman_min_xy)) {
        const [ox, oz] = mapHelmholtzPointToWorld(Number(hObj.occ_min_xy[0]), Number(hObj.occ_min_xy[1]), hBounds);
        const [kx, kz] = mapHelmholtzPointToWorld(Number(hObj.koopman_min_xy[0]), Number(hObj.koopman_min_xy[1]), hBounds);
        const oy = depthToSurfaceY(sampleCausalDepth(ox, oz)) + 0.11;
        const ky = depthToSurfaceY(sampleCausalDepth(kx, kz)) + 0.11;

        const occRingGeo = new THREE.RingGeometry(0.14 * Math.sqrt(pullVectorScale), 0.22 * Math.sqrt(pullVectorScale), 28);
        occRingGeo.rotateX(-Math.PI / 2);
        const occRing = new THREE.Mesh(
          occRingGeo,
          new THREE.MeshBasicMaterial({ color: 0xf59e0b, side: THREE.DoubleSide, transparent: true, opacity: 0.92 }),
        );
        occRing.position.set(ox, oy, oz);
        occRing.renderOrder = 6;
        flowGroup.add(occRing);

        const sinkDiamond = new THREE.Mesh(
          new THREE.OctahedronGeometry(0.16 * Math.sqrt(pullVectorScale), 0),
          new THREE.MeshStandardMaterial({
            color: 0x06b6d4,
            emissive: 0x0891b2,
            emissiveIntensity: 0.45,
            roughness: 0.25,
          }),
        );
        sinkDiamond.position.set(kx, ky + 0.10, kz);
        sinkDiamond.renderOrder = 7;
        flowGroup.add(sinkDiamond);

        const shiftDist = Math.hypot(kx - ox, kz - oz);
        if (shiftDist > 0.22) {
          const midPt = new THREE.Vector3(0.5 * (ox + kx), Math.max(oy, ky) + 0.32 + 0.12 * shiftDist, 0.5 * (oz + kz));
          const arcCurve = new THREE.QuadraticBezierCurve3(
            new THREE.Vector3(ox, oy + 0.04, oz),
            midPt,
            new THREE.Vector3(kx, ky + 0.08, kz),
          );
          const arcTube = new THREE.Mesh(
            new THREE.TubeGeometry(arcCurve, 20, 0.036 * Math.sqrt(pullVectorScale), 7, false),
            new THREE.MeshStandardMaterial({
              color: 0x0f172a,
              emissive: 0x0284c7,
              emissiveIntensity: 0.35,
              roughness: 0.3,
            }),
          );
          arcTube.renderOrder = 7;
          flowGroup.add(arcTube);

          const tipDir = arcCurve.getTangent(0.98).normalize();
          const tipCone = new THREE.Mesh(
            new THREE.ConeGeometry(0.105 * Math.sqrt(pullVectorScale), 0.26 * Math.sqrt(pullVectorScale), 8),
            new THREE.MeshStandardMaterial({ color: 0x06b6d4, emissive: 0x0284c7, emissiveIntensity: 0.45 }),
          );
          tipCone.position.set(kx, ky + 0.08, kz);
          tipCone.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), tipDir);
          tipCone.renderOrder = 8;
          flowGroup.add(tipCone);
        }
      }
    }

    function updateDynamicTerrain(strengths, clockSec) {
      if (!terrainMesh || !THREE) return;
      const pal = PALETTE[theme];
      const pos = terrainMesh.geometry.attributes.position;
      const colAttr = terrainMesh.geometry.attributes.color;
      const count = pos.count;

      const lowCol = new THREE.Color(theme === "dusk" ? "#0b1120" : "#5e361c");
      const midCol = new THREE.Color(theme === "dusk" ? "#2d3748" : "#d9a96c");
      const highCol = new THREE.Color(pal.terrainHigh);
      const koopMidCol = new THREE.Color(theme === "dusk" ? "#2563eb" : "#3b82f6");
      const koopAbyssCol = new THREE.Color(theme === "dusk" ? "#082f49" : "#162d6b");
      const holdoutCol = new THREE.Color(theme === "dusk" ? "#ea580c" : "#b45309");
      const koopShiftCol = new THREE.Color(theme === "dusk" ? "#38bdf8" : "#1d4ed8");
      const rimSpecCol = new THREE.Color(theme === "dusk" ? "#94a3b8" : "#fffcf5");
      const basinCols = basinCoords.map((_b, idx) => new THREE.Color(basinHex(idx, theme)));
      const tmp = new THREE.Color();

      const gridN = CAUSAL_GRID_N;
      const satBoost = clamp(0.62 + 0.34 * contrastGain, 0.55, 1.35);

      for (let idx = 0; idx < count; idx++) {
        const dRaw = currentDepthGrid[idx];
        const dVis = applyVisualContrast(dRaw);
        const y = depthToSurfaceY(dRaw);
        pos.setY(idx, y);

        const gi = idx % gridN;
        const gj = (idx - gi) / gridN;
        const dL = currentDepthGrid[gj * gridN + Math.max(0, gi - 1)];
        const dR = currentDepthGrid[gj * gridN + Math.min(gridN - 1, gi + 1)];
        const dD = currentDepthGrid[Math.max(0, gj - 1) * gridN + gi];
        const dU = currentDepthGrid[Math.min(gridN - 1, gj + 1) * gridN + gi];
        const slopeMag = clamp(Math.hypot(dR - dL, dU - dD) * (2.6 + 1.4 * contrastGain), 0, 0.42);

        if (fieldMode === "mismatch") {
          const mm = currentMismatchGrid[idx];
          const mmVis = Math.tanh(mm * (1.25 + 0.95 * contrastGain));
          if (mmVis >= 0) {
            tmp.copy(highCol).lerp(koopShiftCol, clamp(mmVis * 0.94, 0, 0.95));
          } else {
            tmp.copy(highCol).lerp(holdoutCol, clamp(-mmVis * 0.94, 0, 0.95));
          }
        } else if (fieldMode === "koopman") {
          const shade = clamp(Math.pow(dVis, 0.82), 0, 1);
          if (shade < 0.48) {
            tmp.copy(highCol).lerp(koopMidCol, clamp((shade / 0.48) * 0.72 * satBoost, 0, 0.88));
          } else {
            tmp.copy(highCol).lerp(koopMidCol, clamp(0.72 * satBoost, 0, 0.88));
            tmp.lerp(koopAbyssCol, clamp(((shade - 0.48) / 0.52) * 0.88 * satBoost, 0, 0.94));
          }
        } else {
          const shade = clamp(Math.pow(dVis, 0.84), 0, 1);
          if (shade < 0.44) {
            tmp.copy(highCol).lerp(midCol, clamp((shade / 0.44) * 0.82 * satBoost, 0, 0.92));
          } else {
            tmp.copy(highCol).lerp(midCol, clamp(0.82 * satBoost, 0, 0.92));
            tmp.lerp(lowCol, clamp(((shade - 0.44) / 0.56) * 0.84 * satBoost, 0, 0.92));
          }
          const nb = nearestBasinGrid[idx];
          if (nb >= 0 && dVis > 0.04) {
            const tintAmt = clamp(Math.pow(dVis, 0.76) * (theme === "dusk" ? 0.58 : 0.44) * satBoost, 0, 0.68);
            tmp.lerp(basinCols[nb], tintAmt);
          }
        }

        if (slopeMag > 0.02) {
          tmp.lerp(rimSpecCol, slopeMag * (theme === "dusk" ? 0.24 : 0.20));
        }
        colAttr.setXYZ(idx, tmp.r, tmp.g, tmp.b);
      }

      pos.needsUpdate = true;
      colAttr.needsUpdate = true;
      terrainMesh.geometry.computeVertexNormals();

      if (drapedGridLine && drapedGridIndices) {
        const gPos = drapedGridLine.geometry.attributes.position;
        for (let k = 0; k < drapedGridIndices.length; k++) {
          const vi = drapedGridIndices[k];
          gPos.setXYZ(k, pos.getX(vi), pos.getY(vi) + 0.012, pos.getZ(vi));
        }
        gPos.needsUpdate = true;
      }

      rebuildContours();
      rebuildFlowStreamlines();

      for (let b = 0; b < basinRingEntries.length; b++) {
        const entry = basinRingEntries[b];
        const bc = basinCoords[b];
        const d = strengths[b] != null ? strengths[b] : 0;
        const y = depthToSurfaceY(d) + 0.035;
        const pulse = reducedMotion ? 1.0 : 1.0 + Math.sin(clockSec * 1.6 + b * 1.7) * 0.035 * d;
        entry.group.position.set(bc.x, y, bc.z);
        entry.outerRing.scale.setScalar((0.52 + d * 0.72) * pulse);
        entry.innerRing.scale.setScalar((0.40 + d * 0.52) * pulse);
        entry.outerRing.material.opacity = clamp(0.18 + d * 0.68, 0.14, 0.88);
        entry.innerRing.material.opacity = clamp(0.14 + d * 0.44, 0.12, 0.62);
      }
    }

    function buildBasinVisuals() {
      if (!basinGroup || !THREE) return;
      clearGroup(basinGroup);
      basinRingEntries.length = 0;
      basinPickMeshes.length = 0;

      for (let b = 0; b < B; b++) {
        const bc = basinCoords[b];
        const col = new THREE.Color(basinHex(b, theme));
        const grp = new THREE.Group();

        const outerGeo = new THREE.RingGeometry(bc.radius * 0.46, bc.radius * 0.54, 48);
        outerGeo.rotateX(-Math.PI / 2);
        const outerMat = new THREE.MeshBasicMaterial({
          color: col,
          transparent: true,
          opacity: 0.58,
          side: THREE.DoubleSide,
          depthWrite: false,
        });
        const outerRing = new THREE.Mesh(outerGeo, outerMat);
        grp.add(outerRing);

        const innerGeo = new THREE.RingGeometry(bc.radius * 0.16, bc.radius * 0.24, 36);
        innerGeo.rotateX(-Math.PI / 2);
        const innerMat = new THREE.MeshBasicMaterial({
          color: col,
          transparent: true,
          opacity: 0.35,
          side: THREE.DoubleSide,
          depthWrite: false,
        });
        const innerRing = new THREE.Mesh(innerGeo, innerMat);
        grp.add(innerRing);

        const pickGeo = new THREE.CylinderGeometry(bc.radius * 0.52, bc.radius * 0.52, 0.25, 16);
        const pickMat = new THREE.MeshBasicMaterial({ visible: false });
        const pickMesh = new THREE.Mesh(pickGeo, pickMat);
        pickMesh.userData = { basinId: bc.id, basinIdx: b };
        grp.add(pickMesh);
        basinPickMeshes.push(pickMesh);

        basinGroup.add(grp);
        basinRingEntries.push({ group: grp, outerRing, innerRing, pickMesh, bIdx: b });
      }
    }

    function buildAmoebas() {
      if (!amoebaGroup || !THREE) return;
      clearGroup(amoebaGroup);
      amoebaEntries.clear();
      amoebaPickMeshes.length = 0;

      const membraneGeo = new THREE.IcosahedronGeometry(0.24, 4);
      const nucleusGeo = new THREE.SphereGeometry(0.085, 18, 18);
      const anchorRingGeo = new THREE.TorusGeometry(0.14, 0.014, 10, 32);
      anchorRingGeo.rotateX(Math.PI / 2);
      const chairAuraGeo = new THREE.RingGeometry(0.29, 0.33, 36);
      chairAuraGeo.rotateX(-Math.PI / 2);

      const ghostPts = [];
      for (let k = 0; k <= 36; k++) {
        const a = (k / 36) * Math.PI * 2;
        ghostPts.push(new THREE.Vector3(Math.cos(a) * 0.32, 0, Math.sin(a) * 0.32));
      }
      const ghostGeo = new THREE.BufferGeometry().setFromPoints(ghostPts);

      for (let i = 0; i < N; i++) {
        const sid = speakerIds[i];
        const prof = SPEAKER_PROFILES.get(sid) || {};
        const roleKey = canonicalRole(prof);
        const baseHex = roleHex(roleKey, theme);
        const baseColor = new THREE.Color(baseHex);
        const rimColor = baseColor.clone().lerp(new THREE.Color(theme === "dusk" ? "#f5f1e8" : "#ffffff"), 0.36);
        const coreColor = baseColor.clone().lerp(new THREE.Color(theme === "dusk" ? "#151412" : "#1e1b18"), 0.25);

        const container = new THREE.Group();
        const uniforms = {
          uTime: { value: 0 },
          uSeed: { value: i * 1.73 + 0.5 },
          uVelDir: { value: new THREE.Vector3(1, 0, 0) },
          uVelMag: { value: 0.2 },
          uPullDir: { value: new THREE.Vector3(0, 0, 1) },
          uPullStrength: { value: 0.3 },
          uSecondPullDir: { value: new THREE.Vector3(0, 0, -1) },
          uSecondPullStrength: { value: 0.0 },
          uAnchoring: { value: clamp(prof.anchoringNorm != null ? prof.anchoringNorm : 0.45, 0.12, 1.0) },
          uUptake: { value: clamp(prof.uptakeNorm != null ? prof.uptakeNorm : 0.45, 0.12, 1.0) },
          uRoleType: { value: roleTypeCode(roleKey) },
          uSpoken: { value: 1.0 },
          uFocusBoost: { value: 0.0 },
          uBaseColor: { value: baseColor },
          uRimColor: { value: rimColor },
          uCoreColor: { value: coreColor },
          uOpacity: { value: 0.88 },
          uReducedMotion: { value: reducedMotion ? 1.0 : 0.0 },
        };

        const membraneMat = new THREE.ShaderMaterial({
          vertexShader: AMOEBA_VERT,
          fragmentShader: AMOEBA_FRAG,
          uniforms,
          transparent: true,
          depthWrite: false,
          side: THREE.DoubleSide,
        });
        const membraneMesh = new THREE.Mesh(membraneGeo.clone(), membraneMat);
        membraneMesh.renderOrder = 6;
        membraneMesh.userData = { speakerId: sid, speakerIdx: i };
        container.add(membraneMesh);
        amoebaPickMeshes.push(membraneMesh);

        const nucleusMat = new THREE.MeshStandardMaterial({
          color: baseColor.clone(),
          emissive: baseColor.clone(),
          emissiveIntensity: 0.32,
          roughness: 0.35,
          transparent: true,
          opacity: 0.92,
        });
        const nucleusMesh = new THREE.Mesh(nucleusGeo, nucleusMat);
        nucleusMesh.scale.y = 0.76;
        nucleusMesh.renderOrder = 5;
        container.add(nucleusMesh);

        const anchorScale = 0.75 + uniforms.uAnchoring.value * 0.55;
        const anchorMat = new THREE.MeshBasicMaterial({
          color: rimColor.clone(),
          transparent: true,
          opacity: 0.35 + uniforms.uAnchoring.value * 0.45,
        });
        const anchorRing = new THREE.Mesh(anchorRingGeo, anchorMat);
        anchorRing.scale.setScalar(anchorScale);
        container.add(anchorRing);

        let chairAura = null;
        if (roleKey === "procedural") {
          const cMat = new THREE.MeshBasicMaterial({
            color: baseColor.clone(),
            transparent: true,
            opacity: 0.65,
            side: THREE.DoubleSide,
          });
          chairAura = new THREE.Mesh(chairAuraGeo, cMat);
          chairAura.position.y = -0.05;
          container.add(chairAura);
        }

        const ghostMat = new THREE.LineDashedMaterial({
          color: baseColor.clone(),
          dashSize: 0.09,
          gapSize: 0.07,
          transparent: true,
          opacity: 0.72,
        });
        const ghostRing = new THREE.Line(ghostGeo.clone(), ghostMat);
        ghostRing.computeLineDistances();
        ghostRing.position.y = -0.06;
        ghostRing.visible = false;
        container.add(ghostRing);

        amoebaGroup.add(container);
        amoebaEntries.set(sid, {
          sid,
          roleKey,
          container,
          membraneMesh,
          uniforms,
          nucleusMesh,
          anchorRing,
          chairAura,
          ghostRing,
          lastFrame: null,
        });
      }
    }

    function rebuildVeinsAndHyphae(tFloat, speakerFrames, strengths, clockSec) {
      if (!THREE || !veinsGroup || !hyphaeGroup) return;
      const st = store.getState();
      const focusIds = st.focus || [];
      const quantT = Math.round(tFloat * 8) / 8;
      const key = `${quantT}|${st.terrainMode}|${theme}|${showVeins}|${showHyphae}|${focusIds.join(",")}|${st.basinFocus}`;
      if (key === lastVeinBuildKey) return;
      lastVeinBuildKey = key;

      clearGroup(veinsGroup);
      clearGroup(hyphaeGroup);
      veinMaterials.length = 0;

      const pal = PALETTE[theme];
      const maxIdx = Math.min(T - 1, Math.floor(tFloat));
      const frac = clamp(tFloat - maxIdx, 0, 1);

      if (showVeins && T >= 2) {
        for (let i = 0; i < N; i++) {
          const sid = speakerIds[i];
          const entry = amoebaEntries.get(sid);
          const frameNow = speakerFrames.get(sid);
          if (!entry || !frameNow || !frameNow.present) continue;

          const isFocused = focusIds.length > 0 && focusIds.indexOf(sid) !== -1;
          const isDimmed = focusIds.length > 0 && !isFocused;
          const rawXz = [];
          for (let t = 0; t <= maxIdx; t++) {
            const spSt = store.getSpeakerStateAt(t, sid);
            if (!isPresent(spSt)) continue;
            const p = getPos(spSt);
            const v = new THREE.Vector3(num(p[0], 0), 0, num(p[2], 0));
            if (rawXz.length === 0 || rawXz[rawXz.length - 1].distanceTo(v) > 0.04) {
              rawXz.push(v);
            }
          }
          if (frac > 0.02) {
            const headXz = new THREE.Vector3(frameNow.x, 0, frameNow.z);
            if (rawXz.length === 0 || rawXz[rawXz.length - 1].distanceTo(headXz) > 0.02) {
              rawXz.push(headXz);
            }
          }
          if (rawXz.length < 2) continue;

          const xzCurve = new THREE.CatmullRomCurve3(rawXz, false, "centripetal", 0.5);
          const sampleCount = Math.min(84, Math.max(16, rawXz.length * 10));
          const sampledPts = xzCurve.getPoints(sampleCount).map((pt) => {
            const yS = sampleDynamicSurfaceY(pt.x, pt.z, 0, strengths, clockSec) + 0.045;
            return new THREE.Vector3(pt.x, yS, pt.z);
          });
          const curve = new THREE.CatmullRomCurve3(sampledPts, false, "centripetal", 0.5);
          const radius = clamp(0.018 + frameNow.pull * 0.024 + (isFocused ? 0.014 : 0), 0.014, 0.052);
          const segs = Math.min(84, Math.max(16, sampledPts.length));
          const tubeGeo = new THREE.TubeGeometry(curve, segs, radius, 7, false);

          const baseCol = new THREE.Color(roleHex(entry.roleKey, theme));
          const pulseCol = baseCol.clone().lerp(new THREE.Color(theme === "dusk" ? "#fbf8f2" : "#ffffff"), 0.5);
          const veinMat = new THREE.ShaderMaterial({
            vertexShader: VEIN_VERT,
            fragmentShader: VEIN_FRAG,
            uniforms: {
              uColor: { value: baseCol },
              uPulseColor: { value: pulseCol },
              uTime: { value: clockSec },
              uOpacity: { value: isDimmed ? 0.16 : isFocused ? 0.92 : 0.64 },
              uReducedMotion: { value: reducedMotion ? 1.0 : 0.0 },
            },
            transparent: true,
            depthWrite: false,
          });
          veinMaterials.push(veinMat);
          const mesh = new THREE.Mesh(tubeGeo, veinMat);
          mesh.renderOrder = 3;
          veinsGroup.add(mesh);
        }
      }

      if (showHyphae) {
        const sageCol = new THREE.Color(pal.sage);
        const siennaCol = new THREE.Color(pal.sienna);

        for (let i = 0; i < N; i++) {
          const sid = speakerIds[i];
          const fr = speakerFrames.get(sid);
          if (!fr || !fr.present) continue;
          const isFocused = focusIds.length === 0 || focusIds.indexOf(sid) !== -1;

          for (let b = 0; b < B; b++) {
            const w = fr.weights[b] || 0;
            if (w < 0.2) continue;
            const bc = basinCoords[b];
            const bY = sampleDynamicSurfaceY(bc.x, bc.z, bc.surfaceY, strengths, clockSec) + 0.05;
            const pA = new THREE.Vector3(fr.x, fr.ySurf + 0.09, fr.z);
            const pB = new THREE.Vector3(bc.x, bY, bc.z);
            const mid = new THREE.Vector3().lerpVectors(pA, pB, 0.5);
            mid.y += Math.min(0.45, pA.distanceTo(pB) * 0.14);
            const curve = new THREE.QuadraticBezierCurve3(pA, mid, pB);
            const pts = curve.getPoints(16);
            const geo = new THREE.BufferGeometry().setFromPoints(pts);
            const mat = new THREE.LineBasicMaterial({
              color: new THREE.Color(basinHex(b, theme)),
              transparent: true,
              opacity: clamp((isFocused ? 0.62 : 0.18) * w * (fr.spoken ? 1.0 : 0.45), 0.08, 0.72),
            });
            hyphaeGroup.add(new THREE.Line(geo, mat));
          }
        }

        const drawnBridges = new Set();
        for (let i = 0; i < N; i++) {
          const sidA = speakerIds[i];
          const spA = speakerById.get(sidA) || {};
          const frA = speakerFrames.get(sidA);
          if (!frA || !frA.present) continue;

          if (spA.ally_id != null && speakerFrames.has(spA.ally_id)) {
            const sidB = spA.ally_id;
            const frB = speakerFrames.get(sidB);
            const keyBridge = `ally:${Math.min(i, store.speakerIndexById.get(sidB) || 0)}:${Math.max(i, store.speakerIndexById.get(sidB) || 0)}`;
            if (frB && frB.present && !drawnBridges.has(keyBridge)) {
              const dist = Math.hypot(frA.x - frB.x, frA.z - frB.z);
              const coBasin = frA.topBasinIdx !== -1 && frA.topBasinIdx === frB.topBasinIdx;
              if (coBasin || dist < 2.8 || focusIds.indexOf(sidA) !== -1 || focusIds.indexOf(sidB) !== -1) {
                drawnBridges.add(keyBridge);
                const pA = new THREE.Vector3(frA.x, frA.y, frA.z);
                const pB = new THREE.Vector3(frB.x, frB.y, frB.z);
                const mid = new THREE.Vector3().lerpVectors(pA, pB, 0.5);
                mid.y += Math.min(0.42, dist * 0.12);
                const curve = new THREE.QuadraticBezierCurve3(pA, mid, pB);
                const tubeGeo = new THREE.TubeGeometry(curve, 16, 0.016, 6, false);
                const tubeMat = new THREE.MeshBasicMaterial({
                  color: sageCol,
                  transparent: true,
                  opacity: focusIds.indexOf(sidA) !== -1 || focusIds.indexOf(sidB) !== -1 ? 0.78 : 0.44,
                  depthWrite: false,
                });
                hyphaeGroup.add(new THREE.Mesh(tubeGeo, tubeMat));
              }
            }
          }

          if (spA.antipode_id != null && speakerFrames.has(spA.antipode_id)) {
            const sidB = spA.antipode_id;
            const frB = speakerFrames.get(sidB);
            const focusPair =
              (focusIds.length === 2 &&
                ((focusIds[0] === sidA && focusIds[1] === sidB) || (focusIds[0] === sidB && focusIds[1] === sidA))) ||
              focusIds.indexOf(sidA) !== -1 ||
              focusIds.indexOf(sidB) !== -1;
            const roleA = canonicalRole(SPEAKER_PROFILES.get(sidA));
            const keyAnti = `anti:${Math.min(i, store.speakerIndexById.get(sidB) || 0)}:${Math.max(i, store.speakerIndexById.get(sidB) || 0)}`;
            if (frB && frB.present && (focusPair || roleA === "contrarian") && !drawnBridges.has(keyAnti)) {
              drawnBridges.add(keyAnti);
              const pA = new THREE.Vector3(frA.x, frA.y, frA.z);
              const pB = new THREE.Vector3(frB.x, frB.y, frB.z);
              const mid = new THREE.Vector3().lerpVectors(pA, pB, 0.5);
              mid.y += Math.min(0.68, pA.distanceTo(pB) * 0.18);
              const curve = new THREE.QuadraticBezierCurve3(pA, mid, pB);
              const pts = curve.getPoints(20);
              const geo = new THREE.BufferGeometry().setFromPoints(pts);
              const mat = new THREE.LineDashedMaterial({
                color: siennaCol,
                dashSize: 0.16,
                gapSize: 0.09,
                transparent: true,
                opacity: focusPair ? 0.88 : 0.48,
              });
              const line = new THREE.Line(geo, mat);
              line.computeLineDistances();
              hyphaeGroup.add(line);
            }
          }
        }
      }
    }

    function syncCameraFromOrbit() {
      if (!camera) return;
      orbit.polar = clamp(orbit.polar, 0.08, Math.PI * 0.47);
      orbit.distance = clamp(orbit.distance, 4.5, 28.0);
      const sinP = Math.sin(orbit.polar);
      camera.position.set(
        orbit.target.x + orbit.distance * sinP * Math.cos(orbit.azimuth),
        orbit.target.y + orbit.distance * Math.cos(orbit.polar),
        orbit.target.z + orbit.distance * sinP * Math.sin(orbit.azimuth)
      );
      camera.lookAt(orbit.target);
    }

    function applyCameraPreset(preset) {
      cameraPreset = preset === "top" || preset === "follow" ? preset : "iso";
      if (cameraPreset === "top") {
        orbit.polar = 0.12;
        orbit.distance = 14.5;
      } else if (cameraPreset === "iso") {
        orbit.azimuth = 0.78;
        orbit.polar = 0.84;
        orbit.distance = 13.6;
        if (THREE) orbit.target.set(0, 0.85, 0);
      } else if (cameraPreset === "follow") {
        orbit.polar = 0.72;
        orbit.distance = 8.4;
      }
      syncCameraFromOrbit();
      renderHudAndRail();
    }

    function updateProjectedLabels(speakerFrames) {
      if (!isVisible) return;
      const w = canvas.clientWidth || 800;
      const h = canvas.clientHeight || 500;
      const st = store.getState();
      const focusIds = st.focus || [];
      const htmlParts = [];

      function project3D(x, y, z) {
        if (backendMode === "webgl" && camera && THREE) {
          const v = new THREE.Vector3(x, y, z);
          v.project(camera);
          if (v.z > 1) return null;
          return { x: (v.x * 0.5 + 0.5) * w, y: (-v.y * 0.5 + 0.5) * h };
        }
        const scale = Math.min(w, h) * 0.4 / Math.max(halfExt, 3.0);
        return { x: w * 0.5 + x * scale, y: h * 0.5 + z * scale };
      }

      for (let b = 0; b < B; b++) {
        const bc = basinCoords[b];
        const y = sampleDynamicSurfaceY(bc.x, bc.z, bc.surfaceY, currentBasinStrengths, lastClockSec) + 0.22;
        const pt = project3D(bc.x, y, bc.z);
        if (!pt || pt.x < 40 || pt.x > w - 40 || pt.y < 52 || pt.y > h - 105) continue;
        const dVal = currentBasinStrengths[b] || 0;
        const ink = basinHex(b, theme);
        const isSel = st.basinFocus === bc.id;
        htmlParts.push(
          `<button type="button" class="journey-proj-label is-basin${isSel ? " is-focused" : ""}" style="left:${pt.x.toFixed(1)}px;top:${pt.y.toFixed(1)}px;border-left-color:${ink};" data-focus-basin="${esc(bc.id)}">${esc(trunc(bc.label, 18))} <span style="color:${ink};">V -${dVal.toFixed(2)}</span></button>`
        );
      }

      for (let i = 0; i < N; i++) {
        const sid = speakerIds[i];
        const fr = speakerFrames.get(sid);
        if (!fr || !fr.present) continue;
        const isFocus = focusIds.indexOf(sid) !== -1;
        const isHover = st.hoveredSpeaker === sid;
        if (!isFocus && !isHover && N > 10) continue;
        const pt = project3D(fr.x, fr.y + 0.36, fr.z);
        if (!pt || pt.x < 28 || pt.x > w - 28 || pt.y < 52 || pt.y > h - 105) continue;
        const sp = speakerById.get(sid) || {};
        const roleKey = canonicalRole(SPEAKER_PROFILES.get(sid));
        const ink = roleHex(roleKey, theme);
        htmlParts.push(
          `<button type="button" class="journey-proj-label${isFocus ? " is-focused" : ""}${fr.spoken ? "" : " is-silent"}" style="left:${pt.x.toFixed(1)}px;top:${pt.y.toFixed(1)}px;" data-focus-speaker="${esc(sid)}"><span class="journey-proj-dot" style="background:${ink};"></span>${esc(trunc(sp.short_name || sp.name || sid, 14))}</button>`
        );
      }

      labelsLayer.innerHTML = htmlParts.join("");
    }

    function renderFallback2D(tFloat, speakerFrames, clockSec) {
      if (!ctx2d) return;
      const w = canvas.clientWidth || 800;
      const h = canvas.clientHeight || 500;
      const dpr = Math.min(global.devicePixelRatio || 1, 2);
      if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
        canvas.width = Math.round(w * dpr);
        canvas.height = Math.round(h * dpr);
      }
      ctx2d.setTransform(dpr, 0, 0, dpr, 0, 0);
      const pal = PALETTE[theme];
      ctx2d.fillStyle = pal.paper;
      ctx2d.fillRect(0, 0, w, h);

      const scale = Math.min(w, h) * 0.4 / Math.max(halfExt, 3.0);
      const toScreen = (x, z) => ({ x: w * 0.5 + x * scale, y: h * 0.5 + z * scale });
      fallbackEntities = [];

      for (let b = 0; b < B; b++) {
        const bc = basinCoords[b];
        const pt = toScreen(bc.x, bc.z);
        const s = currentBasinStrengths[b] || 0.2;
        const rad = bc.radius * scale * (0.65 + s * 0.55);
        const ink = basinHex(b, theme);
        const grad = ctx2d.createRadialGradient(pt.x, pt.y, 4, pt.x, pt.y, rad);
        grad.addColorStop(0, ink + "38");
        grad.addColorStop(1, ink + "00");
        ctx2d.fillStyle = grad;
        ctx2d.beginPath();
        ctx2d.arc(pt.x, pt.y, rad, 0, Math.PI * 2);
        ctx2d.fill();

        if (showContours) {
          ctx2d.strokeStyle = ink;
          ctx2d.globalAlpha = 0.35 + s * 0.4;
          ctx2d.lineWidth = 1.2;
          ctx2d.beginPath();
          ctx2d.arc(pt.x, pt.y, rad * 0.58, 0, Math.PI * 2);
          ctx2d.stroke();
          ctx2d.globalAlpha = 1;
        }
        fallbackEntities.push({ kind: "basin", id: bc.id, x: pt.x, y: pt.y, r: Math.max(22, rad * 0.55) });
      }

      const maxIdx = Math.min(T - 1, Math.floor(tFloat));
      if (showVeins && T >= 2) {
        for (let i = 0; i < N; i++) {
          const sid = speakerIds[i];
          const fr = speakerFrames.get(sid);
          if (!fr || !fr.present) continue;
          const roleKey = canonicalRole(SPEAKER_PROFILES.get(sid));
          ctx2d.strokeStyle = roleHex(roleKey, theme);
          ctx2d.globalAlpha = 0.5;
          ctx2d.lineWidth = 2 + fr.pull * 2.5;
          ctx2d.beginPath();
          let started = false;
          for (let t = 0; t <= maxIdx; t++) {
            const spSt = store.getSpeakerStateAt(t, sid);
            if (!isPresent(spSt)) continue;
            const p = getPos(spSt);
            const pt = toScreen(num(p[0], 0), num(p[2], 0));
            if (!started) {
              ctx2d.moveTo(pt.x, pt.y);
              started = true;
            } else {
              ctx2d.lineTo(pt.x, pt.y);
            }
          }
          const head = toScreen(fr.x, fr.z);
          if (started) ctx2d.lineTo(head.x, head.y);
          ctx2d.stroke();
          ctx2d.globalAlpha = 1;
        }
      }

      if (showHyphae) {
        for (let i = 0; i < N; i++) {
          const sid = speakerIds[i];
          const fr = speakerFrames.get(sid);
          if (!fr || !fr.present) continue;
          const pA = toScreen(fr.x, fr.z);
          for (let b = 0; b < B; b++) {
            const wgt = fr.weights[b] || 0;
            if (wgt < 0.2) continue;
            const pB = toScreen(basinCoords[b].x, basinCoords[b].z);
            ctx2d.strokeStyle = basinHex(b, theme);
            ctx2d.globalAlpha = 0.38 * wgt;
            ctx2d.lineWidth = 1.2;
            ctx2d.beginPath();
            ctx2d.moveTo(pA.x, pA.y);
            ctx2d.quadraticCurveTo((pA.x + pB.x) * 0.5, (pA.y + pB.y) * 0.5 - 12, pB.x, pB.y);
            ctx2d.stroke();
          }
          ctx2d.globalAlpha = 1;
        }
      }

      const animT = reducedMotion ? 0 : clockSec;
      for (let i = 0; i < N; i++) {
        const sid = speakerIds[i];
        const fr = speakerFrames.get(sid);
        if (!fr || !fr.present) continue;
        const prof = SPEAKER_PROFILES.get(sid) || {};
        const roleKey = canonicalRole(prof);
        const ink = roleHex(roleKey, theme);
        const pt = toScreen(fr.x, fr.z);
        const baseR = 13 + fr.pull * 4;
        const pullAng = Math.atan2(fr.pullDir[2], fr.pullDir[0]);
        const velAng = Math.atan2(fr.velDir[2], fr.velDir[0]);

        ctx2d.beginPath();
        const steps = 40;
        for (let sIdx = 0; sIdx <= steps; sIdx++) {
          const ang = (sIdx / steps) * Math.PI * 2;
          const wave = Math.sin(ang * 3 + animT * 1.8 + i) * 2.1;
          const pullLobe = Math.pow(Math.max(0, Math.cos(ang - pullAng)), 4) * fr.pullStrength * 11;
          const velLobe = Math.pow(Math.max(0, Math.cos(ang - velAng)), 3) * fr.velMag * 6;
          const starLobe = roleKey === "orthogonal" ? Math.pow(0.5 + 0.5 * Math.cos(ang * 5 + i), 2.5) * 6 : 0;
          const rad = baseR + wave + pullLobe + velLobe + starLobe;
          const px = pt.x + Math.cos(ang) * rad;
          const py = pt.y + Math.sin(ang) * rad;
          if (sIdx === 0) ctx2d.moveTo(px, py);
          else ctx2d.lineTo(px, py);
        }
        ctx2d.closePath();
        ctx2d.fillStyle = ink;
        ctx2d.globalAlpha = fr.spoken ? 0.52 : 0.18;
        ctx2d.fill();
        ctx2d.globalAlpha = fr.spoken ? 0.92 : 0.65;
        ctx2d.lineWidth = fr.spoken ? 1.8 : 1.3;
        if (!fr.spoken) ctx2d.setLineDash([3, 3]);
        ctx2d.strokeStyle = ink;
        ctx2d.stroke();
        ctx2d.setLineDash([]);
        ctx2d.globalAlpha = 1;

        ctx2d.beginPath();
        ctx2d.arc(pt.x, pt.y, 4.2, 0, Math.PI * 2);
        ctx2d.fillStyle = ink;
        ctx2d.fill();

        fallbackEntities.push({ kind: "speaker", id: sid, x: pt.x, y: pt.y, r: baseR + 6 });
      }
    }

    function updateSceneFrame(clockSec) {
      lastClockSec = clockSec;
      const st = store.getState();
      const tFloat = clamp(st.time.roundFloat, 0, Math.max(0, T - 1));
      currentBasinStrengths = computeLiveBasinStrengths(tFloat);

      const speakerFrames = new Map();
      for (let i = 0; i < N; i++) {
        const sid = speakerIds[i];
        const fr = sampleSpeakerFrame(sid, tFloat, currentBasinStrengths, clockSec);
        if (fr) speakerFrames.set(sid, fr);
      }

      if (backendMode === "webgl" && renderer && scene && camera) {
        updateDynamicTerrain(currentBasinStrengths, clockSec);

        const focusIds = subsetSelectedIds.size > 0 ? Array.from(subsetSelectedIds) : st.focus || [];
        for (let i = 0; i < N; i++) {
          const sid = speakerIds[i];
          const entry = amoebaEntries.get(sid);
          const fr = speakerFrames.get(sid);
          if (!entry || !fr) continue;
          entry.lastFrame = fr;
          entry.container.visible = fr.present;
          if (!fr.present) continue;

          entry.container.position.set(fr.x, fr.y, fr.z);
          const isFocus = focusIds.indexOf(sid) !== -1;
          const isDim = focusIds.length > 0 && !isFocus;
          const sc = (isFocus ? 1.18 : 0.94 + fr.pull * 0.22) * (fr.spoken ? 1.0 : 0.92);
          entry.container.scale.setScalar(sc);

          const u = entry.uniforms;
          u.uTime.value = clockSec;
          u.uVelDir.value.set(fr.velDir[0], fr.velDir[1], fr.velDir[2]);
          u.uVelMag.value = fr.velMag;
          u.uPullDir.value.set(fr.pullDir[0], fr.pullDir[1], fr.pullDir[2]);
          u.uPullStrength.value = fr.pullStrength;
          u.uSecondPullDir.value.set(fr.secPullDir[0], fr.secPullDir[1], fr.secPullDir[2]);
          u.uSecondPullStrength.value = fr.secPullStrength;
          u.uSpoken.value = fr.spoken ? 1.0 : 0.0;
          u.uFocusBoost.value = isFocus ? 1.0 : isDim ? -0.5 : 0.0;
          u.uOpacity.value = isDim ? 0.34 : 0.9;
          u.uReducedMotion.value = reducedMotion ? 1.0 : 0.0;

          entry.nucleusMesh.material.opacity = isDim ? 0.28 : fr.spoken ? 0.9 : 0.3;
          entry.anchorRing.material.opacity = isDim ? 0.16 : fr.spoken ? 0.65 : 0.25;
          entry.ghostRing.visible = !fr.spoken;
        }

        rebuildVeinsAndHyphae(tFloat, speakerFrames, currentBasinStrengths, clockSec);

        for (let v = 0; v < veinMaterials.length; v++) {
          veinMaterials[v].uniforms.uTime.value = clockSec;
          veinMaterials[v].uniforms.uReducedMotion.value = reducedMotion ? 1.0 : 0.0;
        }

        if (pivotWaveMesh) {
          const rIdx = clamp(Math.round(tFloat), 0, Math.max(0, T - 1));
          const rObj = ROUNDS[rIdx];
          if (rObj && rObj.is_pivot && Array.isArray(rObj.centroid_3d)) {
            const cx = num(rObj.centroid_3d[0], 0);
            const cz = num(rObj.centroid_3d[2], 0);
            const cy = sampleDynamicSurfaceY(cx, cz, num(rObj.centroid_surface_y, 0.4), currentBasinStrengths, clockSec) + 0.08;
            const wavePhase = reducedMotion ? 0.45 : (clockSec * 0.55) % 1.0;
            pivotWaveMesh.visible = true;
            pivotWaveMesh.position.set(cx, cy, cz);
            pivotWaveMesh.scale.setScalar(0.8 + wavePhase * 3.8);
            pivotWaveMesh.material.opacity = (1.0 - wavePhase) * 0.72;
          } else {
            pivotWaveMesh.visible = false;
          }
        }

        if (cameraPreset === "follow" && focusIds.length > 0 && !orbit.dragging) {
          const targetFr = speakerFrames.get(focusIds[0]);
          if (targetFr && targetFr.present) {
            orbit.target.lerp(new THREE.Vector3(targetFr.x, targetFr.y, targetFr.z), 0.12);
            syncCameraFromOrbit();
          }
        }

        renderer.render(scene, camera);
      } else {
        renderFallback2D(tFloat, speakerFrames, clockSec);
      }

      updateProjectedLabels(speakerFrames);
    }

    function applyTheme(nextTheme) {
      theme = nextTheme === "dusk" ? "dusk" : "daylight";
      hostEl.dataset.journeyTheme = theme;
      themeBtn.setAttribute("aria-pressed", theme === "dusk" ? "true" : "false");
      themeBtn.textContent = theme === "dusk" ? "☀ Daylight" : "☾ Dusk";

      if (backendMode === "webgl" && THREE && scene) {
        const pal = PALETTE[theme];
        scene.background = new THREE.Color(pal.paper);
        scene.fog = new THREE.FogExp2(pal.paper, pal.fogDensity);
        if (hemiLight) {
          hemiLight.color.set(pal.hemiSky);
          hemiLight.groundColor.set(pal.hemiGround);
        }
        if (keyLight) keyLight.color.set(pal.keyLight);
        if (rimLight) rimLight.color.set(pal.rimLight);

        if (drapedGridLine && drapedGridLine.material) {
          drapedGridLine.material.color.set(pal.gridMajor);
          drapedGridLine.material.opacity = theme === "dusk" ? 0.34 : 0.36;
        }
        lastContourBuildKey = "";

        amoebaEntries.forEach((entry) => {
          const baseCol = new THREE.Color(roleHex(entry.roleKey, theme));
          const rimCol = baseCol.clone().lerp(new THREE.Color(theme === "dusk" ? "#f5f1e8" : "#ffffff"), 0.36);
          const coreCol = baseCol.clone().lerp(new THREE.Color(theme === "dusk" ? "#151412" : "#1e1b18"), 0.25);
          entry.uniforms.uBaseColor.value.copy(baseCol);
          entry.uniforms.uRimColor.value.copy(rimCol);
          entry.uniforms.uCoreColor.value.copy(coreCol);
          entry.nucleusMesh.material.color.copy(baseCol);
          entry.nucleusMesh.material.emissive.copy(baseCol);
          entry.anchorRing.material.color.copy(rimCol);
          entry.ghostRing.material.color.copy(baseCol);
          if (entry.chairAura) entry.chairAura.material.color.copy(baseCol);
        });

        basinRingEntries.forEach((entry) => {
          const col = new THREE.Color(basinHex(entry.bIdx, theme));
          entry.outerRing.material.color.copy(col);
          entry.innerRing.material.color.copy(col);
        });
        if (pivotWaveMesh) pivotWaveMesh.material.color.set(pal.ochre);

        lastVeinBuildKey = "";
        rebuildContours();
      }

      renderHudAndRail();
      if (dossierOpen) renderDossier();
    }

    function syncReducedMotionUniforms() {
      amoebaEntries.forEach((entry) => {
        entry.uniforms.uReducedMotion.value = reducedMotion ? 1.0 : 0.0;
      });
      veinMaterials.forEach((m) => {
        m.uniforms.uReducedMotion.value = reducedMotion ? 1.0 : 0.0;
      });
    }

    function resize() {
      if (!isVisible) return;
      const w = Math.max(120, canvasHost.clientWidth || hostEl.clientWidth || 800);
      const h = Math.max(120, canvasHost.clientHeight || hostEl.clientHeight || 500);
      if (backendMode === "webgl" && renderer && camera) {
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h, false);
        syncCameraFromOrbit();
      }
      updateSceneFrame(lastClockSec);
    }

    const okWebgl = initWebGL();
    if (!okWebgl) {
      backendMode = "canvas2d";
      ctx2d = canvas.getContext ? canvas.getContext("2d") : null;
      fallbackBadge.hidden = false;
    }

    const raycaster = THREE ? new THREE.Raycaster() : null;
    const ndc = THREE ? new THREE.Vector2() : null;

    function pickAt(clientX, clientY) {
      const rect = canvas.getBoundingClientRect();
      const lx = clientX - rect.left;
      const ly = clientY - rect.top;
      if (backendMode === "webgl" && raycaster && camera) {
        ndc.x = (lx / Math.max(1, rect.width)) * 2 - 1;
        ndc.y = -(ly / Math.max(1, rect.height)) * 2 + 1;
        raycaster.setFromCamera(ndc, camera);
        const spkHits = raycaster.intersectObjects(amoebaPickMeshes, false);
        if (spkHits.length > 0 && spkHits[0].object.userData.speakerId !== undefined) {
          return { kind: "speaker", id: spkHits[0].object.userData.speakerId };
        }
        const basinHits = raycaster.intersectObjects(basinPickMeshes, false);
        if (basinHits.length > 0 && basinHits[0].object.userData.basinId !== undefined) {
          return { kind: "basin", id: basinHits[0].object.userData.basinId };
        }
        return null;
      }
      for (let i = fallbackEntities.length - 1; i >= 0; i--) {
        const ent = fallbackEntities[i];
        if (Math.hypot(lx - ent.x, ly - ent.y) <= ent.r) {
          return { kind: ent.kind, id: ent.id };
        }
      }
      return null;
    }

    canvas.addEventListener("pointerdown", (e) => {
      orbit.dragging = e.button === 0 && !e.shiftKey;
      orbit.panning = e.button === 2 || (e.button === 0 && e.shiftKey);
      orbit.lastX = e.clientX;
      orbit.lastY = e.clientY;
      orbit.downX = e.clientX;
      orbit.downY = e.clientY;
      orbit.movedDist = 0;
      if (canvas.setPointerCapture) {
        try {
          canvas.setPointerCapture(e.pointerId);
        } catch (_err) {}
      }
    });

    canvas.addEventListener("pointermove", (e) => {
      if (orbit.dragging || orbit.panning) {
        const dx = e.clientX - orbit.lastX;
        const dy = e.clientY - orbit.lastY;
        orbit.lastX = e.clientX;
        orbit.lastY = e.clientY;
        orbit.movedDist += Math.hypot(dx, dy);
        if (backendMode === "webgl" && THREE) {
          if (orbit.dragging) {
            orbit.azimuth -= dx * 0.0065;
            orbit.polar = clamp(orbit.polar - dy * 0.0055, 0.08, Math.PI * 0.47);
          } else if (orbit.panning) {
            const right = new THREE.Vector3(-Math.sin(orbit.azimuth), 0, Math.cos(orbit.azimuth));
            const fwd = new THREE.Vector3(-Math.cos(orbit.azimuth), 0, -Math.sin(orbit.azimuth));
            orbit.target.addScaledVector(right, -dx * 0.012);
            orbit.target.addScaledVector(fwd, dy * 0.012);
          }
          syncCameraFromOrbit();
        }
        tooltipEl.hidden = true;
        return;
      }

      const hit = pickAt(e.clientX, e.clientY);
      const rect = canvas.getBoundingClientRect();
      if (hit && hit.kind === "speaker") {
        store.setHoverSpeaker(hit.id);
        const rIdx = store.getState().time.now;
        const sp = speakerById.get(hit.id) || {};
        const spSt = store.getSpeakerStateAt(rIdx, hit.id);
        tooltipEl.innerHTML = `
          <div class="journey-tt-name">${esc(sp.name || hit.id)}</div>
          <div class="journey-tt-meta">${isSpoken(spSt) ? "Spoken" : "Silent ghost"} · pull ${fmt(spSt ? spSt.pull : 0, 2)} · click to open dossier</div>
          ${spSt && spSt.quote ? `<div class="journey-tt-quote">“${esc(trunc(spSt.quote, 120))}”</div>` : ""}
        `;
        tooltipEl.style.left = `${clamp(e.clientX - rect.left + 14, 12, Math.max(12, rect.width - 280))}px`;
        tooltipEl.style.top = `${clamp(e.clientY - rect.top - 10, 12, Math.max(12, rect.height - 110))}px`;
        tooltipEl.hidden = false;
        canvas.style.cursor = "pointer";
      } else if (hit && hit.kind === "basin") {
        store.setHoverSpeaker(null);
        const bc = basinCoords.find((b) => b.id === hit.id);
        if (bc) {
          tooltipEl.innerHTML = `
            <div class="journey-tt-name">${esc(bc.label)}</div>
            <div class="journey-tt-meta">Live Attractor ${Math.round((currentBasinStrengths[bc.idx] || 0) * 100)}% · click to inspect well</div>
          `;
          tooltipEl.style.left = `${clamp(e.clientX - rect.left + 14, 12, Math.max(12, rect.width - 280))}px`;
          tooltipEl.style.top = `${clamp(e.clientY - rect.top - 10, 12, Math.max(12, rect.height - 90))}px`;
          tooltipEl.hidden = false;
          canvas.style.cursor = "pointer";
        }
      } else {
        store.setHoverSpeaker(null);
        tooltipEl.hidden = true;
        canvas.style.cursor = "grab";
      }
    });

    canvas.addEventListener("pointerup", (e) => {
      const wasClick = orbit.movedDist < 6;
      orbit.dragging = false;
      orbit.panning = false;
      if (wasClick) {
        const hit = pickAt(e.clientX, e.clientY);
        if (hit && hit.kind === "speaker") {
          store.commitSpeakerFocus(hit.id, Boolean(e.shiftKey));
          setDossierOpen(true);
        } else if (hit && hit.kind === "basin") {
          store.commitBasinFocus(hit.id);
          setDossierOpen(true);
        }
      }
    });

    canvas.addEventListener("pointerleave", () => {
      tooltipEl.hidden = true;
      store.setHoverSpeaker(null);
    });

    canvas.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        orbit.distance = clamp(orbit.distance * Math.exp(e.deltaY * 0.001), 4.5, 28.0);
        syncCameraFromOrbit();
      },
      { passive: false }
    );
    canvas.addEventListener("contextmenu", (e) => e.preventDefault());

    function applyLiveDelta(delta) {
      if (!delta || delta.round_id == null) return;
      liveDeltaNote = `Live stream R${delta.round_id} · spread ${fmt(delta.telemetry && delta.telemetry.spread, 2)} · ${delta.warmup ? delta.warmup.phase : "Streaming"}`;
      if (delta.telemetry && delta.telemetry.adaptive) {
        liveStreamAdaptive = delta.telemetry.adaptive;
      }
      if (delta.field && delta.field.helmholtz) {
        liveStreamHelmholtz = delta.field.helmholtz;
        potentialConfigRev += 1;
        lastDepthConfigRev = -1;
        lastContourBuildKey = "";
        lastFlowBuildKey = "";
      }
      if (Array.isArray(delta.intervention_cards) && delta.intervention_cards.length > 0) {
        liveStreamInterventions = liveStreamInterventions.concat(delta.intervention_cards).slice(-8);
      }
      const targetR = clamp(Number(delta.round_id) - 1, 0, Math.max(0, T - 1));
      store.setRound(targetR, false);
      if (isVisible) updateSceneFrame(lastClockSec);
      renderHudAndRail();
    }

    function connectLiveStream(rawInput) {
      const val = String(rawInput || "").trim();
      if (!val) {
        wsStatusEl.textContent = "Enter a session ID or ws:// URL.";
        return;
      }
      disconnectLiveStream();
      let wsUrl = val;
      if (!/^wss?:\/\//i.test(wsUrl)) {
        liveWsSessionId = val;
        const loc = global.location || {};
        const proto = loc.protocol === "https:" ? "wss:" : "ws:";
        const host = loc.host || "127.0.0.1:8765";
        wsUrl = `${proto}//${host}/api/v1/streams/${encodeURIComponent(val)}`;
      } else {
        const mSid = wsUrl.match(/\/api\/v1\/streams\/([^/?#]+)/);
        liveWsSessionId = mSid ? decodeURIComponent(mSid[1]) : null;
      }
      try {
        liveWs = new global.WebSocket(wsUrl);
        liveWsStatus = "Connecting…";
        wsStatusEl.textContent = liveWsStatus;
        liveWs.addEventListener("open", () => {
          liveWsStatus = `Connected (${val})`;
          wsStatusEl.textContent = liveWsStatus;
          renderHudAndRail();
        });
        liveWs.addEventListener("message", (ev) => {
          try {
            applyLiveDelta(JSON.parse(ev.data));
          } catch (_err) {}
        });
        liveWs.addEventListener("error", () => {
          liveWsStatus = "Stream socket error";
          wsStatusEl.textContent = liveWsStatus;
        });
        liveWs.addEventListener("close", () => {
          liveWsStatus = "Disconnected";
          wsStatusEl.textContent = liveWsStatus;
          renderHudAndRail();
        });
      } catch (err) {
        liveWsStatus = `Error: ${err.message}`;
        wsStatusEl.textContent = liveWsStatus;
      }
    }

    function disconnectLiveStream() {
      if (liveWs) {
        try {
          liveWs.close();
        } catch (_err) {}
        liveWs = null;
      }
      liveDeltaNote = "";
      liveStreamHelmholtz = null;
      liveStreamInterventions = [];
      potentialConfigRev += 1;
      lastDepthConfigRev = -1;
      lastContourBuildKey = "";
      lastFlowBuildKey = "";
      liveWsStatus = "Disconnected";
      wsStatusEl.textContent = liveWsStatus;
      renderHudAndRail();
    }

    function toggleLiveDrip() {
      liveDripActive = !liveDripActive;
      dripBtn.setAttribute("aria-pressed", liveDripActive ? "true" : "false");
      if (liveDripActive) {
        if (T > 1 && store.getState().time.roundFloat >= T - 1.01) {
          store.setRound(0, false);
        }
        store.setPlaying(true);
      } else {
        store.setPlaying(false);
      }
      renderHudAndRail();
    }

    hostEl.addEventListener("click", (e) => {
      const target = e.target;
      if (!target || !target.closest) return;

      const peerBtn = target.closest("[data-peer-surface]");
      if (peerBtn && onSwitchSurface) {
        onSwitchSurface(peerBtn.dataset.peerSurface);
        return;
      }

      const camBtn = target.closest("[data-jcam]");
      if (camBtn) {
        applyCameraPreset(camBtn.dataset.jcam);
        return;
      }

      const terBtn = target.closest("[data-jterrain]");
      if (terBtn) {
        store.setTerrainMode(terBtn.dataset.jterrain);
        return;
      }

      const fieldBtn = target.closest("[data-jfield]");
      if (fieldBtn) {
        setFieldMode(fieldBtn.dataset.jfield);
        return;
      }

      const scaleOpt = target.closest("[data-jscale]");
      if (scaleOpt) {
        setPotentialConfig({ mode: scaleOpt.dataset.jscale });
        return;
      }

      if (target.closest("#journey-scale-btn")) {
        scalePanelOpen = !scalePanelOpen;
        if (scalePanel) scalePanel.hidden = !scalePanelOpen;
        if (scaleBtn) scaleBtn.setAttribute("aria-expanded", scalePanelOpen ? "true" : "false");
        if (scalePanelOpen && detectorPanel && !detectorPanel.hidden) {
          detectorPanelOpen = false;
          detectorPanel.hidden = true;
          if (detectorBtn) detectorBtn.setAttribute("aria-expanded", "false");
        }
        return;
      }

      if (target.closest("#journey-scale-close")) {
        scalePanelOpen = false;
        if (scalePanel) scalePanel.hidden = true;
        if (scaleBtn) scaleBtn.setAttribute("aria-expanded", "false");
        return;
      }

      if (target.closest("#journey-detector-btn")) {
        detectorPanelOpen = !detectorPanelOpen;
        if (detectorPanel) detectorPanel.hidden = !detectorPanelOpen;
        if (detectorBtn) detectorBtn.setAttribute("aria-expanded", detectorPanelOpen ? "true" : "false");
        if (detectorPanelOpen) {
          if (scalePanel && !scalePanel.hidden) {
            scalePanelOpen = false;
            scalePanel.hidden = true;
            if (scaleBtn) scaleBtn.setAttribute("aria-expanded", "false");
          }
          if (cliPanel && !cliPanel.hidden) {
            cliPanel.hidden = true;
            if (cliBtn) cliBtn.setAttribute("aria-expanded", "false");
          }
          syncDetectorUi();
        }
        return;
      }

      if (target.closest("#journey-detector-close")) {
        detectorPanelOpen = false;
        if (detectorPanel) detectorPanel.hidden = true;
        if (detectorBtn) detectorBtn.setAttribute("aria-expanded", "false");
        return;
      }

      const detPresetBtn = target.closest("[data-jdet-preset]");
      if (detPresetBtn) {
        setAdaptiveConfig({ preset: detPresetBtn.dataset.jdetPreset });
        return;
      }

      if (target.closest("#journey-subset-clear")) {
        subsetSelectedIds.clear();
        refreshSubsetPhysics();
        return;
      }

      const spdBtn = target.closest("[data-jspeed]");
      if (spdBtn) {
        store.setSpeed(Number(spdBtn.dataset.jspeed));
        return;
      }

      const seekBtn = target.closest("[data-seek-round]");
      if (seekBtn) {
        store.setRound(Number(seekBtn.dataset.seekRound), true);
        return;
      }

      const cmpBtn = target.closest("[data-compare-speaker]");
      if (cmpBtn) {
        const raw = cmpBtn.dataset.compareSpeaker;
        store.commitSpeakerFocus(Number.isNaN(Number(raw)) ? raw : Number(raw), true);
        return;
      }

      const spkBtn = target.closest("[data-focus-speaker]");
      if (spkBtn) {
        const raw = spkBtn.dataset.focusSpeaker;
        store.commitSpeakerFocus(Number.isNaN(Number(raw)) ? raw : Number(raw), Boolean(e.shiftKey));
        setDossierOpen(true);
        return;
      }

      const basinBtn = target.closest("[data-focus-basin]");
      if (basinBtn) {
        const raw = basinBtn.dataset.focusBasin;
        store.commitBasinFocus(Number.isNaN(Number(raw)) ? raw : Number(raw));
        setDossierOpen(true);
      }
    });

    optVeinsBtn.addEventListener("click", () => {
      showVeins = !showVeins;
      optVeinsBtn.setAttribute("aria-pressed", showVeins ? "true" : "false");
      lastVeinBuildKey = "";
    });

    optHyphaeBtn.addEventListener("click", () => {
      showHyphae = !showHyphae;
      optHyphaeBtn.setAttribute("aria-pressed", showHyphae ? "true" : "false");
      lastVeinBuildKey = "";
    });

    optContoursBtn.addEventListener("click", () => {
      showContours = !showContours;
      optContoursBtn.setAttribute("aria-pressed", showContours ? "true" : "false");
      rebuildContours();
    });

    if (optFlowBtn) {
      optFlowBtn.addEventListener("click", () => {
        setShowFlow(!showFlow);
      });
    }

    themeBtn.addEventListener("click", () => {
      applyTheme(theme === "daylight" ? "dusk" : "daylight");
    });

    dossierBtn.addEventListener("click", () => setDossierOpen(!dossierOpen));
    dossierCloseBtn.addEventListener("click", () => setDossierOpen(false));
    clearFocusBtn.addEventListener("click", () => {
      store.clearFocus();
      if (dossierOpen) renderDossier();
    });

    prevBtn.addEventListener("click", () => {
      const cur = store.getState().time.now;
      store.setRound(Math.max(0, cur - 1), true);
    });
    nextBtn.addEventListener("click", () => {
      const cur = store.getState().time.now;
      store.setRound(Math.min(Math.max(0, T - 1), cur + 1), true);
    });
    playBtn.addEventListener("click", () => {
      liveDripActive = false;
      dripBtn.setAttribute("aria-pressed", "false");
      store.togglePlay();
    });

    scrubber.addEventListener("input", () => {
      liveDripActive = false;
      dripBtn.setAttribute("aria-pressed", "false");
      syncSliderCssVars();
      store.setRound(Number(scrubber.value), true);
    });

    dripBtn.addEventListener("click", toggleLiveDrip);
    wsToggleBtn.addEventListener("click", () => {
      const nextOpen = wsPopover.hidden;
      wsPopover.hidden = !nextOpen;
      wsToggleBtn.setAttribute("aria-expanded", nextOpen ? "true" : "false");
    });
    wsConnectBtn.addEventListener("click", () => connectLiveStream(wsSessionInput.value));
    wsDisconnectBtn.addEventListener("click", disconnectLiveStream);

    let lastDossierRound = -1;
    store.subscribe((st, changeMeta) => {
      if (changeMeta && changeMeta.playingTick && !changeMeta.journeySelfTick) {
        lastExternalPlayTickTs = performance.now();
      }
      if (!isVisible) return;
      if (changeMeta && changeMeta.terrainModeChanged) {
        lastVeinBuildKey = "";
        rebuildContours();
      }
      if (changeMeta && changeMeta.focusChanged) {
        lastVeinBuildKey = "";
      }
      if (!st.isPlaying && liveDripActive) {
        liveDripActive = false;
        dripBtn.setAttribute("aria-pressed", "false");
      }
      if (!(changeMeta && changeMeta.hoverOnly)) {
        renderHudAndRail();
        if (dossierOpen && (!changeMeta || !changeMeta.playingTick || st.time.now !== lastDossierRound)) {
          lastDossierRound = st.time.now;
          renderDossier();
        }
      }
    });

    const ro = typeof ResizeObserver === "function" ? new ResizeObserver(() => resize()) : null;
    if (ro) ro.observe(canvasHost);

    let rafId = null;
    let lastFrameMs = performance.now();
    let clockSec = 0;

    function tick(nowMs) {
      if (!isVisible) {
        rafId = null;
        return;
      }
      rafId = global.requestAnimationFrame(tick);
      const dt = Math.min(0.05, Math.max(0.001, (nowMs - lastFrameMs) / 1000));
      lastFrameMs = nowMs;
      if (!reducedMotion) {
        clockSec += dt;
      }

      const st = store.getState();
      if (st.isPlaying && T > 1 && nowMs - lastExternalPlayTickTs > 140) {
        const rate = liveDripActive ? 0.42 : 0.65;
        const nextR = st.time.roundFloat + dt * rate * st.speedMult;
        if (nextR >= T - 1) {
          liveDripActive = false;
          dripBtn.setAttribute("aria-pressed", "false");
          store.setRound(T - 1, true);
        } else {
          store.setRound(nextR, false, { playingTick: true, journeySelfTick: true });
        }
      }

      updateSceneFrame(clockSec);
    }

    function show() {
      isVisible = true;
      hostEl.hidden = false;
      renderHudAndRail();
      if (dossierOpen) renderDossier();
      resize();
      if (rafId === null) {
        lastFrameMs = performance.now();
        rafId = global.requestAnimationFrame(tick);
      }
    }

    function hide() {
      isVisible = false;
      hostEl.hidden = true;
      if (rafId !== null) {
        global.cancelAnimationFrame(rafId);
        rafId = null;
      }
    }

    if (depthSlider) {
      depthSlider.addEventListener("input", () => {
        setPotentialConfig({ depthScale: Number(depthSlider.value) });
        syncCliPanel();
      });
    }
    if (contrastInlineSlider) {
      contrastInlineSlider.addEventListener("input", () => {
        setPotentialConfig({ contrast: Number(contrastInlineSlider.value) });
        syncCliPanel();
      });
    }
    if (contrastSlider) {
      contrastSlider.addEventListener("input", () => {
        setPotentialConfig({ contrast: Number(contrastSlider.value) });
        syncCliPanel();
      });
    }
    if (pullSlider) {
      pullSlider.addEventListener("input", () => {
        setPotentialConfig({ pullScale: Number(pullSlider.value) });
        syncCliPanel();
      });
    }
    if (alphaSlider) {
      alphaSlider.addEventListener("input", () => {
        setPotentialConfig({ alpha: Number(alphaSlider.value) });
        syncCliPanel();
      });
    }

    if (detAlphaSlider) {
      detAlphaSlider.addEventListener("input", () => {
        setAdaptiveConfig({ alpha: Number(detAlphaSlider.value) });
      });
    }

    if (detPriorSelect) {
      detPriorSelect.addEventListener("change", () => {
        setAdaptiveConfig({ domainPrior: detPriorSelect.value });
      });
    }

    hostEl.addEventListener("change", (e) => {
      const cb = e.target && e.target.closest ? e.target.closest("[data-subset-speaker]") : null;
      if (!cb) return;
      const raw = cb.dataset.subsetSpeaker;
      const sid = Number.isNaN(Number(raw)) ? raw : Number(raw);
      if (cb.checked) subsetSelectedIds.add(sid);
      else subsetSelectedIds.delete(sid);
      refreshSubsetPhysics();
    });

    const cliBtn = hostEl.querySelector("#journey-cli-btn");
    const cliPanel = hostEl.querySelector("#journey-cli-panel");
    const cliClose = hostEl.querySelector("#journey-cli-close");
    const cliCmdEl = hostEl.querySelector("#journey-cli-cmd");
    const copyCliBtn = hostEl.querySelector("#journey-copy-cli");
    const dlCsvBtn = hostEl.querySelector("#journey-dl-csv");
    const dlBundleBtn = hostEl.querySelector("#journey-dl-bundle");
    const backAtlasLink = hostEl.querySelector("#journey-back-atlas");

    if (backAtlasLink && global.location && /^https?:$/i.test(global.location.protocol)) {
      backAtlasLink.hidden = false;
    }

    function buildJourneyCliCommand() {
      let base =
        (typeof store.buildCliCommand === "function" ? store.buildCliCommand() : "") ||
        meta.cli_command ||
        "klens ui <transcript.json>";
      const parts = [base];
      if (!/--surface\b/.test(base)) parts.push("--surface journey");
      if (potentialMode !== "log" && !/--potential-mode\b/.test(base)) parts.push(`--potential-mode ${potentialMode}`);
      if (Math.abs(depthScaleMult - 1.0) > 0.01 && !/--potential-depth\b/.test(base)) parts.push(`--potential-depth ${depthScaleMult.toFixed(2)}`);
      if (potentialMode === "log" && Math.abs(boltzmannAlpha - 4.0) > 0.05 && !/--potential-alpha\b/.test(base)) parts.push(`--potential-alpha ${boltzmannAlpha.toFixed(1)}`);
      if (theme === "dusk" && !/--ui-theme\b/.test(base)) parts.push("--ui-theme dusk");
      return parts.join(" ");
    }

    function syncCliPanel() {
      if (cliCmdEl) cliCmdEl.textContent = buildJourneyCliCommand();
    }

    function triggerDownload(filename, mime, text) {
      const blob = new Blob([text], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }

    if (cliBtn && cliPanel) {
      cliBtn.addEventListener("click", () => {
        const nextOpen = cliPanel.hidden;
        cliPanel.hidden = !nextOpen;
        cliBtn.setAttribute("aria-expanded", nextOpen ? "true" : "false");
        if (nextOpen && scalePanel && !scalePanel.hidden) {
          scalePanel.hidden = true;
          if (scaleBtn) scaleBtn.setAttribute("aria-expanded", "false");
        }
        if (nextOpen) syncCliPanel();
      });
    }
    if (cliClose && cliPanel && cliBtn) {
      cliClose.addEventListener("click", () => {
        cliPanel.hidden = true;
        cliBtn.setAttribute("aria-expanded", "false");
      });
    }
    if (copyCliBtn) {
      copyCliBtn.addEventListener("click", () => {
        const cmd = buildJourneyCliCommand();
        if (global.navigator && global.navigator.clipboard && global.navigator.clipboard.writeText) {
          global.navigator.clipboard.writeText(cmd).catch(() => {});
        }
        copyCliBtn.textContent = "Copied";
        setTimeout(() => { copyCliBtn.textContent = "Copy CLI"; }, 1400);
      });
    }
    if (dlCsvBtn) {
      dlCsvBtn.addEventListener("click", () => {
        const cols = ["round_id", "active_count", "lambda_2", "k_star", "spread_D", "rate_r", "regime", "topological_state", "is_pivot", "nearest_basin_label"];
        const rows = [cols.join(",")];
        for (let i = 0; i < ROUNDS.length; i++) {
          const r = ROUNDS[i] || {};
          rows.push(cols.map((k) => JSON.stringify(r[k] == null ? "" : r[k])).join(","));
        }
        triggerDownload(`${(meta.title || "klens").toLowerCase().replace(/[^a-z0-9]+/g, "_")}_telemetry.csv`, "text/csv;charset=utf-8", rows.join("\n"));
      });
    }
    if (dlBundleBtn) {
      dlBundleBtn.addEventListener("click", () => {
        triggerDownload(`${(meta.title || "klens").toLowerCase().replace(/[^a-z0-9]+/g, "_")}.klens.json`, "application/json;charset=utf-8", JSON.stringify(bundle, null, 2));
      });
    }

    // Apply CLI / server initial options (window.__KLENS_JOURNEY_OPTS__ + URL query params)
    (function applyBootOptions() {
      const boot = (global.__KLENS_JOURNEY_OPTS__ && typeof global.__KLENS_JOURNEY_OPTS__ === "object")
        ? Object.assign({}, global.__KLENS_JOURNEY_OPTS__)
        : {};
      try {
        const sp = new URLSearchParams((global.location && global.location.search) || "");
        if (sp.get("potential_mode")) boot.potentialMode = sp.get("potential_mode");
        if (sp.get("potential_depth")) boot.depthScale = Number(sp.get("potential_depth"));
        if (sp.get("contrast")) boot.contrast = Number(sp.get("contrast"));
        if (sp.get("pull_scale")) boot.pullScale = Number(sp.get("pull_scale"));
        if (sp.get("potential_alpha")) boot.alpha = Number(sp.get("potential_alpha"));
        if (sp.get("theme")) boot.theme = sp.get("theme");
        if (sp.get("field_mode")) boot.fieldMode = sp.get("field_mode");
        if (sp.get("flow") === "1" || sp.get("flow") === "true") boot.showFlow = true;
        if (sp.get("detector_preset")) boot.detectorPreset = sp.get("detector_preset");
        if (sp.get("detector_alpha")) boot.detectorAlpha = Number(sp.get("detector_alpha"));
        if (sp.get("detector_prior")) boot.detectorPrior = sp.get("detector_prior");
        if (sp.get("open_detector") === "1") boot.openDetector = true;
        if (sp.get("open_dossier") === "1") boot.openDossier = true;
        if (sp.get("subset")) boot.subset = sp.get("subset");
      } catch (_e) {}
      if (boot.detectorPreset || boot.detectorAlpha != null || boot.detectorPrior) {
        setAdaptiveConfig({
          preset: boot.detectorPreset,
          alpha: boot.detectorAlpha,
          domainPrior: boot.detectorPrior,
        });
      }
      if (boot.openDetector && detectorPanel && detectorBtn) {
        detectorPanelOpen = true;
        detectorPanel.hidden = false;
        detectorBtn.setAttribute("aria-expanded", "true");
        syncDetectorUi();
      }
      if (boot.subset) {
        String(boot.subset)
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean)
          .forEach((name) => {
            for (let i = 0; i < speakerIds.length; i++) {
              const spObj = speakerById.get(speakerIds[i]);
              if (spObj && String(spObj.name) === name) {
                subsetSelectedIds.add(speakerIds[i]);
              }
            }
          });
        if (subsetSelectedIds.size > 0) refreshSubsetPhysics();
      }
      if (boot.openDossier) {
        setDossierOpen(true);
      }
      if (boot.potentialMode || boot.depthScale != null || boot.alpha != null || boot.contrast != null || boot.pullScale != null) {
        setPotentialConfig({
          mode: boot.potentialMode,
          depthScale: boot.depthScale,
          contrast: boot.contrast,
          pullScale: boot.pullScale,
          alpha: boot.alpha,
        });
      }
      if (boot.fieldMode) setFieldMode(boot.fieldMode);
      if (boot.showFlow != null) setShowFlow(boot.showFlow);
      if (boot.theme === "dusk" || boot.theme === "daylight") {
        applyTheme(boot.theme);
      }
    })();

    syncScaleUi();
    syncCliPanel();
    renderHudAndRail();

    return {
      show,
      hide,
      resize,
      setTheme: applyTheme,
      getTheme: () => theme,
      setCameraPreset: applyCameraPreset,
      setDossierOpen,
      setPotentialConfig,
      setFieldMode,
      setShowFlow,
      applyLiveDelta,
      getState: () => ({
        theme,
        backendMode,
        cameraPreset,
        showVeins,
        showHyphae,
        showContours,
        showFlow,
        fieldMode,
        dossierOpen,
        liveDripActive,
        liveWsStatus,
        potentialMode,
        depthScaleMult,
        contrastGain,
        pullVectorScale,
        boltzmannAlpha,
        basinStrengths: currentBasinStrengths.slice(),
      }),
      renderNow: () => {
        if (isVisible) {
          lastVeinBuildKey = "";
          updateSceneFrame(clockSec);
          renderHudAndRail();
          if (dossierOpen) renderDossier();
        }
      },
    };
  }

  global.KLensJourney = { mount };
})(window);
