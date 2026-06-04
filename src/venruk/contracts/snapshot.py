"""IntelligenceSnapshot — immutable canonical persisted engineering snapshot."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

DataResidency = Literal["eu", "us", "apac", "other"]

from venruk.platform import generate_id
from venruk.platform.observability import record_snapshot_deser_error, record_snapshot_read_duration
from venruk.workspace.models import WORKSPACE_API_VERSION, EngineeringWorkspace

SNAPSHOT_SCHEMA_VERSION = "intelligence_snapshot/1.0"


@dataclass(frozen=True)
class IntelligenceSnapshot:
    """
    Immutable canonical snapshot persisted before projections.

    Reserves Phase 6 hooks: decision_ids, capability_ids.
    """

    snapshot_id: str
    schema_version: str
    scan_id: str
    repo_id: str
    tenant_id: str
    workspace_id: str
    content_hash: str
    workspace: dict[str, Any]
    scan_metadata: dict[str, Any]
    trend_metadata: dict[str, Any]
    decision_ids: tuple[str, ...] = ()
    capability_ids: tuple[str, ...] = ()
    parent_snapshot_id: str | None = None
    changed_paths: tuple[str, ...] | None = None
    data_residency: DataResidency = "us"
    produced_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_dict(self) -> dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "schema_version": self.schema_version,
            "scan_id": self.scan_id,
            "repo_id": self.repo_id,
            "tenant_id": self.tenant_id,
            "workspace_id": self.workspace_id,
            "content_hash": self.content_hash,
            "workspace": self.workspace,
            "scan_metadata": self.scan_metadata,
            "trend_metadata": self.trend_metadata,
            "decision_ids": list(self.decision_ids),
            "capability_ids": list(self.capability_ids),
            "parent_snapshot_id": self.parent_snapshot_id,
            "changed_paths": list(self.changed_paths) if self.changed_paths is not None else None,
            "data_residency": self.data_residency,
            "produced_at": self.produced_at.isoformat(),
        }

    @classmethod
    def from_workspace(
        cls,
        workspace: EngineeringWorkspace,
        *,
        tenant_id: str = "default",
        trend_metadata: dict[str, Any] | None = None,
        parent_snapshot_id: str | None = None,
        changed_paths: tuple[str, ...] | None = None,
        data_residency: DataResidency = "us",
    ) -> IntelligenceSnapshot:
        snapshot_id = generate_id("snapshot", workspace.workspace_id, workspace.content_hash)
        return cls(
            snapshot_id=snapshot_id,
            schema_version=SNAPSHOT_SCHEMA_VERSION,
            scan_id=workspace.scan_id,
            repo_id=workspace.repo_id,
            tenant_id=tenant_id,
            workspace_id=workspace.workspace_id,
            content_hash=workspace.content_hash,
            workspace=workspace.to_dict(),
            scan_metadata={
                "scan_id": workspace.scan_id,
                "repo_id": workspace.repo_id,
                "finding_count": len(workspace.findings),
                "recommendation_count": len(workspace.recommendations),
                "workspace_api_version": WORKSPACE_API_VERSION,
            },
            trend_metadata=trend_metadata or {},
            parent_snapshot_id=parent_snapshot_id,
            changed_paths=changed_paths,
            data_residency=data_residency,
        )

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> IntelligenceSnapshot:
        produced = data.get("produced_at")
        if isinstance(produced, str):
            produced_at = datetime.fromisoformat(produced.replace("Z", "+00:00"))
        else:
            produced_at = datetime.now(UTC)
        return cls(
            snapshot_id=str(data["snapshot_id"]),
            schema_version=str(data.get("schema_version", SNAPSHOT_SCHEMA_VERSION)),
            scan_id=str(data["scan_id"]),
            repo_id=str(data["repo_id"]),
            tenant_id=str(data.get("tenant_id", "default")),
            workspace_id=str(data["workspace_id"]),
            content_hash=str(data["content_hash"]),
            workspace=dict(data.get("workspace", {})),
            scan_metadata=dict(data.get("scan_metadata", {})),
            trend_metadata=dict(data.get("trend_metadata", {})),
            decision_ids=tuple(str(x) for x in data.get("decision_ids", [])),
            capability_ids=tuple(str(x) for x in data.get("capability_ids", [])),
            parent_snapshot_id=data.get("parent_snapshot_id"),
            changed_paths=(
                tuple(str(p) for p in data["changed_paths"])
                if data.get("changed_paths") is not None
                else None
            ),
            data_residency=str(data.get("data_residency", "us")),  # type: ignore[arg-type]
            produced_at=produced_at,
        )


class SnapshotStore:
    """Filesystem persistence for IntelligenceSnapshot (canonical only)."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve() / ".venruk" / "store" / "snapshots"

    def save(self, snapshot: IntelligenceSnapshot) -> Path:
        self._root.mkdir(parents=True, exist_ok=True)
        path = self._root / f"{snapshot.snapshot_id}.json"
        path.write_text(json.dumps(snapshot.to_dict(), indent=2), encoding="utf-8")
        latest = self._root / "latest.json"
        latest.write_text(json.dumps({"snapshot_id": snapshot.snapshot_id}), encoding="utf-8")
        return path

    def load(self, snapshot_id: str) -> IntelligenceSnapshot:
        path = self._root / f"{snapshot_id}.json"
        if not path.exists():
            raise FileNotFoundError(f"Snapshot not found: {snapshot_id}")
        started = time.monotonic()
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            return IntelligenceSnapshot.from_dict(payload)
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            record_snapshot_deser_error()
            raise exc
        finally:
            record_snapshot_read_duration((time.monotonic() - started) * 1000, operation="load")

    def load_latest(self) -> IntelligenceSnapshot | None:
        latest = self._root / "latest.json"
        if not latest.exists():
            return None
        started = time.monotonic()
        try:
            meta = json.loads(latest.read_text(encoding="utf-8"))
            sid = meta.get("snapshot_id")
            if not sid:
                return None
        finally:
            record_snapshot_read_duration((time.monotonic() - started) * 1000, operation="load_latest_meta")
        return self.load(str(sid))

    def list_recent(self, *, limit: int = 20) -> tuple[IntelligenceSnapshot, ...]:
        """Load recent snapshots ordered by file mtime (newest first)."""
        if not self._root.exists():
            return ()
        paths = sorted(
            (p for p in self._root.glob("*.json") if p.name != "latest.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        out: list[IntelligenceSnapshot] = []
        for path in paths[:limit]:
            try:
                out.append(IntelligenceSnapshot.from_dict(json.loads(path.read_text(encoding="utf-8"))))
            except (json.JSONDecodeError, KeyError, TypeError):
                record_snapshot_deser_error()
                continue
        return tuple(out)
