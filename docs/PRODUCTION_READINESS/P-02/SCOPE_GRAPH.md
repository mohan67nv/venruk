# P-02 Scope Graph — read this first

**Sprint:** Engineering Experience Platform  
**Updated:** 2026-07-15  
**Rule:** Implement only nodes marked `required` or `gap`. Skip `done` unless fixing.

---

## Exists today (do not re-read)

| Node | Path | State |
|------|------|-------|
| Workspace shell | `components/WorkspaceShell.tsx` | SPA at `/`, query-param modes |
| Sidebar / Header | `Sidebar.tsx`, `Header.tsx` | Token-driven; no platform routes |
| Command palette | `CommandPalette.tsx` | 14 commands; search hits not actionable |
| BFF client | `v1-api.ts`, `bff-fetch.ts` | Tier headers only |
| SSE hook | `useWorkspaceSse.ts` | Cache invalidation only |
| SSO backend | `saas/sso_routes.py` | API only — no login UI |
| VDS | `vds/` | P-01 complete |

---

## P-02 required (implement)

| ID | Deliverable | Path | Depends |
|----|-------------|------|---------|
| R-01 | Platform route map (6 paths) | `lib/workspace-platform-routes.ts`, `app/*/page.tsx` | — |
| R-02 | Auth provider + login page | `lib/workspace-auth.tsx`, `app/login/page.tsx` | — |
| R-03 | Auth/tenant headers in BFF | `v1-api.ts`, `bff-fetch.ts` | R-02 |
| R-04 | Organization switcher | `components/OrgSwitcher.tsx`, `Sidebar.tsx` | R-02 |
| R-05 | Workspace breadcrumbs | `components/WorkspaceBreadcrumbs.tsx`, `Header.tsx` | R-01 |
| R-06 | Command palette ≥15 cmds + search nav | `CommandPalette.tsx`, `WorkspaceShell.tsx` | R-01 |
| R-07 | Global search bar (scaffold) | `components/GlobalSearchBar.tsx`, `Header.tsx` | R-06 |
| R-08 | Platform workspace scaffolds | `components/platform/*.tsx` | R-01 |
| R-09 | Scan via API enqueue | `useWorkspaceTopbar.ts` → `POST /api/workspace/scan` | — |
| R-10 | SSE → shell toast | `useWorkspaceSse.ts`, `ToastProvider` in layout | — |
| R-11 | Permission-aware mode registry | `workspace-mode-registry.ts` | R-02 |
| R-12 | CSP / security headers (dev) | `next.config.mjs` | — |
| R-13 | Notifications feed scaffold | `components/NotificationsPanel.tsx` | R-10 |
| R-14 | Integration smoke tests | `tests/integration/devex/` | R-01…R-10 |

---

## Explicitly out of scope (P-03+)

- Full execution/knowledge widget surfaces
- SAML SSO
- Widget Lucide migration
- Playwright E2E suite (scaffold only in P-02)

---

## Read order for agents

1. This file
2. `P-02/README.md`
3. `lib/workspace-platform-routes.ts`
4. Only the component you are editing
5. Master plan § P-02 for acceptance criteria

---

END
