# ADR-009 — `governance/` as canonical policy domain

**Status:** ACCEPTED  
**Date:** 2026-06-30  
**Deciders:** Platform Qualification Review Board  
**MRP Sprint:** MRP-05 / AR AS4  
**Replaces:** informal `policy/` usage scattered across the codebase  

## Context

The Venruk codebase currently has two overlapping namespaces for policy-like
concerns:

1. `src/venruk/policy/` — contains `PolicyEngine`, `PolicyStore`, `NaturalLanguageCompiler`, etc.
2. `src/venruk/governance/` — contains adapters, runtime hooks, and CI-gate shims.

The distinction is unclear. Consumers (API, MCP, CLI) sometimes import from
`policy/` directly, and sometimes from `governance/adapters/`. There is no
canonical place to add new policy behaviour, and no boundary document.

## Decision

**`src/venruk/governance/` is the canonical domain for policy lifecycle and
enforcement.** All policy-related logic will live under this package:

```
governance/
├── __init__.py           # Re-exports public API: PolicyEngine, PolicyStore
├── engine.py             # PolicyEngine (migrated from policy/engine.py)
├── store.py              # PolicyStore (migrated from policy/store.py if exists)
├── natural_language.py   # NaturalLanguageCompiler (migrated from policy/)
├── adapters/
│   ├── ci.py             # CI-gate shim (deprecates direct policy/ imports)
│   └── api.py            # API-gate shim
├── runtime_hooks.py      # K8s, Datadog, Sentry hooks
└── models.py             # PolicyDraft, CompiledRule, PolicyVerdict
```

The original `src/venruk/policy/` package is **deprecated** (not deleted).
All consumers are migrated to import from `governance/`:

| Before | After |
|---|---|
| `from venruk.policy.engine import PolicyEngine` | `from venruk.governance import PolicyEngine` |
| `from venruk.policy.natural_language import PolicyCompiler` | `from venruk.governance.natural_language import PolicyCompiler` |

### What stays in `policy/`

- The old `policy/` directory remains as a **deprecation shim** re-exporting
  from `governance/`, with a `DeprecationWarning` (removed in Phase 7).
- The `policy/` sub-routes in `dashboard/v1_routes.py` are unaffected — they
  already reference `PolicyDraft` and `PolicyStore` which are semantic classes,
  not the package namespace.

## Consequences

- **One place to add policy logic.** CI gates, API gates, MCP catalog,
  and dashboard all import from the same canonical package.
- **No circular imports.** Governance imports `core.models`, `store`, and
  `trust` — all leaf modules.
- **Clear deprecation trail.** The old `policy/` path still works but emits
  visible warnings, giving consumers time to migrate (Phase 7).

## Finding

Closes **AR-V1-1** (`policy/` vs `governance/` overlap).