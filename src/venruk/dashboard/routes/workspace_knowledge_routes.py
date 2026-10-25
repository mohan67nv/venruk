"""Knowledge workspace BFF — M009 home aggregate."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException


def register_workspace_knowledge_routes(app: FastAPI, root: Path, workspace_service: Any) -> None:
    @app.get("/v1/api/workspace/knowledge")
    def get_workspace_knowledge(refresh: bool = False) -> dict[str, Any]:
        from venruk.product.feature_flags import is_product_enabled
        from venruk.product.knowledge import get_knowledge_service

        if not is_product_enabled("product.knowledge"):
            return {
                "status": "ok",
                "enabled": False,
                "passport": None,
                "passport_completeness_pct": 0.0,
                "blueprints": [],
                "coverage": {},
                "object_count": 0,
                "recent_objects": [],
            }

        service = get_knowledge_service(project_root=root)
        try:
            workspace = workspace_service.build(root, persist=False, notify_runtime=False)
            passport = service.get_passport(workspace, refresh=refresh)
            passport_payload = passport.to_dict()
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Passport assembly failed: {exc}") from exc

        coverage = service.coverage_dashboard()
        blueprints = [item.to_dict() for item in service.list_blueprints()]
        objects = service.list_objects(include_stale=False)
        completeness = float(coverage.get("object_coverage_pct") or 0.0)

        return {
            "status": "ok",
            "enabled": True,
            "passport": passport_payload,
            "passport_completeness_pct": completeness,
            "blueprints": blueprints,
            "coverage": coverage,
            "object_count": len(objects),
            "recent_objects": [obj.to_dict() for obj in objects[:12]],
        }
