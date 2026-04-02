"""Recommendation explanation capability (GA-10C)."""
from __future__ import annotations

from typing import Any


class RecommendationCapability:
    intent = "general"

    def enrich_context(self, platform_result: Any | None) -> dict[str, Any]:
        if platform_result is None:
            return {}
        return {
            "decision_count": len(getattr(platform_result, "decisions", ()) or ()),
            "scan_id": getattr(platform_result, "scan_id", ""),
        }
