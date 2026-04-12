# ADR-003: Deployment Profile

**Status:** Accepted  
**Date:** 2026-06-26  
**Deciders:** Principal Architect, Product  

---

## Context

Venruk serves solo developers through Fortune 500 enterprises. Forking the backend into separate products ("Venruk Lite" vs "Venruk Enterprise") would duplicate engines and violate the Platform Engineering Constitution.

Users need different **UX and activation depth**, not different intelligence engines.

## Decision

Introduce `DeploymentProfile` enum with four values:

| Profile | Active generations | Typical user |
|---|---|---|
| `solo` | Gen1 only | Individual developer |
| `team` | Gen1 + light Gen2 | Small team, PR gates |
| `organization` | Gen1 + Gen2 + Gen3 | Engineering org, fleet |
| `enterprise` | Gen1–3 + Trust + Gen4/5 when available | F500, compliance |

Configuration lives in `.venruk.yml`:

```yaml
deployment:
  profile: solo  # solo | team | organization | enterprise
  store_path: null  # optional override
  fleet_registry_path: null
  enable_scheduled_snapshots: false
```

`IntelligenceRuntimeOrchestrator` reads this profile and gates Gen2/Gen3 steps.

CLI progressive disclosure: Solo users see `scan`, `intelligence`, `attack-path`; fleet/org commands hidden or show upgrade message.

## Alternatives Considered

| Alternative | Rejected because |
|---|---|
| Separate SKUs with forked code | Maintenance nightmare; breaks compound memory |
| Feature flags only (no named profiles | Poor onboarding; enterprises need named tiers for procurement |
| SaaS-only tier gating | Air-gapped and solo devs must use same model |

## Consequences

**Positive**

- One codebase, four buyer experiences
- Billing can map to profile + limits later
- Upgrade path preserves all accumulated intelligence

**Negative**

- Config schema version must evolve carefully
- Tests must cover all four profile paths

## Implementation

- Module: `src/venruk/app/deployment_profile.py`
- Config: extend `VenrukConfig` in `src/venruk/core/config.py`
- Reference: [PRODUCT_TIER_AND_ACCESS_MODEL.md](../architecture/04-product/PRODUCT_TIER_AND_ACCESS_MODEL.md)

---

*Related: ADR-002 Intelligence Runtime Orchestrator.*
