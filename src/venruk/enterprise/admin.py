"""ENG-0815 / ENG-0810 — Enterprise administration + marketplace gates (Sprint 7)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.ecosystem.marketplace_service import MarketplaceService
from venruk.platform.tier_gate import TenantConfig, Tier
from venruk.store.residency import normalize_residency, resolve_data_residency
from venruk.trust.audit import read_audit_events
from venruk.trust.identity import IdentityContext
from venruk.trust.scopes import Scope, has_scope


class EnterpriseAdminService:
    """Admin console operations with RBAC and audit readback."""

    ENG_ID = "ENG-0815"

    def __init__(self, *, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._marketplace = MarketplaceService(self._root)

    def require_scope(self, identity: IdentityContext, scope: Scope) -> None:
        if not has_scope(identity, scope):
            raise PermissionError(f"Missing scope: {scope.value}")

    def residency_status(self, tenant_id: str) -> dict[str, Any]:
        region = resolve_data_residency(self._root, tenant_id=tenant_id)
        return {
            "tenant_id": tenant_id,
            "region": normalize_residency(str(region)),
            "schema": "data_residency/1.0",
        }

    def marketplace_connectors(self, tenant: TenantConfig) -> dict[str, Any]:
        if tenant.tier not in {Tier.TEAM, Tier.BUSINESS, Tier.ENTERPRISE}:
            raise PermissionError("Marketplace requires Team+ tier")
        connectors = self._marketplace.list_connectors()
        return {
            "connectors": connectors,
            "certified_only": tenant.tier in {Tier.BUSINESS, Tier.ENTERPRISE},
        }

    def audit_tail(self, *, limit: int = 50) -> dict[str, Any]:
        log_path = self._root / ".venruk" / "store" / "workspace_access_audit.jsonl"
        events = read_audit_events(log_path, limit=limit) if log_path.exists() else []
        return {"events": events, "count": len(events), "schema": "enterprise_audit/1.0"}
