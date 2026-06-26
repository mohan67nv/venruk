"""Impact Analysis capability."""
from __future__ import annotations

from venruk.copilot.capabilities.base import CapabilityDescriptor, CopilotCapability


class ImpactAnalysisCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="impact_analysis",
            name="Impact Analysis",
            supported_intents=("dependency",),
            required_context=("gen1.repository",),
            skill_bindings=("architecture_explanation",),
        )
