"""Y34 — Tier domain matrix, /v1/api/ endpoints, domain model enrichment."""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from venruk.dashboard.v1_routes import _require_domain, _parse_tenant_config, register_v1_routes
from venruk.platform.tier_gate import Tier, TenantConfig


# ── _require_domain unit tests ────────────────────────────────────────────────

def test_base_domain_always_allowed() -> None:
    tenant = TenantConfig(tier=Tier.COMMUNITY)
    _require_domain("engineering", tenant)  # no raise


def test_org_domain_allowed_for_team() -> None:
    tenant = TenantConfig(tier=Tier.TEAM)
    _require_domain("organization", tenant)  # no raise


def test_org_domain_blocked_for_free() -> None:
    from fastapi import HTTPException
    tenant = TenantConfig(tier=Tier.FREE)
    with pytest.raises(HTTPException) as exc:
        _require_domain("organization", tenant)
    assert exc.value.status_code == 403
    assert "organization" in str(exc.value.detail)


def test_prediction_blocked_for_team_without_byok() -> None:
    from fastapi import HTTPException
    tenant = TenantConfig(tier=Tier.TEAM, byok_key_configured=False)
    with pytest.raises(HTTPException) as exc:
        _require_domain("prediction", tenant)
    assert exc.value.status_code == 403


def test_prediction_allowed_for_team_with_byok() -> None:
    tenant = TenantConfig(tier=Tier.TEAM, byok_key_configured=True)
    _require_domain("prediction", tenant)  # BYOK unlocks


def test_business_allowed_for_business_tier() -> None:
    tenant = TenantConfig(tier=Tier.BUSINESS)
    _require_domain("business", tenant)  # no raise


def test_threat_blocked_for_pro() -> None:
    from fastapi import HTTPException
    tenant = TenantConfig(tier=Tier.PRO)
    with pytest.raises(HTTPException) as exc:
        _require_domain("threat", tenant)
    assert exc.value.status_code == 403


def test_threat_allowed_for_team() -> None:
    tenant = TenantConfig(tier=Tier.TEAM)
    _require_domain("threat", tenant)  # no raise


def test_enterprise_only_domains_blocked_for_business() -> None:
    from fastapi import HTTPException
    tenant = TenantConfig(tier=Tier.BUSINESS)
    with pytest.raises(HTTPException):
        _require_domain("ownership", tenant)


def test_enterprise_only_domains_allowed_for_enterprise() -> None:
    tenant = TenantConfig(tier=Tier.ENTERPRISE)
    _require_domain("ownership", tenant)  # no raise


# ── _parse_tenant_config ──────────────────────────────────────────────────────

def test_parse_tenant_config_team_tier() -> None:
    cfg = _parse_tenant_config("team", None)
    assert cfg.tier == Tier.TEAM
    assert not cfg.byok_key_configured


def test_parse_tenant_config_byok_true() -> None:
    cfg = _parse_tenant_config("pro", "true")
    assert cfg.byok_key_configured is True


def test_parse_tenant_config_invalid_tier_falls_back_to_community() -> None:
    cfg = _parse_tenant_config("ultramax", None)
    assert cfg.tier == Tier.COMMUNITY


# ── /v1/api/* integration tests via TestClient ──────────────────────────────

@pytest.fixture()
def v1_app(tmp_path: Path):
    from fastapi import FastAPI
    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    return app


def test_intent_endpoint_returns_kind(v1_app) -> None:
    client = TestClient(v1_app)
    resp = client.get("/v1/api/workspace/intent?query=fix+critical+issues&mode=engineering")
    assert resp.status_code == 200
    data = resp.json()
    assert data["intent"]["kind"] == "triage"


def test_personalization_get_default(v1_app) -> None:
    client = TestClient(v1_app)
    resp = client.get("/v1/api/workspace/personalization?actor=alice")
    assert resp.status_code == 200
    assert resp.json()["preferences"]["pinned_widgets"] == []


def test_personalization_pin_widget(v1_app) -> None:
    client = TestClient(v1_app)
    resp = client.patch(
        "/v1/api/workspace/personalization?actor=alice",
        json={"action": "pin", "widget_id": "decision-queue"},
    )
    assert resp.status_code == 200
    assert "decision-queue" in resp.json()["preferences"]["pinned_widgets"]


def test_compose_endpoint_static_for_community(v1_app) -> None:
    client = TestClient(v1_app)
    resp = client.get("/v1/api/workspace/compose?mode=engineering")
    assert resp.status_code == 200
    assert resp.json()["composition_strategy"] == "static"


def test_compose_endpoint_adaptive_for_business(v1_app) -> None:
    client = TestClient(v1_app)
    resp = client.get(
        "/v1/api/workspace/compose?mode=engineering",
        headers={"X-Venruk-Tier": "business"},
    )
    assert resp.status_code == 200
    assert resp.json()["composition_strategy"] == "adaptive"


def test_org_health_blocked_for_free(v1_app) -> None:
    client = TestClient(v1_app, raise_server_exceptions=False)
    resp = client.get("/v1/api/organization/health")
    assert resp.status_code == 403
    body = resp.json()
    assert "detail" in body


def test_org_health_allowed_for_team(v1_app) -> None:
    client = TestClient(v1_app)
    resp = client.get(
        "/v1/api/organization/health",
        headers={"X-Venruk-Tier": "team"},
    )
    assert resp.status_code == 200
    assert "health" in resp.json()


def test_prediction_blocked_for_team_no_byok(v1_app) -> None:
    client = TestClient(v1_app, raise_server_exceptions=False)
    resp = client.get(
        "/v1/api/workspace/predictions",
        headers={"X-Venruk-Tier": "team"},
    )
    assert resp.status_code == 403


def test_prediction_allowed_for_business(v1_app) -> None:
    client = TestClient(v1_app)
    resp = client.get(
        "/v1/api/workspace/predictions",
        headers={"X-Venruk-Tier": "business"},
    )
    assert resp.status_code == 200
    assert "portfolio_forecast" in resp.json()


def test_business_impact_portfolio_allowed_for_enterprise(v1_app) -> None:
    client = TestClient(v1_app)
    resp = client.get(
        "/v1/api/workspace/business-impact",
        headers={"X-Venruk-Tier": "enterprise"},
    )
    assert resp.status_code == 200
    data = resp.json()["portfolio_exposure"]
    assert "overall_exposure" in data


def test_business_impact_finding_calculates_roi(v1_app) -> None:
    client = TestClient(v1_app)
    resp = client.get(
        "/v1/api/workspace/business-impact/f-001?severity=critical&reachable=true&module=payment+module",
        headers={"X-Venruk-Tier": "business"},
    )
    assert resp.status_code == 200
    impact = resp.json()["business_impact"]
    assert impact["exposure_level"] in {"critical", "high"}
    assert impact["fix_roi_score"] > 0


def test_threat_alerts_blocked_for_free(v1_app) -> None:
    client = TestClient(v1_app, raise_server_exceptions=False)
    resp = client.get("/v1/api/threats/alerts")
    assert resp.status_code == 403


def test_threat_alerts_allowed_for_team(v1_app) -> None:
    client = TestClient(v1_app)
    resp = client.get(
        "/v1/api/threats/alerts",
        headers={"X-Venruk-Tier": "team"},
    )
    assert resp.status_code == 200
    assert resp.json()["alerts"] == []


def test_memory_recall_blocked_for_pro(v1_app) -> None:
    client = TestClient(v1_app, raise_server_exceptions=False)
    resp = client.get(
        "/v1/api/memory/recall?fingerprint=fp-001",
        headers={"X-Venruk-Tier": "pro"},
    )
    assert resp.status_code == 403


def test_memory_recall_allowed_for_team_byok(v1_app) -> None:
    client = TestClient(v1_app)
    resp = client.get(
        "/v1/api/memory/recall?fingerprint=fp-001",
        headers={"X-Venruk-Tier": "team", "X-Venruk-Byok": "true"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "memory_context" in data


def test_memory_record_and_recall(v1_app) -> None:
    client = TestClient(v1_app)
    headers = {"X-Venruk-Tier": "team"}
    client.post(
        "/v1/api/memory/record",
        json={
            "finding_fingerprint": "fp-y34-test",
            "finding_category": "sql-injection",
            "decision": "fixed",
            "decision_reason": "patched in PR #99",
            "actor": "dev-alice",
            "time_to_decision_hours": 1.5,
            "recommendation_rank": 1,
        },
        headers=headers,
    )
    resp = client.get(
        "/v1/api/memory/recall?fingerprint=fp-y34-test",
        headers=headers,
    )
    assert resp.status_code == 200
    assert len(resp.json()["records"]) == 1


# ── Domain models unit tests ─────────────────────────────────────────────────

from venruk.intelligence.business_impact import (
    estimate_business_impact,
    portfolio_exposure,
    ExposureLevel,
)
from venruk.intelligence.organization import (
    OrganizationIntelligence,
    TeamHealthRecord,
    AnomalyRecord,
    OrgHealthSummary,
)
from venruk.intelligence.prediction import PredictionIntelligence, PortfolioRiskForecast
from venruk.intelligence.threat_intelligence import CVEAlert, CVEAlertStore


def test_business_impact_reachable_critical_payment() -> None:
    impact = estimate_business_impact(
        "f-001",
        severity="critical",
        is_reachable=True,
        module_context="payment module",
    )
    assert impact.exposure_level == ExposureLevel.CRITICAL
    assert impact.exploit_probability == 0.35
    assert impact.blast_radius_multiplier == 3.0
    assert impact.fix_roi_score > 0
    assert "reachable" in impact.context


def test_business_impact_unreachable_low() -> None:
    impact = estimate_business_impact("f-002", severity="low", is_reachable=False)
    assert impact.exposure_level == ExposureLevel.LOW
    assert impact.methodology == "heuristic-v1"


def test_portfolio_exposure_critical_dominates() -> None:
    impacts = [
        estimate_business_impact("f-1", severity="critical", is_reachable=True, module_context="auth"),
        estimate_business_impact("f-2", severity="low"),
    ]
    exposure = portfolio_exposure(impacts, tenant_id="t-1")
    assert exposure.overall_exposure == ExposureLevel.CRITICAL
    assert "f-1" in exposure.top_findings_by_roi


def test_org_health_summary_aggregates() -> None:
    org = OrganizationIntelligence()
    teams = [
        TeamHealthRecord("t1", "Backend", [], 0.9, "improving", "reducing", 2.0, 0.05, 0.9),
        TeamHealthRecord("t2", "Frontend", [], 0.6, "degrading", "growing", 6.0, 0.15, 0.6),
    ]
    summary = org.health_summary(teams)
    assert summary.total_teams == 2
    assert summary.healthy_teams == 1
    assert summary.degrading_teams == 1
    assert summary.fleet_mean_time_to_fix_hours == 4.0


def test_prediction_portfolio_forecast() -> None:
    pred = PredictionIntelligence()
    forecast = asyncio.run(pred.portfolio_forecast(
        critical_history=[20, 18, 15, 12, 10],
        debt_history=[50, 48, 46, 44, 42],
    ))
    assert isinstance(forecast, PortfolioRiskForecast)
    assert forecast.overall_trend in {"improving", "stable", "degrading"}
    assert len(forecast.forecasts) == 2


def test_cve_alert_store_append_and_list(tmp_path: Path) -> None:
    store = CVEAlertStore(tmp_path)
    alert = CVEAlert(
        cve_id="CVE-2026-0001",
        published_at="2026-06-30T00:00:00Z",
        alert_delivered_at="2026-06-30T00:00:50Z",
        latency_seconds=50.0,
        cvss_score=9.8,
        affected_packages=["requests==2.28.0"],
        affected_findings=["f-001"],
        reachable_findings=["f-001"],
        mitigation="Upgrade to 2.32.0",
    )
    store.append(alert)
    alerts, _ = store.list_recent()
    assert len(alerts) == 1
    assert alerts[0].cve_id == "CVE-2026-0001"
    assert alerts[0].latency_seconds < 60.0  # SLO: < 60s


def test_y34_gate_tier_domain_matrix_enforced(v1_app) -> None:
    """Gate: FREE tenant blocked from /v1/api/organization, TEAM tenant allowed."""
    client = TestClient(v1_app, raise_server_exceptions=False)

    # FREE → 403
    assert client.get("/v1/api/organization/health").status_code == 403
    assert client.get("/v1/api/organization/teams").status_code == 403
    assert client.get("/v1/api/workspace/predictions").status_code == 403
    assert client.get("/v1/api/workspace/business-impact").status_code == 403
    assert client.get("/v1/api/threats/alerts").status_code == 403
    assert client.get("/v1/api/memory/recall").status_code == 403

    # TEAM → 200 for tier-appropriate domains
    team_h = {"X-Venruk-Tier": "team"}
    assert client.get("/v1/api/organization/health", headers=team_h).status_code == 200
    assert client.get("/v1/api/threats/alerts", headers=team_h).status_code == 200

    # BUSINESS → 200 for all business domains
    biz_h = {"X-Venruk-Tier": "business"}
    assert client.get("/v1/api/workspace/predictions", headers=biz_h).status_code == 200
    assert client.get("/v1/api/workspace/business-impact", headers=biz_h).status_code == 200
