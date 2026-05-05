"""Historical analysis capability."""
from __future__ import annotations

from typing import Any

from venruk.copilot.capabilities.base import CapabilityDescriptor, CopilotCapability
from venruk.copilot.context.learning import load_learning_context


class HistoricalAnalysisCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="historical_analysis",
            name="Historical Analysis",
            supported_intents=("history",),
            required_context=("gen1.repository", "gen3.learning"),
            skill_bindings=("historical_analysis",),
        )

    def enrich_context(
        self,
        platform_result: Any | None,
        *,
        organization_id: str = "default",
    ) -> dict[str, Any]:
        summary: dict[str, Any] = load_learning_context(organization_id)
        if platform_result is not None:
            summary["scan_id"] = getattr(platform_result, "scan_id", "")
            summary["repository_health"] = getattr(platform_result, "repository_health", "")
        return summary
