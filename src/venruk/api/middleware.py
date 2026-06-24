"""Intelligence API middleware — MRP-11 / IF IS8 rate limits."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from starlette.responses import Response

from venruk.platform.problem_details import rate_limit_problem
from venruk.platform.rate_limit import TenantRateLimiter, get_rate_limiter, normalize_route


def _resolve_tenant(request: Request) -> str:
    tenant = request.headers.get("X-Venruk-Tenant") or "default"
    subject = request.headers.get("X-Venruk-Subject")
    if subject and tenant == "default":
        return f"subject:{subject}"
    return tenant


def install_api_rate_limit_middleware(
    app: FastAPI,
    *,
    rate_limiter: TenantRateLimiter | None = None,
) -> None:
    """Per-tenant rate limiting for intelligence API routes (IF IS8)."""
    limiter = rate_limiter or get_rate_limiter()

    @app.middleware("http")
    async def api_rate_limit_middleware(request: Request, call_next) -> Response:
        if request.url.path in ("/health", "/health/live", "/health/ready", "/metrics"):
            return await call_next(request)

        route_key = normalize_route(request.method, request.url.path)
        tenant_id = _resolve_tenant(request)
        decision = limiter.check(tenant_id, route_key)
        if decision is not None and not decision.allowed:
            retry_after = max(1, decision.reset_at - int(__import__("time").time()))
            problem = rate_limit_problem(
                limit=decision.limit,
                retry_after=retry_after,
                instance=str(request.url.path),
            )
            headers = {
                "Content-Type": "application/problem+json; charset=utf-8",
                "Retry-After": str(retry_after),
                "X-RateLimit-Remaining": "0",
                "X-RateLimit-Reset": str(decision.reset_at),
            }
            from fastapi.responses import JSONResponse

            return JSONResponse(problem.to_dict(), status_code=429, headers=headers)

        response = await call_next(request)
        if decision is not None and decision.allowed:
            response.headers["X-RateLimit-Remaining"] = str(decision.remaining)
            response.headers["X-RateLimit-Reset"] = str(decision.reset_at)
        return response
