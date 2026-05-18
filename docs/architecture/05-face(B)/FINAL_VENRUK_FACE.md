# VENRUK FACE — SESSION 1 OF 3
## Engineering Workspace · Next.js 14 · Architecture Freeze v3 · Phase 5D
## Cursor Composer 2.5 · Send this first · Do not combine with Foundation or 2031

---

## MISSION

Venruk is not building another engineering dashboard.

GitHub has dashboards. SonarQube has dashboards. Datadog has dashboards.

Venruk is building the **Adaptive Engineering Intelligence Workspace** — the primary operating environment for software engineers, security engineers, platform engineers, engineering leaders, executives, and future AI agents.

The workspace should feel less like opening a dashboard and more like opening an engineering operating system.

This sprint is **Phase 5D** of the migration plan (5A=CLI, 5B=PR Markdown, 5C=MCP, 5D=Web Console). Build it to that standard.

---

## ENGINEERING INTELLIGENCE LAWS — READ BEFORE TOUCHING ANYTHING

These 14 laws govern every implementation decision. When a choice must be made between visual polish and engineering intelligence, choose engineering intelligence.

1. Never display a metric without explaining why it matters
2. Every recommendation must include evidence
3. Every AI conclusion must expose confidence
4. Every widget answers exactly one engineering question
5. Every chart ends with a recommended action
6. Evidence always comes before AI opinion
7. Users should never search for information the platform already knows they need
8. The workspace adapts to the engineer — not the engineer to the workspace
9. Never duplicate information between widgets
10. Everything is drillable to its evidence source
11. Every insight must be traceable back to its evidence
12. Intelligence is generated once and consumed everywhere
13. The workspace must reduce cognitive load, never increase it
14. Every interaction should help an engineer make a better decision

---

## CANONICAL RULE — NEVER VIOLATE

```
Canonical objects (persist these):
  Scan · Snapshot · Workspace · Decision · Capability · Finding

Derived objects (NEVER persist these):
  Health Score · Risk Score · Architecture Score
  AI Summary · Dashboard Cards · Recommendations · Widgets

Always derive derived objects from canonical intelligence at read time.
Never store them. Never cache them as ground truth.
```

---

## THE BACKEND IS COMPLETE — DO NOT REBUILD IT

The entire Face pipeline is implemented and operational. Read, don't rebuild.

```
IntelligenceSnapshot  (.venruk/store/snapshots/latest.json — live data)
        ↓
EngineeringWorkspace  (workspace/models.py — presentation-free, no widgets)
        ↓
Engineering Intelligence Services  (intelligence/services/ — deterministic)
        ↓
ProjectionBuilder  (projections/builder.py) → ViewDTO + WidgetDTO
        ↓
ReadModelCache  (projections/cache.py)
        ↓
FaceService  (app/face_service.py)
        ↓
FastAPI BFF  (dashboard/server.py) — serves the Next.js app
```

| Component | Location | Status |
|---|---|---|
| `IntelligenceSnapshot` | `src/venruk/contracts/` + `.venruk/store/snapshots/` | ✅ |
| `ScanReport v1 schema` | `src/venruk/contracts/scan_report/schema_v1.json` | ✅ |
| `ReportProfile` enum | `src/venruk/contracts/` | ✅ |
| `ViewKind` enum | `src/venruk/projections/models.py` | ✅ |
| `DashboardKind` | `src/venruk/projections/models.py` | ✅ |
| `ProjectionBuilder` | `src/venruk/projections/builder.py` | ✅ |
| `ReadModelCache` | `src/venruk/projections/cache.py` | ✅ |
| `WidgetCatalog` | `src/venruk/projections/` | ✅ |
| `FaceService` | `src/venruk/app/face_service.py` | ✅ |
| `DiffEngine` | `src/venruk/workspace/diff.py` | ✅ |
| Intelligence Services | `src/venruk/intelligence/services/` | ✅ |
| Trend Store | `src/venruk/intelligence/trends.py` | ✅ |
| PostgreSQL + RLS | `migrations/` | ✅ |
| JWT / RBAC | `src/venruk/trust/` | ✅ |
| MCP server | `src/venruk/integrations/mcp_server.py` | ✅ |

**The frontend shell exists at `src/venruk/dashboard/web/` — enhance it, do not restart it:**

```
src/venruk/dashboard/web/
    src/
        app/        ← Next.js 14 App Router pages (exists)
        components/ ← Sidebar, DashboardShell, some widgets (exists)
        lib/        ← types (exists)
    package.json    ← read before adding any package
    next.config.mjs ← exports build to ../frontend/ — never edit the output

src/venruk/dashboard/frontend/  ← built output (NEVER edit)
src/venruk/dashboard/server.py  ← FastAPI BFF
src/venruk/dashboard/models/db.py
src/venruk/dashboard/store_sync.py
```

Note: `src/venruk/dashboard/web/CLAUDE.md` is empty. Skip it.

---

## MANDATORY READS — IN THIS ORDER, BEFORE ANY CODE

```
1.  src/venruk/dashboard/web/package.json              ← exact Next.js version + all deps
2.  src/venruk/dashboard/web/src/app/                  ← existing page routes
3.  src/venruk/dashboard/web/src/components/           ← Sidebar, DashboardShell, existing widgets
4.  src/venruk/dashboard/web/src/lib/                  ← existing TypeScript types
5.  src/venruk/dashboard/server.py                     ← exact BFF routes (use these, don't add)
6.  src/venruk/projections/models.py                   ← ViewKind enum + DashboardKind
7.  src/venruk/projections/catalog.py                  ← widget catalog definitions
8.  src/venruk/contracts/scan_report/schema_v1.json    ← ScanReport v1 (law)
9.  .venruk/store/snapshots/latest.json                ← REAL live data — understand every field
10. src/venruk/app/face_service.py                     ← Face pipeline seam
11. FACE_FREEZE_v3_ARB_REPORT.md                       ← architecture law (read §17 first)
12. scripts/venruk_dashboard.py                        ← dogfood: data shape + UX reference
```

**After reading, write a confirmation block at the top of your first new file:**
- Next.js version and key packages from package.json
- All existing page routes in app/
- All existing component names in components/
- Exact ViewKind values from projections/models.py
- Fields present in `.venruk/store/snapshots/latest.json`
- Endpoints confirmed in dashboard/server.py

**Stop and tell Manu if any path does not exist or content differs from this prompt.**

---

## ARCHITECTURE LAW — CI-ENFORCED, NEVER VIOLATE

### Layer import rules (static analysis in CI)

```
compute      → nothing
persistence  → nothing  (stdlib + storage adapters only)
intelligence → persistence only
contract     → intelligence (read-only), persistence (read-only)
projection   → intelligence only
surface      → projection only  (for experience surfaces like this web console)
             → contract only    (for export surfaces like SARIF, PDF)
```

**Consequences for this sprint:**
- React components are `surface` — they may only import from `projection` (via BFF)
- React components CANNOT import from `intelligence/`, `contracts/`, `scanners/`
- React components CANNOT compute severity, scores, or rankings
- The BFF (`server.py`) is `surface` — it may only call `projection` layer
- Architecture tests enforce this at every CI run

### Additional forbidden patterns

```
FORBIDDEN:
  React component → src/venruk/ Python modules (any direct import)
  Widget → business logic computation (severity, score, rank)
  Widget → direct fetch() (use TanStack Query hooks only)
  BFF → scanner internals (only projection layer)
  Any new Python code in this sprint
  Any new REST endpoint without Manu approval
  Editing src/venruk/dashboard/frontend/ (build output)
```

---

## API CONTRACTS — ALL BFF ENDPOINTS MUST FOLLOW THESE

These rules apply to every endpoint in `dashboard/server.py`:

```
Pagination:   Cursor-based on all list endpoints. Max 100 items per page.
              Never offset-based. Never return 10,000 findings in one response.
              Large finding lists: stream as NDJSON if Accept: application/x-ndjson

Content-Type: application/json; charset=utf-8  (all responses)

Scan reports: X-Content-Hash: sha256:{hash}  (integrity verification header)

Versioning:   URL path versioning only (/v1/, /v2/)
              No query-parameter versioning ever

Auth:         Bearer token with tenant_id claim
              Every endpoint validates token's tenant_id matches resource's tenant_id
              Cross-tenant access = 403, logged to audit trail

Rate limits:  Per-tenant, per-endpoint (never per-IP)
              Response headers: X-RateLimit-Remaining, X-RateLimit-Reset

Errors:       RFC 9457 Problem Details format
              {type, title, status, detail, instance}
              Never expose stack traces or internal field names
```

### Live API endpoints (use these — do not create new ones without asking)

```
GET  /api/workspace/dashboards          → list of ViewKind tabs + metadata
GET  /api/workspace/view/{kind}         → ViewDTO + widgets for the ViewKind
GET  /api/workspace/report              → ScanReport v1 JSON
GET  /api/workspace/trends              → trend time series
GET  /api/workspace/persona/{persona}   → routing (pr, repo, fleet, audit)
```

---

## MCP TOOL INTERFACE

The MCP tools serve AI agents querying Venruk. All tools use `ReportProfile.mcp` — compact, evidence-ID-rich, no human formatting. The existing `src/venruk/integrations/mcp_server.py` has some of these. Verify they match and add any missing:

```python
# All tools: typed input → typed output. No raw dict returns.

tool: get_engineering_brief(repo_id: str) → BriefPayload
tool: list_decisions(repo_id: str, limit: int, min_confidence: str) → DecisionListPayload
tool: get_finding(finding_id: str) → FindingPayload
tool: diff_scans(repo_id: str, base_scan_id: str, head_scan_id: str) → DiffPayload
tool: list_repositories(org_id: str, filter: RepoFilter) → RepoListPayload
tool: get_reachability_path(finding_id: str) → ReachabilityPathPayload
tool: get_scan_report(repo_id: str, profile: str) → ScanReportPayload
```

Each payload uses `ReportProfile.mcp`: compact, evidence-ID-rich, no human styling. If these exist and match, leave them. If they don't match the typed contract above, fix them.

---

## WORKFLOW MOMENTS — DESIGN FOR THESE, NOT GENERIC DASHBOARDS

The workspace is designed around specific engineering workflow moments. Every mode optimises for one or more of these:

| Moment | Surface | User | Primary need |
|---|---|---|---|
| PR opened | PR Markdown comment | Developer | Delta (introduced/fixed), top 3 actions, auto-fix command |
| PR review | PR Markdown comment | Reviewer | Same + reachability indicator |
| Daily triage | Web (Engineering mode) | Lead engineer | Decision queue, ownership gaps, blockers |
| Sprint planning | Web (Engineering mode) | Engineering manager | Debt trend, effort estimates, milestone progress |
| Security review | Web (Security mode) | Security engineer | Reachable vulns, OWASP coverage, CVE status |
| Weekly eng review | Web (Engineering forensic) | Staff engineer | Architecture health, correlation chains, regression |
| Executive update | Web (Executive mode) | CTO/Director | Risk posture, trend, business impact — no code, no CVEs |
| Compliance audit | PDF / compliance JSON | Auditor | Signed report, control mapping, suppression audit |
| CI gate check | SARIF / minimal JSON | CI system | Pass/fail, finding count, new findings since base |
| VS Code inline | VS Code webview | Developer | Per-file findings, gutter markers, fix suggestions |
| Agent query | MCP tools | AI agent | Structured, queryable, evidence-rich, no human formatting |

---

## PR MARKDOWN SURFACE — SPECIFIC REQUIREMENTS

The PR comment is its own product, not a template applied to a generic renderer. **This is Phase 5B, already built — verify it meets these requirements:**

```
Data source:    DiffResult from DiffEngine.compute(base_scan, head_scan)
                NOT the full workspace view

Information:    Lead with delta (introduced/fixed/regressed)
                Then top 3 decisions
                Then collapsed indicators

Size budget:    Hard limit 60,000 bytes (GitHub comment limit)
                Truncation: keep header + delta + top 3, link to full report

Stability:      Same diff inputs → same output ALWAYS
                No timestamps in body (breaks round-trip stability)
                No random UUIDs in body

Format:         GitHub Flavored Markdown (GFM) only
                <details> collapsible for verbose sections
                No mermaid (not supported in PR comments)

Auto-fix hint:  If auto_fixable > 0: include exact command as code block
                $ venruk fix --scan {scan_id} --finding {finding_id}

Link:           Every PR comment links to full workspace:
                https://venruk.{company}.com/repos/{id}/scans/{scan_id}
```

---

## THE 4-BLOCK HERO IA — ENGINEERING MODE LANDING

This is the first thing every engineer sees. Make it exceptional. This layout is approved by Architecture Freeze v3 and must not be redesigned.

```
┌────────────────────────────────────────────────────────────────────┐
│  ENGINEERING BRIEF                                                  │
│  3-5 sentences. The stand-up summary your team lead would write.   │
│  Links to evidence inline. AI-ready (but deterministic by default).│
├──────────────────────────────────┬─────────────────────────────────┤
│  DECISION QUEUE (top 5)          │  RISK DELTA                     │
│  [action] [rationale]            │  Since last scan:               │
│  [effort: XS/S/M/L]             │  +N introduced                  │
│  [confidence: high/med/low]      │  -M fixed                       │
│  [owner] [command — dev only]    │  ↑K regressed · [since {stamp}] │
├──────────────────────────────────┴─────────────────────────────────┤
│  INDICATOR STRIP (4 named indicators — never one composite grade)  │
│  name | value | trend arrow | severity | explanation on hover      │
└────────────────────────────────────────────────────────────────────┘
```

**Repository Health as a single composite grade is explicitly rejected.** It appears as one named indicator in the Indicator Strip. Click reveals composition. It is never the hero element.

The `scripts/venruk_dashboard.py` dogfood file demonstrates this layout in working Python/Rich code on real data. Read it before building the React version.

---

## PROFILE AND DENSITY MODES — WIRE THROUGH EVERY WIDGET

These come from the existing `ReportProfile` enum. Read the existing definition. Do not redefine it.

### Profile — audience-aware redaction

| Field | `developer` | `lead` | `executive` |
|---|:---:|:---:|:---:|
| Fix commands (`$ venruk fix...`) | ✅ | ❌ | ❌ |
| Decision rationale (full text) | ✅ | ✅ | ❌ |
| Score breakdown math | ✅ | ✅ | ❌ |
| Decisions shown | 5 | 5 | 3 |
| Forensic detail panels | ✅ | ✅ | ❌ |
| Engineering jargon (CVE IDs, rule codes) | ✅ | ✅ | ❌ |
| Business impact language | optional | ✅ | ✅ required |

### Density — information depth

| `summary` | `standard` | `forensic` |
|---|---|---|
| 4-block hero only (4 widgets max) | Hero + trends + milestones (8 widgets) | Full detail: score math, lint breakdown, all panels (16 widgets) |

Profile and density are URL-addressable (`?profile=executive&density=summary`) and persisted to localStorage per mode per user.

---

## WIDGET REGISTRY — 65 COMPONENTS, BUILD ALL IN THIS SPRINT

Every widget is a pure React component consuming a single typed DTO. No widget contains business logic. All 65 must be built in this sprint. They will be reused unchanged in the 2031 sprint.

### Widget contract (TypeScript)

```typescript
interface WorkspaceWidget<T extends ViewDTO> {
  dto: T;
  profile: ReportProfile;
  density: Density;
  loading?: boolean;
  error?: Error | null;
  onDrillDown?: (evidenceId: string) => void;  // every metric must be drillable
  className?: string;
}

// Widget rules enforced by architecture tests:
// ✅ Loading skeleton (component-level, visible within 100ms)
// ✅ Error state with useful message (not generic)
// ✅ Empty state that explains why (not blank)
// ✅ React.memo on every widget
// ✅ Every metric drillable to evidence
// ✅ Severity: colour + symbol + text (never colour alone)
// ❌ No business logic
// ❌ No severity computation (comes from DTO)
// ❌ No direct fetch() (use query hooks in page/mode layer)
// ❌ No imports from src/venruk/ Python modules
```

### Complete 65-widget catalog with mode compositions

Read `WIDGETS.md` for the full DTO specifications. The mode composition below is the authoritative mapping for StaticModeComposition:

| Widget | DTO | Modes |
|---|---|---|
| ExecutiveSummaryWidget | ExecutiveSummaryDTO | Executive, Insights |
| KPIWidget | KPIDTO | Executive, Insights |
| StatusWidget | GateStatusDTO | Executive, Delivery, Platform |
| FleetHealthWidget | FleetHealthDTO | Executive, Platform, Portfolio |
| MilestoneProgressWidget | MilestoneProgressDTO | Executive, Workflow, Delivery |
| EngineeringBriefWidget | EngineeringBriefDTO | Engineering, Repository |
| IndicatorStripWidget | IndicatorStripDTO | Engineering, Security, Executive |
| DecisionQueueWidget | DecisionQueueDTO | Engineering, AI |
| RecommendationCardWidget | RecommendationDTO | Engineering, AI, Security |
| RecommendationListWidget | RecommendationListDTO | Engineering, AI |
| TrendSparklineWidget | TrendSeriesDTO | All modes |
| TrendChartWidget | TrendSeriesDTO | Engineering, Executive, Insights |
| TimelineWidget | TimelineDTO | Engineering, Workflow |
| ArchitectureHealthWidget | ArchitectureHealthDTO | Engineering, Architecture |
| DependencyGraphWidget | DependencyGraphDTO | Architecture, Repository |
| CircularDependencyWidget | CircularDependencyDTO | Architecture |
| LayerViolationWidget | LayerViolationDTO | Architecture |
| ComplexityHeatmapWidget | ComplexityHeatmapDTO | Architecture, Repository |
| HotspotWidget | HotspotDTO | Repository, Engineering |
| TechnicalDebtWidget | TechnicalDebtDTO | Engineering, Architecture |
| SecurityBriefWidget | SecurityBriefDTO | Security |
| SecurityReachabilityWidget | ReachabilityDTO | Security |
| RiskDistributionWidget | RiskDistributionDTO | Security |
| VulnerabilityTrendWidget | VulnerabilityTrendDTO | Security |
| DependencyRiskWidget | DependencyRiskDTO | Security |
| SecretDetectionWidget | SecretDetectionDTO | Security |
| LicenseComplianceWidget | LicenseComplianceDTO | Security, Compliance |
| ExploitabilityWidget | ExploitabilityDTO | Security |
| AttackSurfaceWidget | AttackSurfaceDTO | Security |
| ComplianceWidget | ComplianceDTO | Compliance, Executive |
| PolicyViolationWidget | PolicyViolationDTO | Compliance |
| BenchmarkWidget | BenchmarkDTO | Engineering, Security |
| TestCoverageWidget | CoverageDTO | Quality |
| MutationTestingWidget | MutationDTO | Quality |
| DuplicationWidget | DuplicationDTO | Quality |
| CodeSmellWidget | CodeSmellDTO | Quality |
| MaintainabilityWidget | MaintainabilityDTO | Quality |
| ReliabilityWidget | ReliabilityDTO | Quality |
| BugDensityWidget | BugDensityDTO | Quality |
| PipelineHealthWidget | PipelineHealthDTO | Delivery |
| DeploymentHealthWidget | DeploymentHealthDTO | Delivery |
| LeadTimeWidget | LeadTimeDTO | Delivery |
| ChangeFailureWidget | ChangeFailureDTO | Delivery |
| MTTRWidget | MTTRDTO | Delivery |
| ReleaseReadinessWidget | ReleaseReadinessDTO | Delivery, Executive |
| WorkflowEfficiencyWidget | WorkflowEfficiencyDTO | Workflow |
| OwnershipWidget | OwnershipDTO | Ownership, Repository |
| TeamHealthWidget | TeamHealthDTO | Ownership, Executive |
| ReviewerLoadWidget | ReviewerLoadDTO | Workflow, Ownership |
| ContributorWidget | ContributorDTO | Ownership |
| BusFactorWidget | BusFactorDTO | Ownership |
| RepositoryRankingWidget | RepositoryRankingDTO | Portfolio |
| PortfolioTrendWidget | PortfolioTrendDTO | Portfolio |
| LanguageDistributionWidget | LanguageDistributionDTO | Portfolio |
| BenchmarkAgainstFleetWidget | FleetBenchmarkDTO | Portfolio |
| CorrelationWidget | CorrelationSummaryDTO | AI |
| RootCauseWidget | RootCauseDTO | AI |
| BlastRadiusWidget | BlastRadiusDTO | AI, Security |
| PredictionWidget | PredictionDTO | AI |
| ConfidenceWidget | ConfidenceDTO | AI |
| EvidenceWidget | EvidenceDTO | AI |
| SimilarIssueWidget | SimilarIssueDTO | AI |
| ExplainabilityWidget | ExplainabilityDTO | Explainability, AI |
| EvidenceTrailWidget | EvidenceTrailDTO | Explainability |
| ConfidenceBreakdownWidget | ConfidenceBreakdownDTO | Explainability |
| SourceAttributionWidget | SourceAttributionDTO | Explainability |
| RecommendationImpactWidget | RecommendationImpactDTO | Explainability |

---

## WORKSPACE COMPOSITION INTERFACE — CREATE IN THIS SPRINT

**This interface must be created in the Face Sprint so that the 2031 Sprint can replace the implementation without touching the widget components.**

```python
# src/venruk/platform/composition.py
from typing import Protocol

class WorkspaceCompositionStrategy(Protocol):
    """
    The interface separating Face (static) from 2031 (adaptive).
    Both produce the same output: an ordered list of WidgetDTO.
    Creating this interface in Face Sprint allows 2031 to swap the
    implementation without modifying a single widget component.
    """
    async def compose(
        self,
        projection: EngineeringProjection,
        context: WorkspaceContext,
        profile: ReportProfile,
        density: Density,
    ) -> list[WidgetDTO]: ...


class StaticModeComposition:
    """
    Face Sprint implementation. Fixed widget list per mode.
    Used by: Community, Free, Pro, Team tiers (controlled by TierFeatureGate in 2031 Sprint).
    """
    MODE_CONFIGS: dict[str, list[str]] = {
        "engineering": [
            "EngineeringBriefWidget", "DecisionQueueWidget", "RecommendationListWidget",
            "TrendChartWidget", "TechnicalDebtWidget", "ArchitectureHealthWidget",
            "BenchmarkWidget", "HotspotWidget",
        ],
        "executive": [
            "ExecutiveSummaryWidget", "KPIWidget", "StatusWidget", "FleetHealthWidget",
            "MilestoneProgressWidget", "ComplianceWidget", "PortfolioTrendWidget",
            "RecommendationCardWidget",
        ],
        "security": [
            "SecurityBriefWidget", "SecurityReachabilityWidget", "RiskDistributionWidget",
            "DependencyRiskWidget", "SecretDetectionWidget", "ExploitabilityWidget",
            "AttackSurfaceWidget", "ComplianceWidget",
        ],
        "platform": [
            "FleetHealthWidget", "PipelineHealthWidget", "DeploymentHealthWidget",
            "RepositoryRankingWidget", "ComplianceWidget", "PortfolioTrendWidget",
        ],
        "fleet": [
            "FleetHealthWidget", "RepositoryRankingWidget", "PortfolioTrendWidget",
            "BenchmarkAgainstFleetWidget", "LanguageDistributionWidget",
        ],
        "repository": [
            "EngineeringBriefWidget", "HotspotWidget", "DependencyGraphWidget",
            "OwnershipWidget", "TrendChartWidget", "TechnicalDebtWidget",
        ],
        "compliance": [
            "ComplianceWidget", "PolicyViolationWidget", "LicenseComplianceWidget",
            "AuditTrailWidget", "EvidenceTrailWidget",
        ],
        "trends": [
            "TrendChartWidget", "TrendSparklineWidget", "MilestoneProgressWidget",
            "VulnerabilityTrendWidget", "PortfolioTrendWidget",
        ],
        "benchmarks": [
            "BenchmarkWidget", "BenchmarkAgainstFleetWidget", "ConfidenceWidget",
        ],
    }
```

---

## WORKSPACE MODES — 9 STATIC VIEWS IN THIS SPRINT

Build all 9. Use StaticModeComposition with the widget lists above.

| Mode | Audience | Default profile | Default density |
|---|---|---|---|
| Engineering | Developers, lead engineers | `developer` | `standard` |
| Executive | CTO, VP Engineering | `executive` | `summary` |
| Security | Security engineers | `developer` | `standard` |
| Platform | Platform engineers | `lead` | `standard` |
| Fleet | Org admins | `lead` | `standard` |
| Repository | Repository owners | `developer` | `standard` |
| Compliance | Audit teams | `compliance` | `standard` |
| Trends | Engineering managers | `lead` | `standard` |
| Benchmarks | Platform + Venruk team | `developer` | `standard` |

**Fleet Mode:** When running on a single repo (no org scope), show a helpful message: "Fleet mode requires organisation scope — run `venruk fleet init` to connect your organisation." Never show empty tables.

**AI Mode, Insights Mode, Agent Mode are deferred to 2031 Sprint.** Do not build them. Do not build "coming soon" placeholders.

---

## WORKSPACE NAVIGATION

```
[Venruk wordmark]
──────────────────
[Repo name · Last scan: {timestamp}] [Scan now]
──────────────────
  Engineering      ← default landing
  Executive
  Security
  Platform
  Fleet
  Repository
  Compliance
  Trends
  Benchmarks
──────────────────
[Profile]  developer ▾
[Density]  standard ▾
[Settings]
```

Sidebar collapses to icon-only < 1280px. Drawer < 768px. Active mode, profile, density are URL-addressable and localStorage-persisted per mode per user.

Modes registered in `WorkspaceModeRegistry` — not hardcoded in router. Adding a mode = one registry entry.

---

## TESTING CONTRACT — REQUIRED IN THIS SPRINT

### Unit tests (milliseconds, deterministic — must run in CI)

```
tests/surface/test_workspace_builder_green.py
  - fixture snapshot → expected workspace fields
  - test that no presentation concerns are in EngineeringWorkspace

tests/surface/test_diff_engine_green.py
  - (fixture_a, fixture_b) → expected DiffResult
  - same inputs always produce same DiffResult (determinism gate)

tests/contracts/test_scan_report_schema_green.py
  - every ReportProfile → ScanReport validates against JSON Schema v1
  - same (snapshot_id, profile) → byte-identical ScanReport (determinism)
  - executive profile cannot contain developer-only fields (redaction test)
```

### Architecture tests (CI gate, named per convention)

```
tests/architecture/test_layer_imports_green.py
  - surface layer does not import from intelligence layer
  - surface layer does not import from scanners
  - widgets contain no business logic (AST check)

tests/architecture/test_layer_imports_red.py
  - TDD: constraints that will catch future violations
```

### Frontend architecture tests

```
src/venruk/dashboard/web/src/tests/architecture/
  widget-imports.test.ts     ← widgets cannot import from src/venruk/ Python
  mode-boundaries.test.ts    ← mode components consume DTOs only
  dto-compliance.test.ts     ← all component props reference generated DTO types
```

---

## PHASE STRUCTURE

### Phase 1 — Read, Confirm, Foundation · STOP AND SHOW MANU

No widgets. No views. Foundation only.

Deliverables:
- Read all 12 mandatory files
- Confirmation block: Next.js version, packages, routes, component names, ViewKind values, snapshot fields
- `WorkspaceCompositionStrategy` protocol + `StaticModeComposition` class created in `src/venruk/platform/composition.py`
- WorkspaceLayout shell (sidebar, header, main — enhance what exists)
- `WorkspaceModeRegistry` with all 9 modes registered, lazy-loaded
- Profile/density URL param persistence + localStorage
- Loading skeleton system (component-level)
- Error boundary system (workspace-friendly messages)
- TanStack Query client configured (stale-while-revalidate)
- TypeScript types aligned with ViewDTO shapes from projections/

**Gate: Manu opens shell, navigates all 9 modes (empty/skeleton), switches profiles/densities, sees URL update. Nothing else is built.**

---

### Phase 2 — Architecture Tests · STOP AND SHOW MANU

Build architecture tests BEFORE building features. They protect everything after.

Deliverables:
- `tests/architecture/test_layer_imports_green.py` — passes today
- `tests/architecture/test_layer_imports_red.py` — TDD constraints
- `tests/contracts/test_scan_report_schema_green.py` — determinism + redaction
- Frontend architecture tests in `web/src/tests/architecture/`
- Both CI gates green

**Gate: Any import violation causes CI failure. Gate confirmed before Phase 3.**

---

### Phase 3 — Engineering Mode · STOP AND SHOW MANU

The most important deliverable of this sprint. Build to the highest standard.

Deliverables:
- All 8 Engineering Mode widgets rendered from real BFF data
- 4-block hero assembled and correct on real `.venruk/store/snapshots/latest.json` data
- Full profile awareness working (developer/lead/executive redaction)
- Full density awareness working (summary/standard/forensic)
- Drill-down from every metric to evidence
- Loading skeleton, error state, empty state on every widget

**Gate: Product review — 5 personas (see below). Must pass before Phase 4.**

---

### Phase 4 — Executive + Security Modes · STOP

Deliverables:
- Executive Mode (zero jargon, zero CVE IDs at executive profile)
- Security Mode (reachability with evidence grades: confirmed/inferred/unknown)
- Profile redaction tested end-to-end

**Gate: Executive Mode passes no-jargon test. Security Mode shows reachability evidence grades.**

---

### Phase 5 — All Remaining Modes · STOP

Deliverables:
- Platform, Fleet, Repository, Compliance, Trends, Benchmarks modes
- Fleet Mode graceful fallback (single-repo message)
- All modes working with profile + density switching

**Gate: All 9 modes route-addressable, profile/density working in each.**

---

### Phase 6 — Polish, Accessibility, Performance · FINAL

Deliverables:
- Keyboard shortcuts: `g e` Engineering, `g s` Security, `g x` Executive, `?` help
- Command palette (⌘K / Ctrl+K)
- Shareable deep-link URLs for every workspace state
- Full keyboard navigation (Tab, Arrow, Escape)
- Severity encoded as colour + symbol + text everywhere (no colour alone)
- Responsive layout (icon sidebar < 1280px, drawer < 768px)
- Widget virtualization for finding lists > 100 items
- Bundle analysis: mode bundles ≤ 150kB gzipped
- WCAG 2.2 AA — axe-core CI gate
- Lighthouse performance budget CI gate
- Architecture tests green
- All existing Python tests pass
- Product review: 5 personas, all 9 modes

---

## PRODUCT REVIEW — MANDATORY BEFORE EACH GATE

Open the view and review as each of these people:

**Developer (morning ritual, < 2 minutes):**
- Engineering Mode: highest-priority action in under 10 seconds?
- Does the Decision Queue tell me something I didn't already know?
- Does the Engineering Brief read like a stand-up, not a metrics wall?
- Every number explains itself?

**Engineering manager (sprint planning):**
- Replaces what I currently do in Jira + spreadsheets?
- Shareable as a URL with my tech lead?
- Trends Mode — improving quarter-over-quarter?

**Security engineer (security review):**
- Confirmed reachability visible without digging?
- OWASP categories, CVE IDs present in Security Mode?
- Correlation panel shows something Semgrep alone wouldn't?

**CTO (5-minute review, Executive Mode):**
- Single piece of engineering jargon visible?
- Can I understand risk without knowing what a CVE is?
- Would I use this to prepare a board slide?
- Clearly different from SonarQube, GitHub Security, Semgrep?

**Platform engineer (Benchmarks):**
- Recall numbers visible and trending?
- Scanner health without running CLI commands?

**Any "no" = phase is not complete.**

---

## STOP-AND-ASK PROTOCOL

Stop and tell Manu before continuing if:

1. A BFF endpoint you need is not in `dashboard/server.py`
2. A ViewKind you need is not in `projections/models.py`
3. A DTO field you need is not in the ViewDTO from the BFF
4. You are about to write any Python backend code
5. You are about to add an npm package not in `package.json`
6. You are about to create a new REST endpoint
7. Any existing test is failing
8. A widget needs to compute something from raw data (projection layer missing a field)
9. You find an existing import that should be caught by an architecture test but isn't

---

## SUCCESS CRITERIA

### Architecture
- [ ] `WorkspaceCompositionStrategy` protocol exists in `src/venruk/platform/composition.py`
- [ ] `StaticModeComposition` implements it with correct widget lists
- [ ] Architecture CI tests exist with green/red naming — both green
- [ ] Layer import rules enforced in CI
- [ ] No widget component imports from `src/venruk/` Python modules

### Workspace
- [ ] All 9 modes registered, lazy-loaded, route-addressable
- [ ] Profile + density URL-addressable and localStorage-persisted
- [ ] WorkspaceModeRegistry working

### Engineering Mode
- [ ] 4-block hero renders from real `/api/workspace/view/{kind}` data
- [ ] Brief reads like a stand-up (product review passes)
- [ ] Decision Queue shows rationale for `developer`, hides for `executive`
- [ ] Indicator Strip: 4 named indicators, trend arrows, hover explanations
- [ ] Every metric drills to evidence

### All Modes
- [ ] 65 widgets exist as typed React components with loading/error/empty states
- [ ] Executive Mode: zero jargon at executive profile
- [ ] Security Mode: reachability evidence grades (confirmed/inferred/unknown)
- [ ] Fleet Mode: correct fallback on single-repo install

### Quality
- [ ] Severity = colour + symbol + text everywhere
- [ ] Loading skeleton < 100ms on every widget
- [ ] WCAG 2.2 AA (axe-core CI green)
- [ ] Lighthouse performance budget CI green
- [ ] Bundle: mode bundles ≤ 150kB gzipped
- [ ] All existing Python tests pass

### Testing
- [ ] Unit tests: DiffEngine determinism, ScanReport byte-identical, profile redaction
- [ ] Architecture tests: layer import rules enforced
- [ ] Contract tests: JSON Schema validation for all profiles

### Product
- [ ] Product review passes all 5 personas
- [ ] Engineering Mode passes stand-up test
- [ ] Executive Mode passes no-jargon test
- [ ] Workspace differentiates Venruk from SonarQube, GitHub Security, Semgrep

---

## ANTI-PATTERNS — NEVER

- ❌ `any` type in TypeScript
- ❌ Business logic in widget components
- ❌ Severity computed in React
- ❌ `fetch()` directly in components
- ❌ Hardcoded tenant IDs, repo IDs, scan IDs
- ❌ Colour-only severity
- ❌ Any new Python backend code
- ❌ New REST endpoints without Manu approval
- ❌ Importing from `src/venruk/` in React code
- ❌ Editing `src/venruk/dashboard/frontend/` (build output)
- ❌ Building AI Mode, Insights Mode, Agent Mode (2031 Sprint)
- ❌ npm packages without written justification
- ❌ Starting Phase 3 before Phase 2 architecture tests are green

---

## HOW TO RUN LOCALLY

```bash
# Terminal 1 — backend API + static server
venruk dashboard start
# or: uvicorn src.venruk.dashboard.server:app --reload --port 8000

# Terminal 2 — Next.js dev server (hot reload)
cd src/venruk/dashboard/web && npm run dev
# → http://localhost:3000  (proxies /api/* to localhost:8000)

# Build for production:
cd src/venruk/dashboard/web && npm run build
# Output → src/venruk/dashboard/frontend/ (served by FastAPI)
```

---

*Architecture Freeze v3 approved. Phase 5D — Web Console. Build the 65 widgets, the 9 static modes, the WorkspaceCompositionStrategy interface. Everything else builds on this. Build it to last.*
