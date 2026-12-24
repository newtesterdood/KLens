#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.render_svg import HeadlessSvgRenderer, rasterize_svg, resolve_render_layout

OUT_DIR = REPO_ROOT / "out" / "experiments" / "llm_dynamics"

TARGET_RUNS = [
    ("frontier_3x_opus", "frontier__frontier__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1"),
    ("frontier_3x_grok47", "frontier__frontier__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1"),
    ("frontier_3x_dspro", "frontier__frontier__3x_deepseek__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1"),
    ("frontier_mix3", "frontier__frontier__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1"),
    ("fast_3x_grok43", "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1"),
    ("fast_3x_gemini", "phase1__fast__3x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1"),
    ("fast_5x_gemini", "phase3__fast__5x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1"),
    ("fast_8x_claude", "phase3__fast__8x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1"),
    ("fast_mix3_space", "phase1__fast__mix3_cl_ge_gp__space_colonization__anti_hedge__r-low__coupled__s1"),
]

STYLES = [
    ("basins", None),
    ("basins", "phase_portrait"),
    ("dynamics", None),
    ("fields", None),
]


def main() -> int:
    dest_root = OUT_DIR / "basins_wells"
    dest_root.mkdir(parents=True, exist_ok=True)
    renderer = HeadlessSvgRenderer()
    manifest = {}
    try:
        for short_name, rid in TARGET_RUNS:
            bpath = OUT_DIR / "bundles" / f"{rid}.klens.json"
            if not bpath.is_file():
                continue
            bundle = json.loads(bpath.read_text(encoding="utf-8"))
            run_out = dest_root / short_name
            run_out.mkdir(parents=True, exist_ok=True)
            manifest[short_name] = {"run_id": rid, "plates": {}}
            for style, panel in STYLES:
                tag = f"{style}_{panel}" if panel else style
                if panel:
                    w, h = 1120, 780
                else:
                    _, w, h = resolve_render_layout(style, density="dossier", width=1320)
                svg_xml = renderer.render_svg(
                    bundle,
                    style,
                    panel=panel,
                    width=w,
                    height=h,
                    density="dossier",
                    theme="paper",
                )
                png_path = run_out / f"{short_name}_{tag}.png"
                rasterize_svg(svg_xml, str(png_path), fmt="png", width=int(w * 1.5), height=int(h * 1.5))
                manifest[short_name]["plates"][tag] = str(png_path)
            print(f"[plates] {short_name} -> {len(manifest[short_name]['plates'])} basin/well plates", flush=True)
    finally:
        renderer.close()

    (dest_root / "plates_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
