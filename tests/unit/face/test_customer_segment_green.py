"""K-08 — customer segment derivation."""

from __future__ import annotations

from venruk.dashboard.routes.workspace_segment_routes import derive_customer_segment
from venruk.platform.tier_gate import Tier


def test_derive_solo_segment() -> None:
    assert (
        derive_customer_segment(
            repo_count=1,
            team_count=0,
            tenant_id="default",
            tier=Tier.COMMUNITY,
            fleet_enabled=False,
        )
        == "solo"
    )


def test_derive_small_team_segment() -> None:
    assert (
        derive_customer_segment(
            repo_count=3,
            team_count=0,
            tenant_id="default",
            tier=Tier.PRO,
            fleet_enabled=False,
        )
        == "small_team"
    )


def test_derive_medium_segment() -> None:
    assert (
        derive_customer_segment(
            repo_count=12,
            team_count=1,
            tenant_id="default",
            tier=Tier.TEAM,
            fleet_enabled=True,
        )
        == "medium"
    )




def test_derive_business_tier_unlocks_medium() -> None:
    """Business+ dogfood / paid solo still gets portfolio (M010), not small_team."""
    assert (
        derive_customer_segment(
            repo_count=1,
            team_count=1,
            tenant_id="default",
            tier=Tier.BUSINESS,
            fleet_enabled=False,
        )
        == "medium"
    )

def test_derive_organization_segment() -> None:
    assert (
        derive_customer_segment(
            repo_count=5,
            team_count=2,
            tenant_id="acme-corp",
            tier=Tier.BUSINESS,
            fleet_enabled=True,
        )
        == "organization"
    )


def test_workspace_segment_bff() -> None:
    from fastapi.testclient import TestClient

    from venruk.dashboard.server import app

    client = TestClient(app)
    resp = client.get(
        "/v1/api/workspace/segment",
        headers={
            "X-Venruk-Subject": "developer@local",
            "X-Venruk-Tenant": "default",
            "X-Venruk-Tier": "business",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    assert data.get("segment") in {"solo", "small_team", "medium", "organization"}
    signals = data.get("signals")
    assert isinstance(signals, dict)
    assert "repo_count" in signals
