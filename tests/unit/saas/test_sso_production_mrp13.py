"""MRP-13 / P4-S2 — SSO production enforcement and logout."""
from __future__ import annotations

import base64
import json

import pytest

from venruk.app.deployment_profile import DeploymentProfile
from venruk.saas.control_plane import SaaSControlPlane
from venruk.saas.persistence import TenantPersistence
from venruk.trust.sso_policy import (
    SSOEnforcementError,
    assert_sso_configured,
    profile_requires_sso,
    sso_enforcement_enabled,
)


def _fake_jwt(*, sub: str, iss: str, aud: str) -> str:
    def _b64(payload: dict[str, str]) -> str:
        raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
        return raw.rstrip("=")

    return f"{_b64({'alg': 'none'})}.{_b64({'sub': sub, 'iss': iss, 'aud': aud})}.sig"


def test_organization_profile_requires_sso() -> None:
    assert profile_requires_sso(DeploymentProfile.ORGANIZATION)
    assert profile_requires_sso("enterprise")
    assert not profile_requires_sso(DeploymentProfile.SOLO)


def test_assert_sso_configured_blocks_unconfigured_org(monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_SSO_ENFORCE", "1")
    assert sso_enforcement_enabled()
    with pytest.raises(SSOEnforcementError):
        assert_sso_configured(tenant_sso_configured=False, profile="organization")


def test_logout_sso_removes_session(tmp_path) -> None:
    cp = SaaSControlPlane(persistence=TenantPersistence(tmp_path / "t.json"))
    cp.provision("acme", "Acme")
    cp.configure_sso("acme", "oidc", {"issuer": "https://idp.test", "audience": "venruk-api"})
    token = _fake_jwt(sub="user@acme.com", iss="https://idp.test", aud="venruk-api")
    cp.validate_oidc_login("acme", id_token=token, subject="user@acme.com")
    assert cp.get_sso_session("user@acme.com") is not None
    assert cp.logout_sso("user@acme.com") is True
    assert cp.get_sso_session("user@acme.com") is None

    cp2 = SaaSControlPlane(persistence=TenantPersistence(tmp_path / "t.json"))
    assert cp2.get_sso_session("user@acme.com") is None


def test_assert_sso_ready_after_configure(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_SSO_ENFORCE", "1")
    cp = SaaSControlPlane(persistence=TenantPersistence(tmp_path / "t.json"))
    cp.provision("acme", "Acme")
    with pytest.raises(SSOEnforcementError):
        cp.assert_sso_ready_for_profile("organization", tenant_id="acme")
    cp.configure_sso("acme", "oidc", {"issuer": "https://idp.test", "audience": "venruk-api"})
    cp.assert_sso_ready_for_profile("organization", tenant_id="acme")
