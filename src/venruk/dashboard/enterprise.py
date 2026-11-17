"""FND3 — enterprise middleware for dashboard API (auth, rate limits, audit)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.responses import Response

from venruk.core.config import load_config
from venruk.platform.problem_details import (
    forbidden_problem,
    problem_from_http_exception,
    rate_limit_problem,
    unauthorized_problem,
)
from venruk.platform.rate_limit import TenantRateLimiter, get_rate_limiter, normalize_route
from venruk.trust.audit import read_audit_events, workspace_audit_emitter
from venruk.trust.identity import IdentityContext
from venruk.trust.jwt_auth import JWTAuthError, JWTConfig, auth_mode, verify_token
from venruk.trust.purge import purge_scan
from venruk.trust.scopes import Scope, has_scope


def resolve_identity(
    *,
    authorization: str | None,
    x_venruk_subject: str | None,
    x_venruk_roles: str | None,
    x_venruk_tenant: str | None,
) -> IdentityContext:
    mode = auth_mode()
    if mode == "production":
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Bearer JWT required in production mode")
        token = authorization.removeprefix("Bearer ").strip()
        try:
            return verify_token(token, config=JWTConfig.from_env())
        except JWTAuthError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
    if x_venruk_subject:
        roles = tuple(r.strip() for r in (x_venruk_roles or "admin").split(",") if r.strip())
        return IdentityContext(
            subject_id=x_venruk_subject,
            tenant_id=x_venruk_tenant or "default",
            roles=roles,
        )
    return IdentityContext(subject_id="local-dev", tenant_id="default", roles=("admin",))


def require_scope(scope: Scope):
    def _dep(
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_venruk_subject: str | None = Header(default=None, alias="X-Venruk-Subject"),
        x_venruk_roles: str | None = Header(default=None, alias="X-Venruk-Roles"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> IdentityContext:
        identity = resolve_identity(
            authorization=authorization,
            x_venruk_subject=x_venruk_subject,
            x_venruk_roles=x_venruk_roles,
            x_venruk_tenant=x_venruk_tenant,
        )
        if not has_scope(identity, scope):
            raise HTTPException(status_code=403, detail=f"Missing scope: {scope.value}")
        return identity

    return _dep


def _problem_response(problem) -> JSONResponse:
    headers: dict[str, str] = {"Content-Type": "application/problem+json; charset=utf-8"}
    if problem.retry_after is not None:
        headers["Retry-After"] = str(problem.retry_after)
    return JSONResponse(problem.to_dict(), status_code=problem.status, headers=headers)


def _api_path(path: str) -> bool:
    return path.startswith("/api/") or path.startswith("/v1/api/")


def install_enterprise_layer(
    app: FastAPI,
    *,
    project_root: Path,
    rate_limiter: TenantRateLimiter | None = None,
) -> None:
    limiter = rate_limiter or get_rate_limiter()

    @app.exception_handler(HTTPException)
    async def http_exception_to_problem(request: Request, exc: HTTPException) -> Response:
        path = request.url.path
        if _api_path(path):
            if exc.status_code == 429:
                retry_after = int(exc.headers.get("Retry-After", "60")) if exc.headers else 60
                problem = rate_limit_problem(
                    limit=100,
                    retry_after=retry_after,
                    instance=path,
                )
                return _problem_response(problem)
            problem = problem_from_http_exception(
                request_path=path,
                status_code=exc.status_code,
                detail=exc.detail,
            )
            return _problem_response(problem)
        return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)

    @app.middleware("http")
    async def enterprise_middleware(request: Request, call_next):
        if not _api_path(request.url.path):
            return await call_next(request)

        try:
            identity = resolve_identity(
                authorization=request.headers.get("authorization"),
                x_venruk_subject=request.headers.get("x-venruk-subject"),
                x_venruk_roles=request.headers.get("x-venruk-roles"),
                x_venruk_tenant=request.headers.get("x-venruk-tenant"),
            )
        except HTTPException as exc:
            if exc.status_code == 401:
                return _problem_response(
                    unauthorized_problem(detail=str(exc.detail), instance=str(request.url.path))
                )
            raise
        route_key = normalize_route(request.method, request.url.path)
        decision = limiter.check(identity.tenant_id, route_key)
        if decision is not None and not decision.allowed:
            retry_after = max(1, decision.reset_at - int(__import__("time").time()))
            problem = rate_limit_problem(
                limit=decision.limit,
                retry_after=retry_after,
                instance=str(request.url.path),
            )
            response = _problem_response(problem)
            response.headers["X-RateLimit-Remaining"] = "0"
            response.headers["X-RateLimit-Reset"] = str(decision.reset_at)
            return response

        resource_tenant = _resource_tenant(project_root)
        if auth_mode() == "production" and identity.tenant_id != resource_tenant:
            emitter = workspace_audit_emitter(project_root)
            emitter.tenant_access_denied(
                actor=identity.subject_id,
                tenant_id=identity.tenant_id,
                resource_tenant_id=resource_tenant,
                path=request.url.path,
                ip_address=request.client.host if request.client else None,
            )
            return _problem_response(
                forbidden_problem(
                    detail="Cross-tenant access denied",
                    instance=str(request.url.path),
                )
            )

        response = await call_next(request)
        if decision is not None:
            response.headers["X-RateLimit-Remaining"] = str(decision.remaining)
            response.headers["X-RateLimit-Reset"] = str(decision.reset_at)

        if request.url.path.startswith("/api/workspace/"):
            _audit_workspace_request(
                request=request,
                identity=identity,
                project_root=project_root,
                status_code=response.status_code,
            )
        return response


def _resource_tenant(project_root: Path) -> str:
    try:
        return load_config(project_root).deployment.organization_id or "default"
    except Exception:
        return "default"


def _audit_workspace_request(
    *,
    request: Request,
    identity: IdentityContext,
    project_root: Path,
    status_code: int,
) -> None:
    if status_code >= 400:
        return
    path = request.url.path
    view_kind: str | None = None
    export_format: str | None = None
    event_type = "workspace.view.accessed"
    if "/api/workspace/view/" in path:
        view_kind = path.rsplit("/", 1)[-1]
    elif path.endswith("/report"):
        export_format = (
            request.query_params.get("profile")
            or request.headers.get("x-venruk-profile")
            or "developer"
        )
        event_type = "scan_report.exported"
    repo_id = project_root.name
    try:
        from venruk.contracts.snapshot import SnapshotStore

        snapshot = SnapshotStore(project_root).load_latest()
        if snapshot is not None:
            repo_id = snapshot.repo_id or repo_id
    except Exception:
        pass
    emitter = workspace_audit_emitter(project_root)
    emitter.workspace_accessed(
        actor=identity.subject_id,
        tenant_id=identity.tenant_id,
        repo_id=repo_id,
        view_kind=view_kind,
        export_format=export_format,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        event_type=event_type,  # type: ignore[arg-type]
    )


def register_admin_routes(app: FastAPI, *, project_root: Path) -> None:
    @app.get("/api/v1/admin/audit-log")
    def admin_audit_log(
        limit: int = 100,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_ADMIN)),
    ) -> dict[str, Any]:
        log_path = project_root / ".venruk" / "store" / "workspace_access_audit.jsonl"
        events = read_audit_events(log_path, tenant_id=identity.tenant_id, limit=limit)
        return {"status": "ok", "events": events, "count": len(events)}

    @app.get("/api/v1/admin/gdpr/export")
    def gdpr_export(
        identity: IdentityContext = Depends(require_scope(Scope.ORG_ADMIN)),
    ) -> dict[str, Any]:
        from venruk.store import StoreFactory

        store = StoreFactory.resolve(project_root)
        scans = [
            entry.to_dict() if hasattr(entry, "to_dict") else str(entry)
            for entry in store.list_scans()
        ]
        audit_path = project_root / ".venruk" / "store" / "workspace_access_audit.jsonl"
        return {
            "status": "ok",
            "tenant_id": identity.tenant_id,
            "project_root": str(project_root),
            "scans": scans,
            "audit_events": read_audit_events(audit_path, tenant_id=identity.tenant_id, limit=500),
        }

    @app.post("/api/v1/admin/gdpr/purge")
    def gdpr_purge(
        scan_id: str,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_ADMIN)),
    ) -> dict[str, Any]:
        from venruk.store import StoreFactory

        store = StoreFactory.resolve(project_root)
        deleted = purge_scan(
            store,
            scan_id,
            actor=identity.subject_id,
            tenant_id=identity.tenant_id,
            project_root=project_root,
        )
        return {"status": "ok", "deleted": deleted, "scan_id": scan_id}

    from venruk.saas.sso_routes import register_sso_routes

    register_sso_routes(app, require_scope=require_scope)


def register_sso_admin_routes(app: FastAPI, *, project_root: Path) -> None:
    """Backward-compatible alias — SSO routes registered in register_admin_routes."""
    register_admin_routes(app, project_root=project_root)
