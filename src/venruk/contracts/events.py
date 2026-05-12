"""Face event model — invalidation and audit spine."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class FaceEventType(str, Enum):
    SCAN_COMPLETED = "ScanCompleted"
    SNAPSHOT_PERSISTED = "SnapshotPersisted"
    INTELLIGENCE_DERIVED = "IntelligenceDerived"
    PROJECTION_BUILT = "ProjectionBuilt"
    REPORT_EXPORTED = "ReportExported"


@dataclass(frozen=True)
class FaceEvent:
    event_type: FaceEventType
    snapshot_id: str
    tenant_id: str
    repo_id: str
    scan_id: str
    payload: dict[str, Any] = field(default_factory=dict)
    produced_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_type": self.event_type.value,
            "snapshot_id": self.snapshot_id,
            "tenant_id": self.tenant_id,
            "repo_id": self.repo_id,
            "scan_id": self.scan_id,
            "payload": self.payload,
            "produced_at": self.produced_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FaceEvent:
        produced = data.get("produced_at")
        if isinstance(produced, str):
            produced_at = datetime.fromisoformat(produced.replace("Z", "+00:00"))
        else:
            produced_at = datetime.now(UTC)
        return cls(
            event_type=FaceEventType(str(data["event_type"])),
            snapshot_id=str(data["snapshot_id"]),
            tenant_id=str(data.get("tenant_id", "default")),
            repo_id=str(data["repo_id"]),
            scan_id=str(data["scan_id"]),
            payload=dict(data.get("payload", {})),
            produced_at=produced_at,
        )
