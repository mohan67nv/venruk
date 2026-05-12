"""Wave B performance validation."""
from __future__ import annotations

import time

import pytest

from venruk.workspace import create_workspace, render_dashboard_view, render_ide_view
from venruk.projections.models import DashboardKind
from venruk.workspace.ide import IDEClient


@pytest.fixture
def medium_repo(tmp_path):
    root = tmp_path / "medium"
    root.mkdir()
    for i in range(30):
        (root / f"m_{i}.py").write_text(f"x={i}\n")
    (root / "pyproject.toml").write_text('[project]\nname = "medium"\nversion = "0.1.0"\n')
    return root


@pytest.mark.phase5_sla
def test_workspace_construction_under_15s(medium_repo) -> None:
    start = time.perf_counter()
    create_workspace(medium_repo, persist=False, notify_runtime=False)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 15000, f"Workspace construction {ms:.0f}ms exceeds 15s budget"


@pytest.mark.phase5_sla
def test_dashboard_render_under_50ms(medium_repo) -> None:
    ws = create_workspace(medium_repo, persist=False, notify_runtime=False)
    start = time.perf_counter()
    for kind in DashboardKind:
        render_dashboard_view(ws, kind)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 50, f"Dashboard render {ms:.1f}ms exceeds 50ms budget"


@pytest.mark.phase5_sla
def test_ide_render_under_100ms(medium_repo) -> None:
    ws = create_workspace(medium_repo, persist=False, notify_runtime=False)
    start = time.perf_counter()
    render_ide_view(ws, IDEClient.VSCODE)
    render_ide_view(ws, IDEClient.REST)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 100, f"IDE render {ms:.1f}ms exceeds 100ms budget"
