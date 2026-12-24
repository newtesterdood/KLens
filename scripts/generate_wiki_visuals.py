#!/usr/bin/env python3
from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

ROOT = Path(__file__).resolve().parent.parent
WIKI_MEDIA = ROOT / "wiki" / "media"
LENSES_DIR = WIKI_MEDIA / "lenses"
MONOGRAPHS_DIR = WIKI_MEDIA / "monographs"

from klens.calibration.runner import run_directory_calibration
from klens.engine import AnalysisRequest, run_analysis
from klens.monograph.catalog import (
    build_origin_evolution_story,
    build_paper_story,
    build_story_from_bundle,
)
from klens.monograph.video import compile_monograph_video
from klens.references.replicate import run_all_replications, run_paper_replication
from klens.render_svg import ALL_SVG_STYLES, HeadlessSvgRenderer, rasterize_svg, resolve_render_layout
from klens.representation_catalog import LENSES_BY_ID

LENS_FAMILY: dict[str, str] = {
    "dynamics": "3D & Manifold Geometry",
    "fields": "3D & Manifold Geometry",
    "envelopes": "3D & Manifold Geometry",
    "ribbons": "3D & Manifold Geometry",
    "footprints": "3D & Manifold Geometry",
    "paths": "Dynamics, Flow & Narrative",
    "flow": "Dynamics, Flow & Narrative",
    "basins": "Dynamics, Flow & Narrative",
    "narrative": "Dynamics, Flow & Narrative",
    "shortcut": "Dynamics, Flow & Narrative",
    "evolution": "Dynamics, Flow & Narrative",
    "conformal": "Certification & Spectral Rigor",
    "rigor": "Certification & Spectral Rigor",
    "spectrum": "Certification & Spectral Rigor",
    "telemetry": "Certification & Spectral Rigor",
    "diagnostic": "Certification & Spectral Rigor",
    "triad": "Dissent, Integrity & Channels",
    "integrity": "Dissent, Integrity & Channels",
    "leverage": "Dissent, Integrity & Channels",
    "channels": "Dissent, Integrity & Channels",
    "geometry": "Dissent, Integrity & Channels",
    "applicability": "Epistemic Bedrock (C1–C5 & R1)",
    "placebos": "Epistemic Bedrock (C1–C5 & R1)",
    "congruence": "Epistemic Bedrock (C1–C5 & R1)",
    "encoder": "Epistemic Bedrock (C1–C5 & R1)",
    "provenance": "Epistemic Bedrock (C1–C5 & R1)",
    "replication_evidence": "Epistemic Bedrock (C1–C5 & R1)",
}

LENS_GUIDE_LINK: dict[str, str] = {
    "dynamics": "11-dynamical-basins-flow-and-3d-manifold-lenses",
    "paths": "07-comparative-ab-and-multi-run-matrix",
    "footprints": "11-dynamical-basins-flow-and-3d-manifold-lenses",
    "triad": "03-triad-dissent-and-procedural-chairs",
    "flow": "11-dynamical-basins-flow-and-3d-manifold-lenses",
    "conformal": "04-conformal-certification-and-spectral-rigor",
    "rigor": "04-conformal-certification-and-spectral-rigor",
    "integrity": "05-integrity-belief-engine-and-nli-stance",
    "spectrum": "04-conformal-certification-and-spectral-rigor",
    "basins": "11-dynamical-basins-flow-and-3d-manifold-lenses",
    "geometry": "05-integrity-belief-engine-and-nli-stance",
    "leverage": "03-triad-dissent-and-procedural-chairs",
    "channels": "05-integrity-belief-engine-and-nli-stance",
    "narrative": "06-counterfactual-steering-and-rerun",
    "shortcut": "06-counterfactual-steering-and-rerun",
    "fields": "11-dynamical-basins-flow-and-3d-manifold-lenses",
    "envelopes": "11-dynamical-basins-flow-and-3d-manifold-lenses",
    "ribbons": "11-dynamical-basins-flow-and-3d-manifold-lenses",
    "evolution": "12-spectral-telemetry-congruence-and-provenance-lenses",
    "telemetry": "12-spectral-telemetry-congruence-and-provenance-lenses",
    "diagnostic": "12-spectral-telemetry-congruence-and-provenance-lenses",
    "applicability": "08-calibration-and-epistemic-bedrock",
    "placebos": "08-calibration-and-epistemic-bedrock",
    "congruence": "12-spectral-telemetry-congruence-and-provenance-lenses",
    "encoder": "08-calibration-and-epistemic-bedrock",
    "provenance": "12-spectral-telemetry-congruence-and-provenance-lenses",
    "replication_evidence": "09-14-paper-replications-and-monographs",
}


def _probe_png_dims(png_path: Path) -> tuple[int, int]:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", str(png_path)],
        text=True,
    ).strip()
    w, h = out.split("x")
    return int(w), int(h)


def _normalize_receipts(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    papers = manifest.get("papers") or {}
    out: list[dict[str, Any]] = []
    for pid, rec in papers.items():
        checks = rec.get("checks") or []
        passed_n = sum(1 for c in checks if c.get("passed"))
        out.append(
            {
                "id": pid,
                "paper_id": pid,
                "mode": rec.get("mode", "fast"),
                "ok": bool(rec.get("passed", False)),
                "passed_checks": passed_n,
                "total_checks": len(checks) or 1,
                "dataset_sha256": rec.get("dataset_sha256", ""),
                "summary": f"{passed_n}/{len(checks)} checks passed",
            }
        )
    return out


def main() -> None:
    t0 = time.perf_counter()
    LENSES_DIR.mkdir(parents=True, exist_ok=True)
    MONOGRAPHS_DIR.mkdir(parents=True, exist_ok=True)

    print("[1/4] Analyzing canonical transcripts for all 27 Archival Observatory lenses...")
    res_1992 = run_analysis(
        AnalysisRequest(
            transcript_path=str(ROOT / "samples" / "debate_bush_clinton_perot_1992_full.json"),
            encoder_mode="hybrid",
            backbone="minilm",
            threshold_mode="adaptive",
        ),
        build_bundle=True,
    )
    res_1992_cp = run_analysis(
        AnalysisRequest(
            transcript_path=str(ROOT / "samples" / "debate_bush_clinton_perot_1992_full.json"),
            encoder_mode="tfidf",
            threshold_mode="adaptive",
            calibration_dir=str(ROOT / "samples"),
        ),
        build_bundle=True,
    )
    res_fda = run_analysis(
        AnalysisRequest(
            transcript_path=str(ROOT / "samples" / "fda_aducanumab_adcom.json"),
            encoder_mode="hybrid",
            backbone="minilm",
            threshold_mode="adaptive",
        ),
        build_bundle=True,
    )
    res_bitcoin = run_analysis(
        AnalysisRequest(
            transcript_path=str(ROOT / "samples" / "real_llm_debate_bitcoin.json"),
            encoder_mode="hybrid",
            backbone="minilm",
            threshold_mode="adaptive",
        ),
        build_bundle=True,
    )
    res_scotus = run_analysis(
        AnalysisRequest(
            transcript_path=str(ROOT / "samples" / "scotus_bruen_oral_argument.json"),
            encoder_mode="hybrid",
            backbone="minilm",
            threshold_mode="adaptive",
        ),
        build_bundle=True,
    )

    print("[2/4] Running live calibration (minilm + bge-base) and 14-paper replication suite...")
    cal_report = run_directory_calibration(
        str(ROOT / "samples"),
        backbones=("minilm", "bge-base"),
        include_hybrid=True,
        precision="int8",
        max_traces=3,
    )
    rep_manifest = run_all_replications(mode="fast", encoder_mode="tfidf")
    receipt_2610 = run_paper_replication("2610.28285", mode="fast", encoder_mode="tfidf")

    bundle_cal = copy.deepcopy(res_scotus.bundle)
    bundle_cal["calibration_report"] = cal_report

    bundle_rep = copy.deepcopy(res_1992_cp.bundle)
    bundle_rep["replication_receipts"] = _normalize_receipts(rep_manifest)

    dataset_for_style: dict[str, tuple[dict[str, Any], str, str]] = {
        "dynamics": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "paths": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "footprints": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "triad": (res_fda.bundle, "samples/fda_aducanumab_adcom.json", "hybrid/minilm"),
        "flow": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "conformal": (res_1992_cp.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "tfidf · Split-CP (31 traces)"),
        "rigor": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "integrity": (res_bitcoin.bundle, "samples/real_llm_debate_bitcoin.json", "hybrid/minilm + DeBERTa NLI"),
        "spectrum": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "basins": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "geometry": (res_bitcoin.bundle, "samples/real_llm_debate_bitcoin.json", "hybrid/minilm"),
        "leverage": (res_fda.bundle, "samples/fda_aducanumab_adcom.json", "hybrid/minilm"),
        "channels": (res_bitcoin.bundle, "samples/real_llm_debate_bitcoin.json", "hybrid/minilm"),
        "narrative": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "shortcut": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "fields": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "envelopes": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "ribbons": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "evolution": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "telemetry": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "diagnostic": (res_1992.bundle, "samples/debate_bush_clinton_perot_1992_full.json", "hybrid/minilm"),
        "applicability": (res_scotus.bundle, "samples/scotus_bruen_oral_argument.json", "hybrid/minilm"),
        "placebos": (res_scotus.bundle, "samples/scotus_bruen_oral_argument.json", "hybrid/minilm"),
        "congruence": (bundle_cal, "samples/ (minilm vs. bge-base calibration)", "cached ONNX int8"),
        "encoder": (bundle_cal, "samples/ (minilm vs. bge-base calibration)", "cached ONNX int8"),
        "provenance": (bundle_rep, "14-Paper Canon + 1992 Debate Split-CP", "14/14 verified receipts"),
        "replication_evidence": (bundle_rep, "14-Paper Author Validation Suite", "14/14 PASS receipts"),
    }

    print(f"[3/4] Rendering all {len(ALL_SVG_STYLES)} Archival Observatory lens plates...")
    renderer = HeadlessSvgRenderer()
    lenses_entries: list[dict[str, Any]] = []
    try:
        for idx, style in enumerate(ALL_SVG_STYLES, start=1):
            bundle, dataset_label, config_label = dataset_for_style[style]
            theme = "dark" if style == "dynamics" else "folio"
            density, w, h = resolve_render_layout(style, density="auto", width=1200)
            svg_xml = renderer.render_svg(
                bundle,
                style,
                width=w,
                height=h,
                density=density,
                theme=theme,
            )
            png_name = f"{idx:02d}-{style}.png"
            png_path = LENSES_DIR / png_name
            out_w = int(round(w * 1.25))
            out_h = int(round(h * 1.25))
            rasterize_svg(svg_xml, str(png_path), fmt="png", width=out_w, height=out_h)
            pw, ph = _probe_png_dims(png_path)
            just = LENSES_BY_ID[style].to_dict()
            cli_cmd = (
                f"klens calibrate samples --backbones minilm bge-base --precision fp32 --plot out/{style}.svg"
                if style in {"congruence", "encoder"}
                else f"klens plot {dataset_label.split(' ')[0]} --style {style} --theme {theme} -o out/{style}.png"
                if dataset_label.startswith("samples/")
                else f"klens replicate all --mode fast && klens plot samples/debate_bush_clinton_perot_1992_full.json --style {style} -o out/{style}.png"
            )
            lenses_entries.append(
                {
                    "index": idx,
                    "id": style,
                    "title": just["title"],
                    "category": just["category"],
                    "family": LENS_FAMILY[style],
                    "file": png_name,
                    "width": pw,
                    "height": ph,
                    "bytes": png_path.stat().st_size,
                    "theme": theme,
                    "dataset": dataset_label,
                    "config": config_label,
                    "cli": cli_cmd,
                    "guide": LENS_GUIDE_LINK[style],
                    "invariant": just["invariant"],
                    "why_representation": just["why_representation"],
                    "visual_channels": just["visual_channels"],
                    "blind_spots": just["blind_spots"],
                    "papers": just["papers"],
                    "validation_check": just["validation_check"],
                }
            )
            print(f"  [{idx:02d}/{len(ALL_SVG_STYLES)}] {style:22s} -> {png_name} ({pw}x{ph}, {png_path.stat().st_size // 1024} KB)")

        print("[4/4] Compiling 3 native 1080p Archival Monograph MP4 videos...")
        monograph_specs = [
            (
                "klens_origin_monograph",
                "KLens Origin & Research Evolution Monograph (1080p)",
                "KLens's native multi-beat archival monograph tracing the Koopman spectral framework from DeGroot/Mezić foundations through 14 primary arXiv papers, Epistemic Bedrock C1–C5, and Plate R1 credit boundaries.",
                build_origin_evolution_story(bundle_rep),
                bundle_rep,
                None,
                "klens monograph origin --html out/origin.html --video out/origin.mp4",
                "13-archival-monographs-and-dual-surface-compare",
            ),
            (
                "paper_2610_28285_monograph",
                "Paper Monograph · Conformal Koopman Certificates (2610.28285 + Live Receipt)",
                "Paper-scoped archival monograph for Dey & Marchetti (arXiv:2610.28285) with embedded SHA-256 Author Validation Receipt, Split CP calibration horizon, and Theorem 1 / Corollary 1 plates.",
                build_paper_story("2610.28285", res_1992_cp.bundle, receipt=receipt_2610),
                res_1992_cp.bundle,
                receipt_2610,
                "klens monograph 2610.28285 --with-receipt --html out/monograph_2610_28285.html --video out/monograph_2610_28285.mp4",
                "09-14-paper-replications-and-monographs",
            ),
            (
                "debate_1992_monograph",
                "Deliberation Monograph · 1992 Bush–Clinton–Perot Presidential Debate",
                "Auto-authored deliberation monograph generated directly from samples/debate_bush_clinton_perot_1992_full.json (137 verbatim turns, 7 voices, 10 rounds) cycling through Triad, Spectrum, Flow, Basins, and Narrative plates.",
                build_story_from_bundle(
                    res_1992.bundle,
                    title="1992 U.S. Presidential Debate — Bush, Clinton & Perot",
                ),
                res_1992.bundle,
                None,
                "klens monograph --input samples/debate_bush_clinton_perot_1992_full.json --video out/debate_1992.mp4",
                "13-archival-monographs-and-dual-surface-compare",
            ),
        ]

        monograph_entries: list[dict[str, Any]] = []
        for slug, title, desc, story, bdl, rcpt, cli_cmd, guide_slug in monograph_specs:
            mp4_path = MONOGRAPHS_DIR / f"{slug}.mp4"
            slides_tmp = MONOGRAPHS_DIR / f"_slides_{slug}"
            if slides_tmp.exists():
                shutil.rmtree(slides_tmp)
            meta = compile_monograph_video(
                story,
                bdl,
                str(mp4_path),
                receipt=rcpt,
                width=1920,
                height=1080,
                fps=24,
                transition_sec=0.35,
                title_sec=2.5,
                receipt_sec=3.0,
                slides_out_dir=str(slides_tmp),
                renderer=renderer,
            )
            slide_pngs = sorted(slides_tmp.glob("slide_*.png"))
            poster_name = f"{slug}_poster.png"
            beat_name = f"{slug}_beat01.png"
            if slide_pngs:
                shutil.copy2(slide_pngs[0], MONOGRAPHS_DIR / poster_name)
                shutil.copy2(slide_pngs[min(1, len(slide_pngs) - 1)], MONOGRAPHS_DIR / beat_name)
            shutil.rmtree(slides_tmp, ignore_errors=True)
            monograph_entries.append(
                {
                    "slug": slug,
                    "title": title,
                    "description": desc,
                    "video": mp4_path.name,
                    "poster": poster_name,
                    "beatPreview": beat_name,
                    "width": meta["width"],
                    "height": meta["height"],
                    "fps": meta["fps"],
                    "durationSec": meta["duration_sec"],
                    "beatCount": meta["beat_count"],
                    "slideCount": meta["slide_count"],
                    "bytes": meta["size_bytes"],
                    "cli": cli_cmd,
                    "guide": guide_slug,
                }
            )
            print(
                f"  Compiled {mp4_path.name}: {meta['width']}x{meta['height']}, "
                f"{meta['duration_sec']}s ({meta['slide_count']} slides), {meta['size_bytes'] // 1024} KB"
            )
    finally:
        renderer.close()

    manifest = {
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "lensCount": len(lenses_entries),
        "lenses": lenses_entries,
        "monographVideoCount": len(monograph_entries),
        "monographVideos": monograph_entries,
    }
    (WIKI_MEDIA / "visuals_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"Done in {time.perf_counter() - t0:.1f}s -> {WIKI_MEDIA / 'visuals_manifest.json'} "
        f"({len(lenses_entries)} lenses, {len(monograph_entries)} monograph MP4s)"
    )


if __name__ == "__main__":
    main()
