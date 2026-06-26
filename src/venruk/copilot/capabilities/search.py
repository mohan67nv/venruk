"""Engineering search capability."""
from __future__ import annotations

from typing import Any

from venruk.copilot.capabilities.base import CapabilityDescriptor, CopilotCapability


class EngineeringSearchCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="engineering_search",
            name="Engineering Search",
            supported_intents=("search", "dependency"),
            required_context=("gen1.repository",),
            skill_bindings=("engineering_search",),
        )

    def enrich_context(self, platform_result: Any | None) -> dict[str, Any]:
        if platform_result is None:
            return {}
        return {
            "capability_count": getattr(platform_result, "capability_count", 0),
            "entity_count": getattr(platform_result, "entity_count", 0),
        }
