# Sprint 10+ — Future Evolution: Gen6 Analytics Sub-Sprint

**Status:** ✅ COMPLETE (Gen6 program complete)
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
| ENG-0409 | IDE Integration | `integrations/ide_integration.py` | `gen6_ide_integration` |
| ENG-0717 | Cluster Runtime | `engineering_os/cluster_runtime.py` | `gen6_cluster_runtime` |
| ENG-0809 | Capability Packs | `enterprise/capability_packs.py` | `gen6_capability_packs` |

**Gate:** `tests/unit/gen6/` — 51/51 PASS (analytics + widget SDK + IDE + cluster + packs).

## Widget SDK (ENG-0404)

Formal authoring contract for custom widgets that coexist with the canonical 65
(ENG-0403). Registration validates slug uniqueness (rejects canonical
collisions + duplicates), enforces a real `WidgetType`, and validates required
data keys at build time; output is a standard `WidgetDTO` (no parallel render
path). Flag-gated behind `gen6_widget_sdk` (default OFF) — register/build raise
`PermissionError` when disabled. Lives in `projections/` and respects the
projections import law.

## IDE Integration (ENG-0409)

Unified adapter runtime for VS Code, JetBrains, and Cursor. Composes existing
presentation surfaces (``workspace/ide`` render, JetBrains findings + MCP bridge,
copilot IDE object) behind a single ``dispatch()`` contract with five actions:
``workspace``, ``diagnostics``, ``explain``, ``copilot``, ``tools``. Client
adapters add IDE-specific envelopes (IntelliJ tool-window metadata, Cursor MCP
marker) without altering engineering facts. Flag-gated behind
``gen6_ide_integration`` (default OFF).

## Cluster Runtime (ENG-0717)

Distributed worker coordination for scale-out execution. Tracks cluster nodes
(coordinator/worker roles), heartbeats, and least-loaded job assignment. Composes
Platform Runtime (ENG-0701) readiness into ``cluster_health()`` — no pipeline
duplication. Flag-gated behind ``gen6_cluster_runtime`` (default OFF).

## Capability Packs (ENG-0809)

Enterprise feature packaging — five canonical packs (security, architecture,
quality, compliance, enterprise) bundling ENG-* capabilities with tier and
licensing gates via ENG-0808. ``validate_pack()`` checks registry binding;
``enabled_eng_ids()`` returns the entitled union for a tenant. Flag-gated
behind ``gen6_capability_packs`` (default OFF).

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
| Full IDE integration | ENG-0409 | Gen6 — ✅ partial (`integrations/ide_integration.py`) |
| Cluster Runtime | ENG-0717 | Gen6 — ✅ partial |
| Capability Packs | ENG-0809 | Gen6 — ✅ partial |
| Slack/Teams / Wallboard / Mobile renderers | ENG-0415/0416/0417 ✅ Gen7–Gen8 partial |
| Engineering Genome / Digital Twin / Federated | ENG-0900/0901/0904 | Gen10 |

**Next planned work:** Sprint 11 — Platform Maturity & Zero-Debt Completion
(catalog sync, ENG-0709/0721, Gen5 P2 depth, all partial → implemented).
Federated learning remains deferred.
