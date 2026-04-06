"""Trend Analysis capability."""
from __future__ import annotations

from venruk.copilot.capabilities.base import CapabilityDescriptor, CopilotCapability


class TrendAnalysisCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="trend_analysis",
            name="Trend Analysis",
            supported_intents=("history", "trend"),
            required_context=("gen1.repository", "gen3.learning"),
            skill_bindings=("historical_analysis",),
        )
