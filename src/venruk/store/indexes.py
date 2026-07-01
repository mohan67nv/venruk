"""Store query index contracts (MRP-07 / AR AS8)."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol


@dataclass(frozen=True)
class FindingIndexEntry:
    finding_id: str
    scan_id: str
    rule_id: str
    severity: str
    file_path: str


@dataclass(frozen=True)
class ScanSnapshotIndexEntry:
    scan_id: str
    repo_id: str
    created_at: str
    finding_count: int


class FindingIndex(ABC):
    @abstractmethod
    def list_by_scan(self, scan_id: str, *, limit: int = 100) -> list[FindingIndexEntry]:
        raise NotImplementedError

    @abstractmethod
    def search(self, query: str, *, limit: int = 25) -> list[FindingIndexEntry]:
        raise NotImplementedError

    @abstractmethod
    def list_hot_findings(self, scan_id: str, *, limit: int = 20) -> list[FindingIndexEntry]:
        """Severity-ranked hotspots — sidecar index when available (P6-2)."""
        raise NotImplementedError


class ScanSnapshotIndex(ABC):
    @abstractmethod
    def list_recent(self, *, limit: int = 20) -> list[ScanSnapshotIndexEntry]:
        raise NotImplementedError


class DeploymentIndex(ABC):
    @abstractmethod
    def list_deployments(self, *, limit: int = 20) -> list[dict[str, Any]]:
        raise NotImplementedError


class WorkspaceIndex(ABC):
    @abstractmethod
    def list_workspaces(self, *, limit: int = 20) -> list[dict[str, Any]]:
        raise NotImplementedError


class TenantStoreRouter(Protocol):
    def route(self, tenant_id: str, project_root: Path) -> Path:
        ...
