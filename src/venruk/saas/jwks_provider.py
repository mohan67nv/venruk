"""P6-10 — production JWKS fetch, cache, and kid-miss refresh."""
from __future__ import annotations

import json
import time
import urllib.request
from collections.abc import Callable
from threading import Lock
from typing import Any

from venruk.saas.oidc import OIDCVerificationError, select_jwk_for_token


def _token_kid_in_jwks(id_token: str, jwks: dict[str, Any]) -> bool:
    parts = id_token.split(".")
    if len(parts) != 3:
        return False
    import base64
    import json

    header = json.loads(base64.urlsafe_b64decode(parts[0] + "=" * (-len(parts[0]) % 4)))
    kid = header.get("kid")
    if not kid:
        return True
    keys = jwks.get("keys") or []
    return any(key.get("kid") == kid for key in keys)


class JwksProvider:
    """Fetch JWKS from ``jwks_uri`` with TTL cache and refresh on unknown ``kid``."""

    def __init__(
        self,
        jwks_uri: str,
        *,
        ttl_seconds: int = 3600,
        fetcher: Callable[[str], dict[str, Any]] | None = None,
    ) -> None:
        self._uri = jwks_uri
        self._ttl_seconds = ttl_seconds
        self._fetcher = fetcher or self._default_fetch
        self._cache: dict[str, Any] | None = None
        self._fetched_at: float = 0.0
        self._lock = Lock()

    @staticmethod
    def _default_fetch(uri: str) -> dict[str, Any]:
        with urllib.request.urlopen(uri, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict):
            raise OIDCVerificationError("Invalid JWKS payload")
        return payload

    def get_jwks(self, *, force_refresh: bool = False) -> dict[str, Any]:
        now = time.time()
        with self._lock:
            if (
                not force_refresh
                and self._cache is not None
                and (now - self._fetched_at) < self._ttl_seconds
            ):
                return self._cache
        payload = self._fetcher(self._uri)
        with self._lock:
            self._cache = payload
            self._fetched_at = time.time()
            return payload

    def get_jwks_for_token(self, id_token: str) -> dict[str, Any]:
        jwks = self.get_jwks()
        if not _token_kid_in_jwks(id_token, jwks):
            jwks = self.get_jwks(force_refresh=True)
        select_jwk_for_token(id_token, jwks)
        return jwks
