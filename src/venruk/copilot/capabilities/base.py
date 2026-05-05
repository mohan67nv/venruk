"""Capability metadata and base types."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from venruk.copilot.models import CapabilityLifecycle


@dataclass(frozen=True)
class CapabilityDescriptor:
    capability_id: str
    name: str
    version: str = "1.0.0"
    required_context: tuple[str, ...] = ("gen1.repository",)
    supported_intents: tuple[str, ...] = ()
    skill_bindings: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    lifecycle: CapabilityLifecycle = CapabilityLifecycle.ACTIVE
    marketplace_origin: str = "core"


@dataclass
class CapabilityMetrics:
    invocation_count: int = 0


@dataclass
class CapabilityDiagnostics:
    last_error: str = ""


class CopilotCapability(ABC):
    """WHAT the platform can answer about."""

    @property
    @abstractmethod
    def descriptor(self) -> CapabilityDescriptor:
        ...

    def enrich_context(self, platform_result: Any | None) -> dict[str, Any]:
        return {}
