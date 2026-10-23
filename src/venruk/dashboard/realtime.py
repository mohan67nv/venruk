"""FND4 — SSE, scan CRUD, and fleet summary routes."""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from venruk.core.config import load_config
from venruk.core.models import ScanMode
from venruk.dashboard.enterprise import resolve_identity
from venruk.fleet.materialized_store import MaterializedFleetStore
from venruk.fleet.materializer import FleetMaterializationWorker
from venruk.platform.scan_manager import ScanManager
from venruk.platform.sse import get_patch_event_broadcaster, get_scan_event_broadcaster
from venruk.trust.identity import IdentityContext
from venruk.trust.scopes import Scope, has_scope

_SCAN_EVENT_TYPES = frozenset(
    {
        "scan.started",
        "scan.stage.completed",
        "scan.completed",
        "scan.failed",
    }
)
_WORKSPACE_EVENT_TYPES = frozenset(
    {
        "snapshot.persisted",
        "workspace.invalidated",
        "projection.rebuilt",
        "pr.comment.posted",
    }
)


class ScanTriggerRequest(BaseModel):
    scan_mode: str = "quick"


def _tenant_for_root(root: Path) -> str:
    try:
        return load_config(root).deployment.organization_id or "default"
    except Exception:
        return "default"


def _repo_id_for_root(root: Path) -> str:
    try:
        from venruk.contracts.snapshot import SnapshotStore

        snapshot = SnapshotStore(root).load_latest()
        if snapshot is not None:
            return snapshot.repo_id
    except Exception:
        pass
    return root.name


def _require_repo_write(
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
    if not has_scope(identity, Scope.REPO_WRITE):
        raise HTTPException(403, "Missing scope: repo:write")
    return identity


def register_realtime_routes(app: FastAPI, *, default_project_root: Path) -> None:
    broadcaster = get_scan_event_broadcaster()
    patch_broadcaster = get_patch_event_broadcaster()

    def resolve_root(project_root: str | None) -> Path:
        return Path(project_root).resolve() if project_root else default_project_root

    async def _event_stream(tenant_id: str, allowed: frozenset[str]):
        async for event in broadcaster.subscribe(tenant_id):
            if event.event_type in allowed:
                yield broadcaster.format_sse(event)
                yield ": keepalive\n\n"

    async def _patch_stream(tenant_id: str):
        async for event in patch_broadcaster.subscribe(tenant_id):
            yield patch_broadcaster.format_sse(event)
            yield ": keepalive\n\n"

    @app.get("/api/workspace/events/scan")
    async def scan_events_sse(
        tenant_id: str | None = None,
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> StreamingResponse:
        tid = tenant_id or x_venruk_tenant or _tenant_for_root(default_project_root)

        async def generate():
            async for chunk in _event_stream(tid, _SCAN_EVENT_TYPES):
                yield chunk
                await asyncio.sleep(0)

        return StreamingResponse(generate(), media_type="text/event-stream")

    @app.get("/api/workspace/events/workspace")
    async def workspace_events_sse(
        tenant_id: str | None = None,
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> StreamingResponse:
        tid = tenant_id or x_venruk_tenant or _tenant_for_root(default_project_root)

        async def generate():
            async for chunk in _event_stream(tid, _WORKSPACE_EVENT_TYPES):
                yield chunk
                await asyncio.sleep(0)

        return StreamingResponse(generate(), media_type="text/event-stream")

    @app.get("/v1/api/workspace/events/patches")
    async def patch_events_sse(
        tenant_id: str | None = None,
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> StreamingResponse:
        tid = tenant_id or x_venruk_tenant or _tenant_for_root(default_project_root)

        async def generate():
            async for chunk in _patch_stream(tid):
                yield chunk
                await asyncio.sleep(0)

        return StreamingResponse(generate(), media_type="text/event-stream")

    @app.get("/api/workspace/scans")
    def list_scans(
        limit: int = 20,
        cursor: str | None = None,
        project_root: str | None = None,
    ) -> dict[str, Any]:
        root = resolve_root(project_root)
        jobs, next_cursor = ScanManager(root).list_scans(limit=min(limit, 100), cursor=cursor)
        return {
            "status": "ok",
            "scans": [job.to_dict() for job in jobs],
            "next_cursor": next_cursor,
        }

    @app.post("/api/workspace/scan")
    def trigger_scan(
        body: ScanTriggerRequest,
        project_root: str | None = None,
        identity: IdentityContext = Depends(_require_repo_write),
    ) -> dict[str, Any]:
        root = resolve_root(project_root)
        try:
            mode = ScanMode(body.scan_mode)
        except ValueError:
            return {"status": "error", "message": f"Unknown scan_mode: {body.scan_mode}"}
        job = ScanManager(root).trigger_scan(
            tenant_id=identity.tenant_id,
            repo_id=_repo_id_for_root(root),
            scan_mode=mode,
        )
        return {"status": "ok", "scan": job.to_dict()}

    @app.delete("/api/workspace/scan/{scan_id}")
    def cancel_scan(
        scan_id: str,
        project_root: str | None = None,
        identity: IdentityContext = Depends(_require_repo_write),
    ) -> dict[str, Any]:
        root = resolve_root(project_root)
        cancelled = ScanManager(root).cancel_scan(scan_id)
        return {"status": "ok", "cancelled": cancelled, "scan_id": scan_id}

    @app.get("/api/workspace/fleet/summary")
    def fleet_summary(
        org_id: str | None = None,
        project_root: str | None = None,
    ) -> dict[str, Any]:
        root = resolve_root(project_root)
        tid = org_id or _tenant_for_root(root)
        store = MaterializedFleetStore(root)
        summary = store.get_portfolio(tid)
        if summary is None:
            summary = FleetMaterializationWorker(root).recompute_portfolio(tid)
        return {"status": "ok", **summary.to_dict()}

    @app.get("/api/workspace/repos")
    def list_workspace_repos(
        project_root: str | None = None,
        org_id: str | None = None,
    ) -> dict[str, Any]:
        root = resolve_root(project_root)
        tid = org_id or _tenant_for_root(root)
        repos: dict[str, dict[str, Any]] = {}

        try:
            from venruk.fleet.persistence import default_registry_path, load_fleet_registry

            registry_path = default_registry_path(root)
            if registry_path.exists():
                fabric = load_fleet_registry(registry_path)
                for desc in fabric.repositories():
                    repos[desc.repo_id] = {
                        "repo_id": desc.repo_id,
                        "display_name": desc.display_name or desc.repo_id,
                        "project_root": desc.repo_path or str(root),
                        "source": "fleet_registry",
                    }
        except Exception:
            pass

        for summary in MaterializedFleetStore(root).list_repos(tid):
            entry = repos.setdefault(
                summary.repo_id,
                {
                    "repo_id": summary.repo_id,
                    "display_name": summary.repo_id,
                    "project_root": str(root),
                    "source": "fleet_materialized",
                },
            )
            entry["health_score"] = summary.health_score
            entry["last_scan_at"] = summary.computed_at
            entry["source"] = "fleet_materialized"

        jobs, _ = ScanManager(root).list_scans(limit=50)
        for job in jobs:
            if not job.repo_id:
                continue
            entry = repos.setdefault(
                job.repo_id,
                {
                    "repo_id": job.repo_id,
                    "display_name": job.repo_id,
                    "project_root": job.project_root or str(root),
                    "source": "scan_jobs",
                },
            )
            entry["last_scan_at"] = job.updated_at
            entry["project_root"] = job.project_root or entry.get("project_root", str(root))

        meta_repo = _repo_id_for_root(root)
        if meta_repo and meta_repo not in repos:
            repos[meta_repo] = {
                "repo_id": meta_repo,
                "display_name": meta_repo,
                "project_root": str(root),
                "source": "active_workspace",
            }

        active_repo_id = meta_repo or (next(iter(repos.keys()), None))
        return {
            "status": "ok",
            "active_repo_id": active_repo_id,
            "repos": list(repos.values()),
        }
