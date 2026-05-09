# Face of Venruk — Documentation Index

**What is this?** A map of every doc about **Engineering Workspace / The Face / Dashboard / Intelligence Console** so you do not have to remember filenames.

**Start here when you ask:** *"Where is the Face architecture?"*

---

## Quick lookup (nicknames → file)

| You might say… | Document | Status |
|----------------|----------|--------|
| **Face freeze ARB approval** | [FACE_FREEZE_v3_ARB_REPORT.md](./FACE_FREEZE_v3_ARB_REPORT.md) | **Approved + foundation implemented** |
| **Face pre-freeze review** (7.2/10) | [ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md](./ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md) | Pre-implementation review |
| **Phase 5 workspace spec** | [../03-integration/phase5/ENGINEERING_WORKSPACE.md](../03-integration/phase5/ENGINEERING_WORKSPACE.md) | Frozen (phase5-waveb-v1.0.0) |
| **Dashboard platform** | [../03-integration/phase5/DASHBOARD_PLATFORM.md](../03-integration/phase5/DASHBOARD_PLATFORM.md) | Phase 5 |
| **Native scanner roadmap** | [../../future_native_engine_plans.md](../../future_native_engine_plans.md) | Planning (Compute plane) |

---

## Approved freeze verdict (one line)

**Architecture Freeze v3 implemented (foundation complete)** — Wave B **not started**.

See [FACE_FREEZE_v3_ARB_REPORT.md](./FACE_FREEZE_v3_ARB_REPORT.md) §17.

---

## P0 refinements — current status

| # | Refinement | Status |
|---|------------|--------|
| P0-1 | Remove widgets from `EngineeringWorkspace` | **Done** |
| P0-2 | Snapshot → ScanReport → Projection triangle | **Done** (`FaceService`) |
| P0-3 | ScanReport JSON Schema v1 | **Done** (`contracts/scan_report/schema_v1.json`) |
| P0-4 | Persona entry points (`pr`, `repo`, `fleet`, `audit`) | **Done** (`projections/personas.py`, REST `/persona/{persona}`, MCP `venruk_persona`) |
| P0-5 | Deprecate `ScanResult`-as-report-source | **Done** (`generate_face_report` primary; legacy shim retained) |

---

## Code entry points

| Surface | Code |
|---------|------|
| Face pipeline | `venruk.app.face_service.FaceService` |
| ScanReport contract | `venruk.contracts.scan_report` |
| IntelligenceSnapshot | `venruk.contracts.snapshot` |
| Trend Store / Event Log | `venruk.contracts.trend_store`, `venruk.contracts.event_log` |
| Diff engine | `venruk.workspace.diff` |
| Projections | `venruk.projections` |
| Persona routing | `venruk.projections.personas` |
| REST BFF | `venruk.dashboard.server` |
| MCP | `venruk.integrations.mcp_server` |
| CLI report | `venruk.cli.commands.report` |
| CLI scan `--output` | `generate_face_report()` via `scan.py` |
| Dogfood TUI + Face | `scripts/venruk_dashboard.py --face` |

---

*Last updated: 2026-06-28*
