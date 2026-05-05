"""LLM API clients for PQP-6 automatic review execution."""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx

CONFIG_PATH = Path(__file__).resolve().parent / "pqp6_models.json"


@dataclass
class LLMResult:
    text: str
    model_id: str
    provider: str
    success: bool
    error: str | None = None
    duration_s: float = 0.0


class LLMError(Exception):
    def __init__(self, message: str, *, retryable: bool = True) -> None:
        super().__init__(message)
        self.retryable = retryable


def load_config() -> dict[str, Any]:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def _model_spec(model_id: str, cfg: dict[str, Any]) -> dict[str, Any]:
    spec = cfg["models_by_id"][model_id].copy()
    spec["id"] = model_id
    return spec


def _api_key(spec: dict[str, Any]) -> str | None:
    key = spec.get("env_key", "")
    val = os.getenv(key, "")
    if val:
        return val
    alt = {
        "GEMINI_API_KEY": "GOOGLE_API_KEY",
        "OPENAI_API_KEY": "VENRUK_OPENAI_API_KEY",
        "ANTHROPIC_API_KEY": "VENRUK_ANTHROPIC_API_KEY",
    }
    if key in alt:
        return os.getenv(alt[key], "") or None
    return None


def _is_quota_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(x in msg for x in ("429", "quota", "rate limit", "limit exceeded", "insufficient", "billing"))


def complete_openai(spec: dict[str, Any], prompt: str) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=_api_key(spec))
    resp = client.chat.completions.create(
        model=spec["model"],
        messages=[
            {"role": "system", "content": "You are an expert platform reviewer. Output markdown only."},
            {"role": "user", "content": prompt},
        ],
        max_tokens=16000,
    )
    return resp.choices[0].message.content or ""


def complete_anthropic(spec: dict[str, Any], prompt: str) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=_api_key(spec))
    msg = client.messages.create(
        model=spec["model"],
        max_tokens=16000,
        system="You are an expert platform reviewer. Output markdown only.",
        messages=[{"role": "user", "content": prompt}],
    )
    parts = [b.text for b in msg.content if hasattr(b, "text")]
    return "\n".join(parts)


def complete_deepseek(spec: dict[str, Any], prompt: str) -> str:
    base = spec.get("base_url", "https://api.deepseek.com")
    payload = {
        "model": spec["model"],
        "messages": [
            {"role": "system", "content": "You are an expert infrastructure reviewer. Output markdown only."},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 16000,
    }
    r = httpx.post(
        f"{base}/v1/chat/completions",
        headers={"Authorization": f"Bearer {_api_key(spec)}"},
        json=payload,
        timeout=600.0,
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def complete_google(spec: dict[str, Any], prompt: str) -> str:
    key = _api_key(spec)
    model = spec["model"]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "systemInstruction": {"parts": [{"text": "You are an expert enterprise CTO reviewer. Output markdown only."}]},
    }
    r = httpx.post(url, params={"key": key}, json=payload, timeout=600.0)
    r.raise_for_status()
    data = r.json()
    parts = data["candidates"][0]["content"]["parts"]
    return "\n".join(p.get("text", "") for p in parts)


def complete_cursor(spec: dict[str, Any], prompt: str, *, cwd: Path) -> str:
    try:
        from cursor_sdk import Agent, AgentOptions, LocalAgentOptions
    except ImportError as exc:
        raise LLMError("cursor-sdk not installed. Run: pip install cursor-sdk", retryable=False) from exc

    api_key = _api_key(spec)
    if not api_key:
        raise LLMError("CURSOR_API_KEY not set", retryable=False)

    result = Agent.prompt(
        prompt,
        AgentOptions(
            api_key=api_key,
            model=spec.get("model", "composer-2.5-fast"),
            local=LocalAgentOptions(cwd=str(cwd)),
        ),
    )
    if result.status == "error":
        raise LLMError(f"Cursor agent error: {result.result}", retryable=True)
    return result.result or ""


def complete_once(spec: dict[str, Any], prompt: str, *, cwd: Path) -> LLMResult:
    model_id = spec["id"]
    provider = spec["provider"]
    if not _api_key(spec) and provider != "cursor":
        return LLMResult("", model_id, provider, False, f"{spec.get('env_key')} not set")

    start = time.perf_counter()
    try:
        if provider == "openai":
            text = complete_openai(spec, prompt)
        elif provider == "anthropic":
            text = complete_anthropic(spec, prompt)
        elif provider == "deepseek":
            text = complete_deepseek(spec, prompt)
        elif provider == "google":
            text = complete_google(spec, prompt)
        elif provider == "cursor":
            text = complete_cursor(spec, prompt, cwd=cwd)
        else:
            return LLMResult("", model_id, provider, False, f"Unknown provider: {provider}")
        return LLMResult(text, model_id, provider, bool(text.strip()), None, time.perf_counter() - start)
    except Exception as exc:
        return LLMResult("", model_id, provider, False, str(exc), time.perf_counter() - start)


def models_for_category(category: str, *, ensemble: int, cfg: dict[str, Any] | None = None) -> list[str]:
    """Return the model IDs that will be tried first for a category (primary + peers)."""
    cfg = cfg or load_config()
    cat = cfg["categories"].get(category) or cfg.get("gap_synthesis", {})
    ids = [cat["primary"]["id"]]
    for peer in cat.get("ensemble_peers", []):
        if peer not in ids:
            ids.append(peer)
    return ids[:ensemble]


def _try_order_for_category(category: str, cfg: dict[str, Any]) -> list[str]:
    """Primary → ensemble peers → global fallback chain (deduplicated)."""
    cat = cfg["categories"].get(category) or cfg.get("gap_synthesis", {})
    order = [cat["primary"]["id"]]
    for peer in cat.get("ensemble_peers", []):
        if peer not in order:
            order.append(peer)
    for fid in cfg.get("fallback_chain", []):
        if fid not in order:
            order.append(fid)
    return order


def complete_with_fallback(
    category: str,
    prompt: str,
    *,
    cwd: Path,
    ensemble: int = 3,
    cfg: dict[str, Any] | None = None,
) -> list[LLMResult]:
    """Call up to `ensemble` models; on quota/unavailable errors, try the next in chain."""
    cfg = cfg or load_config()
    try_order = _try_order_for_category(category, cfg)
    results: list[LLMResult] = []
    tried: set[str] = set()

    for mid in try_order:
        if len([r for r in results if r.success]) >= ensemble:
            break
        if mid in tried:
            continue
        tried.add(mid)
        spec = _model_spec(mid, cfg)
        if not _api_key(spec) and spec["provider"] != "cursor":
            results.append(LLMResult("", mid, spec["provider"], False, f"{spec.get('env_key')} not set"))
            continue
        res = complete_once(spec, prompt, cwd=cwd)
        results.append(res)

    if not any(r.success for r in results) and "composer-2.5-fast" not in tried:
        spec = _model_spec("composer-2.5-fast", cfg)
        results.append(complete_once(spec, prompt, cwd=cwd))

    return results
