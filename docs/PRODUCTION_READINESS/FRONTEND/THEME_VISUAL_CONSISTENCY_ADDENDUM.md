# Theme Visual Consistency System — registry addendum

**Problem this fixes:** the liveliness addendum solves motion parity across
themes. It does not solve the more common drift: severity colors, chart
palettes, hover/focus states, and icon treatments getting reinvented
per-page because 39 mocks were built in separate sessions. This addendum
locks the *static* visual system so no page has to make its own color
judgment call.

**The mechanism that actually makes 39 pages consistent:** it is not 39
independent reviews. It's a small number of shared VDS primitives (Card,
Table, Pill, StatTile, GraphCanvas, ~40 total) plus complete token tables
below. A page is either built entirely from primitives + tokens, or it is
wrong — there is no third option where a page "invents" a look. The
per-page review's job is a token audit (§5), not a color critique.

---

## 1. Severity/status color — one hue mapping, four theme realizations

Severity NEVER gets reassigned hues per page: critical=red, high=orange,
medium=amber, low=blue, info=gray, success=green. This is already stated as
a rule; here are the actual per-theme values so nobody has to guess:

| Token | Obsidian Glass | Editor Gray | Executive Paper | Executive Hybrid |
|---|---|---|---|---|
| `--severity-critical-text` | `#F09595` | `#F14C4C` | `#991B1B` | *(= Paper)* |
| `--severity-critical-bg` | `rgba(226,75,74,.15)` | `rgba(241,76,76,.12)` | `#FEF2F2` | *(= Paper)* |
| `--severity-critical-border` | `rgba(226,75,74,.40)` | `rgba(241,76,76,.35)` | `#FECACA` | *(= Paper)* |
| `--severity-high-text` | `#FAC775` | `#DD8452` | `#9A3412` | *(= Paper)* |
| `--severity-high-bg` | `rgba(239,159,39,.15)` | `rgba(221,132,82,.12)` | `#FFF7ED` | *(= Paper)* |
| `--severity-medium-text` | `#F5D08A` | `#CCA700` | `#854D0E` | *(= Paper)* |
| `--severity-medium-bg` | `rgba(204,167,0,.14)` | `rgba(204,167,0,.12)` | `#FEFCE8` | *(= Paper)* |
| `--severity-low-text` | `#7FB3F0` | `#4FC1FF` | `#1D4ED8` | *(= Paper)* |
| `--severity-low-bg` | `rgba(55,148,255,.14)` | `rgba(79,193,255,.12)` | `#EFF6FF` | *(= Paper)* |
| `--severity-info-text` | `#9AA5B1` | `#858585` | `#475569` | *(= Paper)* |
| `--severity-success-text` | `#7DDBA8` | `#4EC9B0` | `#166534` | *(= Paper)* |
| `--severity-success-bg` | `rgba(125,219,168,.14)` | `rgba(78,201,176,.12)` | `#F0FDF4` | *(= Paper)* |

Rule: every `VPill`, table status cell, donut-chart legend, and hero banner
in every one of the 39 mocks resolves through these ten tokens. Never a
hand-picked hex. Executive Hybrid's content region always equals Paper —
only its sidebar differs (per the liveliness addendum's bridge rule).

---

## 2. Chart color palette — one categorical set, everywhere

Trends, Executive summary, People, Benchmarks, DORA, Portfolio trends, Risk
distribution — roughly 12 of the 39 mocks carry multi-series charts. One
palette, referenced by index, never invented per chart:

```
--chart-series-1: var(--accent-primary)      /* the theme's own accent */
--chart-series-2: <complementary hue, fixed per theme, e.g. violet/teal pairing>
--chart-series-3: <tertiary, warm>
--chart-series-4: <neutral/gray, for "average"/"baseline" reference lines>
--chart-series-5: <dashed/muted variant of series-1, for "industry benchmark" lines>
```

Rule: a chart with an "industry benchmark" or "fleet average" dashed
reference line (Portfolio trends, Benchmarks) always uses `--chart-series-4`
or `-5` with a dashed stroke — this exact pattern appears in at least 4
mocks and must be the same component, not redrawn per page. Sequential
data (heatmaps: Complexity heatmap, Contributor activity calendar) uses a
separate `--chart-sequential-{1..5}` ramp from cool→warm, not the
categorical set.

---

## 3. Interaction states per card family — hover / focus / disabled

Every card style needs the same three states defined once, since hover
behavior is the single most-repeated interaction across 39 pages:

| State | glass (Obsidian) | flat_admin (Editor Gray) | paper (Executive Paper/Hybrid content) |
|---|---|---|---|
| **hover** | border opacity 6%→10%, no movement | background steps one level lighter (`--surface` → `--surface`+1), no glow | `shadow-sm` → `shadow-md`, 1–2px lift |
| **focus-visible** | `--glow-sm` ring around element | flat 1px accent outline, 2px offset, no glow | 2px accent outline, 2px offset, no glow |
| **disabled** | opacity 0.5, hover disabled | opacity 0.4, hover disabled | opacity 0.45, background stays white (ink fades, paper doesn't gray) |
| **selected/active** | accent border + `--glow-sm` | 2px accent left border, no glow | accent border + tint background (`--bg-accent` at 6%) |

Rule: these four states are defined ONCE per card family in VDS, not
per-component. A `VCard`, `VStatTile`, and table row all inherit from the
same card-family state definitions — a reviewer checks "does this
component use the shared state mixin," not "does this hover look right."

---

## 4. Icons and decorative art — one source, recolored only

- **Icons**: one icon set, one stroke width, used everywhere. Only the
  color changes per theme, via `currentColor` resolving to a text/icon
  token — never a different icon library or icon style (rounded vs sharp)
  swapped in for a different theme. If Editor Gray "feels" like it needs
  sharper icons, that's a stroke-width token change applied globally, not a
  per-theme icon swap.
- **Decorative/illustrative art** (VEmptyState illustrations, Marketplace
  featured-banner art, onboarding aurora gradient): single inline SVG per
  illustration, using theme tokens or `currentColor` for all fills/strokes,
  so it recolors automatically. Never a separate hand-drawn asset per
  theme. Ambient pattern layers (circuit traces, dot-grids) are disabled
  entirely in Executive Paper per the visual_treatments rule — not
  recolored, removed.
- **Avatars**: initials-based `VAvatar`, background hue derived
  deterministically from user id through one shared hash function — same
  hue for the same person in every theme, not re-randomized per page.

---

## 5. The per-page review is a token audit, not a color critique

Add to the fidelity review protocol: for each of the 39 pages, in each of
the 4 themes, **grep the page's rendered styles for any hex value or color
that does not resolve to a token from §1–§4 (or the base theme tokens)**.
Any hit is a defect — it means the page invented a color instead of
consuming the shared system, which is exactly how the "each page looks
different" problem happens across 39 independently-mocked pages. This is a
mechanical check, not a judgment call, and it scales to all 39 pages
without needing 39 separate design reviews.

---

## 6. Validation additions

```json
"severity_colors_resolve_to_shared_tokens": true,
"chart_series_resolve_to_shared_palette": true,
"no_hardcoded_hex_outside_token_system": true,
"icon_set_single_source_across_themes": true,
"avatar_hue_deterministic_per_user": true
```
