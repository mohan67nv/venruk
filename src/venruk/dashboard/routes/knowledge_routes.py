"""EKPP /v1/api/product/knowledge/* routes (K1, program §13).

Pattern: ``execution_routes.py`` — feature-flag guarded, thin delegation to
KnowledgePublishingService. K1 exposes object generation, query, and coverage.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from fastapi import FastAPI, HTTPException, Request

if TYPE_CHECKING:
    from pathlib import Path


def register_knowledge_routes(app: FastAPI, root: Path, workspace_service: Any) -> None:
    _workspace_service = workspace_service

    from venruk.product.feature_flags import is_product_enabled
    from venruk.product.knowledge import (
        BLUEPRINT_VERSION,
        ENGINEERING_PASSPORT_VERSION,
        ENGINEERING_REPORT_VERSION,
        KNOWLEDGE_OBJECT_VERSION,
        PUBLICATION_MANIFEST_VERSION,
        get_knowledge_service,
    )

    def _require_knowledge() -> None:
        if not is_product_enabled("product.knowledge"):
            raise HTTPException(
                status_code=404, detail="Product capability 'product.knowledge' is disabled"
            )

    @app.post("/v1/api/product/knowledge/objects/generate")
    def post_knowledge_objects_generate() -> dict[str, Any]:
        _require_knowledge()
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        objects = get_knowledge_service(project_root=root).generate_objects(ws)
        return {
            "status": "ok",
            "schema": KNOWLEDGE_OBJECT_VERSION,
            "count": len(objects),
            "objects": [o.to_dict() for o in objects],
        }

    @app.get("/v1/api/product/knowledge/objects")
    def get_knowledge_objects(
        type: str | None = None,
        snapshot_id: str | None = None,
        include_stale: bool = False,
    ) -> dict[str, Any]:
        _require_knowledge()
        objects = get_knowledge_service(project_root=root).list_objects(
            type=type,
            snapshot_id=snapshot_id,
            include_stale=include_stale,
        )
        return {
            "status": "ok",
            "schema": KNOWLEDGE_OBJECT_VERSION,
            "count": len(objects),
            "objects": [o.to_dict() for o in objects],
        }

    @app.get("/v1/api/product/knowledge/objects/{object_id}")
    def get_knowledge_object(object_id: str) -> dict[str, Any]:
        _require_knowledge()
        obj = get_knowledge_service(project_root=root).get_object(object_id)
        if obj is None:
            raise HTTPException(status_code=404, detail=f"Unknown object: {object_id}")
        return {
            "status": "ok",
            "schema": KNOWLEDGE_OBJECT_VERSION,
            "object": obj.to_dict(),
        }

    @app.get("/v1/api/product/knowledge/coverage")
    def get_knowledge_coverage() -> dict[str, Any]:
        _require_knowledge()
        metrics = get_knowledge_service(project_root=root).coverage_dashboard()
        return {
            "status": "ok",
            "schema": "knowledge-coverage/1.0",
            "coverage": metrics,
        }

    @app.post("/v1/api/product/knowledge/onboard")
    def post_knowledge_onboard() -> dict[str, Any]:
        _require_knowledge()
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        result = get_knowledge_service(project_root=root).onboard(ws)
        return {
            "status": "ok",
            "schema": "knowledge-pack/1.0",
            "pack": result.to_dict(),
        }

    @app.post("/v1/api/product/knowledge/due-diligence")
    def post_knowledge_due_diligence() -> dict[str, Any]:
        _require_knowledge()
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        try:
            result = get_knowledge_service(project_root=root).due_diligence(ws)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {
            "status": "ok",
            "schema": "knowledge-pack/1.0",
            "pack": result.to_dict(),
        }

    @app.post("/v1/api/product/knowledge/compliance")
    def post_knowledge_compliance() -> dict[str, Any]:
        _require_knowledge()
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        result = get_knowledge_service(project_root=root).compliance_package(ws)
        return {
            "status": "ok",
            "schema": "knowledge-pack/1.0",
            "pack": result.to_dict(),
        }

    @app.post("/v1/api/product/knowledge/blueprints")
    async def post_knowledge_blueprint(request: Request) -> dict[str, Any]:
        _require_knowledge()
        body = await request.json()
        kind = str(body.get("kind", "architecture")).strip()
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        try:
            blueprint = get_knowledge_service(project_root=root).generate_blueprint(ws, kind)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {
            "status": "ok",
            "schema": BLUEPRINT_VERSION,
            "blueprint": blueprint.to_dict(),
            "manifest": blueprint.manifest(),
        }

    @app.get("/v1/api/product/knowledge/blueprints/{blueprint_id}")
    def get_knowledge_blueprint(blueprint_id: str) -> dict[str, Any]:
        _require_knowledge()
        blueprint = get_knowledge_service(project_root=root).get_blueprint(blueprint_id)
        if blueprint is None:
            raise HTTPException(status_code=404, detail=f"Unknown blueprint: {blueprint_id}")
        return {
            "status": "ok",
            "schema": BLUEPRINT_VERSION,
            "blueprint": blueprint.to_dict(),
            "manifest": blueprint.manifest(),
        }

    @app.post("/v1/api/product/knowledge/reports")
    async def post_knowledge_report(request: Request) -> dict[str, Any]:
        _require_knowledge()
        body = await request.json()
        kind = str(body.get("kind", "engineering")).strip()
        audience = body.get("audience")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        try:
            report = get_knowledge_service(project_root=root).generate_report(
                ws, kind, audience=str(audience) if audience else None
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {
            "status": "ok",
            "schema": ENGINEERING_REPORT_VERSION,
            "report": report.to_dict(),
            "manifest": report.manifest(),
        }

    @app.get("/v1/api/product/knowledge/reports/{report_id}")
    def get_knowledge_report(report_id: str) -> dict[str, Any]:
        _require_knowledge()
        report = get_knowledge_service(project_root=root).get_report(report_id)
        if report is None:
            raise HTTPException(status_code=404, detail=f"Unknown report: {report_id}")
        return {
            "status": "ok",
            "schema": ENGINEERING_REPORT_VERSION,
            "report": report.to_dict(),
            "manifest": report.manifest(),
        }

    @app.get("/v1/api/product/knowledge/passport")
    def get_knowledge_passport(refresh: bool = True) -> dict[str, Any]:
        _require_knowledge()
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        passport = get_knowledge_service(project_root=root).get_passport(ws, refresh=refresh)
        return {
            "status": "ok",
            "schema": ENGINEERING_PASSPORT_VERSION,
            "passport": passport.to_dict(),
        }

    @app.post("/v1/api/product/knowledge/publish")
    async def post_knowledge_publish(request: Request) -> dict[str, Any]:
        _require_knowledge()
        body = await request.json()
        artifact_kind = str(body.get("artifact_kind", "")).strip()
        artifact_id = str(body.get("artifact_id", "")).strip()
        targets_raw = body.get("targets")
        targets = tuple(str(t) for t in targets_raw) if isinstance(targets_raw, list) else None
        if not artifact_kind or not artifact_id:
            raise HTTPException(status_code=400, detail="artifact_kind and artifact_id are required")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        try:
            manifest = get_knowledge_service(project_root=root).publish(
                artifact_kind=artifact_kind,
                artifact_id=artifact_id,
                targets=targets,
                publisher=str(body.get("publisher", "api")),
                workspace=ws,
            )
        except (KeyError, ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {
            "status": "ok",
            "schema": PUBLICATION_MANIFEST_VERSION,
            "manifest": manifest.to_dict(),
        }

    @app.post("/v1/api/product/knowledge/sync")
    async def post_knowledge_sync(request: Request) -> dict[str, Any]:
        _require_knowledge()
        body = await request.json()
        force = bool(body.get("force", False))
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        result = get_knowledge_service(project_root=root).sync_documentation(ws, force=force)
        return {
            "status": "ok",
            "schema": "knowledge-sync/1.0",
            "sync": result.to_dict(),
        }

    @app.get("/v1/api/product/knowledge/manifests/{manifest_id}")
    def get_knowledge_manifest(manifest_id: str) -> dict[str, Any]:
        _require_knowledge()
        manifest = get_knowledge_service(project_root=root).get_manifest(manifest_id)
        if manifest is None:
            raise HTTPException(status_code=404, detail=f"Unknown manifest: {manifest_id}")
        return {
            "status": "ok",
            "schema": PUBLICATION_MANIFEST_VERSION,
            "manifest": manifest.to_dict(),
        }
