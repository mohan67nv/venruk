"""P-08 Wave 2 — settings admin BFF routes."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.platform.http_middleware import install_observability_middleware


def _client(root: Path | None = None) -> TestClient:
    app = FastAPI()
    install_observability_middleware(app)
    install_enterprise_layer(app, project_root=root or Path("."))
    from venruk.dashboard.v1_routes import register_v1_routes

    register_v1_routes(app)
    return TestClient(app)


def test_settings_admin_routes_respond_for_business_tier() -> None:
    client = _client()
    headers = {"X-Venruk-Tier": "business", "X-Venruk-Tenant": "acme"}
    licensing = client.get("/v1/api/enterprise/licensing", headers=headers)
    assert licensing.status_code == 200
    assert licensing.json()["billing_tier"] == "business"

    scopes = client.get("/v1/api/trust/scopes", headers=headers)
    assert scopes.status_code == 200
    assert "admin" in scopes.json()["roles"]

    audit = client.get("/v1/api/trust/audit", headers=headers)
    assert audit.status_code == 200
    assert "events" in audit.json()

    catalog = client.get("/v1/api/integrations/catalog", headers=headers)
    assert catalog.status_code == 200
    assert any(item["id"] == "github-app" for item in catalog.json()["integrations"])

    webhooks = client.get("/v1/api/integrations/webhooks", headers=headers)
    assert webhooks.status_code == 200

    api_keys = client.get("/v1/api/trust/api-keys", headers=headers)
    assert api_keys.status_code == 200

    sso = client.get("/v1/api/auth/sso/config", headers=headers)
    assert sso.status_code == 200
    assert sso.json()["protocol"] == "oidc"


def test_settings_admin_blocks_free_tier() -> None:
    client = _client()
    response = client.get(
        "/v1/api/enterprise/licensing",
        headers={"X-Venruk-Tier": "free"},
    )
    assert response.status_code == 403


def test_audit_export_json_and_csv() -> None:
    client = _client()
    headers = {"X-Venruk-Tier": "enterprise", "X-Venruk-Tenant": "acme"}
    json_export = client.get("/v1/api/trust/audit/export?format=json", headers=headers)
    assert json_export.status_code == 200
    assert json_export.headers["content-type"].startswith("application/json")

    csv_export = client.get("/v1/api/trust/audit/export?format=csv", headers=headers)
    assert csv_export.status_code == 200
    assert csv_export.headers["content-type"].startswith("text/csv")
