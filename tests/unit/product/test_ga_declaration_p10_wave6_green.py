"""P-10 Wave 6 — aggregate GA declaration gate and sprint exit."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.platform.http_middleware import install_observability_middleware
from venruk.product.launch.ga_declaration import assess_ga_declaration_gate, ga_declaration_manifest


def test_ga_declaration_manifest() -> None:
    manifest = ga_declaration_manifest()
    assert manifest["schema"] == "ga-declaration/1.0"
    assert len(manifest["automation_gates"]) == 6


def test_ga_declaration_all_automation_gates_green() -> None:
    result = assess_ga_declaration_gate(Path("."))
    assert result["schema"] == "ga-declaration-gate/1.0"
    assert result["gates_passed"] == result["gates_total"] == 6
    assert result["all_automation_gates_pass"] is True
    assert result["p10_sprint_complete"] is True
    assert result["zero_p0_open"] is True


def test_ga_declaration_honest_public_ga() -> None:
    result = assess_ga_declaration_gate(Path("."))
    assert result["ga_automation_ready"] is True
    assert result["pypi_ga_ready"] is False
    assert result["ga_publicly_declared"] is False
    assert len(result["remaining_blockers"]) >= 5


def test_launch_ga_declaration_bff_route() -> None:
    app = FastAPI()
    install_observability_middleware(app)
    install_enterprise_layer(app, project_root=Path("."))
    from venruk.dashboard.v1_routes import register_v1_routes

    register_v1_routes(app)
    client = TestClient(app)
    response = client.get("/v1/api/launch/ga-declaration")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["p10_sprint_complete"] is True
    assert payload["ga_publicly_declared"] is False

    manifest_response = client.get("/v1/api/launch/ga-declaration/manifest")
    assert manifest_response.status_code == 200
    assert manifest_response.json()["manifest"]["sprint"] == "P-10"
