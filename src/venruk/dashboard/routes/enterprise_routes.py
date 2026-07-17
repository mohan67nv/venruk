"""Enterprise platform and organization /v1/api routes."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request

from venruk.dashboard.routes.common import _parse_tenant_config, _require_domain
from venruk.intelligence.organization import OrganizationIntelligence


def register_enterprise_routes(
    app: FastAPI,
    root: Path,
    org: OrganizationIntelligence,
    enterprise_coordinator: Any,
    policy_compiler: Any,
) -> None:
    _org = org
    _enterprise = enterprise_coordinator
    _policy_compiler = policy_compiler

    from venruk.dashboard.enterprise import resolve_identity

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

    # ── Organization (Team+ tier) ────────────────────────────────────────────

    @app.get("/v1/api/organization/health")
    async def get_org_health(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        org_id = x_venruk_tenant or tenant.tenant_id
        teams, _ = await _org.list_teams()
        if not teams:
            teams = _org.teams_from_fleet(root, org_id)
        anomalies = await _org.list_anomalies()
        summary = _org.health_summary(teams)
        summary_dict = summary.to_dict()
        summary_dict["open_anomalies"] = len(anomalies)
        return {"status": "ok", "health": summary_dict}

    @app.get("/v1/api/organization/teams")
    async def list_org_teams(
        cursor: str | None = None,
        limit: int = 20,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        teams, next_cursor = await _org.list_teams(cursor=cursor, limit=limit)
        org_id = x_venruk_tenant or tenant.tenant_id
        if not teams:
            teams = _org.teams_from_fleet(root, org_id)
        return {
            "status": "ok",
            "teams": [t.to_dict() for t in teams],
            "next_cursor": next_cursor,
        }

    @app.get("/v1/api/organization/ownership")
    async def get_org_ownership(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        org_id = x_venruk_tenant or tenant.tenant_id
        ownership = _org.ownership_from_fleet(root, org_id)
        return {"status": "ok", "ownership": ownership}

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

    # ── Y36: Policies (Team+ tier) ────────────────────────────────────────────

    from venruk.governance.natural_language import PolicyDraft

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
