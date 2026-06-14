"""Face Workflow mode — development process health widgets."""
from __future__ import annotations

import pytest

from venruk.app.face_service import FaceService
from venruk.platform.composition import StaticModeComposition, WorkspaceContext
from venruk.projections.batch_workflow import BATCH_WORKFLOW_ORDER
from venruk.projections.builder import Density, ProjectionBuilder
from venruk.projections.cache import reset_read_model_cache
from venruk.projections.models import ViewKind
from venruk.projections.widget_catalog import catalog_slug_for
from venruk.intelligence.services import derive_intelligence
from venruk.workspace import create_workspace


@pytest.fixture(autouse=True)
def _clean_cache() -> None:
    reset_read_model_cache()
    yield
    reset_read_model_cache()


@pytest.fixture
def small_repo(tmp_path):
    root = tmp_path / "small"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    (root / "pyproject.toml").write_text('[project]\nname = "small"\nversion = "0.1.0"\n')
    return root


def test_workflow_mode_emits_process_health_widgets(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.WORKFLOW)
    assert view.kind == ViewKind.WORKFLOW
    assert view.title == "Workflow Dashboard"
    assert len(view.widgets) == len(BATCH_WORKFLOW_ORDER)
    assert [w.id for w in view.widgets] == [catalog_slug_for(name) for name in BATCH_WORKFLOW_ORDER]
    for widget in view.widgets:
        assert widget.data.get("dto_type"), f"Missing dto_type on {widget.id}"


def test_workflow_composition_selects_full_widget_set(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    ctx = WorkspaceContext(mode_id="workflow", workspace=ws, intelligence=intel, density=Density.STANDARD)
    selected = StaticModeComposition().compose(ctx)
    assert len(selected) == len(BATCH_WORKFLOW_ORDER)
    assert [w.id for w in selected] == [catalog_slug_for(name) for name in BATCH_WORKFLOW_ORDER]


def test_workflow_mode_is_not_git_visualization(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.WORKFLOW)
    ids = {w.id for w in view.widgets}
    forbidden = {"dependency-graph", "ownership", "contributor"}
    assert ids.isdisjoint(forbidden)


def test_face_service_workflow_view_routable(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False)
    view = FaceService().render_view(
        bundle.workspace,
        ViewKind.WORKFLOW,
        intelligence=bundle.intelligence,
        use_cache=False,
    )
    assert view["kind"] == "workflow"
    assert len(view["widgets"]) == len(BATCH_WORKFLOW_ORDER)


def test_workflow_view_http_endpoint(small_repo, monkeypatch) -> None:
    from fastapi.testclient import TestClient

    from venruk.dashboard import server as dashboard_server

    monkeypatch.setattr(dashboard_server, "DEFAULT_PROJECT_ROOT", small_repo)
    client = TestClient(dashboard_server.app)
    resp = client.get("/api/workspace/view/workflow")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["view"]["kind"] == "workflow"
    assert len(data["view"]["widgets"]) == len(BATCH_WORKFLOW_ORDER)
