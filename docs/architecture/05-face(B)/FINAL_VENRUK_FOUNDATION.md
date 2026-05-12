# VENRUK FOUNDATION — SESSION 2 OF 3
## Platform Hardening · SLOs · Enterprise · Storage · Security · Real-Time
## Cursor Composer 2.5 · Run AFTER Face Sprint is reviewed and stable
## India team can run this in parallel with Face Sprint (backend only, no frontend conflicts)

---

## WHAT THIS SPRINT IS

The Face Sprint built the workspace UI. This sprint hardens the platform beneath it.

**This sprint is backend-only.** It does not touch the widget system, the rendering engine, or the Next.js app. Zero frontend conflicts with the Face Sprint.

**Do not touch:**
- Compute plane (scanners, correlation, governance)
- FaceService pipeline
- ScanReport v1 schema
- Existing REST endpoints (add to them; don't change them)
- Any passing tests

**Read before starting:**
```
src/venruk/app/face_service.py
src/venruk/projections/
src/venruk/contracts/
src/venruk/store/
src/venruk/dashboard/server.py
src/venruk/intelligence/trends.py
src/venruk/trust/
migrations/
.venruk/store/snapshots/latest.json
```

---

## PART 1 — SERVICE LEVEL OBJECTIVES (SLOs as code)

SLOs are first-class platform objects. Not documentation. Not aspirations. Code.

### 1.1 Create `src/venruk/platform/slo.py`

```python
from dataclasses import dataclass
from enum import Enum

class SLOTier(Enum):
    P50 = "p50"
    P95 = "p95"
    P99 = "p99"

@dataclass(frozen=True)
class SLO:
    name: str
    description: str
    metric: str           # OpenTelemetry metric name
    tier: SLOTier
    target_ms: int | None
    target_pct: float | None
    window_days: int
    error_budget_pct: float

VENRUK_SLOS = [
    SLO("workspace_view_cached",
        "Workspace view API — cache hit",
        "venruk.api.workspace.view.latency",
        SLOTier.P95, target_ms=200, target_pct=None, window_days=7, error_budget_pct=0.5),

    SLO("workspace_view_cold",
        "Workspace view API — cache miss",
        "venruk.api.workspace.view.latency",
        SLOTier.P99, target_ms=2000, target_pct=None, window_days=7, error_budget_pct=1.0),

    SLO("diff_computation",
        "DiffEngine.compute for repos up to 100k LOC",
        "venruk.workspace.diff.latency",
        SLOTier.P95, target_ms=5000, target_pct=None, window_days=30, error_budget_pct=2.0),

    SLO("pr_comment_delivery",
        "PR comment posted after scan trigger",
        "venruk.pr.comment.delivery.latency",
        SLOTier.P95, target_ms=60_000, target_pct=None, window_days=30, error_budget_pct=2.0),

    SLO("scan_small_repo",
        "Scan completion — repo < 10k LOC",
        "venruk.scan.pipeline.latency",
        SLOTier.P95, target_ms=30_000, target_pct=None, window_days=30, error_budget_pct=2.0),

    SLO("scan_medium_repo",
        "Scan completion — 10k-100k LOC",
        "venruk.scan.pipeline.latency",
        SLOTier.P95, target_ms=120_000, target_pct=None, window_days=30, error_budget_pct=2.0),

    SLO("scan_large_repo",
        "Scan completion — > 100k LOC",
        "venruk.scan.pipeline.latency",
        SLOTier.P95, target_ms=600_000, target_pct=None, window_days=30, error_budget_pct=5.0),

    SLO("sarif_export",
        "SARIF export for repos up to 10k findings",
        "venruk.export.sarif.latency",
        SLOTier.P95, target_ms=10_000, target_pct=None, window_days=30, error_budget_pct=2.0),

    SLO("fleet_portfolio_summary",
        "Fleet portfolio summary read (materialized)",
        "venruk.fleet.portfolio.latency",
        SLOTier.P95, target_ms=200, target_pct=None, window_days=7, error_budget_pct=1.0),

    SLO("api_availability",
        "BFF API availability",
        "venruk.api.availability",
        SLOTier.P99, target_ms=None, target_pct=99.5, window_days=30, error_budget_pct=0.5),

    SLO("snapshot_integrity",
        "Snapshot content_hash verification",
        "venruk.store.snapshot.integrity",
        SLOTier.P99, target_ms=None, target_pct=100.0, window_days=7, error_budget_pct=0.0),  # zero tolerance

    SLO("scanner_recall",
        "OWASP benchmark recall gate",
        "venruk.benchmark.recall",
        SLOTier.P95, target_ms=None, target_pct=60.0, window_days=7, error_budget_pct=0.0),   # zero tolerance
]
```

### 1.2 Create `docs/slo.md`

Formal document containing:
- All SLOs in table form
- Error budget formula: `remaining = window_days × 86400 × (error_budget_pct / 100) seconds`
- Policy: when error budget exhausted → freeze feature work, reliability sprint
- SLO owners per domain
- SLA tier commitments (enterprise tier: 99.9% uptime SLA, backed by these SLOs)
- How to measure (OpenTelemetry metric names above)

### 1.3 Create `src/venruk/platform/observability.py`

OpenTelemetry is already installed. Wire it.

```python
from opentelemetry import metrics, trace
from opentelemetry.metrics import Histogram, Gauge
import time, functools

tracer = trace.get_tracer("venruk")
meter  = metrics.get_meter("venruk")

workspace_latency = meter.create_histogram(
    "venruk.api.workspace.view.latency", unit="ms",
    explicit_bucket_boundaries=[50, 100, 200, 500, 1000, 2000, 5000, 10000],
)
scan_latency         = meter.create_histogram("venruk.scan.pipeline.latency", unit="ms")
pr_delivery_latency  = meter.create_histogram("venruk.pr.comment.delivery.latency", unit="ms")
diff_latency         = meter.create_histogram("venruk.workspace.diff.latency", unit="ms")
sarif_export_latency = meter.create_histogram("venruk.export.sarif.latency", unit="ms")
error_budget_gauge   = meter.create_gauge("venruk.slo.error_budget_remaining", unit="%")

def measure_slo(slo_name: str, histogram: Histogram):
    def decorator(fn):
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            start = time.monotonic()
            try:
                return await fn(*args, **kwargs)
            finally:
                histogram.record((time.monotonic() - start) * 1000, {"slo": slo_name})
        return wrapper
    return decorator
```

Apply `@measure_slo` to:
- `GET /api/workspace/view/{kind}` → `workspace_latency`
- `GET /api/workspace/diff` → `diff_latency`
- Scan pipeline entry → `scan_latency`
- PR comment delivery → `pr_delivery_latency`
- SARIF export → `sarif_export_latency`

### 1.4 Platform observability metrics (scan quality and integrity)

Extend `observability.py` with platform self-monitoring:

```python
# Scan integrity metrics — Venruk monitoring its own quality
scan_success_rate    = meter.create_gauge("venruk.scan.success_rate")     # by scanner, language
findings_count_delta = meter.create_gauge("venruk.findings.count_delta")  # sudden 10x = regression
coverage_regression  = meter.create_gauge("venruk.scan.coverage_pct")    # files scanned vs expected

# Finding quality metrics
false_positive_rate  = meter.create_gauge("venruk.findings.fp_rate")     # from FP suppression transitions
precision_trend_30d  = meter.create_gauge("venruk.findings.precision_30d") # per rule_id

# Snapshot integrity
content_hash_verify  = meter.create_gauge("venruk.snapshot.hash_ok")     # periodic re-hash
snapshot_read_p99    = meter.create_histogram("venruk.snapshot.read.latency", unit="ms")
deser_error_rate     = meter.create_gauge("venruk.snapshot.deser_errors")

# API quality
api_error_rate       = meter.create_gauge("venruk.api.error_rate")       # per tenant, per endpoint
```

Add a scheduled job (daily) that re-verifies content hashes of recent snapshots and logs any mismatch as a critical alert.

### 1.5 SLO CI validation gate

```yaml
# In CI (add to venruk-check.yml):
- name: SLO definition validation
  run: |
    python -c "
    from src.venruk.platform.slo import VENRUK_SLOS
    assert len(VENRUK_SLOS) >= 12, f'Expected 12+ SLOs, got {len(VENRUK_SLOS)}'
    for slo in VENRUK_SLOS:
        assert slo.name and slo.metric and slo.window_days > 0
        assert slo.target_ms is not None or slo.target_pct is not None
    print(f'OK: {len(VENRUK_SLOS)} SLOs validated')
    "
```

---

## PART 2 — STORAGE TIERS

The snapshot store must be tiered. Design the abstraction now so hot/warm/cold is a configuration change, not an architecture change.

```python
# src/venruk/store/tiers.py

class StorageTier(Enum):
    HOT      = "hot"       # latest snapshot + active findings
    WARM     = "warm"      # full snapshots + finding history
    COLD     = "cold"      # archived snapshots
    ANALYTICS = "analytics" # aggregated timeseries

TIER_CONFIG = {
    StorageTier.HOT:      {"backend": "redis",    "retention_days": 7},
    StorageTier.WARM:     {"backend": "s3",        "retention_days": 90},
    StorageTier.COLD:     {"backend": "s3_gz",     "retention_days": None},  # configurable
    StorageTier.ANALYTICS:{"backend": "parquet",   "retention_days": None},  # indefinite
}
```

**What lives in each tier:**
- Hot: latest snapshot per repo + active (open) findings. Redis or equivalent. Read latency < 10ms.
- Warm: full snapshots + full finding history. S3-compatible (IONOS Object Storage in dev, R2 in prod). Read latency < 500ms.
- Cold: archived snapshots, compressed. Same S3-compatible storage, compressed. Read latency < 5s acceptable.
- Analytics: aggregated timeseries metrics (org health, fleet trends). Parquet files or ClickHouse. Never queried in real-time per-scan.

**Storage abstraction (already partially exists in `src/venruk/store/`):**

```python
class StorageProvider(Protocol):
    async def write_snapshot(self, snapshot: IntelligenceSnapshot, tier: StorageTier) -> None: ...
    async def read_snapshot(self, snapshot_id: str) -> IntelligenceSnapshot | None: ...
    async def list_snapshots(self, repo_id: str, limit: int) -> list[SnapshotSummary]: ...
    async def archive_to_cold(self, snapshot_id: str) -> None: ...
```

Verify what exists in `src/venruk/store/`. Extend with `StorageTier` awareness. Do not rewrite what exists.

### 2.1 Incremental analysis fields

These fields already exist in the IntelligenceSnapshot model (verify in `src/venruk/contracts/`):

```python
snapshot.parent_snapshot_id: str | None   # previous snapshot — enables delta computation
snapshot.changed_paths: tuple[str, ...] | None  # files changed in this scan
```

If these fields do not exist, add them now. They are required for incremental PR scans and `venruk watch` in the 2031 Sprint.

**How incremental analysis uses them:**
- PR scan: only files in `changed_paths` are rescanned
- Unchanged findings: inherited from parent snapshot with `from_parent: True`
- At 10,000 repos: PR scans complete in seconds, not minutes
- At 10k repos × 10 PRs/day = 100k incremental scans/day — manageable

---

## PART 3 — ENTERPRISE HARDENING

### 3.1 API contracts (apply to all endpoints in `dashboard/server.py`)

These rules must be applied to every existing endpoint and all new endpoints:

```
Pagination:   Cursor-based. Max 100 per page.
              Never offset. cursor=<opaque_token>, next_cursor in response.
              For finding lists > 1000: stream as NDJSON if Accept: application/x-ndjson

Headers:      Content-Type: application/json; charset=utf-8
              X-Content-Hash: sha256:{hash}  (on all scan report responses)
              X-RateLimit-Remaining: {n}
              X-RateLimit-Reset: {unix_timestamp}

Versioning:   /v1/ prefix on all new endpoints. /v2/ for breaking changes.
              No query-parameter versioning ever.

Auth:         Bearer token with tenant_id claim
              Every endpoint validates token's tenant_id === resource.tenant_id
              Cross-tenant access → 403 + audit log entry

Errors:       RFC 9457 Problem Details:
              {type, title, status, detail, instance}
              type: "https://venruk.com/errors/{error-code}"
              Never expose stack traces or internal field names
```

### 3.2 Auth scopes

Add to the JWT/RBAC system in `src/venruk/trust/`:

```python
class Scope(str, Enum):
    REPO_READ       = "repo:read"       # view scan results, findings, workspace views
    REPO_WRITE      = "repo:write"      # trigger scans, update finding states
    REPO_EXPORT     = "repo:export"     # generate ScanReport, SARIF, PDF
    ORG_READ        = "org:read"        # view portfolio summary, fleet health
    ORG_ADMIN       = "org:admin"       # manage team members, policies, integrations
    COMPLIANCE_READ = "compliance:read" # access compliance exports and audit trails
```

RBAC: roles map to scope sets. Enterprise tier: custom role definitions at org level.

### 3.3 Rate limiting (per-tenant, per-endpoint — never per-IP)

```python
# src/venruk/platform/rate_limit.py

RATE_LIMITS: dict[str, str] = {
    "GET /api/workspace/view/{kind}":    "100/minute",
    "GET /api/workspace/report":         "20/minute",
    "GET /api/workspace/events/scan":    "10/minute",   # SSE connections
    "POST /api/workspace/scan":          "5/minute",    # scan trigger
    "GET /api/workspace/search":         "60/minute",
    "GET /api/admin/*":                  "10/minute",
}

# Response on 429: RFC 9457 Problem Details
{
    "type": "https://venruk.com/errors/rate-limit-exceeded",
    "title": "Rate limit exceeded",
    "status": 429,
    "detail": "100 requests per minute allowed. Try again in {n} seconds.",
    "retry_after": n
}
```

### 3.4 Data residency (P0 — not deferred)

This is a compliance requirement, not a nice-to-have. Implement before any data is stored.

```python
# In IntelligenceSnapshot (add if not already present):
data_residency: Literal["eu", "us", "apac", "other"]

# In org configuration:
@dataclass(frozen=True)
class OrgDataPolicy:
    org_id: str
    allowed_residencies: frozenset[str]  # e.g., frozenset({"eu"})
    
# Storage layer enforcement:
class StorageProvider:
    def write_snapshot(self, snapshot: IntelligenceSnapshot, org_policy: OrgDataPolicy) -> None:
        if snapshot.data_residency not in org_policy.allowed_residencies:
            raise DataResidencyViolationError(
                f"Snapshot residency={snapshot.data_residency} "
                f"not allowed by org policy={org_policy.allowed_residencies}"
            )
        # Violation is a hard error, not a soft warning
        # EU-tagged snapshots NEVER persist to non-EU storage
```

### 3.5 Encryption at rest

IntelligenceSnapshots contain code structure, vulnerability locations, architecture patterns, and reachability chains. This is highly sensitive. Encrypt it.

```python
# src/venruk/store/encryption.py

class EncryptionTier(Enum):
    STANDARD   = "standard"    # AES-256-GCM, platform-managed keys, per-tenant DEK
    ENTERPRISE = "enterprise"  # BYOK — customer provides KEK
    AIR_GAPPED = "air_gapped"  # Customer-managed key in HSM, never leaves customer env

# Key hierarchy:
# Platform Master Key (HSM)
#   → Tenant Key Encryption Key (KEK)  [one per tenant]
#   → Snapshot Data Encryption Key (DEK)  [one per snapshot or per day]
#   → Encrypted snapshot bytes

class SnapshotEncryptor:
    """
    AES-256-GCM. GCM provides both confidentiality and integrity.
    NEVER uses ECB. NEVER reuses nonces.
    """
    def encrypt(self, plaintext: bytes, dek: bytes) -> tuple[bytes, bytes]: ...
        # returns: (ciphertext, nonce)
        # nonce is random per encryption, stored with ciphertext
    
    def decrypt(self, ciphertext: bytes, nonce: bytes, dek: bytes) -> bytes: ...

# Operator access control:
# Platform engineers CANNOT read raw snapshots without break-glass procedure
# Break-glass accesses logged immutably and notified to tenant (email + audit)
# Customer code NEVER appears in plaintext in platform logs or error traces
# NEVER log snapshot content in debug output, even partial content

# Key rotation:
# DEK rotation: triggered by tenant, re-wraps data with new DEK (async, background)
# KEK rotation: annual minimum, or on security event
# Master key rotation: controlled event, requires dual approval
```

### 3.6 Audit trail (append-only, immutable)

```python
# src/venruk/trust/audit.py — extend what exists

@dataclass(frozen=True)
class WorkspaceAccessEvent:
    """Every workspace view load is logged."""
    event_type: Literal["workspace.view.accessed", "scan_report.exported",
                         "scan.triggered", "finding.transition", "break_glass.accessed"]
    actor: str
    tenant_id: str
    repo_id: str
    view_kind: str | None
    export_format: str | None
    ip_address: str | None  # hashed for EU compliance
    user_agent: str | None
    timestamp: str

# Audit log rules:
# - Append-only: no update, no delete
# - Tenant-scoped: tenant A cannot see tenant B's audit log
# - Exportable: JSON / CSV via /api/admin/audit-log (org:admin scope)
# - Retention: minimum 1 year
```

### 3.7 Compliance export

```python
# ScanReport with profile=compliance includes:
compliance_extras = {
    "content_hash": "sha256:{hash}",          # integrity verification
    "gpg_signature": "...",                    # optional, for enterprise SLAs
    "control_mapping": [
        {
            "finding_id": "...",
            "applies_to_controls": ["SOC2-CC6.1", "ISO27001-A.14.2", "PCI-DSS-6.3.2"]
        }
    ],
    "suppression_audit": [
        {
            "finding_id": "...",
            "decision": "accepted_risk",
            "actor": "...",
            "reason": "...",
            "timestamp": "..."
        }
    ]
}
```

Compliance exports can be ingested by GRC platforms via SARIF or structured JSON.

### 3.8 Fail-open CI integration

When Venruk is unavailable, CI gates must NOT block deployments.

```python
# src/venruk/integrations/ci_gateway.py

class CIGateway:
    """
    Fail-open: Venruk unreachable → CI gate exits 0 (pass).
    Fail-closed: Venruk reachable AND finds blocker → CI gate exits 1 (fail).
    Timeout: 30 seconds.
    """
    async def evaluate_gate(self, repo_id: str, profile: str) -> GateResult:
        try:
            result = await asyncio.wait_for(
                self._fetch_gate_status(repo_id, profile),
                timeout=30.0
            )
            return result
        except (asyncio.TimeoutError, ConnectionError) as e:
            return GateResult(
                passed=True,               # fail-open
                reason="Venruk unreachable — gate bypassed",
                exit_code=0,
                blocking_findings=0,
                bypassed=True,
                bypass_reason=str(e),
            )
```

---

## PART 4 — REAL-TIME INFRASTRUCTURE

### 4.1 Server-Sent Events (SSE)

```python
# Add to src/venruk/dashboard/server.py

GET /api/workspace/events/scan       # SSE: scan lifecycle events
GET /api/workspace/events/workspace  # SSE: workspace invalidation + notifications
```

```python
@dataclass(frozen=True)
class ScanEvent:
    event_type: Literal[
        "scan.started", "scan.stage.completed", "scan.completed",
        "scan.failed", "snapshot.persisted", "workspace.invalidated",
        "projection.rebuilt", "pr.comment.posted",
    ]
    scan_id: str
    repo_id: str
    tenant_id: str
    timestamp: str
    stage: str | None
    progress_pct: float | None
    metadata: dict[str, str]
```

**Why SSE over WebSockets:** SSE is unidirectional (server→client), works through HTTP/2, requires no upgrade handshake, and is trivially resumable. For scan progress updates, SSE is the right primitive.

### 4.2 Scan management endpoints

```
GET    /api/workspace/scans                → scan history list (cursor-paginated)
POST   /api/workspace/scan                 → trigger scan (async, returns scan_id)
DELETE /api/workspace/scan/{scan_id}       → cancel in-progress scan
GET    /api/workspace/diff                 → ?base={scan_id}&head={scan_id} → DiffResult
```

### 4.3 Stale data policy

All cached workspace data must carry staleness metadata:

```python
@dataclass(frozen=True)
class StaleDataPolicy:
    warn_after_seconds:  int = 3600   # 1 hour → ⚠ yellow badge
    error_after_seconds: int = 86400  # 24 hours → ⛔ red badge

# Every /api/workspace/view/{kind} response includes:
{
    "data_freshness": {
        "computed_at": "ISO 8601",
        "age_seconds": 1847,
        "status": "warn"  # fresh | warn | stale
    }
}
```

---

## PART 5 — FLEET MATERIALIZATION EVENT MODEL

At N > 1,000 repositories, no query can fan-out to N live computations.

### 5.1 Event-driven materialization (not polling)

```python
# src/venruk/fleet/materializer.py

class FleetMaterializationWorker:
    """
    Triggered by ScanCompleted events. Updates materialized views.
    Never triggered by API request (that would be polling).
    """
    async def on_scan_completed(self, event: ScanCompletedEvent) -> None:
        # 1. Upsert repo-level summary in materialized_repo_summaries table
        # 2. Invalidate org portfolio summary for this org
        # 3. Schedule org recompute (debounced 30s to batch burst completions)
        # 4. Write materialization_lag_ms metric to observability

@dataclass(frozen=True)
class MaterializedRepoSummary:
    """
    One row per repo. Updated async after each scan.
    Read latency < 100ms from this table.
    """
    org_id: str
    repo_id: str
    computed_at: str
    status: Literal["current", "stale", "error"]
    error: str | None
    staleness_policy: str  # "warn_after_2h|error_after_24h"
    health_score: float
    critical_count: int
    trend_7d: float
    last_scan_id: str
```

### 5.2 Failure isolation

If one repo's scan fails, only that repo is marked stale. Others are unaffected:

```python
async def on_scan_failed(self, event: ScanFailedEvent) -> None:
    await self.db.upsert_repo_summary(MaterializedRepoSummary(
        repo_id=event.repo_id,
        status="stale",
        error=event.error_message,
        # other repos unaffected
    ))
    # Fleet dashboard shows ⚠ stale indicator on this repo only
```

### 5.3 Fan-out limits

```python
FAN_OUT_LIMITS = {
    "single_job":   1_000,   # ≤1k repos: one materialization job
    "sharded":     10_000,   # ≤10k repos: 10 workers × 100-repo batches
    "olap":    float("inf"), # >10k repos: OLAP warehouse query replaces in-memory
}
```

### 5.4 Fleet portfolio summary endpoint

```
GET /api/workspace/fleet/summary   → p95 < 200ms (materialized, never computed live)

Response:
{
    "computed_at": "...",
    "repo_count": 127,
    "critical_count": 3,
    "stale_repos": 2,
    "trend_7d": -0.08,
    "health_score": 81.4
}
```

---

## PART 6 — NOTIFICATION AND ALERTING

### 6.1 Notification endpoints

```
GET  /api/workspace/notifications               → recent notifications (cursor-paginated)
PATCH /api/workspace/notifications/{id}/read   → mark read
PATCH /api/workspace/notifications/read-all    → mark all read
```

### 6.2 Webhook system

```
POST   /api/webhooks                            → register webhook (requires repo:write)
GET    /api/webhooks                            → list webhooks
DELETE /api/webhooks/{webhook_id}              → remove webhook
GET    /api/webhooks/{webhook_id}/logs         → delivery history (cursor-paginated)
```

Webhook security:
- HMAC-SHA256 signed: `X-Venruk-Signature: sha256={hmac}`
- Secret set at registration, not retrievable after
- Retry on failure: 3 attempts, exponential backoff (1s, 10s, 60s)
- Delivery log retained for 30 days

### 6.3 Notification triggers

```python
class NotificationTrigger(Enum):
    SCAN_COMPLETED         = "scan.completed"
    NEW_CRITICAL_FINDING   = "finding.critical.introduced"
    REGRESSION             = "finding.regressed"
    SLO_BREACH             = "slo.breached"
    POLICY_VIOLATION       = "policy.violated"
    SCAN_FAILED            = "scan.failed"
    STALE_DATA             = "snapshot.stale"
    RECALL_REGRESSION      = "benchmark.recall.regression"
```

---

## PART 7 — ADMIN ENDPOINTS

```
# Requires org:admin scope
GET    /api/admin/export/tenant/{tenant_id}  → full data export (ZIP: snapshots + audit + trends)
DELETE /api/admin/purge/tenant/{tenant_id}   → GDPR erasure (permanent, returns deletion certificate)
GET    /api/admin/audit-log                  → audit trail (cursor-paginated, 100/page max)
```

The GDPR purge:
1. Deletes all snapshots, findings, decisions, audit logs for the tenant
2. Returns a signed deletion certificate with timestamp
3. Is irreversible — Manu must approve this endpoint being called
4. Is logged to an immutable cross-tenant audit log (for legal compliance)

---

## PART 8 — FUTURE ARCHITECTURE HOOKS

Create these stubs now. They cost nothing to add and prevent architectural surgery later.

### 8.1 `src/venruk/intelligence/memory/__init__.py`

```python
"""
Engineering Memory — Gen5 capability.

When implemented: Venruk remembers every decision on every finding.
Today: stubs that hook into Decision Queue and Recommendation Center.
Gen5: full implementation with pgvector and semantic recall.

Extension points:
- add_memory(finding_id, decision, context, actor) → None
- recall(finding_fingerprint) → MemoryRecord | None
"""

class EngineeringMemoryStore:
    async def add_memory(self, finding_id: str, decision: str,
                         context: str, actor: str) -> None:
        pass  # Gen5: write to pgvector store

class EngineeringMemoryQuery:
    async def recall(self, finding_fingerprint: str) -> "MemoryRecord | None":
        return None  # Gen5: semantic search over decision history
```

### 8.2 `src/venruk/intelligence/business_impact.py`

```python
"""
Business Impact Attribution — connects findings to estimated business exposure.

Today: rule-based heuristic (reachable critical = High exposure estimate).
Gen6: ML model trained on fleet outcomes.
"""

class ExposureLevel(Enum):
    HIGH   = "high"
    MEDIUM = "medium"
    LOW    = "low"

@dataclass(frozen=True)
class BusinessImpact:
    finding_id: str
    exposure_level: ExposureLevel     # never a dollar amount — too uncertain
    blast_radius_context: str         # "Payment module, customer data at risk"
    fix_roi_estimate: float           # relative score, not dollars
    confidence: Literal["high", "medium", "low"]
    methodology: str                  # "heuristic-v1"
```

### 8.3 `src/venruk/intelligence/forecasting.py`

```python
"""
Predictive Trend Engine — extrapolates from current trajectory.

Today: linear regression on last 30 data points.
Gen9: ARIMA/LSTM on longer time series with causal models.
"""

@dataclass(frozen=True)
class TrendForecast:
    metric: str
    current_value: float
    projected_30d: float
    projected_90d: float
    trend_direction: Literal["improving", "stable", "degrading"]
    days_to_target: int | None
    target_value: float | None
    confidence: Literal["high", "medium", "low"]
    methodology: str  # "linear-regression-v1"
```

### 8.4 `src/venruk/platform/feedback.py`

```python
"""
Feedback Loop — records engineer decisions as training data.

Every "mark as FP", "accept risk", "fixed", "suppress" calls record().
The data accumulates. Gen9's learning models train on it.
"""

class FindingFeedback:
    async def record(
        self,
        finding_id: str,
        action: Literal["fixed", "suppressed", "accepted_risk", "marked_fp", "deferred"],
        actor: str,
        reason: str,
        recommendation_rank: int,   # what position in Decision Queue was it?
        time_to_action_hours: float,
    ) -> None:
        # Write to audit log today
        # Gen9: also update recommendation model training data
```

### 8.5 AI Brief extension point

```python
# src/venruk/intelligence/brief.py

class BriefProvider(Protocol):
    async def generate(
        self, workspace: EngineeringWorkspace, profile: ReportProfile
    ) -> BriefResult: ...

class DeterministicBriefProvider:
    """Current implementation — rule-based, always available, always explainable."""
    async def generate(self, workspace, profile) -> BriefResult: ...

class AIAugmentedBriefProvider:
    """
    Gen6 implementation.
    Contract:
    - Every sentence cites ≥1 evidence_ref from the snapshot
    - Confidence score on every AI claim
    - Falls back to DeterministicBriefProvider if AI unavailable
    - Model identity logged with the brief
    - NEVER invents findings not in the snapshot
    """
    async def generate(self, workspace, profile) -> BriefResult:
        raise NotImplementedError("Gen6 — AI provider not configured")
```

---

## PART 9 — SEARCH AND WORKSPACE UX

### 9.1 Search endpoint

```
GET /api/workspace/search
    ?q={query}
    &kind={finding|recommendation|file|owner}
    &cursor={token}
```

Full-text search built from IntelligenceSnapshot. No separate search infrastructure needed at this scale. Simple relevance scoring. Cursor-paginated, max 100 results per page.

### 9.2 Keyboard shortcuts

```python
KEYBOARD_SHORTCUTS = {
    "g e": "Navigate to Engineering mode",
    "g x": "Navigate to Executive mode",
    "g s": "Navigate to Security mode",
    "g p": "Navigate to Platform mode",
    "g f": "Navigate to Fleet mode",
    "g r": "Navigate to Repository mode",
    "g c": "Navigate to Compliance mode",
    "g t": "Navigate to Trends mode",
    "g b": "Navigate to Benchmarks mode",
    "?":   "Open keyboard shortcut help",
    "s":   "Trigger scan (with confirmation dialog)",
    "d":   "Cycle density: summary → standard → forensic",
    "p":   "Cycle profile: developer → lead → executive",
    "/":   "Focus search",
    "Escape": "Close any open panel or modal",
}
```

Command palette (⌘K / Ctrl+K): quick access to all actions.

---

## TESTING CONTRACT — PERFORMANCE GATES AS BUILD FAILURES

Performance tests that fail the build if breached:

```python
# tests/performance/test_slo_gates_green.py

def test_workspace_view_cache_miss_p99():
    """Build fails if workspace view (cache miss) > 1000ms p99."""
    latencies = measure_latency("GET /api/workspace/view/engineering", n=100, cache=False)
    assert percentile(latencies, 99) < 1000, f"SLO breach: p99={percentile(latencies,99)}ms"

def test_diff_computation_p95():
    """Build fails if DiffEngine.compute > 5000ms p95 on 100k LOC repo."""
    latencies = measure_diff_latency(fixture="large_repo_100k_loc", n=50)
    assert percentile(latencies, 95) < 5000

def test_pr_comment_e2e_p95():
    """Build fails if scan → PR comment > 60000ms p95."""

def test_sarif_export_p95():
    """Build fails if SARIF export for 10k findings > 10000ms p95."""
```

Adversarial tests (quarterly, not every build):

```python
# tests/performance/test_adversarial_green.py  (run separately, not in main CI)

def test_large_finding_set():
    """100,000 findings in one snapshot — projection layer paginates correctly."""

def test_fleet_materialization():
    """50,000 repos in one org — fleet materialization holds."""

def test_snapshot_store_failure():
    """Snapshot store unavailable — API serves stale data gracefully with correct headers."""

def test_schema_migration_midstream():
    """Schema migration mid-deployment — downgrade adapter works correctly."""
```

---

## PHASE STRUCTURE

### Phase 1 — SLOs and Observability · STOP

- `src/venruk/platform/slo.py` (12+ SLOs as code)
- `src/venruk/platform/observability.py` (OTel instrumentation)
- `docs/slo.md` (formal document)
- `@measure_slo` applied to all critical paths
- Platform self-monitoring metrics
- SLO CI validation gate green

**Gate: SLOs defined, measured, CI gate green. Manu reviews.**

### Phase 2 — Storage and Incremental Analysis · STOP

- Storage tier abstraction (`StorageTier`, `StorageProvider`)
- `parent_snapshot_id` + `changed_paths` on IntelligenceSnapshot
- `data_residency` field (P0 — hard enforcement at write time)
- Encryption at rest (`SnapshotEncryptor`, key hierarchy)
- Operator access controls (break-glass procedure)

**Gate: Write a snapshot with `data_residency="eu"`. Attempt to write it to a non-EU store. Must hard-fail.**

### Phase 3 — Enterprise Hardening · STOP

- Auth scopes applied to all endpoints
- Rate limiting (per-tenant) with RFC 9457 responses
- Workspace access audit trail (append-only)
- Compliance export (X-Content-Hash, control mapping, suppression audit)
- GDPR export + purge endpoints
- Fail-open CI integration

**Gate: Audit trail shows every workspace access. Compliance export validates against schema.**

### Phase 4 — Real-Time + Fleet Materialization · STOP

- SSE endpoints for scan events
- Scan management endpoints
- Stale data policy enforcement
- Fleet materialization event model (event-driven, debounced)
- Failure isolation (one repo failing doesn't affect others)
- Fan-out limits

**Gate: Demo: scan completes → SSE event fires → workspace updates → materialized fleet summary updated.**

### Phase 5 — Notifications + Search + Webhooks · STOP

- Notification system (triggers, delivery, in-app bell)
- HMAC-signed webhook system with delivery retry
- Workspace search endpoint
- Keyboard shortcuts and command palette
- Scheduled weekly engineering brief job

**Gate: Scan completes → notification fires → webhook delivered → search returns relevant results.**

### Phase 6 — Future Hooks + Testing + Polish · FINAL

- Engineering Memory stubs
- Business Impact Attribution stubs
- Predictive Trend Engine stubs
- Feedback Loop architecture
- AI Brief extension point (DeterministicBriefProvider default)
- Performance gate tests (fail-build)
- Adversarial test suite (separate CI job, quarterly)
- `docs/slo.md` reviewed and signed off
- All existing tests pass

**Gate: Performance gate tests green. Forecasting shows "At current pace, target in N days." Feedback is recorded on every recommendation action.**

---

## TEST NAMING CONVENTION

```
tests/platform/test_slo_definitions_green.py
tests/platform/test_slo_definitions_red.py
tests/storage/test_data_residency_green.py
tests/storage/test_data_residency_red.py
tests/enterprise/test_audit_trail_green.py
tests/enterprise/test_encryption_green.py
tests/fleet/test_materialization_green.py
tests/fleet/test_failure_isolation_green.py
tests/performance/test_slo_gates_green.py
```

---

## SUCCESS CRITERIA

- [ ] 12+ SLOs defined as code, CI validation gate green
- [ ] OpenTelemetry measuring all critical paths
- [ ] Storage tiers abstracted (Hot/Warm/Cold/Analytics)
- [ ] `parent_snapshot_id` + `changed_paths` on IntelligenceSnapshot
- [ ] `data_residency` field enforced at storage write time (hard error, not warning)
- [ ] AES-256-GCM encryption on snapshots, break-glass procedure documented
- [ ] All auth scopes applied to endpoints
- [ ] Rate limiting per-tenant with RFC 9457 errors
- [ ] Audit trail append-only, every workspace access logged
- [ ] Compliance export: X-Content-Hash, control mapping, suppression audit
- [ ] GDPR export + purge endpoints working
- [ ] Fail-open CI integration tested
- [ ] SSE scan events firing correctly
- [ ] Fleet materialization event-driven, failure-isolated, fan-out limited
- [ ] Fleet portfolio summary p95 < 200ms (materialized)
- [ ] Notification system end-to-end working
- [ ] HMAC-signed webhooks with delivery retry
- [ ] Search returning results < 200ms
- [ ] All future hooks stubbed with documented extension points
- [ ] Performance gate tests passing as CI build failures
- [ ] All existing tests still pass

---

## ANTI-PATTERNS — NEVER

- ❌ SLOs in documentation only — must be code
- ❌ Rate limiting per-IP (breaks multi-tenancy)
- ❌ Polling for scan status (use SSE)
- ❌ Fan-out queries to N live repos (use materialized views)
- ❌ Mutable audit log (append-only is a compliance requirement)
- ❌ Storing derived objects (health scores, rankings) as persistent truth
- ❌ Dollar amounts for business impact (too uncertain — use exposure level)
- ❌ Webhook without HMAC signing
- ❌ data_residency as a soft warning (must be a hard storage error)
- ❌ AI Brief that invents findings not in the snapshot

---

*This sprint makes Venruk enterprise-grade. Every engineering organisation with compliance requirements, EU data residency, or security-conscious procurement will evaluate these features before signing a contract. Build them now, not when the first enterprise deal arrives.*
