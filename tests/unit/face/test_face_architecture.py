"""Architecture tests — Face freeze v3 foundation."""

from __future__ import annotations

import pytest

from venruk.app.face_service import FaceService
from venruk.contracts import SnapshotStore
from venruk.contracts.canonical import CANONICAL_TYPES, DERIVED_TYPES
from venruk.intelligence.services import derive_intelligence
from venruk.projections import (
    ProjectionBuilder,
    ViewKind,
    reset_read_model_cache,
)
from venruk.workspace import create_workspace, render_dashboard_view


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


def test_workspace_has_no_dashboards_field(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    assert not hasattr(ws, "dashboards") or "dashboards" not in ws.to_dict()
    assert ws.snapshot_id
    assert ws.platform_version.platform_api_version == "workspace/2.0"


def test_intelligence_snapshot_persist_roundtrip(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=True)
    store = SnapshotStore(small_repo)
    loaded = store.load(bundle.snapshot.snapshot_id)
    assert loaded.snapshot_id == bundle.snapshot.snapshot_id
    assert loaded.schema_version.startswith("intelligence_snapshot/")


def test_scan_report_is_public_contract(small_repo) -> None:
    bundle = FaceService().build(small_repo, persist=False)
    report = bundle.report.to_dict()
    assert report["schema_version"].startswith("scan_report/")
    assert "intelligence" in report
    assert "widgets" not in report


def test_projections_are_derived_not_on_workspace(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    view = ProjectionBuilder().build(ws, intel, ViewKind.ENGINEERING)
    assert view.widgets
    dash = render_dashboard_view(ws, ViewKind.ENGINEERING)
    assert dash["widgets"]


def test_read_model_cache(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    svc = FaceService()
    a = svc.render_view(ws, ViewKind.SECURITY)
    b = svc.render_view(ws, ViewKind.SECURITY)
    assert a == b


def test_canonical_vs_derived_sets() -> None:
    assert "intelligence_snapshot" in CANONICAL_TYPES
    assert "view_dto" in DERIVED_TYPES
    assert CANONICAL_TYPES.isdisjoint(DERIVED_TYPES)


def test_trend_engine_from_snapshots(small_repo) -> None:
    FaceService().build(small_repo, persist=True)
    from venruk.contracts.trend_store import TrendStore
    from venruk.intelligence.trends import derive_trends

    trends = derive_trends(small_repo)
    assert trends["source"] in ("trend_store", "snapshot_bootstrap")
    assert TrendStore(small_repo).list_recent(limit=5)


def test_persona_routing(small_repo) -> None:
    from venruk.projections.personas import PersonaKind, resolve_persona

    view, profile = resolve_persona(PersonaKind.PR)
    assert view.value == "pull_request"
    bundle = FaceService().build(small_repo, persist=False, persona="audit")
    assert bundle.report.profile.value == "compliance"


def test_diff_engine(small_repo) -> None:
    a = FaceService().build(small_repo, persist=True)
    b = FaceService().build(small_repo, persist=True)
    assert b.diff is not None


def test_event_log_on_persist(small_repo) -> None:
    FaceService().build(small_repo, persist=True)
    from venruk.contracts.event_log import ScanEventLog
    from venruk.contracts.events import FaceEventType

    events = ScanEventLog(small_repo).list_recent(limit=10)
    assert any(e.event_type == FaceEventType.SNAPSHOT_PERSISTED for e in events)
