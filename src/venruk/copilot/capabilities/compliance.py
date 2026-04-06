"""Compliance Query capability."""
from __future__ import annotations

from venruk.copilot.capabilities.base import CapabilityDescriptor, CopilotCapability


class ComplianceQueryCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="compliance_query",
            name="Compliance Query",
            supported_intents=("compliance",),
            required_context=("gen1.repository",),
        )
