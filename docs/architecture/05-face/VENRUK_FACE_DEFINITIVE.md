# VENRUK ENGINEERING WORKSPACE — THE FACE OF VENRUK
## Cursor Composer 2.5 · Final Implementation Prompt · Architecture Freeze v3
## Phase 5 Surface Expansion — Next-Gen Engineering Intelligence UI

#DONT IMPLEMENT ANTHING IN THE DOCUMENT, CONSIDER IT FOR BUILDING A DOCUMENT TO IMPLEMENT VENRUK FACE; DOCUMENT MAY WRITTEN IMPLEMENT;BUT IGNORE THOSE WORD, FOCUS ON BUILDING A MASTER VENTUK DOCUMENT: 

---

## MISSION STATEMENT

Build the **Engineering Workspace** — not a dashboard, not a metrics portal.

GitHub has dashboards. SonarQube has dashboards. Datadog has dashboards.

Venruk has an **Engineering Workspace** where:
- A developer opens it every morning and knows what to work on in 10 seconds
- A platform engineer guides the week's priorities from a single view
- A CTO understands engineering health in under 5 minutes
- A security engineer sees what is actually reachable and exploitable

This is the **public face of Venruk** for the next 5–10 years. Build it to that standard. No compromises. No shortcuts. No metric walls. Engineering intelligence first.

---

## WHAT ALREADY EXISTS — READ BEFORE TOUCHING ANYTHING

### The backend is complete. Do not rebuild it.

The entire Face pipeline is implemented and operational:

```
IntelligenceSnapshot (.venruk/store/snapshots/latest.json — live data)
      ↓
EngineeringWorkspace (workspace/models.py — presentation-free)
      ↓
Engineering Intelligence Services (intelligence/services/ — deterministic)
      ↓
ProjectionBuilder (projections/builder.py) → ViewDTO + WidgetDTO
      ↓
ReadModelCache (projections/cache.py)
      ↓
FaceService (app/face_service.py) — orchestrates everything
      ↓
FastAPI BFF (dashboard/server.py) — serves the Next.js app
```

| What exists | Where |
|---|---|
| `IntelligenceSnapshot` | `src/venruk/contracts/` + `.venruk/store/snapshots/` |
| `ScanReport v1 schema` | `src/venruk/contracts/scan_report/schema_v1.json` |
| `ReportProfile` enum | `src/venruk/contracts/` |
| `ViewKind` enum | `src/venruk/projections/models.py` |
| `ProjectionBuilder` | `src/venruk/projections/builder.py` |
| `ReadModelCache` | `src/venruk/projections/cache.py` |
| `ProjectionRegistry` + widget catalog | `src/venruk/projections/` |
| `FaceService` | `src/venruk/app/face_service.py` |
| `Diff Engine` | `src/venruk/workspace/diff.py` |
| Intelligence Services (brief, queue, recs, risk, momentum) | `src/venruk/intelligence/services/` |
| Trend Store | `src/venruk/intelligence/trends.py` |
| PostgreSQL + RLS (multi-tenancy) | `migrations/` |
| JWT / RBAC | `src/venruk/trust/` |
| MCP tools | `src/venruk/integrations/mcp_server.py` |

### The frontend shell exists — enhance it, don't restart it

```
src/venruk/dashboard/web/              ← Next.js 14 App Router source
    src/
        app/                           ← App Router pages (exists)
        components/                    ← Sidebar, DashboardShell, some widgets (exists)
        lib/                           ← types (exists)
    package.json                       ← dependencies (read before adding anything)
    next.config.mjs                    ← exports build to ../frontend/

src/venruk/dashboard/frontend/         ← Built output (NEVER edit — npm run build writes here)
src/venruk/dashboard/server.py         ← FastAPI BFF
src/venruk/dashboard/models/db.py      ← SQLAlchemy models
src/venruk/dashboard/store_sync.py     ← Store sync bridge
```

### Live API endpoints (use these — do not create new ones without asking)

```
GET  /api/workspace/dashboards          → list of ViewKind tabs + metadata
GET  /api/workspace/view/{kind}         → ViewDTO + widgets for the ViewKind
GET  /api/workspace/report              → ScanReport v1 JSON
GET  /api/workspace/trends              → trend time series (health, risk, debt)
GET  /api/workspace/persona/{persona}   → shortcut routing (pr, repo, fleet, audit)
```

### Existing ViewKind values (from projections/models.py — verify by reading the file)

```
engineering    — Engineer primary view (The Face)
executive      — CTO / VP / Director
security       — Security engineers
platform       — Platform engineers
fleet          — Org admin / multi-repo
repository     — Repository owners
compliance     — Audit / governance
policy         — Policy enforcement view
trends         — Historical trend view
```

### The dogfood terminal dashboard (reference for data shape — do not replace)

`scripts/venruk_dashboard.py` is the Python/Rich terminal implementation of the 4-block hero, profile modes, and density modes. It runs on real `.venruk/store/snapshots/latest.json` data. Read it to understand the data shape and UX before building React components.

---

## MANDATORY READS — IN THIS ORDER

```
1.  src/venruk/dashboard/web/package.json              ← exact dependencies
2.  src/venruk/dashboard/web/src/app/                  ← existing page structure
3.  src/venruk/dashboard/web/src/components/           ← existing Sidebar, DashboardShell, widgets
4.  src/venruk/dashboard/web/src/lib/                  ← existing types
5.  src/venruk/dashboard/server.py                     ← BFF endpoints (exact routes)
6.  src/venruk/projections/models.py                   ← ViewKind + DashboardKind enums
7.  src/venruk/projections/catalog.py                  ← widget catalog definitions
8.  src/venruk/contracts/scan_report/schema_v1.json    ← ScanReport v1 (law)
9.  .venruk/store/snapshots/latest.json                ← REAL live data — this is what the
                                                           frontend displays; understand every field
10. src/venruk/app/face_service.py                     ← Face pipeline seam
11. FACE_FREEZE_v3_ARB_REPORT.md                       ← Architecture law (read §17 first)
12. scripts/venruk_dashboard.py                        ← Dogfood: data shape + UX reference
```

After reading, write a confirmation block at the top of your first new file:
- Next.js version (from package.json)
- Existing npm packages
- Existing page routes in app/
- Existing component names in components/
- ViewKind values confirmed from projections/models.py
- Fields in `.venruk/store/snapshots/latest.json`

**Stop and tell Manu if any path does not exist or if the actual content differs from what this prompt describes.**

---

## ARCHITECTURE LAW — NEVER VIOLATE

From FACE_FREEZE_v3_ARB_REPORT.md §4:

```
FORBIDDEN (will break the architecture):

  React component → src/venruk/ Python modules (direct import)
  React component → Scanner internals
  Widget → business logic computation
  Widget → severity calculation
  Widget → direct fetch() (use query hooks only)
  DX layer → EngineeringWorkspace directly (use ViewDTO or ScanReport)
  Any new Python backend code in this sprint
```

The frontend is a **consumer**, not a compute layer. Everything it displays comes from `/api/workspace/view/{kind}` or `/api/workspace/report`. Period.

---

## DESIGN PHILOSOPHY — THE LAW OF THE WORKSPACE

**Every screen flows:**
```
Engineering Story → Engineering Insight → Engineering Decision → Engineering Action
```

**Never:**
```
Metric → Chart → Table → Another Chart → More Metrics
```

### Three design laws that cannot be broken

**Law 1 — Every KPI answers "So what?"**
"3,944 lint issues" is not insight. "Lint debt rose 8% and now blocks Wave B" is insight. Every number on screen must have an interpretation attached.

**Law 2 — Every widget answers exactly one question.** State it visibly. Not two questions. One.

**Law 3 — Every screen ends with actions.** Not suggestions, not ideas. Ranked, executable, effort-estimated actions with owners.

---

## THE PRIMARY LAYOUT — 4-BLOCK HERO IA

This is the Engineering Mode landing. It is the first thing every user sees. Make it exceptional.

```
┌──────────────────────────────────────────────────────────────────┐
│  ENGINEERING BRIEF                                                │
│  3-5 sentences. The stand-up summary your team lead would write. │
│  Links to evidence inline. AI-ready, not AI-required.            │
├───────────────────────────────────┬──────────────────────────────┤
│  DECISION QUEUE                   │  RISK DELTA                  │
│  Top 5 ranked actions             │  Since last scan:            │
│  [title] [rationale]              │  +N introduced               │
│  [effort: XS/S/M/L]              │  −M fixed                    │
│  [confidence: high/med/low]       │  ↑K regressed                │
│  [owner] [command if dev profile] │  [since timestamp]           │
├───────────────────────────────────┴──────────────────────────────┤
│  INDICATOR STRIP  (4 named indicators — never one composite grade)│
│  Lint debt ▼281  |  Recall 92%  |  Taint 87%  |  CI 5/5 ●      │
│  Each: name | value | trend | severity | explanation on hover    │
└──────────────────────────────────────────────────────────────────┘
```

**Repository Health as a single grade is rejected.** It appears as one named indicator in the strip. Click reveals composition. It never dominates the landing.

The dogfood `scripts/venruk_dashboard.py` implements this in Python. The shape of the data, the 4 indicators, the decision queue, the risk delta — all demonstrated there. The React version renders the same data beautifully in a browser.

---

## PROFILE MODES — WIRE THROUGH EVERY WIDGET AND EVERY VIEW

These come from `ReportProfile` in `src/venruk/contracts/`. Read the existing enum. Do not redefine it.

### What each profile shows / hides

| | `developer` | `lead` | `executive` |
|---|:---:|:---:|:---:|
| Fix commands (`$ ruff check...`) | ✅ | ❌ | ❌ |
| Decision rationale (full) | ✅ | ✅ | ❌ |
| Score breakdown math | ✅ | ✅ | ❌ |
| Decisions shown | top 5 | top 5 | top 3 |
| Forensic detail panels | ✅ | ✅ | ❌ |
| Engineering jargon (CVE IDs, rule codes) | ✅ | ✅ | ❌ |
| Business impact language | optional | ✅ | ✅ required |

### Density modes — information depth

| `summary` | `standard` | `forensic` |
|---|---|---|
| 4-block hero only | Hero + trends + milestones | Full: score math, category breakdown, gate details |

Profile and density are URL-addressable (`?profile=executive&density=summary`) and persisted to localStorage per view per user.

---

## THE WORKSPACE VIEWS — FULL SPECIFICATIONS

The backend has defined ViewKind values for all of these. Read `projections/models.py` and `projections/catalog.py` to find the exact enum values before routing.

---

### View 1 — Engineering (PRIMARY — The Face)

**This is the signature product. Build it deepest. Build it best. 80% of all usage.**

Default profile: `developer`
Default density: `standard`

Landing: 4-block hero (Brief + Queue + Delta + Indicators).

Below the hero (progressive disclosure based on density):

**Standard density adds:**
- Repository Health trend sparkline (30-day, click to expand with composition)
- Architecture Health panel (layer violations, dependency cycles, dead modules, complexity trend)
- Risk Intelligence panel (reachable vs theoretical, OWASP coverage, attack surface summary, evidence grade: confirmed/inferred/unknown)
- Technical Debt panel (trend + category breakdown + burn-down to milestones)
- Correlation panel (native findings vs external scanner findings, what correlation uniquely surfaced)
- Recommendation Center (top 5 actions, ranked by `impact × reachability × confidence / effort`)

**Forensic density adds:**
- Full score breakdown (every component, clickable)
- Top lint/finding categories with per-category trend
- CI gate status (all gates, last run timestamp)
- Ownership coverage (unowned modules, owner distribution)
- Full recommendation list with all 9 fields
- Engineering timeline (6-month, all metrics)

Every number links to evidence. Every recommendation has rationale, effort band, confidence, owner, and expected improvement. No dead ends.

---

### View 2 — Executive

**Zero engineering jargon. Zero rule IDs. Zero CVE numbers. Zero scanner names. Zero tool output.**

Default profile: `executive`
Default density: `summary`

The executive profile enforces redaction automatically at the BFF layer. The view reinforces it structurally: if a field requires engineering knowledge to interpret, it does not appear.

Content:
- Executive Brief (3 sentences max, business language only, no technical terms)
- Repository Health indicator + direction arrow (improving / stable / degrading — with a 1-sentence explanation)
- Business Risk summary ("2 critical vulnerabilities with confirmed attack paths, up from 1 last week")
- Engineering Progress (is the team improving, maintaining, or regressing? direction + 1-line evidence)
- Delivery Health (release-ready yes/no, with one sentence of reason)
- Top 3 Priorities (business language: "Reduce attack surface in payment module", not rule IDs)
- Engineering Trend sparklines (3 lines: health, risk, velocity — 6-month view)

Do not add any panel or field that would make sense only to an engineer. If it would confuse a VP who last wrote code 5 years ago, it belongs in Engineering view, not here.

---

### View 3 — Security

**Speaks security-native language — CVE IDs, OWASP categories, CWE numbers, CVSS scores, attack paths.**

Default profile: `developer` (security engineers are technical)

Content:
- Security Brief (narrative: what are the top reachable risks and why do they matter)
- Reachability Analysis — the differentiator:
  - Confirmed reachable: findings with verified attack paths (show the path)
  - Inferred reachable: findings likely reachable based on graph analysis
  - Unknown: findings without reachability data
  - Evidence grade badge on every finding
- OWASP Top 10 coverage dashboard (which categories have findings, severity, trend)
- Dependency Risk (CVEs in dependencies, CVSS scores, exploitability)
- Secrets Detection (found, suppressed, remediated, locations)
- Attack Surface (entry points, data flows, critical sinks)
- SBOM summary (component count, license risk, known CVEs)
- Compliance status (SOC2/ISO27001/PCI control mapping where available)
- Correlation panel (security lens: what deduplication found that Semgrep/CodeQL alone missed)
- Risk Distribution (severity × reachability heat map)
- Security trend (reachable critical findings over time — is the attack surface growing or shrinking?)

---

### View 4 — Platform

**For platform engineers managing scanner health, rule packs, specialist integrations.**

Default profile: `lead`

Content:
- Specialist run status (which scanners ran, recall %, last run time)
- Rule pack coverage (which rule packs active, version, coverage)
- External runner integration status (Semgrep, Trivy, other runners: installed/enabled/last run)
- Copilot capabilities status
- Pipeline health (scan duration, stage breakdown, SLA compliance)
- Platform policy compliance
- Scanner benchmark panel (recall, precision, taint coverage per scanner)

---

### View 5 — Fleet

**Multi-repository view for org admins. Requires org scope.**

Default profile: `lead`

**Handle single-repo gracefully:** If running on a single repo (not org scope), show a clear "Fleet view requires organization scope" message with setup instructions. Do not show empty tables.

Content (when org scope available):
- Fleet health overview (N repos: M healthy, K degrading, J critical — with counts)
- Repository portfolio (sortable table: by health trend, by risk, by debt, by scan age)
- Org-level risk aggregation (total critical reachable risks across fleet)
- Policy compliance matrix (which policies, which repos violate)
- Stale repository alerts (repos not scanned in >7 days)
- Fleet trend (org-level health over 30 days)

---

### View 6 — Repository

**Deep dive on the repository itself — metadata, structure, ownership.**

Default profile: `developer`

Content:
- Repository metadata (name, primary language, age, size, last scan time)
- Technology stack (languages by LOC, frameworks detected, test coverage proxy)
- Module health map (per-module health if available)
- Dependency health (internal deps, external deps, circular deps, outdated)
- Ownership coverage (CODEOWNERS coverage %, unowned modules, owner distribution)
- Code quality distribution by module
- Complexity trend (architecture complexity over time)

---

### View 7 — Compliance / Governance

**For audit teams, compliance officers, governance workflows.**

Default profile: `compliance`

Content:
- Compliance Brief (what controls are at risk, what is meeting requirements)
- Control mapping (findings mapped to SOC2/ISO27001/PCI controls where available)
- Policy violation summary (which policies, severity, trend)
- Suppression audit trail (what was suppressed, by whom, why, when)
- Evidence export links (SARIF, PDF, signed ScanReport for auditors)
- Compliance trend (policy compliance over time)
- Decision records (accepted risks, with actor, reason, evidence — Phase 6 hooks ready)

---

### View 8 — Trends

**Historical evolution across all dimensions. Retrospective and forecasting.**

Default profile: `lead`

Content:
- Engineering Health trend (6-month, sparkline + full chart on expand)
- Risk trend (total reachable risks over time)
- Architecture trend (violations, cycles, complexity)
- Technical Debt trend (total debt, categories, burn-down trajectory)
- Benchmark quality trend (recall, precision, taint coverage over time)
- Milestone progress (burn-down toward targets with projected completion dates)
- Momentum indicators (is the trajectory improving or worsening — direction arrows)

---

### View 9 — Benchmarks

**For Venruk team and lead engineers verifying scanner quality.**

Default profile: `developer`

Content:
- Scanner Recall % (vs benchmark manifest v{N}, {M} samples)
- Precision % (false positive rate)
- Taint Coverage (sources discovered, sinks discovered, reachable paths covered)
- Per-language corpus health (Java, Go, Python, etc.)
- Performance gate status (which gates pass/fail)
- Benchmark trend (30-day per-metric sparklines)
- OWASP recall by category

---

## WIDGET SYSTEM

The backend widget catalog is defined in `src/venruk/projections/widgets/`. Read it. Build the React components that render what the catalog defines. Match the catalog exactly — do not invent widget types.

### Widget component contract (TypeScript)

```typescript
interface WorkspaceWidget<T extends ViewDTO> {
  dto: T;                                  // typed — never 'any', never 'unknown' without narrowing
  profile: ReportProfile;                  // from existing enum
  density: Density;                        // 'summary' | 'standard' | 'forensic'
  loading?: boolean;                       // show skeleton when true
  error?: Error | null;                    // show error state when set
  onDrillDown?: (evidenceId: string) => void;  // every metric must be drillable
  className?: string;
}
```

### Widget quality requirements

- ✅ Loading skeleton (not spinner) — always visible within 100ms
- ✅ Error state with useful message (not generic "something went wrong")
- ✅ Empty state that explains why (not blank space)
- ✅ Every metric is click-able to drill into evidence
- ✅ Severity always encoded as colour + symbol + text (never colour alone — accessibility)
- ✅ `React.memo` on every widget
- ✅ Profile-aware: executive profile never receives rationale or commands
- ✅ Density-aware: summary density shows minimal data only
- ❌ No business logic (no `if risk > 7 then 'critical'` — severity comes from DTO)
- ❌ No severity computation (it comes from the DTO, not calculated in React)
- ❌ No direct fetch() in widget body (use TanStack Query hooks in the page/mode layer)
- ❌ No imports from Python source files

### Required widget components (read catalog first, build to match)

At minimum, implement these:
- `EngineeringBriefWidget` — narrative brief, profile-aware verbosity
- `DecisionQueueWidget` — ranked actions, collapsible rationale, profile-aware commands
- `RiskDeltaWidget` — introduced/fixed/regressed with timestamps
- `IndicatorStripWidget` — 4 named indicators, trend arrows, hover explanations
- `TrendSparklineWidget` — compact sparkline with direction indicator
- `TrendChartWidget` — full chart for forensic density
- `RecommendationCardWidget` — single recommendation with all 9 fields
- `RecommendationListWidget` — ranked list, sortable by impact/effort/confidence
- `ArchitectureHealthWidget` — violations, cycles, complexity, trend
- `RiskDistributionWidget` — severity × reachability breakdown
- `CorrelationWidget` — native vs external, deduplication, unique findings
- `BenchmarkWidget` — recall, precision, taint, per-language
- `OwnershipWidget` — coverage map, gaps, distribution
- `MilestoneProgressWidget` — burn-down with target and projected date
- `FleetHealthWidget` — repo portfolio (graceful degradation to single-repo message)
- `SecurityReachabilityWidget` — confirmed/inferred/unknown breakdown with evidence grades
- `ExecutiveSummaryWidget` — brief + 3 priorities + trend in business language

---

## WORKSPACE NAVIGATION

```
[Venruk wordmark]
──────────────────────
[Repo name]
[Last scan: {timestamp}]
[Scan now button]
──────────────────────
  Engineering          ← default landing (always)
  Executive
  Security
  Platform
  Fleet
  Repository
  Compliance
  Trends
  Benchmarks
──────────────────────
[Profile]  developer ▾
[Density]  standard ▾
──────────────────────
[Settings]
```

Sidebar collapses to icon-only on narrow viewports (< 1280px). On mobile (< 768px), sidebar becomes a drawer.

Active view, profile, and density are URL-addressable:
- `/workspace/engineering?profile=lead&density=forensic`
- `/workspace/executive?density=summary`
- `/workspace/security?profile=developer&density=standard`

User preferences (last view, last profile, last density, collapsed panel states) persist to localStorage per repo.

Views loaded via a `WorkspaceViewRegistry` — not hardcoded in router. Adding a new view = one registry entry.

---

## PHASE STRUCTURE — MANDATORY GATES

Do not begin a phase until the previous phase gate is reviewed and approved by Manu.

### Phase 1 — Read, Confirm, Foundation · STOP AND SHOW MANU

**No widgets. No views. Just foundation and confirmation.**

Deliverables:
- Read all 12 mandatory files
- Post a confirmation block: Next.js version, existing packages, existing routes, existing component names, ViewKind values, fields in latest.json
- Enhance or replace WorkspaceLayout shell (sidebar + header + main area — keep what works, improve what doesn't)
- WorkspaceViewRegistry implementation
- Profile/density URL param persistence + localStorage
- Loading skeleton system (component-level, not page-level)
- Error boundary with workspace-friendly messages
- Query client setup (TanStack Query with stale-while-revalidate)
- TypeScript types generated from or aligned with ViewDTO shapes in projections/

**Gate: Manu sees the workspace shell, navigates all 9 views (even if content is skeleton), switches profiles and densities, sees URL update. Nothing more is built.**

---

### Phase 2 — Engineering Mode — 4-Block Hero · STOP AND SHOW MANU

**The most critical deliverable of the entire sprint. Build it to the highest standard. Do not rush this.**

Deliverables:
- `EngineeringBriefWidget` — narrative, profile-aware, links to evidence
- `DecisionQueueWidget` — ranked, effort-adjusted, confidence-badged, profile-aware
- `RiskDeltaWidget` — delta since last scan with timestamp and severity encoding
- `IndicatorStripWidget` — 4 named indicators, click to expand explanation
- The 4-block hero layout assembled and rendering from real `/api/workspace/view/engineering` data
- Profile switching working end-to-end in this view

**Gate: Manu runs the product review (5 personas listed below) on Engineering Mode landing. Must feel like a morning stand-up, not a metrics wall. Only advance after this passes.**

---

### Phase 3 — Engineering Mode — Full Content · STOP AND SHOW MANU

Deliverables:
- All remaining Engineering Mode panels (architecture, risk, debt, correlation, recommendations, timeline)
- `RecommendationCardWidget` and `RecommendationListWidget` with full 9-field display
- `ArchitectureHealthWidget`, `CorrelationWidget`, `MilestoneProgressWidget`
- Collapsible panels with state persistence
- Drill-down from every metric to evidence
- Forensic density fully functional (full score breakdown, category breakdown, gate status)

**Gate: Engineering Mode passes forensic density review — staff engineer persona.**

---

### Phase 4 — Executive + Security Modes · STOP AND SHOW MANU

Deliverables:
- Executive Mode complete (zero jargon, enforced at profile layer)
- Security Mode complete (reachability analysis, OWASP, SBOM, attack surface)
- `SecurityReachabilityWidget` with confirmed/inferred/unknown evidence grades
- `ExecutiveSummaryWidget` with business-language only

**Gate: Executive Mode passes no-jargon test (CTO persona). Security Mode passes reachability test (security engineer persona).**

---

### Phase 5 — Platform + Fleet + Repository Modes · STOP AND SHOW MANU

Deliverables:
- Platform Mode (scanner health, rule packs, copilot capabilities, pipeline health)
- Fleet Mode (org portfolio view, graceful single-repo fallback)
- Repository Mode (metadata, stack, modules, ownership)
- `FleetHealthWidget` with single-repo graceful degradation

**Gate: Platform Mode reviewed as a platform engineer. Fleet Mode shows correct fallback on single-repo install.**

---

### Phase 6 — Compliance + Trends + Benchmarks Modes

Deliverables:
- Compliance/Governance Mode (control mapping, suppression audit, evidence export links)
- Trends Mode (6-month historical evolution, milestone burn-down, momentum)
- Benchmarks Mode (recall, precision, taint, corpus health per language)

**Gate: Compliance Mode shows correct suppression audit trail. Trends Mode shows direction clearly.**

---

### Phase 7 — Architecture Tests + Polish · FINAL

Deliverables:
- `tests/architecture/test_workspace_boundaries_green.py` — constraints that pass today
- `tests/architecture/test_workspace_boundaries_red.py` — TDD constraints in progress
- `src/venruk/dashboard/web/src/tests/architecture/` — TypeScript boundary tests
- Full keyboard navigation (Tab, Arrow, Escape) across workspace
- Responsive layout (drawer sidebar < 768px, icon sidebar < 1280px, full sidebar ≥ 1280px)
- Widget virtualization for lists > 100 items
- Bundle analysis (mode bundles ≤ 150kB gzipped)
- Final product review — all 5 personas, all 9 views
- Confirm all existing Python tests still pass (`make check` equivalent)

---

## ARCHITECTURE TESTS — NAMING CONVENTION

The codebase uses `test_*_green.py` / `test_*_red.py` throughout. Match this convention.

**Do NOT name tests `test_architecture.py`.**

Name them:
- `test_workspace_boundaries_green.py` — passing constraints
- `test_workspace_boundaries_red.py` — TDD constraints (expected to fail until implementation catches up)

This matches `test_ga5a_green.py`, `test_ga5a_red.py` throughout the test suite.

---

## STOP-AND-ASK PROTOCOL

Stop and tell Manu before continuing if:

1. An endpoint you need is not in `dashboard/server.py`
2. A ViewKind you need is not in `projections/models.py`
3. A field you need is not in the ViewDTO returned by the BFF
4. You are about to write any Python backend code
5. You are about to add an npm package not in `package.json`
6. You are about to create a new REST endpoint
7. The existing Sidebar or DashboardShell components have problems you need to work around
8. The `latest.json` snapshot doesn't contain data you expected
9. Any existing Python test is failing
10. You discover an existing component that contradicts what this prompt says

---

## PRODUCT REVIEW — MANDATORY BEFORE EACH PHASE GATE

Before declaring any phase complete, open the view and review it as each of these people:

**Developer — morning ritual (< 2 minutes):**
- Engineering Mode: Can I find today's highest-priority action in under 10 seconds?
- Does the Decision Queue give me something I didn't already know?
- Does the Engineering Brief read like a stand-up, not a report?
- Does every number on screen explain itself?

**Engineering manager — sprint planning:**
- Engineering/Recommendations: Does this replace what I currently do in Jira + spreadsheets?
- Can I share this as a URL with my tech lead?
- Does Trends Mode tell me if we're improving quarter-over-quarter?

**Security engineer — security review:**
- Security Mode: Can I see which findings have confirmed reachability?
- Are OWASP categories and CVE IDs present without needing to dig?
- Does the correlation panel show me something Semgrep alone wouldn't?

**CTO — 5-minute review (Executive Mode):**
- Is there a single piece of engineering jargon on this screen?
- Can I understand "what is our engineering risk right now" without knowing what a CVE is?
- Would I use this as the basis for a board slide?
- Does this clearly differentiate Venruk from SonarQube, GitHub Security, and Semgrep?
- Does it feel like Engineering Intelligence, not a scanner dashboard?

**Platform engineer — Venruk health check (Benchmarks):**
- Are recall numbers visible and trending?
- Can I see scanner health without running CLI commands?

**If any answer is no — the phase is not complete. Do not advance.**

---

## SUCCESS CRITERIA — SPRINT DONE WHEN ALL ARE TRUE

### Foundation
- [ ] All 12 mandatory files read, confirmed in Phase 1 report
- [ ] Existing page routes, components, types confirmed and listed
- [ ] WorkspaceViewRegistry working (9 views registered, lazy-loaded)
- [ ] Profile and density URL-addressable and localStorage-persisted

### Engineering Mode
- [ ] 4-block hero renders from real `/api/workspace/view/{engineering-kind}` data
- [ ] Brief reads like a stand-up summary (product review must pass)
- [ ] Decision Queue shows rationale for `developer`, hides it for `executive`
- [ ] Indicator Strip: 4 named indicators, trend arrows, hover explanations
- [ ] Every metric drills into evidence
- [ ] Forensic density shows score breakdown, category breakdown, gate details

### All Views
- [ ] All 9 views are route-addressable
- [ ] Profile switching works in every view (developer / lead / executive)
- [ ] Density switching works in every view (summary / standard / forensic)
- [ ] Executive Mode contains zero engineering jargon at executive profile
- [ ] Fleet Mode shows correct fallback message on single-repo install
- [ ] Security Mode shows evidence grade (confirmed/inferred/unknown) on every risk

### Quality
- [ ] All severity encoded as colour + symbol + text (never colour alone)
- [ ] Loading skeleton in every widget (visible within 100ms)
- [ ] Error state in every widget (useful message, not generic)
- [ ] Empty state in every widget (explains why, not blank)
- [ ] Keyboard navigation across full workspace
- [ ] Architecture tests exist with correct green/red naming
- [ ] All existing Python tests pass

### Product
- [ ] Product review passes for all 5 personas
- [ ] Engineering Mode landing passes stand-up test (stand-up, not metrics wall)
- [ ] Executive Mode passes no-jargon test
- [ ] Security Mode shows reachability evidence grades
- [ ] The workspace differentiates Venruk from SonarQube, GitHub Security, Semgrep

---

## ANTI-PATTERNS — NEVER DO THESE

### Technical
- ❌ `any` type in TypeScript (use typed DTOs or `unknown` + narrowing)
- ❌ Business logic in widget components
- ❌ Severity computed in React (`if score > 7 → 'critical'` — comes from DTO)
- ❌ `fetch()` directly in components (use TanStack Query hooks)
- ❌ Hardcoded tenant IDs, repo IDs, or scan IDs
- ❌ Colour-only severity (must have symbol + text too)
- ❌ Any new Python code
- ❌ New REST endpoint without telling Manu

### Architecture
- ❌ Importing from `src/venruk/` Python modules in React code
- ❌ Calling scanner internals from the BFF
- ❌ Duplicating computation that already exists in the backend
- ❌ Editing `src/venruk/dashboard/frontend/` (it's the build output — `npm run build` writes here)

### Process
- ❌ Advancing a phase without Manu reviewing the gate
- ❌ Starting Phase 2 before Phase 1 gate confirmation
- ❌ Building AI Mode, Insights Mode, or Agent Mode (these are Gen6/Phase 6/Gen8 — deferred)
- ❌ Adding npm packages without a written reason why no existing package works

---

## GENERATION DEFERRAL CLARITY

This sprint implements the **Phase 5 surface expansion** of Architecture Freeze v3. It does not implement future generations.

| Feature | When | Do not build now |
|---|---|---|
| AI-augmented briefs (AI as author) | Gen6 | ❌ |
| Semantic code search | Gen5 | ❌ |
| Repository Memory | Gen5 | ❌ |
| Agent actions / auto-PR | Gen8 | ❌ |
| Decision Records UI | Phase 6 | ❌ |
| Cross-repo semantic insights | Gen7 | ❌ |

The backend has reserved extension points for all of these. Do not implement them. Do not build placeholder "coming soon" UI for them. The workspace is complete without them.

---

## HOW TO RUN LOCALLY

```bash
# Terminal 1 — start the backend API + static server
venruk dashboard start
# or: uvicorn src.venruk.dashboard.server:app --reload --port 8000

# Terminal 2 — hot-reload Next.js dev server
cd src/venruk/dashboard/web && npm run dev
# → http://localhost:3000 (proxies /api/* to localhost:8000)
```

Build for production:
```bash
cd src/venruk/dashboard/web && npm run build
# Output → src/venruk/dashboard/frontend/ (served by FastAPI)
```

---

*Architecture Freeze v3 approved 2026-06-28. Wave B not started. This is the Face of Venruk — build it to last 10 years.*
