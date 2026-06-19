"""Shared HTTP client with retry and rate-limit handling (Wave D).

Provides HttpPublisherClient — a synchronous retry-aware HTTP client used
by workflow publishers (GitHub, GitLab, Bitbucket, Azure DevOps) and
integration connectors (Sourcegraph).

Rate limiting: uses `time.sleep` for backoff between retries and enforces
`_min_interval_s` between consecutive requests. This is a sync/blocking
client by design; callers that need async should use httpx.AsyncClient
directly or request an async variant in a follow-up.

For correct rate-limiting across multiple ``publish()`` calls, a single
``HttpPublisherClient`` instance should be reused rather than creating
a new client per call. The ``WorkflowPublishRegistry`` should cache
one instance per publisher type.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any

import httpx


@dataclass
class HttpResponse:
    ok: bool
    status_code: int
    body: Any = None
    error: str | None = None


@dataclass
class HttpPublisherClient:
    """Retry-aware HTTP client for workflow publishers."""

    max_retries: int = 3
    base_backoff_s: float = 0.5
    timeout_s: float = 30.0
    _last_request_at: float = field(default=0.0, init=False)
    _min_interval_s: float = 0.1

    def _rate_limit(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < self._min_interval_s:
            time.sleep(self._min_interval_s - elapsed)
        self._last_request_at = time.monotonic()

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        json_body: dict[str, Any] | None = None,
    ) -> HttpResponse:
        hdrs = headers or {}
        last_error: str | None = None
        for attempt in range(self.max_retries):
            self._rate_limit()
            try:
                with httpx.Client(timeout=self.timeout_s) as client:
                    resp = client.request(method, url, headers=hdrs, json=json_body)
                if resp.status_code == 429:
                    retry_after = float(resp.headers.get("Retry-After", self.base_backoff_s * (2 ** attempt)))
                    time.sleep(retry_after)
                    continue
                if resp.status_code >= 500 and attempt < self.max_retries - 1:
                    time.sleep(self.base_backoff_s * (2 ** attempt))
                    continue
                try:
                    body = resp.json()
                except json.JSONDecodeError:
                    body = resp.text
                return HttpResponse(
                    ok=200 <= resp.status_code < 300,
                    status_code=resp.status_code,
                    body=body,
                    error=None if resp.is_success else str(body)[:500],
                )
            except Exception as exc:
                last_error = str(exc)
                if attempt < self.max_retries - 1:
                    time.sleep(self.base_backoff_s * (2 ** attempt))
        return HttpResponse(ok=False, status_code=0, error=last_error or "request failed")


# Semantic alias for non-publish integrations (Sourcegraph, etc.)
ExternalApiClient = HttpPublisherClient
