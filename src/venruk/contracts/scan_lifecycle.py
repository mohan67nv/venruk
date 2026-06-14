"""FND4 — SSE scan and workspace lifecycle events."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Literal

ScanLifecycleEventType = Literal[
    "scan.started",
    "scan.stage.completed",
    "scan.completed",
    "scan.failed",
    "snapshot.persisted",
    "workspace.invalidated",
    "projection.rebuilt",
    "pr.comment.posted",
]


class ScanJobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class ScanLifecycleEvent:
    """Tenant-scoped event for SSE streams."""

    event_type: ScanLifecycleEventType
    scan_id: str
    repo_id: str
    tenant_id: str
    timestamp: str
    stage: str | None = None
    progress_pct: float | None = None
    metadata: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_type": self.event_type,
            "scan_id": self.scan_id,
            "repo_id": self.repo_id,
            "tenant_id": self.tenant_id,
            "timestamp": self.timestamp,
            "stage": self.stage,
            "progress_pct": self.progress_pct,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def now(
        cls,
        event_type: ScanLifecycleEventType,
        *,
        scan_id: str,
        repo_id: str,
        tenant_id: str,
        stage: str | None = None,
        progress_pct: float | None = None,
        metadata: dict[str, str] | None = None,
    ) -> ScanLifecycleEvent:
        return cls(
            event_type=event_type,
            scan_id=scan_id,
            repo_id=repo_id,
            tenant_id=tenant_id,
            timestamp=datetime.now(UTC).isoformat(),
            stage=stage,
            progress_pct=progress_pct,
            metadata=metadata or {},
        )
