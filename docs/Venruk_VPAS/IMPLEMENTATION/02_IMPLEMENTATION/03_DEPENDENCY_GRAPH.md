# Dependency Graph — Implementation Reality

**Date:** 2026-07-05 (Sprint 0 update)  
**Verifier:** Cursor  
**Canonical order:** VPAS `00_VPAS_MASTER_INDEX.md` §3  
**Violations:** Listed in §4 (with sprint owners)

---

## 1. Canonical VPAS Dependency (required)

```mermaid
flowchart TB
    F[Part 01 Foundation] --> PC[Part 02 Platform Core]
    PC --> PI[Part 03 Platform Intelligence]
    PI --> R[Part 04 Engineering Reasoning]
    R --> E[Part 05 Engineering Experience]
    E --> P[Part 06 Presentation Platform]
    P --> OS[Part 07 Engineering OS]
    OS --> EN[Part 08 Enterprise Platform]
    EN --> FU[Part 09 Future Evolution]
```

---

## 2. Repository Data Flow (verified)

```mermaid
flowchart TB
    subgraph triggers [Triggers]
        CLI[CLI scan/watch/review-pr]
        CI[CI / GitHub]
        API[REST / Jobs API]
    end

    subgraph core [Part 02 Platform Core]
        SS[ScanService]
        PIPE[6-stage Pipeline]
        STORE[(IntelligenceStore)]
        WS[WorkspaceService]
        SNAP[SnapshotStore]
    end

    subgraph intel [Part 03 Intelligence]
        DERIVE[derive_intelligence]
        BUNDLE[IntelligenceBundle]
    end

    subgraph reason [Part 04 Reasoning]
        PRED[PredictionEngine]
        DI[DecisionIntelligence]
        EXPL[Explainability]
    end

    subgraph exp [Part 05 Experience]
        TFG[TierFeatureGate]
        ACE[AdaptiveComposition]
        INTENT[IntentClassifier]
    end

    subgraph pres [Part 06 Presentation]
        FACE[FaceService]
        PROJ[ProjectionBuilder]
        BFF["/api/workspace/* + /v1/api/*"]
        UI[React Shell]
    end

    subgraph hooks [Hook Path - parallel]
        WATCH[venruk watch]
        SSE[SSE streams]
        MAT[Fleet Materializer]
    end

    CLI --> SS
    CI --> SS
    API --> SS
    SS --> PIPE --> STORE
    STORE --> WS --> DERIVE --> BUNDLE
    BUNDLE --> PRED
    BUNDLE --> DI
    BUNDLE --> EXPL
    BUNDLE --> FACE
    TFG --> ACE
    INTENT --> ACE
    FACE --> PROJ --> BFF --> UI
    PIPE -.-> SSE
    WATCH -.-> SSE
    SSE -.-> UI
    STORE -.-> MAT
```

---

## 3. Capability Dependency Levels (Registry)

| Level | Layer | Registry File | Repository Readiness |
|-------|-------|---------------|---------------------|
| L0 | Platform Core | 01_PLATFORM_CORE | **72%** — strongest |
| L1 | Platform Intelligence | 02_PLATFORM_INTELLIGENCE | **47%** |
| L2 | Engineering Reasoning | 03_REASONING (ENG-0200–0213) | **38%** |
| L3 | Engineering Experience | 04_EXPERIENCE | **48%** |
| L4 | Presentation + OS | 05 + 06 | **55%** combined |
| L5 | Enterprise | 07_ENTERPRISE | **47%** |
| L6 | Future | 08_FUTURE | **0%** |

---

## 4. Dependency Violations (repository vs VPAS)

| ID | Violation | Evidence | Severity | Remediation | Sprint Owner |
|----|-----------|----------|----------|-------------|--------------|
| **V-01** | Presentation consumes intelligence before Reasoning runtime exists | `FaceService` calls `derive_intelligence` then projections directly; reasoning runtime missing | Medium | Add Reasoning Coordinator seam; keep FaceService as consumer only | **Sprint 3** |
| **V-02** | Reasoning split across 3 packages | `reasoning/`, `intelligence/decision_intelligence/`, `intelligence/explainability/`, `fabric/reasoning_engine.py` | **High** | Consolidate under `reasoning/` per VPAS Part 04; deprecate duplicates | **Sprint 3** |
| **V-03** | Experience backend ready; Presentation not wired | `v1_routes.py` exists; `view-routes.ts` uses legacy BFF only | **High** | Wire React to `/v1/api/*` — no VPAS change | **Sprint 5** |
| **V-04** | Three event buses without OS coordinator | `contracts/event_bus.py`, `platform/sse.py`, `platform/event_bus.py` | Medium | Document boundaries (Sprint 1); add OS event routing ENG-0713 (Sprint 6) | **Sprint 1** · **Sprint 6** |
| **V-05** | `policy/` deprecated shim still importable | `policy/__init__.py` warns but active; 8 callers | Low | Migrate callers to `governance/`; remove shim | **Sprint 8** (inventory Sprint 0) |
| **V-06** | `ecosystem` imports scanner publish | `ecosystem/marketplace_service.py` → `scanners.rulepack.publish` | Low | Allowed — marketplace boundary, not dashboard | N/A — accepted |
| **V-07** | Enterprise fleet before Portfolio Management | `enterprise/portfolio.py` on materialized store | Medium | Sharded portfolio at fleet scale | **Sprint 7 — CLOSED** |
| **V-08** | Capability Registry doc duplicate | `03_REASONING_CAPABILITIES.md` was copy of 02 | **High** | Fix implementation artifact only | ✅ **Sprint 0 — CLOSED** |
| **V-09** | Intelligence package bypasses named coordinators | 148 files flat under `intelligence/` | Medium | Introduce coordinator facades per ENG-0100 | **Sprint 2** |
| **V-10** | Future code paths in production tree | `intelligence/evolution/`, `autonomous/` | Low | Gate behind feature flags / Gen10 program | **Sprint 6** |

---

## 5. Import Law Compliance (dependency boundary)

**Enforced by:** `tests/architecture/layer_import_law.py`, `test_layer_imports_green.py`

| Consumer | Forbidden imports | Status |
|----------|-------------------|--------|
| `projections/` | scanners, pipeline, stages, app | ✅ PASS |
| `platform/composition.py` | scanners, pipeline, stages | ✅ PASS |
| `dashboard/*.py` | scanners, pipeline, stages | ✅ PASS |
| TS widgets | raw fetch, venruk.* backend | ✅ PASS |

**Correct seam:**

```
Presentation → FaceService → WorkspaceService → ScanService → Pipeline → Scanners
```

---

## 6. Recommended Dependency Fix Order

```
1. ENG-0008 Capability Registry runtime (enables all coordinators)
2. ENG-0007 Contract Plane completion
3. Part 04 Reasoning consolidation (unblocks Experience decisions)
4. ENG-0305 + ENG-0407 frontend wire (unblocks 2031 RC)
5. ENG-0712 Command Bus + ENG-0700 OS Coordinator
6. ENG-0812 Portfolio on fleet materializer
```

---

## 7. Dependency Graph — Mermaid (implementation plan)

```mermaid
flowchart LR
    subgraph sprint_next [Highest Priority Sprint]
        CR[Capability Registry runtime]
        CP[Contract Plane]
        RC[Reasoning Consolidation]
        FW[2031 Frontend Wire]
    end

    CR --> CP
    CP --> RC
    RC --> FW
    FW --> OS[OS Coordinator]
    OS --> ENT[Enterprise Portfolio]
```

Cursor SHALL update violations when repository changes. VPAS dependency order is immutable.
