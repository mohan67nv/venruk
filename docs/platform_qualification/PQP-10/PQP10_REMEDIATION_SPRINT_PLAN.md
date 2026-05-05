# PQP-10 Future Architecture — Remediation Sprint Plan

**Status:** Planning document  
**Source:** [GAP_AUDIT.md](./GAP_AUDIT.md) — score **80/100**, certification **CONDITIONAL PASS**  
**Goal:** Implement Phase 6 P0 seams; close V1 findings; reach **≥ 90/100** before Phase 6 implementation begins.

**Duration:** 6 two-week sprints (12 weeks)  
**Team assumption:** 1 principal architect + 2 backend engineers

**Primary reference:** [PQP6_ARCHITECTURE_REMEDIATION_SPRINT_PLAN.md](../PQP-6/PQP6_ARCHITECTURE_REMEDIATION_SPRINT_PLAN.md)  
**Register:** [PQP_PHASE6_RECOMMENDATIONS.md](../PQP_PHASE6_RECOMMENDATIONS.md)

---

## Finding inventory

| ID | Class | Finding | Sprint | Status |
|---:|---|---|---:|---|
| P10-G10-01 | V1 | WorkspaceService execution seam not implemented (P0 Phase 6) | P10-S1, P10-S2 | Open |
| P10-G10-02 | V1 | 1000-repo fleet not live-tested | P10-S3 | Open |

**Phase 6 candidates:**

| ID | Item | Priority | Sprint |
|---|---|---|---|
| DR-P6-001 | WorkspaceService seam | P0 | P10-S1, P10-S2 |
| DR-P6-002 | Job orchestration for fleet | P1 | P10-S2, P10-S3 |
| CAP-P6-001 | Multi-tenant store isolation | P1 | P10-S4 (cross-ref IF IS5) |
| CAP-P6-002 | Observability stack | P0 | P10-S4 (cross-ref IF IS6) |

---

## Epic map

| Epic | Name | Sprints |
|---|---|---:|
| P10-E1 | WorkspaceService contract + ADR | P10-S0, P10-S1 |
| P10-E2 | Orchestrator integration (no bypass) | P10-S2 |
| P10-E3 | Job orchestration seam | P10-S3 |
| P10-E4 | Phase 6 gate verification | P10-S4 |
| P10-E5 | PQP-10 re-qualification | P10-S5 |

---

## Sprint P10-S0 (Weeks 1–2) — Architecture baseline

| Task | Deliverable | Finding |
|---|---|---|
| Publish ADR: WorkspaceService as sole workspace composition seam | ADR-012 | P10-G10-01 |
| Document bypass paths (`create_workspace()` direct calls) | audit list | P10-G10-01 |
| Align with PQP-6 AR AS2 job/service contracts | cross-ref | P10-G10-01 |

**Exit:** ADR approved; bypass inventory complete.

---

## Sprint P10-S1 (Weeks 3–4) — WorkspaceService implementation

| Task | Deliverable | Finding |
|---|---|---|
| Implement `WorkspaceService.build()` as orchestrator-only entry | `platform/workspace_service.py` | P10-G10-01 |
| Deprecate direct `create_workspace()` in dashboard/API | shims + warnings | P10-G10-01 |
| Characterization tests: all surfaces use WorkspaceService | tests | P10-G10-01 |

**Exit:** Dashboard/API route through WorkspaceService (cross-ref IR S2).

---

## Sprint P10-S2 (Weeks 5–6) — Job orchestration contract

| Task | Deliverable | Finding |
|---|---|---|
| Define JobQueue / FleetScanJob contracts | ADR + interfaces | DR-P6-002 |
| Stub async fleet scan worker | job module | DR-P6-002 |
| Wire orchestrator to job seam for Organization+ profile | integration | P10-G10-01 |

**Exit:** Fleet scans schedulable; not synchronous-only.

---

## Sprint P10-S3 (Weeks 7–8) — 1000-repo qualification

| Task | Deliverable | Finding |
|---|---|---|
| Execute 1000-repo test with job queue (or validated extrapolation) | evidence | P10-G10-02 |
| Compare PQP-5 simulated 670s vs job-queue measured | report | P10-G10-02 |
| Phase 6 scale gate: fleet wall time acceptable with queue | gate doc | P10-G10-02 |

**Exit:** 1000-repo path qualified (live or validated model).

---

## Sprint P10-S4 (Weeks 9–10) — Phase 6 gates

| Task | Deliverable | Finding |
|---|---|---|
| Verify 7 Phase 6 architecture gates (PQP-6 AR AS12) | gates report | All |
| Observability stack minimum (Prometheus + deep health) | cross-ref IF IS6 | CAP-P6-002 |
| Multi-tenant store isolation design review | cross-ref IF IS5 | CAP-P6-001 |
| Update [PQP_PHASE6_RECOMMENDATIONS.md](../PQP_PHASE6_RECOMMENDATIONS.md) statuses | register | All |

**Exit:** `PQP6_PHASE6_ARCHITECTURE_CLEARANCE.md` prerequisites met.

---

## Sprint P10-S5 (Weeks 11–12) — Re-qualification

| Task | Deliverable |
|---|---|
| Re-run extensibility tests | evidence v2 |
| Architect sign-off: Phase 6 implementation may begin | clearance |
| PQP10_CLEARANCE.md | sign-off |

**Target score:** ≥ 90/100

---

## Master plan sync

| PQP-10 | Sync with | Reason |
|---|---|---|
| P10-S1 WorkspaceService | PQP-6 IR S2, AR AS2 | Orchestrator hub |
| P10-S2 jobs | PQP-6 AR AS2, IF IS8 | Job queue |
| P10-S3 fleet | PQP-5 P5-S3, IF IS11 | 1000-repo |
| P10-S4 gates | PQP-6 AR AS12 | Phase 6 clearance |
| P10-S4 observability | PQP-6 IF IS6 | CAP-P6-002 |

**Rule:** Phase 6 feature work **blocked** until P10-S4 gates green + PQP-6 architecture clearance.

---

## Sign-off checklist

- [ ] WorkspaceService ADR + implementation  
- [ ] No production bypass of orchestrator  
- [ ] Job orchestration contract defined  
- [ ] 1000-repo fleet qualified  
- [ ] Phase 6 architecture gates verified  
- [ ] PQP-10 score ≥ 90/100  
- [ ] Phase 6 implementation authorized  
