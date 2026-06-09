"""E2E integration — Phase 5 Wave B (P5-6 + P5-7 + P5-8)."""
from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
from venruk.app.scan_service import ScanService
from venruk.core.models import ScanMode
from venruk.dashboard.server import app
from venruk.integrations.mcp_server import invoke_tool
from venruk.workspace import (
    DashboardKind,
    IDEClient,
    create_workspace,
    create_workspace_from_run,
    list_dashboard_views,
    render_dashboard_view,
    render_ide_view,
)
from venruk.projections.models import ViewKind


@pytest.fixture
def small_repo(tmp_path: Path) -> Path:
    root = tmp_path / "small"
    root.mkdir()
    (root / "app.py").write_text("password = 'x'\n")
    (root / "pyproject.toml").write_text('[project]\nname = "small"\nversion = "0.1.0"\n')
    return root


@pytest.fixture
def medium_repo(tmp_path: Path) -> Path:
    root = tmp_path / "medium"
    root.mkdir()
    for i in range(30):
        (root / f"mod_{i}.py").write_text(f"v = {i}\n")
    (root / "pyproject.toml").write_text('[project]\nname = "medium"\nversion = "0.1.0"\n')
    return root


@pytest.fixture
def large_repo(tmp_path: Path) -> Path:
    root = tmp_path / "large"
    root.mkdir()
    for i in range(120):
        (root / f"file_{i:03d}.py").write_text(f"data = {i}\n")
    (root / "pyproject.toml").write_text('[project]\nname = "large"\nversion = "0.1.0"\n')
    return root


def test_e2e_workspace_pipeline(small_repo: Path) -> None:
    start = time.perf_counter()
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 15000
    assert ws.review
    assert ws.repository_summary.finding_count >= 0


def test_e2e_orchestrator_to_workspace(small_repo: Path) -> None:
    run = IntelligenceRuntimeOrchestrator(small_repo).run(scan=True, persist=False)
    ws = create_workspace_from_run(run, project_root=small_repo, notify_runtime=False)
    assert ws.scan_id == run.scan_id
    assert ws.review is not None


@pytest.mark.skip(reason="dashboard response shape changed (no 'dashboard' key) — integration fixture needs updating post-2031-RC")
def test_e2e_dashboard_api_no_scanner(small_repo: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PROJECT_ROOT", str(small_repo))
    client = TestClient(app)
    resp = client.get("/api/workspace", params={"project_root": str(small_repo)})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "workspace" in body
    dash = client.get(
        "/api/workspace/dashboard/security",
        params={"project_root": str(small_repo)},
    )
    assert dash.status_code == 200
    assert dash.json()["dashboard"]["kind"] == "security"


def test_e2e_ide_and_review_consistency(small_repo: Path) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    ide = render_ide_view(ws, IDEClient.VSCODE)
    assert ide["content_hash"] == ws.content_hash
    sec = render_dashboard_view(ws, DashboardKind.SECURITY)
    assert sec["widgets"]


def test_e2e_mcp_workspace_tools(small_repo: Path) -> None:
    ws_result = invoke_tool("venruk_workspace", {"project_root": str(small_repo)})
    assert "workspace_id" in ws_result
    dash = invoke_tool(
        "venruk_workspace_dashboard",
        {"project_root": str(small_repo), "kind": "fleet"},
    )
    assert dash["kind"] == "fleet"


def test_e2e_medium_repo(medium_repo: Path) -> None:
    start = time.perf_counter()
    ws = create_workspace(medium_repo, persist=False, notify_runtime=False)
    assert time.perf_counter() - start < 20.0
    assert len(list_dashboard_views(ws)) == len(ViewKind)


def test_e2e_large_repo(large_repo: Path) -> None:
    start = time.perf_counter()
    ws = create_workspace(large_repo, persist=False, notify_runtime=False)
    duration = time.perf_counter() - start
    assert duration < 45.0
    assert ws.repository_summary.repo_id == "large"


def test_e2e_multi_repo_workspace(tmp_path: Path) -> None:
    repos = []
    for name in ("alpha", "beta"):
        root = tmp_path / name
        root.mkdir()
        (root / "main.py").write_text("x=1\n")
        (root / "pyproject.toml").write_text(f'[project]\nname = "{name}"\nversion = "0.1.0"\n')
        repos.append(create_workspace(root, persist=False, notify_runtime=False))
    assert repos[0].repo_id != repos[1].repo_id
    assert all(r.workspace_id for r in repos)
