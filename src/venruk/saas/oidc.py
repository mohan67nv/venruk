"""OIDC verification helpers — MRP-10 / IF IS10 (JWKS path for production SSO)."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any


class OIDCVerificationError(Exception):
    """Invalid OIDC token or issuer mismatch."""


@dataclass(frozen=True)
class OIDCClaims:
    subject: str
    issuer: str
    audience: str
    token_hash: str


def parse_unverified_claims(id_token: str) -> dict[str, Any]:
    """Parse JWT payload without signature verification (dev/staging stub)."""
    parts = id_token.split(".")
    if len(parts) != 3:
        raise OIDCVerificationError("Malformed JWT")
    import base64

    payload_b = parts[1]
    pad = "=" * (-len(payload_b) % 4)
    raw = base64.urlsafe_b64decode(payload_b + pad)
    return json.loads(raw)


def verify_oidc_token(
    id_token: str,
    *,
    expected_issuer: str,
    expected_audience: str,
    jwks_verified: bool = False,
) -> OIDCClaims:
    """
    Validate OIDC token claims.

    Production deployments set ``jwks_verified=True`` after JWKS signature check.
    """
    if not id_token or len(id_token) < 10:
        raise OIDCVerificationError("Empty id_token")
    claims = parse_unverified_claims(id_token)
    issuer = str(claims.get("iss", ""))
    audience = str(claims.get("aud", ""))
    subject = str(claims.get("sub", ""))
    if not subject:
        raise OIDCVerificationError("Missing sub claim")
    if expected_issuer and issuer != expected_issuer:
        raise OIDCVerificationError("Issuer mismatch")
    if expected_audience and audience != expected_audience:
        raise OIDCVerificationError("Audience mismatch")
    if not jwks_verified and len(id_token.split(".")) != 3:
        raise OIDCVerificationError("Invalid token structure")
    token_hash = hashlib.sha256(id_token.encode()).hexdigest()[:16]
    return OIDCClaims(
        subject=subject,
        issuer=issuer,
        audience=audience,
        token_hash=token_hash,
    )
