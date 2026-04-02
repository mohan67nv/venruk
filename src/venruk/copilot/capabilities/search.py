"""Engineering search capability (GA-10C)."""
from __future__ import annotations

from typing import Any


class EngineeringSearchCapability:
    intent = "search"

    def enrich_context(self, platform_result: Any | None) -> dict[str, Any]:
        if platform_result is None:
            return {}
        return {
            "capability_count": getattr(platform_result, "capability_count", 0),
            "entity_count": getattr(platform_result, "entity_count", 0),
        }
