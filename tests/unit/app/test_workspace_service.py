"""WorkspaceService characterization tests (MRP-02 / ADR-012)."""

from __future__ import annotations

from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
from venruk.app.workspace_service import WorkspaceService
from venruk.workspace import create_workspace


def test_workspace_service_uses_orchestrator_by_default(small_repo) -> None:
    ws = WorkspaceService().build(small_repo, persist=False, notify_runtime=False)
    assert ws.workspace_id
    assert ws.scan_id
    assert ws.repository_summary.repo_id


def test_workspace_service_pipeline_fast_path(small_repo) -> None:
    ws = WorkspaceService().build(
        small_repo,
        persist=False,
        notify_runtime=False,
        via_orchestrator=False,
    )
    assert ws.review is not None


def test_production_surfaces_import_workspace_service() -> None:
    import venruk.dashboard.server as dash
    import venruk.search.api as search

    assert hasattr(dash, "WorkspaceService")
    assert hasattr(search, "WorkspaceService")


def test_create_workspace_fast_path_unchanged_for_tests(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    assert ws.scan_id


def test_build_from_run_matches_orchestrator(small_repo) -> None:
    (small_repo / "app.py").write_text("password='secret'\n")
    run = IntelligenceRuntimeOrchestrator(small_repo).run(scan=True, persist=False)
    ws = WorkspaceService().build_from_run(run, project_root=small_repo, notify_runtime=False)
    assert ws.scan_id == run.scan_id
