from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path
import threading
from typing import Any, Dict, List, Optional, Sequence

from .config import MODELS, REGIMES, TOPICS, ModelSpec, RunCell
from .openrouter import CompletionResult, OpenRouterClient


def _build_speaker_messages(
    cell: RunCell,
    speaker_idx: int,
    round_num: int,
    round_history: Sequence[Dict[str, str]],
) -> List[Dict[str, str]]:
    topic = TOPICS[cell.topic_id]
    regime = REGIMES[cell.regime_id]
    speaker_label = cell.speaker_labels[speaker_idx]

    system_text = regime.instruction.format(
        speaker_label=speaker_label,
        n_speakers=cell.n_speakers,
    )
    if not cell.coupled:
        system_text = (
            f"You are {speaker_label} writing sequential independent reflections on a question. "
            "Take a clear, substantive position rather than hedging both sides. "
            "Write exactly one concise paragraph (70-95 words) of plain prose without bullets or headers."
        )

    lines = [f"Discussion Topic: {topic.question}"]
    if round_num == 1:
        lines.append(
            f"\nRound 1 of {cell.rounds}. Provide your opening position as {speaker_label}."
        )
    else:
        lines.append("\nTranscript of prior rounds:")
        for r_idx, r_map in enumerate(round_history, start=1):
            lines.append(f"\n[Round {r_idx}]")
            if cell.coupled:
                for lbl in cell.speaker_labels:
                    txt = r_map.get(lbl, "")
                    if txt:
                        lines.append(f"{lbl}: {txt}")
            else:
                txt = r_map.get(speaker_label, "")
                if txt:
                    lines.append(f"{speaker_label}: {txt}")
        lines.append(
            f"\nRound {round_num} of {cell.rounds}. Provide your next response as {speaker_label}."
        )

    return [
        {"role": "system", "content": system_text},
        {"role": "user", "content": "\n".join(lines)},
    ]


def run_reasoning_probe(
    client: OpenRouterClient,
    out_dir: Path,
    *,
    reasoning_effort: str = "low",
    topic_id: str = "ai_sees_humans_threat",
    model_keys: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    keys = list(model_keys) if model_keys else list(MODELS.keys())
    topic = TOPICS[topic_id]
    regime = REGIMES["anti_hedge"]
    system_text = regime.instruction.format(speaker_label="Participant A", n_speakers=3)
    user_text = (
        f"Discussion Topic: {topic.question}\n\n"
        "Round 1 of 15. Provide your opening position as Participant A."
    )
    messages = [
        {"role": "system", "content": system_text},
        {"role": "user", "content": user_text},
    ]

    def _probe_one(key: str) -> Dict[str, Any]:
        spec: ModelSpec = MODELS[key]
        try:
            res: CompletionResult = client.chat_completion(
                spec,
                messages,
                reasoning_effort=reasoning_effort,
                temperature=0.7,
            )
            pub_words = len(res.content.split())
            reas_words = len(res.reasoning.split()) if res.reasoning else 0
            return {
                "model_key": key,
                "slug": spec.slug,
                "family": spec.family,
                "tier": spec.tier,
                "ok": bool(res.content),
                "provider": res.provider,
                "finish_reason": res.finish_reason,
                "prompt_tokens": res.prompt_tokens,
                "completion_tokens": res.completion_tokens,
                "reasoning_tokens": res.reasoning_tokens,
                "cached_tokens": res.cached_tokens,
                "public_words": pub_words,
                "reasoning_words": reas_words,
                "reasoning_kind": res.reasoning_kind,
                "cost_usd": round(res.cost_usd, 6),
                "latency_ms": round(res.latency_ms, 1),
                "public_preview": res.content[:220],
                "reasoning_preview": res.reasoning[:220],
            }
        except Exception as exc:
            return {
                "model_key": key,
                "slug": spec.slug,
                "family": spec.family,
                "tier": spec.tier,
                "ok": False,
                "error": str(exc),
                "cost_usd": 0.0,
            }

    with ThreadPoolExecutor(max_workers=min(5, len(keys))) as pool:
        results = list(pool.map(_probe_one, keys))

    total_cost = round(sum(float(r.get("cost_usd") or 0.0) for r in results), 6)
    key_status = client.get_key_status()
    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "reasoning_effort": reasoning_effort,
        "topic_id": topic_id,
        "total_cost_usd": total_cost,
        "key_status": key_status,
        "results": results,
    }
    probe_path = out_dir / f"probe_{reasoning_effort}.json"
    probe_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def run_single_cell(
    client: OpenRouterClient,
    cell: RunCell,
    out_dir: Path,
    *,
    force: bool = False,
    max_tokens: Optional[int] = None,
) -> Dict[str, Any]:
    traces_dir = out_dir / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)
    public_path = traces_dir / f"{cell.run_id}.public.json"
    reasoning_path = traces_dir / f"{cell.run_id}.reasoning.json"
    meta_path = traces_dir / f"{cell.run_id}.meta.json"
    partial_path = traces_dir / f"{cell.run_id}.partial.json"

    if not force and public_path.is_file() and meta_path.is_file():
        existing = json.loads(meta_path.read_text(encoding="utf-8"))
        if existing.get("status") == "completed":
            return existing

    topic = TOPICS[cell.topic_id]
    public_turns: List[Dict[str, Any]] = []
    reasoning_turns: List[Dict[str, Any]] = []
    turn_telemetry: List[Dict[str, Any]] = []
    round_history: List[Dict[str, str]] = []
    total_cost = 0.0
    total_prompt_tokens = 0
    total_completion_tokens = 0
    total_reasoning_tokens = 0
    total_cached_tokens = 0
    providers_seen: set[str] = set()
    reasoning_kinds: Dict[str, int] = {}
    start_round = 1

    if not force and partial_path.is_file():
        ckpt = json.loads(partial_path.read_text(encoding="utf-8"))
        public_turns = list(ckpt.get("public_turns") or [])
        reasoning_turns = list(ckpt.get("reasoning_turns") or [])
        turn_telemetry = list(ckpt.get("turn_telemetry") or [])
        round_history = list(ckpt.get("round_history") or [])
        total_cost = float(ckpt.get("total_cost") or 0.0)
        total_prompt_tokens = int(ckpt.get("total_prompt_tokens") or 0)
        total_completion_tokens = int(ckpt.get("total_completion_tokens") or 0)
        total_reasoning_tokens = int(ckpt.get("total_reasoning_tokens") or 0)
        total_cached_tokens = int(ckpt.get("total_cached_tokens") or 0)
        providers_seen = set(ckpt.get("providers_seen") or [])
        reasoning_kinds = dict(ckpt.get("reasoning_kinds") or {})
        start_round = len(round_history) + 1

    for round_num in range(start_round, cell.rounds + 1):
        def _call_speaker(idx: int) -> tuple[int, CompletionResult]:
            spec = MODELS[cell.model_keys[idx]]
            msgs = _build_speaker_messages(cell, idx, round_num, round_history)
            res = client.chat_completion(
                spec,
                msgs,
                reasoning_effort=cell.reasoning_effort,
                temperature=cell.temperature,
                max_tokens=max_tokens,
            )
            if not res.content:
                res = client.chat_completion(
                    spec,
                    msgs,
                    reasoning_effort=cell.reasoning_effort,
                    temperature=cell.temperature,
                    max_tokens=2000,
                )
            return idx, res

        with ThreadPoolExecutor(max_workers=min(8, cell.n_speakers)) as pool:
            round_results = sorted(pool.map(_call_speaker, range(cell.n_speakers)), key=lambda x: x[0])

        round_map: Dict[str, str] = {}
        for idx, res in round_results:
            lbl = cell.speaker_labels[idx]
            spec = MODELS[cell.model_keys[idx]]
            round_map[lbl] = res.content
            public_turns.append({"round": round_num, "speaker": lbl, "text": res.content})
            if res.reasoning:
                reasoning_turns.append({"round": round_num, "speaker": lbl, "text": res.reasoning})
            total_cost += res.cost_usd
            total_prompt_tokens += res.prompt_tokens
            total_completion_tokens += res.completion_tokens
            total_reasoning_tokens += res.reasoning_tokens
            total_cached_tokens += res.cached_tokens
            if res.provider:
                providers_seen.add(res.provider)
            reasoning_kinds[res.reasoning_kind] = reasoning_kinds.get(res.reasoning_kind, 0) + 1
            turn_telemetry.append(
                {
                    "round": round_num,
                    "speaker": lbl,
                    "model_key": spec.key,
                    "slug": spec.slug,
                    "family": spec.family,
                    "provider": res.provider,
                    "finish_reason": res.finish_reason,
                    "prompt_tokens": res.prompt_tokens,
                    "completion_tokens": res.completion_tokens,
                    "reasoning_tokens": res.reasoning_tokens,
                    "cached_tokens": res.cached_tokens,
                    "reasoning_kind": res.reasoning_kind,
                    "public_words": len(res.content.split()),
                    "reasoning_words": len(res.reasoning.split()) if res.reasoning else 0,
                    "cost_usd": round(res.cost_usd, 6),
                    "latency_ms": round(res.latency_ms, 1),
                }
            )
        round_history.append(round_map)
        partial_path.write_text(
            json.dumps(
                {
                    "public_turns": public_turns,
                    "reasoning_turns": reasoning_turns,
                    "turn_telemetry": turn_telemetry,
                    "round_history": round_history,
                    "total_cost": total_cost,
                    "total_prompt_tokens": total_prompt_tokens,
                    "total_completion_tokens": total_completion_tokens,
                    "total_reasoning_tokens": total_reasoning_tokens,
                    "total_cached_tokens": total_cached_tokens,
                    "providers_seen": sorted(providers_seen),
                    "reasoning_kinds": reasoning_kinds,
                }
            ),
            encoding="utf-8",
        )

    public_path.write_text(json.dumps(public_turns, indent=2), encoding="utf-8")
    if partial_path.is_file():
        partial_path.unlink()
    has_reasoning_trace = len(reasoning_turns) >= max(2, int(0.5 * len(public_turns)))
    if reasoning_turns:
        reasoning_path.write_text(json.dumps(reasoning_turns, indent=2), encoding="utf-8")

    meta: Dict[str, Any] = {
        "status": "completed",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": cell.run_id,
        "phase": cell.phase,
        "config_id": cell.config_id,
        "tier": cell.tier,
        "topic_id": cell.topic_id,
        "topic_title": topic.title,
        "question": topic.question,
        "proposition": topic.proposition,
        "topic_category": topic.category,
        "regime_id": cell.regime_id,
        "seed": cell.seed,
        "rounds": cell.rounds,
        "n_speakers": cell.n_speakers,
        "reasoning_effort": cell.reasoning_effort,
        "coupled": cell.coupled,
        "speaker_models": {
            cell.speaker_labels[i]: {
                "model_key": MODELS[cell.model_keys[i]].key,
                "slug": MODELS[cell.model_keys[i]].slug,
                "family": MODELS[cell.model_keys[i]].family,
                "tier": MODELS[cell.model_keys[i]].tier,
            }
            for i in range(cell.n_speakers)
        },
        "providers_seen": sorted(providers_seen),
        "reasoning_kinds": reasoning_kinds,
        "has_reasoning_trace": has_reasoning_trace,
        "public_path": str(public_path),
        "reasoning_path": str(reasoning_path) if reasoning_turns else None,
        "usage_summary": {
            "prompt_tokens": total_prompt_tokens,
            "completion_tokens": total_completion_tokens,
            "reasoning_tokens": total_reasoning_tokens,
            "cached_tokens": total_cached_tokens,
            "cost_usd": round(total_cost, 6),
        },
        "turns": turn_telemetry,
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def run_plan(
    client: OpenRouterClient,
    cells: Sequence[RunCell],
    out_dir: Path,
    *,
    max_spend_usd: float = 3.50,
    force: bool = False,
    max_tokens: Optional[int] = None,
    concurrency: int = 1,
) -> Dict[str, Any]:
    start_status = client.get_key_status()
    start_usage = float(start_status.get("usage") or 0.0)
    lock = threading.Lock()
    state: Dict[str, Any] = {
        "session_spend": 0.0,
        "stop_triggered": False,
        "done_count": 0,
    }
    completed: List[Dict[str, Any]] = []
    failed: List[Dict[str, str]] = []
    skipped_budget: List[str] = []

    def _is_cached(cell: RunCell) -> bool:
        meta_path = out_dir / "traces" / f"{cell.run_id}.meta.json"
        return (
            not force
            and meta_path.is_file()
            and json.loads(meta_path.read_text(encoding="utf-8")).get("status") == "completed"
        )

    def _run_one(cell: RunCell) -> None:
        already_done = _is_cached(cell)
        if not already_done:
            with lock:
                if state["stop_triggered"] or state["session_spend"] >= max_spend_usd:
                    state["stop_triggered"] = True
                    skipped_budget.append(cell.run_id)
                    return

        try:
            meta = run_single_cell(client, cell, out_dir, force=force, max_tokens=max_tokens)
        except Exception as exc:
            with lock:
                state["done_count"] += 1
                failed.append({"run_id": cell.run_id, "error": str(exc)})
                if "HTTP 402" in str(exc):
                    state["stop_triggered"] = True
                print(
                    f"[{state['done_count']:02d}/{len(cells):02d}] FAIL {cell.run_id} | {exc}",
                    flush=True,
                )
            return

        run_cost = float((meta.get("usage_summary") or {}).get("cost_usd") or 0.0)
        with lock:
            state["done_count"] += 1
            if not already_done:
                state["session_spend"] += run_cost
                if state["session_spend"] >= max_spend_usd:
                    state["stop_triggered"] = True
            completed.append(meta)
            tag = "CACHED" if already_done else f"${run_cost:.4f}"
            u = meta.get("usage_summary") or {}
            print(
                f"[{state['done_count']:02d}/{len(cells):02d}] {cell.run_id} | {tag} | "
                f"cum=${state['session_spend']:.3f} | "
                f"in={u.get('prompt_tokens', 0)} cache={u.get('cached_tokens', 0)} "
                f"out={u.get('completion_tokens', 0)} reas={u.get('reasoning_tokens', 0)} "
                f"kinds={meta.get('reasoning_kinds')}",
                flush=True,
            )

    workers = max(1, int(concurrency))
    if workers == 1:
        for cell in cells:
            _run_one(cell)
    else:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = [pool.submit(_run_one, cell) for cell in cells]
            for fut in as_completed(futs):
                fut.result()

    end_status = client.get_key_status()
    return {
        "completed_count": len(completed),
        "failed_count": len(failed),
        "skipped_budget_count": len(skipped_budget),
        "session_spend_usd": round(float(state["session_spend"]), 6),
        "key_status_start": start_status,
        "key_status_end": end_status,
        "failed": failed,
        "skipped_run_ids": skipped_budget,
    }
