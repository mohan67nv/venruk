# ADR-019: Org-Level Store Sharding (P6-5)

**Status:** Accepted  
**Date:** 2026-07-01  
**Context:** P6-E2 SaaS scale; ADR-010 deferred sharding

## Decision

1. Org-level partitions live under tenant cells via **`OrgStoreShardRouter`**.
2. Filesystem layout: `{base}/tenants/{tenant_id}/shards/{partition_id}/.venruk/store/`.
3. Partition id = `sha256(org_id) mod 16` (configurable shard count).
4. PostgreSQL deployments use **`postgres_partition_key`** (`{tenant}_{partition}`) for LIST/RANGE partition routing.
5. **`TenantStoreRouter.resolve(..., org_id=...)`** delegates to sharded paths when org is provided.

## Consequences

- Store growth is bounded per org partition instead of per-tenant monolith.
- Existing non-sharded tenant paths remain valid when `org_id` is omitted.
- Billing meters can attribute usage by org via job results.

## References

- [ADR-010 Store Indexes](./ADR-010-store-indexes.md)
- [PHASE6_ARCH_BLUEPRINT.md](../architecture/03-integration/phase6/PHASE6_ARCH_BLUEPRINT.md)
