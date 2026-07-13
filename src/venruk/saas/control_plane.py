"""GA-11 SaaS control plane — multi-tenant provisioning (Phase 4G)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.saas.models import BenchmarkMetric, SSOSession, Tenant
from venruk.saas.oidc import OIDCVerificationError, verify_oidc_token
from venruk.saas.persistence import TenantPersistence, default_persistence_path
from venruk.trust.tenant import TenantContext, TenantIsolationGuard


class SaaSControlPlane:
    """Multi-tenant provisioning, SSO hooks, opt-in benchmark."""

    SUPPORTED_REGIONS = ("us-east-1", "eu-west-1", "ap-southeast-1")
    SSO_PROVIDERS = ("oidc", "saml")

    def __init__(self, *, persistence: TenantPersistence | None = None) -> None:
        self._tenants: dict[str, Tenant] = {}
        self._guard = TenantIsolationGuard()
        self._sso_sessions: dict[str, SSOSession] = {}
        self._persistence = persistence or self._load_persistence()
        if self._persistence is not None:
            for tenant in self._persistence.list_tenants():
                self._tenants[tenant.tenant_id] = tenant
            for session in self._persistence.list_sso_sessions():
                self._sso_sessions[session.subject] = session

    @staticmethod
    def _load_persistence() -> TenantPersistence | None:
        path = default_persistence_path()
        return TenantPersistence(path) if path else None

    def _persist_tenant(self, tenant: Tenant) -> None:
        if self._persistence is not None:
            self._persistence.upsert_tenant(tenant)

    def _persist_session(self, session: SSOSession) -> None:
        if self._persistence is not None:
            self._persistence.save_sso_session(session)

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
        sso_meta = tenant.metadata.get("sso", {})
        jwks_uri = sso_meta.get("jwks_uri")
        jwks_raw = sso_meta.get("jwks")
        jwks = jwks_raw if isinstance(jwks_raw, dict) else None
        import os

        auth_mode = os.environ.get("VENRUK_AUTH_MODE", "solo").lower()
        require_jwks = bool(sso_meta.get("require_jwks", False)) or auth_mode == "production"
        try:
            if jwks_uri:
                from venruk.saas.jwks_provider import JwksProvider

                jwks = JwksProvider(str(jwks_uri)).get_jwks_for_token(id_token)
            if jwks is not None:
                claims = verify_oidc_token(
                    id_token,
                    expected_issuer=str(sso_meta.get("issuer", issuer or "")),
                    expected_audience=str(sso_meta.get("audience", "venruk-api")),
                    jwks=jwks,
                )
            elif require_jwks:
                raise ValueError("JWKS required in production auth mode")
            else:
                claims = verify_oidc_token(
                    id_token,
                    expected_issuer=str(sso_meta.get("issuer", issuer or "")),
                    expected_audience=str(sso_meta.get("audience", "venruk-api")),
                    jwks_verified=require_jwks,
                )
        except OIDCVerificationError as exc:
            raise ValueError(str(exc)) from exc
        session = SSOSession(
            tenant_id=tenant_id,
            subject=claims.subject or subject,
            provider="oidc",
            id_token_hash=claims.token_hash,
        )
        self._sso_sessions[session.subject] = session
        self._persist_session(session)
        return session

    def get_sso_session(self, subject: str) -> SSOSession | None:
        return self._sso_sessions.get(subject)

    def logout_sso(self, subject: str) -> bool:
        """Invalidate SSO session (P4-S2 session management)."""
        session = self._sso_sessions.pop(subject, None)
        if session is None:
            return False
        if self._persistence is not None:
            self._persistence.delete_sso_session(subject)
        return True

    def assert_sso_ready_for_profile(self, profile: str, *, tenant_id: str | None = None) -> None:
        """Ensure tenant SSO is configured when Organization+ enforcement is on."""
        from venruk.trust.sso_policy import SSOEnforcementError, assert_sso_configured, sso_enforcement_enabled

        if not sso_enforcement_enabled():
            return
        tid = tenant_id
        if not tid:
            keys = list(self._tenants.keys())
            if not keys:
                raise SSOEnforcementError("No tenant provisioned for SSO enforcement")
            tid = keys[0]
        tenant = self._require(tid)
        assert_sso_configured(tenant_sso_configured=tenant.sso_configured, profile=profile)

    def provision(
        self,
        tenant_id: str,
        name: str,
        *,
        region: str = "us-east-1",
        data_residency: str | None = None,
    ) -> Tenant:
        from venruk.saas.region_cells import default_residency_for_region, resolve_cell

        if region not in self.SUPPORTED_REGIONS and region != "on-prem":
            raise ValueError(f"Region '{region}' not supported")
        residency = data_residency or default_residency_for_region(region)
        cell = resolve_cell(region)
        from venruk.store.residency import normalize_residency

        if normalize_residency(residency) != cell.residency and region != "on-prem":
            raise ValueError(
                f"data_residency={residency!r} incompatible with region={region!r} "
                f"(cell residency={cell.residency!r})"
            )
        tenant = Tenant(
            tenant_id=tenant_id,
            name=name,
            region=region,
            data_residency=residency,
        )
        self._tenants[tenant_id] = tenant
        self._persist_tenant(tenant)
        return tenant

    def provision_eu(self, tenant_id: str, name: str) -> Tenant:
        """Provision tenant in EU cell — data residency locked to ``eu`` (P6-6)."""
        return self.provision(tenant_id, name, region="eu-west-1", data_residency="eu")

    def provision_private_cell(
        self,
        tenant_id: str,
        name: str,
        *,
        data_residency: str = "other",
    ) -> Tenant:
        """Dedicated/on-prem cell provisioning."""
        return self.provision(
            tenant_id,
            name,
            region="on-prem",
            data_residency=data_residency,
        )

    def assert_tenant_cell(self, tenant_id: str, active_cloud_region: str) -> None:
        """Reject operations when tenant residency does not match deployment cell."""
        from venruk.saas.region_cells import assert_tenant_in_cell, resolve_cell

        tenant = self._require(tenant_id)
        cell = resolve_cell(active_cloud_region)
        assert_tenant_in_cell(tenant.data_residency, cell)

    def residency_demo(self, tenant_id: str, *, cloud_region: str) -> dict[str, object]:
        from venruk.saas.region_cells import residency_demo_payload

        self._require(tenant_id)
        return residency_demo_payload(tenant_id, cloud_region=cloud_region)

    def configure_sso(self, tenant_id: str, provider: str, config: dict[str, Any]) -> Tenant:
        if provider not in self.SSO_PROVIDERS:
            raise ValueError(f"SSO provider '{provider}' not supported")
        tenant = self._require(tenant_id)
        tenant.sso_provider = provider
        tenant.sso_configured = True
        tenant.metadata["sso"] = {k: v for k, v in config.items() if k != "client_secret"}
        self._persist_tenant(tenant)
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

    def benchmark(
        self,
        metric: str,
        value: float,
        *,
        tenant_id: str = "",
        cohort_key: str = "general|medium|tech",
        project_root: Path | None = None,
    ) -> BenchmarkMetric:
        """Opt-in anonymous benchmark comparison (Phase 4G.4 production)."""
        if project_root is not None:
            from venruk.saas.benchmark_service import OutcomeBenchmarkService

            service = OutcomeBenchmarkService(project_root)
            return service.benchmark(
                tenant_id=tenant_id or "default",
                metric=metric,
                value=value,
                cohort_key=cohort_key,
            )
        percentile = min(99, max(1, int(value * 10) % 100))
        return BenchmarkMetric(
            metric=metric,
            value=value,
            percentile=percentile,
            sample_size=120,
        )

    def set_benchmark_opt_in(self, tenant_id: str, enabled: bool, *, project_root: Path) -> dict[str, Any]:
        """Enable/disable anonymized outcome contribution for a tenant."""
        self._require(tenant_id)
        from venruk.saas.benchmark_service import OutcomeBenchmarkService

        return OutcomeBenchmarkService(project_root).set_opt_in(tenant_id, enabled)

    def contribute_benchmark_outcome(
        self,
        tenant_id: str,
        *,
        cohort_key: str,
        metric: str,
        before: float,
        after: float,
        project_root: Path,
    ) -> dict[str, Any]:
        """Record anonymized before/after outcome for cohort aggregation."""
        self._require(tenant_id)
        from venruk.saas.benchmark_service import OutcomeBenchmarkService

        return OutcomeBenchmarkService(project_root).contribute_outcome(
            tenant_id=tenant_id,
            cohort_key=cohort_key,
            metric=metric,
            before=before,
            after=after,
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
        project_root: str = ".",
    ) -> dict[str, Any]:
        """SaaS scheduler hook for Gen3 snapshots — enqueues ``learning.snapshot`` job (P6-4)."""
        self._require(tenant_id)
        from venruk.app.job_contracts import LearningSnapshotJob
        from venruk.app.job_orchestrator import get_job_orchestrator

        record = get_job_orchestrator().submit_learning_snapshot(
            LearningSnapshotJob(
                tenant_id=tenant_id,
                organization_id=organization_id,
                project_root=project_root,
                fleet_registry_path=fleet_registry_path,
            )
        )
        return {
            "tenant_id": tenant_id,
            "organization_id": organization_id,
            "fleet_registry_path": fleet_registry_path,
            "project_root": project_root,
            "scheduled": True,
            "job_type": "learning.snapshot",
            "job_id": record.job_id,
            "status": record.status.value,
        }


__all__ = ["BenchmarkMetric", "SSOSession", "SaaSControlPlane", "Tenant"]
