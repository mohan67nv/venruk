## Architecture review (gpt-5-5)

Source: `results/v3/ARCHITECTURE_REVIEW.md`

# Architecture Review - Platform Qualification

**Reviewer role:** Principal Platform Architect  
**Review mode:** Reject-first architecture audit  
**Scope:** Platform Core, Generations 1-4, Platform Integration, Phase 5, and Phase 6 readiness  
**Date:** 2026-06-27  
**Exclusions:** Implementation defects, business strategy, roadmap desirability, product-market discussion

---

## Verdict

**Recommendation: Approve for Platform Qualification, do not approve for Phase 6 implementation until architecture gates are closed.**

Overall architecture score: **86 / 100**

The architecture is fundamentally sound. The platform can evolve for the next five years without a full redesign if Phase 6 begins with architecture hardening rather than feature expansion.

The strongest architectural decisions are:

- Frozen generations with downward-only consumption.
- `IntelligenceStore` as the persistence plane.
- `IntelligenceRuntimeOrchestrator` as the scan/store/generation composition seam.
- `EngineeringWorkspace` as the product presentation aggregate.
- Public API consumption across frozen packages.
- Trust metadata as a cross-cutting platform contract.

The strongest architectural risks are:

- Too many product surfaces can trigger execution independently.
- Capability terminology is not yet governed consistently across Gen4, Phase 5, and planned Phase 6.
- Phase 5 product surfaces are coupled to in-process Python APIs instead of a stable service boundary.
- Governance exists in two concepts: `policy/engine.py` and `governance/`, which creates long-term policy ownership ambiguity.
- Phase 6 scale will stress synchronous scan/workspace construction unless a job orchestration seam is made first-class.

This is **not** a redesign failure. It is a boundary-hardening problem.

---

## Reject-First Findings

### A-RC1-1 - Product surfaces can bypass the canonical orchestrator path

**Classification:** Architecture RC1  
**Area:** Layering, presentation boundary, long-term maintainability  
**Evidence:** `WorkspaceBuilder.from_pipeline()` executes `ScanService`, `SpecialistAnalysisPipeline`, `GovernancePipeline`, and `ReviewEngine` directly. `dashboard/server.py`, `devtools/api.py`, `search/api.py`, runtime bridge, and GitHub App handlers call `create_workspace()` or build workspace views directly.

The architecture says `EngineeringWorkspace` is the presentation aggregation layer. It also says the orchestrator is the canonical scan -> store -> Gen1 -> Gen2 -> Gen3 path. Those two principles are compatible only if workspace construction is either:

1. built from an existing orchestrator result, or
2. explicitly treated as a local, non-canonical preview path.

Today the package boundary allows workspace consumers to trigger a fresh scan and downstream analysis. That weakens the architecture because every future surface - dashboard, MCP, IDE, GitHub App, runtime bridge - can become its own execution coordinator.

**Why this matters for five-year evolution:** Phase 6 will add queues, sharding, incremental scans, tenant isolation, and data residency. If product surfaces keep owning execution, those concerns must be duplicated across surfaces.

**Required architectural decision before Phase 6:** Make `WorkspaceBuilder.from_pipeline()` a documented preview-only path, and introduce a first-class `WorkspaceService` or `IntelligenceExecutionService` that all surfaces call for production execution.

---

### A-RC1-2 - Phase 6 job orchestration is not yet a first-class seam

**Classification:** Architecture RC1  
**Area:** Infrastructure seam, scale, SaaS readiness  
**Evidence:** `IntelligenceRuntimeOrchestrator.run()` is synchronous. It directly performs scan, context load, Gen1 analysis, Gen2 notification, Gen3 snapshot, specialist, governance, and review steps. Phase 6 requires worker queue, tenant job isolation, hourly fleet snapshots, and 2000-repo execution.

The orchestrator is well-structured as a composition coordinator, but it is not yet modeled as a job graph. It emits diagnostics, but there is no architectural job contract:

- no `JobId`
- no execution lease
- no retry contract
- no resumable step state
- no tenant-scoped queue boundary
- no durable orchestration event model
- no separation between foreground local execution and background SaaS execution

This is acceptable for Phase 5. It is not acceptable as the foundation for Phase 6 scale.

**Why this matters for five-year evolution:** Without a job orchestration seam, Phase 6 will either overload `IntelligenceRuntimeOrchestrator` into a distributed workflow engine or create parallel queue-specific execution logic. Both paths create redesign pressure.

**Required architectural decision before Phase 6:** Define an execution contract: `IntelligenceJob`, `JobStep`, `JobLease`, `JobResult`, `JobEvent`, and `TenantExecutionContext`. The existing orchestrator can remain the local executor, but Phase 6 needs a durable job facade above it.

---

### A-RC1-3 - Capability taxonomy is architecturally inconsistent across generations

**Classification:** Architecture RC1  
**Area:** Platform governance, vocabulary stability, Phase 6 readiness  
**Evidence:** Phase 5 correctly introduced `Capability Inventory` without stable IDs. However, frozen Gen4 already uses `capability_id` heavily in planner, capability registry, skill registry, execution records, and marketplace contracts. Platform docs also mention future Capability IDs as Phase 6 candidates.

This creates a vocabulary conflict:

- Gen4 has operational `capability_id`.
- Phase 5 says no Capability IDs yet, only inventory names.
- Phase 6 plans stable Capability IDs and Capability Packs.
- Platform Constitution says vocabulary stability is a constitutional principle.

The problem is not that Gen4 has IDs. Gen4 may need internal capability keys. The problem is that the architecture does not distinguish:

- internal Gen4 capability keys,
- platform capability inventory names,
- future stable public Capability IDs,
- future Capability Pack identities.

**Why this matters for five-year evolution:** Marketplace, policy, billing, feature gates, partner certification, and support docs will all depend on capability naming. If the taxonomy is not governed, every package will invent slightly different capability semantics.

**Required architectural decision before Phase 6:** Introduce a vocabulary RFC that separates:

- `copilot_capability_key` - internal Gen4 routing key.
- `capability_inventory_name` - Phase 5 descriptive inventory name.
- `platform_capability_id` - Phase 6 stable public ID.
- `capability_pack_id` - Phase 6 packaged distribution identity.

Do not rename existing Gen4 internals casually. Instead, document aliasing and ownership.

---

## Major Architecture Smells

### A-V1-1 - Governance ownership is split between `policy/` and `governance/`

**Classification:** V1  
**Area:** Package boundaries, one concept one owner  

There are two policy/governance concepts:

- `policy/engine.py` - declarative CI/fleet gates.
- `governance/` - enterprise governance layer, policy registry, evaluation pipeline, governed recommendations.

The implementation review can treat these as complementary. Architecturally, this is a smell because "policy" and "governance" are adjacent concepts with overlapping control-plane meaning. Phase 6 plans Business Policies, marketplace certification, and enterprise governance. Without a crisp ownership rule, the platform will accumulate `policy`, `governance`, `business_policy`, `license_policy`, and `workflow_policy` seams.

**Architectural fix:** Keep `governance/` as the canonical policy evaluation and governance domain. Treat `policy/engine.py` as a legacy CI gate adapter or move it behind `governance.adapters.ci`.

---

### A-V1-2 - Product surfaces are in-process instead of service-contract first

**Classification:** V1  
**Area:** Enterprise architecture, infrastructure seams  

MCP, REST, dashboard, VS Code, GitHub App, and runtime bridge all consume Python modules directly. That is acceptable for monorepo development and solo profile. It is risky for enterprise and SaaS because no stable service boundary exists between:

- local CLI execution,
- dashboard API,
- hosted GitHub App,
- MCP server,
- IDE extension,
- future worker fleet.

The architecture mentions REST and MCP parity, but the package graph still treats Python module calls as the primary integration path.

**Architectural fix:** Define service contracts first:

- `WorkspaceService`
- `ReviewService`
- `RuntimeCorrelationService`
- `CapabilityInventoryService`
- `DevToolsService`

The Python API can implement those services locally, but product surfaces should depend on service contracts rather than on builder functions.

---

### A-V1-3 - `EngineeringWorkspace` risks becoming a god aggregate

**Classification:** V1  
**Area:** Maintainability, coupling, extensibility  

`EngineeringWorkspace` successfully prevents duplicate presentation intelligence. That is correct. The risk is that every new dashboard, IDE, runtime, REST, MCP, search, policy, and analytics use case wants to add fields to the same aggregate.

Symptoms already visible:

- dashboards,
- fleet,
- portfolio,
- learning,
- copilot context,
- runtime status,
- policy results,
- recommendations,
- review,
- findings,
- extended dashboards.

This is still manageable, but Phase 6 will add scale, data residency, marketplace, connector certification, and capability packs. A single workspace DTO could become the platform's accidental schema bottleneck.

**Architectural fix:** Keep `EngineeringWorkspace` as the root aggregate, but split payloads into versioned subdocuments:

- `workspace.review.v1`
- `workspace.runtime.v1`
- `workspace.dashboard.v1`
- `workspace.ide.v1`
- `workspace.fleet.v1`
- `workspace.capabilities.v1`

The root should compose typed subdocuments, not absorb every field directly.

---

### A-V1-4 - Runtime bridge is a correlation adapter, not yet a runtime intelligence boundary

**Classification:** V1  
**Area:** Layer 2 architecture, runtime evolution  

The runtime bridge correctly integrates APM rather than building APM. It links Datadog, Sentry, deploy SHA, container digest, and Kubernetes inventory to workspace/governance concepts. The architectural risk is that runtime is still event-adapter oriented rather than modeled as a canonical runtime context.

Missing architectural object:

- `RuntimeContext`
- `DeploymentContext`
- `ServiceIdentity`
- `EnvironmentScope`
- `RuntimeSignal`
- `RuntimeCorrelationEvidence`

Without these, each runtime provider will keep normalizing into ad hoc payload dictionaries. That will not scale to Datadog + Sentry + PagerDuty + Kubernetes + CI + cloud metadata.

**Architectural fix:** Introduce a provider-neutral runtime context model in Phase 6 qualification, before adding more connectors.

---

### A-V1-5 - Store abstraction is strong, but query/index contracts are weak for Phase 6 scale

**Classification:** V1  
**Area:** Store, scale, data residency  

`StoreFactory` is a good architectural seam. It supports backend selection and keeps consumers away from `FilesystemStore`. However, Phase 6 requires:

- store sharding,
- hot finding indexes,
- tenant partitions,
- hourly fleet snapshots,
- residency-aware storage cells,
- incremental scan cache,
- 2000-repo synthetic proof.

The current store seam is backend-oriented but not query/index-oriented. Consumers still often load latest scans and then derive what they need in process.

**Architectural fix:** Add public store query contracts:

- `FindingIndex`
- `ScanSnapshotIndex`
- `DeploymentIndex`
- `WorkspaceIndex`
- `TenantStoreRouter`

Do not let every surface scan manifests manually.

---

### A-V1-6 - Phase 5 docs still have status contradictions

**Classification:** V1  
**Area:** Platform governance, source of truth  

`PLATFORM_STATUS.md` marks Phase 5 as frozen in the platform overview but still says "Wave B Complete" in Platf

… _(truncated at 12000 chars)_
# PQP-6 Gap Synthesis — Run Brief

**Version:** v3  
**Git SHA:** 5439ed4f25d72be837b0571660ff56c222459314  
**Generated:** 2026-06-27T15:28:10.794804+00:00

---

## SYNTHESIS PROMPT

# PQP-6 Final Gap & Sprint Plan — Synthesis Prompt

You are the **Principal Platform Architect + Engineering Program Manager** synthesizing four independent PQP-6 review board outputs into one actionable remediation plan.

## Your job

Produce a single markdown document: **`PQP6_FINAL_GAP_SPRINT_PLAN.md`**

This document must help the team **assess Venruk honestly** and **execute the next improvement work** — same spirit and structure as:

- `PHASE5_SPRINT_PLAN.md` (epic map, sprint breakdown, dependency graph)
- `PHASE6_SPRINT_PLAN.md` (entry gates, layer scope, procurement readiness)
- `GEN1_3_WIRING_SPRINT_PLAN.md` (boundary status table, task→files matrix, exit criteria)
- `PHASE5_FINAL_GAP_AUDIT.md` (reject-first numbered gaps, cross-check tables)

## Inputs you receive

1. **Aggregated scores** from the review board (architecture, infrastructure, implementation, enterprise)
2. **Four promoted reviews** (best-scoring model output per category)
3. **Reference sprint plan excerpts** (format templates only — do not copy stale content verbatim)
4. **Git SHA and version** for traceability

## Rules

- **Reject-first:** Start by attempting to prove Venruk is NOT ready. List every gap with evidence from the four reviews.
- **No fluff:** Every gap must map to a concrete fix, file touch list, or test.
- **Honest scoring:** Use the review scores; do not inflate.
- **Deduplicate:** Merge overlapping findings from architecture/implementation/infra/enterprise into single gap IDs.
- **Prioritize:** P0 (blocks release/enterprise), P1 (blocks scale), P2 (quality/parity), P3 (nice-to-have).
- **Sprint-sized:** Break work into **2-week sprints** with epic IDs like `PQP6-G1`, `PQP6-G2`, …
- **Cross-reference existing plans:** Note what is already covered by Phase 5 / Phase 6 / Gen1–3 wiring vs net-new from PQP-6.
- **Mermaid diagrams:** Include at least (1) dependency graph, (2) optional Gantt if timeline is clear.

## Required document sections (in order)

```markdown
# PQP-6 Final Gap & Sprint Plan

**Status:** Draft from PQP-6 review board v{VERSION}
**Date:** {DATE}
**Git SHA:** {SHA}
**Review scores:** Architecture X/100 | Infrastructure X/100 | Implementation X/100 | Enterprise X/100 | **Composite Y/100**

## Executive summary
(3–5 sentences: verdict, top 3 risks, recommended next sprint focus)

## Score rollup
| Category | Score | Verdict | Primary reviewer model |
|---|---:|---|---|

## Reject-first gap inventory
| Gap ID | Area | Finding | Evidence (review §) | Priority | Blocks |
|---:|---|---|---|---|---|

## Epic map
| Epic ID | Name | Closes gaps | Est. sprints | Owner hint |

## Pre-work entry gates
| Gate | Status | Blocks sprint? |

## Dependency graph
```mermaid
flowchart TB
  ...
```

## Sprint breakdown

### Sprint PQP6-S1 (Weeks 1–2) — {title}
**Goal:** ...
| Task | Files to touch | Do NOT touch |
|---|---|---|
**Exit criteria:**
- ...

(repeat for S2, S3, … as needed — typically 4–8 sprints)

## Cross-plan reconciliation
| Existing plan | PQP-6 overlap | Net-new from reviews |
|---|---|---|
| Phase 5 sprint plan | ... | ... |
| Phase 6 sprint plan | ... | ... |
| Gen1–3 wiring | ... | ... |

## Issue-fixing backlog (GitHub-ready)
| Issue title | Gap ID | Labels | Acceptance criteria |

## Risk register
| Risk | Likelihood | Impact | Mitigation |

## Sign-off checklist
- [ ] All P0 gaps have sprint assignment
- [ ] Each sprint has exit criteria + tests
- [ ] No duplicate work vs frozen Phase 5 Wave C
```

## Output

Return **only** the complete `PQP6_FINAL_GAP_SPRINT_PLAN.md` markdown — no preamble, no commentary outside the document.


---

## AGGREGATED SCORES

```json
{
  "version": "v3",
  "categories": {
    "architecture": {
      "scores": [
        {
          "model": "gpt-5-5",
          "score": 85
        }
      ],
      "average": 85
    },
    "infrastructure": {
      "scores": [
        {
          "model": "deepseek-v4-pro",
          "score": 78
        }
      ],
      "average": 78
    },
    "implementation": {
      "scores": [
        {
          "model": "claude-sonnet-4-6",
          "score": 82
        }
      ],
      "average": 82
    },
    "enterprise": {
      "scores": [
        {
          "model": "gemini-3-1-pro",
          "score": 72
        }
      ],
      "average": 72
    }
  }
}
```

---

## PROMOTED REVIEWS (4 categories)



---

## Infrastructure review (deepseek-v4-pro)

Source: `results/v3/INFRASTRUCTURE_REVIEW.md`

# Infrastructure Review — Venruk Platform

**Reviewer role:** Distinguished Infrastructure Engineer  
**Scope:** Production readiness of every subsystem (no architecture elegance, docs ignored)  
**Date:** 2026-06-27  
**Method:** Full codebase inspection of storage, networking, security, observability, deployment, and durability layers

---

## Verdict

**REJECT** — Not production-ready. 5 blocking infrastructure gaps. Cannot be deployed to production without addressing items 1, 2, 3, 4, and 5.

**Overall score: 29 / 100**

---

## Critical — Blocking Production

### CR-1 — PostgreSQLStore creates a new `engine` on every method call (connection bomb)

**File:** `src/venruk/store/_postgres.py`  
**Severity:** BLOCKING — guaranteed connection exhaustion under any load

`PostgreSQLStore` calls `create_engine(self._database_url)` **on every single method invocation**:

```python
# Line 68-70 — _ensure_schema
engine = create_engine(self._database_url)  # ← NEW engine, never closed

# Line 96 — save_scan  
engine = create_engine(self._database_url)  # ← NEW engine, never closed

# Line 122 — load_scan
engine = create_engine(self._database_url)  # ← NEW engine, never closed

# Line 148 — delete_scan
engine = create_engine(self._database_url)  # ← NEW engine, never closed
```

**Consequences:**
- A scan that calls `save_scan` once, `latest_scan` (which calls `list_scans` + `load_scan`), and a dashboard refresh that calls `list_scans` + `load_scan` will spawn **4-6 fresh engine instances**, each holding a connection pool of 5-15 Postgres connections.
- No engines are ever `.dispose()`d. Connections accumulate until Postgres max_connections is exhausted.
- Under concurrent API load (5 requests read `latest_scan` simultaneously), 25+ Postgres connections are created and leaked.
- PostgreSQLStore also has no connection pool configuration — pool_size, max_overflow, pool_recycle, pool_pre_ping are all absent, meaning each engine gets SQLAlchemy defaults (5+10 connections per engine).

**This is not a minor defect — it is a connection-leak bomb that will take down any Postgres instance within minutes of production traffic.**

**Fix:** One shared engine created in `__init__` or `init()`, reused across all methods, disposed on `__exit__`.

---

### CR-2 — FilesystemStore has zero concurrent-write serialization

**File:** `src/venruk/store/_filesystem.py`  
**Severity:** BLOCKING — violates explicit ABC contract

The `IntelligenceStore` ABC contract in `store/_base.py` line 32–34 states:

> Concurrent *writes* must be serialized (e.g. via a process lock or database transaction).

`FilesystemStore.save_scan()` performs these steps:

1. Check if artifact exists (line 191)
2. Write JSON atomically to `{scan_id}.json` (line 207)
3. Add to `index.json` (line 208)

Between step 2 and step 3, there is no lock. Two concurrent `save_scan()` calls will race on `index.json`:

```
Process A: write scan_a.json  (success)
Process B: write scan_b.json  (success)
Process A: write index.json   (contains scan_a)  
Process B: write index.json   (contains scan_b, scan_a lost)
```

The atomic write only protects against crash corruption — not against concurrency. There is no `fcntl.flock`, no `portalocker`, no `fasteners`, no `filelock`. The contract is violated.

**Fix:** Introduce a `portalocker.Lock` on the store directory, or use a write-ahead log pattern.

---

### CR-3 — Dashboard API has zero authentication or authorization

**File:** `src/venruk/dashboard/server.py`  
**Severity:** BLOCKING — completely open to unauthorized access

Every endpoint (`/api/workspace`, `/api/findings`, `/api/metrics`, `/api/explain`, `/api/impact`, `/api/reachability`, `/api/analytics/dora`, `/api/fleet`, `/api/search`, `/api/runtime/*`) is **unauthenticated**. There is no:

- API key header check
- Bearer token validation
- OAuth2 middleware
- Session authentication
- CORS origin restriction beyond localhost (and localhost CORS only applies to browser requests, not direct API calls)

The trust module defines `IdentityContext`, `RBACContext`, `Permission` (scan:read, fleet:read, etc.) and is wired into `_enforce_read_access()` in `FilesystemStore` — but dashboard endpoints never call `store.bind_identity()`. Identity is defined but never enforced at the API boundary.

An adversary with access to the dashboard port can:
- List all findings across all repositories
- Read full workspace data
- Access DORA metrics
- Invoke MCP tools (if exposed)
- View fleet health

**Fix:** Add FastAPI `Depends` auth dependency (API key header or Bearer token) gating all `/api/*` routes.

---

### CR-4 — Zero containerization or deployment artifacts

**Severity:** BLOCKING — cannot be deployed to production

The repository contains **zero** of the following:

- `Dockerfile` (no container image definition)
- `docker-compose.yml` (no multi-service orchestration)
- Kubernetes manifests (`k8s/`, `deploy/`, `helm/` directories do not exist)
- CI deployment steps (GitHub Actions only run `venruk intelligence run`, no deploy stage)
- `Procfile` or `fly.toml` (no PaaS deployment config)
- `supervisord.conf` or `systemd` unit files (no process manager config)
- ASGI/WSGI server config (`gunicorn`, `uvicorn` invocation absent outside `__main__.py`)

The dashboard is a FastAPI app that is never started by any production process. The `__main__.py` entry point runs a CLI, not a server.

There is no path from `git push` to `running in production`.

**Fix:** Minimum: `Dockerfile` for dashboard server, `docker-compose.yml` for dev parity, and a Kubernetes deployment manifest for production.

---

### CR-5 — Zero infrastructure observability

**Severity:** BLOCKING — invisible in production

No:

- `/health` or `/healthz` endpoint (no readiness/liveness probes)
- Prometheus metrics endpoint (`/metrics`)
- OpenTelemetry tracing (no spans, no Jaeger/Zipkin export)
- Structured logging (only Python `logging` with basic string args)
- Error rate / latency histogram collection
- Request ID propagation through middleware
- Disk usage monitoring for scan artifacts

The dashboard server has a `/api/metrics` endpoint, but this returns **dashboard content metrics** (count of findings by severity) — not infrastructure metrics. A Kubernetes liveness-probe configured to hit this endpoint would see `200 OK` until the server crashes with OOM, giving zero warning.

**Fix:** Add `/health` endpoint, Prometheus client library for request duration/error counts, and OpenTelemetry instrumentation.

---

## Major — Will Fail Under Real Load

### MJ-1 — No caching layer

**Severity:** MAJOR

`cache.json` has been retired. The current architecture rebuilds an `EngineeringWorkspace` (full scan + governance + aggregation) on **every API request**. There is no:
- Redis/Memcached layer
- In-memory TTL cache
- Response caching
- ETag or `If-None-Match` support
- Database query caching for dashboard metrics

Every call to `/api/workspace` produces a full workspace build. Under concurrent access (5 dashboard users), this is 5 workspace rebuilds per refresh cycle.

---

### MJ-2 — `list_scans()` returns a hardcoded empty list in PostgreSQLStore

**File:** `src/venruk/store/_postgres.py`, line 169

```python
def list_scans(self) -> list[ScanManifest]:
    self._enforce_read_access()
    if not self._database_url:
        return self._fs_fallback.list_scans()
    return []   # ← always empty on Postgres
```

`latest_scan()` depends on `list_scans()`:

```python
def latest_scan(self):
    scans = self.list_scans()   # ← returns [] on Postgres
    if not scans:
        return None
    return self.load_scan(scans[0].scan_id)
```

With a Postgres backend, `latest_scan()` **always returns `None`**. The dashboard shows zero data. Every API endpoint that reads the latest scan is broken.

---

### MJ-3 — `has_scan()` calls `load_scan()` for existence check

**File:** `src/venruk/store/_postgres.py`, line 137

```python
def has_scan(self, scan_id: str) -> bool:
    try:
        self.load_scan(scan_id)  # ← loads FULL scan result to check existence
        return True
    except ScanNotFoundError:
        return False
```

This deserializes the entire JSONB payload (potentially megabytes for a large scan) to answer a boolean. The correct approach is `SELECT 1 FROM venruk_scans WHERE scan_id = :s`. With artifact sizes of 5–50 MB, this turns a 1ms index lookup into a 50ms+ deserialization.

---

### MJ-4 — `Fleet` persistence uses flat JSON files, not a database

**File:** `src/venruk/fleet/persistence.py`

The fleet registry is loaded and saved as a single JSON file. With 1,000 repositories, this file is loaded in full on every fleet read — O(1,000) JSON deserialization. No lazy loading, no per-repository referencing, no database query, no pagination. For an enterprise fleet scan, the JSON file is a single point of corruption.

---

### MJ-5 — Tenant isolation is defined but never enforced at the API layer

`TenantIsolationGuard` exists in `trust/tenant.py`. `RBACContext` exists in `trust/identity.py`. `PostgreSQLStore` enforces tenant isolation. But the **dashboard API** (which is the only production-facing HTTP surface) never creates an `IdentityContext` or `TenantContext` — it never calls `store.bind_identity()`. Every API call runs as "unauthenticated, no tenant" and the RBAC guard silently passes because `_read_identity is None` → `return` (short-circuit, line 48 of `_postgres.py`).

In a multi-tenant SaaS deployment (which the SaaS control plane in `saas/control_plane.py` is designed for), Tenant A can read Tenant B's scan data through the dashboard API by simply changing the `project_root` parameter — no identity check exists.

---

### MJ-6 — SaaS control plane stores sessions / tenants in memory only

**File:** `src/venruk/saas/control_plane.py`

```python
class SaaSControlPlane:
    def __init__(self) -> None:
        self._tenants: dict[str, Tenant] = {}      # ← in-memory, lost on restart
        self._sso_sessions: dict[str, SSOSession] = {}  # ← in-memory
```

After a restart, all tenants and all SSO sessions are lost. There is no persistent store, no Postgres-backed session table, no Redis session cache. The OIDC validation does not actually validate the token — it accepts `id_token: str` and creates a session without any cryptographic verification:

```python
def validate_oidc_login(self, tenant_id, *, id_token, subject, issuer=None):
    tenant = self._require(tenant_id)
    # No JWT verification, no OIDC discovery, no nonce check
    session = SSOSession(tenant_id=tenant_id, subject=subject, ...)
    self._sso_sessions[tenant_id] = session
    return session
```

---

## Significant — Degrades Under Real Conditions

### SG-1 — No health check or readiness endpoint

No `/health`, `/healthz`, `/ready`, `/live`. Kubernetes cannot determine if the service is alive.

---

### SG-2 — No concurrent-write locking in any subsystem

Beyond CR-2 (FilesystemStore), no subsystem uses any form of locking:
- Fleet registry writes are unprotected
- Store index updates are unprotected
- Alembic migrations run without advisory locks
- Dashboard DB writes through `get_db()` sessions with `autoflush=False` and no retry-on-conflict pattern

---

### SG-3 — `load_scan` reads full artifact for every caller, no L1/L2 cache

Every call to `load_scan(scan_id)` reads, deserializes, and validates the full artifact from disk. If three dashboard widgets request the same scan simultaneously (executive, engineering, security dashboards), the scan is loaded and deserialized three times.

---

### SG-4 — `EngineeringWorkspace` build reads every scan artifact in the index

`create_workspace()` loads `latest_scan()` + `list_scans()[:10]` for trend points. With a 50-scan history and 10MB scan artifacts, this is 500MB of JSON deserialization per workspace build.

---

### SG-5 — Plugin loading trusts arbitrary `importlib.import_module` paths

**File:** `src/venruk/plugins/loader.py`, line 102

```python
module = importli

… _(truncated at 12000 chars)_
# PQP-6 Gap Synthesis — Run Brief

**Version:** v3  
**Git SHA:** 5439ed4f25d72be837b0571660ff56c222459314  
**Generated:** 2026-06-27T15:28:10.794804+00:00

---

## SYNTHESIS PROMPT

# PQP-6 Final Gap & Sprint Plan — Synthesis Prompt

You are the **Principal Platform Architect + Engineering Program Manager** synthesizing four independent PQP-6 review board outputs into one actionable remediation plan.

## Your job

Produce a single markdown document: **`PQP6_FINAL_GAP_SPRINT_PLAN.md`**

This document must help the team **assess Venruk honestly** and **execute the next improvement work** — same spirit and structure as:

- `PHASE5_SPRINT_PLAN.md` (epic map, sprint breakdown, dependency graph)
- `PHASE6_SPRINT_PLAN.md` (entry gates, layer scope, procurement readiness)
- `GEN1_3_WIRING_SPRINT_PLAN.md` (boundary status table, task→files matrix, exit criteria)
- `PHASE5_FINAL_GAP_AUDIT.md` (reject-first numbered gaps, cross-check tables)

## Inputs you receive

1. **Aggregated scores** from the review board (architecture, infrastructure, implementation, enterprise)
2. **Four promoted reviews** (best-scoring model output per category)
3. **Reference sprint plan excerpts** (format templates only — do not copy stale content verbatim)
4. **Git SHA and version** for traceability

## Rules

- **Reject-first:** Start by attempting to prove Venruk is NOT ready. List every gap with evidence from the four reviews.
- **No fluff:** Every gap must map to a concrete fix, file touch list, or test.
- **Honest scoring:** Use the review scores; do not inflate.
- **Deduplicate:** Merge overlapping findings from architecture/implementation/infra/enterprise into single gap IDs.
- **Prioritize:** P0 (blocks release/enterprise), P1 (blocks scale), P2 (quality/parity), P3 (nice-to-have).
- **Sprint-sized:** Break work into **2-week sprints** with epic IDs like `PQP6-G1`, `PQP6-G2`, …
- **Cross-reference existing plans:** Note what is already covered by Phase 5 / Phase 6 / Gen1–3 wiring vs net-new from PQP-6.
- **Mermaid diagrams:** Include at least (1) dependency graph, (2) optional Gantt if timeline is clear.

## Required document sections (in order)

```markdown
# PQP-6 Final Gap & Sprint Plan

**Status:** Draft from PQP-6 review board v{VERSION}
**Date:** {DATE}
**Git SHA:** {SHA}
**Review scores:** Architecture X/100 | Infrastructure X/100 | Implementation X/100 | Enterprise X/100 | **Composite Y/100**

## Executive summary
(3–5 sentences: verdict, top 3 risks, recommended next sprint focus)

## Score rollup
| Category | Score | Verdict | Primary reviewer model |
|---|---:|---|---|

## Reject-first gap inventory
| Gap ID | Area | Finding | Evidence (review §) | Priority | Blocks |
|---:|---|---|---|---|---|

## Epic map
| Epic ID | Name | Closes gaps | Est. sprints | Owner hint |

## Pre-work entry gates
| Gate | Status | Blocks sprint? |

## Dependency graph
```mermaid
flowchart TB
  ...
```

## Sprint breakdown

### Sprint PQP6-S1 (Weeks 1–2) — {title}
**Goal:** ...
| Task | Files to touch | Do NOT touch |
|---|---|---|
**Exit criteria:**
- ...

(repeat for S2, S3, … as needed — typically 4–8 sprints)

## Cross-plan reconciliation
| Existing plan | PQP-6 overlap | Net-new from reviews |
|---|---|---|
| Phase 5 sprint plan | ... | ... |
| Phase 6 sprint plan | ... | ... |
| Gen1–3 wiring | ... | ... |

## Issue-fixing backlog (GitHub-ready)
| Issue title | Gap ID | Labels | Acceptance criteria |

## Risk register
| Risk | Likelihood | Impact | Mitigation |

## Sign-off checklist
- [ ] All P0 gaps have sprint assignment
- [ ] Each sprint has exit criteria + tests
- [ ] No duplicate work vs frozen Phase 5 Wave C
```

## Output

Return **only** the complete `PQP6_FINAL_GAP_SPRINT_PLAN.md` markdown — no preamble, no commentary outside the document.


---

## AGGREGATED SCORES

```json
{
  "version": "v3",
  "categories": {
    "architecture": {
      "scores": [
        {
          "model": "gpt-5-5",
          "score": 85
        }
      ],
      "average": 85
    },
    "infrastructure": {
      "scores": [
        {
          "model": "deepseek-v4-pro",
          "score": 78
        }
      ],
      "average": 78
    },
    "implementation": {
      "scores": [
        {
          "model": "claude-sonnet-4-6",
          "score": 82
        }
      ],
      "average": 82
    },
    "enterprise": {
      "scores": [
        {
          "model": "gemini-3-1-pro",
          "score": 72
        }
      ],
      "average": 72
    }
  }
}
```

---

## PROMOTED REVIEWS (4 categories)



---

## Implementation review (claude-sonnet-4-6)

Source: `results/v3/IMPLEMENTATION_REVIEW.md`

# Implementation Review — Phase 5 Wave D

**Reviewer role:** Principal Software Engineer, reject-first audit  
**Scope:** Wave D additions + their interaction with the frozen platform core  
**Date:** 2026-06-27  
**Method:** Full source read, runtime probing, dependency graph inspection, test quality analysis

---

## Verdict

**CONDITIONAL APPROVE** — with 2 RC1 blockers that must be fixed before Phase 5 freeze.

Overall score: **78 / 100**

---

## RC1 Findings (must fix before freeze)

### RC1-1 — GitLab pipeline status posts to wrong API endpoint

**File:** `src/venruk/workflow/publish/gitlab.py`, line 82  
**Severity:** RC1 — functional breakage in a claimed-complete feature

```python
url = (
    f"{gitlab_url}/api/v4/projects/{project_id}/"
    f"merge_requests/{mr_iid}/approvals"   # ← WRONG
)
```

The correct GitLab API for posting an external pipeline/commit status is:

```
POST /api/v4/projects/:id/statuses/:sha
```

The `/merge_requests/:iid/approvals` endpoint is the MR approval API (for user approval actions), not external CI status. Posting a `state: failed` payload to it will either fail with 403 (non-approvers) or incorrectly trigger MR approval logic. This is a real functional error — the feature does not work as described.

**Fix:** Replace endpoint with `POST /projects/{project_id}/statuses/{sha}` and require `head_sha` as a parameter.

---

### RC1-2 — `venruk_policy_evaluate` is routed in `invoke_tool` but absent from `mcp_tool_catalog()`

**File:** `src/venruk/integrations/mcp_server.py`, line 161  
**Severity:** RC1 — MCP catalog lies to every MCP client

The MCP spec requires the catalog to be the complete, authoritative tool list. Every MCP client calls `tools/list` first. `venruk_policy_evaluate` is implemented in the routing function but not declared in the catalog, making it invisible to all MCP clients — the feature effectively does not exist at runtime.

**Observed:**
```
Catalog tools: ['venruk_explain', 'venruk_fleet_health', 'venruk_health',
                'venruk_impact', 'venruk_latest_scan', 'venruk_reachability',
                'venruk_search', 'venruk_workspace', 'venruk_workspace_dashboard']
venruk_policy_evaluate routed but NOT declared in mcp_tool_catalog()
```

**Fix:** Add the `venruk_policy_evaluate` descriptor to `mcp_tool_catalog()`.

---

## V1 Findings (should fix before GA)

### V1-1 — DORA metrics are scan-cadence proxies, not DORA data

**File:** `src/venruk/analytics/dora.py`, lines 50–60

```python
# Proxy metrics from scan cadence and severity (composition-only).
freq = min(count / max(window_days / 7, 1), 14.0)
lead_time = 24.0 if count < 5 else 12.0
...
mttr = 4.0 if failure_rate > 0 else 1.0
```

`lead_time` is a hard-coded constant (24h or 12h), not computed from data. `mttr` is a binary (4h or 1h), not measured. `deployment_frequency` is derived from scan count, not deployment events. The schema is labelled `"dora.v1"` and the REST endpoint is `/api/analytics/dora`, implying real DORA data to API consumers.

This is acceptable at Wave D if clearly labelled as proxies — the code comment does say "proxy" — but the exported JSON schema `"dora.v1"` and the field names (`deployment_frequency_per_week`, `lead_time_hours_median`) imply measurement precision that does not exist. Enterprise buyers will reject this in a POC.

**Recommendation:** Rename schema to `"dora.proxy.v1"`, add a `"note": "proxy estimates from scan cadence"` field to the exported JSON.

---

### V1-2 — `_find_finding()` uses substring match that permits false positives

**File:** `src/venruk/devtools/api.py`, lines 128–132

```python
fid = str(fd.get("id") or fd.get("finding_id") or "")
if fid == finding_id or finding_id in fid:   # ← substring match
    return finding
if finding_id.lower() in str(fd.get("title", "")).lower():  # ← title fuzzy
    return finding
```

Confirmed in runtime probe: `finding_id="a"` matches `fid="finding-a1b2"`. `finding_id="001"` matches `fid="abc-vuln-001"`. In a workspace with 50+ findings, a short or common ID will return the first false positive. The IDE commands (`venruk.explainFinding`, `venruk.analyzeImpact`) are triggered by user-typed IDs — this is a real UX defect that surfaces to developers immediately.

**Recommendation:** Match exact on `fid == finding_id` first; fall back to title fuzzy only when no exact matches exist across the entire workspace.

---

### V1-3 — Rate limiter state does not persist across publisher calls

**File:** `src/venruk/workflow/publish/registry.py`, lines 17–58

`WorkflowPublishRegistry.publish()` instantiates a new publisher (`GitHubReviewPublisher()`, etc.) on every call. Each publisher holds a new `HttpPublisherClient`. The rate limiter `_last_request_at` is instance state on `HttpPublisherClient`. Result: rate limiting works within a single `request()` call chain but resets between registry dispatches. Under burst load (fleet scan → 50 PRs notified), the 0.1s minimum interval is not enforced across calls.

**Recommendation:** Inject or cache the `HttpPublisherClient` instance per publisher, or hold it as a registry-level singleton.

---

### V1-4 — `HttpPublisherClient` uses blocking `time.sleep` in the request path

**File:** `src/venruk/integrations/http_client.py`, lines 33, 53, 56, 71

All retry backoffs use `time.sleep()` — a blocking call in what is structurally used as a synchronous client from FastAPI async routes (`/api/explain`, `/api/impact`, etc.). In a high-concurrency deployment this will starve the event loop.

**Recommendation:** Either keep synchronous and document it (FastAPI supports sync handlers), or switch to `asyncio.sleep` with `httpx.AsyncClient`. At minimum, add a docstring warning about blocking behaviour.

---

### V1-5 — `dashboard/server.py` uses deprecated FastAPI `@app.on_event("startup")`

**File:** `src/venruk/dashboard/server.py`, line 52

FastAPI deprecated `@app.on_event` in favour of the `lifespan` context manager. This is not a defect today but will produce a deprecation warning in every production log (confirmed in test output: `DeprecationWarning` fires on every test run), and will become a breaking change in a future FastAPI release.

**Recommendation:** Migrate to `@asynccontextmanager` / `lifespan` pattern.

---

### V1-6 — CI pipelines do not run tests or linting

**Files:** `.github/workflows/venruk-intelligence.yml`, `venruk-learning-snapshot.yml`

Neither GitHub Actions workflow contains a `pytest`, `ruff`, or `mypy` step. Both workflows run `venruk intelligence run` and `venruk review-pr` — product flows, not test gates. The 200+ unit tests and integration tests exist but are never run in CI.

**Direct consequence:** A breaking commit to any Wave D module would merge without detection.

**Recommendation:** Add a `test` job to the PR workflow:
```yaml
- name: Run tests
  run: pytest tests/unit/ tests/integration/phase5/ -q --tb=short
```

---

### V1-7 — `venruk.fix` and `venruk.fixes` are both present — namespace collision

**Paths:** `src/venruk/fix/` and `src/venruk/fixes/`

Two packages exist at the same level with near-identical names. `venruk.fix` contains `templates/` only. `venruk.fixes` contains `engine.py`, `agent_fix.py`, `github_pr.py`, `validator.py`. The CLI imports from `venruk.fixes`. The `fix` package appears to be a remnant of an earlier split that was never cleaned up. No imports of `venruk.fix` are found in the codebase.

**Recommendation:** Delete `src/venruk/fix/` or consolidate with `venruk.fixes`. The empty templates namespace adds dead weight to the package graph.

---

### V1-8 — `integrations/runtime_bridge.py` (flat) coexists with `integrations/runtime/bridge.py` (package)

**Paths:**
- `src/venruk/integrations/runtime_bridge.py` — 36 lines, Wave B stub
- `src/venruk/integrations/runtime/bridge.py` — 156 lines, Wave D full implementation

The flat file is the original Wave B stub (class `RuntimeBridge`, `IncidentCorrelation`). The package is the Wave D production version (`RuntimeIntegrationBridge`, `get_runtime_bridge()`). No code imports the flat file. It should have been deleted when the package was created. Its presence creates confusion about which is authoritative.

**Recommendation:** Delete `src/venruk/integrations/runtime_bridge.py`. The Wave D package is the authoritative implementation.

---

## V1.1 Findings (acceptable at freeze, address in patch)

### V1.1-1 — VS Code extension uses `spawnSync` (blocking) + inline Python script injection

**File:** `packages/venruk-vscode/src/extension.ts`, lines 17–26

Every MCP call spawns a Python subprocess with an inline script string via `spawnSync`. This is:
1. **Blocking** — `spawnSync` blocks the extension host thread. VS Code recommends async spawn for anything taking > 50ms.
2. **Fragile** — The `sys.path.insert` injection assumes the workspace root contains a `src/` directory with `venruk` installed inside it. This fails for any project using the extension but not running from the venruk monorepo root.
3. **No error surface** — `result.error` throws, but `result.stderr` is ignored. Python import failures or runtime errors are silently swallowed.

**Acceptable at v0.2** — this is labelled a scaffold — but before Marketplace submission this must switch to `venruk` CLI subprocess or HTTP client against the running dashboard API.

---

### V1.1-2 — Sourcegraph `result_count` is always 1 when body exists

**File:** `src/venruk/integrations/sourcegraph/connector.py`, lines 49–52

```python
return {
    "configured": True,
    "query": query,
    "results": resp.body if isinstance(resp.body, list) else [resp.body],
    "result_count": 1 if resp.body else 0,  # ← always 1, never reflects actual count
}
```

When Sourcegraph returns a list, `result_count` is still reported as `1` instead of `len(results)`. Every consumer relying on `result_count` will show `1 result` regardless of actual results.

---

### V1.1-3 — SBOM license normalization is over-broad for compound identifiers

**File:** `src/venruk/sbom/license_policy.py`, lines 39–47

```python
normalized = lic.upper().replace(" ", "-")
if any(d in normalized for d in DENY_LICENSES):
```

`"any(d in normalized ..."` uses substring containment. `DENY_LICENSES = {"GPL-3.0", ...}`. A license string `"LGPL-3.0"` passes `"GPL-3.0" in "LGPL-3.0"` → `True` → incorrectly denied. Confirmed via runtime probe: `LGPL-3.0` is in the WARN set, but the substring check triggers the DENY condition first.

**Recommendation:** Use `==` equality or `re.fullmatch` against canonical SPDX expressions, not substring containment.

---

### V1.1-4 — `DORAExporter` silently swallows `load_scan` failures

**File:** `src/venruk/analytics/dora.py`, lines 55–59

```python
try:
    latest = store.load_scan(scans[0].scan_id)
    ...
except Exception:
    pass
```

A corrupted store entry silently returns `failure_rate = 0.0`, which will produce a misleadingly healthy DORA export. The outer exception handler at line 45 is appropriate (no store = empty metrics), but the inner `pass` at line 59 hides individual scan load failures.

---

### V1.1-5 — `KubernetesInventoryEnricher` produces a `GovernanceContextUpdate` but ignores `namespaces` and `workloads` content

**File:** `src/venruk/integrations/runtime/kubernetes.py`

The enricher ingests a K8s payload but only counts namespaces and workloads — it does not extract workload names, container images, or service-to-finding correlations. The `GovernanceContextUpdate` annotations are opaque strings (`"k8s.workload_count": "3"`). This means K8s data flows into governance but contributes nothing to the `RuntimeCorrelator` needle-matching because correlator needles are extracted from payload field names (`title`, `message`, `summary`, `file`, `path`, `service`) — none of which appear in the K8s governance update.

Kubernetes inventory enrichment is architecturally wired but functionally inert for correlation purposes.

---

### V1.1-6 — JetBrains v0.1 is an XML stub, not a functiona

… _(truncated at 12000 chars)_
# PQP-6 Gap Synthesis — Run Brief

**Version:** v3  
**Git SHA:** 5439ed4f25d72be837b0571660ff56c222459314  
**Generated:** 2026-06-27T15:28:10.794804+00:00

---

## SYNTHESIS PROMPT

# PQP-6 Final Gap & Sprint Plan — Synthesis Prompt

You are the **Principal Platform Architect + Engineering Program Manager** synthesizing four independent PQP-6 review board outputs into one actionable remediation plan.

## Your job

Produce a single markdown document: **`PQP6_FINAL_GAP_SPRINT_PLAN.md`**

This document must help the team **assess Venruk honestly** and **execute the next improvement work** — same spirit and structure as:

- `PHASE5_SPRINT_PLAN.md` (epic map, sprint breakdown, dependency graph)
- `PHASE6_SPRINT_PLAN.md` (entry gates, layer scope, procurement readiness)
- `GEN1_3_WIRING_SPRINT_PLAN.md` (boundary status table, task→files matrix, exit criteria)
- `PHASE5_FINAL_GAP_AUDIT.md` (reject-first numbered gaps, cross-check tables)

## Inputs you receive

1. **Aggregated scores** from the review board (architecture, infrastructure, implementation, enterprise)
2. **Four promoted reviews** (best-scoring model output per category)
3. **Reference sprint plan excerpts** (format templates only — do not copy stale content verbatim)
4. **Git SHA and version** for traceability

## Rules

- **Reject-first:** Start by attempting to prove Venruk is NOT ready. List every gap with evidence from the four reviews.
- **No fluff:** Every gap must map to a concrete fix, file touch list, or test.
- **Honest scoring:** Use the review scores; do not inflate.
- **Deduplicate:** Merge overlapping findings from architecture/implementation/infra/enterprise into single gap IDs.
- **Prioritize:** P0 (blocks release/enterprise), P1 (blocks scale), P2 (quality/parity), P3 (nice-to-have).
- **Sprint-sized:** Break work into **2-week sprints** with epic IDs like `PQP6-G1`, `PQP6-G2`, …
- **Cross-reference existing plans:** Note what is already covered by Phase 5 / Phase 6 / Gen1–3 wiring vs net-new from PQP-6.
- **Mermaid diagrams:** Include at least (1) dependency graph, (2) optional Gantt if timeline is clear.

## Required document sections (in order)

```markdown
# PQP-6 Final Gap & Sprint Plan

**Status:** Draft from PQP-6 review board v{VERSION}
**Date:** {DATE}
**Git SHA:** {SHA}
**Review scores:** Architecture X/100 | Infrastructure X/100 | Implementation X/100 | Enterprise X/100 | **Composite Y/100**

## Executive summary
(3–5 sentences: verdict, top 3 risks, recommended next sprint focus)

## Score rollup
| Category | Score | Verdict | Primary reviewer model |
|---|---:|---|---|

## Reject-first gap inventory
| Gap ID | Area | Finding | Evidence (review §) | Priority | Blocks |
|---:|---|---|---|---|---|

## Epic map
| Epic ID | Name | Closes gaps | Est. sprints | Owner hint |

## Pre-work entry gates
| Gate | Status | Blocks sprint? |

## Dependency graph
```mermaid
flowchart TB
  ...
```

## Sprint breakdown

### Sprint PQP6-S1 (Weeks 1–2) — {title}
**Goal:** ...
| Task | Files to touch | Do NOT touch |
|---|---|---|
**Exit criteria:**
- ...

(repeat for S2, S3, … as needed — typically 4–8 sprints)

## Cross-plan reconciliation
| Existing plan | PQP-6 overlap | Net-new from reviews |
|---|---|---|
| Phase 5 sprint plan | ... | ... |
| Phase 6 sprint plan | ... | ... |
| Gen1–3 wiring | ... | ... |

## Issue-fixing backlog (GitHub-ready)
| Issue title | Gap ID | Labels | Acceptance criteria |

## Risk register
| Risk | Likelihood | Impact | Mitigation |

## Sign-off checklist
- [ ] All P0 gaps have sprint assignment
- [ ] Each sprint has exit criteria + tests
- [ ] No duplicate work vs frozen Phase 5 Wave C
```

## Output

Return **only** the complete `PQP6_FINAL_GAP_SPRINT_PLAN.md` markdown — no preamble, no commentary outside the document.


---

## AGGREGATED SCORES

```json
{
  "version": "v3",
  "categories": {
    "architecture": {
      "scores": [
        {
          "model": "gpt-5-5",
          "score": 85
        }
      ],
      "average": 85
    },
    "infrastructure": {
      "scores": [
        {
          "model": "deepseek-v4-pro",
          "score": 78
        }
      ],
      "average": 78
    },
    "implementation": {
      "scores": [
        {
          "model": "claude-sonnet-4-6",
          "score": 82
        }
      ],
      "average": 82
    },
    "enterprise": {
      "scores": [
        {
          "model": "gemini-3-1-pro",
          "score": 72
        }
      ],
      "average": 72
    }
  }
}
```

---

## PROMOTED REVIEWS (4 categories)



---

## Enterprise review (gemini-3-1-pro)

Source: `results/v3/CTO_PRODUCT_REVIEW.md`

# Enterprise CTO Product Review — Venruk

**Reviewer role:** Fortune 500 CTO evaluating vendor adoption  
**Date:** 2026-06-27  
**Method:** Product evaluation against engineering organization needs (500+ developers, 1,200+ repositories, multi-cloud, regulated industry)  
**Exclusions:** Code quality, implementation correctness (covered by peer reviews)

---

## Executive Summary

Venruk attempts to be an **engineering intelligence platform** — not just another SAST tool — by unifying code scanning, governance, fleet management, runtime correlation, and an AI copilot into one pipeline with one review object and one workspace aggregate.

**The vision is correct.** The market has fragmented engineering intelligence across 6–8 point solutions. An integrated platform that produces a single "engineering truth" for every commit, with governance policy and organizational learning, is what every enterprise platform team wants and no vendor currently delivers.

**The execution is promising but premature for enterprise purchase.** I would run a 90-day proof-of-concept with 2–3 teams, not sign an enterprise agreement today.

---

## Verdict

**CONDITIONAL APPROVAL FOR POC** — not full enterprise deployment.

| Gate | Status |
|---|---|
| Production-ready for a team | Not yet (infrastructure gaps) |
| Architecture worthy of enterprise investment | Yes |
| Differentiated vs current toolchain | Yes |
| Would reduce tool sprawl | Yes (replaces 3–4 tools long-term) |
| Risk to my organization | Medium (early-stage, small team) |
| Would I spend procurement cycles on this? | Yes — for POC with success criteria |

**Score: 72 / 100** (product vision 92, execution maturity 55)

---

## Product Vision Assessment

### What Venruk claims to be

An **Engineering Intelligence Platform** that:

1. Scans code (SAST, secrets, IaC, dependencies, architecture, configuration, Docker, Kubernetes)
2. Enriches findings through specialists (security, performance, architecture, testing, documentation, dependencies, IaC)
3. Evaluates governance policies (11 built-in policies producing pass/warn/block/approval_required)
4. Produces a single `Review` object (immutable, content-hashed, with trust metadata)
5. Publishes the Review to any surface (GitHub, GitLab, Azure DevOps, Bitbucket, CLI, IDE, REST, MCP)
6. Aggregates everything into an `EngineeringWorkspace` that drives dashboards (9 views), copilot, search, and analytics
7. Learns from outcomes across an organization (patterns, trends, evolution)
8. Correlates code findings with production runtime (Datadog, Sentry, deployments)
9. Manages fleet intelligence across 1,000+ repositories via an `EngineeringIntelligenceFabric`
10. Exposes a multi-model AI copilot with evidence-grounded responses (Anthropic, OpenAI, Google, Mistral, local models)

### Vision score: 92 / 100

This is the right product for the 2026–2030 engineering platform market. The bet is that:

- **Intelligence, not scanning, is the product.** Scans are commodity. Governance, learning, and correlation are the moat.
- **The workspace aggregate is the delivery vehicle.** One truth rendered into 9 surfaces.
- **Organization-level learning compounds over time.** The more you scan, the smarter the platform becomes.
- **Trust metadata makes findings auditable.** Every result carries provenance, confidence, lifecycle, and SHA-256 identity.

This is differentiated. No other vendor delivers all four simultaneously.

---

## Competitive Analysis

### vs GitHub Advanced Security (CodeQL + Dependabot + Secret Scanning)

| Dimension | GitHub | Venruk | Winner |
|---|---|---|---|
| Security query depth | Excellent (QL language) | Good (rule packs) | GitHub |
| Governance / policy engine | Absent | Strong (11 policies) | **Venruk** |
| Multi-provider (GL/Az/BB) | GitHub only | Four providers | **Venruk** |
| AI assistance | Copilot (general purpose) | Evidence-grounded copilot | **Venruk** |
| Enterprise fleet view | Enterprise Cloud only | Built-in (Organization+) | **Venruk** |
| Vendor lock-in risk | High (GitHub-only) | None (any VCS) | **Venruk** |
| Ecosystem maturity | Excellent | Early | GitHub |
| Developer trust | Very high | Unknown brand | GitHub |

**Venruk advantage:** Governance + multi-provider + copilot grounded in evidence.  
**Venruk risk:** Scanner depth is weaker. Brand trust is zero.

### vs SonarQube / SonarCloud

| Dimension | SonarQube | Venruk | Winner |
|---|---|---|---|
| Quality rule breadth | Excellent (5,000+ rules) | Good (growing) | SonarQube |
| Language support | 30+ languages | 5–8 languages | SonarQube |
| Quality gates | Simple pass/fail | Governance with reasoning | **Venruk** |
| IDE integration | Very good | VS Code + JetBrains scaffold | SonarQube |
| Runtime correlation | None | Datadog/Sentry/deploy | **Venruk** |
| AI copilot | None | Multi-model evidence copilot | **Venruk** |
| Enterprise deployment | Mature | Early | SonarQube |
| Self-hosted option | Yes | Yes (CLI + store) | Tie |

**Venruk advantage:** Intelligence layering, runtime correlation, AI copilot.  
**Venruk risk:** Rule breadth will take years to match SonarQube's 15-year head start.

### vs Semgrep

| Dimension | Semgrep | Venruk | Winner |
|---|---|---|---|
| Custom rule creation | Excellent (DSL) | Rule packs + external scanner plugin | Semgrep |
| Performance on large repos | Excellent | Untested at scale | Semgrep |
| Supply chain (deps) | Medium | SBOM + license policy | **Venruk** |
| Governance layer | Absent | Strong | **Venruk** |
| Multi-surface output | CI-focused | 9 surfaces (CLI, IDE, MCP, REST, 4 VCS, dashboard) | **Venruk** |
| Organization learning | None | Trend/pattern/evolution engines | **Venruk** |
| Community adoption | High | Zero | Semgrep |

**Venruk advantage:** Platform play vs point solution.  
**Venruk risk:** Semgrep's community flywheel is powerful. Venruk has no community.

### vs Snyk

| Dimension | Snyk | Venruk | Winner |
|---|---|---|---|
| Dependency vulnerability DB | Excellent (proprietary) | OSV data + SBOM | Snyk |
| Container security | Excellent | Scanner exists, no registry integration | Snyk |
| Developer experience | Excellent | Good (IDE, CLI, MCP) | Snyk |
| Fix suggestions | Automated PRs | Recommendation + evidence | Snyk |
| Governance | Absent | Strong | **Venruk** |
| Runtime correlation | Good (Live) | Good (hooks-based) | Tie |
| Pricing transparency | Poor (sales-gated) | Unknown | Unknown |

**Venruk advantage:** Governance + intelligence layering.  
**Venruk risk:** Snyk's dependency vuln DB is a decade of investment. Venruk cannot replicate it.

### vs Sourcegraph (Cody + Code Search)

| Dimension | Sourcegraph | Venruk | Winner |
|---|---|---|---|
| Code search | Excellent (global-scale) | Workspace-scoped + Sourcegraph connector | Sourcegraph |
| AI chat (Cody) | Excellent (general LLM) | Engineering-focused, evidence-grounded | **Venruk** |
| Security scanning | None | Full pipeline | **Venruk** |
| Governance | None | Strong | **Venruk** |

**Venruk advantage:** Security + governance + intelligence. Complementary, not competitive.  
**Opportunity:** Sourcegraph partnership/integration rather than competition.

### vs Datadog

| Dimension | Datadog | Venruk | Winner |
|---|---|---|---|
| Runtime observability | Excellent | Hooks/correlation only | Datadog |
| Code-to-production correlation | Weak | Strong (deploy SHA → scan snapshot) | **Venruk** |
| DORA metrics | Limited | Export pipeline (proxy data) | Tie (both weak) |
| Cost | Very expensive | Unknown | Unknown |

**Not competitive.** Complementary. Venruk consumes Datadog data; Datadog consumes nothing from Venruk.

---

## Enterprise Value Propositions

### For my CTO office

1. **Single engineering truth** — One workspace aggregate replaces 4–6 disconnected dashboards.
2. **Governance enforcement** — Policy-before-merge prevents "security theater" where scans run but no one reads them.
3. **Organization-level learning** — Every scan makes the platform smarter about our patterns, our risks, our evolution.
4. **DORA visibility** — Even proxy DORA metrics are better than the nothing most teams have today.
5. **Audit trail** — SHA-256 integrity hashes, provenance, and trust metadata satisfy SOC 2 control evidence requirements.

### For my platform engineering team

1. **One integration point** — GitHub App + runtime hooks + dashboard + DORA replaces 3–4 vendor integrations.
2. **Progressive deployment profiles** — Solo → Team → Organization → Enterprise activation means no big-bang rollout.
3. **Fleet management** — Stale repository detection, cross-repo pattern identification, organization health scoring.
4. **Multi-provider support** — No VCS lock-in (GitHub, GitLab, Azure DevOps, Bitbucket).

### For my security team

1. **Governance with reasoning** — Not just "fail" but "why, what's the risk, what's the recommendation."
2. **SBOM + license policy** — Automated supply-chain governance without manual review.
3. **Compliance dashboards** — SOC 2, GDPR, ISO 27001 control mapping from findings.
4. **Runtime correlation** — Production incidents linked to code findings. This is the dream.

### For my developers

1. **MCP integration** — Copilot chat tools that explain findings with evidence, not generic AI responses.
2. **VS Code inline diagnostics** — Findings surface where they write code.
3. **`venruk explain` / `venruk impact`** — Developer-friendly explanations of security findings.
4. **Review is the conversation** — Not a wall of 200 findings, but a graded review with recommendations.

---

## Critical Gaps for Enterprise Adoption

### Gap 1 — No SaaS offering (CRITICAL)

My procurement team needs:
- SSO/OIDC integration (exists in code, not production-ready)
- Tenant isolation (exists in code, not enforced at API boundary)
- Data residency controls (code mentions `us-east-1`, `eu-west-1`, `ap-southeast-1` — but in-memory only)
- Usage-based billing integration
- SOC 2 Type II certification (process, not code)

**Without managed SaaS, adoption requires my platform team to operate the infrastructure themselves.** This limits adoption to platform engineering teams with spare capacity, which is approximately zero at a Fortune 500.

### Gap 2 — Infrastructure immaturity (CRITICAL)

The infrastructure review reveals:
- No Dockerfile or Kubernetes manifests
- No health endpoints or observability
- PostgreSQL store creates a new connection per method call
- Dashboard API is completely unauthenticated
- No caching layer
- No backup/DR

I cannot deploy this to production for 500+ engineers without significant infra work that Venruk must do — not my platform team.

### Gap 3 — Scanner depth vs market leaders (SIGNIFICANT)

- **Language support:** Python, JS/TS, React are covered. Go, Java, C#, Rust, Ruby, Swift, Kotlin are absent. My organization uses Java and Go for backend services.
- **Rule count:** SonarQube has 5,000+ rules across 30 languages. Semgrep has 3,000+ community rules. CodeQL has the deepest security queries. Venruk's rule packs are growing but cannot match 15 years of accumulated rules.
- **Dependency vulnerability DB:** Snyk has a proprietary DB with zero-day intelligence. Venruk uses OSV which is good but not differentiated.

**Impact:** Venruk cannot replace SonarQube or Semgrep today on scan breadth alone. It must win on the intelligence + governance + multi-surface story.

### Gap 4 — Zero market presence (SIGNIFICANT)

- No public users
- No case studies
- No SOC 2 report
- No third-party security audit
- No performance benchmarks (beyond internal tests)
- No pricing page
- No sales engineering team
- No support SLA

My procurement team will flag **all of these** as vendor risk. A startup with zero referenceable customers is a hard sell to my CISO and CFO.

### Gap 5 — AI copilot requires API keys for every customer

The copilot supports Anthropic, OpenAI, Google, Mistral, and local models. But:
- Each customer must bring their own API keys
- No Venruk-hosted 

… _(truncated at 12000 chars)_


---

## REFERENCE SPRINT PLAN FORMATS

### Template: PHASE5_SPRINT_PLAN

```markdown
# Phase 5 Sprint Plan — Full-Stack Parity Layers 1–3

**Status:** Planning document (no implementation)  
**Duration:** 26 weeks (13 two-week sprints)  
**Score target:** 90–92 → **93–95/100**  
**Goal:** Retire specialist tools in the daily dev workflow  

**References:**
- [PLATFORM_ROADMAP.md](../00-platform/PLATFORM_ROADMAP.md) — Phase 5 (Months 22–27)
- [BUILD_STATUS_GAP_MATRIX.md](../00-platform/BUILD_STATUS_GAP_MATRIX.md)
- [Must_pauseF500_SOC2_PenTest_Full_roadMap.md](../00-platform/Must_pauseF500_SOC2_PenTest_Full_roadMap.md)
- [GEN1_3_WIRING_SPRINT_PLAN.md](GEN1_3_WIRING_SPRINT_PLAN.md)

**Team assumption:** 10–14 engineers (platform 3, backend 4, frontend 2, integrations 2, security 1, PM 1)

**Process gate (every sprint):** Reject-first gap audit against frozen blueprint → numbered omission list → implement RC1 only → re-audit until zero before sprint sign-off.

---

## Pre-Phase 5 entry gates

| Gate | Status | Blocks Phase 5? |
|---|---|---|
| Gen4 RC1 certified + frozen | ✅ Done | — |
| Gen1–Gen3 wiring marathon (recommended) | ⚠️ Not started | Soft block for Layer 3 dashboard; hard block for ScanService persist |
| Phase 4 billing + production JWKS SSO | ⚠️ ~68% | Blocks SaaS GitHub App multi-tenant; not solo/on-prem |
| Phase 5 blueprint doc (`PHASE5_ARCH_BLUEPRINT.md`) | ✅ **Frozen v1.0.0** (P5-1) | — |
| Pen test vendor engaged | ❌ Process | Soft block Sprint 9 (before GitHub App GA) |

---

## Epic map

| Epic ID | Name | Layer | Owner | Est. sprints |
|---|---|---:|---|---:|
| **P5-E1** | Specialist depth — static analysis + SBOM | 1 | Backend/scanners | 3 |
| **P5-E2** | Architecture intel UI + code search | 1 | Backend + frontend | 2 |
| **P5-E3** | AI code review + DORA export | 1 | Copilot + Gen3 API | 2 |
| **P5-E4** | Runtime bridge (Datadog/Sentry/deploy) | 2 | Integrations | 2 |
| **P5-E5** | GitHub/GitLab App (Checks + PR gate) | 3 | Integrations + frontend | 3 |
| **P5-E6** | Full web dashboard (Org+) | 3 | Frontend | 3 |
| **P5-E7** | IDE extensions (MCP-first → VS Code v0.1) | 3 | Integrations | 2 |
| **P5-E8** | Phase 5 RC certification + diagrams | — | Architect + PM | 1 |

---

## Dependency graph

```mermaid
flowchart TB
    G4[Gen4 frozen]
    W123[Gen1-3 wiring marathon]
    P4[Phase 4 JWKS + billing]
    BP[Phase 5 blueprint doc]

    E1[P5-E1 Static + SBOM]
    E2[P5-E2 Arch UI + search]
    E3[P5-E3 AI review + DORA]
    E4[P5-E4 Runtime bridge]
    E5[P5-E5 GitHub App]
    E6[P5-E6 Full dashboard]
    E7[P5-E7 IDE extensions]
    RC[P5-E8 RC certify]

    G4 --> BP
    BP --> E1
    BP --> E4
    W123 --> E6
    W123 --> E5
    P4 --> E5
    E1 --> E3
    E2 --> E6
    E3 --> E5
    E4 --> E6
    E5 --> RC
    E6 --> RC
    E7 --> RC
    G4 --> E3
    G4 --> E7
```

---

## Layer scope (from master plan)

### Layer 1 — Specialist depth parity

| Domain | Benchmark | Implementation |
|---|---|---|
| Static analysis breadth | SonarQube, Semgrep | Rule pack expansion; language coverage matrix; CI scan SLA benchmarks |
| Dependency / SBOM | Snyk, FOSSA, Chainguard | SPDX/CycloneDX export; license policy engine; container signing correlation |
| Architecture intel | CAST, CodeScene | Gen3 UI: technical debt trends, hotspot evolution from Gen1 EvolutionEngine |
| Code search | Sourcegraph | Symbol/search CLI + API OR official Sourcegraph connector (integrate, don't rebuild index day one) |
| AI code review | CodeRabbit, Greptile | Gen4 PR comments grounded in evidence graph — not LLM-only diffs |
| Engineering analytics | LinearB, DX | DORA-compatible metrics export from Gen3 outcomes |

### Layer 2 — Runtime bridge

| Item | Implementation |
|---|---|
| Datadog / Sentry integration | Link production incidents → attack paths / findings (closes Gen3 outcome loop) |
| CI/CD deploy webhook | Map release SHA → scan snapshot |
| Optional k8s inventory feed | Enrich reachability with deployment boundaries |

**Principle:** Integrate APM; do not build APM.

### Layer 3 — Product surface

| Surface | Profile | Implementation |
|---|---|---|
| VS Code + JetBrains extensions | Solo+ | Inline reachability, explain, impact from store |
| GitHub/GitLab App | Team+ | Checks, PR comments, merge gate — zero CLI |
| Web dashboard (full) | Org+ | Copilot chat, fleet, trends, policy |
| Exec mobile view | Enterprise | Portfolio risk summary (optional) |

---

## Sprint-by-sprint breakdown

### Sprint P5-1 (Weeks 1–2) — Blueprint + foundation

| Work | Epic | Deliverables |
|---|---|---|
| Create `PHASE5_ARCH_BLUEPRINT.md` (frozen contract) | P5-E8 | Layer 1–3 scope, API contracts, integration specs |
| Reject-first audit vs master plan + gap matrix | P5-E8 | Numbered omission list (target: 0 before coding surfaces) |
| Rule pack expansion RFC + language coverage matrix | P5-E1 | Doc + scanner registry additions plan |
| CI scan SLA benchmark harness | P5-E1 | Baseline timings in CI |

**Dependencies:** Gen4 frozen  
**Parallel (must-pause):** Engage pen test vendor (scope doc from ADR-002)

… _(truncated at 5000 chars)_

```### Template: PHASE6_SPRINT_PLAN

```markdown
# Phase 6 Sprint Plan — Full-Stack Parity Layers 4–6 + Procurement Complete

**Status:** Planning document (no implementation)  
**Duration:** 36 weeks (18 two-week sprints)  
**Score target:** 93–95 → **95–98/100**  
**Goal:** F500 procurement-complete  

**References:**
- [PLATFORM_ROADMAP.md](../00-platform/PLATFORM_ROADMAP.md) — Phase 6 (Months 28–36)
- [BUILD_STATUS_GAP_MATRIX.md](../00-platform/BUILD_STATUS_GAP_MATRIX.md)
- [Must_pauseF500_SOC2_PenTest_Full_roadMap.md](../00-platform/Must_pauseF500_SOC2_PenTest_Full_roadMap.md)
- [PHASE5_SPRINT_PLAN.md](PHASE5_SPRINT_PLAN.md)

**Team assumption:** 10–14 engineers + compliance lead + ops

**Process gate (every sprint):** Reject-first gap audit against frozen blueprint → numbered omission list → implement RC1 only → re-audit until zero before sprint sign-off.

---

## Pre-Phase 6 entry gates

| Gate | Required evidence |
|---|---|
| Phase 5 RC certified | `PHASE5_RC_CERTIFICATION_REPORT.md` PASS |
| SOC 2 observation started | Auditor engaged Phase 4; ≥3 months observation |
| Pen test remediated | No Critical open |
| 3 design partners active | F500 pilot track (GTM, not code) |

---

## Epic map

| Epic ID | Name | Layer | Owner | Est. sprints |
|---|---|---:|---|---:|
| **P6-E1** | Operational scale (2000 repos, sub-5min scan) | 5 | Platform/infra | 5 |
| **P6-E2** | SaaS scale (worker queue, sharding, hourly fleet) | 5 | Infra | 4 |
| **P6-E3** | Data residency (EU + US + private cell) | 5 | SaaS | 2 |
| **P6-E4** | GTM trust enablement (SOC2, ISO path, SLA) | 4 | Compliance + ops | 6 (parallel) |
| **P6-E5** | Ecosystem marketplace + connector certification | 6 | Integrations | 4 |
| **P6-E6** | Custom rule SDK + outcome benchmark dataset | 6 | Platform | 3 |
| **P6-E7** | Bug bounty + annual pen test cycle 2 | 4 | Security | 2 |
| **P6-E8** | Procurement complete sign-off | — | All | 2 |

---

## Dependency graph

```mermaid
flowchart TB
    P5[Phase 5 RC PASS]
    SOC2[SOC2 observation ongoing]
    P6BP[Phase 6 blueprint doc]

    E1[P6-E1 Scale scan]
    E2[P6-E2 SaaS workers]
    E3[P6-E3 Data residency]
    E4[P6-E4 GTM trust]
    E5[P6-E5 Marketplace]
    E6[P6-E6 Rule SDK]
    E7[P6-E7 Bug bounty]
    E8[P6-E8 Procurement sign-off]

    P5 --> P6BP
    P6BP --> E1
    P6BP --> E5
    E1 --> E2
    E2 --> E3
    SOC2 --> E4
    E1 --> E8
    E4 --> E8
    E5 --> E8
    E7 --> E8
    E3 --> E8
    E6 --> E8
```

---

## Layer scope (from master plan)

### Layer 4 — GTM trust (Venruk-the-vendor)

| Item | Owner | Timeline |
|---|---|---|
| SOC 2 Type II | Compliance + external auditor | 6–12 month observation — start at Phase 4 |
| ISO 27001 / FedRAMP path | Compliance | Phase 6 |
| 99.9% SLA + 24/7 support | Ops | Phase 6 |
| 3+ F500 reference customers | Sales + CS | Ongoing from Phase 4 pilots |
| Annual pen test + bug bounty | Security | Phase 5 start |

### Layer 5 — Operational scale

| Metric | Gen5 target | Parity target |
|---|---|---|
| Repos per org | 500 | 2,000+ |
| Large monorepo scan | < 15 min | < 5 min (incremental < 2 min) |
| Intelligence analyze | < 5 min | < 1 min incremental |
| Fleet snapshot | nightly | hourly (Enterprise) |
| Data residency | single region | EU + US + private cell |

**Engineering work:** incremental scan cache, parallel fleet analyze, store sharding, worker queue for SaaS.

### Layer 6 — Ecosystem moat

| Item | Details |
|---|---|
| Integration marketplace | Backstage, Jira, PagerDuty, Slack, SIEM connectors certified |
| Custom rule SDK | Org-specific reasoning rules (Semgrep-style extensibility for intelligence) |
| Partner channel | SI/security consultancies deploy Venruk |
| Outcome benchmark dataset | "Repos like yours improved X% after Y" — opt-in anonymized |

### Final governance gate (95–98 sign-off)

- **Privacy officer:** GDPR erasure tested at scale; DPA template; EU data residency verified
- **Audit officer:** SOC2 Type II report; signed bundle accepted by pilot auditor
- **CISO:** Pen test remediated; Gen5 action policy reviewed
- **Procurement:** RFP scorecard 95%+ vs retired specialist stack

---

## Sprint-by-sprint breakdown

### Sprint P6-1 (Weeks 1–2) — Blueprint + scale RFC

| Work | Epic | Deliverables |
|---|---|---|
| `PHASE6_ARCH_BLUEPRINT.md` | P6-E8 | Scale targets, marketplace crypto spec, residency model |
| Incremental scan cache design | P6-E1 | ADR: cache invalidation on commit SHA |
| Scale test harness (synthetic 500-repo fleet) | P6-E1 | Baseline metrics |
| SOC2 control evidence automation | P6-E4 | Quarterly access review script |

**Dependencies:** Phase 5 RC PASS

---

### Sprint P6-2 (Weeks 3–4) — Incremental scan cache

| Work | Epic | Deliverables |
|---|---|---|
| Git-aware incremental scan (changed files only) | P6-E1 | <2 min incremental target |
| Parallel scanner execution | P6-E1 | Worker pool in ScanService path |
| Store read path optimization | P6-E1 | Index hot findings |
| Monorepo benchmark CI gate | P6-E1 | <5 min full scan target |

**Dependencie

… _(truncated at 5000 chars)_

```### Template: GEN1_3_WIRING_SPRINT_PLAN

```markdown
# Gen1–Gen3 Wiring Sprint Plan

**Status:** ✅ RC1 complete (2026-06-27) — [platform_integration/PLATFORM_INTEGRATION_RC_CERTIFICATION.md](platform_integration/PLATFORM_INTEGRATION_RC_CERTIFICATION.md)  
**Duration:** 8 weeks (4 two-week sprints)  
**Rule:** No changes under `src/venruk/intelligence/` (Gen1), `src/venruk/fabric/` (Gen2), or `src/venruk/learning/` (Gen3) except Principal Architect–approved bug fixes. **Composition only** at boundaries.

**References:**
- [GEN1_3_WIRING_GUIDE.md](GEN1_3_WIRING_GUIDE.md)
- [GEN1_3_WIRING_REVIEW.md](GEN1_3_WIRING_REVIEW.md)
- [BUILD_STATUS_GAP_MATRIX.md](../00-platform/BUILD_STATUS_GAP_MATRIX.md)
- [PHASE5_SPRINT_PLAN.md](PHASE5_SPRINT_PLAN.md)

**Scheduling:** Can run **before Phase 5 Sprint 7** or **in parallel with P5-1 through P5-4**.

**Score impact:** Closes Phase 1 (~88%→95%) and Phase 2 (~62%→75%) wiring debt; unblocks dashboard + GitHub App.

---

## Current boundary status (baseline)

| Boundary | Status | Notes |
|---|---|---|
| Scan → Store | ✅ Wired | CLI persist in `review-pr`, `scan` |
| Store → IntelligenceContextProvider | ✅ Wired | Copilot, PR gate, API |
| Gen1 Platform → Copilot ContextBuilder | ✅ Wired | Read-only via public API |
| Gen2 Fabric → ContextBuilder | ⚠️ Optional | Loaded when fabric passed |
| Gen3 Learning → ContextBuilder | ✅ Wired | `load_learning_context` |
| Gen3 ← ConversationSnapshot | ✅ Wired | `end_session` produces snapshot |
| Dashboard → Store sync | ⚠️ Partial | `/api/sync-store`; legacy cache path remains |
| Fleet registry → Dashboard | ⚠️ Partial | CLI fleet commands; dashboard fleet view TBD |
| Outcomes webhooks | ❌ Not started | Phase 5+ |
| PolicyEngine → PR gate | ✅ Wired | Team+ profiles |
| AutonomousEngine → Jira | ✅ Wired | `jira_ticket` executor |
| Store read RBAC (TF-3) | ⚠️ Partial | API header RBAC; store reads not gated |

---

## Epic map

| Epic ID | Name | Closes | Est. |
|---|---|---|---|
| **W-E1** | ScanService direct persist | Phase 1.1 | 1 sprint |
| **W-E2** | Dashboard store-only + fleet view | Phase 1.8, 2C.1 | 1 sprint |
| **W-E3** | Orchestrator auto-inject Gen2 fabric | Copilot org context | 0.5 sprint |
| **W-E4** | Outcomes webhooks | Phase 2B.7, Phase 5 prep | 1 sprint |
| **W-E5** | Gen3 scheduled snapshots (cron) | Phase 2B.5 | 0.5 sprint |
| **W-E6** | Store read RBAC (TF-3 complete) | Phase 2A.2 | 1 sprint |

---

## Dependency graph

```mermaid
flowchart LR
    W1[W-E1 ScanService persist]
    W2[W-E2 Dashboard]
    W3[W-E3 Fabric inject]
    W4[W-E4 Outcomes webhooks]
    W5[W-E5 Gen3 cron]
    W6[W-E6 Store RBAC]

    W1 --> W2
    W1 --> W6
    W3 --> W2
    W4 --> W5
    W2 --> P5[P5-E6 Dashboard]
    W1 --> P6[P6-E1 Scale]
```

---

## Data flow contract (frozen)

```mermaid
flowchart TB
    Store[IntelligenceStore]
    Ctx[IntelligenceContextProvider]
    IC[IntelligenceContext]
    G1[EngineeringIntelligencePlatform]
    PR[PlatformResult]
    Mem[RepositoryMemory]
    G2[EngineeringIntelligenceFabric]
    G3[LearningFabric]

    Store --> Ctx --> IC --> G1 --> PR --> Mem
    Mem --> G2
    G2 --> G3
```

Every new surface (IDE, GitHub App, MCP) must call **IntelligenceRuntimeOrchestrator.run()** or follow this chain — never bypass the store.

---

## Sprint W-1 (Weeks 1–2) — ScanService persist (W-E1)

**Goal:** Single write path — every scan through ScanService persists to store.

| Task | Files to touch | Do NOT touch |
|---|---|---|
| Hook `save_scan()` in ScanService after scan completes | `src/venruk/app/scan_service.py` | `intelligence/*` |
| Respect `--no-store` / profile gating | `src/venruk/cli/commands/scan.py` | — |
| Route Orchestrator through ScanService (not duplicate persist) | `src/venruk/app/runtime_orchestrator.py` | — |
| Remove duplicate persist from CLI-only paths where orchestrator owns it | `src/venruk/cli/commands/intelligence.py`, `ci.py` | — |
| Integration test: scan → store → load → analyze deterministic | `tests/unit/app/test_scan_service.py`, new `tests/integration/test_scan_store_wiring.py` | — |

**Exit criteria:**
- `venruk intelligence run` and `venruk scan` both persist via same ScanService path
- Characterization test green
- Gap matrix 1.1 → ✅ Done

**ADR:** None if using existing `save_scan()` public API

---

## Sprint W-2 (Weeks 3–4) — Dashboard store-only + fleet (W-E2, W-E3)

**Goal:** Dashboard reads store + fleet registry only; copilot gets fabric on Team+ automatically.

| Task | Files to touch | Do NOT touch |
|---|---|---|
| Retire legacy cache reads | `src/venruk/dashboard/server.py`, `src/venruk/core/cache.py` (deprecate call sites) | — |
| Consolidate on `/api/sync-store` or direct store read | `src/venruk/dashboard/store_sync.py` | — |
| Fleet health API: summary + stale repos | `src/venruk/dashboard/server.py`, `src/venruk/api/server.py` | `fabric/*` internals |
| Fleet UI panels | `src/venruk/dashboard/web/src/app/page.tsx`, new `FleetHealth.tsx` | — |
| Load fleet registry JSON | `src/venruk/fleet/persistence.py` (r

… _(truncated at 5000 chars)_

```### Template: PHASE5_FINAL_GAP_AUDIT

```markdown
# Phase 5 Final Gap Audit — Reject-First

**Date:** 2026-06-27 (revised — full plan reconciliation)  
**Scope:** Wave C closure **and** cross-check vs `PHASE5_SPRINT_PLAN.md` (P5-1…P5-13) + `GEN1_3_WIRING_SPRINT_PLAN.md`

---

## Scope reconciliation

Phase 5 was delivered in **three implementation waves**, not as a literal 13-sprint execution:

| Wave | Maps to (approx.) | Status |
|---|---|---|
| **Wave A** | P5-1…P5-5 (intelligence pipeline) | ✅ Frozen |
| **Wave B** | P5-6…P5-8 (workspace, dashboard, IDE framework) | ✅ Frozen |
| **Wave C** | Remaining enterprise product layer (workflow, search, runtime, VS Code scaffold) | ✅ Complete |

**Two valid completion definitions:**

| Definition | Verdict | RC1 |
|---|---|---|
| **Wave A + B + C mission** (re-scoped deliverables) | ✅ Complete | **0** |
| **Full original 13-sprint plan** (`PHASE5_SPRINT_PLAN.md`) | ⚠️ ~60–65% code items | **N/A** — see §Open vs full plan |

This document certifies **Wave C RC1 = 0** and honestly lists everything still open against the original 13-sprint plan.

---

## Round 1 — Wave C attempted rejections

| # | Area | Attempt | Resolution | Status |
|---:|---|---|---|---|
| 1 | GitHub App foundation | Missing webhook handler | `integrations/github_app/handler.py` | ✅ |
| 2 | GitHub Checks E2E | No check + comment path | `publish_review_e2e()` | ✅ |
| 3 | GitLab publishing | No live publisher | `publish/gitlab.py` | ✅ |
| 4 | Azure DevOps | No architecture | `publish/azure_devops.py` + renderer | ✅ |
| 5 | Bitbucket | No architecture | `publish/bitbucket.py` + renderer | ✅ |
| 6 | Publish registry | GitHub-only API | `WorkflowPublishRegistry` | ✅ |
| 7 | Code search | Missing | `venruk/search/` | ✅ |
| 8 | Copilot dashboard panel | Missing | `dashboard/copilot_panel.py` | ✅ |
| 9 | Runtime webhooks | Interface only | `integrations/runtime/` live hooks | ✅ |
| 10 | VS Code extension | Missing | `packages/venruk-vscode/` scaffold | ✅ |
| 11 | Large repo validation | Wave B only | Wave C performance + monorepo tests | ✅ |
| 12 | Competitive benchmark | Missing doc | `PHASE5_COMPETITIVE_BENCHMARK.md` | ✅ |
| 13 | Dashboard bypasses scanner | Risk | All widgets via EngineeringWorkspace | ✅ |
| 14 | Duplicate intelligence | Risk | Composition-only; Review single source | ✅ |

---

## Full 13-sprint plan cross-check

Reference: [PHASE5_SPRINT_PLAN.md](../PHASE5_SPRINT_PLAN.md)

| Sprint | Epic | vs full plan | Wave scope | Notes |
|---|---|---|---|---|
| **P5-1** | P5-E8, P5-E1 | ✅ DONE | Wave A | Blueprint, audits, RFC, SLA harness |
| **P5-2** | P5-E1 | ⚠️ PARTIAL | Wave A | SBOM + rule packs done; SBOM license engine + ZAP CI missing |
| **P5-3** | P5-E1, P5-E4 | ⚠️ PARTIAL | Wave A/C | Runtime webhooks done; container signing + deploy→scan correlation missing |
| **P5-4** | P5-E4, P5-E2, P5-E3 | ❌ OPEN | — | DORA export, debt/hotspot UI, k8s inventory feed |
| **P5-5** | P5-E2, P5-E3 | ⚠️ PARTIAL | Wave A/C | Check renderer + workspace search; no Sourcegraph/symbols, weak evidence audit |
| **P5-6** | P5-E5 | ⚠️ PARTIAL | Wave C | Handler + Check publisher; no App manifest/JWT install |
| **P5-7** | P5-E5, P5-E6 | ⚠️ PARTIAL | Wave B/C | Fleet done; install flow + policy admin missing |
| **P5-8** | P5-E6 | ⚠️ PARTIAL | Wave B/C | Copilot panel API; no chat UI, trends/compliance pages, exec mobile |
| **P5-9** | P5-E7 | ⚠️ PARTIAL | Wave B/C | MCP base + VS Code scaffold; no explain/impact/reachability tools or REST parity |
| **P5-10** | P5-E7, P5-E1, P5-E8 | ❌ OPEN | — | JetBrains, inline diagnostics, monorepo CI SLA gate, RFP matrix |
| **P5-11** | P5-E5, P5-E4 | ❌ OPEN | — | Pen test remediation, App rate limits, runtime pilot docs |
| **P5-12** | P5-E4, P5-E3, P5-E8 | ❌ OPEN | — | Golden-path demo, `docs/images/version5_phase5_parity/` |
| **P5-13** | P5-E8 | ⚠️ PARTIAL | Wave C | Final gap audit + certification docs; no `PHASE5_RC_CERTIFICATION_REPORT.md` or governance sign-off |

### Epic rollup (P5-E1…P5-E8)

| Epic | Full plan status | Delivered in waves |
|---|---|---|
| **P5-E1** Static + SBOM | PARTIAL | Rule packs, SBOM CLI ✅; license-on-SBOM, container signing ❌ |
| **P5-E2** Arch UI + search | PARTIAL | Workspace text search ✅; evolution UI, Sourcegraph ❌ |
| **P5-E3** AI review + DORA | PARTIAL | Review + Check renderer ✅; DORA export, full evidence audit ❌ |
| **P5-E4** Runtime bridge | PARTIAL | Webhook ingestion ✅; incident→finding loop, deploy→scan ❌ |
| **P5-E5** GitHub/GitLab App | PARTIAL | Publisher + handler ✅; JWT install, rate limits, enforced merge gate ❌ |
| **P5-E6** Full dashboard | PARTIAL | Fleet + 6 views + copilot panel API ✅; chat, policy admin, trends, mobile ❌ |
| **P5-E7** IDE extensions | PARTIAL | MCP + VS Code scaffold ✅; explain/impact/reachability, JetBrains ❌ |
| **P5-E8** RC certification | PARTIAL | Wave audits + final docs ✅; parity images, pen test, RFP update ❌ |

---

## Gen1–Gen3 wiring cross-check

Reference: [GEN1_3_WIRING_SPRINT_PLAN.md](../GEN1_3_WIRING_SPRINT_PLAN.md)

| Epi

… _(truncated at 5000 chars)_

```
