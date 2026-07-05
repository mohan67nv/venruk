"""Phase 11.8 — capability packs + enterprise analytics with gen6 flag."""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from venruk.enterprise.analytics import EnterpriseAnalytics
from venruk.enterprise.capability_packs import CapabilityPackRuntime, reset_capability_pack_runtime
from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.fleet.materialized_store import MaterializedFleetStore, MaterializedRepoSummary
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.platform.tier_gate import TenantConfig, Tier


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_capability_pack_runtime()
    reset_eng_capability_registry()
    yield
    reset_capability_pack_runtime()
    reset_eng_capability_registry()


@pytest.fixture
def _gen6_enabled(monkeypatch) -> FeatureFlagsRuntime:
    monkeypatch.setenv("VENRUK_FF_GEN6_CAPABILITY_PACKS", "true")
    monkeypatch.setenv("VENRUK_FF_GEN6_ANALYTICS", "true")
    return FeatureFlagsRuntime()


def test_capability_packs_resolve_for_enterprise_tenant(_gen6_enabled) -> None:
    runtime = CapabilityPackRuntime(flags=_gen6_enabled)
    tenant = TenantConfig(tenant_id="ent-1", tier=Tier.ENTERPRISE)
    resolved = runtime.resolve_for_tenant(tenant)
    assert len(resolved) == 5
    assert all("entitlement" in p for p in resolved)
    ids = runtime.enabled_eng_ids(tenant)
    assert "ENG-0800" in ids


def test_enterprise_analytics_with_gen6_flag(tmp_path: Path, _gen6_enabled) -> None:
    store = MaterializedFleetStore(tmp_path)
    now = datetime.now(UTC).isoformat()
    store.upsert_repo(
        MaterializedRepoSummary(
            org_id="org-1",
            repo_id="r1",
            computed_at=now,
            status="current",
            error=None,
            staleness_policy="default",
            health_score=88.0,
            critical_count=1,
            trend_7d=0.0,
            last_scan_id="s1",
        )
    )
    analytics = EnterpriseAnalytics(tmp_path, flags=_gen6_enabled)
    assert analytics.enabled is True
    report = analytics.organization_report("org-1", tenant_id="org-1")
    assert report["eng_id"] == "ENG-0813"
    assert report["portfolio"]["repo_count"] == 1
