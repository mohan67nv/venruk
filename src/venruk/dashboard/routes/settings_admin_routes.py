"""P-08 Wave 2 — settings admin BFF (M021, M030–M034, M037)."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Response

from venruk.dashboard.routes.common import _parse_tenant_config, _require_domain
from venruk.integrations.webhooks import WebhookRegistry
from venruk.platform.entitlements import get_tier_entitlements
from venruk.platform.tier_gate import Tier
from venruk.trust.audit import read_audit_events
from venruk.trust.scopes import ROLE_SCOPES, Scope


def _require_min_tier(tenant_tier: Tier, minimum: Tier) -> None:
    order = [Tier.COMMUNITY, Tier.FREE, Tier.PRO, Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE]
    if order.index(tenant_tier) < order.index(minimum):
        raise HTTPException(
            status_code=403,
            detail={
                "type": "https://venruk.dev/errors/tier-required",
                "title": "Tier upgrade required",
                "status": 403,
                "detail": f"Settings admin requires tier {minimum.value}+.",
            },
        )


def register_settings_admin_routes(app: FastAPI, project_root: Path | str) -> None:
    root = Path(project_root).resolve()
    audit_log = root / ".venruk" / "store" / "audit.jsonl"
    webhook_registry = WebhookRegistry(root / ".venruk" / "store" / "webhooks.json")

    @app.get("/v1/api/enterprise/licensing")
    def get_enterprise_licensing(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        _require_min_tier(tenant.tier, Tier.TEAM)
        entitlements = get_tier_entitlements(tenant.tier.value)
        return {
            "status": "ok",
            "billing_tier": entitlements.billing_tier,
            "usage": {
                "ai_ask_monthly_limit": entitlements.ai_ask_monthly,
                "repos_max": entitlements.repos_max,
                "face_modes_max": entitlements.face_modes_max,
            },
            "features": entitlements.to_dict(),
            "stripe_portal_url": None,
        }

    @app.get("/v1/api/trust/scopes")
    def list_trust_scopes(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        _require_min_tier(tenant.tier, Tier.BUSINESS)
        roles = {
            role: sorted(scope.value for scope in scopes)
            for role, scopes in ROLE_SCOPES.items()
        }
        return {"status": "ok", "roles": roles, "scopes": [scope.value for scope in Scope]}

    @app.get("/v1/api/trust/audit")
    def list_trust_audit(
        limit: int = 50,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        _require_min_tier(tenant.tier, Tier.BUSINESS)
        org_id = x_venruk_tenant or tenant.tenant_id
        events = read_audit_events(audit_log, tenant_id=org_id, limit=limit)
        return {"status": "ok", "events": events, "count": len(events)}

    @app.get("/v1/api/trust/audit/export")
    def export_trust_audit(
        format: str = "json",
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> Response:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        _require_min_tier(tenant.tier, Tier.BUSINESS)
        org_id = x_venruk_tenant or tenant.tenant_id
        events = read_audit_events(audit_log, tenant_id=org_id, limit=500)
        if format == "csv":
            buffer = io.StringIO()
            if events:
                writer = csv.DictWriter(buffer, fieldnames=sorted(events[0].keys()))
                writer.writeheader()
                writer.writerows(events)
            return Response(content=buffer.getvalue(), media_type="text/csv")
        return Response(
            content=json.dumps({"events": events}, indent=2),
            media_type="application/json",
        )

    @app.get("/v1/api/integrations/catalog")
    def integrations_catalog(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        _require_min_tier(tenant.tier, Tier.TEAM)
        return {
            "status": "ok",
            "integrations": [
                {"id": "github-app", "label": "GitHub App", "status": "available"},
                {"id": "slack", "label": "Slack", "status": "beta"},
                {"id": "jira", "label": "Jira", "status": "planned"},
                {"id": "siem", "label": "SIEM export", "status": "available"},
            ],
        }

    @app.get("/v1/api/integrations/webhooks")
    def list_integration_webhooks(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        _require_min_tier(tenant.tier, Tier.TEAM)
        org_id = x_venruk_tenant or tenant.tenant_id
        hooks = webhook_registry.list_webhooks(org_id)
        return {"status": "ok", "webhooks": [hook.to_dict() for hook in hooks]}

    @app.get("/v1/api/trust/api-keys")
    def list_api_keys(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        _require_min_tier(tenant.tier, Tier.BUSINESS)
        return {
            "status": "ok",
            "api_keys": [],
            "rotation_policy_days": 90,
            "note": "Portal-managed keys ship post-GA; JWT/OIDC preferred at GA.",
        }

    @app.get("/v1/api/auth/sso/config")
    def get_sso_admin_config(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        _require_min_tier(tenant.tier, Tier.BUSINESS)
        from venruk.saas.oidc_production import production_oidc_profile

        return {
            "status": "ok",
            "tenant_id": x_venruk_tenant or tenant.tenant_id,
            "protocol": "oidc",
            "saml_status": "post-ga",
            "production_profile": production_oidc_profile(),
        }

    @app.get("/v1/api/enterprise/compliance/posture")
    def get_compliance_posture(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("enterprise", tenant)
        _require_min_tier(tenant.tier, Tier.BUSINESS)
        from venruk.governance.policy_packs.loader import default_soc2_readiness_pack
        from venruk.trust.sso_security_checklist import sso_security_report

        sso = sso_security_report(repo_root=root)
        return {
            "status": "ok",
            "mode": "compliance",
            "sso_security": sso,
            "policy_pack": default_soc2_readiness_pack(),
            "audit_export": "/v1/api/trust/audit/export",
        }
