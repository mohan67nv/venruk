"""Context compression and prioritization."""
from __future__ import annotations

from typing import Any


def compress_summary(data: dict[str, Any], max_keys: int = 12) -> dict[str, Any]:
    if len(data) <= max_keys:
        return data
    keys = sorted(data.keys())[:max_keys]
    return {k: data[k] for k in keys}


def prioritize_slots(required: tuple[str, ...]) -> tuple[str, ...]:
    order = ("gen1.repository", "gen2.organization", "gen3.learning", "evidence")
    ranked = [s for s in order if s in required]
    ranked.extend(s for s in required if s not in ranked)
    return tuple(ranked)
