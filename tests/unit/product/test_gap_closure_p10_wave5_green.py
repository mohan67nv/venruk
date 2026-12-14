"""P-10 Wave 5 — gap matrix closure and P0 debt register."""

from __future__ import annotations

import subprocess
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.platform.http_middleware import install_observability_middleware
from venruk.product.launch.gap_closure import (
    GAP_CLOSURE_CHECKS,
    assess_gap_debt_gate,
    gap_closure_manifest,
    verify_gap_matrix_closure,
    verify_p0_debt_register,
)


def test_gap_closure_manifest() -> None:
    manifest = gap_closure_manifest()
    assert manifest["schema"] == "gap-closure/1.0"
    assert manifest["check_count"] == len(GAP_CLOSURE_CHECKS)


def test_gap_matrix_closure_green() -> None:
    gap = verify_gap_matrix_closure(Path("."))
    assert gap["total"] == 21
    assert gap["all_pass"] is True


def test_p0_debt_register_zero_open() -> None:
    debt = verify_p0_debt_register(Path("."))
    assert debt["zero_p0_open"] is True
    assert debt["p0_open_count"] == 0
    assert debt["p0_resolved_count"] >= 6
    assert debt["p1_deferred_count"] >= 5
    assert debt["resolved_evidence_ok"] is True


def test_gap_debt_gate_assessment() -> None:
    result = assess_gap_debt_gate(Path("."))
    assert result["schema"] == "gap-debt-gate/1.0"
    assert result["gap_debt_gate_pass"] is True
    assert result["zero_p0_at_ga"] is True
    assert result["ga_declaration_ready"] is False


def test_launch_gap_debt_bff_route() -> None:
    app = FastAPI()
    install_observability_middleware(app)
    install_enterprise_layer(app, project_root=Path("."))
    from venruk.dashboard.v1_routes import register_v1_routes

    register_v1_routes(app)
    client = TestClient(app)
    response = client.get("/v1/api/launch/gap-closure")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["gap_debt_gate_pass"] is True
    assert payload["zero_p0_at_ga"] is True

    manifest_response = client.get("/v1/api/launch/gap-closure/manifest")
    assert manifest_response.status_code == 200
    assert manifest_response.json()["manifest"]["schema"] == "gap-closure/1.0"


def test_gap_debt_ci_gate_script() -> None:
    result = subprocess.run(
        ["uv", "run", "python", "scripts/ci/check_gap_debt_gate.py"],
        cwd=Path("."),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "Gap/debt gate OK" in result.stdout
