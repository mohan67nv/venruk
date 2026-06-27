"""P6-5 — org-level store sharding."""
from __future__ import annotations

from venruk.store.sharding import OrgStoreShardRouter
from venruk.store.tenant_router import TenantStoreRouter
from venruk.trust.identity import IdentityContext


def test_org_shard_partition_is_deterministic() -> None:
    router = OrgStoreShardRouter("/tmp/saas")
    assert router.partition_id("org-alpha") == router.partition_id("org-alpha")
    assert router.partition_id("org-alpha") != router.partition_id("org-beta")


def test_org_shards_isolate_store_roots(tmp_path) -> None:
    router = OrgStoreShardRouter(tmp_path / "saas-root")
    root_a = router.store_root("tenant-a", "org-1")
    root_b = router.store_root("tenant-a", "org-2")
    assert root_a != root_b
    assert "shards" in str(root_a)
    assert router.describe_shard("tenant-a", "org-1").postgres_partition_key.startswith("tenant-a_")


def test_tenant_router_delegates_org_sharding(tmp_path) -> None:
    router = TenantStoreRouter(tmp_path / "saas-root")
    store = router.resolve(
        "tenant-x",
        org_id="org-shard",
        identity=IdentityContext(subject_id="u1", tenant_id="tenant-x"),
    )
    assert store is not None
    shard_root = router.store_root("tenant-x", org_id="org-shard")
    assert shard_root.is_dir() or shard_root.parent.is_dir()
