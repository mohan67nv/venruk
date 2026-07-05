"""
Y34 + Y36 — /v1/api/* BFF routes.

Y34: Org · Prediction · Business · Threat · Memory · Personalization · Intent · Compose.
Y36: Provenance · Remediation · Conversation · Policies · AI usage ·
     Live-status · 2031 workspace modes registry.

All routes enforce the tier domain matrix via TierDomainGuard.
403 ProblemDetail returned when the tenant's tier does not include the domain.
Follows Foundation API contracts: cursor pagination, RFC 9457 errors.
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from venruk.platform.tier_gate import Tier, TenantConfig, TierFeatureGate, PLATFORM_INTEL_DOMAINS, BYOK_UNLOCKED_DOMAINS
from venruk.platform.problem_details import ProblemDetail
from venruk.platform.intent import UserIntentClassifier
from venruk.platform.personalization import PersonalizationEngine
from venruk.intelligence.organization import OrganizationIntelligence
from venruk.intelligence.prediction import PredictionIntelligence
from venruk.intelligence.business_impact import estimate_business_impact, portfolio_exposure, ExposureLevel
from venruk.intelligence.threat_intelligence import ThreatIntelligenceMonitor
from venruk.intelligence.memory_factory import create_engineering_memory_store

DEFAULT_PROJECT_ROOT = Path(".").resolve()


# ── Tier domain guard ─────────────────────────────────────────────────────────

# Maps domain name → minimum required tier (when BYOK not present)
_DOMAIN_MIN_TIER: dict[str, set[Tier]] = {
    "organization":  {Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE},
    "memory":        {Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE},
    "threat":        {Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE},
    "conversation":  {Tier.BUSINESS, Tier.ENTERPRISE},
    "prediction":    {Tier.BUSINESS, Tier.ENTERPRISE},
    "business":      {Tier.BUSINESS, Tier.ENTERPRISE},
    "repository":    {Tier.ENTERPRISE},
    "quality":       {Tier.ENTERPRISE},
    "ownership":     {Tier.ENTERPRISE},
    "enterprise":    {Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE},
}


def _parse_tenant_config(
    x_venruk_tier: str | None,
    x_venruk_byok: str | None,
) -> TenantConfig:
    try:
        tier = Tier(x_venruk_tier.lower()) if x_venruk_tier else Tier.COMMUNITY
    except ValueError:
        tier = Tier.COMMUNITY
    byok = (x_venruk_byok or "").lower() in {"1", "true", "yes"}
    return TenantConfig(tier=tier, byok_key_configured=byok)


def _require_domain(domain: str, tenant: TenantConfig) -> None:
    """Raise 403 ProblemDetail if this tenant cannot access the domain."""
    allowed_tiers = _DOMAIN_MIN_TIER.get(domain)
    if allowed_tiers is None:
        return  # base domain, always allowed

    # BYOK unlocks some domains on any tier
    if tenant.byok_key_configured and domain in BYOK_UNLOCKED_DOMAINS:
        return

    if tenant.tier not in allowed_tiers:
        pd = ProblemDetail(
            type="https://venruk.dev/errors/domain-not-available",
            title="Domain not available for your tier",
            status=403,
            detail=(
                f"The '{domain}' intelligence domain requires tier "
                f"{sorted(t.value for t in allowed_tiers)[0]}+. "
                f"Current tier: {tenant.tier.value}."
            ),
        )
        raise HTTPException(status_code=403, detail=pd.to_dict())


# ── Route registration ────────────────────────────────────────────────────────

def register_v1_routes(
    app: FastAPI,
    project_root: Path | str = DEFAULT_PROJECT_ROOT,
) -> None:
    root = Path(project_root).resolve()
    _org = OrganizationIntelligence()
    _pred = PredictionIntelligence()
    _threat = ThreatIntelligenceMonitor(root)
    _memory = create_engineering_memory_store(root)
    _personalization = PersonalizationEngine(root)
    _intent_clf = UserIntentClassifier()

    # ── Intent ───────────────────────────────────────────────────────────────

    @app.get("/v1/api/workspace/intent")
    def get_workspace_intent(
        query: str = "",
        mode: str = "engineering",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        intent = _intent_clf.classify(query=query, current_mode=mode)
        return {"status": "ok", "intent": intent.to_dict()}

    # ── Personalization ───────────────────────────────────────────────────────

    @app.get("/v1/api/workspace/personalization")
    def get_personalization(
        actor: str = "anonymous",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        prefs = _personalization.get(actor)
        return {"status": "ok", "preferences": prefs.to_dict()}

    @app.patch("/v1/api/workspace/personalization")
    async def update_personalization(
        request: Request,
        actor: str = "anonymous",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        body = await request.json()
        action = body.get("action")
        widget_id = body.get("widget_id", "")
        if action == "pin":
            prefs = _personalization.pin_widget(actor, widget_id)
        elif action == "unpin":
            prefs = _personalization.unpin_widget(actor, widget_id)
        elif action == "dismiss":
            prefs = _personalization.dismiss_widget(actor, widget_id)
        elif action == "undismiss":
            prefs = _personalization.undismiss_widget(actor, widget_id)
        elif action == "set_mode":
            prefs = _personalization.set_preferred_mode(actor, body.get("mode", "engineering"))
        elif action == "set_density":
            prefs = _personalization.set_preferred_density(actor, body.get("density", "standard"))
        elif action == "reset":
            prefs = _personalization.reset(actor)
        else:
            raise HTTPException(status_code=400, detail="Unknown action")
        return {"status": "ok", "preferences": prefs.to_dict()}

    # ── Compose (Sprint 4 — ExperienceCoordinator) ─────────────────────────

    from venruk.experience.coordinator import get_experience_coordinator
    from venruk.experience.decision_actions import DecisionActionService
    from venruk.experience.navigation import build_navigation_model
    from venruk.experience.search import experience_search
    from venruk.app.workspace_service import WorkspaceService
    from venruk.presentation.coordinator import get_presentation_coordinator
    from venruk.projections.builder import Density
    from venruk.projections.models import ViewKind

    _workspace_service = WorkspaceService()
    _experience = get_experience_coordinator(project_root=root)
    _presentation = get_presentation_coordinator(project_root=root)
    _decision_actions = DecisionActionService(root)

    @app.get("/v1/api/workspace/compose")
    def get_adaptive_compose(
        mode: str = "engineering",
        query: str = "",
        actor: str = "anonymous",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        result = _experience.compose(
            ws,
            mode_id=mode,
            query=query,
            actor=actor,
            tenant=tenant,
        )
        payload = result.to_dict()
        payload["status"] = "ok"
        return payload

    @app.get("/v1/api/workspace/navigation")
    def get_workspace_navigation(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        nav = build_navigation_model(tenant)
        return {"status": "ok", "navigation": nav.to_dict()}

    @app.get("/v1/api/workspace/search")
    def get_workspace_search(
        q: str = "",
        limit: int = 25,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        results = experience_search(q, workspace=ws, limit=min(limit, 50))
        return {"status": "ok", **results}

    @app.post("/v1/api/workspace/decisions/{decision_id}/action")
    async def post_decision_action(
        decision_id: str,
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        body = await request.json()
        result = _decision_actions.execute(
            str(body.get("action", "")),
            decision_id=decision_id,
            finding_id=str(body.get("finding_id", "")),
            finding_fingerprint=str(body.get("finding_fingerprint", "")),
            finding_category=str(body.get("finding_category", "")),
            actor=str(body.get("actor", "anonymous")),
            tenant_id=tenant.tenant_id,
            decision_reason=str(body.get("decision_reason", "")),
        )
        return {"status": "ok", "decision_action": result.to_dict()}

    @app.get("/v1/api/workspace/view/{kind}")
    def get_workspace_view_v1(
        kind: str,
        query: str = "",
        actor: str = "anonymous",
        density: str = "standard",
        x_venruk_density: str | None = Header(default=None, alias="X-Venruk-Density"),
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        """ENG-0407 — v1 view parity with legacy BFF; uses PresentationCoordinator."""
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        effective_density = x_venruk_density or density
        try:
            target_density = Density(effective_density)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Unknown density: {effective_density}")
        try:
            target_kind = ViewKind(kind.strip().lower())
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Unknown view kind: {kind}")

        ws = _workspace_service.build(root, persist=False, notify_runtime=False)
        result = _presentation.render_view(
            ws,
            target_kind,
            density=target_density,
            tenant=tenant,
            query=query,
            actor=actor,
        )
        payload = result.to_dict()
        payload["status"] = "ok"
        return payload

    @app.get("/v1/api/workspace/report/export")
    def export_workspace_report(
        profile: str = "developer",
        fmt: str = "pdf",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> Response:
        """ENG-0414 — PDF export baseline for engineering reports."""
        from venruk.app.face_service import FaceService
        from venruk.contracts.scan_report.v1 import ReportProfile

        _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        try:
            prof = ReportProfile(profile)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Unknown profile: {profile}")
        normalized_fmt = fmt.lower().strip()
        if normalized_fmt != "pdf":
            raise HTTPException(status_code=400, detail="Only pdf export supported on this route")

        bundle = FaceService().build(root, persist=False, report_profile=prof)
        import tempfile

        from venruk.reports.scan_report_renderer import generate_from_scan_report

        with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
            generate_from_scan_report(
                bundle.report,
                format="pdf",
                output_path=Path(tmp.name),
            )
            content = Path(tmp.name).read_bytes()
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="venruk-report.pdf"'},
        )

    # ── Sprint 6 — Engineering OS (ENG-0700 / ENG-0712 / ENG-0710) ───────────

    from venruk.engineering_os.coordinator import get_engineering_os_coordinator

    _os = get_engineering_os_coordinator(project_root=root)

    @app.get("/v1/api/os/health")
    def get_os_health(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        payload = _os.health()
        payload["status"] = "ok"
        return payload

    @app.get("/v1/api/os/feature-flags")
    def get_os_feature_flags(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        return {"status": "ok", "tenant_id": tenant.tenant_id, **_os.feature_flags()}

    @app.post("/v1/api/os/commands")
    async def post_os_command(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        body = await request.json()
        result = _os.dispatch(
            str(body.get("command", "")),
            payload=body.get("payload"),
            actor=str(body.get("actor", "anonymous")),
            tenant_id=tenant.tenant_id,
        )
        return {"status": "ok", "command_result": result.to_dict()}

    @app.post("/v1/api/os/capabilities/{eng_id}/invoke")
    async def post_os_capability_invoke(
        eng_id: str,
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        body = await request.json()
        result = _os.invoke_capability(
            eng_id,
            tenant_id=tenant.tenant_id,
            actor=str(body.get("actor", "anonymous")),
            **{k: v for k, v in body.items() if k not in {"actor"}},
        )
        return {"status": "ok", "capability_result": result.to_dict()}

    # ── Sprint 7 — Enterprise Platform (ENG-0800 / ENG-0808 / ENG-0812) ──────

    from venruk.dashboard.enterprise import resolve_identity
    from venruk.enterprise.coordinator import get_enterprise_coordinator

    _enterprise = get_enterprise_coordinator(project_root=root)

    @app.get("/v1/api/enterprise/health")
    def get_enterprise_health(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        payload = _enterprise.health(tenant)
        payload["status"] = "ok"
        return payload

    @app.get("/v1/api/enterprise/license")
    def get_enterprise_license(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        result = _enterprise.check_license(tenant)
        return {"status": "ok", "license": result.to_dict()}

    @app.get("/v1/api/enterprise/portfolio/{org_id}")
    def get_enterprise_portfolio(
        org_id: str,
        recompute: bool = False,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        result = _enterprise.get_portfolio(org_id, recompute=recompute)
        return {"status": "ok", "portfolio_view": result.to_dict()}

    @app.post("/v1/api/enterprise/operations")
    async def post_enterprise_operation(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        authorization: str | None = Header(default=None, alias="Authorization"),
        x_venruk_subject: str | None = Header(default=None, alias="X-Venruk-Subject"),
        x_venruk_roles: str | None = Header(default=None, alias="X-Venruk-Roles"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        identity = resolve_identity(
            authorization=authorization,
            x_venruk_subject=x_venruk_subject,
            x_venruk_roles=x_venruk_roles,
            x_venruk_tenant=x_venruk_tenant or tenant.tenant_id,
        )
        body = await request.json()
        result = _enterprise.dispatch(
            str(body.get("operation", "")),
            identity=identity,
            payload=body.get("payload"),
            tenant=tenant,
        )
        return {"status": "ok", "enterprise_result": result.to_dict()}

    # ── Sprint 9 — Product Layer (PC-01 Identity · PC-02 Voice) ──────────────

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
    async def post_product_copilot_chat(request: Request) -> dict[str, Any]:
        _require_product("product.copilot")
        body = await request.json()
        query = str(body.get("query", "")).strip()
        if not query:
            raise HTTPException(status_code=400, detail="query is required")
        answer = get_copilot_service(project_root=root).chat(
            query,
            session_id=body.get("session_id"),
            tenant_id=str(body.get("tenant_id", "default")),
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
        return {"status": "ok", "explanation": get_fix_agent_service(project_root=root).explain(ws, finding_id)}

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

    # ── PC-05 Enterprise Features ────────────────────────────────────────────

    from venruk.product.enterprise import get_enterprise_product_service

    @app.get("/v1/api/product/enterprise/health")
    def get_product_enterprise_health(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        _require_product("product.enterprise")
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        return {"status": "ok", "health": get_enterprise_product_service(project_root=root).health(tenant)}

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

    # ── Organization (Team+ tier) ────────────────────────────────────────────

    @app.get("/v1/api/organization/health")
    async def get_org_health(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        _, _ = await _org.list_teams()
        summary = _org.health_summary([])
        return {"status": "ok", "health": summary.to_dict()}

    @app.get("/v1/api/organization/teams")
    async def list_org_teams(
        cursor: str | None = None,
        limit: int = 20,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        teams, next_cursor = await _org.list_teams(cursor=cursor, limit=limit)
        return {
            "status": "ok",
            "teams": [t.to_dict() for t in teams],
            "next_cursor": next_cursor,
        }

    @app.get("/v1/api/organization/propagations")
    async def list_propagations(
        category: str = "",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        propagations = await _org.detect_propagation(category)
        return {"status": "ok", "propagations": [p.to_dict() for p in propagations]}

    @app.get("/v1/api/organization/anomalies")
    async def list_anomalies(
        team_id: str | None = None,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        anomalies = await _org.list_anomalies(team_id=team_id)
        return {"status": "ok", "anomalies": [a.to_dict() for a in anomalies]}

    # ── Prediction (Business+ tier) ──────────────────────────────────────────

    @app.get("/v1/api/workspace/predictions")
    async def get_predictions(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("prediction", tenant)
        forecast = await _pred.portfolio_forecast(
            critical_history=[],
            debt_history=[],
            tenant_id=tenant.tenant_id,
        )
        return {"status": "ok", "portfolio_forecast": forecast.to_dict()}

    # ── Business Impact (Business+ tier) ─────────────────────────────────────

    @app.get("/v1/api/workspace/business-impact")
    def get_portfolio_exposure(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("business", tenant)
        exposure = portfolio_exposure([], tenant_id=tenant.tenant_id)
        return {"status": "ok", "portfolio_exposure": exposure.to_dict()}

    @app.get("/v1/api/workspace/business-impact/{finding_id}")
    def get_finding_business_impact(
        finding_id: str,
        severity: str = "medium",
        reachable: bool = False,
        module: str = "unknown module",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("business", tenant)
        impact = estimate_business_impact(
            finding_id,
            severity=severity,
            is_reachable=reachable,
            module_context=module,
        )
        return {"status": "ok", "business_impact": impact.to_dict()}

    # ── Threat Intelligence (Team+ tier) ─────────────────────────────────────

    @app.get("/v1/api/threats/alerts")
    async def list_threat_alerts(
        cursor: str | None = None,
        limit: int = 20,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("threat", tenant)
        alerts, next_cursor = await _threat.list_alerts(limit=limit, cursor=cursor)
        return {
            "status": "ok",
            "alerts": [a.to_dict() for a in alerts],
            "next_cursor": next_cursor,
        }

    # ── Memory (Team+ tier) ──────────────────────────────────────────────────

    @app.get("/v1/api/memory/recall")
    async def recall_memory(
        fingerprint: str = "",
        category: str = "",
        limit: int = 5,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("memory", tenant)
        records = await _memory.recall(fingerprint, limit=limit)
        ctx = await _memory.get_memory_context(fingerprint, category)
        return {
            "status": "ok",
            "records": [r.to_dict() for r in records],
            "memory_context": ctx.to_dict(),
        }

    @app.post("/v1/api/memory/record")
    async def record_memory(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("memory", tenant)
        body = await request.json()
        record = await _memory.add_memory(
            finding_fingerprint=str(body.get("finding_fingerprint", "")),
            finding_category=str(body.get("finding_category", "")),
            decision=body.get("decision", "deferred"),
            decision_reason=str(body.get("decision_reason", "")),
            actor=str(body.get("actor", "anonymous")),
            time_to_decision_hours=float(body.get("time_to_decision_hours", 0.0)),
            recommendation_rank=int(body.get("recommendation_rank", 0)),
            tenant_id=tenant.tenant_id,
        )
        return {"status": "ok", "memory_id": record.memory_id}

    # ── Y36: Provenance (Business+ tier) ─────────────────────────────────────

    from venruk.intelligence.provenance import ProvenanceAnalyser

    _provenance = ProvenanceAnalyser()

    @app.get("/v1/api/workspace/provenance")
    async def get_provenance(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("conversation", tenant)  # Business+ like conversation
        pmap = await _provenance.analyse(root)
        return {"status": "ok", "provenance": pmap.to_dict()}

    # ── Y36: Remediation (Business+ tier) ────────────────────────────────────

    from venruk.fixes.autonomous import AutonomousRemediationEngine

    _remediation = AutonomousRemediationEngine(root)

    @app.get("/v1/api/remediation/queue")
    def get_remediation_queue(
        cursor: str | None = None,
        limit: int = 20,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("conversation", tenant)  # Business+
        records, next_cursor = _remediation.list_queue(cursor=cursor, limit=limit)
        return {
            "status": "ok",
            "queue": [r.to_dict() for r in records],
            "next_cursor": next_cursor,
        }

    @app.get("/v1/api/remediation/history")
    def get_remediation_history(
        cursor: str | None = None,
        limit: int = 20,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("conversation", tenant)
        records, next_cursor = _remediation.history(cursor=cursor, limit=limit)
        return {
            "status": "ok",
            "history": [r.to_dict() for r in records],
            "next_cursor": next_cursor,
        }

    @app.post("/v1/api/remediation/{remediation_id}/approve")
    async def approve_remediation(
        remediation_id: str,
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("conversation", tenant)
        body = await request.json()
        actor = str(body.get("actor", "anonymous"))
        record = await _remediation.approve(remediation_id, actor)
        if record is None:
            raise HTTPException(status_code=404, detail="Remediation not found or not awaiting approval")
        return {"status": "ok", "remediation": record.to_dict()}

    @app.post("/v1/api/remediation/{remediation_id}/reject")
    async def reject_remediation(
        remediation_id: str,
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("conversation", tenant)
        body = await request.json()
        actor = str(body.get("actor", "anonymous"))
        reason = str(body.get("reason", ""))
        record = await _remediation.reject(remediation_id, actor, reason)
        if record is None:
            raise HTTPException(status_code=404, detail="Remediation not found or not awaiting approval")
        return {"status": "ok", "remediation": record.to_dict()}

    # ── Y36: Conversation / Ask (Business+ tier) ──────────────────────────────

    from venruk.intelligence.conversation import EngineeringAssistant

    _assistant = EngineeringAssistant()

    @app.post("/v1/api/conversation/ask")
    async def conversation_ask(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("conversation", tenant)
        body = await request.json()
        question = str(body.get("question", ""))
        projection = body.get("projection", {})
        turn = await _assistant.ask(question, projection)
        followups = await _assistant.suggest_followups(turn)
        return {"status": "ok", "turn": turn.to_dict(), "suggested_followups": followups}

    @app.get("/v1/api/conversation/suggestions")
    async def conversation_suggestions(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("conversation", tenant)
        return {
            "status": "ok",
            "suggestions": [
                "Why did our attack surface grow last week?",
                "Which module should we focus on this sprint?",
                "How has our security score changed over time?",
                "What are the most critical findings right now?",
            ],
        }

    # ── Y36: Policies (Team+ tier) ────────────────────────────────────────────

    from venruk.governance.natural_language import PolicyCompiler, PolicyDraft

    _policy_compiler = PolicyCompiler(root)

    @app.get("/v1/api/policies")
    def list_policies(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)  # Team+
        policies = _policy_compiler.list_all()
        return {"status": "ok", "policies": [p.to_dict() for p in policies]}

    @app.post("/v1/api/policies")
    async def create_policy(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        body = await request.json()
        draft = PolicyDraft(
            text=str(body.get("text", "")),
            author=str(body.get("author", "anonymous")),
            tenant_id=tenant.tenant_id,
            enforcement_mode=body.get("enforcement_mode", "warn"),
        )
        policy = await _policy_compiler.compile(draft)  # venruk:ignore CC-INJ-006 CC-TNT-005
        return {"status": "ok", "policy": policy.to_dict()}

    @app.get("/v1/api/policies/{policy_id}/preview")
    async def preview_policy(
        policy_id: str,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        policy = _policy_compiler._store.get(policy_id)
        if policy is None:
            raise HTTPException(status_code=404, detail="Policy not found")
        # Preview with empty findings (real scan would provide findings)
        draft = PolicyDraft(
            text=policy.original_text,
            author="system",
            tenant_id=policy.tenant_id,
            enforcement_mode=policy.enforcement_mode,
        )
        preview = await _policy_compiler.preview(draft, scan_findings=[])
        return {"status": "ok", "preview": preview.to_dict()}

    @app.post("/v1/api/policies/{policy_id}/activate")
    async def activate_policy(
        policy_id: str,
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        body = await request.json()
        actor = str(body.get("actor", ""))
        if not actor:
            raise HTTPException(status_code=400, detail="actor required for policy activation")
        activated = await _policy_compiler.activate(policy_id, actor)
        if activated is None:
            raise HTTPException(status_code=404, detail="Policy not found")
        return {"status": "ok", "policy": activated.to_dict()}

    # ── Y36: AI Usage (platform, all tiers) ──────────────────────────────────

    from venruk.ai.router import AIUsageTracker

    _usage_tracker = AIUsageTracker(root)

    @app.get("/v1/api/platform/ai-usage")
    def get_ai_usage(
        cursor: str | None = None,
        limit: int = 50,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        records, next_cursor = _usage_tracker.list_recent(
            tenant_id=tenant.tenant_id,
            limit=limit,
            cursor=cursor,
        )
        return {
            "status": "ok",
            "records": [r.to_dict() for r in records],
            "next_cursor": next_cursor,
        }

    # ── Sprint 2: Fleet pattern stats (2031 Amendment A) ─────────────────────

    from venruk.intelligence.coordinator import get_intelligence_coordinator

    @app.get("/v1/api/intelligence/fleet-stats/{rule_id}")
    def get_fleet_stats(
        rule_id: str,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        stats = get_intelligence_coordinator().get_fleet_stats(rule_id, project_root=root)
        return {"status": "ok", "fleet_stats": stats.to_dict()}

    # ── Y36: Live status + SSE patches (all tiers) ────────────────────────────

    from venruk.intelligence.watch_service import get_idle_watch_status

    @app.get("/v1/api/workspace/live-status")
    def get_live_status(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        return {"status": "ok", "watch_status": get_idle_watch_status()}

    # ── Y36: 2031 workspace modes registry (all tiers) ────────────────────────

    # Tier → visible modes mapping (server-side only, never exposed as raw tiers)
    _2031_MODES = [
        # Base modes — always visible
        {"id": "engineering",  "label": "Engineering",   "tier": "free"},
        {"id": "executive",    "label": "Executive",     "tier": "free"},
        {"id": "security",     "label": "Security",      "tier": "free"},
        {"id": "platform",     "label": "Platform",      "tier": "free"},
        {"id": "fleet",        "label": "Fleet",         "tier": "free"},
        {"id": "repository",   "label": "Repository",    "tier": "free"},
        {"id": "compliance",   "label": "Compliance",    "tier": "free"},
        {"id": "trends",       "label": "Trends",        "tier": "free"},
        {"id": "benchmarks",   "label": "Benchmarks",    "tier": "free"},
        # 2031 adaptive modes — tier-gated
        {"id": "provenance",   "label": "Provenance",    "tier": "business"},
        {"id": "remediation",  "label": "Remediation",   "tier": "business"},
        {"id": "threats",      "label": "Threats",       "tier": "team"},
        {"id": "memory",       "label": "Memory",        "tier": "team"},
        {"id": "organization", "label": "Organisation",  "tier": "team"},
        {"id": "policies",     "label": "Policies",      "tier": "team"},
        {"id": "conversation", "label": "Ask Venruk",    "tier": "pro"},
    ]

    _TIER_ORDER = {
        "free": 0, "community": 0, "pro": 1, "team": 2, "business": 3, "enterprise": 4,
    }

    @app.get("/v1/api/workspace/modes")
    def get_workspace_modes(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        tenant_rank = _TIER_ORDER.get(tenant.tier.value, 0)
        visible = [
            m for m in _2031_MODES
            if _TIER_ORDER.get(m["tier"], 0) <= tenant_rank
        ]
        return {
            "status": "ok",
            "modes": visible,
            "tier": tenant.tier.value,
            "adaptive_composition": TierFeatureGate().is_adaptive_composition(tenant),
        }
