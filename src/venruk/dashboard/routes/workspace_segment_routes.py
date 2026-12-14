"""Customer segment BFF — derive solo / small_team / medium / organization."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header

from venruk.dashboard.routes.common import _parse_tenant_config
from venruk.platform.tier_gate import Tier


def _count_repos(root: Path, org_id: str) -> int:
    repos: set[str] = set()
    try:
        from venruk.fleet.materialized_store import MaterializedFleetStore

        for summary in MaterializedFleetStore(root).list_repos(org_id):
            repos.add(summary.repo_id)
    except Exception:
        pass

    try:
        from venruk.fleet.persistence import default_registry_path, load_fleet_registry

        registry_path = default_registry_path(root)
        if registry_path.exists():
            fabric = load_fleet_registry(registry_path)
            for desc in fabric.repositories():
                repos.add(desc.repo_id)
    except Exception:
        pass

    if not repos:
        repos.add(root.name or "venruk")
    return len(repos)


def _fleet_enabled(root: Path) -> bool:
    try:
        from venruk.fleet.persistence import default_registry_path

        return default_registry_path(root).exists()
    except Exception:
        return False


def _team_count(root: Path, org_id: str) -> int:
    try:
        from venruk.intelligence.organization import OrganizationIntelligence

        teams = OrganizationIntelligence().teams_from_fleet(root, org_id)
        return len(teams)
    except Exception:
        return 0


def derive_customer_segment(
    *,
    repo_count: int,
    team_count: int,
    tenant_id: str,
    tier: Tier,
    fleet_enabled: bool,
) -> str:
    """Registry-aligned segment derivation (VENRUK_FACE_UX_VISION § segment detection)."""
    org_tenant = tenant_id not in {"", "default"}

    # Paid org tiers always unlock portfolio/reports (M010). Full "organization"
    # segment still requires a non-default tenant + fleet registry.
    if tier in {Tier.BUSINESS, Tier.ENTERPRISE}:
        if fleet_enabled and org_tenant:
            return "organization"
        return "medium"
    if repo_count >= 11 or team_count >= 2:
        return "medium"
    if repo_count >= 2 or team_count >= 1:
        return "small_team"
    if repo_count <= 1 and not org_tenant:
        return "solo"
    return "small_team"


def register_workspace_segment_routes(app: FastAPI, root: Path) -> None:
    @app.get("/v1/api/workspace/segment")
    def get_workspace_segment(
        x_venruk_tenant: str | None = Header(default=None, alias="X-Venruk-Tenant"),
        x_venruk_tier: str | None = Header(default=None, alias="X-Venruk-Tier"),
        x_venruk_byok: str | None = Header(default=None, alias="X-Venruk-Byok"),
    ) -> dict[str, Any]:
        tenant = _parse_tenant_config(x_venruk_tier, x_venruk_byok)
        org_id = x_venruk_tenant or "default"
        repo_count = _count_repos(root, org_id)
        team_count = _team_count(root, org_id)
        fleet_enabled = _fleet_enabled(root)
        org_tenant = org_id not in {"", "default"}

        segment = derive_customer_segment(
            repo_count=repo_count,
            team_count=team_count,
            tenant_id=org_id,
            tier=tenant.tier,
            fleet_enabled=fleet_enabled,
        )

        return {
            "status": "ok",
            "segment": segment,
            "signals": {
                "repo_count": repo_count,
                "team_count": team_count,
                "tenant_id": org_id,
                "tier": tenant.tier.value,
                "fleet_enabled": fleet_enabled,
                "org_tenant": org_tenant,
            },
        }
