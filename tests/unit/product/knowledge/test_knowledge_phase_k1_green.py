"""EKPP Phase K1 gate — models, generator, store, facade, flags, registry, routes."""
from __future__ import annotations

import json
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pathlib import Path
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.product.feature_flags import is_product_enabled
from venruk.product.knowledge import (
    KNOWLEDGE_OBJECT_VERSION,
    OBJECT_STATES,
    OBJECT_TYPES,
    KnowledgeObject,
    KnowledgeObjectGenerator,
    KnowledgeRepository,
    content_hash,
    get_knowledge_service,
    reset_knowledge_service,
)
from venruk.product.registry import get_product_registry, reset_product_registry


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_knowledge_service()
    reset_product_registry()
    yield
    reset_knowledge_service()
    reset_product_registry()


# ── Models ─────────────────────────────────────────────────────────────────────

def test_object_types_match_program_doc() -> None:
    assert OBJECT_TYPES == (
        "component", "capability", "decision", "risk", "debt",
        "ownership", "timeline_entry", "metric", "evidence",
    )
    assert OBJECT_STATES == ("fresh", "stale", "refreshed", "retired")


def test_knowledge_object_roundtrip() -> None:
    obj = KnowledgeObject.build(
        type="metric",
        title="Health",
        body={"value": 88.0},
        source_snapshot_id="snap-1",
        evidence_refs=("repo=acme",),
    )
    restored = KnowledgeObject.from_dict(obj.to_dict())
    assert restored == obj
    assert restored.schema_version == KNOWLEDGE_OBJECT_VERSION


def test_content_hash_stable() -> None:
    body = {"a": 1, "b": 2}
    assert content_hash(body) == content_hash({"b": 2, "a": 1})


def test_unknown_object_type_rejected() -> None:
    with pytest.raises(ValueError):
        KnowledgeObject.build(
            type="alien",
            title="X",
            body={},
            source_snapshot_id="s1",
        )


def test_version_bump_increments() -> None:
    obj = KnowledgeObject.build(
        type="risk",
        title="Risks",
        body={"critical": 1},
        source_snapshot_id="snap-1",
    )
    bumped = obj.with_version_bump(body={"critical": 2})
    assert bumped.version == 2
    assert bumped.object_id == obj.object_id
    assert bumped.content_hash != obj.content_hash


# ── Generator ──────────────────────────────────────────────────────────────────

def test_generator_emits_nine_evidence_grounded_types(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")

    from venruk.dashboard.routes.workspace_routes import build_workspace_route_services

    ws = build_workspace_route_services(root).workspace_service.build(
        root, persist=False, notify_runtime=False
    )
    from venruk.app.core_coordinator import get_platform_core_coordinator

    intel = get_platform_core_coordinator().derive_intelligence(ws, project_root=root)
    objects = KnowledgeObjectGenerator().generate(ws, intel)

    assert len(objects) == 9
    types = {o.type for o in objects}
    assert types == set(OBJECT_TYPES)
    for obj in objects:
        assert obj.source_snapshot_id == ws.snapshot_id
        assert obj.evidence_refs
        assert obj.confidence > 0
        assert obj.content_hash


def test_generator_rejects_secrets_in_body() -> None:
    from venruk.product.knowledge.knowledge_objects import _guard_body

    with pytest.raises(ValueError):
        _guard_body({"note": "api_key=supersecret123"})


# ── Store ──────────────────────────────────────────────────────────────────────

def test_store_persists_and_queries(tmp_path: Path) -> None:
    repo = KnowledgeRepository(tmp_path)
    obj = KnowledgeObject.build(
        type="metric",
        title="Score",
        body={"value": 90},
        source_snapshot_id="snap-a",
    )
    repo.save(obj)
    loaded = repo.get(obj.object_id)
    assert loaded is not None
    assert loaded.title == "Score"
    assert repo.query(type="metric") == [loaded]
    assert repo.objects_path == tmp_path / ".venruk" / "knowledge" / "knowledge_objects.jsonl"


def test_upsert_marks_stale_on_hash_drift(tmp_path: Path) -> None:
    repo = KnowledgeRepository(tmp_path)
    obj = KnowledgeObject.build(
        type="debt",
        title="Debt",
        body={"total": 1},
        source_snapshot_id="snap-1",
    )
    repo.upsert_fresh(obj)
    changed, event = repo.upsert_fresh(obj.with_version_bump(body={"total": 2}))
    assert event == "knowledge.object.refreshed"
    assert changed.version == 2
    events = repo.events_path.read_text()
    assert "knowledge.object.stale" in events
    assert "knowledge.object.created" in events


# ── Facade ─────────────────────────────────────────────────────────────────────

def test_facade_generate_persists_objects(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "main.py").write_text("print('ok')\n")

    from venruk.dashboard.routes.workspace_routes import build_workspace_route_services

    ws = build_workspace_route_services(root).workspace_service.build(
        root, persist=False, notify_runtime=False
    )
    service = get_knowledge_service(project_root=root)
    objects = service.generate_objects(ws, record_session=False)
    assert len(objects) == 9
    listed = service.list_objects(snapshot_id=ws.snapshot_id)
    assert len(listed) == 9
    cov = service.coverage()
    assert cov["object_count"] == 9
    assert cov["types_covered"] == 9


# ── Flags + registry ───────────────────────────────────────────────────────────

def test_knowledge_flags_registered_with_correct_defaults() -> None:
    assert is_product_enabled("product.knowledge") is True
    assert is_product_enabled("product.knowledge.sync") is False
    assert is_product_enabled("product.knowledge.external_targets") is False
    assert is_product_enabled("product.knowledge.due_diligence") is False


def test_pc07_registered_in_product_catalog() -> None:
    rec = get_product_registry().get("PC-07")
    assert rec.package == "venruk.product.knowledge"
    assert rec.feature_flag == "product.knowledge"
    assert "ENG-0100" in rec.consumes_eng
    assert "ENG-0406" in rec.consumes_eng
    assert rec.status == "partial"


# ── Routes ─────────────────────────────────────────────────────────────────────

def test_v1_knowledge_routes(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("y = 2\n")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    gen = client.post("/v1/api/product/knowledge/objects/generate")
    assert gen.status_code == 200
    body = gen.json()
    assert body["schema"] == KNOWLEDGE_OBJECT_VERSION
    assert body["count"] == 9

    listed = client.get("/v1/api/product/knowledge/objects")
    assert listed.status_code == 200
    assert listed.json()["count"] == 9

    oid = body["objects"][0]["object_id"]
    one = client.get(f"/v1/api/product/knowledge/objects/{oid}")
    assert one.status_code == 200

    cov = client.get("/v1/api/product/knowledge/coverage")
    assert cov.status_code == 200
    assert cov.json()["coverage"]["object_count"] == 9

    missing = client.get("/v1/api/product/knowledge/objects/kobj.nope")
    assert missing.status_code == 404


def test_v1_knowledge_routes_disabled_by_flag(tmp_path: Path, monkeypatch) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    monkeypatch.setenv("VENRUK_PRODUCT_KNOWLEDGE", "false")
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("z = 3\n")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.post("/v1/api/product/knowledge/objects/generate")
    assert resp.status_code == 404
