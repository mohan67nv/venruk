"""Product layer /v1/api/product/* routes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request

from venruk.dashboard.routes.common import _parse_tenant_config


def register_product_routes(app: FastAPI, root: Path, workspace_service: Any) -> None:
    _workspace_service = workspace_service

    from venruk.product.feature_flags import is_product_enabled
    from venruk.product.identity import get_identity_service
    from venruk.product.registry import get_product_registry
    from venruk.product.voice import get_narrative_engine

    def _require_product(flag: str) -> None:
        if not is_product_enabled(flag):
            raise HTTPException(status_code=404, detail=f"Product capability '{flag}' is disabled")

    @app.get("/v1/api/product/catalog")
    def product_catalog() -> dict[str, Any]:
        return {"status": "ok", **get_product_registry().as_dict()}

    @app.get("/v1/api/product/identity")
    def get_product_identity() -> dict[str, Any]:
        _require_product("product.identity")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        identity = get_identity_service(project_root=root).derive(ws)
        return {"status": "ok", "identity": identity.to_dict()}

    @app.get("/v1/api/product/identity/share")
    def get_product_identity_share() -> dict[str, Any]:
        _require_product("product.identity")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        identity = get_identity_service(project_root=root).derive(ws)
        return {"status": "ok", "share_card": identity.share_card()}

    @app.post("/v1/api/product/voice/narrative")
    async def post_product_voice_narrative(request: Request) -> dict[str, Any]:
        _require_product("product.voice")
        from venruk.product.delight.guardrails import GuardrailRejection

        body = await request.json()
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        engine = get_narrative_engine(project_root=root)
        try:
            narrative = engine.narrative(
                ws,
                kind=str(body.get("kind", "story")),
                audience=str(body.get("audience", "developer")),
                tone=str(body.get("tone", "professional")),
                disabled_experiences=frozenset(body.get("disabled_experiences", [])),
                humor_allowed=bool(body.get("humor_allowed", True)),
            )
        except GuardrailRejection as exc:
            return {"status": "rejected", "stage": exc.stage.value, "reason": exc.reason}
        return {"status": "ok", "narrative": narrative.to_dict()}

    @app.get("/v1/api/product/voice/executive-summary")
    def get_product_executive_summary() -> dict[str, Any]:
        _require_product("product.voice")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        narrative = get_narrative_engine(project_root=root).executive_summary(ws)
        return {"status": "ok", "narrative": narrative.to_dict()}

    # ── PC-04 Engineering Copilot ────────────────────────────────────────────

    from venruk.product.copilot import get_copilot_service

    @app.post("/v1/api/product/copilot/chat")
    async def post_product_copilot_chat(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        _require_product("product.copilot")
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        body = await request.json()
        query = str(body.get("query", "")).strip()
        if not query:
            raise HTTPException(status_code=400, detail="query is required")
        answer = get_copilot_service(project_root=root).chat(
            query,
            session_id=body.get("session_id"),
            tenant_id=str(body.get("tenant_id", "default")),
            billing_tier=tenant.tier.value,
        )
        return {"status": "ok", "answer": answer.to_dict()}

    @app.get("/v1/api/product/copilot/explain")
    def get_product_copilot_explain(topic: str = "health") -> dict[str, Any]:
        _require_product("product.copilot")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        answer = get_copilot_service(project_root=root).explain(ws, topic=topic)
        return {"status": "ok", "answer": answer.to_dict()}

    # ── PC-03 AI Fix Agent ───────────────────────────────────────────────────

    from venruk.product.fix_agent import get_fix_agent_service

    @app.get("/v1/api/product/fix/explain")
    def get_product_fix_explain(finding_id: str) -> dict[str, Any]:
        _require_product("product.fix_agent")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        return {
            "status": "ok",
            "explanation": get_fix_agent_service(project_root=root).explain(ws, finding_id),
        }

    @app.get("/v1/api/product/fix/recommend")
    def get_product_fix_recommend(finding_id: str) -> dict[str, Any]:
        _require_product("product.fix_agent")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        plan = get_fix_agent_service(project_root=root).plan(ws, finding_id)
        return {"status": "ok", "plan": plan.to_dict()}

    @app.post("/v1/api/product/fix/apply")
    async def post_product_fix_apply(request: Request) -> dict[str, Any]:
        _require_product("product.fix_agent")
        body = await request.json()
        remediation_id = str(body.get("remediation_id", "")).strip()
        if not remediation_id:
            raise HTTPException(status_code=400, detail="remediation_id is required")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        result = get_fix_agent_service(project_root=root).apply(
            ws,
            remediation_id,
            actor=str(body.get("actor", "anonymous")),
            tenant_id=str(body.get("tenant_id", "default")),
        )
        return {"status": "ok", "apply_result": result.to_dict()}

    @app.post("/v1/api/product/fix/generate")
    async def post_product_fix_generate(request: Request) -> dict[str, Any]:
        _require_product("product.fix_agent")
        from venruk.fixes.autonomous import AutonomousRemediationEngine

        body = await request.json()
        finding_id = str(body.get("finding_id", "")).strip()
        if not finding_id:
            raise HTTPException(status_code=400, detail="finding_id is required")
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        svc = get_fix_agent_service(project_root=root)
        finding = svc._find(ws, finding_id)
        if finding is None:
            raise HTTPException(status_code=404, detail=f"Finding not found: {finding_id}")
        record = await AutonomousRemediationEngine(root).remediate(finding)
        return {"status": "ok", "remediation": record.to_dict()}

    @app.post("/v1/api/product/fix/approve")
    async def post_product_fix_approve(request: Request) -> dict[str, Any]:
        _require_product("product.fix_agent")
        from venruk.fixes.autonomous import AutonomousRemediationEngine

        body = await request.json()
        remediation_id = str(body.get("remediation_id", "")).strip()
        if not remediation_id:
            raise HTTPException(status_code=400, detail="remediation_id is required")
        actor = str(body.get("actor", "anonymous"))
        record = await AutonomousRemediationEngine(root).approve(remediation_id, actor)
        if record is None:
            return {
                "status": "ok",
                "remediation": {"remediation_id": remediation_id, "state": "not_found"},
            }
        return {"status": "ok", "remediation": record.to_dict()}

    @app.post("/v1/api/product/fix/reject")
    async def post_product_fix_reject(request: Request) -> dict[str, Any]:
        _require_product("product.fix_agent")
        from venruk.fixes.autonomous import AutonomousRemediationEngine

        body = await request.json()
        remediation_id = str(body.get("remediation_id", "")).strip()
        if not remediation_id:
            raise HTTPException(status_code=400, detail="remediation_id is required")
        actor = str(body.get("actor", "anonymous"))
        reason = str(body.get("reason", "")).strip()
        if not reason:
            raise HTTPException(status_code=400, detail="reason is required")
        record = await AutonomousRemediationEngine(root).reject(remediation_id, actor, reason)
        if record is None:
            return {
                "status": "ok",
                "remediation": {"remediation_id": remediation_id, "state": "not_found"},
            }
        return {"status": "ok", "remediation": record.to_dict()}

    # ── PC-05 Enterprise Features ────────────────────────────────────────────

    from venruk.product.enterprise import get_enterprise_product_service

    @app.get("/v1/api/product/enterprise/health")
    def get_product_enterprise_health(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        _require_product("product.enterprise")
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        return {
            "status": "ok",
            "health": get_enterprise_product_service(project_root=root).health(tenant),
        }

    @app.get("/v1/api/product/enterprise/scorecard/{org_id}")
    def get_product_enterprise_scorecard(
        org_id: str,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        _require_product("product.enterprise")
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        scorecard = get_enterprise_product_service(project_root=root).scorecard(org_id, tenant)
        return {"status": "ok", "scorecard": scorecard.to_dict()}

    # ── DDE Developer Delight Runtime (§73) ──────────────────────────────────

    from venruk.product.delight import DelightPolicy, get_delight_runtime
    from venruk.product.delight.guardrails import GuardrailRejection

    @app.post("/v1/api/product/delight/experience")
    async def post_product_delight_experience(request: Request) -> dict[str, Any]:
        _require_product("product.delight")
        body = await request.json()
        kind = str(body.get("kind", "wrapped"))
        policy = DelightPolicy.from_dict(body.get("policy"))
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        try:
            experience = get_delight_runtime(project_root=root).generate(ws, kind, policy=policy)
        except GuardrailRejection as exc:
            return {"status": "rejected", "stage": exc.stage.value, "reason": exc.reason}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        return {"status": "ok", "experience": experience}
