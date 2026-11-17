"""HTTP middleware — request IDs and Prometheus metrics (MRP-06 / IF IS6)."""
from __future__ import annotations

import time
import uuid
from collections import defaultdict
from threading import Lock
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import PlainTextResponse, Response


class _PrometheusRegistry:
    """Lightweight in-process Prometheus text exposition (no extra dependency)."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._request_total: dict[tuple[str, str, str], int] = defaultdict(int)
        self._request_errors: dict[tuple[str, str], int] = defaultdict(int)
        self._duration_sum: dict[tuple[str, str], float] = defaultdict(float)
        self._duration_count: dict[tuple[str, str], int] = defaultdict(int)
        self._pool_checked_out: int = 0

    def record_request(
        self,
        *,
        method: str,
        path: str,
        status_code: int,
        duration_s: float,
    ) -> None:
        status = str(status_code)
        key = (method, path, status)
        with self._lock:
            self._request_total[key] += 1
            dur_key = (method, path)
            self._duration_sum[dur_key] += duration_s
            self._duration_count[dur_key] += 1
            if status_code >= 500:
                self._request_errors[dur_key] += 1

    def set_pool_checked_out(self, count: int) -> None:
        with self._lock:
            self._pool_checked_out = count

    def render(self) -> str:
        lines: list[str] = []
        with self._lock:
            lines.append("# HELP http_requests_total Total HTTP requests")
            lines.append("# TYPE http_requests_total counter")
            for (method, path, status), count in sorted(self._request_total.items()):
                metric = (
                    f'http_requests_total{{method="{method}",path="{path}",'
                    f'status="{status}"}} {count}'
                )
                lines.append(metric)

            lines.append("# HELP http_request_duration_seconds HTTP request duration")
            lines.append("# TYPE http_request_duration_seconds summary")
            for (method, path), total in sorted(self._duration_sum.items()):
                count = self._duration_count[(method, path)]
                lines.append(
                    f'http_request_duration_seconds_sum{{method="{method}",path="{path}"}} '
                    f"{total:.6f}"
                )
                lines.append(
                    f'http_request_duration_seconds_count{{method="{method}",path="{path}"}} '
                    f"{count}"
                )

            lines.append("# HELP http_request_errors_total HTTP 5xx responses")
            lines.append("# TYPE http_request_errors_total counter")
            for (method, path), count in sorted(self._request_errors.items()):
                lines.append(
                    f'http_request_errors_total{{method="{method}",path="{path}"}} {count}'
                )

            lines.append("# HELP venruk_db_pool_checked_out DB pool connections checked out")
            lines.append("# TYPE venruk_db_pool_checked_out gauge")
            lines.append(f"venruk_db_pool_checked_out {self._pool_checked_out}")

        return "\n".join(lines) + "\n"


METRICS = _PrometheusRegistry()


def update_pool_metrics_from_engine() -> None:
    """Best-effort pool gauge from SQLAlchemy engine when available."""
    try:
        from venruk.dashboard.models import db as db_mod

        db_mod._ensure_engine()
        engine = db_mod._engine
        pool = getattr(engine, "pool", None)
        if pool is not None and hasattr(pool, "checkedout"):
            METRICS.set_pool_checked_out(int(pool.checkedout()))
    except Exception:
        pass


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Attach X-Request-ID and X-Correlation-ID to every request/response."""

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        correlation_id = (
            request.headers.get("X-Correlation-ID")
            or request.headers.get("X-Request-ID")
            or request_id
        )
        request.state.request_id = request_id
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Correlation-ID"] = correlation_id
        return response


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Record request counts and latency for /metrics exposition."""

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path == "/metrics":
            return await call_next(request)

        start = time.perf_counter()
        response = await call_next(request)
        elapsed = time.perf_counter() - start
        METRICS.record_request(
            method=request.method,
            path=request.url.path,
            status_code=response.status_code,
            duration_s=elapsed,
        )
        return response


def metrics_response() -> PlainTextResponse:
    update_pool_metrics_from_engine()
    return PlainTextResponse(METRICS.render(), media_type="text/plain; version=0.0.4")


def install_observability_middleware(app: Any) -> None:
    """Register request ID + Prometheus middleware on a FastAPI app."""
    app.add_middleware(PrometheusMiddleware)
    app.add_middleware(RequestIdMiddleware)
