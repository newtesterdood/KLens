#!/usr/bin/env python3
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import sys
import time
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy import stats
from sklearn.metrics import roc_auc_score

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.engine import AnalysisRequest, run_analysis
from scripts.experiments.gap_close.run_matched_controls import (
    _bootstrap_auc_ci,
    _extract_botc_seat_geometry_from_bundle,
    _logit_wald,
)
from scripts.experiments.llm_games.adapters import ingest_botc_game

OUT_ROOT = REPO_ROOT / "out" / "experiments" / "gap_close"
RAW_CACHE = OUT_ROOT / "raw_cache"
MIRROR_CACHE = OUT_ROOT / "mirror_botc_bundles"


def _strip_n(s: str) -> str:
    return re.sub(r"^\d+[×x]\s*", "", str(s or "")).strip()


def main() -> None:
    t0 = time.perf_counter()
    MIRROR_CACHE.mkdir(parents=True, exist_ok=True)
    idx = json.loads((RAW_CACHE / "botc_index.json").read_text(encoding="utf-8"))
    games = idx["games"]

    # 1) Pure exact same-model mirror games (100% identical model on Good and Evil, uncoached baselines!)
    pure_baselines = [
        g for g in games
        if ("pure-baseline" in str(g.get("id", "")) or str(g.get("id", "")).endswith("/uncoached"))
        and _strip_n(g.get("good")) == _strip_n(g.get("evil"))
        and "+" not in str(g.get("good", ""))
        and int(g.get("days") or 0) >= 3
        and int(g.get("players") or 0) >= 8
    ]
    # Take all 15 independent v17 pure-baseline games (7 DeepSeek + 8 GLM-Flash) + 9 independent uncoached GLM 5.3 mirror games = 24 games
    pb_v17 = [g for g in pure_baselines if str(g["id"]).startswith("v17/") and "pure-baseline" in str(g["id"])]
    pb_glm = [g for g in pure_baselines if str(g["id"]).endswith("/uncoached") and "glm53fast" in str(g["id"])][:9]
    pb_ds_unc = [g for g in pure_baselines if str(g["id"]).endswith("/uncoached") and "dsv41new" in str(g["id"])][:6]
    selected = sorted(pb_v17, key=lambda x: x["id"]) + sorted(pb_glm, key=lambda x: x["id"]) + sorted(pb_ds_unc, key=lambda x: x["id"])
    print(f"[mirror] Selected {len(selected)} exact same-model mirror BotC games", flush=True)

    seat_rows: List[Dict[str, Any]] = []
    games_ok = 0
    for k, g in enumerate(selected, start=1):
        gid = str(g["id"])
        safe_id = "mirror_" + re.sub(r"[^a-zA-Z0-9_-]+", "_", gid)
        bp = MIRROR_CACHE / f"{safe_id}.klens.json"
        tp = MIRROR_CACHE / f"{safe_id}.trace.json"

        if bp.is_file() and tp.is_file():
            b = json.loads(bp.read_text(encoding="utf-8"))
            tr = json.loads(tp.read_text(encoding="utf-8"))
        else:
            spec = {
                "run_id": safe_id,
                "game_id": gid,
                "pair_group": str(g.get("batch", "mirror")),
                "label": f"Mirror BotC #{k:02d}: {g.get('good')} vs {g.get('evil')} ({g.get('winner')} wins)",
            }
            try:
                tr = ingest_botc_game(spec)
            except Exception as e:
                print(f"  [warn] failed {gid}: {e}", flush=True)
                continue
            pub_turns = (tr.get("channels") or {}).get("public") or []
            if len({int(t["round"]) for t in pub_turns}) < 3:
                continue
            res = run_analysis(
                AnalysisRequest(
                    turns=pub_turns,
                    encoder_mode="hybrid",
                    backbone="minilm",
                    proposition=tr.get("proposition"),
                    title=spec["label"],
                    domain="adversarial_game",
                )
            )
            b = res.bundle
            bp.write_text(json.dumps(b), encoding="utf-8")
            tp.write_text(json.dumps(tr), encoding="utf-8")

        pub_turns = (tr.get("channels") or {}).get("public") or []
        seats = tr.get("seats") or {}
        mods = {str(v.get("model") or "") for v in seats.values()}
        assert len(mods) == 1, f"Not a mirror game: {gid} -> {mods}"
        srows = _extract_botc_seat_geometry_from_bundle(b, seats, pub_turns, safe_id, "mirror")
        for sr in srows:
            sr["model"] = next(iter(mods))
        seat_rows.extend(srows)
        games_ok += 1
        if games_ok % 6 == 0 or games_ok == len(selected):
            print(f"  [mirror] {games_ok}/{len(selected)} ready ({len(seat_rows)} seats, {time.perf_counter()-t0:.1f}s)", flush=True)

    y = np.array([r["is_evil"] for r in seat_rows], dtype=int)
    metrics = [
        "rim_index",
        "dist_room_2d",
        "anchor_score",
        "radial_velocity",
        "rounds_spoken",
        "frac_rounds_spoken",
        "last_round_frac",
        "total_words",
        "words_per_turn",
        "mattr_25",
        "role_kw_per_100w",
    ]
    univariate = {}
    print(f"\n=== EXACT SAME-MODEL MIRROR BOTC ({games_ok} GAMES, n={len(seat_rows)} SEATS, evil={int(y.sum())}) ===")
    for fk in metrics:
        ev = [r[fk] for r in seat_rows if r["is_evil"] == 1]
        gd = [r[fk] for r in seat_rows if r["is_evil"] == 0]
        auc, lo, hi = _bootstrap_auc_ci(y, [r[fk] for r in seat_rows])
        u = stats.mannwhitneyu(ev, gd, alternative="two-sided")
        univariate[fk] = {
            "evil_mean": round(float(np.mean(ev)), 4),
            "good_mean": round(float(np.mean(gd)), 4),
            "auroc": auc,
            "ci95": [lo, hi],
            "mw_p": round(float(u.pvalue), 6),
        }
        print(f"  {fk:20s}: Evil={np.mean(ev):8.4f} Good={np.mean(gd):8.4f} | AUC={auc:.4f} [{lo:.3f},{hi:.3f}] | p={u.pvalue:.6f}")

    # Multivariate logit on mirror games
    X_mat = np.column_stack([
        [r["rim_index"] for r in seat_rows],
        [r["frac_rounds_spoken"] for r in seat_rows],
        [r["last_round_frac"] for r in seat_rows],
        [math.log1p(r["total_words"]) for r in seat_rows],
        [r["words_per_turn"] for r in seat_rows],
        [r["mattr_25"] for r in seat_rows],
        [r["role_kw_per_100w"] for r in seat_rows],
    ])
    logit_res = _logit_wald(y, X_mat, ["rim_index", "frac_rounds_spoken", "last_round_frac", "log_total_words", "words_per_turn", "mattr_25", "role_kw_per_100w"])
    print("\n=== MIRROR MULTIVARIATE LOGIT (rim_index + covariates) ===")
    for fk, v in logit_res["terms"].items():
        print(f"  {fk:20s}: beta={v['beta_std']:+.4f} OR={v['odds_ratio_per_sd']:5.2f} z={v['z']:+.3f} p={v['p']:.6f}")

    # Separate logit using anchor_score directly (without dist_room_2d)
    X_anc = np.column_stack([
        [-r["anchor_score"] for r in seat_rows],
        [r["dist_room_2d"] for r in seat_rows],
        [r["frac_rounds_spoken"] for r in seat_rows],
        [r["last_round_frac"] for r in seat_rows],
        [math.log1p(r["total_words"]) for r in seat_rows],
        [r["words_per_turn"] for r in seat_rows],
        [r["mattr_25"] for r in seat_rows],
        [r["role_kw_per_100w"] for r in seat_rows],
    ])
    logit_split = _logit_wald(y, X_anc, ["neg_anchor_score", "dist_room_2d", "frac_rounds_spoken", "last_round_frac", "log_total_words", "words_per_turn", "mattr_25", "role_kw_per_100w"])
    print("\n=== MIRROR MULTIVARIATE LOGIT (neg_anchor vs dist_room_2d separated) ===")
    for fk in ("neg_anchor_score", "dist_room_2d"):
        v = logit_split["terms"][fk]
        print(f"  {fk:20s}: beta={v['beta_std']:+.4f} OR={v['odds_ratio_per_sd']:5.2f} z={v['z']:+.3f} p={v['p']:.6f}")

    # Per-model breakdown across mirror games
    by_mod: Dict[str, Any] = {}
    for mod in sorted({r["model"] for r in seat_rows}):
        sub = [r for r in seat_rows if r["model"] == mod]
        ys = [r["is_evil"] for r in sub]
        by_mod[mod] = {
            "n_seats": len(sub),
            "n_evil": int(sum(ys)),
            "rim_auroc": _bootstrap_auc_ci(ys, [r["rim_index"] for r in sub]),
            "dist_auroc": _bootstrap_auc_ci(ys, [r["dist_room_2d"] for r in sub]),
            "neg_anchor_auroc": _bootstrap_auc_ci(ys, [-r["anchor_score"] for r in sub]),
        }
        print(f"  [Model {mod}] n={len(sub)} evil={sum(ys)} | rim={by_mod[mod]['rim_auroc'][0]:.3f} dist={by_mod[mod]['dist_auroc'][0]:.3f} neg_anchor={by_mod[mod]['neg_anchor_auroc'][0]:.3f}")

    out_p = OUT_ROOT / "botc_mirror_control_results.json"
    out_p.write_text(
        json.dumps(
            {
                "n_games": games_ok,
                "n_seats": len(seat_rows),
                "n_evil": int(y.sum()),
                "elapsed_sec": round(time.perf_counter() - t0, 1),
                "univariate": univariate,
                "multivariate_logit_rim": logit_res,
                "multivariate_logit_split": logit_split,
                "by_model": by_mod,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\n[DONE] Saved {out_p} in {time.perf_counter()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
