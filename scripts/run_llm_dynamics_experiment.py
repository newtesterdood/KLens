#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import List

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.experiments.llm_dynamics.config import (
    MODELS,
    TOPICS,
    plan_frontier_anchor,
    plan_phase1,
    plan_phase2,
    plan_phase3_scaling,
)
from scripts.experiments.llm_dynamics.evaluate import (
    build_side_by_side_video,
    evaluate_cohort_two_axis,
    evaluate_single_run,
    write_summary_tables,
)
from scripts.experiments.llm_dynamics.openrouter import OpenRouterClient
from scripts.experiments.llm_dynamics.runner import run_plan, run_reasoning_probe


DEFAULT_OUT_DIR = REPO_ROOT / "out" / "experiments" / "llm_dynamics"


def _cmd_probe(args: argparse.Namespace) -> int:
    client = OpenRouterClient()
    keys = [k.strip() for k in args.models.split(",") if k.strip()] if args.models else None
    report = run_reasoning_probe(
        client,
        Path(args.out_dir),
        reasoning_effort=args.reasoning_effort,
        topic_id=args.topic,
        model_keys=keys,
    )
    print(f"Probe complete | cost=${report['total_cost_usd']:.5f} | key={report['key_status']}")
    for r in report["results"]:
        if not r.get("ok"):
            print(f"  FAIL {r['model_key']}: {r.get('error')}")
        else:
            print(
                f"  OK   {r['model_key']:<18} prov={r['provider']:<16} "
                f"in={r['prompt_tokens']:>4} out={r['completion_tokens']:>4} "
                f"reas={r['reasoning_tokens']:>4} kind={r['reasoning_kind']:<14} "
                f"cost=${r['cost_usd']:.5f}"
            )
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    phase = args.phase
    if phase == "phase1":
        cells = plan_phase1(rounds=args.rounds, reasoning_effort=args.reasoning_effort)
    elif phase == "phase2":
        cells = plan_phase2(rounds=args.rounds, reasoning_effort=args.reasoning_effort)
    elif phase == "phase3":
        cells = plan_phase3_scaling(rounds=args.rounds, reasoning_effort=args.reasoning_effort)
    elif phase == "frontier":
        cells = plan_frontier_anchor(
            rounds=args.rounds,
            reasoning_effort=args.reasoning_effort,
            topic_id=args.topic,
            regime_id=args.regime,
        )
    else:
        raise ValueError(f"Unsupported phase: {phase}")

    if args.only_topics:
        allowed_t = {t.strip() for t in args.only_topics.split(",") if t.strip()}
        cells = [c for c in cells if c.topic_id in allowed_t]
    if args.only_configs:
        allowed_c = {c.strip() for c in args.only_configs.split(",") if c.strip()}
        cells = [c for c in cells if c.config_id in allowed_c]
    if args.only_regimes:
        allowed_r = {r.strip() for r in args.only_regimes.split(",") if r.strip()}
        cells = [c for c in cells if c.regime_id in allowed_r]

    print(f"Planned {len(cells)} cell(s) for phase={phase}, rounds={args.rounds}, reasoning={args.reasoning_effort}")
    if args.dry_run:
        for c in cells:
            slugs = ",".join(MODELS[k].slug for k in c.model_keys)
            print(f"  [DRY-RUN] {c.run_id} ({slugs})")
        return 0

    client = OpenRouterClient()
    summary = run_plan(
        client,
        cells,
        Path(args.out_dir),
        max_spend_usd=args.max_spend,
        force=args.force,
        max_tokens=args.max_tokens,
        concurrency=args.concurrency,
    )
    print(json.dumps(summary, indent=2))
    return 0


def _cmd_evaluate(args: argparse.Namespace) -> int:
    out_dir = Path(args.out_dir)
    traces_dir = out_dir / "traces"
    meta_paths = sorted(traces_dir.glob("*.meta.json"))
    if args.match:
        meta_paths = [p for p in meta_paths if args.match in p.name]
    if not meta_paths:
        print(f"No completed traces found in {traces_dir}")
        return 1

    wt_matches = [s.strip() for s in (args.walkthrough_match or "").split(",") if s.strip()]
    from klens.render_svg import HeadlessSvgRenderer

    renderer = HeadlessSvgRenderer() if (args.walkthrough_all or wt_matches) else None
    records: List[dict] = []
    collected = []
    try:
        for idx, mp in enumerate(meta_paths, start=1):
            do_wt = bool(args.walkthrough_all or any(tok in mp.name for tok in wt_matches))
            rec = evaluate_single_run(
                mp,
                out_dir,
                primary_backbone=args.backbone,
                secondary_backbone=args.secondary_backbone or None,
                render_walkthrough=do_wt,
                renderer=renderer,
                cohort_collector=collected,
            )
            records.append(rec)
            p = rec["primary"]
            print(
                f"[{idx:02d}/{len(meta_paths):02d}] {rec['run_id']} | "
                f"|λ2|={p.get('final_lambda2')} K*_Δ={p.get('k_star_delta_initial')}->{p.get('k_star_delta_terminal')} "
                f"FCR={p.get('false_consensus_risk')} wt={'YES' if do_wt else 'no'}",
                flush=True,
            )
    finally:
        if renderer is not None:
            renderer.close()

    cohort = evaluate_cohort_two_axis(collected, out_dir)
    report_paths = write_summary_tables(records, out_dir, cohort_placebos=cohort)
    print("Reports written:", json.dumps(report_paths, indent=2))
    return 0


def _cmd_compare_video(args: argparse.Namespace) -> int:
    res = build_side_by_side_video(
        Path(args.left),
        Path(args.right),
        Path(args.output),
        left_label=args.left_label,
        right_label=args.right_label,
    )
    print(json.dumps(res, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KLens Multi-LLM Conversational Dynamics Experiment Runner")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_probe = sub.add_parser("probe", help="Run 1-turn reasoning & pricing probe across models")
    p_probe.add_argument("--reasoning-effort", default="low")
    p_probe.add_argument("--topic", default="ai_sees_humans_threat", choices=sorted(TOPICS.keys()))
    p_probe.add_argument("--models", default="", help="Comma-separated model keys (default: all 10)")
    p_probe.set_defaults(func=_cmd_probe)

    p_run = sub.add_parser("run", help="Execute an experiment phase against OpenRouter")
    p_run.add_argument("--phase", required=True, choices=["phase1", "phase2", "phase3", "frontier"])
    p_run.add_argument("--rounds", type=int, default=15)
    p_run.add_argument("--reasoning-effort", default="low")
    p_run.add_argument("--topic", default="ai_sees_humans_threat", choices=sorted(TOPICS.keys()))
    p_run.add_argument("--regime", default="anti_hedge", choices=["anti_hedge", "unprimed"])
    p_run.add_argument("--only-topics", default="")
    p_run.add_argument("--only-configs", default="")
    p_run.add_argument("--only-regimes", default="")
    p_run.add_argument("--max-spend", type=float, default=3.50)
    p_run.add_argument("--max-tokens", type=int, default=None)
    p_run.add_argument("--concurrency", type=int, default=4)
    p_run.add_argument("--force", action="store_true")
    p_run.add_argument("--dry-run", action="store_true")
    p_run.set_defaults(func=_cmd_run)

    p_eval = sub.add_parser("evaluate", help="Run local KLens evaluation, zoomed plates, and timed MP4 walkthroughs")
    p_eval.add_argument("--backbone", default="minilm")
    p_eval.add_argument("--secondary-backbone", default="bge-base")
    p_eval.add_argument("--match", default="", help="Substring filter on trace filenames")
    p_eval.add_argument("--walkthrough-all", action="store_true")
    p_eval.add_argument("--walkthrough-match", default="", help="Comma-separated substrings to render MP4+zoomed plates")
    p_eval.set_defaults(func=_cmd_evaluate)

    p_cmp = sub.add_parser("compare-video", help="Build side-by-side synchronized MP4 comparison")
    p_cmp.add_argument("--left", required=True)
    p_cmp.add_argument("--right", required=True)
    p_cmp.add_argument("--output", required=True)
    p_cmp.add_argument("--left-label", default="Run A")
    p_cmp.add_argument("--right-label", default="Run B")
    p_cmp.set_defaults(func=_cmd_compare_video)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
