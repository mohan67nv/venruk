"""MRP-09 / IF IS8 — job orchestration seam."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

from venruk.app.job_orchestrator import JobOrchestrator, JobStatus, get_job_orchestrator


def test_submit_workspace_job_returns_record(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    ws = MagicMock(workspace_id="ws-123")

    with patch("venruk.app.workspace_service.WorkspaceService") as svc_cls:
        svc_cls.return_value.build.return_value = ws
        orchestrator = JobOrchestrator()
        record = orchestrator.submit_workspace_build(root)

    assert record.status == JobStatus.SUCCEEDED
    assert record.result["workspace_id"] == "ws-123"
    assert orchestrator.get(record.job_id) is not None


def test_api_job_endpoint_returns_202(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "solo")
    root = tmp_path / "repo"
    root.mkdir()
    ws = MagicMock(workspace_id="ws-api")

    with patch("venruk.app.workspace_service.WorkspaceService") as svc_cls:
        svc_cls.return_value.build.return_value = ws
        from fastapi.testclient import TestClient
        from venruk.api.server import create_api_app

        client = TestClient(create_api_app())
        response = client.post(
            "/jobs/workspace",
            params={"project_root": str(root)},
            headers={"X-Venruk-Subject": "dev", "X-Venruk-Roles": "admin"},
        )

    assert response.status_code == 202
    assert response.json()["status"] == "succeeded"
    assert "job_id" in response.json()
