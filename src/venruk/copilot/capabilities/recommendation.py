"""Recommendation explanation capability."""
from __future__ import annotations

from typing import Any

from venruk.copilot.capabilities.base import CapabilityDescriptor, CopilotCapability


class RecommendationCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="recommendation_explanation",
            name="Recommendation Explanation",
            supported_intents=("general", "recommendation"),
            required_context=("gen1.repository",),
            skill_bindings=("recommendation_explanation",),
        )

    def enrich_context(self, platform_result: Any | None) -> dict[str, Any]:
        if platform_result is None:
            return {}
        return {
            "decision_count": len(getattr(platform_result, "decisions", ()) or ()),
            "scan_id": getattr(platform_result, "scan_id", ""),
        }
