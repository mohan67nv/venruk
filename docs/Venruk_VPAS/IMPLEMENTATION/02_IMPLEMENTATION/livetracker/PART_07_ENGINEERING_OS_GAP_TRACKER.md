# Part 07 — Engineering Operating System Gap Tracker (Live)

**Status:** Active — update after every sprint through MVP  
**Last verified:** 2026-07-05 (through **Sprint 6**)  
**Owner:** Cursor + Venruk Architecture Board  
**Canonical sprint plan:** `11_MASTER_VPAS_SPRINT_PLAN.md`  
**MVP recheck:** Sprint 8 (Venruk MVP Freeze)

---

## Rollup snapshot (post Sprint 6)

| Metric | Value |
|--------|-------|
| Registry count (Sprint 6 scope) | 10 (ENG-0700, 0701, 0702–0706 partial refs, 0710–0714, 0719) |
| ✅ Implemented | **0** |
| 🟡 Partial | **10** (in-scope Sprint 6) |
| ⬜ Missing | **4** (0709, 0717, 0720–0721 deferred) |
| **Canonical layer %** | **50%** |
| Sprint 6 milestone label | ~70% (coordinator + command bus + capability runtime) |
| Tests (Sprint 6 gate) | `test_sprint6_engineering_os_green.py` — 9/9 PASS |

**Excluded from Sprint 6:** ENG-0709 Licensing (Sprint 7), ENG-0717 Cluster (Gen6), ENG-0720/0721 (partial defer).

---

## Sprint changelog (Part 07 only)

| Sprint | Date | Part 07 impact |
|--------|------|----------------|
| **0–5** | 2026-07-05 | Partial jobs, fleet scheduler, workflow, autonomous engine, event spine boundary |
| **6** | 2026-07-05 | EngineeringOSCoordinator, CommandBus, CapabilityRuntime, OSEventRouter, FeatureFlags, v1 OS API |

---

## Per-capability tracker

| ENG ID | Capability | Status | Primary module(s) | Sprint 6 delta | Gap to ✅ | Close sprint |
|--------|------------|--------|-------------------|----------------|-----------|--------------|
| ENG-0700 | Engineering OS Coordinator | 🟡 | `engineering_os/coordinator.py` | Top-level facade; Platform Core `operate()` | All prod dispatch via coordinator | 8 |
| ENG-0701 | Platform Runtime | 🟡 | `engineering_os/platform_runtime.py` | Startup + liveness/readiness orchestration | Graceful shutdown hooks | 8 |
| ENG-0702 | Workflow Engine | 🟡 | `workflow/engine.py` | CapabilityRuntime resolve path | Full OS workflow commands | 8 |
| ENG-0703 | Scheduler | 🟡 | `fleet/scheduler.py` | CapabilityRuntime resolve path | OS-scheduled command integration | 8 |
| ENG-0704 | Job Engine | 🟡 | `app/job_orchestrator.py` | CommandBus + CapabilityRuntime invoke | Full job lifecycle via OS only | 8 |
| ENG-0705 | Agent Runtime | 🟡 | `engineering_os/agent_runtime.py` | Governance + feature flag gates | Full agent execution loop | 8 |
| ENG-0706 | Automation Engine | 🟡 | `fixes/autonomous.py`, `scan_manager.py` | scan.run command wire | Unified automation commands | 8 |
| ENG-0710 | Capability Runtime | 🟡 | `engineering_os/capability_runtime.py` | ENG-* invoke via registry | All ENG IDs executable | 8 |
| ENG-0712 | Command Bus | 🟡 | `engineering_os/command_bus.py` | Typed commands + audit trail | Full command catalog | 8 |
| ENG-0713 | Event Bus (OS) | 🟡 | `engineering_os/event_router.py` | Unified face/outcome/SSE routing | SSE adapter in OS router | 8 |
| ENG-0714 | Feature Flags | 🟡 | `engineering_os/feature_flags.py` | Gates evolution/autonomous paths | Tenant-scoped flags (Sprint 7) | 7 + 8 |
| ENG-0719 | Operations Manager | 🟡 | `engineering_os/operations.py` | SLO health snapshot + incident hook | Runbook automation | 8 |

---

## Cross-cutting concerns

| Concern | Status after Sprint 6 | Gap to ✅ | Close sprint |
|---------|----------------------|-----------|--------------|
| G-P1-04 Engineering OS Coordinator missing | **Closed** — coordinator live | Production-only dispatch | 8 |
| G-P1-06 Capability Runtime missing | **Closed** — ENG-0710 live | Full ENG catalog invoke | 8 |
| G-P1-07 Command Bus missing | **Closed** — ENG-0712 live | Enterprise command extensions | 7 |
| V-04 Three event buses without OS coordinator | **Closed** — OSEventRouter | SSE event adapter | 8 |
| V-10 Feature flags not gating Gen6 paths | **Closed** — FeatureFlagsRuntime | Tenant overrides | 7 |

---

## Sprint 6 evidence

| Deliverable | Path | Test |
|-------------|------|------|
| EngineeringOSCoordinator | `engineering_os/coordinator.py` | `test_eng_0700_coordinator_health_and_startup` |
| CommandBus scan.run | `engineering_os/command_bus.py` | `test_eng_0712_command_bus_scan_run` |
| CommandBus workspace.build | `engineering_os/command_bus.py` | `test_eng_0712_workspace_build_via_command_bus` |
| CapabilityRuntime ENG-0704 | `engineering_os/capability_runtime.py` | `test_eng_0710_capability_runtime_invokes_job_engine` |
| OSEventRouter | `engineering_os/event_router.py` | `test_eng_0713_os_event_router_unifies_buses` |
| FeatureFlagsRuntime | `engineering_os/feature_flags.py` | `test_eng_0714_feature_flags_gate_evolution_paths` |
| AgentRuntime | `engineering_os/agent_runtime.py` | `test_eng_0705_agent_runtime_requires_flag_and_approval` |
| Platform Core seam | `core_coordinator.operate()` | `test_platform_core_operate_delegates` |
| v1 OS routes | `dashboard/v1_routes.py` | `test_v1_os_command_and_capability_routes` |

---

## MVP freeze sign-off (pre-Sprint 9)

- [x] In-scope ENG-0700…0714 + 0719 bound to real modules (`test_part07_os_mvp_green.py`)
- [x] Event layering correct: `OSEventRouter` (ENG-0713) wraps `EventSpineRouter` (ENG-0006); no cycle (ADR-025 §2)
- [x] ENG-0715/0716/0717/0718/0720/0721 deferred → **ADR-025** Gen6
- **Sign-off:** `part-07-engineering-os-mvp-2026-07-05` — owner: Architecture Board

**Next planned work:** Sprint 9 — Product Capabilities.
