"""ENG-0007 — Contract Plane platform core contracts."""
from __future__ import annotations

import importlib
from dataclasses import dataclass, field
from typing import Any

CONTRACT_PLANE_VERSION = "contract_plane/1.0"

# Registered public contract modules (Part 02 Contract Plane)
CONTRACT_MODULES: tuple[str, ...] = (
    "venruk.contracts.snapshot",
    "venruk.contracts.events",
    "venruk.contracts.event_bus",
    "venruk.contracts.scan_report.v1",
    "venruk.contracts.scan_lifecycle",
    "venruk.contracts.lifecycle",
    "venruk.contracts.trend_store",
    "venruk.contracts.event_log",
    "venruk.contracts.canonical",
    "venruk.contracts.eng_capability",
    "venruk.contracts.workspace_memory",
    "venruk.contracts.intelligence_bundle",
)


@dataclass(frozen=True)
class ContractDescriptor:
    name: str
    module: str
    schema_version: str
    kind: str
    version_const: str | None = None

    def to_dict(self) -> dict[str, str]:
        return {
            "name": self.name,
            "module": self.module,
            "schema_version": self.schema_version,
            "kind": self.kind,
        }


def list_contract_descriptors() -> list[ContractDescriptor]:
    return [
        ContractDescriptor("IntelligenceSnapshot", "venruk.contracts.snapshot", "intelligence_snapshot/1.0", "canonical", "SNAPSHOT_SCHEMA_VERSION"),
        ContractDescriptor("FaceEvent", "venruk.contracts.events", "face_event/1.0", "event"),
        ContractDescriptor("ScanReport", "venruk.contracts.scan_report.v1", "scan_report/1.0", "export", "SCAN_REPORT_SCHEMA_VERSION"),
        ContractDescriptor("ScanLifecycleEvent", "venruk.contracts.scan_lifecycle", "scan_lifecycle/1.0", "event"),
        ContractDescriptor("EngCapabilityRecord", "venruk.contracts.eng_capability", "eng_capability/1.0", "registry", "ENG_CAPABILITY_SCHEMA_VERSION"),
        ContractDescriptor("WorkspaceMemorySession", "venruk.contracts.workspace_memory", "workspace_memory/1.0", "memory", "WORKSPACE_MEMORY_SCHEMA_VERSION"),
        ContractDescriptor("IntelligenceBundle", "venruk.contracts.intelligence_bundle", "intelligence_bundle/1.0", "intelligence", "INTELLIGENCE_BUNDLE_SCHEMA_VERSION"),
        ContractDescriptor("ReasoningResult", "venruk.reasoning.result", "reasoning-result/1.0", "reasoning", "REASONING_RESULT_VERSION"),
        ContractDescriptor("PresentationRenderResult", "venruk.presentation.result", "presentation-result/1.0", "presentation", "PRESENTATION_RESULT_VERSION"),
        ContractDescriptor("CommandDispatchResult", "venruk.engineering_os.result", "command-result/1.0", "engineering_os", "COMMAND_RESULT_VERSION"),
        ContractDescriptor("EnterpriseOperationResult", "venruk.enterprise.result", "enterprise-result/1.0", "enterprise", "ENTERPRISE_RESULT_VERSION"),
        ContractDescriptor("FoundationHealth", "venruk.foundation.coordinator", "foundation_health/1.0", "foundation", "FOUNDATION_HEALTH_VERSION"),
    ]


def validate_contract_plane() -> list[str]:
    """
    Return list of validation errors (empty when the contract plane is coherent).

    Verifies each published contract module imports AND, where a version constant
    is declared, that the constant value matches the registered schema_version.
    This is the ENG-0007 drift guard.
    """
    errors: list[str] = []
    for desc in list_contract_descriptors():
        try:
            module = importlib.import_module(desc.module)
        except ImportError as exc:
            errors.append(f"{desc.name}: import failed ({exc})")
            continue
        if desc.version_const is not None:
            actual = getattr(module, desc.version_const, None)
            if actual is None:
                errors.append(
                    f"{desc.name}: missing version constant {desc.version_const} in {desc.module}"
                )
            elif actual != desc.schema_version:
                errors.append(
                    f"{desc.name}: schema drift — descriptor '{desc.schema_version}' "
                    f"!= module '{actual}'"
                )
    return errors
