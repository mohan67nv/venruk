"""MRP-10 / IF IS10 — SaaS persistence and tenant routing."""
from __future__ import annotations

import base64
import json

import pytest

from venruk.saas.control_plane import SaaSControlPlane
from venruk.saas.persistence import TenantPersistence
from venruk.store.tenant_router import TenantStoreRouter
from venruk.trust.identity import IdentityContext


def _fake_jwt(*, sub: str, iss: str, aud: str) -> str:
    def _b64(payload: dict[str, str]) -> str:
        raw = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode()
        return raw.rstrip("=")

    return f"{_b64({'alg': 'none'})}.{_b64({'sub': sub, 'iss': iss, 'aud': aud})}.sig"


def test_tenant_persistence_survives_restart(tmp_path) -> None:
    path = tmp_path / "tenants.json"
    cp1 = SaaSControlPlane(persistence=TenantPersistence(path))
    cp1.provision("acme", "Acme Corp")
    cp1.configure_sso(
        "acme",
        "oidc",
        {"issuer": "https://idp.example.com", "audience": "venruk-api", "client_id": "venruk"},
    )
    token = _fake_jwt(sub="user@acme.com", iss="https://idp.example.com", aud="venruk-api")
    cp1.validate_oidc_login("acme", id_token=token, subject="user@acme.com")

    cp2 = SaaSControlPlane(persistence=TenantPersistence(path))
    assert cp2.get("acme") is not None
    assert cp2.get_sso_session("user@acme.com") is not None


def test_oidc_rejects_invalid_token(tmp_path) -> None:
    cp = SaaSControlPlane(persistence=TenantPersistence(tmp_path / "t.json"))
    cp.provision("acme", "Acme")
    cp.configure_sso("acme", "oidc", {"issuer": "https://idp.example.com", "audience": "venruk-api"})
    with pytest.raises(ValueError):
        cp.validate_oidc_login("acme", id_token="bad", subject="user@acme.com")


def test_tenant_store_router_creates_isolated_paths(tmp_path) -> None:
    router = TenantStoreRouter(tmp_path / "saas-root")
    store = router.resolve("acme-corp", identity=IdentityContext(subject_id="u1", tenant_id="acme-corp"))
    assert store is not None
    assert (tmp_path / "saas-root" / "tenants" / "acme-corp").exists()
