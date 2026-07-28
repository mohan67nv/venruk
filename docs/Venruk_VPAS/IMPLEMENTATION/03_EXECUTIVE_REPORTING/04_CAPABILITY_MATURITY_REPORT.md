# Capability Maturity Report

**Date:** 2026-07-05  
**Dimension:** Engineering maturity depth only  
**Question:** *How deep is each capability beyond mere binding?*

> Replaces the legacy model: ~~Implemented=100 · Partial=50 · Missing=0~~  
> Coverage (binding) is reported separately in [03_CAPABILITY_COVERAGE_REPORT.md](03_CAPABILITY_COVERAGE_REPORT.md).

---

## Maturity Model

Each ENG-* capability SHALL expose exactly one maturity stage and a numeric score.

| Stage | Score | Definition | Entry criteria |
|-------|-------|------------|----------------|
| **Planning** | 10 | Registered; no runtime module | Catalog entry only |
| **Scaffold** | 25 | Module stub or facade; not production path | Importable but no coordinator/tests |
| **Runtime** | 45 | Core module + coordinator binding | MVP gate or domain deriver live |
| **Integrated** | 60 | Cross-layer integration + dedicated tests | Part green test covers capability |
| **Validated** | 75 | VPAS acceptance criteria met in tests | Feature-complete for MVP scope |
| **Production** | 90 | Production depth; no open P2 gap | Sprint 11 promotion target |
| **Optimized** | 100 | Performance, scale, enterprise hardening | Post-production tuning |

**Promotion rule:** A capability SHALL NOT skip stages. Status moves forward only with test/route evidence.

---

## Legacy → Maturity Mapping

| Legacy catalog status | Default maturity stage | Default score |
|----------------------|------------------------|---------------|
| missing | Planning | 10 |
| partial (coordinator only) | Runtime | 45 |
| partial (part green test) | Integrated | 60 |
| partial (Gen6 flag slice) | Integrated | 60 |
| implemented | Validated | 75 |
| implemented (NE-8 sign-off class) | Production | 90 |

---

## Summary

| Metric | Value | Scope |
|--------|-------|-------|
| Mean maturity score (all 116) | **72%** | Includes Gen10 Planning@10 |
| Mean maturity score (Parts 02–08) | **78%** | Excludes Part 09 |
| Capabilities at Production+ (≥90) | **4** | Compute, Persistence, Workspace, Snapshot class |
| Capabilities at Validated (75–89) | **7** | Presentation implemented set |
| Capabilities at Integrated (60–74) | **~35** | Sprint 1–7 coordinator-bound |
| Capabilities at Runtime (45–59) | **~53** | Partial domains + OS |
| Capabilities at Planning (10) | **17** | Missing + Gen10 |

---

## Maturity by VPAS Part

| Part | Capabilities | Mean score | Dominant stage | Production-ready |
|------|--------------|------------|----------------|------------------|
| 02 Platform Core | 12 | **58%** | Runtime–Integrated | 4 at Validated+ |
| 03 Intelligence | 15 | **52%** | Runtime | 0 |
| 04 Reasoning | 13 | **54%** | Integrated | 0 |
| 05 Experience | 12 | **53%** | Integrated | 0 |
| 06 Presentation | 18 | **61%** | Validated (7 impl) | 7 |
| 07 Engineering OS | 22 | **48%** | Runtime | 0 |
| 08 Enterprise | 16 | **50%** | Runtime | 0 |
| 09 Future Evolution | 8 | **10%** | Planning | 0 (excluded from MVP maturity) |

**Weighted maturity (Parts 02–08):** **52%**

---

## Stage Distribution (Parts 02–08, n=108)

| Stage | Count | % of in-scope |
|-------|-------|---------------|
| Optimized (100) | 0 | 0% |
| Production (90) | 4 | 3.7% |
| Validated (75) | 7 | 6.5% |
| Integrated (60) | 38 | 35.2% |
| Runtime (45) | 50 | 46.3% |
| Scaffold (25) | 0 | 0% |
| Planning (10) | 9 | 8.3% |

---

## Highest-Maturity Capabilities (≥75)

| Capability | Layer | Stage | Score | Evidence |
|------------|-------|-------|-------|----------|
| Compute Plane | Core | Production | 90 | NE-1…NE-8, 6-stage pipeline |
| Persistence Plane | Core | Production | 90 | IntelligenceStore SSOT |
| Engineering Workspace | Core | Production | 90 | WorkspaceService |
| Snapshot Store | Core | Production | 90 | SnapshotStore tiered |
| Engineering Projection Engine | Presentation | Validated | 75 | Projection engine |
| Projection Builder | Presentation | Validated | 75 | 65 widgets |
| Widget Registry | Presentation | Validated | 75 | Catalog + web |
| MCP Server | Presentation | Validated | 75 | MCP integration |
| Web Dashboard | Presentation | Validated | 75 | Next.js shell |
| CLI Interface | Presentation | Validated | 75 | CLI app |
| SARIF Renderer | Presentation | Validated | 75 | SARIF export |

---

## Lowest-Maturity In-Scope Gaps (Planning / Runtime)

| Capability | Current stage | Sprint 11 target |
|------------|---------------|------------------|
| Licensing Runtime | Planning (10) | Production (90) |
| Upgrade Manager | Planning (10) | Integrated (60) → Production |
| Engineering Memory (full) | Runtime (45) | Production (90) |
| Delivery Intelligence | Runtime (45) | Production (90) |
| Layout Engine | Runtime (45) | Production (90) |
| PDF Export (rich) | Runtime (45) | Validated (75) |

Full P2 list: `02_GAP_MATRIX.md` G-P2-01…G-P2-18.

---

## Maturity vs Coverage (why both matter)

| Example | Coverage | Maturity |
|---------|----------|----------|
| Intelligence Coordinator | ✅ Bound (partial) | 60 Integrated |
| Delivery Intelligence | ✅ Bound (partial) | 45 Runtime |
| Upgrade Manager | ❌ Missing | 10 Planning |
| Compute Plane | ✅ Bound (implemented) | 90 Production |

**85% coverage + 52% maturity** = most capabilities exist at MVP depth; few at production depth. This is expected post-MVP.

---

## Sprint 11 Maturity Targets

| Phase | Maturity impact |
|-------|-----------------|
| 11.0 Catalog sync | +7 capabilities Runtime→Integrated (truth) |
| 11.1 Missing bindings | +2 capabilities Planning→Integrated |
| 11.2–11.8 P2 depth | +~70 promotions Integrated→Production |
| 11.10 Certification | Mean maturity **≥78%** Parts 02–08 |

---

## Per-Capability Scorecard (rollup)

Detailed per-ENG scorecards live in:

- `02_IMPLEMENTATION/01_IMPLEMENTATION_MATRIX.md`
- `02_IMPLEMENTATION/livetracker/PART_*_GAP_TRACKER.md`

This report defines the **model**. Livetrackers apply scores per sprint close.

---

*Dimension: Maturity only · Independent from [03_CAPABILITY_COVERAGE_REPORT.md](03_CAPABILITY_COVERAGE_REPORT.md)*
