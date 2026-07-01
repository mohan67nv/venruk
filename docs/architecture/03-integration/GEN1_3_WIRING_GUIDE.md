# Gen1–Gen3 Wiring Guide (Frozen Engines — No Internal Changes)

**Rule:** Do not modify code under `src/venruk/intelligence/` (Gen1), `src/venruk/fabric/` (Gen2), or `src/venruk/learning/` (Gen3) except bug fixes approved by Principal Architect.

**Allowed:** Call public APIs from orchestrator, CLI, API, dashboard, copilot, trust layers.

**Sprint plan:** [GEN1_3_WIRING_SPRINT_PLAN.md](GEN1_3_WIRING_SPRINT_PLAN.md) — ✅ RC1 complete ([platform_integration/](platform_integration/))

---

## Approved wiring points (composition only)

### Gen1 — `EngineeringIntelligencePlatform`

| Caller | How to wire | File to change |
|---|---|---|
| Orchestrator | `platform = EngineeringIntelligencePlatform(context=ctx, memory=memory)` then `platform.analyze()` | `app/runtime_orchestrator.py` ✅ |
| PR gate explain | After store load: `platform.explain(finding_id)` | `cli/commands/ci.py` ✅ |
| Copilot | `ContextBuilder` + `EvidenceResolver` + Gen3 trends in history capability | `copilot/` ✅ |
| API | `/scans/latest`, policy, compliance | `api/server.py` ✅ |
| Dashboard | `/api/sync-store` | `dashboard/store_sync.py` ✅ |

**Do NOT:** Add LLM to `reasoning/engine.py`, `correlation/engine.py`.

### Gen2 — `EngineeringIntelligenceFabric`

| Caller | How to wire | File to change |
|---|---|---|
| Orchestrator | `fabric.notify_scan_complete(repo_id, scan_id, memory=memory)` after Gen1 | `app/runtime_orchestrator.py` ✅ |
| Fleet CLI | `fabric.register_repository(descriptor)` | `cli/commands/fleet.py` ✅ |
| API | `/fleet/health` uses loaded fabric | `api/server.py` ✅ |
| Dashboard fleet view | `fabric.summary()`, `fabric.stale_repositories()` | `dashboard/server.py` ✅ |

**Do NOT:** Duplicate registry logic outside `fabric/registry.py`.

### Gen3 — `LearningFabric`

| Caller | How to wire | File to change |
|---|---|---|
| Orchestrator | `learning.snapshot_now(fabric, organization_id=...)` when profile+flag | `app/runtime_orchestrator.py` ✅ |
| CLI cron | `venruk learning snapshot` | `cli/commands/learning.py` ✅ |
| Copilot history | `learning.trends(org_id)` in HistoricalAnalysisCapability | `copilot/capabilities/history.py` ✅ |
| Outcome webhooks | `OutcomeEngine` via public API only | `integrations/outcomes.py` ✅ |

**Do NOT:** Modify snapshot engine internals in `learning/snapshot.py`.

---

## Data flow contract (frozen)

```
IntelligenceStore
  → IntelligenceContextProvider.load_latest()
  → IntelligenceContext
  → EngineeringIntelligencePlatform(context).analyze()
  → PlatformResult
  → RepositoryMemory.merge_scan(...)
  → [optional] EngineeringIntelligenceFabric.notify_scan_complete(...)
  → [optional] LearningFabric.snapshot_now(...)
```

Every new surface (IDE, GitHub App, MCP) must call **IntelligenceRuntimeOrchestrator.run()** or follow this chain — never bypass the store.

---

## Addendum — workspace subdocuments (MRP-06 / AR AS6)

Downstream modules must consume typed workspace subdocuments or Gen1 public APIs — **not** raw `ScanResult` field shapes:

| Need | Use |
|---|---|
| Review status / merge gate | `workspace.subdocuments.review` or `Review` via orchestrator |
| Runtime correlation | `workspace.subdocuments.runtime` + `RuntimeIntegrationBridge` |
| Dashboard counts | `workspace.subdocuments.dashboard` or projection builders |
| IDE citations | `workspace.subdocuments.ide` or copilot evidence resolver |
| Fleet rollups | `workspace.subdocuments.fleet` or `EngineeringIntelligenceFabric` |

Schema reference: [workspace_subdocuments.md](../contracts/workspace_subdocuments.md).

---

## Suggested ADR before any Gen1–3 touch

If wiring requires a **new public method** on Platform or Fabric (not new engine logic), file ADR-004 "Public API extension via composition" — still rare; prefer orchestrator aggregation.
