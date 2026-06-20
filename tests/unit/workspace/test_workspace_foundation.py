"""Unit tests — Engineering Workspace (Wave B)."""
from __future__ import annotations

import pytest

from venruk.workspace import (
    DashboardKind,
    IDEClient,
    WorkspaceBuilder,
    create_workspace,
    render_dashboard_view,
    render_ide_view,
    reset_runtime_registry,
)
from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
from venruk.workspace.runtime import RuntimeEventType, get_runtime_registry


@pytest.fixture(autouse=True)
def _clean_runtime() -> None:
    reset_runtime_registry()
    yield
    reset_runtime_registry()


@pytest.fixture
def small_repo(tmp_path):
    root = tmp_path / "small"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    (root / "pyproject.toml").write_text('[project]\nname = "small"\nversion = "0.1.0"\n')
    return root


@pytest.fixture
def medium_repo(tmp_path):
    root = tmp_path / "medium"
    root.mkdir()
    for i in range(25):
        (root / f"m_{i}.py").write_text(f"x = {i}\n")
    (root / "pyproject.toml").write_text('[project]\nname = "medium"\nversion = "0.1.0"\n')
    return root


def test_workspace_aggregates_pipeline(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    assert ws.workspace_id
    assert ws.repository_summary.repo_id
    assert ws.review is not None
    assert ws.content_hash
    assert ws.platform_version.platform_api_version == "workspace/2.1"
    assert ws.snapshot_id
    assert ws.subdocuments is not None
    assert ws.subdocuments.review is not None
    assert ws.subdocuments.review.schema_id == "review.v1"


def test_all_view_kinds_render(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    for kind in DashboardKind:
        dash = render_dashboard_view(ws, kind)
        assert dash["kind"] == kind.value
        assert dash["widgets"]


def test_workspace_assemble_from_orchestrator(small_repo) -> None:
    """from_run_result composes orchestrator outputs without re-scanning."""
    (small_repo / "app.py").write_text("password='secret'\nresult = eval('1')\n")
    run = IntelligenceRuntimeOrchestrator(small_repo).run(scan=True, persist=False)
    ws = WorkspaceBuilder().from_run_result(run, project_root=small_repo)
    assert ws.scan_id == run.scan_id
    if run.review_result is not None:
        assert ws.review is not None


def test_dashboards_from_projections_only(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    for kind in DashboardKind:
        dash = render_dashboard_view(ws, kind)
        assert dash["kind"] == kind.value
        assert dash["widgets"]


def test_ide_uses_review_renderer(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    for client in (IDEClient.VSCODE, IDEClient.CURSOR, IDEClient.JETBRAINS):
        out = render_ide_view(ws, client)
        assert isinstance(out, dict)
        assert out.get("snapshot_id") or out.get("schema_version")
    cli = render_ide_view(ws, IDEClient.CLI)
    assert isinstance(cli, str)


def test_runtime_events(small_repo) -> None:
    reg = get_runtime_registry()
    events: list = []
    reg.subscribe(RuntimeEventType.WORKSPACE_CREATED, lambda e: events.append(e))
    create_workspace(small_repo, persist=False, notify_runtime=True)
    assert len(events) == 1
    assert events[0].workspace_id


def test_trust_metadata(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    assert ws.provenance.engine_name == "engineering-workspace"
    assert ws.confidence.source
    assert ws.scope
    data = ws.to_dict()
    assert data["content_hash"] == ws.content_hash
