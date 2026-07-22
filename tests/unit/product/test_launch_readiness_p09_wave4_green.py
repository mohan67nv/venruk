"""P-09 Wave 4 — responsive spec + launch readiness BFF."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.platform.http_middleware import install_observability_middleware
from venruk.product.launch.responsive_spec import RESPONSIVE_BREAKPOINTS, assess_launch_readiness, responsive_spec_manifest


def test_responsive_spec_manifest() -> None:
    spec = responsive_spec_manifest()
    assert spec["schema"] == "responsive-spec/1.0"
    assert spec["mock_id"] == "M039"
    assert len(spec["breakpoints"]) == len(RESPONSIVE_BREAKPOINTS)
    widths = {bp["min_width_px"] for bp in spec["breakpoints"]}
    assert 768 in widths and 1280 in widths


def test_launch_readiness_assessment() -> None:
    result = assess_launch_readiness(day_one_ready=True, docs_ready=True, themes_ready=True)
    assert result["launch_ready"] is True
    assert result["checks_passed"] == result["checks_total"]


def test_launch_readiness_bff_route() -> None:
    app = FastAPI()
    install_observability_middleware(app)
    install_enterprise_layer(app, project_root=Path("."))
    from venruk.dashboard.v1_routes import register_v1_routes

    register_v1_routes(app)
    client = TestClient(app)
    response = client.get("/v1/api/launch/readiness")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["launch_ready"] is True

    responsive = client.get("/v1/api/launch/responsive")
    assert responsive.status_code == 200
    assert responsive.json()["spec"]["mock_id"] == "M039"
