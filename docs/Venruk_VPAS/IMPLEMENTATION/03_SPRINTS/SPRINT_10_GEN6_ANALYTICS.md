# Sprint 10+ — Future Evolution: Gen6 Analytics Sub-Sprint

**Status:** 🟡 IN PROGRESS (Gen6 analytics slice complete)
**Date:** 2026-07-05
**Master Plan:** `11_MASTER_VPAS_SPRINT_PLAN.md` §Sprint 10+
**Program:** Future Evolution (Gen6 → Gen10), delivered as generation sub-sprints

---

## Scope of this slice

The Sprint 10+ program is multi-generation. This slice delivers the **Gen6
Analytics** capabilities, all gated behind the `gen6_analytics` feature flag
(default **OFF** — no Gen6 code runs in production without explicit opt-in).

**Explicitly NOT implemented in this slice (per direction):**
- Federated Engineering / federated learning (ENG-0904, Gen10) — deferred
- Autonomous Engineering evolution (ENG-0903), Engineering Genome (ENG-0900), Digital Twin (ENG-0901)

---

## Delivered

| ENG ID | Capability | Module | Flag |
|--------|------------|--------|------|
| — | Analytics Core (privacy-respecting event store) | `platform/analytics_core.py` | — |
| ENG-0311 | Experience Analytics | `experience/analytics.py` | `gen6_analytics` |
| ENG-0813 | Enterprise Analytics | `enterprise/analytics.py` | `gen6_analytics` |
| ENG-0404 | Widget SDK | `projections/widget_sdk.py` | `gen6_widget_sdk` |

**Gate:** `tests/unit/gen6/` — analytics 8/8 + widget SDK 10/10 PASS.

## Widget SDK (ENG-0404)

Formal authoring contract for custom widgets that coexist with the canonical 65
(ENG-0403). Registration validates slug uniqueness (rejects canonical
collisions + duplicates), enforces a real `WidgetType`, and validates required
data keys at build time; output is a standard `WidgetDTO` (no parallel render
path). Flag-gated behind `gen6_widget_sdk` (default OFF) — register/build raise
`PermissionError` when disabled. Lives in `projections/` and respects the
projections import law.

---

## Architectural guarantees

1. **Feature-flag gated (default OFF).** `gen6_analytics` added to
   `FeatureFlagsRuntime.DEFAULTS`. Disabled calls raise `PermissionError` —
   Gen6 never runs in production without opt-in (Sprint 10+ acceptance criteria).
2. **Privacy by construction.** The analytics core stores **no PII** — actor
   identities are salted-SHA256 hashed to opaque ids; only enum `kind` + numeric
   `value` + tags are persisted. Verified by test.
3. **No new platform capability shape.** ENG-0311/0813 were already in the
   capability catalog (previously `missing`); now bound to real modules at
   `partial`. Enterprise Analytics composes Experience Analytics + PortfolioManager.
4. **MVP regression safe.** Full architecture + product + presentation + reasoning
   suites remain green.

---

## Design flaws fixed during this slice

Two pre-existing **circular imports** were exposed by cold import order and fixed
at the root (no workarounds):

1. `projections/engineering_projection.py` → `reasoning.coordinator` (module-top)
   → **made lazy** (single use site). Breaks `projections ↔ reasoning` cycle.
2. `contracts/scan_report/exporter.py` → `intelligence.services.bundle` (module-top,
   type-only use) → **moved under `TYPE_CHECKING`**. Breaks
   `bundle → workspace → projections → contracts → exporter → bundle` cycle.

Both modules now import cleanly as cold entry points regardless of order.

---

## Remaining Gen6+ (future slices)

| Item | ENG | Gen |
|------|-----|-----|
| Full IDE integration | ENG-0409 | Gen6 |
| Cluster Runtime | ENG-0717 | Gen6 |
| Capability Packs | ENG-0809 | Gen6 |
| Slack/Teams / Wallboard / Mobile renderers | ENG-0415/0416/0417 | Gen7–8 |
| Engineering Genome / Digital Twin / Federated | ENG-0900/0901/0904 | Gen10 |

**Next planned work:** Gen6 Widget SDK slice (or per user direction). Federated
learning remains deferred.
