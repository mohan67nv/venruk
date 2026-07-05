"""Integration API v1 — REST surface for fleet, findings, policy (Phase 2C)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from venruk.platform.health import liveness_payload, readiness_payload
from venruk.platform.http_middleware import install_observability_middleware, metrics_response
from venruk.governance.ci_policy import CIPolicyEngine as PolicyEngine
from venruk.trust.identity import IdentityContext, Permission, RBACContext
from venruk.trust.jwt_auth import JWTAuthError, JWTConfig, auth_mode, verify_token


class PolicyEvaluateRequest(BaseModel):
    project_root: str = "."


_rbac = RBACContext()


def _identity_from_headers(
    x_venruk_subject: str | None = Header(None, alias="X-Venruk-Subject"),
    x_venruk_roles: str | None = Header(None, alias="X-Venruk-Roles"),
    x_venruk_tenant: str | None = Header(None, alias="X-Venruk-Tenant"),
    authorization: str | None = Header(None, alias="Authorization"),
) -> IdentityContext:
    """Parse identity from JWT (production) or headers (dev/solo)."""
    if auth_mode() == "production":
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(401, "Bearer JWT required in production mode")
        token = authorization.removeprefix("Bearer ").strip()
        try:
            return verify_token(token, config=JWTConfig.from_env())
        except JWTAuthError as exc:
            raise HTTPException(401, str(exc)) from exc
    if not x_venruk_subject:
        return IdentityContext(subject_id="local-dev", roles=("admin",))
    roles = tuple(r.strip() for r in (x_venruk_roles or "viewer").split(",") if r.strip())
    return IdentityContext(
        subject_id=x_venruk_subject,
        tenant_id=x_venruk_tenant or "default",
        roles=roles,
    )


def require_permission(permission: Permission):
    def _dep(identity: IdentityContext = Depends(_identity_from_headers)) -> IdentityContext:
        if not _rbac.check(identity, permission):
            raise HTTPException(403, f"Missing permission: {permission.value}")
        return identity

    return _dep


def _store_for_project(project_root: Path, identity: IdentityContext):
    import os

    from venruk.store import StoreFactory

    if os.environ.get("VENRUK_ENTERPRISE_PROFILE") and identity.tenant_id not in ("", "default"):
        from venruk.store.tenant_router import TenantStoreRouter

        return TenantStoreRouter(project_root).resolve(identity.tenant_id, identity=identity)

    store = StoreFactory.resolve(project_root)
    if hasattr(store, "bind_identity"):
        store.bind_identity(identity)
    return store


class FleetScanRequest(BaseModel):
    org_id: str
    repo_roots: list[str]
    persist: bool = False
    scan_mode: str = "quick"
    parallel_workers: int | None = None


class FleetAnalyzeRequest(BaseModel):
    org_id: str
    repo_roots: list[str]
    scan_id: str | None = None
    persist: bool = False
    parallel_workers: int | None = None


def create_api_app() -> FastAPI:
    from venruk.api.middleware import install_api_rate_limit_middleware

    app = FastAPI(title="Venruk Intelligence API", version="1.1.0")
    install_observability_middleware(app)
    install_api_rate_limit_middleware(app)

    @app.get("/health")
    def health() -> dict[str, str]:
        return liveness_payload(service="venruk-api")

    @app.get("/health/live")
    def health_live() -> dict[str, str]:
        return liveness_payload(service="venruk-api")

    @app.get("/health/ready")
    def health_ready(project_root: str = ".") -> JSONResponse:
        status_code, body = readiness_payload(
            service="venruk-api",
            project_root=Path(project_root),
            require_database=False,
        )
        return JSONResponse(content=body, status_code=status_code)

    @app.get("/metrics")
    def prometheus_metrics():
        return metrics_response()

    @app.get("/fleet/health")
    def fleet_health(
        project_root: str = ".",
        _: IdentityContext = Depends(require_permission(Permission.FLEET_READ)),
    ) -> dict[str, Any]:
        from venruk.fleet.persistence import default_registry_path, load_fleet_registry

        path = default_registry_path(Path(project_root))
        if not path.exists():
            raise HTTPException(404, "Fleet registry not found")
        fabric = load_fleet_registry(path)
        summary = fabric.summary()
        stale = fabric.stale_repositories()
        return {
            "status": "ok",
            "repository_count": len(fabric.repositories()),
            "organization_id": getattr(
                fabric.organization_memory, "organization_id", "default"
            ),
            "summary": summary,
            "stale_count": len(stale),
            "stale_repositories": [
                {
                    "repo_id": d.repo_id,
                    "display_name": d.display_name or d.repo_id,
                    "last_scan": str(d.last_scan) if d.last_scan else None,
                }
                for d in stale
            ],
        }

    @app.get("/scans/latest")
    def latest_scan(
        project_root: str = ".",
        identity: IdentityContext = Depends(require_permission(Permission.SCAN_READ)),
    ) -> dict[str, Any]:
        from venruk.intelligence.context import IntelligenceContextProvider

        root = Path(project_root)
        store = _store_for_project(root, identity)
        load = IntelligenceContextProvider(store).load_latest()
        if not load.ok or load.context is None:
            raise HTTPException(404, load.message)
        r = load.context.scan_result
        return {
            "scan_id": r.scan_id,
            "project_name": r.project_name,
            "finding_count": len(r.findings),
            "critical": r.critical_count,
            "high": r.high_count,
        }

    @app.post("/policy/evaluate")
    def policy_evaluate(
        req: PolicyEvaluateRequest,
        identity: IdentityContext = Depends(require_permission(Permission.SCAN_READ)),
    ) -> dict[str, Any]:
        from venruk.intelligence.context import IntelligenceContextProvider

        root = Path(req.project_root)
        store = _store_for_project(root, identity)
        load = IntelligenceContextProvider(store).load_latest()
        if not load.ok or load.context is None:
            raise HTTPException(404, load.message)
        engine = PolicyEngine()
        evals = engine.evaluate_scan(load.context.scan_result)
        return {
            "verdicts": [
                {"verdict": e.verdict.value, "rule": e.rule_id, "message": e.message}
                for e in evals
            ]
        }

    @app.get("/compliance/report")
    def compliance_report(
        project_root: str = ".",
        identity: IdentityContext = Depends(require_permission(Permission.SCAN_READ)),
    ) -> dict[str, Any]:
        from venruk.compliance.standards import StandardsComplianceEngine
        from venruk.intelligence.context import IntelligenceContextProvider

        root = Path(project_root)
        store = _store_for_project(root, identity)
        load = IntelligenceContextProvider(store).load_latest()
        if not load.ok or load.context is None:
            raise HTTPException(404, load.message)
        engine = StandardsComplianceEngine()
        return engine.compliance_report(list(load.context.scan_result.findings))

    @app.post("/copilot/ask")
    def copilot_ask(
        query: str,
        project_root: str = ".",
        _: IdentityContext = Depends(require_permission(Permission.SCAN_READ)),
    ) -> dict[str, Any]:
        from venruk.copilot.integrations.api import ask_via_api

        return ask_via_api(query, project_root)

    @app.post("/jobs/workspace", status_code=202)
    def submit_workspace_job(
        project_root: str = ".",
        persist: bool = False,
        identity: IdentityContext = Depends(require_permission(Permission.SCAN_READ)),
    ) -> JSONResponse:
        from venruk.app.job_orchestrator import get_job_orchestrator

        record = get_job_orchestrator().submit_workspace_build(
            str(Path(project_root).resolve()),
            tenant_id=identity.tenant_id,
            persist=persist,
        )
        return JSONResponse(
            content=record.to_dict(),
            status_code=202,
            headers={"Location": f"/jobs/{record.job_id}"},  # venruk:ignore CC-HDR-004
        )

    @app.post("/jobs/fleet-scan", status_code=202)
    def submit_fleet_scan_job(
        body: FleetScanRequest,
        identity: IdentityContext = Depends(require_permission(Permission.FLEET_READ)),
    ) -> JSONResponse:
        from venruk.app.job_contracts import FleetScanJob
        from venruk.app.job_orchestrator import get_job_orchestrator

        record = get_job_orchestrator().submit_fleet_scan(
            FleetScanJob(
                org_id=body.org_id,
                tenant_id=identity.tenant_id,
                repo_roots=tuple(body.repo_roots),
                persist=body.persist,
                scan_mode=body.scan_mode,
                parallel_workers=body.parallel_workers,
            )
        )
        return JSONResponse(
            content=record.to_dict(),
            status_code=202,
            headers={"Location": f"/jobs/{record.job_id}"},  # venruk:ignore CC-HDR-004
        )

    @app.post("/jobs/fleet-analyze", status_code=202)
    def submit_fleet_analyze_job(
        body: FleetAnalyzeRequest,
        identity: IdentityContext = Depends(require_permission(Permission.FLEET_READ)),
    ) -> JSONResponse:
        from venruk.app.job_contracts import FleetAnalyzeJob
        from venruk.app.job_orchestrator import get_job_orchestrator

        record = get_job_orchestrator().submit_fleet_analyze(
            FleetAnalyzeJob(
                org_id=body.org_id,
                tenant_id=identity.tenant_id,
                repo_roots=tuple(body.repo_roots),
                scan_id=body.scan_id,
                persist=body.persist,
                parallel_workers=body.parallel_workers,
            )
        )
        return JSONResponse(
            content=record.to_dict(),
            status_code=202,
            headers={"Location": f"/jobs/{record.job_id}"},  # venruk:ignore CC-HDR-004
        )

    @app.get("/jobs/{job_id}")
    def get_job_status(
        job_id: str,
        identity: IdentityContext = Depends(require_permission(Permission.SCAN_READ)),
    ) -> dict[str, Any]:
        from venruk.app.job_orchestrator import get_job_orchestrator

        try:
            record = get_job_orchestrator().get(job_id, tenant_id=identity.tenant_id)
        except PermissionError as exc:
            raise HTTPException(403, str(exc)) from exc
        if record is None:
            raise HTTPException(404, f"Job not found: {job_id}")
        return record.to_dict()

    return app


app = create_api_app()
