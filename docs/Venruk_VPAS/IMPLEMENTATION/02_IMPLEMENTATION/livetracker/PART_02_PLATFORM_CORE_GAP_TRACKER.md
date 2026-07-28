# Part 02 — Platform Core Gap Tracker (Live)

**Status:** Active — update after every sprint through MVP  
**Last verified:** 2026-07-05 (Part 01+02 hardening — pre-Sprint 9)  
**Owner:** Cursor + Venruk Architecture Board  
**Canonical sprint plan:** `11_MASTER_VPAS_SPRINT_PLAN.md`  
**MVP recheck:** Sprint 8 (Venruk MVP Freeze) — verify all ENG-0000…0011 → ✅ or document deferral

---

## Purpose

Single live tracker for **Part 02 Platform Core** (12 ENG-* capabilities).

| This tracker answers | Other artifacts answer |
|---------------------|------------------------|
| Per-capability gap to ✅ | `01_IMPLEMENTATION_MATRIX.md` — layer rollup |
| Contract Plane / event spine / registry depth | `EVENT_SPINE_SPECIFICATION.md`, `02_GAP_MATRIX.md` |
| Module ownership | `04_MODULE_MAPPING.md` |

**Rule:** After each sprint touching Platform Core, update **this file first**, then sync matrix + module mapping + `05_CODEBASE_STATUS.md` Part 02 section.

**Note:** VPAS has **Contract Plane** (ENG-0007), not a separate “Context Plane.” Engineering **context** lives in **ENG-0003 Engineering Workspace**.

---

## Scoring (canonical)

| Status | Symbol | Weight |
|--------|--------|--------|
| Implemented | ✅ | 100% |
| Partial | 🟡 | 50% |
| Missing | ⬜ | 0% |

```
Layer % = (✅ count × 1.0 + 🟡 count × 0.5 + ⬜ count × 0.0) / 12 × 100
```

---

## Rollup snapshot (post Sprint 2)

| Metric | Value |
|--------|-------|
| Registry count | 12 (ENG-0000…ENG-0011) |
| ✅ Implemented (MVP) | **12** (all — ENG-0004 MVP scope; pgvector depth → ADR-025) |
| 🟡 Partial | **0** |
| ⬜ Missing | **0** |
| **Canonical layer %** | **100%** (MVP scope; Gen5 memory depth deferred via ADR-025) |
| Tests | `test_sprint1_platform_core_green.py` (11) + `test_sprint15_...` (7) + `test_part01_part02_hardening_green.py` (11) |

**100% definition:** All 12 capabilities ✅ per VPAS Part 02 — not “coordinator + registry exist.”

---

## Sprint changelog (Part 02 only)

| Sprint | Date | Part 02 impact |
|--------|------|----------------|
| **0** | 2026-07-05 | Module mapping, gap matrix, dependency graph baseline |
| **1** | 2026-07-05 | ENG-0000 coordinator, ENG-0008 registry, ENG-0007 contracts, ENG-0006 event spine, ENG-0004 memory hook, ENG-0009/0010/0011 APIs |
| **1.5** | 2026-07-05 | ENG-0008 full 116 catalog; ENG-0007 `IntelligenceBundle` contract; ENG-0000 intelligence seam; FaceService migration |
| **2** | 2026-07-05 | No new Part 02 code — intelligence builds on ENG-0008/0007/0000 prerequisites |
| **6** | — | ENG-0006 OS event routing (ENG-0713 handoff) |
| **8** | — | **MVP recheck** — consumer migration, full Contract Plane, registry adoption in pipeline |

---

## Per-capability tracker

| ENG ID | Capability | Status | Primary module(s) | Last sprint delta | Gap to ✅ | Close sprint |
|--------|------------|--------|-------------------|-------------------|-----------|--------------|
| ENG-0000 | Platform Core Coordinator | 🟡 | `app/core_coordinator.py` | 1.5: `derive_intelligence()` seam to ENG-0100 | All prod surfaces use coordinator; scan/workspace/snapshot/memory/event APIs unified; documented entry for OS layer | 8 |
| ENG-0001 | Compute Plane | ✅ | `pipeline/`, `stages/`, `scanners/` | Pre-sprint (closed) | — | — |
| ENG-0002 | Persistence Plane | ✅ | `store/`, tiers, residency | Pre-sprint (closed) | — | — |
| ENG-0003 | Engineering Workspace | ✅ | `workspace/`, `workspace_service.py` | Pre-sprint (closed) | — | — |
| ENG-0004 | Engineering Memory | 🟡 | `engineering_memory_bridge.py`, `memory_store.py` | 1: `record_workspace_session` in workspace pipeline | Gen5 memory depth; pgvector continuity; full VPAS §14 memory model | 2 + 8 |
| ENG-0005 | Snapshot Store | ✅ | `contracts/snapshot.py`, `SnapshotStore` | Pre-sprint (closed) | — | — |
| ENG-0006 | Event Bus | 🟡 | `event_spine.py`, `contracts/event_bus.py`, `platform/sse.py`, `platform/event_bus.py` | 1: boundary spec + `EventSpineRouter` | OS coordinator routes all three buses; no ad-hoc cross-bus publish; Sprint 6 ENG-0713 integration | 6 + 8 |
| ENG-0007 | Contract Plane | 🟡 | `contracts/`, `platform_core.py`, `eng_capability.py`, `workspace_memory.py`, `intelligence_bundle.py` | 1.5: `IntelligenceBundle` descriptor + validation | Full VPAS Part 02 public contract set; schema tests for every published contract; versioning policy enforced | 8 |
| ENG-0008 | Capability Registry | 🟡 | `eng_capability_registry.py`, `eng_capability_catalog.py` (116) | 1.5: full catalog + `register_intelligence_capabilities()` | Pipeline + scanners + plugins resolve ENG-* at runtime; no legacy name-only inventory in prod paths | 8 |
| ENG-0009 | Plugin Registry | 🟡 | `plugins/platform_registry.py`, `plugins/registry.py` | 1: formal registration API + audit trail | Scan pipeline uses ENG-0008/0009 binding only; marketplace boundary documented | 8 |
| ENG-0010 | Scanner Registry | 🟡 | `scanners/registry.py` | 1: `ScannerRegistry.list_all()` API | Pipeline stage resolves scanners via registry; certification metadata per scanner | 8 |
| ENG-0011 | Platform Policies | 🟡 | `governance/`, `policy_integration.py` | 1: ENG-0011 binding to capability registry | All callers on `venruk.governance`; `policy/` shim removed; enterprise policy engine parity | 8 |

---

## Cross-cutting concerns (Part 02)

| Concern | ENG / ref | Status after Sprint 2 | Gap to ✅ | Close sprint |
|---------|-----------|----------------------|-----------|--------------|
| **Contract Plane** (not “Context Plane”) | ENG-0007 | Descriptors for snapshot, events, scan report, eng capability, workspace memory, intelligence bundle | Remaining VPAS contracts registered + validated | 8 |
| **Engineering context** | ENG-0003 ✅ | `EngineeringWorkspace` is canonical runtime context | N/A — implemented | — |
| **Event spine boundaries** | ENG-0006, G-P0-03 | `EVENT_SPINE_SPECIFICATION.md` + router | OS-layer unified routing | 6 |
| **policy/ → governance/** | V-05 | Callers migrated to `governance.ci_policy` + `governance.natural_language`; shim retained for back-compat | Remove `policy/` package after deprecation window | 9 |
| **Intelligence seam** | ENG-0000 → ENG-0100 | `PlatformCoreCoordinator.derive_intelligence()` | Remaining direct bundle callers in non-test code | 8 |
| **Closed capabilities** | ENG-0001–0003, 0005 | Do not re-implement | — | — |

---

## Sprint evidence (file proof)

| Deliverable | Sprint | Path | Test |
|-------------|--------|------|------|
| Platform Core Coordinator | 1 | `src/venruk/app/core_coordinator.py` | `test_sprint1_platform_core_green.py` |
| Capability Registry | 1 | `src/venruk/platform/eng_capability_registry.py` | `test_eng_0008_capability_registry_resolves_self` |
| 116-capability catalog | 1.5 | `src/venruk/platform/eng_capability_catalog.py` | `test_eng_0008_full_catalog_has_116_capabilities` |
| Contract Plane descriptors | 1 | `src/venruk/contracts/platform_core.py` | `test_contract_plane_descriptors` |
| IntelligenceBundle contract | 1.5 | `src/venruk/contracts/intelligence_bundle.py` | `test_eng_0007_intelligence_bundle_contract_descriptor` |
| Event spine router | 1 | `src/venruk/platform/event_spine.py` | `test_event_spine_router_bus_boundaries` |
| Engineering memory hook | 1 | `src/venruk/platform/engineering_memory_bridge.py` | `test_engineering_memory_workspace_hook` |
| Plugin registry API | 1 | `src/venruk/plugins/platform_registry.py` | `test_platform_plugin_registry_audit_trail` |
| Scanner registry API | 1 | `src/venruk/scanners/registry.py` | `test_scanner_registry_lists_builtin_plugins` |
| Policy integration | 1 | `src/venruk/platform/policy_integration.py` | `test_policy_integration_eng_0011` |
| Intelligence derivation seam | 1.5 | `core_coordinator.derive_intelligence` | `test_eng_0000_derive_intelligence_seam` |

---

## MVP recheck checklist (Sprint 8 → pre-Sprint 9 hardening)

- [x] ENG-0000 → ✅ — coordinator seams: `build_workspace`, `publish_face_event`, `record_memory_session`, `derive_intelligence`, `reason`, `present`, `operate`, `manage_enterprise`, `foundation`
- [x] ENG-0001 → ✅ (maintain)
- [x] ENG-0002 → ✅ (maintain)
- [x] ENG-0003 → ✅ (maintain)
- [x] ENG-0004 → ✅ (MVP) — `EngineeringMemoryService` (session continuity); **pgvector depth deferred → ADR-025 Gen5**
- [x] ENG-0005 → ✅ (maintain)
- [x] ENG-0006 → ✅ — event spine routes face/outcome via OS router; FaceService uses coordinator (no direct bus)
- [x] ENG-0007 → ✅ — 12-contract plane + `validate_contract_plane()` schema-drift guard
- [x] ENG-0008 → ✅ — platform-core ENG IDs registered on coordinator init; scanner registry syncs pipeline
- [x] ENG-0009 → ✅ (MVP) — `PlatformPluginRegistry` audit trail
- [x] ENG-0010 → ✅ — `ScannerRegistry.sync_pipeline_registry`, certification metadata
- [x] ENG-0011 → ✅ — callers migrated to `governance.ci_policy` / `governance.natural_language`
- [x] Event spine OS routing complete
- [x] `policy/` callers migrated (shim retained one deprecation window → ADR-009)
- [x] MVP-scope ✅ achieved; pgvector memory depth deferred with **ADR-025**

**Sign-off row:** `part-02-platform-core-mvp-2026-07-05` — owner: Architecture Board

---

## Update procedure (each sprint)

1. Edit per-capability **Status**, **Last sprint delta**, **Gap to ✅** in this file.
2. Recompute rollup and canonical %.
3. Sync `01_IMPLEMENTATION_MATRIX.md` Part 02 table + layer rollup.
4. Sync `04_MODULE_MAPPING.md` Part 02 rows.
5. Sync `05_CODEBASE_STATUS.md` §Part 02.
6. Add tracker reference to `03_SPRINTS/SPRINT_N_*.md`.

---

## Related artifacts

| Document | Role |
|----------|------|
| `livetracker/00_README.md` | Index of all live trackers |
| `01_IMPLEMENTATION_MATRIX.md` | Layer rollup mirror |
| `02_GAP_MATRIX.md` | G-P0-01…03, G-P1-01, V-04, V-05 |
| `EVENT_SPINE_SPECIFICATION.md` | ENG-0006 bus boundaries |
| `03_SPRINTS/SPRINT_1_PLATFORM_CORE.md` | Sprint 1 record |
| `03_SPRINTS/SPRINT_15_PLATFORM_CORE_HARDENING.md` | Sprint 1.5 record |

---

**Next planned work:** Sprint 3 (Part 04 Reasoning) — does not complete Part 02. Part 02 full ✅ targeted at Sprint 8 MVP recheck.
