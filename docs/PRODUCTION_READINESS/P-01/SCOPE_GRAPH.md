# P-01 Scope Graph — read this first, not the whole repo

**Sprint:** Design System Foundation  
**Updated:** 2026-07-14  
**Rule:** Implement only nodes marked `required` or `gap`. Skip `done` unless fixing.

---

## Exists today (do not re-read)

| Node | Path | State |
|------|------|-------|
| Themes | `src/venruk/dashboard/web/src/vds/themes/` | 3 themes + ThemeProvider |
| Tokens skeleton | `vds/tokens/index.ts` | color + motion aliases only |
| Badges | `vds/components/*Badge.tsx` | 5 domain badges (emoji symbols — migrate later) |
| Primitives partial | `vds/primitives/` | WidgetFrame, EmptyState, ErrorState, Skeleton |
| Global styles | `app/globals.css` + `themes/*.css` | `.btn`, glass panels, 8px radius ad-hoc |
| Static export | `next.config.mjs` → `dashboard/frontend/` | `output: "export"`; **dev uses `.next` only** |
| Theme switch | `Sidebar.tsx` | select + localStorage |
| A11y gate | `scripts/ci/check-face-a11y.mjs` | axe on hero + vds-preview fixtures |

---

## P-01 required (implement)

| ID | Deliverable | Path | Depends |
|----|-------------|------|---------|
| R-01 | Full token set (8pt grid, radius, elevation, typography, motion) | `vds/tokens/`, `materials.css` | — |
| R-02 | Primitives: Button, Input, Card, Table, Tabs, Badge, Dialog, Drawer, Toast, Tooltip | `vds/primitives/` | R-01 |
| R-03 | High-contrast theme | `vds/themes/high-contrast.css` | R-01 |
| R-04 | No-flash theme init | `app/layout.tsx` inline script + `applyVenrukTheme()` |
| R-03b | Central theme controller | `vds/themes/index.ts` → `applyVenrukTheme()` |
| R-05 | Motion states (loading/thinking/execution/complete) | `vds/motion/motion.css` | R-01 |
| R-06 | `/vds-preview` fixture route | `app/vds-preview/page.tsx` | R-02 |
| R-07 | Lucide icons standard | `package.json` + primitives | R-02 |
| R-08 | Barrel exports | `vds/index.ts` | R-02 |
| R-09 | Usage guide from implementation | `08_DESIGN_SYSTEM.md` | R-06 |
| R-10 | Built static export | `npm run build` → `dashboard/frontend/` | R-06 |

---

## Explicitly out of scope (P-02+)

- Workspace shell / routing changes
- Widget migration to new primitives
- SeverityBadge emoji → Lucide (P-02 widget pass)
- Storybook standalone app
- New product capabilities

---

## Read order for agents

1. This file
2. `P-01/README.md`
3. `vds/tokens/index.ts` + `vds/themes/index.ts`
4. Only the primitive file you are editing
5. Master plan § P-01 only if acceptance criteria unclear

---

END
