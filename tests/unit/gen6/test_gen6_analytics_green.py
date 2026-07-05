"""Sprint 10+ Gen6 — Experience Analytics (ENG-0311) + Enterprise Analytics (ENG-0813).

All Gen6 analytics is gated behind the ``gen6_analytics`` feature flag (default OFF).
No federated learning / autonomous evolution is implemented here.
"""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.enterprise.analytics import EnterpriseAnalytics
from venruk.experience.analytics import ExperienceAnalytics
from venruk.fleet.materialized_store import MaterializedFleetStore, MaterializedRepoSummary
from venruk.platform.analytics_core import AnalyticsStore, _hash_actor


@pytest.fixture
def _enabled(monkeypatch):
    monkeypatch.setenv("VENRUK_FF_GEN6_ANALYTICS", "true")
    return FeatureFlagsRuntime()


def test_flag_default_off() -> None:
    assert FeatureFlagsRuntime().is_enabled("gen6_analytics") is False


def test_analytics_core_hashes_actor_no_pii(tmp_path: Path) -> None:
    store = AnalyticsStore(tmp_path, domain="experience")
    event = store.record("identity.viewed", tenant_id="t1", actor="alice@example.com")
    # raw email never stored
    assert "alice@example.com" not in str(event.to_dict())
    assert event.actor_hash.startswith("actor_")
    assert event.actor_hash == _hash_actor("alice@example.com")


def test_analytics_core_aggregates(tmp_path: Path) -> None:
    store = AnalyticsStore(tmp_path, domain="experience")
    store.record("identity.viewed", tenant_id="t1", actor="a")
    store.record("identity.viewed", tenant_id="t1", actor="b")
    store.record("roast.generated", tenant_id="t1", actor="a")
    agg = store.aggregate(tenant_id="t1")
    assert agg["event_count"] == 3
    assert agg["unique_actors"] == 2
    assert agg["by_kind"]["identity.viewed"] == 2.0


def test_eng0311_disabled_by_default(tmp_path: Path) -> None:
    analytics = ExperienceAnalytics(tmp_path)
    assert analytics.enabled is False
    with pytest.raises(PermissionError):
        analytics.record_engagement("identity.viewed")
    with pytest.raises(PermissionError):
        analytics.engagement_report()


def test_eng0311_enabled_records_and_reports(tmp_path: Path, _enabled) -> None:
    analytics = ExperienceAnalytics(tmp_path, flags=_enabled)
    assert analytics.enabled is True
    analytics.record_engagement("story.generated", tenant_id="t1", actor="dev")
    analytics.record_engagement("wrapped.viewed", tenant_id="t1", actor="dev")
    report = analytics.engagement_report(tenant_id="t1")
    assert report["eng_id"] == "ENG-0311"
    assert report["event_count"] == 2
    assert report["domain"] == "experience"


def test_eng0813_disabled_by_default(tmp_path: Path) -> None:
    analytics = EnterpriseAnalytics(tmp_path)
    assert analytics.enabled is False
    with pytest.raises(PermissionError):
        analytics.organization_report("org-1")


def test_eng0813_org_report_combines_engagement_and_portfolio(tmp_path: Path, _enabled) -> None:
    # seed portfolio
    store = MaterializedFleetStore(tmp_path)
    now = datetime.now(UTC).isoformat()
    store.upsert_repo(
        MaterializedRepoSummary(
            org_id="org-1", repo_id="r1", computed_at=now, status="current", error=None,
            staleness_policy="default", health_score=90.0, critical_count=2,
            trend_7d=0.0, last_scan_id="s1",
        )
    )
    # seed engagement
    exp = ExperienceAnalytics(tmp_path, flags=_enabled)
    exp.record_engagement("identity.viewed", tenant_id="org-1", actor="lead")

    ent = EnterpriseAnalytics(tmp_path, flags=_enabled)
    report = ent.organization_report("org-1", tenant_id="org-1")
    assert report["org_id"] == "org-1"
    assert report["eng_id"] == "ENG-0813"
    assert report["engagement"]["event_count"] == 1
    assert report["portfolio"]["repo_count"] == 1
    assert report["portfolio"]["critical_count"] == 2


def test_capabilities_registered_partial() -> None:
    from venruk.platform.eng_capability_registry import get_eng_capability_registry

    reg = get_eng_capability_registry()
    assert reg.get("ENG-0311").module == "venruk.experience.analytics"
    assert reg.get("ENG-0311").status == "partial"
    assert reg.get("ENG-0813").module == "venruk.enterprise.analytics"
    assert reg.get("ENG-0813").status == "partial"
