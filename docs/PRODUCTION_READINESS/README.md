# Production Readiness — Document Index

**Program:** MVP → General Availability  
**Live tracker:** [01_LIVE_EXECUTION_STATUS.md](./01_LIVE_EXECUTION_STATUS.md)  
**Master plan:** [99_MASTER_PRODUCTION_SPRINT_PLAN.md](./99_MASTER_PRODUCTION_SPRINT_PLAN.md)

---

## Folder layout

| Location | Contents |
|----------|----------|
| **Root** (`PRODUCTION_READINESS/`) | Program-wide docs, live status, master plan, gap matrix |
| **`P-00/` … `P-10/`** | Sprint-specific deliverables only (exit records, audits, policies) |
| **`FRONTEND/`** | Frontend architecture & design system specs |
| **`ROADMAP/`** | GA coordination & cross-program roadmap |

**Rule:** New sprint artifacts go in `P-XX/` — not the root. One folder per sprint.

---

## Sprint folders

| Sprint | Status | Folder |
|--------|--------|--------|
| P-00 Repository Alignment | **COMPLETE** | [P-00/](./P-00/) |
| P-01 Design System Foundation | **COMPLETE** | [P-01/](./P-01/) |
| P-02 Engineering Experience Platform | **COMPLETE** | [P-02/](./P-02/) |
| P-03 Engineering Workspace | **COMPLETE** | [P-03/](./P-03/) |
| P-04 Execution Workspace | **COMPLETE** | [P-04/](./P-04/) |
| P-05 Knowledge Workspace | **COMPLETE** ✅ | [P-05/](./P-05/) |
| P-06 Backend Hardening | **NEXT** | [P-06/](./P-06/) — [SCOPE_GRAPH](./P-06/SCOPE_GRAPH.md) · INTEL B2-1, B2-2, B2-8 |
| P-07 Cloud Platform | **PLANNED** | [P-07/](./P-07/) — INTEL B2-7 |
| P-08 Enterprise + PR GA | **COMPLETE** ✅ | [P-08/SPRINT_EXIT.md](./P-08/SPRINT_EXIT.md) |
| P-09 Launch readiness | **COMPLETE** ✅ | [P-09/SPRINT_EXIT.md](./P-09/SPRINT_EXIT.md) |
| P-10 General Availability | **IN PROGRESS** 🔄 | [P-10/P-10_START.md](./P-10/P-10_START.md) |

---

## Root documents

| Doc | Purpose |
|-----|---------|
| [00_PRODUCTION_READINESS_PROGRAM.md](./00_PRODUCTION_READINESS_PROGRAM.md) | Program charter |
| [01_LIVE_EXECUTION_STATUS.md](./01_LIVE_EXECUTION_STATUS.md) | Cross-sprint live tracker |
| [99_MASTER_PRODUCTION_SPRINT_PLAN.md](./99_MASTER_PRODUCTION_SPRINT_PLAN.md) | Canonical P-00…P-10 roadmap |
| [FINAL_VENRUK_INTELLIGENCE.md](./FINAL_VENRUK_INTELLIGENCE.md) | 2031 intelligence plan — **APPROVED** |
| [INTEL_B2_SCHEMA_SPEC.md](./INTEL_B2_SCHEMA_SPEC.md) | Bucket 2 canonical field shapes (GA-safe, post-GA-ready) |
| [BUILD_STATUS_GAP_MATRIX.md](./BUILD_STATUS_GAP_MATRIX.md) | Gap evidence |
| `01_`…`10_` program docs | Backend, cloud, enterprise, launch, GA checklists |
| [FRONTEND/](./FRONTEND/) | Frontend specs |
| [ROADMAP/](./ROADMAP/) | GA master execution plan |

---

END
