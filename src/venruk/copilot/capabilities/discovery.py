"""Capability Discovery capability."""
from __future__ import annotations

from typing import Any

from venruk.copilot.capabilities.base import CapabilityDescriptor, CopilotCapability


class CapabilityDiscoveryCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="capability_discovery",
            name="Capability Discovery",
            supported_intents=("search", "general"),
            required_context=("gen1.repository",),
        )

    def enrich_context(self, platform_result: Any | None) -> dict[str, Any]:
        if platform_result is None:
            return {}
        return {"capability_count": getattr(platform_result, "capability_count", 0)}
