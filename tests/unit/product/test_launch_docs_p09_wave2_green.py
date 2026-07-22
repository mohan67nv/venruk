"""P-09 Wave 2 — launch docs manifest + BFF."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.platform.http_middleware import install_observability_middleware
from venruk.product.launch.docs_index import LAUNCH_DOCS, launch_docs_manifest, verify_launch_docs


def test_launch_docs_manifest_schema() -> None:
    manifest = launch_docs_manifest()
    assert manifest["schema"] == "launch-docs/1.0"
    assert len(manifest["docs"]) == len(LAUNCH_DOCS)


def test_launch_docs_verification_green() -> None:
    result = verify_launch_docs(Path("."))
    assert result["schema"] == "launch-docs-verification/1.0"
    assert result["all_docs_present"] is True
    assert result["coverage_ratio"] == 1.0


def test_launch_docs_bff_route() -> None:
    app = FastAPI()
    install_observability_middleware(app)
    install_enterprise_layer(app, project_root=Path("."))
    from venruk.dashboard.v1_routes import register_v1_routes

    register_v1_routes(app)
    client = TestClient(app)
    response = client.get("/v1/api/launch/docs")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["docs_ready"] is True
