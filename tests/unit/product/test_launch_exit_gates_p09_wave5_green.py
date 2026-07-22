"""P-09 Wave 5 — GA checklist + PR/PV exit gates."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.platform.http_middleware import install_observability_middleware
from venruk.product.launch.executive_artifacts import executive_artifact_trigger
from venruk.product.launch.exit_gates import assess_exit_gates


def test_executive_artifact_trigger_threshold() -> None:
    below = executive_artifact_trigger(grade_score=70.0)
    assert below["triggered"] is False
    assert below["artifacts"] == []

    above = executive_artifact_trigger(grade_score=82.0)
    assert above["triggered"] is True
    assert "repository_passport" in above["artifacts"]
    assert above["publish_hook"] == "reports/publish"


def test_exit_gates_assessment_green() -> None:
    result = assess_exit_gates(Path("."))
    assert result["schema"] == "launch-exit-gates/1.0"
    assert result["g23_closed"] is True
    assert result["pv04_demo_ready"] is True
    assert result["ga_p09_ready"] is True
    assert result["p09_signoff_ready"] is True


def test_launch_exit_gates_bff_route() -> None:
    app = FastAPI()
    install_observability_middleware(app)
    install_enterprise_layer(app, project_root=Path("."))
    from venruk.dashboard.v1_routes import register_v1_routes

    register_v1_routes(app)
    client = TestClient(app)
    response = client.get("/v1/api/launch/exit-gates")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["p09_signoff_ready"] is True
