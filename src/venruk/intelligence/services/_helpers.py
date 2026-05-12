"""Shared helpers for Engineering Intelligence Services."""
from __future__ import annotations

from typing import Any

from venruk.workspace.models import EngineeringWorkspace


def top_recommendations(workspace: EngineeringWorkspace, *, limit: int = 5) -> list[dict[str, Any]]:
    return [
        {
            "title": getattr(r, "title", str(r)),
            "priority": getattr(r, "priority", "medium"),
        }
        for r in workspace.recommendations[:limit]
    ]


def reachable_finding_count(workspace: EngineeringWorkspace) -> int:
    return sum(
        1
        for f in workspace.findings
        if (getattr(f, "metadata", None) or {}).get("reachability", {}).get("verdict") == "REACHABLE"
    )
