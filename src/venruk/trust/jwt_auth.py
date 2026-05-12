"""Production JWT authentication for REST API (Enterprise V1)."""
from __future__ import annotations

import hmac
import json
import os
import time
from base64 import urlsafe_b64decode, urlsafe_b64encode
from dataclasses import dataclass
from hashlib import sha256
from typing import Any

from venruk.trust.identity import IdentityContext


class JWTAuthError(Exception):
    """Invalid or expired JWT."""


@dataclass(frozen=True)
class JWTConfig:
    secret: str
    issuer: str = "venruk"
    audience: str = "venruk-api"
    max_ttl_s: int = 86400

    @classmethod
    def from_env(cls) -> JWTConfig:
        secret = os.environ.get("VENRUK_JWT_SECRET", "")
        if not secret:
            raise JWTAuthError("VENRUK_JWT_SECRET not configured")
        return cls(
            secret=secret,
            issuer=os.environ.get("VENRUK_JWT_ISSUER", "venruk"),
            audience=os.environ.get("VENRUK_JWT_AUDIENCE", "venruk-api"),
            max_ttl_s=int(os.environ.get("VENRUK_JWT_MAX_TTL_S", "86400")),
        )


def _b64url(data: bytes) -> str:
    return urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    pad = "=" * (-len(data) % 4)
    return urlsafe_b64decode(data + pad)


def issue_token(
    identity: IdentityContext,
    *,
    config: JWTConfig,
    ttl_s: int = 3600,
) -> str:
    """Issue HS256 JWT for service-to-service or SSO bridge."""
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload: dict[str, Any] = {
        "sub": identity.subject_id,
        "tenant": identity.tenant_id,
        "roles": list(identity.roles),
        "iat": now,
        "exp": now + min(ttl_s, config.max_ttl_s),
        "iss": config.issuer,
        "aud": config.audience,
    }
    segments = [
        _b64url(json.dumps(header, separators=(",", ":")).encode()),
        _b64url(json.dumps(payload, separators=(",", ":")).encode()),
    ]
    signing_input = ".".join(segments).encode()
    sig = hmac.new(config.secret.encode(), signing_input, sha256).digest()
    segments.append(_b64url(sig))
    return ".".join(segments)


def verify_token(token: str, *, config: JWTConfig) -> IdentityContext:
    """Verify HS256 JWT and return identity context."""
    parts = token.split(".")
    if len(parts) != 3:
        raise JWTAuthError("Malformed JWT")
    header_b, payload_b, sig_b = parts
    signing_input = f"{header_b}.{payload_b}".encode()
    expected = hmac.new(config.secret.encode(), signing_input, sha256).digest()
    if not hmac.compare_digest(_b64url_decode(sig_b), expected):
        raise JWTAuthError("Invalid signature")
    payload = json.loads(_b64url_decode(payload_b))
    if payload.get("iss") != config.issuer:
        raise JWTAuthError("Invalid issuer")
    if payload.get("aud") != config.audience:
        raise JWTAuthError("Invalid audience")
    exp = int(payload.get("exp", 0))
    if exp < int(time.time()):
        raise JWTAuthError("Token expired")
    roles = tuple(payload.get("roles") or ["viewer"])
    return IdentityContext(
        subject_id=str(payload.get("sub", "unknown")),
        tenant_id=str(payload.get("tenant", "default")),
        roles=roles,
    )


def auth_mode() -> str:
    return os.environ.get("VENRUK_AUTH_MODE", "solo").lower()
