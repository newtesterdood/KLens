import fs from "node:fs";
import path from "node:path";
import readline from "node:readline";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const require = createRequire(import.meta.url);

const Svg = require(path.join(__dirname, "core", "svg_dom.js"));
globalThis.KLensSvg = Svg;
const Glyphs = require(path.join(__dirname, "core", "glyphs.js"));
globalThis.KLensGlyphs = Glyphs;
const PanelEngine = require(path.join(__dirname, "core", "panel_engine.js"));
globalThis.KLensPanelEngine = PanelEngine;
globalThis.KLensPanels = PanelEngine.Panels;

const LENS_MODULES = {
  dynamics: require(path.join(__dirname, "lenses", "dynamics_iso.js")),
  footprints: require(path.join(__dirname, "lenses", "footprints.js")),
  triad: require(path.join(__dirname, "lenses", "triad.js")),
  paths: require(path.join(__dirname, "lenses", "paths.js")),
  flow: require(path.join(__dirname, "lenses", "flow.js")),
  conformal: require(path.join(__dirname, "lenses", "conformal.js")),
  rigor: require(path.join(__dirname, "lenses", "rigor.js")),
  integrity: require(path.join(__dirname, "lenses", "integrity.js")),
  spectrum: require(path.join(__dirname, "lenses", "spectrum.js")),
  basins: require(path.join(__dirname, "lenses", "basins.js")),
  geometry: require(path.join(__dirname, "lenses", "geometry.js")),
  leverage: require(path.join(__dirname, "lenses", "leverage.js")),
  channels: require(path.join(__dirname, "lenses", "channels.js")),
  narrative: require(path.join(__dirname, "lenses", "narrative.js")),
  shortcut: require(path.join(__dirname, "lenses", "shortcut.js")),
  fields: require(path.join(__dirname, "lenses", "fields.js")),
  envelopes: require(path.join(__dirname, "lenses", "envelopes.js")),
  ribbons: require(path.join(__dirname, "lenses", "ribbons.js")),
  evolution: require(path.join(__dirname, "lenses", "evolution.js")),
  telemetry: require(path.join(__dirname, "lenses", "telemetry.js")),
  diagnostic: require(path.join(__dirname, "lenses", "diagnostic.js")),
  applicability: require(path.join(__dirname, "lenses", "applicability.js")),
  placebos: require(path.join(__dirname, "lenses", "placebos.js")),
  congruence: require(path.join(__dirname, "lenses", "congruence.js")),
  encoder: require(path.join(__dirname, "lenses", "encoder.js")),
  provenance: require(path.join(__dirname, "lenses", "provenance.js")),
  replication_evidence: require(path.join(__dirname, "lenses", "replication_evidence.js")),
};

function renderRequest(req) {
  const style = String(req.style || "").trim().toLowerCase();
  const panelId = req.panel ? String(req.panel).trim().toLowerCase() : "";
  const width = Number.isFinite(Number(req.width)) ? Number(req.width) : 1200;
  const height = Number.isFinite(Number(req.height)) ? Number(req.height) : 760;
  const density = String(req.density || "compact").trim().toLowerCase() === "dossier" ? "dossier" : "compact";
  const theme = String(req.theme || "dark").trim().toLowerCase();
  const state = req.state && typeof req.state === "object" ? req.state : {};
  const bundle = req.bundle && typeof req.bundle === "object" ? req.bundle : {};
  let node;
  if (panelId) {
    if (!PanelEngine.Panels.get(style, panelId)) {
      throw new Error("Unknown panel '" + panelId + "' for lens style: " + style);
    }
    node = Svg.withTheme(theme, () =>
      PanelEngine.Panels.renderSinglePanel(style, panelId, bundle, state, {
        width,
        height,
        density,
        theme,
        virtual: true,
      })
    );
  } else {
    const lens = LENS_MODULES[style];
    if (!lens || typeof lens.render !== "function") {
      throw new Error("Unknown lens style: " + style);
    }
    node = Svg.withTheme(theme, () =>
      lens.render(bundle, state, { width, height, density, theme, virtual: true })
    );
  }
  const svg = Svg.serialize(node);
  if (!svg || !svg.startsWith("<svg")) {
    throw new Error("Renderer produced invalid SVG output for style: " + style);
  }
  return svg;
}

function runServer() {
  const rl = readline.createInterface({
    input: process.stdin,
    crlfDelay: Infinity,
  });

  rl.on("line", (line) => {
    const trimmed = line.trim();
    if (!trimmed) return;
    let id = null;
    try {
      const req = JSON.parse(trimmed);
      id = req.id != null ? req.id : null;
      const svg = renderRequest(req);
      process.stdout.write(JSON.stringify({ id, ok: true, svg }) + "\n");
    } catch (err) {
      const msg = err && err.message ? err.message : String(err);
      process.stdout.write(JSON.stringify({ id, ok: false, error: msg }) + "\n");
    }
  });
}

function parseCliArgs(argv) {
  const out = {
    server: false,
    style: "",
    panel: "",
    bundle: "",
    out: "",
    width: 1200,
    height: 760,
    round: null,
    focus: null,
    terrainMode: "wells",
    density: "compact",
    theme: "dark",
  };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === "--server") {
      out.server = true;
    } else if (arg === "--style" && i + 1 < argv.length) {
      out.style = argv[++i];
    } else if (arg === "--panel" && i + 1 < argv.length) {
      out.panel = argv[++i];
    } else if (arg === "--bundle" && i + 1 < argv.length) {
      out.bundle = argv[++i];
    } else if (arg === "--out" && i + 1 < argv.length) {
      out.out = argv[++i];
    } else if (arg === "--width" && i + 1 < argv.length) {
      out.width = Number(argv[++i]);
    } else if (arg === "--height" && i + 1 < argv.length) {
      out.height = Number(argv[++i]);
    } else if (arg === "--round" && i + 1 < argv.length) {
      out.round = Number(argv[++i]);
    } else if (arg === "--focus" && i + 1 < argv.length) {
      out.focus = argv[++i]
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean)
        .map(Number)
        .filter((n) => Number.isFinite(n));
    } else if (arg === "--terrain-mode" && i + 1 < argv.length) {
      out.terrainMode = argv[++i];
    } else if (arg === "--density" && i + 1 < argv.length) {
      out.density = argv[++i];
    } else if (arg === "--theme" && i + 1 < argv.length) {
      out.theme = argv[++i];
    }
  }
  return out;
}

function runCli(args) {
  if (!args.style) {
    process.stderr.write("Missing required --style argument\n");
    process.exit(2);
  }
  if (!args.bundle) {
    process.stderr.write("Missing required --bundle argument\n");
    process.exit(2);
  }
  const raw = fs.readFileSync(args.bundle, "utf8");
  const bundle = JSON.parse(raw);
  const state = { terrainMode: args.terrainMode === "peaks" ? "peaks" : "wells" };
  if (args.round != null && Number.isFinite(args.round)) {
    state.time = { now: args.round };
  }
  if (Array.isArray(args.focus) && args.focus.length) {
    state.focus = args.focus;
  }
  const svg = renderRequest({
    style: args.style,
    panel: args.panel || undefined,
    bundle,
    state,
    width: args.width,
    height: args.height,
    density: args.density,
    theme: args.theme,
  });
  if (!args.out || args.out === "-") {
    process.stdout.write(svg);
  } else {
    const outPath = path.resolve(args.out);
    fs.mkdirSync(path.dirname(outPath), { recursive: true });
    fs.writeFileSync(outPath, svg, "utf8");
  }
}

const cliArgs = parseCliArgs(process.argv.slice(2));
if (cliArgs.server) {
  runServer();
} else {
  try {
    runCli(cliArgs);
  } catch (err) {
    process.stderr.write((err && err.stack ? err.stack : String(err)) + "\n");
    process.exit(1);
  }
}
