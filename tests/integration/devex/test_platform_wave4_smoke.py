"""P-06 Wave 4 — platform ops BFF + face smoke (H-17, H-18)."""

from __future__ import annotations

from fastapi.testclient import TestClient

_TEAM_HEADERS = {
    "X-Venruk-Subject": "owner@org-a",
    "X-Venruk-Tenant": "org-a",
    "X-Venruk-Tier": "team",
}


def _dashboard_client() -> TestClient:
    from venruk.dashboard.server import app

    return TestClient(app)


def test_wave4_platform_ops_routes_respond() -> None:
    client = _dashboard_client()
    health = client.get("/v1/api/platform/ops/health", headers=_TEAM_HEADERS)
    assert health.status_code == 200
    payload = health.json()
    assert payload.get("status") == "ok"
    assert "health" in payload
    assert "worker" in payload

    status = client.get("/v1/api/platform/worker/status", headers=_TEAM_HEADERS)
    assert status.status_code == 200
    assert status.json().get("status") == "ok"

    dlq = client.get("/v1/api/platform/worker/dlq", headers=_TEAM_HEADERS)
    assert dlq.status_code == 200
    body = dlq.json()
    assert body.get("status") == "ok"
    assert isinstance(body.get("dead_letters"), list)


def test_wave4_platform_view_route_serves_projection() -> None:
    client = _dashboard_client()
    response = client.get("/v1/api/workspace/view/platform", headers=_TEAM_HEADERS)
    assert response.status_code == 200
    payload = response.json()
    assert payload.get("status") == "ok"
    assert payload.get("view", {}).get("kind") == "platform"


def test_wave4_correlation_headers_on_v1_route() -> None:
    client = _dashboard_client()
    response = client.get(
        "/v1/api/platform/worker/status",
        headers={**_TEAM_HEADERS, "X-Correlation-ID": "wave4-smoke-corr"},
    )
    assert response.status_code == 200
    assert response.headers.get("X-Correlation-ID") == "wave4-smoke-corr"
    assert response.headers.get("X-Request-ID")
