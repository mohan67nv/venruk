"""ENG-0004 — workspace memory session contract."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

WORKSPACE_MEMORY_SCHEMA_VERSION = "workspace_memory/1.0"


@dataclass(frozen=True)
class WorkspaceMemorySession:
    snapshot_id: str
    repo_id: str
    tenant_id: str
    recorded_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": WORKSPACE_MEMORY_SCHEMA_VERSION,
            "snapshot_id": self.snapshot_id,
            "repo_id": self.repo_id,
            "tenant_id": self.tenant_id,
            "recorded_at": self.recorded_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkspaceMemorySession:
        return cls(
            snapshot_id=str(data["snapshot_id"]),
            repo_id=str(data["repo_id"]),
            tenant_id=str(data.get("tenant_id", "default")),
            recorded_at=str(data.get("recorded_at", datetime.now(UTC).isoformat())),
        )
