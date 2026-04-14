# Gen1–Gen3 Wiring Sprint Plan

**Status:** ✅ RC1 complete (2026-06-27) — [platform_integration/PLATFORM_INTEGRATION_RC_CERTIFICATION.md](platform_integration/PLATFORM_INTEGRATION_RC_CERTIFICATION.md)  
**Duration:** 8 weeks (4 two-week sprints)  
**Rule:** No changes under `src/venruk/intelligence/` (Gen1), `src/venruk/fabric/` (Gen2), or `src/venruk/learning/` (Gen3) except Principal Architect–approved bug fixes. **Composition only** at boundaries.

**References:**
- [GEN1_3_WIRING_GUIDE.md](GEN1_3_WIRING_GUIDE.md)
- [GEN1_3_WIRING_REVIEW.md](GEN1_3_WIRING_REVIEW.md)
- [BUILD_STATUS_GAP_MATRIX.md](../00-platform/BUILD_STATUS_GAP_MATRIX.md)
- [PHASE5_SPRINT_PLAN.md](PHASE5_SPRINT_PLAN.md)

**Scheduling:** Can run **before Phase 5 Sprint 7** or **in parallel with P5-1 through P5-4**.

**Score impact:** Closes Phase 1 (~88%→95%) and Phase 2 (~62%→75%) wiring debt; unblocks dashboard + GitHub App.

---

## Current boundary status (baseline)

| Boundary | Status | Notes |
|---|---|---|
| Scan → Store | ✅ Wired | CLI persist in `review-pr`, `scan` |
| Store → IntelligenceContextProvider | ✅ Wired | Copilot, PR gate, API |
| Gen1 Platform → Copilot ContextBuilder | ✅ Wired | Read-only via public API |
| Gen2 Fabric → ContextBuilder | ⚠️ Optional | Loaded when fabric passed |
| Gen3 Learning → ContextBuilder | ✅ Wired | `load_learning_context` |
| Gen3 ← ConversationSnapshot | ✅ Wired | `end_session` produces snapshot |
| Dashboard → Store sync | ⚠️ Partial | `/api/sync-store`; legacy cache path remains |
| Fleet registry → Dashboard | ⚠️ Partial | CLI fleet commands; dashboard fleet view TBD |
| Outcomes webhooks | ❌ Not started | Phase 5+ |
| PolicyEngine → PR gate | ✅ Wired | Team+ profiles |
| AutonomousEngine → Jira | ✅ Wired | `jira_ticket` executor |
| Store read RBAC (TF-3) | ⚠️ Partial | API header RBAC; store reads not gated |

---

## Epic map

| Epic ID | Name | Closes | Est. |
|---|---|---|---|
| **W-E1** | ScanService direct persist | Phase 1.1 | 1 sprint |
| **W-E2** | Dashboard store-only + fleet view | Phase 1.8, 2C.1 | 1 sprint |
| **W-E3** | Orchestrator auto-inject Gen2 fabric | Copilot org context | 0.5 sprint |
| **W-E4** | Outcomes webhooks | Phase 2B.7, Phase 5 prep | 1 sprint |
| **W-E5** | Gen3 scheduled snapshots (cron) | Phase 2B.5 | 0.5 sprint |
| **W-E6** | Store read RBAC (TF-3 complete) | Phase 2A.2 | 1 sprint |

---

## Dependency graph

```mermaid
flowchart LR
    W1[W-E1 ScanService persist]
    W2[W-E2 Dashboard]
    W3[W-E3 Fabric inject]
    W4[W-E4 Outcomes webhooks]
    W5[W-E5 Gen3 cron]
    W6[W-E6 Store RBAC]

    W1 --> W2
    W1 --> W6
    W3 --> W2
    W4 --> W5
    W2 --> P5[P5-E6 Dashboard]
    W1 --> P6[P6-E1 Scale]
```

---

## Data flow contract (frozen)

```mermaid
flowchart TB
    Store[IntelligenceStore]
    Ctx[IntelligenceContextProvider]
    IC[IntelligenceContext]
    G1[EngineeringIntelligencePlatform]
    PR[PlatformResult]
    Mem[RepositoryMemory]
    G2[EngineeringIntelligenceFabric]
    G3[LearningFabric]

    Store --> Ctx --> IC --> G1 --> PR --> Mem
    Mem --> G2
    G2 --> G3
```

Every new surface (IDE, GitHub App, MCP) must call **IntelligenceRuntimeOrchestrator.run()** or follow this chain — never bypass the store.

---

## Sprint W-1 (Weeks 1–2) — ScanService persist (W-E1)

**Goal:** Single write path — every scan through ScanService persists to store.

| Task | Files to touch | Do NOT touch |
|---|---|---|
| Hook `save_scan()` in ScanService after scan completes | `src/venruk/app/scan_service.py` | `intelligence/*` |
| Respect `--no-store` / profile gating | `src/venruk/cli/commands/scan.py` | — |
| Route Orchestrator through ScanService (not duplicate persist) | `src/venruk/app/runtime_orchestrator.py` | — |
| Remove duplicate persist from CLI-only paths where orchestrator owns it | `src/venruk/cli/commands/intelligence.py`, `ci.py` | — |
| Integration test: scan → store → load → analyze deterministic | `tests/unit/app/test_scan_service.py`, new `tests/integration/test_scan_store_wiring.py` | — |

**Exit criteria:**
- `venruk intelligence run` and `venruk scan` both persist via same ScanService path
- Characterization test green
- Gap matrix 1.1 → ✅ Done

**ADR:** None if using existing `save_scan()` public API

---

## Sprint W-2 (Weeks 3–4) — Dashboard store-only + fleet (W-E2, W-E3)

**Goal:** Dashboard reads store + fleet registry only; copilot gets fabric on Team+ automatically.

| Task | Files to touch | Do NOT touch |
|---|---|---|
| Retire legacy cache reads | `src/venruk/dashboard/server.py`, `src/venruk/core/cache.py` (deprecate call sites) | — |
| Consolidate on `/api/sync-store` or direct store read | `src/venruk/dashboard/store_sync.py` | — |
| Fleet health API: summary + stale repos | `src/venruk/dashboard/server.py`, `src/venruk/api/server.py` | `fabric/*` internals |
| Fleet UI panels | `src/venruk/dashboard/web/src/app/page.tsx`, new `FleetHealth.tsx` | — |
| Load fleet registry JSON | `src/venruk/fleet/persistence.py` (read only) | — |
| Auto-inject fabric on Team+ in orchestrator → copilot | `src/venruk/app/runtime_orchestrator.py`, `src/venruk/copilot/context/builder.py` (caller side) | `copilot/` engine logic |
| Profile-aware: hide fleet for Solo | `src/venruk/app/deployment_profile.py` | — |

**Exit criteria:**
- No dashboard code path reads `core/cache.py` for intelligence data
- Fleet view shows registered repos + staleness
- Copilot org questions work without caller passing fabric manually
- Gap matrix 1.8, 2C.1 → ✅ Done

---

## Sprint W-3 (Weeks 5–6) — Outcomes webhooks + recommendations (W-E4)

**Goal:** Gen5 actions and Gen3 outcomes notify external systems; recommendation workflow closed.

| Task | Files to touch | Do NOT touch |
|---|---|---|
| Create outcomes integration module | `src/venruk/integrations/outcomes.py` (new) | `learning/*` internals |
| Emit from AutonomousEngine audit tail | `src/venruk/autonomous/engine.py` | — |
| Webhook config in `venruk.yaml` | `src/venruk/config/schema.py` or profile config | — |
| Slack + PagerDuty stub adapters | `src/venruk/integrations/outcomes.py` | — |
| Recommendation export → Gen5 propose | `src/venruk/cli/commands/learning.py`, `autonomous/engine.py` | Gen3 OutcomeEngine internals |
| Jira outcome status sync (ADOPTED/IGNORED) | `src/venruk/integrations/jira.py` | — |

**Exit criteria:**
- Approve autonomous action → webhook fires with audit ID
- Gen3 recommendation → propose → Jira ticket → outcome tracked
- Gap matrix 2B.7 → ✅ Done

**ADR:** Only if new public webhook schema needs documenting

---

## Sprint W-4 (Weeks 7–8) — Gen3 cron + store RBAC (W-E5, W-E6)

**Goal:** Scheduled snapshots in production; TF-3 enforced at store read boundary.

| Task | Files to touch | Do NOT touch |
|---|---|---|
| GitHub Action / cron template for snapshots | `.github/workflows/venruk-learning-snapshot.yml` (new), `cli/commands/learning.py` | `learning/snapshot.py` |
| SaaS scheduler hook (stub for Phase 6 queue) | `src/venruk/saas/control_plane.py` | — |
| RBAC on store read: `IdentityContext` check | `src/venruk/store/_filesystem.py`, `store/_postgres.py` | Store schema internals |
| Wire identity from API → store | `src/venruk/api/server.py`, `src/venruk/trust/identity.py` | — |
| Cross-tenant read denial tests | `tests/unit/store/test_rbac_read.py` (new) | — |
| Update GEN1_3_WIRING_REVIEW.md | `docs/architecture/03-integration/GEN1_3_WIRING_REVIEW.md` | — |

**Exit criteria:**
- Nightly snapshot runs via documented cron
- Store read returns 403 on tenant mismatch
- Gap matrix 2A.2, 2B.5 → ✅ Done
- Wiring review: all boundaries ✅ or explicitly deferred with ADR

---

## Sprint summary table

| Sprint | Epics | Primary files | Phase unblocked |
|---|---|---|---|
| W-1 | W-E1 | `scan_service.py`, `runtime_orchestrator.py`, `scan.py` | P6 scale, nervous system complete |
| W-2 | W-E2, W-E3 | `dashboard/*`, `api/server.py`, `runtime_orchestrator.py` | P5-E6, P5-E7 |
| W-3 | W-E4 | `integrations/outcomes.py`, `autonomous/engine.py`, `jira.py` | P5-E3 recommendations |
| W-4 | W-E5, W-E6 | `learning.py`, `store/*`, `trust/identity.py` | P6-E4 cron, SOC2 RBAC evidence |

---

## Scheduling vs Phase 5

```mermaid
gantt
    title Gen1-3 Wiring vs Phase 5
    dateFormat YYYY-MM-DD
    section Wiring
    W-1 ScanService        :w1, 2026-07-01, 2w
    W-2 Dashboard+Fleet    :w2, after w1, 2w
    W-3 Outcomes           :w3, after w2, 2w
    W-4 Cron+RBAC          :w4, after w3, 2w
    section Phase5
    P5-1 Blueprint         :p1, 2026-07-01, 2w
    P5-2 to P5-4 Layer1+2  :p2, after p1, 6w
    P5-5 to P5-8 Surfaces  :p5, after w2, 8w
```

**Critical path:**
- Complete **W-1 before P6** (scale requires ScanService persist)
- Complete **W-2 before P5-7** (dashboard fleet + GitHub App demo)

---

## Approved wiring points reference

### Gen1 — `EngineeringIntelligencePlatform`

| Caller | How to wire | File | Status |
|---|---|---|---|
| Orchestrator | `platform.analyze()` | `app/runtime_orchestrator.py` | ✅ |
| PR gate explain | `platform.explain(finding_id)` | `cli/commands/ci.py` | ✅ |
| Copilot | ContextBuilder + EvidenceResolver | `copilot/` | ✅ |
| API | `/scans/latest`, policy, compliance | `api/server.py` | ✅ |
| Dashboard | `/api/sync-store` | `dashboard/store_sync.py` | ⚠️ W-2 |

**Do NOT:** Add LLM to `reasoning/engine.py`, `correlation/engine.py`.

### Gen2 — `EngineeringIntelligenceFabric`

| Caller | How to wire | File | Status |
|---|---|---|---|
| Orchestrator | `fabric.notify_scan_complete(...)` | `app/runtime_orchestrator.py` | ✅ |
| Fleet CLI | `fabric.register_repository(...)` | `cli/commands/fleet.py` | ✅ |
| API | `/fleet/health` | `api/server.py` | ✅ |
| Dashboard fleet view | `fabric.summary()`, `fabric.stale_repositories()` | `dashboard/server.py` | ❌ W-2 |
| Copilot auto-inject | Pass fabric on Team+ | `runtime_orchestrator.py` | ❌ W-2/W-3 |

**Do NOT:** Duplicate registry logic outside `fabric/registry.py`.

### Gen3 — `LearningFabric`

| Caller | How to wire | File | Status |
|---|---|---|---|
| Orchestrator | `learning.snapshot_now(...)` | `app/runtime_orchestrator.py` | ✅ |
| CLI cron | `venruk learning snapshot` | `cli/commands/learning.py` | ✅ |
| Copilot history | `learning.trends(org_id)` | `copilot/capabilities/history.py` | ✅ |
| Outcome webhooks | `OutcomeEngine` via public API only | `integrations/outcomes.py` | ❌ W-3 |
| Scheduled snapshots | Cron / GitHub Action | `.github/workflows/` | ❌ W-4 |

**Do NOT:** Modify snapshot engine internals in `learning/snapshot.py`.

---

## Compliance checklist (end of W-4)

| Boundary | Target |
|---|---|
| Scan → Store | ✅ ScanService single path |
| Store → ContextProvider | ✅ unchanged |
| Gen1 → Copilot | ✅ unchanged |
| Gen2 → Copilot | ✅ auto-inject Team+ |
| Gen3 → Copilot | ✅ unchanged |
| Gen3 ← ConversationSnapshot | ✅ unchanged |
| Dashboard → Store | ✅ no legacy cache |
| Fleet → Dashboard | ✅ fleet view live |
| Outcomes webhooks | ✅ Slack/PagerDuty/Jira stubs |
| PolicyEngine → PR gate | ✅ unchanged |
| Store read RBAC | ✅ TF-3 complete |


### What is missing / partial

| Gap | Impact | Planned action (Phase 5 prep) | Engine change? |
|---|---|---|---|
| **ScanService direct persist** | Orchestrator bypasses ScanService; Phase 1.1 incomplete | Route `Orchestrator.run` → ScanService → Store in one write path | No |
| **Dashboard legacy cache** | Split-brain: sync-store vs old cache path | Retire legacy cache; dashboard reads store only | No |
| **Dashboard fleet view** | Fleet CLI works; UI doesn’t show org health | Wire `fabric.summary()`, `stale_repositories()` to dashboard API | No |
| **Gen2 optional in copilot** | Org context often empty unless fabric injected | Orchestrator passes fabric to copilot on Team+ profiles automatically | No |
| **Outcomes webhooks** | Gen5 actions don’t notify external systems | New `integrations/outcomes.py` emitting from AutonomousEngine audit tail | No |
| **Gen3 scheduled snapshots** | CLI only; no cron | Fleet cron / SaaS scheduler for `learning snapshot` | No |
| **Recommendation workflow (2B.7)** | Policy recommendations not actionable end-to-end | Wire recommendation export → Gen5 propose path | No |
| **Store RBAC at read** | API header RBAC only; store reads ungated | TF-3 read boundary on PostgreSQLStore | No |

---

## ADR policy

If wiring requires a **new public method** on Platform or Fabric (not new engine logic), file an ADR — "Public API extension via composition". Prefer orchestrator aggregation over engine changes.

---

## Related documents

| Document | Role |
|---|---|
| [GEN1_3_WIRING_GUIDE.md](GEN1_3_WIRING_GUIDE.md) | Approved wiring points |
| [GEN1_3_WIRING_REVIEW.md](GEN1_3_WIRING_REVIEW.md) | Post-sprint review template |
| [PHASE5_SPRINT_PLAN.md](PHASE5_SPRINT_PLAN.md) | Downstream consumer |
| [PHASE6_SPRINT_PLAN.md](PHASE6_SPRINT_PLAN.md) | W-E1 hard dependency for scale |
