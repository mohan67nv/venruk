"""OIDC verification helpers — MRP-10 / IF IS10, MRP-12 / P4-S1 JWKS production SSO."""
from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Protocol

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey


class OIDCVerificationError(Exception):
    """Invalid OIDC token or issuer mismatch."""


@dataclass(frozen=True)
class OIDCClaims:
    subject: str
    issuer: str
    audience: str
    token_hash: str


class KmsSigningKeyProvider(Protocol):
    """Production KMS interface — swap XOR dev encryption at IS12."""

    def public_key_pem(self, key_id: str) -> bytes: ...


def parse_unverified_claims(id_token: str) -> dict[str, Any]:
    """Parse JWT payload without signature verification (dev/staging stub)."""
    parts = id_token.split(".")
    if len(parts) != 3:
        raise OIDCVerificationError("Malformed JWT")
    payload_b = parts[1]
    pad = "=" * (-len(payload_b) % 4)
    raw = base64.urlsafe_b64decode(payload_b + pad)
    return json.loads(raw)


def _b64url_decode(segment: str) -> bytes:
    pad = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + pad)


def rsa_public_key_from_jwk(jwk: dict[str, Any]) -> RSAPublicKey:
    """Build RSA public key from a JWKS entry (RS256)."""
    if jwk.get("kty") != "RSA":
        raise OIDCVerificationError(f"Unsupported JWK kty: {jwk.get('kty')}")
    n_raw = _b64url_decode(str(jwk["n"]))
    e_raw = _b64url_decode(str(jwk["e"]))
    n = int.from_bytes(n_raw, "big")
    e = int.from_bytes(e_raw, "big")
    return rsa.RSAPublicNumbers(e, n).public_key()


def verify_jwt_rs256_signature(id_token: str, public_key: RSAPublicKey) -> dict[str, Any]:
    """Verify RS256 JWT signature and return payload claims."""
    parts = id_token.split(".")
    if len(parts) != 3:
        raise OIDCVerificationError("Malformed JWT")
    header_b64, payload_b64, sig_b64 = parts
    signing_input = f"{header_b64}.{payload_b64}".encode()
    signature = _b64url_decode(sig_b64)
    try:
        public_key.verify(signature, signing_input, padding.PKCS1v15(), hashes.SHA256())
    except Exception as exc:
        raise OIDCVerificationError("Invalid JWT signature") from exc
    payload = json.loads(_b64url_decode(payload_b64))
    if not isinstance(payload, dict):
        raise OIDCVerificationError("Invalid JWT payload")
    return payload


def select_jwk_for_token(id_token: str, jwks: dict[str, Any]) -> dict[str, Any]:
    """Pick JWK by ``kid`` header or first RS256 key."""
    parts = id_token.split(".")
    if len(parts) != 3:
        raise OIDCVerificationError("Malformed JWT")
    header = json.loads(_b64url_decode(parts[0]))
    kid = header.get("kid")
    keys = jwks.get("keys") or []
    if not keys:
        raise OIDCVerificationError("Empty JWKS")
    if kid:
        for key in keys:
            if key.get("kid") == kid:
                return key
    for key in keys:
        if key.get("kty") == "RSA":
            return key
    raise OIDCVerificationError("No matching JWK")


def verify_oidc_token_with_jwks(
    id_token: str,
    jwks: dict[str, Any],
    *,
    expected_issuer: str,
    expected_audience: str,
) -> OIDCClaims:
    """Production path — JWKS signature verification + claim checks."""
    jwk = select_jwk_for_token(id_token, jwks)
    public_key = rsa_public_key_from_jwk(jwk)
    claims = verify_jwt_rs256_signature(id_token, public_key)
    return _claims_from_payload(claims, id_token, expected_issuer, expected_audience, jwks_verified=True)


def _claims_from_payload(
    claims: dict[str, Any],
    id_token: str,
    expected_issuer: str,
    expected_audience: str,
    *,
    jwks_verified: bool,
) -> OIDCClaims:
    issuer = str(claims.get("iss", ""))
    aud = claims.get("aud", "")
    audience = aud if isinstance(aud, str) else str(aud[0]) if isinstance(aud, list) and aud else ""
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


def verify_oidc_token(
    id_token: str,
    *,
    expected_issuer: str,
    expected_audience: str,
    jwks_verified: bool = False,
    jwks: dict[str, Any] | None = None,
) -> OIDCClaims:
    """
    Validate OIDC token claims.

    Production deployments pass ``jwks`` or set ``jwks_verified=True`` after JWKS check.
    """
    if jwks is not None:
        return verify_oidc_token_with_jwks(
            id_token,
            jwks,
            expected_issuer=expected_issuer,
            expected_audience=expected_audience,
        )
    from venruk.saas.oidc_production import require_jwks_verified

    require_jwks_verified(jwks=jwks, jwks_verified=jwks_verified)
    if not id_token or len(id_token) < 10:
        raise OIDCVerificationError("Empty id_token")
    claims = parse_unverified_claims(id_token)
    return _claims_from_payload(
        claims,
        id_token,
        expected_issuer,
        expected_audience,
        jwks_verified=jwks_verified,
    )
