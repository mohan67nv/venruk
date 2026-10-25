# Theme addenda → registry / VDS / sprint map

**Status:** authoritative split (2026-07-17)  
**Inputs:** [THEME_LIVELINESS_ADDENDUM.md](./THEME_LIVELINESS_ADDENDUM.md), [THEME_VISUAL_CONSISTENCY_ADDENDUM.md](./THEME_VISUAL_CONSISTENCY_ADDENDUM.md)  
**Pipeline:** `scripts/engineering/build_mock_registry.py` → `MOCK_REGISTRY.json`  
**Implementation:** `src/venruk/dashboard/web/src/vds/`

---

## Executive summary

Claude’s two addenda solve **different drift modes** on the same 39 mocks:

| Addendum | Drift it prevents | Owner layer |
|----------|-------------------|-------------|
| **Liveliness** | “Obsidian with glow stripped” dead UI in light/flat themes | Registry `motion_catalog` (spec) → VDS `motion/` (CSS + hooks) |
| **Visual consistency** | Per-page hex, chart palette, hover reinvented 39 times | Registry `visual_token_system` (spec) → VDS `themes/` + primitives (tokens + mixins) |

**Rule:** mocks = structure + one reference theme screenshot. Registry = cross-theme contract. VDS = runtime. Pages consume VDS only — never invent motion or color.

---

## Three-layer model

```text
┌─────────────────────────────────────────────────────────────────┐
│ MOCK PNGs (M001–M039)                                           │
│  • layout, copy, component tree                                 │
│  • theme_reference = fidelity screenshot theme ONLY             │
└────────────────────────────┬────────────────────────────────────┘
                             │ MOCK_DEFS + Claude content merge
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ MOCK_REGISTRY.json (generated)                                  │
│  • motion_catalog[key].by_theme_family                          │
│  • visual_token_system (severity, charts, card states)          │
│  • motion_mock_exposure (which mocks stress which signals)      │
│  • validation gates (build-time)                                │
└────────────────────────────┬────────────────────────────────────┘
                             │ implement techniques + tokens
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ VDS (runtime)                                                   │
│  • themes/*.css — CSS variables                                 │
│  • motion/motion.css — technique classes                        │
│  • primitives/* — shared hover/focus/severity/chart consumption │
└────────────────────────────┬────────────────────────────────────┘
                             │ compose only from VDS
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│ Workspace panels (P-05 K-01…, engineering, execution, …)      │
└─────────────────────────────────────────────────────────────────┘
```

---

## Theme family crosswalk

Registry motion keys use **family ids** (addendum). Runtime themes use **product ids** (existing).

| Family (motion_catalog) | Product theme id | VDS CSS | Sprint |
|-------------------------|------------------|---------|--------|
| `glass-dark` | `obsidian-glass` | `obsidian-glass.css` | **Done** |
| `flat-dark` | `editor-gray` | `editor-gray.css` | **P-09** |
| `paper-light` | `executive-paper` | `executive-paper.css` | **Done** |
| `hybrid-light` | `executive-hybrid` | paper content + sidebar override | **P-09** |

Hybrid content region **inherits paper-light** motion + tokens. Sidebar keeps **one intentional Obsidian live dot** (documented — not a defect).

---

## What goes in the **registry** (build_mock_registry.py)

| Block | Source addendum | Purpose |
|-------|-----------------|---------|
| `theme_family_crosswalk` | Both | Maps family ↔ product theme id |
| `motion_catalog` (v2 shape) | Liveliness §2 | `signal` + `by_theme_family` per motion |
| `motion_mock_exposure` | Liveliness §3 | High-risk mocks → catalog keys |
| `visual_token_system.severity` | Consistency §1 | Per-family text/bg/border hex table |
| `visual_token_system.chart_palette` | Consistency §2 | `--chart-series-1..5`, sequential ramp |
| `visual_token_system.card_interaction_states` | Consistency §3 | hover/focus/disabled/selected per card family |
| `visual_token_system.icons_and_art` | Consistency §4 | Single icon set, avatar hash rule |
| `validation` (extended) | Both §4/§6 | Computed gates on regen |
| `companion_docs` | — | Links both addenda |
| Per-mock `motion_catalog_refs` | Liveliness §3 | Enriched from `motion_mock_exposure` |

**Not in registry:** React components, CSS files, Playwright baselines.

**Merge pipeline unchanged:** `MOCK_DEFS` (Cursor truth: routes, endpoints, layout) + `MOCK_REGISTRY_CLAUDE.json` (content) + `FOLD_MAP` → `enrich_mock()` → output. Addenda content lives in **GLOBAL constants** in the build script (single edit surface); addenda markdown remains human-readable spec.

---

## What goes in **VDS**

| VDS path | Registry input | Deliverable |
|----------|----------------|-------------|
| `themes/semantic-status.css` | `visual_token_system.severity` | `--severity-*` tokens per theme |
| `themes/obsidian-glass.css`, `executive-paper.css`, … | severity + chart tokens | Theme-scoped overrides |
| `themes/editor-gray.css` | same tables | **P-09** new file |
| `motion/motion.css` | `motion_catalog[].by_theme_family.technique` | One CSS class / keyframes per technique |
| `motion/useMotionSignal.ts` (new) | catalog key + active theme family | Resolves technique at runtime |
| `primitives/primitives.css` | `card_interaction_states` | Shared hover/focus mixins on Card, Table row |
| `components/SeverityBadge.tsx` | `--severity-*` | Replace ad-hoc `--color-status-*` mapping |
| `components/VStatTile`, `VPill` (new or extend Badge) | tokens + card states | **P-01 gap** — add as panels need them |
| Chart widgets (M005, M006, M013, …) | `--chart-series-*` | **K-15 / DG-04** when charts ship |

**Bridge during migration:** keep `--color-status-*` aliases → `--severity-*` so existing widgets don’t break.

---

## What stays in **sprint scope**

### Wave 0 — Theme foundation *(parallel to K-03, do not block org routes)*

| ID | Work | Layer | Blocks |
|----|------|-------|--------|
| **T-01** | Registry v2 motion + visual tokens + validation | Registry | — |
| **T-02** | Severity + chart CSS tokens (obsidian + paper) | VDS | T-01 |
| **T-03** | `useMotionSignal()` + core techniques (edge_flash, count_up, drawer variants) | VDS | T-01 |
| **T-04** | Card interaction state mixins on `Card` / `Table` | VDS | T-02 |
| **T-05** | Token audit script (`grep hex` on built CSS) | CI | T-02 |

### P-05 Wave 1 (org/knowledge) — **consume, don’t invent**

| ID | Mock | Theme rule |
|----|------|------------|
| K-03 | M015 | Table/badges via `SeverityBadge` + tokens; no custom hex |
| K-04 | M011 | Avatars: deterministic hash (registry rule) |
| K-05 | M013 | Paper card family; chart series when wired |
| K-06 | M016 | `table_row_update` motion when SSE live |
| K-07 | M009 | Live dots → `notification_unread` dot pattern |

K-03..K-07 **do not require** all four themes implemented — they require **no rogue colors** and catalog-named motion hooks where live states exist.

### P-05 Wave 3 — **full liveliness consumers**

| ID | Mock | Motion catalog keys |
|----|------|---------------------|
| K-10 | M023 | `onboarding_ring`, `scan_complete` |
| K-11 | M025 | `notification_unread`, `drawer_open` |
| K-08 | M008 bridge | `approve_morph` (execution) |
| K-15 | M005–M006, M018, M029 | charts + `graph_node_focus` |
| M020 pipeline | P-06 or K-15 | `pipeline_active_stage` |

### P-09 — **remaining themes**

- `editor-gray.css` + full flat-dark token + motion realization
- `executive-hybrid` sidebar override + bridge dot
- Four-theme Playwright fidelity + liveliness review question (addendum §5)

---

## Motion catalog ↔ mock exposure

Mocks called out in the liveliness addendum (highest Obsidian-only risk):

| Mock | Route / surface | Catalog keys | Wave |
|------|-----------------|--------------|------|
| M023 | Onboarding | `onboarding_ring`, `onboarding_step_transition`, `scan_complete` | K-10 |
| M020 | Workflow pipeline | `pipeline_active_stage` | P-06 / face mode |
| M008 | Execution queue | `approve_morph` | P-04 done UI; motion polish T-03 |
| M016 | Scan history | `table_row_update` | K-06 |
| M025 | Notifications | `notification_unread`, `drawer_open` | K-11 |
| M004, M006 | Architecture graph | `graph_node_focus`; violation pill → flat/paper pill | DG-04 |
| M009, M012 | Knowledge / platform ops | `notification_unread` (live dot) | K-07 / P-06 |

All other mocks inherit **generic** catalog entries (`drawer_open`, `tab_switch`, `count_up`) via shared primitives.

---

## Validation gates (registry build)

Computed on `uv run python scripts/engineering/build_mock_registry.py`:

| Gate | Addendum | Mechanism |
|------|----------|-----------|
| `every_motion_has_four_theme_realizations` | Liveliness | Each catalog key has 4 family keys |
| `no_glass_only_effect_in_flat_or_paper` | Liveliness | `mechanism` must not contain `glow` or `particle` for flat-dark / paper-light |
| `hybrid_sidebar_bridge_documented` | Liveliness | `hybrid-light` entries may reference `sidebar_exception` |
| `severity_colors_in_token_system` | Consistency | Table present for all four families |
| `chart_palette_defined` | Consistency | series + sequential ramps defined |
| `motion_mock_exposure_refs_valid` | Both | Exposure keys exist in catalog |

**Future CI (T-05):** fail `face-build` artifact CSS on hardcoded hex outside allowlist.

---

## Fidelity review protocol (adds to existing mock review)

For each mock, reference theme + three other themes:

1. **Layout** — unchanged (existing 4px rule)
2. **Token audit** — no hex outside `visual_token_system` + base theme tokens
3. **Liveliness** — “Does this theme feel alive **in its register**, or like glass with effects removed?”

If (3) fails → fix `motion_catalog` entry, not the page.

---

## Current gap snapshot (post T-01)

| Area | Before | After T-01 registry | VDS runtime |
|------|--------|---------------------|-------------|
| `motion_catalog` | Single `className` per entry | Four-family `by_theme_family` | Legacy classes only |
| Severity | `--color-status-*` partial | Full `--severity-*` table in registry | Aliases in semantic-status.css |
| Charts | Ad hoc per widget | `--chart-series-1..5` in registry | Not wired to widgets yet |
| Card hover | Per-component | Defined once per card family | Partial in materials.css |
| editor-gray / hybrid | `planned_p09` | Spec complete in registry | CSS files missing |

---

## Decision log

| Decision | Rationale |
|----------|-----------|
| Addenda → GLOBAL in build script, not Claude JSON | Claude JSON is content layer; tokens/motion are engineering contract |
| Keep `theme_reference` on each mock | Fidelity screenshots stay one-theme; `compatible_themes` stays all four |
| Wave 0 parallel to K-03 | Org panels can ship with token discipline before full motion parity |
| P-09 for editor-gray + hybrid CSS | Already in `implementation_gaps`; addenda don’t pull theme files forward |
| `SeverityBadge` migrates to `--severity-*` | Single pill/table/donut path for 39 mocks |

---

## Commands

```bash
# Regenerate registry after MOCK_DEFS or addenda changes
uv run python scripts/engineering/build_mock_registry.py

# Face build (panels)
make face-build
```

---

## Related docs

- [THEME_LIVELINESS_ADDENDUM.md](./THEME_LIVELINESS_ADDENDUM.md)
- [THEME_VISUAL_CONSISTENCY_ADDENDUM.md](./THEME_VISUAL_CONSISTENCY_ADDENDUM.md)
- [MOCK_REGISTRY_MAP.md](./MOCK_REGISTRY_MAP.md)
- [P-05/SCOPE_GRAPH.md](../P-05/SCOPE_GRAPH.md) — Wave 0 `T-01`…`T-05`
