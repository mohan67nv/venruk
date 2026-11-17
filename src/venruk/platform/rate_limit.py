"""FND3 — per-tenant, per-endpoint rate limiting (never per-IP)."""
from __future__ import annotations

import re
import time
from collections import defaultdict
from dataclasses import dataclass
from threading import Lock

RATE_LIMITS: dict[str, str] = {
    "GET /api/workspace/view/{kind}": "100/minute",
    "GET /v1/api/workspace/view/{kind}": "100/minute",
    "GET /api/workspace/report": "20/minute",
    "GET /api/workspace/events/scan": "10/minute",
    "GET /v1/api/workspace/events/patches": "10/minute",
    "POST /api/workspace/scan": "5/minute",
    "GET /api/workspace/search": "60/minute",
    "GET /v1/api/governance/*": "60/minute",
    "POST /v1/api/governance/*": "30/minute",
    "GET /v1/api/platform/*": "60/minute",
    "POST /v1/api/account/*": "30/minute",
    "GET /api/admin/*": "10/minute",
    "GET /api/v1/admin/*": "10/minute",
    # Intelligence API (MRP-11 / IF IS8)
    "GET /scans/latest": "120/minute",
    "POST /jobs/workspace": "10/minute",
    "POST /jobs/fleet-scan": "5/minute",
    "POST /copilot/ask": "30/minute",
    "GET /fleet/health": "60/minute",
    "POST /policy/evaluate": "30/minute",
}


@dataclass(frozen=True)
class ParsedRateLimit:
    max_requests: int
    window_seconds: int


@dataclass(frozen=True)
class RateLimitDecision:
    allowed: bool
    remaining: int
    reset_at: int
    limit: int


def parse_rate_limit(spec: str) -> ParsedRateLimit:
    match = re.fullmatch(r"(\d+)\s*/\s*(minute|second|hour)", spec.strip(), flags=re.IGNORECASE)
    if not match:
        raise ValueError(f"Invalid rate limit spec: {spec!r}")
    count = int(match.group(1))
    unit = match.group(2).lower()
    if unit == "minute":
        return ParsedRateLimit(max_requests=count, window_seconds=60)
    if unit == "second":
        return ParsedRateLimit(max_requests=count, window_seconds=1)
    return ParsedRateLimit(max_requests=count, window_seconds=3600)


def normalize_route(method: str, path: str) -> str:
    if path.startswith("/api/workspace/view/"):
        return f"{method} /api/workspace/view/{{kind}}"
    if path.startswith("/v1/api/workspace/view/"):
        return f"{method} /v1/api/workspace/view/{{kind}}"
    if path.startswith("/api/workspace/dashboard/"):
        return f"{method} /api/workspace/view/{{kind}}"
    if path.startswith("/api/workspace/search"):
        return f"{method} /api/workspace/search"
    if path.startswith("/v1/api/governance/"):
        return f"{method} /v1/api/governance/*"
    if path.startswith("/v1/api/platform/"):
        return f"{method} /v1/api/platform/*"
    if path.startswith("/v1/api/account/"):
        return f"{method} /v1/api/account/*"
    if path.startswith("/api/v1/admin/"):
        return f"{method} /api/v1/admin/*"
    if path.startswith("/api/admin/"):
        return f"{method} /api/admin/*"
    key = f"{method} {path}"
    return key


def match_rate_limit_spec(route_key: str) -> tuple[str, ParsedRateLimit] | None:
    if route_key in RATE_LIMITS:
        return route_key, parse_rate_limit(RATE_LIMITS[route_key])
    return None


class TenantRateLimiter:
    """In-memory sliding window limiter keyed by tenant + route template."""

    def __init__(self) -> None:
        self._events: dict[str, list[float]] = defaultdict(list)
        self._lock = Lock()

    def reset(self) -> None:
        with self._lock:
            self._events.clear()

    def check(self, tenant_id: str, route_key: str) -> RateLimitDecision | None:
        matched = match_rate_limit_spec(route_key)
        if matched is None:
            return None
        _, parsed = matched
        bucket_key = f"{tenant_id}:{route_key}"
        now = time.time()
        window_start = now - parsed.window_seconds
        with self._lock:
            timestamps = [ts for ts in self._events[bucket_key] if ts >= window_start]
            if len(timestamps) >= parsed.max_requests:
                reset_at = int(timestamps[0] + parsed.window_seconds)
                return RateLimitDecision(
                    allowed=False,
                    remaining=0,
                    reset_at=reset_at,
                    limit=parsed.max_requests,
                )
            timestamps.append(now)
            self._events[bucket_key] = timestamps
            remaining = max(0, parsed.max_requests - len(timestamps))
            reset_at = int(now + parsed.window_seconds)
            return RateLimitDecision(
                allowed=True,
                remaining=remaining,
                reset_at=reset_at,
                limit=parsed.max_requests,
            )


_DEFAULT_LIMITER = TenantRateLimiter()


def get_rate_limiter() -> TenantRateLimiter:
    return _DEFAULT_LIMITER
