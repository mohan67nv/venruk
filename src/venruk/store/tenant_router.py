"""Tenant-scoped store routing — MRP-10 / IF IS10."""
from __future__ import annotations

import os
from pathlib import Path

from venruk.store import StoreFactory
from venruk.store._base import IntelligenceStore
from venruk.trust.identity import IdentityContext


class TenantStoreRouter:
    """Resolve intelligence store paths per tenant for Org+ deployments."""

    def __init__(self, base_root: Path | str) -> None:
        self._base = Path(base_root).resolve()

    def store_root(self, tenant_id: str, org_id: str | None = None) -> Path:
        if org_id:
            from venruk.store.sharding import OrgStoreShardRouter

            return OrgStoreShardRouter(self._base).store_root(tenant_id, org_id)
        safe = tenant_id.replace("/", "_").replace("..", "_")
        return self._base / "tenants" / safe / ".venruk" / "store"

    def resolve(
        self,
        tenant_id: str,
        *,
        org_id: str | None = None,
        identity: IdentityContext | None = None,
        backend: str | None = None,
    ) -> IntelligenceStore:
        if org_id:
            from venruk.store.sharding import OrgStoreShardRouter

            return OrgStoreShardRouter(self._base).resolve(
                tenant_id,
                org_id,
                identity=identity,
                backend=backend,
            )
        backend_name = backend or os.environ.get("VENRUK_STORE_BACKEND", "filesystem")
        if backend_name == "postgresql":
            store = StoreFactory.resolve(self._base, backend="postgresql")
        else:
            tenant_project = self.store_root(tenant_id).parent.parent
            tenant_project.mkdir(parents=True, exist_ok=True)
            store = StoreFactory.create(tenant_project, backend="filesystem")
        if identity and hasattr(store, "bind_identity"):
            store.bind_identity(identity)
        return store
