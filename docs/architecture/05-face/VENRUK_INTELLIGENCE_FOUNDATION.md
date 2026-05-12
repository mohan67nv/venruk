# VENRUK — INTELLIGENCE PLATFORM FOUNDATION SPRINT
## Platform Hardening · SLOs · Real-Time · Enterprise · 5-Year Architecture
## Cursor Composer 2.5 · Run AFTER the Face Definitive sprint is complete

---

## THE NORTH STAR — WHERE VENRUK IS GOING IN 5 YEARS

Before writing a single line of code, understand where this platform is heading. Every architectural decision you make today must be reversible or extensible toward this:

```
2026  Engineering Intelligence Platform
      — Scan, correlate, prioritize, present
      — Face of Venruk live, multi-mode workspace

2027  Real-Time Intelligence Platform
      — Continuous scanning (not batch), live workspace
      — Predictive alerts ("a regression is forming in module X")
      — Cross-surface intelligence (IDE, PR, Slack, workspace unified)

2028  Learning Intelligence Platform
      — Cross-repository patterns (anonymized fleet learnings)
      — Anomaly detection ("this repo's risk trajectory is unusual")
      — Trend forecasting ("at this pace, Wave C completes in 47 days")
      — Engineering Memory (Venruk remembers every decision, ever)

2029  Autonomous Intelligence Platform
      — Auto-fix with human approval workflow
      — Policy-as-code enforcement
      — Decision Records driving future scan behavior
      — Agents that can ask Venruk questions and act on answers

2030  Engineering Operating System
      — Venruk as the intelligence layer every tool plugs into
      — Marketplace of intelligence providers and rule packs
      — Cross-org engineering benchmarks (privacy-preserving)
      — AI-native, agent-first, human-supervised
```

The code you write today must not require a rewrite for 2030's Venruk. It must be event-sourced, schema-versioned, extension-pointed, and AI-augmented-not-AI-dependent.

---

## CONTEXT — WHAT ALREADY EXISTS

The Face sprint implemented the workspace UI. The backend pipeline is complete. This sprint hardens the platform and lays the architectural foundation for 2027-2030.

**Do not touch:**
- Compute plane (scanners, correlation, governance)
- `FaceService` pipeline (fully working)
- `ScanReport v1` schema (law)
- Existing REST endpoints
- Any passing tests

**Read before starting:**
```
src/venruk/app/face_service.py          ← Face pipeline seam
src/venruk/projections/                 ← Projection layer
src/venruk/contracts/                   ← ScanReport + events
src/venruk/store/                       ← Snapshot persistence
src/venruk/dashboard/server.py          ← BFF server
src/venruk/intelligence/trends.py       ← Trend derivation
.venruk/store/snapshots/latest.json     ← Real live data
```

---

## PART 1 — SERVICE LEVEL OBJECTIVES (SLOs)

### 1.1 Define SLOs as code

Create `src/venruk/platform/slo.py` — SLOs are first-class platform objects, not documentation.

```python
# src/venruk/platform/slo.py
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
    metric: str                  # OpenTelemetry metric name
    tier: SLOTier
    target_ms: int               # latency budget in milliseconds
    target_pct: float | None     # percentage target (availability, recall)
    window_days: int             # rolling window for evaluation
    error_budget_pct: float      # % of window allowed to miss target

# Production SLOs — these are commitments, not aspirations
VENRUK_SLOS = [
    SLO("workspace_view_cached",
        "Workspace view API response — cache hit",
        "venruk.api.workspace.view.latency",
        SLOTier.P95, target_ms=200, target_pct=None,
        window_days=7, error_budget_pct=0.5),

    SLO("workspace_view_cold",
        "Workspace view API response — cache miss (full projection)",
        "venruk.api.workspace.view.latency",
        SLOTier.P99, target_ms=2000, target_pct=None,
        window_days=7, error_budget_pct=1.0),

    SLO("pr_comment_delivery",
        "PR comment posted after scan trigger",
        "venruk.pr.comment.delivery.latency",
        SLOTier.P95, target_ms=60_000, target_pct=None,
        window_days=30, error_budget_pct=2.0),

    SLO("scan_small_repo",
        "Scan completion — repo < 10k LOC",
        "venruk.scan.pipeline.latency",
        SLOTier.P95, target_ms=30_000, target_pct=None,
        window_days=30, error_budget_pct=2.0),

    SLO("scan_medium_repo",
        "Scan completion — repo 10k-100k LOC",
        "venruk.scan.pipeline.latency",
        SLOTier.P95, target_ms=120_000, target_pct=None,
        window_days=30, error_budget_pct=2.0),

    SLO("scan_large_repo",
        "Scan completion — repo > 100k LOC",
        "venruk.scan.pipeline.latency",
        SLOTier.P95, target_ms=600_000, target_pct=None,
        window_days=30, error_budget_pct=5.0),

    SLO("api_availability",
        "BFF API availability",
        "venruk.api.availability",
        SLOTier.P99, target_ms=None, target_pct=99.5,
        window_days=30, error_budget_pct=0.5),

    SLO("snapshot_integrity",
        "Snapshot content_hash verification passes",
        "venruk.store.snapshot.integrity",
        SLOTier.P99, target_ms=None, target_pct=100.0,
        window_days=7, error_budget_pct=0.0),   # zero tolerance

    SLO("scanner_recall",
        "OWASP benchmark recall gate",
        "venruk.benchmark.recall",
        SLOTier.P95, target_ms=None, target_pct=60.0,
        window_days=7, error_budget_pct=0.0),    # zero tolerance — PQP gate
]
```

### 1.2 Create `docs/slo.md`

Formalise the SLO document. Include:
- All SLOs defined above in table form
- Error budget concept (remaining budget = `window_duration × error_budget_pct / 100`)
- What happens when error budget is exhausted: freeze feature work, focus on reliability
- Who owns each SLO
- How SLOs are measured (OpenTelemetry → metric names above)
- SLA vs SLO distinction (internal target vs external commitment)
- Planned SLA commitment level for enterprise tier: 99.9% uptime

### 1.3 SLO measurement via OpenTelemetry

OpenTelemetry is already installed (`opentelemetry-bootstrap`, `opentelemetry-instrument` in `.venv/bin/`). Wire it to the SLO definitions.

Create `src/venruk/platform/observability.py`:

```python
# src/venruk/platform/observability.py
from opentelemetry import metrics, trace
from opentelemetry.metrics import Histogram, Counter, Gauge
import time
import functools

tracer = trace.get_tracer("venruk")
meter = metrics.get_meter("venruk")

# Workspace API latency histogram (buckets aligned to SLO targets)
workspace_latency = meter.create_histogram(
    "venruk.api.workspace.view.latency",
    description="Workspace view API latency in ms",
    unit="ms",
    explicit_bucket_boundaries=[50, 100, 200, 500, 1000, 2000, 5000, 10000],
)

scan_latency = meter.create_histogram(
    "venruk.scan.pipeline.latency",
    description="Scan pipeline total latency in ms",
    unit="ms",
)

pr_delivery_latency = meter.create_histogram(
    "venruk.pr.comment.delivery.latency",
    description="PR comment delivery latency in ms",
    unit="ms",
)

error_budget_remaining = meter.create_gauge(
    "venruk.slo.error_budget_remaining",
    description="Remaining error budget as percentage",
    unit="%",
)

def measure_slo(slo_name: str, histogram: Histogram):
    """Decorator that measures latency and records against the named SLO."""
    def decorator(fn):
        @functools.wraps(fn)
        async def async_wrapper(*args, **kwargs):
            start = time.monotonic()
            try:
                return await fn(*args, **kwargs)
            finally:
                elapsed_ms = (time.monotonic() - start) * 1000
                histogram.record(elapsed_ms, {"slo": slo_name})
        return async_wrapper
    return decorator
```

Apply `@measure_slo` to:
- `GET /api/workspace/view/{kind}` → `workspace_latency`
- Scan pipeline entry point → `scan_latency`
- PR comment delivery → `pr_delivery_latency`

### 1.4 SLO CI gate

Add to CI (`.github/workflows/venruk-check.yml`):

```yaml
- name: SLO definition validation
  run: python -c "
    from src.venruk.platform.slo import VENRUK_SLOS
    assert len(VENRUK_SLOS) >= 9, 'SLOs must be defined'
    for slo in VENRUK_SLOS:
        assert slo.name and slo.metric and slo.window_days > 0
    print(f'OK: {len(VENRUK_SLOS)} SLOs validated')
  "
```

### 1.5 SLO dashboard widget in the workspace

Create an `SLOStatusWidget` for the Platform workspace view. Shows:
- Each SLO with current status (green/yellow/red)
- Error budget remaining (30-day rolling)
- Last 7-day trend
- "Reliability" section header in Platform Mode

The widget consumes data from `GET /api/workspace/platform-health` (new endpoint — see Part 4 for BFF additions).

---

## PART 2 — REAL-TIME INTELLIGENCE INFRASTRUCTURE

### 2.1 Server-Sent Events (SSE) for live scan status

Add to `src/venruk/dashboard/server.py`:

```python
# New SSE endpoint — scan events stream
GET /api/workspace/events/scan          → SSE stream of scan lifecycle events
GET /api/workspace/events/workspace     → SSE stream of workspace invalidation events
```

Event payload schema (add to `src/venruk/contracts/events.py`):

```python
@dataclass(frozen=True)
class ScanEvent:
    event_type: Literal[
        "scan.started",
        "scan.stage.completed",   # enrichment, graph, risk
        "scan.completed",
        "scan.failed",
        "snapshot.persisted",
        "workspace.invalidated",
        "projection.rebuilt",
        "pr.comment.posted",
    ]
    scan_id: str
    repo_id: str
    tenant_id: str
    timestamp: str           # ISO 8601
    stage: str | None        # for stage.completed events
    progress_pct: float | None   # 0-100
    metadata: dict[str, str]
```

### 2.2 React hook for real-time scan status

Create `src/venruk/dashboard/web/src/hooks/useScanStatus.ts`:

```typescript
interface ScanStatus {
  state: 'idle' | 'scanning' | 'completed' | 'failed';
  stage: string | null;           // "enrichment", "graph", "risk"
  progressPct: number | null;
  scanId: string | null;
  startedAt: string | null;
  completedAt: string | null;
  error: string | null;
}

function useScanStatus(repoId: string): ScanStatus {
  // Subscribe to GET /api/workspace/events/scan via EventSource
  // Maintain state machine: idle → scanning (stages) → completed/failed
  // On completed: invalidate all workspace query cache entries
  // On failed: show error recovery UI
}
```

### 2.3 WorkspaceLiveBar component

Add to the workspace header (always visible):

```
┌──────────────────────────────────────────────────────────────────┐
│  [Venruk] venruk    ·    Last scan: 14 min ago    ·  ● Live      │
│           dev       ·    [▶ Scan now]                            │
└──────────────────────────────────────────────────────────────────┘
```

States:
- **Idle:** "Last scan: 14 min ago · [Scan now]"
- **Scanning:** "Scanning... [Enrichment ████░░ 60%] · [Cancel]" (progress bar)
- **Completed:** "Scan complete — workspace updated · [View changes]"  
- **Failed:** "Scan failed · [Retry] · [View logs]"
- **Stale:** "Data is 2h old — [Scan now]" (when snapshot age > configurable threshold)

### 2.4 Stale data badge

Every workspace view must show a stale data indicator when the snapshot age exceeds thresholds:

```typescript
const STALE_THRESHOLDS = {
  warn: 60 * 60 * 1000,       // 1 hour  → yellow badge "Stale"
  error: 24 * 60 * 60 * 1000, // 24 hours → red badge "Very stale"
};
```

The badge appears in the view header next to the view title:
- Green: "As of 14 minutes ago"
- Yellow: "⚠ Stale — as of 3 hours ago"
- Red: "⛔ Very stale — as of 2 days ago — [Scan now]"

### 2.5 Scan history and comparison

Add to the workspace sidebar:
- Recent scan history list (last 10 scans with timestamp, duration, finding delta)
- "Compare with..." action that opens a diff view between any two snapshots
- The diff view consumes the existing `DiffEngine` via `GET /api/workspace/diff?base={scan_id}&head={scan_id}`

Add BFF endpoint:
```
GET /api/workspace/scans               → list of scan history items
GET /api/workspace/diff?base=X&head=Y → DiffResult from workspace/diff.py
```

---

## PART 3 — MISSING WORKSPACE STATES (FACE SPRINT GAPS)

### 3.1 Empty repository state (never scanned)

When a repository has no scan history, the workspace must show a helpful onboarding state:

```
┌──────────────────────────────────────────────┐
│                                              │
│   🔍  No scans yet for this repository      │
│                                              │
│   Run your first scan to get engineering    │
│   intelligence.                              │
│                                              │
│   [▶ Run first scan]                        │
│   [📖 Quick start guide]                    │
│                                              │
│   Or run from CLI:                          │
│   $ venruk scan                             │
│                                             │
└──────────────────────────────────────────────┘
```

This state must be handled in every workspace view. Not blank space — an onboarding guide.

### 3.2 Panel-level error recovery

When `/api/workspace/view/{kind}` partially fails (some widgets succeed, some fail), each widget must handle its own error state independently. A failing CorrelationWidget must not blank the entire Engineering Mode.

```typescript
interface PanelErrorBoundaryProps {
  panelName: string;
  onRetry: () => void;
  children: React.ReactNode;
}

// Each panel wrapped in its own error boundary with retry
// Failed panel shows: "⚠ {panelName} unavailable · [Retry]"
// Other panels continue rendering normally
```

### 3.3 Multi-repo context switching

If the user has scanned multiple repos (detectable from scan history API), add a repo switcher to the sidebar:

- Dropdown showing repos with scan recency indicator
- Switching repos changes the `?repo=` query param and invalidates all workspace queries
- Recently switched repos remembered in localStorage

### 3.4 Keyboard shortcut system

Power users — staff engineers, platform engineers — should never need to touch the mouse for common navigation. Implement a GitHub-style shortcut system:

```typescript
const KEYBOARD_SHORTCUTS = {
  'g e': 'Navigate to Engineering view',
  'g x': 'Navigate to Executive view',
  'g s': 'Navigate to Security view',
  'g p': 'Navigate to Platform view',
  'g f': 'Navigate to Fleet view',
  'g r': 'Navigate to Repository view',
  'g c': 'Navigate to Compliance view',
  'g t': 'Navigate to Trends view',
  'g b': 'Navigate to Benchmarks view',
  '?':   'Open keyboard shortcut help',
  's':   'Trigger scan (with confirmation)',
  'd':   'Toggle density (cycle summary → standard → forensic)',
  'p':   'Toggle profile (cycle developer → lead → executive)',
  '/':   'Focus workspace search',
  'Escape': 'Close any open panel or modal',
};
```

A `useKeyboardShortcuts` hook implements this. A `?` keypress shows the shortcut reference sheet as a modal.

### 3.5 Command palette (⌘K / Ctrl+K)

A command palette gives power users access to all workspace actions without navigating:

```
┌────────────────────────────────────────────────────────────┐
│  ⌘  Type a command or search...                            │
├────────────────────────────────────────────────────────────┤
│  → Go to Engineering view                                  │
│  → Go to Security view                                     │
│  → Trigger scan                                            │
│  → Compare with previous scan                              │
│  → Export ScanReport (JSON)                               │
│  → Export PDF report                                       │
│  → Switch to executive profile                             │
│  → Switch to forensic density                              │
│  → Open scan history                                       │
└────────────────────────────────────────────────────────────┘
```

Actions in the palette dispatch to the same handlers used by the UI — no duplicated logic.

---

## PART 4 — ENTERPRISE HARDENING

### 4.1 API rate limiting

Add to `src/venruk/dashboard/server.py` using `slowapi` or equivalent:

```python
# Rate limits per tenant (not per IP — multi-tenant SaaS)
RATE_LIMITS = {
    "/api/workspace/view/{kind}":     "100/minute",
    "/api/workspace/report":          "20/minute",
    "/api/workspace/events/scan":     "10/minute",  # SSE connections
    "POST /api/workspace/scan":       "5/minute",   # scan trigger
}

# Headers on every response:
# X-RateLimit-Limit: 100
# X-RateLimit-Remaining: 87
# X-RateLimit-Reset: 1735689600
```

When rate limit exceeded, return RFC 9457 Problem Details:
```json
{
  "type": "https://venruk.com/errors/rate-limit-exceeded",
  "title": "Rate limit exceeded",
  "status": 429,
  "detail": "100 requests per minute allowed. Try again in 13 seconds.",
  "retry_after": 13
}
```

### 4.2 Workspace access audit trail

Every workspace view load should be recorded in the audit trail (already exists at `.venruk/store/audit.jsonl`). Extend `src/venruk/trust/audit.py`:

```python
@dataclass(frozen=True)
class WorkspaceAccessEvent:
    event_type: Literal["workspace.view.accessed", "scan_report.exported", "scan.triggered"]
    actor: str              # user or service account
    tenant_id: str
    repo_id: str
    view_kind: str | None
    export_format: str | None   # json, pdf, sarif
    ip_address: str | None
    user_agent: str | None
    timestamp: str
```

Every `GET /api/workspace/view/{kind}` and every `GET /api/workspace/report` writes an audit entry. This is required for SOC2 compliance.

### 4.3 Data retention configuration

Create `src/venruk/platform/retention.py`:

```python
@dataclass(frozen=True)
class RetentionPolicy:
    """
    Snapshot retention policy. Configurable per installation tier.
    Default: keep last 30 snapshots, or 90 days, whichever is less.
    Enterprise: configurable up to 2 years.
    """
    max_snapshots: int = 30         # max snapshots to keep per repo
    max_days: int = 90              # max days to retain
    archive_after_days: int = 30    # move to cold storage after N days
    delete_after_days: int = 90     # delete (or archive to WORM) after N days

DEFAULT_POLICY = RetentionPolicy()

ENTERPRISE_POLICY = RetentionPolicy(
    max_snapshots=1000,
    max_days=730,          # 2 years
    archive_after_days=90,
    delete_after_days=730,
)
```

Add a retention enforcement job that runs on scan completion and enforces the active policy.

### 4.4 Fail-open CI integration pattern

Document and implement the fail-open pattern for CI integrations. When Venruk is unavailable, CI gates should **not block deployments**.

Create `src/venruk/integrations/ci_gateway.py`:

```python
class CIGateway:
    """
    Fail-open: if Venruk is unreachable, CI gates pass (don't block deploys).
    Fail-closed: if Venruk is reachable and finds a critical violation, gates fail.
    
    This matches how security tools should behave in CI:
    - The tool failing (network, timeout) should not stop shipping
    - The tool succeeding and finding a blocker should stop shipping
    
    Timeout: 30 seconds. If BFF unreachable within 30s, CI gate exits 0 (pass).
    """
    
    async def evaluate_gate(self, repo_id: str, profile: str) -> GateResult:
        try:
            result = await asyncio.wait_for(
                self._fetch_gate_status(repo_id, profile),
                timeout=30.0
            )
            return result
        except (asyncio.TimeoutError, ConnectionError):
            return GateResult(
                passed=True,           # fail-open
                reason="Venruk unreachable — gate bypassed",
                exit_code=0,
                blocking_findings=0,
            )
```

Add this to CI integration docs and the GitHub Action wrapper.

### 4.5 GDPR data export (right to access / right to erasure)

For EU customers, implement a data export endpoint. Add to BFF:

```
GET  /api/admin/export/tenant/{tenant_id}    → full data export (ZIP)
DELETE /api/admin/purge/tenant/{tenant_id}   → full data purge (GDPR erasure)
```

The export includes: all snapshots, all scan events, all audit logs, all trend data, for the tenant. The purge deletes all of the above permanently and returns a certificate of deletion.

These endpoints require `org:admin` scope.

### 4.6 Snapshot signing (compliance export integrity)

For auditors receiving ScanReport exports, add optional GPG signing:

```python
# src/venruk/contracts/signing.py
class ScanReportSigner:
    """
    Optionally signs ScanReport exports with a platform key.
    Enables auditors to verify report integrity and chain of custody.
    
    Usage:
    - Set VENRUK_SIGNING_KEY_PATH in environment
    - GET /api/workspace/report?signed=true → signed bundle
    - Bundle contains: report.json + report.json.sig + signing_cert.pem
    """
```

---

## PART 5 — NOTIFICATION AND ALERTING SYSTEM

### 5.1 Notification architecture

Create `src/venruk/platform/notifications.py`:

```python
class NotificationChannel(Enum):
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    IN_APP = "in_app"       # workspace notification bell

@dataclass(frozen=True)
class NotificationRule:
    """
    A rule that triggers a notification when a condition is met.
    Example: "notify via Slack when a new Critical reachable finding is introduced"
    """
    trigger: NotificationTrigger
    channels: tuple[NotificationChannel, ...]
    audience: tuple[str, ...]   # user IDs, emails, Slack channels
    profile: ReportProfile      # controls what detail level goes in the notification
    rate_limit: str             # "1/hour", "1/day" — prevent spam

class NotificationTrigger(Enum):
    SCAN_COMPLETED = "scan.completed"
    NEW_CRITICAL_FINDING = "finding.critical.introduced"
    REGRESSION = "finding.regressed"
    SLO_BREACH = "slo.breached"
    POLICY_VIOLATION = "policy.violated"
    RECALL_REGRESSION = "benchmark.recall.regression"
    SCAN_FAILED = "scan.failed"
    STALE_DATA = "snapshot.stale"            # configurable threshold
    WEEKLY_BRIEF = "brief.weekly"            # scheduled
```

### 5.2 In-app notification centre

Add a notification bell to the workspace header:

```
[Venruk] venruk  ·  Last scan: 14 min ago  ·  🔔 3  ·  ● Live
```

On click, shows a notification drawer:

```
┌─────────────────────────────────────────────────────────────┐
│  Notifications                                    [Mark all read]
├─────────────────────────────────────────────────────────────┤
│  🔴 New critical finding introduced in payment/checkout.py  │
│     2 minutes ago · [View finding]                          │
│                                                             │
│  ⚠  Scan recall regressed to 58% (gate: 60%)              │
│     1 hour ago · [View benchmarks]                          │
│                                                             │
│  ✓  Scan completed — 3 findings fixed, 1 introduced        │
│     3 hours ago · [View diff]                               │
└─────────────────────────────────────────────────────────────┘
```

Notifications delivered via the existing SSE stream (`/api/workspace/events/workspace`).

### 5.3 Webhook system

Allow customers to subscribe to Venruk events via webhooks. Add to BFF:

```
POST /api/webhooks                       → register webhook endpoint
GET  /api/webhooks                       → list registered webhooks
DELETE /api/webhooks/{webhook_id}        → remove webhook
GET  /api/webhooks/{webhook_id}/logs     → delivery history
```

Webhook payload: same structure as `ScanEvent` above. Signed with HMAC-SHA256. Retried on failure with exponential backoff (3 attempts, 1s / 10s / 60s).

### 5.4 Scheduled Weekly Engineering Brief

A scheduled job (configurable: weekly on Monday morning) sends an engineering brief via email or Slack:

```
Subject: Venruk Weekly Brief — venruk repo — Week of Jun 28

Repository health: ↑ Improving (+4 points, now 78/100)
Critical risks: 2 (▼ down from 3 last week)
Technical debt: 3,663 issues (▼ -281 this week)
Top recommendation: Auto-fix 1,840 lint issues (XS effort, high ROI)

[Open full workspace] [View trends] [Scan now]
```

The brief is generated by `EngineeringBriefService` (already built) and rendered for email using an HTML template. Profile = `lead` for the weekly brief. No CVEs, no rule IDs. Engineering language, not security jargon.

---

## PART 6 — FORWARD-LOOKING ARCHITECTURE HOOKS (5-YEAR FOUNDATION)

These are NOT implementations. They are **extension points** — stubs, interfaces, and documented hooks that make future capabilities possible without architectural surgery.

### 6.1 Engineering Memory (Gen5 hook)

Create `src/venruk/intelligence/memory/__init__.py` with stubs:

```python
"""
Engineering Memory — Gen5 capability stub.

When implemented, Memory allows Venruk to:
- Remember that a finding was marked as FP by @engineer on 2026-03-15
- Remember that "we accepted this risk because we're deprecating this module in Q3"
- Remember that this pattern has been auto-fixed 23 times across the fleet
- Learn from fleet-wide patterns to improve prioritization

Today: stubs that hook into Decision Queue and Recommendation Center
Gen5: full implementation with vector storage and semantic recall

EXTENSION POINTS (do not modify without updating this contract):
- EngineeringMemoryStore: add_memory(finding_id, decision, context, actor)
- EngineeringMemoryQuery: recall(finding_fingerprint) → MemoryRecord | None
- DecisionQueue: calls recall() to enrich recommendations with history
"""

class EngineeeringMemoryStore:
    """Stub — always returns None until Gen5 implements storage."""
    async def add_memory(self, finding_id: str, decision: str,
                         context: str, actor: str) -> None:
        pass   # Gen5: write to vector store

class EngineeringMemoryQuery:
    """Stub — always returns None until Gen5 implements retrieval."""
    async def recall(self, finding_fingerprint: str) -> "MemoryRecord | None":
        return None  # Gen5: semantic search over decision history
```

Every Decision Queue item should include a `memory_context` field (None today, populated in Gen5).

### 6.2 Business Impact Attribution (foundation layer)

Create `src/venruk/intelligence/business_impact.py`:

```python
"""
Business Impact Attribution — connects engineering findings to business outcomes.

Today: rule-based estimates (reachable critical = $X/day exposure estimate)
2027: ML model trained on actual breach costs and remediation times
2028: connected to customer's own business metrics via integration

The architecture is the same — just the accuracy of the estimate improves.
"""

@dataclass(frozen=True)
class BusinessImpact:
    severity: Literal["critical", "high", "medium", "low"]
    reachable: bool
    estimated_exposure: str          # "High" / "Medium" / "Low" — not a dollar amount yet
    remediation_effort: str          # "XS" / "S" / "M" / "L" — same as Decision Queue
    business_context: str            # "Payment module — customer data at risk"
    confidence: Literal["high", "medium", "low"]
    methodology: str                 # "heuristic-v1" today, "model-v3" in 2028

def estimate_business_impact(finding: FindingRecord, workspace: EngineeringWorkspace) -> BusinessImpact:
    """
    Rule-based today:
    - Reachable critical in auth/payment/session module → High exposure
    - Unreachable finding → Low exposure regardless of CVSS
    
    2028: replaced by ML model that learns from fleet data.
    Interface is stable; implementation evolves.
    """
```

Every finding in Executive Mode shows `BusinessImpact.estimated_exposure` instead of CVSS scores. CTOs see business risk, not security jargon.

### 6.3 Predictive Trend Engine

Create `src/venruk/intelligence/forecasting.py`:

```python
"""
Trend forecasting — predicts future engineering state from current trajectory.

Today: linear regression on last N snapshots (simple, explainable)
2028: ARIMA or LSTM on longer time series
2030: causal model that accounts for sprint capacity, team events, code velocity

The interface is stable regardless of which model runs underneath.
"""

@dataclass(frozen=True)
class TrendForecast:
    metric: str                      # "lint_total", "reachable_critical", "health_score"
    current_value: float
    projected_value_30d: float
    projected_value_90d: float
    trend_direction: Literal["improving", "stable", "degrading"]
    days_to_target: int | None       # None if target unreachable at current pace
    target_value: float | None       # the configured milestone target
    confidence: Literal["high", "medium", "low"]
    methodology: str                 # "linear-regression-v1"

def forecast_metric(metric: str, history: list[float],
                    target: float | None) -> TrendForecast:
    """Simple linear regression on last 30 data points."""
```

In the workspace:
- Trends view shows "At current pace, MRP-06 milestone (2,500 issues) reached in ~47 days"
- Health trend shows "Projected health score in 30 days: 84 (+6)"
- Risk trend shows "Reachable critical findings trending down — projected 1 in 30 days"

### 6.4 Feedback Loop Architecture

Create `src/venruk/platform/feedback.py`:

```python
"""
Feedback loop — when engineers act on recommendations, Venruk learns.

Today: records decisions (FP, accepted risk, fixed, suppressed)
       and adjusts prioritization heuristics.
2028: ML model trained on fleet feedback to improve recommendation quality.
2030: finding fingerprints that consistently get marked FP are flagged for rule review.

This is the learning infrastructure. The learning models attach here.
"""

class FindingFeedback:
    """
    Records when an engineer acts on a finding recommendation.
    This is the training data for future recommendation quality.
    """
    async def record(
        self,
        finding_id: str,
        action: Literal["fixed", "suppressed", "accepted_risk", "marked_fp", "deferred"],
        actor: str,
        reason: str,
        scan_report_id: str,
        recommendation_rank: int,   # what position was it in the queue?
        time_to_action_hours: float, # how long did it take?
    ) -> None:
        # Today: write to audit.jsonl
        # 2028: also update recommendation model training data
```

Every "Mark as FP", "Accept risk", "Fixed", and "Suppress" action in the workspace calls `FindingFeedback.record()`. The data accumulates. The ML training data is being collected now.

### 6.5 AI Brief Architecture (Gen6 hook)

The Engineering Brief today is deterministic (rule-computed). In Gen6, an AI provider augments it. The architecture must support both without changing the consumer.

Create `src/venruk/intelligence/brief.py` extension point:

```python
class BriefProvider(Protocol):
    """
    The brief can be computed deterministically or AI-augmented.
    The workspace never knows which — it just gets a BriefResult.
    """
    async def generate(
        self,
        workspace: EngineeringWorkspace,
        profile: ReportProfile,
    ) -> BriefResult:
        ...

class DeterministicBriefProvider:
    """Current implementation — always available, always explainable."""
    async def generate(self, workspace, profile) -> BriefResult:
        # Rule-based narrative from workspace fields
        ...

class AIAugmentedBriefProvider:
    """
    Gen6 implementation — uses LLM to generate more natural narrative.
    
    Contract:
    - Every sentence cites at least one evidence_ref from the snapshot
    - Confidence score attached to every AI claim
    - Falls back to DeterministicBriefProvider if AI is unavailable
    - Model identity logged with the brief (which model, which version)
    - Never invents findings — only summarises what exists in the workspace
    """
    async def generate(self, workspace, profile) -> BriefResult:
        # Gen6: call AI provider
        # Today: not implemented, raises NotImplementedError
        raise NotImplementedError("Gen6 capability — AI provider not configured")
```

The `FaceService` uses dependency injection to select the provider. Today: `DeterministicBriefProvider`. Gen6: `AIAugmentedBriefProvider` where configured.

### 6.6 Plugin Marketplace Extension Points

The architecture already has plugin extension points in `src/venruk/plugins/`. Extend them for the marketplace vision:

Create `src/venruk/platform/marketplace.py`:

```python
"""
Marketplace foundation — Phase 6 capability.

Today: documents extension points, no UI
Phase 6: plugin registry, discovery, installation
Gen8: third-party intelligence providers, rule packs, surface plugins

Extension points that must remain stable:
- ScannerPlugin: contributes findings to IntelligenceSnapshot
- IntelligenceServicePlugin: contributes derived intelligence
- ProjectionPlugin: contributes view types and widgets
- SurfacePlugin: contributes new output surfaces
"""

class PluginManifest:
    """Metadata for any plugin type."""
    name: str
    version: str
    author: str
    description: str
    plugin_type: Literal["scanner", "intelligence", "projection", "surface"]
    capability_id: str    # Phase 6: capability pack reference
    venruk_min_version: str
    venruk_max_version: str | None
```

---

## PART 7 — SEARCH AND DISCOVERABILITY

### 7.1 Workspace search

Add a search interface accessible via `/` keyboard shortcut:

```
┌─────────────────────────────────────────────────────────────┐
│  🔍  Search findings, recommendations, files...             │
├─────────────────────────────────────────────────────────────┤
│  Recent searches:                                           │
│  → sql injection in payment/                               │
│  → unowned modules                                         │
│  → recommendation: auto-fix                                │
│                                                             │
│  Quick filters:                                             │
│  [Critical reachable]  [Unowned]  [Auto-fixable]           │
│  [This sprint]  [Regressed]                                │
└─────────────────────────────────────────────────────────────┘
```

Search calls: `GET /api/workspace/search?q={query}&kind={finding|recommendation|file|owner}`

The search index is built from the existing IntelligenceSnapshot — no separate search infrastructure needed at this scale. Full-text search with simple relevance scoring.

### 7.2 Advanced filtering per view

Every workspace view with a list of items (findings, recommendations, fleet repos) must support filtering:

- Filter by severity (critical / high / medium / low)
- Filter by reachability (confirmed / inferred / unknown)
- Filter by owner (team or individual)
- Filter by category (OWASP category, rule family)
- Filter by auto-fixable (yes/no)
- Sort by: risk score, reachability, effort, confidence, recency

Filters are URL-addressable (`?filter_severity=critical&filter_reachable=confirmed`) and shareable as links.

---

## PART 8 — DEVELOPER EXPERIENCE POLISH

### 8.1 Onboarding flow

For new installations (no scans yet), implement a guided onboarding:

```
Step 1: Welcome — what is Venruk and what it will tell you
Step 2: Run your first scan (animated, with progress)
Step 3: Explore the Engineering Brief (tutorial overlay)
Step 4: Understand the Decision Queue (tooltip walkthrough)
Step 5: Set your profile (developer vs lead vs executive)
```

One-time per user, dismissable, skippable.

### 8.2 Deep linking and shareable views

Every workspace state is shareable as a URL:

```
# Share the security view, forensic density, filtered to critical reachable
/workspace/security?profile=developer&density=forensic&filter_severity=critical&filter_reachable=confirmed

# Share a specific recommendation
/workspace/engineering?recommendation={recommendation_id}

# Share a finding drill-down
/workspace/engineering?finding={finding_id}

# Share the diff between two scans
/workspace/diff?base={scan_id}&head={scan_id}
```

When Manu shares a link with a team member, they open the exact same view. No "go to security view, then filter by critical, then scroll to..." instructions.

### 8.3 Export from workspace

Every workspace view has an export button:

```
[Export ▾]
├── Export as PDF
├── Export as JSON (ScanReport v1)
├── Export as SARIF
├── Copy link to this view
└── Download findings CSV
```

Export calls the existing `ScanReport` contract. The workspace UI does not generate the export — it requests it from `GET /api/workspace/report?format={pdf|json|sarif|csv}`.

---

## PART 9 — ACCESSIBILITY AND PERFORMANCE

### 9.1 Accessibility contract (WCAG 2.2 AA)

Every workspace view must meet these requirements:

- All interactive elements have accessible names (ARIA labels)
- All severity indicators use colour + symbol + text (no colour-only encoding)
- Focus ring visible on all focusable elements
- Keyboard navigation reaches all interactive elements
- Screen reader announcements on dynamic content updates
- Minimum 4.5:1 contrast ratio for all text (including charts)
- No motion without `prefers-reduced-motion` guard
- Error messages associated with their form fields

Add to CI: `axe-core` accessibility check on all workspace views.

### 9.2 Performance budget

| Metric | Target | Measurement |
|---|---|---|
| Time to first meaningful content | < 1.5s | Lighthouse |
| Time to interactive (workspace usable) | < 3s | Lighthouse |
| Mode switch (data pre-loaded) | < 300ms | Custom metric |
| Skeleton visible | < 100ms from route change | Custom metric |
| Layout shift after skeleton | 0px | CLS = 0 |
| Mode bundle size | < 150kB gzipped | Bundle analysis |
| Widget re-render on profile switch | < 50ms | React profiler |

Add to CI: Lighthouse CI with budget enforcement.

### 9.3 Offline support (progressive enhancement)

When the user loses network connectivity:
- Show last cached workspace data with "Offline — showing data from {timestamp}" banner
- Disable scan trigger button with tooltip "Scanning requires connectivity"
- Queue any user actions (filter changes, preference updates) for sync on reconnect
- Do not show blank screens on network loss

Use `next/cache` for static assets + TanStack Query's offline persistence.

---

## PART 10 — NEW BFF ENDPOINTS NEEDED

Add these to `src/venruk/dashboard/server.py`:

```
# Real-time (SSE)
GET  /api/workspace/events/scan              → SSE: scan lifecycle events
GET  /api/workspace/events/workspace         → SSE: workspace/notification events

# Scan management
GET  /api/workspace/scans                    → scan history list
POST /api/workspace/scan                     → trigger scan (async)
DELETE /api/workspace/scan/{scan_id}         → cancel in-progress scan

# Diff
GET  /api/workspace/diff                     → ?base={scan_id}&head={scan_id}

# Search
GET  /api/workspace/search                   → ?q=&kind=

# Platform health (for SLO widget)
GET  /api/workspace/platform-health          → SLO status, error budgets

# Notifications
GET  /api/workspace/notifications            → recent notifications
PATCH /api/workspace/notifications/{id}/read → mark read
PATCH /api/workspace/notifications/read-all  → mark all read

# Webhooks
POST   /api/webhooks                         → register
GET    /api/webhooks                         → list
DELETE /api/webhooks/{webhook_id}            → remove
GET    /api/webhooks/{webhook_id}/logs       → delivery history

# Admin (requires org:admin scope)
GET    /api/admin/export/tenant/{tenant_id}  → full data export
DELETE /api/admin/purge/tenant/{tenant_id}   → GDPR erasure
```

For each new endpoint: add to the existing FastAPI server, add to OpenAPI spec (auto-generated), add rate limits, add audit logging.

---

## PHASE STRUCTURE

### Phase 1 — SLOs and Observability · STOP

- `src/venruk/platform/slo.py` (SLO definitions as code)
- `src/venruk/platform/observability.py` (OpenTelemetry instrumentation)
- `docs/slo.md` (formal SLO document)
- `@measure_slo` applied to critical paths
- SLO CI validation gate
- SLO status widget (shell only — data from Phase 3)

**Gate: SLOs defined, measured, documented. Manu reviews.**

### Phase 2 — Real-Time Infrastructure · STOP

- SSE endpoints for scan events and workspace events
- `useScanStatus` hook
- `WorkspaceLiveBar` component (states: idle/scanning/completed/failed/stale)
- Stale data badge in all views
- Scan history list and comparison UI
- Panel-level error boundaries with retry

**Gate: Demo a real scan in progress showing live progress bar → completion → workspace refresh.**

### Phase 3 — Missing Workspace States · STOP

- Empty repository onboarding flow
- Multi-repo context switcher
- Keyboard shortcut system (`g e`, `g s`, `?`, `s`, `d`, `p`)
- Command palette (⌘K)
- Deep-link shareable URLs for all views
- Export button on every view

**Gate: Complete navigation tour using only keyboard. Zero mouse required.**

### Phase 4 — Enterprise Hardening · STOP

- API rate limiting with RFC 9457 error responses
- Workspace access audit trail
- Data retention policy and enforcement job
- Fail-open CI integration pattern documented + implemented
- GDPR data export + purge endpoints
- Snapshot signing (optional, configurable)

**Gate: Compliance review — audit trail shows every workspace access. Export endpoint produces verifiable archive.**

### Phase 5 — Notification System · STOP

- In-app notification centre
- `useScanStatus` extended with notification bell
- Webhook registration API
- Scheduled weekly engineering brief job
- Notification rule configuration

**Gate: End-to-end demo: scan completes → in-app notification → webhook fired → email delivered.**

### Phase 6 — Future Architecture Hooks

- Engineering Memory stubs (`src/venruk/intelligence/memory/`)
- Business Impact Attribution (`business_impact.py`)
- Predictive Trend Engine (`forecasting.py`) — live forecasts in Trends view
- Feedback Loop architecture (`platform/feedback.py`)
- AI Brief extension point (`brief.py` with protocol + two providers)
- Plugin Marketplace manifest (`platform/marketplace.py`)

**Gate: Trends view shows "At current pace, milestone reached in N days." Feedback is recorded when a recommendation is acted on.**

### Phase 7 — Search, Accessibility, Performance · FINAL

- Workspace search (full-text across findings, recommendations, files)
- Advanced filtering in all list views
- WCAG 2.2 AA audit (axe-core CI)
- Lighthouse CI with budget enforcement
- Offline support / graceful degradation
- Architecture tests (`test_*_green.py` / `test_*_red.py` naming)
- Final product review (5 personas, all views, all features)

---

## TEST NAMING CONVENTION

Follow the existing codebase convention throughout:
- `test_slo_definitions_green.py` — SLO constants validate
- `test_slo_definitions_red.py` — intentional failures for TDD
- `test_notification_delivery_green.py`
- `test_webhook_signing_green.py`
- etc.

Never `test_slo.py` — always `test_slo_definitions_green.py` and `_red.py`.

---

## SUCCESS CRITERIA

### SLOs
- [ ] `VENRUK_SLOS` defined in code — 9+ SLOs
- [ ] OpenTelemetry measuring all critical paths
- [ ] `docs/slo.md` exists with all SLOs documented
- [ ] SLO CI validation gate passing

### Real-Time
- [ ] Scan-in-progress shows live progress bar in WorkspaceLiveBar
- [ ] Scan completion refreshes workspace without page reload
- [ ] Stale data badge visible when snapshot age > 1 hour
- [ ] SSE connection recovers gracefully on network interruption

### Enterprise
- [ ] All BFF endpoints have rate limits with RFC 9457 errors
- [ ] Every workspace view load recorded in audit trail
- [ ] Retention policy enforced on scan completion
- [ ] Fail-open CI pattern documented and tested
- [ ] GDPR export produces complete, verifiable archive

### Forward-Looking
- [ ] Engineering Memory stubs exist with documented extension points
- [ ] Business Impact visible in Executive Mode (estimated_exposure)
- [ ] Trends view shows "At current pace, target in N days"
- [ ] AI Brief extension point exists (DeterministicBriefProvider default)
- [ ] Feedback recorded when recommendation action taken

### Product
- [ ] Zero mouse required for complete workspace navigation
- [ ] Every workspace state is a shareable URL
- [ ] Workspace search returns relevant results in < 200ms
- [ ] WCAG 2.2 AA passes (axe-core CI green)
- [ ] Lighthouse performance budget passes in CI

---

## ANTI-PATTERNS — NEVER

- ❌ SLOs defined only in documentation — they must be code
- ❌ Rate limiting per IP instead of per tenant (breaks multi-tenant)
- ❌ AI Brief that invents findings not in the snapshot
- ❌ Feedback collected but not persisted (training data is valuable)
- ❌ Business impact as a dollar amount (too uncertain — use exposure level)
- ❌ Polling for scan status instead of SSE (polling is N × unnecessary requests)
- ❌ Blank screen on network loss (use cached data with stale indicator)
- ❌ Export that calls the Python scan engine directly (use ScanReport contract)
- ❌ Webhook without HMAC signing (security requirement)
- ❌ Audit log that is mutable (append-only is a compliance requirement)

---

*This sprint builds the operational foundation that turns Venruk from an engineering intelligence tool into an enterprise-grade platform capable of carrying 100,000 engineering organisations through the next decade. The 5-year architecture hooks built here mean that Gen5 through Gen9 extend the platform — they do not replace it.*
