"""Postgres store index stubs — Phase 6 scale path (MRP-07 / AR AS8)."""
from __future__ import annotations

from typing import Any

from venruk.store.indexes import DeploymentIndex, FindingIndex, FindingIndexEntry, ScanSnapshotIndex, ScanSnapshotIndexEntry, WorkspaceIndex


class PostgresFindingIndex(FindingIndex):
    def list_by_scan(self, scan_id: str, *, limit: int = 100) -> list[FindingIndexEntry]:
        raise NotImplementedError("PostgresFindingIndex planned for Phase 6")

    def search(self, query: str, *, limit: int = 25) -> list[FindingIndexEntry]:
        raise NotImplementedError("PostgresFindingIndex planned for Phase 6")

    def list_hot_findings(self, scan_id: str, *, limit: int = 20) -> list[FindingIndexEntry]:
        raise NotImplementedError("PostgresFindingIndex planned for Phase 6")


class PostgresScanSnapshotIndex(ScanSnapshotIndex):
    def list_recent(self, *, limit: int = 20) -> list[ScanSnapshotIndexEntry]:
        raise NotImplementedError("PostgresScanSnapshotIndex planned for Phase 6")


class PostgresDeploymentIndex(DeploymentIndex):
    def list_deployments(self, *, limit: int = 20) -> list[dict[str, Any]]:
        raise NotImplementedError("PostgresDeploymentIndex planned for Phase 6")


class PostgresWorkspaceIndex(WorkspaceIndex):
    def list_workspaces(self, *, limit: int = 20) -> list[dict[str, Any]]:
        raise NotImplementedError("PostgresWorkspaceIndex planned for Phase 6")
