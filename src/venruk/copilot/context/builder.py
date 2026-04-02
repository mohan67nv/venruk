"""Deterministic context assembly from Gen1–3 (GA-10A)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class CopilotContext:
    query: str
    intent: str = "general"
    evidence_refs: list[str] = field(default_factory=list)
    platform_summary: dict[str, Any] = field(default_factory=dict)


class ContextBuilder:
    """Assemble copilot context from PlatformResult — no filesystem reads."""

    def build(self, query: str, platform_result: Any | None) -> CopilotContext:
        intent = _classify_intent(query)
        refs: list[str] = []
        summary: dict[str, Any] = {}
        if platform_result is not None:
            summary = {
                "repo_id": getattr(platform_result, "repo_id", ""),
                "scan_id": getattr(platform_result, "scan_id", ""),
                "finding_count": getattr(platform_result, "finding_count", 0),
                "capability_count": getattr(platform_result, "capability_count", 0),
            }
            refs.append(getattr(platform_result, "scan_id", "unknown"))
        return CopilotContext(
            query=query,
            intent=intent,
            evidence_refs=refs,
            platform_summary=summary,
        )


def _classify_intent(query: str) -> str:
    q = query.lower()
    if "depend" in q or "impact" in q:
        return "dependency"
    if "risk" in q or "security" in q:
        return "risk"
    if "history" in q or "trend" in q:
        return "history"
    if "duplicate" in q or "capability" in q:
        return "search"
    return "general"
