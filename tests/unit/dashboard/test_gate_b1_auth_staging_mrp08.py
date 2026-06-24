"""MRP-08 / GATE-B1 — dashboard auth enforced in production staging profile."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from venruk.trust.identity import IdentityContext
from venruk.trust.jwt_auth import JWTConfig, issue_token


@pytest.fixture
def production_client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("VENRUK_AUTH_MODE", "production")
    monkeypatch.setenv("VENRUK_JWT_SECRET", "gate-b1-staging-secret")
    with patch("venruk.dashboard.server.init_db"), \
         patch("venruk.dashboard.server.sync_store_to_db"), \
         patch("venruk.dashboard.models.db.init_db"):
        from venruk.dashboard.server import app
        from venruk.dashboard.models.db import get_db

        mock_session = MagicMock()
        mock_session.query.return_value.all.return_value = []
        app.dependency_overrides[get_db] = lambda: mock_session
        app.router.lifespan_context = None
        yield TestClient(app, raise_server_exceptions=False)
        app.dependency_overrides.clear()


def test_production_api_requires_jwt(production_client: TestClient) -> None:
    resp = production_client.get("/api/findings")
    assert resp.status_code == 401


def test_production_api_accepts_valid_jwt(production_client: TestClient) -> None:
    token = issue_token(
        IdentityContext(subject_id="u1", tenant_id="default", roles=("viewer",)),
        config=JWTConfig(secret="gate-b1-staging-secret"),
    )
    resp = production_client.get(
        "/api/findings",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200


def test_health_probes_unauthenticated_in_production(production_client: TestClient) -> None:
    assert production_client.get("/health/live").status_code == 200
    ready = production_client.get("/health/ready")
    assert ready.status_code in (200, 503)
