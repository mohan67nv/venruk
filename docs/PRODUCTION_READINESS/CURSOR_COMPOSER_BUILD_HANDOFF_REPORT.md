# Venruk Build Handoff Report — Cursor Composer → Claude Fable

**Purpose:** Forward-thinking context for competitive enhancement discussions.  
**Audience:** Claude Fable (strategy + architecture partner)  
**Author:** Cursor Composer (implementation agent)  
**Date:** 2026-07-20 (updated)  
**Branch:** `dev` @ commit `a9f1849` (Wave 2 G-25 pushed; Wave 3 not started)  
**Authority:** [99_MASTER_PRODUCTION_SPRINT_PLAN.md](./99_MASTER_PRODUCTION_SPRINT_PLAN.md) · [01_LIVE_EXECUTION_STATUS.md](./01_LIVE_EXECUTION_STATUS.md)

---

## 0. What Venruk is — product definition (read this first)

### 0.1 One-line definition

**Venruk is a CTO-in-a-Box engineering intelligence platform.** It scans codebases, builds a unified engineering model, helps teams understand and fix problems, publishes knowledge artifacts, and learns from outcomes — locally via CLI or through a web dashboard (Face).

It is **not** a single-purpose AI PR reviewer. Competitors like Greptile optimize one step (PR comments). Venruk owns the **full engineering system loop**:

```
Install → Scan → Understand → Fix → Document → Learn
```

**North-star customer outcome (Day One):** Stranger → install → connect repo → first scan → first blueprint → dashboard delight in **< 15 minutes**.

**North-star PR outcome (PR Velocity):** Install GitHub App → open PR → Check + review comment in **< 3 minutes** — table stakes for acquisition, scheduled in P-08.

**North-star moat outcome (Platform Velocity):** Customers stay for portfolio intelligence, fix-with-proof, outcome learning, executive artifacts, and local/cloud unity — things point PR tools cannot copy quickly.

### 0.2 Who Venruk serves

| Persona | Primary value today | Primary workspace |
|---------|---------------------|-------------------|
| **Solo developer / founder** | Fast scan, CLI, local dashboard, AI ask | Engineering + CLI |
| **Engineering lead** | Findings, fix queue, architecture graphs, exports | Engineering + Execution |
| **Platform / DevOps team** | Fleet view, org portfolio, scan history | Organization |
| **Security / compliance** | Reachability, SARIF, security lens graphs | Engineering (Security mode) |
| **CTO / executive** | Reports, passport, benchmarks *(partial)* | Knowledge + Executive modes *(planned)* |

Customer segments are wired via `useCustomerSegment()` — solo vs org nav visibility and tier gates (P-05 Wave 1).

### 0.3 Three-layer product model

Venruk separates **architecture** (frozen) from **product capabilities** (evolvable) from **presentation** (what users touch):

```
┌─────────────────────────────────────────────────────────────┐
│  PRESENTATION — what users interact with                    │
│  • CLI (`venruk scan`, `venruk graph`, `venruk fix`, …)     │
│  • Face dashboard (Next.js static export + FastAPI BFF)     │
│  • HTTP API (`/v1/api/*`)                                   │
│  • Exports (PDF, HTML, SARIF, Mermaid, Markdown)            │
└───────────────────────────┬─────────────────────────────────┘
                            │ consumes
┌───────────────────────────▼─────────────────────────────────┐
│  PRODUCT CAPABILITIES (PC-01 … PC-08) — user-facing programs│
│  Identity, Voice, Fix Agent, Copilot, Enterprise, Execution,│
│  Knowledge Publishing, Organization Learning                │
│  Registry: src/venruk/product/registry.py                   │
└───────────────────────────┬─────────────────────────────────┘
                            │ built on
┌───────────────────────────▼─────────────────────────────────┐
│  VPAS PLATFORM (frozen) — scanners, intelligence, workspace │
│  ~1,100+ Python modules · 473+ test files                   │
│  Spec: docs/architecture/06-Venruk_VPAS/                    │
└─────────────────────────────────────────────────────────────┘
```

**Key rule:** Product capabilities consume VPAS; they never redefine architecture. Visualization (G-25 diagrams) consumes scan artifacts — it does not invent facts.

### 0.4 VPAS platform architecture (frozen — do not redesign)

VPAS is **100% complete and frozen**. The master plan reuses existing modules; it does not create new platform capabilities or Gen10 runtimes.

#### Compute plane (scan + analyze)

```
Repository
  ├── Native Scanner, Semgrep, Trivy, Gitleaks, SBOM Engine
  ├── Reachability Engine, Correlation Engine, Review Engine
  ├── Governance Engine, Benchmark Engine, AI Risk Engine
  ├── Ownership Engine, Dependency Analyzer, Architecture Analyzer
  └── Policy Evaluation
           │
           ▼
    Capability Registry Engine
```

**Key modules:** `src/venruk/scanners/`, `src/venruk/intelligence/`, `src/venruk/governance/`, `src/venruk/workflow/`

#### Persistence plane (single source of truth)

After scan, everything lands in an **IntelligenceSnapshot** stored under `.venruk/store/`:

```
IntelligenceSnapshot
  ├── Repository + scan metadata
  ├── Findings + correlated findings
  ├── Technical debt, architecture/security/quality/delivery metrics
  ├── Ownership, benchmarks, trends, historical references
  ├── Evidence links, decision references, repository memory
  └── Schema version
```

Nothing in the dashboard reads scanner output directly — all UI goes through projections.

#### Engineering workspace (canonical context — no UI)

```
EngineeringWorkspace
  ├── Repository, Engineering, Security, Architecture contexts
  ├── Quality, Delivery, Ownership, Benchmark, Trend contexts
  ├── Historical, Policy, Capability, Goal contexts
  └── Workspace State
```

Pure domain model. No widgets, no rendering. Path: `src/venruk/platform/` workspace composition.

#### Projection builder (bridge to UI)

```
ProjectionBuilder
  ├── Merge contexts → normalize → aggregate metrics
  ├── Build immutable EngineeringProjection DTO
  └── batch_a / batch_b / batch_c → widget contracts
           │
           ▼
  GET /v1/api/workspace/view/{engineering|repository|fleet|…}
           │
           ▼
  WidgetRenderer → React components (Face dashboard)
```

Path: `src/venruk/projections/builder.py`, `batch_a.py`, `batch_b.py`, `batch_c.py`

#### Face (presentation layer B)

Face is the **product shell** — not the platform core:

```
Face = Next.js 14 (static export) + FastAPI BFF + VDS design system
  ├── WorkspaceShell (6 workspace routes)
  ├── Widget grid (39 mock surfaces M001–M039)
  ├── Auth (OIDC stub), org switcher, command palette
  └── Served by face_service.py + face_static.py
```

Path: `src/venruk/dashboard/web/`, `src/venruk/dashboard/routes/`

Full Face architecture doc: `docs/architecture/05-face(B)/VENRUK_FACE_ARCHITECTURE2.md`

### 0.5 Product capabilities PC-01–PC-08 — what exists in code

These are the **user-facing programs** registered in `src/venruk/product/registry.py`. Most backend logic predates the production sprint; the sprint **wired them to the dashboard**.

| ID | Program | CLI entry | Backend | Dashboard UI today |
|----|---------|-----------|---------|-------------------|
| **PC-01** | Engineering Identity | `venruk product identity` | ✅ Complete | Partial (DNA widgets) |
| **PC-02** | Engineering Voice | `venruk product story` | ✅ Complete | Reports panel (org) |
| **PC-03** | AI Fix Agent | `venruk fix <id>` | ✅ Complete | Execution workspace ✅ (P-04) |
| **PC-04** | Engineering Copilot | `venruk copilot`, `venruk ask` | ✅ Complete | Drawer/partial; `/copilot` page ◻ Wave 3 |
| **PC-05** | Enterprise | fleet, SaaS, compliance APIs | ✅ ~88% | Org workspace ✅ (P-05 W1); settings → P-08 |
| **PC-06** | Engineering Execution (EEP) | `venruk execute` | ✅ Complete | Execution workspace ✅ (P-04) |
| **PC-07** | Knowledge Publishing (EKPP) | `venruk blueprint`, `venruk passport` | ✅ Partial | Knowledge home ✅; drill-downs ◻ Wave 3 |
| **PC-08** | Organization Learning (OLP) | learning subscribers | ✅ Partial | Backend only; UI hooks → P-06 |

**Feature flags** (most ON by default): `product.identity`, `product.voice`, `product.fix_agent`, `product.copilot`, `product.execution`, `product.knowledge`, `product.learning` — see `docs/VENRUK_COMPLETE_PRODUCT_GUIDE.md` §10.

### 0.6 Runtime surfaces — how Venruk runs today

| Surface | Command / entry | Port | Status |
|---------|-----------------|------|--------|
| **CLI** | `venruk scan .`, `venruk graph . --kind dependency`, `venruk fix`, `venruk dashboard start` | — | ✅ Production-capable |
| **Face dashboard** | `venruk dashboard start` → `http://127.0.0.1:8000` | 8000 | ✅ Static export + BFF |
| **HTTP API** | `/v1/api/*` (OpenAPI: `openapi_v1.json`) | 8000 | ✅ BFF routes live |
| **Worker** | `venruk worker run` | — | ✅ Backend; sandbox MVP → P-06/PR-03 |
| **Watch mode** | `venruk watch` | — | ✅ Incremental scan on file save |
| **CI gate** | `venruk ci` / GitHub Actions | — | ✅ Partial; GitHub App GA → P-08 |
| **Cloud SaaS** | deploy/ manifests | — | ~60%; P-07 hardening |

**Typical Day-1 flow:**

```bash
./install.sh                    # or: make dev
cd your-repo && venruk init && venruk scan .
venruk dashboard start            # open Face in browser
venruk graph . --kind architecture -f mermaid -o arch.mmd
venruk ask "What are the top security risks?"
```

### 0.7 Honest current state (July 2026)

| Dimension | Status | Notes |
|-----------|--------|-------|
| **VPAS / architecture** | 100% frozen | Do not redesign |
| **Backend runtime depth** | ~88% | 98/116 ENG capabilities `partial` in audit |
| **Frontend / Face experience** | ~92% target (P-05 W2) | Was 45% at sprint start; shell + 4 workspaces wired |
| **Cloud / SaaS ops** | ~60% | P-07 |
| **Enterprise (OIDC, billing, SSO admin)** | ~50% | OIDC stub ✅; live billing → P-06/P-08 |
| **Launch readiness** | ~40% | P-09/P-10 |
| **PyPI packaging** | Alpha classifier | Production at P-10 |
| **Honest overall readiness** | **~86%** | GA target 100% @ P-10 |

**The gap in one sentence:** Code breadth is high (~1,100+ modules); **product shell depth** was the bottleneck — P-00…P-05 is closing that by wiring backend capabilities to Face per the 39-mock registry.

### 0.8 What existed before vs what Cursor Composer built

**Already existed (pre-production sprint):** The entire VPAS platform — scanners, intelligence engines, fix agent, copilot, knowledge/blueprint engines, learning subscribers, CLI commands, worker, projections engine, partial dashboard backend, enterprise fleet APIs, governance, tier gates, GitHub integration stubs, 473+ test files.

**Cursor Composer built (P-00 → P-05 Wave 2)** — the **production product shell** and **CI truth**:

| Sprint | What Composer added |
|--------|---------------------|
| **P-00** | Master plan, live tracker, full test suite green, CI gates, gate path expansion |
| **P-01** | Venruk Design System (VDS): tokens, primitives, 5 themes, motion, a11y fixtures |
| **P-02** | Platform shell: 6 routes, auth, OIDC stub, command palette, notifications, org switcher |
| **P-03** | Engineering workspace: scan SSE, widget grid, exports, finding drawer, E2E |
| **P-04** | Execution workspace: fix queue, timeline, validation, Engineering→Execution bridge, E2E |
| **P-05 W0** | Theme registry tokens (partial) |
| **P-05 W1** | Organization + Knowledge workspaces, org drill-downs, Option C sidebar, segment hook |
| **P-05 W2** | G-25 DiagramGenerator, real M004 graph lenses, CLI `--kind`, ImportGraph wiring |

**Composer did not rebuild the platform** — it **surfaced** existing intelligence through Face, mock registry, BFF contracts, and integration tests.

---

## 1. Executive summary

**Venruk** is an **engineering intelligence platform** — not a point PR-review tool. It runs the full loop:

```
Install → Scan → Understand → Fix → Document → Learn
```

**Positioning vs Greptile-class competitors:**

| Track | Promise | Status |
|-------|---------|--------|
| **PR Velocity** (PR-01…PR-05) | Install GitHub App → next PR reviewed in < 3 min | Planned P-08; partial backend |
| **Platform Velocity** (PV-01…PV-05) | Portfolio intelligence, fix-with-proof, outcome learning, executive artifacts | Partial; moat surfaces in P-05/P-06/P-08 |

**Honest production readiness:** ~**86%** (post P-05 Wave 2 target). GA target **100%** at P-10 (~22–26 weeks from program start).

**What Cursor Composer has built (P-00 → P-05 Wave 2):**

- Full **Venruk Design System (VDS)** + 5 themes
- **Platform shell** — auth, org switcher, command palette, notifications, OIDC stub
- **Engineering workspace** — scan SSE, widget grid, exports, finding drawer, tier guards
- **Execution workspace** — remediation queue, timeline, validation, Engineering→Execution bridge
- **Organization + Knowledge workspace** — org drill-downs, knowledge home, customer segment nav
- **G-25 Diagram Generator** — real ImportGraph → M004 interactive graph lenses + CLI

**What remains before GA:** P-05 Wave 3, P-06 backend hardening, P-07 cloud, P-08 enterprise/settings, P-09 launch polish, P-10 GA gate.

---

## 2. Program architecture (frozen)

Architecture is **frozen** per VPAS. No Gen10, no duplicate runtimes. Execution reuses existing modules under `src/venruk/`.

### 2.1 Layer model

```mermaid
flowchart TB
    subgraph Face["Face (Dashboard) — Next.js static export"]
        Shell[WorkspaceShell + Sidebar Option C]
        Widgets[Widget Grid M001–M039]
        VDS[VDS Tokens + Themes]
    end

    subgraph BFF["BFF — FastAPI dashboard routes"]
        WS["/v1/api/workspace/view/*"]
        Org["/v1/api/organization/*"]
        Know["/v1/api/workspace/knowledge"]
        RT["/api/workspace/notifications + SSE"]
    end

    subgraph Platform["Platform Core"]
        Scan[Native + Semgrep + Trivy scanners]
        Intel[Intelligence / Correlation / Reachability]
        Proj[Projections builder → batch widgets]
        Prod[Product: knowledge, execution, learning, copilot]
        Gov[Governance + tier_gate + entitlements]
    end

    subgraph Persist["Persistence"]
        Snap[IntelligenceSnapshot + .venruk/store]
    end

    Face --> BFF
    BFF --> Platform
    Platform --> Persist
    Scan --> Intel --> Proj --> BFF
```

### 2.2 Workspace routing (6 primary paths)

| Path | Workspace | Primary panel | Sprint |
|------|-----------|---------------|--------|
| `/` | Home | Mission control (M001) | P-02 |
| `/engineering` | Engineering | Scan, widgets, PR review | P-03 |
| `/execution` | Execution | Fix queue, timeline, validation | P-04 |
| `/organization` | Organization | Portfolio, projects, people, reports | P-05 W1 |
| `/knowledge` | Knowledge | Blueprints, reports, passport home | P-05 W1 |
| `/platform` | Platform ops | Placeholder → P-06 | — |

**Face modes** (query `?mode=` on engineering): Obsidian, Security, Repository (M004 graph), Executive, Trends, Benchmarks — shells partially planned for Wave 3 / P-06.

### 2.3 Data flow: scan → dashboard widget

```
1. venruk scan / worker run
      ↓
2. Scanners → findings + ImportGraph + KnowledgeGraph artifacts
      ↓
3. IntelligenceSnapshot persisted (.venruk/store)
      ↓
4. ProjectionsBuilder loads snapshot → EngineeringProjection
      ↓
5. batch_a / batch_b / batch_c DTOs → widget payloads
      ↓
6. GET /v1/api/workspace/view/{engineering|repository|fleet|...}
      ↓
7. WidgetRenderer → React widget components (BatchBCWidgets, etc.)
```

**G-25 addition (Wave 2):** `project_root` is threaded from face_service → composition → projections/builder → `batch_b._dependency_graph_dto` → `DiagramGenerator.generate_lenses()` → M004 `DependencyGraphCanvas`.

### 2.4 Key repository layout

| Area | Path | Notes |
|------|------|-------|
| Platform runtime | `src/venruk/platform/` | composition, tier_gate, entitlements |
| Scanners | `src/venruk/scanners/` | import_graph, security, quality |
| Intelligence | `src/venruk/intelligence/` | graph, reachability, correlation |
| Product | `src/venruk/product/` | knowledge, execution, learning, copilot, fix_agent |
| Projections | `src/venruk/projections/` | builder.py, batch_a/b/c.py |
| Dashboard BFF | `src/venruk/dashboard/routes/` | workspace_routes, knowledge_routes |
| Face frontend | `src/venruk/dashboard/web/` | Next.js 14 static export |
| CLI | `src/venruk/cli/commands/` | scan, graph, ci, worker |
| Tests | `tests/` | 473+ test files; gate via `make check` |
| Mock authority | `docs/PRODUCTION_READINESS/FRONTEND/MOCK_REGISTRY.json` | 39 surfaces M001–M039 |

---

## 3. Sprint ledger — built vs planned

### 3.1 Completed sprints (Cursor Composer evidence)

#### P-00 — Repository Alignment ✅ (2026-07-14)

- Master production sprint plan + live execution tracker
- **Full test suite green:** `pytest tests/` 0 failures
- **PR gate green:** `make check`, `make test-gate` (1555 passed)
- Nightly full-suite CI workflow
- Gate path expansion (+6 paths)
- Enterprise sales symlink for procurement/RFP gates

#### P-01 — Design System Foundation ✅ (2026-07-14)

- VDS token set, primitives (Button→Tooltip), 5 themes
- Motion system, `/vds-preview`, axe WCAG fixtures
- `make face-build` → static export pipeline established

#### P-02 — Platform Shell ✅ (2026-07-15)

- 6 workspace routes, auth provider, login, OIDC staging stub
- Org switcher, breadcrumbs, command palette (≥15 actions), global search
- Notifications feed (`/api/workspace/notifications`)
- Integration smoke: `test_platform_shell_smoke.py`

#### P-03 — Engineering Workspace ✅ (2026-07-15)

- Scan progress SSE (`useScanEvents`, `ScanProgressPanel`)
- Widget grid with virtualization + tier permission guards
- Repository selector, fleet repos API
- Finding detail drawer, PR review panel
- Export PDF/HTML/SARIF from BFF
- Playwright E2E: `e2e/engineering-dashboard.spec.ts`

#### P-04 — Execution Workspace ✅ (2026-07-17)

- Execution queue, fix suggestion cards, approve/reject/defer
- Timeline + validation panels (Wave 2)
- Job SSE + poll fallback (`useExecutionJobEvents`)
- **Engineering → Execution bridge** (Fix now from Decision Queue) — closes G-17 partial
- Mock registry merge (39 mocks, schema 2.0.0)
- Playwright E2E: `e2e/execution-workspace.spec.ts`

#### P-05 Wave 0 — Theme foundation (partial)

| ID | Deliverable | Status |
|----|-------------|--------|
| T-01 | Registry motion v2 + visual tokens | ✅ Done |
| T-02 | Severity + chart CSS tokens | ✅ Done |
| T-03 | `useMotionSignal()` hook | ◻ Planned |
| T-04 | Card interaction mixins | ◻ Planned |
| T-05 | Token audit CI | ◻ Planned |

#### P-05 Wave 1 — Organization + Knowledge shell ✅ (2026-07-18)

| ID | Deliverable | Mock | Evidence |
|----|-------------|------|----------|
| K-01 | Organization portfolio | M010 | `OrganizationWorkspacePanel.tsx` |
| K-02 | `/organization/projects` | M014 | Next.js sub-route |
| K-03 | Project overview | M015 | `OrganizationProjectOverviewPanel` |
| K-04 | People & teams | M011 | `OrganizationPeoplePanel.tsx` |
| K-05 | Reports | M013 | `OrganizationReportsPanel.tsx` |
| K-06 | Scan history | M016 | `OrganizationProjectScansPanel.tsx` |
| K-07 | Knowledge home | M009 | `KnowledgeWorkspacePanel.tsx` |
| K-08 | Customer segment hook | — | `useCustomerSegment.ts`, Option C sidebar |
| K-09 | Integration smoke | — | `test_organization_knowledge_smoke.py` (14 tests) |

**Shell UX shipped:** Option C two-column sidebar; profile/density in top-right chip menu.

#### P-05 Wave 2 — Diagram Generator G-25 ✅ (2026-07-20, pushed `a9f1849`)

| ID | Deliverable | Evidence |
|----|-------------|----------|
| DG-01 | `DiagramGenerator` + `DiagramSpec` | `product/knowledge/diagram_generator.py` |
| DG-02 | Kinds: architecture, dependency, security | `PHASE1_DIAGRAM_KINDS`, mermaid + JSON |
| DG-04 | M004 interactive graph lens UI | `DependencyGraphCanvas.tsx`, lens tabs |
| DG-05 | BFF repository payloads | `batch_b.py` → `dependency_graph_dto` |
| DG-06 | ImportGraph → Knowledge Objects | `knowledge_objects.py` component topology |
| DG-07 | CLI `venruk graph --kind` | `cli/commands/graph.py` |

**Verification commands:**

```bash
uv run pytest tests/unit/product/knowledge/test_diagram_generator.py -q
uv run pytest tests/integration/devex/test_repository_graph_lenses.py -q
uv run venruk graph . --kind dependency -f mermaid -o /tmp/deps.mmd
```

**Deferred within G-25:** DG-03 (data/event/control flow), DG-08–DG-11 (PNG/SVG render, EKPP templates, M027 embed, export toolbar).

---

### 3.2 Current sprint — P-05 Wave 3 (NOT STARTED)

| ID | Deliverable | Mock | Priority |
|----|-------------|------|----------|
| K-10 | Onboarding wizard | M023 | Day-One < 15 min journey |
| K-11 | Notifications center page | M025 | BFF exists; page missing |
| K-12 | Copilot chat panel | M035 | General assistant surface |
| K-13 | `/findings/:id` full page | M019 | Drawer exists from P-03 |
| K-14 | Blueprint + passport drill-downs | M027, M028 | Publish loop UI |
| K-15 | Face modes: Executive, Trends, Benchmarks | M005–M006, M018, M029 | Shell + BFF wiring |
| K-16 | Command palette overlay polish | M024 | Extends P-02 |
| K-17 | Playwright E2E | — | org + knowledge + M004 lenses |

**Sprint exit blocked until:** Wave 3 complete + `SPRINT_EXIT.md` + target metrics (Frontend 92%, Integration 78%, Overall 86%).

---

### 3.3 Future sprints (master plan summary)

| Sprint | Focus | Closes gaps |
|--------|-------|-------------|
| **P-06** Backend hardening | Postgres indexes, billing live, worker sandbox, policy editor, suppressions UI | G-03, G-05, G-07, G-09, G-19, PR-03 |
| **P-07** Cloud platform | Metrics/tracing/alerting, air-gap bundle | G-11, G-12 |
| **P-08** Enterprise operations | GitHub App GA, settings admin (billing, SSO, RBAC, audit), compliance mode | G-04, G-06, G-20, PR-01, PR-05 |
| **P-09** Launch readiness | VDS Editor Gray + Executive Hybrid, visual regression vs mocks, responsive | G-21, G-22 polish |
| **P-10** General Availability | PyPI production classifier, zero P0 debt, release playbook | G-10, G-13 |

**Parallel market tracks (pre-GA):**

- **PR Velocity PR-01…PR-05:** GitHub App, review agent, sandbox, fix-on-PR, PR policy UX
- **Platform Velocity PV-01…PV-05:** Portfolio PR intelligence, fix-with-proof, outcome learning, executive artifacts, local/cloud unity

**Post-GA:** Developer Product OS (DPO-01…DPO-11), SAML, plugin marketplace UI (M038).

---

## 4. G-25 Diagram Generator — technical deep dive

### 4.1 Problem solved

Before Wave 2, M004 `DependencyGraphWidget` was a **PanelList placeholder** using file hotspots — not real module edges. `derive_topology_view` was weak. Customers could not visualize architecture from scan data in the dashboard or export diagrams from CLI.

### 4.2 Solution architecture

```
ImportGraph (scanners/architecture/import_graph.py)
    │
    ├─ discover_python_files(project_root)  ← fixed relative→absolute paths
    │
    ▼
DiagramGenerator (product/knowledge/diagram_generator.py)
    │
    ├─ generate(kind) → DiagramSpec
    │     • nodes, edges, mermaid, metadata, snapshot_id
    │     • kinds: architecture | dependency | security
    │
    ├─ generate_lenses() → dict[lens_id, DiagramSpec]
    │
    └─ dependency_graph_dto(projection, project_root) → BFF widget payload
              │
              ▼
batch_b._dependency_graph_dto → repository view widget
              │
              ▼
DependencyGraphCanvas.tsx — lens tabs + SVG/mermaid render
              │
              ▼
CLI: venruk graph . --kind dependency -f mermaid|json
```

### 4.3 Threading `project_root`

Wave 2 required passing filesystem root through the projection pipeline:

```
face_service.py
  → platform/composition.py
  → projections/builder.py (stores project_root on builder)
  → batch_b._dependency_graph_dto(projection, project_root=...)
  → DiagramGenerator.build_import_graph(project_root)
```

Without this, ImportGraph discovery failed on CI paths and returned empty graphs.

### 4.4 Security lens behavior

Security diagram overlays reachability/findings severity on import-graph nodes — highest-severity finding per module drives node styling metadata (not invented edges; VPAS visualization rule).

### 4.5 Limits and caps

- `_MAX_NODES = 24`, `_MAX_EDGES = 40` — keeps M004 performant on large monorepos
- Phase 1 kinds only; data/event/control flow deferred to DG-03

---

## 5. What works today (smoke-tested surfaces)

### 5.1 CI / quality gates

| Gate | Status | Command |
|------|--------|---------|
| PR check | ✅ Green on `dev` | `make check` |
| Test gate | ✅ 1555+ passed | `make test-gate` |
| Face build | ✅ | `make face-build` |
| Full lint | ⚠️ ~4,541 Ruff issues | Burn-down → P-06 (B-04) |
| Nightly full | ⚠️ Lint fails | Tests portion green |

Recent CI fix (2026-07-17): wired missing BFF routes (`/api/workspace/repos`, `/execution` static serve, SSO OIDC stub) + enterprise sales symlink for procurement gates.

### 5.2 User-facing flows that work

1. **Static dashboard serve** — Next.js export via FastAPI `face_static.py`
2. **Login / OIDC stub** — authorize, callback, logout paths
3. **Engineering workspace** — scan SSE, widget grid, exports, finding drawer
4. **Execution workspace** — queue actions, timeline, validation, bridge from engineering
5. **Organization workspace** — portfolio, projects list, project overview, people, reports, scan history
6. **Knowledge workspace home** — gallery shell wired to knowledge BFF
7. **Repository graph lenses (M004)** — architecture / dependency / security tabs with real ImportGraph
8. **CLI graph export** — `venruk graph . --kind {architecture,dependency,security} -f {json,mermaid}`
9. **Command palette + notifications panel** — header integrations
10. **Customer segment nav** — solo vs org sidebar visibility

### 5.3 Not yet working / mock-only

- Onboarding wizard (M023)
- Notifications **page** (M025) — panel only
- Copilot chat (M035)
- Finding full page (M019) — drawer only
- Blueprint/passport drill-downs (M027, M028)
- Face modes Trends/Benchmarks/Executive shells (M018, M029, M005–M006)
- Settings admin hub (M030–M034) → P-08
- Live Stripe billing → P-06/P-08
- GitHub App PR review loop → P-08 / PR-01
- PNG/SVG diagram export → DG-08
- Plugin marketplace (M038) → post-GA

---

## 6. Mock registry coverage (M001–M039)

**Authority:** `docs/PRODUCTION_READINESS/FRONTEND/MOCK_REGISTRY.json` (schema 2.0.0, 39 mocks)

| Sprint | Mocks | Coverage |
|--------|-------|----------|
| P-02 ✅ | M001 | Home |
| P-03 ✅ | M002, M003, M016 | Engineering, security mode, scan history |
| P-04 ✅ | M008, M019 (partial), M020 | Execution, finding detail drawer, workflow mode |
| P-05 W1 ✅ | M009–M011, M013–M016 | Org + knowledge shell |
| P-05 W2 ✅ | M004 | Graph lenses (phase 1) |
| P-05 W3 ◻ | M005–M006, M018–M019, M023–M029, M035 | Face modes, onboarding, copilot, etc. |
| P-06 ◻ | M012, M022, M036 | Platform ops, policy editor, suppressions |
| P-08 ◻ | M017, M021, M030–M034, M037 | Compliance, settings admin |
| P-09 ◻ | M007, M039 | Executive hybrid theme, responsive |
| post-GA | M038 | Plugin marketplace |

**Coverage rule:** No new dashboard route without MOCK_REGISTRY entry + sprint owner.

---

## 7. Track completion dashboard

Snapshot from [01_LIVE_EXECUTION_STATUS.md](./01_LIVE_EXECUTION_STATUS.md) (updated for P-05 Wave 2):

| Track | P-04 exit | P-05 target | GA @ P-10 |
|-------|----------:|------------:|----------:|
| Frontend | 88% | **92%** | 100% |
| Backend | 88% | 88% | 100% |
| Integration | 72% | **78%** | 100% |
| Launch | 38% | 40% | 100% |
| **Overall** | 84% | **86%** | **100%** |

**Open blockers:** B-04 (Ruff burn-down), B-05 (PyPI Alpha → Production at P-10). **No P0 blockers for P-05.**

---

## 8. Competitive context for Fable

### 8.1 What competitors ship weekly

Greptile, CodeRabbit, Cursor Bugbot, etc. optimize **PR comment latency** and **inline fix suggestions**. Table stakes:

- GitHub App install → first PR review < 3 minutes
- High-signal comments (no style noise)
- Optional auto-fix / sandbox validation

Venruk **must match PR Velocity (PR-01…PR-05)** for acquisition — scheduled primarily in **P-08** with foundations in P-03/P-04/P-06.

### 8.2 Venruk moat (already partially built)

| Moat | Built today | Planned |
|------|-------------|---------|
| Full engineering loop (scan→fix→document) | P-03/P-04 ✅ | P-05 Wave 3 publish loop |
| Portfolio / fleet intelligence | Fleet BFF ✅, org UI ✅ | PV-01 P-08 |
| Real architecture graphs | G-25 Wave 2 ✅ | DG-03/08 flow diagrams |
| Executive artifacts (passport, blueprints) | Backend partial | K-14, PV-04 |
| Outcome learning loop | PC-08 partial | PV-03 P-06 |
| Local + cloud unity | CLI + dashboard ✅ | P-07/P-08 |
| Tier/entitlement gates | Partial (WIP entitlements manifest) | P-06 live billing |

### 8.3 Forward-thinking questions for Fable

1. Which **Wave 3** surfaces (M023 onboarding vs M035 copilot vs M027 blueprints) maximize weekly competitive parity?
2. Should **DG-03 flow diagrams** (data/event/control) be pulled forward before P-06, or is M004 phase-1 sufficient for GA?
3. **PR-02 review agent** — graph context from G-25 already exists; can review comments cite ImportGraph paths?
4. **Executive Hybrid theme (P-09)** — board-ready exports vs engineering Obsidian — dual persona GTM?
5. **Developer Product OS (post-GA)** — solo-founder wedge vs enterprise fleet — sequencing?

---

## 9. WIP not in Wave 2 commit (local only)

The working tree contains **additional uncommitted work** beyond G-25 (not part of Wave 2 push):

- Entitlements manifest + tier gate extensions (`entitlements.py`, `entitlements_manifest.json`, frontend hooks)
- Homepage/marketing mock redesign
- Various doc/evidence JSON timestamp updates
- Tech debt dashboard regenerations

Fable should treat these as **in-progress parallel tracks**, not shipped.

---

## 10. Quick reference — files Fable should read

| Topic | Path |
|-------|------|
| Master roadmap | `docs/PRODUCTION_READINESS/99_MASTER_PRODUCTION_SPRINT_PLAN.md` |
| Live status | `docs/PRODUCTION_READINESS/01_LIVE_EXECUTION_STATUS.md` |
| P-05 scope | `docs/PRODUCTION_READINESS/P-05/SCOPE_GRAPH.md` |
| Wave 1 exit | `docs/PRODUCTION_READINESS/P-05/WAVE1_EXIT.md` |
| Wave 2 exit | `docs/PRODUCTION_READINESS/P-05/WAVE2_EXIT.md` |
| Mock registry | `docs/PRODUCTION_READINESS/FRONTEND/MOCK_REGISTRY.json` |
| Face architecture | `docs/architecture/05-face(B)/VENRUK_FACE_ARCHITECTURE2.md` |
| Diagram generator | `src/venruk/product/knowledge/diagram_generator.py` |
| M004 UI | `src/venruk/dashboard/web/src/components/widgets/batch-bc/DependencyGraphCanvas.tsx` |
| Gap matrix | `docs/PRODUCTION_READINESS/BUILD_STATUS_GAP_MATRIX.md` |
| PR/PV tracks | Master plan § "Market competitiveness" |
| Post-GA DPO | `docs/PRODUCTION_READINESS/DEVELOPER_PRODUCT_OS.md` |

---

## 11. Summary for Claude Fable

**Venruk** is a CTO-in-a-Box platform (VPAS frozen, PC-01…PC-08 product programs, Face dashboard + CLI). **Cursor Composer** did not rebuild the platform — it wired existing backend intelligence to a production product shell (P-00…P-05 Wave 2). Delivered: VDS design system, 4 live workspaces (engineering/execution/organization/knowledge), G-25 real architecture graphs, green CI test gates on `dev` @ `a9f1849`.

**Wave 3 is intentionally not started** — onboarding, copilot, blueprint drill-downs, face modes, and E2E remain. **GA is ~14–18 weeks of sprint work away** (P-05 W3 + P-06…P-10), with PR Velocity and Platform Velocity tracks running in parallel.

Use this report + master plan for forward-thinking feature proposals that **extend the moat** (portfolio intelligence, document loop, outcome learning) while **closing PR table stakes** before competitors widen the gap.

---

END
