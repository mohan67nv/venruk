"""Dynamic CapabilityRegistry (GA-10 v2.0)."""
from __future__ import annotations

from venruk.copilot.capabilities.base import CapabilityDescriptor, CopilotCapability
from venruk.copilot.capabilities.history import HistoricalAnalysisCapability
from venruk.copilot.capabilities.recommendation import RecommendationCapability
from venruk.copilot.capabilities.risk import RiskExplanationCapability
from venruk.copilot.capabilities.search import EngineeringSearchCapability


class CapabilityRegistry:
    def __init__(self) -> None:
        self._capabilities: dict[str, CopilotCapability] = {}

    @classmethod
    def with_defaults(cls) -> "CapabilityRegistry":
        reg = cls()
        for cap in (
            RiskExplanationCapability(),
            EngineeringSearchCapability(),
            HistoricalAnalysisCapability(),
            RecommendationCapability(),
            _ArchitectureReviewCapability(),
            _ImpactAnalysisCapability(),
            _ComplianceQueryCapability(),
            _OwnershipQueryCapability(),
        ):
            reg.register(cap)
        return reg

    def register(self, capability: CopilotCapability) -> None:
        desc = capability.descriptor
        for dep in desc.dependencies:
            if dep not in self._capabilities and dep != desc.capability_id:
                pass  # optional deps allowed at register time
        self._capabilities[desc.capability_id] = capability

    def get(self, capability_id: str) -> CopilotCapability:
        if capability_id not in self._capabilities:
            raise KeyError(f"Unknown capability: {capability_id}")
        return self._capabilities[capability_id]

    def has(self, capability_id: str) -> bool:
        return capability_id in self._capabilities

    def discover(self) -> tuple[CapabilityDescriptor, ...]:
        return tuple(c.descriptor for c in self._capabilities.values())

    def version(self, capability_id: str) -> str:
        return self.get(capability_id).descriptor.version


class _ArchitectureReviewCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="architecture_review",
            name="Architecture Review",
            supported_intents=("architecture",),
            required_context=("gen1.repository", "gen2.organization"),
            skill_bindings=("architecture_review",),
        )


class _ImpactAnalysisCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="impact_analysis",
            name="Impact Analysis",
            supported_intents=("dependency",),
            required_context=("gen1.repository",),
            skill_bindings=("architecture_explanation",),
        )


class _ComplianceQueryCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="compliance_query",
            name="Compliance Query",
            supported_intents=("compliance",),
            required_context=("gen1.repository",),
        )


class _OwnershipQueryCapability(CopilotCapability):
    @property
    def descriptor(self) -> CapabilityDescriptor:
        return CapabilityDescriptor(
            capability_id="ownership_query",
            name="Ownership Query",
            supported_intents=("ownership",),
            required_context=("gen1.repository", "gen2.organization"),
        )
