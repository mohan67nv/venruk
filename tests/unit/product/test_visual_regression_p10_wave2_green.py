"""P-10 Wave 2 — visual regression baseline manifest and BFF."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.platform.http_middleware import install_observability_middleware
from venruk.product.launch.visual_regression import (
    EXPECTED_MOCK_COUNT,
    assess_visual_regression_gate,
    verify_visual_regression_baselines,
    visual_regression_manifest,
)


def test_visual_regression_manifest_mock_count() -> None:
    manifest = visual_regression_manifest(Path("."))
    assert manifest["schema"] == "visual-regression/1.0"
    assert manifest["mock_count"] == EXPECTED_MOCK_COUNT
    assert manifest["pixel_diff_engine"] == "stub"
    assert manifest["mocks"][0]["mock_id"] == "M001"


def test_visual_regression_baselines_green() -> None:
    verification = verify_visual_regression_baselines(Path("."))
    assert verification["registry_present"] is True
    assert verification["registry_valid"] is True
    assert verification["baselines_total"] == EXPECTED_MOCK_COUNT
    assert verification["all_baselines_present"] is True
    assert verification["missing_assets"] == []


def test_visual_regression_gate_assessment() -> None:
    result = assess_visual_regression_gate(Path("."))
    assert result["schema"] == "visual-regression-gate/1.0"
    assert result["baseline_gate_pass"] is True
    assert result["gate_ready"] is True
    assert result["pixel_diff_gate_pass"] is False


def test_launch_visual_regression_bff_route() -> None:
    app = FastAPI()
    install_observability_middleware(app)
    install_enterprise_layer(app, project_root=Path("."))
    from venruk.dashboard.v1_routes import register_v1_routes

    register_v1_routes(app)
    client = TestClient(app)
    response = client.get("/v1/api/launch/visual-regression")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["baseline_gate_pass"] is True
    assert payload["gate_ready"] is True

    manifest_response = client.get("/v1/api/launch/visual-regression/manifest")
    assert manifest_response.status_code == 200
    assert manifest_response.json()["manifest"]["mock_count"] == EXPECTED_MOCK_COUNT


def test_visual_regression_ci_gate_script() -> None:
    import subprocess

    result = subprocess.run(
        ["uv", "run", "python", "scripts/ci/check_visual_regression_gate.py"],
        cwd=Path("."),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "baseline gate OK" in result.stdout
