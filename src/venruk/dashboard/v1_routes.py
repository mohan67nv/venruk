"""
Y34 — /v1/api/* BFF routes: Org · Prediction · Business · Threat · Memory ·
Personalization · Intent · Compose.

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
from venruk.intelligence.memory_store import EngineeringMemoryStore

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
    _memory = EngineeringMemoryStore(root)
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

    # ── Compose ───────────────────────────────────────────────────────────────

    @app.get("/v1/api/workspace/compose")
    def get_adaptive_compose(
        mode: str = "engineering",
        query: str = "",
        actor: str = "anonymous",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        gate = TierFeatureGate()
        intent = _intent_clf.classify(query=query, current_mode=mode)
        prefs = _personalization.get(actor, tenant.tenant_id)
        return {
            "status": "ok",
            "mode": mode,
            "composition_strategy": "adaptive" if gate.is_adaptive_composition(tenant) else "static",
            "intent": intent.to_dict(),
            "personalization": prefs.to_dict(),
            "widget_boost": intent.widget_boost,
            "pinned_widgets": prefs.pinned_widgets,
            "dismissed_widgets": prefs.dismissed_widgets,
        }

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
