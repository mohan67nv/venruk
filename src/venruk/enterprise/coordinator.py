"""ENG-0800 — Enterprise Coordinator facade (Sprint 7)."""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.enterprise.admin import EnterpriseAdminService
from venruk.enterprise.licensing import LicensingPlatform
from venruk.enterprise.organization import OrganizationService
from venruk.enterprise.portfolio import PortfolioManager
from venruk.enterprise.result import EnterpriseOperationResult, LicenseCheckResult, PortfolioViewResult
from venruk.platform.eng_capability_registry import EngCapabilityRegistry
from venruk.platform.tier_gate import TenantConfig
from venruk.trust.audit import AuditEmitter, AuditEvent, FilesystemAuditSink
from venruk.trust.identity import IdentityContext
from venruk.trust.scopes import Scope

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator


class EnterpriseCoordinator:
    """
    Top-level Enterprise Platform entry point.

    Orchestrates org, tenant, license, portfolio, and admin operations.
    Production surfaces SHOULD use PlatformCoreCoordinator.manage_enterprise().
    """

    ENG_ID = "ENG-0800"

    def __init__(
        self,
        core_coordinator: PlatformCoreCoordinator | None = None,
        capability_registry: EngCapabilityRegistry | None = None,
        *,
        project_root: Path | str | None = None,
    ) -> None:
        if core_coordinator is None:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core_coordinator = get_platform_core_coordinator()
        self._core = core_coordinator
        self._registry = capability_registry or core_coordinator.capability_registry
        self._root = Path(project_root or ".").resolve()

        self._licensing = LicensingPlatform()
        self._portfolio = PortfolioManager(project_root=self._root)
        self._organization = OrganizationService()
        self._admin = EnterpriseAdminService(project_root=self._root)
        audit_path = self._root / ".venruk/store/enterprise_audit.jsonl"
        self._audit = AuditEmitter(FilesystemAuditSink(audit_path))
        self._register_enterprise_capabilities()

    def _register_enterprise_capabilities(self) -> None:
        from dataclasses import replace

        updates = {
            "ENG-0800": ("venruk.enterprise.coordinator", "partial"),
            "ENG-0801": ("venruk.enterprise.organization", "partial"),
            "ENG-0802": ("venruk.store.tenant_router", "partial"),
            "ENG-0803": ("venruk.trust.jwt_auth", "partial"),
            "ENG-0804": ("venruk.trust.scopes", "partial"),
            "ENG-0805": ("venruk.governance", "partial"),
            "ENG-0806": ("venruk.compliance", "partial"),
            "ENG-0807": ("venruk.trust.audit", "partial"),
            "ENG-0808": ("venruk.enterprise.licensing", "partial"),
            "ENG-0809": ("venruk.enterprise.capability_packs", "partial"),
            "ENG-0810": ("venruk.ecosystem.marketplace_service", "partial"),
            "ENG-0811": ("venruk.fleet", "partial"),
            "ENG-0812": ("venruk.enterprise.portfolio", "partial"),
            "ENG-0814": ("venruk.store.residency", "partial"),
            "ENG-0815": ("venruk.enterprise.admin", "partial"),
        }
        for eng_id, (module, status) in updates.items():
            rec = self._registry.get(eng_id)
            self._registry.register(replace(rec, module=module, status=status))

    def check_license(self, tenant: TenantConfig) -> LicenseCheckResult:
        return self._licensing.check_entitlement(tenant)

    def get_portfolio(self, org_id: str, *, recompute: bool = False) -> PortfolioViewResult:
        return self._portfolio.get_view(org_id, recompute=recompute)

    def organization_health(self) -> dict[str, Any]:
        return self._organization.health_summary_sync()

    def dispatch(
        self,
        operation: str,
        *,
        identity: IdentityContext,
        payload: dict[str, Any] | None = None,
        tenant: TenantConfig | None = None,
    ) -> EnterpriseOperationResult:
        """Enterprise operations with RBAC + audit — delegates to OS Command Bus when applicable."""
        tenant = tenant or TenantConfig(tenant_id=identity.tenant_id)
        license_check = self.check_license(tenant)
        if not license_check.entitled:
            return EnterpriseOperationResult(
                operation=operation,
                status="rejected",
                audit_id="",
                error="Tenant not entitled for this operation",
            )

        audit_id = f"ent-{uuid.uuid4().hex[:12]}"
        normalized = operation.strip().lower()
        body = dict(payload or {})

        try:
            if normalized in {"org.read", "organization.health"}:
                self._admin.require_scope(identity, Scope.ORG_READ)
                result = {"organization": self.organization_health()}
            elif normalized == "portfolio.view":
                self._admin.require_scope(identity, Scope.ORG_READ)
                org_id = str(body.get("org_id", identity.tenant_id))
                result = self.get_portfolio(org_id, recompute=bool(body.get("recompute", False))).to_dict()
            elif normalized == "admin.audit":
                self._admin.require_scope(identity, Scope.ORG_ADMIN)
                result = self._admin.audit_tail(limit=int(body.get("limit", 50)))
            elif normalized == "admin.residency":
                self._admin.require_scope(identity, Scope.ORG_ADMIN)
                result = self._admin.residency_status(identity.tenant_id)
            elif normalized == "marketplace.list":
                self._admin.require_scope(identity, Scope.ORG_READ)
                result = self._admin.marketplace_connectors(tenant)
            elif normalized in {"scan.run", "workspace.build", "fleet.scan"}:
                self._admin.require_scope(identity, Scope.ORG_ADMIN)
                os_result = self._core.operate(
                    normalized,
                    payload=body,
                    actor=identity.subject_id,
                    tenant_id=identity.tenant_id,
                    project_root=self._root,
                )
                result = os_result.to_dict()
            else:
                raise ValueError(f"Unknown enterprise operation: {operation}")

            self._audit.emit(
                AuditEvent(
                    event_type="enterprise.operation.completed",
                    actor=identity.subject_id,
                    resource_type="enterprise_operation",
                    resource_id=audit_id,
                    tenant_id=identity.tenant_id,
                    metadata={"operation": normalized, "status": "succeeded"},
                )
            )
            return EnterpriseOperationResult(
                operation=normalized,
                status="succeeded",
                audit_id=audit_id,
                result=result,
            )
        except PermissionError as exc:
            return EnterpriseOperationResult(
                operation=normalized,
                status="forbidden",
                audit_id=audit_id,
                error=str(exc),
            )
        except Exception as exc:
            return EnterpriseOperationResult(
                operation=normalized,
                status="failed",
                audit_id=audit_id,
                error=str(exc)[:500],
            )

    def health(self, tenant: TenantConfig | None = None) -> dict[str, Any]:
        tenant = tenant or TenantConfig()
        license_result = self.check_license(tenant)
        org_ids = self._portfolio.list_org_ids()
        return {
            "license": license_result.to_dict(),
            "organization": self.organization_health(),
            "portfolio_orgs": org_ids,
            "residency": self._admin.residency_status(tenant.tenant_id),
            "schema": "enterprise_health/1.0",
        }

    @property
    def licensing(self) -> LicensingPlatform:
        return self._licensing

    @property
    def portfolio(self) -> PortfolioManager:
        return self._portfolio

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_coordinator: EnterpriseCoordinator | None = None


def get_enterprise_coordinator(
    *,
    project_root: Path | str | None = None,
) -> EnterpriseCoordinator:
    global _coordinator
    if _coordinator is None or project_root is not None:
        _coordinator = EnterpriseCoordinator(project_root=project_root)
    return _coordinator


def reset_enterprise_coordinator() -> None:
    global _coordinator
    _coordinator = None
