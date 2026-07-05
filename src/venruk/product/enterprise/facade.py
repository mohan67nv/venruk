"""PC-05 Enterprise Features — product packaging over EnterpriseCoordinator.

Packages existing ENG-08xx capabilities into a cohesive product experience
(`05_ENTERPRISE_FEATURES.md`) WITHOUT adding platform capabilities. Every
operation routes through ``EnterpriseCoordinator`` (ENG-0800) — no parallel
enterprise layer, no bypass (spec §Product Principles: tenant isolation,
governance, auditability).

Feature flag: ``product.enterprise``.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

ENTERPRISE_SCORECARD_VERSION = "product-enterprise-scorecard/1.0"

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.platform.tier_gate import TenantConfig
    from venruk.trust.identity import IdentityContext


@dataclass(frozen=True)
class EnterpriseScorecard:
    """Executive engineering scorecard — aggregated portfolio health."""

    org_id: str
    repo_count: int
    critical_count: int
    health_score: float
    stale_repos: int
    license_tier: str
    license_entitled: bool
    version: str = ENTERPRISE_SCORECARD_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "org_id": self.org_id,
            "repo_count": self.repo_count,
            "critical_count": self.critical_count,
            "health_score": self.health_score,
            "stale_repos": self.stale_repos,
            "license_tier": self.license_tier,
            "license_entitled": self.license_entitled,
            "version": self.version,
        }


class EnterpriseProductService:
    """PC-05 product facade — delegates to EnterpriseCoordinator (ENG-0800)."""

    PRODUCT_ID = "PC-05"

    def __init__(
        self,
        core_coordinator: PlatformCoreCoordinator | None = None,
        *,
        project_root: Path | str | None = None,
    ) -> None:
        if core_coordinator is None:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core_coordinator = get_platform_core_coordinator()
        self._core = core_coordinator
        self._root = Path(project_root or ".").resolve()

    def _coordinator(self):
        from venruk.enterprise.coordinator import get_enterprise_coordinator

        return get_enterprise_coordinator(project_root=self._root)

    def health(self, tenant: TenantConfig | None = None) -> dict[str, Any]:
        return self._coordinator().health(tenant)

    def portfolio(self, org_id: str, *, recompute: bool = False) -> dict[str, Any]:
        return self._coordinator().get_portfolio(org_id, recompute=recompute).to_dict()

    def license(self, tenant: TenantConfig) -> dict[str, Any]:
        return self._coordinator().check_license(tenant).to_dict()

    def scorecard(self, org_id: str, tenant: TenantConfig) -> EnterpriseScorecard:
        """Executive scorecard — portfolio + license, all evidence-grounded."""
        coord = self._coordinator()
        view = coord.get_portfolio(org_id, recompute=True)
        portfolio = view.portfolio
        lic = coord.check_license(tenant)
        return EnterpriseScorecard(
            org_id=org_id,
            repo_count=int(portfolio.get("repo_count", 0)),
            critical_count=int(portfolio.get("critical_count", 0)),
            health_score=float(portfolio.get("health_score", 0.0)),
            stale_repos=int(portfolio.get("stale_repos", 0)),
            license_tier=lic.tier,
            license_entitled=lic.entitled,
        )

    def operate(
        self,
        operation: str,
        *,
        identity: IdentityContext,
        payload: dict[str, Any] | None = None,
        tenant: TenantConfig | None = None,
    ) -> dict[str, Any]:
        """RBAC-gated enterprise operation via coordinator (audit trail preserved)."""
        result = self._core.manage_enterprise(
            operation,
            identity=identity,
            payload=payload,
            tenant=tenant,
            project_root=self._root,
        )
        return result.to_dict()

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_service: EnterpriseProductService | None = None


def get_enterprise_product_service(*, project_root: Path | str | None = None) -> EnterpriseProductService:
    global _service
    if _service is None or project_root is not None:
        _service = EnterpriseProductService(project_root=project_root)
    return _service


def reset_enterprise_product_service() -> None:
    global _service
    _service = None
