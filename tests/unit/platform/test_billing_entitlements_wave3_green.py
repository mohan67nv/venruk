"""P-06 Wave 3 — metered entitlement guard + stripe sync (H-09/H-10)."""

from __future__ import annotations

import json
import os

from venruk.platform.billing import JsonlBillingMeter, MeteredJobEvent, StripeBillingAdapter
from venruk.platform.tier_gate import MeteredEntitlementGuard, TenantConfig, Tier


def test_metered_guard_blocks_free_tier_fleet_scan() -> None:
    guard = MeteredEntitlementGuard()
    tenant = TenantConfig(tier=Tier.FREE)
    assert guard.can_record_metered_job(tenant, "fleet.scan") is False
    assert guard.can_record_metered_job(tenant, "workspace.build") is False


def test_metered_guard_allows_pro_tier_fleet_scan() -> None:
    guard = MeteredEntitlementGuard()
    tenant = TenantConfig(tier=Tier.PRO)
    assert guard.can_record_metered_job(tenant, "fleet.scan") is True


def test_stripe_sync_flushes_deferred_events(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("STRIPE_SECRET_KEY", raising=False)
    path = tmp_path / "billing.jsonl"
    meter = JsonlBillingMeter(path)
    deferred = StripeBillingAdapter(stripe_secret_key=None, fallback=meter)
    deferred.record_job(MeteredJobEvent("tenant-a", "fleet.scan", "job-1", "succeeded"))
    adapter = StripeBillingAdapter(stripe_secret_key="sk_test_example", fallback=meter)
    result = adapter.sync_deferred_events()
    assert result["synced"] == 1
    payload = json.loads(path.read_text(encoding="utf-8").strip())
    assert payload["stripe_sync"] == "synced"
