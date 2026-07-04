"""ENG-0007 — Contract Plane platform core contracts."""
from __future__ import annotations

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

    def to_dict(self) -> dict[str, str]:
        return {
            "name": self.name,
            "module": self.module,
            "schema_version": self.schema_version,
            "kind": self.kind,
        }


def list_contract_descriptors() -> list[ContractDescriptor]:
    return [
        ContractDescriptor("IntelligenceSnapshot", "venruk.contracts.snapshot", "intelligence_snapshot/1.0", "canonical"),
        ContractDescriptor("FaceEvent", "venruk.contracts.events", "face_event/1.0", "event"),
        ContractDescriptor("ScanReport", "venruk.contracts.scan_report.v1", "scan_report/1.0", "export"),
        ContractDescriptor("ScanLifecycleEvent", "venruk.contracts.scan_lifecycle", "scan_lifecycle/1.0", "event"),
        ContractDescriptor("EngCapabilityRecord", "venruk.contracts.eng_capability", "eng_capability/1.0", "registry"),
        ContractDescriptor("WorkspaceMemorySession", "venruk.contracts.workspace_memory", "workspace_memory/1.0", "memory"),
        ContractDescriptor("IntelligenceBundle", "venruk.contracts.intelligence_bundle", "intelligence_bundle/1.0", "intelligence"),
    ]
