# Mock Registry — build guide

**Machine-readable source:** [`MOCK_REGISTRY.json`](./MOCK_REGISTRY.json) (generated — do not hand-edit)  
**Content layer:** [`MOCK_REGISTRY_CLAUDE.json`](./MOCK_REGISTRY_CLAUDE.json)  
**Generator:** `uv run python scripts/engineering/build_mock_registry.py`  
**Vision doc:** [`VENRUK_FACE_UX_VISION.md`](./VENRUK_FACE_UX_VISION.md)  
**Assets:** [`mocks/`](./mocks/) (39 PNG reference images)

---

## Purpose

Turn mock PNGs into **buildable specs** so production matches reference art within 4px layout tolerance. Quick surface index: **[MOCK_REGISTRY_MAP.md](./MOCK_REGISTRY_MAP.md)** (M001–M039 ↔ official `mocks/` PNGs).

---

## What's in the JSON

| Section | Contents |
|---------|----------|
| `global.logo` | Exact Venruk mark (32×32, pulse SVG, wordmark) — same on every surface |
| `global.shell` | Sidebar 240px, header 56px, padding 24px, 6 platform workspaces |
| `global.themes` | All 4 themes with hex tokens + VDS implementation status |
| `global.motion_catalog` | Named animations (onboarding ring, scan SSE, drawer, theme switch) |
| `global.card_styles` | glass / flat_admin / paper — mapped per theme family |
| `global.breakpoints` | mobile / tablet / desktop / wide grid rules |
| `global.fidelity_requirements` | 4px tolerance, must-match checklist |
| `layout_templates` | Reusable grids (widget grid, 60/40 split, 3-col admin, overlays) |
| `theme_crosswalk` | How components adapt when user switches theme |
| `implementation_gaps` | Missing VDS themes, partial BFFs |
| `mocks[]` | **39 entries** — one per PNG |

---

## Per-mock fields

Each `mocks[n]` includes:

- `id` (M001–M039), `n`, `name`, `file`, `mock_asset`
- `route`, `query`, `trigger` (for overlays)
- `theme_reference` + `themes_compatible` (all 4 where applicable)
- `segment_visibility`, `tier_gate`
- `layout` + `layout_template`
- `hero` (widget, position, animation)
- `components[]` → VDS primitives + card_style
- `data_sources[]` → BFF endpoints
- `display_when` → when to show/hide
- `motion[]` → keys into `global.motion_catalog`
- `fidelity_notes` (where needed, e.g. onboarding pixel spec)
- `sprint` target

---

## Four themes — one global choice

| ID | VDS today | Registry tokens |
|----|-----------|-----------------|
| `obsidian-glass` | ✅ implemented | cyan glass default |
| `executive-paper` | ✅ implemented | light boardroom |
| `executive-hybrid` | ⬜ P-09 | light canvas + `#0a0a0a` sidebar |
| `editor-gray` | ⬜ P-09 | VS Code/Cursor flat gray |

Theme switch: 200ms CSS variable crossfade — **layout never changes**.

---

## Fidelity workflow (P-05+)

1. Pick mock `M0xx` from registry
2. Implement route + components per `components[]`
3. Wire `data_sources[]`
4. Apply `motion[]` from catalog
5. Test all 4 themes via `themes_compatible`
6. Optional P-09: visual regression vs `mock_asset` PNG

---

## Regenerate after changes

```bash
uv run python scripts/engineering/build_mock_registry.py
```

Edit **`scripts/engineering/build_mock_registry.py`** (`MOCK_DEFS`, `FOLD_MAP`, endpoint truth) or **`MOCK_REGISTRY_CLAUDE.json`** (content specs, acceptance, normalization) — then regenerate. Never hand-edit `MOCK_REGISTRY.json`.

---

## Mock index (quick)

| # | ID | Route | Theme ref |
|---|-----|-------|-----------|
| 1 | M001 | `/` | obsidian |
| 2 | M002 | `/engineering` | obsidian |
| … | … | … | … |
| 23 | M023 | `/onboarding` | obsidian (overlay) |
| 24 | M024 | Cmd+K | obsidian |
| 39 | M039 | responsive spec | all |

Full table in `MOCK_REGISTRY.json` → `mocks`.
