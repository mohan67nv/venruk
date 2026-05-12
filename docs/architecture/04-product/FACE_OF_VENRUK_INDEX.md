# Face of Venruk — Documentation Index

**What is this?** A map of every doc about **Engineering Workspace / The Face / Dashboard / Intelligence Console** so you do not have to remember filenames.

**Start here when you ask:** *"Where is the Face architecture?"*

---

## Start here — execution

| You might say… | Document | Status |
|----------------|----------|--------|
| **Mega next-gen plan (Face + Foundation + 2031)** | [MASTER_VENRUK_NEXTGEN_PLAN.md](../05-face(B)/MASTER_VENRUK_NEXTGEN_PLAN.md) | **Authoritative execution plan — planning only** |
| **Frontend agreement (signed v1.2)** | [VENRUK_FACE_FRONTEND_AGREEMENT_v1.2.md](../05-face(B)/VENRUK_FACE_FRONTEND_AGREEMENT_v1.2.md) | Signed 2026-06-29 — static Face web console scope |
| **Face session spec** | [FINAL_VENRUK_FACE.md](../05-face(B)/FINAL_VENRUK_FACE.md) | Session 1 of 3 |
| **Foundation session spec** | [FINAL_VENRUK_FOUNDATION.md](../05-face(B)/FINAL_VENRUK_FOUNDATION.md) | Session 2 of 3 |
| **2031 session spec** | [FINAL_VENRUK_2031.md](../05-face(B)/FINAL_VENRUK_2031.md) | Session 3 of 3 |

---

## Architecture diagrams (05-face(B))

| Asset | File |
|-------|------|
| Unified 10-layer stack | [architecture.png](../05-face(B)/architecture.png) |
| Face vs 2031 tier fork | [venruk_full_architecture_face_to_2031.png](../05-face(B)/venruk_full_architecture_face_to_2031.png) |
| Data & contract flow | [Dataflow_and_contract flow.png](../05-face(B)/Dataflow_and_contract%20flow.png) |
| Event flow (HTML) | [venruk_data_contract_event_flow.html](../05-face(B)/venruk_data_contract_event_flow.html) |
| Human control model | [Venruk 2031_automates_vs_what_humans_control.png](../05-face(B)/Venruk%202031_automates_vs_what_humans_control.png) |
| Layer text diagram | [VENRUK_FACE_ARCHITECTURE2.md](../05-face(B)/VENRUK_FACE_ARCHITECTURE2.md) |
| 65-widget catalog | [WIDGETS.md](../05-face(B)/WIDGETS.md) |

---

## Governing law & legacy

| You might say… | Document | Status |
|----------------|----------|--------|
| **Face freeze ARB approval** | [FACE_FREEZE_v3_ARB_REPORT.md](./FACE_FREEZE_v3_ARB_REPORT.md) | **Approved + P0 foundation implemented** |
| **Face redemption plan (reference)** | [MASTER_VENRUK_FACE_REDEMPTION_PLAN.md](../05-face/MASTER_VENRUK_FACE_REDEMPTION_PLAN.md) | v1.1 — superseded for sprint order |
| **Face pre-freeze review** (7.2/10) | [ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md](./ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md) | Pre-implementation |
| **Face architecture diagrams v5** | [version5_face_redemption/](../../images/version5_face_redemption/) | Earlier diagram set |
| **Phase 5 workspace spec** | [../03-integration/phase5/ENGINEERING_WORKSPACE.md](../03-integration/phase5/ENGINEERING_WORKSPACE.md) | Frozen |
| **Dashboard platform** | [../03-integration/phase5/DASHBOARD_PLATFORM.md](../03-integration/phase5/DASHBOARD_PLATFORM.md) | Phase 5 |
| **Roadmap hub** | [../../ROADMAP.md](../../ROADMAP.md) | Links to all plans |

---

## Approved freeze verdict (one line)

**Architecture Freeze v3 implemented (P0 foundation complete)** — Face / Foundation / 2031 execution via mega plan. Wave B **not started**.

See [FACE_FREEZE_v3_ARB_REPORT.md](./FACE_FREEZE_v3_ARB_REPORT.md) §17.

---

## P0 refinements — current status

| # | Refinement | Status |
|---|------------|--------|
| P0-1 | Remove widgets from `EngineeringWorkspace` | **Done** |
| P0-2 | Snapshot → ScanReport → Projection triangle | **Done** (`FaceService`) |
| P0-3 | ScanReport JSON Schema v1 | **Done** |
| P0-4 | Persona entry points | **Done** |
| P0-5 | Deprecate `ScanResult`-as-report-source | **Done** |

---

## Code entry points

| Surface | Code |
|---------|------|
| Face pipeline | `venruk.app.face_service.FaceService` |
| ScanReport contract | `venruk.contracts.scan_report` |
| IntelligenceSnapshot | `venruk.contracts.snapshot` |
| Projections | `venruk.projections` |
| REST BFF | `venruk.dashboard.server` |
| MCP | `venruk.integrations.mcp_server` |
| Dogfood TUI | `scripts/venruk_dashboard.py --face` |

---

*Last updated: 2026-06-29 (mega next-gen plan + diagram index)*
