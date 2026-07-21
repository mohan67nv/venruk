# Sprint P-02 — Engineering Experience Platform — EXIT

**Status:** **COMPLETE** ✅  
**Exit date:** 2026-07-15  
**Scope graph:** [SCOPE_GRAPH.md](./SCOPE_GRAPH.md)  
**Master plan:** [§ P-02](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-02--engineering-experience-platform)

---

## Sprint goal

Deliver the **Engineering Experience Platform shell** — navigation, layouts, auth entry, command palette, search scaffold, workspace routing, notifications feed, and OIDC staging redirect.

## Deliverables

| ID | Deliverable | Status | Evidence |
|----|-------------|--------|----------|
| R-01 | Platform route map (6 paths) | ✅ | `workspace-platform-routes.ts`, `app/*/page.tsx` |
| R-02 | Auth provider + login page | ✅ | `workspace-auth.tsx`, `app/login/page.tsx` |
| R-03 | Auth/tenant BFF headers | ✅ | `v1-api.ts`, `bff-fetch.ts` |
| R-04 | Organization switcher | ✅ | `OrgSwitcher.tsx` |
| R-05 | Breadcrumbs | ✅ | `WorkspaceBreadcrumbs.tsx` |
| R-06 | Command palette ≥15 + search nav | ✅ | `CommandPalette.tsx`, `WorkspaceShell.tsx` |
| R-07 | Global search bar scaffold | ✅ | `GlobalSearchBar.tsx` |
| R-08 | Platform workspace scaffolds | ✅ | `components/platform/*.tsx` |
| R-09 | Scan API enqueue | ✅ | `useWorkspaceTopbar.ts`, scan confirm |
| R-10 | SSE → shell toast | ✅ | `useWorkspaceSse.ts`, `ToastProvider` |
| R-11 | Permission-aware mode registry | ✅ Partial | Tier-based mode filter in registry |
| R-12 | CSP / security headers (dev) | ✅ | `next.config.mjs` |
| R-13 | Notifications feed scaffold | ✅ | `NotificationsPanel.tsx`, `useNotifications.ts` |
| R-14 | Integration smoke tests | ✅ | `test_platform_shell_smoke.py` |
| OIDC | Staging redirect + callback | ✅ | `sso_routes.py`, `oidc_flow.py`, `login/callback` |

## Verification

```bash
make face-build          # 12 static routes
pytest tests/integration/devex/test_platform_shell_smoke.py
```

Manual: `/login` OIDC stub → Home; `n` opens notifications; ⌘K ≥16 commands; org switcher updates tenant header.

## Deferred to P-03+

- Deep execution/knowledge widget surfaces
- SAML SSO
- Full Playwright E2E suite
- Widget Lucide migration

---

END
