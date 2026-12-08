"""P-10 Wave 4 — release playbook and PV-05 local/cloud sign-off."""

from __future__ import annotations

import subprocess
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.platform.http_middleware import install_observability_middleware
from venruk.product.launch.release_playbook import (
    RELEASE_PLAYBOOK_PHASES,
    assess_pv05_local_cloud_unity,
    assess_release_playbook_gate,
    release_playbook_manifest,
    verify_release_playbook_evidence,
)


def test_release_playbook_manifest_phases() -> None:
    manifest = release_playbook_manifest()
    assert manifest["schema"] == "release-playbook/1.0"
    assert len(manifest["phases"]) == len(RELEASE_PLAYBOOK_PHASES)
    assert manifest["manual_signoffs"]


def test_release_playbook_evidence_green() -> None:
    evidence = verify_release_playbook_evidence(Path("."))
    assert evidence["total"] == 12
    assert evidence["all_pass"] is True


def test_pv05_local_cloud_unity_green() -> None:
    pv05 = assess_pv05_local_cloud_unity(Path("."))
    assert pv05["total"] == 8
    assert pv05["pv05_signoff_ready"] is True


def test_release_playbook_gate_pre_ga_honest() -> None:
    result = assess_release_playbook_gate(Path("."))
    assert result["schema"] == "release-playbook-gate/1.0"
    assert result["release_playbook_gate_pass"] is True
    assert result["ga_release_ready"] is False
    assert result["manual_signoffs_remaining"] >= 4


def test_launch_release_playbook_bff_route() -> None:
    app = FastAPI()
    install_observability_middleware(app)
    install_enterprise_layer(app, project_root=Path("."))
    from venruk.dashboard.v1_routes import register_v1_routes

    register_v1_routes(app)
    client = TestClient(app)
    response = client.get("/v1/api/launch/release-playbook")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["release_playbook_gate_pass"] is True
    assert payload["pv05_local_cloud"]["pv05_signoff_ready"] is True

    manifest_response = client.get("/v1/api/launch/release-playbook/manifest")
    assert manifest_response.status_code == 200
    assert manifest_response.json()["manifest"]["schema"] == "release-playbook/1.0"


def test_release_playbook_ci_gate_script() -> None:
    result = subprocess.run(
        ["uv", "run", "python", "scripts/ci/check_release_playbook_gate.py"],
        cwd=Path("."),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "Release playbook gate OK" in result.stdout
