"""MRP-06 / IF IS6 — health probes and Prometheus metrics."""
from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from venruk.api.server import create_api_app
from venruk.platform.health import check_database_ready, check_store_ready, liveness_payload


def test_liveness_payload() -> None:
    body = liveness_payload(service="test")
    assert body["status"] == "ok"
    assert body["probe"] == "live"


def test_api_health_live_and_metrics(monkeypatch, tmp_path) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_DB_URL", raising=False)
    monkeypatch.delenv("VENRUK_STORE_BACKEND", raising=False)
    monkeypatch.chdir(tmp_path)
    app = create_api_app()
    client = TestClient(app)

    live = client.get("/health/live")
    assert live.status_code == 200
    assert live.json()["probe"] == "live"

    ready = client.get("/health/ready")
    assert ready.status_code == 200
    body = ready.json()
    assert body["probe"] == "ready"
    assert body["store"] in ("ok", "uninitialized")

    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    assert "http_requests_total" in metrics.text

    client.get("/health/live")
    metrics_after = client.get("/metrics")
    assert "http_requests_total" in metrics_after.text


def test_request_id_header() -> None:
    client = TestClient(create_api_app())
    response = client.get("/health/live")
    assert response.headers.get("X-Request-ID")


def test_database_ready_without_url(monkeypatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_DB_URL", raising=False)
    ok, info = check_database_ready()
    assert ok is True
    assert info["database"] == "not_configured"


def test_store_ready_without_initialized_store(tmp_path) -> None:
    ok, info = check_store_ready(project_root=tmp_path)
    assert ok is True
    assert info["store"] == "uninitialized"
    assert info["backend"] == "filesystem"


def test_readiness_fails_when_database_unreachable(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql://invalid:5432/venruk")
    monkeypatch.delenv("SUPABASE_DB_URL", raising=False)
    from venruk.platform.health import readiness_payload

    status_code, body = readiness_payload(service="test-api", require_database=True)
    assert status_code == 503
    assert body["database"] == "unavailable"


def test_dashboard_health_live_and_ready(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("VENRUK_PROJECT_ROOT", str(tmp_path))
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_DB_URL", raising=False)
    with patch("venruk.dashboard.server.init_db"), patch("venruk.dashboard.server.sync_store_to_db"):
        from venruk.dashboard.server import app

        app.router.lifespan_context = None
        client = TestClient(app, raise_server_exceptions=False)
        live = client.get("/health/live")
        assert live.status_code == 200
        assert live.json()["probe"] == "live"
        ready = client.get("/health/ready")
        assert ready.status_code == 200
        assert ready.json()["probe"] == "ready"
