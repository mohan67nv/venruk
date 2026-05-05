# ADR-002: Intelligence Runtime Orchestrator

**Status:** Accepted  
**Date:** 2026-06-26  
**Deciders:** Principal Architect, Platform Engineering  

---

## Context

Venruk has separate **write plane** (`venruk scan`) and **read plane** (Gen1–3 engines). The Intelligence Store bridge exists but is not wired into the default CLI path (flaw F1). Gen2 and Gen3 require manual API orchestration (flaws F3, F4).

Enterprises and solo developers expect one governed workflow: scan → persist → analyze → memory → fleet notify → learning snapshot.

The Platform Engineering Constitution permits **composition over frozen generations**. An orchestrator is composition, not Gen6.

## Decision

Introduce `IntelligenceRuntimeOrchestrator` in `src/venruk/app/runtime_orchestrator.py`:

1. Reads `DeploymentProfile` from project config.
2. Runs or loads scan results into `IntelligenceStore`.
3. Builds `IntelligenceContext` via `IntelligenceContextProvider`.
4. Invokes `EngineeringIntelligencePlatform.analyze()` and `RepositoryMemory.merge_scan()`.
5. When profile enables Gen2: calls `EngineeringIntelligenceFabric.notify_scan_complete()`.
6. When profile enables Gen3 and policy demands: calls `LearningFabric.snapshot_now()`.
7. Emits unified diagnostics and provenance for the full run.

The orchestrator is **profile-aware**: disabled steps no-op with a clear diagnostic message.

## Alternatives Considered

| Alternative | Rejected because |
|---|---|
| Wire scan CLI directly to Gen1 | Duplicates orchestration in CI, dashboard, and API |
| New Gen6 generation | Violates generational freeze; orchestration is not intelligence |
| Separate "Venruk Enterprise" product fork | Violates one-platform principle |

## Consequences

**Positive**

- Single operator entry point: `venruk intelligence run`
- Fixes F1, F2, F3, F4 without redesigning frozen engines
- Enables progressive disclosure by profile

**Negative**

- Additional composition layer to maintain
- All surfaces (CLI, API, GitHub App) must call orchestrator, not raw engines

## Security Appendix (Store Write Path Threat Model)

| Threat | Mitigation |
|---|---|
| Tampered scan artifact on disk | TF-2 `integrity_hash` on `StoreWriter` (Phase 2) |
| Unauthorized store write | TF-3 RBAC at store boundary (Phase 2) |
| Cross-tenant data leak | TF-5 tenant isolation (Phase 3+) |
| Scan data exfiltration via copilot | Gen4 read-only; evidence grounding only |

**Privacy officer note:** Scan artifacts persist findings, graph metadata, and ownership — same data already produced by scan. No new collection beyond existing scan pipeline.

## Implementation

- Module: `src/venruk/app/runtime_orchestrator.py`
- CLI: `src/venruk/cli/commands/intelligence.py`
- Related: ADR-003 DeploymentProfile

---

*Supersedes ad-hoc manual orchestration documented in ENTERPRISE_ARCHITECTURE_ASSESSMENT §5.3.*
