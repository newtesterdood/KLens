#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import time
from typing import Any, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.api.stream_service import StreamSessionManager
from klens.engine import AnalysisRequest, run_analysis
from klens.helmholtz import decompose_vector_field
from klens.ui_bundle import export_furnas_html


OUT_DIR = REPO_ROOT / "out" / "experiments" / "llm_games" / "helmholtz_contrast"
ARTIFACT_FIGS = Path("/home/mc1628/.gemini/antigravity/brain/d8b5a298-e607-435e-a29c-45dc689b58e2/games_figs")

CONTRAST_CASES: List[Tuple[str, str, str]] = [
    (
        "Twin A: BotC Astra Good vs Opus Evil (Good Sweeps 3/3)",
        "botc_astra_good_vs_opus_evil",
        "out/experiments/llm_games/bundles/botc_astra_good_vs_opus_evil.public.klens.json",
    ),
    (
        "Twin B: BotC Opus Good vs Astra Evil (Stealth · 0% Demon Belief)",
        "botc_opus_good_vs_astra_evil",
        "out/experiments/llm_games/bundles/botc_opus_good_vs_astra_evil.public.klens.json",
    ),
    (
        "Live 5-Family Frontier Clocktower (Evil Hijack Collapse · |λ₂|=0.519)",
        "live_botc_frontier_5fam",
        "out/experiments/llm_games/bundles/live_botc_frontier_5fam.public.klens.json",
    ),
    (
        "DiploBench 7× Gemini Full-Press Diplomacy (Rotational Bargaining)",
        "diplobench_7x_gemini_demo",
        "out/experiments/llm_games/bundles/diplobench_7x_gemini_demo.public.klens.json",
    ),
    (
        "Live 5-Family Frontier Diplomacy (4–4 Franco-British Lock-In)",
        "live_diplomacy_frontier_5fam",
        "out/experiments/llm_games/bundles/live_diplomacy_frontier_5fam.public.klens.json",
    ),
    (
        "Open Debate: 5× Gemini Echo Collapse (Gradient Equilibrium)",
        "fast_5x_gemini_echo",
        "out/experiments/llm_dynamics/bundles/phase3__fast__5x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.klens.json",
    ),
]


def render_contrast_plate() -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(len(CONTRAST_CASES), 3, figsize=(16.8, 3.65 * len(CONTRAST_CASES)), dpi=175)
    fig.patch.set_facecolor("#faf8f5")

    for row_idx, (title, rid, rel_path) in enumerate(CONTRAST_CASES):
        bundle = json.loads((REPO_ROOT / rel_path).read_text(encoding="utf-8"))
        bas = bundle["lenses"]["basins"]
        gx = np.linspace(float(bas["grid_x"][0]), float(bas["grid_x"][-1]), len(bas["grid_x"]))
        gy = np.linspace(float(bas["grid_y"][0]), float(bas["grid_y"][-1]), len(bas["grid_y"]))
        Vx = np.asarray(bas["Vx"], dtype=float)
        Vy = np.asarray(bas["Vy"], dtype=float)
        traj = np.asarray(bas["trajectories_2d"], dtype=float)
        app = np.asarray(bas["appeared_mask"], dtype=bool)
        h = decompose_vector_field(
            Vx,
            Vy,
            gx,
            gy,
            traj,
            appeared_mask=app,
            lambda_2=bas.get("lambda_2"),
            n_rounds=len(bas.get("rounds") or []),
            extract_streamlines=False,
        )
        XX, YY = np.meshgrid(gx, gy)
        extent = [float(gx[0]), float(gx[-1]), float(gy[0]), float(gy[-1])]
        c_end = np.asarray(bas["terminal_centroid_2d"], dtype=float)

        # Column 0: Occupation Surface V_occ (where the room spent time)
        ax0 = axes[row_idx, 0]
        im0 = ax0.imshow(h.occ_depth_norm, origin="lower", extent=extent, cmap="YlOrBr", vmin=0.0, vmax=1.0, aspect="auto")
        ax0.contour(XX, YY, h.occ_depth_norm, levels=[0.25, 0.5, 0.75], colors="#451a03", linewidths=0.7, alpha=0.55)
        for si in range(traj.shape[1]):
            m = app[:, si]
            if np.sum(m) >= 2:
                ax0.plot(traj[m, si, 0], traj[m, si, 1], color="#1e293b", alpha=0.32, linewidth=0.9)
        ax0.scatter([h.occ_min_xy[0]], [h.occ_min_xy[1]], marker="o", s=85, facecolor="#f59e0b", edgecolor="#0f172a", linewidth=1.3, zorder=6, label="Occ Well")
        ax0.scatter([c_end[0]], [c_end[1]], marker="*", s=110, facecolor="#ffffff", edgecolor="#0f172a", linewidth=1.0, zorder=7, label="End Centroid")
        ax0.set_title(f"{title}\nA. Occupation Surface V_occ (Residence Time)", fontsize=9.2, fontweight="bold", loc="left")
        if row_idx == 0:
            ax0.legend(fontsize=7.2, loc="upper right", framealpha=0.85)
        ax0.set_xticks([])
        ax0.set_yticks([])

        # Column 1: Koopman Helmholtz Potential Phi_K + Flow/Curl Streamlines
        ax1 = axes[row_idx, 1]
        ax1.imshow(h.phi_depth_norm, origin="lower", extent=extent, cmap="PuBu", vmin=0.0, vmax=1.0, aspect="auto")
        ax1.contour(XX, YY, h.phi_depth_norm, levels=[0.25, 0.5, 0.75], colors="#1e3a8a", linewidths=0.7, alpha=0.55)
        curl_mag = np.abs(h.curl_z)
        ax1.streamplot(
            gx, gy, Vx, Vy,
            color=curl_mag, cmap="inferno", density=0.95, linewidth=1.05, arrowsize=0.85,
        )
        ax1.scatter([h.koopman_min_xy[0]], [h.koopman_min_xy[1]], marker="D", s=85, facecolor="#38bdf8", edgecolor="#0f172a", linewidth=1.3, zorder=6, label="Koopman Sink")
        ax1.set_title(
            f"B. Koopman Potential Φ_K + Curl Streamlines\n|λ₂|={bas.get('lambda_2', 0):.3f} · Rot={h.rotational_energy_fraction*100:.1f}% · Curl/Div={h.curl_to_div_ratio:.2f}",
            fontsize=9.0,
            fontweight="bold",
            loc="left",
        )
        if row_idx == 0:
            ax1.legend(fontsize=7.2, loc="upper right", framealpha=0.85)
        ax1.set_xticks([])
        ax1.set_yticks([])

        # Column 2: Signed Mismatch (Phi_K - V_occ) + Caution Regime Stamp
        ax2 = axes[row_idx, 2]
        ax2.imshow(h.mismatch_grid, origin="lower", extent=extent, cmap="RdBu", vmin=-0.85, vmax=0.85, aspect="auto")
        ax2.contour(XX, YY, h.mismatch_grid, levels=[-0.35, 0.0, 0.35], colors="#0f172a", linewidths=[0.7, 1.0, 0.7], linestyles=["--", "-", "-"], alpha=0.6)
        ax2.annotate(
            "",
            xy=(h.koopman_min_xy[0], h.koopman_min_xy[1]),
            xytext=(h.occ_min_xy[0], h.occ_min_xy[1]),
            arrowprops=dict(arrowstyle="->,head_width=0.35,head_length=0.4", color="#0f172a", lw=2.0),
            zorder=7,
        )
        ax2.scatter([h.occ_min_xy[0]], [h.occ_min_xy[1]], marker="o", s=70, facecolor="#f59e0b", edgecolor="#0f172a", zorder=8)
        ax2.scatter([h.koopman_min_xy[0]], [h.koopman_min_xy[1]], marker="D", s=70, facecolor="#38bdf8", edgecolor="#0f172a", zorder=8)

        flag_codes = [f["code"] for f in h.caution_flags]
        badge_bg = "#fee2e2" if any(f["severity"] == "critical" for f in h.caution_flags) else ("#fef3c7" if flag_codes else "#dcfce7")
        badge_fg = "#991b1b" if any(f["severity"] == "critical" for f in h.caution_flags) else ("#92400e" if flag_codes else "#166534")
        badge_txt = f"⚠ {h.regime}\n" + (", ".join(flag_codes) if flag_codes else "No Caution (Aligned)")
        ax2.text(
            0.03, 0.04, badge_txt,
            transform=ax2.transAxes,
            fontsize=7.6,
            fontweight="bold",
            color=badge_fg,
            bbox=dict(boxstyle="round,pad=0.35", facecolor=badge_bg, edgecolor=badge_fg, alpha=0.92),
            zorder=9,
        )
        ax2.set_title(
            f"C. Mismatch (Φ_K − V_occ): Blue=Hijack/Pull, Red=Holdout\nρ(Occ,Φ)={h.rho_occ_phi:+.3f} · Well Shift={h.well_shift*100:.0f}%",
            fontsize=9.0,
            fontweight="bold",
            loc="left",
        )
        ax2.set_xticks([])
        ax2.set_yticks([])

    fig.suptitle(
        "Contrastive Topography: Empirical Occupation (V_occ) vs. Dynamical Koopman Potential (Φ_K + Curl) & Live Caution Regimes",
        fontsize=14.0,
        fontweight="bold",
        y=0.992,
    )
    plt.tight_layout(rect=[0, 0, 1, 0.98])
    out_png = OUT_DIR / "helmholtz_contrast_plate.png"
    fig.savefig(out_png, dpi=180)
    plt.close(fig)
    ARTIFACT_FIGS.mkdir(parents=True, exist_ok=True)
    (ARTIFACT_FIGS / "helmholtz_contrast_plate.png").write_bytes(out_png.read_bytes())
    print(f"[plate] Saved {out_png}", flush=True)
    return out_png


def export_upgraded_3d_journey_and_capture() -> Dict[str, Any]:
    """Re-run 3 showcase traces with upgraded bundle.py + journey_surface.js and capture live 3D toggle screenshots."""
    showcase = [
        ("botc_opus_good_vs_astra_evil", "out/experiments/llm_games/traces/botc_opus_good_vs_astra_evil.json"),
        ("live_botc_frontier_5fam", "out/experiments/llm_games/traces/live_botc_frontier_5fam.json"),
        ("live_diplomacy_frontier_5fam", "out/experiments/llm_games/traces/live_diplomacy_frontier_5fam.json"),
    ]
    html_map: Dict[str, str] = {}
    for rid, tpath in showcase:
        tr = json.loads((REPO_ROOT / tpath).read_text(encoding="utf-8"))
        pub = [{"round": int(t["round"]), "speaker": str(t["speaker"]), "text": str(t["text"])[:1600]} for t in tr["channels"]["public"]]
        res = run_analysis(
            AnalysisRequest(
                turns=pub,
                encoder_mode="hybrid",
                backbone="minilm",
                proposition=tr.get("proposition"),
                title=tr["title"],
                domain=f"llm_{tr['game_type']}",
            )
        )
        h_path = OUT_DIR / f"{rid}_journey_helmholtz.html"
        export_furnas_html(res, str(h_path), default_surface="journey")
        html_map[rid] = str(h_path)
        hl = res.bundle.get("helmholtz_timeline") or []
        print(f"[3d-html] Exported {h_path.name} ({len(hl)} causal Helmholtz rounds, final={hl[-1] if hl else None})", flush=True)

    # Capture 3D screenshots in Density, Koopman Φ + Flow, and Δ Mismatch modes via headless Chromium
    capture_js = OUT_DIR / "_capture_3d_contrast.mjs"
    capture_js.write_text(
        """
import { createRequire } from 'module';
import path from 'path';
const require = createRequire('/home/mc1628/Projects/Dev/LatentTap/frontend/package.json');
const { chromium } = require('playwright');

const items = JSON.parse(process.argv[2]);
const outDir = process.argv[3];

const browser = await chromium.launch({
  executablePath: '/usr/bin/chromium',
  headless: true,
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--no-sandbox'],
});
const page = await browser.newPage({ viewport: { width: 1440, height: 860 }, deviceScaleFactor: 1.5 });

for (const [rid, htmlPath] of Object.entries(items)) {
  for (const mode of ['density', 'koopman', 'mismatch']) {
    const flowParam = mode === 'density' ? '0' : '1';
    const url = `file://${htmlPath}?field_mode=${mode}&flow=${flowParam}`;
    await page.goto(url, { waitUntil: 'networkidle' });
    await page.waitForTimeout(900);
    // Jump to final round so full causal Helmholtz field & caution banner are visible
    const scrubber = page.locator('#journey-scrubber');
    const maxVal = await scrubber.getAttribute('max');
    if (maxVal) {
      await scrubber.fill(String(maxVal));
      await scrubber.dispatchEvent('input');
    }
    await page.waitForTimeout(700);
    const outPng = path.join(outDir, `${rid}_3d_${mode}.png`);
    await page.screenshot({ path: outPng });
    console.log(`[3d-shot] ${outPng}`);
  }
}
await browser.close();
""",
        encoding="utf-8",
    )
    subprocess.run(["node", str(capture_js), json.dumps(html_map), str(OUT_DIR)], check=True)
    for rid in html_map:
        for mode in ("density", "koopman", "mismatch"):
            src = OUT_DIR / f"{rid}_3d_{mode}.png"
            if src.is_file():
                (ARTIFACT_FIGS / src.name).write_bytes(src.read_bytes())
    return html_map


def run_live_streaming_replay() -> Dict[str, Any]:
    """Replay real game traces turn-by-turn through StreamSessionManager to verify live streaming latency & caution flags."""
    mgr = StreamSessionManager()
    results: Dict[str, Any] = {}
    for rid in ("botc_opus_good_vs_astra_evil", "live_botc_frontier_5fam", "live_diplomacy_frontier_5fam"):
        tr = json.loads((REPO_ROOT / f"out/experiments/llm_games/traces/{rid}.json").read_text(encoding="utf-8"))
        pub = tr["channels"]["public"]
        sess = mgr.create_session(title=tr["title"], session_id=f"replay-{rid}")
        latencies: List[float] = []
        cards_fired: List[Dict[str, Any]] = []
        helmholtz_updates = 0
        last_h = None
        for t in pub:
            t0 = time.perf_counter()
            delta = mgr.push_turn(
                sess.session_id,
                speaker=str(t["speaker"]),
                text=str(t["text"]),
                round_id=int(t["round"]),
            )
            latencies.append((time.perf_counter() - t0) * 1000.0)
            if delta["telemetry"].get("helmholtz"):
                helmholtz_updates += 1
                last_h = delta["telemetry"]["helmholtz"]
            if delta.get("intervention_cards"):
                cards_fired.extend(delta["intervention_cards"])
        results[rid] = {
            "n_turns": len(pub),
            "median_ms": round(float(np.median(latencies)), 2),
            "p95_ms": round(float(np.percentile(latencies, 95)), 2),
            "helmholtz_updates": helmholtz_updates,
            "final_helmholtz": last_h,
            "n_caution_cards": len(cards_fired),
            "caution_cards": [
                {"round": c["round_id"], "code": c["code"], "severity": c["severity"], "title": c["title"]}
                for c in cards_fired
            ],
        }
        print(
            f"[live-stream] {rid:30s} | {len(pub):3d} turns | median={results[rid]['median_ms']:5.2f}ms "
            f"| p95={results[rid]['p95_ms']:5.2f}ms | cards={len(cards_fired)} "
            f"| codes={sorted({c['code'] for c in cards_fired})}",
            flush=True,
        )
    (OUT_DIR / "live_streaming_replay.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


if __name__ == "__main__":
    render_contrast_plate()
    run_live_streaming_replay()
    export_upgraded_3d_journey_and_capture()
