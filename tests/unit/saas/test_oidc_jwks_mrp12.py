"""MRP-12 / P4-S1 — OIDC JWKS signature verification."""
from __future__ import annotations

import base64
import json

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from venruk.saas.control_plane import SaaSControlPlane
from venruk.saas.oidc import OIDCVerificationError, verify_oidc_token, verify_oidc_token_with_jwks
from venruk.saas.persistence import TenantPersistence


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _make_rs256_jwt(payload: dict[str, str], private_key: rsa.RSAPrivateKey, *, kid: str = "test-key") -> str:
    header = {"alg": "RS256", "typ": "JWT", "kid": kid}
    header_b64 = _b64url(json.dumps(header, separators=(",", ":")).encode())
    payload_b64 = _b64url(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{header_b64}.{payload_b64}".encode()
    signature = private_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    return f"{header_b64}.{payload_b64}.{_b64url(signature)}"


def _jwks_from_public_key(public_key: rsa.RSAPublicKey, *, kid: str = "test-key") -> dict[str, object]:
    numbers = public_key.public_numbers()
    n = _b64url(numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, "big"))
    e = _b64url(numbers.e.to_bytes((numbers.e.bit_length() + 7) // 8, "big"))
    return {"keys": [{"kty": "RSA", "kid": kid, "use": "sig", "alg": "RS256", "n": n, "e": e}]}


def test_verify_oidc_token_with_jwks_accepts_valid_signature() -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    jwks = _jwks_from_public_key(public_key)
    token = _make_rs256_jwt(
        {"sub": "user@acme.com", "iss": "https://idp.example.com", "aud": "venruk-api"},
        private_key,
    )
    claims = verify_oidc_token_with_jwks(
        token,
        jwks,
        expected_issuer="https://idp.example.com",
        expected_audience="venruk-api",
    )
    assert claims.subject == "user@acme.com"


def test_verify_oidc_token_rejects_tampered_signature() -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwks = _jwks_from_public_key(private_key.public_key())
    token = _make_rs256_jwt(
        {"sub": "user@acme.com", "iss": "https://idp.example.com", "aud": "venruk-api"},
        private_key,
    )
    bad = token[:-4] + "xxxx"
    with pytest.raises(OIDCVerificationError):
        verify_oidc_token_with_jwks(
            bad,
            jwks,
            expected_issuer="https://idp.example.com",
            expected_audience="venruk-api",
        )


def test_control_plane_oidc_login_with_jwks(tmp_path) -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwks = _jwks_from_public_key(private_key.public_key())
    token = _make_rs256_jwt(
        {"sub": "user@acme.com", "iss": "https://idp.example.com", "aud": "venruk-api"},
        private_key,
    )
    cp = SaaSControlPlane(persistence=TenantPersistence(tmp_path / "t.json"))
    cp.provision("acme", "Acme")
    cp.configure_sso(
        "acme",
        "oidc",
        {
            "issuer": "https://idp.example.com",
            "audience": "venruk-api",
            "jwks": jwks,
        },
    )
    session = cp.validate_oidc_login("acme", id_token=token, subject="user@acme.com")
    assert session.subject == "user@acme.com"
    assert session.provider == "oidc"


def test_verify_oidc_token_jwks_kwarg() -> None:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwks = _jwks_from_public_key(private_key.public_key())
    token = _make_rs256_jwt(
        {"sub": "u1", "iss": "https://idp.test", "aud": "venruk-api"},
        private_key,
    )
    claims = verify_oidc_token(
        token,
        expected_issuer="https://idp.test",
        expected_audience="venruk-api",
        jwks=jwks,
    )
    assert claims.subject == "u1"
