(function (root, factory) {
  const mod = factory(root);
  if (typeof module === "object" && module.exports) module.exports = mod;
  root.KLensSvg = mod;
})(typeof globalThis !== "undefined" ? globalThis : window, function () {
  const SVG_NS = "http://www.w3.org/2000/svg";

  const FONT_SERIF = "'Noto Serif', 'Liberation Serif', Georgia, serif";
  const FONT_SANS = "'Adwaita Sans', 'Noto Sans', 'Liberation Sans', sans-serif";
  const FONT_MONO = "'JetBrainsMono NF', 'iA Writer Mono S', 'Liberation Mono', monospace";

  const DARK_THEME = {
    name: "dark",
    bg: "#060a14",
    paper: "#0A0E17",
    panel: "#0d1526",
    strata: "#0F1624",
    panelAlt: "#111c33",
    strataWarm: "#131C2E",
    panelInset: "#09101f",
    surfaceBase: "#0a1426",
    surfaceWire: "#1e3a5f",
    heatMid: "#0e1729",
    pivotFill: "#1c1708",
    onAccent: "#060a14",
    border: "#1e2d4a",
    borderStrong: "#2d4368",
    grid: "#1b2a44",
    hairline: "#94a3b8",
    ruleHeavy: "#CBD5E1",
    rule: "#263449",
    ruleSoft: "#1A2538",
    ink: "#e2e8f0",
    inkStrong: "#f8fafc",
    inkMuted: "#94a3b8",
    inkDim: "#64748b",
    inkFaint: "#64748B",
    cyan: "#38bdf8",
    emerald: "#10b981",
    amber: "#f59e0b",
    rose: "#f43f5e",
    violet: "#a78bfa",
    gold: "#fbbf24",
    teal: "#2dd4bf",
    viridian: "#34D399",
    viridianSoft: "#0E2D26",
    terracotta: "#F87171",
    terracottaSoft: "#33171A",
    ochre: "#FBBF24",
    ochreSoft: "#332611",
    indigo: "#60A5FA",
    indigoSoft: "#13233C",
    aubergine: "#C084FC",
    aubergineSoft: "#28193A",
    stone: "#64748B",
    stoneSoft: "#172030",
    palette: [
      "#38bdf8",
      "#10b981",
      "#f59e0b",
      "#f43f5e",
      "#a78bfa",
      "#2dd4bf",
      "#fb7185",
      "#60a5fa",
      "#a3e635",
      "#e879f9",
      "#fb923c",
      "#34d399",
    ],
    mineralPalette: [
      "#60A5FA",
      "#34D399",
      "#FBBF24",
      "#C084FC",
      "#F87171",
      "#2DD4BF",
      "#94A3B8",
      "#FB923C",
    ],
    fontSerif: FONT_SERIF,
    fontSans: FONT_SANS,
    fontMono: FONT_MONO,
  };

  const PAPER_THEME = {
    name: "paper",
    bg: "#FBF9F5",
    paper: "#FBF9F5",
    panel: "#ffffff",
    strata: "#ffffff",
    panelAlt: "#F5F1E8",
    strataWarm: "#F5F1E8",
    panelInset: "#FBF9F5",
    surfaceBase: "#ECE6DA",
    surfaceWire: "#9E978B",
    heatMid: "#F5F1E8",
    pivotFill: "#FAF2E2",
    onAccent: "#ffffff",
    border: "#D9D2C5",
    borderStrong: "#736D63",
    grid: "#ECE6DA",
    hairline: "#9E978B",
    ruleHeavy: "#1C1B19",
    rule: "#D9D2C5",
    ruleSoft: "#ECE6DA",
    ink: "#3B3833",
    inkStrong: "#1C1B19",
    inkMuted: "#736D63",
    inkDim: "#9E978C",
    inkFaint: "#9E978C",
    cyan: "#0284c7",
    emerald: "#059669",
    amber: "#d97706",
    rose: "#dc2626",
    violet: "#7c3aed",
    gold: "#b45309",
    teal: "#1F6E75",
    viridian: "#246B5A",
    viridianSoft: "#E7F2EE",
    terracotta: "#BE3F32",
    terracottaSoft: "#FAECE9",
    ochre: "#B5761A",
    ochreSoft: "#FAF2E2",
    indigo: "#2A5482",
    indigoSoft: "#E9F0F6",
    aubergine: "#6B427D",
    aubergineSoft: "#F3ECF6",
    stone: "#9E978B",
    stoneSoft: "#F1EDE5",
    palette: [
      "#2563eb",
      "#059669",
      "#d97706",
      "#dc2626",
      "#7c3aed",
      "#0891b2",
      "#db2777",
      "#4f46e5",
      "#65a30d",
      "#ea580c",
      "#0d9488",
      "#9333ea",
    ],
    mineralPalette: [
      "#2A5482",
      "#246B5A",
      "#B5761A",
      "#6B427D",
      "#BE3F32",
      "#1F6E75",
      "#5E5A52",
      "#9E5B24",
    ],
    fontSerif: FONT_SERIF,
    fontSans: FONT_SANS,
    fontMono: FONT_MONO,
  };

  const FOLIO_DAYLIGHT_THEME = {
    name: "folio",
    bg: "#f5f1e8",
    paper: "#f5f1e8",
    panel: "#fbf8f2",
    strata: "#fbf8f2",
    panelAlt: "#ece6d8",
    strataWarm: "#ece6d8",
    panelInset: "#ece6d8",
    surfaceBase: "#ece6d8",
    surfaceWire: "#675f54",
    heatMid: "#ece6d8",
    pivotFill: "rgba(128, 84, 13, 0.13)",
    onAccent: "#fbf8f2",
    border: "rgba(30, 27, 24, 0.14)",
    borderStrong: "rgba(30, 27, 24, 0.30)",
    grid: "rgba(30, 27, 24, 0.10)",
    hairline: "rgba(30, 27, 24, 0.30)",
    ruleHeavy: "#1e1b18",
    rule: "rgba(30, 27, 24, 0.14)",
    ruleSoft: "rgba(30, 27, 24, 0.08)",
    ink: "#4e473e",
    inkStrong: "#1e1b18",
    inkMuted: "#675f54",
    inkDim: "#675f54",
    inkFaint: "#675f54",
    cyan: "#2f4562",
    emerald: "#2e6d56",
    amber: "#80540d",
    rose: "#973b1f",
    violet: "#2f4562",
    gold: "#80540d",
    teal: "#2e6d56",
    viridian: "#2e6d56",
    viridianSoft: "rgba(46, 109, 86, 0.12)",
    terracotta: "#973b1f",
    terracottaSoft: "rgba(151, 59, 31, 0.12)",
    ochre: "#80540d",
    ochreSoft: "rgba(128, 84, 13, 0.13)",
    indigo: "#2f4562",
    indigoSoft: "rgba(47, 69, 98, 0.10)",
    aubergine: "#80540d",
    aubergineSoft: "rgba(128, 84, 13, 0.13)",
    stone: "#675f54",
    stoneSoft: "#ece6d8",
    palette: [
      "#2f4562",
      "#973b1f",
      "#2e6d56",
      "#80540d",
      "#4e473e",
      "#3f5a78",
      "#b05336",
      "#3d7d65",
    ],
    mineralPalette: [
      "#2f4562",
      "#973b1f",
      "#2e6d56",
      "#80540d",
      "#4e473e",
      "#3f5a78",
      "#b05336",
      "#3d7d65",
    ],
    fontSerif: "'Newsreader', Georgia, serif",
    fontSans: "'Inter', system-ui, sans-serif",
    fontMono: "'JetBrains Mono', ui-monospace, monospace",
  };

  const FOLIO_DUSK_THEME = {
    name: "folio_dusk",
    bg: "#151412",
    paper: "#151412",
    panel: "#1c1a17",
    strata: "#1c1a17",
    panelAlt: "#23201c",
    strataWarm: "#23201c",
    panelInset: "#23201c",
    surfaceBase: "#23201c",
    surfaceWire: "#938a7c",
    heatMid: "#23201c",
    pivotFill: "rgba(227, 175, 84, 0.16)",
    onAccent: "#151412",
    border: "rgba(235, 229, 216, 0.13)",
    borderStrong: "rgba(235, 229, 216, 0.28)",
    grid: "rgba(235, 229, 216, 0.10)",
    hairline: "rgba(235, 229, 216, 0.28)",
    ruleHeavy: "#ebe5d8",
    rule: "rgba(235, 229, 216, 0.13)",
    ruleSoft: "rgba(235, 229, 216, 0.08)",
    ink: "#bdb4a5",
    inkStrong: "#ebe5d8",
    inkMuted: "#938a7c",
    inkDim: "#938a7c",
    inkFaint: "#938a7c",
    cyan: "#88a8cf",
    emerald: "#73ba9f",
    amber: "#e3af54",
    rose: "#eb8567",
    violet: "#88a8cf",
    gold: "#e3af54",
    teal: "#73ba9f",
    viridian: "#73ba9f",
    viridianSoft: "rgba(115, 186, 159, 0.16)",
    terracotta: "#eb8567",
    terracottaSoft: "rgba(235, 133, 103, 0.17)",
    ochre: "#e3af54",
    ochreSoft: "rgba(227, 175, 84, 0.16)",
    indigo: "#88a8cf",
    indigoSoft: "rgba(136, 168, 207, 0.16)",
    aubergine: "#e3af54",
    aubergineSoft: "rgba(227, 175, 84, 0.16)",
    stone: "#938a7c",
    stoneSoft: "#23201c",
    palette: [
      "#88a8cf",
      "#eb8567",
      "#73ba9f",
      "#e3af54",
      "#bdb4a5",
      "#a0bddf",
      "#f29e84",
      "#8dcbb3",
    ],
    mineralPalette: [
      "#88a8cf",
      "#eb8567",
      "#73ba9f",
      "#e3af54",
      "#bdb4a5",
      "#a0bddf",
      "#f29e84",
      "#8dcbb3",
    ],
    fontSerif: "'Newsreader', Georgia, serif",
    fontSans: "'Inter', system-ui, sans-serif",
    fontMono: "'JetBrains Mono', ui-monospace, monospace",
  };

  const THEMES = {
    dark: DARK_THEME,
    paper: PAPER_THEME,
    light: PAPER_THEME,
    archival: PAPER_THEME,
    folio: FOLIO_DAYLIGHT_THEME,
    folio_daylight: FOLIO_DAYLIGHT_THEME,
    folio_dusk: FOLIO_DUSK_THEME,
    dusk: FOLIO_DUSK_THEME,
  };

  const THEME = Object.assign({}, DARK_THEME);

  function setTheme(name) {
    const key = String(name || "dark").trim().toLowerCase();
    const target = THEMES[key] || DARK_THEME;
    Object.assign(THEME, target);
    return THEME.name;
  }

  function withTheme(name, fn) {
    const prev = THEME.name || "dark";
    setTheme(name);
    try {
      return fn(THEME);
    } finally {
      setTheme(prev);
    }
  }

  const EVENT_MAP = {
    onClick: "click",
    onMouseEnter: "mouseenter",
    onMouseLeave: "mouseleave",
    onMouseMove: "mousemove",
  };

  function esc(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function trunc(str, maxChars) {
    const s = String(str == null ? "" : str).replace(/\s+/g, " ").trim();
    if (!maxChars || s.length <= maxChars) return s;
    if (maxChars <= 1) return "…";
    return s.slice(0, maxChars - 1).trimEnd() + "…";
  }

  function clamp(v, lo, hi) {
    if (!Number.isFinite(v)) return lo;
    return v < lo ? lo : v > hi ? hi : v;
  }

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function safeNum(v, fallback) {
    const n = Number(v);
    return Number.isFinite(n) ? n : fallback == null ? 0 : fallback;
  }

  function r2(v) {
    const n = Number(v);
    if (!Number.isFinite(n)) return 0;
    return Math.round(n * 100) / 100;
  }

  function fmt(n, digits) {
    const d = digits == null ? 2 : digits;
    const v = Number(n);
    if (!Number.isFinite(v)) return "—";
    if (Math.abs(v) > 0 && Math.abs(v) < Math.pow(10, -d) && d > 0) {
      return v.toExponential(1);
    }
    return v.toFixed(d);
  }

  function fmtCompact(n) {
    const v = Number(n);
    if (!Number.isFinite(v)) return "—";
    const abs = Math.abs(v);
    if (abs >= 1e6) return (v / 1e6).toFixed(1) + "M";
    if (abs >= 1e3) return (v / 1e3).toFixed(1) + "k";
    if (abs === 0) return "0";
    if (abs < 0.001) return v.toExponential(1);
    if (abs < 1) return v.toFixed(3).replace(/0+$/, "").replace(/\.$/, "");
    if (abs < 10) return v.toFixed(2).replace(/0+$/, "").replace(/\.$/, "");
    return v.toFixed(1).replace(/\.0$/, "");
  }

  function niceTicks(min, max, count) {
    const target = Math.max(2, count || 5);
    let lo = safeNum(min, 0);
    let hi = safeNum(max, 1);
    if (lo === hi) {
      lo -= 0.5;
      hi += 0.5;
    }
    if (lo > hi) {
      const tmp = lo;
      lo = hi;
      hi = tmp;
    }
    const span = hi - lo;
    const rawStep = span / (target - 1);
    const mag = Math.pow(10, Math.floor(Math.log10(rawStep)));
    const norm = rawStep / mag;
    let step = mag;
    if (norm <= 1.2) step = 1 * mag;
    else if (norm <= 2.2) step = 2 * mag;
    else if (norm <= 3.5) step = 2.5 * mag;
    else if (norm <= 6.5) step = 5 * mag;
    else step = 10 * mag;

    const start = Math.ceil(lo / step - 1e-9) * step;
    const ticks = [];
    for (let v = start; v <= hi + step * 1e-6 && ticks.length < target + 4; v += step) {
      const clean = Math.abs(v) < step * 1e-9 ? 0 : Number(v.toPrecision(10));
      ticks.push(clean);
    }
    if (!ticks.length) ticks.push(lo, hi);
    return ticks;
  }

  function logTicks(min, max) {
    const lo = Math.max(1e-12, safeNum(min, 1e-4));
    const hi = Math.max(lo * 1.1, safeNum(max, 1));
    const expMin = Math.floor(Math.log10(lo));
    const expMax = Math.ceil(Math.log10(hi));
    const ticks = [];
    for (let e = expMin; e <= expMax; e++) {
      const val = Math.pow(10, e);
      if (val >= lo * 0.999 && val <= hi * 1.001) {
        ticks.push(val);
      }
    }
    if (ticks.length < 2) {
      ticks.length = 0;
      for (let e = expMin; e <= expMax; e++) {
        ticks.push(Math.pow(10, e));
      }
    }
    return ticks;
  }

  function hexToRgb(hex) {
    if (typeof hex !== "string") return [56, 189, 248];
    const clean = hex.trim().replace(/^#/, "");
    if (clean.length === 3) {
      return [
        parseInt(clean[0] + clean[0], 16) || 0,
        parseInt(clean[1] + clean[1], 16) || 0,
        parseInt(clean[2] + clean[2], 16) || 0,
      ];
    }
    if (clean.length >= 6) {
      return [
        parseInt(clean.slice(0, 2), 16) || 0,
        parseInt(clean.slice(2, 4), 16) || 0,
        parseInt(clean.slice(4, 6), 16) || 0,
      ];
    }
    return [56, 189, 248];
  }

  function colorWithAlpha(hex, alpha) {
    const [r, g, b] = hexToRgb(hex);
    return "rgba(" + r + "," + g + "," + b + "," + clamp(safeNum(alpha, 1), 0, 1) + ")";
  }

  function blendHex(hexA, hexB, t) {
    const [r1, g1, b1] = hexToRgb(hexA);
    const [r2, g2, b2] = hexToRgb(hexB);
    const u = clamp(t, 0, 1);
    const r = Math.round(lerp(r1, r2, u));
    const g = Math.round(lerp(g1, g2, u));
    const b = Math.round(lerp(b1, b2, u));
    return (
      "#" +
      r.toString(16).padStart(2, "0") +
      g.toString(16).padStart(2, "0") +
      b.toString(16).padStart(2, "0")
    );
  }

  function approxTextWidth(str, fontSize, isMono) {
    const s = String(str == null ? "" : str);
    const fs = safeNum(fontSize, 11);
    if (isMono) return s.length * fs * 0.61;
    let w = 0;
    for (let i = 0; i < s.length; i++) {
      const ch = s[i];
      if (ch === " " || ch === "i" || ch === "l" || ch === "I" || ch === "." || ch === "," || ch === ":") {
        w += 0.32;
      } else if (ch === "m" || ch === "M" || ch === "w" || ch === "W") {
        w += 0.84;
      } else if (ch >= "A" && ch <= "Z") {
        w += 0.66;
      } else {
        w += 0.56;
      }
    }
    return w * fs;
  }

  function normalizeFocus(focus) {
    const out = new Set();
    if (focus == null) return out;
    if (focus instanceof Set) {
      focus.forEach((v) => {
        if (v != null) out.add(Number(v));
      });
    } else if (Array.isArray(focus)) {
      focus.forEach((v) => {
        if (v != null) out.add(Number(v));
      });
    } else if (typeof focus === "number" || typeof focus === "string") {
      const n = Number(focus);
      if (Number.isFinite(n)) out.add(n);
    }
    return out;
  }

  function resolveTime(bundle, state) {
    const rounds = Array.isArray(bundle && bundle.rounds) ? bundle.rounds : [];
    const nRounds = rounds.length;
    const tState = (state && state.time) || {};
    const rawNow = tState.now != null ? Number(tState.now) : nRounds - 1;
    const nowIdx = nRounds > 0 ? clamp(Math.round(rawNow), 0, nRounds - 1) : 0;
    let startIdx = 0;
    let endIdx = Math.max(0, nRounds - 1);
    if (Array.isArray(tState.range) && tState.range.length === 2 && nRounds > 0) {
      startIdx = clamp(Math.round(safeNum(tState.range[0], 0)), 0, nRounds - 1);
      endIdx = clamp(Math.round(safeNum(tState.range[1], nRounds - 1)), startIdx, nRounds - 1);
    }
    return { nRounds, nowIdx, startIdx, endIdx };
  }

  function speakerColor(speaker, idx) {
    if (speaker && typeof speaker.color === "string" && speaker.color.startsWith("#")) {
      return speaker.color;
    }
    return THEME.palette[(idx || 0) % THEME.palette.length];
  }

  function speakerName(speaker, maxChars) {
    const raw =
      (speaker && (speaker.short_name || speaker.short_speaker || speaker.name || speaker.speaker)) ||
      "Speaker";
    return maxChars ? trunc(raw, maxChars) : String(raw);
  }

  function sampleIndices(total, maxCount, mustInclude) {
    if (total <= 0) return [];
    if (total <= maxCount) {
      const all = [];
      for (let i = 0; i < total; i++) all.push(i);
      return all;
    }
    const chosen = new Set([0, total - 1]);
    if (Array.isArray(mustInclude)) {
      mustInclude.forEach((i) => {
        if (Number.isFinite(i) && i >= 0 && i < total) chosen.add(Math.round(i));
      });
    }
    const step = (total - 1) / Math.max(1, maxCount - 1);
    for (let k = 0; k < maxCount; k++) {
      const idx = Math.round(k * step);
      if (chosen.size < maxCount) chosen.add(clamp(idx, 0, total - 1));
    }
    const sorted = Array.from(chosen).sort((a, b) => a - b);
    while (sorted.length > maxCount) {
      let bestGapIdx = 1;
      let minGap = Infinity;
      const keepSet = new Set([0, total - 1]);
      if (Array.isArray(mustInclude)) mustInclude.forEach((v) => keepSet.add(v));
      for (let i = 1; i < sorted.length - 1; i++) {
        if (keepSet.has(sorted[i]) && sorted.length > keepSet.size) continue;
        const gap = sorted[i + 1] - sorted[i - 1];
        if (gap < minGap) {
          minGap = gap;
          bestGapIdx = i;
        }
      }
      sorted.splice(bestGapIdx, 1);
    }
    return sorted;
  }

  function polylinePath(points) {
    if (!Array.isArray(points) || points.length === 0) return "";
    let d = "";
    let started = false;
    for (let i = 0; i < points.length; i++) {
      const p = points[i];
      if (!p || !Number.isFinite(p[0]) || !Number.isFinite(p[1])) {
        started = false;
        continue;
      }
      d += (started ? " L " : "M ") + r2(p[0]) + " " + r2(p[1]);
      started = true;
    }
    return d.trim();
  }

  function smoothPath(points, tension) {
    const clean = (points || []).filter((p) => p && Number.isFinite(p[0]) && Number.isFinite(p[1]));
    if (clean.length === 0) return "";
    if (clean.length <= 2) return polylinePath(clean);
    const t = tension == null ? 0.25 : tension;
    let d = "M " + r2(clean[0][0]) + " " + r2(clean[0][1]);
    for (let i = 0; i < clean.length - 1; i++) {
      const p0 = clean[Math.max(0, i - 1)];
      const p1 = clean[i];
      const p2 = clean[i + 1];
      const p3 = clean[Math.min(clean.length - 1, i + 2)];
      const cp1x = p1[0] + (p2[0] - p0[0]) * t;
      const cp1y = p1[1] + (p2[1] - p0[1]) * t;
      const cp2x = p2[0] - (p3[0] - p1[0]) * t;
      const cp2y = p2[1] - (p3[1] - p1[1]) * t;
      d +=
        " C " +
        r2(cp1x) +
        " " +
        r2(cp1y) +
        ", " +
        r2(cp2x) +
        " " +
        r2(cp2y) +
        ", " +
        r2(p2[0]) +
        " " +
        r2(p2[1]);
    }
    return d;
  }

  function boxesOverlap(a, b, pad) {
    const p = pad || 2;
    return !(
      a.x + a.w + p <= b.x ||
      b.x + b.w + p <= a.x ||
      a.y + a.h + p <= b.y ||
      b.y + b.h + p <= a.y
    );
  }

  function placeLabels(items, bounds, opts) {
    const cfg = opts || {};
    const pad = cfg.pad == null ? 3 : cfg.pad;
    const minX = safeNum(bounds.x, 0);
    const minY = safeNum(bounds.y, 0);
    const maxX = minX + safeNum(bounds.w, 600);
    const maxY = minY + safeNum(bounds.h, 400);
    const ordered = (items || [])
      .filter((it) => it && Number.isFinite(it.x) && Number.isFinite(it.y) && it.text)
      .slice()
      .sort((a, b) => safeNum(b.priority, 0) - safeNum(a.priority, 0));

    const placed = [];
    const obstacles = (cfg.obstacles || []).slice();

    for (let i = 0; i < ordered.length; i++) {
      const it = ordered[i];
      const fs = safeNum(it.fontSize, 10.5);
      const w = approxTextWidth(it.text, fs, !!it.mono) + safeNum(it.padX, 8);
      const h = fs + safeNum(it.padY, 5);
      const r = safeNum(it.radius, 6);
      const candidates = [
        { dx: r + 5, dy: -h * 0.5, anchor: "start" },
        { dx: -r - 5 - w, dy: -h * 0.5, anchor: "start" },
        { dx: -w * 0.5, dy: -r - h - 4, anchor: "start" },
        { dx: -w * 0.5, dy: r + 4, anchor: "start" },
        { dx: r + 4, dy: -r - h - 2, anchor: "start" },
        { dx: -r - 4 - w, dy: -r - h - 2, anchor: "start" },
        { dx: r + 4, dy: r + 2, anchor: "start" },
        { dx: -r - 4 - w, dy: r + 2, anchor: "start" },
        { dx: r + 14, dy: -h * 0.5 - 12, anchor: "start" },
        { dx: r + 14, dy: -h * 0.5 + 12, anchor: "start" },
        { dx: -r - 14 - w, dy: -h * 0.5 - 12, anchor: "start" },
        { dx: -r - 14 - w, dy: -h * 0.5 + 12, anchor: "start" },
        { dx: -w * 0.5, dy: -r - h - 18, anchor: "start" },
        { dx: -w * 0.5, dy: r + 18, anchor: "start" },
      ];

      let best = null;
      for (let c = 0; c < candidates.length; c++) {
        const cand = candidates[c];
        const bx = clamp(it.x + cand.dx, minX + 2, Math.max(minX + 2, maxX - w - 2));
        const by = clamp(it.y + cand.dy, minY + 2, Math.max(minY + 2, maxY - h - 2));
        const box = { x: bx, y: by, w, h };
        let hits = 0;
        for (let j = 0; j < placed.length; j++) {
          if (boxesOverlap(box, placed[j].box, pad)) {
            hits++;
            break;
          }
        }
        if (hits === 0) {
          for (let j = 0; j < obstacles.length; j++) {
            if (boxesOverlap(box, obstacles[j], 1)) {
              hits++;
              break;
            }
          }
        }
        if (hits === 0) {
          best = { item: it, box, lx: bx, ly: by, w, h };
          break;
        }
      }

      if (best) {
        placed.push(best);
      } else if (it.required) {
        const bx = clamp(it.x + r + 5, minX + 2, Math.max(minX + 2, maxX - w - 2));
        const by = clamp(it.y - h * 0.5, minY + 2, Math.max(minY + 2, maxY - h - 2));
        placed.push({ item: it, box: { x: bx, y: by, w, h }, lx: bx, ly: by, w, h });
      }
    }

    return placed;
  }

  function flattenChildren(children, out) {
    if (children == null || children === false) return;
    if (Array.isArray(children)) {
      for (let i = 0; i < children.length; i++) {
        flattenChildren(children[i], out);
      }
      return;
    }
    out.push(children);
  }

  function createVNode(tag, attrs, children) {
    const flat = [];
    flattenChildren(children, flat);
    const node = {
      __vnode: true,
      tag,
      attrs: attrs || {},
      children: flat,
      add() {
        for (let i = 0; i < arguments.length; i++) {
          flattenChildren(arguments[i], node.children);
        }
        return node;
      },
      toXml() {
        return serializeVNode(node);
      },
    };
    return node;
  }

  function serializeVNode(node) {
    if (node == null || node === false) return "";
    if (typeof node === "string" || typeof node === "number") return esc(node);
    if (!node.__vnode) return "";
    let out = "<" + node.tag;
    const keys = Object.keys(node.attrs);
    for (let i = 0; i < keys.length; i++) {
      const k = keys[i];
      if (EVENT_MAP[k]) continue;
      const v = node.attrs[k];
      if (v == null || v === false) continue;
      const attrName = k === "className" ? "class" : k;
      out += " " + attrName + '="' + esc(v) + '"';
    }
    if (node.children.length === 0) {
      return out + "/>";
    }
    out += ">";
    for (let i = 0; i < node.children.length; i++) {
      const c = node.children[i];
      if (node.tag === "style" && (typeof c === "string" || typeof c === "number")) {
        out += String(c);
      } else {
        out += serializeVNode(c);
      }
    }
    return out + "</" + node.tag + ">";
  }

  function wrapText(text, maxWidthPx, fontSize, maxLines, isMono) {
    const words = String(text == null ? "" : text)
      .trim()
      .split(/\s+/)
      .filter(Boolean);
    if (!words.length) return [];
    const limit = Math.max(1, safeNum(maxLines, 4));
    const maxW = Math.max(20, safeNum(maxWidthPx, 200));
    const fs = safeNum(fontSize, 10.5);
    const lines = [];
    let cur = "";
    for (let i = 0; i < words.length; i++) {
      const w = words[i];
      const test = cur ? cur + " " + w : w;
      if (approxTextWidth(test, fs, !!isMono) <= maxW || !cur) {
        cur = test;
      } else {
        lines.push(cur);
        cur = w;
        if (lines.length === limit - 1) break;
      }
    }
    const usedWords = lines.join(" ").split(/\s+/).filter(Boolean).length;
    const remaining = words.slice(usedWords);
    if (remaining.length) {
      let last = remaining.join(" ");
      while (approxTextWidth(last + "…", fs, !!isMono) > maxW && last.length > 6) {
        last = last.slice(0, -1).trimEnd();
      }
      lines.push(remaining.join(" ").length > last.length ? last + "…" : last);
    } else if (cur && lines.length < limit) {
      lines.push(cur);
    }
    return lines.slice(0, limit);
  }

  function buildBaseStyle() {
    return (
      ".k-serif{font-family:" +
      THEME.fontSerif +
      ";}" +
      ".k-sans{font-family:" +
      THEME.fontSans +
      ";}" +
      ".k-mono{font-family:" +
      THEME.fontMono +
      ";}" +
      ".k-hit{cursor:pointer;}" +
      ".k-hit:hover{opacity:0.9;}"
    );
  }

  function isVirtualNode(node) {
    return !!(node && node.__vnode);
  }

  function contextFor(parent, opts) {
    if (isVirtualNode(parent)) return createContext({ virtual: true });
    if (parent && parent.nodeType) return createContext({ virtual: false });
    return createContext(opts);
  }

  function appendChild(parent, child) {
    if (!parent || child == null || child === false) return child;
    if (parent.__vnode) {
      parent.add(child);
    } else if (typeof parent.appendChild === "function") {
      if (typeof child === "string" || typeof child === "number") {
        parent.appendChild(document.createTextNode(String(child)));
      } else if (child.nodeType) {
        parent.appendChild(child);
      }
    }
    return child;
  }

  function el(parentOrTag, tagOrAttrs, attrsOrChildren, maybeChildren) {
    if (typeof parentOrTag === "string") {
      return createContext().el(parentOrTag, tagOrAttrs, attrsOrChildren);
    }
    const parent = parentOrTag;
    const ctx = contextFor(parent);
    const node = ctx.el(tagOrAttrs, attrsOrChildren, maybeChildren);
    if (parent) appendChild(parent, node);
    return node;
  }

  function setAttr(node, key, value) {
    if (!node) return;
    const attrName = key === "className" ? "class" : key;
    if (node.__vnode) {
      if (value == null || value === false) {
        delete node.attrs[key];
        delete node.attrs[attrName];
      } else {
        node.attrs[attrName] = value;
      }
      return;
    }
    if (typeof node.setAttribute === "function") {
      if (value == null || value === false) {
        node.removeAttribute(attrName);
      } else {
        node.setAttribute(attrName, String(value));
      }
    }
  }

  function getAttr(node, key) {
    if (!node) return null;
    const attrName = key === "className" ? "class" : key;
    if (node.__vnode) {
      const v = node.attrs[attrName] != null ? node.attrs[attrName] : node.attrs[key];
      return v == null ? null : String(v);
    }
    if (typeof node.getAttribute === "function") {
      return node.getAttribute(attrName);
    }
    return null;
  }

  function clearChildren(node) {
    if (!node) return;
    if (node.__vnode) {
      node.children.length = 0;
      return;
    }
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function findChildByAttr(parent, attrName, attrVal) {
    if (!parent) return null;
    const target = String(attrVal);
    if (parent.__vnode) {
      for (let i = 0; i < parent.children.length; i++) {
        const c = parent.children[i];
        if (c && c.__vnode && getAttr(c, attrName) === target) return c;
      }
      return null;
    }
    const list = parent.childNodes || [];
    for (let i = 0; i < list.length; i++) {
      const c = list[i];
      if (c && c.nodeType === 1 && c.getAttribute(attrName) === target) return c;
    }
    return null;
  }

  function removeChildNode(parent, child) {
    if (!parent || !child) return;
    if (parent.__vnode) {
      const idx = parent.children.indexOf(child);
      if (idx >= 0) parent.children.splice(idx, 1);
      return;
    }
    if (child.parentNode === parent) {
      parent.removeChild(child);
    }
  }

  function createContext(opts) {
    const cfg = opts || {};
    const useVirtual =
      !!cfg.virtual || typeof document === "undefined" || !document.createElementNS;

    if (useVirtual) {
      const el = function (tag, attrs, children) {
        return createVNode(tag, attrs, children);
      };
      const text = function (str, attrs) {
        const a = Object.assign({ className: "k-sans" }, attrs || {});
        return el("text", a, [str == null ? "" : String(str)]);
      };
      const svgRoot = function (width, height, extraAttrs, children) {
        const w = Math.max(100, safeNum(width, 1200));
        const h = Math.max(100, safeNum(height, 760));
        const attrs = Object.assign(
          {
            xmlns: SVG_NS,
            viewBox: "0 0 " + w + " " + h,
            width: w,
            height: h,
          },
          extraAttrs || {}
        );
        const isDarkWash = THEME.name === "dark";
        const defs = el("defs", {}, [
          el("style", {}, [buildBaseStyle()]),
          isDarkWash
            ? el(
                "linearGradient",
                { id: "klens-bg-wash", x1: "0%", y1: "0%", x2: "100%", y2: "100%" },
                [
                  el("stop", { offset: "0%", "stop-color": "#0b1426", "stop-opacity": "0.7" }),
                  el("stop", { offset: "55%", "stop-color": "#060a14", "stop-opacity": "0" }),
                  el("stop", { offset: "100%", "stop-color": "#091325", "stop-opacity": "0.5" }),
                ]
              )
            : null,
        ]);
        const bg = el("rect", { x: 0, y: 0, width: w, height: h, fill: THEME.bg });
        const wash = isDarkWash
          ? el("rect", {
              x: 0,
              y: 0,
              width: w,
              height: h,
              fill: "url(#klens-bg-wash)",
            })
          : null;
        const rootNode = el("svg", attrs, [defs, bg, wash]);
        if (children) rootNode.add(children);
        return rootNode;
      };
      return { el, text, svgRoot, isVirtual: true };
    }

    const el = function (tag, attrs, children) {
      const node = document.createElementNS(SVG_NS, tag);
      const a = attrs || {};
      const keys = Object.keys(a);
      for (let i = 0; i < keys.length; i++) {
        const k = keys[i];
        const v = a[k];
        if (v == null || v === false) continue;
        if (EVENT_MAP[k]) {
          if (typeof v === "function") node.addEventListener(EVENT_MAP[k], v);
          continue;
        }
        const attrName = k === "className" ? "class" : k;
        node.setAttribute(attrName, String(v));
      }
      const flat = [];
      flattenChildren(children, flat);
      for (let i = 0; i < flat.length; i++) {
        const c = flat[i];
        if (typeof c === "string" || typeof c === "number") {
          node.appendChild(document.createTextNode(String(c)));
        } else if (c && c.nodeType) {
          node.appendChild(c);
        }
      }
      node.add = function () {
        const more = [];
        for (let i = 0; i < arguments.length; i++) flattenChildren(arguments[i], more);
        for (let i = 0; i < more.length; i++) {
          const c = more[i];
          if (typeof c === "string" || typeof c === "number") {
            node.appendChild(document.createTextNode(String(c)));
          } else if (c && c.nodeType) {
            node.appendChild(c);
          }
        }
        return node;
      };
      return node;
    };

    const text = function (str, attrs) {
      const a = Object.assign({ className: "k-sans" }, attrs || {});
      return el("text", a, [str == null ? "" : String(str)]);
    };

    const svgRoot = function (width, height, extraAttrs, children) {
      const w = Math.max(100, safeNum(width, 1200));
      const h = Math.max(100, safeNum(height, 760));
      const attrs = Object.assign(
        {
          xmlns: SVG_NS,
          viewBox: "0 0 " + w + " " + h,
          width: w,
          height: h,
        },
        extraAttrs || {}
      );
      const isDarkWash = THEME.name === "dark";
      const defs = el("defs", {}, [
        el("style", {}, [buildBaseStyle()]),
        isDarkWash
          ? el(
              "linearGradient",
              { id: "klens-bg-wash", x1: "0%", y1: "0%", x2: "100%", y2: "100%" },
              [
                el("stop", { offset: "0%", "stop-color": "#0b1426", "stop-opacity": "0.7" }),
                el("stop", { offset: "55%", "stop-color": "#060a14", "stop-opacity": "0" }),
                el("stop", { offset: "100%", "stop-color": "#091325", "stop-opacity": "0.5" }),
              ]
            )
          : null,
      ]);
      const bg = el("rect", { x: 0, y: 0, width: w, height: h, fill: THEME.bg });
      const wash = isDarkWash
        ? el("rect", {
            x: 0,
            y: 0,
            width: w,
            height: h,
            fill: "url(#klens-bg-wash)",
          })
        : null;
      const rootNode = el("svg", attrs, [defs, bg, wash]);
      if (children) rootNode.add(children);
      rootNode.toXml = function () {
        return serialize(rootNode);
      };
      return rootNode;
    };

    return { el, text, svgRoot, isVirtual: false };
  }

  function serialize(node) {
    if (!node) return "";
    if (node.__vnode) return serializeVNode(node);
    if (typeof node.toXml === "function" && node.tagName == null) return node.toXml();
    if (typeof XMLSerializer !== "undefined") {
      let xml = new XMLSerializer().serializeToString(node);
      if (!/xmlns=/.test(xml.slice(0, 120))) {
        xml = xml.replace("<svg", '<svg xmlns="' + SVG_NS + '"');
      }
      return xml;
    }
    return "";
  }

  function drawPill(ctx, x, y, label, opts) {
    const cfg = opts || {};
    const color = cfg.color || THEME.cyan;
    const fs = safeNum(cfg.fontSize, 10.5);
    const mono = !!cfg.mono;
    const padX = safeNum(cfg.padX, 8);
    const h = safeNum(cfg.height, 21);
    const textStr = String(label == null ? "" : label);
    const w = Math.max(safeNum(cfg.minWidth, 0), Math.ceil(approxTextWidth(textStr, fs, mono) + padX * 2));
    const g = ctx.el("g", cfg.onClick ? { className: "k-hit", onClick: cfg.onClick } : {}, [
      ctx.el("rect", {
        x: r2(x),
        y: r2(y),
        width: r2(w),
        height: r2(h),
        rx: r2(cfg.rx != null ? cfg.rx : h / 2),
        fill: cfg.fill || color,
        "fill-opacity": cfg.fillOpacity != null ? cfg.fillOpacity : 0.14,
        stroke: cfg.stroke || color,
        "stroke-opacity": cfg.strokeOpacity != null ? cfg.strokeOpacity : 0.45,
        "stroke-width": 1,
      }),
      ctx.text(textStr, {
        x: r2(x + w / 2),
        y: r2(y + h / 2),
        dy: "0.35em",
        "text-anchor": "middle",
        className: mono ? "k-mono" : "k-sans",
        "font-size": fs,
        "font-weight": cfg.fontWeight || "600",
        fill: cfg.textColor || color,
      }),
    ]);
    return { node: g, width: w, height: h };
  }

  function drawHeader(ctx, width, title, subtitle, badges) {
    const w = safeNum(width, 1200);
    const padX = 24;
    const h = 62;
    const children = [];

    const badgeList = Array.isArray(badges) ? badges.filter(Boolean) : [];
    const pillLayouts = [];
    let cursorRight = w - padX;
    for (let i = badgeList.length - 1; i >= 0; i--) {
      const b = badgeList[i];
      const lbl = b.label ? String(b.label) + " " : "";
      const val = b.value != null ? String(b.value) : "";
      const color = b.color || THEME.cyan;
      const lblW = lbl ? approxTextWidth(lbl, 9.5, false) : 0;
      const valW = approxTextWidth(val, 10.5, true);
      const pw = Math.ceil(lblW + valW + (lbl ? 28 : 18));
      const px = cursorRight - pw;
      if (px < w * 0.44) break;
      pillLayouts.push({ x: px, w: pw, lbl, val, color, lblW });
      cursorRight = px - 8;
    }

    const titleAvail = Math.max(240, cursorRight - padX - 14);
    const maxTitleChars = Math.max(18, Math.floor(titleAvail / 9.2));
    const maxSubChars = Math.max(28, Math.floor(titleAvail / 6.3));

    children.push(
      ctx.el("rect", {
        x: padX,
        y: 14,
        width: 3,
        height: 32,
        rx: 1.5,
        fill: THEME.cyan,
      }),
      ctx.text(trunc(title || "KLens", maxTitleChars), {
        x: padX + 12,
        y: 26,
        className: "k-sans",
        "font-size": 16,
        "font-weight": "700",
        fill: THEME.inkStrong,
      }),
      ctx.text(trunc(subtitle || "", maxSubChars), {
        x: padX + 12,
        y: 44,
        className: "k-sans",
        "font-size": 11,
        fill: THEME.inkMuted,
      })
    );

    for (let i = 0; i < pillLayouts.length; i++) {
      const p = pillLayouts[i];
      children.push(
        ctx.el("rect", {
          x: r2(p.x),
          y: 18,
          width: r2(p.w),
          height: 26,
          rx: 6,
          fill: THEME.panel,
          stroke: p.color,
          "stroke-opacity": 0.42,
          "stroke-width": 1,
        }),
        ctx.el("rect", {
          x: r2(p.x),
          y: 18,
          width: r2(p.w),
          height: 26,
          rx: 6,
          fill: p.color,
          "fill-opacity": 0.08,
        })
      );
      if (p.lbl) {
        children.push(
          ctx.text(p.lbl.trim(), {
            x: r2(p.x + 9),
            y: 31,
            dy: "0.35em",
            className: "k-sans",
            "font-size": 9.5,
            "font-weight": "600",
            fill: THEME.inkMuted,
          })
        );
      }
      children.push(
        ctx.text(p.val, {
          x: r2(p.x + p.w - 9),
          y: 31,
          dy: "0.35em",
          "text-anchor": "end",
          className: "k-mono",
          "font-size": 10.5,
          "font-weight": "700",
          fill: p.color,
        })
      );
    }

    children.push(
      ctx.el("line", {
        x1: padX,
        y1: h,
        x2: w - padX,
        y2: h,
        stroke: THEME.hairline,
        "stroke-opacity": 0.2,
        "stroke-width": 1,
      })
    );

    return ctx.el("g", { className: "k-header" }, children);
  }

  function drawPanel(ctx, x, y, w, h, opts) {
    const cfg = opts || {};
    const children = [
      ctx.el("rect", {
        x: r2(x),
        y: r2(y),
        width: r2(w),
        height: r2(h),
        rx: cfg.rx != null ? cfg.rx : 8,
        fill: cfg.fill || THEME.panel,
        stroke: cfg.stroke || THEME.border,
        "stroke-width": cfg.strokeWidth || 1,
      }),
    ];
    if (cfg.title) {
      const rightSpace = cfg.rightText ? approxTextWidth(cfg.rightText, 10, true) + 22 : 12;
      const maxChars = Math.max(12, Math.floor((w - 28 - rightSpace) / 6.8));
      children.push(
        ctx.text(trunc(cfg.title, maxChars), {
          x: r2(x + 14),
          y: r2(y + 20),
          className: "k-sans",
          "font-size": 11.5,
          "font-weight": "700",
          fill: THEME.ink,
          "letter-spacing": "0.02em",
        })
      );
      if (cfg.rightText) {
        children.push(
          ctx.text(cfg.rightText, {
            x: r2(x + w - 14),
            y: r2(y + 20),
            "text-anchor": "end",
            className: "k-mono",
            "font-size": 10,
            fill: cfg.rightColor || THEME.inkMuted,
          })
        );
      }
      if (cfg.headerDivider !== false) {
        children.push(
          ctx.el("line", {
            x1: r2(x + 12),
            y1: r2(y + 30),
            x2: r2(x + w - 12),
            y2: r2(y + 30),
            stroke: THEME.hairline,
            "stroke-opacity": 0.14,
            "stroke-width": 1,
          })
        );
      }
    }
    return ctx.el("g", {}, children);
  }

  function drawEmptyState(ctx, x, y, w, h, message) {
    return ctx.el("g", {}, [
      ctx.el("rect", {
        x: r2(x),
        y: r2(y),
        width: r2(w),
        height: r2(h),
        rx: 8,
        fill: THEME.panel,
        stroke: THEME.hairline,
        "stroke-opacity": 0.24,
        "stroke-dasharray": "5 4",
        "stroke-width": 1,
      }),
      ctx.text(trunc(message || "No data available for this lens", 80), {
        x: r2(x + w / 2),
        y: r2(y + h / 2),
        dy: "0.35em",
        "text-anchor": "middle",
        className: "k-sans",
        "font-size": 12.5,
        fill: THEME.inkMuted,
      }),
    ]);
  }

  function formatPowerOfTen(val) {
    if (!Number.isFinite(val) || val <= 0) return "0";
    const exp = Math.round(Math.log10(val));
    if (Math.abs(Math.pow(10, exp) - val) / val < 0.05) {
      if (exp === 0) return "1";
      if (exp === 1) return "10";
      if (exp === -1) return "0.1";
      return "1e" + exp;
    }
    return fmtCompact(val);
  }

  function regimeColor(regime, fallback) {
    if (typeof fallback === "string" && fallback.startsWith("#")) return fallback;
    const r = String(regime || "").toLowerCase();
    if (r.includes("converg") || r.includes("consens") || r.includes("aligned")) return THEME.emerald;
    if (r.includes("diverg") || r.includes("polar") || r.includes("splinter")) return THEME.rose;
    if (r.includes("stall") || r.includes("oscill") || r.includes("drift")) return THEME.amber;
    return THEME.cyan;
  }

  const util = {
    esc,
    trunc,
    fmt,
    fmtCompact,
    formatPowerOfTen,
    clamp,
    lerp,
    safeNum,
    r2,
    niceTicks,
    logTicks,
    hexToRgb,
    colorWithAlpha,
    blendHex,
    approxTextWidth,
    wrapText,
    normalizeFocus,
    resolveTime,
    speakerColor,
    speakerName,
    sampleIndices,
    polylinePath,
    smoothPath,
    placeLabels,
    drawPill,
    drawHeader,
    drawPanel,
    drawEmptyState,
    regimeColor,
  };

  return {
    SVG_NS,
    THEME,
    THEMES,
    DARK_THEME,
    PAPER_THEME,
    ARCHIVAL_THEME: PAPER_THEME,
    setTheme,
    withTheme,
    createContext,
    isVirtualNode,
    contextFor,
    appendChild,
    el,
    setAttr,
    getAttr,
    clearChildren,
    findChildByAttr,
    removeChildNode,
    serialize,
    util,
    Utils: util,
  };
});
