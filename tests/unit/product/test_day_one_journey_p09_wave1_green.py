"""P-09 Wave 1 — Day-One journey manifest + BFF."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.platform.http_middleware import install_observability_middleware
from venruk.product.launch.day_one_journey import (
    DAY_ONE_STEPS,
    DAY_ONE_SUCCESS_CRITERIA,
    day_one_manifest,
    verify_day_one_evidence,
)


def test_day_one_manifest_schema() -> None:
    manifest = day_one_manifest()
    assert manifest["schema"] == "day-one-journey/1.0"
    assert len(manifest["steps"]) == len(DAY_ONE_STEPS)
    assert manifest["success_criteria"] == DAY_ONE_SUCCESS_CRITERIA


def test_day_one_evidence_verification_green() -> None:
    root = Path(".")
    result = verify_day_one_evidence(root)
    assert result["schema"] == "day-one-verification/1.0"
    assert result["all_evidence_present"] is True
    assert result["coverage_ratio"] == 1.0


def test_day_one_bff_route() -> None:
    app = FastAPI()
    install_observability_middleware(app)
    install_enterprise_layer(app, project_root=Path("."))
    from venruk.dashboard.v1_routes import register_v1_routes

    register_v1_routes(app)
    client = TestClient(app)
    response = client.get("/v1/api/launch/day-one")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["ready_for_journey_demo"] is True
    assert payload["manifest"]["schema"] == "day-one-journey/1.0"
