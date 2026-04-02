"""Historical analysis capability — Gen3 trends hook (GA-10C)."""
from __future__ import annotations

from typing import Any


class HistoricalAnalysisCapability:
    intent = "history"

    def enrich_context(
        self,
        platform_result: Any | None,
        *,
        organization_id: str = "default",
    ) -> dict[str, Any]:
        summary: dict[str, Any] = {}
        if platform_result is not None:
            summary["scan_id"] = getattr(platform_result, "scan_id", "")
            summary["repository_health"] = getattr(platform_result, "repository_health", "")
        try:
            from venruk.learning.fabric import LearningFabric

            trends = LearningFabric().trends(organization_id)
            summary["trends_available"] = bool(trends)
        except Exception:
            summary["trends_available"] = False
        return summary
