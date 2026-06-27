# PQP-6 Infrastructure Remediation Sprint Plan

**Status:** Planning document — consolidates both infrastructure reviews (2026-06-27)  
**Source reviews:**
- Review A — Distinguished Infrastructure Engineer audit (score **42/100**, REJECT enterprise / CONDITIONAL pilot)
- Review B — Full subsystem audit (score **29/100**, REJECT all deployment)

**Companion plans:**
- [PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md](./PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md)
- [PQP6_ARCHITECTURE_REMEDIATION_SPRINT_PLAN.md](./PQP6_ARCHITECTURE_REMEDIATION_SPRINT_PLAN.md)

**Goal:** Close **100%** of infrastructure findings; reach **≥ 75/100** production readiness for Team+ single-region deploy; **≥ 85/100** before enterprise multi-tenant GA.

**Duration:** 12 two-week sprints (24 weeks)  
**Team assumption:** 1 infra/SRE engineer + 2 backend engineers

**Process gate (every sprint):**
1. Load test or chaos check for sprint scope where applicable  
2. `make check` green  
3. Staging deploy smoke test (compose or minikube)  
4. No production claims until IS12 sign-off  

---

## Review comparison summary

| Dimension | Review A (42) | Review B (29) | Agreement |
|---|---:|---:|---|
| Verdict | REJECT enterprise; CONDITIONAL pilot | REJECT all deployment | **Same direction** |
| Dashboard auth | RC1 blocker | CR-3 BLOCKING | **Identical** |
| Postgres broken | RC1 (schema/env/RLS) | CR-1 connection bomb + MJ-2/MJ-3 | **B sharper on code paths** |
| Multi-replica + storage | RC1 explicit | Implied via scaling fail | **A explicit** |
| Filesystem concurrency | Not flagged | CR-2 BLOCKING (ABC violation) | **B unique — valid** |
| Docker/K8s/backup | Exists, rated 4–5/10 | CR-4 claims **zero** artifacts | **A correct — B stale** |
| Health/observability | API `/health` exists; no Prometheus | CR-5 claims zero health | **A correct — B stale on API** |
| Alembic migrations | Noted dual schema | LOW-6 claims zero scripts | **A correct — `0001` exists** |
| Connection leak detail | Mentioned per-op engine | CR-1 full analysis | **B much sharper** |
| `list_scans()` → `[]` | Mentioned incomplete | MJ-2 explicit breakage | **B sharper** |
| `has_scan()` full load | Not flagged | MJ-3 explicit | **B unique — valid** |
| Independent auditor table | No | 8/100 average | **B only** |

**Who did better:**
- **Review B** — connection bomb, filesystem lock ABC violation, `list_scans`/`has_scan` bugs, workload amplification math.
- **Review A** — accurate on **existing** Dockerfile/K8s/backup/health; multi-replica incoherence; env var wiring (`DATABASE_URL` vs `SUPABASE_DB_URL`).

**Staleness note:** Review B predates or missed Enterprise V1 remediation (`Dockerfile`, `docker-compose.yml`, `deploy/k8s/*`, `scripts/backup/*`, API `/health`). Treat CR-4 and parts of CR-5/LOW-6 as **verify + harden**, not greenfield create.

---

## Finding inventory — complete traceability

| ID | Source | Class | Finding | Sprint | Status |
|---:|---|---|---|---:|---|
| IF-CR-1 | B | RC1 | `PostgreSQLStore` creates new `create_engine()` per method — connection leak | IS1 | Open |
| IF-CR-2 | B | RC1 | `FilesystemStore` no concurrent-write lock (ABC violation) | IS2 | Open |
| IF-CR-3 | Both | RC1 | Dashboard API zero authentication | IS3 | Open |
| IF-CR-4 | A | RC1 | Multi-replica K8s + filesystem store = data fork | IS4 | Open |
| IF-CR-5 | Both | RC1 | Postgres path broken: dual schema, env mismatch, RLS no policies | IS5 | Open |
| IF-CR-6 | Both | RC1 | `StoreFactory.resolve()` cannot open Postgres backend | IS5 | Open |
| IF-CR-7 | Both | RC1 | SaaS control plane in-memory; OIDC stub | IS10 | Open |
| IF-MJ-1 | Both | V1 | No distributed cache; workspace rebuilt every request | IS7 | Open |
| IF-MJ-2 | B | V1 | `list_scans()` returns `[]` on Postgres → `latest_scan()` always None | IS1 | Open |
| IF-MJ-3 | B | V1 | `has_scan()` deserializes full JSONB payload | IS1 | Open |
| IF-MJ-4 | Both | V1 | Fleet registry flat JSON — not scalable to 1000 repos | IS11 | Open |
| IF-MJ-5 | B | V1 | Tenant isolation bypass via dashboard `project_root` param | IS3 | Open |
| IF-MJ-6 | B | V1 | Workspace build loads heavy artifacts per request (SG-4) | IS7 | Open |
| IF-V1-1 | Both | V1 | No migration automation in Docker/K8s startup | IS4 | Open |
| IF-V1-2 | Both | V1 | No deep health checks (DB/store/disk) | IS6 | Open |
| IF-V1-3 | Both | V1 | Sync blocking API on scan/copilot/workspace | IS8 | Open |
| IF-V1-4 | Both | V1 | No Prometheus `/metrics` or OpenTelemetry | IS6 | Open |
| IF-V1-5 | Both | V1 | Backup manual; restore swallows errors; no CronJob | IS9 | Open |
| IF-V1-6 | Both | V1 | Placeholder XOR encryption; secrets in K8s template | IS12 | Open |
| IF-V1-7 | Both | V1 | No API rate limiting / idempotency | IS8 | Open |
| IF-V1-8 | A | V1 | K8s gaps: Ingress, HPA, PDB, NetworkPolicy, dashboard deploy | IS4 | Open |
| IF-V1-9 | A | V1 | Dashboard container not in compose/K8s stack | IS4 | Open |
| IF-V1-10 | B | V1 | Runtime webhook ingest unauthenticated | IS3 | Open |
| IF-SG-1 | B | V1.1 | No `/ready`/`/live` split for K8s | IS6 | Open |
| IF-SG-2 | B | V1.1 | Fleet/index writes unprotected (beyond FS store) | IS2 | Open |
| IF-SG-3 | B | V1.1 | No L1/L2 cache on `load_scan` — triple deserialize | IS7 | Open |
| IF-SG-4 | B | V1.1 | `_ensure_schema` not Alembic-managed; no `created_at` index | IS5 | Open |
| IF-SG-5 | B | V1.1 | Plugin `import_module` without signature/trust | IS12 | Open |
| IF-SG-6 | B | V1.1 | Atomic write not chaos-tested | IS9 | Open |
| IF-L-1 | Both | Low | HS256 only; no JWKS/OIDC for enterprise SSO | IS10 | Open |
| IF-L-2 | A | Low | No container image scanning in CI | IS12 | Open |
| IF-L-3 | Both | Low | CORS localhost-only on dashboard | IS3 | Open |
| IF-L-4 | B | Low | No query pagination on findings/DORA API | IS8 | Open |
| IF-L-5 | A | Low | Docker runs as root; no multi-stage build | IS4 | Open |
| IF-L-6 | B | Low | SBOM output no retention/size limit | IS12 | Open |
| IF-L-7 | A | Low | No graceful shutdown / preStop hooks | IS4 | Open |
| IF-L-8 | B | Low | No pool metrics exposed | IS6 | Open |
| IF-L-9 | A | Low | Large repo limits not enforced at runtime | IS11 | Open |
| IF-X-1 | B | Stale | CR-4 "zero Dockerfile/K8s" — **artifacts exist** | IS0 | Verify |
| IF-X-2 | B | Stale | CR-5 "zero /health" — **API has /health** | IS0 | Verify |
| IF-X-3 | B | Stale | Backup/DR 0/100 — **scripts exist** | IS0 | Verify |

**Totals:** 42 tracked items (39 open fixes + 3 verify stale claims)

---

## Epic map

| Epic ID | Name | Closes | Sprints |
|---|---|---|---:|
| **IF-E0** | Baseline verify & stale-claim reconciliation | IF-X-1…3 | IS0 |
| **IF-E1** | PostgreSQL store emergency fixes | IF-CR-1, IF-MJ-2/3 | IS1 |
| **IF-E2** | Storage durability & locking | IF-CR-2, IF-SG-2 | IS2 |
| **IF-E3** | API authentication & tenant boundary | IF-CR-3, IF-MJ-5, IF-V1-10, IF-L-3 | IS3 |
| **IF-E4** | Deploy stack hardening | IF-CR-4, IF-V1-1/8/9, IF-L-5/7, IF-X-1 | IS4 |
| **IF-E5** | Postgres unified + RLS + factory | IF-CR-5/6, IF-SG-4 | IS5 |
| **IF-E6** | Observability & health | IF-V1-2/4, IF-SG-1, IF-L-8, IF-X-2 | IS6 |
| **IF-E7** | Caching & request amplification | IF-MJ-1/6, IF-SG-3 | IS7 |
| **IF-E8** | API scale path (async + rate limits) | IF-V1-3/7, IF-L-4 | IS8 |
| **IF-E9** | Backup/DR automation | IF-V1-5, IF-SG-6 | IS9 |
| **IF-E10** | Enterprise SaaS persistence | IF-CR-7, IF-L-1 | IS10 |
| **IF-E11** | Fleet scale (1000 repos) | IF-MJ-4, IF-L-9 | IS11 |
| **IF-E12** | Security hardening & sign-off | IF-V1-6, IF-SG-5, IF-L-2/6 | IS12 |

---

## Dependency graph

```mermaid
flowchart TB
    IS0[IS0 Baseline verify]
    IS1[IS1 Postgres emergency]
    IS2[IS2 FS locking]
    IS3[IS3 Dashboard auth]
    IS4[IS4 Deploy harden]
    IS5[IS5 Postgres unified]
    IS6[IS6 Observability]
    IS7[IS7 Caching]
    IS8[IS8 API scale]
    IS9[IS9 Backup DR]
    IS10[IS10 SaaS persist]
    IS11[IS11 Fleet scale]
    IS12[IS12 Security sign-off]

    IS0 --> IS1
    IS0 --> IS4
    IS1 --> IS5
    IS2 --> IS5
    IS3 --> IS5
    IS4 --> IS6
    IS5 --> IS7
    IS5 --> IS10
    IS6 --> IS12
    IS7 --> IS8
    IS8 --> IS11
    IS9 --> IS12
    IS10 --> IS12
    IS11 --> IS12
```

**Critical path:** IS0 → IS1 → IS5 → IS3 → IS7 → IS12

---

## Sprint IS0 (Weeks 1–2) — Baseline verify & stale-claim reconciliation

**Epic:** IF-E0

| Task | Deliverable | Finding IDs |
|---|---|---|
| Document existing deploy artifacts (Dockerfile, compose, k8s, backup, API `/health`) | `INFRA_BASELINE.md` | IF-X-1, IF-X-2, IF-X-3 |
| Reconcile Review B CR-4/CR-5 against repo — mark superseded | Comparison addendum in baseline | IF-X-1, IF-X-2 |
| Load test baseline: 10 concurrent `/health` + 5 `latest_scan` on filesystem | Baseline metrics JSON | — |
| Connection count test on PostgresStore (prove CR-1) | Repro script + ticket | IF-CR-1 |

**Exit criteria:**
- [ ] Baseline doc committed; stale claims documented
- [ ] CR-1 reproduced with connection count evidence

---

## Sprint IS1 (Weeks 3–4) — PostgreSQL store emergency fixes

**Epic:** IF-E1 — **Highest priority code fix from Review B**

| Task | Files | Finding IDs |
|---|---|---|
| Single shared SQLAlchemy engine in `PostgreSQLStore.__init__` with pool config | `store/_postgres.py` | IF-CR-1 |
| `pool_size`, `max_overflow`, `pool_pre_ping`, `pool_recycle` from env | `store/_postgres.py` | IF-CR-1 |
| `dispose()` on store teardown / context manager | `store/_postgres.py` | IF-CR-1 |
| Implement `list_scans()` with `ORDER BY created_at DESC` | `store/_postgres.py` | IF-MJ-2 |
| Fix `has_scan()` → `SELECT 1` exists query | `store/_postgres.py` | IF-MJ-3 |
| Add index on `(tenant_id, created_at DESC)` | migration + `_ensure_schema` | IF-SG-4 |
| Tests: engine not recreated per call; latest_scan works on Postgres | `tests/unit/store/test_postgres_store.py` | IF-CR-1, IF-MJ-2 |

**Exit criteria:**
- [ ] 50 concurrent `latest_scan` calls ≤ N connections (configured pool max)
- [ ] Postgres backend returns non-empty `list_scans` after save
- [ ] IF-CR-1, IF-MJ-2, IF-MJ-3 → ✅ Done

---

## Sprint IS2 (Weeks 5–6) — Storage durability & locking

**Epic:** IF-E2

| Task | Files | Finding IDs |
|---|---|---|
| Add directory lock on `FilesystemStore.save_scan` (`portalocker` or `fcntl.flock`) | `store/_filesystem.py` | IF-CR-2 |
| Serialize index.json updates | `store/_filesystem.py` | IF-CR-2 |
| Fleet registry write lock | `fleet/persistence.py` | IF-SG-2 |
| Test: concurrent dual `save_scan` preserves both in index | `tests/unit/store/test_filesystem_concurrency.py` | IF-CR-2 |
| Document ABC concurrent-write contract in store tests | `store/_base.py` comment + test | IF-CR-2 |

**Exit criteria:**
- [ ] Concurrent save test passes (2 processes or threads)
- [ ] IF-CR-2, IF-SG-2 → ✅ Done

---

## Sprint IS3 (Weeks 7–8) — Dashboard authentication & tenant boundary

**Epic:** IF-E3 | **Cross-ref:** IR-E4 S3 (architecture trust gateway)

| Task | Files | Finding IDs |
|---|---|---|
| FastAPI auth dependency on all `/api/*` routes (JWT or API key) | `dashboard/server.py`, `trust/jwt_auth.py` | IF-CR-3 |
| Bind `IdentityContext` → `store.bind_identity()` on every read | dashboard routes | IF-MJ-5 |
| Reject cross-tenant `project_root` without permission | middleware | IF-MJ-5 |
| Authenticate runtime webhooks (HMAC secret per source) | `dashboard/server.py` | IF-V1-10 |
| `VENRUK_CORS_ORIGINS` env for production domains | `dashboard/server.py`, `.env.example` | IF-L-3 |
| RBAC denial tests 401/403 | `tests/unit/dashboard/test_dashboard_auth.py` | IF-CR-3 |

**Exit criteria:**
- [ ] Unauthenticated `/api/workspace` → 401
- [ ] Webhook without signature → 403
- [ ] IF-CR-3, IF-MJ-5, IF-V1-10, IF-L-3 → ✅ Done

---

## Sprint IS4 (Weeks 9–10) — Deploy stack hardening

**Epic:** IF-E4

| Task | Files | Finding IDs |
|---|---|---|
| Wire `DATABASE_URL` in compose + K8s (not just `SUPABASE_DB_URL`) | `docker-compose.yml`, `deploy/k8s/configmap.yaml` | IF-CR-5 |
| Entrypoint: `alembic upgrade head && uvicorn ...` | `Dockerfile`, `scripts/docker-entrypoint.sh` | IF-V1-1 |
| Add dashboard service to compose + K8s Deployment | `docker-compose.yml`, `deploy/k8s/dashboard.yaml` | IF-V1-9 |
| Fix K8s: `replicas: 1` until shared store OR add RWX PVC + doc | `deploy/k8s/deployment.yaml` | IF-CR-4 |
| Add Ingress + TLS stub; NetworkPolicy; PDB; HPA skeleton | `deploy/k8s/` | IF-V1-8 |
| Non-root user, multi-stage Docker build | `Dockerfile` | IF-L-5 |
| `preStop` graceful shutdown hook | `deploy/k8s/deployment.yaml` | IF-L-7 |
| Remove placeholder secrets from git; document ExternalSecrets | `deploy/k8s/secret.yaml` → example only | IF-V1-6 partial |

**Exit criteria:**
- [ ] `docker compose up` brings API + dashboard + postgres; migrations run
- [ ] minikube deploy smoke test passes
- [ ] IF-CR-4, IF-V1-1/8/9, IF-L-5/7, IF-X-1 → ✅ Done

---

## Sprint IS5 (Weeks 11–12) — Postgres unified schema + factory

**Epic:** IF-E5

| Task | Files | Finding IDs |
|---|---|---|
| Alembic migration: `venruk_scans` intelligence table (merge with dashboard schema plan) | `migrations/versions/0002_intelligence_store.py` | IF-CR-5, IF-SG-4 |
| RLS policies: `CREATE POLICY tenant_isolation ...` | migration SQL | IF-CR-5 |
| Remove ad hoc `_ensure_schema()` — use Alembic only | `store/_postgres.py` | IF-SG-4 |
| `StoreFactory.resolve()` support `postgresql` backend | `store/_factory.py` | IF-CR-6 |
| `VENRUK_STORE_BACKEND=postgresql` in compose/K8s for prod profile | config | IF-CR-5 |
| Cross-tenant denial integration test | `tests/unit/store/test_postgres_rls.py` | IF-CR-5 |

**Exit criteria:**
- [ ] Single migration path for all Postgres tables
- [ ] RLS policy test: tenant A cannot read tenant B row
- [ ] IF-CR-5, IF-CR-6, IF-SG-4 → ✅ Done

---

## Sprint IS6 (Weeks 13–14) — Observability & health

**Epic:** IF-E6

| Task | Files | Finding IDs |
|---|---|---|
| `/health/live` (process up) + `/health/ready` (DB + store) | `api/server.py`, `dashboard/server.py` | IF-V1-2, IF-SG-1 |
| Prometheus `/metrics` middleware (request duration, errors, pool stats) | `api/middleware/metrics.py` | IF-V1-4, IF-L-8 |
| OpenTelemetry tracing optional via env | `api/server.py` | IF-V1-4 |
| Request ID middleware | both servers | IF-V1-4 |
| Call `setup_logging()` in uvicorn entry | `Dockerfile` CMD wrapper | IF-V1-4 |
| K8s probes point to `/health/ready` | `deploy/k8s/deployment.yaml` | IF-SG-1 |

**Exit criteria:**
- [ ] Prometheus scrape returns `http_requests_total`
- [ ] Ready probe fails when Postgres down
- [ ] IF-V1-2, IF-V1-4, IF-SG-1, IF-L-8, IF-X-2 → ✅ Done

---

## Sprint IS7 (Weeks 15–16) — Caching & request amplification

**Epic:** IF-E7 | **Cross-ref:** IF-E1 AS1 execution service reduces rebuild frequency

| Task | Files | Finding IDs |
|---|---|---|
| Workspace TTL cache (Redis optional, in-memory fallback with TTL) | `workspace/cache.py` (new) | IF-MJ-1, IF-SG-3 |
| Scan artifact L1 cache on `load_scan` (LRU by scan_id) | `store/_filesystem.py` or wrapper | IF-SG-3 |
| Cache invalidation on new scan webhook/event | `workspace/cache.py` | IF-MJ-1 |
| ETag / `If-None-Match` on workspace export endpoint | dashboard | IF-MJ-6 |
| Load test: 5 concurrent dashboard users ≤ 1 workspace build per TTL window | benchmark report | IF-MJ-1 |

**Exit criteria:**
- [ ] 5 concurrent `/api/workspace` → ≤2 full builds (with 60s TTL)
- [ ] IF-MJ-1, IF-MJ-6, IF-SG-3 → ✅ Done

---

## Sprint IS8 (Weeks 17–18) — API scale path

**Epic:** IF-E8 | **Cross-ref:** IR-E2 job contracts (architecture)

| Task | Files | Finding IDs |
|---|---|---|
| Job queue stub for `/copilot/ask` and heavy scan triggers (202 + poll) | `app/job_orchestrator.py` + API routes | IF-V1-3 |
| Request timeouts on sync endpoints | `api/server.py` | IF-V1-3 |
| Rate limiting middleware (slowapi or gateway doc) | `api/server.py`, `dashboard/server.py` | IF-V1-7 |
| Idempotency-Key on scan trigger endpoints | API | IF-V1-7 |
| Pagination on findings/DORA list endpoints | dashboard, analytics | IF-L-4 |

**Exit criteria:**
- [ ] `/copilot/ask` returns 202 + job_id under load test config
- [ ] Rate limit triggers 429 after threshold
- [ ] IF-V1-3, IF-V1-7, IF-L-4 → ✅ Done

---

## Sprint IS9 (Weeks 19–20) — Backup & DR automation

**Epic:** IF-E9

| Task | Files | Finding IDs |
|---|---|---|
| K8s CronJob for `venruk-backup.sh` | `deploy/k8s/backup-cronjob.yaml` | IF-V1-5 |
| S3/GCS upload step in backup script (optional env) | `scripts/backup/venruk-backup.sh` | IF-V1-5 |
| Fix restore: remove `\|\| true`; verify restore integration test | `scripts/backup/venruk-restore.sh` | IF-V1-5 |
| Document RPO/RTO targets | `docs/operations/DR_RUNBOOK.md` | IF-V1-5 |
| Chaos test: kill during atomic write (SG-6) | `tests/integration/store/test_atomic_write_chaos.py` | IF-SG-6 |

**Exit criteria:**
- [ ] Restore test passes in CI (ephemeral Postgres + store)
- [ ] IF-V1-5, IF-SG-6 → ✅ Done

---

## Sprint IS10 (Weeks 21–22) — Enterprise SaaS persistence

**Epic:** IF-E10

| Task | Files | Finding IDs |
|---|---|---|
| Persist tenants + SSO sessions in Postgres tables | `saas/control_plane.py` + migration | IF-CR-7 |
| Real OIDC JWT verification (JWKS) | `saas/oidc.py` (new) | IF-CR-7, IF-L-1 |
| Tenant → store routing via `TenantStoreRouter` | `store/tenant_router.py` | IF-CR-7, IF-MJ-5 |
| Wire SaaS control plane to API middleware (optional enterprise profile) | `api/server.py` | IF-CR-7 |

**Exit criteria:**
- [ ] Restart control plane → tenants survive
- [ ] Invalid OIDC token rejected cryptographically
- [ ] IF-CR-7, IF-L-1 → ✅ Done

---

## Sprint IS11 (Weeks 23–24) — Fleet scale (1000 repos)

**Epic:** IF-E11 | **Cross-ref:** Architecture AS8 store indexes

| Task | Files | Finding IDs |
|---|---|---|
| Fleet registry Postgres backend (replace JSON file for Org+ profile) | `fleet/persistence.py` + migration | IF-MJ-4 |
| Fleet list pagination API | `api/server.py`, dashboard | IF-MJ-4 |
| Fleet scan scheduler stub (cron + job queue integration) | `fleet/scheduler.py` | IF-MJ-4, IF-L-9 |
| Runtime config: max repo size, max file count, fleet concurrency limits | `core/config.py` | IF-L-9 |
| Synthetic 100-repo load test harness | `tests/benchmarks/infra/test_fleet_load.py` | IF-L-9 |

**Exit criteria:**
- [ ] 100-repo fleet registry query < 500ms
- [ ] IF-MJ-4, IF-L-9 → ✅ Done

---

## Sprint IS12 (Weeks 25–26) — Security hardening & sign-off

**Epic:** IF-E12

| Task | Files | Finding IDs |
|---|---|---|
| Replace XOR encryption with KMS interface or remove encrypt API from prod path | `trust/encryption.py` | IF-V1-6 |
| Plugin allowlist + optional hash verification for enterprise profile | `plugins/loader.py` | IF-SG-5 |
| Trivy/Grype container scan in CI | `.github/workflows/ci.yml` | IF-L-2 |
| SBOM output retention policy + max size | `sbom/export.py` | IF-L-6 |
| Infrastructure readiness report | `PQP6_INFRASTRUCTURE_GATES_REPORT.md` | — |
| Re-run PQP-4 / infra qualification | PQP evidence | — |
| Sign-off: Team+ production ready ≥ 75/100 | clearance doc | — |

**Target scores:**
- Team+ single-region: **≥ 75/100**
- Enterprise multi-tenant: **≥ 85/100** (may need IS10 + IS11 in prod)

**Exit criteria:**
- [ ] All 42 finding IDs → ✅ Done
- [ ] `PQP6_INFRASTRUCTURE_CLEARANCE.md` issued

---

## Sprint summary

| Sprint | Weeks | Focus | Findings closed |
|---|---:|---|---:|
| IS0 | 1–2 | Baseline + stale reconciliation | 3 verify |
| IS1 | 3–4 | **Postgres connection leak** (CR-1) | 3 |
| IS2 | 5–6 | Filesystem locking | 2 |
| IS3 | 7–8 | Dashboard auth + webhooks | 4 |
| IS4 | 9–10 | Deploy hardening | 6 |
| IS5 | 11–12 | Postgres unified + RLS | 3 |
| IS6 | 13–14 | Observability | 5 |
| IS7 | 15–16 | Caching | 3 |
| IS8 | 17–18 | API scale + rate limits | 3 |
| IS9 | 19–20 | Backup/DR | 2 |
| IS10 | 21–22 | SaaS persistence | 2 |
| IS11 | 23–24 | Fleet 1000-repo | 2 |
| IS12 | 25–26 | Security + sign-off | 4 |

---

## Master plan coordination (all 5 plans)

| Plan | Sprints | Weeks | Can start |
|---|---:|---:|---|
| Implementation (IR) | 10 | 20 | Immediately |
| Architecture (AR) | 12 | 24 | Immediately |
| **Infrastructure (IF)** | **12** | **26** | **IS1 immediately** |
| Enterprise (pending) | TBD | TBD | After IS3 + IS10 |
| PQP re-qualification | — | — | After all four |

**Sync points:**
- IS3 dashboard auth = IR S3 = AR AS10 trust gateway  
- IS1 postgres engine = prerequisite for IS5 unified schema  
- IS8 job queue = AR AS2 job contracts + IR implementation  
- IS4 `replicas:1` until IS5 + IS7 complete  

**Rule:** Do not claim **enterprise multi-tenant production** until IS3 + IS5 + IS10 + IS12 complete.

---

## Non-breaking rules

1. **IS1 before IS5** — fix connection leak before schema migration traffic  
2. **IS4 replicas:1** until shared Postgres store proven (IS5)  
3. **Auth additive** — deploy with `VENRUK_AUTH_MODE=optional` during IS3 migration, then enforce  
4. **Filesystem store remains default** for Solo profile until Postgres path certified  
5. **Backup before IS5 migration** — always snapshot before schema merge  

---

## Final sign-off checklist

- [ ] PostgreSQLStore single pooled engine; no per-call `create_engine`  
- [ ] `list_scans()` + `latest_scan()` work on Postgres  
- [ ] FilesystemStore concurrent-write lock  
- [ ] Dashboard + webhooks authenticated  
- [ ] `DATABASE_URL` wired; RLS policies active  
- [ ] `StoreFactory.resolve(postgresql)` works  
- [ ] Docker compose: API + dashboard + migrate-on-start  
- [ ] K8s: ready probe, metrics, sane replica count  
- [ ] Prometheus + deep health  
- [ ] Workspace cache reduces rebuild amplification  
- [ ] Backup CronJob + restore test green  
- [ ] SaaS tenants persisted; OIDC verified  
- [ ] Fleet registry scalable  
- [ ] No placeholder encryption in prod path  
- [ ] Infrastructure score ≥ 75/100 (Team+)  
- [ ] All 42 finding IDs ✅ Done  

---

## References

- [PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md](./PQP6_IMPLEMENTATION_REMEDIATION_SPRINT_PLAN.md)
- [PQP6_ARCHITECTURE_REMEDIATION_SPRINT_PLAN.md](./PQP6_ARCHITECTURE_REMEDIATION_SPRINT_PLAN.md)
- `Dockerfile`, `docker-compose.yml`, `deploy/k8s/`, `scripts/backup/`

**Target:** Infrastructure readiness **42–29 → ≥ 75/100** (Team+); **≥ 85/100** (enterprise GA).
