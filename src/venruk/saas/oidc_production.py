"""OIDC production profile guards — P-08 Wave 1."""
from __future__ import annotations

import os

from venruk.saas.oidc import OIDCVerificationError


def production_auth_mode_enabled() -> bool:
    return os.environ.get("VENRUK_AUTH_MODE", "").lower() == "production"


def require_jwks_verified(*, jwks: dict | object | None, jwks_verified: bool) -> None:
    """Reject unverified OIDC tokens when production auth mode is active."""
    if not production_auth_mode_enabled():
        return
    if jwks is not None or jwks_verified:
        return
    raise OIDCVerificationError("Production requires JWKS-verified OIDC tokens")


def production_oidc_profile() -> dict[str, str]:
    """Documented production OIDC expectations for ops + SSO checklist."""
    return {
        "schema": "oidc-production-profile/1.0",
        "algorithms": "RS256",
        "jwks_rotation": "kid-miss refresh via JwksProvider",
        "dev_jwt_allowed": "false",
        "saml": "post-ga",
    }
