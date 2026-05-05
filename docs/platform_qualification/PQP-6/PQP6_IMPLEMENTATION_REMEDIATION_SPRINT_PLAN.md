# PQP-6 Implementation Remediation Sprint Plan

**Status:** Planning document — consolidates both implementation reviews (2026-06-27)  
**Source reviews:**
- Principal Software Engineer reject-first audit (full platform scope, score 74/100)
- Phase 5 Wave D audit (Wave D scope, score 78/100)

**Goal:** Close **100%** of findings — RC1, V1, V1.1, Low — with proper implementation and **zero regression** on frozen gens and existing green tests.

**Duration:** 10 two-week sprints (20 weeks)  
**Team assumption:** 2–4 engineers (can compress with parallel tracks)

**Process gate (every sprint):**
1. Reject-first re-audit of sprint scope  
2. `make check` green locally  
3. CI `make check` green on PR  
4. Characterization tests for any changed public path  
5. No modifications under `intelligence/`, `fabric/`, `learning/` except Principal Architect–approved bug fixes  
6. Sprint sign-off only when **all** mapped finding IDs for that sprint are ✅ Done

---

## Finding inventory — complete traceability

Every finding from both reviews is mapped below. **Nothing omitted.**

| ID | Source | Classification | Finding | Sprint | Status |
|---:|---|---|---|---:|---|
| R-A-RC1-1 | Review A | RC1 | Dashboard `create_workspace()` bypasses orchestrator; skips Gen1/Gen2/Gen3 | S2 | Open |
| R-A-RC1-2 | Review A | RC1 | `load_builtin_plugins()` ≠ production entry points (8 vs 11 scanners) | S2 | Open |
| R-A-RC1-3 | Review A | RC1 | GitHub Actions never runs `make check` | S1 | Open |
| R-B-RC1-1 | Review B | RC1 | GitLab `publish_pipeline_status` wrong endpoint | S0 | **Fixed** — verify + test |
| R-B-RC1-2 | Review B | RC1 | `venruk_policy_evaluate` missing from MCP catalog | S0 | **Fixed** — verify + test |
| R-A-V1-1 | Review A | V1 | Copilot integration Gen1 load duplicated 6× | S2 | Open |
| R-A-V1-2 | Review A | V1 | JWT/RBAC not wired to dashboard HTTP | S3 | Open |
| R-A-V1-3 | Review A | V1 | Three parallel scan→review execution paths | S2 | Open (resolved by S2) |
| R-A-V1-4 | Review A | V1 | No mechanical import-boundary enforcement | S7 | Open |
| R-B-V1-1 | Review B | V1 | DORA metrics are proxies labelled as measurements | S4 | Open |
| R-B-V1-2 | Review B | V1 | `_find_finding()` substring false positives | S4 | Open |
| R-B-V1-3 | Review B | V1 | Rate limiter resets per publisher instantiation | S4 | Open |
| R-B-V1-4 | Review B | V1 | `HttpPublisherClient` uses blocking `time.sleep` | S4 | Open |
| R-B-V1-5 | Review B | V1 | Dashboard `@app.on_event("startup")` deprecated | S3 | Open |
| R-B-V1-6 | Review B | V1 | CI workflows have no test/lint step | S1 | Open (= R-A-RC1-3) |
| R-B-V1-7 | Review B | V1 | `venruk.fix` vs `venruk.fixes` namespace collision | S7 | Open |
| R-B-V1-8 | Review B | V1 | `runtime_bridge.py` flat stub vs `runtime/` package | S0 | **Fixed** — verify deleted |
| R-A-V1.1-1 | Review A | V1.1 | `fix/` vs `fixes/` (same as R-B-V1-7) | S7 | Open |
| R-A-V1.1-2 | Review A | V1.1 | `policy/` vs `governance/` overlap | S7 | Open |
| R-A-V1.1-3 | Review A | V1.1 | Gen1 query engine public `NotImplementedError` landmines | S9 | Open |
| R-A-V1.1-4 | Review A | V1.1 | Enterprise scaffolds untested (saas, autonomous, fleet, etc.) | S9 | Open |
| R-B-V1.1-1 | Review B | V1.1 | VS Code extension uses blocking `spawnSync` | S8 | Open |
| R-B-V1.1-2 | Review B | V1.1 | Sourcegraph `result_count` always 1 | S4 | Open |
| R-B-V1.1-3 | Review B | V1.1 | SBOM license substring denies LGPL as GPL | S4 | Open |
| R-B-V1.1-4 | Review B | V1.1 | DORA silently swallows `load_scan` failures | S4 | Open |
| R-B-V1.1-5 | Review B | V1.1 | K8s enricher inert for runtime correlation | S6 | Open |
| R-B-V1.1-6 | Review B | V1.1 | JetBrains capability status marked `active` | S8 | Open (verify — may be `scaffold` now) |
| R-B-V1.1-7 | Review B | V1.1 | `build_trends_dashboard` dead code in production | S7 | Open |
| R-A-L-1 | Review A | Low | Heavy deps in core install (FastAPI, SQLAlchemy, OpenAI…) | S10 | Open |
| R-A-L-2 | Review A | Low | `cyclonedx-bom` commented out in pyproject.toml | S10 | Open |
| R-A-L-3 | Review A | Low | Dual dashboard frontends (`frontend/` + `web/`) | S10 | Open |
| R-A-L-4 | Review A | Low | Duplicate OpenAI version constraints | S10 | Open |
| R-A-L-5 | Review A | Low | Parallel GitHub publish paths (workflow vs copilot) | S5 | Open |
| R-B-L-1 | Review B | Low | `_workspace()` rebuilds full workspace per runtime event | S6 | Open |
| R-B-L-2 | Review B | Low | Publish registry global singleton not reset in tests | S9 | Open |
| R-B-L-3 | Review B | Low | `test_capability_inventory_no_ids` tautology | S9 | Open |
| R-B-L-4 | Review B | Low | CORS hardcoded to localhost | S3 | Open |
| R-B-L-5 | Review B | Low | Devtools trust confidence constant 0.85 | S4 | Open |
| R-B-XT-1 | Review B | Extra | MCP `initialize` missing `capabilities` field | S8 | Open |
| R-B-XT-2 | Review B | Extra | Sourcegraph reuses `HttpPublisherClient` (wrong semantic name) | S7 | Open |
| R-B-XT-3 | Review B | Extra | Missing negative-path tests (RuntimeCorrelator, GitLab publish) | S9 | Open |
| R-B-XT-4 | Review B | Extra | E2e tests use `create_workspace()` not orchestrator path | S2 | Open |

**Totals:** 38 tracked items — 3 already fixed (verify in S0), 35 to implement.

---

## Epic map

| Epic ID | Name | Closes findings | Sprints |
|---|---|---|---:|
| **IR-E0** | Verification & regression for prior fixes | R-B-RC1-1, R-B-RC1-2, R-B-V1-8 | S0 |
| **IR-E1** | CI/CD enforcement gate | R-A-RC1-3, R-B-V1-6 | S1 |
| **IR-E2** | Orchestrator as single composition hub | R-A-RC1-1, R-A-V1-1, R-A-V1-3, R-B-XT-4 | S2 |
| **IR-E3** | Scanner plugin parity (dev = prod) | R-A-RC1-2 | S2 |
| **IR-E4** | Dashboard hardening (auth, CORS, lifespan) | R-A-V1-2, R-B-V1-5, R-B-L-4 | S3 |
| **IR-E5** | Wave D correctness (devtools, DORA, HTTP) | R-B-V1-1…4, R-B-V1.1-2…4, R-B-L-5 | S4 |
| **IR-E6** | Publish layer consolidation | R-B-V1-3, R-A-L-5, R-B-XT-3 (partial) | S5 |
| **IR-E7** | Runtime bridge performance & K8s correlation | R-B-V1.1-5, R-B-L-1 | S6 |
| **IR-E8** | Package hygiene & import boundaries | R-B-V1-7, R-A-V1.1-1/2, R-B-V1.1-7, R-B-XT-2, R-A-V1-4 | S7 |
| **IR-E9** | IDE & MCP production readiness | R-B-V1.1-1, R-B-V1.1-6, R-B-XT-1 | S8 |
| **IR-E10** | Test completeness & scaffold honesty | R-A-V1.1-3/4, R-B-L-2/3, R-B-XT-3 | S9 |
| **IR-E11** | Dependency & packaging cleanup | R-A-L-1…4 | S10 |
| **IR-E12** | 100% sign-off & PQP-6 re-qualification | All | S10 |

---

## Dependency graph

```mermaid
flowchart TB
    S0[S0 Verify prior fixes]
    S1[S1 CI gate]
    S2[S2 Orchestrator hub]
    S3[S3 Dashboard hardening]
    S4[S4 Wave D correctness]
    S5[S5 Publish consolidation]
    S6[S6 Runtime performance]
    S7[S7 Package hygiene]
    S8[S8 IDE MCP]
    S9[S9 Test completeness]
    S10[S10 Packaging + sign-off]

    S0 --> S1
    S1 --> S2
    S1 --> S4
    S2 --> S3
    S2 --> S6
    S2 --> S8
    S4 --> S5
    S3 --> S10
    S5 --> S10
    S6 --> S10
    S7 --> S10
    S8 --> S10
    S9 --> S10
```

---

## Pre-sprint entry gates

| Gate | Required | Blocks |
|---|---|---|
| Both reviews acknowledged | Finding matrix above | All |
| Frozen gen policy understood | No Gen1–3 changes except approved bugs | S2+ |
| `make check` passes on main | Baseline green | S1 |
| `.env` / API keys for PQP-6 re-run | Optional until S10 | S10 |

---

## Sprint S0 (Weeks 1–2) — Verify prior fixes + baseline lock

**Epic:** IR-E0  
**Goal:** Confirm already-fixed RC1s stay fixed; add regression tests so they cannot regress.

| Task | Files | Finding IDs |
|---|---|---|
| Add GitLab `publish_pipeline_status` test asserting `/statuses/{sha}` URL | `tests/unit/workflow/test_workflow_publishers.py` | R-B-RC1-1 |
| Add MCP catalog test: `venruk_policy_evaluate` in `mcp_tool_catalog()` AND routable | `tests/unit/integrations/test_mcp_server.py` (new) | R-B-RC1-2 |
| Confirm `runtime_bridge.py` flat stub absent; grep for stale imports | repo-wide grep | R-B-V1-8 |
| Snapshot current `make check` output + test count as baseline | `docs/platform_qualification/PQP-6/remediation/S0_BASELINE.md` | — |

**Do NOT touch:** frozen gens, orchestrator logic (yet).

**Exit criteria:**
- [ ] GitLab publish test passes (URL contains `/statuses/`, not `/approvals`)
- [ ] MCP policy tool discoverable via catalog + invokable
- [ ] No imports of deleted `runtime_bridge.py`
- [ ] Baseline doc committed

---

## Sprint S1 (Weeks 3–4) — CI/CD enforcement gate

**Epic:** IR-E1  
**Goal:** Every PR runs the same gate developers run locally.

| Task | Files | Finding IDs |
|---|---|---|
| Add `.github/workflows/ci.yml` with: checkout → Python 3.12 → `pip install -e ".[dev]"` → `make check` | `.github/workflows/ci.yml` (new) | R-A-RC1-3, R-B-V1-6 |
| Keep existing `venruk-intelligence.yml` dogfood workflow (do not remove) | `.github/workflows/venruk-intelligence.yml` | — |
| Add CI badge / doc note in PQP-6 README | `docs/platform_qualification/PQP-6/scripts/README.md` | — |
| Optional: split CI into lint job + test job for faster feedback | `.github/workflows/ci.yml` | — |

**Exit criteria:**
- [ ] PR to main triggers `make check` (lint + format-check + typecheck + full pytest)
- [ ] Intentionally broken test fails CI (smoke validation once)
- [ ] Finding IDs R-A-RC1-3, R-B-V1-6 → ✅ Done

---

## Sprint S2 (Weeks 5–6) — Orchestrator as single composition hub

**Epic:** IR-E2, IR-E3  
**Goal:** One execution path for scan → P5 pipeline → Gen1 → Gen2 → Gen3 → workspace. Fix plugin dev/prod drift.

### S2-A — Orchestrator routing (RC1)

| Task | Files | Finding IDs |
|---|---|---|
| Change `create_workspace()` default to orchestrator: `IntelligenceRuntimeOrchestrator.run()` → `create_workspace_from_run()` | `workspace/api.py`, `workspace/builder.py` | R-A-RC1-1, R-A-V1-3 |
| Deprecate `WorkspaceBuilder.from_pipeline()` — log warning; internally delegate to orchestrator OR mark `@deprecated` in docstring and restrict to test-only | `workspace/builder.py` | R-A-RC1-1 |
| Update dashboard to use orchestrator path (via `create_workspace` change) | `dashboard/server.py` (no direct change if api.py fixed) | R-A-RC1-1 |
| Update all e2e/benchmark tests: prefer `create_workspace_from_run(orchestrator.run())` or new helper | `tests/integration/phase5/*`, `tests/benchmarks/phase5/*`, `tests/unit/search/*` | R-B-XT-4 |
| Add characterization test: workspace from orchestrator includes Gen1 platform result fields | `tests/integration/test_orchestrator_workspace_parity.py` (new) | R-A-RC1-1 |

### S2-B — Copilot context adapter (V1)

| Task | Files | Finding IDs |
|---|---|---|
| Create `CopilotContextAdapter` (or `IntelligenceContextAdapter`): store load + optional Gen1 analyze + optional fabric | `src/venruk/copilot/context_adapter.py` (new) | R-A-V1-1 |
| Refactor 6 integration files to use adapter | `copilot/integrations/{github,gitlab,cli,dashboard,ide,api}.py` | R-A-V1-1 |
| Refactor `api/server.py`, `mcp_server.py`, `cli/commands/copilot.py` if duplicated | same pattern | R-A-V1-1 |

### S2-C — Plugin loader parity (RC1)

| Task | Files | Finding IDs |
|---|---|---|
| Align `load_builtin_plugins()` list with `pyproject.toml` entry points (11 scanners) | `plugins/loader.py` | R-A-RC1-2 |
| Use `config_audit` not `configuration`; add docker, kubernetes, terraform | `plugins/loader.py` | R-A-RC1-2 |
| Add test: entry point names == builtin fallback names | `tests/unit/plugins/test_loader_parity.py` (new) | R-A-RC1-2 |

**Do NOT touch:** frozen Gen1–3 internals.

**Exit criteria:**
- [ ] Dashboard workspace includes Gen1 analysis (assert in integration test)
- [ ] Zero direct `from_pipeline()` in production code paths (grep clean)
- [ ] Copilot integrations: single adapter module, 6 files ≤ 20 lines each
- [ ] Plugin parity test green in dev-from-source mode
- [ ] All existing Phase 5 e2e tests still pass (update fixtures, not delete)
- [ ] Finding IDs R-A-RC1-1, R-A-RC1-2, R-A-V1-1, R-A-V1-3, R-B-XT-4 → ✅ Done

---

## Sprint S3 (Weeks 7–8) — Dashboard hardening

**Epic:** IR-E4  
**Goal:** Enterprise HTTP surface matches trust layer implementation.

| Task | Files | Finding IDs |
|---|---|---|
| Add FastAPI middleware: JWT validation via `trust/jwt_auth.py`, `bind_identity` → request state | `dashboard/server.py`, `trust/jwt_auth.py` | R-A-V1-2 |
| Protect `/api/*` routes; allow health/static without auth (configurable) | `dashboard/server.py` | R-A-V1-2 |
| Add RBAC denial tests (401/403) | `tests/unit/dashboard/test_dashboard_rbac.py` (new) | R-A-V1-2 |
| Migrate `@app.on_event("startup")` → `lifespan` context manager | `dashboard/server.py` | R-B-V1-5 |
| CORS: `VENRUK_CORS_ORIGINS` env (comma-separated), default localhost | `dashboard/server.py`, `.env.example` | R-B-L-4 |
| Document dashboard auth in enterprise docs | `docs/enterprise/` or `.env.example` | — |

**Exit criteria:**
- [ ] Unauthenticated `/api/workspace` returns 401 when `VENRUK_SECRET_KEY` set
- [ ] No `DeprecationWarning` on dashboard startup in tests
- [ ] CORS accepts configured production origin
- [ ] Finding IDs R-A-V1-2, R-B-V1-5, R-B-L-4 → ✅ Done

---

## Sprint S4 (Weeks 9–10) — Wave D correctness (devtools, DORA, HTTP client)

**Epic:** IR-E5  
**Goal:** Fix functional bugs in analytics, devtools, SBOM, Sourcegraph, HTTP layer.

| Task | Files | Finding IDs |
|---|---|---|
| `_find_finding()`: exact match first; title fuzzy only if zero exact matches | `devtools/api.py` | R-B-V1-2 |
| Add tests: short ID `"a"`, `"001"` must not false-positive | `tests/unit/devtools/test_find_finding.py` (new) | R-B-V1-2, R-B-XT-3 |
| DORA: rename schema to `dora.proxy.v1`; add `"note": "proxy estimates from scan cadence"` | `analytics/dora.py` | R-B-V1-1 |
| DORA: log/surface `load_scan` failures; don't silent `pass` | `analytics/dora.py` | R-B-V1.1-4 |
| `HttpPublisherClient`: document sync/blocking OR add `AsyncHttpPublisherClient` for async routes | `integrations/http_client.py` | R-B-V1-4 |
| Rate limiter: registry-level shared client per publisher type | `workflow/publish/registry.py`, `integrations/http_client.py` | R-B-V1-3 |
| Sourcegraph: fix `result_count` to `len(results)` | `integrations/sourcegraph/connector.py` | R-B-V1.1-2 |
| SBOM license: SPDX equality / `license-expression` parsing, not substring `in` | `sbom/license_policy.py` | R-B-V1.1-3 |
| SBOM tests: LGPL-3.0 ≠ GPL-3.0 deny | `tests/unit/sbom/test_license_policy.py` (new/extend) | R-B-V1.1-3 |
| Devtools confidence: derive per operation (explain=high, impact=medium, reachability=source-derived) | `devtools/api.py` | R-B-L-5 |

**Exit criteria:**
- [ ] All new unit tests pass
- [ ] DORA export JSON includes proxy disclaimer
- [ ] Rate limit enforced across 10 sequential registry publishes (test with mock clock)
- [ ] Finding IDs R-B-V1-1…4, R-B-V1.1-2…4, R-B-L-5 → ✅ Done

---

## Sprint S5 (Weeks 11–12) — Publish layer consolidation

**Epic:** IR-E6  
**Goal:** One coherent publish story; no duplicate GitHub paths with divergent behavior.

| Task | Files | Finding IDs |
|---|---|---|
| Document publish architecture: workflow registry = canonical Review publish; copilot = PR comment only | `docs/architecture/03-integration/phase5/PUBLISH_ARCHITECTURE.md` (new) | R-A-L-5 |
| Extract shared `GitHubAuthClient` or reuse workflow HTTP client in copilot GitHub integration | `workflow/publish/github.py`, `copilot/integrations/github.py` | R-A-L-5 |
| Ensure copilot GitHub path does NOT duplicate Checks API (comments only) | `copilot/integrations/github.py` | R-A-L-5 |
| GitLab publish regression test (from S0) extended with mock HTTP assert body | `tests/unit/workflow/test_workflow_publishers.py` | R-B-XT-3 |
| Publisher burst test: 20 publishes respect min interval | `tests/unit/workflow/test_publish_rate_limit.py` (new) | R-B-V1-3 |

**Exit criteria:**
- [ ] Publish architecture doc reviewed
- [ ] Shared auth/HTTP module; no duplicate token handling logic
- [ ] Finding IDs R-A-L-5, R-B-V1-3 (confirm), R-B-XT-3 (partial) → ✅ Done

---

## Sprint S6 (Weeks 13–14) — Runtime bridge performance & K8s correlation

**Epic:** IR-E7  
**Goal:** Runtime events don't rebuild workspace N times; K8s data contributes to correlation.

| Task | Files | Finding IDs |
|---|---|---|
| Add workspace cache to `RuntimeIntegrationBridge` (TTL keyed by project_root, e.g. 60s) | `integrations/runtime/bridge.py` | R-B-L-1 |
| Invalidate cache on new scan webhook / explicit `notify_workspace_created` | `integrations/runtime/bridge.py`, `workspace/runtime.py` | R-B-L-1 |
| K8s enricher: extract workload names, container images, namespace into correlation needles | `integrations/runtime/kubernetes.py`, `governance/runtime_hooks.py` | R-B-V1.1-5 |
| Test: K8s payload with deployment name matches finding with same service name | `tests/unit/integrations/test_runtime_k8s_correlation.py` (new) | R-B-V1.1-5 |
| Test: 10 runtime events → ≤2 workspace builds (with cache) | `tests/unit/integrations/test_runtime_cache.py` (new) | R-B-L-1 |

**Exit criteria:**
- [ ] Runtime correlation test passes with K8s workload name
- [ ] Cache reduces workspace builds (assert call count)
- [ ] Finding IDs R-B-V1.1-5, R-B-L-1 → ✅ Done

---

## Sprint S7 (Weeks 15–16) — Package hygiene & import boundaries

**Epic:** IR-E8  
**Goal:** Clean namespace; mechanical layer enforcement.

| Task | Files | Finding IDs |
|---|---|---|
| Delete `src/venruk/fix/` (templates move to `fixes/templates/` if needed) | `fix/`, `fixes/` | R-B-V1-7, R-A-V1.1-1 |
| Clarify `policy/` vs `governance/`: deprecate `policy/engine.py` OR re-export from governance with shim | `policy/`, `governance/` | R-A-V1.1-2 |
| Remove or wire `build_trends_dashboard` — use in API or delete | `workspace/analytics.py` | R-B-V1.1-7 |
| Rename or alias: `ExternalApiClient` for Sourcegraph (wraps httpx, not publish client) | `integrations/sourcegraph/connector.py`, `integrations/http_client.py` | R-B-XT-2 |
| Add `import-linter` contracts: platform ← gens ← composition | `pyproject.toml`, `.importlinter` (new) | R-A-V1-4 |
| CI step: `lint-imports` or `import-linter` | `.github/workflows/ci.yml` | R-A-V1-4 |

**Exit criteria:**
- [ ] No `venruk.fix` imports anywhere
- [ ] import-linter passes on CI
- [ ] Sourcegraph uses semantically named client
- [ ] Finding IDs R-B-V1-7, R-A-V1.1-1/2, R-B-V1.1-7, R-B-XT-2, R-A-V1-4 → ✅ Done

---

## Sprint S8 (Weeks 17–18) — IDE & MCP production readiness

**Epic:** IR-E9  
**Goal:** IDE extensions and MCP spec compliance.

| Task | Files | Finding IDs |
|---|---|---|
| VS Code: replace `spawnSync` with async `spawn` + promise; or HTTP client to dashboard `/api/*` | `packages/venruk-vscode/src/extension.ts` | R-B-V1.1-1 |
| VS Code: use `venruk` CLI subprocess as fallback when dashboard not running | `packages/venruk-vscode/` | R-B-V1.1-1 |
| VS Code: surface stderr on Python failures | `packages/venruk-vscode/src/extension.ts` | R-B-V1.1-1 |
| MCP `initialize` response: add required `capabilities` field per spec | `integrations/mcp_server.py` | R-B-XT-1 |
| Verify/fix JetBrains status in capability inventory (`scaffold` not `active`) | `platform/capability_inventory.py` | R-B-V1.1-6 |
| Audit all capability inventory entries: status matches reality | `platform/capability_inventory.py`, tests | R-B-V1.1-6 |

**Exit criteria:**
- [ ] VS Code explain command non-blocking (<100ms to return promise)
- [ ] MCP initialize validates against spec checklist
- [ ] Capability inventory audit test: no `active` without source/build artifact
- [ ] Finding IDs R-B-V1.1-1, R-B-V1.1-6, R-B-XT-1 → ✅ Done

---

## Sprint S9 (Weeks 19–20) — Test completeness & scaffold honesty

**Epic:** IR-E10  
**Goal:** Every module either tested or explicitly marked experimental.

| Task | Files | Finding IDs |
|---|---|---|
| Fix tautology in `test_capability_inventory_no_ids` — assert naming convention properly | `tests/unit/enterprise/test_waved_modules.py` | R-B-L-3 |
| Publish registry: pytest fixture resets `_global_publish` singleton | `tests/unit/workflow/conftest.py` or `workflow/publish/registry.py` | R-B-L-2 |
| Gen1 reserved APIs: add `@deprecated` warnings or move to `_reserved` submodule doc | `intelligence/query/engine.py` (doc + maybe wrapper — **Architect approval**) | R-A-V1.1-3 |
| Scaffold packages: add minimal smoke tests OR `@experimental` marker in `__init__.py` | `autonomous/`, `saas/`, `fleet/`, `analytics/`, `compliance/`, `ecosystem/` | R-A-V1.1-4 |
| Negative-path: RuntimeCorrelator empty workspace | `tests/unit/integrations/test_runtime_correlator.py` (new) | R-B-XT-3 |
| Negative-path: MCP tool with bad args | `tests/unit/integrations/test_mcp_server.py` | R-B-XT-3 |
| Orchestrator vs workspace parity regression suite | `tests/integration/test_orchestrator_workspace_parity.py` | R-B-XT-4 |

**Do NOT touch:** frozen gen logic — documentation/deprecation only unless Architect approves.

**Exit criteria:**
- [ ] Every package under `src/venruk/` has ≥1 test OR `__experimental__ = True` in `__init__.py`
- [ ] Vacuous test replaced with real assertion
- [ ] Finding IDs R-A-V1.1-3/4, R-B-L-2/3, R-B-XT-3/4 → ✅ Done

---

## Sprint S10 (Weeks 21–22) — Dependency cleanup & 100% sign-off

**Epic:** IR-E11, IR-E12  
**Goal:** Packaging hygiene + final qualification.

| Task | Files | Finding IDs |
|---|---|---|
| Move web stack to optional extra: `fastapi`, `uvicorn`, `sqlalchemy`, `alembic`, `psycopg2-binary` → `[dashboard]` extra | `pyproject.toml` | R-A-L-1 |
| Unify OpenAI version constraint (single `openai>=2.43.0`) | `pyproject.toml` | R-A-L-4 |
| Enable `cyclonedx-bom` optional extra; document in SBOM CLI | `pyproject.toml`, `sbom/` | R-A-L-2 |
| Dual frontend decision: document canonical path (`web/` = source, `frontend/` = built static) OR consolidate | `dashboard/`, `docs/architecture/` | R-A-L-3 |
| Run full PQP-6: `run_pqp6.py run --version v4 --prepare-first` | PQP-6 scripts | IR-E12 |
| Run `pqp_runner.py pqp1…pqp10` | platform qualification | IR-E12 |
| Produce `PQP6_IMPLEMENTATION_REMEDIATION_COMPLETION_REPORT.md` | docs | IR-E12 |
| Update `PQP6_FINAL_GAP_SPRINT_PLAN.md` — all gaps closed | PQP-6 | IR-E12 |

**Exit criteria:**
- [ ] `pip install .` (minimal) does not pull FastAPI/SQLAlchemy
- [ ] `pip install ".[all]"` still works for full dev
- [ ] PQP-6 implementation score target ≥ **90/100**
- [ ] All 38 finding IDs in matrix → ✅ Done
- [ ] `make check` green; CI green; no RC1/V1 open

---

## Sprint summary table

| Sprint | Weeks | Epics | Primary risk | Findings closed |
|---|---:|---|---|---:|
| S0 | 1–2 | IR-E0 | None — verify only | 3 |
| S1 | 3–4 | IR-E1 | CI flakiness | 2 |
| S2 | 5–6 | IR-E2, E3 | E2e breakage from orchestrator change | 5 |
| S3 | 7–8 | IR-E4 | Auth breaks dashboard dev UX | 3 |
| S4 | 9–10 | IR-E5 | HTTP async migration scope creep | 8 |
| S5 | 11–12 | IR-E6 | Publish regression | 2 |
| S6 | 13–14 | IR-E7 | Cache stale data | 2 |
| S7 | 15–16 | IR-E8 | import-linter false positives | 5 |
| S8 | 17–18 | IR-E9 | VS Code rewrite scope | 3 |
| S9 | 19–20 | IR-E10 | Frozen gen touch approval | 4 |
| S10 | 21–22 | IR-E11, E12 | Packaging breaks install | 4 + sign-off |

---

## Non-breaking implementation rules (all sprints)

1. **Characterization before refactor** — snapshot behavior with tests before changing `create_workspace`, publish, or MCP paths.
2. **Additive first** — new adapter modules before deleting old paths; deprecate → migrate → remove over 2 sprints max.
3. **Frozen gens** — no edits under `intelligence/`, `fabric/`, `learning/` except S9 doc/deprecation with Architect sign-off.
4. **Feature flags** — `VENRUK_USE_ORCHESTRATOR_WORKSPACE=1` during S2 migration if needed; remove in S2 exit.
5. **Rollback** — each sprint is one PR; revertable without cross-sprint dependency (except S2→S3 ordering).
6. **No score inflation** — PQP-6 re-run only in S10 after all findings closed.

---

## Parallel execution option (10 → 6 weeks)

If 3+ engineers available:

| Track | Sprints | Owner focus |
|---|---|---|
| **Platform** | S2, S3, S7 | Orchestrator, dashboard, import-linter |
| **Wave D** | S4, S5, S6 | Devtools, publish, runtime |
| **Surface** | S8, S9 | IDE, MCP, tests |
| **Infra** | S0, S1, S10 | CI, packaging, sign-off |

Tracks merge at S10 sign-off.

---

## Final sign-off checklist (100% complete)

- [ ] All 38 finding IDs marked ✅ Done in matrix above
- [ ] `make check` passes (lint + format + typecheck + full pytest)
- [ ] CI runs `make check` on every PR
- [ ] Dashboard uses orchestrator path; Gen1/Gen2/Gen3 present in workspace
- [ ] Copilot integrations use single adapter
- [ ] Plugin dev mode = production entry points
- [ ] JWT/RBAC enforced on dashboard API
- [ ] DORA labelled as proxy; `_find_finding` exact-first
- [ ] Publish rate limit shared; GitLab endpoint tested
- [ ] MCP catalog complete + initialize spec-compliant
- [ ] VS Code non-blocking; capability inventory honest
- [ ] import-linter enforced
- [ ] `venruk.fix` deleted; policy/governance clarified
- [ ] Scaffolds tested or marked experimental
- [ ] PQP-6 re-run score ≥ 90/100
- [ ] Remediation completion report published

---

## References

- [PHASE5_SPRINT_PLAN.md](../../architecture/03-integration/PHASE5_SPRINT_PLAN.md) — format template
- [GEN1_3_WIRING_SPRINT_PLAN.md](../../architecture/03-integration/GEN1_3_WIRING_SPRINT_PLAN.md) — boundary rules
- [PHASE5_ARCH_BLUEPRINT.md](../../architecture/03-integration/phase5/PHASE5_ARCH_BLUEPRINT.md) — frozen scope
- PQP-6 dual implementation reviews (2026-06-27)

**Target score after remediation:** 90–95 / 100 (implementation dimension)
