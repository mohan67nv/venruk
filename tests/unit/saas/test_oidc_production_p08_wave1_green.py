"""P-08 Wave 1 — OIDC production profile."""

from __future__ import annotations

import pytest

from venruk.saas.oidc import OIDCVerificationError, verify_oidc_token
from venruk.saas.oidc_production import (
    production_auth_mode_enabled,
    production_oidc_profile,
    require_jwks_verified,
)
from venruk.trust.sso_security_checklist import sso_security_report


def test_production_profile_documents_rs256_only() -> None:
    profile = production_oidc_profile()
    assert profile["schema"] == "oidc-production-profile/1.0"
    assert profile["algorithms"] == "RS256"
    assert profile["dev_jwt_allowed"] == "false"


def test_require_jwks_verified_blocks_unverified_in_production(monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "production")
    assert production_auth_mode_enabled()
    with pytest.raises(OIDCVerificationError, match="JWKS-verified"):
        require_jwks_verified(jwks=None, jwks_verified=False)


def test_verify_oidc_token_requires_jwks_in_production(monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "production")
    token = "header.payload.sig"
    with pytest.raises(OIDCVerificationError, match="JWKS-verified"):
        verify_oidc_token(
            token,
            expected_issuer="https://idp.test",
            expected_audience="venruk-api",
        )


def test_sso_security_checklist_still_passes() -> None:
    report = sso_security_report()
    assert report["all_pass"] is True
