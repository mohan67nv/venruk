"""P-06 H-01/H-02 — Postgres store index implementations."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanMode,
    ScanResult,
    Severity,
)
from venruk.store._models import ScanManifest
from venruk.store._postgres_indexes import (
    PostgresDeploymentIndex,
    PostgresFindingIndex,
    PostgresScanSnapshotIndex,
    PostgresWorkspaceIndex,
)
from venruk.trust.tenant import TenantContext


def _scan_with_finding(scan_id: str = "scan-1") -> ScanResult:
    finding = Finding(
        id="SEC-001",
        title="Secret",
        description="test",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path="app.py", start_line=1, end_line=1),
        rule_id="SEC-001",
        scanner="secrets",
    )
    return ScanResult(
        scan_id=scan_id,
        project_name="demo-repo",
        scan_mode=ScanMode.QUICK,
        findings=[finding],
    )


def _mock_postgres_store(tmp_path: Path) -> MagicMock:
    store = MagicMock()
    store._root = tmp_path
    store._database_url = "postgresql://localhost/venruk"
    store._tenant = TenantContext(tenant_id="tenant-a")
    store.load_scan.return_value = _scan_with_finding()
    store.list_scans.return_value = [
        ScanManifest(
            scan_id="scan-1",
            timestamp=datetime.now(UTC),
            project_name="demo-repo",
            findings_count=1,
        )
    ]
    return store


def test_postgres_finding_index_list_by_scan(tmp_path: Path) -> None:
    store = _mock_postgres_store(tmp_path)
    entries = PostgresFindingIndex(store).list_by_scan("scan-1", limit=10)
    assert len(entries) == 1
    assert entries[0].rule_id == "SEC-001"
    assert entries[0].file_path == "app.py"


def test_postgres_finding_index_search(tmp_path: Path) -> None:
    store = _mock_postgres_store(tmp_path)
    hits = PostgresFindingIndex(store).search("SEC", limit=5)
    assert hits
    assert hits[0].scan_id == "scan-1"


def test_postgres_finding_index_hot_findings(tmp_path: Path) -> None:
    store = _mock_postgres_store(tmp_path)
    hot = PostgresFindingIndex(store).list_hot_findings("scan-1", limit=5)
    assert hot
    assert hot[0].severity == Severity.HIGH.value


def test_postgres_finding_index_filesystem_fallback(tmp_path: Path) -> None:
    store = _mock_postgres_store(tmp_path)
    store._database_url = ""
    with patch(
        "venruk.store._postgres_indexes.FilesystemFindingIndex.list_by_scan",
        return_value=[],
    ) as mock_fs:
        PostgresFindingIndex(store).list_by_scan("scan-1")
    mock_fs.assert_called_once()


def test_postgres_scan_snapshot_index_sql(tmp_path: Path) -> None:
    store = _mock_postgres_store(tmp_path)
    conn = MagicMock()
    conn.execute.return_value.fetchall.return_value = [
        ("scan-1", datetime(2026, 7, 21, tzinfo=UTC), "demo-repo", 3),
    ]
    store._get_engine.return_value.connect.return_value.__enter__.return_value = conn

    entries = PostgresScanSnapshotIndex(store).list_recent(limit=5)
    assert entries[0].scan_id == "scan-1"
    assert entries[0].repo_id == "demo-repo"
    assert entries[0].finding_count == 3


def test_postgres_deployment_index_sql(tmp_path: Path) -> None:
    store = _mock_postgres_store(tmp_path)
    conn = MagicMock()
    conn.execute.return_value.fetchall.return_value = [
        ("scan-1", datetime(2026, 7, 21, tzinfo=UTC), "demo-repo", "quick"),
    ]
    store._get_engine.return_value.connect.return_value.__enter__.return_value = conn

    rows = PostgresDeploymentIndex(store).list_deployments(limit=5)
    assert rows[0]["deployment_id"] == "scan-1"
    assert rows[0]["project_name"] == "demo-repo"


def test_postgres_workspace_index_sql(tmp_path: Path) -> None:
    store = _mock_postgres_store(tmp_path)
    conn = MagicMock()
    conn.execute.return_value.fetchall.return_value = [
        ("demo-repo", "scan-1", datetime(2026, 7, 21, tzinfo=UTC)),
    ]
    store._get_engine.return_value.connect.return_value.__enter__.return_value = conn

    rows = PostgresWorkspaceIndex(store).list_workspaces(limit=5)
    assert rows[0]["workspace_id"] == "demo-repo"
    assert rows[0]["latest_scan_id"] == "scan-1"


def test_postgres_indexes_no_not_implemented() -> None:
    source = Path("src/venruk/store/_postgres_indexes.py").read_text(encoding="utf-8")
    assert "NotImplementedError" not in source
