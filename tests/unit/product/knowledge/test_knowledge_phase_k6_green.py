"""EKPP Phase K6 gate — living documentation sync refreshes stale only."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.product.knowledge import (
    get_knowledge_service,
    reset_knowledge_service,
    reset_sync_subscriber_registry,
)
from venruk.product.knowledge.sync import DocumentationSync

if TYPE_CHECKING:
    pass


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_knowledge_service()
    reset_sync_subscriber_registry()
    yield
    reset_knowledge_service()
    reset_sync_subscriber_registry()


def _fixture_workspace(tmp_path: Path):
    root = tmp_path / "proj"
    root.mkdir()
    (root / "lib.py").write_text("x = 1\n")
    from venruk.dashboard.routes.workspace_routes import build_workspace_route_services

    ws = build_workspace_route_services(root).workspace_service.build(
        root, persist=False, notify_runtime=False
    )
    return root, ws


def test_sync_skipped_when_flag_disabled(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_KNOWLEDGE_SYNC", "false")
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    service.generate_objects(ws, record_session=False)
    result = service.sync_documentation(ws)
    assert result.status == "skipped"
    assert result.refreshed_n == 0


def test_snapshot_drift_marks_objects_stale(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    objects = service.generate_objects(ws, record_session=False)
    assert all(not o.stale for o in objects)

    marked = service.repository.mark_stale_for_snapshot_drift("snap-new")
    assert marked == len(objects)
    stale = service.repository.stale_objects()
    assert len(stale) == len(objects)


def test_sync_refreshes_only_stale_objects(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_KNOWLEDGE_SYNC", "true")
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    objects = service.generate_objects(ws, record_session=False)
    assert len(objects) == 9

    # Mark only one object stale; others stay fresh.
    target = objects[0]
    target_version_before = target.version
    service.repository.mark_object_stale(target.object_id, reason="test")

    before = {
        o.object_id: (o.version, o.content_hash)
        for o in service.repository.list_all()
        if not o.stale
    }
    result = service.sync_documentation(ws, force=True)
    after = {
        o.object_id: (o.version, o.content_hash)
        for o in service.repository.list_all()
        if not o.stale
    }

    assert result.refreshed_n == 1
    assert target.object_id in after
    assert after[target.object_id][0] >= target_version_before
    for oid, pair in before.items():
        if oid != target.object_id:
            assert after[oid] == pair


def test_sync_leaves_fresh_objects_untouched(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_KNOWLEDGE_SYNC", "true")
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    service.generate_objects(ws, record_session=False)
    hashes_before = {o.object_id: o.content_hash for o in service.list_objects()}

    result = service.sync_documentation(ws, force=True)
    hashes_after = {o.object_id: o.content_hash for o in service.list_objects()}

    assert result.refreshed_n == 0
    assert hashes_before == hashes_after


def test_sync_completed_event_emitted(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_KNOWLEDGE_SYNC", "true")
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    obj = service.generate_objects(ws, record_session=False)[0]
    service.repository.mark_object_stale(obj.object_id, reason="test")

    service.sync_documentation(ws, force=True)
    events = service.repository.events_path.read_text()
    assert "knowledge.sync.completed" in events


def test_execution_outcome_marks_timeline_stale(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    service.generate_objects(ws, record_session=False)
    sync = DocumentationSync(
        service.repository,
        service._generator,  # noqa: SLF001
        project_root=root,
        derive_intelligence=service.core_coordinator.derive_intelligence,
    )
    marked = sync.on_execution_outcome(repository=ws.repo_id, session_id="exs.abc")
    assert marked >= 1
    assert service.repository.stale_objects()


def test_on_learning_lesson_marks_capability_stale(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    service.generate_objects(ws, record_session=False)
    sync = DocumentationSync(
        service.repository,
        service._generator,  # noqa: SLF001
        project_root=root,
        derive_intelligence=service.core_coordinator.derive_intelligence,
    )
    marked = sync.on_learning_lesson(lesson_id="lesson-1", topic="security")
    assert marked >= 1


def test_v1_sync_route(tmp_path: Path, monkeypatch) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    monkeypatch.setenv("VENRUK_PRODUCT_KNOWLEDGE_SYNC", "true")
    root, _ = _fixture_workspace(tmp_path)
    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    resp = client.post("/v1/api/product/knowledge/sync", json={"force": True})
    assert resp.status_code == 200
    body = resp.json()
    assert body["schema"] == "knowledge-sync/1.0"
    assert "refreshed_n" in body["sync"]
