"""Prompt compression."""
from __future__ import annotations

from typing import Any


def compress_evidence(summary: dict[str, Any], max_items: int = 10) -> dict[str, Any]:
    if len(summary) <= max_items:
        return summary
    keys = list(summary.keys())[:max_items]
    return {k: summary[k] for k in keys}


def compress_history(messages: list[str], *, keep_last: int = 2) -> str:
    if len(messages) <= keep_last:
        return "\n".join(messages)
    head = messages[:2]
    tail = messages[-keep_last:]
    return "\n".join(head + ["...(history compressed)..."] + tail)
