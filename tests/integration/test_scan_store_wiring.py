"""Integration test: scan → store → load → analyze (W-E1)."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode, ScanResult
from venruk.store import StoreFactory


@pytest.fixture
def tiny_project(tmp_path: Path) -> Path:
    (tmp_path / "main.py").write_text("x = 1\n")
    return tmp_path


def test_persist_scan_single_write_path(tiny_project: Path) -> None:
    service = ScanService(root_path=tiny_project)
    result = ScanResult(project_name="demo", findings=[], scanners_run=["quality"])
    service.persist_scan(result)
    assert service.last_persisted is True

    store = StoreFactory.resolve(tiny_project)
    loaded = store.load_scan(result.scan_id)
    assert loaded.scan_id == result.scan_id


def test_orchestrator_passes_persist_to_scan_service(tiny_project: Path) -> None:
    mock_result = ScanResult(project_name="demo", findings=[], scanners_run=["quality"])

    with patch("venruk.app.runtime_orchestrator.ScanService") as svc_cls:
        instance = svc_cls.return_value
        instance.scan.return_value = mock_result
        instance.last_persisted = True

        orch = IntelligenceRuntimeOrchestrator(tiny_project)
        run = orch.run(scan=True, persist=True)

        instance.scan.assert_called_once()
        assert instance.scan.call_args.kwargs.get("persist") is True
        assert any(d.step == "store" and d.status == "ok" for d in run.diagnostics)


def test_store_load_after_persist_deterministic(tiny_project: Path) -> None:
    service = ScanService(root_path=tiny_project)
    result = ScanResult(
        project_name="demo",
        findings=[],
        scanners_run=["quality"],
        scan_mode=ScanMode.QUICK,
    )
    service.persist_scan(result)
    store = StoreFactory.resolve(tiny_project)
    second = store.load_scan(result.scan_id)
    assert second.scan_id == result.scan_id
    assert second.project_name == result.project_name

