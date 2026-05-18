"""Shared helpers for Engineering Intelligence Services."""
from __future__ import annotations

from typing import Any

from venruk.intelligence.services.serialization import recommendation_action_item


def top_recommendations(workspace: Any, *, limit: int = 5) -> list[dict[str, Any]]:
    return [recommendation_action_item(r) for r in workspace.recommendations[:limit]]


def reachable_finding_count(workspace: Any) -> int:
    return sum(
        1
        for f in workspace.findings
        if (getattr(f, "metadata", None) or {}).get("reachability", {}).get("verdict") == "REACHABLE"
    )
