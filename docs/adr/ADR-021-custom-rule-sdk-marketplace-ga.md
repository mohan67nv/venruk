# ADR-021: Custom Rule SDK and Marketplace GA (P6-8)

**Status:** Accepted  
**Date:** 2026-07-01  
**Context:** P6-E5/E6 marketplace GA + org-specific rules

## Decision

1. Dashboard exposes marketplace APIs at `/api/marketplace/*` for connector list/enable/disable.
2. Org custom rules use **`CustomRuleSDK`** — declarative pattern rules compiled to `RuleDefinition`.
3. **`RulePackPublisher`** signs packs with Ed25519 and persists under `.venruk/rulepacks/published/`.
4. Partner deployments documented in **`PARTNER_CHANNEL_DEPLOY_GUIDE.md`**.

## References

- [ADR-020 Marketplace Connector Signing](./ADR-020-marketplace-connector-signing.md)
- Phase 5 rulepack foundation (`scanners/rulepack/`)
