# ADR-025 — MVP Freeze Capability Deferrals

**Status:** Accepted
**Date:** 2026-07-05
**Deciders:** Venruk Architecture Board (via Cursor implementation program)
**Supersedes:** none
**Related:** ADR-006 (Gen5 boundary), ADR-009 (governance domain)

---

## Context

Before Sprint 9 (Product Capabilities), Parts 01–08 underwent a pre-freeze
alignment pass to eliminate architectural flaws and unbound capabilities. Every
ENG-* capability in the registry now either:

1. resolves to a real implementation module and passes an MVP coverage test, or
2. is an explicit, documented deferral recorded here.

The VPAS livetracker rule is: *"Canonical layer % = 100% ✅ OR documented deferral
with ADR."* This ADR is that document.

## Decision

The following capabilities are **intentionally deferred** beyond the MVP freeze.
They are **not** silently missing — each remains registered with `partial`/`missing`
status and is excluded from MVP acceptance by design.

### Gen5 depth deferrals (post-MVP hardening)

| ENG ID | Capability | MVP state | Deferred work |
|--------|------------|-----------|---------------|
| ENG-0004 | Engineering Memory | Session continuity (`EngineeringMemoryService`) | pgvector continuity, full VPAS §14 memory model |
| ENG-0106 | Delivery Intelligence | DORA proxy metrics | Real CI/workflow telemetry |
| ENG-0109 | Memory Intelligence | Store hook + fingerprint | pgvector semantic recall |

### Gen6 deferrals

| ENG ID | Capability | Reason |
|--------|------------|--------|
| ENG-0311 | Experience Analytics | Gen6 analytics plane |
| ENG-0404 | Widget SDK | Gen6 formal SDK package |
| ENG-0715 | System Configuration Manager | Gen6 ops plane |
| ENG-0716 | API Gateway Runtime | Gen6 ops plane |
| ENG-0717 | Cluster Runtime | Gen6 scale-out |
| ENG-0718 | Background Services | Gen6 ops plane |
| ENG-0720 / ENG-0721 | Upgrade/lifecycle managers | Gen6 |
| ENG-0809 | Capability Packs | Gen6 marketplace |
| ENG-0813 | Enterprise Analytics | Gen6 analytics |

### Gen7–Gen8 deferrals

| ENG ID | Capability | Reason |
|--------|------------|--------|
| ENG-0415 | Slack/Teams Renderer | Gen7 |
| ENG-0416 | Wallboard Renderer | Gen7 |
| ENG-0417 | Mobile Renderer | Gen8 |

### Part 09 — Future Evolution

ENG-0900…0907 remain **missing by design** until the Gen10 program.

## Boundary decisions ratified in this pass

1. **Reasoning owns decision models.** `ComparativeDecision`/`DecisionOption`
   canonical home moved to `venruk.reasoning.decision_models`; the deprecated
   `venruk.intelligence.decision_intelligence.models` re-exports for back-compat
   (closes the last reasoning → deprecated-intelligence import; V-02).
2. **Event spine layering.** `EventSpineRouter` (ENG-0006) is the low-level bus
   boundary; `OSEventRouter` (ENG-0713) wraps and routes **through** the spine.
   The spine must never call up into the OS coordinator (no dependency cycle).
3. **policy/ → governance/.** All production callers import from
   `venruk.governance.ci_policy` / `venruk.governance.natural_language`. The
   `venruk.policy` package remains a deprecation shim for one release window
   (ADR-009), scheduled for removal in Sprint 9+.
4. **Adaptive composition API.** `AdaptiveCompositionEngine.compose_personalized`
   is the public entry; consumers no longer reach into the private `_experience`
   attribute.

## Consequences

- MVP freeze is certified at the **capability-binding** level: every in-scope
  ENG-* resolves to a real, importable module with coverage.
- Deferred items are tracked here and in the per-layer livetrackers; they do not
  block Sprint 9.
- The deprecation shim (`venruk.policy`) is retained deliberately; removing it is
  a separate, breaking change gated behind this ADR's release window.
