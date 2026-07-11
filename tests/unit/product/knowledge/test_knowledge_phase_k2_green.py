"""EKPP Phase K2 gate — blueprint engine, templates, golden-file, routes, CLI."""
from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.product.knowledge import (
    BLUEPRINT_VERSION,
    Blueprint,
    BlueprintEngine,
    get_knowledge_service,
    reset_knowledge_service,
    template_kinds,
)
from venruk.product.knowledge.templates import BLUEPRINT_TEMPLATES

if TYPE_CHECKING:
    pass

GOLDEN = Path(__file__).parent / "golden" / "architecture_blueprint.json"


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_knowledge_service()
    yield
    reset_knowledge_service()


def _fixture_workspace(tmp_path: Path):
    root = tmp_path / "proj"
    root.mkdir()
    (root / "service.py").write_text("def run():\n    return 42\n")
    from venruk.dashboard.routes.workspace_routes import build_workspace_route_services

    ws = build_workspace_route_services(root).workspace_service.build(
        root, persist=False, notify_runtime=False
    )
    return root, ws


# ── Templates ──────────────────────────────────────────────────────────────────

def test_three_blueprint_kinds_defined() -> None:
    kinds = template_kinds()
    assert kinds == ("architecture", "security", "dependency")
    assert set(kinds).issubset(set(BLUEPRINT_TEMPLATES.keys()))


def test_blueprint_build_rejects_unknown_kind() -> None:
    with pytest.raises(ValueError):
        Blueprint.build(
            kind="alien",
            title="X",
            object_ids=(),
            source_snapshot_id="snap-1",
        )


# ── Engine ─────────────────────────────────────────────────────────────────────

def test_engine_composes_architecture_from_objects_only(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    objects = service.generate_objects(ws, record_session=False)
    engine = BlueprintEngine()
    bp = engine.compose("architecture", objects, source_snapshot_id=ws.snapshot_id)

    assert bp.kind == "architecture"
    assert len(bp.sections) == 4
    assert len(bp.diagrams) == 1
    assert bp.diagrams[0]["kind"] == "mermaid"
    assert bp.content_hash
    assert all(s["object_id"] in bp.object_ids for s in bp.sections)


def test_engine_composes_security_and_dependency(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    objects = service.generate_objects(ws, record_session=False)
    engine = BlueprintEngine()

    security = engine.compose("security", objects, source_snapshot_id=ws.snapshot_id)
    dependency = engine.compose("dependency", objects, source_snapshot_id=ws.snapshot_id)

    assert security.kind == "security"
    assert len(security.sections) == 4
    assert dependency.kind == "dependency"
    assert len(dependency.sections) == 4


def test_architecture_blueprint_matches_golden_file(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    bp = service.generate_blueprint(ws, "architecture", ensure_objects=True)
    engine = BlueprintEngine()
    shape = engine.golden_shape(bp)
    expected = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert shape == expected


def test_blueprint_published_event_emitted(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    bp = service.generate_blueprint(ws, "architecture")
    events = service.repository.events_path.read_text()
    assert "knowledge.blueprint.published" in events
    assert bp.blueprint_id in events


def test_blueprint_roundtrip(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    bp = service.generate_blueprint(ws, "architecture")
    loaded = service.get_blueprint(bp.blueprint_id)
    assert loaded is not None
    assert Blueprint.from_dict(bp.to_dict()) == loaded


# ── Routes ─────────────────────────────────────────────────────────────────────

def test_v1_blueprint_routes(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root, _ = _fixture_workspace(tmp_path)
    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    created = client.post(
        "/v1/api/product/knowledge/blueprints",
        json={"kind": "architecture"},
    )
    assert created.status_code == 200
    body = created.json()
    assert body["schema"] == BLUEPRINT_VERSION
    bid = body["blueprint"]["blueprint_id"]

    fetched = client.get(f"/v1/api/product/knowledge/blueprints/{bid}")
    assert fetched.status_code == 200
    assert fetched.json()["manifest"]["artifact_kind"] == "blueprint"

    bad = client.post(
        "/v1/api/product/knowledge/blueprints",
        json={"kind": "nonexistent"},
    )
    assert bad.status_code == 400

    missing = client.get("/v1/api/product/knowledge/blueprints/bp.nope")
    assert missing.status_code == 404
