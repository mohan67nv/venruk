"""Part 01 — Foundation Coordinator (cross-cutting trust, compliance, observability)."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.store.residency import normalize_residency, resolve_data_residency
from venruk.trust.identity import IdentityContext
from venruk.trust.scopes import Scope, has_scope, scopes_for_roles

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator

FOUNDATION_HEALTH_VERSION = "foundation_health/1.0"


class FoundationCoordinator:
    """
    Unified entry for Part 01 cross-cutting services.

    Facades trust (RBAC), compliance (export schema), observability (SLO),
    and data residency. Production surfaces SHOULD use
    ``PlatformCoreCoordinator.foundation``.
    """

    ENG_ID = "FND-0001"

    def __init__(self, core_coordinator: PlatformCoreCoordinator | None = None) -> None:
        if core_coordinator is None:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core_coordinator = get_platform_core_coordinator()
        self._core = core_coordinator

    # ── Observability (SLO) ─────────────────────────────────────────────────
    def observability_health(self) -> dict[str, Any]:
        from venruk.platform.slo_monitor import get_sla_monitor

        return get_sla_monitor().platform_health()

    # ── Trust (RBAC) ────────────────────────────────────────────────────────
    def scopes_for_roles(self, roles: tuple[str, ...]) -> list[str]:
        return sorted(s.value for s in scopes_for_roles(roles))

    def authorize(self, identity: IdentityContext, scope: Scope) -> bool:
        return has_scope(identity, scope)

    # ── Data residency ──────────────────────────────────────────────────────
    def residency(self, *, project_root: Path | str | None = None, tenant_id: str = "default") -> dict[str, Any]:
        root = Path(project_root or ".").resolve()
        region = resolve_data_residency(root, tenant_id=tenant_id)
        return {
            "tenant_id": tenant_id,
            "region": normalize_residency(str(region)),
            "schema": "data_residency/1.0",
        }

    # ── Audit ───────────────────────────────────────────────────────────────
    def audit_tail(self, *, project_root: Path | str, limit: int = 50) -> list[dict[str, Any]]:
        from venruk.trust.audit import read_audit_events

        log_path = Path(project_root).resolve() / ".venruk" / "store" / "workspace_access_audit.jsonl"
        if not log_path.exists():
            return []
        return read_audit_events(log_path, limit=limit)

    # ── Aggregate health ────────────────────────────────────────────────────
    def health(self, *, project_root: Path | str | None = None, tenant_id: str = "default") -> dict[str, Any]:
        try:
            slo = self.observability_health()
            slo_status = slo.get("status", "ok")
        except Exception:
            slo_status = "unknown"
        return {
            "trust": {"rbac_scopes": [s.value for s in Scope]},
            "compliance": {"export_schema": "compliance_export/1.0"},
            "observability": {"slo_status": slo_status},
            "residency": self.residency(project_root=project_root, tenant_id=tenant_id),
            "schema": FOUNDATION_HEALTH_VERSION,
        }

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_coordinator: FoundationCoordinator | None = None


def get_foundation_coordinator() -> FoundationCoordinator:
    global _coordinator
    if _coordinator is None:
        _coordinator = FoundationCoordinator()
    return _coordinator


def reset_foundation_coordinator() -> None:
    global _coordinator
    _coordinator = None
