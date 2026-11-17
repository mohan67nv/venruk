"""Account entitlements BFF — tier, trial, ghost features."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Header

from venruk.platform.account_state import AccountStateStore, resolve_effective_entitlements
from venruk.platform.entitlements import get_tier_entitlements, load_manifest
from venruk.dashboard.routes.common import _parse_tenant_config


def register_account_entitlements_routes(app: FastAPI) -> None:
    store = AccountStateStore()

    @app.get("/v1/api/account/entitlements")
    def get_account_entitlements(
        x_venruk_subject: str | None = Header(default=None, alias="X-Venruk-Subject"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        subject = x_venruk_subject or "developer@local"
        tenant_id = x_venruk_tenant or "default"
        record = store.load(subject, tenant_id)
        payload = resolve_effective_entitlements(record, header_tier=x_venruk_tier)
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        manifest = load_manifest()
        return {
            "status": "ok",
            "subject": subject,
            "tenant_id": tenant_id,
            **payload,
            "manifest_version": manifest.get("version"),
            "pricing": manifest.get("pricing"),
            "product_label": manifest.get("product_label"),
            "header_tier": tenant.tier.value,
        }

    @app.post("/v1/api/account/feature-usage")
    def post_feature_usage(
        body: dict[str, Any],
        x_venruk_subject: str | None = Header(default=None, alias="X-Venruk-Subject"),
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
    ) -> dict[str, Any]:
        subject = x_venruk_subject or "developer@local"
        tenant_id = x_venruk_tenant or "default"
        feature = str(body.get("feature", "")).strip()
        if not feature:
            return {"status": "error", "detail": "feature required"}
        record = store.touch_feature(subject, tenant_id, feature)
        return {
            "status": "ok",
            "feature": feature,
            "billing_tier": record.billing_tier,
        }

    @app.get("/v1/api/account/manifest")
    def get_entitlements_manifest() -> dict[str, Any]:
        manifest = load_manifest()
        return {"status": "ok", "manifest": manifest}

    @app.get("/v1/api/account/tier-catalog")
    def get_tier_catalog() -> dict[str, Any]:
        manifest = load_manifest()
        tiers = manifest.get("tiers", {})
        return {
            "status": "ok",
            "tiers": {name: get_tier_entitlements(name).to_dict() for name in tiers},
        }

    @app.post("/v1/api/account/billing/sync")
    def post_billing_sync(
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        from venruk.platform.billing import StripeBillingAdapter, resolve_billing_meter

        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        meter = resolve_billing_meter()
        if not isinstance(meter, StripeBillingAdapter):
            return {"status": "skipped", "reason": "billing provider is not stripe"}
        payload = meter.sync_deferred_events()
        payload["tenant_tier"] = tenant.tier.value
        return {"status": "ok", **payload}
