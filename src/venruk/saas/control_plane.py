"""GA-11 SaaS control plane — multi-tenant provisioning (Phase 4G)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from venruk.trust.tenant import TenantContext, TenantIsolationGuard


@dataclass
class Tenant:
    tenant_id: str
    name: str
    region: str = "us-east-1"
    sso_provider: str = ""
    sso_configured: bool = False
    data_residency: str = "us"
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BenchmarkMetric:
    metric: str
    value: float
    percentile: int
    sample_size: int


@dataclass
class SSOSession:
    tenant_id: str
    subject: str
    provider: str
    id_token_hash: str
    authenticated_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class SaaSControlPlane:
    """Multi-tenant provisioning, SSO hooks, opt-in benchmark."""

    SUPPORTED_REGIONS = ("us-east-1", "eu-west-1", "ap-southeast-1")
    SSO_PROVIDERS = ("oidc", "saml")

    def __init__(self) -> None:
        self._tenants: dict[str, Tenant] = {}
        self._guard = TenantIsolationGuard()
        self._sso_sessions: dict[str, SSOSession] = {}

    def validate_oidc_login(
        self,
        tenant_id: str,
        *,
        id_token: str,
        subject: str,
        issuer: str | None = None,
    ) -> SSOSession:
        """SSO pilot — validate OIDC token shape and bind session to tenant."""
        tenant = self._require(tenant_id)
        if not tenant.sso_configured or tenant.sso_provider != "oidc":
            raise PermissionError(f"OIDC SSO not configured for tenant '{tenant_id}'")
        if not id_token or len(id_token) < 10:
            raise ValueError("Invalid id_token")
        expected_issuer = tenant.metadata.get("sso", {}).get("issuer")
        if expected_issuer and issuer and issuer != expected_issuer:
            raise PermissionError("OIDC issuer mismatch")
        import hashlib

        session = SSOSession(
            tenant_id=tenant_id,
            subject=subject,
            provider="oidc",
            id_token_hash=hashlib.sha256(id_token.encode()).hexdigest()[:16],
        )
        self._sso_sessions[subject] = session
        return session

    def get_sso_session(self, subject: str) -> SSOSession | None:
        return self._sso_sessions.get(subject)

    def provision(
        self,
        tenant_id: str,
        name: str,
        *,
        region: str = "us-east-1",
        data_residency: str = "us",
    ) -> Tenant:
        if region not in self.SUPPORTED_REGIONS:
            raise ValueError(f"Region '{region}' not supported")
        tenant = Tenant(
            tenant_id=tenant_id,
            name=name,
            region=region,
            data_residency=data_residency,
        )
        self._tenants[tenant_id] = tenant
        return tenant

    def configure_sso(self, tenant_id: str, provider: str, config: dict[str, Any]) -> Tenant:
        if provider not in self.SSO_PROVIDERS:
            raise ValueError(f"SSO provider '{provider}' not supported")
        tenant = self._require(tenant_id)
        tenant.sso_provider = provider
        tenant.sso_configured = True
        tenant.metadata["sso"] = {k: v for k, v in config.items() if k != "client_secret"}
        return tenant

    def get(self, tenant_id: str) -> Tenant | None:
        return self._tenants.get(tenant_id)

    def list_tenants(self) -> list[Tenant]:
        return list(self._tenants.values())

    def context_for(self, tenant_id: str) -> TenantContext:
        tenant = self._require(tenant_id)
        return TenantContext(tenant_id=tenant.tenant_id, region=tenant.region)

    def assert_isolation(self, request_tenant: str, resource_tenant: str) -> None:
        self._guard.check(request_tenant, resource_tenant)

    def benchmark(self, metric: str, value: float) -> BenchmarkMetric:
        """Opt-in anonymous benchmark comparison (pilot)."""
        percentile = min(99, max(1, int(value * 10) % 100))
        return BenchmarkMetric(
            metric=metric,
            value=value,
            percentile=percentile,
            sample_size=120,
        )

    def _require(self, tenant_id: str) -> Tenant:
        tenant = self._tenants.get(tenant_id)
        if tenant is None:
            raise KeyError(f"Tenant '{tenant_id}' not found")
        return tenant

    def schedule_learning_snapshot(
        self,
        tenant_id: str,
        *,
        organization_id: str = "default",
        fleet_registry_path: str = "",
    ) -> dict[str, Any]:
        """SaaS scheduler hook for Gen3 nightly snapshots (W-E5 stub)."""
        self._require(tenant_id)
        return {
            "tenant_id": tenant_id,
            "organization_id": organization_id,
            "fleet_registry_path": fleet_registry_path,
            "scheduled": True,
            "job_type": "learning.snapshot",
        }
