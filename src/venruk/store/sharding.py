"""P6-5 — org-level store sharding within tenant partitions (ADR-019)."""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path

from venruk.store import StoreFactory
from venruk.store._base import IntelligenceStore
from venruk.trust.identity import IdentityContext

DEFAULT_SHARD_COUNT = 16


@dataclass(frozen=True)
class StoreShardSpec:
    tenant_id: str
    org_id: str
    partition_id: str
    store_root: Path
    backend: str
    postgres_partition_key: str

    def to_dict(self) -> dict[str, str]:
        return {
            "tenant_id": self.tenant_id,
            "org_id": self.org_id,
            "partition_id": self.partition_id,
            "store_root": str(self.store_root),
            "backend": self.backend,
            "postgres_partition_key": self.postgres_partition_key,
        }


class OrgStoreShardRouter:
    """
    Route intelligence stores to org-level partitions under a tenant cell.

    Filesystem layout::
        {base}/tenants/{tenant_id}/shards/{partition_id}/.venruk/store/

    PostgreSQL uses ``postgres_partition_key`` for org-scoped LIST/RANGE partitions.
    """

    def __init__(
        self,
        base_root: Path | str,
        *,
        shard_count: int = DEFAULT_SHARD_COUNT,
    ) -> None:
        self._base = Path(base_root).resolve()
        self._shard_count = max(1, shard_count)

    @staticmethod
    def _safe_segment(value: str) -> str:
        return value.replace("/", "_").replace("..", "_")

    def partition_id(self, org_id: str) -> str:
        digest = hashlib.sha256(org_id.encode()).hexdigest()
        bucket = int(digest[:8], 16) % self._shard_count
        return f"{bucket:04d}"

    def postgres_partition_key(self, tenant_id: str, org_id: str) -> str:
        return f"{self._safe_segment(tenant_id)}_{self.partition_id(org_id)}"

    def store_root(self, tenant_id: str, org_id: str) -> Path:
        safe_tenant = self._safe_segment(tenant_id)
        partition = self.partition_id(org_id)
        return (
            self._base
            / "tenants"
            / safe_tenant
            / "shards"
            / partition
            / ".venruk"
            / "store"
        )

    def describe_shard(self, tenant_id: str, org_id: str, *, backend: str | None = None) -> StoreShardSpec:
        backend_name = backend or os.environ.get("VENRUK_STORE_BACKEND", "filesystem")
        root = self.store_root(tenant_id, org_id)
        return StoreShardSpec(
            tenant_id=tenant_id,
            org_id=org_id,
            partition_id=self.partition_id(org_id),
            store_root=root,
            backend=backend_name,
            postgres_partition_key=self.postgres_partition_key(tenant_id, org_id),
        )

    def list_shards(self, tenant_id: str) -> tuple[str, ...]:
        safe_tenant = self._safe_segment(tenant_id)
        shard_dir = self._base / "tenants" / safe_tenant / "shards"
        if not shard_dir.is_dir():
            return tuple(f"{i:04d}" for i in range(self._shard_count))
        found = sorted(p.name for p in shard_dir.iterdir() if p.is_dir())
        return tuple(found) if found else tuple(f"{i:04d}" for i in range(self._shard_count))

    def resolve(
        self,
        tenant_id: str,
        org_id: str,
        *,
        identity: IdentityContext | None = None,
        backend: str | None = None,
    ) -> IntelligenceStore:
        backend_name = backend or os.environ.get("VENRUK_STORE_BACKEND", "filesystem")
        if backend_name == "postgresql":
            store = StoreFactory.resolve(self._base, backend="postgresql")
        else:
            tenant_project = self.store_root(tenant_id, org_id).parent.parent
            tenant_project.mkdir(parents=True, exist_ok=True)
            store = StoreFactory.create(tenant_project, backend="filesystem")
        if identity and hasattr(store, "bind_identity"):
            store.bind_identity(identity)
        return store
