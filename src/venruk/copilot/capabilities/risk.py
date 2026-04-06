"""Risk explanation capability."""
from __future__ import annotations

from typing import Any

from venruk.copilot.capabilities.base import CapabilityDescriptor, CopilotCapability


class RiskExplanationCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="risk_explanation",
            name="Risk Explanation",
            supported_intents=("risk",),
            required_context=("gen1.repository",),
            skill_bindings=("risk_explanation",),
        )

    def enrich_context(self, platform_result: Any | None) -> dict[str, Any]:
        if platform_result is None:
            return {}
        return {
            "finding_count": getattr(platform_result, "finding_count", 0),
            "repository_health": getattr(platform_result, "repository_health", ""),
        }
