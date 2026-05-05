"""TF-5 Multi-tenancy."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TenantContext:
    tenant_id: str
    region: str = "us-east-1"


class TenantIsolationGuard:
    """Reject cross-tenant resource access."""

    def check(self, request_tenant: str, resource_tenant: str) -> None:
        if request_tenant != resource_tenant:
            raise PermissionError(
                f"Tenant isolation violation: {request_tenant} cannot access {resource_tenant}"
            )
