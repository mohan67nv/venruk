"""P-10 Wave 1 — GA checklist manifest and BFF."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.platform.http_middleware import install_observability_middleware
from venruk.product.launch.ga_checklist import assess_ga_readiness, ga_checklist_manifest, verify_ga_checklist


def test_ga_checklist_manifest_sections() -> None:
    manifest = ga_checklist_manifest()
    assert manifest["schema"] == "ga-checklist/1.0"
    assert manifest["total_items"] >= 20
    assert "Product" in manifest["sections"]
    assert "Security" in manifest["sections"]
    assert "Packaging" in manifest["sections"]


def test_ga_checklist_automation_green() -> None:
    verification = verify_ga_checklist(Path("."))
    assert verification["automated_total"] > 0
    assert verification["automated_all_pass"] is True
    assert verification["ga_automation_ready"] is True
    assert verification["ga_declared"] is False
    assert verification["manual_signoff_total"] >= 4


def test_ga_readiness_assessment() -> None:
    result = assess_ga_readiness(Path("."))
    assert result["schema"] == "ga-readiness/1.0"
    assert result["automation_complete"] is True
    assert result["ready_for_ga_declaration"] is False


def test_launch_ga_checklist_bff_route() -> None:
    app = FastAPI()
    install_observability_middleware(app)
    install_enterprise_layer(app, project_root=Path("."))
    from venruk.dashboard.v1_routes import register_v1_routes

    register_v1_routes(app)
    client = TestClient(app)
    response = client.get("/v1/api/launch/ga-checklist")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["automation_complete"] is True
    assert payload["ready_for_ga_declaration"] is False

    manifest_response = client.get("/v1/api/launch/ga-checklist/manifest")
    assert manifest_response.status_code == 200
    assert manifest_response.json()["manifest"]["schema"] == "ga-checklist/1.0"
