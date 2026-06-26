"""Store read RBAC tests (W-E6)."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.core.models import ScanMode, ScanResult
from venruk.store._filesystem import FilesystemStore
from venruk.store.exceptions import StoreAccessDeniedError
from venruk.trust.identity import IdentityContext


@pytest.fixture
def store_with_scan(tmp_path: Path) -> FilesystemStore:
    (tmp_path / "app.py").write_text("print('hi')\n")
    store = FilesystemStore.init(tmp_path)
    service_scan = ScanResult(
        project_name="test",
        findings=[],
        scanners_run=["quality"],
        scan_mode=ScanMode.QUICK,
    )
    store.save_scan(service_scan)
    return store


def test_read_allowed_without_identity(store_with_scan: FilesystemStore) -> None:
    assert store_with_scan.latest_scan() is not None


def test_read_denied_without_scan_read_permission(store_with_scan: FilesystemStore) -> None:
    store_with_scan.bind_identity(
        IdentityContext(subject_id="u1", tenant_id="default", roles=("guest",))
    )
    with pytest.raises(StoreAccessDeniedError):
        store_with_scan.latest_scan()


def test_read_allowed_with_viewer_role(store_with_scan: FilesystemStore) -> None:
    store_with_scan.bind_identity(
        IdentityContext(subject_id="u1", tenant_id="default", roles=("viewer",))
    )
    assert store_with_scan.latest_scan() is not None
