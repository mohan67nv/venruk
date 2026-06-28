# ADR-023: Marketplace Revocation and Key Rotation (P6-13)

**Status:** Accepted  
**Date:** 2026-07-01  
**Context:** P6-E5; ADR-020 covers signing only — revocation deferred to P6-13 per blueprint

## Decision

1. Maintain a filesystem **`RevocationStore`** at `marketplace/revocations.json`.
2. **`MarketplaceService`** blocks enable/install on revoked plugins and auto-disables on revoke.
3. **`ConnectorCertificationPipeline`** adds `not_revoked` check when `revocation_store` is supplied.
4. Admin API routes: `GET /api/marketplace/revocations`, `POST .../revoke`, `POST /api/marketplace/signing/rotate`.
5. Key rotation revokes all manifests signed with the compromised key id.

## Compromised plugin response

1. Revoke plugin via admin API (SIEM audit event recommended).
2. Auto-disable enabled installs.
3. Re-sign replacement manifest with new platform key.
4. Re-run certification pipeline before re-enable.

## References

- [ADR-020-marketplace-connector-signing.md](./ADR-020-marketplace-connector-signing.md)
- [PHASE6_ARCH_BLUEPRINT.md](../architecture/03-integration/phase6/PHASE6_ARCH_BLUEPRINT.md) §5
