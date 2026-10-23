"""Dashboard server — Intelligence Store + fleet + EngineeringWorkspace (Wave B)."""
from __future__ import annotations

import os
import time
import hashlib
import json
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.responses import JSONResponse
from venruk.dashboard.face_static import NextExportStaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session
from starlette.requests import Request
from starlette.responses import Response

from venruk.app.face_service import FaceService
from venruk.app.workspace_service import WorkspaceService
from venruk.compliance.export import build_compliance_export, validate_compliance_export
from venruk.contracts.scan_report.v1 import ReportProfile
from venruk.core.config import load_config
from venruk.dashboard.copilot_panel import build_copilot_panel
from venruk.dashboard.enterprise import install_enterprise_layer, register_admin_routes
from venruk.dashboard.benchmark_routes import register_benchmark_routes
from venruk.dashboard.marketplace_routes import register_marketplace_routes
from venruk.dashboard.ops_routes import register_ops_routes
from venruk.dashboard.notify_routes import register_notification_routes
from venruk.dashboard.v1_routes import register_v1_routes
from venruk.dashboard.realtime import register_realtime_routes
from venruk.platform.health import liveness_payload, readiness_payload
from venruk.platform.http_middleware import install_observability_middleware, metrics_response
from venruk.platform.tier_gate import TenantConfig, Tier, TierFeatureGate
from venruk.dashboard.models.db import DBFinding, get_db, init_db
from venruk.dashboard.store_sync import sync_store_to_db
from venruk.platform.stale_data import compute_data_freshness
from venruk.projections.face_modes import list_face_modes
from venruk.platform.observability import (
    diff_latency,
    fleet_portfolio_latency,
    measure_slo,
    pr_delivery_latency,
    record_api_response,
    record_workspace_view_duration,
)
from venruk.reports.scan_report_renderer import generate_from_scan_report
from venruk.search import search_workspace
from venruk.store import StoreFactory
from venruk.trust.identity import IdentityContext
from venruk.trust.scopes import Scope, has_scope
from venruk.workspace import DashboardKind, list_dashboard_views, render_dashboard_view

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    init_db()
    try:
        from venruk.dashboard.models.db import SessionLocal

        db = SessionLocal()
        try:
            sync_store_to_db(DEFAULT_PROJECT_ROOT, db)
        finally:
            db.close()
    except Exception:
        pass
    yield


app = FastAPI(title="Venruk Enterprise Dashboard", version="1.5.0", lifespan=lifespan)
install_observability_middleware(app)


@app.get("/health")
def dashboard_health() -> dict[str, str]:
    return liveness_payload(service="venruk-dashboard")


@app.get("/health/live")
def dashboard_health_live() -> dict[str, str]:
    return liveness_payload(service="venruk-dashboard")


@app.get("/health/ready")
def dashboard_health_ready() -> JSONResponse:
    status_code, body = readiness_payload(
        service="venruk-dashboard",
        project_root=Path(os.environ.get("VENRUK_PROJECT_ROOT", os.getcwd())),
        require_database=True,
    )
    return JSONResponse(content=body, status_code=status_code)


@app.get("/metrics")
def dashboard_prometheus_metrics():
    return metrics_response()


def _resolve_identity(request: Request) -> IdentityContext:
    """Resolve identity for dashboard API routes.

    In auth_mode='production', requires a valid Bearer JWT.
    In solo/dev mode, trusts X-Venruk-User/X-Venruk-Roles headers.
    """
    from venruk.trust.jwt_auth import auth_mode, JWTConfig, JWTAuthError, verify_token

    mode = auth_mode()
    if mode == "production":
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Missing Bearer token")
        token = auth_header[len("Bearer "):]
        try:
            config = JWTConfig.from_env()
            return verify_token(token, config=config)
        except JWTAuthError as exc:
            raise HTTPException(status_code=401, detail=str(exc))

    # Solo/dev: trust header-based identity
    return IdentityContext(
        subject_id=request.headers.get("X-Venruk-User", "local-dev"),
        tenant_id=request.headers.get("X-Venruk-Tenant", "default"),
        roles=tuple(
            r.strip()
            for r in request.headers.get("X-Venruk-Roles", "developer").split(",")
            if r.strip()
        ),
    )


def require_auth(request: Request) -> IdentityContext:
    """FastAPI dependency: require authentication for /api/* routes.

    Raises 401 if identity cannot be resolved in production mode.
    """
    identity = _resolve_identity(request)
    if identity.subject_id == "anon":
        raise HTTPException(status_code=401, detail="Authentication required")
    return identity


def require_scope(scope: Scope):
    """FastAPI dependency factory: require a specific scope for a route."""

    def _dependency(request: Request) -> IdentityContext:
        identity = require_auth(request)
        if not has_scope(identity, scope):
            raise HTTPException(
                status_code=403,
                detail=f"Missing required scope: {scope.value}",
            )
        return identity

    return _dependency

# CORS: configurable via VENRUK_CORS_ORIGINS env (comma-separated),
# defaults to localhost for development.
_cors_origins_env = os.environ.get("VENRUK_CORS_ORIGINS", "")
_cors_origins = (
    [o.strip() for o in _cors_origins_env.split(",") if o.strip()]
    if _cors_origins_env
    else [
        "http://localhost",
        "http://localhost:8000",
        "http://127.0.0.1",
        "http://127.0.0.1:8000",
    ]
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def slo_api_observability_middleware(request, call_next):
    response = await call_next(request)
    record_api_response(route=request.url.path, status_code=response.status_code)
    return response


BASE_DIR = Path(__file__).parent
FRONTEND_DIR = BASE_DIR / "frontend"
DEFAULT_PROJECT_ROOT = Path(os.environ.get("VENRUK_PROJECT_ROOT", os.getcwd())).resolve()

FRONTEND_DIR.mkdir(parents=True, exist_ok=True)

install_enterprise_layer(app, project_root=DEFAULT_PROJECT_ROOT)
register_admin_routes(app, project_root=DEFAULT_PROJECT_ROOT)
register_realtime_routes(app, default_project_root=DEFAULT_PROJECT_ROOT)
register_notification_routes(app, project_root=DEFAULT_PROJECT_ROOT)
register_marketplace_routes(app, project_root=DEFAULT_PROJECT_ROOT)
register_benchmark_routes(app, project_root=DEFAULT_PROJECT_ROOT)
register_ops_routes(app, project_root=DEFAULT_PROJECT_ROOT)
register_v1_routes(app, project_root=DEFAULT_PROJECT_ROOT)


def _project_root(project_root: str | None = None) -> Path:
    return Path(project_root or DEFAULT_PROJECT_ROOT).resolve()


def _profile_allows_fleet(project_root: Path) -> bool:
    try:
        cfg = load_config(project_root)
        return cfg.deployment.profile != "solo"
    except Exception:
        return False


@app.on_event("startup")
def startup_event() -> None:
    init_db()
    try:
        from venruk.dashboard.models.db import SessionLocal

        db = SessionLocal()
        try:
            sync_store_to_db(DEFAULT_PROJECT_ROOT, db)
        finally:
            db.close()
    except Exception:
        pass


class DashboardData(BaseModel):
    findings: list[dict]
    metrics: dict


@app.get("/api/sync-store")
def sync_store_to_dashboard(
    project_root: str | None = None,
    db: Session = Depends(get_db),
    _identity: IdentityContext = Depends(require_scope(Scope.REPO_WRITE)),
) -> dict:
    """Sync latest Intelligence Store scan into dashboard DB (preferred)."""
    return sync_store_to_db(_project_root(project_root), db)


@app.get("/api/sync")
def sync_legacy_redirect(
    project_root: str | None = None,
    db: Session = Depends(get_db),
) -> dict:
    """Legacy path — redirects to store sync (cache.json retired)."""
    return sync_store_to_dashboard(project_root=project_root, db=db)


@app.get("/api/fleet")
@measure_slo("fleet_portfolio_summary", fleet_portfolio_latency)
def fleet_health(project_root: str | None = None) -> dict:
    """Fleet health from Gen2 public API (composition only)."""
    root = _project_root(project_root)
    if not _profile_allows_fleet(root):
        return {"status": "skipped", "message": "Fleet view requires Team+ profile"}

    from venruk.fleet.persistence import default_registry_path, load_fleet_registry

    path = default_registry_path(root)
    if not path.exists():
        return {"status": "error", "message": "Fleet registry not found"}

    fabric = load_fleet_registry(path)
    summary = fabric.summary()
    stale = [
        {
            "repo_id": d.repo_id,
            "name": d.display_name or d.repo_id,
            "last_scan_at": str(d.last_scan) if d.last_scan else None,
        }
        for d in fabric.stale_repositories()
    ]
    return {
        "status": "ok",
        "summary": summary,
        "stale_repositories": stale,
        "repository_count": len(fabric.repositories()),
    }


@app.get("/api/findings")
def get_findings(
    db: Session = Depends(get_db),
    _identity: IdentityContext = Depends(require_scope(Scope.REPO_READ)),
) -> dict:
    """Serve the latest scan findings from DB."""
    try:
        findings = db.query(DBFinding).all()
        formatted = []
        for f in findings:
            formatted.append({
                "id": f.id,
                "title": f.title,
                "description": f.description,
                "severity": f.severity,
                "category": f.category,
                "location": {
                    "file_path": f.file_path,
                    "start_line": f.start_line,
                },
            })
        return {"findings": formatted, "status": "ok"}
    except Exception as e:
        return {"findings": [], "error": str(e)}


@app.get("/api/metrics")
def get_metrics(
    db: Session = Depends(get_db),
    _identity: IdentityContext = Depends(require_scope(Scope.REPO_READ)),
) -> dict:
    """Calculate summary metrics for the dashboard from DB."""
    try:
        total = db.query(DBFinding).count()
        critical = db.query(DBFinding).filter(DBFinding.severity == "CRITICAL").count()
        high = db.query(DBFinding).filter(DBFinding.severity == "HIGH").count()
        medium = db.query(DBFinding).filter(DBFinding.severity == "MEDIUM").count()
        low = db.query(DBFinding).filter(DBFinding.severity == "LOW").count()
        quality = db.query(DBFinding).filter(DBFinding.category == "QUALITY").count()
        security = db.query(DBFinding).filter(DBFinding.category == "SECURITY").count()

        return {
            "total": total,
            "critical": critical,
            "high": high,
            "medium": medium,
            "low": low,
            "quality": quality,
            "security": security,
        }
    except Exception:
        return {"total": 0, "critical": 0, "high": 0, "medium": 0, "low": 0}


@app.get("/api/workspace", response_model=None)
def get_workspace(
    request: Request,
    project_root: str | None = None,
    _identity: IdentityContext = Depends(require_scope(Scope.REPO_READ)),
):
    """EngineeringWorkspace intelligence read model (internal shape, no widgets)."""
    root = _project_root(project_root)
    bundle = FaceService().build(root, persist=False)
    body = {
        "status": "ok",
        "workspace": bundle.workspace.to_dict(),
        "snapshot_id": bundle.snapshot.snapshot_id,
    }
    etag = hashlib.sha256(
        json.dumps(body, sort_keys=True, default=str).encode()
    ).hexdigest()[:32]
    if request.headers.get("if-none-match", "").strip('"') == etag:
        return Response(status_code=304)
    return JSONResponse(content=body, headers={"ETag": f'"{etag}"'})  # venruk:ignore CC-HDR-004


def _unknown_view_kind_message(kind: str) -> str:
    from venruk.platform.composition import FACE_MODE_IDS

    supported = ", ".join(sorted(FACE_MODE_IDS))
    return (
        f"Unknown view kind: {kind}. Supported Face modes: {supported}. "
        "Restart venruk dashboard if you recently upgraded."
    )


@app.get("/api/workspace/view/{kind}")
def get_workspace_view(
    kind: str,
    project_root: str | None = None,
    density: str = "standard",
    x_venruk_density: str | None = Header(default=None, alias="X-Venruk-Density"),
    x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
    x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
) -> dict:
    """Derived View DTO — projection plane only.

    Y31: composition strategy is determined by TierFeatureGate via X-Venruk-Tier header.
    Community/Free/Pro/Team → static (Face behaviour, unchanged).
    Business/Enterprise     → adaptive (2031 experience layer).
    """
    from venruk.projections.builder import Density
    from venruk.projections.models import ViewKind

    normalized_kind = kind.strip().lower()
    root = _project_root(project_root)
    effective_density = x_venruk_density or density
    try:
        target_density = Density(effective_density)
    except ValueError:
        return {"status": "error", "message": f"Unknown density: {effective_density}"}
    try:
        target_kind = ViewKind(normalized_kind)
    except ValueError:
        return {"status": "error", "message": _unknown_view_kind_message(normalized_kind)}

    # Y31 — resolve tenant tier from header; default to COMMUNITY (static path).
    try:
        tier = Tier(x_venruk_tier.lower()) if x_venruk_tier else Tier.COMMUNITY
    except ValueError:
        tier = Tier.COMMUNITY
    byok = (x_venruk_byok or "").lower() in {"1", "true", "yes"}
    tenant_config = TenantConfig(tier=tier, byok_key_configured=byok)

    from venruk.presentation.coordinator import get_presentation_coordinator

    ws = WorkspaceService().build(root, persist=False, notify_runtime=False)
    from venruk.intelligence.services import derive_intelligence

    intelligence = derive_intelligence(ws, project_root=root)
    presentation = get_presentation_coordinator(project_root=root)

    started = time.monotonic()
    try:
        result = presentation.render_view(
            ws,
            target_kind,
            intelligence=intelligence,
            density=target_density,
            tenant=tenant_config,
        )
        view = result.view
        cache_hit = result.cache_hit
    except ValueError as exc:
        return {"status": "error", "message": str(exc)}
    record_workspace_view_duration((time.monotonic() - started) * 1000, cache_hit=cache_hit)
    meta = _collect_topbar_meta(root)
    freshness = meta.get("data_freshness") or compute_data_freshness(meta.get("last_scan_at"))
    return {
        "status": "ok",
        "view": view,
        "meta": meta,
        "data_freshness": freshness,
        "composition_strategy": result.composition_strategy,
    }


@app.get("/api/workspace/report")
def get_workspace_report(
    project_root: str | None = None,
    profile: str = "developer",
    x_venruk_profile: str | None = Header(default=None, alias="X-Venruk-Profile"),
    _identity: IdentityContext = Depends(require_scope(Scope.REPO_READ)),
) -> JSONResponse:
    """ScanReport v1 — public contract for external surfaces."""
    root = _project_root(project_root)
    effective_profile = x_venruk_profile or profile
    try:
        prof = ReportProfile(effective_profile)
    except ValueError:
        return JSONResponse({"status": "error", "message": f"Unknown profile: {effective_profile}"})
    bundle = FaceService().build(root, persist=False, report_profile=prof)
    report_dict = bundle.report.to_dict()
    if prof == ReportProfile.COMPLIANCE:
        report_dict = build_compliance_export(
            bundle.report,
            findings=list(bundle.workspace.findings),
            workspace=bundle.workspace.to_dict(),
        )
        ok, errors = validate_compliance_export(report_dict)
        if not ok:
            return JSONResponse({"status": "error", "message": "; ".join(errors)})
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "X-Content-Hash": f"sha256:{bundle.report.content_hash}",
    }
    return JSONResponse({"status": "ok", "report": report_dict}, headers=headers)


@app.get("/api/workspace/trends")
def get_workspace_trends(project_root: str | None = None) -> dict:
    from venruk.intelligence.trends import derive_trends

    root = _project_root(project_root)
    bundle = FaceService().build(root, persist=False)
    trends = derive_trends(root)
    return {
        "status": "ok",
        "trends": trends,
        "snapshot_id": bundle.snapshot.snapshot_id,
        "risk": bundle.intelligence.risk.to_dict(),
    }


@app.get("/api/workspace/dashboard/{kind}")
def get_workspace_dashboard(kind: str, project_root: str | None = None) -> dict:
    """Legacy dashboard route — returns derived View DTO."""
    result = get_workspace_view(
        kind,
        project_root=project_root,
        density="standard",
        x_venruk_density=None,
        x_venruk_tier=None,
        x_venruk_byok=None,
    )
    if result.get("status") == "error":
        return result
    return {"status": "ok", "dashboard": result.get("view")}


@app.get("/api/workspace/persona/{persona}")
def get_workspace_persona(persona: str, project_root: str | None = None) -> dict:
    """P0-4 persona entry — returns ScanReport + View DTO."""
    from venruk.projections.personas import PersonaKind, resolve_persona

    root = _project_root(project_root)
    try:
        view_kind, profile = resolve_persona(persona)
        PersonaKind(persona.lower())
    except ValueError:
        return {"status": "error", "message": f"Unknown persona: {persona}"}
    bundle = FaceService().build(root, persist=False, persona=persona)
    view = FaceService().render_persona(bundle.workspace, persona, intelligence=bundle.intelligence)
    return {
        "status": "ok",
        "persona": persona,
        "view_kind": view_kind.value,
        "report": bundle.report.to_dict(),
        "view": view,
        "diff": bundle.diff.to_dict() if bundle.diff else None,
    }


@app.get("/api/workspace/diff")
@measure_slo("diff_computation", diff_latency)
def get_workspace_diff(
    project_root: str | None = None,
    base: str | None = None,
    head: str | None = None,
) -> dict:
    """DiffResult — latest vs current, or explicit base/head snapshot ids."""
    from venruk.contracts.snapshot import SnapshotStore

    root = _project_root(project_root)
    store = SnapshotStore(root)
    if base or head:
        previous = store.load(base) if base else None
        current = store.load(head) if head else store.load_latest()
        if current is None:
            return {"status": "error", "message": "Head snapshot not found"}
        bundle = FaceService().build(root, persist=False)
        head_snap = current if head else bundle.snapshot
        diff = DiffEngine.compute(previous, head_snap)
        return {"status": "ok", "diff": diff.to_dict()}

    previous = store.load_latest()
    bundle = FaceService().build(root, persist=False)
    diff = DiffEngine.compute(previous, bundle.snapshot)
    return {"status": "ok", "diff": diff.to_dict()}


@app.get("/api/workspace/pr-comment")
@measure_slo("pr_comment_delivery", pr_delivery_latency)
def get_workspace_pr_comment(project_root: str | None = None) -> dict:
    """Stable PR markdown — delta-first, top-3 decisions, 60KB budget."""
    root = _project_root(project_root)
    bundle = FaceService().build(root, persist=False, persona="pr")
    comment = FaceService().render_pr_comment(bundle)
    return {
        "status": "ok",
        "markdown": comment,
        "byte_length": len(comment.encode("utf-8")),
        "diff": bundle.diff.to_dict() if bundle.diff else None,
    }


@app.get("/api/workspace/dashboards")
def list_workspace_dashboards() -> dict:
    modes = list_face_modes()
    tabs = [m.to_tab_dict() for m in modes]
    return {
        "kinds": [m.view_kind.value for m in modes],
        "tabs": tabs,
    }


@app.get("/api/workspace/copilot")
def get_copilot_panel(project_root: str | None = None) -> dict:
    """Copilot panel from EngineeringWorkspace — no scanner or copilot kernel calls."""
    root = _project_root(project_root)
    workspace = WorkspaceService().build(root, persist=False, notify_runtime=False)
    return {"status": "ok", "copilot": build_copilot_panel(workspace)}


@app.get("/api/platform/tier")
def get_tenant_tier(
    x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
    x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
) -> dict:
    """Y31 — TierFeatureGate introspection.

    Returns composition strategy, available intelligence domains, and AI quota
    for the requesting tenant. Frontend uses this to show/hide adaptive features.
    """
    try:
        tier = Tier(x_venruk_tier.lower()) if x_venruk_tier else Tier.COMMUNITY
    except ValueError:
        tier = Tier.COMMUNITY
    byok = (x_venruk_byok or "").lower() in {"1", "true", "yes"}
    tenant_config = TenantConfig(tier=tier, byok_key_configured=byok)
    gate = TierFeatureGate()
    return {
        "status": "ok",
        "tier": tier.value,
        "composition_strategy": "adaptive" if gate.is_adaptive_composition(tenant_config) else "static",
        "available_domains": gate.get_available_domains(tenant_config),
        "managed_ai_ops_monthly": gate.get_managed_ai_ops_quota(tenant_config),
        "byok_enabled": gate.can_use_byok(tenant_config),
        "byok_configured": byok,
    }


@app.get("/api/search")
def search_engineering_workspace(
    q: str,
    project_root: str | None = None,
    category: str | None = None,
    limit: int = 25,
) -> dict:
    """Code search over workspace aggregates."""
    root = _project_root(project_root)
    categories = [category] if category else None
    result = search_workspace(q, project_root=root, categories=categories, limit=limit)
    return {"status": "ok", **result}


@app.get("/api/explain")
def explain_finding_endpoint(
    finding_id: str,
    project_root: str | None = None,
) -> dict:
    from venruk.devtools import explain_finding

    root = _project_root(project_root)
    return {"status": "ok", **explain_finding(finding_id=finding_id, project_root=root)}


@app.get("/api/impact")
def impact_endpoint(
    finding_id: str,
    project_root: str | None = None,
) -> dict:
    from venruk.devtools import analyze_impact

    root = _project_root(project_root)
    return {"status": "ok", **analyze_impact(finding_id=finding_id, project_root=root)}


@app.get("/api/reachability")
def reachability_endpoint(project_root: str | None = None) -> dict:
    from venruk.devtools import reachability_summary

    root = _project_root(project_root)
    return {"status": "ok", **reachability_summary(project_root=root)}


@app.get("/api/analytics/dora")
def dora_export(project_root: str | None = None, fmt: str = "json") -> dict:
    from venruk.analytics import DORAExporter

    root = _project_root(project_root)
    exporter = DORAExporter()
    if fmt == "csv":
        return {"status": "ok", "format": "csv", "content": exporter.export_csv(root)}
    metrics = exporter.compute(root)
    return {"status": "ok", "metrics": metrics.to_dict()}


@app.get("/api/workspace/meta")
def get_workspace_meta(project_root: str | None = None) -> dict:
    """Topbar context — repo id, branch, health status, scan age, active PR."""
    root = _project_root(project_root)
    return {"status": "ok", **_collect_topbar_meta(root)}


def _data_freshness(last_scan_at: str | None) -> dict[str, str | int] | None:
    """Derive freshness badge payload from last scan timestamp."""
    if not last_scan_at:
        return None
    try:
        from datetime import datetime, timezone

        ts = datetime.fromisoformat(last_scan_at.replace("Z", "+00:00"))
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        age_seconds = max(0, int((datetime.now(timezone.utc) - ts.astimezone(timezone.utc)).total_seconds()))
    except Exception:
        return None

    if age_seconds < 3600:
        status = "fresh"
    elif age_seconds < 86_400:
        status = "warn"
    else:
        status = "stale"

    return {
        "computed_at": last_scan_at,
        "age_seconds": age_seconds,
        "status": status,
    }


def _resolve_active_pr(root: Path, repo_slug: str) -> tuple[str | None, str | None]:
    """Best-effort PR URL and label for topbar (env, gh CLI, or branch heuristic)."""
    import os

    pr_number = os.environ.get("GITHUB_PR_NUMBER") or os.environ.get("CI_PULL_REQUEST")
    if pr_number and "/" in repo_slug:
        return f"https://github.com/{repo_slug}/pull/{pr_number}", f"PR #{pr_number}"

    try:
        import subprocess

        result = subprocess.run(
            ["gh", "pr", "view", "--json", "url,number"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=3,
        )
        if result.returncode == 0 and result.stdout.strip():
            import json

            payload = json.loads(result.stdout)
            url = payload.get("url")
            number = payload.get("number")
            if url:
                return str(url), f"PR #{number}" if number else "PR ↗"
    except Exception:
        pass

    return None, None


def _collect_topbar_meta(root: Path) -> dict[str, str | None]:
    """Lightweight topbar fields — git metadata + snapshot/store, no full scan."""
    import subprocess

    branch = "main"
    git_commit: str | None = None
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=2,
        )
        if result.returncode == 0:
            branch = result.stdout.strip() or "main"
    except Exception:
        pass

    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=2,
        )
        if result.returncode == 0:
            git_commit = result.stdout.strip() or None
    except Exception:
        pass

    if not git_commit:
        try:
            from venruk.core.git import get_current_commit

            git_commit = get_current_commit(root)
        except Exception:
            pass

    repo_slug = root.name
    try:
        result = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=2,
        )
        if result.returncode == 0:
            url = result.stdout.strip()
            for prefix in ("git@github.com:", "https://github.com/"):
                if url.startswith(prefix):
                    repo_slug = url[len(prefix) :].rstrip(".git")
                    break
    except Exception:
        pass

    health_status = "unknown"
    last_scan_at: str | None = None
    try:
        from venruk.contracts.snapshot import SnapshotStore

        snapshot = SnapshotStore(root).load_latest()
        if snapshot is not None:
            ws_dict = snapshot.workspace or {}
            health_status = (
                ws_dict.get("health", {}).get("status", None)
                or ws_dict.get("health_status", None)
                or health_status
            )
            last_scan_at = snapshot.produced_at.isoformat()
            if snapshot.repo_id and "/" not in repo_slug:
                repo_slug = snapshot.repo_id
    except Exception:
        pass

    if health_status == "unknown" or last_scan_at is None:
        try:
            from venruk.intelligence.context import IntelligenceContextProvider
            from venruk.store import StoreFactory

            store = StoreFactory.resolve(root)
            load = IntelligenceContextProvider(store).load_latest()
            if load.ok and load.context is not None:
                result = load.context.scan_result
                ts = result.timestamp
                last_scan_at = ts.isoformat() if hasattr(ts, "isoformat") else str(ts)
                if health_status == "unknown":
                    critical = sum(
                        1
                        for f in result.findings
                        if str(getattr(f.severity, "value", f.severity)).lower() == "critical"
                    )
                    health_status = "blocked" if critical else "healthy"
        except Exception:
            pass

    active_pr_url, active_pr_label = _resolve_active_pr(root, repo_slug)

    return {
        "repo_slug": repo_slug,
        "branch": branch,
        "git_commit": git_commit,
        "health_status": health_status,
        "last_scan_at": last_scan_at,
        "active_pr_url": active_pr_url,
        "active_pr_label": active_pr_label,
        "data_freshness": _data_freshness(last_scan_at),
        "project_root": str(root),
        "github_repo_url": f"https://github.com/{repo_slug}" if "/" in repo_slug else None,
    }


@app.get("/api/platform/capabilities")
def capability_inventory() -> dict:
    from venruk.platform.capability_inventory import inventory_as_dict

    return {"status": "ok", **inventory_as_dict()}


@app.get("/api/platform/decision-candidates")
def decision_candidates(project_root: str | None = None) -> dict:
    from venruk.platform.decision_candidates import DecisionCandidateRegistry

    root = _project_root(project_root)
    ws = WorkspaceService().build(root, persist=False, notify_runtime=False)
    reg = DecisionCandidateRegistry()
    if ws.review:
        reg.record_from_review(ws.review)
    return {"status": "ok", **reg.export()}


@app.get("/api/github/app/manifest")
def github_app_manifest() -> dict:
    from venruk.integrations.github_app import GitHubAppAuth

    return {"status": "ok", "manifest": GitHubAppAuth().generate_manifest()}


@app.post("/api/runtime/webhook/{source}")
def ingest_runtime_webhook(source: str, payload: dict, project_root: str | None = None) -> dict:
    from venruk.integrations.runtime import get_runtime_bridge

    bridge = get_runtime_bridge()
    bridge.set_project_root(_project_root(project_root))
    result = bridge.ingest_webhook(source, payload)
    return {"status": "ok", "source": source, **result}


@app.post("/api/runtime/datadog")
def ingest_datadog(payload: dict, project_root: str | None = None) -> dict:
    from venruk.integrations.runtime import get_runtime_bridge

    bridge = get_runtime_bridge()
    bridge.set_project_root(_project_root(project_root))
    return {"status": "ok", **bridge.ingest_datadog(payload)}


@app.post("/api/runtime/sentry")
def ingest_sentry(payload: dict, project_root: str | None = None) -> dict:
    from venruk.integrations.runtime import get_runtime_bridge

    bridge = get_runtime_bridge()
    bridge.set_project_root(_project_root(project_root))
    return {"status": "ok", **bridge.ingest_sentry(payload)}


@app.post("/api/runtime/deployment")
def notify_deployment(payload: dict, project_root: str | None = None) -> dict:
    from venruk.integrations.runtime import get_runtime_bridge

    bridge = get_runtime_bridge()
    bridge.set_project_root(_project_root(project_root))
    return {"status": "ok", **bridge.notify_deployment(payload)}


@app.post("/api/runtime/container")
def ingest_container(payload: dict, project_root: str | None = None) -> dict:
    from venruk.integrations.runtime import get_runtime_bridge

    bridge = get_runtime_bridge()
    bridge.set_project_root(_project_root(project_root))
    digest = payload.get("digest", "")
    return {"status": "ok", **bridge.ingest_container(digest, payload)}


@app.post("/api/runtime/kubernetes")
def ingest_kubernetes(payload: dict, project_root: str | None = None) -> dict:
    from venruk.integrations.runtime import get_runtime_bridge

    bridge = get_runtime_bridge()
    bridge.set_project_root(_project_root(project_root))
    return {"status": "ok", **bridge.ingest_kubernetes(payload)}


app.mount("/", NextExportStaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
