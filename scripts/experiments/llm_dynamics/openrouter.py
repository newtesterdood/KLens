from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Sequence
import urllib.error
import urllib.request

from .config import ModelSpec

OPENROUTER_BASE = "https://openrouter.ai/api/v1"


@dataclass(frozen=True)
class CompletionResult:
    content: str
    reasoning: str
    reasoning_kind: str
    provider: str
    response_id: str
    model_returned: str
    finish_reason: str
    prompt_tokens: int
    completion_tokens: int
    reasoning_tokens: int
    cached_tokens: int
    cost_usd: float
    latency_ms: float
    raw_usage: Dict[str, Any]


def load_openrouter_key(repo_root: Optional[Path] = None) -> str:
    env_val = (os.environ.get("OPENROUTER_API_KEY") or "").strip()
    if env_val:
        return env_val
    root = repo_root or Path(__file__).resolve().parents[3]
    env_file = root / ".env"
    if env_file.is_file():
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == "OPENROUTER_API_KEY":
                val = v.strip().strip('"').strip("'")
                if val:
                    return val
    raise RuntimeError("OPENROUTER_API_KEY not found in environment or KLens/.env")


def _extract_reasoning(message: Dict[str, Any]) -> tuple[str, str]:
    direct = message.get("reasoning")
    if isinstance(direct, str) and direct.strip():
        return direct.strip(), "raw_text"

    details = message.get("reasoning_details")
    if isinstance(details, list) and details:
        text_parts: List[str] = []
        summary_parts: List[str] = []
        saw_encrypted = False
        for item in details:
            if not isinstance(item, dict):
                continue
            kind = str(item.get("type") or "")
            if isinstance(item.get("text"), str) and item["text"].strip():
                text_parts.append(item["text"].strip())
            elif isinstance(item.get("summary"), str) and item["summary"].strip():
                summary_parts.append(item["summary"].strip())
            elif "encrypted" in kind or item.get("data"):
                saw_encrypted = True
        if text_parts:
            return "\n".join(text_parts), "raw_text"
        if summary_parts:
            return "\n".join(summary_parts), "summary"
        if saw_encrypted:
            return "", "encrypted_only"

    return "", "none"


def _estimate_cost(
    spec: ModelSpec,
    prompt_tokens: int,
    completion_tokens: int,
    cached_tokens: int,
) -> float:
    uncached_prompt = max(0, prompt_tokens - cached_tokens)
    return (
        uncached_prompt * spec.prompt_per_m
        + cached_tokens * spec.cache_read_per_m
        + completion_tokens * spec.completion_per_m
    ) / 1e6


class OpenRouterClient:
    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        timeout_sec: float = 90.0,
        max_retries: int = 4,
    ) -> None:
        self._api_key = api_key or load_openrouter_key()
        self._timeout_sec = float(timeout_sec)
        self._max_retries = int(max_retries)

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/klens-research",
            "X-Title": "KLens-LLM-Dynamics-Experiment",
        }

    def get_credit_balance(self) -> Dict[str, Any]:
        req = urllib.request.Request(f"{OPENROUTER_BASE}/credits", headers=self._headers())
        with urllib.request.urlopen(req, timeout=20.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        data = payload.get("data") or {}
        total = float(data.get("total_credits") or 0.0)
        used = float(data.get("total_usage") or 0.0)
        return {
            "total_credits": round(total, 6),
            "total_usage": round(used, 6),
            "remaining_credits": round(max(0.0, total - used), 6),
        }

    def get_key_status(self) -> Dict[str, Any]:
        req = urllib.request.Request(f"{OPENROUTER_BASE}/key", headers=self._headers())
        with urllib.request.urlopen(req, timeout=20.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        data = payload.get("data") or {}
        return {
            "limit": data.get("limit"),
            "limit_remaining": data.get("limit_remaining"),
            "usage": data.get("usage"),
            "usage_daily": data.get("usage_daily"),
        }

    def chat_completion(
        self,
        spec: ModelSpec,
        messages: Sequence[Dict[str, str]],
        *,
        reasoning_effort: str = "low",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> CompletionResult:
        effort = (reasoning_effort or "none").strip().lower()
        resolved_max_tokens = int(max_tokens) if max_tokens is not None else (1600 if effort != "none" else 280)

        body: Dict[str, Any] = {
            "model": spec.slug,
            "messages": list(messages),
            "max_tokens": resolved_max_tokens,
            "usage": {"include": True},
        }
        if spec.supports_temperature:
            body["temperature"] = float(temperature)
        if spec.supports_reasoning:
            if effort == "none":
                body["reasoning"] = {"effort": "none", "exclude": True}
            else:
                body["reasoning"] = {"effort": effort, "exclude": False}

        encoded = json.dumps(body).encode("utf-8")
        last_err: Optional[Exception] = None

        for attempt in range(self._max_retries):
            t0 = time.perf_counter()
            try:
                req = urllib.request.Request(
                    f"{OPENROUTER_BASE}/chat/completions",
                    data=encoded,
                    headers=self._headers(),
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=self._timeout_sec) as resp:
                    raw = json.loads(resp.read().decode("utf-8"))
                latency_ms = (time.perf_counter() - t0) * 1000.0
                if "error" in raw:
                    raise RuntimeError(f"OpenRouter error payload for {spec.slug}: {raw['error']}")

                choices = raw.get("choices") or []
                if not choices:
                    raise RuntimeError(f"OpenRouter returned empty choices for {spec.slug}: {raw}")
                choice0 = choices[0] or {}
                message = choice0.get("message") or {}
                content = str(message.get("content") or "").strip()
                reasoning, reasoning_kind = _extract_reasoning(message)
                finish_reason = str(choice0.get("finish_reason") or "")

                usage = raw.get("usage") or {}
                prompt_tokens = int(usage.get("prompt_tokens") or 0)
                completion_tokens = int(usage.get("completion_tokens") or 0)
                comp_details = usage.get("completion_tokens_details") or {}
                prompt_details = usage.get("prompt_tokens_details") or {}
                reasoning_tokens = int(comp_details.get("reasoning_tokens") or 0)
                cached_tokens = int(prompt_details.get("cached_tokens") or 0)
                reported_cost = usage.get("cost")
                cost_usd = (
                    float(reported_cost)
                    if isinstance(reported_cost, (int, float))
                    else _estimate_cost(spec, prompt_tokens, completion_tokens, cached_tokens)
                )

                return CompletionResult(
                    content=content,
                    reasoning=reasoning,
                    reasoning_kind=reasoning_kind,
                    provider=str(raw.get("provider") or ""),
                    response_id=str(raw.get("id") or ""),
                    model_returned=str(raw.get("model") or spec.slug),
                    finish_reason=finish_reason,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    reasoning_tokens=reasoning_tokens,
                    cached_tokens=cached_tokens,
                    cost_usd=cost_usd,
                    latency_ms=latency_ms,
                    raw_usage=dict(usage),
                )
            except urllib.error.HTTPError as exc:
                err_body = ""
                try:
                    err_body = exc.read().decode("utf-8", errors="replace")[:400]
                except Exception:
                    pass
                last_err = RuntimeError(f"HTTP {exc.code} for {spec.slug}: {err_body}")
                if exc.code == 402 and "in_flight_budget_exhausted" in err_body and attempt == 0:
                    time.sleep(3.0)
                    continue
                if exc.code in {400, 401, 402, 403, 404}:
                    raise last_err from exc
            except Exception as exc:
                last_err = exc

            if attempt + 1 < self._max_retries:
                time.sleep(min(12.0, 1.5 * (2 ** attempt)))

        raise RuntimeError(f"Failed calling {spec.slug} after {self._max_retries} attempts: {last_err}")
