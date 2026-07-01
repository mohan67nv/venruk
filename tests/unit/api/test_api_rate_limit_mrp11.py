"""MRP-11 / IF IS8 — intelligence API rate limiting."""
from __future__ import annotations

from fastapi.testclient import TestClient

from venruk.api.server import create_api_app
from venruk.platform import rate_limit as rate_limit_module


def test_api_rate_limit_returns_429(monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "solo")
    monkeypatch.setitem(rate_limit_module.RATE_LIMITS, "GET /scans/latest", "2/minute")

    client = TestClient(create_api_app())
    headers = {"X-Venruk-Subject": "dev", "X-Venruk-Tenant": "tenant-a", "X-Venruk-Roles": "admin"}

    client.get("/scans/latest", params={"project_root": "."}, headers=headers)
    client.get("/scans/latest", params={"project_root": "."}, headers=headers)
    response = client.get("/scans/latest", params={"project_root": "."}, headers=headers)

    assert response.status_code == 429
    assert "rate-limit-exceeded" in response.json().get("type", "")
