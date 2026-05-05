# ADR-005: Phase 5 Parity Layers Architecture Freeze

**Status:** Accepted — Architecture Frozen  
**Date:** 2026-06-27  
**Sprint:** P5-1  
**Deciders:** Principal Platform Architect

---

## Context

Phase 5 delivers Full-Stack Parity Layers 1–3 (specialist depth, runtime bridge, product surfaces) to raise product score from ~90 to 93–95/100. Gen1–Gen4 and Platform Integration Sprint v1.0 are permanently frozen. Phase 5 requires a frozen architectural contract before implementation (same discipline as GA-10 / Gen4).

Without a blueprint, Phase 5 risks:
- Duplicating intelligence in new packages
- Split-brain dashboard/cache regression
- Building APM or search index instead of integrating
- GitHub App bypassing orchestrator

---

## Decision

1. Adopt [PHASE5_ARCH_BLUEPRINT.md](../architecture/03-integration/phase5/PHASE5_ARCH_BLUEPRINT.md) v1.0.0 as the **permanent architectural contract** for Phase 5 (Epics P5-E1 through P5-E8).

2. Phase 5 is a **composition layer**, not Generation 6. New code lives primarily in:
   - `integrations/`, `apps/`, `sbom/`, `search/`, `analytics/`, `dashboard/`, scanner extensions

3. **Forbidden in Phase 5:** Internal changes to `intelligence/`, `fabric/`, `learning/`, `copilot/` engine kernels except registry-level extensions approved by ADR.

4. All surfaces must call `IntelligenceRuntimeOrchestrator` or follow [GEN1_3_WIRING_GUIDE.md](../architecture/03-integration/GEN1_3_WIRING_GUIDE.md) data flow.

5. Performance budgets in [PHASE5_PERFORMANCE_BUDGETS.md](../architecture/03-integration/phase5/PHASE5_PERFORMANCE_BUDGETS.md) are contractual; enforced by CI SLA harness.

6. Sprint P5-2 may begin immediately after P5-1 RC certification (RC1 = 0).

---

## Alternatives considered

| Alternative | Rejected because |
|---|---|
| Phase 5 as Gen6 redesign | Violates generational freeze; unnecessary |
| Implement without blueprint | Caused GA-10 omission repeat; blocked by sprint plan |
| Build in-repo search index | Violates integrate-don't-rebuild; Sourcegraph connector sufficient |
| Cache-backed dashboard for perf | Violates W-E2 store-only wiring |

---

## Consequences

**Positive:**
- P5-2 through P5-13 proceed without architectural redesign
- Clear package ownership and API contracts
- Procurement-credible parity path documented

**Negative:**
- Connector dependencies (Sourcegraph, Datadog) create partner availability risk
- GitHub App review timeline external to Venruk

---

## Compliance

| Check | Status |
|---|---|
| Gap audit RC1 | 0 |
| Architecture RC | PASS 96/100 |
| Constitution alignment | Yes |

**Related:** ADR-002 (Orchestrator), ADR-003 (DeploymentProfile), ADR-004 (Gen4 freeze)
