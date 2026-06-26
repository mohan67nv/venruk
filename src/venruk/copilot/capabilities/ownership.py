"""Ownership Query capability."""
from __future__ import annotations

from venruk.copilot.capabilities.base import CapabilityDescriptor, CopilotCapability


class OwnershipQueryCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="ownership_query",
            name="Ownership Query",
            supported_intents=("ownership",),
            required_context=("gen1.repository", "gen2.organization"),
        )
