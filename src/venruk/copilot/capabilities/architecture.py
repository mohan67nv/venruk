"""Architecture Review capability."""
from __future__ import annotations

from venruk.copilot.capabilities.base import CapabilityDescriptor, CopilotCapability


class ArchitectureReviewCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="architecture_review",
            name="Architecture Review",
            supported_intents=("architecture",),
            required_context=("gen1.repository", "gen2.organization"),
            skill_bindings=("architecture_review", "architecture_comparison"),
        )
