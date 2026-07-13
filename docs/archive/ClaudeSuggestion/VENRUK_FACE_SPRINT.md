# VENRUK FACE — Sprint Implementation Specification

**Audience:** Cursor Composer (implementation agent)
**Author:** Architecture review (Claude + Cursor reviewer convergence, signed off by Manu)
**Status:** Locked design contract. Do not deviate without an ADR.
**Sprint:** Pre–Wave B design + foundational implementation (MRP-05 → MRP-08)
**Anti-goal:** Tech debt. Every shortcut is rejected.

---

## 0. MISSION

You are building the **Face of Venruk** — the canonical data architecture and surface layer that will represent Venruk to every user, every customer, every agent, and every auditor for the next ten years.

You are **not** redesigning the scan engine. You are **not** rewriting correlation. You are **not** touching the frozen platform constitution.

You are building the layers above the scan engine that turn engineering intelligence into decisions, on every surface, from a single source of truth.

The product north star: **Engineering Intelligence, not metrics. Decisions, not dashboards.**

The engineering north star: **One canonical persisted truth. Versioned external contracts. Strict layer rules. Zero presentation logic in the domain. Zero domain logic in the surfaces.**

---

## 1. HARD CONSTRAINTS — READ BEFORE ANY CODE

These are non-negotiable. Violating any of them invalidates the sprint.

### 1.1 What is frozen and must not be modified
- The scan engine
- Correlation logic
- Governance engine
- Risk and reachability computation
- Generation 1–4 outputs
- PQP-tested code paths
- Existing `ruff.toml`, `EXCLUDED_TESTS.md`, and benchmark gates

If you find yourself wanting to change any of the above, **stop and ask**.

### 1.2 RFCs come before code
No implementation begins until **Phase 0 RFCs are reviewed and approved by Manu**. The five RFCs in Phase 0 are the architectural law of this sprint. Implementation code is the **derivative**, not the source of truth.

### 1.3 Schema is law
Every external artifact (`ScanReport`, widget definitions, projection views, plugin contracts) has a versioned JSON Schema before any code reads or writes it. No untyped dicts crossing module boundaries. No `Dict[str, Any]` as a public type.

### 1.4 The three-model rule is absolute
- `IntelligenceSnapshot` is the **only** persisted source of truth.
- `EngineeringWorkspace` is a **derived in-memory aggregate**. Never persisted as truth. Never the input to anything external.
- `ScanReport` is a **derived versioned export contract**. Never the input to internal compute.

Data flows **down only**. No layer reads from a layer below it via a back channel.

### 1.5 No persona dashboards
You will **not** create separate dashboards named "Executive view," "Security view," etc. as distinct products. You will build **one composable workspace** with:
- Density modes: `summary | standard | forensic`
- Saved views (preset configurations that include role-relevant pins)
- Intent-aware entry points (PR mode, repo mode, fleet mode, audit mode)

Personas are saved views, not product surfaces.

### 1.6 No widget without a schema
Every widget type registered in the Widget Catalog has:
- A typed Pydantic model (or equivalent)
- A registered semver version
- A JSON Schema generated from the model
- Contract tests against golden fixtures
- Documented capability matrix (which profiles/densities support it)

Untyped widget dicts (`{"type": "cto_score", "data": {...}}` floating freely) are a **build failure**.

### 1.7 No big-bang migration
`ScanResult`-based reports continue to work throughout the sprint. The new architecture is built **alongside** the old one. Migration is per-renderer, per-phase, with a deprecation window. There is never a moment where existing CLI users are broken.

### 1.8 Tech-debt prevention is enforced in CI
Each phase ships with CI gates (see §6). A phase is not "done" until its gates are green. Phases do not stack without their predecessor's gates passing.

---

## 2. ARCHITECTURAL FOUNDATION

This is the architecture you are implementing. It is the result of two independent reviews that converged. Diverging from it requires an ADR.

### 2.1 The three-model data architecture

```
┌─────────────────────────────────────────────────────────────┐
│  COMPUTE PLANE (FROZEN — DO NOT TOUCH)                      │
│  Scan → Correlation → Governance → Risk/Reachability        │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  PERSISTENCE                                                 │
│  IntelligenceSnapshot vN  (immutable, content-addressed)    │
│       + Scan event log                                       │
│       + Finding entity store (with lifecycle state)         │
│       + Decision/Action log                                  │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  READ PLANE                                                  │
│  EngineeringWorkspace  (in-memory aggregate, NEVER          │
│                          contains widget assembly)          │
│         │                                                    │
│         ▼                                                    │
│  ViewProjectionService                                       │
│  (computes typed view DTOs from workspace,                  │
│   density-aware, profile-aware, cacheable)                  │
│         │                                                    │
│         ▼                                                    │
│  ScanReport vN  (versioned external export, generated       │
│                  deterministically from snapshot)           │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│  SURFACE PLANE (three distinct categories)                  │
│                                                              │
│  Interchange:    SARIF, ScanReport JSON, future STIX        │
│  Experience:     PR Markdown, Web Console, TUI,             │
│                  VS Code, MCP/Agent tools                   │
│  Export:         PDF, GitHub comment templates,             │
│                  static Markdown                            │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Layer rules (enforce in code review and CI)

| Rule | Enforcement |
|---|---|
| Compute plane never imports from persistence, read, or surface | Static import check |
| `IntelligenceSnapshot` is immutable after construction | Frozen Pydantic / `__setattr__` block |
| `EngineeringWorkspace` contains no `DashboardModel`, no widgets, no rendering | Import-rule check + unit test |
| `ScanReport` is generated by a pure function `snapshot → report` | Determinism test (same snapshot → identical report bytes) |
| Surface layer never imports from compute plane | Static import check |
| Surface layer never instantiates `IntelligenceSnapshot` or `EngineeringWorkspace` directly | Import-rule check |
| `ScanReport` JSON output validates against its registered schema | Schema-validation test in CI |
| All cross-layer data uses typed DTOs (no `dict`, no `Any`) | mypy strict + ruff |

### 2.3 The temporal / event model (mandatory, not optional)

This is not a Phase-7 addition. Without it, the Decision Queue is just a sorted list, and PR-diff is impossible.

- **Scan** is an immutable event: `{scan_id, repo_id, started_at, completed_at, snapshot_id, parent_scan_id?}`
- **Finding** is an entity with a lifecycle state machine:
  ```
  introduced → triaged → (suppressed | accepted_risk | in_progress) → fixed → [regressed]
  ```
- **FindingTransition** is an immutable event: `{finding_id, from_state, to_state, actor, reason, evidence_refs, occurred_at}`
- **Decision** is an entity: `{decision_id, finding_ids[], action, owner, due_date, status, audit_trail[]}`
- **Diff engine**: `diff(scan_a, scan_b) → {introduced[], fixed[], regressed[], persisted[]}` — pure function
- **PR Diff**: `diff(base_scan, head_scan)` — same engine, different inputs

The Decision Queue is **populated by the diff engine and lifecycle states**, not by sorting all current findings.

### 2.4 The surface taxonomy (three categories, not one flat list)

| Category | Purpose | Members | Lifecycle |
|---|---|---|---|
| **Interchange adapters** | Machine-to-machine | SARIF, ScanReport JSON, future STIX | Schema-versioned, stability guarantee |
| **Experience surfaces** | Human + agent interaction | PR Markdown comment, Web Console, TUI, VS Code webview, MCP tools | Iterates with product |
| **Export templates** | Frozen, shareable artifacts | PDF report, GitHub comment template, plain Markdown | Versioned templates, redaction-aware |

PR Markdown and MCP are **first-class experience surfaces**, peer with Web Console — not "renderers we'll get to later."

### 2.5 Cross-cutting concerns (all P0)

- **`ReportProfile` enum**: `developer | security | executive | compliance | sarif | mcp | minimal` — controls field-level redaction at the ScanReport export step
- **Schema registry**: every public schema (ScanReport, widgets, projection views, plugin contracts) is registered with a semver version and contract tests
- **Multi-tenancy model**: `tenant_id` is a first-class field on every persisted entity. Cross-tenant queries require an explicit privilege. Data residency tag (`eu | us | other`) is enforced at the storage layer.
- **Plugin contract**: third-party finding producers conform to a typed `FindingProducerPlugin` interface with sandbox rules. Define the interface in Phase 0 RFC even if no plugins ship in this sprint.
- **Incremental analysis hooks**: snapshot supports `parent_snapshot_id` and `changed_paths`. The diff engine and storage layer use these. Full-repo rescans become the exception, not the rule.

### 2.6 The 4-block hero IA (the entire product, on one screen)

```
┌────────────────────────────────────────────────────────────┐
│  ENGINEERING BRIEF                                          │
│  (narrative, 3-5 sentences, links to evidence)             │
├──────────────────────────────────┬─────────────────────────┤
│  DECISION QUEUE (top 5)          │  RISK DELTA             │
│  [action] [evidence] [confidence]│  Since last scan:       │
│  [effort_band] [owner]           │  + introduced N         │
│                                  │  − fixed M              │
│                                  │  ↑ regressed K          │
├──────────────────────────────────┴─────────────────────────┤
│  INDICATOR STRIP                                            │
│  3–5 named, explainable indicators (NOT a single grade)    │
└────────────────────────────────────────────────────────────┘
```

Repository Health is **not** the hero KPI. It exists as a supporting context indicator with explicit, user-adjustable composition and a "show the math" click-through.

---

## 3. PHASE PLAN

Each phase has: deliverables, acceptance criteria, CI gates, and a **stop-and-ask** checkpoint before the next phase begins.

### PHASE 0 — Design RFCs (NO CODE)

**Duration target:** finished before any implementation
**Deliverable location:** `docs/rfcs/`

Produce these five RFCs as markdown documents. Each follows the template in §3.0.1. Each is reviewed and approved by Manu before Phase 1.

| RFC | Filename | Required content |
|---|---|---|
| RFC-001 | `001-scanreport-schema-v1.md` | Complete ScanReport v1 JSON Schema draft. Field-by-field rationale. ReportProfile redaction rules per field. Versioning policy. Backward-compatibility strategy. Examples for each profile. |
| RFC-002 | `002-snapshot-workspace-report-contracts.md` | Layer rules. Data flow. What lives where. Determinism guarantees. Storage contract for snapshots (content-addressed, immutability, retention). Migration plan from current `ScanResult` reports. |
| RFC-003 | `003-temporal-event-model.md` | Scan event schema. Finding entity lifecycle state machine. FindingTransition events. Decision entity. Diff engine specification. PR-diff semantics. Storage strategy for event log. |
| RFC-004 | `004-projection-and-widget-catalog.md` | View Projection Service API. Density mode semantics. Saved views model. Widget Catalog schema. Widget versioning. Plugin widget contract (forward-compatible). Capability matrix. |
| RFC-005 | `005-tenancy-residency-plugins.md` | Multi-tenant data model. Data residency enforcement. Authz model (roles, scopes). Plugin contract for third-party finding producers. Sandbox rules. Cross-tenant analytics policy. |

#### 3.0.1 RFC template

Every RFC contains, in this order:

1. **Status** — Draft / Reviewed / Approved
2. **Context** — what problem this solves, what failure mode it prevents
3. **Decision** — the chosen design
4. **Alternatives considered** — at least two, with rejection rationale
5. **Schema / API definitions** — concrete, typed, ready to implement
6. **Migration plan** — how we move from today to this state without breaking existing users
7. **Open questions** — explicit list for Manu to resolve
8. **Tech-debt prevention** — what could erode this design and how the implementation prevents it
9. **Acceptance tests** — what must be true at end of implementation to consider this RFC delivered

#### 3.0.2 Phase 0 stop-and-ask

After all five RFCs are drafted, **stop**. Present them as a set. Wait for Manu's review. Do not begin Phase 1 until all five are marked `Approved`.

---

### PHASE 1 — Canonical Schema and Snapshot

**Goal:** Bring the three-model architecture into existence as code, with the snapshot as immutable persisted truth.

**Module layout:**
```
src/venruk/intelligence/
  __init__.py
  schema/                    # Pydantic models, JSON Schema generation
    __init__.py
    snapshot.py              # IntelligenceSnapshot (frozen)
    finding.py               # Finding entity + lifecycle state machine
    scan.py                  # Scan event
    decision.py              # Decision entity + Action log
    profiles.py              # ReportProfile enum + redaction rules
    versioning.py            # SchemaVersion, compatibility checks
  store/
    __init__.py
    snapshot_store.py        # content-addressed write/read
    event_log.py             # append-only event log
    interfaces.py            # storage backend abstraction
  diff/
    __init__.py
    engine.py                # snapshot_diff(a, b) → DiffResult
    pr_diff.py               # base/head diff semantics
```

**Acceptance criteria:**

- [ ] `IntelligenceSnapshot` is a frozen Pydantic model with full type coverage
- [ ] `Finding` is a Pydantic model with a state-machine enforced lifecycle (illegal transitions raise)
- [ ] `Scan` event is immutable, content-addressed via `snapshot_id`
- [ ] `ReportProfile` enum exists with documented redaction rules per field
- [ ] JSON Schema is generated from Pydantic models, written to `schemas/intelligence/v1/`
- [ ] Snapshot store backend is abstracted (`SnapshotStore` interface) with at least one implementation (local filesystem, content-addressed by SHA-256)
- [ ] Determinism test: building a snapshot from a frozen scan result produces byte-identical output across runs
- [ ] No `Dict[str, Any]` in any public signature
- [ ] mypy strict passes on the entire `src/venruk/intelligence/` tree

**CI gates added in this phase:**
- `mypy-strict-intelligence`: blocks merge if any new `Any` enters the intelligence package
- `schema-roundtrip-intelligence`: validates that every Pydantic model roundtrips through JSON Schema generation + validation
- `import-rules-intelligence`: enforces that `intelligence/` does not import from `reports/`, `cli/`, or any surface

**Phase 1 stop-and-ask:** Present the schema dump, a sample snapshot for a real Codecto scan, and the diff engine output for two consecutive scans. Wait for sign-off.

---

### PHASE 2 — Workspace Aggregate and Projection Service

**Goal:** Build the read plane. `EngineeringWorkspace` is the in-memory aggregate. `ViewProjectionService` turns it into typed view DTOs.

**Critical: this is where the existing `EngineeringWorkspace` and `WorkspaceService` get refactored to remove presentation logic. The widget assembly currently inside the workspace builder moves into the projection service.**

**Module layout:**
```
src/venruk/intelligence/workspace/
  __init__.py
  aggregate.py               # EngineeringWorkspace (refactored, no widgets)
  builder.py                 # snapshot → workspace
src/venruk/intelligence/projections/
  __init__.py
  service.py                 # ViewProjectionService
  views/
    __init__.py
    brief.py                 # Engineering Brief projection
    decision_queue.py        # Decision Queue projection
    risk_delta.py            # Risk Delta projection
    indicator_strip.py       # Indicator Strip projection
    saved_view.py            # Saved view resolver
  density.py                 # summary | standard | forensic
  cache.py                   # projection cache strategy
src/venruk/intelligence/widgets/
  __init__.py
  catalog.py                 # WidgetCatalog (registry)
  types/                     # one file per widget type
    __init__.py
    engineering_brief.py
    decision_queue.py
    risk_delta_card.py
    indicator_strip.py
    correlation_panel.py
    architecture_health.py
    benchmark_panel.py
    recommendations_panel.py
    technical_debt_panel.py
```

**Acceptance criteria:**

- [ ] `EngineeringWorkspace` contains **zero** widget instances, zero `DashboardModel`, zero rendering helpers
- [ ] Migration script moves all current `EngineeringWorkspace.dashboards` logic into `projections/views/`
- [ ] Every widget type has a Pydantic model, registered version, and golden JSON fixture
- [ ] `ViewProjectionService.get_view(workspace, view_kind, density, profile)` returns a typed view DTO
- [ ] Density modes are functional and tested: same view, three densities, all valid
- [ ] At least three saved views exist as presets (suggest: `engineer-pr-context`, `staff-eng-weekly`, `ciso-evidence-pack`) — these are presets, not separate dashboards
- [ ] Projection cache is keyed by `(snapshot_id, view_kind, density, profile)` and invalidated on snapshot change
- [ ] Existing CLI/Markdown reports work unchanged (regression-test against golden files from Phase 0 baseline)

**CI gates added:**
- `no-presentation-in-workspace`: AST check that `EngineeringWorkspace` and its module contain no widget/dashboard references
- `widget-schema-coverage`: every widget type in `widgets/types/` has a registered schema and a golden fixture
- `projection-determinism`: same inputs to `ViewProjectionService` produce byte-identical DTOs

**Phase 2 stop-and-ask:** Demo: feed a real snapshot, produce the 4-block hero IA as projection DTOs, render the existing CLI report from the new projection path (proving the migration path works). Wait for sign-off.

---

### PHASE 3 — ScanReport Export and ReportProfile

**Goal:** The versioned external contract. Pure function `snapshot → ScanReport[profile]`.

**Module layout:**
```
src/venruk/intelligence/export/
  __init__.py
  scan_report.py             # ScanReport v1 model
  exporter.py                # snapshot + profile → ScanReport
  redaction.py               # field-level redaction per profile
  versioning.py              # version negotiation, downgrade paths
schemas/scan_report/
  v1.0.0/
    scan_report.schema.json
    examples/
      developer.json
      security.json
      executive.json
      compliance.json
      sarif-compatible.json
      mcp.json
      minimal.json
```

**Acceptance criteria:**

- [ ] `ScanReport` v1 schema is published in `schemas/scan_report/v1.0.0/`
- [ ] `export(snapshot, profile) → ScanReport` is pure and deterministic
- [ ] Every `ReportProfile` produces a valid ScanReport that passes its schema
- [ ] Determinism test: same `(snapshot, profile)` produces byte-identical bytes
- [ ] Round-trip test: ScanReport → JSON → ScanReport produces equal object
- [ ] Redaction test: comparing `developer` and `executive` profiles for the same snapshot proves redaction rules are applied (no leaked source paths in exec profile, etc.)
- [ ] Schema versioning: a `version` field exists, a downgrade adapter stub exists for future v1.x → v1.0 compatibility
- [ ] OpenAPI spec generated for endpoints that will serve ScanReport (even if endpoints aren't built yet)

**CI gates added:**
- `scanreport-schema-validation`: every example file validates against the schema; every export from a test snapshot validates against the schema
- `scanreport-determinism`: same snapshot + profile → same bytes
- `scanreport-no-domain-leak`: redaction rules tested per profile

**Phase 3 stop-and-ask:** Present the schema, the seven profile examples, and a determinism + redaction test report. Wait for sign-off.

---

### PHASE 4 — Interchange Adapters

**Goal:** Machine-consumable outputs. SARIF, ScanReport JSON, foundations for future STIX.

**Module layout:**
```
src/venruk/surfaces/interchange/
  __init__.py
  json_report.py             # ScanReport JSON adapter (canonical)
  sarif.py                   # SARIF adapter
  stix.py                    # stub + interface, not implemented
```

**Acceptance criteria:**

- [ ] `JsonReportAdapter` writes a ScanReport for any profile to a file or stream
- [ ] `SarifAdapter` produces valid SARIF 2.1.0, validated against the official SARIF schema
- [ ] SARIF output is reproducible for the same input snapshot
- [ ] SARIF adapter respects `sarif` profile redaction rules
- [ ] SARIF output passes a third-party SARIF validator in CI (use `microsoft/sarif-tools` or equivalent)
- [ ] STIX stub interface exists with `NotImplementedError`, documented as forward-compatible

**CI gates added:**
- `sarif-validator-ci`: every SARIF output in tests passes the third-party validator
- `interchange-no-presentation`: AST check that interchange adapters do not produce human-readable markdown, HTML, or styled output

**Phase 4 stop-and-ask:** Demo a SARIF export consumed by GitHub Code Scanning UI locally. Wait for sign-off.

---

### PHASE 5 — Experience Surfaces (split into sub-phases)

This is the largest phase. It is split into independently shippable sub-phases.

#### 5A — Terminal / TUI

**Module layout:**
```
src/venruk/surfaces/terminal/
  __init__.py
  tui.py                     # Rich/Textual-based TUI (TTY mode)
  structured.py              # --format json | yaml | sarif fallback
  brief_renderer.py          # Engineering Brief in terminal
  queue_renderer.py          # Decision Queue
  trend_renderer.py          # Risk Delta
  indicators_renderer.py     # Indicator Strip
```

- Consumes `ViewProjectionService` output, not raw snapshot
- TTY mode is rich; non-TTY falls back to structured output automatically
- Color-only severity is forbidden; severity must also have a symbol/word
- WCAG-aligned: screen-reader-friendly plain mode (`--plain`)
- Streaming/progressive rendering for large repos (no full-finding dump in TTY)

#### 5B — PR Markdown (FIRST-CLASS, NOT FUTURE WORK)

**Module layout:**
```
src/venruk/surfaces/pr_comment/
  __init__.py
  comment_renderer.py        # GitHub-flavored Markdown for PR review
  diff_view.py               # introduced / fixed / regressed since base
  size_budget.py             # truncation strategy under GitHub comment limit
  templates/
    summary.md.j2
    decision_queue.md.j2
    diff_block.md.j2
```

- Input: `(base_scan, head_scan, repo_id, profile=developer)`
- Output: GitHub-flavored Markdown sized to fit a single comment
- Shows **delta**, not absolute state ("3 new findings, 1 fixed, 0 regressed")
- Top 5 decisions only; everything else is collapsed under `<details>`
- Includes one-click deep link to full report
- Tested against fixture base/head pairs with golden Markdown outputs
- Size budget enforced: if rendered output exceeds GitHub comment limit, falls back to summary + link

#### 5C — MCP / Agent Surface (FIRST-CLASS, NOT FUTURE WORK)

**Module layout:**
```
src/venruk/surfaces/mcp/
  __init__.py
  server.py                  # MCP server entry
  tools/
    __init__.py
    get_brief.py
    list_decisions.py
    get_finding.py
    diff_scans.py
    list_repositories.py
  payloads.py                # typed payload models (use ReportProfile=mcp)
```

- Every MCP tool is typed with input/output Pydantic models
- Tools are query-oriented and small (no "give me everything" tools)
- Payloads use the `mcp` ReportProfile (compact, evidence-rich, no human styling)
- Authorization stub: every tool call requires a `tenant_id` and `actor` — even if auth is local for now
- Tools are independently testable without an MCP client

#### 5D — Web Console (REST/BFF, not direct file consumption)

**Module layout:**
```
src/venruk/surfaces/web/
  __init__.py
  api/
    __init__.py
    v1/
      __init__.py
      repos.py
      scans.py
      workspaces.py
      views.py               # /v1/repos/{id}/views/{kind}?density=&profile=
      decisions.py
      diffs.py
  bff/
    __init__.py
    aggregations.py          # fleet rollups
    realtime.py              # SSE/WebSocket for scan progress
dashboard/                   # React app (separate workspace)
  src/
    api/
    hooks/
    models/                  # generated from OpenAPI
    components/
    pages/
    saved-views/
```

- Web consumes the BFF, **never** raw `report.json` over HTTP
- Types in the React app are generated from the OpenAPI spec produced in Phase 3
- Saved views (`engineer-pr-context`, etc.) are server-resolved presets, not client-side configs
- Realtime channel exists for scan progress and AI brief streaming
- Pagination is mandatory on any list endpoint
- Color-only severity is forbidden in components; ARIA labels on every interactive element
- The 4-block hero IA is the default landing; everything else is composable beneath it

#### 5E — VS Code Webview

**Module layout:**
```
src/venruk/surfaces/vscode/
  __init__.py
  protocol.py                # LSP-like message protocol
  file_context.py            # findings for the open file/range
```
And the extension itself in a separate workspace:
```
extensions/vscode-venruk/
```

- Per-file query: "give me findings for `path/file.py` lines 40–80"
- Cached snapshot reused; no full rescan on file open
- Severity gutter markers use symbols + colors, not colors alone

**Acceptance criteria for Phase 5 (all sub-phases):**

- [ ] Every surface consumes `ViewProjectionService` or `ScanReport[profile]` — never `IntelligenceSnapshot` or `EngineeringWorkspace` directly
- [ ] Every surface has golden-fixture tests
- [ ] No surface contains analysis, scoring, correlation, or finding aggregation logic
- [ ] PR Markdown and MCP are at feature parity with TUI by end of Phase 5

**CI gates added:**
- `surface-imports`: surfaces cannot import from `intelligence/schema/`, `intelligence/store/`, or compute plane
- `surface-determinism`: each surface produces identical output for identical inputs
- `accessibility-web`: axe-core check on every page in Web Console

**Phase 5 stop-and-ask after each sub-phase.** Do not stack sub-phases without per-sub-phase sign-off.

---

### PHASE 6 — Cross-cutting Foundations

**Goal:** Multi-tenancy, plugins, incremental analysis. These thread through everything done so far; they get implemented here as a deliberate hardening pass.

**Acceptance criteria:**

- [ ] `tenant_id` exists on every persisted entity and every API endpoint
- [ ] Cross-tenant queries are blocked by default; explicit privilege required and audit-logged
- [ ] `data_residency` tag (`eu | us | other`) is enforced at the storage layer with a configurable policy
- [ ] `FindingProducerPlugin` interface is published in `src/venruk/plugins/contracts/`
- [ ] At least one example plugin exists (can be a stub) demonstrating the contract works end-to-end
- [ ] Incremental snapshot: `parent_snapshot_id` and `changed_paths` are populated and used by the diff engine
- [ ] `EXCLUDED_TESTS.md` and benchmark gates remain green throughout

**CI gates added:**
- `tenancy-isolation-test`: tries to access a tenant B entity with tenant A credentials, must fail
- `residency-policy-test`: configured EU-only tenant cannot persist to a non-EU backend
- `plugin-contract-test`: example plugin loads, registers findings, findings appear in snapshot via the documented contract

**Phase 6 stop-and-ask:** Final demo. End-to-end: scan → snapshot → workspace → projection → all surfaces, with tenancy enforced and at least one plugin contributing findings.

---

## 4. QUALITY GATES — DEFINITION OF DONE PER PHASE

A phase is **done** only when **all** of the following are true:

1. ✅ All acceptance criteria checked
2. ✅ All CI gates added in this phase are green and required for merge
3. ✅ All prior phases' CI gates remain green (no regressions)
4. ✅ Documentation updated: `docs/architecture/`, ADRs, API docs
5. ✅ Golden fixtures exist for every typed output
6. ✅ mypy strict passes on all new modules
7. ✅ Ruff passes on all new modules (no new `# noqa` without justification)
8. ✅ Benchmark suite passes (no regression in scanner recall)
9. ✅ `EXCLUDED_TESTS.md` is not expanded by this phase
10. ✅ Stop-and-ask checkpoint: Manu has signed off

If any of the above are red, the phase is **not** done. Do not advance.

---

## 5. ANTI-PATTERNS — EXPLICITLY FORBIDDEN

These patterns have produced tech debt in past iterations of Venruk. They are now banned. CI catches the structural ones; code review catches the rest.

### 5.1 Data and types

- ❌ `Dict[str, Any]` in any cross-module signature
- ❌ Untyped widget dicts floating between layers
- ❌ `EngineeringWorkspace` carrying a `dashboards: tuple[DashboardModel]` field — this is the existing pattern we are deleting
- ❌ Persisting `EngineeringWorkspace` or `ScanReport` as truth
- ❌ Mutating a snapshot after construction
- ❌ Hand-rolled JSON serialization where a Pydantic model exists
- ❌ Two parallel canonical models (the Snapshot/Workspace/Report split is the only allowed multiplication)

### 5.2 Architecture

- ❌ Surface code reading from `IntelligenceSnapshot` directly
- ❌ Surface code performing scoring, correlation, or aggregation
- ❌ React consuming `report.json` over HTTP in production (file consumption is OK for offline CLI export only)
- ❌ Persona-named dashboards (`ExecutiveDashboard`, `SecurityDashboard`) as distinct surfaces
- ❌ A single "Health" composite score presented without breakdown
- ❌ "Future renderer" excuses for skipping PR Markdown or MCP design
- ❌ Big-bang migrations that break existing CLI users
- ❌ "We'll add tenancy later"

### 5.3 Process

- ❌ Code before RFC approval
- ❌ Implementation that diverges from approved RFC without an ADR
- ❌ Skipping the stop-and-ask checkpoint
- ❌ Expanding `EXCLUDED_TESTS.md` to make a phase pass
- ❌ Adding `# noqa`, `# type: ignore`, or `# pragma: no cover` without an inline justification comment

---

## 6. TECH-DEBT PREVENTION PROTOCOL

This is the answer to "I don't want to see tech debt in the future."

### 6.1 Structural prevention (CI-enforced)

| Mechanism | What it catches |
|---|---|
| `mypy --strict` on all new modules | Untyped boundaries |
| Import-rules linter | Layer violations |
| Schema-validation tests | Drift between models and persisted artifacts |
| Determinism tests | Hidden state, non-pure functions |
| Golden-fixture tests | Silent behavioral changes |
| Contract tests | Surface-to-projection contract drift |
| `no-presentation-in-workspace` AST check | Resurrection of widget-in-domain pattern |
| `surface-no-domain-import` check | Surfaces reaching into internals |
| `widget-schema-coverage` check | Untyped widget proliferation |

### 6.2 Process prevention

- **ADR required** for any deviation from an approved RFC
- **Schema versioning** is required from v1; downgrade adapter stubs exist from day one
- **Deprecation window**: any field removal from ScanReport gets a `deprecated_since` annotation and remains for at least 2 minor versions
- **No dead code**: any code path not exercised by tests is removed
- **Burn-down tracking**: existing ~3,944 lint violations continue burning down per Wave B plan; this sprint does not add to that count

### 6.3 Documentation prevention

- Every public class has a docstring with: purpose, layer, invariants, deprecation status
- Every layer has a `README.md` in its package root documenting the contract
- Every CI gate has a comment explaining the tech debt it prevents

### 6.4 The two-key rule for shortcuts

If you encounter pressure to take a shortcut, **stop and ask**. Document the pressure and the alternatives. Do not take the shortcut without explicit written approval from Manu. There are no "small" shortcuts in foundational architecture.

---

## 7. CHECKPOINT PROTOCOL — WHEN CURSOR MUST STOP AND ASK

You must pause implementation and request review when **any** of the following are true:

1. An RFC needs amendment after Phase 0 approval
2. A phase's acceptance criteria are met — present results before advancing
3. You discover a constraint in the existing codebase that contradicts the RFC
4. You are tempted to add `# type: ignore`, `# noqa`, or `Dict[str, Any]` to make something pass
5. You are tempted to skip a test or expand `EXCLUDED_TESTS.md`
6. You find a way to make a phase "smaller" by deferring something — confirm the deferral is acceptable before doing it
7. You find a way to make something more elegant by changing an approved interface — propose the change, don't ship it
8. Implementation reveals a missing capability in the RFC — propose the addition, don't paper over it
9. A CI gate added in this sprint is failing and you cannot fix it within the phase scope
10. Anything frozen by §1.1 needs to change

When stopping, produce a short note: what you found, what you propose, what the alternatives are. Wait for sign-off.

---

## 8. SPRINT ACCEPTANCE — FINAL DEFINITION OF DONE

The sprint is complete when **all** of the following are demonstrably true:

1. Five RFCs exist, approved, and the implementation matches them
2. The three-model architecture is in place: Snapshot persisted, Workspace aggregate, ScanReport export — with strict layer rules enforced in CI
3. The temporal/event model is live: scans as events, findings with lifecycle, diff engine working for both consecutive scans and PR base/head
4. Seven ReportProfile variants exist and pass their schema and redaction tests
5. SARIF output passes third-party SARIF validation
6. Web Console renders the 4-block hero IA from BFF-served projection DTOs
7. PR Markdown surface produces a delta-focused comment for any base/head pair, sized to GitHub's limit
8. MCP server exposes typed tools and is callable end-to-end
9. VS Code webview shows per-file findings via the projection layer
10. Multi-tenancy is enforced; tenancy isolation test green
11. At least one plugin contributes findings end-to-end via the published contract
12. Existing CLI users have not been broken at any point in the sprint
13. Benchmark suite passes; `EXCLUDED_TESTS.md` not expanded
14. Schema registry contains versioned schemas for: ScanReport, every Widget type, every projection view, plugin contracts
15. Documentation site has architecture pages, ADRs, API reference, plugin author guide

When all 15 are true, Venruk has the Face it deserves, and the foundation will hold through Generation 10.

---

## 9. WHAT TO BUILD FIRST (after Phase 0 sign-off)

Concrete first commits in Phase 1, in order:

1. `src/venruk/intelligence/schema/versioning.py` — define `SchemaVersion`, semver semantics, compatibility check
2. `src/venruk/intelligence/schema/profiles.py` — `ReportProfile` enum and per-field redaction declarative rules
3. `src/venruk/intelligence/schema/scan.py` — `Scan` event model
4. `src/venruk/intelligence/schema/finding.py` — `Finding` entity + state machine
5. `src/venruk/intelligence/schema/snapshot.py` — `IntelligenceSnapshot` (frozen)
6. `src/venruk/intelligence/store/interfaces.py` — storage abstraction
7. `src/venruk/intelligence/store/snapshot_store.py` — local filesystem, content-addressed implementation
8. `src/venruk/intelligence/diff/engine.py` — pure diff function
9. Schema generation script: `scripts/gen_schemas.py` writes `schemas/intelligence/v1/*.schema.json`
10. CI gates for Phase 1 added to `.github/workflows/` (or equivalent)

Then Phase 1 stop-and-ask.

---

## 10. FINAL WORD TO THE IMPLEMENTING AGENT

You are not building a dashboard. You are building the **canonical surface of an engineering intelligence platform** that must:

- Be one truth, many surfaces
- Survive ten years of evolution
- Never need a rewrite
- Never embarrass an enterprise auditor
- Never lie to a developer
- Never block an agent that wants to read it
- Never let tech debt back in once it's evicted

If you find yourself reaching for `Dict[str, Any]`, you are choosing tech debt over the future of Venruk. Do not do it.

If you find yourself wanting to skip a test, you are choosing speed over the next ten years. Do not do it.

If you find yourself merging presentation back into the domain, you are choosing convenience over correctness. Do not do it.

When in doubt: **stop and ask.**

— End of specification —
