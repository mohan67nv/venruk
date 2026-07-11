"""EEP /v1/api/product/execution/* routes (E1, program §13).

Pattern: ``product_routes.py`` — feature-flag guarded, thin delegation to the
EngineeringExecutionService facade. All responses follow the product route
convention ``{"status": "ok", "schema": "<dto>/1.0", ...}``.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from fastapi import FastAPI, HTTPException, Request

if TYPE_CHECKING:
    from pathlib import Path


def register_execution_routes(app: FastAPI, root: Path, workspace_service: Any) -> None:
    _workspace_service = workspace_service

    from venruk.product.execution import (
        ENGINEERING_OUTCOME_VERSION,
        ENGINEERING_SESSION_VERSION,
        OUTCOME_KINDS,
        get_execution_service,
    )
    from venruk.product.execution.session import SessionTransitionError
    from venruk.product.feature_flags import is_product_enabled

    def _require_execution() -> None:
        if not is_product_enabled("product.execution"):
            raise HTTPException(
                status_code=404, detail="Product capability 'product.execution' is disabled"
            )

    @app.post("/v1/api/product/execution/sessions")
    async def post_execution_session(request: Request) -> dict[str, Any]:
        _require_execution()
        body = await request.json()
        repository = str(body.get("repository", "")).strip() or root.name
        session = get_execution_service(project_root=root).open_session(
            repository=repository,
            commit_sha=str(body.get("commit_sha", "")),
            branch=str(body.get("branch", "")),
            organization=str(body.get("organization", "default")),
            user=str(body.get("user", "anonymous")),
            trigger=str(body.get("trigger", "api")),
        )
        return {
            "status": "ok",
            "schema": ENGINEERING_SESSION_VERSION,
            "session": session.to_dict(),
        }

    @app.get("/v1/api/product/execution/sessions/{session_id}")
    def get_execution_session(session_id: str) -> dict[str, Any]:
        _require_execution()
        session = get_execution_service(project_root=root).get_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail=f"Unknown session: {session_id}")
        return {
            "status": "ok",
            "schema": ENGINEERING_SESSION_VERSION,
            "session": session.to_dict(),
        }

    @app.post("/v1/api/product/execution/sessions/{session_id}/plan")
    def post_execution_session_plan(session_id: str) -> dict[str, Any]:
        _require_execution()
        service = get_execution_service(project_root=root)
        if service.get_session(session_id) is None:
            raise HTTPException(status_code=404, detail=f"Unknown session: {session_id}")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        try:
            result = service.plan_session(session_id, ws)
        except SessionTransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"status": "ok", "schema": "root-cause/1.0", **result}

    @app.post("/v1/api/product/execution/sessions/{session_id}/patches")
    async def post_execution_session_patches(session_id: str, request: Request) -> dict[str, Any]:
        _require_execution()
        body = await request.json() if int(request.headers.get("content-length") or 0) else {}
        service = get_execution_service(project_root=root)
        if service.get_session(session_id) is None:
            raise HTTPException(status_code=404, detail=f"Unknown session: {session_id}")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        try:
            result = service.generate_patches(
                session_id,
                ws,
                max_candidates=int(body.get("max_candidates", 5)),
            )
        except SessionTransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"status": "ok", "schema": "patch-candidate/1.0", **result}

    @app.post("/v1/api/product/execution/patches/{patch_id}/validate")
    async def post_execution_patch_validate(patch_id: str, request: Request) -> dict[str, Any]:
        _require_execution()
        body = await request.json()
        if str(body.get("patch_id", patch_id)) != patch_id:
            raise HTTPException(status_code=400, detail="patch_id mismatch")
        from venruk.product.execution.models import PatchCandidate

        candidate = PatchCandidate(
            patch_id=patch_id,
            fix_plan_id=str(body.get("fix_plan_id", "")),
            rank=int(body.get("rank", 1)),
            diff=str(body.get("diff", "")),
            complexity=str(body.get("complexity", "low")),
            performance_impact=str(body.get("performance_impact", "neutral")),
            architecture_impact=str(body.get("architecture_impact", "none")),
            security_impact=str(body.get("security_impact", "neutral")),
            generation_confidence=float(body.get("generation_confidence", 0.0)),
        )
        session_id = str(body.get("session_id", "")).strip()
        if not session_id:
            raise HTTPException(status_code=400, detail="session_id is required")
        service = get_execution_service(project_root=root)
        if service.get_session(session_id) is None:
            raise HTTPException(status_code=404, detail=f"Unknown session: {session_id}")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        finding_id = str(body.get("finding_id", "")).strip()
        finding = None
        for f in ws.findings:
            fid = str(getattr(f, "id", None) or getattr(f, "finding_id", ""))
            if fid == finding_id or not finding_id:
                finding = f
                if fid == finding_id:
                    break
        if finding is None:
            raise HTTPException(status_code=400, detail="finding not found in workspace")
        try:
            result = service.validate_patch(
                session_id,
                candidate,
                finding,
                root_cause_confidence=float(body.get("root_cause_confidence", 0.0)),
            )
        except SessionTransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {
            "status": "ok",
            "schema": "validation-result/1.0",
            **result,
        }

    @app.post("/v1/api/product/execution/patches/{patch_id}/apply")
    async def post_execution_patch_apply(patch_id: str, request: Request) -> dict[str, Any]:
        _require_execution()
        body = await request.json()
        if str(body.get("patch_id", patch_id)) != patch_id:
            raise HTTPException(status_code=400, detail="patch_id mismatch")
        from venruk.product.execution.models import PatchCandidate

        candidate = PatchCandidate(
            patch_id=patch_id,
            fix_plan_id=str(body.get("fix_plan_id", "")),
            rank=int(body.get("rank", 1)),
            diff=str(body.get("diff", "")),
            complexity=str(body.get("complexity", "low")),
            performance_impact=str(body.get("performance_impact", "neutral")),
            architecture_impact=str(body.get("architecture_impact", "none")),
            security_impact=str(body.get("security_impact", "neutral")),
            generation_confidence=float(body.get("generation_confidence", 0.0)),
        )
        session_id = str(body.get("session_id", "")).strip()
        if not session_id:
            raise HTTPException(status_code=400, detail="session_id is required")
        service = get_execution_service(project_root=root)
        if service.get_session(session_id) is None:
            raise HTTPException(status_code=404, detail=f"Unknown session: {session_id}")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        finding = None
        for f in ws.findings:
            fid = str(getattr(f, "id", None) or getattr(f, "finding_id", ""))
            if fid == str(body.get("finding_id", "")) or finding is None:
                finding = f
        if finding is None:
            raise HTTPException(status_code=400, detail="finding not found in workspace")
        try:
            result = service.apply_patch(
                session_id,
                ws,
                candidate,
                finding,
                actor=str(body.get("actor", "anonymous")),
                remediation_id=body.get("remediation_id"),
            )
        except SessionTransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"status": "ok", "schema": "git-apply/1.0", **result}

    @app.post("/v1/api/product/execution/sessions/{session_id}/ci-recover")
    def post_execution_ci_recover(session_id: str) -> dict[str, Any]:
        _require_execution()
        service = get_execution_service(project_root=root)
        if service.get_session(session_id) is None:
            raise HTTPException(status_code=404, detail=f"Unknown session: {session_id}")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        try:
            result = service.recover_ci(session_id, ws)
        except SessionTransitionError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"status": "ok", "schema": "ci-recovery/1.0", **result}

    @app.get("/v1/api/product/execution/outcomes")
    def get_execution_outcomes(organization: str | None = None) -> dict[str, Any]:
        _require_execution()
        outcomes = get_execution_service(project_root=root).list_outcomes(
            organization=organization
        )
        return {
            "status": "ok",
            "schema": ENGINEERING_OUTCOME_VERSION,
            "outcomes": outcomes,
            "count": len(outcomes),
        }

    @app.post("/v1/api/product/execution/sessions/{session_id}/outcome")
    async def post_execution_session_outcome(session_id: str, request: Request) -> dict[str, Any]:
        _require_execution()
        body = await request.json()
        final_outcome = str(body.get("final_outcome", "deferred"))
        if final_outcome not in OUTCOME_KINDS:
            raise HTTPException(
                status_code=400,
                detail=f"final_outcome must be one of {list(OUTCOME_KINDS)}",
            )
        service = get_execution_service(project_root=root)
        try:
            session, outcome = service.close_session(
                session_id,
                final_outcome=final_outcome,
                patch_id=str(body.get("patch_id", "")),
                pr_url=str(body.get("pr_url", "")),
                confidence_predicted=float(body.get("confidence_predicted", 0.0)),
                confidence_actual=float(body.get("confidence_actual", 0.0)),
            )
        except KeyError as exc:
            raise HTTPException(
                status_code=404, detail=f"Unknown session: {session_id}"
            ) from exc
        return {
            "status": "ok",
            "schema": ENGINEERING_OUTCOME_VERSION,
            "session": session.to_dict(),
            "outcome": outcome.to_dict(),
        }

    @app.get("/v1/api/product/execution/sessions")
    def list_execution_sessions() -> dict[str, Any]:
        _require_execution()
        service = get_execution_service(project_root=root)
        return {
            "status": "ok",
            "schema": ENGINEERING_SESSION_VERSION,
            "session_ids": service.list_session_ids(),
        }
