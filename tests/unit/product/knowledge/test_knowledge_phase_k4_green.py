"""EKPP Phase K4 gate — passport, PC-01 identity embed, timeline, routes."""
from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.product.identity.facade import get_identity_service, reset_identity_service
from venruk.product.knowledge import (
    ENGINEERING_PASSPORT_VERSION,
    EngineeringPassport,
    PassportService,
    get_knowledge_service,
    reset_knowledge_service,
)

if TYPE_CHECKING:
    pass


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_knowledge_service()
    reset_identity_service()
    yield
    reset_knowledge_service()
    reset_identity_service()


def _fixture_workspace(tmp_path: Path):
    root = tmp_path / "proj"
    root.mkdir()
    (root / "module.py").write_text("VALUE = 1\n")
    from venruk.dashboard.routes.workspace_routes import build_workspace_route_services

    ws = build_workspace_route_services(root).workspace_service.build(
        root, persist=False, notify_runtime=False
    )
    return root, ws


def test_passport_embeds_pc01_identity(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    identity = get_identity_service(project_root=root).derive(ws)
    service = get_knowledge_service(project_root=root)
    passport = service.get_passport(ws)

    assert passport.identity == identity.to_dict()
    assert passport.identity["version"] == "engineering-identity/1.0"
    assert passport.repo_id == ws.repo_id
    assert passport.source_snapshot_id == ws.snapshot_id


def test_passport_no_duplicate_identity_class() -> None:
    """Import law complement — passport module must not define EngineeringIdentity."""
    import ast
    from pathlib import Path

    path = Path(__file__).resolve().parents[4] / "src" / "venruk" / "product" / "knowledge" / "passport.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = [n.name for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]
    assert "EngineeringIdentity" not in names


def test_passport_includes_timeline_from_objects_and_execution(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    service.generate_objects(ws, record_session=False)

    outcomes = root / ".venruk" / "store" / "execution_outcomes.jsonl"
    outcomes.parent.mkdir(parents=True, exist_ok=True)
    outcomes.write_text(
        json.dumps(
            {
                "session_id": "exs.test123",
                "repository": ws.repo_id,
                "final_outcome": "improvement",
                "confidence_actual": 0.9,
            }
        )
        + "\n"
    )

    passport = service.get_passport(ws)
    sources = {e.get("source") for e in passport.timeline}
    assert "knowledge_object" in sources
    assert "program_12" in sources


def test_passport_version_increments_on_refresh(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    first = service.get_passport(ws)
    second = service.get_passport(ws, refresh=True)
    assert second.version == first.version + 1


def test_passport_assembler_uses_identity_dna(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    from venruk.app.core_coordinator import get_platform_core_coordinator

    intel = get_platform_core_coordinator().derive_intelligence(ws, project_root=root)
    objects = get_knowledge_service(project_root=root).generate_objects(ws, record_session=False)
    passport = PassportService(project_root=root).assemble(ws, intel, objects)
    assert passport.dna == passport.identity.get("engineering_dna", passport.dna)
    assert passport.health.get("grade")


def test_passport_updated_event(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    service.get_passport(ws)
    events = service.repository.events_path.read_text()
    assert "knowledge.passport.updated" in events


def test_v1_passport_route(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root, _ = _fixture_workspace(tmp_path)
    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    resp = client.get("/v1/api/product/knowledge/passport")
    assert resp.status_code == 200
    body = resp.json()
    assert body["schema"] == ENGINEERING_PASSPORT_VERSION
    assert body["passport"]["repo_id"]
    assert body["passport"]["identity"]["identity_level"]


def test_passport_roundtrip(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    pp = service.get_passport(ws)
    loaded = EngineeringPassport.from_dict(pp.to_dict())
    assert loaded.repo_id == pp.repo_id
    assert loaded.identity == pp.identity
