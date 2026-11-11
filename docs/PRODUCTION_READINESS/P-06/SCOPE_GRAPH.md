# P-06 Scope Graph — read this first

**Sprint:** Backend Production Hardening  
**Updated:** 2026-07-21  
**Rule:** Implement only nodes marked `required` or `gap`. Skip `done` unless fixing. **No new product capabilities** — depth only ([02_BACKEND_PROGRAM.md](../02_BACKEND_PROGRAM.md)).

**Master plan:** [§ P-06](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-06--backend-production-hardening)  
**Intel schema:** [INTEL_B2_SCHEMA_SPEC.md](../INTEL_B2_SCHEMA_SPEC.md)  
**Mock registry (face):** [FRONTEND/MOCK_REGISTRY_MAP.md](../FRONTEND/MOCK_REGISTRY_MAP.md) — M012, M022, M036

---

## Exists today (do not re-read)

| Node | Path | State |
|------|------|-------|
| REST + BFF APIs | `api/server.py`, `dashboard/server.py`, `v1_routes.py` | Implemented — inconsistent error contracts |
| Postgres store | `store/_postgres.py` | Works; indexes **stub** (`NotImplementedError`) |
| Billing adapter | `platform/billing.py` | JSONL; Stripe deferred |
| CI policy | `governance/ci_policy.py` | Not domain-scoped (G-03) |
| Tier gate | `platform/tier_gate.py` | Partial; live billing → P-06 |
| Entitlements manifest | `web/src/lib/entitlements_manifest.json` | UI gates; kernel enforcement incomplete |
| OIDC stub | `sso_routes.py`, login/callback | Staging redirect; production JWKS → P-08 |
| Workers | `cli/commands/worker.py`, `job_orchestrator.py` | Tested; DLQ/backpressure TBD |
| Query engine | `intelligence/query/engine.py` | Stub methods |
| HTTP middleware | `platform/http_middleware.py` | Partial correlation / errors |
| OpenAPI | `docs/api/openapi_v1.json` | Incomplete vs live BFF |
| Nightly CI | `venruk-check-full-nightly.yml` | Tests green; **~4,541 Ruff** fail (B-04) |
| Face E2E | `web/e2e/`, `make face-e2e` | **21–22/22 pass** (`4a6b623`; one warm-up flake documented) |
| P-05 carry-over | `BlueprintEngine` export gap | ✅ fixed Wave 0 (`product/knowledge/__init__.py`) |

---

## P-06 Wave 0 — Sprint kickoff *(2–3 days)*

| ID | Deliverable | Path / notes | Closes |
|----|-------------|--------------|--------|
| W0-01 | Commit E2E harness + segment loading guard | `e2e/fixtures.ts`, `WorkspaceShell.tsx`, `playwright.config.ts` | P-05 integration debt |
| W0-02 | `BlueprintEngine` package export | `product/knowledge/__init__.py` | k2 unit tests |
| W0-03 | Baseline `check-full` + Ruff count | `make check-full`, tech debt dashboard | B-04 measurement |
| W0-04 | Live status → P-06 in progress | `01_LIVE_EXECUTION_STATUS.md` | Program tracker |

---

## P-06 Wave 1 — Persistence + CI truth *(G-07, G-09)*

| ID | Deliverable | Path / notes | Depends | Gap |
|----|-------------|--------------|---------|-----|
| H-01 | Postgres indexes implemented | `store/_postgres_indexes.py` — findings, scans, workspace, deployment | — | G-07 |
| H-02 | Index + RLS regression tests | `tests/unit/store/test_postgres_rls.py`, new index tests | H-01 | — |
| H-03 | Gate-path Ruff burn-down | `scripts/ci/test-gate-paths.txt` scope only | — | G-09, B-04 |
| H-04 | Full `pytest tests/` stable at sprint mid | — | P-00 | — |

**Wave 1 exit gate:** Zero `NotImplementedError` in `_postgres_indexes.py`; gate-path lint green.

---

## P-06 Wave 2 — Governance + settings UI *(G-03, G-19)*

| ID | Deliverable | Path / notes | Depends | Mock |
|----|-------------|--------------|---------|------|
| H-05 | Domain-scoped policy engine | `governance/ci_policy.py` + evaluate API | — | — |
| H-06 | Suppressions BFF CRUD | `/v1/api/governance/suppressions` | H-05 | M036 |
| H-07 | Policy rules editor | `/settings/policies` static route + panel | H-05 | M022 |
| H-08 | Suppression manager UI | `/settings/suppressions` | H-06 | M036 |

**Wave 2 exit gate:** Policy evaluate org/repo isolation tests; suppressions API + UI smoke.

---

## P-06 Wave 3 — Billing + entitlements *(G-05, G-06 start)*

| ID | Deliverable | Path / notes | Depends |
|----|-------------|--------------|---------|
| H-09 | Stripe sync path | `platform/billing.py` when `STRIPE_SECRET_KEY` set | — |
| H-10 | Entitlement middleware on metered jobs | `tier_gate.py`, BFF middleware | H-09 |
| H-11 | Copilot kernel tier gate | `copilot/kernel.py` — `venruk_ai` / `ai_ask_monthly` | H-10 |
| H-12 | Enforcement matrix + unit tests | `platform/entitlements.py` docstring + tests | H-10, H-11 |

**Note:** Full OIDC/JWKS production and MCP/GitHub App gates → **P-08**. No unenforced tiers at GA.

---

## P-06 Wave 4 — API standards + platform ops *(M012)*

| ID | Deliverable | Path / notes | Depends | Mock |
|----|-------------|--------------|---------|------|
| H-13 | RFC 9457 errors + correlation ID | `http_middleware.py`, BFF routes | — | — |
| H-14 | OpenAPI sync | `docs/api/openapi_v1.json` | H-13 | — |
| H-15 | Per-tenant rate limiting | gateway middleware | H-13 | — |
| H-16 | Query engine stub completion | `intelligence/query/engine.py` | — | — |
| H-17 | Worker retry / DLQ visibility | `worker.py`, `job_orchestrator.py` | — | — |
| H-18 | Platform ops face mode | `/engineering?mode=platform` widgets | — | M012 |

**Stretch:** PR Sandbox MVP (PR-03) → P-06 tail or P-08 if Wave 4 slips.

---

## P-06 Wave 5 — INTEL Bucket 2 *(parallel; approved 2026-07-21)*

| ID | Deliverable | Modules | Spec |
|----|-------------|---------|------|
| INTEL-B2-1 | Attribution envelope on audit + execution events | `trust/audit.py`, `product/execution/session.py`, `fixes/autonomous.py` | [§ B2-1](../INTEL_B2_SCHEMA_SPEC.md) |
| INTEL-B2-2 | Outcome `learning_metadata` extensions | `product/learning/models.py`, `store.py` | [§ B2-2](../INTEL_B2_SCHEMA_SPEC.md) |
| INTEL-B2-8 | `intent_id` + `external_ref` on knowledge/outcomes | `knowledge_objects.py`, `learning/models.py` | [§ B2-8](../INTEL_B2_SCHEMA_SPEC.md) |

**Wave 5 rule:** Optional fields only — old records must still load.

---

## Explicitly out of scope (P-07+)

| Item | Sprint |
|------|--------|
| Helm / K8s production deploy | P-07 |
| Full OIDC/JWKS + SSO admin | P-08 |
| MCP + GitHub App tier gates (complete) | P-08 |
| Settings admin (RBAC, audit viewer, billing UI) | P-08 |
| SAML | post-GA |
| pgvector / full memory (ADR-025) | post-GA |
| G-25 phase 2 (DG-03, DG-08–DG-11) | post-GA / P-09 |
| Wave 0 theme T-03–T-05 | P-09 |
| Full-repo Ruff (beyond gate paths) | P-08 tail |

---

## Gap closure map

| Gap | P-06 node |
|-----|-----------|
| **G-03** Domain policy | H-05 |
| **G-05** Billing | H-09, H-10 |
| **G-06** OIDC prod | start H-10; finish P-08 |
| **G-07** Postgres indexes | H-01 |
| **G-09** Tech debt / lint | H-03 |
| **G-19** Suppressions + policy UI | H-06…H-08 |
| **B-04** Ruff | H-03 (gate-path); full repo → P-08 |

---

## Dependency order

```
W0 (E2E + export + baseline)
    └─► H-01 Postgres indexes
         └─► H-02 index tests
              ├─► H-05 domain policy ──► H-06…H-08 governance UI
              ├─► H-09 billing ──► H-10…H-12 entitlements
              └─► H-13 API standards ──► H-14…H-17 ops depth
                   └─► H-18 M012 platform ops

INTEL-B2-1/2/8 — parallel after H-01 (schema touches store/audit/learning)
```

---

## Verification (sprint exit)

```bash
make check-full
make check && make test-gate
uv run pytest tests/ -q
uv run pytest tests/unit/store/ tests/unit/platform/ tests/unit/trust/ \
  tests/unit/product/learning/ tests/unit/product/execution/ -q
make face-e2e
uv run pytest tests/integration/devex/test_organization_knowledge_smoke.py -q
```

Per-wave: `make validate-pr-learning` when fixing CI/dogfood gates.

---

## Read order for agents

1. This file
2. [P-06/README.md](./README.md)
3. [P-06_START.md](./P-06_START.md)
4. Master plan § P-06 acceptance criteria
5. [INTEL_B2_SCHEMA_SPEC.md](../INTEL_B2_SCHEMA_SPEC.md) (B2-1, B2-2, B2-8 only)
6. [02_BACKEND_PROGRAM.md](../02_BACKEND_PROGRAM.md) — depth-not-features rule

---

END
