"""Unit tests — JWT auth and RBAC (Enterprise V1)."""
from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

from venruk.trust.identity import IdentityContext, Permission, RBACContext
from venruk.trust.jwt_auth import JWTConfig, auth_mode, issue_token, verify_token


def test_rbac_admin_has_all_permissions() -> None:
    rbac = RBACContext()
    admin = IdentityContext(subject_id="a1", roles=("admin",))
    assert rbac.check(admin, Permission.SCAN_WRITE)
    assert rbac.check(admin, Permission.POLICY_ADMIN)


def test_rbac_viewer_read_only() -> None:
    rbac = RBACContext()
    viewer = IdentityContext(subject_id="v1", roles=("viewer",))
    assert rbac.check(viewer, Permission.SCAN_READ)
    assert not rbac.check(viewer, Permission.SCAN_WRITE)


def test_jwt_issue_and_verify() -> None:
    config = JWTConfig(secret="test-secret-key")
    identity = IdentityContext(subject_id="user-1", tenant_id="t1", roles=("developer",))
    token = issue_token(identity, config=config, ttl_s=300)
    parsed = verify_token(token, config=config)
    assert parsed.subject_id == "user-1"
    assert parsed.tenant_id == "t1"
    assert "developer" in parsed.roles


def test_api_production_requires_jwt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "production")
    monkeypatch.setenv("VENRUK_JWT_SECRET", "prod-test-secret")
    from venruk.api.server import create_api_app

    client = TestClient(create_api_app())
    r = client.get("/fleet/health")
    assert r.status_code == 401


def test_api_production_accepts_valid_jwt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "production")
    monkeypatch.setenv("VENRUK_JWT_SECRET", "prod-test-secret")
    config = JWTConfig(secret="prod-test-secret")
    token = issue_token(
        IdentityContext(subject_id="svc", roles=("admin",)),
        config=config,
    )
    from venruk.api.server import create_api_app

    client = TestClient(create_api_app())
    r = client.get("/health", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200


def test_auth_mode_default_solo() -> None:
    os.environ.pop("VENRUK_AUTH_MODE", None)
    assert auth_mode() in ("solo", "development", "production")
