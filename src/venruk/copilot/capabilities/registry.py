"""Dynamic CapabilityRegistry (GA-10 v2.0)."""
from __future__ import annotations

from venruk.copilot.capabilities.architecture import ArchitectureReviewCapability
from venruk.copilot.capabilities.compliance import ComplianceQueryCapability
from venruk.copilot.capabilities.discovery import CapabilityDiscoveryCapability
from venruk.copilot.capabilities.history import HistoricalAnalysisCapability
from venruk.copilot.capabilities.impact import ImpactAnalysisCapability
from venruk.copilot.capabilities.metadata import CapabilityMetadata
from venruk.copilot.capabilities.ownership import OwnershipQueryCapability
from venruk.copilot.capabilities.recommendation import RecommendationCapability
from venruk.copilot.capabilities.risk import RiskExplanationCapability
from venruk.copilot.capabilities.search import EngineeringSearchCapability
from venruk.copilot.capabilities.trend import TrendAnalysisCapability
from venruk.copilot.capabilities.base import CopilotCapability
from venruk.copilot.marketplace.contracts import PluginManifest, validate_manifest
from venruk.copilot.models import CapabilityLifecycle


class CapabilityRegistry:
    def __init__(self) -> None:
        self._capabilities: dict[str, CopilotCapability] = {}
        self._lifecycle: dict[str, CapabilityLifecycle] = {}

    @classmethod
    def with_defaults(cls) -> "CapabilityRegistry":
        reg = cls()
        for cap in (
            ArchitectureReviewCapability(),
            RiskExplanationCapability(),
            EngineeringSearchCapability(),
            HistoricalAnalysisCapability(),
            RecommendationCapability(),
            ImpactAnalysisCapability(),
            TrendAnalysisCapability(),
            OwnershipQueryCapability(),
            ComplianceQueryCapability(),
            CapabilityDiscoveryCapability(),
        ):
            reg.register(cap)
        return reg

    def register(
        self,
        capability: CopilotCapability,
        *,
        manifest: PluginManifest | None = None,
    ) -> None:
        desc = capability.descriptor
        if manifest is not None and not validate_manifest(manifest):
            raise ValueError(f"Invalid capability manifest for {desc.capability_id}")
        for dep in desc.dependencies:
            if dep not in self._capabilities:
                raise ValueError(f"Missing capability dependency: {dep}")
        self._capabilities[desc.capability_id] = capability
        self._lifecycle[desc.capability_id] = desc.lifecycle

    def get(self, capability_id: str) -> CopilotCapability:
        if capability_id not in self._capabilities:
            raise KeyError(f"Unknown capability: {capability_id}")
        if self._lifecycle.get(capability_id) == CapabilityLifecycle.DISABLED:
            raise KeyError(f"Capability disabled: {capability_id}")
        return self._capabilities[capability_id]

    def has(self, capability_id: str) -> bool:
        return capability_id in self._capabilities

    def discover(self) -> tuple[CapabilityMetadata, ...]:
        return tuple(
            c.descriptor
            for cid, c in self._capabilities.items()
            if self._lifecycle.get(cid) != CapabilityLifecycle.DISABLED
        )

    def version(self, capability_id: str) -> str:
        return self.get(capability_id).descriptor.version

    def dependencies(self, capability_id: str) -> tuple[str, ...]:
        return self.get(capability_id).descriptor.dependencies

    def lifecycle(self, capability_id: str) -> CapabilityLifecycle:
        return self._lifecycle.get(capability_id, CapabilityLifecycle.ACTIVE)

    def set_lifecycle(self, capability_id: str, state: CapabilityLifecycle) -> None:
        if capability_id not in self._capabilities:
            raise KeyError(capability_id)
        self._lifecycle[capability_id] = state
