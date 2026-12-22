from __future__ import annotations

import json
import os
import subprocess
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from klens.cli import main as cli_main
from klens.engine import AnalysisRequest, run_analysis
from klens.render_svg import (
    ALL_SVG_STYLES,
    BEDROCK_STYLES,
    DOSSIER_DEFAULT_HEIGHTS,
    DOSSIER_STYLES,
    EVIDENCE_STYLES,
    TIER_A_STYLES,
    HeadlessSvgRenderer,
    find_js_runtime,
    has_js_runtime,
    render_lens_file,
    render_lens_svg,
)
from klens.ui_bundle import SCRIPT_FILES, UI_ASSETS_DIR, export_furnas_html, has_ui_assets
from klens.vis_dynamics import export_dynamics_threejs_html

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"


@pytest.fixture(scope="module")
def sample_analysis():
    sample = SAMPLES_DIR / "real_llm_negotiation_targeted_adv.json"
    req = AnalysisRequest(
        transcript_path=str(sample),
        encoder_mode="tfidf",
        title="Targeted Adversary Negotiation",
        domain="debate",
    )
    return run_analysis(req)


def test_js_runtime_and_ui_assets_present():
    assert has_js_runtime() is True
    assert has_ui_assets() is True
    assert len(TIER_A_STYLES) == 21
    assert len(BEDROCK_STYLES) == 5
    assert len(EVIDENCE_STYLES) == 1
    assert ALL_SVG_STYLES == TIER_A_STYLES + BEDROCK_STYLES + EVIDENCE_STYLES
    assert len(DOSSIER_STYLES) == 26
    assert "dynamics" not in DOSSIER_STYLES
    assert set(DOSSIER_DEFAULT_HEIGHTS.keys()) == set(DOSSIER_STYLES)


@pytest.mark.parametrize("style", TIER_A_STYLES)
def test_headless_svg_renders_all_tier_a_lenses(sample_analysis, style):
    svg_xml = render_lens_svg(sample_analysis.bundle, style, width=1200, height=760)
    assert svg_xml.lstrip().startswith("<svg")
    assert svg_xml.rstrip().endswith("</svg>")
    assert "NaN" not in svg_xml
    assert "undefined" not in svg_xml
    root = ET.fromstring(svg_xml)
    assert root.tag.endswith("svg")
    assert root.attrib.get("width") == "1200"
    assert root.attrib.get("height") == "760"


def test_headless_renderer_focus_round_peaks_and_warm_speed(sample_analysis, tmp_path):
    renderer = HeadlessSvgRenderer()
    try:
        _ = renderer.render_svg(sample_analysis.bundle, "triad")

        t0 = time.perf_counter()
        svg_focused = renderer.render_svg(
            sample_analysis.bundle,
            "dynamics",
            round_idx=3,
            focus=[0, 1],
            terrain_mode="peaks",
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        assert elapsed_ms < 200.0
        assert "NaN" not in svg_focused
        ET.fromstring(svg_focused)
    finally:
        renderer.close()

    svg_path = tmp_path / "triad.svg"
    png_path = tmp_path / "triad.png"
    pdf_path = tmp_path / "triad.pdf"

    render_lens_file(sample_analysis.bundle, "triad", str(svg_path))
    render_lens_file(sample_analysis.bundle, "triad", str(png_path))
    render_lens_file(sample_analysis.bundle, "triad", str(pdf_path))

    assert svg_path.exists() and svg_path.read_text(encoding="utf-8").startswith("<svg")
    assert png_path.exists() and png_path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert png_path.stat().st_size > 20_000
    assert pdf_path.exists() and pdf_path.read_bytes()[:5] == b"%PDF-"


def test_export_furnas_standalone_html_offline_and_compact(sample_analysis, tmp_path):
    html_path = tmp_path / "furnas_offline.html"
    written = export_furnas_html(sample_analysis, str(html_path), title="Furnas Offline Test")
    assert os.path.exists(written)
    raw = html_path.read_bytes()
    assert len(raw) < 3_000_000

    text = raw.decode("utf-8")
    assert '<meta name="color-scheme" content="dark light" />' in text
    assert "window.__KLENS_BUNDLE__" in text
    assert "KLENS_FURNAS" in text
    assert "KLENS_DYNAMICS" in text
    assert "three.js 0.180.0" in text
    assert "cdn.jsdelivr.net" not in text
    assert "unpkg.com" not in text
    assert "touch-action: none" in text
    for style in TIER_A_STYLES:
        assert f"KLensLenses.{style}" in text

    via_vis = tmp_path / "via_vis_furnas.html"
    export_dynamics_threejs_html(sample_analysis.bundle, str(via_vis), title="Bundle Auto Dispatch")
    assert "window.__KLENS_BUNDLE__" in via_vis.read_text(encoding="utf-8")

    via_flag = tmp_path / "via_flag_furnas.html"
    export_dynamics_threejs_html(sample_analysis.processor, str(via_flag), furnas=True)
    assert "window.__KLENS_BUNDLE__" in via_flag.read_text(encoding="utf-8")


def test_cli_plot_tier_a_svg_and_furnas_html(tmp_path):
    sample = SAMPLES_DIR / "real_llm_negotiation_targeted_adv.json"
    out_svg = tmp_path / "conformal.svg"
    rc = cli_main(["plot", str(sample), "--style", "conformal", "--output", str(out_svg)])
    assert rc == 0
    svg_txt = out_svg.read_text(encoding="utf-8")
    assert svg_txt.lstrip().startswith("<svg")
    assert "NaN" not in svg_txt

    out_html = tmp_path / "dynamics_furnas.html"
    rc2 = cli_main(["plot", str(sample), "--style", "dynamics", "--html", str(out_html)])
    assert rc2 == 0
    html_txt = out_html.read_text(encoding="utf-8")
    assert "window.__KLENS_BUNDLE__" in html_txt
    assert "KLENS_DYNAMICS" in html_txt
    assert "cdn.jsdelivr.net" not in html_txt


@pytest.mark.parametrize(
    "style,expected_h",
    [
        ("triad", 1080),
        ("conformal", 1080),
        ("rigor", 1120),
        ("integrity", 1100),
        ("paths", 1080),
        ("flow", 1040),
        ("footprints", 960),
    ],
)
def test_option_b_dossier_and_paper_theme(sample_analysis, tmp_path, style, expected_h):
    svg_dark = render_lens_svg(sample_analysis.bundle, style, density="dossier", theme="dark")
    svg_paper = render_lens_svg(sample_analysis.bundle, style, density="dossier", theme="paper")
    for xml in (svg_dark, svg_paper):
        assert "NaN" not in xml and "undefined" not in xml
        root = ET.fromstring(xml)
        assert int(root.attrib["height"]) == expected_h
    assert "#ffffff" in svg_paper.lower()
    assert "klens-bg-wash" not in svg_paper

    sample = SAMPLES_DIR / "real_llm_negotiation_targeted_adv.json"
    out_dossier = tmp_path / f"{style}_paper.svg"
    rc = cli_main(["plot", str(sample), "--style", style, "--theme", "paper", "--output", str(out_dossier)])
    assert rc == 0
    assert ET.fromstring(out_dossier.read_text(encoding="utf-8")).attrib["height"] == str(expected_h)

    out_compact = tmp_path / f"{style}_compact.svg"
    rc2 = cli_main(["plot", str(sample), "--style", style, "--compact", "--output", str(out_compact)])
    assert rc2 == 0
    compact_txt = out_compact.read_text(encoding="utf-8")
    assert ET.fromstring(compact_txt).attrib["height"] == "760"
    assert "#ffffff" in compact_txt.lower()


def test_default_auto_theme_uses_paper_for_2d_and_dark_for_dynamics(sample_analysis):
    svg_triad = render_lens_svg(sample_analysis.bundle, "triad")
    assert "#ffffff" in svg_triad.lower()
    assert "klens-bg-wash" not in svg_triad

    svg_dyn = render_lens_svg(sample_analysis.bundle, "dynamics")
    assert "#060a14" in svg_dyn.lower()
    assert "klens-bg-wash" in svg_dyn


def _run_node_json(script: str, stdin_obj: object | None = None) -> dict:
    runtime = find_js_runtime()
    assert runtime is not None
    proc = subprocess.run(
        [*runtime, "-e", script],
        input=json.dumps(stdin_obj) if stdin_obj is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0, f"Node script failed:\n{proc.stderr}"
    return json.loads(proc.stdout)


def test_wave1_archival_tokens_and_html_bundle(sample_analysis, tmp_path):
    idx_svg = SCRIPT_FILES.index("core/svg_dom.js")
    assert SCRIPT_FILES[idx_svg + 1] == "core/glyphs.js"
    assert SCRIPT_FILES[idx_svg + 2] == "core/panel_engine.js"

    html_path = tmp_path / "wave1_offline.html"
    export_furnas_html(sample_analysis, str(html_path), title="Wave 1 Bundle")
    html_txt = html_path.read_text(encoding="utf-8")
    for marker in (
        "KLensGlyphs",
        "KLensPanelEngine",
        "KLensPanels",
        "Noto Serif",
        "Adwaita Sans",
        "JetBrainsMono NF",
        "#FBF9F5",
        "#246B5A",
    ):
        assert marker in html_txt

    svg_dom_path = json.dumps(str(UI_ASSETS_DIR / "core" / "svg_dom.js"))
    res = _run_node_json(
        f"""
        const Svg = require({svg_dom_path});
        const requiredArchival = [
          "paper", "strata", "strataWarm", "ruleHeavy", "rule", "ruleSoft",
          "viridian", "viridianSoft", "terracotta", "terracottaSoft",
          "ochre", "ochreSoft", "indigo", "indigoSoft",
          "aubergine", "aubergineSoft", "stone", "stoneSoft",
          "mineralPalette", "fontSerif", "fontSans", "fontMono"
        ];
        const requiredLegacy = [
          "bg", "panel", "border", "grid", "ink", "inkStrong", "inkMuted",
          "cyan", "emerald", "amber", "rose", "violet", "palette"
        ];
        const check = (theme) => ({{
          missingArchival: requiredArchival.filter((k) => theme[k] == null),
          missingLegacy: requiredLegacy.filter((k) => theme[k] == null),
          paletteLen: Array.isArray(theme.mineralPalette) ? theme.mineralPalette.length : 0,
        }});
        process.stdout.write(JSON.stringify({{
          paper: check(Svg.THEMES.paper),
          dark: check(Svg.THEMES.dark),
          paperBg: Svg.THEMES.paper.bg,
          paperStrata: Svg.THEMES.paper.strata,
          paperPanel: Svg.THEMES.paper.panel,
          darkPaper: Svg.THEMES.dark.paper,
          darkBg: Svg.THEMES.dark.bg,
        }}));
        """
    )
    assert res["paper"]["missingArchival"] == []
    assert res["paper"]["missingLegacy"] == []
    assert res["dark"]["missingArchival"] == []
    assert res["dark"]["missingLegacy"] == []
    assert res["paper"]["paletteLen"] == 8
    assert res["dark"]["paletteLen"] == 8
    assert res["paperBg"].lower() == "#fbf9f5"
    assert res["paperStrata"].lower() == "#ffffff"
    assert res["paperPanel"].lower() == "#ffffff"
    assert res["darkPaper"].lower() == "#0a0e17"
    assert res["darkBg"].lower() == "#060a14"


def test_wave1_voice_glyphs_and_archival_primitives_both_themes(sample_analysis):
    svg_dom_path = json.dumps(str(UI_ASSETS_DIR / "core" / "svg_dom.js"))
    glyphs_path = json.dumps(str(UI_ASSETS_DIR / "core" / "glyphs.js"))
    res = _run_node_json(
        f"""
        const fs = require("node:fs");
        const Svg = require({svg_dom_path});
        globalThis.KLensSvg = Svg;
        const Glyphs = require({glyphs_path});
        const realBundle = JSON.parse(fs.readFileSync(0, "utf8"));

        const realProfiles = Glyphs.buildSpeakerProfileMap(realBundle);
        const syntheticBundle = {{
          speakers: [
            {{ id: 0, name: "Chair Bonner", short_name: "Bonner", base_triad_role: "Orthogonal" }},
            {{ id: 1, name: "Agent Sigma", short_name: "Sigma", base_triad_role: "Orthogonal" }},
            {{ id: 2, name: "Agent Delta", short_name: "Delta", base_triad_role: "Contrarian" }},
          ],
          lenses: {{
            triad: {{
              orthogonal_agent_detected: "Agent Sigma",
              agents: [
                {{ speaker: "Chair Bonner", role: "Orthogonal", d_local: 0.4, transverse_decoupling: 0.7 }},
                {{ speaker: "Agent Sigma", role: "Orthogonal", d_local: 0.6, transverse_decoupling: 0.9 }},
                {{ speaker: "Agent Delta", role: "Contrarian", d_local: 0.8, transverse_decoupling: 0.5 }},
              ],
            }},
            geometry: {{
              procedural_facilitators: ["Chair Bonner"],
              extended_roles: {{ "Chair Bonner": "Procedural Facilitator", "Agent Sigma": "Substantive Orthogonal" }},
              layer2_tags: {{ "Chair Bonner": ["Procedural Facilitator"] }},
              speaker_profiles: [
                {{ speaker: "Chair Bonner", procedural_score: 0.74, layer2_tags: ["Procedural Facilitator"] }},
                {{ speaker: "Agent Sigma", procedural_score: 0.12, layer2_tags: [] }},
              ],
            }},
            integrity: {{
              agent_profiles: [
                {{ speaker: "Chair Bonner", anchoring_a: 1.1, uptake_u: 0.6, belief_fit_r2: 0.14 }},
                {{ speaker: "Agent Sigma", anchoring_a: 2.3, uptake_u: 1.4, belief_fit_r2: 0.62 }},
              ],
            }},
          }},
        }};
        const synthProfiles = Glyphs.buildSpeakerProfileMap(syntheticBundle);

        const renderPlate = (themeName) => Svg.withTheme(themeName, () => {{
          const T = Svg.THEME;
          const ctx = Svg.createContext({{ virtual: true }});
          const svg = ctx.svgRoot(960, 560);
          Glyphs.drawMasthead(svg, 960, {{
            plateId: "PLATE I",
            domainTag: "DEBATE",
            title: "Archival Observatory Primitive Verification",
            subtitle: "Dispute Axis: Cooperative Convergence vs. Orthogonal Framing",
            metaRight: "R1–R10 · N=5",
            kpis: [
              {{ label: "SPECTRAL |λ₂|", value: "0.84", accent: T.indigo }},
              {{ label: "CHANNELS K*", value: "3.12", accent: T.viridian }},
            ],
          }});
          Glyphs.drawSectionHeader(svg, 40, 120, 880, "A", "Voice Glyph Taxonomy", "ADR-003 §2.5");

          const specs = [
            {{ cx: 100, cy: 200, role: "Consensus", anchoringNorm: 0.7, uptakeNorm: 0.8, active: true }},
            {{ cx: 190, cy: 200, role: "Contrarian", anchoringNorm: 0.85, uptakeNorm: 0.65, active: true }},
            {{ cx: 280, cy: 200, role: "Outlier", anchoringNorm: 0.5, uptakeNorm: 0.55, active: true }},
            {{ cx: 370, cy: 200, role: "Orthogonal", anchoringNorm: 0.9, uptakeNorm: 0.9, active: true }},
            {{ cx: 460, cy: 200, role: "Orthogonal", isProcedural: true, anchoringNorm: 0.6, uptakeNorm: 0.5, active: true }},
            {{ cx: 550, cy: 200, role: "Consensus", anchoringNorm: 0.65, uptakeNorm: 0.6, active: false }},
            {{ cx: 640, cy: 200, role: "Contrarian", anchoringNorm: 0.75, uptakeNorm: 0.7, active: true, r2: 0.14 }},
            {{ cx: 730, cy: 200, role: "Outlier", anchoringNorm: 0.8, uptakeNorm: 0.6, active: true, warmupLocked: true }},
          ];
          const nodes = specs.map((sp) => Glyphs.drawVoiceGlyph(svg, sp));

          Glyphs.drawLupiGlyphKey(svg, 40, 260, 880, {{ showRoles: true }});
          Glyphs.drawNotApplicableCell(svg, 40, 350, 96, 28, "n/a");
          Glyphs.drawWarmupVeil(svg, 160, 350, 260, 110, {{
            title: "Koopman Operator Veiled",
            phase: "PHASE I · GENESIS",
            roundsNeeded: "Calibrating · 2/4 rounds",
          }});
          Glyphs.curvedLeader(svg, 460, 380, 560, 420);
          Glyphs.drawColophon(svg, 960, 560, "KLens Archival Observatory", "WAVE 1 TEST");

          const warmupNode = nodes[7];
          const warmupArcPaths = warmupNode.children.filter((c) => c.tag === "path");
          const activeUnlockedArcPaths = nodes[0].children.filter((c) => c.tag === "path");

          const solved = Glyphs.solveBoxLabels(
            [
              {{ id: "a", ax: 200, ay: 200, w: 72, h: 18, priority: 3 }},
              {{ id: "b", ax: 204, ay: 202, w: 72, h: 18, priority: 2 }},
              {{ id: "c", ax: 198, ay: 198, w: 72, h: 18, priority: 1 }},
              {{ id: "d", ax: 206, ay: 204, w: 72, h: 18, priority: 0 }},
            ],
            {{ x: 40, y: 40, w: 500, h: 360 }},
            [{{ x: 188, y: 188, w: 28, h: 28 }}]
          );
          let labelOverlaps = 0;
          for (let i = 0; i < solved.length; i++) {{
            for (let j = i + 1; j < solved.length; j++) {{
              const a = solved[i].box;
              const b = solved[j].box;
              if (a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y) {{
                labelOverlaps++;
              }}
            }}
          }}

          return {{
            xml: Svg.serialize(svg),
            warmupArcCount: warmupArcPaths.length,
            unlockedArcCount: activeUnlockedArcPaths.length,
            labelOverlaps,
          }};
        }});

        process.stdout.write(JSON.stringify({{
          realCount: realProfiles.size,
          chairProc: synthProfiles.get(0).isProcedural,
          chairLowConf: synthProfiles.get(0).lowConfidence,
          sigmaProc: synthProfiles.get(1).isProcedural,
          sigmaOrtho: synthProfiles.get(1).isOrthogonal,
          paper: renderPlate("paper"),
          dark: renderPlate("dark"),
        }}));
        """,
        stdin_obj=sample_analysis.bundle,
    )

    assert res["realCount"] == len(sample_analysis.bundle["speakers"])
    assert res["chairProc"] is True
    assert res["chairLowConf"] is True
    assert res["sigmaProc"] is False
    assert res["sigmaOrtho"] is True

    for theme_name in ("paper", "dark"):
        plate = res[theme_name]
        xml = plate["xml"]
        assert "NaN" not in xml and "undefined" not in xml
        assert plate["warmupArcCount"] == 0
        assert plate["unlockedArcCount"] == 1
        assert plate["labelOverlaps"] == 0
        root = ET.fromstring(xml)
        assert root.tag.endswith("svg")
        for marker in (
            'data-role="consensus"',
            'data-role="contrarian"',
            'data-role="outlier"',
            'data-role="orthogonal"',
            'data-role="procedural"',
            'data-active="false"',
            'data-confidence="low"',
            'data-warmup="locked"',
            'data-applicability="not_applicable"',
            "HOW TO READ THE VOICE GLYPH",
            "Koopman Operator Veiled",
        ):
            assert marker in xml

    assert "#fbf9f5" in res["paper"]["xml"].lower()
    assert "#246b5a" in res["paper"]["xml"].lower()
    assert "#6b427d" in res["paper"]["xml"].lower()
    assert "#0a0e17" in res["dark"]["xml"].lower()
    assert "#34d399" in res["dark"]["xml"].lower()
    assert "#c084fc" in res["dark"]["xml"].lower()


def test_wave1_panel_engine_and_atomic_registry(sample_analysis):
    svg_dom_path = json.dumps(str(UI_ASSETS_DIR / "core" / "svg_dom.js"))
    glyphs_path = json.dumps(str(UI_ASSETS_DIR / "core" / "glyphs.js"))
    panel_engine_path = json.dumps(str(UI_ASSETS_DIR / "core" / "panel_engine.js"))
    res = _run_node_json(
        f"""
        const fs = require("node:fs");
        const Svg = require({svg_dom_path});
        globalThis.KLensSvg = Svg;
        const Glyphs = require({glyphs_path});
        globalThis.KLensGlyphs = Glyphs;
        const Engine = require({panel_engine_path});
        const Panels = Engine.Panels;
        const bundle = JSON.parse(fs.readFileSync(0, "utf8"));

        const bounds = {{
          stay: Engine.hystereticBound(1.0, 0.95, 1.0),
          grow1: Engine.hystereticBound(1.0, 0.97, 1.0),
          stay2: Engine.hystereticBound(1.5, 1.44, 1.0),
          grow2: Engine.hystereticBound(1.5, 1.45, 1.0),
          noShrink: Engine.hystereticBound(2.25, 0.2, 1.0),
          init: Engine.hystereticBound(null, 0.4, 1.0),
        }};

        const vSpring = new Engine.SpringTracker({{ virtual: true }});
        const snap1 = vSpring.setTarget("spk:0", {{ x: 42, y: 84 }});
        const snap2 = vSpring.setTarget("spk:0", {{ x: 110, y: 20 }});

        const liveSpring = new Engine.SpringTracker({{ virtual: false, omega: 16 }});
        liveSpring.setTarget("spk:0", {{ x: 0, y: 0 }});
        liveSpring.setTarget("spk:0", {{ x: 100, y: 50 }});
        let overshoot = false;
        for (let i = 0; i < 90; i++) {{
          liveSpring.step(1 / 60);
          const cur = liveSpring.get("spk:0");
          if (cur.x > 100.01 || cur.y > 50.01) overshoot = true;
        }}
        const finalLive = liveSpring.get("spk:0");

        const ctx = Svg.createContext({{ virtual: true }});
        const svg = ctx.svgRoot(640, 400);
        const panel = Engine.createLayeredPanel(svg, {{
          id: "test-panel",
          x: 20,
          y: 30,
          width: 400,
          height: 260,
          clip: true,
        }});
        let frameBuilds = 0;
        panel.mountFrame("sig-v1", (layer) => {{
          frameBuilds++;
          Svg.el(layer, "line", {{ x1: 0, y1: 130, x2: 400, y2: 130, stroke: Svg.THEME.rule }});
        }});
        panel.mountFrame("sig-v1", () => {{ frameBuilds++; }});
        panel.mountFrame("sig-v2", (layer) => {{
          frameBuilds++;
          Svg.el(layer, "line", {{ x1: 0, y1: 130, x2: 400, y2: 130, stroke: Svg.THEME.ruleHeavy }});
        }});

        panel.appendInk("r1", (slot) => Svg.el(slot, "path", {{ d: "M 10 10 L 50 40", stroke: Svg.THEME.indigo, fill: "none" }}));
        panel.appendInk("r1", (slot) => Svg.el(slot, "path", {{ d: "M 0 0 L 99 99", stroke: Svg.THEME.terracotta, fill: "none" }}));
        panel.appendInk("r2", (slot) => Svg.el(slot, "path", {{ d: "M 50 40 L 90 80", stroke: Svg.THEME.indigo, fill: "none" }}));

        panel.syncEntity("spk:0", {{ x: 40, y: 60 }}, (g) => Glyphs.drawVoiceGlyph(g, {{ cx: 0, cy: 0, role: "Consensus" }}));
        panel.syncEntity("spk:0", {{ x: 140, y: 120 }}, (g) => Glyphs.drawVoiceGlyph(g, {{ cx: 0, cy: 0, role: "Consensus" }}));
        panel.syncEntity("spk:1", {{ x: 200, y: 90 }}, (g) => Glyphs.drawVoiceGlyph(g, {{ cx: 0, cy: 0, role: "Orthogonal" }}));
        const entitiesBeforePrune = panel.entitiesLayer.children.length;
        panel.pruneEntities(["spk:0"]);
        const entitiesAfterPrune = panel.entitiesLayer.children.length;
        const spk0Transform = Svg.getAttr(panel.entitiesLayer.children[0], "transform");

        Panels.register(
          "triad",
          "unit_probe",
          (p, b) => {{
            p.mountFrame("probe", (frame) => {{
              Svg.el(frame, "circle", {{
                cx: p.rect.width / 2,
                cy: p.rect.height / 2,
                r: 60,
                fill: "none",
                stroke: Svg.THEME.rule,
              }});
            }});
            const count = Array.isArray(b.speakers) ? b.speakers.length : 0;
            for (let i = 0; i < count; i++) {{
              p.syncEntity("spk:" + i, {{ x: 60 + i * 45, y: p.rect.height / 2 }}, (g) => {{
                Glyphs.drawVoiceGlyph(g, {{ cx: 0, cy: 0, role: i === 0 ? "Orthogonal" : "Consensus" }});
              }});
            }}
          }},
          {{ title: "Unit Probe Astrolabe", letter: "A" }}
        );

        const listForTriad = Panels.list("triad");
        const singlePaper = Svg.serialize(
          Panels.renderSinglePanel("triad", "unit_probe", bundle, {{}}, {{ width: 640, height: 420, theme: "paper", virtual: true }})
        );
        const singleDark = Svg.serialize(
          Panels.renderSinglePanel("triad", "unit_probe", bundle, {{}}, {{ width: 640, height: 420, theme: "dark", virtual: true }})
        );
        Panels.unregister("triad", "unit_probe");

        process.stdout.write(JSON.stringify({{
          bounds,
          snap1,
          snap2,
          overshoot,
          finalLive,
          frameBuilds,
          inkCount: panel.inkLayer.children.length,
          entitiesBeforePrune,
          entitiesAfterPrune,
          spk0Transform,
          layeredXml: Svg.serialize(svg),
          listForTriad,
          singlePaper,
          singleDark,
        }}));
        """,
        stdin_obj=sample_analysis.bundle,
    )

    assert res["bounds"]["stay"] == pytest.approx(1.0)
    assert res["bounds"]["grow1"] == pytest.approx(1.5)
    assert res["bounds"]["stay2"] == pytest.approx(1.5)
    assert res["bounds"]["grow2"] == pytest.approx(2.25)
    assert res["bounds"]["noShrink"] == pytest.approx(2.25)
    assert res["bounds"]["init"] == pytest.approx(1.0)

    assert res["snap1"] == {"x": 42, "y": 84, "settled": True}
    assert res["snap2"] == {"x": 110, "y": 20, "settled": True}
    assert res["overshoot"] is False
    assert res["finalLive"]["settled"] is True
    assert res["finalLive"]["x"] == pytest.approx(100.0)
    assert res["finalLive"]["y"] == pytest.approx(50.0)

    assert res["frameBuilds"] == 2
    assert res["inkCount"] == 2
    assert res["entitiesBeforePrune"] == 2
    assert res["entitiesAfterPrune"] == 1
    assert res["spk0Transform"] == "translate(140,120)"
    assert "unit_probe" in res["listForTriad"]

    for xml in (res["layeredXml"], res["singlePaper"], res["singleDark"]):
        assert "NaN" not in xml and "undefined" not in xml
        root = ET.fromstring(xml)
        assert root.tag.endswith("svg")

    assert 'data-layer="frame"' in res["layeredXml"]
    assert 'data-layer="ink"' in res["layeredXml"]
    assert 'data-layer="entities"' in res["layeredXml"]
    assert "clipPath" in res["layeredXml"]
    assert "#fbf9f5" in res["singlePaper"].lower()
    assert "#060a14" in res["singleDark"].lower()
    assert "UNIT PROBE ASTROLABE" in res["singlePaper"]

    runtime = find_js_runtime()
    assert runtime is not None
    headless_script = str(UI_ASSETS_DIR / "headless_render.mjs")
    proc = subprocess.run(
        [*runtime, headless_script, "--server"],
        input=json.dumps({"id": 7, "style": "triad", "panel": "missing_panel", "bundle": {}}) + "\n",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        check=False,
    )
    assert proc.returncode == 0
    reply = json.loads(proc.stdout.strip())
    assert reply["id"] == 7
    assert reply["ok"] is False
    assert "missing_panel" in reply["error"]


@pytest.mark.parametrize(
    "style,expected_h",
    [
        ("spectrum", 1100),
        ("basins", 1100),
        ("geometry", 1120),
        ("leverage", 1080),
        ("narrative", 1080),
        ("shortcut", 1000),
        ("fields", 1080),
        ("envelopes", 1080),
        ("ribbons", 1040),
        ("evolution", 1040),
        ("telemetry", 1040),
        ("diagnostic", 1060),
    ],
)
def test_wave3_all_12_new_lenses_dossier_both_themes(sample_analysis, style, expected_h):
    for theme in ("paper", "dark"):
        svg_xml = render_lens_svg(sample_analysis.bundle, style, density="dossier", theme=theme)
        assert svg_xml.lstrip().startswith("<svg")
        assert svg_xml.rstrip().endswith("</svg>")
        assert "NaN" not in svg_xml
        assert "undefined" not in svg_xml
        root = ET.fromstring(svg_xml)
        assert int(root.attrib["height"]) == expected_h
        if theme == "paper":
            assert "#fbf9f5" in svg_xml.lower() or "#ffffff" in svg_xml.lower()


@pytest.mark.parametrize(
    "style,panel_id",
    [
        ("spectrum", "waterfall"),
        ("basins", "phase_portrait"),
        ("geometry", "role_matrix"),
        ("leverage", "keystone_quadrant"),
        ("narrative", "catalysts"),
        ("shortcut", "trajectories"),
        ("fields", "elevation"),
        ("envelopes", "membranes"),
        ("ribbons", "spines"),
        ("evolution", "round_small_multiples"),
        ("telemetry", "unit_disk"),
        ("diagnostic", "conic_orthogonality"),
    ],
)
def test_wave3_atomic_panel_rendering_all_new_lenses(sample_analysis, style, panel_id):
    for theme in ("paper", "dark"):
        svg_xml = render_lens_svg(
            sample_analysis.bundle,
            style,
            panel=panel_id,
            width=720,
            height=480,
            theme=theme,
        )
        assert svg_xml.lstrip().startswith("<svg")
        assert svg_xml.rstrip().endswith("</svg>")
        assert "NaN" not in svg_xml
        assert "undefined" not in svg_xml
        root = ET.fromstring(svg_xml)
        assert root.tag.endswith("svg")
        assert int(root.attrib["width"]) == 720
        assert int(root.attrib["height"]) == 480


