# P-04 Scope Graph — read this first

**Sprint:** Execution Workspace  
**Updated:** 2026-07-16  
**Rule:** Implement only nodes marked `required` or `gap`. Skip `done` unless fixing.

---

## Exists today (do not re-read)

| Node | Path | State |
|------|------|-------|
| Platform shell | `WorkspaceShell.tsx`, `/execution` route | P-02 complete |
| Execution route page | `app/execution/page.tsx` → `WorkspacePage` | Re-exports shell only |
| Execution panel scaffold | `PlatformWorkspacePanel.tsx` | P-02 EmptyState placeholder |
| PC-06 BFF routes | `routes/execution_routes.py` | Sessions, plan, patches, validate, apply, ci-recover |
| PC-03 fix BFF (partial) | `routes/product_routes.py` | explain, recommend, apply only |
| Remediation queue BFF | `workspace_routes.py` | `/v1/api/remediation/queue`, approve, reject |
| Execution runtime | `product/execution/` (E1–E8) | Facade + unit tests green |
| Fix agent facade | `product/fix_agent/facade.py` | approve/reject in facade; BFF incomplete |
| Autonomous engine | `autonomous/engine.py` | CLI-only; approve-gated |
| Audit emitter | `trust/audit.py` | Backend ready |
| Scan SSE pattern | `useScanEvents.ts`, `realtime.py` | P-03 — reuse for execution jobs |
| ConfidenceBadge (VDS) | `vds/components/ConfidenceBadge.tsx` | Not wired to execution UI |
| Decision Queue (engineering) | `DecisionQueueWidget.tsx` | fix/defer via decision ledger, not remediation |
| Finding drawer | `FindingDetailDrawer.tsx` | Remediation text; no diff preview |
| Engineering context | P-03 complete | Finding → execution handoff source |

---

## P-04 Wave 1 (implement first)

| ID | Deliverable | Path | Depends |
|----|-------------|------|---------|
| X-01 | Execution workspace panel | `ExecutionWorkspacePanel.tsx`, `WorkspaceShell.tsx` | — |
| X-02 | Execution API client hooks | `useExecutionQueries.ts`, `execution-api.ts` | X-01 |
| X-03 | Remediation queue UI | `ExecutionQueuePanel.tsx` | X-02 |
| X-04 | Fix suggestion cards | `FixSuggestionCard.tsx` + `ConfidenceBadge` | X-02 |
| X-05 | Approve / reject / defer actions | Wire to `/v1/api/remediation/*` | X-03, X-04 |
| X-06 | Execution integration smoke | `test_execution_workspace_smoke.py` | X-01…X-05 |

---

## P-04 Wave 2 (after Wave 1)

| ID | Deliverable | Notes |
|----|-------------|-------|
| X-07 | Execution timeline | Session lifecycle UI (mirrors `EngineeringTimelineWidget` pattern) |
| X-08 | Validation status panel | Surface `POST .../patches/{id}/validate` results |
| X-09 | Job status SSE + poll fallback | Extend `realtime.py` or poll `/sessions/{id}` |
| X-10 | Fix agent BFF parity | `generate`, `approve`, `reject` on product routes |
| X-11 | Engineering → execution bridge | Decision Queue "Fix now" opens execution with finding context |
| X-12 | Playwright E2E | `e2e/execution-workspace.spec.ts` |

---

## Explicitly out of scope (P-05+)

- Knowledge workspace / blueprint gallery (P-05)
- Full autonomous CLI parity in every edge case
- Batch BC/D widget polish
- SAML / enterprise admin
- OpenAPI doc generation pass (unless Day-One blocker)

---

## Read order for agents

1. This file
2. `P-04/README.md`
3. `execution_routes.py` + `product/fix_agent/facade.py`
4. `PlatformWorkspacePanel.tsx` (what to replace)
5. Master plan § P-04 for acceptance criteria

---

END
