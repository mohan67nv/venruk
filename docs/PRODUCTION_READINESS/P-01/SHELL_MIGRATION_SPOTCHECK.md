# P-01 Shell Migration Spot-Check

**Sprint:** P-01 — Design System Foundation  
**Date:** 2026-07-14  
**Scope:** Verify workspace chrome uses VDS tokens (no hardcoded colors); theme switching applies to shell.

---

## Components checked

| Component | Path | Token usage | Theme-aware | Result |
|-----------|------|-------------|-------------|--------|
| Sidebar | `components/Sidebar.tsx` | `var(--primary-default)`, `var(--border-default)` | ThemeProvider + footer selects | ✅ Pass |
| Header | `components/Header.tsx` | CSS vars via classes | Inherits `[data-theme]` | ✅ Pass |
| WorkspaceShell | `components/WorkspaceShell.tsx` | `--sidebar-width` only inline | `.workspace-sidebar` classes | ✅ Pass |
| CommandPalette | `components/CommandPalette.tsx` | `var(--*)` surfaces/borders | Theme tokens | ✅ Pass |
| Global shell CSS | `app/globals.css` | `--sidebar-*`, `--text-*`, `--bg-*` | Per-theme overrides | ✅ Pass |

---

## Hardcoded color scan

```bash
rg '#[0-9a-fA-F]{3,8}|rgb\\(|\\bwhite\\b' src/venruk/dashboard/web/src/components/
```

**Result:** No hardcoded color values in shell components.

---

## Theme switch verification

| Check | Mechanism | Result |
|-------|-----------|--------|
| `data-theme` on `<html>` | `applyVenrukTheme()` in `ThemeProvider` | ✅ |
| Bootstrap before paint | Inline script in `layout.tsx` | ✅ |
| Sidebar background | `--sidebar-bg` per theme | ✅ |
| Footer dropdown contrast | `--sidebar-color-scheme` + `--sidebar-option-*` | ✅ |
| Themes registered | obsidian-glass, dark, executive-paper, high-contrast, venruk | ✅ |

---

## Out of scope (P-02+)

- Widget card migration to VDS primitives
- SeverityBadge emoji → Lucide
- Full workspace route polish
- OIDC login shell

---

## Spot-check conclusion

**Shell migration spot-check: PASS** — chrome is token-driven and theme-scoped. Widget migration deferred to P-02…P-05 per scope graph.

---

END
