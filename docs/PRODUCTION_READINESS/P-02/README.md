# Sprint P-02 — Engineering Experience Platform

**Status:** **COMPLETE** ✅ (exited 2026-07-15)  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md) — read this first  
**Sprint exit:** [SPRINT_EXIT.md](./SPRINT_EXIT.md)  
**Master plan:** [§ P-02](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-02--engineering-experience-platform)  
**P-01 exit:** [P-01/SPRINT_EXIT.md](../P-01/SPRINT_EXIT.md)  
**Live status:** [01_LIVE_EXECUTION_STATUS.md](../01_LIVE_EXECUTION_STATUS.md)

---

## Sprint goal

Deliver the **Engineering Experience Platform shell** — navigation, layouts, auth entry, command palette, search scaffold, and workspace routing.

## Wave 1 — complete

| ID | Deliverable | Status |
|----|-------------|--------|
| R-01 | Platform route map (6 paths) | ✅ Done |
| R-02 | Auth provider + login page | ✅ Done |
| R-03 | Auth/tenant BFF headers | ✅ Done |
| R-04 | Organization switcher | ✅ Done |
| R-05 | Breadcrumbs | ✅ Done |
| R-06 | Command palette ≥15 + search nav | ✅ Done |
| R-07 | Global search bar scaffold | ✅ Done |
| R-08 | Platform workspace scaffolds | ✅ Done |
| R-09 | Scan API enqueue | ✅ Done |
| R-10 | SSE toast notifications | ✅ Done |
| R-11 | Permission-aware mode registry | ✅ Partial (tier limit) |
| R-12 | CSP / security headers (dev) | ✅ Done |
| R-13 | Notifications feed scaffold | ✅ Done |
| R-14 | Integration smoke tests | ✅ Done |
| OIDC | Staging redirect + callback UI | ✅ Done |

## Key paths

- Shell: `src/venruk/dashboard/web/src/components/WorkspaceShell.tsx`
- Notifications: `src/venruk/dashboard/web/src/components/NotificationsPanel.tsx`
- Platform routes: `src/venruk/dashboard/web/src/lib/workspace-platform-routes.ts`
- Auth: `src/venruk/dashboard/web/src/lib/workspace-auth.tsx`
- Login: `src/venruk/dashboard/web/src/app/login/page.tsx`
- OIDC callback: `src/venruk/dashboard/web/src/app/login/callback/page.tsx`
- SSO API: `src/venruk/saas/sso_routes.py`, `src/venruk/saas/oidc_flow.py`

---

END
