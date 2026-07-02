# ADR-020: Marketplace Connector Signing (P6-7)

**Status:** Accepted  
**Date:** 2026-07-01  
**Context:** P6-E5; Gen4 marketplace stub deferred signing to Phase 6

## Decision

1. Connector manifests use **`connector_manifest.v1`** schema (`ecosystem/manifest.py`).
2. Platform signs manifests with **Ed25519** (`ecosystem/signing.py`).
3. **`ConnectorCertificationPipeline`** gates: manifest valid, signature valid, integration smoke.
4. Certified connectors register in **`MarketplaceRegistry`** (filesystem JSON).
5. Audit events forward to SIEM via **`integrations/siem_export.py`** (Splunk HEC + Datadog logs).

## Baseline certified connectors (P6-7)

| plugin_id | Category |
|---|---|
| backstage | portal |
| jira | workflow |
| pagerduty | incident |
| slack | messaging |

## References

- [PHASE6_ARCH_BLUEPRINT.md](../architecture/03-integration/phase6/PHASE6_ARCH_BLUEPRINT.md) §5
- Gen4 stub: `copilot/marketplace/contracts.py` (unchanged — copilot plugins separate)
