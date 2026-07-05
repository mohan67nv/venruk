"""Sprint 7 — Enterprise Platform (ENG-0800…0815)."""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.app.core_coordinator import get_platform_core_coordinator, reset_platform_core_coordinator
from venruk.enterprise.coordinator import get_enterprise_coordinator, reset_enterprise_coordinator
from venruk.enterprise.licensing import LicensingPlatform
from venruk.fleet.materialized_store import MaterializedFleetStore, MaterializedRepoSummary
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.platform.tier_gate import TenantConfig, Tier
from venruk.trust.identity import IdentityContext
from venruk.trust.scopes import Scope


@pytest.fixture(autouse=True)
def _reset_singletons() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_enterprise_coordinator()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_enterprise_coordinator()


def _seed_portfolio(root: Path, org_id: str = "org-1") -> None:
    store = MaterializedFleetStore(root)
    now = datetime.now(UTC).isoformat()
    store.upsert_repo(
        MaterializedRepoSummary(
            org_id=org_id,
            repo_id="repo-a",
            computed_at=now,
            status="current",
            error=None,
            staleness_policy="default",
            health_score=82.0,
            critical_count=1,
            trend_7d=0.1,
            last_scan_id="scan-a",
        )
    )
    store.upsert_repo(
        MaterializedRepoSummary(
            org_id=org_id,
            repo_id="repo-b",
            computed_at=now,
            status="stale",
            error=None,
            staleness_policy="default",
            health_score=64.0,
            critical_count=2,
            trend_7d=-0.2,
            last_scan_id="scan-b",
        )
    )


def test_eng_0800_coordinator_health_and_license(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    _seed_portfolio(root)

    coord = get_enterprise_coordinator(project_root=root)
    tenant = TenantConfig(tenant_id="org-1", tier=Tier.TEAM)
    health = coord.health(tenant)
    assert health["schema"] == "enterprise_health/1.0"
    assert health["license"]["entitled"] is True
    assert health["license"]["tier"] == "team"
    assert "org-1" in health["portfolio_orgs"]


def test_eng_0808_licensing_aligns_with_tier_gate() -> None:
    licensing = LicensingPlatform()
    entitled = licensing.check_entitlement(TenantConfig(tenant_id="t-1", tier=Tier.TEAM))
    assert entitled.entitled is True
    assert entitled.seat_limit == 100

    licensing.enforce_tier_domain(TenantConfig(tier=Tier.TEAM), "organization")
    with pytest.raises(PermissionError):
        licensing.enforce_tier_domain(TenantConfig(tier=Tier.COMMUNITY), "repository")


def test_eng_0812_portfolio_on_materialized_store(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    _seed_portfolio(root, org_id="acme")

    view = get_enterprise_coordinator(project_root=root).get_portfolio("acme", recompute=True)
    assert view.org_id == "acme"
    assert view.source == "recomputed"
    assert view.portfolio["repo_count"] == 2
    assert view.portfolio["critical_count"] == 3
    assert len(view.repos) == 2


def test_eng_0800_rbac_denies_unauthorized_admin(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    coord = get_enterprise_coordinator(project_root=root)
    viewer = IdentityContext(subject_id="viewer-1", tenant_id="default", roles=("viewer",))
    result = coord.dispatch("admin.audit", identity=viewer)
    assert result.status == "forbidden"
    assert "Missing scope" in result.error


def test_eng_0800_portfolio_view_with_org_read(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    _seed_portfolio(root, org_id="org-9")

    developer = IdentityContext(subject_id="dev-1", tenant_id="org-9", roles=("developer",))
    result = get_enterprise_coordinator(project_root=root).dispatch(
        "portfolio.view",
        identity=developer,
        payload={"org_id": "org-9"},
    )
    assert result.status == "succeeded"
    assert result.result["org_id"] == "org-9"
    assert result.result["portfolio"]["repo_count"] == 2


def test_eng_0800_audit_trail_on_success(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    coord = get_enterprise_coordinator(project_root=root)
    admin = IdentityContext(subject_id="admin-1", tenant_id="default", roles=("admin",))
    result = coord.dispatch("organization.health", identity=admin)
    assert result.status == "succeeded"
    assert result.audit_id.startswith("ent-")

    audit_path = root / ".venruk/store/enterprise_audit.jsonl"
    assert audit_path.exists()
    assert "enterprise.operation.completed" in audit_path.read_text(encoding="utf-8")


def test_platform_core_manage_enterprise_delegates(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    _seed_portfolio(root)

    admin = IdentityContext(subject_id="admin-1", tenant_id="org-1", roles=("admin",))
    result = get_platform_core_coordinator().manage_enterprise(
        "portfolio.view",
        identity=admin,
        payload={"org_id": "org-1"},
        project_root=root,
    )
    assert result.status == "succeeded"
    assert result.result["org_id"] == "org-1"


def test_v1_enterprise_health_license_portfolio_routes(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root = tmp_path / "proj"
    root.mkdir()
    _seed_portfolio(root)

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)
    headers = {"X-Venruk-Tier": "team"}

    health = client.get("/v1/api/enterprise/health", headers=headers)
    assert health.status_code == 200
    assert health.json()["license"]["entitled"] is True

    license_resp = client.get("/v1/api/enterprise/license", headers=headers)
    assert license_resp.status_code == 200
    assert license_resp.json()["license"]["tier"] == "team"

    portfolio = client.get("/v1/api/enterprise/portfolio/org-1", headers=headers)
    assert portfolio.status_code == 200
    assert portfolio.json()["portfolio_view"]["org_id"] == "org-1"


def test_v1_enterprise_operations_route_rbac(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root = tmp_path / "proj"
    root.mkdir()

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)
    base_headers = {"X-Venruk-Tier": "team", "X-Venruk-Subject": "u1", "X-Venruk-Roles": "viewer"}

    denied = client.post(
        "/v1/api/enterprise/operations",
        json={"operation": "admin.audit"},
        headers=base_headers,
    )
    assert denied.status_code == 200
    assert denied.json()["enterprise_result"]["status"] == "forbidden"

    allowed = client.post(
        "/v1/api/enterprise/operations",
        json={"operation": "organization.health"},
        headers={**base_headers, "X-Venruk-Roles": "admin"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["enterprise_result"]["status"] == "succeeded"
