"""Risk explanation capability (GA-10C)."""
from __future__ import annotations

from typing import Any


class RiskExplanationCapability:
    intent = "risk"

    def enrich_context(self, platform_result: Any | None) -> dict[str, Any]:
        if platform_result is None:
            return {}
        return {
            "finding_count": getattr(platform_result, "finding_count", 0),
            "repository_health": getattr(platform_result, "repository_health", ""),
        }
