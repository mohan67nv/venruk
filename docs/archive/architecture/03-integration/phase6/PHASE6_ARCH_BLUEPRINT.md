# PHASE6-ARCH v1.0 — Full-Stack Parity Layers 4–6 + Procurement (FROZEN)

**Version:** 1.0.0  
**Status:** ✅ **Architecture Frozen** — Sprint P6-1 (2026-07-01)  
**Governs:** Epics P6-E1 through P6-E9 (Phase 6 only)  
**Depends on:** Phase 5 frozen, Platform Qualification GATE-D2 GO (MRP-16), ADR-010/012/013  
**Authorization:** [PQP6_PHASE6_IMPLEMENTATION_AUTHORIZATION.md](../../../platform_qualification/PQP6_PHASE6_IMPLEMENTATION_AUTHORIZATION.md)  
**Sprint plan:** [PHASE6_SPRINT_PLAN.md](../PHASE6_SPRINT_PLAN.md)  
**2031 spec:** [FINAL_VENRUK_2031.md](../../05-face(B)/FINAL_VENRUK_2031.md)

> **No Phase 6 feature implementation in this document.** Architecture and composition contracts only. Implementation follows reject-first gap audit per sprint P6-2 through P6-18.

---

## Executive summary

Phase 6 delivers **Parity Layers 4–6** — GTM trust, operational scale, ecosystem moat — and **procurement-complete sign-off** (95–98/100). All scale work flows through **frozen seams** from the PQP remediation program:

| Seam | Module | ADR |
|---|---|---|
| Workspace entry | `app/workspace_service.py` | ADR-012 |
| Job orchestration | `app/job_orchestrator.py`, `job_contracts.py` | ADR-013 |
| Tenant routing | `store/tenant_router.py` | ADR-010 |
| Deployable cells | CLI / API / Dashboard / Worker | [DEPLOYABLE_CELLS.md](../../DEPLOYABLE_CELLS.md) |
| Phase 6 gates | `platform/phase6_gates.py` (7/7 PASS) | AR-P6-G1…G7 |

**2031 Adaptive Experience** (P6-E9) is architecture-RC complete (Y31–Y38 green). Phase 6 hardens it for Enterprise production — pgvector, threat SLO, watch mode soak — without modifying the 65 Face widgets.

**Score target:** 90.92 (post-MRP-16) → **95–98/100** at P6-18.

---

## 1. Architectural goals

| ID | Goal | Success measure |
|---|---|---|
| G1 | Operational scale at F500 procurement bar | 2000-repo proof; sub-5min monorepo; hourly fleet (Enterprise) |
| G2 | SaaS worker isolation | Queue-backed jobs; tenant context on every job; cell split per DEPLOYABLE_CELLS |
| G3 | Data residency | EU + US + private cell; GDPR erasure at scale |
| G4 | GTM trust | SOC2 Type II path; 99.9% SLA ops; pen test cycle 2; bug bounty |
| G5 | Ecosystem moat | Signed marketplace; 4+ certified connectors; custom rule SDK |
| G6 | Procurement sign-off | RFP scorecard 95%+; governance packs; north-star verification |
| G7 | 2031 production GA | FINAL_VENRUK_2031 success criteria in production config |

---

## 2. Scope

### In scope (Phase 6)

| Layer | Epics | Summary |
|---|---|---|
| **Layer 4 — GTM trust** | P6-E4, P6-E7 | SOC2 evidence, SLA, pen test #2, bug bounty, ISO/FedRAMP path docs |
| **Layer 5 — Operational scale** | P6-E1, P6-E2, P6-E3 | Incremental scan, worker queue, sharding, residency |
| **Layer 6 — Ecosystem** | P6-E5, P6-E6 | Marketplace, connectors, rule SDK, outcome benchmark |
| **2031 Experience** | P6-E9 | Production hardening of adaptive composition (no widget changes) |
| **Sign-off** | P6-E8 | Procurement complete, gap matrix ≥95%, diagrams |

### Out of scope

- Gen1–Gen4 engine redesign (frozen)
- Face widget modifications (65 widgets frozen per FINAL_VENRUK_FACE)
- SOC2 Type II certificate claim before observation completes (document exception only)
- FedRAMP certification (path document only)

### Already delivered (pre–Phase 6 / MRP-01→16)

| Capability | Evidence |
|---|---|
| WorkspaceService seam | ADR-012, GATE-D2 |
| Job orchestration contracts | ADR-013, phase6 gates G1 |
| Fleet 1000 live | MRP-12 |
| SSO production + pen test exec | MRP-13–14 |
| OIDC JWKS + observability | MRP-12, GATE-C1 |
| 2031 architecture RC | Y31–Y38 green, `test_2031_architecture_green.py` |
| PQP release PASS | MRP-16 GATE-D1, score 90.92 |

---

## 3. Deployable cells (Layer 5)

```
┌──────────┐     ┌──────────┐     ┌─────────────┐
│   CLI    │     │   API    │     │  Dashboard  │
│  laptop  │     │  K8s HPA │     │  K8s HPA    │
└────┬─────┘     └────┬─────┘     └──────┬──────┘
     │                │                   │
     └────────────────┼───────────────────┘
                      ▼
              ┌───────────────┐
              │    Worker     │  ← P6-4 queue consumer
              │  (job queue)  │
              └───────┬───────┘
                      ▼
              IntelligenceStore + tenant_router
```

**P6-4 exit:** Worker process separable from API (Helm independent replica counts).

---

## 4. Scale contracts (P6-E1 / P6-E2)

| Metric | Target | Verification |
|---|---|---|
| Repos per org | 2,000+ | Synthetic fleet proof (P6-5) |
| Large monorepo full scan | < 5 min | CI benchmark gate (P6-2) |
| Incremental scan | < 2 min | Git-aware changed-files path |
| Intelligence re-analyze | < 1 min | Orchestrator batch (P6-3) |
| Enterprise fleet snapshot | Hourly | Control plane cron (P6-4) |

**Hard dependency:** Gen1–Gen3 wiring W-E1 (ScanService persist) before P6-2 incremental cache.

---

## 5. Marketplace contracts (P6-E5)

| Requirement | P6 sprint |
|---|---|
| Plugin manifest schema v1 | P6-7 |
| Cryptographic signing + revocation | P6-7, P6-13 |
| Connector certification pipeline | P6-7 |
| Dashboard install UI | P6-8 |
| SIEM audit forward | P6-7 |

Extends Gen4 marketplace stub — no engine changes in `plugins/loader.py` trust mode.

---

## 6. 2031 experience contracts (P6-E9)

Architecture RC is **complete**. Phase 6 owns **production hardening only**:

| Area | RC status | Phase 6 work |
|---|---|---|
| TierFeatureGate + AdaptiveComposition | ✅ Y31 | Production metrics, no frontend tier leak |
| FindingFingerprint + Memory | ✅ Y32 | pgvector production deployment |
| Experience + Personalization | ✅ Y33 | Intent accuracy monitoring |
| Domain matrix (Org, Threat, …) | ✅ Y34 | SSE + rate limits at scale |
| Reasoning augmentation | ✅ Y35 | ModelRouter cost caps per tenant |
| Ten capabilities + watch | ✅ Y36 | `venruk watch` soak; 5s patch SLO |
| Architecture tests | ✅ Y37–Y38 | Gate-path inclusion; persona matrix |

**Absolute rule (unchanged):** No modifications to 65 widget components.

---

## 7. Governance exit (P6-E18)

| Officer | Pack | Blocking? |
|---|---|---|
| Privacy | GDPR erasure, DPA, residency demo | Yes for EU GA |
| Audit | SOC2 Type II or documented exception | Yes for F500 claim |
| CISO | Pen test #2 + bug bounty live | Yes |
| Procurement | RFP scorecard 95%+ | Yes |

---

## 8. Related documents

| Document | Role |
|---|---|
| [PHASE6_SPRINT_PLAN.md](../PHASE6_SPRINT_PLAN.md) | Sprint breakdown P6-1…P6-18 |
| [SERVICE_BOUNDARY.md](../SERVICE_BOUNDARY.md) | Phase 6 service seams |
| [CAPABILITY_TAXONOMY_RFC.md](../../CAPABILITY_TAXONOMY_RFC.md) | AR-P6-G2 |
| [FINAL_VENRUK_2031.md](../../05-face(B)/FINAL_VENRUK_2031.md) | 2031 experience spec |
| [PQP_MASTER_REMEDIATION_COMPLETION_REPORT.md](../../../platform_qualification/PQP_MASTER_REMEDIATION_COMPLETION_REPORT.md) | Pre-Phase 6 foundation |

---

*PHASE6-ARCH v1.0.0 — frozen at P6-1 — reject-first audit required before P6-2 coding*
