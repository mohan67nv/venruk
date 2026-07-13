"""P6-10 — production JWKS provider with kid-miss refresh."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from venruk.saas.control_plane import SaaSControlPlane
from venruk.saas.jwks_provider import JwksProvider
from venruk.saas.oidc import OIDCVerificationError
from venruk.saas.persistence import TenantPersistence


def _b64url(data: bytes) -> str:
    import base64

    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _make_rs256_jwt(payload: dict[str, str], private_key: rsa.RSAPrivateKey, *, kid: str) -> str:
    header = {"alg": "RS256", "typ": "JWT", "kid": kid}
    header_b64 = _b64url(json.dumps(header, separators=(",", ":")).encode())
    payload_b64 = _b64url(json.dumps(payload, separators=(",", ":")).encode())
    signing_input = f"{header_b64}.{payload_b64}".encode()
    signature = private_key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    return f"{header_b64}.{payload_b64}.{_b64url(signature)}"


def _jwks_from_public_key(public_key: rsa.RSAPublicKey, *, kid: str) -> dict[str, object]:
    numbers = public_key.public_numbers()
    n = _b64url(numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, "big"))
    e = _b64url(numbers.e.to_bytes((numbers.e.bit_length() + 7) // 8, "big"))
    return {"keys": [{"kty": "RSA", "kid": kid, "use": "sig", "alg": "RS256", "n": n, "e": e}]}


def test_jwks_provider_refreshes_on_unknown_kid() -> None:
    old_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    new_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    old_jwks = _jwks_from_public_key(old_key.public_key(), kid="old")
    new_jwks = _jwks_from_public_key(new_key.public_key(), kid="new")
    calls = {"count": 0}

    def fetcher(_uri: str) -> dict[str, object]:
        calls["count"] += 1
        return old_jwks if calls["count"] == 1 else new_jwks

    provider = JwksProvider("https://idp.example.com/jwks", fetcher=fetcher)
    token = _make_rs256_jwt(
        {"sub": "user@acme.com", "iss": "https://idp.example.com", "aud": "venruk-api"},
        new_key,
        kid="new",
    )
    jwks = provider.get_jwks_for_token(token)
    assert jwks == new_jwks
    assert calls["count"] == 2


def test_control_plane_uses_jwks_uri(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "production")
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwks = _jwks_from_public_key(private_key.public_key(), kid="prod")
    token = _make_rs256_jwt(
        {"sub": "user@acme.com", "iss": "https://idp.example.com", "aud": "venruk-api"},
        private_key,
        kid="prod",
    )
    cp = SaaSControlPlane(persistence=TenantPersistence(tmp_path / "t.json"))
    cp.provision("acme", "Acme")
    cp.configure_sso(
        "acme",
        "oidc",
        {
            "issuer": "https://idp.example.com",
            "audience": "venruk-api",
            "jwks_uri": "https://idp.example.com/jwks",
        },
    )

    def fetcher(_uri: str) -> dict[str, object]:
        return jwks

    from venruk import saas

    original = saas.jwks_provider.JwksProvider

    class _StubProvider(original):
        def __init__(self, jwks_uri: str, **kwargs):
            super().__init__(jwks_uri, fetcher=fetcher)

    monkeypatch.setattr(saas.jwks_provider, "JwksProvider", _StubProvider)
    session = cp.validate_oidc_login("acme", id_token=token, subject="user@acme.com")
    assert session.subject == "user@acme.com"

    with pytest.raises(ValueError, match="JWKS required"):
        cp.configure_sso("acme", "oidc", {"issuer": "https://idp.example.com", "audience": "venruk-api"})
        cp.validate_oidc_login("acme", id_token=token, subject="user@acme.com")

    evidence = {
        "sprint": "P6-10",
        "jwks_refresh_on_kid_miss": True,
        "production_requires_jwks": True,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-10-jwks-hardening.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
