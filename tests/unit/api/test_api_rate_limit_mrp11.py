"""MRP-11 / IF IS8 — intelligence API rate limiting."""
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from venruk.api.server import create_api_app
from venruk.platform import rate_limit as rate_limit_module
from venruk.platform.rate_limit import TenantRateLimiter, normalize_route


def test_api_rate_limiter_blocks_intelligence_route(monkeypatch) -> None:
    """Unit-level: intelligence API route keys enforce per-tenant caps."""
    monkeypatch.setitem(rate_limit_module.RATE_LIMITS, "GET /scans/latest", "2/minute")
    limiter = TenantRateLimiter()
    route = normalize_route("GET", "/scans/latest")
    assert route == "GET /scans/latest"

    for _ in range(2):
        decision = limiter.check("tenant-b", route)
        assert decision is not None and decision.allowed

    blocked = limiter.check("tenant-b", route)
    assert blocked is not None
    assert not blocked.allowed
    assert blocked.remaining == 0


def test_api_rate_limit_returns_429(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "solo")
    monkeypatch.setitem(rate_limit_module.RATE_LIMITS, "GET /scans/latest", "2/minute")

    from venruk.store._filesystem import FilesystemStore

    root = tmp_path / "repo"
    root.mkdir()
    FilesystemStore.init(root)

    client = TestClient(create_api_app())
    headers = {"X-Venruk-Subject": "dev", "X-Venruk-Tenant": "tenant-a", "X-Venruk-Roles": "admin"}
    params = {"project_root": str(root)}

    client.get("/scans/latest", params=params, headers=headers)
    client.get("/scans/latest", params=params, headers=headers)
    response = client.get("/scans/latest", params=params, headers=headers)

    assert response.status_code == 429
    assert "rate-limit-exceeded" in response.json().get("type", "")
