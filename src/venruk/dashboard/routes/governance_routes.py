"""Governance BFF — domain-scoped policies + suppressions (P-06 H-05…H-06)."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request

from venruk.dashboard.routes.common import _parse_tenant_config, _require_domain
from venruk.governance.domain_policy import DomainPolicyEngine
from venruk.governance.suppressions import SuppressionStore
from venruk.platform.tier_gate import Tier


def _require_min_tier(tenant_tier: Tier, minimum: Tier) -> None:
    order = [
        Tier.COMMUNITY,
        Tier.FREE,
        Tier.PRO,
        Tier.TEAM,
        Tier.BUSINESS,
        Tier.ENTERPRISE,
    ]
    if order.index(tenant_tier) < order.index(minimum):
        raise HTTPException(
            status_code=403,
            detail={
                "type": "https://venruk.dev/errors/tier-required",
                "title": "Tier upgrade required",
                "status": 403,
                "detail": f"This governance surface requires tier {minimum.value}+.",
            },
        )


def register_governance_routes(app: FastAPI, project_root: Path | str) -> None:
    root = Path(project_root).resolve()
    policy_engine = DomainPolicyEngine(root)
    suppression_store = SuppressionStore(root)

    @app.get("/v1/api/governance/policies")
    def list_governance_policies(
        repo_id: str | None = None,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        _require_min_tier(tenant.tier, Tier.BUSINESS)
        org_id = x_venruk_tenant or tenant.tenant_id
        policies = policy_engine.list_policies(org_id, repo_id=repo_id)
        return {"status": "ok", "policies": [record.to_dict() for record in policies]}

    @app.post("/v1/api/governance/policies")
    async def create_governance_policy(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
        x_venruk_subject: str | None = Header(default=None, alias="X-Venruk-Subject"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        _require_min_tier(tenant.tier, Tier.BUSINESS)
        org_id = x_venruk_tenant or tenant.tenant_id
        body = await request.json()
        repo_id = body.get("repo_id")
        record = policy_engine.create_policy(
            org_id=org_id,
            repo_id=str(repo_id) if repo_id else None,
            rule_id=str(body.get("rule_id", "custom-rule")),
            description=str(body.get("description", "")),
            block_reachable_critical=bool(body.get("block_reachable_critical", False)),
            max_stale_days=body.get("max_stale_days"),
            enabled=bool(body.get("enabled", True)),
        )
        return {
            "status": "ok",
            "policy": record.to_dict(),
            "actor": x_venruk_subject or "anonymous",
        }

    @app.post("/v1/api/governance/policies/test")
    async def test_governance_policy(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        _require_min_tier(tenant.tier, Tier.BUSINESS)
        org_id = x_venruk_tenant or tenant.tenant_id
        body = await request.json()
        repo_id = body.get("repo_id")
        scan_payload = body.get("scan") or {}
        findings = scan_payload.get("findings") or []

        class _Finding:
            def __init__(self, payload: dict[str, Any]) -> None:
                self.id = str(payload.get("id", "finding-1"))
                severity = payload.get("severity", "high")
                self.severity = type("Sev", (), {"value": severity})()

        class _Scan:
            def __init__(self, payload: dict[str, Any]) -> None:
                self.findings = [_Finding(item) for item in findings]
                self.metadata = payload.get("metadata") or {}

        custom_rule = body.get("rule")
        if custom_rule:
            policy_engine.create_policy(
                org_id=org_id,
                repo_id=str(repo_id) if repo_id else None,
                rule_id=str(custom_rule.get("rule_id", "preview-rule")),
                description=str(custom_rule.get("description", "Preview rule")),
                block_reachable_critical=bool(custom_rule.get("block_reachable_critical", False)),
                max_stale_days=custom_rule.get("max_stale_days"),
            )

        evaluations = policy_engine.evaluate_scan(
            org_id=org_id,
            repo_id=str(repo_id) if repo_id else None,
            scan_result=_Scan(scan_payload),
            last_scan=datetime.now(UTC),
        )
        verdict = policy_engine.overall_verdict(evaluations)
        return {
            "status": "ok",
            "verdict": verdict.value,
            "evaluations": [
                {
                    "verdict": item.verdict.value,
                    "rule_id": item.rule_id,
                    "message": item.message,
                }
                for item in evaluations
            ],
        }

    @app.get("/v1/api/governance/suppressions")
    def list_suppressions(
        repo_id: str | None = None,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        _require_min_tier(tenant.tier, Tier.TEAM)
        org_id = x_venruk_tenant or tenant.tenant_id
        suppressions = suppression_store.list_for_org(org_id, repo_id=repo_id)
        return {"status": "ok", "suppressions": [item.to_dict() for item in suppressions]}

    @app.post("/v1/api/governance/suppressions")
    async def create_suppression(
        request: Request,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
        x_venruk_subject: str | None = Header(default=None, alias="X-Venruk-Subject"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        _require_min_tier(tenant.tier, Tier.TEAM)
        org_id = x_venruk_tenant or tenant.tenant_id
        body = await request.json()
        rule_id = str(body.get("rule_id", "")).strip()
        reason = str(body.get("reason", "")).strip()
        if not rule_id or not reason:
            raise HTTPException(status_code=400, detail="rule_id and reason are required")
        record = suppression_store.create(
            org_id=org_id,
            repo_id=str(body.get("repo_id")) if body.get("repo_id") else None,
            rule_id=rule_id,
            reason=reason,
            created_by=x_venruk_subject or "anonymous",
            expires_at=body.get("expires_at"),
        )
        return {"status": "ok", "suppression": record.to_dict()}

    @app.delete("/v1/api/governance/suppressions/{suppression_id}")
    def delete_suppression(
        suppression_id: str,
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        _require_domain("organization", tenant)
        _require_min_tier(tenant.tier, Tier.TEAM)
        org_id = x_venruk_tenant or tenant.tenant_id
        updated = suppression_store.deactivate(suppression_id, org_id)
        if updated is None:
            raise HTTPException(status_code=404, detail="Suppression not found")
        return {"status": "ok", "suppression": updated.to_dict()}
