# Face of Venruk — Documentation Index

**What is this?** A map of every doc about **Engineering Workspace / The Face / Dashboard / Intelligence Console** so you do not have to remember filenames.

**Start here when you ask:** *"Where is the Face architecture?"*

---

## Quick lookup (nicknames → file)

| You might say… | Document | Status |
|----------------|----------|--------|
| **Face freeze ARB approval** | [FACE_FREEZE_v3_ARB_REPORT.md](./FACE_FREEZE_v3_ARB_REPORT.md) | **Approved (conditional)** — 2026-06-28 |
| **Face pre-freeze review** (7.2/10) | [ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md](./ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md) | Pre-implementation review |
| **Phase 5 workspace spec** | [../03-integration/phase5/ENGINEERING_WORKSPACE.md](../03-integration/phase5/ENGINEERING_WORKSPACE.md) | Frozen (phase5-waveb-v1.0.0) |
| **Dashboard platform** | [../03-integration/phase5/DASHBOARD_PLATFORM.md](../03-integration/phase5/DASHBOARD_PLATFORM.md) | Phase 5 |
| **Phase 5 blueprint** | [../03-integration/phase5/PHASE5_ARCH_BLUEPRINT.md](../03-integration/phase5/PHASE5_ARCH_BLUEPRINT.md) | Architecture |
| **Product architecture** | [VENRUK_PRODUCT_ARCHITECTURE.md](./VENRUK_PRODUCT_ARCHITECTURE.md) | Product layer |
| **Native scanner roadmap** | [../../future_native_engine_plans.md](../../future_native_engine_plans.md) | Planning (Compute plane) |
| **Internal dogfood dashboard** | [../../engineering/dashboard.md](../../engineering/dashboard.md) | Live metrics (`make tech-debt-dashboard`) |
| **WorkspaceService seam** | ADR-012 + `src/venruk/app/workspace_service.py` | Code — production entry |

---

## Document lineage (newest first)

```
2026-06-28  FACE_FREEZE_v3_ARB_REPORT.md     ← ARB: Approve freeze + P0 refinements
2026-06-27  ENGINEERING_WORKSPACE_ARCHITECTURE_REVIEW.md  ← Deep section-by-section review
2026-06-27  future_native_engine_plans.md    ← Native engine (Compute), not Face UI
Phase 5     ENGINEERING_WORKSPACE.md         ← Module spec (frozen)
```

---

## Approved freeze verdict (one line)

**Approve Architecture Freeze v3** — score **8.4/10**, **GO** with **5 P0 refinements** before implementation. Wave B platform hardening waits on ScanReport JSON Schema v1.

See [FACE_FREEZE_v3_ARB_REPORT.md](./FACE_FREEZE_v3_ARB_REPORT.md) §15.

---

## P0 blockers before Face implementation (reminder)

1. Remove widgets from `EngineeringWorkspace` → move to `projections/`
2. Freeze Snapshot → ScanReport → Projection triangle
3. ScanReport JSON Schema v1 + ReportProfile enum
4. Persona entry points: `pr`, `repo`, `fleet`, `audit`
5. Deprecate `ScanResult`-as-report-source timeline

---

## Related code entry points

| Surface | Code |
|---------|------|
| Build workspace | `venruk.app.workspace_service.WorkspaceService` |
| Domain model | `venruk.workspace.models.EngineeringWorkspace` |
| Dashboard views | `venruk.workspace.api.render_dashboard_view` |
| Web server | `venruk.dashboard.server` |
| CLI dogfood TUI | `scripts/venruk_dashboard.py` |

---

*Last updated: 2026-06-28*
