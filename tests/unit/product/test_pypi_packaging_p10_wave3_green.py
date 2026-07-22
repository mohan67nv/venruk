"""P-10 Wave 3 — PyPI GA packaging proof and stranger install manifest."""

from __future__ import annotations

import subprocess
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.platform.http_middleware import install_observability_middleware
from venruk.product.launch.pypi_packaging import (
    GA_CLASSIFIER,
    GA_VERSION,
    assess_pypi_packaging_gate,
    stranger_install_manifest,
    verify_packaging_proof,
    verify_stranger_install_evidence,
)


def test_stranger_install_manifest() -> None:
    manifest = stranger_install_manifest()
    assert manifest["schema"] == "stranger-install/1.0"
    assert len(manifest["steps"]) >= 6
    assert manifest["manual_signoff_steps"] >= 2


def test_packaging_proof_artifacts_green() -> None:
    proof = verify_packaging_proof(Path("."))
    assert proof["total"] == 10
    assert proof["all_pass"] is True


def test_stranger_install_evidence_green() -> None:
    stranger = verify_stranger_install_evidence(Path("."))
    assert stranger["automated_all_pass"] is True
    assert stranger["manual_signoff_total"] >= 2


def test_pypi_packaging_gate_pre_ga_honest() -> None:
    result = assess_pypi_packaging_gate(Path("."))
    assert result["schema"] == "pypi-packaging-gate/1.0"
    assert result["packaging_proof_gate_pass"] is True
    assert result["pypi_ga_ready"] is False
    state = result["packaging_state"]
    assert state["target_classifier"] == GA_CLASSIFIER
    assert state["target_version"] == GA_VERSION
    assert state["classifier_ga_ready"] is False
    assert state["version_ga_ready"] is False
    assert state["still_alpha"] is True


def test_launch_pypi_packaging_bff_route() -> None:
    app = FastAPI()
    install_observability_middleware(app)
    install_enterprise_layer(app, project_root=Path("."))
    from venruk.dashboard.v1_routes import register_v1_routes

    register_v1_routes(app)
    client = TestClient(app)
    response = client.get("/v1/api/launch/pypi-packaging")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["packaging_proof_gate_pass"] is True
    assert payload["pypi_ga_ready"] is False

    manifest_response = client.get("/v1/api/launch/pypi-packaging/manifest")
    assert manifest_response.status_code == 200
    assert manifest_response.json()["manifest"]["schema"] == "stranger-install/1.0"


def test_pypi_packaging_ci_gate_script() -> None:
    result = subprocess.run(
        ["uv", "run", "python", "scripts/ci/check_pypi_packaging_gate.py"],
        cwd=Path("."),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "packaging proof gate OK" in result.stdout
