"""P-06 Wave 4 — RFC 9457, correlation ID, v1 rate limits (H-13, H-15)."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.platform.http_middleware import install_observability_middleware
from venruk.platform.rate_limit import TenantRateLimiter, normalize_route


def test_correlation_id_header_round_trip() -> None:
    app = FastAPI()
    install_observability_middleware(app)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    client = TestClient(app)
    response = client.get("/health", headers={"X-Correlation-ID": "corr-wave4-1"})
    assert response.status_code == 200
    assert response.headers["X-Correlation-ID"] == "corr-wave4-1"
    assert "X-Request-ID" in response.headers


def test_v1_route_normalizes_for_rate_limit() -> None:
    key = normalize_route("GET", "/v1/api/workspace/view/platform")
    assert key == "GET /v1/api/workspace/view/{kind}"


def test_v1_forbidden_returns_problem_json(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    app = FastAPI()
    install_enterprise_layer(app, project_root=root, rate_limiter=TenantRateLimiter())

    @app.get("/v1/api/example")
    def example() -> None:
        raise HTTPException(status_code=403, detail="tier blocked")

    client = TestClient(app)
    response = client.get(
        "/v1/api/example",
        headers={
            "X-Venruk-Subject": "dev@local",
            "X-Venruk-Tenant": "tenant-a",
        },
    )
    assert response.status_code == 403
    assert response.headers["content-type"].startswith("application/problem+json")
    payload = response.json()
    assert payload["status"] == 403
    assert payload["type"].endswith("/forbidden")
    assert payload["instance"] == "/v1/api/example"


def test_v1_rate_limit_returns_problem_json(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    limiter = TenantRateLimiter()
    app = FastAPI()
    install_enterprise_layer(app, project_root=root, rate_limiter=limiter)

    @app.get("/v1/api/platform/ops/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    client = TestClient(app)
    headers = {
        "X-Venruk-Subject": "dev@local",
        "X-Venruk-Tenant": "tenant-rate",
    }
    route = normalize_route("GET", "/v1/api/platform/ops/health")
    for _ in range(60):
        limiter.check("tenant-rate", route)
    response = client.get("/v1/api/platform/ops/health", headers=headers)
    assert response.status_code == 429
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["type"].endswith("/rate-limit-exceeded")
