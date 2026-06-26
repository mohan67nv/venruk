# Gen1–Gen3 Wiring Review (Post Phase 4)

**Date:** 2026-06-26  
**Scope:** Boundary wiring only — engines remain FROZEN  
**Reference:** [GEN1_3_WIRING_GUIDE.md](GEN1_3_WIRING_GUIDE.md)  
**Sprint plan:** [GEN1_3_WIRING_SPRINT_PLAN.md](GEN1_3_WIRING_SPRINT_PLAN.md)

---

## Summary

Gen1–Gen3 intelligence engines are **not modified**. This review confirms boundary wiring after Phase 3–4 sprint completion.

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

---

## Recommended wiring (no engine changes)

1. **Dashboard fleet view** — read `FleetRegistry` JSON via existing API; no Gen2 changes.
2. **Outcomes webhooks** — emit from `AutonomousEngine.execute` audit tail; Phase 5.
3. **ScanService direct persist** — route `Orchestrator.run` through ScanService for Phase 1.1 completion.

---

## Compliance with freeze policy

✅ No files modified under `src/venruk/intelligence/`, `fabric/`, or `learning/` in this sprint.  
✅ All new wiring uses public APIs only.
