# Venruk Design System (VDS)

**Status:** ACTIVE — P-01 implementation  
**Owner:** Platform Engineering / Face  
**Last updated:** 2026-07-14  
**Sprint:** [P-01/SCOPE_GRAPH.md](./P-01/SCOPE_GRAPH.md)

---

## Authority

VDS is the **single visual authority** for the Face dashboard. All workspaces inherit tokens, primitives, and themes from `src/venruk/dashboard/web/src/vds/`.

**Preview route:** `/vds-preview` (static export includes `vds-preview/index.html`)

---

## Import

```tsx
import { Button, Card, useVenrukTheme, vdsTokens } from "@/vds";
```

Barrel: `src/venruk/dashboard/web/src/vds/index.ts`

---

## Tokens

| Category | CSS vars | TS export |
|----------|----------|-----------|
| Color | `--bg-*`, `--text-*`, `--primary-*` | `vdsTokens.color` |
| Spacing (8pt) | `--space-1` … `--space-6` | `vdsTokens.spacing` |
| Radius | `--radius-sm/md/lg` | `vdsTokens.radius` |
| Elevation | `--shadow-*` | `vdsTokens.elevation` |
| Motion | `--motion-fast/normal` | `vdsTokens.motion` |

Themes override color vars only — **layout and spacing stay identical**.

---

## Themes

| ID | Label | Use |
|----|-------|-----|
| `obsidian-glass` | Obsidian Glass | Default premium dark |
| `dark` | Classic Dark | Legacy console |
| `executive-paper` | Executive Paper | Light / export |
| `high-contrast` | High Contrast | WCAG-focused |
| `venruk` | Venruk | Brand — ink nav, warm-gray canvas |

Persistence: `localStorage` key `venruk.face.theme`. Inline bootstrap script in `layout.tsx` prevents flash. `applyVenrukTheme()` sets `data-theme` on `<html>`.

---

## Primitives

| Component | Path | Notes |
|-----------|------|-------|
| Button | `vds/primitives/Button.tsx` | primary, secondary, ghost, danger |
| Input | `vds/primitives/Input.tsx` | label, hint, error |
| Card | `vds/primitives/Card.tsx` | glass surface |
| Badge | `vds/primitives/Badge.tsx` | neutral, primary, danger |
| Table | `vds/primitives/Table.tsx` | typed columns |
| Tabs | `vds/primitives/Tabs.tsx` | WAI-ARIA tab pattern |
| Dialog | `vds/primitives/Dialog.tsx` | Escape + overlay close |
| Drawer | `vds/primitives/Drawer.tsx` | right rail |
| Toast | `vds/primitives/Toast.tsx` | `ToastProvider` + `useToast` |
| Tooltip | `vds/primitives/Tooltip.tsx` | hover/focus |
| Skeleton | `vds/primitives/Skeleton.tsx` | loading lines |
| EmptyState / ErrorState | `vds/primitives/` | educational copy |

Domain badges (`SeverityBadge`, etc.) remain in `vds/components/` — Lucide migration in P-02.

---

## Motion (functional only)

| Class | Purpose |
|-------|---------|
| `vds-motion-loading` | Pulse |
| `vds-motion-thinking` | Shimmer |
| `vds-motion-execution` | Indeterminate bar |
| `vds-motion-complete` | Success flash |

Respects `prefers-reduced-motion`.

---

## Icons

**Lucide only** for new production UI (`lucide-react`). No emoji in chrome. Legacy inline SVG in Sidebar/widgets migrates in P-02…P-05.

---

## Build & CI

```bash
# From repo root:
make face-dev-clean    # local dev (clears .next)
make face-build        # static export → dashboard/frontend/ (auto-cleans .next)
make face-build-clean  # alias for face-build
make face-a11y         # axe WCAG 2.2 AA on fixtures

# From dashboard/web:
cd src/venruk/dashboard/web && npm run dev:clean
cd src/venruk/dashboard/web && npm run test:a11y
```

**Preview:** `/vds-preview` — all primitives exercised in one fixture page.

---

END
