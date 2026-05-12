"""Orchestrator ↔ workspace parity (MRP-03 / IR S2)."""

from __future__ import annotations

from venruk.app.runtime_orchestrator import IntelligenceRuntimeOrchestrator
from venruk.app.workspace_service import WorkspaceService


def test_orchestrator_workspace_includes_platform_fields(small_repo) -> None:
    (small_repo / "app.py").write_text("password = 'secret'\n")
    ws = WorkspaceService().build(small_repo, persist=False, notify_runtime=False)
    assert ws.scan_id
    assert ws.platform_version.platform_api_version == "workspace/2.0"
    assert ws.content_hash


def test_orchestrator_run_produces_scan_for_workspace_builder(small_repo) -> None:
    run = IntelligenceRuntimeOrchestrator(small_repo).run(scan=True, persist=False)
    assert run.scan_result is not None
    ws = WorkspaceService().build_from_run(run, project_root=small_repo, notify_runtime=False)
    assert ws.scan_id == run.scan_id
