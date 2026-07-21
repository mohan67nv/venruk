"""Postgres store indexes — query layer over ``venruk_scans`` (MRP-07 / P-06 H-01)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import text

from venruk.store._filesystem_indexes import FilesystemFindingIndex, FilesystemScanSnapshotIndex
from venruk.store._hot_findings import build_hot_findings_index
from venruk.store.indexes import (
    DeploymentIndex,
    FindingIndex,
    FindingIndexEntry,
    ScanSnapshotIndex,
    ScanSnapshotIndexEntry,
    WorkspaceIndex,
)

if TYPE_CHECKING:
    from venruk.store._postgres import PostgreSQLStore


def _finding_entry(finding: Any, scan_id: str) -> FindingIndexEntry:
    if hasattr(finding, "rule_id") and hasattr(finding, "location"):
        severity = finding.severity
        if hasattr(severity, "value"):
            severity = severity.value
        return FindingIndexEntry(
            finding_id=str(getattr(finding, "id", "")),
            scan_id=scan_id,
            rule_id=str(finding.rule_id),
            severity=str(severity or ""),
            file_path=str(finding.location.file_path),
        )
    fd = finding if isinstance(finding, dict) else {}
    loc = fd.get("location") or {}
    severity = fd.get("severity")
    if hasattr(severity, "value"):
        severity = severity.value
    return FindingIndexEntry(
        finding_id=str(fd.get("id") or fd.get("finding_id") or ""),
        scan_id=scan_id,
        rule_id=str(fd.get("rule_id") or ""),
        severity=str(severity or ""),
        file_path=str(loc.get("file_path") or loc.get("file") or fd.get("file_path") or ""),
    )


class _PostgresIndexBase:
    def __init__(self, store: PostgreSQLStore) -> None:
        self._store = store

    @property
    def _uses_postgres(self) -> bool:
        return bool(self._store._database_url)

    def _connection(self):
        engine = self._store._get_engine()
        conn = engine.connect()
        self._store._with_tenant(conn)
        return conn


class PostgresFindingIndex(_PostgresIndexBase, FindingIndex):
    def list_by_scan(self, scan_id: str, *, limit: int = 100) -> list[FindingIndexEntry]:
        if not self._uses_postgres:
            return FilesystemFindingIndex(self._store._root).list_by_scan(scan_id, limit=limit)
        try:
            scan = self._store.load_scan(scan_id)
        except Exception:
            return []
        return [_finding_entry(finding, scan_id) for finding in scan.findings[:limit]]

    def search(self, query: str, *, limit: int = 25) -> list[FindingIndexEntry]:
        if not self._uses_postgres:
            return FilesystemFindingIndex(self._store._root).search(query, limit=limit)
        needle = query.lower()
        hits: list[FindingIndexEntry] = []
        for manifest in self._store.list_scans():
            if len(hits) >= limit:
                break
            for entry in self.list_by_scan(manifest.scan_id, limit=limit):
                hay = f"{entry.rule_id} {entry.file_path} {entry.severity}".lower()
                if needle in hay:
                    hits.append(entry)
                    if len(hits) >= limit:
                        break
        return hits

    def list_hot_findings(self, scan_id: str, *, limit: int = 20) -> list[FindingIndexEntry]:
        if not self._uses_postgres:
            return FilesystemFindingIndex(self._store._root).list_hot_findings(scan_id, limit=limit)
        try:
            scan = self._store.load_scan(scan_id)
        except Exception:
            return []
        return build_hot_findings_index(scan)[:limit]


class PostgresScanSnapshotIndex(_PostgresIndexBase, ScanSnapshotIndex):
    def list_recent(self, *, limit: int = 20) -> list[ScanSnapshotIndexEntry]:
        if not self._uses_postgres:
            return FilesystemScanSnapshotIndex(self._store._root).list_recent(limit=limit)
        with self._connection() as conn:
            rows = conn.execute(
                text(
                    """
                    SELECT scan_id,
                           created_at,
                           payload->>'project_name' AS project_name,
                           COALESCE(jsonb_array_length(payload->'findings'), 0) AS finding_count
                    FROM venruk_scans
                    WHERE tenant_id = :tenant_id
                    ORDER BY created_at DESC
                    LIMIT :limit
                    """
                ),
                {"tenant_id": self._store._tenant.tenant_id, "limit": limit},
            ).fetchall()
        return [
            ScanSnapshotIndexEntry(
                scan_id=str(row[0]),
                repo_id=str(row[2] or ""),
                created_at=str(row[1] or ""),
                finding_count=int(row[3] or 0),
            )
            for row in rows
        ]


class PostgresDeploymentIndex(_PostgresIndexBase, DeploymentIndex):
    def list_deployments(self, *, limit: int = 20) -> list[dict[str, Any]]:
        if not self._uses_postgres:
            return []
        with self._connection() as conn:
            rows = conn.execute(
                text(
                    """
                    SELECT scan_id,
                           created_at,
                           payload->>'project_name' AS project_name,
                           payload->>'scan_mode' AS scan_mode
                    FROM venruk_scans
                    WHERE tenant_id = :tenant_id
                    ORDER BY created_at DESC
                    LIMIT :limit
                    """
                ),
                {"tenant_id": self._store._tenant.tenant_id, "limit": limit},
            ).fetchall()
        return [
            {
                "deployment_id": str(row[0]),
                "scan_id": str(row[0]),
                "project_name": str(row[2] or ""),
                "scan_mode": str(row[3] or ""),
                "deployed_at": str(row[1] or ""),
            }
            for row in rows
        ]


class PostgresWorkspaceIndex(_PostgresIndexBase, WorkspaceIndex):
    def list_workspaces(self, *, limit: int = 20) -> list[dict[str, Any]]:
        if not self._uses_postgres:
            return []
        with self._connection() as conn:
            rows = conn.execute(
                text(
                    """
                    SELECT DISTINCT ON (payload->>'project_name')
                           payload->>'project_name' AS project_name,
                           scan_id,
                           created_at
                    FROM venruk_scans
                    WHERE tenant_id = :tenant_id
                      AND COALESCE(payload->>'project_name', '') <> ''
                    ORDER BY payload->>'project_name', created_at DESC
                    LIMIT :limit
                    """
                ),
                {"tenant_id": self._store._tenant.tenant_id, "limit": limit},
            ).fetchall()
        return [
            {
                "workspace_id": str(row[0]),
                "project_name": str(row[0]),
                "latest_scan_id": str(row[1]),
                "updated_at": str(row[2] or ""),
            }
            for row in rows
        ]
