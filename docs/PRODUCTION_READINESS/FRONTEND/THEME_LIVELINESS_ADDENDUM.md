# Theme Liveliness System — registry addendum

**Problem this fixes:** the 39 mocks were each rendered in one reference theme
intentionally (onboarding in Obsidian, admin pages in Editor Gray, etc.), but
every page ships in all four themes. Naively stripping Obsidian's glow/laser/
particle effects for lighter themes makes those pages feel dead — confirmed
directly: the onboarding progress ring loses its "alive" quality when glow is
removed and nothing replaces it.

**The fix:** liveliness is not one effect dimmed four ways. It's four *native*
vocabularies for the same signal ("this is live / in progress / just
completed"). Every entry in `global.motion_catalog` must define a realization
per theme family — not a single animation with per-theme opacity/color swaps.

---

## 1. The four vocabularies

### Obsidian Glass — light is the signal
Already defined in `canonical_rules.visual_treatments`: `--glow-sm/md`, laser
gradient lines with `filter: drop-shadow`, particle fields, breathing borders.
Reference implementation for all four — this is the one the mocks show.

### Editor Gray — precision is the signal
This theme's register is a flat developer tool (VS Code / Cursor itself). Glow
would look like a cheap dark theme, not a precision instrument. Its liveliness
comes from small, fast, exact signals:
- **Edge-flash-in**: a 2px accent-colored left border animates in (translateX
  or width 0→2px, ~150ms ease-out) when a row/state becomes active — same
  language as a git gutter marker appearing.
- **Count-up**: numeric values animate from 0 (or previous value) to the
  target over ~500–700ms using tabular numerals — no light, pure motion of
  digits.
- **Top-edge progress line**: a 2px accent bar across the very top of the
  panel fills left→right — the VS Code "extension installing" pattern —
  instead of a glowing ring.
- **Dot micro-pulse**: live-status dots scale 1→1.15→1 on a ~1.6s loop, no
  bloom, no color glow — just scale, like a Live Share presence dot.

### Executive Paper — ink is the signal
Boardroom register: confident, quiet, no continuous ambient loops (a document
doesn't glow). Liveliness comes from a sense of things being *drawn* or
*settling*:
- **Ink reveal**: line/area charts draw via `stroke-dashoffset` animation,
  pen-like, left→right, ~800ms–1.2s once on load.
- **Count-up**: same numeric animation as Editor Gray (shared primitive,
  different context).
- **Elevation lift**: cards animate `box-shadow: var(--shadow-sm) →
  var(--shadow-md)` plus a 2–4px rise on load — the paper "settles" into
  place.
- **One-shot highlighter flash**: on a state change (approval, completion),
  the accent briefly saturates fully then eases back to its normal muted
  tone over ~400ms — like a highlighter stroke drying to permanent ink.
  Never loops. One flash per event, not ambient.

### Executive Hybrid — Paper content + one bridge point
Content region inherits Executive Paper's vocabulary exactly. The dark
sidebar is the exception by design: it keeps exactly one small Obsidian-style
glowing live-status indicator (e.g. the active nav item's dot, or a global
system-status dot) as a deliberate continuity anchor for people who switch
between Obsidian and Hybrid. This is not an inconsistency to fix — it's the
one intentional bridge and should be called out as such in review so nobody
"corrects" it to flat.

### Mobile (all themes)
Continuous ambient loops (breathing borders, particle fields, looping glow)
are disabled on mobile regardless of theme — battery/perf, not aesthetics.
Mobile keeps one-shot reveals (count-up, ink-draw, edge-flash) since those are
cheap and don't loop.

---

## 2. Restructure `global.motion_catalog`

Today each named motion is a single implementation. Change every entry to:

```json
"scan_complete": {
  "signal": "a running scan has just finished successfully",
  "by_theme_family": {
    "glass-dark":  { "technique": "glow_settle",     "mechanism": "active glow ring fades from --glow-md to resting border over 400ms, single soft bloom pulse", "duration_ms": 400 },
    "flat-dark":   { "technique": "edge_flash_in",   "mechanism": "top-edge progress line completes fill, then 2px accent left-border flashes in on the row", "duration_ms": 300 },
    "paper-light": { "technique": "highlighter_flash","mechanism": "accent briefly fully saturates then eases to muted tone; card elevation lifts one step", "duration_ms": 400 },
    "hybrid-light":{ "technique": "inherit:paper-light", "sidebar_exception": "nav live-status dot pulses once with Obsidian glow" }
  }
},
"onboarding_ring": {
  "signal": "background work is actively in progress, percentage-driven",
  "by_theme_family": {
    "glass-dark":  { "technique": "glow_ring_particles", "mechanism": "arc has --glow-md, particle field drifts behind ring", "duration_ms": "continuous while active" },
    "flat-dark":   { "technique": "top_edge_fill",        "mechanism": "ring replaced conceptually by numeric % + thin top-edge fill bar; no ring glow", "duration_ms": "continuous while active" },
    "paper-light": { "technique": "flat_arc_plus_micro_rotation", "mechanism": "solid accent arc, no glow; add a thin secondary dashed ring segment that rotates slowly (6s/rotation) behind the solid arc ONLY while scanning is active — restores a sense of ongoing work without glow", "duration_ms": "continuous while active" },
    "hybrid-light":{ "technique": "inherit:paper-light" }
  }
},
"pipeline_active_stage": {
  "signal": "this pipeline stage is currently executing",
  "by_theme_family": {
    "glass-dark":  { "technique": "breathing_border", "mechanism": "border opacity oscillates 40%\u219280%\u219240% over 2s loop with --glow-sm" },
    "flat-dark":   { "technique": "dot_micro_pulse",   "mechanism": "status dot scale-pulses 1\u21921.15\u21921, no border animation" },
    "paper-light": { "technique": "dot_micro_pulse_muted", "mechanism": "same scale-pulse, muted accent, no glow; stage card elevation is one step higher than idle stages" },
    "hybrid-light":{ "technique": "inherit:paper-light" }
  }
},
"drawer_open": {
  "signal": "a detail drawer/modal is entering",
  "by_theme_family": {
    "glass-dark":  { "technique": "slide_plus_backdrop_blur", "mechanism": "translateX + backdrop-filter blur(12px), 200ms ease-out" },
    "flat-dark":   { "technique": "slide_no_blur",             "mechanism": "translateX only, no blur (flat register never blurs), 180ms ease-out" },
    "paper-light": { "technique": "slide_plus_shadow_lift",    "mechanism": "translateX + shadow-md\u2192shadow-lg, 200ms ease-out" },
    "hybrid-light":{ "technique": "inherit:paper-light" }
  }
},
"approve_morph": {
  "signal": "an approve/reject action just succeeded",
  "by_theme_family": {
    "glass-dark":  { "technique": "button_to_check_glow", "mechanism": "button morphs to check icon with --glow-sm success, card slides out 350ms spring" },
    "flat-dark":   { "technique": "button_to_check_flash","mechanism": "button morphs to check icon, single left-border success flash, card slides out 300ms ease" },
    "paper-light": { "technique": "button_to_check_ink",  "mechanism": "button morphs to check icon, one-shot success highlighter flash, card slides out 300ms ease" },
    "hybrid-light":{ "technique": "inherit:paper-light" }
  }
},
"table_row_update": {
  "signal": "a table row's data just changed (live SSE update)",
  "by_theme_family": {
    "glass-dark":  { "technique": "row_glow_flash", "mechanism": "row background flashes --glow-sm tint for 200ms then settles" },
    "flat-dark":   { "technique": "row_edge_flash",  "mechanism": "left-border accent flash 200ms, no background change" },
    "paper-light": { "technique": "row_tint_flash",  "mechanism": "row background briefly tints bg-accent at 15% then fades to transparent over 400ms" },
    "hybrid-light":{ "technique": "inherit:paper-light" }
  }
},
"notification_unread": {
  "signal": "an unread item needs attention",
  "by_theme_family": {
    "glass-dark":  { "technique": "left_edge_glow", "mechanism": "1px accent left edge with --glow-sm, static (not looping)" },
    "flat-dark":   { "technique": "left_edge_flat", "mechanism": "2px solid accent left edge, no glow" },
    "paper-light": { "technique": "left_edge_flat", "mechanism": "2px solid accent left edge, no glow — dot indicator uses full accent saturation" },
    "hybrid-light":{ "technique": "inherit:paper-light" }
  }
}
```

Every OTHER catalog entry (chart draw-in, count-up stats, tab switch
cross-fade, theme switch itself) gets the same four-key treatment. The rule
of thumb when authoring a new one: **name the signal first** ("this means: X
just happened / X is ongoing"), then ask "how does each of the four registers
say that without borrowing another register's material" — glass borrows
light, flat borrows edges/numbers, paper borrows ink/elevation.

---

## 3. Per-mock application notes (the ones most exposed)

These mocks lean hardest on Obsidian-native effects and need explicit
per-theme-family realizations checked, not just "should work everywhere":

- **M023 onboarding** — ring liveliness (see `onboarding_ring` above); this is
  the one that prompted this addendum.
- **M020 workflow pipeline** — active-stage signal (`pipeline_active_stage`).
- **M008 execution queue** — approve/reject morph (`approve_morph`).
- **M016 scan history** — live scan row updates (`table_row_update`).
- **M025 notifications** — unread indicator (`notification_unread`).
- **M004 / M006 architecture graph** — node-focus pan+dim is geometry, not
  light, so it already translates cleanly; only the "violation" pill glow
  needs a flat-dark/paper-light realization (solid pill + border, no glow).
- **M012 platform ops / M009 knowledge graph** — live dots ("System online",
  pipeline "Live" chip) use `notification_unread`'s dot pattern.

---

## 4. New validation checks

Add to `global.validation` (or the generator's computed `validation` block):

```json
"every_motion_has_four_theme_realizations": true,
"no_glass_only_effect_reused_verbatim_in_light_themes": true,
"hybrid_sidebar_bridge_dot_documented_as_intentional": true
```

Concretely: fail the build if any `motion_catalog[key].by_theme_family` is
missing a key for `glass-dark`, `flat-dark`, `paper-light`, or `hybrid-light`,
or if a `flat-dark`/`paper-light` realization's `mechanism` string contains
`glow` or `particle` (a mechanical proxy for "someone just disabled the glass
effect instead of designing the flat/paper equivalent").

---

## 5. Review protocol addition

When screenshotting a page across all four themes for the fidelity review
(per `CURSOR_IMPLEMENTATION_BRIEF.md`'s definition-of-done), add one more
question beyond visual match: **does this theme's version feel equally
alive, in its own register, or does it feel like the glass version with
effects removed?** If the latter, the motion_catalog entry for that page's
active-state signal is missing a real flat-dark/paper-light realization —
fix the catalog entry, not the page.
