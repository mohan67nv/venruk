"""EKPP Phase K7 gate — extended packs, coverage dashboard, routes."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.product.knowledge import (
    ONBOARDING_STEPS,
    get_knowledge_service,
    reset_knowledge_service,
)

if TYPE_CHECKING:
    pass


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_knowledge_service()
    yield
    reset_knowledge_service()


def _fixture_workspace(tmp_path: Path):
    root = tmp_path / "proj"
    root.mkdir()
    (root / "service.py").write_text("def run():\n    return True\n")
    from venruk.dashboard.routes.workspace_routes import build_workspace_route_services

    ws = build_workspace_route_services(root).workspace_service.build(
        root, persist=False, notify_runtime=False
    )
    return root, ws


def test_onboarding_pack_runs_all_steps(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    result = service.onboard(ws)

    assert result.pack_kind == "onboarding"
    assert result.steps_completed == ONBOARDING_STEPS
    assert "passport" in result.artifact_ids
    assert "blueprint" in result.artifact_ids
    assert "report" in result.artifact_ids
    assert len(result.manifest_ids) == 3
    assert service.get_passport(ws, refresh=False) is not None
    assert service.get_blueprint(result.artifact_ids["blueprint"]) is not None
    assert service.get_report(result.artifact_ids["report"]) is not None


def test_due_diligence_pack_gated_when_flag_disabled(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_KNOWLEDGE_DUE_DILIGENCE", "false")
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    with pytest.raises(ValueError, match="due_diligence is disabled"):
        service.due_diligence(ws)


def test_due_diligence_pack_when_flag_enabled(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_PRODUCT_KNOWLEDGE_DUE_DILIGENCE", "true")
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    result = service.due_diligence(ws)

    assert result.pack_kind == "due_diligence"
    assert "due_diligence_report" in result.steps_completed
    assert "compliance_package" in result.steps_completed
    assert result.compliance_path
    assert (root / result.compliance_path).exists()
    assert len(result.manifest_ids) == 1


def test_compliance_package_writes_evidence(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    result = service.compliance_package(ws)

    assert result.pack_kind == "compliance"
    assert result.compliance_path
    path = root / result.compliance_path
    assert path.exists()
    assert path.suffix == ".json"
    events = service.repository.events_path.read_text()
    assert "knowledge.compliance.packaged" in events


def test_coverage_dashboard_enhanced_metrics(tmp_path: Path) -> None:
    root, ws = _fixture_workspace(tmp_path)
    service = get_knowledge_service(project_root=root)
    service.generate_objects(ws, record_session=False)
    service.generate_blueprint(ws, "architecture", ensure_objects=False)
    service.generate_report(ws, "cto", ensure_objects=False)
    service.get_passport(ws)

    metrics = service.coverage_dashboard()
    assert "object_coverage_pct" in metrics
    assert "blueprint_count" in metrics
    assert "report_kinds" in metrics
    assert "passport_count" in metrics
    assert "publication_count" in metrics
    assert "program_ready" in metrics
    assert "freshness_target_pct" in metrics
    assert metrics["freshness_target_pct"] == 95.0
    assert metrics["object_count"] == 9
    assert "cto" in metrics["report_kinds"]


def test_v1_onboard_route(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root, _ = _fixture_workspace(tmp_path)
    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    resp = client.post("/v1/api/product/knowledge/onboard")
    assert resp.status_code == 200
    body = resp.json()
    assert body["schema"] == "knowledge-pack/1.0"
    assert body["pack"]["pack_kind"] == "onboarding"


def test_v1_due_diligence_route_gated(tmp_path: Path, monkeypatch) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    monkeypatch.setenv("VENRUK_PRODUCT_KNOWLEDGE_DUE_DILIGENCE", "false")
    root, _ = _fixture_workspace(tmp_path)
    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    resp = client.post("/v1/api/product/knowledge/due-diligence")
    assert resp.status_code == 400


def test_v1_compliance_route(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root, _ = _fixture_workspace(tmp_path)
    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    resp = client.post("/v1/api/product/knowledge/compliance")
    assert resp.status_code == 200
    body = resp.json()
    assert body["pack"]["pack_kind"] == "compliance"
    assert body["pack"]["compliance_path"]
